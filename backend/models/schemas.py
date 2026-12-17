"""Pydantic request/response schemas for all endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


# ── Auth ────────────────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


# ── Documents ───────────────────────────────────────────────────────────
class DocumentResponse(BaseModel):
    id: str
    title: str
    filename_original: str
    page_count: int | None = None
    status: str
    error_message: str | None = None
    file_size_bytes: int | None = None
    mime_type: str | None = None
    created_at: datetime
    updated_at: datetime
    chunk_count: int = 0

    model_config = {"from_attributes": True}


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    page_count: int | None = None
    status: str
    job_id: str | None = None


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
    total: int


# ── Ingestion ───────────────────────────────────────────────────────────
class IngestionStartRequest(BaseModel):
    document_ids: list[str] = Field(default_factory=list)


class IngestionStatusResponse(BaseModel):
    job_id: str
    status: str
    documents_total: int = 0
    documents_processed: int = 0
    documents_failed: int = 0
    chunks_created: int = 0
    started_at: datetime | None = None
    completed_at: datetime | None = None
    errors: list[str] = Field(default_factory=list)


# ── Query ───────────────────────────────────────────────────────────────
class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    max_sources: int = Field(default=10, ge=1, le=50)
    document_ids: list[str] | None = None


class SourceInfo(BaseModel):
    index: int
    chunk_id: str
    document_id: str
    document_title: str
    section_heading: str | None = None
    page_numbers: list[int] | None = None
    text_excerpt: str
    relevance_score: float


class TimingsInfo(BaseModel):
    query_rewrite_ms: int = 0
    faiss_search_ms: int = 0
    bm25_search_ms: int = 0
    rrf_merge_ms: int = 0
    rerank_ms: int = 0
    generation_ms: int = 0
    total_ms: int = 0


class CostInfo(BaseModel):
    embedding_usd: float = 0.0
    generation_usd: float = 0.0
    total_usd: float = 0.0


class QueryResponse(BaseModel):
    query_id: str
    answer: str
    sources: list[SourceInfo]
    query_variants: list[str]
    timings: TimingsInfo
    cost: CostInfo
    cached: bool = False


class QueryDebugResponse(BaseModel):
    query_id: str
    original_query: str
    query_variants: list[str]
    stages: dict
    timings: dict
    cost: dict


# ── Settings ────────────────────────────────────────────────────────────
class UserSettingsResponse(BaseModel):
    default_max_sources: int = 10
    theme: str = "light"
    notify_ingestion_complete: bool = True

    model_config = {"from_attributes": True}


class UserSettingsUpdateRequest(BaseModel):
    default_max_sources: int | None = None
    theme: str | None = None
    notify_ingestion_complete: bool | None = None


class SystemSettingsResponse(BaseModel):
    chunking_target_tokens: int
    chunking_max_tokens: int
    chunking_overlap_tokens: int
    retrieval_top_k: int
    rerank_top_n: int
    max_sources: int
    enable_query_rewriting: bool
    enable_reranker: bool
    cache_ttl_seconds: int
    embedding_batch_size: int
    cost_limit_usd: float | None
    max_upload_size_mb: int
    allowed_mime_types: list[str]

    model_config = {"from_attributes": True}


class SystemSettingsUpdateRequest(BaseModel):
    chunking_target_tokens: int | None = None
    chunking_max_tokens: int | None = None
    chunking_overlap_tokens: int | None = None
    retrieval_top_k: int | None = None
    rerank_top_n: int | None = None
    max_sources: int | None = None
    enable_query_rewriting: bool | None = None
    enable_reranker: bool | None = None
    cache_ttl_seconds: int | None = None
    embedding_batch_size: int | None = None
    cost_limit_usd: float | None = Field(default=None)
    max_upload_size_mb: int | None = None
    allowed_mime_types: list[str] | None = None


# ── Admin ───────────────────────────────────────────────────────────────
class AdminStatsResponse(BaseModel):
    total_documents: int
    total_chunks: int
    documents_processing: int
    documents_failed: int
    total_queries: int
    total_users: int


class CostSummaryResponse(BaseModel):
    period: str = "all_time"
    ocr_cost_usd: float = 0.0
    embedding_cost_usd: float = 0.0
    generation_cost_usd: float = 0.0
    total_cost_usd: float = 0.0
    avg_cost_per_document_usd: float = 0.0
    avg_cost_per_query_usd: float = 0.0
    documents_processed: int = 0
    queries_served: int = 0


class HealthResponse(BaseModel):
    status: str
    database: str
    redis: str
    faiss: str
