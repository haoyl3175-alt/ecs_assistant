"""
ORM模型定义模块

定义了数据库中所有表的SQLAlchemy ORM模型类，包括：
- 物流相关表（Logistics, LogisticsCompany, LogisticsComplaint等）
- 订单相关表（OrderInfo, OrderDetail, OrderStatus等）
- 售后相关表（Postsale, PostsaleStatus, PostsaleReason等）
- 用户和商品相关表（UserInfo, SkuInfo, ProductCategory等）
- 关联表（order_logistics, postsale_logistics）
"""  # 模块级文档字符串

from typing import Optional  # 导入Optional类型，用于可选字段注解
import datetime  # 导入日期时间模块
import decimal  # 导入精确小数模块
import enum  # 导入枚举模块

from sqlalchemy import BigInteger, Column, DECIMAL, Enum, ForeignKeyConstraint, Index, Integer, String, TIMESTAMP, Table, text  # 导入SQLAlchemy核心类型
from sqlalchemy.dialects.mysql import TINYINT  # 导入MySQL的TINYINT类型
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship  # 导入ORM声明式基类和映射工具

class Base(DeclarativeBase):  # 定义SQLAlchemy声明式基类
    """SQLAlchemy声明式基类，所有ORM模型继承自此类"""  # 类文档字符串
    pass  # 空类体，仅作为基类


class LogisticsLogisticsCategory(str, enum.Enum):  # 定义物流类别枚举，继承str和Enum
    """物流类别枚举，用于区分不同类型的物流"""  # 类文档字符串
    退货 = '退货'  # 退货物流
    换货退货 = '换货退货'  # 换货退货物流
    换货发货 = '换货发货'  # 换货发货物流


class PostsalePostsaleType(str, enum.Enum):  # 定义售后类型枚举
    """售后类型枚举，用于区分不同类型的售后"""  # 类文档字符串
    退款 = '退款'  # 退款类型
    退货 = '退货'  # 退货类型
    换货 = '换货'  # 换货类型


class Logistics(Base):  # 定义物流表ORM模型
    """物流表模型，记录物流相关信息"""  # 类文档字符串
    __tablename__ = 'logistics'  # 设置对应的数据库表名
    __table_args__ = {'comment': '物流表'}  # 设置表注释

    logistics_id: Mapped[str] = mapped_column(String(50), primary_key=True, comment='物流ID')  # 物流ID主键字段
    create_time: Mapped[datetime.datetime] = mapped_column(TIMESTAMP, nullable=False, comment='创建时间')  # 创建时间字段
    delivered_time: Mapped[Optional[datetime.datetime]] = mapped_column(TIMESTAMP, comment='签收时间')  # 签收时间字段
    logistics_tracking: Mapped[Optional[str]] = mapped_column(String(500), comment='物流明细')  # 物流跟踪明细字段
    logistics_category: Mapped[Optional[LogisticsLogisticsCategory]] = mapped_column(Enum(LogisticsLogisticsCategory, values_callable=lambda cls: [member.value for member in cls]), comment='物流类别')  # 物流类别枚举字段

    order: Mapped[list['OrderInfo']] = relationship('OrderInfo', secondary='order_logistics', back_populates='logistics')  # 与订单表的多对多关系
    postsale: Mapped[list['Postsale']] = relationship('Postsale', secondary='postsale_logistics', back_populates='logistics')  # 与售后表的多对多关系
    logistics_complaints_record: Mapped[list['LogisticsComplaintsRecord']] = relationship('LogisticsComplaintsRecord', back_populates='logistics')  # 与物流投诉记录的一对多关系


class LogisticsCompany(Base):  # 定义物流公司表ORM模型
    """物流公司表模型，存储物流公司信息"""  # 类文档字符串
    __tablename__ = 'logistics_company'  # 设置对应的数据库表名
    __table_args__ = {'comment': '物流公司表'}  # 设置表注释

    company_name: Mapped[str] = mapped_column(String(20), primary_key=True, comment='物流公司名称')  # 物流公司名称主键字段


