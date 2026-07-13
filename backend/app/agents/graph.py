"""LangGraph 多智能体工作流编排。"""  # 模块文档字符串，说明该文件负责使用LangGraph编排多智能体工作流

from __future__ import annotations  # 启用延迟注解，避免循环引用问题

import logging  # 导入日志模块，用于记录调试信息和错误
from typing import Any  # 导入Any类型，用于类型注解

from langgraph.graph import END, StateGraph  # 从langgraph导入END终止节点和StateGraph状态图
from langgraph.checkpoint.memory import MemorySaver  # 从langgraph导入内存检查点存储器，用于保存状态

from app.agents.state import AgentState  # 导入自定义的智能体状态类
from app.agents.supervisor import route  # 导入监督智能体的路由函数
from app.agents import (  # 导入所有子智能体模块
    faq_agent,  # FAQ智能体模块
    general_agent,  # 通用对话智能体模块
    logistics_agent,  # 物流智能体模块
    order_agent,  # 订单智能体模块
    postsale_agent,  # 售后智能体模块
    product_agent,  # 商品智能体模块
)

logger = logging.getLogger(__name__)  # 创建当前模块的日志记录器实例

# 定义智能体名称到处理函数的映射表
_AGENT_MAP = {
    "order": order_agent.process,  # 订单智能体处理函数
    "logistics": logistics_agent.process,  # 物流智能体处理函数
    "postsale": postsale_agent.process,  # 售后智能体处理函数
    "product": product_agent.process,  # 商品智能体处理函数
    "faq": faq_agent.process,  # FAQ智能体处理函数
    "general": general_agent.process,  # 通用对话智能体处理函数
}

_app: Any | None = None  # 全局应用实例变量，初始为None，实现单例模式


def _should_continue(state: dict) -> str:  # 决定是否继续路由或结束的函数
    """决定是否继续路由或结束。"""  # 函数文档字符串
    next_agent = state.get("next_agent")  # 从状态中获取下一个要执行的智能体名称
    if next_agent and next_agent in _AGENT_MAP:  # 检查下一个智能体是否存在且在有效映射中
        return next_agent  # 如果有效，返回该智能体名称
    return "end"  # 如果没有下一个智能体或无效，则返回"end"结束流程


def build_graph() -> Any:  # 构建LangGraph多智能体工作流图的函数
    """构建 LangGraph 多智能体工作流图。"""  # 函数文档字符串
    workflow = StateGraph(AgentState)  # 创建状态图工作流，指定状态类型为AgentState

    workflow.add_node("supervisor", route)  # 添加supervisor节点，绑定路由函数
    for name in _AGENT_MAP:  # 遍历所有智能体名称
        workflow.add_node(name, _AGENT_MAP[name])  # 为每个智能体添加节点，绑定对应的处理函数

    workflow.set_entry_point("supervisor")  # 设置工作流的入口节点为supervisor

    for name in _AGENT_MAP:  # 为每个子智能体添加条件边
        workflow.add_conditional_edges(  # 添加条件边
            name,  # 源节点名称
            _should_continue,  # 条件函数，决定下一个节点
            {  # 条件函数的返回值到节点的映射
                "end": END,  # 返回"end"时跳转到END节点
                **{agent: agent for agent in _AGENT_MAP},  # 返回智能体名称时跳转到对应节点
            },
        )

    workflow.add_conditional_edges(  # 为supervisor节点添加条件边
        "supervisor",  # 源节点为supervisor
        lambda s: s.get("next_agent", "general"),  # 条件函数：获取next_agent，若没有则默认"general"
        {  # 条件函数的返回值到节点的映射
            "end": END,  # 返回"end"时跳转到END节点
            **{agent: agent for agent in _AGENT_MAP},  # 返回智能体名称时跳转到对应节点
        },
    )

    return workflow.compile(checkpointer=MemorySaver())  # 编译工作流图，使用内存检查点存储状态


