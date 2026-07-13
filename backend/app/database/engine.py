"""SQLAlchemy 引擎与会话工厂。"""

from __future__ import annotations  # 启用延迟注解求值

from contextlib import contextmanager  # 导入上下文管理器装饰器

from sqlalchemy import create_engine  # 导入SQLAlchemy引擎创建函数
from sqlalchemy.orm import sessionmaker  # 导入会话工厂类

from app.config import MYSQL_DATABASE, MYSQL_HOST, MYSQL_PASSWORD, MYSQL_PORT, MYSQL_URL, MYSQL_USER  # 导入MySQL数据库配置参数

# 构建数据库连接URL
if MYSQL_URL:  # 优先使用完整连接URL
    _url = MYSQL_URL  # 直接使用配置的完整URL
else:
    _url = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"  # 用各参数拼接URL

# 创建SQLAlchemy引擎，配置连接池
engine = create_engine(  # 创建数据库引擎实例
    _url,  # 数据库连接URL
    pool_pre_ping=True,  # 连接前先ping检测连接是否有效
    pool_size=10,  # 连接池大小
    max_overflow=20,  # 最大溢出连接数
    connect_args={"charset": "utf8mb4", "use_unicode": 1},  # 连接参数
)
# 创建会话工厂
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)  # 绑定引擎，禁用自动提交和自动刷新


@contextmanager
def get_session(read_only: bool = False):  # 数据库会话上下文管理器，可选只读模式
    """提供数据库会话。read_only=True 时不 commit。"""
    session = SessionLocal()  # 创建新的数据库会话实例
    try:
        yield session  # 将会话提供给with块使用
        if not read_only:
            # 非只读模式下自动提交事务
            session.commit()  # 提交事务，持久化所有变更
    except Exception:
        # 发生异常时回滚事务
        session.rollback()  # 回滚所有未提交的变更
        raise  # 重新抛出异常，由调用方处理
    finally:
        # 确保会话关闭
        session.close()  # 释放数据库连接回连接池
