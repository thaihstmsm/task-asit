# Hướng dẫn sử dụng Docker

## Cấu trúc Docker

Dự án này bao gồm các Docker container sau:
- **db**: PostgreSQL 16 database
- **redis**: Redis cache cho session storage
- **backend**: FastAPI application (Python)
- **frontend**: React + Vite application (Nginx)

## Yêu cầu

- Docker >= 20.10
- Docker Compose >= 2.0

## Cài đặt và chạy

### 1. Thiết lập biến môi trường

Tạo file `.env` trong thư mục `backend/deployment/`:

```bash
cd backend/deployment
cp .env.example .env
```

Chỉnh sửa file `.env` và thêm Google API Key của bạn:
```
GOOGLE_API_KEY=your_actual_google_api_key
```

### 2. Khởi động tất cả services

Từ thư mục `backend/deployment/`:

```bash
docker-compose up -d
```

Hoặc để xem logs:

```bash
docker-compose up
```

### 3. Truy cập ứng dụng

- **Frontend**: http://localhost
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **PostgreSQL**: localhost:5433
- **Redis**: localhost:6379

### 4. Kiểm tra trạng thái services

```bash
docker-compose ps
```

### 5. Xem logs

```bash
# Xem tất cả logs
docker-compose logs -f

# Xem logs của một service cụ thể
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f db
```

## Các lệnh hữu ích

### Dừng tất cả services

```bash
docker-compose down
```

### Dừng và xóa volumes (dữ liệu database)

```bash
docker-compose down -v
```

### Rebuild containers

```bash
docker-compose up -d --build
```

### Rebuild một service cụ thể

```bash
docker-compose up -d --build backend
```

### Chạy lệnh trong container

```bash
# Vào backend container
docker-compose exec backend bash

# Vào database
docker-compose exec db psql -U postgres -d task_assist
```

### Xem resource usage

```bash
docker-compose stats
```

## Development Mode

Để chạy ở development mode với hot-reload:

### Backend only

```bash
docker-compose up db redis -d
cd ../
pip install -r requirements.txt
uvicorn services_api.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend only

```bash
cd ../../frontend
npm install
npm run dev
```

## Production Deployment

Để deploy lên production, bạn có thể:

1. Sử dụng Docker Compose với production config
2. Deploy lên Kubernetes
3. Sử dụng các platform như AWS ECS, Google Cloud Run, DigitalOcean App Platform

### Build production images

```bash
# Build backend
cd backend
docker build -t task-assistant-backend:latest .

# Build frontend
cd ../frontend
docker build -t task-assistant-frontend:latest .
```

## Troubleshooting

### Database connection failed

```bash
# Kiểm tra database đã ready chưa
docker-compose exec db pg_isready -U postgres -d task_assist

# Restart database
docker-compose restart db
```

### Backend không start được

```bash
# Xem logs
docker-compose logs backend

# Kiểm tra biến môi trường
docker-compose exec backend env | grep DATABASE_URL
```

### Port conflicts

Nếu port 80, 8000, 5433, hoặc 6379 đã được sử dụng, chỉnh sửa `docker-compose.yml`:

```yaml
services:
  backend:
    ports:
      - "8001:8000"  # Thay 8000 thành port khác
```

## Bảo mật

**Quan trọng**: Không commit file `.env` vào Git. File này chứa thông tin nhạy cảm như API keys và passwords.

Đảm bảo:
- Thay đổi passwords mặc định trong production
- Sử dụng secrets management tools (Docker Secrets, Kubernetes Secrets, AWS Secrets Manager, etc.)
- Giới hạn CORS trong production
- Sử dụng HTTPS cho production

