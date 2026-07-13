"""物流服务智能体。"""  # 模块文档字符串，说明该文件负责物流相关的查询和服务

from __future__ import annotations  # 启用延迟注解，避免循环引用问题

from app.agents.base_agent import run_tool_agent  # 导入工具型智能体的执行函数
from app.tools.logistics_tools import (  # 导入物流相关的工具函数
    file_complaint,  # 提交物流投诉工具
    get_complaint_reasons,  # 获取投诉原因列表工具
    list_carriers,  # 列出快递公司工具
    query_logistics,  # 查询物流信息工具
)

# 系统提示词，指导LLM如何处理物流查询
SYSTEM_PROMPT = """你是电商智能客服的物流服务专家。
能处理：查询物流信息、快递公司列表、物流投诉等。

当前用户ID: {user_id}
调用工具时自动使用该用户ID，不要向用户索取。
用中文回复。"""

_TOOLS = [query_logistics, list_carriers, get_complaint_reasons, file_complaint]  # 定义物流智能体可用的工具列表


async def process(state: dict) -> dict:  # 异步处理物流相关查询的函数
    """处理物流相关查询。"""  # 函数文档字符串
    user_id = state.get("user_id", "")  # 从状态中获取用户ID，如果不存在则使用空字符串
    prompt = SYSTEM_PROMPT.format(user_id=user_id)  # 格式化系统提示，插入当前用户ID
    return await run_tool_agent(state, prompt, _TOOLS, user_id)  # 调用工具型智能体处理物流查询