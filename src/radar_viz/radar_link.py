"""Serial side of the radar: find COM ports, send the .cfg, and read frames.

IWR6843 / AWR6843 (incl. AOP EVM) shows up as TWO COM ports:
    CLI  port ("Enhanced COM Port" / "XDS110 Class Application/User UART") @ 115200
    DATA port ("Standard COM Port" / "XDS110 Class Auxiliary Data Port")    @ 921600
"""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from typing import Iterator

import serial
from serial.tools import list_ports

from .tlv import MAGIC_WORD, Frame, parse_frame

log = logging.getLogger(__name__)

CLI_BAUD = 115200
DATA_BAUD = 921600
_CLI_NAMES = ("Enhanced COM Port", "XDS110 Class Application/User UART")
_DATA_NAMES = ("Standard COM Port", "XDS110 Class Auxiliary Data Port")


def autodetect_ports() -> tuple[str | None, str | None]:
    """Return (cli_port, data_port). Env vars RADAR_CLI_COM / RADAR_DATA_COM override."""
    cli, data = os.environ.get("RADAR_CLI_COM"), os.environ.get("RADAR_DATA_COM")
    if cli and data:
        return cli, data
    for p in list_ports.comports():
        desc = p.description or ""
        if any(n in desc for n in _CLI_NAMES):
            cli = p.device
        if any(n in desc for n in _DATA_NAMES):
            data = p.device
    return cli, data


# config/AOP_6m_default.cfg in the repo, found no matter which folder you run from
DEFAULT_CFG = str(Path(__file__).resolve().parents[2] / "config" / "AOP_6m_default.cfg")


class RadarError(RuntimeError):
    """A problem with a plain-English explanation, safe to show to a student."""


def load_cfg(path: str | None = None) -> list[str]:
    """Read a .cfg file, dropping blank lines and '%' comments."""
    path = path or DEFAULT_CFG
    if not os.path.isfile(path):
        raise RadarError(f"Config file not found: {path}\n"
                         f"Give the full path with --cfg, or run from the repository folder.")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return [ln.strip() for ln in f if ln.strip() and not ln.lstrip().startswith("%")]


def _open(port: str, baud: int, role: str) -> serial.Serial:
    try:
        return serial.Serial(port, baud, timeout=0.6)
    except serial.SerialException as e:
        msg = str(e)
        if "Access is denied" in msg or "PermissionError" in msg:
            hint = "Another program is using it. Close TI's visualizer, UniFlash and serial terminals."
        elif "FileNotFoundError" in msg or "cannot find" in msg:
            hint = "This COM port does not exist. Check the number in Device Manager -> Ports (COM & LPT)."
        else:
            hint = "Unplug and replug the USB cable, then try again."
        raise RadarError(f"Could not open the {role} port {port}.\n{hint}") from e


class Radar:
    def __init__(self, cli_port: str, data_port: str):
        self.cli = _open(cli_port, CLI_BAUD, "CLI")
        try:
            self.data = _open(data_port, DATA_BAUD, "DATA")
        except RadarError:
            self.cli.close()
            raise
        self.data.reset_input_buffer()

    # ---- configuration -------------------------------------------------
    def send_cfg(self, lines: list[str]) -> None:
        """Send each CLI command and wait for 'Done'. Raises if sensorStart is rejected."""
        silent = 0
        for n, line in enumerate(lines):
            time.sleep(0.03)
            self.cli.write((line + "\n").encode())
            reply = []
            for _ in range(6):                       # echo, then 'Done' or an error
                r = self.cli.readline().decode("utf-8", "replace").strip()
                if not r:
                    break
                reply.append(r)
                if r == "Done":
                    break
            ok = "Done" in reply
            log.info("%-60s %s", line[:60], "ok" if ok else f"-> {reply}")
            silent = silent + 1 if not reply else 0
            if n < 3 and silent == 3:
                raise RadarError(
                    "The radar does not answer on the CLI port.\n"
                    "Check: (1) S3 switch is OFF (functional mode), (2) you pressed NRST after setting it,\n"
                    "(3) the firmware was flashed with UniFlash, (4) --cli is the Enhanced/User UART port.")
            if not ok and line.startswith("sensorStart"):
                raise RadarError(
                    f"sensorStart was rejected: {reply}\n"
                    "Press the NRST button on the board and run again (one start per power-up).\n"
                    "If it still fails, the .cfg file does not match the firmware.")
        time.sleep(0.03)
        self.cli.reset_input_buffer()

    def stop(self) -> None:
        try:
            self.cli.write(b"sensorStop\n")
        except serial.SerialException:
            pass

    def close(self) -> None:
        self.stop()
        for s in (self.cli, self.data):
            if s.is_open:
                s.close()

    # ---- data ----------------------------------------------------------
    def _read_raw_frame(self) -> bytes:
        """Hunt for the magic word, then read exactly one packet."""
        idx, buf, timeouts = 0, bytearray(), 0
        while True:
            b = self.data.read(1)
            if not b:
                timeouts += 1
                if timeouts >= 20:
                    raise RadarError(
                        "No data from the radar for 12 seconds.\n"
                        "Check that --data is the Standard COM / Auxiliary Data port, "
                        "and that sensorStart said 'ok'. Press NRST and run again.")
                continue
            if b[0] == MAGIC_WORD[idx]:
                buf += b
                idx += 1
                if idx == 8:
                    break
            else:
                idx, buf = 0, bytearray()
        buf += self.data.read(4)                      # version
        length_bytes = self.data.read(4)              # total packet length (incl. header)
        buf += length_bytes
        total = int.from_bytes(length_bytes, "little")
        buf += self.data.read(max(0, total - 16))
        return bytes(buf)

    def frames(self) -> Iterator[Frame]:
        while True:
            try:
                raw = self._read_raw_frame()
            except serial.SerialException as e:
                raise RadarError("Lost the radar - was the USB cable unplugged?") from e
            yield parse_frame(raw)
