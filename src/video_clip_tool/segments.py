from __future__ import annotations

from dataclasses import dataclass

from video_clip_tool.matcher import MatchHit


@dataclass
class Segment:
    video_id: int
    video_path: str
    start_sec: float
    end_sec: float
    peak_score: float
    hit_count: int


def merge_hits_to_segments(
    hits: list[MatchHit],
    padding_sec: float,
    gap_merge_sec: float,
    min_segment_sec: float,
) -> list[Segment]:
    if not hits:
        return []

    by_video: dict[int, list[MatchHit]] = {}
    durations: dict[int, float] = {}
    for h in hits:
        by_video.setdefault(h.video_id, []).append(h)
        if h.duration_sec > 0:
            durations[h.video_id] = h.duration_sec

    segments: list[Segment] = []
    for video_id, video_hits in by_video.items():
        video_hits = sorted(video_hits, key=lambda h: h.t_sec)
        groups: list[list[MatchHit]] = []
        current: list[MatchHit] = [video_hits[0]]

        for hit in video_hits[1:]:
            if hit.t_sec - current[-1].t_sec <= gap_merge_sec:
                current.append(hit)
            else:
                groups.append(current)
                current = [hit]
        groups.append(current)

        duration = durations.get(video_id, 0.0)
        for group in groups:
            start = max(0.0, group[0].t_sec - padding_sec)
            end = group[-1].t_sec + padding_sec
            if duration > 0:
                end = min(end, duration)
            if end - start < min_segment_sec:
                continue
            segments.append(
                Segment(
                    video_id=video_id,
                    video_path=group[0].video_path,
                    start_sec=start,
                    end_sec=end,
                    peak_score=max(h.score for h in group),
                    hit_count=len(group),
                )
            )

    segments.sort(key=lambda s: (s.video_path, s.start_sec))
    return segments
