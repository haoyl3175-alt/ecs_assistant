"""种子数据脚本：填充 MySQL + Neo4j 测试数据。

用法:
  python -m db.seed_data                  # 仅 MySQL
  python -m db.seed_data --neo4j          # MySQL + Neo4j
  python -m db.seed_data --clear          # 先清空再插入
"""  # 模块级文档字符串，说明功能和用法

from __future__ import annotations  # 启用延迟注解求值

import argparse  # 导入命令行参数解析模块
import logging  # 导入日志模块
import random  # 导入随机数模块，用于生成随机测试数据
import sys  # 导入系统模块
from datetime import datetime, timedelta  # 导入日期时间和时间差类
from uuid import uuid4  # 导入UUID生成函数

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")  # 配置全局日志格式
logger = logging.getLogger("seed_data")  # 创建当前模块的日志记录器

# ── 配置区 ──
# 用户 ID（需与 auth_user 表匹配）
USER_IDS = {  # 用户名到用户ID的映射字典
    "yanfeng": "u37c87001553b495e",  # 用户yanfeng的ID
    "test": "u23ac19ff43af44c7",  # 用户test的ID
}

# 现有商品 ID（从 sku_info 表复制）
SKU_IDS = [  # 商品ID列表
    "SKU001", "SKU002", "SKU003", "SKU004", "SKU005", "SKU006",  # 前6个商品ID
    "SKU007", "SKU008", "SKU009", "SKU010", "SKU011", "SKU012",  # 后6个商品ID
]


# ============================================================
#  MySQL 数据
# ============================================================

def seed_mysql(clear_first: bool = False, custom_address: tuple | None = None):  # 定义MySQL种子数据填充函数
    """填充 MySQL 测试数据。

    Args:
        clear_first: 是否先清空业务数据。
        custom_address: 自定义收货地址 (name, phone, province, city, district, street)。
    """  # 函数文档字符串
    from app.database.engine import get_session  # 导入数据库会话获取函数

    # 使用数据库会话上下文管理器
    with get_session() as session:  # 获取数据库会话
        # 如果指定清空，先清空所有业务表
        if clear_first:  # 如果指定了清空选项
            _clear_tables(session)  # 调用清空表函数

        # 依次填充各个表的数据
        _seed_region(session)  # 区域数据
        _seed_logistics_company(session)  # 物流公司数据
        _seed_logistics_complaint(session)  # 物流投诉对照数据
        _seed_postsale_reason(session)  # 售后原因数据
        _seed_sku_info(session)  # 商品信息数据
        _seed_auth_user(session)  # 认证用户数据
        _seed_user_info(session)  # 用户信息数据
        _seed_receive_info(session, custom_address=custom_address)  # 收货地址数据
        _seed_orders(session)  # 订单及关联数据

        logger.info("✅ MySQL 种子数据填充完成")  # 记录填充完成日志


def _clear_tables(session):  # 定义清空业务数据表的函数
    """清空业务数据表（保留字典表：order_status, postsale_status, product_category）。

    Args:
        session: 数据库会话对象
    """  # 函数文档字符串
    from sqlalchemy import text  # 导入SQLAlchemy的text函数
    logger.info("清空业务数据...")  # 记录清空日志
    # 需要清空的表列表（按外键依赖顺序）
    tables = [  # 按外键依赖从子表到父表的顺序排列
        "logistics_complaints_record",  # 物流投诉记录表
        "postsale_logistics",  # 售后与物流关联表
        "order_logistics",  # 订单与物流关联表
        "postsale",  # 售后表
        "order_detail",  # 订单明细表
        "sku_info",  # 商品信息表
        "order_info",  # 订单表
        "logistics",  # 物流表
        "receive_info",  # 收货信息表
        "user_info",  # 用户信息表
        "auth_user",  # 认证用户表
        # 字典表（仅在 clear 时清空，seed 会重新填充）
        "region",  # 区域表
        "logistics_company",  # 物流公司表
        "postsale_reason",  # 售后原因表
        "logistics_complaint",  # 物流投诉对照表
    ]
    # 遍历所有表并执行删除操作
    for t in tables:  # 遍历表名列表
        session.execute(text(f"DELETE FROM {t}"))  # 执行删除语句清空表
    logger.info("已清空 %d 张表", len(tables))  # 记录清空结果日志


