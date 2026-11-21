"""Video probing, normalisation and frame iteration.

Design: every upload is turned once into a *playback proxy* (H.264 MP4,
orientation applied, audio and container metadata stripped, original frame
timing preserved). The same proxy is used for pose analysis **and** browser
playback, so landmark timestamps and ``video.currentTime`` share one clock.

A file that is already in the proxy's form (H.264 yuv420p in MP4/MOV, upright, no larger
than the size cap, starting within 0.2 s of zero, no trim asked for) is copied into a new container instead
of being encoded again. Re-encoding costs quality every time, and on a batter who is small in
the frame one extra encode can be enough to move a key moment.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass

import cv2
import numpy as np

from .errors import AnalysisError
from .types import VideoInfo

SUPPORTED_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".ogv", ".mkv"}
"""Container extensions accepted for upload (MP4/MOV are the documented formats;
others are accepted when FFmpeg can decode them)."""


def _bin(name: str) -> str:
    env = os.environ.get(f"BATIQ_{name.upper()}_BIN")
    if env:
        return env
    found = shutil.which(name)
    if found:
        return found
    try:  # optional fallback bundled with imageio-ffmpeg
        import imageio_ffmpeg  # type: ignore

        if name == "ffmpeg":
            return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # pragma: no cover - optional dependency
        pass
    raise AnalysisError("ANALYSIS_FAILED", f"{name} is not installed on the analysis server")


def ffmpeg_available() -> bool:
    try:
        _bin("ffmpeg")
        _bin("ffprobe")
        return True
    except AnalysisError:
        return False


def _parse_rate(rate: str | None) -> float | None:
    if not rate or rate in ("0/0", "N/A"):
        return None
    try:
        if "/" in rate:
            num, den = rate.split("/")
            den_f = float(den)
            return float(num) / den_f if den_f else None
        return float(rate)
    except ValueError:
        return None


def probe(path: str) -> VideoInfo:
    """Inspect a media file with ffprobe. Raises ``AnalysisError`` when unusable."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        raise AnalysisError("EMPTY_FILE")
    cmd = [
        _bin("ffprobe"),
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_streams",
        "-show_format",
        path,
    ]
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=30, check=False)
    except subprocess.TimeoutExpired as exc:
        raise AnalysisError("DECODE_FAILED", "Timed out reading the video") from exc
    if out.returncode != 0:
        raise AnalysisError("DECODE_FAILED")
    try:
        data = json.loads(out.stdout.decode("utf-8", "replace"))
    except json.JSONDecodeError as exc:
        raise AnalysisError("DECODE_FAILED") from exc

    streams = data.get("streams", [])
    vstreams = [s for s in streams if s.get("codec_type") == "video" and s.get("disposition", {}).get("attached_pic", 0) == 0]
    if not vstreams:
        raise AnalysisError("UNSUPPORTED_FORMAT", "No video track was found in the file.")
    v = vstreams[0]
    fmt = data.get("format", {})

    rotation = 0
    tags = v.get("tags", {}) or {}
    if "rotate" in tags:
        try:
            rotation = int(float(tags["rotate"]))
        except ValueError:
            rotation = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            try:
                rotation = int(round(float(sd["rotation"])))
            except (TypeError, ValueError):
                pass
    rotation = rotation % 360

    width, height = int(v.get("width") or 0), int(v.get("height") or 0)
    if rotation in (90, 270):
        width, height = height, width
    fps = _parse_rate(v.get("avg_frame_rate")) or _parse_rate(v.get("r_frame_rate")) or 0.0
    duration = None
    for cand in (v.get("duration"), fmt.get("duration")):
        try:
            if cand is not None:
                duration = float(cand)
                break
        except ValueError:
            continue
    frames = v.get("nb_frames")
    try:
        frame_count = int(frames) if frames is not None else 0
    except ValueError:
        frame_count = 0
    if duration is None and frame_count and fps:
        duration = frame_count / fps
    if not duration or width <= 0 or height <= 0:
        raise AnalysisError("DECODE_FAILED", "The video has no readable frames or duration.")
    if not frame_count and fps:
        frame_count = int(round(duration * fps))
    return VideoInfo(
        width=width,
        height=height,
        fps=float(fps),
        duration_ms=float(duration) * 1000.0,
        frame_count=frame_count,
        codec=v.get("codec_name"),
        rotation=rotation,
        source_format=fmt.get("format_name"),
        has_audio=any(s.get("codec_type") == "audio" for s in streams),
    )


@dataclass
class NormalizeOptions:
    trim_start_ms: float | None = None
    trim_end_ms: float | None = None
    max_long_side: int = 1280
    crf: int = 22
    preset: str = "veryfast"
    allow_copy: bool = True  # copy the video track instead of re-encoding when it already fits


