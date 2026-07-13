"""Milvus 向量数据库客户端。"""

from __future__ import annotations  # 启用延迟注解求值

import logging  # 导入日志模块
from typing import Any  # 导入Any类型，用于通用字典值标注

from langchain_openai import OpenAIEmbeddings  # 导入LangChain的OpenAI兼容嵌入模型
from pymilvus import Collection, CollectionSchema, DataType, FieldSchema, connections, utility  # 导入Milvus客户端：集合、模式、数据类型、字段、连接管理

from app.config import (  # 导入Milvus和嵌入模型配置常量
    EMBEDDING_API_KEY,  # 嵌入模型API密钥
    EMBEDDING_BASE_URL,  # 嵌入模型API基础URL
    EMBEDDING_DIM,  # 嵌入向量维度
    EMBEDDING_MODEL,  # 嵌入模型名称
    MILVUS_HOST,  # Milvus服务器地址
    MILVUS_PORT,  # Milvus服务器端口
)

logger = logging.getLogger(__name__)  # 获取当前模块的日志记录器

# Milvus集合名称
_COLLECTION_NAME = "faq_knowledge"  # FAQ知识库集合的固定名称


def get_embedding_model() -> OpenAIEmbeddings:  # 获取嵌入模型实例的工厂函数
    """获取 OpenAI 兼容的 Embedding 模型实例。"""
    return OpenAIEmbeddings(  # 创建OpenAI嵌入模型实例
        model=EMBEDDING_MODEL,  # 嵌入模型名称
        base_url=EMBEDDING_BASE_URL,  # API基础URL
        api_key=EMBEDDING_API_KEY,  # API密钥
        chunk_size=10,  # 文本分块大小
        check_embedding_ctx_length=False,  # 不检查上下文长度限制
    )


def embed_text(text: str) -> list[float]:  # 单文本嵌入函数：将文本转为向量
    """将单个文本转为向量。"""
    model = get_embedding_model()  # 获取嵌入模型实例
    # 使用嵌入模型将文本转换为向量
    return model.embed_query(text)  # 调用embed_query方法生成查询向量


def embed_texts(texts: list[str]) -> list[list[float]]:  # 批量文本嵌入函数
    """批量将文本转为向量。"""
    model = get_embedding_model()  # 获取嵌入模型实例
    # 批量转换多个文本为向量
    return model.embed_documents(texts)  # 调用embed_documents方法批量生成向量


def _connect():  # 连接到Milvus服务器的内部函数
    """连接到 Milvus。"""
    try:
        # 连接到Milvus服务器
        connections.connect(host=MILVUS_HOST, port=MILVUS_PORT)  # 使用配置的主机和端口建立连接
    except Exception as e:  # 捕获连接异常
        logger.warning("Milvus 连接失败: %s", e)  # 记录连接失败警告


def init_collection(recreate: bool = False):  # 初始化Milvus集合的函数
    """初始化 FAQ 知识库集合。"""
    _connect()  # 先建立Milvus连接
    # 检查集合是否已存在
    if utility.has_collection(_COLLECTION_NAME):  # 检查集合是否存在
        if recreate:  # 需要重建模式
            # 如果需要重建，先删除旧集合
            utility.drop_collection(_COLLECTION_NAME)  # 删除现有集合
        else:
            # 集合已存在，直接返回
            return Collection(_COLLECTION_NAME)  # 返回已有集合对象

    # 定义集合字段
    fields = [  # Milvus集合的字段定义列表
        FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),  # 主键字段，自动生成ID
        FieldSchema(name="doc_id", dtype=DataType.VARCHAR, max_length=100),  # 文档ID字段，最大100字符
        FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=2000),  # 文本内容字段，最大2000字符
        FieldSchema(name="category", dtype=DataType.VARCHAR, max_length=100),  # 分类字段，最大100字符
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=EMBEDDING_DIM),  # 嵌入向量字段，指定维度
    ]
    # 创建集合模式
    schema = CollectionSchema(fields, description="FAQ 知识库")  # 用字段定义创建模式对象
    # 创建集合
    collection = Collection(_COLLECTION_NAME, schema)  # 创建Milvus集合
    # 定义索引参数（使用内积相似度，IVF_FLAT索引）
    index_params = {  # 索引构建参数字典
        "metric_type": "IP",  # 使用内积（Inner Product）作为相似度度量
        "index_type": "IVF_FLAT",  # 使用IVF_FLAT索引类型，平衡精度和速度
        "params": {"nlist": 128},  # 聚类中心数量为128
    }
    # 为嵌入字段创建索引
    collection.create_index("embedding", index_params)  # 在embedding字段上构建向量索引
    # 加载集合到内存
    collection.load()  # 将集合数据加载到Milvus内存中以支持搜索
    logger.info("Milvus 集合 %s 创建成功", _COLLECTION_NAME)  # 记录创建成功日志
    return collection  # 返回新创建的集合对象


