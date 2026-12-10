---
name: astack-init
description: Discover a project's layout and initialize missing AGENTS.md, glossary, and architecture decision documentation. Use when asked to set up AskStack or preview project initialization.
---

# Initialize a project

1. Use the directory the user named or the current directory. Read applicable project instructions and run `python "<skill-directory>/scripts/init.py" "<project-directory>" --dry-run` with Python 3.11 or later using the [initializer](scripts/init.py). It reports the nearest enclosing Git root, or the input directory when outside Git, plus common project markers and planned documentation writes.
   If the project already uses a separate instructions file and the preview would add `AGENTS.md`, pass `--keep-instructions "<project-relative file>"` on both runs.
2. Stop after the preview for a discovery-only request. For an initialization request, check that the reported root matches the user's intended scope, then rerun without `--dry-run`. The script creates missing files from the bundled [agent instructions](assets/AGENTS.md), [glossary](assets/GLOSSARY.md), and [ADR index](assets/ADR-README.md) and preserves existing files.
3. When project-specific content was requested, use the project's README, contributing guide, and build or test configuration to fill in verified facts in newly created instructions. Keep existing project instructions, terminology, and decisions as the source of truth. Leave uncertain details for the project owner.
4. Report the project root, what was created or kept, and any blocking path or permission errors.
