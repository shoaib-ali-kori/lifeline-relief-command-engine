"""Campaign coordinator: runs the whole relief-command engine on cases.

For every case:
  1. the validation layer checks the input (a bad case is rejected and the
     campaign goes on),
  2. the decision modules A to I run in order. Module B (routes) gives the
     reachable set that module F (cable) needs,
  3. every answer is checked by the validation layer and cross-checked
     against a baseline, the claims (tier S) or the planted objects,
  4. time and memory are measured,
  5. a short relief plan is written for the case.

A crash inside one module is caught and written down as an ERROR row; the
other modules still run.
"""
import math
import sys
import traceback

from src import validation_layer as V
from src.measure import measure
from src.modules import a_inventory as A
from src.modules import b_routing as B
from src.modules import c_scheduling as C
from src.modules import d_queue as D
from src.modules import e_radio as E
from src.modules import f_network as F
from src.modules import g_chains as G
from src.modules import h_hard as H
from src.modules import i_geometry as I

sys.set_int_max_str_digits(0)     # only for checking the big product with Python's own int

SCENARIOS = {1: "Delta Flood", 2: "Mountain Earthquake", 3: "Coastal Cyclone",
             4: "Urban Flash Flood", 5: "Landslide Corridor", 6: "Outbreak Camp"}

ROW_FIELDS = ["case_id", "tier", "scenario", "module", "algorithm", "role",
              "size", "size2", "time_ms", "peak_kb", "check", "note"]


def verdict(problems):
    return "ok" if not problems else "FAIL: " + "; ".join(problems[:2])


class Run:
    """Collects the rows of one campaign."""

    def __init__(self, memory=True, mem_limit=6.0):
        self.rows = []
        self.memory = memory
        self.mem_limit = mem_limit

    def call(self, case, module, algo, role, size, size2, fn, *args):
        """Run fn(*args), measure it, add a row, return the result."""
        row = {"case_id": case["case_id"], "tier": case["tier"],
               "scenario": case["scenario"], "module": module, "algorithm": algo,
               "role": role, "size": size, "size2": size2, "time_ms": "",
               "peak_kb": "", "check": "", "note": ""}
        self.rows.append(row)
        try:
            res, ms, kb = measure(fn, *args, memory=self.memory, mem_limit=self.mem_limit)
        except Exception as e:
            row["check"] = "ERROR: %s: %s" % (type(e).__name__, e)
            traceback.print_exc(file=sys.stderr)
            return None
        row["time_ms"] = round(ms, 3)
        row["peak_kb"] = "" if kb is None else round(kb, 1)
        row["check"] = "ok"
        return res

    def last(self):
        return self.rows[-1]

    def fail(self, text):
        r = self.rows[-1]
        r["check"] = text if r["check"] == "ok" else r["check"] + "; " + text


# ---------------------------------------------------------------- modules

def do_inventory(run, case, plan, summ, spoil):
    crates, cap = case["crates"], case["capacity"]
    n = len(crates)
    w = [r[2] for r in crates]
    v = [r[3] for r in crates]
    res = run.call(case, "A", "knapsack DP (table)", "primary", n, cap, A.load_truck, crates, cap)
    if res is None:
        return
    run.last()["check"] = verdict(V.check_inventory_output(case, res["crate_ids"], res["value"]))
    claim = case["claims"]["cargo_opt"] if case["claims"] else None
    if claim is not None and claim != res["value"]:
        run.fail("value %d differs from claim %d" % (res["value"], claim))
    vo = run.call(case, "A", "knapsack DP (value only)", "baseline", n, cap, A.knapsack_value_only, w, v, cap)
    if vo is not None and vo != res["value"]:
        run.fail("value differs from table DP")
    g = run.call(case, "A", "greedy by value per kg", "baseline", n, cap, A.greedy_by_ratio, w, v, cap)
    gap = 0.0
    if g is not None:
        run.last()["note"] = "greedy value %d, best %d" % (g[0], res["value"])
        if g[0] > res["value"]:
            run.fail("greedy beats the DP")
        gap = 100.0 * (res["value"] - g[0]) / res["value"]
    if case["tier"] == "S":
        bf = run.call(case, "A", "brute force", "baseline", n, cap, A.brute_force, w, v, cap)
        if bf is not None and bf[0] != res["value"]:
            run.fail("brute force found %d, DP %d" % (bf[0], res["value"]))
    summ.update(cargo_value=res["value"], cargo_weight=res["weight"], capacity=cap,
                greedy_gap_percent=round(gap, 2))
    plan.append("A  Truck: load %d of %d crates, %d of %d kg, total value %d. "
                "Greedy by value per kg would give %d (%.1f%% less)."
                % (len(res["crate_ids"]), n, res["weight"], cap, res["value"],
                   g[0] if g else -1, gap))
    spoil["load"] = res["crate_ids"]


