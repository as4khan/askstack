# Swarm runbook

## Prepare and run

Use a clean Git checkout with a commit and a new run directory outside it. Keep the run directory under the lead's control. Save the approved task graph as a JSON array. Each task needs `id`, `goal`, `depends_on`, and `write_paths`. Use exact repository-relative filenames, not patterns. An empty write list is read-only. Overlapping grants require a dependency path. Add relevant spec and check pointers in each goal or extra input fields.

```json
[
  {"id":"A","goal":"Implement and test the parser","depends_on":[],"write_paths":["parser.py"]},
  {"id":"B","goal":"Implement and test output formatting","depends_on":[],"write_paths":["output.py"]},
  {"id":"C","goal":"Wire parser to formatter and test the CLI","depends_on":["A","B"],"write_paths":["main.py"]}
]
```

Run the bundled helper from the source checkout to initialize, passing `init RUN GRAPH --jobs N`. The default job cap is one. Run `next RUN --slots N` with currently available native host slots, after counting active children. With no slots or an omitted slot value it provisions one worktree for sequential work. A new batch waits until the current batch is terminal. The helper prepares worktrees and records state. The primary session dispatches through native tools.

## Finish and integrate

When a worker has stopped, the lead submits `finish RUN REPORT.json`. Include the reported `id`, `baseline` from `next`, a short `summary`, `status` (`complete`, `failed`, `cancelled`, or `timed_out`), and `checks` with `command`, `status`, and observed `evidence`. Failure or cancellation may have no checks. A completed result needs passing evidence and no failed or blocked checks. A skipped check needs a reason. Confirm evidence before submitting the report.

The lead is the only integration writer. The helper stages the worker's changes in that worker's detached worktree, derives the patch against its starting index snapshot, checks actual file ownership, and uses Git's index-aware apply check and apply in a separate detached integration worktree. The integration index is the ordered cumulative result. A successor receives that result only after all its prerequisites integrate. A failure blocks transitive dependents while independent work can continue. There is no automatic retry or conflict resolution.

Check `status RUN` for the aggregate. Use `cleanup RUN` after writers stop. Cleanup removes only clean task worktrees with unchanged detached baselines and retains dirty worktrees, including ignored files. It always keeps the integration worktree and its staged result. Inspect or recover retained work before removing it yourself.

## Compare alternatives

When alternatives would edit the same files, start separate runs at the same source revision. Give candidates the same brief and decide evaluation criteria first. Use independent reviewers on the candidate results when available. Compare actual checks, trade-offs, and unresolved risks. Adopt one candidate explicitly, and rerun verification after any manual synthesis. Keep alternatives and incomplete output available for inspection.
