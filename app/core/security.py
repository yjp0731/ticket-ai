"""第 10 步：密码哈希（bcrypt）与 JWT 签发 / 校验。

- 密码绝不明文存：hash_password 产出 $2b$ 开头的 bcrypt 串
- JWT 放 Authorization: Bearer <token> 请求头，payload 含 sub(用户名) / role / exp
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app.core.config import settings

# 只声明 bcrypt 一种算法；deprecated="auto" 让旧哈希仍可校验
_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

ALGORITHM = "HS256"


def hash_password(plain: str) -> str:
    """明文密码 -> bcrypt 哈希串（不可逆）"""
    return _pwd.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """校验明文密码是否匹配哈希串"""
    try:
        return _pwd.verify(plain, hashed)
    except (ValueError, TypeError):
        # 哈希串损坏等异常情况一律视为校验失败，不往外抛
        return False


def create_access_token(username: str, role: str) -> str:
    """签发 JWT，有效期 JWT_EXPIRE_MINUTES 分钟"""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": username,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    """校验并解析 JWT；过期 / 签名错 / 损坏都返回 None（由依赖层转成 401）"""
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
