"""Deterministic coaching explanations — the always-available fallback.

Pure templates over computed values. It makes no normative claims beyond the
metric definitions and their research context, and phrases cues as
things to explore with a coach.
"""

from __future__ import annotations

from typing import Any

from ..schemas import FeedbackContent, FeedbackDrill, Observation, PriorityCue
from .library import drill_for_metric, drills
from .schema import STANDARD_LIMITATION

# Same words the app uses for each camera position (apps/web/src/lib/format.ts VIEW_LABELS).
VIEW_PHRASE = {
    "side_on": "square-on",
    "oblique": "an angle",
    "end_on": "down the pitch",
}


def _view_phrase(label: str) -> str:
    return VIEW_PHRASE.get(label, "an unclear angle")


SEEK_HELP = (
    "If you have back pain, or pain that lasts after batting, don't chase a bigger turn: stop and speak to a qualified "
    "sports physiotherapist or doctor. This analysis cannot assess injury."
)


def _conf_phrase(m: dict[str, Any]) -> str:
    if m["availability"] == "low_confidence":
        return "This is a low-confidence estimate, so treat it as a rough guide."
    if m["confidence"] >= 0.7:
        return "Measured with good confidence for a phone clip."
    return "Measured with moderate confidence."


def _fmt(v: float, d: int = 0) -> str:
    return f"{v:.{d}f}"


def _observation(m: dict[str, Any]) -> str | None:
    k, v = m["key"], m["value"]
    det = m.get("details") or {}
    if v is None:
        return None
    if k == "x_factor_top":
        if v >= 0:
            return f"At the top of the backlift your hips were about {_fmt(v, 1)}° more open than your shoulders (a video estimate)."
        return f"At the top of the backlift your shoulders were about {_fmt(abs(v), 1)}° more open than your hips (a video estimate): the hips had not started ahead yet."
    if k == "x_factor_max":
        after = det.get("after_top_ms")
        when = f", {_fmt(after)} ms after the top of the backlift" if isinstance(after, (int, float)) else ""
        return f"Your hips and shoulders were furthest apart at about {_fmt(v, 1)}°{when}."
    if k == "x_factor_release":
        at_imp = det.get("x_factor_at_impact_deg")
        tail = f" At impact the X-factor was about {_fmt(at_imp)}°." if isinstance(at_imp, (int, float)) else ""
        return f"About {_fmt(v, 1)}° of that separation was released by impact.{tail}"
    return f"{m['label']}: {_fmt(v, 1)}{m['unit']}."


