#!/usr/bin/env python3
"""Aggregate CI job results for the ci-gate job.

The gate is the single job whose result represents a CI run under the
stage-1 classification scheme:

- A job that the classification required must have succeeded.
- A job that was not required must have been skipped (or, if it ran
  anyway, must have succeeded).
- Any failed or cancelled job fails the gate, required or not.
- A failed classification fails the gate.

On pull requests from forks, the heavy jobs that carry the existing
fork guard (copier-update, plan-execution-state, sandboxed-plan-worker)
may be skipped even when required; the gate accepts that skip only when
told the run is for a fork pull request.

Usage:
    ci-gate.py evaluate --needs needs.json --classify-result success \
        --full false --run-tools true --run-plan true \
        --run-sandboxed false --run-copier false --run-minimum false \
        --run-fixture-validator false --fork false
    ci-gate.py --self-test

``needs.json`` is the JSON form of the GitHub Actions ``needs`` context:
a mapping of job id to an object with a ``result`` field.
"""

import argparse
import json
import sys

BASELINE_JOBS = ("validate-static", "validate-smoke", "shell-and-fixture")
TOOLS_JOBS = (
    "validate-tests-template",
    "validate-tests-harness",
    "validate-tests-feedback",
    "validate-tests-tools",
)
PLAN_JOBS = ("plan-restructure", "plan-execution-state")
FORK_EXEMPT_JOBS = {"copier-update", "plan-execution-state", "sandboxed-plan-worker"}

# Selection flag -> job ids that the flag makes required.
FLAG_JOBS = {
    "run_tools": TOOLS_JOBS,
    "run_plan": PLAN_JOBS,
    "run_sandboxed": ("sandboxed-plan-worker",),
    "run_copier": ("copier-update",),
    "run_minimum": ("minimum-compatibility",),
    "run_fixture_validator": ("copier-fixture-validator",),
}
ALL_JOBS = BASELINE_JOBS + tuple(
    job for jobs in FLAG_JOBS.values() for job in jobs
)


def required_jobs(flags):
    required = set(BASELINE_JOBS)
    if flags.get("full"):
        required.update(ALL_JOBS)
        return required
    for flag, jobs in FLAG_JOBS.items():
        if flags.get(flag):
            required.update(jobs)
    return required


def evaluate(needs, classify_result, flags, fork):
    """Return a list of problems; an empty list means the gate passes."""
    problems = []
    if classify_result != "success":
        problems.append(f"classify job result is {classify_result!r}, not 'success'")
    required = required_jobs(flags)
    for job in ALL_JOBS:
        entry = needs.get(job)
        if entry is None:
            problems.append(f"job {job}: missing from needs context")
            continue
        result = entry.get("result")
        if result in ("failure", "cancelled"):
            problems.append(f"job {job}: result is {result}")
        elif job in required:
            if result == "success":
                continue
            if result == "skipped" and fork and job in FORK_EXEMPT_JOBS:
                continue
            problems.append(f"job {job}: required but result is {result}")
        elif result not in ("skipped", "success"):
            problems.append(f"job {job}: not required but result is {result}")
    return problems


def make_needs(**overrides):
    needs = {job: {"result": "skipped"} for job in ALL_JOBS}
    for job in BASELINE_JOBS:
        needs[job] = {"result": "success"}
    for job, result in overrides.items():
        needs[job] = {"result": result}
    return needs


def self_test():
    no_flags = {flag: False for flag in FLAG_JOBS}
    no_flags["full"] = False
    tools_flags = dict(no_flags, run_tools=True)
    full_flags = dict(no_flags, full=True)
    cases = [
        # Baseline only, everything else skipped -> pass.
        ("baseline only", make_needs(), "success", no_flags, False, True),
        # A required tools job skipped -> fail.
        (
            "required tools skipped",
            make_needs(),
            "success",
            tools_flags,
            False,
            False,
        ),
        # Required tools jobs succeed -> pass.
        (
            "required tools succeed",
            make_needs(
                **{job: "success" for job in TOOLS_JOBS}
            ),
            "success",
            tools_flags,
            False,
            True,
        ),
        # A non-required job that ran and failed -> fail.
        (
            "optional job failed",
            make_needs(**{"copier-update": "failure"}),
            "success",
            no_flags,
            False,
            False,
        ),
        # Classification failed -> fail.
        ("classify failed", make_needs(), "failure", no_flags, False, False),
        # Full run with one required job cancelled -> fail.
        (
            "full with cancellation",
            make_needs(
                **{
                    **{job: "success" for job in ALL_JOBS},
                    "plan-restructure": "cancelled",
                }
            ),
            "success",
            full_flags,
            False,
            False,
        ),
        # Fork pull request: fork-exempt heavy jobs skipped under a full
        # requirement -> pass.
        (
            "fork full with exempt skips",
            make_needs(
                **{
                    job: "success"
                    for job in ALL_JOBS
                    if job not in FORK_EXEMPT_JOBS
                }
            ),
            "success",
            full_flags,
            True,
            True,
        ),
        # Same skips without the fork flag -> fail.
        (
            "non-fork full with exempt skips",
            make_needs(
                **{
                    job: "success"
                    for job in ALL_JOBS
                    if job not in FORK_EXEMPT_JOBS
                }
            ),
            "success",
            full_flags,
            False,
            False,
        ),
    ]
    failures = 0
    for name, needs, classify_result, flags, fork, want_pass in cases:
        problems = evaluate(needs, classify_result, flags, fork)
        passed = not problems
        if passed != want_pass:
            failures += 1
            print(f"FAIL {name}: pass={passed} want {want_pass} ({problems})")
        else:
            print(f"ok   {name}")
    if failures:
        print(f"self-test: {failures} failure(s)")
        return 1
    print("self-test: all cases passed")
    return 0


def parse_bool(text):
    return text.strip().lower() == "true"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    sub = parser.add_subparsers(dest="command")
    evaluate_parser = sub.add_parser("evaluate")
    evaluate_parser.add_argument("--needs", required=True)
    evaluate_parser.add_argument("--classify-result", required=True)
    evaluate_parser.add_argument("--fork", default="false")
    for flag in ("full",) + tuple(FLAG_JOBS):
        evaluate_parser.add_argument(f"--{flag.replace('_', '-')}", default="false")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.command == "evaluate":
        with open(args.needs, encoding="utf-8") as handle:
            needs = json.load(handle)
        flags = {"full": parse_bool(args.full)}
        for flag in FLAG_JOBS:
            flags[flag] = parse_bool(getattr(args, flag))
        problems = evaluate(needs, args.classify_result, flags, parse_bool(args.fork))
        if problems:
            for problem in problems:
                print(f"ci-gate: {problem}")
            return 1
        print("ci-gate: all required jobs succeeded; skipped jobs were not required")
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