def do_routes(run, case, plan, summ, spoil):
    locs = case["locations"]
    Vn = len(locs)
    pen = [r[2] for r in locs]
    roads = case["roads"]
    targets = case["targets"]
    stages = B.closure_stages(case["waves"])
    lookup = V.road_lookup(case)

    def primary():
        return [B.plan_routes(Vn, roads, pen, targets, closed) for _, closed in stages]

    plans = run.call(case, "B", "dijkstra heap + bfs (all closure stages)", "primary",
                     Vn, len(roads), primary)
    if plans is None:
        return None
    problems = []
    for (name, closed), pl in zip(stages, plans):
        for t, info in pl["targets"].items():
            if info is None:
                continue
            problems += V.check_route_output(case, info["route"], info["cost"], closed, lookup)
            problems += V.check_route_output(case, info["fewest_route"], info["fewest_route_cost"], closed, lookup)
            if info["cost"] > info["fewest_route_cost"]:
                problems.append("cheapest route is dearer than the fewest-roads route")
            if info["fewest_roads"] > info["roads"]:
                problems.append("cheapest route has fewer roads than the fewest-roads route")
    run.last()["check"] = verdict(problems)

    def bf_all():
        out = []
        for _, closed in stages:
            adj = B.build_adjacency(Vn, roads, pen, closed)
            out.append(B.bellman_ford(adj, 0)[0])
        return out
    dists = run.call(case, "B", "bellman-ford (all closure stages)", "baseline", Vn, len(roads), bf_all)
    if dists is not None:
        for (name, closed), pl, d in zip(stages, plans, dists):
            for t, info in pl["targets"].items():
                want = None if d[t] == B.INF else d[t]
                got = None if info is None else info["cost"]
                if want != got:
                    run.fail("%s target %d: dijkstra %s, bellman-ford %s" % (name, t, got, want))
                    break
    if Vn <= 1200:
        def arr_all():
            out = []
            for _, closed in stages:
                adj = B.build_adjacency(Vn, roads, pen, closed)
                out.append(B.dijkstra_array(adj, 0)[0])
            return out
        d2 = run.call(case, "B", "dijkstra array (all closure stages)", "baseline", Vn, len(roads), arr_all)
        if d2 is not None and dists is not None and d2 != dists:
            run.fail("array dijkstra differs from bellman-ford")

    # summary of the day
    first, last = plans[0], plans[-1]
    cut = [t for t, info in last["targets"].items() if info is None]
    worst_ratio = 1.0
    for pl in plans:
        for info in pl["targets"].values():
            if info and info["cost"] > 0:
                worst_ratio = max(worst_ratio, info["fewest_route_cost"] / info["cost"])
    summ.update(stages=len(stages) - 1, reachable_open=len(first["reachable"]),
                reachable_final=len(last["reachable"]), locations=Vn,
                targets_cut_off=len(cut), fewest_vs_cheapest_max=round(worst_ratio, 2))
    plan.append("B  Routes: %d closure waves. HQ reaches %d of %d places with all roads open and %d "
                "after the last wave." % (len(stages) - 1, len(first["reachable"]), Vn, len(last["reachable"])))
    for (name, closed), pl in zip(stages, plans):
        parts = []
        for t in targets:
            info = pl["targets"][t]
            if info is None:
                parts.append("%d: no route" % t)
            else:
                parts.append("%d: cost %d (%d road%s)" % (t, info["cost"], info["roads"], "" if info["roads"] == 1 else "s"))
        plan.append("     %-7s %s" % (name, "; ".join(parts)))
    if worst_ratio >= 1.05:
        plan.append("     Fewest roads is not cheapest: the fewest-roads route can cost %.1f times the cheapest." % worst_ratio)
    spoil["plans"] = plans
    spoil["stages"] = stages
    return plans


