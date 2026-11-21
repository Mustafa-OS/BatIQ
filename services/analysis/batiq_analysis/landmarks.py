"""Landmark topology (MediaPipe Pose 33-point convention).

The rest of the package refers to landmarks by name through this module so a
different pose model can be adapted by mapping its keypoints onto these indices.
"""

from __future__ import annotations

NAMES: tuple[str, ...] = (
    "nose",
    "left_eye_inner",
    "left_eye",
    "left_eye_outer",
    "right_eye_inner",
    "right_eye",
    "right_eye_outer",
    "left_ear",
    "right_ear",
    "mouth_left",
    "mouth_right",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_pinky",
    "right_pinky",
    "left_index",
    "right_index",
    "left_thumb",
    "right_thumb",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
    "left_heel",
    "right_heel",
    "left_foot_index",
    "right_foot_index",
)

N_LANDMARKS = len(NAMES)
IDX: dict[str, int] = {name: i for i, name in enumerate(NAMES)}

NOSE = IDX["nose"]
L_EAR, R_EAR = IDX["left_ear"], IDX["right_ear"]
L_SHOULDER, R_SHOULDER = IDX["left_shoulder"], IDX["right_shoulder"]
L_ELBOW, R_ELBOW = IDX["left_elbow"], IDX["right_elbow"]
L_WRIST, R_WRIST = IDX["left_wrist"], IDX["right_wrist"]
L_HIP, R_HIP = IDX["left_hip"], IDX["right_hip"]
L_KNEE, R_KNEE = IDX["left_knee"], IDX["right_knee"]
L_ANKLE, R_ANKLE = IDX["left_ankle"], IDX["right_ankle"]
L_HEEL, R_HEEL = IDX["left_heel"], IDX["right_heel"]
L_TOE, R_TOE = IDX["left_foot_index"], IDX["right_foot_index"]

SIDES = ("left", "right")


def side_index(side: str, part: str) -> int:
    """Index for e.g. ``side_index("left", "knee")``."""
    return IDX[f"{side}_{part}"]


def other_side(side: str) -> str:
    return "right" if side == "left" else "left"


# Bilateral pairs grouped by body region. Label repair swaps a whole group at once.
LOWER_BODY_PAIRS: tuple[tuple[int, int], ...] = (
    (L_HIP, R_HIP),
    (L_KNEE, R_KNEE),
    (L_ANKLE, R_ANKLE),
    (L_HEEL, R_HEEL),
    (L_TOE, R_TOE),
)
LEG_PAIRS: tuple[tuple[int, int], ...] = LOWER_BODY_PAIRS[1:]  # excludes hips
UPPER_BODY_PAIRS: tuple[tuple[int, int], ...] = (
    (L_SHOULDER, R_SHOULDER),
    (L_ELBOW, R_ELBOW),
    (L_WRIST, R_WRIST),
    (IDX["left_pinky"], IDX["right_pinky"]),
    (IDX["left_index"], IDX["right_index"]),
    (IDX["left_thumb"], IDX["right_thumb"]),
)
ARM_PAIRS: tuple[tuple[int, int], ...] = UPPER_BODY_PAIRS[1:]  # excludes shoulders

# Skeleton edges drawn by the client overlay (kept here so the API can serve them).
SKELETON_EDGES: tuple[tuple[int, int], ...] = (
    (L_SHOULDER, R_SHOULDER),
    (L_SHOULDER, L_ELBOW),
    (L_ELBOW, L_WRIST),
    (R_SHOULDER, R_ELBOW),
    (R_ELBOW, R_WRIST),
    (L_SHOULDER, L_HIP),
    (R_SHOULDER, R_HIP),
    (L_HIP, R_HIP),
    (L_HIP, L_KNEE),
    (L_KNEE, L_ANKLE),
    (R_HIP, R_KNEE),
    (R_KNEE, R_ANKLE),
    (L_ANKLE, L_HEEL),
    (L_HEEL, L_TOE),
    (L_ANKLE, L_TOE),
    (R_ANKLE, R_HEEL),
    (R_HEEL, R_TOE),
    (R_ANKLE, R_TOE),
    (NOSE, L_EAR),
    (NOSE, R_EAR),
)

# Landmarks that must be visible for a "full body in frame" judgement.
FULL_BODY_SET: tuple[int, ...] = (
    NOSE,
    L_SHOULDER,
    R_SHOULDER,
    L_HIP,
    R_HIP,
    L_KNEE,
    R_KNEE,
    L_ANKLE,
    R_ANKLE,
)
