"""商品数据同步脚本：MySQL → Neo4j。

将 MySQL sku_info 表中的商品数据同步到 Neo4j 知识图谱，
保持商品列表 API 与智能问答系统的数据一致。

用法:
    python -m app.tools.sync_products          # 同步（增量）
    python -m app.tools.sync_products --clean   # 清空 Neo4j 后重新同步
"""  # 模块文档字符串，描述本文件的功能和使用方法

from __future__ import annotations  # 启用延迟注解评估，允许使用未来类型的注解语法

import argparse  # 导入命令行参数解析模块
import logging  # 导入日志模块
import sys  # 导入系统模块，用于退出程序

from neo4j import GraphDatabase  # 导入 Neo4j 图数据库驱动

from app.config import (  # 导入 Neo4j 连接配置
    NEO4J_DATABASE,  # Neo4j 数据库名称
    NEO4J_PASSWORD,  # Neo4j 密码
    NEO4J_URI,  # Neo4j 连接URI
    NEO4J_USER,  # Neo4j 用户名
)
from app.database.engine import get_session  # 导入数据库会话获取函数
from db.db_table_class import ProductCategory, SkuInfo  # 导入商品分类和SKU信息表模型

logger = logging.getLogger("sync_products")  # 获取 sync_products 模块的日志记录器

# ── Neo4j 连接（与 product_tools.py 一致） ──

_driver = None  # 全局变量：Neo4j 驱动实例


def _get_driver():  # 内部函数：获取或初始化 Neo4j 驱动连接
    global _driver  # 声明使用全局变量
    if _driver is None:  # 如果驱动未初始化
        _driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))  # 创建 Neo4j 驱动实例
        _driver.verify_connectivity()  # 验证连接是否正常
    return _driver  # 返回驱动实例


def _close_driver():  # 内部函数：关闭 Neo4j 驱动连接
    global _driver  # 声明使用全局变量
    if _driver:  # 如果驱动存在
        _driver.close()  # 关闭驱动连接
        _driver = None  # 将驱动置为 None


# ── MySQL 读取 ──

def _load_products_from_mysql() -> list[dict]:  # 内部函数：从 MySQL 读取所有商品和分类信息
    """从 MySQL 读取所有商品和分类信息。

    Returns:
        商品字典列表，每个字典包含 sku_id、name、price、category、count 字段
    """
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        # 读取所有商品分类
        categories = [row.product_category for row in session.query(ProductCategory).all()]  # 查询所有商品分类并提取分类名称

        # 读取所有商品并转换为字典格式
        products = session.query(SkuInfo).all()  # 查询所有SKU商品
        product_list = [  # 将商品对象列表转换为字典列表
            {
                "sku_id": p.sku_id,  # SKU ID
                "name": p.sku_name,  # 商品名称
                "price": float(p.sku_price),  # 商品价格（转换为浮点数）
                "category": p.sku_category,  # 商品分类
                "count": p.sku_count,  # 库存数量
            }
            for p in products  # 遍历每个商品对象
        ]

    logger.info("MySQL 读取: %d 个分类, %d 个商品", len(categories), len(product_list))  # 记录读取数量日志
    return product_list  # 返回商品字典列表


# ── Neo4j 同步 ──

def _clean_neo4j():  # 内部函数：清空 Neo4j 中所有 SKU 和 Category 节点及其关联关系
    """清空 Neo4j 中所有 SKU 和 Category 节点及其关联关系。"""  # 函数文档字符串
    driver = _get_driver()  # 获取 Neo4j 驱动
    with driver.session(database=NEO4J_DATABASE) as session:  # 在指定数据库上打开会话
        # 先删除所有 SKU 节点（DETACH 会同时删除关系）
        session.run("MATCH (s:SKU) DETACH DELETE s")  # 匹配所有SKU节点并删除（包括关联关系）
        # 再删除所有 Category 节点
        session.run("MATCH (c:Category) DETACH DELETE c")  # 匹配所有Category节点并删除（包括关联关系）
    logger.info("Neo4j 已清空")  # 记录清空完成日志


