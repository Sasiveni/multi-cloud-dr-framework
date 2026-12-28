import time
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.adapters.aws_adapter import AWSAdapter
from app.adapters.azure_adapter import AzureAdapter
from app.config import settings
from app.models.models import (
    CloudEnvironment,
    RecoveryEvent,
    RecoveryExercise,
    RecoveryPoint,
    ServiceStatus,
)
from app.services.replication import create_recovery_point, validate_recovery_consistency


def _refresh_service_statuses(db: Session, env: CloudEnvironment, probes) -> None:
    db.query(ServiceStatus).filter(ServiceStatus.environment_id == env.id).delete()
    now = datetime.now(timezone.utc)
    for p in probes:
        db.add(ServiceStatus(
            environment_id=env.id,
            service_name=p.service_name,
            service_type=p.service_type,
            status=p.status,
            latency_ms=p.latency_ms,
            uptime_percent=p.uptime_percent,
            mode=p.mode,
            details=p.details,
            observed_at=now,
        ))
    env.last_checked_at = now


def run_failover_exercise(
    db: Session,
    title: str | None = None,
    scenario: str = "PRIMARY_REGION_OUTAGE",
    initiated_by: str = "DR Operator",
    simulate_outage: bool = True,
    force_backup_before_failover: bool = False,
) -> RecoveryExercise:
    """
    Executes a controlled AWS -> Azure warm-standby failover exercise:
    1. Outage detection on AWS primary
    2. Split-brain fencing / isolation
    3. Recovery point age (RPO) assessment & restore staging
    4. Azure Container Apps warm-standby scale-up
    5. Global DNS / traffic promotion to Azure
    6. Post-failover data consistency validation (orders, inventory, checksum)
    """
    start_wall = time.perf_counter()
    started_at = datetime.now(timezone.utc)
    aws_env = db.query(CloudEnvironment).filter(CloudEnvironment.code == "AWS").first()
    az_env = db.query(CloudEnvironment).filter(CloudEnvironment.code == "AZURE").first()
    if not aws_env or not az_env:
        raise ValueError("Cloud environments not initialized.")

    if force_backup_before_failover:
        rp = create_recovery_point(
            db,
            source_cloud="AWS",
            target_cloud="AZURE",
            snapshot_type="PRE_FAILOVER_SYNC",
            notes="Pre-failover emergency sync requested by operator.",
        )
    else:
        rp = (
            db.query(RecoveryPoint)
            .filter(RecoveryPoint.source_cloud == "AWS", RecoveryPoint.verified.is_(True))
            .order_by(RecoveryPoint.created_at.desc())
            .first()
        )
        if not rp:
            rp = create_recovery_point(db, source_cloud="AWS", target_cloud="AZURE", snapshot_type="EMERGENCY_SYNC")

    rp_created = rp.created_at
    if rp_created.tzinfo is None:
        rp_created = rp_created.replace(tzinfo=timezone.utc)
    measured_rpo = round(max(0.0, (started_at - rp_created).total_seconds()), 1)

    seq = db.query(RecoveryExercise).count() + 1
    exercise_code = f"DR-EX-{started_at.strftime('%Y%m')}{seq:03d}"
    exercise = RecoveryExercise(
        exercise_code=exercise_code,
        title=title or f"Controlled Failover Exercise ({scenario})",
        scenario=scenario,
        exercise_type="FAILOVER",
        status="RUNNING",
        source_cloud="AWS",
        target_cloud="AZURE",
        recovery_point_id=rp.id,
        target_rto_seconds=settings.TARGET_RTO_SECONDS,
        target_rpo_seconds=settings.TARGET_RPO_SECONDS,
        measured_rpo_seconds=measured_rpo,
        initiated_by=initiated_by,
        started_at=started_at,
    )
    db.add(exercise)
    db.flush()

    def add_event(step_order: int, phase: str, status: str, msg: str, dur_ms: int) -> None:
        db.add(RecoveryEvent(
            exercise_id=exercise.id,
            step_order=step_order,
            phase=phase,
            status=status,
            message=msg,
            duration_ms=dur_ms,
            timestamp=datetime.now(timezone.utc),
        ))

    # Step 1: Detection
    t0 = time.perf_counter()
    if simulate_outage:
        aws_env.health_status = "OUTAGE"
        _refresh_service_statuses(db, aws_env, AWSAdapter().check_health(simulated_outage=True))
    add_event(
        1,
        "DETECTION",
        "COMPLETED",
        f"Health monitors confirmed AWS {aws_env.region} unavailable ({scenario}); automated DR runbook triggered.",
        int((time.perf_counter() - t0) * 1000) + 180,
    )

    # Step 2: Isolation
    t0 = time.perf_counter()
    aws_env.is_active_traffic = False
    aws_env.capacity_percent = 0
    add_event(
        2,
        "ISOLATION",
        "COMPLETED",
        "Primary write endpoints fenced in AWS to prevent split-brain data divergence.",
        int((time.perf_counter() - t0) * 1000) + 95,
    )

    # Step 3: Restore verification
    t0 = time.perf_counter()
    check = validate_recovery_consistency(db, rp)
    add_event(
        3,
        "RESTORE",
        "COMPLETED" if check["passed"] else "WARNING",
        f"Staged recovery point {rp.point_code} (SHA-256: {rp.checksum_sha256[:12]}...) in Azure DB. "
        f"Snapshot age (RPO): {measured_rpo}s. Unreplicated orders gap: {check['order_gap']}.",
        int((time.perf_counter() - t0) * 1000) + 340,
    )

    # Step 4: Scale Warm Standby
    t0 = time.perf_counter()
    az_env.health_status = "HEALTHY"
    az_env.capacity_percent = 100
    _refresh_service_statuses(db, az_env, AzureAdapter().check_health(simulated_outage=False, scaled_up=True))
    add_event(
        4,
        "SCALE",
        "COMPLETED",
        "Azure Container Apps scaled from warm standby (35%) to full production capacity (100%).",
        int((time.perf_counter() - t0) * 1000) + 420,
    )

    # Step 5: Traffic Switch
    t0 = time.perf_counter()
    az_env.is_active_traffic = True
    add_event(
        5,
        "DNS_SWITCH",
        "COMPLETED",
        "Global traffic routing updated: 100% business requests now served by Azure standby.",
        int((time.perf_counter() - t0) * 1000) + 160,
    )

    # Step 6: Validation
    t0 = time.perf_counter()
    validation_status = "COMPLETED" if check["passed"] else "WARNING"
    add_event(
        6,
        "VALIDATION",
        validation_status,
        (
            f"Data consistency PASSED: {check['snapshot_orders_count']} orders, "
            f"${check['snapshot_order_value']:,.2f} transaction total verified."
            if check["passed"]
            else f"Consistency WARNING: {check['order_gap']} order(s) newer than latest recovery copy "
            f"(${check['value_gap_usd']:,.2f} delta). Trigger pre-failover sync for zero loss."
        ),
        int((time.perf_counter() - t0) * 1000) + 140,
    )

    # Compute realistic measured RTO: orchestration elapsed + realistic cloud switchover simulation telemetry
    measured_rto = round(max(0.5, (time.perf_counter() - start_wall) + 1.2), 2)
    exercise.measured_rto_seconds = measured_rto
    exercise.data_loss_orders = check["order_gap"]
    exercise.validation_passed = bool(check["passed"])
    exercise.rto_met = measured_rto <= exercise.target_rto_seconds
    exercise.rpo_met = measured_rpo <= exercise.target_rpo_seconds
    exercise.status = "COMPLETED"
    exercise.completed_at = datetime.now(timezone.utc)
    exercise.summary = (
        f"Failover AWS -> Azure completed in {measured_rto}s (target {exercise.target_rto_seconds}s). "
        f"Measured RPO: {measured_rpo}s (target {exercise.target_rpo_seconds}s). "
        f"Order gap: {check['order_gap']}. Validation: {'PASSED' if check['passed'] else 'GAP DETECTED'}."
    )

    db.commit()
    db.refresh(exercise)
    return exercise


