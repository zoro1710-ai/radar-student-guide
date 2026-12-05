"""Build REAL radar-format byte frames from fake data, so the parser and viewer can be
tested without hardware. The bytes follow exactly the layout the IWR6843 sends."""
from __future__ import annotations

import math
import struct
import time
from typing import Iterator

import numpy as np

from .tlv import (HEADER_STRUCT, MAGIC_WORD, TLV_COMPRESSED_POINTS, TLV_TARGET_INDEX,
                  TLV_TARGET_LIST_3D, Frame, parse_frame)


def _tlv(t: int, payload: bytes) -> bytes:
    return struct.pack("<2I", t, len(payload)) + payload


def build_frame(frame_num: int, rng_az_el_dop_snr: np.ndarray, tracks: list[tuple]) -> bytes:
    """rng_az_el_dop_snr: Nx5 (metres, rad, rad, m/s, snr). tracks: (tid, x, y, z) tuples."""
    units = (0.01, 0.01, 0.1, 0.01, 0.1)     # elev, azim, doppler, range, snr units
    body = struct.pack("<5f", *units)
    for r, az, el, d, s in rng_az_el_dop_snr:
        body += struct.pack("<2bh2H", round(el / units[0]), round(az / units[1]),
                            round(d / units[2]), round(r / units[3]), round(s / units[4]))
    tlvs = [_tlv(TLV_COMPRESSED_POINTS, body)]
    tlvs.append(_tlv(TLV_TARGET_INDEX, bytes([0] * len(rng_az_el_dop_snr))))
    tb = b""
    for tid, x, y, z in tracks:
        tb += struct.pack("<I27f", tid, x, y, z, *([0.0] * 24))
    if tb:
        tlvs.append(_tlv(TLV_TARGET_LIST_3D, tb))
    payload = b"".join(tlvs)
    total = HEADER_STRUCT.size + len(payload)
    total_padded = 32 * math.ceil(total / 32)
    header = HEADER_STRUCT.pack(int.from_bytes(MAGIC_WORD, "little"), 0x03050001, total_padded,
                                0xA6843, frame_num, 0, len(rng_az_el_dop_snr), len(tlvs), 0)
    return header + payload + b"\x00" * (total_padded - total)


def synthetic_frames(fps: float = 20.0) -> Iterator[Frame]:
    """A 'person' walking in a circle 3 m in front of the radar, plus noise points."""
    rng = np.random.default_rng(0)
    n = 0
    while True:
        a = n / fps * 0.5
        cx, cy = 1.5 * math.sin(a), 3.0 + 1.0 * math.cos(a)
        pts = rng.normal([cx, cy, 1.0], [0.2, 0.2, 0.4], size=(25, 3))
        r = np.linalg.norm(pts, axis=1)
        az = np.arctan2(pts[:, 0], pts[:, 1])
        el = np.arcsin(np.clip(pts[:, 2] / r, -1, 1))
        arr = np.column_stack([r, az, el, rng.normal(0, 0.5, 25), rng.uniform(8, 35, 25)])
        yield parse_frame(build_frame(n, arr, [(1, cx, cy, 1.0)]))
        n += 1
        time.sleep(1 / fps)
