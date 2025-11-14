# Sử dụng Python 3.11 slim image
FROM python:3.11-slim

# Thiết lập thư mục làm việc
WORKDIR /app

# Cài đặt các dependencies hệ thống cần thiết
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy file requirements và cài đặt dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ code backend
COPY . .

# Tạo biến môi trường
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Expose port cho API
EXPOSE 8000

# Chạy ứng dụng
CMD ["uvicorn", "services_api.main:app", "--host", "0.0.0.0", "--port", "8000"]

