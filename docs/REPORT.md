# Radar Report: Installation, PC Interface and Visualizer Design (IWR6843 / AWR6843 AOP)

# 1. Software Installation for the IWR6843 / AWR6843 (AOP) Radar

**Goal:** go from a new PC and a boxed radar to "the radar streams data and I can see it in TI's own visualizer".

> **Assumed hardware:** `IWR6843AOPEVM` (antenna-on-package), powered over USB, running the
> **3D People Tracking** demo. The same steps work for ISK / ODS boards - only the `.cfg`
> file and the `.bin` firmware change (table in section 5).

---

## 1. What you need

| Item | Why |
|---|---|
| IWR6843AOPEVM (Rev F or later, ES2.0 silicon) | TI's 3D people-tracking lab only supports this version |
| Micro-USB cable (data cable, not charge-only) | Power **and** both serial ports. The AOP board needs no separate power supply |
| Windows 10/11 PC | All tools below have Windows builds |
| (Optional) MMWAVEICBOOST carrier + 5 V / 3 A barrel supply | Only if you want the XDS110 debug port. Not needed for normal use |

**Keep in mind:** once an AOP board is snapped at its pre-made break line it can no longer be flashed or put on the carrier.

---

## 2. Install order (the short version)

1. USB driver (CP210x) -> 2. Python + libraries -> 3. TI Radar Toolbox -> 4. UniFlash -> 5. Flash firmware -> 6. Test with TI's visualizer -> 7. Test with **our** viewer.

Nothing else is needed to *run* the demo. CCS and the mmWave SDK are only needed if you want to **rebuild the firmware** (section 8).

---

## 3. Step-by-step

### Step 1 - USB-to-serial driver
The AOP board has a Silicon Labs CP210x chip. Install the **CP210x USB to UART Bridge VCP driver**
(Silicon Labs website), then restart the PC.

Plug the board in. In **Device Manager -> Ports (COM & LPT)** you must see **two** ports:

| Port name in Device Manager | Role | Baud |
|---|---|---|
| `Silicon Labs Dual CP2105 ... : Enhanced COM Port` (or `XDS110 Class Application/User UART`) | **CLI port** - you send the config here | 115200 |
| `Silicon Labs Dual CP2105 ... : Standard COM Port` (or `XDS110 Class Auxiliary Data Port`) | **DATA port** - radar sends frames here | 921600 |

Write both COM numbers down. If you see only one port or a yellow warning sign, the driver is the problem.

> With the MMWAVEICBOOST carrier the names are the `XDS110 ...` ones, and TI asks for the latest XDS110 firmware
> (it ships with Code Composer Studio 10.1+) because old versions drop serial packets.

### Step 2 - Python environment
Python 3.9+ is fine (3.11 was used for this repo).

```powershell
git clone <this-repo-url> radar-getting-started
cd radar-getting-started
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` installs: `numpy`, `pyserial`, `PyQt5`, `pyqtgraph`, `PyOpenGL` (+ `pytest` for tests).

Quick check - this needs **no radar**:

```powershell
python -m pytest -q tests
python -m radar_viz.viewer --demo
```
A window with a green dot walking in circles inside a cloud of points means the Python side is healthy.
(Run these from the repo root with `set PYTHONPATH=src` or `pip install -e .` - see README.)

### Step 3 - TI Radar Toolbox
Download **TI mmWave Radar Toolbox** (this document was written against **4.00.00.05**) from TI's website
or Resource Explorer and unzip/install it somewhere with a short path, e.g. `C:\ti\radar_toolbox_4_00_00_05`.

What is inside (the parts we use):

| Folder | What it holds |
|---|---|
| `source/ti/examples/Out_Of_Box_Demo/` | First demo to run. `prebuilt_binaries/out_of_box_6843_aop.bin` |
| `source/ti/examples/Industrial_and_Personal_Electronics/People_Tracking/3D_People_Tracking/` | Our demo: `prebuilt_binaries/3D_people_track_6843_demo.bin`, `chirp_configs/*.cfg`, `docs/` |
| `tools/visualizers/Applications_Visualizer/` | TI's Python/EXE visualizer (`Industrial_Visualizer.exe`, and the Python source under `common/`) |
| `software_docs/` | `Understanding_UART_Data_Output_Format.html` (frame/TLV spec), `using_uniflash_with_mmwave.html` |
| `hardware_docs/` | `evm_setup_operational_modes.html` (switch settings with pictures) |
| `tools/Adc_Data_Capture_Tool_DCA1000_CLI/` | Raw ADC capture with a DCA1000 board (advanced, not needed here) |

