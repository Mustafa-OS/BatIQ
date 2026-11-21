"""Helpers to emit downsampled, JSON-friendly time series for charts."""

from __future__ import annotations

import numpy as np

from ..types import TimeSeries


def make_series(
    key: str,
    label: str,
    unit: str,
    t: np.ndarray,
    values: np.ndarray,
    conf: np.ndarray,
    method: str = "",
    max_points: int = 360,
    t_range: tuple[float, float] | None = None,
) -> TimeSeries:
    t = np.asarray(t, dtype=float)
    v = np.asarray(values, dtype=float)
    c = np.asarray(conf, dtype=float)
    if t_range is not None:
        m = (t >= t_range[0]) & (t <= t_range[1])
        t, v, c = t[m], v[m], c[m]
    step = max(1, int(np.ceil(t.size / max_points)))
    t, v, c = t[::step], v[::step], c[::step]
    return TimeSeries(
        key=key,
        label=label,
        unit=unit,
        t_ms=[round(float(x), 1) for x in t],
        values=[round(float(x), 2) if np.isfinite(x) else None for x in v],
        confidence=[round(float(np.clip(x, 0, 1)), 2) if np.isfinite(x) else 0.0 for x in c],
        method=method,
    )


def vis_conf(vis: np.ndarray, idxs: list[int]) -> np.ndarray:
    """Per-sample confidence from the minimum visibility of the involved landmarks."""
    v = np.min(vis[:, idxs], axis=1)
    return np.clip((v - 0.3) / 0.55, 0.0, 1.0)
