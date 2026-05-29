from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from backend.api.deps import get_qa_orchestrator, get_session_service
from backend.application.qa_orchestrator import QAOrchestrator
from backend.application.session_service import SessionService
from backend.domain.models.chat import ChatRequest, Session

router = APIRouter(tags=["chat"])


@router.post("/chat")
async def chat(request: ChatRequest, orchestrator: QAOrchestrator = Depends(get_qa_orchestrator)):
    return StreamingResponse(orchestrator.stream(request), media_type="text/event-stream")


@router.post("/chat/sync")
async def chat_sync(request: ChatRequest, orchestrator: QAOrchestrator = Depends(get_qa_orchestrator)):
    return await orchestrator.answer(request)


@router.get("/chat/{session_id}/history", response_model=Session)
async def history(session_id: str, service: SessionService = Depends(get_session_service)):
    session = await service.history(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.delete("/chat/{session_id}")
async def delete_session(session_id: str, service: SessionService = Depends(get_session_service)):
    await service.delete(session_id)
    return {"status": "deleted"}
