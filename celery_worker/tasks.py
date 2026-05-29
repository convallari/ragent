from backend.config.settings import get_settings
from backend.infrastructure.ingestion import PDFReportIndexer


def rebuild_index() -> dict:
    settings = get_settings()
    result = PDFReportIndexer(
        chunk_chars=settings.pdf_chunk_chars,
        chunk_overlap=settings.pdf_chunk_overlap,
    ).rebuild(settings.paper_data_dir, settings.report_index_path)
    return {
        "status": "ok",
        "pdf_count": result.pdf_count,
        "document_count": result.document_count,
        "index_path": result.index_path,
        "skipped_files": result.skipped_files,
    }


def run_offline_evaluation() -> dict[str, str]:
    return {"status": "not_configured", "detail": "Replace with dataset evaluation workflow."}
