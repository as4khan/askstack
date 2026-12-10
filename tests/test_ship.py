import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/astack-ship/scripts/ship.py"
SPEC = importlib.util.spec_from_file_location("ship", SCRIPT)
SHIP = importlib.util.module_from_spec(SPEC)
HEAD = "a" * 40


class GitHubTests(unittest.TestCase):
    def client(self, *, required=None, checks=None, threads=None, external=None, change=None, **overrides):
        pr = dict(number=5, headRefOid=HEAD, baseRefOid="c" * 40, baseRefName="main",
                  state="OPEN", isDraft=False, reviewDecision="APPROVED", mergeable="MERGEABLE",
                  mergeStateStatus="CLEAN", autoMergeRequest=None)
        pr.update(overrides)
        success = {"name": "CI", "bucket": "pass", "state": "SUCCESS"}
        required = [success] if required is None else required
        checks = [success] if checks is None else checks
        threads = [[]] if threads is None else threads
        pages = [{"data": {"repository": {"pullRequest": {
            "headRefOid": HEAD,
            "reviewThreads": {"nodes": nodes, "pageInfo": {"hasNextPage": index < len(threads) - 1}},
        }}}} for index, nodes in enumerate(threads)]
        responses = [
            dict(viewerPermission="WRITE", nameWithOwner="org/project", isArchived=False),
            {"login": "fixture"},
            pr, required, checks,
            *([] if external is None else [[{"check_runs": external}]]),
            pages, {**pr, **(change or {})},
        ]
        return patch.object(SHIP, "run", side_effect=responses)

    @classmethod
    def setUpClass(cls):
        if SCRIPT.exists():
            SPEC.loader.exec_module(SHIP)

    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), f"missing shipping helper: {SCRIPT}")

    def test_complete_merge_snapshot(self):
        with self.client() as gh:
            report = SHIP.inspect_pr("org/project", 5, [])
        self.assertTrue(report["ready"])
        self.assertEqual(report["head"], HEAD)
        self.assertEqual(gh.call_args_list[0].args[0][:4], ["gh", "repo", "view", "github.com/org/project"])
        self.assertNotIn("--repo", gh.call_args_list[0].args[0])
        self.assertIn("--required", gh.call_args_list[3].args[0])
        self.assertIn("--paginate", gh.call_args_list[5].args[0])
        for call in gh.call_args_list:
            argv = call.args[0]
            self.assertEqual(argv[0], "gh")
            self.assertNotIn("POST", argv)
            self.assertNotIn("merge", argv)

    def test_missing_failed_skipped_and_pending_checks_block(self):
        for required in ([], [{"name": "CI", "bucket": "pending", "state": "IN_PROGRESS"}],
                         [{"name": "CI", "bucket": "skipping", "state": "SKIPPED"}],
                         [{"name": "CI", "bucket": "fail", "state": "FAILURE"}],
                         [{"name": "CI", "bucket": "pass", "state": "NEUTRAL"}]):
            with self.subTest(required=required), self.client(required=required, checks=required):
                self.assertFalse(SHIP.inspect_pr("org/project", 5, [])["ready"])

    def test_any_failed_check_or_missing_external_review_blocks(self):
        failing = {"name": "lint", "bucket": "fail", "state": "FAILURE"}
        success = {"name": "CI", "bucket": "pass", "state": "SUCCESS"}
        with self.client(checks=[success, failing]):
            self.assertFalse(SHIP.inspect_pr("org/project", 5, [])["ready"])
        external = [(12, "External Review")]
        with self.client(external=[]):
            self.assertFalse(SHIP.inspect_pr("org/project", 5, external)["ready"])
        check = dict(name="External Review", app={"id": 12}, status="completed",
                     conclusion="success", head_sha=HEAD)
        for changes in ({"app": {"id": 13}}, {"head_sha": "b" * 40}, {"conclusion": "neutral"}):
            with self.subTest(changes=changes), self.client(external=[{**check, **changes}]):
                self.assertFalse(SHIP.inspect_pr("org/project", 5, external)["ready"])
        with self.client(external=[check]):
            self.assertTrue(SHIP.inspect_pr("org/project", 5, external)["ready"])

    def test_review_threads_changes_requested_draft_and_stale_snapshot_block(self):
        for overrides in (
            {"threads": [[{"id": "first", "isResolved": True}], [{"id": "second", "isResolved": False}]]},
            {"reviewDecision": "CHANGES_REQUESTED"}, {"reviewDecision": "REVIEW_REQUIRED"},
            {"isDraft": True}, {"mergeStateStatus": "BLOCKED"}, {"autoMergeRequest": {"enabledAt": "now"}},
            {"change": {"headRefOid": "b" * 40}}, {"change": {"baseRefOid": "d" * 40}},
        ):
            with self.subTest(overrides=overrides), self.client(**overrides):
                self.assertFalse(SHIP.inspect_pr("org/project", 5, [])["ready"])

    def test_read_only_or_archived_permission_blocks(self):
        for permission, archived in (("READ", False), ("WRITE", True), (None, False)):
            with patch.object(SHIP, "run", side_effect=[
                {"viewerPermission": permission, "isArchived": archived, "nameWithOwner": "org/project"},
                {"login": "fixture"},
            ]):
                self.assertFalse(SHIP.inspect_pr("org/project", 5, [])["ready"])

    def test_authorization_error_keeps_raw_response_private(self):
        result = subprocess.CompletedProcess([], 1, "", "authentication failed token-example")
        with patch.object(SHIP.subprocess, "run", return_value=result):
            with self.assertRaisesRegex(SHIP.Blocked, "authentication") as caught:
                SHIP.run(["gh", "api", "user"], json_output=True)
        self.assertNotIn("token-example", str(caught.exception))

    def test_failed_check_read_cannot_supply_passing_evidence(self):
        result = subprocess.CompletedProcess(
            [], 1, '[{"name":"CI","bucket":"pass","state":"SUCCESS"}]', "read incomplete")
        with patch.object(SHIP.subprocess, "run", return_value=result):
            with self.assertRaises(SHIP.Blocked):
                SHIP.pr_checks("org/project", 5, required=True)

    def test_missing_cli_and_incomplete_review_data_fail_closed(self):
        with patch.object(SHIP.subprocess, "run", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(SHIP.Blocked, "manual workflow"):
                SHIP.preflight("org/project")
        incomplete = {"data": {"repository": {"pullRequest": {"headRefOid": HEAD, "reviewThreads": {
            "nodes": [], "pageInfo": {"hasNextPage": True},
        }}}}}
        with patch.object(SHIP, "run", return_value=[incomplete]):
            with self.assertRaisesRegex(SHIP.Blocked, "all review threads"):
                SHIP.unresolved_threads("org/project", 5, HEAD)

    def test_issue_dependencies_require_completed_prerequisites(self):
        dependency = dict(number=4, title="Prerequisite", state="closed", state_reason="not_planned",
                          html_url="https://github.com/org/project/issues/4")
        issue = dict(number=5, title="Follow-on", state="OPEN", url="https://github.com/org/project/issues/5",
                     milestone={"title": "3.0"})
        with patch.object(SHIP, "run", side_effect=[issue, [[], [dependency]], issue, [[dependency]]]):
            self.assertEqual(SHIP.inspect_issue("org/project", 5)["unmet_dependencies"],
                             [dependency["html_url"]])
            dependency["state_reason"] = "completed"
            self.assertEqual(SHIP.inspect_issue("org/project", 5)["unmet_dependencies"], [])


class LocalShippingTests(unittest.TestCase):
    def test_drafts_need_no_github_and_include_audit_material(self):
        with tempfile.TemporaryDirectory() as path:
            plan = Path(path) / "intent.json"
            plan.write_text(json.dumps({
                "type": "feat", "scope": "ship", "subject": "prepare release drafts",
                "summary": ["Add read-only GitHub preflight"], "issues": [12],
                "verification": [{"check": "unit tests", "status": "passed", "evidence": "13 passed"},
                                 {"check": "live CI", "status": "blocked", "evidence": "no live PR"}],
                "risks": ["Provider status can change"], "milestone": "3.0", "branch_slug": "github-ci",
            }), encoding="utf-8")
            result = subprocess.check_output([sys.executable, "-B", str(SCRIPT), "draft", str(plan)], text=True)
        draft = json.loads(result)
        self.assertEqual(draft["commit_message"], "feat(ship): prepare release drafts")
        self.assertEqual(draft["branch"], "milestone/3.0-github-ci")
        for item in ("Add read-only GitHub preflight", "13 passed", "Blocked", "Provider status can change", "#12"):
            self.assertIn(item, draft["pr_body"])
        self.assertNotIn("Closes #", draft["pr_body"])

    @unittest.skipUnless(shutil.which("git"), "Git required for isolated repository check")
    def test_local_snapshot_preserves_index_checkout_and_remotes(self):
        with tempfile.TemporaryDirectory() as path:
            repo = Path(path)

            def git(*args):
                return subprocess.check_output(["git", "-C", path, *args], text=True).strip()

            git("init", "-q", "-b", "milestone/3.0-github-ci")
            git("config", "status.showUntrackedFiles", "no")
            (repo / "file.txt").write_text("baseline\n")
            git("add", "file.txt")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "Seed")
            (repo / "file.txt").write_text("candidate\n")
            (repo / "keep.txt").write_text("untracked\n")
            git("add", "file.txt")
            before = (repo / ".git/index").read_bytes()
            result = subprocess.check_output([sys.executable, "-B", str(SCRIPT), "local", path], text=True)
            snapshot = json.loads(result)
            self.assertEqual(snapshot["head"], git("rev-parse", "HEAD"))
            self.assertEqual(snapshot["branch"], "milestone/3.0-github-ci")
            self.assertEqual(snapshot["staged"], ["file.txt"])
            self.assertIn("?? keep.txt", snapshot["status"])
            self.assertEqual((repo / ".git/index").read_bytes(), before)
            self.assertEqual(git("remote"), "")
