# Safely initialize Git, scan for accidentally committed secrets, and push to GitHub
param(
    [string]$RepoName = "multi-cloud-dr-framework",
    [string]$GitHubUser = "Sasiveni",
    [switch]$Public
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Push-Location $Root

try {
    Write-Host "=== Secret Scan Before Git Commit ===" -ForegroundColor Cyan
    $hits = Select-String -Path (Get-ChildItem -Recurse -File -Exclude "*.example",".gitignore" | Where-Object { $_.FullName -notmatch "\\(\.git|\.venv|node_modules|snapshots)\\" }) -Pattern "AKIA[0-9A-Z]{16}" -ErrorAction SilentlyContinue
    if ($hits) {
        Write-Host "ABORTED: Potential AWS Access Key detected in files!" -ForegroundColor Red
        $hits | ForEach-Object { Write-Host "  $($_.Path):$($_.LineNumber)" -ForegroundColor Red }
        exit 1
    }
    Write-Host "Secret scan passed (no AWS keys detected)." -ForegroundColor Green

    if (-not (Test-Path (Join-Path $Root ".git"))) {
        git init -b main
    }
    git add .
    git status --short

    $status = git status --porcelain
    if ($status) {
        git commit -m "feat: Multi-Cloud Disaster Recovery and Business Continuity Framework"
    }

    Write-Host "`nChecking GitHub CLI login..." -ForegroundColor Yellow
    gh auth status
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Not signed into GitHub CLI. Launching 'gh auth login'..." -ForegroundColor Yellow
        gh auth login
    }

    $visibility = if ($Public) { "--public" } else { "--public" }
    $remoteExists = git remote get-url origin 2>$null
    if (-not $remoteExists) {
        Write-Host "Creating GitHub repo https://github.com/$GitHubUser/$RepoName and pushing..." -ForegroundColor Cyan
        gh repo create "$GitHubUser/$RepoName" $visibility --source=. --remote=origin --push
    } else {
        Write-Host "Pushing to existing origin: $remoteExists" -ForegroundColor Cyan
        git push -u origin main
    }

    Write-Host "`nDone! View your repo at https://github.com/$GitHubUser/$RepoName" -ForegroundColor Green
} finally {
    Pop-Location
}
