from dataclasses import dataclass, field


@dataclass
class Section:
    """A unit of parsed text with its location in the source document."""
    text: str
    page: int | None = None          # PDF page (1-based)
    sheet: str | None = None         # XLSX sheet name
    heading: str | None = None       # nearest heading (DOCX/HTML)


@dataclass
class ParsedDocument:
    source: str
    format: str
    title: str
    sections: list[Section] = field(default_factory=list)


@dataclass
class Chunk:
    doc_id: str
    chunk_index: int
    text: str
    source: str
    page: int | None = None
    sheet: str | None = None
    heading: str | None = None
    version: int = 1
    access_tags: list[str] = field(default_factory=lambda: ["public"])
    knowledge_base: str = "general"
    content_hash: str = ""
