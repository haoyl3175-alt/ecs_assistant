"""RAG 答案生成链：查询重写 → 多查询扩展 → 混合检索 → RRF 融合 → Reranker → LLM 生成。"""  # 模块级文档字符串

from __future__ import annotations  # 启用延迟注解求值

import json  # 导入JSON模块（当前未直接使用）
import logging  # 导入日志模块
from collections.abc import AsyncIterator, Iterator  # 导入异步/同步迭代器类型
from typing import Any  # 导入Any类型

from langchain_core.output_parsers import StrOutputParser  # 导入字符串输出解析器
from langchain_core.prompts import PromptTemplate  # 导入提示词模板类
from langchain_openai import ChatOpenAI  # 导入OpenAI聊天模型封装

from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL  # 从配置模块导入LLM相关参数
from app.rag.retriever import hybrid_retrieve, retrieve_with_rerank  # 导入检索函数

logger = logging.getLogger(__name__)  # 创建当前模块的日志记录器

# ── LLM 实例 ──

def _get_llm(temperature: float = 0.1):  # 定义获取LLM实例的工厂函数
    return ChatOpenAI(  # 返回ChatOpenAI实例
        model=LLM_MODEL,  # 使用配置的模型名称
        api_key=LLM_API_KEY,  # 使用配置的API密钥
        base_url=LLM_BASE_URL,  # 使用配置的API基础URL
        temperature=temperature,  # 设置温度参数
    )

llm = _get_llm()  # 创建默认LLM实例（温度0.1）

# ── Prompt 模板 ──

QA_PROMPT = PromptTemplate(  # 定义问答提示词模板
    input_variables=["query", "context", "history"],  # 模板变量列表
    template="""你是电商平台的智能客服专家，请基于检索到的平台政策信息回答用户问题。

注意事项：
1. 优先使用"背景资料"中的信息回答，引用相关政策条款
2. 如果背景资料不足以完全回答，结合自身知识补充，但要说明哪些是政策原文、哪些是补充建议
3. 回答要清晰准确、有礼貌，使用中文

历史消息：
{history}

背景资料：
{context}

用户问题：
{query}

回答：""",  # 模板内容，包含角色设定、注意事项和变量占位符
)

REPHRASE_PROMPT = PromptTemplate(  # 定义查询重写提示词模板
    input_variables=["query", "history"],  # 模板变量列表
    template="""你是一个电商客服助手。请根据历史对话消息，将用户的最新问题改写为一个独立、完整、具体的问句。
只需输出改写后的问题，不要任何额外文字。

历史消息：
{history}

用户最新问题：
{query}

改写后的问题：""",  # 模板内容
)

MULTI_QUERY_PROMPT = PromptTemplate.from_template(  # 定义多查询扩展提示词模板
    """你是一名AI语言模型助理。请从不同角度生成给定问题的3个不同版本，以克服基于距离的向量检索的局限性。
每个问题占一行，不要编号。

原始问题：
{query}"""  # 模板内容，要求生成3个不同角度的查询
)


# ── 格式化工具 ──

def format_history(history: list[dict] | None, max_rounds: int = 10) -> str:  # 定义历史消息格式化函数
    """将历史消息列表格式化为字符串。"""  # 函数文档字符串
    if not history:  # 如果历史消息为空
        return "（无历史消息）"  # 返回占位文本
    if len(history) > max_rounds * 2:  # 如果历史消息超过最大轮数（每轮2条）
        history = history[-max_rounds * 2 :]  # 只保留最近的轮数
    return "\n".join(  # 将历史消息格式化为字符串
        f"{'用户' if h['role'] == 'user' else '客服'}: {h['content']}"  # 格式：角色: 内容
        for h in history  # 遍历每条历史消息
    )


def format_docs(docs: list) -> str:  # 定义文档列表格式化函数
    """将 Document 列表格式化为字符串上下文。"""  # 函数文档字符串
    if not docs:  # 如果文档列表为空
        return "（未检索到相关政策信息）"  # 返回占位文本
    segments = []  # 初始化片段列表
    for i, doc in enumerate(docs, 1):  # 遍历文档列表（从1开始编号）
        cat = doc.metadata.get("category", "")  # 获取文档分类
        title = doc.metadata.get("title", "")  # 获取文档标题
        heading = doc.metadata.get("heading", "")  # 获取章节标题
        source_info = f"[{cat}] {title}" if title else cat  # 构建来源信息字符串
        if heading and heading != "概述":  # 如果有章节标题且不是"概述"
            source_info += f" - {heading}"  # 追加章节标题
        segments.append(f"【参考资料 {i}】{source_info}\n{doc.page_content}")  # 构建片段：编号 + 来源 + 内容
    return "\n\n".join(segments)  # 用双换行连接所有片段


