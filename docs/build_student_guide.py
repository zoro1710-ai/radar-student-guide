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
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**"):
            r = par.add_run(part[2:-2])
            r.bold = True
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
r = p.add_run("Based on TI Radar Toolbox 4.00.00.05 and the radar_gui project.\n"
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
    ["**1. Install the software**", "Install the USB driver, UniFlash, the mmWave SDK (optional) and the Radar Toolbox. Put the program on the radar.", "about 1 hour (most of it downloading)"],
    ["**2. Connect to the PC**", "Understand the two COM ports, the config file and the data frames. Check that data is coming in.", "about 30 minutes"],
    ["**3. Build a visualizer**", "Follow 11 steps to make a live 3D viewer. Starter code is in the repository.", "a few hours"],
])
H3("Words you will see")
TABLE(["Word", "Simple meaning"], [
    ["**Radar board / EVM**", "The small green circuit board with the radar chip. Here it is the IWR6843AOPEVM."],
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
    ["**SOP switches**", "Small switches on the board. They choose between flashing mode and normal (functional) mode."],
], widths=[4.2, 12.8])
CALL("NOTE", "This guide assumes the **IWR6843AOPEVM** board running the **3D People Tracking** demo. "
              "Other boards (ISK, ISK-ODS) work the same way. Only the `.cfg` file changes. See the table in Part 1, Step 8.")

H3("Checklist: things you need")
TABLE(["", "Item"], [
    ["[  ]", "IWR6843AOPEVM board (Rev F or later)"],
    ["[  ]", "Micro-USB **data** cable (some cables only charge, they will not work)"],
    ["[  ]", "Windows 10 or 11 PC with internet and about 3 GB free space"],
    ["[  ]", "A free TI account (TI asks you to log in for some downloads)"],
    ["[  ]", "The radar repository from your teacher (config file and starter code)"],
], widths=[1.5, 15.5])

# =====================================================================
# PART 1
# =====================================================================
H1("Part 1  -  Install the software")
P("You will install four things, in this order. The first three are shown step by step with screenshots from the walkthrough videos.")
TABLE(["Step", "Software", "What it is for", "Needed?"], [
    ["1", "**CP210x USB driver** (Silicon Labs)", "Makes the two COM ports appear on the PC", "**Yes**"],
    ["2", "**UniFlash** (TI)", "Copies the firmware onto the radar board", "**Yes**"],
    ["3", "**mmWave SDK** (TI)", "Needed only to rebuild the firmware yourself", "Optional"],
    ["4", "**Radar Toolbox** (TI)", "Firmware files, config files, TI visualizer, documents", "**Yes**"],
    ["5", "**Python + libraries**", "Runs our parser and visualizer", "**Yes**"],
], widths=[1.3, 5.2, 7.5, 3.0])

# ---- Step 1 CP210x
H2("Step 1  -  Install the USB driver (CP210x)")
P("The AOP board has a Silicon Labs chip that turns USB into serial ports. Without its driver, the PC cannot see the radar.")
N([
    "Open your browser and go to the **Silicon Labs CP210x USB to UART Bridge VCP Drivers** page (`silabs.com`, search for 'CP210x VCP drivers').",
    "Click the **DOWNLOADS** tab.",
    "In the list, click the **CP210x Universal Windows Driver** link (the video shows version **v11.4.0**).",
    "Wait for the download. Chrome shows it in the download list at the top right.",
    "Unzip the file and install the driver (run the installer inside, or right-click the `.inf` file and choose Install). **Restart the PC.**",
])
FIG("cp210x_1_site.jpg", "Open the Silicon Labs CP210x driver page. The caption in the video says: go to the official site and search for the CP210x USB to UART driver.")
FIG("cp210x_2_downloads.jpg", "Click the DOWNLOADS tab (the page scrolls to the 'Download and Install VCP Drivers' section).")
FIG("cp210x_3_driver.jpg", "Click the marked Windows driver link: 'CP210x Universal Windows Driver'.")
FIG("cp210x_4_downloaded.jpg", "The driver is downloaded. You can see the file in the browser download list (top right).")
CALL("CHECK", "Plug the radar board into the PC with the USB cable. Open **Device Manager -> Ports (COM & LPT)**. You must see **two** ports with names like "
              "`Silicon Labs Dual CP2105 ... Enhanced COM Port` and `... Standard COM Port`. Write both COM numbers on a sticky note. "
              "If you see only one port, or a yellow warning sign, repeat Step 1.")
