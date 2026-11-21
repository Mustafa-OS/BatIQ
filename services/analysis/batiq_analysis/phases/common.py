"""Shared temporal evidence: ground estimate and foot-contact detection.

A foot is considered *in contact* when, in the camera-motion-compensated
frame, it is both nearly stationary and close to the estimated ground line.
Each condition is a soft (logistic) score so the combined contact probability
degrades gracefully with noise instead of flipping on a single threshold.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .. import landmarks as L
from ..kinematics import Kinematics
from ..signal import speed


@dataclass
class ContactConfig:
    speed_threshold_bh: float = 0.95  # foot speed (BH/s) at which contact prob = 0.5
    speed_softness: float = 0.25
    height_threshold_bh: float = 0.055  # height above ground (BH) at prob = 0.5
    height_softness: float = 0.015
    enter: float = 0.55
    exit: float = 0.40


@dataclass
class Stance:
    start: int
    end: int  # inclusive
    onset_t: float  # refined sub-frame onset (ms)
    onset_sharpness: float  # 0–1: how abrupt the deceleration into contact is
    # False when the foot was already down the first time it was measured (the athlete
    # walked into frame, or the foot was hidden just before): the true onset is earlier
    # than ``onset_t`` by an unknown amount, so it must not be reported as a contact time.
    onset_observed: bool = True


@dataclass
class FootSignal:
    side: str
    contact_point: np.ndarray  # (N, 2) lowest foot point, stabilised px
    centroid: np.ndarray  # (N, 2) mean of ankle/heel/toe
    speed_bh: np.ndarray  # (N,)
    height_bh: np.ndarray  # (N,)
    prob: np.ndarray  # (N,)
    vis: np.ndarray  # (N,)
    stances: list[Stance] = field(default_factory=list)


def _foot_indices(side: str) -> tuple[int, int, int]:
    return L.side_index(side, "ankle"), L.side_index(side, "heel"), L.side_index(side, "foot_index")


def _foot_points(kin: Kinematics, side: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    a, h, f = _foot_indices(side)
    pts = kin.px[:, [a, h, f], :]  # (N, 3, 2)
    vis = kin.vis[:, [a, h, f]]
    # lowest point (max y) among available foot landmarks
    y = np.where(np.isfinite(pts[:, :, 1]), pts[:, :, 1], -np.inf)
    lowest = np.argmax(y, axis=1)
    contact = pts[np.arange(kin.n), lowest]
    contact[~np.isfinite(y.max(axis=1))] = np.nan
    centroid = np.nanmean(pts, axis=1) if np.isfinite(pts).any() else np.full((kin.n, 2), np.nan)
    v = np.nanmean(kin.vel[:, [a, h, f], :], axis=1)
    return contact, centroid, speed(v) / kin.bh, vis.mean(axis=1)


def fit_ground_line(points: np.ndarray, rng: np.random.Generator | None = None, tol_px: float = 6.0) -> tuple[float, float] | None:
    """Robust fit ``y = a + b·x`` through candidate contact points (RANSAC + LSQ)."""
    pts = points[np.all(np.isfinite(points), axis=1)]
    if len(pts) < 4:
        return None
    rng = rng or np.random.default_rng(7)
    best_inl = None
    best_n = -1
    for _ in range(200):
        i, j = rng.choice(len(pts), size=2, replace=False)
        (x1, y1), (x2, y2) = pts[i], pts[j]
        if abs(x2 - x1) < 1e-6:
            continue
        b = (y2 - y1) / (x2 - x1)
        if abs(b) > 0.35:  # ground cannot be steep in a usable side-on clip
            continue
        a = y1 - b * x1
        res = np.abs(pts[:, 1] - (a + b * pts[:, 0]))
        inl = res < tol_px
        n = int(inl.sum())
        if n > best_n:
            best_n, best_inl = n, inl
    if best_inl is None or best_n < 3:
        # Degenerate (e.g. all x equal): horizontal line at the median.
        return float(np.median(pts[:, 1])), 0.0
    sel = pts[best_inl]
    if np.ptp(sel[:, 0]) < 1e-6:
        return float(np.median(sel[:, 1])), 0.0
    b, a = np.polyfit(sel[:, 0], sel[:, 1], 1)
    return float(a), float(b)


def _logistic(x: np.ndarray, x0: float, s: float) -> np.ndarray:
    with np.errstate(over="ignore", invalid="ignore"):
        return 1.0 / (1.0 + np.exp((x - x0) / s))


def _stances_from_prob(prob: np.ndarray, t: np.ndarray, cfg: ContactConfig, speed_bh: np.ndarray) -> list[Stance]:
    n = prob.size
    stances: list[Stance] = []
    in_c = False
    start = 0
    p = np.where(np.isfinite(prob), prob, 0.0)
    for k in range(n):
        if not in_c and p[k] >= cfg.enter:
            in_c, start = True, k
        elif in_c and p[k] < cfg.exit:
            stances.append((start, k - 1))  # type: ignore[arg-type]
            in_c = False
    if in_c:
        stances.append((start, n - 1))  # type: ignore[arg-type]
    # merge stances separated by a single noisy sample
    merged: list[tuple[int, int]] = []
    for s, e in stances:  # type: ignore[misc]
        if merged and s - merged[-1][1] <= 2:
            merged[-1] = (merged[-1][0], e)
        else:
            merged.append((s, e))
    out = []
    dt = float(np.median(np.diff(t))) if t.size > 1 else 33.0
    for s, e in merged:
        # sub-frame onset: interpolate the 0.5 crossing between s-1 and s
        if s > 0 and np.isfinite(prob[s - 1]) and p[s] > p[s - 1]:
            frac = (0.5 - p[s - 1]) / (p[s] - p[s - 1])
            frac = float(np.clip(frac, 0.0, 1.0))
            onset = float(t[s - 1] + frac * (t[s] - t[s - 1]))
        else:
            onset = float(t[s])
        # The onset is only observed if the foot was measured *off* the ground shortly
        # before: the last finite sample before ``s`` lies within a short gap and is below
        # the contact threshold. Otherwise the stance was already under way when tracking began.
        prev = np.flatnonzero(np.isfinite(prob[:s]))
        observed = bool(prev.size) and (t[s] - t[prev[-1]]) <= max(2.5 * dt, 100.0) and prob[prev[-1]] < cfg.enter
        # sharpness: speed drop from the ~80 ms before onset to the first stance samples
        pre_n = max(1, int(round(80.0 / dt)))
        pre = speed_bh[max(0, s - pre_n) : s]
        post = speed_bh[s : min(n, s + max(1, pre_n // 2) + 1)]
        pre_v = float(np.nanmax(pre)) if pre.size and np.isfinite(pre).any() else np.nan
        post_v = float(np.nanmean(post)) if post.size and np.isfinite(post).any() else np.nan
        if np.isfinite(pre_v) and np.isfinite(post_v) and pre_v > 0:
            sharp = float(np.clip((pre_v - post_v) / max(pre_v, 1e-6), 0.0, 1.0))
        else:
            sharp = 0.3
        out.append(Stance(start=s, end=e, onset_t=onset, onset_sharpness=sharp, onset_observed=observed))
    return out


def detect_foot_contacts(kin: Kinematics, cfg: ContactConfig | None = None) -> tuple[dict[str, FootSignal], tuple[float, float] | None]:
    cfg = cfg or ContactConfig()
    raw = {s: _foot_points(kin, s) for s in L.SIDES}
    # Ground candidates: slow foot samples from both feet.
    cand = []
    for s in L.SIDES:
        contact, _, spd, vis = raw[s]
        ok = np.isfinite(spd) & (vis > 0.35) & np.all(np.isfinite(contact), axis=1)
        if ok.sum() == 0:
            continue
        thr = min(cfg.speed_threshold_bh, float(np.nanpercentile(spd[ok], 35)))
        sel = ok & (spd <= max(thr, 0.3))
        cand.append(contact[sel])
    pts = np.concatenate(cand) if cand else np.empty((0, 2))
    ground = fit_ground_line(pts, tol_px=max(4.0, 0.02 * kin.body_h))

    feet: dict[str, FootSignal] = {}
    for s in L.SIDES:
        contact, centroid, spd, vis = raw[s]
        if ground is not None:
            a, b = ground
            gy = a + b * contact[:, 0]
            h = (gy - contact[:, 1]) / kin.bh
        else:
            # Without a ground estimate, use height relative to the clip's lowest foot positions.
            low = np.nanpercentile(contact[:, 1], 90) if np.isfinite(contact[:, 1]).any() else np.nan
            h = (low - contact[:, 1]) / kin.bh
        p_v = _logistic(spd, cfg.speed_threshold_bh, cfg.speed_softness)
        p_h = _logistic(np.maximum(h, -0.2), cfg.height_threshold_bh, cfg.height_softness)
        prob = p_v * p_h
        prob[(vis < 0.25) | ~np.isfinite(spd)] = np.nan
        sig = FootSignal(side=s, contact_point=contact, centroid=centroid, speed_bh=spd, height_bh=h, prob=prob, vis=vis)
        sig.stances = _stances_from_prob(prob, kin.t, cfg, spd)
        feet[s] = sig
    return feet, ground


def clamp01(x: float) -> float:
    return float(min(1.0, max(0.0, x)))


def fps_factor(fps: float) -> float:
    """How well the sampling rate supports event timing (0–1)."""
    if fps >= 100:
        return 1.0
    if fps >= 50:
        return 0.92
    if fps >= 28:
        return 0.8
    if fps >= 20:
        return 0.6
    return 0.4


def angle_sampling_factor(fps: float) -> float:
    """Frame-rate factor for a body angle sampled at an event (0–1).

    Coarse timing already lowers such a value's confidence twice: through the event's own
    confidence (which includes :func:`fps_factor`) and through the stability term, which
    charges the angle's rate of change over the event's timing window (wider at low frame
    rates). Applying :func:`fps_factor` a third time withheld every angle at 25 fps even
    when the moments were placed correctly. What remains for the frame rate itself is
    blur and coarser pose updates, so the factor only bites below 24 fps: 1.0 at 24 fps
    and above, falling to 0.7 at 15 fps (the lowest accepted rate).
    """
    return clamp01(0.7 + 0.3 * (fps - 15.0) / 9.0) if fps < 24.0 else 1.0


def plausibility(value_ms: float, lo: float, hi: float, soft: float) -> float:
    """1 inside ``[lo, hi]``, decaying linearly to 0 over ``soft`` ms outside."""
    if lo <= value_ms <= hi:
        return 1.0
    d = lo - value_ms if value_ms < lo else value_ms - hi
    return clamp01(1.0 - d / soft)
