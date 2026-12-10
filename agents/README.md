# AskStack agents

The six [Codex profiles](codex/) reuse existing skills. The primary session follows the [delegation protocol](../skills/astack-mode/references/delegation.md) for briefs, ownership, capacity, and reporting.

| Role | Input | Permission and result |
| --- | --- | --- |
| `astack-orchestrator` | Routed goal, ready work and capacity, or reports | Read-only coordination. Returns briefs or reconciled evidence. The primary session spawns and integrates. |
| `astack-architect` | Requirements, interfaces, glossary, and ADRs | Edits assigned Markdown documentation only. Returns design choices, trade-offs, and gaps. |
| `astack-developer` | Approved scope, baseline, files, and acceptance criteria | Edits assigned files only. Returns patch scope, checks, and blockers. |
| `astack-tester` | Pinned candidate, criteria, and commands | Leaves project files unchanged. Returns reproducible verification evidence. |
| `astack-reviewer` | Baseline, pinned candidate, spec, and standards | Read-only. Returns findings by severity with file references, concerns, and coverage gaps. |
| `astack-researcher` | Scoped question, sources, and revision | Read-only. Returns cited evidence, inferences, and unresolved questions. |

## Native Codex setup

Copy the TOML profiles to `.codex/agents/` in the project or `~/.codex/agents/` for personal use. Compare filenames and declared names with any existing profiles first. Load AskStack skills using the [installation guide](../docs/installation.md). The skill installer manages skill files only.

By default the profiles let Codex resolve model and effort. Codex considers explicit spawn values, then `agents.default_subagent_model` and `agents.default_subagent_reasoning_effort`, then parent settings. A profile's top-level `model` or `model_reasoning_effort` overrides the corresponding resolved value. Set `agents.max_concurrent_threads_per_session` in `config.toml` if you need an explicit limit. Use models and efforts your host supports. AskStack uses the existing Codex provider. [Codex custom agents](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents)

Codex inherits the parent's sandbox, approval settings, provider, and MCP servers. Read-only roles rely on instructions. Use a read-only parent when read-only access must be enforced. An isolated snapshot can confine the side effects of checks that need writes. The parent checks actual changes before integration. [Codex subagent permissions](https://learn.chatgpt.com/docs/agent-configuration/subagents)
