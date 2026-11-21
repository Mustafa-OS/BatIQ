"""Batting metrics: the X-factor at the top of the backlift, its peak in the downswing, and how much is released by impact.

Formulas and conventions are documented in ``definitions.py``; rotation conventions in
``rotation.py``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .. import landmarks as L
from ..kinematics import Kinematics
from ..phases.batting import BattingDetection
from ..phases.common import angle_sampling_factor
from ..signal import interpolate_at, nearest_index
from ..types import Event, MetricResult, TimeSeries
from .common import build_metric, compute_confidence, local_vis, value_uncertainty
from .definitions import DEFINITIONS
from .rotation import alignment_series, bowler_direction, depth_consistency, model_check_factor, opening, picture_turn, recentre, segment_indices
from .series import make_series, vis_conf

TORSO = [L.L_HIP, L.R_HIP, L.L_SHOULDER, L.R_SHOULDER]
# How well each camera position shows the hips and shoulders turning (see docs/metrics.md).
# Down the pitch the turn spreads the hip and shoulder lines across the image, where the picture
# can check the 3D estimate; square-on it moves them toward and away from the lens, where nothing
# can, so X-factor is not measured from there.
ROTATION_VIEW = {"end_on": 1.0, "oblique": 0.8, "side_on": 0.0, "unknown": 0.0}


def wrap_degrees(a: np.ndarray) -> np.ndarray:
    """Wrap angles to [−180, 180)."""
    return (a + 180.0) % 360.0 - 180.0


@dataclass
class MetricContext:
    view: float  # side-on score, 0–1 (1 = camera square of the batter)
    selection: float
    camera_score: float
    user_height_cm: float | None = None
    view_label: str = "side_on"

    @property
    def square_on(self) -> bool:
        """True when the camera is side-on, so image-plane (2D) angles are faithful."""
        return self.view_label == "side_on"

    @property
    def view_3d(self) -> float:
        """View factor for values from the 3D estimate that don't depend on seeing the turn."""
        return 0.85 + 0.15 * float(np.clip(self.view, 0.0, 1.0))

    @property
    def view_rotation(self) -> float:
        return ROTATION_VIEW.get(self.view_label, 0.78)


def _ev(events: dict[str, Event], key: str) -> Event | None:
    e = events.get(key)
    return e if e is not None and e.available else None


def _r(x: float | None, d: int = 1) -> float | None:
    return None if x is None or not math.isfinite(x) else round(float(x), d)


def compute_batting_metrics(kin: Kinematics, det: BattingDetection, ctx: MetricContext) -> tuple[list[MetricResult], list[TimeSeries], list[str]]:
    notes: list[str] = []
    ev = det.events
    setup, top, ffc, imp = _ev(ev, "setup"), _ev(ev, "downswing"), _ev(ev, "ffc"), _ev(ev, "impact")
    if det.timing_issue and top is None and imp is None:
        msg = det.timing_issue["message"]
        return [build_metric(k, None, 0.0, {}, missing_reason=msg, missing_kind="moment") for k in DEFINITIONS], [], notes
    fa = angle_sampling_factor(kin.fps)
    side = det.batting_side or "right"
    front = det.front_side or L.other_side(side)
    sign = 1 if side == "right" else -1
    metrics: list[MetricResult] = []
    series: list[TimeSeries] = []

    metrics += _rotation_metrics(kin, det, ctx, setup, top, ffc, imp, front, sign, fa, notes, series)
    order = list(DEFINITIONS)
    metrics.sort(key=lambda m: order.index(m.key))
    return metrics, series, notes


# --- rotation --------------------------------------------------------------------------------

ROTATION_KEYS = ("x_factor_top", "x_factor_max", "x_factor_release")
SWAP_LIMIT = 60.0  # degrees: before impact a bigger separation is a left/right mix-up, not a body position
SIDE_ON_REASON = (
    "Filmed square-on, the hips and shoulders turn toward and away from the lens, where a single camera can't check the turn. "
    "X-factor is only measured filmed down the pitch or at an angle."
)
UNKNOWN_VIEW_REASON = (
    "The camera angle couldn't be worked out from the stance, so the turn of the hips and shoulders can't be checked against the picture. "
    "X-factor is only measured filmed down the pitch or at an angle."
)


