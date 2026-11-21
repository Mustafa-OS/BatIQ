from __future__ import annotations

from typing import Annotated, Literal

from batiq_analysis import ANALYSIS_VERSION
from batiq_analysis.metrics.definitions import DEFINITIONS
from batiq_analysis.pipeline import ACTION_LIMITS, MIN_FPS
from batiq_analysis.pose.mediapipe_adapter import resolve_model_path
from batiq_analysis.video import SUPPORTED_EXTENSIONS, ffmpeg_available
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from .. import API_VERSION, SCHEMA_VERSION
from ..config import Settings
from ..db import get_db
from ..deps import runner_dep, settings_dep
from ..feedback import drills_for
from ..feedback.library import drills
from ..jobs import JobRunner
from ..models import Job
from ..schemas import DrillOut, HealthOut, MetricDefinitionOut, UploadLimits

router = APIRouter(prefix="/api/v1", tags=["meta"])


def _model_present(settings: Settings) -> bool:
    try:
        return resolve_model_path(settings.pose_variant).exists()
    except Exception:
        return False


@router.get("/health", response_model=HealthOut, summary="Service health and configuration")
def health(db: DB = Depends(get_db), settings: Settings = Depends(settings_dep), runner: JobRunner = Depends(runner_dep)) -> HealthOut:
    counts = dict(db.execute(select(Job.status, func.count()).group_by(Job.status)).all())
    ff, model = ffmpeg_available(), _model_present(settings)
    return HealthOut(
        status="ok" if ff and model else "degraded", api_version=API_VERSION, schema_version=SCHEMA_VERSION, analysis_version=ANALYSIS_VERSION,
        ffmpeg=ff, pose_model=model, feedback_provider=runner.feedback.provider_name, feedback_model=runner.feedback.model_name,
        jobs_queued=int(counts.get("queued", 0)), jobs_running=int(counts.get("running", 0)),
    )


@router.get("/limits", response_model=UploadLimits, summary="Upload and clip limits")
def limits(settings: Settings = Depends(settings_dep)) -> UploadLimits:
    return UploadLimits(
        max_upload_mb=settings.max_upload_mb, max_source_duration_s=settings.max_source_duration_s, supported_extensions=sorted(SUPPORTED_EXTENSIONS),
        action_limits={a: {"min_ms": v[0], "max_ms": v[1], "recommended_min_ms": v[2], "recommended_max_ms": v[3]} for a, v in ACTION_LIMITS.items()},
        min_fps=MIN_FPS,
    )


@router.get("/metrics/definitions", response_model=list[MetricDefinitionOut], summary="Documented metric definitions")
def definitions(action: Annotated[Literal["batting"] | None, Query()] = None) -> list[MetricDefinitionOut]:
    out = []
    for d in DEFINITIONS.values():
        if action and d.action != action:
            continue
        out.append(MetricDefinitionOut(**d.to_dict()))
    return out


@router.get("/drills", response_model=list[DrillOut], summary="Approved drill library")
def drill_library(action: Annotated[Literal["batting"] | None, Query()] = None) -> list[DrillOut]:
    return drills_for(action) if action else list(drills().values())
