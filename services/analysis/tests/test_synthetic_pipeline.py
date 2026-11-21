"""Ground-truth tests: a synthetic batter with known moments and a known X-factor.

These validate the *detectors and conventions* end-to-end (smoothing → contacts → moments →
rotation → metrics → confidence gating) from every camera position and for both batting
hands. They do not validate the pose model itself; that needs labelled real footage (see
docs/validation.md).
"""

import copy
import dataclasses
import json
import math

import numpy as np
import pytest

from batiq_analysis import landmarks as L
from batiq_analysis import synthetic as S
from batiq_analysis.errors import AnalysisError
from batiq_analysis.pipeline import AnalysisPreferences, RawPoseRun, build_pose_stage, landmarks_payload, run_analysis_stage, validate_clip
from batiq_analysis.pose.base import RawFramePoses, RawPersonPose
from batiq_analysis.types import PoseSeries, VideoInfo


def _run(series, prefs=None, overrides=None):
    return run_analysis_stage(S.as_pose_stage(series), "batting", prefs or AnalysisPreferences(), event_overrides=overrides)


def _ev(result, key):
    return next(e for e in result.events if e.type == key)


def _m(result, key):
    return next(m for m in result.metrics if m.key == key)


# --------------------------------------------------------------------------- the swing, every view


@pytest.mark.parametrize("hand", ["right", "left"])
@pytest.mark.parametrize("camera", ["front_on", "behind", "off_side", "leg_side", "angled"])
def test_moments_match_truth_from_every_view(camera, hand):
    series, truth = S.batting_swing(camera=camera, batting_hand=hand)
    r = _run(series)
    end_on = camera in ("front_on", "behind")
    assert r.roles.dominant_side == hand
    top, ffc, imp = _ev(r, "downswing"), _ev(r, "ffc"), _ev(r, "impact")
    assert top.status == "detected" and abs(top.t_ms - truth.events["top"]) <= 40
    assert imp.status == "estimated" and abs(imp.t_ms - truth.events["impact"]) <= 40
    assert ffc.status == ("estimated" if end_on else "detected")
    assert abs(ffc.t_ms - truth.events["ffc"]) <= 45


@pytest.mark.parametrize("hand", ["right", "left"])
@pytest.mark.parametrize("yaw", [0, 15, 30, 40, 150, 180])
def test_x_factor_matches_truth_down_the_pitch_and_at_an_angle(yaw, hand):
    series, truth = S.batting_swing(camera_yaw_deg=yaw, batting_hand=hand)
    r = _run(series)
    assert r.quality.view_label in ("end_on", "oblique")
    # The sign convention: shoulders turned further back than the hips reads positive for
    # both hands, and the pose model's 3D check agrees with the picture.
    xt, xm, rel = _m(r, "x_factor_top"), _m(r, "x_factor_max"), _m(r, "x_factor_release")
    assert xt.availability == "available" and abs(xt.value - truth.params["x_top"]) <= 3.0
    assert xm.availability == "available" and abs(xm.value - truth.params["x_max"]) <= 3.0
    assert abs(rel.value - truth.params["release"]) <= 4.0
    assert abs(xt.details["model_3d_deg"] - xt.value) <= 3.0
    assert abs(rel.details["x_factor_at_impact_deg"] - truth.params["x_impact"]) <= 4.0


@pytest.mark.parametrize("camera", ["off_side", "leg_side"])
def test_square_on_footage_never_produces_an_x_factor(camera):
    series, _ = S.batting_swing(camera=camera)
    r = _run(series)
    assert r.quality.view_label == "side_on"
    for key in ("x_factor_top", "x_factor_max", "x_factor_release"):
        m = _m(r, key)
        assert m.availability == "unavailable" and m.value is None
        assert m.unavailable_title == "Needs a camera behind the bowler"


