"""FastAPI service. Roles come from the X-User-Roles header (stand-in for real SSO/JWT)."""
import dataclasses
import time
from collections import deque
from dataclasses import dataclass, field

from pathlib import Path

import re

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.auth import authenticate, issue_token, verify_token
from app.cache import QueryCache
from app.config import settings
from app.embeddings import HashingEmbedder
from app.generation import answer_question
from app.relevance import filter_relevant
from app.retrieval.base import ALL_EMPLOYEES, allowed
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.memory import InMemoryBM25, InMemoryVectorStore
from app.retrieval.rerank import OverlapReranker
from app.routing import KnowledgeBaseRouter
from app.verification import verify_answer
from app.versioning import IndexManager

app = FastAPI(title="Enterprise Knowledge Intelligence System")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","),
                   allow_methods=["*"], allow_headers=["*"])


def build_retriever(backend: str = "memory") -> HybridRetriever:
    if backend == "postgres_opensearch":
        from app.embeddings import SentenceTransformerEmbedder
        from app.retrieval.opensearch_store import OpenSearchBM25
        from app.retrieval.pgvector_store import PgVectorStore
        from app.retrieval.rerank import CrossEncoderReranker
        return HybridRetriever(PgVectorStore(settings.database_url, SentenceTransformerEmbedder()),
                               OpenSearchBM25(settings.opensearch_url), CrossEncoderReranker())
    return HybridRetriever(InMemoryVectorStore(HashingEmbedder()), InMemoryBM25(), OverlapReranker())


@dataclass
class State:
    retriever: HybridRetriever
    index: IndexManager
    router: KnowledgeBaseRouter
    cache: QueryCache
    audit: deque = field(default_factory=lambda: deque(maxlen=500))   # newest first, in memory


def log_event(st: "State", tags: set[str], kind: str, text: str, result: str) -> None:
    """Append an audit event. kind: query | sync | access; result: verified | flagged | blocked | sync | no_answer."""
    who = getattr(tags, "user", None) or ",".join(sorted(tags - {ALL_EMPLOYEES})) or "employee"
    st.audit.appendleft({"ts": time.time(), "roles": who, "kind": kind, "text": text, "result": result})


def build_state(backend: str = "memory", registry_path: str | None = "data/registry.json",
                redis_url: str | None = None) -> State:
    r = build_retriever(backend)
    return State(r, IndexManager([r.dense, r.sparse], registry_path),
                 KnowledgeBaseRouter(), QueryCache(redis_url))


_state: State | None = None


def get_state() -> State:
    global _state
    if _state is None:
        # In-memory stores are empty after a restart, so the registry must not persist with them.
        reg = None if settings.backend == "memory" else "data/registry.json"
        _state = build_state(settings.backend, registry_path=reg, redis_url=settings.redis_url)
    if settings.seed_demo:
        from app.demo import ensure_seeded
        ensure_seeded(_state)
    return _state


class Tags(set):
    """The caller's role tags; .user is the verified identity when a token was used."""
    user: str | None = None


def user_tags(authorization: str = Header(default=""), x_user_roles: str = Header(default="")) -> Tags:
    if authorization.lower().startswith("bearer "):
        claims = verify_token(authorization[7:].strip())
        t = Tags({ALL_EMPLOYEES} | {str(r) for r in claims.get("roles", [])})
        t.user = claims["sub"]
        return t
    if settings.auth_mode == "jwt":
        raise HTTPException(401, "authentication required")
    return Tags({ALL_EMPLOYEES} | {r.strip() for r in x_user_roles.split(",") if r.strip()})


class Login(BaseModel):
    email: str
    password: str


@app.post("/auth/login")
def login(body: Login, st: State = Depends(get_state)):   # get_state seeds the demo accounts on first use
    user = authenticate(body.email, body.password)
    if not user:
        raise HTTPException(401, "invalid email or password")
    return {"token": issue_token(user["email"], user["roles"]), "email": user["email"], "roles": user["roles"],
            "expires_in": settings.jwt_ttl_minutes * 60}


@app.get("/auth/me")
def me(tags: Tags = Depends(user_tags)):
    return {"email": tags.user, "roles": sorted(tags - {ALL_EMPLOYEES})}


class Query(BaseModel):
    question: str
    knowledge_base: str | None = None   # explicit override; otherwise the router decides
    top_k: int = 5


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest")
def ingest(directory: str, tags: set[str] = Depends(user_tags), st: State = Depends(get_state)):
    """Incremental: only new/changed documents are re-indexed; removed ones are deleted.
    Admin only, and confined to settings.ingest_root (no path traversal)."""
    if "admin" not in tags:
        log_event(st, tags, "access", f"Tried to sync {directory}. Blocked: admin role required.", "blocked")
        raise HTTPException(403, "admin role required")
    root, target = Path(settings.ingest_root).resolve(), Path(directory).resolve()
    if root != target and root not in target.parents:
        raise HTTPException(400, "directory outside the allowed ingest root")
    if not (target / "manifest.json").is_file():
        raise HTTPException(400, "manifest.json not found")
    res = st.index.sync(target)
    st.router.fit(st.index.all_chunks())
    if res.changed:
        st.cache.invalidate()
    log_event(st, tags, "sync", f"Synced {directory}: {len(res.added)} added, {len(res.updated)} updated, {len(res.removed)} removed.", "sync")
    return dataclasses.asdict(res)


