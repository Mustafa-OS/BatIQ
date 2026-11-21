from __future__ import annotations

import copy

import pytest
from batiq_analysis import synthetic
from batiq_analysis.pipeline import run_analysis_stage
from conftest import upload

from batiq_api.feedback import FeedbackService
from batiq_api.feedback.payload import allowed_numbers, build_payload
from batiq_api.feedback.providers import ProviderError
from batiq_api.feedback.schema import FeedbackRejected, banned_phrase, json_schema, validate


@pytest.fixture(scope="module")
def analysis():
    s, _ = synthetic.batting_swing(camera="front_on")
    return run_analysis_stage(synthetic.as_pose_stage(s), "batting").to_dict()


def _measured(a):
    return [m for m in a["metrics"] if m["availability"] != "unavailable"]


def _good_output(a):
    m = _measured(a)[0]
    return {
        "summary": "A clear clip from behind the bowler with most measurements available.",
        "observations": [{"metric_key": m["key"], "text": f"{m['label']} was about {round(m['value'])}{m['unit']}.", "evidence": "Moderate confidence."}],
        "priority_cues": [{"cue": "Let the front hip lead as the hands reach the top.", "why": "Linked to your separation at the top.", "metric_keys": [m["key"]]}],
        "drills": [{"drill_id": "bat-hips-lead-shadow", "linked_metric_key": m["key"], "reason": "Feel the hips start first."}],
        "limitations": ["Impact is estimated."],
        "when_to_seek_help": None,
    }


class FakeProvider:
    name, model = "fake", "fake-1"

    def __init__(self, out=None, exc=None):
        self.out, self.exc, self.calls = out, exc, 0

    def generate(self, payload, schema):
        self.calls += 1
        self.payload, self.schema = payload, schema
        if self.exc:
            raise self.exc
        return copy.deepcopy(self.out)


def test_payload_contains_no_media_or_identifiers(analysis):
    p = build_payload(analysis, {"experience_level": "club", "goals": "clear the rope", "height_cm": 180})
    text = str(p)
    assert "video" not in p and "landmarks" not in text and "proxy" not in text
    assert p["athlete_context"] == {"experience_level": "club", "goals": "clear the rope"}
    assert all("value" in m for m in p["metrics"])
    assert {d["id"] for d in p["approved_drills"]} >= {"bat-hips-lead-shadow"}
    xf = next(m for m in p["metrics"] if m["key"] == "x_factor_top")
    assert xf["reference_values"] and "picture_check_deg" not in xf["details"]


def test_schema_is_strict(analysis):
    keys = [m["key"] for m in _measured(analysis)]
    s = json_schema(keys, ["a"])
    assert s["additionalProperties"] is False and set(s["required"]) == set(s["properties"])
    assert s["properties"]["observations"]["items"]["properties"]["metric_key"]["enum"] == keys


@pytest.mark.parametrize(
    "text",
    [
        "You are at high risk of injury.",
        "This could indicate a stress fracture.",
        "Keep batting through the pain.",
        "The optimal X-factor is 45 degrees.",
        "More separation will give you more distance.",
        "Your bat speed was high.",
        "That swing would hit it further.",
        "Just ignore the pain for now.",
        "Push through any discomfort.",
        "Your action is unsafe.",
        "Maximise your X-factor for more power.",
        "Follow this rehab programme.",
        "This will lead to an injury.",
    ],
)
def test_banned_language(text):
    assert banned_phrase(text)


@pytest.mark.parametrize("text", ["This app cannot diagnose injury.", "Speak to a physiotherapist if you have pain.", "A research-discussed reference range."])
def test_allowed_language(text):
    assert banned_phrase(text) is None


def test_validation_grounds_numbers_keys_and_drills(analysis):
    keys = {m["key"] for m in _measured(analysis)}
    nums = allowed_numbers(build_payload(analysis))
    out = _good_output(analysis)
    out["observations"].append({"metric_key": "made_up_metric", "text": "Something.", "evidence": "x"})
    out["observations"].append({"metric_key": next(iter(keys)), "text": "Your speed was 147.3 km/h.", "evidence": "x"})
    out["drills"].append({"drill_id": "invented-drill", "linked_metric_key": next(iter(keys)), "reason": "x"})
    out["priority_cues"] = out["priority_cues"] * 5
    fb, notes = validate(out, metric_keys=keys, drill_ids={"bat-hips-lead-shadow"}, allowed_numbers=nums)
    assert len(fb.observations) == 1
    assert len(fb.priority_cues) == 3
    assert [d.drill_id for d in fb.drills] == ["bat-hips-lead-shadow"]
    assert any("unmeasured" in n for n in notes) and any("ungrounded" in n for n in notes) and any("library" in n for n in notes)


def test_ungrounded_number_in_summary_rejects(analysis):
    keys = {m["key"] for m in _measured(analysis)}
    out = _good_output(analysis)
    out["summary"] = "Your hands reached 133.7 km/h."
    with pytest.raises(FeedbackRejected) as e:
        validate(out, metric_keys=keys, drill_ids=set(), allowed_numbers=allowed_numbers(build_payload(analysis)))
    assert e.value.reason == "ungrounded_number_in_summary"


def test_square_on_clip_gets_the_camera_cue_first(settings):
    s, _ = synthetic.batting_swing(camera="off_side")
    a = run_analysis_stage(synthetic.as_pose_stage(s), "batting").to_dict()
    c = FeedbackService(settings, use_default_provider=False).generate(a, {}, True).content
    assert "behind the bowler" in c.priority_cues[0].cue
    assert c.when_to_seek_help is None  # no rotation values to caution about


