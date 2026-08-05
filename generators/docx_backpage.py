# -*- coding: utf-8 -*-
"""Fills NSDA's legacy TR Form-14 "back page" bill summary (SutonnyMJ/Nikosh
mixed-font government form) by editing specific runs in a bundled template —
labels/instructions stay untouched (legacy Bijoy-encoded font), only the
Unicode Bengali numeral runs are replaced, exactly the way these forms are
actually filled in by hand/typing.

Coordinate map (found by inspecting a real filled sample):
  tables[3].rows[1].cells[0].paragraphs[4].runs[0/1] -> total DA-days label ("৫.৫")
  tables[3].rows[1].cells[1].paragraphs[1].runs[0]    -> road/mileage fare total
  tables[3].rows[1].cells[1].paragraphs[4].runs[0]    -> DA amount total
  tables[3].rows[3].cells[1].paragraphs[0].runs[0]    -> grand total (bill total)
  tables[3].rows[6].cells[1].paragraphs[2].runs[0]    -> grand total (net/residual)
  tables[3].rows[1].cells[3].paragraphs[1].runs[0]    -> officer name (payee)
  body paragraph (NID line) run with the NID digits
  body paragraph (payable line) -> amount digits + amount-in-words
"""

import os
import sys
import unicodedata

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from billing import bn_amount, amount_in_words  # noqa: E402

from docx import Document


def _nfc(s):
    return unicodedata.normalize("NFC", s or "")

TEMPLATE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "assets", "back_page_template.docx")


def _find_nid_run(doc):
    for p in doc.paragraphs:
        if "NID" in p.text and any(ch.isdigit() for ch in p.text):
            for r in p.runs:
                # the NID digits are Bengali-digit run following the "NID:" label
                if r.text.strip() and all(('০' <= ch <= '৯') for ch in r.text.strip()):
                    return r
    return None


def _find_payable_paragraph(doc):
    for p in doc.paragraphs:
        if "প্রদেয় বিল টাকা" in _nfc(p.text):
            return p
    return None


def build_back_page_docx(bill, out_path: str, officer_nid: str = ""):
    if not os.path.exists(TEMPLATE_PATH):
        raise FileNotFoundError(f"Back-page template not found at {TEMPLATE_PATH}")

    doc = Document(TEMPLATE_PATH)
    totals = bill.totals()
    mileage_total = int(totals["mileage_total"])
    da_total = int(totals["da_total"])
    grand_total = int(totals["grand_total"])
    da_days_total = totals["da_days_total"]

    t = doc.tables[3]

    # DA-days figure embedded in the column-11 label ("৫.৫  দিনের জন্য ...")
    da_days_cell = t.rows[1].cells[0]
    da_days_para = da_days_cell.paragraphs[4]
    if len(da_days_para.runs) >= 2:
        days_str = f"{da_days_total:g}".replace(".", ".").translate(
            str.maketrans("0123456789.", "০১২৩৪৫৬৭৮৯."))
        da_days_para.runs[0].text = days_str
        da_days_para.runs[1].text = ""

    value_cell = t.rows[1].cells[1]
    value_cell.paragraphs[1].runs[0].text = bn_amount(mileage_total)
    value_cell.paragraphs[4].runs[0].text = bn_amount(da_total)

    t.rows[3].cells[1].paragraphs[0].runs[0].text = bn_amount(grand_total)
    t.rows[6].cells[1].paragraphs[2].runs[0].text = bn_amount(grand_total)

    name_cell = t.rows[1].cells[3]
    name_para = name_cell.paragraphs[1]
    if name_para.runs:
        name_para.runs[0].text = bill.officer_name

    if officer_nid:
        nid_run = _find_nid_run(doc)
        if nid_run is not None:
            nid_run.text = officer_nid.translate(
                str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))

    payable_p = _find_payable_paragraph(doc)
    if payable_p is not None and len(payable_p.runs) >= 21:
        payable_p.runs[1].text = bn_amount(grand_total)
        words = amount_in_words(grand_total)
        payable_p.runs[8].text = words
        for i in range(9, 20):
            payable_p.runs[i].text = ""

    doc.save(out_path)
    return out_path
