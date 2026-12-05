# 2. How the Radar Talks to the PC

**One sentence:** you send *text commands* to the radar on one serial port, and the radar sends back *binary frames* on a second serial port, 10-20 times every second.

```
 PC (Python)                                     IWR6843AOPEVM
 -----------                                     -------------
 CLI port  (115200 baud)  --- "channelCfg ..." -->  [ config commands ]
                          <-- "Done"            --
 DATA port (921600 baud)  <== binary frame ======   [ chirps -> FFT -> detect -> track ]
                          <== binary frame ======
```

## 1. The physical link

| Part | Fact |
|---|---|
| Cable | Micro-USB. Gives power + two virtual COM ports |
| Chip | Silicon Labs CP210x (AOP standalone) or XDS110 (on MMWAVEICBOOST) |
| CLI port | `Enhanced COM Port` / `Application/User UART`. **115200 8N1** |
| DATA port | `Standard COM Port` / `Auxiliary Data Port`. **921600 8N1** |

Our code finds the ports by their description text (`radar_link.autodetect_ports`). If that fails, give them by hand:
`--cli COM5 --data COM6`, or set `RADAR_CLI_COM` / `RADAR_DATA_COM`.

## 2. Control path: the `.cfg` file

A `.cfg` file is just a list of CLI commands, one per line. Lines starting with `%` are comments. The PC sends
each line, then reads the reply: the radar echoes the command and then prints `Done`
(or an error message). **Wait for `Done` before sending the next line.**

Rules that cause 90 % of "it doesn't work" problems:

1. Always end with `sensorStart`. Frames only flow after it.
2. **Reset (NRST) the board before sending a config again** - one `sensorStart` per boot.
3. Wait ~30 ms between lines; drain every reply line (an error prints extra lines that would otherwise
   confuse the next read).
4. `sensorStop` before closing the program.

### What the important lines of `AOP_6m_default.cfg` mean

| Command | Example | Meaning |
|---|---|---|
| `dfeDataOutputMode 1` | | Normal frame-based chirping |
| `channelCfg 15 7 0` | | RX mask `15` = 4 receive antennas, TX mask `7` = 3 transmit antennas |
| `adcCfg 2 1` | | 16-bit ADC, complex output |
| `profileCfg 0 60.75 30 25 59.10 ... 54.71 ... 96 2950 ...` | | One chirp type: start 60.75 GHz, idle 30 us, ramp ends at 59.10 us, **slope 54.71 MHz/us**, **96 ADC samples**, sample rate 2950 ksps |
| `chirpCfg 0..2 ...` | | The 3 chirps of one loop, one per TX antenna (this is how elevation/azimuth angle is made) |
| `frameCfg 0 2 96 0 55.00 1 0` | | Chirps 0-2, **96 loops** per frame (=288 chirps), **frame period 55 ms** (~18 frames/s) |
| `dynamicRACfarCfg`, `staticRACfarCfg` | | Detection thresholds (moving / stationary objects) |
| `antGeometry0/1`, `antPhaseRot`, `fovCfg` | | Antenna layout of the AOP package + field of view (70 deg) |
| `compRangeBiasAndRxChanPhase` | | Calibration (leave default) |
| `staticBoundaryBox`, `boundaryBox`, `presenceBoundaryBox` | | Box (x min/max, y min/max, z min/max in metres) inside which people are tracked |
| `sensorPosition 1.67 0 15` | | Radar height 1.67 m, azimuth tilt 0 deg, elevation tilt 15 deg |
| `gatingParam`, `stateParam`, `allocationParam`, `maxAcceleration`, `trackingCfg` | | Tracker tuning (when a track is born / lives / dies) |
| `sensorStart` | | **Go.** |

Two useful formulas to sanity-check a profile:

- **Range resolution** = c / (2 x B), where B = slope x (samples / sample-rate).
  Here B = 54.71 MHz/us x (96 / 2.95 MHz = 32.5 us) = about 1.78 GHz -> **about 8.4 cm**.
- **Frame rate** = 1000 / frame period (ms) = 1000 / 55 = **about 18 fps**. Our viewer should never be slower than this.

TI's tuning guides (in `People_Tracking/docs/`) explain every number. Change values only after reading them,
and keep `trackingCfg` consistent with `frameCfg` / `profileCfg`, otherwise `sensorStart` fails.

## 3. Data path: what a frame looks like

Everything is **little-endian**. One packet per frame:

```
+--------------------+-------------+-----------+-----------+-----+----------+
| Magic word (8 B)   | Header      | TLV 1     | TLV 2     | ... | padding  |
| 02 01 04 03 06 05  | 32 B        | 8 B head  | 8 B head  |     | to a     |
| 08 07              | (8 x u32)   | + payload | + payload |     | multiple |
+--------------------+-------------+-----------+-----------+-----+ of 32 B  +
```

