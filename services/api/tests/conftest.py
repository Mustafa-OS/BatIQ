from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from batiq_analysis import synthetic
from batiq_analysis.errors import AnalysisError
from batiq_analysis.video import _bin
from fastapi.testclient import TestClient

from batiq_api.config import Settings
from batiq_api.feedback import FeedbackService
from batiq_api.main import create_app
from batiq_api.service import CONSENT_VERSION


def make_video(path: Path, seconds: float = 3.0, fps: int = 30) -> Path:
    subprocess.run(
        [_bin("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc=duration={seconds}:size=320x240:rate={fps}",
         "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", str(path)],
        check=True,
    )
    return path


@pytest.fixture(scope="session")
def video_3s(tmp_path_factory) -> Path:
    return make_video(tmp_path_factory.mktemp("media") / "clip.mp4", 3.0)


@pytest.fixture(scope="session")
def video_15s(tmp_path_factory) -> Path:
    return make_video(tmp_path_factory.mktemp("media") / "long.mp4", 15.0, fps=15)


class FakePose:
    """Replaces MediaPipe with the synthetic generator (ground truth known)."""

    def __init__(self) -> None:
        self.fail_with: str | None = None
        self.calls = 0

    def __call__(self, video_path: str, action: str, progress):
        self.calls += 1
        progress("pose_tracking", 0.5)
        if self.fail_with:
            raise AnalysisError(self.fail_with)
        series = synthetic.batting_swing(camera="front_on", duration_ms=3000.0)[0]
        progress("pose_tracking", 1.0)
        return synthetic.as_pose_stage(series)


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(env="test", data_dir=tmp_path / "var", media_signing_secret="test-secret", feedback_provider="deterministic",
                    max_upload_mb=20, max_source_duration_s=30, public_base_url="")


@pytest.fixture
def fake_pose() -> FakePose:
    return FakePose()


@pytest.fixture
def make_client(settings, fake_pose):
    clients = []

    def _make(feedback: FeedbackService | None = None) -> TestClient:
        app = create_app(settings, pose_stage=fake_pose, feedback=feedback or FeedbackService(settings, use_default_provider=False), inline_jobs=True)
        c = TestClient(app)
        c.__enter__()
        clients.append(c)
        return c

    yield _make
    for c in clients:
        c.__exit__(None, None, None)


@pytest.fixture
def client(make_client) -> TestClient:
    return make_client()


@pytest.fixture
def consented(client) -> TestClient:
    r = client.post("/api/v1/users/me/consent", json={"version": CONSENT_VERSION, "accepted": True})
    assert r.status_code == 200, r.text
    return client


def upload(client: TestClient, video: Path, action: str = "batting", key: str | None = None, **form) -> object:
    headers = {"Idempotency-Key": key} if key else {}
    with open(video, "rb") as fh:
        return client.post(
            "/api/v1/sessions",
            files={"file": (video.name, fh, "video/mp4")},
            data={"action_type": action, **{k: str(v) for k, v in form.items()}},
            headers=headers,
        )
