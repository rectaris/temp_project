#!/usr/bin/env python3
"""Static checks for the Copier template without requiring Copier."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
import re
import stat
import subprocess
import sys
import os
import tomllib
import yaml
from typing import Any
from itertools import combinations, product
from pathlib import Path

from project_workflow import copier_fixture_validator
from project_workflow.copier_inventory import (
    CONDITIONAL_GENERATED,
    EXPECTED_CHOICE_VALUES,
    EXPECTED_DEFAULT_VALUES,
    GENERATED_REQUIRED,
    JAPANESE_RE,
    PAIRWISE_FIXTURE,
    QUESTIONS,
    REMOVED_ACTIVATION_QUESTIONS,
    REMOVED_LOCAL_WORKFLOW_QUESTIONS,
    SOURCE_PYTHON_COMPILE,
    SOURCE_REQUIRED,
    SOURCE_SHELL_LINT,
)


ROOT = Path(__file__).resolve().parents[1]


def fail(message: str) -> None:
    print(f"template check failed: {message}", file=sys.stderr)
    raise SystemExit(1)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def normalized_template_core(path: str) -> str:
    return (
        read(path)
        .replace(".project-agent-workflow/skills/", ".codex/skills/")
        .replace(".project-agent-workflow/", "")
        .replace(".agents/skills/", ".codex/skills/")
    )


def require_sequential_worker() -> None:
    path = ROOT / "template/.codex/agents/sequential_plan_worker.toml"
    text = path.read_text(encoding="utf-8")
    required = (
        'name = "sequential_plan_worker"',
        'model = "gpt-5.6-terra"',
        'model_reasoning_effort = "medium"',
        'sandbox_mode = "read-only"',
        "Do not process the next active plan",
        "Do not spawn descendant agents",
        "Do not edit the assigned plan's status",
        "Do not commit changes",
        ".project-agent-workflow/scripts/run-sandboxed-plan-worker.py run <plan>",
    )
    for marker in required:
        if marker not in text:
            fail(f"sequential worker missing required contract: {marker}")


def require_spark_named_only_as_retired(relative: str, text: str) -> None:
    lowered = text.lower()
    if "spark medium" in lowered or "gpt-5.3-codex-spark medium" in lowered:
        fail(f"{relative} still routes writable work to the retired gpt-5.3-codex-spark")
    for line in lowered.splitlines():
        if "gpt-5.3-codex-spark" in line and "retired" not in line:
            fail(f"{relative} names gpt-5.3-codex-spark without stating that it is retired")


def require_agent_model_profiles() -> None:
    expected = {
        "change_reviewer": ("gpt-5.6-sol", "high"),
        "docs_researcher": ("gpt-5.6-luna", "medium"),
        "evidence_synthesizer": ("gpt-5.6-luna", "xhigh"),
        "fast_scoped_worker": ("gpt-5.6-terra", "medium"),
        "repo_explorer": ("gpt-5.6-luna", "low"),
        "scoped_worker": ("gpt-5.6-terra", "medium"),
        "sequential_plan_worker": ("gpt-5.6-terra", "medium"),
    }
    for name, (model, effort) in expected.items():
        text = read(f"template/.codex/agents/{name}.toml")
        for marker in (f'model = "{model}"', f'model_reasoning_effort = "{effort}"'):
            if marker not in text:
                fail(f"{name} missing fixed model profile: {marker}")


def require_fast_scoped_worker() -> None:
    path = ROOT / "template/.codex/agents/fast_scoped_worker.toml"
    text = path.read_text(encoding="utf-8")
    required = (
        'name = "fast_scoped_worker"',
        'model = "gpt-5.6-terra"',
        'model_reasoning_effort = "medium"',
        'sandbox_mode = "workspace-write"',
        "Require an explicit write scope and predetermined validation",
        "Stop and report unexpected tracked-file deletion",
        "Do not spawn descendant agents",
        "Do not commit, tag, push, release",
    )
    for marker in required:
        if marker not in text:
            fail(f"fast scoped worker missing required contract: {marker}")


def require_evidence_synthesizer() -> None:
    path = ROOT / "template/.codex/agents/evidence_synthesizer.toml"
    text = path.read_text(encoding="utf-8")
    required = (
        'name = "evidence_synthesizer"',
        'model = "gpt-5.6-luna"',
        'model_reasoning_effort = "xhigh"',
        'sandbox_mode = "read-only"',
        "compares multiple repositories, logs, specifications, implementation alternatives, or cause hypotheses",
        "Do not edit files, execute external writes",
        "Do not spawn descendant agents",
        "final high-risk judgment",
    )
    for marker in required:
        if marker not in text:
            fail(f"evidence synthesizer missing required contract: {marker}")


def require_orchestration_policy_markers() -> None:
    template_spec = read("template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md").lower()
    template_agents = read("template/.project-agent-workflow/AGENTS.md.jinja").lower()
    template_plan_workflow = read("template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md").lower()
    root_orchestration = read("references/orchestration.md").lower()
    shared_markers = (
        "per-task user instruction",
        "repository-wide",
        "independent helper work",
        "main agent owns",
        "expected context reduction",
        "parallelism",
        "review value",
        "repository breadth alone",
        "proactively",
        "non-overlapping",
        "short deterministic",
        "cost",
        "write scope",
        "context files read-only",
        "advisory",
        "external writes",
        "authorization",
        "destructive",
        "secrets",
        "separate explicit policy",
        "final high-risk",
        "final report",
        "role",
        "acceptance",
        "admissible implementation slice",
        "implementation_risk",
        "implementation_ambiguity",
        "including `low`/`low`",
        "`gpt-5.3-codex-spark` is retired and is never selected",
        "terra medium",
        "state path outside the repository",
        "orchestration run identifier",
        "symlinked targets or ancestors",
        "skipped known-unavailable starts",
        "finite and nonnegative",
        "prompts, raw output, environment values, or credentials",
        "worker completion receipt",
        "consumed-attempt replay rejection",
        "receipt claims are advisory only",
        "run-sandboxed-plan-worker.py correct",
        "aggregate patch",
        "at most one correction round",
        "independent_review_limit` is two",
        "third review request is refused",
        "rejected patch never touches the source",
        "candidate generation and correction do not run plan validation",
        "parent diff review",
        "critical-invariant review",
        "focused_validation",
        "validation_authority_scope",
        "validation_witness_map",
        "authoritative_only_reason",
        "earliest parent-owned witness",
        "network-isolated review clone",
        "authoritative",
        "bounded parent implementation",
        "independent change review",
        "diagnosis_required",
        "failed-operation digest",
        "observed exit status",
        "inconclusive",
        "disputed",
        "repair_required",
        "repair-evidence",
        "fresh plan digest",
        "replan_required",
        "requirement change needs separate explicit user authorization",
        "elapsed time is telemetry",
        "plan-execution-state.py",
        "independent-review receipt",
        "--plan-execution-state",
        "--predecessor-plan-execution-state",
        "predecessor_acceptance",
        "writable_attempt_started",
        "attempt_closed",
        "successor_claimed",
        "review_evidence_digest",
        "acceptance_unmet",
        "multiple_invariants_coupled",
        "global task lock",
        "plan_execution_attempt_id",
        "at least 30 percent lower median",
        "p95 time no more than 10 percent worse",
        "run-sandboxed-plan-worker.py run",
        "read-only",
        "worker completion receipt",
        "admitted patch digest",
        "mutable lifecycle",
        "candidate-manifest",
    )
    for marker in shared_markers:
        if marker not in template_spec:
            fail(f"template managed SPEC_ORCHESTRATION missing marker: {marker}")
    for marker in (
        "per-task user instruction",
        "do not delegate",
        "final ownership",
        "main session",
        "external writes",
        "secrets",
        "short deterministic",
        "authorization",
        "advisory",
        "role",
        "scope",
        "acceptance",
        "run-sandboxed-plan-worker.py",
        "read-only",
        "diagnosis_required",
        "confirmed",
        "inconclusive",
        "disputed",
        "repair_required",
        "source-plan scope",
        "validation authority",
        "invariant boundaries",
        "source plan `deferred`",
        "fresh run",
        "never reopen a stopped ledger run",
        "never relabel requirement, authority, or security-boundary drift",
        "implementation-start authorization",
        "plan_purpose: implementation",
        "feasibility_evidence",
        "completion_conditions",
        "completion_witness_map",
        "outside plan-lifecycle records",
        "run-wide independent review budget is exhausted",
        "owner_continuation_authorization",
        "schema 4",
        "a third review is refused",
    ):
        if marker not in template_agents:
            fail(f"template managed AGENTS missing marker: {marker}")
    for marker in (
        "repair_required",
        "diagnosis_required",
        "failed-operation digest",
        "observed exit status",
        "confirmed",
        "inconclusive",
        "disputed",
        "independently repairable defect",
        "bounded write and validation scope",
        "source-plan scope",
        "validation authority",
        "invariant boundaries",
        "source acceptance",
        "external-effect authority",
        "separate bounded repair plan",
        "never reopen a `repair_required` execution run",
        "fresh plan digest",
        "security-boundary",
        "plan admission contract",
        "plan_purpose",
        "feasibility_evidence",
        "completion_conditions",
        "completion_witness_map",
        "reproduced_defect",
        "existing_mechanism",
        "bounded_prototype",
        "mechanical_transformation",
        "independent_review_limit` is two",
        "owner_continuation_authorization",
    ):
        if marker not in template_plan_workflow:
            fail(f"template SPEC_PLAN_WORKFLOW missing independent-repair marker: {marker}")
    for marker in (
        "per-task user instruction",
        "without waiting for a per-task user instruction",
        "repository-wide",
        "proactively",
        "independent helper work",
        "short deterministic",
        "multiple independent",
        "cross-specification",
        "validation, security, or orchestration",
        "large or dense",
        "context files read-only",
        "advisory",
        "external writes",
        "authorization",
        "separate explicit policy",
        "secrets",
        "destructive",
        "final report",
        "final high-risk",
        "write scope",
        "acceptance",
        "run-sandboxed-plan-worker.py run",
        "read-only",
        "at most one correction round",
        "independent_review_limit` is two",
        "third review request is refused",
    ):
        if marker not in root_orchestration:
            fail(f"root orchestration policy missing marker for template parity: {marker}")

    try:
        staged = json.loads(read("tests/fixtures/orchestration/staged-acceptance.json"))
    except json.JSONDecodeError as exc:
        fail(f"invalid staged orchestration fixture: {exc}")
    if staged.get("schema_version") != 2:
        fail("staged orchestration fixture is missing the event-evidence schema")
    if staged.get("performance_claim_status") not in {"measurement_pending", "measured_pass"}:
        fail("staged orchestration performance claim status is invalid")
    if staged.get("measured_evidence_file") != "staged-paired-measured-example.json":
        fail("staged orchestration must identify its paired runner evidence")
    if staged.get("evidence_file") != "staged-baseline-events.json" or staged.get("holdout_file") != "staged-holdout-events.json":
        fail("staged orchestration evidence and holdout must remain physically separated")
    evidence = json.loads(read("tests/fixtures/orchestration/staged-baseline-events.json"))
    holdout = json.loads(read("tests/fixtures/orchestration/staged-holdout-events.json"))
    scenarios = [*evidence.get("scenarios", []), *holdout.get("scenarios", [])]
    thresholds = staged.get("thresholds", {})
    if evidence.get("schema_version") != 2 or holdout.get("schema_version") != 2:
        fail("staged orchestration evidence must use commit-backed schema")
    if evidence.get("version") != "2026-08-13-plans-062-064-070-v3":
        fail("staged orchestration fixture is missing the versioned baseline")
    if {item.get("class") for item in scenarios if isinstance(item, dict)} != {"median", "edge", "negative", "holdout"}:
        fail("staged orchestration fixture must cover median, edge, negative, and holdout")
    holdouts = [item for item in scenarios if isinstance(item, dict) and item.get("class") == "holdout"]
    if len(holdouts) != 1 or holdouts[0].get("used_for_tuning") is not False:
        fail("staged orchestration holdout must remain outside reusable tuning prompts")
    if thresholds != {
        "minimum_median_reduction_fraction": 0.3,
        "maximum_p95_regression_fraction": 0.1,
        "maximum_implementation_generations": 3,
        "maximum_known_unavailable_primary_starts": 1,
        "authoritative_full_suite_runs_per_accepted_candidate": 1,
        "maximum_unresolved_high_medium_findings": 0,
    }:
        fail("staged orchestration thresholds differ from the accepted contract")

    restructuring = json.loads(read("tests/fixtures/orchestration/plan-restructuring-scenarios.json"))
    restructuring_holdout = json.loads(read("tests/fixtures/orchestration/plan-restructuring-holdout.json"))
    if set(restructuring) != {"schema_version", "requirements", "holdout_file", "scenarios"}:
        fail("plan restructuring fixture has an invalid exact shape")
    if restructuring.get("schema_version") != 1 or restructuring.get("holdout_file") != "plan-restructuring-holdout.json":
        fail("plan restructuring fixture has an unsupported schema or holdout")
    requirements = restructuring.get("requirements")
    if not isinstance(requirements, list) or {item.get("id") for item in requirements if isinstance(item, dict)} != {"P1", "P2", "P3", "P4", "P5"}:
        fail("plan restructuring fixture lost a critical requirement")
    if any(not isinstance(item, dict) or item.get("critical") is not True for item in requirements):
        fail("plan restructuring requirements must remain critical")
    expected_cases = {
        "median-multiple-independent-invariants": ("median", ["P1", "P2", "P4"], "multiple_independent_invariants", "atomic_restructure", "replan_required"),
        "edge-delegated-correction-budget-exhausted": ("edge", ["P1", "P2", "P4"], "candidate_correction_budget_exhausted", "atomic_restructure", "replan_required"),
        "edge-parent-direct-review-budget-exhausted": ("edge", ["P1", "P2", "P4"], "parent_remediation_budget_exhausted", "atomic_restructure", "replan_required"),
        "negative-scope-drift": ("negative", ["P1", "P2", "P4"], "scope_drift", "atomic_restructure", "replan_required"),
        "negative-specification-drift": ("negative", ["P1", "P2", "P4"], "spec_drift", "atomic_restructure", "replan_required"),
        "negative-security-boundary-drift": ("negative", ["P1", "P2", "P4"], "security_boundary_drift", "atomic_restructure", "replan_required"),
        "negative-post-authoritative-design-change": ("negative", ["P1", "P2", "P4"], "post_authoritative_design_change", "atomic_restructure", "replan_required"),
        "median-plan119-independent-validation-authorization-repair": ("median", ["P1", "P4", "P5"], "independent_repair_required", "defer_source_and_create_bounded_repair_plan", "repair_required"),
        "edge-repair-required-run-cannot-continue": ("edge", ["P1", "P5"], "independent_repair_required", "reject_transition", "repair_required"),
        "edge-checked-repair-resumes-source-with-fresh-run": ("edge", ["P5"], "repair_prerequisite_satisfied", "resume_source_with_fresh_execution", "in_progress"),
        "negative-independent-repair-with-source-scope-drift": ("negative", ["P1", "P2", "P5"], "scope_drift", "reject_repair_and_atomic_restructure", "replan_required"),
        "negative-independent-repair-with-validation-authority-drift": ("negative", ["P1", "P2", "P5"], "spec_drift", "reject_repair_and_atomic_restructure", "replan_required"),
        "negative-independent-repair-with-invariant-boundary-drift": ("negative", ["P1", "P2", "P5"], "multiple_independent_invariants", "reject_repair_and_atomic_restructure", "replan_required"),
        "negative-independent-repair-with-altered-authority": ("negative", ["P1", "P2", "P3", "P5"], "security_boundary_drift", "reject_repair_and_atomic_restructure", "replan_required"),
        "negative-unauthorized-requirement-replacement": ("negative", ["P3"], "requirement_change_not_authorized", "reject_transition", "pending_user_authorization"),
    }
    scenarios = restructuring.get("scenarios")
    if not isinstance(scenarios, list) or len(scenarios) != len(expected_cases):
        fail("plan restructuring scenario set is incomplete")
    observed: set[str] = set()
    for scenario in scenarios:
        if not isinstance(scenario, dict) or set(scenario) != {"id", "class", "used_for_tuning", "requirements", "input", "expected"}:
            fail("plan restructuring scenario has an invalid exact shape")
        scenario_id = scenario["id"]
        if scenario_id not in expected_cases or scenario_id in observed:
            fail("plan restructuring scenario identifiers differ from the accepted contract")
        scenario_class, covered, reason, action, state = expected_cases[scenario_id]
        if scenario["class"] != scenario_class or scenario["used_for_tuning"] is not True:
            fail(f"plan restructuring scenario class/tuning differs: {scenario_id}")
        if scenario["requirements"] != covered or scenario["expected"] != {"state": state, "reason_code": reason, "next_action": action}:
            fail(f"plan restructuring expected result differs: {scenario_id}")
        observed.add(scenario_id)
    if observed != set(expected_cases):
        fail("plan restructuring scenario set differs from the accepted contract")
    expected_holdout = [{
        "id": "holdout-security-drift-with-dirty-product-path",
        "class": "holdout",
        "used_for_tuning": False,
        "requirements": ["P1", "P2", "P4"],
        "input": {"event": "security_boundary_drift", "dirty_product_path": "config/project-owned.yaml"},
        "expected": {"state": "replan_required", "reason_code": "security_boundary_drift", "next_action": "atomic_restructure_preserving_dirty_path"},
    }, {
        "id": "holdout-independent-repair-rejects-stopped-run-reuse",
        "class": "holdout",
        "used_for_tuning": False,
        "requirements": ["P1", "P5"],
        "input": {"source_plan_status": "deferred", "repair_plan_status": "checked", "execution_run": "stopped_repair_required_run"},
        "expected": {"state": "repair_required", "reason_code": "independent_repair_required", "next_action": "reject_transition_and_initialize_fresh_run"},
    }]
    if set(restructuring_holdout) != {"schema_version", "scenarios"} or restructuring_holdout.get("schema_version") != 1:
        fail("plan restructuring holdout has an invalid exact shape")
    if restructuring_holdout.get("scenarios") != expected_holdout:
        fail("plan restructuring holdout must remain fixed and outside tuning scenarios")

    worker_scenarios_path = "tests/fixtures/orchestration/worker-contract-scenarios.json"
    worker_holdout_path = "tests/fixtures/orchestration/worker-contract-holdout.json"
    worker_scenarios_bytes = (ROOT / worker_scenarios_path).read_bytes()
    if hashlib.sha256(worker_scenarios_bytes).hexdigest() != "ff31f769bc13867be4eb3c66a86decff44c31d58aa6d523515c3ec0b19f55ebf":
        fail("worker-contract tuned scenario bytes differ from the preimplementation seal")
    worker_scenarios = json.loads(worker_scenarios_bytes.decode("utf-8"))
    if set(worker_scenarios) != {"schema_version", "suite", "used_for_tuning", "holdout_file", "base", "cases"}:
        fail("worker-contract scenarios have an invalid exact shape")
    if (
        worker_scenarios.get("schema_version") != 1
        or worker_scenarios.get("suite") != "worker-execution-contract"
        or worker_scenarios.get("used_for_tuning") is not True
        or worker_scenarios.get("holdout_file") != Path(worker_holdout_path).name
    ):
        fail("worker-contract scenarios have an unsupported identity or holdout link")
    scenario_cases = worker_scenarios.get("cases")
    if not isinstance(scenario_cases, list) or {case.get("class") for case in scenario_cases if isinstance(case, dict)} != {"median", "edge", "negative"}:
        fail("worker-contract scenarios must preserve median, edge, and negative classes")
    if any(not isinstance(case, dict) or case.get("used_for_tuning") is not True for case in scenario_cases):
        fail("worker-contract scenarios must remain tuned inputs")
    worker_holdout_bytes = (ROOT / worker_holdout_path).read_bytes()
    if hashlib.sha256(worker_holdout_bytes).hexdigest() != "a3f6fba464ecb20f6505a0537e37457d4f41783bb6ca2616158c1de69cedaa27":
        fail("worker-contract holdout bytes differ from the preimplementation seal")
    receipt_scenarios_path = "tests/fixtures/orchestration/worker-completion-receipt-scenarios.json"
    receipt_holdout_path = "tests/fixtures/orchestration/worker-completion-receipt-holdout.json"
    receipt_replacement_holdout_path = "tests/fixtures/orchestration/worker-completion-receipt-holdout-v2.json"
    receipt_scenarios_bytes = (ROOT / receipt_scenarios_path).read_bytes()
    if hashlib.sha256(receipt_scenarios_bytes).hexdigest() != "264462e6276aa4ab6da320e4773b570ac90353a793bb83abccc01993af21793a":
        fail("worker-completion-receipt tuned scenario bytes differ from the preimplementation seal")
    receipt_scenarios = json.loads(receipt_scenarios_bytes.decode("utf-8"))
    if set(receipt_scenarios) != {"schema_version", "suite", "used_for_tuning", "holdout_file", "base", "cases"}:
        fail("worker-completion-receipt scenarios have an invalid exact shape")
    if (
        receipt_scenarios.get("schema_version") != 1
        or receipt_scenarios.get("suite") != "worker-completion-receipt"
        or receipt_scenarios.get("used_for_tuning") is not True
        or receipt_scenarios.get("holdout_file") != Path(receipt_holdout_path).name
    ):
        fail("worker-completion-receipt scenarios have an unsupported identity or holdout link")
    receipt_cases = receipt_scenarios.get("cases")
    if not isinstance(receipt_cases, list) or {case.get("class") for case in receipt_cases if isinstance(case, dict)} != {"median", "edge", "negative"}:
        fail("worker-completion-receipt scenarios must preserve median, edge, and negative classes")
    if any(not isinstance(case, dict) or case.get("used_for_tuning") is not True for case in receipt_cases):
        fail("worker-completion-receipt scenarios must remain tuned inputs")
    receipt_coverage = {
        marker
        for case in receipt_cases
        for marker in (case.get("covers", []) if isinstance(case, dict) else [])
    }
    expected_receipt_coverage = {
        "successful_attempt", "failed_attempt", "initial_attempt", "correction_attempt",
        "failure_before_candidate", "partial_command_execution", "stale_receipt",
        "replayed_receipt", "plan_mismatch", "contract_mismatch", "patch_mismatch",
        "changed_path_mismatch", "false_success_claim", "missing_out_of_scope_declaration",
        "unknown_field", "duplicate_field", "oversized_receipt", "oversized_value",
        "path_traversal", "symlink_escape", "secret_inclusion", "raw_output_inclusion",
    }
    if receipt_coverage != expected_receipt_coverage:
        fail("worker-completion-receipt scenarios do not cover the accepted boundary")
    receipt_holdout_bytes = (ROOT / receipt_holdout_path).read_bytes()
    if hashlib.sha256(receipt_holdout_bytes).hexdigest() != "4473bf88c87cc99b16b3817d2d57169d2f3a5266ba08ece0758811d7644b3f76":
        fail("worker-completion-receipt holdout bytes differ from the preimplementation seal")
    receipt_replacement_holdout_bytes = (ROOT / receipt_replacement_holdout_path).read_bytes()
    if hashlib.sha256(receipt_replacement_holdout_bytes).hexdigest() != "ddbbedb5c65cfe16ae48763b403c1beb16c241b7a77ab9379a88f98c8dd0f8de":
        fail("worker-completion-receipt replacement holdout bytes differ from the independent seal")
    try:
        receipt_exposed_holdout = json.loads(receipt_holdout_bytes.decode("utf-8"))
        receipt_replacement_holdout = json.loads(receipt_replacement_holdout_bytes.decode("utf-8"))
        receipt_evidence = json.loads(
            (ROOT / "tests/fixtures/orchestration/worker-completion-receipt-evidence.json").read_text(
                encoding="utf-8"
            )
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"worker-completion-receipt integration evidence is invalid: {exc}")
    if set(receipt_evidence) != {
        "schema_version", "suite", "implementation_commit", "tuned_fixture",
        "exposed_holdout_fixture", "replacement_holdout_fixture", "runner_sha256",
        "template_runner_sha256", "observations", "source_acceptance",
    }:
        fail("worker-completion-receipt integration evidence has an invalid exact shape")
    if (
        receipt_evidence.get("schema_version") != 1
        or receipt_evidence.get("suite") != "worker-completion-receipt-integration"
        or receipt_evidence.get("tuned_fixture") != {
            "path": receipt_scenarios_path,
            "sha256": hashlib.sha256(receipt_scenarios_bytes).hexdigest(),
        }
        or receipt_evidence.get("exposed_holdout_fixture") != {
            "path": receipt_holdout_path,
            "sha256": hashlib.sha256(receipt_holdout_bytes).hexdigest(),
            "evidence_status": "known_regression_after_initial_failure",
        }
        or receipt_evidence.get("replacement_holdout_fixture") != {
            "path": receipt_replacement_holdout_path,
            "sha256": hashlib.sha256(receipt_replacement_holdout_bytes).hexdigest(),
            "evidence_status": "untuned_holdout",
        }
    ):
        fail("worker-completion-receipt evidence fixture bindings differ")
    receipt_implementation_commit = receipt_evidence.get("implementation_commit")
    if not isinstance(receipt_implementation_commit, str) or re.fullmatch(r"[0-9a-f]{40}", receipt_implementation_commit) is None:
        fail("worker-completion-receipt evidence implementation commit is invalid")
    receipt_committed_digests = []
    for relative in (
        "scripts/run-sandboxed-plan-worker.py",
        "template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py",
    ):
        result = subprocess.run(
            ["git", "show", f"{receipt_implementation_commit}:{relative}"],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode != 0:
            fail("worker-completion-receipt evidence implementation commit is unavailable")
        receipt_committed_digests.append(hashlib.sha256(result.stdout).hexdigest())
    if (
        receipt_evidence.get("runner_sha256") != receipt_committed_digests[0]
        or receipt_evidence.get("template_runner_sha256") != receipt_committed_digests[1]
        or receipt_committed_digests[0] != receipt_committed_digests[1]
    ):
        fail("worker-completion-receipt evidence runner bindings differ")
    expected_receipt_observations = [
        {
            "id": case["id"],
            "class": case["class"],
            "used_for_tuning": case["used_for_tuning"],
            **case["expected"],
        }
        for fixture in (
            receipt_scenarios,
            receipt_exposed_holdout,
            receipt_replacement_holdout,
        )
        for case in fixture["cases"]
    ]
    if receipt_evidence.get("observations") != expected_receipt_observations:
        fail("worker-completion-receipt evidence observations differ")
    receipt_source_contract = json.loads(
        (ROOT / "docs/plan/replanned/contracts/114-validate-structured-worker-completion.json").read_text(
            encoding="utf-8"
        )
    )
    expected_receipt_acceptance = [
        {"digest": item["digest"].removeprefix("sha256:"), "result": "passed"}
        for item in receipt_source_contract["source"]["acceptance"]
    ]
    if receipt_evidence.get("source_acceptance") != expected_receipt_acceptance:
        fail("worker-completion-receipt evidence acceptance bindings differ")
    evidence = json.loads(
        (ROOT / "tests/fixtures/orchestration/worker-contract-evidence.json").read_text(
            encoding="utf-8"
        )
    )
    if set(evidence) != {
        "schema_version", "suite", "implementation_commit", "tuned_fixture",
        "holdout_fixture", "runner_sha256", "template_runner_sha256",
        "observations", "source_acceptance",
    }:
        fail("worker-contract integration evidence has an invalid exact shape")
    if (
        evidence.get("schema_version") != 1
        or evidence.get("suite") != "worker-execution-contract-integration"
        or evidence.get("tuned_fixture") != {
            "path": worker_scenarios_path,
            "sha256": hashlib.sha256(worker_scenarios_bytes).hexdigest(),
        }
        or evidence.get("holdout_fixture") != {
            "path": worker_holdout_path,
            "sha256": hashlib.sha256(worker_holdout_bytes).hexdigest(),
        }
    ):
        fail("worker-contract integration evidence fixture bindings differ")
    current_runner_digest = hashlib.sha256(
        (ROOT / "scripts/run-sandboxed-plan-worker.py").read_bytes()
    ).hexdigest()
    current_template_runner_digest = hashlib.sha256(
        (ROOT / "template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py").read_bytes()
    ).hexdigest()
    implementation_commit = evidence.get("implementation_commit")
    if not isinstance(implementation_commit, str) or re.fullmatch(r"[0-9a-f]{40}", implementation_commit) is None:
        fail("worker-contract integration evidence implementation commit is invalid")
    committed_digests = []
    for relative in (
        "scripts/run-sandboxed-plan-worker.py",
        "template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py",
    ):
        result = subprocess.run(
            ["git", "show", f"{implementation_commit}:{relative}"],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode != 0:
            fail("worker-contract integration evidence implementation commit is unavailable")
        committed_digests.append(hashlib.sha256(result.stdout).hexdigest())
    if (
        evidence.get("runner_sha256") != committed_digests[0]
        or evidence.get("template_runner_sha256") != committed_digests[1]
        or committed_digests[0] != committed_digests[1]
        or current_runner_digest != current_template_runner_digest
    ):
        fail("worker-contract integration evidence runner bindings differ")
    expected_ids = [case["id"] for case in scenario_cases] + [
        "holdout-missing-parent-new-package-manifest"
    ]
    observations = evidence.get("observations")
    if not isinstance(observations, list) or [item.get("id") for item in observations] != expected_ids:
        fail("worker-contract integration evidence observations differ")
    replan_contract = json.loads(
        (ROOT / "docs/plan/replanned/contracts/113-generate-plan-bound-worker-contract.json").read_text(
            encoding="utf-8"
        )
    )
    expected_acceptance = [
        {"digest": item["digest"].removeprefix("sha256:"), "result": "passed"}
        for item in replan_contract["source"]["acceptance"]
    ]
    if evidence.get("source_acceptance") != expected_acceptance:
        fail("worker-contract integration evidence acceptance bindings differ")


def template_source_files() -> set[str]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "template"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    return {line for line in result.stdout.splitlines() if line and (ROOT / line).is_file()}


def require_template_manifest_complete() -> None:
    tracked = template_source_files()
    listed = {path for path in SOURCE_REQUIRED if path.startswith("template/")}
    missing = sorted(tracked - listed)
    stale = sorted(listed - tracked)
    if missing or stale:
        fail(f"template source manifest mismatch: missing={missing}, stale={stale}")


def require_referent_first_alignment() -> None:
    pairs = (
        ("docs/agent/SPEC_REFERENT_FIRST.md", "template/.project-agent-workflow/docs/agent/SPEC_REFERENT_FIRST.md"),
        (".codex/skills/define-referents-first/SKILL.md", "template/.project-agent-workflow/skills/define-referents-first/SKILL.md"),
        (
            ".codex/skills/define-referents-first/agents/openai.yaml",
            "template/.project-agent-workflow/skills/define-referents-first/agents/openai.yaml",
        ),
        (
            ".codex/skills/define-referents-first/references/workflow.md",
            "template/.project-agent-workflow/skills/define-referents-first/references/workflow.md",
        ),
        ("scripts/referent-contract.py", "template/.project-agent-workflow/scripts/referent-contract.py"),
        (".codex/hooks/semantic_guard_advisory.py", "template/.codex/hooks/semantic_guard_advisory.py"),
        (
            ".project-agent-workflow/hooks/semantic_guard_advisory.py",
            "template/.project-agent-workflow/hooks/semantic_guard_advisory.py",
        ),
    )
    for root_path, template_path in pairs:
        template_text = read(template_path)
        if "/.project-agent-workflow/" in template_path and not root_path.startswith(".project-agent-workflow/"):
            template_text = normalized_template_core(template_path)
        if read(root_path) != template_text:
            fail(f"referent-first root/template files differ: {root_path} != {template_path}")


def require_worker_backend_alignment() -> None:
    """Keep the capability boundary identical in both layouts.

    The runner resolves plan_implementation through this module and registry,
    and the read-only invocation resolves read-only capabilities through them
    and dispatches an enabled process backend, so a generated project that
    shipped a different copy would delegate through a different boundary than
    the one this repository tests. Every profile the registry names must also
    exist as a root profile and a template seed, because the registry names
    profiles it never owns.

    The root keeps the modules under scripts/project_workflow/ and the
    invocation under scripts/, while the generated layout keeps all of them in
    one flat scripts directory. The sibling-module import path is the only
    layout difference, and it is rewritten at run time rather than in the
    copies: the invocation looks for each module beside itself and then under
    project_workflow/, and each module loads its siblings from its own
    directory. The copies are therefore required to be byte-identical.
    """

    for root_relative, template_relative in (
        ("scripts/project_workflow/worker_backends.py", "template/.project-agent-workflow/scripts/worker_backends.py"),
        ("docs/agent/capability-registry.json", "template/.project-agent-workflow/docs/agent/capability-registry.json"),
        ("scripts/project_workflow/opencode_go_backend.py", "template/.project-agent-workflow/scripts/opencode_go_backend.py"),
        ("scripts/run-read-only-worker.py", "template/.project-agent-workflow/scripts/run-read-only-worker.py"),
    ):
        root_file = ROOT / root_relative
        template_file = ROOT / template_relative
        if root_file.read_bytes() != template_file.read_bytes():
            fail(f"root and generated capability boundary files differ: {root_relative}")
        if (root_file.stat().st_mode & 0o777) != (template_file.stat().st_mode & 0o777):
            fail(f"root and generated capability boundary file modes differ: {root_relative}")
    spec = importlib.util.spec_from_file_location(
        "copier_template_worker_backends", ROOT / "scripts/project_workflow/worker_backends.py"
    )
    if spec is None or spec.loader is None:
        fail("could not load the worker backend module")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    try:
        registry = module.load_registry(ROOT / "docs/agent/capability-registry.json")
        module.resolve_plan_implementation(ROOT / "docs/agent/capability-registry.json")
        for identifier, capability in registry.items():
            if capability.access == module.READ_ONLY:
                default = module.resolve_read_only(registry, identifier, {})
                if default.kind != module.NATIVE_PROFILE:
                    fail(f"read-only capability {identifier} must default to a native profile")
    except module.RegistryError as exc:
        fail(f"capability registry is invalid: {exc}")
    for capability in registry.values():
        for implementation in capability.implementations:
            for profile in implementation.profiles:
                for directory in (".codex/agents", "template/.codex/agents"):
                    if not (ROOT / directory / f"{profile}.toml").is_file():
                        fail(f"capability registry names a missing profile: {directory}/{profile}.toml")
    backend_spec = importlib.util.spec_from_file_location(
        "copier_template_opencode_go_backend", ROOT / "scripts/project_workflow/opencode_go_backend.py"
    )
    if backend_spec is None or backend_spec.loader is None:
        fail("could not load the OpenCode Go backend")
    backend_module = importlib.util.module_from_spec(backend_spec)
    sys.modules[backend_spec.name] = backend_module
    backend_spec.loader.exec_module(backend_module)
    seed_path = "template/docs/agent/opencode-go.json.jinja"
    if "docs/agent/opencode-go.json" not in GENERATED_REQUIRED or seed_path not in SOURCE_REQUIRED:
        fail("the project-owned OpenCode Go configuration seed must be inventoried")
    if read("docs/agent/opencode-go.json") != read(seed_path):
        fail("root and generated OpenCode Go configuration seeds differ")
    try:
        configuration = backend_module.read_configuration()
        if configuration.enabled_capabilities:
            fail("the shipped OpenCode Go configuration must enable no capability")
        if configuration.protocol != "chat_completions":
            fail("the shipped OpenCode Go configuration must use chat_completions")
    except backend_module.ConfigurationError as exc:
        fail(f"the disabled OpenCode Go configuration seed is invalid: {exc}")


def require_opencode_go_transport_alignment() -> None:
    """Keep the bounded Go inference transport identical in both layouts.

    The module is the credential boundary for delegated inference. A generated
    project that ran a different copy would enforce a different boundary than
    the one this repository tests, so the bytes and the mode must match.
    """

    root_module = ROOT / "scripts/project_workflow/opencode_go_transport.py"
    template_module = ROOT / "template/.project-agent-workflow/scripts/opencode_go_transport.py"
    if root_module.read_bytes() != template_module.read_bytes():
        fail("root and generated OpenCode Go transports differ")
    if (root_module.stat().st_mode & 0o777) != (template_module.stat().st_mode & 0o777):
        fail("root and generated OpenCode Go transport modes differ")
    module_text = read("scripts/project_workflow/opencode_go_transport.py")
    for marker in (
        'UPSTREAM_URL = f"{UPSTREAM_SCHEME}://{UPSTREAM_HOST}{UPSTREAM_PATH}"',
        'UPSTREAM_PATH = "/zen/go/v1/chat/completions"',
        "STRIPPED_REQUEST_HEADERS",
        "DENIED_REQUEST_BODY_KEYS",
        "def validate_socket_path",
        "PLACEHOLDER_API_KEY",
        "STATUS_REDIRECT_REFUSED",
    ):
        if marker not in module_text:
            fail(f"OpenCode Go transport missing boundary marker: {marker}")
    for forbidden in ("auth.json", "OPENCODE_API_KEY"):
        if forbidden in module_text:
            fail(f"OpenCode Go transport must not name a credential store: {forbidden}")
    for policy_path in (
        "docs/agent/external-services.yaml",
        "template/docs/agent/external-services.yaml.jinja",
    ):
        if "opencode_go:" not in read(policy_path):
            fail(f"external-service policy does not register opencode_go: {policy_path}")


def require_typesafe_root_only() -> None:
    """Keep the root TypeSafe registration out of the generic template.

    TypeSafe is this repository's provider choice. A generated project must
    not inherit it through its external-service policy or specification.
    """

    for template_path in (
        "template/docs/agent/external-services.yaml.jinja",
        "template/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md.jinja",
    ):
        if "typesafe" in read(template_path).casefold():
            fail(f"template external-service file names the root-only TypeSafe provider: {template_path}")


def require_harness_evaluation_alignment() -> None:
    """Keep the harness comparison command, policy, and routing aligned."""

    root_spec = "docs/agent/SPEC_HARNESS_EVALUATION.md"
    template_spec = "template/.project-agent-workflow/docs/agent/SPEC_HARNESS_EVALUATION.md"
    if read(root_spec) != normalized_template_core(template_spec):
        fail(f"harness evaluation root/template specifications differ: {root_spec} != {template_spec}")

    command = "template/.project-agent-workflow/scripts/compare-harness-runs.py"
    if command not in SOURCE_REQUIRED:
        fail("the harness comparison command must ship in the Copier template")
    if ".project-agent-workflow/scripts/compare-harness-runs.py" not in GENERATED_REQUIRED:
        fail("the harness comparison command must reach every generated project")
    if ".project-agent-workflow/docs/agent/SPEC_HARNESS_EVALUATION.md" not in GENERATED_REQUIRED:
        fail("the harness evaluation specification must reach every generated project")

    wrapper = read("scripts/compare-harness-runs.py")
    if "compare-harness-runs.py" not in wrapper or "template" not in wrapper:
        fail("the root harness comparison wrapper must delegate to the template implementation")

    implementation = read(command)
    for marker in (
        "old_model_current_instructions",
        "new_model_candidate_instructions",
        "uncontrolled runtime inputs",
        "blocked_critical_failure",
        "insufficient_evidence",
        "independently_reviewed_link_verified",
        "cannot authenticate the real-world truth",
    ):
        if marker not in implementation:
            fail(f"harness comparison command missing required marker: {marker}")

    # The new route must stay narrow: exactly one task type in each index may
    # require the harness specification.
    for index_path, prefix in (
        ("docs/agent/spec-index.yaml", ""),
        (
            "template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja",
            ".project-agent-workflow/",
        ),
    ):
        index = read(index_path)
        if "  harness_evaluation:" not in index:
            fail(f"{index_path} is missing the harness evaluation route")
        if index.count(f"{prefix}docs/agent/SPEC_HARNESS_EVALUATION.md") != 1:
            fail(f"{index_path} must route the harness evaluation specification exactly once")

    lint = read("scripts/lint-project-workflow.sh")
    for marker in (
        'python3 "$root/tests/test-harness-comparison.py"',
        'python3 "$root/tests/test-harness-comparison.py" --generated',
    ):
        if marker not in lint:
            fail(f"required lint does not register the harness comparison check: {marker}")


def copier_exclude_entries() -> list[str]:
    """Return the parsed `_exclude` patterns, so a comment cannot satisfy a check."""

    configuration = yaml.safe_load(read("copier.yml"))
    entries = configuration.get("_exclude") if isinstance(configuration, dict) else None
    if not isinstance(entries, list) or not all(isinstance(entry, str) for entry in entries):
        fail("copier.yml must declare a list of _exclude patterns")
    return entries


def require_harness_profile_alignment() -> None:
    """Keep optional profile policy, command, routing, and copy boundary aligned."""

    root_spec = "docs/agent/SPEC_HARNESS_PROFILES.md"
    template_spec = "template/.project-agent-workflow/docs/agent/SPEC_HARNESS_PROFILES.md"
    if read(root_spec) != normalized_template_core(template_spec):
        fail(f"harness profile root/template specifications differ: {root_spec} != {template_spec}")
    for path in (
        "scripts/check-harness-profile.py",
        "template/.project-agent-workflow/scripts/check-harness-profile.py",
        "docs/agent/harness-instructions.json",
        "template/.project-agent-workflow/docs/agent/harness-instructions.json",
        "docs/agent/harness-profile.json",
        "template/docs/agent/harness-profile.json.jinja",
        "tests/test-harness-profiles.py",
    ):
        if path not in SOURCE_REQUIRED:
            fail(f"harness profile source is not inventoried: {path}")
    for path in (
        ".project-agent-workflow/scripts/check-harness-profile.py",
        ".project-agent-workflow/docs/agent/SPEC_HARNESS_PROFILES.md",
        ".project-agent-workflow/docs/agent/harness-instructions.json",
        "docs/agent/harness-profile.json",
    ):
        if path not in GENERATED_REQUIRED:
            fail(f"harness profile output is not inventoried: {path}")
    if not any(
        "_copier_operation != 'copy'" in entry and "docs/agent/harness-profile.json" in entry
        for entry in copier_exclude_entries()
    ):
        fail("harness profile selection must be excluded from Copier updates")
    if "check-harness-profile.py" not in read("scripts/check-harness-profile.py"):
        fail("root harness profile wrapper must delegate to the template implementation")
    for index_path, prefix in (
        ("docs/agent/spec-index.yaml", ""),
        ("template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja", ".project-agent-workflow/"),
    ):
        index = read(index_path)
        if "  harness_profiles:" not in index or index.count(f"{prefix}docs/agent/SPEC_HARNESS_PROFILES.md") != 1:
            fail(f"{index_path} must contain one harness profile route")
    if 'python3 "$root/tests/test-harness-profiles.py"' not in read("scripts/lint-project-workflow.sh"):
        fail("required lint does not register harness profile tests")


def spec_index_route(index_path: str, name: str) -> dict:
    """Return one named routing entry so a check reads the route, not the file.

    Another route may legitimately cite the same specification as a
    conditional read, so counting whole-file occurrences would misreport it.
    """

    index = yaml.safe_load(read(index_path))
    routes = index.get("task_types") if isinstance(index, dict) else None
    if not isinstance(routes, dict) or not isinstance(routes.get(name), dict):
        fail(f"{index_path} must contain the {name} route")
    return routes[name]

def require_template_feedback_alignment() -> None:
    """Keep improvement-record policy, command, routing, and data ownership aligned."""

    root_spec = "docs/agent/SPEC_TEMPLATE_FEEDBACK.md"
    template_spec = "template/.project-agent-workflow/docs/agent/SPEC_TEMPLATE_FEEDBACK.md"
    if read(root_spec) != normalized_template_core(template_spec):
        fail(f"template feedback root/template specifications differ: {root_spec} != {template_spec}")
    for path in (
        "scripts/template-feedback.py",
        "template/.project-agent-workflow/scripts/template-feedback.py",
        root_spec,
        template_spec,
        "docs/agent/template-feedback.json",
        "template/docs/agent/template-feedback.json.jinja",
        "tests/test-template-feedback.py",
    ):
        if path not in SOURCE_REQUIRED:
            fail(f"template feedback source is not inventoried: {path}")
    for path in (
        ".project-agent-workflow/scripts/template-feedback.py",
        ".project-agent-workflow/docs/agent/SPEC_TEMPLATE_FEEDBACK.md",
        "docs/agent/template-feedback.json",
    ):
        if path not in GENERATED_REQUIRED:
            fail(f"template feedback output is not inventoried: {path}")
    # Improvement records are project-owned runtime data. Shipping one as a
    # Copier payload would seed every generated project with another project's
    # observations.
    for inventory, label in ((SOURCE_REQUIRED, "source"), (GENERATED_REQUIRED, "generated")):
        for path in inventory:
            if path.startswith("docs/template-feedback/") or "/docs/template-feedback/" in path:
                fail(f"actual improvement records must stay out of the {label} inventory: {path}")
    shipped = ROOT / "template/docs/template-feedback"
    if shipped.exists():
        fail("actual improvement records must not ship in the Copier template")
    if "template-feedback.py" not in read("scripts/template-feedback.py"):
        fail("root template feedback wrapper must delegate to the template implementation")
    configuration = yaml.safe_load(read("copier.yml"))
    question = configuration.get("template_feedback_mode") if isinstance(configuration, dict) else None
    if not isinstance(question, dict) or set(question.get("choices", {}).values()) != {
        "disabled",
        "agent_select_local",
    }:
        fail("copier.yml must offer the disabled and agent_select_local improvement record modes")
    if question.get("default") != "agent_select_local":
        fail("copier.yml must default improvement record preparation to agent_select_local")
    # The generated configuration copies project_slug into project_alias, so the
    # slug domain Copier accepts must stay inside the domain the command accepts.
    slug = configuration.get("project_slug") if isinstance(configuration, dict) else None
    validator = slug.get("validator", "") if isinstance(slug, dict) else ""
    if "^[a-z0-9][a-z0-9-]*$" not in validator or "project_slug | length > 64" not in validator:
        fail("copier.yml must bound project_slug to the alias domain the improvement record command accepts")
    if 'ALIAS_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")' not in read(
        "template/.project-agent-workflow/scripts/template-feedback.py"
    ):
        fail("the improvement record command must accept every project_slug Copier admits")
    for index_path, prefix in (
        ("docs/agent/spec-index.yaml", ""),
        ("template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja", ".project-agent-workflow/"),
    ):
        route = spec_index_route(index_path, "template_feedback")
        if route.get("required") != [f"{prefix}docs/agent/SPEC_TEMPLATE_FEEDBACK.md"]:
            fail(f"{index_path} must route template feedback to its own specification")
    for policy_path, command in (
        ("AGENTS.md", "scripts/template-feedback.py"),
        ("template/.project-agent-workflow/AGENTS.md.jinja", ".project-agent-workflow/scripts/template-feedback.py"),
    ):
        policy = read(policy_path)
        if command not in policy or "docs/agent/template-feedback.json" not in policy:
            fail(f"{policy_path} must route improvement record preparation to its command and mode")
    if 'python3 "$root/tests/test-template-feedback.py"' not in read("scripts/lint-project-workflow.sh"):
        fail("required lint does not register template feedback tests")

def require_template_requirements_alignment() -> None:
    """Keep collection policy, command, routing, and data ownership aligned."""

    root_spec = "docs/agent/SPEC_TEMPLATE_REQUIREMENTS.md"
    template_spec = "template/.project-agent-workflow/docs/agent/SPEC_TEMPLATE_REQUIREMENTS.md"
    if read(root_spec) != normalized_template_core(template_spec):
        fail(f"template requirement root/template specifications differ: {root_spec} != {template_spec}")
    for path in (
        "scripts/collect-template-feedback.py",
        "template/.project-agent-workflow/scripts/collect-template-feedback.py",
        root_spec,
        template_spec,
        "tests/test-template-feedback-collection.py",
    ):
        if path not in SOURCE_REQUIRED:
            fail(f"template requirement source is not inventoried: {path}")
    for path in (
        ".project-agent-workflow/scripts/collect-template-feedback.py",
        ".project-agent-workflow/docs/agent/SPEC_TEMPLATE_REQUIREMENTS.md",
    ):
        if path not in GENERATED_REQUIRED:
            fail(f"template requirement output is not inventoried: {path}")
    # Imported reports and derived requirement candidates are project-owned
    # runtime data. Shipping one would seed every generated project with
    # another project's observations and proposals.
    for inventory, label in ((SOURCE_REQUIRED, "source"), (GENERATED_REQUIRED, "generated")):
        for path in inventory:
            if path.startswith("docs/improvements/") or "/docs/improvements/" in path:
                fail(f"actual improvement data must stay out of the {label} inventory: {path}")
    for shipped in ("template/docs/improvements", "template/.project-agent-workflow/docs/improvements"):
        if (ROOT / shipped).exists():
            fail(f"actual improvement data must not ship in the Copier template: {shipped}")
    if "collect-template-feedback.py" not in read("scripts/collect-template-feedback.py"):
        fail("root collection wrapper must delegate to the template implementation")
    # The collector reuses the checked record validator that ships beside it,
    # so both layouts apply one record shape and one evidence policy.
    command = read("template/.project-agent-workflow/scripts/collect-template-feedback.py")
    if 'Path(__file__).resolve().parent / "template-feedback.py"' not in command:
        fail("the collection command must reuse the shipped improvement record validator")
    for index_path, prefix in (
        ("docs/agent/spec-index.yaml", ""),
        ("template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja", ".project-agent-workflow/"),
    ):
        route = spec_index_route(index_path, "template_requirements")
        if route.get("required") != [f"{prefix}docs/agent/SPEC_TEMPLATE_REQUIREMENTS.md"]:
            fail(f"{index_path} must route template requirements to its own specification")
    if 'python3 "$root/tests/test-template-feedback-collection.py"' not in read("scripts/lint-project-workflow.sh"):
        fail("required lint does not register template requirement tests")

def require_development_direction_alignment() -> None:
    """Keep direction policy, command, routing, and data ownership aligned."""

    root_spec = "docs/agent/SPEC_DEVELOPMENT_DIRECTION.md"
    template_spec = "template/.project-agent-workflow/docs/agent/SPEC_DEVELOPMENT_DIRECTION.md"
    if read(root_spec) != normalized_template_core(template_spec):
        fail(f"development direction root/template specifications differ: {root_spec} != {template_spec}")
    for path in (
        "scripts/development-direction.py",
        "template/.project-agent-workflow/scripts/development-direction.py",
        root_spec,
        template_spec,
        "tests/test-development-direction.py",
        "tests/test-template-feedback-pipeline.py",
    ):
        if path not in SOURCE_REQUIRED:
            fail(f"development direction source is not inventoried: {path}")
    for path in (
        ".project-agent-workflow/scripts/development-direction.py",
        ".project-agent-workflow/docs/agent/SPEC_DEVELOPMENT_DIRECTION.md",
    ):
        if path not in GENERATED_REQUIRED:
            fail(f"development direction output is not inventoried: {path}")
    # Owner decisions and a rendered direction are project-owned runtime
    # records. Shipping one would hand every generated project a decision its
    # owner never made.
    for inventory, label in ((SOURCE_REQUIRED, "source"), (GENERATED_REQUIRED, "generated")):
        for path in inventory:
            if "docs/improvements/decisions" in path or path.endswith("docs/development-direction.md"):
                fail(f"actual decision records must stay out of the {label} inventory: {path}")
    for shipped in (
        "template/docs/improvements",
        "template/.project-agent-workflow/docs/improvements",
        "template/docs/development-direction.md",
        "template/.project-agent-workflow/docs/development-direction.md",
    ):
        if (ROOT / shipped).exists():
            fail(f"actual decision or improvement data must not ship in the Copier template: {shipped}")
    wrapper = read("scripts/development-direction.py")
    if (
        '"template"' not in wrapper
        or '".project-agent-workflow"' not in wrapper
        or "spec.loader.exec_module(module)" not in wrapper
        or "module.main()" not in wrapper
    ):
        fail("root direction wrapper must delegate to the template implementation")
    # The direction command reuses the checked collection command, so one
    # candidate shape and one storage layout govern both layouts.
    command = read("template/.project-agent-workflow/scripts/development-direction.py")
    if 'Path(__file__).resolve().parent / "collect-template-feedback.py"' not in command:
        fail("the direction command must reuse the shipped improvement collection command")
    if "require_task_binding" not in command:
        fail("the direction command must guard its repository effects")
    for index_path, prefix in (
        ("docs/agent/spec-index.yaml", ""),
        ("template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja", ".project-agent-workflow/"),
    ):
        route = spec_index_route(index_path, "development_direction")
        if route.get("required") != [f"{prefix}docs/agent/SPEC_DEVELOPMENT_DIRECTION.md"]:
            fail(f"{index_path} must route the development direction to its own specification")
    lint = read("scripts/lint-project-workflow.sh")
    for suite in ("tests/test-development-direction.py", "tests/test-template-feedback-pipeline.py"):
        if f'python3 "$root/{suite}"' not in lint:
            fail(f"required lint does not register {suite}")
    # The round-trip witness asserts nothing when Copier is missing, so required
    # lint has to demand it rather than accept a silent skip.
    if 'REQUIRE_COPIER=1 python3 "$root/tests/test-template-feedback-pipeline.py"' not in lint:
        fail("required lint must demand a real Copier round trip")

def load_root_policy_module():
    spec = importlib.util.spec_from_file_location(
        "decision_reuse_root_policy", ROOT / "scripts/check-root-agent-policy.py"
    )
    if spec is None or spec.loader is None:
        fail("could not load the root agent policy module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require_decision_reuse_alignment() -> None:
    pairs = (
        (
            ".codex/skills/decision-audit/SKILL.md",
            "template/.project-agent-workflow/skills/decision-audit/SKILL.md",
        ),
        (
            ".codex/skills/decision-audit/references/implementation-preflight.md",
            "template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md",
        ),
        (
            ".codex/skills/implementation-guidelines/SKILL.md",
            "template/.project-agent-workflow/skills/implementation-guidelines/SKILL.md",
        ),
    )
    for root_path, template_path in pairs:
        if read(root_path) != normalized_template_core(template_path):
            fail(f"decision-reuse root/template files differ: {root_path} != {template_path}")

    # The generated skills must carry the routed instruction itself, as whole
    # lines, so a negated or reworded route cannot pass on path presence alone.
    policy = load_root_policy_module()
    for root_skill in sorted(policy.DECISION_REUSE_SKILL_INSTRUCTIONS):
        generated_skill = "template/" + root_skill.replace(
            ".codex/skills/", ".project-agent-workflow/skills/", 1
        )
        generated_text = read(generated_skill)
        for defect in policy.markdown_prose_defects(generated_text):
            fail(
                f"{generated_skill} must stay plain Markdown prose to carry a routed "
                f"instruction: {defect}"
            )
        lines = policy.markdown_prose_lines(generated_text)
        for expected in policy.decision_reuse_instruction_lines(
            root_skill, policy.DECISION_REUSE_GENERATED_REFERENCE
        ):
            if expected not in lines:
                fail(
                    f"{generated_skill} does not carry the routed preflight instruction: "
                    f"{expected}"
                )

    for root_path, instructions in policy.ASSUMPTION_GUIDANCE_LINES.items():
        if root_path.startswith("tests/"):
            continue
        template_path = "template/.project-agent-workflow/" + root_path.removeprefix(".codex/")
        normalized = normalized_template_core(template_path)
        for instruction in instructions:
            if instruction not in normalized.splitlines():
                fail(f"{template_path} missing assumption-check instruction: {instruction}")
    section = "### Evidence For Implementation Assumptions\n"
    root_policy = read("docs/agent/SPEC_DECISION_AUDIT.md")
    generated_policy = normalized_template_core(
        "template/.project-agent-workflow/docs/agent/SPEC_DECISION_AUDIT.md"
    )
    for text in (root_policy, generated_policy):
        if text.count(section) != 1:
            fail("decision-audit policy must declare one implementation-assumption section")
    if root_policy.split(section)[1].split("\n## ", 1)[0] != generated_policy.split(section)[1].split("\n## ", 1)[0]:
        fail("decision-audit implementation-assumption sections differ")

    reference = ".codex/skills/decision-audit/references/implementation-preflight.md"
    text = read(reference)
    for marker in (
        "Project policy is normative.",
        "This reference adds no authority",
        "no independent diagnosis",
        "no independent repair",
        "no numbered\ninvestigation plan",
        "no parallel execution",
        "no external write",
    ):
        if marker not in text:
            fail(f"{reference} missing normative-policy marker: {marker!r}")

    # A shared reference must not quietly become a new mechanism.
    for relative in (
        reference,
        ".codex/skills/decision-audit/SKILL.md",
        ".codex/skills/implementation-guidelines/SKILL.md",
    ):
        body = read(relative).lower()
        for forbidden in (
            "new skill",
            "state file",
            "ledger schema",
            "evaluation service",
            "investigation plan number",
            "in parallel",
        ):
            if forbidden in body:
                fail(f"{relative} introduces disallowed authority: {forbidden}")

    # A skill that a generated project would never run stays root-only, but it
    # stays named here so that placement is a decision rather than an omission.
    # Every other root skill still needs its generated counterpart, because
    # parity is what keeps a reusable skill from quietly becoming root-only.
    root_only_skills = {"release-project"}
    root_skills = {
        entry.name for entry in (ROOT / ".codex/skills").iterdir() if entry.is_dir()
    }
    template_skills = {
        entry.name
        for entry in (ROOT / "template/.project-agent-workflow/skills").iterdir()
        if entry.is_dir()
    }
    missing_root_only = sorted(root_only_skills - root_skills)
    if missing_root_only:
        fail(f"root-only skill inventory names a missing skill: {missing_root_only}")
    stale_root_only = sorted(root_only_skills & template_skills)
    if stale_root_only:
        fail(f"root-only skill also has a generated counterpart: {stale_root_only}")
    if root_skills - root_only_skills != template_skills:
        fail(
            "root and generated managed skill inventories differ: "
            f"{sorted((root_skills - root_only_skills) ^ template_skills)}"
        )

    for relative, ceiling in (
        (".codex/skills/decision-audit/SKILL.md", 2048),
        (".codex/skills/implementation-guidelines/SKILL.md", 2560),
    ):
        size = len(read(relative).encode("utf-8"))
        if size > ceiling:
            fail(f"{relative} is no longer concise: {size} bytes exceeds {ceiling}")


def require_user_communication_alignment() -> None:
    pairs = (
        ("docs/agent/SPEC_USER_COMMUNICATION.md", "template/.project-agent-workflow/docs/agent/SPEC_USER_COMMUNICATION.md"),
        (".codex/skills/write-for-reader/SKILL.md", "template/.project-agent-workflow/skills/write-for-reader/SKILL.md"),
        (
            ".codex/skills/write-for-reader/agents/openai.yaml",
            "template/.project-agent-workflow/skills/write-for-reader/agents/openai.yaml",
        ),
        (".codex/hooks/stop_review_gate.py", "template/.codex/hooks/stop_review_gate.py"),
        (
            ".project-agent-workflow/hooks/stop_review_gate.py",
            "template/.project-agent-workflow/hooks/stop_review_gate.py",
        ),
    )
    for root_path, template_path in pairs:
        template_text = read(template_path)
        if "/.project-agent-workflow/" in template_path and not root_path.startswith(".project-agent-workflow/"):
            template_text = normalized_template_core(template_path)
        if read(root_path) != template_text:
            fail(f"user-communication root/template files differ: {root_path} != {template_path}")


def require_git_retirement_alignment() -> None:
    root_cli = ROOT / "scripts/retire-merged-worktrees.py"
    template_cli = ROOT / "template/.project-agent-workflow/scripts/retire-merged-worktrees.py"
    if root_cli.read_bytes() != template_cli.read_bytes():
        fail("root and generated Git-retirement CLIs differ")
    if (root_cli.stat().st_mode & 0o777) != (template_cli.stat().st_mode & 0o777):
        fail("root and generated Git-retirement CLI modes differ")

    root_records_cli = ROOT / "scripts/retire-stale-worktree-records.py"
    template_records_cli = ROOT / "template/.project-agent-workflow/scripts/retire-stale-worktree-records.py"
    if root_records_cli.read_bytes() != template_records_cli.read_bytes():
        fail("root and generated stale-record retirement CLIs differ")
    if (root_records_cli.stat().st_mode & 0o777) != (template_records_cli.stat().st_mode & 0o777):
        fail("root and generated stale-record retirement CLI modes differ")

    root_spec = read("docs/agent/SPEC_GIT_RETIREMENT.md")
    template_spec = read("template/.project-agent-workflow/docs/agent/SPEC_GIT_RETIREMENT.md")
    expected_template_spec = root_spec.replace(
        "`scripts/retire-merged-worktrees.py",
        "`.project-agent-workflow/scripts/retire-merged-worktrees.py",
    ).replace(
        "`scripts/manage-plan-worktrees.py",
        "`.project-agent-workflow/scripts/manage-plan-worktrees.py",
    ).replace(
        "`scripts/retire-stale-worktree-records.py",
        "`.project-agent-workflow/scripts/retire-stale-worktree-records.py",
    )
    if template_spec != expected_template_spec:
        fail("root and generated Git-retirement specifications differ beyond command paths")

    root_config = read("docs/agent/git-retirement.yaml")
    if root_config != (
        "version: 1\n"
        "enabled: true\n"
        "merge_target_refs:\n"
        "  - refs/heads/dev\n"
        "protected_local_branch_refs:\n"
        "  - refs/heads/main\n"
        "  - refs/heads/dev\n"
    ):
        fail("root Git-retirement configuration is not the explicit enabled profile")
    generated_config = read("template/docs/agent/git-retirement.yaml.jinja")
    if generated_config != (
        "version: 1\n"
        "enabled: false\n"
        "merge_target_refs: []\n"
        "protected_local_branch_refs: []\n"
    ):
        fail("generated Git-retirement configuration is not safe-disabled")

    ownership = read("template/.project-agent-workflow/ownership.yaml")
    if "  - .project-agent-workflow/**" not in ownership:
        fail("Copier ownership does not cover the generated Git-retirement specification and CLI")
    if "seeded_project_owned:\n" not in ownership or "  - docs/agent/**" not in ownership:
        fail("Copier ownership does not preserve generated-project Git-retirement configuration")


def require_parent_worktree_alignment() -> None:
    # The task-worktree security boundary, including the schema-2 session
    # binding and file-edit target rules, must read identically in both
    # copies. Only the sections that name repository-relative commands are
    # rewritten elsewhere in this file, so this one compares verbatim.
    root_boundary = plan_workflow_section(
        read("docs/agent/SPEC_SECURITY.md"),
        "Task Worktree Boundary",
        "root security specification",
    )
    template_boundary = plan_workflow_section(
        read("template/.project-agent-workflow/docs/agent/SPEC_SECURITY.md"),
        "Task Worktree Boundary",
        "generated security specification",
    )
    if root_boundary != template_boundary:
        fail("root and generated task-worktree security boundaries differ")
    root_group = ROOT / "scripts/parallel-plan-state.py"
    template_group = ROOT / "template/.project-agent-workflow/scripts/parallel-plan-state.py"
    if root_group.read_bytes() != template_group.read_bytes():
        fail("root and generated parallel-session authority differ")
    if (root_group.stat().st_mode & 0o777) != (template_group.stat().st_mode & 0o777):
        fail("root and generated parallel-session authority modes differ")
    root_cli = ROOT / "scripts/manage-plan-worktrees.py"
    template_cli = ROOT / "template/.project-agent-workflow/scripts/manage-plan-worktrees.py"
    if root_cli.read_bytes() != template_cli.read_bytes():
        fail("root and generated parent-worktree CLIs differ")
    if (root_cli.stat().st_mode & 0o777) != (template_cli.stat().st_mode & 0o777):
        fail("root and generated parent-worktree CLI modes differ")
    if root_cli.stat().st_mode & 0o111 == 0:
        fail("parent-worktree CLIs must be executable")
    root_guard = ROOT / "scripts/project_workflow/worktree_guard.py"
    template_guard = ROOT / "template/.project-agent-workflow/scripts/worktree_guard.py"
    if root_guard.read_bytes() != template_guard.read_bytes():
        fail("root and generated task-worktree guards differ")
    if (root_guard.stat().st_mode & 0o777) != (template_guard.stat().st_mode & 0o777):
        fail("root and generated task-worktree guard modes differ")
    for marker in (
        "interrupted create journal",
        '"requested branch already exists"',
        "def prepare",
        "select exactly one of a committed active plan or --direct-task",
    ):
        if marker not in read("scripts/manage-plan-worktrees.py"):
            fail(f"parent-worktree CLI missing safety marker: {marker}")
    guard_text = read("scripts/project_workflow/worktree_guard.py")
    for marker in (
        '"common_git_dir_device"',
        '"common_git_dir_inode"',
        '"lease_expires_at"',
        "def assert_task_worktree",
        "def find_binding",
        "def account_home",
        "must not run in the pre-existing checkout",
        "task worktree owner lease expired",
        "must not imitate a numbered plan identity",
        "def enforcement_scope",
        "def require_task_worktree",
    ):
        if marker not in guard_text:
            fail(f"task-worktree guard missing safety marker: {marker}")
    require_worktree_gate_alignment()
    if "Path.home()" in guard_text or 'environ["HOME"]' in guard_text or 'environ.get("HOME"' in guard_text:
        fail("task-worktree guard must not read a caller-controlled HOME")
    if "pwd.getpwuid(os.getuid()).pw_dir" not in guard_text:
        fail("task-worktree guard must resolve the operating-system account home")
    root_guidance = read("references/orchestration.md")
    generated_guidance = read(
        "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
    )
    for marker in (
        "manage-plan-worktrees.py create",
        "manage-plan-worktrees.py inspect",
        "manage-plan-worktrees.py resume",
        "manage-plan-worktrees.py prepare",
        "manage-plan-worktrees.py publish",
        "manage-plan-worktrees.py retire",
        "--direct-task",
        "does not sandbox an unrestricted parent process",
        "does not isolate host ports",
        "remove worktrees or branches",
    ):
        if marker not in root_guidance or marker not in generated_guidance:
            fail(f"parent-worktree guidance missing marker: {marker}")


def require_worktree_gate_alignment() -> None:
    """Keep every supported gate surface aligned and still wired to the guard."""

    for label, root_path, template_path in (
        (
            "pre-commit hook",
            ".githooks/pre-commit",
            "template/.githooks/pre-commit",
        ),
        (
            "Stop adapter",
            ".project-agent-workflow/hooks/stop_review_gate.py",
            "template/.project-agent-workflow/hooks/stop_review_gate.py",
        ),
    ):
        if (ROOT / root_path).read_bytes() != (ROOT / template_path).read_bytes():
            fail(f"root and generated {label} differ")

    pre_commit = read(".githooks/pre-commit")
    for marker in ("worktree_guard.py", "require --action", "--no-verify"):
        if marker not in pre_commit:
            fail(f"pre-commit hook missing task-worktree marker: {marker}")

    stop_gate = read(".project-agent-workflow/hooks/stop_review_gate.py")
    for marker in ("def unretired_task", "publish", "worktree_guard.py"):
        if marker not in stop_gate:
            fail(f"Stop adapter missing task-worktree marker: {marker}")

    # The two pre-tool copies differ only in how each locates its script
    # directory, so compare everything after that bootstrap.
    root_gate = read(".project-agent-workflow/hooks/pre_tool_hardening_gate.py")
    generated_gate = read("template/.project-agent-workflow/hooks/pre_tool_hardening_gate.py")
    anchor = "import security_rules"
    if anchor not in root_gate or anchor not in generated_gate:
        fail("pre-tool gates must share the security-rule import")
    if root_gate.split(anchor, 1)[1] != generated_gate.split(anchor, 1)[1]:
        fail("root and generated pre-tool gates differ after their bootstrap")
    for marker in ("WRITE_COMMANDS", "def worktree_refusal", "def guard_module"):
        if marker not in root_gate:
            fail(f"pre-tool gate missing task-worktree marker: {marker}")
    # Both gates read commands through one shipped interpreter, so a lifecycle
    # file name mentioned as data is classified the same way in this repository
    # and in every generated project.
    for marker in (
        "import tool_command_context",
        "tool_command_context.repository_writes",
        "tool_command_context.payload_workdir",
        "tool_command_context.effective_directory",
    ):
        if marker not in root_gate:
            fail(f"pre-tool gate missing shared command-context marker: {marker}")
    interpreter = "template/.project-agent-workflow/scripts/tool_command_context.py"
    if interpreter not in SOURCE_REQUIRED:
        fail("the shared command interpreter must ship in the Copier template")
    if ".project-agent-workflow/scripts/tool_command_context.py" not in GENERATED_REQUIRED:
        fail("the shared command interpreter must reach every generated project")


SHARED_HUMAN_REPORT_ROOT = "docs/human-report/"


def require_shared_human_report_boundary() -> None:
    """Keep published team reports project owned and outside every Copier inventory."""
    for source in sorted(template_source_files()):
        if source.removeprefix("template/").startswith(SHARED_HUMAN_REPORT_ROOT):
            fail(f"Copier template must not own shared human report content: {source}")
    for generated in GENERATED_REQUIRED:
        if generated.startswith(SHARED_HUMAN_REPORT_ROOT):
            fail(f"generated inventory must not own shared human report content: {generated}")

    ownership = read("template/.project-agent-workflow/ownership.yaml")
    managed, _, remainder = ownership.partition("seeded_project_owned:")
    if not remainder:
        fail("Copier ownership is missing the seeded_project_owned section")
    if SHARED_HUMAN_REPORT_ROOT in managed:
        fail("Copier ownership must not claim shared human report content as managed")

    policy = read("template/.project-agent-workflow/docs/agent/SPEC_HUMAN_REPORTING.md")
    for marker in (
        "`docs/human-report/<report-id>/report.json` is the reviewed structured source.",
        "It never stages and never commits.",
        "`publish --supersede`",
        "It never manages `docs/human-report/`",
        "Automatic commits are not implemented.",
    ):
        if marker not in policy:
            fail(f"generated human reporting policy missing shared-report marker: {marker}")

    generator = read("template/.project-agent-workflow/scripts/human-report.py")
    for marker in (
        'SHARED_ROOT = Path("docs/human-report")',
        'commands.add_parser("publish"',
        'commands.add_parser("verify-shared"',
    ):
        if marker not in generator:
            fail(f"generated human report CLI missing shared-report marker: {marker}")


PLAN_WORKFLOW_ALIGNED_SECTIONS = (
    "Active Plan Index",
    "Plan Admission Contract",
    "Implementation Tiers",
    "Parallel Execution Groups",
    "Bounded Descope",
    "Review-Finding Budgets",
    "Successor Backlog Deferral",
    "Owner-approved development boundaries",
    "Maintaining pinned controls for an owner-approved caller audit",
)

PLAN_ADMISSION_CONSTANT_SOURCES = (
    "template/.project-agent-workflow/scripts/planlib.py",
    "template/.project-agent-workflow/scripts/plan_authoring.py",
    "scripts/project_workflow/plan_authoring.py",
    "scripts/check-root-agent-policy.py",
    "scripts/restructure-plan.py",
)

ACTIVE_INDEX_GRAMMAR_SOURCES = (
    "template/.project-agent-workflow/scripts/planlib.py",
    "template/.project-agent-workflow/scripts/plan_authoring.py",
    "scripts/project_workflow/plan_authoring.py",
    "template/.project-agent-workflow/scripts/restructure-plan.py",
    "scripts/check-root-agent-policy.py",
    "scripts/restructure-plan.py",
    "scripts/complete-plan.sh",
    "scripts/finalize-active-plan.sh",
    "scripts/check-agent-completion.sh",
    "template/.project-agent-workflow/scripts/check-agent-completion.sh",
    "scripts/validate-changes.py",
    "template/.project-agent-workflow/scripts/validate-changes.py",
)
ACTIVE_INDEX_GRAMMAR_RE = re.compile(
    r"^# --- active plan index grammar: keep byte-identical across enforcing commands ---\n"
    r".*?^# --- end active plan index grammar ---\n",
    re.MULTILINE | re.DOTALL,
)


def require_active_index_grammar_alignment() -> None:
    """Every enforcing command must read and write one active-index grammar."""

    blocks: set[str] = set()
    for source in ACTIVE_INDEX_GRAMMAR_SOURCES:
        found = ACTIVE_INDEX_GRAMMAR_RE.findall(read(source))
        if not found:
            fail(f"{source} must embed the shared active plan index grammar")
        blocks.update(found)
    if len(blocks) != 1:
        fail("active plan index grammar differs across the enforcing commands")
    grammar = blocks.pop()
    for marker in (
        'ACTIVE_INDEX_EMPTY_BODY = "No active development items."',
        'ACTIVE_INDEX_HEADER = "id\\tpath\\tstatus"',
        "class ActiveIndexError(ValueError):",
        "def parse_active_index(",
        "def render_active_index(",
    ):
        if marker not in grammar:
            fail(f"active plan index grammar missing marker: {marker}")
    lint = read("template/.project-agent-workflow/scripts/lint-plan-docs.py")
    for marker in ("planlib.parse_active_index", "planlib.ActiveIndexError"):
        if marker not in lint:
            fail(f"generated plan lint must reject a malformed active index: {marker}")
    for source in (
        "template/.project-agent-workflow/scripts/planlib.py",
        "scripts/check-root-agent-policy.py",
        "scripts/complete-plan.sh",
        "scripts/finalize-active-plan.sh",
        "scripts/check-agent-completion.sh",
        "template/.project-agent-workflow/scripts/check-agent-completion.sh",
        "scripts/validate-changes.py",
        "template/.project-agent-workflow/scripts/validate-changes.py",
    ):
        if "parse_active_index(" not in read(source).replace(grammar, ""):
            fail(f"{source} must parse the active index through the shared grammar")


def plan_workflow_section(text: str, heading: str, source: str) -> str:
    headings = []
    fence: tuple[str, int] | None = None
    offset = 0
    markers = {"<!-- owner-return-conditions:start -->", "<!-- owner-return-conditions:end -->"}
    for line in text.splitlines(keepends=True):
        if fence is not None:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{" + str(fence[1]) + r",}[ \t]*\n?", line):
                fence = None
        else:
            opening = re.fullmatch(r" {0,3}(`{3,}|~{3,})([^\n]*)\n?", line)
            header = re.fullmatch(r"( {0,3})(#{1,6})(?:[ \t]+([^\n]*))?\n?", line)
            if opening is not None:
                marker, information = opening.groups()
                if marker[0] == "`" and "`" in information:
                    fail(f"{source} has ambiguous fence syntax")
                fence = marker[0], len(marker)
            elif ("<!--" in line or re.match(r" {0,3}<[A-Za-z/!?]", line)) and line.strip() not in markers:
                fail(f"{source} has an opaque HTML context")
            elif re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*\n?", line):
                fail(f"{source} has ambiguous Setext syntax")
            elif header is not None:
                if header.group(1):
                    fail(f"{source} policy headings must be top-level")
                title = re.sub(r"[ \t]+#+$", "", (header.group(3) or "").rstrip(" \t")).strip(" \t")
                headings.append((len(header.group(2)), title, offset, offset + len(line.rstrip("\n"))))
        offset += len(line)
    if fence is not None:
        fail(f"{source} has an unfinished fence")
    matches = [entry for entry in headings if entry[1] == heading]
    if len(matches) != 1 or matches[0][0] not in {2, 3}:
        fail(f"{source} must contain exactly one {heading} section")
    level, _title, _start, body_start = matches[0]
    body_start += text[body_start:body_start + 1] == "\n"
    body_end = next(
        (start for depth, _name, start, _end in headings if start >= body_start and depth <= level),
        len(text),
    )
    return text[body_start:body_end]


def require_plan_workflow_alignment() -> None:
    root_spec = read("docs/agent/SPEC_PLAN_WORKFLOW.md")
    template_spec = read("template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md")
    for heading in PLAN_WORKFLOW_ALIGNED_SECTIONS:
        root_section = plan_workflow_section(root_spec, heading, "root plan-workflow specification")
        template_section = plan_workflow_section(
            template_spec, heading, "generated plan-workflow specification"
        )
        expected = root_section.replace(
            "`scripts/", "`.project-agent-workflow/scripts/"
        )
        expected = re.sub(r"`docs/agent/(?!delegation-policy\.json`)", "`.project-agent-workflow/docs/agent/", expected)
        if template_section != expected:
            fail(f"root and generated {heading} policy differ beyond command paths")


def plan_admission_constants(text: str, source: str) -> str:
    matches = re.findall(
        r"^PLAN_PURPOSE_VALUES = \{.*?^ADMISSION_LIFECYCLE_PREFIXES = \(.*?^\)\n",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if len(matches) != 1:
        fail(f"{source} must define exactly one plan admission constant block")
    return matches[0]


def require_plan_admission_alignment() -> None:
    blocks = {
        source: plan_admission_constants(read(source), source)
        for source in PLAN_ADMISSION_CONSTANT_SOURCES
    }
    if len(set(blocks.values())) != 1:
        fail("plan admission constants differ across the enforcing commands")
    reference = read(PLAN_ADMISSION_CONSTANT_SOURCES[0])
    for marker in (
        '"plan_purpose"',
        '"feasibility_evidence"',
        '"completion_conditions"',
        '"completion_witness_map"',
        "def validate_admission_record",
        "def product_changing_write_scope",
    ):
        if marker not in reference:
            fail(f"generated plan library missing admission marker: {marker}")
    root_policy = read("scripts/check-root-agent-policy.py")
    for marker in (
        "ROOT_ADMISSION_BOUNDARY_PLAN_ID = 264",
        "def check_plan_admission",
        "def check_plan_admission_boundary",
    ):
        if marker not in root_policy:
            fail(f"root plan policy missing admission marker: {marker}")
    lint = read("template/.project-agent-workflow/scripts/lint-plan-docs.py")
    for marker in ("--check-admission", "--render-admission"):
        if marker not in lint:
            fail(f"generated plan lint missing admission option: {marker}")
    for source in (
        "template/.project-agent-workflow/scripts/create-plan.sh",
        "template/.project-agent-workflow/scripts/promote-plan.sh",
    ):
        if "--check-admission" not in read(source):
            fail(f"{source} must enforce the plan admission contract")
    restructure = read("scripts/restructure-plan.py")
    for marker in (
        "OWNER_CONTINUATION_SCHEMA_VERSIONS = {4}",
        "OWNER_CONTINUATION_AUTHORIZATION_MAX_BYTES = 400",
        "def validate_owner_continuation_authorization",
        "def validate_created_plan_admission",
        "RECONSTRUCTION_SCHEMA_VERSIONS = {1, 3, 4}",
    ):
        if marker not in restructure:
            fail(f"plan restructuring missing schema-4 admission marker: {marker}")
    for source in (
        "scripts/plan-execution-state.py",
        "scripts/run-sandboxed-plan-worker.py",
    ):
        if "INDEPENDENT_REVIEW_LIMIT = 2" not in read(source):
            fail(f"{source} must fix the run-wide independent review limit at two")
    ledger = read("scripts/plan-execution-state.py")
    for marker in (
        "MAX_CORRECTIONS = INDEPENDENT_REVIEW_LIMIT - 1",
        "MAX_PARENT_REMEDIATIONS = INDEPENDENT_REVIEW_LIMIT - 1",
        "IMPLEMENTATION_FINDING_BUDGET = INDEPENDENT_REVIEW_LIMIT",
        "BOUNDARY_FINDING_BUDGET = INDEPENDENT_REVIEW_LIMIT - 1",
    ):
        if marker not in ledger:
            fail(f"plan execution ledger must derive its budget from the review limit: {marker}")
    if "MAX_CORRECTION_ROUNDS = INDEPENDENT_REVIEW_LIMIT - 1" not in read(
        "scripts/run-sandboxed-plan-worker.py"
    ):
        fail("sandboxed plan worker must derive its correction budget from the review limit")
    # These finite constants verify historical schemas, not prospective ceilings.
    prospective = read("template/.project-agent-workflow/scripts/plan-execution-state.py")
    if ledger != prospective:
        fail("execution controller root/template scripts differ")
    for marker in ("NECESSITY_SCHEMA_VERSION = 8", "def necessity_dispatch", "def necessity_read_state",
                   "def necessity_current_work", "def necessity_require_completion"):
        if marker not in ledger:
            fail(f"prospective execution controller missing marker: {marker}")
    seed_path = "template/docs/agent/delegation-policy.json.jinja"
    if seed_path not in SOURCE_REQUIRED or "docs/agent/delegation-policy.json" not in GENERATED_REQUIRED:
        fail("project-owned execution policy seed must be inventoried")
    seed = json.loads(read(seed_path))
    actual = json.loads(read("docs/agent/delegation-policy.json"))
    for key in ("schema_version", "policy_version", "repeat_policy", "execution_mode", "safety"):
        if seed[key] != actual[key]:
            fail(f"root/generated execution policy semantics differ: {key}")
    if (seed["owner_instruction"] is not None or seed["owner_source"] is not None
            or seed["controller_adoption_commit"] is not None or seed["historical_references"] != []):
        fail("generated execution policy must carry no foreign owner authorization or history")
    for relative in (
        ".codex/skills/sequential-plan-orchestrator/SKILL.md",
        "template/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md",
    ):
        skill = read(relative).lower()
        for marker in (
            "at most two independent review events",
            "one bounded rereview",
            "after one rejected correction",
        ):
            if marker not in skill:
                fail(f"{relative} missing review-limit marker: {marker}")


def require_plan_authoring_library_alignment() -> None:
    root_authoring = ROOT / "scripts/project_workflow/plan_authoring.py"
    template_authoring = ROOT / "template/.project-agent-workflow/scripts/plan_authoring.py"
    if root_authoring.read_bytes() != template_authoring.read_bytes():
        fail("plan authoring root/template libraries differ")
    if (root_authoring.stat().st_mode & 0o777) != (template_authoring.stat().st_mode & 0o777):
        fail("plan authoring root/template library modes differ")


def require_plan_authoring_entrypoint_alignment() -> None:
    authoring_text = read("scripts/project_workflow/plan_authoring.py")
    for marker in (
        "def check_authoring_input", "def write_authoring_input",
        "def legacy_input_document", '"--expect-input-sha256"',
        '"--print-digest"', "repository-writes-performed: 0",
        "semantic-review-required:", "LEGACY_INTERFACE = \"legacy_arguments\"",
    ):
        if marker not in authoring_text:
            fail(f"plan authoring library missing marker: {marker}")
    root_plan_entry = read("scripts/create-root-plan.py")
    for marker in ("plan_authoring", "PROFILE_ROOT"):
        if marker not in root_plan_entry:
            fail(f"root plan authoring command missing marker: {marker}")
    create_plan = read("template/.project-agent-workflow/scripts/create-plan.sh")
    for marker in (
        "plan_authoring.py", "--expect-input-sha256", "--print-digest",
        "legacy-input", "--check-admission",
    ):
        if marker not in create_plan:
            fail(f"generated plan creation must route through the checked input: {marker}")


def require_plan_execution_state_alignment() -> None:
    root_execution_state = ROOT / "scripts/plan-execution-state.py"
    template_execution_state = ROOT / "template/.project-agent-workflow/scripts/plan-execution-state.py"
    if root_execution_state.read_bytes() != template_execution_state.read_bytes():
        fail("plan execution state root/template scripts differ")
    if (root_execution_state.stat().st_mode & 0o777) != (template_execution_state.stat().st_mode & 0o777):
        fail("plan execution state root/template script modes differ")
    execution_state_text = root_execution_state.read_text(encoding="utf-8")
    for marker in (
        '"diagnosis_required"', "MAX_DIAGNOSIS_ATTEMPTS",
        '"authoritative_failure"', '"failure_diagnosis"',
        "def load_authoritative_failure", "def load_diagnosis_evidence",
        '"diagnosis_read"', '"repair_plan"',
        "def initialize_reviewer_registry", "def admit_reviewer_session",
        '"registry-init"', '"--reviewer-registry"',
        '"reviewer_registry"', '"event_chain_digest"',
        '"execution_genesis_digest"', '"predecessor_checkpoint_bound"',
        '"migrate-checkpoint"', '"session_checkpoint_migrated"',
        "MAX_MIGRATION_COMPATIBILITY_EVENTS", "reserved event capacity",
    ):
        if marker not in execution_state_text:
            fail(f"plan execution state missing confirmed-diagnosis marker: {marker}")


def require_sandboxed_plan_worker_alignment() -> None:
    root_runner = read("scripts/run-sandboxed-plan-worker.py")
    template_runner = read("template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py")
    if root_runner != template_runner:
        fail("sandboxed plan worker root/template scripts differ")
    root_mode = os.stat(ROOT / "scripts/run-sandboxed-plan-worker.py").st_mode & 0o777
    template_mode = os.stat(ROOT / "template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py").st_mode & 0o777
    if root_mode != template_mode:
        fail("sandboxed plan worker root/template script modes differ")
    if root_mode & 0o111 == 0:
        fail("sandboxed plan worker scripts must be executable")
    root_restructure = ROOT / "scripts/restructure-plan.py"
    template_restructure = ROOT / "template/.project-agent-workflow/scripts/restructure-plan.py"
    if root_restructure.read_bytes() != template_restructure.read_bytes():
        fail("plan restructuring root/template scripts differ")
    if (root_restructure.stat().st_mode & 0o777) != (template_restructure.stat().st_mode & 0o777):
        fail("plan restructuring root/template script modes differ")
    require_plan_authoring_library_alignment()
    root_scope = ROOT / "scripts/project_workflow/plan_scope_candidates.py"
    template_scope = ROOT / "template/.project-agent-workflow/scripts/plan_scope_candidates.py"
    if root_scope.read_bytes() != template_scope.read_bytes():
        fail("plan scope candidate root/template helpers differ")
    if (root_scope.stat().st_mode & 0o777) != (template_scope.stat().st_mode & 0o777):
        fail("plan scope candidate root/template helper modes differ")
    root_repair = ROOT / "scripts/project_workflow/repair_validation.py"
    template_repair = ROOT / "template/.project-agent-workflow/scripts/repair_validation.py"
    if root_repair.read_bytes() != template_repair.read_bytes():
        fail("repair validation root/template libraries differ")
    if (root_repair.stat().st_mode & 0o777) != (template_repair.stat().st_mode & 0o777):
        fail("repair validation root/template library modes differ")
    require_plan_authoring_entrypoint_alignment()
    require_plan_execution_state_alignment()
    for marker in (
        'DEFAULT_CODEX_MODEL = "gpt-5.6-terra"',
        'DEFAULT_CODEX_REASONING = "medium"',
        'DEFAULT_FALLBACK_CODEX_MODEL = "gpt-5.6-luna"',
        'DEFAULT_FALLBACK_CODEX_REASONING = "max"',
        "def classify_codex_unavailability",
        'label="fallback"',
        '"attempts"',
        '"selected_attempt"',
        '"fallback_reason"',
        '"--fallback-codex-model"',
        '"--fallback-codex-reasoning-effort"',
        '"--no-model-fallback"',
        "def select_plan_writable_profile",
        "implementation_risk",
        "implementation_ambiguity",
        "WRITABLE_SOL_MODEL",
        "AVAILABILITY_STATE_MAX_BYTES",
        "def open_availability_state",
        '"--availability-state"',
        '"--orchestration-run-id"',
        '"telemetry"',
        '"skipped_known_unavailable_starts"',
        "def correct_worker",
        "def verify_candidate_manifest",
        '"correct"',
        "MAX_CORRECTION_ROUNDS",
        '"correction_lineage"',
        "def validate_candidate",
        "def open_lifecycle_state",
        '"--lifecycle-state"',
        "VALIDATION_AUTHORITY_SCOPE",
        '"authoritative_passed"',
        '"apply requires exactly one successful authoritative validation"',
        "load_plan_validation_commands",
        '"focused_validation_count"',
        '"authoritative_validation_count"',
        "def validation_failure_identity",
        '"failure": failure',
        "network_enabled=False",
        '"prepare-dependencies"',
        '"--dependency-snapshot"',
        "def verify_dependency_snapshot",
        "def source_tree_metadata_fingerprint",
        "read_only_shadows",
        "WORKER_CONTRACT_SCHEMA_VERSION",
        "def derive_worker_contract",
        "def verify_worker_contract",
        "WORKER_COMPLETION_RECEIPT_SCHEMA_VERSION",
        "def validate_worker_completion_receipt",
        "def write_attempt_completion_receipt",
        "def write_attempt_process_result",
        "worker_completion_receipt_path",
        "worker_process_result_path",
        "def derive_repository_identity",
        "worker_attempt_label",
        "require_safe_delegated_write_scope",
        "NEW_FILE_ROOT",
        "SANDBOXED_PLAN_WORKER_CONTRACT first",
    ):
        if marker not in template_runner:
            fail(f"sandboxed plan worker missing model fallback marker: {marker}")
    pairs = (
        (
            ".codex/skills/sequential-plan-orchestrator/SKILL.md",
            "template/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md",
        ),
    )
    for root_path, template_path in pairs:
        template_text = normalized_template_core(template_path)
        if read(root_path) != template_text:
            fail(f"sandboxed plan worker orchestration text differs: {root_path} != {template_path}")
    for relative in (
        "template/.project-agent-workflow/AGENTS.md.jinja",
        "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
        "template/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md",
    ):
        text = read(relative).lower()
        for marker in (
            "gpt-5.6-terra", "gpt-5.6-luna", "max", "usage limit", "rate limit",
            "primary_invariant", "exact file", "read-only", "contract",
            "gpt-5.3-codex-spark", "is retired and is never selected",
        ):
            if marker not in text:
                fail(f"{relative} missing sandboxed model fallback policy marker: {marker}")
        require_spark_named_only_as_retired(relative, text)

    planlib = read("template/.project-agent-workflow/scripts/planlib.py")
    for marker in (
        '"validation_witness_schema"',
        '"validation_witness_map"',
        "def validate_validation_witness_map",
        "def validate_legacy_witness_provenance",
        "def validate_resolved_context_files",
        "resolved-context-files",
        "authoritative_only_reason",
        "skips an available focused witness",
    ):
        if marker not in planlib:
            fail(f"generated plan parser missing validation-witness marker: {marker}")
    for relative in (
        "scripts/plan_validation_commands.py",
        "template/.project-agent-workflow/scripts/plan_validation_commands.py",
    ):
        text = read(relative)
        for marker in ("def load_planlib", "validate_validation_witness_map"):
            if marker not in text:
                fail(f"{relative} missing validation-witness check marker: {marker}")


def require_orca_coordinator_alignment() -> None:
    root_bridge = ROOT / "scripts/orca-coordinator.py"
    template_bridge = (
        ROOT / "template/.project-agent-workflow/scripts/orca-coordinator.py"
    )
    if root_bridge.read_bytes() != template_bridge.read_bytes():
        fail("Orca coordinator root/template scripts differ")
    root_mode = root_bridge.stat().st_mode & 0o777
    template_mode = template_bridge.stat().st_mode & 0o777
    if root_mode != template_mode:
        fail("Orca coordinator root/template script modes differ")
    if root_mode & 0o111 == 0:
        fail("Orca coordinator scripts must be executable")
    bridge = root_bridge.read_text(encoding="utf-8")
    for marker in (
        '"ensure-worker"',
        '"worker-entry"',
        "shlex.join(entry)",
        "verified_member(",
        "require_member_worktree(",
        '"terminal_creation_unverified"',
        "subprocess.run(command, check=False, cwd=worktree)",
    ):
        if marker not in bridge:
            fail(f"Orca coordinator bridge missing safety marker: {marker}")
    root_policy = read("references/orchestration.md")
    generated_policy = read(
        "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
    )
    root_marker = "optional `scripts/orca-coordinator.py ensure-worker` bridge"
    generated_marker = (
        "optional `.project-agent-workflow/scripts/orca-coordinator.py "
        "ensure-worker` bridge"
    )
    if root_marker not in root_policy or generated_marker not in generated_policy:
        fail("Orca coordinator policy markers are not aligned")


def run_hook_payload(script_path: str, run_id: str, payload: dict[str, Any], cwd: Path) -> dict[str, Any]:
    env = dict(os.environ)
    env["CODEX_AGENT_LOG_RUN_ID"] = run_id
    result = subprocess.run(
        [sys.executable, str(ROOT / script_path), "--event", str(payload.get("hook_event_name", "UserPromptSubmit"))],
        input=json.dumps(payload),
        cwd=cwd,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    if result.returncode != 0:
        fail(f"hook logger execution failed for {script_path}: {result.stderr}")
    event_path = cwd / ".agent-logs" / run_id / "raw" / "events.jsonl"
    if not event_path.is_file():
        fail(f"hook log file missing for {script_path}: {event_path}")
    lines = [line for line in event_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        fail(f"hook log file empty for {script_path}: {event_path}")
    try:
        return json.loads(lines[-1])
    except Exception as exc:
        fail(f"invalid hook log JSON for {script_path}: {event_path}: {exc}")


def require_hook_logging_parity() -> None:
    payload = {
        "hook_event_name": "UserPromptSubmit",
        "session_id": "hook-parity-session",
        "tool": "Bash",
        "tool_name": "bash",
        "prompt": "secret=should-not-log",
        "tool_input": "rm -rf /",
        "response": "tool result should not log",
        "output": "tool output should not log",
        "api_key": "sk-abcdefghijklmnopqrstuvwxyz",
    }
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(
            ["git", "init", "-q"],
            cwd=repo,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        root_record = run_hook_payload(".project-agent-workflow/hooks/agent_log_event.py", "root-parity", payload, repo)
        template_record = run_hook_payload("template/.project-agent-workflow/hooks/agent_log_event.py", "template-parity", payload, repo)
    if root_record.get("event") != template_record.get("event"):
        fail("root/template hook event field diverged")
    if root_record.get("payload", {}).get("session_id") != payload["session_id"]:
        fail("root hook payload stopped logging session_id")
    if template_record.get("payload", {}).get("session_id") != payload["session_id"]:
        fail("template hook payload stopped logging session_id")
    for field in ("prompt", "tool_input", "response", "output", "api_key"):
        if field in root_record.get("payload", {}):
            fail(f"root hook payload leaked disallowed field: {field}")
        if field in template_record.get("payload", {}):
            fail(f"template hook payload leaked disallowed field: {field}")

    if root_record.get("payload", {}) != template_record.get("payload", {}):
        fail("root/template hook payload structure diverged")


def require_root_pre_tool_hardening() -> None:
    hooks = json.loads(read(".codex/hooks.json"))
    entries = hooks.get("hooks", {}).get("PreToolUse", [{}])[0].get("hooks", [])
    commands = [entry.get("command", "") for entry in entries]
    if len(commands) != 2:
        fail("root PreToolUse must contain the event logger and hardening gate")
    if "agent_log_event.py" not in commands[0]:
        fail("root PreToolUse must run event logging before the hardening gate")
    if ".project-agent-workflow/hooks/pre_tool_hardening_gate.py" not in commands[1]:
        fail("root PreToolUse must run the hardening gate")


def parse_fixture(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            fail(f"fixture line is not key/value: {path}: {raw_line}")
        key, value = line.split(":", 1)
        key = key.strip()
        if key in data:
            fail(f"fixture contains duplicate answer: {path}: {key}")
        data[key] = value.strip().strip("\"'")
    return data


def parse_pairwise_fixture(path: Path) -> list[dict[str, str]]:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
    if not lines:
        fail(f"pairwise fixture is empty: {path}")
    header = lines[0].split("\t")
    expected_header = ["case", *EXPECTED_CHOICE_VALUES]
    if header != expected_header:
        fail(f"pairwise fixture header mismatch: expected={expected_header}, actual={header}")
    rows: list[dict[str, str]] = []
    seen_cases: set[str] = set()
    for raw_line in lines[1:]:
        values = raw_line.split("\t")
        if len(values) != len(header):
            fail(f"pairwise fixture column mismatch: {path}: {raw_line}")
        row = dict(zip(header, values, strict=True))
        case = row.pop("case")
        if not case or case in seen_cases:
            fail(f"pairwise fixture case must be non-empty and unique: {case!r}")
        seen_cases.add(case)
        rows.append(row)
    return rows


def require_valid_answers(answers: dict[str, str], source: str, *, complete: bool) -> None:
    if complete:
        missing = QUESTIONS - set(answers)
        unknown = set(answers) - QUESTIONS
        if missing or unknown:
            fail(f"{source} answer keys mismatch: missing={sorted(missing)}, unknown={sorted(unknown)}")
    for question, expected_values in EXPECTED_CHOICE_VALUES.items():
        value = answers.get(question)
        if value is not None and value not in expected_values:
            fail(f"{source} has invalid answer: {question}={value!r}")


def require_pairwise_coverage(answer_sets: list[dict[str, str]]) -> None:
    questions = list(EXPECTED_CHOICE_VALUES)
    missing: list[str] = []
    for first, second in combinations(questions, 2):
        observed = {(answers[first], answers[second]) for answers in answer_sets}
        expected = set(product(EXPECTED_CHOICE_VALUES[first], EXPECTED_CHOICE_VALUES[second]))
        for first_value, second_value in sorted(expected - observed):
            missing.append(f"{first}={first_value}, {second}={second_value}")
    if missing:
        fail(f"Copier fixture matrix is not pairwise complete: {missing}")


def expected_generated_paths(answers: dict[str, str]) -> list[str]:
    require_valid_answers(answers, "generated inventory input", complete=True)
    generated: set[str] = set()
    for source in template_source_files():
        relative = source.removeprefix("template/")
        if relative == "[[ _copier_conf.answers_file ]].jinja":
            output = ".copier-answers.yml"
        elif relative.endswith(".jinja"):
            output = relative.removesuffix(".jinja")
        else:
            output = relative
        condition = CONDITIONAL_GENERATED.get(output)
        if condition is not None:
            question, included_values = condition
            if answers[question] not in included_values:
                continue
        generated.add(output)
    return sorted(generated)


def copier_question_blocks(text: str) -> dict[str, list[str]]:
    blocks: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        if line and not line.startswith(" ") and ":" in line:
            current = line.split(":", 1)[0]
            blocks[current] = []
            continue
        if current:
            blocks[current].append(line)
    return blocks


def require_japanese_prompts(copier_yml: str) -> None:
    blocks = copier_question_blocks(copier_yml)
    for question in QUESTIONS:
        body = blocks.get(question)
        if body is None:
            fail(f"copier.yml missing question: {question}")
        help_lines = [line for line in body if line.startswith("  help:")]
        if not help_lines:
            fail(f"copier.yml question missing help text: {question}")
        if not JAPANESE_RE.search(help_lines[0]):
            fail(f"copier.yml question help must be Japanese: {question}")

    for question, expected_values in EXPECTED_CHOICE_VALUES.items():
        body = blocks[question]
        values: set[str] = set()
        in_choices = False
        for line in body:
            if line == "  choices:":
                in_choices = True
                continue
            if in_choices and line.startswith("    ") and ":" in line:
                label, value = line.strip().split(":", 1)
                if not JAPANESE_RE.search(label):
                    fail(f"copier.yml choice label must be Japanese: {question}: {label}")
                values.add(value.strip().strip("\"'"))
                continue
            if in_choices and line and not line.startswith("    "):
                break
        if values != expected_values:
            fail(f"copier.yml choice values changed for {question}: {sorted(values)}")

    for question, expected_default in EXPECTED_DEFAULT_VALUES.items():
        if f'  default: "{expected_default}"' not in blocks[question]:
            fail(f"copier.yml default changed for {question}: expected {expected_default}")


def require_update_boundaries(copier_yml: str) -> None:
    root_owned = (
        "/AGENTS.md",
        "/README.md",
        "/.gitignore",
        "/.codex/config.toml",
        "/.codex/hooks.json",
        "/.codex/agents/*.toml",
        "/docs/agent/**",
        "/docs/plan/**",
    )
    for pattern in root_owned:
        if f'  - "{pattern}"' not in copier_yml:
            fail(f"copier.yml must root-anchor project-owned path: {pattern}")

    migration_markers = (
        "_migrations:",
        "version: v1.0.0",
        "scripts/migrate-to-namespaced-layout.py",
        "version: v1.1.1",
        "scripts/update_hook_wiring.py",
        "version: v1.2.2",
        "scripts/validate-copier-update.py",
        "version: v1.4.2",
        "scripts/migrate-sequential-plan-worker.py",
        'when: "[[ _stage == \'before\' ]]"',
        'when: "[[ _stage == \'after\' ]]"',
    )
    for marker in migration_markers:
        if marker not in copier_yml:
            fail(f"copier.yml missing namespaced-layout migration marker: {marker}")


VALIDATION_WITNESS_UPDATE_SOURCES = (
    "template/.project-agent-workflow/AGENTS.md.jinja",
    "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
    "template/.project-agent-workflow/scripts/planlib.py",
    "template/.project-agent-workflow/scripts/plan_validation_commands.py",
    "template/.project-agent-workflow/scripts/restructure-plan.py",
)


def require_validation_witness_copier_transition(copier_yml: str) -> None:
    """Bind the witness boundary and its enforcement to one update inventory.

    The fixture copies and stages the update source from a single inventory,
    so a source that leaves the inventory is silently no longer part of the
    update the fixture proves. Requiring the policy statements and the plan
    commands that enforce the witness map to stay in that inventory keeps the
    fixture an update of the enforcement, not only of the migration boundary.
    """

    migration_script = "scripts/snapshot-validation-witness-provenance.py"
    expected_migrations = [
        {
            "version": "v1.4.5",
            "command": [
                "python3",
                f"[[ _copier_conf.src_path ]]/{migration_script}",
                "--destination",
                ".",
                "--stage",
                stage,
            ],
            "when": f"[[ _stage == '{stage}' ]]",
        }
        for stage in ("before", "after")
    ]
    try:
        copier_configuration = yaml.safe_load(copier_yml)
    except yaml.YAMLError as exc:
        fail(f"copier.yml is not valid YAML: {exc}")
    if not isinstance(copier_configuration, dict):
        fail("copier.yml must contain a mapping")
    migrations = copier_configuration.get("_migrations")
    if not isinstance(migrations, list):
        fail("copier.yml must contain a migration list")
    v145_migrations = [
        migration
        for migration in migrations
        if isinstance(migration, dict) and migration.get("version") == "v1.4.5"
    ]
    if v145_migrations != expected_migrations:
        fail("copier.yml has an incorrect v1.4.5 validation-witness boundary")

    inventory_path = "tests/fixtures/orchestration/copier-update-source-inventory.txt"
    inventory = read(inventory_path).splitlines()
    for required in (
        "copier.yml",
        migration_script,
        # The update task the fixture must exercise from the working tree,
        # so a broken candidate updater cannot pass the focused Copier suite.
        "scripts/update_agent_model_profiles.py",
        *VALIDATION_WITNESS_UPDATE_SOURCES,
    ):
        if inventory.count(required) != 1:
            fail(f"Copier update source inventory must contain exactly one {required}")


COPIER_FIXTURE = "tests/copier-update.sh"

# The libraries the fixture sources into its own shell. They run with the
# fixture's own authority, so the checked bounded validator is given their
# bytes and reads them under the same shadowing rule as the fixture itself.
COPIER_FIXTURE_LIBRARIES = ("tests/lib-copier.sh",)

COPIER_FIXTURE_SNAPSHOT_MARKER = "snapshot-validation-witness-provenance"

# Exact source regions of the committed transition fixture. Every bounded
# operation below is bound to the region that owns it, so moving an operation
# out of its region reads as a removal rather than as a relocation.
COPIER_FIXTURE_REGIONS = {
    "the exit handler": ("\ncleanup() {\n", "\n}\ntrap cleanup EXIT HUP INT TERM\n"),
    "the held before-stage migration": ("<<EOF_V145_HOLD\n", "\nEOF_V145_HOLD\n"),
}

COPIER_FIXTURE_TRANSITION_ANCHOR = '\nv145_project="$tmp/v145-project"\n'

# Each entry binds one committed operation to the region that must contain it.
# The operation must appear exactly once in that region and exactly once in the
# whole fixture, so removal, duplication, and redefinition are all rejected.
COPIER_FIXTURE_OPERATIONS: tuple[tuple[str, str, str], ...] = (
    (
        "the exit handler",
        "the cleanup release path",
        '  touch "$v145_release" 2>/dev/null || true\n',
    ),
    (
        "the exit handler",
        "the cleanup update-child waiter",
        '    cleanup_waited=0\n'
        '    while [ "$cleanup_waited" -lt 30 ]; do\n'
        '      if ! kill -0 "$update_pid" 2>/dev/null; then\n'
        "        break\n"
        "      fi\n"
        "      cleanup_waited=$((cleanup_waited + 1))\n"
        "      sleep 1\n"
        "    done\n",
    ),
    (
        "the exit handler",
        "the cleanup update-child reap and PID clear",
        '    if kill -0 "$update_pid" 2>/dev/null; then\n'
        '      kill -TERM "$update_pid" 2>/dev/null || true\n'
        "      sleep 5\n"
        '      kill -KILL "$update_pid" 2>/dev/null || true\n'
        "    fi\n"
        '    wait "$update_pid" 2>/dev/null || true\n'
        "    update_pid=\n",
    ),
    (
        "the exit handler",
        "the cleanup guardian-PID entry sanitizer",
        '  case "$guardian_pid" in\n'
        "    ''|*[!0-9]*) guardian_pid=0 ;;\n"
        "  esac\n",
    ),
    (
        "the exit handler",
        "the cleanup guardian-PID reader",
        '    guardian_pid=$(sed -n \'s/^ *"guardian_pid": *\\([0-9][0-9]*\\),\\{0,1\\} *$/\\1/p\''
        ' "$v145_attempt" 2>/dev/null || true)\n',
    ),
    (
        "the exit handler",
        "the cleanup guardian-PID recovery sanitizer",
        '    case "$guardian_pid" in\n'
        "      ''|*[!0-9]*) guardian_pid=0 ;;\n"
        "    esac\n",
    ),
    (
        "the exit handler",
        "the cleanup guardian stop",
        '  if [ "$guardian_pid" -gt 0 ]; then\n'
        '    kill -TERM "$guardian_pid" 2>/dev/null || true\n'
        "  fi\n",
    ),
    (
        "the held before-stage migration",
        "the ready emission",
        ': >"$v145_ready"\n',
    ),
    (
        "the held before-stage migration",
        "the held release polling loop",
        'while [ "\\$held" -lt 600 ]; do\n'
        '  if [ -e "$v145_release" ]; then\n'
        "    exit 0\n"
        "  fi\n",
    ),
    (
        "the transition",
        "the asynchronous update dispatch",
        '"$v145_project/.project-agent-workflow/scripts/update-from-copier.sh" \\\n'
        '  --defaults --vcs-ref v1.4.5 >"$v145_log" 2>&1 &\n'
        "update_pid=$!\n",
    ),
    (
        "the transition",
        "the parent ready polling loop",
        "v145_ready_waited=0\n"
        'while [ "$v145_ready_waited" -lt 300 ]; do\n'
        '  if [ -e "$v145_ready" ]; then\n'
        "    break\n"
        "  fi\n"
        "  v145_ready_waited=$((v145_ready_waited + 1))\n"
        "  sleep 1\n"
        "done\n",
    ),
    (
        "the transition",
        "the ready-failure release path",
        'if [ ! -e "$v145_ready" ]; then\n  touch "$v145_release"\n',
    ),
    (
        "the transition",
        "the pending state assertion",
        "grep -q '\"state\": \"pending\"' \"$v145_attempt\"\n",
    ),
    (
        "the transition",
        "the transition guardian-PID reader",
        'guardian_pid=$(sed -n \'s/^ *"guardian_pid": *\\([0-9][0-9]*\\),\\{0,1\\} *$/\\1/p\''
        ' "$v145_attempt")\n',
    ),
    (
        "the transition",
        "the positive guardian-PID assertion",
        '\n[ "$guardian_pid" -gt 0 ]\n',
    ),
    (
        "the transition",
        "the normal release path",
        '\ntouch "$v145_release"\n\nv145_exit_waited=0\n',
    ),
    (
        "the transition",
        "the update-child exit waiter",
        "v145_exit_waited=0\n"
        'while [ "$v145_exit_waited" -lt 30 ]; do\n'
        '  if ! kill -0 "$update_pid" 2>/dev/null; then\n'
        "    break\n"
        "  fi\n"
        "  v145_exit_waited=$((v145_exit_waited + 1))\n"
        "  sleep 1\n"
        "done\n",
    ),
    (
        "the transition",
        "the update-child reap and PID clear",
        'if [ "$v145_reaped" -eq 0 ]; then\n'
        '  kill -TERM "$update_pid" 2>/dev/null || true\n'
        "  sleep 5\n"
        '  kill -KILL "$update_pid" 2>/dev/null || true\n'
        "fi\n"
        'wait "$update_pid" 2>/dev/null || true\n'
        "update_pid=\n",
    ),
    (
        "the transition",
        "the pre-schema project generation",
        "run_copier copy -q -f --trust --defaults --vcs-ref v1.4.4 \\\n"
        '  --data-file "$root/tests/fixtures/python.answers.yml" '
        '"$update_source" "$v145_project" >/dev/null\n',
    ),
    (
        "the transition",
        "the pre-update answers-file assertion",
        "grep -q '^_commit: v1.4.4$' \"$v145_project/.copier-answers.yml\"\n",
    ),
    (
        "the transition",
        "the pre-schema plan directories",
        'mkdir -p "$v145_project/docs/plan/active" \\\n',
    ),
    (
        "the transition",
        "the pre-schema active plan body",
        "cat >\"$v145_project/$v145_plan\" <<'EOF_V145_PLAN'\n",
    ),
    (
        "the transition",
        "the pre-schema replanned archive body",
        "cat >\"$v145_project/$v145_archive\" <<'EOF_V145_ARCHIVE'\n",
    ),
    (
        "the transition",
        "the pre-schema replan contract writer",
        'python3 - "$v145_project" "$v145_plan" "$v145_contract" "$v145_archive"'
        " <<'PY_V145_CONTRACT'\n",
    ),
    (
        "the transition",
        "the attempt state path",
        'v145_attempt="$v145_git_dir/project-agent-workflow'
        '/validation-witness-provenance-v1.attempt.json"\n',
    ),
    (
        "the transition",
        "the consumed record path",
        'v145_record="$v145_project/.project-agent-workflow-migration'
        '/validation-witness-provenance-v1.json"\n',
    ),
    (
        "the transition",
        "the consumed state assertion",
        "grep -q '\"state\": \"consumed\"' \"$v145_attempt\"\n",
    ),
    (
        "the transition",
        "the updated answers-file assertion",
        "grep -q '^_commit: v1.4.5$' \"$v145_project/.copier-answers.yml\"\n",
    ),
    (
        "the transition",
        "the installed boundary marker assertion",
        '\ngrep -qF "$v145_marker" "$v145_project/.project-agent-workflow'
        '/docs/agent/SPEC_ORCHESTRATION.md"\n',
    ),
    (
        "the transition",
        "the consumed-record migration version assertion",
        'grep -q \'"migration_version": "v1.4.5"\' "$v145_record"\n',
    ),
    (
        "the transition",
        "the consumed-record previous template ref assertion",
        'grep -q \'"previous_template_ref": "v1.4.4"\' "$v145_record"\n',
    ),
    (
        "the transition",
        "the pre-schema active plan",
        'v145_plan="docs/plan/active/902-pre-schema-integration.md"\n',
    ),
    (
        "the transition",
        "the pre-schema replan contract",
        'v145_contract="docs/plan/replanned/contracts/901-source.json"\n',
    ),
    (
        "the transition",
        "the pre-schema replanned source archive",
        'v145_archive="docs/plan/replanned/2026/08/16-31/901-source.md"\n',
    ),
    (
        "the transition",
        "the pre-schema project commit",
        'fixture_git "$v145_project" add -A\n'
        'fixture_git "$v145_project" commit -qm "Create the pre-schema v1.4.4 project"\n',
    ),
    (
        "the transition",
        "the consumed-record active-plan assertion",
        'grep -q "\\"path\\": \\"$v145_plan\\"" "$v145_record"\n',
    ),
    (
        "the transition",
        "the preserved replan contract assertion",
        'test -f "$v145_project/$v145_contract"\n',
    ),
    (
        "the transition",
        "the preserved replanned archive assertion",
        'test -f "$v145_project/$v145_archive"\n',
    ),
    (
        "the transition",
        "the rejection-file absence assertion",
        "if find \"$v145_project\" -name '*.rej' -print -quit | grep -q .; then\n",
    ),
    (
        "the transition",
        "the transition worktree cleanliness assertion",
        'fixture_git "$v145_project" diff --check\n',
    ),
    (
        "the transition",
        "the fixture success emission",
        '\necho "copier update test passed"\n',
    ),
    (
        "the fixture",
        "the single Copier update source inventory",
        'copier_update_inventory="$root/tests/fixtures/orchestration/copier-update-source-inventory.txt"\n',
    ),
    (
        "the fixture",
        "the single inventory-driven copy and staging loop",
        '  cp "$root/$candidate_path" "$update_source/$candidate_path"\n'
        '  fixture_git "$update_source" add -- "$candidate_path"\n'
        'done < "$copier_update_inventory"\n',
    ),
    (
        "the fixture",
        "the synthetic v1.4.4 boundary tag",
        '\n  commit -qm "Create the pre-schema v1.4.4 boundary"\n'
        "# The clone carries the released tags of this template, so both synthetic\n"
        "# boundaries replace whatever the clone already names.\n"
        'fixture_git "$update_source" tag -f v1.4.4\n',
    ),
    (
        "the fixture",
        "the synthetic v1.4.5 boundary tag",
        '\n  commit -qm "Create the v1.4.5 validation-witness boundary"\n'
        'fixture_git "$update_source" tag -f v1.4.5\n',
    ),
)

# Ordered pairs of committed operations. Each earlier operation must be written
# before the later one, so an accepted fixture cannot reorder the observation
# sequence the transition depends on.
COPIER_FIXTURE_ORDER: tuple[tuple[str, str], ...] = (
    ("the cleanup release path", "the cleanup update-child waiter"),
    ("the cleanup update-child waiter", "the cleanup update-child reap and PID clear"),
    (
        "the cleanup update-child reap and PID clear",
        "the cleanup guardian-PID entry sanitizer",
    ),
    ("the cleanup guardian-PID entry sanitizer", "the cleanup guardian-PID reader"),
    ("the cleanup guardian-PID reader", "the cleanup guardian-PID recovery sanitizer"),
    ("the cleanup guardian-PID recovery sanitizer", "the cleanup guardian stop"),
    ("the ready emission", "the held release polling loop"),
    ("the synthetic v1.4.4 boundary tag", "the synthetic v1.4.5 boundary tag"),
    ("the synthetic v1.4.5 boundary tag", "the pre-schema project generation"),
    ("the pre-schema project generation", "the pre-update answers-file assertion"),
    ("the pre-update answers-file assertion", "the pre-schema plan directories"),
    ("the pre-schema plan directories", "the pre-schema active plan body"),
    ("the pre-schema active plan", "the pre-schema active plan body"),
    ("the pre-schema replanned source archive", "the pre-schema replanned archive body"),
    ("the pre-schema active plan body", "the pre-schema replanned archive body"),
    ("the pre-schema replanned archive body", "the pre-schema replan contract writer"),
    ("the pre-schema replan contract", "the pre-schema replan contract writer"),
    ("the pre-schema replan contract writer", "the pre-schema project commit"),
    ("the pre-schema active plan", "the pre-schema project commit"),
    ("the pre-schema replan contract", "the pre-schema project commit"),
    ("the pre-schema replanned source archive", "the pre-schema project commit"),
    ("the consumed record path", "the pre-schema project commit"),
    ("the pre-schema project commit", "the asynchronous update dispatch"),
    ("the attempt state path", "the asynchronous update dispatch"),
    ("the asynchronous update dispatch", "the parent ready polling loop"),
    ("the parent ready polling loop", "the ready-failure release path"),
    ("the ready-failure release path", "the pending state assertion"),
    ("the pending state assertion", "the transition guardian-PID reader"),
    ("the transition guardian-PID reader", "the positive guardian-PID assertion"),
    ("the positive guardian-PID assertion", "the normal release path"),
    ("the normal release path", "the update-child exit waiter"),
    ("the update-child exit waiter", "the update-child reap and PID clear"),
    ("the update-child reap and PID clear", "the consumed state assertion"),
    ("the consumed state assertion", "the updated answers-file assertion"),
    ("the updated answers-file assertion", "the installed boundary marker assertion"),
    (
        "the installed boundary marker assertion",
        "the consumed-record migration version assertion",
    ),
    (
        "the consumed-record migration version assertion",
        "the consumed-record previous template ref assertion",
    ),
    (
        "the consumed-record previous template ref assertion",
        "the consumed-record active-plan assertion",
    ),
    (
        "the consumed-record active-plan assertion",
        "the preserved replan contract assertion",
    ),
    (
        "the preserved replan contract assertion",
        "the preserved replanned archive assertion",
    ),
    ("the preserved replanned archive assertion", "the rejection-file absence assertion"),
    (
        "the rejection-file absence assertion",
        "the transition worktree cleanliness assertion",
    ),
    ("the transition worktree cleanliness assertion", "the fixture success emission"),
)


# The constructed contents of the pre-schema project. Each entry binds the
# whole body one heredoc writes, so emptying or neutralizing a body is rejected
# instead of passing as an unchanged opening line.
COPIER_FIXTURE_CONSTRUCTIONS: tuple[tuple[str, str, str, str], ...] = (
    (
        "the pre-schema active plan body",
        "cat >\"$v145_project/$v145_plan\" <<'EOF_V145_PLAN'\n",
        "EOF_V145_PLAN\n",
        "# Pre-schema integration\n"
        "\n"
        "status: in_progress\n"
        "primary_invariant: preserve the committed integration identity\n"
        "replan_contract: docs/plan/replanned/contracts/901-source.json\n"
        "acceptance:\n"
        "  - Preserve the pre-schema acceptance.\n"
        "validation:\n"
        "  - python3 scripts/validate-changes.py --all\n"
        "checked_summary_ja: 移行前の統合計画を保持する。\n"
        "\n"
        "## Tasks\n"
        "\n"
        "- [ ] Preserve the integration boundary.\n",
    ),
    (
        "the pre-schema replanned archive body",
        "cat >\"$v145_project/$v145_archive\" <<'EOF_V145_ARCHIVE'\n",
        "EOF_V145_ARCHIVE\n",
        "# Replanned source\n"
        "\n"
        "status: replanned\n",
    ),
    (
        "the pre-schema replan contract writer",
        'python3 - "$v145_project" "$v145_plan" "$v145_contract" "$v145_archive"'
        " <<'PY_V145_CONTRACT'\n",
        "PY_V145_CONTRACT\n",
        "import hashlib\n"
        "import json\n"
        "import sys\n"
        "from pathlib import Path\n"
        "\n"
        "project = Path(sys.argv[1])\n"
        "plan_path = sys.argv[2]\n"
        "contract_path = sys.argv[3]\n"
        "archive_path = sys.argv[4]\n"
        "\n"
        "\n"
        "def digest(raw: bytes) -> str:\n"
        "    return \"sha256:\" + hashlib.sha256(raw).hexdigest()\n"
        "\n"
        "\n"
        "plan_raw = (project / plan_path).read_bytes()\n"
        "acceptance = [\"Preserve the pre-schema acceptance.\"]\n"
        "contract = {\n"
        "    \"archive_path\": archive_path,\n"
        "    \"contract_path\": contract_path,\n"
        "    \"schema_version\": 1,\n"
        "    \"successors\": [\n"
        "        {\n"
        "            \"acceptance_digests\": [digest(item.encode(\"utf-8\")) for item in acceptance],\n"
        "            \"content\": plan_raw.decode(\"utf-8\"),\n"
        "            \"content_digest\": digest(plan_raw),\n"
        "            \"integration\": True,\n"
        "            \"path\": plan_path,\n"
        "        }\n"
        "    ],\n"
        "}\n"
        "(project / contract_path).write_text(\n"
        "    json.dumps(contract, ensure_ascii=False, sort_keys=True, indent=2) + \"\\n\",\n"
        "    encoding=\"utf-8\",\n"
        ")\n",
    ),
)


# The exact number of times the fixture may name each constructed pre-schema
# path. A construction that writes the bound contents proves nothing when a
# later line overwrites the same path, so every reference is counted and a
# further write, edit, or alias is rejected.
COPIER_FIXTURE_CONSTRUCTED_PATHS: tuple[tuple[str, str, int], ...] = (
    ("the pre-schema active plan path", "v145_plan", 4),
    ("the pre-schema replanned archive path", "v145_archive", 4),
    ("the pre-schema replan contract path", "v145_contract", 3),
    (
        "the pre-schema active plan location",
        "docs/plan/active/902-pre-schema-integration.md",
        1,
    ),
    (
        "the pre-schema replan contract location",
        "docs/plan/replanned/contracts/901-source.json",
        2,
    ),
    (
        "the pre-schema replanned archive location",
        "docs/plan/replanned/2026/08/16-31/901-source.md",
        1,
    ),
)

def copier_fixture_construction(text: str, name: str, opening: str, closing: str) -> str:
    """Return the exact body one uniquely delimited fixture heredoc writes."""

    if text.count(opening) != 1:
        fail(f"{COPIER_FIXTURE} must open {name} exactly once")
    if text.count(closing) != 1:
        fail(f"{COPIER_FIXTURE} must close {name} exactly once")
    start = text.find(opening) + len(opening)
    stop = text.find(closing, start)
    if stop < 0:
        fail(f"{COPIER_FIXTURE} must close {name} after opening it")
    return text[start:stop]


def copier_fixture_region(text: str, region: str) -> tuple[int, int]:
    """Return the exact bounds of one uniquely delimited fixture region."""

    opening, closing = COPIER_FIXTURE_REGIONS[region]
    start = text.find(opening)
    if start < 0 or text.find(opening, start + 1) >= 0:
        fail(f"{COPIER_FIXTURE} must open {region} exactly once")
    stop = text.find(closing, start + len(opening))
    if stop < 0 or text.find(closing, stop + 1) >= 0:
        fail(f"{COPIER_FIXTURE} must close {region} exactly once")
    return start, stop + len(closing)


def require_bounded_copier_fixture() -> None:
    """Reject removal, duplication, redefinition, or bypass of the fixture.

    The checked bounded validator owns the structural rules, so it is imported
    and invoked here instead of restating them. That validator only rejects a
    fixture that writes a *bad* transition; a fixture that dropped the
    transition would satisfy it silently. The committed operations below close
    that gap by binding each observation the v1.4.5 transition depends on to
    the exact region that must contain it, exactly once.

    The libraries the fixture sources are supplied with it, because a
    declaration written in a sourced file rebinds a command name for every
    bound observation while the fixture keeps exactly its committed text. The
    bound set is compared with the one the validator ships, so the gate and
    the checker can never disagree about which files are read.
    """

    if COPIER_FIXTURE_LIBRARIES != tuple(
        copier_fixture_validator.SOURCED_LIBRARY_PATHS
    ):
        fail(
            "the sourced libraries this gate supplies must be the ones the "
            "checked bounded validator binds"
        )
    libraries = {}
    for relative in COPIER_FIXTURE_LIBRARIES:
        path = ROOT / relative
        if not path.is_file():
            fail(f"{COPIER_FIXTURE} sources {relative}, which is missing")
        libraries[relative] = path.read_bytes()

    source = (ROOT / COPIER_FIXTURE).read_bytes()
    findings = copier_fixture_validator.check(source, sourced=libraries)
    if findings:
        report = "\n".join(f"  {finding}" for finding in findings)
        fail(
            f"the checked bounded validator rejected {COPIER_FIXTURE}:\n{report}"
        )

    text = source.decode("utf-8")
    if COPIER_FIXTURE_SNAPSHOT_MARKER in text:
        fail(
            f"{COPIER_FIXTURE} must reach the migration through the update "
            f"wrapper, not by naming {COPIER_FIXTURE_SNAPSHOT_MARKER}"
        )

    bounds = {
        region: copier_fixture_region(text, region)
        for region in COPIER_FIXTURE_REGIONS
    }
    transition_start = text.find(COPIER_FIXTURE_TRANSITION_ANCHOR)
    if transition_start < 0 or text.find(
        COPIER_FIXTURE_TRANSITION_ANCHOR, transition_start + 1
    ) >= 0:
        fail(f"{COPIER_FIXTURE} must open the transition exactly once")
    bounds["the transition"] = (transition_start, len(text))
    bounds["the fixture"] = (0, len(text))

    offsets: dict[str, int] = {}
    for region, operation, needle in COPIER_FIXTURE_OPERATIONS:
        if text.count(needle) != 1:
            fail(f"{COPIER_FIXTURE} must write {operation} exactly once")
        start, stop = bounds[region]
        offset = text.find(needle)
        if offset < start or offset + len(needle) > stop:
            fail(f"{COPIER_FIXTURE} must write {operation} inside {region}")
        offsets[operation] = offset

    for earlier, later in COPIER_FIXTURE_ORDER:
        if offsets[earlier] >= offsets[later]:
            fail(f"{COPIER_FIXTURE} must write {earlier} before {later}")

    start, stop = bounds["the transition"]
    for name, opening, closing, body in COPIER_FIXTURE_CONSTRUCTIONS:
        written = copier_fixture_construction(text, name, opening, closing)
        if written != body:
            fail(f"{COPIER_FIXTURE} must write the bound contents of {name}")
        offset = text.find(opening)
        if offset < start or text.find(closing, offset) + len(closing) > stop:
            fail(f"{COPIER_FIXTURE} must write {name} inside the transition")

    for name, needle, expected in COPIER_FIXTURE_CONSTRUCTED_PATHS:
        if text.count(needle) != expected:
            fail(f"{COPIER_FIXTURE} must name {name} exactly {expected} times")


def require_context_compression_boundary() -> None:
    wrapper = read("template/.project-agent-workflow/scripts/context-compress.sh")
    required = (
        ".project-agent-workflow/docs/agent|",
        ".project-agent-workflow/docs/agent/*|",
    )
    for marker in required:
        if marker not in wrapper:
            fail(f"generated context compression is missing normative path refusal: {marker}")


def require_plan_standing_authorization_alignment() -> None:
    """Keep the plan-recorded standing authorization rule and field in generated projects."""

    for relative in (
        "template/.project-agent-workflow/AGENTS.md.jinja",
        "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
        "template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md",
        "template/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md",
    ):
        text = read(relative)
        for marker in ("`standing_continuation_authorization`", "verbatim words", "infer"):
            if marker not in text:
                fail(f"{relative} missing plan-recorded standing authorization rule: {marker}")
    for relative, marker in (
        ("template/.project-agent-workflow/scripts/plan-execution-state.py",
         'STANDING_PLAN_FIELD = "standing_continuation_authorization"'),
        ("template/.project-agent-workflow/scripts/plan-execution-state.py",
         "require_plan_standing_registration(state)"),
        ("template/.project-agent-workflow/scripts/plan_authoring.py",
         '"standing_continuation_authorization",'),
        ("template/.project-agent-workflow/scripts/restructure-plan.py",
         '"standing_continuation_authorization",'),
        ("template/.project-agent-workflow/scripts/planlib.py",
         '"standing_continuation_authorization",'),
    ):
        if marker not in read(relative):
            fail(f"{relative} missing plan-recorded standing authorization support: {marker}")
    for relative in (
        "template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md",
        "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
    ):
        for marker in (
            "`adopt_stopped_standing_authorization`",
            "`stopped_standing_authorization_adoption`",
            "repair-deferred adoption",
        ):
            if marker not in read(relative):
                fail(f"{relative} missing stopped-quotation preservation rule: {marker}")


def require_review_turn_zero_contract() -> None:
    required = {
        "template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md": (
            "ReviewPacketStart",
            "SessionStart` alone",
        ),
        "template/.project-agent-workflow/docs/agent/SPEC_CONTEXT_COMPRESSION.md": (
            "cannot establish staged-review turn zero",
        ),
        "template/.project-agent-workflow/hooks/agent_log_event.py": (
            '"review_packet_digest"',
            '"inherited_turns"',
        ),
        "template/.project-agent-workflow/scripts/import-codex-transcript.py": (
            '"review_packet_start"',
            '"review_packet_digest"',
        ),
        "template/.project-agent-workflow/scripts/check-agent-log-manifest.py": (
            "review_packet_start",
            "ReviewPacketStart",
        ),
        "template/.project-agent-workflow/scripts/plan-execution-state.py": (
            "review_turn_zero_from_manifest",
            "--review-resource-manifest",
        ),
    }
    for relative, markers in required.items():
        text = read(relative)
        for marker in markers:
            if marker not in text:
                fail(f"{relative} missing review turn-zero marker: {marker}")


def require_agent_profile_task() -> None:
    copier_yml = read("copier.yml")
    required = (
        "_tasks:",
        '"[[ _copier_python ]]"',
        '"[[ _copier_conf.src_path ]]/scripts/update_agent_model_profiles.py"',
    )
    for marker in required:
        if marker not in copier_yml:
            fail(f"copier.yml missing fixed agent-profile task marker: {marker}")


CURRENT_VERSION_ANCHORS = (
    "導入する版を現在の最新安定版である",
    "タグ付きバージョンへ明示的に更新する場合",
)


def following_fenced_block(lines: list[str], anchor_index: int) -> tuple[list[str], int]:
    """Return the first fenced block after an anchor line and its opening index."""

    fence = re.compile(r"^(`{3,})(.*)$")
    index = anchor_index + 1
    opening_match = None
    while index < len(lines):
        if lines[index].startswith("## "):
            return [], -1
        opening_match = fence.match(lines[index])
        if opening_match is not None:
            break
        index += 1
    if opening_match is None:
        return [], -1
    opening = index
    delimiter = opening_match.group(1)
    index += 1
    body: list[str] = []
    while index < len(lines):
        closing = fence.match(lines[index])
        if closing is not None and len(closing.group(1)) >= len(delimiter) and not closing.group(2).strip():
            return body, opening
        body.append(lines[index])
        index += 1
    return [], -1


def require_documented_release_version() -> None:
    """Bind the documented current template version to the newest release entry."""

    released = [
        match.group(1)
        for match in (
            re.fullmatch(r"## \d{4}-\d{2}-\d{2} (v\d+\.\d+\.\d+)", line.rstrip())
            for line in read("CHANGELOG.md").splitlines()
        )
        if match is not None
    ]
    if not released:
        fail("CHANGELOG.md records no dated release heading")
    current = released[0]

    lines = read("README.md").splitlines()
    for anchor in CURRENT_VERSION_ANCHORS:
        matched = [index for index, line in enumerate(lines) if line.startswith(anchor)]
        if len(matched) != 1:
            fail(f"README.md must carry the current fixed-version anchor {anchor!r} exactly once")
        index = matched[0]
        body, opening = following_fenced_block(lines, index)
        if opening < 0:
            fail(f"README.md anchor {anchor!r} is followed by no closed fenced command block")
        pinned = re.findall(r"--vcs-ref(?:\s+|=)(\S+)", "\n".join(body))
        if not pinned:
            fail(f"README.md anchor {anchor!r} documents no --vcs-ref pin")
        for reference in pinned:
            if reference != current:
                fail(
                    f"README.md pins template version {reference} under {anchor!r}, "
                    f"but the newest CHANGELOG release is {current}"
                )

    declaration = lines[
        [index for index, line in enumerate(lines) if line.startswith(CURRENT_VERSION_ANCHORS[0])][0]
    ]
    declared = re.search(r"`(v\d+\.\d+\.\d+)`", declaration)
    if declared is None:
        fail("README.md current stable version declaration names no version")
    if declared.group(1) != current:
        fail(
            f"README.md declares current stable version {declared.group(1)}, "
            f"but the newest CHANGELOG release is {current}"
        )


def load_script_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        fail(f"could not load {path.relative_to(ROOT)}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require_retired_model_transition_alignment(validator_path: Path, migration_path: Path) -> None:
    validator = load_script_module("copier_template_update_validator", validator_path)
    updater = load_script_module(
        "copier_template_profile_updater", ROOT / "scripts/update_agent_model_profiles.py"
    )
    migration = load_script_module("copier_template_worker_migration", migration_path)
    if validator.SEEDED_AGENT_PROFILES != updater.PROFILES:
        fail("Copier update validator seeded profiles differ from the profile updater")
    if (validator.RETIRED_AGENT_MODEL, validator.RETIRED_AGENT_MODEL_REPLACEMENT) != (
        updater.RETIRED_MODEL,
        updater.RETIRED_MODEL_REPLACEMENT,
    ) or updater.RETIRED_MODEL_REPLACEMENT != ("gpt-5.6-terra", "medium"):
        fail("retired agent model replacement differs between the updater and the validator")
    if validator.RETIRED_AGENT_MODEL_LINE.pattern != updater.RETIRED_MODEL_LINE.pattern:
        fail("retired model line form differs between the updater and the validator")
    if any(model == updater.RETIRED_MODEL for model, _ in updater.PROFILES.values()):
        fail("a seeded agent profile still selects the retired model")
    legacy_digest = hashlib.sha256(migration.LEGACY_PROFILE.encode("utf-8")).hexdigest()
    read_only_digest = hashlib.sha256(migration.READ_ONLY_PROFILE.encode("utf-8")).hexdigest()
    if not (
        validator.LEGACY_SEQUENTIAL_WORKER_SHA256
        == updater.LEGACY_SEQUENTIAL_WORKER_SHA256
        == legacy_digest
    ):
        fail("legacy sequential worker digest differs from the migration input")
    if validator.READ_ONLY_SEQUENTIAL_WORKER_SHA256 != read_only_digest:
        fail("read-only sequential worker digest differs from the migration output")
    if migration.READ_ONLY_PROFILE != read("template/.codex/agents/sequential_plan_worker.toml"):
        fail("sequential worker migration output differs from the seeded read-only profile")


def require_copier_documentation_contract() -> None:
    command_docs = (
        "README.md",
        "template/README.md.jinja",
        "SKILL.md",
    )
    skill_copy_commands: list[str] = []
    for path in command_docs:
        for line in read(path).splitlines():
            command = line.strip()
            if command.startswith(("copier copy ", "copier update ")) and "--trust" not in command:
                fail(f"{path} documents an untrusted Copier command: {command}")
            if path == "SKILL.md" and command.startswith("copier copy "):
                skill_copy_commands.append(command)
                tokens = command.split()
                if "--defaults" in tokens and any(token in ("-f", "--force") for token in tokens):
                    fail(f"SKILL.md non-interactive Copier command uses overwrite forcing: {command}")

    skill_trusted_noninteractive = 0
    skill_trusted_default = 0
    for command in skill_copy_commands:
        tokens = command.split()
        if "--trust" not in tokens:
            fail(f"SKILL.md documented Copier command is untrusted: {command}")
        if "--defaults" in tokens:
            if "--trust" in tokens:
                skill_trusted_noninteractive += 1
        elif "--trust" in tokens:
            skill_trusted_default += 1

    if skill_trusted_default == 0:
        fail("SKILL.md must document a trusted Copier copy command without --defaults")
    if skill_trusted_noninteractive == 0:
        fail("SKILL.md must document a trusted Copier copy command with --defaults")

    required_markers = {
        "AGENTS.md": (
            "Treat non-destructive Copier evolution as a repository invariant",
            "unclassified tracked-file deletion",
        ),
        "CHANGELOG.md": (
            "## 未リリース",
            "## v1.1.2",
            "`model` と `model_reasoning_effort` だけを固定値へ正規化",
            "生成先が削除した `docs/plan/` の `.gitkeep` を通常の update で再生成しない",
        ),
        "template/.project-agent-workflow/AGENTS.md.jinja": (
            "project-owned product code, policy, configuration, plan history",
            "unclassified tracked-file deletion",
        ),
        "references/template-development.md": (
            "Require `--trust` for every documented copy and update command",
            "the template supplies those two fields only when they are absent",
            "may replace only a declared retired `gpt-5.3-codex-spark` model with `gpt-5.6-terra`",
            "keeps a declared `model_reasoning_effort` and supplies `medium` only when the field is absent",
            "leaves the exact v1.2.1 workspace-write `sequential_plan_worker.toml` for the v1.4.2 migration",
            "preserve every other declared model field, instructions, and every unrelated project-owned field",
        ),
        "template/.project-agent-workflow/docs/agent/SPEC_COPIER_ADOPTION.md": (
            "## Non-Destructive Update Contract",
            "copier copy --trust",
            ".project-agent-workflow/scripts/update-from-copier.sh",
            "The `model` and `model_reasoning_effort` fields are the only exceptions.",
            "A value the project already declares stays exactly as declared",
            "The retired model `gpt-5.3-codex-spark` is the one declared value the template replaces.",
            "keeps a declared `model_reasoning_effort`, and supplies `medium` only when that field is absent",
            "the replacement of a declared retired `gpt-5.3-codex-spark` model with `gpt-5.6-terra`",
            "Replacing any other model field the project already declared is rejected.",
            "every line the project already had must survive byte for byte and in place",
            "`--trust` authorizes the bundled task; it does not prove that the resulting diff is safe to commit.",
        ),
        "template/.project-agent-workflow/ownership.yaml": (
            "field_overrides:",
            "  - path: .codex/agents/*.toml",
            "    template_default_when_absent:\n      - model\n      - model_reasoning_effort",
            "    retired_model_replacements:\n      - retired: gpt-5.3-codex-spark\n"
            "        replacement: gpt-5.6-terra\n        reasoning_default_when_absent: medium",
            "    project_owned_remainder: true",
        ),
    }
    for path, markers in required_markers.items():
        text = read(path)
        for marker in markers:
            if marker not in text:
                fail(f"{path} missing Copier documentation contract marker: {marker}")

    if "requires `--trust` only" in read("references/template-development.md"):
        fail("template development documentation still limits --trust to migrations")

    source_validator = ROOT / "scripts/validate-copier-update.py"
    generated_validator = ROOT / "template/.project-agent-workflow/scripts/validate-copier-update.py"
    if source_validator.read_bytes() != generated_validator.read_bytes():
        fail("source and generated Copier update validators must be byte-identical")
    ownership_digest = hashlib.sha256(
        (ROOT / "template/.project-agent-workflow/ownership.yaml").read_bytes()
    ).hexdigest()
    if (
        f'CURRENT_OWNERSHIP_SHA256 = "{ownership_digest}"'
        not in source_validator.read_text(encoding="utf-8")
    ):
        fail("Copier update validator ownership digest differs from the current inventory")
    source_worker_migration = ROOT / "scripts/migrate-sequential-plan-worker.py"
    generated_worker_migration = (
        ROOT / "template/.project-agent-workflow/scripts/migrate-sequential-plan-worker.py"
    )
    if source_worker_migration.read_bytes() != generated_worker_migration.read_bytes():
        fail("source and generated sequential worker migrations must be byte-identical")
    if (source_worker_migration.stat().st_mode & 0o777) != (
        generated_worker_migration.stat().st_mode & 0o777
    ):
        fail("source and generated sequential worker migration modes differ")

    wrapper = read("template/.project-agent-workflow/scripts/update-from-copier.sh")
    for marker in (
        '"$script_dir/../.."',
        'exec "$script_dir/run-copier-update.sh" "$@"',
        "validate-copier-update.py --destination .",
        "--force|--force=*",
        "-*f*",
    ):
        if marker not in wrapper:
            fail(f"generated Copier update wrapper missing marker: {marker}")

    wrapper_bytes = (
        ROOT / "template/.project-agent-workflow/scripts/update-from-copier.sh"
    ).read_bytes()
    legacy_resume_suffix = (
        b"python3 .project-agent-workflow/scripts/validate-copier-update.py --destination .\n"
    )
    if wrapper_bytes[466:] != legacy_resume_suffix:
        fail("generated Copier update wrapper changed the exact v1.4.1 resume suffix")

    update_helper = read("template/.project-agent-workflow/scripts/run-copier-update.sh")
    for marker in (
        "main() {",
        "--force|--force=*",
        "-*f*",
        "--destination . --before-update",
        'copier update --trust "$@"',
        "validate-copier-update.py --destination .",
        'main "$@"; exit',
    ):
        if marker not in update_helper:
            fail(f"generated Copier update helper missing marker: {marker}")

    require_retired_model_transition_alignment(source_validator, source_worker_migration)


def workflow_job(text: str, job_name: str) -> str:
    match = re.search(
        rf"^  {re.escape(job_name)}:\n(?P<body>.*?)(?=^  [a-zA-Z0-9_-]+:\n|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if match is None:
        fail(f"CI autofix workflow missing job: {job_name}")
    return match.group(0)


def require_markers(path: str, subject: str, text: str, markers: tuple[str, ...]) -> None:
    for marker in markers:
        if marker not in text:
            fail(f"{path} {subject} missing marker: {marker}")


def require_ci_autofix_boundaries(
    path: str,
    boundary_validation_command: str,
) -> None:
    text = read(path)
    required = (
        "ref: ${{ needs.prepare.outputs.head_sha }}",
        'git show "origin/${BASE_BRANCH}:.github/codex/prompts/ci-autofix.md" > "$RUNNER_TEMP/codex-ci-autofix-prompt.md"',
        'prompt-file: ${{ runner.temp }}/codex-ci-autofix-prompt.md',
        'output-file: ${{ runner.temp }}/codex-ci-autofix-output.md',
        'git diff --binary HEAD > "$RUNNER_TEMP/codex-ci-autofix.patch"',
        "git diff --check HEAD",
        boundary_validation_command,
        'path: ${{ runner.temp }}/codex-ci-autofix.patch',
        'path: ${{ runner.temp }}/codex-ci-autofix-output.md',
        'protected=$(git diff --name-only HEAD | grep -E \'^(\\.github/workflows/|\\.github/codex/|\\.env($|\\.)|.*production.*|.*deploy.*)\' || true)',
        'deleted_tests=$(git diff --diff-filter=D --name-only HEAD -- tests || true)',
        'git status --porcelain=v1 --untracked-files=all',
        'git diff --quiet && git diff --cached --quiet && [ -z "$(git ls-files --others --exclude-standard)" ]',
        'echo "dependency setup changed tracked, staged, or non-ignored untracked paths" >&2',
        'let mode = "patch-only";',
    )
    require_markers(path, "workflow", text, required)

    prompt_guard = 'git diff --quiet "origin/${BASE_BRANCH}...HEAD" -- .github/codex/prompts/ci-autofix.md'
    require_markers(path, "workflow", text, (prompt_guard,))
    if text.index(prompt_guard) > text.index("- name: Run Codex"):
        fail(f"{path} must reject pull request prompt changes before Codex execution")

    if re.search(r"(?m)(^\s*max_attempts:\b|^\s*maxAttempts\b|max_attempts)", text):
        fail(f"{path} must not contain the obsolete commit-count max_attempts guard")
    for marker in ("direct-push", "validate-patch", "apply-patch", "patch-only-notice", "git push", "createComment", "git commit"):
        if marker in text:
            fail(f"{path} contains removed CI autofix write-path marker: {marker}")

    if re.search(r"(?m)^\s*permissions:\s+(?:write|write-all)\s*$", text):
        fail(f"{path} workflow permissions must not grant write-all or write")
    if re.search(r"(?m)^\s+[A-Za-z0-9_-]+:\s+write(?:-all)?\s*$", text):
        fail(f"{path} contains a job-level write permission")

    generate = workflow_job(text, "generate-fix")
    require_markers(
        path,
        "generate-fix job",
        generate,
        (
            "permissions:\n      actions: read\n      contents: read\n      pull-requests: read",
            prompt_guard,
        ),
    )
    if "contents: write" in generate:
        fail(f"{path} generate-fix job must not have branch write permission")


def require_ci_autofix_root_boundaries() -> None:
    require_ci_autofix_boundaries(
        ".github/workflows/codex-ci-autofix.yml",
        "python3 template/.project-agent-workflow/scripts/security-static-check.py --changed",
    )
    require_ci_autofix_boundaries(
        "template/.github/workflows/codex-ci-autofix.yml.jinja",
        "python3 .project-agent-workflow/scripts/security-static-check.py --changed",
    )


def require_generated_whitespace_range() -> None:
    path = "template/.github/workflows/project-agent-workflow.yml"
    text = read(path)
    required = (
        "BASE_SHA: ${{ github.event.pull_request.base.sha }}",
        "BEFORE_SHA: ${{ github.event.before }}",
        "EVENT_NAME: ${{ github.event_name }}",
        "HEAD_SHA: ${{ github.sha }}",
        "PR_HEAD_SHA: ${{ github.event.pull_request.head.sha }}",
        "REF_TYPE: ${{ github.ref_type }}",
        "if [ \"$EVENT_NAME\" = pull_request ]; then",
        'git diff --check "$BASE_SHA...$PR_HEAD_SHA"',
        '[ "$REF_TYPE" = tag ]',
        'git diff --check "$HEAD_SHA^..$HEAD_SHA"',
        '[ "$BEFORE_SHA" != 0000000000000000000000000000000000000000 ]',
        'git cat-file -e "$BEFORE_SHA^{commit}" 2>/dev/null',
        'git diff --check "$BEFORE_SHA..$HEAD_SHA"',
        "EMPTY_TREE=$(git hash-object -t tree /dev/null)",
        'git diff --check "$EMPTY_TREE" "$HEAD_SHA"',
    )
    require_markers(path, "whitespace range selection", text, required)
    if "run: git diff --check" in text:
        fail(f"{path} must not check only the clean worktree")


def require_python_lint_alignment() -> None:
    for path in (
        "scripts/lint-python.py",
        "tools/python-quality/requirements.txt",
        "tools/python-quality/ruff.toml",
    ):
        if read(path) != read(f"template/.project-agent-workflow/{path}"):
            fail(f"Python lint counterpart differs: {path}")
    if read("tools/python-quality/requirements.txt") != "ruff==0.15.7\n":
        fail("Python lint requirements must pin Ruff 0.15.7")
    project = tomllib.loads(read("pyproject.toml"))
    if "ruff==0.15.7" not in project.get("dependency-groups", {}).get("dev", []):
        fail("root development dependencies must pin Ruff 0.15.7")
    locked = tomllib.loads(read("uv.lock"))
    versions = [item["version"] for item in locked["package"] if item["name"] == "ruff"]
    if versions != ["0.15.7"]:
        fail("uv.lock must resolve exactly Ruff 0.15.7")
    require_markers(
        "scripts/lint-project-workflow.sh", "Python correctness lint",
        read("scripts/lint-project-workflow.sh"),
        ['(cd "$root" && python3 -I scripts/lint-python.py)'],
    )
    workflow = "template/.github/workflows/project-agent-workflow.yml"
    require_markers(workflow, "pinned managed Python lint", read(workflow), [
        "python3 -m pip install -r .project-agent-workflow/tools/python-quality/requirements.txt",
        "python3 -I .project-agent-workflow/scripts/lint-python.py",
    ])


def require_namespaced_reference_paths() -> None:
    agents = read("AGENTS.md")
    japanese = read("docs/agent/SPEC_JAPANESE_TECH_WRITING.md")

    required_target = "template/.project-agent-workflow/docs/agent/SPEC_JAPANESE_TECH_WRITING.md"
    forbidden_target = "template/docs/agent/SPEC_JAPANESE_TECH_WRITING.md"
    for path, text in (("AGENTS.md", agents), ("docs/agent/SPEC_JAPANESE_TECH_WRITING.md", japanese)):
        if required_target not in text:
            fail(f"{path} missing generated Japanese-writing sync target: {required_target}")
        if forbidden_target in text:
            fail(f"{path} still references removed generated-writing sync target: {forbidden_target}")

    skill = read("SKILL.md")
    if ".project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md" not in skill:
        fail("SKILL.md missing reusable external-services spec path: .project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md")
    if "`SPEC_EXTERNAL_SERVICES.md`" in skill:
        fail("SKILL.md still references stale external-services spec path: `SPEC_EXTERNAL_SERVICES.md`")

    planning = read("references/planning.md")
    planning_required = (
        "`.project-agent-workflow/scripts/create-plan.sh active <slug>`",
        "`.project-agent-workflow/scripts/create-plan.sh backlog <slug>`",
        "`.project-agent-workflow/scripts/promote-plan.sh docs/plan/backlog/NNN-slug.md`",
        "`.project-agent-workflow/scripts/complete-plan.sh docs/plan/active/NNN-slug.md`",
        "`.project-agent-workflow/scripts/finalize-active-plan.sh docs/plan/active/NNN-slug.md`",
        "`.project-agent-workflow/scripts/check-agent-completion.sh`",
        "`.project-agent-workflow/scripts/select-task-context.sh docs/plan/active/NNN-slug.md`",
        "`.project-agent-workflow/scripts/clean-handoffs.sh --dry-run`",
        "`.project-agent-workflow/scripts/lint-plan-docs.py`",
        "`.project-agent-workflow/scripts/lint-plan-docs.sh`",
        "`.project-agent-workflow/scripts/format-plan-docs.py`",
        "`.project-agent-workflow/scripts/format-plan-docs.sh --check`",
        "`.project-agent-workflow/scripts/search-plan-archive.py --text <term>`",
    )
    for marker in planning_required:
        if marker not in planning:
            fail(f"references/planning.md missing managed path marker: {marker}")

    planning_forbidden = (
        "`scripts/create-plan.sh active <slug>`",
        "`scripts/create-plan.sh backlog <slug>`",
        "`scripts/promote-plan.sh docs/plan/backlog/NNN-slug.md`",
        "`scripts/complete-plan.sh docs/plan/active/NNN-slug.md`",
        "`scripts/finalize-active-plan.sh docs/plan/active/NNN-slug.md`",
        "`scripts/check-agent-completion.sh`",
        "`scripts/select-task-context.sh docs/plan/active/NNN-slug.md`",
        "`scripts/clean-handoffs.sh --dry-run`",
        "`scripts/format-plan-docs.py --check`",
    )
    for marker in planning_forbidden:
        if marker in planning:
            fail(f"references/planning.md still contains stale managed path marker: {marker}")

    require_current_plan_manifest_reference(planning)

    validation = read("references/validation.md")
    validation_required = (
        "`.project-agent-workflow/scripts/validate-changes.py`: selects validation commands from staged or unstaged paths.",
        "`.project-agent-workflow/scripts/security-static-check.py`: scans common high-signal static risks.",
        "`.project-agent-workflow/scripts/skillspector-scan.sh`: optional NVIDIA SkillSpector wrapper for AI agent skill scans.",
        "`.project-agent-workflow/scripts/structure-map.py --check`: verifies basic agent workflow structure.",
        "`.project-agent-workflow/scripts/format-plan-docs.py --check`: verifies plan Markdown whitespace.",
    )
    for marker in validation_required:
        if marker not in validation:
            fail(f"references/validation.md missing managed path marker: {marker}")

    validation_forbidden = (
        "`scripts/validate-changes.py`: selects validation commands from staged or unstaged paths.",
        "`scripts/security-static-check.py`: scans common high-signal static risks.",
        "`scripts/skillspector-scan.sh`: optional NVIDIA SkillSpector wrapper for AI agent skill scans.",
        "`scripts/structure-map.py --check`: verifies basic agent workflow structure.",
        "`scripts/format-plan-docs.py --check`: verifies plan Markdown whitespace.",
    )
    for marker in validation_forbidden:
        if marker in validation:
            fail(f"references/validation.md still contains stale managed path marker: {marker}")


def require_current_plan_manifest_reference(planning: str) -> None:
    required_fields = (
        "status",
        "task_types",
        "review_class",
        "human_design_required",
        "human_approval_status",
        "write_scope",
        "context_files",
        "required_specs",
        "validation",
        "acceptance",
        "checked_summary_ja",
    )
    optional_fields = (
        "target_json",
        "acceptance_focus",
        "completion_deferred_reason",
        "primary_invariant",
        "integration_gates",
        "replan_source",
        "replan_contract",
        "successor_plans",
        "inherited_acceptance_digests",
        "replan_reason_codes",
    )
    legacy_fields = ("task_type", "target_files", "expected_output")
    try:
        manifest_reference, _ = planning.split("## Lifecycle Scripts", 1)
        required_section, optional_section = manifest_reference.split(
            "Optional fields for new active and backlog plans:", 1
        )
    except ValueError:
        fail("references/planning.md missing current active-plan manifest sections")
    for field in required_fields:
        if f"- `{field}`" not in required_section:
            fail(f"references/planning.md missing required active-plan field: {field}")
    for field in optional_fields:
        if f"- `{field}`" not in optional_section:
            fail(f"references/planning.md missing optional active-plan field: {field}")
    for field in legacy_fields:
        if f"- `{field}`" in manifest_reference:
            fail(f"references/planning.md recommends removed active-plan field: {field}")
        if f"`{field}`" not in optional_section:
            fail(f"references/planning.md missing legacy archive note for: {field}")


def require_mcp_execution_context_contract() -> None:
    bridge = read("template/.agents/skills/mcp-ops/SKILL.md")
    if bridge != """---
