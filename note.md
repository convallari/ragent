

1. 嵌入与检索
用户问题
├─→ 阿里云 DashScope 调用 tongyi-embedding-vision-flash → 生成稠密向量
├─→ Elasticsearch BM25 检索
├─→ 两路结果融合（RRF）→ 候选 Top 50
├─→ 调用 Reranker API（Cohere）→ Top 10
└─→ 送入 LLM 生成答案


embedding model示例:
```
import os
from openai import OpenAI

input_text = "衣服的质量杠杠的"

client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),  
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
)

completion = client.embeddings.create(
    model="text-embedding-v4",
    input=input_text
)

print(completion.model_dump_json())
```
```
import dashscope

text = "通用多模态表征模型示例"
input = [{'text': text}]
resp = dashscope.MultiModalEmbedding.call(
    model="tongyi-embedding-vision-flash-2026-03-06",
    input=input
)

print(resp)
```

Reranker：Cohere Rerank API


2. 研报数据：研报检索（内部知识库）由paperdata/目录下pdf自建

3. 自签 JWT + FastAPI 中间件
JWT 细节：有效期与 Refresh Token
建议：采用 Access Token + Refresh Token 双令牌机制，有效期分别为 30 分钟和 7 天。

令牌设计
令牌类型	有效期	存储位置	用途
Access Token	30 分钟	前端内存（React state/变量）	所有 API 请求的授权头
Refresh Token	7 天	httpOnly, Secure, SameSite=Strict Cookie	透明刷新 Access Token
理由
Access Token 短时效（30分钟）：即使泄露，影响窗口短，符合金融系统安全实践。

Refresh Token 长时效（7天）：减少用户频繁登录，7天后需重新认证，兼顾安全与体验。

Refresh Token 存储在 Cookie 中，而不是 localStorage，可防 XSS 窃取。

后端在 /api/v1/auth/refresh 端点验证 Refresh Token，若有效则下发新 Access Token，并可选轮换旧 Refresh Token（提升安全性）。

配置示例（FastAPI 中间件）
python
# 验证 Access Token
ACCESS_TOKEN_EXPIRE_MINUTES = 30
# 刷新令牌有效期
REFRESH_TOKEN_EXPIRE_DAYS = 7
# 签发算法 HS256（若单服务）或 RS256（若多服务）
ALGORITHM = "RS256"  # 推荐使用非对称，方便多服务验签
无 Refresh Token 方案（不推荐）
如果系统是纯内网且用户会话需求极低，可用单 Access Token 设 12 小时有效期，但会增大泄露风险。

4. 监控与分布式追踪方案
4.1 需求
监控服务健康度（QPS、延迟、错误率）

追踪单次问答请求在各组件（API→RAG→LLM→检索）的全链路耗时

可视化幻觉率、Token 消耗、缓存命中率等业务指标

告警及时通知（如幻觉率突增、LLM 服务不可用）

4.2 推荐方案：Prometheus + Grafana + OpenTelemetry
是，强烈推荐采用该技术栈，并做如下定制：

组件	用途	集成方式
OpenTelemetry SDK	自动/手动埋点，生成 Trace、Metrics、Logs	Python 用 opentelemetry-instrumentation-fastapi + 自定义 Span（检索、LLM 调用、重排序）
Jaeger (or Tempo)	Trace 收集与查询	OTLP 导出器推送至 Jaeger，后端存储可选 Elasticsearch
Prometheus	指标抓取，包括 requests_total、rag_retrieval_duration_seconds、hallucination_score 等	通过 /metrics 端点暴露，用 prometheus_fastapi_instrumentator
Grafana	统一可视化	从 Prometheus 和 Jaeger 数据源创建仪表板，并设置告警规则（如 hallucination_rate > 0.05）
Loki（可选）	日志聚合	搭配 Promtail 收集容器日志，在 Grafana 中串联 Trace 和 Log


4.3 自定义埋点关键 Span
开发时在 LLM Harness 和 RAG Pipeline 中显式创建 Span：

RAG.retrieve（含混合检索、重排序、压缩各子 Span）

LLM.generate（记录 Prompt 模板版本、Token 用量）

Validator.check（记录幻觉检测结果）

将 trace_id 注入日志，便于从一条用户请求追踪到所有子系统。

这样当幻觉率上升时，可以下钻到具体哪个步骤出错（检索召回低？压缩丢失关键句？），实现数据驱动的迭代。


5. Kubernetes 交付范围
建议：交付 Helm Chart + 打包好的 Docker 镜像 + 部署文档。
原生 manifests 配置繁琐，Helm Chart 可让一键部署并管理多环境配置。

交付内容清单
text
delivery/
├── helm/
│   └── financial-rag/
│       ├── Chart.yaml
│       ├── values.yaml           # 默认配置，含资源、副本数、镜像版本
│       ├── values-prod.yaml      # 生产环境覆盖
│       ├── templates/
│       │   ├── frontend-deployment.yaml
│       │   ├── frontend-service.yaml
│       │   ├── backend-deployment.yaml
│       │   ├── backend-service.yaml
│       │   ├── celery-worker-deployment.yaml
│       │   ├── redis-deployment.yaml
│       │   ├── postgres-statefulset.yaml
│       │   ├── elasticsearch-statefulset.yaml
│       │   ├── reranker-deployment.yaml
│       │   ├── embedding-svc-deployment.yaml
│       │   ├── ingress.yaml
│       │   ├── configmap.yaml
│       │   ├── secrets.yaml
│       │   └── hpa.yaml
│       └── README.md
├── docker-images/
│   ├── backend.tar.gz
│   ├── frontend.tar.gz
│   └── reranker.tar.gz
└── docs/
    ├── deployment-guide.md
    ├── configuration.md
    └── monitoring-setup.md
理由
Helm Chart：方便运维团队通过 helm install 部署整个栈，并可通过 values 文件切换环境（开发/生产），模板化所有敏感配置（Secret 外部注入）。

不单独交付原生 manifests：除非对方明确要求仅接收静态 YAML（如 ArgoCD 纯 GitOps 场景），我们可以额外从 Chart 渲染出静态 manifests 提供，但维护源以 Helm 为准。

Helm Chart 要点：

所有服务使用 Deployment（无状态），ES/PostgreSQL 使用 StatefulSet。

敏感信息通过 Kubernetes Secret 挂载，不在 values 中明文存储。

内置 HPA 针对后端 API 和 Reranker 服务（基于 CPU/内存或自定义指标）。

Ingress 配置支持 WebSocket 和 SSE 长连接超时。