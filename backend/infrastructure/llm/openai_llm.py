import asyncio

from openai import OpenAI

from backend.domain.interfaces.llm import BaseLLM, LLMResult
from backend.domain.llm_harness.prompt import PromptTemplate


class OpenAIChatLLM(BaseLLM):
    def __init__(self, model: str, api_key: str | None = None, temperature: float = 0.1) -> None:
        self.model = model
        self.temperature = temperature
        self.client = OpenAI(api_key=api_key)

    async def agenerate(self, prompt: PromptTemplate, **kwargs) -> LLMResult:
        return await asyncio.to_thread(self._generate_sync, prompt, **kwargs)

    def _generate_sync(self, prompt: PromptTemplate, **kwargs) -> LLMResult:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            messages=[
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": prompt.user.format(**kwargs)},
            ],
        )
        content = response.choices[0].message.content or "依据现有研报无法回答。"
        return {"content": content}
