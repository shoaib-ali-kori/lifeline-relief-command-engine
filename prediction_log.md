# Prediction log (Phase 2, group 51)

Written on 17 November 2026, **before** we ran the experiments and before we
read `results/results.csv`. Before writing it we had only tried the engine on
three cases (51-03, 51-25, 51-47) and tested each module against the Phase 1
claims. That gave us the speed of Python on the machine we use: about 0.1
microsecond for a simple loop step and about 90 ns per knapsack table cell.
Absolute times below use that speed. Growth laws, ratios and winners come from
the complexity analysis in `proposal.pdf`. A different computer changes the
absolute times but should not change the shapes.

The columns **Measured** and **Why it differs** are filled in after the
experiments (they say "to fill" until then). The **We predict** column is
never edited after the experiments.

How to read a growth prediction: "slope 2" means that on a log-log plot the
line has slope 2, so doubling the size makes the time 4 times bigger.

## Problem A - relief inventory (knapsack)

| # | We predict | Because | Measured | Why it differs |
|---|---|---|---|---|
| A1 | DP time grows with slope 2 when n grows and W is 40% of the total weight (W is about 84 n). At n = 3200 it takes about 8 s (range 5 to 12 s). | cells = n x W, and W grows with n. 87 million cells x 90 ns. | to fill | to fill |
| A2 | With n fixed at 1000, DP time doubles when W doubles (slope 1). | cells = n x W | to fill | to fill |
| A3 | Greedy by value per kg is at least 500 times faster than the DP at n = 3200 (under 20 ms). | greedy is n log n, DP is n x W | to fill | to fill |
| A4 | Peak memory of the table DP at n = 3200 is about n x W bytes = 85 MB (range 60 to 120 MB). The value-only DP uses under 3 MB. | one byte of flags per cell, against two lists of W numbers | to fill | to fill |
| A5 | Brute force time doubles with every extra crate (slope of log2 time = 1). At 20 crates it takes about 1 s (range 0.3 to 3 s). | 2^n subsets | to fill | to fill |
| A6 | On the 20 tier S cases greedy is below the DP in 16 cases (15 to 17 is fine). On trap 47 greedy gets 110 of 200. On the other 49 cases the greedy gap is under 2% of the value. | Phase 1 built the even tier S cases so greedy fails; random big instances have many small crates to fill the gaps | to fill | to fill |

## Problem B - route planning

| # | We predict | Because | Measured | Why it differs |
|---|---|---|---|---|
| B1 | Random sparse maps (E = 2.5 V, V = 500 to 8000): heap Dijkstra slope about 1.1, array Dijkstra slope about 2. | O((V+E) log V) against O(V^2) | to fill | to fill |
| B2 | At V = 8000 the heap version is at least 20 times faster than the array version. They cross near V = 300 to 600 (the array is faster below). | the heap in Python has a big constant per step | to fill | to fill |
| B3 | Bellman-Ford (with early stop, random place numbers) is between heap Dijkstra and array Dijkstra: slope between 1.3 and 1.7. At V = 8000 it is 5 to 30 times slower than the heap version. | passes needed = number of roads on the longest cheapest route (about 30 to 60 on these maps) | to fill | to fill |
| B4 | On dense maps (V = 500, E = V^2/4) the array version is not better than 1.5 times faster than the heap version, and not worse than 2 times slower. | lazy heap pushes are far fewer than E | to fill | to fill |
| B5 | In the campaign every Landslide case (scenario 5: cases 04, 10, 16, 22, 28, 34, 40, 46) has at least one target with "no route" after the last wave. On trap 48 the fewest-roads route costs about 4.8 times the cheapest. | signature rule of study 5 and the gadget we built for trap 48 | to fill | to fill |

## Problem C - rescue scheduling

| # | We predict | Because | Measured | Why it differs |
|---|---|---|---|---|
| C1 | Greedy count and DP with binary search both have slope about 1.1 (n = 250 to 16000). At n = 16000 each takes under 150 ms. | sort dominates, O(n log n) | to fill | to fill |
| C2 | The O(n^2) DP has slope about 2. At n = 4000 it takes 1 to 3 s and is at least 30 times slower than the binary search version. | scan for the last compatible window | to fill | to fill |
| C3 | Brute force on 8 to 20 windows grows between 1.4 and 2 times per extra window; at 20 windows it takes under 1 s. | it only builds compatible sets, which are fewer than 2^n | to fill | to fill |
| C4 | Greedy by value is clearly wrong: on the 50 cases the median value gap to the DP is above 20%. | heavy windows block many small ones | to fill | to fill |

