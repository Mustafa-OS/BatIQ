# Phases and metrics

The canonical definitions live in code (`services/analysis/batiq_analysis/metrics/definitions.py`)
and are served at `GET /api/v1/metrics/definitions`; the web app's **Methods** page and every metric
card render from that endpoint, so this file is a readable summary, not a second source of truth.

Every metric carries: value or `null`, unit, the event/window it was sampled at, a 0–1 confidence
with its factors, `availability` (`available` · `low_confidence` · `unavailable`), the reason when
unavailable, a method label and version, its limitations, the camera views that can produce it and
published lab values for context. A metric below its confidence floor is **withheld**, never shown
as a number.

## Measurement methods

| Method | Meaning |
|---|---|
| `2d_image_plane` | Measured in the image. Used for the X-factor filmed down the pitch or at an angle, where the hips and shoulders turn toward and away from the lens and their apparent width gives the turn. |
| `2d_stabilized` | Image measurement after camera-motion removal, normalised by the batter's apparent body height (BH). |
| `monocular_3d_estimate` | Uses MediaPipe's 3D world landmarks. Treat as a **projected estimate**. Used as the X-factor's check, never its value. |

## Events

The bat and ball are not tracked. The hands (the midpoint of the wrists) carry the swing.

| Event | Detection evidence | Status |
|---|---|---|
| Setup | Quietest 200 ms of hand movement, ending at least 150 ms before the top of the backlift | detected |
| Top of backlift (`downswing`) | Hands' highest point in the 1.2 s before the swing's speed peak, moved to the slowest hand movement within ±80 ms of it: the turn from lifting the bat to bringing it down | detected |
| Front foot down (`ffc`) | Onset of the front foot's stance at impact, if the foot stepped there: it must have moved from where it stood at setup and landed after setup and before impact. If the image doesn't show a landing (filmed down the pitch, the stride runs toward the lens), it comes from the 3D feet instead: the moment the front ankle stops moving away from the back ankle. A shot played without a stride (from the crease, or off the back foot) reports it as not found | detected, or estimated from 3D |
| Impact (est.) | Hands' lowest point from 100 ms before to 160 ms after the hand-speed peak, and at least 60 ms after the top. If the hands stay level, as in a pull or a cut, 25 ms after the peak. Window ±40 ms, or ±2 frames if that is longer | **estimated** (no bat or ball tracking) |
| Follow-through | Window from impact until hand speed falls below a quarter of its peak (or the clip ends). Not found if the clip ends within 100 ms of impact | window |

