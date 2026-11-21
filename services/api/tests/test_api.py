from __future__ import annotations

import time

from conftest import upload

from batiq_api.service import CONSENT_VERSION


def _complete(client, video, action="batting", **form):
    r = upload(client, video, action, **form)
    assert r.status_code == 201, r.text
    s = r.json()
    assert s["status"] == "complete", s
    return s


# ----------------------------------------------------------------------------- meta


def test_meta_endpoints(client):
    h = client.get("/api/v1/health").json()
    assert h["feedback_provider"] == "deterministic" and h["ffmpeg"] is True
    lim = client.get("/api/v1/limits").json()
    assert lim["action_limits"]["batting"]["max_ms"] == 12000
    defs = client.get("/api/v1/metrics/definitions", params={"action": "batting"}).json()
    # the app shows the X-factor and two readings that follow it through the swing, nothing else
    assert [d["key"] for d in defs] == ["x_factor_top", "x_factor_max", "x_factor_release"]
    for d in defs:
        assert d["formula"] and d["how_measured"] and d["what_it_means"] and d["limitations"]
    xf = next(d for d in defs if d["key"] == "x_factor_top")
    assert xf["views"] == ["end_on", "oblique"] and xf["reference_values"]
    assert client.get("/api/v1/metrics/definitions", params={"action": "bowling"}).status_code == 422
    drills = client.get("/api/v1/drills").json()
    assert drills and all(d["review_status"] == "pending_expert_review" for d in drills)


def test_security_headers_and_cors(client):
    r = client.get("/api/v1/health", headers={"Origin": "http://localhost:3100"})
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["access-control-allow-origin"] == "http://localhost:3100"


# ----------------------------------------------------------------------------- consent & privacy


def test_upload_requires_consent(client, video_3s):
    r = upload(client, video_3s)
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "CONSENT_REQUIRED"
    me = client.get("/api/v1/users/me").json()
    assert me["consent_required"] is True and me["current_consent_version"] == CONSENT_VERSION


def test_stale_consent_version_rejected(client):
    r = client.post("/api/v1/users/me/consent", json={"version": "1999-01-01", "accepted": True})
    assert r.status_code == 422


def test_preferences_roundtrip(consented):
    r = consented.patch("/api/v1/users/me/preferences", json={"batting_hand": "left", "height_cm": 182})
    assert r.status_code == 200
    p = r.json()["preferences"]
    assert p["batting_hand"] == "left" and p["height_cm"] == 182 and p["ai_feedback"] is False
    assert consented.patch("/api/v1/users/me/preferences", json={"height_cm": 20}).status_code == 422


# ----------------------------------------------------------------------------- upload → analysis


def test_full_batting_flow(consented, video_3s):
    s = _complete(consented, video_3s)
    assert s["job"]["status"] == "succeeded" and s["job"]["progress"] == 1.0
    assert s["original_retained"] is False  # minimisation: original deleted after the proxy exists
    assert s["source"]["duration_ms"] > 2900
    sid = s["id"]

    a = consented.get(f"/api/v1/sessions/{sid}/analysis").json()
    assert a["action_type"] == "batting" and a["revision"] == 0
    assert {e["type"] for e in a["events"]} == {"setup", "downswing", "ffc", "impact", "follow_through"}
    imp = next(e for e in a["events"] if e["type"] == "impact")
    assert imp["status"] == "estimated" and imp["editable"] is True
    assert next(e for e in a["events"] if e["type"] == "setup")["editable"] is False
    xf = next(m for m in a["metrics"] if m["key"] == "x_factor_top")
    assert xf["availability"] == "available" and xf["value"] > 0
    assert next(e for e in a["events"] if e["type"] == "follow_through")["editable"] is False
    for m in a["metrics"]:
        assert set(m) >= {"value", "unit", "phase_or_window", "confidence", "availability", "method_version", "limitations"}
    assert a["series"] and a["disclaimer"].startswith("BatIQ is a coaching aid")
    fb = a["feedback"]
    assert fb["provider"] == "deterministic" and fb["is_ai_generated"] is False and fb["status"] == "ready"
    assert len(fb["content"]["priority_cues"]) <= 3 and fb["content"]["observations"]
    assert any("2D" in x for x in fb["content"]["limitations"])

    lm = consented.get(f"/api/v1/sessions/{sid}/landmarks")
    assert lm.status_code == 200
    body = lm.json()  # transparently gunzipped
    assert body["format"] == "batiq.landmarks.v1" and len(body["frames"]) == 180


def test_signed_media_urls(consented, video_3s):
    s = _complete(consented, video_3s)
    url = s["media"]["video_url"]
    assert url and "sig=" in url and s["media"]["poster_url"]
    r = consented.get(url)
    assert r.status_code == 200 and r.headers["content-type"] == "video/mp4"
    rr = consented.get(url, headers={"Range": "bytes=0-99"})
    assert rr.status_code == 206 and len(rr.content) == 100
    tampered = url.replace("sig=", "sig=0")
    assert consented.get(tampered).status_code == 403
    expired = url.split("?")[0] + f"?exp={int(time.time()) - 5}&sig=abc"
    assert consented.get(expired).json()["error"]["code"] == "MEDIA_LINK_EXPIRED"
    assert consented.get(url.replace("proxy.mp4", "pose.npz")).status_code == 403


