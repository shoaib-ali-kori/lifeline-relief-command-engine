# Validator

Checks `cases.xlsx` against Section 4 of the brief (V1 to V8). It recomputes everything from the sheets and does not import the generator.

```
python validator/validate.py cases.xlsx             # all 50 cases, prints PASS or the broken rules
python validator/validate.py some_file.xlsx --single   # a small test file with fewer cases
python validator/tests/run_tests.py                 # runs every file in validator/tests/
python validator/tests/make_broken.py               # rebuilds the test files from cases.xlsx
```

`tests/` holds two valid cases (51-03 small, 51-25 medium) and, for each, many copies with one thing broken (a range, a duplicate id, a disconnected map, a wrong pattern count, a wrong planted tour, a broken safety assignment, a wrong claim, and so on).
