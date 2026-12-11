"""OpenSearch BM25 store. Access control is a terms filter on access_tags."""
from dataclasses import asdict

from opensearchpy import OpenSearch, helpers

from app.ingestion.models import Chunk

from .base import Hit, chunk_id

INDEX = "chunks"


class OpenSearchBM25:
    def __init__(self, url: str):
        self.client = OpenSearch(url)
        if not self.client.indices.exists(INDEX):
            self.client.indices.create(INDEX, body={"mappings": {"properties": {
                "text": {"type": "text"}, "access_tags": {"type": "keyword"},
                "knowledge_base": {"type": "keyword"}, "doc_id": {"type": "keyword"}}}})

    def index(self, chunks: list[Chunk]) -> None:
        helpers.bulk(self.client, ({"_index": INDEX, "_id": chunk_id(c), "_source": asdict(c)}
                                   for c in chunks), refresh=True)

    def delete_doc(self, doc_id: str) -> None:
        self.client.delete_by_query(index=INDEX, body={"query": {"term": {"doc_id": doc_id}}}, refresh=True)

    def search(self, query, k, user_tags, knowledge_base=None):
        flt = [{"terms": {"access_tags": sorted(user_tags)}}]
        if knowledge_base:
            flt.append({"term": {"knowledge_base": knowledge_base}})
        res = self.client.search(index=INDEX, body={
            "size": k, "query": {"bool": {"must": {"match": {"text": query}}, "filter": flt}}})
        return [Hit(Chunk(**h["_source"]), h["_score"]) for h in res["hits"]["hits"]]
