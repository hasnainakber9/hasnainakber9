"""letter.md -> one-page PDF and Word file. python3 letters.py FOLDER"""
import subprocess, sys, docx
from docx.shared import Cm, Pt
f = sys.argv[1]; d = docx.Document(); s = d.sections[0]
s.page_width, s.page_height, s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(21), Cm(29.7), Cm(2.3), Cm(2.3), Cm(1.9), Cm(1.6)
n = d.styles["Normal"]; n.font.name, n.font.size, n.paragraph_format.space_after, n.paragraph_format.line_spacing = "Calibri", Pt(10.5), Pt(6), 1.05
d.add_paragraph().add_run("Syed Hasnain Akber").bold = True
for p in open(f"{f}/letter.md").read().strip().split("\n\n"): d.add_paragraph(p)
d.save(f"{f}/Akber_Letter.docx"); subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", f, f"{f}/Akber_Letter.docx"], check=True, capture_output=True)
print(f, subprocess.run(f"pdfinfo {f}/Akber_Letter.pdf | grep Pages", shell=True, capture_output=True, text=True).stdout.strip(), len(open(f"{f}/letter.md").read().split()), "words")
