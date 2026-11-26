"""Unit tests: every module on tiny inputs whose answer we know by hand."""
import random
import sys
import unittest

import tests.helpers  # noqa: F401  (sets the path)
from src.heap import MinHeap
from src.modules import a_inventory as A, b_routing as B, c_scheduling as C, d_queue as D
from src.modules import e_radio as E, f_network as F, g_chains as G, h_hard as H, i_geometry as I

sys.set_int_max_str_digits(0)


class TestHeap(unittest.TestCase):
    def test_sorted_output(self):
        rng = random.Random(1)
        items = [(rng.randint(0, 50), rng.randint(0, 50)) for _ in range(300)]
        h = MinHeap()
        for x in items:
            h.push(x)
        out = [h.pop() for _ in range(len(items))]
        self.assertEqual(out, sorted(items))

    def test_one_item(self):
        h = MinHeap()
        h.push((3, 1))
        self.assertEqual(h.pop(), (3, 1))
        self.assertEqual(len(h), 0)


class TestInventory(unittest.TestCase):
    def test_greedy_is_not_optimal(self):
        # capacity 40: one 1 kg crate (value 10) and two 20 kg crates (value 100 each)
        w, v = [1, 20, 20], [10, 100, 100]
        self.assertEqual(A.knapsack_dp(w, v, 40)[0], 200)
        self.assertEqual(A.greedy_by_ratio(w, v, 40)[0], 110)

    def test_chosen_crates_add_up(self):
        w, v = [5, 4, 6, 3], [10, 40, 30, 50]
        best, idx = A.knapsack_dp(w, v, 10)
        self.assertEqual(best, 90)
        self.assertEqual(sorted(idx), [1, 3])

    def test_nothing_fits(self):
        self.assertEqual(A.knapsack_dp([5, 6], [10, 10], 4), (0, []))

    def test_spoilage_filter(self):
        crates = [(1, 0, 5, 10, 50, 1), (2, 0, 5, 20, 150, 2)]
        self.assertEqual([r[0] for r in A.fresh_crates(crates, 100)], [2])


class TestRouting(unittest.TestCase):
    # 4 places in a line 0-1-2-3 plus a slow shortcut 0-3
    roads = [(0, 0, 1, 10, 1), (1, 1, 2, 10, 1), (2, 2, 3, 10, 1), (3, 0, 3, 50, 1)]
    pen = [0, 0, 0, 2]

    def test_cheapest_and_fewest_differ(self):
        adj = B.build_adjacency(4, self.roads, self.pen)
        dist, parent = B.dijkstra_heap(adj, 0)
        self.assertEqual(dist[3], 32)                  # 10 + 10 + (10 + 2)
        self.assertEqual(B.path_to(parent, 3), [0, 1, 2, 3])
        hops, hp = B.bfs(adj, 0)
        self.assertEqual(hops[3], 1)                   # the shortcut has fewest roads
        self.assertEqual(B.route_cost(adj, B.path_to(hp, 3)), 52)

    def test_closed_road_cuts_the_place_off(self):
        adj = B.build_adjacency(4, self.roads, self.pen, closed={3, 2})
        dist, _ = B.dijkstra_heap(adj, 0)
        self.assertEqual(dist[3], B.INF)
        out = B.plan_routes(4, self.roads, self.pen, [3], {2, 3})
        self.assertIsNone(out["targets"][3])
        self.assertEqual(out["reachable"], [0, 1, 2])

    def test_all_three_agree(self):
        adj = B.build_adjacency(4, self.roads, self.pen)
        a = B.dijkstra_heap(adj, 0)[0]
        self.assertEqual(a, B.dijkstra_array(adj, 0)[0])
        self.assertEqual(a, B.bellman_ford(adj, 0)[0])

    def test_stages_are_cumulative(self):
        stages = B.closure_stages({1: [5], 2: [7, 8]})
        self.assertEqual([s[1] for s in stages], [set(), {5}, {5, 7, 8}])


class TestScheduling(unittest.TestCase):
    def test_touching_is_compatible(self):
        wins = [(1, 0, 10, 5), (2, 10, 20, 5), (3, 5, 15, 100)]
        self.assertEqual(len(C.greedy_count(wins)), 2)
        self.assertEqual(C.dp_value(wins)[0], 100)
        self.assertEqual(C.brute_force(wins), (2, 100))

    def test_greedy_by_value_is_wrong_here(self):
        wins = [(1, 0, 10, 60), (2, 0, 5, 50), (3, 5, 10, 50)]
        self.assertEqual(C.greedy_by_value(wins)[0], 60)
        self.assertEqual(C.dp_value(wins)[0], 100)

    def test_binary_search(self):
        self.assertEqual(C.last_compatible([5, 10, 10, 20], 10, 4), 3)
        self.assertEqual(C.last_compatible([5, 10, 10, 20], 4, 4), 0)


