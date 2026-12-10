"""Draft shipping artifacts and inspect Git or GitHub without making writes."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys


WRITE_ROLES = {"WRITE", "MAINTAIN", "ADMIN"}
CHECK_FIELDS = "name,bucket,state,link,workflow"
PR_FIELDS = ("number,headRefOid,baseRefOid,baseRefName,state,isDraft,reviewDecision,mergeable,"
             "mergeStateStatus,autoMergeRequest")
THREADS = """
query($owner: String!, $repo: String!, $number: Int!, $endCursor: String) {
  repository(owner: $owner, name: $repo) {
    pullRequest(number: $number) {
      headRefOid
      reviewThreads(first: 100, after: $endCursor) {
        nodes { id isResolved }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""


class Blocked(ValueError):
    """Incomplete or invalid inputs or remote evidence."""


def run(argv, *, json_output=False, exit_codes=(0,)):
    env = {**os.environ, "GH_PROMPT_DISABLED": "1", "GIT_TERMINAL_PROMPT": "0"}
    command = "GitHub CLI" if argv[0] == "gh" else "Git"
    try:
        result = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8",
                                env=env, timeout=30, check=False)
    except FileNotFoundError as error:
        raise Blocked(f"{command} is unavailable. Use the manual workflow") from error
    except subprocess.TimeoutExpired as error:
        raise Blocked(f"{command} timed out. Use the manual workflow") from error
    if result.returncode not in exit_codes:
        # CLI diagnostics can contain credential or deployment details. Keep them out of reports.
        hint = "Check authentication, token access and the requested repository" if argv[0] == "gh" else (
            "Check the checkout and ensure it has a baseline commit")
        raise Blocked(f"{command} read failed. {hint}")
    if not json_output:
        return result.stdout
    try:
        return json.loads(result.stdout)
    except ValueError as error:
        raise Blocked(f"{command} returned no usable JSON evidence") from error


def repo_name(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", value) or (
            value.split("/")[1] in {".", ".."}):
        raise Blocked("Use an explicit github.com OWNER/REPO")
    return value


def read_repo(repo, area, action, *args):
    return run(["gh", area, action, *args, "--repo", f"github.com/{repo}"], json_output=True)


def api(path, *args):
    return run(["gh", "api", "--hostname", "github.com", path, *args], json_output=True)


def preflight(repo):
    repo_name(repo)
    # Unlike issue and PR commands, repo view accepts the repository as a positional argument.
    repository = run(["gh", "repo", "view", f"github.com/{repo}", "--json",
                      "nameWithOwner,viewerPermission,isArchived"], json_output=True)
    actor = api("user")
    if (not isinstance(repository, dict) or not isinstance(actor, dict)
            or not text(actor.get("login"))
            or str(repository.get("nameWithOwner", "")).casefold() != repo.casefold()):
        raise Blocked("GitHub did not confirm the authenticated actor and exact repository")
    role = repository.get("viewerPermission")
    return {
        "repository": repository["nameWithOwner"], "actor": actor["login"], "viewer_permission": role,
        "active_repository": repository.get("isArchived") is False,
        "repository_write_role": isinstance(role, str) and role in WRITE_ROLES,
    }


def inspect_issue(repo, number):
    repo_name(repo)
    issue = read_repo(repo, "issue", "view", str(number), "--json", "number,title,state,url,milestone")
    if not isinstance(issue, dict) or issue.get("number") != number:
        raise Blocked("GitHub did not confirm the issue")
    pages = api(f"repos/{repo}/issues/{number}/dependencies/blocked_by", "--paginate", "--slurp")
    if not isinstance(pages, list) or not pages or any(not isinstance(page, list) for page in pages):
        raise Blocked("GitHub did not return the issue dependencies")
    dependencies = [item for page in pages for item in page]
    if any(not isinstance(item, dict) or type(item.get("number")) is not int or not text(item.get("html_url"))
           for item in dependencies):
        raise Blocked("GitHub returned incomplete issue dependency records")
    return {
        "issue": issue,
        "blocked_by": [{key: item.get(key) for key in ("number", "state", "state_reason", "html_url")}
                       for item in dependencies],
        "unmet_dependencies": [item["html_url"] for item in dependencies
                               if (item.get("state"), item.get("state_reason")) != ("closed", "completed")],
    }


def pr_checks(repo, number, required=False):
    flags = ["--required"] if required else []
    # In JSON mode gh returns check outcomes as rows and uses nonzero exits for read errors.
    checks = read_repo(repo, "pr", "checks", str(number), *flags, "--json", CHECK_FIELDS)
    if not isinstance(checks, list) or any(not isinstance(item, dict)
                                           or any(not text(item.get(key)) for key in ("name", "state", "bucket"))
                                           for item in checks):
        raise Blocked("GitHub returned incomplete CI checks")
    return checks


def unresolved_threads(repo, number, head):
    owner, name = repo.split("/")
    pages = api("graphql", "--paginate", "--slurp", "-f", f"query={THREADS}",
                "-f", f"owner={owner}", "-f", f"repo={name}", "-F", f"number={number}")
    if not isinstance(pages, list) or not pages:
        raise Blocked("GitHub did not return review thread pages")
    unresolved = []
    for index, page in enumerate(pages):
        try:
            if page.get("errors"):
                raise ValueError
            pr = page["data"]["repository"]["pullRequest"]
            threads = pr["reviewThreads"]
            has_next = index < len(pages) - 1
            nodes = threads["nodes"]
            if (pr["headRefOid"] != head or threads["pageInfo"]["hasNextPage"] is not has_next
                    or not isinstance(nodes, list)):
                raise ValueError
            for node in nodes:
                if not text(node["id"]) or type(node["isResolved"]) is not bool:
                    raise ValueError
                if not node["isResolved"]:
                    unresolved.append(node["id"])
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise Blocked("GitHub did not confirm all review threads for this PR head") from error
    return unresolved


def external_reviews(repo, head, expected):
    pages = api(f"repos/{repo}/commits/{head}/check-runs?filter=latest", "--paginate", "--slurp")
    if (not isinstance(pages, list) or not pages or any(not isinstance(page, dict)
            or not isinstance(page.get("check_runs"), list) for page in pages)):
        raise Blocked("GitHub did not return external check runs")
    missing = []
    for app_id, name in expected:
        # Names can collide with ordinary workflows. Verify the app and exact PR head.
        matches = [item for page in pages for item in page["check_runs"] if isinstance(item, dict)
                   and item.get("name") == name and isinstance(item.get("app"), dict)
                   and item["app"].get("id") == app_id and item.get("head_sha") == head]
        if not matches or any((item.get("status"), item.get("conclusion")) != ("completed", "success")
                              for item in matches):
            missing.append(f"External review lacks success evidence: {name} (GitHub App {app_id})")
    return missing


def inspect_pr(repo, number, external_checks):
    access = preflight(repo)
    report = {"repository": access["repository"], "pull_request": number, "access": access,
              "ready": False, "blockers": []}
    blockers = report["blockers"]
    if not access["repository_write_role"] or not access["active_repository"]:
        blockers.append("An active repository and a reported Write or higher role are required")
        return report
    try:
        args = (str(number), "--json", PR_FIELDS)
        pr = read_repo(repo, "pr", "view", *args)
        if (not isinstance(pr, dict) or pr.get("number") != number or set(PR_FIELDS.split(",")) - pr.keys()
                or any(not re.fullmatch(r"[0-9a-f]{40}", str(pr[key])) for key in ("headRefOid", "baseRefOid"))):
            raise Blocked("GitHub did not confirm the PR and its head and base revisions")
        head = pr["headRefOid"]
        report.update(head=head, base=pr["baseRefName"], base_sha=pr["baseRefOid"])
        if (pr["state"] != "OPEN" or pr["isDraft"] is not False or pr["mergeable"] != "MERGEABLE"
                or pr["mergeStateStatus"] != "CLEAN" or pr["autoMergeRequest"] is not None):
            blockers.append("PR must be open, ready, cleanly mergeable, and free of pending auto-merge")
        if pr["reviewDecision"] not in ("APPROVED", ""):
            blockers.append("Review is incomplete or requests changes")
        required = pr_checks(repo, number, required=True)
        checks = pr_checks(repo, number)
        report.update(required_checks=required, checks=checks)
        if not required:
            blockers.append("No required CI checks could be confirmed")
        for item in required:
            if not passed(item) or item not in checks:
                blockers.append(f'Required check lacks consistent success evidence: {item["name"]}')
        for item in checks:
            if not passed(item) and (item.get("bucket"), item.get("state")) not in {
                ("skipping", "SKIPPED"), ("skipping", "NEUTRAL"),
            }:
                blockers.append(f'Check is not passing: {item["name"]}')
        if external_checks:
            blockers.extend(external_reviews(repo, head, external_checks))
        unresolved = unresolved_threads(repo, number, head)
        report["unresolved_threads"] = unresolved
        if unresolved:
            blockers.append("Unresolved review threads remain")
        # gh pr checks works by PR number. Re-read the PR to reject a moving head or base.
        if read_repo(repo, "pr", "view", *args) != pr:
            blockers.append("PR changed during inspection. Recheck the current revision")
    except Blocked as error:
        blockers.append(str(error))
    report["ready"] = not blockers
    return report


def passed(item):
    return item.get("bucket") == "pass" and item.get("state") == "SUCCESS"


def text(value):
    return isinstance(value, str) and bool(value.strip())


def string_list(value):
    return isinstance(value, list) and bool(value) and all(text(item) for item in value)


def draft(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise Blocked("Draft input must be a JSON object")
    kind, scope, subject = (data.get(key) for key in ("type", "scope", "subject"))
    if (not isinstance(kind, str) or not re.fullmatch(r"[a-z]+", kind)
            or (scope is not None and (not isinstance(scope, str) or not re.fullmatch(r"[a-z0-9][a-z0-9/-]*", scope)))
            or not text(subject) or len(subject.splitlines()) != 1 or any(ord(char) < 32 for char in subject)):
        raise Blocked("Provide a conventional type, optional lowercase scope, and one-line subject")
    breaking = data.get("breaking", False)
    if type(breaking) is not bool:
        raise Blocked("breaking must be true or false")
    title = kind + (f"({scope})" if scope else "") + ("!" if breaking else "") + f": {subject.strip()}"
    summary, risks = data.get("summary"), data.get("risks")
    checks = data.get("verification")
    if (not string_list(summary) or not string_list(risks) or not isinstance(checks, list) or not checks
            or any(not isinstance(item, dict) or not text(item.get("check")) or not text(item.get("evidence"))
                   or item.get("status") not in ("passed", "failed", "skipped", "blocked") for item in checks)):
        raise Blocked("Include a summary, risks, and verification status with evidence for each check")
    issues = data.get("issues", [])
    if not isinstance(issues, list) or any(type(number) is not int or number < 1 for number in issues):
        raise Blocked("Issue references must be positive issue numbers")
    lines = ["## Implementation", "", *[f"- {item}" for item in summary], "", "## Verification", ""]
    lines.extend(f'- **{item["status"].capitalize()}** — {item["check"]}. {item["evidence"]}' for item in checks)
    lines.extend(["", "## Risks", "", *[f"- {item}" for item in risks]])
    if issues:
        lines.extend(["", "## Issues", "", ", ".join(f"#{number}" for number in dict.fromkeys(issues))])
    result = {"commit_message": title, "pr_title": title, "pr_body": "\n".join(lines) + "\n"}
    if "milestone" in data or "branch_slug" in data:
        milestone, slug = data.get("milestone"), data.get("branch_slug")
        if (not isinstance(milestone, str) or not re.fullmatch(r"\d+(?:\.\d+){0,2}", milestone, re.ASCII)
                or not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)):
            raise Blocked("Use a numeric milestone and lowercase kebab-case branch_slug")
        result["branch"] = f"milestone/{milestone}-{slug}"
    return result


def local(path):
    git = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(path.resolve())]
    return {
        "head": run([*git, "rev-parse", "--verify", "HEAD"]).strip(),
        "branch": run([*git, "symbolic-ref", "--quiet", "--short", "HEAD"], exit_codes=(0, 1)).strip() or None,
        "staged": run([*git, "diff", "--cached", "--name-only", "-z"]).split("\0")[:-1],
        "status": run([*git, "status", "--porcelain=v1", "--untracked-files=all", "-z"]).split("\0")[:-1],
    }


def number(value):
    value = int(value)
    if value < 1:
        raise argparse.ArgumentTypeError("expected a positive issue or PR number")
    return value


def external_check(value):
    app, _, name = value.partition(":")
    if not re.fullmatch(r"[1-9][0-9]{0,19}", app) or not text(name):
        raise argparse.ArgumentTypeError("expected APP_ID:CHECK_NAME")
    return int(app), name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("draft").add_argument("plan", type=Path)
    actions.add_parser("local").add_argument("path", nargs="?", default=Path.cwd(), type=Path)
    for name in ("preflight", "issue", "pr"):
        command = actions.add_parser(name)
        command.add_argument("repo", metavar="OWNER/REPO")
        if name != "preflight":
            command.add_argument("number", type=number)
        if name == "pr":
            command.add_argument("--external-check", type=external_check, action="append", default=[])
    args = parser.parse_args()
    try:
        if args.action == "draft":
            result = draft(args.plan)
        elif args.action == "local":
            result = local(args.path)
        elif args.action == "preflight":
            result = preflight(args.repo)
        elif args.action == "issue":
            result = inspect_issue(args.repo, args.number)
        else:
            result = inspect_pr(args.repo, args.number, args.external_check)
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "blocked", "reason": str(error)}))
        return 2
    print(json.dumps(result, indent=2))
    return 2 if result.get("ready") is False else 0


if __name__ == "__main__":
    raise SystemExit(main())
