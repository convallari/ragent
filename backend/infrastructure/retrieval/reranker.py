import re

from backend.domain.interfaces.retrieval import BaseReranker
from backend.domain.models.document import Document


class KeywordReranker(BaseReranker):
    async def rerank(self, query: str, documents: list[Document], top_k: int) -> list[Document]:
        query_terms = set(self._tokens(query))
        for doc in documents:
            doc_terms = set(self._tokens(doc.content + " " + doc.metadata.title))
            doc.score += len(query_terms & doc_terms) * 0.5
        return sorted(documents, key=lambda item: item.score, reverse=True)[:top_k]

    def _tokens(self, text: str) -> list[str]:
        return re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]", text.lower())
