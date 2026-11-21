"""The zoomed pose pass for batters who are small in the frame (``pose/tiled.py``)."""

import dataclasses

import cv2
import numpy as np
import pytest

from batiq_analysis import landmarks as L
from batiq_analysis import synthetic as S
from batiq_analysis.errors import AnalysisError
from batiq_analysis.pipeline import ZOOM_NOTE, AnalysisPreferences, run_analysis_stage, run_pose_stage
from batiq_analysis.pose.base import RawFramePoses, RawPersonPose
from batiq_analysis.pose.tiled import TiledPoseEstimator, cut_by_inner_edge, merge_people, person_box, tile_grid
from batiq_analysis.types import PoseSeries
from batiq_analysis.video import ffmpeg_available

ASPECT = 1280 / 720


def _scaled(series: PoseSeries, scale: float, at_x: float, at_y: float) -> PoseSeries:
    """The same batter, ``scale`` times the size, hips centred near (at_x, at_y)."""
    hips = np.nanmean(series.xy[:, [L.L_HIP, L.R_HIP]], axis=(0, 1))
    xy = (series.xy - hips) * scale + np.array([at_x, at_y])
    return dataclasses.replace(series, xy=xy)


def _person(series: PoseSeries, k: int) -> RawPersonPose:
    return RawPersonPose(xy=series.xy[k].copy(), vis=series.vis[k].copy(), world=series.world[k].copy())


def _on_tile(p: RawPersonPose, tile) -> RawPersonPose:
    x0, y0, w, h = tile
    xy = (p.xy - np.array([x0, y0])) / np.array([w, h])
    return RawPersonPose(xy=xy, vis=p.vis, world=p.world)


def _standing(series: PoseSeries, k: int, scale: float, at_x: float, at_y: float) -> RawPersonPose:
    p = _person(_scaled(series, scale, at_x, at_y), k)
    p.xy[[L.L_WRIST, L.R_WRIST], 1] = p.xy[[L.L_HIP, L.R_HIP], 1]  # arms down
    return p


def test_tiles_overlap_and_cover_the_frame():
    tiles = tile_grid()
    xs = np.linspace(0, 1, 101)
    for x in xs:
        for y in xs:
            assert any(t[0] - 1e-9 <= x <= t[0] + t[2] + 1e-9 and t[1] - 1e-9 <= y <= t[1] + t[3] + 1e-9 for t in tiles)
    # neighbouring columns and rows overlap, so a small person is whole in at least one tile
    assert tiles[1][0] < tiles[0][0] + tiles[0][2]
    assert tiles[3][1] < tiles[0][1] + tiles[0][3]


def test_a_person_found_on_a_tile_maps_back_to_the_frame():
    batter, _ = S.batting_swing(camera="front_on", fps=30)
    small = _person(_scaled(batter, 0.4, 0.62, 0.55), 30)
    tile = tile_grid()[4]  # middle column, bottom row
    merged = merge_people([], [(tile, _on_tile(small, tile))], ASPECT)
    assert len(merged) == 1
    assert np.allclose(merged[0].xy, small.xy, equal_nan=True)


def test_two_overlapping_people_are_kept_but_a_repeat_is_dropped():
    batter, _ = S.batting_swing(camera="off_side", fps=30)
    b = _person(_scaled(batter, 0.4, 0.5, 0.55), 36)
    umpire = _standing(batter, 0, 0.4, 0.56, 0.55)  # boxes overlap, joints don't
    assert person_box(b) is not None and person_box(umpire) is not None
    tile = tile_grid()[4]
    merged = merge_people([umpire], [(tile, _on_tile(b, tile)), (tile, _on_tile(umpire, tile))], ASPECT)
    assert len(merged) == 2
    assert np.allclose(merged[1].xy, b.xy, equal_nan=True)


def test_a_person_cut_by_an_inner_tile_edge_is_dropped():
    tile = (0.25, 0.0, 0.5, 0.65)
    assert cut_by_inner_edge((0.245, 0.2, 0.4, 0.5), tile)  # left edge is inside the frame
    assert cut_by_inner_edge((0.4, 0.2, 0.6, 0.645), tile)  # bottom edge is inside the frame
    assert not cut_by_inner_edge((0.4, 0.002, 0.6, 0.4), tile)  # top edge is the frame's own
    assert not cut_by_inner_edge((0.3, 0.2, 0.6, 0.5), tile)


