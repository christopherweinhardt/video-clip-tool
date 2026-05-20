from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

VIDEO_EXTENSIONS = {".mov", ".mts"}


@dataclass
class VideoFile:
    path: Path
    duration_sec: float
    file_mtime: float
    file_size: int


def discover_videos(root: Path) -> list[VideoFile]:
    """Recursively find MOV/MTS files under root."""
    root = root.resolve()
    paths: list[Path] = []
    for ext in VIDEO_EXTENSIONS:
        paths.extend(root.rglob(f"*{ext}"))
        paths.extend(root.rglob(f"*{ext.upper()}"))

    seen: set[Path] = set()
    unique: list[Path] = []
    for p in sorted(paths):
        rp = p.resolve()
        if rp in seen:
            continue
        seen.add(rp)
        unique.append(rp)

    results: list[VideoFile] = []
    for path in unique:
        stat = path.stat()
        duration = probe_duration(path)
        results.append(
            VideoFile(
                path=path,
                duration_sec=duration,
                file_mtime=stat.st_mtime,
                file_size=stat.st_size,
            )
        )
    return results


def probe_duration(path: Path) -> float:
    """Return video duration in seconds via ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, text=True)
        return float(out.strip())
    except (subprocess.CalledProcessError, ValueError):
        return 0.0


def probe_dimensions(path: Path) -> tuple[int, int]:
    """Return (width, height) of the first video stream."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height",
        "-of",
        "csv=p=0:s=x",
        str(path),
    ]
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, text=True)
        w, h = out.strip().split("x")
        return int(w), int(h)
    except (subprocess.CalledProcessError, ValueError):
        return 0, 0
