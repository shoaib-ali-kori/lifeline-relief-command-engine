"""Builds the test files in this folder from the real cases.xlsx.

For two valid cases (51-03, a small one, and 51-25, a medium one) it writes
  valid_<case>.xlsx            the case alone, untouched (must PASS)
  broken_<case>_<what>.xlsx    the same case with ONE thing broken (must FAIL)

Run from the project folder:   python validator/tests/make_broken.py
"""
import os
import sys

from openpyxl import Workbook, load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
from validate import HEADERS  # only for the sheet order / headers


def load_case(cid):
    wb = load_workbook(os.path.join(ROOT, "cases.xlsx"), read_only=True)
    data = {}
    for name in HEADERS:
        rows = [list(r) for r in wb[name].iter_rows(min_row=2, values_only=True) if r[0] == cid]
        data[name] = rows
    return data


def save(path, data, headers=None):
    wb = Workbook()
    wb.remove(wb.active)
    for name, hdr in (headers or HEADERS).items():
        ws = wb.create_sheet(name)
        ws.append(hdr)
        for r in data[name]:
            ws.append(r)
    wb.save(path)


# ---- each mutation changes the data dict in place and breaks one thing ----
def crate_weight(d):      d["crates"][0][3] = 25                      # V2
def crate_id_repeat(d):   d["crates"][1][1] = d["crates"][0][1]       # V3
def road_u_after_v(d):
    r = d["roads"][0]; r[2], r[3] = r[3], r[2]                        # V3
def isolated_location(d):
    cid = d["cases"][0][0]
    d["locations"].append([cid, len(d["locations"]), "J", 0])         # V4 not connected
def wave_overlap(d):
    cid = d["cases"][0][0]
    first = d["waves"][0]
    d["waves"].append([cid, first[1] + 1 if first[1] < 5 else first[1], first[2]])   # V4 same road twice
def pattern_count(d):     d["radio_patterns"][0][3] += 1              # V5
def edit_bound_low(d):    d["cases"][0][9] = 0                        # V5
def tour_repeat(d):       d["tour"][1][2] = d["tour"][2][2]           # V6
def tour_length_wrong(d): d["cases"][0][10] += 1                      # V6
def cover_misses(d):
    d["sensor_cover"].pop(0); d["cases"][0][12] -= 1                  # V6
def safety_planted(d):
    rule = d["safety_rules"][0]
    for lit in rule[2:5]:                                             # make all 3 literals false
        for row in d["safety_planted"]:
            if row[1] == abs(lit):
                row[2] = 0 if lit > 0 else 1
def ration_sum(d):
    for r in d["rations"]:
        if r[3] == 1:
            r[3] = 0; break                                           # V6
def claim_wrong(d):       d["claims"][0][1] += 1                      # V5
def tick_goes_back(d):
    d["incidents"][2][2] = 0                                          # V2 ticks must not decrease
    d["incidents"][1][2] = 5
def window_too_long(d):
    d["windows"][0][3] = d["windows"][0][2] + 600 if d["windows"][0][2] + 600 <= 1440 else 1500   # V2
def drum_proportional(d):
    for r in d["drum_prices"]: r[2] = 3 * r[1]                        # V2
def rare_crates_gone(d):
    for r in d["crates"]: r[2] = 0 if r[2] == 4 else r[2]             # V7 (study 4)
def medicine_tools_gone(d):
    for r in d["crates"]: r[2] = 0 if r[2] in (2, 3) else r[2]        # V7 (study 2)
def log_symbol(d):
    d["radio_log"][0][2] = "a" + d["radio_log"][0][2][1:]             # V2 alphabet
def drop_sheet_header(d): pass                                        # handled below


COMMON = [crate_weight, crate_id_repeat, road_u_after_v, isolated_location, wave_overlap,
          pattern_count, edit_bound_low, tour_repeat, tour_length_wrong, cover_misses,
          safety_planted, ration_sum, tick_goes_back, window_too_long, drum_proportional, log_symbol]
PLAN = {
    "51-03": COMMON + [claim_wrong, rare_crates_gone],
    "51-25": COMMON + [medicine_tools_gone],
}


def main():
    for f in os.listdir(HERE):
        if f.endswith(".xlsx"):
            os.remove(os.path.join(HERE, f))
    for cid, muts in PLAN.items():
        data = load_case(cid)
        save(os.path.join(HERE, f"valid_{cid}.xlsx"), data)
        for m in muts:
            d = load_case(cid)
            m(d)
            save(os.path.join(HERE, f"broken_{cid}_{m.__name__}.xlsx"), d)
        # a wrong header (V1)
        bad = dict(HEADERS)
        bad["crates"] = ["case_id", "crate_id", "cat", "wt", "value", "expiry", "serial"]
        save(os.path.join(HERE, f"broken_{cid}_wrong_header.xlsx"), load_case(cid), bad)
    print("tests written:", len([f for f in os.listdir(HERE) if f.endswith('.xlsx')]))


if __name__ == "__main__":
    main()
