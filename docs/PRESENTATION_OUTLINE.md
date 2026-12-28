# Capstone PPT Presentation Outline (15 Slides)

1. **Title Slide:** Multi-Cloud Disaster Recovery and Business Continuity Framework (Name, Roll No., Guide, Date).
2. **Executive Summary & Problem Context:** Why single-cloud outages threaten business continuity and customer trust.
3. **Problem Statement:** Single-provider risk, non-native AWS↔Azure DB replication, unverified backups, active-active cost.
4. **Project Objectives & KPIs:** Warm standby, OMS workload, SHA-256 snapshots, RTO ≤ 15m, RPO ≤ 5m.
5. **High-Level Architecture:** Embed `docs/architecture.svg` (AWS Primary ⇄ Azure Warm Standby).
6. **Technology Stack:** React, TypeScript, Tailwind, Recharts, FastAPI, PostgreSQL, Terraform, Docker, GitHub Actions.
7. **Business Workload (OMS):** Customers, Inventory, Orders, real-time stock deduction, cloud origin tagging.
8. **Database Design (10 Tables):** ER overview highlighting `recovery_points`, `recovery_exercises`, `recovery_events`, `continuity_plans`.
9. **Cross-Cloud Replication Strategy:** Why RDS ≠ Azure PG natively; SHA-256 snapshot pipeline + parity validation gate.
10. **Failover & Failback State Machine:** Detection → Isolation/Fencing → Restore → Scale → DNS Switch → Validation → Return-to-Primary.
11. **Infrastructure as Code & Security:** Terraform modules (AWS & Azure), private DB subnets, S3 AES-256, secret scanning, no hardcoded keys.
12. **Live Demo Flow (5-Minute Script):**
    - Show Overview (`AWS` active, healthy services, RPO age)
    - Place an order on AWS (shows inventory deduction + gap of 1 order)
    - Trigger Recovery Point Sync (gap returns to 0, SHA-256 generated)
    - Simulate AWS Outage & Failover → Azure (`cloud_origin = AZURE`)
    - Place a new order on Azure standby
    - Execute Return-to-Primary (Azure → AWS) & export CSV Audit Report
13. **Measured Results & SLA Compliance:** RTO/RPO chart from dashboard, zero data loss with pre-failover sync.
14. **Cost Analysis:** Warm Standby ($213.40/mo) vs Active-Active ($297.00/mo) — ~28% monthly savings.
15. **Conclusion, Career Relevance & Future Scope:** CDC logical replication, DNS webhook automation, Playwright E2E, Q&A.
