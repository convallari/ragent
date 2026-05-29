import hashlib
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pypdf import PdfReader

from backend.domain.models.document import Document, DocumentMetadata
from backend.infrastructure.retrieval.document_index import save_documents_to_jsonl


@dataclass
class PDFIndexResult:
    pdf_count: int
    document_count: int
    index_path: str
    skipped_files: list[str]


class PDFReportIndexer:
    def __init__(self, chunk_chars: int = 900, chunk_overlap: int = 120) -> None:
        self.chunk_chars = chunk_chars
        self.chunk_overlap = chunk_overlap

    def rebuild(self, paper_dir: str | Path, index_path: str | Path) -> PDFIndexResult:
        documents, pdf_count, skipped = self.parse_directory_with_errors(paper_dir)
        save_documents_to_jsonl(documents, index_path)
        return PDFIndexResult(
            pdf_count=pdf_count,
            document_count=len(documents),
            index_path=str(index_path),
            skipped_files=skipped,
        )

    def parse_directory(self, paper_dir: str | Path) -> list[Document]:
        documents, _, _ = self.parse_directory_with_errors(paper_dir)
        return documents

    def parse_directory_with_errors(self, paper_dir: str | Path) -> tuple[list[Document], int, list[str]]:
        paper_path = Path(paper_dir)
        pdf_files = sorted(paper_path.glob("*.pdf")) if paper_path.exists() else []
        documents: list[Document] = []
        skipped: list[str] = []

        for pdf_file in pdf_files:
            try:
                documents.extend(self._parse_pdf(pdf_file))
            except Exception as exc:  # PDF extraction should not fail the whole batch.
                skipped.append(f"{pdf_file.name}: {exc}")

        return documents, len(pdf_files), skipped

    def _parse_pdf(self, pdf_file: Path) -> list[Document]:
        metadata = self._metadata_from_filename(pdf_file)
        reader = PdfReader(str(pdf_file))
        documents: list[Document] = []

        for page_index, page in enumerate(reader.pages, start=1):
            text = self._normalize_text(page.extract_text() or "")
            if not text:
                continue
            for chunk_index, chunk in enumerate(self._chunk_text(text), start=1):
                doc_hash = hashlib.sha1(f"{pdf_file.name}:{page_index}:{chunk_index}".encode("utf-8")).hexdigest()[:10]
                page_metadata = metadata.model_copy(update={"page_number": page_index})
                documents.append(
                    Document(
                        doc_id=f"{metadata.report_id}-p{page_index}-c{chunk_index}-{doc_hash}",
                        content=chunk,
                        metadata=page_metadata,
                    )
                )
        return documents

    def _metadata_from_filename(self, pdf_file: Path) -> DocumentMetadata:
        stem = pdf_file.stem
        match = re.match(r"(?P<date>\d{8})-(?P<analyst>[^-]+)-(?P<title>.+)", stem)
        report_date = None
        analyst = None
        title = stem
        if match:
            raw_date = match.group("date")
            report_date = date(int(raw_date[:4]), int(raw_date[4:6]), int(raw_date[6:8]))
            analyst = match.group("analyst")
            title = match.group("title")

        report_hash = hashlib.sha1(stem.encode("utf-8")).hexdigest()[:8]
        return DocumentMetadata(
            report_id=f"pdf-{report_hash}",
            title=title,
            company=None,
            industry=self._infer_industry(title),
            report_date=report_date,
            analyst=analyst,
            page_number=None,
            doc_type=self._infer_doc_type(title),
            source_url=str(pdf_file),
        )

    def _infer_industry(self, title: str) -> str:
        if any(keyword in title for keyword in ["金融工程", "量化", "择时", "选股", "因子", "技术指标", "技术分析"]):
            return "金融工程"
        return "研报"

    def _infer_doc_type(self, title: str) -> str:
        if "专题" in title:
            return "专题"
        if "深度" in title:
            return "深度"
        if "策略" in title or "择时" in title:
            return "策略"
        if "评论" in title:
            return "评论"
        return "研报"

    def _normalize_text(self, text: str) -> str:
        normalized = re.sub(r"\s+", " ", text)
        return normalized.strip()

    def _chunk_text(self, text: str) -> list[str]:
        if len(text) <= self.chunk_chars:
            return [text]

        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + self.chunk_chars, len(text))
            chunk = text[start:end]
            sentence_end = max(chunk.rfind("。"), chunk.rfind("；"), chunk.rfind("."), chunk.rfind(";"))
            if sentence_end > self.chunk_chars * 0.5:
                end = start + sentence_end + 1
                chunk = text[start:end]
            chunks.append(chunk.strip())
            if end >= len(text):
                break
            start = max(end - self.chunk_overlap, start + 1)
        return [chunk for chunk in chunks if chunk]
