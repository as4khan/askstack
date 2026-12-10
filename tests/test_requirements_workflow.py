from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/astack-plan/scripts/check_plan.py"
FIXTURES = ROOT / "tests/fixtures/requirements"


class RequirementsWorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.plan = (FIXTURES / "plan.md").read_text(encoding="utf-8")
        self.spec = (FIXTURES / "spec.md").read_text(encoding="utf-8")

    def run_check(self, plan, spec=None):
        plan_file = self.work / "plan.md"
        plan_file.write_text(plan, encoding="utf-8")
        arguments = [sys.executable, str(SCRIPT), str(plan_file)]
        if spec is not None:
            spec_file = self.work / "spec.md"
            spec_file.write_text(spec, encoding="utf-8")
            arguments += ["--spec", str(spec_file)]
        return subprocess.run(arguments, capture_output=True, text=True, cwd=self.work)

    def test_approved_spec_edges_and_required_criteria_match(self):
        result = self.run_check(self.plan, self.spec)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("3 tasks", result.stdout)
        self.assertIn("3 acceptance criteria", result.stdout)

    def test_one_task_can_use_criteria_agreed_in_conversation(self):
        result = self.run_check(
            "# Correct the heading\n\n"
            "## T01 Use the agreed wording\n"
            "- Depends on: none\n"
            "- Covers: AC-01\n"
            "- Verify: Render the heading and compare it with the approved wording.\n"
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_packaged_templates_share_the_same_contract(self):
        plan = (ROOT / "skills/astack-plan/assets/task.md").read_text(encoding="utf-8")
        spec = (ROOT / "skills/astack-spec/assets/spec.md").read_text(encoding="utf-8")
        result = self.run_check(plan, spec)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_headings_in_verification_examples_are_not_plan_sections(self):
        plan = self.plan + "\n```text\n## Download complete\n```\n"
        spec = self.spec + "\n~~~md\n## Acceptance criteria\n- AC-98 example only\n~~~\n"
        result = self.run_check(plan, spec)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_invalid_dependency_graphs(self):
        cases = (
            (self.plan.replace("T01, T02", "T01, T99"), "unknown dependency T99"),
            (self.plan.replace("none", "T02"), "cycle"),
            (self.plan.replace("none", "T01"), "depends on itself"),
            (self.plan.replace("T01, T02", "T01, T01"), "duplicate"),
        )
        for plan, message in cases:
            with self.subTest(message=message):
                result = self.run_check(plan, self.spec)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)

    def test_rejects_unknown_or_missing_acceptance_coverage(self):
        cases = (
            (self.plan.replace("Covers: AC-02", "Covers: AC-90"), "AC-90"),
            (self.plan.replace("Covers: AC-02", "Covers: AC-01"), "uncovered"),
        )
        for plan, message in cases:
            with self.subTest(message=message):
                result = self.run_check(plan, self.spec)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)

    def test_rejects_unverifiable_or_ambiguous_task_sections(self):
        cases = (
            (self.plan.replace("## T02", "## T01"), "duplicate task"),
            (self.plan.replace("- Verify: Export a fixture", "- Review: Export a fixture"), "Verify"),
            (self.plan.replace("## T02", "## Task 2"), "task heading"),
        )
        for plan, message in cases:
            with self.subTest(message=message):
                result = self.run_check(plan, self.spec)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)

    def test_rejects_duplicate_criteria_in_the_approved_spec(self):
        result = self.run_check(self.plan, self.spec.replace("- AC-02", "- AC-01"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("duplicate acceptance criterion AC-01", result.stderr)
