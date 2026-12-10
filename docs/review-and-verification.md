# Review and verification

| Skill | Use it to | Completion |
| --- | --- | --- |
| [`astack-review`](../skills/astack-review/SKILL.md) | Review a pinned diff against the specification and repository standards, including maintainability and security. | Both review passes have results or explicit coverage gaps. Each confirmed finding has severity, a file reference, and evidence. Unverified concerns are visible separately. |
| [`astack-verify`](../skills/astack-verify/SKILL.md) | Run relevant repository checks and exercise the acceptance criteria through their normal entry points. | Acceptance is verified when all in-scope required criteria and checks passed against the identified candidate. Failures or evidence gaps are reported with the reason. |
| [`astack-teach`](../skills/astack-teach/SKILL.md) | Explain how an implementation works and why the important decisions were made. | The explanation follows a concrete path, cites source and decisions, and makes any inference clear. |

For independent review, give each reviewer the same pinned candidate but a separate Specification or Standards brief. The lead checks material findings and reruns relevant evidence. A single reviewer can perform the same two passes in order and report that setup. Severity describes the consequence of a confirmed finding. For a concern that still needs evidence, state the condition that would make it material and how to check it.

## Verification evidence

Use the target repository's documented build, type check, lint, and test commands where they apply. Exercise the actual runtime surface when the criterion is about behavior. Match each criterion to an observed outcome and record the candidate, environment, and command or manual steps. Use the [verification report template](../skills/astack-verify/assets/report.md) to save this evidence.

| Status | Example |
| --- | --- |
| Passed | The intended tests ran and passed, or the observed runtime result matched the expected result. |
| Failed | A test failed or a CLI produced a different value, even with a zero process exit. |
| Skipped | The check was deliberately omitted with a stated reason, such as a browser test on a CLI-only change. |
| Blocked | A tool, fixture, access permission, or meaningful outcome was unavailable. |

## Single-command runner

The optional standard-library runner takes an explicit command after `--` and emits one JSON record with its working directory, arguments, actual exit code, output, status, and reason. Use `--expected-stdout FILE` for exact output comparison, with CRLF normalized to LF. The expected file path is relative to `--cwd` unless absolute. Otherwise, the runner records the command result. The caller still needs to establish that the intended test or workload actually ran.

```sh
python skills/astack-verify/scripts/run_check.py AC-01 --cwd tests/fixtures/verification --expected-stdout ready.txt -- python status.py 0
```

The runner exits `0` for passed, `1` for failed, `2` for blocked, and `3` for skipped. The JSON record keeps the child's exit code separate. Invalid runner arguments produce a usage error rather than a check record. An explicit `--skip REASON` records the decision without starting a child. Use the runner for short, noninteractive commands with bounded output. An optional `--timeout` applies to the direct child. For shell pipelines or checks that supervise their own subprocesses, run the repository command directly and record the same evidence. Redact sensitive command arguments and output before sharing a report.

The [queue status fixture](../tests/fixtures/verification/README.md) demonstrates all four statuses. The [workflow tests](../tests/test_verification_workflow.py) also cover a nonzero child exit and missing inputs. The [manual evals](../evals/README.md#review-and-verification) cover how a host applies the skills.

## Upstream mapping

| AskStack skill | Adapted methods |
| --- | --- |
| `astack-review` | Gather findings independently when possible, rerun evidence before confirming issues, and keep Specification and Standards coverage distinct. [pstack Interrogate](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/interrogate/SKILL.md) [Pocock code review](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/code-review/SKILL.md) |
| `astack-verify` | Verify against the actual artifact and preserve before-and-after observations where relevant. [pstack Prove It Works](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/principle-prove-it-works/SKILL.md) [Pocock PR evidence](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/engineering/pr/SKILL.md) |
| `astack-teach` | Explain the goal in the reader's terms, then work through an example at the right level for them. [pstack playback](https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/pstack/skills/in-your-own-words/SKILL.md) [Pocock Teach](https://github.com/mattpocock/skills/blob/9169c92c5e536f285f006f878095963b4afc675e/skills/productivity/teach/SKILL.md) |
