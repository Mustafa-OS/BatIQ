"""Synthetic batters with known ground truth.

Test fixtures only: unit and integration tests of the swing detector, the rotation conventions
and the metrics use these. The app never shows them; every session and library clip in the
product comes from real footage.

A 3D stick figure plays a lofted straight drive in a *pitch frame* (metres):

* ``X`` points down the pitch toward the bowler, ``Y`` up, ``Z = X × Y`` (the off side of a
  right-hander, who faces +Z in the stance).
* The pelvis and the thorax each turn about the vertical by a scripted yaw ``ψ``: 0° side-on,
  + opening toward the bowler. Their difference is the true X-factor.

A pinhole camera placed off side, leg side, front-on (behind the bowler) or behind the batter
films the figure. The image landmarks are the projection, and the "world" landmarks are what a
pose model would report: camera-aligned metric coordinates (x right, y down, z away from the
camera), centred on the hips. Left-handers are the mirror image across the line of the pitch.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import landmarks as L
from .types import PoseSeries

STATURE_M = 1.8


@dataclass
class SyntheticTruth:
    events: dict[str, float]
    params: dict[str, float] = field(default_factory=dict)
    series: dict[str, np.ndarray] = field(default_factory=dict)


def _pl(t: np.ndarray, knots: list[tuple[float, float]]) -> np.ndarray:
    ks = np.array(knots, dtype=float)
    return np.interp(t, ks[:, 0], ks[:, 1])


def _smooth_pl(t: np.ndarray, knots: list[tuple[float, float]], sigma_ms: float = 25.0) -> np.ndarray:
    """Piecewise-linear profile lightly Gaussian-smoothed, still passing close to the knots."""
    dense_t = np.arange(t.min() - 300, t.max() + 300, 2.0)
    v = _pl(dense_t, knots)
    k = np.arange(-3 * sigma_ms, 3 * sigma_ms + 2, 2.0)
    g = np.exp(-0.5 * (k / sigma_ms) ** 2)
    g /= g.sum()
    vs = np.convolve(np.pad(v, (len(k) // 2, len(k) // 2), mode="edge"), g, mode="valid")
    return np.interp(t, dense_t, vs[: dense_t.size])


def _ry(psi_deg: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Rotate pitch-frame vector(s) ``v`` (3,) about +Y by ψ (per sample). Returns (N, 3)."""
    p = np.radians(psi_deg)
    c, s = np.cos(p), np.sin(p)
    x = c * v[0] + s * v[2]
    z = -s * v[0] + c * v[2]
    return np.stack([x, np.full_like(x, v[1]), z], axis=1)


def _ik(root: np.ndarray, end: np.ndarray, seg: float, bend: np.ndarray) -> np.ndarray:
    """Middle joint of a two-link chain, bending toward the ``bend`` direction (N, 3)."""
    d = end - root
    dist = np.linalg.norm(d, axis=1, keepdims=True)
    u = d / np.maximum(dist, 1e-9)
    h = np.sqrt(np.maximum(seg**2 - (np.minimum(dist, 2 * seg * 0.999) / 2) ** 2, 0.0))
    b = bend - np.sum(bend * u, axis=1, keepdims=True) * u
    b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
    return root + d / 2 + b * h


CAMERAS = {
    # name: (camera position relative to the batter in pitch frame (m), look-at height (m))
    "off_side": (np.array([0.0, 1.0, 7.0]), 0.9),
    "leg_side": (np.array([0.0, 1.0, -7.0]), 0.9),
    "front_on": (np.array([16.0, 1.6, 0.6]), 0.9),
    "behind": (np.array([-9.0, 1.4, 0.5]), 0.9),
    "angled": (np.array([5.5, 1.2, 5.5]), 0.9),
}


def _camera_basis(pos: np.ndarray, target: np.ndarray) -> np.ndarray:
    """Rows: camera x (right), y (down), z (forward) in pitch coordinates."""
    fwd = target - pos
    fwd /= np.linalg.norm(fwd)
    up = np.array([0.0, 1.0, 0.0])
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right)
    down = np.cross(fwd, right)
    return np.stack([right, down, fwd])


