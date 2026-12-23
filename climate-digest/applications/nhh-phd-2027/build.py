"""python3 build.py -> three Word files and PDFs (needs pandoc, python-docx, LibreOffice)"""
import subprocess
import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt, RGBColor
for f, o, head in (("statement", "Akber_Statement_of_Purpose", "Statement of purpose"), ("proposal", "Akber_Research_Proposal", None), ("research_list", "Akber_Research_Activities", None)):
    t = open(f + ".md").read()
    if head: t = f"# {head}\n\nSyed Hasnain Akber\n\n" + t
    subprocess.run(["pandoc", "-f", "markdown", "-o", o + ".docx"], input=t, text=True, check=True); d = docx.Document(o + ".docx"); s = d.sections[0]
    s.page_width, s.page_height, s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(21), Cm(29.7), Cm(2.5), Cm(2.5), Cm(2.2), Cm(2)
    for st in d.styles:
        if st.type == 1 and st.font is not None:
            st.font.name = "Cambria"; rf = st.element.get_or_add_rPr().find(qn("w:rFonts"))
            if rf is not None: [rf.attrib.pop(k) for k in list(rf.attrib) if "heme" in k]; rf.set(qn("w:ascii"), "Cambria"); rf.set(qn("w:hAnsi"), "Cambria"); rf.set(qn("w:cs"), "Cambria")
            if st.name.startswith("Heading"): st.font.color.rgb = RGBColor(0, 0, 0); st.font.bold = True; st.font.italic = False; st.font.size = Pt(16 if st.name.endswith("1") else 12)
    ref = False
    for p in d.paragraphs:
        p.paragraph_format.space_after = Pt(5); p.paragraph_format.line_spacing = 1.08
        if not p.style.name.startswith("Heading"): [setattr(r.font, "size", Pt(9.5 if ref else 11)) for r in p.runs]
        if p.text == "References": ref = True
        elif ref: p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(.8), Cm(-.8)
    for tb in d.tables:
        w = [Cm(11.5), Cm(4.5)] if "Policy" in tb.cell(0, 0).text else [Cm(4), Cm(12)]
        tb.autofit = False; b = OxmlElement("w:tblBorders")
        for e in ("top", "bottom", "insideH"): x = OxmlElement("w:" + e); [x.set(qn("w:" + k), v) for k, v in (("val", "single"), ("sz", "4"), ("color", "999999"))]; b.append(x)
        tb._tbl.tblPr.append(b)
        for row in tb.rows:
            for c, q in zip(row.cells, w): c.width = q; [setattr(r.font, "size", Pt(10)) for p in c.paragraphs for r in p.runs]
        for g, q in zip(tb._tbl.tblGrid.findall(qn("w:gridCol")), w): g.set(qn("w:w"), str(int(q.twips)))
    d.core_properties.author, d.core_properties.title = "Syed Hasnain Akber", o.replace("_", " "); d.save(o + ".docx"); subprocess.run(["soffice", "--headless", "--convert-to", "pdf", o + ".docx"], check=True, capture_output=True)
