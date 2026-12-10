---
name: astack-refactor
description: Improve module structure and reduce complexity while preserving observable behavior. Use for behavior-preserving cleanup, reshaping interfaces between modules, or simplifying a tangled design.
---

# Refactor with a behavior baseline

1. Identify why the current structure makes a concrete change or operation harder. Read the callers and define the contracts to preserve, including output, order, errors, side effects, and compatibility where relevant. Run existing behavior checks first. Add a characterization test or replay when otherwise there is no reliable baseline.
2. Pick a smaller structure with cohesive responsibilities. Prefer removal and existing boundaries. Consider whether a new abstraction actually hides meaningful complexity. Use `astack-architect` for consequential boundary changes. Keep feature changes and fixes out of the refactor.
3. Move in small steps with an observable check after each one. Trace and update affected callers if moving private interfaces. Keep public compatibility and existing persisted behavior within the agreed contract.
4. Rerun the baseline and applicable broader checks. For higher-risk changes, compare old and new outputs or replay representative inputs on both. Investigate differences before proceeding. Report the concrete simplification and evidence about preserved behavior, including any gap in the baseline.
