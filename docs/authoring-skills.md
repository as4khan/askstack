# Author an AskStack skill

Use one directory under `skills/` per workflow, named `astack-<action>` in lowercase kebab-case. The directory name and `name` field must match and fit within 64 characters. Start from the [skill template](../templates/SKILL.md). Follow the Agent Skills format and use optional Codex UI metadata only when it serves a concrete purpose. [Build skills in Codex](https://developers.openai.com/codex/skills) [Agent Skills specification](https://agentskills.io/specification)

## Write the skill

- Start `SKILL.md` with YAML frontmatter between `---` lines. AskStack uses exactly `name` and `description` as top-level fields. Use single-line plain text starting with a letter or a JSON-compatible double-quoted string. The description must be non-empty and at most 1,024 characters. Include what the skill does and when to use it.
- Put inputs, actions, and observable outputs in the Markdown body. Keep routine guidance in the skill and point to `references/` for detail needed only on some paths. Keep repeatable logic in `scripts/` and bundled files in `assets/`.
- Link required files with relative standard Markdown links contained in the skill folder. Use forward slashes and angle brackets or percent encoding for spaces. Keep usage examples in single-line code spans or fenced blocks. Use inline links or explicit Markdown reference definitions for paths the validator should check.
- Preserve project conventions and user authorization. Give a read-only path when discovery and mutation have different consequences.

## Validate

Run `python scripts/validate_skills.py` from the checkout. Pass a skills root directory to validate a different catalog. The script checks directory names, metadata, content presence, and local targets in `SKILL.md`. It handles inline Markdown links and explicit reference definitions. It checks local file or directory existence even when links include a fragment. Anchor IDs, external URLs, optional `agents/openai.yaml`, and agent behavior are outside this check. The validator intentionally accepts a small YAML and Markdown authoring subset so it can run with the Python standard library.

Run the local tests and use the [eval scenarios](../evals/README.md) for changes to triggers or instructions. When installing in Codex for a test, copy the entire skill directory. This keeps its relative references intact.
