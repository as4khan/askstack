# AskStack

**A personal agentic engineering framework for building better software with AI.**

AskStack is a standalone, Codex-first collection of engineering skills, specialized agents, and reusable development workflows built by [Areeb Khan](https://github.com/as4khan).

I created AskStack to improve the way I develop software with AI across my personal and professional projects. Rather than repeatedly prompting coding agents to follow good engineering practices, I wanted a reusable framework that incorporates those practices directly into my development environment.

Inspired by [pstack](https://github.com/cursor/plugins/tree/main/pstack) and [Matt Pocock's Skills for Real Engineers](https://github.com/mattpocock/skills), AskStack combines established software engineering principles with agentic workflows, structured verification, and controlled automation.

The goal is not to generate more code. It is to build reliable, maintainable software while becoming a better engineer in the process.

## What AskStack provides

- **Intelligent workflow routing** — Selects appropriate engineering workflows based on task intent, complexity, and risk.
- **Requirements and architecture** — Clarifies requirements, establishes domain models, and turns ideas into actionable specifications.
- **Disciplined implementation** — Encourages test-driven development, root-cause debugging, incremental changes, and maintainable architecture.
- **Specialized agents** — Delegates bounded tasks to agents with clearly defined responsibilities.
- **Parallel execution** — Coordinates independent tasks while maintaining isolation and respecting dependencies.
- **Bounded correction loops** — Supports iterative implementation, review, and verification with explicit stopping conditions.
- **GitHub integration** — Supports structured development, pull requests, CI verification, and human-approved shipping.
- **Cross-project portability** — Shares engineering methodologies across repositories without making AskStack an application dependency.

## Engineering philosophy

AskStack is built around a few fundamental principles:

- Understand the problem before implementing the solution.
- Prefer simplicity over unnecessary abstraction.
- Verify behavior rather than trusting an agent's completion claims.
- Use multiple agents only when they provide meaningful value.
- Fix root causes instead of repeatedly treating symptoms.
- Preserve human control over consequential decisions.
- Match engineering effort to the complexity and risk of the task.

AI should amplify engineering judgment, not replace it.

## Getting started

### Prerequisites

- Git
- Python 3.11 or later
- Codex CLI
- PowerShell for global installation on Windows

The Python scripts use only the standard library.

AskStack is independent of its upstream inspirations. Neither the pstack plugin nor Matt Pocock's skills needs to be installed.

### 1. Clone AskStack

```powershell
git clone https://github.com/as4khan/askstack.git
cd askstack
```

### 2. Install globally

Preview the installation:

```powershell
.\install.ps1 -DryRun
```

Review the proposed changes, then follow the [global installation guide](docs/installation.md) to apply the installation.

Global installation makes AskStack available across your development repositories.

For a repository-only installation, place the complete required skill folders inside the target repository's `.agents/skills/` directory.

### 3. Open a project

Navigate to any existing development repository and launch Codex.

```powershell
cd path/to/project
codex
```

Invoke AskStack's primary entry point:

```text
$astack-mode

Describe the outcome you want to achieve.
```

AskStack selects an appropriate workflow and execution level based on your request.

## Execution levels

Not every engineering task requires the same amount of planning, verification, or agent coordination.

| Level | Intended use |
| --- | --- |
| **Fast** | Small, low-risk changes and straightforward fixes. |
| **Standard** | Regular feature development, debugging, and refactoring. |
| **Rigorous** | Complex implementations, architectural changes, and high-risk work. |

Execution levels help keep engineering effort proportionate to the task rather than introducing unnecessary overhead.

See [workflow routing and execution levels](docs/workflow-routing.md) for more information.

## Example workflows

### Implement a feature

```text
$astack-mode

Implement dark mode while preserving existing functionality.
Verify the implementation against the acceptance criteria.
```

### Fix a bug

```text
$astack-mode

Investigate and fix the reported authentication bug.
Identify the root cause and add regression coverage.
```

### Plan a development milestone

```text
$astack-mode

Break the proposed feature into independently verifiable
implementation tasks with clear acceptance criteria.
```

### Make a small change

```text
$astack-mode

Use Fast to fix the heading typo.
```

The primary entry point is [`astack-mode`](skills/astack-mode/SKILL.md). Individual skills can also be invoked directly when a specific workflow is needed.

## Initialize a project

AskStack can establish project-specific engineering documentation while keeping the shared framework separate from the application's source code.

From the AskStack checkout, substitute the target repository path in the following commands.

Preview initialization:

```powershell
python skills/astack-init/scripts/init.py "path/to/project" --dry-run
```

Create missing project documentation:

```powershell
python skills/astack-init/scripts/init.py "path/to/project"
```

When available in the host, you can also invoke [`$astack-init`](skills/astack-init/SKILL.md) directly from the target repository.

For existing projects, review the proposed changes and preserve project-specific conventions, architecture, and verification requirements.

## Documentation

### Framework and installation

| Resource | Description |
| --- | --- |
| [Core framework](docs/core-framework.md) | Framework architecture and repository organization. |
| [Installation](docs/installation.md) | Global installation, updates, and removal. |
| [Engineering principles](principles/README.md) | Shared principles that guide engineering decisions. |
| [Workflow routing](docs/workflow-routing.md) | Task classification and execution levels. |

### Engineering workflows

| Resource | Description |
| --- | --- |
| [Requirements and architecture](docs/requirements-and-architecture.md) | Requirements gathering, domain modeling, specifications, and planning. |
| [Implementation and testing](docs/implementation-and-testing.md) | Feature development, debugging, TDD, and refactoring. |
| [Review and verification](docs/review-and-verification.md) | Code review and evidence-backed acceptance checks. |
| [GitHub shipping and CI](docs/github-shipping.md) | GitHub operations and controlled software delivery. |

### Agentic engineering

| Resource | Description |
| --- | --- |
| [Specialized agents](agents/README.md) | Agent responsibilities and native Codex configuration. |
| [Parallel execution](docs/swarm.md) | Task delegation, dependencies, and isolated execution. |
| [Execution loops](docs/execution-loop.md) | Bounded correction loops and checkpoint recovery. |
| [Skill authoring](docs/authoring-skills.md) | Creating and maintaining reusable engineering skills. |

### Project development

| Resource | Description |
| --- | --- |
| [Upstream research](docs/research/milestone-1.0/README.md) | Research and architectural decisions behind AskStack. |
| [Upstream attribution](ATTRIBUTION.md) | Acknowledgment of upstream implementations and methodologies. |
| [Changelog](CHANGELOG.md) | Framework development history. |

## Development and validation

Validate the skill definitions:

```powershell
python scripts/validate_skills.py
```

Run the automated test suite:

```powershell
python -B -m unittest discover -s tests -v
```

Changes to the framework should preserve existing functionality, maintain upstream attribution, and be supported by appropriate verification evidence.

## Future direction

AskStack is an ongoing personal engineering project. Its development is focused on improving the reliability, efficiency, and adaptability of AI-assisted software development.

Future areas of exploration include:

- Reproducible agent evaluations and benchmarking.
- Token consumption and resource optimization.
- Evidence-driven workflow improvements.
- Feedback-driven skill development.
- Support for additional coding agent platforms.

The framework is intended to evolve through practical experience across real software projects.

## Acknowledgments

AskStack draws inspiration from two excellent open-source engineering skill collections:

- [pstack](https://github.com/cursor/plugins/tree/main/pstack) — Engineering rigor, agent orchestration, verification, and autonomous workflows.
- [Matt Pocock's Skills for Real Engineers](https://github.com/mattpocock/skills) — Requirements alignment, domain modeling, software architecture, and disciplined development.

Their work provides a foundation for many of the engineering methodologies incorporated into AskStack.

See [ATTRIBUTION.md](ATTRIBUTION.md) for additional details.

## Author

Created and maintained by [Areeb Khan](https://github.com/as4khan).

AskStack is both a practical development framework and a personal exploration of AI engineering, agent orchestration, context engineering, and reliable software automation.

**Build intentionally. Verify everything. Keep improving.**