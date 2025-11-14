# Tài liệu Luồng Xử Lý - Task Assistant LangGraph

## Tổng quan

Tài liệu này mô tả chi tiết luồng xử lý từ khi user gửi prompt đến khi nhận được kết quả trả về.

## Luồng Xử Lý Chính

### 1. Entry Point - API Endpoint

**File:** `backend/services_api/main.py` (dòng 58-64)

```python
@app.post("/intake/leave", response_model=IntakeResponse)
def intake_leave(payload: IntakeMessage):
    try:
        result = leave_service.process_message(payload.message, payload.session_id)
        return result
    except Exception as ex:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(ex)) from ex
```

**Input:**
- `message`: Tin nhắn tự nhiên từ user (VD: "Tôi muốn nghỉ phép ngày mai")
- `session_id`: ID phiên làm việc (optional, tự tạo nếu không có)

**Output:** `IntakeResponse` với các trường:
- `status`: "need_more_info" | "ready" | "error" | "cancelled" | "pending_cancel"
- `data`: Dữ liệu yêu cầu nghỉ phép hiện tại
- `missing_fields`: Danh sách các trường còn thiếu
- `session_id`: ID phiên làm việc
- `next_question`: Câu hỏi tiếp theo (nếu cần)
- `available_leave_types`: Danh sách loại phép có sẵn
- `progress`: Tiến độ thu thập thông tin
- `confirm_message`: Thông báo xác nhận (khi đủ thông tin)
- `payload`: JSON payload sẵn sàng gửi (khi status="ready")

---

### 2. Service Layer - LeaveRequestOrchestrator

**File:** `backend/app/services/leave_request_service.py`

#### 2.1. Khởi tạo Session

**File:** `backend/app/services/leave_request_service.py` (dòng 176-198)

```python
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
```

- Kiểm tra session có tồn tại không
- Nếu không có, tạo session mới với `LeaveRequest` rỗng
- Session được lưu trong memory (`_sessions` dict)

#### 2.2. Xử Lý Yêu Cầu Hủy

**File:** `backend/app/services/leave_request_service.py` (dòng 308-342)

```python
# Kiểm tra yêu cầu hủy/làm lại từ đầu
cancel_keywords = ["hủy", "huy", "cancel", "dừng", "dung", "thôi", "thoi", 
                  "làm lại", "lam lai", "reset", "xóa", "xoa", "delete", "clear"]
message_lower = message.lower().strip()

for keyword in cancel_keywords:
    if keyword in message_lower:
        # Kiểm tra nếu đã có dữ liệu trong session
        if sid in self._sessions and (self._sessions[sid].leave_days or self._sessions[sid].reason):
            # Có dữ liệu -> yêu cầu xác nhận hủy
            return {
                "status": "pending_cancel",
                "message": "⚠️ Bạn có chắc chắn muốn hủy yêu cầu hiện tại không? Tất cả thông tin đã nhập sẽ bị mất.",
                "session_id": sid,
                "current_state": asdict(self._sessions[sid]) if sid in self._sessions else None,
                "missing_fields": [],
                "confidence": 1.0
            }
        else:
            # Không có dữ liệu -> hủy ngay
            if sid in self._sessions:
                del self._sessions[sid]
            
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
```

- Kiểm tra từ khóa hủy trong message
- Nếu có dữ liệu → trả về `pending_cancel` (cần xác nhận)
- Nếu không có dữ liệu → hủy ngay và trả về `cancelled`

#### 2.3. Trích Xuất Thông Tin bằng Gemini

**File:** `backend/app/services/leave_request_service.py` (dòng 344-348)

```python
state = self._sessions[sid]

# Sử dụng Gemini để extract thông tin
current_state_dict = asdict(state)
gemini_result = self.gemini_service.extract_leave_request_info(message, current_state_dict)
```

**File:** `backend/app/services/gemini_service.py` (dòng 47-58)

