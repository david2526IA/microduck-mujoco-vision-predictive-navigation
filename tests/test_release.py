"""Check the visual navigation benchmark separately from the fall predictor."""

import json
import unittest
from pathlib import Path
from statistics import median


class ReleaseTest(unittest.TestCase):
    def test_navigation_results(self):
        path = Path(__file__).resolve().parents[1] / "evidence"
        rows = json.loads((path / "vision-benchmark.json").read_text())
        self.assertEqual(len(rows), 12)
        self.assertEqual(
            {(r["seed"], r["lighting"]) for r in rows},
            {
                (s, lighting)
                for s in (0, 20, 21, 22, 23, 24)
                for lighting in ("day", "late")
            },
        )
        self.assertEqual([r["status"] for r in rows].count("goal"), 11)
        self.assertFalse(any(r["contact_samples"] for r in rows))
        errors = [err for row in rows for err in row["errors_cm"]]
        self.assertEqual(len(errors), 58)
        self.assertAlmostEqual(median(errors), 1.21)
        demo = json.loads((path / "seed20.json").read_text())
        self.assertEqual(
            (demo["vision"], demo["seed"], demo["status"], demo["contact_samples"]),
            (True, 20, "goal", 0),
        )
