"""Confidence model and metric builders.

``confidence = min(cap, visibility × view × sampling × event × stability)``

* **visibility** — mean landmark visibility of the required points around the
  anchor time, mapped linearly from 0.30 → 0 to 0.85 → 1.
* **view** — camera/view suitability for this metric (square-on score; 3D
  metrics are additionally scaled by the athlete-selection confidence).
* **sampling** — frame-rate adequacy: timing resolution for distances and speeds;
  for angles sampled at an event, :func:`~..phases.common.angle_sampling_factor`.
* **event** — ``0.5 + 0.5 × anchor event confidence`` (events gate metrics but
  a modest event confidence should not zero a clear measurement).
* **stability** — ``1 / (1 + (σ/scale)²)`` where σ combines (a) residual
  jitter of the signal around the anchor (deviation from a local quadratic
  fit) and (b) *timing sensitivity*: the signal's slope × the anchor event's
  timing uncertainty. A value sampled while the body is changing quickly
  around an uncertain event earns less trust, independent of frame rate.

Availability: ``unavailable`` below the metric's floor (value withheld),
``low_confidence`` within 0.15 above the floor, otherwise ``available``.
Every factor is returned so the UI can explain *why* confidence is low.
"""

from __future__ import annotations

import math

import numpy as np

from ..types import MetricResult
from .definitions import DEFINITIONS


def visibility_factor(v: float) -> float:
    if not math.isfinite(v):
        return 0.0
    return float(np.clip((v - 0.30) / 0.55, 0.0, 1.0))


def stability_factor(std: float | None, scale: float = 8.0) -> float:
    if std is None or not math.isfinite(std):
        return 0.7
    return float(1.0 / (1.0 + (std / scale) ** 2))


def value_uncertainty(t: np.ndarray, values: np.ndarray, k: int, event_window_ms: tuple[float, float] | None = None, fit_half_ms: float = 60.0) -> float | None:
    """Uncertainty (σ, in the signal's units) of ``values`` sampled at index ``k``.

    ``σ = sqrt(jitter² + (|slope| × timing_σ)²)`` with ``timing_σ`` = half the
    event window / 2 (window treated as ±2σ).
    """
    v = np.asarray(values, dtype=float)
    n = v.size
    if n == 0 or not (0 <= k < n) or not np.isfinite(v[k]):
        return None
    m = (np.abs(t - t[k]) <= fit_half_ms) & np.isfinite(v)
    if m.sum() < 4:
        return None
    tt = (t[m] - t[k]) / 1000.0
    vv = v[m]
    deg = 2 if m.sum() >= 5 else 1
    coef = np.polyfit(tt, vv, deg)
    resid = vv - np.polyval(coef, tt)
    jitter = float(np.sqrt(np.mean(resid**2)))
    slope = float(coef[-2]) / 1000.0  # units per ms at t_k
    timing = 0.0
    if event_window_ms is not None and all(x is not None and math.isfinite(x) for x in event_window_ms):
        half = abs(event_window_ms[1] - event_window_ms[0]) / 2.0
        timing = abs(slope) * half / 2.0
    return float(math.hypot(jitter, timing))


def compute_confidence(
    *,
    visibility: float,
    view: float,
    sampling: float,
    event: float | None,
    stability_std: float | None,
    cap: float,
    stability_scale: float = 8.0,
    extra: dict[str, float] | None = None,
) -> tuple[float, dict[str, float]]:
    factors = {
        "visibility": round(visibility_factor(visibility), 3),
        "view": round(float(np.clip(view, 0.0, 1.0)), 3),
        "sampling": round(float(np.clip(sampling, 0.0, 1.0)), 3),
        "event": round(0.5 + 0.5 * float(np.clip(event, 0.0, 1.0)), 3) if event is not None else 1.0,
        "stability": round(stability_factor(stability_std, stability_scale), 3),
    }
    if extra:
        for k, v in extra.items():
            factors[k] = round(float(np.clip(v, 0.0, 1.0)), 3)
    conf = 1.0
    for v in factors.values():
        conf *= v
    factors["method_cap"] = cap
    return round(float(min(cap, conf)), 3), factors


