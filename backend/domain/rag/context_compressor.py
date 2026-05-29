import re

from backend.domain.models.document import Document


class ContextCompressor:
    def compress(self, question: str, documents: list[Document], max_sentences: int = 3) -> list[Document]:
        query_terms = set(self._tokens(question))
        compressed: list[Document] = []
        for doc in documents:
            sentences = self._split_sentences(doc.content)
            ranked = sorted(
                enumerate(sentences),
                key=lambda item: self._overlap_score(query_terms, item[1]),
                reverse=True,
            )
            selected_indexes = sorted(index for index, _ in ranked[:max_sentences])
            selected = [sentences[index] for index in selected_indexes if sentences[index].strip()]
            if not selected:
                selected = sentences[:1]
            copied = doc.model_copy(deep=True)
            copied.content = " ".join(selected)
            copied.highlights = selected
            compressed.append(copied)
        return compressed

    def _split_sentences(self, text: str) -> list[str]:
        parts = re.split(r"(?<=[。！？.!?])\s*", text)
        return [part.strip() for part in parts if part.strip()]

    def _tokens(self, text: str) -> list[str]:
        return re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]", text.lower())

    def _overlap_score(self, query_terms: set[str], sentence: str) -> float:
        sentence_terms = set(self._tokens(sentence))
        if not sentence_terms:
            return 0.0
        return len(query_terms & sentence_terms) / len(sentence_terms)
