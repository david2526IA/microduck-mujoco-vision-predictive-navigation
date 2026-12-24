import unittest

import numpy as np

from duckworld.experiment import ACTIONS, ROOT, falls


class TestWorld(unittest.TestCase):
    def test_matched(self):
        with np.load(ROOT / "data/trials.npz") as data:
            self.assertEqual(data["q"].shape, (240, 3, 41, 21))
            np.testing.assert_array_equal(data["seeds"], np.arange(1000, 1240))
            self.assertTrue(np.isfinite(data["q"]).all())
            self.assertLess(np.ptp(data["x"][:, :, :-1], axis=1).max(), 1e-8)
            np.testing.assert_allclose(data["x"][0, :, -1], ACTIONS)

    def test_fall(self):
        q = np.zeros((3, 2, 21))
        q[..., 2] = 0.12
        q[..., 3] = 1
        q[1, 0, 2] = 0.03
        q[2, 1, 3:5] = [0, 1]
        np.testing.assert_array_equal(falls(q), [False, True, True])

    def test_outcomes(self):
        with np.load(ROOT / "evidence/predictions.npz") as pred:
            labels = falls(np.load(ROOT / "data/trials.npz")["q"][200:])
            np.testing.assert_array_equal(pred["labels"], labels)
            np.testing.assert_array_equal(pred["chosen"], pred["risk"].argmin(1))
            self.assertTrue(np.all((pred["risk"] >= 0) & (pred["risk"] <= 1)))

    def test_reload_and_predict(self):
        from duckworld.infer import Predictor

        model = Predictor()
        data = np.load(ROOT / "data/trials.npz")
        pred = np.load(ROOT / "evidence/predictions.npz")
        for i, state in enumerate(data["x"][200:, 0, :-1]):
            risk, xyz = model.predict(state)
            np.testing.assert_allclose(risk, pred["risk"][i], atol=1e-5)
            np.testing.assert_allclose(xyz, pred["offset"][i], atol=1e-5)
        with self.assertRaises(ValueError):
            model.predict(np.full(25, np.nan))

    def test_asset_integrity(self):
        import hashlib
        import json

        root = ROOT / "third_party"
        for name, expected in json.loads((root / "manifest.json").read_text())[
            "sha256"
        ].items():
            self.assertEqual(
                hashlib.sha256((root / name).read_bytes()).hexdigest(), expected, name
            )

    def test_report_matches_selected_branches(self):
        import csv
        import json

        with (ROOT / "evidence/branches.csv").open() as f:
            rows = list(csv.DictReader(f))
        report = json.loads((ROOT / "evidence/metrics.json").read_text())
        self.assertEqual(len(rows), 120)
        selected = [r for r in rows if int(r["selected"])]
        self.assertEqual(len(selected), 40)
        self.assertEqual(len({r["seed"] for r in selected}), 40)
        self.assertEqual(
            sum(int(r["fall"]) for r in selected), report["falls_selected"]
        )
        self.assertLessEqual(report["falls_oracle"], report["falls_selected"])
