from fastapi.testclient import TestClient

from backend.main import app
from backend.api.deps import get_evaluation_service, get_qa_orchestrator
from backend.application.evaluation_service import EvaluationService
from backend.application.qa_orchestrator import QAOrchestrator
from backend.application.session_service import SessionService
from backend.config.settings import Settings
from backend.domain.llm_harness import CitationValidator, PromptRegistry, ReasoningPipeline, CalculatorTool, FinancialIndicatorsTool, SearchReportsTool, StockPriceTool
from backend.domain.rag import ContextCompressor, RAGPipeline
from backend.infrastructure.llm import RuleBasedLLM
from backend.infrastructure.retrieval import InMemoryRetriever, KeywordReranker
from backend.infrastructure.retrieval.sample_data import SAMPLE_DOCUMENTS
from backend.infrastructure.storage.in_memory import InMemoryFeedbackRepository, InMemorySessionRepository


def _make_test_orchestrator() -> QAOrchestrator:
    settings = Settings(retrieval_backend="in_memory", storage_backend="in_memory")
    rag_pipeline = RAGPipeline(InMemoryRetriever(documents=SAMPLE_DOCUMENTS), KeywordReranker(), ContextCompressor())
    reasoning_pipeline = ReasoningPipeline(
        RuleBasedLLM(),
        PromptRegistry(),
        CitationValidator(),
        tools=[SearchReportsTool(rag_pipeline), FinancialIndicatorsTool(), StockPriceTool(), CalculatorTool()],
    )
    session_service = SessionService(InMemorySessionRepository())
    return QAOrchestrator(rag_pipeline, reasoning_pipeline, session_service, settings)


app.dependency_overrides[get_qa_orchestrator] = _make_test_orchestrator
app.dependency_overrides[get_evaluation_service] = lambda: EvaluationService(InMemoryFeedbackRepository())


def test_chat_sync_returns_grounded_answer():
    client = TestClient(app)

    response = client.post(
        "/api/v1/chat/sync",
        json={"question": "半导体行业有哪些风险？", "preferences": {}},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["session_id"]
    assert "[来源:" in payload["answer"]
    assert payload["citations"]


def test_feedback_is_accepted():
    client = TestClient(app)

    response = client.post(
        "/api/v1/evaluation/feedback",
        json={"session_id": "demo", "rating": "useful", "comment": "ok"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
