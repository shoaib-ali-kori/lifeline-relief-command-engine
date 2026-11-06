"""Rescue windows and the alarm stream (incidents)."""
import math
from bisect import bisect_left, bisect_right

from common import make_rng, scenario_of, tier_of

WINDOW_N = {"S": (8, 20), "M": (50, 300), "L": (1000, 3000)}
ALARM_N = {"S": (10, 40), "M": (200, 1000), "L": (2000, 5000)}


def _tier(k):
    t = tier_of(k)
    return "L" if t == "X" else t


def mean_overlap(wins):
    """Average number of other windows each window overlaps (touching does
    not count as overlapping)."""
    starts = sorted(s for s, f in wins)
    finishes = sorted(f for s, f in wins)
    n = len(wins)
    total = 0
    for s, f in wins:
        before = bisect_right(finishes, s)        # finished at or before my start
        after = n - bisect_left(starts, f)        # start at or after my finish
        total += (n - 1) - before - after
    return total / n


def _force_touching(rng, wins):
    """Make two pairs where one window starts exactly when another ends."""
    n = len(wins)
    bs = rng.sample(range(n), 2)
    for b in bs:
        dur = wins[b][1] - wins[b][0]
        cands = [a for a in range(n) if a not in bs and wins[a][1] + dur <= 1440]
        if not cands:
            dur = 5
            cands = [a for a in range(n) if a not in bs and wins[a][1] + dur <= 1440]
        a = rng.choice(cands)
        wins[b] = [wins[a][1], wins[a][1] + dur]


def build_windows(k):
    rng = make_rng(k, "windows")
    study = scenario_of(k)
    lo, hi = WINDOW_N[_tier(k)]
    n = rng.randint(lo, hi)
    for _ in range(500):
        wins = []
        for _ in range(n):
            if study == 3:                         # short, overlapping rescue windows
                dur = rng.randint(120, 480) if n < 30 else rng.randint(30, 400)
            else:
                dur = int(5 + 475 * rng.random() ** 2)
            s = rng.randint(0, 1440 - dur)
            wins.append([s, s + dur])
        _force_touching(rng, wins)
        if study != 3 or mean_overlap(wins) >= 2.2:
            break
    else:
        raise RuntimeError("windows: could not reach overlap")
    rows = []
    for i, (s, f) in enumerate(wins, 1):
        value = max(1, min(100, (f - s) // 6 + rng.randint(1, 60)))
        rows.append((i, s, f, value))
    return rows


def build_incidents(k):
    rng = make_rng(k, "incidents")
    study = scenario_of(k)
    tier = _tier(k)
    lo, hi = ALARM_N[tier]
    N = rng.randint(lo, hi)
    if tier == "S":
        ticks_total = rng.randint(max(1, N // 3), N)
    else:
        rlo, rhi = (1.5, 1.8) if study == 4 else (1.2, 1.8)
        ticks_total = rng.randint(math.ceil(N / rhi), math.floor(N / rlo))
    last = ticks_total - 1

    ticks = [0, last]
    burst = [False, False]
    centers = [rng.randint(0, last) for _ in range(rng.randint(3, 6))]
    for _ in range(N - 2):
        if study == 2 and rng.random() < 0.5:      # aftershock burst
            ticks.append(min(last, rng.choice(centers) + rng.randint(0, 3)))
            burst.append(True)
        else:
            ticks.append(rng.randint(0, last))
            burst.append(False)
    order = sorted(range(N), key=lambda i: ticks[i])
    ticks = [ticks[i] for i in order]
    burst = [burst[i] for i in order]

    base_w = [3, 4, 5, 5, 5, 4, 3, 3, 2, 2]
    high_w = [1, 1, 1, 2, 3, 4, 5, 6, 6, 5]
    pr = []
    for i in range(N):
        if study == 2 and burst[i]:
            pr.append(rng.randint(7, 10))
        else:
            pr.append(rng.choices(range(1, 11), high_w if study == 2 else base_w)[0])
    protected = set()
    if tier != "S":                                # need 1 and 6 different priorities
        protected = set(rng.sample(range(N), 6))
        vals = [1, 2, 3, 4, 5, 6]
        rng.shuffle(vals)
        for idx, v in zip(sorted(protected), vals):
            pr[idx] = v
    if study == 2:                                 # mean priority must be >= 6.0
        free = [i for i in range(N) if i not in protected and pr[i] < 10]
        while sum(pr) / N < 6.05 and free:
            i = rng.choice(free)
            pr[i] = min(10, pr[i] + rng.randint(1, 3))
            if pr[i] == 10:
                free.remove(i)
    return [(i + 1, ticks[i], pr[i]) for i in range(N)]
