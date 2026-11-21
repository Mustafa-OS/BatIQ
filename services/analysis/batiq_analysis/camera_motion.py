"""Camera-motion estimation from background optical flow.

Phone clips are often hand-held, or panned to follow the ball. Front-foot
detection relies on a planted foot being (nearly) stationary, which is only
true in a ground-fixed frame. We therefore estimate a per-frame similarity
transform that maps each frame into the first frame's pixel space by tracking
background corners (people masked out) with pyramidal Lucas–Kanade flow and
fitting a RANSAC partial-affine model.

When the background barely moves the transform snaps to identity, so a
tripod clip accumulates no drift from flow noise.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class MotionStep:
    transform: np.ndarray  # (2, 3) reference ← current, full-resolution pixels
    ok: bool
    inliers: int
    median_flow_px: float


def _to3(m: np.ndarray) -> np.ndarray:
    out = np.eye(3)
    out[:2, :] = m
    return out


class CameraMotionEstimator:
    def __init__(self, frame_width: int, frame_height: int, work_width: int = 480) -> None:
        self.W, self.H = frame_width, frame_height
        self.scale = min(1.0, work_width / float(max(frame_width, 1)))
        self._prev_gray: np.ndarray | None = None
        self._prev_mask: np.ndarray | None = None
        self._acc = np.eye(3)
        self.static_threshold_px = 0.35  # median flow (work px) treated as no motion

    def _prep(self, bgr: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        if self.scale < 1.0:
            gray = cv2.resize(gray, None, fx=self.scale, fy=self.scale, interpolation=cv2.INTER_AREA)
        return gray

    def _mask(self, shape: tuple[int, int], boxes: list[tuple[float, float, float, float]]) -> np.ndarray:
        mask = np.full(shape, 255, dtype=np.uint8)
        h, w = shape
        for x0, y0, x1, y1 in boxes:
            bw, bh = x1 - x0, y1 - y0
            ex, ey = 0.25 * bw + 4, 0.12 * bh + 4
            a = int(max(0, (x0 - ex) * self.scale))
            b = int(max(0, (y0 - ey) * self.scale))
            c = int(min(w, (x1 + ex) * self.scale))
            d = int(min(h, (y1 + ey) * self.scale))
            if c > a and d > b:
                mask[b:d, a:c] = 0
        return mask

    def _ground_mask(self, mask: np.ndarray, band: tuple[float, float] | None) -> np.ndarray | None:
        if band is None:
            return None
        y0 = int(max(0, band[0] * self.scale))
        y1 = int(min(mask.shape[0], band[1] * self.scale))
        if y1 - y0 < 8:
            return None
        g = np.zeros_like(mask)
        g[y0:y1, :] = mask[y0:y1, :]
        return g

    def update(
        self,
        bgr: np.ndarray,
        person_boxes_px: list[tuple[float, float, float, float]],
        ground_band_px: tuple[float, float] | None = None,
    ) -> MotionStep:
        """Advance one frame.

        ``ground_band_px`` (y-range in full-resolution pixels around the athlete's
        feet) restricts feature tracking to ground texture at roughly the
        athlete's depth when it has enough corners. This matters when the camera
        *translates* (operator walking alongside): distant background then moves
        less than the ground under the athlete (parallax), and stabilising on it
        would under-correct.
        """
        gray = self._prep(bgr)
        mask = self._mask(gray.shape, person_boxes_px)
        gmask = self._ground_mask(mask, ground_band_px)
        if self._prev_gray is None:
            self._prev_gray, self._prev_mask, self._prev_gmask = gray, mask, gmask
            return MotionStep(self._acc[:2].copy(), True, 0, 0.0)

        step = np.eye(3)
        ok = False
        inliers = 0
        median_flow = 0.0
        pts = None
        prev_g = getattr(self, "_prev_gmask", None)
        if prev_g is not None:
            pts = cv2.goodFeaturesToTrack(self._prev_gray, maxCorners=400, qualityLevel=0.005, minDistance=5, mask=prev_g, blockSize=7)
            if pts is not None and len(pts) < 25:
                pts = None
        if pts is None:
            pts = cv2.goodFeaturesToTrack(
                self._prev_gray, maxCorners=500, qualityLevel=0.01, minDistance=7, mask=self._prev_mask, blockSize=7
            )
        if pts is not None and len(pts) >= 12:
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(self._prev_gray, gray, pts, None, winSize=(21, 21), maxLevel=3)
            back, st2, _ = cv2.calcOpticalFlowPyrLK(gray, self._prev_gray, nxt, None, winSize=(21, 21), maxLevel=3)
            fb_err = np.linalg.norm((back - pts).reshape(-1, 2), axis=1)
            good = (st.reshape(-1) == 1) & (st2.reshape(-1) == 1) & (fb_err < 1.0)
            # also drop points that land inside the current person mask
            if good.sum() >= 12:
                p0 = pts.reshape(-1, 2)[good]
                p1 = nxt.reshape(-1, 2)[good]
                xi = np.clip(p1[:, 0].astype(int), 0, gray.shape[1] - 1)
                yi = np.clip(p1[:, 1].astype(int), 0, gray.shape[0] - 1)
                keep = mask[yi, xi] > 0
                p0, p1 = p0[keep], p1[keep]
            else:
                p0 = p1 = np.empty((0, 2))
            if len(p0) >= 12:
                flow = np.linalg.norm(p1 - p0, axis=1)
                median_flow = float(np.median(flow))
                if median_flow < self.static_threshold_px:
                    ok = True
                    inliers = len(p0)
                else:
                    m, inl = cv2.estimateAffinePartial2D(
                        p1, p0, method=cv2.RANSAC, ransacReprojThreshold=1.5, maxIters=2000, confidence=0.99
                    )
                    if m is not None and inl is not None and int(inl.sum()) >= 12:
                        inliers = int(inl.sum())
                        # current(work) -> prev(work); convert to full-resolution pixels.
                        s = self.scale
                        m_full = m.copy()
                        m_full[:, 2] = m[:, 2] / s
                        scale_factor = float(np.sqrt(abs(np.linalg.det(m[:, :2]))))
                        if 0.8 < scale_factor < 1.25:
                            step = _to3(m_full)
                            ok = True
        self._acc = self._acc @ step
        self._prev_gray, self._prev_mask, self._prev_gmask = gray, mask, gmask
        return MotionStep(self._acc[:2].copy(), ok, inliers, median_flow / max(self.scale, 1e-6))


def summarize_motion(cam: np.ndarray, cam_ok: np.ndarray, width: int, height: int) -> tuple[str, float, dict[str, float]]:
    """Classify camera motion over the clip.

    Returns ``(label, score, stats)`` where ``label`` is one of ``static``,
    ``panning``, ``shaky``, ``unreliable`` and ``score`` (0–1) expresses how
    much the motion compensation can be trusted for velocity-based events.
    """
    n = cam.shape[0]
    if n == 0:
        return "unknown", 0.5, {}
    tx = cam[:, 0, 2] / max(width, 1)
    ty = cam[:, 1, 2] / max(height, 1)
    trans_range = float(max(np.ptp(tx), np.ptp(ty))) if n > 1 else 0.0
    # Frame-to-frame jitter: second difference of translation.
    if n > 3:
        jitter = float(np.median(np.abs(np.diff(tx, 2))) + np.median(np.abs(np.diff(ty, 2))))
    else:
        jitter = 0.0
    ok_frac = float(np.mean(cam_ok)) if n else 0.0
    stats = {"translation_range_frac": trans_range, "jitter_frac": jitter, "ok_fraction": ok_frac}
    if ok_frac < 0.7:
        return "unreliable", 0.35, stats
    if trans_range < 0.02:
        return "static", 1.0, stats
    if jitter > 0.004:
        return "shaky", 0.55, stats
    return "panning", 0.8, stats
