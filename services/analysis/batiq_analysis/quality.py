"""Capture-quality and camera-view assessment.

Any camera angle is accepted. The view is still estimated from evidence in the clip (never
assumed) because it decides *how* each value is measured: side-on clips (camera square of the
batter, e.g. from point or square leg) use image-plane angles and distances; front-on or behind
(from the bowler's end or the keeper's) see the hips and shoulders turn across the image.

Cues, all from the batter's stance (side-on = camera perpendicular to the line of the pitch):
  * line   — the 3D stance vector (back ankle → front ankle) lies close to the image plane
  * feet   — the two feet appear well apart across the image in the stance
  * hips   — the hip line looks near its widest in the stance (it points down the pitch)

Each cue is a 0–1 score; the weighted mean gives ``view_suitability`` and a label
(``side_on``, ``oblique``, ``end_on``). Despite its name, ``view_suitability`` is how square
of the batter the camera is (1 = square-on); metrics use it to choose image or 3D methods. For
batting the best view is down the pitch, so the capture grade uses :func:`batting_view_fit`.
"""

from __future__ import annotations

import math

import numpy as np

from . import landmarks as L
from .kinematics import Kinematics
from .phases.common import clamp01, fps_factor
from .signal import nearest_index
from .types import AnalysisWarning, Event, QualityReport, VideoInfo


def _torso_len(px: np.ndarray) -> np.ndarray:
    sh = (px[:, L.L_SHOULDER] + px[:, L.R_SHOULDER]) / 2
    hp = (px[:, L.L_HIP] + px[:, L.R_HIP]) / 2
    return np.linalg.norm(sh - hp, axis=1)


def _plane_angle_score(vec3: np.ndarray | None, good_deg: float = 25.0, bad_deg: float = 65.0) -> tuple[float | None, float | None]:
    if vec3 is None or not np.all(np.isfinite(vec3)):
        return None, None
    horiz = math.hypot(vec3[0], vec3[2])
    if horiz < 0.15:
        return None, None
    phi = math.degrees(math.atan2(abs(vec3[2]), abs(vec3[0])))
    return clamp01(1.0 - (phi - good_deg) / (bad_deg - good_deg)), phi


def batting_view_fit(squareness: float) -> float:
    """How well the camera suits a batting analysis, 0.5–1.

    Down the pitch (behind the bowler) shows the hips and shoulders turning and gives the
    X-factor, so it scores 1; square-on can't give the X-factor, so it scores 0.5.
    """
    return 1.0 - 0.5 * clamp01(squareness)


