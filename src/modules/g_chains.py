"""Module G: chains and cuts.

Matrix chain: fewest scalar multiplications (p-by-q times q-by-r costs
p*q*r). Primary: bottom-up DP, O(n^3). Baselines: left to right, plain
recursion (tiny n only).

Drum: cut a drum of length L into pieces with the most total price.
Primary: bottom-up DP, O(L^2). Baselines: greedy by price per length,
brute force (tier S only).
"""


# --------------------------------------------------------- matrix chain

def matrix_chain_dp(dims):
    """dims has n+1 numbers, matrix i is dims[i-1] x dims[i] (i = 1..n).
    Returns (min cost, bracketing text like ((A1 A2) A3))."""
    n = len(dims) - 1
    if n == 1:
        return 0, "A1"
    cost = [[0] * (n + 1) for _ in range(n + 1)]
    split = [[0] * (n + 1) for _ in range(n + 1)]
    for length in range(2, n + 1):
        for i in range(1, n - length + 2):
            j = i + length - 1
            best = None
            best_k = i
            di = dims[i - 1]
            dj = dims[j]
            row_i = cost[i]
            for k in range(i, j):
                c = row_i[k] + cost[k + 1][j] + di * dims[k] * dj
                if best is None or c < best:
                    best = c
                    best_k = k
            cost[i][j] = best
            split[i][j] = best_k
    return cost[1][n], bracket_text(split, 1, n)


def bracket_text(split, i, j):
    """Build the text from the split table without recursion (n can be 300)."""
    out = []
    stack = [("go", i, j)]
    while stack:
        item = stack.pop()
        if item[0] == "txt":
            out.append(item[1])
            continue
        _, a, b = item
        if a == b:
            out.append("A%d" % a)
        else:
            k = split[a][b]
            stack.append(("txt", ")"))
            stack.append(("go", k + 1, b))
            stack.append(("txt", " "))
            stack.append(("go", a, k))
            stack.append(("txt", "("))
    return "".join(out)


def left_to_right_cost(dims):
    """Multiply (((A1 A2) A3) ...). The simple way to do it."""
    total = 0
    rows = dims[0]
    for k in range(1, len(dims) - 1):
        total += rows * dims[k] * dims[k + 1]
    return total


def matrix_chain_recursive(dims, i=1, j=None):
    """Try every bracketing without remembering anything. Tiny n only."""
    if j is None:
        j = len(dims) - 1
    if i == j:
        return 0
    best = None
    for k in range(i, j):
        c = (matrix_chain_recursive(dims, i, k) + matrix_chain_recursive(dims, k + 1, j)
             + dims[i - 1] * dims[k] * dims[j])
        if best is None or c < best:
            best = c
    return best


# ----------------------------------------------------------------- drum

def drum_dp(prices, L):
    """prices[j-1] = price of a piece of length j. Returns (best price,
    list of piece lengths)."""
    best = [0] * (L + 1)
    first = [0] * (L + 1)
    for length in range(1, L + 1):
        top = -1
        top_cut = 1
        for cut in range(1, length + 1):
            v = prices[cut - 1] + best[length - cut]
            if v > top:
                top = v
                top_cut = cut
        best[length] = top
        first[length] = top_cut
    pieces = []
    rest = L
    while rest > 0:
        pieces.append(first[rest])
        rest -= first[rest]
    return best[L], pieces


def drum_greedy(prices, L):
    """Always cut the piece with the best price per length that still fits.
    Quick, but not always the best."""
    order = sorted(range(1, L + 1), key=lambda j: (-prices[j - 1] / j, j))
    rest = L
    total = 0
    pieces = []
    for j in order:
        while j <= rest:
            rest -= j
            total += prices[j - 1]
            pieces.append(j)
    return total, pieces


def drum_brute_force(prices, L):
    """Try every way to cut (2^(L-1) ways). Tier S only."""
    if L == 0:
        return 0
    best = 0
    for cut in range(1, L + 1):
        v = prices[cut - 1] + drum_brute_force(prices, L - cut)
        if v > best:
            best = v
    return best


def plan_chain_and_drum(dim_rows, drum_rows):
    """Engine entry point. dim_rows = (idx, dim), drum_rows = (length, price)."""
    dims = [r[1] for r in dim_rows]
    prices = [r[1] for r in drum_rows]
    L = len(prices)
    cost, text = matrix_chain_dp(dims)
    best, pieces = drum_dp(prices, L)
    return {"chain_cost": cost, "bracketing": text,
            "left_to_right_cost": left_to_right_cost(dims),
            "n_matrices": len(dims) - 1,
            "drum_length": L, "drum_price": best, "pieces": pieces,
            "drum_greedy_price": drum_greedy(prices, L)[0]}
