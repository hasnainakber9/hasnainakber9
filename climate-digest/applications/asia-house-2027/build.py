"""Word files from the two texts. python3 build.py"""
import re

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

for src, out in (("statement.md", "Akber_Statement.docx"), ("proposal.md", "Akber_Proposal.docx")):
    d = docx.Document()
    s = d.sections[0]
    s.page_width, s.page_height, s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(21), Cm(29.7), Cm(2.3), Cm(2.3), Cm(1.9), Cm(1.8)
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    st.paragraph_format.space_after, st.paragraph_format.line_spacing = Pt(5), 1.06

    def runs(p, t):
        for x in re.split(r"(\*\*.+?\*\*)", t):
            r = p.add_run(x.strip("*") if x.startswith("**") else x)
            r.bold = x.startswith("**")
        return p

    p = d.add_paragraph("Syed Hasnain Akber · Asia House Fellowship 2027/28")
    p.runs[0].font.size, p.runs[0].font.color.rgb = Pt(9.5), RGBColor(0x55, 0x55, 0x55)
    table = []
    lines = open(src).read().split("\n") + [""]
    for t in lines:
        if t.startswith("|"):
            if not set(t) <= set("|- "):
                table.append([c.strip() for c in t.strip("|").split("|")])
            continue
        if table:
            g = d.add_table(0, 2)
            g.style, g.autofit = "Table Grid", False
            g.columns[0].width, g.columns[1].width = Cm(3), Cm(13.4)
            for i, r in enumerate(table):
                c = g.add_row().cells
                for k, v in enumerate(r):
                    q = c[k].paragraphs[0]
                    q.paragraph_format.space_after = Pt(1)
                    q.add_run(v).bold = i == 0
                c[0].width, c[1].width = Cm(3), Cm(13.4)
            d.add_paragraph().paragraph_format.space_after = Pt(0)
            table = []
        if not t.strip():
            continue
        if t.startswith("# "):
            p = d.add_paragraph()
            r = p.add_run(t[2:])
            r.bold, r.font.size = True, Pt(16)
        elif re.fullmatch(r"\*\*[^*]+\*\*", t):
            p = runs(d.add_paragraph(), t)
            p.paragraph_format.space_before, p.paragraph_format.space_after, p.paragraph_format.keep_with_next = Pt(6), Pt(2), True
        elif t.startswith("- "):
            p = runs(d.add_paragraph(style="List Bullet"), t[2:])
            p.paragraph_format.space_after = Pt(2)
        elif re.match(r"\d\. ", t):
            p = runs(d.add_paragraph(style="List Number"), t[3:])
            p.paragraph_format.space_after = Pt(3)
        else:
            runs(d.add_paragraph(), t).alignment = WD_ALIGN_PARAGRAPH.LEFT
    d.save(out)