## Problem D - emergency queue

| # | We predict | Because | Measured | Why it differs |
|---|---|---|---|---|
| D1 | At 1.5 alarms per tick the line keeps growing: the longest waiting line is 25% to 45% of all alarms on every tier M and L case. | 1.5 in, 1 out per tick: backlog grows by about 0.33 per arrival | to fill | to fill |
| D2 | Heap slope about 1.1; bucket queue slope about 1.0 and 2 to 4 times faster than the heap; linear scan slope about 2. | log factor, no log factor, backlog x alarms | to fill | to fill |
| D3 | At 20,000 alarms the scan takes 4 to 12 s and the heap under 0.3 s. Scan and heap cross below 100 alarms. | cost of scan is about 0.11 m^2 steps | to fill | to fill |
| D4 | All three give exactly the same release order on every case. | same rule: priority, then smaller alarm_id | to fill | to fill |

## Problem E - radio logs

| # | We predict | Because | Measured | Why it differs |
|---|---|---|---|---|
| E1 | On random 38-symbol logs naive search and KMP both have slope 1 and naive is as fast or up to 1.5 times faster. | the first symbol almost never matches, so naive does about n steps | to fill | to fill |
| E2 | On near-miss logs (A runs, phrase A^39 B) naive is 8 to 25 times slower than KMP at n = 100,000. | naive does about n x m steps, KMP about n | to fill | to fill |
| E3 | Edit distance with a table: time slope 2 in a (with a = b). At 1000 x 1000 it takes 0.4 to 1.2 s. Two-row version has the same time (within 25%). Hirschberg takes about 1.5 to 2.5 times longer than the table. | cells = a x b; Hirschberg repeats about 2 times the work | to fill | to fill |
| E4 | Peak memory at 1000 x 1000: table 7 to 12 MB, two rows under 100 kB, Hirschberg under 300 kB. | table has a x b cells, others O(a + b) | to fill | to fill |
| E5 | Plain recursion for edit distance is hopeless: at length 12 it is more than 1000 times slower than the table. | exponential number of calls | to fill | to fill |
| E6 | Huffman saves 11% to 14% against the 6-bit code on logs with uniform symbols, at least 25% on Outbreak cases (study 6), and at least 80% on trap 49. | entropy of 38 equal symbols is 5.25 bits | to fill | to fill |
| E7 | KMP counts equal the counts in the radio_patterns sheet for all 300 patterns. | the sheet was checked in Phase 1 | to fill | to fill |

## Problem F - network planning

| # | We predict | Because | Measured | Why it differs |
|---|---|---|---|---|
| F1 | Sparse maps (E = 3 V, V = 1000 to 32000): Kruskal and Prim with heap both have slope about 1.1; Kruskal is 1.3 to 2.5 times faster. | built-in sort is fast, Prim does many heap steps in Python | to fill | to fill |
| F2 | Dense maps (V = 300 to 1200, E = V^2/4): array Prim is faster than Kruskal, but by less than 2 times. | V^2 against E log E, with a fast sort | to fill | to fill |
| F3 | Kruskal and both Prim versions always give the same total cable cost. | the minimum total is unique even if the roads differ | to fill | to fill |
| F4 | On the Mountain and Landslide cases the reachable part after the last wave is less than half of the places in most (at least 8 of 16) cases. | almost a tree: one closed road splits it | to fill | to fill |

## Problem G - chains and cuts

| # | We predict | Because | Measured | Why it differs |
|---|---|---|---|---|
| G1 | Matrix chain DP has slope 3: n = 300 takes 1 to 3 s and doubling n makes it 8 times slower. | n^3 / 6 splits | to fill | to fill |
| G2 | The DP saves more over left-to-right as n grows: about 2 times fewer multiplications at n = 16, about 10 times at n = 100, 20 to 40 times at n = 300. | more room for a bad bracketing | to fill | to fill |
| G3 | Drum DP has slope 2: L = 1786 takes 0.2 to 0.8 s. Greedy by price per length takes under 5 ms. | L^2 / 2 steps against a sort | to fill | to fill |
| G4 | Greedy equals the DP price in at least 70% of the 50 cases and is never above it. | prices grow close to proportional, but not exactly | to fill | to fill |
| G5 | Plain recursion for the chain is about 3 times slower for every extra matrix (n = 6 to 12) and is over 100 times slower than the DP at n = 12. | Catalan number growth | to fill | to fill |

