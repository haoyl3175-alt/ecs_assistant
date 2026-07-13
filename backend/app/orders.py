"""订单 REST API（支持前端订单列表页展示 + 下单 + 地址管理）。"""

from __future__ import annotations  # 启用延迟注解求值（Python 3.7+ 兼容性）

import logging  # 导入日志模块
from datetime import datetime  # 导入日期时间类
from uuid import uuid4  # 导入 UUID 生成函数

from fastapi import APIRouter, Depends, HTTPException  # 从 FastAPI 导入路由、依赖注入、HTTP 异常
from pydantic import BaseModel, Field  # 从 Pydantic 导入数据模型基类和字段验证器
from sqlalchemy.orm import joinedload  # 从 SQLAlchemy ORM 导入预加载关联对象方法

from app.auth.dependencies import get_current_user  # 从认证模块导入获取当前用户的依赖函数
from app.auth.models import AuthUser  # 从认证模块导入用户模型类
from app.database.engine import get_session  # 从数据库引擎模块导入获取数据库会话的函数
from db.db_table_class import OrderDetail, OrderInfo, ReceiveInfo, SkuInfo  # 导入数据库表模型类

logger = logging.getLogger(__name__)  # 获取当前模块的日志记录器

router = APIRouter(prefix="/api/v1/orders", tags=["订单"])  # 创建订单路由，前缀为 /api/v1/orders


# ── 响应模型 ──


class OrderItemResponse(BaseModel):  # 定义订单明细项响应模型
    sku_id: str  # SKU 商品 ID
    sku_name: str  # SKU 商品名称
    sku_count: int  # 商品购买数量
    total_amount: float  # 商品总金额
    final_amount: float  # 商品最终金额


class OrderResponse(BaseModel):  # 定义订单响应模型
    order_id: str  # 订单 ID
    order_status: str  # 订单状态
    create_time: str  # 创建时间
    total: float  # 订单总金额
    items: list[OrderItemResponse]  # 订单明细项列表


class CreateOrderRequest(BaseModel):  # 定义创建订单请求模型
    sku_id: str = Field(..., description="商品 ID")  # 商品 SKU ID，必填
    sku_count: int = Field(..., ge=1, description="购买数量")  # 购买数量，最小为 1
    receive_id: str = Field(..., description="收货地址 ID")  # 收货地址 ID，必填


class CreateOrderResponse(BaseModel):  # 定义创建订单响应模型
    order_id: str  # 生成的订单 ID
    order_status: str  # 订单初始状态
    message: str  # 创建成功消息


class AddressResponse(BaseModel):  # 定义地址响应模型
    receive_id: str  # 收货地址 ID
    receiver_name: str  # 收货人姓名
    receiver_phone: str  # 收货人电话
    province: str  # 省份
    city: str  # 城市
    district: str  # 区/县
    street_address: str  # 详细街道地址
    full_address: str  # 完整地址（拼接后的字符串）


# ── API 端点 ──


@router.get("", response_model=list[OrderResponse])  # 注册 GET 路由，返回订单列表
def get_orders(current_user: AuthUser = Depends(get_current_user)):  # 获取订单列表接口，依赖注入获取当前用户
    """获取当前用户的所有订单列表。"""
    try:  # 尝试执行数据库查询
        with get_session(read_only=True) as session:  # 获取只读数据库会话
            orders = (  # 查询当前用户的所有订单
                session.query(OrderInfo)  # 从订单信息表查询
                .options(joinedload(OrderInfo.order_detail))  # 预加载订单明细关联数据
                .filter(OrderInfo.user_id == current_user.user_id)  # 过滤当前用户的订单
                .order_by(OrderInfo.create_time.desc())  # 按创建时间倒序排列
                .all()  # 获取所有结果
            )

            result = []  # 初始化结果列表
            for o in orders:  # 遍历每个订单
                items = [  # 构建订单明细项列表
                    OrderItemResponse(  # 创建订单明细项响应对象
                        sku_id=d.sku_id,  # SKU ID
                        sku_name=d.sku_name,  # SKU 名称
                        sku_count=d.sku_count,  # SKU 数量
                        total_amount=float(d.total_amount),  # 总金额转为浮点数
                        final_amount=float(d.final_amount),  # 最终金额转为浮点数
                    )
                    for d in o.order_detail  # 遍历订单的每个明细项
                ]
                total = sum(float(d.final_amount) for d in o.order_detail)  # 计算订单总金额
                result.append(  # 将订单添加到结果列表
                    OrderResponse(  # 创建订单响应对象
                        order_id=o.order_id,  # 订单 ID
                        order_status=o.order_status,  # 订单状态
                        create_time=str(o.create_time),  # 创建时间转为字符串
                        total=total,  # 订单总金额
                        items=items,  # 订单明细项
                    )
                )
            return result  # 返回订单列表
    except Exception as e:  # 捕获所有异常
        logger.error("获取订单列表失败: %s", e)  # 记录错误日志
        raise HTTPException(500, detail=f"获取订单列表失败: {e}")  # 抛出 500 错误


