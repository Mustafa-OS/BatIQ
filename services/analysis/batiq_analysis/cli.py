"""Command-line runner for local evaluation.

    python -m batiq_analysis.cli clip.mp4 --action batting [--trim 0.5:7.5] [--json out.json] [--plot out.png]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time

from .errors import AnalysisError
from .pipeline import AnalysisPreferences, run_analysis_stage, run_pose_stage
from .video import NormalizeOptions, normalize


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run BatIQ analysis on a video file")
    ap.add_argument("video")
    ap.add_argument("--action", choices=["batting"], default="batting")
    ap.add_argument("--trim", help="start:end in seconds")
    ap.add_argument("--hand", "--arm", dest="hand", choices=["right", "left"], help="batting hand (right- or left-handed); --arm is the old name")
    ap.add_argument("--height-cm", type=float)
    ap.add_argument("--json", help="write full result JSON here")
    ap.add_argument("--plot", help="write a debug signal plot (PNG) here")
    ap.add_argument("--keep-proxy", help="write the normalised proxy video here")
    args = ap.parse_args(argv)

    opts = NormalizeOptions()
    if args.trim:
        a, b = args.trim.split(":")
        opts.trim_start_ms, opts.trim_end_ms = float(a) * 1000, float(b) * 1000
    with tempfile.TemporaryDirectory() as td:
        proxy = args.keep_proxy or os.path.join(td, "proxy.mp4")
        t0 = time.perf_counter()
        try:
            normalize(args.video, proxy, opts)
            prefs = AnalysisPreferences(
                batting_hand=args.hand,
                height_cm=args.height_cm,
            )
            pose = run_pose_stage(proxy, args.action)
            result = run_analysis_stage(pose, args.action, prefs)
        except AnalysisError as e:
            print(json.dumps({"error": e.to_dict()}, indent=2))
            return 2
        dt = time.perf_counter() - t0
        d = result.to_dict()
        q = d["quality"]
        print(f"== {args.video}  ({args.action})  {dt:.1f}s total")
        print(f"   video {d['video']['width']}x{d['video']['height']} @ {d['video']['fps']:.1f}fps, {d['video']['duration_ms'] / 1000:.2f}s; frames={q['frames_analyzed']}")
        print(f"   quality={q['overall']:.2f} ({q['grade']}) view={q['view_label']}({q['view_suitability']:.2f}) vis={q['visibility']:.2f} full_body={q['full_body_fraction']:.2f} cam={q['camera_motion']} people_multi={q['multiple_people']} sel={q['athlete_selection_confidence']:.2f} BH={q['body_height_px']}")
        r = d["roles"]
        print(f"   roles: side={r['dominant_side']} ({r['dominant_source']}, {r['dominant_confidence']}) lead={r['lead_side']} travel={r['travel_direction']}")
        for e in d["events"]:
            t = f"{e['t_ms']:.0f}ms" if e["t_ms"] is not None else "—"
            print(f"   [event] {e['type']:15s} {e['status']:11s} t={t:>8s} conf={e['confidence']:.2f}  {e.get('reason') or ''} {e.get('evidence') or ''}")
        for m in d["metrics"]:
            v = f"{m['value']}{m['unit']}" if m["value"] is not None else "—"
            print(f"   [metric] {m['key']:30s} {v:>14s} conf={m['confidence']:.2f} {m['availability']:14s} {m.get('category') or ''} {m.get('unavailable_reason') or ''}")
        for w in d["warnings"]:
            print(f"   [warn:{w['severity']}] {w['code']}: {w['message']}")
        if args.json:
            with open(args.json, "w") as fh:
                json.dump(d, fh, indent=1)
        if args.plot:
            _plot(pose, result, args.plot, args.action)
    return 0


def _plot(pose, result, path: str, action: str) -> None:  # pragma: no cover - debug helper
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    from . import landmarks as L
    from .kinematics import build_kinematics
    from .phases.common import detect_foot_contacts

    kin = build_kinematics(pose.series)
    feet, _ = detect_foot_contacts(kin)
    fig, axes = plt.subplots(4, 1, figsize=(14, 11), sharex=True)
    t = kin.t
    for s, c in (("left", "tab:blue"), ("right", "tab:red")):
        axes[0].plot(t, feet[s].speed_bh, c, label=f"{s} foot speed BH/s")
        axes[1].plot(t, feet[s].height_bh, c, label=f"{s} foot height BH")
        axes[2].plot(t, feet[s].prob, c, label=f"{s} contact prob")
        for st in feet[s].stances:
            axes[2].axvspan(t[st.start], t[st.end], color=c, alpha=0.12)
    for s, c in (("left", "tab:blue"), ("right", "tab:red")):
        axes[3].plot(t, kin.speed_bh(L.side_index(s, "wrist")), c, label=f"{s} wrist speed BH/s")
    for ax in axes:
        for e in result.events:
            if e.t_ms is not None:
                ax.axvline(e.t_ms, color="k", ls="--", lw=0.8)
                ax.text(e.t_ms, ax.get_ylim()[1] * 0.9, e.type, fontsize=7)
        ax.legend(loc="upper left", fontsize=7)
        ax.grid(alpha=0.3)
    axes[0].set_ylim(0, 8)
    axes[1].set_ylim(-0.1, 0.4)
    axes[3].set_ylim(0, 20)
    fig.tight_layout()
    fig.savefig(path, dpi=80)


if __name__ == "__main__":
    sys.exit(main())
