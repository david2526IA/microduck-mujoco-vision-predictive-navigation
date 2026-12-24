"""Contracts for the route planner and physical benchmark."""

import json
import unittest

import numpy as np

from duckworld.arena import GOAL, POSTS
from duckworld.course import guide, layout
from duckworld.navigation import Planner
from duckworld.scene import ROOT


class NavigationTests(unittest.TestCase):
    def test_route_endpoints(self):
        for seed in range(12):
            route = guide(layout(seed))
            np.testing.assert_allclose(
                route[[0, -1]], np.array([[0, 0], GOAL]), atol=1e-8
            )
            self.assertTrue(np.all(np.diff(route[:, 0]) > 0))

    def test_stop_if_no_clearance(self):
        idx, _, gap, _ = Planner().choose(np.zeros(2), 0, np.array([[0.09, 0]]))
        self.assertEqual(idx, -1)
        self.assertTrue(np.all(gap < 0.035))

    def test_rotation(self):
        planner = Planner(False)
        _, paths, _, _ = planner.choose(np.zeros(2), np.pi / 2, POSTS)
        np.testing.assert_allclose(paths[:, :, 1], planner.paths[:, :, 0], atol=1e-8)
        np.testing.assert_allclose(paths[:, :, 0], -planner.paths[:, :, 1], atol=1e-8)

    def test_decision_replay(self):
        run = json.loads((ROOT / "evidence/gym.json").read_text())
        plan = Planner()
        self.assertEqual(run["status"], "goal")
        self.assertEqual(run["contact_samples"], 0)
        self.assertTrue(run["guided"])
        self.assertLess(np.linalg.norm(np.array(run["final"]) - GOAL), 0.18)
        for i, row in enumerate(run["decisions"]):
            self.assertEqual(row["step"], i * 10)
            selected, paths, gaps, cost = plan.choose(
                np.array(row["position"]), row["yaw"], POSTS
            )
            self.assertEqual(row["selected"], selected)
            np.testing.assert_allclose(paths, row["paths"])
            self.assertGreaterEqual(gaps[selected], 0.035)
            self.assertEqual(cost[selected], cost[gaps >= 0.035].min())

    def test_benchmark_pairs(self):
        rows = json.loads((ROOT / "evidence/navigation.json").read_text())
        self.assertEqual(len(rows), 24)
        for i in range(12):
            a, b = rows[2 * i : 2 * i + 2]
            self.assertEqual(a["posts"], b["posts"])
            self.assertEqual((a["seed"], b["seed"]), (i, i))
            self.assertEqual((a["policy"], b["policy"]), ("predictive", "straight"))
            np.testing.assert_allclose(a["posts"], layout(i))

    def test_gait_bank(self):
        bank = np.load(ROOT / "models/gait.npz")
        self.assertEqual(bank["paths"].shape, (7, 5, 20, 2))
        self.assertTrue(np.isfinite(bank["paths"]).all())
        scores = json.loads((ROOT / "evidence/gait-validation.json").read_text())
        self.assertEqual(len(scores), 28)
        self.assertLess(
            sum(r["ade_m"] for r in scores), sum(r["ideal_ade_m"] for r in scores)
        )
