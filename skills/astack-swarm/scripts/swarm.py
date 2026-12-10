"""Track a bounded task graph and integrate patches in a detached Git worktree."""

import argparse
from contextlib import contextmanager
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path, PurePosixPath
import re
import subprocess


TERMINAL_FAILURES = {"failed", "cancelled", "timed_out", "blocked"}
PATCH = ("--binary", "--no-color", "--src-prefix=a/", "--dst-prefix=b/",
         "--no-ext-diff", "--no-textconv", "--no-renames")


def git(cwd, *args, data=None):
    result = subprocess.run(
        ["git", "-C", str(cwd), *args], input=data, capture_output=True, timeout=60,
    )
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", errors="replace").strip() or f"git {args[0]} failed")
    return result.stdout


def revision(path, argument):
    return git(path, "rev-parse", argument).decode().strip()


def check_visible_index(path):
    # Git status can omit edits to assume-unchanged and skip-worktree paths.
    if any(entry[:1].islower() or entry.startswith(b"S ")
           for entry in git(path, "ls-files", "-v", "-z").split(b"\0")):
        raise ValueError(f"index flags can hide local edits: {path}")


def validate_graph(tasks):
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("expected a nonempty task list")
    graph, grants = {}, {}
    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError("expected task objects")
        key, goal = task.get("id"), task.get("goal")
        if (not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", key)
                or key.casefold() in {old.casefold() for old in graph}
                or not isinstance(goal, str) or not goal.strip()):
            raise ValueError("expected unique portable task IDs and nonempty goals")
        needs, paths = task.get("depends_on"), task.get("write_paths")
        if not isinstance(needs, list) or not all(isinstance(item, str) for item in needs):
            raise ValueError(f"{key}: expected dependency IDs")
        if len(needs) != len(set(needs)):
            raise ValueError(f"{key}: duplicate dependencies")
        if not isinstance(paths, list) or not all(isinstance(item, str) for item in paths):
            raise ValueError(f"{key}: expected writable filenames")
        keys = set()
        for path in paths:
            parts = PurePosixPath(path).parts
            if (not parts or path != PurePosixPath(path).as_posix() or any(c in path for c in '\\:*?"<>|')
                    or any(part in {"/", ".."} or part.casefold() == ".git"
                           or part.endswith((".", " ")) for part in parts)):
                raise ValueError(f"{key}: expected exact project-relative paths: {path}")
            keys.add(path.casefold())
        if len(keys) != len(paths):
            raise ValueError(f"{key}: duplicate or aliased ownership")
        graph[key], grants[key] = needs, keys
    for needs in graph.values():
        if set(needs) - graph.keys():
            raise ValueError("unknown dependency")
    ancestors = {}
    try:
        for key in TopologicalSorter(graph).static_order():
            ancestors[key] = set(graph[key]).union(*(ancestors[need] for need in graph[key]))
    except CycleError as error:
        raise ValueError(f"dependency cycle: {error.args[1]}") from error
    for key, earlier in ancestors.items():
        for other in graph.keys() - earlier - {key}:
            if key not in ancestors[other] and any(
                left == right or left.startswith(right + "/") or right.startswith(left + "/")
                for left in grants[key] for right in grants[other]
            ):
                raise ValueError(f"unordered ownership overlap: {key} and {other}")


def save(run, state):
    draft = run / "state.tmp"
    draft.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    draft.replace(run / "state.json")


@contextmanager
def locked(run):
    # Only the lead mutates the run. The lock also rejects overlapping CLI calls.
    lock = run / ".lock"
    lock.mkdir()
    try:
        yield
    finally:
        lock.rmdir()