```python
def extract_leave_request_info(self, message: str, current_state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract leave request information from natural language message
    """
    prompt = self._build_extraction_prompt(message, current_state)
    
    try:
        response = self.model.generate_content(prompt)
        return self._parse_extraction_response(response.text)
    except Exception as e:
        print(f"Error calling Gemini API: {e}")
        return self._fallback_extraction(message, current_state)
```

**Quy trình:**
1. Xây dựng prompt với context hiện tại và thông tin ngày tháng
2. Gọi Gemini API để trích xuất thông tin
3. Parse JSON response từ Gemini
4. Nếu lỗi → fallback về `TimeParserService` để parse thủ công

**Prompt được xây dựng:**

**File:** `backend/app/services/gemini_service.py` (dòng 60-115)

```python
def _build_extraction_prompt(self, message: str, current_state: Dict[str, Any]) -> str:
    """Build prompt for information extraction"""
    from datetime import datetime, timedelta
    
    # Tính toán ngày mai và hôm nay
    current_date = datetime.now()
    tomorrow = current_date + timedelta(days=1)
    today = current_date
    
    return f"""
Bạn là một AI assistant chuyên xử lý yêu cầu nghỉ phép bằng tiếng Việt. Hãy trích xuất thông tin từ tin nhắn của người dùng.

Tin nhắn hiện tại: "{message}"

Trạng thái hiện tại: {current_state}

THÔNG TIN NGÀY HIỆN TẠI:
- Hôm nay: {today.strftime('%Y-%m-%d')}
- Ngày mai: {tomorrow.strftime('%Y-%m-%d')}
- Năm hiện tại: {current_date.year}
- Tháng hiện tại: {current_date.month}

Hãy trích xuất các thông tin sau (nếu có):
1. leave_days: Danh sách các ngày nghỉ (array of objects)
   - Mỗi ngày có: start_date (YYYY-MM-DD HH:MM), end_date (YYYY-MM-DD HH:MM), leave_type (ANNUAL/SICK/UNPAID)
   - Hỗ trợ nhiều ngày: "từ ngày 16 đến ngày 18", "ngày 16 và 17"
   - Format ngày: "ngày mai", "16 tháng 7", "16/7", "ngày 16"
   - Nếu thiếu tháng → lấy tháng hiện tại ({current_date.month})
   - Nếu thiếu năm → lấy năm hiện tại ({current_date.year})
   - Nếu không có giờ → lấy giờ làm việc chuẩn (09:00-17:00)
2. reason: Lý do nghỉ phép (chỉ lấy phần lý do, không bao gồm từ "lý do")

Trả về kết quả dưới dạng JSON:
{{
    "extracted_fields": {{
        "leave_days": [
            {{
                "start_date": "YYYY-MM-DD HH:MM",
                "end_date": "YYYY-MM-DD HH:MM", 
                "leave_type": "ANNUAL/SICK/UNPAID"
            }}
        ],
        "reason": "giá trị hoặc null"
    }},
    "confidence": 0.0-1.0,
    "missing_fields": ["danh sách các trường còn thiếu"],
    "next_question": "câu hỏi tiếp theo để thu thập thông tin còn thiếu"
}}

QUAN TRỌNG: 
- "ngày mai" phải là {tomorrow.strftime('%Y-%m-%d')}
- "hôm nay" phải là {today.strftime('%Y-%m-%d')}
- Sử dụng năm hiện tại ({current_date.year}) khi parse ngày tháng.

Chỉ trả về JSON, không có text khác.
"""
```

**Kết quả từ Gemini:**
```json
{
    "extracted_fields": {
        "leave_days": [
            {
                "start_date": "2024-07-16 09:00",
                "end_date": "2024-07-16 17:00",
                "leave_type": "ANNUAL"
            }
        ],
        "reason": "nghỉ phép năm"
    },
    "confidence": 0.9,
    "missing_fields": [],
    "next_question": ""
}
```

#### 2.4. Cập Nhật State

**File:** `backend/app/services/leave_request_service.py` (dòng 354-403)

```python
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
```

**Logic:**
- Parse `leave_days` từ kết quả Gemini
- Kiểm tra ngày đã tồn tại → cập nhật
- Ngày mới → thêm vào danh sách
- Cập nhật `reason` nếu có

