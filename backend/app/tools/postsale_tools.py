"""售后工具：选择明细、选择类型/原因、提交售后。"""  # 模块文档字符串，描述本文件的功能：售后相关工具

from __future__ import annotations  # 启用延迟注解评估，允许使用未来类型的注解语法

from datetime import datetime, timedelta  # 导入 datetime 和 timedelta 用于时间计算
from uuid import uuid4  # 导入 uuid4 用于生成唯一ID

from langchain_core.tools import tool  # 导入 LangChain 的 tool 装饰器，将函数注册为工具
from sqlalchemy import and_, or_  # 导入 SQLAlchemy 的组合条件函数
from sqlalchemy.orm import joinedload  # 导入 joinedload 用于预加载关联对象

from db.db_table_class import OrderDetail, Postsale, PostsaleReason  # 导入售后相关数据库表模型
from app.database.engine import get_session  # 导入数据库会话获取函数


@tool  # 将函数注册为 LangChain 工具
def select_eligible_items(order_id: str) -> str:  # 查询可售后商品工具，接收订单ID，返回可售后明细列表
    """查询订单中可申请售后的商品明细（无售后或售后已完成）。

    Args:
        order_id: 订单ID
    """
    # 查询订单中可申请售后的商品：无售后记录，或已有售后但已完成
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        items = session.query(OrderDetail).filter(  # 查询订单明细
            OrderDetail.order_id == order_id,  # 限定订单ID
            or_(~OrderDetail.postsale.any(),  # 条件1：没有售后记录
                and_(OrderDetail.postsale.any(), OrderDetail.postsale.any(Postsale.complete_time != None))),  # 条件2：有售后且已完成
        ).all()  # 执行查询并获取所有结果

    if not items:  # 如果没有可售后的明细
        return "没有可申请售后的订单明细"  # 返回提示信息

    # 格式化输出可售后的明细列表
    lines = []  # 初始化空列表用于存储每行明细信息
    for d in items:  # 遍历每个可售后明细
        lines.append(f"{d.order_detail_id} - {d.sku_name}×{d.sku_count} - {d.total_amount}-{d.discount_amount}={d.final_amount}")  # 拼接明细ID、商品名称、数量和金额
    return "可售后明细：\n" + "\n".join(lines)  # 拼接标题和明细列表


@tool  # 将函数注册为 LangChain 工具
def get_postsale_reasons(order_detail_id: str) -> str:  # 查询售后原因工具，接收订单明细ID，返回可选原因列表
    """查询指定商品可选的售后原因。

    Args:
        order_detail_id: 订单明细ID
    """
    # 查询订单明细及其所属商品分类
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        detail = session.query(OrderDetail).get(order_detail_id)  # 按主键查询订单明细
        if not detail:  # 如果明细不存在
            return f"订单明细 {order_detail_id} 不存在"  # 返回明细不存在提示
        category = detail.sku.product_category  # 获取商品分类对象
        # 查询通用售后原因（product_category 为空）和该分类专属原因
        reasons = session.query(PostsaleReason).filter(or_(  # 查询售后原因
            PostsaleReason.product_category.is_(None),  # 通用原因：分类为空
            PostsaleReason.product_category == category.product_category,  # 专属原因：匹配商品分类
        )).all()  # 执行查询并获取所有结果

    # 组装原因列表，末尾追加"其他"选项
    reason_list = [r.postsale_reason for r in reasons]  # 提取售后原因文本列表
    reason_list.append("其他")  # 追加"其他"选项
    return "可选售后原因：\n" + "\n".join(f"- {r}" for r in reason_list)  # 拼接标题和原因列表


@tool  # 将函数注册为 LangChain 工具
def commit_postsale(order_detail_id: str, postsale_type: str, postsale_reason: str, user_id: str, custom_reason: str = "") -> str:  # 提交售后申请工具，接收明细ID、售后类型、原因、用户ID和自定义原因
    """提交售后申请。

    Args:
        order_detail_id: 订单明细ID
        postsale_type: 售后类型，可选: 退款/退货/换货
        postsale_reason: 售后原因
        user_id: 用户ID
        custom_reason: 当原因选择"其他"时的自定义原因
    """
    # 在事务中提交售后申请
    with get_session() as session:  # 获取可写数据库会话（自动提交事务）
        # 查询订单明细并预加载关联订单
        detail = session.query(OrderDetail).options(joinedload(OrderDetail.order)).get(order_detail_id)  # 查询订单明细并预加载订单
        if not detail:  # 如果明细不存在
            return f"订单明细 {order_detail_id} 不存在"  # 返回明细不存在提示

        # 若选择"其他"则使用自定义原因
        reason = custom_reason if postsale_reason == "其他" else postsale_reason  # 判断是否使用自定义原因
        # 创建售后记录
        postsale = Postsale(  # 创建售后记录对象
            postsale_id="pts" + uuid4().hex[:16], create_time=datetime.now(),  # 生成售后ID和创建时间
            order_detail_id=order_detail_id, postsale_reason=reason,  # 设置订单明细ID和售后原因
            postsale_status="审核中", receive_id=detail.order.receive_id,  # 设置初始状态为审核中，关联收货地址
            complete_time=None, refund_amount=None if postsale_type == "换货" else detail.final_amount,  # 完成时间为空，退款金额根据类型设置
            postsale_type=postsale_type,  # 设置售后类型
        )

        # 判断是否满足7天无忧退换货条件：原因=不喜欢、已签收7天内、金额<100、退换货类型
        if reason == "不喜欢/不想要了" and detail.order.delivered_time and \  # 条件1：原因是不喜欢/不想要了，且有签收时间
           datetime.now() - detail.order.delivered_time < timedelta(days=7) and \  # 条件2：签收时间在7天内
           detail.total_amount < 100 and postsale_type in ["退货", "换货"]:  # 条件3：金额<100，且类型为退货或换货
            # 满足条件，自动进入退换货流程
            postsale.postsale_status = "退货中" if postsale_type == "退货" else "换退货"  # 根据类型设置售后状态
            msg = f"满足7天退换货条件，系统将自动为您安排{postsale_type}"  # 返回自动处理提示
        else:  # 不满足条件
            # 不满足条件，进入人工审核流程
            msg = f"您的{postsale_type}申请已提交，审核结果将在48小时内通知您"  # 返回人工审核提示

        session.add(postsale)  # 将售后记录添加到数据库

    return msg  # 返回售后申请结果消息
