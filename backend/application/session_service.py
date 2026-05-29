from datetime import datetime, timezone
from uuid import uuid4

from backend.domain.interfaces.repository import BaseRepository
from backend.domain.models.chat import ChatMessage, Session


class SessionService:
    def __init__(self, repository: BaseRepository) -> None:
        self.repository = repository

    async def get_or_create(self, session_id: str | None) -> Session:
        if session_id:
            existing = await self.repository.get_session(session_id)
            if existing:
                return existing
        session = Session(session_id=session_id or str(uuid4()))
        await self.repository.save_session(session)
        return session

    async def append(self, session: Session, message: ChatMessage) -> Session:
        session.messages.append(message)
        session.updated_at = datetime.now(timezone.utc)
        await self.repository.save_session(session)
        return session

    async def history(self, session_id: str) -> Session | None:
        return await self.repository.get_session(session_id)

    async def delete(self, session_id: str) -> None:
        await self.repository.delete_session(session_id)
