import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CASES_XLSX = os.path.join(ROOT, "cases.xlsx")
VALID_SMALL = os.path.join(ROOT, "validator", "tests", "valid_51-03.xlsx")
VALID_MEDIUM = os.path.join(ROOT, "validator", "tests", "valid_51-25.xlsx")
BROKEN_DIR = os.path.join(ROOT, "validator", "tests")

_cache = {}


def tier_s_cases():
    """The 20 tier S cases (loaded once, they have the claims)."""
    if "s" not in _cache:
        from src.data_loader import load_cases
        ids = {"51-%02d" % k for k in range(20)}
        _cache["s"], _ = load_cases(CASES_XLSX, ids)
    return _cache["s"]


def one_case(case_id="51-03"):
    from src.data_loader import load_cases
    cases, problems = load_cases(VALID_SMALL if case_id == "51-03" else VALID_MEDIUM)
    assert not problems
    return cases[0]
