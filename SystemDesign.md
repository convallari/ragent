# 金融研报 RAG Agent 系统设计说明书

**文档版本**：1.0  
**目标读者**：系统架构师、后端开发、前端开发、算法工程师  
**最后更新**：2026-05-28

---

## 1. 系统概述

### 1.1 项目背景

本系统旨在构建一个面向金融研报场景的 RAG（Retrieval-Augmented Generation）Agent，支持分析师通过自然语言对话获取研报摘要、指标解读、行业对比等信息。系统需具备高可用、可扩展、可评估的特性，并对大型语言模型（LLM）的幻觉进行严格约束。

### 1.2 核心目标

| 目标 | 说明 |
|------|------|
| 可靠问答 | 基于权威研报知识库，通过 Hybrid Retrieval + Context Compression 提升召回精度 |
| 幻觉控制 | 结构化 Prompt、多阶段推理、输出校验、引用溯源 |
| 高性能 | 支持高并发，混合检索毫秒级响应，LLM 推理异步解耦 |
| 可评估 | 构建离线评估与在线监控闭环，支持 Prompt 迭代与模型回归 |
| 可扩展 | 分层架构 + 接口抽象，前端 React 组件化，后端模块化 |

### 1.3 技术栈

- **前端**：React 18 + TypeScript + Vite + Ant Design / Tailwind CSS
- **后端**：Python 3.11+ / FastAPI + Celery + Redis + PostgreSQL + Elasticsearch
- **LLM 编排**：LangChain + 自研 LLM Harness（模板化 Prompt、多阶段推理、工具路由、结构化输出）
- **向量 & 检索**：Elasticsearch 向量插件 / Milvus + BM25 + 元数据过滤 + 重排序模型
- **监控**：Prometheus + Grafana + 自定义评估服务
- **部署**：Docker + Kubernetes + Nginx

---

## 2. 系统架构总览

系统采用分层架构，从前到后分为：**表现层（React）→ API 网关层 → 应用服务层 → 领域服务层 → 基础设施层**。核心逻辑封装在 LLM Harness 与 RAG Pipeline 两个领域模块中。

```mermaid
graph TD
    subgraph 前端
        A[React SPA] --- B[WebSocket / SSE]
    end
    subgraph 网关层
        C[Nginx / API Gateway] --> D[FastAPI 应用]
    end
    subgraph 应用服务
        D --> E[会话管理服务]
        D --> F[问答编排服务]
        D --> G[评估与反馈服务]
    end
    subgraph 领域服务
        F --> H[LLM Harness]
        F --> I[RAG Pipeline]
        G --> J[评估引擎]
    end
    subgraph 基础设施
        H --> K[(Vector DB & ES)]
        I --> K
        H --> L[LLM Providers]
        I --> M[重排序服务]
        E --> N[(Redis)]
        E --> O[(PostgreSQL)]
    end
```

**关键设计原则**：

- 层间依赖自上而下，领域层不依赖应用层
- 所有外部依赖通过接口抽象，支持替换实现
- 异步任务（索引构建、批量评估）使用 Celery 队列
- 实时对话通过 SSE (Server-Sent Events) 流式返回

---

## 3. 前端设计（React）

### 3.1 组件分层

```
src/
├── api/            # Axios 封装 + 请求拦截
├── components/     # 通用 UI 组件
│   ├── Chat/       # 对话气泡、Markdown 渲染、引用卡片
│   ├── Search/     # 搜索框、过滤面板
│   └── Common/     # 按钮、表单、骨架屏
├── features/       # 业务功能模块
│   ├── AgentChat/  # 问答主界面（含流式响应）
│   ├── ReportView/ # 研报原文查看
│   ├── Evaluation/ # 人工评估与反馈面板
│   └── Admin/      # 知识库管理、Prompt 配置
├── hooks/          # 自定义 Hooks（useChat、useSSE）
├── stores/         # Zustand 状态管理（会话、用户偏好）
├── types/          # TypeScript 类型定义
└── utils/          # 工具函数
```

### 3.2 核心交互流程

1. 用户输入问题 → 发送 POST `/api/v1/chat`  
2. 前端通过 **EventSource** 接收 SSE 流，逐 token 渲染  
3. 答案末尾附带引用编号，点击可展开研报片段  
4. 会话历史存储于 Zustand + 后端持久化  
5. 用户可对答案进行“有用/无用”评价，触发评估记录  

### 3.3 可扩展性

- 组件通过 Props 和 Context 解耦
- 自定义 Hook `useChatStream` 封装 SSE 逻辑，可复用
- 样式使用 CSS Modules / Tailwind，主题可配置
- 支持国际化（i18n）

---

## 4. 后端架构（Python）

### 4.1 分层与模块化

