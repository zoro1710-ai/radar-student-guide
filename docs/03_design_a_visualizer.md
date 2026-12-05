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
