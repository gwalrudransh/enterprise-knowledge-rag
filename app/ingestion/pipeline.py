"""Ingest a directory using manifest.json for knowledge base and access metadata."""
import json
from pathlib import Path

from app.config import settings

from .chunking import chunk_document
from .models import Chunk
from .parsers import parse_file


def ingest_directory(directory: str | Path) -> list[Chunk]:
    directory = Path(directory)
    manifest = {m["file"]: m for m in json.loads((directory / "manifest.json").read_text())}
    chunks: list[Chunk] = []
    for name, meta in manifest.items():
        doc = parse_file(directory / name)
        doc.source = name
        chunks += chunk_document(
            doc, doc_id=Path(name).stem,
            access_tags=meta["access_tags"], knowledge_base=meta["knowledge_base"],
            size=settings.chunk_size, overlap=settings.chunk_overlap,
        )
    return chunks


if __name__ == "__main__":
    import sys
    result = ingest_directory(sys.argv[1] if len(sys.argv) > 1 else "data/corpus")
    print(f"Produced {len(result)} chunks")
