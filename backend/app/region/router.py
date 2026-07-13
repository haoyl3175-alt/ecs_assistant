"""地区路由：省、市、区级联查询。"""  # 模块级文档字符串

from __future__ import annotations  # 启用延迟注解求值

from fastapi import APIRouter, Query  # 导入FastAPI的路由类和查询参数依赖

from app.database.engine import get_session  # 导入数据库会话获取函数
from db.db_table_class import Region  # 导入区域ORM模型

router = APIRouter(prefix="/api/v1/regions", tags=["地区"])  # 创建地区路由，设置前缀和标签


@router.get("/provinces")  # 定义GET /provinces端点
def get_provinces():  # 定义获取所有省份的函数
    """获取所有省份列表。"""  # 函数文档字符串
    # 查询所有不重复的省份
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        rows = session.query(Region.province).distinct().all()  # 查询所有不重复的省份
    return {"provinces": [r[0] for r in rows]}  # 返回省份列表


@router.get("/cities")  # 定义GET /cities端点
def get_cities(province: str = Query(...)):  # 定义获取城市列表的函数，province为必填查询参数
    """获取指定省份下的城市列表。

    Args:
        province: 省份名称
    """  # 函数文档字符串
    # 按省份筛选并去重
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        rows = session.query(Region.city).filter(Region.province == province).distinct().all()  # 按省份筛选并查询不重复的城市
    return {"cities": [r[0] for r in rows]}  # 返回城市列表


@router.get("/districts")  # 定义GET /districts端点
def get_districts(province: str = Query(...), city: str = Query(...)):  # 定义获取区县列表的函数，province和city为必填查询参数
    """获取指定城市下的区县列表。

    Args:
        province: 省份名称
        city: 城市名称
    """  # 函数文档字符串
    # 按省份和城市筛选并去重
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        rows = session.query(Region.district).filter(Region.province == province, Region.city == city).distinct().all()  # 按省份和城市筛选并查询不重复的区县
    return {"districts": [r[0] for r in rows]}  # 返回区县列表
