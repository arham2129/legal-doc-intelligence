"""Alembic environment configuration.

Uses a SYNCHRONOUS engine for migrations (Alembic is sync by design).
The async DATABASE_URL is converted to psycopg2 for migration execution.
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

# Import all models so Alembic can see the metadata
from models import Base  # noqa: F401

# Alembic Config object
config = context.config


def get_sync_database_url() -> str:
    """Get synchronous database URL from environment.

    Converts asyncpg URL to psycopg2 for Alembic's synchronous execution.
    """
    from config import settings

    return settings.DATABASE_URL_SYNC


if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_sync_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode using a sync engine."""
    connectable = create_engine(
        get_sync_database_url(),
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
