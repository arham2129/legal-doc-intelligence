"""Dependency injection for FastAPI endpoints.

Re-exports database session and auth dependencies for convenience.
"""

from __future__ import annotations

from db.session import get_db  # noqa: F401
from security.rbac import get_current_user, require_admin  # noqa: F401
