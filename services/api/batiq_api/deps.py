from __future__ import annotations

from fastapi import Depends, Request
from sqlalchemy.orm import Session as DB

from .config import Settings
from .db import get_db
from .errors import APIError
from .jobs import JobRunner
from .models import AnalysisSession, User
from .service import get_or_create_user
from .storage import LocalStorage


def settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def storage_dep(request: Request) -> LocalStorage:
    return request.app.state.storage


def runner_dep(request: Request) -> JobRunner:
    return request.app.state.runner


def current_user(db: DB = Depends(get_db)) -> User:
    """Single-user MVP: every request acts as the local profile.

    This is the one seam where real authentication (OIDC/session cookies) plugs
    in; all queries below are already scoped by ``user.id``.
    """
    return get_or_create_user(db)


def owned_session(session_id: str, db: DB = Depends(get_db), user: User = Depends(current_user)) -> AnalysisSession:
    s = db.get(AnalysisSession, session_id) if len(session_id) == 32 else None
    if s is None or s.user_id != user.id:
        raise APIError("NOT_FOUND", "Session not found.")
    return s
