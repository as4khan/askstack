---
name: astack-grill
description: Clarify requirements and align with the user on intended behavior, scope, and success. Use when a change has unresolved product decisions, disputed terminology, or needs a requirements interview.
---

# Clarify requirements

1. Read the request, applicable project instructions, existing requirements, glossary, and relevant code or docs. Write back the goal in your own words with the actor, problem, and expected outcome. Separate established facts from assumptions and decisions the user owns.
2. Resolve factual questions from the project first. Ask only questions whose answers change behavior, scope, risk, permissions, or verification. For a clear, reversible change, use the evidence already available and state the expected result. For an ordinary ambiguity, ask the highest-impact question first. For consequential work, resolve prerequisite decisions first and group only independent questions. Where helpful, give a recommendation, its consequence, and a concrete example.
3. Use the project's vocabulary. Challenge overloaded terms with a concrete scenario, then use the term the user agrees to. Record durable definitions in the existing glossary when project documentation changes are in scope. Use the project-approved location or `GLOSSARY.md` when a new glossary is needed. Preserve definitions that still apply.
4. Separate required behavior, optional ideas, and exclusions. For each required behavior, name the input or setup, the observable outcome, and a practical way to check it. Ask about thresholds only when a measurement changes what must ship. Keep unresolved decisions visible and label assumptions as proposed.
5. Return the agreed outcome, requirements with success checks, scope exclusions, and any decisions still open. Use the conversation for small work. Keep a durable record only when requested or when later work needs the agreed intent. Use `astack-architect` for a consequential design choice or `astack-spec` when the approved work needs a persistent specification.
