# 多智能体电商客服系统 (ECS Assistant)

基于 **LangGraph 多智能体架构** 的智能电商客服系统，采用前后端分离策略。

## 技术栈

### 后端
- **LangGraph** — 多智能体编排（Supervisor + 6 个子智能体）
- **FastAPI** — RESTful API + SSE 流式响应
- **LangChain** — 工具调用框架（LangChain Core + LangChain OpenAI）
- **SQLAlchemy** — ORM 框架

### 数据库
- **MySQL 8.0** (Docker) — 业务数据（订单、用户、物流等）
- **Milvus 2.4** (Docker) — 向量数据库（FAQ 知识库检索）
- **Neo4j** (本地) — 商品知识图谱
- **Redis 7** (Docker) — 会话管理、速率限制

### 前端
- **Vue 3** + **TypeScript** — 组合式 API
- **Pinia** — 状态管理
- **Vue Router** — 路由管理
- **Vite** — 构建工具
- **Axios** — HTTP 客户端（含自动 Token 刷新拦截器）

### LLM 与 Embedding
- **LLM**: 通义千问（DashScope）OpenAI 兼容接口，支持 `qwen-max` / `qwen-plus`
- **Embedding**: 支持 `text-embedding-v3` 等 OpenAI 兼容模型
- 可通过 `.env` 配置任意 OpenAI 兼容的 LLM 和 Embedding 服务

## 多智能体架构

```
用户消息
    │
    ▼
Supervisor Agent (路由调度，轻量模型)
    │
    ├── Order Agent      — 订单管理（查询、详情、地址修改、取消）
    ├── Logistics Agent  — 物流服务（查询、快递公司、投诉）
    ├── Postsale Agent   — 售后服务（退款、退货、换货）
    ├── Product Agent    — 商品问答（Neo4j 知识图谱 | 关键词 + jieba 分词）
    ├── FAQ Agent        — 常见问题（RAG 混合检索: Milvus 向量 + BM25 关键词 + RRF 融合 | FlagReranker 重排序）
    └── General Agent    — 通用对话（问候、闲聊、兜底）
```

### 工作流程

1. **Supervisor Agent** 接收用户消息，通过 JSON Mode 结构化输出 `RouteDecision(agent, reason)` 判断意图
2. 路由到对应的专业智能体，绑定其专属工具集
3. 子智能体通过 LLM 决定调用哪个工具，执行操作（MySQL / Neo4j / Milvus 查询）
4. 工具结果注入 LLM 生成最终回复
5. **支持 SSE 流式输出**（完整回复后一次性推送）

### 智能体路由

Supervisor 使用 **JSON Mode**（`with_structured_output(..., method="json_mode")`）进行意图分类，返回 6 种路由目标之一：

| 路由目标 | 职责 | 工具数 |
|---------|------|--------|
| `order` | 订单管理 | 5 |
| `logistics` | 物流服务 | 4 |
| `postsale` | 售后服务 | 3 |
| `product` | 商品知识图谱 | 2 |
| `faq` | 常见问题 | 2 |
| `general` | 通用对话 | 0 |

## 快速开始

### 前置条件
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose
- Neo4j（本地运行，默认 `bolt://localhost:7687`）

### 1. 启动基础服务

```bash
# 启动 MySQL、Milvus（含 etcd + minio）、Redis
docker-compose up -d mysql milvus redis

# 确保 Neo4j 已在本地运行（bolt://localhost:7687）
```

### 2. 初始化数据库

```bash
# 创建 MySQL 数据库表结构并初始化数据
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS ecs CHARACTER SET utf8mb4;"
mysql -u root -p ecs < db/init.sql

# 导入 Neo4j 商品知识图谱数据（如已有脚本）
# python neo4j_init.py

# 构建 FAQ 知识库索引（解析 knowledge_base/ 中的 .docx 文档并写入 Milvus）
python -m app.rag.index_builder

# 同步商品数据到 Neo4j（保持商品列表与 AI 问答数据一致）
python -m app.tools.sync_products
```

### 3. 安装依赖

```bash
# 后端
cd backend
pip install -r requirements.txt

# 前端
cd frontend
npm install
```

### 4. 配置环境变量

复制 `.env.example` 为 `.env`，配置以下关键项：

```bash
# LLM 配置（使用通义千问 DashScope）
API_KEY=your-dashscope-api-key
BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-max
SUPERVISOR_MODEL=qwen-plus

# Embedding 配置
EMBEDDING_MODEL=text-embedding-v3
EMBEDDING_API_KEY=your-embedding-api-key

# 数据库连接（默认值适用于本地 Docker 部署）
MYSQL_HOST=127.0.0.1
MYSQL_PASSWORD=123456
NEO4J_PASSWORD=root1234
REDIS_URL=redis://127.0.0.1:6379/0

# JWT 密钥（生产环境务必修改）
JWT_SECRET=your-secret-key

# CORS 允许的域名
CORS_ORIGINS=http://localhost:5173,http://localhost:5174
```

