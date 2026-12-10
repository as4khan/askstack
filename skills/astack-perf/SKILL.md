---
name: astack-perf
description: Benchmark a representative workload and improve a measured bottleneck. Use for optimization work or performance regressions where speed, resource use, or throughput must be measured.
---

# Measure and improve performance

1. Define the operation, user-relevant metric and unit, workload, and intended improvement when one is specified. Prefer the target repository's benchmark or a representative safe workload. Record build mode, runtime, inputs, concurrency, and cache or warmup conditions that could affect comparisons. Check that the work and outputs are correct.
2. Capture repeated baseline measurements before editing. Summarize the typical result and spread. For a short stable benchmark, five samples after warmup are a practical starting point. Profile separately from timed runs to locate the limiter and choose one hypothesis. If you cannot establish a comparable baseline, explain what is missing and avoid claiming an improvement.
3. Target the measured limiter with the smallest change. Rerun correctness tests and benchmark the same workload with the same setup. Alternate baseline and candidate measurements when drift might affect the result, and change one variable at a time where practical. Check that the benchmark still executes and consumes the intended work.
4. Compare like-for-like results, including errors, sample variation, and relevant trade-offs such as extra memory. Check the actual user path where feasible. Report a local microbenchmark at its own scope. Treat differences within observed noise or measurements made under different conditions as inconclusive. Keep the optimization only when the evidence supports it.
5. Report the commands, workload, units, before-and-after summaries, correctness results, and any blockers or limits on the conclusion.
