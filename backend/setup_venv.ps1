# setup_venv.ps1 — Creates Python venv and installs all backend dependencies
# Run this ONCE before starting the project for the first time.
# Usage: cd backend; .\setup_venv.ps1

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

$BackendDir = $PSScriptRoot
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Legal Doc Intelligence — Backend Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ── 1. Create virtual environment ─────────────────────────────────────────────
if (-not (Test-Path "$BackendDir\.venv")) {
    Write-Host "[1/4] Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv "$BackendDir\.venv"
    Write-Host "      Done." -ForegroundColor Green
} else {
    Write-Host "[1/4] Virtual environment already exists. Skipping." -ForegroundColor Green
}

# ── 2. Activate venv ───────────────────────────────────────────────────────────
$ActivateScript = "$BackendDir\.venv\Scripts\Activate.ps1"
Write-Host "[2/4] Activating virtual environment..." -ForegroundColor Yellow
& $ActivateScript

# ── 3. Install CPU-only PyTorch first (avoids 3.5 GB CUDA download) ───────────
Write-Host "[3/4] Installing CPU-only PyTorch (this may take a few minutes)..." -ForegroundColor Yellow
pip install --quiet torch --index-url https://download.pytorch.org/whl/cpu

# ── 4. Install all other requirements ─────────────────────────────────────────
Write-Host "[4/4] Installing remaining requirements..." -ForegroundColor Yellow
pip install --quiet -r "$BackendDir\requirements.txt"

Write-Host ""
Write-Host "✅ Setup complete! Now run .\start.ps1 from the project root." -ForegroundColor Green
Write-Host ""
