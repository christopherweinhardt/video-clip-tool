from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class Config:
    video_root: Path | None = None
    database_path: Path = Path("data/index.db")

    sample_fps: float = 1.0
    index_version: int = 1
    min_detector_score: float = 0.5
    pick_largest_face: bool = True

    match_threshold: float = 0.45
    hysteresis_delta: float = 0.05
    padding_sec: float = 3.0
    gap_merge_sec: float = 2.5
    min_segment_sec: float = 1.0

    use_coreml: bool = True

    output_dir: Path = Path("data/clips")
    reencode: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Config:
        known = {f.name for f in cls.__dataclass_fields__.values()}
        filtered: dict[str, Any] = {}
        for key, value in data.items():
            if key not in known:
                continue
            if key in ("video_root", "database_path", "output_dir") and value is not None:
                filtered[key] = Path(value)
            else:
                filtered[key] = value
        return cls(**filtered)

    @classmethod
    def load(cls, path: Path | None) -> Config:
        if path is None or not path.exists():
            return cls()
        with path.open() as f:
            data = yaml.safe_load(f) or {}
        return cls.from_dict(data)

    def merge_cli(self, **overrides: Any) -> Config:
        """Return a new Config with non-None CLI overrides applied."""
        fields = {f.name: getattr(self, f.name) for f in self.__dataclass_fields__.values()}
        for key, value in overrides.items():
            if value is None:
                continue
            if key in ("video_root", "database_path", "output_dir") and not isinstance(value, Path):
                fields[key] = Path(value)
            elif key in fields:
                fields[key] = value
        return Config(**fields)
