"""End-to-end orchestration.

    Upload → validate/decode → sample frames with timestamps → pose landmarks
           → athlete selection + label repair + camera-motion compensation
           → temporal smoothing/velocity → phase detection → geometry/metrics
           → quality gate → (feedback, done by the API) → persist → playback

The work is split into two stages so user corrections are cheap:

* :func:`run_pose_stage` — expensive (model inference). Produces a
  :class:`PoseSeries` that the API stores as an artifact.
* :func:`run_analysis_stage` — fast and deterministic. Re-run whenever the
  user corrects an event marker; no video decoding or model calls.
"""

from __future__ import annotations

import time
import warnings
from collections.abc import Callable
from dataclasses import dataclass, field

import cv2
import numpy as np

from . import ANALYSIS_VERSION
from . import landmarks as L
from .camera_motion import CameraMotionEstimator, summarize_motion
from .errors import AnalysisError
from .kinematics import build_kinematics
from .metrics import MetricContext, compute_batting_metrics
from .phases import detect_batting_phases
from .pose import PoseEstimator, create_estimator
from .pose.base import RawFramePoses
from .quality import assess_quality
from .tracking import assemble, build_tracks, ground_band_px, person_boxes_px, repair_left_right, select_athlete
from .types import AnalysisResult, AnalysisWarning, Event, PoseSeries, VideoInfo
from .video import iter_frames, probe

ProgressFn = Callable[[str, float], None]
"""``progress(stage, fraction)`` where stage ∈ {pose_tracking, phase_detection, metric_calculation}."""

ACTION_LIMITS = {
    # (min_ms, max_ms, recommended_min_ms, recommended_max_ms)
    "batting": (1000.0, 12000.0, 2000.0, 6000.0),
}
MIN_FPS = 15.0


@dataclass
class AnalysisPreferences:
    batting_hand: str | None = None  # "right" | "left"-handed batter
    height_cm: float | None = None


@dataclass
class PoseStageResult:
    series: PoseSeries
    video: VideoInfo
    selection_confidence: float
    competing_tracks: int
    timings_ms: dict[str, float] = field(default_factory=dict)
    # median height of the chosen person as a share of the frame height
    athlete_height: float = 1.0
    # True when the poses come from the zoomed pass (see ``run_pose_stage``)
    zoomed: bool = False

    def meta(self) -> dict:
        return {
            "selection_confidence": self.selection_confidence,
            "competing_tracks": self.competing_tracks,
            "timings_ms": self.timings_ms,
            "label_swaps": self.series.label_swaps,
            "athlete_height": round(self.athlete_height, 4),
            "zoomed": self.zoomed,
        }


def validate_clip(info: VideoInfo, action: str) -> list[AnalysisWarning]:
    """Duration / frame-rate checks for the (already trimmed) analysis clip."""
    lo, hi, rlo, rhi = ACTION_LIMITS[action]
    secs = info.duration_ms / 1000.0
    if info.duration_ms < lo:
        raise AnalysisError("VIDEO_TOO_SHORT", f"The clip is {secs:.1f} s long; at least {lo / 1000:.1f} s is needed for {action}.", duration_ms=info.duration_ms, min_ms=lo)
    if info.duration_ms > hi:
        raise AnalysisError("VIDEO_TOO_LONG", f"The selected clip is {secs:.1f} s; the maximum for {action} is {hi / 1000:.0f} s. Trim it to one shot.", duration_ms=info.duration_ms, max_ms=hi)
    if info.fps and info.fps < MIN_FPS:
        raise AnalysisError("LOW_FRAME_RATE", f"The clip is {info.fps:.0f} fps; at least {MIN_FPS:.0f} fps is required.", fps=info.fps)
    out = []
    if not (rlo <= info.duration_ms <= rhi):
        out.append(AnalysisWarning("DURATION_OUTSIDE_RECOMMENDED", "info", f"Clip is {secs:.1f} s; {rlo / 1000:.0f}–{rhi / 1000:.0f} s is recommended for {action}."))
    return out


@dataclass
class RawPoseRun:
    """Everything the model produced for one clip, before the athlete is chosen.

    Kept separate from :class:`PoseStageResult` so athlete selection and the time-base
    checks can be re-run (and tested) without decoding video or calling the model.
    """

    frames: list[RawFramePoses]
    cam: list[np.ndarray]
    cam_ok: list[bool]
    width: int
    height: int
    video: VideoInfo
    model_name: str = "unknown"
    model_version: str = "unknown"
    pose_ms: float = 0.0


