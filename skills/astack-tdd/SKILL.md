---
name: astack-tdd
description: Build behavior test-first with red, green, and refactor cycles. Use when the user asks for test-driven development or a change needs a focused new behavior or regression test.
---

# Develop test-first

1. Choose one observable behavior and the smallest public surface that exposes it. Find the target repository's focused test command and reuse its conventions. Use known inputs and independent expected results. Stub external dependencies at their boundary only when needed, and keep tests resilient to internal reorganization.
2. **Red.** Write one test for the next behavior and run it before changing production code. Verify that it fails because the observable behavior is missing or wrong. If it passes already, preserve the existing behavior and select a check that exposes the real gap. Fix any broken fixture, environment, or unrelated test failure before counting a red result.
3. **Green.** Make the smallest production change that satisfies the requirement. Rerun exactly the same failing check and then the nearby tests. Keep existing valid inputs and failure paths working.
4. **Refactor.** With the new and existing checks green, simplify the touched code and tests where there is a clear benefit. Rerun the same checks after structural edits. Use `astack-refactor` for a larger behavior-preserving change. Repeat for the next independently verifiable slice.
5. Report the failure you observed, the passing rerun, and any remaining gaps. When a failure cannot be observed safely or reliably, explain the blocker and use the nearest meaningful check without claiming a complete test-first cycle.
