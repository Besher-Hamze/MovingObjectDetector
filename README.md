# Real-Time Irregular Moving Object Detector & Tracker

> **Detect Irregular Moving Objects and Track Based on Color and Shape in Real-time**

A production-quality Python system for detecting and tracking arbitrarily shaped moving
objects from a live camera or video file — in real time.

---

## 🏗️ Architecture

```
main.py          ← entry point, video loop, key controls
config.py        ← all tuneable parameters in one place
detector.py      ← motion detection  (MOG2 + frame-diff blend)
analyzer.py      ← color analysis    (HSV segmentation)
                    shape analysis    (contour approx + Hu moments)
tracker.py       ← multi-object tracking (Kalman + Hungarian)
visualizer.py    ← drawing: boxes, trails, labels, HUD
requirements.txt
```

---

## ⚙️ Pipeline

```
Camera / Video
      │
      ▼
 ┌──────────────────────────────┐
 │  MotionDetector              │
 │  • MOG2 background model     │
 │  • Frame differencing blend  │
 │  • Morphological clean-up    │
 │  • Contour extraction        │
 └────────────┬─────────────────┘
              │  detections []
              ▼
 ┌──────────────────────────────┐
 │  Analyzer  (per detection)   │
 │  • dominant_color()  (HSV)   │
 │  • classify_shape()          │
 │  • hu_moments_signature()    │
 └────────────┬─────────────────┘
              │  enriched detections
              ▼
 ┌──────────────────────────────┐
 │  MultiObjectTracker          │
 │  • Kalman predict            │
 │  • Hungarian assignment      │
 │  • Kalman correct            │
 │  • Trail / lifecycle mgmt    │
 └────────────┬─────────────────┘
              │  active tracks {}
              ▼
 ┌──────────────────────────────┐
 │  Visualizer                  │
 │  • Fading trail              │
 │  • Bounding box              │
 │  • Label pill (id·color·shp) │
 │  • Velocity arrow            │
 │  • HUD (FPS / track count)   │
 └──────────────────────────────┘
```

---

## 📦 Installation

```bash
# 1. Clone / copy the project
cd object_tracker

# 2. Create virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 🚀 Usage

```bash
# Default webcam (index 0)
python main.py

# Specific camera
python main.py --source 1

# Video file
python main.py --source path/to/video.mp4

# Save output
python main.py --save

# Debug mode (foreground mask + raw contours)
python main.py --debug

# Custom resolution
python main.py --width 1920 --height 1080
```

### Keyboard shortcuts

| Key | Action |
|-----|--------|
| `q` / `ESC` | Quit |
| `p` | Pause / Resume |
| `r` | Reset background model & tracker |
| `d` | Toggle debug overlay |
| `s` | Save screenshot |

---

## 🔧 Configuration (`config.py`)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `CAMERA_SOURCE` | `0` | Camera index or video path |
| `BG_VAR_THRESHOLD` | `40` | MOG2 sensitivity — lower = more detections |
| `MIN_CONTOUR_AREA` | `800` | Minimum blob size (px²) to consider |
| `MAX_DISAPPEARED` | `40` | Frames before a track is dropped |
| `MAX_DISTANCE` | `120` | Max centroid jump for assignment (px) |
| `TRAIL_MAX_LENGTH` | `60` | Number of past positions drawn |
| `COLOR_RANGES` | *dict* | HSV ranges for each color name |
| `SAVE_OUTPUT` | `False` | Auto-save video on startup |

### Adding / editing colors

In `config.py`, each entry in `COLOR_RANGES` is:
```python
"name": [([H_lo, S_lo, V_lo], [H_hi, S_hi, V_hi]), ...]
```
Red wraps around 0/180 in HSV, so it needs two ranges — see the existing entry as a template.

---

## 🧠 Algorithms

### Motion Detection
- **MOG2** (Mixture of Gaussians v2): adaptive per-pixel background model; handles slow
  lighting changes automatically.
- **Frame differencing blend**: OR'd with MOG2 output to catch fast-moving objects that
  the background model hasn't learnt yet.

### Color Analysis
- Frame region converted to **HSV** (separates hue from brightness, making color
  detection robust to lighting changes).
- Each candidate color range is tested; the one with the highest pixel fraction wins.

### Shape Classification
- **`approxPolyDP`** approximates the contour to a polygon.
- Vertex count → triangle / rectangle / pentagon / hexagon.
- **Circularity** `4πA/P²` distinguishes circles from polygons.
- **Aspect ratio** distinguishes squares from rectangles.

### Tracking
- **Kalman Filter** (constant-velocity model): predicts the next position of each track,
  smoothing noisy detections.
- **Hungarian algorithm** (`scipy.optimize.linear_sum_assignment`): finds the globally
  optimal assignment between predicted positions and new detections.
- Tracks that exceed `MAX_DISAPPEARED` frames without a match are pruned.

---

## 🔮 Upgrading to Deep Learning

Replace or extend `detector.py` with a YOLO-based detector:

```python
# pip install ultralytics
from ultralytics import YOLO
model = YOLO("yolov8n.pt")

results = model(frame, stream=True, verbose=False)
for r in results:
    for box in r.boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        detections.append({
            "bbox"    : (x1, y1, x2-x1, y2-y1),
            "centroid": ((x1+x2)//2, (y1+y2)//2),
            "contour" : np.array([[[x1,y1]],[[x2,y1]],[[x2,y2]],[[x1,y2]]]),
            "area"    : (x2-x1)*(y2-y1),
            "mask"    : np.ones((y2-y1, x2-x1), dtype=np.uint8)*255,
        })
```

---

## 📁 Output

- **Live window** — annotated video with trails, labels, HUD.
- **`output_tracking.avi`** — saved when `--save` or `SAVE_OUTPUT=True`.
- **`screenshots/`** — JPEG snapshots when `s` is pressed.

---

## 🛠 Troubleshooting

| Issue | Fix |
|-------|-----|
| Too many false positives | Increase `BG_VAR_THRESHOLD` or `MIN_CONTOUR_AREA` |
| Objects not detected | Decrease `BG_VAR_THRESHOLD`, check lighting |
| Tracks lost during occlusion | Increase `MAX_DISAPPEARED` and `MAX_DISTANCE` |
| Low FPS | Reduce `FRAME_WIDTH/HEIGHT`, or use a GPU |
| Wrong colors detected | Tune `COLOR_RANGES` for your environment's lighting |
