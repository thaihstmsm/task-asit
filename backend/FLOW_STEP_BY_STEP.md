# Luồng Xử Lý Chi Tiết - Theo Thứ Tự Từng Bước

Tài liệu này mô tả chi tiết luồng xử lý từ khi nhận prompt của user đến khi trả về kết quả, theo đúng thứ tự thời gian thực thi.

---

## 📋 Tổng Quan Luồng

```
User Prompt → API Endpoint → Session Management → Intent Detection → 
Data Extraction (Gemini) → State Update → Validation → Response
```

---

## 🔄 Luồng Xử Lý Chi Tiết

### **BƯỚC 1: Nhận Request từ User**

**File:** `backend/services_api/main.py` (dòng 58-64)

**Input:**
```json
{
  "message": "Tôi muốn nghỉ phép năm ngày mai, lý do là nghỉ phép năm",
  "session_id": null
}
```

**Code xử lý:**
```python
@app.post("/intake/leave", response_model=IntakeResponse)
def intake_leave(payload: IntakeMessage):
    try:
        result = leave_service.process_message(payload.message, payload.session_id)
        return result
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex)) from ex
```

**Kết quả:** Gọi `LeaveRequestOrchestrator.process_message()`

---

### **BƯỚC 2: Quản Lý Session**

**File:** `backend/app/services/leave_request_service.py` (dòng 176-198)

**Mục đích:** Đảm bảo có session để lưu trữ state của conversation

**Code:**
```python
def _ensure_session(self, session_id: Optional[str]) -> str:
    """Đảm bảo session tồn tại, tạo mới nếu cần"""
    # Nếu session_id được cung cấp và đã tồn tại
    if session_id and session_id in self._sessions:
        return session_id  # Sử dụng session hiện có
    
    # Tạo session ID mới
    new_id = session_id or "sess-"
    counter = 1
    candidate = new_id
    while candidate in self._sessions:
        counter += 1
        candidate = f"{new_id}{counter}"
    
    # Khởi tạo LeaveRequest rỗng cho session mới
    self._sessions[candidate] = LeaveRequest(
        leave_days=[], reason=None
    )
    return candidate
```

**Kết quả:** 
- Nếu `session_id` có và tồn tại → trả về session đó
- Nếu không → tạo session mới với `LeaveRequest` rỗng
- Trả về `session_id` để sử dụng

**State sau bước này:**
```python
session_id = "sess-1"  # hoặc session_id được cung cấp
state = LeaveRequest(leave_days=[], reason=None)
```

---

### **BƯỚC 3: Xác Định Intent - Kiểm Tra Yêu Cầu Hủy**

**File:** `backend/app/services/leave_request_service.py` (dòng 308-342)

**Mục đích:** Phát hiện nếu user muốn hủy yêu cầu hiện tại

**Code:**
```python
# Danh sách từ khóa hủy
cancel_keywords = ["hủy", "huy", "cancel", "dừng", "dung", "thôi", "thoi", 
                  "làm lại", "lam lai", "reset", "xóa", "xoa", "delete", "clear"]
message_lower = message.lower().strip()

# Kiểm tra từng từ khóa
for keyword in cancel_keywords:
    if keyword in message_lower:
        # Nếu đã có dữ liệu trong session → yêu cầu xác nhận
        if sid in self._sessions and (self._sessions[sid].leave_days or self._sessions[sid].reason):
            return {
                "status": "pending_cancel",
                "message": "⚠️ Bạn có chắc chắn muốn hủy yêu cầu hiện tại không?",
                "session_id": sid,
                "current_state": asdict(self._sessions[sid]),
                "missing_fields": [],
                "confidence": 1.0
            }
        else:
            # Không có dữ liệu → hủy ngay
            if sid in self._sessions:
                del self._sessions[sid]
            
            import uuid
            new_session_id = str(uuid.uuid4())
            
            return {
                "status": "cancelled",
                "message": "Đã hủy yêu cầu hiện tại.",
                "session_id": new_session_id,
                "current_state": None,
                "missing_fields": ["leave_days"],
                "confidence": 1.0
            }
```

**Kết quả:**
- Nếu phát hiện từ khóa hủy:
  - **Có dữ liệu** → Trả về `pending_cancel` (dừng luồng, chờ xác nhận)
  - **Không có dữ liệu** → Trả về `cancelled` (dừng luồng)