```
backend/
├── api/                # 路由层（FastAPI 路由）
│   ├── v1/
│   │   ├── chat.py
│   │   ├── evaluation.py
│   │   └── admin.py
│   └── deps.py        # 依赖注入（获取服务实例）
├── application/        # 应用服务层（用例编排）
│   ├── session_service.py
│   ├── qa_orchestrator.py
│   └── evaluation_service.py
├── domain/             # 领域层（纯逻辑，无框架依赖）
│   ├── llm_harness/    # LLM 编排核心
│   ├── rag/            # RAG 管道
│   ├── models/         # 领域实体（Pydantic）
│   └── interfaces/     # 抽象接口（存储、检索、LLM 调用）
├── infrastructure/     # 基础设施实现
│   ├── llm/            # OpenAI / 本地模型适配器
│   ├── retrieval/      # ES / Milvus 检索实现
│   ├── storage/        # PostgreSQL / S3 实现
│   └── cache/          # Redis 实现
├── celery_worker/      # 异步任务（索引构建等）
├── config/             # 配置（Pydantic Settings）
└── tests/              # 单元 & 集成测试
```

### 4.2 接口抽象（关键）

**检索接口**：
```python
class BaseRetriever(ABC):
    @abstractmethod
    async def retrieve(self, query: str, filters: dict, top_k: int) -> List[Document]:
        ...
```

**LLM 调用接口**：
```python
class BaseLLM(ABC):
    @abstractmethod
    async def agenerate(self, prompt: PromptTemplate, **kwargs) -> LLMResult:
        ...
```

**存储接口**：
```python
class BaseRepository(ABC):
    @abstractmethod
    async def save_session(self, session: Session) -> None: ...
    @abstractmethod
    async def get_session(self, session_id: str) -> Session: ...
```

所有领域服务依赖接口编程，具体实现在 `infrastructure` 层注入。

---

## 5. LLM Harness 设计

### 5.1 目标

将 LLM 调用与业务逻辑解耦，提供可组合、可监控、可约束的执行框架。

### 5.2 核心模块

```mermaid
classDiagram
    class PromptRegistry {
        +get_template(name): PromptTemplate
    }
    class PromptTemplate {
        +system: str
        +user: str
        +few_shot_examples: List
        +format(**vars): str
    }
    class ReasoningPipeline {
        +steps: List[PipelineStep]
        +run(input): PipelineResult
    }
    class PipelineStep {
        +name: str
        +prompt_key: str
        +tools: List[Tool]
        +output_parser: BaseOutputParser
        +validator: BaseValidator
    }
    class Tool {
        +name: str
        +description: str
        +schema: dict
        +execute(params): dict
    }
    class OutputParser {
        +parse(raw): StructuredOutput
    }
    class Validator {
        +validate(output): bool
        +errors: List[str]
    }
    
    PromptRegistry --> PromptTemplate
    ReasoningPipeline --> PipelineStep
    PipelineStep --> PromptTemplate
    PipelineStep --> Tool
    PipelineStep --> OutputParser
    PipelineStep --> Validator
```

### 5.3 模板化与结构化 Prompt

- 使用 `PromptRegistry` 集中管理所有 Prompt，支持版本号和 A/B 测试
- 模板包含系统角色、指令、上下文占位符、输出格式指示
- 金融特定约束：必须标注数据来源、禁止对未来价格进行预测、引用须带页码或段落ID

**示例模板**：
```
System: 你是一位金融分析师，只能根据提供的研报片段回答问题。
若信息不足，请明确说“依据现有研报无法回答”。
回答必须附上引用编号，格式：[来源: {doc_id}]

Context:
{% for doc in documents %}
[{loop.index}] {doc.content}
{% endfor %}

Question: {question}
Answer:
```

### 5.4 多阶段推理流程编排

`ReasoningPipeline` 支持定义有向无环图（DAG）步骤：

1. **意图识别**：分类（数据查询、指标解释、对比分析、总结摘要）→ 路由到不同处理链
2. **检索规划**：将复杂问题拆分为子问题，生成多路检索查询
3. **并行检索 & 归并**：调用工具获取外部数据（研报检索、实时行情 API）
4. **上下文压缩**：对检索结果进行精炼（由 RAG 管道完成）
5. **生成与校验**：生成答案 → 解析结构化输出 → 校验数据一致性
6. **引用验证**：检查引用片段的真实存在性（反幻觉）

编排可通过 YAML/JSON 配置：
```yaml
pipeline:
  - step: intent_classify
    prompt: intent_prompt
    output_parser: IntentParser
  - route:
      data_query: data_retrieval_step
      explanation: explain_step
      compare: compare_step
  - step: answer_generation
    depends_on: [data_retrieval_step, explain_step, compare_step]
    prompt: final_answer_prompt
    validator: CitationValidator
```

### 5.5 工具调用与任务路由

