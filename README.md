# Legal Document Intelligence Platform

RAG-based legal document analysis platform. Ingest large-volume legal documents, retrieve relevant passages via hybrid search, and generate citation-backed answers using Gemini.

## Quick Start

```bash
# 1. Clone and configure
cp .env.example.local .env

# 2. Start everything
docker-compose up --build
```

That's it. No manual migration, no manual seeding, no host dependencies beyond Docker.

## Services

| Service | URL | Description |
|---|---|---|
| Frontend | http://localhost:3000 | Next.js dashboard |
| Backend API | http://localhost:8000 | FastAPI REST API |
| API Docs | http://localhost:8000/docs | Swagger UI |
| PostgreSQL | localhost:5432 | Database |
| Redis | localhost:6379 | Cache + task broker |

## Default Admin Login

- **Email**: admin@legalrag.local
- **Password**: admin123

## API Key Configuration

The system starts fully without API keys. Auth, upload, dashboard, admin panel, settings, and all UI pages work out of the box.

To enable AI features (ingestion + query), add your keys to `.env`:

```env
GEMINI_API_KEY=your-key-here
GOOGLE_CLOUD_PROJECT=your-project-id  # optional, for Document AI OCR
```

## Makefile Commands

```bash
make up          # Start all services
make down        # Stop all services
make logs        # Tail all logs
make logs-backend # Tail backend + celery logs
make reset       # Full reset (destroy volumes + rebuild)
make clean       # Remove everything including images
make status      # Show service health
make shell-backend # Shell into backend container
make shell-db    # PostgreSQL CLI
```

## Architecture

- **Backend**: FastAPI + Celery workers
- **Database**: PostgreSQL 16 + pgvector
- **Vector Store**: FAISS (disk-mapped)
- **Keyword Search**: BM25
- **Embedding**: Google text-embedding-004
- **LLM**: Gemini 2.0 Flash
- **Reranker**: cross-encoder/ms-marco-MiniLM-L-12-v2
- **OCR**: Google Document AI (primary), Tesseract (fallback)
- **Frontend**: Next.js 14 + Tailwind CSS + shadcn/ui

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python ≥3.11 |
| Backend | FastAPI |
| Vector Store | FAISS |
| Keyword Search | rank_bm25 |
| Embeddings | text-embedding-004 |
| LLM | Gemini 2.0 Flash |
| Reranker | cross-encoder/ms-marco-MiniLM-L-12-v2 |
| Database | PostgreSQL 16 + pgvector |
| Cache | Redis 7 |
| Auth | JWT + bcrypt |
| Frontend | Next.js 14 + Tailwind + shadcn/ui |
| Task Queue | Celery + Redis |
| Containerization | Docker Compose |