def format_docs_str(docs: list) -> str:  # 定义文档内容简单拼接函数
    """直接将 Document 列表的内容拼接为字符串。"""  # 函数文档字符串
    return "\n".join(doc.page_content for doc in docs)  # 用换行连接所有文档内容


# ── 查询重写 ──

_rephrase_chain = (  # 构建查询重写链（同步）
    REPHRASE_PROMPT  # 使用查询重写提示词模板
    | _get_llm(temperature=0.1)  # 连接LLM（温度0.1，较确定性）
    | StrOutputParser()  # 连接字符串输出解析器
)


async def _arephrase_chain(inputs: dict) -> str:  # 定义异步查询重写函数
    """异步查询重写。"""  # 函数文档字符串
    result = await _rephrase_chain.ainvoke(inputs)  # 异步调用重写链
    logger.debug("重写后的问题: %s", result)  # 记录调试日志
    return result  # 返回重写后的问题


# ── 多查询扩展 ──

_multi_query_chain = (  # 构建多查询扩展链（同步）
    MULTI_QUERY_PROMPT  # 使用多查询扩展提示词模板
    | _get_llm(temperature=0.3)  # 连接LLM（温度0.3，略有创造性）
    | StrOutputParser()  # 连接字符串输出解析器
    | (lambda x: [q.strip() for q in x.split("\n") if q.strip()])  # 按行分割并过滤空行
)


async def _amulti_query_chain(query: str) -> list[str]:  # 定义异步多查询扩展函数
    """异步多查询扩展。"""  # 函数文档字符串
    queries = await _multi_query_chain.ainvoke({"query": query})  # 异步调用多查询扩展链
    logger.debug("扩展查询: %s", queries)  # 记录调试日志
    return queries  # 返回扩展后的查询列表


# ── 检索上下文 ──

async def _retrieve_context(  # 定义异步检索上下文函数
    query: str,  # 用户查询字符串
    use_bm25: bool = True,  # 是否启用BM25
    use_reranker: bool = False,  # 是否启用Reranker
    top_k: int = 5,  # 返回文档数量
) -> str:  # 返回格式化后的上下文字符串
    """检索 → 精排 → 格式化上下文。"""  # 函数文档字符串
    # 1. 向量检索 + BM25 + RRF 融合
    docs = hybrid_retrieve(query, top_k=top_k * 2, use_bm25=use_bm25)  # 执行混合检索
    if not docs:  # 如果没有检索结果
        return "（未检索到相关信息）"  # 返回占位文本

    # 2. Reranker 精排（可选，默认关闭除非显式开启）
    if use_reranker:  # 如果启用了Reranker
        docs = retrieve_with_rerank(  # 执行带精排的检索
            query, top_k=top_k, use_bm25=use_bm25, use_reranker=True  # 参数
        )

    # 3. 格式化
    return format_docs(docs[:top_k])  # 格式化前top_k个文档并返回


# ── 完整 RAG 答案生成（同步） ──

def answer_with_rag(  # 定义同步RAG答案生成函数
    query: str,  # 用户问题
    history: list[dict] | None = None,  # 对话历史
    use_bm25: bool = True,  # 是否启用BM25关键词检索
    use_reranker: bool = False,  # 是否启用Reranker精排
    use_multi_query: bool = True,  # 是否启用多查询扩展
    use_rephrase: bool = True,  # 是否启用查询重写
) -> str:  # 返回生成的答案文本
    """完整 RAG 流程：重写 → 多查询 → 检索 → 生成。

    Args:
        query: 用户问题
        history: 对话历史
        use_bm25: 是否启用 BM25 关键词检索
        use_reranker: 是否启用 Reranker 精排
        use_multi_query: 是否启用多查询扩展
        use_rephrase: 是否启用查询重写

    Returns:
        生成的答案文本
    """  # 函数文档字符串
    # 1. 查询重写
    current_query = query  # 初始化当前查询为原始查询
    if use_rephrase and history:  # 如果启用了重写且有历史消息
        try:  # 尝试执行重写
            current_query = _rephrase_chain.invoke({  # 调用重写链
                "query": query,  # 原始问题
                "history": format_history(history),  # 格式化的历史消息
            })
        except Exception as e:  # 捕获异常
            logger.warning("查询重写失败: %s，使用原始问题", e)  # 记录警告日志
            current_query = query  # 降级使用原始问题

    # 2. 多查询扩展
    search_queries = [current_query]  # 初始化搜索查询列表
    if use_multi_query:  # 如果启用了多查询扩展
        try:  # 尝试执行扩展
            expanded = _multi_query_chain.invoke({"query": current_query})  # 调用多查询扩展链
            if expanded:  # 如果有扩展结果
                search_queries = [current_query] + expanded  # 合并原始查询和扩展查询
        except Exception as e:  # 捕获异常
            logger.warning("多查询扩展失败: %s", e)  # 记录警告日志

    # 3. 混合检索
    all_docs: list = []  # 初始化所有检索文档列表
    seen_hashes: set[str] = set()  # 已见内容哈希集合（去重用）
    for q in search_queries:  # 遍历每个搜索查询
        docs = hybrid_retrieve(q, top_k=5, use_bm25=use_bm25)  # 执行混合检索
        for doc in docs:  # 遍历每个检索到的文档
            import hashlib  # 导入哈希模块
            h = hashlib.sha256(doc.page_content.encode()).hexdigest()  # 计算内容哈希
            if h not in seen_hashes:  # 如果内容未出现过
                seen_hashes.add(h)  # 标记为已见
                all_docs.append(doc)  # 添加到总文档列表

    # 4. Reranker 精排
    if use_reranker and all_docs:  # 如果启用了Reranker且有文档
        from app.rag.retriever import rerank_docs  # 导入精排函数
        all_docs = rerank_docs(current_query, all_docs, top_k=5)  # 执行精排

    # 5. 生成答案
    context = format_docs(all_docs[:5]) if all_docs else "（未检索到相关信息）"  # 格式化上下文
    chain = QA_PROMPT | _get_llm(temperature=0.3) | StrOutputParser()  # 构建答案生成链
    response = chain.invoke({  # 调用链生成答案
        "query": query,  # 原始用户问题
        "context": context,  # 检索到的上下文
        "history": format_history(history),  # 格式化的历史消息
    })
    return response  # 返回生成的答案


