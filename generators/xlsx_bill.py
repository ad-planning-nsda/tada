# -*- coding: utf-8 -*-
"""Builds the ভ্রমণ ব্যয় বিল (সরকারি কর্মকর্তা) xlsx — the bill "front page" —
replicating the column layout of NSDA's sample bills (Cox's Bazar / Sylhet /
Dhaka / Satkhira workbooks)."""

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

import math
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from billing import bn_amount, bn_digits, amount_in_words, bn_date  # noqa: E402

THIN = Side(style="thin", color="000000")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
BOLD = Font(bold=True)
WRAP_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
WRAP_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)

COLS = 18  # practical flattened column count for this generator
COL_WIDTHS = [10, 22, 10, 26, 10, 14, 8, 12, 10, 8, 8, 10, 24, 10, 12, 22, 12, 20]

# 1-based column indices used repeatedly below
COL_ORIGIN, COL_STATION, COL_DATE, COL_TIME, COL_MODE, COL_CATEGORY = 1, 2, 3, 4, 5, 6
COL_DIST, COL_RATE_FORMULA, COL_MILEAGE_AMT = 7, 8, 9
COL_DA_DAYS, COL_DA_RATE, COL_DA_AMT = 10, 11, 12
COL_ACTUAL_DESC, COL_ACTUAL_AMT, COL_ROW_TOTAL = 13, 14, 15
COL_PURPOSE, COL_LAST_INSPECTION, COL_REMARKS = 16, 17, 18

LINE_HEIGHT_PT = 15.5
MIN_ROW_HEIGHT = 24


def _fmt_date(d):
    return bn_date(d) if d else ""


def _estimate_lines(text, col_width):
    """Rough number of wrapped lines a string needs at a given openpyxl
    column width (Bangla glyphs are wider than Latin, so this is
    intentionally conservative)."""
    if not text:
        return 1
    chars_per_line = max(int(col_width * 1.15), 6)
    lines = 0
    for segment in str(text).split("\n"):
        seg_len = len(segment) or 1
        lines += math.ceil(seg_len / chars_per_line)
    return max(lines, 1)


def _write_header_field(ws, row, start_col, span, label, value):
    """Write 'label: value' merged across `span` columns starting at
    `start_col` (1-based), leaving the next column empty as a spacer."""
    end_col = start_col + span - 1
    if span > 1:
        ws.merge_cells(start_row=row, start_column=start_col,
                        end_row=row, end_column=end_col)
    cell = ws.cell(row=row, column=start_col, value=f"{label}: {value}")
    cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    return end_col


