"""Redis 速率限制中间件。"""  # 模块级文档字符串

from __future__ import annotations  # 启用延迟注解求值

from starlette.responses import JSONResponse  # 导入Starlette的JSON响应类
from starlette.types import ASGIApp, Receive, Scope, Send  # 导入ASGI应用、接收、范围、发送类型

from app.config import REDIS_RATE_LIMIT  # 从配置模块导入Redis速率限制参数
from app.database.redis_client import check_rate_limit  # 从Redis客户端模块导入速率限制检查函数


class RateLimitMiddleware:  # 定义基于Redis的速率限制中间件类
    """基于 Redis 的每用户速率限制（纯 ASGI）。"""  # 类文档字符串

    def __init__(self, app: ASGIApp) -> None:  # 构造函数，接收ASGI应用
        self.app = app  # 存储被包装的ASGI应用

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:  # ASGI接口的调用方法
        # 非 HTTP 请求直接放行（如 WebSocket、 lifespan）
        if scope["type"] != "http":  # 如果不是HTTP请求（如WebSocket、生命周期事件）
            await self.app(scope, receive, send)  # 直接转发给下游应用
            return  # 返回，不进行速率限制

        # 非 API 路径直接放行
        path = scope.get("path", "")  # 获取请求路径，默认空字符串
        if not path.startswith("/api/"):  # 如果路径不以/api/开头
            await self.app(scope, receive, send)  # 直接转发给下游应用
            return  # 返回，不进行速率限制

        # 从请求头提取 Bearer Token
        headers = dict(scope.get("headers", []))  # 将请求头列表转换为字典
        auth = headers.get(b"authorization", b"").decode()  # 获取Authorization头并解码为字符串
        if not auth.startswith("Bearer "):  # 如果不是Bearer Token认证
            await self.app(scope, receive, send)  # 直接转发给下游应用
            return  # 返回，不进行速率限制

        # 获取客户端 IP 地址
        client = scope.get("client")  # 获取客户端信息元组
        client_ip = client[0] if client else "unknown"  # 提取客户端IP地址，未知时使用"unknown"

        # 通过 Redis 检查速率限制
        allowed = await check_rate_limit(client_ip, REDIS_RATE_LIMIT)  # 异步检查客户端IP是否在速率限制内
        if not allowed:  # 如果超出速率限制
            # 超出限制，返回 429 Too Many Requests
            response = JSONResponse(status_code=429, content={"detail": "请求过于频繁，请稍后再试"})  # 创建429错误响应
            await response(scope, receive, send)  # 发送错误响应
            return  # 返回，不转发请求

        await self.app(scope, receive, send)  # 速率限制通过，转发请求给下游应用
