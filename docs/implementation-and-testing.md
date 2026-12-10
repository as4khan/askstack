# Implementation and testing

Once the behavior is agreed, take the smallest verifiable slice and use the workflow that matches the work. Follow the target repository's own verification commands. The [verification guide](../skills/astack-build/references/verification.md) explains how to find them and report observed results.

Use the [review and verification skills](review-and-verification.md) for formal review findings or an acceptance report.

| Skill | Starting evidence | Completion evidence |
| --- | --- | --- |
| [`astack-build`](../skills/astack-build/SKILL.md) | An agreed request or spec and applicable task prerequisites. | Working acceptance criteria through the normal entry point, plus checks appropriate to the change. |
| [`astack-tdd`](../skills/astack-tdd/SKILL.md) | One observable behavior and a test that fails for the intended reason. | The same test passes after the implementation, and nearby behavior stays green after cleanup. |
| [`astack-debug`](../skills/astack-debug/SKILL.md) | A reproducible symptom or a documented reproduction blocker. | Evidence for the root cause, a regression check, and the original reproduction rerun. |
| [`astack-refactor`](../skills/astack-refactor/SKILL.md) | A behavior baseline and a concrete simplification. | The baseline still passes and the structure is simpler. |
| [`astack-perf`](../skills/astack-perf/SKILL.md) | Comparable baseline measurements of a representative workload. | Before-and-after measurements, variation, and passing correctness checks. |

Use [the requirements and architecture skills](requirements-and-architecture.md) when an unresolved requirement or significant design choice would change the implementation. Keep a small, clear change in the existing workflow. A build can use TDD for a slice, and a debug session can use it for the regression after the cause is understood. The red-green-refactor loop stays in `astack-tdd`. `astack-refactor` handles larger structural work with its own behavior baseline.

## Run the fixtures

The [inventory project](../tests/fixtures/implementation/README.md) describes four exercises for the five skills. It gives Build and TDD a feature to add, Debug a failing reproduction, Refactor a green baseline, and Perf a runnable benchmark that checks the actual result. The [fixture tests](../tests/test_implementation_workflow.py) check these starting states without modifying the example.

From the AskStack checkout, run the skill validator and the full automated suite.

```sh
python -B scripts/validate_skills.py
python -B -m unittest discover -s tests -v
```

The [manual eval scenarios](../evals/README.md#implementation-and-testing) exercise how a host applies the skills. The fixture benchmark reports local timings for one operation. End-to-end performance requires measurement on the user path in the target project.

## Upstream mapping

| AskStack skill | Adapted methods |
| --- | --- |
| `astack-build` | Verify on the affected surface, use test-first slices where useful, and run the target project's focused and broader checks. [pstack feature](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/poteto-mode/playbooks/feature.md) [Pocock implement](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/implement/SKILL.md) |
| `astack-tdd` | Check the intended red failure, use the public behavior, and work one slice at a time. AskStack includes small green-state cleanup in the cycle. [pstack TDD](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/tdd/SKILL.md) [Pocock TDD](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/tdd/SKILL.md) |
| `astack-debug` | Establish a feedback loop before searching for the mechanism. Use experiments to discriminate between causes and rerun the original reproduction. [pstack bug fix](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/poteto-mode/playbooks/bug-fix.md) [Pocock diagnosing bugs](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/diagnosing-bugs/SKILL.md) |
| `astack-refactor` | Pin behavior before moving structure. Prefer cohesive modules with small, useful interfaces. [pstack refactoring](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/poteto-mode/playbooks/refactoring.md) [Pocock codebase design](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/codebase-design/SKILL.md) |
| `astack-perf` | Measure the actual workload before and after, find the limiter, and confirm correctness and repeatability. [pstack performance](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/poteto-mode/playbooks/perf-issue.md) [pstack benchmark checklist](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/benchmark-checklist/SKILL.md) [Pocock diagnosis loop](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/diagnosing-bugs/SKILL.md) |
