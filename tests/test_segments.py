from video_clip_tool.matcher import MatchHit
from video_clip_tool.segments import merge_hits_to_segments


def test_merge_adjacent_hits_with_gap():
    hits = [
        MatchHit(1, "/a/video.mov", 10.0, 0.5, 100.0),
        MatchHit(1, "/a/video.mov", 11.5, 0.52, 100.0),
        MatchHit(1, "/a/video.mov", 20.0, 0.48, 100.0),
    ]
    segments = merge_hits_to_segments(
        hits,
        padding_sec=2.0,
        gap_merge_sec=2.5,
        min_segment_sec=1.0,
    )
    assert len(segments) == 2
    assert segments[0].start_sec == 8.0
    assert segments[0].end_sec == 13.5
    assert segments[1].start_sec == 18.0


def test_merge_bridges_head_turn_gap():
    hits = [
        MatchHit(1, "/a/video.mov", 10.0, 0.5, 60.0),
        MatchHit(1, "/a/video.mov", 12.0, 0.5, 60.0),
    ]
    segments = merge_hits_to_segments(
        hits,
        padding_sec=1.0,
        gap_merge_sec=2.5,
        min_segment_sec=1.0,
    )
    assert len(segments) == 1
    assert segments[0].hit_count == 2
