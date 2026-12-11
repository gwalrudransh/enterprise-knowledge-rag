"""Section-aware chunking that preserves citation metadata and hashes content."""
import hashlib
import re

from .models import Chunk, ParsedDocument


def split_text(text: str, size: int, overlap: int) -> list[str]:
    """Split on sentence boundaries into ~size-char windows with overlap."""
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    chunks, cur = [], ""
    for s in sentences:
        if cur and len(cur) + len(s) + 1 > size:
            chunks.append(cur.strip())
            cur = cur[-overlap:] if overlap else ""
        cur = f"{cur} {s}".strip()
    if cur.strip():
        chunks.append(cur.strip())
    return chunks


def chunk_document(doc: ParsedDocument, doc_id: str, *, version: int = 1,
                   access_tags: list[str] | None = None,
                   knowledge_base: str = "general",
                   size: int = 800, overlap: int = 120) -> list[Chunk]:
    out: list[Chunk] = []
    for sec in doc.sections:
        for piece in split_text(sec.text, size, overlap):
            out.append(Chunk(
                doc_id=doc_id, chunk_index=len(out), text=piece,
                source=doc.source, page=sec.page, sheet=sec.sheet,
                heading=sec.heading, version=version,
                access_tags=access_tags or ["public"],
                knowledge_base=knowledge_base,
                content_hash=hashlib.sha256(piece.encode()).hexdigest()[:16],
            ))
    return out
