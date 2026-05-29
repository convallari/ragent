from backend.domain.interfaces.retrieval import BaseReranker, BaseRetriever
from backend.domain.models.document import Document
from backend.domain.rag.context_compressor import ContextCompressor


class RAGPipeline:
    def __init__(self, retriever: BaseRetriever, reranker: BaseReranker, compressor: ContextCompressor) -> None:
        self.retriever = retriever
        self.reranker = reranker
        self.compressor = compressor

    async def retrieve_context(self, query: str, filters: dict, top_k: int, rerank_top_k: int) -> list[Document]:
        candidates = await self.retriever.retrieve(query=query, filters=filters, top_k=top_k)
        reranked = await self.reranker.rerank(query=query, documents=candidates, top_k=rerank_top_k)
        return self.compressor.compress(query, reranked)
