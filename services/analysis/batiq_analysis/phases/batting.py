"""Batting phase detection: setup → top of backlift → front foot down → impact → follow-through.

The bat and ball are not tracked, so the hands (the wrists' midpoint) carry the swing:

1. **Swing** — the peak speed of the hands while they are held together on the handle,
   measured relative to the hips so running between the wickets or a panning camera doesn't
   look like one. Filmed down the pitch the bat swings toward the lens and the hands are
   often hidden behind the body, so the speed is the larger of the picture's and the pose
   model's 3D estimate's, from the wrists as the model places them even when hidden.
2. **Top of backlift** (start of the downswing) — the hands' highest point in the 1.2 s
   before the swing, refined to the slowest moment within ±80 ms of it: the turn from
   lifting the bat to bringing it down.
3. **Front foot down** — onset of the front foot's stance that supports the swing, when
   that foot has stepped from where it stood at setup. A shot played without a stride
   (from the crease, or off the back foot) reports it as not found.
4. **Impact (estimated)** — the hands' lowest point just after the swing's speed peak,
   where the bat meets a full ball in a drive. It is always reported as *estimated* with a
   window, and can be moved on the timeline.
5. **Setup** — the quietest 200 ms of hand movement before the backlift.
6. **Follow-through** — a window from impact until hand speed falls below a quarter of its
   peak, or the clip ends.

Missing evidence yields an ``unavailable`` event with a reason instead of a forced guess.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .. import landmarks as L
from ..kinematics import Kinematics, world_height
from ..signal import SmoothingConfig, default_sigma_ms, estimate_velocity, nearest_index, speed
from ..types import Event, Roles
from .common import FootSignal, clamp01, detect_foot_contacts, fps_factor, plausibility

EVENT_LABELS = (
    ("setup", "Setup"),
    ("downswing", "Top of backlift"),
    ("ffc", "Front foot down"),
    ("impact", "Impact (est.)"),
    ("follow_through", "Follow-through"),
)
# A batting swing moves the hands several body heights per second (both hands on the bat).
# A defensive push or a slow-motion replay stays below this.
MIN_SWING_SPEED_BH = 2.0
# Hip speed (body heights a second) above which the batter is moving off, not swinging.
RUN_HIP_SPEED_BH = 0.7
# Top of backlift → impact in a real-time drive or slog takes roughly 0.15–0.45 s.
DOWNSWING_RANGE = (120.0, 450.0)
# Beyond this the found moments cannot be one real-time swing (a slow-motion export):
# timing values are withheld instead of reported with a lowered confidence.
DOWNSWING_MAX = 900.0
# Front foot down relative to the top of the backlift (ms): it usually lands around the
# moment the bat starts down.
FFC_FROM_TOP_RANGE = (-450.0, 200.0)


@dataclass
class BattingDetection:
    events: dict[str, Event]
    roles: Roles
    feet: dict[str, FootSignal]
    batting_side: str | None  # "right" | "left" handed
    front_side: str | None  # body side nearer the bowler (left for a right-hander)
    hands_speed_bh: np.ndarray  # (N,) hand speed, body heights per second
    hands_height_bh: np.ndarray  # (N,) hands above the hips, body heights
    peak_t_ms: float | None = None
    notes: list[str] = field(default_factory=list)
    # Set when the moments found cannot be a real-time swing (events are withheld).
    timing_issue: dict | None = None


def unavailable(etype: str, label: str, reason: str) -> Event:
    return Event(type=etype, label=label, status="unavailable", t_ms=None, window_ms=None, confidence=0.0, reason=reason)


def hands_signals(kin: Kinematics) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Hands position (stabilised px), height above the hips (BH), speed (BH/s) and grip (0–1)."""
    lw, rw = kin.px[:, L.L_WRIST], kin.px[:, L.R_WRIST]
    both = np.all(np.isfinite(lw), axis=1) & np.all(np.isfinite(rw), axis=1)
    hands = np.where(both[:, None], (lw + rw) / 2, np.where(np.all(np.isfinite(lw), axis=1)[:, None], lw, rw))
    vl, vr = kin.vel[:, L.L_WRIST], kin.vel[:, L.R_WRIST]
    vboth = np.all(np.isfinite(vl), axis=1) & np.all(np.isfinite(vr), axis=1)
    hv = np.where(vboth[:, None], (vl + vr) / 2, np.where(np.all(np.isfinite(vl), axis=1)[:, None], vl, vr))
    hip_mid = kin.mid(L.L_HIP, L.R_HIP)
    height = (hip_mid[:, 1] - hands[:, 1]) / kin.bh
    spd = speed(hv) / kin.bh
    gap = np.linalg.norm(lw - rw, axis=1) / kin.bh
    grip = np.where(np.isfinite(gap), np.clip(1.0 - (gap - 0.14) / 0.22, 0.0, 1.0), 0.5)
    return hands, height, spd, grip


