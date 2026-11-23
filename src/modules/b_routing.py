"""Module B: route planning.

Step cost from u to v = minutes of the road + penalty of v (the place we
arrive at). Closed roads are removed. From the HQ (location 0) we want:
the cheapest route and cost to a target, the set of reachable locations
and a route with the fewest roads.

Primary: Dijkstra with a binary heap for cost, BFS for reachable set and
fewest roads. Baselines: Bellman-Ford, Dijkstra with a plain array.
"""
from src.heap import MinHeap

INF = float("inf")


def build_adjacency(V, roads, penalty, closed=()):
    """adj[u] = list of (v, step_cost, road_no). Closed roads are skipped."""
    closed = set(closed)
    adj = [[] for _ in range(V)]
    for road_no, u, v, minutes, cable in roads:
        if road_no in closed:
            continue
        adj[u].append((v, minutes + penalty[v], road_no))
        adj[v].append((u, minutes + penalty[u], road_no))
    return adj


def dijkstra_heap(adj, src):
    """Returns (dist, parent). dist is INF for places we cannot reach."""
    V = len(adj)
    dist = [INF] * V
    parent = [-1] * V
    dist[src] = 0
    heap = MinHeap()
    heap.push((0, src))
    while len(heap):
        d, u = heap.pop()
        if d > dist[u]:
            continue          # old entry, a better one was already used
        for v, cost, _ in adj[u]:
            nd = d + cost
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heap.push((nd, v))
    return dist, parent


def dijkstra_array(adj, src):
    """Same answer, but finds the next place by scanning an array: O(V^2)."""
    V = len(adj)
    dist = [INF] * V
    parent = [-1] * V
    done = [False] * V
    dist[src] = 0
    for _ in range(V):
        u = -1
        best = INF
        for x in range(V):
            if not done[x] and dist[x] < best:
                best = dist[x]
                u = x
        if u == -1:
            break
        done[u] = True
        for v, cost, _ in adj[u]:
            if best + cost < dist[v]:
                dist[v] = best + cost
                parent[v] = u
    return dist, parent


def bellman_ford(adj, src):
    """Relax every road again and again until nothing changes: O(V*E)."""
    V = len(adj)
    dist = [INF] * V
    parent = [-1] * V
    dist[src] = 0
    for _ in range(V - 1):
        changed = False
        for u in range(V):
            du = dist[u]
            if du == INF:
                continue
            for v, cost, _ in adj[u]:
                if du + cost < dist[v]:
                    dist[v] = du + cost
                    parent[v] = u
                    changed = True
        if not changed:
            break
    return dist, parent


def bfs(adj, src):
    """Fewest roads. Returns (hops, parent); hops is -1 if not reachable."""
    V = len(adj)
    hops = [-1] * V
    parent = [-1] * V
    hops[src] = 0
    queue = [src]
    head = 0
    while head < len(queue):
        u = queue[head]
        head += 1
        for v, _, _ in adj[u]:
            if hops[v] == -1:
                hops[v] = hops[u] + 1
                parent[v] = u
                queue.append(v)
    return hops, parent


def path_to(parent, target):
    path = [target]
    while parent[path[-1]] != -1:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def route_cost(adj, path):
    """Cost of walking a path (uses the cheapest road between two places)."""
    total = 0
    for a, b in zip(path, path[1:]):
        best = INF
        for v, cost, _ in adj[a]:
            if v == b and cost < best:
                best = cost
        total += best
    return total


def plan_routes(V, roads, penalty, targets, closed=(), src=0):
    """Engine entry point for one closure state."""
    adj = build_adjacency(V, roads, penalty, closed)
    dist, parent = dijkstra_heap(adj, src)
    hops, hparent = bfs(adj, src)
    reachable = [x for x in range(V) if hops[x] != -1]
    out = {"reachable": reachable, "targets": {}}
    for t in targets:
        if dist[t] == INF:
            out["targets"][t] = None       # no route today
            continue
        cheap = path_to(parent, t)
        few = path_to(hparent, t)
        out["targets"][t] = {
            "cost": dist[t],
            "route": cheap,
            "roads": len(cheap) - 1,
            "fewest_roads": hops[t],
            "fewest_route": few,
            "fewest_route_cost": route_cost(adj, few),
        }
    return out


def closure_stages(waves):
    """Stage k = all roads of waves 1..k are closed (k = 0 means none)."""
    stages = [("none", set())]
    closed = set()
    for w in sorted(waves):
        closed = closed | set(waves[w])
        stages.append(("wave %d" % w, set(closed)))
    return stages
