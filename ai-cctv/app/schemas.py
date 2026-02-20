from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class DetectionBase(BaseModel):
    camera_id: str
    object_type: str
    confidence: float
    count: int = 1


class DetectionCreate(DetectionBase):
    pass


class DetectionResponse(DetectionBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True


class AnalyticsLatest(BaseModel):
    camera_id: str
    timestamp: Optional[datetime] = None
    persons: int
    vehicles: int
    details: list[DetectionResponse]


class AnalyticsCount(BaseModel):
    object_type: str
    total_count: int
    camera_id: Optional[str] = None
