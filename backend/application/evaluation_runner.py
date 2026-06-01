from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from backend.config.settings import Settings
from backend.domain.llm_harness.pipeline import ReasoningPipeline
from backend.domain.llm_harness.validators import CitationValidator
from backend.domain.rag.pipeline import RAGPipeline


@dataclass(slots=True)
class EvaluationCase:
    question: str
    expected_doc_ids: list[str]
    expected_phrases: list[str]


@dataclass(slots=True)
class EvaluationCaseResult:
    question: str
    expected_doc_ids: list[str]
    retrieved_doc_ids: list[str]
    cited_doc_ids: list[str]
    recall_hit: bool
    citation_valid: bool
    phrase_hit: bool
    answer: str
    validation_errors: list[str]


class OfflineEvaluationRunner:
    def __init__(
        self,
        rag_pipeline: RAGPipeline,
        reasoning_pipeline: ReasoningPipeline,
        settings: Settings,
        output_path: str | Path | None = None,
        cases: list[EvaluationCase] | None = None,
        validator: CitationValidator | None = None,
    ) -> None:
        self.rag_pipeline = rag_pipeline
        self.reasoning_pipeline = reasoning_pipeline
        self.settings = settings
        self.output_path = Path(output_path or Path(settings.report_index_path).with_name("evaluation_latest.json"))
        self.cases = cases or self._default_cases()
        self.validator = validator or CitationValidator()

    async def run(self) -> dict:
        case_results: list[EvaluationCaseResult] = []
        for case in self.cases:
            documents = await self.rag_pipeline.retrieve_context(
                query=case.question,
                filters={},
                top_k=self.settings.default_top_k,
                rerank_top_k=self.settings.rerank_top_k,
            )
            result = await self.reasoning_pipeline.answer(case.question, documents)
            retrieved_doc_ids = [doc.doc_id for doc in documents]
            cited_doc_ids = list(dict.fromkeys(self.validator.citation_pattern.findall(result.answer)))
            recall_hit = any(doc_id in retrieved_doc_ids for doc_id in case.expected_doc_ids)
            citation_valid = bool(cited_doc_ids) and all(doc_id in retrieved_doc_ids for doc_id in cited_doc_ids)
            phrase_hit = not case.expected_phrases or any(phrase in result.answer for phrase in case.expected_phrases)
            case_results.append(
                EvaluationCaseResult(
                    question=case.question,
                    expected_doc_ids=case.expected_doc_ids,
                    retrieved_doc_ids=retrieved_doc_ids,
                    cited_doc_ids=cited_doc_ids,
                    recall_hit=recall_hit,
                    citation_valid=citation_valid,
                    phrase_hit=phrase_hit,
                    answer=result.answer,
                    validation_errors=result.validation_errors,
                )
            )

        total = max(len(case_results), 1)
        retrieval_recall_at_k = sum(1 for item in case_results if item.recall_hit) / total
        citation_valid_rate = sum(1 for item in case_results if item.citation_valid) / total
        phrase_hit_rate = sum(1 for item in case_results if item.phrase_hit) / total
        mrr = sum(self._reciprocal_rank(item) for item in case_results) / total
        hallucination_rate = sum(1 for item in case_results if item.validation_errors) / total

        payload = {
            "status": "ok",
            "generated_at": self._timestamp(),
            "total_cases": len(case_results),
            "metrics": {
                "retrieval_recall_at_k": round(retrieval_recall_at_k, 4),
                "mrr": round(mrr, 4),
                "citation_valid_rate": round(citation_valid_rate, 4),
                "phrase_hit_rate": round(phrase_hit_rate, 4),
                "hallucination_rate": round(hallucination_rate, 4),
            },
            "cases": [asdict(item) for item in case_results],
        }

        previous = self._load_previous()
        if previous:
            payload["previous_metrics"] = previous.get("metrics", {})
            payload["regression"] = self._is_regression(payload["metrics"], previous.get("metrics", {}))
        else:
            payload["regression"] = False

        self._persist(payload)
        return payload

    def _default_cases(self) -> list[EvaluationCase]:
        return [
            EvaluationCase(
                question="2025年宁德时代海外营收占比是多少？",
                expected_doc_ids=["rep-ningde-2025-p12"],
                expected_phrases=["32%", "海外收入占比"],
            ),
            EvaluationCase(
                question="半导体行业有哪些风险？",
                expected_doc_ids=["rep-semi-2025-p4"],
                expected_phrases=["价格波动", "海外限制政策"],
            ),
            EvaluationCase(
                question="银行业的利润弹性取决于什么？",
                expected_doc_ids=["rep-bank-2024-p8"],
                expected_phrases=["负债成本改善", "拨备释放"],
            ),
        ]

    def _load_previous(self) -> dict | None:
        if not self.output_path.exists():
            return None
        try:
            return json.loads(self.output_path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def _persist(self, payload: dict) -> None:
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _is_regression(self, current: dict, previous: dict) -> bool:
        for key in ["retrieval_recall_at_k", "mrr", "citation_valid_rate", "phrase_hit_rate"]:
            if key in current and key in previous and current[key] + 0.05 < previous[key]:
                return True
        if "hallucination_rate" in current and "hallucination_rate" in previous:
            if current["hallucination_rate"] > previous["hallucination_rate"] + 0.05:
                return True
        return False

    def _reciprocal_rank(self, result: EvaluationCaseResult) -> float:
        for idx, doc_id in enumerate(result.retrieved_doc_ids, start=1):
            if doc_id in result.expected_doc_ids:
                return 1.0 / idx
        return 0.0

    def _timestamp(self) -> str:
        from datetime import datetime, timezone

        return datetime.now(timezone.utc).isoformat()