The top of the backlift, front foot down and impact can be moved on the timeline
(`PATCH /sessions/{id}/events`). The top and the front foot must stay before impact; the front foot
may land before or after the top. Front foot down helps set the line to the bowler (see
[Reading the X-factor](#reading-the-x-factor)); no value is sampled at it.

### Finding the swing

The swing is the peak speed of the hands, measured relative to the hips so a camera pan or a step
doesn't look like one. Filmed down the pitch, the hands move toward the lens and are often hidden
behind the body, so the pose model marks the wrists low-visibility through the downswing. Timing
therefore uses a separate wrist track kept down to a much lower visibility (0.02 instead of 0.2),
and takes the larger of the image speed and the 3D estimate's speed. That track is used only to find
the swing, never for a measured value. Each frame's speed is then weighted:

* **grip** — higher when the wrists are close together, as on a handle;
* **running** — discounted when the hips move faster than 0.7 BH/s and ignored from 1.3 BH/s,
  because a batter running between the wickets swings the arms too;
* **edge of a gap** — within 150 ms of a tracking gap or the end of the clip, speeds come from
  one-sided differences and spike, so they count for as little as 30%.

If the hands' speed at the chosen peak is under 2 BH/s, no swing is reported: a defensive push or a
slow-motion replay stays below it.

### Batting hand

The batting hand in Settings (Auto, Right or Left) wins when set. On Auto it is inferred from the
stride (the foot that steps is the front foot; a right-hander leads with the left) or, more weakly,
from which hand sits on top of the handle at setup. If neither is clear, right-handed is assumed and
a note says so. If the profile disagrees with a clear stride, the profile is used and a note says so.
The batting hand decides which side is the front and the sign of every rotation.

### Real-time check

The top of the backlift to impact takes about 120–450 ms in a real-time drive or slog. Outside that
range both moments lose confidence, and a front foot landing more than 450 ms before or 200 ms after
the top loses confidence too. Over 900 ms the moments found cannot be one real-time swing: the top,
front foot, impact and follow-through are withheld, every metric is withheld ("Not real-time
footage") and a critical `IMPLAUSIBLE_TIMING` warning explains why. Slow-motion exports cause this:
their timestamps are not real time. A clip slowed less than that is not flagged: the X-factor is
unaffected, though the moments' timing reads long. Moments the user marks on the timeline skip the
check.

## Metrics

Three readings, all of the X-factor (decision D26). The results page leads with the first
(`apps/web/src/components/results/XFactorPanel.tsx`).

| Metric | Unit | Window | Formula | Method |
|---|---|---|---|---|
| X-factor at the top of the backlift | ° | Top of backlift | X = θ_hips − θ_shoulders, θ = asin(w / W) | 2d_image_plane (apparent width) with a 3D model check; down the pitch or angled only |
| Peak X-factor in the downswing | ° | Top → impact (est.) | X_max = max X(t) | as above |
| Separation released by impact | ° | Peak → impact (est.) | R = X_max − X(impact) | as above |

α = s · ∠(line to the bowler → back-to-front line), s = +1 right-handed, −1 left-handed. The front
side is the side nearer the bowler (left for a right-hander).

Each value comes with details: the hip and shoulder angles and the 3D model's reading (X-factor), how
long after the top the peak came and how much it grew (peak), and the X-factor at impact (released).
The charts show the X-factor with its 3D model check, and the hip and shoulder turn.

Analysis 2.0 also measured front-arm extension, downswing time, peak hand speed, base width, the
front knee and head movement. Analysis 2.1 removed them so the app shows the X-factor and nothing
that competes with it.

### Reading the X-factor

**Convention.** Seen from above, each line (back hip → front hip, back shoulder → front shoulder)
is measured from pointing at the camera, which is side-on as in the stance when filmed down the
pitch; + = turned open. X-factor = hips − shoulders: positive when the hips have opened further than
the shoulders, negative when the shoulders have turned past the hips. Filmed at an angle, the
camera's own offset is in both angles and cancels out of the X-factor.

**How it is read from the picture** (decision D23). Filmed down the pitch, both lines start out
pointing at the lens. A line of full width W, turned θ from pointing at the lens, looks w = W·sin θ
wide, so θ = asin(w / W), with the left-right order of its two points giving the side. Near
pointing-at-the-lens, which is where the hips and shoulders are at the top of the backlift, each
degree of turn changes the width the most, so this view is the most precise one camera has.
Widths are shares of the batter's apparent height, so zoom and the stride toward the camera cancel.

* **Which way is opening.** From the top, the hips and shoulders turn open through the downswing,
  so their widths move toward the opening side over the first 60% of it (trusted less for a line
  that starts near square). If the swing doesn't show it (a block or a leave), the direction of the
  pose model's 3D turn decides it, at lower confidence; if that doesn't either, the X-factor is
  withheld ("Turn not clear in the picture").
* **Full width W.** When a line turns square to the camera during the clip (its width peaks, then
  falls as the body keeps opening), that peak *is* its full width, and angles carry on past 90°
  after it. A line that never turns square takes its width from the batter's own proportions in the
  pose model (never narrower than the widest frame seen, at most 20% wider), or from the other line
  through the model's hip-to-shoulder ratio. Widths no body has fall back to typical proportions
  (hips 0.128, shoulders 0.21 of the batter's height, measured on real clips), at lower confidence.
* **Left/right swap.** Before impact, a separation over 60° is a left/right mix-up, not a body
  position; that moment is withheld ("Left and right got mixed up").
* **3D model check.** The pose model's 3D landmarks give a second X-factor (lines flattened onto the
  ground against the line to the bowler from the stance; a mirrored depth is flipped back from the
  swing). It is shown dashed on the chart and in the details. Up to 12° of disagreement costs
  nothing; from 12° to 30° the factor falls to 0.75, and on to 0.5 at 60°, where one of the two has
  usually lost a joint (a hip pair seen from behind collapsing to a point, say). It never withholds
  a value on its own: the model's single-camera depth is off by about as much as the X-factor itself
  (research notes §4.3), and the picture is the measurement.

**What it is and isn't.**

* It is a reading of how the hips and shoulders turn, not a power score. More is not better, there
  is no optimal value, and nothing in the app or the coaching grades it.
* It is a video estimate from one camera, not the lab X-factor. Labs track the pelvis and thorax
  with skin markers; the app reads hip and shoulder landmarks from the picture, which trunk lean,
  loose clothing and the arms or bat crossing the hips can move by several degrees. Compare swings
  filmed the same way.
* Values against a bowling machine or throw-downs may differ from a live bowler.
* If you have back pain, don't chase a bigger turn; speak to a physio or coach.

**Research context.** Marker-based lab values, shown as context with who was studied. They are never
targets, and one sex's values are never applied to another. Full citations are in
`definitions.py` and [research/x-factor.md](research/x-factor.md).

| Study | Who | Values |
|---|---|---|
| Peploe et al. 2019 | 20 male batters, club to international | Mean max X-factor 25 ± 6°. X-factor at the top of the backlift explained 28% of the difference in max bat speed between batters: an association between players, not proof that changing one batter's separation adds bat speed |
| McErlain-Naylor et al. 2021 | 15 men and 15 women, university to international | Top of the backlift: men 17.6 ± 8.3°, women 12.4 ± 10.1°. Peak: men 24.9 ± 6.8°, women 19.3 ± 7.6°. Released by impact: men 23.3 ± 7.2°, women 19.6 ± 8.3°. No clear difference in torso rotation between university and international batters |
| Alway et al. 2022 | 6 elite women | Top of the backlift ≈20° against fast bowling, ≈17° against spin. X-factor at impact −7 ± 7°: the shoulders had turned past the hips |

### Not measured

Bat speed, ball speed, carry, launch angle, where the ball met the bat and wrist uncocking all need
the bat or ball tracked, which a phone clip rarely allows. Front-arm extension, the second technique
link to bat speed in Peploe 2019, was measured until analysis 2.1 but is no longer shown (D26).

### Withheld values

Every withheld value carries `unavailable_reason` (the full reason), `unavailable_title` (a short
headline such as "Needs a camera behind the bowler", "The top of the backlift wasn't found", "3D turn
didn't match the picture", "Not real-time footage", "Frame rate too low to time it") and
`unavailable_fix` (what to change next time). The headline comes from the limiting confidence
factor, or from what could not be computed (`metrics/common.py: explain_unavailable`). Each
definition lists the camera `views` that can produce it, so the app can say which positions work:
the three X-factor values list down the pitch (`end_on`) and angled (`oblique`). Results saved before headlines existed get one from their reason text when served.

## Camera views

Every camera angle is accepted. `quality.py` scores the view from the batter's stance: how close the
3D stance line (back ankle → front ankle) lies to the image plane, how far apart the feet look across
the image, and how wide the hip line looks compared with its widest in the clip. The weighted score is
a 0–1 `view_suitability` (1 = square of the batter) and a label:

| Label | Shown as | Meaning | Quality note (info) |
|---|---|---|---|
| `side_on` | Square-on | Camera square of the batter, side-on to the action: suitability ≥ 0.75 | `SIDE_ON_VIEW` |
| `oblique` | Angled | Suitability ≥ 0.2 | `ANGLED_VIEW` |
| `end_on` | Down the pitch | Behind the bowler or behind the batter: below 0.2 | `FRONT_OR_BEHIND_VIEW` |
| `unknown` | Unknown view | The stance wasn't clear enough to judge | `VIEW_UNCERTAIN` |

The label `side_on` describes the camera, not the batter. The app shows it as "Square-on" so it
isn't confused with the batter's side-on stance (0° in the X-factor convention).

The label decides how each value is measured:

| Measurement | Square-on | Angled | Down the pitch |
|---|---|---|---|
| X-factor (all three) | withheld: the hips and shoulders turn across the picture, where their width barely changes with the turn | picture width, view factor 0.8, 3D model check | picture width, view factor 1.0, 3D model check |

An `unknown` view is measured as angled, except the X-factor, which is withheld with its own reason
(the camera angle couldn't be worked out, so it isn't known whether the hips and shoulders were filmed turning toward the lens).

The view also enters the capture grade, but only as a nudge and the other way round: for batting the
best view is down the pitch, so the grade uses `fit = 1 − 0.5·view` (1 down the pitch, 0.5 square-on)
and `view_term = 0.75 + 0.25·fit`. The capture panel shows the view as a label, without a meter.

## Confidence

Confidence multiplies independent factors, each 0–1, and is capped per metric. The card shows the
breakdown:

* **visibility** — model visibility of the joints the metric uses around its moment, mapped from
  0.30 → 0 to 0.85 → 1;
* **view** — camera-view suitability for that measurement (see [Camera views](#camera-views));
* **sampling** — frame rate. For speeds and timing it is 1.0 at 100 fps and above, 0.92 from 50 fps,
  0.8 from 28 fps, 0.6 from 20 fps and 0.4 below. For a body angle sampled at a moment it is 1.0 at
  24 fps and above, falling to 0.7 at 15 fps: coarse timing is already charged through the moment's
  confidence and the stability term, so only blur and coarser pose updates remain;
* **event** — 0.5 + 0.5 × the confidence of the moment(s) the value is sampled at;
* **stability** — local jitter of the signal around the moment, plus how fast it changes across the
  moment's timing window;
* **turn direction**, **width calibration** and the **3D model check** for the X-factor, and
  **selection** when another person was nearly as likely to be the batter.

| Metric | Floor | Cap |
|---|---|---|
| X-factor at the top, peak X-factor | 0.25 | 0.6 |
| Separation released by impact | 0.25 | 0.5 |

Below its floor a value is withheld. Within 0.15 above the floor it is `low_confidence` and shown with
≈ as a rough estimate. The caps mean an X-factor value never reads as high confidence. Trend tooltips
name the bands: High ≥ 0.75 · Moderate ≥ 0.55 · Low ≥ 0.30 · Very low below.

## Comparability (trends)

A session joins a trend only when it is complete, analysed with the same major analysis version and
of at least fair quality. Excluded sessions are listed with the reason. A different camera view never
excludes a session; it is shown as a note ("Filmed down the pitch", "Filmed at an angle", "Filmed
square-on (no X-factor)"). Sessions filmed from the same spot compare best. Low-confidence points
are drawn hollow.
