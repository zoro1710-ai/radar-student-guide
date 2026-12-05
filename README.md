# Radar Student Guide - IWR6843 / AWR6843 (AOP)

## Start here: the student guide

| | |
|---|---|
| **Read it in the browser** | [docs/Radar_Student_Guide.pdf](docs/Radar_Student_Guide.pdf) (GitHub shows the PDF inline) |
| **Download PDF** | [Radar_Student_Guide.pdf](https://github.com/zoro1710-ai/radar-student-guide/raw/main/docs/Radar_Student_Guide.pdf) |
| **Download Word (editable)** | [Radar_Student_Guide.docx](https://github.com/zoro1710-ai/radar-student-guide/raw/main/docs/Radar_Student_Guide.docx) |

A 29-page step-by-step guide with screenshots and board pictures:

0. **Before the lab day** - TI account, big downloads
1. **Install the software** - CP210x driver, UniFlash, Radar Toolbox, Python, flashing the firmware (S3 switch, NRST)
2. **Connect the radar to the PC** - COM ports, `.cfg` file, data frames, bring-up checklist, error messages explained
3. **Build a visualizer** - 12 steps, plus student exercises

This repo holds the starter code that the guide uses.

## Quick start (Windows PowerShell)

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned     # once per PC, answer Y
git clone https://github.com/zoro1710-ai/radar-student-guide.git
cd radar-student-guide
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .

python -m pytest -q tests              # 12 passed, no radar needed
python -m radar_viz.viewer --demo      # fake walking person, no radar needed
```

No Git? Click the green **Code** button above -> **Download ZIP**, extract it, then run the same commands
from inside the `radar-student-guide-main` folder (skip the `git clone` line).

With the radar (after flashing, see the guide). **Press the board's NRST button before every run:**
```powershell
python -m radar_viz.check_link --list
python -m radar_viz.check_link --frames 20
python -m radar_viz.viewer
```
If auto-detect picks the wrong ports: add `--cli COM5 --data COM6`. Problems print `ERROR:` with a plain-English reason.

## Layout

```
docs/Radar_Student_Guide.docx   the guide (edit via docs/build_student_guide.py)
docs/images/                    video screenshots, TI board/UniFlash pictures, diagrams, viewer screenshots
config/AOP_6m_default.cfg       TI default settings for the AOP board
src/radar_viz/                  tlv.py (parser), radar_link.py (serial + clear errors), viewer.py (3D),
                                synthetic.py (fake frames), check_link.py (no-GUI test)
LICENSE, NOTICE.md              MIT licence for our code; list of TI material (not covered)
tests/                          parser tests + error-message tests (fake serial port)
tools_media/                    make_screenshots.py (cuts video frames), make_diagrams.py (draws diagrams)
```

## Honest status
- Verified from the public GitHub repo, both ways (git clone and Download ZIP): install works, 12 tests pass,
  the viewer runs on fake frames.
- **Not verified:** live communication with a real radar. Run `check_link` first on your board.
- Code and text: MIT licence ([LICENSE](LICENSE)). Some pictures and the `.cfg` file belong to Texas Instruments and are not covered; see [NOTICE.md](NOTICE.md).
  TI firmware `.bin` files are not included; they come from the Radar Toolbox.

Rebuild the guide: `pip install python-docx` then `python docs/build_student_guide.py`.
