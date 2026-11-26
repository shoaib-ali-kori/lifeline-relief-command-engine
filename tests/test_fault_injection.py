"""Fault-injection tests: bad data and crashing modules must be caught and
reported, never silently accepted and never crash the campaign."""
import copy
import glob
import os
import unittest

import tests.helpers as T
from src import coordinator as K
from src import validation_layer as V
from src.data_loader import load_cases
from src.modules import b_routing as B, f_network as F


def base():
    return copy.deepcopy(T.one_case("51-03"))


def problems_of(case):
    return V.check_case(case)


def has(problems, word):
    return any(word in p for p in problems)


class TestBadInputIsRejected(unittest.TestCase):
    def test_clean_case_has_no_problem(self):
        self.assertEqual(problems_of(base()), [])

    def test_crates(self):
        c = base()
        c["crates"][0] = c["crates"][0][:2] + (-5,) + c["crates"][0][3:]
        self.assertTrue(has(problems_of(c), "weight"))
        c = base()
        c["crates"][1] = (c["crates"][0][0],) + c["crates"][1][1:]
        self.assertTrue(has(problems_of(c), "crate_id"))
        c = base()
        c["crates"][2] = c["crates"][2][:3] + ("ten",) + c["crates"][2][4:]
        self.assertTrue(has(problems_of(c), "integer"))
        c = base()
        c["capacity"] = 10 ** 6
        self.assertTrue(has(problems_of(c), "capacity"))

    def test_targets(self):
        c = base()
        c["targets"] = [0, c["targets"][1], c["targets"][2]]
        self.assertTrue(has(problems_of(c), "target"))
        c = base()
        c["targets"] = [c["targets"][0]] * 3
        self.assertTrue(has(problems_of(c), "target"))
        c = base()
        c["targets"] = [999, c["targets"][1], c["targets"][2]]
        self.assertTrue(has(problems_of(c), "does not exist"))

    def test_network(self):
        c = base()
        c["roads"] = c["roads"][:2]
        self.assertTrue(has(problems_of(c), "not connected") or has(problems_of(c), "E ="))
        c = base()
        r = c["roads"][0]
        c["roads"][0] = (r[0], r[2], r[1], r[3], r[4])        # u after v
        self.assertTrue(has(problems_of(c), "u < v"))
        c = base()
        r = c["roads"][0]
        c["roads"][0] = (r[0], r[1], 500, r[3], r[4])         # road to a place that does not exist
        self.assertTrue(has(problems_of(c), "u < v"))
        c = base()
        c["locations"][0] = (0, "J", 0)
        self.assertTrue(has(problems_of(c), "HQ"))

    def test_waves(self):
        c = base()
        first = c["waves"][1][0]
        c["waves"][2] = c["waves"][2] + [first]
        self.assertTrue(has(problems_of(c), "more than one wave"))
        c = base()
        c["waves"][1] = c["waves"][1] + [9999]
        self.assertTrue(has(problems_of(c), "does not exist"))

    def test_radio(self):
        c = base()
        c["log"] = c["log"][:5] + "!" + c["log"][6:]
        c["log_parts"] = [(1, c["log"])]
        self.assertTrue(has(problems_of(c), "alphabet"))
        c = base()
        c["edit_bound"] = 10 ** 6
        self.assertTrue(has(problems_of(c), "edit_bound"))

    def test_alarms_and_windows(self):
        c = base()
        a = c["incidents"][3]
        c["incidents"][3] = (a[0], 0, a[2])
        c["incidents"][2] = (c["incidents"][2][0], 5, c["incidents"][2][2])
        self.assertTrue(has(problems_of(c), "tick goes back"))
        c = base()
        a = c["incidents"][0]
        c["incidents"][0] = (a[0], a[1], 11)
        self.assertTrue(has(problems_of(c), "priority"))
        c = base()
        w = c["windows"][0]
        c["windows"][0] = (w[0], 0, 900, w[3])
        self.assertTrue(has(problems_of(c), "duration"))

    def test_planted_objects(self):
        c = base()
        c["tour_length"] += 1
        self.assertTrue(has(problems_of(c), "tour_length"))
        c = base()
        c["cover"] = c["cover"][:1] + [c["cover"][0] if len(c["cover"]) > 1 else 0]
        self.assertTrue(problems_of(c))
        c = base()
        c["planted_switches"] = [(s, 1 - v) for s, v in c["planted_switches"]]
        self.assertTrue(has(problems_of(c), "planted switches break"))
        c = base()
        c["rations_target"] += 1
        self.assertTrue(has(problems_of(c), "rations_target") or has(problems_of(c), "planted rations"))
        c = base()
        c["drum"] = [(j, 7 * j) for j in range(1, len(c["drum"]) + 1)]
        self.assertTrue(has(problems_of(c), "proportional"))