class LogisticsComplaint(Base):  # 定义物流投诉内容对照表ORM模型
    """物流投诉内容对照表模型，定义物流投诉的预设选项"""  # 类文档字符串
    __tablename__ = 'logistics_complaint'  # 设置对应的数据库表名
    __table_args__ = {'comment': '物流投诉内容对照表'}  # 设置表注释

    logistics_status: Mapped[str] = mapped_column(String(20), primary_key=True, comment='物流状态')  # 物流状态主键字段
    logistics_complaint: Mapped[str] = mapped_column(String(100), primary_key=True, comment='物流投诉内容')  # 物流投诉内容主键字段


class OrderStatus(Base):  # 定义订单状态表ORM模型
    """订单状态表模型，定义订单的各种状态"""  # 类文档字符串
    __tablename__ = 'order_status'  # 设置对应的数据库表名
    __table_args__ = {'comment': '订单状态表'}  # 设置表注释

    order_status: Mapped[str] = mapped_column(String(20), primary_key=True, comment='订单状态')  # 订单状态主键字段
    status_code: Mapped[Optional[int]] = mapped_column(Integer, comment='状态码')  # 状态码字段

    order_info: Mapped[list['OrderInfo']] = relationship('OrderInfo', back_populates='order_status_')  # 与订单表的一对多关系


class PostsaleStatus(Base):  # 定义售后状态表ORM模型
    """售后状态表模型，定义售后的各种状态及对应操作"""  # 类文档字符串
    __tablename__ = 'postsale_status'  # 设置对应的数据库表名
    __table_args__ = {'comment': '售后状态表'}  # 设置表注释

    postsale_status: Mapped[str] = mapped_column(String(20), primary_key=True, comment='售后状态')  # 售后状态主键字段
    is_refund: Mapped[int] = mapped_column(TINYINT(1), nullable=False, comment='是否退款')  # 是否退款标志字段
    is_return: Mapped[int] = mapped_column(TINYINT(1), nullable=False, comment='是否退货')  # 是否退货标志字段
    is_exchange: Mapped[int] = mapped_column(TINYINT(1), nullable=False, comment='是否换货')  # 是否换货标志字段
    status_code: Mapped[Optional[int]] = mapped_column(Integer, comment='状态码')  # 状态码字段

    postsale: Mapped[list['Postsale']] = relationship('Postsale', back_populates='postsale_status_')  # 与售后表的一对多关系


class ProductCategory(Base):  # 定义商品类别表ORM模型
    """商品类别表模型，存储商品分类信息"""  # 类文档字符串
    __tablename__ = 'product_category'  # 设置对应的数据库表名
    __table_args__ = {'comment': '商品类别表'}  # 设置表注释

    product_category: Mapped[str] = mapped_column(String(20), primary_key=True, comment='商品类别')  # 商品类别主键字段

    postsale_reason: Mapped[list['PostsaleReason']] = relationship('PostsaleReason', back_populates='product_category_')  # 与售后原因表的一对多关系
    sku_info: Mapped[list['SkuInfo']] = relationship('SkuInfo', back_populates='product_category')  # 与商品信息表的一对多关系


class Region(Base):  # 定义区域表ORM模型
    """区域表模型，存储省市区三级区域信息"""  # 类文档字符串
    __tablename__ = 'region'  # 设置对应的数据库表名
    __table_args__ = {'comment': '区域表'}  # 设置表注释

    province: Mapped[str] = mapped_column(String(20), primary_key=True, comment='省')  # 省份主键字段
    city: Mapped[str] = mapped_column(String(20), primary_key=True, comment='市')  # 城市主键字段
    district: Mapped[str] = mapped_column(String(20), primary_key=True, comment='区')  # 区县主键字段

    receive_info: Mapped[list['ReceiveInfo']] = relationship('ReceiveInfo', back_populates='region')  # 与收货信息表的一对多关系


class UserInfo(Base):  # 定义用户信息表ORM模型
    """用户信息表模型，存储用户基本信息"""  # 类文档字符串
    __tablename__ = 'user_info'  # 设置对应的数据库表名
    __table_args__ = {'comment': '用户信息表'}  # 设置表注释

    user_id: Mapped[str] = mapped_column(String(50), primary_key=True, comment='用户ID')  # 用户ID主键字段

    logistics_complaints_record: Mapped[list['LogisticsComplaintsRecord']] = relationship('LogisticsComplaintsRecord', back_populates='user')  # 与物流投诉记录的一对多关系
    receive_info: Mapped[list['ReceiveInfo']] = relationship('ReceiveInfo', back_populates='user')  # 与收货信息的一对多关系
    order_info: Mapped[list['OrderInfo']] = relationship('OrderInfo', back_populates='user')  # 与订单的一对多关系


