import anyio

from backend.domain.rag import ContextCompressor, RAGPipeline
from backend.infrastructure.retrieval import InMemoryRetriever, KeywordReranker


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
