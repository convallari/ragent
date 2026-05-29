from backend.domain.interfaces.llm import BaseLLM, LLMResult
from backend.domain.llm_harness.prompt import PromptTemplate
from backend.domain.models.document import Document


class RuleBasedLLM(BaseLLM):
    async def agenerate(self, prompt: PromptTemplate, **kwargs) -> LLMResult:
        question: str = kwargs["question"]
        documents: list[Document] = kwargs.get("documents", [])
        if not documents:
            return {"content": "依据现有研报无法回答。"}

        lead = self._intent_prefix(question)
        bullets = []
        for doc in documents[:3]:
            summary = doc.highlights[0] if doc.highlights else doc.content
            bullets.append(f"{summary} [来源: {doc.doc_id}]")
        caution = "以上仅为研报信息整理，不构成投资建议。"
        return {"content": f"{lead}\n" + "\n".join(f"- {item}" for item in bullets) + f"\n{caution}"}

    def _intent_prefix(self, question: str) -> str:
        if "对比" in question or "比较" in question:
            return "基于检索到的研报片段，对比要点如下："
        if "占比" in question or "多少" in question:
            return "基于检索到的研报片段，相关数据如下："
        if "风险" in question:
            return "基于检索到的研报片段，主要风险如下："
        return "基于检索到的研报片段，结论如下："
