---
name: rag-architecture
description: Use when designing or restructuring this RAG system's ingestion, retrieval, reranking or generation components.
---
# RAG architecture (this repo)
- Pipeline: `app/ingestion` (parse, chunk) -> `app/versioning.IndexManager` -> stores (`app/retrieval/*`) -> `HybridRetriever` (RRF, rerank) -> `app/generation` -> `app/verification`.
- Every store implements `index`, `search(query, k, user_tags, knowledge_base)` and `delete_doc`. Add new backends behind that interface and give them an in-memory twin for tests.
- Keep modules single-purpose: no store imports from generation, no API logic in retrieval. Heavy imports (torch, opensearch, psycopg) stay lazy or in the backend module.
- Config lives in `app/config.py` only. Chunks carry: doc_id, page/sheet/heading, version, access_tags, knowledge_base, content_hash.
- Before changing behaviour, run `python -m app.evaluation.runner --golden data/golden_set_large.json` and compare to `reports/baseline_memory.json`.
