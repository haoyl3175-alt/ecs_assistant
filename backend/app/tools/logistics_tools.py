"""物流工具：查询物流、快递公司列表、投诉。"""  # 模块文档字符串，描述本文件的功能：物流相关工具

from __future__ import annotations  # 启用延迟注解评估，允许使用未来类型的注解语法

from datetime import datetime  # 导入 datetime 用于获取当前时间

from langchain_core.tools import tool  # 导入 LangChain 的 tool 装饰器，将函数注册为工具
from sqlalchemy.orm import joinedload  # 导入 joinedload 用于预加载关联对象

from db.db_table_class import Logistics, LogisticsComplaint, LogisticsComplaintsRecord, LogisticsCompany, OrderInfo  # 导入物流相关数据库表模型
from app.database.engine import get_session  # 导入数据库会话获取函数


@tool  # 将函数注册为 LangChain 工具
def list_carriers() -> str:  # 查询快递公司列表工具，无参数，返回快递公司列表字符串
    """查询支持的快递公司列表。"""  # 函数文档字符串
    # 查询所有快递公司
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        companies = session.query(LogisticsCompany).all()  # 查询所有快递公司记录
    if not companies:  # 如果没有快递公司数据
        return "暂无快递公司信息"  # 返回提示信息
    # 格式化输出快递公司列表
    return "支持的快递有:\n" + "\n".join(f"- {c.company_name}" for c in companies)  # 拼接快递公司列表字符串


@tool  # 将函数注册为 LangChain 工具
def query_logistics(order_id: str) -> str:  # 查询物流信息工具，接收订单ID，返回物流信息字符串
    """根据订单ID查询物流信息。

    Args:
        order_id: 订单ID
    """
    # 查询订单并预加载物流和商品明细信息
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        order = session.query(OrderInfo).options(  # 查询订单并预加载关联对象
            joinedload(OrderInfo.logistics), joinedload(OrderInfo.order_detail)  # 预加载物流信息和订单明细
        ).filter_by(order_id=order_id).first()  # 按订单ID过滤并取第一条记录

    if not order:  # 如果订单不存在
        return f"订单 {order_id} 不存在"  # 返回订单不存在提示
    if not order.logistics:  # 如果订单没有物流信息
        return f"订单 {order_id} 暂无物流信息"  # 返回无物流信息提示

    # 取最新一条物流记录
    logistics = order.logistics[0]  # 获取第一条物流记录（最新的）
    items = " | ".join(f"{d.sku_name}×{d.sku_count}" for d in order.order_detail)  # 拼接商品明细为字符串
    # 按换行符拆分物流轨迹
    tracking = logistics.logistics_tracking.split("\n")  # 按换行符分割物流轨迹文本

    # 拼接完整物流信息
    msg = [f"订单ID：{order_id}", f"商品：{items}", f"物流ID：{logistics.logistics_id}", "物流信息："]  # 初始化消息列表
    msg.extend(f"  {t}" for t in tracking)  # 添加每条物流轨迹到消息列表
    return "\n".join(msg)  # 用换行符连接所有消息并返回


@tool  # 将函数注册为 LangChain 工具
def get_complaint_reasons(logistics_id: str) -> str:  # 查询投诉原因工具，接收物流ID，返回可选投诉原因列表
    """查询指定物流可选的投诉原因。

    Args:
        logistics_id: 物流ID
    """
    # 查询物流记录，判断当前物流状态
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        logistics = session.query(Logistics).filter_by(logistics_id=logistics_id).first()  # 按物流ID查询物流记录
        if not logistics:  # 如果物流记录不存在
            return f"物流 {logistics_id} 不存在"  # 返回物流不存在提示

        # 根据签收时间判断物流当前状态
        status = "已发货" if logistics.delivered_time is None else "已签收"  # 如果签收时间为空则为已发货，否则为已签收
        # 查询对应状态下的可选投诉原因
        complaints = session.query(LogisticsComplaint).filter_by(logistics_status=status).all()  # 查询该状态下所有投诉原因

    # 组装投诉原因列表，末尾追加"其他"选项
    reasons = [c.logistics_complaint for c in complaints]  # 提取投诉原因文本列表
    reasons.append("其他")  # 追加"其他"选项
    return f"当前物流状态：{status}\n可选投诉原因：\n" + "\n".join(f"- {r}" for r in reasons)  # 拼接状态和投诉原因列表


@tool  # 将函数注册为 LangChain 工具
def file_complaint(logistics_id: str, complaint_text: str, user_id: str) -> str:  # 提交投诉工具，接收物流ID、投诉内容和用户ID
    """提交物流投诉。

    Args:
        logistics_id: 物流ID
        complaint_text: 投诉原因
        user_id: 用户ID
    """
    # 在事务中写入投诉记录
    with get_session() as session:  # 获取可写数据库会话（自动提交事务）
        session.add(LogisticsComplaintsRecord(  # 添加投诉记录到数据库
            logistics_id=logistics_id, logistics_complaint=complaint_text,  # 设置物流ID和投诉内容
            complaint_time=datetime.now(), user_id=user_id,  # 设置投诉时间和用户ID
        ))

    return f"已收到您对物流 {logistics_id} 的投诉（{complaint_text}），我们会尽快处理"  # 返回投诉提交成功消息
