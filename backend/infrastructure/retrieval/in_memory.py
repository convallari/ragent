import re
from datetime import date

from backend.domain.interfaces.retrieval import BaseRetriever
from backend.domain.models.document import Document
from backend.infrastructure.retrieval.document_index import load_documents_from_jsonl
from backend.infrastructure.retrieval.sample_data import SAMPLE_DOCUMENTS


class InMemoryRetriever(BaseRetriever):
    def __init__(self, documents: list[Document] | None = None, index_path: str | None = None) -> None:
        indexed_documents = load_documents_from_jsonl(index_path) if index_path else []
        self.documents = documents or indexed_documents or SAMPLE_DOCUMENTS

    async def retrieve(self, query: str, filters: dict, top_k: int) -> list[Document]:
        query_terms = self._tokens(query)
        filtered = [doc for doc in self.documents if self._matches_filters(doc, filters)]
        scored = []
        for doc in filtered:
            haystack = " ".join(
                [
                    doc.content,
                    doc.metadata.title,
                    doc.metadata.company or "",
                    doc.metadata.industry or "",
                    doc.metadata.doc_type or "",
                ]
            )
            terms = self._tokens(haystack)
            sparse_score = sum(terms.count(term) for term in query_terms)
            dense_like_score = len(set(query_terms) & set(terms)) / max(len(set(query_terms)), 1)
            score = sparse_score + dense_like_score
            if score > 0:
                copied = doc.model_copy(deep=True)
                copied.score = score
                scored.append(copied)
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]

    def _matches_filters(self, doc: Document, filters: dict) -> bool:
        if not filters:
            return True
        for key in ["company", "industry", "doc_type", "analyst"]:
            if filters.get(key) and getattr(doc.metadata, key) != filters[key]:
                return False
        date_range = filters.get("date_range")
        if date_range and doc.metadata.report_date:
            start = date.fromisoformat(date_range[0]) if date_range[0] else date.min
            end = date.fromisoformat(date_range[1]) if len(date_range) > 1 and date_range[1] else date.max
            if not start <= doc.metadata.report_date <= end:
                return False
        return True

    def _tokens(self, text: str) -> list[str]:
        return re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]", text.lower())
