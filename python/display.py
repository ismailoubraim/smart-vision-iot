"""Dessin des boîtes, des FPS et des états sur l'image."""

import time
from collections.abc import Iterable, Mapping

import cv2

from config import TARGETS
from detector import Detection

FONT = cv2.FONT_HERSHEY_SIMPLEX
WHITE = (255, 255, 255)


class FpsCounter:
    """FPS lissés, pour un affichage lisible."""

    def __init__(self):
        self.value = 0.0
        self._last = time.perf_counter()

    def tick(self) -> float:
        now = time.perf_counter()
        current = 1 / max(now - self._last, 1e-6)
        self._last = now
        self.value = current if self.value == 0 else 0.9 * self.value + 0.1 * current
        return self.value


def _text(frame, text: str, position: tuple[int, int], color) -> None:
    # Contour noir : même texte décalé d'un pixel. Un trait plus épais
    # élargirait les lettres avec OpenCV 5.
    x, y = position
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        cv2.putText(frame, text, (x + dx, y + dy), FONT, 0.6, (0, 0, 0), 1,
                    cv2.LINE_AA)
    cv2.putText(frame, text, position, FONT, 0.6, color, 1, cv2.LINE_AA)


def draw(frame, detections: Iterable[Detection],
         confirmed: Mapping[str, bool | None], fps: float) -> None:
    for detection in detections:
        x1, y1, x2, y2 = detection.box
        target = detection.target
        cv2.rectangle(frame, (x1, y1), (x2, y2), target.color, 2)
        _text(frame, f"{target.label} {detection.confidence:.2f}",
              (x1, max(y1 - 8, 16)), WHITE)

    _text(frame, f"FPS : {fps:.1f}", (12, 26), WHITE)
    for row, target in enumerate(TARGETS):
        state = {True: "ON", False: "OFF", None: "?"}[confirmed[target.key]]
        y = 54 + row * 26
        cv2.circle(frame, (20, y - 6), 7, target.color,
                   cv2.FILLED if state == "ON" else 2)
        _text(frame, f"{target.label} : {state}", (36, y), WHITE)
