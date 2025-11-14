from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Any, Dict, List

from app.commands.confirm_leave import ConfirmLeaveRequest


router = APIRouter(prefix="/confirm", tags=["confirm"])


class ConfirmPayload(BaseModel):
    data: Dict[str, Any] = Field(..., description="Payload JSON đã trả về khi status=ready")
    # Có thể mở rộng để hỗ trợ nhiều dòng loại phép khác nhau
    additional_requests: List[Dict[str, Any]] = Field(default=[], description="Danh sách yêu cầu nghỉ phép bổ sung")


@router.post("/leave")
def confirm_leave(payload: ConfirmPayload):
    try:
        cmd = ConfirmLeaveRequest()
        
        # Xử lý yêu cầu chính
        main_result = cmd.execute(payload.data)
        
        # Xử lý các yêu cầu bổ sung (nhiều dòng loại phép)
        additional_results = []
        for additional_req in payload.additional_requests:
            try:
                result = cmd.execute(additional_req)
                additional_results.append({
                    "request": additional_req,
                    "result": result,
                    "status": "success"
                })
            except Exception as ex:
                additional_results.append({
                    "request": additional_req,
                    "error": str(ex),
                    "status": "error"
                })
        
        return {
            "status": "submitted", 
            "main_request": {
                "payload": payload.data,
                "result": main_result
            },
            "additional_requests": additional_results,
            "total_requests": 1 + len(payload.additional_requests)
        }
    except Exception as ex:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=str(ex)) from ex


