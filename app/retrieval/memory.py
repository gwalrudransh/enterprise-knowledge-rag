"""In-memory stores for tests and offline demos. Same interface as the real ones."""
import math
from collections import Counter

from app.embeddings import Embedder, tokenize
from app.ingestion.models import Chunk

from .base import Hit, allowed, chunk_id


def _visible(c: Chunk, user_tags, kb):
    return allowed(c.access_tags, user_tags) and (kb is None or c.knowledge_base == kb)


class InMemoryVectorStore:
    def __init__(self, embedder: Embedder):
        self.embedder, self.rows = embedder, {}

    def index(self, chunks: list[Chunk]) -> None:
        for c, v in zip(chunks, self.embedder.embed([c.text for c in chunks])):
            self.rows[chunk_id(c)] = (c, v)

    def delete_doc(self, doc_id: str) -> None:
        self.rows = {i: r for i, r in self.rows.items() if r[0].doc_id != doc_id}

    def search(self, query, k, user_tags, knowledge_base=None):
        q = self.embedder.embed([query])[0]
        hits = [Hit(c, sum(a * b for a, b in zip(q, v)))
                for c, v in self.rows.values() if _visible(c, user_tags, knowledge_base)]
        return sorted(hits, key=lambda h: -h.score)[:k]


class InMemoryBM25:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b, self.docs = k1, b, {}

    def index(self, chunks: list[Chunk]) -> None:
        for c in chunks:
            self.docs[chunk_id(c)] = (c, Counter(tokenize(c.text)))

    def delete_doc(self, doc_id: str) -> None:
        self.docs = {i: d for i, d in self.docs.items() if d[0].doc_id != doc_id}

    def search(self, query, k, user_tags, knowledge_base=None):
        vis = [(c, tf) for c, tf in self.docs.values() if _visible(c, user_tags, knowledge_base)]
        if not vis:
            return []
        n = len(vis)
        avgdl = sum(sum(tf.values()) for _, tf in vis) / n
        hits = []
        for c, tf in vis:
            dl, score = sum(tf.values()), 0.0
            for t in set(tokenize(query)):
                df = sum(1 for _, o in vis if t in o)
                if not df:
                    continue
                idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
                f = tf.get(t, 0)
                score += idf * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / avgdl))
            if score > 0:
                hits.append(Hit(c, score))
        return sorted(hits, key=lambda h: -h.score)[:k]
