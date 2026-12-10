# Execution loop runbook

## Prepare and dispatch

Choose one lead, a durable local checkpoint path outside the checkout, and a dedicated worktree or equivalent candidate directory. Record the checkout path, scope, test setup, and approval references alongside the checkpoint. Use the project instructions and the existing AskStack role guidance. Give each writer exact file grants and confirm actual changed files. For a Git worktree, the lead can stage authorized candidate changes there and use its `git write-tree` ID as the snapshot. Keep the index and checkout aligned and account for candidate inputs outside the Git tree separately. If implementing through a separately authorized swarm, collect its integrated result first and keep the loop claim outstanding until every nested worker stops. Count all native workers against host capacity and reserve the loop's budgets for its own stage claims.

Create a plan JSON with a goal, a baseline candidate ID, and a map of mandatory gate IDs to operational expectations. Record each required acceptance criterion and build, lint, type check, or test that gates delivery. Store optional checks separately.

```json
{
  "goal": "Implement the approved queue-status output",
  "candidate": "baseline-tree-id",
  "gates": {
    "AC1": "Run the queue CLI with zero items and observe Idle",
    "suite": "Run python -m unittest and observe every expected test passing"
  }
}
```

```sh
python "<skill-dir>/scripts/loop.py" init run.sqlite plan.json --iterations 3 --seconds 1800 --concurrency 2 --max-jobs 12
python "<skill-dir>/scripts/loop.py" next run.sqlite --slots 2
python "<skill-dir>/scripts/loop.py" attach run.sqlite CLAIM_ID NATIVE_WORKER_ID
python "<skill-dir>/scripts/loop.py" finish run.sqlite report.json --worker NATIVE_WORKER_ID
python "<skill-dir>/scripts/loop.py" status run.sqlite
```

Pass current free native slots each time. Omit `--slots` or use zero for sequential work. Every entry in `ready` is a new, durable claim. Pass its claim ID to the worker as well as the deadline, candidate, scope, and expected evidence. Attach the native worker ID immediately after dispatch and pass that ID with `finish --worker` after checking the actual report source. For single-session work, keep the claim unattached and omit `--worker`. Keep the report in a durable file until settled. `status` shows `active` claims and attached workers for reconciliation. Those claims are already reserved and must never be freshly dispatched from `status`. If spawn succeeds ambiguously or the coordinator loses its response, look for the claim in the native session and inspect the candidate before proceeding. Workers do not delegate.

Implement with the developer, test with the tester, and review with the reviewer. Verify all gates with a tester who did not write the candidate when the host supports it. Recheck the actual candidate and inspect evidence before submitting any report. If test and review run together, use isolated scratch outputs or run them sequentially. Read-only role instructions and worktree separation operate within the host's existing sandbox. [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)

## Report and correct

Reports have `id`, `candidate` (the claim's input ID), `status`, and `evidence` (concise observation or a durable artifact pointer). A passing implementation includes `result_candidate` computed from the actual candidate. A failed test or review includes a nonempty list of stable confirmed finding IDs in `failures`. Keep IDs stable when the same defect is rediscovered. Use `blocked` when work could not run or evidence is inconclusive. Use `cancelled` or `timed_out` only after confirming the worker has stopped. A failed or interrupted writer needs manual reconciliation before further changes.

A completed verification report includes exactly the required `gates`. Report each with `status` (`passed`, `failed`, `skipped`, or `blocked`) and observed `evidence`. Use overall `blocked` if any gate was skipped or blocked, `failed` if any failed and the rest ran, and `passed` only if all passed. A worker prevented from starting verification can return an overall `blocked` report with the reason.

```json
{
  "id": "claim-id-from-next",
  "candidate": "candidate-tree-id",
  "status": "passed",
  "evidence": "Verified the CLI and repository suite on this candidate",
  "gates": {
    "AC1": {"status": "passed", "evidence": "CLI output was Idle"},
    "suite": {"status": "passed", "evidence": "24 tests ran, all passed"}
  }
}
```

Confirmed failures go back to the developer with stable IDs and evidence. The new candidate invalidates prior results, so test, review, and final verification run again. Repeated failure sets, an unchanged or previously failed correction candidate, blocked work, and exhausted budgets escalate. A successful implementation, passing tests and review, and evidence for every mandatory gate on the same candidate are required for completion.

## Pause, cancel, and recover

| Checkpoint status | Meaning |
| --- | --- |
| `running` | Claims can be issued for the current stage within limits. |
| `pausing` / `paused` | No new claims. Outstanding jobs settle before `resume` can restart dispatch. |
| `cancelling` / `cancelled` | No new claims. Stop current workers through the host and settle their observed outcomes. |
| `stopping` / `escalated` | A limit or blocker stopped dispatch. Any outstanding claims must settle. Preserve the candidate and ask for a decision before a new run. |
| `complete` | All mandatory gates passed. The final candidate and its reports remain available. |

Use `pause RUN`, `resume RUN`, and `cancel RUN`. Cancellation is terminal after claims drain. A pause preserves the same budgets and candidate and still consumes wall time. Enforce the recorded deadline at native wait and tool boundaries. On expiration, request worker termination through the host. Keep the run and worktree intact while termination is uncertain. The helper checks elapsed time when called and never kills a worker itself.

Reopen the same local SQLite file with `status RUN` after interruption. Check its decision log, candidate path and snapshot, and active claims. Resubmit a known terminal report with `finish`. Identical settled reports are safe to resubmit. If you have confirmed the worker is stopped (or was never started) and cannot prove its result, use `recover RUN CLAIM_ID --stopped`. This records a blocker and never replays work. Escalate an unreachable worker without claiming it stopped. Keep the checkpoint, candidate, and evidence until reconciliation is complete.
