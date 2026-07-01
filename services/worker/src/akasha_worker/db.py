"""SQLite metadata store — local mirror of db/schema.sql.

The canonical schema targets Supabase Postgres; this module keeps the same
tables and columns so records migrate cleanly. Keep both in sync.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

from .probe import MediaInfo
from .scenes import SceneSpan

SQLITE_SCHEMA = """
create table if not exists projects (
    id          text primary key,
    name        text not null unique,
    description text,
    created_at  text not null default (datetime('now'))
);

create table if not exists media_files (
    id              text primary key,
    project_id      text not null references projects(id),
    original_path   text not null,
    original_name   text not null,
    checksum_sha256 text not null unique,
    size_bytes      integer not null,
    container       text,
    duration_s      real,
    width           integer,
    height          integer,
    fps             real,
    video_codec     text,
    audio_codec     text,
    audio_channels  integer,
    audio_sample_rate integer,
    bit_rate        integer,
    probe_json      text,
    ingested_at     text not null default (datetime('now'))
);

create table if not exists scenes (
    id             text primary key,
    media_file_id  text not null references media_files(id) on delete cascade,
    scene_index    integer not null,
    start_s        real not null,
    end_s          real not null,
    start_frame    integer,
    end_frame      integer,
    thumbnail_path text,
    detector       text,
    unique (media_file_id, scene_index)
);

create table if not exists shots (
    id               text primary key,
    scene_id         text not null references scenes(id) on delete cascade,
    shot_index       integer not null,
    start_s          real not null,
    end_s            real not null,
    shot_type        text,
    quality_score    real,
    usefulness_score real,
    unique (scene_id, shot_index)
);

create table if not exists transcript_segments (
    id             text primary key,
    media_file_id  text not null references media_files(id) on delete cascade,
    start_s        real not null,
    end_s          real not null,
    speaker        text,
    text           text not null,
    confidence     real,
    source         text
);

create table if not exists visual_observations (
    id            text primary key,
    shot_id       text not null references shots(id) on delete cascade,
    observed_at_s real,
    kind          text not null,
    payload       text not null,
    source        text
);

create table if not exists audio_observations (
    id            text primary key,
    media_file_id text not null references media_files(id) on delete cascade,
    start_s       real,
    end_s         real,
    kind          text not null,
    payload       text not null,
    source        text
);

create table if not exists story_beats (
    id          text primary key,
    project_id  text not null references projects(id),
    beat_index  integer not null,
    title       text not null,
    description text
);

create table if not exists sequence_recommendations (
    id         text primary key,
    project_id text not null references projects(id),
    title      text not null,
    rationale  text,
    shot_order text not null,
    created_at text not null default (datetime('now'))
);

create table if not exists asset_collections (
    id         text primary key,
    project_id text not null references projects(id),
    name       text not null,
    unique (project_id, name)
);

create table if not exists asset_collection_members (
    collection_id text not null references asset_collections(id) on delete cascade,
    media_file_id text not null references media_files(id) on delete cascade,
    primary key (collection_id, media_file_id)
);

create table if not exists organization_recommendations (
    id               text primary key,
    media_file_id    text not null references media_files(id) on delete cascade,
    suggested_name   text,
    suggested_folder text,
    rationale        text,
    status           text not null default 'pending'
                     check (status in ('pending', 'approved', 'rejected')),
    created_at       text not null default (datetime('now')),
    resolved_at      text
);
"""


def _new_id() -> str:
    return str(uuid.uuid4())


def connect(db_path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("pragma foreign_keys = on")
    conn.executescript(SQLITE_SCHEMA)
    return conn


def get_or_create_project(conn: sqlite3.Connection, name: str) -> str:
    row = conn.execute("select id from projects where name = ?", (name,)).fetchone()
    if row:
        return row["id"]
    project_id = _new_id()
    conn.execute("insert into projects (id, name) values (?, ?)", (project_id, name))
    conn.commit()
    return project_id


def find_media_by_checksum(conn: sqlite3.Connection, checksum: str) -> str | None:
    row = conn.execute(
        "select id from media_files where checksum_sha256 = ?", (checksum,)
    ).fetchone()
    return row["id"] if row else None


def insert_media_file(
    conn: sqlite3.Connection,
    project_id: str,
    original_path: Path,
    checksum: str,
    size_bytes: int,
    info: MediaInfo,
) -> str:
    media_id = _new_id()
    conn.execute(
        """
        insert into media_files (
            id, project_id, original_path, original_name, checksum_sha256,
            size_bytes, container, duration_s, width, height, fps,
            video_codec, audio_codec, audio_channels, audio_sample_rate,
            bit_rate, probe_json
        ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            media_id,
            project_id,
            str(original_path),
            original_path.name,
            checksum,
            size_bytes,
            info.container,
            info.duration_s,
            info.width,
            info.height,
            info.fps,
            info.video_codec,
            info.audio_codec,
            info.audio_channels,
            info.audio_sample_rate,
            info.bit_rate,
            json.dumps(info.raw),
        ),
    )
    conn.commit()
    return media_id


def insert_scene(
    conn: sqlite3.Connection,
    media_file_id: str,
    scene: SceneSpan,
    detector: str,
    thumbnail_path: Path | None = None,
) -> str:
    scene_id = _new_id()
    conn.execute(
        """
        insert into scenes (
            id, media_file_id, scene_index, start_s, end_s,
            start_frame, end_frame, thumbnail_path, detector
        ) values (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            scene_id,
            media_file_id,
            scene.scene_index,
            scene.start_s,
            scene.end_s,
            scene.start_frame,
            scene.end_frame,
            str(thumbnail_path) if thumbnail_path else None,
            detector,
        ),
    )
    conn.commit()
    return scene_id


def insert_shot(
    conn: sqlite3.Connection, scene_id: str, shot_index: int, start_s: float, end_s: float
) -> str:
    shot_id = _new_id()
    conn.execute(
        """
        insert into shots (id, scene_id, shot_index, start_s, end_s)
        values (?, ?, ?, ?, ?)
        """,
        (shot_id, scene_id, shot_index, start_s, end_s),
    )
    conn.commit()
    return shot_id


def media_summary(conn: sqlite3.Connection, media_file_id: str) -> dict[str, Any]:
    media = conn.execute(
        "select * from media_files where id = ?", (media_file_id,)
    ).fetchone()
    scene_count = conn.execute(
        "select count(*) as n from scenes where media_file_id = ?", (media_file_id,)
    ).fetchone()["n"]
    return {
        "id": media["id"],
        "original_path": media["original_path"],
        "duration_s": media["duration_s"],
        "resolution": f"{media['width']}x{media['height']}"
        if media["width"] and media["height"]
        else None,
        "fps": media["fps"],
        "scenes": scene_count,
    }
