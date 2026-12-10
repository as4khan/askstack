from contextlib import closing
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/astack-loop/scripts/loop.py"


class ExecutionLoopTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.run = self.root / "run.sqlite"
        self.plan = self.root / "plan.json"
        self.plan.write_text(json.dumps({
            "goal": "Return the approved result", "candidate": "baseline",
            "gates": {"AC1": "CLI prints ready", "suite": "Repository tests pass"},
        }), encoding="utf-8")

    def args(self, action, *args):
        return [sys.executable, "-B", str(SCRIPT), action, str(self.run), *map(str, args)]

    def command(self, action, *args, ok=True):
        result = subprocess.run(self.args(action, *args), capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return json.loads(result.stdout) if ok else result.stderr

    def start(self, *args):
        return self.command("init", self.plan, *args)

    def ready(self, *args):
        return self.command("next", *args)["ready"]

    def finish(self, job, status="passed", evidence="observed output", worker=None, **fields):
        report = self.root / "report.json"
        report.write_text(json.dumps(dict(id=job["id"], candidate=job["candidate"],
                                          status=status, evidence=evidence, **fields)), encoding="utf-8")
        return self.command("finish", report, *(("--worker", worker) if worker else ()))

    def gate(self, status):
        return {"status": status, "evidence": "observed command output"}

    def checks(self, candidate, failure=None):
        job, = self.ready()
        self.assertEqual((job["stage"], job["role"]), ("implement", "astack-developer"))
        self.finish(job, result_candidate=candidate)
        test, review = self.ready("--slots", 2)
        self.assertEqual((test["role"], review["role"]), ("astack-tester", "astack-reviewer"))
        self.assertEqual((test["candidate"], review["candidate"]), (candidate, candidate))
        self.finish(test, "failed", failures=[failure]) if failure else self.finish(test)
        self.finish(review)

    def test_correction_then_all_gates_pass_on_final_candidate(self):
        self.start("--concurrency", 2)
        self.checks("candidate-one", "wrong-output")
        correction, = self.ready()
        self.assertEqual(correction["feedback"][0]["failures"], ["wrong-output"])
        self.assertEqual(correction["candidate"], "candidate-one")
        self.finish(correction, result_candidate="candidate-two")
        test, review = self.ready("--slots", 2)
        self.finish(test)
        self.finish(review)
        verify, = self.ready()
        self.assertEqual((verify["stage"], verify["candidate"]), ("verify", "candidate-two"))
        self.finish(verify, gates={key: self.gate("passed") for key in ("AC1", "suite")})
        self.assertEqual(self.command("next")["status"], "complete")
        self.assertEqual(self.ready(), [])
        self.assertEqual(self.command("status")["iteration"], 2)

    def test_repeated_failure_and_unchanged_candidate_stop(self):
        self.start("--concurrency", 2)
        self.checks("candidate-one", "wrong-output")
        self.checks("candidate-two", "wrong-output")
        self.assertIn("repeated", self.command("next")["reason"])
        self.run = self.root / "unchanged.sqlite"
        self.start("--concurrency", 2)
        self.checks("candidate-one", "wrong-output")
        correction, = self.ready()
        self.finish(correction, result_candidate="candidate-one")
        self.assertIn("unchanged", self.command("next")["reason"])

    def test_blocked_or_skipped_required_gate_prevents_completion(self):
        self.start("--concurrency", 2)
        self.checks("candidate-one")
        verify, = self.ready()
        self.finish(verify, "blocked", gates={"AC1": self.gate("passed"), "suite": self.gate("skipped")})
        self.assertEqual(self.command("next")["status"], "escalated")

    def test_iteration_and_resource_budgets(self):
        self.start("--iterations", 1, "--concurrency", 2)
        self.checks("candidate-one", "wrong-output")
        self.assertIn("iteration", self.command("next")["reason"])
        self.run = self.root / "resource.sqlite"
        self.start("--max-jobs", 1)
        job, = self.ready()
        self.finish(job, result_candidate="candidate-one")
        self.assertIn("job", self.command("next")["reason"])

    def test_pause_resume_and_cancel_drain_claims(self):
        self.start()
        job, = self.ready()
        self.assertEqual(self.command("pause")["status"], "pausing")
        self.assertEqual(self.ready(), [])
        self.finish(job, result_candidate="candidate-one")
        self.assertEqual(self.command("status")["status"], "paused")
        self.assertEqual(self.command("resume")["status"], "running")
        test, = self.ready()
        self.assertEqual(self.command("cancel")["status"], "cancelling")
        self.assertEqual(self.ready(), [])
        self.finish(test, "cancelled")
        self.assertEqual(self.command("status")["status"], "cancelled")

    def test_checkpoint_claims_are_returned_once_and_reports_are_idempotent(self):
        self.start()
        workers = [subprocess.Popen(self.args("next"), stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True) for _ in range(2)]
        reports = [worker.communicate(timeout=10) for worker in workers]
        self.assertEqual([worker.returncode for worker in workers], [0, 0], reports)
        job, = [job for output, _ in reports for job in json.loads(output)["ready"]]
        self.assertEqual(self.command("status")["active"], [job])
        self.command("attach", job["id"], "worker-1")
        self.command("attach", job["id"], "worker-1")
        self.assertEqual(self.command("status")["active"], [{**job, "worker": "worker-1"}])
        self.command("attach", job["id"], "worker-2", ok=False)
        self.assertEqual(self.ready(), [])
        self.command("finish", self.write_report(job, result_candidate="candidate-one"), ok=False)
        self.finish(job, worker="worker-1", result_candidate="candidate-one")
        self.finish(job, worker="worker-1", result_candidate="candidate-one")
        self.assertIn("different report", self.command("finish", self.write_report(
            job, result_candidate="different"), "--worker", "worker-1", ok=False))
        test, = self.ready()
        self.command("recover", test["id"], "--stopped")
        self.assertEqual(self.command("next")["status"], "escalated")
        self.assertEqual(self.ready(), [])

    def write_report(self, job, **extra):
        report = self.root / "report.json"
        report.write_text(json.dumps(dict(id=job["id"], candidate=job["candidate"],
                                          status="passed", evidence="observed output", **extra)),
                          encoding="utf-8")
        return report

    def test_runtime_expiry_preserves_unsettled_claim(self):
        self.start("--seconds", 2)
        job, = self.ready()
        with closing(sqlite3.connect(self.run)) as db, db:
            state = json.loads(db.execute("SELECT state FROM checkpoint").fetchone()[0])
            state["deadline"] = time.time() - 1
            db.execute("UPDATE checkpoint SET state=?", (json.dumps(state),))
        status = self.command("next")
        self.assertEqual(status["status"], "stopping")
        self.assertEqual(status["active"], [job])
        self.finish(job, "timed_out")
        self.assertEqual(self.command("status")["status"], "escalated")

    def test_rejects_stale_reports_and_missing_verification_gates(self):
        self.start("--concurrency", 2)
        self.checks("candidate-one")
        verify, = self.ready()
        self.assertIn("candidate", self.command("finish", self.write_report(
            {**verify, "candidate": "stale"}, gates={}), ok=False))
        self.assertIn("gates", self.command("finish", self.write_report(
            verify, gates={"AC1": self.gate("passed")}), ok=False))
        self.assertEqual(self.command("status")["active"], [verify])

    def test_worker_cannot_occupy_both_parallel_claims(self):
        self.start("--concurrency", 2)
        writer, = self.ready()
        self.finish(writer, result_candidate="candidate-one")
        test, review = self.ready("--slots", 2)
        self.command("attach", test["id"], "child-1")
        self.assertIn("active claim", self.command("attach", review["id"], "child-1", ok=False))
        self.command("attach", review["id"], "child-2")
        self.assertIn("worker", self.command("finish", self.write_report(review),
                                             "--worker", "child-1", ok=False))
        self.assertIn("failure IDs", self.command("finish", self.write_report(review, failures=["regression"]),
                                                  "--worker", "child-2", ok=False))

    def test_report_crossing_deadline_cannot_complete_run(self):
        self.start("--concurrency", 2)
        self.checks("candidate-one")
        verify, = self.ready()
        spec = importlib.util.spec_from_file_location("execution_loop_at_deadline", SCRIPT)
        loop = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loop)
        args = loop.argparse.Namespace(action="finish", run=self.run, worker=None, report=self.write_report(
            verify, gates={key: self.gate("passed") for key in ("AC1", "suite")}))
        deadline = verify["deadline"]
        with patch.object(loop, "time") as clock:
            clock.time.side_effect = iter([deadline - 1] + [deadline + 1] * 5)
            self.assertEqual(loop.execute(args)["status"], "escalated")

    def test_runs_actual_candidate_check_after_correction(self):
        self.plan.write_text(json.dumps({
            "goal": "CLI prints ready", "candidate": "baseline", "gates": {"AC1": "CLI prints ready"},
        }), encoding="utf-8")
        self.start()
        runner = self.root / "candidate.py"

        def snapshot(source):
            runner.write_text(source, encoding="utf-8")
            return hashlib.sha256(runner.read_bytes()).hexdigest()

        def observed():
            return subprocess.check_output([sys.executable, str(runner)], text=True, timeout=5).strip()

        writer, = self.ready()
        self.finish(writer, result_candidate=snapshot("print('waiting')\n"))
        test, = self.ready()
        self.assertEqual(test["candidate"], hashlib.sha256(runner.read_bytes()).hexdigest())
        output = observed()
        self.assertEqual(output, "waiting")
        self.finish(test, "failed", evidence=f"CLI printed {output!r}", failures=["AC1"])
        review, = self.ready()
        self.finish(review)
        writer, = self.ready()
        self.finish(writer, result_candidate=snapshot("print('ready')\n"))
        test, = self.ready()
        output = observed()
        self.assertEqual(output, "ready")
        self.finish(test, evidence=f"CLI printed {output!r}")
        review, = self.ready()
        self.finish(review)
        verify, = self.ready()
        self.assertEqual(verify["candidate"], hashlib.sha256(runner.read_bytes()).hexdigest())
        output = observed()
        self.assertEqual(output, "ready")
        self.finish(verify, gates={"AC1": {"status": "passed", "evidence": f"CLI printed {output!r}"}})
        self.assertEqual(self.command("status")["status"], "complete")

    def test_verification_failures_route_back_to_developer_with_gate_evidence(self):
        self.start("--concurrency", 2)
        self.checks("candidate-one")
        verify, = self.ready()
        self.finish(verify, "failed", gates={"AC1": self.gate("failed"), "suite": self.gate("passed")})
        correction, = self.ready()
        self.assertEqual(correction["role"], "astack-developer")
        self.assertEqual(correction["feedback"][0]["gates"], {"AC1": self.gate("failed")})

    def test_cancelled_run_cannot_resume_and_init_cannot_replace_it(self):
        self.start()
        self.assertEqual(self.command("cancel")["status"], "cancelled")
        self.command("resume", ok=False)
        self.command("init", self.plan, ok=False)
        self.assertEqual(self.command("status")["status"], "cancelled")


if __name__ == "__main__":
    unittest.main()
