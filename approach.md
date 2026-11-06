# LIFELINE, group 51: approach note (Iteration 1)

## 1. From story to numbers

**Sizes.** Every size is drawn uniformly inside the range of its tier (Section 3 of the brief). Crate value is about weight x (2 to 6) plus noise, so heavy crates are usually worth more but never exactly in proportion. Capacity is 11% to 69% of total weight (20% to 60% for the even tier S cases, so that value-per-kg greedy has room to be wrong).

**1 Delta Flood** - "a flat delta of small villages joined by raised roads": random points, each village joined to its nearest earlier village, then the shortest unused pairs, up to E = 1.15 to 1.55 V (average degree 2.3 to 3.1). "Roads go under water in waves": 3 to 5 waves. "Food and water matter most": 55% or more of crates are cat 0 or 1. Penalties are weighted to 2, 4, 6 so at least 45% of villages have penalty 2 or more.

**2 Mountain Earthquake** - "a few roads and almost no alternatives": E = 1.05 to 1.28 V (degree 2.1 to 2.56). "Medicine and tools": 45% or more of crates are cat 2 or 3. "Bursts after each aftershock": 3 to 6 aftershock ticks, half of the alarms land within 3 ticks after one with priority 7 to 10, and the mean priority is raised to at least 6.05.

**3 Coastal Cyclone** - "port city and fishing villages": 30% to 40% shelters. "Storm surge closes roads in waves": 3 to 5 waves. "Rescue windows are short and overlap": windows of 30 to 480 minutes, regenerated until each window overlaps 2.2 others on average. "Radio full of noise": symbols drawn uniformly so all 38 appear.

**4 Urban Flash Flood** - "dense city with many alternative routes": E = 1.8 to 3.0 V (degree at least 3.6). "Calls arrive faster than anyone can answer": 1.5 to 1.8 alarms per tick on tiers M and L. "Rare equipment": at least 10% cat 4.

**5 Landslide Corridor** - "a single mountain highway": a path with a few skips (i, i+2) only, so degree is at most 4 and the average at most 2.4; the HQ sits at one end so the farthest place is far away. "A collapse cuts off whole communities": a cut is placed in the far half where the fewest roads cross it, those roads are closed over 3 or more waves, and a hospital at the far end is always a target.

**6 Outbreak Camp** - "medicine and water count": 55% or more cat 2 or 1. "Supplies spoil": 60% of crates expire by hour 300. "Beacons repeat the same messages": one symbol makes up 32% to 42% of the log and three short messages are repeated through it.

## 2. Planted objects and claims

Each object is made first and the data is built around it, so it is correct by construction, and the validator then recomputes it without trusting us. **Tour:** nearest-neighbour tour improved by 2-opt; tour_length is measured from the final order, and on tiers L and X the case is regenerated unless it is no longer than the nearest-neighbour tour under both tie rules. **Cover:** the cover nodes are chosen first, every other node is joined only to cover nodes, and a path through the cover gives at least n-1 edges. **Safety rules:** the assignment is drawn first and a rule is thrown away if all three of its literals are false. **Rations:** a random subset is chosen and its sum becomes rations_target. **Reports:** report_b is report_a after random edits, and edit_bound is the exact edit distance. **Pattern counts** are counted with overlaps; the six patterns are chosen so at least two occur and at least one does not. Rules per switch for cases 20 to 45 are drawn from three groups (6 below 3.5, 12 from 3.6 to 4.7, 8 above 4.9).

**Claims** (tier S) come from exhaustive search: all 2^n crate subsets, a depth-first search over every compatible window set, every way to cut the drum, all (n-1)! tours, and every cover subset by size. The validator uses different methods (knapsack DP, weighted interval DP, rod-cutting DP, permutations, bitmasks), so a mistake in either program shows up as a disagreement. Variety rules are built in too: the even tier S cases are regenerated until value-per-kg greedy is wrong (16 of 20 cases) and the odd ones until a target exists where the fewest-roads route is dearer than the cheapest.

## 3. The traps

**46 Dock-order trap** (2,927 crates): weight, value, expiry and serial are all sorted ascending in crate_id order (4 of 5 fields monotone, 3 needed). It is hostile to anything that assumes random order, such as a quicksort with a first-element pivot (quadratic on sorted input). Checked by V8: it counts the monotone fields.

**47 Best-looking-crate trap** (18 crates): capacity 40, two 20 kg crates worth 100 each, and a 1 kg crate worth 10 that has the best value per kg. Greedy takes the small crate, then one big crate (110), and the second big crate no longer fits; the best is 200, so greedy reaches 55%. Checked by V8 with a knapsack DP and the greedy rule.

**48 Shortest-looks-cheapest trap** (2,819 locations): an ordinary map plus a small gadget. The target is reached by a 2-road route of 60 minutes per road or a 5-road route of 5 minutes per road, so the fewest-roads route costs 120 and the cheapest 25 (4.8 times). A tail of 553 roads makes the longest distance well above 500. The gadget roads are never closed. Checked by V8 with BFS and Dijkstra.

**49 Near-miss trap** (84,264 symbols): runs of 150 to 250 'A' split by one rare separator, so about 99% of the log repeats one one-symbol block. The patterns are AA, AAAA and A^m-1B for m = 8, 12, 20, 40; B never occurs, so the last four counts are 0, yet each prefix matches at more than 70% of start positions. A naive search nearly finishes every match and fails at the last symbol. Checked by V8: repetition share, and the number of patterns whose prefix matches at half of all positions.

## 4. What will be hard

**1 Delta:** (a) *route planning under waves* - penalties make the cheapest route differ from the fewest-roads route, and closures remove roads between waves; (b) *loading* - food and water crates are over 55% of the stock and have similar value per kg, so many near-equal choices compete for the capacity.

**2 Mountain:** (a) *network planning* - the map is almost a tree (degree about 2.3), so one closed road splits it and the cable plan becomes a forest over the reachable part only; (b) *emergency queue* - the mean priority is 6 or more and bursts arrive together, so many alarms tie at the top and the tie rule matters.

**3 Cyclone:** (a) *rescue scheduling* - every window overlaps about 2 others, so early choices block later ones and count and value give different answers; (b) *radio compression* - the log is uniform over 38 symbols, so Huffman saves little over 6 bits.

**4 Urban:** (a) *emergency queue* - 1.5 or more alarms per tick against one answer per tick, so the backlog grows and a linear scan becomes quadratic; (b) *route planning* - degree 3.6 or more means many equal or near-equal routes, so tie handling and the heap matter.

**5 Landslide:** (a) *reachability and routing* - the closures cut off at least one target, so the engine must say "no route" correctly; (b) *network planning* - only the reachable part of a near-path graph can be connected.

**6 Outbreak:** (a) *loading with spoilage* - at least half the crates expire by hour 300 and medicine and water dominate, so which crates are worth carrying depends on timing; (b) *radio search and compression* - one symbol is over 25% and messages repeat, so patterns overlap heavily and the code length depends on handling the skew.
