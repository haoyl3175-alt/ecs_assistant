"""商品列表路由（使用本项目数据库引擎，不依赖 langchain_cs）。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query  # 从FastAPI导入路由器、HTTP异常和查询参数类
from pydantic import BaseModel, Field  # 从Pydantic导入基类和字段定义类

from app.database.engine import get_session  # 从数据库引擎模块导入获取会话函数
from db.db_table_class import SkuInfo  # 从数据库表类模块导入SkuInfo商品表模型类

router = APIRouter(prefix="/api/v1/products", tags=["商品"])  # 创建API路由器，设置路由前缀和标签


class ProductResponse(BaseModel):  # 定义商品响应数据模型，继承自Pydantic基类
    id: str = Field(..., description="商品ID")  # 商品ID字段，字符串类型，必填
    name: str = Field(..., description="商品名称")  # 商品名称字段，字符串类型，必填
    price: float = Field(..., description="商品价格")  # 商品价格字段，浮点数类型，必填
    category: str = Field(..., description="商品类别")  # 商品类别字段，字符串类型，必填
    stock: int = Field(..., description="库存数量")  # 库存数量字段，整数类型，必填
    description: str = Field("", description="商品描述")  # 商品描述字段，字符串类型，默认空字符串


class SyncResponse(BaseModel):  # 定义同步响应数据模型，继承自Pydantic基类
    success: bool  # 同步是否成功，布尔类型
    count: int  # 同步的商品数量，整数类型
    message: str  # 同步消息，字符串类型


def _list_products(category: str | None = None, search: str | None = None, limit: int = 50) -> list[dict]:  # 定义内部函数，获取商品列表
    """获取商品列表，支持分类筛选和搜索。"""  # 函数文档字符串
    with get_session(read_only=True) as session:  # 使用只读数据库会话上下文管理器
        query = session.query(SkuInfo)  # 创建对SkuInfo表的查询对象
        if category:  # 如果提供了分类参数
            query = query.filter(SkuInfo.sku_category == category)  # 添加分类筛选条件
        if search:  # 如果提供了搜索关键词
            pattern = f"%{search}%"  # 构建SQL LIKE模式，支持部分匹配
            query = query.filter(  # 添加搜索条件
                (SkuInfo.sku_name.like(pattern)) | (SkuInfo.sku_category.like(pattern))  # 搜索商品名称或商品类别
            )
        rows = query.limit(limit).all()  # 执行查询并限制返回数量，获取所有结果
        return [  # 返回字典列表
            {  # 构建商品字典
                "id": row.sku_id,  # 商品ID
                "name": row.sku_name,  # 商品名称
                "price": float(row.sku_price),  # 商品价格，转换为浮点数
                "category": row.sku_category,  # 商品类别
                "stock": row.sku_count,  # 库存数量
                "description": f"{row.sku_category} - {row.sku_name}",  # 商品描述，格式为"类别 - 名称"
            }
            for row in rows  # 遍历查询结果行
        ]


@router.get("", response_model=list[ProductResponse])  # 定义GET路由，路径为空（相对于前缀），响应模型为商品响应列表
def get_products(category: str | None = Query(None, description="按分类筛选"),  # 定义获取商品列表的函数，包含分类查询参数
                 search: str | None = Query(None, description="关键词搜索")):  # 包含搜索关键词查询参数
    """获取商品列表，支持分类筛选和搜索。"""  # 函数文档字符串
    try:  # 尝试块开始
        return _list_products(category=category, search=search)  # 调用内部函数获取商品列表并返回
    except Exception as e:  # 捕获任何异常
        raise HTTPException(500, f"获取商品列表失败: {e}") from e  # 抛出500状态码的HTTP异常，包含错误信息


@router.post("/sync", response_model=SyncResponse)  # 定义POST路由，路径为/sync，响应模型为同步响应
def sync_products(clean: bool = Query(False, description="是否清空 Neo4j 后重新同步")):  # 定义同步商品的函数，包含是否清空的查询参数
    """同步商品数据到 Neo4j 知识图谱，保持商品列表与智能问答数据一致。"""  # 函数文档字符串
    try:  # 尝试块开始
        from app.tools.sync_products import sync  # 从商品同步工具模块导入同步函数
        count = sync(clean=clean)  # 执行同步，根据参数决定是否清空
        action = "重建" if clean else "增量同步"  # 根据clean参数决定操作描述
        return SyncResponse(success=True, count=count, message=f"{action}成功，{count} 个商品已同步到 Neo4j")  # 返回同步成功的响应
    except Exception as e:  # 捕获任何异常
        raise HTTPException(500, detail=f"同步失败: {e}")  # 抛出500状态码的HTTP异常，包含错误详情
