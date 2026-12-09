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
"""

from __future__ import annotations

import importlib.util
import os
import sys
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


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit(f"Usage: {argv[0]} <group>")
    group = argv[1]
    tests = list(flatten(load_aggregate()))
    selected = select(group, tests)
    print(f"validation tools group {group}: {selected.countTestCases()} of {len(tests)} tests")
    result = unittest.TextTestRunner(verbosity=1).run(selected)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
