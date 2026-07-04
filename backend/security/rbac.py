"""RBAC — Role-based access control with permission dependencies."""

from __future__ import annotations

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import AuthError, ForbiddenError
from db.session import get_db
from models.user import User, UserRole
from security.auth import decode_token


async def get_current_user(
    authorization: str = Header(None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """FastAPI dependency: extract and validate JWT, return User object."""
    if not authorization:
        raise AuthError(detail="Authorization header required", code="NO_AUTH_HEADER")

    if not authorization.startswith("Bearer "):
        raise AuthError(detail="Invalid authorization format. Use: Bearer <token>", code="INVALID_AUTH_FORMAT")

    token = authorization[7:]  # Strip "Bearer "
    payload = decode_token(token)

    if payload.get("type") != "access":
        raise AuthError(detail="Invalid token type", code="INVALID_TOKEN_TYPE")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthError(detail="Invalid token payload", code="INVALID_TOKEN")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise AuthError(detail="User not found", code="USER_NOT_FOUND")

    return user


async def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """FastAPI dependency: require ADMIN role."""
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenError(detail="Admin access required")
    return current_user
