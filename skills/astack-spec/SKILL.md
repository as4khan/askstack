---
name: astack-spec
description: Convert approved requirements into an implementation specification with traceable acceptance criteria. Use for work that needs a durable handoff, defined interfaces, or an explicit verification contract.
---

# Write an implementation specification

1. Find the approved requirements in the conversation or project artifacts. Read the relevant glossary, ADRs, and existing public interfaces. Treat a confirmed user request or decision as approval for its stated scope. If a consequential requirement is unresolved, ask about it or label the output as a draft with the specific blocker.
2. For a small, clear, reversible change, give the intended behavior and its observable check in the conversation. If a written spec was explicitly requested, keep it short. Use the [specification template](assets/spec.md) when several behaviors, interfaces, or implementation phases need a durable description.
3. Give required behaviors stable `R-01`-style IDs. Record optional enhancements and exclusions separately. Carry approved architecture decisions forward by reference. Describe the interfaces and constraints that shape implementation, including compatibility or failure behavior when relevant.
4. Give acceptance criteria `AC-01`-style IDs. Each must name a setup or input, a verifiable outcome, and the requirement it covers. Use existing public interfaces for verification when suitable. Record numeric thresholds, baselines, and measurement conditions when the approved requirement calls for them. Verify every required behavior is covered and optional ideas remain outside required criteria.
5. Use the user's requested path or the project's documentation conventions. For a written spec with no established location, use `docs/specs/<topic>.md`. Update an existing spec only when that is the requested artifact. Report the spec path or inline summary, its approval source, and any unanswered questions. Keep downstream planning focused on the approved scope.