class TestQueue(unittest.TestCase):
    def test_priority_then_id(self):
        alarms = [(1, 0, 3), (2, 0, 9), (3, 0, 9), (4, 1, 10)]
        order = [a for a, _ in D.release_heap(alarms)["order"]]
        self.assertEqual(order, [2, 4, 3, 1])
        self.assertEqual(D.release_scan(alarms)["order"], D.release_heap(alarms)["order"])
        self.assertEqual(D.release_buckets(alarms)["order"], D.release_heap(alarms)["order"])

    def test_gap_in_ticks(self):
        res = D.release_heap([(1, 0, 5), (2, 10, 5)])
        self.assertEqual(res["order"], [(1, 0), (2, 10)])


class TestRadio(unittest.TestCase):
    def test_overlaps_counted(self):
        self.assertEqual(E.kmp_search("AAAAA", "AA"), [0, 1, 2, 3])
        self.assertEqual(E.naive_search("AAAAA", "AA"), [0, 1, 2, 3])

    def test_no_match(self):
        self.assertEqual(E.kmp_search("ABCABC", "ABD"), [])

    def test_edit_distance_and_script(self):
        d, script = E.edit_distance("KITTEN", "SITTING")
        self.assertEqual(d, 3)
        self.assertEqual(E.apply_script("KITTEN", script), "SITTING")
        self.assertEqual(E.script_cost(script), 3)
        self.assertEqual(E.edit_distance_two_rows("KITTEN", "SITTING"), 3)
        h = E.hirschberg("KITTEN", "SITTING")
        self.assertEqual(E.script_cost(h), 3)
        self.assertEqual(E.apply_script("KITTEN", h), "SITTING")
        self.assertEqual(E.edit_recursive("KITTEN", "SITTING"), 3)

    def test_edit_empty(self):
        self.assertEqual(E.edit_distance("", "ABC")[0], 3)
        self.assertEqual(E.edit_distance("ABC", "")[0], 3)

    def test_huffman_example(self):
        freq = {"A": 45, "B": 13, "C": 12, "D": 16, "E": 9, "F": 5}      # textbook example
        codes = E.huffman_code(freq)
        self.assertEqual(E.total_bits(freq, codes), 224)
        # prefix free
        for a in codes:
            for b in codes:
                if a != b:
                    self.assertFalse(codes[b].startswith(codes[a]))

    def test_huffman_one_symbol(self):
        self.assertEqual(E.huffman_code({"A": 7}), {"A": "0"})

    def test_roundtrip(self):
        text = "AABACABAD" * 20
        codes = E.huffman_code(E.count_symbols(text))
        self.assertEqual(E.decode(E.encode(text, codes), codes), text)


class TestNetwork(unittest.TestCase):
    def test_triangle(self):
        edges = [(5, 0, 0, 1), (1, 1, 1, 2), (2, 2, 0, 2)]    # (cable, road_no, u, v)
        total, chosen = F.kruskal(3, edges)
        self.assertEqual(total, 3)
        self.assertEqual(sorted(chosen), [1, 2])
        self.assertEqual(F.prim_heap(3, edges, 0)[0], 3)
        self.assertEqual(F.prim_array(3, edges, 0)[0], 3)

    def test_forest_when_split(self):
        edges = [(1, 0, 0, 1), (1, 1, 2, 3)]
        total, chosen = F.kruskal(4, edges)
        self.assertEqual(len(chosen), 2)

    def test_union_find(self):
        uf = F.UnionFind(4)
        self.assertTrue(uf.union(0, 1))
        self.assertFalse(uf.union(1, 0))
        self.assertEqual(uf.find(0), uf.find(1))


