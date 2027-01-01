#!/usr/bin/env python3
"""Behavior tests for the pre-update policy generation guard (Issue #291)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "scripts/check-policy-before-update.py"
POLICY_RELATIVE = Path("docs/agent/delegation-policy.json")

NECESSITY_1_POLICY = {
    "schema_version": 1,
    "policy_version": "necessity-1",
    "repeat_policy": "necessity",
    "execution_mode": "parent_direct",
    "owner_instruction": None,
    "owner_source": None,
    "controller_adoption_commit": None,
    "safety": {
        "independent_review": True,
        "mandatory_validation": True,
        "subscription_only": True,
        "new_payment": False,
        "scope_expansion": False,
        "refusal_bypass": False,
    },
    "historical_references": [],
    "unknown_historical_consumption": True,
}

NECESSITY_2_POLICY = {
    **NECESSITY_1_POLICY,
    "schema_version": 2,
    "policy_version": "necessity-2",
    "write_delegation": {"state": "trial"},
}


def run_guard(destination: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(GUARD), "--destination", str(destination)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def write_policy(destination: Path, content: str) -> Path:
    policy = destination / POLICY_RELATIVE
    policy.parent.mkdir(parents=True, exist_ok=True)
    policy.write_text(content, encoding="utf-8")
    return policy


class PolicyGenerationGuardTest(unittest.TestCase):
    def test_necessity_1_policy_is_accepted_and_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp)
            raw = json.dumps(NECESSITY_1_POLICY, indent=2) + "\n"
            policy = write_policy(destination, raw)

            result = run_guard(destination)

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('"accepted"', result.stdout)
            self.assertEqual(policy.read_text(encoding="utf-8"), raw)

    def test_necessity_2_policy_stops_the_update_and_changes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp)
            raw = json.dumps(NECESSITY_2_POLICY, indent=2) + "\n"
            policy = write_policy(destination, raw)

            result = run_guard(destination)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("stopped before any change was applied", result.stderr)
            self.assertIn("necessity-2", result.stderr)
            self.assertIn("schema_version=2", result.stderr)
            self.assertEqual(policy.read_text(encoding="utf-8"), raw)

    def test_missing_policy_file_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp)

            result = run_guard(destination)

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('"no_policy_file"', result.stdout)

    def test_unreadable_policy_stops_the_update(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp)
            policy = write_policy(destination, "{not json\n")

            result = run_guard(destination)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("could not be read as JSON", result.stderr)
            self.assertEqual(policy.read_text(encoding="utf-8"), "{not json\n")

    def test_unknown_generation_stops_the_update(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp)
            unknown = {**NECESSITY_1_POLICY, "schema_version": 3, "policy_version": "necessity-3"}
            write_policy(destination, json.dumps(unknown, indent=2) + "\n")

            result = run_guard(destination)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("necessity-3", result.stderr)

    def test_mismatched_generation_pair_stops_the_update(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp)
            mismatched = {**NECESSITY_1_POLICY, "policy_version": "necessity-2"}
            write_policy(destination, json.dumps(mismatched, indent=2) + "\n")

            result = run_guard(destination)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("necessity-2", result.stderr)

    def test_boolean_schema_version_stops_the_update(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp)
            boolean_schema = {**NECESSITY_1_POLICY, "schema_version": True}
            write_policy(destination, json.dumps(boolean_schema, indent=2) + "\n")

            result = run_guard(destination)

            self.assertNotEqual(result.returncode, 0)

    def test_migration_is_registered_for_before_stage(self) -> None:
        copier_yml = (ROOT / "copier.yml").read_text(encoding="utf-8")
        self.assertIn("scripts/check-policy-before-update.py", copier_yml)
        self.assertIn("version: v1.13.4", copier_yml)


if __name__ == "__main__":
    unittest.main()
