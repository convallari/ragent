from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    report_id: str
    title: str
    company: str | None = None
    industry: str | None = None
    report_date: date | None = None
    analyst: str | None = None
    page_number: int | None = None
    doc_type: str | None = None
    source_url: str | None = None
    layout_summary: str | None = None
    table_count: int | None = None


class Document(BaseModel):
    doc_id: str
    content: str
    metadata: DocumentMetadata
    score: float = 0.0
    highlights: list[str] = Field(default_factory=list)

    def citation_payload(self) -> dict[str, Any]:
        return {
            "doc_id": self.doc_id,
            "report_id": self.metadata.report_id,
            "title": self.metadata.title,
            "company": self.metadata.company,
            "industry": self.metadata.industry,
            "page": self.metadata.page_number,
            "snippet": self.content[:240],
            "score": round(self.score, 4),
        }
