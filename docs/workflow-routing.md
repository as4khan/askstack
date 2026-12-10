# Workflow routing

Use [`astack-mode`](../skills/astack-mode/SKILL.md) as the primary AskStack entry point. In a host with the skills available, invoke `$astack-mode` and give it the intended outcome. You can choose Fast, Standard, or Rigorous, name a task type, or request read-only work. You can still invoke an individual skill directly when you know which one you need.

| Requested outcome | Task type | Primary workflow |
| --- | --- | --- |
| Implement an agreed behavior | Feature development | `astack-build` |
| Diagnose or fix a defect | Debugging | `astack-debug` |
| Simplify code while keeping behavior | Refactoring | `astack-refactor` |
| Trace existing behavior or answer a factual question | Investigation | [Investigation playbook](../skills/astack-mode/references/investigation.md) |
| Design an interface, model a domain, write a spec, or plan approved work | Architecture | `astack-architect`, `astack-spec`, or `astack-plan` as requested |
| Benchmark or improve measured performance | Performance | `astack-perf` |
| Review a change or verify its acceptance criteria | Review | `astack-review` for a diff, `astack-verify` for acceptance evidence |
| Learn an implementation or design | Learning | `astack-teach` |

## How the route is chosen

1. Find the primary deliverable. The helper matches leading request patterns and leaves unclear requests as `needs_intent`. For example, “Review the proposed architecture” selects review. Repository context or a named user choice can supply the task when wording alone is insufficient.
2. Rate complexity, ambiguity, and risk. All low gives **Fast**, any medium with no high gives **Standard**, and any high gives **Rigorous**. Default ratings use conservative text cues and the primary workflow. Apply the [level guide](../skills/astack-mode/references/levels.md) when the actual scope changes those ratings. An explicit level overrides the recommendation while required evidence and approvals still apply.
3. State the task, level, primary workflow, and reason before significant work. Follow only the stages that apply. A written spec, dependency plan, or separate review is useful when it fills a gap. Reuse accepted artifacts and checks against the current candidate to avoid repeating work.

For Fast, prefer the primary workflow and a focused check or sourced answer. Standard adds the evidence needed at the affected surface. Rigorous can add prerequisite decisions and separate review. Diagnosis or benchmarking alone can end with observations and recommendations. Read-only requests stay within their authorized scope.

## Inspect a route

The standard-library helper emits JSON. It provides a recommendation and does not load skills, invoke commands, edit projects, or schedule agents.

```sh
python skills/astack-mode/scripts/route.py -- "Fix a typo in the heading"
python skills/astack-mode/scripts/route.py --task review --level Fast -- "Review this diff"
python skills/astack-mode/scripts/route.py --complexity high --risk high -- "Implement the approved migration"
```

Use `--task` to select a category explicitly, `--level` to choose depth, and `--read-only` to rule out changes. The three factor flags accept `low`, `medium`, and `high`. The result includes the recommended and selected levels, reason, primary target, and ordered stages. A stage with a `when` field is conditional. The application of those conditions, permissions, and required checks belongs to the session.

The session drives a finite route with no repeated stage or call back to `astack-mode`. Skills named by a child stage are guidance to consult within the active stage or defer to the queued stage. Reassess once if scope or risk materially changes, then proceed with the remaining authorized work. When evidence becomes unavailable, report the gap rather than keep retrying. See the [routing tests](../tests/test_workflow_routing.py) and [manual evals](../evals/README.md#workflow-routing).

## Upstream mapping

pstack informed routing by work type, scaling rigor with impact, and ending an investigation with a read-only answer. Matt Pocock's router informed the choice of composable workflows and the short path for small changes. AskStack uses a bounded recommendation in the current session. [pstack mode](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/poteto-mode/SKILL.md) [pstack Figure It Out](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/figure-it-out/SKILL.md) [pstack Investigation](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/poteto-mode/playbooks/investigation.md) [Pocock Ask Matt](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/ask-matt/SKILL.md)
