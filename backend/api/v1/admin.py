from fastapi import APIRouter, Depends

from backend.api.deps import get_prompt_registry
from backend.domain.llm_harness.prompt import PromptRegistry, PromptTemplate
from celery_worker.tasks import rebuild_index

router = APIRouter(tags=["admin"])


@router.get("/admin/prompts")
async def list_prompts(registry: PromptRegistry = Depends(get_prompt_registry)):
    return {"items": [template.model_dump() for template in registry.list_templates()]}


@router.post("/admin/prompts")
async def upsert_prompt(template: PromptTemplate, registry: PromptRegistry = Depends(get_prompt_registry)):
    registry.register(template)
    return {"status": "saved", "name": template.name, "version": template.version}


@router.post("/admin/reindex")
async def reindex_reports():
    return rebuild_index()
