import os
import sys

# Ensure imports from project packages work regardless of CWD
CURRENT_DIR = os.path.dirname(__file__)
BACKEND_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, os.pardir))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Literal
from app.services.leave_request_service import LeaveRequestOrchestrator
from fastapi.middleware.cors import CORSMiddleware
from services_api.routers.reference import router as reference_router
from services_api.routers.confirm import router as confirm_router
from infrastructure.db import engine, SessionLocal
from infrastructure.db.models import Base, seed_reference_data

app = FastAPI(title="Task Assistant API", version="0.1.0")

# CORS (mở cho dev)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize service
leave_service = LeaveRequestOrchestrator()


class IntakeMessage(BaseModel):
    message: str = Field(..., description="User natural-language prompt")
    session_id: Optional[str] = Field(None, description="Conversation session id")


class IntakeResponse(BaseModel):
    status: Literal["need_more_info", "ready", "error", "cancelled", "pending_cancel", "auto_confirm"]
    data: Optional[dict] = None
    missing_fields: Optional[list[str]] = None
    session_id: Optional[str] = None
    next_question: Optional[str] = None
    available_leave_types: Optional[list[dict]] = None
    progress: Optional[dict] = None
    confirm_message: Optional[str] = None
    payload: Optional[dict] = None
    message: Optional[str] = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/intake/leave", response_model=IntakeResponse)
def intake_leave(payload: IntakeMessage):
    try:
        result = leave_service.process_message(payload.message, payload.session_id)
        return result
    except Exception as ex:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(ex)) from ex


@app.post("/intake/cancel", response_model=IntakeResponse)
def confirm_cancel(payload: dict):
    """Xác nhận hủy yêu cầu"""
    try:
        session_id = payload.get("session_id")
        if not session_id:
            raise HTTPException(status_code=400, detail="session_id is required")
        
        result = leave_service.confirm_cancel(session_id)
        return result
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex)) from ex


@app.post("/intake/clear-session")
def clear_session(payload: dict):
    """Xóa session sau khi đã xác nhận hoặc hủy"""
    try:
        session_id = payload.get("session_id")
        if not session_id:
            raise HTTPException(status_code=400, detail="session_id is required")
        
        result = leave_service.clear_session(session_id)
        return result
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex)) from ex


# Routers
app.include_router(reference_router)
app.include_router(confirm_router)


@app.on_event("startup")
def on_startup():
    print("✅ API starting up...")
    
    # Create tables and seed demo data, tolerate DB down during dev
    try:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            seed_reference_data(db)
            print("✅ Database initialized successfully")
        finally:
            db.close()
    except Exception as e:  # noqa: BLE001
        # Skip DB init if postgres not available (dev convenience)
        print(f"⚠️ Database not available: {e}")


if __name__ == "__main__":
    # Cho phép chạy trực tiếp: `python services_api/main.py`
    import uvicorn
    uvicorn.run("services_api.main:app", host="0.0.0.0", port=8000, reload=True)


