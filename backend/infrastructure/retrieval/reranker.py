import re
import asyncio

from backend.domain.interfaces.retrieval import BaseReranker
from backend.domain.models.document import Document


class FallbackReranker(BaseReranker):
    def __init__(self, primary: BaseReranker, fallback: BaseReranker) -> None:
        self.primary = primary
        self.fallback = fallback

    async def rerank(self, query: str, documents: list[Document], top_k: int) -> list[Document]:
        try:
            return await self.primary.rerank(query, documents, top_k)
        except Exception:
            return await self.fallback.rerank(query, documents, top_k)


class CrossEncoderReranker(BaseReranker):
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model = None

    async def rerank(self, query: str, documents: list[Document], top_k: int) -> list[Document]:
        return await asyncio.to_thread(self._rerank_sync, query, documents, top_k)

    def _rerank_sync(self, query: str, documents: list[Document], top_k: int) -> list[Document]:
        if not documents:
            return []
        model = self._get_model()
        pairs = [(query, f"{doc.metadata.title}\n{doc.content}") for doc in documents]
        scores = model.predict(pairs)
        reranked = []
        for doc, score in zip(documents, scores):
            copied = doc.model_copy(deep=True)
            copied.score = float(score)
            reranked.append(copied)
        return sorted(reranked, key=lambda item: item.score, reverse=True)[:top_k]

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(self.model_name, trust_remote_code=True)
        return self._model


class KeywordReranker(BaseReranker):
    async def rerank(self, query: str, documents: list[Document], top_k: int) -> list[Document]:
        query_terms = set(self._tokens(query))
        for doc in documents:
            doc_terms = set(self._tokens(doc.content + " " + doc.metadata.title))
            doc.score += len(query_terms & doc_terms) * 0.5
        return sorted(documents, key=lambda item: item.score, reverse=True)[:top_k]

    def _tokens(self, text: str) -> list[str]:
        return re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]", text.lower())
