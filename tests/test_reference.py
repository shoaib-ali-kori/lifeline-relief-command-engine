"""Reference tests: our algorithms against (a) the claims and counts that
Phase 1 computed with other methods, and (b) a second implementation on
random inputs."""
import random
import sys
import unittest

import tests.helpers as T
from src import synth as S
from src.modules import a_inventory as A, b_routing as B, c_scheduling as C, d_queue as D
from src.modules import e_radio as E, f_network as F, g_chains as G, h_hard as H, i_geometry as I

sys.set_int_max_str_digits(0)


class TestAgainstPhase1Claims(unittest.TestCase):
    """The 20 tier S cases come with exhaustive-search optima."""

    def test_claims(self):
        for c in T.tier_s_cases():
            cl = c["claims"]
            w = [r[2] for r in c["crates"]]
            v = [r[3] for r in c["crates"]]
            self.assertEqual(A.knapsack_dp(w, v, c["capacity"])[0], cl["cargo_opt"], c["case_id"])
            res = C.schedule(c["windows"])
            self.assertEqual(res["count"], cl["window_count_opt"], c["case_id"])
            self.assertEqual(res["value"], cl["window_value_opt"], c["case_id"])
            prices = [r[1] for r in c["drum"]]
            self.assertEqual(G.drum_dp(prices, len(prices))[0], cl["drum_opt"], c["case_id"])
            pts = [(r[1], r[2]) for r in c["sites"]]
            self.assertEqual(H.held_karp(pts)[0], cl["tour_opt"], c["case_id"])
            edges = [tuple(e) for e in c["sensor_edges"]]
            self.assertEqual(len(H.smallest_cover(c["sensor_nodes"], edges)), cl["cover_min"], c["case_id"])

    def test_pattern_counts_and_edit_bound(self):
        for c in T.tier_s_cases():
            for no, pat, count in c["patterns"]:
                self.assertEqual(len(E.kmp_search(c["log"], pat)), count, (c["case_id"], no))
            d = E.edit_distance(c["report_a"], c["report_b"])[0]
            self.assertLessEqual(d, c["edit_bound"], c["case_id"])

    def test_planted_objects_are_found(self):
        for c in T.tier_s_cases():
            vals = [r[1] for r in c["rations"]]
            items = H.subset_sum_bits(vals, c["rations_target"])
            self.assertEqual(sum(vals[i] for i in items), c["rations_target"])
            assign, status, _ = H.dpll(c["safety_vars"], c["rules"])
            self.assertEqual(status, "sat")


