import re
import asyncio
from typing import Any, Protocol

from backend.domain.models.document import Document


class BaseAnswerValidator(Protocol):
    def validate(self, answer: str, documents: list[Document]) -> tuple[bool, list[str]]: ...

    def ensure_grounded(self, answer: str, documents: list[Document]) -> str: ...


class CitationValidator:
    citation_pattern = re.compile(r"\[来源:\s*([A-Za-z0-9_.:-]+)\]")

    def validate(self, answer: str, documents: list[Document]) -> tuple[bool, list[str]]:
        cited_ids = set(self.citation_pattern.findall(answer))
        allowed_ids = {doc.doc_id for doc in documents}
        invalid = sorted(cited_ids - allowed_ids)
        if not cited_ids and documents:
            return False, ["答案缺少引用来源。"]
        if invalid:
            return False, [f"引用不存在: {', '.join(invalid)}"]
        return True, []

    def ensure_grounded(self, answer: str, documents: list[Document]) -> str:
        ok, errors = self.validate(answer, documents)
        if ok:
            return answer
        if not documents:
            return "依据现有研报无法回答。"
        fallback_refs = " ".join(f"[来源: {doc.doc_id}]" for doc in documents[:2])
        return f"依据现有研报无法完全确认。可参考检索到的相关片段。{fallback_refs}"


class CompositeValidator:
    def __init__(self, validators: list[BaseAnswerValidator]) -> None:
        self.validators = validators

    def validate(self, answer: str, documents: list[Document]) -> tuple[bool, list[str]]:
        ok = True
        errors: list[str] = []
        for validator in self.validators:
            validator_ok, validator_errors = validator.validate(answer, documents)
            ok = ok and validator_ok
            errors.extend(validator_errors)
        return ok, errors

    def ensure_grounded(self, answer: str, documents: list[Document]) -> str:
        ok, _ = self.validate(answer, documents)
        if ok:
            return answer

        for validator in self.validators:
            validator_ok, _ = validator.validate(answer, documents)
            if not validator_ok:
                return validator.ensure_grounded(answer, documents)

        return answer


class NLIValidator:
    def __init__(
        self,
        model_name: str,
        contradiction_threshold: float = 0.2,
        max_sentences: int = 8,
        max_context_chars: int = 6000,
    ) -> None:
        self.model_name = model_name
        self.contradiction_threshold = contradiction_threshold
        self.max_sentences = max_sentences
        self.max_context_chars = max_context_chars
        self._pipeline: Any | None = None

    def validate(self, answer: str, documents: list[Document]) -> tuple[bool, list[str]]:
        if not answer.strip() or not documents:
            return True, []

        sentences = self._split_sentences(answer)[: self.max_sentences]
        if not sentences:
            return True, []

        context = self._build_context(documents)
        contradiction_sentences: list[str] = []

        for sentence in sentences:
            label = self._classify_sync(premise=context, hypothesis=sentence)
            if label == "contradiction":
                contradiction_sentences.append(sentence)

        contradiction_ratio = len(contradiction_sentences) / max(1, len(sentences))
        if contradiction_ratio > self.contradiction_threshold:
            examples = "；".join(contradiction_sentences[:2])
            return (
                False,
                [
                    f"NLI 事实性校验失败：矛盾比例={contradiction_ratio:.2f} (阈值={self.contradiction_threshold:.2f})",
                    f"疑似矛盾陈述示例：{examples}" if examples else "疑似矛盾陈述过多",
                ],
            )

        return True, []

    def ensure_grounded(self, answer: str, documents: list[Document]) -> str:
        ok, _ = self.validate(answer, documents)
        if ok:
            return answer
        if not documents:
            return "依据现有研报无法回答。"
        refs = " ".join(f"[来源: {doc.doc_id}]" for doc in documents[:2])
        return f"依据现有研报无法确认上述结论（NLI 检测到矛盾风险）。建议重新限定问题或提供更多上下文。{refs}"

    def _split_sentences(self, text: str) -> list[str]:
        parts = re.split(r"[。！？!?；;\n]+", text)
        return [part.strip() for part in parts if part.strip()]

    def _build_context(self, documents: list[Document]) -> str:
        chunks: list[str] = []
        total = 0
        for doc in documents:
            piece = f"[{doc.doc_id}] {doc.metadata.title}\n{doc.content}".strip()
            if not piece:
                continue
            if total + len(piece) > self.max_context_chars:
                remaining = max(0, self.max_context_chars - total)
                if remaining > 200:
                    chunks.append(piece[:remaining])
                break
            chunks.append(piece)
            total += len(piece)
        return "\n\n".join(chunks)

    def _get_pipeline(self):
        if self._pipeline is None:
            try:
                from transformers import pipeline  # type: ignore
            except ModuleNotFoundError as exc:
                raise RuntimeError("transformers is required for NLI validation") from exc

            self._pipeline = pipeline(
                task="text-classification",
                model=self.model_name,
                tokenizer=self.model_name,
                return_all_scores=True,
            )
        return self._pipeline

    def _classify_sync(self, premise: str, hypothesis: str) -> str:
        # transformers pipeline is sync and can be slow; keep it behind a sync boundary.
        clf = self._get_pipeline()
        result = clf({"text": premise, "text_pair": hypothesis})
        if not result:
            return "neutral"
        scores = result[0]
        best = max(scores, key=lambda item: float(item.get("score", 0.0)))
        label = str(best.get("label", "neutral"))

        kind = self._normalize_label(clf, label)
        return kind

    def _normalize_label(self, clf: Any, label: str) -> str:
        lowered = label.lower()
        if "contrad" in lowered:
            return "contradiction"
        if "entail" in lowered:
            return "entailment"
        if "neutral" in lowered:
            return "neutral"

        if lowered.startswith("label_"):
            try:
                idx = int(lowered.split("_")[-1])
                mapped = str(getattr(getattr(clf, "model", None), "config", None).id2label.get(idx, "neutral"))
                mapped_lower = mapped.lower()
                if "contrad" in mapped_lower:
                    return "contradiction"
                if "entail" in mapped_lower:
                    return "entailment"
                if "neutral" in mapped_lower:
                    return "neutral"
            except Exception:
                pass
        return "neutral"