# ── 完整 RAG 答案生成（流式） ──

async def answer_with_rag_stream(  # 定义异步流式RAG答案生成函数
    query: str,  # 用户问题
    history: list[dict] | None = None,  # 对话历史
    use_bm25: bool = True,  # 是否启用BM25关键词检索
    use_reranker: bool = False,  # 是否启用Reranker精排
    use_multi_query: bool = True,  # 是否启用多查询扩展
    use_rephrase: bool = True,  # 是否启用查询重写
) -> AsyncIterator[str]:  # 返回异步字符串迭代器
    """流式 RAG 流程。逐 token 产出最终 LLM 回复的文本片段。

    参数同 answer_with_rag。检索阶段不流式（需要完整上下文），
    仅在 LLM 生成阶段逐 token 产出。
    """  # 函数文档字符串，说明流式特性
    # 1. 查询重写
    current_query = query  # 初始化当前查询为原始查询
    if use_rephrase and history:  # 如果启用了重写且有历史消息
        try:  # 尝试执行异步重写
            current_query = await _arephrase_chain({  # 异步调用重写函数
                "query": query,  # 原始问题
                "history": format_history(history),  # 格式化的历史消息
            })
        except Exception as e:  # 捕获异常
            logger.warning("查询重写失败: %s，使用原始问题", e)  # 记录警告日志
            current_query = query  # 降级使用原始问题

    # 2. 多查询扩展
    search_queries = [current_query]  # 初始化搜索查询列表
    if use_multi_query:  # 如果启用了多查询扩展
        try:  # 尝试执行异步扩展
            expanded = await _amulti_query_chain(current_query)  # 异步调用多查询扩展
            if expanded:  # 如果有扩展结果
                search_queries = [current_query] + expanded  # 合并原始查询和扩展查询
        except Exception as e:  # 捕获异常
            logger.warning("多查询扩展失败: %s", e)  # 记录警告日志

    # 3. 混合检索 + 去重
    all_docs: list = []  # 初始化所有检索文档列表
    seen_hashes: set[str] = set()  # 已见内容哈希集合
    for q in search_queries:  # 遍历每个搜索查询
        docs = hybrid_retrieve(q, top_k=5, use_bm25=use_bm25)  # 执行混合检索
        for doc in docs:  # 遍历每个文档
            import hashlib  # 导入哈希模块
            h = hashlib.sha256(doc.page_content.encode()).hexdigest()  # 计算内容哈希
            if h not in seen_hashes:  # 如果内容未出现过
                seen_hashes.add(h)  # 标记为已见
                all_docs.append(doc)  # 添加到总文档列表

    # 4. Reranker 精排
    if use_reranker and all_docs:  # 如果启用了Reranker且有文档
        from app.rag.retriever import rerank_docs  # 导入精排函数
        all_docs = rerank_docs(current_query, all_docs, top_k=5)  # 执行精排

    # 5. 流式生成
    context = format_docs(all_docs[:5]) if all_docs else "（未检索到相关信息）"  # 格式化上下文
    chain = QA_PROMPT | _get_llm(temperature=0.3) | StrOutputParser()  # 构建答案生成链
    async for chunk in chain.astream({  # 异步流式调用链
        "query": query,  # 原始用户问题
        "context": context,  # 检索到的上下文
        "history": format_history(history),  # 格式化的历史消息
    }):
        yield chunk  # 逐token产出文本片段
