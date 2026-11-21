"""Transverse-plane rotation of the pelvis and thorax, and the X-factor between them.

The X-factor is read from the picture (:func:`picture_turn`, below): how wide the hip and
shoulder lines look, filmed down the pitch or at an angle. The pose model's 3D landmarks give a
second estimate (this first part) that is kept as a check only.

Coordinates are the pose model's metric 3D landmarks (x right, y down, z away from the
camera, hip-centred). That frame is right-handed, so "up" is ``U = (0, −1, 0)`` and a
rotation about the vertical axis is measured in the horizontal (x, z) plane.

**Bowler direction** ``b`` — a horizontal unit vector pointing down the pitch, taken from the
batter's stance (rear ankle → front ankle at setup: in a side-on stance the feet sit one
behind the other along the line of the pitch) or, when the stance is too narrow, from the
front foot's stride.

**Alignment** of a bilateral segment (hips or shoulders), from its rear landmark to its front
landmark ``d``::

    α = s · ∠_U(b → d)            s = +1 right-handed, −1 left-handed

where ``∠_U`` is the signed angle about the vertical. ``α = 0°`` is side-on (the segment
points at the bowler, as in the stance), and α grows as the segment *opens* — the chest turns
to face the bowler — reaching about +90° when square on. Negative α means turned further away
from the bowler than side-on (coiled). For a right-hander opening is anticlockwise seen from
above, for a left-hander clockwise; ``s`` makes both read the same way.

**X-factor** ``X = α_pelvis − α_thorax``: positive when the shoulders are turned further back
than the hips. It is the angle between the hip line and the shoulder line seen from above.
"""

from __future__ import annotations

import math

import numpy as np

from .. import landmarks as L
from ..geometry import unwrap_degrees, wrap_angle_degrees
from ..kinematics import Kinematics, world_height
from ..signal import nearest_index


def horizontal(v: np.ndarray) -> np.ndarray:
    """(…, 3) world vectors → (…, 2) horizontal components (x, z)."""
    return np.stack([v[..., 0], v[..., 2]], axis=-1)