- Nếu không phát hiện → Tiếp tục bước 4

---

### **BƯỚC 4: Lấy State Hiện Tại**

**File:** `backend/app/services/leave_request_service.py` (dòng 344)

**Mục đích:** Lấy state của session để cập nhật thông tin mới

**Code:**
```python
state = self._sessions[sid]
```

**Kết quả:** 
- `state` là object `LeaveRequest` chứa:
  - `leave_days`: Danh sách các ngày nghỉ đã thu thập
  - `reason`: Lý do nghỉ phép (nếu có)

---

### **BƯỚC 5: Trích Xuất Thông Tin bằng Gemini AI**

**File:** `backend/app/services/leave_request_service.py` (dòng 346-348)

**Mục đích:** Sử dụng AI để parse thông tin từ prompt tự nhiên

**Code gọi Gemini:**
```python
current_state_dict = asdict(state)  # Chuyển state thành dict
gemini_result = self.gemini_service.extract_leave_request_info(
    message, 
    current_state_dict
)
```

#### **5.1. Xây Dựng Prompt**

**File:** `backend/app/services/gemini_service.py` (dòng 60-115)

**Code:**
```python
def _build_extraction_prompt(self, message: str, current_state: Dict[str, Any]) -> str:
    from datetime import datetime, timedelta
    
    # Tính toán ngày hiện tại
    current_date = datetime.now()
    tomorrow = current_date + timedelta(days=1)
    today = current_date
    
    # Xây dựng prompt với context đầy đủ
    return f"""
Bạn là một AI assistant chuyên xử lý yêu cầu nghỉ phép bằng tiếng Việt. 
Hãy trích xuất thông tin từ tin nhắn của người dùng.

Tin nhắn hiện tại: "{message}"
Trạng thái hiện tại: {current_state}

THÔNG TIN NGÀY HIỆN TẠI:
- Hôm nay: {today.strftime('%Y-%m-%d')}
- Ngày mai: {tomorrow.strftime('%Y-%m-%d')}
- Năm hiện tại: {current_date.year}
- Tháng hiện tại: {current_date.month}

Hãy trích xuất các thông tin sau (nếu có):
1. leave_days: Danh sách các ngày nghỉ
   - Format: start_date (YYYY-MM-DD HH:MM), end_date (YYYY-MM-DD HH:MM)
   - leave_type: ANNUAL/SICK/UNPAID
2. reason: Lý do nghỉ phép

Trả về kết quả dưới dạng JSON:
{{
    "extracted_fields": {{
        "leave_days": [...],
        "reason": "..."
    }},
    "confidence": 0.0-1.0,
    "missing_fields": [...],
    "next_question": "..."
}}
"""
```

**Ví dụ prompt được tạo:**
```
Bạn là một AI assistant chuyên xử lý yêu cầu nghỉ phép bằng tiếng Việt.

Tin nhắn hiện tại: "Tôi muốn nghỉ phép năm ngày mai, lý do là nghỉ phép năm"
Trạng thái hiện tại: {'leave_days': [], 'reason': None}

THÔNG TIN NGÀY HIỆN TẠI:
- Hôm nay: 2024-07-15
- Ngày mai: 2024-07-16
- Năm hiện tại: 2024
- Tháng hiện tại: 7
...
```

#### **5.2. Gọi Gemini API**

**File:** `backend/app/services/gemini_service.py` (dòng 47-58)

**Code:**
```python
def extract_leave_request_info(self, message: str, current_state: Dict[str, Any]) -> Dict[str, Any]:
    prompt = self._build_extraction_prompt(message, current_state)
    
    try:
        # Gọi Gemini API
        response = self.model.generate_content(prompt)
        # Parse JSON từ response
        return self._parse_extraction_response(response.text)
    except Exception as e:
        print(f"Error calling Gemini API: {e}")
        # Fallback nếu Gemini lỗi
        return self._fallback_extraction(message, current_state)
```

#### **5.3. Parse Response từ Gemini**

**File:** `backend/app/services/gemini_service.py` (dòng 117-137)

