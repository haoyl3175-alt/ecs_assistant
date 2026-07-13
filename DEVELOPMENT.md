# 开发文档

## 架构设计

### 整体架构

```
前端 (Vue 3 SPA)
    │ HTTP / SSE
    ▼
FastAPI 后端
    ├── 认证层 (JWT access + refresh token, bcrypt 密码哈希)
    ├── 中间件层 (CORS, Redis 速率限制)
    ├── 路由层 (Auth, Chat, Region, Products, Orders)
    ├── LangGraph 多智能体层
    │   ├── Supervisor Agent (JSON Mode 路由调度)
    │   ├── 6 个子智能体
    │   │   ├── Order Agent (5 工具: MySQL)
    │   │   ├── Logistics Agent (4 工具: MySQL)
    │   │   ├── Postsale Agent (3 工具: MySQL)
    │   │   ├── Product Agent (2 工具: Neo4j)
    │   │   ├── FAQ Agent (2 工具: Milvus + BM25 混合检索)
    │   │   └── General Agent (0 工具: 直接 LLM)
    │   └── 工具层 (17 个 LangChain @tool, 含 sync_products)
    ├── RAG 知识库管线
    │   ├── document_loader.py  — .docx 文档解析
    │   ├── text_splitter.py    — 主题感知切分
    │   ├── index_builder.py    — 索引构建（Embedding → Milvus）
    │   ├── retriever.py        — 混合检索（向量 + BM25 + RRF + FlagReranker）
    │   └── chain.py            — 问答链（查询重写、多查询、生成）
    └── 数据层
         ├── MySQL (Docker) — 业务数据（订单、商品、物流）
         ├── Milvus (Docker) — 向量检索（FAQ 知识库）
         ├── Neo4j (本地) — 知识图谱（商品分类关系）
         └── Redis (Docker) — 会话管理 + 速率限制
```

### 多智能体工作流

```
用户输入
    │
    ▼
┌──────────────────────────────────────────────────────────┐
│ Supervisor Agent                                         │
│ 结构化输出 RouteDecision(agent, reason)                  │
│ 模型: qwen-plus (轻量快速)                               │
│ 方法: with_structured_output(method="json_mode")         │
│ 上下文: 最近 3 条消息                                     │
└──────────────────────┬───────────────────────────────────┘
                       │
             ┌─────────┼─────────┐
             ▼         ▼         ▼
        ┌────────┐ ┌────────┐ ┌────────┐
        │ Order  │ │Product │ │  FAQ   │  ... 6 个子智能体
        │ Agent  │ │ Agent  │ │ Agent  │
        └───┬────┘ └───┬────┘ └───┬────┘
            │          │          │
            ▼          ▼          ▼
        ┌────────┐ ┌────────┐ ┌────────┐
        │ MySQL  │ │ Neo4j  │ │ Milvus │  ← 数据源
        └────────┘ └────────┘ └────────┘
            │          │          │
            └──────────┼──────────┘
                       ▼
                  LLM 生成回复（qwen-max）
                       │
                       ▼
                SSE 流式输出
            events: start → token* → end
```

## 智能体详解

### Supervisor Agent
- **文件**: `app/agents/supervisor.py`
- 使用 `ChatOpenAI.with_structured_output(RouteDecision, method="json_mode")` 进行意图分类
- 使用轻量模型 `qwen-plus`（可通过 `SUPERVISOR_MODEL` 环境变量配置）
- 支持 6 种路由目标：`order` / `logistics` / `postsale` / `product` / `faq` / `general`
- 上下文窗口：最近 3 条消息
- `temperature=0.1` 确保路由稳定性

### 工具型智能体（Order / Logistics / Postsale / Product / FAQ）
- **基类**: `app/agents/base_agent.py` — `run_tool_agent()`
- 每个智能体绑定专属工具集
- **执行流程**:
  1. LLM 接收系统提示词 + 最近 10 条消息
  2. LLM 决定调用哪个工具（`bind_tools(tools)`）
  3. 执行工具调用（`asyncio.to_thread` 同步执行）
  4. 工具结果注入 LLM，生成最终回复
- LLM 配置：`qwen-max` / `temperature=0.3` / `streaming=False`

### General Agent
- **文件**: `app/agents/general_agent.py`
- 无工具绑定，直接 LLM 生成回复
- 处理问候、闲聊、感谢等通用对话
- `temperature=0.7`，比工具型智能体更具创造性

