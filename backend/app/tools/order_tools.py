"""订单管理工具：查询、详情、取消、地址修改。"""  # 模块文档字符串，描述本文件的功能：订单管理工具

from __future__ import annotations  # 启用延迟注解评估，允许使用未来类型的注解语法

from datetime import datetime, timedelta  # 导入 datetime 和 timedelta 用于时间计算
from uuid import uuid4  # 导入 uuid4 用于生成唯一ID

from langchain_core.tools import tool  # 导入 LangChain 的 tool 装饰器，将函数注册为工具
from sqlalchemy import and_, func, or_  # 导入 SQLAlchemy 的组合条件函数
from sqlalchemy.orm import joinedload  # 导入 joinedload 用于预加载关联对象

from db.db_table_class import OrderDetail, OrderInfo, OrderStatus, Postsale, ReceiveInfo, Region  # 导入订单相关数据库表模型
from app.database.engine import get_session  # 导入数据库会话获取函数


def _get_query_condition(user_id: str, filter_mode: str):  # 内部函数：根据过滤模式构建订单查询条件，接收用户ID和过滤模式
    """根据过滤模式构建订单查询条件。

    Args:
        user_id: 用户ID，用于限定查询范围
        filter_mode: 过滤模式，决定按哪种状态筛选订单

    Returns:
        SQLAlchemy 组合查询条件
    """
    # 根据不同过滤模式构建对应的 SQL WHERE 条件
    match filter_mode:  # 使用 match-case 语句根据过滤模式选择条件
        case "shipped":  # 过滤模式为"已发货"
            return and_(OrderInfo.user_id == user_id, OrderInfo.order_status == "已发货")  # 返回已发货订单的查询条件
        case "shipped_delivered":  # 过滤模式为"已发货或已签收"
            return and_(OrderInfo.user_id == user_id, OrderInfo.order_status.in_(["已发货", "已签收"]))  # 返回已发货或已签收订单的查询条件
        case "before_completed_3_days":  # 过滤模式为"完成时间在3天内"
            return and_(  # 返回组合查询条件
                OrderInfo.user_id == user_id,  # 限定用户ID
                OrderInfo.order_status != "已取消",  # 排除已取消订单
                or_(OrderInfo.order_status != "已完成", OrderInfo.complete_time > datetime.now() - timedelta(days=3)),  # 未完成或完成时间在3天内
            )
        case "before_delivered":  # 过滤模式为"签收前"
            return and_(OrderInfo.user_id == user_id, OrderInfo.order_status != "已取消", OrderStatus.status_code <= 320)  # 返回签收前且未取消的订单条件
        case "before_shipped":  # 过滤模式为"发货前"
            return and_(OrderInfo.user_id == user_id, OrderInfo.order_status != "已取消", OrderStatus.status_code <= 310)  # 返回发货前且未取消的订单条件
        case "after_delivered":  # 过滤模式为"签收后"
            return and_(OrderInfo.user_id == user_id, OrderInfo.order_status != "已取消", OrderStatus.status_code >= 330)  # 返回签收后且未取消的订单条件
        case _:  # 默认情况（包括"all"模式）
            return OrderInfo.user_id == user_id  # 仅按用户ID过滤，返回所有订单


@tool  # 将函数注册为 LangChain 工具
def query_orders(user_id: str, filter_mode: str = "all") -> str:  # 查询订单工具，接收用户ID和过滤模式，返回订单列表字符串
    """查询用户的订单列表。

    Args:
        user_id: 用户ID
        filter_mode: 过滤模式，可选值: all/shipped/shipped_delivered/before_completed_3_days/before_delivered/before_shipped/after_delivered
    """
    # 构建查询：关联订单状态表，预加载订单明细
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        q = session.query(OrderInfo).join(OrderInfo.order_status_).options(joinedload(OrderInfo.order_detail))  # 构建查询：关联订单状态表，预加载订单明细
        if filter_mode != "all":  # 如果不是全量查询模式
            # 按指定过滤模式筛选
            q = q.filter(_get_query_condition(user_id, filter_mode))  # 应用过滤条件
        else:  # 全量查询模式
            # 全量查询该用户所有订单
            q = q.filter(OrderInfo.user_id == user_id)  # 仅按用户ID过滤
        orders = q.all()  # 执行查询并获取所有结果

    # 未查到订单时直接返回提示
    if not orders:  # 如果查询结果为空
        return "未查询到订单"  # 返回提示信息

    # 拼接订单列表文本
    lines = []  # 初始化空列表用于存储每行订单信息
    for o in orders:  # 遍历每个订单
        # 将订单明细拼接为 "商品名×数量 | ..." 格式
        items = " | ".join(f"{d.sku_name}×{d.sku_count}" for d in o.order_detail)  # 拼接订单明细为字符串
        lines.append(f"[{o.order_status}] 订单{o.order_id}：{items}")  # 添加订单状态、ID和商品信息到列表
    return "\n".join(lines)  # 用换行符连接所有行并返回