def get_collection() -> Collection | None:  # 获取Milvus集合的函数
    """获取 FAQ 集合。"""
    try:
        _connect()  # 建立Milvus连接
        # 检查集合是否存在
        if not utility.has_collection(_COLLECTION_NAME):  # 集合不存在
            return None  # 返回None表示集合不存在
        # 获取集合对象
        collection = Collection(_COLLECTION_NAME)  # 获取已有集合对象
        # 加载集合到内存
        collection.load()  # 加载到内存以支持搜索操作
        return collection  # 返回集合对象
    except Exception as e:  # 捕获异常
        logger.warning("获取 Milvus 集合失败: %s", e)  # 记录警告日志
        return None  # 返回None表示获取失败


def search_faq(query_embedding: list[float], top_k: int = 5) -> list[dict[str, Any]]:  # FAQ向量搜索函数
    """在 Milvus 中搜索 FAQ 知识库。"""
    collection = get_collection()  # 获取FAQ集合
    if not collection:  # 集合不存在
        return []  # 返回空列表

    # 搜索参数：内积相似度，探测10个聚类中心
    search_params = {"metric_type": "IP", "params": {"nprobe": 10}}  # nprobe控制搜索精度与速度的权衡
    # 执行向量搜索
    results = collection.search(  # 调用Milvus向量搜索
        data=[query_embedding],  # 查询向量
        anns_field="embedding",  # 向量字段名
        param=search_params,  # 搜索参数
        limit=top_k,  # 返回前top_k个结果
        output_fields=["doc_id", "text", "category"],  # 返回的字段
    )

    # 解析搜索结果
    hits = []  # 初始化结果列表
    for hit in results[0]:  # 遍历第一个查询的匹配结果
        hits.append({  # 构造结果字典
            "doc_id": hit.entity.get("doc_id"),  # 获取文档ID
            "text": hit.entity.get("text"),  # 获取文本内容
            "category": hit.entity.get("category"),  # 获取分类
            "score": hit.score,  # 相似度分数
        })
    return hits  # 返回搜索结果列表


def insert_documents(docs: list[dict[str, Any]], embeddings: list[list[float]]):  # 批量插入文档的函数
    """批量插入文档到 Milvus。"""
    collection = get_collection()  # 获取FAQ集合
    if not collection:  # 集合不存在
        return  # 直接返回，不执行插入

    # 构建实体数据（每个字段对应一个列表）
    entities = [  # Milvus批量插入要求每个字段是一个列表
        [d["doc_id"] for d in docs],  # 提取所有文档ID组成列表
        [d["text"] for d in docs],  # 提取所有文本内容组成列表
        [d["category"] for d in docs],  # 提取所有分类组成列表
        embeddings,  # 嵌入向量列表直接传入
    ]
    # 批量插入文档
    collection.insert(entities)  # 执行批量插入操作
    # 将数据从内存刷新到磁盘
    collection.flush()  # 确保持久化到磁盘存储
