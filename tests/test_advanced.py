import json
import shutil

import pytest
from fastapi.testclient import TestClient

from app import api
from app.generation import Answer, Citation
from app.ingestion.models import Chunk
from app.retrieval.base import ALL_EMPLOYEES, Hit
from app.verification import verify_answer
from scripts.generate_corpus import main as generate


ADMIN = {"X-User-Roles": "admin"}


@pytest.fixture(autouse=True)
def _root(tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.settings.ingest_root", str(tmp_path))


@pytest.fixture
def corpus(tmp_path):
    generate(str(tmp_path / "c"))
    return tmp_path / "c"


@pytest.fixture
def client(tmp_path):
    api._state = api.build_state("memory", registry_path=str(tmp_path / "reg.json"))
    return TestClient(api.app)


def test_incremental_indexing_and_versioning(client, corpus):
    first = client.post("/ingest", params={"directory": str(corpus)}, headers=ADMIN).json()
    assert len(first["added"]) == 14 and not first["updated"]
    again = client.post("/ingest", params={"directory": str(corpus)}, headers=ADMIN).json()
    assert not again["added"] and not again["updated"] and len(again["unchanged"]) == 14
    # edit one policy: only that doc is re-indexed, version bumps, old text disappears
    p = corpus / "hr_remote_work.html"
    p.write_text(p.read_text().replace("3 days per week", "2 days per week"))
    upd = client.post("/ingest", params={"directory": str(corpus)}, headers=ADMIN).json()
    assert upd["updated"] == ["hr_remote_work"] and len(upd["unchanged"]) == 13
    r = client.post("/query", json={"question": "How many days per week can I work remotely?"}).json()
    assert "2 days per week" in r["answer"] and "3 days per week" not in r["answer"]
    assert r["citations"][0]["version"] == 2
    # remove a file: it is deleted from the index
    m = json.loads((corpus / "manifest.json").read_text())
    (corpus / "manifest.json").write_text(json.dumps([x for x in m if x["file"] != "hr_remote_work.html"]))
    assert client.post("/ingest", params={"directory": str(corpus)}, headers=ADMIN).json()["removed"] == ["hr_remote_work"]


def test_registry_persists_across_restarts(tmp_path, corpus):
    reg = str(tmp_path / "reg.json")
    api._state = api.build_state("memory", registry_path=reg)
    TestClient(api.app).post("/ingest", params={"directory": str(corpus)}, headers=ADMIN)
    api._state = api.build_state("memory", registry_path=reg)       # simulated restart
    res = TestClient(api.app).post("/ingest", params={"directory": str(corpus)}, headers=ADMIN).json()
    assert len(res["unchanged"]) == 14 and not res["added"]


def test_routing(client, corpus):
    client.post("/ingest", params={"directory": str(corpus)}, headers=ADMIN)
    cases = {"How do I rotate my password and enable MFA?": "it",
             "What is the annual leave allowance?": "hr",
             "What hotel reimbursement limit applies to travel?": "finance"}
    for q, kb in cases.items():
        assert client.post("/query", json={"question": q}).json()["routed_to"][0] == kb
    legal_q = "What is the payment term and liability in the vendor agreement?"
    assert "legal" not in client.post("/query", json={"question": legal_q}).json()["routed_to"]
    assert "legal" in client.post("/query", json={"question": legal_q},
                                  headers={"X-User-Roles": "legal"}).json()["routed_to"]


def test_cache_hit_and_invalidation_on_change(client, corpus):
    client.post("/ingest", params={"directory": str(corpus)}, headers=ADMIN)
    body = {"question": "How long is parental leave for primary caregivers?"}
    assert client.post("/query", json=body).json()["cached"] is False
    assert client.post("/query", json=body).json()["cached"] is True
    p = corpus / "hr_leave_policy.docx"; shutil.copy(p, p.with_suffix(".bak"))
    from docx import Document
    d = Document(str(p)); d.add_paragraph("Extra note."); d.save(str(p))
    client.post("/ingest", params={"directory": str(corpus)}, headers=ADMIN)
    assert client.post("/query", json=body).json()["cached"] is False


def test_cache_does_not_leak_across_roles(client, corpus):
    client.post("/ingest", params={"directory": str(corpus)}, headers=ADMIN)
    body = {"question": "What is the supplier liability cap in the Acme contract?"}
    legal = client.post("/query", json=body, headers={"X-User-Roles": "legal"}).json()
    plain = client.post("/query", json=body).json()
    assert any(c["doc_id"] == "legal_vendor_contract" for c in legal["citations"])
    assert not any(c["doc_id"] == "legal_vendor_contract" for c in plain["citations"])


def _hit(text):
    return Hit(Chunk(doc_id="d", chunk_index=0, text=text, source="d.pdf"), 1.0)


def _ans(text, n=1):
    return Answer(text, [Citation(n, "d", "d.pdf", "doc", "", 1)])


def test_verification_accepts_supported_claim():
    hits = [_hit("Passwords must be at least 14 characters and rotated every 180 days.")]
    checks, ans = verify_answer(_ans("Passwords must be 14 characters and rotated every 180 days [1]."), hits)
    assert all(c.supported for c in checks) and ans.citations[0].verified


def test_verification_flags_wrong_number_and_missing_citation():
    hits = [_hit("Passwords must be at least 14 characters and rotated every 180 days.")]
    checks, ans = verify_answer(_ans("Passwords must be rotated every 90 days [1]."), hits)
    assert not checks[0].supported and "numbers" in checks[0].reason and not ans.citations[0].verified
    checks, _ = verify_answer(_ans("Passwords are rotated regularly."), hits)
    assert checks[0].reason == "no citation"


def test_extractive_answer_cites_every_sentence_and_verifies(client, corpus):
    client.post("/ingest", params={"directory": str(corpus)}, headers=ADMIN)
    r = client.post("/query", json={"question": "How many days of annual leave do employees get?"}).json()
    assert r["fully_verified"] is True and r["citations"][0]["verified"] is True


def test_claim_splitting_keeps_marker_with_its_sentence():
    from app.verification import split_claims
    assert split_claims("A is 1. [1] B is 2. [2]") == ["A is 1. [1]", "B is 2. [2]"]
    assert split_claims("A is 1 [1]. B is 2 [2].") == ["A is 1 [1].", "B is 2 [2]."]