def _copy_ok(src: str, o: NormalizeOptions) -> bool:
    """True when ``src`` is already a proxy-form video, so its track can be copied unchanged."""
    if not o.allow_copy or (o.trim_start_ms or 0) > 0 or o.trim_end_ms is not None:
        return False
    cmd = [_bin("ffprobe"), "-v", "error", "-print_format", "json", "-show_streams", "-show_format", src]
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=30, check=False)
        data = json.loads(out.stdout.decode("utf-8", "replace")) if out.returncode == 0 else {}
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        return False
    vs = [st for st in data.get("streams", []) if st.get("codec_type") == "video" and not st.get("disposition", {}).get("attached_pic", 0)]
    if len(vs) != 1:
        return False
    v = vs[0]
    fmt = (data.get("format", {}) or {}).get("format_name", "")
    try:
        start = float(v.get("start_time") or 0.0)
    except ValueError:
        return False
    try:
        rotated = "rotate" in (v.get("tags") or {}) or any(float(sd.get("rotation") or 0) % 360 for sd in v.get("side_data_list") or [])
    except (TypeError, ValueError):
        return False
    containers = set(fmt.split(","))
    return (
        v.get("codec_name") == "h264"
        and v.get("pix_fmt") == "yuv420p"
        and bool(containers & {"mp4", "mov"})
        and not rotated
        and 0.0 <= start <= 0.2  # an encoder's frame delay, as in a proxy BatIQ made itself
        and 0 < max(int(v.get("width") or 0), int(v.get("height") or 0)) <= o.max_long_side
    )


def normalize(src: str, dst: str, opts: NormalizeOptions | None = None) -> VideoInfo:
    """Transcode ``src`` to an H.264 playback/analysis proxy at ``dst``.

    * orientation metadata is applied to the pixels (FFmpeg autorotate)
    * audio and all container metadata (incl. GPS/location tags) are removed
    * frame timing is passed through (no frame-rate conversion)
    * optional accurate trim; output timestamps restart at 0
    * a file already in this form is copied, not re-encoded (see the module docstring)
    """
    o = opts or NormalizeOptions()
    if _copy_ok(src, o):
        copy = [_bin("ffmpeg"), "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-an", "-sn", "-dn", "-map_metadata", "-1",
                "-map_chapters", "-1", "-c:v", "copy", "-movflags", "+faststart", "-avoid_negative_ts", "make_zero", dst]
        out = subprocess.run(copy, capture_output=True, timeout=120, check=False)
        if out.returncode == 0 and os.path.exists(dst) and os.path.getsize(dst) > 0:
            return probe(dst)
    scale = (
        f"scale='if(gte(iw,ih),min({o.max_long_side},iw),-2)':'if(gte(iw,ih),-2,min({o.max_long_side},ih))'"
        ":flags=bicubic,format=yuv420p"
    )
    cmd = [_bin("ffmpeg"), "-v", "error", "-y"]
    cmd += ["-i", src]
    if o.trim_start_ms is not None and o.trim_start_ms > 0:
        cmd += ["-ss", f"{o.trim_start_ms / 1000.0:.3f}"]
    if o.trim_end_ms is not None:
        start = o.trim_start_ms or 0.0
        cmd += ["-t", f"{max(0.0, (o.trim_end_ms - start)) / 1000.0:.3f}"]
    cmd += [
        "-map",
        "0:v:0",
        "-an",
        "-sn",
        "-dn",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-vf",
        scale,
        "-fps_mode",
        "passthrough",
        "-c:v",
        "libx264",
        "-preset",
        o.preset,
        "-crf",
        str(o.crf),
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-avoid_negative_ts",
        "make_zero",
        dst,
    ]
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=300, check=False)
    except subprocess.TimeoutExpired as exc:
        raise AnalysisError("DECODE_FAILED", "Timed out converting the video") from exc
    if out.returncode != 0 or not os.path.exists(dst) or os.path.getsize(dst) == 0:
        raise AnalysisError("DECODE_FAILED", detail_stderr=out.stderr.decode("utf-8", "replace")[-400:])
    return probe(dst)


def extract_frame(path: str, t_ms: float, dst: str, width: int = 480) -> bool:
    """Write a JPEG still at ``t_ms`` (used for history thumbnails)."""
    cmd = [
        _bin("ffmpeg"),
        "-v",
        "error",
        "-y",
        "-ss",
        f"{max(0.0, t_ms) / 1000.0:.3f}",
        "-i",
        path,
        "-frames:v",
        "1",
        "-vf",
        f"scale={width}:-2",
        "-q:v",
        "4",
        dst,
    ]
    out = subprocess.run(cmd, capture_output=True, timeout=60, check=False)
    return out.returncode == 0 and os.path.exists(dst)


@dataclass
class DecodedFrame:
    index: int
    t_ms: float
    bgr: np.ndarray


def iter_frames(path: str, max_fps: float = 120.0, max_frames: int = 1500) -> Iterator[DecodedFrame]:
    """Decode frames with their presentation timestamps.

    Frames are subsampled to at most ``max_fps`` by timestamp (not index) so
    variable-frame-rate clips stay evenly covered. Timestamps are forced to be
    strictly increasing; duplicates (rare container quirks) are dropped.
    """
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise AnalysisError("DECODE_FAILED")
    min_dt = 1000.0 / max_fps if max_fps > 0 else 0.0
    last_kept = -math.inf
    last_t = -math.inf
    idx = -1
    kept = 0
    nominal_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            idx += 1
            t = cap.get(cv2.CAP_PROP_POS_MSEC)
            if not math.isfinite(t) or t <= last_t:
                # Fallback to nominal timing when the container reports nothing useful.
                t = (idx * 1000.0 / nominal_fps) if last_t == -math.inf else last_t + 1000.0 / nominal_fps
            last_t = t
            if t - last_kept + 1e-6 < min_dt:
                continue
            last_kept = t
            kept += 1
            yield DecodedFrame(index=idx, t_ms=float(t), bgr=frame)
            if kept >= max_frames:
                break
    finally:
        cap.release()