_LIMIT_PHRASES = {
    "visibility": "key body points were not clearly visible",
    "view": "the camera angle is not suitable for this measurement",
    "sampling": "the frame rate is too low to time this moment",
    "event": "the phase event it depends on is uncertain",
    "stability": "the measurement was unstable around this moment",
    "depth_consistency": "the estimated 3D rotation looked inconsistent with the action",
    "selection": "another person in frame made tracking the batter uncertain",
    "camera_motion": "the camera moved too much",
    "cross_check": "the pose model's 3D turn disagreed with the turn seen in the picture",
    "turn_direction": "the swing didn't clearly show which way the hips and shoulders opened",
    "calibration": "the batter never turned square to the camera, so their full width came from typical proportions",
}


def _limiting_reason(factors: dict[str, float]) -> str:
    cand = {k: v for k, v in factors.items() if k in _LIMIT_PHRASES}
    if not cand:
        return "confidence was too low"
    worst = min(cand, key=lambda k: cand[k])
    return _LIMIT_PHRASES[worst]


_VIEW_WORDS = {"side_on": "square-on", "oblique": "angled", "end_on": "down-the-pitch"}

_MOMENTS = (("top of the backlift and impact", "The backlift or impact"), ("top of the backlift", "The top of the backlift"),
            ("front foot", "A front-foot landing"), ("impact", "Impact"), ("stance", "The stance"), ("swing", "The swing"))


def _views_phrase(views: tuple[str, ...]) -> str:
    words = [_VIEW_WORDS[v] for v in ("side_on", "oblique", "end_on") if v in views]
    return " or ".join(words) if len(words) <= 2 else ", ".join(words[:-1]) + " or " + words[-1]


def explain_unavailable(key: str, kind: str, reason: str = "") -> tuple[str, str | None]:
    """A short headline and a fix for a withheld value, in the words the app uses.

    ``kind`` is the limiting confidence factor (``view``, ``visibility``, ``sampling``, ...) or
    one of ``moment``, ``runup``, ``direction``, ``other`` for values that could not be computed.
    """
    d = DEFINITIONS[key]
    if kind == "view":
        if set(d.views) >= {"side_on", "oblique", "end_on"}:
            return "Camera angle not suitable", "Film from behind the bowler for the turn, or square of the batter for the base and hands."
        if "side_on" not in d.views:
            return "Needs a camera behind the bowler", "Put the phone behind the bowler's end on the line of the pitch, at about hip height, so the batter faces it."
        return f"Needs {_views_phrase(d.views)} footage", "Film from square of the batter or at an angle, not straight down the pitch."
    if kind == "moment":
        low = reason.lower()
        if "slow-motion" in low or "real-time" in low:
            return "Not real-time footage", "Use the clip as the phone recorded it: a slowed-down export stretches the timing."
        name = next((label for needle, label in _MOMENTS if needle in low), "A key moment")
        verb = "weren't" if name.startswith("Both") else "wasn't"
        if name.startswith("A front-foot"):
            return "No front-foot stride in this shot", "Measured on shots where the front foot steps into the ball, like a lofted drive."
        return f"{name} {verb} found", "Keep the whole body and both hands in view from the stance to the follow-through. You can also place the markers yourself."
    table: dict[str, tuple[str, str | None]] = {
        "visibility": ("Body not clearly visible", "Keep the whole body in frame from the stance to the follow-through, in decent light."),
        "sampling": ("Frame rate too low to time it", "Film at 60 fps or more."),
        "event": ("Key moment too uncertain", "Check the key-moment markers, or film the whole shot with the hands and feet in view."),
        "stability": ("Too unsteady to trust", "Hold the phone still: a tripod, fence or bag helps."),
        "camera_motion": ("Camera moved too much", "Hold the phone still: a tripod, fence or bag helps."),
        "depth_consistency": ("3D turn looked wrong", "Film from straight behind the bowler, where the turn of the hips and shoulders shows clearly."),
        "cross_check": ("Pose model disagreed with the picture", "Film from behind the bowler, on the line of the pitch, with the hips and shoulders clear of the bat."),
        "turn_direction": ("Turn not clear in the picture", "Film an attacking shot, where the chest turns to face the bowler, with the hips and shoulders clear of the arms."),
        "turn_unclear": ("Turn not clear in the picture", "Film an attacking shot, where the chest turns to face the bowler, with the hips and shoulders clear of the arms."),
        "calibration": ("Full width not seen", "Keep filming through the follow-through, until the chest faces the camera."),
        "swap": ("Left and right got mixed up", "Film where the hips and shoulders stand out from the background; dark pads against dark clothes confuse the tracker."),
        "selection": ("Batter tracking uncertain", "Keep other people out of the shot where you can."),
        "direction": ("Stance not clear", "Start filming in the stance with both feet in view, so the line to the bowler can be set."),
    }
    return table.get(kind, ("Not measured in this clip", None))


