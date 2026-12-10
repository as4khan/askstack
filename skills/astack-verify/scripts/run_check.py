"""Run one explicitly supplied verification command and print its evidence as JSON."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryFile


EXIT_CODES = {"passed": 0, "failed": 1, "blocked": 2, "skipped": 3}
# Keep timeout values within a signed 32-bit millisecond wait.
MAX_TIMEOUT = (2**31 - 1) // 1000


def execute(command, cwd, timeout):
    executable = Path(command[0])
    if not executable.is_absolute() and any(
        separator and separator in command[0] for separator in (os.sep, os.altsep)
    ):
        # Windows resolves a relative executable from the parent unless given its path.
        command = [str(Path(cwd) / executable), *command[1:]]

    # Use files so inherited output handles cannot keep a timed-out pipe open.
    with TemporaryFile() as stdout, TemporaryFile() as stderr:
        try:
            result = subprocess.run(
                command, cwd=cwd, stdin=subprocess.DEVNULL,
                stdout=stdout, stderr=stderr, timeout=timeout,
            )
            exit_code = result.returncode
        except subprocess.TimeoutExpired:
            exit_code = None
        stdout.seek(0)
        stderr.seek(0)
        return exit_code, stdout.read(), stderr.read()


def run(args, command, report):
    if args.skip is not None:
        return "skipped", args.skip

    expected = None
    if args.expected_stdout is not None:
        try:
            expected = (Path(report["cwd"]) / args.expected_stdout).read_bytes()
        except OSError as error:
            return "blocked", f"could not read expected stdout: {error}"
    try:
        exit_code, stdout, stderr = execute(command, report["cwd"], args.timeout)
    except OSError as error:
        return "blocked", f"could not run {command[0]!r}: {error}"

    report["exit_code"] = exit_code
    report["stdout"] = decode(stdout)
    report["stderr"] = decode(stderr)
    if exit_code is None:
        return "blocked", f"command timed out after {args.timeout:g} seconds"
    if exit_code != 0:
        return "failed", f"command exited with code {exit_code}"
    # Compare bytes before decoding so an encoding error cannot conceal a mismatch.
    if expected is not None and line_endings(stdout) != line_endings(expected):
        return "failed", f"stdout differs from {args.expected_stdout}"
    return "passed", "command exited with code 0" if expected is None else "stdout matched the expected file"


def line_endings(data):
    return data.replace(b"\r\n", b"\n")


def decode(data):
    return line_endings(data or b"").decode("utf-8", errors="backslashreplace")


def main():
    parser = argparse.ArgumentParser(description=__doc__, usage=(
        "%(prog)s CHECK [--cwd DIR] [--timeout SECONDS] "
        "[--expected-stdout FILE] -- COMMAND [ARG ...]\n"
        "       %(prog)s CHECK --skip REASON"
    ))
    parser.add_argument("check")
    parser.add_argument("--cwd", type=Path, default=Path.cwd())
    parser.add_argument("--timeout", type=float)
    parser.add_argument("--expected-stdout", type=Path)
    parser.add_argument("--skip", metavar="REASON")

    # The delimiter separates the check options from the target command's arguments.
    options = sys.argv[1:]
    command = []
    if "--" in options:
        boundary = options.index("--")
        command = options[boundary + 1:]
        options = options[:boundary]
    args = parser.parse_args(options)
    if args.skip is not None:
        if not args.skip.strip() or command or args.expected_stdout is not None:
            parser.error("--skip requires a reason and excludes a command or expected output")
    elif not command:
        parser.error("supply a command after -- or give a reason with --skip")
    if args.timeout is not None and not 0 < args.timeout <= MAX_TIMEOUT:
        parser.error(f"--timeout must be greater than zero and at most {MAX_TIMEOUT} seconds")

    report = {
        "check": args.check,
        "cwd": str(args.cwd.absolute()),
        "command": command,
        "expected_stdout": str(args.expected_stdout) if args.expected_stdout is not None else None,
        "exit_code": None,
        "stdout": "",
        "stderr": "",
    }
    status, reason = run(args, command, report)
    print(json.dumps(dict(report, status=status, reason=reason)))
    return EXIT_CODES[status]


if __name__ == "__main__":
    sys.exit(main())
