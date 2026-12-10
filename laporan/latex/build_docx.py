#!/usr/bin/env python3
"""
Convert modul5_satelit_leo.tex -> clean F4, 3cm-margin, Times New Roman 12pt .docx
with monochrome black-and-white academic tables, consistent fonts, justified body text,
numbered captions/equations, styled code blocks, and monochrome running header.
"""

import re
import subprocess
from pathlib import Path

from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
TEX_PATH = HERE / "modul5_satelit_leo.tex"
PRE_TEX_PATH = HERE / "_pandoc_tmp.tex"
RAW_DOCX_PATH = HERE / "_raw_modul5.docx"
OUT_DOCX_PATH = REPO_ROOT / "laporan" / "Laporan Hasil Percobaan Proyek - Simulasi Sistem Komunikasi Satelit LEO Berbasis GNU Radio Companion.docx"

THEME_FONT_ATTRS = ("asciiTheme", "hAnsiTheme", "cstheme", "eastAsiaTheme")


def preprocess_tex_for_pandoc(tex_text: str) -> str:
    """Clean LaTeX quirks so Pandoc converts all tables, captions, math, and headings cleanly."""
    tex = re.sub(r"\\usepackage\[[^\]]*\]\{geometry\}", "", tex_text)
    tex = re.sub(r"\\usepackage\{(?:tabularx|fancyhdr|titlesec|listings)\}\n?", "", tex)
    tex = re.sub(r"\\pagestyle\{fancy\}.*?\\renewcommand\{\\footrulewidth\}\{0pt\}\s*\}", "", tex, flags=re.S)
    tex = re.sub(r"\\titleformat\{[^\n]+\}\n?", "", tex)
    tex = re.sub(r"\\captionsetup\{.*?\n\}", "", tex, flags=re.S)
    tex = re.sub(r"\\lstdefinestyle\{pythoncode\}\{.*?\n\}", "", tex, flags=re.S)
    tex = re.sub(r"\\newcolumntype\{[^\n]+\n?", "", tex)
    tex = re.sub(r"\\sloppy\s*\n?", "", tex)
    tex = re.sub(r"\\emergencystretch[^\n]*\n?", "", tex)

    def _conv_table_begin(m):
        env = "longtable" if m.group(1) == "longtable" else "tabular"
        spec = m.group(2)
        spec = re.sub(r"[LC]\{[^}]+\}", "l", spec)
        spec = spec.replace("Y", "l")
        return f"\\begin{{{env}}}{{{spec}}}"

    tex = re.sub(
        r"^\\begin\{(tabularx|tabular|longtable)\}(?:\{\\textwidth\})?\{(.+)\}\s*$",
        _conv_table_begin,
        tex,
        flags=re.M,
    )
    tex = tex.replace(r"\end{tabularx}", r"\end{tabular}")

    tex = re.sub(
        r"\\endfirsthead.*?\\endhead",
        "",
        tex,
        flags=re.S,
    )

    def _conv_multirow(m):
        content = m.group(1).replace(r"\\", " ")
        return content

    tex = re.sub(r"\\multirow\{\d+\}\{[^}]+\}\{([^}]+)\}", _conv_multirow, tex)
    tex = re.sub(r"\\cline\{[^}]+\}", r"\\hline", tex)

    tex = tex.replace(r"\begin{table}[H]", r"\begin{table}")
    tex = tex.replace(r"\begin{figure}[H]", r"\begin{figure}")

    tex = re.sub(
        r"% ==================== JUDUL MODUL ====================.*?\\vspace\{6pt\}",
        r"\\begin{center}\n{\\Large\\textbf{Laporan Hasil Percobaan Proyek}}\\\\\n{\\Large\\textbf{Simulasi Sistem Komunikasi Satelit LEO (\\textit{Low Earth Orbit}) Berbasis GNU Radio Companion}}\n\\end{center}\n\n__TITLE_RULE__",
        tex,
        flags=re.S,
    )

    tbl_counter = [0]
    fig_counter = [0]

    def _number_table_captions(block: str) -> str:
        tbl_counter[0] += 1
        n = tbl_counter[0]
        return re.sub(
            r"\\caption\{",
            lambda _: f"\\caption{{Tabel {n}: ",
            block,
            count=1,
        )

    def _number_figure_captions(block: str) -> str:
        fig_counter[0] += 1
        n = fig_counter[0]
        return re.sub(
            r"\\caption\{",
            lambda _: f"\\caption{{Gambar {n}: ",
            block,
            count=1,
        )

    tex = re.sub(
        r"\\begin\{(?:table|longtable)\}.*?\\end\{(?:table|longtable)\}",
        lambda m: _number_table_captions(m.group(0)),
        tex,
        flags=re.S,
    )
    tex = re.sub(
        r"\\begin\{figure\}.*?\\end\{figure\}",
        lambda m: _number_figure_captions(m.group(0)),
        tex,
        flags=re.S,
    )

    eq_counter = [0]

    def _tag_equation(m):
        eq_counter[0] += 1
        body = m.group(1).strip()
        return f"\\begin{{equation}}\n{body} \\qquad ({eq_counter[0]})\n\\end{{equation}}"

    tex = re.sub(
        r"\\begin\{equation\}(.*?)\\end\{equation\}",
        _tag_equation,
        tex,
        flags=re.S,
    )

    tex = re.sub(r"\\begin\{lstlisting\}\[[^\]]*\]", r"\\begin{lstlisting}", tex)
    tex = tex.replace(r"\hline\hline", r"\hline")
    return tex


