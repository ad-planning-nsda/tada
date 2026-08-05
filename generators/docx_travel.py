# -*- coding: utf-8 -*-
"""Builds the ভ্রমণ বিবরণী (travel description) docx that accompanies the
TA/DA bill, matching the layout of NSDA's sample travel-description files."""

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from billing import bn_date  # noqa: E402


def _set_bn_font(run, size=11, bold=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Nikosh"
    rpr = run._element.get_or_add_rPr()
    rFonts = rpr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = rpr.makeelement(qn('w:rFonts'), {})
        rpr.append(rFonts)
    rFonts.set(qn('w:cs'), "Nikosh")
    rFonts.set(qn('w:eastAsia'), "Nikosh")


def _add_run(paragraph, text, size=11, bold=False):
    r = paragraph.add_run(text)
    _set_bn_font(r, size=size, bold=bold)
    return r


def build_travel_description_docx(bill, out_path: str):
    doc = Document()
    section = doc.sections[0]
    section.left_margin = Cm(2)
    section.right_margin = Cm(2)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_run(title, "ভ্রমণ বিবরণী", size=14, bold=True)

    intro = doc.add_paragraph()
    _add_run(intro, "জাতীয় দক্ষতা উন্নয়ন কর্তৃপক্ষ এর নিম্নোক্ত স্মারক এর আদেশ অনুসারে "
                     "ছকে উল্লিখিত তথ্যানুযায়ী ")
    _add_run(intro, f"{bill.officer_name}, {bill.designation}", bold=True)
    _add_run(intro, ", জাতীয় দক্ষতা উন্নয়ন কর্তৃপক্ষ এর ভ্রমণ বিবরণী:")

    table = doc.add_table(rows=2, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    hdr = table.rows[0].cells
    merged1 = hdr[0].merge(hdr[3])
    merged1.text = "ভ্রমণ ও যাত্রাবিরতি সমূহের বিবরণ"
    hdr[4].text = "ভ্রমণের মাধ্যম"
    hdr[5].text = "অফিস আদেশ এর স্মারক নং"

    sub = table.rows[1].cells
    sub[0].text = "প্রস্থান"
    sub[1].text = "আগমণ"
    sub[2].text = "তারিখ"
    sub[3].text = "সময়"

    num_row = table.add_row().cells
    for i in range(6):
        num_row[i].text = str(i + 1)

    for cell_row in [table.rows[0].cells, table.rows[1].cells, num_row]:
        for c in cell_row:
            for p in c.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for r in p.runs:
                    _set_bn_font(r, size=10, bold=True)

    for leg in bill.legs:
        rows = leg.rows()
        r1, r2, r3 = rows

        table_row1 = table.add_row().cells
        table_row1[0].text = r1["origin"]
        table_row1[1].text = r1["dest"]
        table_row1[2].text = bn_date(r1["date"])
        table_row1[3].text = r1["time_desc"]
        table_row1[4].text = r1["mode"]
        table_row1[5].text = r1["memo_no"]

        table_row2 = table.add_row().cells
        table_row2[0].text = ""
        table_row2[1].text = f"{r2['dest']}\n{leg.stp_names}".strip()
        table_row2[2].text = bn_date(r2["date"])
        table_row2[3].text = r2["time_desc"]

        table_row3 = table.add_row().cells
        table_row3[0].text = r3["origin"]
        table_row3[1].text = r3["dest"]
        table_row3[2].text = bn_date(r3["date"])
        table_row3[3].text = r3["time_desc"]
        table_row3[4].text = r3["mode"]

        # অফিস আদেশ এর স্মারক নং is one value per leg, not per row —
        # merge it vertically across the leg's 3 rows.
        merged_memo_cell = table_row1[5].merge(table_row3[5])
        merged_memo_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    for row in table.rows[3:]:
        for c in row.cells:
            for p in c.paragraphs:
                for r in p.runs:
                    _set_bn_font(r, size=10)

    doc.add_paragraph()
    approved = doc.add_paragraph()
    _add_run(approved, "অনুমোদিত")

    doc.add_paragraph()
    sig_table = doc.add_table(rows=1, cols=3)
    cells = sig_table.rows[0].cells
    cells[2].text = f"{bill.officer_name}\n{bill.designation}\n{bill.department}"
    for p in cells[2].paragraphs:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            _set_bn_font(r, size=11)

    doc.save(out_path)
    return out_path
