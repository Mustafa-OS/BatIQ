"""Pure geometry helpers.

Conventions
-----------
* All angles are in **degrees**.
* 2D functions assume a right-handed Cartesian frame with **y pointing up**.
  Image coordinates (y pointing down) must be converted first with
  :func:`image_to_cartesian`. Counter-clockwise rotation is positive.
* Signed angles are wrapped to the half-open interval ``(-180, 180]``.
* Invalid geometry (missing points, NaN/inf, coincident points, zero-length
  vectors) returns ``None``. Nothing is silently coerced to 0°.

Every function here is deterministic and side-effect free: no I/O, no model
calls, no global mutable state.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Optional

import numpy as np

# Vectors shorter than this (in the caller's units) are treated as degenerate.
EPS_LENGTH = 1e-9

PointLike = Optional[Sequence[float] | np.ndarray]


def as_point(p: PointLike, dims: int | None = None) -> np.ndarray | None:
    """Validate a point/vector and return it as a float array, or ``None``.

    Rejects ``None``, wrong dimensionality, and any non-finite component.
    """
    if p is None:
        return None
    try:
        arr = np.asarray(p, dtype=float).reshape(-1)
    except (TypeError, ValueError):
        return None
    if arr.size not in (2, 3):
        return None
    if dims is not None and arr.size != dims:
        return None
    if not np.all(np.isfinite(arr)):
        return None
    return arr


def image_to_cartesian(p: PointLike) -> np.ndarray | None:
    """Convert an image-space point (x right, y down) to y-up Cartesian."""
    a = as_point(p, dims=2)
    if a is None:
        return None
    return np.array([a[0], -a[1]])


def wrap_angle_degrees(angle: float) -> float:
    """Wrap an angle to ``(-180, 180]``.

    ``wrap_angle_degrees(180) == 180``; ``wrap_angle_degrees(-180) == 180``.
    Raises ``ValueError`` for non-finite input so callers cannot hide bad data.
    """
    if angle is None or not math.isfinite(angle):
        raise ValueError("angle must be finite")
    wrapped = math.fmod(angle, 360.0)
    if wrapped <= -180.0:
        wrapped += 360.0
    elif wrapped > 180.0:
        wrapped -= 360.0
    # fmod can return -0.0; normalise for stable output.
    return 0.0 if wrapped == 0 else wrapped


def angle_between_vectors(a: PointLike, b: PointLike) -> float | None:
    """Unsigned angle between two vectors in ``[0, 180]``.

    Uses ``atan2(|a×b|, a·b)`` which is numerically stable near 0° and 180°.
    """
    va, vb = as_point(a), as_point(b)
    if va is None or vb is None or va.size != vb.size:
        return None
    na, nb = float(np.linalg.norm(va)), float(np.linalg.norm(vb))
    if na < EPS_LENGTH or nb < EPS_LENGTH:
        return None
    if va.size == 2:
        cross = abs(va[0] * vb[1] - va[1] * vb[0])
    else:
        cross = float(np.linalg.norm(np.cross(va, vb)))
    dot = float(np.dot(va, vb))
    return math.degrees(math.atan2(cross, dot))


def joint_angle(a: PointLike, b: PointLike, c: PointLike) -> float | None:
    """Internal angle at vertex ``b`` formed by segments ``b→a`` and ``b→c``.

    Returns degrees in ``[0, 180]``: 180° means the three points are collinear
    with ``b`` between them (e.g. a fully straight knee). Works in 2D or 3D;
    coordinate handedness does not matter for an unsigned angle.
    """
    pa, pb, pc = as_point(a), as_point(b), as_point(c)
    if pa is None or pb is None or pc is None:
        return None
    if not (pa.size == pb.size == pc.size):
        return None
    return angle_between_vectors(pa - pb, pc - pb)


def flexion_from_internal_angle(internal_angle: float | None) -> float | None:
    """Convert an internal joint angle (180° = straight) to flexion (0° = straight)."""
    if internal_angle is None or not math.isfinite(internal_angle):
        return None
    return 180.0 - internal_angle


def signed_line_angle(
    p1: PointLike, p2: PointLike, reference: PointLike = None
) -> float | None:
    """Signed angle of the vector ``p1→p2`` relative to ``reference``.

    2D, y-up Cartesian. ``reference`` defaults to the +x axis. The result is in
    ``(-180, 180]`` with counter-clockwise positive.
    """
    a, b = as_point(p1, dims=2), as_point(p2, dims=2)
    if a is None or b is None:
        return None
    v = b - a
    if float(np.linalg.norm(v)) < EPS_LENGTH:
        return None
    if reference is None:
        ref = np.array([1.0, 0.0])
    else:
        ref = as_point(reference, dims=2)
        if ref is None or float(np.linalg.norm(ref)) < EPS_LENGTH:
            return None
    ang = math.degrees(math.atan2(v[1], v[0]) - math.atan2(ref[1], ref[0]))
    return wrap_angle_degrees(ang)


def pelvis_orientation(left_hip: PointLike, right_hip: PointLike) -> float | None:
    """Orientation of the pelvis line, measured on the vector right hip → left hip.

    2D y-up frame, relative to +x, in ``(-180, 180]``.
    """
    return signed_line_angle(right_hip, left_hip)


def shoulder_orientation(
    left_shoulder: PointLike, right_shoulder: PointLike
) -> float | None:
    """Orientation of the shoulder line, vector right shoulder → left shoulder."""
    return signed_line_angle(right_shoulder, left_shoulder)


def hip_shoulder_separation(
    pelvis_angle: float | None, thorax_angle: float | None
) -> float | None:
    """Signed separation ``thorax − pelvis`` wrapped to ``(-180, 180]``.

    Positive means the thorax line is rotated counter-clockwise relative to the
    pelvis line in whatever frame both angles were measured in. Callers apply
    the sport-specific sign convention (see ``metrics``).
    """
    if pelvis_angle is None or thorax_angle is None:
        return None
    if not (math.isfinite(pelvis_angle) and math.isfinite(thorax_angle)):
        return None
    return wrap_angle_degrees(thorax_angle - pelvis_angle)


def transverse_orientation(
    left: PointLike, right: PointLike
) -> float | None:
    """Top-down orientation of a bilateral segment from 3D camera-frame points.

    Input frame: MediaPipe world/camera convention — x right, y down, z away
    from the camera. Viewed from above (up = −y), the horizontal plane is
    spanned by (x, z) and is right-handed, so the angle is ``atan2(Δz, Δx)`` on
    the vector right → left. Vertical (y) components are ignored.
    """
    l3, r3 = as_point(left, dims=3), as_point(right, dims=3)
    if l3 is None or r3 is None:
        return None
    dx, dz = l3[0] - r3[0], l3[2] - r3[2]
    if math.hypot(dx, dz) < EPS_LENGTH:
        return None
    return wrap_angle_degrees(math.degrees(math.atan2(dz, dx)))


def segment_angle_from_vertical(lower: PointLike, upper: PointLike) -> float | None:
    """Signed angle of the segment ``lower→upper`` from the +y (up) axis.

    2D, y-up. Positive when the segment leans toward +x. Range ``(-180, 180]``.
    """
    a, b = as_point(lower, dims=2), as_point(upper, dims=2)
    if a is None or b is None:
        return None
    v = b - a
    if float(np.linalg.norm(v)) < EPS_LENGTH:
        return None
    # angle from +y toward +x is atan2(x, y)
    return wrap_angle_degrees(math.degrees(math.atan2(v[0], v[1])))


def midpoint(a: PointLike, b: PointLike) -> np.ndarray | None:
    pa, pb = as_point(a), as_point(b)
    if pa is None or pb is None or pa.size != pb.size:
        return None
    return (pa + pb) / 2.0


def distance(a: PointLike, b: PointLike) -> float | None:
    pa, pb = as_point(a), as_point(b)
    if pa is None or pb is None or pa.size != pb.size:
        return None
    return float(np.linalg.norm(pa - pb))


def unwrap_degrees(series: np.ndarray) -> np.ndarray:
    """Unwrap a degree series (NaN-tolerant) so derivatives do not jump at ±180°."""
    out = np.array(series, dtype=float, copy=True)
    finite = np.isfinite(out)
    if finite.sum() < 2:
        return out
    vals = out[finite]
    out[finite] = np.degrees(np.unwrap(np.radians(vals)))
    return out


# --- Vectorised helpers used by the metric layer -------------------------------------


def joint_angle_series(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Row-wise :func:`joint_angle` for ``(N, D)`` arrays; NaN where invalid."""
    ba = a - b
    bc = c - b
    na = np.linalg.norm(ba, axis=-1)
    nc = np.linalg.norm(bc, axis=-1)
    if ba.shape[-1] == 2:
        cross = np.abs(ba[..., 0] * bc[..., 1] - ba[..., 1] * bc[..., 0])
    else:
        cross = np.linalg.norm(np.cross(ba, bc), axis=-1)
    dot = np.sum(ba * bc, axis=-1)
    with np.errstate(invalid="ignore"):
        ang = np.degrees(np.arctan2(cross, dot))
    bad = (na < EPS_LENGTH) | (nc < EPS_LENGTH) | ~np.isfinite(ang)
    ang[bad] = np.nan
    return ang


def transverse_orientation_series(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    """Row-wise :func:`transverse_orientation` for ``(N, 3)`` arrays."""
    dx = left[:, 0] - right[:, 0]
    dz = left[:, 2] - right[:, 2]
    mag = np.hypot(dx, dz)
    with np.errstate(invalid="ignore"):
        ang = np.degrees(np.arctan2(dz, dx))
    ang[(mag < EPS_LENGTH) | ~np.isfinite(ang)] = np.nan
    return ang


def wrap_series(series: np.ndarray) -> np.ndarray:
    """Vectorised wrap to ``(-180, 180]`` preserving NaN."""
    s = np.asarray(series, dtype=float)
    out = np.mod(s + 180.0, 360.0) - 180.0
    out[out == -180.0] = 180.0
    return out
