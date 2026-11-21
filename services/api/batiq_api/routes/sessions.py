from __future__ import annotations

import os
from typing import Annotated, Literal

from batiq_analysis.errors import AnalysisError
from batiq_analysis.pipeline import ACTION_LIMITS, MIN_FPS, run_analysis_stage
from batiq_analysis.video import SUPPORTED_EXTENSIONS, probe
from fastapi import APIRouter, Depends, File, Form, Header, Query, Response, UploadFile, status
from sqlalchemy.orm import Session as DB

from ..config import Settings
from ..db import get_db
from ..deps import current_user, owned_session, runner_dep, settings_dep, storage_dep
from ..errors import APIError
from ..jobs import JobRunner, analysis_prefs, enqueue, load_pose_stage
from ..models import AnalysisSession, User
from ..schemas import (
    AnalysisOut,
    AnalyzeRequest,
    ErrorResponse,
    EventsPatch,
    SessionList,
    SessionOut,
    TrendOut,
    TrendPoint,
)
from ..service import (
    EDITABLE_EVENTS,
    EVENT_ORDER_CHAINS,
    analysis_out,
    comparability,
    delete_session,
    has_consent,
    list_item,
    load_analysis,
    metric_label,
    persist_analysis,
    persist_feedback,
    prefs_of,
    session_out,
    user_sessions,
)
from ..storage import LocalStorage, UploadTooLarge

router = APIRouter(prefix="/api/v1", tags=["sessions"])
ERRORS = {400: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}, 413: {"model": ErrorResponse}, 415: {"model": ErrorResponse}, 422: {"model": ErrorResponse}}
Action = Literal["batting"]


def _check_trim(s: AnalysisSession, action: str, start: float | None, end: float | None) -> None:
    src = s.source_info or {}
    dur = float(src.get("duration_ms") or 0)
    a = start or 0.0
    b = end if end is not None else dur
    if b <= a or (dur and (a >= dur or b > dur + 50)):
        raise APIError("INVALID_TRIM", start_ms=start, end_ms=end, duration_ms=dur)
    sel = b - a
    lo, hi, _, _ = ACTION_LIMITS[action]
    if sel > hi:
        raise APIError("VIDEO_TOO_LONG", f"The selected section is {sel / 1000:.1f} s; trim it to at most {hi / 1000:.0f} s around one shot.", selected_ms=sel, max_ms=hi)
    if sel < lo:
        raise APIError("VIDEO_TOO_SHORT", f"The selected section is {sel / 1000:.1f} s; at least {lo / 1000:.1f} s is needed for {action}.", selected_ms=sel, min_ms=lo)
    fps = float(src.get("fps") or 0)
    if fps and fps < MIN_FPS:
        raise APIError("LOW_FRAME_RATE", fps=fps)


def _start_analysis(db: DB, runner: JobRunner, user: User, s: AnalysisSession, req: AnalyzeRequest) -> None:
    if s.status in ("queued", "processing"):
        raise APIError("SESSION_BUSY")
    action = req.action_type or s.action_type
    start = req.trim_start_ms if req.trim_start_ms is not None else s.trim_start_ms
    end = req.trim_end_ms if req.trim_end_ms is not None else s.trim_end_ms
    _check_trim(s, action, start, end)
    trim_changed = (start, end) != (s.trim_start_ms, s.trim_end_ms) or s.status == "uploaded"
    if trim_changed and not runner.storage.exists(s.id, f"source.{s.source_format}") and s.status != "uploaded":
        raise APIError("ORIGINAL_NOT_RETAINED")
    prefs = prefs_of(user)
    s.action_type = action
    s.trim_start_ms, s.trim_end_ms = start, end
    s.analysis_preferences = {
        "batting_hand": req.batting_hand or prefs.batting_hand,
        "height_cm": req.height_cm or prefs.height_cm,
    }
    if req.capture_metadata is not None:
        s.capture_metadata = {k: v for k, v in req.capture_metadata.items() if k in ("camera_position", "slow_motion", "device_fps", "note")}
    enqueue(db, runner, s, "analyze")


