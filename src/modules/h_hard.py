"""Module H: the four hard planning questions.

1. Safety rules (3-SAT): DPLL with unit propagation. Baseline: brute force.
2. Rations (subset sum): DP over sums, rows packed in big integers.
   Baselines: plain DP table, brute force (tier S).
3. Tour (shortest closed tour, Manhattan distance): Held-Karp for small n,
   nearest neighbour + 2-opt for big n. Baselines: brute force (tier S),
   plain nearest neighbour.
4. Sensors (vertex cover of size <= k): reductions + bounded search tree,
   with a 2-approximation as the fallback. Baseline: all subsets (tier S).
"""

# ------------------------------------------------------------------ SAT


def brute_force_sat(nv, rules):
    """Try all 2^nv switch settings. rules = (rule_no, l1, l2, l3).
    Returns dict switch -> 0/1, or None."""
    clauses = [r[1:] for r in rules]
    for mask in range(1 << nv):
        ok = True
        for cl in clauses:
            hit = False
            for x in cl:
                bit = (mask >> (abs(x) - 1)) & 1
                if (x > 0 and bit == 1) or (x < 0 and bit == 0):
                    hit = True
                    break
            if not hit:
                ok = False
                break
        if ok:
            return {s: (mask >> (s - 1)) & 1 for s in range(1, nv + 1)}
    return None


def dpll(nv, rules, node_limit=500000):
    """Returns (assignment or None, status, nodes).
    status is "sat", "unsat" or "unknown" (stopped at node_limit)."""
    clauses = [list(r[1:]) for r in rules]
    nodes = [0]

    def simplify(cls, lit):
        """Make `lit` true: drop satisfied clauses, remove -lit from the
        others. Returns None if some clause becomes empty."""
        out = []
        for cl in cls:
            if lit in cl:
                continue
            if -lit in cl:
                cl = [x for x in cl if x != -lit]
                if not cl:
                    return None
            out.append(cl)
        return out

    def solve(cls, assign):
        nodes[0] += 1
        if nodes[0] > node_limit:
            return "unknown", None
        # unit propagation
        while True:
            unit = None
            for cl in cls:
                if len(cl) == 1:
                    unit = cl[0]
                    break
            if unit is None:
                break
            assign = dict(assign)
            assign[abs(unit)] = 1 if unit > 0 else 0
            cls = simplify(cls, unit)
            if cls is None:
                return "unsat", None
        if not cls:
            return "sat", assign
        # branch on the variable that appears most in the shortest clauses
        shortest = min(len(cl) for cl in cls)
        score = {}
        for cl in cls:
            if len(cl) == shortest:
                for x in cl:
                    score[abs(x)] = score.get(abs(x), 0) + 1
        var = max(score, key=lambda v: (score[v], -v))
        for lit in (var, -var):
            nxt = simplify(cls, lit)
            if nxt is None:
                continue
            a2 = dict(assign)
            a2[var] = 1 if lit > 0 else 0
            status, res = solve(nxt, a2)
            if status != "unsat":
                return status, res
        return "unsat", None

    status, assign = solve(clauses, {})
    if status == "sat":
        full = {s: assign.get(s, 0) for s in range(1, nv + 1)}   # free switches: OFF
        return full, "sat", nodes[0]
    return None, status, nodes[0]


# ------------------------------------------------------------ subset sum

def subset_sum_bits(values, target):
    """Which sums can we make? Row i is a big integer whose bit s is 1 if
    sum s can be made with the first i items. One shift and one OR per item
    does the work of a whole table row. Returns the list of item numbers
    (0-based) or None."""
    mask = (1 << (target + 1)) - 1
    rows = [1]
    for v in values:
        prev = rows[-1]
        rows.append((prev | (prev << v)) & mask)
    if not (rows[-1] >> target) & 1:
        return None
    chosen = []
    s = target
    for i in range(len(values), 0, -1):
        if (rows[i - 1] >> s) & 1:
            continue            # we could do it without item i-1
        chosen.append(i - 1)
        s -= values[i - 1]
    chosen.reverse()
    return chosen


def subset_sum_table(values, target):
    """Textbook DP with a table of booleans (one bytearray per item)."""
    n = len(values)
    table = [bytearray(target + 1) for _ in range(n + 1)]
    table[0][0] = 1
    for i in range(1, n + 1):
        v = values[i - 1]
        prev, cur = table[i - 1], table[i]
        for s in range(target + 1):
            if prev[s] or (s >= v and prev[s - v]):
                cur[s] = 1
    if not table[n][target]:
        return None
    chosen = []
    s = target
    for i in range(n, 0, -1):
        if table[i - 1][s]:
            continue
        chosen.append(i - 1)
        s -= values[i - 1]
    chosen.reverse()
    return chosen


