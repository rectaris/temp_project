#!/usr/bin/env python3
"""Classify a change by its weight for release notification.

The release patrol decides when to ask the owner about preparing a
release. Counting merged pull requests treats a work-log entry and a
change to the shipped workflow core alike, so this classifier weighs a
change by what it reaches instead:

- heavy: the change affects the behaviour, configuration, work
  procedure, or update machinery of the projects generated from this
  template. One heavy change is enough to raise a release candidate.
- light: the change ships to generated projects but does not affect
  their behaviour or work procedure. Light changes raise a candidate
  only in bulk (see the thresholds in the configuration).
- out_of_scope: the change stays inside this repository (work logs,
  evaluation experiments, repository-only tooling). It never counts
  toward a release candidate.
- needs_review: the change cannot be classified mechanically (an
  incomplete file list, or a path whose role is not yet known). The
  safe side is to ask, never to stay silent.

The final weight of a release candidate is computed from the
cumulative diff between the latest release tag and the current main;
per-pull-request results explain the counts, the age, and the reasons.
A revert that fully cancels a heavy change removes it from that diff,
so the weight disappears with it.

Classification is mechanical and never depends on the pull request
title or on labels. The rules, in priority order:

1. An incomplete or unreadable change list is needs_review.
2. The generation and update machinery is heavy: copier.yml,
   migrations/, and every file the _tasks and _migrations entries of
   copier.yml invoke (read from copier.yml itself, never duplicated
   here), plus the indirect references listed in the configuration.
3. Under template/, the default is heavy: programs, configuration
   values, Jinja conditions and defaults, file modes, and the
   instructions, required specifications, and prompts that steer
   agents are all heavy. Only the explanatory files the
   configuration lists as light are light. Markdown is never light
   by extension alone, and comment-only program changes are not
   detected in this first version.
4. Anything that stays inside this repository is out_of_scope. A new
   path whose role cannot be determined is needs_review.

Deletions are judged by the path before deletion, and renames by
both the old and the new path, taking the heavier result. A change
that ships a generated artifact is judged by the artifact's role,
never excluded for being generated. Release-preparation changes are
excluded by content, not by title: a change limited to release
records, indexes, and baselines is out_of_scope, and a preparation
change that also touches shipped files counts by those files.

Files placed on only one side of a mirrored pair (scripts/ versus
template/.project-agent-workflow/scripts/, docs/agent/ versus
template/.project-agent-workflow/docs/agent/) produce a
dual-placement warning when the counterpart exists and is unchanged;
the weight itself follows the changed side, and the existing
alignment checks own the synchronisation failure.

The configuration lives next to this program in
release-weight-config.json and holds only what is specific to the
release decision: the template paths accepted as light, indirect
generation references, per-path overrides, and the light-change
thresholds. Facts that already live elsewhere (the template
location, the generation entry points, the managed-file inventory)
are read from copier.yml and the repository, never copied.

Usage:
    release-weight.py classify --files changed-files.txt [--truncated]
    release-weight.py check
    release-weight.py --self-test

The classify mode reads a change list in git name-status format
(status TAB path [TAB old path]) or one plain path per line, prints
one line per entry and a key=value summary, and exits 1 when the
summary classification is needs_review. The check mode validates the
configuration against the repository itself: every tracked file must
classify, every generation entry point must be heavy, configuration
entries must name existing files, and contradictory rules fail.
"""

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

HEAVY = "heavy"
LIGHT = "light"
OUT_OF_SCOPE = "out_of_scope"
NEEDS_REVIEW = "needs_review"
NONE = "none"

CATEGORIES = (HEAVY, LIGHT, OUT_OF_SCOPE, NEEDS_REVIEW)

# Severity used when one entry carries two paths (a rename): the
# heavier side decides what the entry means for generated projects.
_SEVERITY = {OUT_OF_SCOPE: 0, LIGHT: 1, NEEDS_REVIEW: 2, HEAVY: 3}

# Repository-internal areas. A change limited to these paths never
# reaches a generated project: root documentation and work records,
# evaluation material, tests, repository-only tooling and CI, and the
# root copies of agent configuration. Generation entry points under
# scripts/ are pulled out as heavy before this list applies.
_OUT_PREFIXES = (
    "docs/",
    "evals/",
    "tests/",
    "tools/",
    "scripts/",
    ".github/",
    ".codex/",
    ".agents/",
    "agents/",
    "references/",
    ".project-agent-workflow/",
    ".githooks/",
)
_OUT_EXACT = {
    "pyproject.toml",
    "uv.lock",
    "AGENTS.md",
    "README.md",
    "CHANGELOG.md",
    "SKILL.md",
    ".gitignore",
}

