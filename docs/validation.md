# Validation status

**BatIQ has not been validated against motion capture, force plates or expert-labelled video.**
Values are approximate estimates from one 2D video. The product says so on every results page and on
the Methods page, and it must not claim accuracy until a labelled evaluation set exists. In
particular, **the X-factor has been read on only two real clips**, both junior nets practice filmed
from in front, and checked by eye and against the pose model's 3D estimate, not against a reference
(section 2). No freely-licensed match clip filmed from behind the bowler exists.

What *has* been checked:

## 1. Synthetic ground truth (automated, `make test-py`)

`batiq_analysis.synthetic.batting_swing` generates a parametric batter playing a lofted straight
drive with known moments (top of the backlift at 950 ms, front foot down at 1010 ms, impact at
1190 ms) and a known coil: pelvis and thorax turn on their own profiles, with depth, so the X-factor
at every frame is known. It is a test fixture only; the app never shows synthetic data.
`services/analysis/tests/test_synthetic_pipeline.py` asserts:

| Check | Cases | Tolerance |
|---|---|---|
| Top of the backlift detected, impact estimated | five camera positions (behind the bowler, behind the batter, square-on from either side, angled) × right- and left-handed | ±40 ms of truth |
| Front foot down | same | ±45 ms |
| X-factor at the top, peak X-factor | cameras at 0°, 15°, 30°, 40°, 150° and 180° from behind the bowler × both hands | ±3° |
| Separation released by impact, X-factor at impact | same | ±4° |
| The 3D model check agrees with the picture value | same | ±3° |
| X-factor follows the true coil | 5°, 12°, 25° and 40° at the top | ±3° |
| Frame rate and noise | 30, 60, 120 and 240 fps with 1 px landmark noise and 6 mm depth noise | moments ±35 ms (±50 ms at 30 fps), X-factor ±5° |

Robustness cases:

* **Square-on never gives an X-factor**: filmed square of the batter from either side, all three
  X-factor values are withheld with the camera reason.
* **The picture is the measurement**: when the 3D turn is corrupted by 25° so it disagrees with
  the picture, the X-factor still matches the truth within 3° and only the 3D-check confidence
  factor drops; with 5 cm of noise on every 3D landmark it stays within 4° (D23).
* **Mirrored depth** (the pose model flipping front and back) doesn't change the X-factor; the
  3D check is flipped back and the flip is recorded in the details.
* **Never a power score**: X-factor payloads carry research context, not a grade, and the series
  stays a relative angle (−180° to 180°) even when tracking spins.
* **Occluded front foot** withholds front-foot-down with a reason while the swing and the X-factor
  are still measured.
* **Other people**: the batter is chosen over a bigger static figure or a walking fielder; two
  people swinging at once is refused with `MULTIPLE_PEOPLE`.
* **Slow-motion exports** withhold every key moment with a reason that names slow motion.
* A stated batting hand that contradicts the motion is reported, not silently overridden; user
  corrections re-run the metrics and keep the automatic value; analysis is deterministic.

Pure geometry has unit tests for normal and degenerate inputs, and the coaching validator has tests
that reject injury, "play through pain", "optimal X-factor", "more separation gives more distance"
and bat-speed claims (`services/api/tests/test_feedback.py`).

This shows the **logic** is correct for clean input. It says nothing about how well the pose model
tracks real batters, which synthetic skeletons skip.

## 2. Real footage (manual, `make eval`)

`scripts/eval_clips.sh` runs the analysis CLI over freely-licensed clips kept outside git. Every clip
found in the search is listed in `data/raw-clips/sources.tsv` with its licence, competition level,
shot times and camera view (see `data/README.md`).

