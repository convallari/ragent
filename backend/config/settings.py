from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Financial Research RAG Agent"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    default_top_k: int = 50
    rerank_top_k: int = 10
    paper_data_dir: str = "paperdata"
    report_index_path: str = ".rag_index/reports.jsonl"
    pdf_chunk_chars: int = 900
    pdf_chunk_overlap: int = 120
    retrieval_backend: str = "elasticsearch"
    storage_backend: str = "postgres"
    elasticsearch_url: str = "http://127.0.0.1:9200"
    elasticsearch_index: str = "research_reports"
    embedding_backend: str = "dashscope"
    embedding_dimension: int = 1024
    openai_embedding_model: str = "text-embedding-v4"
    openai_embedding_send_dimensions: bool = False
    openai_api_key: str | None = None
    openai_base_url: str | None = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    llm_backend: str = "openai"
    openai_chat_model: str = "qwen3.6-plus"
    reranker_backend: str = "cohere"
    cohere_api_key: str | None = None
    cohere_base_url: str = "https://api.cohere.com"
    cohere_rerank_model: str = "rerank-multilingual-v3.0"
    financial_api_url: str | None = None
    financial_api_key: str | None = None
    stock_price_api_url: str | None = None
    stock_price_api_key: str | None = None
    postgres_dsn: str = "postgresql://rag:rag@127.0.0.1:5432/rag"
    redis_url: str = "redis://127.0.0.1:6379/0"
    cache_ttl_seconds: int = 900
    rate_limit_per_minute: int = 60
    nli_enabled: bool = True
    nli_model: str = "roberta-large-mnli"
    nli_contradiction_threshold: float = 0.2
    nli_max_sentences: int = 8
    nli_max_context_chars: int = 6000
    jwt_algorithm: str = "RS256"
    jwt_private_key_path: str = ".secrets/jwt_private.pem"
    jwt_public_key_path: str = ".secrets/jwt_public.pem"
    jwt_issuer: str = "rag-agent"
    jwt_audience: str = "rag-client"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    auth_admin_user: str = "admin"
    auth_admin_password: str | None = None
    otel_service_name: str = "financial-rag"
    otel_exporter_otlp_endpoint: str = "http://127.0.0.1:4317"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="RAG_")


@lru_cache
def get_settings() -> Settings:
    return Settings()
