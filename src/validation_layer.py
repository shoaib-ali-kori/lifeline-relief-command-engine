"""Validation layer of the engine.

Two jobs:

1. check_case(case): looks at one case before any decision module runs and
   returns a list of problems. A case with problems is rejected (the
   campaign goes on with the next case). We check what the decisions need:
   ranges, ids, references, a connected map, planted objects. The story
   rules of Phase 1 (V7, V8) stay in validator/validate.py.

2. check_*_output(...): checks the answer of a decision module by itself,
   without trusting the module (is the route a real path, does the cargo
   fit, is the cover really a cover, ...).

Nothing here uses the algorithms of the decision modules.
"""

ALPHABET = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")
PATTERN_LENGTHS = [2, 4, 8, 12, 20, 40]
PENALTIES = (0, 1, 2, 4, 6)


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def all_int(values):
    for v in values:
        if not is_int(v):
            return False
    return True


# ---------------------------------------------------------------- inputs

def check_case(c):
    """Returns a list of problem strings. Empty list = case is usable."""
    p = []
    try:
        check_header_row(c, p)
        check_crates(c, p)
        check_network(c, p)
        check_radio(c, p)
        check_windows_incidents(c, p)
        check_sites(c, p)
        check_small_modules(c, p)
    except Exception as e:      # a surprise in the data must not kill the campaign
        p.append("could not read the case (%s: %s)" % (type(e).__name__, e))
    return p


def check_header_row(c, p):
    cid = c["case_id"]
    no = c.get("case_no")
    if not (isinstance(cid, str) and len(cid) >= 4 and "-" in cid):
        p.append("case_id %r has a wrong format" % (cid,))
        return
    if not is_int(no) or not 0 <= no <= 49:
        p.append("case_no %r is not 0 to 49" % (no,))
        return
    # in the master dataset the case_id starts with the group number (which
    # is not always the seed the group used); in a single group file it is the seed
    group = c.get("group_no")
    if group is None:
        group = c.get("group_seed")
    if cid != "%s-%02d" % (group, no):
        p.append("case_id %s does not match group %s and case_no %s" % (cid, group, no))
    tier = "S" if no < 20 else "M" if no < 40 else "L" if no < 46 else "X"
    if c.get("tier") != tier:
        p.append("tier is %r, expected %s" % (c.get("tier"), tier))
    if c.get("scenario") != no % 6 + 1:
        p.append("scenario is %r, expected %d" % (c.get("scenario"), no % 6 + 1))


def check_crates(c, p):
    cr = c["crates"]
    if not cr:
        p.append("no crates")
        return
    for i, row in enumerate(cr):
        if len(row) != 6 or not all_int(row):
            p.append("crate row %d has a value that is not an integer" % (i + 1))
            return
    ids = [r[0] for r in cr]
    if ids != list(range(1, len(cr) + 1)):
        p.append("crate_id is not 1, 2, 3, ... (duplicate or gap)")
    total = 0
    for crate_id, cat, w, v, exp, serial in cr:
        if not 0 <= cat <= 4:
            p.append("crate %d: cat %d is not 0 to 4" % (crate_id, cat))
        if not 1 <= w <= 20:
            p.append("crate %d: weight %d is not 1 to 20" % (crate_id, w))
        if not 10 <= v <= 100:
            p.append("crate %d: value %d is not 10 to 100" % (crate_id, v))
        if not 0 <= exp <= 999:
            p.append("crate %d: expiry %d is not 0 to 999" % (crate_id, exp))
        if not 10000000 <= serial <= 99999999:
            p.append("crate %d: serial is not 8 digits" % crate_id)
        total += w
    if len(set(r[5] for r in cr)) != len(cr):
        p.append("serial numbers are not all different")
    cap = c.get("capacity")
    if not is_int(cap) or cap < 1:
        p.append("capacity %r is not a positive integer" % (cap,))
    elif cap > total:
        p.append("capacity %d is bigger than the total crate weight %d" % (cap, total))
    elif cap * 10 < total or cap * 10 > 7 * total:
        p.append("capacity %d is outside 10%% to 70%% of total weight %d" % (cap, total))


