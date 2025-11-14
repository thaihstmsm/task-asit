from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from infrastructure.db import get_db, engine
from infrastructure.db.models import LeaveType, Vehicle


router = APIRouter(prefix="/reference", tags=["reference"])


@router.get("/leave-types")
def list_leave_types(db: Session = Depends(get_db)):
    items = db.query(LeaveType).all()
    return [
        {"code": lt.code, "name": lt.name}
        for lt in items
    ]


@router.get("/vehicles")
def list_vehicles(db: Session = Depends(get_db)):
    items = db.query(Vehicle).all()
    return [
        {"id": v.id, "plate": v.plate}
        for v in items
    ]


