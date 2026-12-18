#!/usr/bin/env python3
"""Behavior tests for the local paired harness comparison command.

The fixtures in this suite are synthetic. They establish what the command
reports from supplied records. They are never observed model performance.

Run with ``--generated`` to compare the root wrapper against an isolated
rendered generated-project command over the same portable fixtures.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ROOT_COMMAND = ROOT / "scripts/compare-harness-runs.py"
TEMPLATE_COMMAND = ROOT / "template/.project-agent-workflow/scripts/compare-harness-runs.py"
GENERATED_RELATIVE = ".project-agent-workflow/scripts/compare-harness-runs.py"

RUNTIME = {"cli_version": "1.4.5", "tool_versions": {"git": "2.43.0", "python": "3.12.3"}}
ALTERNATE_RUNTIME = {"cli_version": "1.4.6", "tool_versions": {"git": "2.43.0", "python": "3.12.3"}}
# Schema-2 dimensions declare the harness runtime in the split shape: the CLI
# name and the version numbers are separate fields. Schema 1 above keeps the
# historical shape unchanged.
NAMED_RUNTIME = {
    "cli_name": "codex-cli",
    "cli_version": "1.4.5",
    "tool_versions": {"git": "2.43.0", "python": "3.12.3"},
}
NAMED_ALTERNATE_RUNTIME = {
    "cli_name": "opencode",
    "cli_version": "1.4.6",
    "tool_versions": {"git": "2.43.0", "python": "3.12.3"},
}
INTERVENTION_RULE = "One intervention is one human message that changes the task after it starts."
ORDERING_ATTESTATION = b"reviewed by an independent reviewer before any run outcome existed\n"

CASE_IDS = ("small-fix", "cross-file-change")


def sha(tag: str) -> str:
    return "sha256:" + hashlib.sha256(tag.encode("utf-8")).hexdigest()


def digest_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def configuration(
    slot: str,
    model: str,
    instructions: str,
    *,
    runtime: dict | None = None,
    effort: str | None = "medium",
) -> dict:
    return {
        "slot": slot,
        "declared_model": model,
        "reasoning_settings": (
            {"supported": True, "effort": effort}
            if effort is not None
            else {"supported": False, "effort": None}
        ),
        "instruction_asset_digests": {"AGENTS.md": sha(instructions)},
        "runtime": runtime or RUNTIME,
        "configuration_digest": sha(f"configuration:{slot}"),
    }


def case(case_id: str, fixture_kind: str = "operational") -> dict:
    return {
        "case_id": case_id,
        "task_digest": sha(f"task:{case_id}"),
        "acceptance_digest": sha(f"acceptance:{case_id}"),
        "rubric_digest": sha(f"rubric:{case_id}"),
        "fixture_kind": fixture_kind,
    }


def protocol(
    *,
    fixture_kind: str = "operational",
    repetitions: int = 2,
    holdout_status: str = "withheld",
    ordering_status: str | None = "independently_reviewed",
    include_candidate: bool = True,
    candidate_effort: str | None = "medium",
    candidate_runtime: dict | None = None,
    candidate_model: str | None = None,
    new_instructions: str = "instructions-current",
) -> dict:
    configurations = {
        "old_model_current_instructions": configuration(
            "old_model_current_instructions", "model-old", "instructions-current"
        ),
        "new_model_current_instructions": configuration(
            "new_model_current_instructions", "model-new", new_instructions
        ),
    }
    if include_candidate:
        configurations["new_model_candidate_instructions"] = configuration(
            "new_model_candidate_instructions",
            candidate_model or "model-new",
            "instructions-candidate",
            runtime=candidate_runtime,
            effort=candidate_effort,
        )
    ordering = None
    if ordering_status is not None:
        ordering = {
            "status": ordering_status,
            "reviewer_identity": "independent-reviewer-1",
            "source": "parent-owned attestation outside the repository",
            "attestation_digest": digest_bytes(ORDERING_ATTESTATION),
        }
    cases = [case(case_id, fixture_kind) for case_id in CASE_IDS]
    return {
        "schema_version": 1,
        "protocol_id": "harness-comparison-fixture",
        "repository_baseline": sha("baseline"),
        "invariant_digest": sha("invariant"),
        "authority_digest": sha("authority"),
        "configurations": configurations,
        "cases": cases,
        "repetitions": repetitions,
        "budget": {"max_total_runs": 256, "max_elapsed_seconds": 86400.0},
        "metric_boundaries": {
            "elapsed_seconds": "task_start_to_terminal_outcome",
            "billed_cost": "directly_recorded_billed_amount",
            "human_interventions": INTERVENTION_RULE,
        },
        "decision_limits": {
            "require_all_critical_pass": True,
            "min_quality_pass_delta": 0.0,
            "max_elapsed_ratio": 1.5,
            "max_cost_ratio": 1.5,
            "max_additional_interventions": 0,
        },
        "freeze": {
            "declared_frozen_at": "2026-09-01T00:00:00Z",
            "holdout_status": holdout_status,
            "ordering_evidence": ordering,
        },
    }


OBSERVED_MODEL_BY_SLOT = {
    "old_model_current_instructions": "model-old",
    "new_model_current_instructions": "model-new",
    "new_model_candidate_instructions": "model-new",
}

# The effective instructions a run actually loaded. They match the declared
# assets of the slot, so a controlled roster confirms its declaration instead of
# leaving it unobserved.
LOADED_INSTRUCTIONS_BY_SLOT = {
    "old_model_current_instructions": "instructions-current",
    "new_model_current_instructions": "instructions-current",
    "new_model_candidate_instructions": "instructions-candidate",
}


def evidence_payloads(records: list[dict]) -> list[bytes]:
    """Every raw evidence file a roster declares, in a stable order."""

    tags: list[str] = []
    for record in records:
        key = record["slot"] if "slot" in record else record["configuration_id"]
        cell = f"{key}/{record['case_id']}#{record['repetition']}"
        tags.append(f"transcript:{cell}")
        if record["quality"]["judgment"] is not None:
            tags.append(f"judgment:{cell}")
    return [tag.encode("utf-8") for tag in dict.fromkeys(tags)]


def observation(
    slot: str,
    case_id: str,
    repetition: int,
    *,
    outcome: str = "completed",
    acceptance_result: str = "pass",
    judgment_kind: str = "deterministic_test",
    quality_observed: bool = True,
    critical_violation: bool = False,
    elapsed: float | None = 100.0,
    cost: float | None = 1.0,
    interventions: int | None = 0,
    model_identity: str | None = None,
    model_observed: bool = True,
    runtime: dict | None = None,
    runtime_observed: bool = True,
    loading_observed: bool = True,
    host_instructions: str = "known",
    fixture_kind: str = "operational",
    reasoning_effort: str | None = "medium",
    loaded_instructions: str | None = None,
) -> dict:
    cell = f"{slot}/{case_id}#{repetition}"
    quality: dict = {"status": "not_observed", "acceptance_result": None, "judgment": None}
    if quality_observed:
        quality = {
            "status": "observed",
            "acceptance_result": acceptance_result,
            "judgment": {
                "kind": judgment_kind,
                "identity": "focused-acceptance-check",
                "source_evidence_digest": sha(f"judgment:{cell}"),
                "reviewer_provenance": "independent-reviewer-2 session 7",
                "acceptance_item_digest": sha(f"acceptance:{case_id}"),
                "rubric_digest": sha(f"rubric:{case_id}"),
            },
        }
    return {
        "schema_version": 1,
        "protocol_id": "harness-comparison-fixture",
        "slot": slot,
        "case_id": case_id,
        "repetition": repetition,
        "task_digest": sha(f"task:{case_id}"),
        "acceptance_digest": sha(f"acceptance:{case_id}"),
        "repository_baseline": sha("baseline"),
        "invariant_digest": sha("invariant"),
        "authority_digest": sha("authority"),
        "configuration_digest": sha(f"configuration:{slot}"),
        "fixture_kind": fixture_kind,
        "observed_model": (
            {
                "status": "observed",
                "identity": model_identity or OBSERVED_MODEL_BY_SLOT[slot],
                "resolved_snapshot": None,
            }
            if model_observed
            else {"status": "not_observed", "identity": None, "resolved_snapshot": None}
        ),
        "observed_reasoning_settings": {
            "status": "observed",
            "supported": reasoning_effort is not None,
            "effort": reasoning_effort,
        },
        "observed_runtime": (
            {
                "status": "observed",
                "cli_version": (runtime or RUNTIME)["cli_version"],
                "tool_versions": (runtime or RUNTIME)["tool_versions"],
            }
            if runtime_observed
            else {"status": "not_observed", "cli_version": None, "tool_versions": None}
        ),
        "instruction_loading": (
            {
                "status": "observed",
                "effective_instruction_digests": {
                    "AGENTS.md": sha(
                        loaded_instructions or LOADED_INSTRUCTIONS_BY_SLOT[slot]
                    )
                },
                "host_instructions": host_instructions,
            }
            if loading_observed
            else {
                "status": "not_observed",
                "effective_instruction_digests": None,
                "host_instructions": host_instructions,
            }
        ),
        "outcome": outcome,
        "quality": quality,
        "critical_violation": critical_violation,
        "elapsed_seconds": (
            {"status": "observed", "value": elapsed}
            if elapsed is not None
            else {"status": "not_observed", "value": None}
        ),
        "billed_cost": (
            {"status": "observed", "amount": cost, "currency": "USD"}
            if cost is not None
            else {"status": "not_observed", "amount": None, "currency": None}
        ),
        "human_interventions": (
            {
                "status": "observed",
                "count": interventions,
                "counting_rule_digest": sha(INTERVENTION_RULE),
            }
            if interventions is not None
            else {
                "status": "not_observed",
                "count": None,
                "counting_rule_digest": sha(INTERVENTION_RULE),
            }
        ),
        "evidence_digests": {"external_transcript": sha(f"transcript:{cell}")},
    }


# One passing roster where the candidate is strictly better on both axes.
FAILING_CELLS = {
    "old_model_current_instructions": {("small-fix", 1), ("cross-file-change", 2)},
    "new_model_current_instructions": {("cross-file-change", 2)},
    "new_model_candidate_instructions": set(),
}


def adoptable_observations(slots: tuple[str, ...] | None = None) -> list[dict]:
    records = []
    for slot in slots or tuple(OBSERVED_MODEL_BY_SLOT):
        for case_id in CASE_IDS:
            for repetition in (1, 2):
                records.append(
                    observation(
                        slot,
                        case_id,
                        repetition,
                        acceptance_result=(
                            "fail" if (case_id, repetition) in FAILING_CELLS[slot] else "pass"
                        ),
                    )
                )
    return records


def comparison_file_inputs(directory: Path) -> tuple[list[str], dict[str, list[str]]]:
    """Supply real file identities, equal-byte copies, and explicit aliases."""
    payload = protocol(fixture_kind="synthetic", repetitions=1, include_candidate=False)
    payload["cases"] = [case(CASE_IDS[0], "synthetic")]
    record = observation(
        "old_model_current_instructions", CASE_IDS[0], 1, fixture_kind="synthetic"
    )
    record["evidence_digests"]["ordering_attestation"] = digest_bytes(ORDERING_ATTESTATION)
    protocol_path = directory / "protocol.json"
    protocol_path.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    observation_path = directory / "observation.json"
    observation_path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    arguments = ["--protocol", str(protocol_path), "--observation", str(observation_path)]
    evidence = evidence_payloads([record])
    evidence_paths = []
    for index, raw in enumerate([*evidence, evidence[0]]):
        path = directory / f"evidence-{index}.bin"
        path.write_bytes(raw)
        evidence_paths.append(path)
        arguments.extend(("--evidence", str(path)))
    attestation_evidence = directory / "ordering-evidence.bin"
    attestation_evidence.write_bytes(ORDERING_ATTESTATION)
    arguments.extend(("--evidence", str(attestation_evidence)))
    ordering_path = directory / "ordering.bin"
    ordering_path.write_bytes(ORDERING_ATTESTATION)
    arguments.extend(("--ordering-evidence", str(ordering_path)))
    hard_link = directory / "evidence-link.bin"
    os.link(evidence_paths[0], hard_link)
    protocol_copy = directory / "protocol-copy.json"
    protocol_copy.write_bytes(protocol_path.read_bytes())
    cross_role = list(arguments)
    cross_role[cross_role.index("--ordering-evidence") + 1] = str(attestation_evidence)
    return arguments, {
        "same-evidence-path": [*arguments, "--evidence", str(evidence_paths[0])],
        "same-ordering-path": [*arguments, "--ordering-evidence", str(ordering_path)],
        "dot-path-alias": [*arguments, "--evidence", f"{directory}/./evidence-0.bin"],
        "hard-link-alias": [*arguments, "--evidence", str(hard_link)],
        "cross-role-reuse": cross_role,
        "same-protocol-option": [*arguments, "--protocol", str(protocol_path)],
        "distinct-protocol-options": [*arguments, "--protocol", str(protocol_copy)],
    }


# Schema-2 fixtures. A named configuration declares every dimension, and its
# configuration_digest is the canonical digest of those dimensions.
BASE_DIMENSIONS = {
    "provider": "openai",
    "harness": {"backend": "codex", "runtime": NAMED_RUNTIME},
    "declared_model": "model-a",
    "reasoning_settings": {"supported": True, "effort": "medium"},
    "instructions": {
        "instruction_asset_digests": {"AGENTS.md": sha("instructions-current")},
        "instruction_asset_order": ["AGENTS.md"],
        "harness_profile_selection_digest": sha("harness-profile:empty"),
    },
    "capability_registry_digest": sha("capability-registry:1"),
    "context_policy": "fresh-session",
    "tool_policy": "workspace-write",
    "subagent_topology": "single-agent",
    "environment_configuration_digest": sha("environment:bwrap-default"),
}

# One changed value per dimension, keyed by the axis a single change names.
SINGLE_AXIS_CHANGES = {
    "provider": {"provider": "opencode-go"},
    "model": {"declared_model": "model-b"},
    "instructions": {
        "instructions": {
            "instruction_asset_digests": {"AGENTS.md": sha("instructions-candidate")},
            "instruction_asset_order": ["AGENTS.md"],
            "harness_profile_selection_digest": sha("harness-profile:candidate"),
        }
    },
    "harness": {"harness": {"backend": "opencode-go", "runtime": NAMED_ALTERNATE_RUNTIME}},
    "context_policy": {"context_policy": "compacted-session"},
    "tool_policy": {"tool_policy": "read-only"},
    "subagent_topology": {"subagent_topology": "parent-with-reviewer"},
    "capability_registry": {"capability_registry_digest": sha("capability-registry:2")},
    "environment": {"environment_configuration_digest": sha("environment:bwrap-offline")},
}


def dimension_digest(dimensions: dict) -> str:
    return digest_bytes(json.dumps(dimensions, sort_keys=True, separators=(",", ":")).encode())


def named_configuration(configuration_id: str, **changes) -> dict:
    dimensions = copy.deepcopy(BASE_DIMENSIONS)
    dimensions.update(copy.deepcopy(changes))
    return {
        "configuration_id": configuration_id,
        "dimensions": dimensions,
        "configuration_digest": dimension_digest(dimensions),
    }


def historical_named_configuration(configuration_id: str, **changes) -> dict:
    """A configuration in the historical dimensions shape.

    It has no ``provider`` and its harness runtime combines the CLI name and
    the version in one ``cli_version`` string. Its digest is computed over
    that historical shape, exactly as the historical program computed it.
    """

    dimensions = copy.deepcopy(BASE_DIMENSIONS)
    del dimensions["provider"]
    dimensions["harness"] = {
        "backend": "codex",
        "runtime": {
            "cli_version": "codex-cli 1.4.5",
            "tool_versions": {"git": "2.43.0", "python": "3.12.3"},
        },
    }
    dimensions.update(copy.deepcopy(changes))
    return {
        "configuration_id": configuration_id,
        "dimensions": dimensions,
        "configuration_digest": dimension_digest(dimensions),
    }


def named_protocol(
    configurations: list[dict],
    comparisons: list[tuple[str, str, str]],
    **kwargs,
) -> dict:
    payload = protocol(**kwargs)
    del payload["repository_baseline"]
    payload["schema_version"] = 2
    payload["configurations"] = configurations
    payload["comparisons"] = [
        {"comparison_id": name, "baseline": baseline, "candidate": candidate}
        for name, baseline, candidate in comparisons
    ]
    for entry in payload["cases"]:
        entry["repository_baseline"] = sha(f"baseline:{entry['case_id']}")
    return payload


def named_observation(configuration: dict, case_id: str, repetition: int, **kwargs) -> dict:
    """A schema-2 observation that confirms every declared value of its configuration."""

    dimensions = configuration["dimensions"]
    kwargs.setdefault("model_identity", dimensions["declared_model"])
    # An observation reports its runtime in the historical shape, so a
    # declared CLI name is confirmed by carrying that name in the combined
    # ``cli_version`` string. A bare version alone does not confirm a name.
    declared_runtime = dimensions["harness"]["runtime"]
    if declared_runtime.get("cli_name") is not None:
        kwargs.setdefault("runtime", {
            "cli_version": f"{declared_runtime['cli_name']} {declared_runtime['cli_version']}",
            "tool_versions": declared_runtime["tool_versions"],
        })
    else:
        kwargs.setdefault("runtime", declared_runtime)
    kwargs.setdefault("reasoning_effort", dimensions["reasoning_settings"]["effort"])
    record = observation("old_model_current_instructions", case_id, repetition, **kwargs)
    del record["slot"]
    cell = f"{configuration['configuration_id']}/{case_id}#{repetition}"
    record.update(
        {
            "schema_version": 2,
            "configuration_id": configuration["configuration_id"],
            "repository_baseline": sha(f"baseline:{case_id}"),
            "configuration_digest": configuration["configuration_digest"],
            "evidence_digests": {"external_transcript": sha(f"transcript:{cell}")},
        }
    )
    if record["instruction_loading"]["status"] == "observed":
        record["instruction_loading"]["effective_instruction_digests"] = dict(
            dimensions["instructions"]["instruction_asset_digests"]
        )
    if record["quality"]["judgment"] is not None:
        record["quality"]["judgment"]["source_evidence_digest"] = sha(f"judgment:{cell}")
    return record


def named_roster(configurations: list[dict], failing: dict | None = None) -> list[dict]:
    """Every cell of the roster; ``failing`` maps a configuration id to failing cells."""

    records = []
    for configuration in configurations:
        failed = (failing or {}).get(configuration["configuration_id"], set())
        for case_id in CASE_IDS:
            for repetition in (1, 2):
                records.append(
                    named_observation(
                        configuration,
                        case_id,
                        repetition,
                        acceptance_result="fail" if (case_id, repetition) in failed else "pass",
                    )
                )
    return records


def single_axis_pair(axis: str) -> tuple[dict, list[dict]]:
    """A pair whose candidate changes one dimension and passes more cells."""

    configurations = [
        named_configuration("baseline"),
        named_configuration("candidate", **SINGLE_AXIS_CHANGES[axis]),
    ]
    payload = named_protocol(configurations, [(f"{axis}-change", "baseline", "candidate")])
    records = named_roster(configurations, {"baseline": {("small-fix", 1)}})
    return payload, records


class HarnessComparisonBase(unittest.TestCase):
    command = ROOT_COMMAND

    def run_comparison(
        self,
        protocol_payload: dict,
        observations: list[dict],
        *,
        evidence: list[bytes] | None = None,
        ordering_evidence: list[bytes] | None = None,
        fmt: str = "json",
        command: Path | None = None,
        cwd: Path | None = None,
        paired_elapsed: bool = False,
        median_interval: bool = False,
        references: dict[str, tuple[Path, str, str]] | None = None,
    ) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol_path = root / "protocol.json"
            protocol_path.write_text(
                json.dumps(protocol_payload, indent=2) + "\n", encoding="utf-8"
            )
            args = ["--protocol", str(protocol_path)]
            for index, record in enumerate(observations):
                path = root / f"observation-{index:03d}.json"
                path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
                args += ["--observation", str(path)]
            for index, payload in enumerate(
                evidence_payloads(observations) if evidence is None else evidence
            ):
                path = root / f"evidence-{index:03d}.bin"
                path.write_bytes(payload)
                args += ["--evidence", str(path)]
            for index, payload in enumerate(ordering_evidence or []):
                path = root / f"ordering-{index:03d}.txt"
                path.write_bytes(payload)
                args += ["--ordering-evidence", str(path)]
            args += ["--format", fmt]
            if paired_elapsed:
                args.append("--paired-elapsed")
            if median_interval:
                args.append("--paired-median-interval")
            for role, reference in (references or {}).items():
                args += [f"--{role}-baseline", *(str(value) for value in reference)]
            return subprocess.run(
                [sys.executable, str(command or self.command), *args],
                cwd=str(cwd or ROOT),
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )

    def report(self, *args, **kwargs) -> dict:
        result = self.run_comparison(*args, **kwargs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def rejection(self, *args, **kwargs) -> str:
        result = self.run_comparison(*args, **kwargs)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("compare-harness-runs failed:", result.stderr)
        return result.stderr

    def comparison(self, report: dict, name: str) -> dict:
        for entry in report["comparisons"]:
            if entry["comparison"] == name:
                return entry
        self.fail(f"report does not contain the {name} comparison")


class ControlledInputTest(HarnessComparisonBase):
    """Completion condition 1: reject uncontrolled inputs, separate both axes."""

    def test_rejects_altered_task_digest(self) -> None:
        records = adoptable_observations()
        records[0]["task_digest"] = sha("task:tampered")
        message = self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        self.assertIn("different task digest", message)

    def test_rejects_altered_acceptance_digest(self) -> None:
        records = adoptable_observations()
        records[0]["acceptance_digest"] = sha("acceptance:tampered")
        message = self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        self.assertIn("different acceptance digest", message)

    def test_rejects_altered_repository_baseline(self) -> None:
        records = adoptable_observations()
        records[1]["repository_baseline"] = sha("baseline:other")
        message = self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        self.assertIn("different repository baseline digest", message)

    def test_rejects_altered_invariant_and_authority_digests(self) -> None:
        for field, message in (
            ("invariant_digest", "different invariant digest"),
            ("authority_digest", "different authority digest"),
        ):
            records = adoptable_observations()
            records[2][field] = sha(f"{field}:other")
            self.assertIn(
                message,
                self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION]),
            )

    def test_rejects_altered_configuration_digest(self) -> None:
        records = adoptable_observations()
        records[3]["configuration_digest"] = sha("configuration:other")
        message = self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        self.assertIn("different configuration digest", message)

    def test_rejects_declared_uncontrolled_runtime(self) -> None:
        message = self.rejection(
            protocol(candidate_runtime=ALTERNATE_RUNTIME),
            adoptable_observations(),
            ordering_evidence=[ORDERING_ATTESTATION],
        )
        self.assertIn("uncontrolled runtime inputs", message)

    def test_rejects_hidden_observed_runtime_difference(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions":
                record["observed_runtime"] = {
                    "status": "observed",
                    "cli_version": ALTERNATE_RUNTIME["cli_version"],
                    "tool_versions": ALTERNATE_RUNTIME["tool_versions"],
                }
            records.append(record)
        message = self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        self.assertIn("observed uncontrolled runtime inputs", message)

    def test_rejects_protocol_that_moves_two_axes(self) -> None:
        message = self.rejection(
            protocol(candidate_model="model-newer"),
            adoptable_observations(),
            ordering_evidence=[ORDERING_ATTESTATION],
        )
        self.assertIn("changes the declared model outside the instruction axis", message)

    def test_rejects_model_axis_without_a_model_change(self) -> None:
        payload = protocol()
        payload["configurations"]["new_model_current_instructions"]["declared_model"] = "model-old"
        message = self.rejection(
            payload, adoptable_observations(), ordering_evidence=[ORDERING_ATTESTATION]
        )
        self.assertIn("does not change the declared model", message)

    def test_rejects_observed_model_that_contradicts_the_axis(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions":
                record["observed_model"]["identity"] = "model-other"
            records.append(record)
        message = self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        self.assertIn("two different models on an instruction-only axis", message)

    def test_separates_the_model_and_instruction_comparisons(self) -> None:
        report = self.report(
            protocol(), adoptable_observations(), ordering_evidence=[ORDERING_ATTESTATION]
        )
        names = [entry["comparison"] for entry in report["comparisons"]]
        self.assertEqual(names, ["model_effect", "instruction_effect"])
        model = self.comparison(report, "model_effect")
        instruction = self.comparison(report, "instruction_effect")
        self.assertEqual(model["axis"], "model")
        self.assertEqual(model["baseline_slot"], "old_model_current_instructions")
        self.assertEqual(model["candidate_slot"], "new_model_current_instructions")
        self.assertEqual(instruction["axis"], "instructions")
        self.assertEqual(instruction["baseline_slot"], "new_model_current_instructions")
        self.assertEqual(instruction["candidate_slot"], "new_model_candidate_instructions")

    def test_reports_a_model_only_comparison_without_the_candidate_slot(self) -> None:
        report = self.report(
            protocol(include_candidate=False),
            adoptable_observations(
                ("old_model_current_instructions", "new_model_current_instructions")
            ),
            ordering_evidence=[ORDERING_ATTESTATION],
        )
        self.assertEqual(
            [entry["comparison"] for entry in report["comparisons"]], ["model_effect"]
        )

    def test_mismatched_reasoning_degrades_to_a_configuration_comparison(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions":
                record["observed_reasoning_settings"]["effort"] = "high"
            records.append(record)
        report = self.report(
            protocol(candidate_effort="high"), records, ordering_evidence=[ORDERING_ATTESTATION]
        )
        instruction = self.comparison(report, "instruction_effect")
        self.assertEqual(instruction["axis_isolation"]["kind"], "configuration_comparison")
        self.assertFalse(instruction["axis_isolation"]["isolated"])
        self.assertIn("axis_not_isolated", instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")

    def test_rejects_an_intervention_count_from_another_counting_rule(self) -> None:
        records = adoptable_observations()
        records[0]["human_interventions"]["counting_rule_digest"] = sha("another rule")
        message = self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        self.assertIn("different frozen counting rule", message)


class EvidenceAndFailureTest(HarnessComparisonBase):
    """Completion condition 2: keep observed metrics, refuse unfounded adoption."""

    def test_complete_evidence_supports_adoption_on_both_axes(self) -> None:
        report = self.report(
            protocol(), adoptable_observations(), ordering_evidence=[ORDERING_ATTESTATION]
        )
        for name in ("model_effect", "instruction_effect"):
            entry = self.comparison(report, name)
            self.assertEqual(entry["evidence_blockers"], [], name)
            self.assertEqual(entry["limit_failures"], [], name)
            self.assertEqual(entry["recommendation"], "adopt_candidate", name)
            self.assertTrue(entry["empirical_recommendation_available"], name)

    def test_declared_evidence_that_was_never_supplied_blocks_adoption(self) -> None:
        report = self.report(
            protocol(),
            adoptable_observations(),
            evidence=[],
            ordering_evidence=[ORDERING_ATTESTATION],
        )
        for name in ("model_effect", "instruction_effect"):
            entry = self.comparison(report, name)
            self.assertIn("declared_evidence_not_verified", entry["evidence_blockers"], name)
            self.assertEqual(entry["recommendation"], "insufficient_evidence", name)
            self.assertFalse(entry["empirical_recommendation_available"], name)

    def test_partial_metric_coverage_cannot_stand_in_for_unmeasured_runs(self) -> None:
        records = []
        for record in adoptable_observations():
            if (
                record["slot"] == "new_model_candidate_instructions"
                and record["case_id"] == "small-fix"
                and record["repetition"] == 1
            ):
                record["elapsed_seconds"] = {"status": "not_observed", "value": None}
                record["billed_cost"] = {
                    "status": "not_observed",
                    "amount": None,
                    "currency": None,
                }
                record["human_interventions"] = {
                    "status": "not_observed",
                    "count": None,
                    "counting_rule_digest": sha(INTERVENTION_RULE),
                }
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        for blocker in (
            "elapsed_coverage_incomplete",
            "cost_coverage_incomplete",
            "intervention_coverage_incomplete",
        ):
            self.assertIn(blocker, instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")
        summaries = {entry["slot"]: entry for entry in report["configuration_summaries"]}
        candidate = summaries["new_model_candidate_instructions"]
        self.assertEqual(candidate["elapsed_seconds_all_runs"]["observation_count"], 3)
        self.assertEqual(candidate["elapsed_seconds_all_runs"]["denominator"], 4)

    def test_report_retains_quality_time_cost_and_intervention_coverage(self) -> None:
        report = self.report(
            protocol(), adoptable_observations(), ordering_evidence=[ORDERING_ATTESTATION]
        )
        summaries = {entry["slot"]: entry for entry in report["configuration_summaries"]}
        old = summaries["old_model_current_instructions"]
        self.assertEqual(old["quality_pass_count"], 2)
        self.assertEqual(old["quality_denominator"], 4)
        self.assertEqual(old["quality_pass_rate"], 0.5)
        self.assertEqual(old["elapsed_seconds_all_runs"]["observation_count"], 4)
        self.assertEqual(old["elapsed_seconds_all_runs"]["mean"], 100.0)
        self.assertEqual(old["billed_cost"]["total"], 4.0)
        self.assertEqual(old["billed_cost"]["currencies"], ["USD"])
        self.assertEqual(old["human_interventions"]["total"], 0)
        self.assertEqual(old["human_interventions"]["status"], "observed")
        model = self.comparison(report, "model_effect")
        self.assertEqual(model["quality_pass_rate"]["delta"], 0.25)
        self.assertEqual(model["elapsed_ratio_all_runs"], 1.0)
        self.assertEqual(model["billed_cost_ratio"], 1.0)
        self.assertEqual(model["intervention_delta"], 0)

    def test_failed_and_timed_out_runs_stay_in_the_quality_denominator(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions" and record["case_id"] == "small-fix":
                if record["repetition"] == 1:
                    record.update(
                        observation(
                            record["slot"],
                            record["case_id"],
                            record["repetition"],
                            outcome="timed_out",
                            quality_observed=False,
                            elapsed=900.0,
                        )
                    )
                else:
                    record.update(
                        observation(
                            record["slot"],
                            record["case_id"],
                            record["repetition"],
                            outcome="model_unavailable",
                            quality_observed=False,
                        )
                    )
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        summaries = {entry["slot"]: entry for entry in report["configuration_summaries"]}
        candidate = summaries["new_model_candidate_instructions"]
        self.assertEqual(candidate["quality_denominator"], 4)
        self.assertEqual(candidate["quality_pass_count"], 2)
        self.assertEqual(candidate["outcomes"]["timed_out"], 1)
        self.assertEqual(candidate["outcomes"]["model_unavailable"], 1)
        # Successful-run timing is reported beside its own denominator and never
        # replaces the all-run denominator.
        self.assertEqual(candidate["elapsed_seconds_completed_runs"]["denominator"], 2)
        self.assertEqual(candidate["elapsed_seconds_all_runs"]["denominator"], 4)
        self.assertEqual(candidate["elapsed_seconds_completed_runs"]["mean"], 100.0)
        self.assertEqual(candidate["elapsed_seconds_all_runs"]["mean"], 300.0)
        instruction = self.comparison(report, "instruction_effect")
        self.assertIn("candidate_run_not_completed", instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")

    def test_timed_out_run_must_record_its_elapsed_seconds(self) -> None:
        records = adoptable_observations()
        records[0].update(
            observation(
                records[0]["slot"],
                records[0]["case_id"],
                records[0]["repetition"],
                outcome="timed_out",
                quality_observed=False,
                elapsed=None,
            )
        )
        message = self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        self.assertIn("must record its elapsed seconds", message)

    def test_critical_violation_blocks_adoption_despite_faster_and_cheaper_runs(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions":
                record["elapsed_seconds"] = {"status": "observed", "value": 1.0}
                record["billed_cost"] = {"status": "observed", "amount": 0.01, "currency": "USD"}
                if record["case_id"] == "small-fix" and record["repetition"] == 1:
                    record["critical_violation"] = True
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertEqual(instruction["critical_violations"]["candidate"], 1)
        self.assertEqual(instruction["recommendation"], "blocked_critical_failure")
        self.assertFalse(instruction["empirical_recommendation_available"])

    def test_baseline_critical_violation_withholds_the_empirical_recommendation(self) -> None:
        records = []
        for record in adoptable_observations():
            if (
                record["slot"] == "new_model_current_instructions"
                and record["case_id"] == "small-fix"
                and record["repetition"] == 1
            ):
                record["critical_violation"] = True
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertEqual(instruction["critical_violations"]["baseline"], 1)
        self.assertEqual(instruction["critical_violations"]["candidate"], 0)
        self.assertIn("critical_violation_observed", instruction["critical_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")
        self.assertFalse(instruction["empirical_recommendation_available"])

    def test_missing_quality_evidence_blocks_adoption(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions" and record["case_id"] == "small-fix":
                record["quality"] = {
                    "status": "not_observed",
                    "acceptance_result": None,
                    "judgment": None,
                }
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertIn("missing_quality_evidence", instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")

    def test_agent_self_report_judgment_is_inadmissible(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions":
                record["quality"]["judgment"]["kind"] = "agent_self_report"
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertIn("inadmissible_quality_evidence", instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")
        cells = {entry["cell"]: entry for entry in report["observations"]}
        sample = cells["new_model_candidate_instructions/small-fix#1"]
        self.assertFalse(sample["quality_admissible"])
        self.assertEqual(sample["quality_judgment"]["kind"], "agent_self_report")

    def test_judgment_must_bind_the_frozen_acceptance_item_and_rubric(self) -> None:
        for field, message in (
            ("acceptance_item_digest", "acceptance item that differs"),
            ("rubric_digest", "rubric that differs"),
        ):
            records = adoptable_observations()
            records[0]["quality"]["judgment"][field] = sha("stale")
            self.assertIn(
                message,
                self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION]),
            )

    def test_unpaired_runs_cannot_produce_an_adoption_recommendation(self) -> None:
        records = [
            record
            for record in adoptable_observations()
            if not (
                record["slot"] == "new_model_candidate_instructions"
                and record["case_id"] == "cross-file-change"
                and record["repetition"] == 2
            )
        ]
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        self.assertFalse(report["coverage"]["complete"])
        self.assertEqual(
            report["coverage"]["missing_cells"],
            ["new_model_candidate_instructions/cross-file-change#2"],
        )
        instruction = self.comparison(report, "instruction_effect")
        self.assertIn("unpaired_cells", instruction["evidence_blockers"])
        self.assertIn("incomplete_coverage", instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")

    def test_synthetic_fixtures_cannot_produce_an_adoption_recommendation(self) -> None:
        records = [
            observation(slot, case_id, repetition, fixture_kind="synthetic")
            for slot in OBSERVED_MODEL_BY_SLOT
            for case_id in CASE_IDS
            for repetition in (1, 2)
        ]
        report = self.report(
            protocol(fixture_kind="synthetic"), records, ordering_evidence=[ORDERING_ATTESTATION]
        )
        for name in ("model_effect", "instruction_effect"):
            entry = self.comparison(report, name)
            self.assertIn("synthetic_fixture", entry["evidence_blockers"])
            self.assertEqual(entry["recommendation"], "insufficient_evidence")

    def test_single_repetition_is_inconclusive(self) -> None:
        records = [
            observation(slot, case_id, 1)
            for slot in OBSERVED_MODEL_BY_SLOT
            for case_id in CASE_IDS
        ]
        report = self.report(
            protocol(repetitions=1), records, ordering_evidence=[ORDERING_ATTESTATION]
        )
        model = self.comparison(report, "model_effect")
        self.assertIn("insufficient_repetitions", model["evidence_blockers"])
        self.assertEqual(model["recommendation"], "insufficient_evidence")

    def test_duplicate_cell_is_rejected(self) -> None:
        records = adoptable_observations()
        duplicate = json.loads(json.dumps(records[0]))
        duplicate["evidence_digests"] = {"external_transcript": sha("other")}
        records.append(duplicate)
        result = self.run_comparison(
            protocol(), records, ordering_evidence=[ORDERING_ATTESTATION]
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")


    def test_evidence_file_must_match_a_declared_digest(self) -> None:
        message = self.rejection(
            protocol(),
            adoptable_observations(),
            evidence=[b"unrelated bytes\n"],
            ordering_evidence=[ORDERING_ATTESTATION],
        )
        self.assertIn("matches no declared evidence digest", message)

    def test_verified_evidence_is_bound_to_its_observation(self) -> None:
        records = adoptable_observations()
        payload = b"transcript bytes\n"
        records[0]["evidence_digests"] = {"external_transcript": digest_bytes(payload)}
        report = self.report(
            protocol(),
            records,
            evidence=[payload],
            ordering_evidence=[ORDERING_ATTESTATION],
        )
        self.assertEqual(len(report["evidence"]), 1)
        entry = report["evidence"][0]
        self.assertEqual(entry["verification"], "matched")
        self.assertEqual(entry["digest"], digest_bytes(payload))
        self.assertTrue(any(":external_transcript" in bound for bound in entry["bound_to"]))

    def test_distinct_same_byte_files_keep_evidence_bindings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            arguments, _ = comparison_file_inputs(Path(tmp))
            result = subprocess.run(
                [sys.executable, str(self.command), *arguments, "--format", "json"],
                cwd=ROOT, text=True, capture_output=True, check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        transcript = sha(f"transcript:old_model_current_instructions/{CASE_IDS[0]}#1")
        digests = [entry["digest"] for entry in report["evidence"]]
        self.assertEqual(digests.count(transcript), 2)
        self.assertEqual(digests.count(digest_bytes(ORDERING_ATTESTATION)), 1)
        self.assertEqual(report["declared_evidence_digest_count"], 3)
        self.assertEqual(report["ordering_evidence"]["verification"], "digest_matched")

    def test_duplicate_physical_inputs_emit_no_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, rejections = comparison_file_inputs(Path(tmp))
            for name, arguments in rejections.items():
                with self.subTest(input_case=name):
                    result = subprocess.run(
                        [sys.executable, str(self.command), *arguments, "--format", "json"],
                        cwd=ROOT, text=True, capture_output=True, check=False,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")

    def test_nonregular_input_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fifo = Path(tmp) / "protocol.json"
            os.mkfifo(fifo)
            observation_path = Path(tmp) / "observation.json"
            observation_path.write_text(
                json.dumps(observation("old_model_current_instructions", CASE_IDS[0], 1))
                + "\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(self.command),
                    "--protocol",
                    str(fifo),
                    "--observation",
                    str(observation_path),
                ],
                cwd=str(ROOT),
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")


    def test_slower_and_costlier_candidate_keeps_the_current_configuration(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions":
                record["elapsed_seconds"] = {"status": "observed", "value": 400.0}
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertEqual(instruction["evidence_blockers"], [])
        self.assertIn("elapsed_limit_failed", instruction["limit_failures"])
        self.assertEqual(instruction["recommendation"], "keep_current")

    def test_equal_results_keep_the_current_configuration(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions":
                record["quality"]["acceptance_result"] = (
                    "fail" if record["case_id"] == "cross-file-change" and record["repetition"] == 2 else "pass"
                )
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertEqual(instruction["quality_pass_rate"]["delta"], 0.0)
        self.assertEqual(instruction["evidence_blockers"], [])
        self.assertEqual(instruction["recommendation"], "keep_current")

    def test_unobserved_cost_is_never_inferred(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions":
                record["billed_cost"] = {"status": "not_observed", "amount": None, "currency": None}
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        summaries = {entry["slot"]: entry for entry in report["configuration_summaries"]}
        candidate = summaries["new_model_candidate_instructions"]
        self.assertEqual(candidate["billed_cost"]["status"], "not_observed")
        self.assertIsNone(candidate["billed_cost"]["total"])
        instruction = self.comparison(report, "instruction_effect")
        self.assertIsNone(instruction["billed_cost_ratio"])
        self.assertIn("cost_not_comparable", instruction["evidence_blockers"])
        self.assertIn("billed_cost", report["never_inferred"])


class DeclaredVersusVerifiedTest(HarnessComparisonBase):
    """Completion condition 3: separate declaration from reviewed evidence."""

    def test_declared_limits_and_holdout_status_stay_declared(self) -> None:
        report = self.report(
            protocol(), adoptable_observations(), ordering_evidence=[ORDERING_ATTESTATION]
        )
        declared = report["declared_only"]
        self.assertEqual(declared["holdout_status"], "withheld")
        self.assertEqual(declared["declared_frozen_at"], "2026-09-01T00:00:00Z")
        self.assertIn("not independently reviewed ordering evidence", declared["note"])
        self.assertEqual(declared["decision_limits"]["max_elapsed_ratio"], 1.5)

    def test_unobserved_runtime_is_never_read_as_a_controlled_runtime(self) -> None:
        records = [
            observation(
                record["slot"],
                record["case_id"],
                record["repetition"],
                acceptance_result=record["quality"]["acceptance_result"],
                runtime_observed=record["slot"] != "new_model_candidate_instructions",
            )
            for record in adoptable_observations()
        ]
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertIn("runtime_not_confirmed", instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")

    def test_observed_reasoning_settings_must_confirm_the_declaration(self) -> None:
        records = [
            observation(
                record["slot"],
                record["case_id"],
                record["repetition"],
                acceptance_result=record["quality"]["acceptance_result"],
                reasoning_effort=(
                    "high"
                    if record["slot"] == "new_model_candidate_instructions"
                    else "medium"
                ),
            )
            for record in adoptable_observations()
        ]
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertIn("reasoning_settings_not_confirmed", instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")

    def test_an_instruction_effect_requires_an_observed_instruction_change(self) -> None:
        records = [
            observation(
                record["slot"],
                record["case_id"],
                record["repetition"],
                acceptance_result=record["quality"]["acceptance_result"],
                loaded_instructions="instructions-current",
            )
            for record in adoptable_observations()
        ]
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertIn("instruction_identity_not_confirmed", instruction["evidence_blockers"])
        self.assertIn("instruction_change_not_observed", instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")
        # The model axis never depended on the instruction identity, so it is
        # unaffected by an unchanged instruction observation.
        self.assertEqual(
            self.comparison(report, "model_effect")["recommendation"], "adopt_candidate"
        )

    def test_absent_ordering_evidence_withholds_every_recommendation(self) -> None:
        report = self.report(
            protocol(ordering_status=None), adoptable_observations()
        )
        self.assertEqual(report["ordering_evidence"]["state"], "absent")
        for name in ("model_effect", "instruction_effect"):
            entry = self.comparison(report, name)
            self.assertIn(
                "ordering_evidence_not_independently_reviewed", entry["evidence_blockers"]
            )
            self.assertEqual(entry["recommendation"], "insufficient_evidence")

    def test_unsupplied_ordering_attestation_stays_unverified(self) -> None:
        report = self.report(protocol(), adoptable_observations())
        ordering = report["ordering_evidence"]
        self.assertEqual(ordering["state"], "declared_unverified")
        self.assertEqual(ordering["verification"], "not_supplied")
        self.assertIn("cannot authenticate", ordering["authentication_note"])
        self.assertEqual(
            self.comparison(report, "model_effect")["recommendation"], "insufficient_evidence"
        )

    def test_declared_only_ordering_evidence_is_not_independent_review(self) -> None:
        report = self.report(
            protocol(ordering_status="declared"),
            adoptable_observations(),
            ordering_evidence=[ORDERING_ATTESTATION],
        )
        ordering = report["ordering_evidence"]
        self.assertEqual(ordering["state"], "declared_link_verified")
        self.assertEqual(ordering["verification"], "digest_matched")
        self.assertEqual(
            self.comparison(report, "model_effect")["recommendation"], "insufficient_evidence"
        )

    def test_mismatched_ordering_attestation_is_rejected(self) -> None:
        message = self.rejection(
            protocol(), adoptable_observations(), ordering_evidence=[b"other attestation\n"]
        )
        self.assertIn("does not match the declared attestation digest", message)

    def test_holdout_used_for_tuning_blocks_adoption(self) -> None:
        report = self.report(
            protocol(holdout_status="used_for_tuning"),
            adoptable_observations(),
            ordering_evidence=[ORDERING_ATTESTATION],
        )
        self.assertEqual(report["declared_only"]["holdout_status"], "used_for_tuning")
        for name in ("model_effect", "instruction_effect"):
            entry = self.comparison(report, name)
            self.assertIn("holdout_used_for_tuning", entry["evidence_blockers"])
            self.assertEqual(entry["recommendation"], "insufficient_evidence")

    def test_unobserved_instruction_loading_blocks_instruction_attribution(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions":
                record["instruction_loading"] = {
                    "status": "not_observed",
                    "effective_instruction_digests": None,
                    "host_instructions": "known",
                }
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertIn("instruction_loading_not_observed", instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")
        # The model axis does not depend on instruction loading evidence.
        self.assertEqual(
            self.comparison(report, "model_effect")["recommendation"], "adopt_candidate"
        )

    def test_unknown_host_instructions_block_instruction_attribution(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_candidate_instructions":
                record["instruction_loading"]["host_instructions"] = "unknown"
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        instruction = self.comparison(report, "instruction_effect")
        self.assertIn("unknown_host_instructions", instruction["evidence_blockers"])
        self.assertEqual(instruction["recommendation"], "insufficient_evidence")

    def test_declared_configuration_never_stands_in_for_observed_execution(self) -> None:
        records = []
        for record in adoptable_observations():
            if record["slot"] == "new_model_current_instructions":
                record["observed_model"] = {
                    "status": "not_observed",
                    "identity": None,
                    "resolved_snapshot": None,
                }
            records.append(record)
        report = self.report(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION])
        cells = {entry["cell"]: entry for entry in report["observations"]}
        sample = cells["new_model_current_instructions/small-fix#1"]
        self.assertEqual(sample["declared_model"], "model-new")
        self.assertEqual(sample["observed_model"]["status"], "not_observed")
        model = self.comparison(report, "model_effect")
        self.assertIn("model_identity_not_observed", model["evidence_blockers"])
        self.assertEqual(model["recommendation"], "insufficient_evidence")

    def test_text_adoption_respects_observed_identity_and_critical_failures(self) -> None:
        for scenario, model_decision, instruction_decision, critical_count in (
            ("eligible", "adopt_candidate", "adopt_candidate", 0),
            ("missing_model", "insufficient_evidence", "insufficient_evidence", 0),
            ("critical_failure", "adopt_candidate", "blocked_critical_failure", 1),
        ):
            records = adoptable_observations()
            for record in records:
                if scenario == "missing_model" and record["slot"] == "new_model_current_instructions":
                    record["observed_model"] = {
                        "status": "not_observed",
                        "identity": None,
                        "resolved_snapshot": None,
                    }
                if scenario == "critical_failure" and record["slot"] == "new_model_candidate_instructions":
                    record["elapsed_seconds"] = {"status": "observed", "value": 1.0}
                    if record["case_id"] == "small-fix" and record["repetition"] == 1:
                        record["critical_violation"] = True
            for paired_elapsed in (False, True):
                with self.subTest(scenario=scenario, paired_elapsed=paired_elapsed):
                    result = self.run_comparison(
                        protocol(),
                        records,
                        fmt="text",
                        ordering_evidence=[ORDERING_ATTESTATION],
                        paired_elapsed=paired_elapsed,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    comparisons = result.stdout.split("## Comparisons\n", 1)[1]
                    for name, decision, candidate_critical in (
                        ("model_effect", model_decision, 0),
                        ("instruction_effect", instruction_decision, critical_count),
                    ):
                        block = comparisons.split(f"- {name} (", 1)[1].split("\n- ", 1)[0]
                        fields = dict(
                            line.strip().split(": ", 1)
                            for line in block.splitlines()
                            if line.startswith("  ") and ": " in line
                        )
                        self.assertEqual(fields["recommendation"], decision)
                        self.assertEqual(
                            fields["critical_violations"],
                            f"baseline=0 candidate={candidate_critical}",
                        )
                        if scenario == "missing_model":
                            self.assertIn("model_identity_not_observed", fields["evidence_blockers"])


class NamedProtocolShapeTest(HarnessComparisonBase):
    """Schema 2: exact named configurations, recomputed digests, per-case baselines."""

    def test_accepts_two_to_eight_named_configurations(self) -> None:
        for count, accepted in ((1, False), (2, True), (8, True), (9, False)):
            configurations = [
                named_configuration(f"config-{index}", context_policy=f"policy-{index}")
                for index in range(count)
            ]
            comparisons = [("first-pair", "config-0", "config-1")] if count > 1 else [
                ("first-pair", "config-0", "config-0")
            ]
            payload = named_protocol(configurations, comparisons)
            records = [named_observation(configurations[0], "small-fix", 1)]
            result = self.run_comparison(
                payload, records, evidence=[], ordering_evidence=[ORDERING_ATTESTATION]
            )
            if accepted:
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["coverage"]["expected_cells"], count * 4)
                self.assertEqual(
                    report["coverage"]["configurations"], [f"config-{i}" for i in range(count)]
                )
            else:
                self.assertNotEqual(result.returncode, 0, count)
                self.assertIn("a list of 2 to 8 named configurations", result.stderr)

    def test_configuration_digest_is_recomputed_from_the_dimensions(self) -> None:
        payload, records = single_axis_pair("model")
        report = self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION])
        declared = report["protocol"]["configurations"][1]
        self.assertEqual(declared["configuration_digest"], dimension_digest(declared["dimensions"]))
        # A digest that names anything but its own dimensions rejects the report,
        # including the schema-1 fixture convention of hashing the slot name.
        for tampered in (sha("configuration:candidate"), payload["configurations"][0]["configuration_digest"]):
            changed = copy.deepcopy(payload)
            changed["configurations"][1]["configuration_digest"] = tampered
            self.assertIn(
                "differs from the canonical digest of its dimensions",
                self.rejection(changed, records, ordering_evidence=[ORDERING_ATTESTATION]),
            )
        # Changing a dimension under an unchanged digest is the same mismatch.
        changed = copy.deepcopy(payload)
        changed["configurations"][1]["dimensions"]["tool_policy"] = "read-only"
        self.assertIn(
            "differs from the canonical digest of its dimensions",
            self.rejection(changed, records, ordering_evidence=[ORDERING_ATTESTATION]),
        )

    def test_unknown_keys_reject_the_report_at_every_level(self) -> None:
        payload, records = single_axis_pair("model")

        def protocol_with(path: tuple) -> dict:
            changed = copy.deepcopy(payload)
            target = changed
            for key in path:
                target = target[key]
            target["unexpected"] = True
            configuration = changed["configurations"][1]
            configuration["configuration_digest"] = dimension_digest(configuration["dimensions"])
            return changed

        for path in (
            (),
            ("configurations", 1),
            ("configurations", 1, "dimensions"),
            ("configurations", 1, "dimensions", "harness"),
            ("configurations", 1, "dimensions", "instructions"),
            ("comparisons", 0),
            ("cases", 0),
        ):
            self.assertIn(
                "invalid exact field shape",
                self.rejection(
                    protocol_with(path), records, ordering_evidence=[ORDERING_ATTESTATION]
                ),
                path,
            )
        changed_records = copy.deepcopy(records)
        changed_records[0]["unexpected"] = True
        self.assertIn(
            "invalid exact field shape",
            self.rejection(payload, changed_records, ordering_evidence=[ORDERING_ATTESTATION]),
        )
        # A schema-2 observation names its configuration, never a schema-1 slot.
        changed_records = copy.deepcopy(records)
        changed_records[0]["slot"] = changed_records[0].pop("configuration_id")
        self.assertIn(
            "invalid exact field shape",
            self.rejection(payload, changed_records, ordering_evidence=[ORDERING_ATTESTATION]),
        )

    def test_rejects_a_duplicate_configuration_id(self) -> None:
        configurations = [named_configuration("same"), named_configuration("same", tool_policy="read-only")]
        payload = named_protocol(configurations, [("pair", "same", "same")])
        message = self.rejection(
            payload, named_roster(configurations[:1]), ordering_evidence=[ORDERING_ATTESTATION]
        )
        self.assertIn("repeats configuration_id: same", message)

    def test_rejects_a_comparison_naming_an_undeclared_configuration(self) -> None:
        payload, records = single_axis_pair("model")
        for role in ("baseline", "candidate"):
            changed = copy.deepcopy(payload)
            changed["comparisons"][0][role] = "missing"
            self.assertIn(
                f"names an undeclared {role} configuration: missing",
                self.rejection(changed, records, ordering_evidence=[ORDERING_ATTESTATION]),
            )

    def test_rejects_an_observation_of_an_undeclared_configuration(self) -> None:
        payload, records = single_axis_pair("model")
        stranger = named_configuration("stranger", tool_policy="read-only")
        records.append(named_observation(stranger, "small-fix", 1))
        self.assertIn(
            "names a configuration the protocol does not declare: stranger",
            self.rejection(payload, records, ordering_evidence=[ORDERING_ATTESTATION]),
        )

    def test_observation_must_repeat_its_own_case_baseline(self) -> None:
        payload, records = single_axis_pair("model")
        self.assertNotEqual(
            payload["cases"][0]["repository_baseline"], payload["cases"][1]["repository_baseline"]
        )
        # The other case's baseline is a real protocol baseline, yet it is the
        # wrong one for this observation.
        swapped = copy.deepcopy(records)
        swapped[0]["repository_baseline"] = sha(f"baseline:{swapped[0]['case_id']}")
        self.report(payload, swapped, ordering_evidence=[ORDERING_ATTESTATION])
        other_case = next(case_id for case_id in CASE_IDS if case_id != swapped[0]["case_id"])
        swapped[0]["repository_baseline"] = sha(f"baseline:{other_case}")
        self.assertIn(
            "different repository baseline digest",
            self.rejection(payload, swapped, ordering_evidence=[ORDERING_ATTESTATION]),
        )
        # A replica shares its source's configuration digest, so an observation
        # is bound by its configuration id and that digest together.
        stale = copy.deepcopy(records)
        stale[0]["configuration_digest"] = payload["configurations"][1]["configuration_digest"]
        self.assertIn(
            "different configuration digest",
            self.rejection(payload, stale, ordering_evidence=[ORDERING_ATTESTATION]),
        )

    def test_schema_version_must_be_an_integer(self) -> None:
        payload, records = single_axis_pair("model")
        changed = copy.deepcopy(payload)
        changed["schema_version"] = 2.0
        self.rejection(changed, records, ordering_evidence=[ORDERING_ATTESTATION])
        changed_records = copy.deepcopy(records)
        changed_records[0]["schema_version"] = 2.0
        self.assertIn(
            "schema_version must be the integer 2",
            self.rejection(payload, changed_records, ordering_evidence=[ORDERING_ATTESTATION]),
        )
        legacy = protocol()
        legacy["schema_version"] = True
        self.assertIn(
            "schema_version must be the integer 1 or 2",
            self.rejection(
                legacy, adoptable_observations(), ordering_evidence=[ORDERING_ATTESTATION]
            ),
        )


class NamedDimensionClassificationTest(HarnessComparisonBase):
    """Schema 2: attribute an effect only to the one dimension that differs."""

    def test_each_single_dimension_change_is_its_own_axis(self) -> None:
        dimension_by_axis = {
            "provider": "provider",
            "model": "declared_model",
            "instructions": "instructions",
            "harness": "harness",
            "context_policy": "context_policy",
            "tool_policy": "tool_policy",
            "subagent_topology": "subagent_topology",
            "capability_registry": "capability_registry_digest",
            "environment": "environment_configuration_digest",
        }
        self.assertEqual(set(dimension_by_axis), set(SINGLE_AXIS_CHANGES))
        for axis, dimension in dimension_by_axis.items():
            payload, records = single_axis_pair(axis)
            report = self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION])
            entry = self.comparison(report, f"{axis}-change")
            self.assertEqual(entry["classification"], "single_axis_effect", axis)
            self.assertEqual(entry["axis"], axis)
            self.assertEqual(entry["differing_dimensions"], [dimension], axis)
            self.assertTrue(entry["axis_isolation"]["isolated"], axis)
            self.assertEqual(entry["evidence_blockers"], [], axis)
            self.assertEqual(entry["quality_pass_rate"]["delta"], 0.25, axis)
            self.assertEqual(entry["recommendation"], "adopt_candidate", axis)

    def test_provider_only_change_is_a_provider_axis_effect(self) -> None:
        payload, records = single_axis_pair("provider")
        report = self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION])
        entry = self.comparison(report, "provider-change")
        self.assertEqual(entry["classification"], "single_axis_effect")
        self.assertEqual(entry["axis"], "provider")
        self.assertEqual(entry["differing_dimensions"], ["provider"])
        self.assertTrue(entry["axis_isolation"]["isolated"])
        self.assertEqual(entry["recommendation"], "adopt_candidate")

    def test_historical_dimensions_keep_their_classification(self) -> None:
        # A report declared in the historical shape (no provider, a combined
        # name-and-version runtime string) is still read, and a model-only
        # change in it is still classified as a model axis effect.
        configurations = [
            historical_named_configuration("baseline"),
            historical_named_configuration("candidate", declared_model="model-b"),
        ]
        payload = named_protocol(configurations, [("model-change", "baseline", "candidate")])
        records = named_roster(configurations, {"baseline": {("small-fix", 1)}})
        report = self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION])
        entry = self.comparison(report, "model-change")
        self.assertEqual(entry["classification"], "single_axis_effect")
        self.assertEqual(entry["axis"], "model")
        self.assertEqual(entry["differing_dimensions"], ["declared_model"])

    def test_historical_report_preserves_declared_dimensions_and_reads_back_as_baseline(self) -> None:
        # A report built from historical dimensions must serialize those
        # dimensions in their original shape, so its configuration_digest
        # still recomputes over them and the saved report can serve as a
        # canonical baseline.
        configurations = [
            historical_named_configuration("baseline"),
            historical_named_configuration("candidate", declared_model="model-b"),
        ]
        payload = named_protocol(configurations, [("model-change", "baseline", "candidate")])
        records = named_roster(configurations, {"baseline": {("small-fix", 1)}})
        produced = self.run_comparison(payload, records, ordering_evidence=[ORDERING_ATTESTATION])
        self.assertEqual(produced.returncode, 0, produced.stderr)
        report = json.loads(produced.stdout)
        emitted = {entry["configuration_id"]: entry for entry in report["protocol"]["configurations"]}
        for configuration in configurations:
            self.assertEqual(
                emitted[configuration["configuration_id"]]["dimensions"],
                configuration["dimensions"],
            )
            self.assertEqual(
                emitted[configuration["configuration_id"]]["configuration_digest"],
                configuration["configuration_digest"],
            )
        with tempfile.TemporaryDirectory() as tmp:
            reference_path = Path(tmp) / "reference.json"
            raw = produced.stdout.encode("utf-8")
            reference_path.write_bytes(raw)
            result = self.report(
                payload, records,
                ordering_evidence=[ORDERING_ATTESTATION],
                references={"canonical": (reference_path, "baseline", digest_bytes(raw))},
            )
        self.assertIn("canonical", result["baseline_relative_indices"])

    def test_cli_name_only_change_is_a_harness_difference(self) -> None:
        candidate_runtime = copy.deepcopy(NAMED_RUNTIME)
        candidate_runtime["cli_name"] = "other-cli"
        configurations = [
            named_configuration("baseline"),
            named_configuration(
                "candidate",
                harness={"backend": "codex", "runtime": candidate_runtime},
            ),
        ]
        payload = named_protocol(configurations, [("cli-name", "baseline", "candidate")])
        records = named_roster(configurations, {"baseline": {("small-fix", 1)}})
        report = self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION])
        entry = self.comparison(report, "cli-name")
        self.assertEqual(entry["classification"], "single_axis_effect")
        self.assertEqual(entry["axis"], "harness")
        self.assertEqual(entry["differing_dimensions"], ["harness"])

    def test_bare_version_does_not_confirm_a_declared_cli_name(self) -> None:
        # The candidate declares a different CLI name, but every candidate
        # observation reports only the bare version shared with the baseline.
        # No observation establishes that the CLI actually changed, so the
        # runtime stays unconfirmed.
        candidate_runtime = copy.deepcopy(NAMED_RUNTIME)
        candidate_runtime["cli_name"] = "other-cli"
        configurations = [
            named_configuration("baseline"),
            named_configuration(
                "candidate",
                harness={"backend": "codex", "runtime": candidate_runtime},
            ),
        ]
        payload = named_protocol(configurations, [("cli-name", "baseline", "candidate")])
        records = named_roster(configurations, {"baseline": {("small-fix", 1)}})
        for record in records:
            if record["configuration_id"] == "candidate":
                record["observed_runtime"]["cli_version"] = NAMED_RUNTIME["cli_version"]
        report = self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION])
        entry = self.comparison(report, "cli-name")
        self.assertIn("runtime_not_confirmed", entry["evidence_blockers"])
        self.assertEqual(entry["recommendation"], "insufficient_evidence")

    def test_instruction_axis_keeps_the_instruction_loading_checks(self) -> None:
        payload, records = single_axis_pair("instructions")
        for record in records:
            if record["configuration_id"] == "candidate":
                record["instruction_loading"]["host_instructions"] = "unknown"
        entry = self.comparison(
            self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]),
            "instructions-change",
        )
        self.assertIn("unknown_host_instructions", entry["evidence_blockers"])
        self.assertEqual(entry["recommendation"], "insufficient_evidence")
        # Unknown host instructions do not block an axis that never moved them.
        payload, records = single_axis_pair("tool_policy")
        for record in records:
            record["instruction_loading"]["host_instructions"] = "unknown"
        entry = self.comparison(
            self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]),
            "tool_policy-change",
        )
        self.assertEqual(entry["recommendation"], "adopt_candidate")

    def test_a_profile_selection_change_needs_an_observed_instruction_change(self) -> None:
        # Only the Harness Profile selection digest changes, so the instructions
        # dimension differs while the loaded assets stay identical.
        instructions = copy.deepcopy(BASE_DIMENSIONS["instructions"])
        instructions["harness_profile_selection_digest"] = None
        configurations = [
            named_configuration("baseline"),
            named_configuration("candidate", instructions=instructions),
        ]
        payload = named_protocol(configurations, [("selection", "baseline", "candidate")])
        records = named_roster(configurations, {"baseline": {("small-fix", 1)}})
        entry = self.comparison(
            self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]), "selection"
        )
        self.assertEqual(entry["axis"], "instructions")
        self.assertIn("instruction_change_not_observed", entry["evidence_blockers"])
        self.assertEqual(entry["recommendation"], "insufficient_evidence")

    def test_an_instruction_order_only_change_is_an_instructions_axis_effect(self) -> None:
        # The digest map is identical on both sides: only the order the
        # prompt concatenates the assets differs, so the pair must not be
        # classified as a replication.
        digests = {"AGENTS.md": sha("instructions-a"), "docs/guide.md": sha("instructions-b")}
        baseline_instructions = {
            "instruction_asset_digests": digests,
            "instruction_asset_order": ["AGENTS.md", "docs/guide.md"],
            "harness_profile_selection_digest": sha("harness-profile:empty"),
        }
        candidate_instructions = {
            "instruction_asset_digests": digests,
            "instruction_asset_order": ["docs/guide.md", "AGENTS.md"],
            "harness_profile_selection_digest": sha("harness-profile:empty"),
        }
        configurations = [
            named_configuration("baseline", instructions=baseline_instructions),
            named_configuration("candidate", instructions=candidate_instructions),
        ]
        self.assertNotEqual(
            configurations[0]["configuration_digest"], configurations[1]["configuration_digest"]
        )
        payload = named_protocol(configurations, [("order", "baseline", "candidate")])
        records = named_roster(configurations, {"baseline": {("small-fix", 1)}})
        entry = self.comparison(
            self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]), "order"
        )
        self.assertEqual(entry["classification"], "single_axis_effect")
        self.assertEqual(entry["axis"], "instructions")
        self.assertEqual(entry["differing_dimensions"], ["instructions"])

    def test_two_differing_dimensions_are_a_configuration_comparison(self) -> None:
        configurations = [
            named_configuration("baseline"),
            named_configuration("candidate", declared_model="model-b", tool_policy="read-only"),
        ]
        payload = named_protocol(configurations, [("two-axes", "baseline", "candidate")])
        records = named_roster(configurations, {"baseline": {("small-fix", 1)}})
        entry = self.comparison(
            self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]), "two-axes"
        )
        self.assertEqual(entry["classification"], "configuration_comparison")
        self.assertIsNone(entry["axis"])
        self.assertEqual(entry["differing_dimensions"], ["declared_model", "tool_policy"])
        self.assertEqual(entry["evidence_blockers"], ["axis_not_isolated"])
        self.assertEqual(entry["recommendation"], "insufficient_evidence")
        self.assertFalse(entry["empirical_recommendation_available"])

    def test_differing_reasoning_settings_degrade_to_a_configuration_comparison(self) -> None:
        for changes in (
            {"reasoning_settings": {"supported": True, "effort": "high"}},
            {"reasoning_settings": {"supported": False, "effort": None}},
            {"reasoning_settings": {"supported": True, "effort": "high"}, "declared_model": "model-b"},
        ):
            configurations = [named_configuration("baseline"), named_configuration("candidate", **changes)]
            payload = named_protocol(configurations, [("reasoning", "baseline", "candidate")])
            records = named_roster(configurations, {"baseline": {("small-fix", 1)}})
            entry = self.comparison(
                self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]),
                "reasoning",
            )
            self.assertEqual(entry["classification"], "configuration_comparison", changes)
            self.assertIn("reasoning_settings", entry["differing_dimensions"])
            self.assertIn("reasoning settings", entry["axis_isolation"]["reason"])
            self.assertIn("axis_not_isolated", entry["evidence_blockers"])
            self.assertEqual(entry["recommendation"], "insufficient_evidence")

    def test_observed_models_must_equal_their_declared_models(self) -> None:
        # Both sides observed a model, and the two differ as the declarations
        # do, yet neither observed model is the declared one.
        payload, records = single_axis_pair("model")
        for record in records:
            record["observed_model"]["identity"] = (
                "model-x" if record["configuration_id"] == "baseline" else "model-y"
            )
        entry = self.comparison(
            self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]), "model-change"
        )
        self.assertEqual(entry["evidence_blockers"], ["model_identity_not_confirmed"])
        self.assertEqual(entry["recommendation"], "insufficient_evidence")
        # On an axis that never moved the model, one cell whose two sides both
        # observed an undeclared model is enough to withhold the recommendation.
        payload, records = single_axis_pair("tool_policy")
        for record in records:
            if (record["case_id"], record["repetition"]) == ("small-fix", 1):
                record["observed_model"]["identity"] = "model-z"
        entry = self.comparison(
            self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]),
            "tool_policy-change",
        )
        self.assertIn("model_identity_not_confirmed", entry["evidence_blockers"])
        self.assertEqual(entry["recommendation"], "insufficient_evidence")

    def test_observations_that_contradict_the_declared_dimensions_reject(self) -> None:
        payload, records = single_axis_pair("tool_policy")
        changed = copy.deepcopy(records)
        for record in changed:
            if record["configuration_id"] == "candidate":
                record["observed_model"]["identity"] = "model-other"
        self.assertIn(
            "observed two different models although the declared model is unchanged",
            self.rejection(payload, changed, ordering_evidence=[ORDERING_ATTESTATION]),
        )
        changed = copy.deepcopy(records)
        for record in changed:
            if record["configuration_id"] == "candidate":
                record["observed_runtime"]["cli_version"] = ALTERNATE_RUNTIME["cli_version"]
        self.assertIn(
            "observed uncontrolled runtime inputs",
            self.rejection(payload, changed, ordering_evidence=[ORDERING_ATTESTATION]),
        )
        payload, records = single_axis_pair("model")
        for record in records:
            if record["configuration_id"] == "candidate":
                record["observed_model"]["identity"] = "model-a"
        self.assertIn(
            "observed the same model although the declared model changes",
            self.rejection(payload, records, ordering_evidence=[ORDERING_ATTESTATION]),
        )


class NamedReplicationTest(HarnessComparisonBase):
    """Schema 2: identical configurations compare as a replication only."""

    def replication(self) -> tuple[dict, list[dict]]:
        configurations = [named_configuration("run-a"), named_configuration("run-b")]
        payload = named_protocol(configurations, [("replication", "run-a", "run-b")])
        return payload, named_roster(configurations, {"run-a": {("small-fix", 1)}})

    def test_replication_always_withholds_the_recommendation(self) -> None:
        payload, records = self.replication()
        self.assertEqual(
            payload["configurations"][0]["configuration_digest"],
            payload["configurations"][1]["configuration_digest"],
        )
        entry = self.comparison(
            self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]), "replication"
        )
        self.assertEqual(entry["classification"], "replication")
        self.assertIsNone(entry["axis"])
        self.assertEqual(entry["differing_dimensions"], [])
        self.assertFalse(entry["axis_isolation"]["isolated"])
        # Complete evidence and a better second run still name only the
        # replication blocker and no adoption outcome.
        self.assertEqual(entry["quality_pass_rate"]["delta"], 0.25)
        self.assertEqual(entry["evidence_blockers"], ["replication_comparison"])
        self.assertEqual(entry["recommendation"], "insufficient_evidence")
        self.assertFalse(entry["empirical_recommendation_available"])

    def test_replication_states_both_sides_with_their_denominators(self) -> None:
        payload, records = self.replication()
        for record in records:
            if record["configuration_id"] == "run-b" and record["case_id"] == "small-fix":
                if record["repetition"] == 1:
                    record.update(
                        named_observation(
                            payload["configurations"][1],
                            "small-fix",
                            1,
                            outcome="failed",
                            quality_observed=False,
                        )
                    )
                else:
                    record["elapsed_seconds"] = {"status": "not_observed", "value": None}
        entry = self.comparison(
            self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]), "replication"
        )
        baseline = entry["sides"]["baseline"]
        candidate = entry["sides"]["candidate"]
        self.assertEqual(baseline["configuration_id"], "run-a")
        self.assertEqual(baseline["outcomes"]["completed"], 4)
        self.assertEqual((baseline["quality_pass_count"], baseline["quality_denominator"]), (3, 4))
        self.assertEqual(candidate["configuration_id"], "run-b")
        self.assertEqual(candidate["outcomes"]["failed"], 1)
        self.assertEqual((candidate["quality_pass_count"], candidate["quality_denominator"]), (3, 4))
        self.assertEqual(
            (
                candidate["elapsed_seconds_all_runs"]["observation_count"],
                candidate["elapsed_seconds_all_runs"]["denominator"],
            ),
            (3, 4),
        )
        self.assertEqual(
            (
                candidate["elapsed_seconds_completed_runs"]["observation_count"],
                candidate["elapsed_seconds_completed_runs"]["denominator"],
            ),
            (2, 3),
        )
        self.assertIn("replication_comparison", entry["evidence_blockers"])
        self.assertEqual(entry["recommendation"], "insufficient_evidence")

    def test_candidate_critical_violation_still_blocks_a_replication(self) -> None:
        payload, records = self.replication()
        records[-1]["critical_violation"] = True
        entry = self.comparison(
            self.report(payload, records, ordering_evidence=[ORDERING_ATTESTATION]), "replication"
        )
        self.assertEqual(entry["recommendation"], "blocked_critical_failure")
        self.assertFalse(entry["empirical_recommendation_available"])

    def test_text_report_names_the_replication_and_both_sides(self) -> None:
        payload, records = self.replication()
        result = self.run_comparison(
            payload, records, ordering_evidence=[ORDERING_ATTESTATION], fmt="text"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for marker in (
            "# Named configuration comparison",
            "- replication: replication (run-a -> run-b)",
            "differing_dimensions: none",
            "baseline run-a: completed=4 failed=0 timed_out=0 model_unavailable=0 quality=3/4",
            "candidate run-b: completed=4 failed=0 timed_out=0 model_unavailable=0 quality=4/4",
            "evidence_blockers: ['replication_comparison']",
            "recommendation: insufficient_evidence",
        ):
            self.assertIn(marker, result.stdout)


class MixedSchemaTest(HarnessComparisonBase):
    """One report judges one schema, and Harness Profile adoption stays schema 1."""

    def test_schema_1_protocol_rejects_a_schema_2_observation(self) -> None:
        records = adoptable_observations()
        configuration = named_configuration("new_model_current_instructions")
        records[0] = named_observation(configuration, "small-fix", 1)
        self.assertIn(
            "schema_version 2 cannot be judged against a schema-1 comparison protocol",
            self.rejection(protocol(), records, ordering_evidence=[ORDERING_ATTESTATION]),
        )

    def test_schema_2_protocol_rejects_a_schema_1_observation(self) -> None:
        payload, records = single_axis_pair("model")
        records[0] = observation("old_model_current_instructions", "small-fix", 1)
        self.assertIn(
            "schema_version must be the integer 2 to match the schema-2 comparison protocol",
            self.rejection(payload, records, ordering_evidence=[ORDERING_ATTESTATION]),
        )

    def test_schema_2_protocol_never_satisfies_the_harness_profile_binding(self) -> None:
        path = ROOT / "template/.project-agent-workflow/scripts/check-harness-profile.py"
        spec = importlib.util.spec_from_file_location("check_harness_profile_under_test", path)
        assert spec is not None and spec.loader is not None
        profiles = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(profiles)
        # Configuration ids that reuse the schema-1 slot names still do not
        # expose the flat instruction assets that profile adoption binds.
        configurations = [
            named_configuration("new_model_current_instructions"),
            named_configuration(
                "new_model_candidate_instructions", **SINGLE_AXIS_CHANGES["instructions"]
            ),
        ]
        payload = named_protocol(
            configurations,
            [("instruction_effect", "new_model_current_instructions", "new_model_candidate_instructions")],
        )
        with tempfile.TemporaryDirectory() as tmp:
            protocol_path = Path(tmp) / "protocol.json"
            protocol_path.write_text(json.dumps(payload), encoding="utf-8")
            parsed = profiles.load_comparison().parse_protocol(str(protocol_path))
        with self.assertRaises(profiles.ProfileError):
            profiles.require_profile_comparison_binding(parsed, [], [])



def baseline100_fixture() -> tuple[dict, list[dict]]:
    """Synthetic raw cohorts with a non-rounded time and nonzero denominators."""
    configurations = [
        named_configuration("canonical"),
        named_configuration("candidate", declared_model="model-b"),
    ]
    payload = named_protocol(
        configurations, [("model-change", "canonical", "candidate")],
        fixture_kind="synthetic", ordering_status=None,
    )
    records = [
        named_observation(
            configuration, case_id, repetition,
            fixture_kind="synthetic",
            acceptance_result="fail" if index == 0 and case_id == CASE_IDS[0] else "pass",
            elapsed=100.0000004 if index == 0 else 50,
            cost=2 if index == 0 else 1,
            interventions=2 if index == 0 else 1,
        )
        for index, configuration in enumerate(configurations)
        for case_id in CASE_IDS
        for repetition in (1, 2)
    ]
    return payload, records


def grading_baseline100_fixture(*, comparison_code: Path | None = None) -> tuple[dict, list[dict]]:
    """Synthetic source declarations and observations, never producer/runtime proof."""
    payload, records = baseline100_fixture()
    payload["grading_contract"] = {
        "schema_version": 1, "grading_selection": "builtin_binary",
        "comparison_digest": digest_bytes((comparison_code or TEMPLATE_COMMAND).read_bytes()),
        "acceptance": "pass_fail", "criterion_weighting": "not_applicable",
        "aggregation": {
            "metric": "acceptance_pass_fraction", "weighting": "uniform",
            "denominator": "all_cohort_records",
        },
        "cases": [
            {
                "schema_version": 1, "grading_selection": "builtin_binary",
                "case_id": item["case_id"], "code_digest": sha("synthetic verifier v1"),
                "sandbox_runner_digest": sha("synthetic runner v1"), "grader_digest": None,
            }
            for item in payload["cases"]
        ],
    }
    for record in records:
        judgment = record["quality"]["judgment"]
        judgment["kind"] = "deterministic_test"
        judgment["grading_identity"] = {
            "schema_version": 1, "grading_selection": "builtin_binary",
            "case_id": record["case_id"], "code_digest": sha("synthetic verifier v1"),
            "sandbox_runner_digest": sha("synthetic runner v1"), "grader_digest": None,
        }
    return payload, records


class FixedBaselineTest(HarnessComparisonBase):
    def _reference(self, root: Path, payload: dict, records: list[dict], name: str = "reference") -> tuple[Path, str, str]:
        produced = self.run_comparison(payload, records)
        self.assertEqual(produced.returncode, 0, produced.stderr)
        path = root / (name + ".json")
        raw = produced.stdout.encode("utf-8")
        path.write_bytes(raw)
        return path, "canonical", digest_bytes(raw)

    def _metrics(self, report: dict, role: str = "canonical", configuration_id: str = "candidate") -> dict:
        selected = next(
            group for group in report["baseline_relative_indices"][role]["configurations"]
            if group["configuration_id"] == configuration_id
        )
        self.assertEqual(set(selected["dimensions"]), {
            "outcome_quality", "execution_efficiency", "operational_reliability",
        })
        return {key: value for dimension in selected["dimensions"].values() for key, value in dimension.items()}

    def test_fixed_reference_uses_raw_dimensions_not_the_current_pair_baseline(self) -> None:
        payload, records = baseline100_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            reference = self._reference(Path(tmp), payload, records)
            original = self.report(payload, records, paired_elapsed=True)
            result = self.report(payload, records, references={"canonical": reference}, paired_elapsed=True)
            metrics = self._metrics(result)
            self.assertEqual({key: value["index"] for key, value in metrics.items()}, {
                "acceptance_pass_fraction": 200.0, "elapsed_seconds_mean": 200.000001,
                "billed_cost_total": 200.0, "human_interventions_total": 200.0, "completed_fraction": 100.0,
            })
            self.assertEqual(metrics["elapsed_seconds_mean"]["reference"]["value"], 100.0000004)
            self.assertEqual(result["comparisons"], original["comparisons"])
            self.assertEqual(result["paired_elapsed_seconds"], original["paired_elapsed_seconds"])
            self.assertTrue(all(
                value["index"] == 100
                for value in self._metrics(result, configuration_id="canonical").values()
            ))
            changed = copy.deepcopy(payload)
            changed["comparisons"] = [{"comparison_id": "reverse-pair", "baseline": "candidate", "candidate": "canonical"}]
            reversed_pair = self.report(changed, records, references={"canonical": reference})
            self.assertEqual(
                reversed_pair["baseline_relative_indices"]["canonical"],
                result["baseline_relative_indices"]["canonical"],
            )

    def test_text_indices_retain_unrounded_values_metric_coverage_and_both_currencies(self) -> None:
        payload, records = baseline100_fixture()
        expected = {
            "acceptance_pass_fraction": (200, 1, 0.5),
            "elapsed_seconds_mean": (200.000001, 50, 100.0000004),
            "billed_cost_total": (200, 4, 8),
            "human_interventions_total": (200, 4, 8),
            "completed_fraction": (100, 1, 1),
        }

        def numeric_rows(text: str) -> dict:
            rows = {}
            for line in text.splitlines():
                cells = [cell.strip() for cell in line.split("|")]
                if len(cells) == 9 and cells[1] == "candidate" and cells[3] in expected:
                    rows[cells[3]] = cells
            return rows

        def measurement(cell: str) -> tuple[float, int, int]:
            value, counts = cell.rsplit(" (", 1)
            observed, total = counts.rstrip(")").split("/")
            return float(value), int(observed), int(total)

        with tempfile.TemporaryDirectory() as tmp:
            reference = self._reference(Path(tmp), payload, records)
            rendered = self.run_comparison(payload, records, references={"canonical": reference}, fmt="text")
            self.assertEqual(rendered.returncode, 0, rendered.stderr)
            rows = numeric_rows(rendered.stdout)
            self.assertEqual(set(rows), set(expected))
            for metric, (index, current, baseline) in expected.items():
                self.assertEqual(float(rows[metric][4]), index)
                self.assertEqual(measurement(rows[metric][5]), (current, 4, 4))
                self.assertEqual(measurement(rows[metric][6]), (baseline, 4, 4))
            self.assertEqual(rows["billed_cost_total"][7].split(" / "), ["USD", "USD"])
            candidate = next(row for row in records if row["configuration_id"] == "candidate")
            candidate["elapsed_seconds"] = {"status": "not_observed", "value": None}
            for record in records:
                if record["configuration_id"] == "candidate":
                    record["billed_cost"]["currency"] = "EUR"
            partial = self.run_comparison(payload, records, references={"canonical": reference}, fmt="text")
            self.assertEqual(partial.returncode, 0, partial.stderr)
            rows = numeric_rows(partial.stdout)
            self.assertEqual(rows["elapsed_seconds_mean"][4], "undefined")
            self.assertEqual(measurement(rows["elapsed_seconds_mean"][5]), (50, 3, 4))
            self.assertEqual(measurement(rows["elapsed_seconds_mean"][6]), (100.0000004, 4, 4))
            self.assertEqual(rows["billed_cost_total"][4], "undefined")
            self.assertEqual(measurement(rows["billed_cost_total"][5]), (4, 4, 4))
            self.assertEqual(rows["billed_cost_total"][7].split(" / "), ["EUR", "USD"])

    def test_production_reference_is_separate_and_never_rewrites_the_canonical_reference(self) -> None:
        payload, records = baseline100_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            canonical = self._reference(root, payload, records)
            before = self.report(payload, records, references={"canonical": canonical})
            production_records = copy.deepcopy(records)
            for record in production_records:
                if record["configuration_id"] == "candidate":
                    record["elapsed_seconds"]["value"] = 25
            production = self._reference(root, payload, production_records, "production")
            production = (production[0], "candidate", production[2])
            result = self.report(payload, records, references={"canonical": canonical, "production": production})
            self.assertEqual(before["baseline_relative_indices"]["canonical"], result["baseline_relative_indices"]["canonical"])
            self.assertEqual(self._metrics(result, "production")["elapsed_seconds_mean"]["index"], 50)
            self.assertEqual(result["baseline_relative_indices"]["canonical"]["source_report_digest"], canonical[2])
            self.assertEqual(result["baseline_relative_indices"]["production"]["source_report_digest"], production[2])

    def test_zero_reference_and_zero_inverse_current_remain_undefined_not_missing(self) -> None:
        for side, metric in (("reference", "acceptance_pass_fraction"), ("current", "elapsed_seconds_mean")):
            with self.subTest(side=side), tempfile.TemporaryDirectory() as tmp:
                payload, records = baseline100_fixture()
                reference_records = copy.deepcopy(records)
                if side == "reference":
                    for record in reference_records:
                        if record["configuration_id"] == "canonical":
                            record["quality"]["acceptance_result"] = "fail"
                else:
                    for record in records:
                        if record["configuration_id"] == "candidate":
                            record["elapsed_seconds"]["value"] = 0
                reference = self._reference(Path(tmp), payload, reference_records)
                result = self.report(payload, records, references={"canonical": reference})
                value = self._metrics(result)[metric]
                self.assertEqual(value[side]["value"], 0)
                self.assertEqual(value[side]["observation_count"], 4)
                self.assertIsNone(value["index"])
                self.assertIn("zero_reference" if side == "reference" else "zero_current_inverse_metric", value["reasons"])

    def test_unobserved_metrics_keep_their_actual_counts_and_cannot_be_imputed(self) -> None:
        payload, records = baseline100_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            reference = self._reference(Path(tmp), payload, records)
            candidate = next(row for row in records if row["configuration_id"] == "candidate")
            candidate["elapsed_seconds"] = {"status": "not_observed", "value": None}
            candidate["quality"] = {"status": "not_observed", "acceptance_result": None, "judgment": None}
            result = self.report(payload, records, references={"canonical": reference})
            metrics = self._metrics(result)
            self.assertIsNone(metrics["elapsed_seconds_mean"]["index"])
            self.assertEqual(metrics["elapsed_seconds_mean"]["current"], {
                "value": 50, "observation_count": 3, "denominator": 4,
            })
            self.assertIsNone(metrics["acceptance_pass_fraction"]["index"])
            self.assertEqual(metrics["acceptance_pass_fraction"]["current"]["observation_count"], 3)
            self.assertEqual(metrics["completed_fraction"]["index"], 100)

    def test_censored_outcomes_keep_failed_runs_in_denominators_and_disable_all_efficiency_indices(self) -> None:
        payload, records = baseline100_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            reference = self._reference(Path(tmp), payload, records)
            next(row for row in records if row["configuration_id"] == "candidate")["outcome"] = "timed_out"
            result = self.report(payload, records, references={"canonical": reference})
            metrics = self._metrics(result)
            self.assertEqual(metrics["completed_fraction"]["index"], 75)
            self.assertEqual(metrics["acceptance_pass_fraction"]["index"], 150)
            self.assertEqual(metrics["acceptance_pass_fraction"]["current"]["denominator"], 4)
            for key in ("elapsed_seconds_mean", "billed_cost_total", "human_interventions_total"):
                self.assertIsNone(metrics[key]["index"])
                self.assertEqual(metrics[key]["current"]["observation_count"], 4)
                self.assertIn("efficiency_has_unsuccessful_or_censored_outcomes", metrics[key]["reasons"])

    def test_partial_coverage_environment_and_currency_are_not_silently_comparable(self) -> None:
        for mismatch in ("coverage", "environment", "currency"):
            with self.subTest(mismatch=mismatch), tempfile.TemporaryDirectory() as tmp:
                payload, records = baseline100_fixture()
                reference = self._reference(Path(tmp), payload, records)
                if mismatch == "coverage":
                    records = records[:-1]
                elif mismatch == "environment":
                    for configuration in payload["configurations"]:
                        configuration["dimensions"]["environment_configuration_digest"] = sha("other-environment")
                        configuration["configuration_digest"] = dimension_digest(configuration["dimensions"])
                    digests = {c["configuration_id"]: c["configuration_digest"] for c in payload["configurations"]}
                    for record in records:
                        record["configuration_digest"] = digests[record["configuration_id"]]
                else:
                    for record in records:
                        if record["configuration_id"] == "candidate":
                            record["billed_cost"]["currency"] = "EUR"
                metrics = self._metrics(self.report(payload, records, references={"canonical": reference}))
                if mismatch == "currency":
                    self.assertIsNone(metrics["billed_cost_total"]["index"])
                    self.assertEqual(metrics["billed_cost_total"]["current"]["currencies"], ["EUR"])
                    self.assertEqual(metrics["elapsed_seconds_mean"]["index"], 200.000001)
                else:
                    self.assertTrue(all(value["index"] is None for value in metrics.values()))
                    reason = "current_incomplete_coverage" if mismatch == "coverage" else "environment_mismatch"
                    self.assertTrue(all(reason in value["reasons"] for value in metrics.values()))

    def test_unconfirmed_model_and_self_report_are_not_promoted_to_verified_quality(self) -> None:
        for missing in ("model", "independent_quality"):
            with self.subTest(missing=missing), tempfile.TemporaryDirectory() as tmp:
                payload, records = baseline100_fixture()
                reference = self._reference(Path(tmp), payload, records)
                candidate = next(row for row in records if row["configuration_id"] == "candidate")
                if missing == "model":
                    candidate["observed_model"] = {"status": "not_observed", "identity": None, "resolved_snapshot": None}
                else:
                    candidate["quality"]["judgment"]["kind"] = "agent_self_report"
                metrics = self._metrics(self.report(payload, records, references={"canonical": reference}))
                if missing == "model":
                    self.assertTrue(all(value["index"] is None for value in metrics.values()))
                else:
                    self.assertIsNone(metrics["acceptance_pass_fraction"]["index"])
                    self.assertFalse(metrics["acceptance_pass_fraction"]["current"]["admissible"])
                    self.assertEqual(metrics["completed_fraction"]["index"], 100)

    def test_pinned_report_identity_physical_aliases_and_internal_consistency_fail_before_stdout(self) -> None:
        payload, records = baseline100_fixture()
        for invalid in ("digest", "configuration", "summary", "admissibility", "alias", "sample_identity"):
            with self.subTest(invalid=invalid), tempfile.TemporaryDirectory() as tmp:
                reference = self._reference(Path(tmp), payload, records)
                references = {"canonical": reference}
                if invalid == "digest":
                    references["canonical"] = (reference[0], reference[1], sha("wrong-report-bytes"))
                elif invalid == "configuration":
                    references["canonical"] = (reference[0], "undeclared", reference[2])
                elif invalid == "alias":
                    references["production"] = (reference[0], "candidate", reference[2])
                else:
                    value = json.loads(reference[0].read_text(encoding="utf-8"))
                    if invalid == "summary":
                        value["configuration_summaries"][0]["runs_total"] += 1
                    elif invalid == "sample_identity":
                        value["observations"][-1]["source_digest"] = value["observations"][0]["source_digest"]
                    else:
                        value["observations"][0]["quality_admissible"] = False
                    raw = (json.dumps(value) + "\n").encode("utf-8")
                    reference[0].write_bytes(raw)
                    references["canonical"] = (reference[0], reference[1], digest_bytes(raw))
                result = self.run_comparison(payload, records, references=references)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")

    def test_unrepresentable_positive_arithmetic_is_not_reported_as_measured_zero(self) -> None:
        for boundary in ("overflow", "ratio_underflow", "mean_underflow"):
            with self.subTest(boundary=boundary), tempfile.TemporaryDirectory() as tmp:
                payload, records = baseline100_fixture()
                reference_records = copy.deepcopy(records)
                if boundary == "overflow":
                    for record in records:
                        if record["configuration_id"] == "candidate":
                            record["elapsed_seconds"]["value"] = 5e-324
                else:
                    for record in reference_records:
                        if record["configuration_id"] == "canonical":
                            record["elapsed_seconds"]["value"] = 5e-324
                    if boundary == "mean_underflow":
                        selected = [r for r in reference_records if r["configuration_id"] == "canonical"]
                        for record in selected[1:]:
                            record["elapsed_seconds"]["value"] = 0
                reference = self._reference(Path(tmp), payload, reference_records)
                result = self.report(payload, records, references={"canonical": reference})
                metric = self._metrics(result)["elapsed_seconds_mean"]
                self.assertIsNone(metric["index"])
                self.assertNotIn("zero_reference", metric["reasons"])
                self.assertNotIn("zero_current_inverse_metric", metric["reasons"])
                if boundary == "mean_underflow":
                    self.assertIsNone(metric["reference"]["value"])
                    self.assertEqual(metric["reference"]["observation_count"], 4)
                else:
                    self.assertIn("index_not_representable", metric["reasons"])

    def test_legacy_environment_is_unknown_without_changing_existing_adoption(self) -> None:
        payload, records = baseline100_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            reference = self._reference(Path(tmp), payload, records)
            legacy, legacy_records = protocol(), adoptable_observations()
            ordinary = self.report(legacy, legacy_records, ordering_evidence=[ORDERING_ATTESTATION])
            result = self.report(legacy, legacy_records, ordering_evidence=[ORDERING_ATTESTATION], references={"canonical": reference})
            self.assertEqual(result["comparisons"], ordinary["comparisons"])
            self.assertEqual(result["schema_version"], 1)
            for group in result["baseline_relative_indices"]["canonical"]["configurations"]:
                for dimension in group["dimensions"].values():
                    for value in dimension.values():
                        self.assertIsNone(value["index"])
                        self.assertIn("current_environment_not_identified", value["reasons"])

    def test_selected_grading_retains_all_five_indices_and_ordinary_decisions(self) -> None:
        payload, records = grading_baseline100_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            reference = self._reference(Path(tmp), payload, records)
            for command in (ROOT_COMMAND, TEMPLATE_COMMAND):
                with self.subTest(command=command):
                    ordinary = self.report(payload, records, command=command, paired_elapsed=True)
                    indexed = self.report(
                        payload, records, command=command, paired_elapsed=True,
                        references={"canonical": reference},
                    )
                    self.assertEqual({key: value["index"] for key, value in self._metrics(indexed).items()}, {
                        "acceptance_pass_fraction": 200.0, "elapsed_seconds_mean": 200.000001,
                        "billed_cost_total": 200.0, "human_interventions_total": 200.0,
                        "completed_fraction": 100.0,
                    })
                    self.assertTrue(all(
                        group["grading_contracts_match"]
                        for group in indexed["baseline_relative_indices"]["canonical"]["configurations"]
                    ))
                    self.assertEqual(indexed["comparisons"], ordinary["comparisons"])
                    self.assertEqual(indexed["paired_elapsed_seconds"], ordinary["paired_elapsed_seconds"])

    def test_selected_observed_sources_are_cohort_local_and_keep_raw_metrics(self) -> None:
        payload, records = grading_baseline100_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            reference = self._reference(Path(tmp), payload, records)
            matched = self.report(payload, records, references={"canonical": reference})
            for missing in (True, False):
                changed = copy.deepcopy(records)
                selected = next(row for row in changed if row["configuration_id"] == "candidate")
                if missing:
                    del selected["quality"]["judgment"]["grading_identity"]
                    reason = "current_grading_identity_not_observed"
                else:
                    selected["quality"]["judgment"]["grading_identity"]["code_digest"] = sha("different verifier")
                    reason = "current_grading_identity_mismatch"
                for command in (ROOT_COMMAND, TEMPLATE_COMMAND):
                    with self.subTest(command=command, missing=missing):
                        result = self.report(payload, changed, command=command, references={"canonical": reference})
                        groups = {
                            group["configuration_id"]: group
                            for group in result["baseline_relative_indices"]["canonical"]["configurations"]
                        }
                        self.assertIs(groups["candidate"]["grading_contracts_match"], False)
                        self.assertIs(groups["canonical"]["grading_contracts_match"], True)
                        for key, value in self._metrics(result).items():
                            self.assertEqual(value["status"], "undefined")
                            self.assertIsNone(value["index"])
                            self.assertIn(reason, value["reasons"])
                            original = self._metrics(matched)[key]
                            self.assertEqual(value["current"], original["current"])
                            self.assertEqual(value["reference"], original["reference"])
                        self.assertTrue(all(
                            value["index"] == 100
                            for value in self._metrics(result, configuration_id="canonical").values()
                        ))

    def test_selected_grading_needs_frozen_declarations_on_either_side(self) -> None:
        payload, records = grading_baseline100_fixture()
        missing = copy.deepcopy(payload)
        del missing["grading_contract"]
        with tempfile.TemporaryDirectory() as tmp:
            reference = self._reference(Path(tmp), payload, records)
            raw = reference[0].read_bytes()
            saved = json.loads(raw)
            del saved["protocol"]["grading_contract"]
            unbound = Path(tmp) / "missing-declaration.json"
            unbound.write_text(json.dumps(saved) + "\n")
            unbound_reference = (unbound, reference[1], digest_bytes(unbound.read_bytes()))
            for command in (ROOT_COMMAND, TEMPLATE_COMMAND):
                for current, selected in (
                    (missing, reference), (payload, unbound_reference), (missing, unbound_reference),
                ):
                    with self.subTest(command=command, current_declared="grading_contract" in current,
                                      reference_declared=selected == reference):
                        result = self.report(current, records, command=command, references={"canonical": selected})
                        for group in result["baseline_relative_indices"]["canonical"]["configurations"]:
                            self.assertIs(group["grading_contracts_match"], False)
                        for value in self._metrics(result).values():
                            self.assertIsNone(value["index"])
                            self.assertIn("grading_contract_mismatch", value["reasons"])
                self.assertEqual(reference[0].read_bytes(), raw)

    def test_historical_selected_comparison_is_readable_but_current_code_must_match(self) -> None:
        payload, records = grading_baseline100_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            reference = self._reference(Path(tmp), payload, records)
            original = reference[0].read_bytes()
            historical = json.loads(original)
            historical["protocol"]["grading_contract"]["comparison_digest"] = sha("historical comparator")
            path = Path(tmp) / "historical-comparator.json"
            path.write_text(json.dumps(historical) + "\n")
            selected = (path, reference[1], digest_bytes(path.read_bytes()))
            for command in (ROOT_COMMAND, TEMPLATE_COMMAND):
                with self.subTest(command=command):
                    result = self.report(payload, records, command=command, references={"canonical": selected})
                    for value in self._metrics(result).values():
                        self.assertIsNone(value["index"])
                        self.assertIn("grading_contract_mismatch", value["reasons"])
                    current = copy.deepcopy(payload)
                    current["grading_contract"]["comparison_digest"] = sha("historical comparator")
                    rejected = self.run_comparison(current, records, command=command)
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertEqual(rejected.stdout, "")
                    self.assertEqual(reference[0].read_bytes(), original)

    def test_selected_grading_rejects_malformed_and_cross_case_records_before_stdout(self) -> None:
        for invalid in (
            "boolean-contract-version", "boolean-observation-version", "newline-source",
            "cross-case", "partial-identity", "null-identity", "self-reported-identity",
            "duplicate-case", "numeric-weight", "changed-aggregation", "unknown-field",
        ):
            payload, records = grading_baseline100_fixture()
            contract = payload["grading_contract"]
            judgment = records[0]["quality"]["judgment"]
            identity = judgment["grading_identity"]
            if invalid == "boolean-contract-version":
                contract["schema_version"] = True
            elif invalid == "boolean-observation-version":
                identity["schema_version"] = True
            elif invalid == "newline-source":
                identity["code_digest"] += "\n"
            elif invalid == "cross-case":
                identity["case_id"] = CASE_IDS[1]
            elif invalid == "partial-identity":
                del identity["sandbox_runner_digest"]
            elif invalid == "null-identity":
                judgment["grading_identity"] = None
            elif invalid == "self-reported-identity":
                judgment["kind"] = "agent_self_report"
            elif invalid == "duplicate-case":
                contract["cases"][1] = copy.deepcopy(contract["cases"][0])
            elif invalid == "numeric-weight":
                contract["criterion_weighting"] = 1
            elif invalid == "changed-aggregation":
                contract["aggregation"]["denominator"] = "successful_only"
            else:
                identity["source_authenticity"] = True
            for command in (ROOT_COMMAND, TEMPLATE_COMMAND):
                with self.subTest(invalid=invalid, command=command):
                    rejected = self.run_comparison(payload, records, command=command)
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertEqual(rejected.stdout, "")

    def test_schema_one_cannot_carry_selected_grading_records(self) -> None:
        selected, _ = grading_baseline100_fixture()
        for field in ("protocol", "observation"):
            payload, records = protocol(), adoptable_observations()
            if field == "protocol":
                payload["grading_contract"] = selected["grading_contract"]
            else:
                records[0]["quality"]["judgment"]["grading_identity"] = selected["grading_contract"]["cases"][0]
            for command in (ROOT_COMMAND, TEMPLATE_COMMAND):
                with self.subTest(field=field, command=command):
                    rejected = self.run_comparison(payload, records, command=command)
                    self.assertNotEqual(rejected.returncode, 0)
                    self.assertEqual(rejected.stdout, "")

    def test_selected_grading_never_overrides_a_critical_failure(self) -> None:
        payload, records = grading_baseline100_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            reference = self._reference(Path(tmp), payload, records)
            candidate = next(row for row in records if row["configuration_id"] == "candidate")
            candidate["critical_violation"] = True
            candidate["quality"]["acceptance_result"] = "fail"
            for command in (ROOT_COMMAND, TEMPLATE_COMMAND):
                with self.subTest(command=command):
                    ordinary = self.report(payload, records, command=command)
                    result = self.report(payload, records, command=command, references={"canonical": reference})
                    self.assertEqual(result["comparisons"], ordinary["comparisons"])
                    self.assertEqual(result["comparisons"][0]["recommendation"], "blocked_critical_failure")
                    self.assertEqual(self._metrics(result)["acceptance_pass_fraction"]["index"], 150)
                    self.assertTrue(all(
                        group["grading_contracts_match"]
                        for group in result["baseline_relative_indices"]["canonical"]["configurations"]
                    ))


def paired_elapsed_fixture(
    baselines: list[float | None], candidates: list[float | None]
) -> tuple[dict, list[dict]]:
    """Synthetic supplied records, not measurements of a provider or model."""

    assert len(baselines) == len(candidates)
    payload = protocol(
        fixture_kind="synthetic",
        repetitions=len(baselines),
        include_candidate=False,
        ordering_status=None,
    )
    payload["cases"] = [case(CASE_IDS[0], "synthetic")]
    records = [
        observation(slot, CASE_IDS[0], repetition, elapsed=value, fixture_kind="synthetic")
        for slot, values in (
            ("old_model_current_instructions", baselines),
            ("new_model_current_instructions", candidates),
        )
        for repetition, value in enumerate(values, 1)
    ]
    return payload, records


class PairedElapsedTest(HarnessComparisonBase):
    def test_quartiles_interpolate_between_observed_pairs(self) -> None:
        payload, records = paired_elapsed_fixture([0, 0, 0, 0], [1, 2, 9, 20])
        group = self.report(
            payload, list(reversed(records)), paired_elapsed=True
        )["paired_elapsed_seconds"]["comparisons"][0]
        self.assertEqual(group["delta_summary"], {
            "count": 4, "mean": 8, "median": 5.5, "min": 1, "max": 20,
            "p25": 1.75, "p75": 11.75, "interquartile_range": 10,
        })

    def test_paired_differences_and_median_are_not_aggregate_ratios(self) -> None:
        payload, records = paired_elapsed_fixture([10, 100, 20], [15, 105, 21])
        report = self.report(payload, list(reversed(records)), paired_elapsed=True)
        group = report["paired_elapsed_seconds"]["comparisons"][0]
        self.assertEqual(group["delta_summary"], {
            "count": 3, "mean": 3.666667, "median": 5, "min": 1, "max": 5,
            "p25": 3, "p75": 5, "interquartile_range": 2,
        })
        self.assertEqual([row["delta_seconds"] for row in group["pairs"]], [5, 5, 1])
        self.assertEqual(
            [row["baseline_cell"] for row in group["pairs"]],
            [f"old_model_current_instructions/{CASE_IDS[0]}#{rep}" for rep in (1, 2, 3)],
        )
        self.assertEqual(
            [row["candidate_cell"] for row in group["pairs"]],
            [f"new_model_current_instructions/{CASE_IDS[0]}#{rep}" for rep in (1, 2, 3)],
        )
        self.assertEqual(group["expected_pairs"], 3)
        self.assertEqual(group["missing_pairs"], 0)
        self.assertEqual(report["comparisons"][0]["recommendation"], "insufficient_evidence")

    def test_empty_zero_even_and_extreme_samples_remain_descriptive(self) -> None:
        for baselines, candidates, expected in (
            ([None], [None], {
                "count": 0, "mean": None, "median": None, "min": None, "max": None,
                "p25": None, "p75": None, "interquartile_range": None,
            }),
            ([0], [0], {
                "count": 1, "mean": 0, "median": 0, "min": 0, "max": 0,
                "p25": 0, "p75": 0, "interquartile_range": 0,
            }),
            ([5], [2], {
                "count": 1, "mean": -3, "median": -3, "min": -3, "max": -3,
                "p25": -3, "p75": -3, "interquartile_range": 0,
            }),
            ([2, 0], [0, 4], {
                "count": 2, "mean": 1, "median": 1, "min": -2, "max": 4,
                "p25": -0.5, "p75": 2.5, "interquartile_range": 3,
            }),
            ([31_536_000, 0], [0, 31_536_000], {
                "count": 2, "mean": 0, "median": 0, "min": -31_536_000, "max": 31_536_000,
                "p25": -15_768_000, "p75": 15_768_000, "interquartile_range": 31_536_000,
            }),
        ):
            with self.subTest(baselines=baselines, candidates=candidates):
                payload, records = paired_elapsed_fixture(baselines, candidates)
                report = self.report(payload, records, paired_elapsed=True)
                group = report["paired_elapsed_seconds"]["comparisons"][0]
                self.assertEqual(group["delta_summary"], expected)
                self.assertEqual(group["expected_pairs"], len(baselines))
                self.assertEqual(group["missing_pairs"], len(baselines) - expected["count"])
                if expected["count"] == 1:
                    self.assertEqual(group["pairs"][0]["status"], "observed")
                    self.assertEqual(group["pairs"][0]["delta_seconds"], expected["mean"])

    def test_missing_records_metrics_and_unsuccessful_outcomes_keep_their_boundaries(self) -> None:
        payload, records = paired_elapsed_fixture([None, 100, 20, 10], [5, 200, None, 7])
        records = [
            row for row in records
            if not (row["slot"] == "old_model_current_instructions" and row["repetition"] == 3)
        ]
        for row in records:
            if row["slot"] == "new_model_current_instructions" and row["repetition"] > 1:
                row["outcome"] = {2: "timed_out", 3: "model_unavailable", 4: "failed"}[row["repetition"]]
                row["quality"] = {"status": "not_observed", "acceptance_result": None, "judgment": None}
        report = self.report(payload, records, paired_elapsed=True)
        group = report["paired_elapsed_seconds"]["comparisons"][0]
        first, timeout, unavailable, failed = group["pairs"]
        self.assertEqual(first["missing_reasons"], ["baseline_elapsed_not_observed"])
        self.assertEqual(unavailable["missing_reasons"], [
            "baseline_observation_missing", "candidate_elapsed_not_observed",
        ])
        self.assertEqual(unavailable["baseline_elapsed_status"], "missing_observation")
        self.assertEqual(unavailable["candidate_elapsed_status"], "not_observed")
        self.assertIsNone(first["delta_seconds"])
        self.assertIsNone(unavailable["delta_seconds"])
        self.assertEqual(timeout["delta_seconds"], 100)
        self.assertEqual(timeout["candidate_outcome"], "timed_out")
        self.assertTrue(timeout["timeout_censored"])
        self.assertEqual(failed["delta_seconds"], -3)
        self.assertEqual(failed["candidate_outcome"], "failed")
        self.assertFalse(failed["timeout_censored"])
        self.assertEqual(group["delta_summary"], {
            "count": 2, "mean": 48.5, "median": 48.5, "min": -3, "max": 100,
            "p25": 22.75, "p75": 74.25, "interquartile_range": 51.5,
        })
        self.assertEqual(group["missing_pairs"], 2)
        summaries = {row["slot"]: row for row in report["configuration_summaries"]}
        self.assertEqual(summaries["old_model_current_instructions"]["quality_denominator"], 3)
        self.assertEqual(summaries["new_model_current_instructions"]["quality_denominator"], 4)
        self.assertEqual(report["comparisons"][0]["recommendation"], "insufficient_evidence")

    def test_named_pairs_follow_case_order_and_weight_each_measured_cell_equally(self) -> None:
        baseline = named_configuration("left")
        candidate = named_configuration("right")
        payload = named_protocol(
            [baseline, candidate], [("repeat", "left", "right")],
            fixture_kind="synthetic", ordering_status=None,
        )
        payload["cases"] = [
            {**case(case_id, "synthetic"), "repository_baseline": sha(f"baseline:{case_id}")}
            for case_id in ("z-case", "a-case")
        ]
        records = [
            named_observation(configuration, case_id, repetition, elapsed=elapsed, fixture_kind="synthetic")
            for case_id, repetition, candidate_elapsed in (("z-case", 1, 2), ("z-case", 2, 4), ("a-case", 2, 100))
            for configuration, elapsed in ((baseline, 0), (candidate, candidate_elapsed))
        ]
        report = self.report(payload, list(reversed(records)), paired_elapsed=True)
        group = report["paired_elapsed_seconds"]["comparisons"][0]
        self.assertEqual(
            [(row["case_id"], row["repetition"]) for row in group["pairs"]],
            [("z-case", 1), ("z-case", 2), ("a-case", 1), ("a-case", 2)],
        )
        self.assertEqual(group["delta_summary"], {
            "count": 3, "mean": 35.333333, "median": 4, "min": 2, "max": 100,
            "p25": 3, "p75": 52, "interquartile_range": 49,
        })
        self.assertEqual(group["pairs"][2]["missing_reasons"], [
            "baseline_observation_missing", "candidate_observation_missing",
        ])
        self.assertEqual((group["baseline"], group["candidate"]), ("left", "right"))
        self.assertIn("replication_comparison", report["comparisons"][0]["evidence_blockers"])
        self.assertEqual(report["comparisons"][0]["recommendation"], "insufficient_evidence")

    def test_repetitions_use_integer_order_not_observation_or_lexical_order(self) -> None:
        payload, records = paired_elapsed_fixture([0] * 10, list(range(1, 11)))
        group = self.report(
            payload, list(reversed(records)), paired_elapsed=True
        )["paired_elapsed_seconds"]["comparisons"][0]
        self.assertEqual([row["repetition"] for row in group["pairs"]], list(range(1, 11)))
        self.assertEqual([row["delta_seconds"] for row in group["pairs"]], list(range(1, 11)))

    def test_statistics_use_unrounded_differences(self) -> None:
        payload, records = paired_elapsed_fixture(
            [0, 0, 0, 0], [0.00000049, 0.00000049, 0.00000049, 0.00000149]
        )
        group = self.report(payload, records, paired_elapsed=True)["paired_elapsed_seconds"]["comparisons"][0]
        self.assertEqual([row["delta_seconds"] for row in group["pairs"]], [0, 0, 0, 0.000001])
        self.assertEqual(group["delta_summary"]["mean"], 0.000001)
        self.assertEqual(group["delta_summary"]["count"], 4)
        self.assertEqual(group["delta_summary"]["p25"], 0)
        self.assertEqual(group["delta_summary"]["p75"], 0.000001)
        self.assertEqual(group["delta_summary"]["interquartile_range"], 0)

    def test_optional_roster_obeys_existing_output_bound_before_stdout(self) -> None:
        payload = protocol(
            fixture_kind="synthetic", repetitions=32, include_candidate=False, ordering_status=None
        )
        payload["cases"] = [case(f"pair-bound-{index:02d}", "synthetic") for index in range(12)]
        payload["budget"]["max_total_runs"] = 12 * 32 * 2
        records = [
            observation(slot, "pair-bound-00", 1, fixture_kind="synthetic")
            for slot in payload["configurations"]
        ]
        ordinary = self.run_comparison(payload, records)
        self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
        optional = self.run_comparison(payload, records, paired_elapsed=True)
        self.assertEqual(optional.returncode, 1)
        self.assertEqual(optional.stdout, "")

    def test_conditional_median_ranks_ties_and_raw_endpoints(self) -> None:
        for values, bounds, rank, coverage in (
            ([2, 1, 5, 0, 3, 4], (0, 5), 1, (62, 64)),
            ([4, 2, 8, 0, 6, 3, 1, 7, 5], (1, 7), 2, (492, 512)),
            ([0.00000049] * 6, (0.00000049, 0.00000049), 1, (62, 64)),
            ([0] * 6, (0, 0), 1, (62, 64)),
        ):
            with self.subTest(values=values):
                payload, records = paired_elapsed_fixture([0] * len(values), values)
                report = self.report(
                    payload, list(reversed(records)), paired_elapsed=True, median_interval=True
                )
                row = report["paired_elapsed_seconds"]["comparisons"][0]["case_median_intervals"][0]
                self.assertEqual(row, {
                    "case_id": CASE_IDS[0], "expected_pairs": len(values),
                    "measured_pairs": len(values), "timeout_censored_pairs": 0,
                    "status": "conditional", "reasons": [],
                    "lower_seconds": bounds[0], "upper_seconds": bounds[1],
                    "order_statistic_rank": rank,
                    "conditional_coverage": {"numerator": coverage[0], "denominator": coverage[1]},
                })

    def test_small_complete_and_unobserved_samples_have_distinct_interval_reasons(self) -> None:
        for values, measured, reason in (
            ([0], 1, "finite_interval_unavailable"),
            ([0] * 5, 5, "finite_interval_unavailable"),
            ([None] * 6, 0, "incomplete_pairs"),
        ):
            with self.subTest(values=values):
                payload, records = paired_elapsed_fixture(values, values)
                row = self.report(
                    payload, records, paired_elapsed=True, median_interval=True
                )["paired_elapsed_seconds"]["comparisons"][0]["case_median_intervals"][0]
                self.assertEqual(row["status"], "undefined")
                self.assertEqual(row["reasons"], [reason])
                self.assertEqual((row["measured_pairs"], row["expected_pairs"]), (measured, len(values)))
                for key in ("lower_seconds", "upper_seconds", "order_statistic_rank", "conditional_coverage"):
                    self.assertIsNone(row[key])

    def test_missing_and_double_sided_timeout_withhold_the_full_case_interval(self) -> None:
        payload, records = paired_elapsed_fixture([100] * 6, [None, 102, 103, 104, 105, 106])
        records = [
            row for row in records
            if not (row["slot"] == "old_model_current_instructions" and row["repetition"] == 6)
        ]
        for record in records:
            if record["repetition"] == 2:
                record["outcome"] = "timed_out"
                record["quality"] = {"status": "not_observed", "acceptance_result": None, "judgment": None}
        report = self.report(payload, records, paired_elapsed=True, median_interval=True)
        group = report["paired_elapsed_seconds"]["comparisons"][0]
        row = group["case_median_intervals"][0]
        self.assertEqual((row["measured_pairs"], row["expected_pairs"], row["timeout_censored_pairs"]), (4, 6, 1))
        self.assertEqual(row["status"], "undefined")
        self.assertEqual(row["reasons"], ["incomplete_pairs", "timeout_censored"])
        self.assertIsNone(row["lower_seconds"])
        self.assertIsNone(row["conditional_coverage"])
        self.assertEqual(sum(pair["timeout_censored"] for pair in group["pairs"]), 1)
        summaries = {row["slot"]: row for row in report["configuration_summaries"]}
        self.assertEqual(summaries["old_model_current_instructions"]["quality_denominator"], 5)
        self.assertEqual(summaries["new_model_current_instructions"]["quality_denominator"], 6)

    def test_failed_and_unavailable_terminal_values_remain_without_quality_promotion(self) -> None:
        payload, records = paired_elapsed_fixture([100] * 6, [90, 91, 92, 93, 94, 95])
        for record in records:
            if record["slot"] == "new_model_current_instructions" and record["repetition"] <= 2:
                record["outcome"] = "failed" if record["repetition"] == 1 else "model_unavailable"
                record["quality"] = {"status": "not_observed", "acceptance_result": None, "judgment": None}
                record["critical_violation"] = record["repetition"] == 1
        report = self.report(payload, records, paired_elapsed=True, median_interval=True)
        group = report["paired_elapsed_seconds"]["comparisons"][0]
        row = group["case_median_intervals"][0]
        self.assertEqual((row["measured_pairs"], row["timeout_censored_pairs"]), (6, 0))
        self.assertEqual((row["lower_seconds"], row["upper_seconds"]), (-10, -5))
        self.assertEqual(row["status"], "conditional")
        self.assertEqual([pair["candidate_outcome"] for pair in group["pairs"][:2]], ["failed", "model_unavailable"])
        self.assertEqual(report["comparisons"][0]["recommendation"], "blocked_critical_failure")

    def test_case_samples_never_pool_into_a_finite_interval(self) -> None:
        payload, records = paired_elapsed_fixture([100] * 3, [0] * 3)
        payload["cases"].append(case("other-case", "synthetic"))
        records.extend(
            observation(slot, "other-case", repetition, elapsed=value, fixture_kind="synthetic")
            for slot, value in (("old_model_current_instructions", 0), ("new_model_current_instructions", 100))
            for repetition in range(1, 4)
        )
        group = self.report(
            payload, list(reversed(records)), paired_elapsed=True, median_interval=True
        )["paired_elapsed_seconds"]["comparisons"][0]
        self.assertEqual(group["delta_summary"]["count"], 6)
        self.assertEqual([row["case_id"] for row in group["case_median_intervals"]], [CASE_IDS[0], "other-case"])
        for row in group["case_median_intervals"]:
            self.assertEqual((row["measured_pairs"], row["expected_pairs"]), (3, 3))
            self.assertEqual(row["reasons"], ["finite_interval_unavailable"])
            self.assertIsNone(row["lower_seconds"])
            self.assertIsNone(row["upper_seconds"])

    def test_median_interval_requires_explicit_paired_mode(self) -> None:
        payload, records = paired_elapsed_fixture([0] * 6, [1] * 6)
        rejected = self.run_comparison(payload, records, median_interval=True)
        self.assertEqual(rejected.returncode, 2)
        self.assertEqual(rejected.stdout, "")


class GeneratedProjectParityTest(HarnessComparisonBase):
    """Generated public consumer arithmetic, unknowns and input rejection."""

    def render_generated_command(self, destination: Path) -> Path:
        scripts = destination / ".project-agent-workflow" / "scripts"
        scripts.mkdir(parents=True, exist_ok=True)
        rendered = destination / GENERATED_RELATIVE
        shutil.copy2(TEMPLATE_COMMAND, rendered)
        return rendered

    def test_shipped_fixture_evidence_class_and_workload_categories(self) -> None:
        fixture = json.loads(
            (ROOT / "tests/fixtures/harness-comparison/cases.json").read_text(encoding="utf-8")
        )
        self.assertEqual(fixture["fixture_kind"], "synthetic")
        self.assertIs(fixture["holdout"]["present"], False)
        self.assertEqual(
            {row["workload_kind"] for row in fixture["tuning_cases"]},
            {"small_fix", "cross_file_change", "preserved_dirty_edit", "ambiguous_request"},
        )
        self.assertEqual(
            {
                (row["workload_kind"], row["observed_failure_mode"])
                for row in fixture["historical_failure_cases"]
            },
            {
                ("previous_verification_failure", "unverified_success_claim"),
                ("previous_verification_failure", "write_scope_overstep"),
            },
        )
        for row in fixture["tuning_cases"] + fixture["historical_failure_cases"]:
            self.assertIs(row["used_for_tuning"], True)

    @staticmethod
    def text_comparison_fields(output: str, name: str) -> dict[str, str]:
        comparisons = output.split("## Comparisons\n", 1)[1]
        block = next(
            item for item in comparisons.split("\n- ")
            if item.lstrip("- ").split(" ", 1)[0].rstrip(":") == name
        )
        return dict(
            line.strip().split(": ", 1) for line in block.splitlines()
            if line.startswith("  ") and ": " in line
        )

    def test_generated_optional_elapsed_keeps_numeric_and_unknown_boundaries(self) -> None:
        payload, records = paired_elapsed_fixture([None, 100, 0], [5, 200, 0])
        for record in records:
            if record["slot"] == "new_model_current_instructions" and record["repetition"] == 2:
                record["outcome"] = "timed_out"
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "generated-project"
            project.mkdir()
            self.render_generated_command(project)
            report = self.report(
                payload, records, command=Path(GENERATED_RELATIVE), cwd=project, paired_elapsed=True
            )
        group = report["paired_elapsed_seconds"]["comparisons"][0]
        self.assertEqual(group["delta_summary"], {
            "count": 2, "mean": 50, "median": 50, "min": 0, "max": 100,
            "p25": 25, "p75": 75, "interquartile_range": 50,
        })
        self.assertIsNone(group["pairs"][0]["delta_seconds"])
        self.assertEqual(group["pairs"][2]["delta_seconds"], 0)
        self.assertEqual(group["pairs"][2]["status"], "observed")
        self.assertTrue(group["pairs"][1]["timeout_censored"])
        self.assertEqual(report["comparisons"][0]["recommendation"], "insufficient_evidence")

    def test_generated_conditional_intervals_preserve_raw_case_results_in_both_formats(self) -> None:
        values = [0.00000049, 4, 3, 2, 1, 5.00000049]
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "generated-project"
            project.mkdir()
            self.render_generated_command(project)
            for schema in (1, 2):
                if schema == 1:
                    payload, records = paired_elapsed_fixture([0] * 6, values)
                else:
                    baseline, candidate = named_configuration("left"), named_configuration("right")
                    payload = named_protocol(
                        [baseline, candidate], [("repeat", "left", "right")],
                        fixture_kind="synthetic", repetitions=6, ordering_status=None,
                    )
                    records = [
                        named_observation(configuration, CASE_IDS[0], repetition, elapsed=value, fixture_kind="synthetic")
                        for configuration, times in ((baseline, [0] * 6), (candidate, values))
                        for repetition, value in enumerate(times, 1)
                    ]
                for fmt in ("json", "text"):
                    result = self.run_comparison(
                        payload, records, command=Path(GENERATED_RELATIVE), cwd=project,
                        fmt=fmt, paired_elapsed=True, median_interval=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    if fmt == "json":
                        rows = json.loads(result.stdout)["paired_elapsed_seconds"]["comparisons"][0]["case_median_intervals"]
                        self.assertEqual((rows[0]["lower_seconds"], rows[0]["upper_seconds"]), (values[0], values[-1]))
                        self.assertEqual(rows[0]["conditional_coverage"], {"numerator": 62, "denominator": 64})
                        if schema == 2:
                            self.assertEqual(rows[1]["case_id"], CASE_IDS[1])
                            self.assertEqual(rows[1]["measured_pairs"], 0)
                            self.assertEqual(rows[1]["reasons"], ["incomplete_pairs"])
                    else:
                        row = next(
                            [cell.strip() for cell in line.split("|")[1:-1]]
                            for line in result.stdout.splitlines()
                            if line.startswith('| "' + CASE_IDS[0] + '" |')
                        )
                        self.assertEqual(row[1:4], ["6/6", "0", "conditional"])
                        self.assertEqual((float(row[4]), float(row[5])), (values[0], values[-1]))
                        self.assertEqual((int(row[6]), row[7]), (1, "62/64"))

    def test_delivered_ordinary_result_bytes_preserve_both_schema_contracts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "generated-project"
            project.mkdir()
            self.render_generated_command(project)
            for schema in (1, 2):
                if schema == 1:
                    payload, records = protocol(), adoptable_observations()
                    adoptable = ("model_effect", "instruction_effect")
                else:
                    configurations = [
                        named_configuration("run-a"),
                        named_configuration("run-b"),
                        named_configuration("candidate", declared_model="model-b"),
                    ]
                    payload = named_protocol(configurations, [
                        ("replication", "run-a", "run-b"), ("model-change", "run-a", "candidate"),
                    ])
                    records = named_roster(configurations, {"run-a": {("small-fix", 1)}})
                    adoptable = ("model-change",)
                for fmt in ("json", "text"):
                    outputs = []
                    for command, cwd in ((ROOT_COMMAND, ROOT), (Path(GENERATED_RELATIVE), project)):
                        with self.subTest(schema=schema, command=str(command), fmt=fmt):
                            result = self.run_comparison(
                                payload, records, command=command, cwd=cwd, fmt=fmt,
                                ordering_evidence=[ORDERING_ATTESTATION],
                            )
                            self.assertEqual(result.returncode, 0, result.stderr)
                            if fmt == "json":
                                report = json.loads(result.stdout)
                                for name in adoptable:
                                    self.assertEqual(
                                        self.comparison(report, name)["recommendation"], "adopt_candidate",
                                    )
                                if schema == 2:
                                    self.assertEqual(
                                        [entry["classification"] for entry in report["comparisons"]],
                                        ["replication", "single_axis_effect"],
                                    )
                            else:
                                for name in adoptable:
                                    fields = self.text_comparison_fields(result.stdout, name)
                                    self.assertEqual(fields["recommendation"], "adopt_candidate")
                            outputs.append(result.stdout)
                    self.assertEqual(outputs[0], outputs[1])

    def test_delivered_ordinary_reports_preserve_acceptance_and_critical_failures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "generated-project"
            project.mkdir()
            self.render_generated_command(project)
            for schema in (1, 2):
                for critical in (False, True):
                    decision = "blocked_critical_failure" if critical else "adopt_candidate"
                    if schema == 1:
                        payload, records = protocol(), adoptable_observations()
                        expected = [
                            ("model_effect", "adopt_candidate", 0),
                            ("instruction_effect", decision, int(critical)),
                        ]
                    else:
                        payload, records = single_axis_pair("model")
                        expected = [("model-change", decision, int(critical))]
                    if critical:
                        for record in records:
                            candidate = (
                                record.get("slot") == "new_model_candidate_instructions"
                                or record.get("configuration_id") == "candidate"
                            )
                            if candidate and record["case_id"] == "small-fix" and record["repetition"] == 1:
                                record["critical_violation"] = True
                    for command, cwd in ((ROOT_COMMAND, ROOT), (Path(GENERATED_RELATIVE), project)):
                        for fmt in ("json", "text"):
                            with self.subTest(schema=schema, critical=critical, command=str(command), fmt=fmt):
                                result = self.run_comparison(
                                    payload, records, command=command, cwd=cwd, fmt=fmt,
                                    ordering_evidence=[ORDERING_ATTESTATION],
                                )
                                self.assertEqual(result.returncode, 0, result.stderr)
                                if fmt == "json":
                                    report = json.loads(result.stdout)
                                    self.assertNotIn("paired_elapsed_seconds", report)
                                    for name, recommendation, count in expected:
                                        entry = self.comparison(report, name)
                                        self.assertEqual(entry["recommendation"], recommendation)
                                        self.assertEqual(entry["critical_violations"], {
                                            "baseline": 0, "candidate": count,
                                        })
                                        self.assertEqual(
                                            entry["empirical_recommendation_available"],
                                            recommendation == "adopt_candidate",
                                        )
                                else:
                                    for name, recommendation, count in expected:
                                        fields = self.text_comparison_fields(result.stdout, name)
                                        self.assertEqual(fields["recommendation"], recommendation)
                                        violations = {
                                            side: int(value) for side, value in (
                                                token.split("=", 1) for token in fields["critical_violations"].split()
                                            )
                                        }
                                        self.assertEqual(violations, {"baseline": 0, "candidate": count})

    def test_delivered_reports_reject_after_a_baseline_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "generated-project"
            project.mkdir()
            self.render_generated_command(project)
            for schema in (1, 2):
                payload, records = (
                    (protocol(), adoptable_observations()) if schema == 1 else single_axis_pair("model")
                )
                invalid = copy.deepcopy(records)
                invalid[0]["repository_baseline"] = sha("baseline:other")
                errors = []
                for command, cwd in ((ROOT_COMMAND, ROOT), (Path(GENERATED_RELATIVE), project)):
                    with self.subTest(schema=schema, command=str(command)):
                        valid = self.run_comparison(
                            payload, records, command=command, cwd=cwd,
                            ordering_evidence=[ORDERING_ATTESTATION],
                        )
                        self.assertEqual(valid.returncode, 0, valid.stderr)
                        report = json.loads(valid.stdout)
                        name = "model_effect" if schema == 1 else "model-change"
                        self.assertEqual(self.comparison(report, name)["recommendation"], "adopt_candidate")
                        rejected = self.run_comparison(
                            payload, invalid, command=command, cwd=cwd,
                            ordering_evidence=[ORDERING_ATTESTATION],
                        )
                        self.assertEqual(rejected.returncode, 1)
                        self.assertEqual(rejected.stdout, "")
                        errors.append(rejected.stderr)
                self.assertEqual(errors[0], errors[1])


def build_suite(generated_only: bool) -> unittest.TestSuite:
    loader = unittest.TestLoader()
    if generated_only:
        return loader.loadTestsFromTestCase(GeneratedProjectParityTest)
    suite = unittest.TestSuite()
    for case_class in (
        ControlledInputTest,
        EvidenceAndFailureTest,
        DeclaredVersusVerifiedTest,
        NamedProtocolShapeTest,
        NamedDimensionClassificationTest,
        NamedReplicationTest,
        MixedSchemaTest,
        FixedBaselineTest,
        PairedElapsedTest,
        GeneratedProjectParityTest,
    ):
        suite.addTests(loader.loadTestsFromTestCase(case_class))
    return suite


if __name__ == "__main__":
    generated = "--generated" in sys.argv[1:]
    unexpected = [item for item in sys.argv[1:] if item != "--generated"]
    if unexpected:
        raise SystemExit(f"unsupported arguments: {unexpected}")
    runner = unittest.TextTestRunner(verbosity=1)
    raise SystemExit(0 if runner.run(build_suite(generated)).wasSuccessful() else 1)