def _seed_region(session):  # 定义填充省市区数据的函数
    """填充省市区数据。

    Args:
        session: 数据库会话对象
    """  # 函数文档字符串
    from sqlalchemy import text  # 导入SQLAlchemy的text函数
    logger.info("填充 region 表...")  # 记录填充日志
    # 预设的省市区数据（包含多个热门城市）
    regions = [  # 省市区三元组列表
        # 广东
        ("广东省", "广州市", "天河区"), ("广东省", "广州市", "越秀区"), ("广东省", "广州市", "海珠区"),  # 广州三区
        ("广东省", "深圳市", "南山区"), ("广东省", "深圳市", "福田区"), ("广东省", "深圳市", "宝安区"),  # 深圳三区
        # 北京
        ("北京市", "北京市", "朝阳区"), ("北京市", "北京市", "海淀区"), ("北京市", "北京市", "东城区"),  # 北京三区
        # 上海
        ("上海市", "上海市", "浦东新区"), ("上海市", "上海市", "静安区"), ("上海市", "上海市", "徐汇区"),  # 上海三区
        # 浙江
        ("浙江省", "杭州市", "西湖区"), ("浙江省", "杭州市", "滨江区"), ("浙江省", "杭州市", "余杭区"),  # 杭州三区
        # 江苏
        ("江苏省", "南京市", "鼓楼区"), ("江苏省", "南京市", "玄武区"), ("江苏省", "南京市", "江宁区"),  # 南京三区
        # 四川
        ("四川省", "成都市", "武侯区"), ("四川省", "成都市", "锦江区"), ("四川省", "成都市", "高新区"),  # 成都三区
    ]
    # 遍历并插入地区数据（使用INSERT IGNORE避免重复）
    for p, c, d in regions:  # 遍历每个省市区三元组
        session.execute(  # 执行SQL插入语句
            text("INSERT IGNORE INTO region (province, city, district) VALUES (:p, :c, :d)"),  # 使用参数化查询
            {"p": p, "c": c, "d": d},  # 绑定参数
        )
    logger.info("  → %d 条地区记录", len(regions))  # 记录插入结果


def _seed_logistics_company(session):  # 定义填充快递公司数据的函数
    """填充快递公司。"""  # 函数文档字符串
    from sqlalchemy import text  # 导入SQLAlchemy的text函数
    logger.info("填充 logistics_company 表...")  # 记录填充日志
    companies = ["顺丰速运", "中通快递", "圆通速递", "韵达快递", "京东物流", "中国邮政", "德邦物流"]  # 快递公司名称列表
    for c in companies:  # 遍历每个快递公司
        session.execute(  # 执行SQL插入语句
            text("INSERT IGNORE INTO logistics_company (company_name) VALUES (:c)"),  # 使用参数化查询
            {"c": c},  # 绑定参数
        )
    logger.info("  → %d 家快递公司", len(companies))  # 记录插入结果


def _seed_logistics_complaint(session):  # 定义填充物流投诉原因对照表的函数
    """填充物流投诉原因对照表。"""  # 函数文档字符串
    from sqlalchemy import text  # 导入SQLAlchemy的text函数
    logger.info("填充 logistics_complaint 表...")  # 记录填充日志
    complaints = [  # 物流状态和投诉原因的配对列表
        ("已发货", "物流更新不及时"), ("已发货", "配送超时"), ("已发货", "包裹破损"),  # 已发货状态的投诉
        ("已发货", "快递员态度差"), ("已发货", "物流信息异常"),  # 更多已发货投诉
        ("已签收", "未收到货但显示签收"), ("已签收", "包裹破损"), ("已签收", "少件/漏发"),  # 已签收状态的投诉
        ("已签收", "送错地址"), ("已签收", "快递员态度差"),  # 更多已签收投诉
    ]
    for status, complaint in complaints:  # 遍历每个投诉配对
        session.execute(  # 执行SQL插入语句
            text("INSERT IGNORE INTO logistics_complaint (logistics_status, logistics_complaint) VALUES (:s, :c)"),  # 使用参数化查询
            {"s": status, "c": complaint},  # 绑定参数
        )
    logger.info("  → %d 条投诉原因", len(complaints))  # 记录插入结果