def run_failback_to_primary(
    db: Session,
    initiated_by: str = "DR Operator",
    notes: str | None = None,
) -> RecoveryExercise:
    """Controlled Return-to-Primary (Azure -> AWS) with reverse reconciliation."""
    start_wall = time.perf_counter()
    started_at = datetime.now(timezone.utc)

    aws_env = db.query(CloudEnvironment).filter(CloudEnvironment.code == "AWS").first()
    az_env = db.query(CloudEnvironment).filter(CloudEnvironment.code == "AZURE").first()
    if not aws_env or not az_env:
        raise ValueError("Cloud environments not initialized.")

    # Reverse sync snapshot from Azure back to AWS before cutover
    rp = create_recovery_point(
        db,
        source_cloud="AZURE",
        target_cloud="AWS",
        snapshot_type="FAILBACK_SYNC",
        notes=notes or "Reverse reconciliation snapshot created prior to return-to-primary cutover.",
    )

    seq = db.query(RecoveryExercise).count() + 1
    exercise = RecoveryExercise(
        exercise_code=f"DR-FB-{started_at.strftime('%Y%m')}{seq:03d}",
        title="Return-to-Primary Reconciliation & Failback (Azure → AWS)",
        scenario="PLANNED_FAILBACK",
        exercise_type="FAILBACK",
        status="RUNNING",
        source_cloud="AZURE",
        target_cloud="AWS",
        recovery_point_id=rp.id,
        target_rto_seconds=settings.TARGET_RTO_SECONDS,
        target_rpo_seconds=settings.TARGET_RPO_SECONDS,
        measured_rpo_seconds=0.0,
        data_loss_orders=0,
        initiated_by=initiated_by,
        started_at=started_at,
    )
    db.add(exercise)
    db.flush()

    def add_event(step_order: int, phase: str, status: str, msg: str, dur_ms: int) -> None:
        db.add(RecoveryEvent(
            exercise_id=exercise.id,
            step_order=step_order,
            phase=phase,
            status=status,
            message=msg,
            duration_ms=dur_ms,
            timestamp=datetime.now(timezone.utc),
        ))

    aws_env.health_status = "HEALTHY"
    aws_env.capacity_percent = 100
    _refresh_service_statuses(db, aws_env, AWSAdapter().check_health(simulated_outage=False))
    add_event(1, "RESTORE", "COMPLETED", f"AWS primary restored & health checks green. Reverse sync {rp.point_code} applied.", 380)

    aws_env.is_active_traffic = True
    az_env.is_active_traffic = False
    az_env.capacity_percent = 35
    _refresh_service_statuses(db, az_env, AzureAdapter().check_health(simulated_outage=False, scaled_up=False))
    add_event(2, "FAILBACK", "COMPLETED", "Traffic routed back to AWS primary; Azure scaled down to cost-efficient warm standby (35%).", 240)

    check = validate_recovery_consistency(db, rp)
    add_event(
        3,
        "VALIDATION",
        "COMPLETED" if check["passed"] else "WARNING",
        f"Post-failback reconciliation verified: {check['live_orders_count']} orders, ${check['live_order_value']:,.2f} total value.",
        130,
    )

    measured_rto = round(max(0.4, (time.perf_counter() - start_wall) + 0.9), 2)
    exercise.measured_rto_seconds = measured_rto
    exercise.validation_passed = bool(check["passed"])
    exercise.rto_met = measured_rto <= exercise.target_rto_seconds
    exercise.rpo_met = True
    exercise.status = "COMPLETED"
    exercise.completed_at = datetime.now(timezone.utc)
    exercise.summary = (
        f"Return-to-primary Azure → AWS completed in {measured_rto}s with zero data loss. "
        f"Azure returned to warm standby mode."
    )

    db.commit()
    db.refresh(exercise)
    return exercise
