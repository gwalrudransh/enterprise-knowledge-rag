# Enterprise Knowledge Intelligence System

An enterprise RAG platform that answers questions across company documents
(policies, SOPs, contracts, spreadsheets) with source-level citations.

**Stack:** Python, FastAPI, PostgreSQL + pgvector, OpenSearch, Redis, Ragas, Langfuse.

## Roadmap
1. **Foundation and ingestion** (done): PDF/DOCX/XLSX/HTML parsers, chunking with citation metadata, synthetic corpus.
2. Retrieval and answering: BM25 + dense hybrid search, cross-encoder reranking, access control, cited answers via FastAPI.
3. Evaluation: Ragas harness (context precision/recall, faithfulness, answer relevancy, hit rate, citation accuracy, p95 latency) with Langfuse tracing.
4. Advanced: document versioning and incremental indexing, citation verification, query routing.

## Quickstart
```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
docker compose up -d            # postgres+pgvector, opensearch, redis
python -m scripts.generate_corpus data/corpus
python -m app.ingestion.pipeline data/corpus
pytest
```
