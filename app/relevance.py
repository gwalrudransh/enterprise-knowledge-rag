"""Abstention gate: drop retrieved passages that share too little with the question.
Rankers always return *something*; without this an unanswerable or out-of-scope question
would be answered with the nearest unrelated passage."""
from app.retrieval.base import Hit
from app.routing import terms


def overlap(question: str, text: str) -> float:
    q = set(terms(question))
    return len(q & set(terms(text))) / len(q) if q else 0.0


def filter_relevant(question: str, hits: list[Hit], min_overlap: float) -> list[Hit]:
    return [h for h in hits if overlap(question, h.chunk.text) >= min_overlap]
