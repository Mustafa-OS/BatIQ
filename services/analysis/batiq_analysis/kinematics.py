"""Analysis-ready kinematic signals derived from a :class:`PoseSeries`.

All 2D quantities are in **stabilised reference-frame pixels** (camera motion
removed) with image orientation (y down). Speeds and distances are also
expressed in *body heights* (BH): the athlete's apparent standing height in
pixels, estimated from segment lengths. BH-normalised thresholds make event
rules independent of resolution and camera distance.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import landmarks as L
from .signal import SmoothingConfig, default_sigma_ms, estimate_velocity, smooth_landmark_series, speed
from .types import PoseSeries

# Anthropometric ratio: (trunk + thigh + shank) ≈ 0.779 × standing height
# (shoulder 0.818H, hip 0.530H, knee 0.285H, ankle 0.039H; Drillis & Contini).
SEGMENT_SUM_TO_HEIGHT = 0.779


@dataclass
class Kinematics:
    t: np.ndarray
    fps: float
    dt_ms: float
    px_raw: np.ndarray  # (N, L, 2) stabilised pixels, raw
    px: np.ndarray  # (N, L, 2) stabilised pixels, smoothed
    img_px: np.ndarray  # (N, L, 2) un-stabilised pixels, smoothed (for 2D angles)
    vel: np.ndarray  # (N, L, 2) px/s, stabilised
    vis: np.ndarray  # (N, L)
    world: np.ndarray  # (N, L, 3) smoothed model-3D
    detected: np.ndarray
    body_h: float  # apparent standing height, px (clip-level robust estimate)
    width: int
    height: int
    body_h_t: np.ndarray | None = None  # (N,) per-frame apparent height, px (handles zoom / distance changes)
    # Wrists kept down to a much lower visibility, for timing a swing only: filmed down the
    # pitch or from behind, the hands are often hidden behind the body, and the pose model's
    # guess at where they are still follows the swing. (N, 2, 2) stabilised px and (N, 2, 3)
    # model-3D, left then right. Never used for a measured value.
    wrists_px_loose: np.ndarray | None = None
    wrists_world_loose: np.ndarray | None = None

    @property
    def bh(self) -> np.ndarray:
        """Per-frame body-height scale (px); falls back to the clip-level value."""
        if self.body_h_t is None:
            return np.full(self.n, self.body_h)
        return self.body_h_t

    @property
    def n(self) -> int:
        return int(self.t.shape[0])

    def p(self, idx: int, smoothed: bool = True) -> np.ndarray:
        return (self.px if smoothed else self.px_raw)[:, idx, :]

    def mid(self, a: int, b: int, smoothed: bool = True) -> np.ndarray:
        arr = self.px if smoothed else self.px_raw
        return (arr[:, a, :] + arr[:, b, :]) / 2.0

    def speed_bh(self, idx: int) -> np.ndarray:
        return speed(self.vel[:, idx, :]) / self.bh

    def mid_vel(self, a: int, b: int) -> np.ndarray:
        return (self.vel[:, a, :] + self.vel[:, b, :]) / 2.0

    def vis_of(self, idxs: list[int] | tuple[int, ...], mask: np.ndarray | None = None) -> float:
        v = self.vis[:, list(idxs)]
        if mask is not None:
            v = v[mask]
        if v.size == 0:
            return 0.0
        return float(np.mean(v))


def world_height(kin: "Kinematics") -> float | None:
    """Rough standing height in the pose model's 3D units (median head-to-heel span)."""
    W = kin.world
    top = W[:, L.NOSE, 1]
    heel = np.nanmax(W[:, [L.L_HEEL, L.R_HEEL, L.L_ANKLE, L.R_ANKLE], 1], axis=1)
    span = heel - top
    span = span[np.isfinite(span) & (span > 0.5)]
    if span.size < 3:
        return None
    return float(np.median(span)) * 1.08  # the nose sits ~8% below the top of the head


def estimate_body_height_px(px: np.ndarray, vis: np.ndarray) -> float | None:
    """Robust apparent standing height in pixels from segment lengths."""

    def seg(a: int, b: int) -> np.ndarray:
        d = np.linalg.norm(px[:, a] - px[:, b], axis=1)
        ok = (vis[:, a] > 0.5) & (vis[:, b] > 0.5) & np.isfinite(d)
        return d[ok]

    def p90(x: np.ndarray) -> float | None:
        return float(np.percentile(x, 90)) if x.size >= 3 else None

    sh_mid = (px[:, L.L_SHOULDER] + px[:, L.R_SHOULDER]) / 2
    hip_mid = (px[:, L.L_HIP] + px[:, L.R_HIP]) / 2
    trunk_d = np.linalg.norm(sh_mid - hip_mid, axis=1)
    trunk_ok = (
        (vis[:, [L.L_SHOULDER, L.R_SHOULDER, L.L_HIP, L.R_HIP]].min(axis=1) > 0.5) & np.isfinite(trunk_d)
    )
    trunk = p90(trunk_d[trunk_ok])
    thighs = [x for x in (p90(seg(L.L_HIP, L.L_KNEE)), p90(seg(L.R_HIP, L.R_KNEE))) if x is not None]
    shanks = [x for x in (p90(seg(L.L_KNEE, L.L_ANKLE)), p90(seg(L.R_KNEE, L.R_ANKLE))) if x is not None]
    if trunk is None or not thighs or not shanks:
        # Fallback: vertical extent nose→ankles.
        ys = px[:, :, 1]
        ok = vis > 0.5
        ext = []
        for k in range(px.shape[0]):
            yk = ys[k][ok[k] & np.isfinite(ys[k])]
            if yk.size >= 8:
                ext.append(yk.max() - yk.min())
        if len(ext) < 3:
            return None
        return float(np.percentile(ext, 90)) * 1.08
    return (trunk + max(thighs) + max(shanks)) / SEGMENT_SUM_TO_HEIGHT


