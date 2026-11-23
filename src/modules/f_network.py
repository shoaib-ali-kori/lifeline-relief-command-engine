"""Module F: network planning (minimum spanning tree).

Lay cable on the roads so that all reachable locations are linked with the
least total cable cost. Roads that are closed are not used.
Primary: Kruskal with union-find. Baselines: Prim with a heap, Prim with
an array.
"""
from src.heap import MinHeap


class UnionFind:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n

    def find(self, x):
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:       # path compression
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        return True


def usable_edges(roads, reachable_set, closed=()):
    """(cable, road_no, u, v) for open roads inside the reachable part."""
    closed = set(closed)
    out = []
    for road_no, u, v, minutes, cable in roads:
        if road_no in closed:
            continue
        if u in reachable_set and v in reachable_set:
            out.append((cable, road_no, u, v))
    return out


def kruskal(V, edges):
    """edges = list of (cable, road_no, u, v). Returns (total, road_nos).
    If the edges do not link everything we get a spanning forest."""
    edges = sorted(edges)            # sorting is not what we test here
    uf = UnionFind(V)
    total = 0
    chosen = []
    for cable, road_no, u, v in edges:
        if uf.union(u, v):
            total += cable
            chosen.append(road_no)
    return total, chosen


def prim_heap(V, edges, start):
    """Grow the tree from `start`, always adding the cheapest road that
    leaves it (heap). Only reaches the part connected to `start`."""
    adj = [[] for _ in range(V)]
    for cable, road_no, u, v in edges:
        adj[u].append((cable, road_no, v))
        adj[v].append((cable, road_no, u))
    seen = [False] * V
    heap = MinHeap()
    seen[start] = True
    for cable, road_no, v in adj[start]:
        heap.push((cable, road_no, v))
    total = 0
    chosen = []
    while len(heap):
        cable, road_no, v = heap.pop()
        if seen[v]:
            continue
        seen[v] = True
        total += cable
        chosen.append(road_no)
        for c2, r2, w in adj[v]:
            if not seen[w]:
                heap.push((c2, r2, w))
    return total, chosen


def prim_array(V, edges, start):
    """Prim with a plain array to find the next place: O(V^2)."""
    INF = float("inf")
    adj = [[] for _ in range(V)]
    for cable, road_no, u, v in edges:
        adj[u].append((cable, road_no, v))
        adj[v].append((cable, road_no, u))
    best = [INF] * V
    via = [-1] * V
    done = [False] * V
    best[start] = 0
    total = 0
    chosen = []
    for _ in range(V):
        u = -1
        low = INF
        for x in range(V):
            if not done[x] and best[x] < low:
                low = best[x]
                u = x
        if u == -1:
            break
        done[u] = True
        total += low
        if via[u] != -1:
            chosen.append(via[u])
        for cable, road_no, v in adj[u]:
            if not done[v] and cable < best[v]:
                best[v] = cable
                via[v] = road_no
    return total, chosen


def plan_cable(V, roads, reachable, closed=()):
    """Engine entry point. reachable = list of locations the HQ can reach
    today (from module B). Returns total cable cost and the road numbers."""
    rs = set(reachable)
    edges = usable_edges(roads, rs, closed)
    total, chosen = kruskal(V, edges)
    return {"total": total, "roads": chosen, "locations": len(rs),
            "edges_used": len(chosen), "edges_open": len(edges)}
