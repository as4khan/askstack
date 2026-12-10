import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/validate_skills.py"
DESCRIPTION = "Initialize project notes. Use when setting up a project for AskStack."


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "skills"
        self.root.mkdir()

    def run_validator(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root)],
            capture_output=True, text=True,
        )

    def write_skill(self, folder="astack-test", name="astack-test",
                    description=DESCRIPTION, body="# Instructions\n"):
        skill = self.root / folder
        skill.mkdir(exist_ok=True)
        (skill / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {description}\n---\n\n{body}",
            encoding="utf-8",
        )
        return skill

    def test_validates_local_links_without_fetching_external_links(self):
        skill = self.write_skill(body=(
            "[notes]: <references/my notes.md>\n\n"
            "[notes][notes] [also](references/my%20notes.md#title) "
            "[external](https://example.invalid/missing)\n\n"
            "```md\n[example](missing.md)\n```\n"
            "`[another example](missing.md)`\n"
        ))
        (skill / "references").mkdir()
        (skill / "references/my notes.md").write_text("# Title\n")
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1 skill", result.stdout)

    def test_reports_invalid_names_and_missing_skill_files(self):
        self.write_skill(folder="astack-test", name="astack--wrong")
        self.write_skill(folder="astack-second", name="astack-other")
        (self.root / "astack-empty").mkdir()
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        for text in ("astack--wrong", "match", "astack-empty", "SKILL.md"):
            self.assertIn(text, result.stderr)

    def test_rejects_unprefixed_name(self):
        self.write_skill(folder="valid-but-unprefixed", name="valid-but-unprefixed")
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("astack-", result.stderr)

    def test_rejects_missing_duplicate_empty_oversized_and_non_string_metadata(self):
        for raw in ("", "name: astack-test\n", "name: astack-test\ndescription:",
                    "name: astack-test\ndescription: true",
                    "name: astack-test\ndescription: " + "A" * 1025,
                    f"name: astack-test\ndescription: {DESCRIPTION}\nname: duplicate",
                    f"name: astack-test\ndescription: {DESCRIPTION}\nunknown: value"):
            with self.subTest(raw=raw[:80]):
                skill = self.write_skill()
                (skill / "SKILL.md").write_text(f"---\n{raw}\n---\nBody\n")
                result = self.run_validator()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("SKILL.md", result.stderr)

    def test_rejects_missing_escaping_and_undefined_references(self):
        self.write_skill(body=(
            "[missing](scripts/no.py)\n"
            "[escape](../outside.md)\n"
            "[undefined][missing-id]\n"
            "[missing definition target]: absent.md\n"
        ))
        (self.root / "outside.md").write_text("exists outside the skill")
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        for link in ("scripts/no.py", "../outside.md", "missing-id", "absent.md"):
            self.assertIn(link, result.stderr)

    def test_checks_inline_links_with_titles_spacing_and_nested_labels(self):
        self.write_skill(body=(
            "[script](with-title.py 'Run')\n"
            "[script [Python]](nested-label.py)\n"
            "[script]( spaced.py)\n"
        ))
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        for link in ("with-title.py", "nested-label.py", "spaced.py"):
            self.assertIn(link, result.stderr)

    def test_ignores_common_code_fences_and_accepts_parenthesized_paths(self):
        skill = self.write_skill(body=(
            "[script](build(v2).md)\n"
            "```md\n[example](missing.md)\n````\n"
            "~~~md\n[example](also-missing.md)\n"
        ))
        (skill / "build(v2).md").write_text("# Build\n")
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_wrong_case_on_case_insensitive_filesystems(self):
        skill = self.write_skill(body="[script](scripts/INIT.py)\n")
        (skill / "scripts").mkdir()
        (skill / "scripts/init.py").write_text("# Script\n")
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("scripts/INIT.py", result.stderr)

    def test_rejects_a_link_to_a_dangling_filesystem_entry(self):
        skill = self.write_skill(body="[notes](linked-notes)\n")
        target = skill / "notes"
        target.mkdir()
        link = skill / "linked-notes"
        if os.name == "nt":
            from _winapi import CreateJunction

            CreateJunction(str(target), str(link))
        else:
            link.symlink_to(target, target_is_directory=True)
        target.rmdir()
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("linked-notes", result.stderr)

    def test_unpaired_backticks_in_separate_paragraphs_do_not_hide_links(self):
        self.write_skill(body="Literal `.\n\n[missing](absent.md)\n\nLiteral `.\n")
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("absent.md", result.stderr)

    def test_rejects_an_empty_catalog(self):
        result = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No skill", result.stderr)
