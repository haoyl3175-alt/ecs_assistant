"""订单管理智能体。"""  # 模块文档字符串，说明该文件负责订单相关的查询和操作

from __future__ import annotations  # 启用延迟注解，避免循环引用问题

from app.agents.base_agent import run_tool_agent  # 导入工具型智能体的执行函数
from app.tools.order_tools import (  # 导入订单相关的工具函数
    cancel_order,  # 取消订单工具
    get_order_detail,  # 获取订单详情工具
    get_user_addresses,  # 获取用户收货地址工具
    modify_shipping_address,  # 修改收货地址工具
    query_orders,  # 查询订单列表工具
)

# 系统提示词，指导LLM如何处理订单查询
SYSTEM_PROMPT = """你是电商智能客服的订单管理专家。
能处理：查询订单、订单详情、修改收货地址、取消订单等操作。

当前用户ID: {user_id}
调用工具时自动使用该用户ID，不要向用户索取。
用中文回复。"""

_TOOLS = [query_orders, get_order_detail, get_user_addresses, modify_shipping_address, cancel_order]  # 定义订单智能体可用的工具列表


async def process(state: dict) -> dict:  # 异步处理订单相关查询的函数
    """处理订单相关查询。"""  # 函数文档字符串
    user_id = state.get("user_id", "")  # 从状态中获取用户ID，如果不存在则使用空字符串
    prompt = SYSTEM_PROMPT.format(user_id=user_id)  # 格式化系统提示，插入当前用户ID
    return await run_tool_agent(state, prompt, _TOOLS, user_id)  # 调用工具型智能体处理订单查询