"""Core data structures shared across the analysis layers.

Everything here is plain data (dataclasses + numpy arrays) so it can be
serialised by the API layer without importing model or video code.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

import numpy as np

ActionType = Literal["batting"]
Availability = Literal["available", "low_confidence", "unavailable"]
EventSource = Literal["automatic", "user_corrected"]
Severity = Literal["info", "warning", "critical"]


@dataclass
class VideoInfo:
    width: int
    height: int
    fps: float
    duration_ms: float
    frame_count: int
    codec: str | None = None
    rotation: int = 0
    source_format: str | None = None
    has_audio: bool = False

    @property
    def orientation(self) -> str:
        if self.width == self.height:
            return "square"
        return "landscape" if self.width > self.height else "portrait"


@dataclass
class PoseSeries:
    """Per-frame pose estimates for the selected athlete.

    Shapes (N = number of analysed frames, L = 33 landmarks):

    * ``t_ms`` (N,) presentation timestamps in milliseconds, strictly increasing
    * ``frame_index`` (N,) source frame index in the decoded clip
    * ``xy`` (N, L, 2) normalised image coordinates (0–1, y down); NaN if absent
    * ``vis`` (N, L) landmark visibility × presence in 0–1
    * ``world`` (N, L, 3) model-estimated metric 3D (x right, y down, z away,
      hip-centred); NaN if absent
    * ``detected`` (N,) whether the athlete was found in the frame
    * ``n_people`` (N,) number of people detected in the frame
    * ``cam`` (N, 2, 3) affine transform mapping frame pixels → reference
      (first frame) pixels, for camera-motion compensation
    * ``cam_ok`` (N,) whether the camera transform was estimated reliably
    """

    t_ms: np.ndarray
    frame_index: np.ndarray
    xy: np.ndarray
    vis: np.ndarray
    world: np.ndarray
    detected: np.ndarray
    n_people: np.ndarray
    cam: np.ndarray
    cam_ok: np.ndarray
    width: int
    height: int
    model_name: str = "unknown"
    model_version: str = "unknown"
    label_swaps: dict[str, int] = field(default_factory=dict)

    @property
    def n(self) -> int:
        return int(self.t_ms.shape[0])

    def pixels(self) -> np.ndarray:
        """Landmarks in source pixels (N, L, 2)."""
        return self.xy * np.array([self.width, self.height], dtype=float)

    def stabilized_pixels(self) -> np.ndarray:
        """Landmarks in reference-frame pixels (camera motion removed)."""
        px = self.pixels()
        a = self.cam[:, :, :2]  # (N, 2, 2)
        b = self.cam[:, :, 2]  # (N, 2)
        return np.einsum("nij,nlj->nli", a, px) + b[:, None, :]

    def to_npz_dict(self) -> dict[str, Any]:
        return {
            "t_ms": self.t_ms,
            "frame_index": self.frame_index,
            "xy": self.xy.astype(np.float32),
            "vis": self.vis.astype(np.float32),
            "world": self.world.astype(np.float32),
            "detected": self.detected,
            "n_people": self.n_people,
            "cam": self.cam.astype(np.float32),
            "cam_ok": self.cam_ok,
            "meta": np.array(
                [self.width, self.height], dtype=np.int64
            ),
            "model": np.array([self.model_name, self.model_version]),
        }

    @classmethod
    def from_npz(cls, data: Any) -> "PoseSeries":
        meta = data["meta"]
        model = data["model"] if "model" in data else np.array(["unknown", "unknown"])
        return cls(
            t_ms=np.asarray(data["t_ms"], dtype=float),
            frame_index=np.asarray(data["frame_index"], dtype=int),
            xy=np.asarray(data["xy"], dtype=float),
            vis=np.asarray(data["vis"], dtype=float),
            world=np.asarray(data["world"], dtype=float),
            detected=np.asarray(data["detected"], dtype=bool),
            n_people=np.asarray(data["n_people"], dtype=int),
            cam=np.asarray(data["cam"], dtype=float),
            cam_ok=np.asarray(data["cam_ok"], dtype=bool),
            width=int(meta[0]),
            height=int(meta[1]),
            model_name=str(model[0]),
            model_version=str(model[1]),
        )


@dataclass
class AnalysisWarning:
    code: str
    severity: Severity
    message: str
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class Event:
    """A detected (or user-corrected) phase event."""

    type: str
    label: str
    status: Literal["detected", "estimated", "unavailable"]
    t_ms: float | None
    window_ms: tuple[float, float] | None
    confidence: float
    source: EventSource = "automatic"
    method: str = ""
    reason: str | None = None
    evidence: dict[str, Any] = field(default_factory=dict)
    is_window: bool = False
    """True when the event is inherently a window (e.g. follow-through)."""
    automatic_t_ms: float | None = None
    """The automatically detected time, retained when the user corrects an event."""
    automatic_confidence: float | None = None

    @property
    def available(self) -> bool:
        return self.status != "unavailable" and self.t_ms is not None


@dataclass
class MetricResult:
    key: str
    label: str
    value: float | None
    unit: str
    phase_or_window: str
    confidence: float
    availability: Availability
    method_version: str
    method: str
    limitations: list[str]
    unavailable_reason: str | None = None
    # When withheld: a short plain-words headline ("Needs side-on or angled footage") and what to
    # do differently next time. Both None when the value is shown.
    unavailable_title: str | None = None
    unavailable_fix: str | None = None
    display_value: str | None = None
    category: str | None = None
    details: dict[str, Any] = field(default_factory=dict)
    confidence_factors: dict[str, float] = field(default_factory=dict)
    flags: list[dict[str, Any]] = field(default_factory=list)
    anchor_t_ms: float | None = None


@dataclass
class TimeSeries:
    key: str
    label: str
    unit: str
    t_ms: list[float]
    values: list[float | None]
    confidence: list[float]
    method: str = ""


@dataclass
class Roles:
    """Which body side does what, and how we know."""

    action_type: ActionType
    dominant_side: str | None  # batting hand: "right" | "left"-handed
    dominant_source: Literal["user", "auto", "user_overridden_by_evidence", "unknown"]
    dominant_confidence: float
    travel_direction: int | None  # +1 = moving toward +x in reference frame, -1 = toward -x
    lead_side: str | None = None  # front foot / lead side label as tracked
    notes: list[str] = field(default_factory=list)


@dataclass
class QualityReport:
    overall: float
    grade: Literal["good", "fair", "poor"]
    view_label: str
    view_suitability: float
    visibility: float
    full_body_fraction: float
    detection_fraction: float
    fps: float
    analyzed_fps: float
    frames_analyzed: int
    duration_ms: float
    camera_motion: str
    camera_motion_score: float
    multiple_people: bool
    athlete_selection_confidence: float
    orientation: str
    body_height_px: float | None
    warnings: list[AnalysisWarning] = field(default_factory=list)
    view_reasons: list[str] = field(default_factory=list)


@dataclass
class AnalysisResult:
    analysis_version: str
    action_type: ActionType
    video: VideoInfo
    quality: QualityReport
    roles: Roles
    events: list[Event]
    metrics: list[MetricResult]
    series: list[TimeSeries]
    warnings: list[AnalysisWarning]
    timings_ms: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return _jsonable(asdict(self))


def _jsonable(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, (np.floating,)):
        f = float(obj)
        return f if np.isfinite(f) else None
    if isinstance(obj, float):
        return obj if np.isfinite(obj) else None
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return _jsonable(obj.tolist())
    return obj
