---
name: astack-build
description: Implement approved features in small verified increments. Use when building from an agreed request, specification, or implementation plan.
---

# Build an approved feature

1. Read the approved criteria, relevant ADRs, and the local code and tests. Follow explicit task prerequisites and identify the first independently verifiable slice. A small, clear request can supply its own acceptance check. Ask only about unresolved decisions that would change the behavior or scope.
2. Use the [verification guide](references/verification.md) to find the target project's commands and capture a relevant baseline. Map each slice to its observable acceptance criterion and affected public interface. Consider callers, persisted data, defaults, and failure paths when they are part of the existing contract.
3. Implement one slice at a time. Use `astack-tdd` when a slice benefits from a new behavior test, especially when the test can demonstrate the missing behavior. Reuse the target project's patterns. Keep optional features, unrelated cleanup, and speculative abstractions outside the change.
4. Run the slice's focused check and address failures before moving to the next dependent slice. Before finishing, review the diff for scope, exercise the feature through its normal entry point, and run the applicable broader checks from the verification guide.
5. Report the implemented criteria, commands actually run, results, and any blockers or unverified behavior. Keep a partially completed plan explicit if a required slice remains blocked.