**Code:**
```python
def _parse_extraction_response(self, response: str) -> Dict[str, Any]:
    try:
        import json
        # Loại bỏ markdown code block nếu có
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.endswith("```"):
            response = response[:-3]
        
        # Parse JSON
        parsed = json.loads(response.strip())
        return parsed
    except Exception as e:
        print(f"Error parsing Gemini response: {e}")
        return {
            "extracted_fields": {},
            "confidence": 0.0,
            "missing_fields": [],
            "next_question": "Không thể xử lý tin nhắn. Vui lòng thử lại."
        }
```

**Ví dụ response từ Gemini:**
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

**Kết quả bước 5:** 
- `gemini_result` chứa thông tin đã trích xuất
- Nếu Gemini lỗi → sử dụng `TimeParserService` làm fallback

---

### **BƯỚC 6: Cập Nhật State với Thông Tin Mới**

**File:** `backend/app/services/leave_request_service.py` (dòng 354-403)

**Mục đích:** Merge thông tin mới từ Gemini vào state hiện tại

#### **6.1. Lấy Extracted Fields**

```python
extracted_fields = gemini_result.get("extracted_fields", {})
```

#### **6.2. Cập Nhật Leave Days**

```python
if extracted_fields.get("leave_days"):
    for day_info in extracted_fields["leave_days"]:
        # Parse từ format "YYYY-MM-DD HH:MM"
        start_date_str = day_info["start_date"]  # "2024-07-16 09:00"
        end_date_str = day_info["end_date"]      # "2024-07-16 17:00"
        
        # Tách ngày và giờ
        date_part = start_date_str.split(" ")[0]    # "2024-07-16"
        start_time = start_date_str.split(" ")[1]   # "09:00"
        end_time = end_date_str.split(" ")[1]       # "17:00"
        
        # Kiểm tra ngày đã tồn tại chưa
        existing_day = None
        for day in state.leave_days:
            if day.date == date_part:
                existing_day = day
                break
        
        if existing_day:
            # Cập nhật ngày đã tồn tại
            existing_day.update_info(
                leave_type_code=day_info.get("leave_type"),
                start_time=start_time,
                end_time=end_time
            )
        else:
            # Thêm ngày mới
            state.add_leave_day(
                date=date_part,
                leave_type_code=day_info.get("leave_type"),
                start_time=start_time,
                end_time=end_time
            )
```

**Logic:**
- Parse `start_date` và `end_date` từ format "YYYY-MM-DD HH:MM"
- Tách thành `date`, `start_time`, `end_time`
- Kiểm tra nếu ngày đã tồn tại → cập nhật
- Nếu ngày mới → thêm vào danh sách

#### **6.3. Cập Nhật Reason**

```python
if extracted_fields.get("reason"):
    state.reason = extracted_fields["reason"]
```

**Kết quả bước 6:**
- `state.leave_days` được cập nhật/thêm mới
- `state.reason` được cập nhật (nếu có)

**Ví dụ state sau bước 6:**
```python
state = LeaveRequest(
    leave_days=[
        LeaveDay(
            date="2024-07-16",
            start_time="09:00",
            end_time="17:00",
            leave_type_code="ANNUAL"
        )
    ],
    reason="nghỉ phép năm"
)
```

---

### **BƯỚC 7: Validation - Kiểm Tra Thông Tin Còn Thiếu**

**File:** `backend/app/services/leave_request_service.py` (dòng 408-410)

**Mục đích:** Xác định các trường bắt buộc còn thiếu

#### **7.1. Gọi Validation Method**

```python
missing = state.required_missing()
```

#### **7.2. Logic Validation**

**File:** `backend/app/services/leave_request_service.py` (dòng 60-92)

```python
def required_missing(self) -> List[str]:
    """Kiểm tra các trường bắt buộc còn thiếu"""
    missing: List[str] = []
    
    # 1. Kiểm tra leave_days
    if not self.leave_days:
        missing.append("leave_days")
    else:
        # Kiểm tra từng ngày nghỉ
        for i, day in enumerate(self.leave_days):
            # Kiểm tra leave_type_code
            if not day.leave_type_code or not day.leave_type_code.strip():
                missing.append(f"leave_type_code_day_{i}")
            
            # Kiểm tra thời gian
            if not day.start_time or not day.end_time:
                missing.append(f"time_range_day_{i}")
    
    # 2. Kiểm tra reason
    if not self.reason or not self.reason.strip():
        missing.append("reason")
    
    return missing