### 工作流编排
- **文件**: `app/agents/graph.py`
- 使用 `StateGraph(AgentState)` 构建
- 状态模型：`messages`（带 `add_messages` 归约）、`user_id`、`next_agent`、`context`、`route_reason`
- 检查点：`MemorySaver`（内存中保存对话状态）
- 流程：`supervisor` → 子智能体 → 条件边（`_should_continue` 决定是否继续路由或结束）
- 单例模式：`get_graph()` 缓存全局图实例

## 数据流

### Milvus 混合检索（FAQ Agent）

```
用户提问 → FAQ Agent
    → search_faq(query)
        → hybrid_retrieve(query, top_k=5)
            → 1. embed_text(query) → Milvus 向量检索
            → 2. BM25 关键词检索（jieba 分词）
            → 3. RRF 融合排序（k=60）
            → 4. [可选] FlagReranker 重排序
        → LLM 基于检索结果生成回答
```
- 集合名：`faq_knowledge`
- 索引类型：`IVF_FLAT` / 度量：`IP`（内积）
- 向量维度：`text-embedding-v3` 默认 1024 维（可通过 `EMBEDDING_DIM` 配置）
- 输出字段：`doc_id`, `text`, `category`

### Neo4j 图谱查询（Product Agent）
```
用户提问 → Product Agent
    → search_product_graph(query)
        → 1. 按商品名称模糊匹配
        → 2. 按分类名称模糊匹配
        → 3. jieba 分词后关键词搜索
        → 4. 兜底返回全部商品（按价格降序）
```
- 节点类型：`SKU`（商品）、`Category`（分类）
- 关系：`(SKU)-[:BELONG]->(Category)`
- 数据库：`shopping`（可通过 `NEO4J_DATABASE` 配置）

### MySQL 业务查询（Order / Logistics / Postsale Agent）
```
用户提问 → Order/Logistics/Postsale Agent
    → LLM 提取参数（order_id, filter_mode 等）
    → SQLAlchemy ORM 查询（joinedload 预加载关联）
    → 结果格式化返回
```
- 连接池：`pool_size=10`, `max_overflow=20`
- 订单过滤模式：`all` / `shipped` / `shipped_delivered` / `before_completed_3_days` / `before_delivered` / `before_shipped` / `after_delivered`

### 订单创建 REST API

```
用户点击"立即购买" → 前端下单弹窗（选数量+选地址）
    → POST /api/v1/orders { sku_id, sku_count, receive_id }
        → 1. 验证商品存在且库存充足
        → 2. 验证收货地址属于当前用户
        → 3. 扣减 sku_info.sku_count
        → 4. 生成 order_info（order_id, user_id, receive_id, order_status="待支付"）
        → 5. 生成 order_detail（sku_id, sku_name, sku_count, total_amount, final_amount）
        → 6. 返回 { order_id, order_status, message }
    → 前端显示成功信息 → 跳转订单列表页
```

## 认证系统

### JWT 双 Token 机制
- **Access Token**: 有效期 24 小时（可通过 `JWT_ACCESS_EXPIRE_MINUTES` 配置）
- **Refresh Token**: 有效期 7 天（可通过 `JWT_REFRESH_EXPIRE_DAYS` 配置）
- 算法：`HS256`
- Token 载荷：`sub`（用户名）、`user_id`、`type`（access/refresh）、`exp`

### 前端 Token 刷新
- Axios 响应拦截器自动检测 401，使用 refresh token 续期
- 并发请求排队：同一时间只有一个刷新请求在途，其他等待队列
- SSE 流式端点使用原生 `fetch`，内置 refresh token 重试逻辑
- 刷新失败后自动登出并跳转登录页

## SSE 流式协议

### 事件格式
```json
// 开始
data: {"type": "start"}

// 中间 token（可能多个）
data: {"type": "token", "text": "您的订单"}

// 结束（含完整回复）
data: {"type": "end", "reply": "您的订单已发货，预计明天送达。"}
```

### 流式实现
- 后端：`run_agent_stream()` 使用 `graph.ainvoke()` 获取完整回复后一次性推送（各子智能体内部使用 `streaming=False`，无法实现逐 token 推送）
- 前端：`streamMessageApi()` 使用 `ReadableStream` / `getReader()` 逐行解析 SSE

