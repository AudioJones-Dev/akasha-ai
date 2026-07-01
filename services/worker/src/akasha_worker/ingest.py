"""Ingestion pipeline: probe -> scene detection -> thumbnails -> records.

Original media is never modified. Sources are opened read-only by
ffprobe/ffmpeg/PySceneDetect; all outputs (thumbnails, database) go to a
separate derived-data directory.
"""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from . import db
from .probe import probe_file
from .scenes import DEFAULT_THRESHOLD, DETECTOR_NAME, detect_scenes
from .thumbnails import ThumbnailError, extract_scene_thumbnail

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".mxf", ".m4v", ".webm", ".mts"}


@dataclass
class IngestResult:
    path: Path
    media_file_id: str | None
    scenes: int = 0
    thumbnails: int = 0
    skipped: bool = False
    warnings: list[str] = field(default_factory=list)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:  # read-only
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def discover_videos(path: Path) -> list[Path]:
    """A single file, or every video under a directory (recursive)."""
    if path.is_file():
        return [path]
    return sorted(
        p for p in path.rglob("*")
        if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS
    )


def ingest_file(
    conn: sqlite3.Connection,
    path: Path,
    project_id: str,
    derived_dir: Path,
    threshold: float = DEFAULT_THRESHOLD,
    thumbnails: bool = True,
) -> IngestResult:
    path = path.resolve()
    result = IngestResult(path=path, media_file_id=None)

    checksum = sha256_file(path)
    existing = db.find_media_by_checksum(conn, checksum)
    if existing:
        result.media_file_id = existing
        result.skipped = True
        return result

    info = probe_file(path)
    media_id = db.insert_media_file(
        conn, project_id, path, checksum, path.stat().st_size, info
    )
    result.media_file_id = media_id

    scene_spans = detect_scenes(path, threshold=threshold)
    media_derived = derived_dir / media_id
    for span in scene_spans:
        thumb_path = None
        if thumbnails:
            try:
                thumb_path = extract_scene_thumbnail(path, span, media_derived)
                result.thumbnails += 1
            except ThumbnailError as exc:
                result.warnings.append(str(exc))
        scene_id = db.insert_scene(
            conn, media_id, span, detector=DETECTOR_NAME, thumbnail_path=thumb_path
        )
        # Prototype: one shot per detected scene; finer shot segmentation and
        # classification come later per the roadmap.
        db.insert_shot(conn, scene_id, 0, span.start_s, span.end_s)
        result.scenes += 1

    return result


def ingest_path(
    source: Path,
    project_name: str,
    db_path: Path,
    derived_dir: Path,
    threshold: float = DEFAULT_THRESHOLD,
    thumbnails: bool = True,
) -> list[IngestResult]:
    source = source.resolve()
    derived_dir = derived_dir.resolve()
    if source.is_dir() and derived_dir.is_relative_to(source):
        raise ValueError(
            "derived dir must live outside the source media directory "
            "(original media locations stay untouched)"
        )

    videos = discover_videos(source)
    if not videos:
        raise FileNotFoundError(f"no video files found at {source}")

    derived_dir.mkdir(parents=True, exist_ok=True)
    conn = db.connect(db_path)
    try:
        project_id = db.get_or_create_project(conn, project_name)
        return [
            ingest_file(
                conn, video, project_id, derived_dir,
                threshold=threshold, thumbnails=thumbnails,
            )
            for video in videos
        ]
    finally:
        conn.close()
