# Evaluation clips

`data/raw-clips/` is git-ignored. It holds freely-licensed batting footage used only for local
evaluation (`make eval`, see `docs/validation.md`) and as the source of the library clips. Nothing
here is used for training.

## The source list

`data/raw-clips/sources.tsv` lists every clip the footage search turned up: 47 files, each with its
page and download URL, licence, author, competition level and the evidence for it, the times of
each shot, the camera view, the batter's height as a share of the frame, and notes on why it was or
wasn't used. Licences: CC BY-SA 4.0 (27), Pexels License (12), CC BY-SA 3.0 (5), and one each of
CC0, CC BY 3.0 and the Pixabay Content License. Broadcast footage was never downloaded.

Levels follow the library rule in `DESIGN.md`:

| Level in the list | Meaning | Count | Use |
|---|---|---|---|
| `high-standard` | international, franchise, county, university or premier-league 1st XI, checked on the source page | 12 | library if the pipeline measures it and its moments check out |
| `eval and library` | nets practice filmed near the line of the pitch whose X-factor is shown (D25) | 2 | library, labelled as junior practice |
| `borderline` | a 1st XI whose division the page doesn't name | 8 | evaluation only until the owner decides |
| `eval only` | club, seniors, nets and stock footage | 33 | evaluation only, never shown |
| `reject` | unusable: the batter too small or hidden, the shot off camera, heavy keeper overlap, or a licence that isn't approved | 23 | kept as a record of what was tried |

## What the search found

No freely-licensed high-standard batting clip is filmed from **behind the bowler**, the view the
X-factor needs. Wikimedia Commons, the main source, has county and premier-league cricket filmed by
spectators from the boundary: square of the pitch, behind square or fine leg, usually with the
batter between a tenth and a fifth of the frame height and the keeper close by. The international
clips are from the stands (Eoin Morgan at Old Trafford, 12–15% of the frame), tiny (Gilchrist at the
MCG, 320×240) or at 15 fps (Samit Patel).

A second search looked only for clips within about 40° of the pitch line, across Commons, Pexels,
Flickr, Pixabay, Mixkit and the Internet Archive (details in `docs/validation.md`). Near the line
there is only club cricket (Acabashi's Essex friendlies and league games on Commons) and stock nets
practice (Pexels). Two Pexels practice clips give an X-factor the pipeline shows, so they are in the
library as junior nets practice (D25); the rest stay in the evaluation set. Pixabay's licence isn't
on the approved list, so its one usable clip is marked `reject`.

So the match clips show real key moments and base measurements, and the nets clips show the
X-factor. A clip filmed to the capture guide (behind the bowler, 60 fps or more) at a high standard,
the owner's own or one used with a club's permission, is still the missing piece.

## Library clips

| Folder | Clip | Source | Licence |
|---|---|---|---|
| `northmiddx_hampstead_12` | square drive, Middlesex Premier League 1st XI, 2023 | Wikimedia Commons, "North Middlesex CC v Hampstead CC at Crouch End, London 12" by Acabashi | CC BY-SA 4.0 |
| `steven_croft_t20_2012` | sweep, Lancashire v Durham, county T20, 2012 | Wikimedia Commons, "Steven Croft batting, 2012 (3)" by Nev1 | CC BY-SA 3.0 |
| `pexels_15172075` | drive, junior practice, 60 fps, from in front (X-factor 23.5°) | Pexels, "Man playing cricket on a sports field" by Sandeep Singh | Pexels License |
| `pexels_40800361` | flick, junior nets, 24 fps, from the bowler's end (X-factor 23.3°) | Pexels, "Intense cricket batting practice session" by LayG Traveller | Pexels License |

Checked and left out (details in `docs/validation.md`): North Middlesex v Hampstead 22 (the bowler
fills the frame and is tracked instead of the batter), 03 and 83 (the keeper and umpire crowd the
batter), the Croft drive later in the same file (the batter is too small for any value to pass),
Gilchrist (no swing found at 320×240), Samit Patel (15 fps), Eoin Morgan (a fielder walking in
near the camera is followed instead of the batter, who is about 5% of the frame) and Glamorgan v
Lancashire 21 (the batter is found in too few frames).

## Evaluation set

`scripts/eval_clips.sh` runs the analysis CLI over the high-standard clips, then the borderline and
lower-level ones, and writes each result (text, JSON, a signal plot and the proxy video) to
`var/eval/`. Pass clip names to run only those:

```bash
scripts/eval_clips.sh var/eval hampstead12 croft_sweep
```

## Home-page showcase

`apps/web/public/showcase/` *is* committed. It holds trimmed, resized, audio-free copies of the
library clips, each with the analysis the pipeline produced. The list lives in `CLIPS` in
`scripts/make_showcase.py`. The clip library (`/clips`) and the home page play them; each opens its
full results page at `/clips/<id>`, read from `<id>.analysis.json` and `<id>.landmarks.json`. The
Analyze page offers them as one-click samples: `<id>-src.mp4`, a full-resolution copy of the
analysed frames, is uploaded through the same pipeline as any other clip. Every clip is credited,
with its licence and the changes made, where it is shown. A derived copy of a CC BY-SA clip is
shared under the same licence. Rebuild with `make showcase` (source clips are read from
`data/raw-clips/`, and the owner's own clips from `~/Downloads` or `BATIQ_SHOWCASE_SRC`). `make showcase` also
runs `scripts/make_journey.py`, which writes the home page's particle pose from one of these clips.

To add your own clip: film it to the capture guide, put it in `BATIQ_SHOWCASE_SRC` (or
`~/Downloads`), and add an entry with `kind="yours"` to `CLIPS`.
