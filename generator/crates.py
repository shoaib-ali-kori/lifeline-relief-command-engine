"""Crates sheet + capacity.

cat: 0 Food, 1 Water, 2 Medicine, 3 Tool, 4 Rare
"""
import math
from common import make_rng, scenario_of, size_range, tier_of

# which categories a study cares about, and the minimum share from the brief
CAT_RULE = {
    1: ({0, 1}, 0.55),   # Delta flood: food + water
    2: ({2, 3}, 0.45),   # Mountain earthquake: medicine + tools
    4: ({4}, 0.10),      # Urban flash flood: rare crates
    6: ({2, 1}, 0.55),   # Outbreak camp: medicine + water
}


def knapsack_best(weights, values, cap):
    """Plain 0/1 knapsack DP. Used only to check our own traps."""
    best = [0] * (cap + 1)
    for w, v in zip(weights, values):
        for c in range(cap, w - 1, -1):
            if best[c - w] + v > best[c]:
                best[c] = best[c - w] + v
    return best[cap]


def greedy_value_per_kg(weights, values, cap):
    """Take crates by decreasing value per kg, skip the ones that do not fit."""
    order = sorted(range(len(weights)), key=lambda i: (-values[i] / weights[i], i))
    left, total = cap, 0
    for i in order:
        if weights[i] <= left:
            left -= weights[i]
            total += values[i]
    return total


def _pick_cats(rng, n, study):
    if study not in CAT_RULE:
        return [rng.randint(0, 4) for _ in range(n)]
    wanted, share = CAT_RULE[study]
    need = math.ceil(share * n)
    count = min(n, need + rng.randint(0, max(1, n // 10)))
    wanted = sorted(wanted)
    others = [c for c in range(5) if c not in wanted]
    cats = [rng.choice(wanted) for _ in range(count)]
    cats += [rng.choice(others) for _ in range(n - count)]
    rng.shuffle(cats)
    return cats


def _pick_expiry(rng, n, study):
    if study != 6:
        return [rng.randint(0, 999) for _ in range(n)]
    # outbreak camp: at least half the crates spoil by hour 300
    early = min(n, math.ceil(n / 2) + rng.randint(0, max(1, n // 10)))
    ex = [rng.randint(0, 300) for _ in range(early)]
    ex += [rng.randint(301, 999) for _ in range(n - early)]
    rng.shuffle(ex)
    return ex


def _weights_values(rng, n):
    w = [rng.randint(1, 20) for _ in range(n)]
    # heavier crates are usually worth more, with some noise
    v = [max(10, min(100, int(x * rng.uniform(2, 6)) + rng.randint(0, 25))) for x in w]
    return w, v


def _capacity(rng, weights, lo=0.11, hi=0.69):
    return max(1, int(sum(weights) * rng.uniform(lo, hi)))


def _best_looking_trap(rng, n):
    """Case 47. Greedy by value/kg grabs a small bait crate first, then one
    big crate, and then the second big crate no longer fits.

    capacity 40, two big crates (20 kg, value 100) fit together = 200.
    bait: 1 kg, value 10 (10 per kg, better than the 5 per kg of the big ones).
    Greedy = 10 + 100 = 110, that is 55% of 200.
    The other crates are 20 kg with value < 100, so they never fit after the
    bait + one big crate (19 kg left)."""
    w = [1, 20, 20] + [20] * (n - 3)
    v = [10, 100, 100] + [rng.randint(10, 99) for _ in range(n - 3)]
    idx = list(range(n))
    rng.shuffle(idx)
    return [w[i] for i in idx], [v[i] for i in idx], 40


def _dock_order_trap(rng, n):
    """Case 46. Crates come already sorted: weight, value, expiry and serial
    all non-decreasing in crate_id order (4 of the 5 fields, 3 needed)."""
    w = sorted(rng.randint(1, 20) for _ in range(n))
    v = sorted(rng.randint(10, 100) for _ in range(n))
    e = sorted(rng.randint(0, 999) for _ in range(n))
    s = sorted(rng.sample(range(10_000_000, 100_000_000), n))
    return w, v, e, s


def build_crates(k):
    """Returns (rows, capacity). rows = list of tuples for the crates sheet
    (without case_id)."""
    rng = make_rng(k, "crates")
    study = scenario_of(k)
    lo, hi = size_range(k, "crates")
    n = rng.randint(lo, hi)

    if k == 46:
        w, v, e, s = _dock_order_trap(rng, n)
        cats = [rng.randint(0, 4) for _ in range(n)]
        cap = _capacity(rng, w)
        rows = [(i + 1, cats[i], w[i], v[i], e[i], s[i]) for i in range(n)]
        return rows, cap

    if k == 47:
        w, v, cap = _best_looking_trap(rng, n)
        best = knapsack_best(w, v, cap)
        assert greedy_value_per_kg(w, v, cap) <= 0.6 * best, "trap 47 is not hostile enough"
    else:
        want_hard = tier_of(k) == "S" and k % 2 == 0   # greedy must be wrong here
        for _ in range(2000):
            w, v = _weights_values(rng, n)
            cap = _capacity(rng, w, 0.2, 0.6) if want_hard else _capacity(rng, w)
            if not want_hard:
                break
            if greedy_value_per_kg(w, v, cap) < knapsack_best(w, v, cap):
                break
        else:
            raise RuntimeError(f"case {k}: could not make greedy fail")

    cats = _pick_cats(rng, n, study)
    exp = _pick_expiry(rng, n, study)
    serials = rng.sample(range(10_000_000, 100_000_000), n)
    rows = [(i + 1, cats[i], w[i], v[i], exp[i], serials[i]) for i in range(n)]
    return rows, cap
