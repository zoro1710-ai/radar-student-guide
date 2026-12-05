"""No-GUI smoke test: list COM ports, send the cfg, print a few frames.

    python -m radar_viz.check_link --cfg config/AOP_6m_default.cfg --frames 20
This is the FIRST thing to run on new hardware - if this works, the GUI will too.
"""
from __future__ import annotations

import argparse
import logging
import sys
from itertools import islice

from serial.tools import list_ports

from .radar_link import DEFAULT_CFG, Radar, RadarError, autodetect_ports, load_cfg


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cfg", default=DEFAULT_CFG)
    ap.add_argument("--cli")
    ap.add_argument("--data")
    ap.add_argument("--frames", type=int, default=20)
    ap.add_argument("--list", action="store_true", help="only list COM ports and exit")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    print("COM ports:")
    for p in list_ports.comports():
        print(f"  {p.device:8s} {p.description}")
    if a.list:
        return 0

    cli, data = (a.cli, a.data) if (a.cli and a.data) else autodetect_ports()
    print(f"\nUsing CLI={cli}  DATA={data}")
    if not (cli and data):
        print("Could not detect both ports. Install CP210x driver / pass --cli --data.")
        return 1

    radar = None
    try:
        cfg = load_cfg(a.cfg)
        radar = Radar(cli, data)
        radar.send_cfg(cfg)
        for fr in islice(radar.frames(), a.frames):
            print(f"frame {fr.frame_num:6d}  points={len(fr.points):3d}  "
                  f"tracks={len(fr.tracks)}  err={fr.error}")
    except RadarError as e:
        print(f"\nERROR: {e}")
        return 1
    finally:
        if radar:
            radar.close()
    print("\nPASS. Press the NRST button on the board before the next run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
