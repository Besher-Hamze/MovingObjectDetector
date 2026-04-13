"""
analyzer.py
===========
Determines the dominant color and geometric shape of a detected object
from its cropped ROI (region of interest) and contour.
"""

import cv2
import numpy as np
from typing import Tuple, Optional
import config


# ── Color Analysis ────────────────────────────────────────────────────────────

def dominant_color(roi_bgr: np.ndarray, mask: Optional[np.ndarray] = None) -> str:
    """
    Returns the name of the dominant color in *roi_bgr*.
    Converts to HSV and tests against predefined ranges in config.COLOR_RANGES.
    The label with the highest matching pixel fraction wins.
    """
    if roi_bgr is None or roi_bgr.size == 0:
        return "unknown"

    roi_hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
    total   = roi_hsv.shape[0] * roi_hsv.shape[1]
    if total == 0:
        return "unknown"

    best_name  = "unknown"
    best_score = 0.0

    for color_name, ranges in config.COLOR_RANGES.items():
        combined = np.zeros(roi_hsv.shape[:2], dtype=np.uint8)
        for lo, hi in ranges:
            lo_arr = np.array(lo, dtype=np.uint8)
            hi_arr = np.array(hi, dtype=np.uint8)
            combined = cv2.bitwise_or(combined, cv2.inRange(roi_hsv, lo_arr, hi_arr))

        if mask is not None:
            combined = cv2.bitwise_and(combined, mask)

        score = float(np.count_nonzero(combined)) / total
        if score > best_score:
            best_score = score
            best_name  = color_name

    if best_score < config.MIN_COLOR_PIXEL_FRACTION:
        return "unknown"
    return best_name


def color_bgr(color_name: str) -> Tuple[int, int, int]:
    """Maps a color name to a BGR tuple for OpenCV drawing."""
    palette = {
        "red"    : (0,   0,   220),
        "orange" : (0,   140, 255),
        "yellow" : (0,   215, 255),
        "green"  : (0,   200,  60),
        "cyan"   : (220, 220,   0),
        "blue"   : (230,  80,   0),
        "violet" : (200,   0, 180),
        "white"  : (230, 230, 230),
        "black"  : ( 60,  60,  60),
        "gray"   : (140, 140, 140),
        "unknown": (255, 255, 255),
    }
    return palette.get(color_name, (255, 255, 255))


# ── Shape Analysis ────────────────────────────────────────────────────────────

def classify_shape(contour: np.ndarray) -> str:
    """
    Returns a human-readable shape name for *contour*.
    Uses polygon approximation + circularity + aspect ratio heuristics.
    """
    perimeter = cv2.arcLength(contour, True)
    if perimeter < 1:
        return "irregular"

    epsilon  = config.SHAPE_APPROX_EPSILON * perimeter
    approx   = cv2.approxPolyDP(contour, epsilon, True)
    vertices = len(approx)
    area     = cv2.contourArea(contour)

    # Circularity:  4π·A / P²   →  1.0 for a perfect circle
    circularity = (4 * np.pi * area) / (perimeter ** 2) if perimeter > 0 else 0

    if circularity >= config.CIRCLE_CIRCULARITY_MIN:
        return "circle"

    if vertices == 3:
        return "triangle"

    if vertices == 4:
        _, _, w, h = cv2.boundingRect(approx)
        ratio = abs(w - h) / max(w, h, 1)
        return "square" if ratio < config.SQUARE_ASPECT_RATIO_TOLERANCE else "rectangle"

    if vertices == 5:
        return "pentagon"
    if vertices == 6:
        return "hexagon"
    if vertices > 10:
        return "circle-like"

    return "irregular"


def hu_moments_signature(contour: np.ndarray) -> np.ndarray:
    """
    Returns a 7-element array of log-scaled Hu Moments.
    Useful for shape-similarity comparison between frames.
    """
    m  = cv2.moments(contour)
    hu = cv2.HuMoments(m).flatten()
    # Log-scale to bring all values to a comparable range
    with np.errstate(divide="ignore"):
        hu = -np.sign(hu) * np.log10(np.abs(hu) + 1e-10)
    return hu


def shape_similarity(hu1: np.ndarray, hu2: np.ndarray) -> float:
    """
    L2 distance between two Hu-moment vectors (lower = more similar).
    """
    return float(np.linalg.norm(hu1 - hu2))
