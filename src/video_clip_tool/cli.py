from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

import typer

from video_clip_tool.config import Config
from video_clip_tool.db import Database
from video_clip_tool.exporter import (
    export_segments,
    segments_to_dicts,
    write_manifest_csv,
    write_manifest_json,
)
from video_clip_tool.segments import Segment, merge_hits_to_segments

app = typer.Typer(
    name="video-clip-tool",
    help="Index video archives, search for a face, and export clips.",
    no_args_is_help=True,
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def _load_config(config_path: Optional[Path]) -> Config:
    return Config.load(config_path)


def _collect_reference_images(refs_path: Path) -> list[Path]:
    if refs_path.is_file():
        return [refs_path]
    images = [
        p
        for p in refs_path.iterdir()
        if p.suffix.lower() in IMAGE_EXTENSIONS and p.is_file()
    ]
    if not images:
        raise typer.BadParameter(f"No images found in {refs_path}")
    return images


def _enrich_hit_durations(hits, durations: dict[str, float]):
    from video_clip_tool.matcher import MatchHit

    enriched: list[MatchHit] = []
    for h in hits:
        enriched.append(
            MatchHit(
                video_id=h.video_id,
                video_path=h.video_path,
                t_sec=h.t_sec,
                score=h.score,
                duration_sec=durations.get(h.video_path, h.duration_sec),
            )
        )
    return enriched


@app.command()
def index(
    video_root: Optional[Path] = typer.Argument(
        None,
        help="Root folder containing MOV/MTS files (optional if video_root is in config)",
        exists=True,
        file_okay=False,
        dir_okay=True,
    ),
    config: Optional[Path] = typer.Option(
        None, "--config", "-c", help="Path to config.yaml"
    ),
    database: Optional[Path] = typer.Option(
        None, "--database", "-d", help="SQLite index database path"
    ),
    sample_fps: Optional[float] = typer.Option(
        None, "--sample-fps", help="Frames per second to sample when indexing"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Build or update the face detection index for all videos under video_root."""
    from video_clip_tool.face_engine import FaceEngine
    from video_clip_tool.indexer import index_videos

    _setup_logging(verbose)
    cfg = _load_config(config).merge_cli(
        database_path=database,
        sample_fps=sample_fps,
        video_root=video_root,
    )
    if cfg.video_root is None:
        raise typer.BadParameter(
            "Provide a video folder path on the command line or set video_root in config.yaml"
        )
    root = cfg.video_root
    db_path = cfg.database_path
    typer.echo(f"Database: {db_path}")
    typer.echo(f"Scanning: {root}")

    db = Database(db_path)
    try:
        engine = FaceEngine(
            use_coreml=cfg.use_coreml,
            min_detector_score=cfg.min_detector_score,
            pick_largest_face=cfg.pick_largest_face,
        )
        indexed, skipped = index_videos(root, db, engine, cfg)
        typer.echo(
            f"Done. Indexed {indexed} file(s), skipped {skipped} unchanged. "
            f"Total videos in DB: {db.video_count()}, "
            f"detections: {db.detection_count()}"
        )
    finally:
        db.close()


@app.command()
def search(
    refs: Path = typer.Option(
        ...,
        "--refs",
        "-r",
        help="Reference photo file or folder (multiple angles recommended)",
        exists=True,
    ),
    person: str = typer.Option("person", "--person", "-p", help="Label for output clips"),
    output: Path = typer.Option(
        Path("data/matches.json"),
        "--output",
        "-o",
        help="Write match results JSON here",
    ),
    config: Optional[Path] = typer.Option(None, "--config", "-c"),
    database: Optional[Path] = typer.Option(None, "--database", "-d"),
    threshold: Optional[float] = typer.Option(None, "--threshold", "-t"),
    padding: Optional[float] = typer.Option(None, "--padding"),
    gap_merge: Optional[float] = typer.Option(None, "--gap-merge"),
    min_segment: Optional[float] = typer.Option(None, "--min-segment"),
    hysteresis: Optional[float] = typer.Option(
        None, "--hysteresis", help="Score margin below threshold kept inside hits"
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Print segment summary without writing JSON"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Search the index for a person using reference photos."""
    from video_clip_tool.face_engine import FaceEngine
    from video_clip_tool.matcher import (
        apply_hysteresis,
        build_scored_detections,
        search_database,
    )

    _setup_logging(verbose)
    cfg = _load_config(config).merge_cli(
        database_path=database,
        match_threshold=threshold,
        padding_sec=padding,
        gap_merge_sec=gap_merge,
        min_segment_sec=min_segment,
        hysteresis_delta=hysteresis,
    )

    ref_images = _collect_reference_images(refs)
    typer.echo(f"Loaded {len(ref_images)} reference image(s)")

    db = Database(cfg.database_path)
    try:
        engine = FaceEngine(
            use_coreml=cfg.use_coreml,
            min_detector_score=cfg.min_detector_score,
            pick_largest_face=cfg.pick_largest_face,
        )
        ref_emb = engine.load_reference_embeddings(ref_images)
        durations = db.get_video_durations()

        hits = search_database(db, ref_emb, cfg.match_threshold, durations)
        typer.echo(f"Raw hits above threshold: {len(hits)}")

        if cfg.hysteresis_delta > 0:
            scored = build_scored_detections(db, ref_emb)
            hits = apply_hysteresis(
                hits,
                scored,
                cfg.match_threshold,
                cfg.hysteresis_delta,
            )
            hits = _enrich_hit_durations(hits, durations)
            typer.echo(f"Hits after hysteresis: {len(hits)}")

        segments = merge_hits_to_segments(
            hits,
            padding_sec=cfg.padding_sec,
            gap_merge_sec=cfg.gap_merge_sec,
            min_segment_sec=cfg.min_segment_sec,
        )
        typer.echo(f"Merged segments: {len(segments)}")

        result = {
            "person": person,
            "threshold": cfg.match_threshold,
            "padding_sec": cfg.padding_sec,
            "gap_merge_sec": cfg.gap_merge_sec,
            "min_segment_sec": cfg.min_segment_sec,
            "reference_images": [str(p) for p in ref_images],
            "hit_count": len(hits),
            "segment_count": len(segments),
            "segments": segments_to_dicts(segments),
        }

        if dry_run:
            for seg in segments[:20]:
                typer.echo(
                    f"  {seg.video_path} [{seg.start_sec:.1f}s - {seg.end_sec:.1f}s] "
                    f"score={seg.peak_score:.3f} hits={seg.hit_count}"
                )
            if len(segments) > 20:
                typer.echo(f"  ... and {len(segments) - 20} more")
            return

        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w") as f:
            json.dump(result, f, indent=2)
        typer.echo(f"Wrote {output}")
    finally:
        db.close()


@app.command(name="export")
def export_cmd(
    matches: Path = typer.Option(
        Path("data/matches.json"),
        "--matches",
        "-m",
        help="JSON from search command",
        exists=True,
    ),
    output_dir: Optional[Path] = typer.Option(
        None, "--output-dir", "-o", help="Directory for exported clips"
    ),
    config: Optional[Path] = typer.Option(None, "--config", "-c"),
    person: Optional[str] = typer.Option(
        None, "--person", "-p", help="Override person label from matches file"
    ),
    reencode: Optional[bool] = typer.Option(
        None, "--reencode/--no-reencode", help="Re-encode for frame-accurate cuts"
    ),
    manifest: Optional[Path] = typer.Option(
        None, "--manifest", help="Write export manifest JSON (default: output_dir/manifest.json)"
    ),
    list_only: bool = typer.Option(
        False, "--list-only", help="Print planned exports without running ffmpeg"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Export video clips from a search results JSON file."""
    _setup_logging(verbose)
    cfg = _load_config(config).merge_cli(output_dir=output_dir, reencode=reencode)

    with matches.open() as f:
        data = json.load(f)

    person_label = person or data.get("person", "person")
    out_dir = cfg.output_dir
    segments = [
        Segment(
            video_id=s.get("video_id", 0),
            video_path=s["video_path"],
            start_sec=float(s["start_sec"]),
            end_sec=float(s["end_sec"]),
            peak_score=float(s.get("peak_score", 0)),
            hit_count=int(s.get("hit_count", 0)),
        )
        for s in data.get("segments", [])
    ]

    if not segments:
        typer.echo("No segments to export.")
        raise typer.Exit(0)

    typer.echo(f"Exporting {len(segments)} segment(s) to {out_dir}/{person_label}")

    manifest_entries = export_segments(
        segments,
        out_dir,
        person_label,
        reencode=cfg.reencode,
        dry_run=list_only,
    )

    if list_only:
        for entry in manifest_entries[:20]:
            typer.echo(f"  {entry['source_path']} -> {entry['output_path']}")
        if len(manifest_entries) > 20:
            typer.echo(f"  ... and {len(manifest_entries) - 20} more")
        return

    manifest_path = manifest or (out_dir / "manifest.json")
    write_manifest_json(manifest_entries, manifest_path)
    write_manifest_csv(manifest_entries, manifest_path.with_suffix(".csv"))
    exported = sum(1 for e in manifest_entries if e.get("exported"))
    typer.echo(f"Exported {exported}/{len(manifest_entries)} clips. Manifest: {manifest_path}")


if __name__ == "__main__":
    app()