def do_cable(run, case, plan, summ, plans):
    if plans is None:
        return
    Vn = len(case["locations"])
    roads = case["roads"]
    stages = B.closure_stages(case["waves"])
    name, closed = stages[-1]
    reach = plans[-1]["reachable"]
    edges = F.usable_edges(roads, set(reach), closed)
    res = run.call(case, "F", "kruskal + union-find", "primary", len(reach), len(edges),
                   F.plan_cable, Vn, roads, reach, closed)
    if res is None:
        return
    problems = V.check_cable_output(case, res["roads"], res["total"], reach)
    run.last()["check"] = verdict(problems)
    ph = run.call(case, "F", "prim + heap", "baseline", len(reach), len(edges),
                  F.prim_heap, Vn, edges, 0)
    if ph is not None and ph[0] != res["total"]:
        run.fail("prim total %d, kruskal %d" % (ph[0], res["total"]))
    if len(reach) <= 1000:
        pa = run.call(case, "F", "prim + array", "baseline", len(reach), len(edges),
                      F.prim_array, Vn, edges, 0)
        if pa is not None and pa[0] != res["total"]:
            run.fail("array prim total %d, kruskal %d" % (pa[0], res["total"]))
    # what the full map would cost with all roads open (not timed)
    full = F.plan_cable(Vn, roads, plans[0]["reachable"], ())
    summ.update(cable_total_final=res["total"], cable_total_open=full["total"],
                cable_locations_final=len(reach))
    plan.append("F  Cable: after the last wave %d places can be linked with %d roads, total cable cost %d "
                "(with all roads open: %d places, cost %d)."
                % (len(reach), res["edges_used"], res["total"], full["locations"], full["total"]))


def do_scheduling(run, case, plan, summ):
    wins = case["windows"]
    n = len(wins)
    res = run.call(case, "C", "earliest-finish greedy + DP (binary search)", "primary", n, 0,
                   C.schedule, wins)
    if res is None:
        return
    problems = V.check_schedule_output(case, res["count_ids"], res["count"],
                                       sum(w[3] for w in wins if w[0] in set(res["count_ids"])))
    problems += V.check_schedule_output(case, res["value_ids"], res["value_count"], res["value"])
    run.last()["check"] = verdict(problems)
    cl = case["claims"]
    if cl:
        if res["count"] != cl["window_count_opt"]:
            run.fail("count %d, claim %d" % (res["count"], cl["window_count_opt"]))
        if res["value"] != cl["window_value_opt"]:
            run.fail("value %d, claim %d" % (res["value"], cl["window_value_opt"]))
    q = run.call(case, "C", "DP O(n^2)", "baseline", n, 0, C.dp_value, wins, False)
    if q is not None and q[0] != res["value"]:
        run.fail("O(n^2) DP gives %d" % q[0])
    gv = run.call(case, "C", "greedy by value", "baseline", n, 0, C.greedy_by_value, wins)
    gap = 0.0
    if gv is not None:
        gap = 100.0 * (res["value"] - gv[0]) / res["value"]
        run.last()["note"] = "value %d vs best %d" % (gv[0], res["value"])
    if case["tier"] == "S":
        bf = run.call(case, "C", "brute force", "baseline", n, 0, C.brute_force, wins)
        if bf is not None and (bf[0] != res["count"] or bf[1] != res["value"]):
            run.fail("brute force %s, engine %s" % (bf, (res["count"], res["value"])))
    summ.update(windows=n, windows_count=res["count"], windows_value=res["value"],
                greedy_value_gap_percent=round(gap, 2))
    plan.append("C  Rescue windows: staff %d of %d windows at most (compatible). With values, the best "
                "total is %d using %d windows (greedy by value would be %.1f%% lower)."
                % (res["count"], n, res["value"], res["value_count"], gap))


