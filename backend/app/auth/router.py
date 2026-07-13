"""认证路由：注册、登录、刷新、当前用户。"""

from __future__ import annotations  # 启用延迟注解求值，允许使用前向引用类型标注

import uuid  # 导入uuid模块，用于生成唯一用户ID

from fastapi import APIRouter, Depends, HTTPException, status  # 导入FastAPI核心组件：路由、依赖注入、异常、状态码

from app.auth.dependencies import create_access_token, create_refresh_token, decode_token, get_current_user  # 导入认证依赖：令牌创建、解码、获取当前用户
from app.auth.models import AuthUser  # 导入认证用户表ORM模型
from app.auth.password import hash_password, verify_password  # 导入密码哈希和验证工具函数
from app.auth.schemas import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse, UserInfoResponse  # 导入认证模块Pydantic请求/响应模型
from app.database.engine import get_session  # 导入数据库会话上下文管理器
from db.db_table_class import UserInfo  # 导入用户信息表ORM模型

router = APIRouter(prefix="/api/v1/auth", tags=["认证"])  # 创建认证路由，统一前缀/api/v1/auth，归入"认证"标签组


@router.post("/register", response_model=UserInfoResponse, status_code=201)  # 注册接口路由：POST /api/v1/auth/register，返回用户信息，状态码201
def register(req: RegisterRequest):  # 注册函数，接收RegisterRequest请求体
    """注册新用户。"""
    with get_session() as db:  # 获取数据库会话，退出时自动提交/回滚
        # 检查用户名是否已存在
        if db.query(AuthUser).filter(AuthUser.username == req.username).first():  # 查询是否存在同名用户
            raise HTTPException(status_code=409, detail="用户名已存在")  # 用户名冲突，返回409错误

        # 生成唯一用户ID（u+16位随机字符）
        new_user_id = "u" + uuid.uuid4().hex[:16]  # uuid4生成随机ID，取前16位hex字符，加u前缀
        # 创建用户信息表记录
        db.add(UserInfo(user_id=new_user_id))  # 在UserInfo表中插入新记录
        db.flush()  # 刷新事务，将SQL发送到数据库但不提交

        # 创建认证用户记录，存储密码哈希
        auth_user = AuthUser(username=req.username, password_hash=hash_password(req.password),  # 创建AuthUser对象，密码经bcrypt哈希处理
                             user_id=new_user_id, email=req.email)  # 设置业务用户ID和邮箱
        db.add(auth_user)  # 将认证用户记录添加到会话
        db.flush()  # 刷新事务，生成自增主键
        # 刷新对象以获取自动生成的ID等字段
        db.refresh(auth_user)  # 从数据库重新加载对象，确保所有字段已填充

        # 返回用户信息响应
        return UserInfoResponse(id=auth_user.id, username=auth_user.username,  # 构造用户信息响应对象
                                user_id=auth_user.user_id, email=auth_user.email, is_active=auth_user.is_active)


@router.post("/login", response_model=TokenResponse)  # 登录接口路由：POST /api/v1/auth/login，返回令牌响应
def login(req: LoginRequest):  # 登录函数，接收LoginRequest请求体
    """登录获取 JWT。"""
    with get_session() as db:  # 获取数据库会话
        # 根据用户名查询用户
        auth_user = db.query(AuthUser).filter(AuthUser.username == req.username).first()  # 按用户名查询认证用户记录
        # 验证用户存在且密码正确
        if not auth_user or not verify_password(req.password, auth_user.password_hash):  # 用户不存在或密码不匹配
            raise HTTPException(status_code=401, detail="用户名或密码错误")  # 返回401未授权错误
        # 检查账号是否被禁用
        if not auth_user.is_active:  # 账号已被管理员禁用
            raise HTTPException(status_code=403, detail="账号已禁用")  # 返回403禁止访问错误

        # 构造token载荷数据
        token_data = {"sub": auth_user.username, "user_id": auth_user.user_id}  # 载荷包含用户名和业务用户ID

    # 生成访问令牌和刷新令牌
    return TokenResponse(access_token=create_access_token(token_data),  # 创建短期访问令牌
                         refresh_token=create_refresh_token(token_data))  # 创建长期刷新令牌


@router.post("/refresh", response_model=TokenResponse)  # 刷新令牌接口路由：POST /api/v1/auth/refresh
def refresh(req: RefreshRequest):  # 刷新函数，接收RefreshRequest请求体
    """用 refresh token 换取新的 access token。"""
    # 解码刷新令牌
    payload = decode_token(req.refresh_token)  # 解码JWT，提取载荷数据
    # 验证令牌类型必须是refresh
    if payload.get("type") != "refresh":  # 如果令牌类型不是refresh
        raise HTTPException(status_code=400, detail="需要 refresh token")  # 返回400错误：需要refresh token

    # 从载荷中提取用户信息
    token_data = {"sub": payload["sub"], "user_id": payload["user_id"]}  # 提取用户名和业务用户ID
    # 生成新的访问令牌，保持原刷新令牌不变
    return TokenResponse(access_token=create_access_token(token_data), refresh_token=req.refresh_token)  # 返回新的访问令牌和原刷新令牌


@router.get("/me", response_model=UserInfoResponse)  # 获取当前用户信息接口路由：GET /api/v1/auth/me
def get_me(current_user: AuthUser = Depends(get_current_user)):  # 通过Bearer token依赖获取当前登录用户
    """获取当前登录用户信息。"""
    return UserInfoResponse(id=current_user.id, username=current_user.username,  # 构造并返回用户信息响应
                            user_id=current_user.user_id, email=current_user.email, is_active=current_user.is_active)
