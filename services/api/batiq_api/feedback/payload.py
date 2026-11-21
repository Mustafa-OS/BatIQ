"""Compact, validated payload sent to an LLM. Never contains video, images,
names, file names or free-text identifiers — only computed values."""

from __future__ import annotations

import re
from typing import Any

from batiq_analysis.metrics.definitions import DEFINITIONS

from .library import drills_for


def _r(x: Any, d: int = 1) -> Any:
    return round(float(x), d) if isinstance(x, (int, float)) and x is not None else x


# Details the coach may quote alongside a value (all computed, never estimated by the model).
_QUOTABLE_DETAILS = {
    "hips_deg", "shoulders_deg", "after_top_ms", "before_impact_ms", "grew_after_top_deg", "x_factor_at_impact_deg",
    "peak_deg", "elbow_at_top_deg", "elbow_at_impact_deg",
}
_NUM_RE = re.compile(r"[-−]?\d+(?:\.\d+)?")


def build_payload(analysis: dict[str, Any], prefs: dict[str, Any] | None = None) -> dict[str, Any]:
    action = analysis["action_type"]
    q = analysis["quality"]
    metrics = []
    for m in analysis["metrics"]:
        d = DEFINITIONS.get(m["key"])
        item = {
            "key": m["key"],
            "label": m["label"],
            "availability": m["availability"],
            "value": _r(m["value"]),
            "unit": m["unit"],
            "phase_or_window": m["phase_or_window"],
            "confidence": _r(m["confidence"], 2),
            "category": m.get("category"),
            "what_it_means": d.what_it_means if d else None,
            "reference_values": list(d.reference_values) if d else [],
            "details": {k: _r(v) for k, v in (m.get("details") or {}).items() if isinstance(v, (int, float)) and k in _QUOTABLE_DETAILS},
            "flags": [{"code": f["code"], "message": f["message"], "reference_deg": f.get("reference_deg")} for f in m.get("flags", [])],
        }
        if m["availability"] == "unavailable":
            item["value"] = None
            item["unavailable_reason"] = m.get("unavailable_reason")
            item["unavailable_title"] = m.get("unavailable_title")
        metrics.append(item)
    events = [
        {"type": e["type"], "label": e["label"], "status": e["status"], "t_ms": _r(e["t_ms"], 0), "confidence": _r(e["confidence"], 2), "source": e["source"]}
        for e in analysis["events"]
    ]
    payload: dict[str, Any] = {
        "sport": "cricket",
        "action_type": action,
        "analysis_version": analysis.get("analysis_version"),
        "capture_quality": {
            "grade": q["grade"],
            "view": q["view_label"],
            "frame_rate_fps": _r(q["fps"], 0),
            "warnings": [{"code": w["code"], "severity": w["severity"], "message": w["message"]} for w in q.get("warnings", []) if w["severity"] != "info"][:6],
        },
        "dominant_side": analysis["roles"].get("dominant_side"),
        "events": events,
        "metrics": metrics,
        "approved_drills": [{"id": d.id, "name": d.name, "purpose": d.purpose, "targets": d.targets} for d in drills_for(action)],
    }
    prefs = prefs or {}
    athlete = {k: prefs[k] for k in ("experience_level", "goals") if prefs.get(k)}
    if athlete:
        payload["athlete_context"] = athlete
    return payload


def allowed_numbers(payload: dict[str, Any]) -> list[float]:
    """Numbers the model may quote: values, confidences (as %), event times, references."""
    out: list[float] = []
    for m in payload["metrics"]:
        v = m.get("value")
        if isinstance(v, (int, float)):
            out += [v, round(v), abs(v)]
        c = m.get("confidence")
        if isinstance(c, (int, float)):
            out += [c, round(c * 100)]
        for f in m.get("flags", []):
            if f.get("reference_deg") is not None:
                out.append(float(f["reference_deg"]))
        for v in (m.get("details") or {}).values():
            if isinstance(v, (int, float)):
                out += [v, round(v), abs(v)]
        for ref in m.get("reference_values", []):
            out += [float(x.replace("−", "-")) for x in _NUM_RE.findall(ref)]
    for e in payload["events"]:
        if isinstance(e.get("t_ms"), (int, float)):
            out += [e["t_ms"], round(e["t_ms"] / 1000, 2), round(e["t_ms"] / 1000, 1)]
        if isinstance(e.get("confidence"), (int, float)):
            out.append(round(e["confidence"] * 100))
    q = payload["capture_quality"]
    if isinstance(q.get("frame_rate_fps"), (int, float)):
        out.append(q["frame_rate_fps"])
    out += [180.0, 90.0, 2.0, 3.0]  # 180° = straight knee, "2D/3D"
    return out
