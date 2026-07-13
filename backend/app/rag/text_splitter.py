"""文本分块器：按章节/主题感知方式切分知识库文档。"""  # 模块级文档字符串

from __future__ import annotations  # 启用延迟注解求值

import hashlib  # 导入哈希模块，用于生成文档内容的唯一标识
import logging  # 导入日志模块
from typing import Any  # 导入 Any 类型（当前未直接使用）

from langchain_core.documents import Document  # 导入 LangChain 的 Document 类

from app.rag.document_loader import KnowledgeDoc  # 导入自定义的知识库文档类

logger = logging.getLogger(__name__)  # 创建当前模块的日志记录器

# 每个 chunk 的最大字符数（中文字符）
_CHUNK_MAX_CHARS = 500  # 设置每个文本块的最大字符数为500
# 相邻 chunk 之间的重叠字符数
_CHUNK_OVERLAP = 50  # 设置相邻文本块之间的重叠字符数为50


def split_by_chapters(  # 定义按章节拆分文档的函数
    doc: KnowledgeDoc,  # 输入的知识库文档对象
    chunk_max_chars: int = _CHUNK_MAX_CHARS,  # 最大字符数参数，默认500
    chunk_overlap: int = _CHUNK_OVERLAP,  # 重叠字符数参数，默认50
) -> list[Document]:  # 返回 LangChain Document 列表
    """按章节将文档拆分为 LangChain Document 列表。

    策略:
      1. 以章节（Heading）为基本单位
      2. 若某章节内容超过 chunk_max_chars，按段落进一步拆分
      3. 相邻 chunk 间带 overlap 字符
    """  # 函数文档字符串，说明拆分策略
    chunks: list[Document] = []  # 初始化分块结果列表

    for chapter in doc.chapters:  # 遍历文档的每个章节
        heading = chapter["heading"]  # 获取章节标题
        content = chapter["content"]  # 获取章节内容
        category = doc.category  # 获取文档分类
        title = doc.title  # 获取文档标题

        if len(content) <= chunk_max_chars:  # 如果章节内容不超过最大字符数
            # 章节较短，整章作为一个 chunk
            page_content = f"## {heading}\n\n{content}" if heading != "概述" else content  # 构建块文本（概述章节不加标题）
            chunks.append(_make_doc(page_content, category, title, heading))  # 创建 Document 并添加到结果列表
        else:  # 章节内容较长，需要进一步拆分
            # 长章节：按段落切分
            paragraphs = [p.strip() for p in content.split("\n") if p.strip()]  # 按换行符分割并过滤空段落
            buffer = ""  # 初始化缓冲区，用于累积段落
            for para in paragraphs:  # 遍历每个段落
                if len(buffer) + len(para) + 1 > chunk_max_chars and buffer:  # 如果缓冲区加上当前段落超过最大字符数且缓冲区非空
                    page_content = _build_page_content(heading, buffer)  # 构建块文本
                    chunks.append(_make_doc(page_content, category, title, heading))  # 创建 Document 并添加到结果
                    # overlap: 保留末尾部分
                    overlap_len = min(chunk_overlap, len(buffer))  # 计算重叠长度（取较小值）
                    buffer = buffer[-overlap_len:] + "\n" + para  # 保留缓冲区末尾部分并与当前段落拼接
                else:  # 缓冲区还能容纳当前段落
                    buffer = (buffer + "\n" + para).strip()  # 将当前段落追加到缓冲区
            if buffer:  # 处理最后一个缓冲区内容
                page_content = _build_page_content(heading, buffer)  # 构建块文本
                chunks.append(_make_doc(page_content, category, title, heading))  # 创建 Document 并添加到结果

    return chunks  # 返回所有分块结果


def _make_doc(page_content: str, category: str, title: str, heading: str) -> Document:  # 定义创建带元数据 Document 的内部函数
    """创建带元数据的 Document。"""  # 函数文档字符串
    doc_id = hashlib.sha256(page_content.encode("utf-8")).hexdigest()[:16]  # 对块内容生成SHA256哈希作为唯一ID
    return Document(  # 返回新的 LangChain Document 对象
        page_content=page_content,  # 文档正文内容
        metadata={  # 元数据字典
            "doc_id": doc_id,  # 文档唯一标识
            "category": category,  # 文档分类
            "title": title,  # 文档标题
            "heading": heading,  # 章节标题
        },
    )


def _build_page_content(heading: str, content: str) -> str:  # 定义构建块文本的内部函数
    """构建最终 chunk 文本。"""  # 函数文档字符串
    return f"## {heading}\n\n{content}" if heading != "概述" else content  # 概述章节不加标题前缀，其他章节加标题


def split_documents(  # 定义批量拆分文档的函数
    docs: list[KnowledgeDoc],  # 输入的知识库文档列表
    chunk_max_chars: int = _CHUNK_MAX_CHARS,  # 最大字符数参数
    chunk_overlap: int = _CHUNK_OVERLAP,  # 重叠字符数参数
) -> list[Document]:  # 返回 LangChain Document 列表
    """将 KnowledgeDoc 列表全部分块为 LangChain Document 列表。"""  # 函数文档字符串
    chunks: list[Document] = []  # 初始化分块结果列表
    for doc in docs:  # 遍历每个知识库文档
        chunks.extend(split_by_chapters(doc, chunk_max_chars, chunk_overlap))  # 按章节拆分并扩展到结果列表
    logger.info("分块完成: %d 份文档 → %d 个 chunk", len(docs), len(chunks))  # 记录分块结果日志
    return chunks  # 返回所有分块结果