def run_pose_model(
    video_path: str,
    action: str,
    progress: ProgressFn | None = None,
    estimator: PoseEstimator | None = None,
    max_fps: float = 120.0,
    max_frames: int = 1500,
) -> RawPoseRun:
    """Decode the (normalised) clip and run pose estimation and camera-motion tracking."""
    t0 = time.perf_counter()
    info = probe(video_path)
    validate_clip(info, action)
    expected = max(1, int(min(info.frame_count or 1, info.duration_ms / 1000.0 * min(max_fps, info.fps or max_fps))))
    own = estimator is None
    est = estimator or create_estimator()
    frames: list[RawFramePoses] = []
    cam_list: list[np.ndarray] = []
    cam_ok: list[bool] = []
    width = height = None
    motion: CameraMotionEstimator | None = None
    try:
        for fr in iter_frames(video_path, max_fps=max_fps, max_frames=max_frames):
            h, w = fr.bgr.shape[:2]
            if width is None:
                width, height = w, h
                motion = CameraMotionEstimator(w, h)
            rgb = cv2.cvtColor(fr.bgr, cv2.COLOR_BGR2RGB)
            poses = est.process(rgb, fr.t_ms, fr.index)
            frames.append(poses)
            step = motion.update(fr.bgr, person_boxes_px(poses, w, h), ground_band_px(poses, w, h))  # type: ignore[union-attr]
            cam_list.append(step.transform)
            cam_ok.append(step.ok)
            if progress and len(frames) % 5 == 0:
                progress("pose_tracking", min(0.99, len(frames) / expected))
    finally:
        if own:
            est.close()
    if not frames or width is None:
        raise AnalysisError("DECODE_FAILED", "No frames could be decoded from the clip.")
    return RawPoseRun(
        frames=frames,
        cam=cam_list,
        cam_ok=cam_ok,
        width=int(width),
        height=int(height),  # type: ignore[arg-type]
        video=info,
        model_name=getattr(est, "name", "unknown"),
        model_version=getattr(est, "version", "unknown"),
        pose_ms=round((time.perf_counter() - t0) * 1000, 1),
    )


# Below this median body height (share of the frame) a missed swing is worth a zoomed pass.
SMALL_ATHLETE = 0.35
# Person errors a zoomed pass can resolve: nobody found, or no clear choice between people.
ZOOM_ERRORS = frozenset({"NO_PERSON_DETECTED", "MULTIPLE_PEOPLE"})
ZOOM_NOTE = (
    "The batter is small in the frame, so the pose was read from zoomed sections of each frame. "
    "Filming closer gives a steadier read of the hips and shoulders."
)


def _scaled(progress: ProgressFn | None, lo: float, hi: float) -> ProgressFn | None:
    if progress is None:
        return None
    return lambda stage, f: progress(stage, lo + (hi - lo) * f)


def _try_build(raw: RawPoseRun, action: str) -> tuple[PoseStageResult | None, AnalysisError | None]:
    try:
        return build_pose_stage(raw, action), None
    except AnalysisError as exc:
        if exc.code not in ZOOM_ERRORS:
            raise
        return None, exc


