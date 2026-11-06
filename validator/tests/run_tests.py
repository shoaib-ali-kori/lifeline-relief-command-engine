"""Runs the validator on every test file in this folder.

valid_*.xlsx   must PASS
broken_*.xlsx  must be REJECTED (we also print which rules caught it)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from validate import validate


def main():
    files = sorted(f for f in os.listdir(HERE) if f.endswith(".xlsx"))
    wrong = 0
    for f in files:
        glob, results = validate(os.path.join(HERE, f), single=True)
        problems = glob + [p for v in results.values() for p in v]
        should_pass = f.startswith("valid_")
        ok = (not problems) == should_pass
        wrong += 0 if ok else 1
        if should_pass:
            print(f"{f:55s} expected PASS   -> {'PASS' if not problems else 'FAIL'}   {'OK' if ok else 'WRONG'}")
        else:
            codes = sorted({p.split()[0] for p in problems})
            print(f"{f:55s} expected REJECT -> {'REJECTED' if problems else 'PASS'}   {'OK' if ok else 'WRONG'}   {','.join(codes)}")
            for p in problems[:2]:
                print(f"      - {p}")
    print(f"\n{len(files)} test files, {wrong} not behaving as expected")
    return wrong


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
