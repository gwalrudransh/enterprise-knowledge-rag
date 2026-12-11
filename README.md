# Enterprise Knowledge Intelligence System

An enterprise RAG platform that answers questions across company documents
(policies, SOPs, contracts, spreadsheets) with source-level citations.

**Stack:** Python, FastAPI, PostgreSQL + pgvector, OpenSearch, Redis, Ragas, Langfuse.

## Frontend
Citadel, a dark "Midnight Console" UI (React + Vite + TypeScript, `frontend/`) with six pages: a marketing homepage, an animated SSO login, a three-column Ask workspace (history, cited answers, sources and pipeline), a Library table with a document viewer that highlights the cited passage, an Admin document manager (folder sync) and an admin-only Audit log (`GET /audit`). A persona switcher (Employee, Finance, Legal, Executive, Admin) sends `X-User-Roles` so you can watch access control change what is retrievable and visible. Login is a stand-in until real SSO is wired in.
```bash
uvicorn app.api:app &              # BACKEND=memory by default
curl -XPOST 'localhost:8000/ingest?directory=data/corpus' -H 'X-User-Roles: admin'   # after: make corpus
cd frontend && npm install && npm run dev      # http://localhost:5173
```
![workspace](docs/workspace.png)

## Architecture
```
files (PDF/DOCX/XLSX/HTML) -> parsers -> section-aware chunks (page/sheet/heading, version, access tags, hash)
        |                                                         |
   IndexManager (hash diff, versions)                  +----------+-----------+
                                                  pgvector (dense)      OpenSearch (BM25)
query -> cache(Redis) -> KB router -> access-filtered hybrid search -> RRF fusion -> cross-encoder rerank
      -> Claude answer with [n] citations -> citation verifier -> response (+ verdicts, versions)
```
Design choices: access control is enforced inside each store query (not after retrieval), so
restricted text never reaches the reranker, the LLM or the cache. Stores sit behind a small
interface, so the same pipeline runs on in-memory stand-ins (tests, CI) and on the real stack.

## Roadmap
1. **Foundation and ingestion** (done): PDF/DOCX/XLSX/HTML parsers, chunking with citation metadata, synthetic corpus.
2. **Retrieval and answering** (done): BM25 + dense hybrid search, cross-encoder reranking, access control, cited answers via FastAPI.
3. **Evaluation** (done): Ragas harness (context precision/recall, faithfulness, answer relevancy, hit rate, citation accuracy, p95 latency) with Langfuse tracing.
4. **Advanced** (done): document versioning and incremental indexing, citation verification, query routing.

## Run it
Offline demo (in-memory stores, no Docker, no model downloads):
```bash
uvicorn app.api:app
curl -XPOST 'localhost:8000/ingest?directory=data/corpus' -H 'X-User-Roles: admin'   # admin only, confined to INGEST_ROOT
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
python -m app.evaluation.runner --golden data/golden_set_large.json   # deterministic metrics on data/golden_set.json
python -m app.evaluation.runner --ragas         # adds Ragas faithfulness + answer relevancy (needs ANTHROPIC_API_KEY, pip install .[eval])
```
Two golden sets: `golden_set.json` (16 questions) and `golden_set_large.json` (40, 14 documents). Reports: retrieval hit rate, context precision/recall, citation accuracy, answer correctness,
access violations, p95 latency. `reports/baseline_memory.json` (40 questions) is the baseline from the in-memory
backend (hashing embeddings, extractive answers). It is a smoke baseline only; re-run against the
full stack for real numbers. Set `LANGFUSE_PUBLIC_KEY`/`LANGFUSE_SECRET_KEY` to trace retrieval and
generation in Langfuse; tracing is a no-op otherwise.

## Advanced features
- **Versioning and incremental indexing** (`app/versioning.py`): `POST /ingest` hashes each source file; only new or changed documents are re-chunked and re-indexed, the version number is bumped, the old version is deleted from every store, and files removed from the manifest are dropped. The registry persists in `data/registry.json`. Every citation reports the document version.
- **Citation verification** (`app/verification.py`): each cited sentence is checked against its source (all numbers must appear in the source, and content-word overlap must clear a threshold). The response includes per-claim verdicts, `verified` on each citation and `fully_verified`.
- **Query routing** (`app/routing.py`): a TF-IDF knowledge-base router picks the KB(s) to search, only among KBs the caller may access, and falls back to searching everything when unsure. Pass `knowledge_base` to override.
- **Redis cache** (`app/cache.py`): keyed by question, roles and index generation, so cached answers never cross permission levels and are invalidated on any index change. Falls back to a local dict if Redis is unreachable.
