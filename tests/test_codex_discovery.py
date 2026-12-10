import json
import os
from pathlib import Path
from queue import Queue
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
import unittest


ROOT = Path(__file__).resolve().parents[1]
CODEX = shutil.which("codex")
POWERSHELL = shutil.which("pwsh") or shutil.which("powershell")
GIT = shutil.which("git")


def list_skills(profile, codex_home, projects, extra_root=None):
    app_data = profile / "AppData"
    for place in (app_data / "Roaming", app_data / "Local", app_data / "Temp"):
        place.mkdir(parents=True, exist_ok=True)
    # Start a local app server without inherited credentials or a real Codex profile.
    env = {key: value for key, value in os.environ.items()
           if key.upper() in {"PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "PATHEXT", "COMSPEC"}}
    env.update({
        "HOME": str(profile), "USERPROFILE": str(profile), "CODEX_HOME": str(codex_home),
        "APPDATA": str(app_data / "Roaming"), "LOCALAPPDATA": str(app_data / "Local"),
        "TMP": str(app_data / "Temp"), "TEMP": str(app_data / "Temp"),
    })
    if profile.drive:
        env.update(HOMEDRIVE=profile.drive, HOMEPATH=str(profile)[len(profile.drive):])
    with subprocess.Popen([CODEX, "app-server"], cwd=projects[0], env=env, text=True,
                          encoding="utf-8", stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as process:
        messages = Queue()

        def receive():
            try:
                for line in process.stdout:
                    messages.put(json.loads(line))
            finally:
                messages.put(None)

        reader = Thread(target=receive, daemon=True)
        reader.start()

        def send(method, params=None, request_id=None):
            message = {"method": method}
            if params is not None:
                message["params"] = params
            if request_id is not None:
                message["id"] = request_id
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()
            if request_id is not None:
                while (response := messages.get(timeout=10)) is not None:
                    if response.get("id") == request_id:
                        if "error" in response:
                            raise RuntimeError(response["error"])
                        return response["result"]
                raise RuntimeError("Codex closed the app-server connection")

        try:
            send("initialize", {"clientInfo": {"name": "askstack_tests", "version": "0.1.0"},
                                "capabilities": {"experimentalApi": True}}, 0)
            send("initialized")
            query = {"cwds": [str(path) for path in projects], "forceReload": True}
            if extra_root is not None:
                send("skills/extraRoots/set", {"extraRoots": [str(extra_root)]}, 2)
            return send("skills/list", query, 1)["data"]
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=4)
            reader.join(timeout=4)


@unittest.skipUnless(os.environ.get("ASKSTACK_TEST_CODEX") == "1" and CODEX and POWERSHELL and GIT,
                     "Set ASKSTACK_TEST_CODEX=1 with Codex, PowerShell, and Git available")
class CodexDiscoveryTests(unittest.TestCase):
    def test_installed_skills_are_discoverable_from_two_unrelated_projects(self):
        with tempfile.TemporaryDirectory(prefix="askstack-codex-") as temporary:
            root = Path(temporary)
            expected = {path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md")}
            for legacy in (False, True):
                with self.subTest(location="compatibility" if legacy else "standard"):
                    profile = root / ("compatibility" if legacy else "standard")
                    codex_home = profile / ".codex"
                    projects = [profile / name for name in ("project-one", "project-two")]
                    for project in projects:
                        project.mkdir(parents=True)
                        (project / "README.md").write_text(f"# {project.name}\n", encoding="utf-8")
                        (project / "AGENTS.md").write_bytes(b"# Project-owned instructions\r\n")
                        subprocess.run([GIT, "init", "-q", str(project)], check=True, cwd=root,
                                       capture_output=True, timeout=10)
                    codex_home.mkdir()
                    options = ["-UserHome", str(profile), "-Apply"]
                    if legacy:
                        options += ["-CodexHome", str(codex_home)]
                    for operation in ("install", "uninstall"):
                        result = subprocess.run(
                            [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                             "-File", str(ROOT / f"{operation}.ps1"), *options],
                            cwd=projects[0], capture_output=True, text=True, timeout=20,
                        )
                        self.assertEqual(result.returncode, 0, result.stderr)
                        skills = (codex_home if legacy else profile / ".agents") / "skills"
                        listings = list_skills(profile, codex_home, projects, None if legacy else skills)
                        self.assertEqual(len(listings), 2)
                        for listing in listings:
                            self.assertEqual(listing["errors"], [])
                            discovered = [skill for skill in listing["skills"] if skill["name"].startswith("astack-")]
                            self.assertEqual({skill["name"] for skill in discovered},
                                             expected if operation == "install" else set())
                            for skill in discovered:
                                self.assertEqual(skill["scope"], "user")
                                self.assertEqual(Path(skill["path"]).resolve(),
                                                 skills / "askstack" / skill["name"] / "SKILL.md")
                        if operation == "install":
                            for project in projects:
                                runner = skills / "askstack/astack-mode/scripts/route.py"
                                result = subprocess.run(
                                    [sys.executable, "-B", str(runner), "--", "Fix a typo in the heading"],
                                    cwd=project, capture_output=True, text=True, timeout=10,
                                )
                                self.assertEqual(result.returncode, 0, result.stderr)
                                self.assertEqual(json.loads(result.stdout)["primary"], "astack-build")
                                initializer = skills / "askstack/astack-init/scripts/init.py"
                                preview = subprocess.run(
                                    [sys.executable, "-B", str(initializer), "--dry-run"],
                                    cwd=project, capture_output=True, text=True, timeout=10,
                                )
                                self.assertEqual(preview.returncode, 0, preview.stderr)
                                self.assertIn("would create: GLOSSARY.md", preview.stdout)
                        for project in projects:
                            self.assertEqual({path.name for path in project.iterdir()},
                                             {".git", "AGENTS.md", "README.md"})
                            self.assertEqual((project / "AGENTS.md").read_bytes(),
                                             b"# Project-owned instructions\r\n")