def finds_swing(pose: PoseStageResult) -> bool:
    """Whether the phase detector finds a batting swing in this pose series (cheap: no model calls)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        det = detect_batting_phases(build_kinematics(pose.series))
    top, imp = det.events.get("downswing"), det.events.get("impact")
    return any(e is not None and e.status != "unavailable" for e in (top, imp))


def needs_zoom(pose: PoseStageResult | None, err: AnalysisError | None) -> bool:
    """A zoomed pass may help when nobody (or nobody clear) was found, or a small person was
    found but no swing. A clip whose swing was found is never re-run."""
    if pose is None:
        return err is not None and err.code in ZOOM_ERRORS
    return pose.athlete_height < SMALL_ATHLETE and not finds_swing(pose)


def run_pose_stage(
    video_path: str,
    action: str,
    progress: ProgressFn | None = None,
    estimator: PoseEstimator | None = None,
    max_fps: float = 120.0,
    max_frames: int = 1500,
    zoom_estimator: Callable[[], PoseEstimator] | None = None,
) -> PoseStageResult:
    """Decode the (normalised) clip, run pose estimation and camera-motion tracking.

    A batter filmed from the boundary can be too small for the pose model to find on the whole
    frame. When the first pass finds nobody, or a small person but no swing, a second pass
    runs the model on zoomed tiles of each frame too (:mod:`.pose.tiled`) and is used if it
    finds a swing; otherwise the first pass stands. ``zoom_estimator`` makes that second
    estimator. It defaults to the zoomed MediaPipe model when no ``estimator`` is given; with
    a custom ``estimator`` and no ``zoom_estimator`` there is no second pass.
    """
    if zoom_estimator is None and estimator is None:
        zoom_estimator = lambda: create_estimator(zoom=True)  # noqa: E731
    raw = run_pose_model(video_path, action, _scaled(progress, 0.0, 0.55) if zoom_estimator else progress, estimator, max_fps, max_frames)
    pose, err = _try_build(raw, action)
    if zoom_estimator is not None and needs_zoom(pose, err):
        zest = zoom_estimator()
        try:
            zraw = run_pose_model(video_path, action, _scaled(progress, 0.55, 1.0), zest, max_fps, max_frames)
        finally:
            zest.close()
        zpose, _ = _try_build(zraw, action)
        if zpose is not None and finds_swing(zpose):
            zpose.zoomed = True
            zpose.timings_ms = {**zpose.timings_ms, "pose_ms": round(raw.pose_ms + zraw.pose_ms, 1), "zoom_pose_ms": zraw.pose_ms}
            pose, err = zpose, None
    if pose is None:
        raise err  # type: ignore[misc]
    if progress:
        progress("pose_tracking", 1.0)
    return pose


def build_pose_stage(raw: RawPoseRun, action: str) -> PoseStageResult:
    """Choose the athlete among the detected people and assemble their pose series."""
    t_track = time.perf_counter()
    frames, width, height = raw.frames, raw.width, raw.height
    tracks = build_tracks(frames, width, height)
    sel = select_athlete(frames, tracks, width, height, action)
    xy, vis, world, detected = assemble(frames, sel.track)
    n_people = np.array([len(f.people) for f in frames], dtype=int)
    if detected.mean() < 0.25 if detected.size else True:
        raise AnalysisError("NO_PERSON_DETECTED", detected_fraction=float(detected.mean()) if detected.size else 0.0)
    if sel.competing_tracks > 0 and sel.confidence < 0.2:
        raise AnalysisError("MULTIPLE_PEOPLE", selection_confidence=round(sel.confidence, 2))

    # Body-height estimate in normalised units for the label-repair cost scale.
    aspect = width / float(height)
    hh = []
    for k in np.flatnonzero(detected):
        ys = xy[k, :, 1][vis[k] > 0.4]
        if ys.size >= 8:
            hh.append(np.ptp(ys))
    bh_norm = float(np.median(hh)) if hh else 0.5
    xy, vis, world, swaps = repair_left_right(xy, vis, world, detected, aspect, bh_norm)

    series = PoseSeries(
        t_ms=np.array([f.t_ms for f in frames], dtype=float),
        frame_index=np.array([f.frame_index for f in frames], dtype=int),
        xy=xy,
        vis=vis,
        world=world,
        detected=detected,
        n_people=n_people,
        cam=np.array(raw.cam, dtype=float),
        cam_ok=np.array(raw.cam_ok, dtype=bool),
        width=int(width),
        height=int(height),
        model_name=raw.model_name,
        model_version=raw.model_version,
        label_swaps=swaps,
    )
    timings = {"pose_ms": raw.pose_ms, "tracking_ms": round((time.perf_counter() - t_track) * 1000, 1)}
    return PoseStageResult(
        series=series,
        video=raw.video,
        selection_confidence=sel.confidence,
        competing_tracks=sel.competing_tracks,
        timings_ms=timings,
        athlete_height=bh_norm if hh else 0.0,
    )


def _apply_overrides(events: dict[str, Event], overrides: dict[str, float] | None, dt_ms: float) -> dict[str, Event]:
    if not overrides:
        return events
    out = dict(events)
    for etype, t in overrides.items():
        if t is None or etype not in out:
            continue
        auto = out[etype]
        half = max(dt_ms / 2.0, 8.0)
        window = (float(t) - half, float(t) + half)
        if auto.is_window and auto.window_ms is not None:
            # keep the window length, re-centre the representative marker
            window = auto.window_ms
        out[etype] = Event(
            type=etype,
            label=auto.label,
            status="detected",
            t_ms=float(t),
            window_ms=window,
            confidence=0.9,
            source="user_corrected",
            method="Set by the user on the timeline.",
            reason=None,
            evidence={**auto.evidence},
            is_window=auto.is_window,
            automatic_t_ms=auto.t_ms,
            automatic_confidence=auto.confidence,
        )
    return out


def run_analysis_stage(
    pose: PoseStageResult,
    action: str,
    prefs: AnalysisPreferences | None = None,
    event_overrides: dict[str, float] | None = None,
    progress: ProgressFn | None = None,
) -> AnalysisResult:
    """Deterministic analysis on stored pose data (no model calls, no video I/O)."""
    prefs = prefs or AnalysisPreferences()
    t0 = time.perf_counter()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        kin = build_kinematics(pose.series)
        cam_label, cam_score, _cam_stats = summarize_motion(pose.series.cam, pose.series.cam_ok, pose.series.width, pose.series.height)
        if progress:
            progress("phase_detection", 0.3)
        base_warnings = validate_clip(pose.video, action)

        if action != "batting":
            raise ValueError(f"unsupported action: {action}")
        det = detect_batting_phases(kin, prefs.batting_hand)
        det.events = _apply_overrides(det.events, event_overrides, kin.dt_ms)
        lead = det.front_side or (L.other_side(det.batting_side) if det.batting_side else None)
        roles = det.roles
        roles.lead_side = lead
        if progress:
            progress("phase_detection", 1.0)
        events = det.events

        quality = assess_quality(
            kin,
            pose.video,
            action,
            events,
            lead,
            cam_label,
            cam_score,
            pose.selection_confidence,
            pose.competing_tracks,
            pose.series.label_swaps,
            pose.series.n,
        )
        if quality.visibility < 0.3:
            raise AnalysisError("LOW_VISIBILITY", visibility=quality.visibility)

        ctx = MetricContext(
            view=quality.view_suitability,
            selection=pose.selection_confidence if pose.competing_tracks else 1.0,
            camera_score=cam_score,
            user_height_cm=prefs.height_cm,
            view_label=quality.view_label,
        )
        if progress:
            progress("metric_calculation", 0.4)
        metrics, series, notes = compute_batting_metrics(kin, det, ctx)
        if progress:
            progress("metric_calculation", 1.0)

    if pose.zoomed:
        quality.warnings.append(AnalysisWarning("ZOOMED_POSE", "info", ZOOM_NOTE))
    all_warnings = list(base_warnings) + list(quality.warnings)
    if det.timing_issue and not event_overrides:
        detail = {k: v for k, v in det.timing_issue.items() if k != "message"}
        all_warnings.append(AnalysisWarning("IMPLAUSIBLE_TIMING", "critical", det.timing_issue["message"], detail))
    for n in list(roles.notes) + notes:
        all_warnings.append(AnalysisWarning("ANALYSIS_NOTE", "info", n))
    order = {"setup": 0, "downswing": 1, "ffc": 2, "impact": 3, "follow_through": 4}
    ev_list = sorted(events.values(), key=lambda e: order.get(e.type, 9))
    return AnalysisResult(
        analysis_version=ANALYSIS_VERSION,
        action_type=action,  # type: ignore[arg-type]
        video=pose.video,
        quality=quality,
        roles=roles,
        events=ev_list,
        metrics=metrics,
        series=series,
        warnings=all_warnings,
        timings_ms={**pose.timings_ms, "analysis_ms": round((time.perf_counter() - t0) * 1000, 1)},
    )


def landmarks_payload(series: PoseSeries, decimals: int = 4) -> dict:
    """Compact per-frame landmark payload for the client overlay.

    ``frames[i] = [t_ms, detected, [[x, y, vis] * 33]]`` with x/y normalised to
    the playback frame; ``smoothed`` holds lightly smoothed x/y (display only) and
    is clearly separated from raw estimates.
    """
    from .signal import SmoothingConfig, default_sigma_ms, smooth_landmark_series

    t = series.t_ms
    xy = series.xy.copy()
    xy[series.vis < 0.15] = np.nan
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        sm = smooth_landmark_series(xy, t, SmoothingConfig(sigma_ms=default_sigma_ms(t, 0.6, 6.0), max_gap_ms=120.0), weights=np.clip(series.vis, 0.05, 1))
    frames = []
    for k in range(series.n):
        if not series.detected[k]:
            frames.append([round(float(t[k]), 2), 0, None, None])
            continue
        raw = [[_r(series.xy[k, i, 0], decimals), _r(series.xy[k, i, 1], decimals), _r(series.vis[k, i], 2)] for i in range(L.N_LANDMARKS)]
        smooth = [[_r(sm[k, i, 0], decimals), _r(sm[k, i, 1], decimals)] for i in range(L.N_LANDMARKS)]
        frames.append([round(float(t[k]), 2), 1, raw, smooth])
    return {
        "format": "batiq.landmarks.v1",
        "coordinate_space": "normalized_image_xy_y_down",
        "width": series.width,
        "height": series.height,
        "landmark_names": list(L.NAMES),
        "skeleton_edges": [list(e) for e in L.SKELETON_EDGES],
        "model": {"name": series.model_name, "version": series.model_version},
        "smoothing": "Gaussian-weighted local linear regression, sigma = 0.6 × median frame interval (display only)",
        "frame_fields": ["t_ms", "detected", "raw[x,y,visibility]", "smoothed[x,y]"],
        "frames": frames,
    }


def _r(v: float, d: int) -> float | None:
    return round(float(v), d) if np.isfinite(v) else None


def analyze_file(video_path: str, action: str, prefs: AnalysisPreferences | None = None, progress: ProgressFn | None = None) -> tuple[AnalysisResult, PoseStageResult]:
    """Convenience wrapper used by the CLI and evaluation scripts."""
    pose = run_pose_stage(video_path, action, progress=progress)
    return run_analysis_stage(pose, action, prefs, progress=progress), pose
