from functools import lru_cache

from backend.application.evaluation_service import EvaluationService
from backend.application.qa_orchestrator import QAOrchestrator
from backend.application.session_service import SessionService
from backend.config.settings import get_settings
from backend.domain.llm_harness import CitationValidator, PromptRegistry, ReasoningPipeline
from backend.domain.rag import ContextCompressor, RAGPipeline
from backend.infrastructure.embedding import HashingEmbedder
from backend.infrastructure.llm import RuleBasedLLM
from backend.infrastructure.retrieval import FallbackRetriever, HybridElasticsearchRetriever, InMemoryRetriever, KeywordReranker
from backend.infrastructure.storage import (
    InMemoryFeedbackRepository,
    InMemorySessionRepository,
    PostgresFeedbackRepository,
    PostgresSessionRepository,
)


@lru_cache
def get_prompt_registry() -> PromptRegistry:
    return PromptRegistry()


@lru_cache
def get_session_repository():
    settings = get_settings()
    if settings.storage_backend == "postgres":
        try:
            return PostgresSessionRepository(settings.postgres_dsn)
        except Exception:
            return InMemorySessionRepository()
    return InMemorySessionRepository()


@lru_cache
def get_feedback_repository():
    settings = get_settings()
    if settings.storage_backend == "postgres":
        try:
            return PostgresFeedbackRepository(settings.postgres_dsn)
        except Exception:
            return InMemoryFeedbackRepository()
    return InMemoryFeedbackRepository()


def get_session_service() -> SessionService:
    return SessionService(get_session_repository())


def get_evaluation_service() -> EvaluationService:
    return EvaluationService(get_feedback_repository())


def get_rag_pipeline() -> RAGPipeline:
    settings = get_settings()
    fallback = InMemoryRetriever(index_path=settings.report_index_path)
    if settings.retrieval_backend == "elasticsearch":
        embedder = HashingEmbedder(settings.embedding_dimension)
        primary = HybridElasticsearchRetriever(
            url=settings.elasticsearch_url,
            index_name=settings.elasticsearch_index,
            embedder=embedder,
        )
        retriever = FallbackRetriever(primary, fallback)
    else:
        retriever = fallback
    return RAGPipeline(retriever, KeywordReranker(), ContextCompressor())


def get_reasoning_pipeline() -> ReasoningPipeline:
    return ReasoningPipeline(RuleBasedLLM(), get_prompt_registry(), CitationValidator())


def get_qa_orchestrator() -> QAOrchestrator:
    return QAOrchestrator(
        rag_pipeline=get_rag_pipeline(),
        reasoning_pipeline=get_reasoning_pipeline(),
        session_service=get_session_service(),
        settings=get_settings(),
    )
