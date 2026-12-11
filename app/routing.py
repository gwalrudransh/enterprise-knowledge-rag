"""Query routing between knowledge bases.

Each KB gets a stemmed term profile built from its chunks. A query term votes for a KB
in proportion to that KB's share of the term across all KBs, weighted by how
discriminative the term is (IDF over KBs). The best KB(s) are searched; when no KB
is a clear winner the router returns None and the caller searches everything.
"""
import math
import re
from collections import Counter

from app.embeddings import tokenize
from app.ingestion.models import Chunk
from app.retrieval.base import allowed

STOP = set("""a an the and or of to in on for is are was were be by with as at from that this it its
what which who whom how do does did can could should would will may must i my me we our you your
there their they them about any all per each more most than then if not no yes get give""".split())


def _stem(t: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 4:
            return t[: -len(suf)]
    return t


def terms(text: str) -> list[str]:
    return [_stem(t) for t in tokenize(text) if t not in STOP and not t.isdigit()]


class KnowledgeBaseRouter:
    def __init__(self, min_score: float = 0.5, margin: float = 1.5):
        self.min_score, self.margin = min_score, margin
        self.profiles: dict[str, Counter] = {}
        self.kb_tags: dict[str, set[str]] = {}
        self.idf: dict[str, float] = {}
        self.totals: Counter = Counter()

    def fit(self, chunks: list[Chunk]) -> "KnowledgeBaseRouter":
        self.profiles, self.kb_tags = {}, {}
        for c in chunks:
            self.profiles.setdefault(c.knowledge_base, Counter()).update(terms(c.text))
            self.kb_tags.setdefault(c.knowledge_base, set()).update(c.access_tags)
        n = len(self.profiles)
        df = Counter(t for p in self.profiles.values() for t in p)
        self.idf = {t: math.log(1 + n / d) for t, d in df.items()}
        self.totals = Counter()
        for p in self.profiles.values():
            self.totals.update(p)
        return self

    def route(self, query: str, user_tags: set[str]) -> list[str] | None:
        """KB names to search, or None meaning 'search all accessible KBs'."""
        q = set(terms(query))
        scores = {}
        for kb, prof in self.profiles.items():
            if not allowed(list(self.kb_tags[kb]), user_tags):
                continue
            scores[kb] = sum(self.idf[t] * prof[t] / self.totals[t] for t in q if t in prof)
        ranked = sorted(scores.items(), key=lambda x: -x[1])
        if not ranked or ranked[0][1] < self.min_score:
            return None
        if len(ranked) > 1 and ranked[0][1] < self.margin * ranked[1][1]:
            return [ranked[0][0], ranked[1][0]]   # ambiguous: search the top two
        return [ranked[0][0]]
