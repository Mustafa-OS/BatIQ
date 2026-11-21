"""Build the landing-page showcase: real clips, run through the real pipeline.

    .venv/bin/python scripts/make_showcase.py            # all clips
    .venv/bin/python scripts/make_showcase.py o-croft-sweep  # one clip by id

For every entry in ``CLIPS`` this writes, under ``apps/web/public/showcase/``:

* ``<id>.mp4`` — the normalised playback proxy (H.264, no audio, container
  metadata such as GPS stripped), the same frames the analysis saw
* ``<id>.jpg`` — a poster frame
* ``<id>.analysis.json``, ``<id>.landmarks.json`` — the full analysis (as the API serves it, with
  the rule-based coach's notes) and landmarks, for the clip's read-only results page
* ``<id>.json`` — the outcome: smoothed landmarks for the overlay, key moments,
  which measurements were shown or withheld, quality, or the rejection reason

and ``index.json`` listing the clips in display order. Nothing is invented: a clip
the pipeline rejects is shown as rejected, with the pipeline's own reason.

Source clips are not committed. Public clips are read from ``data/raw-clips`` (see
``data/README.md`` and ``data/raw-clips/sources.tsv`` for sources and licences); the owner's
own clips, if any are added, from ``~/Downloads`` (override with BATIQ_SHOWCASE_SRC).
"""

from __future__ import annotations

import atexit
import json
import os
import shutil
import subprocess
import sys
import tempfile
import warnings

import numpy as np
from batiq_analysis.errors import AnalysisError
from batiq_analysis.pipeline import AnalysisPreferences, landmarks_payload, run_analysis_stage, run_pose_stage
from batiq_analysis.video import NormalizeOptions, normalize
from batiq_api import SCHEMA_VERSION
from batiq_api.feedback.deterministic import generate as coach
from batiq_api.feedback.schema import PROMPT_VERSION
from batiq_api.schemas import AnalysisOut, MetricDefinitionOut
from batiq_api.service import DISCLAIMER, _with_headline
from batiq_analysis.metrics.definitions import DEFINITIONS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "apps", "web", "public", "showcase")
USER_SRC = os.environ.get("BATIQ_SHOWCASE_SRC", os.path.expanduser("~/Downloads"))
RAW = os.path.join(ROOT, "data", "raw-clips")

CC_BY_SA_3 = ("CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0/")
CC_BY_SA_4 = ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/")
PEXELS = ("Pexels License", "https://www.pexels.com/license/")

