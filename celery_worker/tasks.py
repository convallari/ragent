import asyncio

from backend.config.settings import get_settings
from backend.application.evaluation_runner import OfflineEvaluationRunner
from backend.api.deps import get_rag_pipeline, get_reasoning_pipeline
from backend.infrastructure.embedding import OpenAIEmbedder
from backend.infrastructure.ingestion import PDFReportIndexer
from backend.infrastructure.retrieval import ElasticsearchReportStore
from celery_worker.app import celery_app


@celery_app.task(name="celery_worker.tasks.rebuild_index")
def rebuild_index() -> dict:
    settings = get_settings()
    if not settings.openai_api_key:
        raise RuntimeError("RAG_OPENAI_API_KEY is required for indexing embeddings")
    result = PDFReportIndexer(
        chunk_chars=settings.pdf_chunk_chars,
        chunk_overlap=settings.pdf_chunk_overlap,
    ).rebuild(settings.paper_data_dir, settings.report_index_path)
    search_backend = {"backend": "jsonl", "status": "ok"}
    if settings.retrieval_backend == "elasticsearch":
        documents = PDFReportIndexer(
            chunk_chars=settings.pdf_chunk_chars,
            chunk_overlap=settings.pdf_chunk_overlap,
        ).parse_directory(settings.paper_data_dir)
        embedder = OpenAIEmbedder(
            model=settings.openai_embedding_model,
            dimension=settings.embedding_dimension,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            send_dimensions=settings.openai_embedding_send_dimensions,
        )
        store = ElasticsearchReportStore(
            url=settings.elasticsearch_url,
            index_name=settings.elasticsearch_index,
            embedder=embedder,
        )
        store.recreate_index()
        store.bulk_index(documents)
        search_backend = {
            "backend": "elasticsearch",
            "status": "ok",
            "index": settings.elasticsearch_index,
        }
    return {
        "status": "ok",
        "pdf_count": result.pdf_count,
        "document_count": result.document_count,
        "index_path": result.index_path,
        "search_backend": search_backend,
        "skipped_files": result.skipped_files,
    }


@celery_app.task(name="celery_worker.tasks.run_offline_evaluation")
def run_offline_evaluation() -> dict[str, str]:
    settings = get_settings()
    runner = OfflineEvaluationRunner(
        rag_pipeline=get_rag_pipeline(),
        reasoning_pipeline=get_reasoning_pipeline(),
        settings=settings,
    )
    return asyncio.run(runner.run())