class _Fake:
    """A pose model that returns scripted people for each frame index (ignores the pixels)."""

    def __init__(self, people_by_frame=lambda k, rgb: [], name="fake"):
        self._people = people_by_frame
        self.name, self.version = name, "test"
        self.calls = 0

    def process(self, rgb, t_ms, frame_index):
        self.calls += 1
        return RawFramePoses(t_ms=float(t_ms), frame_index=frame_index, people=self._people(frame_index, rgb))

    def close(self):
        pass


def test_tiled_estimator_crops_each_tile_and_maps_people_back():
    batter, _ = S.batting_swing(camera="front_on", fps=30)
    small = _scaled(batter, 0.4, 0.62, 0.55)
    tiles = tile_grid()
    made = []

    def make(n):
        i = len(made) - 1  # -1 = whole frame, then tiles in order
        tile = tiles[i] if i >= 0 else None

        def people(k, rgb):
            if tile is None:
                return []  # too small to be found on the whole frame
            p = _person(small, k)
            box = person_box(p)
            x0, y0, w, h = tile
            if box[0] < x0 or box[2] > x0 + w or box[1] < y0 or box[3] > y0 + h:
                return []
            return [_on_tile(p, tile)]

        est = _Fake(people)
        made.append(est)
        return est

    est = TiledPoseEstimator(make)
    rgb = np.zeros((720, 1280, 3), dtype=np.uint8)
    out = est.process(rgb, 0.0, 30)
    assert len(made) == 1 + len(tiles)
    assert len(out.people) == 1  # found whole in several tiles, kept once
    assert np.nanmax(np.abs(out.people[0].xy - small.xy[30])) < 2e-3


@pytest.fixture
def blank_clip(tmp_path):
    if not ffmpeg_available():
        pytest.skip("ffmpeg not installed")
    path = str(tmp_path / "clip.mp4")
    w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (320, 180))
    for _ in range(90):
        w.write(np.zeros((180, 320, 3), dtype=np.uint8))
    w.release()
    return path


def test_a_batter_only_the_zoomed_pass_finds_is_analysed_and_says_so(blank_clip):
    batter, truth = S.batting_swing(camera="front_on", fps=30)
    small = _scaled(batter, 0.4, 0.5, 0.55)
    first = _Fake()  # finds nobody
    zoomed = _Fake(lambda k, rgb: [_person(small, k)] if k < small.n else [])
    pose = run_pose_stage(blank_clip, "batting", estimator=first, zoom_estimator=lambda: zoomed)
    assert pose.zoomed and zoomed.calls == first.calls
    assert pose.meta()["zoomed"] is True
    r = run_analysis_stage(pose, "batting", AnalysisPreferences())
    imp = next(e for e in r.events if e.type == "impact")
    assert imp.status != "unavailable" and abs(imp.t_ms - truth.events["impact"]) <= 50
    # said where people read about the capture, not only in the raw warning list
    assert any(w.code == "ZOOMED_POSE" and w.message == ZOOM_NOTE for w in r.quality.warnings)


def test_a_clip_whose_delivery_is_found_is_not_run_again(blank_clip):
    batter, _ = S.batting_swing(camera="front_on", fps=30)
    first = _Fake(lambda k, rgb: [_person(batter, k)] if k < batter.n else [])
    made = []
    pose = run_pose_stage(blank_clip, "batting", estimator=first, zoom_estimator=lambda: made.append(1) or _Fake())
    assert not made and not pose.zoomed


def test_when_the_zoomed_pass_finds_nothing_either_the_first_error_stands(blank_clip):
    with pytest.raises(AnalysisError) as err:
        run_pose_stage(blank_clip, "batting", estimator=_Fake(), zoom_estimator=lambda: _Fake())
    assert err.value.code == "NO_PERSON_DETECTED"


def test_without_a_zoom_estimator_a_custom_model_gets_one_pass(blank_clip):
    with pytest.raises(AnalysisError) as err:
        run_pose_stage(blank_clip, "batting", estimator=_Fake())
    assert err.value.code == "NO_PERSON_DETECTED"
