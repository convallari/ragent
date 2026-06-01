from dataclasses import dataclass, field
import asyncio

from backend.domain.interfaces.llm import BaseLLM, source_list
from backend.domain.llm_harness.prompt import PromptRegistry
from backend.domain.llm_harness.validators import BaseAnswerValidator
from backend.domain.llm_harness.tools import (
    BaseTool,
    CalculatorTool,
    FinancialIndicatorsTool,
    SearchReportsTool,
    StockPriceTool,
    ToolRegistry,
)
from backend.domain.models.document import Document
from backend.infrastructure.metrics import validator_failures_total
from backend.infrastructure.observability import get_tracer


@dataclass
class PipelineResult:
    answer: str
    documents: list[Document]
    validation_errors: list[str]
    tool_trace: list[dict[str, object]] = field(default_factory=list)


class ReasoningPipeline:
    def __init__(
        self,
        llm: BaseLLM,
        prompt_registry: PromptRegistry,
        validator: BaseAnswerValidator,
        tools: list[BaseTool] | None = None,
        max_tool_rounds: int = 3,
    ) -> None:
        self.llm = llm
        self.prompt_registry = prompt_registry
        self.validator = validator
        self.tool_registry = ToolRegistry(tools)
        self.max_tool_rounds = max_tool_rounds

    async def answer(self, question: str, documents: list[Document]) -> PipelineResult:
        tracer = get_tracer("reasoning")
        prompt = self.prompt_registry.get_template("final_answer")
        with tracer.start_as_current_span("Reasoning.answer"):
            expanded_documents, tool_trace = await self._apply_tool_loop(question, documents)
            with tracer.start_as_current_span("LLM.generate") as llm_span:
                llm_span.set_attribute("prompt.name", prompt.name)
                llm_span.set_attribute("prompt.version", prompt.version)
                result = await self.llm.agenerate(
                    prompt,
                    question=question,
                    documents=expanded_documents,
                    context=source_list(expanded_documents),
                )
            if isinstance(result, dict) and result.get("usage"):
                llm_span.set_attribute("llm.usage", str(result["usage"]))
            answer = result["content"]
            with tracer.start_as_current_span("Validator.check") as validator_span:
                ok, errors = await asyncio.to_thread(self.validator.validate, answer, expanded_documents)
                validator_span.set_attribute("validator.ok", ok)
                validator_span.set_attribute("validator.error_count", len(errors))
            if not ok:
                validator_failures_total.labels(type(self.validator).__name__).inc()
                answer = await asyncio.to_thread(self.validator.ensure_grounded, answer, expanded_documents)
        return PipelineResult(answer=answer, documents=expanded_documents, validation_errors=errors, tool_trace=tool_trace)

    async def stream_answer(self, question: str, documents: list[Document]):
        result = await self.answer(question, documents)
        for token in result.answer.split():
            yield token + " "

    async def _apply_tool_loop(self, question: str, documents: list[Document]) -> tuple[list[Document], list[dict[str, object]]]:
        if not self.tool_registry.names():
            return documents, []

        expanded_documents = [doc.model_copy(deep=True) for doc in documents]
        planned_tools = self._plan_tools(question)
        tool_trace: list[dict[str, object]] = []

        for round_index, tool_name in enumerate(planned_tools[: self.max_tool_rounds], start=1):
            tool = self.tool_registry.get(tool_name)
            if tool is None:
                continue
            if tool_name == "search_reports":
                result = await tool.run(question, expanded_documents, query=question, filters=self._infer_filters(question))
            elif tool_name == "calculator":
                result = await tool.run(question, expanded_documents, expression=self._extract_expression(question))
            else:
                result = await tool.run(question, expanded_documents)

            if result.summary or result.documents:
                tool_trace.append(
                    {
                        "round": round_index,
                        "tool": tool_name,
                        "summary": result.summary,
                        "document_count": len(result.documents),
                    }
                )
            expanded_documents.extend(result.documents)
            expanded_documents = self._dedupe_and_rank(expanded_documents)

        return expanded_documents, tool_trace

    def _plan_tools(self, question: str) -> list[str]:
        planned: list[str] = []
        indicator_keywords = ["营收", "收入", "利润", "毛利", "净利", "占比", "同比", "环比", "风险", "财务"]
        price_keywords = ["股价", "价格", "目标价", "收盘价", "市值", "涨跌幅"]
        needs_numeric_context = any(keyword in question for keyword in indicator_keywords + price_keywords)

        if any(symbol in question for symbol in ["+", "-", "*", "/", "计算", "算一下"]):
            planned.append("calculator")
        if needs_numeric_context or any(keyword in question for keyword in ["研报", "报告", "来源", "对比", "比较", "行业", "公司"]):
            planned.append("search_reports")
        if any(keyword in question for keyword in indicator_keywords):
            planned.append("get_financial_indicators")
        if any(keyword in question for keyword in price_keywords):
            planned.append("get_stock_price")

        if not planned and question:
            planned.append("search_reports")
        return planned

    def _infer_filters(self, question: str) -> dict:
        filters: dict[str, str] = {}
        industry_keywords = ["新能源", "半导体", "银行", "金融工程"]
        for keyword in industry_keywords:
            if keyword in question:
                filters["industry"] = keyword
                break
        return filters

    def _extract_expression(self, question: str) -> str:
        import re

        match = re.search(r"([-+*/().\d\s%]+)", question)
        if not match:
            return ""
        return match.group(1).strip().rstrip("？?。")

    def _dedupe_and_rank(self, documents: list[Document]) -> list[Document]:
        deduped: dict[str, Document] = {}
        for document in documents:
            existing = deduped.get(document.doc_id)
            if existing is None or document.score >= existing.score:
                deduped[document.doc_id] = document
        return sorted(deduped.values(), key=lambda item: item.score, reverse=True)
