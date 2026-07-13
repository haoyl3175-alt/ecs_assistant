-- ============================================================
-- ecs_assistant 数据库初始化脚本
-- ============================================================
-- 确保客户端使用 UTF-8 编码（防止 Docker 加载时双重编码）
SET NAMES utf8mb4;
-- ============================================================
-- 物流公司表
CREATE TABLE IF NOT EXISTS logistics_company (
    company_name VARCHAR(20) PRIMARY KEY COMMENT '物流公司名称'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='物流公司表';

-- 订单状态表
CREATE TABLE IF NOT EXISTS order_status (
    order_status VARCHAR(20) PRIMARY KEY COMMENT '订单状态',
    status_code INT DEFAULT NULL COMMENT '状态码'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单状态表';

-- 商品类别表
CREATE TABLE IF NOT EXISTS product_category (
    product_category VARCHAR(20) PRIMARY KEY COMMENT '商品类别'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品类别表';

-- 用户信息表
CREATE TABLE IF NOT EXISTS user_info (
    user_id VARCHAR(50) PRIMARY KEY COMMENT '用户ID'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户信息表';

-- 售后状态表
CREATE TABLE IF NOT EXISTS postsale_status (
    postsale_status VARCHAR(20) PRIMARY KEY COMMENT '售后状态',
    is_refund TINYINT(1) NOT NULL COMMENT '是否退款',
    is_return TINYINT(1) NOT NULL COMMENT '是否退货',
    is_exchange TINYINT(1) NOT NULL COMMENT '是否换货',
    status_code INT DEFAULT NULL COMMENT '状态码'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='售后状态表';

-- 物流投诉内容对照表
CREATE TABLE IF NOT EXISTS logistics_complaint (
    logistics_status VARCHAR(20) NOT NULL COMMENT '物流状态',
    logistics_complaint VARCHAR(100) NOT NULL COMMENT '物流投诉内容',
    PRIMARY KEY (logistics_status, logistics_complaint)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='物流投诉内容对照表';

-- 区域表
CREATE TABLE IF NOT EXISTS region (
    province VARCHAR(20) NOT NULL COMMENT '省',
    city VARCHAR(20) NOT NULL COMMENT '市',
    district VARCHAR(20) NOT NULL COMMENT '区',
    PRIMARY KEY (province, city, district)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='区域表';

-- 物流表
CREATE TABLE IF NOT EXISTS logistics (
    logistics_id VARCHAR(50) PRIMARY KEY COMMENT '物流ID',
    create_time TIMESTAMP NOT NULL COMMENT '创建时间',
    delivered_time TIMESTAMP NULL DEFAULT NULL COMMENT '签收时间',
    logistics_tracking VARCHAR(500) DEFAULT NULL COMMENT '物流明细',
    logistics_category ENUM('退货', '换货退货', '换货发货') DEFAULT NULL COMMENT '物流类别'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='物流表';

-- 商品信息表
CREATE TABLE IF NOT EXISTS sku_info (
    sku_id VARCHAR(50) PRIMARY KEY COMMENT '商品ID',
    sku_name VARCHAR(100) NOT NULL COMMENT '商品名称',
    sku_price DECIMAL(10, 2) NOT NULL COMMENT '商品单价',
    sku_category VARCHAR(20) NOT NULL COMMENT '商品类别',
    sku_count INT NOT NULL COMMENT '商品库存',
    INDEX idx_sku_category (sku_category),
    CONSTRAINT fk_sku_category FOREIGN KEY (sku_category) REFERENCES product_category(product_category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品信息表';

-- 收货信息表
CREATE TABLE IF NOT EXISTS receive_info (
    receive_id VARCHAR(50) PRIMARY KEY COMMENT '收货信息ID',
    user_id VARCHAR(50) NOT NULL COMMENT '用户ID',
    receiver_name VARCHAR(50) NOT NULL COMMENT '收货人姓名',
    receiver_phone VARCHAR(50) NOT NULL COMMENT '收货人电话',
    receive_province VARCHAR(50) NOT NULL COMMENT '收货省',
    receive_city VARCHAR(50) NOT NULL COMMENT '收货市',
    receive_district VARCHAR(50) NOT NULL COMMENT '收货区',
    receive_street_address VARCHAR(50) NOT NULL COMMENT '收货详细地址',
    INDEX idx_user_id (user_id),
    INDEX idx_region (receive_province, receive_city, receive_district),
    CONSTRAINT fk_ri_user FOREIGN KEY (user_id) REFERENCES user_info(user_id),
    CONSTRAINT fk_ri_region FOREIGN KEY (receive_province, receive_city, receive_district) REFERENCES region(province, city, district)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='收货信息表';

-- 订单表
CREATE TABLE IF NOT EXISTS order_info (
    order_id VARCHAR(50) PRIMARY KEY COMMENT '订单ID',
    create_time TIMESTAMP NOT NULL COMMENT '创建时间',
    user_id VARCHAR(50) NOT NULL COMMENT '用户ID',
    receive_id VARCHAR(50) NOT NULL COMMENT '收货信息ID',
    order_status VARCHAR(20) NOT NULL COMMENT '订单状态',
    payment_time TIMESTAMP NULL DEFAULT NULL COMMENT '支付时间',
    delivered_time TIMESTAMP NULL DEFAULT NULL COMMENT '签收时间',
    complete_time TIMESTAMP NULL DEFAULT NULL COMMENT '完成时间',
    INDEX idx_user_id (user_id),
    INDEX idx_receive_id (receive_id),
    INDEX idx_order_status (order_status),
    CONSTRAINT fk_oi_user FOREIGN KEY (user_id) REFERENCES user_info(user_id),
    CONSTRAINT fk_oi_receive FOREIGN KEY (receive_id) REFERENCES receive_info(receive_id),
    CONSTRAINT fk_oi_status FOREIGN KEY (order_status) REFERENCES order_status(order_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单表';

-- 订单明细表
CREATE TABLE IF NOT EXISTS order_detail (
    order_detail_id VARCHAR(50) PRIMARY KEY COMMENT '订单明细ID',
    order_id VARCHAR(50) NOT NULL COMMENT '订单ID',
    sku_id VARCHAR(50) NOT NULL COMMENT '商品ID',
    sku_name VARCHAR(100) NOT NULL COMMENT '商品名称',
    sku_count INT NOT NULL COMMENT '商品数量',
    total_amount DECIMAL(10, 2) NOT NULL COMMENT '总计金额',
    final_amount DECIMAL(10, 2) NOT NULL COMMENT '实付金额',
    discount_amount DECIMAL(10, 2) DEFAULT 0.00 COMMENT '优惠金额',
    INDEX idx_order_id (order_id),
    INDEX idx_sku_id (sku_id),
    CONSTRAINT fk_od_order FOREIGN KEY (order_id) REFERENCES order_info(order_id),
    CONSTRAINT fk_od_sku FOREIGN KEY (sku_id) REFERENCES sku_info(sku_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单明细表';

-- 订单与物流关联表
CREATE TABLE IF NOT EXISTS order_logistics (
    order_id VARCHAR(50) NOT NULL COMMENT '订单ID',
    logistics_id VARCHAR(50) NOT NULL COMMENT '物流ID',
    PRIMARY KEY (order_id, logistics_id),
    INDEX idx_logistics_id (logistics_id),
    CONSTRAINT fk_ol_order FOREIGN KEY (order_id) REFERENCES order_info(order_id),
    CONSTRAINT fk_ol_logistics FOREIGN KEY (logistics_id) REFERENCES logistics(logistics_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单与物流关联表';

-- 售后表
CREATE TABLE IF NOT EXISTS postsale (
    postsale_id VARCHAR(50) PRIMARY KEY COMMENT '售后ID',
    create_time TIMESTAMP NOT NULL COMMENT '创建时间',
    order_detail_id VARCHAR(50) NOT NULL COMMENT '订单明细ID',
    postsale_reason VARCHAR(500) NOT NULL COMMENT '售后原因',
    postsale_status VARCHAR(20) NOT NULL COMMENT '售后状态',
    receive_id VARCHAR(50) NOT NULL COMMENT '收货信息ID',
    complete_time TIMESTAMP NULL DEFAULT NULL COMMENT '完成时间',
    refund_amount DECIMAL(10, 2) DEFAULT 0.00 COMMENT '退款金额',
    postsale_type ENUM('退款', '退货', '换货') DEFAULT NULL COMMENT '售后类型',
    INDEX idx_order_detail_id (order_detail_id),
    INDEX idx_postsale_status (postsale_status),
    INDEX idx_receive_id (receive_id),
    CONSTRAINT fk_ps_order_detail FOREIGN KEY (order_detail_id) REFERENCES order_detail(order_detail_id),
    CONSTRAINT fk_ps_status FOREIGN KEY (postsale_status) REFERENCES postsale_status(postsale_status),
    CONSTRAINT fk_ps_receive FOREIGN KEY (receive_id) REFERENCES receive_info(receive_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='售后表';

-- 售后与物流关联表
CREATE TABLE IF NOT EXISTS postsale_logistics (
    postsale_id VARCHAR(50) NOT NULL COMMENT '售后ID',
    logistics_id VARCHAR(50) NOT NULL COMMENT '物流ID',
    PRIMARY KEY (postsale_id, logistics_id),
    INDEX idx_logistics_id (logistics_id),
    CONSTRAINT fk_pl_postsale FOREIGN KEY (postsale_id) REFERENCES postsale(postsale_id),
    CONSTRAINT fk_pl_logistics FOREIGN KEY (logistics_id) REFERENCES logistics(logistics_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='售后与物流关联表';

-- 售后原因表
CREATE TABLE IF NOT EXISTS postsale_reason (
    postsale_reason VARCHAR(100) PRIMARY KEY COMMENT '售后原因',
    product_category VARCHAR(20) DEFAULT NULL COMMENT '商品类别',
    INDEX idx_product_category (product_category),
    CONSTRAINT fk_pr_category FOREIGN KEY (product_category) REFERENCES product_category(product_category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='售后原因表';

-- 物流投诉记录表
CREATE TABLE IF NOT EXISTS logistics_complaints_record (
    record_id BIGINT PRIMARY KEY COMMENT '投诉记录ID',
    logistics_id VARCHAR(50) NOT NULL COMMENT '物流ID',
    logistics_complaint VARCHAR(500) NOT NULL COMMENT '物流投诉内容',
    complaint_time TIMESTAMP NOT NULL COMMENT '投诉时间',
    user_id VARCHAR(50) NOT NULL COMMENT '用户ID',
    INDEX idx_user_id (user_id),
    INDEX idx_logistics_id (logistics_id),
    CONSTRAINT fk_lcr_user FOREIGN KEY (user_id) REFERENCES user_info(user_id),
    CONSTRAINT fk_lcr_logistics FOREIGN KEY (logistics_id) REFERENCES logistics(logistics_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='物流投诉记录表';

-- ============================================================
-- 初始数据
-- ============================================================
INSERT IGNORE INTO order_status (order_status, status_code) VALUES
('待支付', 0), ('待发货', 1), ('已发货', 2), ('已签收', 3), ('已完成', 4), ('已取消', 5), ('售后中', 6);

INSERT IGNORE INTO postsale_status (postsale_status, is_refund, is_return, is_exchange, status_code) VALUES
('待审核', 0, 0, 0, 0), ('审核通过', 0, 0, 0, 1), ('审核不通过', 0, 0, 0, 2),
('待退款', 1, 0, 0, 3), ('已退款', 1, 0, 0, 4),
('待退货', 0, 1, 0, 5), ('退货中', 0, 1, 0, 6), ('已退货', 0, 1, 0, 7),
('待换货', 0, 0, 1, 8), ('换货中', 0, 0, 1, 9), ('已换货', 0, 0, 1, 10),
('已完成', 0, 0, 0, 11);

INSERT IGNORE INTO product_category (product_category) VALUES
('电子产品'), ('服装'), ('食品'), ('家居用品'), ('图书'), ('运动器材');

-- 认证用户表
CREATE TABLE IF NOT EXISTS auth_user (
    id BIGINT NOT NULL AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL,
    password_hash VARCHAR(128) NOT NULL,
    user_id VARCHAR(50) NOT NULL,
    email VARCHAR(100) DEFAULT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY (username),
    UNIQUE KEY (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='认证用户表';