def subset_sum_brute(values, target):
    """All 2^n subsets (tier S only)."""
    n = len(values)
    sums = [0]
    for v in values:
        sums = sums + [x + v for x in sums]
    for mask in range(len(sums)):
        if sums[mask] == target:
            return [i for i in range(n) if (mask >> i) & 1]
    return None


# ----------------------------------------------------------------- tour

def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def closed_length(pts, order):
    n = len(order)
    return sum(dist(pts[order[i]], pts[order[(i + 1) % n]]) for i in range(n))


def held_karp(pts):
    """Exact shortest closed tour, O(n^2 * 2^n). Starts and ends at site 0.
    Returns (length, order)."""
    n = len(pts)
    if n == 1:
        return 0, [0]
    m = n - 1                       # sites 1..n-1 are numbered 0..m-1 in the masks
    d = [[dist(pts[i], pts[j]) for j in range(n)] for i in range(n)]
    INF = float("inf")
    size = 1 << m
    best = [None] * size            # best[mask][j]: end at site j+1, visited mask
    parent = [None] * size
    for j in range(m):
        best[1 << j] = {j: d[0][j + 1]}
        parent[1 << j] = {j: -1}
    for mask in range(1, size):
        row = best[mask]
        if row is None:
            continue
        for j, cost in row.items():
            for k in range(m):
                if (mask >> k) & 1:
                    continue
                nm = mask | (1 << k)
                c = cost + d[j + 1][k + 1]
                if best[nm] is None:
                    best[nm] = {}
                    parent[nm] = {}
                if k not in best[nm] or c < best[nm][k]:
                    best[nm][k] = c
                    parent[nm][k] = j
    full = size - 1
    top = INF
    last = 0
    for j, cost in best[full].items():
        c = cost + d[j + 1][0]
        if c < top:
            top = c
            last = j
    order = []
    mask = full
    j = last
    while j != -1:
        order.append(j + 1)
        pj = parent[mask][j]
        mask ^= 1 << j
        j = pj
    order.append(0)
    order.reverse()
    return top, order


def brute_force_tour(pts):
    """Try every order of the other sites ((n-1)! orders). Tier S only."""
    n = len(pts)
    best = [None, None]
    used = [False] * n
    used[0] = True
    path = [0]

    def go(length):
        if best[0] is not None and length >= best[0]:
            return
        if len(path) == n:
            total = length + dist(pts[path[-1]], pts[0])
            if best[0] is None or total < best[0]:
                best[0] = total
                best[1] = list(path)
            return
        for k in range(1, n):
            if not used[k]:
                used[k] = True
                path.append(k)
                go(length + dist(pts[path[-2]], pts[k]))
                path.pop()
                used[k] = False
    go(0)
    return best[0], best[1]


def nearest_neighbour(pts):
    """Always go to the nearest site not visited yet (smallest number wins
    a tie). Returns (length, order)."""
    n = len(pts)
    seen = [False] * n
    order = [0]
    seen[0] = True
    cur = 0
    for _ in range(n - 1):
        best = None
        best_d = None
        for k in range(n):
            if not seen[k]:
                dk = dist(pts[cur], pts[k])
                if best_d is None or dk < best_d:
                    best_d = dk
                    best = k
        seen[best] = True
        order.append(best)
        cur = best
    return closed_length(pts, order), order


def two_opt(pts, order, max_passes=100):
    """Keep reversing a piece of the tour while that makes it shorter."""
    n = len(order)
    order = list(order)
    for _ in range(max_passes):
        improved = False
        for i in range(1, n - 1):
            a, b = pts[order[i - 1]], pts[order[i]]
            for j in range(i + 1, n):
                c = pts[order[j]]
                dd = pts[order[(j + 1) % n]]
                if (i == 1 and j == n - 1):
                    continue
                before = dist(a, b) + dist(c, dd)
                after = dist(a, c) + dist(b, dd)
                if after < before:
                    order[i:j + 1] = order[i:j + 1][::-1]
                    a, b = pts[order[i - 1]], pts[order[i]]
                    improved = True
        if not improved:
            break
    return closed_length(pts, order), order


# --------------------------------------------------------- vertex cover

