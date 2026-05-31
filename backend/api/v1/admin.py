from fastapi import APIRouter, Depends
from fastapi_limiter.depends import RateLimiter

from backend.api.deps import get_prompt_registry
from backend.config.settings import get_settings
from backend.domain.llm_harness.prompt import PromptRegistry, PromptTemplate
from celery.result import AsyncResult
from celery_worker.app import celery_app
from celery_worker.tasks import rebuild_index

settings = get_settings()
router = APIRouter(tags=["admin"])


@router.get("/admin/prompts")
async def list_prompts(
    registry: PromptRegistry = Depends(get_prompt_registry),
    _=Depends(RateLimiter(times=settings.rate_limit_per_minute, seconds=60)),
):
    return {"items": [template.model_dump() for template in registry.list_templates()]}


@router.post("/admin/prompts")
async def upsert_prompt(
    template: PromptTemplate,
    registry: PromptRegistry = Depends(get_prompt_registry),
    _=Depends(RateLimiter(times=settings.rate_limit_per_minute, seconds=60)),
):
    registry.register(template)
    return {"status": "saved", "name": template.name, "version": template.version}


@router.post("/admin/reindex")
async def reindex_reports(_=Depends(RateLimiter(times=settings.rate_limit_per_minute, seconds=60))):
    task = rebuild_index.delay()
    return {"status": "queued", "task_id": task.id}


@router.get("/admin/tasks/{task_id}")
async def task_status(task_id: str, _=Depends(RateLimiter(times=settings.rate_limit_per_minute, seconds=60))):
    result = AsyncResult(task_id, app=celery_app)
    payload = {"task_id": task_id, "state": result.state}
    if result.successful():
        payload["result"] = result.result
    elif result.failed():
        payload["error"] = str(result.result)
    return payload
