-- Akasha AI — canonical Postgres schema (Supabase Postgres + pgvector target).
-- Entities per docs/01-SPECIFICATION/03-DATA-MODEL.md.
--
-- Key rule: original media paths are immutable facts. Suggested names and
-- folder moves live in organization_recommendations until a human approves.
--
-- The local prototype uses a SQLite mirror of this schema
-- (services/worker/src/akasha_worker/db.py). Keep the two in sync.

create extension if not exists "pgcrypto";
-- create extension if not exists "vector";  -- enable when embeddings land

create table if not exists projects (
    id          uuid primary key default gen_random_uuid(),
    name        text not null unique,
    description text,
    created_at  timestamptz not null default now()
);

create table if not exists media_files (
    id             uuid primary key default gen_random_uuid(),
    project_id     uuid not null references projects(id),
    original_path  text not null,          -- immutable; never rewritten
    original_name  text not null,
    checksum_sha256 text not null unique,  -- identity across re-ingests
    size_bytes     bigint not null,
    container      text,
    duration_s     double precision,
    width          integer,
    height         integer,
    fps            double precision,
    video_codec    text,
    audio_codec    text,
    audio_channels integer,
    audio_sample_rate integer,
    bit_rate       bigint,
    probe_json     jsonb,                  -- raw ffprobe output
    ingested_at    timestamptz not null default now()
);

create table if not exists scenes (
    id             uuid primary key default gen_random_uuid(),
    media_file_id  uuid not null references media_files(id) on delete cascade,
    scene_index    integer not null,
    start_s        double precision not null,
    end_s          double precision not null,
    start_frame    integer,
    end_frame      integer,
    thumbnail_path text,                   -- derived artifact, outside media dirs
    detector       text,                   -- e.g. 'pyscenedetect:content'
    unique (media_file_id, scene_index)
);

create table if not exists shots (
    id             uuid primary key default gen_random_uuid(),
    scene_id       uuid not null references scenes(id) on delete cascade,
    shot_index     integer not null,
    start_s        double precision not null,
    end_s          double precision not null,
    shot_type      text,                   -- wide/medium/close-up/... (classifier, later)
    quality_score  double precision,       -- docs/01-SPECIFICATION/09-SCORING.md
    usefulness_score double precision,
    unique (scene_id, shot_index)
);

create table if not exists transcript_segments (
    id             uuid primary key default gen_random_uuid(),
    media_file_id  uuid not null references media_files(id) on delete cascade,
    start_s        double precision not null,
    end_s          double precision not null,
    speaker        text,
    text           text not null,
    confidence     double precision,
    source         text                    -- e.g. 'whisper', 'deepgram'
);

create table if not exists visual_observations (
    id             uuid primary key default gen_random_uuid(),
    shot_id        uuid not null references shots(id) on delete cascade,
    observed_at_s  double precision,
    kind           text not null,          -- object/face/text/action/summary
    payload        jsonb not null,         -- structured JSON per coding standards
    source         text
);

create table if not exists audio_observations (
    id             uuid primary key default gen_random_uuid(),
    media_file_id  uuid not null references media_files(id) on delete cascade,
    start_s        double precision,
    end_s          double precision,
    kind           text not null,          -- music/silence/sfx/speech
    payload        jsonb not null,
    source         text
);

create table if not exists story_beats (
    id             uuid primary key default gen_random_uuid(),
    project_id     uuid not null references projects(id),
    beat_index     integer not null,
    title          text not null,
    description    text
);

create table if not exists sequence_recommendations (
    id             uuid primary key default gen_random_uuid(),
    project_id     uuid not null references projects(id),
    title          text not null,
    rationale      text,
    shot_order     jsonb not null,         -- ordered list of shot ids
    created_at     timestamptz not null default now()
);

create table if not exists asset_collections (
    id             uuid primary key default gen_random_uuid(),
    project_id     uuid not null references projects(id),
    name           text not null,
    unique (project_id, name)
);

create table if not exists asset_collection_members (
    collection_id  uuid not null references asset_collections(id) on delete cascade,
    media_file_id  uuid not null references media_files(id) on delete cascade,
    primary key (collection_id, media_file_id)
);

-- Rename/move suggestions are recommendations, never applied automatically.
create table if not exists organization_recommendations (
    id                 uuid primary key default gen_random_uuid(),
    media_file_id      uuid not null references media_files(id) on delete cascade,
    suggested_name     text,
    suggested_folder   text,
    rationale          text,
    status             text not null default 'pending'
                       check (status in ('pending', 'approved', 'rejected')),
    created_at         timestamptz not null default now(),
    resolved_at        timestamptz
);

create index if not exists idx_media_files_project on media_files(project_id);
create index if not exists idx_scenes_media_file on scenes(media_file_id);
create index if not exists idx_shots_scene on shots(scene_id);
create index if not exists idx_transcript_media_file on transcript_segments(media_file_id);