@router.post("", response_model=CreateOrderResponse)  # 注册 POST 路由，返回创建订单响应
def create_order(req: CreateOrderRequest, current_user: AuthUser = Depends(get_current_user)):  # 创建订单接口，接收请求体和当前用户
    """创建订单（立即购买，跳过购物车）。"""
    try:  # 尝试执行创建订单逻辑
        with get_session() as session:  # 获取可写数据库会话
            # 1. 验证商品是否存在且库存充足
            sku = session.query(SkuInfo).filter(SkuInfo.sku_id == req.sku_id).first()  # 查询商品信息
            if not sku:  # 如果商品不存在
                raise HTTPException(404, detail=f"商品 {req.sku_id} 不存在")  # 抛出 404 异常
            if sku.sku_count < req.sku_count:  # 如果库存不足
                raise HTTPException(400, detail=f"商品 {sku.sku_name} 库存不足（剩余 {sku.sku_count}）")  # 抛出 400 异常

            # 2. 验证收货地址
            addr = session.query(ReceiveInfo).filter(  # 查询收货地址
                ReceiveInfo.receive_id == req.receive_id,  # 匹配地址 ID
                ReceiveInfo.user_id == current_user.user_id,  # 匹配当前用户
            ).first()  # 获取第一条结果
            if not addr:  # 如果地址不存在
                raise HTTPException(404, detail="收货地址不存在")  # 抛出 404 异常

            # 3. 扣减库存
            sku.sku_count -= req.sku_count  # 减少商品库存数量

            # 4. 生成订单
            now = datetime.now()  # 获取当前时间
            order_id = f"ORD{now.strftime('%y%m%d%H%M%S')}{uuid4().hex[:6].upper()}"  # 生成订单 ID（前缀+时间+UUID 随机部分）
            total_amount = float(sku.sku_price) * req.sku_count  # 计算订单总金额

            order = OrderInfo(  # 创建订单信息对象
                order_id=order_id,  # 订单 ID
                create_time=now,  # 创建时间
                user_id=current_user.user_id,  # 用户 ID
                receive_id=req.receive_id,  # 收货地址 ID
                order_status="待支付",  # 订单状态设为待支付
                payment_time=None,  # 支付时间暂为空
                delivered_time=None,  # 发货时间暂为空
                complete_time=None,  # 完成时间暂为空
            )
            session.add(order)  # 将订单对象添加到会话

            # 5. 生成订单明细
            detail_id = f"DTL{order_id[-8:]}01"  # 生成明细 ID（DTL + 订单ID后8位 + 序号）
            detail = OrderDetail(  # 创建订单明细对象
                order_detail_id=detail_id,  # 明细 ID
                order_id=order_id,  # 关联订单 ID
                sku_id=req.sku_id,  # SKU ID
                sku_name=sku.sku_name,  # SKU 名称
                sku_count=req.sku_count,  # 购买数量
                total_amount=total_amount,  # 总金额
                final_amount=total_amount,  # 最终金额（当前无折扣）
                discount_amount=0.00,  # 折扣金额为 0
            )
            session.add(detail)  # 将明细对象添加到会话

            session.commit()  # 提交事务，持久化到数据库
            logger.info("用户 %s 创建订单 %s: %s × %d = ¥%.2f",  # 记录订单创建日志
                        current_user.user_id, order_id, sku.sku_name, req.sku_count, total_amount)  # 日志参数：用户ID、订单ID、商品名、数量、金额

            return CreateOrderResponse(  # 返回创建成功响应
                order_id=order_id,  # 订单 ID
                order_status="待支付",  # 订单状态
                message=f"订单创建成功！共 {req.sku_count} 件商品，合计 ¥{total_amount:.2f}",  # 成功消息
            )

    except HTTPException:  # 如果是 HTTP 异常（已处理的业务异常）
        raise  # 直接重新抛出
    except Exception as e:  # 捕获其他所有异常
        logger.error("创建订单失败: %s", e)  # 记录错误日志
        raise HTTPException(500, detail=f"创建订单失败: {e}")  # 抛出 500 错误


