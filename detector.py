

import cv2
import numpy as np
from typing import List, Dict, Any
import config


class MotionDetector:
    """
    Wraps an OpenCV BackgroundSubtractorMOG2 and exposes a
    simple `detect(frame)` method.
    """

    def __init__(self) -> None:
        self._bgsub = cv2.createBackgroundSubtractorMOG2(
            history        = config.BG_HISTORY,
            varThreshold   = config.BG_VAR_THRESHOLD,
            detectShadows  = config.BG_DETECT_SHADOWS,
        )
        # Morphological kernels
        self._kernel_close = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, config.MORPH_KERNEL_SIZE
        )
        self._kernel_open  = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, (3, 3)
        )
        # Store previous fg-mask for frame-differencing fallback
        self._prev_gray: np.ndarray | None = None

    # ── Public API ─────────────────────────────────────────────────────────

    def detect(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Runs the full detection pipeline on one BGR *frame*.
        Returns a list of detection dicts (may be empty).
        """
        fg_mask = self._build_foreground_mask(frame)
        return self._extract_detections(fg_mask)

    def get_fg_mask(self, frame: np.ndarray) -> np.ndarray:
        """Returns the cleaned foreground mask (for debug display)."""
        return self._build_foreground_mask(frame)

    # ── Internal helpers ───────────────────────────────────────────────────

    def _build_foreground_mask(self, frame: np.ndarray) -> np.ndarray:
        # 1. MOG2
        fg = self._bgsub.apply(frame)

        # 2. Remove shadow pixels (value 127 in MOG2 output)
        _, fg = cv2.threshold(fg, 200, 255, cv2.THRESH_BINARY)

        # 3. Frame-differencing blend (helps with fast-moving objects)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)
        if self._prev_gray is not None:
            diff = cv2.absdiff(self._prev_gray, gray)
            _, diff_thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
            fg = cv2.bitwise_or(fg, diff_thresh)
        self._prev_gray = gray.copy()

        # 4. Morphology: open (remove noise) then close (fill holes)
        fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN,  self._kernel_open,  iterations=1)
        fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, self._kernel_close, iterations=2)
        fg = cv2.dilate(fg, self._kernel_close, iterations=1)

        return fg

    def _extract_detections(
        self, fg_mask: np.ndarray
    ) -> List[Dict[str, Any]]:
        contours, _ = cv2.findContours(
            fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        detections: List[Dict[str, Any]] = []
        h_full, w_full = fg_mask.shape

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if not (config.MIN_CONTOUR_AREA <= area <= config.MAX_CONTOUR_AREA):
                continue

            x, y, w, h = cv2.boundingRect(cnt)

            # Build a small binary mask for this contour (inside the bbox)
            local_mask = np.zeros((h, w), dtype=np.uint8)
            shifted    = cnt - np.array([x, y])
            cv2.drawContours(local_mask, [shifted], -1, 255, -1)

            cx = x + w // 2
            cy = y + h // 2

            detections.append({
                "bbox"    : (x, y, w, h),
                "centroid": (cx, cy),
                "contour" : cnt,
                "area"    : area,
                "mask"    : local_mask,
            })

        return detections
