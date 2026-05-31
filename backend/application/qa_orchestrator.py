import json
from uuid import uuid4

from opentelemetry import trace

from backend.config.settings import Settings
from backend.domain.llm_harness.pipeline import ReasoningPipeline
from backend.domain.models.chat import ChatMessage, ChatRequest, ChatResponse
from backend.domain.rag.pipeline import RAGPipeline
from backend.application.session_service import SessionService


class QAOrchestrator:
    def __init__(
        self,
        rag_pipeline: RAGPipeline,
        reasoning_pipeline: ReasoningPipeline,
        session_service: SessionService,
        settings: Settings,
    ) -> None:
        self.rag_pipeline = rag_pipeline
        self.reasoning_pipeline = reasoning_pipeline
        self.session_service = session_service
        self.settings = settings

    async def answer(self, request: ChatRequest) -> ChatResponse:
        span = trace.get_current_span()
        span_context = span.get_span_context() if span else None
        if span_context and span_context.trace_id:
            trace_id = f"{span_context.trace_id:032x}"
        else:
            trace_id = str(uuid4())
        session = await self.session_service.get_or_create(request.session_id)
        await self.session_service.append(session, ChatMessage(role="user", content=request.question))
        documents = await self.rag_pipeline.retrieve_context(
            query=request.question,
            filters=request.preferences,
            top_k=self.settings.default_top_k,
            rerank_top_k=self.settings.rerank_top_k,
        )
        result = await self.reasoning_pipeline.answer(request.question, documents)
        assistant_message = ChatMessage(role="assistant", content=result.answer, citations=result.documents)
        await self.session_service.append(session, assistant_message)
        return ChatResponse(
            session_id=session.session_id,
            answer=result.answer,
            citations=result.documents,
            trace_id=trace_id,
        )

    async def stream(self, request: ChatRequest):
        response = await self.answer(request)
        for token in response.answer.split():
            yield self._sse("token", {"content": token + " "})
        for doc in response.citations:
            yield self._sse("citation", doc.citation_payload())
        yield self._sse(
            "done",
            {
                "session_id": response.session_id,
                "trace_id": response.trace_id,
                "finish_reason": "stop",
            },
        )

    def _sse(self, event: str, data: dict) -> str:
        return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
