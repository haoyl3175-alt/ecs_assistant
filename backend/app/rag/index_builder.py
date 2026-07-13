"""索引构建器：解析知识库文档 → 分块 → 向量化 → 写入 Milvus。

支持 CLI 调用:  python -m app.rag.index_builder
"""  # 模块级文档字符串，说明功能和CLI用法

from __future__ import annotations  # 启用延迟注解求值

import argparse  # 导入命令行参数解析模块
import logging  # 导入日志模块
import sys  # 导入系统模块，用于退出程序
from pathlib import Path  # 导入路径操作类

from app.database.milvus_client import (  # 从Milvus客户端模块导入所需函数
    embed_texts,  # 批量文本向量化函数
    get_collection,  # 获取Milvus集合函数
    init_collection,  # 初始化Milvus集合函数
    insert_documents,  # 向Milvus插入文档函数
)
from app.rag.document_loader import load_knowledge_docs  # 导入知识库文档加载函数
from app.rag.text_splitter import split_documents  # 导入文档分块函数

logging.basicConfig(  # 配置全局日志格式
    level=logging.INFO,  # 设置日志级别为INFO
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",  # 设置日志格式：时间 级别 名称: 消息
)
logger = logging.getLogger("rag.index_builder")  # 创建当前模块的日志记录器


def build_index(recreate: bool = False) -> int:  # 定义构建索引的函数
    """构建 FAQ 知识库索引。

    流程:
      1. 初始化/重建 Milvus 集合
      2. 加载 knowledge_base/ 下的 .docx 文件
      3. 分块
      4. 批量向量化
      5. 写入 Milvus

    Returns:
        写入的 chunk 数量
    """  # 函数文档字符串，详细说明构建流程
    # 1. 初始化集合
    logger.info("初始化 Milvus 集合（recreate=%s）...", recreate)  # 记录初始化日志
    init_collection(recreate=recreate)  # 调用Milvus客户端初始化/重建集合

    # 2. 加载文档
    logger.info("加载知识库文档...")  # 记录加载文档日志
    docs = load_knowledge_docs()  # 加载所有知识库文档
    if not docs:  # 如果没有文档
        logger.warning("没有知识库文档可加载")  # 记录警告日志
        return 0  # 返回0表示未写入任何数据

    # 3. 分块
    logger.info("文档分块...")  # 记录分块日志
    chunks = split_documents(docs)  # 对所有文档进行分块处理
    if not chunks:  # 如果分块结果为空
        logger.warning("分块结果为空")  # 记录警告日志
        return 0  # 返回0

    logger.info("共 %d 个 chunk", len(chunks))  # 记录分块数量

    # 4. 批量向量化
    texts = [chunk.page_content for chunk in chunks]  # 提取所有块的文本内容
    logger.info("批量生成 Embedding（%d 条）...", len(texts))  # 记录向量化日志
    embeddings = embed_texts(texts)  # 批量生成文本的向量嵌入

    # 5. 写入 Milvus
    docs_to_insert = [  # 构建要插入Milvus的文档列表
        {
            "doc_id": chunk.metadata["doc_id"],  # 文档唯一标识
            "text": chunk.page_content,  # 文档文本内容
            "category": chunk.metadata["category"],  # 文档分类
        }
        for chunk in chunks  # 遍历所有分块
    ]
    logger.info("写入 Milvus...")  # 记录写入日志
    insert_documents(docs_to_insert, embeddings)  # 将文档和向量批量写入Milvus

    logger.info("索引构建完成！共写入 %d 个 chunk", len(chunks))  # 记录完成日志
    return len(chunks)  # 返回写入的chunk数量


def rebuild_index() -> int:  # 定义重建索引的函数
    """重建索引（删除旧集合后重新构建）。"""  # 函数文档字符串
    return build_index(recreate=True)  # 调用build_index并指定recreate=True


def main():  # 定义CLI入口主函数
    """CLI 入口。"""  # 函数文档字符串
    parser = argparse.ArgumentParser(description="FAQ 知识库索引构建工具")  # 创建命令行参数解析器
    parser.add_argument(  # 添加--rebuild参数
        "--rebuild",  # 参数名
        action="store_true",  # 布尔开关类型
        help="重建索引（删除旧数据后重新构建）",  # 帮助说明
    )
    args = parser.parse_args()  # 解析命令行参数

    count = build_index(recreate=args.rebuild)  # 根据参数构建或重建索引
    if count:  # 如果写入了数据
        print(f"✅ 索引构建成功，共 {count} 个 chunk")  # 打印成功信息
    else:  # 如果没有写入数据
        print("⚠️  索引构建完成，但无数据写入（请检查 knowledge_base/ 目录）")  # 打印警告信息
        sys.exit(1)  # 以错误码退出


if __name__ == "__main__":  # 如果直接运行此脚本（而非被导入）
    main()  # 调用主函数
