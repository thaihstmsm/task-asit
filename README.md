# Task Assistant LangGraph (Skeleton)

Monorepo gồm `backend/` (FastAPI, Clean Architecture, Event-Driven-ready) và `frontend/` (React + Vite).

## Yêu cầu
- Python 3.11+
- Node 18+
- PostgreSQL 14+ (hoặc Docker)

## Backend
1) Tạo venv và cài đặt:
```
cd backend
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```
2) DB: có thể dùng Docker:
```
docker compose -f deployment/docker-compose.yml up -d
```
3) Chạy API:
```
uvicorn services_api.main:app --reload --host 0.0.0.0 --port 8000
```
4) Kiểm tra:
- GET `http://localhost:8000/health`
- GET `http://localhost:8000/reference/leave-types`
- POST `http://localhost:8000/intake/leave` body: `{ "message": "Tôi muốn nghỉ phép...", "session_id": null }`

API khởi tạo bảng và seed dữ liệu tham chiếu (leave types, vehicles) khi startup.

## Frontend
1) Cài đặt:
```
cd frontend
npm i
```
2) Dev:
```
npm run dev
```
Ứng dụng gọi API ở `VITE_API_BASE` (mặc định `http://localhost:8000`).

## Ghi chú thiết kế
- Clean Architecture: `domain/`, `app/`, `infrastructure/`, `services_api/`, `adapters/`.
- Event-Driven: thư mục `infrastructure/message_broker/` để tích hợp Kafka/RabbitMQ sau.
- Orchestrator thu thập thông tin yêu cầu nghỉ phép theo hướng Agentic/LangGraph (hiện bản rule-based stub), trả về JSON trạng thái `need_more_info` hoặc `ready`.

