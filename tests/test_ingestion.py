import json
from pathlib import Path

import pytest

from app.ingestion.chunking import split_text
from app.ingestion.parsers import UnsupportedFormat, parse_file
from app.ingestion.pipeline import ingest_directory
from scripts.generate_corpus import main as generate


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    out = tmp_path_factory.mktemp("corpus")
    generate(str(out))
    return Path(out)


@pytest.mark.parametrize("name,needle", [
    ("it_security_sop.pdf", "14 characters"),
    ("hr_leave_policy.docx", "24 days"),
    ("finance_budget_2026.xlsx", "Engineering"),
    ("hr_remote_work.html", "3 days per week"),
])
def test_parsers_extract_text(corpus, name, needle):
    doc = parse_file(corpus / name)
    assert needle in " ".join(s.text for s in doc.sections)


def test_pdf_keeps_page_numbers(corpus):
    doc = parse_file(corpus / "it_security_sop.pdf")
    assert [s.page for s in doc.sections] == [1, 2, 3]


def test_unsupported_format(tmp_path):
    f = tmp_path / "x.txt"; f.write_text("hi")
    with pytest.raises(UnsupportedFormat):
        parse_file(f)


def test_split_respects_size_and_overlaps():
    text = " ".join(f"Sentence number {i} is here." for i in range(60))
    parts = split_text(text, 200, 40)
    assert len(parts) > 3 and all(len(p) < 300 for p in parts)


def test_pipeline_carries_access_metadata(corpus):
    chunks = ingest_directory(corpus)
    contract = [c for c in chunks if c.doc_id == "legal_vendor_contract"]
    assert contract and all(c.access_tags == ["legal", "executives"] for c in contract)
    assert all(c.content_hash for c in chunks)
