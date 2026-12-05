import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from radar_viz.synthetic import build_frame          # noqa: E402
from radar_viz.tlv import MAGIC_WORD, parse_frame    # noqa: E402


def _frame(n_pts=5):
    arr = np.array([[3.0, 0.1, 0.05, 0.5, 20.0]] * n_pts)
    return build_frame(7, arr, [(2, 0.3, 3.0, 1.0)])


def test_roundtrip_points_and_tracks():
    fr = parse_frame(_frame())
    assert fr.error == 0 and fr.frame_num == 7
    assert fr.points.shape == (5, 7)
    # range 3.0 m at az 0.1 rad, el 0.05 rad -> y ~ 3*cos(.1)*cos(.05)
    assert abs(fr.points[0, 1] - 3.0 * np.cos(0.1) * np.cos(0.05)) < 0.05
    assert abs(fr.points[0, 4] - 20.0) < 0.2           # SNR survives compression
    assert fr.tracks.shape == (1, 12) and fr.tracks[0, 0] == 2
    assert abs(fr.tracks[0, 2] - 3.0) < 1e-5


def test_bad_magic_is_error_not_crash():
    assert parse_frame(b"\x00" * 64).error == 1


def test_truncated_frame_flags_error():
    fr = parse_frame(_frame()[:70])
    assert fr.error != 0


def test_magic_word_constant():
    assert _frame()[:8] == MAGIC_WORD
