"""Reads cases.xlsx and turns every case into one plain dictionary.

The sheets are joined by case_id. The loader does as little as possible:
it groups rows and keeps the numbers as they are. Checking the data is the
job of validation_layer.py, so a broken file should come here without
crashing and be rejected there.
"""
import csv
import os

import openpyxl

# the 20 sheets and their headers, in the order of the brief (Section 3)
SHEETS = {
    "cases": ["case_id", "group_seed", "case_no", "tier", "scenario", "capacity",
              "target_0", "target_1", "target_2", "edit_bound", "tour_length",
              "sensor_nodes", "sensor_k", "safety_vars", "rations_target"],
    "crates": ["case_id", "crate_id", "cat", "weight", "value", "expiry", "serial"],
    "locations": ["case_id", "loc_id", "type", "penalty"],
    "roads": ["case_id", "road_no", "u", "v", "minutes", "cable"],
    "waves": ["case_id", "wave_no", "road_no"],
    "radio_log": ["case_id", "part", "text"],
    "radio_patterns": ["case_id", "pattern_no", "pattern", "count"],
    "radio_reports": ["case_id", "report_a", "report_b"],
    "windows": ["case_id", "window_id", "start", "finish", "value"],
    "incidents": ["case_id", "alarm_id", "tick", "priority"],
    "sites": ["case_id", "site_no", "x", "y"],
    "tour": ["case_id", "step", "site_no"],
    "pipeline_dims": ["case_id", "idx", "dim"],
    "drum_prices": ["case_id", "length", "price"],
    "sensor_edges": ["case_id", "u", "v"],
    "sensor_cover": ["case_id", "node"],
    "safety_rules": ["case_id", "rule_no", "lit_1", "lit_2", "lit_3"],
    "safety_planted": ["case_id", "switch", "value"],
    "rations": ["case_id", "item", "value", "planted"],
    "claims": ["case_id", "cargo_opt", "window_count_opt", "window_value_opt",
               "drum_opt", "tour_opt", "cover_min"],
}


def check_workbook_layout(wb):
    """Returns a list of problems with the sheet names and headers."""
    problems = []
    names = [ws.title for ws in wb.worksheets]
    wanted = list(SHEETS.keys())
    if names != wanted:
        problems.append("sheets are %s, expected %s" % (names, wanted))
    for ws in wb.worksheets:
        if ws.title not in SHEETS:
            continue
        first = next(ws.iter_rows(values_only=True), None)
        header = [] if first is None else [c for c in first if c is not None]
        if header != SHEETS[ws.title]:
            problems.append("sheet %s has header %s, expected %s"
                            % (ws.title, header, SHEETS[ws.title]))
    return problems


def read_rows(wb, name):
    """All data rows of one sheet (header skipped, empty rows skipped)."""
    ws = wb[name]
    it = ws.iter_rows(values_only=True)
    next(it, None)
    width = len(SHEETS[name])
    rows = []
    for r in it:
        if r is None or r[0] is None:
            continue
        rows.append(tuple(r[:width]))
    return rows


def group(rows):
    """case_id -> list of the other columns."""
    out = {}
    for r in rows:
        out.setdefault(r[0], []).append(r[1:])
    return out


def sort_by_first(rows):
    # the rows should come sorted already; sort again so one wrong order
    # does not hide in the data. If the values cannot be compared (a text
    # cell where a number should be) we keep the order and let the
    # validation layer complain.
    try:
        return sorted(rows, key=lambda r: r[0])
    except TypeError:
        return list(rows)


def build_case(cid, t):
    """One case dictionary from the rows of every table.
    t[name] is a list of rows WITHOUT the case_id column."""
    fields = t["cases"][0]
    c = {"case_id": cid}
    for name, val in zip(SHEETS["cases"][1:], fields):
        c[name] = val
    c["targets"] = [c["target_0"], c["target_1"], c["target_2"]]
    # the master dataset has the group number as an extra column
    c["group_no"] = fields[len(SHEETS["cases"]) - 1] if len(fields) >= len(SHEETS["cases"]) else None

    c["crates"] = sort_by_first(t["crates"])
    c["locations"] = sort_by_first(t["locations"])
    c["roads"] = sort_by_first(t["roads"])

    waves = {}
    for wave_no, road_no in t["waves"]:
        waves.setdefault(wave_no, []).append(road_no)
    c["waves"] = waves

    parts = sort_by_first(t["radio_log"])
    c["log_parts"] = parts
    c["log"] = "".join(str(p[1]) for p in parts)
    c["patterns"] = sort_by_first(t["radio_patterns"])
    rep = t["radio_reports"][0] if t["radio_reports"] else ("", "")
    c["report_a"], c["report_b"] = rep[0], rep[1]

    c["windows"] = sort_by_first(t["windows"])
    c["incidents"] = sort_by_first(t["incidents"])
    c["sites"] = sort_by_first(t["sites"])
    c["tour"] = sort_by_first(t["tour"])
    c["dims"] = sort_by_first(t["pipeline_dims"])
    c["drum"] = sort_by_first(t["drum_prices"])
    c["sensor_edges"] = list(t["sensor_edges"])
    c["cover"] = [r[0] for r in t["sensor_cover"]]
    c["rules"] = sort_by_first(t["safety_rules"])
    c["planted_switches"] = sort_by_first(t["safety_planted"])
    c["rations"] = sort_by_first(t["rations"])
    cl = t["claims"]
    c["claims"] = None if not cl else dict(zip(SHEETS["claims"][1:], cl[0]))
    return c


