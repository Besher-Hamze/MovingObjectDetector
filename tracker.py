"""
tracker.py
==========
Multi-object tracker using:
  • Kalman Filter  — predict / correct centroid position
  • Hungarian algorithm (scipy)  — optimal detection-to-track assignment
  • Cosine + distance combined cost  — robust across occlusions

Each active track stores:
    id         : unique integer
    kalman     : cv2.KalmanFilter instance
    centroid   : last confirmed (x, y)
    color      : dominant color label
    shape      : shape label
    trail      : deque of past centroids
    disappeared: consecutive frames without a match
    bbox       : (x, y, w, h) of last matched detection
    hu         : Hu-moment signature (for shape similarity)
"""

import cv2
import numpy as np
from collections import deque
from typing import Dict, List, Tuple, Any, Optional
from scipy.optimize import linear_sum_assignment

import config
from analyzer import dominant_color, classify_shape, hu_moments_signature, color_bgr


# ── Kalman helper ─────────────────────────────────────────────────────────────

def _make_kalman() -> cv2.KalmanFilter:
    """
    4-state  (x, y, vx, vy)
    2-measurement (x, y)
    """
    kf = cv2.KalmanFilter(4, 2)
    kf.measurementMatrix = np.array(
        [[1, 0, 0, 0],
         [0, 1, 0, 0]], dtype=np.float32
    )
    kf.transitionMatrix = np.array(
        [[1, 0, 1, 0],
         [0, 1, 0, 1],
         [0, 0, 1, 0],
         [0, 0, 0, 1]], dtype=np.float32
    )
    kf.processNoiseCov  = np.eye(4, dtype=np.float32) * 0.03
    kf.measurementNoiseCov = np.eye(2, dtype=np.float32) * 1.0
    kf.errorCovPost     = np.eye(4, dtype=np.float32) * 1.0
    return kf


# ── Track class ───────────────────────────────────────────────────────────────

class Track:
    _id_counter = 0

    def __init__(
        self,
        centroid: Tuple[int, int],
        color:    str,
        shape:    str,
        bbox:     Tuple[int, int, int, int],
        hu:       np.ndarray,
        label:    Optional[str] = None,
    ) -> None:
        Track._id_counter += 1
        self.id          = Track._id_counter
        self.color       = color
        self.shape       = shape
        self.label       = label   # YOLO class name when using YOLODetector
        self.bbox        = bbox
        self.hu          = hu
        self.disappeared = 0
        self.trail: deque = deque(maxlen=config.TRAIL_MAX_LENGTH)
        self.trail.append(centroid)

        # Kalman init
        self.kalman = _make_kalman()
        self.kalman.statePre = np.array(
            [[centroid[0]], [centroid[1]], [0.], [0.]], dtype=np.float32
        )
        self.kalman.statePost = self.kalman.statePre.copy()

    @property
    def centroid(self) -> Tuple[int, int]:
        return self.trail[-1]

    def predict(self) -> Tuple[int, int]:
        pred = self.kalman.predict()
        return (int(pred[0][0]), int(pred[1][0]))

    def update(
        self,
        centroid: Tuple[int, int],
        color: str,
        shape: str,
        bbox:  Tuple[int, int, int, int],
        hu:    np.ndarray,
        label: Optional[str] = None,
    ) -> None:
        meas = np.array([[centroid[0]], [centroid[1]]], dtype=np.float32)
        corrected = self.kalman.correct(meas)
        cx = int(corrected[0][0])
        cy = int(corrected[1][0])
        self.trail.append((cx, cy))
        self.color       = color
        self.shape       = shape
        self.bbox        = bbox
        self.hu          = hu
        if label is not None:
            self.label = label
        self.disappeared = 0

    def draw_color(self) -> Tuple[int, int, int]:
        return color_bgr(self.color)


# ── MultiObjectTracker ────────────────────────────────────────────────────────

class MultiObjectTracker:
    """
    Maintains a set of active tracks and associates new detections to them
    using the Hungarian algorithm on a combined distance cost matrix.
    """

    def __init__(self) -> None:
        self.tracks: Dict[int, Track] = {}

    # ── Public API ─────────────────────────────────────────────────────────

    def update(
        self,
        detections: List[Dict[str, Any]],
        frame_bgr:  np.ndarray,
    ) -> Dict[int, Track]:
        """
        Associates *detections* (from detector.py) to existing tracks.
        Updates Kalman states, creates new tracks, removes stale ones.
        Returns the current dict of active tracks.
        """
        # Analyse each detection
        analysed = [self._analyse(d, frame_bgr) for d in detections]

        if not self.tracks:
            for a in analysed:
                self._register(a)
            return self.tracks

        # Predict new positions for all tracks
        track_ids   = list(self.tracks.keys())
        predictions = [self.tracks[tid].predict() for tid in track_ids]

        if not analysed:
            for tid in track_ids:
                self.tracks[tid].disappeared += 1
            self._prune()
            return self.tracks

        # Build cost matrix (Euclidean distance between predictions & detections)
        det_centroids = [a["centroid"] for a in analysed]
        cost = np.zeros((len(track_ids), len(det_centroids)), dtype=np.float32)
        for i, pred in enumerate(predictions):
            for j, det_c in enumerate(det_centroids):
                cost[i, j] = np.linalg.norm(
                    np.array(pred) - np.array(det_c)
                )

        # Hungarian assignment
        row_ind, col_ind = linear_sum_assignment(cost)

        matched_tracks = set()
        matched_dets   = set()

        for r, c in zip(row_ind, col_ind):
            if cost[r, c] > config.MAX_DISTANCE:
                continue
            tid = track_ids[r]
            self.tracks[tid].update(**analysed[c])
            matched_tracks.add(tid)
            matched_dets.add(c)

        # Unmatched tracks
        for i, tid in enumerate(track_ids):
            if tid not in matched_tracks:
                self.tracks[tid].disappeared += 1

        # Unmatched detections → new tracks
        for j, a in enumerate(analysed):
            if j not in matched_dets:
                self._register(a)

        self._prune()
        return self.tracks

    # ── Internal helpers ───────────────────────────────────────────────────

    def _analyse(
        self,
        det: Dict[str, Any],
        frame_bgr: np.ndarray,
    ) -> Dict[str, Any]:
        """Extract color, shape, Hu moments from a detection dict."""
        x, y, w, h = det["bbox"]
        roi = frame_bgr[y:y+h, x:x+w]
        clr = dominant_color(roi, det["mask"])
        shp = classify_shape(det["contour"])
        hu  = hu_moments_signature(det["contour"])
        lbl = det.get("label")
        return {
            "centroid": det["centroid"],
            "color"   : clr,
            "shape"   : shp,
            "bbox"    : det["bbox"],
            "hu"      : hu,
            "label"   : lbl,
        }

    def _register(self, a: Dict[str, Any]) -> None:
        t = Track(
            centroid = a["centroid"],
            color    = a["color"],
            shape    = a["shape"],
            bbox     = a["bbox"],
            hu       = a["hu"],
            label    = a.get("label"),
        )
        self.tracks[t.id] = t

    def _prune(self) -> None:
        stale = [
            tid for tid, t in self.tracks.items()
            if t.disappeared > config.MAX_DISAPPEARED
        ]
        for tid in stale:
            del self.tracks[tid]