def initialize(run, graph, jobs):
    tasks = json.loads(graph.read_bytes())
    validate_graph(tasks)
    repo = Path(revision(Path.cwd(), "--show-toplevel")).resolve()
    if run.is_relative_to(repo) or git(repo, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("use a clean source checkout and a new run directory outside it")
    check_visible_index(repo)
    base = revision(repo, "HEAD")
    run.mkdir()
    git(repo, "worktree", "add", "--detach", str(run / "integration"), base)
    state = {"repo": str(repo), "base": base, "tree": revision(repo, "HEAD^{tree}"), "jobs": jobs,
             "tasks": [dict(task, status="pending", worktree=None) for task in tasks]}
    save(run, state)
    return overview(run, state)


def overview(run, state):
    return {"integration": str(run / "integration"), "base": state["base"], "tree": state["tree"],
            "tasks": state["tasks"]}


def check_worktree(path, state):
    repo = Path(state["repo"])
    if (path.resolve() != path or Path(revision(path, "--show-toplevel")).resolve() != path
            or (path / revision(path, "--git-common-dir")).resolve()
            != (repo / revision(repo, "--git-common-dir")).resolve()
            or revision(path, "HEAD") != state["base"]
            or git(path, "rev-parse", "--abbrev-ref", "HEAD").strip() != b"HEAD"):
        raise ValueError(f"worktree identity or detached baseline changed: {path}")
    check_visible_index(path)


def check_integration(run, state):
    path = run / "integration"
    check_worktree(path, state)
    if (git(path, "write-tree").decode().strip() != state["tree"]
            or git(path, "diff", "--no-ext-diff", "--name-only")
            or git(path, "ls-files", "--others", "--exclude-standard")):
        raise ValueError("integration tree changed outside the recorded run; preserve it for inspection")
    return path


def dispatch(run, state, slots):
    if any(task["status"] == "running" for task in state["tasks"]):
        return {"ready": []}
    integration = check_integration(run, state)
    snapshot = git(integration, "diff", "--cached", *PATCH, "HEAD")
    # Advance a whole frontier from the same integrated snapshot.
    ready, failures = [], []
    statuses = {entry["id"]: entry["status"] for entry in state["tasks"]}
    for task in state["tasks"]:
        if len(ready) >= min(state["jobs"], max(1, slots)):
            break
        if task["status"] == "pending" and all(statuses[key] == "integrated" for key in task["depends_on"]):
            worktree = run / ("task-" + task["id"])
            task.update(worktree=str(worktree), baseline=state["tree"], status="running")
            try:
                for grant in task["write_paths"]:
                    path = integration / grant
                    if path.resolve() != path or path.is_dir() or any(
                        parent.exists() and not parent.is_dir()
                        for parent in path.parents if parent.is_relative_to(integration)
                    ):
                        raise ValueError(f"write grant must name a regular file or a new file: {grant}")
                git(Path(state["repo"]), "worktree", "add", "--detach", str(worktree), state["base"])
                if snapshot:
                    git(worktree, "apply", "--whitespace=nowarn", "--index", "-", data=snapshot)
                if git(worktree, "write-tree").decode().strip() != state["tree"]:
                    raise ValueError("worker checkout failed to reproduce its assigned snapshot")
            except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
                task.update(status="failed", summary=str(error))
                failures.append({"id": task["id"], "reason": str(error)})
                block_dependents(state)
                save(run, state)
                break
            save(run, state)
            ready.append(task)
    return {"ready": ready, "failures": failures, "mode": "native" if slots else "sequential"}


def block_dependents(state):
    blocked = {task["id"] for task in state["tasks"] if task["status"] in TERMINAL_FAILURES}
    while True:
        next_tasks = [task for task in state["tasks"]
                      if task["status"] == "pending" and blocked.intersection(task["depends_on"])]
        if not next_tasks:
            return
        for task in next_tasks:
            task.update(status="blocked", summary="A prerequisite did not integrate")
            blocked.add(task["id"])


def integrate(run, state, task):
    integration = check_integration(run, state)
    worktree = run / ("task-" + task["id"])
    check_worktree(worktree, state)
    git(worktree, "add", "-A")
    diff = ("diff", "--cached", "--no-renames", "--no-ext-diff", "--no-textconv", task["baseline"])
    actual = set(git(worktree, *diff, "--name-only", "-z").decode("utf-8").split("\0")) - {""}
    if actual - set(task["write_paths"]):
        raise ValueError(f"changes outside file ownership: {sorted(actual - set(task['write_paths']))}")
    patch = git(worktree, "diff", "--cached", *PATCH, task["baseline"])
    if patch:
        # Repository whitespace preferences must not rewrite a verified patch.
        options = ("apply", "--whitespace=nowarn", "--index")
        git(integration, *options, "--check", "-", data=patch)
        git(integration, *options, "-", data=patch)
    state["tree"] = git(integration, "write-tree").decode().strip()
    return sorted(actual)


def finish(run, state, report):
    if not isinstance(report, dict):
        raise ValueError("expected a task report object")
    task = next((task for task in state["tasks"] if task["id"] == report.get("id")), None)
    status, summary, checks = (report.get(key) for key in ("status", "summary", "checks"))
    if (task is None or task["status"] != "running" or report.get("baseline") != task["baseline"]
            or not isinstance(status, str) or status not in TERMINAL_FAILURES | {"complete"}
            or not isinstance(summary, str) or not summary.strip() or not isinstance(checks, list)
            or any(not isinstance(check, dict) or check.get("status") not in
                   ("passed", "failed", "blocked", "skipped")
                   or not all(isinstance(check.get(key), str) and check[key].strip()
                              for key in ("command", "evidence")) for check in checks)):
        raise ValueError("expected a running task, matching baseline, and terminal report with check evidence")
    task.update(status=status, summary=summary, checks=checks)
    if status == "complete":
        try:
            if (not any(check["status"] == "passed" for check in checks)
                    or any(check["status"] in {"failed", "blocked"} for check in checks)):
                raise ValueError("completion requires passing evidence and no failed or blocked checks")
            task["changed_files"] = integrate(run, state, task)
            task["status"] = "integrated"
        except (ValueError, subprocess.TimeoutExpired) as error:
            task.update(status="failed", integration_error=str(error))
    block_dependents(state)
    save(run, state)
    return task


def cleanup(run, state):
    removed, retained = [], []
    for task in state["tasks"]:
        path = run / ("task-" + task["id"])
        if not path.exists():
            continue
        try:
            if task["status"] == "running":
                raise ValueError("agent may still be writing")
            check_worktree(path, state)
            # Git removal is deliberately unforced, even after successful integration.
            if git(path, "status", "--porcelain", "--ignored", "--untracked-files=all"):
                raise ValueError("worktree has local files or edits")
            git(Path(state["repo"]), "worktree", "remove", str(path))
            removed.append(str(path))
        except (ValueError, subprocess.TimeoutExpired) as error:
            retained.append({"worktree": str(path), "reason": str(error)})
    return {"removed": removed, "retained": retained, "integration": str(run / "integration")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    for action in ("init", "next", "finish", "status", "cleanup"):
        command = subs.add_parser(action)
        command.add_argument("run", type=Path)
        if action == "init":
            command.add_argument("graph", type=Path)
            command.add_argument("--jobs", type=int, default=1)
        elif action == "next":
            command.add_argument("--slots", type=int, default=0)
        elif action == "finish":
            command.add_argument("report", type=Path)
    args = parser.parse_args()
    run = args.run.resolve()
    try:
        if args.action == "init":
            if args.jobs < 1:
                raise ValueError("--jobs must be positive")
            result = initialize(run, args.graph, args.jobs)
        else:
            with locked(run):
                state = json.loads((run / "state.json").read_bytes())
                if args.action == "next":
                    if args.slots < 0:
                        raise ValueError("--slots cannot be negative")
                    result = dispatch(run, state, args.slots)
                elif args.action == "finish":
                    result = finish(run, state, json.loads(args.report.read_bytes()))
                elif args.action == "cleanup":
                    result = cleanup(run, state)
                else:
                    result = overview(run, state)
        print(json.dumps(result))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"astack-swarm: {error}\n")


if __name__ == "__main__":
    main()
