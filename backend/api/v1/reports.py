from fastapi import APIRouter, Query, Depends
from fastapi_limiter.depends import RateLimiter

from backend.api.deps import get_rag_pipeline
from backend.config.settings import get_settings

settings = get_settings()
router = APIRouter(tags=["reports"])


@router.get("/reports")
async def reports(
    query: str = Query(default=""),
    industry: str | None = None,
    company: str | None = None,
    _=Depends(RateLimiter(times=settings.rate_limit_per_minute, seconds=60)),
):
    rag_pipeline = get_rag_pipeline()
    docs = await rag_pipeline.retriever.retrieve(
        query=query or industry or company or "",
        filters={"industry": industry, "company": company},
        top_k=10,
    )
    return {"items": [doc.citation_payload() for doc in docs]}