def cover_brute_force(n, edges):
    """Smallest cover by trying subsets of growing size (tier S only)."""
    masks = [(1 << u) | (1 << v) for u, v in edges]
    for size in range(0, n + 1):
        for mask in range(1 << n):
            if bin(mask).count("1") != size:
                continue
            if all(mask & m for m in masks):
                return [i for i in range(n) if (mask >> i) & 1]
    return list(range(n))


def cover_2approx(edges):
    """Take both ends of every edge not touched yet (a maximal matching).
    Never more than twice the best size."""
    taken = set()
    for u, v in edges:
        if u not in taken and v not in taken:
            taken.add(u)
            taken.add(v)
    return sorted(taken)


def cover_search(n, edges, k, node_limit=200000):
    """Is there a cover with at most k nodes?
    Returns (cover or None, status, nodes). status: "found", "none" (proved)
    or "unknown" (stopped at node_limit)."""
    adj = {}
    for u, v in edges:
        adj.setdefault(u, set()).add(v)
        adj.setdefault(v, set()).add(u)
    nodes = [0]

    def remove(g, x):
        g2 = {a: set(b) for a, b in g.items() if a != x}
        for y in g.get(x, ()):
            g2[y].discard(x)
        return g2

    def solve(g, k, picked):
        nodes[0] += 1
        if nodes[0] > node_limit:
            return "unknown", None
        # reductions
        while True:
            g = {a: b for a, b in g.items() if b}      # forget isolated nodes
            if not g:
                return "found", picked
            if k <= 0:
                return "none", None
            rule = None
            for a, nb in g.items():
                if len(nb) > k:                 # must be in the cover
                    rule = a
                    break
                if len(nb) == 1:                # take its only neighbour
                    rule = next(iter(nb))
                    break
            if rule is None:
                break
            g = remove(g, rule)
            picked = picked + [rule]
            k -= 1
        edges_left = sum(len(b) for b in g.values()) // 2
        max_deg = max(len(b) for b in g.values())
        if edges_left > k * max_deg:
            return "none", None
        # branch on a node of maximum degree: it is in the cover, or all
        # its neighbours are
        v = max(g, key=lambda a: (len(g[a]), -a))
        status, res = solve(remove(g, v), k - 1, picked + [v])
        if status != "none":
            return status, res
        nb = list(g[v])
        if len(nb) <= k:
            g2 = g
            for y in nb:
                g2 = remove(g2, y)
            status, res = solve(g2, k - len(nb), picked + nb)
            if status != "none":
                return status, res
        return "none", None

    status, res = solve(adj, k, [])
    if status == "found":
        return sorted(res), "found", nodes[0]
    return None, status, nodes[0]


def smallest_cover(n, edges, node_limit=200000):
    """Smallest k that works (tier S, to check the claims)."""
    for k in range(0, n + 1):
        cover, status, _ = cover_search(n, edges, k, node_limit)
        if status == "found":
            return cover
    return list(range(n))


# ---------------------------------------------------------- entry point

def solve_hard_questions(case, hk_limit=16, sat_limit=500000, cover_limit=200000):
    """Engine entry point. Returns one dictionary with all four answers."""
    out = {}
    # safety rules
    nv = case["safety_vars"]
    assign, status, nodes = dpll(nv, case["rules"], sat_limit)
    out["safety"] = {"assignment": assign, "status": status, "nodes": nodes}
    # rations
    vals = [r[1] for r in case["rations"]]
    chosen = subset_sum_bits(vals, case["rations_target"])
    out["rations"] = {"items": chosen}
    # tour
    pts = [(r[1], r[2]) for r in case["sites"]]
    nn_len, nn_order = nearest_neighbour(pts)
    if len(pts) <= hk_limit:
        length, order = held_karp(pts)
        method = "held-karp (exact)"
    else:
        length, order = two_opt(pts, nn_order)
        method = "nearest neighbour + 2-opt"
    out["tour"] = {"length": length, "order": order, "method": method,
                   "nn_length": nn_len}
    # sensors
    n = case["sensor_nodes"]
    k = case["sensor_k"]
    edges = [tuple(e) for e in case["sensor_edges"]]
    cover, status, nodes = cover_search(n, edges, k, cover_limit)
    approx = cover_2approx(edges)
    if cover is None and status == "unknown":
        # could not decide in time: report the 2-approximation honestly
        out["sensors"] = {"cover": approx, "status": "approx", "nodes": nodes,
                          "approx_size": len(approx)}
    else:
        out["sensors"] = {"cover": cover, "status": status, "nodes": nodes,
                          "approx_size": len(approx)}
    return out
