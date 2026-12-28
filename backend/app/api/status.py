from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.adapters.aws_adapter import AWSAdapter
from app.adapters.azure_adapter import AzureAdapter
from app.config import settings
from app.db.database import get_db
from app.models.models import (
    CloudEnvironment,
    InventoryItem,
    Order,
    RecoveryExercise,
    RecoveryPoint,
)
from app.schemas.schemas import CloudEnvironmentOut, RecoveryPointOut
from app.services.replication import create_recovery_point, validate_recovery_consistency

router = APIRouter(prefix="/api/status", tags=["Cloud Status & Recovery Readiness"])


def _age_seconds(dt: datetime) -> float:
    now = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return round(max(0.0, (now - dt).total_seconds()), 1)


@router.get("/overview")
def get_overview(db: Session = Depends(get_db)):
    envs = db.query(CloudEnvironment).options(joinedload(CloudEnvironment.services)).all()
    active_env = next((e for e in envs if e.is_active_traffic), None)

    latest_rp = db.query(RecoveryPoint).order_by(RecoveryPoint.created_at.desc()).first()
    latest_ex = db.query(RecoveryExercise).order_by(RecoveryExercise.started_at.desc()).first()

    orders = db.query(Order).all()
    inv_units = sum(i.stock_qty for i in db.query(InventoryItem).all())
    total_revenue = round(sum(float(o.total_amount) for o in orders if o.status != "CANCELLED"), 2)

    rpo_age = _age_seconds(latest_rp.created_at) if latest_rp else None
    consistency = validate_recovery_consistency(db, latest_rp) if latest_rp else None

    aws_identity = AWSAdapter().check_identity()

    return {
        "active_environment": active_env.code if active_env else "UNKNOWN",
        "active_environment_name": active_env.name if active_env else "Unknown",
        "target_rto_seconds": settings.TARGET_RTO_SECONDS,
        "target_rpo_seconds": settings.TARGET_RPO_SECONDS,
        "latest_rpo_age_seconds": rpo_age,
        "rpo_within_target": (rpo_age is not None and rpo_age <= settings.TARGET_RPO_SECONDS),
        "latest_recovery_point": latest_rp.point_code if latest_rp else None,
        "latest_consistency": consistency,
        "last_exercise": (
            {
                "exercise_code": latest_ex.exercise_code,
                "exercise_type": latest_ex.exercise_type,
                "measured_rto_seconds": latest_ex.measured_rto_seconds,
                "measured_rpo_seconds": latest_ex.measured_rpo_seconds,
                "rto_met": latest_ex.rto_met,
                "rpo_met": latest_ex.rpo_met,
                "validation_passed": latest_ex.validation_passed,
                "started_at": latest_ex.started_at,
            }
            if latest_ex
            else None
        ),
        "business_metrics": {
            "orders_count": len(orders),
            "inventory_units": inv_units,
            "total_transaction_value_usd": total_revenue,
        },
        "aws_connection": aws_identity,
        "environments": [
            {
                "code": e.code,
                "name": e.name,
                "provider": e.provider,
                "region": e.region,
                "role": e.role,
                "is_active_traffic": e.is_active_traffic,
                "health_status": e.health_status,
                "capacity_percent": e.capacity_percent,
                "monthly_cost_usd": e.monthly_cost_usd,
                "services_healthy": sum(1 for s in e.services if s.status == "HEALTHY"),
                "services_total": len(e.services),
            }
            for e in envs
        ],
    }


@router.get("/clouds", response_model=list[CloudEnvironmentOut])
def get_cloud_status(db: Session = Depends(get_db)):
    return (
        db.query(CloudEnvironment)
        .options(joinedload(CloudEnvironment.services))
        .order_by(CloudEnvironment.id)
        .all()
    )


@router.get("/aws-identity")
def check_aws_identity():
    return AWSAdapter().check_identity()


@router.get("/recovery-points", response_model=list[RecoveryPointOut])
def list_recovery_points(db: Session = Depends(get_db)):
    rps = db.query(RecoveryPoint).order_by(RecoveryPoint.created_at.desc()).all()
    out = []
    for rp in rps:
        data = RecoveryPointOut.model_validate(rp).model_dump()
        data["age_seconds"] = _age_seconds(rp.created_at)
        out.append(data)
    return out


@router.post("/recovery-points", response_model=RecoveryPointOut, status_code=201)
def trigger_recovery_point(db: Session = Depends(get_db)):
    active_env = db.query(CloudEnvironment).filter(CloudEnvironment.is_active_traffic.is_(True)).first()
    source = active_env.code if active_env else "AWS"
    target = "AZURE" if source == "AWS" else "AWS"
    rp = create_recovery_point(db, source_cloud=source, target_cloud=target, snapshot_type="MANUAL_SYNC")
    data = RecoveryPointOut.model_validate(rp).model_dump()
    data["age_seconds"] = _age_seconds(rp.created_at)
    return data


@router.get("/recovery-points/{point_id}/validate")
def validate_point(point_id: int, db: Session = Depends(get_db)):
    rp = db.query(RecoveryPoint).filter(RecoveryPoint.id == point_id).first()
    if not rp:
        raise HTTPException(status_code=404, detail="Recovery point not found.")
    return validate_recovery_consistency(db, rp)


@router.get("/costs")
def get_cost_overview():
    aws_cost = AWSAdapter().estimate_monthly_cost()
    azure_cost = AzureAdapter().estimate_monthly_cost()
    combined = round(aws_cost["total_monthly_usd"] + azure_cost["total_monthly_usd"], 2)
    return {
        "currency": "USD",
        "total_monthly_usd": combined,
        "warm_standby_ratio_percent": round((azure_cost["total_monthly_usd"] / combined) * 100, 1) if combined else 0,
        "active_active_estimated_usd": round(aws_cost["total_monthly_usd"] * 2, 2),
        "estimated_savings_vs_active_active_usd": round((aws_cost["total_monthly_usd"] * 2) - combined, 2),
        "providers": [aws_cost, azure_cost],
        "optimization_tips": [
            "Keep Azure Container Apps scaled to 1 minimal replica until failover to cut compute spend by ~60%.",
            "Use S3 lifecycle policies (Standard -> Infrequent Access -> Glacier) for historical DR snapshots.",
            "Run terraform destroy after university/capstone demo sessions to keep cloud bills near zero.",
        ],
    }
