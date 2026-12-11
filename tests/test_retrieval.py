from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import api
from app.embeddings import HashingEmbedder
from app.generation import answer_question
from app.ingestion.pipeline import ingest_directory
from app.retrieval.hybrid import HybridRetriever, rrf
from app.retrieval.base import Hit, ALL_EMPLOYEES
from app.retrieval.memory import InMemoryBM25, InMemoryVectorStore
from app.retrieval.rerank import OverlapReranker
from scripts.generate_corpus import main as generate

ADMIN = {"X-User-Roles": "admin"}
EMP = {ALL_EMPLOYEES}
LEGAL = {ALL_EMPLOYEES, "legal"}


@pytest.fixture(scope="module")
def retriever(tmp_path_factory):
    out = tmp_path_factory.mktemp("c"); generate(str(out))
    chunks = ingest_directory(Path(out))
    r = HybridRetriever(InMemoryVectorStore(HashingEmbedder()), InMemoryBM25(), OverlapReranker())
    r.dense.index(chunks); r.sparse.index(chunks)
    return r


def test_finds_right_policy(retriever):
    top = retriever.search("How many days of annual leave do employees get?", EMP, 3)[0]
    assert top.chunk.doc_id == "hr_leave_policy" and "24 days" in top.chunk.text


def test_access_control_hides_contract(retriever):
    q = "What is the supplier liability cap in the Acme contract?"
    assert all(h.chunk.doc_id != "legal_vendor_contract" for h in retriever.search(q, EMP, 10))
    assert retriever.search(q, LEGAL, 1)[0].chunk.doc_id == "legal_vendor_contract"


def test_knowledge_base_filter(retriever):
    hits = retriever.search("password rotation", EMP, 5, knowledge_base="it")
    assert hits and all(h.chunk.knowledge_base == "it" for h in hits)


def test_rrf_prefers_docs_ranked_by_both():
    def h(i):
        from app.ingestion.models import Chunk
        return Hit(Chunk(doc_id=i, chunk_index=0, text=i, source=i), 1.0)
    fused = rrf([[h("a"), h("b")], [h("c"), h("a")]])
    assert fused[0].id == "a:0"


def test_answer_cites_sources_and_handles_no_hits(retriever):
    hits = retriever.search("incident reporting time", EMP, 3)
    ans = answer_question("incident reporting time", hits, llm=lambda q, h: "Within 1 hour [1].")
    assert ans.citations and ans.citations[0].doc_id == hits[0].chunk.doc_id
    assert "could not find" in answer_question("x", []).answer


def test_api_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.settings.ingest_root", str(tmp_path))
    generate(str(tmp_path / "c"))
    api._state = api.build_state("memory", registry_path=None)
    c = TestClient(api.app)
    assert c.post("/ingest", params={"directory": str(tmp_path / "c")}, headers=ADMIN).json()["chunks_indexed"] > 5
    body = {"question": "What is the supplier liability cap?"}
    plain = c.post("/query", json=body).json()
    legal = c.post("/query", json=body, headers={"X-User-Roles": "legal"}).json()
    assert all(x["doc_id"] != "legal_vendor_contract" for x in plain["citations"])
    assert any(x["doc_id"] == "legal_vendor_contract" for x in legal["citations"])
