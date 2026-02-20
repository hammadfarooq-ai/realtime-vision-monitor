from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class Detection(Base):
    __tablename__ = "detections"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    camera_id = Column(String(100), index=True, nullable=False)
    object_type = Column(String(50), index=True, nullable=False)
    confidence = Column(Float, nullable=False)
    count = Column(Integer, default=1, nullable=False)
