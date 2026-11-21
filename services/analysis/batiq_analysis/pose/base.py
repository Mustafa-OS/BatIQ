"""Pose estimator interface.

Metric and phase code never imports a model directly; it consumes
``RawPersonPose`` records produced by any implementation of
:class:`PoseEstimator`. To switch models, implement this protocol and map the
model's keypoints onto the 33-point topology in ``landmarks.py`` (unmapped
points stay NaN with zero visibility).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np


@dataclass
class RawPersonPose:
    xy: np.ndarray  # (33, 2) normalised image coords
    vis: np.ndarray  # (33,) 0–1
    world: np.ndarray  # (33, 3) metres, camera-aligned, hip-centred (NaN if unsupported)


@dataclass
class RawFramePoses:
    t_ms: float
    frame_index: int
    people: list[RawPersonPose]


class PoseEstimator(Protocol):
    name: str
    version: str

    def process(self, rgb: np.ndarray, t_ms: float, frame_index: int) -> RawFramePoses:
        """Estimate poses for one frame. ``t_ms`` must be strictly increasing."""
        ...

    def close(self) -> None: ...
