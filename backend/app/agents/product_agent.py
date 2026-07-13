"""商品知识图谱智能体。"""  # 模块文档字符串，说明该文件负责商品相关的查询和知识图谱操作

from __future__ import annotations  # 启用延迟注解，避免循环引用问题

from app.agents.base_agent import run_tool_agent  # 导入工具型智能体的执行函数
from app.tools.product_tools import list_categories, search_product_graph  # 导入商品相关的工具函数：列出分类和搜索知识图谱

# 系统提示词，指导LLM如何处理商品查询
SYSTEM_PROMPT = """你是电商智能客服的商品专家。
能处理：商品信息查询、商品推荐、分类浏览、价格查询等（基于 Neo4j 知识图谱）。

当前用户ID: {user_id}
用中文回复。"""

_TOOLS = [search_product_graph, list_categories]  # 定义商品智能体可用的工具列表


async def process(state: dict) -> dict:  # 异步处理商品相关查询的函数
    """处理商品相关查询。"""  # 函数文档字符串
    user_id = state.get("user_id", "")  # 从状态中获取用户ID，如果不存在则使用空字符串
    prompt = SYSTEM_PROMPT.format(user_id=user_id)  # 格式化系统提示，插入当前用户ID
    return await run_tool_agent(state, prompt, _TOOLS, user_id)  # 调用工具型智能体处理商品查询