def _seed_postsale_reason(session):  # 定义填充售后原因数据的函数
    """填充售后原因。"""  # 函数文档字符串
    from sqlalchemy import text  # 导入SQLAlchemy的text函数
    logger.info("填充 postsale_reason 表...")  # 记录填充日志
    reasons = [  # 售后原因和商品类别的配对列表
        ("质量问题", "电子产品"), ("功能故障", "电子产品"), ("配件缺失", "电子产品"),  # 电子产品售后原因
        ("尺码不合适", "服装"), ("颜色与图片不符", "服装"), ("面料质量问题", "服装"),  # 服装售后原因
        ("保质期问题", "食品"), ("口味不满意", "食品"), ("包装破损", "食品"),  # 食品售后原因
        ("尺寸不符", "家居用品"), ("材质问题", "家居用品"), ("安装问题", "家居用品"),  # 家居用品售后原因
        ("印刷错误", "图书"), ("缺页/破损", "图书"), ("内容与描述不符", "图书"),  # 图书售后原因
        ("性能不达标", "运动器材"), ("配件缺失", "运动器材"), ("不喜欢/不想要了", None),  # 运动器材和其他通用原因
        ("七天无理由退货", None), ("发错货", None), ("商品与描述不符", None),  # 通用售后原因
    ]
    for reason, category in reasons:  # 遍历每个售后原因配对
        session.execute(  # 执行SQL插入语句
            text("INSERT IGNORE INTO postsale_reason (postsale_reason, product_category) VALUES (:r, :c)"),  # 使用参数化查询
            {"r": reason, "c": category},  # 绑定参数
        )
    logger.info("  → %d 条售后原因", len(reasons))  # 记录插入结果


def _seed_sku_info(session):  # 定义填充商品信息数据的函数
    """填充 sku_info 商品表（12 个示例商品）。"""  # 函数文档字符串
    from sqlalchemy import text  # 导入SQLAlchemy的text函数
    logger.info("填充 sku_info 表...")  # 记录填充日志
    products = [  # 商品数据元组列表（ID, 名称, 价格, 库存, 分类）
        ("SKU001", "华为MateBook X Pro 2024",  12999.00, 100, "电子产品"),  # 华为笔记本
        ("SKU002", "iPhone 16 Pro Max",         9999.00, 200, "电子产品"),  # iPhone手机
        ("SKU003", "索尼WH-1000XM5 降噪耳机",   2499.00, 150, "电子产品"),  # 索尼耳机
        ("SKU004", "男士纯棉T恤 白色",           129.00, 500, "服装"),  # 男士T恤
        ("SKU005", "女士连衣裙 夏季新款",         399.00, 300, "服装"),  # 女士连衣裙
        ("SKU006", "三只松鼠坚果礼盒",           188.00, 1000, "食品"),  # 坚果礼盒
        ("SKU007", "进口智利车厘子 2斤装",        99.00, 800, "食品"),  # 车厘子
        ("SKU008", "北欧风实木书桌",            1599.00,  50, "家居用品"),  # 实木书桌
        ("SKU009", "记忆棉乳胶枕",              199.00,  300, "家居用品"),  # 乳胶枕
        ("SKU010", "Python编程从入门到实践",       89.00,  600, "图书"),  # Python编程书
        ("SKU011", "三体全集 刘慈欣",            108.00,  400, "图书"),  # 三体小说
        ("SKU012", "Yonex羽毛球拍 天斧99",     1899.00,   80, "运动器材"),  # 羽毛球拍
    ]
    for sid, name, price, stock, cat in products:  # 遍历每个商品
        session.execute(  # 执行SQL插入语句
            text("""INSERT IGNORE INTO sku_info
                     (sku_id, sku_name, sku_price, sku_category, sku_count)
                     VALUES (:sid, :name, :price, :cat, :stock)"""),  # 使用参数化查询
            {"sid": sid, "name": name, "price": price, "cat": cat, "stock": stock},  # 绑定参数
        )
    logger.info("  → %d 个商品", len(products))  # 记录插入结果