def swing_signals(kin: Kinematics) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For finding the swing only: hands speed relative to the hips (BH/s), height above the hips (BH) and grip (0–1).

    Uses the wrists as the pose model places them even at low visibility, and the larger of the
    picture's speed and the 3D estimate's. Falls back to the measured hand signals.
    """
    if kin.wrists_px_loose is None or kin.wrists_world_loose is None:
        _h, height, spd, grip = hands_signals(kin)
        return spd, height, grip
    wl = kin.wrists_px_loose
    lw, rw = wl[:, 0], wl[:, 1]
    okl, okr = np.all(np.isfinite(lw), axis=1), np.all(np.isfinite(rw), axis=1)
    hands = np.where((okl & okr)[:, None], (lw + rw) / 2, np.where(okl[:, None], lw, rw))
    hip = kin.mid(L.L_HIP, L.R_HIP)
    cfg = SmoothingConfig(sigma_ms=default_sigma_ms(kin.t, factor=1.1, floor=12.0), max_gap_ms=max(120.0, 3 * kin.dt_ms))
    v2 = estimate_velocity((hands - hip)[:, None, :], kin.t, cfg)[:, 0, :]
    s2 = speed(v2) / kin.bh
    W = kin.wrists_world_loose
    h = world_height(kin)
    okl3, okr3 = np.all(np.isfinite(W[:, 0]), axis=1), np.all(np.isfinite(W[:, 1]), axis=1)
    hands3 = np.where((okl3 & okr3)[:, None], (W[:, 0] + W[:, 1]) / 2, np.where(okl3[:, None], W[:, 0], W[:, 1]))
    if h:
        v3 = estimate_velocity(hands3[:, None, :], kin.t, cfg)[:, 0, :]
        s3 = np.linalg.norm(v3, axis=1) / h
        gap3 = np.linalg.norm(W[:, 0] - W[:, 1], axis=1) / h
    else:
        s3 = np.full(kin.n, np.nan)
        gap3 = np.full(kin.n, np.nan)
    spd = np.fmax(s2, s3)
    height = (hip[:, 1] - hands[:, 1]) / kin.bh
    gap2 = np.linalg.norm(lw - rw, axis=1) / kin.bh
    grip2 = np.clip(1.0 - (gap2 - 0.14) / 0.22, 0.0, 1.0)
    grip3 = np.clip(1.0 - (gap3 - 0.10) / 0.15, 0.0, 1.0)
    grip = np.fmax(grip2, grip3)
    grip = np.where(np.isfinite(grip), grip, 0.5)
    return spd, height, grip


def _edge_distance_ms(t: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """For each frame, the time to the nearest untracked frame or the end of the clip (ms)."""
    out = np.zeros(t.size)
    bad = np.flatnonzero(~ok)
    bounds = np.concatenate([[t[0] - (t[1] - t[0]) if t.size > 1 else t[0]], t[bad], [t[-1] + (t[-1] - t[-2]) if t.size > 1 else t[-1]]])
    for i in range(t.size):
        out[i] = 0.0 if not ok[i] else float(np.min(np.abs(bounds - t[i])))
    return out


def _top_of_backlift(kin: Kinematics, height: np.ndarray, spd: np.ndarray, k_peak: int) -> int | None:
    t_peak = kin.t[k_peak]
    search = np.flatnonzero((kin.t >= t_peak - 1200) & (kin.t <= t_peak - 40))
    if search.size < 3 or not np.isfinite(height[search]).any():
        return None
    h = height[search]
    cand = [
        int(search[i])
        for i in range(1, search.size - 1)
        if np.isfinite(h[i]) and h[i] >= np.nan_to_num(h[i - 1], nan=-9) and h[i] >= np.nan_to_num(h[i + 1], nan=-9)
    ]
    hmax = float(np.nanmax(h))
    good = [c for c in cand if height[c] >= hmax - 0.08]
    k = good[-1] if good else int(search[int(np.nanargmax(h))])
    # refine to the turn: the slowest hands within ±80 ms of the highest point
    near = np.flatnonzero((np.abs(kin.t - kin.t[k]) <= 80) & (kin.t < t_peak - 40))
    if near.size and np.isfinite(spd[near]).any():
        k = int(near[int(np.nanargmin(spd[near]))])
    return k


def _infer_batting_side(kin: Kinematics, feet: dict[str, FootSignal], t_setup: float | None, t_imp: float | None) -> tuple[str | None, float, str]:
    """Right- or left-handed, from the stride (strong) and the top hand on the handle (weak).

    A right-hander leads with the left foot and holds the handle with the left hand on top.
    Returns (batting side, confidence 0–1, cue used).
    """
    disp: dict[str, float] = {}
    if t_setup is not None and t_imp is not None:
        m0 = np.abs(kin.t - t_setup) <= 120
        m1 = (kin.t >= t_imp - 60) & (kin.t <= t_imp + 60)
        if m0.sum() and m1.sum():
            for side in L.SIDES:
                c = feet[side].centroid
                p0, p1 = np.nanmedian(c[m0], axis=0), np.nanmedian(c[m1], axis=0)
                d = float(np.linalg.norm(p1 - p0)) / kin.body_h
                disp[side] = d if np.isfinite(d) else 0.0
    if disp:
        lead = max(L.SIDES, key=lambda s: disp[s])
        other = disp[L.other_side(lead)]
        if disp[lead] >= 0.08 and disp[lead] >= 1.6 * other:
            conf = clamp01(0.55 + 0.45 * (disp[lead] - other) / max(disp[lead], 1e-6))
            return ("right" if lead == "left" else "left"), conf, "stride"
    # top hand: in the stance the top hand sits above the bottom hand on the handle
    if t_setup is not None:
        m = np.abs(kin.t - t_setup) <= 150
        dy = kin.img_px[m, L.R_WRIST, 1] - kin.img_px[m, L.L_WRIST, 1]  # + when the left wrist is higher
        vis_ok = np.minimum(kin.vis[m, L.L_WRIST], kin.vis[m, L.R_WRIST]) > 0.5
        dy = dy[vis_ok & np.isfinite(dy)] / kin.body_h
        if dy.size >= 3:
            med = float(np.median(dy))
            if abs(med) >= 0.03:
                return ("right" if med > 0 else "left"), clamp01(0.35 + 3.0 * (abs(med) - 0.03)), "top_hand"
    return None, 0.0, "none"


def _front_foot_down(kin: Kinematics, sig: FootSignal, t_setup: float | None, k_top: int | None, t_imp: float, dt: float) -> tuple[Event | None, str | None]:
    """Onset of the front foot's stance at impact, if the foot stepped there."""
    k_imp = nearest_index(kin.t, t_imp)
    st = next((s for s in sig.stances if s.start <= k_imp + 1 and s.end >= k_imp - 1), None)
    if st is None:
        # the foot may land a frame or two after the estimated impact window opens
        st = next((s for s in sig.stances if 0 <= s.start - k_imp <= max(2, int(60 / dt))), None)
    if st is None:
        return None, "The front foot was not planted at impact in this clip."
    if not st.onset_observed or (t_setup is not None and st.onset_t <= t_setup + 40):
        return None, "The front foot did not step: the shot was played without a stride, so there is no front-foot landing to time."
    # it must have moved from where it stood before the step
    before = [s for s in sig.stances if s.end < st.start]
    if before:
        prev = before[-1]
        p0 = np.nanmedian(sig.contact_point[prev.start : prev.end + 1], axis=0)
        p1 = np.nanmedian(sig.contact_point[st.start : st.end + 1], axis=0)
        moved = float(np.linalg.norm(p1 - p0)) / kin.body_h if np.all(np.isfinite(p0)) and np.all(np.isfinite(p1)) else np.nan
        if np.isfinite(moved) and moved < 0.04:
            return None, "The front foot barely moved before impact, so there is no front-foot landing to time."
    t = float(st.onset_t)
    if t >= t_imp:
        return None, "The front foot landed after the estimated impact, so it was not part of this swing."
    plaus = 1.0
    if k_top is not None:
        plaus = plausibility(t - float(kin.t[k_top]), *FFC_FROM_TOP_RANGE, soft=250.0)
    vis = float(np.nanmean(sig.vis[max(0, st.start - 2) : st.start + 3]))
    conf = clamp01(fps_factor(kin.fps) * (0.35 + 0.65 * clamp01(vis / 0.7)) * (0.5 + 0.5 * st.onset_sharpness) * (0.5 + 0.5 * plaus))
    unc = max(dt, 16.0) * (1.5 if kin.fps < 50 else 1.0)
    return (
        Event(
            type="ffc",
            label="Front foot down",
            status="detected",
            t_ms=t,
            window_ms=(t - unc, t + unc),
            confidence=round(conf, 3),
            method="Onset of the front foot's stance at impact: the foot slows to a stop on the ground after stepping from its setup position.",
            evidence={"onset_sharpness": round(st.onset_sharpness, 2), "visibility": round(vis, 2)},
        ),
        None,
    )