@tool  # 将函数注册为 LangChain 工具
def get_order_detail(order_id: str) -> str:  # 获取订单详情工具，接收订单ID，返回订单详情字符串
    """获取订单完整详情，包括明细、收货信息、物流、售后。

    Args:
        order_id: 订单ID
    """
    # 查询订单并预加载关联的明细、物流、收货地址、状态信息
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        order = session.query(OrderInfo).options(  # 查询订单并预加载关联对象
            joinedload(OrderInfo.order_detail),  # 预加载订单明细
            joinedload(OrderInfo.logistics),  # 预加载物流信息
            joinedload(OrderInfo.receive),  # 预加载收货地址
            joinedload(OrderInfo.order_status_),  # 预加载订单状态
        ).filter_by(order_id=order_id).first()  # 按订单ID过滤并取第一条记录

    if not order:  # 如果订单不存在
        return f"订单 {order_id} 不存在"  # 返回订单不存在提示

    # 拼接订单基本信息
    msg = [f"[{order.order_status}] 订单ID：{order.order_id}"]  # 初始化消息列表，包含订单状态和ID
    # 按时间线展示各节点时间
    for k, v in {"创建时间": order.create_time, "支付时间": order.payment_time, "签收时间": order.delivered_time, "完成时间": order.complete_time}.items():  # 遍历订单各时间节点
        if v:  # 如果该时间节点有值
            msg.append(f"  {k}：{v}")  # 添加时间信息到消息列表

    # 拼接订单明细及金额汇总
    msg.append("订单明细：")  # 添加明细标题
    total = discount = final = 0.0  # 初始化总金额、折扣金额、实付金额为0
    for d in order.order_detail:  # 遍历订单明细
        msg.append(f"  {d.sku_name}×{d.sku_count} | {d.total_amount}-{d.discount_amount}={d.final_amount}")  # 添加商品名称、数量和金额信息
        total += float(d.total_amount)  # 累加总金额
        discount += float(d.discount_amount)  # 累加折扣金额
        final += float(d.final_amount)  # 累加实付金额
    msg.append(f"  合计：{total}-{discount}={final}")  # 添加金额汇总信息

    # 拼接收货地址信息
    if order.receive:  # 如果订单有收货地址
        r = order.receive  # 获取收货地址对象
        msg.append(f"收货人：{r.receiver_name} {r.receiver_phone}")  # 添加收货人姓名和电话
        msg.append(f"收货地址：{r.receive_province}{r.receive_city}{r.receive_district}{r.receive_street_address}")  # 添加完整收货地址

    # 拼接最新物流轨迹
    if order.logistics:  # 如果订单有物流信息
        tracking = order.logistics[0].logistics_tracking.splitlines()  # 按换行符拆分物流轨迹
        msg.append(f"最新物流：{tracking[-1] if tracking else '无'}")  # 添加最新一条物流轨迹

    return "\n".join(msg)  # 用换行符连接所有消息并返回


