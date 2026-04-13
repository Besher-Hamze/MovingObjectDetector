# ============================================================
# config.py — Central configuration for the tracker system
# ============================================================

# ── Camera / Video ───────────────────────────────────────────
CAMERA_SOURCE = 0          # 0 = webcam, or path to video file e.g. "video.mp4"
FRAME_WIDTH   = 1280
FRAME_HEIGHT  = 720
TARGET_FPS    = 30

# ── Background Subtractor (MOG2) ────────────────────────────
BG_HISTORY          = 500   # frames used to build background model
BG_VAR_THRESHOLD    = 40    # sensitivity: lower → more detections
BG_DETECT_SHADOWS   = True

# ── Motion / Contour Filtering ──────────────────────────────
MIN_CONTOUR_AREA    = 800   # px²  — ignore tiny blobs
MAX_CONTOUR_AREA    = 200_000
MORPH_KERNEL_SIZE   = (5, 5)

# ── Color Analysis (HSV ranges) ─────────────────────────────
# Format:  "name": ([H_lo, S_lo, V_lo], [H_hi, S_hi, V_hi])
COLOR_RANGES = {
    "red"    : [([0,  120, 70], [10, 255, 255]),
                ([170,120, 70], [180,255, 255])],   # red wraps around 0/180
    "orange" : [([11, 120, 70], [25, 255, 255])],
    "yellow" : [([26, 120, 70], [34, 255, 255])],
    "green"  : [([35,  80, 70], [85, 255, 255])],
    "cyan"   : [([86,  80, 70], [100,255, 255])],
    "blue"   : [([101, 80, 70], [130,255, 255])],
    "violet" : [([131, 80, 70], [160,255, 255])],
    "white"  : [([0,   0, 200], [180, 30,255])],
    "black"  : [([0,   0,  0 ], [180, 255, 50])],
    "gray"   : [([0,   0,  50], [180,  30,200])],
}
MIN_COLOR_PIXEL_FRACTION = 0.10   # at least 10 % of the ROI must match

# ── Shape Classification ─────────────────────────────────────
# Approximation epsilon (fraction of arc length)
SHAPE_APPROX_EPSILON = 0.04
# Circularity thresholds  4π·A / P²
CIRCLE_CIRCULARITY_MIN = 0.75
# Aspect ratio for "rectangle" vs "square"
SQUARE_ASPECT_RATIO_TOLERANCE = 0.25   # |w-h|/max(w,h) < this → square

# ── Kalman Tracker ───────────────────────────────────────────
MAX_DISAPPEARED   = 40    # frames before a track is dropped
MAX_DISTANCE      = 120   # px  — max centroid jump to associate

# ── Path Trail ───────────────────────────────────────────────
TRAIL_MAX_LENGTH  = 60    # number of past centroids kept (for tracking / optional draw)
TRAIL_THICKNESS   = 2

# ── Display ──────────────────────────────────────────────────
# Jittery boxes (e.g. YOLO) make centroid trails and velocity arrows look like random
# scribbles; keep these off unless you want motion visualization.
DRAW_TRAIL          = False
DRAW_VELOCITY_ARROW = False
FONT              = 0     # cv2.FONT_HERSHEY_SIMPLEX
FONT_SCALE        = 0.55
FONT_THICKNESS    = 1
BOX_THICKNESS     = 2
FPS_WINDOW        = 20    # frames averaged for FPS display

# ── Recording ────────────────────────────────────────────────
SAVE_OUTPUT       = False
OUTPUT_PATH       = "output_tracking.avi"

# ── YOLO (Ultralytics) ────────────────────────────────────────
# Weights download automatically on first run (public YOLOv8).
YOLO_MODEL        = "yolov8l.pt"   # nano: good speed on CPU; use yolov8s.pt for accuracy
YOLO_CONF         = 0.35
YOLO_IOU          = 0.45
YOLO_IMG_SIZE     = 640
# Class filter: None = detect *all* classes the model supports (COCO-80 for yolov8*.pt:
# person, vehicles, animals, furniture, sports gear, food, electronics, etc.).
# Or set a tuple of COCO names to restrict, e.g. ("person", "car", "dog") only.
YOLO_ALLOWED_CLASSES = None  # None = all classes; or e.g. ("person", "car", "chair")
