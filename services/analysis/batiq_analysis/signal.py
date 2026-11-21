"""Time-aware smoothing and differentiation for landmark trajectories.

Both operations use **Gaussian-weighted local linear regression** evaluated at
each sample time. Unlike frame-index filters (e.g. Savitzky–Golay) this handles
irregular timestamps (variable-frame-rate phone video, dropped frames) and
missing samples (NaN) naturally:

* each output sample is the intercept (smoothing) or slope (velocity) of a
  weighted least-squares line fitted to neighbouring samples;
* weights are ``w_j = exp(-0.5 * ((t_j - t_i) / sigma)^2) * c_j`` where ``c_j``
  is an optional per-sample confidence (visibility);
* samples further than ``max_gap_ms`` from the nearest valid neighbour are not
  bridged: the output stays NaN there rather than inventing motion.

The filter is deliberately conservative (sigma is a fraction of the frame
interval by default) so fast real movement — e.g. the hands near
impact — is not flattened. Raw estimates are always kept separately.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SmoothingConfig:
    sigma_ms: float = 20.0
    """Gaussian kernel width in milliseconds."""
    window_sigmas: float = 2.5
    """Samples beyond ``window_sigmas * sigma_ms`` get zero weight."""
    max_gap_ms: float = 150.0
    """Do not output values when no valid sample lies within this distance."""
    min_weight: float = 0.15
    """Minimum total weight required for an output sample (in units of a
    single fully-confident sample at zero distance)."""


def default_sigma_ms(timestamps_ms: np.ndarray, factor: float = 0.75, floor: float = 8.0) -> float:
    """Kernel width tied to the sampling interval: ``factor × median Δt``."""
    t = np.asarray(timestamps_ms, dtype=float)
    if t.size < 2:
        return floor
    dt = np.diff(t)
    dt = dt[np.isfinite(dt) & (dt > 0)]
    if dt.size == 0:
        return floor
    return max(floor, factor * float(np.median(dt)))


def _validate(points: np.ndarray, timestamps: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    pts = np.asarray(points, dtype=float)
    t = np.asarray(timestamps, dtype=float).reshape(-1)
    if pts.shape[0] != t.shape[0]:
        raise ValueError("points and timestamps must have the same length")
    if t.size and not np.all(np.isfinite(t)):
        raise ValueError("timestamps must be finite")
    if t.size > 1 and np.any(np.diff(t) <= 0):
        raise ValueError("timestamps must be strictly increasing")
    return pts, t


def _local_linear(
    points: np.ndarray,
    timestamps: np.ndarray,
    config: SmoothingConfig,
    weights: np.ndarray | None,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (intercepts, slopes_per_ms) of the weighted local linear fit."""
    pts, t = _validate(points, timestamps)
    flat = pts.reshape(pts.shape[0], -1)  # (N, D)
    n, d = flat.shape
    level = np.full((n, d), np.nan)
    slope = np.full((n, d), np.nan)
    if n == 0:
        return level.reshape(pts.shape), slope.reshape(pts.shape)

    conf = np.ones(n) if weights is None else np.asarray(weights, dtype=float).reshape(n, -1)
    if conf.ndim == 2 and conf.shape[1] not in (1, d):
        # per-landmark weights for (N, L, C) points: broadcast over the last axis
        reps = d // conf.shape[1]
        conf = np.repeat(conf, reps, axis=1)
    conf = np.clip(np.where(np.isfinite(conf), conf, 0.0), 0.0, 1.0)
    if conf.ndim == 1:
        conf = conf[:, None]
    sigma = max(float(config.sigma_ms), 1e-6)
    half = config.window_sigmas * sigma

    # Dense kernel matrix K[i, j] = exp(-0.5 ((t_j - t_i)/sigma)^2), zero outside window.
    dt = t[None, :] - t[:, None]
    kernel = np.exp(-0.5 * (dt / sigma) ** 2)
    kernel[np.abs(dt) > half] = 0.0
    tt = t - t[0]  # shift for numerical conditioning

    for col in range(d):
        y = flat[:, col]
        c = conf[:, col if conf.shape[1] > 1 else 0]
        valid = np.isfinite(y) & (c > 0)
        if not valid.any():
            continue
        wv = np.where(valid, c, 0.0)
        y0 = np.where(valid, y, 0.0)
        w = kernel * wv[None, :]
        s0 = w.sum(axis=1)
        s1 = w @ tt
        s2 = w @ (tt * tt)
        sy = w @ y0
        sty = w @ (tt * y0)
        with np.errstate(invalid="ignore", divide="ignore"):
            mt = s1 / s0  # weighted mean time (absolute, shifted)
            my = sy / s0
            var_t = s2 / s0 - mt * mt
            cov = sty / s0 - mt * my
            b = cov / var_t
            a = my + b * (tt - mt)
        # Gap test: distance to nearest valid sample.
        tv = t[valid]
        pos = np.searchsorted(tv, t)
        left = np.where(pos > 0, t - tv[np.clip(pos - 1, 0, tv.size - 1)], np.inf)
        right = np.where(pos < tv.size, tv[np.clip(pos, 0, tv.size - 1)] - t, np.inf)
        nearest = np.minimum(left, right)
        ok = (s0 >= config.min_weight) & (nearest <= config.max_gap_ms)
        has_slope = ok & (var_t > 1e-6)
        level[:, col] = np.where(has_slope, a, np.where(ok, my, np.nan))
        slope[:, col] = np.where(has_slope, b, np.nan)
    return level.reshape(pts.shape), slope.reshape(pts.shape)


