# Capture guide

The analysis is only as good as the clip. The same guidance appears in the upload flow
(`apps/web/src/components/analyze/guide.ts`).

## One shot, from behind the bowler

* Stand behind the bowler's end, on the line of the pitch, with the phone at about hip height so the
  batter faces it. That's the view that measures the X-factor.
* Keep the batter's whole body, feet included, in frame from the stance to the end of the
  follow-through.
* Hold the phone steady: a tripod, a fence or a bag helps. No panning or zooming. Landscape keeps the
  whole swing in frame more easily.
* 60 fps or more, so the top of the backlift lands on a frame.
  Upload the clip as the phone recorded it, not a slowed-down export.
* One batter, the biggest person in frame, in decent light. Nets work if the mesh doesn't hide them.
  If the batter is under about a third of the frame height, the app warns you and may read the pose
  from zoomed sections of each frame, which takes longer.
* Trim from the stance to the follow-through: 2–6 s is recommended, 1–12 s is accepted.
* Set your batting hand in Settings. On Auto it is worked out from the stride; if the clip can't show
  it, right-handed is assumed.

Against a bowling machine or throw-downs the X-factor may differ from a live bowler.

The upload form asks where the camera was: **Not sure** (default), **Behind the bowler**,
**Angled**, **Square-on** or **Behind the batter**. It's optional and stored with the session; the
analysis always works the view out from the footage.

| Camera position | What it measures |
|---|---|
| Behind the bowler (best) | All three X-factor values, read from the picture at full weight |
| Behind the batter | Read the same way as behind the bowler: both are "down the pitch" |
| Angled | The X-factor at lower confidence |
| Square-on | No X-factor: the hips and shoulders turn toward and away from the lens, where one camera can't check the turn |

Details in [metrics.md](metrics.md#camera-views).

## Files

* MP4, MOV, M4V, WebM, MKV, OGV; up to 400 MB and 120 s before trimming; at least 15 fps.
* You pick the section in the browser. The file is uploaded whole and the server cuts the playback
  copy to that section, so only the selected section is analysed. If the browser can't preview the
  file (often HEVC from iPhones), the whole clip is analysed, so keep it under 12 s and to one shot.
* The upload becomes a playback copy with audio, location and other container metadata removed
  (re-encoded, or copied as it is when it is already an untrimmed H.264 file of 1280 px or less). The original is deleted unless you choose to keep originals in Settings.

## What happens with a poor clip

| Problem | What you'll see |
|---|---|
| Other people in view | The person swinging both hands together at speed is tracked; a bowler, keeper, umpire or non-striker is ignored. `MULTIPLE_PEOPLE` only if someone else is nearly as plausible, such as a batter in the next net |
| Slow-motion export | `IMPLAUSIBLE_TIMING` when the downswing takes over 0.9 s: key moments and values withheld. Upload the original file, or mark the moments yourself |
| No one detected / batter too small | `NO_PERSON_DETECTED`, or an `ATHLETE_SMALL` warning and a zoomed pass (`ZOOMED_POSE`). Move closer or improve the light |
| Too short / long, too few fps | A specific limit and how to fix it |
| Filmed square-on | Analysed. The X-factor is withheld with "Needs a camera behind the bowler", and the coaching says where to film from |
| Filmed at an angle or down the pitch | Analysed. An info note names the view |
| Panning or shaking | Compensated using the background (`CAMERA_PANNING`, `CAMERA_MOTION`); confidence reduced |
| Hands hidden behind the body | The swing is still timed from the pose model's estimate of the wrists; you can place the key moments yourself on the timeline |
| No stride (played from the crease or off the back foot) | Front foot down is reported as not found; the line to the bowler comes from the stance |
| Batting hand unclear | Right-handed is assumed, with a note. Set it in Settings |

When the clip limits the analysis (poor quality, an unknown view, or two or more of the three
X-factor values withheld), the coaching suggests filming from behind the bowler's end on a tripod, steady, at 60 fps
or more, with the whole body and bat in frame from the stance to the follow-through.
