# End-to-End Verification Script for Multi-Cloud DR & Business Continuity Framework
# Safe read-only checks (does not create paid cloud resources or modify your orders/failover state)
param(
    [string]$ApiUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
Push-Location $Root

$results = New-Object System.Collections.Generic.List[object]
function Add-Check($Name, $Status, $Detail) {
    $results.Add([pscustomobject]@{ Check = $Name; Status = $Status; Detail = $Detail })
    $color = switch ($Status) {
        "PASS" { "Green" }
        "WARN" { "Yellow" }
        default { "Red" }
    }
    Write-Host ("[{0}] {1} - {2}" -f $Status, $Name, $Detail) -ForegroundColor $color
}

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "  Multi-Cloud DR & Business Continuity — Full Health Check" -ForegroundColor Cyan
Write-Host "============================================================`n" -ForegroundColor Cyan

# 1. Core Files & Deliverables
$required = @(
    "README.md",
    "docker-compose.yml",
    ".github\workflows\ci.yml",
    "backend\app\main.py",
    "backend\app\static\index.html",
    "frontend\src\App.tsx",
    "infra\sql\init.sql",
    "infra\terraform\aws\main.tf",
    "infra\terraform\azure\main.tf",
    "docs\architecture.svg",
    "docs\CAPSTONE_REPORT.md",
    "docs\BUSINESS_CONTINUITY_PLAN.md",
    "docs\PRESENTATION_OUTLINE.md",
    "docs\VIVA_QA.md"
)
$missing = @($required | Where-Object { -not (Test-Path (Join-Path $Root $_)) })
if ($missing.Count -eq 0) {
    Add-Check "Project Files" "PASS" "All $($required.Count)/$($required.Count) core files & deliverables present"
} else {
    Add-Check "Project Files" "FAIL" "Missing: $($missing -join ', ')"
}

# 2. Secret Scan
$scanFiles = Get-ChildItem -Recurse -File | Where-Object {
    $_.FullName -notmatch "\\(\.git|\.venv|node_modules|snapshots)\\" -and $_.Name -ne ".env"
}
$secretHits = $scanFiles | Select-String -Pattern "AKIA[0-9A-Z]{16}" -ErrorAction SilentlyContinue
if ($secretHits) {
    Add-Check "Secret Scan" "FAIL" "Found potential AWS key pattern in $($secretHits.Count) location(s)"
} else {
    Add-Check "Secret Scan" "PASS" "Zero AWS access key patterns found in repo"
}

# 3. Git & GitHub Remote
$remotes = @(git remote 2>$null)
$branch = (git rev-parse --abbrev-ref HEAD 2>$null)
$commit = (git log -1 --oneline 2>$null)
if ($remotes -contains "origin") {
    $originUrl = git remote get-url origin 2>$null
    Add-Check "Git Remote" "PASS" "$branch -> $originUrl ($commit)"
} else {
    Add-Check "Git Remote" "WARN" "Local commit exists ($commit); no origin remote configured"
}

# 4. .env Presence & GitIgnore Protection
$envIgnored = git check-ignore .env 2>$null
if (Test-Path ".env") {
    if ($envIgnored) {
        Add-Check "Local .env" "PASS" ".env exists and is safely ignored by Git"
    } else {
        Add-Check "Local .env" "FAIL" ".env exists and is NOT ignored by Git!"
    }
} else {
    Add-Check "Local .env" "WARN" ".env missing (copy from .env.example to customize)"
}

# 5. PowerShell Script Syntax
$psErrors = @()
Get-ChildItem (Join-Path $Root "scripts\*.ps1") | ForEach-Object {
    $errs = $null
    [System.Management.Automation.Language.Parser]::ParseFile($_.FullName, [ref]$null, [ref]$errs) | Out-Null
    if ($errs -and $errs.Count -gt 0) { $psErrors += $_.Name }
}
if ($psErrors.Count -eq 0) {
    Add-Check "PowerShell Scripts" "PASS" "All scripts passed syntax parser"
} else {
    Add-Check "PowerShell Scripts" "FAIL" "Syntax errors in: $($psErrors -join ', ')"
}

# 6. Backend Pytest Suite
$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }
Push-Location (Join-Path $Root "backend")
$pytestOut = & $Py -m pytest -q 2>&1
$pytestExit = $LASTEXITCODE
Pop-Location
if ($pytestExit -eq 0) {
    $summaryLine = ($pytestOut | Where-Object { $_ -match "\d+ passed" } | Select-Object -Last 1)
    if (-not $summaryLine) { $summaryLine = "pytest passed (exit 0)" }
    Add-Check "Backend Pytest" "PASS" "$summaryLine".Trim()
} else {
    Add-Check "Backend Pytest" "FAIL" "pytest exited with code $pytestExit"
}