```

**Các trường bắt buộc:**
1. `leave_days`: Phải có ít nhất 1 ngày nghỉ
2. Mỗi ngày nghỉ phải có:
   - `leave_type_code`: Loại phép (ANNUAL/SICK/UNPAID)
   - `start_time` và `end_time`: Thời gian nghỉ
3. `reason`: Lý do nghỉ phép

**Kết quả bước 7:**
- `missing`: Danh sách các trường còn thiếu
- Ví dụ: `["reason"]` hoặc `["leave_type_code_day_0"]` hoặc `[]` (nếu đủ)

---

### **BƯỚC 8: Quyết Định Response - Cần Thêm Thông Tin hay Đã Đủ**

**File:** `backend/app/services/leave_request_service.py` (dòng 412-459)

#### **8.1. Trường Hợp 1: Còn Thiếu Thông Tin (`need_more_info`)**

**File:** `backend/app/services/leave_request_service.py` (dòng 412-439)

**Code:**
```python
if missing:
    # Lấy câu hỏi từ Gemini hoặc generate tự động
    next_question = gemini_result.get("next_question") or self._generate_next_question(missing, state)
    
    # Lấy danh sách loại phép từ DB
    leave_types = self._get_leave_types_from_db()
    
    # Tính toán progress
    total_required = 2  # leave_days và reason
    completed = 0
    if state.leave_days and all(day.leave_type_code and day.start_time and day.end_time for day in state.leave_days):
        completed += 1
    if state.reason and state.reason.strip():
        completed += 1
    
    # Tạo response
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

