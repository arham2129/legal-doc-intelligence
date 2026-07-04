"""Settings endpoints — user settings and admin system settings."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.logging import get_logger
from db.session import get_db
from models.schemas import (
    SystemSettingsResponse,
    SystemSettingsUpdateRequest,
    UserSettingsResponse,
    UserSettingsUpdateRequest,
)
from models.settings import SystemSettings, UserSettings
from models.user import User
from security.rbac import get_current_user, require_admin

logger = get_logger("api.settings")

router = APIRouter(tags=["settings"])


@router.get("/settings", response_model=UserSettingsResponse)
async def get_user_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserSettingsResponse:
    """Get current user's settings."""
    result = await db.execute(
        select(UserSettings).where(UserSettings.user_id == current_user.id)
    )
    user_settings = result.scalar_one_or_none()

    if user_settings is None:
        # Create default settings if missing
        user_settings = UserSettings(user_id=current_user.id)
        db.add(user_settings)
        await db.flush()

    return UserSettingsResponse.model_validate(user_settings)


@router.patch("/settings", response_model=UserSettingsResponse)
async def update_user_settings(
    body: UserSettingsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserSettingsResponse:
    """Update current user's settings (partial update)."""
    result = await db.execute(
        select(UserSettings).where(UserSettings.user_id == current_user.id)
    )
    user_settings = result.scalar_one_or_none()

    if user_settings is None:
        user_settings = UserSettings(user_id=current_user.id)
        db.add(user_settings)
        await db.flush()

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user_settings, field, value)

    db.add(user_settings)
    await db.flush()

    logger.info("user_settings_updated", user_id=current_user.id, fields=list(update_data.keys()))

    return UserSettingsResponse.model_validate(user_settings)


@router.get("/admin/settings", response_model=SystemSettingsResponse)
async def get_admin_settings(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> SystemSettingsResponse:
    """Get system settings (admin only)."""
    result = await db.execute(select(SystemSettings).where(SystemSettings.id == 1))
    system_settings = result.scalar_one_or_none()

    if system_settings is None:
        system_settings = SystemSettings(id=1)
        db.add(system_settings)
        await db.flush()

    return SystemSettingsResponse.model_validate(system_settings)


@router.patch("/admin/settings", response_model=SystemSettingsResponse)
async def update_admin_settings(
    body: SystemSettingsUpdateRequest,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> SystemSettingsResponse:
    """Update system settings (admin only). Changes take effect on next request."""
    result = await db.execute(select(SystemSettings).where(SystemSettings.id == 1))
    system_settings = result.scalar_one_or_none()

    if system_settings is None:
        system_settings = SystemSettings(id=1)
        db.add(system_settings)
        await db.flush()

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(system_settings, field, value)

    db.add(system_settings)
    await db.flush()

    logger.info(
        "system_settings_updated",
        admin_id=admin.id,
        fields=list(update_data.keys()),
    )

    return SystemSettingsResponse.model_validate(system_settings)