class LogisticsComplaintsRecord(Base):  # 定义物流投诉记录表ORM模型
    """物流投诉记录表模型，记录用户对物流的投诉"""  # 类文档字符串
    __tablename__ = 'logistics_complaints_record'  # 设置对应的数据库表名
    __table_args__ = (  # 表参数元组
        ForeignKeyConstraint(['logistics_id'], ['logistics.logistics_id'], name='logistics_complaints_record_ibfk_2'),  # 物流ID外键约束
        ForeignKeyConstraint(['user_id'], ['user_info.user_id'], name='logistics_complaints_record_ibfk_1'),  # 用户ID外键约束
        Index('logistics_id', 'logistics_id'),  # 物流ID索引
        Index('user_id', 'user_id'),  # 用户ID索引
        {'comment': '物流投诉记录表'}  # 表注释
    )

    record_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment='投诉记录ID')  # 投诉记录ID主键字段
    logistics_id: Mapped[str] = mapped_column(String(50), nullable=False, comment='物流ID')  # 物流ID外键字段
    logistics_complaint: Mapped[str] = mapped_column(String(500), nullable=False, comment='物流投诉内容')  # 物流投诉内容字段
    complaint_time: Mapped[datetime.datetime] = mapped_column(TIMESTAMP, nullable=False, comment='投诉时间')  # 投诉时间字段
    user_id: Mapped[str] = mapped_column(String(50), nullable=False, comment='用户ID')  # 用户ID外键字段

    logistics: Mapped['Logistics'] = relationship('Logistics', back_populates='logistics_complaints_record')  # 与物流表的多对一关系
    user: Mapped['UserInfo'] = relationship('UserInfo', back_populates='logistics_complaints_record')  # 与用户表的多对一关系


class PostsaleReason(Base):  # 定义售后原因表ORM模型
    """售后原因表模型，定义售后的常见原因"""  # 类文档字符串
    __tablename__ = 'postsale_reason'  # 设置对应的数据库表名
    __table_args__ = (  # 表参数元组
        ForeignKeyConstraint(['product_category'], ['product_category.product_category'], name='postsale_reason_ibfk_1'),  # 商品类别外键约束
        Index('product_category', 'product_category'),  # 商品类别索引
        {'comment': '售后原因表'}  # 表注释
    )

    postsale_reason: Mapped[str] = mapped_column(String(100), primary_key=True, comment='售后原因')  # 售后原因主键字段
    product_category: Mapped[Optional[str]] = mapped_column(String(20), comment='商品类别')  # 商品类别外键字段

    product_category_: Mapped[Optional['ProductCategory']] = relationship('ProductCategory', back_populates='postsale_reason')  # 与商品类别表的多对一关系


