"""MediaPipe Pose Landmarker adapter (VIDEO running mode)."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np

from ..errors import AnalysisError
from ..landmarks import N_LANDMARKS
from .base import RawFramePoses, RawPersonPose

MODELS_DIR = Path(__file__).resolve().parents[2] / "models"
MODEL_FILES = {
    "heavy": "pose_landmarker_heavy.task",
    "full": "pose_landmarker_full.task",
    "lite": "pose_landmarker_lite.task",
}
MODEL_URLS = {
    k: f"https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_{k}/float16/latest/pose_landmarker_{k}.task"
    for k in MODEL_FILES
}


def resolve_model_path(variant: str = "heavy") -> Path:
    env = os.environ.get("BATIQ_POSE_MODEL_PATH")
    if env:
        return Path(env)
    return MODELS_DIR / MODEL_FILES.get(variant, MODEL_FILES["heavy"])


class MediaPipePoseEstimator:
    """Wraps ``mediapipe.tasks.vision.PoseLandmarker``.

    ``num_poses=2`` is used so a second person in frame can be *noticed* (and
    the athlete selected deliberately) rather than silently tracked.
    """

    def __init__(
        self,
        variant: str = "heavy",
        num_poses: int = 2,
        min_detection_confidence: float = 0.5,
        min_presence_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        try:
            import mediapipe as mp
            from mediapipe.tasks import python as mp_tasks
            from mediapipe.tasks.python import vision
        except Exception as exc:  # pragma: no cover - environment issue
            raise AnalysisError("ANALYSIS_FAILED", "Pose model runtime is not installed") from exc

        path = resolve_model_path(variant)
        if not path.exists():
            raise AnalysisError(
                "ANALYSIS_FAILED",
                f"Pose model file missing at {path}. Run `make models` to download it.",
            )
        self._mp = mp
        opts = vision.PoseLandmarkerOptions(
            base_options=mp_tasks.BaseOptions(model_asset_path=str(path)),
            running_mode=vision.RunningMode.VIDEO,
            num_poses=num_poses,
            min_pose_detection_confidence=min_detection_confidence,
            min_pose_presence_confidence=min_presence_confidence,
            min_tracking_confidence=min_tracking_confidence,
            output_segmentation_masks=False,
        )
        self._landmarker = vision.PoseLandmarker.create_from_options(opts)
        self.name = f"mediapipe-pose-landmarker-{variant}"
        self.version = getattr(mp, "__version__", "unknown")
        self._last_ts = -1

    def process(self, rgb: np.ndarray, t_ms: float, frame_index: int) -> RawFramePoses:
        ts = int(round(t_ms))
        if ts <= self._last_ts:
            ts = self._last_ts + 1
        self._last_ts = ts
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        result = self._landmarker.detect_for_video(image, ts)
        people: list[RawPersonPose] = []
        worlds = result.pose_world_landmarks or []
        for k, lms in enumerate(result.pose_landmarks or []):
            xy = np.full((N_LANDMARKS, 2), np.nan)
            vis = np.zeros(N_LANDMARKS)
            world = np.full((N_LANDMARKS, 3), np.nan)
            for i, lm in enumerate(lms[:N_LANDMARKS]):
                xy[i] = (lm.x, lm.y)
                v = lm.visibility if lm.visibility is not None else 0.0
                p = lm.presence if lm.presence is not None else 1.0
                vis[i] = float(np.clip(v * p, 0.0, 1.0))
            if k < len(worlds):
                for i, wl in enumerate(worlds[k][:N_LANDMARKS]):
                    world[i] = (wl.x, wl.y, wl.z)
            people.append(RawPersonPose(xy=xy, vis=vis, world=world))
        return RawFramePoses(t_ms=float(t_ms), frame_index=frame_index, people=people)

    def close(self) -> None:
        try:
            self._landmarker.close()
        except Exception:  # pragma: no cover
            pass
