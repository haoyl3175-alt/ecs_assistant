"""对话路由：聊天、流式、历史管理。"""

from __future__ import annotations  # 启用延迟注解求值

import asyncio  # 导入异步IO模块（本文件未直接使用，保留备用）
import json  # 导入JSON模块，用于构造SSE事件数据

from fastapi import APIRouter, Depends  # 导入FastAPI路由和依赖注入
from fastapi.responses import StreamingResponse  # 导入流式响应类，用于SSE事件流

from app.auth.dependencies import get_current_user  # 导入获取当前用户的依赖函数
from app.auth.models import AuthUser  # 导入认证用户ORM模型
from app.chat.schemas import ChatHistoryResponse, ChatMessageTurn, ChatRequest, ChatResponse  # 导入对话模块请求/响应模型
from app.chat.service import chat, chat_stream  # 导入对话服务：同步对话和流式对话函数
from app.database.redis_client import clear_session, get_session_history  # 导入Redis会话管理函数

router = APIRouter(prefix="/api/v1/chat", tags=["对话"])  # 创建对话路由，前缀/api/v1/chat，归入"对话"标签组


@router.post("", response_model=ChatResponse)  # 同步对话接口路由：POST /api/v1/chat
async def chat_endpoint(req: ChatRequest, current_user: AuthUser = Depends(get_current_user)):  # 异步端点，接收消息请求体，通过Bearer认证获取当前用户
    """同步对话接口。"""
    # 调用对话服务处理消息
    reply = await chat(req.message, current_user.user_id)  # 调用chat服务，传入用户消息和业务用户ID
    # 返回对话响应
    return ChatResponse(reply=reply)  # 封装回复内容为ChatResponse


@router.post("/stream")  # 流式对话接口路由：POST /api/v1/chat/stream
async def chat_stream_endpoint(req: ChatRequest, current_user: AuthUser = Depends(get_current_user)):  # 异步端点，返回SSE事件流
    """SSE 流式对话接口（多智能体流式输出）。"""
    # 返回SSE流式响应，禁用缓存和缓冲
    return StreamingResponse(  # 构造流式HTTP响应
        chat_stream(req.message, current_user.user_id),  # 传入流式生成器
        media_type="text/event-stream",  # 响应类型为Server-Sent Events
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},  # 禁用缓存，保持连接，禁用Nginx缓冲
    )


@router.get("/history", response_model=ChatHistoryResponse)  # 获取对话历史接口路由：GET /api/v1/chat/history
async def get_history(current_user: AuthUser = Depends(get_current_user)):  # 异步端点，通过Bearer认证获取当前用户
    """获取对话历史。"""
    # 从Redis获取用户对话历史
    history = await get_session_history(current_user.user_id)  # 查询Redis中的用户消息列表
    # 将历史记录转换为响应模型
    messages = [ChatMessageTurn(role=h["role"], content=h["content"]) for h in history]  # 列表推导式转换为Pydantic模型
    # 返回对话历史响应
    return ChatHistoryResponse(messages=messages)  # 封装消息列表为ChatHistoryResponse


@router.delete("/history")  # 清空对话历史接口路由：DELETE /api/v1/chat/history
async def delete_history(current_user: AuthUser = Depends(get_current_user)):  # 异步端点，通过Bearer认证获取当前用户
    """清空对话历史。"""
    # 清空Redis中的用户对话历史
    await clear_session(current_user.user_id)  # 删除Redis中该用户的所有对话记录
    # 返回成功消息
    return {"message": "对话历史已清空"}  # 返回JSON格式的成功提示