## 速率限制

- **实现**: `app/middleware/rate_limit.py` — 纯 ASGI 中间件
- **策略**: 基于客户端 IP 的滑动窗口计数器（Redis INCR + EXPIRE）
- **默认限制**: 每分钟 30 次请求（可通过 `REDIS_RATE_LIMIT` 配置）
- **作用范围**: 仅限 `/api/` 路径且有 Bearer Token 的请求

## 环境要求

### 基础服务端口
| 服务       | 端口        | 类型     | 说明              |
|----------|-----------|--------|-----------------|
| MySQL    | 3306      | Docker | 业务数据库           |
| Milvus   | 19530     | Docker | 向量数据库           |
| Redis    | 6379      | Docker | 会话 + 限流         |
| Neo4j    | 7474/7687 | Docker | 知识图谱（HTTP/Bolt） |
| Backend  | 8000      | 本地     | FastAPI 服务      |
| Frontend | 5173      | 本地     | Vite 开发服务器      |

### 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `API_KEY` | — | LLM API Key |
| `BASE_URL` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | LLM 接口地址 |
| `LLM_MODEL` | `qwen-max` | 子智能体模型 |
| `SUPERVISOR_MODEL` | `qwen-plus` | Supervisor 模型 |
| `EMBEDDING_MODEL` | `text-embedding-v3` | Embedding 模型 |
| `EMBEDDING_API_KEY` | — | Embedding API Key |
| `EMBEDDING_DIM` | `1024` | 向量维度 |
| `MYSQL_HOST` | `127.0.0.1` | MySQL 地址 |
| `MYSQL_PASSWORD` | `123456` | MySQL 密码 |
| `MILVUS_HOST` | `127.0.0.1` | Milvus 地址 |
| `NEO4J_URI` | `bolt://127.0.0.1:7687` | Neo4j 地址 |
| `NEO4J_PASSWORD` | `root1234` | Neo4j 密码 |
| `NEO4J_DATABASE` | `shopping` | Neo4j 数据库名 |
| `REDIS_URL` | `redis://127.0.0.1:6379/0` | Redis 地址 |
| `REDIS_RATE_LIMIT` | `30` | 每分钟请求上限 |
| `JWT_SECRET` | `change-me-in-production` | JWT 签名密钥 |
| `JWT_ACCESS_EXPIRE_MINUTES` | `1440` | Access Token 有效期（分钟） |
| `JWT_REFRESH_EXPIRE_DAYS` | `7` | Refresh Token 有效期（天） |
| `CORS_ORIGINS` | — | 允许的跨域域名（逗号分隔） |

## 数据库表结构（MySQL）

### 核心表
| 表名 | 说明 | 关键字段 |
|------|------|----------|
| `auth_user` | 认证用户 | `id`, `username`, `password_hash`, `user_id`, `email`, `is_active` |
| `user_info` | 用户信息 | `user_id` |
| `order_info` | 订单 | `order_id`, `user_id`, `receive_id`, `order_status` |
| `order_detail` | 订单明细 | `order_detail_id`, `order_id`, `sku_id`, `sku_name`, `sku_count` |
| `sku_info` | 商品信息 | `sku_id`, `sku_name`, `sku_price`, `sku_category`, `sku_count` |
| `receive_info` | 收货信息 | `receive_id`, `user_id`, `receiver_name`, `receiver_phone` |
| `logistics` | 物流 | `logistics_id`, `logistics_tracking` |
| `logistics_company` | 快递公司 | `company_name` |
| `postsale` | 售后 | `postsale_id`, `order_detail_id`, `postsale_type`, `postsale_status` |
| `region` | 区域 | `province`, `city`, `district` |
| `product_category` | 商品类别 | `product_category` |
| `order_status` | 订单状态 | `order_status`, `status_code` |
| `postsale_status` | 售后状态 | `postsale_status`, `is_refund`, `is_return`, `is_exchange` |

### 订单状态码
| 状态 | 状态码 | 说明 |
|------|--------|------|
| 待支付 | 0 | 等待支付 |
| 待发货 | 1 | 已支付待发货 |
| 已发货 | 2 | 已发货运输中 |
| 已签收 | 3 | 已签收 |
| 已完成 | 4 | 交易完成 |
| 已取消 | 5 | 已取消 |
| 售后中 | 6 | 售后处理中 |