def load_cases(path, only=None):
    """Returns (cases, problems) for an .xlsx workbook.

    cases    list of case dictionaries (in case_id order)
    problems list of workbook-level problems (wrong sheets or headers).
             If this is not empty, cases is empty.
    only     optional set or list of case_ids to load
    """
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    problems = check_workbook_layout(wb)
    if problems:
        wb.close()
        return [], problems

    g = {name: group(read_rows(wb, name)) for name in SHEETS}
    wb.close()

    cases = []
    for cid in sorted(g["cases"]):
        if only and cid not in only:
            continue
        t = {name: g[name].get(cid, []) for name in SHEETS}
        cases.append(build_case(cid, t))
    return cases, []


# ------------------------------------------------- master dataset (csv folder)

# columns that stay text; every other column is an integer
TEXT_COLUMNS = {
    "cases": {0, 3},          # case_id, tier
    "locations": {2},         # type
    "radio_log": {2},         # text
    "radio_patterns": {2},    # pattern
    "radio_reports": {1, 2},  # report_a, report_b
}
EXTRA_COLUMNS = ["group_no", "orig_case_id"]


def check_csv_layout(folder):
    """Problems with the csv files of a master dataset folder."""
    problems = []
    for name, cols in SHEETS.items():
        path = os.path.join(folder, name + ".csv")
        if not os.path.exists(path):
            problems.append("missing file %s.csv" % name)
            continue
        with open(path, newline="", encoding="utf-8") as f:
            head = next(csv.reader(f), [])
        if head[:len(cols)] != cols or head[len(cols):] not in ([], EXTRA_COLUMNS):
            problems.append("%s.csv has header %s, expected %s (and maybe %s)"
                            % (name, head, cols, EXTRA_COLUMNS))
    return problems


def typed_row(name, row):
    """Cut the extra columns and turn the numbers into integers. If a cell
    is not a number it stays text, and the validation layer complains."""
    width = len(SHEETS[name]) + (2 if name == "cases" else 0)
    text = TEXT_COLUMNS.get(name, ())
    out = []
    for i, v in enumerate(row[:width]):
        if i in text:
            out.append(v)
        else:
            try:
                out.append(int(v))
            except ValueError:
                out.append(v)
    return tuple(out)


class TableStream:
    """Reads one csv table case by case. The master files keep the rows of
    a case together and in the same order as cases.csv, so one pass over
    each file is enough and only one case is in memory at a time."""

    def __init__(self, folder, name):
        self.name = name
        self.f = open(os.path.join(folder, name + ".csv"), newline="", encoding="utf-8")
        self.reader = csv.reader(self.f)
        next(self.reader, None)
        self.pending = next(self.reader, None)

    def take(self, case_id, keep=True):
        rows = []
        while self.pending is not None and self.pending[0] == case_id:
            if keep:
                rows.append(typed_row(self.name, self.pending)[1:])
            self.pending = next(self.reader, None)
        return rows

    def close(self):
        self.f.close()


def iter_cases_csv(folder, select=None):
    """Yields case dictionaries from a master dataset folder, one at a time.
    select(case_row_dict) -> True/False decides which cases are built; the
    others are skipped quickly. Raises ValueError if the layout is wrong."""
    problems = check_csv_layout(folder)
    if problems:
        raise ValueError("; ".join(problems))
    streams = {name: TableStream(folder, name) for name in SHEETS}
    try:
        cases_f = open(os.path.join(folder, "cases.csv"), newline="", encoding="utf-8")
        reader = csv.reader(cases_f)
        head = next(reader)
        for row in reader:
            cid = row[0]
            info = dict(zip(head, row))
            keep = select is None or select(info)
            t = {}
            for name in SHEETS:
                if name == "cases":
                    t[name] = [typed_row("cases", row)[1:]] if keep else []
                else:
                    t[name] = streams[name].take(cid, keep)
            if keep:
                yield build_case(cid, t)
        cases_f.close()
    finally:
        for s in streams.values():
            s.close()