**Header (40 bytes total):** magic(8) - version - **totalPacketLen** - platform (`0xA6843`) - **frameNum** -
timeCpuCycles - **numDetectedObj** - **numTLVs** - subFrameNum.

**TLV = Type-Length-Value:** `uint32 type`, `uint32 length` (payload bytes only), then the payload.
You can skip any TLV you do not understand by jumping `length` bytes - this is why the format is easy to extend.

### TLVs sent by the 3D People Tracking demo

| Type | Name | Payload |
|---|---|---|
| **1020** | Compressed point cloud | 5 floats of *units*, then per point: `int8 elevation, int8 azimuth, int16 doppler, uint16 range, uint16 snr` |
| **1010** | 3D target list (tracks) | per target: `uint32 tid` + 27 floats: pos xyz, vel xyz, acc xyz, 16 error-covariance values, `g`, `confidence` |
| **1011** | Target index | 1 byte per point = id of the track that owns it. `253` weak SNR, `254` outside boundary, `255` noise |
| **1012** | Target height | per target: `uint32 tid, float maxZ, float minZ` |

(TLV 1 = plain float x/y/z/doppler points, used by the out-of-box demo; the full list of ids is in the toolbox doc
*Understanding UART Data Output Format*.)

### Decompressing the point cloud

```
range     = range_int   x units[3]       (metres)
azimuth   = azim_int    x units[1]       (radians)
elevation = elev_int    x units[0]       (radians)
doppler   = doppler_int x units[2]       (m/s)
snr       = snr_int     x units[4]
x = range * sin(az) * cos(el)      <- right
y = range * cos(az) * cos(el)      <- forward (away from the radar)
z = range * sin(el)                <- up
```
This is implemented in [`src/radar_viz/tlv.py`](../src/radar_viz/tlv.py).

## 4. Reading frames reliably (the sync problem)

The DATA port is a continuous byte stream - nothing marks where frames start except the **magic word**. So:

1. Read **one byte at a time** until the 8 magic bytes match in order (reset the match counter on any mismatch).
2. Read 4 bytes (version) and 4 bytes (**totalPacketLen**).
3. Read the remaining `totalPacketLen - 16` bytes.
4. Parse. Check that your running byte count, rounded **up to a multiple of 32**, equals `totalPacketLen`.
   If it does not, flag the frame (`error = 3`) - later frames may be damaged.

If nothing arrives for ~12 s, raise a timeout with a helpful message (wrong port / `sensorStart` failed / board in flash mode).
All of this is in [`radar_link.py`](../src/radar_viz/radar_link.py) (`_read_raw_frame`).

## 5. Threading: never read the serial port on the GUI thread

```
 [reader thread]  --Frame objects-->  [queue]  --poll every 30 ms-->  [GUI thread draws newest frame]
```
The serial read blocks. If it ran in the GUI thread the window would freeze. Our viewer drains the queue and draws only the
**latest** frame, so a slow PC drops old frames instead of falling behind.

## 6. Bring-up checklist (do these in order)

| # | Command | Pass looks like |
|---|---|---|
| 1 | `python -m radar_viz.check_link --list` | Two ports with Silicon Labs / XDS110 names |
| 2 | `python -m radar_viz.check_link --frames 20` | Every cfg line shows `ok`, then 20 lines `frame N points=.. tracks=.. err=0` |
| 3 | `python -m radar_viz.viewer` | 3D window, points move when you walk |
| 4 | Walk 3-5 m away | A green track marker follows you |

If step 2 fails: close TI's visualizer, press NRST, retry. `err=3` frames now and then are usually USB/CPU load;
constant `err=3` means a baud / cable / driver problem.

## 7. Recording and replay
Store every `Frame` (points, tracks, timestamp) as JSON or CSV so you can analyse offline or train models without the
radar. The reference project does this in `radar_gui/recorder.py` (CSV per point + `data.json` per session) and
`replayer.py` (plays back at 0.25x - 4x). TI's own visualizer writes `replayXX.json` files every 100 frames.

## 8. Other ways to get data (when UART is not enough)
- **Raw ADC / radar cube:** DCA1000EVM + mmWave Studio (`tools/Adc_Data_Capture_Tool_DCA1000_CLI`).
- **SPI / CAN output:** `tools/SPI_Data_Capture`, `source/.../CAN_Data_Output`.
- **Remote radar over network:** `tools/remote_access/server.py` + `client.py`.

---
*Sources: Radar Toolbox `Understanding_UART_Data_Output_Format.html`, TI `parseTLVs.py` / `gui_parser.py` / `parseFrame.py`, and the `radar_gui` reference project (`radar_interface.py`, `uart_parser.py`).*
