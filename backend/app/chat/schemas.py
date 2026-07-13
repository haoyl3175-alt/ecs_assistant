"""对话模块 Pydantic 模型。"""

from __future__ import annotations  # 启用延迟注解求值

from pydantic import BaseModel, Field  # 导入Pydantic基类和字段约束装饰器


class ChatMessageTurn(BaseModel):  # 对话消息轮次数据模型
    """对话消息轮次模型。"""
    # 消息角色（user或assistant）
    role: str  # 标识消息发送者身份：user表示用户，assistant表示AI
    # 消息内容
    content: str  # 消息的文本内容


class ChatRequest(BaseModel):  # 对话请求数据模型
    """对话请求模型。"""
    # 用户消息
    message: str  # 用户输入的文本消息
    # 对话历史（可选，默认空列表）
    history: list[ChatMessageTurn] = Field(default_factory=list)  # 可选对话历史，默认空列表，使用工厂函数避免可变默认值问题
    # 是否使用流式输出（默认False）
    stream: bool = False  # 流式输出开关，默认关闭


class ChatResponse(BaseModel):  # 对话响应数据模型
    """对话响应模型。"""
    # 智能体回复内容
    reply: str  # AI智能体生成的回复文本
    # 处理该消息的智能体标识（可选）
    agent: str | None = None  # 可选字段，标识处理该消息的具体智能体名称


class ChatHistoryResponse(BaseModel):  # 对话历史响应数据模型
    """对话历史响应模型。"""
    # 消息列表
    messages: list[ChatMessageTurn]  # 包含多条消息轮次的列表
