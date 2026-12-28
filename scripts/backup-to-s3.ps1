# Trigger a verified recovery point via API and optionally upload snapshot to S3
param(
    [string]$ApiUrl = "http://localhost:8000",
    [string]$S3Bucket = ""
)

$ErrorActionPreference = "Stop"
Write-Host "Triggering verified recovery point from $ApiUrl ..." -ForegroundColor Cyan

$rp = Invoke-RestMethod -Uri "$ApiUrl/api/status/recovery-points" -Method Post
Write-Host "Created: $($rp.point_code)" -ForegroundColor Green
Write-Host "SHA-256: $($rp.checksum_sha256)" -ForegroundColor Gray
Write-Host "Orders : $($rp.orders_count) | Value: `$$($rp.total_order_value)" -ForegroundColor Gray

if ($S3Bucket) {
    $Root = Split-Path -Parent $PSScriptRoot
    $File = Join-Path $Root "backend\snapshots\$($rp.point_code).json"
    if (Test-Path $File) {
        Write-Host "Uploading $File to s3://$S3Bucket/recovery-points/ ..." -ForegroundColor Yellow
        aws s3 cp $File "s3://$S3Bucket/recovery-points/$($rp.point_code).json" --sse AES256
        Write-Host "Upload complete!" -ForegroundColor Green
    } else {
        Write-Host "Local snapshot file not found at $File" -ForegroundColor Red
    }
}
