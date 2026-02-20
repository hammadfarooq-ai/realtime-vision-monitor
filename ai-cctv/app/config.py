import os
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database: sqlite for local dev (no Docker), or postgresql+psycopg for production/Docker
    DATABASE_URL: str = "sqlite:///./cctv_analytics.db"
    
    # RTSP
    RTSP_URL: str = "rtsp://username:password@hostname:554/channel1"
    CAMERA_ID: str = "camera_1"
    FRAME_SKIP: int = 3  # Process every Nth frame for CPU optimization
    
    # YOLO
    YOLO_MODEL: str = "yolov8n.pt"  # Nano model for CPU
    YOLO_CONFIDENCE: float = 0.5
    
    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # RTSP Retry
    RTSP_RETRY_ATTEMPTS: int = 5
    RTSP_RETRY_DELAY: int = 5
    
    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
