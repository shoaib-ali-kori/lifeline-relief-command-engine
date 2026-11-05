"""Validator for cases.xlsx (project Section 4, checks V1 to V8).

It does not trust any field: everything is recomputed from the sheets.
It does not import the generator, so the two programs check each other.

    python validator/validate.py cases.xlsx            # all 50 cases
    python validator/validate.py file.xlsx --single    # a small test file

Prints PASS or the broken rules for every case. Exit code 0 only if all pass.
"""
import heapq
import re
import sys
from bisect import bisect_left, bisect_right
from collections import defaultdict, deque
from itertools import permutations

from openpyxl import load_workbook

SEED = 51

HEADERS = {
    "cases": ["case_id", "group_seed", "case_no", "tier", "scenario", "capacity", "target_0",
              "target_1", "target_2", "edit_bound", "tour_length", "sensor_nodes", "sensor_k",
              "safety_vars", "rations_target"],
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
TEXT_COLS = {("locations", "type"), ("radio_log", "text"), ("radio_patterns", "pattern"),
             ("radio_reports", "report_a"), ("radio_reports", "report_b"), ("cases", "tier"),
             ("cases", "case_id")}
ALPHABET = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")

# sizes per tier (low, high); tier X uses the L ranges unless a trap says otherwise
R = {
    "crates": {"S": (8, 20), "M": (40, 200), "L": (500, 1500)},
    "V": {"S": (6, 12), "M": (30, 150), "L": (500, 2000)},
    "log": {"S": (200, 500), "M": (2000, 10000), "L": (20000, 100000)},
    "report": {"S": (10, 30), "M": (30, 150), "L": (200, 1000)},
    "windows": {"S": (8, 20), "M": (50, 300), "L": (1000, 3000)},
    "alarms": {"S": (10, 40), "M": (200, 1000), "L": (2000, 5000)},
    "sites": {"S": (5, 9), "M": (10, 16), "L": (200, 500)},
    "stages": {"S": (4, 8), "M": (15, 60), "L": (100, 300)},
    "drum": {"S": (5, 14), "M": (40, 200), "L": (500, 2000)},
    "sensors": {"S": (6, 14), "M": (20, 40), "L": (100, 400)},
    "switches": {"S": (6, 15), "M": (20, 50), "L": (20, 50)},
    "rations": {"S": (8, 20), "M": (24, 40), "L": (50, 100)},
}


def rng_for(what, tier, k):
    t = "L" if tier == "X" else tier
    lo, hi = R[what][t]
    if k == 46 and what == "crates":
        return 1500, 3000
    if k == 47 and what == "crates":
        return 12, 60
    if k == 48 and what == "V":
        return 1500, 3000
    if k == 49 and what == "log":
        return 50000, 100000
    return lo, hi


# --------------------------------------------------------------- small helpers
def tier_of(k):
    return "S" if k < 20 else "M" if k < 40 else "L" if k < 46 else "X"


def study_of(k):
    return (k % 6) + 1


def bfs(V, roads, closed=frozenset()):
    adj = [[] for _ in range(V)]
    for no, (u, v, _, _) in roads.items():
        if no not in closed:
            adj[u].append(v)
            adj[v].append(u)
    dist = {0: 0}
    q = deque([0])
    while q:
        x = q.popleft()
        for y in adj[x]:
            if y not in dist:
                dist[y] = dist[x] + 1
                q.append(y)
    return dist


def route_costs(V, roads, pen):
    """(cheapest cost, cheapest cost among fewest-roads routes) per location."""
    adj = [[] for _ in range(V)]
    for u, v, m, _ in roads.values():
        adj[u].append((v, m + pen[v]))
        adj[v].append((u, m + pen[u]))
    INF = float("inf")
    dist = [INF] * V
    dist[0] = 0
    h = [(0, 0)]
    while h:
        d, u = heapq.heappop(h)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(h, (d + w, v))
    hops = [-1] * V
    hops[0] = 0
    best = [INF] * V
    best[0] = 0
    order = [0]
    for u in order:
        for v, w in adj[u]:
            if hops[v] == -1:
                hops[v] = hops[u] + 1
                order.append(v)
            if hops[v] == hops[u] + 1:
                best[v] = min(best[v], best[u] + w)
    return dist, best


def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        prev = cur
    return prev[-1]


def occurrences(text, p):
    c, i = 0, text.find(p)
    while i != -1:
        c += 1
        i = text.find(p, i + 1)
    return c


def knap(ws, vs, cap):
    best = [0] * (cap + 1)
    for w, v in zip(ws, vs):
        for c in range(cap, w - 1, -1):
            best[c] = max(best[c], best[c - w] + v)
    return best[cap]


def greedy_knap(ws, vs, cap):
    left, tot = cap, 0
    for i in sorted(range(len(ws)), key=lambda i: (-vs[i] / ws[i], i)):
        if ws[i] <= left:
            left -= ws[i]
            tot += vs[i]
    return tot


def interval_opt(wins):
    """(most compatible windows, best total value) with dynamic programming."""
    w = sorted(wins, key=lambda x: (x[1], x[0]))
    fins = [x[1] for x in w]
    cnt = [0] * (len(w) + 1)
    val = [0] * (len(w) + 1)
    for i, (s, f, v) in enumerate(w, 1):
        p = bisect_right(fins, s, 0, i - 1)          # windows that end at or before s
        cnt[i] = max(cnt[i - 1], cnt[p] + 1)
        val[i] = max(val[i - 1], val[p] + v)
    return cnt[-1], val[-1]


def drum_opt(prices):
    best = [0] * (len(prices) + 1)
    for n in range(1, len(prices) + 1):
        best[n] = max(prices[j - 1] + best[n - j] for j in range(1, n + 1))
    return best[-1]


def tour_len(sites, order):
    n = len(order)
    return sum(abs(sites[order[i]][0] - sites[order[(i + 1) % n]][0]) +
               abs(sites[order[i]][1] - sites[order[(i + 1) % n]][1]) for i in range(n))


def nn_tour(sites, high):
    n = len(sites)
    d = lambda a, b: abs(sites[a][0] - sites[b][0]) + abs(sites[a][1] - sites[b][1])
    seen = {0}
    t = [0]
    while len(t) < n:
        cur = t[-1]
        cand = [j for j in range(n) if j not in seen]
        m = min(d(cur, j) for j in cand)
        ties = [j for j in cand if d(cur, j) == m]
        nxt = max(ties) if high else min(ties)
        seen.add(nxt)
        t.append(nxt)
    return t


def min_cover(n, edges):
    masks = [(1 << u) | (1 << v) for u, v in edges]
    best = n
    for s in range(1 << n):
        c = bin(s).count("1")
        if c < best and all(s & m for m in masks):
            best = c
    return best


def lit_true(l, assign):
    return assign[abs(l)] == (1 if l > 0 else 0)


# ------------------------------------------------------------------- loading
def load(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    names = wb.sheetnames
    sheets, headers = {}, {}
    for n in names:
        it = wb[n].iter_rows(values_only=True)
        hdr = next(it, None)
        headers[n] = list(hdr) if hdr else []
        sheets[n] = [list(r) for r in it]
    return names, headers, sheets


def by_case(rows):
    d = defaultdict(list)
    for r in rows:
        d[r[0]].append(r)
    return d


# -------------------------------------------------------------------- checks
def check_structure(names, headers, sheets, single):
    """V1: sheets, headers, ids, formats, sorting. Returns (global problems)."""
    P = []
    if names != list(HEADERS):
        P.append("V1 sheets are not exactly the 20 required, in order")
        return P
    for n, h in HEADERS.items():
        if headers[n] != h:
            P.append(f"V1 header of sheet '{n}' is wrong")
    if P:
        return P
    for n, rows in sheets.items():
        h = HEADERS[n]
        bad_type = bad_order = 0
        last = None
        for r in rows:
            if len(r) != len(h) or any(v is None for v in r):
                P.append(f"V1 sheet '{n}' has an empty or short row")
                break
            for col, v in zip(h, r):
                if col == "case_id" or (n, col) in TEXT_COLS:
                    if not isinstance(v, str) or not v.isascii() or v.startswith("="):
                        bad_type += 1
                elif not isinstance(v, int) or isinstance(v, bool):
                    bad_type += 1
            key = (r[0], r[1] if not isinstance(r[1], str) else r[1])
            if last is not None and key < last:
                bad_order += 1
            last = key
        if bad_type:
            P.append(f"V1 sheet '{n}' has {bad_type} cells that are not integers / plain ASCII text")
        if bad_order:
            P.append(f"V1 sheet '{n}' is not sorted by case_id then second column")
    ids = [r[0] for r in sheets["cases"]]
    if any(not re.fullmatch(rf"{SEED}-\d\d", str(i)) for i in ids):
        P.append("V1 a case_id is not in the form seed-NN")
    if len(set(ids)) != len(ids):
        P.append("V1 repeated case_id")
    if not single and (len(ids) != 50 or set(ids) != {f"{SEED}-{k:02d}" for k in range(50)}):
        P.append("V1 the workbook does not hold exactly the 50 case_ids")
    for n, rows in sheets.items():
        extra = {r[0] for r in rows} - set(ids)
        if extra:
            P.append(f"V1 sheet '{n}' has case_ids that are not in 'cases'")
    return P


def check_case(c, S, store):
    """All per-case checks. c is the row of the cases sheet (a dict)."""
    P = []
    cid, k = c["case_id"], c["case_no"]
    tier, study = tier_of(k), study_of(k)
    if re.fullmatch(rf"{SEED}-\d\d", cid) and int(cid[-2:]) != k:
        P.append("V1 case_no does not match case_id")
    if c["group_seed"] != SEED:
        P.append("V1 group_seed is wrong")
    if c["tier"] != tier or c["scenario"] != study:
        P.append("V1 wrong tier or scenario for this case_no")

    cr, lo, ro, wv = S["crates"], S["locations"], S["roads"], S["waves"]
    ws = [r[3] for r in cr]
    vs = [r[4] for r in cr]
    n = len(cr)

    # ---------------- crates (V2, V3) ----------------
    a, b = rng_for("crates", tier, k)
    if not a <= n <= b: P.append(f"V2 crate count {n} outside {a}..{b}")
    if [r[1] for r in cr] != list(range(1, n + 1)): P.append("V3 crate_id not 1..n")
    if any(not 0 <= r[2] <= 4 for r in cr): P.append("V2 crate cat outside 0..4")
    if any(not 1 <= w <= 20 for w in ws): P.append("V2 crate weight outside 1..20")
    if any(not 10 <= v <= 100 for v in vs): P.append("V2 crate value outside 10..100")
    if any(not 0 <= r[5] <= 999 for r in cr): P.append("V2 crate expiry outside 0..999")
    ser = [r[6] for r in cr]
    if len(set(ser)) != n or any(not 10_000_000 <= s <= 99_999_999 for s in ser):
        P.append("V2 serials must be distinct 8-digit numbers")
    tw = sum(ws)
    cap = c["capacity"]
    if not (cap >= 1 and 0.10 * tw <= cap <= 0.70 * tw): P.append("V2 capacity not 10%..70% of total weight")

    # ---------------- locations / roads (V2, V3, V4) ----------------
    V, E = len(lo), len(ro)
    a, b = rng_for("V", tier, k)
    if not a <= V <= b: P.append(f"V2 location count {V} outside {a}..{b}")
    if [r[1] for r in lo] != list(range(V)): P.append("V3 loc_id not 0..V-1")
    typ = {r[1]: r[2] for r in lo}
    pen = [r[3] for r in sorted(lo, key=lambda r: r[1])]
    if any(t not in ("D", "S", "H", "J") for t in typ.values()): P.append("V2 bad location type")
    if any(p not in (0, 1, 2, 4, 6) for p in pen): P.append("V2 penalty not in {0,1,2,4,6}")
    if typ.get(0) != "D" or (pen and pen[0] != 0): P.append("V2 location 0 must be type D with penalty 0")
    if "S" not in typ.values() or "H" not in typ.values(): P.append("V2 need at least one S and one H")
    if not V - 1 <= E <= 3 * V: P.append(f"V2 road count {E} outside V-1..3V")
    if [r[1] for r in ro] != list(range(E)): P.append("V3 road_no not 0..E-1")
    roads = {r[1]: (r[2], r[3], r[4], r[5]) for r in ro}
    ends_ok = all(0 <= u < v < V for (u, v, _, _) in roads.values())
    if not ends_ok: P.append("V3 a road has u >= v or an end that is not a location")
    if len({(u, v) for (u, v, _, _) in roads.values()}) != E: P.append("V3 repeated road pair")
    if any(not (1 <= m <= 60 and 1 <= cb <= 100) for (_, _, m, cb) in roads.values()):
        P.append("V2 minutes outside 1..60 or cable outside 1..100")
    connected = False
    if ends_ok and V:
        reach = bfs(V, roads)
        connected = len(reach) == V
        if not connected: P.append("V4 network is not connected before closures")

    # ---------------- waves (V2, V3, V4) ----------------
    wl = defaultdict(list)
    for r in wv:
        wl[r[1]].append(r[2])
    closed_all = [r[2] for r in wv]
    if len(set(closed_all)) != len(closed_all): P.append("V4 waves are not disjoint")
    if any(x not in roads for x in closed_all): P.append("V3 a wave road does not exist")
    if sorted(wl) != list(range(1, len(wl) + 1)) or not 2 <= len(wl) <= 5: P.append("V2 waves must be numbered 1..w with 2 <= w <= 5")
    if any(not 1 <= len(x) <= max(1, E // 4) for x in wl.values()): P.append("V4 a wave is bigger than max(1, E/4) roads")

    # ---------------- targets ----------------
    t = [c["target_0"], c["target_1"], c["target_2"]]
    if len(set(t)) != 3 or any(x == 0 or typ.get(x) not in ("S", "H") for x in t):
        P.append("V3 targets must be three distinct shelters or hospitals, not the HQ")

    # ---------------- radio (V2, V5) ----------------
    log_rows = sorted(S["radio_log"], key=lambda r: r[1])
    if [r[1] for r in log_rows] != list(range(1, len(log_rows) + 1)): P.append("V5 log parts are not numbered 1,2,3...")
    log = "".join(r[2] for r in log_rows)
    if any(len(r[2]) > 10000 for r in log_rows): P.append("V5 a log part is longer than 10,000 symbols")
    if not set(log) <= ALPHABET: P.append("V2 log has symbols outside the 38-symbol alphabet")
    a, b = rng_for("log", tier, k)
    if not a <= len(log) <= b: P.append(f"V2 log length {len(log)} outside {a}..{b}")
    pats = sorted(S["radio_patterns"], key=lambda r: r[1])
    if [r[1] for r in pats] != list(range(6)) or [len(r[2]) for r in pats] != [2, 4, 8, 12, 20, 40]:
        P.append("V2 patterns must be numbered 0..5 with lengths 2,4,8,12,20,40")
    else:
        counts = [occurrences(log, r[2]) for r in pats]
        if counts != [r[3] for r in pats]: P.append("V5 a pattern count is wrong")
        if sum(1 for x in counts if x > 0) < 2 or all(x > 0 for x in counts):
            P.append("V2 need at least two patterns that occur and one that does not")
    rep = S["radio_reports"]
    if len(rep) != 1: P.append("V2 need exactly one report pair")
    else:
        ra, rb = rep[0][1], rep[0][2]
        a, b = rng_for("report", tier, k)
        if not (a <= len(ra) <= b and a <= len(rb) <= b and set(ra + rb) <= ALPHABET): P.append("V2 report length or alphabet")
        true = edit_distance(ra, rb)
        if not true <= c["edit_bound"] <= len(ra) + len(rb): P.append(f"V5 edit_bound {c['edit_bound']} is not in [{true}, len(a)+len(b)]")

    # ---------------- windows (V2, V3) ----------------
    wr = S["windows"]
    a, b = rng_for("windows", tier, k)
    if not a <= len(wr) <= b: P.append("V2 window count out of range")
    if [r[1] for r in wr] != list(range(1, len(wr) + 1)): P.append("V3 window_id not 1..n")
    wins = [(r[2], r[3], r[4]) for r in wr]
    if any(not (0 <= s < f <= 1440 and 5 <= f - s <= 480 and 1 <= v <= 100) for s, f, v in wins):
        P.append("V2 a window breaks start/finish/duration/value limits")
    if len(wins) >= 8:
        starts = defaultdict(int)
        for s, f, _ in wins: starts[s] += 1
        touching = sum(starts.get(f, 0) for _, f, _ in wins)
        if touching < 2: P.append("V2 with 8+ windows at least two pairs must touch")

    # ---------------- incidents ----------------
    ir = S["incidents"]
    a, b = rng_for("alarms", tier, k)
    if not a <= len(ir) <= b: P.append("V2 alarm count out of range")
    if [r[1] for r in ir] != list(range(1, len(ir) + 1)): P.append("V3 alarm_id not 1..n")
    ticks = [r[2] for r in ir]
    prios = [r[3] for r in ir]
    if not ticks or ticks[0] != 0 or any(x > y for x, y in zip(ticks, ticks[1:])): P.append("V2 ticks must start at 0 and never decrease")
    if any(not 1 <= p <= 10 for p in prios): P.append("V2 priority outside 1..10")
    if tier != "S" and ticks:
        rate = len(ir) / (ticks[-1] + 1)
        if not 1.2 <= rate <= 1.8: P.append(f"V2 alarms per tick {rate:.2f} outside 1.2..1.8")
        if len(set(prios)) < 6 or 1 not in prios: P.append("V2 need 6+ distinct priorities including 1")

    # ---------------- sites / tour (V6) ----------------
    sr = S["sites"]
    a, b = rng_for("sites", tier, k)
    if not a <= len(sr) <= b: P.append("V2 relief site count out of range")
    if [r[1] for r in sr] != list(range(len(sr))): P.append("V3 site_no not 0..n-1")
    sites = [(r[2], r[3]) for r in sr]
    if any(not (0 <= x <= 999 and 0 <= y <= 999) for x, y in sites) or len(set(sites)) != len(sites):
        P.append("V2 site coordinates outside 0..999 or two sites equal")
    order = [r[2] for r in sorted(S["tour"], key=lambda r: r[1])]
    tour_ok = [r[1] for r in S["tour"]] == list(range(len(sr))) and sorted(order) == list(range(len(sr))) and order[:1] == [0]
    if not tour_ok:
        P.append("V6 planted tour is not a permutation of all sites starting at site 0")
    else:
        L = tour_len(sites, order)
        if L != c["tour_length"]: P.append(f"V6 tour_length {c['tour_length']} but the planted tour measures {L}")
        if tier in ("L", "X") and len(sites) > 2:
            nn = min(tour_len(sites, nn_tour(sites, False)), tour_len(sites, nn_tour(sites, True)))
            if c["tour_length"] > nn: P.append("V6 planted tour is longer than the nearest-site tour")

    # ---------------- pipeline / drum ----------------
    pd = S["pipeline_dims"]
    a, b = rng_for("stages", tier, k)
    if [r[1] for r in pd] != list(range(len(pd))) or not a + 1 <= len(pd) <= b + 1: P.append("V2 pipeline dims count or idx wrong")
    if any(not 2 <= r[2] <= 100 for r in pd): P.append("V2 pipeline dim outside 2..100")
    dr = S["drum_prices"]
    a, b = rng_for("drum", tier, k)
    if [r[1] for r in dr] != list(range(1, len(dr) + 1)) or not a <= len(dr) <= b: P.append("V2 drum length list wrong")
    prices = [r[2] for r in dr]
    if any(not 1 <= p <= 500 for p in prices): P.append("V2 drum price outside 1..500")
    if len({p / j for j, p in enumerate(prices, 1)}) < 2: P.append("V2 drum prices are all proportional to length")

    # ---------------- sensors (V6) ----------------
    ns, kk = c["sensor_nodes"], c["sensor_k"]
    a, b = rng_for("sensors", tier, k)
    edges = [(r[1], r[2]) for r in S["sensor_edges"]]
    if not a <= ns <= b: P.append("V2 sensor node count out of range")
    if any(not 0 <= u < v < ns for u, v in edges) or len(set(edges)) != len(edges): P.append("V3 sensor edge invalid or repeated")
    if len(edges) < ns - 1: P.append("V2 fewer than n-1 sensor edges")
    cover = [r[1] for r in S["sensor_cover"]]
    if len(set(cover)) != len(cover) or len(cover) != kk or not 2 <= kk <= ns // 2 or any(not 0 <= x < ns for x in cover):
        P.append("V6 planted cover is not sensor_k distinct nodes with 2 <= k <= n/2")
    elif any(u not in cover and v not in cover for u, v in edges):
        P.append("V6 planted cover misses a sensor edge")

    # ---------------- safety (V6) ----------------
    nv = c["safety_vars"]
    a, b = rng_for("switches", tier, k)
    rules = [(r[2], r[3], r[4]) for r in S["safety_rules"]]
    planted = {r[1]: r[2] for r in S["safety_planted"]}
    if not a <= nv <= b: P.append("V2 safety_vars out of range")
    if [r[1] for r in S["safety_rules"]] != list(range(1, len(rules) + 1)): P.append("V3 rule_no not 1..m")
    if sorted(planted) != list(range(1, nv + 1)) or any(v not in (0, 1) for v in planted.values()):
        P.append("V6 planted switches must be 1..safety_vars with value 0 or 1")
    else:
        bad_shape = any(0 in r or len({abs(x) for x in r}) != 3 or any(abs(x) > nv for x in r) for r in rules)
        if bad_shape: P.append("V2 a rule is not three non-zero literals on three different switches")
        elif any(not any(lit_true(l, planted) for l in r) for r in rules): P.append("V6 planted assignment breaks a safety rule")
    ratio = len(rules) / nv if nv else 0
    if not 2.0 <= ratio <= 6.0: P.append(f"V2 rules per switch {ratio:.2f} outside 2.0..6.0")

    # ---------------- rations (V6) ----------------
    rr = S["rations"]
    a, b = rng_for("rations", tier, k)
    if not a <= len(rr) <= b or [r[1] for r in rr] != list(range(len(rr))): P.append("V2 ration items count or numbering wrong")
    if any(not 1 <= r[2] <= 1000 for r in rr) or any(r[3] not in (0, 1) for r in rr): P.append("V2 ration value or planted flag wrong")
    tot = sum(r[2] for r in rr if r[3] == 1)
    if tot <= 0 or tot != c["rations_target"]: P.append("V6 planted rations do not add up to rations_target")

    # ---------------- claims on tier S (V5) ----------------
    cl = S["claims"]
    if tier == "S":
        if len(cl) != 1: P.append("V5 tier S case needs exactly one claims row")
        elif tour_ok and connected:
            row = cl[0]
            wc, wvv = interval_opt(wins)
            mine = [knap(ws, vs, cap), wc, wvv, drum_opt(prices), None, min_cover(ns, edges)]
            if len(sites) <= 9:
                best = min(tour_len(sites, (0,) + p) for p in permutations(range(1, len(sites))))
                mine[4] = best
            names = ["cargo_opt", "window_count_opt", "window_value_opt", "drum_opt", "tour_opt", "cover_min"]
            for nm, got, want in zip(names, row[1:], mine):
                if want is not None and got != want:
                    P.append(f"V5 claim {nm} is {got}, recomputed {want}")
    elif cl:
        P.append("V5 claims row on a case that is not tier S")

    # ---------------- signature rules (V7) ----------------
    if k <= 45 and connected and ends_ok:
        cats = [r[2] for r in cr]
        sh = lambda s: sum(1 for x in cats if x in s) / n
        deg = [0] * V
        for u, v, _, _ in roads.values(): deg[u] += 1; deg[v] += 1
        avg = 2 * E / V
        if study == 1:
            if not 2.2 <= avg <= 3.2: P.append(f"V7 average degree {avg:.2f} outside 2.2..3.2")
            if sum(1 for p in pen if p >= 2) < 0.4 * V: P.append("V7 fewer than 40% of locations have penalty >= 2")
            if len(wl) < 3: P.append("V7 fewer than 3 waves")
            if sh({0, 1}) < 0.55: P.append("V7 food+water crates below 55%")
        if study == 2:
            if not 2.0 <= avg <= 2.6: P.append(f"V7 average degree {avg:.2f} outside 2.0..2.6")
            if sh({2, 3}) < 0.45: P.append("V7 medicine+tool crates below 45%")
            if prios and sum(prios) / len(prios) < 6.0: P.append("V7 mean alarm priority below 6.0")
        if study == 3:
            if sum(1 for x in typ.values() if x == "S") < 0.25 * V: P.append("V7 fewer than 25% shelters")
            if len(wl) < 3: P.append("V7 fewer than 3 waves")
            if wins:
                st = sorted(w[0] for w in wins); fi = sorted(w[1] for w in wins)
                tot_ov = sum((len(wins) - 1) - bisect_right(fi, s) - (len(wins) - bisect_left(st, f)) for s, f, _ in wins)
                if tot_ov / len(wins) < 2.0: P.append("V7 windows overlap fewer than 2 others on average")
            if len(set(log)) < 30: P.append("V7 log uses fewer than 30 symbols")
        if study == 4:
            if avg < 3.5: P.append(f"V7 average degree {avg:.2f} below 3.5")
            if tier != "S" and ticks and len(ir) / (ticks[-1] + 1) < 1.5: P.append("V7 fewer than 1.5 alarms per tick")
            if sh({4}) < 0.10: P.append("V7 rare crates below 10%")
        if study == 5:
            if avg > 2.4 or max(deg) > 4: P.append("V7 corridor: average degree above 2.4 or a location with more than 4 roads")
            if max(reach.values()) < V // 4: P.append("V7 farthest location is closer than floor(V/4) roads")
            if len(wl) < 3: P.append("V7 fewer than 3 waves")
            after = bfs(V, roads, frozenset(closed_all))
            if all(x in after for x in t): P.append("V7 the waves do not cut off any target")
        if study == 6:
            if sh({1, 2}) < 0.55: P.append("V7 medicine+water crates below 55%")
            if sum(1 for r in cr if r[5] <= 300) < n / 2: P.append("V7 fewer than half the crates expire by hour 300")
            if log and max(log.count(ch) for ch in set(log)) < 0.25 * len(log): P.append("V7 no symbol is 25% of the log")

    # ---------------- traps (V8) ----------------
    if k == 46 and cr:
        seqs = [vs, ws, [r[5] for r in cr], ser, [v / w for v, w in zip(vs, ws)]]
        mono = sum(1 for s in seqs if all(x <= y for x, y in zip(s, s[1:])) or all(x >= y for x, y in zip(s, s[1:])))
        if mono < 3: P.append(f"V8 only {mono} fields are monotone in crate_id order (need 3)")
    if k == 47 and cr and 0 < cap < 5000:
        if greedy_knap(ws, vs, cap) > 0.6 * knap(ws, vs, cap): P.append("V8 value-per-kg greedy reaches more than 60% of the best")
    if k == 48 and connected and ends_ok:
        d1 = max(bfs_all_far(V, roads))
        dist, best = route_costs(V, roads, pen)
        if d1 < 500: P.append("V8 longest distance is below 500 roads")
        if not any(best[x] >= 1.5 * dist[x] for x in t): P.append("V8 no target where fewest-roads routes cost 1.5x the cheapest")
    if k == 49 and log:
        n_log = len(log)
        if not 50000 <= n_log <= 100000: P.append("V8 log must have 50,000..100,000 symbols")
        rep_best = 0
        for blk in range(1, 9):
            rep_best = max(rep_best, sum(1 for i in range(blk, n_log) if log[i] == log[i - blk]) / n_log)
        if rep_best < 0.90: P.append("V8 less than 90% of the log repeats one block of 8 or fewer symbols")
        near = 0
        for r in pats:
            p = r[2]
            m = len(p)
            pref = occurrences(log, p[:-1])
            if pref >= 0.5 * (n_log - m + 1): near += 1
        if near < 4: P.append(f"V8 only {near} patterns have a prefix matching at half of all start positions (need 4)")

    store[cid] = {"V": V, "roads": roads, "pen": pen, "typ": typ, "targets": t, "ws": ws, "vs": vs, "cap": cap,
                  "ratio": ratio, "connected": connected and ends_ok, "tier": tier}
    return P


def bfs_all_far(V, roads):
    """Longest distance between any two locations in roads (double sweep on a
    connected graph is not exact, so run BFS from a few far nodes)."""
    adj = [[] for _ in range(V)]
    for u, v, _, _ in roads.values():
        adj[u].append(v); adj[v].append(u)

    def sweep(s):
        d = {s: 0}; q = deque([s])
        while q:
            x = q.popleft()
            for y in adj[x]:
                if y not in d:
                    d[y] = d[x] + 1; q.append(y)
        far = max(d, key=d.get)
        return far, d[far]

    a, _ = sweep(0)
    b, d1 = sweep(a)
    _, d2 = sweep(b)
    return [d1, d2]


def check_variety(store, sheets):
    """V7 variety rules over the whole workbook."""
    P = []
    S_cases = [c for c, v in store.items() if v["tier"] == "S" and v["connected"]]
    g = sum(1 for c in S_cases if store[c]["cap"] and greedy_knap(store[c]["ws"], store[c]["vs"], store[c]["cap"]) < knap(store[c]["ws"], store[c]["vs"], store[c]["cap"]))
    if g < 5: P.append(f"V7 variety 1: value-per-kg greedy is not optimal in only {g} tier S cases (need 5)")
    d = 0
    for c in S_cases:
        v = store[c]
        dist, best = route_costs(v["V"], v["roads"], v["pen"])
        if any(best[x] > dist[x] for x in v["targets"] if x < v["V"]):
            d += 1
    if d < 5: P.append(f"V7 variety 2: fewest-roads route costs more than cheapest in only {d} tier S cases (need 5)")
    ML = [(c, store[c]["ratio"]) for c in store if tier_of(int(c[-2:])) in ("M", "L")]
    if ML:
        if any(not 2.5 <= r <= 6.0 for _, r in ML): P.append("V7 variety 3: a tier M/L case has rules per switch outside 2.5..6.0")
        if sum(1 for _, r in ML if r < 3.5) < 5: P.append("V7 variety 3: fewer than 5 cases below 3.5")
        if sum(1 for _, r in ML if 3.5 <= r <= 4.8) < 8: P.append("V7 variety 3: fewer than 8 cases from 3.5 to 4.8")
        if sum(1 for _, r in ML if r > 4.8) < 5: P.append("V7 variety 3: fewer than 5 cases above 4.8")
    for name, rows in sheets.items():
        if name in ("cases", "claims", "radio_reports"):
            continue
        seen = {}
        for cid, rs in by_case(rows).items():
            if len(rs) < 8 and name != "radio_log":
                continue
            sig = tuple(tuple(r[1:]) for r in rs)
            if sig in seen:
                P.append(f"V7 variety 4: cases {seen[sig]} and {cid} are equal in module '{name}'")
            seen[sig] = cid
    return P


def validate(path, single=False):
    names, headers, sheets = load(path)
    glob = check_structure(names, headers, sheets, single)
    results = {}
    if any(p.startswith("V1 sheets") or p.startswith("V1 header") for p in glob):
        return glob, results
    grouped = {n: by_case(rows) for n, rows in sheets.items()}
    store = {}
    for row in sheets["cases"]:
        c = dict(zip(HEADERS["cases"], row))
        S = {n: grouped[n].get(c["case_id"], []) for n in HEADERS if n != "cases"}
        try:
            results[c["case_id"]] = check_case(c, S, store)
        except Exception as e:           # a broken file should be rejected, not crash
            results[c["case_id"]] = [f"V1 case could not be read ({type(e).__name__}: {e})"]
    if not single:
        glob += check_variety(store, sheets)
    return glob, results


def main():
    path = sys.argv[1]
    single = "--single" in sys.argv
    glob, results = validate(path, single)
    for cid in sorted(results):
        if results[cid]:
            print(f"{cid}  FAIL")
            for p in results[cid]:
                print("      -", p)
        else:
            print(f"{cid}  PASS")
    for p in glob:
        print("GLOBAL  -", p)
    ok = not glob and all(not v for v in results.values())
    print("RESULT:", "PASS" if ok else "FAIL", f"({sum(1 for v in results.values() if not v)}/{len(results)} cases pass)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
