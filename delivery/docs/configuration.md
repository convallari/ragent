# Configuration

## Required Secrets
- OpenAI-compatible API key (DashScope)
- Cohere API key
- JWT private/public keys (RS256)
- Admin password

## Required Services
- Redis
- PostgreSQL
- Elasticsearch

## Key Environment Variables
- `RAG_OPENAI_API_KEY`
- `RAG_OPENAI_BASE_URL`
- `RAG_OPENAI_EMBEDDING_MODEL`
- `RAG_OPENAI_CHAT_MODEL`
- `RAG_COHERE_API_KEY`
- `RAG_REDIS_URL`
- `RAG_POSTGRES_DSN`
- `RAG_ELASTICSEARCH_URL`
- `RAG_JWT_PRIVATE_KEY_PATH`
- `RAG_JWT_PUBLIC_KEY_PATH`
