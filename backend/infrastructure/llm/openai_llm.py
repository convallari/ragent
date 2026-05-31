import asyncio
from time import perf_counter

from openai import OpenAI

from backend.domain.interfaces.llm import BaseLLM, LLMResult
from backend.domain.llm_harness.prompt import PromptTemplate
from backend.infrastructure.metrics import llm_generation_duration, llm_tokens_total


class OpenAIChatLLM(BaseLLM):
    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        base_url: str | None = None,
        temperature: float = 0.1,
    ) -> None:
        self.model = model
        self.temperature = temperature
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    async def agenerate(self, prompt: PromptTemplate, **kwargs) -> LLMResult:
        return await asyncio.to_thread(self._generate_sync, prompt, **kwargs)

    def _generate_sync(self, prompt: PromptTemplate, **kwargs) -> LLMResult:
        start = perf_counter()
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            messages=[
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": prompt.user.format(**kwargs)},
            ],
        )
        llm_generation_duration.observe(perf_counter() - start)
        usage = getattr(response, "usage", None)
        if usage:
            if getattr(usage, "prompt_tokens", None) is not None:
                llm_tokens_total.labels("prompt").inc(int(usage.prompt_tokens))
            if getattr(usage, "completion_tokens", None) is not None:
                llm_tokens_total.labels("completion").inc(int(usage.completion_tokens))
            if getattr(usage, "total_tokens", None) is not None:
                llm_tokens_total.labels("total").inc(int(usage.total_tokens))
        content = response.choices[0].message.content or "依据现有研报无法回答。"
        return {"content": content, "usage": getattr(usage, "model_dump", lambda: None)()}
