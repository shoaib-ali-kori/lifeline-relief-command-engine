"""Relief sites and the planted tour (closed Manhattan length)."""
from common import make_rng, tier_of

SITE_N = {"S": (5, 9), "M": (10, 16), "L": (200, 500)}


def manhattan_matrix(pts):
    return [[abs(a[0] - b[0]) + abs(a[1] - b[1]) for b in pts] for a in pts]


def closed_length(D, tour):
    return sum(D[tour[i]][tour[(i + 1) % len(tour)]] for i in range(len(tour)))


def nearest_neighbour(D, prefer_high=False):
    """Always go to the nearest unvisited site, starting from site 0.
    Ties go to the smallest index (or the largest if prefer_high)."""
    n = len(D)
    seen = [False] * n
    seen[0] = True
    tour = [0]
    for _ in range(n - 1):
        cur = tour[-1]
        best = None
        for j in range(n):
            if seen[j]:
                continue
            if best is None or D[cur][j] < D[cur][best] or (prefer_high and D[cur][j] == D[cur][best]):
                best = j
        seen[best] = True
        tour.append(best)
    return tour


def two_opt(D, tour):
    """Keep reversing a piece of the tour while that makes it shorter
    (site 0 stays first)."""
    t = list(tour)
    n = len(t)
    improved = True
    while improved:
        improved = False
        for i in range(0, n - 2):
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                a, b, c, d = t[i], t[i + 1], t[j], t[(j + 1) % n]
                if D[a][c] + D[b][d] < D[a][b] + D[c][d]:
                    t[i + 1:j + 1] = reversed(t[i + 1:j + 1])
                    improved = True
    return t


def build_tour(k):
    """Returns (sites, tour, tour_length). sites = [(x, y)], tour = site list."""
    tier = tier_of(k)
    tier = "L" if tier == "X" else tier
    lo, hi = SITE_N[tier]
    for attempt in range(50):
        rng = make_rng(k, f"tour{attempt}")
        n = rng.randint(lo, hi)
        pts = set()
        while len(pts) < n:
            pts.add((rng.randint(0, 999), rng.randint(0, 999)))
        sites = sorted(pts)
        rng.shuffle(sites)
        D = manhattan_matrix(sites)
        tour = two_opt(D, nearest_neighbour(D))
        length = closed_length(D, tour)
        nn_low = closed_length(D, nearest_neighbour(D))
        nn_high = closed_length(D, nearest_neighbour(D, True))
        if tier == "S" or tier == "M" or length <= min(nn_low, nn_high):
            return sites, tour, length
    raise RuntimeError("tour: no planted tour shorter than nearest neighbour")
