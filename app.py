# -*- coding: utf-8 -*-
"""tada-bill-prep — NSDA TA/DA bill preparation web app.

Run:
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000
"""

import io
import os
import zipfile
from datetime import datetime, date, time

from flask import Flask, render_template, request, send_file

from billing import Bill, TripLeg, MULTI_DAY, SAME_DAY, ACTIVITY_ASSESSMENT, ACTIVITY_INSPECTION
from generators.xlsx_bill import build_bill_xlsx
from generators.docx_travel import build_travel_description_docx
from generators.docx_forward import build_forwarding_letter_docx
from generators.docx_backpage import build_back_page_docx

app = Flask(__name__)

DEFAULT_OFFICER = dict(
    officer_name="মোঃ রোকন ইরফান",
    designation="সহকারী পরিচালক (পরিকল্পনা ও গবেষণা)",
    department="জাতীয় দক্ষতা উন্নয়ন কর্তৃপক্ষ, আগারগাঁও, ঢাকা",
    district="ঢাকা",
    workplace=("জাতীয় দক্ষতা উন্নয়ন কর্তৃপক্ষ, ১১-১২ তলা, বিনিয়োগ ভবন, "
               "ই-৬/বি, আগারগাঁও, শের-ই-বাংলা নগর, ঢাকা-১২০৭"),
    salary_scale="২২,০০০-৫৩,০৬০/-",
    basic_pay="২৪,২৬০/-",
    nid="",
    origin="শের-ই-বাংলানগর, ঢাকা",
)