TABLE(["Port name in Device Manager", "Called", "Used for"], [
    ["Enhanced COM Port  (or XDS110 Application/User UART)", "**CLI port**", "Sending settings to the radar"],
    ["Standard COM Port  (or XDS110 Auxiliary Data Port)", "**DATA port**", "Receiving radar data"],
], widths=[8.0, 3.0, 6.0])

# ---- Step 2 UniFlash
H2("Step 2  -  Install UniFlash")
P("UniFlash is TI's tool for writing the firmware file into the radar board's flash memory.")
N([
    "Go to the TI website and search for **UniFlash** (`ti.com/tool/UNIFLASH`).",
    "Click the red **Downloads** button at the top right of the page.",
    "In the pop-up, click **Download options**.",
    "Click **UniFlash Windows Installer** (the video shows version **9.4.0**, about 334 MB).",
    "Log in with your TI account if asked. The download starts. Run the installer when it finishes and accept the default options.",
])
FIG("uniflash_1_ti_site.jpg", "Go to the official TI website and search for UniFlash.")
FIG("uniflash_2_downloads.jpg", "Click the 'Downloads' button.")
FIG("uniflash_3_options.jpg", "Click the 'Download options' button in the pop-up.")
FIG("uniflash_4_windows.jpg", "Click the 'UniFlash Windows Installer' link. The arrow in the video points to the Downloads list.")
FIG("uniflash_5_downloading.jpg", "You can see the software downloading in the browser download list.")
CALL("TIP", "The installer is big (about 334 MB). Start this download first, then do the other steps while you wait.")

# ---- Step 3 SDK
H2("Step 3  -  Download the mmWave SDK (optional)")
P("The SDK contains TI's radar drivers and tools. **You do not need it just to run the demo**, because TI gives a ready-made firmware file. "
  "You need it only if you want to change and rebuild the firmware in Code Composer Studio.")
N([
    "Go to `ti.com/tool/MMWAVE-SDK`.",
    "Click **Downloads**.",
    "Click **mmwave_sdk_03_06_02_00-LTS-Windows-x86-Install.exe** (about 487 MB). The page shows version **03.06.02.00-LTS**, released Feb 8, 2024.",
    "Run the installer when the download finishes.",
])
FIG("sdk_1_downloads.jpg", "Open the MMWAVE-SDK page and click 'Downloads'.")
FIG("sdk_2_windows.jpg", "The arrow marks the Windows installer link: mmwave_sdk_03_06_02_00-LTS-Windows-x86-Install.exe.")
FIG("sdk_3_downloading.jpg", "The SDK is downloading (see the download list at the top right).")
CALL("WARNING", "TI's 3D People Tracking lab document asks for **mmWave SDK 3.5.x.x**, but the website now offers **3.6.2 LTS** as the latest version. "
                "If you only flash the ready-made firmware, this does not matter. If you rebuild the firmware, ask your teacher which version to use, "
                "or use 'View all versions' on the TI page to find 3.5.x.x.")

