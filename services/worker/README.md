# Akasha Worker

Python ingestion worker — the local prototype of the pipeline described in
[`docs/01-SPECIFICATION/02-ARCHITECTURE.md`](../../docs/01-SPECIFICATION/02-ARCHITECTURE.md):

```
probe (ffprobe) → scene detection (PySceneDetect) → thumbnails (ffmpeg) → metadata records
```

**Original media is never modified.** Every stage opens sources read-only;
thumbnails and the database land in a separate data directory, which is
rejected outright if it sits inside the source media folder.

## Requirements

- Python 3.10+
- FFmpeg (`ffmpeg` and `ffprobe` on PATH)

## Setup

```bash
cd services/worker
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

```bash
# Ingest one file or a whole directory (recursive)
akasha-worker ingest /path/to/footage --project "client-shoot-2026"

# Options
akasha-worker ingest PATH \
  --project NAME        # project bucket (default: "default")
  --data-dir DIR        # database + derived artifacts (default: ./data)
  --threshold N         # PySceneDetect content threshold (default: 27.0)
  --no-thumbnails       # skip thumbnail extraction
```

Results go to `<data-dir>/akasha.sqlite3` (schema mirrors
[`db/schema.sql`](../../db/schema.sql)) and `<data-dir>/derived/<media_id>/scene_NNNN.jpg`.
Re-ingesting a file with the same checksum is skipped, so runs are idempotent.

## Tests

```bash
pytest
```

Tests cover the ffprobe parser, the schema/record round trip, and the
never-touch-originals guards; they don't require FFmpeg or sample footage.