def test_x_factor_comes_from_the_picture_and_the_3d_model_only_checks_it():
    series, truth = S.batting_swing(camera="front_on")
    clean = _m(_run(series), "x_factor_top")
    bad = copy.deepcopy(series)
    # the pose model's 3D over-rotates the shoulders by 25° through the backlift; the picture doesn't
    w = (bad.t_ms > 600) & (bad.t_ms < 1100)
    a = math.radians(25.0)
    for i in np.flatnonzero(w):
        ls, rs = bad.world[i, L.L_SHOULDER], bad.world[i, L.R_SHOULDER]
        mid = (ls + rs) / 2
        for idx in (L.L_SHOULDER, L.R_SHOULDER):
            dx, dz = bad.world[i, idx, 0] - mid[0], bad.world[i, idx, 2] - mid[2]
            bad.world[i, idx, 0] = mid[0] + dx * math.cos(a) - dz * math.sin(a)
            bad.world[i, idx, 2] = mid[2] + dx * math.sin(a) + dz * math.cos(a)
    m = _m(_run(bad), "x_factor_top")
    assert m.availability != "unavailable"
    assert abs(m.value - truth.params["x_top"]) <= 3.0
    assert m.details["disagreement_deg"] > 15.0
    assert m.confidence_factors["cross_check"] < clean.confidence_factors["cross_check"]


def test_noisy_3d_depth_does_not_move_the_x_factor():
    # real single-camera depth is off by about the size of the X-factor; the picture isn't
    series, truth = S.batting_swing(camera="front_on", noise_px=1.0, world_noise_m=0.05, seed=7)
    m = _m(_run(series), "x_factor_top")
    assert m.availability != "unavailable"
    assert abs(m.value - truth.params["x_top"]) <= 4.0


@pytest.mark.parametrize("x_top", [5.0, 12.0, 25.0, 40.0])
def test_x_factor_tracks_the_true_coil(x_top):
    # 5° is inside the error of a real pose model, but the maths must still resolve it
    series, truth = S.batting_swing(camera="front_on", x_top=x_top)
    v = _m(_run(series), "x_factor_top").value
    assert abs(v - truth.params["x_top"]) <= 3.0


@pytest.mark.parametrize("fps", [30, 60, 120, 240])
def test_frame_rates_and_noise(fps):
    series, truth = S.batting_swing(camera="front_on", fps=fps, noise_px=1.0, world_noise_m=0.006, seed=fps)
    r = _run(series)
    tol = 50.0 if fps <= 30 else 35.0
    assert abs(_ev(r, "downswing").t_ms - truth.events["top"]) <= tol
    assert abs(_ev(r, "impact").t_ms - truth.events["impact"]) <= tol
    assert abs(_m(r, "x_factor_top").value - truth.params["x_top"]) <= 5.0


def test_mirrored_depth_does_not_change_the_x_factor():
    series, truth = S.batting_swing(camera="front_on")
    good = _run(series)
    flipped = copy.deepcopy(series)
    flipped.world[..., 2] *= -1.0
    r = _run(flipped)
    for key in ("x_factor_top", "x_factor_max", "x_factor_release"):
        assert _m(r, key).value == pytest.approx(_m(good, key).value, abs=0.5)
    assert _m(r, "x_factor_top").details["model_depth_mirrored"] is True


# --------------------------------------------------------------------------- payloads


def test_metric_payloads_are_complete_and_bounded():
    from batiq_analysis.metrics.definitions import DEFINITIONS

    series, _ = S.batting_swing()
    r = _run(series)
    assert [m.key for m in r.metrics] == list(DEFINITIONS)
    for m in r.metrics:
        assert 0.0 <= m.confidence <= 1.0
        assert m.availability in ("available", "low_confidence", "unavailable")
        assert m.method_version and m.phase_or_window and m.unit is not None
        assert isinstance(m.limitations, list) and m.limitations
        if m.availability == "unavailable":
            assert m.value is None and m.unavailable_reason
        else:
            assert m.value is not None and math.isfinite(m.value)


def test_x_factor_is_never_presented_as_a_power_score():
    from batiq_analysis.metrics.definitions import DEFINITIONS

    for key in ("x_factor_top", "x_factor_max"):
        d = DEFINITIONS[key]
        assert any("not a power score" in lim for lim in d.limitations)
        assert d.reference_values and d.higher_is == "context"
    for d in DEFINITIONS.values():
        text = " ".join([d.what_it_means, d.coaching_question]).lower()
        assert "power score" not in text and "optimal" not in text


def test_result_serialises_to_strict_json():
    series, _ = S.batting_swing(camera="front_on")
    back = json.loads(json.dumps(_run(series).to_dict(), allow_nan=False))
    assert back["action_type"] == "batting"
    assert {e["type"] for e in back["events"]} == {"setup", "downswing", "ffc", "impact", "follow_through"}
    assert any(s["key"] == "x_factor" for s in back["series"])


