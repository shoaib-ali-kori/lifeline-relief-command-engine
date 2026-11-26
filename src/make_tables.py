"""Builds results/comparison_tables.md from the csv files in results/."""
import csv
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")


def read(name):
    with open(os.path.join(RES, name), newline="") as f:
        return list(csv.DictReader(f))


def num(x):
    return float(x) if x not in ("", None) else None


def md(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def table_primary_vs_baseline(rows):
    primary = {}
    for r in rows:
        if r["role"] == "primary":
            primary.setdefault(r["module"], r["algorithm"])
    by = {}
    for r in rows:
        if r["time_ms"] == "":
            continue
        by[(r["case_id"], r["module"], r["algorithm"])] = num(r["time_ms"])
    algos = []
    for r in rows:
        if r["role"] == "baseline" and (r["module"], r["algorithm"]) not in algos:
            algos.append((r["module"], r["algorithm"]))
    # some modules have two or three primary algorithms (one per decision)
    override = {("E", "edit distance two rows"): "edit distance DP + script",
                ("E", "hirschberg script"): "edit distance DP + script",
                ("I", "schoolbook"): "karatsuba"}
    skip = {("G", "chain left to right"), ("G", "drum greedy")}      # trivial cost, compared on quality
    out = []
    for mod, algo in algos:
        if (mod, algo) in skip:
            continue
        p = override.get((mod, algo), primary.get(mod))
        ratios = []
        for (cid, m, a), t in list(by.items()):
            if m == mod and a == algo:
                tp = by.get((cid, mod, p))
                if tp and t is not None and tp > 0:
                    ratios.append(t / tp)
        if not ratios:
            continue
        out.append([mod, p, algo, len(ratios), "%.2f" % st.median(ratios), "%.2f" % max(ratios)])
    return md(["Module", "Primary", "Baseline", "cases", "median time baseline / primary",
               "largest ratio"], out)


def table_by_story(summ):
    names = {"1": "Delta Flood", "2": "Mountain Earthquake", "3": "Coastal Cyclone",
             "4": "Urban Flash Flood", "5": "Landslide Corridor", "6": "Outbreak Camp"}
    out = []
    for sc in "123456":
        ss = [s for s in summ if s["scenario"] == sc]

        def mean(key, fn=None):
            v = []
            for s in ss:
                x = num(s.get(key))
                if x is not None:
                    v.append(fn(s, x) if fn else x)
            return "%.1f" % (sum(v) / len(v)) if v else "-"
        out.append([sc + " " + names[sc], len(ss),
                    mean("greedy_gap_percent"),
                    mean("reachable_final", lambda s, x: 100.0 * x / num(s["locations"])),
                    mean("queue_max_backlog", lambda s, x: 100.0 * x / num(s["alarms"])),
                    mean("huffman_saving_percent"),
                    mean("greedy_value_gap_percent"),
                    mean("cover_approx_size", lambda s, x: x / num(s["cover_k"]))])
    return md(["Case study", "cases", "knapsack greedy gap (%)", "places reachable after last wave (%)",
               "longest queue (% of alarms)", "Huffman saving (%)", "window greedy-by-value gap (%)",
               "2-approx cover / k"], out)


def table_experiments(exp):
    def get(e, algo, x):
        for r in exp:
            if r["exp"] == e and r["algorithm"] == algo and float(r["x"]) == x:
                return r
        return None

    def ratio(e, slow, fast, x):
        a, b = get(e, slow, x), get(e, fast, x)
        if a and b and num(a["time_ms"]) and num(b["time_ms"]):
            return "%.1f" % (num(a["time_ms"]) / num(b["time_ms"]))
        return "-"
    rows = [
        ["A1", "greedy vs DP table: DP is slower by", "n = 3200", ratio("A1", "knapsack DP (table)", "greedy by value per kg", 3200)],
        ["A1", "DP table vs value-only DP: time", "n = 3200", ratio("A1", "knapsack DP (table)", "knapsack DP (value only)", 3200)],
        ["B1", "array Dijkstra / heap Dijkstra", "V = 8000", ratio("B1", "dijkstra array", "dijkstra heap", 8000)],
        ["B1", "Bellman-Ford / heap Dijkstra", "V = 8000", ratio("B1", "bellman-ford", "dijkstra heap", 8000)],
        ["B4", "array Dijkstra / heap Dijkstra (dense)", "V = 600", ratio("B4", "dijkstra array", "dijkstra heap", 600)],
        ["C2", "O(n^2) DP / DP with binary search", "n = 4000", ratio("C2", "DP O(n^2)", "DP (binary search)", 4000) if get("C2", "DP (binary search)", 4000) else
         ratio_c(exp)],
        ["D2", "linear scan / heap", "m = 20000", ratio("D2", "linear scan", "binary heap", 20000)],
        ["D2", "heap / bucket queue", "m = 80000", ratio("D2", "binary heap", "bucket queue", 80000)],
        ["E2", "naive / KMP (near-miss log)", "n = 100000", ratio("E2", "naive (near-miss log)", "kmp (near-miss log)", 100000)],
        ["E1", "naive / KMP (random log)", "n = 100000", ratio("E1", "naive (random log)", "kmp (random log)", 100000)],
        ["E3", "Hirschberg / edit table (time)", "length 1000", ratio("E3", "hirschberg script", "edit table + script", 1000)],
        ["F1", "Prim heap / Kruskal (sparse)", "V = 32000", ratio("F1", "prim + heap", "kruskal", 32000)],
        ["F2", "Kruskal / array Prim (dense)", "V = 1200", ratio("F2", "kruskal", "prim + array", 1200)],
        ["G5", "plain recursion / DP", "n = 11", ratio("G5", "chain plain recursion", "matrix chain DP", 11)],
        ["G3", "drum DP / drum greedy", "L = 1786", ratio("G3", "drum DP", "drum greedy", 1786)],
        ["H3", "brute force / DPLL (no solution)", "20 switches", ratio("H3", "brute force (no solution)", "dpll (no solution)", 20)],
        ["H4", "table / bit rows", "T = 100000", ratio("H4", "subset sum table", "subset sum bit rows", 100000)],
        ["H5", "brute force tour / Held-Karp", "10 sites", ratio("H5", "brute force tour", "held-karp", 10)],
        ["I1", "brute force / divide and conquer", "n = 4000", ratio("I1", "closest pair brute force", "closest pair divide and conquer", 4000)],
        ["I2", "schoolbook / Karatsuba", "24000 digits", ratio("I2", "schoolbook", "karatsuba", 24000)],
    ]
    return md(["Experiment", "Ratio of times", "At size", "Ratio (x)"], rows)


def ratio_c(exp):
    a = [r for r in exp if r["exp"] == "C2" and float(r["x"]) == 4000]
    b = [r for r in exp if r["exp"] == "C1" and r["algorithm"] == "DP (binary search)" and float(r["x"]) == 4000]
    if a and b:
        return "%.1f" % (num(a[0]["time_ms"]) / num(b[0]["time_ms"]))
    return "-"


def table_memory(exp):
    rows = []
    for r in exp:
        if r["peak_kb"] != "" and ((r["exp"] == "A1" and float(r["x"]) == 3200) or
                                   (r["exp"] == "E3" and float(r["x"]) == 1000) or
                                   (r["exp"] == "H4" and float(r["x"]) == 100000)):
            rows.append([r["exp"], r["algorithm"], r["x"], "%.2f" % (num(r["peak_kb"]) / 1024.0)])
    return md(["Experiment", "Algorithm", "Size", "Peak extra memory (MB)"], rows)


def table_spoilage():
    rows = [[r["case_id"], r["value_hour_0"], r["value_hour_100"], r["value_hour_300"],
             r["kept_percent_hour_100"], r["kept_percent_hour_300"]] for r in read("spoilage.csv")]
    return md(["Case (Outbreak Camp)", "best value, leave at hour 0", "hour 100", "hour 300",
               "kept at hour 100 (%)", "kept at hour 300 (%)"], rows)


def main():
    rows = read("results.csv")
    summ = read("campaign_summary.csv")
    exp = read("experiments.csv")
    parts = ["# Comparison tables", "",
             "Made by `python src/make_tables.py` from `results.csv`, `campaign_summary.csv`, "
             "`experiments.csv` and `spoilage.csv`. Times are milliseconds on the machine that produced "
             "the results.", "",
             "## 1. Primary algorithm against each baseline, on the 50 cases", "",
             "Each ratio is baseline time / primary time on the same case. Above 1 the primary is faster; below 1 the baseline is faster (greedy, Prim and the 2-approximation are quicker but not always as good, see the quality columns in section 2 and `campaign_summary.csv`). Module G: the left-to-right and greedy baselines cost almost nothing, so they are compared on quality only.", "",
             table_primary_vs_baseline(rows), "",
             "## 2. The 50 cases grouped by case study", "", table_by_story(summ), "",
             "## 3. Scaling experiments, ratio at the largest size", "", table_experiments(exp), "",
             "## 4. Memory", "", table_memory(exp), "",
             "## 5. Spoilage (module A with a later leaving hour)", "",
             "A crate is dropped if its expiry hour is before the leaving hour. The DP then picks the best "
             "load from the crates that are left.", "", table_spoilage(), ""]
    with open(os.path.join(RES, "comparison_tables.md"), "w") as f:
        f.write("\n".join(parts))
    print("written")


if __name__ == "__main__":
    main()
