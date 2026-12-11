from app.embeddings import tokenize

from .base import Hit


class CrossEncoderReranker:
    """Scores (query, passage) pairs jointly with a cross-encoder."""

    def __init__(self, model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        from sentence_transformers import CrossEncoder  # lazy: heavy import
        self.model = CrossEncoder(model)

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        if not hits:
            return hits
        scores = self.model.predict([(query, h.chunk.text) for h in hits])
        return sorted((Hit(h.chunk, float(s)) for h, s in zip(hits, scores)), key=lambda h: -h.score)


class OverlapReranker:
    """Dependency-free stand-in: fraction of query terms found in the passage."""

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        q = set(tokenize(query))
        return sorted((Hit(h.chunk, len(q & set(tokenize(h.chunk.text))) / (len(q) or 1))
                       for h in hits), key=lambda h: -h.score)
