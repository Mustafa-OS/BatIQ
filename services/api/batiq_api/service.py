"""Session domain logic shared by routes and background jobs."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

from batiq_analysis import ANALYSIS_VERSION
from batiq_analysis.metrics.common import describe_withheld
from batiq_analysis.metrics.definitions import DEFINITIONS
from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from .feedback.service import FeedbackResult
from .models import AnalysisSession, Event, Feedback, Job, Metric, User
from .schemas import (
    AnalysisOut,
    FeedbackContent,
    FeedbackOut,
    JobOut,
    MediaLinks,
    Preferences,
    SessionError,
    SessionListItem,
    SessionOut,
    SessionSummaryMetric,
)
from .storage import LocalStorage

CONSENT_VERSION = "2026-11-01"
LOCAL_USER_ID = "local"
DISCLAIMER = (
    "BatIQ is a coaching aid, not a medical device. Values are approximate estimates from a single 2D video and "
    "cannot diagnose injury or predict an individual's injury risk. If you have pain or an injury concern, speak to "
    "a qualified clinician or sports physiotherapist."
)
EDITABLE_EVENTS = {"batting": ["downswing", "ffc", "impact"]}
# Curves the app still draws: the X-factor (from the picture, and the 3D model's check) and the
# hips and shoulders turning that it comes from.
SHOWN_SERIES = {"x_factor", "x_factor_check", "hip_turn", "shoulder_turn"}
# Moments that must stay in this order when corrected. The front foot can land before or after
# the top of the backlift, so it is only ordered against impact.
EVENT_ORDER_CHAINS = {"batting": [("downswing", "impact"), ("ffc", "impact")]}


# ----------------------------------------------------------------------------- users


def get_or_create_user(db: DB) -> User:
    u = db.get(User, LOCAL_USER_ID)
    if u is None:
        u = User(id=LOCAL_USER_ID, preferences=Preferences().model_dump())
        db.add(u)
        db.commit()
    return u


def prefs_of(user: User) -> Preferences:
    return Preferences(**{**Preferences().model_dump(), **(user.preferences or {})})


def has_consent(user: User) -> bool:
    return user.consent_version == CONSENT_VERSION and user.consent_at is not None


# ----------------------------------------------------------------------------- analysis persistence


def _finite(x: Any) -> Any:
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def persist_analysis(db: DB, storage: LocalStorage, s: AnalysisSession, result: dict[str, Any], pose_meta: dict[str, Any], revision: int) -> None:
    doc = dict(result)
    doc["revision"] = revision
    doc["pose_meta"] = pose_meta
    storage.write_json(s.id, "analysis.json", doc)

    for e in list(s.events):
        db.delete(e)
    for m in list(s.metrics):
        db.delete(m)
    db.flush()
    for e in result["events"]:
        w = e.get("window_ms")
        s.events.append(
            Event(
                type=e["type"], label=e["label"], status=e["status"], t_ms=_finite(e["t_ms"]),
                window_start_ms=w[0] if w else None, window_end_ms=w[1] if w else None,
                confidence=e["confidence"], source=e["source"], automatic_t_ms=e.get("automatic_t_ms"),
                automatic_confidence=e.get("automatic_confidence"), method=e.get("method"), reason=e.get("reason"),
                evidence=e.get("evidence") or {}, is_window=e.get("is_window", False),
            )
        )
    for m in result["metrics"]:
        s.metrics.append(
            Metric(
                key=m["key"], label=m["label"], value=_finite(m["value"]), unit=m["unit"], phase_or_window=m["phase_or_window"],
                confidence=m["confidence"], availability=m["availability"], method_version=m["method_version"], method=m.get("method"),
                display_value=m.get("display_value"), category=m.get("category"), unavailable_reason=m.get("unavailable_reason"),
                unavailable_title=m.get("unavailable_title"), unavailable_fix=m.get("unavailable_fix"),
                anchor_t_ms=m.get("anchor_t_ms"), details=m.get("details") or {}, confidence_factors=m.get("confidence_factors") or {},
                flags=m.get("flags") or [], limitations=m.get("limitations") or [],
            )
        )
    q = result["quality"]
    s.analysis_version = result["analysis_version"]
    s.quality_grade = q["grade"]
    s.quality_overall = q["overall"]
    s.view_label = q["view_label"]
    s.dominant_side = result["roles"].get("dominant_side")
    s.corrections_count = sum(1 for e in result["events"] if e["source"] == "user_corrected")
    s.analyzed_at = datetime.now(timezone.utc)
    s.error_code = s.error_message = s.error_fix = None


def persist_feedback(db: DB, s: AnalysisSession, fb: FeedbackResult, revision: int, status: str = "ready") -> Feedback:
    row = Feedback(
        session_id=s.id, status=status, provider=fb.provider, model=fb.model, prompt_version=fb.prompt_version,
        schema_version=fb.schema_version, analysis_revision=revision, content=fb.content.model_dump(mode="json"),
        fallback_reason=fb.fallback_reason, validation_notes=fb.validation_notes, latency_ms=fb.latency_ms,
    )
    db.add(row)
    return row


def load_analysis(storage: LocalStorage, s: AnalysisSession) -> dict[str, Any] | None:
    if not storage.exists(s.id, "analysis.json"):
        return None
    return storage.read_json(s.id, "analysis.json")


# ----------------------------------------------------------------------------- outputs


def latest_job(s: AnalysisSession) -> Job | None:
    return s.jobs[-1] if s.jobs else None


def media_links(storage: LocalStorage, s: AnalysisSession) -> MediaLinks:
    links = MediaLinks()
    if storage.exists(s.id, "proxy.mp4"):
        links.video_url, links.expires_at = storage.signed_url(s.id, "proxy.mp4")
    if storage.exists(s.id, "poster.jpg"):
        links.poster_url, _ = storage.signed_url(s.id, "poster.jpg")
    return links


def session_out(storage: LocalStorage, s: AnalysisSession) -> SessionOut:
    job = latest_job(s)
    err = SessionError(code=s.error_code, message=s.error_message or "", fix=s.error_fix) if s.error_code else None
    return SessionOut(
        id=s.id, action_type=s.action_type, status=s.status, created_at=s.created_at, updated_at=s.updated_at,
        analyzed_at=s.analyzed_at, source=s.source_info or {}, trim_start_ms=s.trim_start_ms, trim_end_ms=s.trim_end_ms,
        capture_metadata=s.capture_metadata or {}, analysis_version=s.analysis_version, quality_grade=s.quality_grade,
        view_label=s.view_label, corrections_count=s.corrections_count, original_retained=s.original_retained,
        job=JobOut.model_validate(job) if job else None, error=err, media=media_links(storage, s),
    )


def feedback_out(row: Feedback | None) -> FeedbackOut | None:
    if row is None:
        return None
    return FeedbackOut(
        status=row.status, provider=row.provider, model=row.model, prompt_version=row.prompt_version, schema_version=row.schema_version,
        created_at=row.created_at, content=FeedbackContent.model_validate(row.content) if row.content else None,
        fallback_reason=row.fallback_reason, is_ai_generated=row.provider != "deterministic",
    )


def latest_feedback(s: AnalysisSession) -> tuple[Feedback | None, bool]:
    """Newest ready feedback, and whether newer (AI) feedback is still being generated."""
    ready = [f for f in s.feedback if f.status == "ready"]
    newest_ready = max(ready, key=lambda f: (f.analysis_revision, f.created_at, f.id)) if ready else None
    pending = any(
        f.status == "pending" and (newest_ready is None or (f.analysis_revision, f.created_at) >= (newest_ready.analysis_revision, newest_ready.created_at))
        for f in s.feedback
    )
    return newest_ready, pending


def _with_headline(m: dict[str, Any]) -> dict[str, Any]:
    """Results saved before withheld values carried a headline get one from their reason."""
    if m.get("availability") != "unavailable" or m.get("unavailable_title"):
        return m
    title, fix = describe_withheld(m["key"], m.get("unavailable_reason") or "")
    return {**m, "unavailable_title": title, "unavailable_fix": fix}


def shown_metrics(metrics: list[Any], key=lambda m: m["key"]) -> list[Any]:
    """Only the measurements the app still shows: results saved by an older analysis can carry
    values that have since been dropped (analysis 2.1 kept just the X-factor readings)."""
    return [m for m in metrics if key(m) in DEFINITIONS]


def analysis_out(storage: LocalStorage, s: AnalysisSession, doc: dict[str, Any]) -> AnalysisOut:
    editable = set(EDITABLE_EVENTS.get(s.action_type, []))
    events = [{**e, "editable": e["type"] in editable} for e in doc["events"]]
    v = dict(doc["video"])
    v["orientation"] = "landscape" if v["width"] > v["height"] else ("portrait" if v["width"] < v["height"] else "square")
    row, pending = latest_feedback(s)
    fb = feedback_out(row)
    if fb is not None and pending:
        fb.status = "pending"
    return AnalysisOut(
        session_id=s.id, action_type=s.action_type, analysis_version=doc["analysis_version"], revision=doc.get("revision", 0),
        video=v, quality=doc["quality"], roles=doc["roles"], events=events, metrics=[_with_headline(m) for m in shown_metrics(doc["metrics"])], series=[x for x in doc.get("series", []) if x["key"] in SHOWN_SERIES],
        warnings=doc.get("warnings", []), feedback=fb, disclaimer=DISCLAIMER,
    )


def comparability(s: AnalysisSession) -> tuple[bool, list[str]]:
    notes = []
    if s.status != "complete":
        notes.append("Not analysed")
    # Any camera angle is accepted; a different view is worth knowing about but never blocks a comparison.
    if s.view_label == "end_on":
        notes.append("Filmed down the pitch")
    elif s.view_label == "oblique":
        notes.append("Filmed at an angle")
    elif s.view_label == "side_on":
        notes.append("Filmed square-on (no X-factor)")
    if s.quality_grade == "poor":
        notes.append("Poor capture quality")
    if s.analysis_version and s.analysis_version.split(".")[0] != ANALYSIS_VERSION.split(".")[0]:
        notes.append(f"Older analysis version {s.analysis_version}")
    blocking = [n for n in notes if not n.startswith("Filmed")]
    return (not blocking), notes


def list_item(storage: LocalStorage, s: AnalysisSession) -> SessionListItem:
    ok, notes = comparability(s)
    poster = storage.signed_url(s.id, "poster.jpg")[0] if storage.exists(s.id, "poster.jpg") else None
    return SessionListItem(
        id=s.id, action_type=s.action_type, status=s.status, created_at=s.created_at,
        analysis_version=s.analysis_version, quality_grade=s.quality_grade, quality_overall=s.quality_overall,
        view_label=s.view_label, corrections_count=s.corrections_count, error_code=s.error_code, comparable=ok,
        comparability_notes=notes, poster_url=poster,
        metrics=[SessionSummaryMetric(key=m.key, value=m.value, unit=m.unit, confidence=m.confidence, availability=m.availability) for m in shown_metrics(s.metrics, key=lambda m: m.key)],
    )


def metric_label(key: str) -> tuple[str, str]:
    d = DEFINITIONS.get(key)
    return (d.label, d.unit) if d else (key, "")


def delete_session(db: DB, storage: LocalStorage, s: AnalysisSession) -> int:
    n = storage.usage_bytes(s.id)
    storage.delete_session(s.id)
    db.delete(s)
    return n


def user_sessions(db: DB, user: User, action: str | None = None) -> list[AnalysisSession]:
    q = select(AnalysisSession).where(AnalysisSession.user_id == user.id)
    if action:
        q = q.where(AnalysisSession.action_type == action)
    return list(db.scalars(q.order_by(AnalysisSession.created_at.desc())))