def do_queue(run, case, plan, summ):
    inc = case["incidents"]
    m = len(inc)
    res = run.call(case, "D", "binary heap", "primary", m, 0, D.answer_alarms, inc)
    if res is None:
        return
    run.last()["check"] = verdict(V.check_queue_output(case, res["order"]))
    sc = run.call(case, "D", "linear scan", "baseline", m, 0, D.release_scan, inc)
    if sc is not None and sc["order"] != res["order"]:
        run.fail("scan order differs from heap order")
    bk = run.call(case, "D", "bucket queue", "baseline", m, 0, D.release_buckets, inc)
    if bk is not None and bk["order"] != res["order"]:
        run.fail("bucket order differs from heap order")
    summ.update(alarms=m, queue_max_backlog=res["max_backlog"],
                queue_mean_wait=round(res["mean_wait"], 2),
                queue_mean_wait_urgent=round(res["mean_wait_urgent"], 2))
    plan.append("D  Alarms: %d alarms, answered by tick %d. Longest waiting line %d, mean wait %.1f ticks "
                "(%.1f for priority 8 to 10, %.1f for the rest)."
                % (m, res["last_tick"], res["max_backlog"], res["mean_wait"],
                   res["mean_wait_urgent"], res["mean_wait_other"]))


def do_radio(run, case, plan, summ):
    log = case["log"]
    pats = [p[1] for p in case["patterns"]]
    sheet_counts = [p[2] for p in case["patterns"]]
    n = len(log)
    kmp = run.call(case, "E", "kmp search (6 phrases)", "primary", n, len(pats),
                   lambda: [E.kmp_search(log, p) for p in pats])
    if kmp is not None:
        counts = [len(x) for x in kmp]
        if counts != sheet_counts:
            run.fail("counts %s differ from the sheet %s" % (counts, sheet_counts))
    nv = run.call(case, "E", "naive search (6 phrases)", "baseline", n, len(pats),
                  lambda: [E.naive_search(log, p) for p in pats])
    if nv is not None and kmp is not None and nv != kmp:
        run.fail("naive positions differ from kmp")

    a, b = case["report_a"], case["report_b"]
    ed = run.call(case, "E", "edit distance DP + script", "primary", len(a), len(b),
                  E.edit_distance, a, b)
    dist = None
    if ed is not None:
        dist, script = ed
        problems = []
        if E.apply_script(a, script) != b:
            problems.append("script does not turn report_a into report_b")
        if E.script_cost(script) != dist:
            problems.append("script cost differs from distance")
        if dist > case["edit_bound"]:
            problems.append("distance %d is above edit_bound %d" % (dist, case["edit_bound"]))
        run.last()["check"] = verdict(problems)
        tr = run.call(case, "E", "edit distance two rows", "baseline", len(a), len(b),
                      E.edit_distance_two_rows, a, b)
        if tr is not None and tr != dist:
            run.fail("two-row distance %d, table %d" % (tr, dist))
        hb = run.call(case, "E", "hirschberg script", "baseline", len(a), len(b), E.hirschberg, a, b)
        if hb is not None:
            if E.script_cost(hb) != dist or E.apply_script(a, hb) != b:
                run.fail("hirschberg script is wrong")

    comp = run.call(case, "E", "huffman code", "primary", n, 0, E.compress_report, log)
    if comp is not None:
        problems = []
        codes = comp["codes"]
        bits = E.encode(log, codes)
        if len(bits) != comp["huffman_bits"]:
            problems.append("encoded length differs from computed length")
        if E.decode(bits, codes) != log:
            problems.append("decoding does not give the log back")
        freq = E.count_symbols(log)
        entropy = -sum(c * math.log2(c / n) for c in freq.values()) if len(freq) > 1 else 0
        if comp["huffman_bits"] + 1e-6 < entropy:
            problems.append("code is shorter than the entropy limit")
        if comp["huffman_bits"] > comp["fixed_bits"]:
            problems.append("huffman is longer than the fixed code")
        run.last()["check"] = verdict(problems)
        run.last()["note"] = "huffman %d bits, fixed %d bits" % (comp["huffman_bits"], comp["fixed_bits"])
        summ.update(log_symbols=n, huffman_bits=comp["huffman_bits"], fixed_bits=comp["fixed_bits"],
                    huffman_saving_percent=round(comp["saving_percent"], 1))
    summ.update(edit_distance=dist, edit_bound=case["edit_bound"],
                phrases_found=sum(1 for c in sheet_counts if c > 0))
    plan.append("E  Radio: %d of 6 phrases occur (counts %s). Reports differ by %d edits (bound %d). "
                "Huffman code: %d bits instead of %d (saves %.1f%%)."
                % (sum(1 for c in sheet_counts if c > 0), sheet_counts, -1 if dist is None else dist,
                   case["edit_bound"], comp["huffman_bits"] if comp else -1,
                   comp["fixed_bits"] if comp else -1, comp["saving_percent"] if comp else 0))


