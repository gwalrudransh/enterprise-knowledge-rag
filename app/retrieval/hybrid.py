"""Hybrid retrieval: BM25 + dense, fused with Reciprocal Rank Fusion, then reranked."""
from app.observability import observe

from .base import Hit, Store


def rrf(rankings: list[list[Hit]], k: int = 60) -> list[Hit]:
    scores: dict[str, float] = {}
    by_id: dict[str, Hit] = {}
    for ranking in rankings:
        for rank, h in enumerate(ranking, start=1):
            scores[h.id] = scores.get(h.id, 0.0) + 1.0 / (k + rank)
            by_id[h.id] = h
    return [Hit(by_id[i].chunk, s) for i, s in sorted(scores.items(), key=lambda x: -x[1])]


class HybridRetriever:
    def __init__(self, dense: Store, sparse: Store, reranker=None, candidates: int = 30):
        self.dense, self.sparse, self.reranker, self.candidates = dense, sparse, reranker, candidates

    @observe(name="retrieve", as_type="retriever")
    def search(self, query: str, user_tags: set[str], top_k: int = 5,
               knowledge_base: str | None = None) -> list[Hit]:
        d = self.dense.search(query, self.candidates, user_tags, knowledge_base)
        s = self.sparse.search(query, self.candidates, user_tags, knowledge_base)
        fused = rrf([d, s])[: self.candidates]
        if self.reranker:
            fused = self.reranker.rerank(query, fused)
        return fused[:top_k]