@router.post("/sessions", response_model=SessionOut, status_code=status.HTTP_201_CREATED, responses=ERRORS, summary="Upload a clip and create a session")
def create_session(
    response: Response,
    file: Annotated[UploadFile, File(description="Video of one shot (mp4, mov, m4v, webm, mkv)")],
    action_type: Annotated[Action, Form()],
    trim_start_ms: Annotated[float | None, Form(ge=0)] = None,
    trim_end_ms: Annotated[float | None, Form(gt=0)] = None,
    auto_analyze: Annotated[bool, Form()] = True,
    camera_position: Annotated[str | None, Form(max_length=32)] = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key", max_length=80)] = None,
    db: DB = Depends(get_db),
    user: User = Depends(current_user),
    storage: LocalStorage = Depends(storage_dep),
    runner: JobRunner = Depends(runner_dep),
    settings: Settings = Depends(settings_dep),
) -> SessionOut:
    if not has_consent(user):
        raise APIError("CONSENT_REQUIRED")
    if idempotency_key:
        prior = db.query(AnalysisSession).filter_by(user_id=user.id, idempotency_key=idempotency_key).one_or_none()
        if prior is not None:
            if prior.action_type != action_type:
                raise APIError("IDEMPOTENCY_CONFLICT")
            response.status_code = status.HTTP_200_OK
            return session_out(storage, prior)

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise APIError("UNSUPPORTED_FORMAT", extension=ext or None, supported=sorted(SUPPORTED_EXTENSIONS))
    s = AnalysisSession(user_id=user.id, action_type=action_type, status="uploaded", idempotency_key=idempotency_key, source_format=ext.lstrip("."))
    db.add(s)
    db.flush()
    try:
        path, n = storage.write_upload(s.id, file.file, ext.lstrip("."), settings.max_upload_mb * 1024 * 1024)
        if n == 0:
            raise AnalysisError("EMPTY_FILE")
        info = probe(str(path))
        if info.duration_ms > settings.max_source_duration_s * 1000:
            raise APIError(
                "VIDEO_TOO_LONG",
                f"The file is {info.duration_ms / 1000:.0f} s long; uploads are limited to {settings.max_source_duration_s:.0f} s. Trim it on your phone first.",
                duration_ms=info.duration_ms,
            )
    except UploadTooLarge:
        db.rollback()
        storage.delete_session(s.id)
        raise APIError("FILE_TOO_LARGE", f"The file is larger than {settings.max_upload_mb} MB.", max_mb=settings.max_upload_mb) from None
    except (AnalysisError, APIError):
        db.rollback()
        storage.delete_session(s.id)
        raise
    s.source_bytes = n
    s.source_info = {"width": info.width, "height": info.height, "fps": round(info.fps, 3), "duration_ms": round(info.duration_ms, 1),
                     "frame_count": info.frame_count, "rotation": info.rotation, "codec": info.codec, "orientation": info.orientation}
    s.original_retained = True
    if camera_position:
        s.capture_metadata = {"camera_position": camera_position}
    db.commit()
    if auto_analyze:
        try:
            _start_analysis(db, runner, user, s, AnalyzeRequest(trim_start_ms=trim_start_ms, trim_end_ms=trim_end_ms))
        except APIError:
            # keep the uploaded session (recoverable): the client can fix the trim and call /analyze
            s.trim_start_ms, s.trim_end_ms = trim_start_ms, trim_end_ms
            db.commit()
            raise
    else:
        s.trim_start_ms, s.trim_end_ms = trim_start_ms, trim_end_ms
        db.commit()
    db.refresh(s)
    return session_out(storage, s)


@router.post("/sessions/{session_id}/analyze", response_model=SessionOut, status_code=status.HTTP_202_ACCEPTED, responses=ERRORS, summary="Start (or re-run) analysis")
def analyze(
    req: AnalyzeRequest,
    s: AnalysisSession = Depends(owned_session),
    db: DB = Depends(get_db),
    user: User = Depends(current_user),
    storage: LocalStorage = Depends(storage_dep),
    runner: JobRunner = Depends(runner_dep),
) -> SessionOut:
    _start_analysis(db, runner, user, s, req)
    db.refresh(s)
    return session_out(storage, s)


