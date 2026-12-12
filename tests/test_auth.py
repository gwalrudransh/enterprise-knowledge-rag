import time

import jwt
import pytest
from fastapi.testclient import TestClient

from app import api, auth
from scripts.generate_corpus import main as generate

SECRET = "x" * 40


@pytest.fixture
def client(tmp_path, monkeypatch):
    s = "app.config.settings."
    monkeypatch.setattr(s + "ingest_root", str(tmp_path))
    monkeypatch.setattr(s + "users_file", str(tmp_path / "users.json"))
    monkeypatch.setattr(s + "jwt_secret", SECRET)
    monkeypatch.setattr(s + "auth_mode", "jwt")
    auth._fails.clear()
    generate(str(tmp_path / "c"))
    auth.save_user("admin@x.test", "pw-admin", ["admin"])
    auth.save_user("lena@x.test", "pw-lena", ["legal"])
    auth.save_user("emp@x.test", "pw-emp", [])
    api._state = api.build_state("memory", registry_path=None)
    c = TestClient(api.app)
    tok = c.post("/auth/login", json={"email": "admin@x.test", "password": "pw-admin"}).json()["token"]
    c.post("/ingest", params={"directory": str(tmp_path / "c")}, headers={"Authorization": f"Bearer {tok}"})
    return c


def bearer(c, email, pw):
    return {"Authorization": "Bearer " + c.post("/auth/login", json={"email": email, "password": pw}).json()["token"]}


def test_password_is_hashed_not_stored(tmp_path, client):
    raw = (tmp_path / "users.json").read_text()
    assert "pw-admin" not in raw and "salt" in raw


def test_login_success_and_failure(client):
    ok = client.post("/auth/login", json={"email": "LENA@x.test", "password": "pw-lena"})
    assert ok.status_code == 200 and ok.json()["roles"] == ["legal"]
    assert client.post("/auth/login", json={"email": "lena@x.test", "password": "nope"}).status_code == 401
    assert client.post("/auth/login", json={"email": "ghost@x.test", "password": "nope"}).status_code == 401


def test_login_is_rate_limited(client):
    for _ in range(5):
        client.post("/auth/login", json={"email": "emp@x.test", "password": "bad"})
    assert client.post("/auth/login", json={"email": "emp@x.test", "password": "pw-emp"}).status_code == 429


def test_roles_come_from_the_token_not_the_header(client):
    q = {"question": "What is the supplier liability cap?"}
    legal = bearer(client, "lena@x.test", "pw-lena")
    assert client.post("/query", json=q, headers=legal).json()["has_sources"] is True
    emp = bearer(client, "emp@x.test", "pw-emp")
    # claiming admin/legal in the header must not elevate a token holder
    r = client.post("/query", json=q, headers={**emp, "X-User-Roles": "admin,legal"}).json()
    assert r["has_sources"] is False
    assert client.post("/ingest", params={"directory": "."}, headers={**emp, "X-User-Roles": "admin"}).status_code == 403


def test_jwt_mode_rejects_anonymous_and_header_only_requests(client):
    assert client.get("/documents").status_code == 401
    assert client.get("/documents", headers={"X-User-Roles": "admin"}).status_code == 401


@pytest.mark.parametrize("make", [
    lambda: jwt.encode({"sub": "a", "roles": ["admin"], "iss": "citadel", "exp": time.time() + 60}, "wrong-key" * 5, algorithm="HS256"),
    lambda: jwt.encode({"sub": "a", "roles": ["admin"], "iss": "citadel", "exp": time.time() - 10}, SECRET, algorithm="HS256"),
    lambda: jwt.encode({"sub": "a", "roles": ["admin"], "iss": "evil", "exp": time.time() + 60}, SECRET, algorithm="HS256"),
    lambda: jwt.encode({"sub": "a", "roles": ["admin"], "iss": "citadel"}, SECRET, algorithm="HS256"),          # no exp
    lambda: jwt.encode({"sub": "a", "roles": ["admin"], "iss": "citadel", "exp": time.time() + 60}, None, algorithm="none"),
], ids=["bad-signature", "expired", "wrong-issuer", "no-exp", "alg-none"])
def test_bad_tokens_are_rejected(client, make):
    assert client.get("/documents", headers={"Authorization": f"Bearer {make()}"}).status_code == 401


def test_audit_log_records_the_verified_identity(client):
    client.post("/query", json={"question": "How many days of annual leave do I get?"}, headers=bearer(client, "emp@x.test", "pw-emp"))
    ev = client.get("/audit", headers=bearer(client, "admin@x.test", "pw-admin")).json()
    assert any(e["roles"] == "emp@x.test" and e["kind"] == "query" for e in ev)


def test_login_unavailable_without_a_secret(client, monkeypatch):
    monkeypatch.setattr("app.config.settings.jwt_secret", "")
    assert client.post("/auth/login", json={"email": "lena@x.test", "password": "pw-lena"}).status_code == 503


def test_demo_seed_creates_accounts_documents_and_working_login(tmp_path, monkeypatch):
    s = "app.config.settings."
    monkeypatch.setattr(s + "users_file", str(tmp_path / "users.json"))
    monkeypatch.setattr(s + "jwt_secret", "")
    monkeypatch.setattr(s + "auth_mode", "jwt")
    monkeypatch.setattr(s + "seed_demo", True)
    monkeypatch.setattr(s + "ingest_root", str(tmp_path))
    api._state = api.build_state("memory", registry_path=None)
    from app import demo
    info = demo.seed(api._state, str(tmp_path / "corpus"))
    assert info["documents"] == 14 and info["chunks"] > 20
    c = TestClient(api.app)
    tok = c.post("/auth/login", json={"email": "legal@citadel.dev", "password": demo.DEMO_PASSWORD}).json()["token"]
    r = c.post("/query", json={"question": "What is the supplier liability cap?"}, headers={"Authorization": f"Bearer {tok}"}).json()
    assert r["has_sources"] and "2 million" in r["answer"]


def test_demo_seeds_lazily_on_first_login_from_committed_corpus(tmp_path, monkeypatch):
    s = "app.config.settings."
    monkeypatch.setattr(s + "users_file", str(tmp_path / "users.json"))
    monkeypatch.setattr(s + "jwt_secret", "y" * 40)
    monkeypatch.setattr(s + "auth_mode", "jwt")
    monkeypatch.setattr(s + "seed_demo", True)
    monkeypatch.setattr(s + "backend", "memory")
    from app import demo
    monkeypatch.setattr(demo, "_seeded", False)
    monkeypatch.setattr(api, "_state", None)
    c = TestClient(api.app)                    # no startup event is relied on
    r = c.post("/auth/login", json={"email": "admin@citadel.dev", "password": demo.DEMO_PASSWORD})
    assert r.status_code == 200
    docs = c.get("/documents", headers={"Authorization": "Bearer " + r.json()["token"]}).json()
    assert len(docs) == 14


def test_vercel_entrypoint_serves_api_with_and_without_prefix():
    from app.vercel_app import app as root
    c = TestClient(root)
    assert c.get("/health").json() == {"status": "ok"}
    assert c.get("/api/health").json() == {"status": "ok"}
