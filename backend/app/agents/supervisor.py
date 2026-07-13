"""Supervisor 路由智能体：意图分类与子智能体调度。"""  # 模块文档字符串，说明该文件负责意图分类和子智能体调度

from __future__ import annotations  # 启用延迟注解，避免循环引用问题

import json  # 导入JSON模块，用于解析和生成JSON数据
import logging  # 导入日志模块，用于记录调试信息和错误
import re  # 导入正则表达式模块，用于文本匹配和提取
from typing import Literal  # 导入Literal类型，用于限定特定字符串值

from langchain_core.messages import HumanMessage, SystemMessage  # 导入消息类型：人类消息和系统消息
from langchain_openai import ChatOpenAI  # 导入ChatOpenAI类，用于调用OpenAI兼容的LLM
from pydantic import BaseModel, Field  # 导入Pydantic模型和字段描述

from app.config import LLM_API_KEY, LLM_BASE_URL, SUPERVISOR_MODEL  # 导入LLM配置参数

logger = logging.getLogger(__name__)  # 创建当前模块的日志记录器实例

# 系统提示词，指导LLM如何进行路由决策
SYSTEM_PROMPT = """你是电商智能客服的路由调度员。根据用户最新一条消息，判断应由哪个专业智能体处理。

可用智能体（agent 字段必须从以下取值之一）：
- "order": 订单管理（查询订单、订单详情、修改收货地址、取消订单）
- "logistics": 物流服务（物流查询、快递公司、物流投诉）
- "postsale": 售后服务（退款、退货、换货）
- "product": 商品问答（商品信息、品牌、类目、属性，基于知识图谱）
- "faq": 常见问题（平台政策、退换货规则、FAQ）
- "general": 通用对话（问候、闲聊、无法归类的问题）

请输出如下 JSON 格式（不要加 markdown 代码块标记）：
{"agent": "<智能体名称>", "reason": "<路由理由>"}"""


class RouteDecision(BaseModel):  # 定义路由决策的数据模型
    """路由决策数据模型。"""  # 类文档字符串
    agent: Literal["order", "logistics", "postsale", "product", "faq", "general"] = Field(description="路由到的智能体名称")  # 智能体名称字段，限定为6个有效值
    reason: str = Field(default="", description="路由理由")  # 路由理由字段，默认为空字符串


def get_supervisor_llm():  # 获取Supervisor的LLM实例的函数
    """获取 Supervisor 的 LLM 实例（轻量快速模型）。"""  # 函数文档字符串
    return ChatOpenAI(  # 创建ChatOpenAI实例
        model=SUPERVISOR_MODEL,  # 使用配置中的轻量模型
        api_key=LLM_API_KEY,  # API密钥
        base_url=LLM_BASE_URL,  # API基础URL
        temperature=0.1,  # 低温度参数，确保输出稳定
        tags=["supervisor"],  # 添加标签便于监控
    )


def get_supervisor_chain():  # 创建Supervisor路由链的函数
    """创建 Supervisor 路由链。"""  # 函数文档字符串
    llm = get_supervisor_llm()  # 获取LLM实例
    return llm.with_structured_output(RouteDecision, method="json_mode")  # 绑定结构化输出，使用JSON模式


def _fallback_extract(text: str) -> str | None:  # 从LLM原始输出中提取智能体名称的兜底函数
    """从 LLM 原始输出中尝试提取智能体名称（兜底解析）。"""  # 函数文档字符串
    text = text.strip()  # 去除文本两端空白字符
    text = re.sub(r"^```(?:json)?\s*", "", text)  # 去掉可能的markdown代码块开始标记
    text = re.sub(r"\s*```$", "", text)  # 去掉可能的markdown代码块结束标记

    try:  # 尝试将文本解析为JSON
        data = json.loads(text)  # 执行JSON解析
    except json.JSONDecodeError:  # 如果JSON解析失败
        m = re.search(r'"agent"\s*:\s*"(\w+)"', text)  # 尝试用正则表达式提取"agent"字段
        if m:  # 如果匹配成功
            return m.group(1)  # 返回提取的智能体名称
        m = re.search(r'"assistant"\s*:\s*"(\w+)"', text)  # 尝试提取"assistant"字段（兼容性）
        if m:  # 如果匹配成功
            return m.group(1)  # 返回提取的智能体名称
        for name in ["order", "logistics", "postsale", "product", "faq", "general"]:  # 遍历所有有效智能体名称
            if name in text.lower():  # 如果在文本中找到（忽略大小写）
                return name  # 返回找到的名称
        return None  # 如果都没有找到，返回None

    if "agent" in data:  # 如果JSON数据中包含"agent"字段
        return str(data["agent"])  # 返回该字段值
    if "assistant" in data:  # 如果JSON数据中包含"assistant"字段
        return str(data["assistant"])  # 返回该字段值（兼容性）
    for v in data.values():  # 遍历JSON数据的所有值
        if isinstance(v, str) and v in ("order", "logistics", "postsale", "product", "faq", "general"):  # 如果是有效智能体名称
            return v  # 返回该值
    return None  # 如果都没有找到，返回None


async def route(state: dict) -> dict:  # 异步路由函数，执行意图分类
    """意图分类节点。"""  # 函数文档字符串
    messages = state["messages"]  # 从状态中获取消息历史列表
    chain = get_supervisor_chain()  # 创建路由决策链

    try:  # 尝试调用LLM进行意图分类
        decision = await chain.ainvoke([  # 异步调用链，传入系统提示和最近3条消息
            SystemMessage(content=SYSTEM_PROMPT),  # 系统提示消息
            *messages[-3:],  # 最近的3条消息作为上下文
        ])
        return {"next_agent": decision.agent, "route_reason": decision.reason}  # 返回路由决策结果
    except Exception as e:  # 如果结构化解析失败
        logger.warning("Supervisor 结构化解析失败: %s，尝试兜底...", e)  # 记录警告日志

        llm = get_supervisor_llm()  # 获取LLM实例
        try:  # 尝试兜底方案
            raw = await llm.ainvoke([  # 直接调用LLM获取原始文本回复
                SystemMessage(content=SYSTEM_PROMPT),  # 系统提示消息
                *messages[-3:],  # 最近的3条消息作为上下文
            ])
            text = raw.content  # 获取LLM回复的原始文本
            agent_name = _fallback_extract(text)  # 尝试从文本中提取智能体名称
            if agent_name and agent_name in ("order", "logistics", "postsale", "product", "faq", "general"):  # 如果提取成功且有效
                logger.info("Supervisor 兜底成功: %s", agent_name)  # 记录成功日志
                return {"next_agent": agent_name, "route_reason": f"兜底解析: {text[:100]}"}  # 返回兜底结果
        except Exception as e2:  # 如果兜底方案也失败
            logger.error("Supervisor 兜底也失败: %s", e2)  # 记录错误日志

        logger.warning("Supervisor 所有解析尝试失败，路由到 general")  # 记录警告日志
        return {"next_agent": "general", "route_reason": "路由解析失败，走通用兜底"}  # 返回最终兜底：路由到通用智能体