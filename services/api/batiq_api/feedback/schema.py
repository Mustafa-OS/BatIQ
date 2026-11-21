"""LLM output contract and server-side validation.

The model only *explains* values we computed. Validation rejects or strips
anything that is not grounded in the payload:

* observation/cue metric keys must be metrics that were actually measured;
* drill IDs must come from the approved library for this action;
* every number in generated text must match a number in the payload (or be a
  small count such as "2 sets");
* injury/diagnostic or power-score language is rejected outright;
* at most three priority cues.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, ValidationError

PROMPT_VERSION = "coach-2026-11-21"
STANDARD_LIMITATION = (
    "These are approximate estimates from a single 2D phone video and a pose model. They are not laboratory "
    "measurements and cannot assess injury."
)

BANNED = [
    (re.compile(r"\byou(?:'re| are)\s+(?:at\s+)?(?:a\s+)?(?:high|higher|increased|elevated|serious)?\s*risk\b", re.I), "personal risk statement"),
    (re.compile(r"\binjury[- ]risk (?:score|level|rating)\b", re.I), "risk score"),
    (re.compile(r"\bstress fractures?\b|\bspondylolysis\b|\bpars defect\b|\bdisc (?:bulge|injury)\b", re.I), "diagnostic term"),
    (re.compile(r"\b(?:will|likely to|going to)\s+(?:get|cause|lead to)\s+(?:an?\s+)?injur", re.I), "injury prediction"),
    (re.compile(r"\b(?:train(?:ing|ed)?|play(?:ing|ed)?|bowl(?:ing|ed)?|bat(?:ting|ted)?|push(?:ing|ed)?|work(?:ing|ed)?|run(?:ning)?|keep going|carry(?:ing)? on|swing(?:ing)?)\s+through\s+(?:the\s+|any\s+|your\s+)?(?:pain|discomfort)\b", re.I), "train through pain"),
    (re.compile(r"\bignore (?:the\s+|any\s+|your\s+)?pain\b|\bpain is (?:normal|fine|ok)\b", re.I), "dismissing pain"),
    (re.compile(r"\b(?:un)?safe (?:action|technique|bowler|batter|swing)\b|\byour (?:action|swing) is (?:un)?safe\b", re.I), "safe/unsafe label"),
    (re.compile(r"\boptimal (?:x-?factor|separation)\b|\bideal (?:x-?factor|separation)\b", re.I), "optimal claim"),
    (re.compile(r"\b(?:more|bigger|larger|greater|increas\w*)\s+(?:your\s+)?(?:x-?factor|separation)\s+(?:will|would|means|gives|adds)\b", re.I), "causal claim"),
    (re.compile(r"\byour (?:bat|ball|exit) speed\b|\byour carry\b|\bhit (?:it |the ball )?(?:further|farther|harder)\b|\bmore distance\b", re.I), "bat/ball claim"),
    (re.compile(r"\bpower score\b|\bmore power\b|\bmaximi[sz]e (?:your )?x-?factor\b", re.I), "power claim"),
    (re.compile(r"\brehab(?:ilitation)? (?:plan|programme|program|exercises?)\b", re.I), "rehabilitation prescription"),
    (re.compile(r"\b(?:i|we) (?:can )?diagnos", re.I), "diagnosis claim"),
]
_NEGATED_DIAG = re.compile(r"\b(?:not|cannot|can't|does not|doesn't|unable to)\s+(?:\w+\s+){0,2}diagnos\w*", re.I)
_NUM = re.compile(r"(?<![\w.])[-+−]?\d+(?:\.\d+)?")


class LLMObservation(BaseModel):
    metric_key: str
    text: str
    evidence: str


class LLMCue(BaseModel):
    cue: str
    why: str
    metric_keys: list[str]


class LLMDrill(BaseModel):
    drill_id: str
    linked_metric_key: str
    reason: str


class LLMFeedback(BaseModel):
    summary: str
    observations: list[LLMObservation]
    priority_cues: list[LLMCue]
    drills: list[LLMDrill]
    limitations: list[str]
    when_to_seek_help: str | None


def json_schema(metric_keys: list[str], drill_ids: list[str]) -> dict[str, Any]:
    """Strict JSON Schema shared by the Grok and Claude providers (no unsupported keywords)."""
    s = {"type": "string"}
    key_enum = {"type": "string", "enum": metric_keys}
    return {
        "type": "object",
        "properties": {
            "summary": s,
            "observations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"metric_key": key_enum, "text": s, "evidence": s},
                    "required": ["metric_key", "text", "evidence"],
                    "additionalProperties": False,
                },
            },
            "priority_cues": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"cue": s, "why": s, "metric_keys": {"type": "array", "items": key_enum}},
                    "required": ["cue", "why", "metric_keys"],
                    "additionalProperties": False,
                },
            },
            "drills": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"drill_id": {"type": "string", "enum": drill_ids}, "linked_metric_key": key_enum, "reason": s},
                    "required": ["drill_id", "linked_metric_key", "reason"],
                    "additionalProperties": False,
                },
            },
            "limitations": {"type": "array", "items": s},
            "when_to_seek_help": {"anyOf": [s, {"type": "null"}]},
        },
        "required": ["summary", "observations", "priority_cues", "drills", "limitations", "when_to_seek_help"],
        "additionalProperties": False,
    }


class FeedbackRejected(Exception):
    def __init__(self, reason: str, notes: list[str] | None = None):
        super().__init__(reason)
        self.reason = reason
        self.notes = notes or []


def banned_phrase(text: str) -> str | None:
    t = _NEGATED_DIAG.sub(" ", text or "")
    for rx, label in BANNED:
        if rx.search(t):
            return label
    return None


def numbers_in(text: str) -> list[float]:
    out = []
    for m in _NUM.findall(text or ""):
        try:
            out.append(float(m.replace("−", "-")))
        except ValueError:
            pass
    return out


def number_allowed(x: float, allowed: list[float]) -> bool:
    ax = abs(x)
    if float(ax).is_integer() and ax <= 10:
        return True  # small counts ("2 sets", "3 cues")
    for a in allowed:
        if abs(abs(a) - ax) <= max(0.55, 0.004 * abs(a)):
            return True
    return False


def validate(raw: Any, *, metric_keys: set[str], drill_ids: set[str], allowed_numbers: list[float]) -> tuple[LLMFeedback, list[str]]:
    """Return a cleaned output plus notes, or raise :class:`FeedbackRejected`."""
    try:
        fb = LLMFeedback.model_validate(raw)
    except ValidationError as e:
        raise FeedbackRejected("schema_validation_failed", [str(e)[:500]]) from e
    notes: list[str] = []

    every_text = [fb.summary, fb.when_to_seek_help or ""] + fb.limitations
    every_text += [o.text + " " + o.evidence for o in fb.observations]
    every_text += [c.cue + " " + c.why for c in fb.priority_cues]
    every_text += [d.reason for d in fb.drills]
    for t in every_text:
        bad = banned_phrase(t)
        if bad:
            raise FeedbackRejected("unsafe_language", [f"rejected: {bad}"])

    if not fb.summary.strip():
        raise FeedbackRejected("empty_summary")
    bad_nums = [x for x in numbers_in(fb.summary) if not number_allowed(x, allowed_numbers)]
    if bad_nums:
        raise FeedbackRejected("ungrounded_number_in_summary", [f"summary numbers not in payload: {bad_nums}"])

    def grounded(text: str) -> bool:
        return all(number_allowed(x, allowed_numbers) for x in numbers_in(text))

    obs = []
    for o in fb.observations:
        if o.metric_key not in metric_keys:
            notes.append(f"dropped observation for unmeasured metric {o.metric_key}")
        elif not grounded(o.text + " " + o.evidence):
            notes.append(f"dropped observation with ungrounded number ({o.metric_key})")
        else:
            obs.append(o)
    cues = []
    for c in fb.priority_cues:
        c.metric_keys = [k for k in c.metric_keys if k in metric_keys]
        if not grounded(c.cue + " " + c.why):
            notes.append("dropped cue with ungrounded number")
            continue
        cues.append(c)
    if len(cues) > 3:
        notes.append(f"truncated {len(cues)} cues to 3")
        cues = cues[:3]
    drills, seen = [], set()
    for d in fb.drills:
        if d.drill_id not in drill_ids:
            notes.append(f"dropped drill outside the approved library ({d.drill_id})")
            continue
        if d.drill_id in seen or not grounded(d.reason):
            continue
        seen.add(d.drill_id)
        if d.linked_metric_key not in metric_keys:
            d.linked_metric_key = ""
        drills.append(d)
    drills = drills[:3]
    lims = [x for x in fb.limitations if grounded(x)][:4]
    if metric_keys and not obs:
        raise FeedbackRejected("no_grounded_observations", notes)
    fb.observations, fb.priority_cues, fb.drills, fb.limitations = obs[:6], cues, drills, lims
    return fb, notes
