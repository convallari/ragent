from abc import ABC, abstractmethod

from backend.domain.models.chat import FeedbackRequest, Session


class BaseRepository(ABC):
    @abstractmethod
    async def save_session(self, session: Session) -> None:
        raise NotImplementedError

    @abstractmethod
    async def get_session(self, session_id: str) -> Session | None:
        raise NotImplementedError

    @abstractmethod
    async def delete_session(self, session_id: str) -> None:
        raise NotImplementedError


class BaseFeedbackRepository(ABC):
    @abstractmethod
    async def save_feedback(self, feedback: FeedbackRequest) -> None:
        raise NotImplementedError

    @abstractmethod
    async def list_feedback(self, limit: int = 50) -> list[FeedbackRequest]:
        raise NotImplementedError
