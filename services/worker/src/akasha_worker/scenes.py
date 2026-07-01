"""Scene detection via PySceneDetect (content detector)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DETECTOR_NAME = "pyscenedetect:content"
DEFAULT_THRESHOLD = 27.0


@dataclass
class SceneSpan:
    scene_index: int
    start_s: float
    end_s: float
    start_frame: int
    end_frame: int


def detect_scenes(path: Path, threshold: float = DEFAULT_THRESHOLD) -> list[SceneSpan]:
    """Detect scene boundaries. Read-only: the video is only decoded.

    Returns at least one span covering the whole file when no cuts are found.
    """
    # Imported lazily so metadata-only workflows and tests don't need scenedetect.
    from scenedetect import ContentDetector, SceneManager, open_video

    video = open_video(str(path))
    manager = SceneManager()
    manager.add_detector(ContentDetector(threshold=threshold))
    manager.detect_scenes(video)
    scene_list = manager.get_scene_list()

    if not scene_list:
        duration = video.duration
        return [
            SceneSpan(
                scene_index=0,
                start_s=0.0,
                end_s=duration.get_seconds() if duration else 0.0,
                start_frame=0,
                end_frame=duration.get_frames() if duration else 0,
            )
        ]

    return [
        SceneSpan(
            scene_index=i,
            start_s=start.get_seconds(),
            end_s=end.get_seconds(),
            start_frame=start.get_frames(),
            end_frame=end.get_frames(),
        )
        for i, (start, end) in enumerate(scene_list)
    ]
