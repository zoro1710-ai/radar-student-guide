"""Serial side of the radar: find COM ports, send the .cfg, and read frames.

IWR6843 / AWR6843 (incl. AOP EVM) shows up as TWO COM ports:
    CLI  port ("Enhanced COM Port" / "XDS110 Class Application/User UART") @ 115200
    DATA port ("Standard COM Port" / "XDS110 Class Auxiliary Data Port")    @ 921600
"""
from __future__ import annotations

import logging
import os
import time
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


def load_cfg(path: str) -> list[str]:
    """Read a .cfg file, dropping blank lines and '%' comments."""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return [ln.strip() for ln in f if ln.strip() and not ln.lstrip().startswith("%")]


class Radar:
    def __init__(self, cli_port: str, data_port: str):
        self.cli = serial.Serial(cli_port, CLI_BAUD, timeout=0.6)
        self.data = serial.Serial(data_port, DATA_BAUD, timeout=0.6)
        self.data.reset_input_buffer()

    # ---- configuration -------------------------------------------------
    def send_cfg(self, lines: list[str]) -> None:
        """Send each CLI command and wait for 'Done'. Raises if sensorStart is rejected."""
        for line in lines:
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
            if not ok and line.startswith("sensorStart"):
                raise RuntimeError(f"sensorStart rejected: {reply}")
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
                    raise TimeoutError("No data from radar (check cfg, COM ports, SOP mode)")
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
            yield parse_frame(self._read_raw_frame())
