#!/usr/bin/env python3
"""Shard runner for the validation-tools aggregate suite.

tests/test-validation-tools.py stays the single registration surface:
it imports every validation_tools test class, and running it directly
still runs the whole suite. This runner loads that aggregate, groups
its tests by the module each test class lives in, and runs one group,
so CI can execute the heavy modules in parallel jobs.

The named groups below partition the discovered modules: a module
named in two groups, or a named module the aggregate no longer
provides, fails the run instead of silently changing coverage. Any
module not named here falls into the "rest" group, so a newly added
module is always executed exactly once.

MEASUREMENT BRANCH (Issue #141): this copy of the runner additionally
records per-method durations (see TimingTextTestResult). The change is
disposable measurement instrumentation for a single CI run; it is not
intended to be merged.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
import unittest

GROUPS: dict[str, frozenset[str]] = {
    "intake": frozenset({"validation_tools.pr_review_intake"}),
    "worktrees": frozenset({"validation_tools.worktrees"}),
    "plan": frozenset(
        {"validation_tools.plan", "validation_tools.plan_authoring"}
    ),
}
REST = "rest"


def flatten(suite: unittest.TestSuite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def load_aggregate() -> unittest.TestSuite:
    tests_dir = os.path.dirname(os.path.abspath(__file__))
    # Script execution puts this script's directory on sys.path; mirror
    # that for the aggregate, which imports the validation_tools package.
    if tests_dir not in sys.path:
        sys.path.insert(0, tests_dir)
    spec = importlib.util.spec_from_file_location(
        "test_validation_tools", os.path.join(tests_dir, "test-validation-tools.py")
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return unittest.defaultTestLoader.loadTestsFromModule(module)


def select(group: str, tests: list) -> unittest.TestSuite:
    by_module: dict[str, list] = {}
    for test in tests:
        by_module.setdefault(test.__class__.__module__, []).append(test)
    named: set[str] = set()
    for modules in GROUPS.values():
        overlap = named & modules
        if overlap:
            raise SystemExit(
                f"validation tools shard groups overlap: {sorted(overlap)}"
            )
        named |= modules
    missing = named - set(by_module)
    if missing:
        raise SystemExit(
            "validation tools shard groups name modules the aggregate "
            f"does not provide: {sorted(missing)}"
        )
    if group == REST:
        selected = [
            test
            for module_name, module_tests in by_module.items()
            if module_name not in named
            for test in module_tests
        ]
    elif group in GROUPS:
        selected = [
            test for module_name in GROUPS[group] for test in by_module[module_name]
        ]
    else:
        raise SystemExit(
            f"unknown validation tools shard group: {group} "
            f"(choose from {sorted(GROUPS)} or {REST})"
        )
    return unittest.TestSuite(selected)


class TimingTextTestResult(unittest.TextTestResult):
    """TextTestResult that records per-method durations.

    MEASUREMENT ONLY (Issue #141, disposable branch): records the
    wall-clock duration of every test method so CI logs can be mined
    for method-level timings. Execution order and test semantics are
    unchanged; timings are printed by main() after the run finishes.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.timings: list[dict] = []
        self._started_at: float | None = None
        self._outcome = "success"

    def startTest(self, test):
        super().startTest(test)
        self._outcome = "success"
        self._started_at = time.perf_counter()

    def addSuccess(self, test):
        self._outcome = "success"
        super().addSuccess(test)

    def addFailure(self, test, err):
        self._outcome = "failure"
        super().addFailure(test, err)

    def addError(self, test, err):
        self._outcome = "error"
        super().addError(test, err)

    def addSkip(self, test, reason):
        self._outcome = "skipped"
        super().addSkip(test, reason)

    def addExpectedFailure(self, test, err):
        self._outcome = "expected-failure"
        super().addExpectedFailure(test, err)

    def addUnexpectedSuccess(self, test):
        self._outcome = "unexpected-success"
        super().addUnexpectedSuccess(test)

    def addSubTest(self, test, subtest, err):
        if err is not None:
            self._outcome = "failure"
        super().addSubTest(test, subtest, err)

    def stopTest(self, test):
        started_at = self._started_at
        super().stopTest(test)
        elapsed = time.perf_counter() - started_at if started_at is not None else 0.0
        self._started_at = None
        self.timings.append(
            {
                "id": test.id(),
                "seconds": round(elapsed, 3),
                "outcome": self._outcome,
            }
        )


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit(f"Usage: {argv[0]} <group>")
    group = argv[1]
    tests = list(flatten(load_aggregate()))
    selected = select(group, tests)
    print(f"validation tools group {group}: {selected.countTestCases()} of {len(tests)} tests")
    result = unittest.TextTestRunner(
        verbosity=1, resultclass=TimingTextTestResult
    ).run(selected)
    # Measurement output (Issue #141): one machine-readable line per
    # test method, printed only after the run so test output and the
    # standard result summary stay untouched.
    total = 0.0
    for entry in result.timings:
        total += entry["seconds"]
        print("MEASURE " + json.dumps(entry), flush=True)
    print(
        f"MEASURE-SUMMARY group={group} methods={len(result.timings)} "
        f"total_seconds={total:.3f}",
        flush=True,
    )
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
