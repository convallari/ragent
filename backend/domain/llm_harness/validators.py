import re

from backend.domain.models.document import Document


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
