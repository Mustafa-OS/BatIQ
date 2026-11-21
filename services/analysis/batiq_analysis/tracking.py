"""Athlete selection across frames and left/right label repair.

1. **Track association** — the pose model may return several people per frame
   in arbitrary order. We link detections into tracks by normalised centre
   distance, then pick the athlete track by coverage, apparent size and
   action-specific movement. A runner-up track that is nearly as plausible
   lowers the selection confidence (``MULTIPLE_PEOPLE``).

2. **Label repair** — single-view pose models intermittently swap left/right
   labels, especially for legs and arms seen side-on. For each body-region
   group we run a two-state Viterbi pass (labels as given vs. swapped) whose
   transition cost is the frame-to-frame displacement in image space plus the
   model's 3D (world) space. A small prior keeps the model's own labelling
   when the evidence is ambiguous (e.g. legs crossing mid-stride).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import landmarks as L
from .pose.base import RawFramePoses


@dataclass
class _Track:
    tid: int
    frames: dict[int, int] = field(default_factory=dict)  # frame pos -> person idx
    last_pos: int = -1
    last_center: np.ndarray | None = None
    last_height: float = 0.0


def _person_center_height(xy: np.ndarray, vis: np.ndarray, aspect: float) -> tuple[np.ndarray | None, float, tuple[float, float, float, float] | None]:
    ok = (vis > 0.3) & np.all(np.isfinite(xy), axis=1)
    if ok.sum() < 5:
        ok = np.all(np.isfinite(xy), axis=1)
        if ok.sum() < 5:
            return None, 0.0, None
    pts = xy[ok].copy()
    pts[:, 0] *= aspect  # isotropic units (height = 1)
    x0, y0 = pts.min(axis=0)
    x1, y1 = pts.max(axis=0)
    hips = xy[[L.L_HIP, L.R_HIP]]
    if np.all(np.isfinite(hips)):
        c = hips.mean(axis=0).copy()
        c[0] *= aspect
    else:
        c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    return c, float(y1 - y0), (float(x0 / aspect), float(y0), float(x1 / aspect), float(y1))


def build_tracks(frames: list[RawFramePoses], width: int, height: int, max_gap_ms: float = 500.0) -> list[_Track]:
    aspect = width / float(max(height, 1))
    tracks: list[_Track] = []
    next_id = 0
    for pos, fr in enumerate(frames):
        dets = []
        for pi, person in enumerate(fr.people):
            c, h, _ = _person_center_height(person.xy, person.vis, aspect)
            if c is not None and h > 0:
                dets.append((pi, c, h))
        active = [t for t in tracks if t.last_pos >= 0 and (fr.t_ms - frames[t.last_pos].t_ms) <= max_gap_ms]
        pairs = []
        for di, (pi, c, h) in enumerate(dets):
            for ti, t in enumerate(active):
                scale = max(t.last_height, h, 1e-3)
                d = float(np.linalg.norm(c - t.last_center)) / scale
                if d < 0.9:
                    pairs.append((d, di, ti))
        pairs.sort()
        used_d, used_t = set(), set()
        for d, di, ti in pairs:
            if di in used_d or ti in used_t:
                continue
            used_d.add(di)
            used_t.add(ti)
            pi, c, h = dets[di]
            t = active[ti]
            t.frames[pos] = pi
            t.last_pos, t.last_center, t.last_height = pos, c, h
        for di, (pi, c, h) in enumerate(dets):
            if di in used_d:
                continue
            t = _Track(tid=next_id, frames={pos: pi}, last_pos=pos, last_center=c, last_height=h)
            next_id += 1
            tracks.append(t)
    return tracks


@dataclass
class Selection:
    track: _Track | None
    confidence: float
    competing_tracks: int
    scores: list[float]
    swing_scores: list[float] = field(default_factory=list)  # same order as ``scores``


def swing_score(frames: list[RawFramePoses], track: _Track, aspect: float) -> float:
    """How strongly this person swings a bat (0 = never).

    Per frame: the speed of the hands relative to the hips (body heights per second) while
    the two wrists are held together, as they are on a bat handle. Only the batter does that fast: a bowler's
    arm is fast with the hands far apart, a keeper's gloves come together but barely move,
    and umpires, fielders and the non-striker stand, walk or run with their hands apart.
    Speeds are only taken between consecutive frames, the hands' midpoint is used so a
    left/right label swap cannot read as a fast hand, and the peak is taken after a
    3-sample median so one bad frame cannot create a swing.
    """
    pos = np.array(sorted(track.frames))
    if pos.size < 3:
        return 0.0
    iso = np.array([aspect, 1.0])
    xy = np.array([frames[k].people[track.frames[k]].xy for k in pos]) * iso
    vis = np.array([frames[k].people[track.frames[k]].vis for k in pos])
    t = np.array([frames[k].t_ms for k in pos], dtype=float)
    # body scale from the trunk (shoulder-mid to hip-mid ≈ 0.3 body heights), which unlike
    # the box height does not change when the arms go up
    trunk = np.linalg.norm((xy[:, L.L_SHOULDER] + xy[:, L.R_SHOULDER]) / 2 - (xy[:, L.L_HIP] + xy[:, L.R_HIP]) / 2, axis=1)
    ok = (np.min(vis[:, [L.L_SHOULDER, L.R_SHOULDER, L.L_HIP, L.R_HIP]], axis=1) > 0.5) & np.isfinite(trunk)
    if ok.sum() < 3:
        return 0.0
    bh = float(np.percentile(trunk[ok], 75)) / 0.3
    if not np.isfinite(bh) or bh <= 1e-4:
        return 0.0
    # hands relative to the hips, so a bowler running in with the hands together at the
    # gather (moving with the body, not swinging) does not read as a swing
    hands = (xy[:, L.L_WRIST] + xy[:, L.R_WRIST]) / 2 - (xy[:, L.L_HIP] + xy[:, L.R_HIP]) / 2
    gap = np.linalg.norm(xy[:, L.L_WRIST] - xy[:, L.R_WRIST], axis=1) / bh
    seen = np.minimum(vis[:, L.L_WRIST], vis[:, L.R_WRIST]) > 0.3
    consec = np.diff(pos) == 1
    dt_s = np.maximum(np.diff(t), 1e-3) / 1000.0
    spd = np.where(consec, np.linalg.norm(np.diff(hands, axis=0), axis=1) / dt_s / bh, np.nan)
    # wrists within ~0.12 BH count as gripping; the score fades out by 0.32 BH apart
    grip = np.clip(1.0 - (np.maximum(gap[1:], gap[:-1]) - 0.12) / 0.2, 0.0, 1.0)
    sc = np.where(seen[1:] & seen[:-1] & np.isfinite(spd), np.minimum(spd, 25.0) * grip, 0.0)
    if sc.size >= 3:
        sc = np.array([np.median(sc[max(0, i - 1) : i + 2]) for i in range(sc.size)])
    return float(np.max(sc)) if sc.size else 0.0


SWING_CLEAR = 1.6  # swing score (BH/s with the hands together) that only a batter's swing reaches
MIN_COVERAGE = 0.2  # share of frames a person must be tracked in to be considered
MIN_REL_SIZE = 0.5  # ... and their size relative to the largest person in view


def _confidence_from_ratio(ratio: float) -> float:
    """Selection confidence from runner-up / best evidence (0 = no rival, 1 = a tie)."""
    return float(np.clip(1.0 - ratio, 0.0, 1.0)) * 0.6 + 0.4 * float(ratio < 0.5)


def select_athlete(frames: list[RawFramePoses], tracks: list[_Track], width: int, height: int, action: str) -> Selection:
    """Pick the batter among everyone the pose model found.

    Match and net footage has a bowler, keeper, umpire or non-striker in frame. They are
    often in view as long as the batter and can stand closer, so presence cannot decide.
    What only the batter does is swing both hands together at speed (:func:`swing_score`).

    * If someone who is in view for a fair part of the clip and is not much smaller than the
      largest person makes a clear swing, the batter is whoever swings hardest. Confidence
      comes from the runner-up's swing: a still keeper behind a batter is not a rival, two
      people who both swing (adjacent nets) are.
    * Otherwise no one clearly swings in view, and the choice falls back to presence ×
      movement (coverage, size, travel, hand movement). The phase detector then reports that
      no swing was found.

    A close call yields a low confidence (``MULTIPLE_PEOPLE``) rather than a guess.
    """
    if not tracks:
        return Selection(None, 0.0, 0, [])
    n = len(frames)
    aspect = width / float(max(height, 1))
    scored = []
    for t in tracks:
        cov = len(t.frames) / max(n, 1)
        heights, centers, wrist_paths = [], [], []
        for pos, pi in sorted(t.frames.items()):
            p = frames[pos].people[pi]
            c, h, _ = _person_center_height(p.xy, p.vis, aspect)
            if c is None:
                continue
            heights.append(h)
            centers.append(c)
            w = p.xy[[L.L_WRIST, L.R_WRIST]].copy()
            w[:, 0] *= aspect
            wrist_paths.append(w)
        if not heights:
            continue
        size = float(np.median(heights))
        centers_a = np.array(centers)
        travel = float(np.ptp(centers_a[:, 0])) / max(size, 1e-3) if len(centers_a) > 1 else 0.0
        wp = np.array(wrist_paths)
        if len(wp) > 1:
            wrist_move = float(np.nanmean(np.nansum(np.linalg.norm(np.diff(wp, axis=0), axis=2), axis=1))) / max(size, 1e-3)
        else:
            wrist_move = 0.0
        activity = 0.6 * min(travel, 4.0) + 8.0 * min(wrist_move, 0.5)
        score = (cov ** 1.0) * (size ** 0.75) * (0.4 + activity)
        scored.append((score, swing_score(frames, t, aspect), cov, size, t))
    if not scored:
        return Selection(None, 0.0, 0, [])
    largest = max(sz for _, _, _, sz, _ in scored)
    eligible = [x for x in scored if x[2] >= MIN_COVERAGE and x[3] >= MIN_REL_SIZE * largest]
    batters = sorted((x for x in eligible if x[1] >= SWING_CLEAR), key=lambda x: (x[1], x[0]), reverse=True)
    others = [x for x in scored if len(x[4].frames) / max(n, 1) > 0.25]
    if batters:
        best = batters[0]
        rivals = [x for x in others if x is not best]
        ratio = max((x[1] for x in rivals), default=0.0) / best[1]
    else:
        scored.sort(key=lambda x: x[0], reverse=True)
        best = scored[0]
        rivals = [x for x in others if x is not best]
        ratio = max((x[0] for x in rivals), default=0.0) / max(best[0], 1e-9)
    conf = _confidence_from_ratio(ratio) if rivals else 1.0
    ordered = [best] + [x for x in scored if x is not best]
    return Selection(best[4], conf, len(rivals), [round(x[0], 4) for x in ordered], [round(x[1], 3) for x in ordered])


def assemble(frames: list[RawFramePoses], track: _Track | None) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    n = len(frames)
    xy = np.full((n, L.N_LANDMARKS, 2), np.nan)
    vis = np.zeros((n, L.N_LANDMARKS))
    world = np.full((n, L.N_LANDMARKS, 3), np.nan)
    detected = np.zeros(n, dtype=bool)
    if track is not None:
        for pos, pi in track.frames.items():
            p = frames[pos].people[pi]
            xy[pos], vis[pos], world[pos] = p.xy, p.vis, p.world
            detected[pos] = True
    return xy, vis, world, detected


def ground_band_px(frame: RawFramePoses, width: int, height: int) -> tuple[float, float] | None:
    """Image rows around the lowest detected feet (largest person), for ground-feature tracking."""
    best = None
    aspect = width / float(max(height, 1))
    for p in frame.people:
        _, h, box = _person_center_height(p.xy, p.vis, aspect)
        if box is None:
            continue
        feet = p.xy[[L.L_HEEL, L.R_HEEL, L.L_TOE, L.R_TOE, L.L_ANKLE, L.R_ANKLE], 1]
        feet = feet[np.isfinite(feet)]
        if feet.size == 0:
            continue
        fy = float(np.max(feet))
        if best is None or h > best[0]:
            best = (h, fy)
    if best is None:
        return None
    h, fy = best
    return ((fy - 0.12 * h) * height, (fy + 0.45 * h) * height)


def person_boxes_px(frame: RawFramePoses, width: int, height: int) -> list[tuple[float, float, float, float]]:
    boxes = []
    aspect = width / float(max(height, 1))
    for p in frame.people:
        _, _, box = _person_center_height(p.xy, p.vis, aspect)
        if box is not None:
            x0, y0, x1, y1 = box
            boxes.append((x0 * width, y0 * height, x1 * width, y1 * height))
    return boxes


# --- Left/right label repair ---------------------------------------------------------


def repair_left_right(
    xy: np.ndarray,
    vis: np.ndarray,
    world: np.ndarray,
    detected: np.ndarray,
    aspect: float,
    body_height_norm: float,
    prior_cost: float = 0.04,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, int]]:
    """Fix intermittent left/right swaps per body-region group (in place copy).

    Returns repaired ``(xy, vis, world, swaps_per_group)``.
    """
    xy = xy.copy()
    vis = vis.copy()
    world = world.copy()
    n = xy.shape[0]
    swaps: dict[str, int] = {}
    scale2d = max(body_height_norm, 1e-3)
    groups = {"torso": ((L.L_SHOULDER, L.R_SHOULDER), (L.L_HIP, L.R_HIP)), "legs": L.LEG_PAIRS, "arms": L.ARM_PAIRS}
    iso = np.array([aspect, 1.0])

    for gname, pairs in groups.items():
        idx_l = np.array([a for a, _ in pairs])
        idx_r = np.array([b for _, b in pairs])

        def config(pos: int, state: int) -> tuple[np.ndarray, np.ndarray]:
            li, ri = (idx_l, idx_r) if state == 0 else (idx_r, idx_l)
            p2 = np.concatenate([xy[pos, li], xy[pos, ri]]) * iso / scale2d
            p3 = np.concatenate([world[pos, li], world[pos, ri]]) / 1.7
            return p2, p3

        def cost(pos_a: int, sa: int, pos_b: int, sb: int) -> float:
            a2, a3 = config(pos_a, sa)
            b2, b3 = config(pos_b, sb)
            w = np.concatenate([vis[pos_b, idx_l], vis[pos_b, idx_r]]) if sb == 0 else np.concatenate([vis[pos_b, idx_r], vis[pos_b, idx_l]])
            d2 = np.linalg.norm(a2 - b2, axis=1)
            d3 = np.linalg.norm(a3 - b3, axis=1)
            d = np.where(np.isfinite(d2), d2, 0.0) + 0.7 * np.where(np.isfinite(d3), d3, 0.0)
            w = np.clip(w, 0.2, 1.0)
            return float(np.sum(d * w) / max(np.sum(w), 1e-6))

        # Viterbi over contiguous detected segments.
        states = np.zeros(n, dtype=int)
        pos = 0
        while pos < n:
            if not detected[pos]:
                pos += 1
                continue
            seg = [pos]
            while pos + 1 < n and detected[pos + 1]:
                pos += 1
                seg.append(pos)
            pos += 1
            m = len(seg)
            acc = np.array([0.0, prior_cost])
            back = np.zeros((m, 2), dtype=int)
            for k in range(1, m):
                new = np.empty(2)
                for sb in (0, 1):
                    cands = [acc[sa] + cost(seg[k - 1], sa, seg[k], sb) for sa in (0, 1)]
                    best = int(np.argmin(cands))
                    back[k, sb] = best
                    new[sb] = cands[best] + (prior_cost if sb == 1 else 0.0)
                acc = new
            s = int(np.argmin(acc))
            path = [s]
            for k in range(m - 1, 0, -1):
                s = back[k, s]
                path.append(s)
            path.reverse()
            for k, st in enumerate(path):
                states[seg[k]] = st
        n_swapped = int(states.sum())
        swaps[gname] = n_swapped
        if n_swapped:
            sel = states == 1
            for a, b in pairs:
                xy[sel, a], xy[sel, b] = xy[sel, b].copy(), xy[sel, a].copy()
                vis[sel, a], vis[sel, b] = vis[sel, b].copy(), vis[sel, a].copy()
                world[sel, a], world[sel, b] = world[sel, b].copy(), world[sel, a].copy()
                # hands follow wrists, feet follow ankles: included in the pair lists
    return xy, vis, world, swaps
