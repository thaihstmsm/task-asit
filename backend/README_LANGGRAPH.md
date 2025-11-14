# LangGraph + Gemini Integration Guide

## Tổng quan

Dự án đã được tích hợp thành công LangGraph và Google Gemini để xử lý yêu cầu nghỉ phép thông qua ngôn ngữ tự nhiên một cách thông minh.

## Kiến trúc hệ thống

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   FastAPI       │    │   LangGraph      │    │   Google        │
│   Endpoints     │───▶│   Workflow       │───▶│   Gemini AI     │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Service       │    │   State          │    │   Natural       │
│   Factory       │    │   Management     │    │   Language      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## Các thành phần chính

### 1. GeminiService
- Xử lý tương tác với Google Gemini API
- Trích xuất thông tin từ ngôn ngữ tự nhiên
- Tạo câu trả lời thông minh

### 2. LangGraphService
- Quản lý workflow xử lý yêu cầu
- Điều phối các bước xử lý
- Quản lý trạng thái hội thoại

### 3. LeaveRequestOrchestrator
- Service chính xử lý yêu cầu nghỉ phép
- Tích hợp LangGraph và Gemini
- Quản lý phiên làm việc

### 4. ServiceFactory
- Quản lý dependencies
- Khởi tạo services
- Singleton pattern cho services

## Workflow LangGraph

```
extract_info → validate_info → [ask_clarification | confirm_request]
     │              │                    │              │
     │              │                    │              │
     ▼              ▼                    ▼              ▼
  Gemini AI    Kiểm tra thông tin   Hỏi thêm      Xác nhận
  trích xuất   còn thiếu            thông tin     yêu cầu
```

## Cài đặt và cấu hình

### 1. Cài đặt dependencies
```bash
pip install -r requirements.txt
```

### 2. Cấu hình môi trường
Tạo file `.env` từ `env.example`:
```bash
cp env.example .env
```

Cập nhật các biến môi trường:
```env
GOOGLE_API_KEY=your_google_api_key_here
GEMINI_MODEL=gemini-1.5-flash
GEMINI_TEMPERATURE=0.1

# Database Configuration
DATABASE_URL=postgresql://msm_digio:Thu234567@localhost:5432/msm_digio
DB_HOST=localhost
DB_PORT=5432
DB_NAME=msm_digio
DB_USER=msm_digio
DB_PASSWORD=Thu234567
```

### 3. Lấy Google API Key
1. Truy cập [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Tạo API key mới
3. Copy vào file `.env`

### 4. Cấu hình Database

#### Option 1: Sử dụng PostgreSQL local
1. Cài đặt PostgreSQL trên máy local
2. Tạo database và user:
```sql
CREATE DATABASE msm_digio;
CREATE USER msm_digio WITH PASSWORD 'Thu234567';
GRANT ALL PRIVILEGES ON DATABASE msm_digio TO msm_digio;
```

#### Option 2: Sử dụng Docker
```bash
cd deployment
docker-compose up -d
```

#### Option 3: Kết nối database có sẵn
Cập nhật thông tin kết nối trong file `.env` theo database của bạn.

### 5. Khởi tạo Database
```bash
python init_database.py
```

## Sử dụng API

### 1. Xử lý yêu cầu nghỉ phép qua chat
```bash
POST /confirm/leave/chat
{
    "message": "Tôi muốn nghỉ phép năm từ ngày 20/8/2025 đến 25/8/2025",
    "session_id": "user123"
}
```

### 2. Lấy thông tin phiên làm việc
```bash
GET /confirm/leave/session/{session_id}
```

### 3. Xóa phiên làm việc
```bash
DELETE /confirm/leave/session/{session_id}
```

### 4. Liệt kê tất cả phiên
```bash
GET /confirm/leave/sessions
```

## Testing

### 1. Test kết nối database
```bash
python test_database_connection.py
```

### 2. Test LangGraph integration
```bash
python test_langgraph_integration.py
```

### 3. Test toàn bộ hệ thống
```bash
python services_api/main.py
```

## Ví dụ sử dụng

### Ví dụ 1: Yêu cầu đơn giản
```
User: "Tôi muốn nghỉ phép năm từ 20/8 đến 25/8"
AI: "Tôi cần thêm thông tin về mã nhân viên của bạn"
User: "Mã nhân viên của tôi là NV001"
AI: "Tất cả thông tin đã đầy đủ. Vui lòng xác nhận yêu cầu nghỉ phép."
```

### Ví dụ 2: Yêu cầu phức tạp
```
User: "Tôi bị ốm, muốn nghỉ từ hôm nay đến hết tuần"
AI: "Tôi hiểu bạn muốn nghỉ ốm. Hãy cho tôi biết mã nhân viên và lý do cụ thể."
```

## Mở rộng hệ thống

### 1. Thêm loại yêu cầu mới
1. Tạo model mới trong `domain/models/`
2. Tạo service mới kế thừa từ base service
3. Thêm workflow mới trong LangGraph
4. Cập nhật API endpoints

### 2. Tích hợp database
1. Thay thế in-memory storage bằng Redis/PostgreSQL
2. Cập nhật session management
3. Thêm persistence layer

### 3. Thêm validation rules
1. Tạo validation schemas
2. Cập nhật workflow nodes
3. Thêm business logic

## Troubleshooting

### 1. Lỗi Database Connection
- Kiểm tra PostgreSQL có đang chạy không
- Kiểm tra thông tin kết nối trong `.env`
- Kiểm tra quyền truy cập của user
- Chạy `python test_database_connection.py` để debug

### 2. Lỗi Gemini API
- Kiểm tra API key
- Kiểm tra quota và rate limits
- Kiểm tra model availability

### 3. Lỗi LangGraph
- Kiểm tra dependencies
- Kiểm tra state management
- Kiểm tra workflow configuration

### 4. Lỗi Service
- Kiểm tra service initialization
- Kiểm tra environment variables
- Kiểm tra import paths

## Performance và Monitoring

### 1. Metrics cần theo dõi
- Response time của Gemini API
- Success rate của workflow
- Session count và memory usage
- Error rates
- Database connection pool status

### 2. Optimization
- Caching responses
- Batch processing
- Async operations
- Connection pooling
- Database query optimization

## Security Considerations

### 1. API Key Management
- Không commit API keys vào code
- Sử dụng environment variables
- Rotate keys regularly

### 2. Database Security
- Sử dụng strong passwords
- Giới hạn quyền truy cập database
- Sử dụng SSL connections nếu cần
- Regular security updates

### 3. Input Validation
- Sanitize user inputs
- Rate limiting
- Input size limits

### 4. Session Security
- Session timeout
- Secure session IDs
- Access control

## Tài liệu tham khảo

- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [Google Gemini API](https://ai.google.dev/docs)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
