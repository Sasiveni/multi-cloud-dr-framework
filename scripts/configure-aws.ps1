# Securely configure AWS CLI in PowerShell (NEVER hardcode secrets in scripts!)
$ErrorActionPreference = "Stop"

Write-Host "=== Secure AWS CLI Setup (PowerShell) ===" -ForegroundColor Cyan
Write-Host "SECURITY REMINDER: If you previously pasted an AWS Access Key into a chat," -ForegroundColor Red
Write-Host "deactivate it in IAM -> Users -> Security credentials and create a new key first!`n" -ForegroundColor Red

if (-not (Get-Command aws -ErrorAction SilentlyContinue)) {
    throw "AWS CLI v2 is not installed. Install it via: winget install Amazon.AWSCLI"
}

Write-Host "Running interactive 'aws configure' (stores credentials safely in ~/.aws/credentials)..." -ForegroundColor Yellow
Write-Host "Recommended region: ap-south-1 (Mumbai) or us-east-1" -ForegroundColor Cyan
aws configure

Write-Host "`nVerifying AWS identity via STS..." -ForegroundColor Yellow
aws sts get-caller-identity

Write-Host "`nNext step: Run .\scripts\check-aws-readiness.ps1 to check IAM permissions." -ForegroundColor Green
