from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from backend.domain.models.document import Document


Role = Literal["user", "assistant", "system"]


class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    role: Role
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    citations: list[Document] = Field(default_factory=list)


class Session(BaseModel):
    session_id: str
    messages: list[ChatMessage] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ChatRequest(BaseModel):
    session_id: str | None = None
    question: str
    preferences: dict = Field(default_factory=dict)


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    citations: list[Document] = Field(default_factory=list)
    trace_id: str


class FeedbackRequest(BaseModel):
    session_id: str
    message_id: str | None = None
    rating: Literal["useful", "not_useful"]
    comment: str | None = None
