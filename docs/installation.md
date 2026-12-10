# Global installation

AskStack ships complete standalone skill folders. Use PowerShell and Python 3.11 or later from an AskStack checkout. The installer validates the bundled skills and copies their instructions, scripts, templates, and references. The installed copy can run after the checkout moves or goes away.

## Codex discovery

OpenAI documents `~/.agents/skills` for user-level skills and `.agents/skills` in the project hierarchy for repository-level skills. AskStack's default destination is `~/.agents/skills/askstack/`. The published Codex loader also reads `$CODEX_HOME/skills` as a compatibility location. Use `-CodexHome` only when you want that location. Pick one destination and use it for every installer operation. [Build skills in Codex](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) [Codex skill root implementation](https://github.com/openai/codex/blob/main/codex-rs/ext/skills/src/host_roots.rs)

Codex reads `SKILL.md` frontmatter for each skill. Optional `agents/openai.yaml` supplies UI and invocation metadata. In Codex `config.toml`, an entry in `[[skills.config]]` can set `enabled` using exactly one selector, either `name` or the absolute `path` to `SKILL.md`. Later matching entries take precedence. AskStack preserves those settings, `AGENTS.md`, repository files, and unrelated skill folders. [Skill metadata](https://learn.chatgpt.com/docs/build-skills#optional-metadata) [Configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)

## Install, update, or remove

Each command previews its destination and action by default. `-DryRun` explicitly requests a preview. Use `-Apply` only after approving the destination and planned operation.

```powershell
.\install.ps1 -DryRun
.\install.ps1 -Apply
.\update.ps1 -DryRun
.\update.ps1 -Apply
.\uninstall.ps1 -DryRun
.\uninstall.ps1 -Apply
```

Run `update.ps1` from the checkout containing the desired bundle. The installer reads `VERSION` and compares actual file hashes too, so it can distinguish two unreleased checkouts with the same version. Repeating an identical installation, update, or removal reports a no-op.

Use `-UserHome <path>` to preview or test under an isolated existing user directory. For compatibility installs pass `-CodexHome <path>` to target `<path>/skills/askstack`. A different Codex profile supplied on its own must already exist and serves as the isolated home for the operation. Pass both options when testing standard and compatibility locations for the same isolated user, so duplicate checks and the installer lock share that user scope.

Start a new Codex session from any project and look for `$astack-mode` or use `/skills`. From that project, invoke `$astack-init` if you want AskStack to prepare the project's agent instructions, glossary, and ADR index. Project initialization is a separate action.

## Ownership and rollback

The bundle includes `.askstack-manifest.json` with the installer schema, owner, repository version, directories, and SHA-256 file hashes. Update and removal require the managed files and directories to match the manifest. An existing unowned bundle, duplicate skill name in another scanned user directory, or local edit stops the operation. The installer also refuses redirected directories such as junctions for managed writes.

Changes stage and validate a full bundle before publishing it. If a directory move fails, completed moves are reversed. A user-level lock serializes changes across both supported installer targets. The most recent installed bundle is kept after an update or removal in `.askstack/previous` alongside the chosen `skills` directory, outside skill discovery.

```powershell
.\update.ps1 -Rollback -DryRun
.\update.ps1 -Rollback -Apply
```

Rollback restores and consumes the previous snapshot. Use the same destination options you used for install. Repeating rollback with no remaining snapshot is a no-op.

## Troubleshooting

- **Skill missing.** Restart Codex, check which profile is active, and inspect `[[skills.config]]` for a matching disabled skill. For a launcher that only discovers the compatibility location, preview removal from the original location and installation with `-CodexHome` before applying either change.
- **Duplicate name or local edit.** The error identifies the conflicting path. Save or relocate user-owned content according to its ownership before retrying. Changes to a managed bundle belong in the source checkout and can be copied with `update.ps1`.
- **Interrupted transaction or locked files.** Close any process using the affected bundle and check that no installer is active. If `.askstack-install-lock` or `.askstack/transaction` remains, inspect the live bundle, `previous`, and the transaction contents before moving them. Preserve those directories for recovery when automatic restoration reports an error.
- **PowerShell or Python unavailable.** Run the scripts with Windows PowerShell or PowerShell 7 and a `python` command pointing to Python 3.11 or later. The usual PowerShell script execution rules still apply.

## Compatibility tests

```powershell
python -B -m unittest discover -s tests -p test_global_installation.py -v
$env:ASKSTACK_TEST_CODEX = '1'
python -B -m unittest discover -s tests -p test_codex_discovery.py -v
Remove-Item Env:ASKSTACK_TEST_CODEX
```

The Codex test requires Git and uses a disposable profile. It queries `skills/list` for two independent repositories. It verifies automatic discovery in the isolated compatibility location and uses a process-local extra root to exercise the documented standard directory on Windows, where this test cannot redirect Codex's OS-level home lookup. It runs the copied router and initializer preview from both projects, checks that their instructions are preserved, and verifies that the installed skills disappear after removal. No model request is needed. [Codex app-server protocol](https://learn.chatgpt.com/docs/app-server#skills)
