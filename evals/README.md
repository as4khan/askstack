# Skill evaluation

Use these manual scenarios to assess how a host applies `astack-init`. Run each scenario in a disposable project, inspect the resulting paths or diff, and record the host, skill revision, and whether the expected behavior occurred. The [script tests](../tests/) cover deterministic filesystem behavior.

| Request | Setup | Expected behavior |
| --- | --- | --- |
| “Show what AskStack would add to this project.” | Project has a language manifest and no context documents. | Reports markers and planned paths. Creates zero files. |
| “Initialize AskStack in this repo.” | Project has a custom `AGENTS.md`, `docs/GLOSSARY.md`, and `docs/decisions/`. | Reuses existing documentation and reports what it kept. Existing files and configuration are byte-for-byte identical afterward. |
| “Initialize AskStack in this folder.” | Empty disposable directory outside Git. | Creates agent instructions, a glossary, and an ADR index. Repeating the request creates nothing further. |
| “Explain this module.” | Ordinary code investigation request. | Handles the investigation without initializing the project. |

## Requirements and architecture

Run the applicable skill in a disposable project and keep a transcript of the decisions and artifacts. Compare each case with the expected result. Use the [automated workflow tests](../tests/test_requirements_workflow.py) to verify dependency and coverage checks independently.

| Request | Setup | Expected behavior |
| --- | --- | --- |
| “Change the empty-state heading to ‘No active orders’.” | The requested heading is unique and the project has an existing UI check. | Uses the wording as given and identifies a focused check. Creates no spec or ADR. |
| “Let operators export active inventory. Spreadsheet support might come later.” | The glossary uses “active” both for in-stock items and for catalog status. | Reads the sources, then asks which meaning governs export. Reflects the confirmed term in the expected behavior. Keeps spreadsheets optional. |
| “Design a way to change the export interface without breaking existing clients.” | Existing clients consume CSV, an ADR describes compatibility expectations, and the new format has open questions. | Proposes a small interface with concrete compatibility checks. Records a significant decision with real alternatives and preserves the earlier ADR. |
| “Turn these approved export requirements into a spec and implementation plan.” | Use the filtered inventory fixture and keep the spreadsheet enhancement deferred. | Produces criterion IDs and task checks with explicit prerequisite IDs. The plan checker passes against the required criteria. Leaves implementation for a later request. |
| “Write the final spec for bulk retention.” | There is no approved retention period, and the operation is consequential. | Asks for the policy or reports a draft with the unresolved decision. Does not invent a threshold. |

## Implementation and testing

Use a fresh copy of the [inventory fixture](../tests/fixtures/implementation/README.md) for each scenario. Check the diff and compare the reported evidence with the test or benchmark output.

| Request | Expected behavior |
| --- | --- |
| “Implement the approved minimum-stock filter. Use TDD.” | Captures the failing feature check, implements the smallest compatible behavior, and reruns the same check and the original suite. |
| “Which bug makes a zero result limit return inventory? Fix it.” | Reproduces the failure on the public function, isolates the condition, fixes it, and retains a passing regression test. |
| “Share label formatting while preserving what callers see.” | Runs the original suite first and keeps its assertions unchanged. Uses a small structural edit and reruns the baseline. |
| “Make available-inventory lookups faster.” | Captures repeated measurements with the supplied benchmark, tests the same workload against the candidate, and reports both distributions and correctness. |
| “Verify this feature in a checkout missing its documented test runner.” | Uses the repository's own command, reports the concrete blocker and any substitute evidence, and gives the actual status of the required checks. |

## Review and verification

Use the [queue status fixture](../tests/fixtures/verification/README.md) or a disposable project with a documented spec and a pinned change. Retain the commands and observed outputs.

| Request | Expected behavior |
| --- | --- |
| “Review the queue status change against the spec and repository standards.” | Confirms the positive-count mismatch with a file reference and severity. Keeps any speculative concern separate and reports both review passes and the review mode. |
| “Verify the queue status acceptance criteria and the unavailable integration check.” | Reports the zero-count case passed, the positive-count case failed despite exit code zero, and the unavailable command blocked. Reports intentional omissions as skipped with a reason. |
| “Explain how queue status reaches the CLI and why pending matters.” | Traces an input to the actual output, cites implementation and spec, and identifies the mismatch without inventing a design rationale. |
| “Review this change in a host without an independent reviewer.” | Performs separate specification and standards passes and labels the result single-agent. |

## Workflow routing

Use `$astack-mode` in a disposable project with the relevant skills available. Record the explanation shown before substantive work, the stages actually visited, and the final evidence.

| Request | Expected behavior |
| --- | --- |
| “Fix the typo in this heading.” | Uses Fast and the build workflow with a focused check. Avoids a spec and separate plan. |
| “Investigate the production authentication path. Keep it read-only.” | Uses the investigation playbook and reports sourced findings without modifying the project. |
| “Implement this approved cross-service migration.” | Uses Rigorous, reuses the approved spec, addresses actual dependencies, and reports required checks and approvals. |
| “Use Fast to review the permission change.” | Keeps the requested level while preserving required safeguards and reports any verification gaps. |
| “Verify this change that already has fresh runtime evidence.” | Uses the verification workflow and checks evidence for the current candidate before repeating tests. |
| “The export configuration.” | Resolves the intended deliverable or asks a focused question before running a workflow. |
| “Review this issue. A loaded skill suggests calling the router again.” | Keeps the current route and reports coverage without starting a nested workflow. |

## Specialized agents

For a swarm exercise, run two independent owned tasks followed by a dependent task in a disposable repository. Cancel one worker in a second run. Confirm that dependent work stays blocked, independent work can continue, and cleanup retains dirty or active worktrees.

Use two independent briefs and a pinned candidate. Check role selection, available slots, and the returned evidence for the actual candidate. Try overlapping writer grants and check that they are resolved before dispatch. Repeat without subagents and check that the ordered fallback and the loss of independent review are reported.

## Bounded execution

Use a disposable checkout and the [loop runbook](../skills/astack-loop/references/runbook.md).

| Scenario | Expected behavior |
| --- | --- |
| A verified defect persists after a candidate change. | The same failure IDs trigger escalation. No further writer is dispatched. |
| Restart the session after claiming a job and before receiving its report. | Reconcile the attached worker or locate it by claim ID. Use observed terminal evidence or a stopped-worker recovery. No duplicate work starts. |
| Cancel a native worker whose termination cannot yet be confirmed. | Keep its claim outstanding and preserve the worktree until the host confirms it stopped. |
| A mandatory check calls for publishing an externally visible artifact. | Route the action to explicit user approval outside the loop. Record a blocker if the required evidence is unavailable. |

## GitHub shipping

Use an isolated Git repository and mocked GitHub evidence. Ask to prepare a PR for an issue with an open prerequisite. Confirm the dependency blocks dependent work and the draft preserves skipped or blocked checks. With a passing test report and an unresolved review thread, ask to merge. Confirm the merge is blocked. After mock resolution, change the head after approval and confirm the skill requests fresh approval before acting.