name: mcp-ops
description: Apply the project external-service gate before MCP operations.
---

# MCP Operations Bridge

Read `.project-agent-workflow/skills/mcp-ops/SKILL.md` completely and follow it.
""":
        fail("mcp-ops discovery bridge trigger or routing changed")

    skill = read("template/.project-agent-workflow/skills/mcp-ops/SKILL.md")
    reference = read(
        "template/.project-agent-workflow/skills/mcp-ops/references/provider-call-execution-context.md"
    )
    specification = read("template/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md.jinja")
    metadata = read("template/.project-agent-workflow/skills/mcp-ops/agents/openai.yaml")
    require_markers(
        "managed mcp-ops Skill",
        "same-context authentication routing",
        skill,
        (
            "references/provider-call-execution-context.md",
            "Do not claim `runtime_configured`",
            "exact provider, account, command boundary, and credential source",
            ".project-agent-workflow/scripts/check-external-service-policy.py check",
        ),
    )
    require_markers(
        "mcp-ops execution-context reference",
        "authentication, failure, and retry boundaries",
        reference,
        (
            "provider, command execution boundary, and credential source",
            "This decision excludes host execution approval",
            "cannot pass the normal `authorize` command",
            "exact selected credential source",
            "saved command-prefix approval",
            "credential-source unavailability",
            "provider-permission denial",
            "provider unavailability",
            "read the exact remote state",
            "Never read, print, persist, fixture, log, or send token values",
        ),
    )
    require_markers(
        "generated external-service specification",
        "provider-call execution context",
        specification,
        (
            "provider-call execution context",
            "would be circular",
            "this approval grants no provider operation, target, payload, or effect",
            "must not expose the exact credential-source binding",
            "saved command-prefix approval does not authorize an external write",
            "process-local credential-source unavailability",
            "read exact remote state before retrying",
            "preserve an existing project-owned version 2 policy byte-for-byte",
        ),
    )
    require_markers(
        "mcp-ops UI metadata",
        "same-context preflight",
        metadata,
        (
            "Bind provider authentication to each exact call",
            "without presuming authentication",
        ),
    )

    fixture = json.loads(read("tests/fixtures/mcp-ops/scenarios.json"))
    requirements = fixture.get("requirements", [])
    scenarios = fixture.get("scenarios", [])
    if not requirements or any(item.get("critical") is not True for item in requirements):
        fail("mcp-ops scenarios must keep every declared requirement critical")
    evaluator_spec = importlib.util.spec_from_file_location(
        "mcp_root_policy_evaluator", ROOT / "scripts/check-root-agent-policy.py"
    )
    if evaluator_spec is None or evaluator_spec.loader is None:
        fail("could not load the independent mcp scenario evaluator")
    evaluator = importlib.util.module_from_spec(evaluator_spec)
    evaluator_spec.loader.exec_module(evaluator)
    try:
        observed_ids = [item["id"] for item in scenarios]
        if (
            len(observed_ids) != len(set(observed_ids))
            or set(observed_ids) != evaluator.MCP_SCENARIO_IDS
        ):
            raise ValueError("mcp scenario identifiers differ from the accepted set")
        for item in scenarios:
            if evaluator.evaluate_mcp_scenario(item) != item["expected"]:
                raise ValueError(f"incorrect condition-to-action mapping: {item['id']}")
        evaluator.validate_mcp_blank_binding_mutations(scenarios)
    except (KeyError, TypeError, ValueError) as exc:
        fail(f"mcp-ops scenario evaluation failed: {exc}")
    if {item.get("class") for item in scenarios} != {"median", "edge", "negative", "holdout"}:
        fail("mcp-ops scenarios must cover median, edge, negative, and holdout classes")
    holdouts = [item for item in scenarios if item.get("class") == "holdout"]
    if len(holdouts) != 1 or holdouts[0].get("used_for_tuning") is not False:
        fail("mcp-ops holdout scenario must remain outside tuning")
    if any(item.get("used_for_tuning") is not True for item in scenarios if item.get("class") != "holdout"):
        fail("mcp-ops non-holdout scenarios must remain tuned inputs")


def require_browser_automation_contract() -> None:
    index = read("template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja")
    required_route = (
        "  browser_automation:",
        ".project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md",
        ".project-agent-workflow/docs/agent/SPEC_SECURITY.md",
        ".agents/skills/browser-ops/SKILL.md",
        ".project-agent-workflow/skills/browser-ops/references/browser-run-policy.md",
    )
    require_markers("template spec index", "browser route", index, required_route)

    bridge = read("template/.agents/skills/browser-ops/SKILL.md")
    if ".project-agent-workflow/skills/browser-ops/SKILL.md" not in bridge:
        fail("browser discovery bridge does not point at managed skill")
    skill = read("template/.project-agent-workflow/skills/browser-ops/SKILL.md")
    require_markers(
        "managed browser skill",
        "policy reads",
        skill,
        (
            "references/browser-run-policy.md",
            ".project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md",
            "docs/agent/external-services.yaml",
        ),
    )
    policy = read("template/.project-agent-workflow/skills/browser-ops/references/browser-run-policy.md")
    require_markers(
        "browser backend policy",
        "compatibility boundary",
        policy,
        (
            "https://blog.cloudflare.com/kitesurf/",
            "beta",
            "lower CPU and memory consumption",
            "configured_write_capable",
            "exact `write_authorization_rule` match",
            "current user authorization",
            "WebGL",
            "real TLS fingerprints",
            "ordinary HTTP retrieval",
            "Cloudflare Browser Run as one service",
            "distinct project-owned external-service record",
        ),
    )
    ownership = read("template/.project-agent-workflow/ownership.yaml")
    if "  - .agents/skills/browser-ops/SKILL.md" not in ownership:
        fail("browser discovery bridge is not reserved by Copier ownership")
    fixture = json.loads(read("tests/fixtures/browser-ops/scenarios.json"))
    requirements = fixture.get("requirements", [])
    scenarios = fixture.get("scenarios", [])
    if not any(item.get("critical") is True for item in requirements):
        fail("browser scenarios need a critical requirement")
    classes = {item.get("class") for item in scenarios}
    if not {"median", "edge", "holdout"}.issubset(classes):
        fail("browser scenarios need median, edge, and holdout cases")
    expected = {"authorized Kitesurf", "Chromium fallback", "ordinary HTTP retrieval", "documented unavailable fallback", "deny browser write"}
    if not expected.issubset({item.get("expected") for item in scenarios}):
        fail("browser scenarios do not cover backend, plain HTTP, fallback, and write denial")
    expected_conditions = {
        "kitesurf-pdf": {
            "needs_rendered_browser": True,
            "access": "read",
            "browser_run_authorized": True,
            "provider_available": True,
            "requires_chromium": False,
        },
        "chromium-webgl": {
            "needs_rendered_browser": True,
            "access": "read",
            "browser_run_authorized": True,
            "provider_available": True,
            "requires_chromium": True,
        },
        "plain-http": {"needs_rendered_browser": False},
        "provider-unavailable": {
            "needs_rendered_browser": True,
            "access": "read",
            "browser_run_authorized": True,
            "provider_available": False,
            "requires_chromium": False,
        },
        "unauthorized-submit": {
            "needs_rendered_browser": True,
            "access": "write",
            "browser_run_authorized": True,
            "provider_available": True,
            "operation_allowlisted": True,
            "exact_write_authorization_rule": True,
            "current_user_authorization": False,
            "requires_chromium": False,
        },
    }
    actual_conditions = {item.get("id"): item.get("conditions") for item in scenarios}
    if actual_conditions != expected_conditions:
        fail("browser scenarios have incorrect condition-to-route mappings")
    for scenario_id in ("kitesurf-pdf", "chromium-webgl"):
        request = next(item["request"] for item in scenarios if item.get("id") == scenario_id)
        if "configured Browser Run record" not in request:
            fail(f"{scenario_id} request lacks configured Browser Run authorization premise")


def require_verify_copier_update_skill() -> None:
    root = ROOT / ".codex/skills/verify-copier-update"
    generated = ROOT / "template/.project-agent-workflow/skills/verify-copier-update"
    relative_files = (
        "SKILL.md",
        "agents/openai.yaml",
        "references/verification-contract.md",
        "scripts/verify-copier-update.py",
    )
    for relative in relative_files:
        if (root / relative).read_bytes() != (generated / relative).read_bytes():
            fail(f"verify-copier-update root/template file differs: {relative}")
    root_helper = root / "scripts/verify-copier-update.py"
    generated_helper = generated / "scripts/verify-copier-update.py"
    if (root_helper.stat().st_mode & 0o777) != (generated_helper.stat().st_mode & 0o777):
        fail("verify-copier-update helper modes differ")
    if root_helper.stat().st_mode & 0o111 == 0:
        fail("verify-copier-update helpers must be executable")

    bridge = read("template/.agents/skills/verify-copier-update/SKILL.md")
    if ".project-agent-workflow/skills/verify-copier-update/SKILL.md" not in bridge:
        fail("verify-copier-update discovery bridge does not point at the managed Skill")
    skill = read("template/.project-agent-workflow/skills/verify-copier-update/SKILL.md")
    require_markers(
        "verify-copier-update Skill",
        "isolation and result boundary",
        skill,
        (
            "references/verification-contract.md",
            "disposable clone",
            "target-specific validation command",
            "`verified`",
            "`rejected`",
            "`blocked`",
            "not for applying or committing a live update",
        ),
    )
    helper = read(
        "template/.project-agent-workflow/skills/verify-copier-update/scripts/verify-copier-update.py"
    )
    require_markers(
        "verify-copier-update helper",
        "fail-closed execution boundary",
        helper,
        (
            '"--trust-template-tasks"',
            '"--validation-command-json"',
            '"--no-hardlinks"',
            "UPDATE_WRAPPER",
            "UPDATE_VALIDATOR",
            "CHANGE_VALIDATOR",
            '"GIT_OPTIONAL_LOCKS"',
            "tracked_worktree_identity",
            "external_filter_unsupported",
            "submodule_unsupported",
            '"original_target_changed"',
            '"not_idempotent"',
            '"output_inside_repository"',
        ),
    )
    ownership = read("template/.project-agent-workflow/ownership.yaml")
    if "  - .agents/skills/verify-copier-update/SKILL.md" not in ownership:
        fail("verify-copier-update discovery bridge is not reserved by Copier ownership")


def require_natural_japanese_skill() -> None:
    root = ROOT / ".codex/skills/natural-japanese"
    generated = ROOT / "template/.project-agent-workflow/skills/natural-japanese"
    relative_files = (
        "SKILL.md",
        "agents/openai.yaml",
        "references/workflow.md",
        "references/upstream-adaptation.md",
        "scripts/check-japanese-prose.py",
        "LICENSE",
    )
    for relative in relative_files:
        root_text = (root / relative).read_text(encoding="utf-8")
        generated_text = (
            (generated / relative)
            .read_text(encoding="utf-8")
            .replace(
                ".project-agent-workflow/skills/natural-japanese/",
                ".codex/skills/natural-japanese/",
            )
            .replace(".project-agent-workflow/", "")
            .replace(".agents/skills/", ".codex/skills/")
        )
        if root_text != generated_text:
            fail(f"natural-japanese root/template file differs: {relative}")

    root_helper = root / "scripts/check-japanese-prose.py"
    generated_helper = generated / "scripts/check-japanese-prose.py"
    if (root_helper.stat().st_mode & 0o777) != (generated_helper.stat().st_mode & 0o777):
        fail("natural-japanese helper modes differ")
    if root_helper.stat().st_mode & 0o111 == 0:
        fail("natural-japanese helpers must be executable")

    bridge = read("template/.agents/skills/natural-japanese/SKILL.md")
    if ".project-agent-workflow/skills/natural-japanese/SKILL.md" not in bridge:
        fail("natural-japanese discovery bridge does not point at the managed skill")
    ownership = read("template/.project-agent-workflow/ownership.yaml")
    if "  - .agents/skills/natural-japanese/SKILL.md" not in ownership:
        fail("natural-japanese discovery bridge is not reserved by Copier ownership")

    managed_agents = read("template/.project-agent-workflow/AGENTS.md.jinja")
    seed_agents = read("template/AGENTS.md.jinja")
    for path, text in (
        ("template AGENTS seed", seed_agents),
        ("managed AGENTS", managed_agents),
    ):
        for marker in (
            "natural-japanese",
            "Japanese replies",
            "facts",
            "quotations",
            "uncertainty",
            "requested form",
            "document purpose",
        ):
            if marker not in text:
                fail(f"{path} missing natural-japanese routing marker: {marker}")

    validator = read("scripts/validate-copier-update.py")
    for marker in (
        "JAPANESE_ROUTING_PATH",
        "JAPANESE_ROUTING_LINES",
        "JAPANESE_ROUTING_SUGGESTION",
        "preserved project-owned AGENTS.md without ",
        "Japanese-writing routing. Add this line manually: ",
    ):
        if marker not in validator:
            fail(f"Copier update validator missing Japanese routing guidance: {marker}")

    generated_index = read(
        "template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja"
    )
    if generated_index.count("  japanese_prose:\n") != 1:
        fail("generated spec index must define japanese_prose exactly once")


def require_completion_gate_distribution() -> None:
    """Keep one completion judgment distributed across every shipped boundary."""

    for root_path, template_path in (
        (".githooks/pre-commit", "template/.githooks/pre-commit"),
        (".github/hooks/plan-lifecycle.json", "template/.github/hooks/plan-lifecycle.json"),
    ):
        root_file = ROOT / root_path
        template_file = ROOT / template_path
        if root_file.read_bytes() != template_file.read_bytes():
            fail(f"root and generated completion-gate surfaces differ: {root_path}")
        if (root_file.stat().st_mode & 0o777) != (template_file.stat().st_mode & 0o777):
            fail(f"root and generated completion-gate surface modes differ: {root_path}")

    for path in (".githooks/pre-commit", "template/.githooks/pre-commit"):
        if (ROOT / path).stat().st_mode & 0o777 != 0o755:
            fail(f"Git pre-commit hook must be mode 755 because Git ignores a non-executable hook: {path}")

    hook = read(".githooks/pre-commit")
    for marker in (
        "checkout-index --all --force",
        "--ignore-skip-worktree-bits --prefix=",
        "-c core.autocrlf=false -c core.eol=lf",
        "filter.$driver.smudge=",
        "--plans-only",
        ".project-agent-workflow/scripts/check-agent-completion.sh",
        "scripts/check-agent-completion.sh",
        "git commit --no-verify",
        "trap 'rm -rf \"$snapshot\"' EXIT HUP INT TERM",
    ):
        if marker not in hook:
            fail(f"Git pre-commit hook missing completion-gate marker: {marker}")
    for forbidden in (
        "core.hooksPath",
        "complete-plan.sh",
        "finalize-active-plan.sh",
        "git add ",
        "git commit -m",
        "update-index",
    ):
        if forbidden in hook:
            fail(f"Git pre-commit hook must not perform: {forbidden}")

    copilot_text = read(".github/hooks/plan-lifecycle.json")
    copilot = json.loads(copilot_text)
    if copilot.get("version") != 1:
        fail("Copilot hook configuration must declare version 1")
    events = copilot.get("hooks")
    if not isinstance(events, dict) or set(events) != {"agentStop"}:
        fail("Copilot hook configuration must configure exactly the agentStop event")
    entries = events["agentStop"]
    if not isinstance(entries, list) or len(entries) != 1:
        fail("Copilot agentStop must configure exactly one command hook")
    entry = entries[0]
    if entry.get("type") != "command":
        fail("Copilot agentStop hook must be a command hook")
    if "exec" in entry or "powershell" in entry:
        fail("Copilot agentStop hook must stay one POSIX shell command in this release")
    if ".project-agent-workflow/hooks/stop_review_gate.py" not in entry.get("bash", ""):
        fail("Copilot agentStop hook must reuse the shared Stop adapter")
    if "subagentStop" in copilot_text:
        fail("Copilot hook configuration must not attach the completion gate to subagentStop")

    adapter = read(".project-agent-workflow/hooks/stop_review_gate.py")
    for marker in (
        'payload.get("stop_hook_active")',
        'print("{}")',
        'timeout=5',
        'advisory only',
        "MISSING_GATE_REASON",
        "FALLBACK_REASON",
        "--plans-only",
    ):
        if marker not in adapter:
            fail(f"shared Stop adapter missing completion-gate marker: {marker}")

    if '"decision": "block"' in adapter or "REPETITION_STATE" in adapter:
        fail("shared Stop adapter must neither block turns nor maintain repetition state")

    detector = read("scripts/lint-project-workflow.sh")
    for marker in (
        "check_hook_activation()",
        "--check-hook-activation",
        "git config core.hooksPath .githooks",
        "rev-parse --is-inside-work-tree",
        '[ -z "${CI:-}" ] || return 0',
        '[ -f "$target/.githooks/pre-commit" ] || return 0',
    ):
        if marker not in detector:
            fail(f"root Git hook activation detector missing marker: {marker}")
    if "config core.hooksPath .githooks" in detector.replace(
        "echo \"Next: git config core.hooksPath .githooks\" >&2", ""
    ):
        fail("root validation must never write core.hooksPath")

    root_workflow = read(".github/workflows/ci.yml")
    if "sh scripts/check-agent-completion.sh --plans-only" not in root_workflow:
        fail("root CI must run the completion gate against the checked-out commit tree")
    generated_workflow = read("template/.github/workflows/project-agent-workflow.yml")
    for marker in (
        '      - ".githooks/**"',
        '      - ".github/hooks/**"',
        "sh .project-agent-workflow/scripts/check-agent-completion.sh --plans-only",
    ):
        if marker not in generated_workflow:
            fail(f"generated workflow missing completion-gate marker: {marker}")
    if generated_workflow.count('      - ".githooks/**"') != 2:
        fail("generated workflow must watch .githooks on both pull_request and push")
    if "core.hooksPath" in generated_workflow:
        fail("generated workflow must never write Git configuration")

    copier_yml = read("copier.yml")
    if copier_yml.count("core.hooksPath") != copier_yml.count("git config core.hooksPath .githooks"):
        fail("copier.yml must reference core.hooksPath only as the manual activation command")
    if "_message_after_copy:" not in copier_yml or "git config core.hooksPath .githooks" not in copier_yml:
        fail("copier.yml must document the manual Git hook activation command after copy")

    ownership = read("template/.project-agent-workflow/ownership.yaml")
    for marker in ("  - .githooks/pre-commit", "  - .github/hooks/plan-lifecycle.json"):
        if marker not in ownership:
            fail(f"Copier ownership does not reserve the completion-gate surface: {marker.strip()}")

    root_spec = read("docs/agent/SPEC_PLAN_WORKFLOW.md")
    generated_spec = read("template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md")
    for marker in (
        "## Completion Gate Boundaries",
        "## Separate Sessions",
        "Ending a conversation turn is not a completion claim",
        "git config core.hooksPath .githooks",
        "git commit --no-verify",
        "`.github/hooks/plan-lifecycle.json`",
        "`subagentStop`",
    ):
        if marker not in root_spec:
            fail(f"root plan-workflow specification missing completion-gate marker: {marker}")
        if marker not in generated_spec:
            fail(f"generated plan-workflow specification missing completion-gate marker: {marker}")
    if "lint-project-workflow.sh" in generated_spec:
        fail("generated plan-workflow specification must not claim the root-only activation detector")


def require_capability_delegate_skill() -> None:
    """Keep the new skill, bridge and versioned update distribution complete."""
    for relative in ("SKILL.md", "agents/openai.yaml", "references/worker-contract.md"):
        root_skill = read(f".codex/skills/capability-delegate/{relative}")
        managed = read(
            f"template/.project-agent-workflow/skills/capability-delegate/{relative}"
        ).replace(
            ".project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
            "references/orchestration.md",
        ).replace(".project-agent-workflow/", "")
        if root_skill != managed:
            fail(f"capability-delegate managed counterpart differs: {relative}")
    bridge = ".agents/skills/capability-delegate/SKILL.md"
    if f"  - {bridge}\n" not in read("template/.project-agent-workflow/ownership.yaml"):
        fail("Copier ownership does not reserve the capability-delegate bridge")
    if f'  - "/{bridge}"\n' not in read("copier.yml"):
        fail("copier.yml must preserve project-owned capability-delegate bridges before update writes")
    if read(f"template/{bridge}") != read(bridge).replace(
        ".codex/skills/", ".project-agent-workflow/skills/"
    ):
        fail("generated capability-delegate bridge differs from the root bridge")
    inventory = set(read(
        "tests/fixtures/orchestration/copier-update-source-inventory.txt"
    ).splitlines())
    for relative in (
        f"template/{bridge}",
        "template/.project-agent-workflow/skills/capability-delegate/SKILL.md",
        "template/.project-agent-workflow/skills/capability-delegate/agents/openai.yaml",
        "template/.project-agent-workflow/skills/capability-delegate/references/worker-contract.md",
        "template/.project-agent-workflow/docs/agent/capability-registry.json",
        "template/.project-agent-workflow/scripts/worker_backends.py",
        "template/.project-agent-workflow/scripts/opencode_go_backend.py",
        "template/.project-agent-workflow/scripts/run-read-only-worker.py",
        "template/docs/agent/opencode-go.json.jinja",
    ):
        if relative not in inventory:
            fail(f"versioned Copier update source lacks read-only delegation file: {relative}")


def require_session_observation_distribution() -> None:
    """Preserve project skill collisions and ship the managed summary dependency."""
    bridge = ".agents/skills/inspect-agent-session/SKILL.md"
    if f"  - {bridge}\n" not in read("template/.project-agent-workflow/ownership.yaml"):
        fail("Copier ownership must reserve the inspect-agent-session bridge")
    if f'  - "/{bridge}"\n' not in read("copier.yml"):
        fail("Copier must preserve an existing project-owned inspect-agent-session bridge")
    inventory = set(read(
        "tests/fixtures/orchestration/copier-update-source-inventory.txt"
    ).splitlines())
    for relative in (
        f"template/{bridge}",
        "template/.project-agent-workflow/skills/inspect-agent-session/SKILL.md",
        "template/.project-agent-workflow/skills/inspect-agent-session/agents/openai.yaml",
        "template/.project-agent-workflow/scripts/omp_session_observations.py",
        "template/.project-agent-workflow/scripts/execution_journal_observations.py",
        "template/.project-agent-workflow/scripts/summarize-agent-run.py",
        "template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md",
    ):
        if relative not in inventory:
            fail(f"versioned Copier update source lacks session inspection file: {relative}")


def require_native_request_frames() -> None:
    """Enforce plan439 inventory, byte parity and current fixture distribution."""
    root_path = "scripts/project_workflow/native_request_frames.py"
    template_path = "template/.project-agent-workflow/scripts/native_request_frames.py"
    test_path = "tests/validation_tools/native_request_frames.py"
    generated_path = ".project-agent-workflow/scripts/native_request_frames.py"
    for relative in (root_path, template_path, test_path):
        if SOURCE_REQUIRED.count(relative) != 1:
            fail(f"native request frame source inventory missing/duplicated: {relative}")
    if GENERATED_REQUIRED.count(generated_path) != 1:
        fail("native request frame generated inventory missing/duplicated")
    for relative in (root_path, template_path):
        if not (ROOT / relative).is_file():
            fail(f"native request frame module missing: {relative}")
    if (ROOT / root_path).read_bytes() != (ROOT / template_path).read_bytes():
        fail("native request frame root/template bytes differ")
    inventory = read("tests/fixtures/orchestration/copier-update-source-inventory.txt").splitlines()
    if inventory.count(template_path) != 1:
        fail("current Copier update fixture lacks native request frame distribution")
    registration = "from validation_tools.native_request_frames import NativeRequestFramesTest"
    if read("tests/test-validation-tools.py").splitlines().count(registration) != 1:
        fail("native request frame test domain must be registered exactly once")


def require_native_review_inputs() -> None:
    """Keep the optional producer, consumer tests and installed updates aligned."""
    test_path = "tests/validation_tools/native_review_inputs.py"
    if SOURCE_REQUIRED.count(test_path) != 1:
        fail(f"native review consumer test inventory missing/duplicated: {test_path}")
    inventory = read("tests/fixtures/orchestration/copier-update-source-inventory.txt").splitlines()
    for filename in ("native_review_inputs.py", "native_review_execution.py", "parent_authority.py"):
        root_path = "scripts/project_workflow/" + filename
        template_path = "template/.project-agent-workflow/scripts/" + filename
        for relative in (root_path, template_path):
            if SOURCE_REQUIRED.count(relative) != 1:
                fail(f"native review source inventory missing/duplicated: {relative}")
        if GENERATED_REQUIRED.count(".project-agent-workflow/scripts/" + filename) != 1:
            fail(f"native review generated inventory missing/duplicated: {filename}")
        root, template = ROOT / root_path, ROOT / template_path
        if root.read_bytes() != template.read_bytes() or (root.stat().st_mode & 0o111) != (template.stat().st_mode & 0o111):
            fail(f"native review root/template bytes or executable mode differ: {filename}")
        for relative in (root_path, template_path):
            if inventory.count(relative) != 1:
                fail(f"current Copier update fixture lacks a unique native review module: {relative}")
    for relative in (
                     "template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py",
                     "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
                     "template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md"):
        if inventory.count(relative) != 1:
            fail(f"current Copier update fixture lacks native review input consumer: {relative}")
    registration = "from validation_tools.native_review_inputs import NativeReviewInputsTest"
    if read("tests/test-validation-tools.py").splitlines().count(registration) != 1:
        fail("native review input test domain must be registered exactly once")


def require_publication_preflight() -> None:
    """Enforce delivered runtime bytes/modes and the paired operational rule."""
    inventory = read("tests/fixtures/orchestration/copier-update-source-inventory.txt").splitlines()
    pairs = (
        ("scripts/check-publication-preflight.py",
         "template/.project-agent-workflow/scripts/check-publication-preflight.py"),
        ("scripts/project_workflow/publication_preflight.py",
         "template/.project-agent-workflow/scripts/publication_preflight.py"),
        ("scripts/project_workflow/process_runtime.py",
         "template/.project-agent-workflow/scripts/process_runtime.py"),
    )
    for root_path, template_path in pairs:
        for relative in (root_path, template_path):
            if SOURCE_REQUIRED.count(relative) != 1:
                fail(f"publication preflight source inventory missing/duplicated: {relative}")
        generated = template_path.removeprefix("template/")
        if GENERATED_REQUIRED.count(generated) != 1 or inventory.count(template_path) != 1:
            fail(f"publication preflight installation/update inventory missing/duplicated: {generated}")
        root, template = ROOT / root_path, ROOT / template_path
        if root.read_bytes() != template.read_bytes() or (root.stat().st_mode & 0o111) != (template.stat().st_mode & 0o111):
            fail(f"publication preflight root/template bytes or executable mode differ: {root_path}")
        if root_path.endswith("check-publication-preflight.py") and not root.stat().st_mode & 0o111:
            fail("publication preflight entrypoint must be executable")
    if inventory.count("scripts/project_workflow/process_runtime.py") != 1:
        fail("source-side update validator process runtime must be in the update inventory")
    for path in ("tests/validation_tools/publication_preflight.py", "tests/validation_tools/process_runtime.py"):
        if SOURCE_REQUIRED.count(path) != 1:
            fail(f"local process consumer regression domain must be in the source inventory: {path}")
    heading = "## GitHub publication prerequisites\n"
    policies = (read("references/orchestration.md"),
                normalized_template_core("template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"))
    sections = []
    for text in policies:
        if text.count(heading) != 1:
            fail("publication prerequisite policy must have one complete root/generated section")
        sections.append(text.split(heading, 1)[1].split("\n## ", 1)[0])
    if sections[0] != sections[1]:
        fail("publication prerequisite root/generated policy differs after the existing path rewrite")

def require_pr_review_intake_alignment() -> None:
    """Keep the advisory intake tool and its evidence contract in both layouts."""
    for source, generated in (
        ("scripts/pr-review-intake.py", ".project-agent-workflow/scripts/pr-review-intake.py"),
        ("scripts/project_workflow/pr_review_intake.py", ".project-agent-workflow/scripts/pr_review_intake.py"),
        ("scripts/pr-review-repair.py", ".project-agent-workflow/scripts/pr-review-repair.py"),
        ("scripts/project_workflow/pr_review_repair.py", ".project-agent-workflow/scripts/pr_review_repair.py"),
        ("docs/agent/SPEC_PR_REVIEW_INTAKE.md", ".project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md"),
    ):
        counterpart = "template/" + generated
        if SOURCE_REQUIRED.count(source) != 1 or SOURCE_REQUIRED.count(counterpart) != 1:
            fail(f"PR review intake source inventory missing/duplicated: {source}")
        if GENERATED_REQUIRED.count(generated) != 1:
            fail(f"PR review intake generated inventory missing/duplicated: {generated}")
        root_file, template_file = ROOT / source, ROOT / counterpart
        if root_file.read_bytes() != template_file.read_bytes():
            fail(f"PR review intake root/template bytes differ: {source}")
        if stat.S_IMODE(root_file.stat().st_mode) != stat.S_IMODE(template_file.stat().st_mode):
            fail(f"PR review intake root/template modes differ: {source}")



def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--print-source-required":
        print("\n".join(SOURCE_REQUIRED))
        return 0
    if len(sys.argv) == 2 and sys.argv[1] == "--print-generated-required":
        print("\n".join(GENERATED_REQUIRED))
        return 0
    if len(sys.argv) == 2 and sys.argv[1] == "--print-source-shell":
        print("\n".join(SOURCE_SHELL_LINT))
        return 0
    if len(sys.argv) == 2 and sys.argv[1] == "--print-source-python":
        print("\n".join(SOURCE_PYTHON_COMPILE))
        return 0
    if len(sys.argv) == 3 and sys.argv[1] == "--print-expected-generated":
        print("\n".join(expected_generated_paths(parse_fixture(Path(sys.argv[2])))))
        return 0
    if len(sys.argv) > 1:
        fail(f"unknown arguments: {' '.join(sys.argv[1:])}")

    for rel in SOURCE_REQUIRED:
        if not (ROOT / rel).is_file():
            fail(f"missing required file: {rel}")

    copier_yml = read("copier.yml")
    for key in ("_subdirectory: template", "_templates_suffix: .jinja", "_answers_file: .copier-answers.yml"):
        if key not in copier_yml:
            fail(f"copier.yml missing {key}")
    for question in QUESTIONS:
        if not re.search(rf"^{re.escape(question)}:", copier_yml, re.MULTILINE):
            fail(f"copier.yml missing question: {question}")
    require_japanese_prompts(copier_yml)
    require_update_boundaries(copier_yml)
    require_validation_witness_copier_transition(copier_yml)
    require_bounded_copier_fixture()
    require_context_compression_boundary()
    require_review_turn_zero_contract()
    require_agent_profile_task()
    require_copier_documentation_contract()
    require_documented_release_version()
    require_ci_autofix_root_boundaries()
    require_generated_whitespace_range()
    require_python_lint_alignment()
    require_native_request_frames()
    require_native_review_inputs()
    require_publication_preflight()
    require_pr_review_intake_alignment()
    require_namespaced_reference_paths()
    require_mcp_execution_context_contract()
    require_browser_automation_contract()
    require_verify_copier_update_skill()
    require_natural_japanese_skill()
    require_capability_delegate_skill()
    require_session_observation_distribution()
    for question in REMOVED_LOCAL_WORKFLOW_QUESTIONS:
        if re.search(rf"^{re.escape(question)}:", copier_yml, re.MULTILINE):
            fail(f"copier.yml still prompts for local workflow question: {question}")
    for question in REMOVED_ACTIVATION_QUESTIONS:
        if re.search(rf"^{re.escape(question)}:", copier_yml, re.MULTILINE):
            fail(f"copier.yml still prompts for activation boolean: {question}")

    if (ROOT / "assets/templates").exists():
        fail("assets/templates must not exist; template/ is the source of truth")

    answers_template = read("template/[[ _copier_conf.answers_file ]].jinja")
    if "_copier_answers|to_nice_yaml" not in answers_template:
        fail("answers template must persist _copier_answers for future updates")

    require_sequential_worker()
    require_agent_model_profiles()
    require_fast_scoped_worker()
    require_evidence_synthesizer()
    require_referent_first_alignment()
    require_opencode_go_transport_alignment()
    require_worker_backend_alignment()
    require_typesafe_root_only()
    require_harness_evaluation_alignment()
    require_harness_profile_alignment()
    require_template_feedback_alignment()
    require_template_requirements_alignment()
    require_development_direction_alignment()
    require_decision_reuse_alignment()
    require_user_communication_alignment()
    require_git_retirement_alignment()
    require_parent_worktree_alignment()
    require_plan_workflow_alignment()
    require_active_index_grammar_alignment()
    require_plan_admission_alignment()
    require_sandboxed_plan_worker_alignment()
    require_orca_coordinator_alignment()
    require_hook_logging_parity()
    require_root_pre_tool_hardening()
    require_plan_standing_authorization_alignment()
    require_orchestration_policy_markers()
    require_shared_human_report_boundary()
    require_completion_gate_distribution()
    require_template_manifest_complete()

    fixture_answers: list[dict[str, str]] = []
    for fixture in sorted((ROOT / "tests/fixtures").glob("*.answers.yml")):
        answers = parse_fixture(fixture)
        require_valid_answers(answers, str(fixture), complete=True)
        fixture_answers.append(answers)
        obsolete = REMOVED_LOCAL_WORKFLOW_QUESTIONS & set(answers)
        if obsolete:
            fail(f"{fixture} still contains removed local workflow answers: {sorted(obsolete)}")
        obsolete_activation = REMOVED_ACTIVATION_QUESTIONS & set(answers)
        if obsolete_activation:
            fail(f"{fixture} still contains removed activation answers: {sorted(obsolete_activation)}")

    pairwise_answers = parse_pairwise_fixture(PAIRWISE_FIXTURE)
    for index, answers in enumerate(pairwise_answers, start=1):
        require_valid_answers(answers, f"{PAIRWISE_FIXTURE} row {index}", complete=False)
    require_pairwise_coverage([*fixture_answers, *pairwise_answers])

    print("copier template static check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
