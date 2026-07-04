"""JWT creation/validation and password hashing."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Request, Response

from config import settings
from core.exceptions import AuthError


ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Hash a password using bcrypt with cost factor 12."""
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(rounds=12),
    ).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its bcrypt hash."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(user_id: str, role: str, email: str = "") -> str:
    """Create a JWT access token (short-lived)."""
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.JWT_ACCESS_EXPIRY_MINUTES
    )
    payload = {
        "sub": user_id,
        "role": role,
        "email": email,
        "type": "access",
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGORITHM)


def create_refresh_token(user_id: str) -> str:
    """Create a JWT refresh token (long-lived)."""
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.JWT_REFRESH_EXPIRY_DAYS
    )
    payload = {
        "sub": user_id,
        "type": "refresh",
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise AuthError(detail="Token has expired", code="TOKEN_EXPIRED")
    except jwt.InvalidTokenError:
        raise AuthError(detail="Invalid token", code="INVALID_TOKEN")


def set_refresh_cookie(response: Response, refresh_token: str) -> None:
    """Set refresh token as HttpOnly cookie."""
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=False,  # Set True in production with HTTPS
        samesite="lax",
        max_age=settings.JWT_REFRESH_EXPIRY_DAYS * 86400,
        path="/auth/refresh",
    )


def get_refresh_token_from_cookie(request: Request) -> str:
    """Extract refresh token from HttpOnly cookie."""
    token = request.cookies.get("refresh_token")
    if not token:
        raise AuthError(detail="Refresh token not found", code="NO_REFRESH_TOKEN")
    return token
