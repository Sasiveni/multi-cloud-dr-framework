# Run backend Pytest suite & Terraform validation (safe offline checks)
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }

Write-Host "=== Running Backend Pytest Suite ===" -ForegroundColor Cyan
Push-Location (Join-Path $Root "backend")
try {
    & $Py -m pytest -v
} finally {
    Pop-Location
}

if (Get-Command terraform -ErrorAction SilentlyContinue) {
    Write-Host "`n=== Formatting & Checking Terraform Files ===" -ForegroundColor Cyan
    terraform fmt -check -recursive (Join-Path $Root "infra\terraform")
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Terraform fmt reported formatting suggestions (run 'terraform fmt -recursive infra/terraform')." -ForegroundColor Yellow
    } else {
        Write-Host "Terraform formatting check passed!" -ForegroundColor Green
    }
}

Write-Host "`nAll checks finished." -ForegroundColor Green
