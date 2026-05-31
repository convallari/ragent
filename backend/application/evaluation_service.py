from backend.domain.interfaces.repository import BaseFeedbackRepository
from backend.domain.models.chat import FeedbackRequest


class EvaluationService:
    def __init__(self, repository: BaseFeedbackRepository) -> None:
        self.repository = repository

    async def save_feedback(self, feedback: FeedbackRequest) -> dict[str, str]:
        await self.repository.save_feedback(feedback)
        return {"status": "accepted"}

    async def list_feedback(self, limit: int = 50) -> list[FeedbackRequest]:
        return await self.repository.list_feedback(limit=limit)