def enforce_rfonts(rPr, font_name: str):
    """Set explicit font on all w:rFonts slots and remove theme font attributes."""
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in THEME_FONT_ATTRS:
        if qn(f"w:{attr}") in rFonts.attrib:
            del rFonts.attrib[qn(f"w:{attr}")]
    for slot in ("ascii", "hAnsi", "cs", "eastAsia"):
        rFonts.set(qn(f"w:{slot}"), font_name)


def set_el_run_font(r_el, name="Times New Roman", size_pt=12, bold=None, italic=None, color_hex="000000"):
    """Apply consistent font, size, emphasis, and color directly on any <w:r> element."""
    rPr = r_el.find(qn("w:rPr"))
    if rPr is None:
        rPr = OxmlElement("w:rPr")
        r_el.insert(0, rPr)
    enforce_rfonts(rPr, name)

    if size_pt is not None:
        half_pts = str(int(round(size_pt * 2)))
        for tag in ("w:sz", "w:szCs"):
            sz_el = rPr.find(qn(tag))
            if sz_el is None:
                sz_el = OxmlElement(tag)
                rPr.append(sz_el)
            sz_el.set(qn("w:val"), half_pts)

    if bold is not None:
        for tag in ("w:b", "w:bCs"):
            b_el = rPr.find(qn(tag))
            if bold:
                if b_el is None:
                    rPr.append(OxmlElement(tag))
                elif qn("w:val") in b_el.attrib:
                    del b_el.attrib[qn("w:val")]
            else:
                if b_el is not None:
                    rPr.remove(b_el)

    if italic is not None:
        for tag in ("w:i", "w:iCs"):
            i_el = rPr.find(qn(tag))
            if italic:
                if i_el is None:
                    rPr.append(OxmlElement(tag))
                elif qn("w:val") in i_el.attrib:
                    del i_el.attrib[qn("w:val")]
            else:
                if i_el is not None:
                    rPr.remove(i_el)

    if color_hex is not None:
        c_el = rPr.find(qn("w:color"))
        if c_el is None:
            c_el = OxmlElement("w:color")
            rPr.append(c_el)
        for attr in ("themeColor", "themeTint", "themeShade"):
            if qn(f"w:{attr}") in c_el.attrib:
                del c_el.attrib[qn(f"w:{attr}")]
        c_el.set(qn("w:val"), color_hex)


def set_run_font(run, name="Times New Roman", size_pt=12, bold=None, italic=None, color_rgb=None):
    color_hex = None
    if color_rgb is not None:
        color_hex = f"{color_rgb[0]:02X}{color_rgb[1]:02X}{color_rgb[2]:02X}"
    set_el_run_font(run._r, name=name, size_pt=size_pt, bold=bold, italic=italic, color_hex=color_hex)


