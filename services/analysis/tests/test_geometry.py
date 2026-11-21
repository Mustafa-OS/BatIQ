import math

import numpy as np
import pytest

from batiq_analysis.geometry import (
    angle_between_vectors,
    flexion_from_internal_angle,
    hip_shoulder_separation,
    image_to_cartesian,
    joint_angle,
    joint_angle_series,
    pelvis_orientation,
    segment_angle_from_vertical,
    shoulder_orientation,
    signed_line_angle,
    transverse_orientation,
    transverse_orientation_series,
    unwrap_degrees,
    wrap_angle_degrees,
    wrap_series,
)


class TestAngleBetweenVectors:
    def test_right_angle(self):
        assert angle_between_vectors([1, 0], [0, 1]) == pytest.approx(90.0)

    def test_parallel_and_antiparallel(self):
        assert angle_between_vectors([2, 0], [5, 0]) == pytest.approx(0.0)
        assert angle_between_vectors([1, 0], [-3, 0]) == pytest.approx(180.0)

    def test_3d(self):
        assert angle_between_vectors([1, 0, 0], [0, 0, 1]) == pytest.approx(90.0)

    def test_zero_vector_is_none(self):
        assert angle_between_vectors([0, 0], [1, 0]) is None

    @pytest.mark.parametrize("bad", [None, [np.nan, 1], [np.inf, 0], [1], [1, 2, 3, 4], "ab"])
    def test_invalid_inputs(self, bad):
        assert angle_between_vectors(bad, [1, 0]) is None

    def test_dimension_mismatch(self):
        assert angle_between_vectors([1, 0], [1, 0, 0]) is None

    def test_numerically_stable_near_zero(self):
        a = angle_between_vectors([1, 0], [1, 1e-9])
        assert a is not None and a < 1e-6


class TestJointAngle:
    def test_straight_line_is_180(self):
        assert joint_angle([0, 0], [1, 0], [2, 0]) == pytest.approx(180.0)

    def test_right_angle(self):
        assert joint_angle([0, 1], [0, 0], [1, 0]) == pytest.approx(90.0)

    @pytest.mark.parametrize("deg", [30, 45, 90, 120, 150, 170])
    def test_known_flexion(self, deg):
        # thigh straight up from knee; shank rotated by deg from thigh
        hip = [0.0, 1.0]
        knee = [0.0, 0.0]
        ankle = [math.sin(math.radians(deg)), math.cos(math.radians(deg))]
        assert joint_angle(hip, knee, ankle) == pytest.approx(deg, abs=1e-9)

    def test_mirror_invariance(self):
        a = joint_angle([0, 1], [0, 0], [0.7, -0.7])
        b = joint_angle([0, 1], [0, 0], [-0.7, -0.7])
        assert a == pytest.approx(b)

    def test_image_coords_do_not_change_unsigned_angle(self):
        a = joint_angle([10, 0], [10, 10], [20, 20])
        b = joint_angle(image_to_cartesian([10, 0]), image_to_cartesian([10, 10]), image_to_cartesian([20, 20]))
        assert a == pytest.approx(b)

    def test_coincident_landmarks_none(self):
        assert joint_angle([1, 1], [1, 1], [2, 2]) is None

    def test_missing_landmark_none(self):
        assert joint_angle(None, [0, 0], [1, 0]) is None
        assert joint_angle([0, np.nan], [0, 0], [1, 0]) is None

    def test_flexion_conversion(self):
        assert flexion_from_internal_angle(180.0) == 0.0
        assert flexion_from_internal_angle(135.0) == 45.0
        assert flexion_from_internal_angle(None) is None
        assert flexion_from_internal_angle(float("nan")) is None

    def test_vectorised_matches_scalar_and_flags_degenerate(self):
        a = np.array([[0, 1], [1, 1], [np.nan, 0]], dtype=float)
        b = np.array([[0, 0], [1, 1], [0, 0]], dtype=float)
        c = np.array([[1, 0], [2, 2], [1, 0]], dtype=float)
        out = joint_angle_series(a, b, c)
        assert out[0] == pytest.approx(90.0)
        assert np.isnan(out[1])  # coincident
        assert np.isnan(out[2])  # missing


