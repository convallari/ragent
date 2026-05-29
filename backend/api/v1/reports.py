from fastapi import APIRouter, Query

from backend.infrastructure.retrieval.in_memory import InMemoryRetriever

router = APIRouter(tags=["reports"])


@router.get("/reports")
async def reports(query: str = Query(default=""), industry: str | None = None, company: str | None = None):
    retriever = InMemoryRetriever()
    docs = await retriever.retrieve(query=query or industry or company or "", filters={"industry": industry, "company": company}, top_k=10)
    return {"items": [doc.citation_payload() for doc in docs]}
