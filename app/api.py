"""FastAPI service. Roles come from the X-User-Roles header (stand-in for real SSO/JWT)."""
from fastapi import Depends, FastAPI, Header
from pydantic import BaseModel

from app.config import settings
from app.embeddings import HashingEmbedder
from app.generation import answer_question
from app.retrieval.base import ALL_EMPLOYEES
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.memory import InMemoryBM25, InMemoryVectorStore
from app.retrieval.rerank import OverlapReranker

app = FastAPI(title="Enterprise Knowledge Intelligence System")
_retriever: HybridRetriever | None = None


def build_retriever(backend: str = "memory") -> HybridRetriever:
    if backend == "postgres_opensearch":
        from app.embeddings import SentenceTransformerEmbedder
        from app.retrieval.opensearch_store import OpenSearchBM25
        from app.retrieval.pgvector_store import PgVectorStore
        from app.retrieval.rerank import CrossEncoderReranker
        return HybridRetriever(PgVectorStore(settings.database_url, SentenceTransformerEmbedder()),
                               OpenSearchBM25(settings.opensearch_url), CrossEncoderReranker())
    return HybridRetriever(InMemoryVectorStore(HashingEmbedder()), InMemoryBM25(), OverlapReranker())


def get_retriever() -> HybridRetriever:
    global _retriever
    if _retriever is None:
        _retriever = build_retriever(settings.backend)
    return _retriever


def user_tags(x_user_roles: str = Header(default="")) -> set[str]:
    return {ALL_EMPLOYEES} | {r.strip() for r in x_user_roles.split(",") if r.strip()}


class Query(BaseModel):
    question: str
    knowledge_base: str | None = None
    top_k: int = 5


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest")
def ingest(directory: str, retriever: HybridRetriever = Depends(get_retriever)):
    from app.ingestion.pipeline import ingest_directory
    chunks = ingest_directory(directory)
    retriever.dense.index(chunks)
    retriever.sparse.index(chunks)
    return {"chunks": len(chunks)}


@app.post("/query")
def query(q: Query, tags: set[str] = Depends(user_tags),
          retriever: HybridRetriever = Depends(get_retriever)):
    hits = retriever.search(q.question, tags, q.top_k, q.knowledge_base)
    return answer_question(q.question, hits).dict()
