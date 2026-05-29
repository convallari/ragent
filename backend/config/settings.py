from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Financial Research RAG Agent"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    default_top_k: int = 6
    rerank_top_k: int = 4
    paper_data_dir: str = "paperdata"
    report_index_path: str = ".rag_index/reports.jsonl"
    pdf_chunk_chars: int = 900
    pdf_chunk_overlap: int = 120
    retrieval_backend: str = "elasticsearch"
    storage_backend: str = "postgres"
    elasticsearch_url: str = "http://127.0.0.1:9200"
    elasticsearch_index: str = "research_reports"
    embedding_dimension: int = 384
    postgres_dsn: str = "postgresql://rag:rag@127.0.0.1:5432/rag"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="RAG_")


@lru_cache
def get_settings() -> Settings:
    return Settings()
