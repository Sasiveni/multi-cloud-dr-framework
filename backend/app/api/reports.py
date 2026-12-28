import csv
import io
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.db.database import get_db
from app.models.models import RecoveryExercise

router = APIRouter(prefix="/api/reports", tags=["Recovery Reports & Metrics"])


@router.get("/summary")
def reports_summary(db: Session = Depends(get_db)):
    exercises = db.query(RecoveryExercise).order_by(RecoveryExercise.started_at.desc()).all()
    if not exercises:
        return {
            "total_exercises": 0,
            "rto_compliance_percent": 100.0,
            "rpo_compliance_percent": 100.0,
            "avg_rto_seconds": 0.0,
            "avg_rpo_seconds": 0.0,
            "total_data_loss_orders": 0,
            "target_rto_seconds": settings.TARGET_RTO_SECONDS,
            "target_rpo_seconds": settings.TARGET_RPO_SECONDS,
            "trend": [],
        }

    total = len(exercises)
    rto_pass = sum(1 for e in exercises if e.rto_met)
    rpo_pass = sum(1 for e in exercises if e.rpo_met)
    avg_rto = round(sum(float(e.measured_rto_seconds) for e in exercises) / total, 2)
    avg_rpo = round(sum(float(e.measured_rpo_seconds) for e in exercises) / total, 2)
    total_loss = sum(int(e.data_loss_orders or 0) for e in exercises)

    trend = [
        {
            "exercise_code": e.exercise_code,
            "exercise_type": e.exercise_type,
            "measured_rto_seconds": round(float(e.measured_rto_seconds), 2),
            "target_rto_seconds": e.target_rto_seconds,
            "measured_rpo_seconds": round(float(e.measured_rpo_seconds), 2),
            "target_rpo_seconds": e.target_rpo_seconds,
            "data_loss_orders": e.data_loss_orders,
            "validation_passed": e.validation_passed,
            "started_at": e.started_at.isoformat() if e.started_at else "",
        }
        for e in reversed(exercises)
    ]

    return {
        "total_exercises": total,
        "rto_compliance_percent": round((rto_pass / total) * 100, 1),
        "rpo_compliance_percent": round((rpo_pass / total) * 100, 1),
        "avg_rto_seconds": avg_rto,
        "avg_rpo_seconds": avg_rpo,
        "total_data_loss_orders": total_loss,
        "target_rto_seconds": settings.TARGET_RTO_SECONDS,
        "target_rpo_seconds": settings.TARGET_RPO_SECONDS,
        "trend": trend,
    }


@router.get("/export/csv")
def export_exercises_csv(db: Session = Depends(get_db)):
    exercises = db.query(RecoveryExercise).order_by(RecoveryExercise.started_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "exercise_code",
        "title",
        "exercise_type",
        "source_cloud",
        "target_cloud",
        "target_rto_seconds",
        "measured_rto_seconds",
        "rto_met",
        "target_rpo_seconds",
        "measured_rpo_seconds",
        "rpo_met",
        "data_loss_orders",
        "validation_passed",
        "initiated_by",
        "started_at",
        "completed_at",
    ])
    for e in exercises:
        writer.writerow([
            e.exercise_code,
            e.title,
            e.exercise_type,
            e.source_cloud,
            e.target_cloud,
            e.target_rto_seconds,
            e.measured_rto_seconds,
            e.rto_met,
            e.target_rpo_seconds,
            e.measured_rpo_seconds,
            e.rpo_met,
            e.data_loss_orders,
            e.validation_passed,
            e.initiated_by,
            e.started_at.isoformat() if e.started_at else "",
            e.completed_at.isoformat() if e.completed_at else "",
        ])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=dr_exercise_report.csv"},
    )