class ReceiveInfo(Base):  # 定义收货信息表ORM模型
    """收货信息表模型，存储用户的收货地址信息"""  # 类文档字符串
    __tablename__ = 'receive_info'  # 设置对应的数据库表名
    __table_args__ = (  # 表参数元组
        ForeignKeyConstraint(['receive_province', 'receive_city', 'receive_district'], ['region.province', 'region.city', 'region.district'], name='receive_info_ibfk_2'),  # 区域复合外键约束
        ForeignKeyConstraint(['user_id'], ['user_info.user_id'], name='receive_info_ibfk_1'),  # 用户ID外键约束
        Index('receive_province', 'receive_province', 'receive_city', 'receive_district'),  # 区域复合索引
        Index('user_id', 'user_id', 'receiver_name', 'receiver_phone', 'receive_province', 'receive_city', 'receive_district', 'receive_street_address', unique=True),  # 用户收货信息唯一索引
        {'comment': '收货信息表'}  # 表注释
    )

    receive_id: Mapped[str] = mapped_column(String(50), primary_key=True, comment='收货信息ID')  # 收货信息ID主键字段
    user_id: Mapped[str] = mapped_column(String(50), nullable=False, comment='用户ID')  # 用户ID外键字段
    receiver_name: Mapped[str] = mapped_column(String(50), nullable=False, comment='收货人姓名')  # 收货人姓名字段
    receiver_phone: Mapped[str] = mapped_column(String(50), nullable=False, comment='收货人电话')  # 收货人电话字段
    receive_province: Mapped[str] = mapped_column(String(50), nullable=False, comment='收货省')  # 收货省份字段
    receive_city: Mapped[str] = mapped_column(String(50), nullable=False, comment='收货市')  # 收货城市字段
    receive_district: Mapped[str] = mapped_column(String(50), nullable=False, comment='收货区')  # 收货区县字段
    receive_street_address: Mapped[str] = mapped_column(String(50), nullable=False, comment='收货详细地址')  # 收货详细地址字段

    region: Mapped['Region'] = relationship('Region', back_populates='receive_info')  # 与区域表的多对一关系
    user: Mapped['UserInfo'] = relationship('UserInfo', back_populates='receive_info')  # 与用户表的多对一关系
    order_info: Mapped[list['OrderInfo']] = relationship('OrderInfo', back_populates='receive')  # 与订单表的一对多关系
    postsale: Mapped[list['Postsale']] = relationship('Postsale', back_populates='receive')  # 与售后表的一对多关系


class SkuInfo(Base):  # 定义商品信息表ORM模型
    """商品信息表模型，存储商品的基本信息"""  # 类文档字符串
    __tablename__ = 'sku_info'  # 设置对应的数据库表名
    __table_args__ = (  # 表参数元组
        ForeignKeyConstraint(['sku_category'], ['product_category.product_category'], name='sku_info_ibfk_1'),  # 商品类别外键约束
        Index('sku_category', 'sku_category'),  # 商品类别索引
        {'comment': '商品信息表'}  # 表注释
    )

    sku_id: Mapped[str] = mapped_column(String(50), primary_key=True, comment='商品ID')  # 商品ID主键字段
    sku_name: Mapped[str] = mapped_column(String(100), nullable=False, comment='商品名称')  # 商品名称字段
    sku_price: Mapped[decimal.Decimal] = mapped_column(DECIMAL(10, 2), nullable=False, comment='商品单价')  # 商品单价字段
    sku_category: Mapped[str] = mapped_column(String(20), nullable=False, comment='商品类别')  # 商品类别字段
    sku_count: Mapped[int] = mapped_column(Integer, nullable=False, comment='商品库存')  # 商品库存字段

    product_category: Mapped['ProductCategory'] = relationship('ProductCategory', back_populates='sku_info')  # 与商品类别表的多对一关系
    order_detail: Mapped[list['OrderDetail']] = relationship('OrderDetail', back_populates='sku')  # 与订单明细表的一对多关系