class CreateAddressRequest(BaseModel):  # 定义创建地址请求模型
    receiver_name: str = Field(..., min_length=1, description="收货人姓名")  # 收货人姓名，最少 1 个字符
    receiver_phone: str = Field(..., min_length=1, description="收货人电话")  # 收货人电话，最少 1 个字符
    province: str = Field(..., min_length=1, description="省")  # 省份，最少 1 个字符
    city: str = Field(..., min_length=1, description="市")  # 城市，最少 1 个字符
    district: str = Field(..., min_length=1, description="区")  # 区/县，最少 1 个字符
    street_address: str = Field(..., min_length=1, description="详细地址")  # 详细地址，最少 1 个字符


class CreateAddressResponse(BaseModel):  # 定义创建地址响应模型
    receive_id: str  # 新生成的收货地址 ID
    message: str  # 操作结果消息


@router.post("/addresses", response_model=CreateAddressResponse, status_code=201)  # 注册 POST 路由，返回 201 状态码
def create_address(req: CreateAddressRequest, current_user: AuthUser = Depends(get_current_user)):  # 创建收货地址接口
    """新增收货地址（当前用户）。"""
    try:  # 尝试执行新增地址逻辑
        from uuid import uuid4  # 导入 UUID 生成函数
        with get_session() as session:  # 获取可写数据库会话
            from sqlalchemy import text  # 导入 SQLAlchemy 原生 SQL 执行函数

            # 1. 确保 region 表中有该地区
            session.execute(  # 执行 SQL 语句
                text("""INSERT IGNORE INTO region (province, city, district)  # 插入地区信息，忽略重复
                        VALUES (:p, :c, :d)"""),  # 参数化插入省、市、区
                {"p": req.province, "c": req.city, "d": req.district},  # 绑定参数
            )

            # 2. 生成 address_id
            receive_id = "rec" + uuid4().hex[:16]  # 生成收货地址 ID（前缀 rec + 16位 UUID）

            # 3. 插入收货地址
            session.execute(  # 执行插入 SQL
                text("""INSERT INTO receive_info  # 插入收货地址表
                         (receive_id, user_id, receiver_name, receiver_phone,  # 字段列表
                          receive_province, receive_city, receive_district, receive_street_address)
                         VALUES (:rid, :uid, :name, :phone, :prov, :city, :dist, :street)"""),  # 参数化值
                {"rid": receive_id, "uid": current_user.user_id,  # 地址ID和用户ID
                 "name": req.receiver_name, "phone": req.receiver_phone,  # 收货人姓名和电话
                 "prov": req.province, "city": req.city, "dist": req.district,  # 省市区
                 "street": req.street_address},  # 详细地址
            )

            logger.info("用户 %s 新增地址 %s: %s %s", current_user.user_id, receive_id,  # 记录新增地址日志
                        req.receiver_name, req.receiver_phone)  # 日志参数：用户ID、地址ID、姓名、电话
            return CreateAddressResponse(  # 返回创建成功响应
                receive_id=receive_id,  # 新地址 ID
                message="地址添加成功",  # 成功消息
            )

    except Exception as e:  # 捕获所有异常
        logger.error("新增地址失败: %s", e)  # 记录错误日志
        raise HTTPException(500, detail=f"新增地址失败: {e}")  # 抛出 500 错误


@router.get("/addresses", response_model=list[AddressResponse])  # 注册 GET 路由，返回地址列表
def get_addresses(current_user: AuthUser = Depends(get_current_user)):  # 获取地址列表接口，依赖注入获取当前用户
    """获取当前用户的收货地址列表。"""
    try:  # 尝试执行数据库查询
        with get_session(read_only=True) as session:  # 获取只读数据库会话
            addresses = (  # 查询当前用户的所有收货地址
                session.query(ReceiveInfo)  # 从收货地址表查询
                .filter(ReceiveInfo.user_id == current_user.user_id)  # 过滤当前用户的地址
                .all()  # 获取所有结果
            )
            return [  # 返回地址响应列表
                AddressResponse(  # 创建地址响应对象
                    receive_id=a.receive_id,  # 地址 ID
                    receiver_name=a.receiver_name,  # 收货人姓名
                    receiver_phone=a.receiver_phone,  # 收货人电话
                    province=a.receive_province,  # 省份
                    city=a.receive_city,  # 城市
                    district=a.receive_district,  # 区/县
                    street_address=a.receive_street_address,  # 详细地址
                    full_address=f"{a.receive_province}{a.receive_city}{a.receive_district}{a.receive_street_address}",  # 拼接完整地址
                )
                for a in addresses  # 遍历每个地址
            ]
    except Exception as e:  # 捕获所有异常
        logger.error("获取地址列表失败: %s", e)  # 记录错误日志
        raise HTTPException(500, detail=f"获取地址列表失败: {e}")  # 抛出 500 错误
