# BatIQ API + analysis worker. Build from the repository root:
#   docker build -f infra/docker/api.Dockerfile -t batiq-api .
FROM python:3.12-slim

# ffmpeg for probing/transcoding; libgl1 + libglib2.0-0 are needed by MediaPipe's OpenCV build.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg libgl1 libglib2.0-0 curl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY services/analysis /app/services/analysis
COPY services/api /app/services/api
RUN pip install --no-cache-dir /app/services/analysis /app/services/api

# Pose model (Apache-2.0), fetched at build time so the container starts offline.
ARG POSE_VARIANT=heavy
RUN mkdir -p /models \
 && curl -fL --retry 3 -o /models/pose_landmarker.task \
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_${POSE_VARIANT}/float16/latest/pose_landmarker_${POSE_VARIANT}.task"

ENV BATIQ_DATA_DIR=/data \
    BATIQ_POSE_MODEL_PATH=/models/pose_landmarker.task \
    PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 10001 batiq && mkdir -p /data && chown batiq /data
VOLUME ["/data"]
EXPOSE 8000
USER batiq

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD curl -fsS http://127.0.0.1:8100/api/v1/health || exit 1
CMD ["uvicorn", "batiq_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
