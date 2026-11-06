"""Radio sheets: radio_log, radio_patterns, radio_reports (+ edit_bound).

Alphabet: A-Z, 0-9, underscore, hyphen (38 symbols).
"""
import string

from common import make_rng, scenario_of, tier_of

ALPHABET = string.ascii_uppercase + string.digits + "_-"
PATTERN_LENS = [2, 4, 8, 12, 20, 40]
LOG_RANGE = {"S": (200, 500), "M": (2000, 10000), "L": (20000, 100000)}
REPORT_RANGE = {"S": (10, 30), "M": (30, 150), "L": (200, 1000)}


def _tier(k):
    t = tier_of(k)
    return "L" if t == "X" else t


def count_overlapping(text, pat):
    c = 0
    i = text.find(pat)
    while i != -1:
        c += 1
        i = text.find(pat, i + 1)
    return c


def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[-1]


def _weights(rng, study):
    syms = list(ALPHABET)
    rng.shuffle(syms)
    if study == 3:                         # noisy radio: every symbol shows up
        w = [1.0] * 38
    elif study == 6:                       # one beacon symbol dominates
        p = rng.uniform(0.32, 0.42)
        rest = [1 / (i + 1) for i in range(37)]
        s = sum(rest)
        w = [p] + [(1 - p) * r / s for r in rest]
    else:
        a = rng.uniform(0.4, 1.1)
        w = [1 / (i + 1) ** a for i in range(38)]
    return syms, w


def _normal_log(rng, n, study):
    for _ in range(100):
        syms, w = _weights(rng, study)
        if study == 6:                     # beacons repeat the same messages
            msgs = ["".join(rng.choices(syms, w, k=rng.randint(6, 12))) for _ in range(3)]
            out, total = [], 0
            while total < n:
                piece = rng.choice(msgs) if rng.random() < 0.4 else "".join(rng.choices(syms, w, k=rng.randint(1, 6)))
                out.append(piece)
                total += len(piece)
            log = "".join(out)[:n]
        else:
            log = "".join(rng.choices(syms, w, k=n))
        if study == 3 and len(set(log)) < 31:
            continue
        if study == 6 and max(log.count(c) for c in set(log)) < 0.27 * n:
            continue
        return log
    raise RuntimeError("could not build a log")


def _trap49_log(rng, n):
    """Near-miss trap: long runs of 'A' split by a rare separator."""
    sep = [c for c in ALPHABET if c not in "AB"]
    out, total = [], 0
    while total < n:
        run = rng.randint(150, 250)
        out.append("A" * run + rng.choice(sep))
        total += run + 1
    return "".join(out)[:n]


def _patterns(rng, log, k):
    if k == 49:
        return ["AA", "AAAA", "A" * 7 + "B", "A" * 11 + "B", "A" * 19 + "B", "A" * 39 + "B"]
    occur = {0, 1} | set(rng.sample([2, 3, 4, 5], rng.randint(0, 3)))
    pats = []
    for i, m in enumerate(PATTERN_LENS):
        s = rng.randint(0, len(log) - m)
        p = log[s:s + m]
        if i not in occur:                 # break one symbol until it is absent
            while True:
                q = list(log[rng.randint(0, len(log) - m):][:m])
                j = rng.randrange(m)
                q[j] = rng.choice([c for c in ALPHABET if c != q[j]])
                p = "".join(q)
                if count_overlapping(log, p) == 0:
                    break
        pats.append(p)
    return pats


def _reports(rng, tier):
    lo, hi = REPORT_RANGE[tier]
    la = rng.randint(lo, hi)
    a = "".join(rng.choice(ALPHABET) for _ in range(la))
    b = list(a)
    for _ in range(rng.randint(max(1, la // 20), max(2, la // 4))):
        op = rng.choice("ids")
        pos = rng.randrange(len(b)) if b else 0
        if op == "i" and len(b) < hi:
            b.insert(pos, rng.choice(ALPHABET))
        elif op == "d" and len(b) > lo:
            b.pop(pos)
        elif b:
            b[pos] = rng.choice(ALPHABET)
    b = "".join(b)[:hi]
    while len(b) < lo:
        b += rng.choice(ALPHABET)
    if a == b:
        b = b[:-1] + ("A" if b[-1] != "A" else "B")
    return a, b


def build_radio(k):
    """Returns (log_parts, patterns, (report_a, report_b), edit_bound)."""
    rng = make_rng(k, "radio")
    study = scenario_of(k)
    tier = _tier(k)
    lo, hi = LOG_RANGE[tier]
    if k == 49:
        lo, hi = 50000, 100000
    n = rng.randint(lo, hi)
    log = _trap49_log(rng, n) if k == 49 else _normal_log(rng, n, study)

    parts, pos = [], 0
    while pos < n:
        size = min(10000, rng.randint(min(10000, max(100, n // 4)), 10000))
        parts.append(log[pos:pos + size])
        pos += size
    pats = _patterns(rng, log, k)
    pat_rows = [(i, p, count_overlapping(log, p)) for i, p in enumerate(pats)]
    a, b = _reports(rng, tier)
    return parts, pat_rows, (a, b), edit_distance(a, b)
