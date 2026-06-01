import hashlib
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pdfplumber
import pytesseract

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
        documents: list[Document] = []

        with pdfplumber.open(pdf_file) as pdf:
            for page_index, page in enumerate(pdf.pages, start=1):
                text = self._normalize_text(page.extract_text() or "")
                tables = self._extract_tables(page)
                if len(text) < 20:
                    text = self._normalize_text(self._ocr_page(page) or text)
                merged = self._merge_text_and_tables(text, tables)
                if not merged:
                    continue
                layout_summary = self._layout_summary(page, tables)
                page_metadata = metadata.model_copy(
                    update={
                        "page_number": page_index,
                        "layout_summary": layout_summary,
                        "table_count": len(tables),
                    }
                )
                for chunk_index, chunk in enumerate(self._chunk_text(merged), start=1):
                    doc_hash = hashlib.sha1(f"{pdf_file.name}:{page_index}:{chunk_index}".encode("utf-8")).hexdigest()[:10]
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

    def _extract_tables(self, page) -> list[list[list[str]]]:
        tables = page.extract_tables() or []
        return [table for table in tables if table]

    def _merge_text_and_tables(self, text: str, tables: list[list[list[str]]]) -> str:
        if not tables:
            return text
        table_blocks = []
        for table in tables:
            table_blocks.append(self._table_to_markdown(table))
        blocks = [block for block in [text, "\n\n".join(table_blocks)] if block]
        return "\n\n".join(blocks).strip()

    def _table_to_markdown(self, table: list[list[str]]) -> str:
        if not table:
            return ""
        header = [cell or "" for cell in table[0]]
        rows = [[cell or "" for cell in row] for row in table[1:]]
        lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(["---"] * len(header)) + " |"]
        for row in rows:
            lines.append("| " + " | ".join(row) + " |")
        return "\n".join(lines)

    def _ocr_page(self, page) -> str:
        try:
            pytesseract.get_tesseract_version()
        except Exception as exc:
            raise RuntimeError("Tesseract OCR is required for scanned PDFs") from exc
        image = page.to_image(resolution=300).original
        return pytesseract.image_to_string(image, lang="chi_sim+eng")

    def _layout_summary(self, page, tables: list[list[list[str]]]) -> str:
        words = page.extract_words() or []
        return f"words={len(words)} tables={len(tables)} width={page.width} height={page.height}"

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