**What the search found.** No freely-licensed batting clip at international, franchise, county,
university or premier-league 1st XI level is filmed from behind the bowler. Open footage of good
cricket is filmed from the boundary, square of the pitch or angled, by spectators; broadcast footage
is off limits. A second search aimed only at clips within about 40° of the pitch line went through
Wikimedia Commons (447 videos' metadata, 99 club-match thumbnails screened, 14 downloaded), Pexels
(about 150 screened, 16 downloaded), Flickr's CC-licensed videos (copies of the Commons uploads),
Pixabay and Mixkit (nothing usable under an approved licence) and the Internet Archive (broadcast
re-uploads or non-commercial licences only). Everything near the line was club cricket or stock
practice footage. Two practice clips give an X-factor the pipeline is sure enough to show, and both
are now in the library as nets clips, labelled as practice (D25); the high-standard match clips can't
show one.

### High-standard clips

Key moments were checked by eye on frame-by-frame contact sheets and zoomed frames. Times are from
the start of the trim. "Shown (of 9)" counts are from analysis 2.0, which measured nine values;
analysis 2.1 keeps only the three X-factor readings (D26), so these match clips now show none.

| Clip (trim) | Footage | Outcome | Key moments | Shown (of 9) | Library |
|---|---|---|---|---|---|
| North Middlesex v Hampstead 12 (4.8–8.6 s) | Middlesex Premier League 1st XI, square drive, from the leg side behind square | analysed | top of the backlift 2567 ms; impact 2800 ms against about 2830 ms on the footage (one frame early); front foot not found | 2 (base width, front knee; both low confidence) | yes |
| Steven Croft (6.8–10.2 s) | Lancashire v Durham, county T20 2012, sweep, square-on from the boundary | analysed | top of the backlift 2102 ms; impact about 2.2 s; front foot down 1768 ms (estimated) | 1 (front knee ≈ 162°, matching the zoomed frames) | yes |
| Steven Croft (26.6–29.6 s) | same match, drive | analysed | top 1702 ms and impact 1935 ms look right on the contact sheet | 0 (the batter is too small for any value to pass) | no |
| North Middlesex v Hampstead 22 (2.6–5.6 s) | same match, angled | analysed, but the bowler fills the frame and is tracked instead of the batter | not trusted | – | no |
| North Middlesex v Hampstead 03, 83 | same match, keeper and umpire close to the batter | rejected `MULTIPLE_PEOPLE` (0.02, 0.14) | – | – | no |
| Adam Gilchrist, MCG 2007 | international, 320×240, 24 fps | analysed; no swing found | withheld | 0 | no |
| Samit Patel, 2011 | international, 15 fps | rejected `LOW_FRAME_RATE` | – | – | no |
| Eoin Morgan, Old Trafford 2011, first ball (17.6–21.0 s) | England v Sri Lanka ODI, from the stands behind square | analysed, but the person followed is a fielder walking in near the camera (0.73 selection confidence), not Morgan, who is about 5% of the frame | not trusted | – | no |
| Eoin Morgan, second ball (37.2–40.8 s) | same | analysed with the zoomed pass; selection confidence 0.22 | not checked | 0 | no |
| Glamorgan v Lancashire, Colwyn Bay 2015 | County Championship, wide from fine leg | rejected `NO_PERSON_DETECTED` (batter found in 14% of frames) | – | – | no |

Neither clip shows an X-factor. The Croft clip is square-on, so it's withheld with "Needs a camera
behind the bowler". North Middlesex 12 is angled and the picture reads about 13° at the top of the
backlift, but it's withheld because the batter's tracking is uncertain (the keeper stands close and
six people are tracked), so the confidence is 0.03.

### Practice clips that read the X-factor (in the library)

Moments and the hip and shoulder lines were checked by eye on contact sheets at each moment.

| Clip (trim) | Footage | X-factor (top · peak · released by impact) | 3D model check | Notes |
|---|---|---|---|---|
| Pexels 15172075, "Nets drive, from in front" (3.4–6.6 s) | junior practice, 60 fps, from in front near the line | 23.5° · 25.4° · 45.2°, confidence 0.60 | 29.0° at the top | top 1367 ms and impact 1700 ms right on the frames; full widths from the frame where each line turns square |
| Pexels 40800361, "Nets flick, from the bowler's end" (3.4–6.0 s) | junior nets, 24 fps, from the bowler's end, 20–35° off the line | 23.3° · 29.7° · 44.5° (low confidence), confidence 0.47 | 22.5° at the top | impact placed one frame (42 ms) after contact; the batter's other three shots in the clip are withheld because 24 fps leaves the top of the backlift too uncertain |

Both sit inside the range the lab studies report at the top of the backlift (17.6 ± 8.3° in men),
which is context, not a check: neither batter has a reference measurement.

### Evaluation-only clips (club, seniors and stock footage)

These are below the library's standard and are kept only to exercise the pipeline. Their key moments
have **not** been checked frame by frame unless the notes say so, so the outcomes below show what the
pipeline does with them, not that it is right.

| Clip | View found | Key moments | Shown (of 9) |
|---|---|---|---|
| Pexels 38997477 (nets, 60 fps) | angled | all five | X-factor at the top 4.2°, peak 10.2° (full widths from typical proportions, so lower confidence); the impact time sits only 117 ms after the top and right on front foot down, so treat it as unchecked |
| Pexels 40799387 (junior nets, 24 fps, straight down the net lane) | down the pitch | none on a big drive; four on two other shots | the drive's hand speed peaks at 1.75 body heights a second at 24 fps, under the 2.0 swing threshold, so no swing is found; the other shots read 5° and −5° at low confidence |
| Pexels 40799662 (same nets, 24 fps, 30–40° off the line) | angled | four or five | X-factor withheld: the top of the backlift too uncertain |
| Pexels 36188658 (recreational, 60 fps, from behind the batter) | angled | all five | −7.1° at the top was shown until analysis 2.0's 3D check was tightened: from behind, the pose model collapses the hips to a point at the top (checked by eye), the 3D estimate disagrees by 56°, and it now lands as low confidence |
| Pexels 38997477, later shots | angled / down the pitch | four or five | one is a hold-the-finish drill that the pipeline takes for a swing (−15.7°, not a real reading); one has no clear turn; one is low confidence |
| Epping Foresters v London Serendib 051 (club, 30 fps) | down the pitch | four | 23.5° at low confidence; the top of the backlift sits about 0.5 s late and the batting hand reads left-handed |
| Other Epping Foresters clips 009, 025, 050; Pexels 36088016 (behind the keeper) | angled / down the pitch | four or five | low confidence or withheld; the keeper hides the legs on 36088016 |
| Pexels 32543231 (nets, 30 fps) | angled | all five | 1 |
| Hatfield Heath 4, 6 (club, 25 fps) | square-on | four each | 1 each |
| Bohemians 65, 66; High Beach 87 (club hook shots) | square-on / angled | four or five | 0–2 |
| Buckhurst Hill 06, 77 (club) | angled / down the pitch | three / all five | 0–1 |

### What changed because of real footage

The first batting detector looked for the hands with the usual visibility threshold and found no
swing on most real clips: filmed down the pitch or from the boundary, the hands go behind the body
or toward the lens for the whole downswing. It now uses a separate loose-visibility hand track for
timing only, measured relative to the hips, with peaks discounted next to tracking gaps and while
the batter is running (D19 in `decisions.md`). That moved North Middlesex 12 from impact 700 ms late
(placed while the batter ran) to one frame early, and found the swing on the Croft sweep and
Hatfield 6, where none had been found, with the synthetic tolerances unchanged.

### How sensitive these clips are

The library clips sit close to the pose model's limits. Analysing the Croft sweep's sample file
directly gives the library's result (top 2102 ms, impact 2202 ms, front knee 162°); re-encoding it
once more first, as uploads used to, moved impact to 2803 ms and withheld the front knee, and North
Middlesex 12 was refused with `MULTIPLE_PEOPLE`. A near-lossless re-encode (CRF 8) flipped both too.
Uploads already in playback form are now copied rather than re-encoded (D21), so a sample run
matches the library exactly, but the underlying point stands: on footage this marginal, small pixel
differences can move a key moment by hundreds of milliseconds. A clip filmed to the capture guide
(the batter a third of the frame or more, 60 fps) is the real fix.

Reading this honestly:

* The gating works: unsuitable clips are rejected with a specific fix, or analysed with values
  withheld and the reason shown, rather than producing confident numbers.
* Key-moment placement has been checked on the four library clips, but no angle has been compared
  against a reference, and **no real clip meets the capture guide** at match standard. The two X-factor
  readings agree with the pose model's 3D estimate within 6° and look right on the frames; that is
  the strongest real-footage evidence so far, and it is not a validation.
* 24 fps footage rarely gives an X-factor: the top of the backlift falls between frames. The capture
  guide's 60 fps matters.

## 3. What a real validation needs

1. 30–50 shots filmed to the capture guide (behind the bowler, at ≥ 60 fps, 120 fps for timing),
   plus the same shots from angled and square-on positions, from batters of mixed height,
   handedness and level, with consent for evaluation use.
2. Frame-accurate expert labels for the top of the backlift, front foot down and impact (from
   audio or a high-speed side camera); a second labeller on a subset for inter-rater agreement.
3. A reference for the X-factor: synchronised marker-based motion capture for a subset (the
   Loughborough set-up in Peploe et al. 2019 used an 18-camera Vicon system at 250 Hz), or at minimum an
   overhead camera or IMUs on the pelvis and thorax.
4. Report per-metric bias and limits of agreement (Bland–Altman) for each camera view, event
   timing error in ms and frames, and the rate of correct withholding; then set confidence floors,
   the 3D model check thresholds (12° and 30° today) and view factors from that data instead of
   today's conservative defaults.
5. Include women batters and set any research context from women's data (Alway et al. 2022),
   never from men's.
6. Re-run the evaluation for every analysis-version change; only sessions with the same analysis
   version are compared in trends.
