"""Builds docs/Radar_Student_Guide.docx  (python docs/build_student_guide.py)

All text of the guide lives in this file. Screenshots come from docs/images/.
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).parent
IMG = HERE / "images"
NAVY = RGBColor(0x1E, 0x3A, 0x8A)

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Cm(2.0))
sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(2.0)

# ---------- styles ----------
st = doc.styles
st["Normal"].font.name = "Calibri"
st["Normal"].font.size = Pt(11)
st["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st["Normal"].paragraph_format.space_after = Pt(6)
for name, size in (("Heading 1", 20), ("Heading 2", 15), ("Heading 3", 12.5)):
    s = st[name]
    s.font.name = "Calibri"
    s.font.size = Pt(size)
    s.font.bold = True
    s.font.color.rgb = NAVY
    s._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    s.paragraph_format.space_before = Pt(14 if name != "Heading 1" else 0)
    s.paragraph_format.space_after = Pt(6)
    s.paragraph_format.keep_with_next = True


def shade(cell, hex_fill):
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._element.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for k, v in (("top", top), ("bottom", bottom), ("start", left), ("end", right)):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tcPr.append(mar)


def borders(table, color="9CA3AF", sz=4):
    tblPr = table._element.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)


def runs(par, text, size=None, color=None):
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)", text):
        if not part:
            continue
        if part.startswith("**"):
            r = par.add_run(part[2:-2])
            r.bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = par.add_run(part[1:-1])
            r.italic = True
        elif part.startswith("`"):
            r = par.add_run(part[1:-1])
            r.font.name = "Consolas"
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
            r.font.color.rgb = RGBColor(0x9D, 0x17, 0x4D)
        else:
            r = par.add_run(part)
        if size:
            r.font.size = Pt(size)
        if color and not part.startswith("`"):
            r.font.color.rgb = color
    return par


def H1(t):
    doc.add_page_break()
    doc.add_heading(t, 1)


def H2(t):
    doc.add_heading(t, 2)


def H3(t):
    doc.add_heading(t, 3)


def P(t, keep=False):
    p = runs(doc.add_paragraph(), t)
    p.paragraph_format.keep_with_next = keep
    return p


def B(items):
    for t in items:
        p = runs(doc.add_paragraph(style="List Bullet"), t)
        p.paragraph_format.space_after = Pt(2)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def N(items):
    """Numbered list that restarts at 1 each call (own numbering by hand)."""
    for i, t in enumerate(items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.9)
        p.paragraph_format.first_line_indent = Cm(-0.7)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(f"{i}.  ")
        r.bold = True
        r.font.color.rgb = NAVY
        runs(p, t)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def CODE(text):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.cell(0, 0)
    shade(c, "F3F4F6")
    cell_margins(c)
    borders(t, "D1D5DB")
    c.paragraphs[0].paragraph_format.space_after = Pt(0)
    for i, line in enumerate(text.strip("\n").split("\n")):
        p = c.paragraphs[0] if i == 0 else c.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(line)
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        r.font.size = Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


BOX = {
    "TIP": ("DCFCE7", "166534", "TIP"),
    "NOTE": ("DBEAFE", "1E3A8A", "NOTE"),
    "WARNING": ("FEE2E2", "991B1B", "WARNING"),
    "CHECK": ("FEF9C3", "854D0E", "CHECK"),
}


def CALL(kind, text):
    fill, col, label = BOX[kind]
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.cell(0, 0)
    shade(c, fill)
    cell_margins(c, 100, 100, 160, 160)
    borders(t, col, 6)
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(label + ":  ")
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(col)
    runs(p, text)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def TABLE(header, rows, widths=None):
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t)
    for j, h in enumerate(header):
        c = t.cell(0, j)
        shade(c, "1E3A8A")
        cell_margins(c)
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)
        r.font.size = Pt(10)
    for i, row in enumerate(rows, 1):
        for j, v in enumerate(row):
            c = t.cell(i, j)
            if i % 2 == 0:
                shade(c, "F8FAFC")
            cell_margins(c)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            runs(p, v, size=10)
    if widths:
        for row in t.rows:
            for j, w in enumerate(widths):
                row.cells[j].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


_fig = [0]


def FIG(file, caption, width=16.5):
    _fig[0] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(IMG / file), width=Cm(width))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(f"Figure {_fig[0]}.  {caption}")
    r.italic = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)
    c.paragraph_format.space_after = Pt(10)


# ---------- footer with page numbers ----------
def add_page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Radar Student Guide  -  page ")
    r.font.size = Pt(9)
    run = p.add_run()
    for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), tag)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = txt
        run._r.append(e)
    run.font.size = Pt(9)


add_page_number(sec)

# =====================================================================
# COVER
# =====================================================================
for _ in range(5):
    doc.add_paragraph()
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("mmWave Radar Student Guide")
r.font.size = Pt(34)
r.bold = True
r.font.color.rgb = NAVY
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("TI IWR6843 / AWR6843 (AOP)")
r.font.size = Pt(18)
doc.add_paragraph()
for line in ("Part 1  -  Install the software",
             "Part 2  -  Connect the radar to the PC",
             "Part 3  -  Build your own visualizer"):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(line)
    r.font.size = Pt(14)
for _ in range(6):
    doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Project repository: https://github.com/zoro1710-ai/radar-student-guide\n"
              "Based on TI Radar Toolbox 4.00.00.05.\n"
              "Download screenshots are from the recorded walkthrough videos.")
r.font.size = Pt(10)
r.italic = True

# =====================================================================
# HOW TO USE
# =====================================================================
H1("How to use this guide")
P("This guide takes you from **a box with a radar board in it** to **a live 3D picture of people moving in front of the radar**. "
  "Do the parts in order. Each step tells you what to do, what you should see, and what to do if it goes wrong.")
TABLE(["Part", "What you will do", "Time"], [
    ["**0. Before the lab day**", "Make a TI account, download the big installers at home.", "1 to 2 days of waiting (see below)"],
    ["**1. Install the software**", "Install the USB driver, UniFlash, the Radar Toolbox and Python. Put the program on the radar.", "about 1 hour"],
    ["**2. Connect to the PC**", "Understand the two COM ports, the config file and the data frames. Check that data is coming in.", "about 30 minutes"],
    ["**3. Build a visualizer**", "Follow 12 steps (Step 0 to Step 11) to make a live 3D viewer. Starter code is in the repository.", "a few hours"],
])
H3("Words you will see")
TABLE(["Word", "Simple meaning"], [
    ["**Radar board / EVM**", "The small red circuit board with the radar chip. Here it is the IWR6843AOPEVM."],
    ["**Firmware (.bin file)**", "The program that runs inside the radar chip. You copy it onto the board once with UniFlash."],
    ["**Flashing**", "Copying the firmware onto the board."],
    ["**COM port**", "A virtual serial cable the PC makes when you plug in the board. You will have two."],
    ["**CLI**", "Command Line Interface. The 'text chat' channel where you send settings to the radar."],
    ["**.cfg file**", "A text file with the radar settings. One command per line."],
    ["**Frame**", "One snapshot of what the radar sees. About 18 frames arrive every second."],
    ["**Point cloud**", "Many small dots in 3D. Each dot is a place where the radar saw something moving."],
    ["**Track**", "The radar's guess that a group of dots is one person, followed over time."],
    ["**SNR**", "Signal-to-noise ratio. Big number = strong, trustworthy dot."],
    ["**TLV**", "Type-Length-Value. A labelled box of data inside a frame."],
    ["**Switches (S1, S2, S3)**", "Tiny switches on the board. **S3** chooses flashing mode (ON) or normal 'functional' mode (OFF)."],
    ["**NRST**", "The small reset button on the board. Press it after changing switches and before every new run."],
    ["**PowerShell**", "The Windows window where you type commands. Open it from the Start menu (type 'PowerShell')."],
    ["**Repository (repo)**", "The project folder with our code, config file and this guide."],
], widths=[4.2, 12.8])
CALL("NOTE", "This guide assumes the **IWR6843AOPEVM** board, used **on its own** (not plugged into a carrier board), running the "
              "**3D People Tracking** demo. Other boards work the same way, but the switches and the `.cfg` file are different.")

H3("Checklist: things you need")
TABLE(["", "Item"], [
    ["[  ]", "IWR6843AOPEVM board (Rev F or later). **The board must not be snapped in two** along its break line, or it cannot be flashed."],
    ["[  ]", "Micro-USB **data** cable (some cables only charge, they will not work)"],
    ["[  ]", "Windows 10 or 11 PC with internet, **at least 6 GB free disk space** (see the table below), and permission to install software (admin)"],
    ["[  ]", "A free TI account (needed for the TI downloads)"],
    ["[  ]", "The project repository: `https://github.com/zoro1710-ai/radar-student-guide`"],
], widths=[1.5, 15.5])

H3("How much disk space do you need?")
P("Measured on a real PC. Your numbers will be a little different, but the total is about **4 GB** once everything is installed.")
TABLE(["What", "Size on disk", "Needed?"], [
    ["CP210x USB driver", "about 1 MB", "**Yes**"],
    ["UniFlash (installed)", "about 1.8 GB  (plus a 334 MB installer you can delete afterwards)", "**Yes**"],
    ["Radar Toolbox (full download)", "about 1.5 GB", "**Yes**"],
    ["Python 3.11", "about 150 MB", "**Yes**"],
    ["Project libraries (`.venv` folder)", "about 290 MB", "**Yes**"],
    ["The project itself (this repository)", "about 10 MB without Git history, 22 MB with it", "**Yes**"],
    ["**Total needed**", "**about 3.8 GB installed**, so keep **6 GB free** for the downloads", ""],
    ["mmWave SDK installer", "487 MB download; installed size not measured, expect over 1 GB", "Optional (skip it)"],
], widths=[5.5, 8.5, 3.0])
CALL("TIP", "Short on space? The toolbox is the part you can trim: after Step 7 you only really need the firmware file, the config file and TI's visualizer "
            "(about 100 MB). But keep the whole folder until your radar works, in case you need the documents.")

H2("Part 0  -  Before the lab day")
N([
    "Make a free account on `ti.com` (top right: Login / Register).",
    "Download **UniFlash** (Step 2) at home. TI may ask you to fill in a short **export form** (what the software is for, your country). "
    "Approval is often instant, but it can take a day. Do it early so you are not stuck in the lab.",
    "Download the **Radar Toolbox** (Step 4). It is large.",
    "Make sure you can install programs on the lab PC. If it is a college PC, ask the lab staff to install the CP210x driver and Python for you.",
])

# =====================================================================
# PART 1
# =====================================================================
H1("Part 1  -  Install the software")
P("You will install these, in this order. Steps 1 to 3 have screenshots from the walkthrough videos. "
  "Steps 4 to 7 have pictures from TI's own documents.")
TABLE(["Step", "Software / task", "What it is for", "Needed?"], [
    ["1", "**CP210x USB driver** (Silicon Labs)", "Makes the two COM ports appear on the PC", "**Yes**"],
    ["2", "**UniFlash** (TI)", "Copies the firmware onto the radar board", "**Yes**"],
    ["3", "**mmWave SDK** (TI)", "Needed only to rebuild the firmware yourself", "Optional"],
    ["4", "**Radar Toolbox** (TI)", "Firmware file, config files, TI visualizer, documents", "**Yes**"],
    ["5", "**Python, Git and the project**", "Runs our parser and visualizer", "**Yes**"],
    ["6", "**Flash the firmware**", "Puts the people-tracking program on the board", "**Yes**"],
    ["7", "**Test with TI's visualizer**", "Proves the hardware works", "**Yes**"],
], widths=[1.3, 5.2, 7.5, 3.0])

# ---- Step 1 CP210x
H2("Step 1  -  Install the USB driver (CP210x)")
P("The AOP board has a Silicon Labs chip that turns USB into serial ports. Without its driver, the PC cannot see the radar.")
N([
    "Open your browser and go to the **Silicon Labs CP210x USB to UART Bridge VCP Drivers** page (`silabs.com`, search for 'CP210x VCP drivers').",
    "Click the **DOWNLOADS** tab.",
    "In the list, click the **CP210x Universal Windows Driver** link (the video shows version **v11.4.0**).",
    "Wait for the download. Chrome shows it in the download list at the top right.",
    "Open your Downloads folder. Right-click the `.zip` file -> **Extract All** -> **Extract**.",
    "Open the new folder and look at what is inside. Pick **one** of the three ways below (A is the easiest).",
    "**Restart the PC.**",
])
FIG("cp210x_1_site.jpg", "Open the Silicon Labs CP210x driver page.")
FIG("cp210x_2_downloads.jpg", "Click the DOWNLOADS tab.")
FIG("cp210x_3_driver.jpg", "Click the marked Windows driver link: 'CP210x Universal Windows Driver'.")
FIG("cp210x_4_downloaded.jpg", "The driver is downloaded. You can see the file in the browser download list (top right).")
H3("Three ways to install the driver from the extracted folder")
P("The folder contents can differ between driver versions, so use whichever way matches what you see:")
TABLE(["Way", "Use it when...", "What to do"], [
    ["**A. Installer**", "The folder has a program ending in `.exe` (its name has *Installer* in it)",
     "Double-click it (choose the 64-bit one on a 64-bit PC, which is almost every PC). Click **Yes** if Windows asks. Follow the screens, then restart."],
    ["**B. Right-click the .inf**", "The folder has a file ending in `.inf` (for example `silabser.inf`)",
     "Right-click the `.inf` file -> **Install** (Windows 11: **Show more options** -> **Install**). Click **Yes** if asked, then restart."],
    ["**C. Device Manager (always works)**", "A and B did not work, or you see a device with a yellow warning sign",
     "Plug in the board. Open **Device Manager**. Under **Other devices** (or **Ports**) right-click the **CP210x** / **Unknown** device -> "
     "**Update driver** -> **Browse my computer for drivers** -> click **Browse** and choose the extracted folder -> make sure "
     "**Include subfolders** is ticked -> **Next**. Wait for 'Windows has successfully updated your drivers', then restart."],
], widths=[3.4, 5.0, 8.6])
CALL("NOTE", "We could not check the contents of the Silicon Labs zip ourselves (their site blocks automated downloads), so the exact file names above are examples. "
             "Way C works whatever the folder contains, as long as it has `.inf` files in it.")
H3("Check: do you see two COM ports?")
N([
    "Plug the radar board into the PC with the USB cable. A small LED on the board lights up.",
    "Press **Windows key + X** and click **Device Manager**.",
    "Open **Ports (COM & LPT)**.",
    "You must see **two** ports with names like `Silicon Labs Dual CP2105 USB to UART Bridge: Enhanced COM Port (COM5)` and `... Standard COM Port (COM6)`. "
    "Your numbers will be different. **Write both numbers on a sticky note.**",
])
FIG("ti_device_manager.png", "Device Manager -> Ports (COM & LPT). The right half shows the AOP board: two Silicon Labs ports, Enhanced and Standard. "
                             "The left half is the carrier-board version (XDS110). Image: Texas Instruments, Radar Toolbox documentation.")
TABLE(["Port name in Device Manager", "Called", "Used for"], [
    ["**Enhanced** COM Port  (or XDS110 Application/User UART)", "**CLI port**", "Sending settings to the radar, and flashing"],
    ["**Standard** COM Port  (or XDS110 Auxiliary Data Port)", "**DATA port**", "Receiving radar data"],
], widths=[8.0, 3.0, 6.0])
CALL("TIP", "No ports at all? Try another USB cable (it may be charge-only) and another USB socket. "
            "Only one port, or a yellow warning sign? The driver is not installed: repeat Step 1 and restart. "
            "Windows sometimes installs this driver by itself, so the ports may already be there.")

# ---- Step 2 UniFlash
H2("Step 2  -  Install UniFlash")
P("UniFlash is TI's tool for writing the firmware file into the radar board's flash memory.")
N([
    "Go to the TI website and search for **UniFlash** (`ti.com/tool/UNIFLASH`).",
    "Click the red **Downloads** button at the top right of the page.",
    "In the pop-up, click **Download options**.",
    "Click **UniFlash Windows Installer** (the video shows version **9.4.0**, about 334 MB).",
    "Log in with your TI account. If TI shows an export form, fill it in and submit (see Part 0). The download starts.",
    "Run the installer and accept the default options.",
])
FIG("uniflash_1_ti_site.jpg", "Go to the official TI website and search for UniFlash.")
FIG("uniflash_2_downloads.jpg", "Click the 'Downloads' button.")
FIG("uniflash_3_options.jpg", "Click the 'Download options' button in the pop-up.")
FIG("uniflash_4_windows.jpg", "Click the 'UniFlash Windows Installer' link.")
FIG("uniflash_5_downloading.jpg", "You can see the software downloading in the browser download list.")

# ---- Step 3 SDK
H2("Step 3  -  Download the mmWave SDK (optional, you can skip this)")
P("**You do not need the SDK to finish this guide.** TI gives a ready-made firmware file. "
  "You need the SDK only if you later want to change and rebuild the firmware in Code Composer Studio.")
N([
    "Go to `ti.com/tool/MMWAVE-SDK`.",
    "Click **Downloads**.",
    "Click **mmwave_sdk_03_06_02_00-LTS-Windows-x86-Install.exe** (about 487 MB). The page shows version **03.06.02.00-LTS**, released Feb 8, 2024.",
    "Run the installer when the download finishes.",
])
FIG("sdk_1_downloads.jpg", "Open the MMWAVE-SDK page and click 'Downloads'.")
FIG("sdk_2_windows.jpg", "The arrow marks the Windows installer link: mmwave_sdk_03_06_02_00-LTS-Windows-x86-Install.exe.")
FIG("sdk_3_downloading.jpg", "The SDK is downloading (see the download list at the top right).")
CALL("NOTE", "Versions: TI's Out-of-Box demo guide lists SDK **3.6.0.0-LTS** for the 6843, while the 3D People Tracking guide lists **3.5.x.x**. "
             "For rebuilding the people-tracking firmware, use 'View all versions' on the TI page and pick 3.5.x.x.")

# ---- Step 4 toolbox
H2("Step 4  -  Get the Radar Toolbox")
P("The Radar Toolbox is a big folder from TI. It has the firmware file, the config files, TI's own visualizer and the documents. "
  "It is downloaded from **TI Resource Explorer**, TI's online library.")
N([
    "Open `dev.ti.com/tirex` in Chrome and log in with your TI account.",
    "In the search box type **Radar Toolbox**, and open **Radar Toolbox** in the list on the left.",
    "Pick the version (this guide uses **4.00.00.05**).",
    "Click the **Download** button (cloud/arrow icon) in the **top right** of the page and choose the **Windows** download.",
    "Install or unzip it into `C:\\ti`. When it is done, this folder must exist: `C:\\ti\\radar_toolbox_4_00_00_05`.",
])
CALL("TIP", "If you have Code Composer Studio, you can also do it there: **View -> Resource Explorer -> Radar Toolbox -> Download**. "
            "Keep the path short (`C:\\ti\\...`). Very long paths can break some TI tools.")
P("You will use these files from the toolbox:")
TABLE(["Folder inside the toolbox", "What is there"], [
    ["`source\\ti\\examples\\Industrial_and_Personal_Electronics\\People_Tracking\\3D_People_Tracking\\prebuilt_binaries`", "`3D_people_track_6843_demo.bin`  - **our firmware**"],
    ["`...\\3D_People_Tracking\\chirp_configs`", "`AOP_6m_default.cfg` (also included in our repository)"],
    ["`tools\\visualizers\\Applications_Visualizer\\Industrial_Visualizer`", "`Industrial_Visualizer.exe` - TI's ready-made viewer"],
    ["`hardware_docs\\evm_setup_operational_modes.html`", "TI's board setup page (the pictures in Step 6 come from here)"],
], widths=[10.0, 7.0])

# ---- Step 5 python
H2("Step 5  -  Install Python, Git and the project")
H3("5a. Install Python")
N([
    "Go to `python.org` -> **Downloads** -> download Python **3.11** (newer 3.x versions should also work; this project was tested with 3.11).",
    "Run the installer. On the first screen **tick 'Add python.exe to PATH'**, then click **Install Now**.",
    "Open a **new** PowerShell window and type `python --version`. You should see something like `Python 3.11.9`.",
])
CALL("WARNING", "If typing `python` opens the **Microsoft Store** instead, go to **Settings -> Apps -> Advanced app settings -> App execution aliases** "
                "and turn **off** the two entries called *python* and *python3*. Close PowerShell and open it again.")
H3("5b. Allow PowerShell to run the project's start-up script")
P("Windows blocks scripts by default, so step 5c would fail with *'running scripts is disabled on this system'*. Type this **once** and answer **Y**:")
CODE("Set-ExecutionPolicy -Scope CurrentUser RemoteSigned")
H3("5c. Get the project")
P("**Option A - with Git** (install Git first from `git-scm.com`, default options are fine):")
CODE("""cd $HOME\\Documents
git clone https://github.com/zoro1710-ai/radar-student-guide.git
cd radar-student-guide""")
P("**Option B - without Git:** open `https://github.com/zoro1710-ai/radar-student-guide` in the browser, click the green **Code** button -> **Download ZIP**. "
  "Right-click the zip -> **Extract All**. Then in PowerShell go into the extracted folder, for example:")
CODE("cd $HOME\\Downloads\\radar-student-guide-main")
H3("5d. Install the libraries")
P("Run these **inside the project folder**. The `(.venv)` text at the start of the prompt shows that the project's Python is active.")
CODE("""python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
pip install -e .""")
CALL("NOTE", "Every time you open a new PowerShell window, go to the project folder and run `.venv\\Scripts\\activate` again before the commands below.")
H3("5e. Test the Python side (no radar needed)")
CODE("""python -m pytest -q tests
python -m radar_viz.viewer --demo""")
CALL("CHECK", "The tests print `12 passed`. A window opens with a cloud of dots and a green marker moving in a circle (Figure below). "
              "That means Python, the parser and the 3D view all work. Close the window to stop.")
FIG("viewer_demo_window.png", "What success looks like: our viewer in --demo mode. The status line at the top shows frame number, points, tracks and errors.", width=14.5)
CALL("TIP", "If the window opens but stays black, or Python shows an OpenGL error, the PC's graphics driver is too old "
            "(common in virtual machines and remote desktops). Update the graphics driver or use a normal PC.")

# ---- Step 6 flash
H2("Step 6  -  Put the firmware on the radar (flashing)")
P("You only do this once per board. Afterwards the board starts the program by itself every time it gets power.")
H3("6a. One-time switch setup (S1 and S2)")
P("On the **front** of the board, check that the small switch blocks **S1** and **S2** look like the picture: **S1.1 OFF, S1.3 OFF, S1.4 OFF, S2.1 OFF** "
  "(the others do not matter). If the board was already used on its own, they are probably already right.")
FIG("ti_aop_s1_s2_switches.png", "Front of the AOP board: S1 and S2 settings for standalone use. Image: Texas Instruments, Radar Toolbox documentation.", width=13)
H3("6b. Set flashing mode (S3 ON)")
N([
    "Turn the board over. Find switch **S3** on the **back**, next to the big connector.",
    "Set **S3 to ON** (this is flashing mode).",
    "Connect the micro-USB cable to the PC. No other power supply is needed.",
    "Press the **NRST** button once. The board only reads the switches at reset.",
])
FIG("ti_aop_s3_switch.png", "Back of the board: S3 ON = flashing mode, S3 OFF = functional (normal) mode. Image: Texas Instruments.", width=15)
FIG("ti_aop_usb.png", "Connect the micro-USB cable here. Image: Texas Instruments.", width=15)
FIG("ti_aop_nrst.png", "The NRST (reset) button. Press it after every switch change. Image: Texas Instruments.", width=15)
H3("6c. Load the firmware with UniFlash")
N([
    "Close every program that may use a COM port (serial terminals, TI visualizer, our viewer).",
    "Open **UniFlash**. Under **New Configuration -> Choose Your Device**, click the **mmWave** category and choose **IWR6843** "
    "(or **AWR6843** if your chip says AWR). Click **Start**.",
    "Open the **Settings & Utilities** tab. In the **COM Port** box type your **CLI port**, the *Enhanced* one, for example `COM5`.",
    "Open the **Program** tab. Next to **Meta Image 1** click **Browse** and choose "
    "`C:\\ti\\radar_toolbox_4_00_00_05\\source\\ti\\examples\\Industrial_and_Personal_Electronics\\People_Tracking\\3D_People_Tracking\\prebuilt_binaries\\3D_people_track_6843_demo.bin`. "
    "Leave Meta Image 2, 3 and 4 empty.",
    "Press **NRST** on the board.",
    "Click **Load Image**. Wait (about a minute) until the console at the bottom says: **[SUCCESS] Program Load completed successfully**.",
])
FIG("ti_uniflash_device.png", "Choose the device in UniFlash: mmWave category -> IWR6843. Image: Texas Instruments.", width=11)
FIG("ti_uniflash_comport.png", "Settings & Utilities: type your CLI (Enhanced) COM port in the COM Port box. Image: Texas Instruments.", width=13)
FIG("ti_uniflash_program.png", "Program tab: Browse for Meta Image 1, leave 2-4 empty, then click Load Image. Image: Texas Instruments.", width=13)
H3("6d. Back to normal (functional) mode (S3 OFF)")
N([
    "Unplug the USB cable.",
    "Set **S3 to OFF**.",
    "Plug the USB cable back in and press **NRST**. The board now runs the people-tracking firmware.",
])
TABLE(["Problem while flashing", "Most likely reason", "Fix"], [
    ["UniFlash cannot connect", "Used the DATA (Standard) port number", "Use the **Enhanced** COM number"],
    ["UniFlash cannot connect", "S3 is OFF, or NRST not pressed after setting it", "S3 ON, press NRST, try again"],
    ["'Port busy' or 'Access denied'", "Another program holds the COM port", "Close it, unplug and replug the board, reopen UniFlash"],
    ["Still cannot connect", "UniFlash was opened before the board was plugged in", "Close UniFlash, plug in the board, open UniFlash again"],
    ["Cannot flash at all", "Board was snapped in two", "A snapped AOP board can only be flashed with the carrier board"],
], widths=[4.5, 6.5, 6.0])

# ---- Step 7 TI visualizer
H2("Step 7  -  Test with TI's own visualizer")
P("Before using our code, check that the radar really works with TI's program. If it works here, the hardware and firmware are fine.")
N([
    "Make sure S3 is **OFF** and you pressed **NRST** (Step 6d).",
    "Open `C:\\ti\\radar_toolbox_4_00_00_05\\tools\\visualizers\\Applications_Visualizer\\Industrial_Visualizer\\Industrial_Visualizer.exe`. It takes 5 to 10 seconds to start.",
    "The two COM port boxes should fill in by themselves. If not, type only the numbers (for example `5` and `6`).",
    "In the demo list, choose **3D People Tracking**. Click **Connect**.",
    "Click **Select Configuration** and choose `AOP_6m_default.cfg` from the `chirp_configs` folder.",
    "Click **Start and Send Configuration**. Wait about 10 seconds.",
    "Walk in front of the radar. You should see dots and a tracked box that follows you.",
    "**Close the TI visualizer** when you are done. Our program cannot use the COM ports while it is open.",
])
CALL("WARNING", "**Press NRST on the board before every new start** (in TI's visualizer or in our code). The firmware accepts only one start command per power-up.")

H3("Where to put the radar")
B(["For a first test, the board can lie on a table pointing at you. People tracking works best at **1.5 to 2.5 m** height, tilted down **10 to 15 degrees**.",
   "Write the real height and tilt in the config line `sensorPosition <height_m> <azimuth_deg> <tilt_deg>` "
   "(our `config/AOP_6m_default.cfg` has `sensorPosition 1.67 0 15`). For a board flat on a 0.75 m table use `sensorPosition 0.75 0 0`.",
   "Other boards need other config files: IWR6843ISK -> `ISK_6m_default.cfg`, IWR6843ISK-ODS -> `ODS_6m_default.cfg` (same `.bin`)."])

H2("Part 1 summary checklist")
TABLE(["", "Done when..."], [
    ["[  ]", "Device Manager shows **two** Silicon Labs COM ports, numbers written down"],
    ["[  ]", "UniFlash is installed"],
    ["[  ]", "`C:\\ti\\radar_toolbox_4_00_00_05` exists"],
    ["[  ]", "`python -m pytest -q tests` shows 12 passed and `--demo` opens the 3D window"],
    ["[  ]", "UniFlash printed [SUCCESS] for `3D_people_track_6843_demo.bin`"],
    ["[  ]", "S3 is back OFF, and TI's Industrial Visualizer shows dots that follow you"],
], widths=[1.5, 15.5])

# =====================================================================
# PART 2
# =====================================================================
H1("Part 2  -  Connect the radar to the PC")
P("**In one sentence:** you send *text commands* to the radar on one serial port, and the radar sends back *binary frames* on a second serial port, about 18 times every second.")
FIG("fig_link.png", "One USB cable gives two COM ports. Settings go out on the CLI port, results come in on the DATA port.")

H2("2.1  The physical link")
TABLE(["Part", "Fact"], [
    ["Cable", "Micro-USB. Gives power and both COM ports"],
    ["USB chip", "Silicon Labs CP210x on the AOP board (XDS110 if you use the MMWAVEICBOOST carrier)"],
    ["CLI port", "Enhanced COM Port / Application-User UART. **115200 baud**, 8 data bits, no parity, 1 stop bit"],
    ["DATA port", "Standard COM Port / Auxiliary Data Port. **921600 baud**, 8N1"],
], widths=[3.5, 13.5])
P("Our code finds the ports by their names. If it cannot, give the numbers yourself: `--cli COM5 --data COM6`.")

H2("2.2  Sending the settings: the .cfg file")
P("A `.cfg` file is just a list of commands. Lines that start with `%` are comments. The PC sends one line, the radar repeats it and answers **Done**. "
  "Only then does the PC send the next line.")
CALL("WARNING", "Four rules that fix 90% of 'it does not work' problems:\n"
                "1) The last line must be `sensorStart`. No frames flow before it.\n"
                "2) Press NRST before sending a config again. One `sensorStart` per power-up.\n"
                "3) Wait for **Done** after every line (about 30 ms each).\n"
                "4) Send `sensorStop` before you close the program.")
H3("What the important lines of AOP_6m_default.cfg mean")
TABLE(["Command", "Plain meaning"], [
    ["`channelCfg 15 7 0`", "Use all 4 receive antennas (15) and all 3 transmit antennas (7)"],
    ["`profileCfg 0 60.75 ...`", "The chirp shape: starts at 60.75 GHz, slope 54.71 MHz per microsecond, 96 samples per chirp"],
    ["`chirpCfg 0..2`", "The 3 chirps in one loop, one per transmit antenna. This is how the radar finds angles"],
    ["`frameCfg 0 2 96 0 55.00 1 0`", "96 loops per frame. A new frame every **55 ms** (about 18 frames per second)"],
    ["`dynamicRACfarCfg`, `staticRACfarCfg`", "Detection thresholds for moving and for standing objects"],
    ["`antGeometry0/1`, `fovCfg`", "Antenna layout of the AOP chip and field of view (70 degrees)"],
    ["`boundaryBox -4 4 0 8 0 3`", "The box where people are tracked: x from -4 to 4 m, y from 0 to 8 m, z from 0 to 3 m"],
    ["`sensorPosition 1.67 0 15`", "Radar is 1.67 m high and tilted down 15 degrees"],
    ["`gatingParam`, `stateParam`, `allocationParam`, `trackingCfg`", "Tracker settings: when a person is 'born', kept and removed"],
    ["`sensorStart`", "**Go!** The radar starts sending frames"],
], widths=[6.2, 10.8])
P("Two quick checks you can do with the numbers:")
B(["**Range resolution** is about **8.4 cm** here (bandwidth of about 1.78 GHz: c / (2 x B)).",
   "**Frame rate** = 1000 / 55 ms = about **18 frames per second**. Our viewer must never be slower than that."])
CALL("NOTE", "Read TI's tuning guides (in the People_Tracking `docs` folder) before changing numbers. "
              "Keep `trackingCfg` consistent with `frameCfg` and `profileCfg`, or `sensorStart` fails.")

H2("2.3  Receiving data: what a frame looks like")
P("The DATA port is a never-ending stream of bytes. Every frame is one packet (all numbers are little-endian):", keep=True)
FIG("fig_frame.png", "One frame = magic word + header + several TLV boxes + padding.")
TABLE(["Part", "Size", "What it holds"], [
    ["**Magic word**", "8 bytes", "`02 01 04 03 06 05 08 07`. Marks the start of every frame"],
    ["**Header**", "32 bytes", "version, **total packet length**, platform, **frame number**, time, **number of points**, **number of TLVs**, sub-frame"],
    ["**TLV**", "8 bytes + data", "`type` (4 bytes), `length` (4 bytes), then the data. Unknown types can be skipped using `length`"],
    ["**Padding**", "0-31 bytes", "Fills the packet up to a multiple of 32 bytes"],
], widths=[3.0, 3.0, 11.0])
H3("TLVs sent by the 3D People Tracking firmware")
TABLE(["Type", "Name", "What is inside"], [
    ["**1020**", "Compressed point cloud", "5 scale numbers, then per point: elevation, azimuth, doppler, range, SNR (small integers)"],
    ["**1010**", "Target list (tracks)", "per person: ID, position x y z, velocity, acceleration, confidence"],
    ["**1011**", "Target index", "1 byte per point: which track owns it (253 weak, 254 outside box, 255 noise)"],
    ["**1012**", "Target height", "per person: ID, highest z, lowest z"],
], widths=[2.0, 4.5, 10.5])
H3("From integers to metres")
CODE("""range     = range_int   x range_unit      (metres)
azimuth   = azim_int    x azim_unit       (radians)
elevation = elev_int    x elev_unit       (radians)
x = range * sin(azimuth) * cos(elevation)     -> to the right
y = range * cos(azimuth) * cos(elevation)     -> straight ahead
z = range * sin(elevation)                    -> up""")
P("This is done in `src/radar_viz/tlv.py`.")

H2("2.4  Finding the start of each frame")
P("Nothing separates the frames except the magic word, so the program must hunt for it:")
N([
    "Read **one byte at a time** until 8 bytes match the magic word in order. If a byte does not match, start counting again.",
    "Read 4 bytes (version) and 4 bytes (**total packet length**).",
    "Read the rest: `total length - 16` bytes.",
    "Decode the frame. Round your byte count **up to a multiple of 32**; it must equal the total length. If not, mark the frame as bad (error 3).",
    "If nothing arrives for about 12 seconds, stop with a clear message: wrong port, `sensorStart` failed, or board still in flash mode.",
])
P("This is the function `_read_raw_frame` in `src/radar_viz/radar_link.py`.")

H2("2.5  Never read the serial port in the window thread")
P("Reading blocks (it waits). If the window did the reading, it would freeze. So use two threads and a queue:")
CODE("""[reader thread]  -- Frame objects -->  [queue]  -- every 30 ms -->  [window draws the NEWEST frame]""")
P("The window empties the queue and draws only the latest frame. A slow PC then skips old frames instead of falling behind.")

H2("2.6  Bring-up checklist: do these in order")
P("Open PowerShell in the project folder and run `.venv\\Scripts\\activate` first. Close TI's visualizer. Then:")
TABLE(["#", "Do this", "A pass looks like"], [
    ["1", "`python -m radar_viz.check_link --list`", "Two ports with Silicon Labs (or XDS110) names"],
    ["2", "Press **NRST** on the board", "-"],
    ["3", "`python -m radar_viz.check_link --frames 20`", "Every config line ends in `ok`, then 20 lines like `frame 123  points=14  tracks=1  err=0`, then **PASS**"],
    ["4", "Press **NRST** on the board **again**", "-  (the radar accepts one start per power-up)"],
    ["5", "`python -m radar_viz.viewer`", "A 3D window like the --demo one. The dots move when you walk"],
    ["6", "Walk 3 to 5 metres away", "A green marker follows you"],
], widths=[1.0, 7.0, 9.0])
P("Step 3 output when it works (numbers will differ):")
CODE("""sensorStop                                                   ok
flushCfg                                                     ok
...
sensorStart                                                  ok
frame    412  points= 17  tracks=1  err=0
frame    413  points= 21  tracks=1  err=0
...
PASS. Press the NRST button on the board before the next run.""")
P("If the auto-detect picks the wrong ports, give them yourself, using the numbers from your sticky note:")
CODE("python -m radar_viz.check_link --cli COM5 --data COM6")
P("If anything goes wrong, the program prints **ERROR:** with a reason, and the viewer shows a red bar like this:")
FIG("viewer_error.png", "Our viewer stops with a clear reason instead of freezing.", width=16)
TABLE(["Message you see", "What to do"], [
    ["`Could not find the two COM ports`", "Driver missing or board not plugged in (Part 1, Step 1). Or pass `--cli COMx --data COMy`"],
    ["`Could not open the CLI port ... Another program is using it`", "Close TI's visualizer, UniFlash and serial terminals"],
    ["`Could not open ... This COM port does not exist`", "Wrong number. Check Device Manager -> Ports"],
    ["`The radar does not answer on the CLI port`", "S3 still ON (flashing mode), NRST not pressed, firmware not flashed, or CLI/DATA swapped"],
    ["`sensorStart was rejected`", "Press NRST and run again. If it repeats, the `.cfg` does not match the firmware"],
    ["`No data from the radar for 12 seconds`", "`--data` is wrong (must be the *Standard* port), or start failed. NRST and retry"],
    ["`Lost the radar - was the USB cable unplugged?`", "Replug the cable, press NRST, start again"],
    ["Many `err=3` frames", "USB cable or PC overload. Try another cable or USB port, close other programs"],
], widths=[7.5, 9.5])

H2("2.7  Other ways to get data (for later)")
B(["**Raw ADC data:** DCA1000EVM board with mmWave Studio (`tools\\Adc_Data_Capture_Tool_DCA1000_CLI`).",
   "**Recording and replay:** save every frame to a file so you can study it without the radar. Exercises 3 and 4 at the end of Part 3 do this.",
   "**Radar over the network:** `tools\\remote_access\\server.py` and `client.py`."])

# =====================================================================
# PART 3
# =====================================================================
H1("Part 3  -  Steps to build a visualizer")
P("A visualizer is **four small programs working together**. Build them in this order and test each one before the next.")
FIG("fig_pipeline.png", "The four parts. The file names are the ones in the starter repository.")

H2("Step 0  -  Decide what it must show")
TABLE(["Level", "Features"], [
    ["**Must have**", "Live 3D point cloud, markers for tracked people, status line (frame number, points, tracks, error)"],
    ["**Should have**", "Colour by SNR, a few frames of 'trail', the room box and radar position from the `.cfg`"],
    ["**Nice to have**", "Record and replay, range-Doppler heat map, activity classifier, upload to cloud"],
], widths=[3.5, 13.5])
CALL("NOTE", "A visualizer belongs to **one firmware**. Each demo sends different TLVs, so pick the demo first.")

H2("Step 1  -  Print one frame as text")
P("Before any graphics, print a line like `frame 120  points=14  tracks=1  err=0`. This is `check_link.py`. "
  "If it works, then the hardware, config and frame sync are all correct. Most 'visualizer bugs' are really config or COM port problems, "
  "and this step finds them quickly.")

H2("Step 2  -  Write the parser from the specification")
B(["Use `struct` and `numpy.frombuffer` with clear little-endian formats, for example `\"<I27f\"`.",
   "Loop over the number of TLVs. Use `length` to jump to the next one. **Skip types you do not know.**",
   "Return a plain data object (`Frame`) with `points`, `tracks`, `heights`. **No window code inside the parser.**",
   "**Never crash on bad data.** Set an error code and return. A real radar stream always has a few broken frames.",
   "Convert spherical to x, y, z once, inside the parser."])

H2("Step 3  -  Test the parser without a radar")
P("Write a **fake frame builder** that creates real bytes (`synthetic.py`). Then test:")
N(["**Round trip:** build a frame, parse it, compare the numbers (`tests/test_parser.py`).",
   "**Broken data:** wrong magic word, cut-off packet. The parser must return an error code, not crash.",
   "**Later:** save one real frame from the radar and add it as a test."])
P("The fake builder also gives you `--demo` mode, so you can work on the window at home with no radar.")

H2("Step 4  -  Put the serial port in its own thread")
B(["Only the **reader thread** touches the serial port. Only the **window thread** touches the widgets.",
   "Use a queue with a size limit. The window empties it and draws the newest frame.",
   "Stop cleanly: send `sensorStop`, close the ports, wait for the thread to end."])

H2("Step 5  -  Build the 3D scene")
N(["Make a `GLViewWidget` (pyqtgraph.opengl) and add a `GLGridItem` as the floor (0.5 m squares).",
   "Add one `GLScatterPlotItem` for the dots and a second, bigger and green, for tracks.",
   "On each frame **update** the data with `setData(...)`. Do not create new items every time.",
   "Use the radar's axes: **X right, Y forward, Z up**. Write this in the window.",
   "Set the camera distance to about the room depth. The mouse rotates and zooms for free."])

H2("Step 6  -  Make the picture useful")
TABLE(["Feature", "How", "Where"], [
    ["Colour by SNR", "Map (snr - 5) / 35 from cyan to red; outside the range = white", "`viewer.draw`"],
    ["Trail (persistence)", "Keep the last N point clouds in a `deque`, stack them", "`Viewer.history`"],
    ["Track markers", "Plot `tracks[:, 1:4]`; add a text label with the ID", "`viewer.draw`"],
    ["Room box", "Read `boundaryBox` and `sensorPosition` from the cfg, draw lines", "Exercise 2 (`GLLinePlotItem`)"],
    ["Dot size", "size = log2(snr), limited to 2..14 (TI's visualizer does this)", "`setData(size=...)`"],
], widths=[3.7, 8.3, 5.0])

H2("Step 7  -  Controls and status line")
P("Keep it small: **Start / Stop**, **Record**, a **trail length** slider, a **config picker**, and a status line "
  "`frame | points | tracks | err`. The status line is your first debugging tool when something looks wrong in the lab.")

H2("Step 8  -  Record and replay")
B(["**Record:** write every frame into a session folder: `data.json` and a flat `data.csv` "
   "(frame, time, point number, x, y, z, doppler, snr, noise, track). Save the `.cfg` next to it.",
   "**Replay:** read the file and send the **same Frame objects** through the **same queue**. The drawing code needs no change.",
   "Add a speed slider (0.25x to 4x) with a `QTimer`."])

H2("Step 9  -  Check the speed")
B(["Goal: draw at least as fast as the radar (18 frames per second here).",
   "If it lags: shorten the trail, reduce dot size, draw every second frame.",
   "Measure the parser first. The loop that decodes compressed points is the usual slow part."])

H2("Step 10  -  Test on the real radar")
TABLE(["Do this", "You should see"], [
    ["Walk towards and away from the radar", "Y value changes"],
    ["Walk left and right", "X value changes"],
    ["Raise your arm", "Z value of the dots goes up"],
    ["Stand still for 30 seconds", "The track stays (this is what the static settings are for)"],
    ["Unplug the USB cable while running", "A red STOPPED bar with a reason, **not** a frozen window"],
], widths=[8.0, 9.0])

H2("Step 11  -  Package it")
CODE("""pip install pyinstaller
pyinstaller --onefile -w -n RadarViewer src/radar_viz/viewer.py""")
P("Give the `config` folder together with the `.exe`.")

H2("Where each job lives")
P("TI's visualizer source code is inside the Radar Toolbox at `tools\\visualizers\\Applications_Visualizer\\common`. "
  "Compare it with our small version when you want to see a full-featured design.")
TABLE(["Job", "Our starter repo", "TI Industrial Visualizer (in the toolbox)"], [
    ["Serial + config", "`radar_link.py`", "`common/gui_parser.py`"],
    ["Decode frames", "`tlv.py`", "`common/parseFrame.py`, `common/parseTLVs.py`"],
    ["3D view", "`viewer.py`", "`common/gui_core.py`, `common/gui_threads.py`"],
    ["People-tracking screen", "`viewer.py`", "`common/Demo_Classes/people_tracking.py`"],
    ["Record / replay", "Exercises 3-4", "'Save Data to File' checkbox"],
    ["Test without radar", "`synthetic.py`", "replay mode"],
], widths=[4.0, 4.0, 9.0])
H3("Suggested learning path")
N(["Run TI's visualizer (Part 1, Step 7).",
   "Run our `--demo`.",
   "Run `check_link` on the radar.",
   "Run our viewer on the radar.",
   "Do Exercises 1-4 below.",
   "Read TI's `Demo_Classes/people_tracking.py` for the full-featured version."])
H3("Five design rules to remember")
N(["The parser has **no window code**, so it can be tested anywhere.",
   "**One `Frame` type** for live, replay, fake and recorded data.",
   "**Specification first, code second.** Copy the tables from TI's document, never guess.",
   "**Fail softly.** A bad frame is flagged, not fatal.",
   "**Hardware is optional** while developing, thanks to `--demo`."])

H2("Exercises for students")
TABLE(["#", "Task", "Hint"], [
    ["1", "Show the number of tracked people in big text in the corner", "`len(frame.tracks)`"],
    ["2", "Draw the room box from `boundaryBox` in the cfg", "read the line with `load_cfg`, draw 12 edges with `GLLinePlotItem`"],
    ["3", "Add a Record button that writes a CSV", "Python `csv` module; columns listed in Step 8"],
    ["4", "Add a Replay button with a speed slider", "feed Frames into the same queue"],
    ["5", "Print the height of each person (maxZ - minZ)", "TLV 1012 -> `frame.heights`"],
    ["6", "Colour dots by track ID instead of SNR", "column 6 of `frame.points`"],
], widths=[1.0, 9.0, 7.0])

H2("Sources")
B(["TI mmWave Radar Toolbox 4.00.00.05: *Understanding UART Data Output Format*, *3D People Tracking User Guide*, "
   "*Using UniFlash with mmWave*, *EVM Setup and Operational Modes*, *mmWave Applications Visualizer User Guide*.",
   "The `radar_gui` project: `radar_interface.py`, `uart_parser.py`, `parseTLVs.py`, `visualizer.py`.",
   "Download screenshots (Steps 1-3) come from the recorded walkthrough videos. Board, Device Manager and UniFlash pictures are from TI's Radar Toolbox documentation (*EVM Setup and Operational Modes*, *Using UniFlash with mmWave*), (c) Texas Instruments."])

import sys
out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "Radar_Student_Guide.docx"
doc.save(out)
print("wrote", out)
