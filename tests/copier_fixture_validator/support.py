"""Shared fixtures, repository paths, and the inherited contract test base.

Every fixture used by the Copier fixture validator tests is written here. The
runtime candidate `tests/copier-update.sh` is never read as expected output and
is never executed, so the contract is proven against supplied bytes only.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
_SCRIPTS = str(ROOT / "scripts")
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from project_workflow import copier_fixture_validator  # noqa: E402
from project_workflow import shell_execution  # noqa: E402
from project_workflow import shell_functions  # noqa: E402
from project_workflow import shell_lexical  # noqa: E402
from project_workflow.copier_fixture_validator import (  # noqa: E402
    CopierFixtureError,
    INVENTORY_PATH,
    RULE_COMMAND_SHADOWING,
    RULE_DIRECT_INVOCATION,
    RULE_INVENTORY_REGION,
    RULE_STRUCTURE,
    RULE_UNACCEPTED_COMMAND,
    RULE_UNRESOLVED_DISPATCH,
    RULE_VERSION_COMMIT,
    RULES,
    check,
    declared_paths,
    main,
    read_inventory,
    validate,
)


VALIDATOR = ROOT / "scripts/project_workflow/copier_fixture_validator.py"

# The update source paths the inventory every fixture in this file reads
# declares. The contract is proven against these supplied declarations rather
# than against whatever inventory the repository happens to ship.
DECLARED = (
    "copier.yml",
    "template/.project-agent-workflow/README.md",
)

PROLOGUE = """#!/bin/sh
set -eu

root=$1
tmp=$(CDPATH= cd -- "$2" && pwd -P)
project="$tmp/project"
update_source="$tmp/update-source"
inventory="$root/tests/fixtures/fixture-source-inventory.txt"
attempt_state="$project/.git/attempt.json"
ready_file="$tmp/guardian-ready"
release_file="$tmp/guardian-release"
guardian_pid=0
update_pid=

fixture_git() {
  repository=$1
  shift
  git -C "$repository" "$@"
}

cleanup() {
  result=$?
  rm -f "$release_file"
  if [ "$guardian_pid" -gt 0 ]; then
    kill -TERM "$guardian_pid" 2>/dev/null || true
  fi
  exit "$result"
}
trap cleanup EXIT HUP INT TERM
"""

INVENTORY_REGION = """
while IFS= read -r candidate_path || [ -n "$candidate_path" ]; do
  cp "$root/$candidate_path" "$update_source/$candidate_path"
  fixture_git "$update_source" add -- "$candidate_path"
done < "$inventory"
"""

VERSION_COMMITS = """
fixture_git "$update_source" commit -qm "Create the v1.4.4 boundary"
fixture_git "$update_source" tag v1.4.4
fixture_git "$update_source" commit -qm "Create the v1.4.5 boundary"
fixture_git "$update_source" tag v1.4.5
"""

# Stage D-5R B4 (#136) retired the v1.4.5 validation-witness migration
# transition, so the shared compliant fixture no longer writes one: the
# former WITHOUT_TRANSITION fixture is now the compliant basis, and the
# name is kept as an alias for the domains that build on it.
COMPLIANT = PROLOGUE + INVENTORY_REGION + VERSION_COMMITS
WITHOUT_TRANSITION = COMPLIANT


class ContractSupportTest(unittest.TestCase):
    declared: tuple[str, ...] = DECLARED
    # No library is bound by default, so every fixture written here is proven
    # against its own supplied bytes. The sourced-library cases bind theirs.
    sourced: dict[str, str] = {}

    def rules(self, source: str) -> list[str]:
        return [
            finding.rule for finding in check(source, self.declared, self.sourced)
        ]

    def messages(self, source: str) -> str:
        return "\n".join(
            str(finding) for finding in check(source, self.declared, self.sourced)
        )

    def assert_accepted(self, source: str) -> None:
        findings = check(source, self.declared, self.sourced)
        self.assertEqual(findings, (), self.messages(source))

    def assert_rejected(self, source: str, rule: str, expected: str) -> None:
        findings = check(source, self.declared, self.sourced)
        self.assertTrue(findings, "the mutated fixture was accepted")
        self.assertIn(rule, [finding.rule for finding in findings], self.messages(source))
        matching = [
            finding for finding in findings if finding.rule == rule and expected in finding.message
        ]
        self.assertTrue(matching, self.messages(source))

    def mutate(self, original: str, replacement: str, source: str = COMPLIANT) -> str:
        self.assertIn(original, source)
        return source.replace(original, replacement, 1)

    def remove(self, original: str, source: str = COMPLIANT) -> str:
        return self.mutate(original, "", source)