def test_bowling_is_not_accepted(consented, video_3s):
    assert upload(consented, video_3s, "bowling").status_code == 422


def test_idempotent_upload(consented, video_3s):
    r1 = upload(consented, video_3s, key="abc-123")
    r2 = upload(consented, video_3s, key="abc-123")
    assert r1.status_code == 201 and r2.status_code == 200
    assert r1.json()["id"] == r2.json()["id"]
    assert consented.get("/api/v1/sessions").json()["total"] == 1


def test_unsupported_format(consented, tmp_path):
    p = tmp_path / "notes.txt"
    p.write_text("hello")
    r = upload(consented, p)
    assert r.status_code == 415 and r.json()["error"]["code"] == "UNSUPPORTED_FORMAT"
    assert consented.get("/api/v1/sessions").json()["total"] == 0


def test_corrupt_video_is_rejected(consented, tmp_path):
    p = tmp_path / "broken.mp4"
    p.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"garbage" * 100)
    r = upload(consented, p)
    assert r.status_code in (415, 422) and r.json()["error"]["code"] in ("DECODE_FAILED", "UNSUPPORTED_FORMAT")
    assert consented.get("/api/v1/sessions").json()["total"] == 0


def test_long_clip_needs_trim_and_session_is_recoverable(consented, video_15s):
    r = upload(consented, video_15s)
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "VIDEO_TOO_LONG" and "12" in err["message"]
    items = consented.get("/api/v1/sessions").json()["items"]
    assert len(items) == 1 and items[0]["status"] == "uploaded"
    sid = items[0]["id"]
    bad = consented.post(f"/api/v1/sessions/{sid}/analyze", json={"trim_start_ms": 5000, "trim_end_ms": 4000})
    assert bad.json()["error"]["code"] == "INVALID_TRIM"
    ok = consented.post(f"/api/v1/sessions/{sid}/analyze", json={"trim_start_ms": 2000, "trim_end_ms": 8000})
    assert ok.status_code == 202, ok.text
    s = consented.get(f"/api/v1/sessions/{sid}").json()
    assert s["status"] == "complete" and s["trim_start_ms"] == 2000
    # original was not retained, so a different trim needs a new upload
    again = consented.post(f"/api/v1/sessions/{sid}/analyze", json={"trim_start_ms": 1000, "trim_end_ms": 7000})
    assert again.json()["error"]["code"] == "ORIGINAL_NOT_RETAINED"
    # but re-running with the same trim (e.g. after changing preferences) works from the proxy
    assert consented.post(f"/api/v1/sessions/{sid}/analyze", json={"batting_hand": "right"}).status_code == 202


def test_keep_original_preference(consented, video_3s):
    consented.patch("/api/v1/users/me/preferences", json={"keep_original": True})
    s = _complete(consented, video_3s)
    assert s["original_retained"] is True


def test_pose_failure_is_recorded_with_fix(consented, fake_pose, video_3s):
    fake_pose.fail_with = "NO_PERSON_DETECTED"
    r = upload(consented, video_3s)
    s = r.json()
    assert s["status"] == "failed"
    assert s["error"]["code"] == "NO_PERSON_DETECTED" and s["error"]["fix"]
    assert s["job"]["status"] == "failed"
    assert consented.get(f"/api/v1/sessions/{s['id']}/analysis").json()["error"]["code"] == "SESSION_NOT_READY"
    fake_pose.fail_with = None
    retry = consented.post(f"/api/v1/sessions/{s['id']}/analyze", json={})
    assert retry.status_code == 202
    assert consented.get(f"/api/v1/sessions/{s['id']}").json()["status"] == "complete"


# ----------------------------------------------------------------------------- corrections


