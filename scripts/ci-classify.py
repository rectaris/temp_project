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
additionally require the copier-update job. Changes to the
minimum-compatibility test or its direct inputs additionally require
the minimum-compatibility job.

This program and ci-gate.py live in scripts/ (the root AGENTS.md keeps
deterministic checks in scripts/ or tests/, and scripts/lint-python.py
covers that scope), but they are CI machinery, so categorize() still
classifies them as category E.

The verify-light mode decides whether a main merge commit may use the
light job set: it prints light=true only when the workflow-runs payload
contains a completed, successful CI run for the exact pull request
head commit whose head repository is this repository itself. A run for
a fork pull request does not qualify: the fork guards skip the heavy
jobs (copier-update, plan-execution-state, sandboxed-plan-worker) on
such runs, so accepting it would skip those jobs on main as well and
leave them unexecuted until the nightly run. Tree equality alone is
not evidence that verification succeeded, so missing or unsuccessful
evidence prints light=false and the caller falls back to the full set.

Usage:
    ci-classify.py classify --files changed-files.txt
    ci-classify.py verify-light --runs workflow-runs.json --head-sha <sha>
    ci-classify.py --self-test

The classify mode prints ``key=value`` lines suitable for appending to
$GITHUB_OUTPUT.
"""

import argparse
import json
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
    if p in ("scripts/ci-classify.py", "scripts/ci-gate.py"):
        # CI machinery itself, kept in scripts/ for the repository's
        # deterministic-check layout and Python lint coverage.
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


# The minimum-compatibility test (tests/copier-minimum.sh) and the
# inputs it executes directly. Its only CI execution is the
# minimum-compatibility job, so a change to any of these must select
# that job even when the change is not a full run.
MINIMUM_RELATED_PATHS = {
    "tests/copier-minimum.sh",
    "tests/fixtures/docs.answers.yml",
    "scripts/check-copier-template.py",
}


def is_minimum_related(path):
    p = path.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p in MINIMUM_RELATED_PATHS


def _repo_full_name(run, key):
    repo = run.get(key)
    if isinstance(repo, dict):
        name = repo.get("full_name")
        if isinstance(name, str) and name:
            return name
    return None


def light_eligible(payload, head_sha):
    """Return True only for a completed successful CI run on head_sha.

    ``payload`` is the decoded JSON of the GitHub workflow-runs list
    API for this repository's CI workflow. The qualifying run must be
    a non-fork run: its head repository must be present and equal to
    its base repository, because fork pull request runs skip the
    fork-exempt heavy jobs and therefore do not prove full coverage.
    A run without repository evidence does not qualify.
    """
    if not isinstance(payload, dict) or not head_sha:
        return False
    runs = payload.get("workflow_runs")
    if not isinstance(runs, list):
        return False
    for run in runs:
        if not isinstance(run, dict):
            continue
        if run.get("head_sha") != head_sha:
            continue
        if run.get("status") != "completed" or run.get("conclusion") != "success":
            continue
        base_name = _repo_full_name(run, "repository")
        head_name = _repo_full_name(run, "head_repository")
        if base_name is not None and base_name == head_name:
            return True
    return False


def classify(paths):
    """Return the output dict for a list of changed paths."""
    categories = set()
    copier_related = False
    minimum_related = False
    for path in paths:
        if not path.strip():
            continue
        categories.add(categorize(path))
        if categorize(path) == "D" and is_copier_related(path):
            copier_related = True
        if categorize(path) == "D" and is_minimum_related(path):
            minimum_related = True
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
        "run_minimum": full or minimum_related,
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
                "docs/agent/SPEC_PRESERVED_PLANS.md",
                "template/.project-agent-workflow/docs/agent/SPEC_PRESERVED_PLANS.md",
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
        # The minimum-compatibility test itself -> D, and its own job.
        (["tests/copier-minimum.sh"], "D", False, True, True),
        # A direct input of the minimum-compatibility test -> D.
        (["tests/fixtures/docs.answers.yml"], "D", False, True, True),
        (["scripts/check-copier-template.py"], "D", False, True, True),
        # The CI classifier/gate themselves -> E (full), even though
        # they live in scripts/.
        (["scripts/ci-classify.py"], "E", True, True, True),
        (["scripts/ci-gate.py"], "E", True, True, True),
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
        if paths == ["tests/copier-minimum.sh"] and not got["run_minimum"]:
            problems.append(
                "minimum-compatibility test change must require minimum-compatibility"
            )
        if paths == ["tests/fixtures/docs.answers.yml"] and not got["run_minimum"]:
            problems.append(
                "minimum-compatibility fixture change must require minimum-compatibility"
            )
        if paths == ["scripts/check-copier-template.py"] and not got["run_minimum"]:
            problems.append(
                "minimum-compatibility input change must require minimum-compatibility"
            )
        if paths == ["scripts/some-tool.py"] and got["run_minimum"]:
            problems.append("plain script change must not require minimum-compatibility")
        if problems:
            failures += 1
            print(f"FAIL {paths}: {'; '.join(problems)}")
        else:
            print(f"ok   {paths} -> {got['classification']}")
    light_cases = [
        # A completed successful non-fork run for the exact head commit.
        (
            {"workflow_runs": [
                {
                    "head_sha": "abc",
                    "status": "completed",
                    "conclusion": "success",
                    "repository": {"full_name": "rectaris/temp_project"},
                    "head_repository": {"full_name": "rectaris/temp_project"},
                }
            ]},
            "abc",
            True,
        ),
        # A completed successful fork run -> no light run: the fork
        # guards skipped the heavy jobs, so coverage is incomplete.
        (
            {"workflow_runs": [
                {
                    "head_sha": "abc",
                    "status": "completed",
                    "conclusion": "success",
                    "repository": {"full_name": "rectaris/temp_project"},
                    "head_repository": {"full_name": "someone/temp_project"},
                }
            ]},
            "abc",
            False,
        ),
        # A successful run without repository evidence -> no light run.
        (
            {"workflow_runs": [
                {"head_sha": "abc", "status": "completed", "conclusion": "success"}
            ]},
            "abc",
            False,
        ),
        # Only a failed run -> no light run.
        (
            {"workflow_runs": [
                {"head_sha": "abc", "status": "completed", "conclusion": "failure"}
            ]},
            "abc",
            False,
        ),
        # Only a cancelled run -> no light run.
        (
            {"workflow_runs": [
                {"head_sha": "abc", "status": "completed", "conclusion": "cancelled"}
            ]},
            "abc",
            False,
        ),
        # A run still in progress -> no light run yet.
        (
            {"workflow_runs": [
                {"head_sha": "abc", "status": "in_progress", "conclusion": None}
            ]},
            "abc",
            False,
        ),
        # Success for a different commit -> no light run.
        (
            {"workflow_runs": [
                {"head_sha": "def", "status": "completed", "conclusion": "success"}
            ]},
            "abc",
            False,
        ),
        # No runs at all -> no light run.
        ({"workflow_runs": []}, "abc", False),
        # A malformed payload -> no light run.
        ({"unexpected": True}, "abc", False),
    ]
    for payload, head_sha, want in light_cases:
        got_light = light_eligible(payload, head_sha)
        if got_light != want:
            failures += 1
            print(f"FAIL light {payload} @{head_sha}: light={got_light} want {want}")
        else:
            print(f"ok   light @{head_sha} -> {got_light}")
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
    light_parser = sub.add_parser("verify-light")
    light_parser.add_argument("--runs", required=True)
    light_parser.add_argument("--head-sha", required=True)
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.command == "verify-light":
        try:
            with open(args.runs, encoding="utf-8") as handle:
                payload = json.load(handle)
        except (OSError, ValueError):
            payload = None
        print(f"light={'true' if light_eligible(payload, args.head_sha) else 'false'}")
        return 0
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
