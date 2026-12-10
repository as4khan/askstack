# Core framework

Milestone 1.1 establishes the repository conventions, a portable initialization skill, and local validation. The [Milestone 1.0 research](research/milestone-1.0/README.md) grounds the principles and describes Fast, Standard, and Rigorous as levels of evidence and coordination.

Milestone 1.2 applies these principles in the [requirements and architecture workflow](requirements-and-architecture.md). Its four standalone skills produce decisions, specifications, and plans for later implementation.

Milestone 1.3 adds the [implementation and testing workflow](implementation-and-testing.md) for building approved features, TDD, debugging, refactoring, and performance work. The skills use the target repository's checks and report the evidence they obtain.

Milestone 1.4 adds the [review and verification workflow](review-and-verification.md) for reviewing specifications and standards, verifying acceptance, and explaining a design and its evidence.

Milestone 1.5 adds [`astack-mode`](workflow-routing.md) as the primary entry point. It selects a task workflow and execution level, accepts explicit overrides, and limits work to a finite set of applicable stages.

Milestone 1.6 adds [global installation](installation.md) with explicit apply, ownership validation, and a previous-version snapshot for rollback.

Milestone 2.0 adds [specialized agents](../agents/README.md) with native Codex profiles, structured delegation and verification, and a sequential fallback.

Milestone 2.1 adds [parallel task execution](swarm.md) with dependency ordering, isolated worktrees, checked patch integration, and protected cleanup.

Milestone 2.2 adds a [bounded execution loop](execution-loop.md) with checkpointed implementation, testing, review, and verification.

Milestone 3.0 adds [GitHub shipping and CI](github-shipping.md) with read-only preflight, approval-gated writes, and required check and review inspection.

## Layout

| Directory | Purpose |
| --- | --- |
| [skills/](../skills/) | Portable skill bundles, each with a `SKILL.md` and any needed scripts, assets, or references. |
| [agents/](../agents/README.md) | Role definitions, native Codex profiles, and setup guidance. |
| [playbooks/](../playbooks/README.md) | Conventions for reusable written task workflows. |
| [principles/](../principles/README.md) | Engineering principles shared across tasks and execution levels. |
| [templates/](../templates/README.md) | Index for reusable skill, specification, ADR, and task templates. Workflow templates travel with the skill that uses them. |
| [scripts/](../scripts/) | Repository-level tooling, including skill validation. |
| [tests/](../tests/) | Deterministic tests of scripts and their filesystem behavior. |
| [evals/](../evals/README.md) | Scenarios for evaluating how a host applies skill instructions. |
| [docs/](.) | User guides, research, and project documentation. |

## Project initialization

`astack-init` reports the closest enclosing Git root. It recognizes both a `.git` directory and the `.git` file used by linked worktrees. Outside Git, the supplied directory is the root. Omit the directory to start from the current working directory. The discovery report identifies common project and build markers by path. It reads repository-local Codex instruction settings when needed and runs no project commands.

| Project context | Files used |
| --- | --- |
| Agent instructions | Keep an existing `AGENTS.override.md` or `AGENTS.md`, or a file listed in the repository's `.codex/config.toml` under `project_doc_fallback_filenames`. Otherwise, create `AGENTS.md` linking to project documentation. [Codex instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md#customize-fallback-filenames) |
| Glossary | Reuse `GLOSSARY.md` or `docs/GLOSSARY.md`. Create `GLOSSARY.md` if both are absent. |
| Architecture decisions | Reuse the first existing directory in this order: `docs/adr/`, `docs/adrs/`, `docs/decisions/`, `adr/`, `adrs/`. If none exists, create `docs/adr/README.md`. An empty `docs/adr/` can also be initialized on retry. |

The preview makes zero writes. Initialization creates files exclusively and reports created and kept paths. It leaves project configurations, existing instruction files, and existing decisions in place. When instructions use a name configured outside the repository or a different host convention, pass `--keep-instructions "<project-relative file>"` to keep that file active.

Conflicting paths or destinations that resolve outside the project raise an error. If initialization is interrupted between files, rerun it to create any remaining files. Keep project-specific commands and domain terms in the project's own documentation, and use the [ADR template](../templates/adr.md) for individual decisions. For a project with a different documentation layout, keep its existing conventions and adjust the newly generated pointers.

## Versions and attribution

The [VERSION](../VERSION) file holds the single repository version in `MAJOR.MINOR.PATCH` form. Milestone numbers identify project scope and are independent of releases. Record user-visible changes under `Unreleased` in the [changelog](../CHANGELOG.md). At release time, update `VERSION`, add the release heading, and move the relevant entries. API, CLI, skill behavior, and documented file-layout changes all count when assessing compatibility. [Semantic Versioning](https://semver.org/)

Keep source URLs, revisions, and reuse notes in [ATTRIBUTION.md](../ATTRIBUTION.md). Preserve applicable copyright and permission text if source material is incorporated or redistributed.