def generate(analysis: dict[str, Any]) -> FeedbackContent:
    action = analysis["action_type"]
    metrics = {m["key"]: m for m in analysis["metrics"]}
    measured = [m for m in analysis["metrics"] if m["availability"] != "unavailable" and m["value"] is not None]
    q = analysis["quality"]
    n_total = len(analysis["metrics"])

    observations = []
    for m in sorted(measured, key=lambda m: -m["confidence"])[:6]:
        t = _observation(m)
        if t:
            observations.append(Observation(metric_key=m["key"], text=t, evidence=_conf_phrase(m)))

    cues: list[PriorityCue] = []
    drill_ids: list[tuple[str, str, str]] = []

    def add_cue(cue: str, why: str, keys: list[str], drill_metric: str | None = None) -> None:
        if len(cues) >= 3:
            return
        cues.append(PriorityCue(cue=cue, why=why, metric_keys=keys))
        if drill_metric:
            d = drill_for_metric(action, drill_metric)
            if d and d.id not in {x[0] for x in drill_ids}:
                drill_ids.append((d.id, drill_metric, why))

    def ok(key: str) -> dict[str, Any] | None:
        m = metrics.get(key)
        return m if m and m["availability"] != "unavailable" and m["value"] is not None else None

    xt = ok("x_factor_top")
    if xt and xt["value"] < 5:
        add_cue(
            "Explore “hips lead, shoulders wait”: as the hands reach the top, let the front hip start toward the bowler while the chest stays side-on.",
            f"At the top of the backlift your hips were not ahead of your shoulders in this clip (about {_fmt(xt['value'])}°). "
            "In lab studies, harder hitters had their hips a little ahead at this moment. It is a pattern to explore with your coach, not a number to chase.",
            ["x_factor_top"],
            "x_factor_top",
        )
    rel = ok("x_factor_release")
    at_imp = (rel or {}).get("details", {}).get("x_factor_at_impact_deg") if rel else None
    if rel and isinstance(at_imp, (int, float)) and at_imp > 10:
        add_cue(
            "Then let it go: let the shoulders turn through so the separation is used up by the time you hit the ball.",
            f"Your shoulders were still about {_fmt(at_imp)}° behind your hips at impact. Skilled hitters in the lab arrived at the ball with the shoulders level with the hips or past them.",
            ["x_factor_release"],
            "x_factor_release",
        )
    if xt and not cues:
        # The X-factor was read and neither pattern above showed: still lead with it, as a
        # reading to compare, never a grade.
        spent = (f", and by impact your shoulders had turned about {_fmt(abs(at_imp))}° past them"
                 if isinstance(at_imp, (int, float)) and at_imp <= 0 else "")
        add_cue(
            "Film your next session from this same spot and compare your X-factor shot to shot.",
            f"In this clip your hips were about {_fmt(xt['value'], 1)}° ahead of your shoulders at the top of the backlift{spent}. "
            "The value means most beside your own shots filmed the same way; talk any change through with your coach.",
            ["x_factor_top"],
        )
    if q["view_label"] == "side_on" and len(cues) < 3:
        cues.insert(
            0,
            PriorityCue(
                cue="To measure X-factor, film from behind the bowler's end: phone on the line of the pitch, about hip height, the batter facing it.",
                why="This clip was filmed square-on, where the turn of the hips and shoulders runs toward the lens and can't be checked, so X-factor wasn't measured.",
                metric_keys=[],
            ),
        )
        cues = cues[:3]

    unavailable = n_total - len(measured)
    # square-on already has its own filming cue above
    if q["view_label"] != "side_on" and (q["grade"] == "poor" or q["view_label"] == "unknown" or unavailable >= max(2, n_total // 2)) and len(cues) < 3:
        cues.insert(
            0,
            PriorityCue(
                cue="Next time, film from behind the bowler's end on a tripod, steady, at 60 fps or more, with the whole body and bat in frame from the stance to the follow-through.",
                why=("The X-factor couldn't be read reliably" if not xt else f"{unavailable} of the {n_total} X-factor readings couldn't be made reliably")
                + f" from this clip ({_view_phrase(q['view_label'])}, {q['grade']} capture quality).",
                metric_keys=[],
            ),
        )
        cues = cues[:3]

    summary = (
        (f"X-factor at the top of the backlift: {_fmt(xt['value'], 1)}°. " if xt else "No X-factor could be read from this clip. ")
        + f"Filmed from {_view_phrase(q['view_label'])}, {q['grade']} capture quality."
    )
    rotation_shown = any(ok(k) for k in ("x_factor_top", "x_factor_max", "x_factor_release"))

    limitations = []
    for w in q.get("warnings", []):
        if w["severity"] in ("critical", "warning") and len(limitations) < 3:
            limitations.append(w["message"])
    est = [e["label"].lower() for e in analysis["events"] if e["status"] == "estimated"]
    if est:
        limitations.append(f"Timing of {', '.join(est)} is estimated from body motion; the ball and bat are not tracked.")
    limitations.append(STANDARD_LIMITATION)

    lib = drills()
    fd = [FeedbackDrill(drill=lib[i], linked_metric_key=k, reason=w) for i, k, w in drill_ids[:3]]
    return FeedbackContent(
        summary=summary,
        observations=observations,
        priority_cues=cues,
        drills=fd,
        limitations=limitations,
        when_to_seek_help=SEEK_HELP if rotation_shown else None,
    )
