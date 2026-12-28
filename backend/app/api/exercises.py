from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.db.database import get_db
from app.models.models import RecoveryExercise
from app.schemas.schemas import FailbackRequest, RecoveryExerciseOut, StartExerciseRequest
from app.services.exercise_engine import run_failback_to_primary, run_failover_exercise

router = APIRouter(prefix="/api/exercises", tags=["Recovery Drills & Failover"])


@router.get("", response_model=list[RecoveryExerciseOut])
def list_exercises(db: Session = Depends(get_db)):
    exercises = (
        db.query(RecoveryExercise)
        .options(joinedload(RecoveryExercise.events))
        .order_by(RecoveryExercise.started_at.desc())
        .all()
    )
    for ex in exercises:
        ex.events.sort(key=lambda e: e.step_order)
    return exercises


@router.get("/{exercise_id}", response_model=RecoveryExerciseOut)
def get_exercise(exercise_id: int, db: Session = Depends(get_db)):
    ex = (
        db.query(RecoveryExercise)
        .options(joinedload(RecoveryExercise.events))
        .filter(RecoveryExercise.id == exercise_id)
        .first()
    )
    if not ex:
        raise HTTPException(status_code=404, detail="Recovery exercise not found.")
    ex.events.sort(key=lambda e: e.step_order)
    return ex


@router.post("/failover", response_model=RecoveryExerciseOut, status_code=201)
def trigger_failover(payload: StartExerciseRequest, db: Session = Depends(get_db)):
    try:
        ex = run_failover_exercise(
            db,
            title=payload.title,
            scenario=payload.scenario,
            initiated_by=payload.initiated_by,
            simulate_outage=payload.simulate_outage,
            force_backup_before_failover=payload.force_backup_before_failover,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    ex.events.sort(key=lambda e: e.step_order)
    return ex


@router.post("/failback", response_model=RecoveryExerciseOut, status_code=201)
def trigger_failback(payload: FailbackRequest, db: Session = Depends(get_db)):
    try:
        ex = run_failback_to_primary(
            db,
            initiated_by=payload.initiated_by,
            notes=payload.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    ex.events.sort(key=lambda e: e.step_order)
    return ex
