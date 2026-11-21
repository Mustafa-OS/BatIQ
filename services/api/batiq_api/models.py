"""Relational model (SQLAlchemy 2.0).

Large per-frame data (pose landmarks, time series) lives in versioned
artifacts in object storage, referenced by session; the database keeps the
queryable summary: sessions, jobs, events, metrics and feedback.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.types import TypeDecorator
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _uuid() -> str:
    return uuid.uuid4().hex


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    """Timezone-aware UTC timestamps on every backend (SQLite drops tzinfo)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def process_result_value(self, value, dialect):
        if value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    preferences: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    consent_version: Mapped[str | None] = mapped_column(String(32))
    consent_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    sessions: Mapped[list[AnalysisSession]] = relationship(back_populates="user", cascade="all, delete-orphan", passive_deletes=True)


class AnalysisSession(Base):
    __tablename__ = "sessions"
    __table_args__ = (UniqueConstraint("user_id", "idempotency_key", name="uq_session_idempotency"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    action_type: Mapped[str] = mapped_column(String(16), index=True)
    status: Mapped[str] = mapped_column(String(16), default="uploaded", index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(80))
    # Legacy column from the removed synthetic demo; kept so existing databases still insert cleanly.
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)
    analyzed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    # media (minimal metadata: no original filename, no GPS — the proxy strips metadata)
    source_format: Mapped[str | None] = mapped_column(String(16))
    source_bytes: Mapped[int | None] = mapped_column(Integer)
    source_info: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    proxy_info: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    original_retained: Mapped[bool] = mapped_column(Boolean, default=True)
    retention_state: Mapped[str] = mapped_column(String(24), default="active")

    # analysis request
    capture_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    trim_start_ms: Mapped[float | None] = mapped_column(Float)
    trim_end_ms: Mapped[float | None] = mapped_column(Float)
    analysis_preferences: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    # analysis summary (denormalised for history lists)
    analysis_version: Mapped[str | None] = mapped_column(String(16))
    quality_grade: Mapped[str | None] = mapped_column(String(8))
    quality_overall: Mapped[float | None] = mapped_column(Float)
    view_label: Mapped[str | None] = mapped_column(String(16))
    dominant_side: Mapped[str | None] = mapped_column(String(8))
    error_code: Mapped[str | None] = mapped_column(String(40))
    error_message: Mapped[str | None] = mapped_column(Text)
    error_fix: Mapped[str | None] = mapped_column(Text)
    corrections_count: Mapped[int] = mapped_column(Integer, default=0)

    user: Mapped[User] = relationship(back_populates="sessions")
    jobs: Mapped[list[Job]] = relationship(back_populates="session", cascade="all, delete-orphan", passive_deletes=True, order_by="Job.created_at")
    events: Mapped[list[Event]] = relationship(back_populates="session", cascade="all, delete-orphan", passive_deletes=True)
    metrics: Mapped[list[Metric]] = relationship(back_populates="session", cascade="all, delete-orphan", passive_deletes=True)
    feedback: Mapped[list[Feedback]] = relationship(back_populates="session", cascade="all, delete-orphan", passive_deletes=True, order_by="Feedback.created_at")


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(16), default="analyze")  # analyze | feedback
    status: Mapped[str] = mapped_column(String(16), default="queued", index=True)  # queued|running|succeeded|failed|cancelled
    stage: Mapped[str] = mapped_column(String(32), default="queued")
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    error_code: Mapped[str | None] = mapped_column(String(40))
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    timings_ms: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    session: Mapped[AnalysisSession] = relationship(back_populates="jobs")


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(24))
    label: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16))
    t_ms: Mapped[float | None] = mapped_column(Float)
    window_start_ms: Mapped[float | None] = mapped_column(Float)
    window_end_ms: Mapped[float | None] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    source: Mapped[str] = mapped_column(String(16), default="automatic")
    automatic_t_ms: Mapped[float | None] = mapped_column(Float)
    automatic_confidence: Mapped[float | None] = mapped_column(Float)
    method: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    is_window: Mapped[bool] = mapped_column(Boolean, default=False)
    session: Mapped[AnalysisSession] = relationship(back_populates="events")


class Metric(Base):
    __tablename__ = "metrics"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"), index=True)
    key: Mapped[str] = mapped_column(String(48), index=True)
    label: Mapped[str] = mapped_column(String(96))
    value: Mapped[float | None] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(16))
    phase_or_window: Mapped[str] = mapped_column(String(96))
    confidence: Mapped[float] = mapped_column(Float)
    availability: Mapped[str] = mapped_column(String(16))
    method_version: Mapped[str] = mapped_column(String(32))
    method: Mapped[str | None] = mapped_column(String(32))
    display_value: Mapped[str | None] = mapped_column(String(64))
    category: Mapped[str | None] = mapped_column(String(64))
    unavailable_reason: Mapped[str | None] = mapped_column(Text)
    unavailable_title: Mapped[str | None] = mapped_column(String(96))
    unavailable_fix: Mapped[str | None] = mapped_column(Text)
    anchor_t_ms: Mapped[float | None] = mapped_column(Float)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    confidence_factors: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    flags: Mapped[list[Any]] = mapped_column(JSON, default=list)
    limitations: Mapped[list[Any]] = mapped_column(JSON, default=list)
    session: Mapped[AnalysisSession] = relationship(back_populates="metrics")


class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    status: Mapped[str] = mapped_column(String(16), default="ready")  # ready | pending | failed
    provider: Mapped[str] = mapped_column(String(24))
    model: Mapped[str | None] = mapped_column(String(64))
    prompt_version: Mapped[str] = mapped_column(String(24))
    schema_version: Mapped[str] = mapped_column(String(24))
    analysis_revision: Mapped[int] = mapped_column(Integer, default=0)
    content: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    fallback_reason: Mapped[str | None] = mapped_column(Text)
    validation_notes: Mapped[list[Any]] = mapped_column(JSON, default=list)
    latency_ms: Mapped[float | None] = mapped_column(Float)
    session: Mapped[AnalysisSession] = relationship(back_populates="feedback")