**🔗 Link code:** 
- **Dòng 414**: Tạo câu hỏi tiếp theo - [```414:414:backend/app/services/leave_request_service.py```](backend/app/services/leave_request_service.py#L414)
- **Dòng 425-439**: Tạo response `need_more_info` - [```425:439:backend/app/services/leave_request_service.py```](backend/app/services/leave_request_service.py#L425-L439)

#### **8.1.1. Tạo Câu Hỏi Tiếp Theo**

**File:** `backend/app/services/leave_request_service.py` (dòng 265-302)

**Method:** `_generate_next_question()`

**Code:**
```python
def _generate_next_question(self, missing_fields: List[str], current_state: LeaveRequest) -> str:
    """Tạo câu hỏi tiếp theo thông minh dựa trên context"""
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
    
    if questions:
        return "\n".join(questions)
    
    return "Vui lòng cung cấp thêm thông tin về yêu cầu nghỉ phép của bạn."
```

**🔗 Link code:** [```265:302:backend/app/services/leave_request_service.py```](backend/app/services/leave_request_service.py#L265-L302)

**Logic tạo câu hỏi:**
1. **Nếu thiếu `leave_days`** → Hỏi về ngày nghỉ
2. **Nếu thiếu `leave_type_code_day_X`** → Hỏi về hình thức nghỉ cho ngày cụ thể
3. **Nếu thiếu `time_range_day_X`** → Hỏi về thời gian nghỉ cho ngày cụ thể
4. **Nếu thiếu `reason`** → Hỏi về lý do nghỉ phép

**Ưu tiên:** Sử dụng câu hỏi từ Gemini (nếu có) → Nếu không có thì tự generate

**Ví dụ response:**
```json
{
    "status": "need_more_info",
    "data": {
        "leave_days": [
            {
                "date": "2024-07-16",
                "start_time": "09:00",
                "end_time": "17:00",
                "leave_type_code": "ANNUAL"
            }
        ],
        "reason": null
    },
    "missing_fields": ["reason"],
    "session_id": "sess-1",
    "next_question": "Vui lòng cho biết lý do nghỉ phép",
    "available_leave_types": [
        {"code": "ANNUAL", "name": "Phép năm"},
        {"code": "SICK", "name": "Nghỉ ốm"}
    ],
    "progress": {
        "total_fields": 2,
        "completed_fields": 1,
        "completion_percentage": 50.0
    }
}
```

#### **8.2. Trường Hợp 2: Đã Đủ Thông Tin (`ready`)**

**Code:**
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
    return response
```

**Method `to_payload()`:**

**File:** `backend/app/services/leave_request_service.py` (dòng 46-58)

```python
def to_payload(self) -> dict:
    """Chuyển đổi thành payload cho API ngoài"""
    return {
        "leave_days": [
            {
                "start_date": day.get_start_date(),      # "2024-07-16 09:00"
                "end_date": day.get_end_date(),          # "2024-07-16 17:00"
                "leave_type_code": day.leave_type_code    # "ANNUAL"
            }
            for day in self.leave_days
        ],
        "reason": self.reason or ""
    }
```

**Ví dụ response:**
```json
{
    "status": "ready",
    "data": {
        "leave_days": [
            {
                "start_date": "2024-07-16 09:00",
                "end_date": "2024-07-16 17:00",
                "leave_type_code": "ANNUAL"
            }
        ],
        "reason": "nghỉ phép năm"
    },
    "missing_fields": [],
    "session_id": "sess-1",
    "confirm_message": "✅ Đã thu thập đủ thông tin!\n• Số ngày nghỉ: 1\n• Chi tiết: 2024-07-16 09:00 → 2024-07-16 17:00 (ANNUAL)\n• Lý do: nghỉ phép năm",
    "payload": {
        "leave_days": [
            {
                "start_date": "2024-07-16 09:00",
                "end_date": "2024-07-16 17:00",
                "leave_type_code": "ANNUAL"
            }
        ],
        "reason": "nghỉ phép năm"
    }
}
```

---

### **BƯỚC 9: Trả Về Response cho User**

**File:** `backend/services_api/main.py` (dòng 58-64)

**Code:**
```python
@app.post("/intake/leave", response_model=IntakeResponse)
def intake_leave(payload: IntakeMessage):
    try:
        result = leave_service.process_message(payload.message, payload.session_id)
        return result  # Trả về response từ bước 8
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex)) from ex
```

**Kết quả:** User nhận được JSON response với:
- `status`: Trạng thái hiện tại
- `data`: State hiện tại
- `session_id`: ID để tiếp tục conversation
- `next_question`: Câu hỏi tiếp theo (nếu cần)
- `payload`: Dữ liệu sẵn sàng gửi (nếu đủ)

---

## 📊 Sơ Đồ Luồng Tổng Quan

```
┌─────────────────────────────────────────────────────────────┐
│ BƯỚC 1: User gửi POST /intake/leave                         │
│ Input: { message, session_id }                              │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ BƯỚC 2: Quản lý Session                                    │
│ → Tạo mới hoặc lấy session hiện có                         │
│ → Khởi tạo LeaveRequest rỗng nếu mới                        │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ BƯỚC 3: Xác định Intent                                    │
│ → Kiểm tra từ khóa hủy                                      │
│ → Nếu có → Trả về pending_cancel/cancelled (DỪNG)          │
│ → Nếu không → Tiếp tục                                      │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ BƯỚC 4: Lấy State hiện tại                                 │
│ → state = self._sessions[sid]                               │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ BƯỚC 5: Trích xuất thông tin bằng Gemini                    │
│ 5.1. Xây dựng prompt với context                            │
│ 5.2. Gọi Gemini API                                          │
│ 5.3. Parse JSON response                                    │
│ → gemini_result = { extracted_fields, confidence, ... }     │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ BƯỚC 6: Cập nhật State                                      │
│ 6.1. Parse leave_days từ kết quả Gemini                     │
│ 6.2. Cập nhật/thêm ngày nghỉ                                │
│ 6.3. Cập nhật reason                                         │
│ → state được cập nhật với thông tin mới                     │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ BƯỚC 7: Validation                                          │
│ → missing = state.required_missing()                         │
│ → Kiểm tra: leave_days, leave_type_code, time_range, reason │
│ → missing = ["reason"] hoặc []                              │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ BƯỚC 8: Quyết định Response                                 │
│                                                              │
│ ┌────────────────────┐    ┌────────────────────┐          │
│ │ Nếu missing != []   │    │ Nếu missing == []  │          │
│ │                     │    │                    │          │
│ │ → need_more_info    │    │ → ready            │          │
│ │ → next_question     │    │ → payload          │          │
│ │ → progress          │    │ → confirm_message  │          │
│ └────────────────────┘    └────────────────────┘          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ BƯỚC 9: Trả về Response cho User                            │
│ → JSON response với status, data, session_id, ...          │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 Ví Dụ Luồng Hoàn Chỉnh

### **Scenario 1: User gửi đầy đủ thông tin ngay lần đầu**

**Request 1:**
```json
POST /intake/leave
{
  "message": "Tôi muốn nghỉ phép năm ngày mai, lý do là nghỉ phép năm",
  "session_id": null
}
```

**Luồng xử lý:**
1. ✅ Bước 1: Nhận request
2. ✅ Bước 2: Tạo session mới `sess-1`
3. ✅ Bước 3: Không phát hiện từ khóa hủy
4. ✅ Bước 4: Lấy state (rỗng)
5. ✅ Bước 5: Gemini extract → `leave_days=[{date: "2024-07-16", type: "ANNUAL"}], reason="nghỉ phép năm"`
6. ✅ Bước 6: Cập nhật state với thông tin mới
7. ✅ Bước 7: Validation → `missing = []` (đủ thông tin)
8. ✅ Bước 8: Trả về `status="ready"` với payload
9. ✅ Bước 9: User nhận response

**Response:**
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

### **Scenario 2: User gửi thông tin thiếu, cần hỏi thêm**

**Request 1:**
```json
POST /intake/leave
{
  "message": "Tôi muốn nghỉ phép ngày mai",
  "session_id": null
}
```

**Luồng xử lý:**
1. ✅ Bước 1-4: Tương tự scenario 1
2. ✅ Bước 5: Gemini extract → `leave_days=[{date: "2024-07-16"}], reason=null`
3. ✅ Bước 6: Cập nhật state (thiếu `leave_type_code` và `reason`)
4. ✅ Bước 7: Validation → `missing = ["leave_type_code_day_0", "reason"]`
5. ✅ Bước 8: Trả về `status="need_more_info"` với câu hỏi
6. ✅ Bước 9: User nhận response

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

**Request 2 (tiếp tục conversation):**
```json
POST /intake/leave
{
  "message": "Nghỉ phép năm, lý do là nghỉ phép năm",
  "session_id": "sess-1"
}
```

**Luồng xử lý:**
1. ✅ Bước 1: Nhận request với `session_id="sess-1"`
2. ✅ Bước 2: Lấy session hiện có (không tạo mới)
3. ✅ Bước 3: Không phát hiện từ khóa hủy
4. ✅ Bước 4: Lấy state hiện có (đã có ngày nghỉ)
5. ✅ Bước 5: Gemini extract → `leave_type="ANNUAL", reason="nghỉ phép năm"`
6. ✅ Bước 6: Cập nhật state (thêm `leave_type_code` và `reason`)
7. ✅ Bước 7: Validation → `missing = []` (đủ thông tin)
8. ✅ Bước 8: Trả về `status="ready"`
9. ✅ Bước 9: User nhận response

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

## 📝 Lưu Ý Quan Trọng

### 1. **Session Persistence**
- Session được lưu trong memory (`_sessions` dict)
- Mỗi request với cùng `session_id` sẽ tiếp tục conversation
- State được giữ nguyên giữa các request

### 2. **Incremental Data Collection**
- Thông tin được thu thập từng bước
- Mỗi request có thể bổ sung thêm thông tin
- State được merge, không ghi đè hoàn toàn

### 3. **Error Handling**
- Nếu Gemini API lỗi → Fallback về `TimeParserService`
- Nếu parse JSON lỗi → Trả về error message
- Validation đảm bảo chỉ trả về `ready` khi đủ thông tin

### 4. **State Management**
- `LeaveRequest` object chứa toàn bộ state
- `to_payload()` chuyển đổi sang format API
- State được cập nhật incrementally, không reset

---

## 🎯 Kết Luận

Luồng xử lý được thiết kế để:
1. **Thu thập thông tin từng bước** - Không yêu cầu user nhập tất cả cùng lúc
2. **Sử dụng AI thông minh** - Gemini parse ngôn ngữ tự nhiên
3. **Validation chặt chẽ** - Đảm bảo đủ thông tin trước khi ready
4. **Session-based** - Duy trì context qua nhiều request
5. **User-friendly** - Hỏi lại khi thiếu, xác nhận khi đủ

