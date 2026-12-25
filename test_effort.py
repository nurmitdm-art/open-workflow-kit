import unittest
from effort import score

class EffortTests(unittest.TestCase):
    def test_ranking(self):
        self.assertEqual(score([
            {"name":"a","runs_per_week":2,"effort_per_run":3},
            {"name":"b","runs_per_week":5,"effort_per_run":2},
        ]), [("b", 10), ("a", 6)])

    def test_zero_and_fraction(self):
        self.assertEqual(score([
            {"name":"monthly","runs_per_week":0.25,"effort_per_run":4},
            {"name":"paused","runs_per_week":0,"effort_per_run":5},
        ]), [("monthly", 1.0), ("paused", 0)])

    def test_invalid(self):
        for runs, effort in [(-1, 3), (1, 11), (True, 3), (float("nan"), 4), (3, 0)]:
            with self.subTest(runs=runs, effort=effort):
                with self.assertRaises(ValueError):
                    score([{"name":"bad","runs_per_week":runs,"effort_per_run":effort}])

    def test_empty(self):
        self.assertEqual(score([]), [])

if __name__ == "__main__":
    unittest.main()
