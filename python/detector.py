"""Détection des objets avec YOLOv8."""

from collections.abc import Iterable
from dataclasses import dataclass

from ultralytics import YOLO

from config import Target


@dataclass(frozen=True)
class Detection:
    target: Target
    confidence: float
    box: tuple[int, int, int, int]  # x1, y1, x2, y2 en pixels


class Detector:
    def __init__(self, model: str, confidence: float, targets: Iterable[Target]):
        self._model = YOLO(model)
        self._confidence = confidence
        ids = {name: class_id for class_id, name in self._model.names.items()}
        missing = [t.yolo_class for t in targets if t.yolo_class not in ids]
        if missing:
            raise ValueError(f"Classes absentes du modèle : {', '.join(missing)}")
        self._targets = {ids[t.yolo_class]: t for t in targets}

    def detect(self, frame) -> list[Detection]:
        # classes= : YOLO ignore directement les classes inutiles
        result = self._model(frame, conf=self._confidence,
                             classes=list(self._targets), verbose=False)[0]
        return [
            Detection(
                self._targets[int(box.cls[0])],
                float(box.conf[0]),
                tuple(int(value) for value in box.xyxy[0]),
            )
            for box in result.boxes
        ]
