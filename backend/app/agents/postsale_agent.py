"""售后服务智能体。"""  # 模块文档字符串，说明该文件负责售后相关的服务和处理

from __future__ import annotations  # 启用延迟注解，避免循环引用问题

from app.agents.base_agent import run_tool_agent  # 导入工具型智能体的执行函数
from app.tools.postsale_tools import (  # 导入售后相关的工具函数
    commit_postsale,  # 提交售后申请工具
    get_postsale_reasons,  # 获取售后原因列表工具
    select_eligible_items,  # 选择符合条件的订单项工具
)

# 系统提示词，指导LLM如何处理售后查询
SYSTEM_PROMPT = """你是电商智能客服的售后服务专家。
能处理：退款、退货、换货等售后申请。

当前用户ID: {user_id}
调用工具时自动使用该用户ID，不要向用户索取。
用中文回复。"""

_TOOLS = [select_eligible_items, get_postsale_reasons, commit_postsale]  # 定义售后智能体可用的工具列表


async def process(state: dict) -> dict:  # 异步处理售后相关查询的函数
    """处理售后相关查询。"""  # 函数文档字符串
    user_id = state.get("user_id", "")  # 从状态中获取用户ID，如果不存在则使用空字符串
    prompt = SYSTEM_PROMPT.format(user_id=user_id)  # 格式化系统提示，插入当前用户ID
    return await run_tool_agent(state, prompt, _TOOLS, user_id)  # 调用工具型智能体处理售后查询