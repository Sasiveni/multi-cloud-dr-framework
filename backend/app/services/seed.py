from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.adapters.aws_adapter import AWSAdapter
from app.adapters.azure_adapter import AzureAdapter
from app.config import settings
from app.models.models import (
    CloudEnvironment,
    ContinuityPlan,
    Customer,
    InventoryItem,
    Order,
    OrderItem,
    RecoveryEvent,
    RecoveryExercise,
    RecoveryPoint,
    ServiceStatus,
)
from app.services.replication import create_recovery_point


def seed_database(db: Session) -> None:
    """Populate realistic enterprise data once on first startup."""
    if db.query(CloudEnvironment).first():
        return

    now = datetime.now(timezone.utc)
    aws_adapter = AWSAdapter()
    azure_adapter = AzureAdapter()

    # 1. Cloud Environments
    aws_env = CloudEnvironment(
        code="AWS",
        name="AWS Primary Production",
        provider="Amazon Web Services",
        region=settings.AWS_REGION,
        role="PRIMARY",
        is_active_traffic=True,
        health_status="HEALTHY",
        compute_service="Amazon ECS (Fargate)",
        database_service="Amazon RDS for PostgreSQL",
        storage_service="Amazon S3 (Versioned)",
        monitoring_service="Amazon CloudWatch",
        capacity_percent=100,
        monthly_cost_usd=148.50,
        last_checked_at=now,
    )
    azure_env = CloudEnvironment(
        code="AZURE",
        name="Azure Warm Standby",
        provider="Microsoft Azure",
        region=settings.AZURE_REGION,
        role="WARM_STANDBY",
        is_active_traffic=False,
        health_status="HEALTHY",
        compute_service="Azure Container Apps",
        database_service="Azure Database for PostgreSQL",
        storage_service="Azure Blob Storage",
        monitoring_service="Azure Monitor",
        capacity_percent=35,
        monthly_cost_usd=64.90,
        last_checked_at=now,
    )
    db.add_all([aws_env, azure_env])
    db.flush()

    for p in aws_adapter.check_health(simulated_outage=False):
        db.add(ServiceStatus(
            environment_id=aws_env.id,
            service_name=p.service_name,
            service_type=p.service_type,
            status=p.status,
            latency_ms=p.latency_ms,
            uptime_percent=p.uptime_percent,
            mode=p.mode,
            details=p.details,
            observed_at=now,
        ))
    for p in azure_adapter.check_health(simulated_outage=False, scaled_up=False):
        db.add(ServiceStatus(
            environment_id=azure_env.id,
            service_name=p.service_name,
            service_type=p.service_type,
            status=p.status,
            latency_ms=p.latency_ms,
            uptime_percent=p.uptime_percent,
            mode=p.mode,
            details=p.details,
            observed_at=now,
        ))

    # 2. Customers
    customers = [
        Customer(name="Aarav Retail Systems", email="ops@aaravretail.example", region="ap-south-1", tier="Enterprise"),
        Customer(name="Deccan Logistics Hub", email="orders@deccanlogistics.example", region="ap-south-1", tier="Enterprise"),
        Customer(name="Vayu FinServe Ltd", email="platform@vayufin.example", region="centralindia", tier="Strategic"),
        Customer(name="Narmada HealthTech", email="it@narmadahealth.example", region="ap-south-1", tier="Business"),
        Customer(name="Coromandel CloudWorks", email="billing@coromandel.example", region="centralindia", tier="Enterprise"),
    ]
    db.add_all(customers)
    db.flush()

    # 3. Inventory
    items = [
        InventoryItem(sku="ELC-EDGE-01", name="Edge Telemetry Gateway Gen4", category="Networking", unit_price=420.00, stock_qty=64, reorder_level=15),
        InventoryItem(sku="STR-NVME-2T", name="Enterprise NVMe Storage Pack 2TB", category="Storage", unit_price=285.00, stock_qty=92, reorder_level=20),
        InventoryItem(sku="SEC-HSM-KEY", name="Hardware Security Key Module", category="Security", unit_price=145.00, stock_qty=130, reorder_level=25),
        InventoryItem(sku="NET-SFP-10G", name="10G Dual-Fiber Transceiver", category="Networking", unit_price=95.00, stock_qty=210, reorder_level=40),
        InventoryItem(sku="PWR-UPS-PRO", name="Rack Smart UPS Controller", category="Power", unit_price=610.00, stock_qty=28, reorder_level=8),
        InventoryItem(sku="SEN-TEMP-R2", name="Data Center Thermal Sensor Kit", category="Monitoring", unit_price=78.00, stock_qty=155, reorder_level=30),
    ]
    db.add_all(items)
    db.flush()

    # 4. Seed Orders
    order_specs = [
        (0, "DELIVERED", 4, [(0, 2), (3, 4)]),
        (1, "SHIPPED", 3, [(1, 3), (5, 5)]),
        (2, "CONFIRMED", 2, [(2, 6), (4, 1)]),
        (3, "PROCESSING", 1, [(0, 1), (1, 2)]),
        (4, "CONFIRMED", 0, [(3, 10), (5, 4)]),
    ]
    for idx, (cust_idx, status, days_ago, lines) in enumerate(order_specs, start=1):
        created = now - timedelta(days=days_ago, hours=idx)
        order = Order(
            order_number=f"ORD-2026-{1000 + idx}",
            customer_id=customers[cust_idx].id,
            status=status,
            total_amount=0.0,
            cloud_origin="AWS",
            created_at=created,
            updated_at=created,
        )
        db.add(order)
        db.flush()
        total = 0.0
        for inv_idx, qty in lines:
            inv = items[inv_idx]
            lt = round(inv.unit_price * qty, 2)
            total += lt
            db.add(OrderItem(
                order_id=order.id,
                inventory_id=inv.id,
                sku=inv.sku,
                product_name=inv.name,
                quantity=qty,
                unit_price=inv.unit_price,
                line_total=lt,
            ))
        order.total_amount = round(total, 2)

    db.flush()

    # 5. Initial verified Recovery Point
    rp = create_recovery_point(
        db,
        source_cloud="AWS",
        target_cloud="AZURE",
        snapshot_type="SCHEDULED_SYNC",
        notes="Baseline cross-cloud recovery copy generated during initial environment provisioning.",
    )
    rp.created_at = now - timedelta(minutes=2, seconds=18)

    # 6. Historical DR Exercise
    ex_start = now - timedelta(days=2, hours=3)
    ex = RecoveryExercise(
        exercise_code="DR-EX-2026001",
        title="Weekly Scheduled Warm-Standby Failover Verification",
        scenario="PRIMARY_REGION_OUTAGE",
        exercise_type="FAILOVER",
        status="COMPLETED",
        source_cloud="AWS",
        target_cloud="AZURE",
        recovery_point_id=rp.id,
        target_rto_seconds=settings.TARGET_RTO_SECONDS,
        measured_rto_seconds=142.6,
        target_rpo_seconds=settings.TARGET_RPO_SECONDS,
        measured_rpo_seconds=118.0,
        data_loss_orders=0,
        validation_passed=True,
        rto_met=True,
        rpo_met=True,
        initiated_by="Platform SRE Team",
        summary="Simulated AWS ap-south-1 outage. Traffic shifted to Azure Container Apps in 142.6s with 0 lost orders and verified SHA-256 snapshot parity.",
        started_at=ex_start,
        completed_at=ex_start + timedelta(seconds=142.6),
    )
    db.add(ex)
    db.flush()

    historical_steps = [
        (1, "DETECTION", "COMPLETED", "CloudWatch & Route 53 detected 3 consecutive primary health probe failures.", 1240),
        (2, "ISOLATION", "COMPLETED", "AWS primary endpoint fenced to prevent split-brain writes.", 890),
        (3, "RESTORE", "COMPLETED", f"Loaded latest verified recovery copy {rp.point_code} into Azure standby database.", 4150),
        (4, "SCALE", "COMPLETED", "Azure Container Apps scaled from 1 warm replica to 2 active replicas.", 2980),
        (5, "DNS_SWITCH", "COMPLETED", "Traffic Manager shifted 100% production traffic to Azure standby.", 1120),
        (6, "VALIDATION", "COMPLETED", "Post-failover reconciliation passed: order totals, item counts, and SHA-256 matched.", 760),
    ]
    for step_order, phase, st, msg, dur in historical_steps:
        db.add(RecoveryEvent(
            exercise_id=ex.id,
            step_order=step_order,
            phase=phase,
            status=st,
            message=msg,
            duration_ms=dur,
            timestamp=ex_start + timedelta(seconds=step_order * 20),
        ))

    # 7. Continuity Plans (BIA)
    plans = [
        ContinuityPlan(
            plan_code="BCP-001",
            business_function="Order Processing & Checkout API",
            priority_tier="P0-Critical",
            owner="Lead Cloud Architect",
            rto_target_minutes=15,
            rpo_target_minutes=5,
            primary_cloud="AWS (ECS + RDS)",
            recovery_cloud="Azure (Container Apps + PostgreSQL)",
            runbook_steps="1. Confirm 3 consecutive health check failures.\n2. Fence AWS writes to prevent split-brain.\n3. Verify SHA-256 checksum on latest recovery copy.\n4. Scale Azure Container Apps to 100% capacity.\n5. Switch DNS traffic routing to Azure.\n6. Run smoke order & inventory validation.",
            communication_channel="P0 Incident Bridge + Executive SMS + Status Page",
            notes="Highest revenue impact function; weekly DR drills mandatory.",
        ),
        ContinuityPlan(
            plan_code="BCP-002",
            business_function="Inventory & Stock Allocation Ledger",
            priority_tier="P0-Critical",
            owner="Database Reliability Engineer",
            rto_target_minutes=15,
            rpo_target_minutes=5,
            primary_cloud="AWS RDS PostgreSQL",
            recovery_cloud="Azure Database for PostgreSQL",
            runbook_steps="1. Inspect replication lag and latest verified snapshot.\n2. Restore cross-cloud snapshot into Azure PostgreSQL.\n3. Reconcile SKU stock counts and transaction sums.\n4. Approve write promotion.",
            communication_channel="SRE Slack / Teams #dr-war-room",
            notes="Zero negative-stock tolerance during failover or failback.",
        ),
        ContinuityPlan(
            plan_code="BCP-003",
            business_function="Cross-Cloud Backup & Artifact Archive",
            priority_tier="P1-High",
            owner="Platform Engineer",
            rto_target_minutes=60,
            rpo_target_minutes=15,
            primary_cloud="Amazon S3 (AES-256, Versioned)",
            recovery_cloud="Azure Blob Storage",
            runbook_steps="1. Verify S3 versioning and object lock.\n2. Confirm snapshot manifest checksum.\n3. Re-sync delta objects to Azure Blob container.",
            communication_channel="Platform Ops Channel + Email Digest",
            notes="Cross-cloud copy scheduled every 5 minutes during critical operations.",
        ),
        ContinuityPlan(
            plan_code="BCP-004",
            business_function="Observability, Alerting & Compliance Reports",
            priority_tier="P2-Medium",
            owner="Site Reliability Engineer",
            rto_target_minutes=120,
            rpo_target_minutes=60,
            primary_cloud="Amazon CloudWatch",
            recovery_cloud="Azure Monitor",
            runbook_steps="1. Confirm Azure Monitor heartbeat alerts active.\n2. Capture failover start/end timestamps.\n3. Export DR exercise report for audit retention.",
            communication_channel="Weekly Operations Review",
            notes="Audit evidence retained for capstone & compliance demonstrations.",
        ),
    ]
    db.add_all(plans)
    db.commit()
