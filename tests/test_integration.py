"""Integration tests: the whole engine (loader -> validation layer -> modules
-> coordinator -> csv files) on real cases."""
import csv
import os
import subprocess
import sys
import tempfile
import unittest

import tests.helpers as T
from src import coordinator as K
from src.data_loader import load_cases
from src.validation_layer import check_case


class TestEngine(unittest.TestCase):
    def test_loader_gives_all_sheets(self):
        cases, problems = load_cases(T.VALID_SMALL)
        self.assertEqual(problems, [])
        self.assertEqual(len(cases), 1)
        c = cases[0]
        self.assertEqual(c["case_id"], "51-03")
        for key in ("crates", "locations", "roads", "waves", "log", "patterns", "windows", "incidents",
                    "sites", "tour", "dims", "drum", "sensor_edges", "cover", "rules", "rations", "claims"):
            self.assertTrue(c[key], key)

    def test_small_and_medium_case_pass_everything(self):
        for path in (T.VALID_SMALL, T.VALID_MEDIUM):
            cases, _ = load_cases(path)
            run = K.Run(memory=False)
            summ, plan = K.run_case(run, cases[0])
            self.assertEqual(summ["status"], "ok", plan)
            modules = {r["module"] for r in run.rows}
            self.assertEqual(modules, {"A", "B", "C", "D", "E", "F", "G", "H1", "H2", "H3", "H4", "I"})
            self.assertTrue(all(r["check"] == "ok" for r in run.rows))
            for letter in "ABCDEFGHI":
                self.assertIn("\n" + letter + " ", plan)

    def test_module_f_uses_module_b_reachable_set(self):
        cases, _ = load_cases(T.VALID_MEDIUM)
        run = K.Run(memory=False)
        summ, _ = K.run_case(run, cases[0])
        # after the closures fewer places are reachable, so cable covers fewer places
        self.assertLess(summ["cable_locations_final"], summ["locations"])
        self.assertLess(summ["cable_total_final"], summ["cable_total_open"])

    def test_trap_case_47_shows_the_greedy_gap(self):
        cases, _ = load_cases(T.CASES_XLSX, {"51-47"})
        run = K.Run(memory=False)
        summ, _ = K.run_case(run, cases[0])
        self.assertEqual(summ["status"], "ok")
        self.assertEqual(summ["cargo_value"], 200)
        self.assertGreaterEqual(summ["greedy_gap_percent"], 40)

    def test_command_line_writes_the_result_files(self):
        with tempfile.TemporaryDirectory() as out:
            cmd = [sys.executable, os.path.join(T.ROOT, "src", "run_campaign.py"),
                   "--cases", T.VALID_SMALL, "--out", out, "--no-memory"]
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=250)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertTrue(os.path.exists(os.path.join(out, "results.csv")))
            self.assertTrue(os.path.exists(os.path.join(out, "campaign_summary.csv")))
            self.assertTrue(os.path.exists(os.path.join(out, "sample_outputs", "plan_51-03.txt")))
            with open(os.path.join(out, "results.csv")) as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(list(rows[0].keys()), K.ROW_FIELDS)

    def test_whole_dataset_passes_the_validation_layer(self):
        cases, problems = load_cases(T.CASES_XLSX)
        self.assertEqual(problems, [])
        self.assertEqual(len(cases), 50)
        for c in cases:
            self.assertEqual(check_case(c), [], c["case_id"])

    def test_saved_campaign_results_have_no_failed_check(self):
        path = os.path.join(T.ROOT, "results", "results.csv")
        if not os.path.exists(path):
            self.skipTest("run the campaign first")
        with open(path) as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len({r["case_id"] for r in rows}), 50)
        self.assertEqual([r for r in rows if r["check"] != "ok"], [])


if __name__ == "__main__":
    unittest.main()
