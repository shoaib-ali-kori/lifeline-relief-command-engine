# LIFELINE: Algorithmic Relief-Command Engine

Design and Analysis of Algorithms group project, FAST-NUCES Islamabad (BS Data Science). Group 51.

Imagine a flood, an earthquake or a cyclone: roads get cut, crates are limited, alarms keep coming and the radio is full of noise. LIFELINE builds a small disaster world with six stories (Phase 1) and then makes relief decisions in it with algorithms we write and test ourselves (Phase 2).

## What is in this folder

| Path | What it is |
|---|---|
| `cases.xlsx` | the master dataset: 50 synthetic cases, 20 sheets (Phase 1, made by our generator) |
| `generator/`, `validator/` | Phase 1: the data generator and the validator with its broken test files |
| `approach_note.pdf`, `approach.md`, `proposal.pdf`, `validation_report.txt` | Phase 1 documents |
| `src/` | Phase 2 code: data loader, validation layer, decision modules A to I, campaign coordinator, experiments |
| `tests/` | unit, integration, reference, fault-injection and master-data tests (`tests/fixtures/master_mini` is a tiny cut of the master release) |
| `results/` | `results.csv`, `campaign_summary.csv`, `experiments.csv`, `scaling_slopes.csv`, `spoilage.csv`, `comparison_tables.md`, `plots/`, `sample_outputs/`; `results/master/` is the run on the course master dataset |
| `prediction_log.md` | what we predicted before the experiments, what we measured, and why they differ |
| `report.pdf` (same text in `report.md`) | final project report |
| `repository.txt`, `members.txt` | repository link and group members |

## Setup and run

Python 3.10 or newer. Dependencies are in `requirements.txt`:

```
pip install -r requirements.txt
```

`openpyxl` reads `cases.xlsx`. `matplotlib` is only for the plots. The decision modules use only the Python standard library (`random`, `math`, `time`, `tracemalloc`), and `numpy` is only used by the Phase 1 generator.

```
python src/run_campaign.py                     # all 50 cases -> results/results.csv, campaign_summary.csv, sample_outputs/
python src/run_campaign.py --only 51-03,51-25  # chosen cases
python src/run_campaign.py --tier S,M          # chosen tiers
python src/run_campaign.py --no-memory         # faster, no memory column
python src/experiments.py                      # scaling experiments, plots, slopes (about 10 minutes)
python src/experiments.py --only A,E --quick   # a part of it, smaller sizes
python src/make_tables.py                      # results/comparison_tables.md
python -m unittest discover -s tests -t .      # all tests (about 30 seconds)
```

The full campaign takes about 8 minutes because case 51-46 alone takes 2 to 3 minutes with the memory runs. If a long run is stopped by your computer, run the cases in parts with `--only` and add `--append`, which keeps the rows of the cases that are already in `results.csv`.

Phase 1 commands are unchanged: `python generator/build.py` writes `cases.xlsx`, `python validator/validate.py cases.xlsx` prints PASS for all 50 cases.

## Master dataset (master_release_v1)

The course staff released one combined dataset of all groups, **master_release_v1** (75 groups, 3,622 cases, 20 csv files with two extra columns, `group_no` and `orig_case_id`). We cite it under that name. Our own 50 cases (group 51) are in it and are identical to our `cases.xlsx` (checked case by case with `tests/test_master_data.py`). The release is about 340 MB, so it is **not** inside our ZIP.

