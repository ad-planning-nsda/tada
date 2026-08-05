# -*- coding: utf-8 -*-
"""
Core TA/DA bill computation logic for NSDA officers.

Mileage rule (road travel, Category-2 / Grade 8-10, per NSDA sample bills):
    First 199 km  -> Tk 15/km
    Remaining km  -> Tk 12/km
(Applied separately to the outbound leg and the return leg, using the
same one-way distance for both.)

DA (দৈনিক ভাতা) row pattern:
    MULTI_DAY ("previous day departure / next-day-relative return", i.e.
    an overnight trip spanning two calendar dates):
        Row 1 (departure day)  -> 0.5 day DA
        Row 2 (inspection day) -> 1.0 day DA
        Row 3 (return day)     -> 0 DA
    SAME_DAY (single-date day trip, depart & return same date):
        Row 1 (departure)      -> 0 DA
        Row 2 (inspection)     -> 1.0 day DA
        Row 3 (return)         -> 0 DA
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

MULTI_DAY = "multi_day"   # আগের দিন গিয়ে পরের দিন ফেরত (overnight, 2 dates)
SAME_DAY = "same_day"     # একই দিনে গিয়ে একই দিনে ফেরত (single date)

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def bn_digits(value) -> str:
    """Convert an int/float/str of ASCII digits to Bengali digits, formatted."""
    if isinstance(value, float):
        if value == int(value):
            s = str(int(value))
        else:
            s = f"{value:.2f}".rstrip("0").rstrip(".")
    else:
        s = str(value)
    return s.translate(BN_DIGITS)


_BN_MONTHS = ["জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন",
              "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"]


def bn_date(d) -> str:
    """Format a date as '১৯ জানুয়ারি ২০২৬' (Bangla digits + Bangla month)."""
    if d is None:
        return ""
    day = bn_digits(d.day)
    month = _BN_MONTHS[d.month - 1]
    year = bn_digits(d.year)
    return f"{day} {month} {year}"


def bn_amount(value) -> str:
    """Format a taka amount with thousands separators (Bengali digits)."""
    if isinstance(value, float) and value == int(value):
        value = int(value)
    s = f"{value:,}"
    return s.translate(BN_DIGITS)


def bn_time(t) -> str:
    """Format a datetime.time as 'সকাল ৯.৩০' / 'রাত ১০' style Bangla phrase."""
    if t is None:
        return ""
    hour, minute = t.hour, t.minute
    if 4 <= hour < 6:
        period = "ভোর"
    elif 6 <= hour < 12:
        period = "সকাল"
    elif 12 <= hour < 16:
        period = "দুপুর"
    elif 16 <= hour < 18:
        period = "বিকাল"
    elif 18 <= hour < 20:
        period = "সন্ধ্যা"
    else:
        period = "রাত"
    hour12 = hour % 12
    if hour12 == 0:
        hour12 = 12
    if minute == 0:
        return f"{period} {bn_digits(hour12)}"
    return f"{period} {bn_digits(hour12)}.{bn_digits(f'{minute:02d}')}"


# ---------------------------------------------------------------------------
# Bangla number-to-words (up to crores) for the "কথায়" line
# ---------------------------------------------------------------------------

_ONES = ["", "এক", "দুই", "তিন", "চার", "পাঁচ", "ছয়", "সাত", "আট", "নয়",
         "দশ", "এগারো", "বারো", "তেরো", "চৌদ্দ", "পনেরো", "ষোল", "সতেরো",
         "আঠারো", "উনিশ", "বিশ", "একুশ", "বাইশ", "তেইশ", "চব্বিশ", "পঁচিশ",
         "ছাব্বিশ", "সাতাশ", "আঠাশ", "ঊনত্রিশ", "ত্রিশ", "একত্রিশ", "বত্রিশ",
         "তেত্রিশ", "চৌত্রিশ", "পঁয়ত্রিশ", "ছত্রিশ", "সাঁইত্রিশ", "আটত্রিশ",
         "ঊনচল্লিশ", "চল্লিশ", "একচল্লিশ", "বিয়াল্লিশ", "তেতাল্লিশ",
         "চুয়াল্লিশ", "পঁইতাল্লিশ", "ছেচল্লিশ", "সাতচল্লিশ", "আটচল্লিশ",
         "ঊনপঞ্চাশ", "পঞ্চাশ", "একান্ন", "বাহান্ন", "তেপ্পান্ন", "চুয়ান্ন",
         "পঞ্চান্ন", "ছাপ্পান্ন", "সাতান্ন", "আটান্ন", "ঊনষাট", "ষাট",
         "একষট্টি", "বাষট্টি", "তেষট্টি", "চৌষট্টি", "পঁয়ষট্টি", "ছেষট্টি",
         "সাতষট্টি", "আটষট্টি", "ঊনসত্তর", "সত্তর", "একাত্তর", "বাহাত্তর",
         "তিয়াত্তর", "চুয়াত্তর", "পঁচাত্তর", "ছিয়াত্তর", "সাতাত্তর",
         "আটাত্তর", "ঊনআশি", "আশি", "একাশি", "বিরাশি", "তিরাশি", "চুরাশি",
         "পঁচাশি", "ছিয়াশি", "সাতাশি", "আটাশি", "ঊননব্বই", "নব্বই",
         "একানব্বই", "বিরানব্বই", "তিরানব্বই", "চুরানব্বই", "পঁচানব্বই",
         "ছিয়ানব্বই", "সাতানব্বই", "আটানব্বই", "নিরানব্বই"]


def _two_digit_words(n: int) -> str:
    if n == 0:
        return ""
    return _ONES[n]


def number_to_bangla_words(n: int) -> str:
    """Convert a non-negative integer to Bangla words (Indian numbering:
    hundred / thousand / lakh / crore)."""
    if n == 0:
        return "শূন্য"
    parts = []
    crore, n = divmod(n, 10000000)
    lakh, n = divmod(n, 100000)
    thousand, n = divmod(n, 1000)
    hundred, n = divmod(n, 100)
    if crore:
        parts.append(f"{_two_digit_words(crore)} কোটি")
    if lakh:
        parts.append(f"{_two_digit_words(lakh)} লক্ষ")
    if thousand:
        parts.append(f"{_two_digit_words(thousand)} হাজার")
    if hundred:
        parts.append(f"{_ONES[hundred]}শত")
    if n:
        parts.append(_two_digit_words(n))
    return " ".join(parts)


def amount_in_words(taka) -> str:
    """'এগারো হাজার একশত একষট্টি টাকা মাত্র' style string."""
    whole = int(taka)
    words = number_to_bangla_words(whole)
    return f"{words} টাকা মাত্র"


# ---------------------------------------------------------------------------
# Mileage
# ---------------------------------------------------------------------------

TIER1_KM = 199
TIER1_RATE = 15
TIER2_RATE = 12


def compute_mileage(distance_km: float):
    """Returns (amount, formula_string) for a one-way distance, per the
    199km-tiered road mileage rule."""
    distance_km = float(distance_km)
    if distance_km <= TIER1_KM:
        first = distance_km
        second = 0
    else:
        first = TIER1_KM
        second = distance_km - TIER1_KM
    amount = first * TIER1_RATE + second * TIER2_RATE
    if second > 0:
        formula = f"{bn_digits(int(first))}*{bn_digits(TIER1_RATE)}+{bn_digits(_fmt_num(second))}*{bn_digits(TIER2_RATE)}"
    else:
        formula = f"{bn_digits(_fmt_num(first))}*{bn_digits(TIER1_RATE)}"
    return amount, formula


def _fmt_num(x):
    return int(x) if float(x) == int(x) else x


# ---------------------------------------------------------------------------
# Trip leg: one outbound+inspection+return unit (one destination / one memo)
# ---------------------------------------------------------------------------

ACTIVITY_ASSESSMENT = "assessment"
ACTIVITY_INSPECTION = "inspection"

FIXED_INSPECTION_HOURS = "সকাল ৯টা থেকে বিকাল ৫টা পর্যন্ত"


@dataclass
class TripLeg:
    """One assessment/inspection leg of the journey."""
    origin: str                      # প্রস্থান স্টেশন (default HQ)
    destination: str                 # আগমন / গন্তব্য স্টেশন
    tour_mode: str                   # MULTI_DAY or SAME_DAY
    assessment_date: date            # তারিখ (inspection date, always 9-5)
    distance_km: float               # one-way distance in KM
    da_rate: int                     # 875 or 1137 (or custom)
    stp_names: str                   # STP name(s) / address(es), multi-line
    activity_type: str = ACTIVITY_ASSESSMENT  # "assessment" or "inspection"
    depart_start_time: object = None   # datetime.time — যাত্রা শুরুর সময়
    depart_arrival_time: object = None  # datetime.time — গন্তব্যে আগমনের সময়
    return_start_time: object = None    # datetime.time — ফেরার যাত্রা শুরুর সময়
    return_arrival_time: object = None  # datetime.time — HQ-তে আগমনের সময়
    reg_memo_no: str = ""
    reg_memo_date: Optional[date] = None
    rpl_memo_no: str = ""
    rpl_memo_date: Optional[date] = None
    mode_of_travel: str = "সড়ক পথ"
    category_label: str = "ক্যাটাগরি-২ (গ্রেড-৮ থেকে গ্রেড-১০)"

    def activity_word(self) -> str:
        return "অ্যাসেসমেন্ট" if self.activity_type == ACTIVITY_ASSESSMENT else "পরিদর্শন"

    def da_days(self):
        """Returns (depart_days, inspect_days, return_days)."""
        if self.tour_mode == MULTI_DAY:
            return 0.5, 1.0, 0.0
        return 0.0, 1.0, 0.0

    def departure_time_desc(self) -> str:
        phrase = (f"{bn_time(self.depart_start_time)} টায় যাত্রা করে "
                  f"{bn_time(self.depart_arrival_time)} টায় আগমন")
        if self.tour_mode == MULTI_DAY:
            phrase += " এবং রাত্রি যাপন"
        return phrase

    def return_time_desc(self) -> str:
        return (f"{bn_time(self.return_start_time)} টায় যাত্রা করে "
                f"{bn_time(self.return_arrival_time)} টায় আগমন")

    def inspection_time_desc(self) -> str:
        return f"{FIXED_INSPECTION_HOURS} {self.activity_word()} কার্যক্রম পরিবীক্ষণ"

    def rows(self):
        """Build the 3 physical bill rows (outbound, inspection, return)
        as dicts ready for both the xlsx bill and the travel-description
        docx to consume."""
        mileage_amt, mileage_formula = compute_mileage(self.distance_km)
        depart_days, inspect_days, return_days = self.da_days()

        # NSDA's sample bills truncate (floor) half-day DA rather than
        # rounding, e.g. 875 * 0.5 -> 437, not 437.5 or 438.
        depart_da = int(depart_days * self.da_rate)
        inspect_da = int(inspect_days * self.da_rate)
        return_da = int(return_days * self.da_rate)

        if self.tour_mode == MULTI_DAY:
            # two distinct calendar dates: departure day (D), the rest (D+1)
            # `assessment_date` is treated as the inspection date (D+1);
            # departure date is one day earlier.
            from datetime import timedelta
            inspect_date = self.assessment_date
            depart_date = inspect_date - timedelta(days=1)
            return_date = inspect_date
        else:
            depart_date = inspect_date = return_date = self.assessment_date

        remarks = self._remarks_text()
        memo_text = self.memo_column_text()

        row1 = dict(
            origin=self.origin, dest=self.destination, date=depart_date,
            time_desc=self.departure_time_desc(), mode=self.mode_of_travel,
            category=self.category_label,
            distance=self.distance_km, rate_formula=mileage_formula,
            mileage_amount=mileage_amt,
            da_days=depart_days, da_rate=self.da_rate, da_amount=depart_da,
            actual_expense=0, row_total=mileage_amt + depart_da,
            remarks=remarks, memo_no=memo_text,
        )
        row2 = dict(
            origin="", dest=self.destination, date=inspect_date,
            time_desc=self.inspection_time_desc(), mode="",
            category="", distance="", rate_formula="", mileage_amount=0,
            da_days=inspect_days, da_rate=self.da_rate, da_amount=inspect_da,
            actual_expense=0, row_total=inspect_da,
            remarks="", memo_no="",
        )
        row3 = dict(
            origin=self.destination, dest=self.origin, date=return_date,
            time_desc=self.return_time_desc(), mode=self.mode_of_travel,
            category="", distance=self.distance_km,
            rate_formula=mileage_formula, mileage_amount=mileage_amt,
            da_days=return_days, da_rate=self.da_rate, da_amount=return_da,
            actual_expense=0, row_total=mileage_amt + return_da,
            remarks="", memo_no="",
        )
        return [row1, row2, row3]

    def _memo_lines(self):
        """List of 'স্মারক নং- X; তারিখ: Y' strings for REG and/or RPL,
        each shown with its own memo number and date."""
        lines = []
        if self.reg_memo_no:
            d = bn_date(self.reg_memo_date) if self.reg_memo_date else ""
            lines.append(f"স্মারক নং- {self.reg_memo_no}" + (f"; তারিখ: {d}" if d else ""))
        if self.rpl_memo_no:
            d = bn_date(self.rpl_memo_date) if self.rpl_memo_date else ""
            lines.append(f"স্মারক নং- {self.rpl_memo_no}" + (f"; তারিখ: {d}" if d else ""))
        return lines

    def memo_column_text(self) -> str:
        """Both REG and RPL memo numbers + dates, one per line, for the
        travel-description docx's dedicated memo column."""
        return "\n".join(self._memo_lines())

    def _remarks_text(self) -> str:
        memo_part = " এবং ".join(self._memo_lines())
        stp = (self.stp_names or "").strip()
        purpose = f"অনুসারে {self.activity_word()} কার্যক্রম পরিবীক্ষণ"
        if memo_part and stp:
            return f"{memo_part} {purpose}। {stp}"
        elif stp:
            return f"{stp} {purpose}"
        return memo_part

    def totals(self):
        rows = self.rows()
        mileage_total = sum(r["mileage_amount"] for r in rows)
        da_total = sum(r["da_amount"] for r in rows)
        da_days_total = sum(r["da_days"] for r in rows)
        grand_total = mileage_total + da_total
        return dict(mileage_total=mileage_total, da_total=da_total,
                     da_days_total=da_days_total, grand_total=grand_total)


