from backend.domain.interfaces.repository import BaseFeedbackRepository, BaseRepository
from backend.domain.models.chat import FeedbackRequest, Session


class InMemorySessionRepository(BaseRepository):
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}

    async def save_session(self, session: Session) -> None:
        self._sessions[session.session_id] = session

    async def get_session(self, session_id: str) -> Session | None:
        return self._sessions.get(session_id)

    async def delete_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)


class InMemoryFeedbackRepository(BaseFeedbackRepository):
    def __init__(self) -> None:
        self.items: list[FeedbackRequest] = []

    async def save_feedback(self, feedback: FeedbackRequest) -> None:
        self.items.append(feedback)

    async def list_feedback(self, limit: int = 50) -> list[FeedbackRequest]:
        limit = max(1, min(int(limit), 500))
        return list(reversed(self.items))[:limit]