class TestBrokenFilesFromPhase1(unittest.TestCase):
    """The 37 broken workbooks of Phase 1: the engine must not call them ok."""
    # These two break a story rule (share of crate types). That is checked by
    # validator/validate.py (V7), not by the engine, which only needs the data
    # to be usable.
    STORY_RULES = ("medicine_tools_gone", "rare_crates_gone")

    def test_every_broken_file_is_caught(self):
        files = sorted(glob.glob(os.path.join(T.BROKEN_DIR, "broken_*.xlsx")))
        self.assertGreaterEqual(len(files), 30)
        missed = []
        for path in files:
            name = os.path.basename(path)[len("broken_"):-len(".xlsx")]
            cases, problems = load_cases(path)
            caught = bool(problems)
            for c in cases:
                run = K.Run(memory=False)
                summ, _ = K.run_case(run, c)
                if summ["status"] != "ok":
                    caught = True
            if not caught and not any(name.endswith(s) for s in self.STORY_RULES):
                missed.append(os.path.basename(path))
        self.assertEqual(missed, [])

    def test_story_rule_files_load_and_run(self):
        # they are usable data, so the engine runs them without a crash
        for path in glob.glob(os.path.join(T.BROKEN_DIR, "broken_*medicine_tools_gone.xlsx")):
            cases, problems = load_cases(path)
            self.assertEqual(problems, [])
            summ, _ = K.run_case(K.Run(memory=False), cases[0])
            self.assertIn(summ["status"], ("ok", "rejected", "CHECK FAILED"))


class TestCrashesDoNotStopTheCampaign(unittest.TestCase):
    def test_module_crash_is_written_as_an_error_row(self):
        case = base()
        original = F.kruskal

        def boom(*a, **k):
            raise RuntimeError("injected fault")
        F.kruskal = boom
        try:
            run = K.Run(memory=False)
            summ, plan = K.run_case(run, case)
        finally:
            F.kruskal = original
        errors = [r for r in run.rows if str(r["check"]).startswith("ERROR")]
        self.assertTrue(errors)
        self.assertEqual(summ["status"], "CHECK FAILED")
        # the other modules still ran
        self.assertTrue(any(r["module"] == "I" and r["check"] == "ok" for r in run.rows))

    def test_wrong_answer_is_caught_by_the_output_check(self):
        c = base()
        ids = [1, 2, 3]
        self.assertTrue(V.check_inventory_output(c, ids, 10 ** 6))
        self.assertTrue(V.check_inventory_output(c, [1, 1], 0))
        self.assertTrue(V.check_route_output(c, [0, 5], 10, set()))
        self.assertTrue(V.check_schedule_output(c, [1, 1], 2, 0))
        self.assertTrue(V.check_queue_output(c, [(1, 0)]))
        self.assertTrue(V.check_bracketing_output([2, 3, 4], "(A1 A2)", 1))
        self.assertTrue(V.check_cuts_output([1, 2], [1, 1], 3, 2))
        self.assertTrue(V.check_rations_output([(0, 5, 1)], [0], 6))
        self.assertTrue(V.check_cover_output([(0, 1), (2, 3)], [0], 1))
        self.assertTrue(V.check_tour_output([(0, 0, 0), (1, 5, 5)], [1, 0], 10))

    def test_every_closed_road_leaves_only_the_hq(self):
        c = base()
        V_ = len(c["locations"])
        pen = [r[2] for r in c["locations"]]
        everything = {r[0] for r in c["roads"]}
        out = B.plan_routes(V_, c["roads"], pen, c["targets"], everything)
        self.assertEqual(out["reachable"], [0])
        self.assertTrue(all(v is None for v in out["targets"].values()))
        cable = F.plan_cable(V_, c["roads"], out["reachable"], everything)
        self.assertEqual(cable["total"], 0)

    def test_wrong_workbook_layout_is_rejected(self):
        bad = glob.glob(os.path.join(T.BROKEN_DIR, "broken_*wrong_header.xlsx"))[0]
        cases, problems = load_cases(bad)
        self.assertEqual(cases, [])
        self.assertTrue(problems)


if __name__ == "__main__":
    unittest.main()
