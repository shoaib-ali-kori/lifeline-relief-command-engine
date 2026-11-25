"""Command line entry point of the LIFELINE engine.

    python src/run_campaign.py                       all 50 cases
    python src/run_campaign.py --only 51-03,51-25    chosen cases
    python src/run_campaign.py --tier S,M            chosen tiers
    python src/run_campaign.py --cases other.xlsx    another workbook
    python src/run_campaign.py --cases master_release_v1 --groups 3,7 --per-group 2
                                                     the master dataset (a folder of csv files)
    python src/run_campaign.py --no-memory           faster (no memory numbers)

Writes (inside --out, default results/):
    results.csv            one row per algorithm run (time, memory, check)
    campaign_summary.csv   one row per case with the main decisions
    sample_outputs/        one relief plan (text) per case
"""
import argparse
import csv
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.data_loader import load_cases, iter_cases_csv   # noqa: E402
from src import coordinator as K                # noqa: E402

SUMMARY_FIELDS = [
    "case_id", "tier", "scenario", "story", "status", "checks_failed", "rows",
    "cargo_value", "cargo_weight", "capacity", "greedy_gap_percent",
    "locations", "stages", "reachable_open", "reachable_final", "targets_cut_off",
    "fewest_vs_cheapest_max", "cable_locations_final", "cable_total_open", "cable_total_final",
    "windows", "windows_count", "windows_value", "greedy_value_gap_percent",
    "alarms", "queue_max_backlog", "queue_mean_wait", "queue_mean_wait_urgent",
    "log_symbols", "phrases_found", "edit_distance", "edit_bound",
    "huffman_bits", "fixed_bits", "huffman_saving_percent",
    "matrices", "chain_cost", "chain_left_to_right", "drum_length", "drum_price", "drum_greedy",
    "safety_vars", "safety_rules", "safety_status", "rations_found", "tour_sites", "tour_method",
    "tour_length", "tour_planted", "cover_k", "cover_status", "cover_size", "cover_approx_size",
    "sites", "closest_d2", "checksum_digits", "problems",
]


def keep_old(path, skip_ids):
    """Rows of an older csv whose case_id is not in skip_ids."""
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return [r for r in csv.DictReader(f) if r["case_id"] not in skip_ids]


def main():
    ap = argparse.ArgumentParser(description="LIFELINE relief-command engine")
    ap.add_argument("--cases", default=os.path.join(ROOT, "cases.xlsx"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results"))
    ap.add_argument("--only", default="", help="comma separated case ids")
    ap.add_argument("--tier", default="", help="comma separated tiers, for example S,M")
    ap.add_argument("--groups", default="", help="master dataset only: comma separated group numbers")
    ap.add_argument("--per-group", type=int, default=0,
                    help="master dataset only: at most this many cases per group and tier")
    ap.add_argument("--no-memory", action="store_true")
    ap.add_argument("--no-plans", action="store_true", help="do not write the plan text files")
    ap.add_argument("--append", action="store_true",
                    help="keep the rows of other cases already in results.csv (run in parts)")
    ap.add_argument("--mem-limit", type=float, default=6.0,
                    help="runs slower than this many seconds are not measured for memory")
    args = ap.parse_args()

    only = set(x.strip() for x in args.only.split(",") if x.strip())
    tiers = set(x.strip() for x in args.tier.split(",") if x.strip())

    groups = set(x.strip() for x in args.groups.split(",") if x.strip())
    t0 = time.time()
    os.makedirs(os.path.join(args.out, "sample_outputs"), exist_ok=True)
    if os.path.isdir(args.cases):
        counts = {}

        def select(info):
            if only and info["case_id"] not in only:
                return False
            if tiers and info["tier"] not in tiers:
                return False
            if groups and info["group_no"] not in groups:
                return False
            if args.per_group:
                key = (info["group_no"], info["tier"])
                counts[key] = counts.get(key, 0) + 1
                if counts[key] > args.per_group:
                    return False
            return True
        try:
            case_iter = iter_cases_csv(args.cases, select)
        except ValueError as e:
            print("The dataset is rejected:", e)
            sys.exit(2)
    else:
        cases, problems = load_cases(args.cases, only or None)
        if problems:
            print("The workbook is rejected:")
            for p in problems:
                print("  -", p)
            sys.exit(2)
        if tiers:
            cases = [c for c in cases if c["tier"] in tiers]
        print("loaded %d cases in %.1f s" % (len(cases), time.time() - t0))
        case_iter = iter(cases)

    run = K.Run(memory=not args.no_memory, mem_limit=args.mem_limit)
    summaries = []
    for c in case_iter:
        t1 = time.time()
        summ, plan = K.run_case(run, c)
        summaries.append(summ)
        if not args.no_plans:
            with open(os.path.join(args.out, "sample_outputs", "plan_%s.txt" % c["case_id"]), "w") as f:
                f.write(plan)
        print("%s  %-13s %6.1f s  %s" % (c["case_id"], summ["status"], time.time() - t1,
                                        "" if summ["status"] == "ok" else "<-- look at this"), flush=True)

    rows_out = list(run.rows)
    summ_out = list(summaries)
    if args.append:
        done = set(s["case_id"] for s in summaries)
        rows_out = keep_old(os.path.join(args.out, "results.csv"), done) + rows_out
        summ_out = keep_old(os.path.join(args.out, "campaign_summary.csv"), done) + summ_out
        rows_out.sort(key=lambda r: r["case_id"])
        summ_out.sort(key=lambda r: r["case_id"])
    with open(os.path.join(args.out, "results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=K.ROW_FIELDS)
        w.writeheader()
        w.writerows(rows_out)
    with open(os.path.join(args.out, "campaign_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SUMMARY_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(summ_out)

    ok = sum(1 for s in summaries if s["status"] == "ok")
    print("\n%d of %d cases ok, %d rows written, total %.1f s"
          % (ok, len(summaries), len(run.rows), time.time() - t0))
    sys.exit(0 if ok == len(summaries) else 1)


if __name__ == "__main__":
    main()
