"""Auth endpoints — register, login, refresh, password change."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import AppError, AuthError
from core.logging import get_logger
from db.session import get_db
from models.schemas import (
    LoginRequest,
    PasswordChangeRequest,
    RegisterRequest,
    TokenResponse,
)
from models.settings import UserSettings
from models.user import User, UserRole
from security.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_refresh_token_from_cookie,
    hash_password,
    set_refresh_cookie,
    verify_password,
)
from security.rbac import get_current_user

logger = get_logger("api.auth")

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
async def register(
    body: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Register a new user and return access token."""
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == body.email))
    if result.scalar_one_or_none() is not None:
        raise AppError(
            detail="Email already registered",
            code="EMAIL_EXISTS",
            status_code=409,
        )

    # Create user
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        role=UserRole.USER,
    )
    db.add(user)
    await db.flush()

    # Create user settings with defaults
    user_settings = UserSettings(user_id=user.id)
    db.add(user_settings)
    await db.flush()

    # Generate tokens
    access_token = create_access_token(user.id, user.role.value, user.email)
    refresh_token = create_refresh_token(user.id)
    set_refresh_cookie(response, refresh_token)

    logger.info("user_registered", user_id=user.id, email=body.email)

    return TokenResponse(access_token=access_token)


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Login with email/password and return access token."""
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(body.password, user.password_hash):
        raise AuthError(detail="Invalid email or password", code="INVALID_CREDENTIALS")

    access_token = create_access_token(user.id, user.role.value, user.email)
    refresh_token = create_refresh_token(user.id)
    set_refresh_cookie(response, refresh_token)

    logger.info("user_logged_in", user_id=user.id, email=body.email)

    return TokenResponse(access_token=access_token)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Refresh access token using refresh token from cookie."""
    refresh_token_str = get_refresh_token_from_cookie(request)
    payload = decode_token(refresh_token_str)

    if payload.get("type") != "refresh":
        raise AuthError(detail="Invalid token type", code="INVALID_TOKEN_TYPE")

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise AuthError(detail="User not found", code="USER_NOT_FOUND")

    # Rotate tokens
    new_access = create_access_token(user.id, user.role.value, user.email)
    new_refresh = create_refresh_token(user.id)
    set_refresh_cookie(response, new_refresh)

    logger.info("token_refreshed", user_id=user.id)

    return TokenResponse(access_token=new_access)


@router.patch("/password")
async def change_password(
    body: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Change current user's password."""
    if not verify_password(body.current_password, current_user.password_hash):
        raise AuthError(detail="Current password is incorrect", code="INVALID_PASSWORD")

    current_user.password_hash = hash_password(body.new_password)
    db.add(current_user)

    logger.info("password_changed", user_id=current_user.id)

    return {"detail": "Password updated successfully", "code": "PASSWORD_UPDATED"}
