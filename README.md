# Akasha AI

**The Memory Layer for Video**

Akasha AI is an AJ Digital video intelligence platform that transforms raw footage into structured, searchable, story-ready media knowledge.

## MVP Focus
- Video ingestion
- Scene and shot detection
- Thumbnail extraction
- Audio transcription
- Visual summaries
- Shot classification
- Quality/usefulness scoring
- Suggested filenames and folders
- Shot list export
- Story sequence recommendations

## Repository Structure

```
docs/                 Tier 4 documentation foundation (strategy → reference)
db/schema.sql         Canonical Postgres schema (Supabase + pgvector target)
services/worker/      Python ingestion worker (FFmpeg + PySceneDetect prototype)
apps/web/             Control plane / review UI (placeholder — Next.js, later)
```

Start with [`docs/06-REFERENCE/DOCUMENTATION_INDEX.md`](docs/06-REFERENCE/DOCUMENTATION_INDEX.md);
build order lives in [`docs/05-EXECUTION/IMPLEMENTATION_SEQUENCE.md`](docs/05-EXECUTION/IMPLEMENTATION_SEQUENCE.md).

## Quickstart — local ingestion prototype

Requires Python 3.10+ and FFmpeg (`ffmpeg`/`ffprobe` on PATH).

```bash
cd services/worker
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
akasha-worker ingest /path/to/footage --project "my-project"
```

Metadata lands in `data/akasha.sqlite3`, scene thumbnails in `data/derived/`.
**Original media is never modified** — sources are read-only at every stage.
See [`services/worker/README.md`](services/worker/README.md) for details.

## Guardrails

- V1 is an AI-assisted video intelligence and story-prep platform, **not** a full auto-editing system.
- Original media paths are immutable; renames and folder moves are stored as
  recommendations until a human approves (see [`docs/01-SPECIFICATION/03-DATA-MODEL.md`](docs/01-SPECIFICATION/03-DATA-MODEL.md)).
- Governance files under `docs/04-GOVERNANCE/` must not be removed.
