# Citadel: Enterprise Knowledge Intelligence System

Ask questions across company documents (policies, SOPs, contracts, spreadsheets) and get answers
with **source-level citations** that are checked against the text they cite, with access control
enforced inside every search.

**Stack:** Python, FastAPI, PostgreSQL + pgvector, OpenSearch, Redis, Ragas, Langfuse, React + TypeScript.

| Ask with citations | Citation opens the source | Access control |
|---|---|---|
| ![ask](docs/screens/ask.png) | ![citation](docs/screens/citation.png) | ![restricted](docs/screens/ask_restricted.png) |

The same question as **Legal** returns a verified answer and highlights the contract page; as a plain **Employee** it returns "not found" and reveals nothing about the document.

## What it does
- **Ingestion**: PDF, DOCX, XLSX and HTML parsed into section-aware chunks carrying page/sheet/heading, version, content hash and access tags.
- **Hybrid retrieval**: BM25 (OpenSearch) plus dense vectors (pgvector), fused with Reciprocal Rank Fusion, then cross-encoder reranking.
- **Access control inside the query**: role filters are applied in each store, so restricted text never reaches the reranker, the LLM or the cache.
- **Citation verification**: every cited sentence is checked against its source (numbers must appear, content words must overlap); unsupported claims are flagged in the UI.
- **Abstention**: unrelated or restricted questions get "not found" instead of the nearest passage.
- **Versioning and incremental indexing**: only changed files are re-indexed, versions are bumped, removed files are dropped.
- **Query routing**: a TF-IDF router picks the right knowledge base among those the caller may read.
- **Evaluation**: hit rate, context precision/recall, citation accuracy, p95 latency, access violations, plus Ragas faithfulness and answer relevancy, with Langfuse tracing.
- **Audit log**: admins see every question, block and sync (`GET /audit`).

## Architecture
```mermaid
flowchart LR
  F[PDF / DOCX / XLSX / HTML] --> P[Parsers] --> C[Section-aware chunks<br/>page, version, hash, access tags]
  C --> IM[IndexManager<br/>hash diff + versions]
  IM --> PG[(pgvector<br/>dense)]
  IM --> OS[(OpenSearch<br/>BM25)]
  Q[Question] --> CA{Redis cache<br/>roles + index generation}
  CA -->|miss| R[KB router] --> H[Access-filtered hybrid search]
  PG --> H
  OS --> H
  H --> RRF[RRF fusion] --> X[Cross-encoder rerank] --> G[Relevance gate]
  G --> L[Claude answer with citations] --> V[Citation verifier] --> A[Response + verdicts + versions]
```
Stores sit behind a small interface, so the identical pipeline runs on in-memory stand-ins (tests, CI, offline demo) and on the real stack.

## Screens
| Home | Login |
|---|---|
| ![home](docs/screens/home.png) | ![login](docs/screens/login.png) |

| Library | Admin | Audit log |
|---|---|---|
| ![library](docs/screens/library.png) | ![admin](docs/screens/admin.png) | ![audit](docs/screens/audit.png) |

The UI is a dark "Midnight Console" theme in `frontend/` (React + Vite + TypeScript). A persona switcher (Employee, Finance, Legal, Executive, Admin) sends `X-User-Roles` so you can watch access control change what is retrievable.

## Run it
Offline demo (in-memory stores, no Docker, no model downloads):
```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make corpus                                   # 14 synthetic documents
INGEST_ROOT=$PWD uvicorn app.api:app &        # backend on :8000
curl -XPOST "localhost:8000/ingest?directory=$PWD/data/corpus" -H 'X-User-Roles: admin'
cd frontend && npm install && npm run dev     # http://localhost:5173
```
Full stack: `docker compose up -d`, set `BACKEND=postgres_opensearch` (pgvector + OpenSearch, bge-small embeddings, cross-encoder reranker). Set `ANTHROPIC_API_KEY` for Claude answers; without it the API returns an extractive answer.

Tests: `pytest` (31 tests, including access control, path-confinement, prompt-injection and abstention checks).

## Evaluation
```bash
python -m app.evaluation.runner --golden data/golden_set_large.json
python -m app.evaluation.runner --ragas        # adds Ragas metrics (needs ANTHROPIC_API_KEY, pip install .[eval])
```
Baseline on 40 golden questions over 14 synthetic documents (in-memory backend, hashing embeddings, extractive answers):

| Metric | Result |
|---|---|
| Retrieval hit rate | 1.00 |
| Context precision | 0.96 |
| Context recall | 1.00 |
| Citation accuracy | 0.92 |
| Routing accuracy | 1.00 |
| Access violations | 0 |
| p95 latency | under 2 ms |

These are a **smoke baseline on a small synthetic corpus**, not a quality claim. Re-run against the full stack and your own documents for real numbers.

## Security notes
Roles come from the `X-User-Roles` header, a stand-in for SSO/JWT. `/ingest` is admin-only and confined to `INGEST_ROOT`; retrieved text is wrapped in `<source>` tags and treated as untrusted by the system prompt; restricted documents return 404 so their existence is not revealed.

## Known limitations
- Login is a stand-in; no real SSO or token validation yet.
- Admin syncs a server folder; there is no browser file upload.
- Postgres, OpenSearch, Redis and the neural models are wired and unit-tested through interfaces but have not been exercised end-to-end in CI.
- The relevance gate is a word-overlap heuristic, not a learned model.
- The audit log is in memory and resets on restart.

## Implementation notes
- **Versioning and incremental indexing** (`app/versioning.py`): `POST /ingest` hashes each source file; only new or changed documents are re-chunked and re-indexed, the version number is bumped, the old version is deleted from every store, and files removed from the manifest are dropped. The registry persists in `data/registry.json`. Every citation reports the document version.
- **Citation verification** (`app/verification.py`): each cited sentence is checked against its source (all numbers must appear in the source, and content-word overlap must clear a threshold). The response includes per-claim verdicts, `verified` on each citation and `fully_verified`.
- **Query routing** (`app/routing.py`): a TF-IDF knowledge-base router picks the KB(s) to search, only among KBs the caller may access, and falls back to searching everything when unsure. Pass `knowledge_base` to override.
- **Redis cache** (`app/cache.py`): keyed by question, roles and index generation, so cached answers never cross permission levels and are invalidated on any index change. Falls back to a local dict if Redis is unreachable.