# 7. Terraform Format Check
if (Get-Command terraform -ErrorAction SilentlyContinue) {
    $null = terraform fmt -check -recursive (Join-Path $Root "infra\terraform") 2>&1
    if ($LASTEXITCODE -eq 0) {
        Add-Check "Terraform Format" "PASS" "AWS & Azure Terraform files cleanly formatted"
    } else {
        Add-Check "Terraform Format" "WARN" "Run 'terraform fmt -recursive infra/terraform'"
    }
} else {
    Add-Check "Terraform Format" "WARN" "Terraform CLI not found in PATH"
}

# 8. Live Server & API Endpoints (read-only)
$ProgressPreference = "SilentlyContinue"
try {
    $health = Invoke-RestMethod -Uri "$ApiUrl/health" -TimeoutSec 4
    Add-Check "Live Server /health" "PASS" "status=$($health.status)"

    $endpoints = @(
        "/api/status/overview",
        "/api/status/clouds",
        "/api/status/recovery-points",
        "/api/status/costs",
        "/api/business/customers",
        "/api/business/inventory",
        "/api/business/orders",
        "/api/business/summary",
        "/api/exercises",
        "/api/continuity/plans",
        "/api/reports/summary",
        "/api/reports/export/csv",
        "/docs",
        "/"
    )
    $failedEp = @()
    foreach ($ep in $endpoints) {
        try {
            $resp = Invoke-WebRequest -Uri "$ApiUrl$ep" -UseBasicParsing -TimeoutSec 4
            if ($resp.StatusCode -ne 200) { $failedEp += "$ep ($($resp.StatusCode))" }
        } catch {
            $failedEp += "$ep (error)"
        }
    }
    if ($failedEp.Count -eq 0) {
        Add-Check "All Live Endpoints" "PASS" "$($endpoints.Count)/$($endpoints.Count) API/UI endpoints returned HTTP 200"
    } else {
        Add-Check "All Live Endpoints" "FAIL" "Failed: $($failedEp -join ', ')"
    }

    $ov = Invoke-RestMethod -Uri "$ApiUrl/api/status/overview" -TimeoutSec 4
    Add-Check "DR Live State" "PASS" "Active=$($ov.active_environment) | Orders=$($ov.business_metrics.orders_count) | Revenue=`$$($ov.business_metrics.total_transaction_value_usd) | AWS Mode=$($ov.aws_connection.mode)"
} catch {
    Add-Check "Live Server /health" "WARN" "Server not reachable at $ApiUrl (run .\scripts\start-dev.ps1 in another window)"
}

# 9. AWS CLI Identity & Permissions
if (Get-Command aws -ErrorAction SilentlyContinue) {
    $stsJson = aws sts get-caller-identity 2>&1
    if ($LASTEXITCODE -eq 0) {
        $sts = $stsJson | ConvertFrom-Json
        Add-Check "AWS STS Identity" "PASS" "Account=$($sts.Account) | Arn=$($sts.Arn)"
        $null = aws s3 ls 2>&1
        if ($LASTEXITCODE -eq 0) {
            Add-Check "AWS S3 Access" "PASS" "s3:ListAllMyBuckets permitted"
        } else {
            Add-Check "AWS S3 Access" "WARN" "S3 access denied or unavailable"
        }
    } else {
        Add-Check "AWS STS Identity" "WARN" "Not configured or offline (run .\scripts\configure-aws.ps1)"
    }
} else {
    Add-Check "AWS CLI" "WARN" "AWS CLI not found"
}

# 10. GitHub CLI Auth
if (Get-Command gh -ErrorAction SilentlyContinue) {
    $null = gh auth status 2>&1
    if ($LASTEXITCODE -eq 0) {
        Add-Check "GitHub CLI Auth" "PASS" "Authenticated to GitHub"
    } else {
        Add-Check "GitHub CLI Auth" "WARN" "Not logged in (run gh auth login)"
    }
}

# Summary
$passCount = @($results | Where-Object { $_.Status -eq "PASS" }).Count
$warnCount = @($results | Where-Object { $_.Status -eq "WARN" }).Count
$failCount = @($results | Where-Object { $_.Status -eq "FAIL" }).Count

Write-Host "`n============================================================" -ForegroundColor Cyan
Write-Host "  SUMMARY: $passCount PASS | $warnCount WARN | $failCount FAIL" -ForegroundColor $(if ($failCount -gt 0) { "Red" } elseif ($warnCount -gt 0) { "Yellow" } else { "Green" })
Write-Host "============================================================`n" -ForegroundColor Cyan

Pop-Location
if ($failCount -gt 0) { exit 1 }
exit 0
