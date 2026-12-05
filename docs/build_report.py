"""Combine the three docs into REPORT.md and REPORT.docx.   python docs/build_report.py"""
import re
from pathlib import Path

from docx import Document
from docx.shared import Pt

D = Path(__file__).parent
FILES = ["01_software_installation.md", "02_radar_pc_interface.md", "03_design_a_visualizer.md"]
TITLE = "Radar Report: Installation, PC Interface and Visualizer Design (IWR6843 / AWR6843 AOP)"

md_all = f"# {TITLE}\n\n" + "\n\n---\n\n".join((D / f).read_text(encoding="utf-8") for f in FILES)
(D / "REPORT.md").write_text(md_all, encoding="utf-8")


def runs(par, text):
    for i, part in enumerate(re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text)):
        if part.startswith("**") and part.endswith("**"):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = par.add_run(part[1:-1]); r.font.name = "Consolas"
        else:
            par.add_run(part)


doc = Document()
doc.styles["Normal"].font.name = "Calibri"
doc.styles["Normal"].font.size = Pt(11)
lines, i = md_all.split("\n"), 0
while i < len(lines):
    ln = lines[i]
    if ln.startswith("```"):
        i += 1; code = []
        while i < len(lines) and not lines[i].startswith("```"):
            code.append(lines[i]); i += 1
        p = doc.add_paragraph(); r = p.add_run("\n".join(code)); r.font.name = "Consolas"; r.font.size = Pt(9)
    elif ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1]):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            if not re.match(r"^\|[\s:|-]+\|$", lines[i]):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
            i += 1
        t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
        for r_i, row in enumerate(rows):
            for c_i, cell in enumerate(row[: len(rows[0])]):
                par = t.cell(r_i, c_i).paragraphs[0]; runs(par, cell)
                if r_i == 0:
                    for r in par.runs: r.bold = True
        doc.add_paragraph(); continue
    elif m := re.match(r"^(#{1,3}) (.*)", ln):
        doc.add_heading(m.group(2).replace("`", ""), level=len(m.group(1)) - 1 if len(m.group(1)) > 1 else 0)
    elif re.match(r"^\s*[-*] ", ln):
        runs(doc.add_paragraph(style="List Bullet"), re.sub(r"^\s*[-*] ", "", ln))
    elif re.match(r"^\s*\d+\. ", ln):
        runs(doc.add_paragraph(style="List Number"), re.sub(r"^\s*\d+\. ", "", ln))
    elif ln.strip() in ("---", ""):
        pass
    elif ln.startswith(">"):
        p = doc.add_paragraph(); runs(p, ln.lstrip("> ")); p.paragraph_format.left_indent = Pt(18)
    else:
        runs(doc.add_paragraph(), ln)
    i += 1
doc.save(D / "REPORT.docx")
print("wrote REPORT.md and REPORT.docx")
