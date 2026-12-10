import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
MODE = ROOT / "skills/astack-mode"
ROUTER = MODE / "scripts/route.py"
FIXTURE = ROOT / "tests/fixtures/routing/requests.json"


class WorkflowRoutingTests(unittest.TestCase):
    def run_route(self, request, *options):
        result = subprocess.run(
            [sys.executable, "-B", str(ROUTER), *options, "--", request],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_representative_requests_select_the_task_and_primary_workflow(self):
        cases = json.loads(FIXTURE.read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(request=case["request"]):
                route = self.run_route(case["request"])
                self.assertEqual(route["task"], case["task"])
                self.assertEqual(route["level"], case["level"])
                self.assertEqual(route["primary"], case["primary"])

    def test_standard_build_uses_existing_requirements_without_planning_stages(self):
        route = self.run_route("Implement the approved export spec")
        self.assertEqual([step["target"] for step in route["steps"]],
                         ["astack-build", "astack-verify"])
        self.assertIn("when", route["steps"][1])

    def test_large_ambiguous_feature_gets_conditional_design_and_review(self):
        route = self.run_route(
            "Add a new export flow", "--complexity", "high", "--ambiguity", "high",
        )
        self.assertEqual(route["level"], "rigorous")
        self.assertEqual([step["target"] for step in route["steps"]], [
            "astack-grill", "astack-architect", "astack-spec", "astack-plan",
            "astack-build", "astack-review", "astack-verify",
        ])
        self.assertTrue(all("when" in step for step in route["steps"] if step["target"] != "astack-build"))

    def test_depth_thresholds_use_each_of_the_three_factors(self):
        for factor in ("complexity", "ambiguity", "risk"):
            with self.subTest(factor=factor):
                for value, expected in (("medium", "standard"), ("high", "rigorous")):
                    route = self.run_route("How does the parser work?", f"--{factor}", value)
                    self.assertEqual(route["level"], expected)
                    self.assertEqual(route["factors"][factor], value)

    def test_explicit_task_and_level_take_precedence_without_erasing_risk(self):
        route = self.run_route("Build the authentication change", "--task", "review", "--level",
                               "Fast", "--risk", "high")
        self.assertEqual((route["task"], route["level"], route["recommended_level"]),
                         ("review", "fast", "rigorous"))
        self.assertEqual(route["primary"], "astack-review")
        self.assertTrue(route["safeguards"])
        self.assertIn("override", route["reason"])

    def test_unknown_requests_are_left_for_clarification(self):
        route = self.run_route("The export configuration")
        self.assertEqual(route["status"], "needs_intent")
        self.assertEqual(route["steps"], [])
        self.assertIsNone(route["task"])

    def test_specific_outputs_choose_the_matching_existing_skill(self):
        cases = (
            ("Verify the acceptance criteria", "review", "astack-verify"),
            ("Plan the implementation of the approved specification", "architecture", "astack-plan"),
            ("Write a spec for the approved export behavior", "architecture", "astack-spec"),
        )
        for request, task, primary in cases:
            with self.subTest(request=request):
                route = self.run_route(request)
                self.assertEqual((route["task"], route["primary"]), (task, primary))
                self.assertEqual([step["target"] for step in route["steps"]].count(primary), 1)

    def test_diagnosis_and_benchmark_only_routes_preserve_read_only_scope(self):
        for request, primary in (
            ("Diagnose the intermittent parser crash", "astack-debug"),
            ("Benchmark the import", "astack-perf"),
        ):
            with self.subTest(request=request):
                route = self.run_route(request, "--level", "rigorous")
                self.assertTrue(route["read_only"])
                self.assertEqual(route["steps"], [{"target": primary}])

    def test_read_only_override_does_not_queue_implementation(self):
        route = self.run_route("Implement the export", "--read-only", "--level", "rigorous")
        self.assertTrue(route["read_only"])
        self.assertEqual(route["primary"], "references/investigation.md")
        self.assertEqual(route["steps"], [{"target": "references/investigation.md"}])

    def test_explicit_follow_up_edits_are_retained_across_common_phrasings(self):
        for request, task in (
            ("Diagnose the parser and fix it", "debugging"),
            ("Diagnose the parser, then fix it", "debugging"),
            ("Investigate the parser, then fix it", "debugging"),
            ("Benchmark the import, then optimize it", "performance"),
        ):
            with self.subTest(request=request):
                route = self.run_route(request)
                self.assertEqual(route["task"], task)
                self.assertFalse(route["read_only"])

    def test_explicit_no_edit_language_is_not_confused_with_a_read_only_feature(self):
        constrained = self.run_route("Debug the parser without changing files")
        feature = self.run_route("Implement a read-only reporting role")
        self.assertTrue(constrained["read_only"])
        self.assertFalse(feature["read_only"])

    def test_review_depth_accounts_for_the_risk_of_the_change(self):
        review = self.run_route("Review this production migration")
        fast = self.run_route("Review this permission change", "--level", "fast")
        self.assertEqual((review["task"], review["level"]), ("review", "rigorous"))
        self.assertEqual((fast["level"], fast["recommended_level"]), ("fast", "rigorous"))
        self.assertTrue(fast["safeguards"])

    def test_every_route_is_bounded_and_points_to_real_targets(self):
        route_request = runpy.run_path(str(ROUTER))["route_request"]
        cases = json.loads(FIXTURE.read_text(encoding="utf-8"))
        for task in sorted({case["task"] for case in cases}):
            for level in ("fast", "standard", "rigorous"):
                with self.subTest(task=task, level=level):
                    route = route_request("", task=task, level=level,
                                          complexity="high", ambiguity="high", risk="high")
                    targets = [step["target"] for step in route["steps"]]
                    self.assertIn(route["primary"], targets)
                    self.assertNotIn("astack-mode", targets)
                    self.assertEqual(len(targets), len(set(targets)))
                    self.assertLessEqual(len(targets), 7)
                    for target in targets:
                        if target.startswith("astack-"):
                            self.assertTrue((ROOT / "skills" / target / "SKILL.md").is_file(), target)
                        else:
                            self.assertTrue((MODE / target).is_file(), target)
