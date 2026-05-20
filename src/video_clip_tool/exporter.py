from __future__ import annotations

import csv
import json
import logging
import subprocess
from dataclasses import asdict
from pathlib import Path

from video_clip_tool.segments import Segment

logger = logging.getLogger(__name__)


def _safe_stem(video_path: str) -> str:
    p = Path(video_path)
    parent = p.parent.name
    stem = p.stem
    if parent and parent != ".":
        return f"{parent}_{stem}"
    return stem


def _output_filename(segment: Segment) -> str:
    stem = _safe_stem(segment.video_path)
    start_ms = int(segment.start_sec * 1000)
    end_ms = int(segment.end_sec * 1000)
    return f"{stem}_{start_ms}-{end_ms}.mp4"


def export_segments(
    segments: list[Segment],
    output_dir: Path,
    person_label: str,
    reencode: bool = False,
    dry_run: bool = False,
) -> list[dict]:
    """
    Export clips with ffmpeg. Returns manifest entries.
    """
    person_dir = output_dir / _sanitize_label(person_label)
    if not dry_run:
        person_dir.mkdir(parents=True, exist_ok=True)

    manifest: list[dict] = []
    for seg in segments:
        out_name = _output_filename(seg)
        out_path = person_dir / out_name
        duration = seg.end_sec - seg.start_sec
        entry = {
            "source_path": seg.video_path,
            "start_sec": seg.start_sec,
            "end_sec": seg.end_sec,
            "duration_sec": duration,
            "peak_score": seg.peak_score,
            "hit_count": seg.hit_count,
            "output_path": str(out_path),
            "exported": False,
        }

        if dry_run:
            manifest.append(entry)
            continue

        try:
            _ffmpeg_extract(
                seg.video_path,
                seg.start_sec,
                duration,
                out_path,
                reencode=reencode,
            )
            entry["exported"] = True
        except Exception as exc:
            logger.exception("Export failed for %s", seg.video_path)
            entry["error"] = str(exc)

        manifest.append(entry)

    return manifest


def _sanitize_label(label: str) -> str:
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in label)
    return safe or "person"


def _ffmpeg_extract(
    source: str,
    start_sec: float,
    duration_sec: float,
    output: Path,
    reencode: bool,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    if reencode:
        cmd = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            str(start_sec),
            "-i",
            source,
            "-t",
            str(duration_sec),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            str(output),
        ]
    else:
        cmd = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            str(start_sec),
            "-i",
            source,
            "-t",
            str(duration_sec),
            "-c",
            "copy",
            "-avoid_negative_ts",
            "make_zero",
            str(output),
        ]
    subprocess.run(cmd, check=True, capture_output=True)


def write_manifest_json(manifest: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        json.dump(manifest, f, indent=2)


def write_manifest_csv(manifest: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not manifest:
        path.write_text("")
        return
    fieldnames = list(manifest[0].keys())
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(manifest)


def segments_to_dicts(segments: list[Segment]) -> list[dict]:
    return [asdict(s) for s in segments]
