"""Module A: relief inventory (0/1 knapsack).

Pick indivisible crates with total weight <= capacity and the most value.
Primary: DP over capacity with a table, so we can say which crates to load.
Baselines: greedy by value per kg (not exact) and brute force (tier S only).
"""


def knapsack_dp(weights, values, W):
    """Exact answer in O(n*W) time. Returns (best_value, chosen_indices).

    dp[j] = best value with weight limit j using the crates seen so far.
    For every crate we keep one row of 0/1 flags ("was it taken at this
    limit?") so we can walk back and list the crates. That table is the
    memory cost: about n*W bytes.
    """
    n = len(weights)
    dp = [0] * (W + 1)
    flags = []            # flags[i] = (weight, bytes of 0/1 for limits w..W)
    for i in range(n):
        w, v = weights[i], values[i]
        if w > W:
            flags.append((w, b""))
            continue
        # dp[j-w] + v for j = w..W, next to the old dp[j]
        with_crate = [x + v for x in dp[:W + 1 - w]]
        old = dp[w:]
        flags.append((w, bytes([a > b for a, b in zip(with_crate, old)])))
        dp = dp[:w] + [a if a > b else b for a, b in zip(with_crate, old)]
    # walk back from the last crate
    chosen = []
    j = W
    for i in range(n - 1, -1, -1):
        w, row = flags[i]
        if row and j >= w and row[j - w]:
            chosen.append(i)
            j -= w
    chosen.reverse()
    return dp[W], chosen


def knapsack_value_only(weights, values, W):
    """Same DP but keeps only one row: O(W) memory, gives the value only."""
    dp = [0] * (W + 1)
    for w, v in zip(weights, values):
        if w > W:
            continue
        with_crate = [x + v for x in dp[:W + 1 - w]]
        dp = dp[:w] + [a if a > b else b for a, b in zip(with_crate, dp[w:])]
    return dp[W]


def greedy_by_ratio(weights, values, W):
    """Take crates in decreasing value per kg, skip the ones that do not fit.
    Fast, but not always the best. Returns (value, chosen_indices)."""
    n = len(weights)
    # value/weight as a fraction; compare with floats, ties by index
    order = sorted(range(n), key=lambda i: (-values[i] / weights[i], i))
    room = W
    total = 0
    chosen = []
    for i in order:
        if weights[i] <= room:
            room -= weights[i]
            total += values[i]
            chosen.append(i)
    chosen.sort()
    return total, chosen


def brute_force(weights, values, W):
    """Try every subset (2^n). Only for tiers S (n <= 20)."""
    n = len(weights)
    sums_w = [0]
    sums_v = [0]
    for i in range(n):
        w, v = weights[i], values[i]
        sums_w = sums_w + [x + w for x in sums_w]
        sums_v = sums_v + [x + v for x in sums_v]
    best = -1
    best_mask = 0
    for mask in range(len(sums_w)):
        if sums_w[mask] <= W and sums_v[mask] > best:
            best = sums_v[mask]
            best_mask = mask
    chosen = [i for i in range(n) if (best_mask >> i) & 1]
    return best, chosen


def fresh_crates(crates, hour):
    """Crates that have not spoiled yet at the given hour (expiry >= hour)."""
    return [r for r in crates if r[4] >= hour]


def load_truck(crates, capacity, hour=0):
    """Engine entry point. crates are the rows of the crates sheet
    (crate_id, cat, weight, value, expiry, serial). Returns a dictionary."""
    use = fresh_crates(crates, hour)
    weights = [r[2] for r in use]
    values = [r[3] for r in use]
    best, idx = knapsack_dp(weights, values, capacity)
    ids = [use[i][0] for i in idx]
    return {
        "value": best,
        "weight": sum(weights[i] for i in idx),
        "crate_ids": ids,
        "crates_used": len(use),
        "hour": hour,
    }
