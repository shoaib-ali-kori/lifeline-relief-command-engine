"""Small random input makers for the scaling experiments.

The experiments need inputs of any size (the 50 cases have fixed sizes), so
we make them here. Everything uses random.Random(seed): same seed, same data.
"""
import random

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"


def crates(n, seed=1):
    rng = random.Random(seed)
    w = [rng.randint(1, 20) for _ in range(n)]
    v = [max(1, int(x * rng.uniform(2, 6)) + rng.randint(0, 10)) for x in w]
    return w, v


def graph(V, E, seed=1):
    """Connected random map with E roads (E >= V-1). Returns (roads, penalty)
    with roads = (road_no, u, v, minutes, cable), u < v."""
    rng = random.Random(seed)
    E = min(E, V * (V - 1) // 2)
    pairs = set()
    for v in range(1, V):
        u = rng.randrange(v)
        pairs.add((u, v))
    while len(pairs) < E:
        a, b = rng.randrange(V), rng.randrange(V)
        if a != b:
            pairs.add((min(a, b), max(a, b)))
    roads = []
    for i, (u, v) in enumerate(sorted(pairs)):
        roads.append((i, u, v, rng.randint(1, 60), rng.randint(1, 100)))
    penalty = [rng.choice([0, 1, 2, 4, 6]) for _ in range(V)]
    penalty[0] = 0
    # shuffle the place numbers so the order of the numbers says nothing
    perm = list(range(V))
    rng.shuffle(perm)
    roads2 = []
    for i, u, v, m, c in roads:
        a, b = perm[u], perm[v]
        roads2.append((i, min(a, b), max(a, b), m, c))
    pen2 = [0] * V
    for old in range(V):
        pen2[perm[old]] = penalty[old]
    return roads2, pen2, perm[0]


def windows(n, seed=1):
    rng = random.Random(seed)
    out = []
    for i in range(1, n + 1):
        d = rng.randint(5, 480)
        s = rng.randint(0, 1440 - d)
        out.append((i, s, s + d, rng.randint(1, 100)))
    return out


def alarms(m, rate=1.5, seed=1):
    rng = random.Random(seed)
    return [(i + 1, int(i / rate), rng.randint(1, 10)) for i in range(m)]


def random_text(n, seed=1):
    rng = random.Random(seed)
    return "".join(rng.choice(ALPHABET) for _ in range(n))


def near_miss_text(n, seed=1):
    """Runs of A with a rare separator C. The phrase A^39 B never occurs."""
    rng = random.Random(seed)
    out = []
    size = 0
    while size < n:
        run = rng.randint(150, 250)
        out.append("A" * run + "C")
        size += run + 1
    return "".join(out)[:n]


def edit_pair(n, seed=1):
    rng = random.Random(seed)
    a = "".join(rng.choice(ALPHABET) for _ in range(n))
    b = list(a)
    for _ in range(max(1, n // 10)):
        i = rng.randrange(len(b))
        kind = rng.randint(0, 2)
        if kind == 0:
            b[i] = rng.choice(ALPHABET)
        elif kind == 1 and len(b) > 1:
            del b[i]
        else:
            b.insert(i, rng.choice(ALPHABET))
    return a, "".join(b)


def sat_instance(n, ratio, seed=1):
    """Planted 3-SAT: pick a secret setting, keep only clauses it satisfies."""
    rng = random.Random(seed)
    secret = [rng.randint(0, 1) for _ in range(n + 1)]
    m = int(round(ratio * n))
    rules = []
    while len(rules) < m:
        vs = rng.sample(range(1, n + 1), 3)
        lits = [v if rng.random() < 0.5 else -v for v in vs]
        if any((l > 0 and secret[l] == 1) or (l < 0 and secret[-l] == 0) for l in lits):
            rules.append((len(rules) + 1, lits[0], lits[1], lits[2]))
    return rules


def make_unsat(rules):
    """Add the 8 clauses on switches 1, 2, 3 that rule out every setting."""
    out = list(rules)
    for a in (1, -1):
        for b in (1, -1):
            for c in (1, -1):
                out.append((len(out) + 1, a * 1, b * 2, c * 3))
    return out


def points(n, seed=1, size=1000):
    rng = random.Random(seed)
    seen = set()
    while len(seen) < n:
        seen.add((rng.randrange(size), rng.randrange(size)))
    pts = list(seen)
    rng.shuffle(pts)
    return pts


def random_edges(n, m, seed=1):
    rng = random.Random(seed)
    es = set()
    while len(es) < m:
        a, b = rng.randrange(n), rng.randrange(n)
        if a != b:
            es.add((min(a, b), max(a, b)))
    return sorted(es)


def digits(d, seed=1):
    rng = random.Random(seed)
    return str(rng.randint(1, 9)) + "".join(rng.choice("0123456789") for _ in range(d - 1))


def chain(n, seed=1):
    rng = random.Random(seed)
    return [rng.randint(2, 100) for _ in range(n + 1)]


def drum(L, seed=1):
    rng = random.Random(seed)
    return [max(1, int(j * rng.uniform(3, 6)) + rng.randint(-5, 25)) for j in range(1, L + 1)]
