"""Command-line entrypoint: akasha-worker ingest <path>."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .ingest import ingest_path
from .scenes import DEFAULT_THRESHOLD


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="akasha-worker",
        description="Akasha AI local video ingestion prototype",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="ingest a video file or directory")
    ingest.add_argument("path", type=Path, help="video file or directory to scan")
    ingest.add_argument("--project", default="default", help="project name")
    ingest.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data"),
        help="where the database and derived artifacts go (default: ./data)",
    )
    ingest.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help="PySceneDetect content threshold (lower = more cuts)",
    )
    ingest.add_argument(
        "--no-thumbnails", action="store_true", help="skip thumbnail extraction"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    data_dir: Path = args.data_dir
    results = ingest_path(
        source=args.path,
        project_name=args.project,
        db_path=data_dir / "akasha.sqlite3",
        derived_dir=data_dir / "derived",
        threshold=args.threshold,
        thumbnails=not args.no_thumbnails,
    )

    for r in results:
        if r.skipped:
            print(f"skipped (already ingested): {r.path}")
            continue
        print(f"ingested: {r.path}")
        print(f"  media_file_id: {r.media_file_id}")
        print(f"  scenes: {r.scenes}, thumbnails: {r.thumbnails}")
        for warning in r.warnings:
            print(f"  warning: {warning}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
