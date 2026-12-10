import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/astack-init/scripts/init.py"
DEFAULT_FILES = ("AGENTS.md", "GLOSSARY.md", "docs/adr/README.md")


class InitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def run_init(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root), *args],
            capture_output=True, text=True, cwd=self.root.parent,
        )

    def test_fresh_project_can_be_previewed_then_initialized(self):
        (self.root / "pyproject.toml").write_text("test project\n")
        preview = self.run_init("--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn("pyproject.toml", preview.stdout)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["pyproject.toml"])
        result = self.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        for file in DEFAULT_FILES:
            self.assertTrue((self.root / file).is_file(), file)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("(GLOSSARY.md)", agents)
        self.assertIn("(docs/adr/README.md)", agents)

    def test_preserves_custom_configuration_and_documentation(self):
        originals = {
            "AGENTS.md": b"# Custom instructions\r\n",
            "docs/GLOSSARY.md": b"# Existing terms\r\n",
            "docs/decisions/001-existing.md": b"# Existing decision\r\n",
            ".codex/config.toml": b"# Existing config\r\n",
            "package.json": b'{"scripts":{}}\r\n',
        }
        for file, data in originals.items():
            path = self.root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        result = self.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        actual = {p.relative_to(self.root).as_posix(): p.read_bytes()
                  for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(actual, originals)
        self.assertIn("docs/decisions", result.stdout)

    def test_retry_creates_only_missing_files(self):
        first = self.run_init()
        self.assertEqual(first.returncode, 0, first.stderr)
        glossary = self.root / "GLOSSARY.md"
        glossary.write_bytes(b"Custom glossary")
        (self.root / "docs/adr/README.md").unlink()
        second = self.run_init()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(glossary.read_bytes(), b"Custom glossary")
        self.assertIn("created: docs/adr/README.md", second.stdout)
        third = self.run_init()
        self.assertEqual(third.returncode, 0, third.stderr)
        self.assertNotIn("created:", third.stdout)

    def test_keeps_configured_alternate_instructions_active(self):
        config = self.root / ".codex/config.toml"
        config.parent.mkdir()
        settings = b'project_doc_fallback_filenames = ["MISSING.md", "TEAM GUIDE.md"]\r\n'
        config.write_bytes(settings)
        guide = self.root / "TEAM GUIDE.md"
        guide.write_bytes(b"Project instructions\r\n")
        result = self.run_init()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("kept: TEAM GUIDE.md", result.stdout)
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertEqual(config.read_bytes(), settings)
        self.assertEqual(guide.read_bytes(), b"Project instructions\r\n")
        self.assertTrue((self.root / "GLOSSARY.md").is_file())

    def test_can_keep_an_existing_instruction_file_selected_by_the_user(self):
        (self.root / "docs").mkdir()
        guide = self.root / "docs/Team Guide.md"
        guide.write_bytes(b"Project instructions\r\n")
        result = self.run_init("--keep-instructions", "docs/Team Guide.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("kept: docs/Team Guide.md", result.stdout)
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertEqual(guide.read_bytes(), b"Project instructions\r\n")
        self.assertTrue((self.root / "docs/adr/README.md").is_file())

    def test_uses_nearest_git_root_and_keeps_override(self):
        (self.root / ".git").write_text("gitdir: elsewhere\n")
        (self.root / "AGENTS.override.md").write_text("# Local rules\n")
        nested = self.root / "src" / "nested"
        nested.mkdir(parents=True)
        result = subprocess.run(
            [sys.executable, str(SCRIPT)], cwd=nested, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("AGENTS.override.md", result.stdout)
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertFalse((nested / "GLOSSARY.md").exists())
        self.assertTrue((self.root / "GLOSSARY.md").is_file())

    def test_reports_blocked_path_before_creating_files(self):
        (self.root / "docs").write_bytes(b"Keep me")
        result = self.run_init()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("docs", result.stderr)
        self.assertEqual(list(self.root.iterdir()), [self.root / "docs"])

    def test_rejects_linked_document_directory_outside_project(self):
        with tempfile.TemporaryDirectory() as external:
            try:
                os.symlink(external, self.root / "docs", target_is_directory=True)
            except (NotImplementedError, OSError):
                if os.name != "nt":
                    self.skipTest("Directory symlinks are unavailable")
                from _winapi import CreateJunction

                try:
                    CreateJunction(external, str(self.root / "docs"))
                except OSError:
                    self.skipTest("Directory links are unavailable")
            result = self.run_init()
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(list(Path(external).iterdir()), [])
            self.assertFalse((self.root / "AGENTS.md").exists())

    def test_skill_bundle_runs_after_copy_without_repository(self):
        copied_skill = self.root / "astack-init"
        shutil.copytree(SCRIPT.parents[1], copied_skill)
        project = self.root / "separate project \u8a9e"
        project.mkdir()
        result = subprocess.run(
            [sys.executable, str(copied_skill / "scripts/init.py"), str(project)],
            capture_output=True, text=True, cwd=self.root,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(all((project / file).is_file() for file in DEFAULT_FILES))
