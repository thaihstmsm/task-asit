from __future__ import annotations

import os
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv


load_dotenv()

# Cấu hình database với thông tin mới
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    # Kết nối localhost với thông tin mới
    "postgresql+psycopg2://postgres:postgres@localhost:5433/task_assist",
)

# Fallback configuration nếu không có DATABASE_URL
if DATABASE_URL == "postgresql+psycopg2://postgres:postgres@localhost:5433/task_assist":
    # Sử dụng các biến môi trường riêng lẻ
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5433")
    DB_NAME = os.getenv("DB_NAME", "task_assist")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
    
    DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

print(f"Connecting to database: {DATABASE_URL.replace(DB_PASSWORD, '***') if 'DB_PASSWORD' in locals() else DATABASE_URL}")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


