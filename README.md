# Enterprise Knowledge Intelligence System

An enterprise RAG platform that answers questions across company documents
(policies, SOPs, contracts, spreadsheets) with source-level citations.

**Stack:** Python, FastAPI, PostgreSQL + pgvector, OpenSearch, Redis, Ragas, Langfuse.

## Roadmap
1. **Foundation and ingestion** (done): PDF/DOCX/XLSX/HTML parsers, chunking with citation metadata, synthetic corpus.
2. **Retrieval and answering** (done): BM25 + dense hybrid search, cross-encoder reranking, access control, cited answers via FastAPI.
3. **Evaluation** (done): Ragas harness (context precision/recall, faithfulness, answer relevancy, hit rate, citation accuracy, p95 latency) with Langfuse tracing.
4. Advanced: document versioning and incremental indexing, citation verification, query routing.

## Run it
Offline demo (in-memory stores, no Docker, no model downloads):
```bash
uvicorn app.api:app
curl -XPOST 'localhost:8000/ingest?directory=data/corpus'
curl -XPOST localhost:8000/query -H 'X-User-Roles: legal' -H 'content-type: application/json' \
  -d '{"question":"What is the supplier liability cap?"}'
```
Full stack: `docker compose up -d`, set `BACKEND=postgres_opensearch` (pgvector + OpenSearch,
bge-small embeddings, cross-encoder reranker). Set `ANTHROPIC_API_KEY` for Claude answers;
without it the API returns an extractive answer. Roles come from the `X-User-Roles` header
(stand-in for SSO); every employee implicitly holds `all_employees`.

## Quickstart
```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
docker compose up -d            # postgres+pgvector, opensearch, redis
python -m scripts.generate_corpus data/corpus
python -m app.ingestion.pipeline data/corpus
pytest
```

## Evaluation
```bash
python -m app.evaluation.runner                 # deterministic metrics on data/golden_set.json
python -m app.evaluation.runner --ragas         # adds Ragas faithfulness + answer relevancy (needs ANTHROPIC_API_KEY, pip install .[eval])
```
Reports: retrieval hit rate, context precision/recall, citation accuracy, answer correctness,
access violations, p95 latency. `reports/baseline_memory.json` is the baseline from the in-memory
backend (hashing embeddings, extractive answers). It is a smoke baseline only; re-run against the
full stack for real numbers. Set `LANGFUSE_PUBLIC_KEY`/`LANGFUSE_SECRET_KEY` to trace retrieval and
generation in Langfuse; tracing is a no-op otherwise.
