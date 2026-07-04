# start.ps1 — Full project launcher (No Docker required)
# Starts: PostgreSQL, Redis, FastAPI backend, Celery worker, Next.js frontend
# Usage: .\start.ps1 from the project root

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

$ProjectRoot  = $PSScriptRoot
$BackendDir   = Join-Path $ProjectRoot "backend"
$FrontendDir  = Join-Path $ProjectRoot "frontend"
$VenvPython   = Join-Path $BackendDir ".venv\Scripts\python.exe"
$VenvActivate = Join-Path $BackendDir ".venv\Scripts\Activate.ps1"
$RedisExe     = "C:\Redis\redis-server.exe"

Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "  Legal Document Intelligence — Starting Up" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host ""

# ── 0. Check venv exists ───────────────────────────────────────────────────────
if (-not (Test-Path $VenvPython)) {
    Write-Host "❌  Python virtual environment not found." -ForegroundColor Red
    Write-Host "    Please run this first:" -ForegroundColor Yellow
    Write-Host "      cd backend; .\setup_venv.ps1" -ForegroundColor White
    exit 1
}

# ── 1. Start PostgreSQL ────────────────────────────────────────────────────────
Write-Host "[1/6] Checking PostgreSQL service..." -ForegroundColor Yellow
$pgRunning = Get-Process -Name "postgres" -ErrorAction SilentlyContinue
if ($null -eq $pgRunning) {
    Write-Host "      ⚠️  PostgreSQL process 'postgres' not found." -ForegroundColor Red
    Write-Host "         Please start PostgreSQL using pg_ctl or Services." -ForegroundColor Yellow
    exit 1
}
Write-Host "      ✅ PostgreSQL running." -ForegroundColor Green

# ── 2. Create DB user and database if they don't exist ────────────────────────
Write-Host "[2/6] Ensuring database 'legal_rag' and user 'legal_user' exist..." -ForegroundColor Yellow
$pgBin = "C:\Program Files\PostgreSQL\17\bin"
$psqlExe = Join-Path $pgBin "psql.exe"
$env:PGPASSWORD = "postgres"

# Create the role if missing
& $psqlExe -U postgres -tc "SELECT 1 FROM pg_roles WHERE rolname='legal_user'" 2>$null |
    Select-String "1" -Quiet | Out-Null
$roleExists = (& $psqlExe -U postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='legal_user'" 2>$null).Trim()
if ($roleExists -ne "1") {
    & $psqlExe -U postgres -c "CREATE USER legal_user WITH PASSWORD 'localdev123';" 2>$null | Out-Null
    Write-Host "      Created user 'legal_user'." -ForegroundColor Green
}

# Enable pgvector + pgcrypto extensions on the default postgres db (needed for CREATE EXTENSION)
$dbExists = (& $psqlExe -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname='legal_rag'" 2>$null).Trim()
if ($dbExists -ne "1") {
    & $psqlExe -U postgres -c "CREATE DATABASE legal_rag OWNER legal_user;" 2>$null | Out-Null
    Write-Host "      Created database 'legal_rag'." -ForegroundColor Green
}

# Ensure pgvector and pgcrypto extensions exist
$env:PGPASSWORD = "localdev123"
& $psqlExe -U legal_user -d legal_rag -c "CREATE EXTENSION IF NOT EXISTS vector; CREATE EXTENSION IF NOT EXISTS pgcrypto;" 2>$null | Out-Null
Write-Host "      ✅ Database ready." -ForegroundColor Green

# ── 3. Start Redis ─────────────────────────────────────────────────────────────
Write-Host "[3/6] Starting Redis..." -ForegroundColor Yellow
$redisRunning = Get-Process -Name "redis-server" -ErrorAction SilentlyContinue
if ($null -eq $redisRunning) {
    if (Test-Path $RedisExe) {
        Start-Process -FilePath $RedisExe -WindowStyle Hidden
        Start-Sleep -Seconds 2
        Write-Host "      ✅ Redis started." -ForegroundColor Green
    } else {
        Write-Host "      ⚠️  redis-server.exe not found at $RedisExe" -ForegroundColor Red
        Write-Host "         Download from: https://github.com/microsoftarchive/redis/releases" -ForegroundColor Yellow
        exit 1
    }
} else {
    Write-Host "      ✅ Redis already running." -ForegroundColor Green
}

# ── 4. Run Alembic migrations ──────────────────────────────────────────────────
Write-Host "[4/6] Running database migrations..." -ForegroundColor Yellow
Push-Location $BackendDir
& $VenvActivate
& $VenvPython -m alembic upgrade head
if ($LASTEXITCODE -ne 0) {
    Write-Host "      ❌ Migrations failed. Check output above." -ForegroundColor Red
    Pop-Location
    exit 1
}

# Seed admin user
Write-Host "      Seeding admin user..." -ForegroundColor Yellow
& $VenvPython scripts/seed_admin.py
Pop-Location
Write-Host "      ✅ Migrations and seed complete." -ForegroundColor Green

# ── 5. Ensure FAISS data dir exists ───────────────────────────────────────────
$faissDir = Join-Path $BackendDir "data\faiss_index"
$uploadsDir = Join-Path $BackendDir "data\uploads"
New-Item -ItemType Directory -Force -Path $faissDir | Out-Null
New-Item -ItemType Directory -Force -Path $uploadsDir | Out-Null

# ── 6. Launch services in separate terminal windows ───────────────────────────
Write-Host "[5/6] Launching backend services..." -ForegroundColor Yellow

# Celery worker
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$BackendDir'; Write-Host '=== Celery Worker ===' -ForegroundColor Cyan; .\.venv\Scripts\python.exe -m celery -A services.ingestion worker --loglevel=info --concurrency=2 --pool=solo"
) -WindowStyle Normal

Start-Sleep -Seconds 2

# FastAPI backend
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$BackendDir'; Write-Host '=== FastAPI Backend (http://localhost:8000) ===' -ForegroundColor Cyan; .\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"
) -WindowStyle Normal

Start-Sleep -Seconds 4

# Frontend
Write-Host "[6/6] Launching Next.js frontend..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$FrontendDir'; Write-Host '=== Next.js Frontend (http://localhost:3000) ===' -ForegroundColor Cyan; npm.cmd run dev"
) -WindowStyle Normal

Write-Host ""
Write-Host "=============================================" -ForegroundColor Green
Write-Host "  ✅ All services launched!" -ForegroundColor Green
Write-Host "=============================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Frontend :  http://localhost:3000" -ForegroundColor White
Write-Host "  Backend  :  http://localhost:8000" -ForegroundColor White
Write-Host "  API Docs :  http://localhost:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "  Login    :  admin@legalrag.local / admin123" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Three terminal windows have opened for:" -ForegroundColor Gray
Write-Host "    • Celery Worker" -ForegroundColor Gray
Write-Host "    • FastAPI Backend" -ForegroundColor Gray
Write-Host "    • Next.js Frontend" -ForegroundColor Gray
Write-Host ""
