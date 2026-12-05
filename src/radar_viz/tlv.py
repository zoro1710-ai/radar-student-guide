"""Frame + TLV parser for the TI 3D People Tracking demo (IWR6843 / AWR6843, incl. AOP).

Frame layout on the DATA port (all little-endian):

    [ 8 B magic word ][ 8 x uint32 header ][ TLV ][ TLV ] ... [ padding to 32 B ]
    header = version, totalPacketLen, platform, frameNum, timeCpuCycles,
             numDetectedObj, numTLVs, subFrameNum
    TLV    = [ uint32 type ][ uint32 length ][ payload (length bytes) ]

Reference: radar_toolbox/software_docs/Understanding_UART_Data_Output_Format.html
Based on the structs used in TI's own Python visualizer (parseTLVs.py).
"""
from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field

import numpy as np

MAGIC_WORD = b"\x02\x01\x04\x03\x06\x05\x08\x07"
HEADER_STRUCT = struct.Struct("<Q8I")      # magic(8) + 8 x uint32 = 40 bytes
HEADER_LEN = HEADER_STRUCT.size            # 40
TLV_HEADER = struct.Struct("<2I")          # type, length

# TLV type ids used by the 3D People Tracking demo
TLV_DETECTED_POINTS = 1                    # 4 float / point: x y z doppler (SDK out-of-box demo)
TLV_SPHERICAL_POINTS = 1000                # 4 float / point: range az el doppler
TLV_TARGET_LIST_3D = 1010                  # 3D tracker output
TLV_TARGET_INDEX = 1011                    # 1 byte / point: which track owns it
TLV_TARGET_HEIGHT = 1012                   # per track: tid, maxZ, minZ
TLV_COMPRESSED_POINTS = 1020               # compressed spherical point cloud

# Special values in the target-index TLV
TRACK_INDEX_WEAK_SNR = 253
TRACK_INDEX_BOUNDS = 254
TRACK_INDEX_NOISE = 255

POINT_COLS = ("x", "y", "z", "doppler", "snr", "noise", "track")
TRACK_COLS = ("tid", "x", "y", "z", "vx", "vy", "vz", "ax", "ay", "az", "g", "conf")


@dataclass
class Frame:
    """One decoded radar frame."""
    frame_num: int = 0
    error: int = 0                          # 0 ok, 1 header, 2 TLV header, 3 length mismatch
    points: np.ndarray = field(default_factory=lambda: np.zeros((0, 7)))   # Nx7, see POINT_COLS
    tracks: np.ndarray = field(default_factory=lambda: np.zeros((0, 12)))  # Mx12, see TRACK_COLS
    heights: np.ndarray = field(default_factory=lambda: np.zeros((0, 3)))  # tid, maxZ, minZ


def spherical_to_cartesian(rng, az, el):
    """Radar convention: +Y is straight ahead, +X right, +Z up. Angles in radians."""
    x = rng * np.sin(az) * np.cos(el)
    y = rng * np.cos(az) * np.cos(el)
    z = rng * np.sin(el)
    return x, y, z


def _parse_points_cartesian(payload: bytes, pts_out: list) -> None:
    n = len(payload) // 16
    arr = np.frombuffer(payload[: n * 16], dtype="<f4").reshape(n, 4).astype(np.float64)
    pts_out.append(arr)                      # x y z doppler


def _parse_points_spherical(payload: bytes, pts_out: list) -> None:
    n = len(payload) // 16
    arr = np.frombuffer(payload[: n * 16], dtype="<f4").reshape(n, 4).astype(np.float64)
    x, y, z = spherical_to_cartesian(arr[:, 0], arr[:, 1], arr[:, 2])
    pts_out.append(np.column_stack([x, y, z, arr[:, 3]]))


def _parse_points_compressed(payload: bytes, pts_out: list, snr_out: list) -> None:
    """5 float 'units' then per point: int8 elev, int8 azim, int16 doppler, uint16 range, uint16 snr."""
    unit = struct.Struct("<5f")
    pt = struct.Struct("<2bh2H")
    units = unit.unpack_from(payload, 0)     # elev_unit, azim_unit, dopp_unit, range_unit, snr_unit
    n = (len(payload) - unit.size) // pt.size
    rows = []
    snr = []
    for i in range(n):
        el, az, dop, rng, s = pt.unpack_from(payload, unit.size + i * pt.size)
        rows.append((rng * units[3], az * units[1], el * units[0], dop * units[2]))
        snr.append(s * units[4])
    if rows:
        a = np.asarray(rows)
        x, y, z = spherical_to_cartesian(a[:, 0], a[:, 1], a[:, 2])
        pts_out.append(np.column_stack([x, y, z, a[:, 3]]))
        snr_out.append(np.asarray(snr))


def _parse_tracks(payload: bytes) -> np.ndarray:
    st = struct.Struct("<I27f")              # tid + pos/vel/acc + 16 error-cov + g + confidence
    n = len(payload) // st.size
    out = np.zeros((n, 12))
    for i in range(n):
        d = st.unpack_from(payload, i * st.size)
        out[i] = (d[0], *d[1:10], d[26], d[27])
    return out


def _parse_heights(payload: bytes) -> np.ndarray:
    st = struct.Struct("<I2f")
    n = len(payload) // st.size
    return np.array([st.unpack_from(payload, i * st.size) for i in range(n)]).reshape(n, 3)


def parse_frame(buf: bytes) -> Frame:
    """Decode one full frame (starting at the magic word). Never raises on bad data."""
    fr = Frame()
    if len(buf) < HEADER_LEN or buf[:8] != MAGIC_WORD:
        fr.error = 1
        return fr
    (_magic, _ver, total_len, _plat, fr.frame_num, _cyc,
     n_obj, n_tlv, _sub) = HEADER_STRUCT.unpack_from(buf, 0)

    off = HEADER_LEN
    pts: list = []
    snr: list = []
    index = None
    for _ in range(n_tlv):
        if off + TLV_HEADER.size > len(buf):
            fr.error = 2
            return fr
        t, length = TLV_HEADER.unpack_from(buf, off)
        off += TLV_HEADER.size
        payload = buf[off: off + length]
        off += length
        if t == TLV_DETECTED_POINTS:
            _parse_points_cartesian(payload, pts)
        elif t == TLV_SPHERICAL_POINTS:
            _parse_points_spherical(payload, pts)
        elif t == TLV_COMPRESSED_POINTS:
            _parse_points_compressed(payload, pts, snr)
        elif t == TLV_TARGET_LIST_3D:
            fr.tracks = _parse_tracks(payload)
        elif t == TLV_TARGET_INDEX:
            index = np.frombuffer(payload, dtype=np.uint8)
        elif t == TLV_TARGET_HEIGHT:
            fr.heights = _parse_heights(payload)
        # unknown TLV types are skipped on purpose (length lets us jump over them)

    if pts:
        a = np.vstack(pts)
        fr.points = np.zeros((len(a), 7))
        fr.points[:, :4] = a
        fr.points[:, 6] = TRACK_INDEX_NOISE
        if snr:
            fr.points[:, 4] = np.concatenate(snr)[: len(a)]
        if index is not None and len(index) == len(a):
            fr.points[:, 6] = index

    if 32 * math.ceil(off / 32) != total_len:
        fr.error = 3                          # length mismatch: later frames may be corrupted
    return fr
