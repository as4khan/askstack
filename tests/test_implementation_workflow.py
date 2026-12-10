import json
from pathlib import Path
import subprocess
import sys
import unittest


FIXTURE = Path(__file__).resolve().parent / "fixtures" / "implementation"


class ImplementationWorkflowTests(unittest.TestCase):
    def run_fixture(self, *args):
        return subprocess.run(
            [sys.executable, "-B", *args], cwd=FIXTURE,
            capture_output=True, text=True, timeout=20,
        )

    def test_current_behavior_has_a_green_baseline_for_refactoring(self):
        result = self.run_fixture("-m", "unittest", "test_inventory")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ran 4 tests", result.stderr)

    def test_feature_fixture_fails_because_minimum_stock_is_missing(self):
        result = self.run_fixture("-m", "unittest", "checks.NewBehavior.test_minimum_stock")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("unexpected keyword argument 'minimum_stock'", result.stderr)

    def test_regression_fixture_reproduces_the_zero_limit_defect(self):
        result = self.run_fixture("-m", "unittest", "checks.NewBehavior.test_zero_limit")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("AssertionError", result.stderr)
        self.assertIn("zero limit should return no matching rows", result.stderr)

    def test_performance_fixture_measures_and_checks_the_workload(self):
        result = self.run_fixture("bench_inventory.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        measurement = json.loads(result.stdout)
        self.assertEqual(measurement["workload"], {"rows": 3000, "reserved": 1500})
        self.assertEqual(measurement["available"], 1500)
        self.assertEqual(len(measurement["samples_ms"]), 5)
        self.assertGreater(measurement["median_ms"], 0)
        self.assertLessEqual(measurement["min_ms"], measurement["median_ms"])
        self.assertLessEqual(measurement["median_ms"], measurement["max_ms"])
