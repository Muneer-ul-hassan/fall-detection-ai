from __future__ import annotations
from dataclasses import dataclass

@dataclass
class Detection:
    confidence: float
    box_xyxy: tuple[float, float, float, float]
    keypoints: list

class PoseDetector:
    """YOLO pose wrapper. Ultralytics imported lazily so logic/tests run
    without the ML stack installed."""
    def __init__(self, model_path="yolov8n-pose.pt", confidence=0.35):
        self.model_path, self.confidence = model_path, confidence
        self._model = None
    def _load(self):
        if self._model is None:
            from ultralytics import YOLO
            self._model = YOLO(self.model_path)
        return self._model
    def detect(self, frame) -> Detection | None:
        result = self._load()(frame, verbose=False, conf=self.confidence)[0]
        best = None
        if result.boxes is not None and len(result.boxes):
            for box, kpts in zip(result.boxes, result.keypoints):
                if int(box.cls[0]) != 0:  # person only
                    continue
                conf = float(box.conf[0])
                if best is None or conf > best.confidence:
                    best = Detection(conf, tuple(box.xyxy[0].tolist()), kpts.xy[0].tolist())
        return best
