import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "skills/astack-verify/scripts/run_check.py"
FIXTURE = ROOT / "tests/fixtures/verification"


class VerificationWorkflowTests(unittest.TestCase):
    def run_check(self, *args, command=(), cwd=FIXTURE):
        invocation = [sys.executable, "-B", str(RUNNER), "queue-status",
                      "--cwd", str(cwd), *args]
        if command:
            invocation += ["--", *command]
        result = subprocess.run(invocation, cwd=FIXTURE, capture_output=True, text=True, timeout=10)
        self.assertTrue(result.stdout, result.stderr)
        return result.returncode, json.loads(result.stdout)

    def test_runtime_output_matches_acceptance_fixture(self):
        code, report = self.run_check(
            "--expected-stdout", "ready.txt",
            command=(sys.executable, "status.py", "0"),
        )
        self.assertEqual((code, report["status"], report["exit_code"]), (0, "passed", 0))
        self.assertEqual(Path(report["cwd"]), FIXTURE)
        self.assertEqual(report["command"], [sys.executable, "status.py", "0"])
        self.assertEqual(report["stdout"], "status=ready\n")

    def test_zero_exit_does_not_hide_an_output_mismatch(self):
        code, report = self.run_check(
            "--expected-stdout", "pending.txt",
            command=(sys.executable, "status.py", "2"),
        )
        self.assertEqual((code, report["status"], report["exit_code"]), (1, "failed", 0))
        self.assertIn("stdout", report["reason"])
        self.assertEqual(report["stdout"], "status=ready\n")

    def test_executed_command_failure_preserves_its_exit_and_stderr(self):
        code, report = self.run_check(command=(sys.executable, "status.py", "invalid"))
        self.assertEqual((code, report["status"], report["exit_code"]), (1, "failed", 2))
        self.assertIn("invalid int value", report["stderr"])

    def test_missing_executable_is_blocked(self):
        code, report = self.run_check(command=(str(FIXTURE / "absent-runner"),))
        self.assertEqual((code, report["status"], report["exit_code"]), (2, "blocked", None))
        self.assertIn("absent-runner", report["reason"])

    def test_missing_expected_output_blocks_before_execution(self):
        code, report = self.run_check(
            "--expected-stdout", "unavailable.txt",
            command=(sys.executable, "status.py", "0"),
        )
        self.assertEqual((code, report["status"], report["exit_code"]), (2, "blocked", None))
        self.assertIn("unavailable.txt", report["reason"])
        self.assertEqual(report["stdout"], "")

    def test_timeout_has_no_completed_exit_code(self):
        code, report = self.run_check(
            "--timeout", "0.2",
            command=(sys.executable, "-c", "import time; time.sleep(2)"),
        )
        self.assertEqual((code, report["status"], report["exit_code"]), (2, "blocked", None))
        self.assertIn("timed out", report["reason"])

    def test_intentionally_skipped_check_does_not_claim_success(self):
        code, report = self.run_check("--skip", "No frontend in this change")
        self.assertEqual((code, report["status"], report["exit_code"]), (3, "skipped", None))
        self.assertEqual(report["reason"], "No frontend in this change")
        self.assertEqual(report["command"], [])

    def test_arguments_after_delimiter_belong_to_the_target(self):
        code, report = self.run_check(
            command=(sys.executable, "-c", "import sys; print(sys.argv[1])", "--skip"),
        )
        self.assertEqual((code, report["status"]), (0, "passed"))
        self.assertEqual(report["stdout"], "--skip\n")

    def test_relative_executable_is_resolved_in_the_checked_directory(self):
        executable = Path(sys.executable)
        command = (f"./{executable.name}", "-c", "print('ran from selected directory')")
        code, report = self.run_check(command=command, cwd=executable.parent)
        self.assertEqual((code, report["status"]), (0, "passed"))
        self.assertEqual(report["command"], list(command))
        self.assertEqual(report["stdout"], "ran from selected directory\n")

    def test_excessive_timeout_is_rejected_before_launch(self):
        result = subprocess.run(
            [sys.executable, "-B", str(RUNNER), "timeout", "--timeout", "1e100",
             "--", sys.executable, "-c", "print('should not run')"],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("--timeout", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
