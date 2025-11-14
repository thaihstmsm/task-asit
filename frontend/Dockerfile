# Stage 1: Build stage
FROM node:18-alpine AS builder

# Thiết lập thư mục làm việc
WORKDIR /app

# Copy package files
COPY package*.json ./

# Cài đặt dependencies
RUN npm ci

# Copy source code
COPY . .

# Build ứng dụng
RUN npm run build

# Stage 2: Production stage
FROM nginx:alpine

# Copy build output từ builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx configuration (tùy chọn)
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port 80
EXPOSE 80

# Chạy nginx
CMD ["nginx", "-g", "daemon off;"]