class TestChains(unittest.TestCase):
    def test_textbook_chain(self):
        cost, text = G.matrix_chain_dp([30, 35, 15, 5, 10, 20, 25])
        self.assertEqual(cost, 15125)
        self.assertEqual(text, "((A1 (A2 A3)) ((A4 A5) A6))")
        self.assertEqual(G.matrix_chain_recursive([30, 35, 15, 5, 10, 20, 25]), 15125)

    def test_single_matrix(self):
        self.assertEqual(G.matrix_chain_dp([3, 4]), (0, "A1"))

    def test_textbook_drum(self):
        prices = [1, 5, 8, 9, 10, 17, 17, 20, 24, 30]
        self.assertEqual(G.drum_dp(prices, 4)[0], 10)
        self.assertEqual(G.drum_dp(prices, 10)[0], 30)
        self.assertEqual(G.drum_brute_force(prices, 8), 22)

    def test_greedy_drum_can_lose(self):
        prices = [1, 20, 33, 36]      # length 4: two pieces of 2 = 40
        self.assertEqual(G.drum_dp(prices, 4)[0], 40)
        self.assertLessEqual(G.drum_greedy(prices, 4)[0], 40)


class TestHard(unittest.TestCase):
    def test_sat_and_unsat(self):
        rules = [(1, 1, 2, 3), (2, -1, 2, 3)]
        assign, status, _ = H.dpll(3, rules)
        self.assertEqual(status, "sat")
        rules = [(i + 1, a, 2 * b, 3 * c) for i, (a, b, c) in enumerate(
            [(x, y, z) for x in (1, -1) for y in (1, -1) for z in (1, -1)])]
        self.assertEqual(H.dpll(3, rules)[1], "unsat")
        self.assertIsNone(H.brute_force_sat(3, rules))

    def test_subset_sum(self):
        self.assertEqual(sorted(H.subset_sum_bits([3, 34, 4, 12, 5, 2], 9)), [2, 4])
        self.assertIsNone(H.subset_sum_bits([3, 34, 4, 12, 5, 2], 30))
        self.assertIsNone(H.subset_sum_table([3, 34, 4, 12, 5, 2], 30))
        self.assertIsNone(H.subset_sum_brute([3, 34, 4, 12, 5, 2], 30))

    def test_square_tour(self):
        pts = [(0, 0), (10, 10), (10, 0), (0, 10)]
        self.assertEqual(H.held_karp(pts)[0], 40)
        self.assertEqual(H.brute_force_tour(pts)[0], 40)

    def test_two_opt_untangles(self):
        pts = [(0, 0), (10, 10), (10, 0), (0, 10)]
        length, order = H.two_opt(pts, [0, 1, 2, 3])
        self.assertEqual(length, 40)

    def test_cover_on_a_path(self):
        edges = [(0, 1), (1, 2), (2, 3), (3, 4)]
        cover, status, _ = H.cover_search(5, edges, 2)
        self.assertEqual(status, "found")
        self.assertEqual(sorted(cover), [1, 3])
        self.assertEqual(H.cover_search(5, edges, 1)[1], "none")
        self.assertEqual(len(H.cover_brute_force(5, edges)), 2)
        approx = H.cover_2approx(edges)
        self.assertTrue(all(u in approx or v in approx for u, v in edges))

    def test_cover_node_limit(self):
        # a limit of 0 nodes cannot decide anything
        edges = [(i, (i + 1) % 12) for i in range(12)] + [(i, (i + 5) % 12) for i in range(12)]
        self.assertEqual(H.cover_search(12, edges, 5, node_limit=0)[1], "unknown")


class TestGeometry(unittest.TestCase):
    def test_closest_pair(self):
        pts = [(0, 0), (100, 100), (3, 4), (50, 50)]
        self.assertEqual(I.closest_pair_brute(pts)[0], 25)
        self.assertEqual(I.closest_pair_dc(pts)[0], 25)

    def test_two_points(self):
        self.assertEqual(I.closest_pair_dc([(1, 1), (4, 5)])[0], 25)

    def test_karatsuba_small_and_big(self):
        rng = random.Random(3)
        for d in (1, 5, 40, 300, 2000):
            x = str(rng.randint(1, 9)) + "".join(rng.choice("0123456789") for _ in range(d))
            y = str(rng.randint(1, 9)) + "".join(rng.choice("0123456789") for _ in range(d + 7))
            want = str(int(x) * int(y))
            self.assertEqual(I.multiply_text(x, y, "karatsuba"), want)
            self.assertEqual(I.multiply_text(x, y, "school"), want)

    def test_zero_limbs(self):
        self.assertEqual(I.multiply_text("100000000", "100000000"), "10000000000000000")


if __name__ == "__main__":
    unittest.main()
