"""Pydantic Settings — validates ALL required vars at startup.

Tier 1 (required): system will not start without these.
Tier 2 (optional): system starts, features degrade at request time.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Tier 1: Required — hard fail on startup if missing ──────────────
    DATABASE_URL: str
    REDIS_URL: str
    CELERY_BROKER_URL: str
    JWT_SECRET: str
    ADMIN_EMAIL: str
    ADMIN_PASSWORD: str

    # ── Tier 2: Optional — features degrade gracefully ──────────────────
    GEMINI_API_KEY: str | None = None
    GOOGLE_CLOUD_PROJECT: str | None = None

    # ── Auth ─────────────────────────────────────────────────────────────
    JWT_ACCESS_EXPIRY_MINUTES: int = 15
    JWT_REFRESH_EXPIRY_DAYS: int = 7

    # ── Ingestion defaults (seeded into system_settings) ────────────────
    EMBEDDING_BATCH_SIZE: int = 100
    CHUNKING_TARGET_TOKENS: int = 400
    CHUNKING_MAX_TOKENS: int = 600
    CHUNKING_OVERLAP_TOKENS: int = 60

    # ── FAISS ────────────────────────────────────────────────────────────
    FAISS_INDEX_DIR: str = "./data/faiss_index"
    FAISS_SHARD_SIZE: int = 500_000

    # ── Cost tracking (USD) ──────────────────────────────────────────────
    OCR_COST_PER_1K_PAGES: float = 1.50
    EMBEDDING_COST_PER_1K_TOKENS: float = 0.00025
    GENERATION_INPUT_COST_PER_1M_TOKENS: float = 0.0375
    GENERATION_OUTPUT_COST_PER_1M_TOKENS: float = 0.15

    # ── Security ─────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: str = "http://localhost:3000"
    MAX_UPLOAD_SIZE_MB: int = 100

    # ── Database sync URL (for Alembic / Celery) ────────────────────────
    @property
    def DATABASE_URL_SYNC(self) -> str:
        return self.DATABASE_URL.replace(
            "postgresql+asyncpg://", "postgresql+psycopg2://"
        ).replace("postgresql://", "postgresql+psycopg2://")

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


settings = Settings()  # type: ignore[call-arg]
