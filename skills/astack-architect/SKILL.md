---
name: astack-architect
description: Design domain models, public interfaces, and cohesive modules around agreed requirements. Use for changes that affect architecture, module boundaries, or significant design decisions.
---

# Design the architecture

1. Trace the existing callers, data, and constraints. Read applicable ADRs and the glossary. Identify the change in behavior and the smallest boundary it crosses. Resolve code questions through the source. Raise unresolved product decisions before choosing a design that depends on them.
2. Model domain terms, state, and invariants before drawing module boundaries. Name inputs and results using the glossary. Walk through a representative case and a consequential edge case. Record newly agreed, durable terms in the existing project glossary or create one in the agreed location when in scope.
3. Prefer an existing interface that can express the new behavior cleanly. Keep rules that change together in one cohesive module with a small public surface. Describe what callers supply and observe, the ownership of data and mutations, failure behavior, and what the module validates at its boundary. Tie verification to that public surface.
4. For a clear local extension, describe the intended shape briefly. For a contested or hard-to-reverse choice, compare feasible options against the actual constraints. Recommend the simplest one that covers the requirements and name its trade-offs. If a concrete experiment can resolve a design question, name the smallest check and run it when in scope. Leave high-impact unresolved choices explicitly open.
5. Write an ADR for a significant decision with meaningful alternatives, lasting consequences, or an explanation future maintainers will need. Reuse the project's ADR format or the [ADR template](assets/adr.md). Use the existing decision directory or `docs/adr/`, and give a new decision a distinct filename. Mark proposals as proposed and decisions as accepted only when confirmed. Link earlier decisions and preserve their history.

Return the recommended design, affected interfaces, verification seams, and any glossary or ADR paths changed. For small, easily reversible design choices, a short explanation is enough.