def build_bill_xlsx(bill, out_path: str, sheet_name: str = "bill"):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name[:31] if sheet_name else "bill"
    ws.sheet_view.rightToLeft = False

    # ---- header block --------------------------------------------------
    ws.merge_cells(f"A1:{get_column_letter(COLS)}1")
    ws["A1"] = "ভ্রমণ ব্যয় বিল (সরকারি কর্মকর্তা)"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A1"].alignment = WRAP_CENTER

    ws.merge_cells(f"A2:{get_column_letter(COLS)}2")
    ws["A2"] = f"দপ্তরের নাম: {bill.department}  জেলা: {bill.district}।"

    ws.merge_cells(f"A3:{get_column_letter(COLS)}3")
    ws["A3"] = f"স্থায়ী কর্মস্থল: {bill.workplace}"

    # Officer info spread across separate cell groups with spacer columns
    # in between (rather than one cell with tab characters), so it reads
    # cleanly and resizes properly in Excel.
    _write_header_field(ws, 4, 1, 4, "কর্মকর্তার নাম", bill.officer_name)      # A-D
    _write_header_field(ws, 4, 6, 4, "পদবি", bill.designation)                # F-I (E spacer)
    _write_header_field(ws, 4, 11, 4, "বেতন স্কেল", bill.salary_scale)        # K-N (J spacer)
    _write_header_field(ws, 4, 16, 3, "মূল বেতন", bill.basic_pay)             # P-R (O spacer)
    ws.row_dimensions[4].height = 28

    header_row = 6
    numrow = 8

    headers = ["প্রস্থান/আগমন", "স্টেশন", "তারিখ", "সময়", "ভ্রমনের প্রকার",
               "ক্যাটাগরি", "দূরত্ব", "হার (টাকা/কি.মি.)", "টাকার অংক",
               "দিনের সংখ্যা", "হার", "মোট", "বিবরণ", "টাকার অংক",
               "প্রতিটি সারির সমষ্টি", "উদ্দেশ্য", "শেষ পরিদর্শনের তারিখ",
               "মন্তব্য"]
    for idx, text in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=idx, value=text)
        c.font = BOLD
        c.alignment = WRAP_CENTER
        c.border = BORDER
        c2 = ws.cell(row=numrow, column=idx, value=bn_digits(idx))
        c2.alignment = WRAP_CENTER
        c2.border = BORDER
        c2.font = BOLD

    data_row = numrow + 1
    start_data_row = data_row

    # Track row heights (in "lines needed") as we go, per physical row.
    row_line_needs = {}

    def note_lines(row_num, col_idx, text):
        needed = _estimate_lines(text, COL_WIDTHS[col_idx - 1])
        row_line_needs[row_num] = max(row_line_needs.get(row_num, 1), needed)

    for leg in bill.legs:
        rows = leg.rows()
        leg_start_row = data_row

        for r in rows:
            vals = [
                r["origin"], r["dest"], _fmt_date(r["date"]), r["time_desc"],
                r["mode"], r["category"],
                bn_digits(r["distance"]) if r["distance"] != "" else "",
                r["rate_formula"],
                bn_digits(int(r["mileage_amount"])) if r["mileage_amount"] else "",
                bn_digits(r["da_days"]) if r["da_days"] else "",
                bn_digits(r["da_rate"]) if r["da_days"] else "",
                bn_digits(int(r["da_amount"])) if r["da_amount"] else "",
                "",  # actual expense description
                bn_digits(int(r["actual_expense"])) if r["actual_expense"] else "",
                bn_digits(int(r["row_total"])),
                "",  # উদ্দেশ্য (STP/memo text) — filled once, merged, below
                "",  # শেষ পরিদর্শনের তারিখ — filled once, merged, below
                "",  # মন্তব্য
            ]
            for ci, v in enumerate(vals, start=1):
                cell = ws.cell(row=data_row, column=ci, value=v)
                cell.border = BORDER
                cell.alignment = WRAP_LEFT if ci in (1, 2, 4) else WRAP_CENTER
                if v:
                    note_lines(data_row, ci, v)
            data_row += 1

        leg_end_row = data_row - 1

        # Category (F) — one value per leg, merged across its 3 rows
        if leg_end_row > leg_start_row:
            ws.merge_cells(start_row=leg_start_row, start_column=COL_CATEGORY,
                            end_row=leg_end_row, end_column=COL_CATEGORY)
        ws.cell(row=leg_start_row, column=COL_CATEGORY).alignment = WRAP_CENTER

        # উদ্দেশ্য (P) — STP names + memo text, merged across the leg's rows
        if leg_end_row > leg_start_row:
            ws.merge_cells(start_row=leg_start_row, start_column=COL_PURPOSE,
                            end_row=leg_end_row, end_column=COL_PURPOSE)
        purpose_cell = ws.cell(row=leg_start_row, column=COL_PURPOSE, value=rows[0]["remarks"])
        purpose_cell.alignment = WRAP_LEFT
        purpose_cell.border = BORDER
        needed = _estimate_lines(rows[0]["remarks"], COL_WIDTHS[COL_PURPOSE - 1])
        rows_in_leg = leg_end_row - leg_start_row + 1
        per_row_needed = math.ceil(needed / rows_in_leg)
        for rn in range(leg_start_row, leg_end_row + 1):
            row_line_needs[rn] = max(row_line_needs.get(rn, 1), per_row_needed)

        # শেষ পরিদর্শনের তারিখ (Q) — the assessment date, merged
        if leg_end_row > leg_start_row:
            ws.merge_cells(start_row=leg_start_row, start_column=COL_LAST_INSPECTION,
                            end_row=leg_end_row, end_column=COL_LAST_INSPECTION)
        insp_cell = ws.cell(row=leg_start_row, column=COL_LAST_INSPECTION,
                             value=bn_date(leg.assessment_date))
        insp_cell.alignment = WRAP_CENTER
        insp_cell.border = BORDER

        # borders on cells that merge_cells leaves untouched visually
        for rn in range(leg_start_row, leg_end_row + 1):
            for ci in (COL_CATEGORY, COL_PURPOSE, COL_LAST_INSPECTION):
                ws.cell(row=rn, column=ci).border = BORDER

    totals = bill.totals()
    ws.cell(row=data_row, column=1, value="মোট =").font = BOLD
    ws.cell(row=data_row, column=COL_MILEAGE_AMT, value=bn_digits(int(totals["mileage_total"]))).font = BOLD
    ws.cell(row=data_row, column=COL_DA_AMT, value=bn_digits(int(totals["da_total"]))).font = BOLD
    ws.cell(row=data_row, column=COL_ROW_TOTAL, value=bn_digits(int(totals["grand_total"]))).font = BOLD
    for ci in range(1, COLS + 1):
        ws.cell(row=data_row, column=ci).border = BORDER
    data_row += 1

    ws.merge_cells(start_row=data_row, start_column=1, end_row=data_row, end_column=COLS)
    ws.cell(row=data_row, column=1,
            value=f"কথায়: {amount_in_words(int(totals['grand_total']))}")
    data_row += 2

    notes = [
        "*স্টীমার ছাড়া সমূদ্রে বা নদীতে বাষ্পীয় লঞ্চে বা অন্য কোন জলযানে ভ্রমণ, সড়ক পথে ভ্রমণের অন্তর্ভূক্ত। "
        "ভ্রমণের নির্দিষ্ট রকম উল্লেখ করতে হবে।",
        "নোট: এই ফরমের অপর পিঠে-ভ্রমণ ব্যয় বিল (গেজেটেড কর্মকর্তা) প্রস্তুতের নির্দেশাবলী দ্রষ্টব্য।",
    ]
    for note in notes:
        ws.merge_cells(start_row=data_row, start_column=1, end_row=data_row, end_column=COLS)
        ws.cell(row=data_row, column=1, value=note).font = Font(size=9, italic=True)
        data_row += 1

    # column widths
    for i, w in enumerate(COL_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # auto row height based on estimated wrapped-line counts
    for rn in range(start_data_row, data_row):
        lines = row_line_needs.get(rn, 1)
        ws.row_dimensions[rn].height = max(MIN_ROW_HEIGHT, lines * LINE_HEIGHT_PT)

    # print-friendly page setup: landscape, fit to one page wide
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = 0.3
    ws.page_margins.right = 0.3
    ws.page_margins.top = 0.4
    ws.page_margins.bottom = 0.4

    wb.save(out_path)
    return out_path
