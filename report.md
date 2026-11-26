---
title: "LIFELINE: Algorithmic Relief-Command Engine. Final project report (Phase 2)"
---

**Group 51** | Shoaib Ali Kori (24I-2605, DS-5A), Muhammad Ali Imran (24I-2046, DS-5A), Mureed Ali Asghar (24I-2618, DS-5A)
Design and Analysis of Algorithms, FAST-NUCES Islamabad

# 1. What we did

In Phase 1 we built 50 synthetic disaster cases with our own generator and chose algorithms for nine relief decisions (modules A to I). In Phase 2 we wrote those algorithms, joined them into one engine, tested them, and measured their time and memory.

The engine reads `cases.xlsx`, checks every case, runs all nine modules on it, checks every answer, writes a short relief plan, and saves one row per algorithm run in `results/results.csv`. On all 50 cases every one of the 1,898 runs passed its checks. We also ran scaling experiments on generated inputs, wrote a prediction log before running them, and compared it with what we measured.

The numbers in this report come from `results/` and were made by `src/run_campaign.py` and `src/experiments.py`. Times are from one machine. Another computer will change the times but not the shapes of the curves.

# 2. The data in short

The 50 cases are: 20 small (tier S, 8 to 20 crates, so exhaustive search is possible), 20 medium (tier M), 6 large (tier L) and 4 trap cases (tier X, cases 46 to 49). The case number decides the story: Delta Flood, Mountain Earthquake, Coastal Cyclone, Urban Flash Flood, Landslide Corridor and Outbreak Camp. Trap 46 has 2,927 crates in a nearly sorted list, trap 47 is built so that greedy by value per kg gets only 55% of the best, trap 48 has 2,819 places and a target where the fewest-roads route costs 4.8 times the cheapest, and trap 49 is a log of 84,264 symbols that is almost one repeated block. The Phase 1 validator accepts all 50 cases and rejects the 37 broken copies. Nothing in our data was changed in Phase 2.

# 3. Design of the engine

The code is in `src/`. Four parts, as in the brief:

- **Data loader** (`data_loader.py`). Reads the 20 sheets and joins them by `case_id` into one dictionary per case. It checks only the sheet names and headers, so a broken file arrives at the next part without crashing.
- **Validation layer** (`validation_layer.py`). `check_case` checks ranges, consecutive ids, references, that the map is connected, that waves are disjoint, and that the planted tour, cover, switches and rations are valid. A bad case is rejected with a list of problems and the campaign goes on. The layer also has one output check per module. It recomputes the answer without using the module: it walks the route and adds the cost, adds the weight of the cargo, checks that windows do not overlap, replays the alarm order, rebuilds the spanning tree with its own union-find, recomputes the bracketing cost from its text, applies the edit script, and so on.
- **Decision modules** (`modules/a_inventory.py` to `i_geometry.py`). One file per module. We wrote our own heap (`heap.py`) because Dijkstra, the alarm queue and Huffman all need it and the heap is part of what we test.
- **Campaign coordinator** (`coordinator.py`). Runs the modules in order, gives the reachable places from module B to module F, checks every answer, compares it with a baseline, the Phase 1 claims (tier S) or the planted object, measures time and memory, and writes the plan for the case. A crash in one module becomes an `ERROR` row and the other modules still run (tested).

The closure waves are cumulative: stage 0 has all roads open and stage k has the roads of waves 1 to k closed. Module B runs at every stage and module F uses the last stage.

**Libraries.** `openpyxl` reads the workbook, `matplotlib` draws the plots, `sorted` sorts edges, windows and crates, `math.log2` is used in one entropy check, and Python's own `int` multiplication is used only to check Karatsuba. We do not use `heapq`, `bisect`, `numpy` or any library for the core algorithms.

# 4. The modules

| Module | Algorithm we run | Time | What we found |
|---|---|---|---|
| A inventory | knapsack DP with a table | O(nW) | exact on all 20 tier S claims; 4.4 s on trap 46 (2,927 crates, W = 16,448), 49 MB |
| B routes | Dijkstra with heap, BFS | O((V+E) log V) | tested at all closure stages; trap 48 fewest-roads route costs 4.8x the cheapest |
| C scheduling | earliest-finish greedy, DP with binary search | O(n log n) | matches all claims; 42 ms for 16,000 windows |
| D queue | binary heap | O(m log m) | same order as scan and bucket queue on all 50 cases |
| E radio | KMP, edit DP with script, Huffman | O(n+m), O(ab), O(s log s) | all 300 counts equal the sheet; distance never above edit_bound |
| F cable | Kruskal with union-find | O(E log E) | same total as both Prim versions on all 50 cases |
| G chains | matrix chain DP, drum DP | O(n^3), O(L^2) | drum equals all tier S claims; chain 7 to 35 times cheaper than left to right |
| H hard | DPLL, bit-row subset sum, Held-Karp or NN + 2-opt, cover search tree | see README | all 50 planted answers found; tour never longer than the planted tour |
| I nearest sites | divide and conquer, Karatsuba | O(n log n), O(d^1.585) | same answer as all pairs and as Python's int product |

