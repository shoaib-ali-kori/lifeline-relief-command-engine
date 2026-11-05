# Generator (group 51)

Writes `cases.xlsx` (50 cases, 20 sheets) from the group seed 51.

## The one command

Run it from the folder that holds `generator/` and `validator/`:

```
pip install openpyxl numpy
python generator/build.py
```

It writes `cases.xlsx` next to the `generator/` folder. It takes about a minute
and gives the same file every time, because all randomness comes from the
seed (51) and the case number.

## Files

| File | What it does |
|---|---|
| `common.py` | seed, case ids (`51-07`), tiers, size ranges |
| `crates.py` | crates sheet, capacity, dock-order trap (46), best-looking-crate trap (47) |
| `network.py` | locations, roads, closure waves, targets, shortest-looks-cheapest trap (48) |
| `radio.py` | radio log, six patterns, report pair, edit_bound, near-miss trap (49) |
| `schedule.py` | rescue windows and the alarm stream |
| `tour.py` | relief sites and the planted tour |
| `small_modules.py` | pipeline chain, drum prices, sensor network + cover, safety rules + planted switches, rations |
| `claims.py` | exhaustive-search optima for tier S |
| `build.py` | puts everything together and writes the workbook |

Libraries: `openpyxl` writes the file, `numpy` is used only for point
distances and for listing all crate subsets in the tier S claim. No library
solves any relief problem.
