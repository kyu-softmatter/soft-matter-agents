"""Card 039 (given to this seat by card 106): S3.0 reads the person's exclusions.

    python -m unittest microscope_agent/tests/test_screening_exclusions.py

Each test builds a goal in memory from the real capability table and screens
it. Nothing is written and no hardware is touched. To watch a test fail on
the old code, point SCREENING_PATH at a copy of screening.py from before the
change; the default is the file in src/.
"""

from __future__ import annotations

import copy
import importlib.util
import os
import sys
import unittest
from pathlib import Path

AGENT = Path(__file__).resolve().parents[1]
SCREENING = Path(os.environ.get("SCREENING_PATH", AGENT / "src" / "screening.py"))


def _load():
    spec = importlib.util.spec_from_file_location("_screening_under_test", SCREENING)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


sc = _load()

BASE = {
    "card": "goal",
    "id": "goal-mic-test-000-r1",
    "qid": "mic-test-000",
    "revision": 1,
    "observable": {"name": "trapped_particle_drag_offset"},
    "priority": ["physical_feasibility", "target_accuracy", "evidence_grade", "cost"],
    "sample_contrast": ["fluorescence"],
}


def exclusion(name, why="the person picked widefield, as today (a selected option)"):
    return {"configuration": name, "by": "Widefield, as today", "on": "2026-11-09", "why": why}


def goal_with(**extra):
    g = copy.deepcopy(BASE)
    g.update(extra)
    return g


class ExclusionsTest(unittest.TestCase):
    def test_baseline_has_four_candidates_over_the_cap(self):
        r = sc.screen(copy.deepcopy(BASE))
        self.assertEqual(len(r.candidates), 4)
        self.assertTrue(r.cap_unresolved)

    def test_1_excluded_configuration_is_not_screened_and_gets_no_caller_id(self):
        g = goal_with(declared_exclusions=[exclusion("transmitted"), exclusion("confocal")])
        r = sc.screen(g)
        self.assertEqual({c.config for c in r.candidates}, {"widefield_inline", "widefield_side"})
        rec = sc.to_configs(r, g, "mic-test-000")
        issued = {j["config"] for j in rec["fan_out"]}
        self.assertEqual(issued, {"widefield_inline", "widefield_side"})
        self.assertFalse(any(j["config"] in ("transmitted", "confocal") for j in rec["fan_out"]))

    def test_1b_excluded_configuration_does_not_count_against_the_cap(self):
        g = goal_with(declared_exclusions=[exclusion("transmitted"), exclusion("confocal")])
        r = sc.screen(g)
        self.assertFalse(r.cap_unresolved)
        self.assertIsNone(r.cap_resolved_by)
        self.assertEqual(len(sc.to_configs(r, g, "mic-test-000")["fan_out"]), 2 * len(sc.AXES))

    def test_2_recorded_under_excluded_by_person_and_never_under_rejected(self):
        g = goal_with(declared_exclusions=[exclusion("transmitted"), exclusion("confocal")])
        r = sc.screen(g)
        rec = sc.to_configs(r, g, "mic-test-000")
        self.assertEqual({e["config"] for e in rec["excluded_by_person"]}, {"transmitted", "confocal"})
        self.assertEqual(rec["excluded_by_person"][0]["why"], g["declared_exclusions"][0]["why"])
        self.assertEqual(rec["excluded_by_person"][0]["by"], "Widefield, as today")
        self.assertFalse({"transmitted", "confocal"} & {x["config"] for x in rec["rejected"]})

    def test_3_exclusion_naming_nothing_in_the_table_refuses_the_screen(self):
        g = goal_with(declared_exclusions=[exclusion("no_such_configuration")])
        with self.assertRaises(sc.ScreeningError):
            sc.screen(g)

    def test_4_preference_naming_an_excluded_configuration_is_refused(self):
        # trapping is a perturbation and never a candidate, so the cap stays unresolved
        # and the preference is consulted; excluding it and then naming it must refuse.
        g = goal_with(declared_exclusions=[exclusion("trapping")],
                      configuration_preference=["trapping", "widefield_inline"])
        r = sc.screen(g)
        self.assertTrue(r.cap_unresolved)
        self.assertIsNone(r.preference_honoured)
        self.assertEqual(r.preference_refused[0]["config"], "trapping")
        self.assertIn("excluded", r.preference_refused[0]["reason"])

    def test_5_exclusion_is_not_evidence_is_said_in_the_record(self):
        g = goal_with(declared_exclusions=[exclusion("transmitted"), exclusion("confocal")])
        rec = sc.to_configs(sc.screen(g), g, "mic-test-000")
        text = rec["preference_is_not_evidence"]
        self.assertIn("exclusion", text)
        self.assertIn("S4 may not cite it", text)

    def test_6_a_later_goal_inherits_nothing(self):
        sc.screen(goal_with(declared_exclusions=[exclusion("transmitted"), exclusion("confocal")]))
        r = sc.screen(copy.deepcopy(BASE))
        self.assertEqual(len(r.candidates), 4)
        self.assertEqual(r.excluded_by_person, [])


if __name__ == "__main__":
    unittest.main()
