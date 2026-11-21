# BatIQ

**Phone video of one shot → a synced skeleton replay, the X-factor measured with confidence, and
coaching you can act on. Built for batters learning to hit the ball further.**

![Results page, Summary tab: the X-factor beside the replay, with its peak and how much is released by impact](docs/images/results.png)

BatIQ runs pose estimation on a short clip of a batter, finds the key moments of the shot from
landmark evidence (the top of the backlift, the front foot landing, impact), and measures the one
thing power-hitting research put first: the **X-factor** (how far the hips have turned ahead of the
shoulders at the top of the backlift), with its peak in the downswing and how much of it is released
by impact. Each number says what it means, how it was measured, how sure it is, and why it's missing
when it can't be measured reliably. It never diagnoses injury, and it never turns the X-factor into a score.

It's built phone-first: on a phone it runs as an app (a floating dock, bottom sheets, safe-area
insets, installable to the home screen), and on a laptop the same pages widen out.

## Where the idea comes from

The project was suggested by Dr Mian Muhammad Awais (Lahore University of Management Sciences):
a coaching app that helps batters become better power hitters by measuring the X-factor. The
measurements follow the Loughborough University power-hitting studies, chiefly
Peploe et al. (2019, *Human Movement Science* 63: 34–44): across 20 male batters, the X-factor at
the top of the backlift explained 28% of the variation in maximum bat speed, and adding front-arm
extension and wrist uncocking explained 77.7%. Those are associations between batters in a lab,
not a recipe, so BatIQ reports the X-factor as a reading with research context, never as a target.
The full research notes, with what was read in full and what wasn't, are in
[docs/research/x-factor.md](docs/research/x-factor.md).

## What's in the box

* **Analyse flow**: capture guide with a camera-position diagram, in-browser trim with a
  filmstrip, upload with progress, cancel and retry (idempotent), live processing stages. No clip
  handy? One click runs a real library clip through the same pipeline.
* **Film from behind the bowler**: that view (down the pitch at the batter) is the one that sees
  the hips and shoulders turn, so it gives the X-factor. Angled footage gives it with lower
  confidence. Square-on footage can't see the turn, so the X-factor is withheld with that reason
  and a fix for next time.
