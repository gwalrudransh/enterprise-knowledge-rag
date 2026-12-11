---
name: document-ingestion
description: Use when adding or fixing document parsers, chunking or metadata extraction for PDF, DOCX, XLSX, HTML or CSV.
---
# Document ingestion
- Parsers live in `app/ingestion/parsers.py` and return `ParsedDocument` of `Section`s that keep citation location (PDF page, XLSX sheet, DOCX/HTML heading). Never drop location data.
- Register a new format in `PARSERS`; unknown suffixes raise `UnsupportedFormat`.
- Malformed or empty files must not crash a batch: catch parser errors per file in the pipeline, log the file name, and continue. Empty-text PDFs (scans) should be reported, not silently indexed as empty.
- Chunking (`chunking.py`) is sentence-aware with overlap; every chunk gets a `content_hash`. Do not split inside a table row or a spreadsheet record.
- Treat file contents as untrusted. Strip scripts/styles from HTML. Never execute or evaluate document content.
- Add a fixture to `scripts/generate_corpus.py` and a parser test in `tests/test_ingestion.py` for every new format or edge case.