# Mirrored pairs: a change to one side without the other is a
# synchronisation warning, independent of the weight.
_MIRROR_PAIRS = (
    ("scripts/", "template/.project-agent-workflow/scripts/"),
    ("docs/agent/", "template/.project-agent-workflow/docs/agent/"),
)

_GENERATION_REFERENCE_RE = re.compile(r"src_path\s*\]\]/(scripts/[A-Za-z0-9_./-]+)")

DEFAULT_CONFIG_PATH = Path(__file__).resolve().with_name("release-weight-config.json")
REPO_ROOT = Path(__file__).resolve().parents[1]


def normalize_path(path):
    p = path.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p


def match_pattern(path, pattern):
    """Match one path against an exact path or a glob pattern.

    A trailing "/**" matches the whole subtree, a pattern without
    glob characters is an exact match, and any other pattern uses
    fnmatch semantics.
    """
    if pattern.endswith("/**"):
        return path == pattern[:-3] or path.startswith(pattern[:-2])
    if any(char in pattern for char in "*?["):
        return fnmatch.fnmatchcase(path, pattern)
    return path == pattern


def generation_references(copier_text):
    """Return the root scripts copier.yml invokes via _tasks/_migrations."""
    return sorted(set(_GENERATION_REFERENCE_RE.findall(copier_text)))


def load_config(config_path):
    with open(config_path, encoding="utf-8") as handle:
        config = json.load(handle)
    if not isinstance(config, dict):
        raise ValueError("configuration root must be an object")
    return config


def validate_config(config):
    """Return structural problems with a configuration dict."""
    problems = []
    if config.get("version") != 1:
        problems.append("configuration version must be 1")
    for key in ("light_template_patterns", "generation_extra_heavy"):
        value = config.get(key)
        if not isinstance(value, list) or not all(
            isinstance(item, str) and item for item in value
        ):
            problems.append(f"{key} must be a list of non-empty strings")
    special = config.get("special_paths")
    if not isinstance(special, dict):
        problems.append("special_paths must be an object")
    else:
        for path, category in special.items():
            if category not in CATEGORIES:
                problems.append(
                    f"special_paths[{path!r}] has unknown category {category!r}"
                )
    thresholds = config.get("thresholds")
    if not isinstance(thresholds, dict):
        problems.append("thresholds must be an object")
    else:
        for key in ("light_pr_count", "light_age_days"):
            value = thresholds.get(key)
            if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                problems.append(f"thresholds.{key} must be a positive integer")
    return problems


class Classifier:
    """Path classification bound to one configuration and repo state."""

    def __init__(self, config, generation_refs):
        self.light_patterns = list(config.get("light_template_patterns", []))
        self.extra_heavy = list(config.get("generation_extra_heavy", []))
        self.special = dict(config.get("special_paths", {}))
        self.generation_refs = set(generation_refs)

    def classify_path(self, path):
        """Return (category, reason) for one changed path."""
        p = normalize_path(path)
        if not p:
            return NEEDS_REVIEW, "empty-path"
        if p in self.special:
            return self.special[p], "special-path"
        if p == "copier.yml" or p.startswith("migrations/"):
            return HEAVY, "generation-machinery"
        if p in self.generation_refs:
            return HEAVY, "generation-reference"
        if any(match_pattern(p, pattern) for pattern in self.extra_heavy):
            return HEAVY, "generation-extra-heavy"
        if p.startswith("template/"):
            relative = p[len("template/"):]
            if any(
                match_pattern(relative, pattern) for pattern in self.light_patterns
            ):
                return LIGHT, "template-light-pattern"
            return HEAVY, "template-default"
        if p in _OUT_EXACT:
            return OUT_OF_SCOPE, "repository-file"
        for prefix in _OUT_PREFIXES:
            if p.startswith(prefix):
                return OUT_OF_SCOPE, f"repository-internal:{prefix}"
        return NEEDS_REVIEW, "unclassified-path"


def parse_change_list(text):
    """Parse git name-status output or a plain path list.

    Returns a list of (status, path, old_path) entries. Rename and
    copy entries carry both paths; a plain path line is a modification.

    A rename or copy record must carry exactly three fields (status,
    old path, new path). Any other field count means the change list
    is incomplete, so ValueError is raised instead of guessing: the
    caller reports the whole list as needing review.
    """
    entries = []
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.rstrip("\n").split("\t")
        if len(fields) >= 2 and re.fullmatch(r"[A-Z]\d*", fields[0]):
            status = fields[0][0]
            if status in ("R", "C"):
                if len(fields) != 3:
                    raise ValueError(
                        "rename/copy record must have exactly 3 fields: "
                        f"{line!r}"
                    )
                entries.append((status, fields[2], fields[1]))
            else:
                entries.append((status, fields[1], None))
        else:
            entries.append(("M", line.strip(), None))
    return entries


