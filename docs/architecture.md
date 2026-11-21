# Architecture

BatIQ is a monorepo with one web app, two Python packages and a generated contract.

```text
apps/web               Next.js 16 (App Router, React 19, Tailwind 4) — the product UI
services/analysis      batiq_analysis — pure geometry, pose orchestration, phases, metrics (no web code)
services/api           batiq_api — FastAPI: sessions, uploads, jobs, media, coaching feedback, privacy
packages/contracts     OpenAPI document + generated TypeScript types shared with the web app
scripts/               OpenAPI export, evaluation runner, showcase and home-page pose builders, design check
infra/                 Container build files (see infra/README.md)
docs/                  This folder
```

## Request flow

```text
Browser ──multipart upload (Idempotency-Key)──▶ POST /api/v1/sessions
                                                   │ probe + validate (size, duration, fps, codec)
                                                   ▼
                                     ffmpeg → playback proxy (H.264, trimmed, rotation applied,
                                              audio + container metadata stripped; a file
                                              already in that form is copied, not re-encoded)
                                                   │ original deleted unless "keep original" is on
                                                   ▼
                                     job queued in SQLite ──▶ worker thread
                                                   │
             ┌─────────────── run_pose_stage (expensive) ────────────────┐
             │ MediaPipe Pose Landmarker (heavy), 2 people max per frame │
             │ + camera-motion tracking from the background              │
             │ + zoomed pass on 6 tiles if the batter is small or missed │
             │ batter selection (who swings) · left/right label repair   │
             │ → PoseSeries saved as pose.npz                            │
             └───────────────────────────────────────────────────────────┘
                                                   │
             ┌────────────── run_analysis_stage (fast, deterministic) ───────────────┐
             │ camera-motion removal · smoothing + velocities · swing + key moments  │
             │ camera view · X-factor from the picture + 3D check · metrics · gate   │
             └───────────────────────────────────────────────────────────────────────┘
                                                   │
                                     feedback provider (Grok / Claude / deterministic)
                                     → schema-validated, grounded, or fallback
                                                   ▼
Browser ◀── GET /sessions/{id}/analysis, /landmarks, signed /media/... ── results page
```

User corrections (`PATCH /sessions/{id}/events`) re-run only the analysis stage from
the stored `pose.npz` — no decoding or model inference — so a correction recalculates in
well under a second and increments `revision`.

## Analysis package (`services/analysis/batiq_analysis`)

