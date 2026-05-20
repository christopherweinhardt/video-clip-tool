from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import numpy as np

INDEX_VERSION = 1
EMBEDDING_DIM = 512


@dataclass
class VideoRecord:
    id: int
    path: str
    duration_sec: float
    file_mtime: float
    file_size: int
    indexed_at: str | None
    index_version: int | None


@dataclass
class DetectionRecord:
    video_id: int
    video_path: str
    t_sec: float
    bbox: list[float]
    embedding: np.ndarray
    score: float


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        self._conn.close()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT NOT NULL UNIQUE,
                duration_sec REAL NOT NULL DEFAULT 0,
                file_mtime REAL NOT NULL,
                file_size INTEGER NOT NULL,
                indexed_at TEXT,
                index_version INTEGER
            );

            CREATE TABLE IF NOT EXISTS detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                t_sec REAL NOT NULL,
                bbox_json TEXT NOT NULL,
                embedding BLOB NOT NULL,
                score REAL NOT NULL,
                FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_detections_video_t
                ON detections(video_id, t_sec);
            """
        )
        self._conn.commit()

    def upsert_video(
        self,
        path: str,
        duration_sec: float,
        file_mtime: float,
        file_size: int,
    ) -> int:
        cur = self._conn.execute(
            """
            INSERT INTO videos (path, duration_sec, file_mtime, file_size)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(path) DO UPDATE SET
                duration_sec = excluded.duration_sec,
                file_mtime = excluded.file_mtime,
                file_size = excluded.file_size
            RETURNING id
            """,
            (path, duration_sec, file_mtime, file_size),
        )
        row = cur.fetchone()
        self._conn.commit()
        return int(row[0])

    def get_video_by_path(self, path: str) -> VideoRecord | None:
        row = self._conn.execute(
            "SELECT * FROM videos WHERE path = ?", (path,)
        ).fetchone()
        if row is None:
            return None
        return VideoRecord(
            id=row["id"],
            path=row["path"],
            duration_sec=row["duration_sec"],
            file_mtime=row["file_mtime"],
            file_size=row["file_size"],
            indexed_at=row["indexed_at"],
            index_version=row["index_version"],
        )

    def needs_reindex(
        self,
        path: str,
        file_mtime: float,
        file_size: int,
        index_version: int,
    ) -> bool:
        rec = self.get_video_by_path(path)
        if rec is None:
            return True
        if rec.file_mtime != file_mtime or rec.file_size != file_size:
            return True
        if rec.indexed_at is None or rec.index_version != index_version:
            return True
        return False

    def clear_detections(self, video_id: int) -> None:
        self._conn.execute("DELETE FROM detections WHERE video_id = ?", (video_id,))
        self._conn.commit()

    def insert_detections(
        self,
        video_id: int,
        rows: Iterable[tuple[float, list[float], np.ndarray, float]],
    ) -> None:
        data = [
            (
                video_id,
                t_sec,
                json.dumps(bbox),
                embedding.astype(np.float32).tobytes(),
                score,
            )
            for t_sec, bbox, embedding, score in rows
        ]
        if not data:
            return
        self._conn.executemany(
            """
            INSERT INTO detections (video_id, t_sec, bbox_json, embedding, score)
            VALUES (?, ?, ?, ?, ?)
            """,
            data,
        )
        self._conn.commit()

    def mark_indexed(self, video_id: int, index_version: int) -> None:
        now = datetime.now(timezone.utc).isoformat()
        self._conn.execute(
            """
            UPDATE videos
            SET indexed_at = ?, index_version = ?
            WHERE id = ?
            """,
            (now, index_version, video_id),
        )
        self._conn.commit()

    def iter_detections(self) -> Iterable[DetectionRecord]:
        cur = self._conn.execute(
            """
            SELECT d.video_id, v.path AS video_path, d.t_sec, d.bbox_json,
                   d.embedding, d.score
            FROM detections d
            JOIN videos v ON v.id = d.video_id
            ORDER BY d.video_id, d.t_sec
            """
        )
        for row in cur:
            emb = np.frombuffer(row["embedding"], dtype=np.float32)
            if emb.shape[0] != EMBEDDING_DIM:
                continue
            yield DetectionRecord(
                video_id=row["video_id"],
                video_path=row["video_path"],
                t_sec=row["t_sec"],
                bbox=json.loads(row["bbox_json"]),
                embedding=emb,
                score=row["score"],
            )

    def get_video_durations(self) -> dict[str, float]:
        rows = self._conn.execute(
            "SELECT path, duration_sec FROM videos"
        ).fetchall()
        return {row["path"]: float(row["duration_sec"]) for row in rows}

    def video_count(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) FROM videos").fetchone()
        return int(row[0])

    def detection_count(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) FROM detections").fetchone()
        return int(row[0])
