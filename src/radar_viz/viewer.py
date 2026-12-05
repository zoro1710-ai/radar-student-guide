"""Live 3D viewer: point cloud (SNR coloured) + tracked-person markers.

Run:   python -m radar_viz.viewer --cfg config/AOP_6m_default.cfg
Demo:  python -m radar_viz.viewer --demo          (no radar needed, synthetic walker)
"""
from __future__ import annotations

import argparse
import queue
import sys
import threading
from collections import deque

import numpy as np
import pyqtgraph as pg
import pyqtgraph.opengl as gl
from PyQt5 import QtCore, QtWidgets

from .tlv import Frame

SNR_MIN, SNR_MAX = 5.0, 40.0          # colour range, same idea as TI's visualizer


class Viewer(QtWidgets.QMainWindow):
    def __init__(self, frames: "queue.Queue[Frame]", persist: int = 6):
        super().__init__()
        self.setWindowTitle("Radar viewer")
        self.q = frames
        self.history: deque[np.ndarray] = deque(maxlen=persist)   # last N point clouds
        self.status = QtWidgets.QLabel("waiting for data...")

        self.view = gl.GLViewWidget()
        self.view.opts["distance"] = 8
        self.view.setBackgroundColor((20, 20, 24))
        grid = gl.GLGridItem()
        grid.setSize(8, 8)
        grid.setSpacing(0.5, 0.5)
        self.view.addItem(grid)
        self.scatter = gl.GLScatterPlotItem(size=6)
        self.tracks = gl.GLScatterPlotItem(size=22, color=(0.1, 1.0, 0.3, 1.0))
        self.view.addItem(self.scatter)
        self.view.addItem(self.tracks)
        self.cmap = pg.ColorMap([0.0, 1.0], np.array([[131, 238, 255, 255], [255, 0, 0, 255]], np.ubyte))

        central = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(central)
        lay.addWidget(self.status)
        lay.addWidget(self.view, 1)
        self.setCentralWidget(central)
        self.resize(1000, 700)

        self.timer = QtCore.QTimer(self)               # GUI thread polls the queue
        self.timer.timeout.connect(self.poll)
        self.timer.start(30)

    def poll(self) -> None:
        latest = None
        while True:                                    # drain: always draw the newest frame
            try:
                item = self.q.get_nowait()
            except queue.Empty:
                break
            if isinstance(item, BaseException):        # reader thread died: show why
                self.show_error(item)
                return
            latest = item
        if latest is not None:
            self.draw(latest)

    def show_error(self, err: BaseException) -> None:
        self.timer.stop()
        self.status.setStyleSheet("color: white; background: #b91c1c; padding: 6px; font-weight: bold;")
        self.status.setText(f"STOPPED: {err}")
        QtWidgets.QMessageBox.critical(self, "Radar stopped", str(err))

    def draw(self, fr: Frame) -> None:
        self.history.append(fr.points)
        clouds = [p for p in self.history if len(p)]
        if clouds:
            cloud = np.vstack(clouds)
            t = np.clip((cloud[:, 4] - SNR_MIN) / (SNR_MAX - SNR_MIN), 0, 1)
            self.scatter.setData(pos=cloud[:, :3], color=self.cmap.map(t, mode="float"))
        else:
            self.scatter.setData(pos=np.zeros((0, 3)))
        self.tracks.setData(pos=fr.tracks[:, 1:4] if len(fr.tracks) else np.zeros((0, 3)))
        self.status.setText(f"frame {fr.frame_num} | points {len(fr.points)} | "
                            f"tracks {len(fr.tracks)} | err {fr.error}")


def _reader(frame_iter, q: "queue.Queue[Frame]") -> None:
    try:
        for fr in frame_iter:
            if fr.error == 0 or fr.error == 3:
                q.put(fr)
    except Exception as e:                             # hand the error to the GUI thread
        q.put(e)


def main(argv=None) -> int:
    from .radar_link import DEFAULT_CFG, RadarError
    ap = argparse.ArgumentParser()
    ap.add_argument("--cfg", default=DEFAULT_CFG)
    ap.add_argument("--cli", help="CLI COM port, e.g. COM5 (auto-detect if omitted)")
    ap.add_argument("--data", help="DATA COM port, e.g. COM6")
    ap.add_argument("--demo", action="store_true", help="synthetic data, no radar")
    ap.add_argument("--persist", type=int, default=6, help="frames of point-cloud persistence")
    a = ap.parse_args(argv)

    q: "queue.Queue[Frame]" = queue.Queue(maxsize=200)
    radar = None
    if a.demo:
        from .synthetic import synthetic_frames
        it = synthetic_frames(fps=20)
    else:
        from .radar_link import Radar, autodetect_ports, load_cfg
        cli, data = a.cli, a.data
        if not (cli and data):
            cli, data = autodetect_ports()
        if not (cli and data):
            sys.exit("Could not find the two COM ports. Is the CP210x driver installed and the board plugged in?\n"
                     "Or give them yourself: --cli COMx --data COMy")
        try:
            cfg = load_cfg(a.cfg)
            radar = Radar(cli, data)
            radar.send_cfg(cfg)
        except RadarError as e:
            if radar:
                radar.close()
            sys.exit(f"\nERROR: {e}")
        it = radar.frames()

    threading.Thread(target=_reader, args=(it, q), daemon=True).start()
    app = QtWidgets.QApplication(sys.argv)
    win = Viewer(q, a.persist)
    win.show()
    code = app.exec_()
    if radar:
        radar.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
