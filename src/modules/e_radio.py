"""Module E: radio logs.

1. Phrase search: every start position of a phrase in the log, overlaps
   included. Primary: KMP. Baseline: naive search.
2. Report comparison: minimum number of insertions, deletions and
   replacements, with an edit script. Primary: DP table with backtrace.
   Extras: two-row DP (distance only) and Hirschberg (script, less memory).
3. Compact transmission: prefix-free binary code of minimum total length.
   Primary: Huffman with a heap. Baseline: fixed-length code.
"""
from src.heap import MinHeap


# ------------------------------------------------------------- search

def naive_search(text, pat):
    """Compare the phrase at every position. O(n*m) in the worst case.
    Returns start positions (0-based)."""
    n, m = len(text), len(pat)
    out = []
    for i in range(n - m + 1):
        j = 0
        while j < m and text[i + j] == pat[j]:
            j += 1
        if j == m:
            out.append(i)
    return out


def failure_table(pat):
    """fail[i] = length of the longest proper prefix of pat[:i+1] that is
    also a suffix of it."""
    m = len(pat)
    fail = [0] * m
    k = 0
    for i in range(1, m):
        while k > 0 and pat[i] != pat[k]:
            k = fail[k - 1]
        if pat[i] == pat[k]:
            k += 1
        fail[i] = k
    return fail


def kmp_search(text, pat):
    """O(n + m). Overlapping matches are found because after a match we
    fall back to fail[m-1] instead of 0."""
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return []
    fail = failure_table(pat)
    out = []
    k = 0
    for i in range(n):
        ch = text[i]
        while k > 0 and ch != pat[k]:
            k = fail[k - 1]
        if ch == pat[k]:
            k += 1
        if k == m:
            out.append(i - m + 1)
            k = fail[k - 1]
    return out


# ------------------------------------------------------- edit distance

def edit_table(a, b):
    """Full table. d[i][j] = distance between a[:i] and b[:j]."""
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        row, up = d[i], d[i - 1]
        ai = a[i - 1]
        for j in range(1, m + 1):
            if ai == b[j - 1]:
                row[j] = up[j - 1]
            else:
                x = up[j - 1]          # replace
                y = up[j]              # delete a[i-1]
                z = row[j - 1]         # insert b[j-1]
                best = x if x < y else y
                if z < best:
                    best = z
                row[j] = best + 1
    return d


def edit_script_from_table(a, b, d):
    """Walk back from the corner. Ops: ("keep", i, ch), ("replace", i, old,
    new), ("delete", i, ch), ("insert", i, ch). i is the position in a."""
    i, j = len(a), len(b)
    script = []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and a[i - 1] == b[j - 1] and d[i][j] == d[i - 1][j - 1]:
            script.append(("keep", i - 1, a[i - 1]))
            i -= 1
            j -= 1
        elif i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + 1:
            script.append(("replace", i - 1, a[i - 1], b[j - 1]))
            i -= 1
            j -= 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            script.append(("delete", i - 1, a[i - 1]))
            i -= 1
        else:
            script.append(("insert", i, b[j - 1]))
            j -= 1
    script.reverse()
    return script


def edit_distance(a, b):
    """Returns (distance, script) with the full table: O(a*b) time and memory."""
    d = edit_table(a, b)
    return d[len(a)][len(b)], edit_script_from_table(a, b, d)