def test_service_uses_valid_provider_output(settings, analysis):
    prov = FakeProvider(out=_good_output(analysis))
    res = FeedbackService(settings, provider=prov).generate(analysis, {}, allow_ai=True)
    assert res.provider == "fake" and res.is_ai_generated and res.fallback_reason is None
    assert res.content.drills[0].drill.review_status == "pending_expert_review"
    assert any("2D" in x for x in res.content.limitations)


@pytest.mark.parametrize(
    "prov,reason",
    [
        (FakeProvider(exc=ProviderError("provider_timeout")), "provider_timeout"),
        (FakeProvider(out={"summary": "x"}), "schema_validation_failed"),
    ],
)
def test_service_falls_back_deterministically(settings, analysis, prov, reason):
    res = FeedbackService(settings, provider=prov).generate(analysis, {}, allow_ai=True)
    assert res.provider == "deterministic" and res.fallback_reason == reason
    assert res.content.observations and len(res.content.priority_cues) <= 3


def test_service_rejects_unsafe_output(settings, analysis):
    out = _good_output(analysis)
    out["when_to_seek_help"] = "You are at high risk of a stress fracture."
    res = FeedbackService(settings, provider=FakeProvider(out=out)).generate(analysis, {}, allow_ai=True)
    assert res.provider == "deterministic" and res.fallback_reason == "unsafe_language"


def test_user_opt_out_skips_provider(settings, analysis):
    prov = FakeProvider(out=_good_output(analysis))
    res = FeedbackService(settings, provider=prov).generate(analysis, {}, allow_ai=False)
    assert prov.calls == 0 and res.fallback_reason == "ai_feedback_disabled_by_user"


def test_rate_limit(settings, analysis):
    settings.feedback_max_calls_per_minute = 1
    svc = FeedbackService(settings, provider=FakeProvider(out=_good_output(analysis)))
    assert svc.generate(analysis, {}, True).provider == "fake"
    assert svc.generate(analysis, {}, True).fallback_reason == "rate_limited"


def test_deterministic_cues_and_seek_help(settings, analysis):
    a = copy.deepcopy(analysis)
    xt = next(m for m in a["metrics"] if m["key"] == "x_factor_top")
    xt["value"] = 2.0  # hips not ahead of the shoulders at the top
    res = FeedbackService(settings, use_default_provider=False).generate(a, {}, True)
    c = res.content
    assert c.when_to_seek_help and "cannot assess injury" in c.when_to_seek_help
    assert c.priority_cues[0].metric_keys == ["x_factor_top"]
    assert "not a number to chase" in c.priority_cues[0].why
    assert c.drills and c.drills[0].drill.id == "bat-hips-lead-shadow"
    for t in [c.summary] + [o.text for o in c.observations] + [p.cue + p.why for p in c.priority_cues]:
        assert banned_phrase(t) is None


def test_measured_x_factor_leads_the_coach_even_when_no_pattern_shows(settings, analysis):
    a = copy.deepcopy(analysis)
    for m in a["metrics"]:
        if m["key"] == "x_factor_top":
            m["value"], m["availability"] = 23.5, "available"
        if m["key"] == "x_factor_release":
            m["availability"] = "available"
            m["details"] = {**(m.get("details") or {}), "x_factor_at_impact_deg": -19.8}
    c = FeedbackService(settings, use_default_provider=False).generate(a, {}, True).content
    assert c.summary.startswith("X-factor at the top of the backlift: 23.5°.")
    first = c.priority_cues[0]
    assert first.metric_keys == ["x_factor_top"] and "compare your X-factor" in first.cue
    assert "23.5°" in first.why and "about 20° past them" in first.why
    for t in [c.summary, first.cue, first.why]:
        assert banned_phrase(t) is None


def test_values_dropped_from_the_app_never_reach_the_coach(settings, analysis):
    a = copy.deepcopy(analysis)
    a["metrics"].append({"key": "head_movement", "label": "Head movement in the downswing", "unit": "%", "value": 12.0,
                         "availability": "available", "confidence": 0.8, "details": {}})
    c = FeedbackService(settings, use_default_provider=False).generate(a, {}, True).content
    assert all(o.metric_key != "head_movement" for o in c.observations)
    assert not any("head" in (p.cue + p.why).lower() for p in c.priority_cues)


def test_ai_feedback_job_after_correction(make_client, settings, video_3s, analysis):
    from batiq_api.service import CONSENT_VERSION

    prov = FakeProvider(out=None)

    def gen(payload, schema):
        prov.calls += 1
        m = next(x for x in payload["metrics"] if x["availability"] != "unavailable")
        return {"summary": "Good clip.", "observations": [{"metric_key": m["key"], "text": "Measured.", "evidence": "ok"}],
                "priority_cues": [], "drills": [], "limitations": [], "when_to_seek_help": None}

    prov.generate = gen
    c = make_client(FeedbackService(settings, provider=prov))
    c.post("/api/v1/users/me/consent", json={"version": CONSENT_VERSION, "accepted": True, "ai_feedback": True})
    s = upload(c, video_3s).json()
    a = c.get(f"/api/v1/sessions/{s['id']}/analysis").json()
    assert a["feedback"]["provider"] == "fake" and a["feedback"]["is_ai_generated"]
    imp = next(e for e in a["events"] if e["type"] == "impact")
    r = c.patch(f"/api/v1/sessions/{s['id']}/events", json={"corrections": [{"type": "impact", "t_ms": imp["t_ms"] + 30}]}).json()
    # inline runner: the AI feedback job already ran for revision 1
    a2 = c.get(f"/api/v1/sessions/{s['id']}/analysis").json()
    assert r["revision"] == 1 and a2["feedback"]["provider"] == "fake" and a2["feedback"]["status"] == "ready"
    assert prov.calls == 2