def check_network(c, p):
    locs = c["locations"]
    if not locs:
        p.append("no locations")
        return
    for r in locs:
        if len(r) != 3 or not is_int(r[0]) or not is_int(r[2]):
            p.append("location rows must be (loc_id, type, penalty) with integers")
            return
    V = len(locs)
    if [r[0] for r in locs] != list(range(V)):
        p.append("loc_id is not 0 to V-1")
        return
    for loc_id, typ, pen in locs:
        if typ not in ("D", "S", "H", "J"):
            p.append("location %d has type %r" % (loc_id, typ))
        if pen not in PENALTIES:
            p.append("location %d has penalty %d" % (loc_id, pen))
    if locs[0][1] != "D" or locs[0][2] != 0:
        p.append("location 0 must be the HQ (type D, penalty 0)")
    kinds = [r[1] for r in locs]
    if "S" not in kinds or "H" not in kinds:
        p.append("there must be at least one shelter and one hospital")

    # targets
    t = c["targets"]
    if not all_int(t) or len(set(t)) != 3:
        p.append("the three targets must be three different integers")
    else:
        for x in t:
            if not 0 < x < V:
                p.append("target %d does not exist (or is the HQ)" % x)
            elif kinds[x] not in ("S", "H"):
                p.append("target %d is not a shelter or hospital" % x)

    # roads
    roads = c["roads"]
    E = len(roads)
    for r in roads:
        if len(r) != 5 or not all_int(r):
            p.append("a road row has a value that is not an integer")
            return
    if [r[0] for r in roads] != list(range(E)):
        p.append("road_no is not 0, 1, 2, ...")
    if not V - 1 <= E <= 3 * V:
        p.append("E = %d is outside V-1 to 3V (V = %d)" % (E, V))
    seen = set()
    adj = [[] for _ in range(V)]
    for road_no, u, v, minutes, cable in roads:
        if not (0 <= u < v < V):
            p.append("road %d: needs 0 <= u < v < V (u=%d, v=%d)" % (road_no, u, v))
            continue
        if (u, v) in seen:
            p.append("road %d repeats the pair (%d, %d)" % (road_no, u, v))
        seen.add((u, v))
        if not 1 <= minutes <= 60:
            p.append("road %d: minutes %d is not 1 to 60" % (road_no, minutes))
        if not 1 <= cable <= 100:
            p.append("road %d: cable %d is not 1 to 100" % (road_no, cable))
        adj[u].append(v)
        adj[v].append(u)
    # connected before closures
    seen_nodes = [False] * V
    seen_nodes[0] = True
    stack = [0]
    count = 1
    while stack:
        x = stack.pop()
        for y in adj[x]:
            if not seen_nodes[y]:
                seen_nodes[y] = True
                count += 1
                stack.append(y)
    if count != V:
        p.append("the map is not connected before closures (%d of %d reachable)" % (count, V))

    # waves
    waves = c["waves"]
    if waves:
        # some groups number the waves from 0, others from 1; both are fine
        keys = sorted(waves.keys())
        if keys != list(range(1, len(waves) + 1)) and keys != list(range(len(waves))):
            p.append("wave numbers are not 1, 2, 3, ... (or 0, 1, 2, ...)")
        used = set()
        limit = max(1, E // 4)
        for w, rl in waves.items():
            if not 1 <= len(rl) <= limit:
                p.append("wave %s has %d roads, allowed 1 to %d" % (w, len(rl), limit))
            for rn in rl:
                if not is_int(rn) or not 0 <= rn < E:
                    p.append("wave %s names road %r which does not exist" % (w, rn))
                elif rn in used:
                    p.append("road %d is in more than one wave (or twice)" % rn)
                used.add(rn)
    else:
        p.append("no closure waves")


def check_radio(c, p):
    parts = c["log_parts"]
    if not parts:
        p.append("no radio log")
        return
    nos = [x[0] for x in parts]
    if nos != list(range(1, len(parts) + 1)):
        p.append("log parts are not numbered 1, 2, 3, ...")
    for no, text in parts:
        if not isinstance(text, str) or len(text) > 10000:
            p.append("log part %s is not text of at most 10,000 symbols" % no)
    log = c["log"]
    bad = set(log) - ALPHABET
    if bad:
        p.append("radio log has symbols outside the 38-symbol alphabet: %s" % sorted(bad)[:5])
    pats = c["patterns"]
    if [x[0] for x in pats] != list(range(6)):
        p.append("pattern_no is not 0 to 5")
    else:
        for (no, pat, cnt), want in zip(pats, PATTERN_LENGTHS):
            if not isinstance(pat, str) or len(pat) != want:
                p.append("pattern %d should have length %d" % (no, want))
            elif set(pat) - ALPHABET:
                p.append("pattern %d has a symbol outside the alphabet" % no)
            if not is_int(cnt) or cnt < 0:
                p.append("pattern %d has a bad count" % no)
    a, b = c["report_a"], c["report_b"]
    if not isinstance(a, str) or not isinstance(b, str) or not a or not b:
        p.append("reports must be non-empty text")
    else:
        if set(a) - ALPHABET or set(b) - ALPHABET:
            p.append("a report has a symbol outside the alphabet")
        eb = c.get("edit_bound")
        if not is_int(eb) or eb < 0 or eb > len(a) + len(b):
            p.append("edit_bound %r is not between 0 and len(a)+len(b)" % (eb,))


def check_windows_incidents(c, p):
    win = c["windows"]
    if not win:
        p.append("no windows")
    for r in win:
        if len(r) != 4 or not all_int(r):
            p.append("a window row has a value that is not an integer")
            win = []
            break
    if win:
        if [r[0] for r in win] != list(range(1, len(win) + 1)):
            p.append("window_id is not 1, 2, 3, ...")
        for wid, s, f, v in win:
            if not 0 <= s < f <= 1440:
                p.append("window %d: needs 0 <= start < finish <= 1440" % wid)
            elif not 5 <= f - s <= 480:
                p.append("window %d: duration %d is not 5 to 480" % (wid, f - s))
            if not 1 <= v <= 100:
                p.append("window %d: value %d is not 1 to 100" % (wid, v))
    inc = c["incidents"]
    if not inc:
        p.append("no incidents")
        return
    for r in inc:
        if len(r) != 3 or not all_int(r):
            p.append("an incident row has a value that is not an integer")
            return
    if [r[0] for r in inc] != list(range(1, len(inc) + 1)):
        p.append("alarm_id is not 1, 2, 3, ...")
    if inc[0][1] != 0:
        p.append("the first alarm must be at tick 0")
    last = 0
    for aid, tick, pr in inc:
        if tick < last:
            p.append("alarm %d: tick goes back (%d after %d)" % (aid, tick, last))
        last = max(last, tick)
        if not 1 <= pr <= 10:
            p.append("alarm %d: priority %d is not 1 to 10" % (aid, pr))


def tour_length(sites, order):
    total = 0
    n = len(order)
    for i in range(n):
        a = sites[order[i]]
        b = sites[order[(i + 1) % n]]
        total += abs(a[0] - b[0]) + abs(a[1] - b[1])
    return total


def check_sites(c, p):
    sites = c["sites"]
    if not sites:
        p.append("no sites")
        return
    for r in sites:
        if len(r) != 3 or not all_int(r):
            p.append("a site row has a value that is not an integer")
            return
    n = len(sites)
    if [r[0] for r in sites] != list(range(n)):
        p.append("site_no is not 0 to n-1")
        return
    pts = [(r[1], r[2]) for r in sites]
    for i, (x, y) in enumerate(pts):
        if not (0 <= x <= 999 and 0 <= y <= 999):
            p.append("site %d is outside 0..999" % i)
    if len(set(pts)) != n:
        p.append("two sites are at the same place")
    tour = c["tour"]
    if not all_int([r[0] for r in tour] + [r[1] for r in tour]):
        p.append("tour rows must be integers")
        return
    order = [r[1] for r in tour]
    if [r[0] for r in tour] != list(range(n)) or sorted(order) != list(range(n)):
        p.append("the planted tour is not a permutation of all sites")
    elif order[0] != 0:
        p.append("the planted tour must start at site 0")
    elif tour_length(pts, order) != c.get("tour_length"):
        p.append("tour_length %r is not the length of the planted tour (%d)"
                 % (c.get("tour_length"), tour_length(pts, order)))


def check_small_modules(c, p):
    # chain
    dims = c["dims"]
    if not all_int([r[0] for r in dims] + [r[1] for r in dims]) or len(dims) < 2:
        p.append("pipeline_dims must have at least 2 integer rows")
    else:
        if [r[0] for r in dims] != list(range(len(dims))):
            p.append("pipeline idx is not 0 to n")
        for idx, d in dims:
            if not 2 <= d <= 100:
                p.append("pipeline dim %d is not 2 to 100" % idx)
    # drum
    drum = c["drum"]
    if not drum or not all_int([r[0] for r in drum] + [r[1] for r in drum]):
        p.append("drum_prices must have integer rows")
    else:
        L = len(drum)
        if [r[0] for r in drum] != list(range(1, L + 1)):
            p.append("drum lengths are not 1 to L")
        else:
            for length, price in drum:
                if not 1 <= price <= 500:
                    p.append("drum price for length %d is not 1 to 500" % length)
            # prices must not all be proportional to length
            if all(drum[j][1] * 1 == drum[0][1] * (j + 1) for j in range(L)):
                p.append("drum prices are all proportional to length")
    # sensors
    n = c.get("sensor_nodes")
    k = c.get("sensor_k")
    edges = c["sensor_edges"]
    if not (is_int(n) and is_int(k)) or n < 2:
        p.append("sensor_nodes and sensor_k must be integers")
    else:
        if not 2 <= k <= n // 2:
            p.append("sensor_k %d is not 2 to n/2 (n = %d)" % (k, n))
        seen = set()
        for e in edges:
            if len(e) != 2 or not all_int(e):
                p.append("a sensor edge is not two integers")
                return
            u, v = e
            if not (0 <= u < v < n):
                p.append("sensor edge (%s, %s) needs 0 <= u < v < n" % (u, v))
            if (u, v) in seen:
                p.append("sensor edge (%d, %d) is repeated" % (u, v))
            seen.add((u, v))
        if len(edges) < n - 1:
            p.append("fewer than n-1 sensor edges")
        cover = c["cover"]
        if len(set(cover)) != len(cover) or len(cover) != k:
            p.append("planted cover must have sensor_k different nodes")
        elif not all_int(cover) or any(not 0 <= x < n for x in cover):
            p.append("a cover node does not exist")
        else:
            cs = set(cover)
            for u, v in edges:
                if u not in cs and v not in cs:
                    p.append("planted cover misses edge (%d, %d)" % (u, v))
                    break
    # safety rules
    nv = c.get("safety_vars")
    rules = c["rules"]
    if not is_int(nv) or nv < 3:
        p.append("safety_vars must be an integer of at least 3")
    else:
        if [r[0] for r in rules] != list(range(1, len(rules) + 1)) and \
           [r[0] for r in rules] != list(range(len(rules))):
            p.append("rule_no is not consecutive")
        for r in rules:
            lits = r[1:]
            if len(lits) != 3 or not all_int(lits) or 0 in lits:
                p.append("rule %s needs three non-zero integers" % r[0])
                continue
            if any(abs(x) > nv for x in lits) or len(set(abs(x) for x in lits)) != 3:
                p.append("rule %s must use three different switches 1..%d" % (r[0], nv))
        ps = c["planted_switches"]
        if [r[0] for r in ps] != list(range(1, nv + 1)):
            p.append("planted switches are not 1 to safety_vars")
        else:
            val = {s: v for s, v in ps}
            for r in rules:
                ok = False
                for x in r[1:]:
                    if (x > 0 and val.get(x) == 1) or (x < 0 and val.get(-x) == 0):
                        ok = True
                if not ok:
                    p.append("planted switches break rule %s" % r[0])
                    break
    # rations
    rat = c["rations"]
    if not rat or not all_int([r[0] for r in rat] + [r[1] for r in rat] + [r[2] for r in rat]):
        p.append("rations must have integer rows")
    else:
        if [r[0] for r in rat] != list(range(len(rat))):
            p.append("ration item is not 0, 1, 2, ...")
        total = 0
        for item, value, planted in rat:
            if not 1 <= value <= 1000:
                p.append("ration %d: value %d is not 1 to 1000" % (item, value))
            if planted not in (0, 1):
                p.append("ration %d: planted must be 0 or 1" % item)
            elif planted == 1:
                total += value
        t = c.get("rations_target")
        if not is_int(t) or t <= 0:
            p.append("rations_target must be positive")
        elif total != t:
            p.append("planted rations add up to %d, rations_target is %d" % (total, t))


# --------------------------------------------------------------- outputs
# Each function returns a list of problems (empty = the answer is fine).

def check_inventory_output(c, chosen, claimed_value, crates=None):
    """chosen = list of crate_ids."""
    crates = crates if crates is not None else c["crates"]
    by_id = {r[0]: r for r in crates}
    p = []
    if len(set(chosen)) != len(chosen):
        p.append("a crate is loaded twice")
    w = v = 0
    for cid in chosen:
        if cid not in by_id:
            p.append("crate %s does not exist" % cid)
            continue
        w += by_id[cid][2]
        v += by_id[cid][3]
    if w > c["capacity"]:
        p.append("load weighs %d, capacity is %d" % (w, c["capacity"]))
    if v != claimed_value:
        p.append("load is worth %d, module said %d" % (v, claimed_value))
    return p


def road_lookup(c):
    """(u, v) -> (minutes, road_no) for u < v. A road row is
    (road_no, u, v, minutes, cable)."""
    return {(r[1], r[2]): (r[3], r[0]) for r in c["roads"]}


def check_route_output(c, route, cost, closed, lookup=None):
    """route = list of locations from the HQ to a target, cost = claimed cost."""
    lookup = lookup if lookup is not None else road_lookup(c)
    pen = [r[2] for r in c["locations"]]
    p = []
    if not route or route[0] != 0:
        return ["route does not start at the HQ"]
    total = 0
    for a, b in zip(route, route[1:]):
        key = (a, b) if a < b else (b, a)
        if key not in lookup:
            p.append("no road between %d and %d" % (a, b))
            continue
        minutes, road_no = lookup[key]
        if road_no in closed:
            p.append("route uses closed road %d" % road_no)
        total += minutes + pen[b]
    if not p and total != cost:
        p.append("route costs %d, module said %d" % (total, cost))
    return p


def check_schedule_output(c, ids, claimed_count, claimed_value):
    by_id = {r[0]: r for r in c["windows"]}
    p = []
    if len(set(ids)) != len(ids):
        p.append("a window is chosen twice")
    wins = []
    for i in ids:
        if i not in by_id:
            p.append("window %s does not exist" % i)
        else:
            wins.append(by_id[i])
    wins.sort(key=lambda r: (r[1], r[2]))
    for a, b in zip(wins, wins[1:]):
        if b[1] < a[2]:
            p.append("windows %d and %d overlap" % (a[0], b[0]))
            break
    if len(ids) != claimed_count:
        p.append("count is %d, module said %d" % (len(ids), claimed_count))
    if sum(r[3] for r in wins) != claimed_value:
        p.append("value is %d, module said %d" % (sum(r[3] for r in wins), claimed_value))
    return p


def check_queue_output(c, order):
    """order = list of (alarm_id, tick_answered). One alarm per tick,
    never before it arrived, and the most urgent one that is waiting."""
    inc = c["incidents"]
    p = []
    if sorted(a for a, _ in order) != [r[0] for r in inc]:
        return ["not every alarm is answered exactly once"]
    arrive = {r[0]: r[1] for r in inc}
    prio = {r[0]: r[2] for r in inc}
    last_tick = -1
    for a, t in order:
        if t <= last_tick:
            p.append("two alarms answered in one tick (tick %d)" % t)
            break
        if t < arrive[a]:
            p.append("alarm %d answered before it arrived" % a)
            break
        last_tick = t
    # check urgency: nobody waiting may be more urgent than the answered one
    if not p:
        # for every answered alarm, look at the alarms that were waiting
        # (arrived <= t, answered later). Done with a sweep over ticks.
        by_arrival = sorted(inc, key=lambda r: (r[1], r[0]))
        waiting = []   # (-priority, alarm_id)
        j = 0
        for a, t in order:
            while j < len(by_arrival) and by_arrival[j][1] <= t:
                waiting.append((-by_arrival[j][2], by_arrival[j][0]))
                j += 1
            best = min(waiting)
            if best != (-prio[a], a):
                p.append("at tick %d alarm %d was answered but %d was more urgent" % (t, a, best[1]))
                break
            waiting.remove(best)
    return p


def check_cable_output(c, chosen_road_nos, total, reachable):
    by_no = {r[0]: r for r in c["roads"]}
    p = []
    reach = set(reachable)
    cost = 0
    parent = {x: x for x in reach}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for rn in chosen_road_nos:
        r = by_no.get(rn)
        if r is None:
            p.append("road %s does not exist" % rn)
            continue
        if r[1] not in reach or r[2] not in reach:
            p.append("road %d leaves the reachable part" % rn)
            continue
        a, b = find(r[1]), find(r[2])
        if a == b:
            p.append("road %d closes a loop" % rn)
        parent[a] = b
        cost += r[4]
    if not p:
        roots = set(find(x) for x in reach)
        if len(roots) != 1:
            p.append("the chosen roads do not link all %d reachable locations" % len(reach))
        if cost != total:
            p.append("cable costs %d, module said %d" % (cost, total))
    return p


def check_bracketing_output(dims, text, claimed_cost):
    """text like ((A1 A2) A3): recompute the number of multiplications."""
    # tokens: ( ) A<number>
    stack = []
    cost = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "(":
            stack.append("(")
            i += 1
        elif ch == ")":
            right = stack.pop()
            left = stack.pop()
            stack.pop()   # the "("
            cost += left[0] * left[1] * right[1]
            stack.append((left[0], right[1]))
            i += 1
        elif ch == "A":
            j = i + 1
            while j < n and text[j].isdigit():
                j += 1
            k = int(text[i + 1:j])
            stack.append((dims[k - 1], dims[k]))
            i = j
        else:
            i += 1
    if len(stack) != 1:
        return ["bracketing is not a single product"]
    if cost != claimed_cost:
        return ["bracketing costs %d, module said %d" % (cost, claimed_cost)]
    return []


def check_cuts_output(prices, pieces, L, claimed):
    if sum(pieces) != L:
        return ["pieces add up to %d, drum is %d" % (sum(pieces), L)]
    if any(x < 1 or x > L for x in pieces):
        return ["a piece has a wrong length"]
    got = sum(prices[x - 1] for x in pieces)
    if got != claimed:
        return ["pieces are worth %d, module said %d" % (got, claimed)]
    return []


def check_assignment_output(nv, rules, assign):
    """assign = dict switch -> 0/1. Returns problems."""
    for r in rules:
        ok = False
        for x in r[1:]:
            if (x > 0 and assign.get(x) == 1) or (x < 0 and assign.get(-x) == 0):
                ok = True
        if not ok:
            return ["rule %s is broken" % r[0]]
    return []


def check_rations_output(rations, chosen, target):
    vals = {r[0]: r[1] for r in rations}
    if len(set(chosen)) != len(chosen) or any(i not in vals for i in chosen):
        return ["chosen items are not distinct existing items"]
    s = sum(vals[i] for i in chosen)
    if s != target:
        return ["chosen items add up to %d, target is %d" % (s, target)]
    return []


def check_tour_output(sites, order, claimed):
    n = len(sites)
    if sorted(order) != list(range(n)) or order[0] != 0:
        return ["tour is not a permutation of all sites starting at 0"]
    pts = [(r[1], r[2]) for r in sites]
    got = tour_length(pts, order)
    if got != claimed:
        return ["tour length is %d, module said %d" % (got, claimed)]
    return []


def check_cover_output(edges, cover, k):
    cs = set(cover)
    if len(cs) != len(cover):
        return ["a node is listed twice"]
    for u, v in edges:
        if u not in cs and v not in cs:
            return ["edge (%d, %d) is not touched" % (u, v)]
    if len(cover) > k:
        return ["cover has %d nodes, more than k = %d" % (len(cover), k)]
    return []
