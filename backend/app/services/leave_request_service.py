from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any, List
from dateutil import parser as date_parser
from datetime import datetime, timedelta
import re
from sqlalchemy.orm import Session

from infrastructure.db import SessionLocal
from infrastructure.db.models import LeaveType
from .gemini_service import GeminiService


# Domain DTOs
@dataclass
class LeaveDay:
    """Thông tin một ngày nghỉ"""
    date: str  # yyyy-MM-dd
    start_time: str  # HH:mm
    end_time: str    # HH:mm
    leave_type_code: str  # Loại phép cho ngày này
    
    def get_start_date(self) -> str:
        """Trả về start_date dạng yyyy-MM-dd HH:mm"""
        return f"{self.date} {self.start_time}"
    
    def get_end_date(self) -> str:
        """Trả về end_date dạng yyyy-MM-dd HH:mm"""
        return f"{self.date} {self.end_time}"
    
    def update_info(self, leave_type_code: str = None, start_time: str = None, end_time: str = None):
        """Cập nhật thông tin cho ngày nghỉ"""
        if leave_type_code:
            self.leave_type_code = leave_type_code
        if start_time:
            self.start_time = start_time
        if end_time:
            self.end_time = end_time

@dataclass
class LeaveRequest:
    leave_days: List[LeaveDay]  # Danh sách các ngày nghỉ
    reason: Optional[str]      # Lý do nghỉ dạng text

    def to_payload(self) -> dict:
        """Chuyển đổi thành payload cho API ngoài"""
        return {
            "leave_days": [
                {
                    "start_date": day.get_start_date(),
                    "end_date": day.get_end_date(),
                    "leave_type_code": day.leave_type_code
                }
                for day in self.leave_days
            ],
            "reason": self.reason or ""
        }

    def required_missing(self) -> List[str]:
        """Kiểm tra các trường bắt buộc còn thiếu"""
        missing: List[str] = []
        
        print(f"DEBUG: required_missing - leave_days: {self.leave_days}")
        print(f"DEBUG: required_missing - reason: '{self.reason}'")
        
        # Kiểm tra leave_days
        if not self.leave_days:
            missing.append("leave_days")
            print(f"DEBUG: required_missing - added 'leave_days' to missing")
        else:
            # Kiểm tra chi tiết từng ngày nghỉ
            for i, day in enumerate(self.leave_days):
                print(f"DEBUG: required_missing - checking day {i}: leave_type_code='{day.leave_type_code}', start_time='{day.start_time}', end_time='{day.end_time}'")
                
                # Kiểm tra leave_type_code
                if not day.leave_type_code or not day.leave_type_code.strip():
                    missing.append(f"leave_type_code_day_{i}")
                    print(f"DEBUG: required_missing - added 'leave_type_code_day_{i}' to missing")
                
                # Kiểm tra thời gian
                if not day.start_time or not day.end_time:
                    missing.append(f"time_range_day_{i}")
                    print(f"DEBUG: required_missing - added 'time_range_day_{i}' to missing")
        
        # Kiểm tra reason
        if not self.reason or not self.reason.strip():
            missing.append("reason")
            print(f"DEBUG: required_missing - added 'reason' to missing")
        
        print(f"DEBUG: required_missing - final missing: {missing}")
        return missing

    def is_complete(self) -> bool:
        """Kiểm tra xem đã đủ thông tin chưa"""
        return len(self.required_missing()) == 0

    def add_leave_day(self, date: str, leave_type_code: str = None, start_time: str = None, end_time: str = None):
        """Thêm một ngày nghỉ"""
        if not start_time or not end_time:
            # Lấy giờ làm việc từ DB
            from infrastructure.db import SessionLocal
            from infrastructure.db.models import WorkSchedule
            
            db = SessionLocal()
            try:
                work_schedule = db.query(WorkSchedule).first()
                if work_schedule:
                    start_time = work_schedule.start_time
                    end_time = work_schedule.end_time
                else:
                    start_time = "09:00"
                    end_time = "17:00"
            finally:
                db.close()
        
        leave_day = LeaveDay(
            date=date,
            start_time=start_time,
            end_time=end_time,
            leave_type_code=leave_type_code or ""  # Để trống nếu không có
        )
        self.leave_days.append(leave_day)


