---
name: astack-verify
description: Verify acceptance criteria and repository checks with reproducible evidence. Use to validate a candidate, demonstrate runtime behavior, or confirm completion of a change.
---

# Verify the candidate

1. Identify the candidate revision or working-tree state and the approved acceptance criteria. For each criterion, choose the public surface, setup or inputs, and expected outcome. If criteria are missing, list the acceptance gap and still run relevant repository checks.
2. Find applicable build, type-check, lint, and test commands in repository instructions, manifests, and CI. Run the relevant commands from their documented working directories, using the project's setup. Exercise the feature through its actual entry point when possible. A build, type check, or passing unrelated suite proves only the check it ran. Use safe, authorized inputs and environments.
3. Capture the command or reproducible steps, setup, outcome, and relevant output or artifact. Compare observed behavior with the criterion and confirm that the expected test or workload ran. Rerun affected checks after material edits. Use the optional [single-command runner](scripts/run_check.py) to capture exit codes and check expected stdout for short, noninteractive commands.
4. Report each check and acceptance criterion as **passed**, **failed**, **skipped**, or **blocked**. Include the evidence, the reason for any check that did not pass, and a pointer to the relevant requirement. Use the [report template](assets/report.md) when a persistent record is useful. A pre-existing failure still failed. Keep any genuinely proven baseline context alongside it.

| Status | Evidence |
| --- | --- |
| Passed | The intended check ran on this candidate and the result met its expectation. |
| Failed | The check ran and observed a failure or a mismatch. |
| Skipped | The check was deliberately omitted. State the reason, including any approved scope exception. |
| Blocked | A concrete prerequisite, permission, or inconclusive result prevented meaningful verification. State what is missing and any weaker evidence obtained. |

Mark acceptance verified only when the approved criteria are known and every required, in-scope criterion and required check has passed with evidence for this candidate. Record explicit scope exceptions separately. Report remaining blockers, including unavailable criteria, or failures if this condition is unmet.
