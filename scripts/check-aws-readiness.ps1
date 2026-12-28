# Check which AWS services your IAM user can access from PowerShell (no CloudShell needed!)
$ErrorActionPreference = "Continue"

Write-Host "=== AWS Account & IAM Readiness Check ===" -ForegroundColor Cyan

Write-Host "`n[1/5] STS Caller Identity" -ForegroundColor Yellow
aws sts get-caller-identity
if ($LASTEXITCODE -ne 0) {
    Write-Host "AWS CLI is not configured yet. Run .\scripts\configure-aws.ps1 first." -ForegroundColor Red
    exit 1
}

$Region = aws configure get region
if (-not $Region) { $Region = "ap-south-1" }
Write-Host "Active Region: $Region" -ForegroundColor Green

Write-Host "`n[2/5] S3 Backup Access (s3:ListAllMyBuckets)" -ForegroundColor Yellow
aws s3 ls

Write-Host "`n[3/5] ECS Fargate Access (ecs:ListClusters)" -ForegroundColor Yellow
aws ecs list-clusters --region $Region

Write-Host "`n[4/5] RDS PostgreSQL Access (rds:DescribeDBInstances)" -ForegroundColor Yellow
aws rds describe-db-instances --region $Region --query "DBInstances[].{ID:DBInstanceIdentifier,Engine:Engine,Status:DBInstanceStatus}" --output table

Write-Host "`n[5/5] CloudWatch Access (cloudwatch:DescribeAlarms)" -ForegroundColor Yellow
aws cloudwatch describe-alarms --region $Region --query "MetricAlarms[].{Name:AlarmName,State:StateValue}" --output table

Write-Host "`nDone! If any check prints AccessDenied, attach only the minimum needed IAM policy to your IAM user." -ForegroundColor Cyan
