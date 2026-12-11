---
name: hybrid-retrieval
description: Use when changing dense, BM25, fusion, metadata filtering or reranking in this repo.
---
# Hybrid retrieval
- Dense = pgvector (`pgvector_store.py`), sparse = OpenSearch BM25 (`opensearch_store.py`); in-memory twins in `memory.py`.
- Fuse with Reciprocal Rank Fusion (`hybrid.rrf`, k=60), take the top `candidates`, then rerank with the cross-encoder (`rerank.py`).
- Access and knowledge-base filters must be applied INSIDE each store query (SQL `access_tags && ...`, OpenSearch `terms` filter), never after retrieval.
- Over-fetch candidates (30) so filtering and fusion still leave enough for top_k.
- Any change to retrieval needs a before/after eval run (hit rate, context precision/recall) and a test in `tests/test_retrieval.py`.