TI's HTML docs have pictures of the SOP switches - **always follow those pictures** for your exact board revision.

### Step 4 - UniFlash (the flashing tool)
Install **UniFlash** (offline installer or the cloud version) from TI. It is what writes the `.bin` firmware
into the radar's flash memory.

### Step 5 - Flash the firmware
Do the **Out-of-Box demo first** (TI's advice: it proves the board, cable and drivers work), then flash the people-tracking firmware.

1. **Put the board in *flashing mode*.** Set the SOP switches as shown in
   `hardware_docs/evm_setup_operational_modes.html` -> *xWRx843AOP EVM's -> AOP Standalone Mode -> Flashing Mode*.
   Plug in USB, then press **NRST** once so the board latches the mode.
2. Close anything that may hold a COM port (serial terminals, visualizers).
3. Open UniFlash -> choose device **IWR6843AOP** (or your exact part) -> *Start*.
4. *Settings & Utilities* tab -> **COM Port** = your **CLI port** number (the Enhanced / User UART one).
5. *Program* tab -> **Meta Image 1 -> Browse** -> pick the `.bin`:

   | Demo | File |
   |---|---|
   | Out-of-box (AOP) | `Out_Of_Box_Demo/prebuilt_binaries/out_of_box_6843_aop.bin` |
   | **3D People Tracking** | `People_Tracking/3D_People_Tracking/prebuilt_binaries/3D_people_track_6843_demo.bin` |

   Leave Meta Image 2-4 empty.
6. Press **NRST**, then click **Load Image**. Wait for `[SUCCESS] Program Load completed successfully`.
7. **Put the board in *functional mode*** (change the switches back as per the TI picture), press **NRST** again.
   The board now boots the new firmware from flash on every power-up.

### Step 6 - Prove it with TI's visualizer
```
<toolbox>\tools\visualizers\Applications_Visualizer\Industrial_Visualizer\Industrial_Visualizer.exe
```
1. COM ports should auto-fill (CLI + DATA). If not, type only the numbers.
2. Demo dropdown: **3D People Tracking**. Click **Connect**.
3. **Select Configuration** -> `.../3D_People_Tracking/chirp_configs/AOP_6m_default.cfg`.
4. **Start and Send Configuration** (takes about 10 s). Walk in front of the radar: points and a tracked box appear.

> **Reset the board (NRST) before sending a new configuration.** The firmware only accepts one `sensorStart`
> per boot.

### Step 7 - Prove it with our code
```powershell
python -m radar_viz.check_link --list          # shows COM ports
python -m radar_viz.check_link --cfg config/AOP_6m_default.cfg --frames 20
python -m radar_viz.viewer --cfg config/AOP_6m_default.cfg
```
Details of what these do are in [02_radar_pc_interface.md](02_radar_pc_interface.md).

---

## 4. Software versions used

| Software | Version | Needed for |
|---|---|---|
| TI Radar Toolbox | 4.00.00.05 | binaries, configs, docs, TI visualizer |
| UniFlash | latest | flashing |
| CP210x VCP driver | latest | COM ports |
| Python | 3.11 | our code |
| numpy / pyserial / PyQt5 / pyqtgraph / PyOpenGL | see `requirements.txt` | our code |
| mmWave SDK 3.5.x + Code Composer Studio | only to rebuild firmware | Section 8 |

## 5. Pick the right pair: board <-> config <-> firmware

| Board | Config file (in `chirp_configs/`) | Firmware |
|---|---|---|
| IWR6843**AOP**EVM | `AOP_6m_default.cfg` (also `AOP_9m_default`, `AOP_9m_sensitive`, `AOP_6m_staticRetention`) | `3D_people_track_6843_demo.bin` |
| IWR6843ISK | `ISK_6m_default.cfg` / `ISK_14m_extended.cfg` | same `.bin` |
| IWR6843ISK-ODS | `ODS_6m_default.cfg` | same `.bin` |

Wrong config for the antenna type = wrong angles, even if everything "works".

## 6. Mounting for people tracking (TI guidance)
- Height **1.5 - 2.5 m**, tilted down **about 10 - 15 deg**.
- Then write the real height and tilt into the cfg line `sensorPosition <height_m> <azimuth_deg> <elevation_deg>`.
  (`AOP_6m_default.cfg` ships with `sensorPosition 1.67 0 15`.) Wrong values shift all tracked positions.

## 7. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Only one COM port / yellow triangle | CP210x driver missing | Install driver, restart PC |
| UniFlash: "failed to connect" | Wrong COM (used Data instead of CLI), wrong SOP switches, or port busy | Use the **CLI** port, check switches, close other programs, power-cycle, reopen UniFlash |
| Config accepted but no data | Board still in flashing mode, or wrong `.bin` | Functional-mode switches + NRST; re-flash |
| `sensorStart` -> `Error` | Config sent twice, or cfg not matching firmware | NRST, send once. Check `trackingCfg` vs `frameCfg`/`profileCfg` |
| Visualizer lag / missing frames | Weak PC, laptop on power-saver | High-performance power plan; lower persistence |
| COM port "Access denied" | Another program owns it | Close TI visualizer / terminals before ours |

## 8. Optional: rebuild the firmware
Needs **mmWave SDK 3.5.x** and **Code Composer Studio**. Import `3D_people_track_68xx_dss` and
`3D_people_track_68xx_mss` from the lab's `src/` folder, **Rebuild the DSS project first, then the MSS project**;
the flashable `3D_people_track_68xx_demo.bin` is produced under the MSS `Debug/` folder.
Full steps: `3D_People_Tracking/docs/3d_people_tracking_user_guide.html`.

---
*Sources: TI Radar Toolbox 4.00.00.05 docs (3D People Tracking user guide, Using UniFlash with mmWave, EVM setup & operational modes, mmWave Applications Visualizer user guide).*


---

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


---

# 3. Steps to Design a Radar Visualizer

A visualizer is **four small programs glued together**: *link* -> *parser* -> *state* -> *view*. Build them in this order, and test each one before the next. The code in `src/radar_viz/` follows exactly these steps (about 500 lines in total).

```
serial port --> raw bytes --> Frame objects --> history / filters --> 3D scene + status bar
 radar_link.py              tlv.py                (viewer.py)          viewer.py
```

## Step 0 - Decide what it must show
Write the answer down before coding. For people tracking:
- **Must have:** live 3D point cloud, tracked-person markers, frame number / point count / error flag.
- **Should have:** colour by SNR, a few frames of persistence, scene box + radar position from the `.cfg`.
- **Nice to have:** record & replay, range-Doppler or range-azimuth heatmap, classifier output (activity), cloud upload.

Pick the demo first - **the visualizer is tied to one firmware's TLV set.**

## Step 1 - Get one frame onto your screen as text
Before any graphics, print `frame N, points, tracks` (`check_link.py`). If this works, the hardware, config and sync are correct.
Most visualizer "bugs" are really config or COM-port problems; this isolates them.

## Step 2 - Write the parser against the spec
- Use `struct` / `numpy.frombuffer` with explicit little-endian formats (`"<I27f"`).
- Loop over `numTLVs`; use **`length` to jump**, never assume sizes. Skip unknown types.
- Return a plain data object (`Frame`: `points` Nx7, `tracks` Mx12, `heights`) - no GUI code inside.
- **Never raise on bad data.** Set an `error` code and return. A radar stream always has some corrupt frames.
- Convert to Cartesian once, in the parser, so every consumer gets x/y/z.

## Step 3 - Test the parser without hardware
Build a *synthetic frame builder* that writes real bytes (`synthetic.py::build_frame`), then:
1. round-trip test: build -> parse -> compare (`tests/test_parser.py`)
2. corrupt tests: bad magic, truncated packet -> must give an error code, not a crash
3. later, add a recorded real frame as a regression test

This also gives you `--demo` mode so you can develop the GUI on a train or a laptop with no radar.

## Step 4 - Isolate the serial port in its own thread
`reader thread -> queue.Queue -> GUI timer`. Rules:
- Only the reader thread touches the serial port; only the GUI thread touches widgets.
- Use a **bounded** queue and have the GUI drain it and draw the newest frame (drop old ones).
- Stop cleanly: send `sensorStop`, close ports, `join` the thread. (Reference: `radar_interface.RadarController.disconnect`.)

## Step 5 - Build the 3D scene
With `pyqtgraph.opengl`:
1. `GLViewWidget` + `GLGridItem` (floor grid, 0.5 m spacing).
2. One `GLScatterPlotItem` for points, one for tracks (bigger, green).
3. **Update data, don't recreate items:** `scatter.setData(pos=..., color=...)` on each frame.
4. Axis convention: **X right, Y forward, Z up** - matches the radar. Say so in the UI.
5. Camera: `view.opts["distance"]` about the room depth; allow mouse rotate / zoom (free with the widget).

## Step 6 - Make the picture meaningful
| Feature | How | In our code |
|---|---|---|
| Colour by SNR | map `(snr - 5) / (40 - 5)` through cyan -> red; out-of-range = white | `viewer.draw` |
| Persistence | `deque(maxlen=N)` of last N point clouds, `vstack` them | `Viewer.history` |
| Track markers | plot `tracks[:, 1:4]`; label with `tid` (add `GLTextItem`) | `viewer.draw` |
| Scene box | read `boundaryBox` / `sensorPosition` from the cfg, draw `GLLinePlotItem` | see `radar_gui/scene_config.py`, `scene_geometry.py` |
| Point size by SNR | `size = log2(snr)` clipped to 2-14 (TI does this) | see `radar_gui/visualizer.py` |
| TI timing quirk | on xWR6843 the track index arrives one frame late -> drop the newest cloud from the accumulated view | see `radar_gui/visualizer.py::_build_cumulative` |

## Step 7 - Controls and status
A minimal toolbar: **Start / Stop**, **Record**, **Persistence** slider, **cfg picker**, status line `frame | points | tracks | err`. Keep the status line - it is your first debugging tool in the field.

## Step 8 - Record and replay
- **Record:** append each frame to a session folder (`data.json` + a flat `data.csv`: frame, timestamp, point index, x, y, z, doppler, snr, noise, track index).
- **Replay:** load the file and feed the **same `Frame` objects** through the **same queue** - then replay mode needs zero changes to the drawing code. Add speed control (0.25x - 4x) with a `QTimer`.
- Save the `.cfg` next to each recording; data without its config is hard to interpret.

## Step 9 - Performance checks
- Target: draw at least as fast as the radar's frame rate (18 fps for the 55 ms default).
- If it lags: lower persistence, cap point size, skip `vstack` when nothing changed, draw every 2nd frame.
- Profile the parser first (`python -m cProfile`) - the compressed-point loop is the usual hot spot; vectorise it with `numpy.frombuffer` + a structured dtype if the cloud is large.

## Step 10 - Test on the real radar
Use the checklist in [02_radar_pc_interface.md](02_radar_pc_interface.md#6-bring-up-checklist-do-these-in-order). Then:
- walk toward/away -> Y changes; walk left/right -> X changes; raise your arm -> Z changes
- stand still 30 s -> the track should persist (this is what `staticBoundaryBox` / static retention is for)
- unplug USB while running -> app must show an error, not hang

## Step 11 - Package
`pip install pyinstaller` -> `pyinstaller --onefile -w -n RadarViewer src/radar_viz/viewer.py`. Ship the `config/` folder next to the exe.

## How this maps to the reference project (`radar_gui`) and TI's visualizer

| Job | Our minimal repo | `radar_gui` (reference) | TI Industrial Visualizer |
|---|---|---|---|
| Serial + cfg | `radar_link.py` | `uart_parser.py`, `radar_interface.py` | `gui_parser.py` |
| Frame/TLV decode | `tlv.py` | `parseFrame.py`, `parseTLVs.py`, `tlv_defines.py` | `common/parseFrame.py`, `parseTLVs.py` |
| 3D view | `viewer.py` | `visualizer.py`, `gui.py` | `gui_core.py`, `gui_threads.py`, `Demo_Classes/people_tracking.py` |
| Record / replay | *(extend)* | `recorder.py`, `replayer.py`, `recorder_gui.py` | "Save Data to File" checkbox |
| Scene box | *(extend)* | `scene_config.py`, `scene_geometry.py` | built into the demo class |
| ML on top | - | `train_model.py`, `predictor.py` (XGBoost activity classes) | `Demo_Classes/*` classifiers |
| Test without radar | `synthetic.py` | `replayer.py` | replay mode |

**Suggested learning path:** run TI's visualizer -> run our `--demo` -> run `check_link` on hardware -> run our viewer on hardware -> read `radar_gui/gui.py` for the record/replay features -> read TI's `Demo_Classes/people_tracking.py` for the full-featured version.

## Design rules we followed (steal these)
1. **Parser has no GUI imports.** It can be tested and reused anywhere.
2. **One `Frame` type** flows through live, replay, synthetic and recorded data.
3. **Spec first, code second.** The TLV tables are copied from TI's doc, not guessed.
4. **Fail soft.** Bad frames are flagged, not fatal.
5. **Hardware optional.** `--demo` mode keeps development unblocked.

---
*Sources: TI mmWave Applications Visualizer User Guide, `Understanding_UART_Data_Output_Format.html`, `radar_gui` reference project, TI `gui_threads.py` / `people_tracking.py` conventions as mirrored in `radar_gui/visualizer.py`.*