def _seed_auth_user(session):  # 定义填充认证用户数据的函数
    """填充 auth_user 认证用户表，使 seed 用户可直接登录。

    默认密码均为 123456。
    """  # 函数文档字符串
    from app.auth.password import hash_password  # 导入密码哈希函数
    from sqlalchemy import text  # 导入SQLAlchemy的text函数
    logger.info("填充 auth_user 表...")  # 记录填充日志
    auth_users = [  # 认证用户数据元组列表
        ("yanfeng", hash_password("123456"),  # 用户名和密码哈希
         "u37c87001553b495e", "yanfeng@example.com"),  # 用户ID和邮箱
        ("test", hash_password("123456"),  # 用户名和密码哈希
         "u23ac19ff43af44c7", "test@example.com"),  # 用户ID和邮箱
    ]
    for username, pw_hash, uid, email in auth_users:  # 遍历每个认证用户
        # 用原生 INSERT 避免 ORM 自动递增 ID 冲突
        row = session.execute(  # 查询用户是否已存在
            text("SELECT id FROM auth_user WHERE username = :un"),  # 按用户名查询
            {"un": username},  # 绑定参数
        ).first()  # 获取第一行结果
        if row:  # 如果用户已存在
            logger.info("  ⏭  %s 已存在，跳过", username)  # 记录跳过日志
            continue  # 跳过该用户
        session.execute(  # 执行SQL插入语句
            text("""INSERT INTO auth_user (username, password_hash, user_id, email)
                     VALUES (:un, :pw, :uid, :em)"""),  # 使用参数化查询
            {"un": username, "pw": pw_hash, "uid": uid, "em": email},  # 绑定参数
        )
    logger.info("  → 认证用户: yanfeng / test (密码: 123456)")  # 记录插入结果


def _seed_user_info(session):  # 定义填充用户信息数据的函数
    """填充 user_info 表。"""  # 函数文档字符串
    from sqlalchemy import text  # 导入SQLAlchemy的text函数
    logger.info("填充 user_info 表...")  # 记录填充日志
    for name, uid in USER_IDS.items():  # 遍历用户ID映射字典
        session.execute(  # 执行SQL插入语句
            text("INSERT IGNORE INTO user_info (user_id) VALUES (:uid)"),  # 使用参数化查询
            {"uid": uid},  # 绑定参数
        )
    logger.info("  → %d 个用户", len(USER_IDS))  # 记录插入结果


def _input_address() -> tuple:  # 定义交互式输入收货地址的函数
    """交互式输入收货地址。"""  # 函数文档字符串
    print("\n📦 请输入您的收货地址（用于生成订单测试数据）：")  # 打印提示信息
    name = input("  收货人姓名: ").strip()  # 获取收货人姓名并去除首尾空白
    phone = input("  收货人电话: ").strip()  # 获取收货人电话并去除首尾空白
    province = input("  省（如 广东省）: ").strip()  # 获取省份并去除首尾空白
    city = input("  市（如 深圳市）: ").strip()  # 获取城市并去除首尾空白
    district = input("  区（如 南山区）: ").strip()  # 获取区县并去除首尾空白
    street = input("  详细地址: ").strip()  # 获取详细地址并去除首尾空白
    if not all([name, phone, province, city, district, street]):  # 如果任一字段为空
        print("  ⚠️  信息不完整，将使用默认地址")  # 打印警告信息
        return None  # 返回None
    return (name, phone, province, city, district, street)  # 返回地址元组


