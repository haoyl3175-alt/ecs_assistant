"""商品知识图谱工具（Neo4j 查询）。"""  # 模块文档字符串，描述本文件的功能：商品知识图谱查询工具

from __future__ import annotations  # 启用延迟注解评估，允许使用未来类型的注解语法

import logging  # 导入日志模块
from functools import lru_cache  # 导入 lru_cache 用于缓存函数结果

from langchain_core.tools import tool  # 导入 LangChain 的 tool 装饰器，将函数注册为工具
from neo4j import GraphDatabase  # 导入 Neo4j 图数据库驱动

from app.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USER  # 导入 Neo4j 连接配置

logger = logging.getLogger(__name__)  # 获取当前模块的日志记录器

_driver = None  # 全局变量：Neo4j 驱动实例（单例模式）
_driver_attempted = False  # 全局变量：是否已尝试连接 Neo4j


def _get_driver():  # 内部函数：获取或初始化 Neo4j 驱动连接（单例模式，只尝试连接一次）
    """获取或初始化 Neo4j 驱动连接（单例模式，只尝试连接一次）。"""  # 函数文档字符串
    global _driver, _driver_attempted  # 声明使用全局变量
    if _driver_attempted:  # 如果已尝试过连接
        return _driver  # 直接返回已有驱动（可能为None）
    _driver_attempted = True  # 标记已尝试连接
    try:
        # 创建 Neo4j 驱动并验证连通性
        _driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))  # 创建 Neo4j 驱动实例
        _driver.verify_connectivity()  # 验证连接是否正常
    except Exception as e:  # 捕获连接异常
        logger.error("Neo4j 连接失败: %s", e)  # 记录错误日志
        _driver = None  # 连接失败时将驱动置为 None
    return _driver  # 返回驱动实例（可能为None）


def _query_neo4j(cypher: str, params: dict | None = None) -> list[dict]:  # 内部函数：执行 Neo4j Cypher 查询，接收查询语句和参数
    """执行 Neo4j Cypher 查询并返回字典列表。

    Args:
        cypher: Cypher 查询语句
        params: 查询参数

    Returns:
        查询结果列表，每条结果为一个字典
    """
    driver = _get_driver()  # 获取 Neo4j 驱动
    if not driver:  # 如果驱动不可用
        return []  # 返回空列表
    try:
        # 执行查询并在指定数据库上运行
        records, _, _ = driver.execute_query(cypher, parameters_=params or {}, database_=NEO4J_DATABASE)  # 执行 Cypher 查询
        return [dict(r) for r in records]  # 将查询结果转换为字典列表
    except Exception as e:  # 捕获查询异常
        logger.warning("Neo4j 查询失败: %s", e)  # 记录警告日志
        return []  # 查询失败时返回空列表


