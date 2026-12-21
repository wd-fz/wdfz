"""Boundary conditions for the offline reference check."""

import unittest

import numpy as np

from review_turnarounds import below_half_percent, measure, windows


class ReferenceReview(unittest.TestCase):
    def test_threshold_is_strict(self):
        self.assertTrue(below_half_percent(1, 400))
        self.assertFalse(below_half_percent(2, 400))
        self.assertFalse(below_half_percent(3, 400))
        self.assertTrue(below_half_percent(2, 401))
        self.assertFalse(below_half_percent(2, 399))
        for a, b in ((-1, 500), (1, 0), (11, 10)):
            with self.assertRaises(ValueError):
                below_half_percent(a, b)

    def test_byte_differences_count_once_per_pixel(self):
        ref = np.zeros((20, 20, 3), np.uint8)
        frame = ref.copy()
        for channel in range(3):
            frame.fill(0)
            frame[0, 0, channel] = 1
            result = measure(ref, frame)
            self.assertEqual(result["different"], 1)
            self.assertTrue(result["passed"])
        frame[0, 0] = 255
        self.assertEqual(measure(ref, frame)["different"], 1)
        frame[19, 19, 1] = 1
        result = measure(ref, frame)
        self.assertFalse(result["passed"])
        self.assertEqual(result["absolute_rgb"], 766)
        self.assertEqual(result["max_channel"], 255)
        self.assertEqual((result["red"], result["green"], result["blue"]), (1, 2, 1))
        self.assertEqual(measure(frame, ref)["different"], 2)
        self.assertEqual(measure(frame, frame)["different"], 0)

    def test_no_scaling_or_broadcast(self):
        ref = np.zeros((21, 20, 3), np.uint8)
        with self.assertRaises(ValueError):
            measure(ref, ref[:1])
        with self.assertRaises(ValueError):
            measure(ref, ref[:, :, :1])

    def test_distinct_native_frames(self):
        shots = windows()
        paths = [v[-1] for v in shots]
        self.assertEqual(len(paths), 285)
        self.assertIn("X/shots/class_boy-upper.png", paths)
        self.assertIn("X/shots/class_boy-lower.png", paths)
        self.assertEqual(len(set(paths)), 285)
        self.assertEqual(sum(p.startswith("AQ/mesh-") for p in paths), 27)
        self.assertEqual(sum(p.startswith("AQ/") for p in paths), 180)
        self.assertEqual(
            sum(
                (x1 - x) * (y1 - y)
                for _, _, (x, y, x1, y1), p in shots
                if not p.startswith("AQ/")
            ),
            35_598_336,
        )


if __name__ == "__main__":
    unittest.main()
