import asyncio
from datetime import date
from typing import Any

from elasticsearch import Elasticsearch

from backend.domain.interfaces.embedding import BaseEmbedder
from backend.domain.interfaces.retrieval import BaseRetriever
from backend.domain.models.document import Document
from backend.infrastructure.retrieval.elasticsearch_store import source_to_document


class HybridElasticsearchRetriever(BaseRetriever):
    def __init__(
        self,
        url: str,
        index_name: str,
        embedder: BaseEmbedder,
        rrf_k: int = 60,
        candidate_multiplier: int = 8,
    ) -> None:
        self.client = Elasticsearch(url, request_timeout=10)
        self.index_name = index_name
        self.embedder = embedder
        self.rrf_k = rrf_k
        self.candidate_multiplier = candidate_multiplier

    async def retrieve(self, query: str, filters: dict, top_k: int) -> list[Document]:
        return await asyncio.to_thread(self._retrieve_sync, query, filters, top_k)

    def _retrieve_sync(self, query: str, filters: dict, top_k: int) -> list[Document]:
        if not self.client.ping():
            raise ConnectionError("Elasticsearch is not available")
        candidate_k = max(top_k * self.candidate_multiplier, top_k)
        vector = self.embedder.embed_query(query)

        sparse_response = self.client.search(
            index=self.index_name,
            size=candidate_k,
            query={
                "bool": {
                    "must": [
                        {
                            "multi_match": {
                                "query": query,
                                "fields": ["title^3", "content", "analyst^1.5"],
                                "type": "best_fields",
                            }
                        }
                    ],
                    "filter": self._filters(filters),
                }
            },
        )

        dense_response = self.client.search(
            index=self.index_name,
            size=candidate_k,
            query={
                "script_score": {
                    "query": {
                        "bool": {
                            "must": [{"match_all": {}}],
                            "filter": self._filters(filters),
                        }
                    },
                    "script": {
                        "source": "cosineSimilarity(params.query_vector, 'embedding') + 1.0",
                        "params": {"query_vector": vector},
                    },
                }
            },
        )
        return self._rrf_merge(sparse_response["hits"]["hits"], dense_response["hits"]["hits"], top_k)

    def _rrf_merge(self, sparse_hits: list[dict], dense_hits: list[dict], top_k: int) -> list[Document]:
        by_id: dict[str, dict] = {}
        scores: dict[str, float] = {}
        raw_scores: dict[str, float] = {}

        for rank, hit in enumerate(sparse_hits, start=1):
            doc_id = hit["_id"]
            by_id[doc_id] = hit
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (self.rrf_k + rank)
            raw_scores[doc_id] = max(raw_scores.get(doc_id, 0.0), float(hit["_score"] or 0.0))

        for rank, hit in enumerate(dense_hits, start=1):
            doc_id = hit["_id"]
            by_id[doc_id] = hit
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (self.rrf_k + rank)
            raw_scores[doc_id] = max(raw_scores.get(doc_id, 0.0), float(hit["_score"] or 0.0))

        ranked_ids = sorted(scores, key=lambda doc_id: scores[doc_id], reverse=True)[:top_k]
        documents = []
        for doc_id in ranked_ids:
            document = source_to_document(by_id[doc_id]["_source"], scores[doc_id])
            document.highlights = [f"rrf_score={scores[doc_id]:.6f}", f"max_backend_score={raw_scores[doc_id]:.6f}"]
            documents.append(document)
        return documents

    def _filters(self, filters: dict) -> list[dict[str, Any]]:
        clauses: list[dict[str, Any]] = []
        for key in ["company", "industry", "doc_type", "analyst"]:
            if filters.get(key):
                clauses.append({"term": {key: filters[key]}})
        date_range = filters.get("date_range")
        if date_range:
            range_filter: dict[str, str] = {}
            if date_range[0]:
                range_filter["gte"] = date.fromisoformat(date_range[0]).isoformat()
            if len(date_range) > 1 and date_range[1]:
                range_filter["lte"] = date.fromisoformat(date_range[1]).isoformat()
            if range_filter:
                clauses.append({"range": {"report_date": range_filter}})
        return clauses
