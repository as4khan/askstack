---
name: astack-plan
description: Turn an approved specification into verifiable implementation tasks with explicit dependencies. Use when breaking a feature or design into tasks, planning implementation phases, or checking spec coverage.
---

# Plan verifiable tasks

1. Read the approved scope, acceptance criteria, related ADRs, and project checks. Use a short ordered checklist for small work with a single evident path. When no spec is needed, retain the success check agreed in the conversation.
2. For multi-step work, split the work into feature slices with observable outcomes using the [task template](assets/task.md). Group tightly coupled changes. Split scaffolding only when it has its own verification and unlocks a later task. Each task names the behavior it delivers, the likely interface or paths involved, and a test, command, or observable result that shows it is complete.
3. Give each task a stable `T01`-style ID. Put each direct prerequisite in `Depends on` or use `none`. Name a predecessor only when its result is needed. Map each task to at least one required `AC-01`-style criterion via `Covers`. A supporting task can reference the criterion it enables and give its own completion check. Leave optional enhancements out of the task list.
4. Read the plan in dependency order. Check that the prerequisite IDs exist, there are no cycles, and every required criterion has a task. For the template format, run `python "<skill-directory>/scripts/check_plan.py" "<plan.md>" --spec "<spec.md>"` with the bundled [plan checker](scripts/check_plan.py). Omit `--spec` when planning from a conversation, then compare coverage with the agreed criteria by hand. Assess whether each verification step would actually fail when the behavior is missing.
5. Use the requested path or existing planning convention. Where neither exists and a written plan is useful, use `docs/plans/<topic>.md`. Return the plan, its first unblocked task, and unresolved dependencies or verification gaps. This workflow ends with a plan for someone to execute later.
