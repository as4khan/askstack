# Engineering principles

1. **Understand the outcome.** Inspect the project and resolve questions the sources can answer. Ask for a decision when the answer materially changes scope or behavior. Use the project's own vocabulary and preserve hard-to-reconstruct decisions.
2. **Model the problem at its boundary.** Define the domain state and public interfaces before introducing new paths through the code. Validate outside inputs where they enter. Keep each module's public interface small enough to explain and test.
3. **Change the smallest useful slice.** Prefer existing interfaces and remove duplication or dead weight where it simplifies the requested change. Use vertical slices that can each be verified. Design retried operations to converge safely.
4. **Prove the result through observable behavior.** Agree on the meaningful verification surface. Capture a failing reproduction for a defect when practical, narrow the cause with evidence, and rerun the original check after fixing it. Report evidence gaps explicitly.
5. **Scale effort to risk.** Fast uses a focused check for reversible, local work. Standard records acceptance criteria and verifies behavior at a suitable boundary. Rigorous adds evidence for important decisions, dependency-aware work, and independent checks of the result when stakes warrant them.
6. **Keep coordination and context small.** Delegate work that can be scoped independently and assign one writer per overlapping area. Pass goals, source pointers, and expected evidence. For work that moves between sessions, leave a checkpoint and confirm mutable state before continuing.
7. **Verify the candidate being delivered.** Tie evidence to the artifact checked and rerun affected checks after material changes. When reviewing independently, check intended behavior and local standards as separate questions. Convert recurring mechanical misses into deterministic checks when they earn their upkeep.

These principles synthesize the findings from the [upstream research](../docs/research/milestone-1.0/README.md). [Source attribution](../ATTRIBUTION.md)
