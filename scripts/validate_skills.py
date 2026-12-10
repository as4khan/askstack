"""Validate the AskStack skill catalog without installing dependencies."""

import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


SKILLS = Path(__file__).resolve().parents[1] / "skills"
FIELDS = {"name", "description"}
NAME = re.compile(r"astack-[a-z0-9]+(?:-[a-z0-9]+)*")
FENCES = re.compile(
    r"^ {0,3}((\x60|~)\2{2,})[^\n]*(?:\n.*?(?:^ {0,3}\1\2*[ \t]*$|\Z)|\Z)",
    re.M | re.S,
)
CODE_SPANS = re.compile(r"(?<!\x60)(\x60+)(?!\x60)[^\n]*?(?<!\x60)\1(?!\x60)")
LINK_LABEL = r"\[(?:[^\[\]\n]|\[[^][\n]*\])*\]"
DESTINATION = r"(<[^>\n]+>|(?:[^\s()]|\([^()\s]*\))+)"
LINK_TITLE = r"""(?:"[^"\n]*"|'[^'\n]*'|\([^)\n]*\))"""
INLINE_LINK = re.compile(
    LINK_LABEL + r"\([ \t]*" + DESTINATION + r"(?:[ \t]+" + LINK_TITLE + r")?[ \t]*\)"
)
DEFINITION = re.compile(r"^ {0,3}\[([^]\n]+)\]:[ \t]+" + DESTINATION, re.M)
REFERENCE = re.compile(r"\[([^]\n]+)\]\[([^]\n]*)\]")


def metadata(source):
    lines = source.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("expected YAML frontmatter between two --- lines")
    end = lines.index("---", 1)
    fields = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, separator, raw = line.partition(": ")
        if not separator or key not in FIELDS or key in fields:
            raise ValueError(f"invalid, unsupported, or duplicate metadata: {line}")
        value = raw.strip()
        # Accept a small YAML subset so validation stays dependency-free.
        if value.startswith('"'):
            value = json.loads(value)
        elif (not value or not value[0].isalpha()
              or value.lower() in {"true", "false", "null", "yes", "no", "on", "off"}
              or re.search(r":[ \t]|:$|[ \t]#|[\t\x00-\x1f]", value)):
            raise ValueError(f"{key} must be a plain or double-quoted string")
        if not isinstance(value, str) or not value.strip() or not value.isprintable():
            raise ValueError(f"{key} must be a non-empty single-line string")
        fields[key] = value
    if fields.keys() != FIELDS:
        raise ValueError("expected name and description metadata")
    body = "\n".join(lines[end + 1:])
    if not body.strip():
        raise ValueError("expected Markdown instructions after frontmatter")
    return fields, body


def reference_errors(directory, body):
    prose = CODE_SPANS.sub("", FENCES.sub("", body))
    definitions = list(DEFINITION.finditer(prose))
    labels = {" ".join(match[1].lower().split()) for match in definitions}
    for match in REFERENCE.finditer(INLINE_LINK.sub("", DEFINITION.sub("", prose))):
        label = match[2] or match[1]
        if " ".join(label.lower().split()) not in labels:
            yield f"undefined Markdown reference [{label}]"
    links = [match[1] for match in INLINE_LINK.finditer(prose)]
    links.extend(match[2] for match in definitions)
    for link in links:
        value = link.removeprefix("<").removesuffix(">")
        try:
            destination = urlsplit(value)
            if destination.scheme in {"http", "https", "mailto"}:
                continue
            path = unquote(destination.path)
            if (destination.scheme or destination.netloc
                    or path.startswith("/") or "\\" in path or ":" in path):
                yield f"reference must be skill-relative: {value}"
                continue
            target = (directory / path).resolve()
            # Resolve before comparing so a symlink cannot point outside the bundle.
            if not target.is_relative_to(directory):
                yield f"reference leaves the skill directory: {value}"
            elif not target.exists():
                yield f"missing reference: {value}"
            else:
                # Check spelling by directory entries for case-insensitive filesystems.
                parent = directory
                for segment in Path(path).parts:
                    if segment != ".." and segment not in {p.name for p in parent.iterdir()}:
                        yield f"missing reference or case mismatch: {value}"
                        break
                    parent /= segment
        except (OSError, RuntimeError, ValueError):
            yield f"invalid reference: {value}"


def validate(directory):
    if "SKILL.md" not in {p.name for p in directory.iterdir() if p.is_file()}:
        yield "expected a file named SKILL.md"
        return
    fields, body = metadata((directory / "SKILL.md").read_text(encoding="utf-8"))
    name = fields["name"]
    if len(name) > 64 or not NAME.fullmatch(name):
        yield f"invalid name {name!r}: use astack- and lowercase kebab-case (64 characters max)"
    if name != directory.name:
        yield f"name {name!r} must match directory {directory.name!r}"
    if len(fields["description"]) > 1024:
        yield "description must be at most 1024 characters"
    yield from reference_errors(directory.resolve(), body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skills", type=Path, nargs="?", default=SKILLS)
    args = parser.parse_args()
    try:
        directories = sorted(path for path in args.skills.iterdir() if path.is_dir())
    except OSError as error:
        parser.exit(1, f"{error}\n")
    if not directories:
        parser.exit(1, f"No skills found in {args.skills}\n")
    failures = []
    for directory in directories:
        try:
            failures.extend(f"{directory}/SKILL.md: {error}" for error in validate(directory))
        except (OSError, ValueError) as error:
            failures.append(f"{directory}/SKILL.md: {error}")
    if failures:
        parser.exit(1, "\n".join(failures) + "\n")
    print(f"Validated {len(directories)} skill(s).")


if __name__ == "__main__":
    main()