# Display order. "yours" = filmed by the project owner; "online" = public, licensed footage.
# Optional: venue ("match" | "nets"), shot (the stroke played) and hand ("right" | "left",
# the batter's; the pipeline also works it out) for the clip library.
# Match footage is high-standard only (international, franchise, county, university or a
# premier-league 1st XI, with the level checked on the source page). The one exception is
# practice footage filmed from in front, near the line of the pitch: no freely-licensed match
# clip is filmed that way, and it's the view that reads the X-factor, so the nets clips whose
# X-factor is shown are listed, with venue="nets" and "practice" in the setting. Only clips
# whose key moments land on the right frames are listed, checked by eye against frame sheets at
# each detected moment (and, for the X-factor, the hip and shoulder lines), and only clips that
# measure something. Every clip from the search is in data/raw-clips/sources.tsv with its level
# and the reason it was or wasn't used; club and other stock clips stay in the evaluation set
# (scripts/eval_clips.sh) only. Left out after
# checking: North Middlesex 22 (the bowler fills the frame and is tracked instead of the
# batter), 03 and 83 (the keeper and umpire crowd the batter, so the batter can't be picked
# out), the Croft drive (the batter is too small for any value to pass), Gilchrist at the MCG
# (320×240, the swing isn't found) and Samit Patel (15 fps); among the practice clips, the
# other shots in Pexels 40800361 and 40799662 (24 fps leaves the top of the backlift too
# uncertain, so the X-factor is withheld), 40799387 (a straight drive whose hand speed at 24 fps
# stays under the swing threshold), 36188658 (seen from behind, the hips collapse to a point)
# and 38997477 (a hold-the-finish drill, not a shot).
CLIPS: list[dict] = [
    dict(id="o-nets-drive", kind="online", action="batting", hand="right",
         src=os.path.join(RAW, "pexels_15172075", "15172075-hd_720_1280_60fps.mp4"), trim=(3.4, 6.6),
         title="Nets drive, from in front", setting="Pexels · junior practice, 60 fps · from in front, near the line of the pitch", venue="nets", shot="Drive",
         credit=dict(text="“Man playing cricket on a sports field” by Sandeep Singh",
                     url="https://www.pexels.com/video/man-playing-cricket-on-a-sports-field-15172075/",
                     licence=PEXELS)),
    dict(id="o-nets-flick", kind="online", action="batting", hand="right",
         src=os.path.join(RAW, "pexels_40800361", "17432440_1920_1080_24fps.mp4"), trim=(3.4, 6.0),
         title="Nets flick, from the bowler's end", setting="Pexels · junior nets practice, 24 fps · from the bowler's end of the net", venue="nets", shot="Flick",
         credit=dict(text="“Intense cricket batting practice session” by LayG Traveller",
                     url="https://www.pexels.com/video/intense-cricket-batting-practice-session-40800361/",
                     licence=PEXELS)),
    dict(id="o-northmiddx-12", kind="online", action="batting", hand="right",
         src=os.path.join(RAW, "northmiddx_hampstead_12", "North_Middlesex_CC_v_Hampstead_CC_at_Crouch_End,_London_12.webm"), trim=(4.8, 8.6),
         title="Premier League square drive", setting="Wikimedia · Middlesex Premier League 1st XI, 2023 · from the leg side, behind square", venue="match", shot="Square drive",
         credit=dict(text="“North Middlesex CC v Hampstead CC at Crouch End, London 12” by Acabashi",
                     url="https://commons.wikimedia.org/wiki/File:North_Middlesex_CC_v_Hampstead_CC_at_Crouch_End,_London_12.webm",
                     licence=CC_BY_SA_4)),
    dict(id="o-croft-sweep", kind="online", action="batting", hand="right",
         src=os.path.join(RAW, "steven_croft_t20_2012", "Steven_Croft_batting,_2012_(3).ogv.1080p.vp9.webm"), trim=(6.8, 10.2),
         title="Lancashire batter, sweep", setting="Wikimedia · Lancashire v Durham, county T20, 2012 · square-on from the boundary", venue="match", shot="Sweep",
         credit=dict(text="“Steven Croft batting, 2012 (3)” by Nev1",
                     url="https://commons.wikimedia.org/wiki/File:Steven_Croft_batting,_2012_(3).ogv",
                     licence=CC_BY_SA_3)),
]

# MediaPipe indices kept for the overlay: nose, ears, arms, hips, legs, feet.
JOINTS = [0, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32]
EDGES = [[11, 12], [11, 13], [13, 15], [12, 14], [14, 16], [11, 23], [12, 24], [23, 24], [23, 25], [25, 27], [24, 26], [26, 28],
         [27, 29], [29, 31], [27, 31], [28, 30], [30, 32], [28, 32]]
IDX = {j: i for i, j in enumerate(JOINTS)}


