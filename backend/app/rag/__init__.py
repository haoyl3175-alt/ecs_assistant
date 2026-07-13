"""
RAG 知识库工具包 —— 文档加载、分块、索引构建与混合检索。

提供完整的 RAG 管线：
  1. 解析 knowledge_base/ 下的 .docx 政策文档
  2. 按章节/条款进行主题感知分块
  3. 向量化后写入 Milvus
  4. 混合检索（向量 + BM25 关键词）+ RRF 融合 + 可选 Reranker 精排
  5. 查询重写 + 多查询扩展
"""

from __future__ import annotations

from app.rag.document_loader import load_knowledge_docs, get_knowledge_base_files
from app.rag.text_splitter import split_documents
from app.rag.index_builder import build_index, rebuild_index
from app.rag.retriever import (
    hybrid_retrieve,
    retrieve_with_rerank,
    get_bm25_retriever,
)
from app.rag.chain import (
    answer_with_rag,
    answer_with_rag_stream,
)

__all__ = [
    "load_knowledge_docs",
    "get_knowledge_base_files",
    "split_documents",
    "build_index",
    "rebuild_index",
    "hybrid_retrieve",
    "retrieve_with_rerank",
    "get_bm25_retriever",
    "answer_with_rag",
    "answer_with_rag_stream",
]