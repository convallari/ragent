from abc import ABC, abstractmethod

from backend.domain.models.document import Document


class BaseRetriever(ABC):
    @abstractmethod
    async def retrieve(self, query: str, filters: dict, top_k: int) -> list[Document]:
        raise NotImplementedError


class BaseReranker(ABC):
    @abstractmethod
    async def rerank(self, query: str, documents: list[Document], top_k: int) -> list[Document]:
        raise NotImplementedError