* **Key moments**: setup, top of the backlift, front foot down, impact (estimated from the hands,
  because the bat and ball aren't tracked) and follow-through. The swing is found from the hands
  relative to the hips, so a batter running between the wickets isn't mistaken for a swing.
* **Editable key moments**: drag or nudge the top of the backlift, front foot down or impact frame
  by frame; metrics recalculate from the stored landmarks in tens of milliseconds, without
  re-running the pose model. Reset to automatic at any time.
* **The X-factor, and only the X-factor**: at the top of the backlift (the headline), its peak in
  the downswing, and how much is released by impact. Each is read from how wide the hips and
  shoulders look in the picture as they turn, and checked against the pose model's 3D estimate;
  confidence drops when the two disagree. Nothing else is measured, so nothing competes with it.
* **Summary first, detail on tap**: each result opens on the X-factor: one large number beside a
  dial drawn at that angle, what it means, research context, then its peak and release. On a phone
  it comes before the replay. The coach's cues follow. The **Advanced stats** tab holds each value
  with its confidence, method and research context, charts of the X-factor (read from the picture,
  with the 3D model's estimate as a check) and of the hips and shoulders turning, drills and the
  capture check.
* **Synced replay**: skeleton overlay locked to the video frame clock, frame stepping, 0.25×/0.5×,
  phase HUD, hip and shoulder lines, the hands' path, keyboard shortcuts.
* **Coaching**: up to three priority cues and reviewed drills. Grok or Claude when configured and
  opted into, schema-validated and grounded in the measured values; a rule-based coach otherwise.
  The validator rejects power-score, "optimal X-factor", "hit it further" and injury language.
* **History & trends**: only comparable sessions (same major analysis version, fair quality or better)
  are trended; excluded sessions say why.
* **Privacy**: consent before upload, metadata-stripped playback copy, originals deleted by
  default, signed expiring media URLs, delete-a-session and delete-everything.
* **Clip library**: real shots, freely licensed and credited on each clip, at `/clips`: county and
  premier-league matches filmed from the boundary, and junior nets practice filmed from in front,
  where the X-factor can be read (23.5° and 23.3° at the top of the backlift). Clips that read the
  X-factor come first and have their own filter. Each clip opens the same results page as an
  upload, read-only. Only clips whose key moments were checked against the footage are listed.
* **Methods page**: what the X-factor is and isn't, where to film, how each moment and measurement
  is found, how confidence works, validation status and the research behind it.

| Over time | Measurements | Mobile (light) |
|---|---|---|
| ![Charts of the X-factor and of the hips and shoulders turning through the shot](docs/images/over-time.png) | ![Measurement cards with confidence and research context](docs/images/measurements.png) | ![Results page on a phone in light theme](docs/images/mobile-light.png) |

## Quick start

Prerequisites: [uv](https://docs.astral.sh/uv/), Python 3.11–3.13, Node 20+, and `ffmpeg` on your
`PATH` (`brew install ffmpeg` / `apt install ffmpeg`).

```bash
make setup
```

```bash
make dev
```

Open http://localhost:3100, accept the privacy notice, set your batting hand in Settings, then
**Analyse a shot**, or pick a real clip under **No clip handy? Run a real one**. The API's
interactive docs are at http://localhost:8100/docs.

`make setup` creates `.venv`, installs both Python packages in editable mode, runs `npm install`,
downloads the MediaPipe pose models (~40 MB) and copies `.env.example` to `.env`.

<details>
<summary>Without make</summary>

```bash
uv venv --python 3.12 .venv
uv pip install -p .venv -e services/analysis -e "services/api[dev]"
npm install
mkdir -p services/analysis/models
curl -fL -o services/analysis/models/pose_landmarker_heavy.task https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task
.venv/bin/uvicorn batiq_api.main:app --port 8100
npm run dev -w web
```
</details>

### AI coaching (optional)

Out of the box the rule-based coach is used. To enable model-written coaching, add a key to `.env`
and restart the API:

```bash
XAI_API_KEY=...            # Grok (preferred when both are set)
ANTHROPIC_API_KEY=...      # Claude
```

Then turn on **AI coaching** in Settings. Only computed values are sent, never video, frames or
landmarks. Invalid or ungrounded output falls back to the rule-based coach and the UI says why.

### Filming a clip that works

Stand behind the bowler's end, on the line of the pitch, phone at about hip height and steady, so
the batter faces it. Keep the batter's whole body, feet included, in frame from the stance to the
follow-through. 60 fps or more (120 fps times the swing best), one batter, good light. Trim to one
shot. See [docs/capture-guide.md](docs/capture-guide.md).

## Commands

| Command | What it does |
|---|---|
| `make dev` | API (`:8100`, auto-reload) and web (`:3100`) together |
| `make test` | Analysis + API test suites, web type-check and lint, and the DESIGN.md check (`make design-check`) |
| `make contracts` | Regenerate OpenAPI and the TypeScript contract types |
| `make eval` | Run the analysis CLI over local evaluation clips (`data/raw-clips`) |
| `make showcase` | Rebuild the clip library from its source clips (`scripts/make_showcase.py`) |
| `make tour SESSION=<id>` | Recapture the home page's "Inside BatIQ" phone screens from a completed session |
| `make build` | Production build of the web app |
| `make clean-data` | Delete the local database and all media (asks first) |

Analyse a file directly:

```bash
cd services/analysis && ../../.venv/bin/python -m batiq_analysis.cli path/to/clip.mp4 --hand right --trim 1:5 --plot signals.png
```

## Repository

```text
apps/web               Next.js 16 + React 19 + Tailwind 4 product UI
services/analysis      Pure geometry, pose orchestration, phases, metrics, synthetic test fixtures
services/api           FastAPI: sessions, uploads, background jobs, media, feedback, privacy
packages/contracts     OpenAPI document + generated TypeScript types
infra/                 Dockerfiles and compose (untested, see infra/README.md)
docs/                  Architecture, metrics, capture, privacy, decisions, validation, research
scripts/               OpenAPI export, evaluation runner, showcase builder, design check
```

## Documentation

* [X-factor research notes](docs/research/x-factor.md): what it is, what the studies found, and what they didn't
* [Architecture](docs/architecture.md): pipeline, modules, endpoints, playback sync
* [Phases and metrics](docs/metrics.md): definitions, formulas, confidence, comparability
* [Capture guide](docs/capture-guide.md)
* [Privacy and responsible use](docs/privacy.md)
* [Decisions](docs/decisions.md)
* [Validation status](docs/validation.md)

## Status and limits

* **Not validated against motion capture or expert labels.** The pipeline is tested end to end on
  a synthetic batter with known ground truth (key moments and the X-factor). On real footage the
  key moments were checked frame by frame on the library clips. The X-factor has been read on two
  real clips, junior nets practice, and checked by eye and against the pose model's 3D estimate
  (within 6°), not against a reference; no freely licensed high-standard clip filmed from behind
  the bowler exists. Details in [docs/validation.md](docs/validation.md).
* One camera: the X-factor is read from how wide the hips and shoulders look in the picture, so it
  needs the camera on the line of the pitch and is withheld square-on; the pose model's 3D estimate
  only checks it. Impact is estimated from the
  hands, because the bat and ball aren't tracked; BatIQ doesn't measure bat speed, ball speed or
  distance.
* The research values shown as context come from male batters (Peploe 2019, McErlain-Naylor 2021);
  women's batting patterns differ (Alway 2022), and no values are applied across sexes.
* Single-user local profile; real authentication plugs in at `deps.current_user`.
* BatIQ is a coaching aid, not a medical device.

## Credits

Idea: Dr Mian Muhammad Awais, Lahore University of Management Sciences. Research: Peploe,
McErlain-Naylor, Harland and King (Loughborough University), and the studies listed on the Methods
page. Pose estimation: [MediaPipe Pose Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker)
(Apache 2.0). Fonts: Newsreader, IBM Plex Sans and IBM Plex Mono (SIL OFL). Icons: Lucide (ISC). Library
footage: freely-licensed clips, credited on each clip. Evaluation footage sources and licences:
[data/README.md](data/README.md).