def _seed_receive_info(session, custom_address: tuple | None = None):  # 定义填充收货地址数据的函数
    """填充收货地址。"""  # 函数文档字符串
    from sqlalchemy import text  # 导入SQLAlchemy的text函数
    logger.info("填充 receive_info 表...")  # 记录填充日志
    addresses = [  # 预设收货地址数据列表
        ("u37c87001553b495e", "严峰", "13800138001", "广东省", "深圳市", "南山区", "科技园南区A栋1201"),  # 严峰深圳地址
        ("u37c87001553b495e", "严峰", "13800138001", "北京市", "北京市", "海淀区", "中关村大街1号院3单元502"),  # 严峰北京地址
        ("u23ac19ff43af44c7", "测试用户", "13900139001", "上海市", "上海市", "浦东新区", "张江高科技园区B座808"),  # 测试用户上海地址
        ("u23ac19ff43af44c7", "测试用户", "13900139001", "浙江省", "杭州市", "西湖区", "文三路478号华星科技大厦"),  # 测试用户杭州地址
    ]

    # 追加用户输入的地址
    if custom_address:  # 如果有自定义地址
        name, phone, prov, city, dist, street = custom_address  # 解包地址元组
        addresses.append(("u23ac19ff43af44c7", name, phone, prov, city, dist, street))  # 将自定义地址追加到列表
        logger.info("  ✅ 已添加自定义地址: %s %s %s%s%s%s", name, phone, prov, city, dist, street)  # 记录自定义地址日志

    for uid, name, phone, prov, city, dist, street in addresses:  # 遍历每个收货地址
        rid = "rec" + uuid4().hex[:16]  # 生成收货信息ID（rec前缀 + UUID前16位）
        session.execute(  # 执行SQL插入语句
            text("""INSERT IGNORE INTO receive_info
                     (receive_id, user_id, receiver_name, receiver_phone,
                      receive_province, receive_city, receive_district, receive_street_address)
                     VALUES (:rid, :uid, :name, :phone, :prov, :city, :dist, :street)"""),  # 使用参数化查询
            {"rid": rid, "uid": uid, "name": name, "phone": phone,  # 绑定参数
             "prov": prov, "city": city, "dist": dist, "street": street},
        )
    logger.info("  → %d 个收货地址", len(addresses))  # 记录插入结果