def classify_entry(classifier, entry):
    """Return (category, reason, paths) for one change entry."""
    status, path, old_path = entry
    paths = [path]
    if old_path:
        paths.append(old_path)
    results = [(classifier.classify_path(item), item) for item in paths]
    (category, reason), _ = max(
        results, key=lambda result: _SEVERITY[result[0][0]]
    )
    return category, reason, paths


def summarize(classifier, entries, truncated=False):
    """Aggregate entry results into one classification summary."""
    counts = {category: 0 for category in CATEGORIES}
    details = []
    for entry in entries:
        category, reason, paths = classify_entry(classifier, entry)
        counts[category] += 1
        details.append((category, entry, reason))
    if truncated:
        classification = NEEDS_REVIEW
    elif counts[HEAVY]:
        classification = HEAVY
    elif counts[NEEDS_REVIEW]:
        classification = NEEDS_REVIEW
    elif counts[LIGHT]:
        classification = LIGHT
    elif entries:
        classification = OUT_OF_SCOPE
    else:
        classification = NONE
    return {
        "classification": classification,
        "counts": counts,
        "details": details,
        "truncated": truncated,
    }


def dual_placement_warnings(entries, tracked):
    """Warn when one side of a mirrored pair changes without the other."""
    changed = set()
    for _status, path, old_path in entries:
        changed.add(normalize_path(path))
        if old_path:
            changed.add(normalize_path(old_path))
    warnings = []
    for path in sorted(changed):
        for root_prefix, template_prefix in _MIRROR_PAIRS:
            counterpart = None
            if path.startswith(template_prefix):
                counterpart = root_prefix + path[len(template_prefix):]
            elif path.startswith(root_prefix):
                counterpart = template_prefix + path[len(root_prefix):]
            if counterpart and counterpart in tracked and counterpart not in changed:
                warnings.append(
                    f"dual-placement counterpart not changed: {counterpart}"
                    f" (changed: {path})"
                )
    return warnings


