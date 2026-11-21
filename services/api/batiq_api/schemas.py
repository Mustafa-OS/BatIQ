"""Versioned public API schemas (Pydantic v2).

These models are the contract: the OpenAPI document generated from them feeds
``packages/contracts`` (TypeScript types for the web client). Unavailable and
uncertain states are explicit fields, never omitted values.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ActionType = Literal["batting"]
SessionStatus = Literal["uploaded", "queued", "processing", "complete", "failed"]
JobStage = Literal["queued", "upload", "preparing", "pose_tracking", "phase_detection", "metric_calculation", "feedback", "done"]
Availability = Literal["available", "low_confidence", "unavailable"]
EventStatus = Literal["detected", "estimated", "unavailable"]
EventSource = Literal["automatic", "user_corrected"]
Severity = Literal["info", "warning", "critical"]


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, json_schema_serialization_defaults_required=True)


# ----------------------------------------------------------------------------- errors


class ErrorBody(APIModel):
    code: str = Field(description="Stable machine-readable code, e.g. VIDEO_TOO_LONG")
    message: str
    fix: str | None = Field(default=None, description="What the user can do about it")
    detail: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(APIModel):
    error: ErrorBody


# ----------------------------------------------------------------------------- users


class Preferences(APIModel):
    batting_hand: Literal["right", "left"] | None = None
    height_cm: float | None = Field(default=None, ge=100, le=230)
    experience_level: Literal["beginner", "club", "academy", "elite", "coach"] | None = None
    goals: str | None = Field(default=None, max_length=280, description="Optional, sent to the AI coach only if AI feedback is enabled")
    ai_feedback: bool = Field(default=False, description="Allow sending computed metrics (never video) to the configured AI provider")
    keep_original: bool = Field(default=False, description="Keep the uploaded original file; otherwise only the metadata-stripped playback copy is kept")
    units: Literal["metric", "imperial"] = "metric"


class PreferencesPatch(APIModel):
    batting_hand: Literal["right", "left"] | None = None
    height_cm: float | None = Field(default=None, ge=100, le=230)
    experience_level: Literal["beginner", "club", "academy", "elite", "coach"] | None = None
    goals: str | None = Field(default=None, max_length=280)
    ai_feedback: bool | None = None
    keep_original: bool | None = None
    units: Literal["metric", "imperial"] | None = None


class ConsentRequest(APIModel):
    version: str = Field(description="Consent text version the user accepted")
    accepted: bool
    ai_feedback: bool = False


class UserOut(APIModel):
    id: str
    created_at: datetime
    preferences: Preferences
    consent_version: str | None
    consent_at: datetime | None
    current_consent_version: str
    consent_required: bool
    session_count: int
    storage_bytes: int


class DataDeletionResult(APIModel):
    sessions_deleted: int
    bytes_deleted: int


# ----------------------------------------------------------------------------- analysis pieces


class VideoInfoOut(APIModel):
    width: int
    height: int
    fps: float
    duration_ms: float
    frame_count: int
    codec: str | None = None
    rotation: int = 0
    orientation: str | None = None


class WarningOut(APIModel):
    code: str
    severity: Severity
    message: str
    detail: dict[str, Any] = Field(default_factory=dict)


class QualityOut(APIModel):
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
    body_height_px: float | None = None
    warnings: list[WarningOut] = Field(default_factory=list)
    view_reasons: list[str] = Field(default_factory=list)
    view_stats: dict[str, Any] = Field(default_factory=dict)


class RolesOut(APIModel):
    action_type: ActionType
    dominant_side: str | None = Field(description="Batting hand used for analysis")
    dominant_source: str | None = None
    dominant_confidence: float | None = None
    travel_direction: int | None = None
    lead_side: str | None = None
    notes: list[str] = Field(default_factory=list)


class EventOut(APIModel):
    type: str
    label: str
    status: EventStatus
    t_ms: float | None
    window_ms: tuple[float, float] | None = None
    confidence: float
    source: EventSource
    method: str | None = None
    reason: str | None = None
    evidence: dict[str, Any] = Field(default_factory=dict)
    is_window: bool = False
    automatic_t_ms: float | None = None
    automatic_confidence: float | None = None
    editable: bool = True


class MetricFlag(APIModel):
    code: str
    severity: str
    message: str
    reference_deg: float | None = None


class MetricOut(APIModel):
    key: str
    label: str
    value: float | None
    unit: str
    phase_or_window: str
    confidence: float = Field(ge=0, le=1)
    availability: Availability
    method_version: str
    method: str | None = None
    limitations: list[str] = Field(default_factory=list)
    unavailable_reason: str | None = None
    unavailable_title: str | None = Field(default=None, description="Short plain-words headline when the value is withheld.")
    unavailable_fix: str | None = Field(default=None, description="What to change next time so the value can be measured.")
    display_value: str | None = None
    category: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    confidence_factors: dict[str, float] = Field(default_factory=dict)
    flags: list[MetricFlag] = Field(default_factory=list)
    anchor_t_ms: float | None = None


class SeriesOut(APIModel):
    key: str
    label: str
    unit: str
    t_ms: list[float]
    values: list[float | None]
    confidence: list[float | None]
    method: str | None = None


class MetricDefinitionOut(APIModel):
    key: str
    action: ActionType
    label: str
    short_label: str
    unit: str
    coaching_question: str
    what_it_means: str
    how_measured: str
    formula: str
    convention: str
    phase_or_window: str
    method: str
    method_label: str | None = None
    method_version: str
    confidence_floor: float
    confidence_cap: float
    limitations: list[str]
    references: list[str]
    higher_is: str | None = None
    views: list[Literal["side_on", "oblique", "end_on"]] = Field(default_factory=lambda: ["side_on", "oblique", "end_on"], description="Camera views that can produce this value.")
    reference_values: list[str] = Field(default_factory=list, description="Published lab values for context, each with its source. Never a target.")


# ----------------------------------------------------------------------------- feedback


class DrillOut(APIModel):
    id: str
    name: str
    action: ActionType
    purpose: str
    setup: str
    steps: list[str]
    dosage: str
    safety_note: str
    targets: list[str] = Field(description="Metric keys this drill relates to")
    source: str
    review_status: Literal["pending_expert_review", "reviewed"]


class Observation(APIModel):
    metric_key: str
    text: str
    evidence: str | None = None


class PriorityCue(APIModel):
    cue: str
    why: str
    metric_keys: list[str] = Field(default_factory=list)


class FeedbackDrill(APIModel):
    drill: DrillOut
    linked_metric_key: str | None = None
    reason: str


class FeedbackContent(APIModel):
    summary: str
    observations: list[Observation] = Field(default_factory=list, max_length=8)
    priority_cues: list[PriorityCue] = Field(default_factory=list, max_length=3)
    drills: list[FeedbackDrill] = Field(default_factory=list, max_length=3)
    limitations: list[str] = Field(default_factory=list)
    when_to_seek_help: str | None = None


class FeedbackOut(APIModel):
    status: Literal["ready", "pending", "failed"]
    provider: str
    model: str | None = None
    prompt_version: str
    schema_version: str
    created_at: datetime
    content: FeedbackContent | None = None
    fallback_reason: str | None = None
    is_ai_generated: bool


# ----------------------------------------------------------------------------- sessions


class JobOut(APIModel):
    id: str
    kind: str
    status: Literal["queued", "running", "succeeded", "failed", "cancelled"]
    stage: str
    progress: float
    retry_count: int
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None


class MediaLinks(APIModel):
    video_url: str | None = None
    poster_url: str | None = None
    expires_at: int | None = None


class SessionError(APIModel):
    code: str
    message: str
    fix: str | None = None


class SessionOut(APIModel):
    id: str
    action_type: ActionType
    status: SessionStatus
    created_at: datetime
    updated_at: datetime
    analyzed_at: datetime | None = None
    source: dict[str, Any] = Field(default_factory=dict, description="Probe of the uploaded source (dimensions, fps, duration)")
    trim_start_ms: float | None = None
    trim_end_ms: float | None = None
    capture_metadata: dict[str, Any] = Field(default_factory=dict)
    analysis_version: str | None = None
    quality_grade: str | None = None
    view_label: str | None = None
    corrections_count: int = 0
    original_retained: bool
    job: JobOut | None = None
    error: SessionError | None = None
    media: MediaLinks = Field(default_factory=MediaLinks)


class AnalysisOut(APIModel):
    session_id: str
    action_type: ActionType
    analysis_version: str
    revision: int = Field(description="Increments each time user corrections re-run the analysis")
    video: VideoInfoOut
    quality: QualityOut
    roles: RolesOut
    events: list[EventOut]
    metrics: list[MetricOut]
    series: list[SeriesOut]
    warnings: list[WarningOut]
    feedback: FeedbackOut | None = None
    disclaimer: str


class SessionSummaryMetric(APIModel):
    key: str
    value: float | None
    unit: str
    confidence: float
    availability: Availability


class SessionListItem(APIModel):
    id: str
    action_type: ActionType
    status: SessionStatus
    created_at: datetime
    analysis_version: str | None = None
    quality_grade: str | None = None
    quality_overall: float | None = None
    view_label: str | None = None
    corrections_count: int = 0
    error_code: str | None = None
    comparable: bool = Field(description="Whether this session is comparable for trends (complete, ≥ fair quality, same analysis version)")
    comparability_notes: list[str] = Field(default_factory=list)
    metrics: list[SessionSummaryMetric] = Field(default_factory=list)
    poster_url: str | None = None


class SessionList(APIModel):
    items: list[SessionListItem]
    total: int


class TrendPoint(APIModel):
    session_id: str
    created_at: datetime
    value: float | None
    confidence: float
    availability: Availability
    comparable: bool
    quality_grade: str | None = None
    analysis_version: str | None = None


class TrendOut(APIModel):
    metric_key: str
    label: str
    unit: str
    points: list[TrendPoint]
    comparable_count: int
    note: str


# ----------------------------------------------------------------------------- requests


class AnalyzeRequest(APIModel):
    action_type: ActionType | None = Field(default=None, description="Override the action chosen at upload")
    trim_start_ms: float | None = Field(default=None, ge=0)
    trim_end_ms: float | None = Field(default=None, gt=0)
    batting_hand: Literal["right", "left"] | None = None
    height_cm: float | None = Field(default=None, ge=100, le=230)
    capture_metadata: dict[str, Any] | None = Field(default=None, description="Optional self-reported capture info (camera position, slow-motion)")


class EventCorrection(APIModel):
    type: str
    t_ms: float | None = Field(default=None, description="New timestamp; null with reset=true restores the automatic value")
    reset: bool = False


class EventsPatch(APIModel):
    corrections: list[EventCorrection] = Field(min_length=1, max_length=8)


class HealthOut(APIModel):
    status: Literal["ok", "degraded"]
    api_version: str
    schema_version: str
    analysis_version: str
    ffmpeg: bool
    pose_model: bool
    feedback_provider: str
    feedback_model: str | None = None
    jobs_queued: int
    jobs_running: int


class UploadLimits(APIModel):
    max_upload_mb: int
    max_source_duration_s: float
    supported_extensions: list[str]
    action_limits: dict[str, dict[str, float]]
    min_fps: float
