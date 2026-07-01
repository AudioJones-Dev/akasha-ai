from pathlib import Path

import pytest

from akasha_worker.ingest import discover_videos, ingest_path, sha256_file


def test_sha256_file(tmp_path):
    f = tmp_path / "a.bin"
    f.write_bytes(b"akasha")
    assert (
        sha256_file(f)
        == "5ac54378fcea5385f1d932235fe753173d5848e8a09e04d3f64663351ebb548e"
    )


def test_discover_videos_filters_and_recurses(tmp_path):
    (tmp_path / "nested").mkdir()
    (tmp_path / "a.MP4").write_bytes(b"x")
    (tmp_path / "nested" / "b.mov").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("not a video")

    found = discover_videos(tmp_path)
    assert [p.name for p in found] == ["a.MP4", "b.mov"]

    single = tmp_path / "notes.txt"
    assert discover_videos(single) == [single]


def test_ingest_rejects_derived_dir_inside_source(tmp_path):
    media = tmp_path / "media"
    media.mkdir()
    (media / "a.mp4").write_bytes(b"x")

    with pytest.raises(ValueError, match="outside the source media directory"):
        ingest_path(
            source=media,
            project_name="demo",
            db_path=tmp_path / "akasha.sqlite3",
            derived_dir=media / "derived",
        )


def test_ingest_errors_when_no_videos(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(FileNotFoundError):
        ingest_path(
            source=empty,
            project_name="demo",
            db_path=tmp_path / "akasha.sqlite3",
            derived_dir=tmp_path / "derived",
        )