- 工具通过 `Tool` 类定义，遵循 OpenAI Function Calling 格式
- 包括：`search_reports`、`get_financial_indicators`、`get_stock_price`、`calculator`
- 路由逻辑：根据意图和工具可用性，LLM Harness 决定是否调用工具并等待结果，支持最多 3 轮工具调用循环

### 5.6 输出校验与结构化约束

- **格式约束**：使用 Pydantic 定义输出 Schema，通过 `OutputParser` 强制解析为 JSON，失败则重试或降级
- **事实性校验**：`CitationValidator` 检查每个引用 ID 是否存在于提供的片段中，若不存在则标记幻觉
- **业务规则校验**：检查财务数据单位、符号、时间一致性；禁止给出投资建议
- **校验失败处理**：可配置自动修正提示重新生成，或返回“信息不可用”

---

## 6. RAG 管道设计（高级检索）

### 6.1 混合检索（Hybrid Retrieval）

融合**稠密向量检索**与**稀疏 BM25 检索**：

```
最终分数 = alpha * score_dense + (1-alpha) * score_sparse
```

- **稠密向量**：使用 text-embedding-3-large 模型，存储于 Milvus / Elasticsearch 向量字段
- **稀疏向量**：ES 原生 BM25，索引研报标题、正文、关键段落
- **融合**：通过 Reciprocal Rank Fusion (RRF) 或线性加权，alpha 可动态调整

### 6.2 元数据查询（Metadata Query）

研报索引包含丰富元数据：

| 字段 | 类型 | 用途 |
|------|------|------|
| report_id | keyword | 唯一标识 |
| title | text | 标题匹配 |
| company | keyword | 公司过滤 |
| industry | keyword | 行业过滤 |
| report_date | date | 时间范围过滤 |
| analyst | keyword | 分析师 |
| page_number | integer | 段落定位 |
| doc_type | keyword | 年报、季报、点评等 |

在检索前，LLM Harness 的意图识别步骤可生成元数据过滤条件（如只查 2025 年后的半导体行业报告），直接传递给检索器。

### 6.3 重排序（Re-ranking）

初检结果（如 Top 50）送入交叉编码器（cross-encoder）模型精排，取 Top 10 送入生成阶段。

- 模型：`BAAI/bge-reranker-v2-m3` 或 Cohere Rerank API
- 实现：`infrastructure/retrieval/reranker.py` 实现 `BaseReranker` 接口
- 支持批量并发调用，提高吞吐

### 6.4 上下文压缩（Context Compression）

避免上下文过长，对精排后的片段进行抽取式压缩：

- 使用轻量模型或规则提取与问题最相关的句子
- 保留句子级引用 ID，压缩后仍可溯源
- 实现：`domain/rag/context_compressor.py`，接受 `List[Document]` 返回精简后的 `List[Document]`

**压缩策略**：
1. 句子级分割
2. 问题-句子相似度计算（向量或交叉编码）
3. 选择 Top-N 句子，按原文顺序重组
4. 保持段落边界完整性

---

## 7. 幻觉控制与评估体系

### 7.1 幻觉定义与分类

| 类型 | 说明 | 控制手段 |
|------|------|---------|
| 事实性幻觉 | 引用了不存在的研报内容 | 引用校验、NLI 模型 |
| 忠实性幻觉 | 扭曲了原文意思 | 上下文压缩、生成时约束 |
| 内在一致性 | 数字前后矛盾 | 数值校验规则 |
| 过度推断 | 给出研报未支持的预测 | Prompt 约束 + 输出检测 |

### 7.2 实时控制管道

```
问题 → 检索（带元数据） → 压缩 → 生成 → 引用验证 → 事实性校验 → 输出
                                  ↑ 失败则重试/降级
```

- **引用验证**：提取答案中的 [来源:xxx] 标签，检查是否在压缩后片段集合中
- **事实性校验**：使用 NLI 模型（如 RoBERTa-large-mnli）判断每个陈述是否被上下文蕴含。矛盾比例超过阈值则拒绝回答
- **降级策略**：返回“依据现有资料无法确认” + 检索到的原始链接

### 7.3 离线评估

**数据集构建**：
- 从研报中抽取段落，人工生成 (问题, 标准答案, 参考片段) 三元组
- 覆盖各行业、各问题类型

**评估指标**：

| 指标 | 方法 | 目标 |
|------|------|------|
| 检索召回率 | Recall@K, MRR | >= 0.9 |
| 答案忠实度 | 基于 NLI 的蕴含率 | >= 0.95 |
| 答案相关性 | LLM-as-judge (GPT-4) 打分 | 4.5/5 |
| 幻觉率 | 人工标注 + 自动校验器 | < 2% |

**自动化评估流程**（Celery 周期任务）：
1. 加载评估集
2. 运行当前 RAG 管道生成答案
3. 计算指标，存储到 PostgreSQL
4. 与上一次版本对比，若关键指标下降则告警

