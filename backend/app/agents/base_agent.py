"""工具型智能体统一基类：绑定工具集执行。"""  # 模块文档字符串，说明该文件提供工具型智能体的通用执行流程

from __future__ import annotations  # 启用延迟注解，避免循环引用问题

from langchain_core.messages import SystemMessage  # 导入系统消息类型，用于构建智能体消息
from langchain_openai import ChatOpenAI  # 导入ChatOpenAI类，用于调用OpenAI兼容的LLM

from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL  # 导入LLM配置参数


def get_agent_llm(streaming: bool = False):  # 获取智能体LLM实例的函数
    """获取智能体LLM实例。"""  # 函数文档字符串
    return ChatOpenAI(  # 创建ChatOpenAI实例
        model=LLM_MODEL,  # 使用配置中的模型名称
        api_key=LLM_API_KEY,  # API密钥
        base_url=LLM_BASE_URL,  # API基础URL
        temperature=0.3,  # 温度参数，平衡创造性和稳定性
        streaming=streaming,  # 是否启用流式输出
    )


async def run_tool_agent(state: dict, system_prompt: str, tools: list, user_id: str) -> dict:  # 异步执行工具型智能体的标准流程
    """执行工具型智能体的标准流程：LLM 决定工具 → 执行 → 生成回复。"""  # 函数文档字符串
    messages = state["messages"]  # 从状态中获取消息历史列表

    agent_messages = [  # 构建智能体消息列表
        SystemMessage(content=system_prompt),  # 添加系统提示消息
        *messages[-10:],  # 添加最近的10条消息作为上下文（避免上下文过长）
    ]

    llm = get_agent_llm(streaming=False).bind_tools(tools)  # 创建绑定工具的LLM实例
    ai_msg = await llm.ainvoke(agent_messages)  # 调用LLM获取响应（可能包含工具调用）

    if ai_msg.tool_calls:  # 如果LLM响应包含工具调用
        tool_map = {t.name: t for t in tools}  # 创建工具名称到工具实例的映射
        from langchain_core.messages import ToolMessage  # 导入工具消息类型
        tool_results = []  # 存储工具执行结果的列表
        for tc in ai_msg.tool_calls:  # 遍历每个工具调用
            fn_name = tc["name"]  # 获取工具名称
            fn_args = tc["args"]  # 获取工具参数
            tool = tool_map.get(fn_name)  # 查找对应的工具实例
            if tool:  # 如果工具存在
                try:  # 尝试执行工具
                    import asyncio  # 导入异步模块
                    output = await asyncio.to_thread(tool.invoke, fn_args)  # 使用线程池异步执行工具（避免阻塞事件循环）
                except Exception as e:  # 如果工具执行出错
                    output = f"工具执行出错: {e}"  # 记录错误信息
            else:  # 如果工具不存在
                output = f"未知工具: {fn_name}"  # 记录未知工具错误
            tool_results.append(ToolMessage(content=str(output), tool_call_id=tc["id"]))  # 创建工具消息并添加到结果列表

        agent_messages.extend([ai_msg, *tool_results])  # 将AI消息和工具结果添加到消息列表
        final_llm = get_agent_llm(streaming=False)  # 创建新的LLM实例（不绑定工具）
        response = await final_llm.ainvoke(agent_messages)  # 使用工具结果再次调用LLM生成最终回复
    else:  # 如果没有工具调用
        response = ai_msg  # 直接使用LLM响应作为最终回复

    return {"messages": [response], "next_agent": None}  # 返回最终响应，不设置下一个智能体（流程结束）