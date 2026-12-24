"""Camera-only navigation regressions."""

import unittest

import numpy as np

from duckworld.course import guide
from duckworld.navigation import Planner
from duckworld.vision import Memory, detect


class VisionTests(unittest.TestCase):
    def test_blank_frame_has_no_map(self):
        image = np.zeros((240, 320, 3), dtype=np.uint8)
        self.assertEqual(detect(image, np.zeros(3), np.eye(3), 0.105), [])
        choice, _, _, _ = Planner(incremental=True).choose(
            np.zeros(2), 0, np.empty((0, 2))
        )
        self.assertEqual(choice, 3)

    def test_confirmation_and_occlusion(self):
        m = Memory()
        hit = (np.array([0.92, 0.1]), [10, 20, 30, 40], 0.92)
        m.observe([hit])
        self.assertEqual(m.landmarks(), [])
        m.observe([hit])
        m.observe([])
        self.assertEqual(m.version, 1)
        self.assertEqual(m.landmarks()[0]["xy"], [0.92, 0.1])

    def test_replan_from_current_pose(self):
        route = guide(np.array([[2.0, 0.2]]), [1.1, -0.2])
        np.testing.assert_allclose(route[0], [1.1, -0.2])