How we use it: as a second, much bigger test set for the engine. It shows whether the engine only works on our own data, and its tier S claims (made by other groups' exhaustive search) are an independent check of our algorithms. The scaling experiments still use generated inputs (`src/synth.py`), because they need sizes that grow in steps.

```
python src/run_campaign.py --cases master_release_v1 --out results/master --no-memory --no-plans --append
python src/run_campaign.py --cases master_release_v1 --tier S                 # all tier S cases of all groups
python src/run_campaign.py --cases master_release_v1 --groups 3,7 --per-group 2
```

`--cases` takes the folder of csv files. The loader reads each file once, one case at a time (`iter_cases_csv`), so the 340 MB never sit in memory. Two things differ between groups and the validation layer accepts both: waves numbered from 0 or from 1 (38 groups start at 0), and a group number that is not the seed the group used (the case_id starts with the group number).

What we ran (`results/master/`): all 1,429 tier S cases and all 1,461 tier M cases of the 75 groups, and the first tier L case and the first tier X (trap) case of every group (74 each; one group has none of one tier), 3,038 cases in all, without the memory runs. **All 3,038 cases passed every check (117,703 algorithm runs).** All 1,429 tier S claims agree with our algorithms. DPLL found the switches in every case (at most 85 nodes, median 8), the ration sums were found in every case, and the cover search found a cover of size at most k in every case (at most 23 nodes). Held-Karp was never longer than the planted tour in 2,890 cases. For the 148 larger tours (nearest neighbour + 2-opt), 14 were longer than the planted tour, by 5.7% at most, and on average they were 4.5% shorter. We report this gap and do not call it an error, because the planted tour of another group can come from a better method than ours. Heuristic tours on our own 50 cases were never longer than the planted tour.

## How the engine works

1. `src/data_loader.py` reads the 20 sheets and joins them by `case_id` into one dictionary per case. It checks only the sheet names and headers.
2. `src/validation_layer.py` checks the case (ranges, ids, references, connected map, planted objects). A bad case is rejected with a list of problems and the campaign goes on with the next one. It also has an output check for every module (is the route a real path, does the cargo fit, is the cover really a cover, and so on).
3. `src/coordinator.py` runs the modules in order A, B, F, C, D, E, G, H, I. Module B gives the set of places the HQ can still reach, and module F plans the cable only for that set. Every answer goes through its output check and is compared with a baseline, with the Phase 1 claims (tier S), or with the planted object. Time and memory are measured with `src/measure.py`. A crash inside one module becomes an `ERROR` row and the other modules still run.
4. The closure waves are cumulative: stage 0 has all roads open, stage k has the roads of waves 1 to k closed.
5. Each case gets a short relief plan in `results/sample_outputs/plan_<case_id>.txt`.

We wrote the heap, union-find, KMP, Huffman, Dijkstra, the DPs, DPLL and the other core algorithms ourselves. Library use: `openpyxl` (read the workbook), `matplotlib` (plots), Python's built-in `sorted` (to sort edges, windows and crates; sorting is not the thing we test), `math.log2` (entropy check), and Python's own big `int` only to check the Karatsuba product. `heapq` and `bisect` are not used.

## Problem definitions

The decisions are the same nine modules as in `proposal.pdf`.

| Module | Input | Output and objective | Primary algorithm (baseline) |
|---|---|---|---|
| A Relief inventory | n crates, capacity W | crates with total weight at most W and the most total value | knapsack DP with a table (greedy by value per kg, brute force on tier S) |
| B Route planning | V places, E roads, closed roads | cheapest route and cost from the HQ (or none), reachable places, a fewest-roads route. Step cost = minutes + penalty of the place we arrive at | Dijkstra with heap and BFS (Bellman-Ford, Dijkstra with array) |
| C Rescue scheduling | n windows | pairwise compatible windows (touching is fine) with the most windows, and with the most value | earliest-finish greedy and DP with binary search (O(n^2) DP, greedy by value, brute force) |
| D Emergency queue | m alarms | release order, one alarm per tick, the most urgent among those present (priority 10 first, then smaller alarm_id) | binary heap (linear scan, bucket queue) |
| E Radio logs | log, 6 phrases, 2 reports | all start positions (overlaps included); minimum edits with an edit script; prefix-free code of minimum total length | KMP, edit DP with backtrace, Huffman (naive search, two-row DP, Hirschberg, plain recursion, fixed 6-bit code) |
| F Network planning | reachable places and open roads with cable costs | roads that link all reachable places with the least total cable | Kruskal with union-find (Prim with heap, Prim with array) |
| G Chains and cuts | chain of n matrices; drum price table | fewest scalar multiplications with a bracketing; cut of a drum with the most total price | matrix chain DP, drum DP (left to right, plain recursion, greedy by price per length, brute force) |
| H Hard questions | safety rules, rations, sites, sensor graph | satisfying switches or none; ration set with the exact sum or none; shortest closed tour; cover of at most k nodes or none | DPLL, bit-row subset sum, Held-Karp or nearest neighbour + 2-opt, reductions + search tree (brute force, table DP, nearest neighbour, 2-approximation) |
| I Nearest sites and checksums | sites; crate serials | two sites at the smallest squared distance; product of two long numbers | divide and conquer closest pair, Karatsuba (all pairs, schoolbook) |

Choices we made where the brief leaves room:

- **The two long numbers of module I.** X is the 8-digit serials written one after the other in `crate_id` order, Y is the same serials in the opposite order. Each has 8 x (number of crates) digits (23,416 digits on trap 46). Our code packs 4 digits per limb.
- **Spoilage.** `load_truck(crates, capacity, hour)` drops crates whose expiry hour is before the leaving hour. The campaign uses hour 0, so the answer matches the Phase 1 claims. `results/spoilage.csv` shows hours 0, 100 and 300 for the Outbreak Camp cases, and each plan says how many loaded crates would spoil on the way to the nearest target.
- **Edit script.** A list of `keep`, `replace`, `delete` and `insert` steps. `apply_script` runs it to check it really turns report_a into report_b.
- **Empty or one-symbol codes.** A log with one distinct symbol gets the code `0`.

## Recommendation (Problem A to I)

These come from `results/comparison_tables.md` and `prediction_log.md`. Times are from the machine that produced the results.

**Recommendation (Problem A).** Use the DP with a table. It is exact, took 4.4 s on the biggest case (51-46: 2,927 crates, W = 16,448) and keeps about n x W bytes (49 MB there). If only the value is needed or memory is short, use the value-only DP (1.6 MB instead of 43 MB at 3,200 crates). Use greedy by value per kg only as a quick estimate: it was within 2% on the 29 cases of tiers M, L and X (without trap 47), but up to 18% low on small cases and 45% low on trap 47. Brute force is only for 20 crates or fewer (94 ms at 20, doubling each crate). Change the plan if W reaches millions: the table would need gigabytes.

**Recommendation (Problem B).** Use Dijkstra with a binary heap plus BFS. At 8,000 places it is 80 times faster than the array version; the array version wins only below about 50 places. Bellman-Ford was only 1.3 times slower on random maps, but its time depends on how many roads the longest cheapest route has, so we do not trust it on long thin maps such as the Landslide cases. Always compute the cheapest route: on trap 48 the fewest-roads route costs 4.8 times the cheapest.

**Recommendation (Problem C).** Use earliest-finish greedy for the count and the DP with binary search for the value (42 ms for 16,000 windows). Never use greedy by value: it is 51% below the best value in the median case. The O(n^2) DP gives the same answer and is 44 times slower at 4,000 windows, so keep it only as a check.

**Recommendation (Problem D).** Use the binary heap as the default (47 ms for 20,000 alarms). The bucket queue gives the same order 3.8 times faster, and is a good choice here because there are only 10 priority levels and alarms arrive in id order; use it when speed matters and priorities stay fixed. Do not use the linear scan above about 100 alarms (4.5 s at 20,000). With 1.2 to 1.8 alarms per tick the waiting line cannot be cleared (on tiers M, L and X it reaches 18% to 45% of all alarms), so the queue rule only decides who waits.

**Recommendation (Problem E).** Use KMP: on random logs it is only 1.25 times faster than naive search, but on near-miss logs like trap 49 it is 17 times faster. For reports use the edit DP with a table up to about 1,000 x 1,000 (96 ms, 26 MB); if memory matters use Hirschberg (0.1 MB, 1.7 times the time); if only the distance is needed use two rows. Use Huffman for the log: it saves 12% on uniform logs, 31% to 53% on Outbreak Camp logs and 83% on trap 49.

**Recommendation (Problem F).** Use Kruskal. It is 6.7 times faster than Prim with a heap on a sparse map of 32,000 places and gives a spanning forest when closed roads split the map. Array Prim is better only on small dense maps (up to about 600 places, at most 1.5 times faster).

**Recommendation (Problem G).** Use the DPs for both. The chain DP needs 0.35 s for 300 matrices, and left to right needs 7 to 35 times more multiplications. The drum DP needs 79 ms for L = 1,786. Greedy by price per length gave the same price as the DP in 49 of 50 cases, but it is not exact, so we keep the DP.

**Recommendation (Problem H).** Safety rules: DPLL (at most 80 nodes on the 50 cases; brute force needs 0.9 s at 20 switches and doubles each switch). Rations: bit-row subset sum (0.11 ms at T = 100,000; the table version is 3,800 times slower). Tour: Held-Karp up to 16 sites (0.37 s at 16, 2.4 times more per extra site) and nearest neighbour + 2-opt above that (12% to 14% shorter than nearest neighbour; no guarantee of optimal). Sensors: reductions with a search tree, and the 2-approximation only as a fallback, because on all 50 cases the 2-approximation is bigger than k.

**Recommendation (Problem I).** Use divide and conquer for the closest pair from about 30 sites (110 times faster at 4,000 sites) and Karatsuba from about 500 digits (4.8 times faster at 8,000 digits and 7.4 times at 24,000).

## Known limitations

- On the master dataset we ran only the first L and the first X case of every group (not all 732 L and X cases) and we skipped the memory runs, to keep the run short. Use `--tier L,X` to run them all (about 3 hours without memory).
- The numbers in `results/` were produced on one machine. A different computer changes the times, not the shapes. Run the commands above to reproduce them.
- Memory is the peak extra memory that Python allocated during the call (`tracemalloc`), not the memory of the whole process. In the campaign, runs longer than 6 seconds are not measured for memory (the column is empty). The memory runs are separate from the time runs because `tracemalloc` makes code slower.
- DPLL stops after 500,000 nodes and the cover search after 200,000 nodes and then reports `unknown` (or the 2-approximation). This never happened on the 50 cases, but our random tests did not reach the hard zone of SAT or large sparse graphs for the cover search, so we cannot say where these limits would be hit.
- Held-Karp is used up to 16 sites. Above that we only have a heuristic tour, with no proof of optimality.
- Bellman-Ford and array Dijkstra were compared on random maps and a few dense maps only. We did not test long thin maps with many roads on the longest route.
- The plain recursion in module E and G is the baseline that shows the exponential growth. The proposal also named memoised recursion; that is the same as the DP table, so we did not implement it twice.
- Waves are cumulative (a closed road never opens again). Alarm priorities do not change while waiting. These are our reading of the brief.
- The engine checks what the decisions need. The story rules (V7) and trap rules (V8) of Phase 1 stay in `validator/validate.py`: two of the Phase 1 broken files (`medicine_tools_gone`, `rare_crates_gone`) break only a story rule, so the engine runs them and the Phase 1 validator rejects them.
- The prediction log was written before the experiments after a trial run on 3 cases, so the speed of Python was already roughly known. Several predictions were wrong; they are kept as written and explained.

## Team

| Name | Roll no. | Section | Modules (proposal.pdf) |
|---|---|---|---|
| Shoaib Ali Kori | 24I-2605 | DS-5A | A, B, F |
| Muhammad Ali Imran | 24I-2046 | DS-5A | C, D, E |
| Mureed Ali Asghar | 24I-2618 | DS-5A | G, H, I |

Group number: 51. All data is synthetic and comes from our own generator. Sources used for the algorithms: course notes and the textbook Introduction to Algorithms (Cormen, Leiserson, Rivest, Stein) for knapsack, Dijkstra, Kruskal and Prim, the matrix chain and rod cutting examples, and Huffman codes; Knuth, Morris and Pratt (1977) for KMP; Hirschberg (1975) for the linear space edit script; Held and Karp (1962) for the tour DP; Davis, Putnam, Logemann and Loveland for DPLL; Karatsuba and Ofman (1962) for fast multiplication; Shamos and Hoey (1975) for the closest pair.