def signed_angle(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Signed angle (degrees) from horizontal vector ``a`` to ``b``, positive anticlockwise about up.

    With U = (0, −1, 0): (a × b)·U = a_x b_z − a_z b_x.
    """
    cross = a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
    dot = a[..., 0] * b[..., 0] + a[..., 1] * b[..., 1]
    return np.degrees(np.arctan2(cross, dot))


def _mean_vec(kin: Kinematics, idx: int, m: np.ndarray) -> np.ndarray | None:
    pts = kin.world[m, idx]
    pts = pts[np.all(np.isfinite(pts), axis=1)]
    if pts.shape[0] == 0:
        return None
    return np.median(pts, axis=0)


def bowler_direction(kin: Kinematics, front_side: str, t_setup: float | None, t_ffc: float | None) -> tuple[np.ndarray | None, str, dict]:
    """Horizontal unit vector toward the bowler, the cue it came from, and evidence."""
    rear = L.other_side(front_side)
    fa, ra = L.side_index(front_side, "ankle"), L.side_index(rear, "ankle")
    info: dict = {}
    stance = None
    if t_setup is not None:
        m = np.abs(kin.t - t_setup) <= 150
    else:
        m = np.zeros(kin.n, dtype=bool)
        m[: max(1, kin.n // 6)] = True
    pf, pr = _mean_vec(kin, fa, m), _mean_vec(kin, ra, m)
    if pf is not None and pr is not None:
        d = horizontal(pf - pr)
        n = float(np.hypot(*d))
        info["stance_width_m"] = round(n, 3)
        if n >= 0.12:
            stance = d / n
    stride = None
    if t_setup is not None and t_ffc is not None:
        m1 = np.abs(kin.t - t_ffc) <= 60
        p0, p1 = _mean_vec(kin, fa, m), _mean_vec(kin, fa, m1)
        if p0 is not None and p1 is not None:
            # the world frame is hip-centred, so the hips' own travel is invisible: the stride
            # shows as the front ankle moving away from the hips
            d = horizontal(p1 - p0)
            n = float(np.hypot(*d))
            info["stride_shift_m"] = round(n, 3)
            if n >= 0.12:
                stride = d / n
    if stance is not None and stride is not None:
        ang = float(np.degrees(np.arccos(np.clip(np.dot(stance, stride), -1.0, 1.0))))
        info["stance_vs_stride_deg"] = round(ang, 1)
        if ang <= 45.0:
            v = stance + stride
            return v / np.hypot(*v), "stance_and_stride", info
        return stance, "stance", info
    if stance is not None:
        return stance, "stance", info
    if stride is not None:
        return stride, "stride", info
    return None, "unknown", info


def alignment_series(kin: Kinematics, rear_idx: int, front_idx: int, b: np.ndarray, sign: int) -> np.ndarray:
    """α(t) in degrees (unwrapped) for the segment rear → front against bowler direction ``b``."""
    d = horizontal(kin.world[:, front_idx] - kin.world[:, rear_idx])
    alpha = sign * signed_angle(np.broadcast_to(b, d.shape), d)
    return unwrap_degrees(alpha)


def recentre(series: np.ndarray, k: int) -> np.ndarray:
    """Shift an unwrapped series by a multiple of 360° so sample ``k`` is in (−180, 180]."""
    if not (0 <= k < series.size) or not np.isfinite(series[k]):
        return series
    shift = series[k] - wrap_angle_degrees(float(series[k]))
    return series - shift


def segment_indices(front_side: str) -> dict[str, tuple[int, int]]:
    rear = L.other_side(front_side)
    return {
        "pelvis": (L.side_index(rear, "hip"), L.side_index(front_side, "hip")),
        "thorax": (L.side_index(rear, "shoulder"), L.side_index(front_side, "shoulder")),
    }


def opening(series: np.ndarray, t: np.ndarray, t_from: float, t_to: float) -> float | None:
    """Signed turn (degrees) from ``t_from`` to the furthest point reached by ``t_to``.

    Positive when the segment opened toward the bowler, negative when it turned away; the
    larger excursion wins so a mirrored-depth clip reads clearly negative rather than ~0.
    """
    k0 = nearest_index(t, t_from)
    w = (t >= t_from) & (t <= t_to) & np.isfinite(series)
    if not np.isfinite(series[k0]) or w.sum() < 2:
        return None
    d = series[w] - series[k0]
    hi, lo = float(np.max(d)), float(np.min(d))
    return hi if abs(hi) >= abs(lo) else lo


def depth_consistency(open_pelvis: float | None, open_thorax: float | None) -> tuple[float, int, str | None]:
    """Check the swing turns the body *toward* the bowler, as every drive or slog does.

    Returns ``(factor, sign_fix, note)``. ``sign_fix`` is −1 when both segments clearly turned
    the wrong way: the pose model's depth is mirrored for this clip, and since the direction
    of the turn is fixed by the swing itself, the angles are flipped back (with a lower
    confidence) instead of being discarded.
    """
    vals = [v for v in (open_pelvis, open_thorax) if v is not None and math.isfinite(v)]
    if not vals:
        return 0.7, 1, None
    if all(v >= 20.0 for v in vals):
        return 1.0, 1, None
    if all(v <= -20.0 for v in vals):
        return 0.6, -1, (
            "The pose model's depth came out mirrored for this clip (the body appeared to turn away from the bowler "
            "through the swing). The turn direction was corrected from the swing itself, and rotation values carry less confidence."
        )
    return 0.65, 1, "The estimated turn of the hips and shoulders through the swing was small or inconsistent, so rotation values are less certain."


# --- the turn read from the picture -------------------------------------------------------------
#
# Filmed down the pitch (or at an angle to it), the hip and shoulder lines start out pointing at
# the lens. A horizontal segment of full width W, turned θ away from pointing at the lens, shows
# a width of W·sin θ, with the left/right order of its two landmarks giving the side it turned
# to. So θ = asin(u), u = signed apparent width / W. Near pointing-at-the-lens, which is where
# the hips and shoulders are at the top of the backlift, every degree of turn changes the width
# the most, so this is the most precise reading a single camera has. X-factor is the difference
# of the two angles, so the camera's own offset from the line of the pitch cancels out.
#
# This needs no depth from the pose model, whose single-camera depth is off by about as much as
# the X-factor itself (docs/research/x-factor.md §4.3); the model's 3D turn is kept only as a
# check (decision D23).

# Apparent width square to the lens, as a share of the batter's apparent height, measured on real
# clips filmed down the pitch and at angles (hips 0.117–0.148, shoulders 0.188–0.235). Used when a
# clip never shows the segment square to the camera, and to reject widths no body has.
TYPICAL_FULL_WIDTH = {"pelvis": 0.128, "thorax": 0.21}


def _wrap(a: np.ndarray) -> np.ndarray:
    return (a + 180.0) % 360.0 - 180.0


def apparent_width(kin: Kinematics, rear_idx: int, front_idx: int) -> np.ndarray:
    """Signed width rear → front in the picture (x right) as a share of the batter's height."""
    dx = kin.img_px[:, front_idx, 0] - kin.img_px[:, rear_idx, 0]
    bh = kin.bh
    return dx / np.where(np.isfinite(bh) & (bh > 1e-6), bh, np.nan)


def _widest(r: np.ndarray) -> float | None:
    ok = np.isfinite(r)
    return float(np.nanpercentile(np.abs(r[ok]), 97)) if ok.sum() >= 6 else None


def _model_lengths(kin: Kinematics, seg: dict[str, tuple[int, int]]) -> dict[str, float]:
    """Hip and shoulder line lengths as a share of standing height, from the pose model's 3D.

    Lengths come out far steadier than the model's depth-dependent directions. They give each
    batter's own proportions, for the full width a clip may never show square to the camera.
    """
    H = world_height(kin)
    out: dict[str, float] = {}
    if H is None or H <= 0:
        return out
    for part in ("pelvis", "thorax"):
        rear, front = seg[part]
        d = np.linalg.norm(kin.world[:, front] - kin.world[:, rear], axis=1)
        d = d[np.isfinite(d) & (d > 1e-6)]
        if d.size >= 6:
            out[part] = float(np.median(d)) / H
    return out


def full_widths(r: dict[str, np.ndarray], model: dict[str, float]) -> dict[str, tuple[float, str]]:
    """Full width W per segment (share of the batter's height) and where it came from.

    The widest a segment looks is its full width only if the batter turned it square to the
    camera at some point; filmed at an angle, or on a shot that stops short, it may never be. So
    W is the model's proportion for this batter, but never narrower than the widest actually seen
    (the picture can't be wider than the body) and at most 20% wider (the model's depth noise
    lengthens lines). A segment that never got near square takes its width from the other one
    through the model's hip-to-shoulder ratio. Widths no body has fall back to typical ones.

    Sources: ``clip`` (as seen), ``model`` (the batter's proportions widened it), ``typical``.
    """
    out: dict[str, tuple[float, str]] = {}
    for part in ("pelvis", "thorax"):
        seen, m = _widest(r[part]), model.get(part)
        if seen is None:
            w, src = (m, "model") if m is not None else (TYPICAL_FULL_WIDTH[part], "typical")
        elif m is None:
            w, src = seen, "clip"
        else:
            w = min(max(m, seen), 1.2 * seen)
            src = "clip" if w <= 1.05 * seen else "model"
        out[part] = (w, src)
    if "pelvis" in model and "thorax" in model:
        ratio = model["pelvis"] / model["thorax"]
        if 0.35 <= ratio <= 1.0:
            for part, other, k in (("pelvis", "thorax", ratio), ("thorax", "pelvis", 1.0 / ratio)):
                via = out[other][0] * k
                if via > out[part][0] * 1.05 and out[other][1] != "typical":
                    out[part] = (via, "model")
    for part in ("pelvis", "thorax"):
        typical = TYPICAL_FULL_WIDTH[part]
        w, src = out[part]
        if not np.isfinite(w) or w < 0.8 * typical:
            out[part] = (typical, "typical")
        elif w > 1.25 * typical:
            out[part] = (1.25 * typical, src)
    return out


def opening_change(u: np.ndarray, t: np.ndarray, t_top: float, t_imp: float) -> tuple[float, float]:
    """How the segment's signed width moved early in the downswing, and how much to trust it.

    From the top the hips and shoulders turn open, so through the first part of the downswing
    the width moves toward the opening side. Read before the segment can turn past square to
    the camera (where the width turns back), and trusted less when it starts close to square.
    """
    t_a = t_top + max(60.0, 0.6 * (t_imp - t_top))
    w = np.isfinite(u)
    if w.sum() < 2:
        return 0.0, 0.0
    u0 = float(np.interp(t_top, t[w], u[w]))
    u1 = float(np.interp(t_a, t[w], u[w]))
    return u1 - u0, (0.3 if abs(u0) > 0.85 else 1.0)


def square_crossing(ao: np.ndarray, t: np.ndarray, t_from: float) -> int | None:
    """Index where the segment turned square to the camera after ``t_from``, if it did.

    ``ao`` is the width on the opening side (share of the full width). Turning through square,
    the width peaks and then falls while the body keeps opening. A clear interior peak near the
    full width is that moment, and the widest frame then *is* the full width.
    """
    idx = np.flatnonzero((t >= t_from) & np.isfinite(ao))
    if idx.size < 4:
        return None
    k = int(idx[int(np.argmax(ao[idx]))])
    peak = float(ao[k])
    later = idx[idx > k]
    if peak < 0.85 or later.size < 2:
        return None
    if float(np.min(ao[later])) > peak - 0.12:
        return None  # a plateau, not a turn through square
    return k


def picture_turn(
    kin: Kinematics, seg: dict[str, tuple[int, int]], t_top: float, t_imp: float, model: dict[str, np.ndarray] | None = None
) -> tuple[dict[str, np.ndarray] | None, dict]:
    """Hip and shoulder angles (degrees from pointing at the lens, + = opening) from the picture.

    ``model`` (the 3D alignments, opening-positive) is only used to tell which way is opening
    when the swing itself doesn't show it (a block or a leave). Returns ``(None, info)`` when
    neither does.
    """
    info: dict = {}
    u: dict[str, np.ndarray] = {}
    widths = {p: apparent_width(kin, *seg[p]) for p in ("pelvis", "thorax")}
    full = full_widths(widths, _model_lengths(kin, seg))
    votes: dict[str, float] = {}
    for part in ("pelvis", "thorax"):
        w, src = full[part]
        u[part] = widths[part] / w
        name = "hips" if part == "pelvis" else "shoulders"
        info[f"{name}_full_width"] = round(w, 3)
        info[f"{name}_full_width_from"] = src
        change, trust = opening_change(u[part], kin.t, t_top, t_imp)
        votes[part] = change * trust
        info[f"{name}_opening_change"] = round(change, 3)
    total = sum(votes.values())
    agree = all(v * total > 0 for v in votes.values() if abs(v) >= 0.05)
    if abs(total) >= 0.12:
        o = 1 if total > 0 else -1
        info["opening_from"] = "swing" if agree else "swing_one_segment"
    elif model is not None:
        # the model's depth is unreliable for the size of a turn, but over the whole swing it
        # still says which way the body opened: match its direction to the picture's
        corr = []
        for part in ("pelvis", "thorax"):
            m = model.get(part)
            if m is None:
                continue
            ok = np.isfinite(u[part]) & np.isfinite(m)
            if ok.sum() >= 6 and np.std(u[part][ok]) > 1e-6 and np.std(m[ok]) > 1e-6:
                corr.append(float(np.corrcoef(u[part][ok], m[ok])[0, 1]))
        if not corr or abs(float(np.mean(corr))) < 0.3:
            return None, info
        o = 1 if float(np.mean(corr)) > 0 else -1
        info["opening_from"] = "model_3d"
    else:
        return None, info
    out: dict[str, np.ndarray] = {}
    for part in ("pelvis", "thorax"):
        name = "hips" if part == "pelvis" else "shoulders"
        ao = o * u[part]
        k_sq = square_crossing(ao, kin.t, t_top)
        if k_sq is not None:
            # it turned square here, so this frame's width is the full width
            scale = float(ao[k_sq])
            ao = ao / scale
            info[f"{name}_full_width"] = round(full[part][0] * scale, 3)
            info[f"{name}_full_width_from"] = "square_in_clip"
            info[f"{name}_square_at_ms"] = round(float(kin.t[k_sq]))
        a = np.degrees(np.arcsin(np.clip(ao, -1.0, 1.0)))
        if k_sq is not None:
            # asin folds 100° back to 80°: past square, carry the angle on
            later = kin.t > kin.t[k_sq]
            a = np.where(later, 180.0 - a, a)
        out[part] = a
    return out, info


MODEL_CHECK_OK = 12.0  # degrees: the 3D model agreeing this well with the picture costs no confidence
MODEL_CHECK_FAR = 30.0  # the model's depth is often this far out on real clips: 0.75
MODEL_CHECK_BROKEN = 60.0  # this far apart, one of the two has usually lost a joint: 0.5


def model_check_factor(x_pic: float | None, x_model: float | None) -> tuple[float, float | None]:
    """Confidence factor from how well the pose model's 3D turn agrees with the picture.

    The picture is the measurement; the model's single-camera depth is known to be off by about
    the size of the X-factor itself, so disagreement lowers confidence but never withholds on
    its own. Far beyond that (a hip pair collapsed to a point in the picture, say) it keeps
    falling, so a broken reading lands as low confidence rather than shown.
    """
    if x_pic is None or x_model is None or not (math.isfinite(x_pic) and math.isfinite(x_model)):
        return 0.9, None
    diff = abs(x_pic - x_model)
    if diff <= MODEL_CHECK_OK:
        return 1.0, diff
    if diff >= MODEL_CHECK_BROKEN:
        return 0.5, diff
    if diff >= MODEL_CHECK_FAR:
        return 0.75 - 0.25 * (diff - MODEL_CHECK_FAR) / (MODEL_CHECK_BROKEN - MODEL_CHECK_FAR), diff
    return 1.0 - 0.25 * (diff - MODEL_CHECK_OK) / (MODEL_CHECK_FAR - MODEL_CHECK_OK), diff
