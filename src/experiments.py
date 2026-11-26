"""Scaling experiments: time and memory against input size.

    python src/experiments.py                 all problems (A to I) and the spoilage table
    python src/experiments.py --only A,B,E    some problems
    python src/experiments.py --quick         smaller sizes (a few minutes)

Writes results/experiments.csv, results/scaling_slopes.csv and the plots in
results/plots/. Every plot has labelled axes with units, a legend and a
caption written under the figure.
"""
import argparse
import csv
import math
import os
import random
import sys
import textwrap
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.setrecursionlimit(10000)

from src import synth as S                       # noqa: E402
from src.measure import measure                  # noqa: E402
from src.modules import a_inventory as A         # noqa: E402
from src.modules import b_routing as B           # noqa: E402
from src.modules import c_scheduling as C        # noqa: E402
from src.modules import d_queue as D             # noqa: E402
from src.modules import e_radio as E             # noqa: E402
from src.modules import f_network as F           # noqa: E402
from src.modules import g_chains as G            # noqa: E402
from src.modules import h_hard as H              # noqa: E402
from src.modules import i_geometry as I          # noqa: E402

FIELDS = ["exp", "problem", "algorithm", "x_name", "x", "time_ms", "peak_kb", "extra"]
ROWS = []


def add(exp, problem, algo, x_name, x, ms, kb="", extra=""):
    ROWS.append({"exp": exp, "problem": problem, "algorithm": algo, "x_name": x_name, "x": x,
                 "time_ms": "" if ms is None else round(ms, 4),
                 "peak_kb": "" if kb is None or kb == "" else round(kb, 1), "extra": extra})
    print("  %-5s %-34s %s=%-8s %10s ms %s" % (exp, algo, x_name, x,
          "" if ms is None else round(ms, 2), extra), flush=True)


def timeit(exp, problem, algo, x_name, x, fn, *args, memory=False, mem_limit=30.0, extra=""):
    res, ms, kb = measure(fn, *args, memory=memory, mem_limit=mem_limit)
    add(exp, problem, algo, x_name, x, ms, kb, extra)
    return res


def sizes(full, quick):
    return quick if QUICK else full


QUICK = False


# ------------------------------------------------------------------ A
def exp_A():
    for n in sizes([200, 400, 800, 1600, 3200], [200, 400, 800]):
        w, v = S.crates(n, seed=n)
        W = int(0.4 * sum(w))
        timeit("A1", "A", "knapsack DP (table)", "n crates", n, A.knapsack_dp, w, v, W, memory=True,
               extra="W=%d" % W)
        timeit("A1", "A", "knapsack DP (value only)", "n crates", n, A.knapsack_value_only, w, v, W,
               memory=True, extra="W=%d" % W)
        timeit("A1", "A", "greedy by value per kg", "n crates", n, A.greedy_by_ratio, w, v, W, extra="W=%d" % W)
    w, v = S.crates(1000, seed=7)
    for W in sizes([1250, 2500, 5000, 10000, 20000], [1250, 2500, 5000]):
        timeit("A2", "A", "knapsack DP (table)", "capacity W (kg)", W, A.knapsack_dp, w, v, W, extra="n=1000")
    for n in sizes([12, 14, 16, 18, 20], [12, 14, 16]):
        w, v = S.crates(n, seed=100 + n)
        timeit("A5", "A", "brute force", "n crates", n, A.brute_force, w, v, int(0.4 * sum(w)))


