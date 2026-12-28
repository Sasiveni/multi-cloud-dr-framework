# Start Multi-Cloud DR Dashboard & FastAPI Backend
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Py = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Py)) {
    $Py = "python"
}

Write-Host "=== Starting Multi-Cloud DR & Business Continuity Framework ===" -ForegroundColor Cyan
Write-Host "Dashboard URL : http://localhost:8000" -ForegroundColor Green
Write-Host "Swagger API   : http://localhost:8000/docs" -ForegroundColor Green
Write-Host "Press Ctrl+C to stop.`n" -ForegroundColor Yellow

Push-Location $Backend
try {
    & $Py -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
} finally {
    Pop-Location
}