class OrderInfo(Base):  # 定义订单表ORM模型
    """订单表模型，存储订单的基本信息"""  # 类文档字符串
    __tablename__ = 'order_info'  # 设置对应的数据库表名
    __table_args__ = (  # 表参数元组
        ForeignKeyConstraint(['order_status'], ['order_status.order_status'], name='order_info_ibfk_3'),  # 订单状态外键约束
        ForeignKeyConstraint(['receive_id'], ['receive_info.receive_id'], name='order_info_ibfk_2'),  # 收货信息ID外键约束
        ForeignKeyConstraint(['user_id'], ['user_info.user_id'], name='order_info_ibfk_1'),  # 用户ID外键约束
        Index('order_status', 'order_status'),  # 订单状态索引
        Index('receive_id', 'receive_id'),  # 收货信息ID索引
        Index('user_id', 'user_id'),  # 用户ID索引
        {'comment': '订单表'}  # 表注释
    )

    order_id: Mapped[str] = mapped_column(String(50), primary_key=True, comment='订单ID')  # 订单ID主键字段
    create_time: Mapped[datetime.datetime] = mapped_column(TIMESTAMP, nullable=False, comment='创建时间')  # 创建时间字段
    user_id: Mapped[str] = mapped_column(String(50), nullable=False, comment='用户ID')  # 用户ID外键字段
    receive_id: Mapped[str] = mapped_column(String(50), nullable=False, comment='收货信息ID')  # 收货信息ID外键字段
    order_status: Mapped[str] = mapped_column(String(20), nullable=False, comment='订单状态')  # 订单状态外键字段
    payment_time: Mapped[Optional[datetime.datetime]] = mapped_column(TIMESTAMP, comment='支付时间')  # 支付时间字段
    delivered_time: Mapped[Optional[datetime.datetime]] = mapped_column(TIMESTAMP, comment='签收时间')  # 签收时间字段
    complete_time: Mapped[Optional[datetime.datetime]] = mapped_column(TIMESTAMP, comment='完成时间')  # 完成时间字段

    logistics: Mapped[list['Logistics']] = relationship('Logistics', secondary='order_logistics', back_populates='order')  # 与物流表的多对多关系
    order_status_: Mapped['OrderStatus'] = relationship('OrderStatus', back_populates='order_info')  # 与订单状态表的多对一关系
    receive: Mapped['ReceiveInfo'] = relationship('ReceiveInfo', back_populates='order_info')  # 与收货信息表的多对一关系
    user: Mapped['UserInfo'] = relationship('UserInfo', back_populates='order_info')  # 与用户表的多对一关系
    order_detail: Mapped[list['OrderDetail']] = relationship('OrderDetail', back_populates='order')  # 与订单明细表的一对多关系


class OrderDetail(Base):  # 定义订单明细表ORM模型
    """订单明细表模型，存储订单中每个商品的详细信息"""  # 类文档字符串
    __tablename__ = 'order_detail'  # 设置对应的数据库表名
    __table_args__ = (  # 表参数元组
        ForeignKeyConstraint(['order_id'], ['order_info.order_id'], name='order_detail_ibfk_2'),  # 订单ID外键约束
        ForeignKeyConstraint(['sku_id'], ['sku_info.sku_id'], name='order_detail_ibfk_1'),  # 商品ID外键约束
        Index('order_id', 'order_id'),  # 订单ID索引
        Index('sku_id', 'sku_id'),  # 商品ID索引
        {'comment': '订单明细表'}  # 表注释
    )

    order_detail_id: Mapped[str] = mapped_column(String(50), primary_key=True, comment='订单明细ID')  # 订单明细ID主键字段
    order_id: Mapped[str] = mapped_column(String(50), nullable=False, comment='订单ID')  # 订单ID外键字段
    sku_id: Mapped[str] = mapped_column(String(50), nullable=False, comment='商品ID')  # 商品ID外键字段
    sku_name: Mapped[str] = mapped_column(String(100), nullable=False, comment='商品名称')  # 商品名称字段
    sku_count: Mapped[int] = mapped_column(Integer, nullable=False, comment='商品数量')  # 商品数量字段
    total_amount: Mapped[decimal.Decimal] = mapped_column(DECIMAL(10, 2), nullable=False, comment='总计金额')  # 总计金额字段
    final_amount: Mapped[decimal.Decimal] = mapped_column(DECIMAL(10, 2), nullable=False, comment='实付金额')  # 实付金额字段
    discount_amount: Mapped[Optional[decimal.Decimal]] = mapped_column(DECIMAL(10, 2), server_default=text("'0.00'"), comment='优惠金额')  # 优惠金额字段，默认0.00

    order: Mapped['OrderInfo'] = relationship('OrderInfo', back_populates='order_detail')  # 与订单表的多对一关系
    sku: Mapped['SkuInfo'] = relationship('SkuInfo', back_populates='order_detail')  # 与商品信息表的多对一关系
    postsale: Mapped[list['Postsale']] = relationship('Postsale', back_populates='order_detail')  # 与售后表的一对多关系


# 订单与物流关联表，用于关联订单和物流信息
t_order_logistics = Table(  # 创建订单与物流关联表
    'order_logistics', Base.metadata,  # 表名和元数据
    Column('order_id', String(50), primary_key=True, comment='订单ID'),  # 订单ID主键字段
    Column('logistics_id', String(50), primary_key=True, comment='物流ID'),  # 物流ID主键字段
    ForeignKeyConstraint(['logistics_id'], ['logistics.logistics_id'], name='order_logistics_ibfk_2'),  # 物流ID外键约束
    ForeignKeyConstraint(['order_id'], ['order_info.order_id'], name='order_logistics_ibfk_1'),  # 订单ID外键约束
    Index('logistics_id', 'logistics_id'),  # 物流ID索引
    comment='订单与物流关联表'  # 表注释
)


