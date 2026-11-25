"""Module I: nearest sites and checksums.

1. Closest pair of sites (squared Euclidean distance, integers).
   Primary: divide and conquer O(n log n). Baseline: all pairs O(n^2).
2. Product of two long decimal numbers built from the crate serials.
   Primary: Karatsuba with a small-size cutoff. Baseline: schoolbook.

The two numbers: X = the serials written one after the other in crate_id
order, Y = the serials written in the opposite order (last crate first).
Each serial has 8 digits, so each number has 8 * (number of crates) digits.
"""

# ---------------------------------------------------------- closest pair


def d2(p, q):
    dx = p[0] - q[0]
    dy = p[1] - q[1]
    return dx * dx + dy * dy


def closest_pair_brute(pts):
    """Returns (squared distance, i, j) with i < j."""
    best = None
    bi = bj = -1
    n = len(pts)
    for i in range(n):
        for j in range(i + 1, n):
            d = d2(pts[i], pts[j])
            if best is None or d < best:
                best, bi, bj = d, i, j
    return best, bi, bj


def closest_pair_dc(pts):
    """Divide and conquer. Sort by x once, then split in the middle, solve
    both halves, and look only at the narrow strip around the middle line.
    The halves come back sorted by y (merge step), so the strip needs no
    extra sorting. Returns (squared distance, i, j)."""
    idx = sorted(range(len(pts)), key=lambda i: (pts[i][0], pts[i][1]))
    px = [pts[i] for i in idx]

    best = [None, -1, -1]

    def update(a, b):
        d = d2(px[a], px[b])
        if best[0] is None or d < best[0]:
            best[0], best[1], best[2] = d, a, b

    def rec(lo, hi):
        """Solve px[lo:hi]; return the indices in that range sorted by y."""
        n = hi - lo
        if n <= 3:
            for a in range(lo, hi):
                for b in range(a + 1, hi):
                    update(a, b)
            return sorted(range(lo, hi), key=lambda t: px[t][1])
        mid = (lo + hi) // 2
        mid_x = px[mid][0]
        left = rec(lo, mid)
        right = rec(mid, hi)
        # merge by y
        merged = []
        a = b = 0
        while a < len(left) and b < len(right):
            if px[left[a]][1] <= px[right[b]][1]:
                merged.append(left[a])
                a += 1
            else:
                merged.append(right[b])
                b += 1
        merged.extend(left[a:])
        merged.extend(right[b:])
        # strip: points closer than the best distance to the middle line
        strip = []
        for t in merged:
            dx = px[t][0] - mid_x
            if dx * dx < best[0]:
                strip.append(t)
        for a in range(len(strip)):
            for b in range(a + 1, len(strip)):
                dy = px[strip[b]][1] - px[strip[a]][1]
                if dy * dy >= best[0]:
                    break
                update(strip[a], strip[b])
        return merged

    rec(0, len(px))
    i, j = idx[best[1]], idx[best[2]]
    return best[0], min(i, j), max(i, j)


# ------------------------------------------------------ long multiplication

BASE_DIGITS = 4
BASE = 10 ** BASE_DIGITS


def to_limbs(digits):
    """Decimal string -> list of limbs (4 digits each), least significant first."""
    out = []
    end = len(digits)
    while end > 0:
        start = max(0, end - BASE_DIGITS)
        out.append(int(digits[start:end]))
        end = start
    return out


def from_limbs(limbs):
    """Carry and turn the limbs back into a decimal string."""
    limbs = list(limbs)
    carry = 0
    for i in range(len(limbs)):
        v = limbs[i] + carry
        limbs[i] = v % BASE
        carry = v // BASE
    while carry:
        limbs.append(carry % BASE)
        carry //= BASE
    while len(limbs) > 1 and limbs[-1] == 0:
        limbs.pop()
    text = str(limbs[-1]) + "".join("%04d" % x for x in reversed(limbs[:-1]))
    return text


def schoolbook(a, b):
    """Every limb of a times every limb of b: O(len(a) * len(b))."""
    out = [0] * (len(a) + len(b))
    for i, x in enumerate(a):
        if x == 0:
            continue
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def _add(a, b):
    if len(a) < len(b):
        a, b = b, a
    out = list(a)
    for i, x in enumerate(b):
        out[i] += x
    return out


def _sub(a, b):
    out = list(a)
    for i, x in enumerate(b):
        out[i] -= x
    return out


def karatsuba(a, b, cutoff=24):
    """Three half-size products instead of four. The limbs are treated as
    coefficients and carried only at the end, so no carry work inside."""
    n = max(len(a), len(b))
    if len(a) <= cutoff or len(b) <= cutoff:
        return schoolbook(a, b)
    half = n // 2
    a0, a1 = a[:half], a[half:]
    b0, b1 = b[:half], b[half:]
    z0 = karatsuba(a0, b0, cutoff) if a0 and b0 else []
    z2 = karatsuba(a1, b1, cutoff) if a1 and b1 else []
    z1 = _sub(_sub(karatsuba(_add(a0, a1), _add(b0, b1), cutoff), z0), z2)
    out = [0] * (len(a) + len(b))
    for i, x in enumerate(z0):
        out[i] += x
    for i, x in enumerate(z1):
        out[i + half] += x
    for i, x in enumerate(z2):
        out[i + 2 * half] += x
    return out


def multiply_text(x_text, y_text, method="karatsuba"):
    a, b = to_limbs(x_text), to_limbs(y_text)
    prod = karatsuba(a, b) if method == "karatsuba" else schoolbook(a, b)
    return from_limbs(prod)


def serial_numbers(crates):
    """The two long numbers of this module (see the top of the file)."""
    serials = [str(r[5]) for r in crates]
    return "".join(serials), "".join(reversed(serials))


def checksum(crates, method="karatsuba"):
    x, y = serial_numbers(crates)
    p = multiply_text(x, y, method)
    return {"digits_x": len(x), "digits_y": len(y), "product": p,
            "product_digits": len(p)}


def nearest_sites(sites):
    """Engine entry point. sites = rows (site_no, x, y)."""
    pts = [(r[1], r[2]) for r in sites]
    d, i, j = closest_pair_dc(pts)
    return {"d2": d, "site_a": i, "site_b": j}
