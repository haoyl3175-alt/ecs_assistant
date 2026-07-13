"""混合检索器：向量检索 + BM25 关键词检索 + RRF 融合 + 可选 Reranker 精排。"""  # 模块级文档字符串

from __future__ import annotations  # 启用延迟注解求值

import hashlib  # 导入哈希模块，用于文档去重
import logging  # 导入日志模块
from collections.abc import Callable  # 导入Callable类型（当前未直接使用）
from typing import Any  # 导入Any类型

import jieba  # 导入jieba中文分词库
from langchain_core.documents import Document  # 导入LangChain的Document类
from langchain_community.retrievers import BM25Retriever  # 导入BM25检索器

from app.database.milvus_client import embed_text, search_faq as milvus_search  # 导入Milvus客户端的文本向量化和搜索函数

logger = logging.getLogger(__name__)  # 创建当前模块的日志记录器

# ── 全局 BM25 Retriever（由 load_bm25_index 初始化） ──
_bm25_retriever: BM25Retriever | None = None  # 全局BM25检索器实例，初始为None
_all_chunks: list[Document] = []  # 全局存储所有文档块


# ── jieba 分词预处理 ──

def jieba_process(text: str) -> list[str]:  # 定义中文分词预处理函数
    """中文分词，供 BM25Retriever 使用。"""  # 函数文档字符串
    return jieba.lcut(text)  # 使用jieba精确模式进行中文分词


# ── BM25 索引管理 ──

def load_bm25_index(chunks: list[Document]):  # 定义加载BM25索引的函数
    """从 chunk 列表构建 BM25 关键词检索器。"""  # 函数文档字符串
    global _bm25_retriever, _all_chunks  # 声明使用全局变量
    _all_chunks = chunks  # 将文档块列表存储到全局变量
    _bm25_retriever = BM25Retriever.from_documents(  # 从文档列表构建BM25检索器
        chunks,  # 输入的文档块列表
        preprocess_func=jieba_process,  # 指定jieba分词作为预处理函数
    )
    _bm25_retriever.k = 5  # 设置默认返回前5个结果
    logger.info("BM25 索引已加载: %d 个文档", len(chunks))  # 记录加载完成日志


def get_bm25_retriever(k: int = 5) -> BM25Retriever | None:  # 定义获取BM25检索器的函数
    """获取全局 BM25 Retriever 实例。"""  # 函数文档字符串
    if _bm25_retriever is None:  # 如果BM25检索器未初始化
        logger.warning("BM25 索引未初始化，请先调用 load_bm25_index()")  # 记录警告日志
        return None  # 返回None
    _bm25_retriever.k = k  # 设置返回结果数量
    return _bm25_retriever  # 返回BM25检索器实例


# ── 向量检索 ──

def vector_retrieve(query: str, top_k: int = 5) -> list[Document]:  # 定义向量检索函数
    """基于 Milvus 的向量检索。"""  # 函数文档字符串
    emb = embed_text(query)  # 将查询文本转换为向量
    results = milvus_search(emb, top_k=top_k)  # 在Milvus中执行向量相似度搜索
    documents = []  # 初始化文档列表
    for r in results:  # 遍历搜索结果
        doc = Document(  # 构造LangChain Document对象
            page_content=r["text"],  # 文档文本内容
            metadata={  # 元数据字典
                "doc_id": r.get("doc_id", ""),  # 文档ID，默认空字符串
                "category": r.get("category", ""),  # 文档分类，默认空字符串
                "score": r.get("score", 0.0),  # 相似度分数，默认0.0
            },
        )
        documents.append(doc)  # 将文档添加到结果列表
    return documents  # 返回文档列表


# ── 去重工具 ──

def get_unique_docs(docs: list[list[Document]]) -> list[Document]:  # 定义多路召回结果去重函数
    """多路召回结果去重（基于内容哈希）。"""  # 函数文档字符串
    seen: set[str] = set()  # 已见过的内容哈希集合
    unique: list[Document] = []  # 去重后的文档列表
    for sublist in docs:  # 遍历每路召回结果
        for doc in sublist:  # 遍历每路中的每个文档
            key = hashlib.sha256(doc.page_content.encode("utf-8")).hexdigest()  # 计算文档内容的SHA256哈希
            if key not in seen:  # 如果该内容未出现过
                seen.add(key)  # 将哈希加入已见集合
                unique.append(doc)  # 将文档加入去重列表
    return unique  # 返回去重后的文档列表


# ── RRF（Reciprocal Rank Fusion）融合排序 ──

def reciprocal_rank_fusion(  # 定义RRF融合排序函数
    docs: list[list[Document]],  # 多路召回结果列表
    k: int = 60,  # RRF常数，默认60
    docs_return_num: int = 5,  # 返回的top-N数量，默认5
) -> list[Document]:  # 返回排序后的Document列表
    """对多路召回结果进行 RRF 融合排序。

    Args:
        docs: 多路召回结果列表，每路是一个 Document 列表
        k: RRF 常数（默认 60）
        docs_return_num: 返回的 top-N 数量

    Returns:
        融合排序后的 Document 列表
    """  # 函数文档字符串，说明参数和返回值
    fused_scores: dict[str, float] = {}  # 融合分数字典，键为内容哈希
    unique_docs_by_content: dict[str, Document] = {}  # 内容哈希到文档的映射

    for docs_list in docs:  # 遍历每路召回结果
        for rank, doc in enumerate(docs_list):  # 遍历每个文档及其排名
            key = hashlib.sha256(doc.page_content.encode("utf-8")).hexdigest()  # 计算内容哈希
            unique_docs_by_content[key] = doc  # 存储文档到映射中
            fused_scores[key] = fused_scores.get(key, 0.0) + 1.0 / (rank + k)  # 累加RRF分数：1/(rank+k)

    # 按融合分数降序排列
    sorted_hashes = sorted(  # 对融合分数进行降序排序
        fused_scores.items(),  # 要排序的项
        key=lambda x: x[1],  # 按分数排序
        reverse=True,  # 降序
    )

    ranked_docs = [unique_docs_by_content[key] for key, _ in sorted_hashes]  # 按排序顺序提取文档
    return ranked_docs[:docs_return_num]  # 返回前N个文档