@dataclass
class Bill:
    """A full TA/DA bill, possibly combining several trip legs
    (e.g. a REG assignment and an RPL assignment done back-to-back)."""
    officer_name: str
    designation: str
    department: str = "জাতীয় দক্ষতা উন্নয়ন কর্তৃপক্ষ, আগারগাঁও, ঢাকা"
    district: str = "ঢাকা"
    workplace: str = ("জাতীয় দক্ষতা উন্নয়ন কর্তৃপক্ষ, ১১-১২ তলা, বিনিয়োগ ভবন, "
                       "ই-৬/বি, আগারগাঁও, শের-ই-বাংলা নগর, ঢাকা-১২০৭")
    salary_scale: str = "২২,০০০-৫৩,০৬০/-"
    basic_pay: str = "২৪,২৬০/-"
    nid: str = ""
    legs: list = field(default_factory=list)

    def all_rows(self):
        rows = []
        for leg in self.legs:
            rows.extend(leg.rows())
        return rows

    def totals(self):
        mileage_total = 0
        da_total = 0
        da_days_total = 0
        for leg in self.legs:
            t = leg.totals()
            mileage_total += t["mileage_total"]
            da_total += t["da_total"]
            da_days_total += t["da_days_total"]
        grand_total = mileage_total + da_total
        return dict(mileage_total=mileage_total, da_total=da_total,
                     da_days_total=da_days_total, grand_total=grand_total)