def _parse_date(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def _parse_time(s):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%H:%M").time()
    except ValueError:
        return None


def _get_list(form, key):
    return form.getlist(key)


def _build_bill_from_form(form):
    officer_name = form.get("officer_name") or DEFAULT_OFFICER["officer_name"]
    designation = form.get("designation") or DEFAULT_OFFICER["designation"]
    department = form.get("department") or DEFAULT_OFFICER["department"]
    district = form.get("district") or DEFAULT_OFFICER["district"]
    workplace = form.get("workplace") or DEFAULT_OFFICER["workplace"]
    salary_scale = form.get("salary_scale") or DEFAULT_OFFICER["salary_scale"]
    basic_pay = form.get("basic_pay") or DEFAULT_OFFICER["basic_pay"]
    nid = form.get("nid") or DEFAULT_OFFICER["nid"]

    origins = _get_list(form, "origin[]")
    destinations = _get_list(form, "destination[]")
    tour_modes = _get_list(form, "tour_mode[]")
    activity_types = _get_list(form, "activity_type[]")
    assessment_dates = _get_list(form, "assessment_date[]")
    distances = _get_list(form, "distance_km[]")
    da_rates = _get_list(form, "da_rate[]")
    stp_names_list = _get_list(form, "stp_names[]")
    depart_start_times = _get_list(form, "depart_start_time[]")
    depart_arrival_times = _get_list(form, "depart_arrival_time[]")
    return_start_times = _get_list(form, "return_start_time[]")
    return_arrival_times = _get_list(form, "return_arrival_time[]")
    reg_memo_nos = _get_list(form, "reg_memo_no[]")
    reg_memo_dates = _get_list(form, "reg_memo_date[]")
    rpl_memo_nos = _get_list(form, "rpl_memo_no[]")
    rpl_memo_dates = _get_list(form, "rpl_memo_date[]")

    n = len(destinations)
    legs = []
    for i in range(n):
        if not destinations[i].strip():
            continue
        leg = TripLeg(
            origin=(origins[i].strip() if i < len(origins) and origins[i].strip()
                    else DEFAULT_OFFICER["origin"]),
            destination=destinations[i].strip(),
            tour_mode=(tour_modes[i] if i < len(tour_modes) and tour_modes[i] in
                       (MULTI_DAY, SAME_DAY) else MULTI_DAY),
            activity_type=(activity_types[i] if i < len(activity_types) and
                           activity_types[i] in (ACTIVITY_ASSESSMENT, ACTIVITY_INSPECTION)
                           else ACTIVITY_ASSESSMENT),
            assessment_date=_parse_date(assessment_dates[i]) if i < len(assessment_dates) else None,
            distance_km=float(distances[i]) if i < len(distances) and distances[i] else 0,
            da_rate=int(float(da_rates[i])) if i < len(da_rates) and da_rates[i] else 875,
            stp_names=stp_names_list[i] if i < len(stp_names_list) else "",
            depart_start_time=_parse_time(depart_start_times[i]) if i < len(depart_start_times) else None,
            depart_arrival_time=_parse_time(depart_arrival_times[i]) if i < len(depart_arrival_times) else None,
            return_start_time=_parse_time(return_start_times[i]) if i < len(return_start_times) else None,
            return_arrival_time=_parse_time(return_arrival_times[i]) if i < len(return_arrival_times) else None,
            reg_memo_no=reg_memo_nos[i] if i < len(reg_memo_nos) else "",
            reg_memo_date=_parse_date(reg_memo_dates[i]) if i < len(reg_memo_dates) else None,
            rpl_memo_no=rpl_memo_nos[i] if i < len(rpl_memo_nos) else "",
            rpl_memo_date=_parse_date(rpl_memo_dates[i]) if i < len(rpl_memo_dates) else None,
        )
        legs.append(leg)

    bill = Bill(
        officer_name=officer_name, designation=designation, department=department,
        district=district, workplace=workplace, salary_scale=salary_scale,
        basic_pay=basic_pay, nid=nid, legs=legs,
    )
    return bill


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", defaults=DEFAULT_OFFICER, today=date.today().isoformat())


@app.route("/generate", methods=["POST"])
def generate():
    bill = _build_bill_from_form(request.form)
    if not bill.legs:
        return "অন্তত একটি গন্তব্য (destination) সহ তথ্য দিন।", 400

    wanted = request.form.getlist("documents[]") or ["bill", "travel", "backpage", "forward"]
    file_prefix = (bill.legs[0].destination or "bill").replace(" ", "_").replace(",", "")
    letter_date = _parse_date(request.form.get("letter_date")) or date.today()

    tmp_dir = f"/tmp/tada_bill_{os.getpid()}_{datetime.now().strftime('%H%M%S%f')}"
    os.makedirs(tmp_dir, exist_ok=True)
    generated_files = []

    try:
        if "bill" in wanted:
            path = os.path.join(tmp_dir, f"{file_prefix}_bill.xlsx")
            build_bill_xlsx(bill, path)
            generated_files.append(path)

        if "travel" in wanted:
            path = os.path.join(tmp_dir, f"{file_prefix}_travel_description.docx")
            build_travel_description_docx(bill, path)
            generated_files.append(path)

        if "backpage" in wanted:
            path = os.path.join(tmp_dir, f"{file_prefix}_back_page.docx")
            build_back_page_docx(bill, path, officer_nid=bill.nid)
            generated_files.append(path)

        if "forward" in wanted:
            path = os.path.join(tmp_dir, f"{file_prefix}_forwarding_letter.docx")
            build_forwarding_letter_docx(bill, letter_date, path)
            generated_files.append(path)

        if not generated_files:
            return "কোনো ডকুমেন্ট নির্বাচন করা হয়নি।", 400

        if len(generated_files) == 1:
            return send_file(generated_files[0], as_attachment=True,
                              download_name=os.path.basename(generated_files[0]))

        mem_zip = io.BytesIO()
        with zipfile.ZipFile(mem_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in generated_files:
                zf.write(f, arcname=os.path.basename(f))
        mem_zip.seek(0)
        return send_file(mem_zip, as_attachment=True,
                          download_name=f"{file_prefix}_tada_bill.zip",
                          mimetype="application/zip")
    finally:
        for f in generated_files:
            try:
                os.remove(f)
            except OSError:
                pass
        try:
            os.rmdir(tmp_dir)
        except OSError:
            pass


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