class TestTwoImplementations(unittest.TestCase):
    def test_knapsack_vs_brute_force(self):
        rng = random.Random(1)
        for _ in range(60):
            n = rng.randint(1, 14)
            w = [rng.randint(1, 20) for _ in range(n)]
            v = [rng.randint(10, 100) for _ in range(n)]
            W = rng.randint(1, max(1, sum(w)))
            self.assertEqual(A.knapsack_dp(w, v, W)[0], A.brute_force(w, v, W)[0])
            self.assertEqual(A.knapsack_value_only(w, v, W), A.knapsack_dp(w, v, W)[0])

    def test_shortest_routes_three_ways(self):
        for seed in range(15):
            V = 5 + seed * 4
            roads, pen, src = S.graph(V, int(2.2 * V), seed=seed)
            closed = set(random.Random(seed).sample(range(len(roads)), len(roads) // 5))
            adj = B.build_adjacency(V, roads, pen, closed)
            a = B.dijkstra_heap(adj, src)[0]
            self.assertEqual(a, B.dijkstra_array(adj, src)[0])
            self.assertEqual(a, B.bellman_ford(adj, src)[0])
            hops = B.bfs(adj, src)[0]
            for x in range(V):
                self.assertEqual(a[x] == B.INF, hops[x] == -1)

    def test_scheduling(self):
        for seed in range(30):
            win = S.windows(random.Random(seed).randint(3, 14), seed=seed)
            cnt, val = C.brute_force(win)
            self.assertEqual(len(C.greedy_count(win)), cnt)
            self.assertEqual(C.dp_value(win)[0], val)
            self.assertEqual(C.dp_value(win, fast=False)[0], val)

    def test_queue(self):
        for seed in range(10):
            al = S.alarms(random.Random(seed).randint(1, 300), rate=random.Random(seed).choice([0.5, 1.0, 1.5]),
                          seed=seed)
            h = D.release_heap(al)["order"]
            self.assertEqual(h, D.release_scan(al)["order"])
            self.assertEqual(h, D.release_buckets(al)["order"])

    def test_search(self):
        rng = random.Random(4)
        for _ in range(40):
            text = "".join(rng.choice("AB") for _ in range(rng.randint(1, 80)))
            pat = "".join(rng.choice("AB") for _ in range(rng.randint(1, 5)))
            self.assertEqual(E.kmp_search(text, pat), E.naive_search(text, pat))

    def test_edit_distance_variants(self):
        for seed in range(25):
            a, b = S.edit_pair(random.Random(seed).randint(1, 40), seed=seed)
            d = E.edit_distance(a, b)[0]
            self.assertEqual(d, E.edit_distance_two_rows(a, b))
            h = E.hirschberg(a, b)
            self.assertEqual(E.script_cost(h), d)
            self.assertEqual(E.apply_script(a, h), b)

    def test_mst(self):
        for seed in range(15):
            V = 5 + seed * 6
            roads, pen, src = S.graph(V, int(2.5 * V), seed=seed)
            edges = [(c, rn, u, v) for rn, u, v, m, c in roads]
            k = F.kruskal(V, edges)[0]
            self.assertEqual(k, F.prim_heap(V, edges, 0)[0])
            self.assertEqual(k, F.prim_array(V, edges, 0)[0])

    def test_chain_and_drum(self):
        for seed in range(20):
            n = random.Random(seed).randint(1, 8)
            dims = S.chain(n, seed=seed)
            self.assertEqual(G.matrix_chain_dp(dims)[0], G.matrix_chain_recursive(dims))
            L = random.Random(seed).randint(1, 12)
            pr = S.drum(L, seed=seed)
            self.assertEqual(G.drum_dp(pr, L)[0], G.drum_brute_force(pr, L))

    def test_sat(self):
        for seed in range(15):
            n = random.Random(seed).randint(4, 12)
            rules = S.sat_instance(n, random.Random(seed).choice([3.0, 4.3, 6.0]), seed=seed)
            if seed % 2:
                rules = S.make_unsat(rules)
            a, status, _ = H.dpll(n, rules)
            b = H.brute_force_sat(n, rules)
            self.assertEqual(a is not None, b is not None)

    def test_subset_sum(self):
        rng = random.Random(8)
        for _ in range(30):
            vals = [rng.randint(1, 30) for _ in range(rng.randint(1, 12))]
            target = rng.randint(1, 80)
            a, b, c = H.subset_sum_bits(vals, target), H.subset_sum_table(vals, target), H.subset_sum_brute(vals, target)
            self.assertEqual(a is None, b is None)
            self.assertEqual(a is None, c is None)
            if a is not None:
                self.assertEqual(sum(vals[i] for i in a), target)

    def test_vertex_cover_vs_brute_force(self):
        for seed in range(15):
            n = 10
            edges = S.random_edges(n, 14, seed=seed)
            best = len(H.cover_brute_force(n, edges))
            self.assertEqual(len(H.smallest_cover(n, edges)), best)
            self.assertEqual(H.cover_search(n, edges, best - 1)[1], "none" if best > 0 else "found")

    def test_closest_pair_and_product(self):
        for seed in range(10):
            pts = S.points(random.Random(seed).randint(2, 400), seed=seed)
            self.assertEqual(I.closest_pair_dc(pts)[0], I.closest_pair_brute(pts)[0])
        x, y = S.digits(1500, 1), S.digits(1200, 2)
        self.assertEqual(I.multiply_text(x, y), str(int(x) * int(y)))


if __name__ == "__main__":
    unittest.main()
