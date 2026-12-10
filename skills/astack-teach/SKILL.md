---
name: astack-teach
description: Explain an existing implementation and the architectural decisions behind it. Use for walkthroughs, onboarding, or questions about why a design works the way it does.
---

# Explain an implementation

1. Identify the question and the reader's context from the request. Read the relevant source, callers, glossary, tests, and ADRs. State the result or design in the reader's terms. Separate documented rationale from an inference or an unanswered question.
2. Trace one concrete input from the public entry point through the important boundaries to its result. Explain which module owns each decision, what state or invariants matter, and where failures surface. Adjust depth to the reader. Link to the files and lines that make the explanation independently checkable.
3. For a meaningful architectural choice, explain the problem, the trade-off recorded in the ADR or other primary source, and the consequence for real callers. Where useful, walk through what would change under an alternative or give the reader a small exercise. Use an existing test, runtime demonstration, or verified artifact when it makes the explanation clearer.
4. Finish when the reader has a grounded account of how the requested path works and why the important decisions matter. Point to checks or source evidence and mark any rationale or behavior still uncertain. Keep the explanation read-only by default.
