"""环境与路径配置（多智能体版）。"""

from __future__ import annotations

import os  # 导入操作系统模块，用于文件路径和环境变量操作
from pathlib import Path

from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parent.parent.parent  # 从当前文件向上三级得到项目根目录
load_dotenv(_ROOT / ".env", override=True)  # 加载项目根目录下的.env文件，设置override=True以覆盖已存在的环境变量

# ── LLM（OpenAI 兼容，通义 DashScope）──
LLM_API_KEY = os.getenv("API_KEY")  # 从环境变量获取LLM API密钥
LLM_BASE_URL = os.getenv("BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")  # 从环境变量获取LLM基础URL，默认为通义DashScope兼容模式端点
LLM_MODEL = os.getenv("LLM_MODEL", "qwen-max")  # 从环境变量获取LLM模型名称，默认为qwen-max
SUPERVISOR_MODEL = os.getenv("SUPERVISOR_MODEL", "qwen-plus")  # 从环境变量获取监督者模型名称，默认为qwen-plus

if LLM_API_KEY and not os.environ.get("OPENAI_API_KEY"):  # 如果设置了API_KEY但未设置OPENAI_API_KEY
    os.environ["OPENAI_API_KEY"] = LLM_API_KEY  # 将API_KEY设置为OPENAI_API_KEY环境变量，以便OpenAI兼容客户端使用

# ── Embedding（独立配置，与 LLM 分开加载）──
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-v3")  # 从环境变量获取嵌入模型名称，默认为text-embedding-v3
EMBEDDING_BASE_URL = os.getenv("EMBEDDING_BASE_URL")  # 从环境变量获取嵌入模型基础URL
EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY")  # 从环境变量获取嵌入模型API密钥
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "1024"))  # 从环境变量获取嵌入向量维度，默认为1024

# ── MySQL ──
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")  # 从环境变量获取MySQL主机地址，默认为localhost
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))  # 从环境变量获取MySQL端口号，默认为3306
MYSQL_USER = os.getenv("MYSQL_USER", "root")  # 从环境变量获取MySQL用户名，默认为root
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "123456")  # 从环境变量获取MySQL密码，默认为123456
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "ecs")  # 从环境变量获取MySQL数据库名，默认为ecs
MYSQL_URL = os.getenv("MYSQL_URL")  # 从环境变量获取MySQL连接URL

# ── Milvus ──
MILVUS_HOST = os.getenv("MILVUS_HOST", "127.0.0.1")  # 从环境变量获取Milvus主机地址，默认为localhost
MILVUS_PORT = int(os.getenv("MILVUS_PORT", "19530"))  # 从环境变量获取Milvus端口号，默认为19530

# ── Neo4j ──
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687")  # 从环境变量获取Neo4j URI，默认为bolt://localhost:7687
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")  # 从环境变量获取Neo4j用户名，默认为neo4j
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "root1234")  # 从环境变量获取Neo4j密码，默认为root1234
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "shopping")  # 从环境变量获取Neo4j数据库名，默认为shopping

# ── Redis ──
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")  # 从环境变量获取Redis连接URL，默认为本地Redis
REDIS_SESSION_TTL = int(os.getenv("REDIS_SESSION_TTL", "3600"))  # 从环境变量获取Redis会话过期时间（秒），默认为3600秒（1小时）
REDIS_HISTORY_MAX = int(os.getenv("REDIS_HISTORY_MAX", "50"))  # 从环境变量获取Redis历史记录最大数量，默认为50
REDIS_RATE_LIMIT = int(os.getenv("REDIS_RATE_LIMIT", "30"))  # 从环境变量获取Redis速率限制（每分钟请求数），默认为30

# ── JWT ──
JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-production")  # 从环境变量获取JWT密钥，默认值需在生产环境更改
JWT_ALGORITHM = "HS256"  # JWT签名算法，使用HMAC-SHA256
JWT_ACCESS_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_EXPIRE_MINUTES", "1440"))  # 从环境变量获取访问令牌过期时间（分钟），默认为1440分钟（24小时）
JWT_REFRESH_EXPIRE_DAYS = int(os.getenv("JWT_REFRESH_EXPIRE_DAYS", "7"))  # 从环境变量获取刷新令牌过期天数，默认为7天

# ── API / CORS ──
API_HOST = os.getenv("API_HOST", "0.0.0.0")  # 从环境变量获取API服务主机地址，默认为所有网络接口
API_PORT = int(os.getenv("API_PORT", "8000"))  # 从环境变量获取API服务端口号，默认为8000
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]  # 从环境变量获取CORS允许的源列表，按逗号分割并去除空白
