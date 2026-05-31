from prometheus_client import Counter, Histogram

rag_retrieval_duration = Histogram(
    "rag_retrieval_duration_seconds",
    "Latency for RAG retrieval (including rerank and compression)",
)

llm_generation_duration = Histogram(
    "llm_generation_duration_seconds",
    "Latency for LLM generation",
)

llm_tokens_total = Counter(
    "llm_tokens_total",
    "Total tokens consumed by LLM calls",
    ["kind"],
)

validator_failures_total = Counter(
    "validator_failures_total",
    "Validation failures reported by grounding/NLI validators",
    ["validator"],
)

cache_hits_total = Counter(
    "cache_hits_total",
    "Cache hits by cache name",
    ["cache"],
)

cache_misses_total = Counter(
    "cache_misses_total",
    "Cache misses by cache name",
    ["cache"],
)
