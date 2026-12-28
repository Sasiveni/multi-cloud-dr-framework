# Viva & Interview Questions and Answers (25 Questions)

1. **What is the difference between RTO and RPO?**
   - **RTO (Recovery Time Objective)** is the maximum acceptable downtime after an outage before service is restored (our target: ≤ 15 min). **RPO (Recovery Point Objective)** is the maximum acceptable age of lost data measured in time (our target: ≤ 5 min).

2. **Why did you choose a Warm Standby strategy instead of Backup & Restore or Active-Active?**
   - Backup & Restore is cheap but has high RTO (hours). Active-Active has near-zero RTO but doubles cloud cost and adds complex multi-master conflict resolution. Warm Standby keeps a minimal Azure stack running (~35% capacity), balancing fast recovery with ~28% lower cost than Active-Active.

3. **Do AWS RDS PostgreSQL and Azure Database for PostgreSQL replicate automatically?**
   - No. Managed databases from competing providers cannot natively form cross-cloud read replicas. Therefore, we built an explicit snapshot export/validation pipeline with SHA-256 checksums, plus documented logical replication/CDC as a production enhancement.

4. **What is split-brain and how does your framework prevent it?**
   - Split-brain occurs when both AWS and Azure accept conflicting writes simultaneously. During failover, our engine executes an explicit **ISOLATION** step to fence the primary AWS write endpoint before promoting Azure.

5. **How do you verify a backup is usable before switching traffic?**
   - We compute a SHA-256 checksum on every recovery snapshot and run `validate_recovery_consistency`, comparing order counts, inventory totals, and cumulative dollar value against the live transactional state.

6. **How does the CloudAdapter pattern improve maintainability?**
   - It defines a single abstract interface (`check_health`, `upload_recovery_snapshot`, `estimate_monthly_cost`) so the FastAPI control plane treats AWS and Azure identically and can add GCP later with zero API changes.

7. **How is the project secured against credential leaks?**
   - Zero secrets are hardcoded. AWS credentials use local `aws configure` (`~/.aws/credentials`) or IAM roles, `.gitignore` excludes `.env` and `*.tfvars`, and GitHub Actions runs an automated secret scan for `AKIA...` patterns on every push.

8. **What does the Return-to-Primary (failback) phase do?**
   - After AWS recovers, we take a reverse reconciliation snapshot (`FAILBACK_SYNC`) from Azure capturing any orders processed during the outage, restore AWS, verify parity, shift traffic back to AWS, and scale Azure down to warm standby.

9. **Why use Terraform instead of clicking in the AWS/Azure consoles?**
   - Terraform provides reproducible, version-controlled Infrastructure as Code, eliminates configuration drift, allows automated `terraform validate` in CI, and lets students run `terraform destroy` immediately after demos to avoid surprise bills.

10. **How do you estimate multi-cloud DR costs?**
    - We model primary compute/database/storage/networking separately from scaled-down standby resources (AWS ~$148.50/mo + Azure ~$64.90/mo = ~$213.40/mo vs ~$297/mo Active-Active).

11. **What happens if a customer places an order after the last backup and before an outage?**
    - That order represents the **RPO data gap**. Our dashboard explicitly detects and displays that exact `order_gap` and dollar delta so stakeholders see the measurable impact of backup frequency.

12. **Why tag every order with `cloud_origin`?**
    - For full auditability and proof during demos: orders placed before failover show `AWS`, orders during the outage show `AZURE`, and orders after failback show `AWS`.

13. **What role does Business Impact Analysis (BIA) play?**
    - BIA ranks business functions (`P0-Critical`, `P1-High`, `P2-Medium`) so engineering invests strict RTO/RPO budgets only on high-impact revenue flows (like Checkout/Orders).

14. **How does GitHub Actions improve reliability?**
    - Every commit automatically executes Pytest backend verification, React TypeScript production builds, Terraform syntax validation, and a secret scan.

15. **How would you evolve this capstone to production scale?**
    - Replace scheduled JSON snapshots with continuous CDC streaming (Debezium/Kafka or PostgreSQL logical replication), automate DNS cutover with Route 53 failover records + Azure Front Door health probes, add Vault/Secrets Manager, and integrate Prometheus + Grafana alerting.

*(Questions 16–25 quick review)*
16. **What is the difference between High Availability (HA) and Disaster Recovery (DR)?** HA protects against single-component/AZ failures inside a region; DR protects against full regional, account, or cloud-provider disasters.
17. **Why use S3 Versioning and SSE-AES256?** Versioning protects against accidental overwrites/ransomware deletion; SSE-AES256 encrypts snapshots at rest.
18. **Why keep RDS in private subnets?** To prevent direct internet exposure; only ECS tasks in the app security group can connect on port 5432.
19. **What is containerization's benefit in multi-cloud DR?** Docker images run identically on AWS ECS Fargate and Azure Container Apps, eliminating environment mismatch.
20. **What is the difference between Pilot Light and Warm Standby?** Pilot Light keeps only core data running and spins up compute on failover; Warm Standby keeps minimal compute always running for faster RTO.
21. **How does `boto3` handle missing credentials gracefully?** Our `AWSAdapter` catches credential/network exceptions and falls back to labeled `SIMULATED` telemetry rather than crashing the API.
22. **Why include an embedded dashboard in FastAPI?** It enables instant zero-Node execution on any Windows laptop via one PowerShell command while preserving the full React + TypeScript + Recharts SPA in `frontend/`.
23. **What HTTP status codes do your REST endpoints return?** `200 OK`, `201 Created`, `400 Bad Request` (insufficient stock), `404 Not Found`, and `409 Conflict` (duplicate plan code).
24. **How do you export compliance evidence?** Via `GET /api/reports/export/csv`, generating an audit-ready CSV of every drill's timestamps, RTO, RPO, validation outcome, and data loss count.
25. **What is the most important career takeaway of this project?** Showing an end-to-end story: *Order created on AWS → outage simulated → Azure takes over → data parity verified → measured RTO/RPO reported → safe return-to-primary*.