# ── Reranker（可选，需安装 FlagEmbedding） ──

_reranker_model: Any = None  # 全局Reranker模型实例，初始为None


def _get_reranker():  # 定义懒加载Reranker模型的函数
    """懒加载 Reranker 模型。"""  # 函数文档字符串
    global _reranker_model  # 声明使用全局变量
    if _reranker_model is not None:  # 如果模型已加载
        return _reranker_model  # 直接返回已有实例
    try:  # 尝试导入和加载模型
        from FlagEmbedding import FlagReranker  # 导入FlagEmbedding的Reranker类
        _reranker_model = FlagReranker()  # 创建Reranker实例
        logger.info("Reranker 模型已加载")  # 记录加载成功日志
        return _reranker_model  # 返回模型实例
    except ImportError:  # 如果FlagEmbedding未安装
        logger.warning("FlagEmbedding 未安装，跳过 Reranker 精排")  # 记录警告日志
        return None  # 返回None
    except Exception as e:  # 捕获其他异常
        logger.warning("Reranker 模型加载失败: %s，跳过精排", e)  # 记录错误日志
        return None  # 返回None


def rerank_docs(query: str, docs: list[Document], top_k: int = 5) -> list[Document]:  # 定义Reranker精排函数
    """使用 Cross-Encoder Reranker 对检索结果进行精排。

    如果 Reranker 模型不可用，直接返回原始结果的前 top_k 个。
    """  # 函数文档字符串，说明降级策略
    reranker = _get_reranker()  # 获取Reranker模型
    if reranker is None:  # 如果模型不可用
        return docs[:top_k]  # 返回原始结果的前top_k个

    pairs = [[query, doc.page_content] for doc in docs]  # 构建查询-文档配对列表
    try:  # 尝试执行精排
        scores = reranker.compute_score(pairs, normalize=True)  # 计算精排分数
    except Exception as e:  # 捕获异常
        logger.warning("Reranker 评分失败: %s，返回原始排序", e)  # 记录警告日志
        return docs[:top_k]  # 降级返回原始排序

    scored = list(zip(docs, scores))  # 将文档与分数配对
    scored.sort(key=lambda x: x[1], reverse=True)  # 按分数降序排序
    logger.debug("Reranker 排序后 top-5 scores: %s", [s for _, s in scored[:5]])  # 记录调试日志
    return [doc for doc, _ in scored[:top_k]]  # 返回精排后的前top_k个文档


# ── 统一检索入口 ──

def hybrid_retrieve(  # 定义混合检索的统一入口函数
    query: str,  # 用户查询字符串
    top_k: int = 5,  # 最终返回的文档数量
    use_bm25: bool = True,  # 是否启用BM25关键词检索
) -> list[Document]:  # 返回检索到的Document列表
    """混合检索：向量 + BM25 + RRF 融合。

    Args:
        query: 用户查询
        top_k: 最终返回的文档数量
        use_bm25: 是否启用 BM25 关键词检索

    Returns:
        检索到的 Document 列表
    """  # 函数文档字符串
    all_results: list[list[Document]] = []  # 初始化所有检索结果列表

    # 1. 向量检索
    vector_docs = vector_retrieve(query, top_k=top_k * 2)  # 执行向量检索，多召回一些
    if vector_docs:  # 如果有向量检索结果
        all_results.append(vector_docs)  # 添加到总结果

    # 2. BM25 关键词检索
    if use_bm25:  # 如果启用了BM25
        bm25 = get_bm25_retriever(k=top_k * 2)  # 获取BM25检索器
        if bm25:  # 如果检索器可用
            keyword_docs = bm25.invoke(query)  # 执行BM25关键词检索
            if keyword_docs:  # 如果有BM25检索结果
                all_results.append(keyword_docs)  # 添加到总结果

    if not all_results:  # 如果没有任何检索结果
        return []  # 返回空列表

    # 3. RRF 融合排序
    return reciprocal_rank_fusion(all_results, docs_return_num=top_k)  # 执行RRF融合排序并返回top_k结果


def retrieve_with_rerank(  # 定义带Reranker精排的检索函数
    query: str,  # 用户查询字符串
    top_k: int = 5,  # 最终返回的文档数量
    use_bm25: bool = True,  # 是否启用BM25关键词检索
    use_reranker: bool = True,  # 是否启用Reranker精排
) -> list[Document]:  # 返回精排后的Document列表
    """检索 + Reranker 精排（完整流程）。

    Args:
        query: 用户查询
        top_k: 最终返回的文档数量
        use_bm25: 是否启用 BM25 关键词检索
        use_reranker: 是否启用 Reranker 精排

    Returns:
        精排后的 Document 列表
    """  # 函数文档字符串
    # 先 RRF 召回更多候选（top_k * 2）
    docs = hybrid_retrieve(query, top_k=top_k * 2, use_bm25=use_bm25)  # 执行混合检索，多召回

    if not docs:  # 如果没有检索结果
        return []  # 返回空列表

    # Reranker 精排
    if use_reranker:  # 如果启用了Reranker
        docs = rerank_docs(query, docs, top_k=top_k)  # 执行精排

    return docs[:top_k]  # 返回前top_k个精排结果
