"""Deterministic retrieval/citation metrics computed against the golden set."""
import statistics
from dataclasses import dataclass, field

from app.retrieval.base import Hit


def _norm(s: str) -> str:
    return s.lower().replace(",", "")


def chunk_is_relevant(hit: Hit, item: dict) -> bool:
    """Relevant = from an expected doc and contains at least one expected fact."""
    c = hit.chunk
    return c.doc_id in item["docs"] and any(_norm(f) in _norm(c.text) for f in item["facts"])


def hit_rate(hits: list[Hit], item: dict) -> float:
    return float(any(chunk_is_relevant(h, item) for h in hits))


def context_precision(hits: list[Hit], item: dict) -> float:
    """Rank-weighted precision (average precision over relevant positions)."""
    rel, seen, total = 0, 0.0, 0
    for i, h in enumerate(hits, 1):
        if chunk_is_relevant(h, item):
            rel += 1
            seen += rel / i
            total += 1
    return seen / total if total else 0.0


def context_recall(hits: list[Hit], item: dict) -> float:
    """Share of expected facts present anywhere in the retrieved context."""
    ctx = _norm(" ".join(h.chunk.text for h in hits))
    return sum(_norm(f) in ctx for f in item["facts"]) / len(item["facts"])


def citation_accuracy(citations: list, item: dict) -> float:
    """Share of citations that point at an expected doc and support an expected fact."""
    if not citations:
        return 0.0
    ok = sum(c.doc_id in item["docs"] and any(_norm(f) in _norm(c.snippet) for f in item["facts"])
             for c in citations)
    return ok / len(citations)


def p95(values: list[float]) -> float:
    if len(values) < 2:
        return values[0] if values else 0.0
    return statistics.quantiles(values, n=100, method="inclusive")[94]


@dataclass
class Report:
    per_question: list[dict] = field(default_factory=list)
    summary: dict = field(default_factory=dict)
