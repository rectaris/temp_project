#!/usr/bin/env python3
"""Regression tests for the release-weight classifier (Issue #189).

The fixture change lists are the real file lists of merged pull
requests, captured from the GitHub API in git name-status format.
They pin the classification that the design consultation settled:

- PR #175, #177, #182 changed both sides of the mirrored
  execution-state core; the template side ships, so they are heavy.
- PR #184 changed only repository-side evaluation code and tests, so
  it is out of scope.
- PR #185 looks repository-only in its first files, but its full
  list reaches template harness instructions, a shipped comparison
  program, and its configuration, so it is heavy. This is the case
  that proved the file list must be fetched completely.
- PR #186 added evaluation experiment definitions and a work-log
  record, so it is out of scope.

The configuration check also runs here so the staleness detection
(unclassified tracked paths, generation references that are not
heavy, configuration entries naming nothing, contradictory rules)
is exercised by the test suite as well as by the static lint.
"""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/release-weight"


def load_classifier_module():
    spec = importlib.util.spec_from_file_location(
        "release_weight", ROOT / "scripts/release-weight.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rw = load_classifier_module()


def real_classifier():
    config = rw.load_config(str(rw.DEFAULT_CONFIG_PATH))
    problems = rw.validate_config(config)
    if problems:
        raise AssertionError(f"configuration problems: {problems}")
    copier_text = (ROOT / "copier.yml").read_text(encoding="utf-8")
    return rw.Classifier(config, rw.generation_references(copier_text)), config


class PullRequestFixtureTests(unittest.TestCase):
    """The six consultation cases keep their settled classification."""

    CASES = {
        175: rw.HEAVY,
        177: rw.HEAVY,
        182: rw.HEAVY,
        184: rw.OUT_OF_SCOPE,
        185: rw.HEAVY,
        186: rw.OUT_OF_SCOPE,
    }

    def test_pull_request_fixtures(self):
        classifier, _config = real_classifier()
        for number, want in self.CASES.items():
            fixture = FIXTURES / f"pr-{number}.txt"
            entries = rw.parse_change_list(fixture.read_text(encoding="utf-8"))
            self.assertTrue(entries, f"PR #{number} fixture is empty")
            summary = rw.summarize(classifier, entries)
            self.assertEqual(
                want,
                summary["classification"],
                f"PR #{number}: {summary['details']}",
            )


class CumulativeDiffTests(unittest.TestCase):
    """The tag-to-main diff, not the PR list, carries the final weight."""

    def test_current_unpublished_set_is_heavy(self):
        # v1.9.0..main at the time of the consultation: PR #182, #184,
        # #185, #186. Two heavy changes remain in the cumulative set.
        classifier, _config = real_classifier()
        entries = []
        for number in (182, 184, 185, 186):
            fixture = FIXTURES / f"pr-{number}.txt"
            entries += rw.parse_change_list(fixture.read_text(encoding="utf-8"))
        summary = rw.summarize(classifier, entries)
        self.assertEqual(rw.HEAVY, summary["classification"])
        self.assertGreater(summary["counts"][rw.HEAVY], 0)

    def test_fully_reverted_change_leaves_no_weight(self):
        classifier, _config = real_classifier()
        summary = rw.summarize(classifier, [])
        self.assertEqual(rw.NONE, summary["classification"])


class ConfigurationCheckTests(unittest.TestCase):
    """The staleness detection accepts the current repository."""

    def test_check_passes_on_repository(self):
        _classifier, config = real_classifier()
        problems = rw.run_check(ROOT, config, rw.validate_config(config))
        self.assertEqual([], problems)

    def test_check_rejects_a_light_rule_over_generation_machinery(self):
        _classifier, config = real_classifier()
        config["special_paths"] = {"copier.yml": rw.LIGHT}
        problems = rw.run_check(ROOT, config, rw.validate_config(config))
        self.assertTrue(
            any("generation machinery" in problem for problem in problems),
            problems,
        )

    def test_check_rejects_a_stale_light_pattern(self):
        _classifier, config = real_classifier()
        config["light_template_patterns"] = ["no-such-file.md"]
        problems = rw.run_check(ROOT, config, rw.validate_config(config))
        self.assertTrue(
            any("matches no tracked file" in problem for problem in problems),
            problems,
        )


class ReviewFindingRegressionTests(unittest.TestCase):
    """The two findings from the PR #190 review stay fixed."""

    def test_process_runtime_change_is_heavy(self):
        # validate-copier-update.py loads
        # scripts/project_workflow/process_runtime.py at runtime, so
        # a change to that file alone reaches the generation flow and
        # is heavy through generation_extra_heavy.
        classifier, _config = real_classifier()
        entries = rw.parse_change_list(
            "M\tscripts/project_workflow/process_runtime.py"
        )
        summary = rw.summarize(classifier, entries)
        self.assertEqual(rw.HEAVY, summary["classification"])

    def test_malformed_rename_record_is_rejected(self):
        # A rename record with fewer than three fields is an
        # incomplete change list, not a single-path change.
        with self.assertRaises(ValueError):
            rw.parse_change_list("R100\tdocs/guide.md")
        with self.assertRaises(ValueError):
            rw.parse_change_list("C075\tdocs/guide.md")


if __name__ == "__main__":
    unittest.main()