def smooth_landmark_series(
    points: np.ndarray,
    timestamps: np.ndarray,
    config: SmoothingConfig | None = None,
    weights: np.ndarray | None = None,
) -> np.ndarray:
    """Smooth an ``(N, ...)`` trajectory sampled at ``timestamps`` (ms).

    Returns an array of the same shape; NaN where there is insufficient support.
    """
    cfg = config or SmoothingConfig(sigma_ms=default_sigma_ms(np.asarray(timestamps)))
    level, _ = _local_linear(points, timestamps, cfg, weights)
    return level


def estimate_velocity(
    points: np.ndarray,
    timestamps: np.ndarray,
    config: SmoothingConfig | None = None,
    weights: np.ndarray | None = None,
) -> np.ndarray:
    """Velocity (units per **second**) of an ``(N, ...)`` trajectory.

    Uses the local-linear slope, so it is robust to uneven sampling. Endpoints
    use one-sided support and are therefore less certain.
    """
    t = np.asarray(timestamps, dtype=float)
    cfg = config or SmoothingConfig(sigma_ms=default_sigma_ms(t, factor=1.25, floor=15.0))
    _, slope = _local_linear(points, t, cfg, weights)
    return slope * 1000.0


def speed(velocity: np.ndarray) -> np.ndarray:
    """Euclidean norm over the last axis (NaN-preserving)."""
    v = np.asarray(velocity, dtype=float)
    return np.sqrt(np.sum(v * v, axis=-1))


def interpolate_at(t_query: float, t: np.ndarray, values: np.ndarray) -> float | None:
    """Linear interpolation of a 1D NaN-tolerant series at ``t_query``."""
    t = np.asarray(t, dtype=float)
    v = np.asarray(values, dtype=float)
    ok = np.isfinite(v)
    if ok.sum() == 0:
        return None
    tv, vv = t[ok], v[ok]
    if t_query < tv[0] or t_query > tv[-1]:
        return None
    return float(np.interp(t_query, tv, vv))


def nearest_index(t: np.ndarray, t_query: float) -> int:
    t = np.asarray(t, dtype=float)
    i = int(np.searchsorted(t, t_query))
    if i <= 0:
        return 0
    if i >= t.size:
        return int(t.size - 1)
    return i if abs(t[i] - t_query) < abs(t[i - 1] - t_query) else i - 1


def window_mask(t: np.ndarray, start_ms: float, end_ms: float) -> np.ndarray:
    t = np.asarray(t, dtype=float)
    return (t >= start_ms) & (t <= end_ms)


def robust_range(values: np.ndarray, lo: float = 5, hi: float = 95) -> float | None:
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if v.size < 3:
        return None
    return float(np.percentile(v, hi) - np.percentile(v, lo))


def local_std(values: np.ndarray, center: int, half_width: int = 2) -> float | None:
    """Std-dev of a 1D series in ``[center-half_width, center+half_width]``."""
    v = np.asarray(values, dtype=float)
    lo, hi = max(0, center - half_width), min(v.size, center + half_width + 1)
    seg = v[lo:hi]
    seg = seg[np.isfinite(seg)]
    if seg.size < 2:
        return None
    return float(np.std(seg))
