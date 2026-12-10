# Shipping runbook

## Inspect and draft

```sh
python "<skill-dir>/scripts/ship.py" preflight OWNER/REPO
python "<skill-dir>/scripts/ship.py" issue OWNER/REPO 12
python "<skill-dir>/scripts/ship.py" local .
python "<skill-dir>/scripts/ship.py" draft shipping.json
python "<skill-dir>/scripts/ship.py" pr OWNER/REPO 34 --external-check "12345:Provider Review"
```

Use an explicit GitHub.com repository. `preflight` reports the actor and repository role using authenticated API reads. Token scopes, SSO approval, per-operation restrictions, and repository rules still control each write. Check the account and token's repository access without showing the token or attempting a write as a probe. For Git over SSH or HTTPS, verify the transport credentials separately target the approved repository. [GitHub CLI authentication](https://cli.github.com/manual/gh_auth_status)

`issue` reports the milestone and paginated `blocked_by` dependencies. Treat an issue closed as not planned or with an unknown reason as unmet. Use issue URLs to disambiguate cross-repository dependencies. For multiple tasks, use `astack-plan` to record the dependency graph and check each prerequisite before dispatch. Reuse the existing work branch or derive a branch such as `milestone/3.0-github-ci` and verify its local and remote availability. Keep existing branches and dirty checkouts intact.

```json
{
  "type": "feat",
  "scope": "ship",
  "subject": "inspect pull request readiness",
  "milestone": "3.0",
  "branch_slug": "github-ci",
  "issues": [12],
  "summary": ["Check the PR head, required CI, and unresolved review threads"],
  "verification": [
    {"check": "unit tests", "status": "passed", "evidence": "13 tests passed"},
    {"check": "hosted CI", "status": "blocked", "evidence": "PR not opened yet"}
  ],
  "risks": ["GitHub state can change between inspection and a later write"]
}
```

The draft returns a conventional commit message, PR title and Markdown body, and an optional branch. Omit both milestone fields when reusing a branch. Use `breaking: true` for a breaking change. Keep verification outcomes and exceptions explicit. Issue numbers in the generated section are references. Review the entire body for closing keywords, mentions or disclosures before approval. [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/)

## Apply one approved action

Substitute verified values after obtaining approval for the exact operation. Use a file or structured input for bodies. Keep the final message, body, target, and revision with the approval record.

| Action | Approved execution |
| --- | --- |
| Create or edit an issue | Use `gh issue create` or `gh issue edit` with `--repo github.com/OWNER/REPO`. Set the approved milestone by title with `--milestone`. Add dependencies using `--blocked-by` on creation or `--add-blocked-by` on edit when supported. Otherwise use the issue Relationships UI. Check existing issues and relationships first to avoid duplicates. |
| Create a local milestone branch | Use `git branch BRANCH BASE_SHA` with the verified base. Check it out in a clean workspace or use a separate worktree. A remote branch is created only through an approved push. |
| Commit | Inspect `git diff --cached`, index contents, branch and base. Record the staged tree ID with `git write-tree` and recheck it immediately before the approved `git commit -F MESSAGE_FILE`. Keep unrelated changes out of the index and preserve hooks. |
| Push | Confirm the approved commit and compare the intended destination with `git remote get-url --push --all REMOTE`. Use the single verified GitHub URL, check configured URL rewrites, and push only the approved commit to the approved feature ref with `git push --no-follow-tags --recurse-submodules=no URL APPROVED_SHA:refs/heads/BRANCH`. Stop on non-fast-forward or protection errors. |
| Open a PR | Check for an existing PR with the same head and base. Use `gh pr create --repo github.com/OWNER/REPO --head BRANCH --base BASE --title TITLE --body-file BODY_FILE` after confirming the branch is published at the approved SHA. Add `--draft` if approved as a draft. For forks, verify the source owner and branch explicitly or use the web compare view. |
| Merge or enqueue | Verify readiness again after approval. If head, base, or target changed, stop. Use the protected operation below with the approved head SHA. Approval for a direct merge does not authorize adding the PR to a queue. |

Issue and PR writes can notify people or trigger workflows. If an authorization error occurs, report the action and missing access. After an ambiguous response, read GitHub state before retrying. [Issue dependencies](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-issue-dependencies)

## Verify merge readiness

The helper checks the open PR's head and base, reported mergeability and review decision, required CI, other check failures, and every unresolved review-thread page. Missing or nonpassing required checks and unreadable results block readiness. Read PR comments and review summaries for blocking findings outside inline threads. To verify an optional provider, pass its GitHub App ID and exact check-run name via `--external-check APP_ID:CHECK_NAME`. Verify findings the provider keeps outside GitHub. Treat unverified required provider results as blockers. Obtain permission before installing a provider or sharing repository content. [GitHub CLI checks](https://cli.github.com/manual/gh_pr_checks)

For an approved direct merge, use the exact head SHA and selected repository-enabled merge method:

```sh
gh api --hostname github.com --method PUT -H "X-GitHub-Api-Version: 2026-03-10" repos/OWNER/REPO/pulls/34/merge-async -f sha=APPROVED_HEAD_SHA -f merge_action=direct_merge -f merge_method=squash -F bypass_rules=false
```

For an approved queue entry, use `merge_action=merge_queue` and omit `merge_method`. If the server requires the queue, stop and obtain approval for enqueueing. Use the request ID to read the asynchronous result until it is `merged`, `enqueued`, or `failed`, within a bounded session deadline. Report queued and pending separately from merged. If the API is unavailable, use the protected web UI with the same candidate and approval. Use a merge identity subject to the repository's protections and keep bypass options disabled. [Merge API and result endpoint](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request-asynchronously)

GitHub's request pins the head SHA. Treat the base SHA as an observation from the readiness check. Require up-to-date protected checks or a queue that verifies the resulting integration and requires each entry to pass. If approval requires an exact base SHA, leave the PR open unless the chosen merge procedure can enforce that condition. [Merge queue settings](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)

## Manual and MCP fallback

If GitHub CLI is unavailable, use connected GitHub tools for repository metadata, reported actor permission, issue relationships, CI, and paginated review evidence where supported. Verify the connector actor separately. Use the same candidate and approval gates. The GitHub web UI can confirm issue Relationships, PR commits, Checks, review conversations, and the protected merge control. Keep local drafts and verification available without GitHub. If permissions, required CI, review findings, or candidate identity cannot be verified, report the gap and leave the merge blocked.
