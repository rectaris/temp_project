#!/usr/bin/env python3
"""Shard runner for the validation-tools aggregate suite.

tests/test-validation-tools.py stays the single registration surface:
it imports every validation_tools test class, and running it directly
still runs the whole suite. This runner loads that aggregate and runs
one shard of it, so CI can execute the suite in parallel jobs.

Which methods belong to which shard is fixed by the committed
assignment table (tests/validation-tools-assignment.json), generated
from measured per-method timings by
tests/generate-validation-tools-assignment.py (Issue #141). Before
running anything, this runner collates the aggregate's test IDs
against the table: an unassigned ID, a duplicate ID, an ID the
aggregate no longer provides, or an unknown shard name fails the run
with the offending IDs listed, instead of silently changing coverage.
A newly added test therefore stops CI until it is assigned in the
table; it is never dropped and never falls into a catch-all shard.

Within a shard, tests execute sequentially in aggregate enumeration
order, so methods assigned as one split-prohibition group keep their
relative order.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import unittest

DEFAULT_ASSIGNMENT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "validation-tools-assignment.json"
)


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


def load_assignment(path: str) -> tuple[list[str], dict[str, str]]:
    with open(path, encoding="utf-8") as handle:
        table = json.load(handle)
    header = table["header"]
    shard_names = [f"shard-{i + 1}" for i in range(int(header["shard_count"]))]
    assignment: dict[str, str] = {}
    duplicates: list[str] = []
    for entry in table["entries"]:
        test_id = entry["id"]
        if test_id in assignment:
            duplicates.append(test_id)
        assignment[test_id] = entry["shard"]
    if duplicates:
        raise SystemExit(
            "validation tools assignment lists duplicate test IDs: "
            f"{sorted(set(duplicates))}"
        )
    unknown = sorted({shard for shard in assignment.values()} - set(shard_names))
    if unknown:
        raise SystemExit(
            f"validation tools assignment uses unknown shards: {unknown} "
            f"(choose from {shard_names})"
        )
    return shard_names, assignment


def collate(tests: list, assignment: dict[str, str]) -> None:
    discovered = [test.id() for test in tests]
    discovered_set = set(discovered)
    if len(discovered) != len(discovered_set):
        raise SystemExit("the aggregate provides duplicate test IDs")
    unassigned = sorted(discovered_set - set(assignment))
    extinct = sorted(set(assignment) - discovered_set)
    problems = []
    if unassigned:
        problems.append(f"unassigned test IDs: {unassigned}")
    if extinct:
        problems.append(f"assignment IDs the aggregate does not provide: {extinct}")
    if problems:
        raise SystemExit(
            "validation tools assignment does not match the aggregate suite; "
            + "; ".join(problems)
        )


def select(shard: str, tests: list, assignment: dict[str, str]) -> unittest.TestSuite:
    selected = [test for test in tests if assignment[test.id()] == shard]
    return unittest.TestSuite(selected)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shard", help="shard name from the assignment table, e.g. shard-1")
    parser.add_argument("--assignment", default=DEFAULT_ASSIGNMENT)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="collate the table against the aggregate and print per-shard counts, without running tests",
    )
    args = parser.parse_args(argv)

    shard_names, assignment = load_assignment(args.assignment)
    if args.shard not in shard_names:
        raise SystemExit(
            f"unknown validation tools shard: {args.shard} (choose from {shard_names})"
        )
    tests = list(flatten(load_aggregate()))
    collate(tests, assignment)
    selected = select(args.shard, tests, assignment)
    print(
        f"validation tools shard {args.shard}: "
        f"{selected.countTestCases()} of {len(tests)} tests"
    )
    if args.check_only:
        for name in shard_names:
            count = sum(1 for test in tests if assignment[test.id()] == name)
            print(f"  {name}: {count} tests")
        return 0
    result = unittest.TextTestRunner(verbosity=1).run(selected)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