def test_x_factor_series_stays_a_relative_angle_when_tracking_spins():
    # After impact the shoulders' 3D estimate spins a full turn (a tracking flip in the
    # follow-through). X-factor is relative, so its series must stay in (-180, 180].
    series, truth = S.batting_swing(camera="front_on")
    after = series.t_ms > truth.events["impact"] + 150
    k = np.flatnonzero(after)
    turn = np.radians(np.linspace(0.0, 420.0, k.size))
    for i, a in zip(k, turn):
        ls, rs = series.world[i, L.L_SHOULDER], series.world[i, L.R_SHOULDER]
        mid = (ls + rs) / 2
        for idx in (L.L_SHOULDER, L.R_SHOULDER):
            dx, dz = series.world[i, idx, 0] - mid[0], series.world[i, idx, 2] - mid[2]
            series.world[i, idx, 0] = mid[0] + dx * math.cos(a) - dz * math.sin(a)
            series.world[i, idx, 2] = mid[2] + dx * math.sin(a) + dz * math.cos(a)
    xf = next(s for s in _run(series).series if s.key == "x_factor")
    vals = [v for v in xf.values if v is not None and math.isfinite(v)]
    assert vals and all(-180.0 <= v <= 180.0 for v in vals)


# --------------------------------------------------------------------------- the batter's input


def test_hand_preference_mismatch_is_reported_not_silently_overridden():
    series, _ = S.batting_swing(camera="angled", batting_hand="right")
    r = _run(series, AnalysisPreferences(batting_hand="left"))
    notes = [w.message for w in r.warnings if w.code == "ANALYSIS_NOTE"]
    assert r.roles.dominant_side == "left" and r.roles.dominant_source == "user"
    assert any("handed" in n for n in notes)


def test_user_correction_reruns_metrics_and_keeps_automatic_value():
    series, _ = S.batting_swing(camera="front_on")
    auto = _run(series)
    auto_top = _ev(auto, "downswing")
    corrected = auto_top.t_ms - 150.0
    r = _run(series, overrides={"downswing": corrected})
    top = _ev(r, "downswing")
    assert top.source == "user_corrected"
    assert top.t_ms == pytest.approx(corrected)
    assert top.automatic_t_ms == pytest.approx(auto_top.t_ms)
    # X-factor at the top of the backlift moves with the marker.
    assert _m(r, "x_factor_top").anchor_t_ms == pytest.approx(corrected)
    assert _m(r, "x_factor_top").value != pytest.approx(_m(auto, "x_factor_top").value, abs=1.0)
    assert _ev(r, "impact").source == "automatic"


def test_withheld_values_name_the_cause_and_the_fix():
    slow, _ = _slow_motion(4.0)
    for m in _run(slow).metrics:
        assert m.availability == "unavailable" and m.unavailable_title and m.unavailable_reason
    series, _ = S.batting_swing()
    for m in _run(series).metrics:
        if m.availability != "unavailable":
            assert m.unavailable_title is None and m.unavailable_fix is None


def test_definitions_name_the_camera_views_they_need():
    from batiq_analysis.metrics.definitions import DEFINITIONS

    for key in ("x_factor_top", "x_factor_max", "x_factor_release"):
        assert DEFINITIONS[key].views == ("end_on", "oblique")
    for d in DEFINITIONS.values():
        assert d.action == "batting" and d.views


def test_occluded_front_foot_withholds_its_moment_and_says_why():
    series, truth = S.batting_swing(camera="angled")
    occ = (series.t_ms > truth.events["ffc"] - 300) & (series.t_ms < truth.events["ffc"] + 300)
    for part in ("ankle", "heel", "foot_index", "knee"):
        series.vis[occ, L.side_index("left", part)] = 0.02
    r = _run(series)
    ffc = _ev(r, "ffc")
    assert ffc.status == "unavailable" or ffc.confidence < 0.5
    # The swing itself does not depend on the feet.
    assert _ev(r, "impact").status == "estimated"
    assert _m(r, "x_factor_top").availability != "unavailable"


# --------------------------------------------------------------------------- validation & payloads


