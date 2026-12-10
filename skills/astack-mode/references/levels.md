# Execution levels

Rate the request after a small amount of project grounding. Rate the change under consideration. A narrow explanation about a high-impact subsystem can still be low risk.

| Factor | Low | Medium | High |
| --- | --- | --- | --- |
| Complexity | One local surface and a clear path. | Several related paths, one integration boundary, or a reproduction that needs setup. | Cross-service or cross-package dependencies, a coordinated migration, or many affected consumers. |
| Ambiguity | The outcome and how to check it are clear. | One or a few material decisions remain open. | Core behavior, interface, or impact is unresolved and a wrong choice would be costly. |
| Risk | Local, reversible, and low impact. | An observable behavior or compatibility concern with limited blast radius. | Significant data, permissions, production, or irreversible impact. |

Choose **Fast** when all factors are low, **Standard** when at least one is medium and none is high, and **Rigorous** when any factor is high. An explicit user level takes precedence for workflow depth. Scope, required checks, and necessary permissions still apply. A shorter route can skip ceremony while retaining the evidence needed for a high-impact change.

- **Fast** uses the primary workflow and the smallest relevant proof. Prefer an inline acceptance check or read-only answer when sufficient.
- **Standard** uses the task-specific skill, records the intended outcome and evidence, and verifies the affected surface. Reuse project documents and prior results that still apply.
- **Rigorous** clarifies material unknowns, brings in design or planning only if the work needs it, and checks the integrated result. Use separate review when a change warrants it and the host supports the relevant workflow. Persist a checkpoint only when the work actually spans contexts or sessions.

Keep permission and safety questions tied to the requested action. A depth override does not authorize a write, external operation, or change beyond the user's scope.
