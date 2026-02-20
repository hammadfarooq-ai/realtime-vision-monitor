import logging
import time
from collections import defaultdict

import cv2
from ultralytics import YOLO

from app.config import get_settings

logger = logging.getLogger(__name__)

# COCO class IDs: person=0, car=2, motorcycle=3, bus=5, truck=7
PERSON_CLASS_ID = 0
VEHICLE_CLASS_IDS = {2, 3, 5, 7}  # car, motorcycle, bus, truck


class StreamDetector:
    def __init__(self):
        self.settings = get_settings()
        self.model = YOLO(self.settings.YOLO_MODEL)
        self._frame_skip = self.settings.FRAME_SKIP
        self._conf = self.settings.YOLO_CONFIDENCE

    def run_inference(self, frame):
        results = self.model.predict(
            source=frame,
            conf=self._conf,
            verbose=False,
            device="cpu",
        )
        return results[0] if results else None

    def count_objects(self, result):
        person_count = 0
        vehicle_count = 0
        person_conf = 0.0
        vehicle_conf = 0.0
        if result is None or result.boxes is None:
            return person_count, vehicle_count, person_conf, vehicle_conf
        boxes = result.boxes
        for i in range(len(boxes)):
            cls_id = int(boxes.cls[i].item())
            conf = float(boxes.conf[i].item())
            if cls_id == PERSON_CLASS_ID:
                person_count += 1
                person_conf = max(person_conf, conf)
            elif cls_id in VEHICLE_CLASS_IDS:
                vehicle_count += 1
                vehicle_conf = max(vehicle_conf, conf)
        return person_count, vehicle_count, person_conf, vehicle_conf

    def process_frame(self, frame):
        result = self.run_inference(frame)
        return self.count_objects(result)


def capture_stream_with_retry(rtsp_url, camera_id, on_frame, stop_event):
    settings = get_settings()
    attempts = settings.RTSP_RETRY_ATTEMPTS
    delay = settings.RTSP_RETRY_DELAY
    frame_skip = settings.FRAME_SKIP
    detector = StreamDetector()

    while not stop_event.is_set():
        cap = None
        for attempt in range(1, attempts + 1):
            try:
                cap = cv2.VideoCapture(rtsp_url)
                if not cap.isOpened():
                    raise RuntimeError("Failed to open RTSP stream")
                logger.info("RTSP stream connected for camera %s", camera_id)
                break
            except Exception as e:
                logger.warning(
                    "RTSP connection attempt %s/%s failed: %s. Retrying in %ss.",
                    attempt, attempts, e, delay,
                )
                if attempt == attempts:
                    logger.error("Max RTSP retries reached. Exiting.")
                    return
                time.sleep(delay)

        frame_idx = 0
        try:
            while not stop_event.is_set() and cap and cap.isOpened():
                ret, frame = cap.read()
                if not ret or frame is None:
                    logger.warning("Failed to read frame, reconnecting.")
                    break
                frame_idx += 1
                if frame_idx % frame_skip != 0:
                    continue
                person_count, vehicle_count, person_conf, vehicle_conf = detector.process_frame(frame)
                on_frame(
                    camera_id=camera_id,
                    person_count=person_count,
                    vehicle_count=vehicle_count,
                    person_conf=person_conf,
                    vehicle_conf=vehicle_conf,
                )
        finally:
            if cap:
                cap.release()
        if not stop_event.is_set():
            time.sleep(delay)