def _front_foot_down_3d(kin: Kinematics, front: str, t_setup: float | None, k_top: int | None, t_imp: float, dt: float) -> Event | None:
    """Front-foot landing from the pose model's 3D feet, for views where the stride runs toward the lens.

    Filmed down the pitch, the front foot travels mostly in depth, so its image speed says
    little. In the model's metric 3D the stride shows as the front ankle moving away from the
    planted back ankle: the landing is where that separation stops growing.
    """
    fa, ra = L.side_index(front, "ankle"), L.side_index(L.other_side(front), "ankle")
    rel = kin.world[:, fa] - kin.world[:, ra]
    sep = np.hypot(rel[:, 0], rel[:, 2])
    t0 = t_setup if t_setup is not None else float(kin.t[0])
    w = (kin.t >= t0) & (kin.t <= t_imp + 40) & np.isfinite(sep)
    if w.sum() < 6:
        return None
    idx = np.flatnonzero(w)
    s0 = float(np.nanmedian(sep[idx[: max(3, int(120 / dt))]]))
    k_max = int(idx[np.nanargmax(sep[idx])])
    grow = float(sep[k_max]) - s0
    if grow < 0.12:  # metres: less than a short step
        return None
    v = np.gradient(sep, kin.t / 1000.0)
    k_vpk = int(idx[np.nanargmax(np.where(kin.t[idx] <= kin.t[k_max], v[idx], -np.inf))])
    k_land = k_max
    for k in range(k_vpk, k_max + 1):
        if sep[k] >= s0 + 0.95 * grow or v[k] <= 0.3 * v[k_vpk]:
            k_land = k
            break
    t = float(kin.t[k_land])
    if t >= t_imp or (t_setup is not None and t <= t_setup + 40):
        return None
    plaus = plausibility(t - float(kin.t[k_top]), *FFC_FROM_TOP_RANGE, soft=250.0) if k_top is not None else 1.0
    vis = float(np.nanmean(kin.vis[max(0, k_land - 2) : k_land + 3, fa]))
    conf = clamp01(fps_factor(kin.fps) * 0.55 * (0.35 + 0.65 * clamp01(vis / 0.7)) * (0.5 + 0.5 * plaus))
    unc = max(dt, 16.0) * 2.0
    return Event(
        type="ffc",
        label="Front foot down",
        status="estimated",
        t_ms=t,
        window_ms=(t - unc, t + unc),
        confidence=round(conf, 3),
        method="From the pose model's 3D feet: the moment the front foot stops moving away from the planted back foot. Used when the stride runs toward the camera.",
        evidence={"stride_growth_m": round(grow, 3), "visibility": round(vis, 2)},
    )


