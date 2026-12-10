---
name: astack-mode
description: Route a request to the right AskStack workflow and choose Fast, Standard, or Rigorous depth. Use as the primary AskStack entry point or when asked to select or override a workflow.
---

# Route an AskStack request

1. Identify the requested outcome and what work is authorized. Classify the main deliverable as feature development, debugging, refactoring, investigation, architecture, performance, review, or learning. Use applicable project notes and only the context needed to resolve intent. Preserve explicit task, level, and read-only requests.
2. Use the [routing helper](scripts/route.py) with a short statement of the request. Pass `--task` when the intended outcome is known from context or set by the user. Pass `--level` for an explicit level choice and `--read-only` when scope excludes changes. Supply `--complexity`, `--ambiguity`, and `--risk` where repository evidence changes the defaults. Consult the [level guide](references/levels.md) if a rating is unclear. If the helper returns `needs_intent`, resolve the goal from context or ask the one question that would change the route.
3. Before significant work, state the task, chosen level, main skill or playbook, and the reason in one or two sentences. Mention a user override or a risk safeguard when relevant. Keep existing authorization boundaries and required verification in force at every level.
4. Follow the finite stage list. A `when` condition is a gate. Skip that stage when its condition is false or an existing artifact or check already covers it. In a `read_only` route, stop the selected skill before steps that change the project. Load only the current skill, its relevant references, and any named project playbook that applies. Resolve skill names through the host or the adjacent AskStack skill folders. For investigation, use the bundled [read-only playbook](references/investigation.md). If a required skill or check is unavailable, report the gap and continue the work that can still be done safely.
5. The primary session owns the route. When native delegation is available, authorized, and useful, use the [delegation protocol](references/delegation.md). Otherwise work sequentially. Treat cross-skill suggestions as guidance to read once or defer to a later stage. Never reenter `astack-mode` or start a nested workflow. Visit each stage at most once per request, except a bounded rerun of affected checks after a material edit.
6. If new evidence materially changes scope or risk, reassess the route once for the remaining work. Carry forward visited stages, valid evidence, and explicit user choices. Stop when the scoped outcome and required checks are accounted for, or when a concrete blocker leaves no safe in-scope progress. Name any unmet verification condition and avoid retrying the same blocker without new evidence.

Example helper call:

```sh
python "<skill-directory>/scripts/route.py" --complexity high --risk high -- "Implement the approved migration"
```
