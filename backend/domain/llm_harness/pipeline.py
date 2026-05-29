from dataclasses import dataclass

from backend.domain.interfaces.llm import BaseLLM, source_list
from backend.domain.llm_harness.prompt import PromptRegistry
from backend.domain.llm_harness.validators import CitationValidator
from backend.domain.models.document import Document


@dataclass
class PipelineResult:
    answer: str
    documents: list[Document]
    validation_errors: list[str]


class ReasoningPipeline:
    def __init__(self, llm: BaseLLM, prompt_registry: PromptRegistry, validator: CitationValidator) -> None:
        self.llm = llm
        self.prompt_registry = prompt_registry
        self.validator = validator

    async def answer(self, question: str, documents: list[Document]) -> PipelineResult:
        prompt = self.prompt_registry.get_template("final_answer")
        result = await self.llm.agenerate(
            prompt,
            question=question,
            documents=documents,
            context=source_list(documents),
        )
        answer = result["content"]
        ok, errors = self.validator.validate(answer, documents)
        if not ok:
            answer = self.validator.ensure_grounded(answer, documents)
        return PipelineResult(answer=answer, documents=documents, validation_errors=errors)

    async def stream_answer(self, question: str, documents: list[Document]):
        result = await self.answer(question, documents)
        for token in result.answer.split():
            yield token + " "
