import json
from pathlib import Path

import pytest

from app.api import build_retriever
from app.evaluation.metrics import context_precision, context_recall, hit_rate, p95
from app.evaluation.runner import evaluate_pipeline
from app.ingestion.models import Chunk
from app.ingestion.pipeline import ingest_directory
from app.retrieval.base import Hit
from scripts.generate_corpus import main as generate

GOLDEN = json.loads(Path("data/golden_set_large.json").read_text())


def hit(doc, text):
    return Hit(Chunk(doc_id=doc, chunk_index=0, text=text, source=doc), 1.0)


def test_metric_math():
    item = {"docs": ["a"], "facts": ["x y"]}
    hits = [hit("b", "nope"), hit("a", "has x y here")]
    assert hit_rate(hits, item) == 1.0
    assert context_precision(hits, item) == 0.5       # relevant at rank 2
    assert context_recall(hits, {"docs": ["a"], "facts": ["x y", "missing"]}) == 0.5
    assert p95([1.0] * 19 + [10.0]) >= 1.0


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    out = tmp_path_factory.mktemp("c"); generate(str(out))
    r = build_retriever("memory")
    chunks = ingest_directory(out)
    r.dense.index(chunks); r.sparse.index(chunks)
    from app.routing import KnowledgeBaseRouter
    return evaluate_pipeline(r, GOLDEN, router=KnowledgeBaseRouter().fit(chunks))


def test_baseline_quality_gate(report):
    s = report.summary
    assert s["access_violations"] == 0
    assert s["retrieval_hit_rate"] >= 0.8
    assert s["context_recall"] >= 0.8
    assert s["routing_accuracy"] >= 0.8
    assert s["p95_latency_s"] < 1.0