def _sync_to_neo4j(products: list[dict]):  # 内部函数：将商品数据写入 Neo4j，使用 MERGE 保证幂等性
    """将商品数据写入 Neo4j，使用 MERGE 保证幂等性。

    Args:
        products: 商品字典列表
    """
    driver = _get_driver()  # 获取 Neo4j 驱动
    with driver.session(database=NEO4J_DATABASE) as session:  # 在指定数据库上打开会话
        # 第一步：收集所有唯一的分类名称
        categories = set()  # 初始化空集合用于存储唯一分类
        for p in products:  # 遍历每个商品
            if p["category"]:  # 如果商品有分类
                categories.add(p["category"])  # 将分类添加到集合（自动去重）

        # 第二步：写入分类节点（MERGE 保证幂等）
        for cat in sorted(categories):  # 遍历排序后的分类列表
            session.run(  # 执行 Cypher 语句
                "MERGE (c:Category {name: $name})",  # 创建或匹配分类节点（幂等操作）
                name=cat,  # 传入分类名称参数
            )
        logger.info("Neo4j 写入 %d 个分类节点", len(categories))  # 记录分类写入数量日志

        # 第三步：写入商品节点并建立 BELONG 关系
        for p in products:  # 遍历每个商品
            session.run(  # 执行 Cypher 语句
                """
                MERGE (s:SKU {sku_id: $sku_id})  // 创建或匹配SKU节点
                SET s.name = $name, s.price = $price, s.count = $count  // 设置SKU属性
                WITH s  // 传递SKU节点
                MATCH (c:Category {name: $category})  // 匹配分类节点
                MERGE (s)-[:BELONG]->(c)  // 创建BELONG关系（幂等操作）
                """,
                sku_id=p["sku_id"],  # 传入SKU ID参数
                name=p["name"],  # 传入商品名称参数
                price=p["price"],  # 传入价格参数
                count=p["count"],  # 传入库存数量参数
                category=p["category"] or "未分类",  # 传入分类参数，默认为"未分类"
            )

        logger.info("Neo4j 写入 %d 个商品节点及 BELONG 关系", len(products))  # 记录商品写入数量日志

        # 第四步：清理孤儿 SKU 节点（MySQL 中已不存在的商品）
        existing_ids = {p["sku_id"] for p in products}  # 收集所有现有商品ID到集合
        result = session.run("MATCH (s:SKU) RETURN s.sku_id AS sku_id")  # 查询Neo4j中所有SKU ID
        for record in result:  # 遍历每条记录
            if record["sku_id"] not in existing_ids:  # 如果SKU ID不在MySQL商品列表中
                session.run(  # 执行删除操作
                    "MATCH (s:SKU {sku_id: $sku_id}) DETACH DELETE s",  # 匹配并删除孤儿SKU节点
                    sku_id=record["sku_id"],  # 传入SKU ID参数
                )
                logger.info("删除已移除的商品: %s", record["sku_id"])  # 记录删除商品日志

        # 第五步：清理孤儿分类节点（没有商品归属的分类）
        session.run(  # 执行删除操作
            "MATCH (c:Category) WHERE NOT (c)<-[:BELONG]-() DELETE c"  # 删除没有商品关联的分类节点
        )

    logger.info("Neo4j 同步完成，孤儿节点已清理")  # 记录同步完成日志


# ── 入口 ──

def sync(clean: bool = False) -> int:  # 主同步函数，接收是否清空参数，返回同步的商品数量
    """执行 MySQL 到 Neo4j 的商品数据同步。

    Args:
        clean: 是否先清空 Neo4j 再重新写入

    Returns:
        成功同步的商品数量
    """
    try:
        if clean:  # 如果需要清空
            _clean_neo4j()  # 清空 Neo4j 中的所有数据

        # 从 MySQL 读取商品数据
        products = _load_products_from_mysql()  # 从 MySQL 加载商品数据
        if not products:  # 如果没有商品数据
            logger.warning("MySQL 中无商品数据，跳过同步")  # 记录警告日志
            return 0  # 返回0表示无数据同步

        # 写入 Neo4j 并清理孤儿节点
        _sync_to_neo4j(products)  # 同步商品数据到 Neo4j
        return len(products)  # 返回同步的商品数量

    except Exception as e:  # 捕获同步异常
        logger.error("同步失败: %s", e)  # 记录错误日志
        raise  # 重新抛出异常
    finally:
        # 确保关闭 Neo4j 连接
        _close_driver()  # 关闭 Neo4j 驱动连接


def main():  # 命令行入口函数：解析参数并执行同步
    """命令行入口：解析参数并执行同步。"""  # 函数文档字符串
    parser = argparse.ArgumentParser(description="MySQL → Neo4j 商品数据同步")  # 创建命令行参数解析器
    parser.add_argument("--clean", action="store_true", help="清空 Neo4j 后重新同步")  # 添加 --clean 参数
    args = parser.parse_args()  # 解析命令行参数

    # 配置日志格式
    logging.basicConfig(  # 配置日志输出格式
        level=logging.INFO,  # 设置日志级别为 INFO
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",  # 设置日志格式：时间 [级别] 模块名: 消息
    )

    # 执行同步
    count = sync(clean=args.clean)  # 调用同步函数
    if count:  # 如果同步成功
        print(f"✅ 同步成功: {count} 个商品写入 Neo4j")  # 输出成功消息
    else:  # 如果无数据同步
        print("⚠️  同步完成，但无数据可同步")  # 输出提示消息
        sys.exit(1)  # 退出程序并返回错误码


if __name__ == "__main__":  # 如果作为主程序运行
    main()  # 调用主入口函数
