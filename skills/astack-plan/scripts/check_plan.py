"""Check task dependencies and acceptance coverage without executing a plan."""

import argparse
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
import re


TASK_ID = r"T[0-9]{2,}"
CRITERION_ID = r"AC-[0-9]{2,}"
FENCES = re.compile(
    r"^ {0,3}((\x60|~)\2{2,})[^\n]*(?:\n.*?(?:^ {0,3}\1\2*[ \t]*$|\Z)|\Z)",
    re.M | re.S,
)


def sections(text):
    # Commands and examples can contain literal Markdown headings.
    for section in re.split(r"(?m)^##[ \t]+", FENCES.sub("\n", text))[1:]:
        heading, _, body = section.partition("\n")
        yield heading, body


def ids(value, pattern, field):
    entries = [item.strip() for item in value.split(",")]
    if any(not re.fullmatch(pattern, item) for item in entries):
        raise ValueError(f"{field}: expected comma-separated IDs")
    if len(entries) != len(set(entries)):
        raise ValueError(f"{field}: duplicate ID")
    return set(entries)


def read_plan(text):
    dependencies = {}
    covered = set()
    for heading, details in sections(text):
        task = re.fullmatch(rf"({TASK_ID})[ \t]+\S.*", heading)
        if task is None:
            raise ValueError(f"invalid task heading: {heading}")
        task_id = task[1]
        if task_id in dependencies:
            raise ValueError(f"duplicate task {task_id}")

        # Only the leading fields are structured. The task body stays free-form.
        lines = details.lstrip().splitlines()
        fields = {}
        for index, field in enumerate(("Depends on", "Covers", "Verify")):
            prefix = f"- {field}:"
            if index >= len(lines) or not lines[index].startswith(prefix):
                raise ValueError(f"{task_id}: expected {prefix} at the start of the task")
            value = lines[index][len(prefix):].strip()
            if not value:
                raise ValueError(f"{task_id}: {field} requires a value")
            fields[field] = value
        blockers = fields["Depends on"]
        dependencies[task_id] = (
            set() if blockers == "none" else ids(blockers, TASK_ID, f"{task_id} dependencies")
        )
        covered.update(ids(fields["Covers"], CRITERION_ID, f"{task_id} criteria"))

    if not dependencies:
        raise ValueError("no task headings found")
    for task, blockers in dependencies.items():
        if task in blockers:
            raise ValueError(f"{task} depends on itself")
        unknown = sorted(blockers - dependencies.keys())
        if unknown:
            raise ValueError(f"{task}: unknown dependency {unknown[0]}")
    try:
        # TopologicalSorter checks the graph without imposing Markdown order.
        graph = {task: sorted(blockers) for task, blockers in dependencies.items()}
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        raise ValueError(f"dependency cycle: {' -> '.join(error.args[1])}") from error
    return len(dependencies), covered


def read_criteria(text):
    matches = [body for title, body in sections(text) if title.strip() == "Acceptance criteria"]
    if len(matches) != 1:
        raise ValueError("expected one Acceptance criteria section in the specification")
    criteria = set()
    for line in matches[0].splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(rf"- ({CRITERION_ID})[ \t]+\S.*", line)
        if match is None:
            raise ValueError(f"invalid acceptance criterion: {line}")
        criterion = match[1]
        if criterion in criteria:
            raise ValueError(f"duplicate acceptance criterion {criterion}")
        criteria.add(criterion)
    if not criteria:
        raise ValueError("no acceptance criteria found")
    return criteria


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--spec", type=Path, help="Also check coverage against this specification.")
    args = parser.parse_args()
    try:
        task_count, covered = read_plan(args.plan.read_text(encoding="utf-8"))
        if args.spec:
            criteria = read_criteria(args.spec.read_text(encoding="utf-8"))
            unknown = covered - criteria
            missing = criteria - covered
            if unknown or missing:
                issues = []
                if unknown:
                    issues.append(f"unknown acceptance criteria: {', '.join(sorted(unknown))}")
                if missing:
                    issues.append(f"uncovered acceptance criteria: {', '.join(sorted(missing))}")
                raise ValueError("\n".join(issues))
    except (OSError, ValueError) as error:
        parser.exit(1, f"check_plan: {error}\n")
    tasks = f"{task_count} {'task' if task_count == 1 else 'tasks'}"
    if args.spec:
        print(f"Checked {tasks} and coverage of {len(covered)} acceptance criteria.")
    else:
        print(f"Checked {tasks}. Supply --spec to check required acceptance coverage.")


if __name__ == "__main__":
    main()