def tracked_files(repo_root):
    """Return the repository's tracked paths, or None when unavailable."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_root), "ls-files"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return {normalize_path(line) for line in result.stdout.splitlines() if line.strip()}


def run_check(repo_root, config, config_problems):
    """Validate the configuration against the repository. Returns problems."""
    problems = list(config_problems)
    tracked = tracked_files(repo_root)
    if tracked is None:
        return problems + ["cannot list tracked files with git ls-files"]
    copier_path = repo_root / "copier.yml"
    try:
        copier_text = copier_path.read_text(encoding="utf-8")
    except OSError:
        return problems + ["cannot read copier.yml"]
    refs = generation_references(copier_text)
    classifier = Classifier(config, refs)

    # 1. Every tracked file must classify; a path whose role is not
    #    yet known means the rules have fallen behind the repository.
    for path in sorted(tracked):
        category, _reason = classifier.classify_path(path)
        if category == NEEDS_REVIEW:
            problems.append(f"unclassified tracked path: {path}")

    # 2. Every generation entry point named by copier.yml must exist
    #    and must be heavy.
    for ref in refs:
        if ref not in tracked:
            problems.append(f"generation reference is not tracked: {ref}")
        category, _reason = classifier.classify_path(ref)
        if category != HEAVY:
            problems.append(f"generation reference is not heavy: {ref} -> {category}")

    # 3. Configuration entries must name existing files, and rules
    #    must not contradict each other.
    for pattern in classifier.light_patterns:
        matches = [
            path
            for path in tracked
            if path.startswith("template/")
            and match_pattern(path[len("template/"):], pattern)
        ]
        if not matches:
            problems.append(f"light pattern matches no tracked file: {pattern}")
        for path in matches:
            if path in refs:
                problems.append(
                    f"light pattern covers a generation reference: {pattern} -> {path}"
                )
            special = classifier.special.get(path)
            if special is not None and special != LIGHT:
                problems.append(
                    f"light pattern contradicts special_paths: {pattern} -> {path}"
                )
    for pattern in classifier.extra_heavy:
        if not any(match_pattern(path, pattern) for path in tracked):
            problems.append(f"generation_extra_heavy matches no tracked file: {pattern}")
    for path, category in sorted(classifier.special.items()):
        if path not in tracked:
            problems.append(f"special_paths names an untracked path: {path}")
        if (path == "copier.yml" or path.startswith("migrations/") or path in refs) and (
            category != HEAVY
        ):
            problems.append(
                f"special_paths weakens the generation machinery: {path} -> {category}"
            )
        if category != HEAVY and any(
            match_pattern(path, pattern) for pattern in classifier.extra_heavy
        ):
            problems.append(
                f"special_paths contradicts generation_extra_heavy: {path}"
            )
    return problems


def _synthetic_classifier():
    config = {
        "version": 1,
        "light_template_patterns": ["README.md.jinja"],
        "generation_extra_heavy": ["scripts/project_workflow/process_runtime.py"],
        "special_paths": {},
        "thresholds": {"light_pr_count": 8, "light_age_days": 28},
    }
    refs = ["scripts/update_agent_model_profiles.py"]
    return Classifier(config, refs)


def self_test():
    classifier = _synthetic_classifier()
    failures = 0

    def expect_path(path, want):
        nonlocal failures
        got, _reason = classifier.classify_path(path)
        if got != want:
            failures += 1
            print(f"FAIL path {path}: {got} want {want}")
        else:
            print(f"ok   path {path} -> {got}")

    def expect_entries(entries, want, truncated=False):
        nonlocal failures
        summary = summarize(classifier, entries, truncated=truncated)
        got = summary["classification"]
        if got != want:
            failures += 1
            print(f"FAIL entries {entries}: {got} want {want}")
        else:
            print(f"ok   entries {entries} -> {got}")

    # Generation machinery and its entry points are heavy.
    expect_path("copier.yml", HEAVY)
    expect_path("migrations/v1.0.0.md", HEAVY)
    expect_path("scripts/update_agent_model_profiles.py", HEAVY)
    # A file loaded at runtime by a generation entry point is heavy
    # through generation_extra_heavy even though it sits under the
    # repository-internal scripts/ tree (validate-copier-update.py
    # loads project_workflow/process_runtime.py).
    expect_path("scripts/project_workflow/process_runtime.py", HEAVY)
    # Template content is heavy by default, including instructions
    # and configuration values; only the listed explanatory file is
    # light, and Markdown is never light by extension alone.
    expect_path("template/.project-agent-workflow/scripts/core.py", HEAVY)
    expect_path("template/.project-agent-workflow/docs/agent/SPEC_X.md", HEAVY)
    expect_path("template/.project-agent-workflow/docs/agent/policy.json", HEAVY)
    expect_path("template/AGENTS.md.jinja", HEAVY)
    expect_path("template/README.md.jinja", LIGHT)
    # Repository-internal changes never count toward a release.
    expect_path("scripts/ci-classify.py", OUT_OF_SCOPE)
    expect_path("scripts/project_workflow/agent_eval_execution.py", OUT_OF_SCOPE)
    expect_path("docs/work-log/2026-12/example.md", OUT_OF_SCOPE)
    expect_path("docs/agent/SPEC_HARNESS_EVALUATION.md", OUT_OF_SCOPE)
    expect_path("evals/experiments/example.json", OUT_OF_SCOPE)
    expect_path("tests/test-agent-eval.py", OUT_OF_SCOPE)
    expect_path("pyproject.toml", OUT_OF_SCOPE)
    expect_path("CHANGELOG.md", OUT_OF_SCOPE)
    # A new path whose role is unknown asks for review.
    expect_path("brand-new-top-level/file.txt", NEEDS_REVIEW)
    expect_path("Makefile", NEEDS_REVIEW)

    # A change touching both sides of a mirrored pair is heavy
    # through its template side (PR #175/#177/#182 shape).
    expect_entries(
        [
            ("M", "scripts/execution-state-core.py", None),
            ("M", "template/.project-agent-workflow/scripts/execution-state-core.py", None),
        ],
        HEAVY,
    )
    # A release-preparation change limited to records is out of
    # scope by content, while the same change plus a shipped file is
    # heavy.
    expect_entries(
        [
            ("M", "CHANGELOG.md", None),
            ("A", "docs/work-log/2026-12/index-record.md", None),
        ],
        OUT_OF_SCOPE,
    )
    expect_entries(
        [("M", "CHANGELOG.md", None), ("M", "template/copier.yml", None)],
        HEAVY,
    )
    # A rename out of the template keeps the heavier old side; a
    # deletion of a shipped program is heavy.
    expect_entries([("R", "docs/moved.md", "template/docs/moved.md")], HEAVY)
    expect_entries(
        [("D", "template/.project-agent-workflow/scripts/core.py", None)], HEAVY
    )
    # A fully reverted change leaves no diff; an incomplete list and
    # an unclassified path both ask for review.
    expect_entries([], NONE)
    expect_entries([("M", "docs/guide.md", None)], NEEDS_REVIEW, truncated=True)
    expect_entries([("M", "brand-new-top-level/file.txt", None)], NEEDS_REVIEW)
    expect_entries([("M", "template/README.md.jinja", None)], LIGHT)

    # A rename/copy record without exactly three fields is a
    # malformed change list: it is rejected so the caller asks for
    # review instead of classifying a guessed single path.
    for bad in ("R100\tdocs/guide.md", "C075\tdocs/guide.md", "R100\ta\tb\tc"):
        try:
            parse_change_list(bad)
        except ValueError:
            print(f"ok   malformed record rejected: {bad!r}")
        else:
            failures += 1
            print(f"FAIL malformed record accepted: {bad!r}")
    parsed = parse_change_list("R100\told.md\tnew.md")
    if parsed != [("R", "new.md", "old.md")]:
        failures += 1
        print(f"FAIL rename record parse: {parsed}")
    else:
        print("ok   rename record parses with both paths")

    # Dual-placement warnings need the tracked set.
    tracked = {
        "scripts/execution-state-core.py",
        "template/.project-agent-workflow/scripts/execution-state-core.py",
    }
    warnings = dual_placement_warnings(
        [("M", "scripts/execution-state-core.py", None)], tracked
    )
    if len(warnings) != 1:
        failures += 1
        print(f"FAIL dual-placement warnings: {warnings}")
    else:
        print("ok   dual-placement warning for a one-sided change")
    warnings = dual_placement_warnings(
        [
            ("M", "scripts/execution-state-core.py", None),
            ("M", "template/.project-agent-workflow/scripts/execution-state-core.py", None),
        ],
        tracked,
    )
    if warnings:
        failures += 1
        print(f"FAIL dual-placement warnings for a paired change: {warnings}")
    else:
        print("ok   no dual-placement warning for a paired change")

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
    classify_parser.add_argument("--truncated", action="store_true")
    classify_parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    classify_parser.add_argument("--repo-root", default=str(REPO_ROOT))
    check_parser = sub.add_parser("check")
    check_parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    check_parser.add_argument("--repo-root", default=str(REPO_ROOT))
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.command in ("classify", "check"):
        try:
            config = load_config(args.config)
        except (OSError, ValueError) as error:
            print(f"cannot load configuration: {error}", file=sys.stderr)
            return 2
        config_problems = validate_config(config)
        repo_root = Path(args.repo_root)
        if args.command == "check":
            problems = run_check(repo_root, config, config_problems)
            for problem in problems:
                print(f"FAIL {problem}")
            if problems:
                print(f"check: {len(problems)} problem(s)")
                return 1
            print("check: configuration covers the repository")
            return 0
        # classify
        if config_problems:
            for problem in config_problems:
                print(f"configuration problem: {problem}", file=sys.stderr)
            print("classification=needs_review")
            return 1
        try:
            copier_text = (repo_root / "copier.yml").read_text(encoding="utf-8")
        except OSError:
            print("classification=needs_review")
            return 1
        classifier = Classifier(config, generation_references(copier_text))
        try:
            with open(args.files, encoding="utf-8") as handle:
                entries = parse_change_list(handle.read())
        except (OSError, ValueError):
            print("classification=needs_review")
            return 1
        summary = summarize(classifier, entries, truncated=args.truncated)
        for category, (status, path, old_path), reason in summary["details"]:
            shown = f"{old_path} -> {path}" if old_path else path
            print(f"{category}\t{status}\t{shown}\t{reason}")
        tracked = tracked_files(repo_root)
        warnings = (
            dual_placement_warnings(entries, tracked) if tracked is not None else []
        )
        for warning in warnings:
            print(f"warning\t{warning}")
        counts = summary["counts"]
        print(f"classification={summary['classification']}")
        print(f"heavy={counts[HEAVY]}")
        print(f"light={counts[LIGHT]}")
        print(f"out_of_scope={counts[OUT_OF_SCOPE]}")
        print(f"needs_review={counts[NEEDS_REVIEW]}")
        print(f"warnings={len(warnings)}")
        return 1 if summary["classification"] == NEEDS_REVIEW else 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
