# Queue status verification fixture

This fixture describes the [CLI's approved behavior](spec.md). The implementation has a deliberate defect on positive counts. Run these examples from the AskStack checkout. The third command refers to an executable intentionally absent from the fixture.

```sh
python skills/astack-verify/scripts/run_check.py AC-01 --cwd tests/fixtures/verification --expected-stdout ready.txt -- python status.py 0
python skills/astack-verify/scripts/run_check.py AC-02 --cwd tests/fixtures/verification --expected-stdout pending.txt -- python status.py 2
python skills/astack-verify/scripts/run_check.py integration --cwd tests/fixtures/verification -- ./absent-runner
python skills/astack-verify/scripts/run_check.py browser --skip "The fixture exposes a CLI only"
```

| Check | Expected status | Evidence |
| --- | --- | --- |
| AC-01 | Passed | The actual stdout matches `ready.txt`. |
| AC-02 | Failed | The CLI exits successfully but reports ready. `pending.txt` is the approved output. |
| Integration | Blocked | The command could not be started because the executable is unavailable. |
| Browser | Skipped | The CLI has no browser surface. |

The first two checks use the same runtime path and different inputs. A zero exit code in AC-02 establishes only that the CLI process completed.
