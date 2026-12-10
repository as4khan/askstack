"""Persist and reconcile a bounded AskStack execution run."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import sys
import time
import uuid


ROLES = {
    "implement": ("astack-developer", "astack-build"),
    "test": ("astack-tester", "astack-verify"),
    "review": ("astack-reviewer", "astack-review"),
    "verify": ("astack-tester", "astack-verify"),
}
STAGES = (("implement",), ("test", "review"), ("verify",))
TERMINAL = {"complete", "cancelled", "escalated"}
CHECK_STATUSES = {"passed", "failed", "skipped", "blocked"}
JOB_STATUSES = CHECK_STATUSES | {"cancelled", "timed_out"}


def read_json(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate JSON keys")
        return result

    with path.open(encoding="utf-8-sig") as stream:
        data = json.load(stream, object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    return data


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def label(value):
    return nonempty(value) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value)


def record(state, event, **details):
    state["log"].append({"at": time.time(), "event": event, **details})


def transition(state, status, reason):
    state.update(status=status, reason=reason)
    record(state, "status", status=status, reason=reason)


def create(args):
    plan = read_json(args.plan)
    gates = plan.get("gates")
    if (set(plan) != {"goal", "candidate", "gates"} or not nonempty(plan["goal"])
            or not nonempty(plan["candidate"]) or not isinstance(gates, dict) or not gates
            or any(not label(key) or not nonempty(value) for key, value in gates.items())):
        raise ValueError("plan requires a goal, a candidate and named mandatory gates")
    state = {
        "schema": 1, "id": uuid.uuid4().hex, "plan": plan, "candidate": plan["candidate"],
        "limits": {key: getattr(args, key) for key in ("iterations", "seconds", "concurrency", "max_jobs")},
        "deadline": time.time() + args.seconds, "iteration": 1, "phase": 0,
        "status": "running", "reason": "initialized", "jobs": {}, "feedback": [],
        "failed_candidates": [], "failure_signatures": [], "log": [],
    }
    record(state, "initialized")
    return state


def active_jobs(state):
    return [dict(entry["job"], worker=entry["worker"]) if "worker" in entry else entry["job"]
            for entry in state["jobs"].values() if entry["report"] is None]


def drain(state):
    # A pause, cancellation or timeout never releases an outstanding claim by itself.
    if not active_jobs(state):
        target = {"pausing": "paused", "cancelling": "cancelled", "stopping": "escalated"}
        if state["status"] in target:
            transition(state, target[state["status"]], state["reason"])


def stop(state, reason):
    transition(state, "stopping", reason)
    drain(state)


def expire(state):
    if state["status"] in {"running", "pausing", "paused"} and time.time() >= state["deadline"]:
        stop(state, "runtime limit exhausted")


def phase_jobs(state):
    return {entry["job"]["stage"]: entry for entry in state["jobs"].values()
            if entry["job"]["iteration"] == state["iteration"]
            and entry["job"]["stage"] in STAGES[state["phase"]]}


def advance(state):
    if state["status"] != "running":
        return
    entries = phase_jobs(state)
    reports = {stage: entry["report"] for stage, entry in entries.items() if entry["report"] is not None}
    for stage, report in reports.items():
        if report["status"] not in {"passed", "failed"}:
            stop(state, f'{stage} {report["status"]}. See the recorded evidence')
            return
    if set(reports) != set(STAGES[state["phase"]]):
        return

    failures = []
    for stage, report in sorted(reports.items()):
        if report["status"] == "failed":
            feedback = {"stage": stage, "failures": report["failures"], "evidence": report["evidence"]}
            if stage == "verify":
                feedback["gates"] = {key: report["gates"][key] for key in report["failures"]}
            failures.append(feedback)
    if failures:
        correct(state, failures)
        return
    if "implement" in reports:
        candidate = reports["implement"]["result_candidate"]
        if candidate in state["failed_candidates"]:
            reason = "correction left the candidate unchanged" if candidate == state["candidate"] else (
                "correction returned to a previously failed candidate")
            stop(state, reason)
            return
        state["candidate"] = candidate
    if "verify" in reports:
        transition(state, "complete", "all mandatory gates passed on the current candidate")
    else:
        state["phase"] += 1
        record(state, "phase", stages=STAGES[state["phase"]], candidate=state["candidate"])


def correct(state, failures):
    signature = [[report["stage"], key] for report in failures for key in sorted(report["failures"])]
    if signature in state["failure_signatures"]:
        stop(state, "repeated confirmed failures")
    elif state["iteration"] >= state["limits"]["iterations"]:
        stop(state, "iteration limit exhausted")
    else:
        state["failure_signatures"].append(signature)
        state["failed_candidates"].append(state["candidate"])
        state.update(iteration=state["iteration"] + 1, phase=0, feedback=failures)
        record(state, "correction", iteration=state["iteration"], failures=failures)


def claim(state, slots):
    if state["status"] != "running":
        return []
    pending = [stage for stage in STAGES[state["phase"]] if stage not in phase_jobs(state)]
    active = len(active_jobs(state))
    remaining = state["limits"]["max_jobs"] - len(state["jobs"])
    if pending and not active and not remaining:
        stop(state, "job budget exhausted")
        return []
    # With no native slots, use one sequential claim only after any existing worker stops.
    capacity = min(slots or 1, state["limits"]["concurrency"] - active, remaining)
    if not slots and active:
        capacity = 0
    ready = []
    for stage in pending[:capacity]:
        role, skill = ROLES[stage]
        job = {
            "id": f'{state["id"]}-{len(state["jobs"]) + 1}', "stage": stage, "role": role, "skill": skill,
            "iteration": state["iteration"], "candidate": state["candidate"], "deadline": state["deadline"],
            "feedback": state["feedback"] if stage == "implement" else [],
        }
        state["jobs"][job["id"]] = {"job": job, "report": None}
        record(state, "claimed", id=job["id"], stage=stage, candidate=job["candidate"])
        ready.append(job)
    return ready


def report_for(state, data, job):
    if data.get("candidate") != job["candidate"]:
        raise ValueError("report candidate does not match the claim")
    status = data.get("status")
    if not isinstance(status, str) or status not in JOB_STATUSES or not nonempty(data.get("evidence")):
        raise ValueError("report requires a recognized status and evidence")
    stage = job["stage"]
    report = {key: data[key] for key in ("id", "candidate", "status", "evidence")}
    if "failures" in data and (status != "failed" or stage == "verify"):
        raise ValueError("failure IDs belong to failed reports outside final verification")
    if "gates" in data and stage != "verify":
        raise ValueError("only final verification reports contain gates")
    if stage == "implement" and status == "passed":
        if not nonempty(data.get("result_candidate")):
            raise ValueError("successful implementation requires a result_candidate")
        report["result_candidate"] = data["result_candidate"]
    elif stage == "verify" and (status in {"passed", "failed"} or "gates" in data):
        gates = data.get("gates")
        if (not isinstance(gates, dict) or gates.keys() != state["plan"]["gates"].keys()
                or any(not isinstance(item, dict) or not isinstance(item.get("status"), str)
                       or item["status"] not in CHECK_STATUSES or not nonempty(item.get("evidence"))
                       for item in gates.values())):
            raise ValueError("report must provide evidence and status for all mandatory gates")
        outcomes = {item["status"] for item in gates.values()}
        outcome = ("blocked" if outcomes & {"blocked", "skipped"} else
                   "failed" if "failed" in outcomes else "passed")
        if status != outcome:
            raise ValueError(f"verification status must be {outcome} for the reported gates")
        report["gates"] = {key: {field: item[field] for field in ("status", "evidence")}
                           for key, item in gates.items()}
        if status == "failed":
            report["failures"] = sorted(key for key, item in gates.items() if item["status"] == "failed")
    elif status == "failed":
        failures = data.get("failures")
        if not isinstance(failures, list) or not failures or any(not label(item) for item in failures):
            raise ValueError("confirmed failures require stable IDs")
        report["failures"] = sorted(set(failures))
        if stage == "implement":
            # An unsuccessful writer may have left an unknown candidate. Reconcile it manually.
            report["status"] = "blocked"
    return report


def settle(state, data, worker):
    id = data.get("id")
    entry = state["jobs"].get(id) if isinstance(id, str) else None
    if entry is None:
        raise ValueError("unknown claim")
    if entry.get("worker") != worker:
        raise ValueError("report worker does not match the attached worker")
    report = report_for(state, data, entry["job"])
    # A report can cross the deadline while being read or validated. Retain it without advancing.
    expire(state)
    if entry["report"] is not None:
        if entry["report"] != report:
            raise ValueError("claim already settled with a different report")
        return
    entry["report"] = report
    record(state, "settled", id=id, status=report["status"])
    drain(state)
    advance(state)


def control(state, args):
    action = args.action
    if action == "finish":
        settle(state, read_json(args.report), args.worker)
    elif action == "attach":
        entry = state["jobs"].get(args.id)
        if entry is None or not nonempty(args.worker):
            raise ValueError("attach requires a known claim and a worker ID")
        if entry.get("worker") != args.worker:
            if entry["report"] is not None or "worker" in entry:
                raise ValueError("cannot replace the worker for an attached or settled claim")
            if any(item.get("worker") == args.worker and item["report"] is None
                   for item in state["jobs"].values()):
                raise ValueError("worker is already attached to an active claim")
            entry["worker"] = args.worker
            record(state, "attached", id=args.id, worker=args.worker)
    elif action == "recover":
        entry = state["jobs"].get(args.id)
        if entry is None:
            raise ValueError("unknown claim")
        # A confirmed stopped worker with an unknown outcome is settled without replay.
        settle(state, {"id": args.id, "candidate": entry["job"]["candidate"], "status": "blocked",
                       "evidence": "Stopped worker's effects or result could not be reconciled"},
               entry.get("worker"))
    elif action == "pause" and state["status"] == "running":
        transition(state, "pausing", "pause requested")
        drain(state)
    elif action == "resume":
        if state["status"] != "paused":
            raise ValueError("only a drained, paused run can resume")
        transition(state, "running", "resumed")
        advance(state)
    elif action == "cancel" and state["status"] not in TERMINAL | {"cancelling"}:
        transition(state, "cancelling", "cancellation requested")
        drain(state)


def execute(args):
    initializing = args.action == "init"
    new_state = create(args) if initializing else None
    uri = args.run.resolve().as_uri() + ("?mode=rwc" if initializing else "?mode=rw")
    with closing(sqlite3.connect(uri, uri=True, timeout=5)) as db, db:
        # Claim issuance and decision logging commit together across coordinator processes.
        db.execute("BEGIN IMMEDIATE")
        if initializing:
            db.execute("CREATE TABLE IF NOT EXISTS checkpoint (id INTEGER PRIMARY KEY, state TEXT NOT NULL)")
        row = db.execute("SELECT state FROM checkpoint WHERE id=1").fetchone()
        if initializing:
            if row:
                raise ValueError("run already initialized")
            state = new_state
        else:
            if not row:
                raise ValueError("run is uninitialized")
            state = json.loads(row[0])
            if state.get("schema") != 1:
                raise ValueError("unsupported checkpoint schema")
        expire(state)
        ready = claim(state, args.slots) if args.action == "next" else []
        control(state, args)
        encoded = json.dumps(state)
        if not row or encoded != row[0]:
            db.execute("INSERT OR REPLACE INTO checkpoint VALUES (1, ?)", (encoded,))
    result = {"status": state["status"], "reason": state["reason"], "candidate": state["candidate"],
              "iteration": state["iteration"], "stages": STAGES[state["phase"]],
              "active": active_jobs(state), "ready": ready}
    if args.action == "status":
        result["checkpoint"] = state
    return result


def positive(value):
    number = int(value)
    if not 1 <= number <= 1_000_000:
        raise argparse.ArgumentTypeError("expected an integer from 1 to 1000000")
    return number


def slots(value):
    return 0 if value == "0" else positive(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("init", "next", "attach", "finish", "status", "pause", "resume", "cancel", "recover"):
        command = commands.add_parser(action)
        command.add_argument("run", type=Path)
        if action == "init":
            command.add_argument("plan", type=Path)
            for flag, default in (("iterations", 3), ("seconds", 1800), ("concurrency", 1), ("max-jobs", 12)):
                command.add_argument(f"--{flag}", type=positive, default=default)
        elif action == "next":
            command.add_argument("--slots", type=slots, default=0)
        elif action == "finish":
            command.add_argument("report", type=Path)
            command.add_argument("--worker")
        elif action == "attach":
            command.add_argument("id")
            command.add_argument("worker")
        elif action == "recover":
            command.add_argument("id")
            command.add_argument("--stopped", action="store_true", required=True)
    args = parser.parse_args()
    try:
        result = execute(args)
    except (OSError, ValueError, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