def test_event_corrections(consented, video_3s):
    sid = _complete(consented, video_3s)["id"]
    a0 = consented.get(f"/api/v1/sessions/{sid}/analysis").json()
    top0 = next(e for e in a0["events"] if e["type"] == "downswing")
    x0 = next(m for m in a0["metrics"] if m["key"] == "x_factor_top")

    r = consented.patch(f"/api/v1/sessions/{sid}/events", json={"corrections": [{"type": "downswing", "t_ms": top0["t_ms"] - 150}]})
    assert r.status_code == 200, r.text
    a1 = r.json()
    top1 = next(e for e in a1["events"] if e["type"] == "downswing")
    assert a1["revision"] == 1
    assert top1["source"] == "user_corrected" and abs(top1["automatic_t_ms"] - top0["t_ms"]) < 0.01
    x1 = next(m for m in a1["metrics"] if m["key"] == "x_factor_top")
    assert x1["anchor_t_ms"] == top1["t_ms"] and x1["value"] != x0["value"]
    assert consented.get(f"/api/v1/sessions/{sid}").json()["corrections_count"] == 1

    # the top of the backlift must come before impact; the front foot may land either side of the top
    order = consented.patch(f"/api/v1/sessions/{sid}/events", json={"corrections": [{"type": "impact", "t_ms": 100}]})
    assert order.status_code == 422 and order.json()["error"]["code"] == "EVENT_ORDER"
    ne = consented.patch(f"/api/v1/sessions/{sid}/events", json={"corrections": [{"type": "follow_through", "t_ms": 1500}]})
    assert ne.json()["error"]["code"] == "EVENT_NOT_EDITABLE"
    oor = consented.patch(f"/api/v1/sessions/{sid}/events", json={"corrections": [{"type": "ffc", "t_ms": 99999}]})
    assert oor.json()["error"]["code"] == "EVENT_OUT_OF_RANGE"

    reset = consented.patch(f"/api/v1/sessions/{sid}/events", json={"corrections": [{"type": "downswing", "reset": True}]}).json()
    top2 = next(e for e in reset["events"] if e["type"] == "downswing")
    assert top2["source"] == "automatic" and abs(top2["t_ms"] - top0["t_ms"]) < 0.01
    assert reset["revision"] == 2


# ----------------------------------------------------------------------------- history, trends, deletion


def test_history_and_trends(consented, video_3s):
    _complete(consented, video_3s)
    _complete(consented, video_3s)
    assert consented.post("/api/v1/demo/sessions", json={"action_type": "batting"}).status_code == 404
    lst = consented.get("/api/v1/sessions", params={"type": "batting"}).json()
    assert lst["total"] == 2
    assert all(i["comparable"] is True and i["metrics"] for i in lst["items"])
    assert "is_demo" not in lst["items"][0]
    t = consented.get("/api/v1/trends", params={"type": "batting", "metric": "x_factor_top"}).json()
    assert len(t["points"]) == 2 and t["comparable_count"] == 2 and t["unit"] == "°"


def test_delete_session_cascades(consented, video_3s, settings):
    s = _complete(consented, video_3s)
    sid = s["id"]
    d = settings.media_dir / sid
    assert d.exists() and any(d.iterdir())
    assert consented.delete(f"/api/v1/sessions/{sid}").status_code == 204
    assert not d.exists()
    assert consented.get(f"/api/v1/sessions/{sid}").status_code == 404
    assert consented.get(s["media"]["video_url"]).status_code == 404


def test_delete_all_data(consented, video_3s, settings):
    _complete(consented, video_3s)
    _complete(consented, video_3s)
    r = consented.delete("/api/v1/users/me/data").json()
    assert r["sessions_deleted"] == 2 and r["bytes_deleted"] > 0
    me = consented.get("/api/v1/users/me").json()
    assert me["session_count"] == 0 and me["consent_required"] is True
    assert not any(settings.media_dir.iterdir())


def test_unknown_session_is_404(consented):
    assert consented.get("/api/v1/sessions/" + "0" * 32).status_code == 404
    assert consented.get("/api/v1/sessions/../../etc").status_code == 404


def test_withheld_values_saved_before_headlines_get_one_when_served():
    from batiq_api.service import _with_headline

    old = {"key": "x_factor_max", "availability": "unavailable", "unavailable_reason": "Withheld because the camera moved too much (confidence 0.10 < 0.30)."}
    assert _with_headline(old)["unavailable_title"] == "Camera moved too much"
    # X-factor needs a camera down the pitch or at an angle
    side_on = {"key": "x_factor_top", "availability": "unavailable", "unavailable_reason": "Filmed square-on, the hips and shoulders turn toward and away from the lens."}
    assert _with_headline(side_on)["unavailable_title"] == "Needs a camera behind the bowler"
    shown = {"key": "x_factor_top", "availability": "available", "unavailable_reason": None}
    assert "unavailable_title" not in _with_headline(shown)


def test_values_from_older_analyses_that_the_app_dropped_are_not_served():
    from batiq_api.service import shown_metrics

    old = [{"key": "x_factor_top"}, {"key": "head_movement"}, {"key": "hand_speed_peak"}, {"key": "x_factor_release"}]
    assert [m["key"] for m in shown_metrics(old)] == ["x_factor_top", "x_factor_release"]


def test_local_database_gains_new_nullable_columns(tmp_path):
    import sqlite3

    from batiq_api.db import init_engine
    from sqlalchemy import inspect

    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE metrics (id INTEGER PRIMARY KEY, session_id VARCHAR, key VARCHAR(48))")
    con.commit()
    con.close()
    engine = init_engine(f"sqlite:///{path}")
    cols = {c["name"] for c in inspect(engine).get_columns("metrics")}
    assert {"unavailable_title", "unavailable_fix", "unavailable_reason"} <= cols