# ------------------------------------------------------------------ B
def exp_B():
    for V in sizes([500, 1000, 2000, 4000, 8000], [500, 1000, 2000]):
        roads, pen, src = S.graph(V, int(2.5 * V), seed=V)
        adj = B.build_adjacency(V, roads, pen)
        timeit("B1", "B", "dijkstra heap", "V places", V, B.dijkstra_heap, adj, src, extra="E=%d" % len(roads))
        timeit("B1", "B", "dijkstra array", "V places", V, B.dijkstra_array, adj, src)
        timeit("B1", "B", "bellman-ford", "V places", V, B.bellman_ford, adj, src)
    for V in sizes([200, 400, 600], [200, 400]):
        roads, pen, src = S.graph(V, V * V // 4, seed=V)
        adj = B.build_adjacency(V, roads, pen)
        timeit("B4", "B", "dijkstra heap", "V places (dense)", V, B.dijkstra_heap, adj, src, extra="E=%d" % len(roads))
        timeit("B4", "B", "dijkstra array", "V places (dense)", V, B.dijkstra_array, adj, src)
    for V in [20, 50, 100, 200, 300]:
        roads, pen, src = S.graph(V, int(2.5 * V), seed=V)
        adj = B.build_adjacency(V, roads, pen)
        timeit("B2", "B", "dijkstra heap", "V places", V, B.dijkstra_heap, adj, src)
        timeit("B2", "B", "dijkstra array", "V places", V, B.dijkstra_array, adj, src)


# ------------------------------------------------------------------ C
def exp_C():
    for n in sizes([250, 500, 1000, 2000, 4000, 8000, 16000], [250, 500, 1000, 2000]):
        win = S.windows(n, seed=n)
        timeit("C1", "C", "greedy count", "n windows", n, C.greedy_count, win)
        timeit("C1", "C", "DP (binary search)", "n windows", n, C.dp_value, win, True)
        if n <= 4000:
            timeit("C2", "C", "DP O(n^2)", "n windows", n, C.dp_value, win, False)
    for n in sizes([8, 10, 12, 14, 16, 18, 20], [8, 10, 12, 14]):
        win = S.windows(n, seed=50 + n)
        timeit("C3", "C", "brute force", "n windows", n, C.brute_force, win)


# ------------------------------------------------------------------ D
def exp_D():
    for m in sizes([50, 100, 200, 500, 1000, 2500, 5000, 10000, 20000, 40000, 80000],
                   [100, 500, 2500, 10000]):
        al = S.alarms(m, seed=m)
        timeit("D2", "D", "binary heap", "m alarms", m, D.release_heap, al)
        timeit("D2", "D", "bucket queue", "m alarms", m, D.release_buckets, al)
        if m <= 20000:
            timeit("D2", "D", "linear scan", "m alarms", m, D.release_scan, al)


# ------------------------------------------------------------------ E
def exp_E():
    for n in sizes([5000, 10000, 20000, 50000, 100000], [5000, 20000]):
        rnd = S.random_text(n, seed=n)
        pat = S.random_text(40, seed=99)
        timeit("E1", "E", "kmp (random log)", "log symbols", n, E.kmp_search, rnd, pat)
        timeit("E1", "E", "naive (random log)", "log symbols", n, E.naive_search, rnd, pat)
        nm = S.near_miss_text(n, seed=n)
        pat2 = "A" * 39 + "B"
        timeit("E2", "E", "kmp (near-miss log)", "log symbols", n, E.kmp_search, nm, pat2)
        timeit("E2", "E", "naive (near-miss log)", "log symbols", n, E.naive_search, nm, pat2)
    for n in sizes([100, 200, 400, 800, 1000], [100, 200, 400]):
        a, b = S.edit_pair(n, seed=n)
        timeit("E3", "E", "edit table + script", "report length", n, E.edit_distance, a, b, memory=True)
        timeit("E3", "E", "edit two rows", "report length", n, E.edit_distance_two_rows, a, b, memory=True)
        timeit("E3", "E", "hirschberg script", "report length", n, E.hirschberg, a, b, memory=True)
    for n in [6, 7, 8, 9, 10]:
        a = S.random_text(n, seed=n)          # two different random reports
        b = S.random_text(n, seed=n + 500)
        timeit("E5", "E", "plain recursion", "report length", n, E.edit_recursive, a, b)
        timeit("E5", "E", "edit table + script", "report length", n, E.edit_distance, a, b)


# ------------------------------------------------------------------ F
def exp_F():
    for V in sizes([1000, 2000, 4000, 8000, 16000, 32000], [1000, 4000, 8000]):
        roads, pen, src = S.graph(V, 3 * V, seed=V)
        edges = [(c, rn, u, v) for rn, u, v, m, c in roads]
        timeit("F1", "F", "kruskal", "V places", V, F.kruskal, V, edges, extra="E=%d" % len(edges))
        timeit("F1", "F", "prim + heap", "V places", V, F.prim_heap, V, edges, 0)
    for V in sizes([300, 600, 900, 1200], [300, 600]):
        roads, pen, src = S.graph(V, V * V // 4, seed=V)
        edges = [(c, rn, u, v) for rn, u, v, m, c in roads]
        timeit("F2", "F", "kruskal", "V places (dense)", V, F.kruskal, V, edges, extra="E=%d" % len(edges))
        timeit("F2", "F", "prim + array", "V places (dense)", V, F.prim_array, V, edges, 0)
        timeit("F2", "F", "prim + heap", "V places (dense)", V, F.prim_heap, V, edges, 0)


# ------------------------------------------------------------------ G
def exp_G():
    for n in sizes([25, 50, 100, 200, 300], [25, 50, 100]):
        dims = S.chain(n, seed=n)
        timeit("G1", "G", "matrix chain DP", "n matrices", n, G.matrix_chain_dp, dims)
    for n in [6, 7, 8, 9, 10, 11]:
        dims = S.chain(n, seed=n)
        timeit("G5", "G", "chain plain recursion", "n matrices", n, G.matrix_chain_recursive, dims)
        timeit("G5", "G", "matrix chain DP", "n matrices", n, G.matrix_chain_dp, dims)
    for n in [16, 50, 100, 200, 300]:
        ratios = []
        for seed in range(5):
            dims = S.chain(n, seed=1000 * n + seed)
            ratios.append(G.left_to_right_cost(dims) / G.matrix_chain_dp(dims)[0])
        add("G2", "G", "left-to-right / DP (mean of 5 chains)", "n matrices", n, None, "",
            "ratio=%.2f" % (sum(ratios) / len(ratios)))
    for L in sizes([100, 200, 400, 800, 1600, 1786], [100, 200, 400]):
        pr = S.drum(L, seed=L)
        timeit("G3", "G", "drum DP", "drum length L", L, G.drum_dp, pr, L)
        timeit("G3", "G", "drum greedy", "drum length L", L, G.drum_greedy, pr, L)


# ------------------------------------------------------------------ H
def exp_H():
    reps = 10 if QUICK else 20
    for n in sizes([20, 30, 40, 50], [20, 30]):
        for ratio in (2.5, 4.3, 5.5):
            nodes = []
            t0 = time.perf_counter()
            for r in range(reps):
                rules = S.sat_instance(n, ratio, seed=r * 31 + n)
                _, status, k = H.dpll(n, rules, 2000000)
                nodes.append(k)
            ms = (time.perf_counter() - t0) * 1000.0 / reps
            nodes.sort()
            add("H1", "H", "dpll ratio %.1f" % ratio, "switches", n, ms, "",
                "median_nodes=%d max_nodes=%d" % (nodes[len(nodes) // 2], nodes[-1]))
    for n in sizes([10, 12, 14, 16, 18, 20], [10, 12, 14]):
        rules = S.make_unsat(S.sat_instance(n, 4.3, seed=n))
        timeit("H3", "H", "brute force (no solution)", "switches", n, H.brute_force_sat, n, rules)
        timeit("H3", "H", "dpll (no solution)", "switches", n, H.dpll, n, rules)
    rng = random.Random(5)
    for T in sizes([10000, 20000, 40000, 70000, 100000], [10000, 40000]):
        vals = [rng.randint(1, 1000) for _ in range(100)]
        timeit("H4", "H", "subset sum bit rows", "target T", T, H.subset_sum_bits, vals, T, memory=True,
               extra="n=100")
        timeit("H4", "H", "subset sum table", "target T", T, H.subset_sum_table, vals, T, extra="n=100")
    for n in sizes([8, 10, 12, 14, 16], [8, 10, 12]):
        pts = S.points(n, seed=n)
        timeit("H5", "H", "held-karp", "sites", n, H.held_karp, pts)
    for n in [6, 7, 8, 9, 10]:
        pts = S.points(n, seed=n)
        timeit("H5", "H", "brute force tour", "sites", n, H.brute_force_tour, pts)
    for n in sizes([100, 200, 300, 400, 500], [100, 200, 300]):
        nn_len = []
        opt_len = []
        t_nn = t_2 = 0.0
        for seed in range(3):
            pts = S.points(n, seed=seed * 7 + n)
            (l1, o1), ms1, _ = measure(H.nearest_neighbour, pts, memory=False)
            (l2, o2), ms2, _ = measure(H.two_opt, pts, o1, memory=False)
            nn_len.append(l1)
            opt_len.append(l2)
            t_nn += ms1 / 3
            t_2 += ms2 / 3
        gain = 100.0 * (1 - sum(opt_len) / sum(nn_len))
        add("H6", "H", "nearest neighbour", "sites", n, t_nn, "", "length=%d" % (sum(nn_len) / 3))
        add("H6", "H", "NN + 2-opt (2-opt step only)", "sites", n, t_2, "",
            "length=%d shorter_by=%.1f%%" % (sum(opt_len) / 3, gain))
    # random graphs (no planted cover): how the search grows when k is near the best size
    for seed in range(3):
        edges = S.random_edges(45, 100, seed=seed)
        kmin = len(H.smallest_cover(45, edges, 2000000))
        for k in range(kmin - 5, kmin + 1):
            res, ms, _ = measure(H.cover_search, 45, edges, k, 2000000, memory=False)
            add("H9", "H", "cover search tree (graph %d, best k=%d)" % (seed, kmin), "k", k, ms, "",
                "status=%s nodes=%d" % (res[1], res[2]))


# ------------------------------------------------------------------ I
def exp_I():
    for n in sizes([20, 50, 100, 200, 500, 1000, 2000, 4000, 8000, 16000, 32000], [50, 200, 1000, 4000]):
        pts = S.points(n, seed=n)
        timeit("I1", "I", "closest pair divide and conquer", "n sites", n, I.closest_pair_dc, pts)
        if n <= 4000:
            timeit("I1", "I", "closest pair brute force", "n sites", n, I.closest_pair_brute, pts)
    for d in sizes([100, 200, 500, 1000, 2000, 4000, 8000, 16000, 24000], [200, 1000, 4000]):
        x, y = S.digits(d, seed=d), S.digits(d, seed=d + 1)
        timeit("I2", "I", "karatsuba", "digits", d, I.multiply_text, x, y, "karatsuba")
        timeit("I2", "I", "schoolbook", "digits", d, I.multiply_text, x, y, "school")


# ------------------------------------------------------------ spoilage (Z4)
def exp_spoilage():
    from src.data_loader import load_cases
    cases, _ = load_cases(os.path.join(ROOT, "cases.xlsx"))
    out = []
    for c in cases:
        if c["scenario"] != 6:
            continue
        vals = {}
        for hour in (0, 100, 300):
            vals[hour] = A.load_truck(c["crates"], c["capacity"], hour)["value"]
        out.append((c["case_id"], vals[0], vals[100], vals[300]))
        print("  spoilage", out[-1], flush=True)
    with open(os.path.join(ROOT, "results", "spoilage.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "value_hour_0", "value_hour_100", "value_hour_300",
                    "kept_percent_hour_100", "kept_percent_hour_300"])
        for cid, v0, v1, v3 in out:
            w.writerow([cid, v0, v1, v3, round(100.0 * v1 / v0, 1), round(100.0 * v3 / v0, 1)])


# ------------------------------------------------------------- slopes, plots
def slope(points):
    """Least squares slope of log(time) against log(x)."""
    pts = [(math.log(x), math.log(t)) for x, t in points if x > 0 and t and t > 0]
    if len(pts) < 2:
        return None
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    den = sum((p[0] - mx) ** 2 for p in pts)
    return sum((p[0] - mx) * (p[1] - my) for p in pts) / den if den else None


def write_slopes(rows):
    series = {}
    for r in rows:
        if r["time_ms"] == "" or r["x_name"] == "":
            continue
        series.setdefault((r["exp"], r["algorithm"]), []).append((float(r["x"]), float(r["time_ms"])))
    with open(os.path.join(ROOT, "results", "scaling_slopes.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["exp", "algorithm", "points", "slope_all_points", "slope_last_4_points"])
        for (exp, algo), pts in sorted(series.items()):
            pts.sort()
            s_all = slope(pts)
            s4 = slope(pts[-4:])
            if s_all is None:
                continue
            w.writerow([exp, algo, len(pts), round(s_all, 2), "" if s4 is None else round(s4, 2)])


PLOTS = [
    # file, title, experiments to draw, x label, caption
    ("A1_knapsack_vs_n", "A: knapsack, time against number of crates", ["A1"], "number of crates n (count)",
     "Figure A1. Time of the knapsack algorithms for n crates, capacity W = 40% of the total weight "
     "(so W grows with n). The DP table grows with slope near 2 (n x W cells); greedy grows slowly (slope near 1.2)."),
    ("A2_knapsack_vs_W", "A: knapsack DP, time against capacity", ["A2"], "capacity W (kg)",
     "Figure A2. DP time for n = 1000 crates when only W changes. Time doubles when W doubles (slope 1)."),
    ("A5_knapsack_brute", "A: brute force knapsack", ["A5"], "number of crates n (count)",
     "Figure A5. Brute force over all subsets. Time doubles with every extra crate."),
    ("B1_routing_sparse", "B: shortest routes on sparse maps", ["B1"], "number of places V (count)",
     "Figure B1. Cheapest route from the HQ on random maps with E = 2.5 V roads. Heap Dijkstra grows slowly; "
     "the array version grows with slope 2."),
    ("B2_routing_small", "B: shortest routes on small maps", ["B2"], "number of places V (count)",
     "Figure B2. Small maps, where the array version is competitive."),
    ("B4_routing_dense", "B: shortest routes on dense maps", ["B4"], "number of places V (count)",
     "Figure B4. Dense maps with E = V^2 / 4 roads."),
    ("C1_scheduling", "C: rescue scheduling", ["C1", "C2"], "number of windows n (count)",
     "Figure C1/C2. Greedy and the DP with binary search grow like n log n; the O(n^2) DP grows with slope 2."),
    ("C3_scheduling_brute", "C: brute force scheduling", ["C3"], "number of windows n (count)",
     "Figure C3. Brute force over compatible sets of windows."),
    ("D2_queue", "D: emergency queue", ["D2"], "number of alarms m (count)",
     "Figure D2. Time to answer all alarms at 1.5 alarms per tick. The linear scan grows with slope 2; "
     "the heap and the bucket queue stay near linear."),
    ("E1_search", "E: phrase search on random logs", ["E1"], "log length n (symbols)",
     "Figure E1. Search for a 40-symbol phrase in random logs. Both are linear."),
    ("E2_search_nearmiss", "E: phrase search on near-miss logs", ["E2"], "log length n (symbols)",
     "Figure E2. Search for A^39 B in a log of A runs (the trap 49 shape). Naive search does about 40 steps "
     "per symbol, KMP does about one."),
    ("E3_edit", "E: edit distance, time", ["E3"], "report length a = b (symbols)",
     "Figure E3. Edit distance of two reports of equal length. All three need about a x b steps."),
    ("E5_edit_recursion", "E: plain recursion for edit distance", ["E5"], "report length a = b (symbols)",
     "Figure E5. Plain recursion against the table. The recursion grows by about 4 to 5 times per extra symbol."),
    ("F1_mst_sparse", "F: cable plan on sparse maps", ["F1"], "number of places V (count)",
     "Figure F1. Minimum spanning tree with E = 3 V roads."),
    ("F2_mst_dense", "F: cable plan on dense maps", ["F2"], "number of places V (count)",
     "Figure F2. Minimum spanning tree with E = V^2 / 4 roads."),
    ("G1_chain", "G: matrix chain DP", ["G1"], "number of matrices n (count)",
     "Figure G1. Time of the chain DP. It grows with slope 3."),
    ("G5_chain_recursion", "G: matrix chain, recursion against DP", ["G5"], "number of matrices n (count)",
     "Figure G5. Plain recursion against the DP for small n."),
    ("G3_drum", "G: drum cutting", ["G3"], "drum length L (count of unit lengths)",
     "Figure G3. Drum DP grows with slope 2, greedy is a sort."),
    ("H1_dpll", "H: DPLL on planted 3-SAT", ["H1"], "number of switches (count)",
     "Figure H1. Mean time per instance (20 instances each) at 2.5, 4.3 and 5.5 rules per switch."),
    ("H3_sat_brute", "H: brute force against DPLL (no solution)", ["H3"], "number of switches (count)",
     "Figure H3. Proving that no assignment exists. Brute force doubles with every switch."),
    ("H4_subset_sum", "H: subset sum", ["H4"], "target T (units of ration value)",
     "Figure H4. 100 items. Bit rows are linear in T and much faster than the table."),
    ("H5_tour", "H: exact tours", ["H5"], "number of sites (count)",
     "Figure H5. Held-Karp against brute force for the shortest closed tour."),
    ("H6_tour_heuristic", "H: nearest neighbour and 2-opt", ["H6"], "number of sites (count)",
     "Figure H6. Time of nearest neighbour and of the 2-opt step on random sites (mean of 3 sets)."),
    ("I1_closest_pair", "I: closest pair of sites", ["I1"], "number of sites n (count)",
     "Figure I1. Divide and conquer against all pairs."),
    ("I2_multiplication", "I: long multiplication", ["I2"], "digits in each number (count)",
     "Figure I2. Karatsuba against schoolbook multiplication."),
]


def make_plots(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    outdir = os.path.join(ROOT, "results", "plots")
    os.makedirs(outdir, exist_ok=True)
    done = 0
    for fname, title, exps, xlabel, caption in PLOTS:
        series = {}
        for r in rows:
            if r["exp"] in exps and r["time_ms"] != "":
                series.setdefault(r["algorithm"], []).append((float(r["x"]), float(r["time_ms"])))
        if not series:
            continue
        fig, ax = plt.subplots(figsize=(7, 5))
        for algo, pts in sorted(series.items()):
            pts.sort()
            ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", label=algo)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("time (milliseconds)")
        ax.set_title(title)
        ax.grid(True, which="both", alpha=0.3)
        ax.legend(fontsize=8)
        fig.text(0.02, 0.01, "\n".join(textwrap.wrap(caption, 95)), fontsize=8, va="bottom")
        fig.tight_layout(rect=(0, 0.12, 1, 1))
        fig.savefig(os.path.join(outdir, fname + ".png"), dpi=110)
        plt.close(fig)
        done += 1
    # memory plots
    mem = [(r["exp"], r) for r in rows if r["peak_kb"] != ""]
    for exp, name, xlabel, cap in [
        ("A1", "A1_knapsack_memory", "number of crates n (count)",
         "Figure A1m. Peak extra memory of the knapsack DP. The table keeps one flag per cell (about n x W bytes), "
         "the value-only version keeps one row."),
        ("E3", "E3_edit_memory", "report length a = b (symbols)",
         "Figure E3m. Peak extra memory for edit distance. The table needs a x b cells; the two-row version "
         "and Hirschberg need only O(a + b)."),
        ("H4", "H4_subset_memory", "target T (units of ration value)",
         "Figure H4m. Peak extra memory of the bit-row subset sum (n x T / 8 bytes).")]:
        series = {}
        for e, r in mem:
            if e == exp:
                series.setdefault(r["algorithm"], []).append((float(r["x"]), float(r["peak_kb"]) / 1024.0))
        if not series:
            continue
        fig, ax = plt.subplots(figsize=(7, 5))
        for algo, pts in sorted(series.items()):
            pts.sort()
            ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", label=algo)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("peak extra memory (megabytes)")
        ax.set_title("Memory: " + exp)
        ax.grid(True, which="both", alpha=0.3)
        ax.legend(fontsize=8)
        fig.text(0.02, 0.01, "\n".join(textwrap.wrap(cap, 95)), fontsize=8, va="bottom")
        fig.tight_layout(rect=(0, 0.12, 1, 1))
        fig.savefig(os.path.join(outdir, name + ".png"), dpi=110)
        plt.close(fig)
        done += 1
    print("%d plots written" % done)


def main():
    global QUICK
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="for example A,B,E (problems) or spoilage")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plots-only", action="store_true")
    args = ap.parse_args()
    QUICK = args.quick
    path = os.path.join(ROOT, "results", "experiments.csv")
    old = []
    if os.path.exists(path):
        with open(path) as f:
            old = list(csv.DictReader(f))
    todo = [x.strip() for x in args.only.split(",") if x.strip()] or list("ABCDEFGHI") + ["spoilage"]
    if not args.plots_only:
        funcs = {"A": exp_A, "B": exp_B, "C": exp_C, "D": exp_D, "E": exp_E, "F": exp_F,
                 "G": exp_G, "H": exp_H, "I": exp_I, "spoilage": exp_spoilage}
        for key in todo:
            print("== experiments for", key, flush=True)
            t0 = time.time()
            funcs[key]()
            print("   done in %.1f s" % (time.time() - t0), flush=True)
        keep = [r for r in old if r["problem"] not in todo]
        rows = keep + ROWS
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
    else:
        rows = old
    write_slopes(rows)
    make_plots(rows)


if __name__ == "__main__":
    main()
