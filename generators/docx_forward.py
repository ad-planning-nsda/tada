# -*- coding: utf-8 -*-
"""Builds the forwarding letter requesting approval of the TA/DA bill,
matching NSDA's sample forwarding-letter format."""

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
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


def _add_run(paragraph, text, size=11, bold=False):
    r = paragraph.add_run(text)
    _set_bn_font(r, size=size, bold=bold)
    return r


def build_forwarding_letter_docx(bill, letter_date, out_path: str):
    doc = Document()
    section = doc.sections[0]
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    p = doc.add_paragraph()
    _add_run(p, f"তারিখ: {bn_date(letter_date)}")

    doc.add_paragraph()
    for line in ["বরাবর", "নির্বাহী চেয়ারম্যান (সচিব)", "জাতীয় দক্ষতা উন্নয়ন কর্তৃপক্ষ",
                 "১১-১২ তলা, বিনিয়োগ ভবন", "ই-৬/বি, আগারগাঁও, শের-ই-বাংলা নগর, ঢাকা-১২০৭।"]:
        pp = doc.add_paragraph()
        _add_run(pp, line)

    doc.add_paragraph()
    subj = doc.add_paragraph()
    _add_run(subj, "বিষয়: ভ্রমণ বিল অনুমোদন।", bold=True)

    doc.add_paragraph()
    salu = doc.add_paragraph()
    _add_run(salu, "মহোদয়,")

    body1 = doc.add_paragraph()
    _add_run(body1, "আমি নিম্ন স্বাক্ষরকারী এনএসডিএ এর অফিস আদেশ মোতাবেক বিভিন্ন প্রতিষ্ঠানে "
                     "অ্যাসেসমেন্ট এবং পরিদর্শন সংক্রান্ত দায়িত্ব পালন করি। এ সংক্রান্ত টিএ/ডিএ "
                     "বিল প্রস্তুত করা হয়েছে।")

    body2 = doc.add_paragraph()
    _add_run(body2, "এমতাবস্থায়, প্রস্তুতকৃত টিএ/ডিএ বিলটি আপনার সদয় অনুমোদনের জন্য এতদসঙ্গে "
                     "প্রেরণ করা হলো।")

    doc.add_paragraph()
    closing = doc.add_paragraph()
    _add_run(closing, "নিবেদক")

    doc.add_paragraph()
    doc.add_paragraph()
    sig = doc.add_paragraph()
    _add_run(sig, f"{bill.officer_name}\n{bill.designation}\n{bill.department}")

    doc.add_paragraph()
    attach_head = doc.add_paragraph()
    _add_run(attach_head, "সংযুক্তি:", bold=True)

    for line in ["০১। প্রস্তুতকৃত ভ্রমণ ব্যয় বিল।", "০২। ভ্রমণ বিবরণী।", "০৩। অফিস আদেশ।",
                 "০৪। https://ibas.finance.gov.bd/Public/DistanceMatrix থেকে প্রাপ্ত দূরত্ব।"]:
        pp = doc.add_paragraph()
        _add_run(pp, line)

    doc.save(out_path)
    return out_path