### 5. 启动服务

```bash
# 终端 1 - 后端
cd backend
uvicorn app.main:app --reload --port 8000

# 终端 2 - 前端
cd frontend
npm run dev
```

访问 http://localhost:5173 即可使用。

## 项目结构

```
ecs_assistant/
├── backend/
│   ├── app/
│   │   ├── agents/              # LangGraph 多智能体
│   │   │   ├── graph.py         # 工作流编排（StateGraph + MemorySaver）
│   │   │   ├── supervisor.py    # 路由调度（JSON Mode）
│   │   │   ├── state.py         # 共享状态（AgentState TypedDict）
│   │   │   ├── base_agent.py    # 工具型智能体基类（LLM→工具→回复）
│   │   │   ├── order_agent.py   # 订单管理智能体
│   │   │   ├── logistics_agent.py # 物流服务智能体
│   │   │   ├── postsale_agent.py  # 售后服务智能体
│   │   │   ├── product_agent.py   # 商品知识图谱智能体
│   │   │   ├── faq_agent.py       # FAQ 智能体
│   │   │   └── general_agent.py   # 通用对话智能体
│   │   ├── auth/                # 认证模块（JWT access + refresh token）
│   │   │   ├── router.py        # 注册/登录/刷新/用户信息
│   │   │   ├── models.py        # AuthUser 模型
│   │   │   ├── schemas.py       # Pydantic 模型
│   │   │   ├── dependencies.py  # JWT 编解码 + FastAPI 依赖
│   │   │   └── password.py      # bcrypt 密码哈希
│   │   ├── chat/                # 对话服务
│   │   │   ├── router.py        # 同步 + SSE 流式 + 历史管理
│   │   │   ├── service.py       # 多智能体编排
│   │   │   └── schemas.py       # 请求/响应模型
│   │   ├── database/            # 数据库连接
│   │   │   ├── engine.py        # SQLAlchemy 引擎与会话工厂
│   │   │   ├── redis_client.py  # Redis 连接池（会话 + 速率限制）
│   │   │   └── milvus_client.py # Milvus 向量数据库客户端
│   │   ├── tools/               # 业务工具（LangChain @tool）
│   │   │   ├── order_tools.py   # 5 个订单工具
│   │   │   ├── logistics_tools.py  # 4 个物流工具
│   │   │   ├── postsale_tools.py   # 3 个售后工具
│   │   │   ├── product_tools.py    # 2 个商品图谱工具
│   │   │   ├── faq_tools.py        # 2 个 FAQ 检索工具（调用 RAG 管线）
│   │   │   └── sync_products.py    # MySQL → Neo4j 数据同步
│   │   ├── middleware/          # 中间件
│   │   │   └── rate_limit.py    # Redis 速率限制（纯 ASGI）
│   │   ├── region/              # 地区路由（省/市/区级联）
│   │   ├── rag/                 # RAG 知识库管线
│   │   │   ├── document_loader.py # .docx 文档解析
│   │   │   ├── text_splitter.py   # 主题感知切分
│   │   │   ├── index_builder.py   # 索引构建（Embedding → Milvus）
│   │   │   ├── retriever.py       # 混合检索（向量 + BM25 + RRF + FlagReranker）
│   │   │   ├── chain.py           # 问答链（查询重写、多查询、生成）
│   │   │   └── __init__.py        # 公共 API 导出
│   │   ├── paths.py             # 路径配置（参考项目兼容）
│   │   ├── orders.py            # 订单 REST API（GET列表 + POST创建 + 地址管理）
│   │   ├── products.py          # 商品列表 API + Neo4j 同步接口
│   │   ├── config.py            # 环境配置（LLM/DB/JWT/CORS）
│   │   └── main.py              # FastAPI 应用工厂
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/                 # API 调用层（含自动 Token 刷新）
│   │   │   ├── client.ts        # Axios 实例 + 拦截器
│   │   │   ├── auth.ts          # 认证 API
│   │   │   ├── chat.ts          # 对话 API（同步 + SSE 流式）
│   │   │   ├── products.ts      # 商品 API
│   │   │   └── orders.ts        # 订单 API（列表 + 创建 + 地址）
│   │   ├── components/          # 组件
│   │   │   ├── ChatWidget.vue   # 聊天窗口
│   │   │   ├── ChatInput.vue    # 输入框
│   │   │   ├── ChatMessage.vue  # 消息气泡
│   │   │   ├── ChatSidebar.vue  # 侧边栏
│   │   │   ├── NavBar.vue       # 导航栏
│   │   │   ├── OrderCard.vue    # 订单卡片
│   │   │   └── RegionCascade.vue # 地区级联选择器
│   │   ├── router/              # 路由
│   │   ├── stores/              # Pinia 状态管理
│   │   │   ├── auth.ts          # 认证状态
│   │   │   └── chat.ts          # 对话状态（SSE 流式处理）
│   │   ├── views/               # 页面
│   │   │   ├── ChatView.vue     # 客服对话页
│   │   │   ├── HomeView.vue     # 首页
│   │   │   ├── LoginView.vue    # 登录页
│   │   │   ├── RegisterView.vue # 注册页
│   │   │   └── OrdersView.vue   # 订单页
│   │   ├── styles/              # 样式
│   │   └── main.ts              # 入口
│   ├── vite.config.ts           # Vite 配置（含 API 代理）
│   └── package.json
├── db/                          # 数据库定义
│   ├── init.sql                 # MySQL 完整建表 + 初始数据
│   └── db_table_class.py        # SQLAlchemy ORM 模型
├── docs/                        # 文档
├── knowledge_base/              # FAQ 知识库（.docx 文档）
├── docker-compose.yml           # Docker 编排（MySQL/Milvus/Redis）
├── .env                         # 环境变量
├── README.md
└── DEVELOPMENT.md
```

