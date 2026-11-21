from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DB

from ..db import get_db
from ..deps import current_user, runner_dep, storage_dep
from ..errors import APIError
from ..jobs import JobRunner
from ..models import User
from ..schemas import ConsentRequest, DataDeletionResult, ErrorResponse, Preferences, PreferencesPatch, UserOut
from ..service import CONSENT_VERSION, delete_session, has_consent, prefs_of, user_sessions
from ..storage import LocalStorage

router = APIRouter(prefix="/api/v1/users/me", tags=["profile"])


def _out(db: DB, user: User, storage: LocalStorage) -> UserOut:
    sessions = user_sessions(db, user)
    return UserOut(
        id=user.id, created_at=user.created_at, preferences=prefs_of(user), consent_version=user.consent_version,
        consent_at=user.consent_at, current_consent_version=CONSENT_VERSION, consent_required=not has_consent(user),
        session_count=len(sessions), storage_bytes=sum(storage.usage_bytes(s.id) for s in sessions),
    )


@router.get("", response_model=UserOut, summary="Profile, preferences and consent state")
def me(db: DB = Depends(get_db), user: User = Depends(current_user), storage: LocalStorage = Depends(storage_dep)) -> UserOut:
    return _out(db, user, storage)


@router.patch("/preferences", response_model=UserOut, summary="Update preferences")
def update_preferences(patch: PreferencesPatch, db: DB = Depends(get_db), user: User = Depends(current_user), storage: LocalStorage = Depends(storage_dep)) -> UserOut:
    cur = prefs_of(user).model_dump()
    cur.update(patch.model_dump(exclude_unset=True))
    user.preferences = Preferences(**cur).model_dump()
    db.commit()
    return _out(db, user, storage)


@router.post("/consent", response_model=UserOut, responses={422: {"model": ErrorResponse}}, summary="Record acceptance of the privacy notice")
def consent(req: ConsentRequest, db: DB = Depends(get_db), user: User = Depends(current_user), storage: LocalStorage = Depends(storage_dep)) -> UserOut:
    if req.version != CONSENT_VERSION:
        raise APIError("INVALID_REQUEST", f"Consent version {req.version} is not current ({CONSENT_VERSION}).")
    if req.accepted:
        user.consent_version, user.consent_at = CONSENT_VERSION, datetime.now(timezone.utc)
    else:
        user.consent_version, user.consent_at = None, None
    prefs = prefs_of(user).model_dump()
    prefs["ai_feedback"] = bool(req.accepted and req.ai_feedback)
    user.preferences = prefs
    db.commit()
    return _out(db, user, storage)


@router.delete("/data", response_model=DataDeletionResult, summary="Delete every session, artifact and preference")
def delete_all(db: DB = Depends(get_db), user: User = Depends(current_user), storage: LocalStorage = Depends(storage_dep), runner: JobRunner = Depends(runner_dep)) -> DataDeletionResult:
    n, b = 0, 0
    for s in user_sessions(db, user):
        for j in s.jobs:
            if j.status in ("queued", "running"):
                runner.cancel(j.id)
        b += delete_session(db, storage, s)
        n += 1
    user.preferences = Preferences().model_dump()
    user.consent_version, user.consent_at = None, None
    db.commit()
    return DataDeletionResult(sessions_deleted=n, bytes_deleted=b)
