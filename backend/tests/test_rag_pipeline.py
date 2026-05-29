import pytest

from backend.domain.rag import ContextCompressor, RAGPipeline
from backend.infrastructure.retrieval import InMemoryRetriever, KeywordReranker


@pytest.mark.asyncio
async def test_rag_pipeline_returns_filtered_context():
    pipeline = RAGPipeline(InMemoryRetriever(), KeywordReranker(), ContextCompressor())

    documents = await pipeline.retrieve_context(
        query="宁德时代海外营收占比",
        filters={"industry": "新能源"},
        top_k=6,
        rerank_top_k=3,
    )

    assert documents
    assert documents[0].metadata.industry == "新能源"
    assert "宁德时代" in documents[0].content
