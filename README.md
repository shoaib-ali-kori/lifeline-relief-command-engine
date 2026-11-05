# LIFELINE: Algorithmic Relief-Command Engine

Design and Analysis of Algorithms group project, FAST-NUCES Islamabad (BS Data Science). Group 51.

Imagine a flood, an earthquake or a cyclone: roads get cut, crates are limited, alarms keep coming and the radio is full of noise. LIFELINE builds a small disaster world with six stories and then makes relief decisions in it with algorithms we write and test ourselves.

## Iteration 1: data and algorithm selection

- `cases.xlsx`: 50 synthetic cases, 20 sheets, written by our own generator
- `generator/`: builds the file from the group seed (51). One command: `python generator/build.py`
- `validator/`: checks every rule and rejects broken data. `python validator/validate.py cases.xlsx`
- `validator/tests/`: 2 valid cases and 37 deliberately broken copies
- `validation_report.txt`: PASS for all 50 cases and the rejection of every broken copy
- `approach_note.pdf` (same text in `approach.md`): how the data was designed
- `proposal.pdf`: algorithm selection for modules A to I, and the work division

## Run it

```
pip install openpyxl numpy
python generator/build.py                      # writes cases.xlsx (about a minute)
python validator/validate.py cases.xlsx        # PASS for all 50 cases
python validator/tests/run_tests.py            # broken copies must be rejected
```

## Team

| Name | Roll no. | Section |
|---|---|---|
| Shoaib Ali Kori | 24I-2605 | DS-5A |
| Muhammad Ali Imran | 24I-2046 | DS-5A |
| Mureed Ali Asghar | 24I-2618 | DS-5A |

All data is synthetic and comes from our own generator.
