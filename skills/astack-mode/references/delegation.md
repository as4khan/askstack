# Delegate a routed task

The primary session coordinates and integrates. It can assign `astack-orchestrator` to propose briefs or reconcile results. Only the primary session spawns workers, using native Codex tools when available and authorized. Delegate independent work or independent verification when useful. Keep small and coupled changes in the current session.

## Brief and dispatch

Each brief has an `id`, `skill` from the route, `goal` with the intended outcome and required checks, `candidate` revision or snapshot, `inputs` with short source and acceptance pointers, and `write_paths` with exact project-relative filenames. An empty write list means read-only. Keep it empty for every brief in a read-only route. Supply this contract or its absolute path to the worker. The helper selects the matching role.

Use `references/delegation.md` as the skill for a read-only coordinator brief. Plan one set of ready work at a time. Resolve dependencies before dispatching successors. Give each file one writer and put overlapping work into separate ready sets. Keep the parent out of claimed files and isolate generated artifacts when they might contend. Run readers alongside writers only on independent inputs or a separate immutable snapshot. Otherwise wait for the writer and pin the resulting candidate.

From the target project run the [brief helper](../scripts/agent_work.py) as `plan briefs.json --slots N`. Use actual available child slots after counting active agents. When capacity is unknown, use one slot at most and honor host rejections. Run one batch at a time, collect its results, and free slots using the host lifecycle. Workers never delegate.

When native delegation is unavailable or prohibited, use `--slots 0` and complete the same briefs sequentially. If only a custom profile is unavailable, an authorized native general-purpose child can use the full role and permission brief. For independent verification, choose a reader that did not author the candidate. Provide requirements and candidate, leaving out the author's conclusions. Report when sequential verification lacks independence.

## Report and reconcile

Return JSON with `id`, `candidate`, `status` (`complete` or `blocked`), `summary`, `changed_files`, `checks`, and `blockers`. For each check include `command` (or reproducible steps), `status` (`passed`, `failed`, `skipped`, or `blocked`), and `evidence` (observed output or reason). Use empty arrays where applicable. A complete report can include findings and failed checks. Include role-specific evidence in the summary or additional fields.

For read-only work, use the brief's pinned candidate. A writer can report a newer candidate identified by the primary session from the actual diff. Validate with `result brief.json report.json --candidate ID`. Confirm the worker and candidate, compare actual changes with granted paths, and inspect material evidence. Refresh checks on changes. Report missing required evidence and missing results as blockers. The helper checks the report's shape and declared scope. The session verifies the claims.
