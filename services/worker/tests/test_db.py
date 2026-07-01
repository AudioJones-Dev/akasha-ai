import json
from pathlib import Path

from akasha_worker import db
from akasha_worker.probe import parse_probe
from akasha_worker.scenes import SceneSpan

FIXTURE = Path(__file__).parent / "fixtures" / "ffprobe_sample.json"


def _info():
    return parse_probe(json.loads(FIXTURE.read_text()))


def test_schema_and_record_round_trip(tmp_path):
    conn = db.connect(tmp_path / "test.sqlite3")

    project_id = db.get_or_create_project(conn, "demo")
    assert db.get_or_create_project(conn, "demo") == project_id

    media_id = db.insert_media_file(
        conn,
        project_id,
        Path("/media/raw/sample_interview_a.mp4"),
        checksum="abc123",
        size_bytes=18874368,
        info=_info(),
    )
    assert db.find_media_by_checksum(conn, "abc123") == media_id
    assert db.find_media_by_checksum(conn, "missing") is None

    span = SceneSpan(scene_index=0, start_s=0.0, end_s=4.2, start_frame=0, end_frame=126)
    scene_id = db.insert_scene(
        conn, media_id, span, detector="pyscenedetect:content",
        thumbnail_path=Path("/data/derived/x/scene_0000.jpg"),
    )
    db.insert_shot(conn, scene_id, 0, span.start_s, span.end_s)

    summary = db.media_summary(conn, media_id)
    assert summary["original_path"] == "/media/raw/sample_interview_a.mp4"
    assert summary["resolution"] == "1920x1080"
    assert summary["scenes"] == 1

    row = conn.execute("select * from scenes where id = ?", (scene_id,)).fetchone()
    assert row["detector"] == "pyscenedetect:content"
    assert row["thumbnail_path"] == "/data/derived/x/scene_0000.jpg"


def test_organization_recommendation_status_constraint(tmp_path):
    import sqlite3

    import pytest

    conn = db.connect(tmp_path / "test.sqlite3")
    project_id = db.get_or_create_project(conn, "demo")
    media_id = db.insert_media_file(
        conn, project_id, Path("/media/a.mp4"), "c1", 10, _info()
    )

    conn.execute(
        "insert into organization_recommendations (id, media_file_id, suggested_name)"
        " values ('r1', ?, 'interview_a_wide.mp4')",
        (media_id,),
    )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "insert into organization_recommendations (id, media_file_id, status)"
            " values ('r2', ?, 'auto-applied')",
            (media_id,),
        )
