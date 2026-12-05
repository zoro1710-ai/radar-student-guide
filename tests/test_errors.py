"""The beginner-facing error paths: each must give a clear RadarError, never a hang or raw traceback."""
import os
import queue
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from radar_viz import radar_link                     # noqa: E402
from radar_viz.radar_link import DEFAULT_CFG, Radar, RadarError, load_cfg   # noqa: E402


class FakeSerial:
    """Answers each CLI line with the given replies (list of lists of lines)."""
    def __init__(self, answers=None, data=b""):
        self.answers = list(answers or [])
        self.pending = []
        self.data = bytearray(data)
        self.is_open = True

    def write(self, b):
        self.pending = list(self.answers.pop(0)) if self.answers else []

    def readline(self):
        return (self.pending.pop(0) + "\r\n").encode() if self.pending else b""

    def read(self, n):
        out, self.data = bytes(self.data[:n]), self.data[n:]
        return out

    def reset_input_buffer(self):
        pass

    def close(self):
        self.is_open = False


def _radar(cli, data=None):
    r = object.__new__(Radar)
    r.cli, r.data = cli, data or FakeSerial()
    return r


def test_default_cfg_found_from_any_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert os.path.isfile(DEFAULT_CFG)
    assert load_cfg()[-1] == "sensorStart"


def test_missing_cfg_is_clear():
    with pytest.raises(RadarError, match="Config file not found"):
        load_cfg("nope.cfg")


def test_bad_port_is_clear():
    with pytest.raises(RadarError, match="does not exist|Could not open"):
        Radar("COM98", "COM99")


def test_silent_radar_is_clear():
    with pytest.raises(RadarError, match="does not answer"):
        _radar(FakeSerial()).send_cfg(["sensorStop", "flushCfg", "dfeDataOutputMode 1", "sensorStart"])


def test_rejected_start_says_press_nrst():
    answers = [["sensorStop", "Done"], ["sensorStart", "Error -1"]]
    with pytest.raises(RadarError, match="NRST"):
        _radar(FakeSerial(answers)).send_cfg(["sensorStop", "sensorStart"])


def test_no_data_is_clear(monkeypatch):
    with pytest.raises(RadarError, match="No data"):
        next(_radar(FakeSerial()).frames())


def test_viewer_reader_hands_error_to_gui():
    from radar_viz.viewer import _reader

    def boom():
        raise RadarError("Lost the radar")
        yield  # pragma: no cover

    q = queue.Queue()
    _reader(boom(), q)
    assert isinstance(q.get_nowait(), RadarError)


def test_module_exposes_names():
    assert hasattr(radar_link, "autodetect_ports")