def batting_swing(
    camera: str = "front_on",
    batting_hand: str = "right",
    camera_yaw_deg: float | None = None,
    fps: float = 60.0,
    duration_ms: float = 2200.0,
    x_top: float = 25.0,
    stretch: float = 10.0,
    noise_px: float = 0.0,
    world_noise_m: float = 0.0,
    mirror_depth: bool = False,
    width: int = 1280,
    height: int = 720,
    seed: int = 0,
) -> tuple[PoseSeries, SyntheticTruth]:
    """A lofted straight drive: stance → backlift (top at 950 ms) → front foot down (1010 ms)
    → impact (1190 ms) → follow-through. ``x_top`` is the X-factor at the top of the backlift and
    ``stretch`` how much it grows early in the downswing. ``camera_yaw_deg`` places the camera on
    a circle instead of a named position: 0° behind the bowler, 90° square on the off side."""
    rng = np.random.default_rng(seed)
    t = np.arange(0.0, duration_ms, 1000.0 / fps)
    n = t.size
    H = STATURE_M
    T_TOP, T_FFC, T_IMP = 950.0, 1010.0, 1190.0

    # yaw profiles (degrees): pelvis opens first, the thorax lags then whips through
    pel_top = -10.0
    th_top = pel_top - x_top
    psi_p = _smooth_pl(t, [(0, 0), (600, 0), (T_TOP, pel_top), (T_TOP + 70, pel_top + stretch), (T_IMP, 38), (1450, 60), (duration_ms, 62)], 20)
    psi_t = _smooth_pl(t, [(0, -4), (600, -4), (T_TOP, th_top), (T_TOP + 70, th_top), (T_IMP, 22), (1450, 85), (duration_ms, 90)], 20)

    # pelvis centre: steps forward with the stride, dips slightly
    stride = 0.42
    hip_x = _smooth_pl(t, [(0, 0), (760, -0.04), (T_FFC, 0.16), (T_IMP, 0.22), (duration_ms, 0.24)], 30)
    hip_y = _smooth_pl(t, [(0, 0.95), (T_FFC, 0.9), (T_IMP, 0.88), (duration_ms, 0.92)], 30)
    hip_c = np.stack([hip_x, hip_y, np.zeros(n)], axis=1)
    sh_c = hip_c + np.array([0.0, 0.52, 0.0]) + _ry(psi_t, np.array([0.0, 0.0, 0.03])) - np.array([0.0, 0.0, 0.03])

    hips = {"left": hip_c + _ry(psi_p, np.array([0.13, 0.0, 0.0])), "right": hip_c + _ry(psi_p, np.array([-0.13, 0.0, 0.0]))}
    shoulders = {"left": sh_c + _ry(psi_t, np.array([0.19, 0.0, 0.0])), "right": sh_c + _ry(psi_t, np.array([-0.19, 0.0, 0.0]))}

    # feet: rear foot planted; front foot lifts at 760 ms and lands at T_FFC
    rear_ank = np.tile(np.array([-0.2, 0.08, 0.0]), (n, 1))
    s = np.clip((t - 760.0) / (T_FFC - 760.0), 0.0, 1.0)
    s3 = 0.4 * s + 0.6 * s * s * (3 - 2 * s)
    fx = 0.2 + stride * s3
    fy = 0.08 + 0.1 * np.sin(np.pi * s)
    front_ank = np.stack([fx, fy, np.zeros(n)], axis=1)

    # hands: swing plane along the pitch, just off-side of the body
    hx = _smooth_pl(t, [(0, 0.12), (600, 0.12), (T_TOP, -0.32), (T_IMP, 0.32), (1450, 0.45), (duration_ms, 0.3)], 22)
    hy = _smooth_pl(t, [(0, 0.82), (600, 0.84), (T_TOP, 1.55), (T_IMP, 0.62), (1450, 1.55), (duration_ms, 1.7)], 22)
    hz = _smooth_pl(t, [(0, 0.3), (T_TOP, 0.22), (T_IMP, 0.38), (duration_ms, 0.1)], 22)
    hands = np.stack([hx, hy, hz], axis=1)
    handle = np.array([0.0, 0.045, 0.0])
    wrists = {"left": hands + handle, "right": hands - handle}  # right-hander: left hand on top

    pts: dict[int, np.ndarray] = {}
    for side in L.SIDES:
        pts[L.side_index(side, "hip")] = hips[side]
        pts[L.side_index(side, "shoulder")] = shoulders[side]
        pts[L.side_index(side, "wrist")] = wrists[side]
        out = shoulders[side] - sh_c
        pts[L.side_index(side, "elbow")] = _ik(shoulders[side], wrists[side], 0.31, out - np.array([0.0, 0.4, 0.0]))
    pts[L.L_ANKLE], pts[L.R_ANKLE] = front_ank, rear_ank
    toe_dir = np.array([0.0, 0.0, 0.2])  # toes point to the off side
    for side, ank in (("left", front_ank), ("right", rear_ank)):
        pts[L.side_index(side, "knee")] = _ik(hips[side], ank, 0.45, np.tile(np.array([0.3, 0.0, 1.0]), (n, 1)))
        pts[L.side_index(side, "heel")] = ank + np.array([0.0, -0.06, -0.05])
        pts[L.side_index(side, "foot_index")] = ank + np.array([0.0, -0.08, 0.0]) + toe_dir
    # head: above the shoulders, looking down the pitch at the bowler
    head = sh_c + np.array([0.06, 0.25, 0.05])
    pts[L.NOSE] = head + np.array([0.1, 0.0, 0.02])
    pts[L.L_EAR] = head + np.array([0.0, 0.01, -0.07])
    pts[L.R_EAR] = head + np.array([0.0, 0.01, 0.09])
    for name, d in (
        ("left_eye_inner", (0.09, 0.03, -0.01)), ("left_eye", (0.085, 0.03, -0.03)), ("left_eye_outer", (0.075, 0.03, -0.05)),
        ("right_eye_inner", (0.09, 0.03, 0.04)), ("right_eye", (0.085, 0.03, 0.06)), ("right_eye_outer", (0.075, 0.03, 0.08)),
        ("mouth_left", (0.09, -0.05, 0.0)), ("mouth_right", (0.09, -0.05, 0.04)),
    ):
        pts[L.IDX[name]] = head + np.array(d)
    for side in L.SIDES:
        w = pts[L.side_index(side, "wrist")]
        e = pts[L.side_index(side, "elbow")]
        u = (w - e) / np.maximum(np.linalg.norm(w - e, axis=1, keepdims=True), 1e-9)
        pts[L.side_index(side, "index")] = w + u * 0.08
        pts[L.side_index(side, "pinky")] = w + u * 0.07 + np.array([0, -0.01, 0])
        pts[L.side_index(side, "thumb")] = w + u * 0.05 + np.array([0, 0.01, 0])
    # the figure was built with Y up from the ground; nothing else needed
    assert len(pts) == L.N_LANDMARKS

    if batting_hand == "left":
        # mirror image across the line of the pitch: Z → −Z and left ↔ right labels
        mir = {}
        for idx, p in pts.items():
            name = L.NAMES[idx]
            other = name.replace("left", "@").replace("right", "left").replace("@", "right")
            mir[L.IDX[other]] = p * np.array([1.0, 1.0, -1.0])
        pts = mir

    # --- camera ---------------------------------------------------------------------------
    if camera_yaw_deg is not None:
        # on a circle round the batter: 0° behind the bowler on the pitch line, 90° square on the off side
        yr = math.radians(camera_yaw_deg)
        cpos, look_h = np.array([14.0 * math.cos(yr), 1.4, 14.0 * math.sin(yr)]), 0.9
    else:
        cpos, look_h = CAMERAS[camera]
    if batting_hand == "left":
        cpos = cpos * np.array([1.0, 1.0, -1.0])
    target = np.array([0.1, look_h, 0.0])
    R = _camera_basis(cpos, target)
    dist = float(np.linalg.norm(target - cpos))
    f_px = 0.62 * height * dist / H  # batter ≈ 62% of the frame height
    xy = np.full((n, L.N_LANDMARKS, 2), np.nan)
    world = np.full((n, L.N_LANDMARKS, 3), np.nan)
    hip_mid = (pts[L.L_HIP] + pts[L.R_HIP]) / 2
    for idx, p in pts.items():
        pc = (p - cpos) @ R.T  # camera coords: x right, y down, z forward
        u = width / 2 + f_px * pc[:, 0] / pc[:, 2]
        v = height / 2 + f_px * pc[:, 1] / pc[:, 2]
        if noise_px > 0:
            u = u + rng.normal(0, noise_px, n)
            v = v + rng.normal(0, noise_px, n)
        xy[:, idx, 0], xy[:, idx, 1] = u / width, v / height
        wc = (p - hip_mid) @ R.T
        if world_noise_m > 0:
            wc = wc + rng.normal(0, world_noise_m, wc.shape)
        if mirror_depth:
            wc[:, 2] = -wc[:, 2]
        world[:, idx] = wc
    vis = np.full((n, L.N_LANDMARKS), 0.95)
    series = PoseSeries(
        t_ms=t.astype(float),
        frame_index=np.arange(n),
        xy=xy,
        vis=vis,
        world=world,
        detected=np.ones(n, dtype=bool),
        n_people=np.ones(n, dtype=int),
        cam=np.tile(np.array([[1.0, 0, 0], [0, 1.0, 0]]), (n, 1, 1)),
        cam_ok=np.ones(n, dtype=bool),
        width=width,
        height=height,
        model_name="synthetic-generator",
        model_version="2",
    )
    xf = psi_p - psi_t
    ws = (t >= T_TOP) & (t <= T_IMP)
    x_top = float(np.interp(T_TOP, t, xf))
    x_max = float(np.max(xf[ws]))
    x_imp = float(np.interp(T_IMP, t, xf))
    ank = np.interp(T_IMP, t, front_ank[:, 0]) - rear_ank[0, 0]
    truth = SyntheticTruth(
        events={"top": T_TOP, "ffc": T_FFC, "impact": T_IMP},
        params={
            "x_top": x_top,
            "x_max": x_max,
            "stretch": x_max - x_top,
            "x_impact": x_imp,
            "release": x_max - x_imp,
            "downswing_ms": T_IMP - T_TOP,
            "base_pct": float(ank) / H * 100.0,
            "stride_pct": stride / H * 100.0,
        },
        series={"x_factor": xf, "psi_pelvis": psi_p, "psi_thorax": psi_t},
    )
    return series, truth


def as_pose_stage(series: PoseSeries):
    """Wrap a synthetic series as a pose-stage result (static camera, single person)."""
    from .pipeline import PoseStageResult
    from .types import VideoInfo

    dt = float(np.median(np.diff(series.t_ms)))
    info = VideoInfo(
        width=series.width,
        height=series.height,
        fps=round(1000.0 / dt, 3),
        duration_ms=float(series.t_ms[-1] - series.t_ms[0] + dt),
        frame_count=series.n,
        codec="synthetic",
    )
    return PoseStageResult(series=series, video=info, selection_confidence=1.0, competing_tracks=0, timings_ms={})
