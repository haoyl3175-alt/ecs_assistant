"""对话服务：LangGraph 多智能体编排。"""

from __future__ import annotations  # 启用延迟注解求值

import json  # 导入JSON模块，用于构造SSE事件数据
import logging  # 导入日志模块，用于记录异常和调试信息
from collections.abc import AsyncIterator  # 导入异步迭代器类型标注

from langchain_core.messages import AIMessage, HumanMessage  # 导入LangChain消息类型：AI回复和用户消息

from app.agents.graph import run_agent, run_agent_stream  # 导入LangGraph多智能体执行函数：同步版和流式版
from app.database.redis_client import get_session_history, push_message  # 导入Redis会话历史读写函数

logger = logging.getLogger(__name__)  # 获取当前模块的日志记录器


async def chat(message: str, user_id: str) -> str:  # 同步对话函数：接收用户消息和用户ID，返回完整回复
    """同步对话：多智能体处理。"""
    # 获取用户对话历史（最近10条）
    history = await get_session_history(user_id)  # 从Redis读取用户对话历史

    # 将历史记录转换为LangChain消息格式
    messages = []  # 初始化消息列表
    for h in history[-10:]:  # 只取最近10条历史记录
        if h["role"] == "user":  # 用户消息
            messages.append(HumanMessage(content=h["content"]))  # 封装为HumanMessage
        else:  # AI回复消息
            messages.append(AIMessage(content=h["content"]))  # 封装为AIMessage
    # 添加当前用户消息
    messages.append(HumanMessage(content=message))  # 将当前消息追加到消息列表末尾

    # 调用多智能体处理获取回复
    reply = await run_agent(user_id, messages)  # 执行LangGraph多智能体图，传入用户ID和消息历史

    # 将对话消息保存到Redis
    await push_message(user_id, "user", message)  # 保存用户消息到Redis
    await push_message(user_id, "assistant", reply)  # 保存AI回复到Redis
    return reply  # 返回AI回复内容


async def chat_stream(message: str, user_id: str) -> AsyncIterator[str]:  # 流式对话函数：返回SSE事件字符串的异步生成器
    """SSE 流式对话：多智能体流式输出。"""
    full_reply = ""  # 初始化完整回复字符串，用于最终保存到Redis
    try:
        # 发送开始事件
        yield f"data: {json.dumps({'type': 'start'}, ensure_ascii=False)}\n\n"  # SSE格式：data前缀+JSON+双换行

        # 获取用户对话历史
        history = await get_session_history(user_id)  # 从Redis加载对话历史

        # 流式接收多智能体输出
        async for text in run_agent_stream(user_id, message, history):  # 异步迭代LangGraph流式输出
            full_reply += text  # 累积完整回复内容
            # 发送token事件
            yield f"data: {json.dumps({'type': 'token', 'text': text}, ensure_ascii=False)}\n\n"  # 每个token发送一个SSE事件

    except Exception as e:  # 捕获所有异常
        logger.exception("chat_stream 异常")  # 记录异常堆栈信息
        # 发生错误时发送错误信息
        if not full_reply:  # 如果尚未收到任何回复
            full_reply = f"抱歉，处理出错：{e}"  # 构造错误提示消息
            yield f"data: {json.dumps({'type': 'token', 'text': full_reply}, ensure_ascii=False)}\n\n"  # 发送错误token事件

    # 如果没有收到任何回复，发送默认提示
    if not full_reply:  # 流式结束后仍无内容
        full_reply = "抱歉，暂时无法回复，请稍后再试。"  # 设置默认兜底回复
        yield f"data: {json.dumps({'type': 'token', 'text': full_reply}, ensure_ascii=False)}\n\n"  # 发送兜底token事件

    try:
        # 保存完整对话到Redis
        await push_message(user_id, "user", message)  # 保存用户消息
        await push_message(user_id, "assistant", full_reply)  # 保存AI完整回复
    except Exception as e:  # 捕获保存异常
        logger.warning("保存对话历史失败: %s", e)  # 记录警告日志，不中断响应

    # 发送结束事件
    yield f"data: {json.dumps({'type': 'end', 'reply': full_reply}, ensure_ascii=False)}\n\n"  # 发送SSE结束事件，包含完整回复
