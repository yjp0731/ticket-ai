"""第 10 步：认证与权限依赖。

- get_current_user：从 Authorization: Bearer <token> 解析 JWT，返回当前用户
- require_role([...])：生成"角色必须在白名单里"的依赖，签名上一眼可见权限要求
"""
from __future__ import annotations

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db import get_db
from app.models.user import User

# auto_error=False：没带 token 时不自动抛 403，交给 get_current_user 统一返回 401
bearer_scheme = HTTPBearer(auto_error=False)

CREDENTIALS_EXCEPTION = HTTPException(
    status_code=401,
    detail="未认证或凭证无效",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """解析 Bearer token，返回当前用户；缺失/过期/用户失效一律 401。"""
    if credentials is None or not credentials.credentials:
        raise CREDENTIALS_EXCEPTION

    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise CREDENTIALS_EXCEPTION

    # JWT 的 sub 存的是用户名
    username = payload.get("sub")
    if not username:
        raise CREDENTIALS_EXCEPTION
    user = db.execute(select(User).where(User.username == username)).scalar_one_or_none()
    if user is None or not user.is_active:
        raise CREDENTIALS_EXCEPTION
    return user


def require_role(roles: list[str]):
    """生成依赖：当前用户角色必须在 roles 白名单内，否则 403。"""
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="权限不足")
        return user

    return checker