@pytest.mark.parametrize(
    "info,code",
    [
        (VideoInfo(1280, 720, 60, 600, 36), "VIDEO_TOO_SHORT"),
        (VideoInfo(1280, 720, 60, 15000, 900), "VIDEO_TOO_LONG"),
        (VideoInfo(1280, 720, 10, 4000, 40), "LOW_FRAME_RATE"),
    ],
)
def test_clip_validation_errors(info, code):
    with pytest.raises(AnalysisError) as exc:
        validate_clip(info, "batting")
    assert exc.value.code == code
    d = exc.value.to_dict()
    assert d["code"] == code and d["message"] and d["fix"]


def test_valid_clip_has_no_errors():
    assert validate_clip(VideoInfo(1280, 720, 60, 4000, 240), "batting") == []


def test_landmarks_payload_and_npz_roundtrip(tmp_path):
    series, _ = S.batting_swing()
    payload = landmarks_payload(series)
    assert payload["format"] == "batiq.landmarks.v1"
    assert len(payload["frames"]) == series.n
    assert len(payload["landmark_names"]) == 33 and payload["skeleton_edges"]
    json.dumps(payload, allow_nan=False)

    f = tmp_path / "pose.npz"
    np.savez_compressed(f, **series.to_npz_dict())
    back = PoseSeries.from_npz(np.load(f, allow_pickle=False))
    assert back.n == series.n
    np.testing.assert_allclose(back.xy, series.xy, equal_nan=True)
    r1, r2 = _run(series), _run(back)
    assert [round(e.t_ms or 0, 3) for e in r1.events] == [round(e.t_ms or 0, 3) for e in r2.events]


def test_analysis_is_deterministic():
    series, _ = S.batting_swing(noise_px=1.0, seed=11)
    a = json.dumps(_run(series).to_dict(), sort_keys=True, default=str).split('"timings_ms"')[0]
    b = json.dumps(_run(series).to_dict(), sort_keys=True, default=str).split('"timings_ms"')[0]
    assert a == b


# --------------------------------------------------------------------------- several people in view


def _placed(series: PoseSeries, dx: float = 0.0, dy: float = 0.0, scale: float = 1.0) -> PoseSeries:
    """The same person moved and resized in the image (normalised units, scaled about the hips)."""
    hips = np.nanmean(series.xy[:, [L.L_HIP, L.R_HIP]], axis=1, keepdims=True)
    xy = hips + (series.xy - hips) * scale + np.array([dx, dy])
    return dataclasses.replace(series, xy=xy)


def _standing(series: PoseSeries, k: int, at_x: float, scale: float, sway: float = 0.0, seed: int = 0) -> PoseSeries:
    """A bystander: frame ``k`` of ``series`` held still, optionally drifting sideways."""
    rng = np.random.default_rng(seed)
    n = series.n
    xy = np.repeat(series.xy[k : k + 1], n, axis=0) + rng.normal(0, 0.0015, (n, L.N_LANDMARKS, 2))
    hips = np.nanmean(xy[:, [L.L_HIP, L.R_HIP]], axis=1, keepdims=True)
    xy = hips + (xy - hips) * scale
    xy[:, :, 0] += at_x - hips[:, :, 0] + sway * (series.t_ms[:, None] - series.t_ms[0]) / 1000.0
    # arms hanging by the sides: umpires and fielders don't hold a handle
    for side in L.SIDES:
        hip = xy[:, L.side_index(side, "hip")]
        sh = xy[:, L.side_index(side, "shoulder")]
        out = np.sign(hip[:, :1] - hips[:, :, 0].mean()) * 0.02
        xy[:, L.side_index(side, "wrist")] = hip + np.concatenate([out, 0.03 + 0 * out], axis=1)
        xy[:, L.side_index(side, "elbow")] = (sh + hip) / 2 + np.concatenate([out, 0 * out], axis=1)
    return dataclasses.replace(
        series,
        xy=xy,
        vis=np.repeat(series.vis[k : k + 1], n, axis=0),
        world=np.repeat(series.world[k : k + 1], n, axis=0),
    )


