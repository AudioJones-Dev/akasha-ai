"""Thumbnail extraction via ffmpeg. Reads the source, writes only to derived_dir."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .scenes import SceneSpan


class ThumbnailError(RuntimeError):
    pass


def extract_scene_thumbnail(
    source: Path, scene: SceneSpan, derived_dir: Path
) -> Path:
    """Grab one frame at the scene midpoint into derived_dir.

    The source file is opened read-only by ffmpeg; output never lands next to
    the original media.
    """
    if shutil.which("ffmpeg") is None:
        raise ThumbnailError("ffmpeg not found on PATH — install FFmpeg")

    derived_dir.mkdir(parents=True, exist_ok=True)
    midpoint = scene.start_s + (scene.end_s - scene.start_s) / 2
    out_path = derived_dir / f"scene_{scene.scene_index:04d}.jpg"

    result = subprocess.run(
        [
            "ffmpeg",
            "-v", "error",
            "-y",
            "-ss", f"{midpoint:.3f}",
            "-i", str(source),
            "-frames:v", "1",
            "-q:v", "2",
            str(out_path),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not out_path.exists():
        raise ThumbnailError(
            f"thumbnail failed for {source} scene {scene.scene_index}: "
            f"{result.stderr.strip()}"
        )
    return out_path
