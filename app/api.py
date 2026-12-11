"""FastAPI service. Roles come from the X-User-Roles header (stand-in for real SSO/JWT)."""
import dataclasses
from dataclasses import dataclass

from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from app.cache import QueryCache
from app.config import settings
from app.embeddings import HashingEmbedder
from app.generation import answer_question
from app.retrieval.base import ALL_EMPLOYEES
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.memory import InMemoryBM25, InMemoryVectorStore
from app.retrieval.rerank import OverlapReranker
from app.routing import KnowledgeBaseRouter
from app.verification import verify_answer
from app.versioning import IndexManager

app = FastAPI(title="Enterprise Knowledge Intelligence System")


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


def build_state(backend: str = "memory", registry_path: str | None = "data/registry.json",
                redis_url: str | None = None) -> State:
    r = build_retriever(backend)
    return State(r, IndexManager([r.dense, r.sparse], registry_path),
                 KnowledgeBaseRouter(), QueryCache(redis_url))


_state: State | None = None


def get_state() -> State:
    global _state
    if _state is None:
        _state = build_state(settings.backend, redis_url=settings.redis_url)
    return _state


def user_tags(x_user_roles: str = Header(default="")) -> set[str]:
    return {ALL_EMPLOYEES} | {r.strip() for r in x_user_roles.split(",") if r.strip()}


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
    return dataclasses.asdict(res)


@app.post("/query")
def query(q: Query, tags: set[str] = Depends(user_tags), st: State = Depends(get_state)):
    cached = st.cache.get(q.question, tags, q.knowledge_base, q.top_k)
    if cached:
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
    answer = answer_question(q.question, hits)
    checks, answer = verify_answer(answer, hits)
    out = {**answer.dict(), "routed_to": kbs or "all",
           "verification": [dataclasses.asdict(c) for c in checks],
           "fully_verified": bool(checks) and all(c.supported for c in checks)}
    st.cache.set(q.question, tags, q.knowledge_base, q.top_k, out)
    return {**out, "cached": False}
