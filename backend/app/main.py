"""FastAPI 应用工厂与入口（LangGraph 多智能体版 + RAG 知识库）。"""

from __future__ import annotations

import logging  # 导入日志模块
from contextlib import asynccontextmanager  # 导入异步上下文管理器装饰器

from fastapi import FastAPI  # 导入FastAPI类，用于创建Web应用实例
from fastapi.middleware.cors import CORSMiddleware  # 导入CORS中间件，处理跨域请求

from app.paths import setup_paths; setup_paths()  # 导入并立即执行路径设置函数

from app.auth.router import router as auth_router  # 导入认证路由，别名为auth_router
from app.chat.router import router as chat_router  # 导入聊天路由，别名为chat_router
from app.config import CORS_ORIGINS  # 从配置模块导入CORS允许的源列表
from app.database.redis_client import close_redis, get_redis  # 从Redis客户端模块导入关闭和获取Redis连接函数
from app.middleware.rate_limit import RateLimitMiddleware  # 导入速率限制中间件
from app.orders import router as orders_router  # 导入订单路由，别名为orders_router
from app.products import router as products_router  # 导入商品路由，别名为products_router
from app.region.router import router as region_router  # 导入地区路由，别名为region_router

logger = logging.getLogger(__name__)  # 获取当前模块的日志记录器


@asynccontextmanager  # 装饰器，将函数转换为异步上下文管理器
async def lifespan(app: FastAPI):  # 定义应用生命周期管理函数，接收FastAPI应用实例
    """应用生命周期管理。"""  # 函数文档字符串
    from app.database.engine import engine  # 从数据库引擎模块导入SQLAlchemy引擎实例
    from app.auth.models import AuthUser  # 从认证模型模块导入AuthUser模型类
    from db.db_table_class import Base  # 从数据库表类模块导入SQLAlchemy声明式基类

    Base.metadata.create_all(bind=engine, tables=[AuthUser.__table__])  # 使用引擎创建AuthUser表（如果不存在）

    await get_redis()  # 异步获取Redis连接实例

    # ── 初始化 RAG 知识库索引（异步线程） ──
    try:  # 尝试块开始
        _init_rag_index()  # 调用内部函数初始化RAG索引
    except Exception as e:  # 捕获任何异常
        logger.warning("RAG 索引初始化失败（可在启动后手动重建）: %s", e)  # 记录警告日志，包含异常信息

    # ── 同步商品数据到 Neo4j ──
    try:  # 尝试块开始
        _sync_products_to_neo4j()  # 调用内部函数将商品数据同步到Neo4j
    except Exception as e:  # 捕获任何异常
        logger.warning("Neo4j 商品同步失败（可在启动后手动触发）: %s", e)  # 记录警告日志，包含异常信息

    yield  # 暂停执行，让应用运行
    await close_redis()  # 异步关闭Redis连接


def _init_rag_index():  # 定义初始化RAG索引的内部函数
    """初始化 RAG 索引：检查 Milvus 中是否有数据，如为空则自动构建。"""  # 函数文档字符串
    from app.database.milvus_client import get_collection, init_collection  # 从Milvus客户端模块导入获取和初始化集合函数
    from app.rag.index_builder import build_index  # 从RAG索引构建器模块导入构建索引函数

    collection = get_collection()  # 获取Milvus中的FAQ集合对象
    if collection is None:  # 如果集合不存在
        logger.info("Milvus FAQ 集合不存在，正在创建并构建索引...")  # 记录信息日志
        init_collection()  # 初始化集合（创建集合）
        build_index(recreate=False)  # 构建索引，不重建（首次构建）
        return  # 函数返回

    # 检查是否有数据
    try:  # 尝试块开始
        count = collection.num_entities  # 获取集合中的实体数量
        if count == 0:  # 如果集合为空
            logger.info("Milvus FAQ 集合为空，正在构建索引...")  # 记录信息日志
            build_index(recreate=False)  # 构建索引，不重建（首次构建）
        else:  # 如果集合不为空
            logger.info("Milvus FAQ 集合已有 %d 条记录，跳过索引构建", count)  # 记录信息日志，显示记录数量
    except Exception as e:  # 捕获任何异常
        logger.warning("无法获取集合统计信息: %s", e)  # 记录警告日志，包含异常信息
        # 尝试重建
        build_index(recreate=False)  # 尝试构建索引，即使获取统计信息失败


def _sync_products_to_neo4j():  # 定义同步商品到Neo4j的内部函数
    """将 MySQL 商品数据同步到 Neo4j 知识图谱。"""  # 函数文档字符串
    import asyncio  # 导入异步IO模块
    try:  # 尝试块开始
        from app.tools.sync_products import sync  # 从商品同步工具模块导入同步函数
        count = sync(clean=False)  # 执行增量同步，不清理已有数据
        if count:  # 如果同步了商品
            logger.info("Neo4j 商品同步完成: %d 个商品", count)  # 记录信息日志，显示同步商品数量
        else:  # 如果没有同步任何商品
            logger.info("MySQL 中无商品数据，跳过 Neo4j 同步")  # 记录信息日志
    except Exception as e:  # 捕获任何异常
        logger.warning("Neo4j 同步失败（Neo4j 未启动或连接失败）: %s", e)  # 记录警告日志，包含异常信息


def create_app() -> FastAPI:  # 定义创建FastAPI应用的工厂函数
    app = FastAPI(title="多智能体电商客服 API", description="基于 LangGraph 多智能体的电商客服系统", version="2.0.0", lifespan=lifespan)  # 创建FastAPI应用实例，设置标题、描述、版本和生命周期管理函数

    app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS or ["http://localhost:5173", "http://localhost:5174", "http://127.0.0.1:5173"],  # 添加CORS中间件，设置允许的源（如果CORS_ORIGINS为空则使用默认值）
                       allow_credentials=True, allow_methods=["*"], allow_headers=["*"])  # 允许凭证，允许所有方法和所有头
    app.add_middleware(RateLimitMiddleware)  # 添加速率限制中间件

    app.include_router(auth_router)  # 注册认证路由
    app.include_router(chat_router)  # 注册聊天路由
    app.include_router(orders_router)  # 注册订单路由
    app.include_router(products_router)  # 注册商品路由
    app.include_router(region_router)  # 注册地区路由

    @app.get("/api/health")  # 定义健康检查端点，GET方法
    async def health():  # 定义健康检查异步函数
        return {"status": "ok"}  # 返回状态正常的JSON响应

    return app  # 返回配置好的FastAPI应用实例


app = create_app()  # 创建应用实例

if __name__ == "__main__":  # 如果直接运行此模块（而不是导入）
    import uvicorn  # 导入uvicorn服务器
    from app.config import API_HOST, API_PORT  # 从配置模块导入API主机和端口
    uvicorn.run("app.main:app", host=API_HOST, port=API_PORT, reload=False)  # 启动uvicorn服务器，加载app.main模块中的app实例
