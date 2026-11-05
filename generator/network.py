"""Locations, roads, closure waves and the three targets of a case.

Map styles:
  * geometric map (studies 1, 2, 3, 4, 6): random points, each new point is
    joined to its nearest earlier point (so it is connected), then the
    shortest unused pairs are added until we reach E roads.
  * corridor map (study 5): one long highway with a few short skips.
  * trap 48: a normal map + a tiny "gadget" where the fewest-roads route is
    much more expensive than the cheapest one + a very long tail road.
"""
import heapq
import math
from collections import deque

import numpy as np

from common import make_rng, scenario_of, size_range, tier_of

E_FACTOR = {
    1: (1.15, 1.55),   # average degree 2.3 .. 3.1  (brief: 2.2 .. 3.2)
    2: (1.05, 1.28),   # 2.1 .. 2.56                 (brief: 2.0 .. 2.6)
    3: (1.20, 1.60),
    4: (1.80, 3.00),   # >= 3.6                      (brief: >= 3.5)
    6: (1.20, 1.70),
}
PENALTY_VALUES = [0, 1, 2, 4, 6]


def pick_edge_count(rng, V, study):
    lo, hi = E_FACTOR[study]
    E = rng.randint(math.ceil(lo * V), math.floor(hi * V))
    E = min(E, 3 * V, V * (V - 1) // 2)
    return max(E, V - 1)


def geometric_map(rng, V, E):
    r = np.random.default_rng(rng.getrandbits(32))
    xs = r.integers(0, 1000, V)
    ys = r.integers(0, 1000, V)
    edges = set()
    for i in range(1, V):
        d = (xs[:i] - xs[i]) ** 2 + (ys[:i] - ys[i]) ** 2
        edges.add((int(np.argmin(d)), i))
    need = E - len(edges)
    if need > 0:
        iu, ju = np.triu_indices(V, 1)
        d = (xs[iu] - xs[ju]) ** 2 + (ys[iu] - ys[ju]) ** 2
        order = np.argsort(d, kind="stable")
        for limit in (6 * need + 2 * V, len(order)):
            cand = []
            for o in order[:limit]:
                p = (int(iu[o]), int(ju[o]))
                if p not in edges:
                    cand.append(p)
            if len(cand) >= need:
                break
        edges |= set(rng.sample(cand, need))
    edges = sorted(edges)
    rng.shuffle(edges)
    spacing = 1000 / math.sqrt(V)
    roads = []
    for (u, v) in edges:
        dist = math.hypot(int(xs[u]) - int(xs[v]), int(ys[u]) - int(ys[v]))
        minutes = max(1, min(60, round(dist / spacing * 15) + rng.randint(1, 10)))
        roads.append((u, v, minutes, rng.randint(1, 100)))
    return roads


def corridor_map(rng, V):
    max_extra = max(0, math.floor(1.2 * V) - (V - 1))
    n_extra = rng.randint(0, min(max_extra, V - 2))
    skips = rng.sample(range(0, V - 2), n_extra)
    pos_edges = [(i, i + 1) for i in range(V - 1)] + [(i, i + 2) for i in skips]
    labels = list(range(1, V))
    rng.shuffle(labels)
    label = [0] + labels                       # position -> loc_id
    pos_of = {label[p]: p for p in range(V)}
    edges = [tuple(sorted((label[a], label[b]))) for a, b in pos_edges]
    rng.shuffle(edges)
    roads = []
    for (u, v) in edges:
        base = rng.randint(3, 25) if abs(pos_of[u] - pos_of[v]) == 1 else rng.randint(20, 55)
        roads.append((u, v, base, rng.randint(1, 100)))
    return roads, pos_of


def bfs_reach(V, roads, closed=frozenset()):
    adj = [[] for _ in range(V)]
    for no, (u, v, _, _) in enumerate(roads):
        if no not in closed:
            adj[u].append(v)
            adj[v].append(u)
    seen = {0}
    q = deque([0])
    while q:
        x = q.popleft()
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                q.append(y)
    return seen


def cost_vs_hops(V, roads, pen):
    """For every location: (cheapest cost, cheapest cost among the fewest-roads
    routes). Step cost = minutes + penalty of the place we arrive at."""
    adj = [[] for _ in range(V)]
    for u, v, m, _ in roads:
        adj[u].append((v, m + pen[v]))
        adj[v].append((u, m + pen[u]))
    INF = 10 ** 18
    dist = [INF] * V
    dist[0] = 0
    heap = [(0, 0)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(heap, (dist[v], v))
    level = [-1] * V
    level[0] = 0
    best = [INF] * V
    best[0] = 0
    order = [0]
    for u in order:
        for v, w in adj[u]:
            if level[v] == -1:
                level[v] = level[u] + 1
                order.append(v)
            if level[v] == level[u] + 1 and best[u] + w < best[v]:
                best[v] = best[u] + w
    return dist, best


def make_waves(rng, roads, study, cut_roads=(), protected=()):
    """{wave_no: [road_no]}. Waves are disjoint, each has 1..max(1, E//4)
    roads. cut_roads are spread over the waves first. protected roads are
    never closed."""
    E = len(roads)
    cap = max(1, E // 4)
    wmin = 3 if study in (1, 3, 5) else 2
    w = rng.randint(wmin, max(wmin, min(5, E // 2)))
    waves = {i: [] for i in range(1, w + 1)}
    used = set(cut_roads) | set(protected)
    for j, r in enumerate(cut_roads):
        waves[1 + j % w].append(r)
    free = [r for r in range(E) if r not in used]
    rng.shuffle(free)
    soft_cap = max(1, min(cap, E // 10 + 1))
    for i in range(1, w + 1):
        target = rng.randint(1, soft_cap)
        while len(waves[i]) < target and free:
            waves[i].append(free.pop())
    return waves


def make_types_and_penalties(rng, V, study, forced_site=None):
    types = ["D"] + ["J"] * (V - 1)
    others = list(range(1, V))
    rng.shuffle(others)
    share_s = rng.uniform(0.30, 0.40) if study == 3 else rng.uniform(0.12, 0.22)
    n_s = max(2, math.ceil(share_s * V))
    n_h = max(1, round(rng.uniform(0.08, 0.15) * V))
    n_d = rng.randint(0, 2)
    if forced_site is not None:
        others.remove(forced_site)
        types[forced_site] = "H"
        n_h -= 1
    n_h = max(0, n_h)
    for x in others[:n_s]:
        types[x] = "S"
    for x in others[n_s:n_s + n_h]:
        types[x] = "H"
    for x in others[n_s + n_h:n_s + n_h + n_d]:
        types[x] = "D"
    weights = [0.20, 0.20, 0.25, 0.20, 0.15] if study == 1 else [0.40, 0.20, 0.20, 0.12, 0.08]
    pen = [0] + [rng.choices(PENALTY_VALUES, weights)[0] for _ in range(V - 1)]
    if study == 1:                         # most villages are badly flooded
        need = math.ceil(0.45 * V)
        low = [i for i in range(1, V) if pen[i] < 2]
        rng.shuffle(low)
        while sum(1 for p in pen if p >= 2) < need and low:
            pen[low.pop()] = rng.choice([2, 4, 6])
    return types, pen


def _attempt(k, attempt):
    rng = make_rng(k, f"network{attempt}")
    study = scenario_of(k)
    lo, hi = size_range(k, "V")
    V = rng.randint(lo, hi)
    cut, forced = (), None
    if study == 5:
        roads, pos_of = corridor_map(rng, V)
        best = None
        for c in range(max(2, V // 2), V):
            crossing = [no for no, (u, v, _, _) in enumerate(roads)
                        if (pos_of[u] < c) != (pos_of[v] < c)]
            if best is None or len(crossing) < len(best):
                best = crossing
        cut = tuple(best)
        forced = [loc for loc, p in pos_of.items() if p == V - 1][0]
    else:
        roads = geometric_map(rng, V, pick_edge_count(rng, V, study))
    waves = make_waves(rng, roads, study, cut)
    types, pen = make_types_and_penalties(rng, V, study, forced)
    sh = [i for i in range(1, V) if types[i] in ("S", "H")]
    # targets that make "fewest roads" cost more than the cheapest route
    dist, best_hops = cost_vs_hops(V, roads, pen)
    detour = [i for i in sh if best_hops[i] > dist[i] and i != forced]
    rng.shuffle(detour)
    chosen = ([forced] if forced is not None else []) + detour[:1]
    rest = [i for i in sh if i not in chosen]
    targets = chosen + rng.sample(rest, 3 - len(chosen))
    has_detour = any(best_hops[t] > dist[t] for t in targets)
    return {"V": V, "types": types, "penalty": pen, "roads": roads,
            "waves": waves, "targets": targets, "detour": has_detour}


def _trap48(k):
    """Shortest-looks-cheapest trap (1500..3000 locations, a tail of 520+
    roads so the longest distance is above 500)."""
    rng = make_rng(k, "network48")
    V = rng.randint(1500, 3000)
    tail = rng.randint(520, 600)
    B = V - 6 - tail                       # nodes of the normal map
    a1, b1, b2, b3, b4, t = range(B, B + 6)
    body = [(u, v, m, c) for (u, v, m, c) in geometric_map(rng, B, pick_edge_count(rng, B, 1))]
    gadget = [(0, a1, 60, rng.randint(1, 100)), (a1, t, 60, rng.randint(1, 100)),   # 2 roads, expensive
              (0, b1, 5, rng.randint(1, 100)), (b1, b2, 5, rng.randint(1, 100)),   # 5 roads, cheap
              (b2, b3, 5, rng.randint(1, 100)), (b3, b4, 5, rng.randint(1, 100)),
              (b4, t, 5, rng.randint(1, 100))]
    first = B + 6
    glue = [(rng.randint(0, B - 1), first, rng.randint(3, 30), rng.randint(1, 100))]
    chain = [(first + i, first + i + 1, rng.randint(3, 30), rng.randint(1, 100)) for i in range(tail - 1)]
    tagged = [(r, False) for r in body + glue + chain] + [(r, True) for r in gadget]
    rng.shuffle(tagged)
    roads = [r for r, _ in tagged]
    protected = [i for i, (_, g) in enumerate(tagged) if g]
    waves = make_waves(rng, roads, 1, (), protected)
    types, pen = make_types_and_penalties(rng, V, 1, forced_site=t)
    for x in (a1, b1, b2, b3, b4, t):
        pen[x] = 0
    sh = [i for i in range(1, V) if types[i] in ("S", "H") and i != t]
    targets = [t] + rng.sample(sh, 2)
    return {"V": V, "types": types, "penalty": pen, "roads": roads,
            "waves": waves, "targets": targets, "detour": True}


def build_network(k):
    """Dict with V, types, penalty, roads, waves, targets for case k."""
    if k == 48:
        return _trap48(k)
    need_detour = tier_of(k) == "S" and k % 2 == 1      # variety rule 2
    for attempt in range(300):
        net = _attempt(k, attempt)
        if net["detour"] or not need_detour:
            return net
    raise RuntimeError(f"case {k}: no map with a detour target")
