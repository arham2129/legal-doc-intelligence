"""Seed admin user and system settings — fully idempotent.

Safe to run on every container start. Skips if already exists.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import bcrypt
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# Ensure project root (backend/) is importable regardless of where script is called from
BACKEND_DIR = str(Path(__file__).resolve().parent.parent)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from config import settings


async def seed() -> None:
    """Create admin user + system settings if they don't exist."""
    engine = create_async_engine(settings.DATABASE_URL)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # ── Seed admin user ─────────────────────────────────────────────
        result = await session.execute(
            text("SELECT id FROM users WHERE email = :email"),
            {"email": settings.ADMIN_EMAIL},
        )
        admin_row = result.fetchone()

        if admin_row is None:
            password_hash = bcrypt.hashpw(
                settings.ADMIN_PASSWORD.encode("utf-8"),
                bcrypt.gensalt(rounds=12),
            ).decode("utf-8")

            result = await session.execute(
                text(
                    """
                    INSERT INTO users (email, password_hash, role)
                    VALUES (:email, :password_hash, 'ADMIN')
                    RETURNING id
                    """
                ),
                {"email": settings.ADMIN_EMAIL, "password_hash": password_hash},
            )
            admin_id = result.fetchone()[0]

            # Create user_settings for admin
            await session.execute(
                text(
                    """
                    INSERT INTO user_settings (user_id)
                    VALUES (:user_id)
                    """
                ),
                {"user_id": admin_id},
            )
            await session.commit()
            print(f"[seed] Admin user created: {settings.ADMIN_EMAIL}")
        else:
            print(f"[seed] Admin user already exists: {settings.ADMIN_EMAIL}")

        # ── Seed system settings (singleton) ────────────────────────────
        result = await session.execute(text("SELECT id FROM system_settings WHERE id = 1"))
        if result.fetchone() is None:
            await session.execute(
                text(
                    """
                    INSERT INTO system_settings (
                        id,
                        chunking_target_tokens,
                        chunking_max_tokens,
                        chunking_overlap_tokens,
                        embedding_batch_size,
                        max_upload_size_mb
                    ) VALUES (
                        1,
                        :chunking_target_tokens,
                        :chunking_max_tokens,
                        :chunking_overlap_tokens,
                        :embedding_batch_size,
                        :max_upload_size_mb
                    )
                    """
                ),
                {
                    "chunking_target_tokens": settings.CHUNKING_TARGET_TOKENS,
                    "chunking_max_tokens": settings.CHUNKING_MAX_TOKENS,
                    "chunking_overlap_tokens": settings.CHUNKING_OVERLAP_TOKENS,
                    "embedding_batch_size": settings.EMBEDDING_BATCH_SIZE,
                    "max_upload_size_mb": settings.MAX_UPLOAD_SIZE_MB,
                },
            )
            await session.commit()
            print("[seed] System settings created with defaults from env")
        else:
            print("[seed] System settings already exist")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