class TestWrapAndSigned:
    @pytest.mark.parametrize(
        "inp,expected",
        [(0, 0), (180, 180), (-180, 180), (190, -170), (-190, 170), (360, 0), (540, 180), (-540, 180), (725, 5), (-0.0, 0.0)],
    )
    def test_wrap(self, inp, expected):
        assert wrap_angle_degrees(inp) == pytest.approx(expected)

    def test_wrap_rejects_non_finite(self):
        with pytest.raises(ValueError):
            wrap_angle_degrees(float("nan"))
        with pytest.raises(ValueError):
            wrap_angle_degrees(float("inf"))

    def test_wrap_series_preserves_nan(self):
        out = wrap_series(np.array([190.0, np.nan, -180.0]))
        assert out[0] == pytest.approx(-170)
        assert np.isnan(out[1])
        assert out[2] == pytest.approx(180)

    def test_signed_direction_ccw_positive(self):
        assert signed_line_angle([0, 0], [0, 1]) == pytest.approx(90.0)
        assert signed_line_angle([0, 0], [0, -1]) == pytest.approx(-90.0)

    def test_signed_boundary_180(self):
        assert signed_line_angle([0, 0], [-1, 0]) == pytest.approx(180.0)
        # just below the negative x-axis wraps to ~ -179.x, not +180.x
        assert signed_line_angle([0, 0], [-1, -1e-6]) < -179.9

    def test_signed_with_reference(self):
        assert signed_line_angle([0, 0], [1, 1], reference=[0, 1]) == pytest.approx(-45.0)

    def test_signed_degenerate(self):
        assert signed_line_angle([1, 1], [1, 1]) is None
        assert signed_line_angle([0, 0], [1, 0], reference=[0, 0]) is None

    def test_image_conversion_flips_rotation_sense(self):
        # In image coords a point *above* has smaller y; after conversion the angle is +90.
        p1 = image_to_cartesian([0, 10])
        p2 = image_to_cartesian([0, 0])
        assert signed_line_angle(p1, p2) == pytest.approx(90.0)

    def test_segment_angle_from_vertical(self):
        assert segment_angle_from_vertical([0, 0], [0, 1]) == pytest.approx(0.0)
        assert segment_angle_from_vertical([0, 0], [1, 1]) == pytest.approx(45.0)
        assert segment_angle_from_vertical([0, 0], [-1, 1]) == pytest.approx(-45.0)
        assert segment_angle_from_vertical([0, 0], [0, 0]) is None


class TestSeparation:
    @pytest.mark.parametrize("pelvis,thorax,expected", [(10, 40, 30), (40, 10, -30), (170, -170, 20), (-170, 170, -20), (0, 180, 180)])
    def test_synthetic_rotations(self, pelvis, thorax, expected):
        assert hip_shoulder_separation(pelvis, thorax) == pytest.approx(expected)

    def test_missing(self):
        assert hip_shoulder_separation(None, 10) is None
        assert hip_shoulder_separation(10, float("nan")) is None

    def test_orientation_of_rotated_segments(self):
        # Rotate a hip line (half-width 1) by 25 degrees and a shoulder line by 60.
        def seg(deg):
            r = math.radians(deg)
            left = np.array([math.cos(r), math.sin(r)])
            return left, -left

        lh, rh = seg(25)
        ls, rs = seg(60)
        p = pelvis_orientation(lh, rh)
        s = shoulder_orientation(ls, rs)
        assert p == pytest.approx(25)
        assert s == pytest.approx(60)
        assert hip_shoulder_separation(p, s) == pytest.approx(35)

    def test_transverse_orientation_ignores_vertical(self):
        assert transverse_orientation([1, 5, 0], [0, -3, 0]) == pytest.approx(0.0)
        assert transverse_orientation([0, 0, 1], [0, 0, 0]) == pytest.approx(90.0)
        assert transverse_orientation([0, 1, 0], [0, 0, 0]) is None  # purely vertical segment
        assert transverse_orientation([0, 0], [1, 1]) is None  # 2D input rejected

    def test_transverse_series(self):
        left = np.array([[1, 0, 0], [0, 0, 1], [0, 0, 0]], dtype=float)
        right = np.array([[0, 0, 0], [0, 0, 0], [0, 0, 0]], dtype=float)
        out = transverse_orientation_series(left, right)
        assert out[0] == pytest.approx(0)
        assert out[1] == pytest.approx(90)
        assert np.isnan(out[2])

    def test_unwrap(self):
        out = unwrap_degrees(np.array([170.0, 179.0, -179.0, np.nan, -170.0]))
        assert out[2] == pytest.approx(181.0)
        assert np.isnan(out[3])
        assert out[4] == pytest.approx(190.0)