def do_chains(run, case, plan, summ):
    dims = [r[1] for r in case["dims"]]
    prices = [r[1] for r in case["drum"]]
    L = len(prices)
    n = len(dims) - 1
    res = run.call(case, "G", "matrix chain DP + drum DP", "primary", n, L,
                   G.plan_chain_and_drum, case["dims"], case["drum"])
    if res is None:
        return
    problems = V.check_bracketing_output(dims, res["bracketing"], res["chain_cost"])
    problems += V.check_cuts_output(prices, res["pieces"], L, res["drum_price"])
    if res["chain_cost"] > res["left_to_right_cost"]:
        problems.append("DP is worse than left to right")
    if res["drum_price"] < res["drum_greedy_price"]:
        problems.append("DP is worse than greedy")
    run.last()["check"] = verdict(problems)
    cl = case["claims"]
    if cl and cl["drum_opt"] != res["drum_price"]:
        run.fail("drum %d, claim %d" % (res["drum_price"], cl["drum_opt"]))
    run.call(case, "G", "chain left to right", "baseline", n, 0, G.left_to_right_cost, dims)
    if n <= 10:
        rc = run.call(case, "G", "chain plain recursion", "baseline", n, 0, G.matrix_chain_recursive, dims)
        if rc is not None and rc != res["chain_cost"]:
            run.fail("recursion gives %d" % rc)
    run.call(case, "G", "drum greedy", "baseline", n, L, G.drum_greedy, prices, L)
    if case["tier"] == "S" and L <= 14:
        bf = run.call(case, "G", "drum brute force", "baseline", n, L, G.drum_brute_force, prices, L)
        if bf is not None and bf != res["drum_price"]:
            run.fail("brute force drum %d" % bf)
    summ.update(matrices=n, chain_cost=res["chain_cost"], chain_left_to_right=res["left_to_right_cost"],
                drum_length=L, drum_price=res["drum_price"], drum_greedy=res["drum_greedy_price"])
    plan.append("G  Chains and cuts: %d stages need %d multiplications (left to right: %d). "
                "Drum of length %d: best price %d (greedy: %d)."
                % (n, res["chain_cost"], res["left_to_right_cost"], L, res["drum_price"], res["drum_greedy_price"]))


