# Requirements and architecture

Use only the stages your change needs. A clear, reversible change can move forward with one agreed outcome and one check. A change that crosses interfaces or spans sessions benefits from durable requirements, architecture decisions, and a plan. Each skill can be invoked directly with the input it needs. The workflow stops at a plan.

| Skill | Use it when | Output |
| --- | --- | --- |
| [`astack-grill`](../skills/astack-grill/SKILL.md) | Intent, priority, terminology, or acceptance is unclear. | Agreed behavior and success checks, optional and excluded work, unresolved decisions, and glossary updates where appropriate. |
| [`astack-architect`](../skills/astack-architect/SKILL.md) | A change affects domain rules, a public interface, or a lasting design choice. | A cohesive design, observable verification surfaces, and an ADR for a consequential decision. |
| [`astack-spec`](../skills/astack-spec/SKILL.md) | Approved requirements need a durable contract across interfaces or sessions. | A specification with required behavior IDs, measurable acceptance criteria, and optional enhancements listed separately. |
| [`astack-plan`](../skills/astack-plan/SKILL.md) | Several implementation steps need to be sequenced and verified. | A set of tasks with explicit prerequisites, acceptance coverage, and a check for each task. |

For **Fast** work, capture the result and test in the conversation. For **Standard** work, resolve the few decisions that change behavior and capture the acceptance criteria and verification surface. For **Rigorous** work, record high-impact design choices and compare real alternatives, then check the plan against the spec and the system's constraints. A request for a specific artifact takes precedence over these defaults.

## Working with project files

Follow the target project's existing instructions, glossary, ADR, spec, and plan locations. When a durable artifact is needed and the project has no convention, AskStack uses `GLOSSARY.md`, `docs/adr/`, `docs/specs/`, and `docs/plans/`. Keep approved requirements and ADR history intact. When recording a change to an earlier architecture decision, link the earlier record and explain why it was superseded. Start from the [templates](../templates/README.md).

Use `R-01` for a required behavior, `AC-01` for an acceptance criterion that verifies it, and `T01` for a task in a written plan. Criterion descriptions are single-line bullets in the spec's `## Acceptance criteria` section. In a plan, reserve level-two headings for tasks and start each with the template's three fields in order. A task can support a criterion another task also covers. Name a dependency only when the later task needs an output from the earlier task.

## Verify a plan

From the AskStack checkout, the representative workflow fixture checks a spec for filtered inventory export and its three-task plan.

```sh
python skills/astack-plan/scripts/check_plan.py tests/fixtures/requirements/plan.md --spec tests/fixtures/requirements/spec.md
```

The checker validates task metadata and detects missing prerequisites, dependency cycles, and duplicate IDs. With `--spec`, it also checks that all required acceptance IDs appear in the plan and that every referenced acceptance ID exists. The checker reads the Markdown template format and never runs the verification commands it reads. Check the substance of each requirement and test in the workflow. See the [workflow tests](../tests/test_requirements_workflow.py) and [manual eval scenarios](../evals/README.md#requirements-and-architecture).

## Upstream mapping

| AskStack skill | Method adapted from the Milestone 1.0 research |
| --- | --- |
| `astack-grill` | Restate the user's goal, resolve facts from primary sources, and ask decision questions in prerequisite order. Record agreed terminology when it will matter again. [pstack playback](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/in-your-own-words/SKILL.md) [Pocock grilling](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/productivity/grilling/SKILL.md) [Pocock domain modeling](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/domain-modeling/SKILL.md) |
| `astack-architect` | Model the affected state and interface before adding code, keep cohesive behavior behind a small surface, and record meaningful trade-offs. [pstack architect](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/architect/SKILL.md) [Pocock codebase design](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/codebase-design/SKILL.md) [Pocock domain modeling](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/domain-modeling/SKILL.md) |
| `astack-spec` | Synthesize agreed scope and choose a public verification surface. Scale the written artifact to the work. [Pocock to-spec](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/to-spec/SKILL.md) [pstack feature playbook](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/poteto-mode/playbooks/feature.md) |
| `astack-plan` | Slice work into independently verifiable behavior, state actual blocking edges, and keep a short path for small changes. [Pocock to-tickets](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/to-tickets/SKILL.md) [pstack multi-phase planning](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md) |
