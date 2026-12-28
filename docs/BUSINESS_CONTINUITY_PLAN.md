# Business Continuity Plan (BCP)

## 1. Purpose & Scope
This document defines the organizational priorities, recovery targets, escalation roles, and technical runbooks required to maintain the **Order Management System (OMS)** during a disruption to the primary AWS cloud environment.

## 2. Business Impact Analysis (BIA)

| Plan Code | Critical Business Function | Priority Tier | RTO Target | RPO Target | Owner |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `BCP-001` | Order Processing & Checkout API | **P0 - Critical** | 15 min | 5 min | Lead Cloud Architect |
| `BCP-002` | Inventory & Stock Allocation Ledger | **P0 - Critical** | 15 min | 5 min | Database Reliability Engineer |
| `BCP-003` | Cross-Cloud Backup & Artifact Archive | **P1 - High** | 60 min | 15 min | Platform Engineer |
| `BCP-004` | Observability, Alerting & Audit Reports | **P2 - Medium** | 120 min | 60 min | Site Reliability Engineer |

## 3. Incident Escalation & Roles (RACI)
- **Incident Commander (Accountable):** Declares outage severity, authorizes failover/failback cutover.
- **Cloud Platform Engineer (Responsible):** Scales Azure Container Apps, verifies networking & DNS weights.
- **Database Reliability Engineer (Responsible):** Validates snapshot SHA-256 checksum, restores/reconciles PostgreSQL data, checks order gaps.
- **Communications Lead (Informed/Consulted):** Updates customer status page and executive stakeholders every 15 minutes during P0 incidents.

## 4. Failover Runbook (AWS → Azure)
1. Confirm 3 consecutive failed health checks in AWS CloudWatch / Route 53.
2. Open the DR Dashboard → **Recovery Drills**.
3. Verify latest Recovery Point age (target ≤ 5 min) and SHA-256 checksum.
4. Fence AWS write endpoints to avoid split-brain writes.
5. Trigger **Failover Exercise** (`POST /api/exercises/failover`) to scale Azure standby and shift traffic.
6. Place a synthetic smoke-test order and verify `cloud_origin = "AZURE"`.
7. Broadcast **Service Restored on Standby** notification.

## 5. Return-to-Primary Runbook (Azure → AWS)
1. Verify AWS primary region and RDS/ECS health probes remain green for at least 30 minutes.
2. Generate reverse reconciliation snapshot (`FAILBACK_SYNC`) capturing all orders created on Azure.
3. Trigger **Return-to-Primary** (`POST /api/exercises/failback`).
4. Validate order count, total revenue, and SKU stock parity.
5. Scale Azure Container Apps back to warm-standby baseline (1 minimal replica).
6. Export CSV drill report (`GET /api/reports/export/csv`) and record post-incident lessons learned.
