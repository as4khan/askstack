import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/astack-mode/scripts/agent_work.py"


class AgentWorkTests(unittest.TestCase):
    def setUp(self):
        self.api = runpy.run_path(str(SCRIPT))
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.brief = dict(id="build-1", skill="astack-build", goal="Implement AC-01",
                          inputs=["spec.md#AC-01"], write_paths=["src/main.py"],
                          candidate="baseline-1")

    def test_roles_match_native_profiles(self):
        roles = self.api["ROLE_BY_SKILL"]
        self.assertEqual(len(set(roles.values())), 6)
        for role in set(roles.values()):
            path = ROOT / "agents/codex" / f"{role}.toml"
            profile = tomllib.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(profile["name"], role)
            self.assertTrue(profile["description"] and profile["developer_instructions"])
            self.assertNotIn("sandbox_mode", profile)
        self.assertEqual(roles["astack-verify"], "astack-tester")
        self.assertEqual(roles["astack-review"], "astack-reviewer")
        self.assertEqual(roles["references/investigation.md"], "astack-researcher")

    def test_batches_respect_remaining_capacity_and_fall_back_sequentially(self):
        other = dict(self.brief, id="test-1", skill="astack-verify", write_paths=[])
        batches = self.api["delegation_batches"]
        for slots, sizes in [(0, [1, 1]), (1, [1, 1]), (2, [2])]:
            with self.subTest(slots=slots):
                groups = batches([self.brief, other], self.root, slots)
                self.assertEqual([len(group) for group in groups], sizes)

    def test_rejects_overlap_escapes_and_writes_from_read_only_roles(self):
        batches = self.api["delegation_batches"]
        with self.assertRaisesRegex(ValueError, "overlap"):
            batches([self.brief, dict(self.brief, id="build-2", write_paths=["SRC/main.py"])],
                    self.root, 2)
        with self.assertRaisesRegex(ValueError, "project-relative"):
            batches([dict(self.brief, write_paths=["../outside"])], self.root, 1)
        with self.assertRaisesRegex(ValueError, "read-only"):
            batches([dict(self.brief, skill="astack-review")], self.root, 1)

    def test_result_must_match_candidate_scope_and_report_actual_checks(self):
        result = dict(id="build-1", candidate="candidate-2", status="complete", summary="Implemented",
                      changed_files=["src/main.py"], checks=[dict(status="passed", command="python -m unittest",
                      evidence="exit 0, 1 test ran")], blockers=[])
        validate = self.api["validate_result"]
        validate(self.brief, result, self.root, "candidate-2")
        for change, message in [
            (dict(candidate="stale"), "candidate"),
            (dict(changed_files=["src/other.py"]), "outside"),
            (dict(checks=[dict(status="passed", command="test", evidence="")]), "evidence"),
            (dict(status="blocked"), "blocker"),
        ]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message):
                validate(self.brief, dict(result, **change), self.root, "candidate-2")

    def test_cli_emits_structured_sequential_delegation(self):
        path = self.root / "briefs.json"
        path.write_text(json.dumps([self.brief]), encoding="utf-16")
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "plan", str(path), "--slots", "0"],
                                cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["mode"], "sequential")
        self.assertEqual(output["batches"][0][0]["role"], "astack-developer")

    def test_independent_verification_cannot_accept_a_different_candidate(self):
        brief = dict(self.brief, id="verify-1", skill="astack-verify", write_paths=[])
        report = dict(id="verify-1", candidate="newer", status="complete", summary="Verified",
                      changed_files=[], checks=[], blockers=[])
        with self.assertRaisesRegex(ValueError, "candidate"):
            self.api["validate_result"](brief, report, self.root, "newer")

    def test_coordinator_has_a_read_only_brief_without_reentering_mode(self):
        brief = dict(self.brief, skill="references/delegation.md", write_paths=[])
        groups = self.api["delegation_batches"]([brief], self.root, 1)
        self.assertEqual(groups[0][0]["role"], "astack-orchestrator")
        report = dict(id=brief["id"], candidate=brief["candidate"], status="complete",
                      summary="Proposed a ready batch", changed_files=[], checks=[], blockers=[])
        self.api["validate_result"](brief, report, self.root, brief["candidate"])

    def test_architect_grants_are_documentation_and_paths_cannot_descend_through_files(self):
        batches = self.api["delegation_batches"]
        architect = dict(self.brief, skill="astack-architect")
        with self.assertRaisesRegex(ValueError, "Markdown"):
            batches([architect], self.root, 1)
        batches([dict(architect, write_paths=["docs/adr.md"])], self.root, 1)
        (self.root / "README.md").touch()
        with self.assertRaisesRegex(ValueError, "project-relative"):
            batches([dict(self.brief, write_paths=["README.md/child.py"])], self.root, 1)
