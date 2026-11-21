from .base import PoseEstimator, RawFramePoses, RawPersonPose

__all__ = ["PoseEstimator", "RawFramePoses", "RawPersonPose", "create_estimator"]


def create_estimator(kind: str = "mediapipe", variant: str = "heavy", zoom: bool = False) -> PoseEstimator:
    """Factory so callers never import a concrete model module directly.

    ``zoom=True`` returns the zoomed pass (:mod:`.tiled`): the same model run on the whole
    frame and on overlapping tiles of it, for batters who are small in the frame.
    """
    if kind == "mediapipe":
        from .mediapipe_adapter import MediaPipePoseEstimator

        if zoom:
            from .tiled import TiledPoseEstimator

            return TiledPoseEstimator(lambda n: MediaPipePoseEstimator(variant=variant, num_poses=n))
        return MediaPipePoseEstimator(variant=variant)
    raise ValueError(f"unknown pose estimator: {kind}")
