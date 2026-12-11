"""Format-specific parsers. Each returns a ParsedDocument of located sections."""
from pathlib import Path

from bs4 import BeautifulSoup
from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader

from .models import ParsedDocument, Section


class UnsupportedFormat(ValueError):
    pass


def parse_pdf(path: Path) -> ParsedDocument:
    reader = PdfReader(str(path))
    title = (reader.metadata.title if reader.metadata else None) or path.stem
    doc = ParsedDocument(str(path), "pdf", title)
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            doc.sections.append(Section(text=text, page=i))
    return doc


def parse_docx(path: Path) -> ParsedDocument:
    d = Document(str(path))
    title = d.core_properties.title or path.stem
    doc = ParsedDocument(str(path), "docx", title)
    heading, buf = None, []

    def flush():
        if buf:
            doc.sections.append(Section(text="\n".join(buf), heading=heading))
            buf.clear()

    for p in d.paragraphs:
        text = p.text.strip()
        if not text:
            continue
        if p.style is not None and p.style.name.lower().startswith("heading"):
            flush()
            heading = text
        else:
            buf.append(text)
    flush()
    for table in d.tables:
        rows = [" | ".join(c.text.strip() for c in r.cells) for r in table.rows]
        doc.sections.append(Section(text="\n".join(rows), heading="table"))
    return doc


def parse_xlsx(path: Path) -> ParsedDocument:
    wb = load_workbook(str(path), data_only=True, read_only=True)
    doc = ParsedDocument(str(path), "xlsx", path.stem)
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        header = [str(c) if c is not None else "" for c in rows[0]]
        lines = []
        for row in rows[1:]:
            cells = [f"{h}: {v}" for h, v in zip(header, row) if v not in (None, "")]
            if cells:
                lines.append("; ".join(cells))
        if lines:
            doc.sections.append(Section(text="\n".join(lines), sheet=ws.title))
    return doc


def parse_html(path: Path) -> ParsedDocument:
    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "lxml")
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()
    title = soup.title.get_text(strip=True) if soup.title else path.stem
    doc = ParsedDocument(str(path), "html", title)
    heading, buf = None, []

    def flush():
        if buf:
            doc.sections.append(Section(text="\n".join(buf), heading=heading))
            buf.clear()

    for el in (soup.body or soup).find_all(["h1", "h2", "h3", "p", "li", "td"]):
        text = el.get_text(" ", strip=True)
        if not text:
            continue
        if el.name in ("h1", "h2", "h3"):
            flush()
            heading = text
        else:
            buf.append(text)
    flush()
    return doc


PARSERS = {".pdf": parse_pdf, ".docx": parse_docx, ".xlsx": parse_xlsx,
           ".html": parse_html, ".htm": parse_html}


def parse_file(path: str | Path) -> ParsedDocument:
    path = Path(path)
    parser = PARSERS.get(path.suffix.lower())
    if parser is None:
        raise UnsupportedFormat(f"Unsupported file type: {path.suffix}")
    return parser(path)
