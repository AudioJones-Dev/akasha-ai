"""Akasha AI ingestion worker.

Local prototype of the ingestion pipeline:
probe (ffprobe) -> scene detection (PySceneDetect) -> thumbnails (ffmpeg)
-> metadata records (SQLite mirror of db/schema.sql).

Original media is never modified: every stage opens sources read-only and
writes derived artifacts to a separate directory.
"""

__version__ = "0.1.0"
