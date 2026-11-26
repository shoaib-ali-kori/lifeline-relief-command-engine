"""Tests for reading the course master dataset (master_release_v1): a folder
of csv files with two extra columns (group_no, orig_case_id).

The small fixture in tests/fixtures/master_mini has 4 cases (1-00, 1-20,
6-00, 43R-00) cut out of the release. If the full release is on this
computer (folder master_release_v1 next to src/, or the path in the
environment variable LIFELINE_MASTER), two more tests run on it."""
import os
import shutil
import tempfile
import unittest

import tests.helpers as T
from src import coordinator as K
from src.data_loader import iter_cases_csv, load_cases
from src.validation_layer import check_case

FIXTURE = os.path.join(T.ROOT, "tests", "fixtures", "master_mini")
FULL = os.environ.get("LIFELINE_MASTER") or os.path.join(T.ROOT, "master_release_v1")


class TestFixture(unittest.TestCase):
    def test_reads_cases_in_order(self):
        cases = list(iter_cases_csv(FIXTURE))
        self.assertEqual([c["case_id"] for c in cases], ["1-00", "1-20", "6-00", "43R-00"])
        self.assertEqual([c["group_no"] for c in cases], [1, 1, 6, "43R"])
        self.assertEqual([c["tier"] for c in cases][:2], ["S", "M"])
        self.assertIsNotNone(cases[0]["claims"])        # tier S has claims
        self.assertIsNone(cases[1]["claims"])           # tier M has none

    def test_select_skips_cases(self):
        cases = list(iter_cases_csv(FIXTURE, select=lambda info: info["tier"] == "S"))
        self.assertTrue(all(c["tier"] == "S" for c in cases))
        self.assertLess(len(cases), 4)

    def test_other_groups_conventions_are_accepted(self):
        for c in iter_cases_csv(FIXTURE):
            self.assertEqual(check_case(c), [], c["case_id"])
        first = next(iter_cases_csv(FIXTURE))
        self.assertEqual(min(first["waves"]), 0)         # group 1 numbers its waves from 0

    def test_engine_runs_on_all_fixture_cases(self):
        for c in iter_cases_csv(FIXTURE):
            summ, plan = K.run_case(K.Run(memory=False), c)
            self.assertEqual(summ["status"], "ok", plan)

    def test_wrong_header_and_missing_file_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(FIXTURE, tmp, dirs_exist_ok=True)
            path = os.path.join(tmp, "crates.csv")
            text = open(path, newline="").read().replace("weight", "kilos", 1)
            open(path, "w", newline="").write(text)
            with self.assertRaises(ValueError):
                list(iter_cases_csv(tmp))
            shutil.copy(os.path.join(FIXTURE, "crates.csv"), path)
            os.remove(os.path.join(tmp, "roads.csv"))
            with self.assertRaises(ValueError):
                list(iter_cases_csv(tmp))

    def test_text_cells_stay_text(self):
        c = next(iter_cases_csv(FIXTURE))
        self.assertTrue(all(isinstance(p[1], str) for p in c["patterns"]))
        self.assertTrue(all(isinstance(r[1], str) for r in c["locations"]))


@unittest.skipUnless(os.path.exists(os.path.join(FULL, "cases.csv")), "master_release_v1 is not on this computer")
class TestFullRelease(unittest.TestCase):
    def test_group_51_is_identical_to_our_workbook(self):
        mine = {c["case_id"]: c for c in load_cases(T.CASES_XLSX)[0]}
        keys = ["crates", "locations", "roads", "waves", "log", "patterns", "windows", "incidents",
                "sites", "tour", "dims", "drum", "sensor_edges", "cover", "rules", "rations", "claims"]
        n = 0
        for c in iter_cases_csv(FULL, select=lambda i: i["group_no"] == "51"):
            n += 1
            for k in keys:
                self.assertEqual(c[k], mine[c["case_id"]][k], (c["case_id"], k))
        self.assertEqual(n, 50)

    def test_first_cases_of_three_groups_pass(self):
        seen = {}

        def pick(info):
            g = info["group_no"]
            if g in ("2", "17", "60") and seen.get(g, 0) < 2 and info["tier"] in ("S", "M"):
                seen[g] = seen.get(g, 0) + 1
                return True
            return False
        for c in iter_cases_csv(FULL, pick):
            summ, plan = K.run_case(K.Run(memory=False), c)
            self.assertEqual(summ["status"], "ok", plan)


if __name__ == "__main__":
    unittest.main()