def is_in_omath(el) -> bool:
    cur = el.getparent()
    while cur is not None:
        if cur.tag in (qn("m:oMath"), qn("m:oMathPara")):
            return True
        if cur.tag == qn("w:p"):
            return False
        cur = cur.getparent()
    return False


def is_display_math_paragraph(p) -> bool:
    """True only for standalone equation paragraphs, NOT paragraphs with inline math."""
    if p._p.findall(f".//{qn('m:oMathPara')}"):
        return True
    if p._p.findall(f".//{qn('m:oMath')}"):
        for t_el in p._p.findall(f".//{qn('w:t')}"):
            if not is_in_omath(t_el) and t_el.text and t_el.text.strip():
                return False
        return True
    return False


def is_code_run_el(r_el) -> bool:
    rPr = r_el.find(qn("w:rPr"))
    if rPr is None:
        return False
    rStyle = rPr.find(qn("w:rStyle"))
    if rStyle is not None:
        val = rStyle.get(qn("w:val"), "")
        if "Verbatim" in val or "Code" in val:
            return True
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is not None:
        for slot in ("ascii", "hAnsi"):
            if rFonts.get(qn(f"w:{slot}")) == "Consolas":
                return True
    return False


def enforce_document_fonts(doc):
    """Force Times New Roman (and Consolas for code) across docDefaults, all styles, and numbering."""
    styles_el = doc.styles.element
    doc_defaults = styles_el.find(qn("w:docDefaults"))
    if doc_defaults is not None:
        rPrDefault = doc_defaults.find(qn("w:rPrDefault"))
        if rPrDefault is None:
            rPrDefault = OxmlElement("w:rPrDefault")
            doc_defaults.insert(0, rPrDefault)
        rPr = rPrDefault.find(qn("w:rPr"))
        if rPr is None:
            rPr = OxmlElement("w:rPr")
            rPrDefault.append(rPr)
        enforce_rfonts(rPr, "Times New Roman")
        for tag in ("w:sz", "w:szCs"):
            sz_el = rPr.find(qn(tag))
            if sz_el is None:
                sz_el = OxmlElement(tag)
                rPr.append(sz_el)
            sz_el.set(qn("w:val"), "24")
        c_el = rPr.find(qn("w:color"))
        if c_el is None:
            c_el = OxmlElement("w:color")
            rPr.append(c_el)
        c_el.set(qn("w:val"), "000000")

        pPrDefault = doc_defaults.find(qn("w:pPrDefault"))
        if pPrDefault is not None:
            pPr = pPrDefault.find(qn("w:pPr"))
            if pPr is not None:
                jc = pPr.find(qn("w:jc"))
                if jc is not None:
                    pPr.remove(jc)

    for st in doc.styles:
        st_name = st.name or ""
        target_font = "Consolas" if ("Verbatim" in st_name or "Code" in st_name) else "Times New Roman"
        rPr = st.element.find(qn("w:rPr"))
        if rPr is not None or hasattr(st, "font"):
            if rPr is None:
                rPr = OxmlElement("w:rPr")
                st.element.append(rPr)
            enforce_rfonts(rPr, target_font)
            c_el = rPr.find(qn("w:color"))
            if c_el is not None:
                for attr in ("themeColor", "themeTint", "themeShade"):
                    if qn(f"w:{attr}") in c_el.attrib:
                        del c_el.attrib[qn(f"w:{attr}")]
                c_el.set(qn("w:val"), "000000")
        if st_name in ("Normal", "Body Text", "First Paragraph", "Compact", "List Paragraph"):
            st.font.name = "Times New Roman"
            st.font.size = Pt(12)
            st.font.color.rgb = RGBColor(0, 0, 0)
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    try:
        numbering_part = doc.part.numbering_part
    except Exception:
        numbering_part = None
    if numbering_part is not None:
        for rFonts in numbering_part.element.findall(f".//{qn('w:rFonts')}"):
            for attr in THEME_FONT_ATTRS:
                if qn(f"w:{attr}") in rFonts.attrib:
                    del rFonts.attrib[qn(f"w:{attr}")]
            for slot in ("ascii", "hAnsi", "cs", "eastAsia"):
                rFonts.set(qn(f"w:{slot}"), "Times New Roman")


