# Decisions

Short records of the choices that shape BatIQ. Each says what we chose, why, and what it costs.

### D1 — MediaPipe Pose Landmarker (heavy) behind a `PoseEstimator` seam
Runs locally on CPU (no GPU, no third-party upload), gives 33 landmarks with per-joint visibility
and an estimated depth per joint, and has permissive licensing. `num_poses=2` lets us *notice* a
second person instead of silently tracking the wrong one. Cost: single-view 2D accuracy and
occasional left/right swaps, handled by tracking + Viterbi label repair. Swapping in RTMPose or a
3D lifter only touches `pose/`.

### D2 — One playback proxy for analysis and replay
Every upload is transcoded once (H.264, rotation applied, audio and metadata stripped, original
timing kept). Pose runs on that file and the browser plays that file, so a landmark's `t_ms` is the
same clock as `video.currentTime`. This removes the most common cause of drifting overlays
(variable frame rate and rotation metadata handled differently by decoder and browser).

### D3 — Overlay clock from `requestVideoFrameCallback`
The canvas, timeline, charts and HUD read `mediaTime` of the presented frame rather than polling
`currentTime`, and frame stepping walks the real frame timestamps. Falls back to a
`requestAnimationFrame` loop where rVFC is missing.

### D4 — Events from evidence, with first-class uncertainty
No fixed frame indices. Each event has a status (`detected` / `estimated` / `unavailable`), a
confidence, a window, the method and the evidence values. Impact is always *estimated*, from the
hands, because neither the bat nor the ball is tracked. Missing evidence produces an explained `unavailable`, never a forced
guess.

### D5 — Two-stage pipeline so corrections are cheap
`run_pose_stage` (model inference) is stored as `pose.npz`; `run_analysis_stage` is fast and
deterministic. A user's marker correction re-runs only the second stage, keeps the automatic value
for reset, and bumps `revision`.

### D6 — Camera-motion compensation before contact detection
Handheld phone clips drift and pan. Front-foot-down logic needs a ground-fixed frame, so background
optical flow (people masked) estimates a per-frame similarity transform. It snaps to identity on
tripod footage so noise doesn't accumulate.

### D7 — Withhold rather than mislead
Each metric has a confidence floor and a method ceiling (rotation estimates from monocular depth
are capped lower than image-plane angles, knee angles taken from the 3D estimate off square-on are
capped lower still; the X-factor is read from the picture and checked against the 3D model, see D23). Below the floor the value is withheld with the limiting factor named.
Trends include only comparable sessions.

