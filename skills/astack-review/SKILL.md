---
name: astack-review
description: Review a defined change against its specification, repository standards, maintainability, and security requirements. Use for a diff, branch, patch, or pull request review.
---

# Review a change

1. Pin the baseline, candidate, and files in scope, including relevant untracked changes when reviewing a working tree. Check that the baseline resolves and the reviewable diff exists. Read the originating specification, repository instructions and standards, and relevant ADRs. Use agreed requirements from the request when they specify the behavior. Record any missing spec or baseline as a coverage gap.
2. Review **Specification** and **Standards** separately. In Specification, trace acceptance criteria, normal entry points, compatibility, failures, and scope omissions or additions. In Standards, cite repository rules, inspect maintainability against concrete caller or change costs, and check applicable security requirements at trust boundaries, including authorization, validation, sensitive data, and failure handling. Label heuristics without a concrete impact as concerns. Keep security review defensive and test intended safeguards in authorized environments.
3. When the host offers independent review and the scope benefits from it, give fresh reviewers the same pinned diff and source paths with separate Specification and Standards briefs. Ask for file references and reproducible evidence. Otherwise make two passes yourself with the same inputs, and identify the review as single-agent. Reconcile duplicates and validate material findings against the current candidate regardless of who found them.
4. Challenge suspected defects with a focused check at the affected surface when feasible. Confirm defects with observed behavior or a conclusive source trace that identifies the reachable inputs, outcome, and violated requirement. Record which evidence was used. Put plausible issues with missing evidence under **Unverified concerns**, along with the check or source needed to resolve them. Use `astack-verify` when available or run the applicable acceptance, build, type-check, lint, and test commands directly.
5. Report confirmed findings first, ordered by severity and marked Specification or Standards. Each includes the most relevant `path:line`, the triggering condition and impact, the source rule or requirement, evidence, and a focused remedy. For behavior that is missing, point to the relevant entry point. Report coverage gaps and unverified concerns separately.

| Severity | Impact |
| --- | --- |
| Critical | Confirmed severe compromise, broad data loss, or outage. |
| High | A key workflow, important compatibility contract, or significant safeguard breaks. |
| Medium | A bounded scenario fails or a standards breach causes material maintenance or reliability cost. |
| Low | A concrete localized issue with minor impact. |

The review is complete when each pass has a result, including no findings when appropriate, or an explicit coverage gap. Every confirmed item must have evidence and a file reference, with runtime results and open concerns reported.