Some things the plans show about the data. After the last wave the HQ still reaches only 6.7% of the places on average in the Landslide cases and 45% in the Mountain cases, so the cable plan shrinks a lot. In the Landslide cases all three targets are cut off. The longest waiting line holds 18% to 45% of all alarms on tiers M, L and X, because 1.2 to 1.8 alarms arrive per tick and only one is answered. Greedy by value per kg is worse than the DP in 16 of the 20 tier S cases and by 45% on trap 47. Greedy by window value is 51% below the best value in the median case. In the Outbreak Camp cases, if the truck leaves at hour 300 it can still carry 54% to 92% of the best value (median 77%), because the capacity is only 10% to 70% of the total weight and enough fresh crates are left.

# 5. Testing

`python -m unittest discover -s tests -t .` runs 83 tests in about 30 seconds (2 more run if the master release is on the computer).

- **Unit tests** (`test_unit.py`, 39 tests). Each module on tiny inputs with answers worked out by hand or taken from a textbook: the matrix chain with dimensions 30, 35, 15, 5, 10, 20, 25 costs 15,125; the rod with 10 pieces costs 30; the Huffman example costs 224 bits; KITTEN to SITTING needs 3 edits; overlapping matches ("AA" in "AAAAA" gives 4); touching windows; ties in the queue.
- **Reference tests** (`test_reference.py`). The 20 tier S claims from Phase 1 (cargo, windows, drum, tour, cover), all pattern counts and the edit bound, and every module against a second method on random inputs (DP against brute force, three shortest-path methods, three queue methods, KMP against naive search, Kruskal against both Prim versions, DPLL against brute force on both satisfiable and unsatisfiable rules, and so on).
- **Integration tests** (`test_integration.py`). Loader, validation layer, coordinator and command line together on cases 51-03, 51-25 and 51-47: all modules run, F uses B's reachable set, the csv files have the right columns, and the saved campaign has 0 failed checks on all 50 cases.
- **Master-data tests** (`test_master_data.py`, 8 tests). A small cut of the master release (4 cases from groups 1, 6 and 43R) is read, validated and run, a wrong header or a missing file is rejected, and, if the full release is present, group 51 is identical to our workbook.
- **Fault-injection tests** (`test_fault_injection.py`). More than 20 broken inputs made in memory (negative weight, duplicate crate id, target equal to the HQ, a road to a place that does not exist, overlapping waves, a symbol outside the alphabet, a tick that goes back, a wrong tour length, and so on) must be rejected with the right message. All 37 broken Phase 1 workbooks must be caught by the loader, the validation layer or a module check; only the two that break a story rule (`medicine_tools_gone`, `rare_crates_gone`) are left to the Phase 1 validator. A module that is made to crash must give an `ERROR` row and let the other modules run. Wrong answers given to the output checks must be flagged. A map with every road closed must leave only the HQ.

While building and testing we found two real bugs in our own code before the full campaign: the road and crate indexes were off by one in the output checks (the loader drops the `case_id` column), and our random map maker looped forever when asked for more roads than a tiny map can hold.

# 6. The master dataset

The course staff released one dataset with the Phase 1 data of all groups, **master_release_v1** (75 groups, 3,622 cases, csv files). Our own 50 cases are inside it and are identical to our `cases.xlsx`; we checked this case by case in a test. We use it as a second, bigger test set. The loader reads its csv files one case at a time, so 340 MB do not sit in memory. The validation layer needed two small changes for other groups' data: some groups number their waves from 0 (38 of 75), and the case_id starts with the group number, which is not always the seed.