def _seed_orders(session):  # 定义生成订单测试数据的函数
    """生成订单 + 订单明细 + 物流数据。

    Args:
        session: 数据库会话对象
    """  # 函数文档字符串
    from sqlalchemy import text  # 导入SQLAlchemy的text函数
    logger.info("生成订单数据...")  # 记录生成日志

    # 读取收货地址与用户ID的映射关系
    rows = session.execute(text("SELECT receive_id, user_id FROM receive_info")).all()  # 查询所有收货信息
    user_addresses = {r[1]: r[0] for r in rows}  # 构建用户ID到收货信息ID的映射字典

    # 读取商品信息映射
    rows = session.execute(text("SELECT sku_id, sku_name, sku_price, sku_category FROM sku_info")).all()  # 查询所有商品信息
    sku_map = {r[0]: {"name": r[1], "price": float(r[2]), "cat": r[3]} for r in rows}  # 构建商品ID到商品信息的映射字典

    # 获取当前时间作为订单时间基准
    now = datetime.now()  # 获取当前时间

    # 从已有订单继续编号，避免重复主键
    result = session.execute(  # 查询当前最大订单号
        text("SELECT MAX(CAST(SUBSTRING(order_id, 4) AS UNSIGNED)) FROM order_info")  # 提取订单ID中的数字部分取最大值
    ).scalar()  # 获取标量结果
    order_id_counter = (result or 0) + 1  # 订单ID计数器，从最大值+1开始

    # 订单状态机（所有可能的状态）
    statuses = ["待支付", "待发货", "已发货", "已签收", "已完成", "已取消"]  # 所有订单状态

    # 为每个用户生成订单
    for user_name, user_id in USER_IDS.items():  # 遍历每个用户
        uid = user_id  # 获取用户ID
        # 获取该用户的收货地址
        addr = user_addresses.get(uid)  # 从映射中获取收货信息ID
        if not addr:  # 如果用户没有收货地址
            logger.warning("  %s 无收货地址，跳过", user_name)  # 记录警告日志
            continue  # 跳过该用户

        # 每个用户随机生成 3-5 个订单
        num_orders = random.randint(3, 5)  # 随机生成3-5个订单
        for _ in range(num_orders):  # 循环生成订单
            # 生成订单ID（ORD + 8位数字）
            oid = f"ORD{order_id_counter:08d}"  # 格式化订单ID为ORD+8位数字
            order_id_counter += 1  # 计数器自增

            # 随机选择订单状态
            status = random.choice(statuses)  # 从状态列表中随机选择
            # 根据状态生成对应的时间线
            created = now - timedelta(days=random.randint(1, 60), hours=random.randint(0, 23))  # 随机生成1-60天前的创建时间
            paid = created + timedelta(minutes=random.randint(1, 60)) if status != "待支付" else None  # 非待支付状态生成支付时间
            shipped = paid + timedelta(hours=random.randint(1, 48)) if paid and status in ("已发货", "已签收", "已完成") else None  # 已支付且已发货状态生成发货时间
            delivered = shipped + timedelta(days=random.randint(1, 5)) if shipped and status in ("已签收", "已完成") else None  # 已发货且已签收状态生成签收时间
            completed = delivered + timedelta(days=random.randint(1, 3)) if delivered and status == "已完成" else None  # 已签收且已完成状态生成完成时间

            # 插入订单主表
            session.execute(  # 执行SQL插入语句
                text("""INSERT INTO order_info (order_id, create_time, user_id, receive_id, order_status,
                         payment_time, delivered_time, complete_time)
                        VALUES (:oid, :ct, :uid, :addr, :st, :pt, :dt, :cpt)"""),  # 使用参数化查询
                {"oid": oid, "ct": created, "uid": uid, "addr": addr,  # 绑定参数
                 "st": status, "pt": paid, "dt": delivered, "cpt": completed},
            )

            # 为每个订单随机生成 1-3 个商品明细
            num_items = random.randint(1, 3)  # 随机生成1-3个商品
            for item_idx in range(num_items):  # 循环生成商品明细
                sku = random.choice(SKU_IDS)  # 随机选择商品ID
                sku_data = sku_map[sku]  # 获取商品信息
                qty = random.randint(1, 3)  # 随机生成购买数量1-3
                unit_price = sku_data["price"]  # 获取商品单价
                total = round(unit_price * qty, 2)  # 计算总金额并保留两位小数
                # 50%概率生成0-5%的折扣
                discount = round(total * random.uniform(0, 0.05), 2) if random.random() > 0.5 else 0  # 随机计算折扣金额
                final = round(total - discount, 2)  # 计算实付金额

                # 生成订单明细ID（DTL + 订单后8位 + 序号）
                detail_id = f"DTL{oid[-8:]}{item_idx + 1:02d}"  # 格式化明细ID
                # 插入订单明细表
                session.execute(  # 执行SQL插入语句
                    text("""INSERT INTO order_detail
                             (order_detail_id, order_id, sku_id, sku_name, sku_count,
                              total_amount, final_amount, discount_amount)
                            VALUES (:did, :oid, :sku, :sname, :qty, :total, :final, :disc)"""),  # 使用参数化查询
                    {"did": detail_id, "oid": oid, "sku": sku, "sname": sku_data["name"],  # 绑定参数
                     "qty": qty, "total": total, "final": final, "disc": discount},
                )

            # 如果订单状态为已发货/已签收/已完成，则生成物流信息
            if status in ("已发货", "已签收", "已完成"):  # 如果订单需要物流信息
                log_id = f"LOG{oid[-8:]}"  # 生成物流ID
                # 生成物流跟踪信息（模拟运输过程）
                tracking = (  # 构建物流跟踪文本
                    f"{'%02d' % (shipped.month)}/{'%02d' % (shipped.day)} {'%02d' % (shipped.hour)}:{'%02d' % (shipped.minute)} 已揽收\n"  # 揽收记录
                    f"{'%02d' % (shipped.month)}/{'%02d' % (shipped.day + 1)} 08:00 到达深圳分拣中心\n"  # 到达分拣中心
                    f"{'%02d' % (shipped.month)}/{'%02d' % (shipped.day + 2)} 10:30 到达北京中转站\n"  # 到达中转站
                    f"{'%02d' % (shipped.month)}/{'%02d' % (shipped.day + 3)} 14:00 派送中，预计今日送达"  # 派送中
                )
                # 如果已签收，添加签收记录
                if delivered:  # 如果有签收时间
                    tracking += f"\n{'%02d' % (delivered.month)}/{'%02d' % (delivered.day)} 17:30 已签收"  # 追加签收记录

                # 插入物流表
                session.execute(  # 执行SQL插入语句
                    text("""INSERT INTO logistics
                             (logistics_id, create_time, delivered_time, logistics_tracking, logistics_category)
                            VALUES (:lid, :ct, :dt, :tr, :cat)"""),  # 使用参数化查询
                    {"lid": log_id, "ct": shipped, "dt": delivered,  # 绑定参数
                     "tr": tracking, "cat": None},
                )

                # 建立订单与物流的关联关系
                session.execute(  # 执行SQL插入语句
                    text("INSERT INTO order_logistics (order_id, logistics_id) VALUES (:oid, :lid)"),  # 使用参数化查询
                    {"oid": oid, "lid": log_id},  # 绑定参数
                )

    logger.info("  → 共生成 %d 个订单", order_id_counter - 1)  # 记录生成结果


