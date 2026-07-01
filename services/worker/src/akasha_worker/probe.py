"""FFmpeg (ffprobe) metadata extraction."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ProbeError(RuntimeError):
    pass


@dataclass
class MediaInfo:
    container: str | None
    duration_s: float | None
    size_bytes: int | None
    bit_rate: int | None
    width: int | None
    height: int | None
    fps: float | None
    video_codec: str | None
    audio_codec: str | None
    audio_channels: int | None
    audio_sample_rate: int | None
    raw: dict[str, Any]


def _parse_rate(rate: str | None) -> float | None:
    """Parse an ffprobe frame rate like '30000/1001' or '25'."""
    if not rate:
        return None
    try:
        if "/" in rate:
            num, den = rate.split("/", 1)
            if float(den) == 0:
                return None
            return float(num) / float(den)
        return float(rate)
    except (ValueError, ZeroDivisionError):
        return None


def parse_probe(data: dict[str, Any]) -> MediaInfo:
    """Build a MediaInfo from raw ffprobe JSON (format + streams)."""
    fmt = data.get("format", {})
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})

    def _int(value: Any) -> int | None:
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    def _float(value: Any) -> float | None:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    return MediaInfo(
        container=fmt.get("format_name"),
        duration_s=_float(fmt.get("duration")) or _float(video.get("duration")),
        size_bytes=_int(fmt.get("size")),
        bit_rate=_int(fmt.get("bit_rate")),
        width=_int(video.get("width")),
        height=_int(video.get("height")),
        fps=_parse_rate(video.get("avg_frame_rate")) or _parse_rate(video.get("r_frame_rate")),
        video_codec=video.get("codec_name"),
        audio_codec=audio.get("codec_name"),
        audio_channels=_int(audio.get("channels")),
        audio_sample_rate=_int(audio.get("sample_rate")),
        raw=data,
    )


def probe_file(path: Path) -> MediaInfo:
    """Run ffprobe on a media file. Read-only: ffprobe never writes."""
    if shutil.which("ffprobe") is None:
        raise ProbeError("ffprobe not found on PATH — install FFmpeg")
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise ProbeError(f"ffprobe failed for {path}: {result.stderr.strip()}")
    return parse_probe(json.loads(result.stdout))
