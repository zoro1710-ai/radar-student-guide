# Radar Student Guide - IWR6843 / AWR6843 (AOP)

**Start here: [docs/Radar_Student_Guide.docx](docs/Radar_Student_Guide.docx)** (PDF copy: [docs/Radar_Student_Guide.pdf](docs/Radar_Student_Guide.pdf)).
It is a 24-page step-by-step guide with screenshots:

1. **Install the software** - CP210x driver, UniFlash, mmWave SDK, Radar Toolbox, Python, flashing the firmware
2. **Connect the radar to the PC** - COM ports, `.cfg` file, data frames, bring-up checklist
3. **Build a visualizer** - 11 steps, plus student exercises

This repo holds the starter code that the guide uses.

## Quick start

```powershell
git clone <this-repo-url> radar-getting-started
cd radar-getting-started
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .

python -m pytest -q tests              # no radar needed
python -m radar_viz.viewer --demo      # fake walking person, no radar needed
```

With the radar (after flashing, see the guide):
```powershell
python -m radar_viz.check_link --list
python -m radar_viz.check_link --cfg config/AOP_6m_default.cfg --frames 20
python -m radar_viz.viewer --cfg config/AOP_6m_default.cfg
```
Press the board's **NRST** button before every new run.

## Layout

```
docs/Radar_Student_Guide.docx   the guide (edit via docs/build_student_guide.py)
docs/images/                    screenshots from the videos + diagrams
config/AOP_6m_default.cfg       TI default settings for the AOP board
src/radar_viz/                  tlv.py (parser), radar_link.py (serial), viewer.py (3D), synthetic.py, check_link.py
tests/test_parser.py
tools_media/                    scripts that cut the screenshots and draw the diagrams
```

## Honest status
- Verified: parser tests pass, viewer runs on fake frames.
- **Not verified:** live communication with a real radar. Run `check_link` first on your board.
- SOP switch positions are not copied here; use TI's pictures in `hardware_docs/evm_setup_operational_modes.html`.
- TI firmware `.bin` files are not included; they come from the Radar Toolbox.

Rebuild the guide: `pip install python-docx` then `python docs/build_student_guide.py`.
