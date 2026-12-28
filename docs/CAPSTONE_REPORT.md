# Capstone Report: Multi-Cloud Disaster Recovery and Business Continuity Framework

## 1. Abstract & Synopsis
Modern enterprise applications depend heavily on single-provider cloud platforms. Regional outages, misconfigurations, control-plane disruptions, or cyber incidents can halt revenue-generating services and cause irreversible data loss. This capstone project presents a **Multi-Cloud Disaster Recovery (DR) and Business Continuity Framework** engineered around two independent cloud providers: **Amazon Web Services (AWS)** as the primary production environment and **Microsoft Azure** as a cost-efficient **warm standby** recovery environment.

The platform pairs a realistic **Order Management System (OMS)** workload with a unified **FastAPI** continuity control plane, a **PostgreSQL** relational data model (10 core tables), **SHA-256 verified cross-cloud recovery snapshots**, **Terraform Infrastructure as Code (IaC)** for both providers, a **React + TypeScript + Tailwind CSS + Recharts** monitoring dashboard (plus a zero-build embedded dashboard for rapid local execution), **GitHub Actions CI/CD**, and automated **Pytest** verification. Controlled failover and failback drills measure real **Recovery Time Objective (RTO)** and **Recovery Point Objective (RPO)** values against enterprise SLA targets (RTO ≤ 15 min, RPO ≤ 5 min) and produce exportable audit reports.

---

## 2. Problem Statement
Organizations operating exclusively within a single cloud provider or single region face:
1. **Single-Provider Failure Risk:** Regional/account-level outages affect compute, database, and control plane simultaneously.
2. **Lack of Cross-Cloud Database Replication:** Managed services such as AWS RDS for PostgreSQL and Azure Database for PostgreSQL do not natively replicate to each other.
3. **Unverified Backups:** Backups created without integrity checks and restore drills frequently fail during real incidents.
4. **Unmeasured Recovery Objectives:** Many DR plans quote aspirational RTO/RPO figures without empirical drill evidence.
5. **High Active-Active Cost:** Running two full-scale production clouds continuously doubles infrastructure spending.

---

## 3. Objectives
1. Design and implement a **warm-standby multi-cloud architecture** using AWS (primary) and Azure (recovery).
2. Build a realistic **Order Management System** to demonstrate measurable business impact during failover/failback.
3. Engineer a **cross-cloud recovery point pipeline** with SHA-256 checksums, RPO age tracking, and automated consistency parity validation.
4. Implement a **controlled DR exercise engine** supporting outage simulation, split-brain write fencing, standby promotion, measured RTO/RPO capture, and reverse **return-to-primary** reconciliation.
5. Codify reproducible cloud infrastructure using **Terraform** for AWS and Azure.
6. Provide **Business Impact Analysis (BIA)** continuity plans, cost comparisons, automated tests, and exportable compliance reports.

---

## 4. System Architecture & Technology Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Frontend Dashboard** | React 18, TypeScript, Tailwind CSS, Recharts (+ embedded HTML/SVG dashboard) | Real-time observability, OMS UI, DR drills, BIA plans, reports, cost analytics |
| **Backend Control Plane** | Python 3.10+, FastAPI, SQLAlchemy, Pydantic v2 | Business API, Cloud Status API, Exercise Manager, Reporting, Continuity CRUD |
| **Cloud Adapters** | Abstract `CloudAdapter` + `AWSAdapter` (`boto3`) + `AzureAdapter` | Unified health probe, S3 snapshot upload, STS check, cost modeling |
| **Database** | PostgreSQL 16 (Docker/RDS/Azure Flex) with SQLite local fallback | 10 normalized relational tables |
| **Primary Cloud** | AWS (`ap-south-1`): ECS Fargate, RDS PostgreSQL, S3 (AES-256), CloudWatch | Active production traffic (100%) |
| **Standby Cloud** | Azure (`centralindia`): Container Apps, PostgreSQL Flex, Blob Storage, Monitor | Warm standby (35% capacity → scales to 100%) |
| **IaC & DevOps** | Terraform, Docker, Docker Compose, GitHub Actions, PowerShell | Repeatable provisioning, CI testing, secret scanning |