## Problem H - hard planning questions

| # | We predict | Because | Measured | Why it differs |
|---|---|---|---|---|
| H1 | DPLL on planted 3-SAT, 50 switches: the number of search nodes is highest near 4.3 rules per switch. Median at 4.3 is between 100 and 3000; at 2.5 and at 5.5 it is under 50. | the hard zone | to fill | to fill |
| H2 | On our 50 real cases DPLL finds an assignment every time with at most 200 nodes. | planted solutions, only 20 to 48 switches | to fill | to fill |
| H3 | Brute force SAT doubles per extra switch; at 20 switches it takes 1 to 5 s, and DPLL is at least 1000 times faster there. | 2^n | to fill | to fill |
| H4 | Subset sum with bit rows (100 items): time is linear in T and under 60 ms at T = 100,000, memory about n x T / 8 = 1.25 MB. The textbook table is at least 30 times slower at T = 100,000. | one shift and one OR per item against T steps per item | to fill | to fill |
| H5 | Held-Karp grows 2.1 to 2.5 times per extra site; 16 sites take 0.2 to 0.8 s. Brute force with pruning grows about n times per site and is slower than Held-Karp from 10 sites. | n^2 2^n against (n-1)! | to fill | to fill |
| H6 | On random points, nearest neighbour + 2-opt is 12% to 20% shorter than plain nearest neighbour, and its time has slope 2.2 to 2.6 (n = 100 to 500). | NN is about 25% above the best, 2-opt brings it to about 5% | to fill | to fill |
| H7 | On the 50 real cases our tour is never longer than the planted tour, and on at least 3 tier M cases Held-Karp is strictly shorter than the planted tour. | the planted tour came from NN + 2-opt, not from an exact method | to fill | to fill |
| H8 | The cover search finds a cover of size at most k in all 50 cases (no "unknown"), mostly with fewer than 50 nodes. The 2-approximation is 1.6 to 2.2 times bigger than k and is above k in at least 90% of cases. | the planted structure gives many leaf nodes for the reduction rules | to fill | to fill |
| H9 | On random graphs without a planted structure (30 to 60 nodes, average degree 3) the search tree grows about 1.5 to 2 times per extra unit of k. | O(2^k m) with pruning | to fill | to fill |

## Problem I - nearest sites and checksums

| # | We predict | Because | Measured | Why it differs |
|---|---|---|---|---|
| I1 | Closest pair: brute force has slope 2, divide and conquer has slope about 1.15. They cross between 60 and 250 sites. At 4000 sites the divide and conquer is 30 to 80 times faster. | n^2 against n log n | to fill | to fill |
| I2 | Schoolbook has slope 2 in the number of digits, Karatsuba about 1.585. At 8000 digits Karatsuba is 3 to 6 times faster, at 24000 digits 5 to 10 times faster. Below 200 digits they are about equal. | cutoff of 24 limbs (96 digits) | to fill | to fill |
| I3 | Both products always equal Python's own int product. | verification | to fill | to fill |

## Whole campaign

| # | We predict | Because | Measured | Why it differs |
|---|---|---|---|---|
| Z1 | All 50 cases pass the validation layer and every check passes (0 failed checks). | Phase 1 validator said PASS | to fill | to fill |
| Z2 | On the 20 tier S cases the engine agrees with every claim (cargo, windows count and value, drum, tour, cover). | claims came from exhaustive search | to fill | to fill |
| Z3 | The slowest case is 51-46 (about 5 to 8 s with memory runs about twice that), because of the knapsack table with n x W = 48 million cells. The whole campaign takes 3 to 8 minutes. | A1 | to fill | to fill |
| Z4 | For Outbreak Camp cases (study 6) about half of the crate value is lost if the truck leaves at hour 300 and less than 20% at hour 100. | at least half the crates expire by hour 300 | to fill | to fill |