ALLOWED_UPLOADS = {".pdf", ".docx", ".xlsx", ".html", ".htm"}


@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...), knowledge_base: str = Form(...), access_tags: str = Form("all_employees"),
                          tags: set[str] = Depends(user_tags), st: State = Depends(get_state)):
    """Admin only. Saves one file under settings.upload_dir and indexes it (new version if the name exists)."""
    if "admin" not in tags:
        log_event(st, tags, "access", "Tried to upload a document. Blocked: admin role required.", "blocked")
        raise HTTPException(403, "admin role required")
    name = re.sub(r"[^A-Za-z0-9._-]", "_", Path(file.filename or "").name)
    if Path(name).suffix.lower() not in ALLOWED_UPLOADS or name.startswith("."):
        raise HTTPException(400, "unsupported file type (pdf, docx, xlsx, html)")
    kb = re.sub(r"[^a-z0-9_-]", "", knowledge_base.lower())
    atags = [t.strip() for t in access_tags.split(",") if t.strip()] or [ALL_EMPLOYEES]
    if not kb:
        raise HTTPException(400, "knowledge_base is required")
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"file larger than {settings.max_upload_mb} MB")
    root, dest_dir = Path(settings.ingest_root).resolve(), Path(settings.upload_dir).resolve()
    if root != dest_dir and root not in dest_dir.parents:
        raise HTTPException(500, "upload_dir must be inside ingest_root")
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / name
    dest.write_bytes(data)
    try:
        res = st.index.add_file(dest, kb, atags)
    except Exception:
        dest.unlink(missing_ok=True)
        raise HTTPException(422, "could not read this file (corrupt or password-protected?)")
    st.router.fit(st.index.all_chunks())
    if res.changed:
        st.cache.invalidate()
    log_event(st, tags, "sync", f"Uploaded {name} to {kb}: {'new version' if res.updated else 'added' if res.added else 'unchanged'}.", "sync")
    return dataclasses.asdict(res)


@app.post("/query")
def query(q: Query, tags: set[str] = Depends(user_tags), st: State = Depends(get_state)):
    cached = st.cache.get(q.question, tags, q.knowledge_base, q.top_k)
    if cached:
        log_event(st, tags, "query", q.question, _result_of(cached))
        return {**cached, "cached": True}
    kbs = [q.knowledge_base] if q.knowledge_base else st.router.route(q.question, tags)
    if kbs:
        seen: dict[str, object] = {}
        for kb in kbs:
            for h in st.retriever.search(q.question, tags, q.top_k, kb):
                seen.setdefault(h.id, h)
        hits = sorted(seen.values(), key=lambda h: -h.score)[: q.top_k]
    else:
        hits = st.retriever.search(q.question, tags, q.top_k)
    hits = filter_relevant(q.question, hits, settings.min_relevance)
    answer = answer_question(q.question, hits)
    checks, answer = verify_answer(answer, hits) if hits else ([], answer)
    out = {**answer.dict(), "routed_to": kbs or "all",
           "verification": [dataclasses.asdict(c) for c in checks],
           "fully_verified": bool(checks) and all(c.supported for c in checks),
           "has_sources": bool(answer.citations)}
    st.cache.set(q.question, tags, q.knowledge_base, q.top_k, out)
    log_event(st, tags, "query", q.question, _result_of(out))
    return {**out, "cached": False}


def _result_of(out: dict) -> str:
    if not out["has_sources"]:
        return "no_answer"
    return "verified" if out["fully_verified"] else "flagged"


@app.get("/documents")
def list_documents(tags: set[str] = Depends(user_tags), st: State = Depends(get_state)):
    """Documents the caller may see, with version and knowledge base. Admins see every document's
    metadata (to manage it); reading content still requires the document's access tags."""
    return [{"doc_id": d, "version": r["version"], "knowledge_base": r["knowledge_base"],
             "chunks": r["chunks"], "access_tags": r["access_tags"]}
            for d, r in sorted(st.index.registry.items()) if "admin" in tags or allowed(r["access_tags"], tags)]


@app.get("/documents/{doc_id}")
def get_document(doc_id: str, tags: set[str] = Depends(user_tags), st: State = Depends(get_state)):
    chunks = st.index.chunks_by_doc.get(doc_id)
    # 404 (not 403) for restricted documents, so their existence is not revealed
    if not chunks or not allowed(chunks[0].access_tags, tags):
        log_event(st, tags, "access", f"Opened {doc_id}. Blocked: not found or restricted.", "blocked")
        raise HTTPException(404, "document not found")
    return {"doc_id": doc_id, "version": chunks[0].version, "source": chunks[0].source,
            "knowledge_base": chunks[0].knowledge_base,
            "chunks": [{"index": c.chunk_index, "text": c.text, "page": c.page,
                        "sheet": c.sheet, "heading": c.heading} for c in chunks]}


@app.get("/audit")
def audit_log(tags: set[str] = Depends(user_tags), st: State = Depends(get_state)):
    """Recent questions, blocks and syncs, newest first. Admin only."""
    if "admin" not in tags:
        raise HTTPException(403, "admin role required")
    return list(st.audit)
