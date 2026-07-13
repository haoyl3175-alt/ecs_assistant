"""密码哈希工具。"""

from __future__ import annotations  # 启用延迟注解求值

import bcrypt  # 导入bcrypt密码哈希库，提供安全的密码单向哈希和验证


def hash_password(plain: str) -> str:  # 密码哈希函数：将明文密码转为哈希值
    """对明文密码进行哈希处理。"""
    # 使用bcrypt生成盐值并对密码进行哈希
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")  # 编码明文、生成随机盐、哈希、解码回字符串


def verify_password(plain: str, hashed: str) -> bool:  # 密码验证函数：比对明文与哈希值
    """验证明文密码与哈希值是否匹配。"""
    # 使用bcrypt验证密码
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))  # 将明文和哈希均编码为字节后比对，返回True/False
