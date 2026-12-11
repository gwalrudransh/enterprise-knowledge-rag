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

    def sync(self, directory: str | Path) -> SyncResult:
        directory = Path(directory)
        manifest = {m["file"]: m for m in json.loads((directory / "manifest.json").read_text())}
        res = SyncResult()
        for name, meta in manifest.items():
            doc_id, h = Path(name).stem, file_hash(directory / name)
            prev = self.registry.get(doc_id)
            unchanged = bool(prev and prev["hash"] == h and prev["access_tags"] == meta["access_tags"])
            if unchanged and doc_id in self.chunks_by_doc:
                res.unchanged.append(doc_id)
                continue
            version = prev["version"] if unchanged else (prev["version"] + 1 if prev else 1)
            doc = parse_file(directory / name)
            doc.source = name
            chunks = chunk_document(doc, doc_id, version=version,
                                    access_tags=meta["access_tags"],
                                    knowledge_base=meta["knowledge_base"],
                                    size=settings.chunk_size, overlap=settings.chunk_overlap)
            self.chunks_by_doc[doc_id] = chunks
            if unchanged:                 # fresh process: rebuild in-memory chunks only, no re-embedding
                res.unchanged.append(doc_id)
                continue
            for s in self.stores:
                s.delete_doc(doc_id)      # drop the previous version before indexing the new one
                s.index(chunks)
            self.registry[doc_id] = {"hash": h, "version": version, "chunks": len(chunks),
                                     "access_tags": meta["access_tags"],
                                     "knowledge_base": meta["knowledge_base"]}
            (res.updated if prev else res.added).append(doc_id)
            res.chunks_indexed += len(chunks)
        for doc_id in set(self.registry) - {Path(n).stem for n in manifest}:
            for s in self.stores:
                s.delete_doc(doc_id)
            del self.registry[doc_id]
            self.chunks_by_doc.pop(doc_id, None)
            res.removed.append(doc_id)
        self._save()
        return res
