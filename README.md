# Radar Getting Started - IWR6843 / AWR6843 (AOP) -> PC -> 3D Visualizer

A clone-and-go guide plus a small working code base for TI mmWave radar:

1. **Software installation** - drivers, Radar Toolbox, UniFlash, flashing the firmware
2. **Radar <-> PC interface** - serial ports, `.cfg` protocol, frame/TLV format, reading frames reliably
3. **Designing a visualizer** - step-by-step build of a live 3D point-cloud + people-tracking viewer

Written from TI **Radar Toolbox 4.00.00.05** and the `radar_gui` reference project (AOP 3D people tracking).

| Read this | File |
|---|---|
| 1. Software installation | [docs/01_software_installation.md](docs/01_software_installation.md) |
| 2. Interface with the PC | [docs/02_radar_pc_interface.md](docs/02_radar_pc_interface.md) |
| 3. Design a visualizer | [docs/03_design_a_visualizer.md](docs/03_design_a_visualizer.md) |
| All three as one document | [docs/REPORT.docx](docs/REPORT.docx) / [docs/REPORT.md](docs/REPORT.md) |

## Quick start

```powershell
git clone <this-repo-url> radar-getting-started
cd radar-getting-started
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

**No radar yet? Try the demo and tests first:**
```powershell
python -m pytest -q tests
python -m radar_viz.viewer --demo
```

**With the radar** (after flashing - see doc 1):
```powershell
python -m radar_viz.check_link --list                       # find the two COM ports
python -m radar_viz.check_link --cfg config/AOP_6m_default.cfg --frames 20
python -m radar_viz.viewer --cfg config/AOP_6m_default.cfg  # live 3D view
```
If auto-detect fails: add `--cli COM5 --data COM6`. Press the board's **NRST** before every new run
(the firmware accepts one `sensorStart` per boot).

## Repo layout

```
config/AOP_6m_default.cfg      TI default chirp + tracker config for the AOP EVM
src/radar_viz/
    tlv.py                     frame + TLV parser (no GUI code)       <- doc 2, sections 3-4
    radar_link.py              COM-port detect, send .cfg, read frames <- doc 2, sections 1-2
    viewer.py                  PyQt5 + pyqtgraph 3D viewer             <- doc 3
    synthetic.py               builds real-format frames, no hardware  <- doc 3, step 3
    check_link.py              no-GUI hardware smoke test              <- doc 2, section 6
tests/test_parser.py           parser round-trip + corrupt-data tests
docs/                          the three documents + build_report.py
```

## What is and is not verified

- **Verified here:** parser round-trip tests pass; the viewer runs on synthetic frames (headless Qt).
- **Not verified here:** live communication with a physical radar. `radar_link.py` follows the same
  protocol as the working `radar_gui` project and TI's visualizer, but run `check_link` first on your board.
- Switch (SOP) positions are **not** copied into these docs - use the pictures in TI's
  `hardware_docs/evm_setup_operational_modes.html` for your board revision.
- TI firmware `.bin` files are **not** included (TI licence); they come from the Radar Toolbox.

## Rebuild the combined report
```powershell
pip install python-docx
python docs/build_report.py
```

## References
- TI mmWave Radar Toolbox 4.00.00.05: `software_docs/Understanding_UART_Data_Output_Format.html`,
  `source/ti/examples/.../3D_People_Tracking/docs/`, `tools/visualizers/Applications_Visualizer/`
- `radar_gui` project (recorder, replayer, scene box, activity classifier) for features beyond this minimal viewer
