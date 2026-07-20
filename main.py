"""
main.py
=======
Entry point for the Real-Time Irregular Moving Object Detector & Tracker.

Usage
-----
    # Interactive GUI launcher (camera or video file)
    python main.py

    # Webcam directly
    python main.py --source 0

    # Video file directly
    python main.py --source path/to/video.mp4

    # Save output
    python main.py --save

    # Debug mode (show fg-mask + raw detections)
    python main.py --debug

Keyboard shortcuts (while running)
-----------------------------------
    q / ESC  →  quit
    p        →  pause / resume
    r        →  reset background model
    d        →  toggle debug overlay
    s        →  screenshot (saved to screenshots/)
"""

import argparse
import time
from collections import deque
from pathlib import Path
import cv2
import numpy as np

import config
from detector import MotionDetector
from yolo_detector import YOLODetector
from tracker import MultiObjectTracker
from visualizer import draw_tracks, draw_hud, draw_detections_debug


# ── CLI ───────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Real-time irregular object tracker")
    p.add_argument("--source", default=None,
                   help="Camera index (0, 1 …) or path to video file; "
                        "if omitted, an interactive menu is shown")
    p.add_argument("--save",   action="store_true",
                   help="Save the output video")
    p.add_argument("--debug",  action="store_true",
                   help="Show fg-mask window + raw detections")
    p.add_argument("--motion", action="store_true",
                   help="Use motion blobs only (detects any moving object, not recommended)")
    p.add_argument("--width",  type=int, default=config.FRAME_WIDTH)
    p.add_argument("--height", type=int, default=config.FRAME_HEIGHT)
    return p.parse_args()


def resolve_source(args: argparse.Namespace) -> str | int:
    if args.source is not None:
        return int(args.source) if str(args.source).isdigit() else args.source
    from launcher import run_launcher
    run_launcher(args)
    raise SystemExit(0)


# ── Video writer helper ───────────────────────────────────────────────────────

def make_writer(path: str, fps: float, size: tuple) -> cv2.VideoWriter:
    fourcc = cv2.VideoWriter_fourcc(*"XVID")
    return cv2.VideoWriter(path, fourcc, fps, size)


# ── Screenshot helper ─────────────────────────────────────────────────────────

def save_screenshot(frame: np.ndarray, count: int) -> None:
    Path("screenshots").mkdir(exist_ok=True)
    fname = f"screenshots/snap_{int(time.time())}_{count:05d}.jpg"
    cv2.imwrite(fname, frame)
    print(f"[snapshot] saved → {fname}")


# ── Main loop ─────────────────────────────────────────────────────────────────

def run_tracker(args: argparse.Namespace, src: str | int) -> None:
    """Open source, run detection/tracking loop, then clean up."""
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video source: {src!r}")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    cap.set(cv2.CAP_PROP_FPS,          config.TARGET_FPS)

    actual_w  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h  = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[info] source: {src}  resolution: {actual_w}×{actual_h}")

    # ── Optional output writer ────────────────────────────────────────────
    writer: cv2.VideoWriter | None = None
    if args.save or config.SAVE_OUTPUT:
        writer = make_writer(config.OUTPUT_PATH, config.TARGET_FPS,
                             (actual_w, actual_h))
        print(f"[info] saving output to {config.OUTPUT_PATH}")

    # ── Core objects ──────────────────────────────────────────────────────
    # Default: YOLO — only person / animals / vehicles (see config.YOLO_ALLOWED_CLASSES)
    detector = MotionDetector() if args.motion else YOLODetector()
    tracker = MultiObjectTracker()

    # ── State ─────────────────────────────────────────────────────────────
    frame_count  = 0
    fps_times: deque = deque(maxlen=config.FPS_WINDOW)
    paused       = False
    show_debug   = args.debug

    print("[info] press 'q' or ESC to quit, 'p' to pause, 'd' to toggle debug")
    cv2.namedWindow("Object Tracker", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Object Tracker", actual_w, actual_h)

    while True:
        # ── Key handling ──────────────────────────────────────────────────
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord("p"):
            paused = not paused
            print("[info]", "paused" if paused else "resumed")
        if key == ord("r"):
            detector = MotionDetector() if args.motion else YOLODetector()
            tracker = MultiObjectTracker()
            print("[info] reset detector & tracker")
        if key == ord("d"):
            show_debug = not show_debug
        if key == ord("s"):
            save_screenshot(display_frame, frame_count)   # type: ignore[name-defined]

        if paused:
            time.sleep(0.02)
            continue

        # ── Read frame ────────────────────────────────────────────────────
        t0   = time.perf_counter()
        ret, frame = cap.read()
        if not ret:
            if isinstance(src, str):        # video file ended → loop
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                detector = MotionDetector() if args.motion else YOLODetector()
                continue
            print("[warn] frame read failed, retrying …")
            time.sleep(0.05)
            continue

        frame_count += 1

        # ── Detection ─────────────────────────────────────────────────────
        detections = detector.detect(frame)

        # ── Tracking ──────────────────────────────────────────────────────
        tracks = tracker.update(detections, frame)

        # ── Draw ──────────────────────────────────────────────────────────
        display_frame = frame.copy()

        if show_debug:
            fg = detector.get_fg_mask(frame)
            fg_color = cv2.cvtColor(fg, cv2.COLOR_GRAY2BGR)
            draw_detections_debug(display_frame, detections)
            cv2.imshow("Foreground Mask (debug)", fg_color)
        else:
            # Close debug window if it was open
            try:
                cv2.destroyWindow("Foreground Mask (debug)")
            except Exception:
                pass

        draw_tracks(display_frame, tracks)

        # FPS
        elapsed = time.perf_counter() - t0
        fps_times.append(elapsed)
        fps = 1.0 / (sum(fps_times) / len(fps_times)) if fps_times else 0

        active_tracks = sum(1 for t in tracks.values() if t.disappeared == 0)
        draw_hud(display_frame, fps, active_tracks, frame_count)

        cv2.imshow("Object Tracker", display_frame)

        if writer is not None:
            writer.write(display_frame)

    # ── Cleanup ───────────────────────────────────────────────────────────
    cap.release()
    if writer:
        writer.release()
    cv2.destroyAllWindows()
    print(f"[info] finished — processed {frame_count} frames")


def main() -> None:
    args = parse_args()
    src = resolve_source(args)
    run_tracker(args, src)


if __name__ == "__main__":
    main()
