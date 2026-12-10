# Bounded execution loop

Use [astack-loop](../skills/astack-loop/SKILL.md) for an approved change that needs bounded correction and fresh verification. This is an explicit workflow alongside [astack-mode](workflow-routing.md). The [runbook](../skills/astack-loop/references/runbook.md) defines plans, reports, and recovery.

| Limit | Default | Meaning |
| --- | --- | --- |
| `--iterations` | 3 | Implementation attempts including the initial pass. |
| `--seconds` | 1800 | Wall-clock time from initialization, including pauses. |
| `--concurrency` | 1 | Simultaneous claims. Only test and review can run together. |
| `--max-jobs` | 12 | Total stage claims, including cancelled and unsuccessful work. |

The Python helper uses SQLite from the standard library. Each transaction persists the claims, reports, and decision log together. Keep the database on a local filesystem with reliable file locking. The checkpoint fences duplicate claims within one run. The lead must manage candidate isolation, verify actual evidence, and reconcile uncertain worker starts. Avoid running multiple checkpoints against the same writable checkout.

The native session handles dispatch, stopping workers, and tool deadlines. A host without delegation runs the same stages in order. The job cap budgets dispatched work and the deadline budgets elapsed time. Hard token or monetary limits require host controls. The helper never executes arbitrary project commands or publishes results. Keep irreversible or externally visible actions out of automated retries and obtain specific user approval before acting.

The [workflow tests](../tests/test_execution_loop.py) exercise recovery, concurrent claim requests, gate validation, and stop conditions. Use the [evaluation scenarios](../evals/README.md) for native worker lifecycle and approval behavior.
