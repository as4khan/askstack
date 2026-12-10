# Parallel task execution

Use [`astack-swarm`](../skills/astack-swarm/SKILL.md) when there are approved tasks that benefit from independent workers. Use [`astack-plan`](../skills/astack-plan/SKILL.md) to identify prerequisites. The default is sequential. To run in parallel, set `--jobs` and pass the host's available slots at dispatch. The [runbook](../skills/astack-swarm/references/runbook.md) defines the graph and report formats.

```powershell
python "<skill-dir>/scripts/swarm.py" init "<new-run-dir>" graph.json --jobs 2
python "<skill-dir>/scripts/swarm.py" next "<run-dir>" --slots 2
python "<skill-dir>/scripts/swarm.py" finish "<run-dir>" report.json
python "<skill-dir>/scripts/swarm.py" status "<run-dir>"
python "<skill-dir>/scripts/swarm.py" cleanup "<run-dir>"
```

The current Codex session owns dispatch, deadlines, and cancellation through native tools. The helper records terminal outcomes after workers stop and integrates eligible patches. It does not need an API key. If worker termination is uncertain, keep the task open and retain its worktree. Availability and file isolation depend on the host. Worktrees separate the checkout and index for each task. They share Git metadata and do not sandbox an agent.

Start from a committed, clean, trusted repository. The helper stages changes only in detached worker and integration worktrees. It leaves the source checkout and branch untouched. Verify the combined result in the integration worktree before applying or committing it separately. Batch boundaries are deliberate: a successor starts after its dependencies integrate and the previous batch drains. Dirty worktrees are preserved by cleanup even after integration. Preserve the run directory if an interruption leaves the saved tree and actual index out of sync, and inspect them before attempting recovery.

## Upstream mapping

AskStack adopts scoped worker briefs and concise aggregation from pstack Swarm, explicit comparison criteria and isolation from pstack Arena, and prerequisite-driven dispatch from Pocock's implementation workflow. Integration keeps an uncommitted, detached Git result for inspection. [pstack Swarm](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/swarm/SKILL.md) [pstack Arena](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/arena/SKILL.md) [Pocock implement-spec](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/implement-spec/SKILL.md)

Native dispatch and worktree lifecycle refer to the documented Codex and Git tools. [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) [Git worktrees](https://git-scm.com/docs/git-worktree)
