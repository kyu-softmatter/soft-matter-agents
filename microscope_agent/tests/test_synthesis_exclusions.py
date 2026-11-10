"""Task 107: S4 does not combine a configuration the person excluded.

    python -m unittest microscope_agent/tests/test_synthesis_exclusions.py

Reads mic-20261109-001 as committed: its folder still holds the widefield_inline
axis cards (the record), and configs.json lists widefield_inline under
excluded_by_person from goal revision 3. On the code from before the change
this loads two configurations; the watched failure is that load.
"""

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
os.environ.setdefault("PYTHONUTF8", "1")
import synthesis  # noqa: E402

QID = "mic-20261109-001"


class ExcludedNotCombined(unittest.TestCase):
    def test_excluded_configuration_is_not_loaded_though_its_cards_exist(self):
        goal, configs, by_config = synthesis.load_fanout(QID)
        self.assertIn("widefield_inline", {r["config"] for r in configs["excluded_by_person"]})
        self.assertTrue(list((synthesis.QUESTIONS / QID).glob("axis_widefield_inline_*.json")))
        self.assertEqual(set(by_config), {"widefield_side"})


if __name__ == "__main__":
    unittest.main()
