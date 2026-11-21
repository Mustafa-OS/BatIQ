"""Background analysis jobs.

A small in-process worker pool (``ThreadPoolExecutor``) keeps the API
responsive while clips are processed. Job state lives in the database, so a
restart re-queues interrupted work (``resume_pending``). The pose stage is
injectable so tests can run the full pipeline without video decoding.
"""

from __future__ import annotations

import logging
import threading
import time
import traceback
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

import numpy as np
from batiq_analysis.errors import AnalysisError
from batiq_analysis.pipeline import AnalysisPreferences, PoseStageResult, landmarks_payload, run_analysis_stage, run_pose_stage
from batiq_analysis.types import PoseSeries, VideoInfo
from batiq_analysis.video import NormalizeOptions, extract_frame, normalize, probe
from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from .config import Settings
from .db import session_factory
from .feedback import FeedbackService
from .models import AnalysisSession, Feedback, Job
from .service import get_or_create_user, persist_analysis, persist_feedback, prefs_of
from .storage import LocalStorage

log = logging.getLogger("batiq.jobs")

PoseStageFn = Callable[[str, str, Callable[[str, float], None]], PoseStageResult]
STAGE_SPAN = {
    "preparing": (0.0, 0.08),
    "pose_tracking": (0.08, 0.82),
    "phase_detection": (0.82, 0.88),
    "metric_calculation": (0.88, 0.92),
    "feedback": (0.92, 1.0),
}
MAX_RETRIES = 2


class Cancelled(Exception):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def default_pose_stage(settings: Settings) -> PoseStageFn:
    def run(video_path: str, action: str, progress: Callable[[str, float], None]) -> PoseStageResult:
        from batiq_analysis.pose import create_estimator

        est = create_estimator(variant=settings.pose_variant)
        try:
            return run_pose_stage(
                video_path,
                action,
                progress=progress,
                estimator=est,
                max_fps=settings.max_analysis_fps,
                zoom_estimator=lambda: create_estimator(variant=settings.pose_variant, zoom=True),
            )
        finally:
            est.close()

    return run


def save_pose(storage: LocalStorage, sid: str, series: PoseSeries) -> None:
    p = storage.path(sid, "pose.npz")
    tmp = p.with_name("pose.part.npz")
    np.savez_compressed(tmp, **series.to_npz_dict())
    tmp.replace(p)
    storage.write_json(sid, "landmarks.json.gz", landmarks_payload(series), gz=True)


def load_pose_stage(storage: LocalStorage, sid: str, doc: dict[str, Any]) -> PoseStageResult:
    with np.load(storage.path(sid, "pose.npz"), allow_pickle=False) as data:
        series = PoseSeries.from_npz(data)
    v = doc["video"]
    info = VideoInfo(**{k: v[k] for k in ("width", "height", "fps", "duration_ms", "frame_count", "codec", "rotation") if k in v})
    meta = doc.get("pose_meta", {})
    return PoseStageResult(series=series, video=info, selection_confidence=float(meta.get("selection_confidence", 1.0)),
                           competing_tracks=int(meta.get("competing_tracks", 0)), timings_ms=meta.get("timings_ms", {}),
                           athlete_height=float(meta.get("athlete_height", 1.0)), zoomed=bool(meta.get("zoomed", False)))


def analysis_prefs(s: AnalysisSession) -> AnalysisPreferences:
    p = s.analysis_preferences or {}
    return AnalysisPreferences(batting_hand=p.get("batting_hand"), height_cm=p.get("height_cm"))


