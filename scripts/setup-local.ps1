# Multi-Cloud DR Framework — Local Windows PowerShell Setup
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Venv = Join-Path $Root ".venv"

Write-Host "=== Multi-Cloud DR & Business Continuity Framework: Local Setup ===" -ForegroundColor Cyan

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python is not installed or not in PATH. Install Python 3.10+ first."
}

if (-not (Test-Path $Venv)) {
    Write-Host "[1/4] Creating Python virtual environment at $Venv ..." -ForegroundColor Yellow
    python -m venv $Venv
} else {
    Write-Host "[1/4] Virtual environment already exists." -ForegroundColor Green
}

$Pip = Join-Path $Venv "Scripts\pip.exe"
$Py = Join-Path $Venv "Scripts\python.exe"

Write-Host "[2/4] Installing FastAPI backend dependencies ..." -ForegroundColor Yellow
& $Py -m pip install --upgrade pip --quiet
& $Pip install -r (Join-Path $Backend "requirements.txt") --quiet

$EnvFile = Join-Path $Root ".env"
if (-not (Test-Path $EnvFile)) {
    Write-Host "[3/4] Creating .env from .env.example (safe defaults, no secrets)..." -ForegroundColor Yellow
    Copy-Item (Join-Path $Root ".env.example") $EnvFile
} else {
    Write-Host "[3/4] .env already exists." -ForegroundColor Green
}

Write-Host "[4/4] Checking optional frontend tooling (Node.js)..." -ForegroundColor Yellow
if (Get-Command npm -ErrorAction SilentlyContinue) {
    Push-Location (Join-Path $Root "frontend")
    npm install
    Pop-Location
    Write-Host "Node.js found — React frontend dependencies installed!" -ForegroundColor Green
} else {
    Write-Host "Node.js not installed. No problem! FastAPI serves the full interactive dashboard at http://localhost:8000" -ForegroundColor Cyan
}

Write-Host "`nSetup complete! Run .\scripts\start-dev.ps1 to launch the dashboard." -ForegroundColor Green
