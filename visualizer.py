"""
visualizer.py
=============
All OpenCV drawing helpers: bounding boxes, labels, trails, HUD.
"""

import cv2
import numpy as np
from collections import deque
from typing import Dict

import config
from tracker import Track


# ── Per-track label colour cache ─────────────────────────────────────────────
_LABEL_BG_ALPHA = 0.55   # transparency for label pill background


def draw_tracks(
    frame:  np.ndarray,
    tracks: Dict[int, Track],
) -> np.ndarray:
    """
    Draws every active track onto *frame* (in-place) and returns it.
    Draws:
      • optional trail path / velocity arrow (see config.DRAW_TRAIL, DRAW_VELOCITY_ARROW)
      • bounding box (colour = dominant colour)
      • label pill
    """
    overlay = frame.copy()

    for tid, track in tracks.items():
        if track.disappeared > 0:
            continue   # only draw confirmed tracks

        bgr   = track.draw_color()
        trail = list(track.trail)

        # ── Trail (optional — jittery detections produce noisy scribbles) ──
        if config.DRAW_TRAIL:
            for i in range(1, len(trail)):
                alpha = i / len(trail)          # fade older points
                fade_bgr = tuple(int(c * alpha) for c in bgr)
                cv2.line(
                    frame, trail[i - 1], trail[i],
                    fade_bgr, config.TRAIL_THICKNESS, cv2.LINE_AA
                )

        # ── Bounding Box ───────────────────────────────────────────────────
        x, y, w, h = track.bbox
        cv2.rectangle(
            frame, (x, y), (x + w, y + h),
            bgr, config.BOX_THICKNESS, cv2.LINE_AA
        )

        # ── Velocity arrow (optional — same jitter issue as trail) ──────────
        if config.DRAW_VELOCITY_ARROW and len(trail) >= 3:
            p1 = trail[-3]
            p2 = trail[-1]
            vx, vy = p2[0] - p1[0], p2[1] - p1[1]
            tip = (p2[0] + vx * 3, p2[1] + vy * 3)
            cv2.arrowedLine(
                frame, p2, tip, bgr, 1, cv2.LINE_AA, tipLength=0.35
            )

        # ── Label pill ─────────────────────────────────────────────────────
        if getattr(track, "label", None):
            label = f"#{tid} {track.label}"
        else:
            label = f"#{tid} {track.color} {track.shape}"
        (tw, th), baseline = cv2.getTextSize(
            label, config.FONT, config.FONT_SCALE, config.FONT_THICKNESS
        )
        pad = 4
        lx  = x
        ly  = max(y - th - pad * 2 - baseline, 0)

        # Semi-transparent pill background
        sub = overlay[ly: ly + th + pad * 2 + baseline,
                      lx: lx + tw + pad * 2]
        if sub.size:
            bg = np.full_like(sub, bgr)
            cv2.addWeighted(bg, _LABEL_BG_ALPHA, sub, 1 - _LABEL_BG_ALPHA, 0, sub)
            overlay[ly: ly + th + pad * 2 + baseline,
                    lx: lx + tw + pad * 2] = sub

        cv2.putText(
            frame, label,
            (lx + pad, ly + th + pad),
            config.FONT, config.FONT_SCALE,
            (255, 255, 255), config.FONT_THICKNESS, cv2.LINE_AA
        )

    return frame


def draw_hud(
    frame:       np.ndarray,
    fps:         float,
    num_tracks:  int,
    frame_count: int,
) -> np.ndarray:
    """
    Draws a top-left HUD with FPS, active tracks, frame counter.
    """
    lines = [
        f"FPS:    {fps:5.1f}",
        f"Tracks: {num_tracks}",
        f"Frame:  {frame_count}",
    ]
    y0, dy = 24, 20
    bg_h   = y0 + dy * len(lines) + 4
    bg_w   = 160
    sub    = frame[:bg_h, :bg_w]
    dark   = np.zeros_like(sub)
    cv2.addWeighted(dark, 0.45, sub, 0.55, 0, sub)
    frame[:bg_h, :bg_w] = sub

    for i, line in enumerate(lines):
        cv2.putText(
            frame, line,
            (8, y0 + i * dy),
            config.FONT, config.FONT_SCALE,
            (200, 255, 200), config.FONT_THICKNESS, cv2.LINE_AA
        )
    return frame


def draw_detections_debug(
    frame: np.ndarray,
    detections: list,
) -> np.ndarray:
    """Draws raw detections (before tracking) in yellow — debug helper."""
    for d in detections:
        x, y, w, h = d["bbox"]
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 255), 1)
        cv2.drawContours(frame, [d["contour"]], -1, (0, 200, 0), 1)
    return frame