### 7.4 在线反馈与持续迭代

- 用户评价“无用”的答案自动进入待审队列，由人工标注后加入评估集
- Prompt 版本、检索参数作为实验变量，支持 A/B 测试
- 所有请求日志记录 trace_id，可追溯到每个步骤的输入输出，便于问题定位

---

## 8. RESTful API 设计

### 8.1 通用约定

- Base URL: `/api/v1`
- 认证：JWT Bearer Token
- 请求/响应：JSON
- 流式：SSE `text/event-stream`

### 8.2 核心端点

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/chat` | 发起问答，返回 SSE 流 |
| GET | `/chat/{session_id}/history` | 获取会话历史 |
| DELETE | `/chat/{session_id}` | 清除会话 |
| POST | `/evaluation/feedback` | 提交答案评价 |
| GET | `/reports?query=&filters=` | 检索研报片段（调试用） |
| POST | `/admin/prompts` | 新增/更新 Prompt 模板 |
| GET | `/admin/prompts` | 获取 Prompt 列表 |

**问答请求体示例**：
```json
{
  "session_id": "uuid",
  "question": "2025年宁德时代海外营收占比是多少？",
  "preferences": {
    "industry": "新能源",
    "date_range": ["2025-01-01", "2025-12-31"]
  }
}
```

**SSE 事件流**：
```
event: token
data: {"content": "根据"}

event: token
data: {"content": "2025"}

event: citation
data: {"doc_id": "rep-123", "page": 12, "snippet": "..."}

event: done
data: {"session_id": "uuid", "finish_reason": "stop"}
```

---

## 9. 高并发与性能优化

### 9.1 异步非阻塞架构

- FastAPI 使用 `async` 视图，`asyncio` 并发处理 I/O
- 检索阶段：多路检索（向量 + BM25）并行执行 `asyncio.gather`
- 重排序：批处理调用 GPU 服务，连接池复用

### 9.2 缓存策略

| 缓存对象 | 存储 | TTL | 策略 |
|----------|------|-----|------|
| 热门问题-答案对 | Redis | 1 小时 | 问题归一化后 Hash |
| 嵌入向量 | Redis / 内存 | 永久 | 元数据变更时主动失效 |
| LLM 响应（相同上下文） | Redis | 10 分钟 | 基于上下文指纹 |

### 9.3 检索性能优化

- ES 索引分片策略：按行业/时间范围分片
- 向量检索使用 IVF 索引或 HNSW，查询参数 `nprobe` 动态调整
- 重排序服务独立部署，支持水平扩展
- 长上下文压缩在 GPU 服务池中完成，与 LLM 推理解耦

### 9.4 限流与降级

- 基于用户/API Key 的令牌桶限流（Redis + Lua 脚本）
- 当 LLM API 超时或限流时，降级为仅返回检索片段摘要（不生成）
- 队列缓冲：突发流量通过 Celery 异步排队，实时对话设置最大等待时间

---

## 10. 部署与运维

### 10.1 容器化

```
docker-compose.yml
├── frontend (React build + Nginx)
├── backend (FastAPI)
├── celery_worker
├── redis
├── postgres
├── elasticsearch
└── reranker_service (GPU 模型服务)
```

### 10.2 Kubernetes 部署

- 无状态服务（前端、API、Worker）支持 HPA 自动伸缩
- GPU 节点专用于重排序和 LLM 本地推理
- 使用 Ingress 统一对外暴露，WebSocket/SSE 需配置 proper 超时

### 10.3 监控与日志

- 结构化日志（JSON）输出到 stdout，收集到 ELK
- 指标：请求延迟 p50/p95、幻觉率、检索召回率、Token 消耗
- 告警：幻觉率飙升、LLM 可用性下降、检索延迟 > 500ms

---

## 11. 开发路线图建议

| 阶段 | 任务 | 交付物 |
|------|------|--------|
| 1 基础 | FastAPI 骨架 + ES 混合检索 + 简单问答 | 可演示的 RAG |
| 2 编排 | LLM Harness（Prompt 模板、多步推理、工具调用） | 领域推理管道 |
| 3 幻觉控制 | 引用校验、NLI 事实性校验、降级策略 | 受控输出 |
| 4 评估 | 离线评估集 + 自动化测试 + 在线反馈 | 评估闭环 |
| 5 前端 | React 对话界面、流式响应、评价系统 | 完整交互 |
| 6 高可用 | 缓存、限流、水平扩展、监控 | 生产级系统 |

---

本说明书定义了金融研报 RAG Agent 的全局架构、模块边界、接口设计和关键流程，可作为团队开发与迭代的基线文档。各模块内部实现细节（如 Embedding 选择、Prompt 调优）需后续确定。