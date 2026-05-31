from functools import lru_cache

from backend.application.evaluation_service import EvaluationService
from backend.application.qa_orchestrator import QAOrchestrator
from backend.application.session_service import SessionService
from backend.config.settings import get_settings
from backend.domain.llm_harness import (
    CalculatorTool,
    CitationValidator,
    CompositeValidator,
    FinancialIndicatorsTool,
    NLIValidator,
    PromptRegistry,
    ReasoningPipeline,
    SearchReportsTool,
    StockPriceTool,
)
from backend.domain.rag import ContextCompressor, RAGPipeline
from backend.infrastructure.embedding import OpenAIEmbedder
import redis.asyncio as redis

from backend.infrastructure.cache.redis_cache import RedisCache
from backend.infrastructure.llm import OpenAIChatLLM
from backend.infrastructure.retrieval import (
    CohereReranker,
    HybridElasticsearchRetriever,
)
from backend.infrastructure.storage import (
    PostgresFeedbackRepository,
    PostgresSessionRepository,
)


@lru_cache
def get_prompt_registry() -> PromptRegistry:
    return PromptRegistry()


@lru_cache
def get_session_repository():
    settings = get_settings()
    backend = (settings.storage_backend or "in_memory").lower()
    if backend != "postgres":
        raise RuntimeError(f"storage_backend must be postgres, got {backend!r}")
    return PostgresSessionRepository(settings.postgres_dsn)


@lru_cache
def get_feedback_repository():
    settings = get_settings()
    backend = (settings.storage_backend or "in_memory").lower()
    if backend != "postgres":
        raise RuntimeError(f"storage_backend must be postgres, got {backend!r}")
    return PostgresFeedbackRepository(settings.postgres_dsn)


def get_session_service() -> SessionService:
    return SessionService(get_session_repository())


def get_evaluation_service() -> EvaluationService:
    return EvaluationService(get_feedback_repository())


def get_rag_pipeline() -> RAGPipeline:
    settings = get_settings()
    retrieval_backend = (settings.retrieval_backend or "in_memory").lower()
    reranker_backend = (settings.reranker_backend or "keyword").lower()

    if not settings.openai_api_key:
        raise RuntimeError("RAG_OPENAI_API_KEY is required for embeddings and LLM")
    if settings.embedding_backend.lower() != "dashscope":
        raise RuntimeError(f"embedding_backend must be dashscope, got {settings.embedding_backend!r}")

    embedder = OpenAIEmbedder(
        model=settings.openai_embedding_model,
        dimension=settings.embedding_dimension,
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
        send_dimensions=settings.openai_embedding_send_dimensions,
    )

    if retrieval_backend != "elasticsearch":
        raise RuntimeError(f"retrieval_backend must be elasticsearch, got {retrieval_backend!r}")
    retriever = HybridElasticsearchRetriever(
        url=settings.elasticsearch_url,
        index_name=settings.elasticsearch_index,
        embedder=embedder,
    )

    if reranker_backend != "cohere":
        raise RuntimeError(f"reranker_backend must be cohere, got {reranker_backend!r}")
    if not settings.cohere_api_key:
        raise RuntimeError("RAG_COHERE_API_KEY is required for Cohere reranking")
    reranker = CohereReranker(
        api_key=settings.cohere_api_key,
        base_url=settings.cohere_base_url,
        model=settings.cohere_rerank_model,
    )

    return RAGPipeline(
        retriever,
        reranker,
        ContextCompressor(),
        cache=get_cache(),
        cache_ttl_seconds=settings.cache_ttl_seconds,
    )


@lru_cache
def get_redis_client() -> redis.Redis:
    settings = get_settings()
    return redis.from_url(settings.redis_url, decode_responses=True)


@lru_cache
def get_cache() -> RedisCache:
    return RedisCache(get_redis_client(), namespace="rag")


def get_reasoning_pipeline() -> ReasoningPipeline:
    settings = get_settings()
    rag_pipeline = get_rag_pipeline()
    tools = [
        SearchReportsTool(rag_pipeline),
        FinancialIndicatorsTool(),
        StockPriceTool(),
        CalculatorTool(),
    ]
    llm_backend = (settings.llm_backend or "openai").lower()
    if llm_backend != "openai":
        raise RuntimeError(f"llm_backend must be openai, got {llm_backend!r}")
    llm = OpenAIChatLLM(
        model=settings.openai_chat_model,
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
    )

    validator = CitationValidator()
    if settings.nli_enabled:
        validator = CompositeValidator(
            [
                validator,
                NLIValidator(
                    model_name=settings.nli_model,
                    contradiction_threshold=settings.nli_contradiction_threshold,
                    max_sentences=settings.nli_max_sentences,
                    max_context_chars=settings.nli_max_context_chars,
                ),
            ]
        )

    return ReasoningPipeline(
        llm,
        get_prompt_registry(),
        validator,
        tools=tools,
    )


def get_qa_orchestrator() -> QAOrchestrator:
    return QAOrchestrator(
        rag_pipeline=get_rag_pipeline(),
        reasoning_pipeline=get_reasoning_pipeline(),
        session_service=get_session_service(),
        settings=get_settings(),
    )