def _rotation_metrics(
    kin: Kinematics,
    det: BattingDetection,
    ctx: MetricContext,
    setup: Event | None,
    top: Event | None,
    ffc: Event | None,
    imp: Event | None,
    front: str,
    sign: int,
    fa: float,
    notes: list[str],
    series: list[TimeSeries],
) -> list[MetricResult]:
    """X-factor at the top, its peak in the downswing and how much is released by impact.

    The angles are read from the picture (:func:`rotation.picture_turn`); the pose model's 3D
    turn is computed alongside as a check that can lower confidence but never withholds (D23).
    """
    view = ctx.view_rotation
    if view <= 0.0:
        reason = UNKNOWN_VIEW_REASON if ctx.view_label == "unknown" else SIDE_ON_REASON
        return [build_metric(k, None, 0.0, {}, missing_reason=reason, missing_kind="view") for k in ROTATION_KEYS]
    if top is None:
        return [
            build_metric("x_factor_top", None, 0.0, {}, missing_reason="The top of the backlift was not detected; place it on the timeline to measure this.", missing_kind="moment"),
            *(build_metric(k, None, 0.0, {}, missing_reason="Needs the top of the backlift to be detected.", missing_kind="moment") for k in ("x_factor_max", "x_factor_release")),
        ]
    t_top = float(top.t_ms)  # type: ignore[arg-type]
    t_imp_ref = float(imp.t_ms) if imp else t_top + 350.0  # type: ignore[arg-type]
    seg = segment_indices(front)

    # The pose model's 3D turn, as a check. It needs the line to the bowler from the stance.
    model: dict[str, np.ndarray] | None = None
    model_info: dict = {}
    b, bsrc, binfo = bowler_direction(kin, front, setup.t_ms if setup else None, ffc.t_ms if ffc else None)
    if b is not None:
        m_p = alignment_series(kin, *seg["pelvis"], b, sign)
        m_t = alignment_series(kin, *seg["thorax"], b, sign)
        k_ref = nearest_index(kin.t, setup.t_ms) if setup else nearest_index(kin.t, t_top)  # type: ignore[arg-type]
        m_p, m_t = recentre(m_p, k_ref), recentre(m_t, k_ref)
        # the swing turns the body toward the bowler: a model whose depth came out mirrored is flipped back
        _, fix, _ = depth_consistency(opening(m_p, kin.t, t_top, t_imp_ref + 300.0), opening(m_t, kin.t, t_top, t_imp_ref + 300.0))
        if fix == -1:
            m_p, m_t = -m_p, -m_t
        model = {"pelvis": m_p, "thorax": m_t}
        model_info = {"model_bowler_reference": bsrc, "model_depth_mirrored": fix == -1}

    pic, pinfo = picture_turn(kin, seg, t_top, t_imp_ref, model)
    if pic is None:
        reason = (
            "The hips and shoulders didn't open clearly enough through the swing to tell, from the picture, which way they turned. "
            "Measured on attacking shots, where the chest turns to face the bowler."
        )
        return [build_metric(k, None, 0.0, {}, anchor_t_ms=t_top, missing_reason=reason, missing_kind="turn_unclear") for k in ROTATION_KEYS]
    a_p, a_t = pic["pelvis"], pic["thorax"]
    xf = wrap_degrees(a_p - a_t)
    swapped = np.isfinite(xf) & (np.abs(xf) > SWAP_LIMIT) & (kin.t <= t_imp_ref)
    xf = np.where(swapped, np.nan, xf)
    x_model = wrap_degrees(model["pelvis"] - model["thorax"]) if model is not None else np.full(kin.n, np.nan)

    opening_f = {"swing": 1.0, "swing_one_segment": 0.85, "model_3d": 0.7}.get(pinfo.get("opening_from", ""), 0.7)
    calib_f = min({"clip": 1.0, "square_in_clip": 1.0, "model": 0.9, "typical": 0.75}.get(pinfo.get(k, ""), 0.75) for k in ("hips_full_width_from", "shoulders_full_width_from"))
    extra = {"selection": ctx.selection, "turn_direction": opening_f, "calibration": calib_f}
    ref_details = {**pinfo, **model_info}

    def at(t: float, arr: np.ndarray) -> float | None:
        v = interpolate_at(t, kin.t, arr)
        return v if v is not None and math.isfinite(v) else None

    def conf_at(key: str, k: int, event: Event | None, window: tuple[float, float] | None, check: float) -> tuple[float, dict[str, float]]:
        return compute_confidence(
            visibility=local_vis(kin.vis, TORSO, k),
            view=view,
            sampling=fa,
            event=event.confidence if event else None,
            stability_std=value_uncertainty(kin.t, xf, k, window),
            cap=DEFINITIONS[key].confidence_cap,
            stability_scale=10.0,
            extra={**extra, "cross_check": check},
        )

    def swap_metric(key: str, anchor: float) -> MetricResult:
        return build_metric(
            key, None, 0.0, {}, anchor_t_ms=anchor,
            missing_reason="The hips or shoulders looked swapped left-for-right at this moment (a separation no body makes), so the value is withheld.",
            missing_kind="swap",
        )

    out: list[MetricResult] = []
    # X-factor at the top of the backlift
    x_top = at(t_top, xf)
    if x_top is None:
        out.append(swap_metric("x_factor_top", t_top) if at(t_top, wrap_degrees(a_p - a_t)) is not None else build_metric(
            "x_factor_top", None, 0.0, {}, anchor_t_ms=t_top, missing_reason="The hips and shoulders were not clear at the top of the backlift.", missing_kind="visibility"))
    else:
        xm = at(t_top, x_model)
        chk, diff = model_check_factor(x_top, xm)
        conf, f = conf_at("x_factor_top", nearest_index(kin.t, t_top), top, top.window_ms, chk)
        out.append(
            build_metric(
                "x_factor_top",
                x_top,
                conf,
                f,
                details={
                    "hips_deg": _r(at(t_top, a_p)),
                    "shoulders_deg": _r(at(t_top, a_t)),
                    "model_3d_deg": _r(xm),
                    "disagreement_deg": _r(diff),
                    **ref_details,
                },
                anchor_t_ms=t_top,
            )
        )

    # Peak X-factor in the downswing (top → impact), and how much is released by impact
    w = (kin.t >= t_top) & (kin.t <= t_imp_ref) & np.isfinite(xf)
    if w.sum() < 2:
        for key in ("x_factor_max", "x_factor_release"):
            out.append(build_metric(key, None, 0.0, {}, missing_reason="The hips and shoulders were not clear through the downswing.", missing_kind="visibility"))
    else:
        k_max = int(np.flatnonzero(w)[int(np.nanargmax(xf[w]))])
        t_max, x_max = float(kin.t[k_max]), float(xf[k_max])
        xm_max = float(x_model[k_max]) if np.isfinite(x_model[k_max]) else None
        chk_max, diff_max = model_check_factor(x_max, xm_max)
        conf, f = conf_at("x_factor_max", k_max, top, None, chk_max)
        out.append(
            build_metric(
                "x_factor_max",
                x_max,
                conf,
                f,
                details={
                    "after_top_ms": _r(t_max - t_top),
                    "before_impact_ms": _r(float(imp.t_ms) - t_max) if imp else None,  # type: ignore[arg-type]
                    "grew_after_top_deg": _r(x_max - x_top) if x_top is not None else None,
                    "hips_deg": _r(float(a_p[k_max])),
                    "shoulders_deg": _r(float(a_t[k_max])),
                    "model_3d_deg": _r(xm_max),
                    "disagreement_deg": _r(diff_max),
                },
                anchor_t_ms=t_max,
            )
        )
        if imp is None:
            out.append(build_metric("x_factor_release", None, 0.0, {}, missing_reason="Impact was not detected; place it on the timeline to measure this.", missing_kind="moment"))
        else:
            t_imp = float(imp.t_ms)  # type: ignore[arg-type]
            x_imp = at(t_imp, wrap_degrees(a_p - a_t))
            if x_imp is None:
                out.append(build_metric("x_factor_release", None, 0.0, {}, anchor_t_ms=t_imp, missing_reason="The hips and shoulders were not clear at impact.", missing_kind="visibility"))
            else:
                xm_imp = at(t_imp, x_model)
                chk_imp, diff_imp = model_check_factor(x_imp, xm_imp)
                conf, f = conf_at("x_factor_release", nearest_index(kin.t, t_imp), imp, imp.window_ms, min(chk_max, chk_imp))
                out.append(
                    build_metric(
                        "x_factor_release",
                        x_max - x_imp,
                        conf,
                        f,
                        details={
                            "x_factor_at_impact_deg": _r(x_imp),
                            "peak_deg": _r(x_max),
                            "model_3d_at_impact_deg": _r(xm_imp),
                            "disagreement_at_impact_deg": _r(diff_imp),
                        },
                        anchor_t_ms=t_imp,
                    )
                )

    xconf = vis_conf(kin.vis, TORSO) * 0.6
    # past the follow-through the hips and shoulders have turned far past square and the
    # separation means nothing, so the X-factor curves stop there
    shown = kin.t <= t_imp_ref + 250.0
    series.append(make_series("x_factor", "X-factor, from the picture", "°", kin.t, np.where(shown, xf, np.nan), xconf, "2d_image_plane"))
    if model is not None:
        series.append(make_series("x_factor_check", "3D model check", "°", kin.t, np.where(shown, x_model, np.nan), xconf * 0.6, "monocular_3d_estimate"))
    series.append(make_series("hip_turn", "Hips", "°", kin.t, a_p, xconf, "2d_image_plane"))
    series.append(make_series("shoulder_turn", "Shoulders", "°", kin.t, a_t, xconf, "2d_image_plane"))
    return out