#### 2.5. Kiểm Tra Thông Tin Còn Thiếu

**File:** `backend/app/services/leave_request_service.py` (dòng 408-439)

```python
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
```

**Validation logic:**

**File:** `backend/app/services/leave_request_service.py` (dòng 60-92)

```python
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
```

**Các trường bắt buộc:**
- `leave_days`: Ít nhất 1 ngày nghỉ
- Mỗi ngày nghỉ phải có:
  - `leave_type_code`: Loại phép (ANNUAL/SICK/UNPAID)
  - `start_time` và `end_time`: Thời gian nghỉ
- `reason`: Lý do nghỉ phép

#### 2.6. Trả Về Kết Quả

**Trường hợp 1: Cần thêm thông tin (`need_more_info`)**

**File:** `backend/app/services/leave_request_service.py` (dòng 425-437)

```python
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
```

**Trường hợp 2: Đủ thông tin (`ready`)**

**File:** `backend/app/services/leave_request_service.py` (dòng 440-459)

```python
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
        "payload": state.to_payload()
    }
    print(f"DEBUG: Returning ready response - {response}")
    return response
```

**Payload format:**

**File:** `backend/app/services/leave_request_service.py` (dòng 46-58)

```python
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
```

---

### 3. Xác Nhận Yêu Cầu (Khi status="ready")

**File:** `backend/services_api/routers/confirm.py` (dòng 19-54)

```python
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
```

---

