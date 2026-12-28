# Multi-Cloud Disaster Recovery and Business Continuity Framework

> **Capstone Project** | **Cloud Engineering • Site Reliability Engineering • Platform Architecture**
> Primary Cloud: **AWS (`ap-south-1`)** | Warm Standby Cloud: **Microsoft Azure (`centralindia`)**

![Multi-Cloud DR Architecture](docs/architecture.svg)

---

## ⚠️ Important Security Notice (Rotate Exposed AWS Keys)

Never store AWS Access Keys, Secret Keys, IAM passwords, `.env` files, or `*.tfvars` inside this repository or share them in plain text.
- If an AWS access key or password was previously shared in a chat or screenshot, **immediately deactivate/delete it in IAM → Users → Security credentials and rotate the password**.
- Always configure AWS locally in PowerShell via `.\scripts\configure-aws.ps1` (which uses standard `aws configure` and stores keys outside Git in `~/.aws/credentials`).
- This repository includes a `.gitignore` and an automated GitHub Actions secret scan (`AKIA...`) to prevent accidental leaks.

---

## 1. Project Overview

The **Multi-Cloud Disaster Recovery and Business Continuity Framework** is an enterprise-style resilience platform demonstrating how a mission-critical **Order Management System (OMS)** stays operational during a cloud provider outage.

### Key Capabilities
- **Business Workload (OMS):** Create/view customer orders, deduct real inventory, update order statuses, track transaction totals, and tag every order with the cloud serving traffic (`AWS` or `AZURE`).
- **Unified Multi-Cloud Control Plane:** Abstract `CloudAdapter` interface integrating **Amazon Web Services** (`boto3` STS/S3/ECS live hooks + safe simulated fallback) and **Microsoft Azure** (Container Apps, PostgreSQL Flex, Blob Storage, Monitor).
- **Cross-Cloud Recovery Points:** Generates SHA-256 checksummed JSON snapshots, tracks recovery copy age (**RPO**), uploads to S3 when AWS live mode is enabled, and validates parity against live transactions.
- **Controlled DR Drills & Failback:** Simulates an AWS primary outage, fences primary writes (split-brain prevention), verifies data parity, scales Azure warm standby to 100%, shifts traffic, measures **RTO** & **RPO**, and supports reverse **return-to-primary** failback.
- **Business Continuity (BIA):** Manages P0/P1/P2 critical business functions, owners, RTO/RPO targets, runbook steps, and communication matrices.
- **Reports & Cost Analytics:** Visualizes drill trends, exports CSV audit reports, and compares Warm Standby vs Active-Active monthly cloud costs.

---

## 2. Quick Start on Windows (PowerShell — No CloudShell Needed!)

Open **PowerShell** inside the project directory:

```powershell
# 1. Setup virtual environment, Python dependencies & .env
.\scripts\setup-local.ps1

# 2. Launch the FastAPI backend + live interactive dashboard
.\scripts\start-dev.ps1
```

Open in your browser:
- **Interactive Dashboard:** `http://localhost:8000`
- **Swagger API Documentation:** `http://localhost:8000/docs`

> Works immediately even without Node.js or Docker! SQLite is used as a zero-config local database, while PostgreSQL 16 (`infra/sql/init.sql` & `docker-compose.yml`) is ready for full container/cloud deployment.

---

## 3. Connect Your AWS Account Safely (PowerShell)

```powershell
# 1. Interactively configure a freshly rotated AWS IAM key (never saved in repo)
.\scripts\configure-aws.ps1

# 2. Check IAM permissions across S3, ECS, RDS, and CloudWatch
.\scripts\check-aws-readiness.ps1

# 3. Enable live AWS mode in .env (do NOT commit .env!)
# Set: AWS_ENABLED=true
# Set: AWS_REGION=ap-south-1
# Set: AWS_S3_BACKUP_BUCKET=your-bucket-name
```

---

## 4. Run Automated Tests & Checks

```powershell
.\scripts\run-tests.ps1
```

Runs:
- `pytest` covering Health, OMS Orders & Inventory, Recovery Point Parity Gap detection, Full AWS→Azure Failover & Azure→AWS Failback lifecycle, Continuity Plan CRUD, CSV Audit Reports, and Cost Analytics.
- `terraform fmt -check` across `infra/terraform/`.

---

## 5. Architecture & Repository Structure

```text
multi-cloud-dr-framework/
├── backend/
│   ├── app/
│   │   ├── adapters/          # CloudAdapter ABC, AWSAdapter (boto3), AzureAdapter
│   │   ├── api/               # business, status, exercises, reports, continuity routers
│   │   ├── db/                # SQLAlchemy engine & session management
│   │   ├── models/            # All 10 relational tables (customers, orders, recovery_*, etc.)
│   │   ├── schemas/           # Pydantic v2 validation models
│   │   ├── services/          # seed, replication (SHA-256), exercise_engine (RTO/RPO)
│   │   └── static/index.html  # Zero-build dark enterprise DR dashboard (works offline!)
│   ├── tests/                 # Pytest automated test suite
│   └── Dockerfile
├── frontend/                  # Full React 18 + TypeScript + Tailwind + Recharts SPA
├── infra/
│   ├── sql/init.sql           # Pure PostgreSQL 16 DDL schema
│   └── terraform/
│       ├── aws/               # VPC, ECS Fargate, RDS PostgreSQL, S3 DR Bucket, CloudWatch
│       └── azure/             # Resource Group, Container Apps, PostgreSQL Flex, Blob, Monitor
├── scripts/                   # Windows PowerShell automation scripts
├── docs/
│   ├── architecture.svg       # Portfolio-ready architecture diagram
│   ├── CAPSTONE_REPORT.md     # Complete academic/enterprise capstone report
│   ├── BUSINESS_CONTINUITY_PLAN.md
│   ├── PRESENTATION_OUTLINE.md
│   └── VIVA_QA.md
├── docker-compose.yml         # Primary PG + Standby PG + FastAPI + React
└── .github/workflows/ci.yml   # Pytest, React build, Terraform validate, secret scan
```

---

## 6. Push to GitHub

```powershell
.\scripts\push-to-github.ps1 -RepoName "multi-cloud-dr-framework" -GitHubUser "Sasiveni"
```

This script runs a secret scan first, initializes Git, commits clean source files, signs into `gh` if needed, and publishes to your GitHub profile.

---

## 7. Recovery Objectives Summary

| Metric | Capstone Target | Strategy |
| :--- | :--- | :--- |
| **RTO** (Recovery Time Objective) | ≤ 15 minutes (900s) | Warm standby pre-provisioned in Azure Container Apps |
| **RPO** (Recovery Point Objective) | ≤ 5 minutes (300s) | Scheduled SHA-256 verified cross-cloud snapshots |
| **Validation Gate** | Zero silent mismatch | Order count, total value & SHA-256 parity check |
| **Cost Strategy** | Warm Standby | ~28% cheaper than full Active-Active multi-cloud |