@tool  # 将函数注册为 LangChain 工具
def get_user_addresses(user_id: str) -> str:  # 查询用户地址工具，接收用户ID，返回地址列表字符串
    """查询用户的所有收货地址。

    Args:
        user_id: 用户ID
    """
    # 查询用户所有收货地址
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        addresses = session.query(ReceiveInfo).filter_by(user_id=user_id).all()  # 查询该用户所有收货地址

    if not addresses:  # 如果没有地址
        return "暂无收货地址"  # 返回提示信息

    # 格式化输出每个地址的完整信息
    lines = []  # 初始化空列表用于存储每行地址信息
    for a in addresses:  # 遍历每个地址
        lines.append(f"[{a.receive_id}] {a.receiver_name} {a.receiver_phone} {a.receive_province}{a.receive_city}{a.receive_district}{a.receive_street_address}")  # 拼接地址ID、收货人、电话和完整地址
    return "\n".join(lines)  # 用换行符连接所有行并返回


@tool  # 将函数注册为 LangChain 工具
def modify_shipping_address(order_id: str, user_id: str, receiver_name: str, receiver_phone: str, province: str, city: str, district: str, street_address: str) -> str:  # 修改收货地址工具，接收订单ID、用户ID和新地址信息
    """修改订单的收货地址（自动去重）。

    Args:
        order_id: 订单ID
        user_id: 用户ID
        receiver_name: 收货人姓名
        receiver_phone: 联系电话
        province: 省份
        city: 城市
        district: 区县
        street_address: 街道地址
    """
    # 在事务中修改收货地址
    with get_session() as session:  # 获取可写数据库会话（自动提交事务）
        # 先检查该用户是否已有完全相同的地址，实现自动去重
        existing = session.query(ReceiveInfo).filter(  # 查询是否有相同地址
            ReceiveInfo.user_id == user_id,  # 用户ID匹配
            ReceiveInfo.receiver_name == receiver_name,  # 收货人姓名匹配
            ReceiveInfo.receiver_phone == receiver_phone,  # 联系电话匹配
            ReceiveInfo.receive_province == province,  # 省份匹配
            ReceiveInfo.receive_city == city,  # 城市匹配
            ReceiveInfo.receive_district == district,  # 区县匹配
            ReceiveInfo.receive_street_address == street_address,  # 街道地址匹配
        ).first()  # 取第一条匹配记录
        if existing:  # 如果已存在相同地址
            # 已有相同地址，直接复用
            receive_id = existing.receive_id  # 复用已有地址的ID
        else:  # 不存在相同地址
            # 创建新的收货地址记录
            receive_id = "rec" + uuid4().hex[:16]  # 生成新的地址ID（前缀rec+随机16位）
            session.add(ReceiveInfo(receive_id=receive_id, user_id=user_id, receiver_name=receiver_name,  # 添加新地址记录到数据库
                                     receiver_phone=receiver_phone, receive_province=province, receive_city=city,  # 设置电话、省份、城市
                                     receive_district=district, receive_street_address=street_address))  # 设置区县和街道地址
            session.flush()  # 刷新数据库以获取生成的ID

        # 更新订单的收货地址关联
        order = session.query(OrderInfo).filter_by(order_id=order_id).first()  # 查询订单
        if not order:  # 如果订单不存在
            return f"订单 {order_id} 不存在"  # 返回订单不存在提示
        order.receive_id = receive_id  # 更新订单的收货地址ID

    return f"订单 {order_id} 收货地址已更新为：{province}{city}{district}{street_address} {receiver_name} {receiver_phone}"  # 返回地址更新成功消息


@tool  # 将函数注册为 LangChain 工具
def cancel_order(order_id: str) -> str:  # 取消订单工具，接收订单ID，返回取消结果字符串
    """取消订单。

    Args:
        order_id: 订单ID
    """
    # 在事务中取消订单
    with get_session() as session:  # 获取可写数据库会话（自动提交事务）
        order = session.query(OrderInfo).filter_by(order_id=order_id).first()  # 查询订单
        if not order:  # 如果订单不存在
            return f"订单 {order_id} 不存在"  # 返回订单不存在提示
        # 记录原状态，用于判断退款提示
        old_status = order.order_status  # 保存订单原状态
        order.order_status = "已取消"  # 设置订单状态为已取消
        order.complete_time = datetime.now()  # 设置完成时间为当前时间

    # 根据原状态返回不同提示
    msg = "订单已取消"  # 初始化默认提示信息
    if old_status == "待发货":  # 如果原状态是待发货
        msg += "，退款金额将在24小时内返还您的账户"  # 追加退款提示
    return msg  # 返回取消结果消息