def detect_batting_phases(kin: Kinematics, preferred_side: str | None = None) -> BattingDetection:
    notes: list[str] = []
    dt = kin.dt_ms
    fq = fps_factor(kin.fps)
    _hands, m_height, m_spd, _grip = hands_signals(kin)
    # timing uses the swing signals; the measured hand speed and height are returned for the metrics
    spd, s_height, grip = swing_signals(kin)
    height = np.where(np.isfinite(m_height), m_height, s_height)
    feet, _ground = detect_foot_contacts(kin)
    events: dict[str, Event] = {}
    wvis = np.minimum(kin.vis[:, L.L_WRIST], kin.vis[:, L.R_WRIST])

    def roles_for(side: str | None, src: str, conf: float) -> Roles:
        return Roles(
            action_type="batting",
            dominant_side=side,
            dominant_source=src,  # type: ignore[arg-type]
            dominant_confidence=round(conf, 3),
            travel_direction=None,
            lead_side=(L.other_side(side) if side else None),
            notes=notes,
        )

    def no_swing(reason: str, timing_issue: dict | None = None) -> BattingDetection:
        for et, lab in EVENT_LABELS:
            events[et] = unavailable(et, lab, reason)
        side = preferred_side if preferred_side in L.SIDES else None
        return BattingDetection(events, roles_for(side, "user" if side else "unknown", 0.9 if side else 0.0), feet, side, L.other_side(side) if side else None, m_spd, m_height, None, notes, timing_issue)

    if not np.isfinite(spd).any():
        return no_swing("The hands could not be tracked through the clip.")
    # Running between the wickets carries the whole body (hips over ~1 body height a second);
    # a swing is played from a planted base, so fast-moving hips discount a hand-speed peak.
    hip_spd = speed(kin.mid_vel(L.L_HIP, L.R_HIP)) / kin.bh
    planted = np.clip(1.0 - (np.nan_to_num(hip_spd, nan=0.0) - RUN_HIP_SPEED_BH) / 0.6, 0.0, 1.0)
    # Speeds right at the edge of a tracking gap (or the clip) come from one-sided differences
    # and spike; trust them less.
    ok = np.isfinite(spd)
    edge = _edge_distance_ms(kin.t, ok)
    edge_w = np.clip(edge / 150.0, 0.3, 1.0)
    # Hidden hands make the gap between them unreliable, so the grip only tips the balance.
    swing = np.where(ok, spd, 0.0) * (0.5 + 0.5 * np.where(np.isfinite(grip), grip, 0.5)) * planted * edge_w
    k_peak = int(np.argmax(swing))
    peak = float(spd[k_peak])
    if peak < MIN_SWING_SPEED_BH:
        return no_swing("No batting swing was found: the hands never moved fast together on the handle.")
    t_peak = float(kin.t[k_peak])

    # --- top of backlift (start of the downswing) -------------------------------------
    k_top = _top_of_backlift(kin, height, spd, k_peak)
    if k_top is None:
        events["downswing"] = unavailable("downswing", "Top of backlift", "The top of the backlift could not be found before the swing (the clip may start too late).")
    else:
        t_top = float(kin.t[k_top])
        tvis = float(np.nanmean(wvis[max(0, k_top - 2) : k_top + 3]))
        lift = float(height[k_top] - np.nanmin(height[k_top : k_peak + 1])) if k_peak > k_top else 0.0
        sharp = clamp01(lift / 0.35)
        conf = clamp01(fq * (0.35 + 0.65 * clamp01(tvis / 0.7)) * (0.5 + 0.5 * sharp) * plausibility(t_peak - t_top, 60.0, 500.0, 300.0) ** 0.5)
        unc = max(dt, 20.0) * (1.5 if kin.fps < 50 else 1.0)
        events["downswing"] = Event(
            type="downswing",
            label="Top of backlift",
            status="detected",
            t_ms=t_top,
            window_ms=(t_top - unc, t_top + unc),
            confidence=round(conf, 3),
            method="Hands' highest point in the 1.2 s before the swing, at the turn from lifting the bat to bringing it down.",
            evidence={"hands_above_hips_bh": round(float(height[k_top]), 2), "time_to_peak_hand_speed_ms": round(t_peak - t_top, 1)},
        )

    # --- impact (estimated) ------------------------------------------------------------
    t_top_v = events["downswing"].t_ms if events["downswing"].available else t_peak - 200
    # The hands bottom out at contact in a drive. Smoothing and a low frame rate can put the
    # measured speed peak a few frames either side of it, so look both sides of the peak.
    win = np.flatnonzero((kin.t >= max(t_top_v + 60, t_peak - 100)) & (kin.t <= t_peak + 160))
    if win.size and np.isfinite(height[win]).any():
        k_low = int(win[int(np.nanargmin(height[win]))])
        # the hands bottom out around contact in a drive; when they don't (a pull or a cut
        # played at chest height) fall back to just after the speed peak
        flat = float(np.nanmax(height[win]) - np.nanmin(height[win])) < 0.05
        k_imp = nearest_index(kin.t, t_peak + 25) if flat else k_low
        t_imp = float(kin.t[k_imp])
        ivis = float(np.nanmean(wvis[max(0, k_imp - 2) : k_imp + 3]))
        conf = clamp01(0.6 * fq * (0.4 + 0.6 * clamp01(ivis / 0.7)) * (0.75 if flat else 1.0))
        unc = max(2 * dt, 40.0)
        events["impact"] = Event(
            type="impact",
            label="Impact (est.)",
            status="estimated",
            t_ms=t_imp,
            window_ms=(t_imp - unc, t_imp + unc),
            confidence=round(conf, 3),
            method="Hands' lowest point just after their peak speed (the bat and ball are not tracked). Move the marker if it looks wrong.",
            evidence={"hand_speed_bh_s": round(float(spd[k_imp]), 2), "peak_hand_speed_bh_s": round(peak, 2), "after_peak_ms": round(t_imp - t_peak, 1)},
        )
    else:
        events["impact"] = unavailable("impact", "Impact (est.)", "The hands were not visible through the swing.")

    # --- setup -----------------------------------------------------------------------------
    t_ref = events["downswing"].t_ms if events["downswing"].available else t_peak - 300
    pre = np.flatnonzero(kin.t <= t_ref - 150)
    win_n = max(2, int(round(200 / dt)))
    s = np.where(np.isfinite(spd), spd, np.nan)
    if pre.size >= win_n + 1:
        best_k, best_v = None, np.inf
        for i in range(0, pre.size - win_n + 1):
            seg = s[pre[i] : pre[i] + win_n]
            if np.isfinite(seg).sum() < max(2, win_n // 2):
                continue
            v = float(np.nanmean(seg))
            if v < best_v:
                best_v, best_k = v, pre[i] + win_n // 2
        if best_k is not None:
            t_setup = float(kin.t[best_k])
            quiet = clamp01(1.0 - best_v / 1.0)
            events["setup"] = Event(
                type="setup",
                label="Setup",
                status="detected",
                t_ms=t_setup,
                window_ms=(t_setup - 100, t_setup + 100),
                confidence=round(clamp01(0.4 + 0.5 * quiet), 3),
                method="Quietest 200 ms of hand movement before the backlift.",
                evidence={"mean_hand_speed_bh_s": round(best_v, 2)},
            )
    if "setup" not in events:
        events["setup"] = unavailable("setup", "Setup", "The clip starts too close to the swing to show the stance.")

    # --- batting side and front foot ------------------------------------------------------
    t_setup_v = events["setup"].t_ms if events["setup"].available else None
    t_imp_v = events["impact"].t_ms if events["impact"].available else None
    inferred, inf_conf, cue = _infer_batting_side(kin, feet, t_setup_v, t_imp_v)
    if preferred_side in L.SIDES:
        side, src, conf = preferred_side, "user", 0.95
        if inferred and inferred != preferred_side and cue == "stride" and inf_conf > 0.7:
            notes.append(f"Your profile says {preferred_side}-handed, but the stride in this clip looks {inferred}-handed. Using your profile setting.")
            conf = 0.7
    elif inferred:
        side, src, conf = inferred, "auto", inf_conf
    else:
        side, src, conf = "right", "unknown", 0.3
        notes.append("Batting hand could not be worked out from this clip; right-handed was assumed. Set it in Settings for reliable rotation directions.")
    front = L.other_side(side)

    if t_imp_v is not None:
        ffc, why = _front_foot_down(kin, feet[front], t_setup_v, k_top, t_imp_v, dt)
        if ffc is None:
            ffc = _front_foot_down_3d(kin, front, t_setup_v, k_top, t_imp_v, dt)
        events["ffc"] = ffc if ffc is not None else unavailable("ffc", "Front foot down", why or "The front-foot landing was not found.")
    else:
        events["ffc"] = unavailable("ffc", "Front foot down", "Front foot down is timed from impact, which was not found.")

    # --- follow-through ----------------------------------------------------------------------
    if events["impact"].available:
        t_imp = float(events["impact"].t_ms)  # type: ignore[arg-type]
        after = np.flatnonzero((kin.t > t_imp + 40) & (np.nan_to_num(s, nan=0.0) < 0.25 * peak))
        t_end = float(kin.t[after[0]]) if after.size else float(kin.t[-1])
        if kin.t[-1] - t_imp < 100:
            events["follow_through"] = unavailable("follow_through", "Follow-through", "The clip ends too soon after impact.")
        else:
            events["follow_through"] = Event(
                type="follow_through",
                label="Follow-through",
                status="detected",
                t_ms=float((t_imp + t_end) / 2),
                window_ms=(t_imp, t_end),
                confidence=0.5,
                method="Window from estimated impact until hand speed drops below a quarter of its peak (or the clip ends).",
                is_window=True,
            )
    else:
        events["follow_through"] = unavailable("follow_through", "Follow-through", "The follow-through is located from impact, which was not found.")

    # --- real-time check ------------------------------------------------------------------------
    timing_issue = None
    if events["downswing"].available and events["impact"].available:
        d = float(events["impact"].t_ms - events["downswing"].t_ms)  # type: ignore[operator]
        if d > DOWNSWING_MAX:
            timing_issue = {
                "message": (
                    f"The downswing took {d / 1000:.1f} s, far longer than a real-time swing (about 0.2–0.4 s). "
                    "The clip looks like a slow-motion export without real-time timestamps, so timing-based values are withheld."
                ),
                "downswing_ms": round(d, 1),
            }
            for et in ("downswing", "ffc", "impact", "follow_through"):
                events[et] = unavailable(et, events[et].label, timing_issue["message"])
        elif not (DOWNSWING_RANGE[0] <= d <= DOWNSWING_RANGE[1]):
            pl = plausibility(d, *DOWNSWING_RANGE, soft=250.0)
            for et in ("downswing", "impact"):
                e = events[et]
                events[et] = Event(**{**e.__dict__, "confidence": round(e.confidence * (0.6 + 0.4 * pl), 3)})

    return BattingDetection(
        events=events,
        roles=roles_for(side, src, conf),
        feet=feet,
        batting_side=side,
        front_side=front,
        hands_speed_bh=m_spd,
        hands_height_bh=m_height,
        peak_t_ms=t_peak,
        notes=notes,
        timing_issue=timing_issue,
    )
