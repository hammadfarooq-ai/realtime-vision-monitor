import asyncio
import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query
from sqlalchemy import func, desc

from app.config import get_settings
from app.database import get_db_context, init_db, SessionLocal
from app.models import Detection
from app.schemas import DetectionResponse, AnalyticsLatest, AnalyticsCount
from app.detection import capture_stream_with_retry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

stop_stream_event = threading.Event()
stream_thread = None


def _save_detections(camera_id: str, person_count: int, vehicle_count: int, person_conf: float, vehicle_conf: float):
    with get_db_context() as db:
        if person_count > 0:
            db.add(Detection(
                camera_id=camera_id,
                object_type="person",
                confidence=person_conf,
                count=person_count,
            ))
        if vehicle_count > 0:
            db.add(Detection(
                camera_id=camera_id,
                object_type="vehicle",
                confidence=vehicle_conf,
                count=vehicle_count,
            ))


def _run_stream():
    settings = get_settings()
    def on_frame(camera_id, person_count, vehicle_count, person_conf, vehicle_conf):
        _save_detections(camera_id, person_count, vehicle_count, person_conf or 0.0, vehicle_conf or 0.0)
    capture_stream_with_retry(
        settings.RTSP_URL,
        settings.CAMERA_ID,
        on_frame,
        stop_stream_event,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    global stream_thread
    settings = get_settings()
    stop_stream_event.clear()
    stream_thread = threading.Thread(target=_run_stream, daemon=True)
    stream_thread.start()
    logger.info("Stream capture started for %s", settings.CAMERA_ID)
    yield
    stop_stream_event.set()
    if stream_thread:
        stream_thread.join(timeout=10)
    logger.info("Stream capture stopped")


app = FastAPI(title="AI CCTV Analytics", lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/analytics/latest", response_model=AnalyticsLatest)
async def analytics_latest():
    def _get():
        with get_db_context() as db:
            latest_ts = db.query(func.max(Detection.timestamp)).filter(
                Detection.camera_id == get_settings().CAMERA_ID
            ).scalar()
            if latest_ts is None:
                return {
                    "camera_id": get_settings().CAMERA_ID,
                    "timestamp": None,
                    "persons": 0,
                    "vehicles": 0,
                    "details": [],
                }
            rows = db.query(Detection).filter(
                Detection.camera_id == get_settings().CAMERA_ID,
                Detection.timestamp == latest_ts,
            ).all()
            persons = sum(r.count for r in rows if r.object_type == "person")
            vehicles = sum(r.count for r in rows if r.object_type == "vehicle")
            details = [
                {"id": r.id, "camera_id": r.camera_id, "object_type": r.object_type, "confidence": r.confidence, "count": r.count, "timestamp": r.timestamp}
                for r in rows
            ]
            return {
                "camera_id": get_settings().CAMERA_ID,
                "timestamp": latest_ts,
                "persons": persons,
                "vehicles": vehicles,
                "details": details,
            }
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _get)


@app.get("/analytics/count", response_model=AnalyticsCount)
async def analytics_count(type: str = Query(..., description="object type: person or vehicle")):
    obj_type = type.lower()
    if obj_type not in ("person", "vehicle"):
        return {"object_type": type, "total_count": 0, "camera_id": None}

    def _get():
        with get_db_context() as db:
            r = db.query(func.sum(Detection.count)).filter(
                Detection.object_type == obj_type
            ).scalar()
            return {
                "object_type": obj_type,
                "total_count": int(r or 0),
                "camera_id": None,
            }
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _get)