def _running(series: PoseSeries, speed: float = 0.35) -> PoseSeries:
    """A fielder or bowler running across the frame, arms pumping (hands apart)."""
    n = series.n
    t = (series.t_ms - series.t_ms[0]) / 1000.0
    xy = np.repeat(series.xy[:1], n, axis=0).copy()
    hips = np.nanmean(xy[:, [L.L_HIP, L.R_HIP]], axis=1, keepdims=True)
    xy = hips + (xy - hips) * 0.8
    xy[:, :, 0] += 0.15 - hips[:, :, 0] + speed * t[:, None]
    swing = 0.06 * np.sin(2 * np.pi * 2.5 * t)
    xy[:, L.L_WRIST, 0] += swing
    xy[:, L.R_WRIST, 0] -= swing
    return dataclasses.replace(series, xy=xy, world=np.repeat(series.world[:1], n, axis=0))


def _raw_run(*people: PoseSeries, seed: int = 0) -> RawPoseRun:
    """What the pose model would return with these people in view, listed in random order."""
    rng = np.random.default_rng(seed)
    base = people[0]
    frames = []
    for k in range(base.n):
        found = [RawPersonPose(xy=p.xy[k].copy(), vis=p.vis[k].copy(), world=p.world[k].copy()) for p in people if p.detected[k]]
        order = rng.permutation(len(found))
        frames.append(RawFramePoses(t_ms=float(base.t_ms[k]), frame_index=k, people=[found[i] for i in order]))
    eye = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    return RawPoseRun(frames=frames, cam=[eye] * base.n, cam_ok=[True] * base.n, width=base.width, height=base.height, video=S.as_pose_stage(base).video)


@pytest.mark.parametrize(
    "other",
    [
        lambda s: _standing(s, 0, at_x=0.8, scale=1.15),  # an umpire nearer the camera
        lambda s: _placed(_standing(s, 0, at_x=0.2, scale=0.85, sway=0.12), dy=-0.05),  # a fielder walking
        lambda s: _running(s),  # a bowler running past
    ],
    ids=["static-umpire", "walking-fielder", "running-bowler"],
)
def test_batter_is_chosen_over_other_people(other):
    batter, truth = S.batting_swing(camera="off_side")
    pose = build_pose_stage(_raw_run(batter, other(batter)), "batting")
    assert pose.selection_confidence >= 0.8
    assert np.nanmax(np.abs(pose.series.xy[:, L.L_HIP] - batter.xy[:, L.L_HIP])) < 1e-6
    r = run_analysis_stage(pose, "batting", AnalysisPreferences())
    assert abs(_ev(r, "impact").t_ms - truth.events["impact"]) <= 40


def test_two_batters_swinging_is_refused_rather_than_guessed():
    a, _ = S.batting_swing(camera="off_side")
    b, _ = S.batting_swing(camera="off_side", seed=1)
    b = _placed(b, dx=0.3, scale=0.98)
    with pytest.raises(AnalysisError) as err:
        build_pose_stage(_raw_run(a, b), "batting")
    assert err.value.code == "MULTIPLE_PEOPLE"


# --------------------------------------------------------------------------- time base


def _slow_motion(factor: float) -> tuple[PoseSeries, S.SyntheticTruth]:
    """A 240 fps swing exported to play ``factor`` times slower than real time."""
    series, truth = S.batting_swing(fps=240.0, duration_ms=2200.0)
    return dataclasses.replace(series, t_ms=series.t_ms * factor), truth


def test_slow_motion_export_withholds_key_moments_instead_of_mistiming_them():
    series, _ = _slow_motion(4.0)
    r = _run(series)
    for key in ("downswing", "ffc", "impact"):
        assert _ev(r, key).status == "unavailable"
    assert all(m.availability == "unavailable" for m in r.metrics)


def test_slowed_swing_that_still_looks_fast_trips_the_timing_gate(monkeypatch):
    from batiq_analysis.phases import batting as phase

    monkeypatch.setattr(phase, "DOWNSWING_MAX", 120.0)
    series, _ = S.batting_swing()
    r = _run(series)
    w = next(w for w in r.warnings if w.code == "IMPLAUSIBLE_TIMING")
    assert w.severity == "critical"
    for key in ("downswing", "ffc", "impact", "follow_through"):
        e = _ev(r, key)
        assert e.status == "unavailable" and e.reason == w.message
    assert _m(r, "x_factor_top").unavailable_title == "Not real-time footage"
    # Moments the user marks by hand are theirs to judge.
    r2 = _run(series, overrides={"downswing": 950.0, "ffc": 1010.0, "impact": 1190.0})
    assert not any(w.code == "IMPLAUSIBLE_TIMING" for w in r2.warnings)
