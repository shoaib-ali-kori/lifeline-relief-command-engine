"""Module C: rescue scheduling (weighted interval scheduling).

Windows are (window_id, start, finish, value). Two windows are compatible
if one finishes at or before the other starts (touching is fine).
Count version: earliest-finish greedy. Value version: DP over windows
sorted by finish time, with a binary search for the last compatible window.
Baselines: O(n^2) DP, greedy by value (wrong on purpose), brute force.
"""


def greedy_count(windows):
    """Most windows. Returns the list of window_ids."""
    order = sorted(windows, key=lambda w: (w[2], w[1], w[0]))
    chosen = []
    last_finish = -1
    for wid, start, finish, value in order:
        if start >= last_finish:
            chosen.append(wid)
            last_finish = finish
    return chosen


def last_compatible(finishes, start, hi):
    """Binary search: how many of the first `hi` windows (sorted by finish)
    finish at or before `start`. Written by hand, no bisect library."""
    lo = 0
    while lo < hi:
        mid = (lo + hi) // 2
        if finishes[mid] <= start:
            lo = mid + 1
        else:
            hi = mid
    return lo


def dp_value(windows, fast=True):
    """Most total value. Returns (best_value, list of window_ids).
    fast=True uses binary search O(n log n); fast=False scans O(n^2)."""
    order = sorted(windows, key=lambda w: (w[2], w[1], w[0]))
    n = len(order)
    finishes = [w[2] for w in order]
    best = [0] * (n + 1)      # best[i] = best value using the first i windows
    prev = [0] * (n + 1)      # prev[i] = how many windows come before window i
    for i in range(1, n + 1):
        wid, start, finish, value = order[i - 1]
        if fast:
            p = last_compatible(finishes, start, i - 1)
        else:
            p = 0
            while p < i - 1 and finishes[p] <= start:
                p += 1
        prev[i] = p
        take = value + best[p]
        best[i] = take if take > best[i - 1] else best[i - 1]
    chosen = []
    i = n
    while i > 0:
        wid, start, finish, value = order[i - 1]
        if value + best[prev[i]] > best[i - 1]:
            chosen.append(wid)
            i = prev[i]
        else:
            i -= 1
    chosen.reverse()
    return best[n], chosen


def greedy_by_value(windows):
    """Take the most valuable window first, skip those that clash. Not exact."""
    order = sorted(windows, key=lambda w: (-w[3], w[0]))
    taken = []
    for w in order:
        ok = True
        for t in taken:
            if w[1] < t[2] and t[1] < w[2]:
                ok = False
                break
        if ok:
            taken.append(w)
    return sum(t[3] for t in taken), sorted(t[0] for t in taken)


def brute_force(windows):
    """Try every compatible set (tier S only). Returns (most windows,
    best value)."""
    order = sorted(windows, key=lambda w: (w[1], w[2], w[0]))
    n = len(order)
    best = {"count": 0, "value": 0}

    def go(i, last_finish, count, value):
        if count > best["count"]:
            best["count"] = count
        if value > best["value"]:
            best["value"] = value
        for j in range(i, n):
            wid, s, f, v = order[j]
            if s >= last_finish:
                go(j + 1, f, count + 1, value + v)
    go(0, -1, 0, 0)
    return best["count"], best["value"]


def schedule(windows):
    """Engine entry point."""
    ids_count = greedy_count(windows)
    value, ids_value = dp_value(windows)
    return {
        "count": len(ids_count),
        "count_ids": ids_count,
        "value": value,
        "value_ids": ids_value,
        "value_count": len(ids_value),
    }