def get_graph() -> Any:  # 获取全局LangGraph应用实例的函数
    """获取全局 LangGraph 应用实例（单例）。"""  # 函数文档字符串
    global _app  # 声明使用全局变量_app
    if _app is None:  # 如果全局实例不存在
        _app = build_graph()  # 构建图并赋值给全局实例
    return _app  # 返回全局实例


async def run_agent(user_id: str, messages: list) -> str:  # 异步运行多智能体流程的函数
    """运行多智能体流程并返回最终回复。"""  # 函数文档字符串
    from langchain_core.messages import HumanMessage, SystemMessage  # 导入消息类型（延迟导入避免循环依赖）

    graph = get_graph()  # 获取全局工作流图实例
    config = {"configurable": {"thread_id": user_id}}  # 配置线程ID用于状态管理，实现用户会话隔离

    initial_state = {  # 构建初始状态字典
        "messages": messages,  # 对话消息历史列表
        "user_id": user_id,    # 用户ID字符串
        "next_agent": None,    # 下一个智能体（初始为空，由supervisor决定）
        "context": {},         # 上下文信息字典，用于跨智能体传递数据
        "route_reason": None,  # 路由决策的理由字符串（用于调试）
    }

    result = await graph.ainvoke(initial_state, config)  # 异步调用工作流图，传入初始状态和配置
    final_msg = result["messages"][-1] if result["messages"] else None  # 获取最后一条消息作为回复
    return final_msg.content if final_msg and hasattr(final_msg, "content") else str(final_msg or "抱歉，暂时无法处理您的请求。")  # 返回最终回复内容，如果无效则返回默认提示


async def run_agent_stream(user_id: str, user_message: str, history: list[dict] | None = None):  # 异步流式运行多智能体流程的生成器函数
    """流式运行多智能体流程。

    说明: 各子智能体内部使用独立的 ChatOpenAI 实例且 streaming=False，
    LangGraph 的 astream_events 无法捕获其逐 token 输出。
    因此使用 ainvoke 获取完整回复后一次性产出。
    """  # 函数文档字符串，说明流式处理的实现方式

    from langchain_core.messages import HumanMessage, AIMessage  # 导入消息类型（延迟导入避免循环依赖）

    graph = get_graph()  # 获取全局工作流图实例
    config = {"configurable": {"thread_id": user_id}}  # 配置线程ID用于状态管理

    messages = []  # 初始化消息列表
    if history:  # 如果提供了历史消息
        for h in history[-10:]:  # 遍历最近10条历史消息（避免上下文过长）
            if h["role"] == "user":  # 如果是用户消息
                messages.append(HumanMessage(content=h["content"]))  # 添加HumanMessage到列表
            else:  # 如果是AI消息
                messages.append(AIMessage(content=h["content"]))  # 添加AIMessage到列表

    messages.append(HumanMessage(content=user_message))  # 添加当前用户消息到列表

    initial_state = {  # 构建初始状态字典
        "messages": messages,  # 消息历史列表
        "user_id": user_id,    # 用户ID
        "next_agent": None,    # 下一个智能体（初始为空）
        "context": {},         # 上下文信息
        "route_reason": None,  # 路由理由
    }

    try:  # 尝试执行工作流
        result = await graph.ainvoke(initial_state, config)  # 异步调用工作流图
        final_msg = result["messages"][-1] if result["messages"] else None  # 获取最后一条消息
        if final_msg and hasattr(final_msg, "content") and final_msg.content:  # 如果消息有效且有内容
            yield final_msg.content  # 产出回复内容
        else:  # 如果消息无效或无内容
            yield str(final_msg or "抱歉，暂时无法处理您的请求。")  # 产出默认提示
    except Exception as e:  # 捕获任何异常
        logger.exception("流式处理异常")  # 记录异常堆栈信息
        yield f"抱歉，处理出错：{e}"  # 产出错误信息