We ran the engine on all 1,429 tier S cases and all 1,461 tier M cases, and on the first tier L case and the first tier X case of every group (74 each), 3,038 cases in all, without memory runs. **All 3,038 cases passed all 117,703 checks.** All 1,429 exhaustive-search claims made by other groups agree with our knapsack, scheduling, drum, tour and cover results. DPLL, the ration search and the cover search succeeded in every case (at most 85 and 23 nodes). Greedy by value per kg was below the DP in 972 of the 1,429 tier S cases. Held-Karp was never longer than the planted tour (2,890 cases). The only thing that was not as on our own data: for 14 of the 148 big tours, nearest neighbour + 2-opt was longer than the planted tour, by up to 5.7% (on average the heuristic was 4.5% shorter). We report this as a quality gap, not an error, because another group's planted tour can come from a better method. We did not predict this run in the prediction log.

# 7. Experiments: time and memory

The 50 cases have fixed sizes, so we also ran the algorithms on generated inputs of growing size (`src/synth.py`, fixed seeds). Time is the best of several runs for fast calls. Memory is the peak extra memory that Python allocated during the call (`tracemalloc`), measured in a separate run. Every plot has labelled axes with units, a legend and a caption; all plots and the fitted slopes (`results/scaling_slopes.csv`) are in `results/`. Log-log slopes are only meaningful for polynomial growth, so for exponential algorithms we give the growth factor per extra item.

![Figure A1. Knapsack time for n crates, capacity W = 40% of the total weight, so W grows with n. The DP table has slope 2.1 (n times W cells); greedy grows slowly (slope 1.2).](results/plots/A1_knapsack_vs_n.png){width=75%}

![Figure A1m. Peak extra memory of the knapsack DP. The table keeps one flag per cell (about n times W bytes, 43 MB at n = 3,200); the value-only DP keeps one row (1.6 MB).](results/plots/A1_knapsack_memory.png){width=75%}

![Figure B1. Cheapest route on random sparse maps with 2.5 V roads. Heap Dijkstra has slope 1.2 and the array version slope 2.2 (80 times slower at 8,000 places). Bellman-Ford stops after a few passes on these small-diameter maps.](results/plots/B1_routing_sparse.png){width=75%}

![Figure D2. Time to answer all alarms at 1.5 alarms per tick. The linear scan has slope 1.9 (4.5 s at 20,000 alarms); the heap (1.1) and bucket queue (1.0) stay close to linear.](results/plots/D2_queue.png){width=75%}

![Figure E2. Search for A^39 B in a log made of runs of A (the shape of trap 49). Naive search is 17 times slower than KMP at 100,000 symbols.](results/plots/E2_search_nearmiss.png){width=75%}

![Figure E3m. Peak extra memory for edit distance. The table needs about 26 MB at 1,000 x 1,000; two rows and Hirschberg need about 0.1 MB.](results/plots/E3_edit_memory.png){width=75%}

![Figure F1. Minimum spanning tree with 3 V roads. Kruskal is 6.7 times faster than Prim with a heap at 32,000 places.](results/plots/F1_mst_sparse.png){width=75%}

![Figure H3. Proving that no switch setting exists. Brute force doubles with every switch (945 ms at 20); DPLL needs 0.12 ms.](results/plots/H3_sat_brute.png){width=75%}

![Figure I2. Long multiplication. Karatsuba has slope 1.62 and schoolbook 2.03; at 24,000 digits Karatsuba is 7.4 times faster.](results/plots/I2_multiplication.png){width=75%}

`results/comparison_tables.md` has the full tables: each primary algorithm against each baseline on the 50 cases, the 50 cases grouped by story, the ratios at the largest experiment sizes, the memory table and the spoilage table.

# 8. Predictions against measurements

Before running the experiments we wrote 51 predictions in `prediction_log.md`. After the experiments we marked each one. **27 were right, 21 were partly right and 3 were wrong.**

The shapes of the curves were mostly right: slope 2 for the knapsack, the array Dijkstra, the quadratic scan and the edit table, slope 3 for the matrix chain, a doubling per item for the brute force methods, 3 times per matrix for plain chain recursion, and the right winner in most pairs. The errors were of three kinds:

1. **Our speed of Python was too pessimistic.** The knapsack, edit table, matrix chain, drum DP and brute force knapsack all ran 3 to 10 times faster than we said (for example 300 matrices took 0.35 s, not 1 to 3 s). Part of the knapsack error was plain arithmetic: we wrote W as 84 n when it is 4.2 n, which doubled our time and memory prediction.
2. **Constants and crossover points.** The array Dijkstra is better only below about 50 places, not 300 to 600. Prim with a heap was 6.7 times slower than Kruskal, not 1.3 to 2.5. Bellman-Ford was only 1.3 times slower than Dijkstra on random maps, not 5 to 30. KMP was faster than naive search even on random logs, where we had said the opposite.
3. **Problem instances easier than we assumed.** DPLL needed at most 91 nodes at 50 switches (we said 100 to 3,000 near 4.3 rules per switch) because planted instances are easy. The cover search grew only about 1.1 times per extra k on our random graphs (we said 1.5 to 2). The bit-row subset sum was sublinear in T because the largest possible sum stops growing. Leaving at hour 300 loses 8% to 46% of the value, not half.

The three wrong predictions (E1, H1, H9) and what we do not know are explained in the log. We did not reach the hard zone of SAT or the exponential growth of the cover search, so we cannot say where those two would break.

# 9. Recommendations

| Problem | Use | Because |
|---|---|---|
| A | DP with table; value-only DP if memory is short; greedy only as an estimate | exact; 43 MB against 1.6 MB at 3,200 crates; greedy is 45% low on trap 47 |
| B | heap Dijkstra and BFS | 80 times faster than array at 8,000 places; fewest roads is not cheapest |
| C | greedy for count, DP with binary search for value | 42 ms for 16,000 windows; greedy by value is 51% low |
| D | heap by default, bucket queue if priorities stay fixed | bucket is 3.8 times faster; scan is hopeless above 100 alarms |
| E | KMP, edit table (Hirschberg if memory matters), Huffman | 17 times faster on near-miss logs; 26 MB against 0.1 MB; saves 12% to 83% |
| F | Kruskal | 6.7 times faster than Prim with heap on sparse maps; gives a forest |
| G | both DPs | 7 to 35 times fewer multiplications than left to right; 0.35 s and 79 ms |
| H | DPLL, bit rows, Held-Karp to 16 sites then NN + 2-opt, cover search with 2-approximation fallback | all planted answers found; brute force doubles per item |
| I | divide and conquer from about 30 sites, Karatsuba from about 500 digits | 110 times and 7.4 times faster at the largest sizes |

# 10. Limitations

The results come from one machine and Python only, so times are not comparable with compiled code. Memory is Python's own allocation, not the whole process. Held-Karp stops at 16 sites. DPLL and the cover search stop at 500,000 and 200,000 nodes (this never happened). Bellman-Ford was tested on random and dense maps, not on long thin maps. Waves are cumulative and alarm priorities do not change; these are our reading of the brief. The engine does not check the story rules of Phase 1 (the Phase 1 validator does). The definition of the two long numbers in module I (serials in crate order and in reverse order) is our choice. The README has the full list.

# 11. Who did what

The work followed the module split of `proposal.pdf`. The git history of the repository shows each commit by its author.

| Member | Contribution in Phase 2 |
|---|---|
| Shoaib Ali Kori (24I-2605) | modules A, B, F (`a_inventory.py`, `b_routing.py`, `f_network.py`), data loader, campaign coordinator and command line, tests for A, B, F |
| Muhammad Ali Imran (24I-2046) | modules C, D, E (`c_scheduling.py`, `d_queue.py`, `e_radio.py`), the shared heap, validation layer (input checks and output checks), tests for C, D, E and the fault-injection tests |
| Mureed Ali Asghar (24I-2618) | modules G, H, I (`g_chains.py`, `h_hard.py`, `i_geometry.py`), measurement helper, experiments and plots, comparison tables, tests for G, H, I |
| All three | prediction log, README, this report, running and checking the campaign on each member's own computer |

Every member can explain the whole project.

# 12. References

- Cormen, Leiserson, Rivest, Stein. *Introduction to Algorithms* (knapsack and rod cutting, matrix chain, Dijkstra, Bellman-Ford, BFS, Kruskal, Prim, Huffman, closest pair, Karatsuba).
- Knuth, Morris, Pratt (1977). Fast pattern matching in strings.
- Hirschberg (1975). A linear space algorithm for computing maximal common subsequences.
- Held, Karp (1962). A dynamic programming approach to sequencing problems.
- Davis, Putnam; Davis, Logemann, Loveland (1960, 1962). DPLL.
- Karatsuba, Ofman (1962). Multiplication of multidigit numbers on automata.
- Shamos, Hoey (1975). Closest-point problems.
- master_release_v1 (course staff, 2026-11-12): combined Phase 1 data of all groups.
- Python documentation: `tracemalloc`, `unittest`. `openpyxl` and `matplotlib` documentation.