class LeaveRequestOrchestrator:
    """Orchestrator thu thập thông tin nghỉ phép từ prompt tự nhiên.
    
    Logic: Phân tích prompt → Cập nhật state → Kiểm tra đủ thông tin → 
    Trả về JSON hoặc hỏi thêm thông tin còn thiếu.
    """

    # Cache session trong memory (sẽ thay bằng Redis sau)
    _sessions: Dict[str, LeaveRequest] = {}
    
    def __init__(self):
        """Khởi tạo orchestrator với Gemini service"""
        self.gemini_service = GeminiService()

    def _get_leave_types_from_db(self) -> List[Dict[str, str]]:
        """Lấy danh sách loại phép từ DB"""
        db = SessionLocal()
        try:
            leave_types = db.query(LeaveType).all()
            return [{"code": lt.code, "name": lt.name} for lt in leave_types]
        finally:
            db.close()

    def _detect_leave_type_from_text(self, text: str) -> Optional[str]:
        """Detect loại phép từ text user qua NLP và so khớp với DB"""
        leave_types = self._get_leave_types_from_db()
        text_lower = text.lower()
        
        # Mapping từ khóa cho từng loại phép
        keyword_mappings = {
            "ANNUAL": ["phep nam", "nghi phep nam", "annual", "nghỉ phép năm", "phép năm", "nghỉ năm", "phép thường", "nghỉ phép"],
            "SICK": ["om", "nghi om", "sick", "nghỉ ốm", "ốm", "bệnh", "nghỉ bệnh", "phép ốm"],
            "UNPAID": ["khong luong", "unpaid", "không lương", "nghỉ không lương", "phép không lương"]
        }
        
        # Tìm kiếm theo keyword mapping
        for code, keywords in keyword_mappings.items():
            for keyword in keywords:
                if keyword in text_lower:
                    # Kiểm tra xem code có tồn tại trong DB không
                    if any(lt["code"] == code for lt in leave_types):
                        return code
        
        # Tìm kiếm theo tên loại phép trong DB
        for leave_type in leave_types:
            if leave_type["name"].lower() in text_lower:
                return leave_type["code"]
        
        return None

    def _ensure_session(self, session_id: Optional[str]) -> str:
        """Đảm bảo session tồn tại, tạo mới nếu cần"""
        print(f"DEBUG: _ensure_session called with session_id: {session_id}")
        print(f"DEBUG: Current sessions: {list(self._sessions.keys())}")
        
        if session_id and session_id in self._sessions:
            print(f"DEBUG: Using existing session: {session_id}")
            return session_id
        
        # Tạo session ID mới
        new_id = session_id or "sess-"
        counter = 1
        candidate = new_id
        while candidate in self._sessions:
            counter += 1
            candidate = f"{new_id}{counter}"
        
        print(f"DEBUG: Creating new session: {candidate}")
        self._sessions[candidate] = LeaveRequest(
            leave_days=[], reason=None
        )
        print(f"DEBUG: Sessions after create: {list(self._sessions.keys())}")
        return candidate

    def _parse_dates(self, text: str) -> Dict[str, Optional[str]]:
        """Parse ngày tháng từ text với logic thông minh hơn"""
        text_lower = text.lower()
        
        # Xử lý các trường hợp đặc biệt
        if "ngày mai" in text_lower or "tomorrow" in text_lower:
            tomorrow = datetime.now() + timedelta(days=1)
            return {
                "start_date": tomorrow.strftime("%Y-%m-%d 09:00"),
                "end_date": tomorrow.strftime("%Y-%m-%d 17:00")
            }
        
        if "hôm nay" in text_lower or "today" in text_lower:
            today = datetime.now()
            return {
                "start_date": today.strftime("%Y-%m-%d 09:00"),
                "end_date": today.strftime("%Y-%m-%d 17:00")
            }
        
        # Parse ngày tháng cụ thể
        tokens = [t.strip(",. ") for t in text.replace("\n", " ").split(" ") if t.strip()]
        found = []
        
        for t in tokens:
            try:
                # Thử parse với nhiều format
                dt = date_parser.parse(t, dayfirst=True, yearfirst=False, fuzzy=True)
                # Mặc định 09:00 nếu không có giờ
                if dt.hour == 0 and dt.minute == 0:
                    dt = dt.replace(hour=9, minute=0)
                found.append(dt.strftime("%Y-%m-%d %H:%M"))
            except Exception:  # noqa: BLE001
                continue
        
        if len(found) >= 2:
            return {"start_date": found[0], "end_date": found[1]}
        if len(found) == 1:
            return {"start_date": found[0], "end_date": found[0]}
        
        return {"start_date": None, "end_date": None}

    def _parse_reason(self, text: str) -> Optional[str]:
        """Parse lý do nghỉ phép từ text"""
        text_lower = text.lower()
        
        # Tìm từ khóa chỉ lý do
        reason_keywords = ["ly do", "reason", "vì", "vi", "do", "bởi vì", "bởi vi"]
        
        for keyword in reason_keywords:
            if keyword in text_lower:
                # Lấy phần text sau từ khóa
                idx = text_lower.find(keyword)
                reason_part = text[idx + len(keyword):].strip()
                if reason_part:
                    return reason_part
        
        # Nếu có từ "lý do" trong text, lấy phần sau
        if "lý do" in text_lower:
            idx = text_lower.find("lý do")
            reason_part = text[idx + len("lý do"):].strip()
            if reason_part:
                return reason_part
        
        return None

    def _generate_next_question(self, missing_fields: List[str], current_state: LeaveRequest) -> str:
        """Tạo câu hỏi tiếp theo thông minh dựa trên context"""
        print(f"DEBUG: _generate_next_question - missing_fields: {missing_fields}")
        print(f"DEBUG: _generate_next_question - current_state: {asdict(current_state)}")
        
        if not missing_fields:
            return ""
        
        questions = []
        
        # Kiểm tra leave_days (chưa có ngày nghỉ nào)
        if "leave_days" in missing_fields:
            questions.append("Vui lòng cho biết ngày bạn muốn nghỉ (VD: ngày mai, 16 tháng 7, từ ngày 16 đến 18)")
        
        # Kiểm tra chi tiết từng ngày
        for field in missing_fields:
            if field.startswith("leave_type_code_day_"):
                day_index = int(field.split("_")[-1])
                if day_index < len(current_state.leave_days):
                    day = current_state.leave_days[day_index]
                    questions.append(f"Vui lòng cho biết hình thức nghỉ cho ngày {day.date}")
            
            elif field.startswith("time_range_day_"):
                day_index = int(field.split("_")[-1])
                if day_index < len(current_state.leave_days):
                    day = current_state.leave_days[day_index]
                    questions.append(f"Vui lòng cho biết thời gian bắt đầu và kết thúc cho ngày {day.date}")
        
        # Kiểm tra reason
        if "reason" in missing_fields:
            questions.append("Vui lòng cho biết lý do nghỉ phép")
        
        print(f"DEBUG: _generate_next_question - questions: {questions}")
        
        if questions:
            return "\n".join(questions)
        
        return "Vui lòng cung cấp thêm thông tin về yêu cầu nghỉ phép của bạn."

    def _check_cancel_request(self, message: str, session_id: str) -> Optional[Dict[str, Any]]:
        """Kiểm tra yêu cầu hủy/làm lại từ đầu
        
        Returns:
            Dict nếu phát hiện yêu cầu hủy, None nếu không phải
        """
        cancel_keywords = ["hủy", "huy", "cancel", "dừng", "dung", "thôi", "thoi", 
                          "làm lại", "lam lai", "reset", "xóa", "xoa", "delete", "clear"]
        message_lower = message.lower().strip()
        
        for keyword in cancel_keywords:
            if keyword in message_lower:
                # Kiểm tra nếu đã có dữ liệu trong session
                if session_id in self._sessions and (self._sessions[session_id].leave_days or self._sessions[session_id].reason):
                    # Có dữ liệu -> yêu cầu xác nhận hủy
                    return {
                        "status": "pending_cancel",
                        "message": "⚠️ Bạn có chắc chắn muốn hủy yêu cầu hiện tại không? Tất cả thông tin đã nhập sẽ bị mất.",
                        "session_id": session_id,
                        "current_state": asdict(self._sessions[session_id]) if session_id in self._sessions else None,
                        "missing_fields": [],
                        "confidence": 1.0
                    }
                else:
                    # Không có dữ liệu -> hủy ngay
                    if session_id in self._sessions:
                        del self._sessions[session_id]
                    
                    # Tạo session_id mới để tránh conflict
                    import uuid
                    new_session_id = str(uuid.uuid4())
                    
                    return {
                        "status": "cancelled",
                        "message": "Đã hủy yêu cầu hiện tại. Bạn có thể bắt đầu yêu cầu nghỉ phép mới.",
                        "session_id": new_session_id,
                        "current_state": None,
                        "missing_fields": ["leave_days"],
                        "confidence": 1.0
                    }
        
        return None

    def _check_confirmation_response(self, message: str, session_id: str, is_waiting_confirmation: bool) -> Optional[Dict[str, Any]]:
        """Kiểm tra phản hồi xác nhận/hủy từ người dùng
        
        Args:
            message: Tin nhắn từ người dùng
            session_id: ID của session
            is_waiting_confirmation: True nếu đang chờ xác nhận (status ready)
        
        Returns:
            Dict nếu phát hiện phản hồi xác nhận/hủy, None nếu không phải
        """
        if not is_waiting_confirmation:
            return None
        
        message_lower = message.lower().strip()
        
        # Từ khóa xác nhận
        confirm_keywords = ["có", "co", "yes", "ok", "đồng ý", "dong y", "xác nhận", "xac nhan", "confirm", "đúng", "dung"]
        # Từ khóa từ chối
        reject_keywords = ["không", "khong", "no", "từ chối", "tu choi", "hủy", "huy", "cancel", "không muốn", "khong muon"]
        
        # Kiểm tra xác nhận
        for keyword in confirm_keywords:
            if keyword in message_lower:
                # Người dùng xác nhận -> trả về status auto_confirm để frontend tự động xử lý
                # Không cần trả về thông tin chi tiết vì đã xác nhận rồi
                if session_id in self._sessions:
                    state = self._sessions[session_id]
                    return {
                        "status": "auto_confirm",
                        "data": state.to_payload(),
                        "missing_fields": [],
                        "session_id": session_id,
                        "payload": state.to_payload(),
                        "user_confirmed": True
                    }
        
        # Kiểm tra từ chối
        for keyword in reject_keywords:
            if keyword in message_lower:
                # Người dùng từ chối -> xóa session và bắt đầu lại
                if session_id in self._sessions:
                    del self._sessions[session_id]
                
                import uuid
                new_session_id = str(uuid.uuid4())
                
                return {
                    "status": "cancelled",
                    "message": "Đã hủy yêu cầu. Bạn có thể bắt đầu yêu cầu nghỉ phép mới.",
                    "session_id": new_session_id,
                    "current_state": None,
                    "missing_fields": ["leave_days"],
                    "confidence": 1.0
                }
        
        return None

    def process_message(self, message: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Xử lý tin nhắn từ user và trả về kết quả"""
        sid = self._ensure_session(session_id)
        
        # Kiểm tra yêu cầu hủy/làm lại từ đầu
        cancel_result = self._check_cancel_request(message, sid)
        if cancel_result:
            return cancel_result
        
        state = self._sessions[sid]
        
        # Kiểm tra nếu đã đủ thông tin và đang chờ xác nhận
        is_waiting_confirmation = state.is_complete()
        if is_waiting_confirmation:
            # Kiểm tra phản hồi xác nhận/hủy
            confirmation_result = self._check_confirmation_response(message, sid, is_waiting_confirmation)
            if confirmation_result:
                return confirmation_result

        # Sử dụng Gemini để extract thông tin
        current_state_dict = asdict(state)
        gemini_result = self.gemini_service.extract_leave_request_info(message, current_state_dict)
        
        print(f"DEBUG: Gemini result - {gemini_result}")
        print(f"DEBUG: Current date - {datetime.now()}")
        print(f"DEBUG: Tomorrow should be - {(datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')}")
        
        # Cập nhật state từ kết quả Gemini
        extracted_fields = gemini_result.get("extracted_fields", {})
        
        # Cập nhật leave_days - chỉ thêm mới nếu chưa có
        if extracted_fields.get("leave_days"):
            for day_info in extracted_fields["leave_days"]:
                # Parse start_date và end_date từ format "YYYY-MM-DD HH:MM"
                start_date_str = day_info["start_date"]
                end_date_str = day_info["end_date"]
                
                print(f"DEBUG: Parsing day_info - {day_info}")
                print(f"DEBUG: start_date_str - {start_date_str}")
                print(f"DEBUG: end_date_str - {end_date_str}")
                
                # Tách ngày và giờ
                date_part = start_date_str.split(" ")[0]  # YYYY-MM-DD
                start_time = start_date_str.split(" ")[1]  # HH:MM
                end_time = end_date_str.split(" ")[1]  # HH:MM
                
                print(f"DEBUG: Parsed date_part - {date_part}")
                print(f"DEBUG: Parsed start_time - {start_time}")
                print(f"DEBUG: Parsed end_time - {end_time}")
                
                # Kiểm tra xem ngày này đã tồn tại chưa
                existing_day = None
                for day in state.leave_days:
                    if day.date == date_part:
                        existing_day = day
                        break
                
                if existing_day:
                    # Cập nhật thông tin cho ngày đã tồn tại
                    existing_day.update_info(
                        leave_type_code=day_info.get("leave_type"),
                        start_time=start_time,
                        end_time=end_time
                    )
                    print(f"DEBUG: Updated existing day - {existing_day}")
                else:
                    # Thêm ngày mới - chỉ thêm leave_type_code nếu có
                    state.add_leave_day(
                        date=date_part,
                        leave_type_code=day_info.get("leave_type"),
                        start_time=start_time,
                        end_time=end_time
                    )
                    print(f"DEBUG: Added new day")
        
        if extracted_fields.get("reason"):
            state.reason = extracted_fields["reason"]

        # Debug logging
        print(f"DEBUG: Updated state - {asdict(state)}")

        # Kiểm tra thông tin còn thiếu
        missing = state.required_missing()
        print(f"DEBUG: Missing fields - {missing}")
        
        if missing:
            # Sử dụng câu hỏi từ Gemini hoặc fallback
            next_question = gemini_result.get("next_question") or self._generate_next_question(missing, state)
            leave_types = self._get_leave_types_from_db()
            
            # Tính toán progress chính xác hơn
            total_required = 2  # leave_days và reason
            completed = 0
            if state.leave_days and all(day.leave_type_code and day.start_time and day.end_time for day in state.leave_days):
                completed += 1
            if state.reason and state.reason.strip():
                completed += 1
            
            response = {
                "status": "need_more_info",
                "data": asdict(state),
                "missing_fields": missing,
                "session_id": sid,
                "next_question": next_question,
                "available_leave_types": leave_types,
                "progress": {
                    "total_fields": total_required,
                    "completed_fields": completed,
                    "completion_percentage": round(completed / total_required * 100, 1)
                }
            }
            print(f"DEBUG: Returning need_more_info response - {response}")
            return response
        else:
            # Đủ thông tin → trả về JSON để xác nhận
            response = {
                "status": "ready",
                "data": state.to_payload(),
                "missing_fields": [],
                "session_id": sid,
                "confirm_message": (
                    f"✅ Đã thu thập đủ thông tin!\n"
                    f"• Số ngày nghỉ: {len(state.leave_days)}\n"
                    f"• Chi tiết: " + ", ".join([
                        f"{day.get_start_date()} → {day.get_end_date()} ({day.leave_type_code})"
                        for day in state.leave_days
                    ]) + f"\n"
                    f"• Lý do: {state.reason or 'Không có'}"
                ),
                "payload": state.to_payload(),
                "show_confirm_buttons": True  # Flag để frontend hiển thị nút
            }
            print(f"DEBUG: Returning ready response - {response}")
            return response

    def confirm_cancel(self, session_id: str) -> Dict[str, Any]:
        """Xác nhận hủy session"""
        print(f"DEBUG: confirm_cancel called with session_id: {session_id}")
        print(f"DEBUG: Current sessions before delete: {list(self._sessions.keys())}")
        
        if session_id in self._sessions:
            old_session_data = self._sessions[session_id]
            print(f"DEBUG: Deleting session {session_id} with data: {asdict(old_session_data)}")
            del self._sessions[session_id]
            print(f"DEBUG: Sessions after delete: {list(self._sessions.keys())}")
            
            # Tạo session_id mới để tránh conflict
            import uuid
            new_session_id = str(uuid.uuid4())
            print(f"DEBUG: Generated new session_id: {new_session_id}")
            
            return {
                "status": "cancelled",
                "message": "Đã hủy yêu cầu hiện tại. Bạn có thể bắt đầu yêu cầu nghỉ phép mới.",
                "session_id": new_session_id,
                "current_state": None,
                "missing_fields": ["leave_days"],
                "confidence": 1.0
            }
        else:
            print(f"DEBUG: Session {session_id} not found")
            return {
                "status": "error",
                "message": "Session không tồn tại",
                "session_id": session_id
            }

    def clear_session(self, session_id: str) -> Dict[str, Any]:
        """Xóa session sau khi đã xác nhận hoặc hủy"""
        print(f"DEBUG: clear_session called with session_id: {session_id}")
        print(f"DEBUG: Current sessions before delete: {list(self._sessions.keys())}")
        
        if session_id in self._sessions:
            del self._sessions[session_id]
            print(f"DEBUG: Session {session_id} deleted")
            print(f"DEBUG: Sessions after delete: {list(self._sessions.keys())}")
            
            # Tạo session_id mới để tránh conflict
            import uuid
            new_session_id = str(uuid.uuid4())
            
            return {
                "status": "success",
                "message": "Session đã được xóa",
                "session_id": new_session_id
            }
        else:
            return {
                "status": "success",
                "message": "Session không tồn tại hoặc đã được xóa",
                "session_id": session_id
            }


