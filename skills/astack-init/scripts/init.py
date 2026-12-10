"""Discover a project and add missing AskStack context files."""

import argparse
from pathlib import Path
import sys
import tomllib


ASSETS = Path(__file__).resolve().parents[1] / "assets"
GLOSSARIES = ("GLOSSARY.md", "docs/GLOSSARY.md")
ADR_DIRECTORIES = ("docs/adr", "docs/adrs", "docs/decisions", "adr", "adrs")
MARKERS = (
    ".git", "README.md", "CONTRIBUTING.md", "CLAUDE.md", "GEMINI.md",
    ".codex/config.toml", ".cursor/rules", ".cursorrules",
    ".github/copilot-instructions.md", ".github/workflows",
    "package.json", "pyproject.toml", "requirements.txt", "Cargo.toml",
    "go.mod", "pom.xml", "build.gradle", "build.gradle.kts", "Makefile",
)


def project_root(start):
    if not start.is_dir():
        raise ValueError(f"Project directory does not exist: {start}")
    for directory in (start, *start.parents):
        # Linked Git worktrees use a .git file instead of a directory.
        if (directory / ".git").exists():
            return directory
    return start


def check_target(root, relative, is_directory=False):
    target = root / relative
    if not target.resolve().is_relative_to(root):
        raise ValueError(f"{relative} resolves outside the project")
    for parent in target.relative_to(root).parents:
        path = root / parent
        if (path.exists() or path.is_symlink()) and not path.is_dir():
            raise ValueError(f"{parent} must be a directory")
    if target.exists() or target.is_symlink():
        if not (target.is_dir() if is_directory else target.is_file()):
            kind = "directory" if is_directory else "file"
            raise ValueError(f"{relative} must be a {kind}")
    return target


def instructions_path(root):
    for name in ("AGENTS.override.md", "AGENTS.md"):
        if (root / name).is_file():
            return name
    config = ".codex/config.toml"
    if (root / config).is_file():
        # A new AGENTS.md would take precedence over a configured fallback.
        try:
            with check_target(root, config).open("rb") as source:
                names = tomllib.load(source).get("project_doc_fallback_filenames", [])
        except tomllib.TOMLDecodeError as error:
            raise ValueError(f"{config}: {error}") from error
        if not isinstance(names, list) or any(
            not isinstance(name, str) or name in {"", ".", ".."}
            or any(c in name for c in "/\\:") for name in names
        ):
            raise ValueError(f"{config}: expected a list of project instruction filenames")
        for name in names:
            if (root / name).is_file():
                return name
    return "AGENTS.md"


def initialize(root, dry_run, keep_instructions):
    glossary = next((p for p in GLOSSARIES if (root / p).is_file()), GLOSSARIES[0])
    adr = next((p for p in ADR_DIRECTORIES if (root / p).is_dir()), ADR_DIRECTORIES[0])
    adr_path = check_target(root, adr, is_directory=True)
    adr_index = f"{adr}/README.md"
    # Projects with their own ADRs can keep their current structure and index.
    use_index = ((root / adr_index).is_file()
                 or (adr == ADR_DIRECTORIES[0]
                     and (not adr_path.exists() or not any(adr_path.iterdir()))))
    instructions = instructions_path(root) if keep_instructions is None else keep_instructions.as_posix()
    if keep_instructions is not None and (
        keep_instructions.anchor or not check_target(root, instructions).is_file()
    ):
        raise ValueError("--keep-instructions requires an existing project-relative file")
    targets = {instructions: "AGENTS.md", glossary: "GLOSSARY.md"}
    if use_index:
        targets[adr_index] = "ADR-README.md"

    pending = {}
    existing = []
    # Check all planned paths and read all needed templates before any writes.
    for relative, template in targets.items():
        target = check_target(root, relative)
        if target.is_file():
            existing.append(relative)
            continue
        content = (ASSETS / template).read_text(encoding="utf-8")
        if relative == "AGENTS.md":
            content = content.replace("@GLOSSARY@", glossary)
            content = content.replace("@ADR@", adr_index if use_index else f"{adr}/")
        pending[relative] = content
    if not use_index:
        existing.append(adr)

    print(f"Project: {root}")
    detected = [entry for entry in MARKERS if (root / entry).exists()]
    print(f"Detected: {', '.join(detected) if detected else 'no common project markers'}")
    for relative in existing:
        print(f"kept: {relative}")
    for relative, content in pending.items():
        if dry_run:
            print(f"would create: {relative}")
            continue
        target = check_target(root, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            # Exclusive creation also preserves a file created after discovery.
            with target.open("x", encoding="utf-8", newline="\n") as output:
                output.write(content)
        except FileExistsError:
            if not target.is_file():
                raise
            print(f"kept: {relative}")
        else:
            print(f"created: {relative}")


def main():
    # A redirected Windows console may not represent every character in a path.
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--dry-run", action="store_true", help="Show discoveries and planned writes.")
    parser.add_argument("--keep-instructions", type=Path, metavar="FILE",
                        help="Keep an existing project-relative instruction file.")
    args = parser.parse_args()
    try:
        initialize(project_root(args.path.resolve()), args.dry_run, args.keep_instructions)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"astack-init: {error}\n")


if __name__ == "__main__":
    main()
