"""Tier S claims, found by exhaustive search (try everything)."""
from itertools import combinations, permutations

import numpy as np


def best_cargo(crates, capacity):
    """Every subset of crates, numpy builds all 2^n sums at once."""
    w = np.zeros(1, dtype=np.int64)
    v = np.zeros(1, dtype=np.int64)
    for (_, _, wt, val, _, _) in crates:
        w = np.concatenate([w, w + wt])
        v = np.concatenate([v, v + val])
    return int(v[w <= capacity].max())


def best_windows(windows):
    """Depth-first over every compatible set. Returns (most windows, best value)."""
    ws = sorted((s, f, val) for (_, s, f, val) in windows)
    best = [0, 0]

    def go(i, last_finish, cnt, val):
        best[0] = max(best[0], cnt)
        best[1] = max(best[1], val)
        for j in range(i, len(ws)):
            s, f, v = ws[j]
            if s >= last_finish:           # touching is fine
                go(j + 1, f, cnt + 1, val + v)

    go(0, 0, 0, 0)
    return best[0], best[1]


def best_drum(prices):
    """Every way of cutting (every ordered list of piece lengths)."""
    def go(rest):
        if rest == 0:
            return 0
        return max(prices[j - 1] + go(rest - j) for j in range(1, rest + 1))
    return go(len(prices))


def shortest_tour(sites):
    n = len(sites)
    d = lambda a, b: abs(sites[a][0] - sites[b][0]) + abs(sites[a][1] - sites[b][1])
    best = None
    for perm in permutations(range(1, n)):
        t = (0,) + perm
        length = sum(d(t[i], t[(i + 1) % n]) for i in range(n))
        if best is None or length < best:
            best = length
    return best


def smallest_cover(n, edges):
    for size in range(0, n + 1):
        for subset in combinations(range(n), size):
            s = set(subset)
            if all(u in s or v in s for u, v in edges):
                return size
    return n