# ============================================================
#  Neo4j 数据
# ============================================================

def seed_neo4j():  # 定义填充Neo4j知识图谱的函数
    """填充 Neo4j 商品知识图谱。

    创建商品节点和分类节点，并建立商品与分类的归属关系。
    """  # 函数文档字符串
    from app.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USER  # 从配置模块导入Neo4j连接参数
    from neo4j import GraphDatabase  # 导入Neo4j驱动

    logger.info("连接 Neo4j: %s", NEO4J_URI)  # 记录连接日志
    # 创建Neo4j驱动并验证连接
    try:  # 尝试连接Neo4j
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))  # 创建Neo4j驱动实例
        driver.verify_connectivity()  # 验证连接是否成功
    except Exception as e:  # 捕获连接异常
        logger.error("Neo4j 连接失败: %s", e)  # 记录错误日志
        return  # 返回，终止函数

    try:  # 尝试执行数据填充
        # 清空所有现有节点和关系
        driver.execute_query("MATCH (n) DETACH DELETE n", database_=NEO4J_DATABASE)  # 删除所有节点和关系

        # 创建商品分类节点
        categories = {  # 商品分类集合
            "电子产品", "服装", "食品", "家居用品", "图书", "运动器材",  # 6个商品分类
        }
        for cat in categories:  # 遍历每个分类
            driver.execute_query(  # 执行Cypher查询创建节点
                "CREATE (c:Category {name: $name})",  # 创建Category节点
                {"name": cat}, database_=NEO4J_DATABASE,  # 绑定参数并指定数据库
            )

        # 商品数据列表（sku_id, 名称, 价格, 库存, 分类）
        products = [  # 商品数据元组列表
            ("SKU001", "华为MateBook X Pro 2024", 12999.00, 100, "电子产品"),  # 华为笔记本
            ("SKU002", "iPhone 16 Pro Max", 9999.00, 200, "电子产品"),  # iPhone手机
            ("SKU003", "索尼WH-1000XM5 降噪耳机", 2499.00, 150, "电子产品"),  # 索尼耳机
            ("SKU004", "男士纯棉T恤 白色", 129.00, 500, "服装"),  # 男士T恤
            ("SKU005", "女士连衣裙 夏季新款", 399.00, 300, "服装"),  # 女士连衣裙
            ("SKU006", "三只松鼠坚果礼盒", 188.00, 1000, "食品"),  # 坚果礼盒
            ("SKU007", "进口智利车厘子 2斤装", 99.00, 800, "食品"),  # 车厘子
            ("SKU008", "北欧风实木书桌", 1599.00, 50, "家居用品"),  # 实木书桌
            ("SKU009", "记忆棉乳胶枕", 199.00, 300, "家居用品"),  # 乳胶枕
            ("SKU010", "Python编程从入门到实践", 89.00, 600, "图书"),  # Python编程书
            ("SKU011", "三体全集 刘慈欣", 108.00, 400, "图书"),  # 三体小说
            ("SKU012", "Yonex羽毛球拍 天斧99", 1899.00, 80, "运动器材"),  # 羽毛球拍
        ]
        # 为每个商品创建节点并建立与分类的关联关系
        for sku_id, name, price, stock, cat in products:  # 遍历每个商品
            driver.execute_query(  # 执行Cypher查询
                """MERGE (s:SKU {sku_id: $sid})
                   SET s.name = $name, s.price = $price, s.count = $stock
                   WITH s
                   MATCH (c:Category {name: $cat})
                   MERGE (s)-[:BELONG]->(c)""",  # 合并创建SKU节点并建立BELONG关系
                {"sid": sku_id, "name": name, "price": price, "stock": stock, "cat": cat},  # 绑定参数
                database_=NEO4J_DATABASE,  # 指定数据库
            )

        logger.info("✅ Neo4j 种子数据填充完成")  # 记录填充完成日志
    except Exception as e:  # 捕获异常
        logger.error("❌ Neo4j 填充失败: %s", e)  # 记录错误日志
        raise  # 重新抛出异常
    finally:  # 无论成功或失败都执行
        # 确保关闭数据库连接
        driver.close()  # 关闭Neo4j驱动连接


