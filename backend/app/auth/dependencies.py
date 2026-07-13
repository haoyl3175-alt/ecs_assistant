"""JWT 编解码与 FastAPI 依赖。"""

from __future__ import annotations  # 启用延迟注解求值，允许使用前向引用类型标注

import asyncio  # 导入异步IO模块，用于在线程池中执行同步数据库查询
from datetime import datetime, timedelta, timezone  # 导入日期时间类型，用于计算令牌过期时间

from fastapi import Depends, HTTPException, status  # 导入FastAPI依赖注入、异常处理、HTTP状态码常量
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer  # 导入HTTP Bearer认证方案
from jose import JWTError, jwt  # 导入python-jose库：JWT编码/解码工具和错误类型
from sqlalchemy.orm import Session  # 导入SQLAlchemy会话类型

from app.auth.models import AuthUser  # 导入认证用户ORM模型
from app.config import JWT_ACCESS_EXPIRE_MINUTES, JWT_ALGORITHM, JWT_REFRESH_EXPIRE_DAYS, JWT_SECRET  # 导入JWT配置常量：密钥、算法、过期时间
from app.database.engine import get_session  # 导入数据库会话工厂

_bearer_scheme = HTTPBearer()  # 创建HTTP Bearer认证方案实例，用于FastAPI自动提取Authorization头


def create_access_token(data: dict) -> str:  # 创建访问令牌的工具函数
    """创建访问令牌。"""
    to_encode = data.copy()  # 复制载荷数据，避免修改原始字典
    # 设置过期时间（当前时间+配置的过期分钟数）
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_ACCESS_EXPIRE_MINUTES)  # 计算UTC过期时间点
    # 添加过期时间和令牌类型到载荷
    to_encode.update({"exp": expire, "type": "access"})  # 注入exp声明和type标识为access
    # 使用密钥和算法编码JWT
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)  # 返回编码后的JWT字符串


def create_refresh_token(data: dict) -> str:  # 创建刷新令牌的工具函数
    """创建刷新令牌。"""
    to_encode = data.copy()  # 复制载荷数据副本
    # 设置过期时间（当前时间+配置的过期天数）
    expire = datetime.now(timezone.utc) + timedelta(days=JWT_REFRESH_EXPIRE_DAYS)  # 计算刷新令牌的UTC过期时间
    # 添加过期时间和令牌类型到载荷
    to_encode.update({"exp": expire, "type": "refresh"})  # 注入exp声明和type标识为refresh
    # 使用密钥和算法编码JWT
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)  # 返回编码后的刷新令牌字符串


def decode_token(token: str) -> dict:  # 解码JWT令牌的工具函数
    """解码JWT令牌。"""
    try:
        # 使用密钥和算法解码令牌
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])  # 验证签名并返回载荷字典
    except JWTError as e:
        # 令牌无效时抛出401异常
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"无效的 token: {e}")  # 捕获所有JWT相关错误


def _query_user_sync(username: str) -> AuthUser | None:  # 同步版本的用户查询函数
    """同步查询用户（用于线程池执行）。"""
    with get_session() as db:  # 获取数据库会话
        # 根据用户名查询用户
        user = db.query(AuthUser).filter(AuthUser.username == username).first()  # 按用户名精确查询
        if user:
            # 将用户对象从会话中分离，避免后续会话关闭后访问出错
            db.expunge(user)  # 从session中移除对象跟踪，防止DetachedInstanceError
        return user  # 返回用户对象或None


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme)) -> AuthUser:  # FastAPI依赖：从请求头提取并验证当前用户
    """从 Bearer token 解析当前用户。"""
    payload = decode_token(credentials.credentials)  # 解码Bearer令牌中的JWT
    if payload.get("type") != "access":  # 验证令牌类型必须是access
        raise HTTPException(status_code=401, detail="需要 access token")  # 非访问令牌则拒绝

    username = payload.get("sub")  # 从载荷中提取用户名（subject声明）
    if not username:  # 载荷中缺少用户名
        raise HTTPException(status_code=401, detail="无效的 token 载荷")  # 令牌载荷无效

    user = await asyncio.to_thread(_query_user_sync, username)  # 在线程池中执行同步数据库查询，避免阻塞事件循环
    if not user or not user.is_active:  # 用户不存在或已被禁用
        raise HTTPException(status_code=401, detail="用户不存在或已禁用")  # 拒绝访问
    return user  # 返回已验证的用户对象
