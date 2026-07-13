"""通用对话智能体：处理问候、闲聊、无法归类的问题。"""  # 模块文档字符串，说明该文件负责处理通用对话和无法归类的问题

from __future__ import annotations  # 启用延迟注解，避免循环引用问题

import json  # 导入JSON模块，用于数据序列化和反序列化

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage  # 导入消息类型：AI消息、人类消息和系统消息
from langchain_openai import ChatOpenAI  # 导入ChatOpenAI类，用于调用OpenAI兼容的LLM

from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL  # 导入LLM配置参数

# 系统提示词，指导LLM如何处理通用对话
SYSTEM_PROMPT = """你是一个电商平台的智能客服助手，负责处理用户的一般性问题。
包括：问候、闲聊、感谢、道歉等日常对话。

规则：
1. 保持友好、热情的语气
2. 回答简洁明了
3. 如果用户的问题涉及订单、物流、售后等专业领域，引导用户询问具体问题
4. 用中文回复
"""


def get_llm(streaming: bool = False):  # 获取通用对话LLM实例的函数
    """获取通用对话LLM实例。"""  # 函数文档字符串
    return ChatOpenAI(  # 创建ChatOpenAI实例
        model=LLM_MODEL,  # 使用配置中的模型名称
        api_key=LLM_API_KEY,  # API密钥
        base_url=LLM_BASE_URL,  # API基础URL
        temperature=0.7,  # 较高的温度参数，增加回复的创造性
        streaming=streaming,  # 是否启用流式输出
    )


async def process(state: dict) -> dict:  # 异步处理通用对话的函数
    """处理通用对话。"""  # 函数文档字符串
    messages = state["messages"]  # 从状态中获取消息历史列表
    user_id = state.get("user_id", "")  # 从状态中获取用户ID，如果不存在则使用空字符串

    agent_messages = [  # 构建智能体消息列表
        SystemMessage(content=SYSTEM_PROMPT.format(user_id=user_id)),  # 添加系统提示消息，插入用户ID
        *messages[-5:],  # 添加最近的5条消息作为上下文（通用对话不需要太多历史）
    ]

    llm = get_llm(streaming=False)  # 创建LLM实例（不启用流式）
    response = await llm.ainvoke(agent_messages)  # 异步调用LLM获取回复

    return {"messages": [response], "next_agent": None}  # 返回响应，不设置下一个智能体（流程结束）