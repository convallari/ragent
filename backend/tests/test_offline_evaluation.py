from pathlib import Path

from backend.application.evaluation_runner import OfflineEvaluationRunner
from backend.config.settings import Settings
from backend.domain.rag import ContextCompressor, RAGPipeline
from backend.infrastructure.llm import RuleBasedLLM
from backend.infrastructure.retrieval import InMemoryRetriever, KeywordReranker
from backend.infrastructure.retrieval.sample_data import SAMPLE_DOCUMENTS
from backend.domain.llm_harness import CitationValidator, PromptRegistry, ReasoningPipeline


def test_offline_evaluation_produces_metrics(tmp_path: Path):
    settings = Settings(report_index_path=str(tmp_path / "reports.jsonl"))
    rag_pipeline = RAGPipeline(
        retriever=InMemoryRetriever(documents=SAMPLE_DOCUMENTS),
        reranker=KeywordReranker(),
        compressor=ContextCompressor(),
    )
    reasoning_pipeline = ReasoningPipeline(RuleBasedLLM(), PromptRegistry(), CitationValidator())
    runner = OfflineEvaluationRunner(
        rag_pipeline=rag_pipeline,
        reasoning_pipeline=reasoning_pipeline,
        settings=settings,
        output_path=tmp_path / "evaluation_latest.json",
    )

    result = __import__("asyncio").run(runner.run())

    assert result["status"] == "ok"
    assert result["total_cases"] == 3
    assert result["metrics"]["retrieval_recall_at_k"] >= 0.99
    assert result["metrics"]["citation_valid_rate"] >= 0.99
    assert (tmp_path / "evaluation_latest.json").exists()