class Postsale(Base):  # 定义售后表ORM模型
    """售后表模型，存储售后相关信息"""  # 类文档字符串
    __tablename__ = 'postsale'  # 设置对应的数据库表名
    __table_args__ = (  # 表参数元组
        ForeignKeyConstraint(['order_detail_id'], ['order_detail.order_detail_id'], name='postsale_ibfk_2'),  # 订单明细ID外键约束
        ForeignKeyConstraint(['postsale_status'], ['postsale_status.postsale_status'], name='postsale_ibfk_3'),  # 售后状态外键约束
        ForeignKeyConstraint(['receive_id'], ['receive_info.receive_id'], name='postsale_ibfk_1'),  # 收货信息ID外键约束
        Index('order_detail_id', 'order_detail_id'),  # 订单明细ID索引
        Index('postsale_status', 'postsale_status'),  # 售后状态索引
        Index('receive_id', 'receive_id'),  # 收货信息ID索引
        {'comment': '售后表'}  # 表注释
    )

    postsale_id: Mapped[str] = mapped_column(String(50), primary_key=True, comment='售后ID')  # 售后ID主键字段
    create_time: Mapped[datetime.datetime] = mapped_column(TIMESTAMP, nullable=False, comment='创建时间')  # 创建时间字段
    order_detail_id: Mapped[str] = mapped_column(String(50), nullable=False, comment='订单明细ID')  # 订单明细ID外键字段
    postsale_reason: Mapped[str] = mapped_column(String(500), nullable=False, comment='售后原因')  # 售后原因字段
    postsale_status: Mapped[str] = mapped_column(String(20), nullable=False, comment='售后状态')  # 售后状态外键字段
    receive_id: Mapped[str] = mapped_column(String(50), nullable=False, comment='收货信息ID')  # 收货信息ID外键字段
    complete_time: Mapped[Optional[datetime.datetime]] = mapped_column(TIMESTAMP, comment='完成时间')  # 完成时间字段
    refund_amount: Mapped[Optional[decimal.Decimal]] = mapped_column(DECIMAL(10, 2), server_default=text("'0.00'"), comment='退款金额')  # 退款金额字段，默认0.00
    postsale_type: Mapped[Optional[PostsalePostsaleType]] = mapped_column(Enum(PostsalePostsaleType, values_callable=lambda cls: [member.value for member in cls]), comment='售后类型')  # 售后类型枚举字段

    logistics: Mapped[list['Logistics']] = relationship('Logistics', secondary='postsale_logistics', back_populates='postsale')  # 与物流表的多对多关系
    order_detail: Mapped['OrderDetail'] = relationship('OrderDetail', back_populates='postsale')  # 与订单明细表的多对一关系
    postsale_status_: Mapped['PostsaleStatus'] = relationship('PostsaleStatus', back_populates='postsale')  # 与售后状态表的多对一关系
    receive: Mapped['ReceiveInfo'] = relationship('ReceiveInfo', back_populates='postsale')  # 与收货信息表的多对一关系


# 售后与物流关联表，用于关联售后和物流信息
t_postsale_logistics = Table(  # 创建售后与物流关联表
    'postsale_logistics', Base.metadata,  # 表名和元数据
    Column('postsale_id', String(50), primary_key=True, comment='售后ID'),  # 售后ID主键字段
    Column('logistics_id', String(50), primary_key=True, comment='物流ID'),  # 物流ID主键字段
    ForeignKeyConstraint(['logistics_id'], ['logistics.logistics_id'], name='postsale_logistics_ibfk_2'),  # 物流ID外键约束
    ForeignKeyConstraint(['postsale_id'], ['postsale.postsale_id'], name='postsale_logistics_ibfk_1'),  # 售后ID外键约束
    Index('logistics_id', 'logistics_id'),  # 物流ID索引
    comment='售后与物流关联表'  # 表注释
)
