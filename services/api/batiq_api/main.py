"""FastAPI application factory.

Run locally:  ``uvicorn batiq_api.main:app --reload --port 8100``
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from . import API_VERSION
from .config import Settings, get_settings
from .db import init_engine, session_factory
from .errors import install_handlers
from .feedback import FeedbackService
from .jobs import JobRunner, PoseStageFn
from .models import AnalysisSession
from .routes import media, meta, sessions, users
from .service import delete_session
from .storage import LocalStorage

log = logging.getLogger("batiq")


def _apply_retention(settings: Settings, storage: LocalStorage) -> int:
    if not settings.retention_days:
        return 0
    cutoff = datetime.now(timezone.utc) - timedelta(days=settings.retention_days)
    db = session_factory()()
    n = 0
    try:
        for s in db.scalars(select(AnalysisSession).where(AnalysisSession.created_at < cutoff)):
            delete_session(db, storage, s)
            n += 1
        db.commit()
    finally:
        db.close()
    return n


def create_app(settings: Settings | None = None, *, pose_stage: PoseStageFn | None = None, feedback: FeedbackService | None = None, inline_jobs: bool = False) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        init_engine(settings.db_url)
        storage = LocalStorage(settings.media_dir, settings.signing_key(), settings.signed_url_ttl_s, settings.public_base_url)
        fb = feedback or FeedbackService(settings)
        runner = JobRunner(settings, storage, fb, pose_stage=pose_stage, inline=inline_jobs)
        app.state.settings, app.state.storage, app.state.runner = settings, storage, runner
        purged = _apply_retention(settings, storage)
        resumed = runner.resume_pending()
        log.info("BatIQ API ready (feedback=%s, resumed=%d, purged=%d)", fb.provider_name, resumed, purged)
        yield
        runner.shutdown()

    app = FastAPI(
        title="BatIQ API",
        version=API_VERSION,
        description="Cricket batting analysis (X-factor and power-hitting technique) from phone video. Values are approximate 2D/monocular estimates with explicit confidence.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Idempotency-Key", "Range"],
        expose_headers=["Content-Range", "Accept-Ranges", "Content-Length"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        if request.url.path.startswith("/api/v1/") and not request.url.path.startswith("/api/v1/media/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    install_handlers(app)
    for r in (sessions.router, users.router, meta.router, media.router):
        app.include_router(r)
    return app


def _default_app() -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    return create_app()


app = _default_app()