def body_height_series(px: np.ndarray, vis: np.ndarray, t: np.ndarray, global_bh: float, window_ms: float = 400.0) -> np.ndarray:
    """Per-frame apparent height: rolling 80th percentile of segment-sum heights.

    The rolling upper percentile undoes momentary foreshortening while still
    following genuine scale changes (zoom, athlete moving nearer the camera).
    """
    n = px.shape[0]

    def seg_len(a: int, b: int) -> np.ndarray:
        d = np.linalg.norm(px[:, a] - px[:, b], axis=1)
        d[(vis[:, a] < 0.5) | (vis[:, b] < 0.5)] = np.nan
        return d

    sh_mid = (px[:, L.L_SHOULDER] + px[:, L.R_SHOULDER]) / 2
    hip_mid = (px[:, L.L_HIP] + px[:, L.R_HIP]) / 2
    trunk = np.linalg.norm(sh_mid - hip_mid, axis=1)
    trunk[vis[:, [L.L_SHOULDER, L.R_SHOULDER, L.L_HIP, L.R_HIP]].min(axis=1) < 0.5] = np.nan
    thigh = np.fmax(seg_len(L.L_HIP, L.L_KNEE), seg_len(L.R_HIP, L.R_KNEE))
    shank = np.fmax(seg_len(L.L_KNEE, L.L_ANKLE), seg_len(L.R_KNEE, L.R_ANKLE))
    inst = (trunk + thigh + shank) / SEGMENT_SUM_TO_HEIGHT
    out = np.full(n, np.nan)
    for k in range(n):
        m = np.abs(t - t[k]) <= window_ms
        v = inst[m]
        v = v[np.isfinite(v)]
        if v.size >= 3:
            out[k] = np.percentile(v, 80)
    ok = np.isfinite(out)
    if ok.sum() == 0:
        return np.full(n, global_bh)
    out = np.interp(t, t[ok], out[ok])
    return np.clip(out, 0.6 * global_bh, 1.6 * global_bh)


def build_kinematics(series: PoseSeries) -> Kinematics:
    t = series.t_ms.astype(float)
    if t.size < 2:
        raise ValueError("need at least two frames")
    dt = float(np.median(np.diff(t)))
    fps = 1000.0 / dt if dt > 0 else 0.0

    stab = series.stabilized_pixels()
    img = series.pixels()
    # Treat low-confidence landmarks as missing for smoothing/derivatives.
    vis = series.vis.copy()
    mask = (vis < 0.2) | ~series.detected[:, None]
    stab_m = stab.copy()
    stab_m[mask] = np.nan
    img_m = img.copy()
    img_m[mask] = np.nan

    sig_pos = default_sigma_ms(t, factor=0.6, floor=6.0)
    cfg_pos = SmoothingConfig(sigma_ms=sig_pos, max_gap_ms=max(120.0, 3 * dt))
    weights = np.clip(vis, 0.05, 1.0)
    px = smooth_landmark_series(stab_m, t, cfg_pos, weights=weights)
    img_s = smooth_landmark_series(img_m, t, cfg_pos, weights=weights)
    sig_vel = default_sigma_ms(t, factor=1.1, floor=12.0)
    vel = estimate_velocity(stab_m, t, SmoothingConfig(sigma_ms=sig_vel, max_gap_ms=max(120.0, 3 * dt)), weights=weights)

    world = series.world.copy()
    world[mask] = np.nan
    world_s = smooth_landmark_series(world, t, SmoothingConfig(sigma_ms=default_sigma_ms(t, factor=1.0, floor=10.0), max_gap_ms=max(120.0, 3 * dt)), weights=weights)

    loose = ((vis < 0.02) | ~series.detected[:, None])[:, [L.L_WRIST, L.R_WRIST]]
    wp = stab[:, [L.L_WRIST, L.R_WRIST], :].copy()
    wp[loose] = np.nan
    ww = series.world[:, [L.L_WRIST, L.R_WRIST], :].copy()
    ww[loose] = np.nan
    wvis = np.clip(vis[:, [L.L_WRIST, L.R_WRIST]], 0.05, 1.0)
    wrists_px_loose = smooth_landmark_series(wp, t, cfg_pos, weights=wvis)
    wrists_world_loose = smooth_landmark_series(ww, t, SmoothingConfig(sigma_ms=default_sigma_ms(t, factor=1.0, floor=10.0), max_gap_ms=max(120.0, 3 * dt)), weights=wvis)

    bh = estimate_body_height_px(img_s, vis)
    if bh is None or not np.isfinite(bh) or bh <= 1:
        bh = float(series.height) * 0.6
    bh_t = body_height_series(img_s, vis, t, float(bh))
    return Kinematics(
        t=t,
        fps=fps,
        dt_ms=dt,
        px_raw=stab_m,
        px=px,
        img_px=img_s,
        vel=vel,
        vis=vis,
        world=world_s,
        detected=series.detected.astype(bool),
        body_h=float(bh),
        width=series.width,
        height=series.height,
        body_h_t=bh_t,
        wrists_px_loose=wrists_px_loose,
        wrists_world_loose=wrists_world_loose,
    )