# ---- Step 4 toolbox
H2("Step 4  -  Get the Radar Toolbox")
P("The Radar Toolbox is a big folder from TI. It has the firmware files, the config files, TI's own visualizer and all the documents.")
N([
    "Download **TI mmWave Radar Toolbox** (this guide uses **4.00.00.05**) from TI Resource Explorer. Follow the download steps in its `readme`.",
    "Put it in a folder with a short path, for example `C:\\ti\\radar_toolbox_4_00_00_05`.",
    "You will use these folders:",
])
TABLE(["Folder inside the toolbox", "What is there"], [
    ["`source\\ti\\examples\\Out_Of_Box_Demo\\prebuilt_binaries`", "`out_of_box_6843_aop.bin`  - first test firmware"],
    ["`...\\People_Tracking\\3D_People_Tracking\\prebuilt_binaries`", "`3D_people_track_6843_demo.bin`  - **our firmware**"],
    ["`...\\People_Tracking\\3D_People_Tracking\\chirp_configs`", "`AOP_6m_default.cfg` and other settings files"],
    ["`tools\\visualizers\\Applications_Visualizer\\Industrial_Visualizer`", "`Industrial_Visualizer.exe` - TI's ready-made viewer"],
    ["`hardware_docs\\evm_setup_operational_modes.html`", "Pictures of the SOP switch positions"],
    ["`software_docs\\Understanding_UART_Data_Output_Format.html`", "Official description of the data frames"],
], widths=[9.0, 8.0])

# ---- Step 5 python
H2("Step 5  -  Install Python and the project")
P("Install **Python 3.9 or newer** from python.org (tick 'Add Python to PATH'). Then open PowerShell and type:")
CODE("""git clone <repository-url> radar-getting-started
cd radar-getting-started
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
pip install -e .""")
P("Now test the Python side. **This needs no radar:**")
CODE("""python -m pytest -q tests
python -m radar_viz.viewer --demo""")
CALL("CHECK", "The tests print `4 passed`. A window opens with a cloud of dots and a green marker walking in circles. "
              "That means Python, the parser and the 3D view all work.")

# ---- Step 6 flash
H2("Step 6  -  Put the firmware on the radar (flashing)")
P("Do the **Out-of-Box demo first**. TI recommends it because it proves that the board, cable and driver are all fine. "
  "Then repeat the steps with the people-tracking firmware.")
H3("6a. Put the board in flashing mode")
N([
    "Open `hardware_docs\\evm_setup_operational_modes.html` from the toolbox.",
    "Find the section **xWRx843AOP EVM's -> AOP Standalone Mode -> Flashing Mode**.",
    "Set the small SOP switches **exactly like the picture** for your board.",
    "Connect the micro-USB cable. The AOP board takes its power from USB, so no extra power supply is needed.",
    "Press the **NRST** (reset) button once. This makes the board notice the new switch setting.",
])
CALL("WARNING", "Always copy the switch positions from TI's picture. Do not guess. Wrong switches are the number one reason flashing fails.")
H3("6b. Load the firmware with UniFlash")
N([
    "Close every program that may use a COM port (serial terminals, TI visualizer).",
    "Open **UniFlash**. In 'New Configuration', pick your device (**IWR6843AOP**) and click **Start**.",
    "Open the **Settings & Utilities** tab. In the **COM Port** box type the number of your **CLI port** (the *Enhanced COM Port* from Step 1).",
    "Open the **Program** tab. Next to **Meta Image 1** click **Browse** and choose the `.bin` file (table below). Leave Meta Image 2, 3 and 4 empty.",
    "Press **NRST** on the board.",
    "Click **Load Image**. Wait until the console says: **[SUCCESS] Program Load completed successfully**.",
])
TABLE(["Demo", "Firmware file"], [
    ["Out-of-Box test (do first)", "`Out_Of_Box_Demo\\prebuilt_binaries\\out_of_box_6843_aop.bin`"],
    ["**3D People Tracking** (our project)", "`3D_People_Tracking\\prebuilt_binaries\\3D_people_track_6843_demo.bin`"],
], widths=[6.0, 11.0])
H3("6c. Switch back to normal (functional) mode")
N([
    "Unplug the USB cable.",
    "Set the SOP switches to **Functional Mode** (same TI picture, next section).",
    "Plug the USB cable back in and press **NRST**. The board now starts the new firmware by itself every time it gets power.",
])
TABLE(["Problem while flashing", "Most likely reason", "Fix"], [
    ["UniFlash cannot connect", "Used the DATA port number instead of the CLI port", "Use the **Enhanced / User UART** COM number"],
    ["UniFlash cannot connect", "Wrong SOP switches or no NRST", "Copy TI's picture, press NRST"],
    ["'Port busy' or 'Access denied'", "Another program holds the COM port", "Close it, unplug and replug the board, reopen UniFlash"],
    ["UniFlash opened before the board was ready", "Board was not powered when UniFlash started", "Close UniFlash, power the board, open UniFlash again"],
], widths=[4.5, 6.5, 6.0])

