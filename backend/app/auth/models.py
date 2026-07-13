"""认证用户表模型。"""

from __future__ import annotations  # 启用延迟注解求值，允许使用前向引用类型标注

import datetime  # 导入日期时间模块，用于时间字段类型标注

from sqlalchemy import BigInteger, String, TIMESTAMP, text  # 导入SQLAlchemy列类型：大整型、字符串、时间戳、SQL文本函数
from sqlalchemy.orm import Mapped, mapped_column  # 导入ORM映射类型和映射列装饰器

from db.db_table_class import Base  # 导入声明式基类，所有模型继承此类


class AuthUser(Base):  # 定义认证用户表ORM模型，继承Base基类
    """认证用户表模型。"""
    __tablename__ = "auth_user"  # 对应数据库中的auth_user表

    # 主键ID，自增
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)  # 大整型主键，数据库自增生成
    # 用户名，唯一且不能为空
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)  # 字符串50长度，唯一约束，不允许为空
    # 密码哈希值
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)  # 存储bcrypt哈希值，固定长度128字符
    # 业务用户ID，唯一且不能为空
    user_id: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)  # 业务层用户标识，全局唯一
    # 邮箱，可选
    email: Mapped[str | None] = mapped_column(String(100))  # 可选字段，最大100字符，允许为空
    # 账号是否激活，默认激活
    is_active: Mapped[bool] = mapped_column(default=True)  # 布尔字段，默认值为True表示账号激活
    # 创建时间，使用数据库当前时间戳
    created_at: Mapped[datetime.datetime] = mapped_column(TIMESTAMP, server_default=text("CURRENT_TIMESTAMP"))  # 时间戳字段，默认值由数据库自动生成