## Sơ Đồ Luồng Xử Lý

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. USER GỬI REQUEST                                             │
│    POST /intake/leave                                            │
│    { message: "Tôi muốn nghỉ phép ngày mai", session_id: ... } │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. FastAPI ENDPOINT                                             │
│    services_api/main.py::intake_leave()                         │
│    → leave_service.process_message()                            │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ 3. LEAVE REQUEST ORCHESTRATOR                                   │
│    leave_request_service.py::process_message()                  │
│                                                                  │
│    3.1. _ensure_session()                                       │
│         → Tạo/kiểm tra session                                  │
│                                                                  │
│    3.2. Kiểm tra từ khóa hủy                                    │
│         → Nếu có → trả về pending_cancel/cancelled              │
│                                                                  │
│    3.3. Gọi Gemini Service                                      │
│         → gemini_service.extract_leave_request_info()          │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ 4. GEMINI SERVICE                                               │
│    gemini_service.py::extract_leave_request_info()              │
│                                                                  │
│    4.1. _build_extraction_prompt()                              │
│         → Xây dựng prompt với context                           │
│                                                                  │
│    4.2. model.generate_content(prompt)                           │
│         → Gọi Gemini API                                        │
│                                                                  │
│    4.3. _parse_extraction_response()                            │
│         → Parse JSON từ response                                │
│                                                                  │
│    4.4. Nếu lỗi → _fallback_extraction()                        │
│         → Sử dụng TimeParserService                            │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ 5. CẬP NHẬT STATE                                               │
│    leave_request_service.py::process_message()                  │
│                                                                  │
│    5.1. Parse leave_days từ kết quả Gemini                      │
│    5.2. Cập nhật/thêm ngày nghỉ vào state                       │
│    5.3. Cập nhật reason                                         │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ 6. VALIDATION                                                    │
│    leave_request_service.py::process_message()                  │
│                                                                  │
│    6.1. state.required_missing()                                │
│         → Kiểm tra các trường bắt buộc                          │
│                                                                  │
│    6.2. Nếu thiếu:                                              │
│         → status = "need_more_info"                             │
│         → Trả về next_question, missing_fields, progress        │
│                                                                  │
│    6.3. Nếu đủ:                                                  │
│         → status = "ready"                                      │
│         → Trả về payload, confirm_message                       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ 7. TRẢ VỀ KẾT QUẢ                                               │
│    IntakeResponse                                               │
│    {                                                            │
│      status: "need_more_info" | "ready" | ...                   │
│      data: {...},                                               │
│      session_id: "...",                                         │
│      next_question: "...",                                      │
│      payload: {...}                                             │
│    }                                                            │
└─────────────────────────────────────────────────────────────────┘
```

---

## Các Trạng Thái Response

### 1. `need_more_info`
Khi còn thiếu thông tin bắt buộc:
- `missing_fields`: Danh sách trường còn thiếu
- `next_question`: Câu hỏi để thu thập thông tin
- `progress`: Tiến độ (% hoàn thành)
- `available_leave_types`: Danh sách loại phép có sẵn

### 2. `ready`
Khi đã đủ thông tin:
- `payload`: JSON sẵn sàng gửi
- `confirm_message`: Thông báo xác nhận
- `data`: Dữ liệu đầy đủ

### 3. `pending_cancel`
Khi user yêu cầu hủy nhưng có dữ liệu:
- Cần gọi `/intake/cancel` với `session_id` để xác nhận

### 4. `cancelled`
Khi đã hủy thành công:
- `session_id` mới được tạo
- State được reset

### 5. `error`
Khi có lỗi xảy ra:
- `message`: Thông báo lỗi

---

## Lưu Ý Quan Trọng

### 1. Session Management
- Session được lưu trong memory (`_sessions` dict)
- Mỗi session chứa một `LeaveRequest` object
- Session ID được tạo tự động nếu không có

### 2. LangGraph Service
- **Hiện tại KHÔNG được sử dụng** trong luồng chính
- `LangGraphService` đã được implement nhưng chưa tích hợp
- Luồng hiện tại sử dụng trực tiếp `GeminiService` và `LeaveRequestOrchestrator`

### 3. Fallback Mechanism
- Nếu Gemini API lỗi → sử dụng `TimeParserService` để parse thủ công
- Đảm bảo hệ thống vẫn hoạt động khi Gemini không khả dụng

### 4. Database Integration
- `LeaveType` được lấy từ database để validate
- `WorkSchedule` được dùng để lấy giờ làm việc mặc định

---

## Ví Dụ Luồng Xử Lý

### Ví dụ 1: User gửi thông tin đầy đủ ngay lần đầu

**Request:**
```json
{
  "message": "Tôi muốn nghỉ phép năm ngày mai, lý do là nghỉ phép năm",
  "session_id": null
}
```

**Luồng:**
1. Tạo session mới
2. Gemini extract: `leave_days=[{date: "2024-07-16", leave_type: "ANNUAL"}], reason="nghỉ phép năm"`
3. Cập nhật state
4. Validation: Đủ thông tin
5. **Response:** `status="ready"` với payload đầy đủ

### Ví dụ 2: User gửi thông tin thiếu

**Request 1:**
```json
{
  "message": "Tôi muốn nghỉ phép ngày mai",
  "session_id": null
}
```

**Response 1:**
```json
{
  "status": "need_more_info",
  "missing_fields": ["leave_type_code_day_0", "reason"],
  "next_question": "Vui lòng cho biết hình thức nghỉ cho ngày 2024-07-16 và lý do nghỉ phép",
  "session_id": "sess-1",
  "progress": {
    "completed_fields": 0,
    "total_fields": 2,
    "completion_percentage": 0.0
  }
}
```

**Request 2:**
```json
{
  "message": "Nghỉ phép năm, lý do là nghỉ phép năm",
  "session_id": "sess-1"
}
```

**Response 2:**
```json
{
  "status": "ready",
  "payload": {
    "leave_days": [{
      "start_date": "2024-07-16 09:00",
      "end_date": "2024-07-16 17:00",
      "leave_type_code": "ANNUAL"
    }],
    "reason": "nghỉ phép năm"
  },
  "session_id": "sess-1"
}
```

---

## Kết Luận

Luồng xử lý hiện tại:
1. **Đơn giản và hiệu quả**: Sử dụng Gemini trực tiếp để extract thông tin
2. **Có fallback**: TimeParserService khi Gemini lỗi
3. **Session-based**: Quản lý state qua session ID
4. **Incremental**: Thu thập thông tin từng bước, hỏi lại khi thiếu

**Chưa sử dụng LangGraph** trong luồng chính, mặc dù đã có implementation sẵn.

