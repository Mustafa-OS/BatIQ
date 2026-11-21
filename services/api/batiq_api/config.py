"""Runtime configuration (environment variables prefixed ``BATIQ_``).

Secrets (provider API keys, the media-signing secret) are only ever read from
the environment or a git-ignored ``.env`` file. See ``.env.example``.
"""

from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="BATIQ_", env_file=(str(REPO_ROOT / ".env"), ".env"), env_ignore_empty=True, extra="ignore")

    env: Literal["development", "test", "production"] = "development"
    data_dir: Path = REPO_ROOT / "var"
    database_url: str | None = None  # default: sqlite file inside data_dir
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3100", "http://127.0.0.1:3100"])
    public_base_url: str = "http://localhost:8100"  # used to build absolute signed media URLs

    # uploads
    max_upload_mb: int = 400
    max_source_duration_s: float = 120.0  # untrimmed source limit; per-action limits apply after trimming
    keep_original_default: bool = False  # originals are deleted once the playback proxy exists

    # media signing
    media_signing_secret: str | None = None
    signed_url_ttl_s: int = 900

    # analysis
    pose_variant: Literal["heavy", "full", "lite"] = "heavy"
    worker_threads: int = 1
    max_analysis_fps: float = 120.0
    retention_days: int | None = None  # auto-delete sessions older than this (None = keep until deleted)

    # coaching feedback
    feedback_provider: Literal["auto", "grok", "claude", "deterministic"] = "auto"
    feedback_timeout_s: float = 45.0
    feedback_max_calls_per_minute: int = 6
    xai_api_key: str | None = Field(default=None, validation_alias="XAI_API_KEY")
    xai_model: str = "grok-4.7"
    xai_base_url: str = "https://api.x.ai/v1"
    anthropic_api_key: str | None = Field(default=None, validation_alias="ANTHROPIC_API_KEY")
    anthropic_model: str = "claude-opus-5-5"

    @property
    def db_url(self) -> str:
        return self.database_url or f"sqlite:///{self.data_dir / 'batiq.db'}"

    @property
    def media_dir(self) -> Path:
        return self.data_dir / "media"

    def signing_key(self) -> bytes:
        """HMAC key for signed media URLs. Generated once per install if not configured."""
        if self.media_signing_secret:
            return self.media_signing_secret.encode()
        p = self.data_dir / ".media_signing_secret"
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as fh:
                fh.write(secrets.token_urlsafe(48))
        return p.read_text().strip().encode()


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.data_dir.mkdir(parents=True, exist_ok=True)
    s.media_dir.mkdir(parents=True, exist_ok=True)
    return s
