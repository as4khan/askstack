---
name: astack-swarm
description: Execute an approved dependency graph with isolated workers and checked integration. Use when explicitly asked to swarm, run parallel implementation, or compare substantial independent candidates.
---

# Execute a bounded swarm

The primary session owns scheduling, integration, and the final report. Follow the [runbook](references/runbook.md) and use the [Git and dependency helper](scripts/swarm.py). Start with approved tasks, exact file ownership, and a clean pinned checkout. Default to one worker. Set a higher limit when independent work justifies it and the host provides enough slots.

For each ready batch, use native Codex spawn tools with the AskStack roles if available. Give each child its assigned worktree as its working directory when supported. Otherwise explicitly instruct it to operate only in that path and confirm its reported checkout. Start independent children before waiting for results. If the host cannot isolate writes or subagents are unavailable, execute the ready tasks sequentially in their assigned worktrees. Workers do not delegate or integrate.

Give each worker its task ID, baseline tree ID, goal, relevant spec pointers, file grants, and checks. Set a deadline per batch. For failure, cancellation, or timeout, confirm the worker has stopped before submitting its terminal report or releasing its slot. If stop cannot be confirmed, leave the task running and the worktree untouched, and report the blocker.

Collect concise results and resolve each batch before dispatching its successors. The helper rejects conflicting patches. Keep failed work and evidence intact. Before handing off the integration worktree, run applicable checks on the combined result and obtain independent verification when supported. Report counts, evidence, blockers, and retained paths. Commits and changes to the source checkout require separate authorization.

For a meaningful design comparison, use the runbook's comparison workflow. Compare evidence against criteria chosen before the run and adopt only the explicitly selected candidate.