| Module | Role |
|---|---|
| `video.py` | Probe, validate, normalise to the playback proxy (copying the video track instead of re-encoding when the upload is already H.264 yuv420p MP4/MOV, upright, ≤ 1280 px and untrimmed), iterate frames with timestamps. The proxy is used for **both** pose inference and browser playback, so landmark timestamps and `video.currentTime` share one clock. |
| `pose/` | `PoseEstimator` protocol and the MediaPipe adapter. The model is swappable behind this seam. `tiled.py` is the zoomed pass: the same model on the whole frame and on six overlapping tiles, with tile people mapped back and merged by joint position. `run_pose_stage` uses it only when the normal pass finds no one or can't tell people apart, or finds a batter under 0.35 of the frame height with no swing (D16). |
| `tracking.py` | Links detections into tracks and picks the batter as the person swinging both hands together at speed (relative to the hips), among everyone tracked long enough and large enough, so a bowler, keeper, umpire or non-striker in view does not win on size or screen time; falls back to coverage, size and movement when no one swings; flags `MULTIPLE_PEOPLE` when a runner-up is nearly as plausible (two people swinging, as in adjacent nets), and repairs left/right label swaps with a two-state Viterbi pass. |
| `camera_motion.py` | Background optical flow (people masked) → per-frame similarity transform, so foot contact and the swing's timing work on panned/hand-held clips. Snaps to identity for tripod footage. |
| `signal.py`, `kinematics.py` | Confidence-weighted smoothing, velocities, body-height (BH) normalisation, and a loose-visibility wrist track used only to time the swing (D19). |
| `phases/` | Event detection from landmark trajectories — never fixed frame numbers. `batting.py` finds the swing from the hands relative to the hips, then the setup, top of the backlift, front foot down, impact (estimated from the hands) and follow-through window; it also infers the batting hand and runs the real-time check. `common.py` holds foot-contact detection. |
| `metrics/` | One function per metric in `batting.py`, plus `definitions.py` (formula, unit, window, method, limitations, confidence floor and cap, camera views, reference values). `rotation.py` reads the hip and shoulder turn from their apparent width in the picture (the X-factor's value, D23), and keeps the 3D-landmark turn against the line to the bowler, with its depth check, as a check on it. The view label decides the method: square-on the X-factor is withheld; other views read it from the picture (D15). Since analysis 2.1 the X-factor readings are the only metrics (D26). |
| `quality.py` | Capture grade and camera-view label (`side_on` = square-on, `oblique` = angled, `end_on` = down the pitch) inferred from the batter's stance. Every view is accepted; view warnings are info-level, and the grade leans toward the down-the-pitch view that gives the X-factor (D22). |
| `geometry.py` | Pure angle/vector functions with degenerate-input handling (unit-tested). |
| `synthetic.py` | Parametric skeleton generator with known ground truth. Test fixtures only: the app never shows it. |
| `cli.py` | `python -m batiq_analysis.cli clip.mp4 --trim 1:5 --hand right --plot out.png` (`--hand` is the batting hand; `--arm` still works) |

There are three metrics, all of the X-factor (D26): at the top of the backlift (the headline), the
peak in the downswing, and how much is released by impact. Each is hips angle minus shoulders angle
about the vertical, read from how wide the hip and shoulder lines look in the picture, with the 3D
estimate as a check that lowers the confidence when the two disagree. Withheld square-on.

Formulas, windows and confidence are in [metrics.md](metrics.md).

## API package (`services/api/batiq_api`)

* **Persistence** — SQLAlchemy on SQLite by default (`BATIQ_DATABASE_URL` for anything else).
  Every query is scoped by `user.id`. `deps.current_user` is the single seam where real
  authentication plugs in; the MVP acts as one local profile.
* **Jobs** — an in-process `ThreadPoolExecutor`. Job state lives in the database, so a restart
  re-queues interrupted work. Jobs are cancellable and report stage + progress for the UI.
* **Storage** — `LocalStorage` keeps every artifact for a session in one directory, so deletion is
  one recursive delete. Media is served only through HMAC-signed URLs that expire after 15 minutes
  and support HTTP Range requests for scrubbing.
* **Feedback** — `FeedbackProvider` implementations for Grok (xAI, OpenAI-compatible endpoint),
  Claude (Anthropic SDK) and a deterministic rule-based coach (`feedback/`). The payload contains
  computed values only. The prompt (`prompt.py`) frames the X-factor as a reading, never a power
  score or a target. Output is validated against a strict schema, grounding rules and a list of
  banned phrases (`schema.py`): injury and diagnosis language, "optimal" or "ideal" X-factor, claims
  that more separation adds bat speed or distance, and bat-speed or ball-speed claims. Drills come
  only from the reviewed library (`drills.json`). Any failure falls back to the deterministic coach
  and the UI says why (see `docs/decisions.md`).
* **Errors** — every error is `{error: {code, message, fix, detail}}` with stable codes
  (`VIDEO_TOO_LONG`, `MULTIPLE_PEOPLE`, `CONSENT_REQUIRED`, …). The web app renders the `fix`.

### Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/sessions` | Upload a clip (multipart, idempotent) and optionally start analysis |
| GET | `/api/v1/sessions` | History with summary metrics and comparability notes |
| GET | `/api/v1/sessions/{id}` | Status, job progress, signed media links |
| POST | `/api/v1/sessions/{id}/analyze` | Start or re-run analysis (trim, batting hand, camera position) |
| POST | `/api/v1/sessions/{id}/cancel` | Cancel a queued or running job |
| DELETE | `/api/v1/sessions/{id}` | Delete the session and every artifact |
| GET | `/api/v1/sessions/{id}/analysis` | Events, metrics, series, quality, warnings, feedback |
| GET | `/api/v1/sessions/{id}/landmarks` | Compact per-frame landmarks for the overlay |
| PATCH | `/api/v1/sessions/{id}/events` | Move or reset the top of the backlift, front foot down or impact; metrics recompute |
| POST | `/api/v1/sessions/{id}/feedback` | Regenerate coaching feedback |
| GET | `/api/v1/trends` | One metric across comparable sessions |
| GET/PATCH/POST/DELETE | `/api/v1/users/me…` | Profile, preferences, consent, delete-all |
| GET | `/api/v1/metrics/definitions`, `/drills`, `/limits`, `/health` | Reference data |
| GET | `/api/v1/media/{id}/{name}?exp=&sig=` | Signed media |

The interactive OpenAPI UI is at `http://localhost:8100/docs` while the API runs.

## Contracts

`make contracts` exports the FastAPI OpenAPI document to `packages/contracts/openapi.json` and
generates `src/schema.d.ts` with openapi-typescript. `src/index.ts` re-exports friendly aliases
(`SessionOut`, `AnalysisOut`, `MetricOut`, …) plus the landmarks payload type. Response models use
`json_schema_serialization_defaults_required`, so fields with server defaults are non-optional in
TypeScript and the UI never has to guess whether a value was omitted.

## Web app (`apps/web`)

The landing page is static: `public/showcase/` holds real clips that `scripts/make_showcase.py`
ran through the pipeline (video, poster and overlay JSON), played by `components/home/ClipPlayer`
with the skeleton locked to the decoded frame. See decisions D13–D14 and D20. `AngleMatrix` shows
what each camera position measures. The Analyze page offers the analysed clips as one-click samples:
the browser fetches the showcase video and uploads it through `POST /api/v1/sessions` like any other
clip, so a sample runs the full pipeline.

Below the hero, `components/home/CoilStory` pins one SVG instrument, `CoilDial` (the hips and
shoulders seen from above, with the X-factor wedge between them and a protractor ring), while
three statements scroll past and light up word by word (`ScrollWords`); the dial holds each pose
(stance, top of the backlift, impact) while its statement is read and turns between them. It is a
labelled diagram and never shows a value. The hero pins a small `CoilDial` to a real library clip,
and the closing band turns a large one with a CSS scroll timeline. `HomeMotion` adds Lenis
wheel smoothing, the `.specular` button light and a pointer tracer for mouse users (touch keeps
native scrolling); scripted scrolls such as the tour's step jumps go through `lib/smooth-scroll.ts`
so they ride Lenis instead of fighting it. The particle journey of D17 was
retired in the redesign (D24). See DESIGN.md.

* **Routes** — `/` home, `/analyze` wizard (capture guide + file → trim → upload, or a one-click sample clip),
  `/sessions/[id]` processing / failed / results, `/clips` the clip library and `/clips/[id]` a
  library clip's results page (the same `ResultsView`, read-only, fed from `public/showcase/`
  instead of the API), `/history` sessions + trends, `/settings`,
  `/methods` (metric definitions and validation status), `/privacy`.
