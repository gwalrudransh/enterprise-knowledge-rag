from dataclasses import dataclass
from typing import Protocol

from app.ingestion.models import Chunk

ALL_EMPLOYEES = "all_employees"


def chunk_id(c: Chunk) -> str:
    return f"{c.doc_id}:{c.chunk_index}"


def allowed(chunk_tags: list[str], user_tags: set[str]) -> bool:
    """A user may see a chunk if they hold at least one of its access tags."""
    return bool(set(chunk_tags) & user_tags)


@dataclass
class Hit:
    chunk: Chunk
    score: float

    @property
    def id(self) -> str:
        return chunk_id(self.chunk)


class Store(Protocol):
    def index(self, chunks: list[Chunk]) -> None: ...

    def search(self, query: str, k: int, user_tags: set[str],
               knowledge_base: str | None = None) -> list[Hit]: ...
