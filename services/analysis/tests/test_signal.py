import numpy as np
import pytest

from batiq_analysis.signal import (
    SmoothingConfig,
    default_sigma_ms,
    estimate_velocity,
    interpolate_at,
    local_std,
    nearest_index,
    smooth_landmark_series,
)


def test_velocity_of_linear_motion_with_irregular_timestamps():
    rng = np.random.default_rng(1)
    t = np.cumsum(rng.uniform(10, 40, size=80))  # irregular 25–100 fps
    x = 3.0 * t / 1000.0  # 3 units per second
    pts = np.stack([x, 2 * x], axis=1)
    v = estimate_velocity(pts, t)
    assert np.nanmedian(v[:, 0]) == pytest.approx(3.0, rel=1e-6)
    assert np.nanmedian(v[:, 1]) == pytest.approx(6.0, rel=1e-6)


def test_velocity_noise_robustness():
    rng = np.random.default_rng(2)
    t = np.arange(0, 2000, 1000 / 60)
    true_v = 5.0
    x = true_v * t / 1000 + rng.normal(0, 0.01, t.size)
    v = estimate_velocity(x[:, None], t)
    assert abs(np.nanmedian(v[:, 0]) - true_v) < 0.15
    assert np.nanstd(v[10:-10, 0]) < 1.0


def test_smoothing_reduces_noise_but_keeps_trend():
    rng = np.random.default_rng(3)
    t = np.arange(0, 1000, 1000 / 120)
    clean = np.sin(t / 200.0)
    noisy = clean + rng.normal(0, 0.02, t.size)
    sm = smooth_landmark_series(noisy[:, None], t)[:, 0]
    assert np.nanmean(np.abs(sm - clean)) < np.mean(np.abs(noisy - clean))
    assert np.corrcoef(sm[5:-5], clean[5:-5])[0, 1] > 0.99


def test_missing_samples_not_bridged_across_long_gaps():
    t = np.arange(0, 1000, 20.0)
    x = t.copy() / 1000
    x[20:40] = np.nan  # 400 ms gap
    sm = smooth_landmark_series(x[:, None], t, SmoothingConfig(sigma_ms=15, max_gap_ms=100))
    assert np.all(np.isnan(sm[25:35, 0]))
    assert np.isfinite(sm[5, 0])


def test_short_gaps_are_filled():
    t = np.arange(0, 1000, 20.0)
    x = t / 1000
    x[10] = np.nan
    sm = smooth_landmark_series(x[:, None], t, SmoothingConfig(sigma_ms=20, max_gap_ms=100))
    assert sm[10, 0] == pytest.approx(0.2, abs=1e-6)


def test_confidence_weights_suppress_outlier():
    t = np.arange(0, 500, 10.0)
    x = np.zeros_like(t)
    x[25] = 10.0  # glitch with near-zero confidence
    w = np.ones_like(t)
    w[25] = 0.0
    sm = smooth_landmark_series(x[:, None], t, SmoothingConfig(sigma_ms=15), weights=w)
    assert abs(sm[25, 0]) < 1e-9


def test_validation_errors():
    with pytest.raises(ValueError):
        smooth_landmark_series(np.zeros((3, 1)), np.array([0, 10]))
    with pytest.raises(ValueError):
        smooth_landmark_series(np.zeros((3, 1)), np.array([0, 10, 10]))
    with pytest.raises(ValueError):
        smooth_landmark_series(np.zeros((2, 1)), np.array([0, np.nan]))


def test_landmark_shaped_input_with_per_landmark_weights():
    t = np.arange(0, 300, 10.0)
    pts = np.zeros((t.size, 3, 2))
    pts[:, 1, 0] = t / 100
    w = np.ones((t.size, 3))
    out = smooth_landmark_series(pts, t, weights=w)
    assert out.shape == pts.shape
    assert np.allclose(out[5:-5, 1, 0], t[5:-5] / 100, atol=1e-6)


def test_default_sigma_and_helpers():
    t = np.arange(0, 1000, 1000 / 30)
    assert default_sigma_ms(t) == pytest.approx(0.75 * 1000 / 30)
    assert default_sigma_ms(np.array([0.0])) == 8.0
    assert interpolate_at(15, np.array([10, 20]), np.array([0, 10])) == pytest.approx(5)
    assert interpolate_at(25, np.array([10, 20]), np.array([0, 10])) is None
    assert nearest_index(np.array([0, 10, 20]), 14) == 1
    assert nearest_index(np.array([0, 10, 20]), 99) == 2
    assert local_std(np.array([1.0, 1.0, 1.0, 5.0]), 1, 1) == pytest.approx(0.0)
    assert local_std(np.array([np.nan, np.nan]), 0) is None
