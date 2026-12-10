# AskStack development conventions

- Read the [core framework](docs/core-framework.md) and follow more specific instructions in any directory you change.
- Keep skills portable across hosts. Use Markdown for guidance and the Python standard library for deterministic tooling. Keep dependencies, host configuration, and writes outside the project under the user's control.
- Follow the [skill authoring guide](docs/authoring-skills.md). Keep the skill name and folder in sync, and bundle any file the workflow requires.
- Apply the [engineering principles](principles/README.md) at the depth the task warrants. Put validation at input and filesystem boundaries. Preserve existing project files and make initialization safe to repeat. Comment choices whose reasons are otherwise hard to see.
- Put behavior coverage in [tests/](tests/) and agent behavior scenarios in [evals/](evals/README.md). Run `python scripts/validate_skills.py` and `python -B -m unittest discover -s tests -v` before reporting completion.
- Update user-facing documentation and the [changelog](CHANGELOG.md) for visible changes. Record upstream sources and applicable notices in [ATTRIBUTION.md](ATTRIBUTION.md).
- Leave commits, pushes, merges, and release tags pending until the user authorizes them.
