# Comparison tables

Made by `python src/make_tables.py` from `results.csv`, `campaign_summary.csv`, `experiments.csv` and `spoilage.csv`. Times are milliseconds on the machine that produced the results.

## 1. Primary algorithm against each baseline, on the 50 cases

Each ratio is baseline time / primary time on the same case. Above 1 the primary is faster; below 1 the baseline is faster (greedy, Prim and the 2-approximation are quicker but not always as good, see the quality columns in section 2 and `campaign_summary.csv`). Module G: the left-to-right and greedy baselines cost almost nothing, so they are compared on quality only.

| Module | Primary | Baseline | cases | median time baseline / primary | largest ratio |
|---|---|---|---|---|---|
| A | knapsack DP (table) | knapsack DP (value only) | 50 | 0.63 | 0.76 |
| A | knapsack DP (table) | greedy by value per kg | 50 | 0.01 | 0.14 |
| A | knapsack DP (table) | brute force | 20 | 24.13 | 837.26 |
| B | dijkstra heap + bfs (all closure stages) | bellman-ford (all closure stages) | 50 | 0.66 | 35.23 |
| B | dijkstra heap + bfs (all closure stages) | dijkstra array (all closure stages) | 42 | 1.12 | 16.98 |
| F | kruskal + union-find | prim + heap | 50 | 1.53 | 3.19 |
| F | kruskal + union-find | prim + array | 46 | 2.21 | 73.51 |
| C | earliest-finish greedy + DP (binary search) | DP O(n^2) | 50 | 2.62 | 37.35 |
| C | earliest-finish greedy + DP (binary search) | greedy by value | 50 | 0.32 | 0.50 |
| C | earliest-finish greedy + DP (binary search) | brute force | 20 | 20.51 | 183.38 |
| D | binary heap | linear scan | 50 | 2.89 | 28.91 |
| D | binary heap | bucket queue | 50 | 0.43 | 0.81 |
| E | kmp search (6 phrases) | naive search (6 phrases) | 50 | 1.13 | 5.60 |
| E | edit distance DP + script | edit distance two rows | 50 | 0.95 | 1.05 |
| E | edit distance DP + script | hirschberg script | 50 | 2.46 | 3.44 |
| G | matrix chain DP + drum DP | chain plain recursion | 20 | 2.72 | 8.75 |
| G | matrix chain DP + drum DP | drum brute force | 20 | 8.19 | 74.00 |
| H1 | dpll | brute force | 20 | 4.67 | 221.31 |
| H2 | subset sum bit rows | subset sum table | 50 | 534.65 | 1019.29 |
| H2 | subset sum bit rows | brute force | 20 | 70.12 | 7521.62 |
| H3 | held-karp | nearest neighbour | 40 | 0.01 | 0.20 |
| H3 | held-karp | brute force | 20 | 5.67 | 19.40 |
| H4 | reductions + search tree | 2-approximation | 50 | 0.05 | 0.17 |
| H4 | reductions + search tree | brute force (smallest cover) | 20 | 28.85 | 453.79 |
| I | closest pair divide and conquer | closest pair brute force | 50 | 0.47 | 11.61 |
| I | karatsuba | schoolbook | 50 | 1.29 | 7.35 |

## 2. The 50 cases grouped by case study

| Case study | cases | knapsack greedy gap (%) | places reachable after last wave (%) | longest queue (% of alarms) | Huffman saving (%) | window greedy-by-value gap (%) | 2-approx cover / k |
|---|---|---|---|---|---|---|---|
| 1 Delta Flood | 9 | 4.5 | 76.1 | 38.8 | 22.6 | 47.2 | 1.9 |
| 2 Mountain Earthquake | 9 | 0.3 | 45.1 | 50.6 | 29.7 | 47.5 | 1.8 |
| 3 Coastal Cyclone | 8 | 2.5 | 74.0 | 38.7 | 12.3 | 33.4 | 1.8 |
| 4 Urban Flash Flood | 8 | 1.0 | 97.6 | 43.6 | 19.6 | 46.1 | 1.9 |
| 5 Landslide Corridor | 8 | 1.9 | 6.7 | 35.5 | 18.5 | 46.9 | 1.8 |
| 6 Outbreak Camp | 8 | 6.8 | 71.3 | 41.9 | 41.0 | 50.0 | 1.8 |

## 3. Scaling experiments, ratio at the largest size

| Experiment | Ratio of times | At size | Ratio (x) |
|---|---|---|---|
| A1 | greedy vs DP table: DP is slower by | n = 3200 | 3895.4 |
| A1 | DP table vs value-only DP: time | n = 3200 | 1.6 |
| B1 | array Dijkstra / heap Dijkstra | V = 8000 | 76.0 |
| B1 | Bellman-Ford / heap Dijkstra | V = 8000 | 0.9 |
| B4 | array Dijkstra / heap Dijkstra (dense) | V = 600 | 1.2 |
| C2 | O(n^2) DP / DP with binary search | n = 4000 | 56.7 |
| D2 | linear scan / heap | m = 20000 | 89.6 |
| D2 | heap / bucket queue | m = 80000 | 2.9 |
| E2 | naive / KMP (near-miss log) | n = 100000 | 15.1 |
| E1 | naive / KMP (random log) | n = 100000 | 1.2 |
| E3 | Hirschberg / edit table (time) | length 1000 | 1.9 |
| F1 | Prim heap / Kruskal (sparse) | V = 32000 | 7.6 |
| F2 | Kruskal / array Prim (dense) | V = 1200 | 0.2 |
| G5 | plain recursion / DP | n = 11 | 117.3 |
| G3 | drum DP / drum greedy | L = 1786 | 161.2 |
| H3 | brute force / DPLL (no solution) | 20 switches | 6441.1 |
| H4 | table / bit rows | T = 100000 | 4264.4 |
| H5 | brute force tour / Held-Karp | 10 sites | 22.8 |
| I1 | brute force / divide and conquer | n = 4000 | 89.7 |
| I2 | schoolbook / Karatsuba | 24000 digits | 7.4 |

## 4. Memory

| Experiment | Algorithm | Size | Peak extra memory (MB) |
|---|---|---|---|
| A1 | knapsack DP (table) | 3200 | 42.83 |
| A1 | knapsack DP (value only) | 3200 | 1.64 |
| E3 | edit table + script | 1000 | 25.85 |
| E3 | edit two rows | 1000 | 0.07 |
| E3 | hirschberg script | 1000 | 0.10 |
| H4 | subset sum bit rows | 100000 | 0.33 |

## 5. Spoilage (module A with a later leaving hour)

A crate is dropped if its expiry hour is before the leaving hour. The DP then picks the best load from the crates that are left.

| Case (Outbreak Camp) | best value, leave at hour 0 | hour 100 | hour 300 | kept at hour 100 (%) | kept at hour 300 (%) |
|---|---|---|---|---|---|
| 51-05 | 294 | 260 | 220 | 88.4 | 74.8 |
| 51-11 | 511 | 479 | 274 | 93.7 | 53.6 |
| 51-17 | 241 | 241 | 169 | 100.0 | 70.1 |
| 51-23 | 1503 | 1388 | 1184 | 92.3 | 78.8 |
| 51-29 | 3934 | 3795 | 3263 | 96.5 | 82.9 |
| 51-35 | 2909 | 2767 | 2549 | 95.1 | 87.6 |
| 51-41 | 62673 | 58880 | 35693 | 93.9 | 57.0 |
| 51-47 | 200 | 198 | 185 | 99.0 | 92.5 |
