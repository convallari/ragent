# 金融研报 RAG Agent

根据 `SystemDesign.md` 落地的可运行 MVP。当前默认使用内存研报样例、关键词检索/重排和规则 LLM，保留了替换 ES/Milvus、OpenAI/本地模型、Redis/PostgreSQL 的接口边界。

## 功能

- FastAPI 分层后端：API、应用服务、领域服务、基础设施实现
- RAG Pipeline：检索、重排序、上下文压缩
- LLM Harness：Prompt Registry、生成管道、引用校验和降级
- SSE 流式问答：`POST /api/v1/chat`
- 会话历史、报告检索、反馈、Prompt 管理接口
- React + TypeScript 前端：流式对话、行业过滤、引用展开、反馈按钮
- 本地 PDF 入库：解析 `paperdata/*.pdf`，生成 `.rag_index/reports.jsonl`
- 生产适配层：Elasticsearch Hybrid Retrieval 与 PostgreSQL 会话/反馈存储

## 本地运行

后端：

```bash
pip install -r requirements.txt
python -c "from celery_worker.tasks import rebuild_index; print(rebuild_index())"
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

默认配置会优先连接：

- Elasticsearch: `http://127.0.0.1:9200`
- PostgreSQL: `postgresql://rag:rag@127.0.0.1:5432/rag`

如果服务没有启动，系统会回退到 JSONL/内存实现，便于本地开发；启动 `docker compose up postgres elasticsearch` 后，再执行重建索引即可写入 ES。

前端：

```bash
cd frontend
npm install
npm run dev
```

打开 `http://127.0.0.1:5173`，可以尝试提问：`2025年宁德时代海外营收占比是多少？`

如果你把研报 PDF 放进 `paperdata/`，先执行索引命令，或调用：

```bash
curl -X POST http://127.0.0.1:8000/api/v1/admin/reindex
```

当前仓库已默认忽略 `paperdata/` 和 `.rag_index/`，避免把 PDF 与本地索引提交到版本库。

## 测试

```bash
pytest
cd frontend
npm run build
```

## 后续替换点

- `backend/infrastructure/retrieval/in_memory.py` 替换为 Elasticsearch / Milvus 混合检索
- `backend/infrastructure/retrieval/elasticsearch_retriever.py` 已实现 BM25 + dense vector 的 Hybrid Retrieval
- `backend/infrastructure/storage/postgres.py` 已实现 PostgreSQL 会话和反馈持久化
- `backend/infrastructure/ingestion/pdf_indexer.py` 可继续增强为表格抽取、OCR、版面识别
- `backend/infrastructure/retrieval/reranker.py` 替换为 bge-reranker 或 Cohere Rerank
- `backend/infrastructure/llm/rule_based.py` 替换为 OpenAI、本地模型或 LangChain 适配器
- `backend/infrastructure/storage/in_memory.py` 替换为 Redis / PostgreSQL
