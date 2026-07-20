"""
launcher.py
===========
Startup GUI — choose live camera or video file, then open the tracker.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from typing import TYPE_CHECKING

import config

if TYPE_CHECKING:
    import argparse


class LauncherApp:
    def __init__(self, args: "argparse.Namespace") -> None:
        self.args = args
        self.root = tk.Tk()
        self.root.title("Object Tracker")
        self.root.resizable(False, False)

        self.source_mode = tk.StringVar(self.root, value="live")
        self.camera_index = tk.StringVar(self.root, value=str(config.CAMERA_SOURCE))
        self.video_path = tk.StringVar(self.root, value="")
        self.save_output = tk.BooleanVar(self.root, value=args.save or config.SAVE_OUTPUT)
        self.debug_mode = tk.BooleanVar(self.root, value=args.debug)
        self.motion_mode = tk.BooleanVar(self.root, value=args.motion)

        self._build_ui()
        self._center_window(460, 420)
        self._on_mode_change()

    def _center_window(self, w: int, h: int) -> None:
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _build_ui(self) -> None:
        pad = {"padx": 16, "pady": 6}
        frame = ttk.Frame(self.root, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame,
            text="Moving Object Detector & Tracker",
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor=tk.CENTER, pady=(0, 4))
        ttk.Label(
            frame,
            text="اختر مصدر الفيديو ثم اضغط Start",
            font=("Segoe UI", 10),
        ).pack(anchor=tk.CENTER, pady=(0, 16))

        # ── Source mode ───────────────────────────────────────────────────
        mode_box = ttk.LabelFrame(frame, text="Video Source", padding=12)
        mode_box.pack(fill=tk.X, **pad)

        ttk.Radiobutton(
            mode_box,
            text="Live Camera",
            value="live",
            variable=self.source_mode,
            command=self._on_mode_change,
        ).pack(anchor=tk.W)

        cam_row = ttk.Frame(mode_box)
        cam_row.pack(fill=tk.X, pady=(4, 8))
        ttk.Label(cam_row, text="Camera index:").pack(side=tk.LEFT)
        self.cam_entry = ttk.Entry(cam_row, textvariable=self.camera_index, width=6)
        self.cam_entry.pack(side=tk.LEFT, padx=(8, 0))

        ttk.Radiobutton(
            mode_box,
            text="Video File",
            value="video",
            variable=self.source_mode,
            command=self._on_mode_change,
        ).pack(anchor=tk.W)

        file_row = ttk.Frame(mode_box)
        file_row.pack(fill=tk.X, pady=(4, 0))
        self.browse_btn = ttk.Button(
            file_row, text="Browse…", command=self._browse_video
        )
        self.browse_btn.pack(side=tk.LEFT)
        self.path_label = ttk.Label(
            file_row, text="No file selected", foreground="#666666"
        )
        self.path_label.pack(side=tk.LEFT, padx=(10, 0))

        # ── Options ───────────────────────────────────────────────────────
        opt_box = ttk.LabelFrame(frame, text="Options", padding=12)
        opt_box.pack(fill=tk.X, **pad)

        ttk.Checkbutton(
            opt_box, text="Save output video", variable=self.save_output
        ).pack(anchor=tk.W)
        ttk.Checkbutton(
            opt_box, text="Debug mode (foreground mask)", variable=self.debug_mode
        ).pack(anchor=tk.W)
        ttk.Checkbutton(
            opt_box,
            text="Motion detection only (MOG2, no YOLO)",
            variable=self.motion_mode,
        ).pack(anchor=tk.W)

        # ── Buttons ─────────────────────────────────────────────────────
        btn_row = ttk.Frame(frame)
        btn_row.pack(fill=tk.X, pady=(16, 0))
        ttk.Button(btn_row, text="Exit", command=self.root.destroy).pack(
            side=tk.RIGHT, padx=(8, 0)
        )
        ttk.Button(btn_row, text="Start", command=self._on_start).pack(side=tk.RIGHT)

    def _on_mode_change(self) -> None:
        live = self.source_mode.get() == "live"
        state_entry = "normal" if live else "disabled"
        state_browse = "normal" if not live else "disabled"
        self.cam_entry.configure(state=state_entry)
        self.browse_btn.configure(state=state_browse)

    def _browse_video(self) -> None:
        path = filedialog.askopenfilename(
            title="Select video file",
            filetypes=[
                ("Video files", "*.mp4 *.avi *.mkv *.mov *.wmv *.webm"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.video_path.set(path)
            name = Path(path).name
            self.path_label.configure(text=name, foreground="#000000")

    def _resolve_source(self) -> str | int | None:
        if self.source_mode.get() == "live":
            cam = self.camera_index.get().strip()
            if not cam.isdigit():
                messagebox.showerror("Error", "Please enter a valid camera index (0, 1, …).")
                return None
            return int(cam)

        path = self.video_path.get().strip()
        if not path or not Path(path).is_file():
            messagebox.showerror("Error", "Please select a valid video file.")
            return None
        return path

    def _on_start(self) -> None:
        src = self._resolve_source()
        if src is None:
            return

        self.args.save = self.save_output.get()
        self.args.debug = self.debug_mode.get()
        self.args.motion = self.motion_mode.get()

        self.root.destroy()

        from main import run_tracker

        run_tracker(self.args, src)

    def run(self) -> None:
        self.root.mainloop()


def run_launcher(args: "argparse.Namespace") -> None:
    LauncherApp(args).run()
