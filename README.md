# BatIQ

Film one cricket shot on your phone and BatIQ measures your X-factor: how far your hips have turned ahead of your shoulders at the top of the backlift. Lab studies link it to how fast the bat swings.

Next.js · React · Tailwind · FastAPI · MediaPipe · Python

[![BatIQ demo video](docs/images/demo.jpg)](https://github.com/Mustafa-OS/BatIQ/releases/download/media/BatIQ-demo.mp4)

**[Watch the two-minute demo](https://github.com/Mustafa-OS/BatIQ/releases/download/media/BatIQ-demo.mp4)**

![Results page: the X-factor next to the replay of the shot](docs/images/results.png)

## Why the X-factor

Dr Mian Muhammad Awais at LUMS suggested the idea: a coaching app for batters who want to hit the ball further. The measurements follow Peploe et al. (2019). Across 20 male batters, the X-factor at the top of the backlift explained 28% of the variation in bat speed. That's a link between batters, not a target to aim for, so BatIQ shows it as a reading with the research beside it and never turns it into a score.

## What it does

- Trim your clip to one shot in the browser and upload it.
- BatIQ finds the batter, tracks their pose in every frame, and picks out the key moments: the top of the backlift, the front foot landing and impact.
- It reports three numbers: the X-factor at the top of the backlift, its peak in the downswing, and how much of it is released by impact. Each one comes with how it was measured and how confident it is.
- If the camera angle can't see the hips and shoulders turn, it leaves the X-factor blank and tells you where to stand next time.
- Up to three coaching cues, written by Grok or Claude if you turn that on, or by a rule-based coach if you don't. Only the numbers are sent to the model, never the video.
- A history page tracks your X-factor across sessions.

<p>
  <img src="docs/images/over-time.png" width="49%">
  <img src="docs/images/measurements.png" width="49%">
</p>

## Limits

BatIQ hasn't been checked against motion capture. So far the X-factor has been read on only two real clips, both from junior nets practice. Filming from behind the bowler works best, and square-on video can't give an X-factor at all.

## Run it

You need [uv](https://docs.astral.sh/uv/), Python 3.11 to 3.13, Node 20 or later, and ffmpeg.

```bash
make setup
make dev
```

Then open http://localhost:3100. To get coaching cues written by a model, copy `.env.example` to `.env` and add an xAI or Anthropic key.

---

<sub>Built by <b>Mustafa Suleman</b>, MEng Design Engineering, Imperial College London · <a href="https://github.com/Mustafa-OS">More projects</a> · <a href="https://www.linkedin.com/in/mustafaosuleman/">LinkedIn</a></sub>
