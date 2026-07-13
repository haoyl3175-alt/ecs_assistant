"""FAQ 工具：基于 RAG 管线的智能问答（向量检索 + BM25 + RRF 融合）。"""  # 模块文档字符串，描述本文件的功能：FAQ智能问答工具

from __future__ import annotations  # 启用延迟注解评估，允许使用未来类型的注解语法

import logging  # 导入日志模块

from langchain_core.tools import tool  # 导入 LangChain 的 tool 装饰器，将函数注册为工具

from app.rag.chain import answer_with_rag  # 导入 RAG 管线回答函数

logger = logging.getLogger(__name__)  # 获取当前模块的日志记录器


@tool  # 将函数注册为 LangChain 工具
def search_faq(query: str) -> str:  # FAQ搜索工具，接收用户问题，返回基于RAG的回答
    """搜索 FAQ 知识库，回答平台政策、退换货规则、常见问题（基于 RAG 混合检索）。

    使用向量检索 + BM25 关键词检索 + RRF 融合排序，查找最相关的政策条款后生成回答。

    Args:
        query: 用户的FAQ相关问题
    """
    # 调用 RAG 管线进行混合检索（向量 + BM25 + 多查询改写）
    try:
        return answer_with_rag(  # 调用 RAG 管线函数
            query=query,  # 传入用户问题
            history=None,  # 无历史对话
            use_bm25=True,  # 启用 BM25 关键词检索
            use_reranker=False,  # 关闭重排序器
            use_multi_query=True,  # 启用多查询改写
            use_rephrase=False,  # 关闭问题改写
        )
    except Exception as e:  # 捕获 RAG 管线异常
        logger.warning("FAQ 检索失败: %s", e)  # 记录警告日志
        return "FAQ知识库暂不可用，请稍后再试"  # 返回服务不可用提示


@tool  # 将函数注册为 LangChain 工具
def search_faq_milvus(query: str) -> str:  # Milvus向量搜索工具，接收用户问题，返回基于向量检索的回答
    """从 Milvus 向量数据库搜索 FAQ 知识库，回答平台政策、退换货规则等。

    基于向量相似度检索相关政策信息，并生成回答。
    适合需要精确匹配政策条款的查询。

    Args:
        query: 用户的FAQ相关问题
    """
    # 调用 RAG 管线进行纯向量检索（关闭 BM25 和多查询）
    try:
        return answer_with_rag(  # 调用 RAG 管线函数
            query=query,  # 传入用户问题
            history=None,  # 无历史对话
            use_bm25=False,  # 关闭 BM25 关键词检索（仅使用向量检索）
            use_reranker=False,  # 关闭重排序器
            use_multi_query=False,  # 关闭多查询改写
            use_rephrase=False,  # 关闭问题改写
        )
    except Exception as e:  # 捕获 RAG 管线异常
        logger.warning("Milvus FAQ 检索失败: %s", e)  # 记录警告日志
        return "FAQ查询暂时不可用，请稍后再试"  # 返回服务不可用提示
