import importlib.util
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
POWERSHELL = shutil.which("pwsh") or shutil.which("powershell")


@unittest.skipUnless(POWERSHELL, "PowerShell is required for installer entry-point tests")
class GlobalInstallationTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="askstack-install-")
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.user_home = self.root / "isolated user"
        self.user_home.mkdir()
        self.bundle = self.user_home / ".agents/skills/askstack"
        self.source = self.root / "source"
        self.source.mkdir()
        for name in ("install.ps1", "update.ps1", "uninstall.ps1", "VERSION"):
            shutil.copy2(ROOT / name, self.source / name)
        shutil.copytree(ROOT / "scripts", self.source / "scripts")
        shutil.copytree(ROOT / "skills", self.source / "skills")

    def invoke(self, action, *options, expected=0):
        result = subprocess.run(
            [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
             "-File", str(self.source / f"{action}.ps1"), "-UserHome", str(self.user_home) + os.sep,
             *options],
            cwd=self.root, capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def test_dry_run_and_idempotent_install_and_removal_preserve_other_files(self):
        other = self.bundle.parent / "another-skill/SKILL.md"
        settings = self.user_home / ".codex/config.toml"
        instructions = self.user_home / ".codex/AGENTS.md"
        originals = {other: "---\nname: another-skill\ndescription: Keep me.\n---\n".encode("utf-16"),
                     settings: b"# Preserve settings\r\n", instructions: b"# Preserve instructions\r\n"}
        for file, content in originals.items():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(content)
        self.invoke("install", "-DryRun")
        self.assertFalse(self.bundle.exists())
        self.assertFalse((self.user_home / ".agents/.askstack").exists())
        self.invoke("install", "-Apply")
        manifest = self.bundle / ".askstack-manifest.json"
        initial = manifest.read_bytes()
        self.assertEqual(json.loads(initial)["version"], (ROOT / "VERSION").read_text().strip())
        self.invoke("install", "-Apply")
        self.assertEqual(manifest.read_bytes(), initial)
        self.invoke("uninstall", "-DryRun")
        self.assertTrue(self.bundle.is_dir())
        self.invoke("uninstall", "-Apply")
        self.invoke("uninstall", "-Apply")
        self.assertFalse(self.bundle.exists())
        for file, content in originals.items():
            self.assertEqual(file.read_bytes(), content)

    def test_update_and_rollback_restore_the_previous_bytes(self):
        self.invoke("install", "-Apply")
        installed = self.bundle / "astack-mode/SKILL.md"
        original = installed.read_bytes()
        (self.source / "VERSION").write_text("0.2.0\n")
        with (self.source / "skills/astack-mode/SKILL.md").open("ab") as stream:
            stream.write(b"\nA new version.\n")
        self.invoke("update", "-Apply")
        self.assertNotEqual(installed.read_bytes(), original)
        self.invoke("update", "-Apply")
        self.invoke("update", "-Rollback", "-Apply")
        self.invoke("update", "-Rollback", "-Apply")
        self.assertEqual(installed.read_bytes(), original)

    def test_duplicate_declared_name_and_unowned_bundle_are_conflicts(self):
        duplicate = self.bundle.parent / "different-folder/SKILL.md"
        duplicate.parent.mkdir(parents=True)
        duplicate.write_text('---\nname : "astack-mode"\ndescription: Existing skill.\n---\n')
        self.assertIn("astack-mode", self.invoke("install", "-Apply", expected=1).stderr)
        self.assertFalse(self.bundle.exists())
        duplicate.unlink()
        self.bundle.mkdir()
        existing = self.bundle / "keep.txt"
        existing.write_text("unowned")
        self.invoke("install", "-Apply", expected=1)
        self.invoke("uninstall", "-Apply", expected=1)
        self.assertEqual(existing.read_text(), "unowned")

    def test_local_edits_are_preserved_on_update_and_removal(self):
        self.invoke("install", "-Apply")
        installed = self.bundle / "astack-mode/SKILL.md"
        with installed.open("ab") as stream:
            stream.write(b"\nLocal edits.\n")
        self.invoke("update", "-Apply", expected=1)
        self.invoke("uninstall", "-Apply", expected=1)
        self.assertIn(b"Local edits.", installed.read_bytes())

    def test_compatibility_location_is_explicit_and_does_not_edit_configuration(self):
        codex = self.user_home / "custom codex"
        codex.mkdir()
        config = codex / "config.toml"
        config.write_bytes(b"# keep custom config\r\n")
        self.invoke("install", "-CodexHome", str(codex) + os.sep, "-Apply")
        self.assertTrue((codex / "skills/askstack/astack-mode/SKILL.md").is_file())
        self.assertFalse(self.bundle.exists())
        self.invoke("uninstall", "-CodexHome", str(codex), "-Apply")
        self.assertEqual(config.read_bytes(), b"# keep custom config\r\n")

    def test_standalone_alternate_profile_does_not_lock_the_active_home(self):
        held_lock = self.user_home / ".askstack-install-lock"
        held_lock.mkdir()
        active_profile = self.user_home / ".codex"
        existing_skill = active_profile / "skills/other-skill/SKILL.md"
        existing_skill.parent.mkdir(parents=True)
        existing_skill.write_bytes(b"# Existing skill\r\n")
        (active_profile / "config.toml").write_bytes(b"# Existing settings\r\n")
        (active_profile / "AGENTS.md").write_bytes(b"# Existing instructions\r\n")

        def snapshot():
            return {path.relative_to(self.user_home): None if path.is_dir() else path.read_bytes()
                    for path in self.user_home.rglob("*")}

        before = snapshot()
        alternate = self.root / "isolated alternate"
        alternate.mkdir()
        shell_home = self.root / "shell home"
        shell_home.mkdir()
        # PowerShell can create its own cache and module directories before running any script.
        env = dict(os.environ, HOME=str(shell_home), USERPROFILE=str(shell_home),
                   APPDATA=str(shell_home / "AppData/Roaming"), LOCALAPPDATA=str(shell_home / "AppData/Local"),
                   XDG_CACHE_HOME=str(shell_home / "cache"), XDG_CONFIG_HOME=str(shell_home / "config"),
                   XDG_DATA_HOME=str(shell_home / "data"), CODEX_HOME=str(active_profile))
        launcher = self.root / "install-after-startup.ps1"
        launcher.write_text(
            "param($ActiveHome, $Installer, $Alternate)\n"
            "# Give the installer the active home only after the shell has initialized.\n"
            "$env:HOME = $ActiveHome\n"
            "$env:USERPROFILE = $ActiveHome\n"
            "& $Installer -CodexHome $Alternate -Apply\n"
            "exit $LASTEXITCODE\n",
            encoding="ascii",
        )
        result = subprocess.run(
            [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
             "-File", str(launcher), str(self.user_home), str(self.source / "install.ps1"), str(alternate)],
            cwd=self.root, env=env, capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((alternate / "skills/askstack/astack-mode/SKILL.md").is_file())
        self.assertEqual(snapshot(), before)

    @unittest.skipUnless(os.name == "nt", "Windows junction behavior")
    def test_compatibility_path_cannot_redirect_writes_through_a_junction(self):
        from _winapi import CreateJunction

        external = self.root / "outside the selected user"
        external.mkdir()
        junction = self.user_home / "redirected-codex"
        CreateJunction(str(external), str(junction))
        result = self.invoke("install", "-CodexHome", str(junction), "-Apply", expected=1)
        self.assertIn("real directory", result.stderr)
        self.assertEqual(list(external.iterdir()), [])

    @unittest.skipUnless(os.name == "nt", "Windows read-only file behavior")
    def test_retiring_a_read_only_snapshot_does_not_block_uninstall(self):
        self.invoke("install", "-Apply")
        (self.bundle / "astack-mode/SKILL.md").chmod(stat.S_IREAD)
        self.invoke("uninstall", "-Apply")
        self.invoke("install", "-Apply")
        self.invoke("uninstall", "-Apply")
        self.assertFalse(self.bundle.exists())
        self.assertFalse((self.user_home / ".agents/.askstack/transaction").exists())


class TransactionTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("askstack_install", ROOT / "scripts/manage_install.py")
        self.manager = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.manager)

    def test_failed_publish_restores_the_previous_live_and_backup_directories(self):
        with tempfile.TemporaryDirectory(prefix="askstack-rollback-") as temp:
            root = Path(temp)
            live, backup, staged, retired = (root / folder for folder in ("live", "backup", "staged", "retired"))
            for folder in (live, backup, staged):
                folder.mkdir()
                (folder / "version").write_text(folder.name)
            rename = Path.rename

            def fail_publish(path, target):
                if path == staged:
                    raise OSError("simulated publish failure")
                return rename(path, target)

            with patch.object(Path, "rename", fail_publish), self.assertRaisesRegex(OSError, "publish failure"):
                self.manager.apply_moves([(backup, retired), (live, backup), (staged, live)])
            self.assertEqual((live / "version").read_text(), "live")
            self.assertEqual((backup / "version").read_text(), "backup")
            self.assertFalse(retired.exists())

    def test_edits_observed_after_retirement_are_restored_instead_of_discarded(self):
        with tempfile.TemporaryDirectory(prefix="askstack-rollback-") as temp:
            root = Path(temp)
            live, retired = root / "live", root / "retired"
            live.mkdir()
            (live / "version").write_bytes(b"original")
            (live / self.manager.MANIFEST).write_text(json.dumps({
                "owner": "askstack", "schema": 1, "version": "0.1.0",
                "entries": {"version": hashlib.sha256(b"original").hexdigest()},
            }))
            rename = Path.rename

            def edit_on_retirement(path, target):
                result = rename(path, target)
                if target == retired:
                    (retired / "version").write_bytes(b"local edit")
                return result

            with patch.object(Path, "rename", edit_on_retirement):
                with self.assertRaisesRegex(ValueError, "local edits"):
                    self.manager.apply_moves([(live, retired)], verify=True)
            self.assertEqual((live / "version").read_bytes(), b"local edit")
            self.assertFalse(retired.exists())

    def test_a_user_lock_excludes_a_second_operation(self):
        with tempfile.TemporaryDirectory(prefix="askstack-lock-") as temp:
            home = Path(temp)
            with self.manager.lock_user(home), self.assertRaises(FileExistsError):
                with self.manager.lock_user(home):
                    self.fail("Two operations acquired the same user lock")
            self.assertFalse((home / ".askstack-install-lock").exists())
