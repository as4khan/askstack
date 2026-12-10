"""Recommend a bounded AskStack workflow without running it."""

import argparse
import json
import re


PRIMARY = {
    "feature": "astack-build",
    "debugging": "astack-debug",
    "refactoring": "astack-refactor",
    "investigation": "references/investigation.md",
    "architecture": "astack-architect",
    "performance": "astack-perf",
    "review": "astack-review",
    "learning": "astack-teach",
}
LEVELS = ("fast", "standard", "rigorous")
RATINGS = ("low", "medium", "high")
CHANGE_WORKFLOWS = {"feature", "debugging", "refactoring", "performance"}
SMALL_EDIT = r"(?:fix|correct|change|update) (?:a |the )?(?:typo|wording|label|heading|copy)\b"
COMPLEX = r"\b(?:cross[- ](?:service|package|repo)|across (?:multiple )?(?:services|packages|repos))\b"
HIGH_RISK = (
    r"\b(?:production (?:migration|data deletion|rollout)|migrate production|"
    r"(?:change|modify) (?:the )?(?:authentication|authorization|permissions)|"
    r"(?:authentication|authorization|permissions?) (?:change|migration|rewrite)|"
    r"delete (?:all )?user data|irreversible)\b"
)
OPEN_DESIGN = r"\b(?:undefined requirements|unclear requirements|undecided|open design question)\b"
NO_EDITS = (
    r"\b(?:keep (?:it|this) read[- ]only|"
    r"without (?:changing|editing|modifying) (?:files|(?:the )?code)|"
    r"(?:do not|don't) (?:edit|modify|change) (?:files|(?:the )?code))\b"
)
FOLLOW_UP_EDIT = r"(?:\band(?: then)?|[,;] (?:and )?then) (fix|optimi[sz]e|improve)\b"
VERIFY = r"(?:verify|confirm acceptance|check (?:the )?acceptance)\b"
SPEC = r"(?:specify|(?:write|draft) (?:an? |the )?(?:implementation )?spec(?:ification)?)\b"
PLAN = r"(?:plan|decompose|break down)\b"

# Match the leading intent before subject keywords can steer the workflow.
INTENT = (
    ("review", r"(?:review|audit|assess|check the diff)\b|" + VERIFY),
    ("learning", r"(?:explain|teach|walk me through|show me how)\b"),
    ("investigation", r"(?:investigate|inspect|trace|find out|"
     r"(?:how|why|where|what) (?:does|do|is|are|did))\b"),
    ("architecture", r"(?:design|architect|model the domain)\b|" + SPEC + "|" + PLAN),
    ("refactoring", r"(?:refactor|restructure|simplify|clean up|consolidate)\b"),
    ("performance", r"(?:benchmark|profile|optimi[sz]e|speed up|"
     r"(?:improve|fix) (?:the |a )?(?:performance|latency|throughput|slow))\b"),
    ("feature", SMALL_EDIT),
    ("debugging", r"(?:debug|diagnose|reproduce|fix|(?:the |a )?(?:bug|crash|error|failing test))\b"),
    ("feature", r"(?:implement|add|build|create|introduce|update|change|rename|remove|correct)\b"),
)


def stages(task, primary, level, ambiguity, read_only):
    if read_only and task in CHANGE_WORKFLOWS:
        return [{"target": primary}]
    steps = []
    if ambiguity != "low" and primary in {"astack-build", "astack-architect"}:
        steps.append({"target": "astack-grill", "when": "An unresolved user decision changes scope or behavior."})
    if task == "feature" and level == "rigorous":
        steps.extend((
            {"target": "astack-architect", "when": "An interface or significant design decision is unsettled."},
            {"target": "astack-spec", "when": "A durable agreed spec is needed and missing."},
            {"target": "astack-plan", "when": "Several dependent slices need a plan and no adequate one exists."},
        ))
    steps.append({"target": primary})
    if level == "rigorous" and task in CHANGE_WORKFLOWS:
        steps.append({"target": "astack-review", "when": "Implementation changed code and warrants a separate review."})
    if level != "fast" and task in CHANGE_WORKFLOWS | {"review"} and primary != "astack-verify":
        steps.append({"target": "astack-verify", "when": "Required acceptance evidence is still missing."})
    return steps


def route_request(request, *, task=None, level=None, complexity=None, ambiguity=None, risk=None,
                  read_only=False):
    prompt = " ".join(request.casefold().strip().split())
    prompt = re.sub(r"^(?:(?:please|can you|could you|would you|help me)\s+)+", "", prompt)
    follow_up = re.search(FOLLOW_UP_EDIT, prompt)
    task_source = "task override" if task else "request pattern"
    if task is None:
        task = next((name for name, pattern in INTENT if re.match(pattern, prompt)), None)
        if task == "investigation" and follow_up and follow_up[1] == "fix":
            task = "debugging"
    if task is None:
        return {
            "status": "needs_intent", "task": None, "level": None, "steps": [],
            "reason": "No clear leading task matched. Determine the intended outcome before routing.",
        }

    primary = PRIMARY[task]
    if task == "architecture":
        if re.match(SPEC, prompt):
            primary = "astack-spec"
        elif re.match(PLAN, prompt):
            primary = "astack-plan"
    elif task == "review" and re.match(VERIFY, prompt):
        primary = "astack-verify"

    read_only = (
        read_only or task in {"investigation", "learning", "review"}
        or bool(re.search(NO_EDITS, prompt))
        or bool(re.match(r"(?:diagnose|reproduce|benchmark|profile)\b", prompt) and not follow_up)
    )
    if read_only and task == "feature":
        primary = PRIMARY["investigation"]

    if complexity is None:
        if re.search(COMPLEX, prompt):
            complexity = "high"
        elif task in {"investigation", "learning"} or re.match(SMALL_EDIT, prompt):
            complexity = "low"
        else:
            complexity = "medium"
    ambiguity = ambiguity or ("medium" if re.search(OPEN_DESIGN, prompt) else "low")
    risk = risk or ("high" if task not in {"investigation", "learning"}
                    and re.search(HIGH_RISK, prompt) else "low")
    factors = {"complexity": complexity, "ambiguity": ambiguity, "risk": risk}
    # Any high factor warrants more evidence even when the other factors are low.
    recommended_level = LEVELS[max(RATINGS.index(value) for value in factors.values())]
    rationale = ", ".join(f"{key} {value}" for key, value in factors.items())
    reason = f"{task} by {task_source}, {recommended_level} from {rationale}."
    if level:
        reason = f"{level} level override. {reason}"
    level = level or recommended_level
    return {
        "status": "routed",
        "task": task,
        "level": level,
        "recommended_level": recommended_level,
        "factors": factors,
        "primary": primary,
        "read_only": read_only,
        "reason": reason,
        "safeguards": (
            ["Keep required approvals, risk controls, and affected-boundary verification at any level."]
            if risk == "high" else []
        ),
        "steps": stages(task, primary, level, ambiguity, read_only),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", nargs="?", default="")
    parser.add_argument("--task", type=str.lower, choices=PRIMARY)
    parser.add_argument("--level", type=str.lower, choices=LEVELS)
    parser.add_argument("--read-only", action="store_true", help="Limit the route to evidence and recommendations.")
    for factor in ("complexity", "ambiguity", "risk"):
        parser.add_argument(f"--{factor}", type=str.lower, choices=RATINGS)
    print(json.dumps(route_request(**vars(parser.parse_args()))))


if __name__ == "__main__":
    main()