def view_suitability_batting(kin: Kinematics, events: dict[str, Event], front_side: str | None) -> tuple[float, str, list[str], dict]:
    reasons: list[str] = []
    stats: dict = {}
    scores: list[tuple[float, float]] = []
    setup = events.get("setup")
    t_set = setup.t_ms if setup is not None and setup.available else None
    if t_set is not None:
        m = np.abs(kin.t - t_set) <= 150
    else:
        m = np.zeros(kin.n, dtype=bool)
        m[: max(2, kin.n // 6)] = True
    front = front_side or "left"
    rear = L.other_side(front)
    fa, ra = L.side_index(front, "ankle"), L.side_index(rear, "ankle")
    # line: 3D stance vector against the image plane
    v = np.nanmedian(kin.world[m, fa] - kin.world[m, ra], axis=0) if m.any() else None
    s, phi = _plane_angle_score(v, good_deg=25.0, bad_deg=65.0) if v is not None else (None, None)
    if s is not None:
        stats["stance_angle_to_image_plane_deg"] = round(phi, 1)  # type: ignore[arg-type]
        scores.append((s, 0.4))
    # feet: apparent spread of the feet across the image in the stance
    dx = np.abs(kin.img_px[m, fa, 0] - kin.img_px[m, ra, 0]) / kin.bh[m]
    dx = dx[np.isfinite(dx)]
    if dx.size >= 2:
        sep = float(np.median(dx))
        stats["stance_feet_apart_bh"] = round(sep, 3)
        scores.append((clamp01((sep - 0.05) / 0.15), 0.3))
    # hips: hip-line width in the stance relative to its widest in the clip
    w = np.abs(kin.img_px[:, L.L_HIP, 0] - kin.img_px[:, L.R_HIP, 0]) / kin.bh
    ok = np.isfinite(w)
    if ok.sum() >= 6 and (m & ok).sum() >= 2:
        full = float(np.nanpercentile(w[ok], 95))
        if full > 1e-6:
            r = float(np.median(w[m & ok])) / full
            stats["stance_hip_width_ratio"] = round(r, 2)
            scores.append((clamp01((r - 0.35) / 0.45), 0.3))
    if not scores:
        return 0.3, "unknown", ["The stance wasn't clear enough to work out where the camera was."], stats
    tot = sum(w_ for _, w_ in scores)
    val = sum(s_ * w_ for s_, w_ in scores) / tot
    label = "side_on" if val >= 0.75 else ("oblique" if val >= 0.2 else "end_on")
    if label == "side_on":
        reasons.append("The camera looks square of the batter: the stance runs across the frame.")
    elif label == "end_on":
        reasons.append("The camera looks down the pitch (behind the bowler or behind the batter): the stance points at the lens.")
    else:
        reasons.append("The camera is at an angle to the pitch.")
    return round(val, 3), label, reasons, stats


def assess_quality(
    kin: Kinematics,
    video: VideoInfo,
    action: str,
    events: dict[str, Event],
    lead_side: str | None,
    camera_label: str,
    camera_score: float,
    selection_confidence: float,
    competing_tracks: int,
    label_swaps: dict[str, int],
    frames_analyzed: int,
) -> QualityReport:
    warnings: list[AnalysisWarning] = []
    det = kin.detected
    detection_fraction = float(np.mean(det)) if det.size else 0.0
    vis_body = kin.vis[det][:, list(L.FULL_BODY_SET)] if det.any() else np.zeros((0, len(L.FULL_BODY_SET)))
    visibility = float(np.mean(vis_body)) if vis_body.size else 0.0
    # full body in frame: all key landmarks visible and inside the frame bounds
    img = kin.img_px[:, list(L.FULL_BODY_SET)]
    inside = (img[..., 0] >= 0) & (img[..., 0] <= kin.width) & (img[..., 1] >= 0) & (img[..., 1] <= kin.height)
    full = (kin.vis[:, list(L.FULL_BODY_SET)] > 0.5) & inside
    full_body_fraction = float(np.mean(np.all(full, axis=1))) if kin.n else 0.0

    view, view_label, reasons, view_stats = view_suitability_batting(kin, events, lead_side)

    if view_label == "end_on":
        warnings.append(AnalysisWarning("FRONT_OR_BEHIND_VIEW", "info", "Filmed down the pitch. The turn of the hips and shoulders shows clearly from here, so this is where the X-factor is read best.", {"suitability": view, **view_stats}))
    elif view_label == "oblique":
        warnings.append(AnalysisWarning("ANGLED_VIEW", "info", "Filmed at an angle. The X-factor can still be read, with less confidence than straight down the pitch.", {"suitability": view, **view_stats}))
    elif view_label == "side_on":
        warnings.append(AnalysisWarning("SIDE_ON_VIEW", "info", "Filmed square of the batter. The hips and shoulders turn toward the lens from here, so the X-factor isn't measured. Film from behind the bowler to get it.", {"suitability": view, **view_stats}))
    elif view_label == "unknown":
        warnings.append(AnalysisWarning("VIEW_UNCERTAIN", "info", "The camera angle could not be worked out from this clip, so angles use the 3D estimate and the X-factor isn't measured.", view_stats))

    if video.orientation == "portrait":
        warnings.append(AnalysisWarning("PORTRAIT_VIDEO", "info", "Portrait video detected. Landscape keeps the bat and the whole swing in frame more easily."))
    fps = video.fps
    if fps < 25:
        warnings.append(AnalysisWarning("LOW_FRAME_RATE", "warning", f"Recorded at {fps:.0f} fps. The swing will be under-sampled and its timing imprecise — 60 fps or higher is recommended."))
    elif fps < 50:
        warnings.append(AnalysisWarning("MODERATE_FRAME_RATE", "info", f"Recorded at {fps:.0f} fps. Each frame spans {1000 / max(fps, 1):.0f} ms, so moment timing is ± one frame. 60 fps or more helps."))
    if camera_label in ("shaky", "unreliable"):
        warnings.append(AnalysisWarning("CAMERA_MOTION", "warning", "The camera moved or shook noticeably. Motion was compensated from the background, but a tripod or steady support gives more reliable timing."))
    elif camera_label == "panning":
        warnings.append(AnalysisWarning("CAMERA_PANNING", "info", "The camera panned during the clip; movement was compensated using the background."))
    if kin.body_h < 0.3 * kin.height:
        warnings.append(AnalysisWarning("ATHLETE_SMALL", "warning", "The batter is small in the frame. Move closer (while keeping the whole swing in view) for more precise landmarks."))
    if full_body_fraction < 0.6:
        warnings.append(AnalysisWarning("PARTIAL_BODY", "warning", "The full body was out of frame or hidden for a large part of the clip.", {"full_body_fraction": round(full_body_fraction, 2)}))
    if visibility < 0.55:
        warnings.append(AnalysisWarning("LOW_VISIBILITY", "warning", "Body landmarks were often unclear (lighting, blur, or occlusion). Treat results with caution."))
    if competing_tracks > 0 and selection_confidence < 0.75:
        warnings.append(AnalysisWarning("MULTIPLE_PEOPLE", "warning" if selection_confidence >= 0.4 else "critical", "Another person was prominent in the frame. We tracked the most likely batter — check the skeleton follows the right person.", {"selection_confidence": round(selection_confidence, 2)}))
    total_swaps = sum(label_swaps.values())
    if total_swaps > 0.1 * max(frames_analyzed, 1):
        warnings.append(AnalysisWarning("LABEL_REPAIRS", "info", "Left/right body labels were frequently swapped by the pose model and were repaired using motion continuity.", dict(label_swaps)))

    vis_f = clamp01((visibility - 0.3) / 0.5)
    # Any camera angle is accepted, so the view only nudges the grade (0.875 square-on to 1.0
    # down the pitch, where the X-factor can be measured).
    view_term = 0.75 + 0.25 * batting_view_fit(view)
    overall = (view_term ** 0.35) * (max(vis_f, 0.01) ** 0.25) * (max(full_body_fraction, 0.01) ** 0.15) * (fps_factor(fps) ** 0.15) * (camera_score ** 0.10)
    overall = round(float(overall), 3)
    grade = "good" if overall >= 0.68 else ("fair" if overall >= 0.45 else "poor")
    analyzed_fps = 1000.0 / kin.dt_ms if kin.dt_ms > 0 else 0.0
    return QualityReport(
        overall=overall,
        grade=grade,  # type: ignore[arg-type]
        view_label=view_label,
        view_suitability=view,
        visibility=round(visibility, 3),
        full_body_fraction=round(full_body_fraction, 3),
        detection_fraction=round(detection_fraction, 3),
        fps=round(fps, 2),
        analyzed_fps=round(analyzed_fps, 2),
        frames_analyzed=frames_analyzed,
        duration_ms=round(video.duration_ms, 1),
        camera_motion=camera_label,
        camera_motion_score=camera_score,
        multiple_people=competing_tracks > 0,
        athlete_selection_confidence=round(selection_confidence, 3),
        orientation=video.orientation,
        body_height_px=round(kin.body_h, 1),
        warnings=warnings,
        view_reasons=reasons,
    )