def do_hard(run, case, plan, summ):
    nv = case["safety_vars"]
    rules = case["rules"]
    pts = [(r[1], r[2]) for r in case["sites"]]
    vals = [r[1] for r in case["rations"]]
    target = case["rations_target"]
    n = case["sensor_nodes"]
    k = case["sensor_k"]
    edges = [tuple(e) for e in case["sensor_edges"]]
    tier = case["tier"]

    # 1. safety rules
    res = run.call(case, "H1", "dpll", "primary", nv, len(rules), H.dpll, nv, rules)
    safety = "-"
    if res is not None:
        assign, status, nodes = res
        safety = status
        if status == "sat":
            run.last()["check"] = verdict(V.check_assignment_output(nv, rules, assign))
        else:
            run.fail("planted switches exist but DPLL says %s" % status)
        run.last()["note"] = "%s, %d nodes" % (status, nodes)
        if tier == "S":
            bf = run.call(case, "H1", "brute force", "baseline", nv, len(rules), H.brute_force_sat, nv, rules)
            if bf is None and res[0] is not None:
                run.fail("brute force finds nothing")
    # 2. rations
    items = run.call(case, "H2", "subset sum bit rows", "primary", len(vals), target,
                     H.subset_sum_bits, vals, target)
    if items is None:
        run.fail("no ration selection found, but one is planted")
    else:
        run.last()["check"] = verdict(V.check_rations_output(case["rations"], items, target))
    if len(vals) * target <= 3000000:
        tb = run.call(case, "H2", "subset sum table", "baseline", len(vals), target,
                      H.subset_sum_table, vals, target)
        if tb is None:
            run.fail("table DP finds nothing")
    if tier == "S":
        run.call(case, "H2", "brute force", "baseline", len(vals), target, H.subset_sum_brute, vals, target)
    # 3. tour
    nn = run.call(case, "H3", "nearest neighbour", "baseline", len(pts), 0, H.nearest_neighbour, pts)
    tour_len = None
    method = "-"
    if len(pts) <= 16:
        tr = run.call(case, "H3", "held-karp", "primary", len(pts), 0, H.held_karp, pts)
        method = "held-karp (exact)"
    else:
        tr = run.call(case, "H3", "nearest neighbour + 2-opt", "primary", len(pts), 0,
                      H.two_opt, pts, nn[1] if nn else list(range(len(pts))))
        method = "nn + 2-opt"
    if tr is not None:
        tour_len, order = tr
        problems = V.check_tour_output(case["sites"], order, tour_len)
        gap = 100.0 * (tour_len - case["tour_length"]) / case["tour_length"]
        if tour_len > case["tour_length"] and method.startswith("held"):
            # an exact method can never be longer than a valid planted tour
            problems.append("exact tour %d is longer than the planted tour %d" % (tour_len, case["tour_length"]))
        if case["claims"] and method.startswith("held") and tour_len != case["claims"]["tour_opt"] \
                and tier == "S":
            problems.append("tour %d, claim %d" % (tour_len, case["claims"]["tour_opt"]))
        run.last()["check"] = verdict(problems)
        run.last()["note"] = "planted tour %d" % case["tour_length"]
        if gap > 0:
            # a heuristic can be a little worse than the planted tour: we report it, it is not an error
            run.last()["note"] += "; ours is %.1f%% longer" % gap
    if tier == "S" and len(pts) <= 9:
        bf = run.call(case, "H3", "brute force", "baseline", len(pts), 0, H.brute_force_tour, pts)
        if bf is not None and tr is not None and bf[0] != tr[0]:
            run.fail("brute force %d, held-karp %d" % (bf[0], tr[0]))
    # 4. sensors
    cv = run.call(case, "H4", "reductions + search tree", "primary", n, len(edges),
                  H.cover_search, n, edges, k)
    cover_status = "-"
    cover_size = None
    if cv is not None:
        cover, status, nodes = cv
        cover_status = status
        if status == "found":
            cover_size = len(cover)
            run.last()["check"] = verdict(V.check_cover_output(edges, cover, k))
        else:
            run.fail("planted cover of size %d exists but search says %s" % (k, status))
        run.last()["note"] = "%s, %d nodes" % (status, nodes)
    ap = run.call(case, "H4", "2-approximation", "baseline", n, len(edges), H.cover_2approx, edges)
    if ap is not None:
        run.last()["note"] = "size %d (k = %d)" % (len(ap), k)
        if V.check_cover_output(edges, ap, len(ap)):
            run.fail("2-approximation is not a cover")
    if tier == "S":
        sc = run.call(case, "H4", "brute force (smallest cover)", "baseline", n, len(edges),
                      H.cover_brute_force, n, edges)
        if sc is not None and case["claims"] and len(sc) != case["claims"]["cover_min"]:
            run.fail("brute force %d, claim %d" % (len(sc), case["claims"]["cover_min"]))
    summ.update(safety_vars=nv, safety_rules=len(rules), safety_status=safety,
                rations_found="yes" if items is not None else "no",
                tour_sites=len(pts), tour_length=tour_len, tour_planted=case["tour_length"],
                tour_method=method, cover_k=k, cover_status=cover_status,
                cover_size=cover_size, cover_approx_size=len(ap) if ap else None)
    plan.append("H  Hard questions: safety rules %s (%d switches, %d rules); ration selection %s "
                "(target %d); tour through %d sites: length %s by %s (planted tour %d); "
                "sensors: cover of size at most %d %s (2-approximation gives %s)."
                % (safety, nv, len(rules), "found" if items is not None else "NOT found", target, len(pts),
                   tour_len, method, case["tour_length"], k,
                   "found (size %s)" % cover_size if cover_status == "found" else cover_status,
                   len(ap) if ap else "-"))


