"""FastAPI application factory — CORS, middleware, routers, health check."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from config import settings
from core.exceptions import register_exception_handlers
from core.logging import setup_logging, get_logger
from db.session import engine
from models.schemas import HealthResponse

# Import routers
from api.auth import router as auth_router
from api.documents import router as documents_router
from api.ingestion import router as ingestion_router
from api.query import router as query_router
from api.settings import router as settings_router
from api.admin import router as admin_router

logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — setup and teardown."""
    setup_logging()
    logger.info("application_starting", service="backend")
    yield
    await engine.dispose()
    logger.info("application_shutdown", service="backend")


app = FastAPI(
    title="Legal Document Intelligence",
    description="RAG-based legal document analysis platform",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Exception handlers ─────────────────────────────────────────────────
register_exception_handlers(app)

# ── Routers ─────────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(ingestion_router)
app.include_router(query_router)
app.include_router(settings_router)
app.include_router(admin_router)


# ── Health Check ────────────────────────────────────────────────────────
@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check() -> HealthResponse:
    """Check PostgreSQL, Redis, and FAISS index accessibility."""
    db_status = "ok"
    redis_status = "ok"
    faiss_status = "ok"

    # Check PostgreSQL
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    # Check Redis
    try:
        r = aioredis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.aclose()
    except Exception:
        redis_status = "error"

    # Check FAISS index directory exists
    faiss_dir = settings.FAISS_INDEX_DIR
    if not os.path.isdir(faiss_dir):
        faiss_status = "no_index"

    overall = "healthy" if db_status == "ok" and redis_status == "ok" else "degraded"

    return HealthResponse(
        status=overall,
        database=db_status,
        redis=redis_status,
        faiss=faiss_status,
    )
