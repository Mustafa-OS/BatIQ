"""Feedback orchestration: provider selection, rate limiting, validation, fallback."""

from __future__ import annotations

import logging
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from batiq_analysis.metrics.definitions import DEFINITIONS

from .. import SCHEMA_VERSION
from ..config import Settings
from ..schemas import FeedbackContent, FeedbackDrill, Observation, PriorityCue
from . import deterministic
from .library import drills, drills_for
from .payload import allowed_numbers, build_payload
from .providers import ClaudeProvider, FeedbackProvider, GrokProvider, ProviderError
from .schema import PROMPT_VERSION, STANDARD_LIMITATION, FeedbackRejected, json_schema, validate

log = logging.getLogger("batiq.feedback")


@dataclass
class FeedbackResult:
    provider: str
    model: str | None
    content: FeedbackContent
    prompt_version: str = PROMPT_VERSION
    schema_version: str = SCHEMA_VERSION
    fallback_reason: str | None = None
    validation_notes: list[str] = field(default_factory=list)
    latency_ms: float | None = None

    @property
    def is_ai_generated(self) -> bool:
        return self.provider not in ("deterministic",)


class _RateLimiter:
    def __init__(self, per_minute: int) -> None:
        self.per_minute = per_minute
        self._calls: deque[float] = deque()
        self._lock = threading.Lock()

    def allow(self) -> bool:
        now = time.monotonic()
        with self._lock:
            while self._calls and now - self._calls[0] > 60:
                self._calls.popleft()
            if len(self._calls) >= self.per_minute:
                return False
            self._calls.append(now)
            return True


def make_provider(settings: Settings) -> FeedbackProvider | None:
    choice = settings.feedback_provider
    if choice == "deterministic":
        return None
    if choice in ("grok", "auto") and settings.xai_api_key:
        return GrokProvider(settings.xai_api_key, settings.xai_model, settings.xai_base_url, settings.feedback_timeout_s)
    if choice in ("claude", "auto") and settings.anthropic_api_key:
        return ClaudeProvider(settings.anthropic_api_key, settings.anthropic_model, settings.feedback_timeout_s)
    return None


class FeedbackService:
    def __init__(self, settings: Settings, provider: FeedbackProvider | None = None, use_default_provider: bool = True) -> None:
        self.provider = provider if provider is not None else (make_provider(settings) if use_default_provider else None)
        self._limiter = _RateLimiter(settings.feedback_max_calls_per_minute)

    @property
    def provider_name(self) -> str:
        return self.provider.name if self.provider else "deterministic"

    @property
    def model_name(self) -> str | None:
        return self.provider.model if self.provider else None

    def generate(self, analysis: dict[str, Any], prefs: dict[str, Any] | None = None, allow_ai: bool = True) -> FeedbackResult:
        # Coach only on the measurements the app still shows (older results carry more).
        analysis = {**analysis, "metrics": [m for m in analysis["metrics"] if m["key"] in DEFINITIONS]}
        base = deterministic.generate(analysis)
        if self.provider is None:
            return FeedbackResult("deterministic", None, base, fallback_reason="no_provider_configured")
        if not allow_ai:
            return FeedbackResult("deterministic", None, base, fallback_reason="ai_feedback_disabled_by_user")
        measured = [m["key"] for m in analysis["metrics"] if m["availability"] != "unavailable" and m["value"] is not None]
        if not measured:
            return FeedbackResult("deterministic", None, base, fallback_reason="nothing_measured")
        if not self._limiter.allow():
            return FeedbackResult("deterministic", None, base, fallback_reason="rate_limited")

        payload = build_payload(analysis, prefs)
        lib = drills_for(analysis["action_type"])
        schema = json_schema(measured, [d.id for d in lib])
        t0 = time.perf_counter()
        try:
            raw = self.provider.generate(payload, schema)
            fb, notes = validate(raw, metric_keys=set(measured), drill_ids={d.id for d in lib}, allowed_numbers=allowed_numbers(payload))
        except ProviderError as e:
            log.warning("feedback provider failed: %s", e.code)
            return FeedbackResult("deterministic", None, base, fallback_reason=e.code, latency_ms=_ms(t0))
        except FeedbackRejected as e:
            log.warning("feedback rejected: %s %s", e.reason, e.notes)
            return FeedbackResult("deterministic", None, base, fallback_reason=e.reason, validation_notes=e.notes, latency_ms=_ms(t0))
        except Exception as e:  # never lose a session because of feedback
            log.exception("feedback generation crashed")
            return FeedbackResult("deterministic", None, base, fallback_reason=f"error:{type(e).__name__}", latency_ms=_ms(t0))

        all_drills = drills()
        content = FeedbackContent(
            summary=fb.summary,
            observations=[Observation(metric_key=o.metric_key, text=o.text, evidence=o.evidence) for o in fb.observations],
            priority_cues=[PriorityCue(cue=c.cue, why=c.why, metric_keys=c.metric_keys) for c in fb.priority_cues],
            drills=[FeedbackDrill(drill=all_drills[d.drill_id], linked_metric_key=d.linked_metric_key or None, reason=d.reason) for d in fb.drills],
            limitations=list(dict.fromkeys(fb.limitations + [STANDARD_LIMITATION])),
            when_to_seek_help=fb.when_to_seek_help or base.when_to_seek_help,
        )
        return FeedbackResult(self.provider.name, self.provider.model, content, validation_notes=notes, latency_ms=_ms(t0))


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000, 1)
