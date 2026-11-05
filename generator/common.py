"""Small helpers shared by every part of the generator.

Everything random comes from the group seed and the case number, so
running the generator twice gives the exact same file.
"""
import random

GROUP_SEED = 51


def case_id(k):
    # case k -> "51-07" style id
    return f"{GROUP_SEED}-{k:02d}"


def make_rng(k, part):
    # one separate random stream per case and per part, so changing one
    # part later does not shuffle the numbers of the other parts
    return random.Random(f"{GROUP_SEED}|{k}|{part}")


def tier_of(k):
    if k < 20:
        return "S"
    if k < 40:
        return "M"
    if k < 46:
        return "L"
    return "X"


def scenario_of(k):
    # (case_no mod 6) + 1 also gives the right study for the trap cases
    # 46 -> 5, 47 -> 6, 48 -> 1, 49 -> 2
    return (k % 6) + 1


# size ranges from the brief (Section 3), as (low, high)
RANGES = {
    "S": {"crates": (8, 20),     "V": (6, 12)},
    "M": {"crates": (40, 200),   "V": (30, 150)},
    "L": {"crates": (500, 1500), "V": (500, 2000)},
}


def size_range(k, what):
    """Range for 'crates' or 'V' for case k. Tier X uses the tier L ranges
    unless the trap says otherwise."""
    t = tier_of(k)
    if t == "X":
        if what == "crates" and k == 46:
            return (1500, 3000)
        if what == "crates" and k == 47:
            return (12, 20)       # trap allows 12..60, we stay at 12..20 (see crates.py)
        if what == "V" and k == 48:
            return (1500, 3000)
        t = "L"
    return RANGES[t][what]