def _ff(*args: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def build(clip: dict) -> dict:
    cid = clip["id"]
    if not os.path.exists(clip["src"]):
        raise FileNotFoundError(clip["src"])
    mp4 = os.path.join(OUT, f"{cid}.mp4")
    # Analyse exactly what an upload would produce (default proxy settings), then
    # ship a smaller copy of the same frames for the page. Landmarks are normalised
    # 0–1, so they line up with the smaller video.
    opts = NormalizeOptions()
    if clip.get("trim"):
        opts.trim_start_ms, opts.trim_end_ms = clip["trim"][0] * 1000, clip["trim"][1] * 1000
    tmp = tempfile.mkdtemp(prefix="bq-showcase-")
    atexit.register(shutil.rmtree, tmp, True)
    proxy = os.path.join(tmp, "proxy.mp4")
    info = normalize(clip["src"], proxy, opts)
    _ff("-i", proxy, "-vf", "scale='if(gte(iw,ih),min(720,iw),-2)':'if(gte(iw,ih),-2,min(720,ih))'", "-c:v", "libx264", "-preset", "slow",
        "-crf", "27", "-pix_fmt", "yuv420p", "-an", "-map_metadata", "-1", "-movflags", "+faststart", "-fps_mode", "passthrough", mp4)
    # The "Run a real one" samples upload this full-resolution copy, not the small one: a
    # batter who is small in the frame is lost at 720 px wide and the run would measure
    # nothing that the library says it can. Only fetched when someone taps a sample.
    shutil.copyfile(proxy, os.path.join(OUT, f"{cid}-src.mp4"))

    base = {
        "id": cid,
        "kind": clip["kind"],
        "action": clip["action"],
        "title": clip["title"],
        "setting": clip["setting"],
        "credit": None,
        "video": f"/showcase/{cid}.mp4",
        "source": f"/showcase/{cid}-src.mp4",
        "poster": f"/showcase/{cid}.jpg",
        "width": info.width,
        "height": info.height,
        "fps": round(info.fps, 2),
        "duration_ms": round(info.duration_ms, 1),
        "venue": clip.get("venue"),
        "shot": clip.get("shot"),
    }
    if clip.get("credit"):
        c = clip["credit"]
        base["credit"] = {"text": c["text"], "url": c["url"], "licence": c["licence"][0], "licence_url": c["licence"][1],
                          "changes": "Trimmed, resized and re-encoded without audio."}

    poster_t = info.duration_ms / 2000
    try:
        pose = run_pose_stage(proxy, clip["action"])
        result = run_analysis_stage(pose, clip["action"], AnalysisPreferences(batting_hand=clip.get("hand")))
    except AnalysisError as e:
        _ff("-ss", f"{poster_t:.3f}", "-i", mp4, "-frames:v", "1", "-q:v", "4", os.path.join(OUT, f"{cid}.jpg"))
        err = e.to_dict()
        return {**base, "outcome": "rejected", "error": {"code": err["code"], "message": err["message"], "fix": err.get("fix")}}

    d = result.to_dict()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lm = landmarks_payload(pose.series, decimals=4)
    write_results(cid, d, lm)
    frames: list[list[float] | None] = []
    for fr in lm["frames"]:
        if not fr[1] or fr[3] is None:
            frames.append(None)
            continue
        flat: list[float] = []
        for j in JOINTS:
            x, y = fr[3][j]
            flat += [round(x, 4) if x is not None else -1, round(y, 4) if y is not None else -1]
        frames.append(flat)

    events = [{"type": e["type"], "label": e["label"], "t_ms": e["t_ms"], "status": e["status"], "confidence": round(e["confidence"], 2)}
              for e in d["events"] if e["t_ms"] is not None]
    key_t = next((e["t_ms"] for e in events if e["type"] == "impact"), None)
    if key_t is not None:
        poster_t = key_t / 1000
    # Where the batter stands across the frame around impact (0 = left edge, 1 = right), so a
    # card that crops a wide clip to portrait can keep the batter in view.
    focus = None
    if key_t is not None:
        hips = [IDX[23], IDX[24]]
        xs = [fr[2 * i] for t, fr in zip(pose.series.t_ms, frames) if fr and abs(float(t) - key_t) <= 300 for i in hips if fr[2 * i] >= 0]
        if xs:
            focus = round(float(np.median(xs)), 3)
    _ff("-ss", f"{poster_t:.3f}", "-i", mp4, "-frames:v", "1", "-q:v", "4", os.path.join(OUT, f"{cid}.jpg"))

    shown = [{"label": m["label"], "value": m["display_value"] or (f"{m['value']:g}{m['unit']}" if m["value"] is not None else None),
              "confidence": round(m["confidence"], 2), "availability": m["availability"]}
             for m in d["metrics"] if m["availability"] != "unavailable"]
    withheld = [m for m in d["metrics"] if m["availability"] == "unavailable"]
    reasons: dict[str, int] = {}
    for m in withheld:
        r = (m.get("unavailable_reason") or "").split(" (confidence")[0]
        reasons[r] = reasons.get(r, 0) + 1
    q = d["quality"]
    return {
        **base,
        "_x_factor": [{"key": m["key"], "value": m["value"], "availability": m["availability"], "confidence": m["confidence"]}
                      for m in d["metrics"] if m["key"].startswith("x_factor")],
        "outcome": "analysed",
        "error": None,
        "focus": focus,
        "quality": {"grade": q["grade"], "overall": round(q["overall"], 2), "view": q["view_label"], "camera": q["camera_motion"]},
        "roles": {"side": d["roles"]["dominant_side"]},
        "events": events,
        "metrics": {"total": len(d["metrics"]), "shown": shown, "withheld": len(withheld),
                    "top_reason": max(reasons, key=reasons.get) if reasons else None},
        "warnings": [w["message"] for w in d["quality"]["warnings"] if w["severity"] == "warning"][:3],
        "overlay": {
            "names": [lm["landmark_names"][j] for j in JOINTS],
            "edges": [[IDX[a], IDX[b]] for a, b in EDGES],
            "t_ms": [round(float(t), 1) for t in pose.series.t_ms],
            "frames": frames,
        },
    }


def write_results(cid: str, d: dict, lm: dict) -> None:
    """The clip's page in the library is the normal results view, read-only: the same analysis
    the API would serve (with the rule-based coach's notes), and the landmarks for the overlay."""
    v = dict(d["video"])
    v["orientation"] = "landscape" if v["width"] > v["height"] else ("portrait" if v["width"] < v["height"] else "square")
    out = AnalysisOut.model_validate({
        "session_id": cid, "action_type": d["action_type"], "analysis_version": d["analysis_version"], "revision": 0, "video": v,
        "quality": d["quality"], "roles": d["roles"], "events": [{**e, "editable": False} for e in d["events"]],
        "metrics": [_with_headline(m) for m in d["metrics"]], "series": d.get("series", []), "warnings": d.get("warnings", []),
        "feedback": {"status": "ready", "provider": "deterministic", "model": None, "prompt_version": PROMPT_VERSION, "schema_version": SCHEMA_VERSION,
                     "created_at": "2026-11-17T00:00:00Z", "content": coach(d).model_dump(mode="json"), "fallback_reason": None, "is_ai_generated": False},
        "disclaimer": DISCLAIMER,
    })
    with open(os.path.join(OUT, f"{cid}.analysis.json"), "w") as fh:
        fh.write(out.model_dump_json())
    with open(os.path.join(OUT, f"{cid}.landmarks.json"), "w") as fh:
        json.dump(lm, fh, separators=(",", ":"))


def write_definitions() -> None:
    defs = [MetricDefinitionOut(**x.to_dict()).model_dump(mode="json") for x in DEFINITIONS.values()]
    with open(os.path.join(OUT, "definitions.json"), "w") as fh:
        json.dump(defs, fh, separators=(",", ":"))


def main(argv: list[str]) -> int:
    os.makedirs(OUT, exist_ok=True)
    write_definitions()
    wanted = set(argv)
    index_path = os.path.join(OUT, "index.json")
    index = {c["id"]: None for c in CLIPS}
    if os.path.exists(index_path):
        for e in json.load(open(index_path))["clips"]:
            if e["id"] in index:
                index[e["id"]] = e
    for clip in CLIPS:
        if wanted and clip["id"] not in wanted:
            continue
        try:
            out = build(clip)
        except FileNotFoundError as e:
            print(f"skip {clip['id']}: source not found ({e})", file=sys.stderr)
            continue
        x_factor = out.pop("_x_factor", [])
        with open(os.path.join(OUT, f"{clip['id']}.json"), "w") as fh:
            json.dump(out, fh, separators=(",", ":"))
        summary = {k: out.get(k) for k in ("id", "kind", "action", "title", "setting", "credit", "video", "source", "poster", "width", "height", "fps", "duration_ms",
                                            "venue", "shot", "outcome", "error")}
        if out["outcome"] == "analysed":
            summary["view"] = out["quality"]["view"]
            summary["focus"] = out.get("focus")
            summary["events"] = len(out["events"])
            summary["shown"] = len(out["metrics"]["shown"])
            summary["total"] = out["metrics"]["total"]
            summary["grade"] = out["quality"]["grade"]
            # The X-factor at the top of the backlift, when the pipeline was sure enough to show it
            # (the library card and the home hero lead with it).
            xf = next((m for m in x_factor if m["key"] == "x_factor_top"), None)
            summary["xfactor"] = ({"value": round(xf["value"], 1), "confidence": round(xf["confidence"], 2)}
                                  if xf and xf["availability"] == "available" and xf["value"] is not None else None)
        index[clip["id"]] = summary
        size = os.path.getsize(os.path.join(OUT, f"{clip['id']}.mp4")) // 1024
        print(f"{clip['id']:14s} {out['outcome']:9s} {size:5d} KB  " + (
            f"events={len(out['events'])} shown={len(out['metrics']['shown'])}/{out['metrics']['total']} grade={out['quality']['grade']}"
            if out["outcome"] == "analysed" else out["error"]["code"]))
    with open(index_path, "w") as fh:
        json.dump({"note": "Generated by scripts/make_showcase.py from real clips run through the BatIQ pipeline.",
                   "clips": [e for e in index.values() if e]}, fh, indent=1)
    return 0


if __name__ == "__main__":
    np.seterr(all="ignore")
    sys.exit(main(sys.argv[1:]))