### D8 — LLM explains, never measures
The model receives computed values only and must return JSON matching a strict schema. Server-side
validation rejects: metric keys that weren't measured, drills outside the reviewed library, any
number not present in the payload (beyond small counts), diagnostic or injury-prediction language,
"play through pain", power-score, "optimal X-factor" and causal claims ("more separation will give
you more distance"), claims about bat speed, ball speed or carry, and more than three priority cues. Any failure → deterministic coach, with the reason visible.
Grok is used when `XAI_API_KEY` is set, Claude when `ANTHROPIC_API_KEY` is set, otherwise
deterministic; `BATIQ_FEEDBACK_PROVIDER` forces one.

### D9 — SQLite + in-process worker for the MVP
One process, no broker, restart-safe (job state in the database, interrupted jobs re-queued).
`BATIQ_DATABASE_URL` and the storage adapter are the seams for Postgres and object storage; the
job runner is the seam for a real queue when concurrency matters.

### D10 — Synthetic ground truth instead of claimed accuracy
A parametric batter generator with known moments, coil and swing tests the pipeline end to end,
from every camera position and at 30–240 fps. It is a
test fixture only; the app never shows synthetic data. It validates logic, not pose-model accuracy
on real players. See `validation.md`.

### D11 — Hand-built SVG charts
Every chart needs the same few things — a playhead synced to video, event lines, confidence-faded
segments, click-to-seek, a table view — and they're straightforward in ~300 lines of SVG. No chart
library to theme or ship.

### D12 — Single-user profile with an auth seam
The MVP acts as one local profile; every query is already scoped by `user.id`, and
`deps.current_user` is the only function to replace when adding OIDC or session cookies.

### D13 — A landing page built on real clips, shown honestly
The home page plays real footage (clips filmed for the project, plus freely-licensed public clips)
with the skeleton and key moments the real pipeline produced.
`scripts/make_showcase.py` analyses each clip exactly as an upload would be analysed, then ships a
smaller H.264 copy of the same frames, a poster and a compact JSON (smoothed landmarks, key
moments, which measurements were shown or withheld, or the rejection reason) under
`apps/web/public/showcase/`. The page needs no API and nothing is hand-edited: clips the pipeline
rejects are shown as rejected, with its reason, because declining to guess is part of the product.
The analysed clips double as the Analyze page's one-click samples ("No clip handy? Run a real one"):
the browser uploads the clip through the normal pipeline, so samples need no special API path.

### D14 — Visual language: an analysis desk, not a dashboard template
Cricket-whites surfaces by day and a floodlit near-black by night; one family (Schibsted Grotesk) for
headlines, UI and body, IBM Plex Mono only for timecodes and measured values; one pitch green for what
the system found, ball-red reserved for the decisive moment (impact) and the live marker, and
telestration yellow only for broadcast graphics. Corners are square-cut (2–6 px). Motion has a job:
broadcast-style lower thirds, reveals that run once, press feedback on everything pressable, and
nothing that moves under `prefers-reduced-motion`. Repeated actions (tabs, layers, keyboard stepping)
stay instant. The rules and their reasons live in `DESIGN.md`.

### D15 — Behind the bowler is the view; others are measured the way they allow
*Since D26 the knee, base, head, front arm, timing and hand speed are no longer measured; the view
rules below for the X-factor still hold.*
The X-factor is a rotation about the vertical axis, toward the bowler. A camera behind the bowler
looks straight down that axis of turning, so it sees the hips and shoulders open; a camera square of
the batter sees both lines nearly edge-on, and their angle collapses into depth the pose model can
only guess. So the view is estimated from the clip and decides the method: down the pitch, the
X-factor uses the 3D estimate at full weight; angled, at 0.8; square-on, it is withheld with the
reason and the fix. Square-on still reads the front knee, base width and head straight from the
image; other views take those from MediaPipe's 3D world landmarks with a smaller view penalty
(0.85 + 0.15·view) and a lower cap. Hand speed comes from the image unless the batter is filmed down
the pitch, where the hands move toward the lens and the 3D estimate is used. Cost: the best view for
the X-factor is the worst for the knee and base, so one clip rarely fills every group, and the guide
says which view gives what.

### D16 — A zoomed pose pass when the batter is small
Freely-licensed high-standard footage is mostly filmed from the boundary, where the batter is a small
part of the frame. The pose model looks for people on a downscaled copy of the whole frame and can
miss them. Running the same model on six overlapping tiles finds them. A person cut by a tile edge
inside the frame is dropped, because the overlap shows them whole in a neighbouring tile, and repeats
are merged by joint distance, not box overlap. The pass costs about seven model runs per frame, so it
runs only when the normal pass finds no one or can't tell people apart, or finds a batter under 0.35
of the frame height with no swing, and its result is kept only if it finds a swing. Clips that
already work are never re-run. Results carry an info note (`ZOOMED_POSE`) in the capture check.
Cost: far clips take several times longer, and a small batter's hands are often hidden.

### D17 — Home-page motion borrowed from lumefounders.com
The owner pointed at lumefounders.com and asked for its animations. Its core is one particle field
that re-forms per section as you scroll, so the home page has a "how it reads a shot" journey: a
ball, the ground with the four camera positions (behind the bowler marked best), a real batter's pose
at the top of the backlift with its key moments tagged, an overhead diagram of the X-factor, and the
ring of measurements. It is written directly against WebGL2 (one program, point sprites, five shapes
blended in the vertex shader) rather than three.js. The pose is real pipeline output from a library
clip (`scripts/make_journey.py`); the X-factor shape is a diagram, labelled as one, and shows no
value. Lenis smooths wheel scrolling on the home page only and only for mouse and trackpad. Costs: a
WebGL2 dependency on the home page (without it the chapters read as plain text) and a render loop
while the section is on screen.
*The particle field was retired in D24; the scroll-lit statements, Lenis, the button light and the
pointer trail stay.*

### D18 — The X-factor is a reading, with a picture cross-check
X-factor = hip-line angle minus shoulder-line angle, measured flat (about the vertical), 0 = both
side-on, positive = hips opened further toward the bowler. It is computed from the 3D estimate and,
independently, from the picture itself (how wide the hips and shoulders look, which changes fastest
as they turn when filmed down the pitch). Monocular depth can flip or drift, so confidence falls once
the two readings disagree by more than 8°, and beyond 15° the value is withheld ("3D turn didn't
match the picture"); the card shows the picture reading beside the 3D one. Three readings come
from the series: at the top of the backlift (the one Peploe et al. 2019 related to bat speed), the
peak in the downswing, and how much separation is released by impact. None is graded: research
values (male batters, lab conditions) are shown as context with who was studied, and no "more is
better" wording reaches the UI or the coach (D8). Cost: honest clips often show fewer numbers.
*The measurement half of this was replaced by D23: the picture is now the reading and the 3D
model the check. The three readings and the no-grading rule stand.*

### D19 — The swing is found from the hands relative to the hips, with loose visibility
Filmed down the pitch, a batter's hands move toward the lens and are often hidden behind the body,
so MediaPipe marks the wrists low-visibility right through the downswing; masking them at the usual
threshold found no swing on most real clips. Timing therefore uses a separate, loose-visibility wrist
track (kept only for timing, never for angles), taken relative to the hip centre so a camera pan or a
step doesn't look like a swing, and the larger of the image and 3D speeds. Speeds next to a tracking
gap are discounted, and peaks while the hips themselves move fast are discounted, because a batter
running between the wickets swings the arms too. Impact is placed in a window around the hand-speed
peak. Cost: impact is an estimate (within about 40 ms on synthetic clips, about 30 ms on the checked
real clips), and a hidden swing can still be missed, in which case the moments say so and can be
placed by hand.

### D20 — A library that tells the truth about the X-factor
No freely-licensed, high-standard batting clip filmed from behind the bowler was found: open footage
is broadcast-style square-on or boundary footage, and broadcast footage is off limits. Rather than
show club or stock footage (the owner's rule) or a synthetic batter, the library shows real county
and premier-league shots whose key moments were checked frame by frame, with the X-factor withheld
and the reason on screen ("Needs a camera behind the bowler" square-on; "3D turn didn't match the
picture" on the angled clip). The first clip filmed from behind the
bowler (the owner's own, or a licensed one) goes into `scripts/make_showcase.py` as the clip that
shows an X-factor. Cost: until then, the home page and library can't show an X-factor value on real
footage.

### D21 — A file already in playback form is copied, not re-encoded
Re-encoding a clip costs a little quality every time, and on a batter who is a small part of the
frame that is enough to change what the pose model sees. Re-encoding the Croft sweep's sample file
once more (what every upload did) moved impact from 2202 ms to 2803 ms and lost the front knee; doing
the same to North Middlesex 12 turned it into a `MULTIPLE_PEOPLE` refusal. Even a near-lossless copy
(CRF 8) flipped both. So an upload that is already H.264 yuv420p in MP4/MOV, upright, 1280 px or
less on its long side, starting within 0.2 s of zero and with no trim asked for has its video track
copied into the proxy (audio and metadata still stripped) instead of being encoded again. The
library's "Run a real one" samples now give exactly the library's result. Cost: a second code path
in `video.normalize` (tested in `tests/test_video.py`); a phone clip with a long keyframe interval
that qualifies keeps it, so frame stepping on it can be a little slower.

### D22 — The capture grade prefers the view that gives the X-factor
The grade's view term came from bowling, where square-on was the best view. For batting the best
view is down the pitch, so the grade now uses `fit = 1 − 0.5·view` (1 down the pitch, 0.5
square-on). It is still only a nudge (0.875 to 1.0 before the exponent), because every view is
accepted and measures something.

### D23 — The X-factor is read from the picture; the 3D model only checks it
Until analysis 2.0 the X-factor came from the pose model's 3D landmarks and was withheld when a
picture-based reading disagreed by more than 15°. On every real clip filmed down the pitch or at an
angle it was withheld. Tracing the frames showed why. The model's single-camera depth was wild (hips
"129° open" at the top of the backlift on one clip), and the picture reading itself was skewed,
because it took each line's full width from the 3D model too. On the cleanest down-the-pitch clip
the old picture reading said 58°, the 3D model 29°, and the frames about 25°.

Now the picture is the measurement: θ = asin(w / W) per line, signed by the left-right order of its
points, with the opening side taken from the swing itself. W comes from the frame where the line
turns square to the camera (its width peaks and falls), or else from the batter's own proportions
in the model, or from typical ones. That is the method the research notes already recommended for
this view (§4.4). Filmed down the pitch, it is most sensitive exactly where the top-of-backlift
X-factor lives, and the camera's offset cancels out of the difference. The 3D estimate still runs
and is shown dashed. Disagreement lowers confidence (0.75 at 30°, 0.5 at 60° or more, where one of
the two has usually lost a joint) but never withholds a value on its own.

On the same clip the X-factor now reads 23.5° at the top and 25.4° at its peak, against 29° and 28°
from the 3D model and 17.6 ± 8.3° and 25 ± 6° in the lab studies. On the synthetic batter every
camera from 0° to 40° off the line, from either end and for both hands, is within 3°, and 5 cm of
3D noise doesn't move it. This changes values, so `ANALYSIS_VERSION` went to 2.0.0 and trends
don't join older sessions.

### D24 — Its own look: a lab notebook built around the coil
The first BatIQ was BowlIQ recoloured, and the owner found it "exactly like Bowl IQ which is boring".
The redesign keeps the product and changes the identity. The type is Newsreader for headings and IBM
Plex Sans and Mono for the rest, instead of a condensed display face. The pages are warm paper by day
and blue-black ink by night, with square corners and ruled sections. Only two colours carry meaning,
and they are the coil: ultramarine for the shoulders and the main action, vermilion for the hips and
the X-factor wedge. The motif is the coil seen from above inside a protractor ring (`CoilDial`). It is
the logo, the hero's inset, the pinned diagram that turns through stance, the top of the backlift and
impact as the statements scroll past, and the closing band. Phones get a floating square dock with
Analyse as its own block; desktop gets a masthead.

BowlIQ's particle field is retired (D17). The Lume techniques that aren't BowlIQ's signature stay:
statements that light up word by word, one pinned shape that changes per section and holds still
while it's read, Lenis wheel smoothing, the light on the main button, the pointer trail and still
diagrams under reduced motion. `scripts/check_design.py` now fails on any rounded corner and on
BowlIQ's colours and signatures. Cost: a second visual language to maintain if the two apps ever
share components.

### D25 — Practice clips that read the X-factor join the library
The library was match footage only, at county or premier-league standard or higher, and none of it
can show an X-factor: open footage of good cricket is filmed from the boundary, and the X-factor
needs a camera near the line of the pitch. The owner was clear that without an X-factor the app has
no point. A search aimed at that view found only club and stock practice footage. Two practice clips
give an X-factor the pipeline is sure enough to show (23.5° and 23.3° at the top of the backlift),
with the moments and the hip and shoulder lines checked by eye and the 3D estimate within 6°. They
are in the library as nets clips with "junior practice" in the setting. Clips that read the X-factor
come first, carry the value on their card, and have a filter of their own. The home hero opens on one
and draws its dial at the measured angle, labelled "measured on this clip". The rule-based coach
leads with the X-factor when it is shown. Other club and stock clips stay in the evaluation set only.
Analysis 2.0's 3D check was tightened at the same time (0.5 at 60° apart), after a clip filmed from
behind showed a −7° reading made from collapsed hips. Cost: the library mixes match and practice
footage, and the X-factor examples are juniors at nets, not elite hitters. The owner confirmed
keeping them in the library on 2026-11-21.

### D26 — Only the X-factor: the other six measurements are gone (analysis 2.1)
The owner found the app "a bit too confusing" and asked for "the x factor, and at most 1-3 more".
Analysis 2.1 keeps three readings, all of the X-factor: at the top of the backlift (the headline),
its peak in the downswing, and how much is released by impact. Front-arm extension, downswing
time, peak hand speed, base width, the front knee and head movement were removed from the analysis,
the API, the coach, the drill library and every page, along with their charts and the front-knee
angle drawn on the replay. The two extra readings were chosen over the front arm (the research's
second link to bat speed) because they come from the same camera position as the X-factor and are
measured on both library clips that read it; the front arm was not measured on any library clip.
The Summary tab now opens on an X-factor panel (the value, the coil dial drawn at that angle, what
it means, research context, then its peak and release); on a phone it comes before the replay. The
X-factor values themselves are unchanged (identical on every library clip), so 2.1 stays
comparable with 2.0 in trends. Results saved by older analyses keep their stored values, but the
API serves only today's three and the coach reads only those. Cost: square-on clips, including both
match clips in the library, now show no measurement at all, only why and how to film the next one.