class JobRunner:
    def __init__(
        self,
        settings: Settings,
        storage: LocalStorage,
        feedback: FeedbackService,
        pose_stage: PoseStageFn | None = None,
        inline: bool = False,
    ) -> None:
        self.settings = settings
        self.storage = storage
        self.feedback = feedback
        self.pose_stage = pose_stage or default_pose_stage(settings)
        self.inline = inline
        self._pool = None if inline else ThreadPoolExecutor(max_workers=max(1, settings.worker_threads), thread_name_prefix="batiq-job")
        self._cancel: set[str] = set()
        self._lock = threading.Lock()

    # -- lifecycle ----------------------------------------------------------------------
    def shutdown(self) -> None:
        if self._pool:
            self._pool.shutdown(wait=False, cancel_futures=True)

    def submit(self, job_id: str) -> None:
        if self.inline:
            self._run(job_id)
        else:
            assert self._pool is not None
            self._pool.submit(self._run, job_id)

    def cancel(self, job_id: str) -> None:
        with self._lock:
            self._cancel.add(job_id)

    def resume_pending(self) -> int:
        """Re-queue jobs interrupted by a restart (bounded retries)."""
        db = session_factory()()
        n = 0
        try:
            for job in db.scalars(select(Job).where(Job.status.in_(["queued", "running"]))):
                if job.status == "running":
                    job.retry_count += 1
                    if job.retry_count > MAX_RETRIES:
                        self._fail(db, job, "ANALYSIS_FAILED", "Processing was interrupted repeatedly.")
                        continue
                    job.status, job.stage = "queued", "queued"
                n += 1
                db.commit()
                self.submit(job.id)
        finally:
            db.close()
        return n

    # -- execution ----------------------------------------------------------------------
    def _progress_fn(self, db: DB, job: Job) -> Callable[[str, float], None]:
        last = {"t": 0.0, "p": -1.0}

        def progress(stage: str, frac: float) -> None:
            if job.id in self._cancel:
                raise Cancelled()
            lo, hi = STAGE_SPAN.get(stage, (job.progress, job.progress))
            p = round(lo + (hi - lo) * max(0.0, min(1.0, frac)), 3)
            now = time.monotonic()
            if stage != job.stage or p - last["p"] >= 0.02 or now - last["t"] > 0.5:
                job.stage, job.progress = stage, max(job.progress, p)
                db.commit()
                last.update(t=now, p=p)

        return progress

    def _run(self, job_id: str) -> None:
        db = session_factory()()
        try:
            job = db.get(Job, job_id)
            if job is None or job.status not in ("queued",):
                return
            s = job.session
            job.status, job.started_at = "running", _now()
            if job.kind == "analyze":
                s.status = "processing"
            db.commit()
            progress = self._progress_fn(db, job)
            try:
                if job.kind == "analyze":
                    self._analyze(db, job, s, progress)
                else:
                    self._feedback(db, job, s, progress)
            except Cancelled:
                job.status, job.finished_at = "cancelled", _now()
                if job.kind == "analyze":
                    s.status, s.error_code, s.error_message, s.error_fix = "failed", "CANCELLED", "Processing was cancelled.", "Start the analysis again when ready."
                db.commit()
            except AnalysisError as e:
                d = e.to_dict()
                self._fail(db, job, d["code"], d["message"], d.get("fix"))
            except Exception:
                log.error("job %s crashed:\n%s", job_id, traceback.format_exc())
                self._fail(db, job, "ANALYSIS_FAILED", None)
        finally:
            with self._lock:
                self._cancel.discard(job_id)
            db.close()

    def _fail(self, db: DB, job: Job, code: str, message: str | None, fix: str | None = None) -> None:
        from batiq_analysis.errors import ERROR_CATALOG

        cat_msg, cat_fix = ERROR_CATALOG.get(code, ERROR_CATALOG["ANALYSIS_FAILED"])
        job.status, job.finished_at = "failed", _now()
        job.error_code, job.error_message = code, message or cat_msg
        s = job.session
        if job.kind == "analyze":
            s.status = "failed"
            s.error_code, s.error_message, s.error_fix = code, message or cat_msg, fix or cat_fix
        else:
            for f in s.feedback:
                if f.status == "pending":
                    f.status = "failed"
        db.commit()

    def _analyze(self, db: DB, job: Job, s: AnalysisSession, progress: Callable[[str, float], None]) -> None:
        t0 = time.perf_counter()
        progress("preparing", 0.0)
        sid = s.id
        src = self.storage.path(sid, f"source.{s.source_format}") if s.source_format else None
        proxy = self.storage.path(sid, "proxy.mp4")
        if src is not None and src.exists():
            info = normalize(str(src), str(proxy), NormalizeOptions(trim_start_ms=s.trim_start_ms, trim_end_ms=s.trim_end_ms))
            s.proxy_info = {"width": info.width, "height": info.height, "fps": info.fps, "duration_ms": info.duration_ms, "frame_count": info.frame_count}
            poster = self.storage.path(sid, "poster.jpg")
            extract_frame(str(proxy), min(info.duration_ms * 0.4, max(0.0, info.duration_ms - 50)), str(poster))
        elif not proxy.exists():
            raise AnalysisError("ANALYSIS_FAILED", "The uploaded clip is no longer available.")
        progress("preparing", 1.0)
        timings: dict[str, Any] = {"prepare_ms": round((time.perf_counter() - t0) * 1000, 1)}

        pose = self.pose_stage(str(proxy), s.action_type, progress)
        save_pose(self.storage, sid, pose.series)
        progress("phase_detection", 0.0)
        result = run_analysis_stage(pose, s.action_type, analysis_prefs(s), progress=progress)
        doc = result.to_dict()
        pose_meta = {**pose.meta(), "timings_ms": {**pose.timings_ms}}
        persist_analysis(db, self.storage, s, doc, pose_meta, revision=0)
        timings.update(pose.timings_ms, analysis_ms=doc.get("timings_ms", {}).get("analysis_ms"))
        db.commit()

        progress("feedback", 0.0)
        user = get_or_create_user(db)
        prefs = prefs_of(user)
        fb = self.feedback.generate(doc, prefs.model_dump(), allow_ai=prefs.ai_feedback)
        persist_feedback(db, s, fb, revision=0)

        if not prefs.keep_original and src is not None and src.exists():
            src.unlink(missing_ok=True)
            s.original_retained = False
        s.status = "complete"
        job.status, job.stage, job.progress, job.finished_at = "succeeded", "done", 1.0, _now()
        timings["total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        job.timings_ms = timings
        db.commit()

    def _feedback(self, db: DB, job: Job, s: AnalysisSession, progress: Callable[[str, float], None]) -> None:
        from .service import load_analysis

        progress("feedback", 0.1)
        doc = load_analysis(self.storage, s)
        if doc is None:
            raise AnalysisError("ANALYSIS_FAILED", "No analysis to explain.")
        user = get_or_create_user(db)
        prefs = prefs_of(user)
        fb = self.feedback.generate(doc, prefs.model_dump(), allow_ai=prefs.ai_feedback)
        rev = int(doc.get("revision", 0))
        for f in s.feedback:
            if f.status == "pending":
                db.delete(f)
        persist_feedback(db, s, fb, revision=rev)
        job.status, job.stage, job.progress, job.finished_at = "succeeded", "done", 1.0, _now()
        db.commit()


def enqueue(db: DB, runner: JobRunner, s: AnalysisSession, kind: str = "analyze", revision: int = 0) -> Job:
    job = Job(session_id=s.id, kind=kind, status="queued", stage="queued", progress=0.0)
    db.add(job)
    if kind == "analyze":
        s.status = "queued"
        s.error_code = s.error_message = s.error_fix = None
    else:
        db.add(Feedback(session_id=s.id, status="pending", provider=runner.feedback.provider_name, model=runner.feedback.model_name,
                        prompt_version="pending", schema_version="pending", analysis_revision=revision, content={}))
    db.commit()
    runner.submit(job.id)
    db.refresh(s)
    return job