def set_cell_borders(cell, color="000000", sz="4", bottom_double=False):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcBorders")):
        tcPr.remove(old)
    bottom_val = "double" if bottom_double else "single"
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="{bottom_val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f"</w:tcBorders>"
    )
    tcPr.append(borders)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(old)
    mar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f"</w:tcMar>"
    )
    tcPr.append(mar)


def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_table_borders_and_width(table, total_width_mm=155.0):
    tblPr = table._tbl.tblPr
    for tag in ("w:tblBorders", "w:tblW", "w:tblLayout"):
        for old in tblPr.findall(qn(tag)):
            tblPr.remove(old)
    total_dxa = int(round(total_width_mm * 56.6929))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            "</w:tblBorders>"
        )
    )
    table.alignment = WD_TABLE_ALIGNMENT.CENTER


def add_p_bottom_border(paragraph, color="000000", sz="12"):
    pPr = paragraph._p.get_or_add_pPr()
    for old in pPr.findall(qn("w:pBdr")):
        pPr.remove(old)
    pPr.append(
        parse_xml(
            f'<w:pBdr {nsdecls("w")}>'
            f'<w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/>'
            "</w:pBdr>"
        )
    )


def style_code_paragraph(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    for old in pPr.findall(qn("w:shd")):
        pPr.remove(old)
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="F5F5F5"/>'))
    for old in pPr.findall(qn("w:pBdr")):
        pPr.remove(old)
    pPr.append(
        parse_xml(
            f'<w:pBdr {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="4" w:space="3" w:color="999999"/>'
            '<w:left w:val="single" w:sz="4" w:space="6" w:color="999999"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="3" w:color="999999"/>'
            '<w:right w:val="single" w:sz="4" w:space="6" w:color="999999"/>'
            "</w:pBdr>"
        )
    )
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_before = Pt(3)
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.line_spacing = 1.05
    paragraph.paragraph_format.left_indent = Mm(4)
    paragraph.paragraph_format.right_indent = Mm(2)
    for r_el in paragraph._p.findall(f".//{qn('w:r')}"):
        set_el_run_font(r_el, name="Consolas", size_pt=8.5, color_hex="000000")


def add_field_run(paragraph, field_name, font_name="Times New Roman", size_pt=10, bold=True, color_rgb=(0, 0, 0)):
    run_begin = paragraph.add_run()
    set_run_font(run_begin, font_name, size_pt, bold=bold, color_rgb=color_rgb)
    run_begin._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>'))

    run_instr = paragraph.add_run()
    set_run_font(run_instr, font_name, size_pt, bold=bold, color_rgb=color_rgb)
    instr = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {field_name} </w:instrText>')
    run_instr._r.append(instr)

    run_sep = paragraph.add_run()
    set_run_font(run_sep, font_name, size_pt, bold=bold, color_rgb=color_rgb)
    run_sep._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>'))

    run_val = paragraph.add_run("1")
    set_run_font(run_val, font_name, size_pt, bold=bold, color_rgb=color_rgb)

    run_end = paragraph.add_run()
    set_run_font(run_end, font_name, size_pt, bold=bold, color_rgb=color_rgb)
    run_end._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>'))


def setup_running_header(section):
    header = section.header
    header.is_linked_to_previous = False
    for p in list(header.paragraphs):
        p._element.getparent().remove(p._element)
    p = header.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    add_p_bottom_border(p, color="000000", sz="6")

    add_field_run(p, "PAGE", "Times New Roman", 10, bold=True, color_rgb=(0, 0, 0))
    r_title = p.add_run("   PRAKTIKUM SISTEM KOMUNIKASI RADIO DAN SATELIT")
    set_run_font(r_title, "Times New Roman", 10, bold=False, color_rgb=(0, 0, 0))


def infer_table_col_widths_mm(table, total_mm=155.0):
    """Assign proportional column widths in mm summing to 155 mm."""
    ncols = len(table.columns)
    first_row_txt = " | ".join(c.text.strip() for c in table.rows[0].cells)

    if "Jenis Orbit" in first_row_txt:
        return [28.0, 27.0, 26.0, 27.0, 47.0]
    if "Sensitivitas Hujan" in first_row_txt:
        return [29.0, 24.0, 29.0, 30.0, 43.0]
    if "Istilah / Kontrol" in first_row_txt:
        return [40.0, 33.0, 82.0]
    if "Modul Sumber" in first_row_txt:
        return [28.0, 49.0, 78.0]
    if "Blok / ID" in first_row_txt:
        return [38.0, 38.0, 79.0]
    if "Blok / Kontrol" in first_row_txt:
        return [38.0, 40.0, 77.0]
    if "Kondisi Audio WBFM" in first_row_txt:
        return [26.0, 20.0, 17.0, 20.0, 19.0, 22.0, 31.0]
    if "Slant Rain Loss" in first_row_txt:
        return [28.0, 20.0, 26.0, 22.0, 22.0, 37.0]
    if "Mode Kompensasi" in first_row_txt:
        return [28.0, 22.0, 18.0, 23.0, 28.0, 36.0]
    if "orbit_km" in first_row_txt:
        return [24.0, 22.0, 25.0, 23.0, 61.0]
    return [total_mm / ncols] * ncols


def merge_multirow_first_col(tbl):
    """Merge empty continuation cells in column 0 produced from LaTeX multirow."""
    first_row_txt = " | ".join(c.text.strip() for c in tbl.rows[0].cells)
    if not ("Kondisi Audio WBFM" in first_row_txt or "Slant Rain Loss" in first_row_txt):
        return
    r = 1
    nrows = len(tbl.rows)
    while r < nrows:
        if tbl.cell(r, 0).text.strip():
            end_r = r
            while end_r + 1 < nrows and not tbl.cell(end_r + 1, 0).text.strip():
                end_r += 1
            if end_r > r:
                tbl.cell(r, 0).merge(tbl.cell(end_r, 0))
            r = end_r + 1
        else:
            r += 1


def postprocess_docx():
    doc = Document(str(RAW_DOCX_PATH))

    for sec in doc.sections:
        sec.page_width = Mm(215.0)
        sec.page_height = Mm(330.0)
        sec.top_margin = Mm(30.0)
        sec.bottom_margin = Mm(30.0)
        sec.left_margin = Mm(30.0)
        sec.right_margin = Mm(30.0)
        sec.header_distance = Mm(12.0)
        sec.footer_distance = Mm(12.0)
        setup_running_header(sec)

    enforce_document_fonts(doc)

    for p in list(doc.paragraphs):
        style_name = p.style.name if p.style else ""
        txt = p.text.strip()

        if txt == "__TITLE_RULE__":
            p.clear()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(8)
            add_p_bottom_border(p, color="000000", sz="12")
            continue

        if "Source Code" in style_name or "Verbatim" in style_name:
            style_code_paragraph(p)
            continue

        if txt == "Laporan Hasil Percobaan Proyek" or txt.startswith("Simulasi Sistem Komunikasi Satelit LEO (Low Earth Orbit)"):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0 if txt == "Laporan Hasil Percobaan Proyek" else 2)
            p.paragraph_format.space_after = Pt(2 if txt == "Laporan Hasil Percobaan Proyek" else 4)
            for r_el in p._p.findall(f".//{qn('w:r')}"):
                if not is_in_omath(r_el):
                    set_el_run_font(r_el, "Times New Roman", 14, bold=True, color_hex="000000")
            continue

        is_caption = (
            "Caption" in style_name
            or re.match(r"^(Gambar|Tabel)\s+\d+\s*:", txt) is not None
        )
        if is_caption:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.line_spacing = 1.15
            if re.match(r"^Tabel\s+\d+\s*:", txt) or "Table Caption" in style_name:
                p.paragraph_format.keep_with_next = True

            if p.runs:
                r0 = p.runs[0]
                m_pref = re.match(r"^((?:Gambar|Tabel)\s+\d+\s*:)\s*(.*)$", r0.text, flags=re.S)
                if m_pref:
                    pref, tail = m_pref.group(1), m_pref.group(2)
                    r0.text = pref
                    set_run_font(r0, "Times New Roman", 11, bold=True, italic=False, color_rgb=(0, 0, 0))
                    if tail:
                        new_r = OxmlElement("w:r")
                        r0._r.addnext(new_r)
                        t_el = OxmlElement("w:t")
                        t_el.set(qn("xml:space"), "preserve")
                        t_el.text = " " + tail
                        new_r.append(t_el)
                    first_done = False
                    for r_el in p._p.findall(f".//{qn('w:r')}"):
                        if is_in_omath(r_el):
                            continue
                        if not first_done and r_el is r0._r:
                            first_done = True
                            continue
                        is_code = is_code_run_el(r_el)
                        set_el_run_font(
                            r_el,
                            "Consolas" if is_code else "Times New Roman",
                            10.0 if is_code else 11.0,
                            italic=not is_code,
                            color_hex="000000",
                        )
                else:
                    for r_el in p._p.findall(f".//{qn('w:r')}"):
                        if is_in_omath(r_el):
                            continue
                        is_code = is_code_run_el(r_el)
                        set_el_run_font(
                            r_el,
                            "Consolas" if is_code else "Times New Roman",
                            10.0 if is_code else 11.0,
                            italic=not is_code,
                            color_hex="000000",
                        )
            continue

        if style_name.startswith("Heading"):
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
            is_h3 = "3" in style_name
            for r_el in p._p.findall(f".//{qn('w:r')}"):
                if is_in_omath(r_el):
                    continue
                is_code_run = is_code_run_el(r_el)
                set_el_run_font(
                    r_el,
                    "Consolas" if is_code_run else "Times New Roman",
                    11 if is_code_run else 12,
                    bold=True,
                    italic=is_h3,
                    color_hex="000000",
                )
            continue

        has_drawing = bool(p._p.findall(f".//{qn('w:drawing')}"))
        if has_drawing:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            max_w_emu = int(Mm(148.0))
            for extent in p._p.findall(f".//{qn('wp:extent')}"):
                cx = int(extent.get("cx", "0"))
                cy = int(extent.get("cy", "0"))
                if cx > max_w_emu and cx > 0:
                    scale = max_w_emu / cx
                    extent.set("cx", str(max_w_emu))
                    extent.set("cy", str(int(round(cy * scale))))
            for ext in p._p.findall(f".//{qn('a:ext')}"):
                cx = int(ext.get("cx", "0"))
                cy = int(ext.get("cy", "0"))
                if cx > max_w_emu and cx > 0:
                    scale = max_w_emu / cx
                    ext.set("cx", str(max_w_emu))
                    ext.set("cy", str(int(round(cy * scale))))
            continue

        p.paragraph_format.line_spacing = 1.15
        if is_display_math_paragraph(p):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(5)

        for r_el in p._p.findall(f".//{qn('w:r')}"):
            if is_in_omath(r_el):
                continue
            if is_code_run_el(r_el):
                set_el_run_font(r_el, "Consolas", 10.5, color_hex="000000")
            else:
                set_el_run_font(r_el, "Times New Roman", 12, color_hex="000000")

    for tbl in doc.tables:
        col_widths = infer_table_col_widths_mm(tbl, 155.0)
        set_table_borders_and_width(tbl, 155.0)
        merge_multirow_first_col(tbl)

        tblGrid = tbl._tbl.tblGrid
        if tblGrid is not None:
            for col_el in list(tblGrid):
                tblGrid.remove(col_el)
            for w_mm in col_widths:
                gridCol = OxmlElement("w:gridCol")
                gridCol.set(qn("w:w"), str(int(round(w_mm * 56.6929))))
                tblGrid.append(gridCol)

        header_texts = [c.text.strip() for c in tbl.rows[0].cells]
        first_row_txt = " | ".join(header_texts)
        is_obs_table = any(
            k in first_row_txt
            for k in ("Kondisi Audio WBFM", "Slant Rain Loss", "Mode Kompensasi", "orbit_km")
        )
        font_sz = 10.0 if len(col_widths) >= 5 else 10.5

        keep_table_together = len(tbl.rows) <= 12
        for r_idx, row in enumerate(tbl.rows):
            trPr = row._tr.get_or_add_trPr()
            if trPr.find(qn("w:cantSplit")) is None:
                trPr.append(OxmlElement("w:cantSplit"))
            if r_idx == 0 and trPr.find(qn("w:tblHeader")) is None:
                trPr.append(OxmlElement("w:tblHeader"))

            cell_vpad = 120 if (is_obs_table and r_idx > 0) else 80

            for c_idx, cell in enumerate(row.cells):
                if c_idx < len(col_widths):
                    w_dxa = int(round(col_widths[c_idx] * 56.6929))
                    tcPr = cell._tc.get_or_add_tcPr()
                    for old in tcPr.findall(qn("w:tcW")):
                        tcPr.remove(old)
                    tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{w_dxa}" w:type="dxa"/>'))

                set_cell_borders(cell, color="000000", sz="4", bottom_double=(r_idx == 0))
                set_cell_margins(cell, top=cell_vpad, bottom=cell_vpad, left=95, right=95)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER if r_idx == 0 else WD_ALIGN_VERTICAL.TOP
                set_cell_shading(cell, "FFFFFF")

                hdr_lbl = header_texts[c_idx] if c_idx < len(header_texts) else ""
                is_center_col = any(
                    k in hdr_lbl
                    for k in (
                        "Ketinggian", "Periode", "Delay", "Simulasi", "Doppler", "FSPL",
                        "pass_pos", "Elevasi", "Slant Range", "rain_db", "Slant Rain",
                        "RX RMS", "Est. SNR", "Modulasi", "noise_amp", "orbit_km",
                    )
                )

                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(0)
                    p.paragraph_format.space_after = Pt(0)
                    p.paragraph_format.line_spacing = 1.12
                    if keep_table_together and r_idx < len(tbl.rows) - 1:
                        p.paragraph_format.keep_with_next = True
                    if r_idx == 0 or is_center_col:
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    else:
                        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    for r_el in p._p.findall(f".//{qn('w:r')}"):
                        if is_in_omath(r_el):
                            continue
                        is_code = is_code_run_el(r_el)
                        set_el_run_font(
                            r_el,
                            "Consolas" if is_code else "Times New Roman",
                            font_sz - 0.5 if is_code else font_sz,
                            bold=True if r_idx == 0 else None,
                            color_hex="000000",
                        )

    OUT_DOCX_PATH.parent.mkdir(parents=True, exist_ok=True)
    candidates = [
        OUT_DOCX_PATH,
        OUT_DOCX_PATH.with_name(f"{OUT_DOCX_PATH.stem} (Revisi).docx"),
    ] + [
        OUT_DOCX_PATH.with_name(f"{OUT_DOCX_PATH.stem} (Revisi {k}).docx")
        for k in range(2, 10)
    ]
    saved_path = None
    for cand in candidates:
        try:
            doc.save(str(cand))
            saved_path = cand
            break
        except PermissionError:
            continue
    if saved_path is None:
        raise PermissionError(f"All candidate output DOCX files are locked: {OUT_DOCX_PATH}")
    print(f"[OK] Saved formatted DOCX -> {saved_path}")
    return saved_path


def main():
    raw_tex = TEX_PATH.read_text(encoding="utf-8")
    pre_tex = preprocess_tex_for_pandoc(raw_tex)
    PRE_TEX_PATH.write_text(pre_tex, encoding="utf-8")

    try:
        cmd = [
            "pandoc",
            str(PRE_TEX_PATH.name),
            "--from=latex",
            "--to=docx",
            f"--resource-path={HERE}",
            "-o",
            str(RAW_DOCX_PATH.name),
        ]
        res = subprocess.run(cmd, cwd=str(HERE), capture_output=True, text=True, check=False)
        if res.stdout:
            print(res.stdout)
        if res.stderr:
            print("PANDOC STDERR:", res.stderr)
        if res.returncode != 0:
            raise RuntimeError(f"Pandoc failed with exit code {res.returncode}")

        postprocess_docx()
    finally:
        for tmp in (PRE_TEX_PATH, RAW_DOCX_PATH):
            if tmp.exists():
                tmp.unlink()


if __name__ == "__main__":
    main()