def edit_distance_two_rows(a, b):
    """Distance only, memory O(len(b)). No script."""
    m = len(b)
    prev = list(range(m + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * m
        ai = a[i - 1]
        for j in range(1, m + 1):
            if ai == b[j - 1]:
                cur[j] = prev[j - 1]
            else:
                best = prev[j - 1]
                if prev[j] < best:
                    best = prev[j]
                if cur[j - 1] < best:
                    best = cur[j - 1]
                cur[j] = best + 1
        prev = cur
    return prev[m]


def _last_row(a, b):
    """Last row of the table for a against b (two rows of memory)."""
    m = len(b)
    prev = list(range(m + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * m
        ai = a[i - 1]
        for j in range(1, m + 1):
            if ai == b[j - 1]:
                cur[j] = prev[j - 1]
            else:
                best = prev[j - 1]
                if prev[j] < best:
                    best = prev[j]
                if cur[j - 1] < best:
                    best = cur[j - 1]
                cur[j] = best + 1
        prev = cur
    return prev


def hirschberg(a, b, offset=0):
    """Edit script with O(len(a)+len(b)) memory (divide and conquer).
    Positions in the script are shifted by `offset`."""
    n, m = len(a), len(b)
    if n == 0:
        return [("insert", offset, ch) for ch in b]
    if m == 0:
        return [("delete", offset + i, a[i]) for i in range(n)]
    if n == 1 or m == 1:
        _, script = edit_distance(a, b)
        return [(op[0], op[1] + offset) + op[2:] for op in script]
    mid = n // 2
    left = _last_row(a[:mid], b)
    right = _last_row(a[mid:][::-1], b[::-1])
    best_j = 0
    best = None
    for j in range(m + 1):
        total = left[j] + right[m - j]
        if best is None or total < best:
            best = total
            best_j = j
    return (hirschberg(a[:mid], b[:best_j], offset)
            + hirschberg(a[mid:], b[best_j:], offset + mid))


def apply_script(a, script):
    """Run an edit script on a and return the new text (used to check)."""
    out = []
    for op in script:
        if op[0] == "keep":
            out.append(op[2])
        elif op[0] == "replace":
            out.append(op[3])
        elif op[0] == "insert":
            out.append(op[2])
        # delete adds nothing
    return "".join(out)


def script_cost(script):
    return sum(1 for op in script if op[0] != "keep")


def edit_recursive(a, b):
    """Plain recursion, no memory of earlier answers. Exponential: only for
    tiny strings, to show why we need the table."""
    if not a:
        return len(b)
    if not b:
        return len(a)
    if a[-1] == b[-1]:
        return edit_recursive(a[:-1], b[:-1])
    return 1 + min(edit_recursive(a[:-1], b[:-1]),
                   edit_recursive(a[:-1], b),
                   edit_recursive(a, b[:-1]))


# ------------------------------------------------------------- Huffman

def count_symbols(text):
    freq = {}
    for ch in text:
        freq[ch] = freq.get(ch, 0) + 1
    return freq


def huffman_code(freq):
    """Returns {symbol: bit string}. Prefix-free with minimum total length.
    Ties are broken by a counter so the result is always the same."""
    if not freq:
        return {}
    if len(freq) == 1:
        return {s: "0" for s in freq}
    heap = MinHeap()
    nodes = []              # node id -> (left, right) or symbol
    counter = 0
    for s in sorted(freq):
        nodes.append(s)
        heap.push((freq[s], counter, counter))
        counter += 1
    while len(heap) > 1:
        f1, _, a = heap.pop()
        f2, _, b = heap.pop()
        nodes.append((a, b))
        heap.push((f1 + f2, counter, len(nodes) - 1))
        counter += 1
    root = heap.pop()[2]
    codes = {}
    stack = [(root, "")]
    while stack:
        node, bits = stack.pop()
        item = nodes[node]
        if isinstance(item, tuple):
            stack.append((item[0], bits + "0"))
            stack.append((item[1], bits + "1"))
        else:
            codes[item] = bits
    return codes


def total_bits(freq, codes):
    return sum(freq[s] * len(codes[s]) for s in freq)


def fixed_length_bits(freq):
    """Bits per symbol if every symbol gets a code of the same length."""
    k = len(freq)
    width = 1
    while (1 << width) < k:
        width += 1
    return width


def encode(text, codes):
    return "".join(codes[ch] for ch in text)


def decode(bits, codes):
    """Decode with the prefix property (check that the code works)."""
    back = {v: k for k, v in codes.items()}
    out = []
    cur = ""
    for b in bits:
        cur += b
        if cur in back:
            out.append(back[cur])
            cur = ""
    return "".join(out) if cur == "" else None


def compress_report(log):
    freq = count_symbols(log)
    codes = huffman_code(freq)
    bits = total_bits(freq, codes)
    width = fixed_length_bits(freq)
    return {
        "symbols": len(log),
        "distinct": len(freq),
        "huffman_bits": bits,
        "fixed_bits": width * len(log),
        "fixed_width": width,
        "saving_percent": 100.0 * (1 - bits / (width * len(log))) if log else 0.0,
        "top_symbol_share": max(freq.values()) / len(log) if log else 0.0,
        "codes": codes,
    }


def analyse_radio(log, patterns, report_a, report_b):
    """Engine entry point."""
    found = []
    for pat in patterns:
        found.append(kmp_search(log, pat))
    dist, script = edit_distance(report_a, report_b)
    return {"positions": found, "counts": [len(f) for f in found],
            "edit_distance": dist, "edit_script": script,
            "compression": compress_report(log)}
