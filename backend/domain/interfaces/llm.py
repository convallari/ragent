from abc import ABC, abstractmethod

from backend.domain.llm_harness.prompt import PromptTemplate
from backend.domain.models.document import Document


class LLMResult(dict):
    content: str


class BaseLLM(ABC):
    @abstractmethod
    async def agenerate(self, prompt: PromptTemplate, **kwargs) -> LLMResult:
        raise NotImplementedError

    async def astream(self, prompt: PromptTemplate, **kwargs):
        result = await self.agenerate(prompt, **kwargs)
        for token in result["content"].split():
            yield token + " "


def source_list(documents: list[Document]) -> str:
    return "\n".join(
        f"[{doc.doc_id}] {doc.metadata.title} p.{doc.metadata.page_number}: {doc.content}"
        for doc in documents
    )
