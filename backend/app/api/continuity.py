from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.models import ContinuityPlan
from app.schemas.schemas import ContinuityPlanCreate, ContinuityPlanOut, ContinuityPlanUpdate

router = APIRouter(prefix="/api/continuity", tags=["Business Continuity Plans"])


@router.get("/plans", response_model=list[ContinuityPlanOut])
def list_plans(db: Session = Depends(get_db)):
    return db.query(ContinuityPlan).order_by(ContinuityPlan.priority_tier, ContinuityPlan.plan_code).all()


@router.post("/plans", response_model=ContinuityPlanOut, status_code=201)
def create_plan(payload: ContinuityPlanCreate, db: Session = Depends(get_db)):
    existing = db.query(ContinuityPlan).filter(ContinuityPlan.plan_code == payload.plan_code).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Plan code {payload.plan_code} already exists.")
    plan = ContinuityPlan(**payload.model_dump(), last_reviewed_at=datetime.now(timezone.utc))
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.patch("/plans/{plan_id}", response_model=ContinuityPlanOut)
def update_plan(plan_id: int, payload: ContinuityPlanUpdate, db: Session = Depends(get_db)):
    plan = db.query(ContinuityPlan).filter(ContinuityPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Continuity plan not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(plan, k, v)
    plan.last_reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(plan)
    return plan
