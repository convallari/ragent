import hashlib
import json
from time import perf_counter

from backend.domain.interfaces.retrieval import BaseReranker, BaseRetriever
from backend.domain.models.document import Document
from backend.domain.rag.context_compressor import ContextCompressor
from backend.infrastructure.metrics import cache_hits_total, cache_misses_total, rag_retrieval_duration
from backend.infrastructure.observability import get_tracer
from backend.infrastructure.cache.redis_cache import RedisCache


class RAGPipeline:
    def __init__(
        self,
        retriever: BaseRetriever,
        reranker: BaseReranker,
        compressor: ContextCompressor,
        cache: RedisCache | None = None,
        cache_ttl_seconds: int = 0,
    ) -> None:
        self.retriever = retriever
        self.reranker = reranker
        self.compressor = compressor
        self.cache = cache
        self.cache_ttl_seconds = cache_ttl_seconds

    async def retrieve_context(self, query: str, filters: dict, top_k: int, rerank_top_k: int) -> list[Document]:
        tracer = get_tracer("rag")
        cache_key = self._cache_key(query, filters, top_k, rerank_top_k)

        if self.cache and self.cache_ttl_seconds > 0:
            cached = await self.cache.get_json(cache_key)
            if cached:
                cache_hits_total.labels("rag_context").inc()
                return [Document.model_validate(item) for item in cached]
            cache_misses_total.labels("rag_context").inc()

        start = perf_counter()
        with tracer.start_as_current_span("RAG.retrieve") as span:
            span.set_attribute("rag.top_k", top_k)
            span.set_attribute("rag.rerank_top_k", rerank_top_k)
            with tracer.start_as_current_span("RAG.retrieve.candidates"):
                candidates = await self.retriever.retrieve(query=query, filters=filters, top_k=top_k)
            with tracer.start_as_current_span("RAG.retrieve.rerank"):
                reranked = await self.reranker.rerank(query=query, documents=candidates, top_k=rerank_top_k)
            with tracer.start_as_current_span("RAG.retrieve.compress"):
                compressed = self.compressor.compress(query, reranked)
        rag_retrieval_duration.observe(perf_counter() - start)

        if self.cache and self.cache_ttl_seconds > 0:
            await self.cache.set_json(cache_key, [doc.model_dump() for doc in compressed], self.cache_ttl_seconds)
        return compressed

    def _cache_key(self, query: str, filters: dict, top_k: int, rerank_top_k: int) -> str:
        payload = json.dumps(
            {"query": query, "filters": filters, "top_k": top_k, "rerank_top_k": rerank_top_k},
            ensure_ascii=False,
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
