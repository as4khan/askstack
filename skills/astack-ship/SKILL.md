---
name: astack-ship
description: Prepare or ship an approved GitHub change using issue dependencies, milestone branches, conventional commits, pull request drafts, and CI and review gates. Use when asked to prepare a change for publication or to act on a pull request.
---

# Ship a change on GitHub

Follow the [shipping runbook](references/runbook.md) and use the [read-only helper](scripts/ship.py). Start with the issue, target repository and base branch, candidate revision, and current verification evidence. Confirm dependencies before starting dependent work. Reuse the repository's milestone and branch conventions. Draft a commit message and PR body with measured evidence and open risks.

Verify the GitHub actor, reported repository role, and the access required for the intended operation. Keep tokens and raw authentication diagnostics out of reports. For missing credentials, permissions, or integration features, report the blocker and take any applicable read-only fallback.

Ask the user for explicit approval before each commit, push, PR creation, merge or merge-queue request, and other remote write. Identify the exact repository, action, relevant refs and candidate, and contents of the proposed write. Approval to implement a change or complete another step does not authorize this write. If scope or the approved revision changes, obtain fresh approval. On an ambiguous result, inspect whether the write already took effect before considering another attempt.

Before merging, rerun the required CI and review inspection against the approved PR head and base. Confirm unresolved findings, protected rules, identity, and requested merge method. Leave a failing or unverified change open. Use a normal merge or the configured queue with branch protections enforced. Never force-push, bypass protections, dismiss review to turn a gate green, or enable auto-merge as a substitute for a passing gate. Report the observed outcome and links.