# ---- Step 7 TI visualizer
H2("Step 7  -  Test with TI's own visualizer")
P("Before using our code, check that the radar really works with TI's program. If it works here, the hardware is fine.")
N([
    "Open `tools\\visualizers\\Applications_Visualizer\\Industrial_Visualizer\\Industrial_Visualizer.exe`. It takes 5 to 10 seconds to start.",
    "The two COM port boxes should fill in by themselves. If not, type only the numbers.",
    "In the demo list, choose **3D People Tracking**. Click **Connect**.",
    "Click **Select Configuration** and choose `AOP_6m_default.cfg` from the `chirp_configs` folder.",
    "Click **Start and Send Configuration**. Wait about 10 seconds.",
    "Walk in front of the radar. You should see dots and a tracked box that follows you.",
])
CALL("WARNING", "**Press NRST on the board before sending a configuration again.** The firmware accepts only one start command per power-up.")

# ---- Step 8 picking
H2("Step 8  -  Pick the right board / config / firmware pair")
TABLE(["Board", "Config file", "Firmware"], [
    ["IWR6843**AOP**EVM  (ours)", "`AOP_6m_default.cfg`  (also AOP_9m_default, AOP_9m_sensitive, AOP_6m_staticRetention)", "`3D_people_track_6843_demo.bin`"],
    ["IWR6843ISK", "`ISK_6m_default.cfg` or `ISK_14m_extended.cfg`", "same `.bin`"],
    ["IWR6843ISK-ODS", "`ODS_6m_default.cfg`", "same `.bin`"],
], widths=[4.3, 8.2, 4.5])
H3("Where to put the radar")
B(["Height: **1.5 to 2.5 metres**, tilted down about **10 to 15 degrees**.",
   "Write the real height and tilt in the config line `sensorPosition <height> <azimuth> <elevation>` "
   "(the default file has `sensorPosition 1.67 0 15`). Wrong values shift every position.",
   "Point the radar at the area where people will walk."])