@router.post("/sessions/{session_id}/cancel", response_model=SessionOut, responses=ERRORS, summary="Cancel a queued or running analysis")
def cancel(s: AnalysisSession = Depends(owned_session), db: DB = Depends(get_db), storage: LocalStorage = Depends(storage_dep), runner: JobRunner = Depends(runner_dep)) -> SessionOut:
    for j in s.jobs:
        if j.status in ("queued", "running"):
            runner.cancel(j.id)
            if j.status == "queued":
                j.status = "cancelled"
                if j.kind == "analyze":
                    s.status, s.error_code, s.error_message = "failed", "CANCELLED", "Processing was cancelled."
    db.commit()
    db.refresh(s)
    return session_out(storage, s)


@router.get("/sessions/{session_id}", response_model=SessionOut, responses=ERRORS, summary="Session status and summary")
def get_session(s: AnalysisSession = Depends(owned_session), storage: LocalStorage = Depends(storage_dep)) -> SessionOut:
    return session_out(storage, s)


@router.get("/sessions/{session_id}/analysis", response_model=AnalysisOut, responses=ERRORS, summary="Phases, metrics, warnings and feedback")
def get_analysis(s: AnalysisSession = Depends(owned_session), storage: LocalStorage = Depends(storage_dep)) -> AnalysisOut:
    doc = load_analysis(storage, s) if s.status == "complete" else None
    if doc is None:
        raise APIError("SESSION_NOT_READY", status_value=s.status)
    return analysis_out(storage, s, doc)


@router.get(
    "/sessions/{session_id}/landmarks",
    responses={**ERRORS, 200: {"content": {"application/json": {}}, "description": "Gzip-compressed landmark series (format batiq.landmarks.v1)"}},
    summary="Compressed per-frame landmarks for the overlay",
)
def get_landmarks(s: AnalysisSession = Depends(owned_session), storage: LocalStorage = Depends(storage_dep)) -> Response:
    if not storage.exists(s.id, "landmarks.json.gz"):
        raise APIError("SESSION_NOT_READY")
    data = storage.path(s.id, "landmarks.json.gz").read_bytes()
    return Response(data, media_type="application/json", headers={"Content-Encoding": "gzip", "Cache-Control": "private, max-age=300", "Vary": "Accept-Encoding"})


@router.patch("/sessions/{session_id}/events", response_model=AnalysisOut, responses=ERRORS, summary="Correct phase events and recompute metrics")
def patch_events(
    body: EventsPatch,
    s: AnalysisSession = Depends(owned_session),
    db: DB = Depends(get_db),
    user: User = Depends(current_user),
    storage: LocalStorage = Depends(storage_dep),
    runner: JobRunner = Depends(runner_dep),
) -> AnalysisOut:
    doc = load_analysis(storage, s) if s.status == "complete" else None
    if doc is None:
        raise APIError("SESSION_NOT_READY")
    editable = EDITABLE_EVENTS[s.action_type]
    overrides: dict[str, float] = {e["type"]: e["t_ms"] for e in doc["events"] if e["source"] == "user_corrected" and e["t_ms"] is not None}
    duration = float(doc["video"]["duration_ms"])
    for c in body.corrections:
        if c.type not in editable:
            raise APIError("EVENT_NOT_EDITABLE", f"'{c.type}' cannot be corrected; editable events are {', '.join(editable)}.", event=c.type)
        if c.reset:
            overrides.pop(c.type, None)
            continue
        if c.t_ms is None or not (0 <= c.t_ms <= duration):
            raise APIError("EVENT_OUT_OF_RANGE", event=c.type, t_ms=c.t_ms, duration_ms=duration)
        overrides[c.type] = float(c.t_ms)
    # order check over the effective times
    current = {e["type"]: (overrides.get(e["type"], e["automatic_t_ms"] if e["source"] == "user_corrected" else e["t_ms"])) for e in doc["events"]}
    for chain in EVENT_ORDER_CHAINS[s.action_type]:
        seq = [current.get(k) for k in chain]
        known = [t for t in seq if t is not None]
        if any(b <= a for a, b in zip(known, known[1:])):
            raise APIError("EVENT_ORDER", order=list(chain), times=dict(zip(chain, seq)))

    pose = load_pose_stage(storage, s.id, doc)
    result = run_analysis_stage(pose, s.action_type, analysis_prefs(s), event_overrides=overrides or None).to_dict()
    revision = int(doc.get("revision", 0)) + 1
    persist_analysis(db, storage, s, result, doc.get("pose_meta", {}), revision=revision)
    prefs = prefs_of(user)
    fb = runner.feedback.generate(result, prefs.model_dump(), allow_ai=False)  # instant deterministic copy
    persist_feedback(db, s, fb, revision=revision)
    db.commit()
    if runner.feedback.provider is not None and prefs.ai_feedback:
        enqueue(db, runner, s, "feedback", revision=revision)
    db.refresh(s)
    return analysis_out(storage, s, load_analysis(storage, s))


