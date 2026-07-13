"""认证模块 Pydantic 模型。"""

from __future__ import annotations  # 启用延迟注解求值，允许使用前向引用类型标注

from pydantic import BaseModel, Field  # 导入Pydantic基类和字段约束装饰器


class RegisterRequest(BaseModel):  # 注册请求数据模型，继承BaseModel实现数据校验
    """注册请求模型。"""
    # 用户名，长度2-50字符
    username: str = Field(..., min_length=2, max_length=50)  # 必填字段，最少2字符最多50字符
    # 密码，长度6-128字符
    password: str = Field(..., min_length=6, max_length=128)  # 必填字段，最少6字符最多128字符
    # 邮箱，可选，最大长度100字符
    email: str | None = Field(None, max_length=100)  # 可选字段，默认None，最多100字符


class LoginRequest(BaseModel):  # 登录请求数据模型
    """登录请求模型。"""
    # 用户名
    username: str  # 必填字符串字段
    # 密码
    password: str  # 必填字符串字段


class TokenResponse(BaseModel):  # 令牌响应数据模型
    """令牌响应模型。"""
    # 访问令牌
    access_token: str  # JWT访问令牌字符串
    # 刷新令牌
    refresh_token: str  # JWT刷新令牌字符串
    # 令牌类型，默认为bearer
    token_type: str = "bearer"  # 固定值bearer，标识令牌认证方式


class RefreshRequest(BaseModel):  # 刷新令牌请求数据模型
    """刷新令牌请求模型。"""
    # 刷新令牌
    refresh_token: str  # 必填的刷新令牌字符串


class UserInfoResponse(BaseModel):  # 用户信息响应数据模型
    """用户信息响应模型。"""
    # 用户ID（数据库主键）
    id: int  # 数据库自增主键
    # 用户名
    username: str  # 用户登录名
    # 业务用户ID
    user_id: str  # 业务层唯一标识
    # 邮箱
    email: str | None  # 可选邮箱地址
    # 账号是否激活
    is_active: bool  # 账号激活状态标志
