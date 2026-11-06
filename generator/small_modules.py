"""The smaller modules: pipeline chain, drum prices, sensor network,
safety rules and ration selection."""
import random

from common import GROUP_SEED, make_rng, tier_of


def _tier(k):
    t = tier_of(k)
    return "L" if t == "X" else t


# ------------------------------------------------------------ pipeline chain
STAGES = {"S": (4, 8), "M": (15, 60), "L": (100, 300)}


def build_pipeline(k):
    rng = make_rng(k, "pipeline")
    n = rng.randint(*STAGES[_tier(k)])
    return [rng.randint(2, 100) for _ in range(n + 1)]     # dims 0..n


# ---------------------------------------------------------------- drum prices
DRUM = {"S": (5, 14), "M": (40, 200), "L": (500, 2000)}


def build_drum(k):
    rng = make_rng(k, "drum")
    L = rng.randint(*DRUM[_tier(k)])
    alpha = rng.uniform(0.55, 0.9)
    top = rng.randint(200, 500)
    prices = []
    for j in range(1, L + 1):
        p = round(top * (j / L) ** alpha) + rng.randint(-3, 6)
        prices.append(max(1, min(500, p)))
    if len({p / j for j, p in enumerate(prices, 1)}) == 1:   # never proportional
        prices[-1] = max(1, prices[-1] - 1)
    return prices


# ------------------------------------------------------------- sensor network
SENSORS = {"S": (6, 14), "M": (20, 40), "L": (100, 400)}


def build_sensors(k):
    """Returns (n, edges, cover). The cover is planted: every edge has at
    least one end inside it."""
    rng = make_rng(k, "sensors")
    n = rng.randint(*SENSORS[_tier(k)])
    kk = rng.randint(2, n // 2)
    nodes = list(range(n))
    rng.shuffle(nodes)
    cover = sorted(nodes[:kk])
    rest = nodes[kk:]
    edges = set()

    def add(a, b):
        edges.add((min(a, b), max(a, b)))

    for a, b in zip(cover, cover[1:]):
        add(a, b)
    for x in rest:
        for c in rng.sample(cover, min(kk, rng.randint(1, 3))):
            add(x, c)
    for _ in range(rng.randint(0, kk)):
        a, b = rng.sample(cover, 2)
        add(a, b)
    return n, sorted(edges), cover


# ------------------------------------------------------------- safety switches
_groups = ["low"] * 6 + ["mid"] * 12 + ["high"] * 8      # the 26 cases of tiers M and L
random.Random(f"{GROUP_SEED}|safety-groups").shuffle(_groups)
GROUP_RANGE = {"low": (2.6, 3.4), "mid": (3.6, 4.7), "high": (4.9, 5.9)}


def build_safety(k):
    """Returns (vars, rules, planted). rules = [(l1, l2, l3)], planted[j-1]
    is the value of switch j and satisfies every rule."""
    rng = make_rng(k, "safety")
    if _tier(k) == "S":
        nv = rng.randint(6, 15)
    else:
        nv = rng.randint(20, 50)
    if 20 <= k <= 45:
        lo, hi = GROUP_RANGE[_groups[k - 20]]
    else:
        lo, hi = 2.0, 6.0
    m = round(rng.uniform(lo, hi) * nv)
    m = max(2 * nv, min(6 * nv, m))
    planted = [rng.randint(0, 1) for _ in range(nv)]
    rules, seen = [], set()
    while len(rules) < m:
        vs = rng.sample(range(1, nv + 1), 3)
        lits = tuple(v if rng.random() < 0.5 else -v for v in vs)
        if tuple(sorted(lits, key=abs)) in seen:
            continue
        ok = any((l > 0 and planted[l - 1] == 1) or (l < 0 and planted[-l - 1] == 0) for l in lits)
        if ok:
            seen.add(tuple(sorted(lits, key=abs)))
            rules.append(lits)
    return nv, rules, planted


# --------------------------------------------------------------------- rations
RATIONS = {"S": (8, 20), "M": (24, 40), "L": (50, 100)}


def build_rations(k):
    """Returns (values, planted_flags, target)."""
    rng = make_rng(k, "rations")
    n = rng.randint(*RATIONS[_tier(k)])
    values = [rng.randint(1, 1000) for _ in range(n)]
    size = rng.randint(max(2, n // 4), max(3, n // 2))
    chosen = set(rng.sample(range(n), size))
    flags = [1 if i in chosen else 0 for i in range(n)]
    return values, flags, sum(values[i] for i in chosen)
