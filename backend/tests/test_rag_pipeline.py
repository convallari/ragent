import anyio

from backend.domain.llm_harness import CalculatorTool, CitationValidator, FinancialIndicatorsTool, PromptRegistry, ReasoningPipeline, SearchReportsTool
from backend.domain.rag import ContextCompressor, RAGPipeline
from backend.infrastructure.llm import RuleBasedLLM
from backend.infrastructure.retrieval import InMemoryRetriever, KeywordReranker
from backend.infrastructure.retrieval.sample_data import SAMPLE_DOCUMENTS


def test_rag_pipeline_returns_filtered_context():
    async def run():
        pipeline = RAGPipeline(InMemoryRetriever(), KeywordReranker(), ContextCompressor())

        return await pipeline.retrieve_context(
            query="宁德时代海外营收占比",
            filters={"industry": "新能源"},
            top_k=6,
            rerank_top_k=3,
        )

    documents = anyio.run(run)

    assert documents
    assert documents[0].metadata.industry == "新能源"
    assert "宁德时代" in documents[0].content


def test_reasoning_pipeline_uses_tool_loop():
    async def run():
        rag_pipeline = RAGPipeline(InMemoryRetriever(documents=SAMPLE_DOCUMENTS), KeywordReranker(), ContextCompressor())
        reasoning = ReasoningPipeline(
            RuleBasedLLM(),
            PromptRegistry(),
            CitationValidator(),
            tools=[SearchReportsTool(rag_pipeline), FinancialIndicatorsTool(), CalculatorTool()],
        )
        return await reasoning.answer("2025年宁德时代海外营收占比是多少？", [])

    result = anyio.run(run)

    assert result.tool_trace
    assert any(step["tool"] == "search_reports" for step in result.tool_trace)
    assert any(step["tool"] == "get_financial_indicators" for step in result.tool_trace)