---

## 5. Relational Database Schema (10 Tables)
1. `customers` — Enterprise customer directory
2. `inventory` — SKU ledger with price, stock quantities, and reorder thresholds
3. `orders` — Customer transactions tagged with `cloud_origin` (`AWS` or `AZURE`)
4. `order_items` — Line items linked to orders and inventory
5. `cloud_environments` — AWS Primary & Azure Warm Standby metadata, capacity, cost
6. `service_status` — Observed service health probes (`LIVE` / `SIMULATED`), latency, uptime
7. `recovery_points` — Cross-cloud snapshots with SHA-256 checksum, order counts, S3 flag
8. `recovery_exercises` — Failover/failback exercise history, measured RTO/RPO, validation result
9. `recovery_events` — Step-by-step phase timeline (`DETECTION` → `ISOLATION` → `RESTORE` → `SCALE` → `DNS_SWITCH` → `VALIDATION` → `FAILBACK`)
10. `continuity_plans` — BIA priority tiers (`P0`/`P1`/`P2`), owners, RTO/RPO, runbooks

---

## 6. Controlled Failover & Failback Methodology
### Failover (AWS → Azure)
1. **Detection:** Health probes detect consecutive primary failures in AWS.
2. **Isolation (Fencing):** AWS primary write endpoint is fenced to prevent split-brain divergence.
3. **Recovery Point Verification:** Latest SHA-256 verified snapshot is selected; RPO age and unreplicated order gap are computed.
4. **Standby Scale-Up:** Azure Container Apps scales from warm standby (35%) to full production capacity (100%).
5. **Global Traffic Switch:** Active routing shifts to Azure; subsequent new orders record `cloud_origin = "AZURE"`.
6. **Post-Failover Validation:** Order count, total transaction value, and inventory parity are checked and recorded.

### Return-to-Primary (Azure → AWS)
1. Create a reverse reconciliation snapshot from Azure back to AWS (`FAILBACK_SYNC`).
2. Restore AWS service health and apply reverse snapshot.
3. Shift traffic back to AWS primary.
4. Scale Azure down to cost-efficient warm standby (35%).

---

## 7. Recovery Objectives & Cost Analysis
- **RTO Target:** ≤ 900 seconds (15 minutes)
- **RPO Target:** ≤ 300 seconds (5 minutes)
- **Estimated AWS Primary Cost:** ~$148.50/month
- **Estimated Azure Warm Standby Cost:** ~$64.90/month
- **Combined Multi-Cloud Warm Standby:** ~$213.40/month
- **Active-Active Equivalent Estimate:** ~$297.00/month (**~$83.60/month savings, ~28%**)

---

## 8. Security Best Practices Applied
- **Zero hardcoded credentials:** All AWS access is mediated through IAM / `aws configure` / environment variables.
- **Least-privilege networking:** RDS PostgreSQL sits in private subnets accepting port 5432 solely from the ECS security group.
- **Encryption at rest & transit:** S3 SSE-AES256, RDS encrypted storage, TLS 1.2+ on Azure Storage.
- **Automated CI secret scanning:** GitHub Actions fails builds if AWS key patterns (`AKIA...`) appear in source control.

---

## 9. Conclusion & Future Enhancements
This capstone delivers a demonstrable, interview-ready multi-cloud resilience framework combining full-stack application engineering, Infrastructure as Code, cloud security, and SRE observability. Future enhancements include automated CDC logical replication (`pglogical` / Debezium), Route 53 + Azure Front Door automated DNS failover webhooks, Playwright end-to-end UI tests, and Prometheus/Grafana federated dashboards.
