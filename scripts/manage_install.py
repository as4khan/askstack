"""Install and manage AskStack's user-level Codex bundle."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys


SOURCE = Path(__file__).resolve().parents[1]
MANIFEST = ".askstack-manifest.json"
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
SKILL_NAME = re.compile(r"^(?:name|'name'|\"name\")[ \t]*:[ \t]*(.*)")


class RecoveryRequired(RuntimeError):
    pass


def entry_stat(path):
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def check_directory(path):
    for directory in (*reversed(path.parents), path):
        info = entry_stat(directory)
        if info is not None and (linked(info) or not stat.S_ISDIR(info.st_mode)):
            raise ValueError(f"Expected a real directory at {directory}")


def inventory(root, *, source=False):
    entries = {}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            relative = path.relative_to(root).as_posix()
            if source and (path.name == "__pycache__" or path.suffix == ".pyc"):
                continue
            info = path.lstat()
            if linked(info):
                raise ValueError(f"Linked files and directories are unsupported in a managed bundle: {path}")
            if stat.S_ISDIR(info.st_mode):
                entries[relative] = None
                pending.append(path)
            elif stat.S_ISREG(info.st_mode):
                if not source and info.st_nlink > 1:
                    raise ValueError(f"Hard-linked file in managed bundle: {path}")
                if relative != MANIFEST:
                    entries[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
            else:
                raise ValueError(f"Expected a regular file at {path}")
    return entries


def owned_bundle(path):
    check_directory(path)
    if not path.is_dir():
        return None
    manifest = path / MANIFEST
    info = entry_stat(manifest)
    if info is None or linked(info) or not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Naming conflict: {path} has no AskStack ownership manifest")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("owner") != "askstack" or data.get("schema") != 1:
        raise ValueError(f"Unrecognized ownership manifest at {manifest}")
    if (not isinstance(data.get("version"), str) or not VERSION.fullmatch(data["version"])
            or data.get("entries") != inventory(path)):
        raise ValueError(f"Managed bundle differs from its manifest; preserve local edits at {path}")
    return data


def source_bundle():
    version = (SOURCE / "VERSION").read_text(encoding="utf-8").strip()
    if not VERSION.fullmatch(version):
        raise ValueError("VERSION must contain MAJOR.MINOR.PATCH")
    root = SOURCE / "skills"
    check_directory(root)
    entries = inventory(root, source=True)
    check = subprocess.run(
        [sys.executable, "-B", str(SOURCE / "scripts/validate_skills.py"), str(root)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if check.returncode:
        raise ValueError(f"Source skill validation failed:\n{check.stderr.strip()}")
    return {"owner": "askstack", "schema": 1, "version": version, "entries": entries}


def declared_name(skill):
    content = skill.read_bytes()
    encoding = "utf-16" if content.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    lines = content.decode(encoding, errors="replace").splitlines()
    if lines and lines[0] == "---" and "---" in lines[1:]:
        fields = lines[1:lines.index("---", 1)]
        for index, line in enumerate(fields):
            match = SKILL_NAME.match(line)
            if match:
                value = re.split(r"[ \t]+#", match[1], maxsplit=1)[0].strip()
                if re.fullmatch(r"[|>][+-]?", value) and index + 1 < len(fields):
                    value = fields[index + 1].strip()
                return value.strip("'\"").casefold()
    return ""


def check_conflicts(roots, live, manifest):
    names = {path.split("/")[0].casefold() for path in manifest["entries"]
             if path.count("/") == 1 and path.endswith("/SKILL.md")}
    seen = {live.resolve()}
    pending = [root for root in roots if root.is_dir()]
    while pending:
        folder = pending.pop()
        resolved = folder.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        skill = folder / "SKILL.md"
        if folder not in roots and folder.name.casefold() in names:
            raise ValueError(f"Skill naming conflict at {folder}")
        if skill.is_file():
            name = declared_name(skill)
            if name in names:
                raise ValueError(f"Skill naming conflict for {name} at {skill}")
        else:
            pending.extend(path for path in folder.iterdir()
                           if path.is_dir() and not path.name.startswith("."))


def stage_bundle(destination, manifest):
    destination.mkdir()
    # Walk the validated inventory so source caches and repository files stay out.
    for relative, digest in sorted(manifest["entries"].items()):
        output = destination / relative
        if digest is None:
            output.mkdir()
        else:
            shutil.copy2(SOURCE / "skills" / relative, output)
    (destination / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                        encoding="utf-8")
    owned_bundle(destination)


def apply_moves(moves, verify=False):
    completed = []
    try:
        for source, destination in moves:
            if entry_stat(destination) is not None:
                raise FileExistsError(f"Destination appeared during installation: {destination}")
            source.rename(destination)
            completed.append((source, destination))
        if verify:
            # Recheck retired snapshots before deleting any of them.
            for source, destination in moves:
                try:
                    if owned_bundle(destination) is None:
                        raise ValueError("bundle disappeared during installation")
                except ValueError as error:
                    raise ValueError(f"Ownership verification failed for {source}: {error}") from error
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt):
        # Each completed rename is reversible in reverse order.
        try:
            for source, destination in reversed(completed):
                if entry_stat(source) is not None:
                    raise FileExistsError(f"Cannot restore over {source}")
                destination.rename(source)
        except (OSError, KeyboardInterrupt) as error:
            raise RecoveryRequired(f"Could not restore the prior bundle: {error}") from error
        raise


def plan(action, live, previous, roots):
    current = owned_bundle(live)
    if action == "uninstall" and current is None:
        return None, "Already uninstalled"
    if action == "update" and current is None:
        raise ValueError("AskStack is not installed here; use install.ps1")
    backup = owned_bundle(previous)
    if action == "rollback" and backup is None:
        return None, "No previous snapshot to restore"
    if action == "uninstall":
        return current, f"Remove AskStack {current['version']} and retain a rollback snapshot"
    desired = backup if action == "rollback" else source_bundle()
    check_conflicts(roots, live, desired)
    if action != "rollback" and current == desired:
        return None, f"AskStack {current['version']} is already installed"
    if action == "install" and current is not None:
        raise ValueError("A different AskStack bundle is installed; use update.ps1")
    return desired, f"{action.capitalize()} AskStack {desired['version']}"


@contextmanager
def lock_user(home):
    # The same lock covers the standard and compatibility roots for this user.
    lock = home / ".askstack-install-lock"
    lock.mkdir()
    try:
        yield
    finally:
        lock.rmdir()


def clear_transaction(work, state):
    check_directory(work)
    if work.resolve().parent != state.resolve():
        raise ValueError(f"Transaction escaped the installer state directory: {work}")

    def retry_read_only(operation, name, failure):
        path = Path(name)
        info = path.lstat()
        if (os.name == "nt" and isinstance(failure[1], PermissionError)
                and path.resolve().is_relative_to(work.resolve()) and not linked(info)
                and info.st_file_attributes & stat.FILE_ATTRIBUTE_READONLY):
            path.chmod(stat.S_IWRITE)
            operation(name)
        else:
            raise failure[1]

    shutil.rmtree(work, onerror=retry_read_only)


def publish(action, live, previous, roots, work):
    desired, message = plan(action, live, previous, roots)
    if desired is None:
        return message
    if action in {"install", "update"}:
        stage_bundle(work / "staged", desired)
    live.parent.mkdir(parents=True, exist_ok=True)
    moves = []
    if action == "rollback":
        if live.exists():
            moves.append((live, work / "retired"))
        moves.append((previous, live))
    else:
        if live.exists():
            if previous.exists():
                moves.append((previous, work / "retired"))
            moves.append((live, previous))
        if action in {"install", "update"}:
            moves.append((work / "staged", live))
    apply_moves(moves, verify=True)
    return message


def manage(action, root, roots, home, apply):
    live = root / "askstack"
    state = root.parent / ".askstack"
    work = state / "transaction"
    previous = state / "previous"
    check_directory(root)
    check_directory(state)
    if entry_stat(work) is not None:
        raise RecoveryRequired(f"Active or interrupted transaction at {work}; inspect before retrying")
    desired, message = plan(action, live, previous, roots)
    if not apply or desired is None:
        print(f"{'Dry run: ' if not apply else ''}{message}: {live}")
        return

    with lock_user(home):
        check_directory(state)
        state.mkdir(parents=True, exist_ok=True)
        work.mkdir()
        try:
            message = publish(action, live, previous, roots, work)
        except RecoveryRequired as error:
            raise RecoveryRequired(f"{error}. Transaction retained at {work}") from error
        except (OSError, ValueError, RuntimeError, KeyboardInterrupt):
            clear_transaction(work, state)
            raise
        try:
            clear_transaction(work, state)
        except OSError as error:
            raise RecoveryRequired(f"{message} completed, but could not clean {work}: {error}") from error
    print(f"{message}: {live}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "update", "uninstall"))
    parser.add_argument("--user-home", type=Path)
    parser.add_argument("--codex-home", type=Path)
    permission = parser.add_mutually_exclusive_group()
    permission.add_argument("--apply", action="store_true")
    permission.add_argument("--dry-run", action="store_true")
    parser.add_argument("--rollback", action="store_true")
    args = parser.parse_args()
    if args.rollback and args.action != "update":
        parser.error("--rollback is only supported with update")
    try:
        home = Path(os.path.abspath(args.user_home or Path.home()))
        configured_codex = Path(os.path.abspath(
            (os.environ.get("CODEX_HOME") if args.user_home is None else None) or home / ".codex"
        ))
        codex_home = Path(os.path.abspath(args.codex_home)) if args.codex_home is not None else configured_codex
        if args.user_home is None and codex_home != configured_codex:
            # An alternate profile supplied on its own must not lock the active user's home.
            home = codex_home
        check_directory(home)
        if not home.is_dir():
            raise ValueError(f"User home must be an existing directory: {home}")
        standard = home / ".agents" / "skills"
        legacy = codex_home / "skills"
        manage("rollback" if args.rollback else args.action,
               legacy if args.codex_home is not None else standard, (standard, legacy), home, args.apply)
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt) as error:
        parser.exit(1, f"AskStack: {error}\n")


if __name__ == "__main__":
    main()
