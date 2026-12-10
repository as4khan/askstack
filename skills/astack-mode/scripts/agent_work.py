"""Validate delegation briefs and reports without launching agents."""

import argparse
import json
from pathlib import Path, PurePosixPath
import sys


ROLE_BY_SKILL = {
    **dict.fromkeys(("astack-grill", "astack-architect", "astack-spec", "astack-plan"),
                    "astack-architect"),
    **dict.fromkeys(("astack-build", "astack-tdd", "astack-debug", "astack-refactor", "astack-perf"),
                    "astack-developer"),
    "astack-verify": "astack-tester",
    "astack-review": "astack-reviewer",
    "astack-teach": "astack-researcher",
    "references/investigation.md": "astack-researcher",
    "references/delegation.md": "astack-orchestrator",
}
WRITERS = {"astack-architect", "astack-developer"}


def text(value):
    return isinstance(value, str) and bool(value.strip())


def strings(value):
    return isinstance(value, list) and all(text(item) for item in value)


def file_paths(values, root):
    if not strings(values):
        raise ValueError("expected a list of file paths")
    paths = set()
    for value in values:
        path = PurePosixPath(value)
        if (path.is_absolute() or value != path.as_posix() or not path.parts
                or ".." in path.parts or any(char in value for char in '\\:*?"<>|')
                or any(part.endswith((".", " ")) for part in path.parts)):
            raise ValueError(f"expected an exact project-relative file path: {value}")
        local = root.joinpath(*path.parts)
        resolved = local.resolve()
        if (not resolved.is_relative_to(root) or resolved != local or resolved.is_dir()
                or local.is_symlink()
                or any(parent.is_symlink() or (parent.exists() and not parent.is_dir())
                       for parent in local.parents if parent.is_relative_to(root))
                or (local.exists() and (not local.is_file() or local.stat().st_nlink > 1))):
            raise ValueError(f"not an exclusively owned project-relative file: {value}")
        # Fold case to reject aliases even on a case-sensitive checkout shared across hosts.
        key = resolved.relative_to(root).as_posix()
        if key in paths:
            raise ValueError(f"duplicate file grant: {value}")
        paths.add(key)
    return paths


def brief_role(brief):
    if (not isinstance(brief, dict)
            or not all(text(brief.get(key)) for key in ("id", "skill", "goal", "candidate"))
            or not strings(brief.get("inputs"))):
        raise ValueError("brief requires id, skill, goal, candidate, and an inputs list")
    role = ROLE_BY_SKILL.get(brief["skill"])
    if role is None or brief.get("role", role) != role:
        raise ValueError(f"unsupported role or skill for {brief['id']}")
    return role


def write_grants(brief, role, root):
    paths = file_paths(brief.get("write_paths"), root)
    if role not in WRITERS and paths:
        raise ValueError(f"{role} is read-only")
    if role == "astack-architect" and any(not path.lower().endswith(".md") for path in paths):
        raise ValueError("architect write grants are limited to Markdown documentation")
    return paths


def delegation_batches(briefs, root, slots):
    if not isinstance(briefs, list) or not isinstance(slots, int) or slots < 0:
        raise ValueError("expected a list of ready briefs and a nonnegative slot count")
    root = root.resolve(strict=True)
    used, ids, ready = set(), set(), []
    for brief in briefs:
        role = brief_role(brief)
        paths = write_grants(brief, role, root)
        if brief["id"] in ids:
            raise ValueError(f"duplicate brief id: {brief['id']}")
        folded = {path.casefold() for path in paths}
        if len(folded) != len(paths):
            raise ValueError(f"overlapping write grants in {brief['id']}")
        for path in folded:
            if any(path == other or path.startswith(other + "/") or other.startswith(path + "/")
                   for other in used | (folded - {path})):
                raise ValueError(f"overlapping write grants: {path}")
        ids.add(brief["id"])
        used.update(folded)
        ready.append(dict(brief, role=role))
    width = max(slots, 1)
    return [ready[index:index + width] for index in range(0, len(ready), width)]


def validate_result(brief, result, root, candidate):
    role = brief_role(brief)
    if (not isinstance(result, dict) or result.get("id") != brief["id"]
            or not text(result.get("summary"))):
        raise ValueError("result requires the assigned id and a summary")
    if (not text(candidate) or result.get("candidate") != candidate
            or (not brief.get("write_paths") and candidate != brief["candidate"])):
        raise ValueError("result candidate does not match the candidate under assessment")
    root = root.resolve(strict=True)
    allowed = write_grants(brief, role, root)
    if file_paths(result.get("changed_files"), root) - allowed:
        raise ValueError("reported change is outside the write grant")
    status, blockers, checks = result.get("status"), result.get("blockers"), result.get("checks")
    if status not in ("complete", "blocked") or not strings(blockers) or not isinstance(checks, list):
        raise ValueError("result requires a valid status, blockers list, and checks list")
    if (status == "blocked") != bool(blockers):
        raise ValueError("blocked status and blocker details must agree")
    for check in checks:
        if (not isinstance(check, dict) or check.get("status") not in
                ("passed", "failed", "skipped", "blocked") or not text(check.get("command"))
                or not text(check.get("evidence"))):
            raise ValueError("each check requires a status, command or steps, and evidence or reason")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    plan = commands.add_parser("plan")
    plan.add_argument("briefs", type=Path)
    plan.add_argument("--slots", type=int, required=True)
    result = commands.add_parser("result")
    result.add_argument("brief", type=Path)
    result.add_argument("report", type=Path)
    result.add_argument("--candidate", required=True)
    args = parser.parse_args()
    try:
        if args.action == "plan":
            # The byte parser also understands BOMs produced by Windows PowerShell.
            briefs = json.loads(args.briefs.read_bytes())
            batches = delegation_batches(briefs, Path.cwd(), args.slots)
            print(json.dumps({"mode": "native" if args.slots else "sequential", "batches": batches}))
        else:
            brief = json.loads(args.brief.read_bytes())
            report = json.loads(args.report.read_bytes())
            validate_result(brief, report, Path.cwd(), args.candidate)
            print(json.dumps({"valid": True, "id": brief["id"], "candidate": args.candidate}))
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"agent_work: {error}\n")


if __name__ == "__main__":
    sys.exit(main())
