from backend.domain.interfaces.retrieval import BaseRetriever
from backend.domain.models.document import Document


class FallbackRetriever(BaseRetriever):
    def __init__(self, primary: BaseRetriever, fallback: BaseRetriever) -> None:
        self.primary = primary
        self.fallback = fallback

    async def retrieve(self, query: str, filters: dict, top_k: int) -> list[Document]:
        try:
            return await self.primary.retrieve(query, filters, top_k)
        except Exception:
            return await self.fallback.retrieve(query, filters, top_k)