* **Data** — a small `useApi` hook on `useSyncExternalStore` with a keyed cache, polling while a
  job is active, and `invalidate(prefix)` after mutations. Uploads use XHR for progress + abort.
* **Playback sync** — a `Playback` store owns the `<video>` element. Time comes from
  `requestVideoFrameCallback` (`mediaTime`) so the canvas skeleton, timeline, charts and HUD all read
  the exact presented frame. Frame stepping uses the real frame timestamps from the landmarks.
* **Overlay** — canvas drawn in video pixel space and mapped through the `object-fit: contain`
  rectangle; low-visibility joints fade; layers for the skeleton, hand path (the last 450 ms) and the
  hip and shoulder lines.
* **Results** — `XFactorPanel` leads the Summary tab: the X-factor as one large number beside the
  coil dial drawn at that angle, what it means, research context, then the peak and the release as
  two rows, or "Not measured in this clip" with the reason and the fix. Each value opens its full
  card (confidence, method, limits, what to change) under Advanced stats. `PhaseTimeline` lets the
  user move the three editable moments.
* **Charts** — hand-built SVG (no chart library): confidence-faded segments, event lines with
  staggered labels, crosshair tooltip, click-to-seek, table view for every chart. The series are the
  X-factor with its 3D model check, and the hip and shoulder turn.
* **Design tokens** — CSS variables for light and dark (each chosen, not inverted), theme follows
  the OS unless the viewer picks one. Series colours validated for colour-vision deficiency.
