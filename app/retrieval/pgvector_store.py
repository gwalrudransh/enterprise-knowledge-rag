"""pgvector dense store. Access control is enforced in SQL (tags && user_tags)."""
import json

import psycopg
from pgvector.psycopg import register_vector

from app.embeddings import Embedder
from app.ingestion.models import Chunk

from .base import Hit, chunk_id

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS chunks (
  id TEXT PRIMARY KEY, doc_id TEXT, chunk_index INT, text TEXT, source TEXT,
  page INT, sheet TEXT, heading TEXT, version INT, access_tags TEXT[],
  knowledge_base TEXT, content_hash TEXT, embedding vector({dim})
);
CREATE INDEX IF NOT EXISTS chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS chunks_tags_idx ON chunks USING gin (access_tags);
"""


class PgVectorStore:
    def __init__(self, dsn: str, embedder: Embedder):
        self.embedder = embedder
        self.conn = psycopg.connect(dsn, autocommit=True)
        self.conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(self.conn)
        self.conn.execute(SCHEMA.format(dim=embedder.dim))

    def index(self, chunks: list[Chunk]) -> None:
        vecs = self.embedder.embed([c.text for c in chunks])
        with self.conn.cursor() as cur:
            for c, v in zip(chunks, vecs):
                cur.execute(
                    """INSERT INTO chunks VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                       ON CONFLICT (id) DO UPDATE SET text=EXCLUDED.text,
                       embedding=EXCLUDED.embedding, access_tags=EXCLUDED.access_tags,
                       version=EXCLUDED.version, content_hash=EXCLUDED.content_hash""",
                    (chunk_id(c), c.doc_id, c.chunk_index, c.text, c.source, c.page,
                     c.sheet, c.heading, c.version, c.access_tags, c.knowledge_base,
                     c.content_hash, v))

    def delete_doc(self, doc_id: str) -> None:
        self.conn.execute("DELETE FROM chunks WHERE doc_id = %s", (doc_id,))

    def search(self, query, k, user_tags, knowledge_base=None):
        q = self.embedder.embed([query])[0]
        rows = self.conn.execute(
            """SELECT doc_id, chunk_index, text, source, page, sheet, heading, version,
                      access_tags, knowledge_base, content_hash, 1 - (embedding <=> %s::vector) AS score
               FROM chunks WHERE access_tags && %s::text[]
                 AND (%s::text IS NULL OR knowledge_base = %s)
               ORDER BY embedding <=> %s::vector LIMIT %s""",
            (q, list(user_tags), knowledge_base, knowledge_base, q, k)).fetchall()
        return [Hit(Chunk(*r[:11]), float(r[11])) for r in rows]
