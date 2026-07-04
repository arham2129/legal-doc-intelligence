"""SQLAlchemy model base and imports."""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


# Import all models so Alembic can discover them
from models.user import User, UserRole  # noqa: E402, F401
from models.document import Document, DocumentStatus, Chunk  # noqa: E402, F401
from models.query_log import QueryLog  # noqa: E402, F401
from models.cost_event import CostEvent  # noqa: E402, F401
from models.settings import UserSettings, SystemSettings  # noqa: E402, F401
