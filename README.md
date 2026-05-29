# 金融研报 RAG Agent

根据 `SystemDesign.md` 落地的可运行 MVP。当前默认使用内存研报样例、关键词检索/重排和规则 LLM，保留了替换 ES/Milvus、OpenAI/本地模型、Redis/PostgreSQL 的接口边界。

## 功能

- FastAPI 分层后端：API、应用服务、领域服务、基础设施实现
- RAG Pipeline：检索、重排序、上下文压缩
- LLM Harness：Prompt Registry、生成管道、引用校验和降级
- SSE 流式问答：`POST /api/v1/chat`
- 会话历史、报告检索、反馈、Prompt 管理接口
- React + TypeScript 前端：流式对话、行业过滤、引用展开、反馈按钮

## 本地运行

后端：

```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

前端：

```bash
cd frontend
npm install
npm run dev
```

打开 `http://127.0.0.1:5173`，可以尝试提问：`2025年宁德时代海外营收占比是多少？`

## 测试

```bash
pytest
cd frontend
npm run build
```

## 后续替换点

- `backend/infrastructure/retrieval/in_memory.py` 替换为 Elasticsearch / Milvus 混合检索
- `backend/infrastructure/retrieval/reranker.py` 替换为 bge-reranker 或 Cohere Rerank
- `backend/infrastructure/llm/rule_based.py` 替换为 OpenAI、本地模型或 LangChain 适配器
- `backend/infrastructure/storage/in_memory.py` 替换为 Redis / PostgreSQL
