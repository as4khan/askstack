import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/astack-swarm/scripts/swarm.py"


class SwarmTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        for file in ("a", "b"):
            (self.repo / file).write_text("original\n")
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "Fixture baseline")
        self.run = self.root / "run"
        self.graph = self.root / "graph.json"

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True)

    def command(self, action, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), action, str(self.run), *args],
                                cwd=self.repo, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return json.loads(result.stdout) if ok else result.stderr

    def task(self, id, file, needs=()):
        return dict(id=id, goal=f"Work on {file}", depends_on=list(needs), write_paths=[file])

    def start(self, tasks, *args, ok=True):
        self.graph.write_text(json.dumps(tasks), encoding="utf-8")
        return self.command("init", str(self.graph), *args, ok=ok)

    def finish(self, id, status="complete"):
        report = self.root / "report.json"
        task = next(task for task in self.command("status")["tasks"] if task["id"] == id)
        report.write_text(json.dumps(dict(id=id, baseline=task["baseline"], status=status, summary="Fixture result",
                                          checks=[dict(status="passed", command="fixture check",
                                                       evidence="observed fixture output")])),
                          encoding="utf-8")
        return self.command("finish", str(report))

    def test_parallel_frontier_and_dependent_snapshot(self):
        self.start([self.task("A", "a"), self.task("B", "b"), self.task("C", "a", ["A", "B"])],
                   "--jobs", "2")
        ready = self.command("next", "--slots", "2")["ready"]
        self.assertEqual([task["id"] for task in ready], ["A", "B"])
        # Both processes must reach the barrier before either can write its result.
        code = ("from pathlib import Path; import sys,time\n"
                "barrier,other,file=map(Path,sys.argv[1:]); barrier.touch()\n"
                "deadline=time.monotonic()+5\n"
                "while not other.exists():\n"
                "    assert time.monotonic()<deadline\n"
                "    time.sleep(.02)\n"
                "file.write_text(file.name+' integrated\\n')\n")
        workers = [subprocess.Popen([sys.executable, "-c", code, str(self.root / own),
                                    str(self.root / peer), str(Path(task["worktree"]) / file)])
                   for task, file, own, peer in zip(ready, ("a", "b"), ("r1", "r2"), ("r2", "r1"))]
        for worker in workers:
            self.assertEqual(worker.wait(timeout=10), 0)
        self.finish("A")
        self.assertEqual(self.command("next", "--slots", "2")["ready"], [])
        self.finish("B")
        task, = self.command("next", "--slots", "2")["ready"]
        self.assertEqual(task["id"], "C")
        self.assertEqual((Path(task["worktree"]) / "a").read_text(), "a integrated\n")
        self.assertEqual((Path(task["worktree"]) / "b").read_text(), "b integrated\n")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_failures_block_dependents_and_cleanup_preserves_changes(self):
        self.start([self.task("A", "a"), self.task("B", "b", ["A"]), self.task("C", "b", ["B"])])
        task, = self.command("next")["ready"]
        dirty = Path(task["worktree"]) / "a"
        dirty.write_text("recover me")
        self.finish("A", "timed_out")
        self.assertEqual(self.command("next")["ready"], [])
        status = self.command("status")
        self.assertEqual([task["status"] for task in status["tasks"]], ["timed_out", "blocked", "blocked"])
        self.command("cleanup")
        self.assertEqual(dirty.read_text(), "recover me")

    def test_rejects_graph_conflicts_and_cycles(self):
        self.assertIn("overlap", self.start([self.task("A", "a"), self.task("B", "a")], ok=False))
        self.assertIn("cycle", self.start([self.task("A", "a", ["B"]), self.task("B", "b", ["A"])],
                                          ok=False))
        self.assertFalse(self.run.exists())

    def test_out_of_scope_patch_is_not_integrated_and_clean_tree_can_be_removed(self):
        self.start([self.task("A", "a"), self.task("B", "b")])
        task, = self.command("next")["ready"]
        (Path(task["worktree"]) / "b").write_text("outside scope")
        self.assertEqual(self.finish("A")["status"], "failed")
        self.assertEqual((self.run / "integration" / "b").read_text(), "original\n")
        task, = self.command("next")["ready"]
        self.finish("B", "cancelled")
        self.command("cleanup")
        self.assertFalse(Path(task["worktree"]).exists())

    def test_external_integration_edit_blocks_patch_and_is_preserved(self):
        self.start([self.task("A", "a")])
        task, = self.command("next")["ready"]
        (Path(task["worktree"]) / "a").write_text("worker")
        conflict = self.run / "integration" / "a"
        conflict.write_text("external")
        result = self.finish("A")
        self.assertEqual(result["status"], "failed")
        self.assertIn("outside the recorded run", result["integration_error"])
        self.assertEqual(conflict.read_text(), "external")
        self.assertEqual(self.command("cleanup")["retained"][0]["worktree"], task["worktree"])

    def test_preparation_failure_does_not_hide_an_already_prepared_worker(self):
        self.start([self.task("A", "a"), self.task("B", "b/child")], "--jobs", "2")
        batch = self.command("next", "--slots", "2")
        self.assertEqual([task["id"] for task in batch["ready"]], ["A"])
        self.assertEqual([task["id"] for task in batch["failures"]], ["B"])
        self.finish("A", "cancelled")

    def test_patch_keeps_verified_whitespace_despite_repository_config(self):
        self.git("config", "apply.whitespace", "fix")
        self.git("config", "diff.noprefix", "true")
        self.start([self.task("A", "a"), self.task("B", "b", ["A"])])
        change = b"keep this trailing space \n"
        task, = self.command("next")["ready"]
        (Path(task["worktree"]) / "a").write_bytes(change)
        self.assertEqual(self.finish("A")["status"], "integrated")
        task, = self.command("next")["ready"]
        installed = subprocess.check_output(["git", "-C", task["worktree"], "show", ":a"])
        self.assertEqual(installed, change)

    def test_cleanup_retains_files_hidden_by_index_flags(self):
        self.start([self.task("A", "a")])
        task, = self.command("next")["ready"]
        subprocess.run(["git", "-C", task["worktree"], "update-index", "--assume-unchanged", "a"],
                       check=True)
        edited = Path(task["worktree"]) / "a"
        edited.write_text("hidden edit")
        self.finish("A", "failed")
        retained, = self.command("cleanup")["retained"]
        self.assertIn("index flags", retained["reason"])
        self.assertEqual(edited.read_text(), "hidden edit")
