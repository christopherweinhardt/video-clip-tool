from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from video_clip_tool.db import Database, DetectionRecord
from video_clip_tool.face_engine import ReferenceEmbeddings, cosine_similarity


@dataclass
class MatchHit:
    video_id: int
    video_path: str
    t_sec: float
    score: float
    duration_sec: float


def match_score(refs: ReferenceEmbeddings, embedding: np.ndarray) -> float:
    proto_score = cosine_similarity(refs.prototype, embedding)
    ind_scores = [cosine_similarity(r, embedding) for r in refs.individual]
    return max(proto_score, max(ind_scores))


def search_database(
    db: Database,
    refs: ReferenceEmbeddings,
    threshold: float,
    video_durations: dict[str, float],
) -> list[MatchHit]:
    hits: list[MatchHit] = []
    for det in db.iter_detections():
        score = match_score(refs, det.embedding)
        if score >= threshold:
            hits.append(
                MatchHit(
                    video_id=det.video_id,
                    video_path=det.video_path,
                    t_sec=det.t_sec,
                    score=score,
                    duration_sec=video_durations.get(det.video_path, 0.0),
                )
            )
    return hits


def apply_hysteresis(
    hits: list[MatchHit],
    all_detections: list[tuple[DetectionRecord, float]],
    threshold: float,
    hysteresis_delta: float,
) -> list[MatchHit]:
    """
    Within time windows of existing hits, include detections scored >= threshold - delta.
    """
    if not hits or hysteresis_delta <= 0:
        return hits

    low = threshold - hysteresis_delta
    by_video: dict[int, list[MatchHit]] = {}
    for h in hits:
        by_video.setdefault(h.video_id, []).append(h)

    extra: list[MatchHit] = []
    for video_id, video_hits in by_video.items():
        times = sorted(h.t_sec for h in video_hits)
        windows: list[tuple[float, float]] = []
        pad = 0.5
        for t in times:
            if windows and t <= windows[-1][1] + pad:
                windows[-1] = (windows[-1][0], max(windows[-1][1], t + pad))
            else:
                windows.append((t - pad, t + pad))

        existing_times = {h.t_sec for h in video_hits}
        for det, score in all_detections:
            if det.video_id != video_id:
                continue
            if score < low or score >= threshold:
                continue
            if det.t_sec in existing_times:
                continue
            if any(w0 <= det.t_sec <= w1 for w0, w1 in windows):
                extra.append(
                    MatchHit(
                        video_id=det.video_id,
                        video_path=det.video_path,
                        t_sec=det.t_sec,
                        score=score,
                        duration_sec=0.0,
                    )
                )

    merged = hits + extra
    merged.sort(key=lambda h: (h.video_path, h.t_sec))
    return merged


def build_scored_detections(
    db: Database,
    refs: ReferenceEmbeddings,
) -> list[tuple[DetectionRecord, float]]:
    return [(det, match_score(refs, det.embedding)) for det in db.iter_detections()]
