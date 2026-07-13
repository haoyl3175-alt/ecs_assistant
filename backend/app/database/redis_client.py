"""Redis 连接池与会话管理。"""

from __future__ import annotations  # 启用延迟注解求值

import json  # 导入JSON模块，用于序列化/反序列化消息数据
from typing import Any  # 导入Any类型，用于字典值类型标注

import redis.asyncio as aioredis  # 导入异步Redis客户端库

from app.config import REDIS_HISTORY_MAX, REDIS_SESSION_TTL, REDIS_URL  # 导入Redis配置：历史记录上限、会话过期时间、连接URL

# Redis连接池（全局单例）
_pool: aioredis.Redis | None = None  # 全局Redis连接实例，惰性初始化


async def get_redis() -> aioredis.Redis:  # 获取Redis连接的异步函数
    """获取全局 Redis 连接（单例）。"""
    global _pool  # 声明使用全局变量
    # 如果连接池不存在，创建新的连接
    if _pool is None:  # 首次调用时创建连接
        _pool = aioredis.from_url(REDIS_URL, decode_responses=True, protocol=2)  # 从URL创建连接，自动解码响应为字符串
    return _pool  # 返回全局连接实例


async def close_redis() -> None:  # 关闭Redis连接的异步函数
    """关闭Redis连接。"""
    global _pool  # 声明使用全局变量
    if _pool is not None:  # 连接存在时才关闭
        await _pool.close()  # 关闭连接池中所有连接
        _pool = None  # 置空全局引用


def _session_key(user_id: str) -> str:  # 生成用户会话Redis键名的工具函数
    """生成用户会话的Redis键名。"""
    return f"session:{user_id}:messages"  # 格式：session:{用户ID}:messages


async def get_session_history(user_id: str) -> list[dict[str, str]]:  # 获取用户对话历史的异步函数
    """从 Redis 加载用户对话历史（最新在前，需要反转）。"""
    r = await get_redis()  # 获取Redis连接
    # 获取列表所有元素（从左到右，即最新在前）
    raw = await r.lrange(_session_key(user_id), 0, -1)  # LRANGE 0 -1 获取整个列表
    # 反转列表，使最旧的消息在前
    return [json.loads(item) for item in reversed(raw)]  # 反转顺序并反序列化JSON为字典列表


async def push_message(user_id: str, role: str, content: str) -> None:  # 向用户对话历史追加消息的异步函数
    """向 Redis 追加一条消息并维护长度上限。"""
    r = await get_redis()  # 获取Redis连接
    key = _session_key(user_id)  # 生成用户会话键名
    # 将消息推送到列表头部（最新在前）
    await r.lpush(key, json.dumps({"role": role, "content": content}))  # LPUSH将消息插入列表左端
    # 修剪列表，保留最新的REDIS_HISTORY_MAX条消息
    await r.ltrim(key, 0, REDIS_HISTORY_MAX - 1)  # LTRIM截断列表，只保留前N条
    # 设置键的过期时间
    await r.expire(key, REDIS_SESSION_TTL)  # 设置键的TTL，到期自动删除


async def clear_session(user_id: str) -> None:  # 清空用户对话历史的异步函数
    """清空用户对话历史。"""
    r = await get_redis()  # 获取Redis连接
    await r.delete(_session_key(user_id))  # 删除用户会话键及其所有数据


async def check_rate_limit(user_id: str, limit: int, window: int = 60) -> bool:  # 速率限制检查函数
    """检查是否超出速率限制，返回 True 表示允许。"""
    r = await get_redis()  # 获取Redis连接
    key = f"ratelimit:{user_id}"  # 生成速率限制键名
    count = await r.incr(key)  # 原子自增计数器
    if count == 1:  # 首次请求时设置过期时间
        await r.expire(key, window)  # 设置窗口期，到期后计数器自动清零
    return count <= limit  # 返回是否在限制范围内