def do_geometry(run, case, plan, summ):
    sites = case["sites"]
    pts = [(r[1], r[2]) for r in sites]
    res = run.call(case, "I", "closest pair divide and conquer", "primary", len(pts), 0,
                   I.nearest_sites, sites)
    if res is None:
        return
    br = run.call(case, "I", "closest pair brute force", "baseline", len(pts), 0, I.closest_pair_brute, pts)
    if br is not None:
        problems = []
        if br[0] != res["d2"]:
            problems.append("distance %d, brute force %d" % (res["d2"], br[0]))
        if I.d2(pts[res["site_a"]], pts[res["site_b"]]) != res["d2"]:
            problems.append("the two sites are not at that distance")
        run.fail("; ".join(problems)) if problems else None
    x, y = I.serial_numbers(case["crates"])
    ck = run.call(case, "I", "karatsuba", "primary", len(x), 0, I.checksum, case["crates"], "karatsuba")
    sb = run.call(case, "I", "schoolbook", "baseline", len(x), 0, I.checksum, case["crates"], "school")
    if ck is not None:
        if str(int(x) * int(y)) != ck["product"]:       # Python's own product, only for checking
            run.fail("product differs from Python's int product")
        if sb is not None and sb["product"] != ck["product"]:
            run.fail("schoolbook product differs from karatsuba")
        # attach the check result to the primary karatsuba row
        for r in reversed(run.rows):
            if r["module"] == "I" and r["algorithm"] == "karatsuba":
                if r["check"] == "ok" and run.last()["check"] != "ok":
                    r["check"] = run.last()["check"]
                break
    summ.update(sites=len(pts), closest_d2=res["d2"], checksum_digits=ck["product_digits"] if ck else None)
    plan.append("I  Nearest sites: closest pair is sites %d and %d, squared distance %d. Checksum: product "
                "of two %d-digit numbers has %d digits."
                % (res["site_a"], res["site_b"], res["d2"], len(x), ck["product_digits"] if ck else -1))