# ============================================================
#  CLI 入口
# ============================================================

def main():  # 定义CLI入口主函数
    """主函数：解析命令行参数并执行种子数据填充"""  # 函数文档字符串
    # 创建命令行参数解析器
    parser = argparse.ArgumentParser(description="数据库种子数据填充工具")  # 创建参数解析器
    parser.add_argument("--neo4j", action="store_true", help="同时填充 Neo4j")  # 添加--neo4j参数
    parser.add_argument("--clear", action="store_true", help="先清空业务数据再填充")  # 添加--clear参数
    parser.add_argument("--prompt-address", action="store_true",  # 添加--prompt-address参数
                        help="交互输入收货地址，用于为测试用户生成真实地址的订单数据")  # 帮助说明
    args = parser.parse_args()  # 解析命令行参数

    # 如果指定了交互输入地址，调用地址输入函数
    custom_address = None  # 初始化自定义地址为None
    if args.prompt_address:  # 如果指定了交互输入地址选项
        custom_address = _input_address()  # 调用交互输入函数

    # 确保Python路径正确（用于导入app模块）
    from pathlib import Path  # 导入路径类
    root = Path(__file__).resolve().parent  # 获取当前脚本所在目录
    backend_dir = root / "backend"  # 拼接后端代码目录
    if backend_dir.exists():  # 如果后端目录存在
        sys.path.insert(0, str(backend_dir))  # 将后端目录添加到Python路径
    sys.path.insert(0, str(root))  # 将项目根目录添加到Python路径

    # 填充MySQL数据
    seed_mysql(clear_first=args.clear, custom_address=custom_address)  # 调用MySQL种子数据填充函数

    # 如果指定了--neo4j，同时填充Neo4j
    if args.neo4j:  # 如果指定了--neo4j选项
        seed_neo4j()  # 调用Neo4j种子数据填充函数

    # 打印数据汇总信息
    print("\n📊 数据汇总:")  # 打印汇总标题
    from sqlalchemy import text as sql_text  # 导入SQLAlchemy的text函数
    from app.database.engine import get_session  # 导入数据库会话获取函数
    # 使用只读会话查询各表行数
    with get_session(read_only=True) as session:  # 获取只读数据库会话
        tables = ["auth_user", "user_info", "region", "sku_info", "logistics_company",  # 需要统计的表名列表（前半部分）
                   "order_info", "order_detail", "logistics", "receive_info",  # 需要统计的表名列表（中间部分）
                   "postsale_reason", "logistics_complaint"]  # 需要统计的表名列表（后半部分）
        for t in tables:  # 遍历每个表
            count = session.execute(sql_text(f"SELECT COUNT(*) FROM {t}")).scalar()  # 查询表行数
            print(f"  {t}: {count} 行")  # 打印表名和行数


if __name__ == "__main__":  # 如果直接运行此脚本
    main()  # 调用主函数