## API 文档

### 认证 `/api/v1/auth`

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/v1/auth/register` | POST | 用户注册 | 否 |
| `/api/v1/auth/login` | POST | 用户登录（返回 access + refresh token） | 否 |
| `/api/v1/auth/refresh` | POST | 用 refresh token 换取新的 access token | 否 |
| `/api/v1/auth/me` | GET | 获取当前用户信息 | 是 |

### 对话 `/api/v1/chat`

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/v1/chat` | POST | 同步对话 | 是 |
| `/api/v1/chat/stream` | POST | SSE 流式对话 | 是 |
| `/api/v1/chat/history` | GET | 获取对话历史 | 是 |
| `/api/v1/chat/history` | DELETE | 清空对话历史 | 是 |

### 订单 `/api/v1/orders`

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/v1/orders` | GET | 获取当前用户的订单列表 | 是 |
| `/api/v1/orders` | POST | 创建订单（直接购买，选地址+数量） | 是 |
| `/api/v1/orders/addresses` | GET | 获取当前用户的收货地址列表 | 是 |

### 其他

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/health` | GET | 健康检查 |
| `/api/v1/products` | GET | 商品列表（支持 `category` 和 `search` 参数） |
| `/api/v1/products/sync` | POST | 同步商品数据到 Neo4j（支持 `clean` 参数重建） |
| `/api/v1/regions/provinces` | GET | 省份列表 |
| `/api/v1/regions/cities` | GET | 城市列表（需 `province` 参数） |
| `/api/v1/regions/districts` | GET | 区县列表（需 `province` 和 `city` 参数） |

### SSE 流式格式

```json
data: {"type": "start"}
data: {"type": "end", "reply": "您好，有什么可以帮您？"}
```

> **注意**: 各子智能体内部使用 `streaming=False`，无法实现逐 token 推送。流式端点使用 `ainvoke` 获取完整回复后一次性通过 `end` 事件产出。同步端点 `POST /api/v1/chat` 返回完整 JSON 回复。

## 扩展指南

### 新增业务工具
1. 在 `app/tools/` 下创建工具文件，使用 `@tool` 装饰器
2. 在 `app/agents/` 下创建对应的子智能体，调用 `run_tool_agent()` 基类方法
3. 在 `supervisor.py` 的 `RouteDecision.agent` 和 `SYSTEM_PROMPT` 中添加新路由
4. 在 `app/agents/graph.py` 的 `_AGENT_MAP` 中注册新节点

### 新增 FAQ 知识
1. 将 `.docx` 文档放入 `knowledge_base/` 目录
2. 运行索引构建脚本重建 Milvus 向量库：
   ```bash
   python -m app.rag.index_builder
   ```
3. 系统启动时会自动检查 Milvus 集合是否存在数据，如为空则自动触发索引构建

### 接入其他 LLM
项目使用 OpenAI 兼容接口，只需修改 `.env` 中的 `BASE_URL`、`API_KEY`、`LLM_MODEL` 即可切换为其他 LLM 提供商。

## 授权

本项目为内部项目，仅供学习参考。