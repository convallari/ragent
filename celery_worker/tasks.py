from backend.config.settings import get_settings
from backend.infrastructure.embedding import HashingEmbedder
from backend.infrastructure.ingestion import PDFReportIndexer
from backend.infrastructure.retrieval import ElasticsearchReportStore


def rebuild_index() -> dict:
    settings = get_settings()
    result = PDFReportIndexer(
        chunk_chars=settings.pdf_chunk_chars,
        chunk_overlap=settings.pdf_chunk_overlap,
    ).rebuild(settings.paper_data_dir, settings.report_index_path)
    search_backend = {"backend": "jsonl", "status": "ok"}
    if settings.retrieval_backend == "elasticsearch":
        try:
            documents = PDFReportIndexer(
                chunk_chars=settings.pdf_chunk_chars,
                chunk_overlap=settings.pdf_chunk_overlap,
            ).parse_directory(settings.paper_data_dir)
            store = ElasticsearchReportStore(
                url=settings.elasticsearch_url,
                index_name=settings.elasticsearch_index,
                embedder=HashingEmbedder(settings.embedding_dimension),
            )
            store.recreate_index()
            store.bulk_index(documents)
            search_backend = {
                "backend": "elasticsearch",
                "status": "ok",
                "index": settings.elasticsearch_index,
            }
        except Exception as exc:
            search_backend = {
                "backend": "elasticsearch",
                "status": "unavailable",
                "error": str(exc),
                "fallback": "jsonl",
            }
    return {
        "status": "ok",
        "pdf_count": result.pdf_count,
        "document_count": result.document_count,
        "index_path": result.index_path,
        "search_backend": search_backend,
        "skipped_files": result.skipped_files,
    }


def run_offline_evaluation() -> dict[str, str]:
    return {"status": "not_configured", "detail": "Replace with dataset evaluation workflow."}