### 售后状态
| 状态 | 退款 | 退货 | 换货 | 说明 |
|------|------|------|------|------|
| 待审核 | ✗ | ✗ | ✗ | 初始状态 |
| 审核通过 | ✗ | ✗ | ✗ | 审核通过 |
| 已退款 | ✓ | ✗ | ✗ | 退款完成 |
| 退货中 | ✗ | ✓ | ✗ | 退货流程中 |
| 换货中 | ✗ | ✗ | ✓ | 换货流程中 |

### Neo4j 索引
运行以下命令创建商品图谱索引：
```cypher
CREATE VECTOR INDEX sku_vector IF NOT EXISTS FOR (s:SKU) ON s.embedding;
CREATE FULLTEXT INDEX sku_fulltext IF NOT EXISTS FOR (n:SKU) ON EACH [n.name];
CREATE FULLTEXT INDEX category_fulltext IF NOT EXISTS FOR (n:Category) ON EACH [n.name];
```

## 开发指南

### 新增业务工具

1. 在 `app/tools/` 下创建工具文件，使用 `@tool` 装饰器：
   ```python
   from langchain_core.tools import tool

   @tool
   def my_new_tool(param1: str, param2: int) -> str:
       """工具描述。
       Args:
           param1: 参数1说明
           param2: 参数2说明
       """
       # 业务逻辑
       return "结果"
   ```

2. 在 `app/agents/` 下创建对应的子智能体，调用 `run_tool_agent()`：
   ```python
   from app.agents.base_agent import run_tool_agent
   from app.tools.my_tools import my_new_tool

   SYSTEM_PROMPT = """你是..."""
   _TOOLS = [my_new_tool]

   async def process(state: dict) -> dict:
       return await run_tool_agent(state, SYSTEM_PROMPT, _TOOLS, state.get("user_id", ""))
   ```

3. 在 `supervisor.py` 的 `RouteDecision.agent` 中添加新路由名，在 `SYSTEM_PROMPT` 中添加描述

4. 在 `app/agents/graph.py` 的 `_AGENT_MAP` 中注册新节点

### 扩展 FAQ 知识库

1. 将 `.docx` 文档放入 `knowledge_base/` 目录（文档需使用 Heading 1 定义章节标题）
2. 运行索引构建脚本：
   ```bash
   # 增量构建（集合已存在时追加）
   python -m app.rag.index_builder
   
   # 重建索引（先清空再写入）
   python -m app.rag.index_builder --rebuild
   ```
3. 索引流程说明：
   - `document_loader.py` 解析 `.docx` 中的标题和章节
   - `text_splitter.py` 按主题感知切分（章节 ≤500 字符整块保留，否则按段落切分 + 50 字重叠）
   - `index_builder.py` 调用 Embedding 模型向量化后写入 Milvus
4. 支持的文件格式：`.docx`（通过 `python-docx` 解析）

### 同步商品数据到 Neo4j

商品数据在 MySQL `sku_info` 表维护，需同步到 Neo4j 以供 Product Agent 问答查询。

```bash
# 增量同步（幂等，可多次运行）
python -m app.tools.sync_products

# 重建同步（清空 Neo4j 后重新写入）
python -m app.tools.sync_products --clean
```

同步会自动清理孤儿节点（MySQL 已删除但 Neo4j 残留的 SKU 和 Category）。

### 代码规范

- **类型注解**: 所有函数必须包含类型注解（`from __future__ import annotations`）
- **文档字符串**: 工具函数必须有完整的 Args 文档
- **异步**: 所有 I/O 操作用 `async/await`，同步工具调用用 `asyncio.to_thread`
- **数据库**: 使用 `get_session()` 上下文管理器，非变更操作使用 `read_only=True`
- **配置**: 所有配置项集中在 `app/config.py`，通过环境变量注入

### 调试技巧

- 查看多智能体路由决策：打印 `state["route_reason"]`
- 查看工具调用：开启 `logging.getLogger(__name__)` 的 DEBUG 级别
- 流式调试：SSE 端点支持 `curl` 测试
  ```bash
  curl -N -X POST http://localhost:8000/api/v1/chat/stream \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer <token>" \
    -d '{"message": "查一下我的订单"}'
  ```