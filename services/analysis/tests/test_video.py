"""Video normalisation: a file already in proxy form is copied, everything else is re-encoded."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from batiq_analysis.video import NormalizeOptions, _bin, ffmpeg_available, normalize

pytestmark = pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg not installed")


def _make(path: Path, *args: str, size: str = "320x240", seconds: float = 1.0) -> Path:
    subprocess.run(
        [_bin("ffmpeg"), "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=duration={seconds}:size={size}:rate=30",
         "-f", "lavfi", "-i", f"sine=duration={seconds}", *args, str(path)],
        check=True,
    )
    return path


def _framemd5(path: Path) -> list[str]:
    out = subprocess.run([_bin("ffmpeg"), "-v", "error", "-i", str(path), "-map", "0:v:0", "-f", "framemd5", "-"], capture_output=True, check=True)
    return [ln.rsplit(",", 1)[-1].strip() for ln in out.stdout.decode().splitlines() if ln and not ln.startswith("#")]


def _probe(path: Path) -> dict:
    out = subprocess.run([_bin("ffprobe"), "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)], capture_output=True, check=True)
    return json.loads(out.stdout)


def test_proxy_form_file_is_copied_frame_for_frame(tmp_path: Path) -> None:
    src = _make(tmp_path / "in.mp4", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-metadata", "location=+51.5074-000.1278/")
    dst = tmp_path / "out.mp4"
    info = normalize(str(src), str(dst))
    assert _framemd5(dst) == _framemd5(src)  # same decoded frames: no generation loss
    meta = _probe(dst)
    assert [s["codec_type"] for s in meta["streams"]] == ["video"]  # audio dropped
    assert "location" not in (meta["format"].get("tags") or {})  # location stripped
    assert info.codec == "h264" and info.width == 320


def test_trim_still_reencodes(tmp_path: Path) -> None:
    src = _make(tmp_path / "in.mp4", "-c:v", "libx264", "-pix_fmt", "yuv420p", seconds=2.0)
    dst = tmp_path / "out.mp4"
    info = normalize(str(src), str(dst), NormalizeOptions(trim_start_ms=500, trim_end_ms=1500))
    assert abs(info.duration_ms - 1000) < 80
    assert len(_framemd5(dst)) < len(_framemd5(src))


def test_other_codecs_and_large_frames_are_reencoded(tmp_path: Path) -> None:
    webm = _make(tmp_path / "in.webm", "-c:v", "libvpx-vp9", "-b:v", "200k", "-c:a", "libopus")
    out1 = tmp_path / "a.mp4"
    assert normalize(str(webm), str(out1)).codec == "h264"
    big = _make(tmp_path / "big.mp4", "-c:v", "libx264", "-pix_fmt", "yuv420p", size="1920x1080")
    out2 = tmp_path / "b.mp4"
    info = normalize(str(big), str(out2))
    assert (info.width, info.height) == (1280, 720)
    assert _framemd5(out2) != _framemd5(big)


def test_copy_can_be_turned_off(tmp_path: Path) -> None:
    src = _make(tmp_path / "in.mp4", "-c:v", "libx264", "-pix_fmt", "yuv420p")
    dst = tmp_path / "out.mp4"
    normalize(str(src), str(dst), NormalizeOptions(allow_copy=False))
    assert _framemd5(dst) != _framemd5(src)
