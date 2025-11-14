from __future__ import annotations

import os
from typing import Any, Dict, List

from infrastructure.external.http_client import HttpClient
from app.services.leave_request_service import LeaveRequest


class ConfirmLeaveRequest:
    def __init__(self, http_client: HttpClient | None = None) -> None:
        self.http_client = http_client or HttpClient()
        # URL cấu hình qua env
        self.target_url = os.getenv("EXTERNAL_CREATE_LEAVE_URL", "http://localhost:9000/api/leave-requests")

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        # Chuyển đổi payload từ intake thành format API ngoài
        leave_request = LeaveRequest(
            employee_id=payload.get("employee_id"),
            leave_type_code=payload.get("leave_type_code"),
            start_date=payload.get("start_date"),
            end_date=payload.get("end_date"),
            reason=payload.get("reason")
        )
        
        # Sử dụng method to_payload() để chuyển đổi format
        api_payload = leave_request.to_payload()
        
        # Gọi API ngoài
        res = self.http_client.post_json(self.target_url, api_payload)
        res.raise_for_status()
        try:
            return res.json()
        except Exception:  # noqa: BLE001
            return {"status": "ok", "raw": res.text}


