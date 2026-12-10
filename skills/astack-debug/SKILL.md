---
name: astack-debug
description: Reproduce defects, isolate their root cause, and verify a regression fix. Use when behavior is wrong, failing, intermittent, or unexpectedly changed.
---

# Diagnose and fix a defect

1. Pin the symptom, expected behavior, inputs, environment, and affected surface. Run the smallest available reproduction on that surface before editing. Reuse the repo's tests or tools and preserve the original reproducible case. For intermittent failures, keep the seed, repeat count, or relevant conditions. Redact sensitive data from captures.
2. Reduce the reproduction without losing the symptom. Trace the observed path, rank credible causes, and run the cheapest discriminating check for one hypothesis at a time. Use minimal instrumentation when necessary. Establish the first incorrect state or contract and explain how the evidence connects it to the symptom.
3. If you cannot reproduce the defect, record what you tried and why the matching surface is unavailable. Continue with a safe substitute or further diagnosis. Identify any remaining uncertainty before attempting a fix and avoid changing behavior on speculation.
4. For a confirmed defect, add a regression test that would catch it through the affected public interface. Use `astack-tdd` for the red-to-green loop. If an automated reproduction is impractical, preserve an executable reproduction or precise manual check and explain the gap. Fix the root cause with a scoped change.
5. Rerun the original reproduction and the regression using the same conditions, then run relevant neighboring checks. Remove temporary instrumentation. Report the cause, the observed before-and-after behavior, and any remaining coverage or environment blockers.
