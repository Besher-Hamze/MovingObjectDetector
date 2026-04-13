"""
yolo_detector.py
================
Runs a public YOLO model (Ultralytics YOLOv8). Optionally restricts to a subset
of class names via config.YOLO_ALLOWED_CLASSES; if None, all model classes are used.

Detections match the dict shape expected by tracker.py (bbox, centroid, contour, mask).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Union

import cv2
import numpy as np

import config

# Lazy singleton — model loads once
_model = None
_allowed_indices: Optional[np.ndarray] = None


def _get_model():
    global _model, _allowed_indices
    if _model is None:
        from ultralytics import YOLO

        _model = YOLO(config.YOLO_MODEL)
        allowed_cfg: Union[None, Tuple[str, ...], Sequence[str]] = (
            config.YOLO_ALLOWED_CLASSES
        )
        if allowed_cfg is None:
            _allowed_indices = None
        else:
            allowed: Set[str] = set(allowed_cfg)
            idx = [
                i
                for i, name in _model.names.items()
                if name in allowed
            ]
            if not idx:
                raise RuntimeError(
                    "YOLO_ALLOWED_CLASSES produced no class indices — check names vs model."
                )
            _allowed_indices = np.array(idx, dtype=np.int32)
    return _model, _allowed_indices


def _rect_contour(x: int, y: int, w: int, h: int) -> np.ndarray:
    """Closed rectangle contour for OpenCV (same format as findContours)."""
    return np.array(
        [[[x, y]], [[x + w, y]], [[x + w, y + h]], [[x, y + h]]],
        dtype=np.int32,
    )


class YOLODetector:
    """
    Frame-level detector using YOLO; class list is optional (see config).
    """

    def __init__(self) -> None:
        _get_model()

    def detect(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        model, class_idx = _get_model()
        pred_kw: Dict[str, Any] = {
            "verbose": False,
            "conf": config.YOLO_CONF,
            "iou": config.YOLO_IOU,
            "imgsz": config.YOLO_IMG_SIZE,
        }
        if class_idx is not None:
            pred_kw["classes"] = class_idx.tolist()
        results = model.predict(frame, **pred_kw)
        out: List[Dict[str, Any]] = []
        if not results:
            return out
        r = results[0]
        if r.boxes is None or len(r.boxes) == 0:
            return out

        xyxy = r.boxes.xyxy.cpu().numpy()
        cls = r.boxes.cls.cpu().numpy().astype(int)

        h_img, w_img = frame.shape[:2]

        for i in range(len(xyxy)):
            x1, y1, x2, y2 = xyxy[i]
            x1, y1 = max(0, int(x1)), max(0, int(y1))
            x2, y2 = min(w_img, int(x2)), min(h_img, int(y2))
            w, h = x2 - x1, y2 - y1
            if w < 2 or h < 2:
                continue

            cid = cls[i]
            name = model.names[int(cid)]
            area = float(w * h)
            cx = x1 + w // 2
            cy = y1 + h // 2
            cnt = _rect_contour(x1, y1, w, h)
            local_mask = np.full((h, w), 255, dtype=np.uint8)

            out.append(
                {
                    "bbox": (x1, y1, w, h),
                    "centroid": (cx, cy),
                    "contour": cnt,
                    "area": area,
                    "mask": local_mask,
                    "label": name,
                }
            )

        return out

    def get_fg_mask(self, frame: np.ndarray) -> np.ndarray:
        """Not used for YOLO path; returns zeros for API compatibility."""
        return np.zeros(frame.shape[:2], dtype=np.uint8)
