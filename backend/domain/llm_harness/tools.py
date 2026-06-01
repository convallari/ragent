from __future__ import annotations

import ast
import operator
import re
import httpx
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from backend.domain.models.document import Document, DocumentMetadata
from backend.config.settings import get_settings
from backend.domain.rag.pipeline import RAGPipeline


@dataclass(slots=True)
class ToolResult:
    documents: list[Document] = field(default_factory=list)
    summary: str = ""


class BaseTool(ABC):
    name: str
    description: str

    @abstractmethod
    async def run(self, question: str, documents: list[Document], **kwargs) -> ToolResult:
        raise NotImplementedError


class SearchReportsTool(BaseTool):
    name = "search_reports"
    description = "Search the report corpus with optional metadata filters."

    def __init__(self, rag_pipeline: RAGPipeline, top_k: int = 5) -> None:
        self.rag_pipeline = rag_pipeline
        self.top_k = top_k

    async def run(self, question: str, documents: list[Document], **kwargs) -> ToolResult:
        filters = kwargs.get("filters") or {}
        query = kwargs.get("query") or question
        candidates = await self.rag_pipeline.retriever.retrieve(query=query, filters=filters, top_k=self.top_k)
        return ToolResult(documents=candidates, summary=f"检索到 {len(candidates)} 篇相关研报片段。")


class FinancialIndicatorsTool(BaseTool):
    name = "get_financial_indicators"
    description = "Extract financial indicators and numeric statements from retrieved report fragments."

    def __init__(self, api_url: str | None = None, api_key: str | None = None, timeout: float = 10.0) -> None:
        settings = get_settings()
        self.api_url = api_url or settings.financial_api_url
        self.api_key = api_key or settings.financial_api_key
        self.timeout = timeout

    async def run(self, question: str, documents: list[Document], **kwargs) -> ToolResult:
        if not self.api_url or not self.api_key:
            raise RuntimeError("financial_api_url and financial_api_key must be configured")

        payload = {
            "question": question,
            "documents": [doc.model_dump() for doc in documents],
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(self.api_url, json=payload, headers=headers)
        if response.status_code >= 400:
            raise RuntimeError(f"Financial indicators API failed: {response.status_code} {response.text}")
        data = response.json()
        extracted = _documents_from_api(data)
        summary = data.get("summary", f"抽取到 {len(extracted)} 条财务指标片段。")
        return ToolResult(documents=extracted, summary=summary)


class StockPriceTool(BaseTool):
    name = "get_stock_price"
    description = "Extract stock price or target price statements from retrieved report fragments."

    def __init__(self, api_url: str | None = None, api_key: str | None = None, timeout: float = 10.0) -> None:
        settings = get_settings()
        self.api_url = api_url or settings.stock_price_api_url
        self.api_key = api_key or settings.stock_price_api_key
        self.timeout = timeout

    async def run(self, question: str, documents: list[Document], **kwargs) -> ToolResult:
        if not self.api_url or not self.api_key:
            raise RuntimeError("stock_price_api_url and stock_price_api_key must be configured")

        payload = {
            "question": question,
            "documents": [doc.model_dump() for doc in documents],
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(self.api_url, json=payload, headers=headers)
        if response.status_code >= 400:
            raise RuntimeError(f"Stock price API failed: {response.status_code} {response.text}")
        data = response.json()
        extracted = _documents_from_api(data)
        summary = data.get("summary", f"抽取到 {len(extracted)} 条股价相关片段。")
        return ToolResult(documents=extracted, summary=summary)


def _documents_from_api(payload: dict) -> list[Document]:
    items = payload.get("items") or []
    extracted: list[Document] = []
    for item in items:
        if isinstance(item, dict) and "doc_id" in item and "metadata" in item:
            extracted.append(Document.model_validate(item))
        elif isinstance(item, dict) and "content" in item:
            metadata_payload = item.get("metadata") or {
                "report_id": item.get("doc_id", "tool-extract"),
                "title": item.get("title", "工具提取"),
            }
            extracted.append(
                Document(
                    doc_id=item.get("doc_id", "tool-extract"),
                    content=item["content"],
                    metadata=DocumentMetadata.model_validate(metadata_payload),
                    score=float(item.get("score", 0.0)),
                    highlights=item.get("highlights", []),
                )
            )
    return extracted


class CalculatorTool(BaseTool):
    name = "calculator"
    description = "Safely evaluate a simple arithmetic expression."

    _operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
        ast.FloorDiv: operator.floordiv,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    async def run(self, question: str, documents: list[Document], **kwargs) -> ToolResult:
        expression = kwargs.get("expression") or self._extract_expression(question)
        if not expression:
            return ToolResult(summary="未提取到可计算表达式。")
        try:
            value = self._evaluate(expression)
        except Exception as exc:
            return ToolResult(summary=f"表达式计算失败: {exc}")

        doc = Document(
            doc_id="tool-calculator",
            content=f"计算结果: {expression} = {value}",
            metadata=documents[0].metadata.model_copy(deep=True) if documents else self._placeholder_metadata(),
            score=max((item.score for item in documents), default=0.0) + 0.1,
            highlights=[f"{expression} = {value}"],
        )
        return ToolResult(documents=[doc], summary=f"计算完成: {expression} = {value}")

    def _extract_expression(self, question: str) -> str:
        cleaned = question.replace("计算", "").replace("请", "").replace("一下", "")
        match = re.search(r"([-+*/().\d\s%]+)", cleaned)
        if not match:
            return ""
        expression = match.group(1).strip().rstrip("？?。")
        return expression.replace("%", "/100") if expression else ""

    def _evaluate(self, expression: str) -> float:
        tree = ast.parse(expression, mode="eval")
        return float(self._eval_node(tree.body))

    def _eval_node(self, node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in self._operators:
            return self._operators[type(node.op)](self._eval_node(node.left), self._eval_node(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in self._operators:
            return self._operators[type(node.op)](self._eval_node(node.operand))
        raise ValueError("只支持简单算术表达式")

    def _placeholder_metadata(self):
        from backend.domain.models.document import DocumentMetadata

        return DocumentMetadata(report_id="tool-calculator", title="calculator", industry="工具")


class ToolRegistry:
    def __init__(self, tools: list[BaseTool] | None = None) -> None:
        self._tools = {tool.name: tool for tool in (tools or [])}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return list(self._tools)