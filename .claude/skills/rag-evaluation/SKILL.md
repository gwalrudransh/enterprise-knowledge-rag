---
name: rag-evaluation
description: Use when building or extending evaluation datasets and metrics for retrieval and answer quality.
---
# RAG evaluation
- Golden sets: `data/golden_set.json`, `data/golden_set_large.json`. Items: question, facts (exact strings expected in the answer/context), docs (expected doc_ids), roles, optional `forbidden_docs` (access test) or `unanswerable`.
- Deterministic metrics in `app/evaluation/metrics.py`: hit rate, context precision (rank-weighted), context recall, citation accuracy, p95 latency; routing accuracy and access violations in `runner.py`.
- LLM-judged metrics (Ragas faithfulness, answer relevancy) via `--ragas`; they need a key and are non-deterministic, so never gate CI on them.
- New documents must come with golden items (see `scripts/extra_docs.py`, which generates both).
- Report honestly: baselines on the synthetic corpus are smoke tests, not quality claims. Do not tune the system against the golden set and then quote it as a result.
