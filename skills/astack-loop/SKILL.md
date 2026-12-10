---
name: astack-loop
description: Coordinate a bounded implement, test, review, and verify loop for an approved change. Use when asked for recursive correction, explicit execution budgets, or checkpointed resumption.
---

# Bounded implementation and verification

Use the [runbook](references/runbook.md) and [checkpoint helper](scripts/loop.py). Start with approved scope, a pinned candidate, and measurable mandatory acceptance and repository checks. Keep checkpoints and evidence outside the candidate checkout. Use the existing build, review, and verify skills. Keep small, single-pass work on its normal route.

The lead coordinates one run. Take new claims only from `next` and dispatch each once. Use the assigned AskStack roles through native Codex tools when available. Otherwise execute the same stages sequentially and report the limit on independence. Only the implementation stage can edit the candidate. Pin and inspect the writer's actual result before issuing read-only stages. Isolate test artifacts and run test and review concurrently only when both can use the same unchanged candidate safely.

Submit observed results after workers stop. Route confirmed findings through the helper's correction brief, then re-run testing, review, and all mandatory gates on the changed candidate. Keep verified failures distinct from missing evidence. Stop on escalation, budget expiry, or uncertainty about a worker's effects. Never advance a failed mandatory gate. Preserve work and report the checkpoint path, final candidate, evidence, and unresolved claims.

Use local, reversible work and isolated test data in the loop. Obtain explicit user approval for the exact action and target before any irreversible or externally visible action. Keep that action outside automated dispatch and retries. If an approved action's outcome is uncertain, reconcile it before any repeat. A passing loop is evidence for completion, not authorization to publish or deploy.