# --------------------------------------------------------------- campaign

def spoil_line(case, spoil):
    """Information only: would loaded crates spoil on the way?"""
    if "load" not in spoil or "plans" not in spoil:
        return None
    costs = [i["cost"] for i in spoil["plans"][0]["targets"].values() if i]
    if not costs:
        return None
    hours = math.ceil(min(costs) / 60.0)
    by_id = {r[0]: r for r in case["crates"]}
    late = [i for i in spoil["load"] if by_id[i][4] < hours]
    lost = sum(by_id[i][3] for i in late)
    return ("   Nearest target is about %d hour(s) away with all roads open; %d loaded crate(s) would "
            "spoil on the way (value %d)." % (hours, len(late), lost))


def guarded(run, case, plan, name, fn, *args):
    """Call one do_* function. If it crashes, write an ERROR row and go on."""
    try:
        return fn(run, case, plan, *args)
    except Exception as e:
        traceback.print_exc(file=sys.stderr)
        run.rows.append({"case_id": case["case_id"], "tier": case["tier"], "scenario": case["scenario"],
                         "module": name, "algorithm": "(module crashed)", "role": "gate", "size": "",
                         "size2": "", "time_ms": "", "peak_kb": "",
                         "check": "ERROR: %s: %s" % (type(e).__name__, e), "note": ""})
        return None


def run_case(run, case):
    """Runs everything for one case. Returns (summary dict, plan text)."""
    summ = {"case_id": case["case_id"], "tier": case["tier"], "scenario": case["scenario"],
            "story": SCENARIOS.get(case["scenario"], "?"), "status": "ok"}
    plan = ["LIFELINE relief plan - case %s (tier %s, %s)"
            % (case["case_id"], case["tier"], SCENARIOS.get(case["scenario"], "?")), ""]
    problems = V.check_case(case)
    if problems:
        summ["status"] = "rejected"
        summ["problems"] = len(problems)
        plan.append("REJECTED by the validation layer (%d problems):" % len(problems))
        plan += ["  - " + p for p in problems[:15]]
        run.rows.append({"case_id": case["case_id"], "tier": case["tier"], "scenario": case["scenario"],
                         "module": "-", "algorithm": "validation layer", "role": "gate", "size": "",
                         "size2": "", "time_ms": "", "peak_kb": "", "check": "REJECTED",
                         "note": "; ".join(problems[:3])})
        return summ, "\n".join(plan) + "\n"
    spoil = {}
    guarded(run, case, plan, "A", do_inventory, summ, spoil)
    plans = guarded(run, case, plan, "B", do_routes, summ, spoil)
    line = spoil_line(case, spoil)
    if line:
        plan.append(line)
    guarded(run, case, plan, "F", do_cable, summ, plans)
    guarded(run, case, plan, "C", do_scheduling, summ)
    guarded(run, case, plan, "D", do_queue, summ)
    guarded(run, case, plan, "E", do_radio, summ)
    guarded(run, case, plan, "G", do_chains, summ)
    guarded(run, case, plan, "H", do_hard, summ)
    guarded(run, case, plan, "I", do_geometry, summ)
    mine = [r for r in run.rows if r["case_id"] == case["case_id"]]
    bad = [r for r in mine if r["check"] != "ok"]
    summ["rows"] = len(mine)
    summ["checks_failed"] = len(bad)
    if bad:
        summ["status"] = "CHECK FAILED"
        plan.append("")
        plan.append("CHECKS FAILED:")
        for r in bad:
            plan.append("  - %s %s: %s" % (r["module"], r["algorithm"], r["check"]))
    else:
        plan.append("")
        plan.append("All %d runs passed their checks." % len(mine))
    return summ, "\n".join(plan) + "\n"
