"""Check the web app's class strings against the machine-checkable rules in DESIGN.md.

    python3 scripts/check_design.py          # exit 1 if anything is flagged

Flags:
* pill shapes — `rounded-full` together with horizontal padding (`px-…`) in one class string
  (DESIGN.md › Surfaces: no pill-shaped buttons, chips, tabs, filters or inputs)
* mono eyebrows — `font-mono` + `uppercase` + wide tracking (`tracking-[0.1…em]`)
  (DESIGN.md › Typography)
* soft corners — any arbitrary radius above 0 (`rounded-[2px]`, `rounded-t-[1rem]` …); corners
  are print-square (DESIGN.md › Surfaces)
* lime — the retired lime accent as a literal colour anywhere in the web source
  (DESIGN.md › Color)
* BowlIQ look — BowlIQ's tokens and motifs (`--ball`, `--tele`, `.mown`, the ball logo, pitch
  green), which BatIQ must not drift back to (DESIGN.md › Surfaces, Color)
"""

from __future__ import annotations

import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "apps", "web", "src")
STRING = re.compile(r'"([^"\n]*)"|`([^`]*)`')
PX = re.compile(r"^(?:[a-z0-9-]+:)*px-")
WIDE_TRACKING = re.compile(r"^(?:[a-z0-9-]+:)*tracking-\[0\.1\d*em\]$")
RADIUS = re.compile(r"^(?:[a-z0-9-]+:)*rounded(?:-[trblse]{1,2})?-\[(\d*\.?\d+)(px|rem)\]$")
LIME = re.compile(r"#c6f24e|#c8f04a|198,\s*242,\s*78|200,\s*240,\s*74", re.I)
BOWLIQ = re.compile(r"--ball\b|\b(?:bg|text|border|fill)-ball\b|--tele\b|\b(?:bg|text)-tele\b|\bmown\b|BallMark|#15714a|#34b571|#58cb8d", re.I)


def check_classes(classes: str) -> list[str]:
    tokens = classes.split()
    out = []
    if "rounded-full" in tokens and any(PX.match(t) for t in tokens):
        out.append("pill shape (rounded-full + px-*): use rounded-md/rounded-lg or rounded-[4px] — DESIGN.md › Surfaces")
    if "font-mono" in tokens and "uppercase" in tokens and any(WIDE_TRACKING.match(t) for t in tokens):
        out.append("mono eyebrow (font-mono + uppercase + wide tracking): use .label-caps — DESIGN.md › Typography")
    for t in tokens:
        m = RADIUS.match(t)
        if m and float(m.group(1)) > 0:
            out.append(f"soft corner ({t}): corners are print-square; use rounded-none — DESIGN.md › Surfaces")
    return out


def main() -> int:
    problems = 0
    for dirpath, _, files in os.walk(ROOT):
        for name in sorted(files):
            if not name.endswith((".tsx", ".ts", ".css", ".svg")):
                continue
            path = os.path.join(dirpath, name)
            text = open(path, encoding="utf-8").read()
            for m in LIME.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                print(f"{os.path.relpath(path, REPO)}:{line}: lime colour {m.group(0)}: retired accent — DESIGN.md › Color")
                problems += 1
            for m in BOWLIQ.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                print(f"{os.path.relpath(path, REPO)}:{line}: BowlIQ look ({m.group(0)}): BatIQ has its own identity — DESIGN.md › Surfaces")
                problems += 1
            if not name.endswith((".tsx", ".ts")):
                continue
            for m in STRING.finditer(text):
                s = m.group(1) if m.group(1) is not None else m.group(2)
                for msg in check_classes(s):
                    line = text.count("\n", 0, m.start()) + 1
                    print(f"{os.path.relpath(path, REPO)}:{line}: {msg}")
                    problems += 1
    print(f"{problems} design-rule violation{'s' if problems != 1 else ''}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
