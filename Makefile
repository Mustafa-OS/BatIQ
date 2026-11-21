# BatIQ — local development tasks.
#
#   make setup     Python venv + Node deps + pose models (first run)
#   make dev       API on :8100 and web on :3100 together (Ctrl-C stops both)
#   make test      Python test suites + web type-check and lint
#
# Requires: uv, Python 3.11–3.13, Node 20+, ffmpeg on PATH.

SHELL := /bin/bash
PY    := .venv/bin/python
UV    := uv
MODELS_DIR := services/analysis/models
MODEL_URL  := https://storage.googleapis.com/mediapipe-models/pose_landmarker
API_HOST ?= 127.0.0.1
API_PORT ?= 8100

.PHONY: help setup venv node models api web dev test test-py test-web lint contracts eval showcase tour build clean-data check-tools design-check

help:
	@grep -E '^#   make' Makefile | sed 's/^#   //'
	@echo "Other targets: venv node models api web test-py test-web contracts eval showcase tour design-check build clean-data"

check-tools:
	@command -v $(UV) >/dev/null || { echo "uv is required: https://docs.astral.sh/uv/"; exit 1; }
	@command -v node >/dev/null || { echo "Node 20+ is required"; exit 1; }
	@command -v ffmpeg >/dev/null || { echo "ffmpeg is required (brew install ffmpeg / apt install ffmpeg)"; exit 1; }

setup: check-tools venv node models
	@test -f .env || { cp .env.example .env && echo "created .env from .env.example"; }
	@echo "Setup complete. Run: make dev"

venv:
	test -x .venv/bin/python || $(UV) venv --python 3.12 .venv
	$(UV) pip install -p .venv -e services/analysis -e "services/api[dev]"

node:
	npm install

# MediaPipe Pose Landmarker models (Apache-2.0). "heavy" is the default; "full" is a faster fallback.
models: $(MODELS_DIR)/pose_landmarker_heavy.task $(MODELS_DIR)/pose_landmarker_full.task

$(MODELS_DIR)/pose_landmarker_%.task:
	@mkdir -p $(MODELS_DIR)
	curl -fL --retry 3 -o $@.part "$(MODEL_URL)/pose_landmarker_$*/float16/latest/pose_landmarker_$*.task"
	@mv $@.part $@

api:
	.venv/bin/uvicorn batiq_api.main:app --host $(API_HOST) --port $(API_PORT) --reload --reload-dir services

web:
	npm run dev -w web

dev:
	@trap 'kill 0' INT TERM EXIT; \
	  $(MAKE) --no-print-directory api & \
	  $(MAKE) --no-print-directory web & \
	  wait

test: test-py test-web

test-py:
	$(PY) -m pytest services/analysis/tests
	$(PY) -m pytest services/api/tests

test-web: design-check
	cd apps/web && npx tsc --noEmit -p . && npx eslint src

lint: test-web

# Machine-checkable rules from DESIGN.md (pill shapes, mono eyebrows).
design-check:
	python3 scripts/check_design.py

# Regenerate the OpenAPI document and the TypeScript contract types from the FastAPI models.
contracts:
	$(PY) scripts/export_openapi.py
	npm run contracts

# Batch-run the analysis CLI over local evaluation clips in data/raw-clips (not committed).
eval:
	scripts/eval_clips.sh var/eval

# Rebuild the landing-page showcase (real clips through the real pipeline). Needs the
# source clips: your own in ~/Downloads (or BATIQ_SHOWCASE_SRC) and data/raw-clips.
showcase:
	$(PY) scripts/make_showcase.py

# Recapture the "Inside BatIQ" tour screens on the home page from the running app
# (make dev first). SESSION is a completed session id to show, e.g. make tour SESSION=abc123.
tour:
	@test -n "$(SESSION)" || { echo "usage: make tour SESSION=<completed session id>"; exit 1; }
	node scripts/capture_tour.mjs --session $(SESSION)

build:
	npm run build -w web

# Deletes the local database, media and signing secret (all sessions). Asks first.
clean-data:
	@read -p "Delete everything in var/ (all sessions and media)? [y/N] " a; [ "$$a" = y ] && rm -rf var && echo "var/ removed" || echo "kept"