@tool  # 将函数注册为 LangChain 工具
def search_product_graph(query: str) -> str:  # 商品知识图谱搜索工具，接收用户问题，返回商品信息
    """搜索商品知识图谱，回答关于商品、分类、价格的问题。

    Args:
        query: 用户的商品相关问题（如"推荐手机"、"有什么数码产品"、"XX多少钱"）
    """
    # 检查 Neo4j 是否可用
    driver = _get_driver()  # 获取 Neo4j 驱动
    if not driver:  # 如果驱动不可用
        return "商品知识图谱暂不可用"  # 返回不可用提示

    query_lower = query.strip().lower()  # 将查询转换为小写并去除首尾空格

    # 第一轮：按商品名称模糊搜索
    name_results = _query_neo4j(  # 执行名称搜索查询
        "MATCH (s:SKU) WHERE toLower(s.name) CONTAINS $q "  # 匹配SKU节点，名称包含查询关键词
        "OPTIONAL MATCH (s)-[:BELONG]->(c:Category) "  # 可选匹配关联的分类节点
        "RETURN s.sku_id AS sku_id, s.name AS name, s.price AS price, s.count AS stock, c.name AS category LIMIT 10",  # 返回SKU ID、名称、价格、库存和分类，限制10条
        {"q": query_lower},  # 传入查询参数
    )

    # 第二轮：名称搜索无结果时，按分类名称搜索
    if not name_results:  # 如果名称搜索没有结果
        cat_results = _query_neo4j(  # 执行分类搜索查询
            "MATCH (s:SKU)-[:BELONG]->(c:Category) WHERE toLower(c.name) CONTAINS $q "  # 匹配SKU节点及其分类，分类名称包含查询关键词
            "RETURN s.sku_id AS sku_id, s.name AS name, s.price AS price, s.count AS stock, c.name AS category LIMIT 10",  # 返回SKU信息，限制10条
            {"q": query_lower},  # 传入查询参数
        )
        if cat_results:  # 如果分类搜索有结果
            name_results = cat_results  # 使用分类搜索结果

    # 第三轮：使用 jieba 分词进行关键词搜索
    if not name_results:  # 如果前两轮都没有结果
        try:
            import jieba  # 导入 jieba 中文分词库
            # 分词后过滤停用词和短词
            words = [w.strip() for w in jieba.lcut(query) if len(w.strip()) >= 2 and w.strip() not in ("推荐", "有什么", "哪些", "什么", "帮我", "看看", "我想", "需要")]  # 分词并过滤
            for word in words[:3]:  # 遍历前3个关键词
                # 先按商品名称搜索
                results = _query_neo4j(  # 执行名称搜索
                    "MATCH (s:SKU) WHERE toLower(s.name) CONTAINS $w "  # 匹配SKU节点，名称包含关键词
                    "OPTIONAL MATCH (s)-[:BELONG]->(c:Category) "  # 可选匹配分类
                    "RETURN s.sku_id AS sku_id, s.name AS name, s.price AS price, s.count AS stock, c.name AS category LIMIT 5",  # 返回SKU信息，限制5条
                    {"w": word.lower()},  # 传入关键词（小写）
                )
                if results:  # 如果搜索有结果
                    name_results.extend(results)  # 将结果添加到列表
                    break  # 找到结果后跳出循环
                # 再按分类名称搜索
                results = _query_neo4j(  # 执行分类搜索
                    "MATCH (s:SKU)-[:BELONG]->(c:Category) WHERE toLower(c.name) CONTAINS $w "  # 匹配SKU节点及其分类，分类名称包含关键词
                    "RETURN s.sku_id AS sku_id, s.name AS name, s.price AS price, s.count AS stock, c.name AS category LIMIT 5",  # 返回SKU信息，限制5条
                    {"w": word.lower()},  # 传入关键词（小写）
                )
                if results:  # 如果搜索有结果
                    name_results.extend(results)  # 将结果添加到列表
                    break  # 找到结果后跳出循环
        except Exception:  # 捕获所有异常（包括 jieba 导入失败）
            pass  # 忽略异常，继续执行

    # 第四轮：兜底返回价格最高的商品
    if not name_results:  # 如果前三轮都没有结果
        all_results = _query_neo4j(  # 执行兜底查询
            "MATCH (s:SKU) OPTIONAL MATCH (s)-[:BELONG]->(c:Category) "  # 匹配所有SKU节点及其分类
            "RETURN s.sku_id AS sku_id, s.name AS name, s.price AS price, s.count AS stock, c.name AS category "  # 返回SKU信息
            "ORDER BY s.price DESC LIMIT 10"  # 按价格降序排列，限制10条
        )
        if all_results:  # 如果有结果
            name_results = all_results  # 使用兜底查询结果

    if not name_results:  # 如果所有查询都没有结果
        return "未找到相关商品信息"  # 返回未找到提示

    # 格式化输出商品列表，包含库存状态判断
    lines = ["为您找到以下商品：\n"]  # 初始化消息列表，包含标题
    for r in name_results:  # 遍历每个搜索结果
        cat = r.get("category", "未分类")  # 获取分类名称，默认为"未分类"
        stock = r.get("stock", 0)  # 获取库存数量，默认为0
        stock_info = "库存充足" if stock > 50 else (f"仅剩{stock}件" if stock > 0 else "暂时缺货")  # 根据库存数量判断库存状态
        lines.append(f"- **{r['name']}** | 分类: {cat} | 价格: ¥{r['price']:.2f} | {stock_info}")  # 拼接商品信息行

    return "\n".join(lines)  # 用换行符连接所有行并返回


@tool  # 将函数注册为 LangChain 工具
def list_categories() -> str:  # 查询商品分类列表工具，无参数，返回分类列表字符串
    """查询所有商品分类列表。"""  # 函数文档字符串
    # 查询所有分类及其下属商品数量，按商品数降序排列
    results = _query_neo4j(  # 执行分类统计查询
        "MATCH (c:Category) OPTIONAL MATCH (s:SKU)-[:BELONG]->(c) "  # 匹配所有分类节点及其下属SKU
        "RETURN c.name AS name, count(s) AS sku_count ORDER BY sku_count DESC"  # 返回分类名称和商品数量，按数量降序
    )
    if not results:  # 如果没有分类数据
        return "暂无商品分类数据"  # 返回提示信息
    # 格式化输出分类列表
    lines = ["商品分类列表：\n"]  # 初始化消息列表，包含标题
    for r in results:  # 遍历每个分类
        lines.append(f"- **{r['name']}**（{r['sku_count']}件商品）")  # 拼接分类名称和商品数量
    return "\n".join(lines)  # 用换行符连接所有行并返回
