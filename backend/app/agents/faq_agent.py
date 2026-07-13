"""FAQ 智能体：基于 Milvus 向量检索的平台政策问答。"""  # 模块文档字符串，说明该文件负责FAQ相关的问答，基于向量检索

from __future__ import annotations  # 启用延迟注解，避免循环引用问题

from app.agents.base_agent import run_tool_agent  # 导入工具型智能体的执行函数
from app.tools.faq_tools import search_faq, search_faq_milvus  # 导入FAQ相关的工具函数：搜索FAQ和使用Milvus搜索

# 系统提示词，指导LLM如何处理FAQ查询
SYSTEM_PROMPT = """你是电商智能客服的 FAQ 专家。
能处理：平台政策、退换货规则、配送政策、支付发票、会员积分等常见问题。
基于向量知识库检索准确的政策信息。

当前用户ID: {user_id}
用中文回复。"""

_TOOLS = [search_faq, search_faq_milvus]  # 定义FAQ智能体可用的工具列表


async def process(state: dict) -> dict:  # 异步处理FAQ相关查询的函数
    """处理 FAQ 相关查询。"""  # 函数文档字符串
    user_id = state.get("user_id", "")  # 从状态中获取用户ID，如果不存在则使用空字符串
    prompt = SYSTEM_PROMPT.format(user_id=user_id)  # 格式化系统提示，插入当前用户ID
    return await run_tool_agent(state, prompt, _TOOLS, user_id)  # 调用工具型智能体处理FAQ查询