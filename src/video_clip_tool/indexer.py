from __future__ import annotations

import logging
import subprocess
from pathlib import Path

import numpy as np
from tqdm import tqdm

from video_clip_tool.config import Config
from video_clip_tool.db import Database
from video_clip_tool.face_engine import FaceEngine
from video_clip_tool.scanner import VideoFile, discover_videos, probe_dimensions

logger = logging.getLogger(__name__)


def index_videos(
    video_root: Path,
    db: Database,
    engine: FaceEngine,
    config: Config,
) -> tuple[int, int]:
    """
    Index all videos under video_root. Returns (indexed_count, skipped_count).
    """
    files = discover_videos(video_root)
    indexed = 0
    skipped = 0

    for vf in tqdm(files, desc="Indexing videos", unit="file"):
        path_str = str(vf.path)
        if not db.needs_reindex(
            path_str,
            vf.file_mtime,
            vf.file_size,
            config.index_version,
        ):
            skipped += 1
            continue

        try:
            _index_one_file(vf, db, engine, config)
            indexed += 1
        except Exception:
            logger.exception("Failed to index %s", path_str)

    return indexed, skipped


def _index_one_file(
    vf: VideoFile,
    db: Database,
    engine: FaceEngine,
    config: Config,
) -> None:
    path_str = str(vf.path)
    video_id = db.upsert_video(
        path_str,
        vf.duration_sec,
        vf.file_mtime,
        vf.file_size,
    )
    db.clear_detections(video_id)

    width, height = probe_dimensions(vf.path)
    if width <= 0 or height <= 0:
        logger.warning("Could not probe dimensions for %s; skipping", path_str)
        return

    frame_bytes = width * height * 3
    detections: list[tuple[float, list[float], np.ndarray, float]] = []
    frame_idx = 0

    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        path_str,
        "-vf",
        f"fps={config.sample_fps}",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    assert proc.stdout is not None

    try:
        while True:
            raw = proc.stdout.read(frame_bytes)
            if len(raw) < frame_bytes:
                break
            frame = np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 3))
            frame_bgr = frame[:, :, ::-1].copy()
            t_sec = frame_idx / config.sample_fps
            face = engine.detect_primary_face(frame_bgr)
            if face is not None:
                detections.append((t_sec, face.bbox, face.embedding, face.score))
            frame_idx += 1
    finally:
        proc.stdout.close()
        proc.wait()

    if proc.returncode not in (0, None) and frame_idx == 0:
        raise RuntimeError(f"ffmpeg failed for {path_str} (exit {proc.returncode})")

    db.insert_detections(video_id, detections)
    db.mark_indexed(video_id, config.index_version)
