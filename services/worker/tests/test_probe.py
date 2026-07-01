import json
from pathlib import Path

from akasha_worker.probe import _parse_rate, parse_probe

FIXTURE = Path(__file__).parent / "fixtures" / "ffprobe_sample.json"


def test_parse_probe_extracts_core_fields():
    info = parse_probe(json.loads(FIXTURE.read_text()))

    assert info.container == "mov,mp4,m4a,3gp,3g2,mj2"
    assert info.duration_s == 12.5125
    assert info.size_bytes == 18874368
    assert info.bit_rate == 12068102
    assert info.width == 1920
    assert info.height == 1080
    assert abs(info.fps - 29.97) < 0.01
    assert info.video_codec == "h264"
    assert info.audio_codec == "aac"
    assert info.audio_channels == 2
    assert info.audio_sample_rate == 48000
    assert info.raw["format"]["filename"] == "sample_interview_a.mp4"


def test_parse_probe_handles_audio_only_input():
    info = parse_probe(
        {
            "streams": [{"codec_type": "audio", "codec_name": "mp3", "channels": 1}],
            "format": {"format_name": "mp3", "duration": "3.0"},
        }
    )
    assert info.width is None
    assert info.video_codec is None
    assert info.audio_codec == "mp3"
    assert info.duration_s == 3.0


def test_parse_probe_handles_empty_input():
    info = parse_probe({})
    assert info.duration_s is None
    assert info.fps is None


def test_parse_rate():
    assert _parse_rate("25") == 25.0
    assert abs(_parse_rate("30000/1001") - 29.97) < 0.01
    assert _parse_rate("0/0") is None
    assert _parse_rate(None) is None
    assert _parse_rate("garbage") is None