H2("Part 1 summary checklist")
TABLE(["", "Done when..."], [
    ["[  ]", "Device Manager shows **two** Silicon Labs / XDS110 COM ports"],
    ["[  ]", "UniFlash 9.x is installed"],
    ["[  ]", "Radar Toolbox is unpacked in a short folder path"],
    ["[  ]", "`python -m pytest -q tests` shows 4 passed and `--demo` opens the 3D window"],
    ["[  ]", "UniFlash printed [SUCCESS] for the 3D people-tracking `.bin`"],
    ["[  ]", "TI's Industrial Visualizer shows dots that follow you"],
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
TABLE(["#", "Command", "A pass looks like"], [
    ["1", "`python -m radar_viz.check_link --list`", "Two ports with Silicon Labs or XDS110 names"],
    ["2", "`python -m radar_viz.check_link --frames 20`", "Every config line says `ok`, then 20 lines like `frame 123  points=14  tracks=1  err=0`"],
    ["3", "`python -m radar_viz.viewer`", "A 3D window. The dots move when you walk"],
    ["4", "Walk 3 to 5 metres away", "A green marker follows you"],
], widths=[1.0, 7.0, 9.0])
TABLE(["Symptom", "Try this"], [
    ["`Could not find the two COM ports`", "Check the driver (Part 1, Step 1). Pass `--cli COMx --data COMy`"],
    ["COM port 'Access denied'", "Close TI's visualizer and any terminal program"],
    ["`sensorStart rejected`", "Press NRST and run again. Check the config matches the firmware"],
    ["No frames and `TimeoutError`", "Board is in flashing mode, or wrong firmware. Fix switches, press NRST"],
    ["Many `err=3` frames", "USB cable or PC overload. Try another cable or USB port, close other programs"],
], widths=[6.0, 11.0])

H2("2.7  Other ways to get data (for later)")
B(["**Raw ADC data:** DCA1000EVM board with mmWave Studio (`tools\\Adc_Data_Capture_Tool_DCA1000_CLI`).",
   "**Recording and replay:** save every frame to a file so you can study it without the radar. See `recorder.py` and `replayer.py` in the radar_gui project.",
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
    ["Room box", "Read `boundaryBox` and `sensorPosition` from the cfg, draw lines", "radar_gui: `scene_config.py`, `scene_geometry.py`"],
    ["Dot size", "size = log2(snr), limited to 2..14", "radar_gui: `visualizer.py`"],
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
    ["Unplug the USB cable while running", "An error message, **not** a frozen window"],
], widths=[8.0, 9.0])

H2("Step 11  -  Package it")
CODE("""pip install pyinstaller
pyinstaller --onefile -w -n RadarViewer src/radar_viz/viewer.py""")
P("Give the `config` folder together with the `.exe`.")

H2("Where each job lives")
TABLE(["Job", "Our starter repo", "radar_gui project", "TI Industrial Visualizer"], [
    ["Serial + config", "`radar_link.py`", "`uart_parser.py`, `radar_interface.py`", "`gui_parser.py`"],
    ["Decode frames", "`tlv.py`", "`parseFrame.py`, `parseTLVs.py`", "`common/parseFrame.py`"],
    ["3D view", "`viewer.py`", "`visualizer.py`, `gui.py`", "`gui_core.py`, `gui_threads.py`"],
    ["Record / replay", "(your task)", "`recorder.py`, `replayer.py`", "'Save Data to File' box"],
    ["Room box", "(your task)", "`scene_config.py`", "inside the demo class"],
    ["Machine learning", "-", "`train_model.py`, `predictor.py`", "`Demo_Classes/`"],
    ["Test without radar", "`synthetic.py`", "`replayer.py`", "replay mode"],
], widths=[3.2, 3.6, 5.4, 4.8])
H3("Suggested learning path")
N(["Run TI's visualizer (Part 1, Step 7).",
   "Run our `--demo`.",
   "Run `check_link` on the radar.",
   "Run our viewer on the radar.",
   "Read `radar_gui/gui.py` to see record and replay.",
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
    ["2", "Draw the room box from `boundaryBox` in the cfg", "`GLLinePlotItem`, `scene_config.py`"],
    ["3", "Add a Record button that writes a CSV", "radar_gui `recorder.py`"],
    ["4", "Add a Replay button with a speed slider", "feed Frames into the same queue"],
    ["5", "Print the height of each person (maxZ - minZ)", "TLV 1012 -> `frame.heights`"],
    ["6", "Colour dots by track ID instead of SNR", "column 6 of `frame.points`"],
], widths=[1.0, 9.0, 7.0])

H2("Sources")
B(["TI mmWave Radar Toolbox 4.00.00.05: *Understanding UART Data Output Format*, *3D People Tracking User Guide*, "
   "*Using UniFlash with mmWave*, *EVM Setup and Operational Modes*, *mmWave Applications Visualizer User Guide*.",
   "The `radar_gui` project: `radar_interface.py`, `uart_parser.py`, `parseTLVs.py`, `visualizer.py`.",
   "Screenshots in Part 1 come from the three recorded download walkthrough videos."])

out = HERE / "Radar_Student_Guide.docx"
doc.save(out)
print("wrote", out)
