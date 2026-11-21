"""Zoomed pose pass for batters who are small in the frame.

A pose model looks for people on a downscaled copy of the whole frame, so a batter filmed
from the boundary (about a fifth of the frame height or less) is often never found. This
estimator runs the model on the whole frame *and* on overlapping zoomed tiles of it, maps
every tile's people back to whole-frame coordinates, and merges the lists:

* people found on the whole frame are kept as they are;
* a tile's person is dropped when it is cut by a tile edge that lies inside the frame (the
  tiles overlap, so a small person also appears whole in a neighbouring tile), or when the
  same joints were already found (another tile or the whole frame). Joints, not boxes, decide
  "same person": a batter standing in front of the keeper overlaps their box but not their joints.

Each tile keeps its own model instance because video-mode pose models carry tracking state
from frame to frame. The pass costs about one model run per tile, so the pipeline only uses
it when the normal pass can't find the batter (see ``pipeline.run_pose_stage``).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .base import PoseEstimator, RawFramePoses, RawPersonPose

Tile = tuple[float, float, float, float]  # x0, y0, width, height as fractions of the frame


def tile_grid(cols: int = 3, rows: int = 2, width: float = 0.5, height: float = 0.65) -> list[Tile]:
    """Evenly spaced, overlapping tiles that together cover the frame."""
    tiles = []
    for r in range(rows):
        for c in range(cols):
            x0 = 0.0 if cols == 1 else c * (1.0 - width) / (cols - 1)
            y0 = 0.0 if rows == 1 else r * (1.0 - height) / (rows - 1)
            tiles.append((round(x0, 6), round(y0, 6), width, height))
    return tiles


def person_box(p: RawPersonPose, min_vis: float = 0.3) -> tuple[float, float, float, float] | None:
    """Box (x0, y0, x1, y1) around the joints the model is fairly sure of, or None."""
    ok = (p.vis > min_vis) & np.all(np.isfinite(p.xy), axis=1)
    if ok.sum() < 5:
        return None
    pts = p.xy[ok]
    return float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 0].max()), float(pts[:, 1].max())


def same_person(p: RawPersonPose, q: RawPersonPose, aspect: float, tol: float = 0.15) -> bool:
    """True when two detections put the same joints in the same places (within ``tol`` of body height)."""
    ok = (p.vis > 0.3) & (q.vis > 0.3) & np.all(np.isfinite(p.xy), axis=1) & np.all(np.isfinite(q.xy), axis=1)
    if ok.sum() < 6:
        return False
    bp, bq = person_box(p), person_box(q)
    if bp is None or bq is None:
        return False
    iso = np.array([aspect, 1.0])
    d = np.linalg.norm((p.xy[ok] - q.xy[ok]) * iso, axis=1)
    height = max(bp[3] - bp[1], bq[3] - bq[1], 1e-3)
    return float(np.median(d)) < tol * height


def cut_by_inner_edge(box: tuple[float, float, float, float], tile: Tile, margin: float = 0.01) -> bool:
    """True when the box touches a tile edge that is not also an edge of the frame."""
    x0, y0, w, h = tile
    bx0, by0, bx1, by1 = box
    eps = 1e-6
    return (
        (x0 > eps and bx0 < x0 + margin)
        or (x0 + w < 1 - eps and bx1 > x0 + w - margin)
        or (y0 > eps and by0 < y0 + margin)
        or (y0 + h < 1 - eps and by1 > y0 + h - margin)
    )


def to_frame(p: RawPersonPose, tile: Tile) -> RawPersonPose:
    """Map a person found on a tile back to whole-frame normalised coordinates."""
    x0, y0, w, h = tile
    xy = p.xy.copy()
    xy[:, 0] = x0 + xy[:, 0] * w
    xy[:, 1] = y0 + xy[:, 1] * h
    return RawPersonPose(xy=xy, vis=p.vis, world=p.world)


def merge_people(whole: list[RawPersonPose], tiled: list[tuple[Tile, RawPersonPose]], aspect: float) -> list[RawPersonPose]:
    """Whole-frame people first, then each tile person not cut by an inner edge or already found."""
    people = list(whole)
    for tile, p in tiled:
        q = to_frame(p, tile)
        box = person_box(q)
        if box is None or cut_by_inner_edge(box, tile):
            continue
        if any(same_person(q, kept, aspect) for kept in people):
            continue
        people.append(q)
    return people


class TiledPoseEstimator:
    """Runs ``make(num_poses)`` estimators on the whole frame and on zoomed tiles of it."""

    def __init__(self, make: Callable[[int], PoseEstimator], tiles: list[Tile] | None = None, poses_per_tile: int = 3) -> None:
        self.tiles = tiles if tiles is not None else tile_grid()
        self._whole = make(2)
        self._parts = [make(poses_per_tile) for _ in self.tiles]
        self.name = f"{getattr(self._whole, 'name', 'pose')}+zoom{len(self.tiles)}"
        self.version = getattr(self._whole, "version", "unknown")

    def process(self, rgb: np.ndarray, t_ms: float, frame_index: int) -> RawFramePoses:
        h, w = rgb.shape[:2]
        whole = self._whole.process(rgb, t_ms, frame_index)
        found: list[tuple[Tile, RawPersonPose]] = []
        for tile, est in zip(self.tiles, self._parts):
            x0, y0, tw, th = tile
            px0, py0 = int(round(x0 * w)), int(round(y0 * h))
            px1, py1 = int(round((x0 + tw) * w)), int(round((y0 + th) * h))
            # use the exact pixel crop so the tile → frame mapping has no rounding drift
            exact = (px0 / w, py0 / h, (px1 - px0) / w, (py1 - py0) / h)
            res = est.process(np.ascontiguousarray(rgb[py0:py1, px0:px1]), t_ms, frame_index)
            found.extend((exact, p) for p in res.people)
        people = merge_people(whole.people, found, w / float(h))
        return RawFramePoses(t_ms=whole.t_ms, frame_index=whole.frame_index, people=people)

    def close(self) -> None:
        for est in [self._whole, *self._parts]:
            try:
                est.close()
            except Exception:  # pragma: no cover
                pass
