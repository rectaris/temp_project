#!/usr/bin/env python3
"""Classify a change for CI job selection.

The classifier maps changed file paths to the categories defined in the
CI speedup design (stage 1):

- A: documentation / specification only
- B: plan and workflow documents
- C: template and generation machinery (full run)
- D: scripts and test bodies
- E: CI configuration itself (full run)
- F: unclassified or undeterminable (full run)

Safety defaults: an empty or unreadable file list, an unclassified path,
and any full-run category all select the full job set. Multiple
categories combine as a union of their required jobs. For category D the
validate-tests-* correspondence is not narrowed per file: every
validate-tests-* job runs, and Copier-related script or test changes
additionally require the copier-update job.

Usage:
    ci-classify.py classify --files changed-files.txt
    ci-classify.py --self-test

The classify mode prints ``key=value`` lines suitable for appending to
$GITHUB_OUTPUT.
"""

import argparse
import sys

FULL_CATEGORIES = {"C", "E", "F"}

# Job-selection outputs, in the order they are printed.
OUTPUT_KEYS = (
    "classification",
    "full",
    "run_tools",
    "run_plan",
    "run_sandboxed",
    "run_copier",
    "run_minimum",
    "run_fixture_validator",
)


def categorize(path):
    """Return the category letter for one changed path."""
    p = path.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    if not p:
        return "F"
    name = p.rsplit("/", 1)[-1]
    if (
        p.startswith("template/")
        or p == "copier.yml"
        or p.startswith("migrations/")
        or p in ("pyproject.toml", "uv.lock")
    ):
        return "C"
    if p.startswith(".github/"):
        return "E"
    if (
        p.startswith(".codex/")
        or p.startswith(".agents/")
        or p.startswith("agents/")
        or p.startswith("references/")
        or name == "SKILL.md"
    ):
        return "F"
    if p.startswith(("scripts/", "tests/", "tools/", "evals/")):
        return "D"
    if p.startswith("docs/plan/") or p.startswith(".project-agent-workflow/"):
        return "B"
    if p.startswith("docs/agent/") and "PLAN" in name.upper():
        return "B"
    if p.startswith("docs/") or p.endswith(".md"):
        return "A"
    return "F"


def is_copier_related(path):
    name = path.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return "copier" in name


def classify(paths):
    """Return the output dict for a list of changed paths."""
    categories = set()
    copier_related = False
    for path in paths:
        if not path.strip():
            continue
        categories.add(categorize(path))
        if categorize(path) == "D" and is_copier_related(path):
            copier_related = True
    full = bool(categories & FULL_CATEGORIES) or not categories
    is_d = "D" in categories
    is_b = "B" in categories
    result = {
        "classification": "+".join(sorted(categories)) if categories else "F",
        "full": full,
        "run_tools": full or is_d,
        "run_plan": full or is_d or is_b,
        "run_sandboxed": full or is_d,
        "run_copier": full or copier_related,
        "run_minimum": full,
        "run_fixture_validator": full or is_d,
    }
    return result


def format_outputs(result):
    lines = []
    for key in OUTPUT_KEYS:
        value = result[key]
        if isinstance(value, bool):
            value = "true" if value else "false"
        lines.append(f"{key}={value}")
    return "\n".join(lines)


def self_test():
    cases = [
        # PR #90: a single agent-policy JSON document -> A, baseline only.
        (["docs/agent/delegation-policy.json"], "A", False, False, False),
        # PR #92: spec documents plus their template copies -> the
        # template copy makes the change a full run.
        (
            [
                "CHANGELOG.md",
                "docs/agent/SPEC_PLAN_WORKFLOW.md",
                "template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md",
            ],
            None,
            True,
            True,
            True,
        ),
        # Documentation only -> A.
        (["docs/guide.md", "README.md"], "A", False, False, False),
        # Plan documents -> B: plan jobs, but not the tools suites.
        (["docs/plan/active/123-example.md"], "B", False, False, True),
        # A script change -> D: tools suites, plan jobs, sandboxed worker.
        (["scripts/some-tool.py"], "D", False, True, True),
        # A Copier-related test change -> D plus copier-update.
        (["tests/test-copier-adoption.py"], "D", False, True, True),
        # CI configuration itself -> full.
        ([".github/workflows/ci.yml"], "E", True, True, True),
        # A template change -> full.
        (["template/copier.yml"], "C", True, True, True),
        # An unclassified new root file -> full.
        (["new-root-file.txt"], "F", True, True, True),
        # A rename whose old path is under template/ -> full, because
        # callers pass both the old and the new path.
        (["template/old.md", "docs/new.md"], None, True, True, True),
        # No files at all -> undeterminable -> full.
        ([], "F", True, True, True),
        # Mixed A + D -> union: tools and plan jobs run.
        (["docs/guide.md", "scripts/tool.py"], "A+D", False, True, True),
    ]
    failures = 0
    for paths, want_class, want_full, want_tools, want_plan in cases:
        got = classify(paths)
        problems = []
        if want_class is not None and got["classification"] != want_class:
            problems.append(f"classification={got['classification']} want {want_class}")
        if got["full"] != want_full:
            problems.append(f"full={got['full']} want {want_full}")
        if got["run_tools"] != want_tools:
            problems.append(f"run_tools={got['run_tools']} want {want_tools}")
        if got["run_plan"] != want_plan:
            problems.append(f"run_plan={got['run_plan']} want {want_plan}")
        if paths == ["scripts/some-tool.py"] and got["run_copier"]:
            problems.append("plain script change must not require copier-update")
        if paths == ["tests/test-copier-adoption.py"] and not got["run_copier"]:
            problems.append("copier-related test change must require copier-update")
        if problems:
            failures += 1
            print(f"FAIL {paths}: {'; '.join(problems)}")
        else:
            print(f"ok   {paths} -> {got['classification']}")
    if failures:
        print(f"self-test: {failures} failure(s)")
        return 1
    print("self-test: all cases passed")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    sub = parser.add_subparsers(dest="command")
    classify_parser = sub.add_parser("classify")
    classify_parser.add_argument("--files", required=True)
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.command == "classify":
        try:
            with open(args.files, encoding="utf-8") as handle:
                paths = [line.strip() for line in handle if line.strip()]
        except OSError:
            paths = []
        print(format_outputs(classify(paths)))
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
