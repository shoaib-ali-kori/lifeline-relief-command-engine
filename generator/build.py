"""Writes cases.xlsx (50 cases, 20 sheets) from the group seed.

One command, from the folder that holds generator/ and validator/:

    python generator/build.py

Needs: python 3.9+, openpyxl, numpy.
"""
import os
import sys

from openpyxl import Workbook

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import claims
from common import GROUP_SEED, case_id, scenario_of, tier_of
from crates import build_crates
from network import build_network
from radio import build_radio
from schedule import build_incidents, build_windows
from small_modules import (build_drum, build_pipeline, build_rations,
                           build_safety, build_sensors)
from tour import build_tour

HEADERS = {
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


def build_all():
    rows = {name: [] for name in HEADERS}
    for k in range(50):
        cid = case_id(k)
        crates, capacity = build_crates(k)
        net = build_network(k)
        parts, patterns, (rep_a, rep_b), edit_bound = build_radio(k)
        windows = build_windows(k)
        alarms = build_incidents(k)
        sites, tour, tour_len = build_tour(k)
        dims = build_pipeline(k)
        prices = build_drum(k)
        n_sensors, s_edges, cover = build_sensors(k)
        n_vars, rules, planted = build_safety(k)
        ration_vals, ration_flags, ration_target = build_rations(k)

        t = net["targets"]
        rows["cases"].append([cid, GROUP_SEED, k, tier_of(k), scenario_of(k), capacity,
                              t[0], t[1], t[2], edit_bound, tour_len, n_sensors,
                              len(cover), n_vars, ration_target])
        rows["crates"] += [[cid, *r] for r in crates]
        rows["locations"] += [[cid, i, net["types"][i], net["penalty"][i]] for i in range(net["V"])]
        rows["roads"] += [[cid, no, u, v, m, c] for no, (u, v, m, c) in enumerate(net["roads"])]
        for w in sorted(net["waves"]):
            rows["waves"] += [[cid, w, r] for r in sorted(net["waves"][w])]
        rows["radio_log"] += [[cid, i + 1, text] for i, text in enumerate(parts)]
        rows["radio_patterns"] += [[cid, i, p, c] for (i, p, c) in patterns]
        rows["radio_reports"].append([cid, rep_a, rep_b])
        rows["windows"] += [[cid, *r] for r in windows]
        rows["incidents"] += [[cid, *r] for r in alarms]
        rows["sites"] += [[cid, i, x, y] for i, (x, y) in enumerate(sites)]
        rows["tour"] += [[cid, step, s] for step, s in enumerate(tour)]
        rows["pipeline_dims"] += [[cid, i, d] for i, d in enumerate(dims)]
        rows["drum_prices"] += [[cid, j, p] for j, p in enumerate(prices, 1)]
        rows["sensor_edges"] += [[cid, u, v] for u, v in s_edges]
        rows["sensor_cover"] += [[cid, c] for c in cover]
        rows["safety_rules"] += [[cid, i + 1, *r] for i, r in enumerate(rules)]
        rows["safety_planted"] += [[cid, j + 1, v] for j, v in enumerate(planted)]
        rows["rations"] += [[cid, i, v, f] for i, (v, f) in enumerate(zip(ration_vals, ration_flags))]

        if tier_of(k) == "S":
            wc, wv = claims.best_windows(windows)
            rows["claims"].append([cid, claims.best_cargo(crates, capacity), wc, wv,
                                   claims.best_drum(prices), claims.shortest_tour(sites),
                                   claims.smallest_cover(n_sensors, s_edges)])
        print("built", cid, flush=True)
    return rows


def write(path, rows):
    wb = Workbook()
    wb.remove(wb.active)
    for name, header in HEADERS.items():
        ws = wb.create_sheet(name)
        ws.append(header)
        for r in rows[name]:
            ws.append(r)
    wb.save(path)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(os.path.dirname(here), "cases.xlsx")
    write(out, build_all())
    print("wrote", out)