@router.post("/sessions/{session_id}/feedback", response_model=SessionOut, status_code=status.HTTP_202_ACCEPTED, responses=ERRORS, summary="Regenerate coaching feedback")
def regenerate_feedback(s: AnalysisSession = Depends(owned_session), db: DB = Depends(get_db), storage: LocalStorage = Depends(storage_dep), runner: JobRunner = Depends(runner_dep)) -> SessionOut:
    doc = load_analysis(storage, s) if s.status == "complete" else None
    if doc is None:
        raise APIError("SESSION_NOT_READY")
    if any(j.status in ("queued", "running") for j in s.jobs):
        raise APIError("SESSION_BUSY")
    enqueue(db, runner, s, "feedback", revision=int(doc.get("revision", 0)))
    db.refresh(s)
    return session_out(storage, s)


@router.get("/sessions", response_model=SessionList, summary="Session history")
def list_sessions(
    type: Annotated[Action | None, Query(description="Filter by action type")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    db: DB = Depends(get_db),
    user: User = Depends(current_user),
    storage: LocalStorage = Depends(storage_dep),
) -> SessionList:
    rows = user_sessions(db, user, type)
    return SessionList(items=[list_item(storage, s) for s in rows[offset : offset + limit]], total=len(rows))


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT, responses=ERRORS, summary="Delete a session and all its artifacts")
def delete(s: AnalysisSession = Depends(owned_session), db: DB = Depends(get_db), storage: LocalStorage = Depends(storage_dep), runner: JobRunner = Depends(runner_dep)) -> Response:
    for j in s.jobs:
        if j.status in ("queued", "running"):
            runner.cancel(j.id)
    delete_session(db, storage, s)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/trends", response_model=TrendOut, summary="Metric trend across comparable sessions")
def trends(
    type: Annotated[Action, Query()],
    metric: Annotated[str, Query(max_length=64)],
    db: DB = Depends(get_db),
    user: User = Depends(current_user),
) -> TrendOut:
    label, unit = metric_label(metric)
    pts = []
    for s in reversed(user_sessions(db, user, type)):
        if s.status != "complete":
            continue
        m = next((m for m in s.metrics if m.key == metric), None)
        if m is None:
            continue
        ok, _ = comparability(s)
        pts.append(TrendPoint(session_id=s.id, created_at=s.created_at, value=m.value, confidence=m.confidence, availability=m.availability,
                              comparable=ok and m.availability != "unavailable", quality_grade=s.quality_grade, analysis_version=s.analysis_version))
    n = sum(p.comparable for p in pts)
    note = (
        "Only complete sessions with at least fair capture quality and the same analysis version are treated as comparable. Any camera angle counts; sessions filmed from the same spot compare best. "
        "Low-confidence values are shown but should be read as rough estimates."
    )
    return TrendOut(metric_key=metric, label=label, unit=unit, points=pts, comparable_count=n, note=note)
