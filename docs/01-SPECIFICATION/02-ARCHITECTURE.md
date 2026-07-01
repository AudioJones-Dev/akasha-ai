# Architecture

## High-Level Flow
Raw video → ingest → metadata extraction → scene detection → thumbnails → transcription → visual analysis → scoring → knowledge records → folder/name recommendations → shot list/story sequence.

## Proposed Stack
- Frontend: Next.js, TypeScript, Tailwind, shadcn/ui
- API: FastAPI or Next.js API routes for control plane
- Worker: Python worker with FFmpeg, PySceneDetect, OpenCV
- Queue: Redis + BullMQ, Celery, or Temporal
- Storage: Cloudflare R2 or Supabase Storage
- Database: Supabase Postgres + pgvector
- AI: Whisper/Deepgram, Twelve Labs/Gemini/OpenAI vision, LLM reasoning layer