def _infer_kind(reason: str) -> str:
    low = reason.lower()
    if "square-on" in low or "in front or behind" in low or "camera angle" in low:
        return "view"
    if "not detected" in low or "needs both" in low:
        return "moment"
    if "direction" in low:
        return "direction"
    if "not visible" in low or "not clear" in low:
        return "visibility"
    return "other"


def _limiting_kind(factors: dict[str, float]) -> str:
    cand = {k: v for k, v in factors.items() if k in _LIMIT_PHRASES}
    return min(cand, key=lambda k: cand[k]) if cand else "other"


def describe_withheld(key: str, reason: str) -> tuple[str, str | None]:
    """Headline and fix for a withheld value, recovered from its reason text.

    For results saved before headlines were stored; new results carry them already.
    """
    if key not in DEFINITIONS:
        return "Not measured in this clip", None
    low = reason.lower()
    if low.startswith("withheld because"):
        kind = next((k for k, phrase in _LIMIT_PHRASES.items() if phrase in low), "other")
    else:
        kind = _infer_kind(reason)
    return explain_unavailable(key, kind, reason)


def build_metric(
    key: str,
    value: float | None,
    confidence: float,
    factors: dict[str, float],
    *,
    details: dict | None = None,
    category: str | None = None,
    display_value: str | None = None,
    flags: list[dict] | None = None,
    anchor_t_ms: float | None = None,
    missing_reason: str | None = None,
    missing_kind: str | None = None,
) -> MetricResult:
    d = DEFINITIONS[key]
    if value is None or not math.isfinite(value):
        reason = missing_reason or "This measurement could not be computed from the clip."
        title, fix = explain_unavailable(key, missing_kind or _infer_kind(reason), reason)
        return MetricResult(
            key=key,
            label=d.label,
            value=None,
            unit=d.unit,
            phase_or_window=d.phase_or_window,
            confidence=0.0,
            availability="unavailable",
            method_version=d.method_version,
            method=d.method,
            limitations=list(d.limitations),
            unavailable_reason=reason,
            unavailable_title=title,
            unavailable_fix=fix,
            details=details or {},
            confidence_factors=factors,
            anchor_t_ms=anchor_t_ms,
        )
    if confidence < d.confidence_floor:
        title, fix = explain_unavailable(key, _limiting_kind(factors))
        return MetricResult(
            key=key,
            label=d.label,
            value=None,
            unit=d.unit,
            phase_or_window=d.phase_or_window,
            confidence=confidence,
            availability="unavailable",
            method_version=d.method_version,
            method=d.method,
            limitations=list(d.limitations),
            unavailable_reason=f"Withheld because {_limiting_reason(factors)} (confidence {confidence:.2f} < {d.confidence_floor:.2f}).",
            unavailable_title=title,
            unavailable_fix=fix,
            details={},
            confidence_factors=factors,
            anchor_t_ms=anchor_t_ms,
        )
    availability = "low_confidence" if confidence < d.confidence_floor + 0.15 else "available"
    return MetricResult(
        key=key,
        label=d.label,
        value=round(float(value), 1),
        unit=d.unit,
        phase_or_window=d.phase_or_window,
        confidence=confidence,
        availability=availability,  # type: ignore[arg-type]
        method_version=d.method_version,
        method=d.method,
        limitations=list(d.limitations),
        display_value=display_value,
        category=category,
        details=details or {},
        confidence_factors=factors,
        flags=flags or [],
        anchor_t_ms=anchor_t_ms,
    )


def local_vis(vis: np.ndarray, idxs: list[int], k: int, half: int = 2) -> float:
    lo, hi = max(0, k - half), min(vis.shape[0], k + half + 1)
    seg = vis[lo:hi][:, idxs]
    return float(np.mean(seg)) if seg.size else 0.0
