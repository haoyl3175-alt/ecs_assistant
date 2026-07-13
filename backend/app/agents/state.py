"""LangGraph 多智能体共享状态定义。"""  # 模块文档字符串，说明该文件定义多智能体共享的状态结构

from __future__ import annotations  # 启用延迟注解，避免循环引用问题

from typing import Annotated, Any, Literal, TypedDict  # 导入类型工具：注解、任意类型、字面量、类型字典

from langgraph.graph import add_messages  # 导入add_messages函数，用于消息列表的注解聚合


class AgentState(TypedDict):  # 定义多智能体共享的状态类型
    """多智能体共享状态。"""  # 类文档字符串

    messages: Annotated[list, add_messages]  # 对话消息历史，使用add_messages注解支持消息追加操作
    user_id: str | None  # 用户ID，用于会话跟踪和用户识别
    next_agent: str | None  # 下一个要执行的智能体名称，由supervisor路由决定
    context: dict[str, Any]  # 上下文信息字典，用于跨智能体传递数据和状态
    route_reason: str | None  # 路由决策的理由字符串，用于调试和日志记录