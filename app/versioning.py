"""Document versioning and incremental indexing.

A registry tracks, per document, the content hash of the source file and its version.
`sync` re-indexes only new or changed files (bumping the version), and removes
documents whose files are gone. Only the latest version is searchable; the version
number travels with every chunk so citations name the exact revision.
"""
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from app.config import settings
from app.ingestion.chunking import chunk_document
from app.ingestion.parsers import parse_file


@dataclass
class SyncResult:
    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    chunks_indexed: int = 0

    @property
    def changed(self) -> bool:
        return bool(self.added or self.updated or self.removed)


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class IndexManager:
    def __init__(self, stores: list, registry_path: str | Path | None = None):
        self.stores = stores              # every store must support index() and delete_doc()
        self.registry_path = Path(registry_path) if registry_path else None
        self.registry: dict[str, dict] = {}
        self.chunks_by_doc: dict[str, list] = {}   # for the KB router
        if self.registry_path and self.registry_path.exists():
            self.registry = json.loads(self.registry_path.read_text())

    def _save(self):
        if self.registry_path:
            self.registry_path.parent.mkdir(parents=True, exist_ok=True)
            self.registry_path.write_text(json.dumps(self.registry, indent=2))

    def all_chunks(self) -> list:
        return [c for cs in self.chunks_by_doc.values() for c in cs]

    def _index_one(self, path: Path, name: str, meta: dict, res: SyncResult, origin: str) -> None:
        doc_id, h = Path(name).stem, file_hash(path)
        prev = self.registry.get(doc_id)
        unchanged = bool(prev and prev["hash"] == h and prev["access_tags"] == meta["access_tags"])
        if unchanged and doc_id in self.chunks_by_doc:
            res.unchanged.append(doc_id)
            return
        version = prev["version"] if unchanged else (prev["version"] + 1 if prev else 1)
        doc = parse_file(path)
        doc.source = name
        chunks = chunk_document(doc, doc_id, version=version, access_tags=meta["access_tags"],
                                knowledge_base=meta["knowledge_base"],
                                size=settings.chunk_size, overlap=settings.chunk_overlap)
        self.chunks_by_doc[doc_id] = chunks
        if unchanged:                 # fresh process: rebuild in-memory chunks only, no re-embedding
            res.unchanged.append(doc_id)
            return
        for s in self.stores:
            s.delete_doc(doc_id)      # drop the previous version before indexing the new one
            s.index(chunks)
        self.registry[doc_id] = {"hash": h, "version": version, "chunks": len(chunks),
                                 "access_tags": meta["access_tags"],
                                 "knowledge_base": meta["knowledge_base"], "origin": origin}
        (res.updated if prev else res.added).append(doc_id)
        res.chunks_indexed += len(chunks)

    def add_file(self, path: str | Path, knowledge_base: str, access_tags: list[str]) -> SyncResult:
        """Index (or re-version) a single uploaded file. Never prunes other documents."""
        path = Path(path)
        res = SyncResult()
        self._index_one(path, path.name, {"knowledge_base": knowledge_base, "access_tags": access_tags},
                        res, origin="upload")
        self._save()
        return res

    def sync(self, directory: str | Path) -> SyncResult:
        """Make the index match a directory's manifest. Only documents that came from this
        directory are ever removed, so uploaded files survive a folder sync."""
        directory = Path(directory)
        origin = str(directory.resolve())
        manifest = {m["file"]: m for m in json.loads((directory / "manifest.json").read_text())}
        res = SyncResult()
        for name, meta in manifest.items():
            self._index_one(directory / name, name, meta, res, origin)
        for doc_id in [d for d, r in self.registry.items()
                       if r.get("origin", origin) == origin and d not in {Path(n).stem for n in manifest}]:
            for s in self.stores:
                s.delete_doc(doc_id)
            del self.registry[doc_id]
            self.chunks_by_doc.pop(doc_id, None)
            res.removed.append(doc_id)
        self._save()
        return res
