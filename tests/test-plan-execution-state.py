#!/usr/bin/env python3
"""Tests for plan-level execution budgets and runner stop admission."""

from __future__ import annotations

from contextlib import chdir
import ast
import hashlib
import fcntl
import importlib.util
import json
import os
import re
import shutil
import select
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
STATE_SCRIPT = ROOT / "scripts/plan-execution-state.py"
# The update suite supplies the actual installed scripts. Consume this test-only
# input before unittest arguments; missing installed inputs never fall back.
INSTALLED_SCRIPTS = None
if "--installed-scripts" in sys.argv:
    argument = sys.argv.index("--installed-scripts")
    INSTALLED_SCRIPTS = Path(sys.argv[argument + 1])
    if not INSTALLED_SCRIPTS.is_absolute() or not INSTALLED_SCRIPTS.is_dir():
        raise ValueError("installed fixture scripts must be an existing absolute directory")
    del sys.argv[argument:argument + 2]
    STATE_SCRIPT = INSTALLED_SCRIPTS / "plan-execution-state.py"
GROUP_SCRIPT = ROOT / "scripts/parallel-plan-state.py"
RUNNER = ROOT / "scripts/run-sandboxed-plan-worker.py"
SCENARIOS = ROOT / "tests/fixtures/orchestration/plan-restructuring-scenarios.json"
HOLDOUT = ROOT / "tests/fixtures/orchestration/plan-restructuring-holdout.json"
SEQUENCING_SCENARIOS = ROOT / "tests/fixtures/orchestration/review-sequencing-scenarios.json"
SEQUENCING_HOLDOUT = ROOT / "tests/fixtures/orchestration/review-sequencing-holdout.json"
DIAGNOSIS_SCENARIOS = ROOT / "tests/fixtures/orchestration/failure-diagnosis-scenarios.json"


def load_state_module(script=STATE_SCRIPT):
    name = "plan_execution_state" if script == STATE_SCRIPT else "fixture_plan_execution_state"
    spec = importlib.util.spec_from_file_location(name, script)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load plan execution state module")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    with mock.patch.object(sys, "dont_write_bytecode", True):
        spec.loader.exec_module(module)
    return module


STATE_MODULE = load_state_module()
PLAN_STANDING_WORDS = "4回目のレビューまで、この計画の続行を承認する。"


def digest(value: str | bytes) -> str:
    data = value.encode() if isinstance(value, str) else value
    return "sha256:" + hashlib.sha256(data).hexdigest()


def canonical_digest(value: object) -> str:
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")))


def verdict_message(severities: list[str] | None = None) -> str:
    stated = ",".join(severities or []) or "none"
    return f"REVIEW-VERDICT: {stated}\nFindings follow.\n"


class PlanExecutionStateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary.name)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.repo, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=self.repo, check=True)
        (self.repo / ".git/info/exclude").write_text(".agent-logs/\n", encoding="utf-8")
        self.plan = self.repo / "docs/plan/active/001-test.md"
        self.plan.parent.mkdir(parents=True)
        self.plan.write_text(
            "status: in_progress\n"
            "task_types:\n  - template_workflow\n"
            "review_class: B\n"
            "human_design_required: no\n"
            "human_approval_status: not_required\n"
            "primary_invariant: one invariant\n"
            "write_scope:\n  - allowed.txt\n"
            "context_files:\n  - AGENTS.md\n"
            "required_specs:\n  - AGENTS.md\n"
            "validation:\n  - true\n  - git diff --check\n"
            "acceptance:\n  - Test acceptance.\n"
            "checked_summary_ja: fixture\n",
            encoding="utf-8",
        )
        self.child_plan = self.repo / "docs/plan/active/002-child.md"
        self.child_plan.write_text(
            "status: in_progress\n"
            "task_types:\n  - template_workflow\n"
            "review_class: B\n"
            "human_design_required: no\n"
            "human_approval_status: not_required\n"
            "implementation_risk: low\n"
            "implementation_ambiguity: low\n"
            "primary_invariant: child invariant\n"
            "write_scope:\n  - allowed.txt\n"
            "context_files:\n  - AGENTS.md\n"
            "required_specs:\n  - AGENTS.md\n"
            "validation:\n  - true\n"
            "acceptance:\n  - Test child acceptance.\n"
            "checked_summary_ja: child fixture\n",
            encoding="utf-8",
        )
        (self.repo / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n"
            "001\tdocs/plan/active/001-test.md\tin_progress\n"
            "002\tdocs/plan/active/002-child.md\tin_progress\n",
            encoding="utf-8",
        )
        (self.repo / "AGENTS.md").write_text("test policy\n", encoding="utf-8")
        (self.repo / "allowed.txt").write_text("original\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "plan"], cwd=self.repo, check=True)
        self.head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.state = self.base / "execution.json"
        self.lifecycle = self.base / "candidate-lifecycle.json"
        self.registry = self.base / "reviewer-registry.jsonl"
        self.continuation_registry = self.base / "epoch-registry.jsonl"
        self.review_manifests: dict[Path, Path] = {}
        self.run_cli("registry-init", "--output", str(self.registry), check=True)
        self.run_cli(
            "continuation-registry-init",
            "--output",
            str(self.continuation_registry),
            check=True,
        )
        self.run_cli("init", str(self.state), "--run-id", "run-1", "--plan", "docs/plan/active/001-test.md",
                 "--plan-digest", digest(self.plan.read_text()), "--source-head", self.head,
                 "--primary-invariant-digest", digest("one invariant"), "--lifecycle-state", str(self.lifecycle),
                 "--implementation-mode", "candidate", check=True)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def run_cli(self, *arguments: str, check: bool = False) -> subprocess.CompletedProcess[str]:
        command = list(arguments)
        if (
            command
            and command[0] in {"review", "checkpoint"}
            and "--reviewer-registry" not in command
        ):
            command.extend(["--reviewer-registry", str(self.registry)])
        if (
            command
            and command[0] in {"init", "start"}
            and "--predecessor-checkpoint" in command
            and "--reviewer-registry" not in command
        ):
            command.extend(["--reviewer-registry", str(self.registry)])
        return subprocess.run(
            [sys.executable, str(STATE_SCRIPT), *command], cwd=self.repo, check=check,
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

    def run_candidate_review(
        self,
        state: Path,
        lifecycle: Path,
        run_id: str,
        event_id: str,
        receipt: Path,
        manifest: Path,
        invariant: str,
        *,
        finding_severities: list[str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        candidate_digest = digest(manifest.read_bytes())
        target = f"sha256:{payload['patch_digest']}"
        worker_receipt_digest = digest(f"worker receipt:{candidate_digest}")
        receipt_payload = json.loads(receipt.read_text(encoding="utf-8"))
        receipt_payload["worker_receipt_digests"] = [worker_receipt_digest]
        packet = {
            key: receipt_payload[key]
            for key in (
                "plan_digest", "review_target_digest", "admitted_diff_digest",
                "worker_receipt_digests", "applicable_specification_digests",
            )
        }
        receipt_payload["packet_digest"] = STATE_MODULE.canonical_digest(packet)
        review_manifest = self.review_manifests[receipt]
        review_manifest_payload = json.loads(review_manifest.read_text(encoding="utf-8"))
        event_path = review_manifest.parent / review_manifest_payload["hook_event_log"]
        events = [
            json.loads(line) for line in event_path.read_text(encoding="utf-8").splitlines()
        ]
        events[-1]["payload"]["review_packet_digest"] = receipt_payload["packet_digest"]
        event_path.write_text(
            "".join(json.dumps(item, sort_keys=True) + "\n" for item in events),
            encoding="utf-8",
        )
        evidence_digest = digest(event_path.read_bytes())
        review_manifest_payload["resource_observations"]["evidence_digests"][
            "codex_hooks"
        ] = evidence_digest
        review_manifest.write_text(json.dumps(review_manifest_payload), encoding="utf-8")
        self.set_review_verdict(review_manifest, verdict_message(finding_severities))
        receipt_payload["inheritance_evidence_digest"] = evidence_digest
        receipt.write_text(json.dumps(receipt_payload), encoding="utf-8")
        identity = STATE_MODULE.review_candidate_identity_digest(
            payload["plan_execution_attempt_id"], candidate_digest, target
        )
        args = SimpleNamespace(
            state=str(state),
            run_id=run_id,
            event_id=event_id,
            implementation_mode="candidate",
            review_receipt=str(receipt),
            candidate_manifest=str(manifest),
            predecessor_state=None,
            predecessor_checkpoint=None,
            reviewer_registry=str(self.registry),
            invariant_digest=[invariant],
            finding_severity=finding_severities,
            lifecycle_state=str(lifecycle),
            elapsed_seconds=0.0,
            review_resource_manifest=str(self.review_manifests[receipt]),
        )
        try:
            with (
                mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
                mock.patch.object(
                    STATE_MODULE,
                    "candidate_review_identity",
                    return_value=(
                        target,
                        identity,
                        payload["plan_execution_attempt_id"],
                        candidate_digest,
                        [worker_receipt_digest],
                    ),
                ),
            ):
                STATE_MODULE.record_bounded_review(args)
        except (OSError, UnicodeError, STATE_MODULE.StateError) as exc:
            return subprocess.CompletedProcess([], 1, "", f"{exc}\n")
        return subprocess.CompletedProcess([], 0, "", "")

    def append_candidate_review_fixture(
        self,
        state: Path,
        lifecycle: Path,
        run_id: str,
        attempt_id: str,
        candidate_digest: str,
        patch_digest: str,
        invariant: str,
        *,
        label: str | None = None,
        finding_severities: list[str] | None = None,
    ) -> None:
        target = f"sha256:{patch_digest}"
        event_label = label or attempt_id
        STATE_MODULE.record_event(SimpleNamespace(
            state=str(state),
            run_id=run_id,
            event_id=f"fixture-review:{event_label}",
            event_type="parent_review",
            implementation_mode="candidate",
            invariant_digest=[invariant],
            finding_severity=finding_severities,
            independent_review_receipt_digest=digest(f"fixture-receipt:{event_label}"),
            repair_evidence_file=None,
            validation_report=None,
            diagnosis_evidence_file=None,
            candidate_lifecycle_digest=STATE_MODULE.review_candidate_identity_digest(
                attempt_id, candidate_digest, target
            ),
            review_target_digest=target,
            review_attempt_id=attempt_id,
            review_candidate_digest=candidate_digest,
            lifecycle_state=str(lifecycle),
            elapsed_seconds=0.0,
        ))

    def record(self, event_id: str, event_type: str, *extra: str, mode: str = "candidate") -> subprocess.CompletedProcess[str]:
        if event_type != "repair_classification" or not self.lifecycle.exists():
            self.lifecycle.write_text(event_id + "\n", encoding="utf-8")
        lifecycle_content = self.lifecycle.read_text(encoding="utf-8")
        return self.run_cli(
            "record", str(self.state), "--run-id", "run-1", "--event-id", event_id,
            "--event-type", event_type, "--implementation-mode", mode,
            "--candidate-lifecycle-digest", digest(lifecycle_content),
            "--lifecycle-state", str(self.lifecycle), *extra,
        )

    def payload(self) -> dict[str, object]:
        return json.loads(self.state.read_text(encoding="utf-8"))

    def resource_manifest(
        self,
        label: str,
        *,
        observed_session: bool = True,
        session: str = "source-session",
        review_packet_digest: str | None = None,
        inherited_turns: int = 0,
        final_message: str | None = "REVIEW-VERDICT: none\nNo findings.",
    ) -> Path:
        run_dir = self.repo / ".agent-logs" / label
        raw_dir = run_dir / "raw"
        raw_dir.mkdir(parents=True)
        event_path = raw_dir / "events.jsonl"
        event = {
            "schema_version": 1,
            "event": "SessionStart",
            "created_at": "2026-08-23T00:00:00Z",
            "cwd": str(self.repo),
            "payload": {"session_id": session} if observed_session else {},
        }
        events = [event]
        if review_packet_digest is not None:
            events.append({
                "schema_version": 1,
                "event": "ReviewPacketStart",
                "created_at": "2026-08-23T00:00:01Z",
                "cwd": str(self.repo),
                "payload": {
                    "session_id": session,
                    "hook_event_name": "ReviewPacketStart",
                    "review_packet_digest": review_packet_digest,
                    "inherited_turns": inherited_turns,
                },
            })
        event_path.write_text(
            "".join(json.dumps(item, sort_keys=True) + "\n" for item in events),
            encoding="utf-8",
        )
        evidence_digest = "sha256:" + hashlib.sha256(event_path.read_bytes()).hexdigest()
        transcript_digest = None
        if (
            review_packet_digest is not None
            and observed_session
            and final_message is not None
        ):
            transcript_digest = self.write_review_transcript(
                run_dir, label, session, final_message
            )
        (run_dir / "redaction-report.md").write_text(
            "# Redaction Report\n",
            encoding="utf-8",
        )
        metrics = {
            name: {
                "status": "not_observed",
                "value": None,
                "provenance": "not_observed",
            }
            for name in STATE_MODULE.RESOURCE_METRICS
        }
        metrics["tool_call_count"] = {
            "status": "observed",
            "value": 3,
            "provenance": "deterministic_proxy",
        }
        path = run_dir / "manifest.json"
        transcript_bound = transcript_digest is not None
        path.write_text(
            json.dumps(
                {
                    "run_id": label,
                    "created_at": "2026-08-23T00:00:00Z",
                    "task": "test resource evidence",
                    "plans": [],
                    "raw_logs": (
                        ["raw/events.jsonl", "raw/transcript.jsonl"]
                        if transcript_bound
                        else ["raw/events.jsonl"]
                    ),
                    "artifacts": [],
                    "compressed_outputs": [],
                    "redaction_report": "redaction-report.md",
                    "pinned": False,
                    "transcript_log": "raw/transcript.jsonl" if transcript_bound else None,
                    "hook_event_log": "raw/events.jsonl",
                    "coverage": {
                        "external_transcript": (
                            {
                                "present": True,
                                "path": "raw/transcript.jsonl",
                                "status": "present",
                                "redaction_status": "pending_review",
                            }
                            if transcript_bound
                            else {
                                "present": False,
                                "path": None,
                                "status": "missing",
                                "redaction_status": "not_applicable",
                            }
                        ),
                        "codex_hooks": {
                            "present": True,
                            "path": "raw/events.jsonl",
                            "status": "present",
                            "redaction_status": "automatic_redaction",
                        },
                    },
                    "missing_sources": [] if transcript_bound else ["external_transcript"],
                    "resource_observations": {
                        "schema_version": 1,
                        "root_session_identity": (
                            {"status": "observed", "digest": digest(session)}
                            if observed_session
                            else {"status": "not_observed", "digest": None}
                        ),
                        "evidence_digests": {
                            "external_transcript": transcript_digest,
                            "codex_hooks": evidence_digest,
                        },
                        "metrics": metrics,
                    }
                }
            ),
            encoding="utf-8",
        )
        return path

    def write_review_transcript(
        self,
        run_dir: Path,
        run_id: str,
        session: str,
        final_message: object,
        *,
        extra_records: list[dict[str, object]] | None = None,
        final_role: str = "assistant",
    ) -> str:
        def record(
            record_type: str, role: str, content: object, metadata: dict[str, object]
        ) -> dict[str, object]:
            return {
                "schema_version": 1,
                "record_type": record_type,
                "created_at": "2026-08-23T00:00:02Z",
                "run_id": run_id,
                "turn_id": "turn-1",
                "role": role,
                "content": content,
                "metadata": metadata,
            }

        records = [
            record("system_event", "system_event", "{}", {"session_id": session}),
            *(extra_records or []),
            record("message", final_role, final_message, {"payload_type": "message"}),
        ]
        transcript = run_dir / "raw/transcript.jsonl"
        transcript.write_text(
            "".join(json.dumps(item, sort_keys=True) + "\n" for item in records),
            encoding="utf-8",
        )
        return digest(transcript.read_bytes())

    def set_review_verdict(
        self,
        manifest: Path,
        final_message: object,
        *,
        extra_records: list[dict[str, object]] | None = None,
        final_role: str = "assistant",
    ) -> None:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        session = None
        for line in (manifest.parent / payload["hook_event_log"]).read_text(
            encoding="utf-8"
        ).splitlines():
            session = json.loads(line)["payload"].get("session_id") or session
        payload["resource_observations"]["evidence_digests"]["external_transcript"] = (
            self.write_review_transcript(
                manifest.parent,
                payload["run_id"],
                str(session),
                final_message,
                extra_records=extra_records,
                final_role=final_role,
            )
        )
        manifest.write_text(json.dumps(payload), encoding="utf-8")

    def unbind_review_transcript(self, manifest: Path) -> None:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        (manifest.parent / "raw/transcript.jsonl").unlink()
        payload["transcript_log"] = None
        payload["raw_logs"] = ["raw/events.jsonl"]
        payload["coverage"]["external_transcript"] = {
            "present": False,
            "path": None,
            "status": "missing",
            "redaction_status": "not_applicable",
        }
        payload["missing_sources"] = ["external_transcript"]
        payload["resource_observations"]["evidence_digests"]["external_transcript"] = None
        manifest.write_text(json.dumps(payload), encoding="utf-8")

    def set_receipt_verdict(self, receipt: Path, final_message: object) -> None:
        self.set_review_verdict(self.review_manifests[receipt], final_message)

    def test_resource_identity_must_match_bound_runtime_evidence(self) -> None:
        path = self.resource_manifest("forged-identity", session="observed-session")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["resource_observations"]["root_session_identity"]["digest"] = digest(
            "fabricated-session"
        )
        path.write_text(json.dumps(manifest), encoding="utf-8")

        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            self.assertRaisesRegex(
                STATE_MODULE.StateError,
                "does not match bound runtime evidence",
            ),
        ):
            STATE_MODULE.resource_observations_from_manifest(path)

    def test_resource_evidence_change_after_manifest_check_is_rejected(self) -> None:
        path = self.resource_manifest("changed-evidence", session="observed-session")
        event_path = path.parent / "raw/events.jsonl"

        def mutate_evidence(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
            event_path.write_text(
                event_path.read_text(encoding="utf-8")
                + json.dumps({"payload": {"session_id": "replacement-session"}})
                + "\n",
                encoding="utf-8",
            )
            return subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")

        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            mock.patch.object(STATE_MODULE.subprocess, "run", side_effect=mutate_evidence),
            self.assertRaisesRegex(
                STATE_MODULE.StateError,
                "evidence digest changed after manifest validation",
            ),
        ):
            STATE_MODULE.resource_observations_from_manifest(path)

    def review_receipt(
        self,
        label: str,
        plan_digest: str,
        *,
        round_value: int,
        inherited_turns: int = 0,
        reviewer_session: str | None = None,
        review_target: str | None = None,
        source_head: str | None = None,
    ) -> Path:
        target_digest = review_target or digest(
            subprocess.check_output(
                [
                    "git", "diff", "--binary", "--full-index",
                    source_head or self.head, "--", "allowed.txt",
                ],
                cwd=self.repo,
            )
        )
        packet = {
            "plan_digest": plan_digest,
            "review_target_digest": target_digest,
            "admitted_diff_digest": target_digest,
            "worker_receipt_digests": [],
            "applicable_specification_digests": [
                digest((self.repo / "AGENTS.md").read_bytes())
            ],
        }
        receipt = {
            "schema_version": 1,
            **packet,
            "reviewer_session_digest": digest(reviewer_session or label),
            "inherited_turns": inherited_turns,
            "inheritance_evidence": "observed",
            "inheritance_evidence_digest": "",
            "review_round": round_value,
            "packet_digest": STATE_MODULE.canonical_digest(packet),
        }
        review_manifest = self.resource_manifest(
            f"{label}-review-runtime",
            session=reviewer_session or label,
            review_packet_digest=receipt["packet_digest"],
            inherited_turns=inherited_turns,
        )
        review_manifest_payload = json.loads(review_manifest.read_text(encoding="utf-8"))
        receipt["inheritance_evidence_digest"] = review_manifest_payload[
            "resource_observations"
        ]["evidence_digests"]["codex_hooks"]
        path = self.base / f"{label}-review.json"
        path.write_text(json.dumps(receipt), encoding="utf-8")
        self.review_manifests[path] = review_manifest
        return path

    def rebind_review_runtime(self, receipt: Path) -> None:
        receipt_payload = json.loads(receipt.read_text(encoding="utf-8"))
        review_manifest = self.review_manifests[receipt]
        manifest_payload = json.loads(review_manifest.read_text(encoding="utf-8"))
        event_path = review_manifest.parent / manifest_payload["hook_event_log"]
        events = [
            json.loads(line) for line in event_path.read_text(encoding="utf-8").splitlines()
        ]
        events[-1]["payload"]["review_packet_digest"] = receipt_payload["packet_digest"]
        event_path.write_text(
            "".join(json.dumps(item, sort_keys=True) + "\n" for item in events),
            encoding="utf-8",
        )
        evidence_digest = digest(event_path.read_bytes())
        manifest_payload["resource_observations"]["evidence_digests"][
            "codex_hooks"
        ] = evidence_digest
        review_manifest.write_text(json.dumps(manifest_payload), encoding="utf-8")
        receipt_payload["inheritance_evidence_digest"] = evidence_digest
        receipt.write_text(json.dumps(receipt_payload), encoding="utf-8")

    def test_event_implementation_mode_must_match_ledger_mode(self) -> None:
        mismatched = self.record("wrong-mode", "elapsed_checkpoint", mode="parent_direct")
        self.assertNotEqual(mismatched.returncode, 0)
        self.assertIn("implementation mode differs", mismatched.stderr)
        self.assertEqual(self.payload()["events"], [])

    def test_lifecycle_bound_record_rejects_an_unbound_path(self) -> None:
        content = "candidate generation\n"
        self.lifecycle.write_text(content, encoding="utf-8")
        unbound = self.base / "unbound-lifecycle.json"
        unbound.write_text(content, encoding="utf-8")
        before = self.state.read_bytes()
        rejected = self.run_cli(
            "record", str(self.state), "--run-id", "run-1",
            "--event-id", "unbound-generation",
            "--event-type", "candidate_generation",
            "--implementation-mode", "candidate",
            "--candidate-lifecycle-digest", digest(content),
            "--lifecycle-state", str(unbound),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("candidate lifecycle identity mismatch", rejected.stderr)
        self.assertEqual(self.state.read_bytes(), before)

        state, lifecycle, run_id = self.initialize_execution(
            "unbound-parent-lifecycle", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text(
            "unbound parent lifecycle\n", encoding="utf-8"
        )
        lifecycle_digest = self.materialize_parent_direct_lifecycle(state, lifecycle)
        unbound_parent = self.base / "unbound-parent.json"
        unbound_parent.write_bytes(lifecycle.read_bytes())
        parent_before = state.read_bytes()
        parent_rejected = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "unbound-parent-validation",
            "--event-type", "focused_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(unbound_parent),
        )
        self.assertNotEqual(parent_rejected.returncode, 0)
        self.assertIn("candidate lifecycle identity mismatch", parent_rejected.stderr)
        self.assertEqual(state.read_bytes(), parent_before)

    def test_parent_direct_review_materializes_bound_lifecycle_for_all_gates(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "materialized-parent-lifecycle", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text(
            "materialized parent lifecycle\n", encoding="utf-8"
        )
        payload = STATE_MODULE.read_state(state)
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            _target, lifecycle_digest, expected = (
                STATE_MODULE.parent_direct_review_identity(payload)
            )
        self.assertFalse(lifecycle.exists())
        before = state.read_bytes()
        missing = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "parent-authoritative",
            "--event-type", "authoritative_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("parent-direct lifecycle state", missing.stderr)
        self.assertEqual(state.read_bytes(), before)
        self.assertFalse(lifecycle.exists())

        receipt = self.review_receipt(
            "materialized-parent-lifecycle",
            digest(self.plan.read_text()),
            round_value=1,
        )
        unbound_lifecycle = self.base / "unbound-review-lifecycle.json"
        registry_before = self.registry.read_bytes()
        rejected_review = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "unbound-parent-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(unbound_lifecycle),
        )
        self.assertNotEqual(rejected_review.returncode, 0)
        self.assertIn("candidate lifecycle identity mismatch", rejected_review.stderr)
        self.assertEqual(self.registry.read_bytes(), registry_before)
        self.assertEqual(state.read_bytes(), before)
        self.assertFalse(unbound_lifecycle.exists())
        reviewed = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "materialized-parent-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        self.assertEqual(lifecycle.read_bytes(), expected)
        self.assertEqual(stat.S_IMODE(lifecycle.stat().st_mode), 0o600)
        recorded = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "parent-authoritative",
            "--event-type", "authoritative_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)

        base_args = {
            "run_id": run_id,
            "plan": None,
            "group_permit": None,
            "group_state": None,
            "lifecycle_state": str(lifecycle),
            "open_attempt_id": None,
        }
        active = STATE_MODULE.read_state(state)
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            for operation in ("execution", "completion", "archive"):
                STATE_MODULE.check_gate_locked(
                    SimpleNamespace(operation=operation, **base_args), active
                )
            repair = json.loads(json.dumps(active))
            repair["state"] = "repair_required"
            STATE_MODULE.check_gate_locked(
                SimpleNamespace(operation="repair_plan", **base_args), repair
            )
            descope = json.loads(json.dumps(active))
            descope["state"] = "descope_required"
            STATE_MODULE.check_gate_locked(
                SimpleNamespace(operation="descope_plan", **base_args), descope
            )

        before_lifecycle = lifecycle.read_bytes()
        (self.repo / "allowed.txt").write_text(
            "changed after lifecycle recording\n", encoding="utf-8"
        )
        changed = self.run_cli(
            "check", str(state), "--run-id", run_id,
            "--operation", "completion",
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(changed.returncode, 0, changed.stderr)
        self.assertEqual(lifecycle.read_bytes(), before_lifecycle)

        lifecycle.write_text("legacy lifecycle bytes\n", encoding="utf-8")
        self.assertEqual(STATE_MODULE.read_state(state)["run_id"], run_id)

    def test_rejected_parent_direct_record_preserves_the_bound_lifecycle(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "rejected-parent-record",
            mode="parent_direct",
            require_preflight=True,
        )
        target = self.repo / "allowed.txt"
        target.write_text("first parent target\n", encoding="utf-8")
        first_digest = self.materialize_parent_direct_lifecycle(state, lifecycle)
        before = lifecycle.read_bytes()
        target.write_text("second parent target\n", encoding="utf-8")
        rejected = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "stale-parent-validation",
            "--event-type", "focused_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", first_digest,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("parent-direct lifecycle content digest mismatch", rejected.stderr)
        self.assertEqual(lifecycle.read_bytes(), before)

        payload = STATE_MODULE.read_state(state)
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            _target, stale_identity, stale_bytes = (
                STATE_MODULE.parent_direct_review_identity(payload)
            )
        target.write_text("third parent target\n", encoding="utf-8")
        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            self.assertRaisesRegex(
                STATE_MODULE.StateError,
                "diff changed before lifecycle publication",
            ),
        ):
            STATE_MODULE.materialize_parent_direct_lifecycle(
                payload,
                lifecycle,
                expected_identity=stale_identity,
                expected=stale_bytes,
                allow_update=True,
            )
        self.assertEqual(lifecycle.read_bytes(), before)

    def test_rejected_parent_direct_preflight_and_review_preserve_lifecycle(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "rejected-parent-preflight", mode="parent_direct", require_preflight=True
        )
        target = self.repo / "allowed.txt"
        target.write_text("first parent target\n", encoding="utf-8")
        payload = STATE_MODULE.read_state(state)
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            review_target, review_identity, _raw = (
                STATE_MODULE.parent_direct_review_identity(payload)
            )
            specifications = STATE_MODULE.applicable_specification_digests(payload)
        self.materialize_parent_direct_lifecycle(state, lifecycle)
        before = lifecycle.read_bytes()
        evidence = self.base / "stale-parent-preflight.json"
        evidence.write_text(json.dumps({
            "schema_version": 1,
            "plan_digest": payload["plan_digest"],
            "review_target_digest": review_target,
            "review_identity_digest": review_identity,
            "applicable_specification_digests": specifications,
            "cases": [{
                "id": "stale-parent-preflight",
                "result": "passed",
                "evidence_digest": digest("stale preflight evidence"),
            }],
        }))
        evidence.chmod(0o600)
        receipt = self.review_receipt(
            "stale-parent-review",
            payload["plan_digest"],
            round_value=1,
        )
        target.write_text("second parent target\n", encoding="utf-8")

        preflight = self.run_cli(
            "preflight", str(state), "--run-id", run_id,
            "--event-id", "stale-parent-preflight",
            "--implementation-mode", "parent_direct",
            "--preflight-evidence", str(evidence),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(preflight.returncode, 0)
        self.assertIn("differs from the current review target", preflight.stderr)
        self.assertEqual(lifecycle.read_bytes(), before)

        review = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "stale-parent-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(review.returncode, 0)
        self.assertEqual(lifecycle.read_bytes(), before)

    def test_stopped_parent_direct_ledger_recovers_legacy_registry_digest(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "legacy-parent-recovery", mode="parent_direct", require_preflight=True
        )
        (self.repo / "allowed.txt").write_text(
            "legacy parent recovery\n", encoding="utf-8"
        )
        reviewed = self.staged_parent_review_fixture(
            state, lifecycle, "legacy-parent-review"
        )
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        payload = STATE_MODULE.read_state(state)
        review_digest = payload["events"][-1]["candidate_lifecycle_digest"]
        registry = STATE_MODULE.read_continuation_registry(self.continuation_registry)
        consumed = {
            "record_type": "continuation_consumed",
            "schema_version": STATE_MODULE.CONTINUATION_REGISTRY_SCHEMA_VERSION,
            "sequence": 1,
            "registry_id": registry["header"]["registry_id"],
            "plan_digest": payload["plan_digest"],
            "predecessor_state_digest": digest("legacy predecessor state"),
            "predecessor_run_id": "legacy-predecessor",
            "predecessor_genesis_digest": digest("legacy predecessor genesis"),
            "predecessor_event_chain_digest": digest("legacy predecessor leaf"),
            "authorization_digest": digest("legacy authorization"),
            "child_run_id": run_id,
            "child_state_path_digest": digest(str(state.absolute())),
            "child_genesis_digest": payload["genesis_digest"],
            "previous_event_digest": registry["event_chain_digest"],
            "event_digest": "",
        }
        consumed["event_digest"] = STATE_MODULE.canonical_digest(
            {key: consumed[key] for key in consumed if key != "event_digest"}
        )
        with self.continuation_registry.open("ab") as handle:
            handle.write(STATE_MODULE.canonical_registry_record(consumed))
        STATE_MODULE.read_continuation_registry(self.continuation_registry)
        continuation_digest = digest(self.continuation_registry.read_bytes())
        legacy_event = STATE_MODULE.empty_execution_event(
            payload,
            event_id="legacy-lifecycle-record",
            event_type="elapsed_checkpoint",
            candidate_lifecycle_digest=continuation_digest,
        )
        legacy_event["event_digest"] = STATE_MODULE.canonical_digest(
            {key: legacy_event[key] for key in legacy_event if key != "event_digest"}
        )
        payload["events"].append(legacy_event)
        payload["last_monotonic_ns"] = legacy_event["monotonic_ns"]
        payload["event_chain_digest"] = legacy_event["event_digest"]
        for key, value in STATE_MODULE.derive_summary(payload["events"]).items():
            payload[key] = value
        STATE_MODULE.validate_state(payload)
        STATE_MODULE.atomic_write(state, payload)
        stopped = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "legacy-parent-stop",
            "--event-type", "scope_drift",
            "--implementation-mode", "parent_direct",
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(stopped.returncode, 0, stopped.stderr)
        before_ledger = state.read_bytes()
        lifecycle.unlink()

        recovered = self.run_cli(
            "recover-parent-direct-lifecycle", str(state),
            "--run-id", run_id,
            "--lifecycle-state", str(lifecycle),
            "--continuation-registry", str(self.continuation_registry),
        )
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        report = json.loads(recovered.stdout)
        self.assertFalse(report["ledger_rewritten"])
        self.assertEqual(report["recovered_lifecycle_digest"], continuation_digest)
        self.assertEqual(lifecycle.read_bytes(), self.continuation_registry.read_bytes())
        self.assertEqual(state.read_bytes(), before_ledger)

        active = STATE_MODULE.read_state(state)
        active["state"] = "active"
        active["replan_reason_codes"] = []
        self.assertEqual(
            STATE_MODULE.latest_parent_direct_review_digest(active), review_digest
        )
        args = SimpleNamespace(
            run_id=run_id,
            operation="completion",
            plan=None,
            group_permit=None,
            group_state=None,
            lifecycle_state=str(lifecycle),
            open_attempt_id=None,
        )
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            STATE_MODULE.check_gate_locked(args, active)

    def test_legacy_parent_direct_gate_accepts_digest_bound_opaque_lifecycle(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "legacy-opaque-lifecycle", mode="parent_direct"
        )
        raw = b"x" * (STATE_MODULE.MAX_BYTES + 1)
        lifecycle.write_bytes(raw)
        payload = STATE_MODULE.read_state(state)
        event = STATE_MODULE.empty_execution_event(
            payload,
            event_id="legacy-opaque-record",
            event_type="elapsed_checkpoint",
            candidate_lifecycle_digest=digest(raw),
        )
        event["event_digest"] = STATE_MODULE.canonical_digest(
            {key: event[key] for key in event if key != "event_digest"}
        )
        payload["events"].append(event)
        payload["last_monotonic_ns"] = event["monotonic_ns"]
        payload["event_chain_digest"] = event["event_digest"]
        for key, value in STATE_MODULE.derive_summary(payload["events"]).items():
            payload[key] = value
        STATE_MODULE.validate_state(payload)
        args = SimpleNamespace(
            run_id=run_id,
            plan=None,
            group_permit=None,
            group_state=None,
            lifecycle_state=str(lifecycle),
            open_attempt_id=None,
        )
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            for operation in ("completion", "archive"):
                args.operation = operation
                STATE_MODULE.check_gate_locked(args, payload)

    def test_legacy_parent_direct_record_accepts_digest_bound_opaque_lifecycle(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "legacy-opaque-record", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text(
            "legacy opaque record\n", encoding="utf-8"
        )
        lifecycle.write_text("historical opaque lifecycle\n", encoding="utf-8")
        recorded = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "legacy-opaque-validation",
            "--event-type", "focused_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", digest(lifecycle.read_bytes()),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)

    def test_legacy_opaque_review_rejects_before_reviewer_admission(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "legacy-opaque-review", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text(
            "legacy opaque review\n", encoding="utf-8"
        )
        lifecycle.write_text("historical opaque lifecycle\n", encoding="utf-8")
        receipt = self.review_receipt(
            "legacy-opaque-review",
            digest(self.plan.read_text()),
            round_value=1,
        )
        registry_before = self.registry.read_bytes()
        rejected = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "legacy-opaque-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("invalid JSON", rejected.stderr)
        self.assertEqual(self.registry.read_bytes(), registry_before)

    def test_legacy_parent_direct_gate_does_not_reinterpret_canonical_json(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "legacy-canonical-looking-lifecycle", mode="parent_direct"
        )
        raw = STATE_MODULE.parent_direct_lifecycle_bytes({
            "implementation_mode": "parent_direct",
            "source_head": self.head,
            "admitted_diff_digest": digest("historical opaque bytes"),
        })
        lifecycle.write_bytes(raw)
        payload = STATE_MODULE.read_state(state)
        event = STATE_MODULE.empty_execution_event(
            payload,
            event_id="legacy-canonical-looking-record",
            event_type="elapsed_checkpoint",
            candidate_lifecycle_digest=digest(raw),
        )
        event["event_digest"] = STATE_MODULE.canonical_digest(
            {key: event[key] for key in event if key != "event_digest"}
        )
        payload["events"].append(event)
        payload["last_monotonic_ns"] = event["monotonic_ns"]
        payload["event_chain_digest"] = event["event_digest"]
        for key, value in STATE_MODULE.derive_summary(payload["events"]).items():
            payload[key] = value
        STATE_MODULE.validate_state(payload)
        args = SimpleNamespace(
            run_id=run_id,
            operation="completion",
            plan=None,
            group_permit=None,
            group_state=None,
            lifecycle_state=str(lifecycle),
            open_attempt_id=None,
        )
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            STATE_MODULE.check_gate_locked(args, payload)

    def test_parent_direct_lifecycle_parsers_wrap_plain_value_errors(self) -> None:
        state, _lifecycle, _run_id = self.initialize_execution(
            "lifecycle-large-integer", mode="parent_direct"
        )
        payload = STATE_MODULE.read_state(state)
        old_limit = sys.get_int_max_str_digits()
        try:
            sys.set_int_max_str_digits(640)
            oversized_integer = b"9" * 700
            current = (
                b'{"admitted_diff_digest":'
                + oversized_integer
                + b',"implementation_mode":"parent_direct","source_head":"'
                + self.head.encode()
                + b'"}'
            )
            legacy = b'{"registry_id":' + oversized_integer + b"}\n"
            with self.assertRaisesRegex(STATE_MODULE.StateError, "invalid JSON"):
                STATE_MODULE.validate_parent_direct_lifecycle(current, payload)
            with self.assertRaisesRegex(STATE_MODULE.StateError, "invalid JSON"):
                STATE_MODULE.validate_legacy_parent_direct_lifecycle(legacy, payload)
        finally:
            sys.set_int_max_str_digits(old_limit)

    def test_epoch_completion_requires_formal_review_without_lifecycle_events(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "epoch-no-lifecycle-review", mode="parent_direct", require_preflight=True
        )
        rejected = self.run_cli(
            "check", str(state), "--run-id", run_id,
            "--operation", "completion",
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("lacks a matching recorded formal review", rejected.stderr)

    def test_parent_direct_completion_requires_review_of_the_current_diff(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "current-review-gate", mode="parent_direct", require_preflight=True
        )
        target = self.repo / "allowed.txt"
        target.write_text("reviewed target\n", encoding="utf-8")
        reviewed = self.staged_parent_review_fixture(
            state, lifecycle, "current-review-a"
        )
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)

        target.write_text("preflight-only target\n", encoding="utf-8")
        payload = STATE_MODULE.read_state(state)
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            review_target, review_identity, _raw = (
                STATE_MODULE.parent_direct_review_identity(payload)
            )
            specifications = STATE_MODULE.applicable_specification_digests(payload)
        evidence = self.base / "current-review-b-preflight.json"
        evidence.write_text(json.dumps({
            "schema_version": 1,
            "plan_digest": payload["plan_digest"],
            "review_target_digest": review_target,
            "review_identity_digest": review_identity,
            "applicable_specification_digests": specifications,
            "cases": [{
                "id": "current-review-b",
                "result": "passed",
                "evidence_digest": digest("current review b"),
            }],
        }))
        evidence.chmod(0o600)
        preflight = self.run_cli(
            "preflight", str(state), "--run-id", run_id,
            "--event-id", "current-review-b-preflight",
            "--implementation-mode", "parent_direct",
            "--preflight-evidence", str(evidence),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(preflight.returncode, 0, preflight.stderr)
        rejected = self.run_cli(
            "check", str(state), "--run-id", run_id,
            "--operation", "completion",
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("lacks a matching recorded formal review", rejected.stderr)

    def test_session_checkpoint_requires_a_different_observed_root_and_is_claimed_once(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("checkpoint", mode="parent_direct")
        (self.repo / "allowed.txt").write_text("checkpoint candidate\n", encoding="utf-8")
        lifecycle_digest = self.materialize_parent_direct_lifecycle(state, lifecycle)
        recorded = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "authoritative", "--event-type", "authoritative_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        review = self.review_receipt(
            "checkpoint-review", digest(self.plan.read_text()), round_value=1
        )
        reviewed = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "checkpoint-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(review),
            "--review-resource-manifest", str(self.review_manifests[review]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "checkpoint candidate"], cwd=self.repo, check=True)
        checked_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        checkpoint = self.base / "session-checkpoint.json"
        created = self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(checkpoint), "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("checkpoint")),
            "--review-receipt", str(review),
        )
        self.assertEqual(created.returncode, 0, created.stderr)
        self.assertEqual(
            self.run_cli(
                "verify-checkpoint", str(checkpoint), "--state", str(state)
            ).returncode,
            0,
        )
        duplicate = self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(self.base / "duplicate-checkpoint.json"),
            "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("duplicate-checkpoint")),
            "--review-receipt", str(review),
        )
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertIn("already emitted", duplicate.stderr)

        same_state = self.base / "same-session.json"
        same = self.run_cli(
            "init", str(same_state), "--run-id", "same-session",
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--plan-digest", digest(self.child_plan.read_text()),
            "--source-head", checked_head,
            "--primary-invariant-digest", digest("child invariant"),
            "--lifecycle-state", str(self.base / "same-lifecycle.json"),
            "--implementation-mode", "candidate",
            "--predecessor-state", str(state),
            "--predecessor-checkpoint", str(checkpoint),
            "--root-session-manifest", str(
                self.resource_manifest("same-session", session="source-session")
            ),
        )
        self.assertNotEqual(same.returncode, 0)
        self.assertIn("cannot start in the checkpointed root session", same.stderr)

        child_state = self.base / "fresh-session.json"
        child_lifecycle = self.base / "fresh-lifecycle.json"
        fresh = self.run_cli(
            "init", str(child_state), "--run-id", "fresh-session",
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--plan-digest", digest(self.child_plan.read_text()),
            "--source-head", checked_head,
            "--primary-invariant-digest", digest("child invariant"),
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
            "--predecessor-state", str(state),
            "--predecessor-checkpoint", str(checkpoint),
            "--root-session-manifest", str(
                self.resource_manifest("different-session", session="different-session")
            ),
        )
        self.assertEqual(fresh.returncode, 0, fresh.stderr)
        child_payload = json.loads(child_state.read_text(encoding="utf-8"))
        original_checkpoint = STATE_MODULE.read_session_checkpoint(checkpoint)
        STATE_MODULE.require_claimed_session_checkpoint(
            original_checkpoint,
            state,
            child_payload,
        )
        STATE_MODULE.append_checkpoint_event(
            child_payload,
            event_type="session_checkpoint_emitted",
            checkpoint=original_checkpoint,
        )
        STATE_MODULE.append_checkpoint_event(
            child_payload,
            event_type="session_checkpoint_claimed",
            checkpoint=original_checkpoint,
            successor={
                "run_id": "grandchild",
                "plan_digest": digest("grandchild plan"),
                "source_head": checked_head,
                "primary_invariant_digest": digest("grandchild invariant"),
                "genesis_digest": digest("grandchild genesis"),
            },
        )
        STATE_MODULE.validate_state(child_payload)
        alternate_registry = self.base / "alternate-registry.jsonl"
        self.run_cli("registry-init", "--output", str(alternate_registry), check=True)
        (self.repo / "allowed.txt").write_text("child review\n", encoding="utf-8")
        child_review = self.review_receipt(
            "child-without-checkpoint",
            digest(self.child_plan.read_text()),
            round_value=1,
            source_head=checked_head,
        )
        switched = self.run_cli(
            "review", str(child_state), "--run-id", "fresh-session",
            "--event-id", "child-without-checkpoint",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(child_review),
            "--review-resource-manifest", str(self.review_manifests[child_review]),
            "--reviewer-registry", str(alternate_registry),
            "--invariant-digest", digest("child invariant"),
            "--lifecycle-state", str(child_lifecycle),
        )
        self.assertNotEqual(switched.returncode, 0)
        self.assertIn("requires the predecessor state and session checkpoint", switched.stderr)
        (self.repo / "allowed.txt").write_text("checkpoint candidate\n", encoding="utf-8")
        forged_checkpoint = json.loads(checkpoint.read_text(encoding="utf-8"))
        forged_checkpoint["reviewer_registry"] = STATE_MODULE.reviewer_registry_reference(
            STATE_MODULE.read_reviewer_registry(alternate_registry)
        )
        forged_checkpoint["checkpoint_digest"] = STATE_MODULE.checkpoint_payload_digest(
            forged_checkpoint
        )
        with self.assertRaisesRegex(
            STATE_MODULE.StateError,
            "not claimed by this execution",
        ):
            STATE_MODULE.require_claimed_session_checkpoint(
                forged_checkpoint,
                state,
                child_payload,
            )

        replay = self.run_cli(
            "init", str(self.base / "replay.json"), "--run-id", "replay-session",
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--plan-digest", digest(self.child_plan.read_text()),
            "--source-head", checked_head,
            "--primary-invariant-digest", digest("child invariant"),
            "--lifecycle-state", str(self.base / "replay-lifecycle.json"),
            "--implementation-mode", "candidate",
            "--predecessor-state", str(state),
            "--predecessor-checkpoint", str(checkpoint),
            "--root-session-manifest", str(
                self.resource_manifest("third-session", session="third-session")
            ),
        )
        self.assertNotEqual(replay.returncode, 0)
        self.assertIn("already claimed", replay.stderr)

    def test_not_observed_checkpoint_and_proxy_token_claim_fail_closed(self) -> None:
        observations = json.loads(
            self.resource_manifest("invalid-proxy", observed_session=False).read_text()
        )["resource_observations"]
        observations["metrics"]["provider_input_tokens"] = {
            "status": "observed",
            "value": 10,
            "provenance": "deterministic_proxy",
        }
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.validate_resource_observations(observations)

        state, lifecycle, run_id = self.initialize_execution("unobserved", mode="parent_direct")
        (self.repo / "allowed.txt").write_text("unobserved candidate\n", encoding="utf-8")
        lifecycle_digest = self.materialize_parent_direct_lifecycle(state, lifecycle)
        self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "authoritative", "--event-type", "authoritative_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
            check=True,
        )
        review = self.review_receipt(
            "unobserved-review", digest(self.plan.read_text()), round_value=1
        )
        self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "unobserved-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(review),
            "--review-resource-manifest", str(self.review_manifests[review]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
            check=True,
        )
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "unobserved candidate"], cwd=self.repo, check=True)
        checked_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        checkpoint = self.base / "unobserved-checkpoint.json"
        self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(checkpoint), "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("unobserved", observed_session=False)),
            "--review-receipt", str(review),
            check=True,
        )
        child = self.run_cli(
            "init", str(self.base / "blocked-child.json"), "--run-id", "blocked-child",
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--plan-digest", digest(self.child_plan.read_text()),
            "--source-head", checked_head,
            "--primary-invariant-digest", digest("child invariant"),
            "--lifecycle-state", str(self.base / "blocked-lifecycle.json"),
            "--implementation-mode", "candidate",
            "--predecessor-state", str(state),
            "--predecessor-checkpoint", str(checkpoint),
            "--root-session-manifest", str(
                self.resource_manifest("blocked-session", session="different-session")
            ),
        )
        self.assertNotEqual(child.returncode, 0)
        self.assertIn("predecessor root-session identity is not observed", child.stderr)

    def test_bounded_review_requires_zero_inheritance_and_two_round_budget(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("bounded-review", mode="parent_direct")
        (self.repo / "allowed.txt").write_text("bounded candidate\n", encoding="utf-8")
        plan_digest = digest(self.plan.read_text())
        invariant = digest("one invariant")
        bad = self.review_receipt(
            "full-history", plan_digest, round_value=1, inherited_turns=4
        )
        rejected = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "bad-review", "--implementation-mode", "parent_direct",
            "--review-receipt", str(bad), "--invariant-digest", invariant,
            "--review-resource-manifest", str(self.review_manifests[bad]),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("zero inherited turns", rejected.stderr)

        for round_value in (1, 2):
            receipt = self.review_receipt(
                f"review-{round_value}", plan_digest, round_value=round_value
            )
            accepted = self.run_cli(
                "review", str(state), "--run-id", run_id,
                "--event-id", f"review-{round_value}",
                "--implementation-mode", "parent_direct",
                "--review-receipt", str(receipt), "--invariant-digest", invariant,
                "--review-resource-manifest", str(self.review_manifests[receipt]),
                "--lifecycle-state", str(lifecycle),
            )
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
        third = self.review_receipt("review-3", plan_digest, round_value=2)
        exhausted = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "review-3", "--implementation-mode", "parent_direct",
            "--review-receipt", str(third), "--invariant-digest", invariant,
            "--review-resource-manifest", str(self.review_manifests[third]),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(exhausted.returncode, 0)
        self.assertIn("one initial review and one bounded rereview", exhausted.stderr)

        next_candidate = self.review_receipt(
            "next-candidate", plan_digest, round_value=1, review_target=digest("next-target")
        )
        restarted = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "next-candidate-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(next_candidate), "--invariant-digest", invariant,
            "--review-resource-manifest", str(self.review_manifests[next_candidate]),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(restarted.returncode, 0)
        self.assertIn("differs from the admitted candidate diff", restarted.stderr)

    def test_group_review_spends_budget_after_reviewer_admission(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "group-review-order", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text(
            "group review order\n", encoding="utf-8"
        )
        receipt = self.review_receipt(
            "group-review-order",
            digest(self.plan.read_text()),
            round_value=1,
        )
        order: list[str] = []
        args = SimpleNamespace(
            state=str(state),
            run_id=run_id,
            event_id="group-review-order",
            implementation_mode="parent_direct",
            review_receipt=str(receipt),
            review_resource_manifest=str(self.review_manifests[receipt]),
            candidate_manifest=None,
            predecessor_state=None,
            predecessor_checkpoint=None,
            reviewer_registry=str(self.registry),
            invariant_digest=[digest("one invariant")],
            finding_severity=[],
            lifecycle_state=str(lifecycle),
            elapsed_seconds=0.0,
            group_state="group-state.json",
        )
        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            mock.patch.object(
                STATE_MODULE,
                "admit_reviewer_session",
                side_effect=lambda *args, **kwargs: order.append("admit"),
            ),
            mock.patch.object(
                STATE_MODULE,
                "spend_group_member_review",
                side_effect=lambda args: order.append(
                    f"spend:{args.group_state}"
                ),
            ),
        ):
            STATE_MODULE.record_bounded_review(args)
        self.assertEqual(order, ["admit", "spend:group-state.json"])

    def bounded_verdict_review(self, label: str) -> tuple[Path, Path, str, Path]:
        state, lifecycle, run_id = self.initialize_execution(label, mode="parent_direct")
        (self.repo / "allowed.txt").write_text(f"{label}\n", encoding="utf-8")
        receipt = self.review_receipt(label, digest(self.plan.read_text()), round_value=1)
        return state, lifecycle, run_id, receipt

    def run_verdict_review(
        self, state: Path, lifecycle: Path, run_id: str, receipt: Path,
        severities: list[str],
    ) -> subprocess.CompletedProcess[str]:
        arguments = [
            "review", str(state), "--run-id", run_id,
            "--event-id", f"{run_id}-review", "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        ]
        for severity in severities:
            arguments.extend(("--finding-severity", severity))
        return self.run_cli(*arguments)

    def test_bounded_review_records_the_severities_the_bound_verdict_states(self) -> None:
        cases = (
            ("verdict-none", "REVIEW-VERDICT: none\nNo findings.", []),
            ("verdict-high-low", "\n\nREVIEW-VERDICT: High,Low\nHigh | a.py:1 | x", ["Low", "High"]),
            ("verdict-medium", "REVIEW-VERDICT: Medium", ["Medium"]),
            ("verdict-all", "REVIEW-VERDICT: High,Medium,Low\n", ["High", "Medium", "Low"]),
        )
        for label, message, severities in cases:
            with self.subTest(case=label):
                state, lifecycle, run_id, receipt = self.bounded_verdict_review(label)
                self.set_receipt_verdict(receipt, message)
                result = self.run_verdict_review(state, lifecycle, run_id, receipt, severities)
                self.assertEqual(result.returncode, 0, result.stderr)
                recorded = STATE_MODULE.read_state(state)["events"][-1]
                self.assertTrue(recorded["review_target_digest"])
                self.assertEqual(sorted(recorded["finding_severities"]), sorted(severities))

    def test_bounded_review_refuses_without_a_matching_bound_verdict(self) -> None:
        truncated_without_verdict = json.dumps({
            "head": ("Findings first.\nREVIEW-VERDICT: none\n" + "x" * 12000)[:12000],
            "length": 20000, "sha256": "0" * 64, "truncated": True,
        }, sort_keys=True)
        not_truncation = json.dumps({
            "head": "REVIEW-VERDICT: none", "length": 20000, "sha256": "0" * 64,
            "truncated": True, "extra": 1,
        }, sort_keys=True)
        literal_truncation = json.dumps({
            "head": "REVIEW-VERDICT: none", "length": 20000, "sha256": "0" * 64,
            "truncated": True,
        }, sort_keys=True)
        verdict_head = ("REVIEW-VERDICT: none\n" + "x" * 12000)[:12000]
        short_length = json.dumps({
            "head": verdict_head, "length": 12000, "sha256": "0" * 64, "truncated": True,
        }, sort_keys=True)
        string_length = json.dumps({
            "head": verdict_head, "length": "20000", "sha256": "0" * 64, "truncated": True,
        }, sort_keys=True)
        cases = (
            ("no-transcript", None, [], {}, "observed reviewer transcript"),
            ("last-line-only", "Review complete.\nREVIEW-VERDICT: none", [], {},
             "does not start with a REVIEW-VERDICT line"),
            ("unordered", "REVIEW-VERDICT: Low,High", ["High", "Low"], {}, "in the order"),
            ("repeated", "REVIEW-VERDICT: High,High", ["High"], {}, "in the order"),
            ("spaced", "REVIEW-VERDICT: High, Low", ["High", "Low"], {}, "fixed grammar"),
            ("lowercase", "REVIEW-VERDICT: medium", ["Medium"], {}, "fixed grammar"),
            ("empty-list", "REVIEW-VERDICT: ", [], {}, "fixed grammar"),
            ("no-space", "REVIEW-VERDICT:none", [], {}, "does not start with"),
            ("formatted", "**REVIEW-VERDICT: none**", [], {}, "does not start with"),
            ("second-verdict", "REVIEW-VERDICT: none\nREVIEW-VERDICT: High", [], {},
             "more than one verdict line"),
            ("empty-message", "  \n\n", [], {}, "final message is empty"),
            ("non-text", ["REVIEW-VERDICT: none"], [], {}, "not text"),
            ("no-assistant", "REVIEW-VERDICT: none", [], {"final_role": "user"},
             "contains no assistant message"),
            ("earlier-message-only", "Done.", [], {"extra_records": [{
                "schema_version": 1, "record_type": "message",
                "created_at": "2026-08-23T00:00:02Z", "run_id": "earlier-message-only-review-runtime",
                "turn_id": "turn-1", "role": "assistant",
                "content": "REVIEW-VERDICT: none", "metadata": {},
            }]}, "does not start with"),
            ("truncated-head-without-verdict", truncated_without_verdict, [], {},
             "does not start with"),
            ("not-a-truncation-object", not_truncation, [], {}, "does not start with"),
            ("literal-truncation-shape", literal_truncation, [], {}, "does not start with"),
            ("truncation-length-not-longer", short_length, [], {}, "does not start with"),
            ("truncation-length-not-integer", string_length, [], {}, "does not start with"),
            ("deeply-nested-content", "[" * 100000 + "]" * 100000, [], {},
             "does not start with"),
            ("adds-severity", "REVIEW-VERDICT: none", ["Medium"], {},
             r"recorded finding severities \(Medium\) differ from the bound reviewer verdict \(none\)"),
            ("drops-severity", "REVIEW-VERDICT: High,Low", ["High"], {},
             r"\(High\) differ from the bound reviewer verdict \(High,Low\)"),
            ("empty-against-findings", "REVIEW-VERDICT: High", [], {},
             r"\(none\) differ from the bound reviewer verdict \(High\)"),
            ("contradicts", "REVIEW-VERDICT: Low", ["Medium"], {}, "differ from the bound"),
        )
        for label, message, severities, options, expected in cases:
            with self.subTest(case=label):
                state, lifecycle, run_id, receipt = self.bounded_verdict_review(label)
                manifest = self.review_manifests[receipt]
                if message is None:
                    self.unbind_review_transcript(manifest)
                else:
                    self.set_review_verdict(manifest, message, **options)
                before = state.read_bytes()
                registry_before = self.registry.read_bytes()
                lifecycle_existed = lifecycle.exists()
                result = self.run_verdict_review(state, lifecycle, run_id, receipt, severities)
                self.assertNotEqual(result.returncode, 0)
                self.assertRegex(result.stderr, expected)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(state.read_bytes(), before)
                self.assertEqual(self.registry.read_bytes(), registry_before)
                self.assertEqual(lifecycle.exists(), lifecycle_existed)

    def test_bounded_review_reads_a_truncated_verdict_from_its_retained_head(self) -> None:
        state, lifecycle, run_id, receipt = self.bounded_verdict_review("truncated-verdict")
        head = "REVIEW-VERDICT: Medium\n" + "Medium | a.py:1 | finding\n" * 600
        self.set_receipt_verdict(receipt, json.dumps({
            "head": head[:12000], "length": 20000, "sha256": "0" * 64, "truncated": True,
        }, sort_keys=True))
        result = self.run_verdict_review(state, lifecycle, run_id, receipt, ["Medium"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            STATE_MODULE.read_state(state)["events"][-1]["finding_severities"], ["Medium"]
        )

    def test_verdict_reading_matches_the_transcript_importer_truncation(self) -> None:
        importer_dir = ROOT / "template/.project-agent-workflow/scripts"
        spec = importlib.util.spec_from_file_location(
            "import_codex_transcript_for_verdict", importer_dir / "import-codex-transcript.py"
        )
        assert spec is not None and spec.loader is not None
        importer = importlib.util.module_from_spec(spec)
        with mock.patch.object(sys, "path", [str(importer_dir), *sys.path]):
            spec.loader.exec_module(importer)
        long_verdict = "REVIEW-VERDICT: Low\n" + "Low | a.py:1 | finding\n" * 1000
        self.assertEqual(
            STATE_MODULE.review_message_text(importer.content_text(long_verdict)),
            long_verdict[:12000],
        )
        short_verdict = "REVIEW-VERDICT: Low\nLow | a.py:1 | finding"
        self.assertEqual(
            STATE_MODULE.review_message_text(importer.content_text(short_verdict)),
            short_verdict,
        )
        for padding in (0, 13000):
            forged = json.dumps({
                "head": ("REVIEW-VERDICT: none\n" + "x" * padding)[:12000] if padding else
                "REVIEW-VERDICT: none",
                "length": 20000, "sha256": "0" * 64, "truncated": True,
            })
            text = STATE_MODULE.review_message_text(importer.content_text(forged))
            self.assertTrue(text.startswith("{"))
            with self.assertRaisesRegex(STATE_MODULE.StateError, "does not start with"):
                STATE_MODULE.parse_review_verdict_line(text.splitlines()[0])

    def test_refused_verdict_precedes_registry_group_and_ledger_effects(self) -> None:
        state, lifecycle, run_id, receipt = self.bounded_verdict_review("group-verdict-order")
        self.set_receipt_verdict(receipt, "REVIEW-VERDICT: none\nNo findings.")
        group_state = self.base / "group-state.json"
        group_state.write_text('{"fixture": "group"}\n', encoding="utf-8")
        before = state.read_bytes()
        registry_before = self.registry.read_bytes()
        group_before = group_state.read_bytes()
        order: list[str] = []
        args = SimpleNamespace(
            state=str(state),
            run_id=run_id,
            event_id="group-verdict-order",
            implementation_mode="parent_direct",
            review_receipt=str(receipt),
            review_resource_manifest=str(self.review_manifests[receipt]),
            candidate_manifest=None,
            predecessor_state=None,
            predecessor_checkpoint=None,
            reviewer_registry=str(self.registry),
            invariant_digest=[digest("one invariant")],
            finding_severity=["High"],
            lifecycle_state=str(lifecycle),
            elapsed_seconds=0.0,
            group_state=str(group_state),
        )
        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            mock.patch.object(
                STATE_MODULE,
                "admit_reviewer_session",
                side_effect=lambda *args, **kwargs: order.append("admit"),
            ),
            mock.patch.object(
                STATE_MODULE,
                "spend_group_member_review",
                side_effect=lambda args: order.append("spend"),
            ),
            self.assertRaisesRegex(STATE_MODULE.StateError, "differ from the bound reviewer verdict"),
        ):
            STATE_MODULE.record_bounded_review(args)
        self.assertEqual(order, [])
        self.assertEqual(state.read_bytes(), before)
        self.assertEqual(self.registry.read_bytes(), registry_before)
        self.assertEqual(group_state.read_bytes(), group_before)

    def test_bounded_review_refuses_a_manifest_changed_during_verdict_reading(self) -> None:
        state, lifecycle, run_id, receipt = self.bounded_verdict_review("changed-verdict-manifest")
        manifest = self.review_manifests[receipt]
        before = state.read_bytes()
        registry_before = self.registry.read_bytes()
        original = STATE_MODULE.review_verdict_from_manifest

        def read_then_change(path: Path, session_digest: str) -> tuple[str, ...]:
            verdict = original(path, session_digest)
            manifest.write_text(manifest.read_text(encoding="utf-8") + " ", encoding="utf-8")
            return verdict

        args = SimpleNamespace(
            state=str(state), run_id=run_id, event_id="changed-verdict-manifest",
            implementation_mode="parent_direct", review_receipt=str(receipt),
            review_resource_manifest=str(manifest), candidate_manifest=None,
            predecessor_state=None, predecessor_checkpoint=None,
            reviewer_registry=str(self.registry),
            invariant_digest=[digest("one invariant")], finding_severity=[],
            lifecycle_state=str(lifecycle), elapsed_seconds=0.0, group_state=None,
        )
        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            mock.patch.object(
                STATE_MODULE, "review_verdict_from_manifest", side_effect=read_then_change
            ),
            self.assertRaisesRegex(STATE_MODULE.StateError, "changed during verification"),
        ):
            STATE_MODULE.record_bounded_review(args)
        self.assertEqual(state.read_bytes(), before)
        self.assertEqual(self.registry.read_bytes(), registry_before)

    def test_review_verdict_instructions_print_only_parseable_verdict_lines(self) -> None:
        result = self.run_cli("review-verdict-instructions", check=True)
        self.assertEqual(result.stdout, STATE_MODULE.REVIEW_VERDICT_INSTRUCTIONS)
        lines = result.stdout.splitlines()
        self.assertFalse(any(line.startswith("ReviewPacket:") for line in lines))
        examples = [line for line in lines if line.startswith("REVIEW-VERDICT")]
        self.assertGreaterEqual(len(examples), 2)
        self.assertIn("REVIEW-VERDICT: none", examples)
        for line in examples:
            STATE_MODULE.parse_review_verdict_line(line)
        self.assertFalse(any("REVIEW-VERDICT" in line for line in lines if line not in examples))

    def staged_parent_review_fixture(
        self, state: Path, lifecycle: Path, label: str, *,
        medium: bool = False, session: str | None = None, check: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        payload = STATE_MODULE.read_state(state)
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            target, identity, _raw = STATE_MODULE.parent_direct_review_identity(payload)
            specifications = STATE_MODULE.applicable_specification_digests(payload)
        if not any(
            event["event_type"] == "adversarial_preflight"
            and event["review_target_digest"] == target
            for event in payload["events"]
        ):
            evidence = self.base / f"{label}-preflight.json"
            evidence.write_text(json.dumps({
                "schema_version": 1,
                "plan_digest": payload["plan_digest"],
                "review_target_digest": target,
                "review_identity_digest": identity,
                "applicable_specification_digests": specifications,
                "cases": [{"id": label, "result": "passed",
                           "evidence_digest": digest(f"bounded fixture {label}")}],
            }))
            evidence.chmod(0o600)
            self.run_cli(
                "preflight", str(state), "--run-id", payload["run_id"],
                "--event-id", f"{label}-preflight", "--implementation-mode", "parent_direct",
                "--preflight-evidence", str(evidence), "--lifecycle-state", str(lifecycle),
                check=True,
            )
        receipt = self.review_receipt(
            label, payload["plan_digest"], round_value=STATE_MODULE.formal_review_count(payload) + 1,
            reviewer_session=session, source_head=payload["source_head"],
        )
        if medium:
            self.set_receipt_verdict(receipt, verdict_message(["Medium"]))
        return self.run_cli(
            "review", str(state), "--run-id", payload["run_id"], "--event-id", label,
            "--implementation-mode", "parent_direct", "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", payload["primary_invariant_digest"],
            "--lifecycle-state", str(lifecycle),
            *(["--finding-severity", "Medium"] if medium else []), check=check,
        )

    def declare_plan_standing(self, line: str, plan: Path | None = None) -> None:
        """Commit the plan with one raw standing_continuation_authorization line."""
        selected = plan or self.plan
        text = selected.read_text(encoding="utf-8")
        selected.write_text(
            text.replace("primary_invariant: ", line + "primary_invariant: ", 1),
            encoding="utf-8",
        )
        subprocess.run(["git", "add", "-A"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "record standing words"], cwd=self.repo, check=True)
        self.head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True,
        ).strip()

    def standing_fixture(self, label: str = "standing", *, plan_sourced: bool = False) -> dict:
        if plan_sourced:
            self.declare_plan_standing(
                f"standing_continuation_authorization: {PLAN_STANDING_WORDS}\n"
            )
        origin, lifecycle, run_id = self.initialize_execution(
            label, mode="parent_direct", require_preflight=True,
        )
        standing = self.base / f"{label}-standing.json"
        registration = [
            "standing-authorization", str(origin), "--run-id", run_id,
            "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--continuation-registry", str(self.continuation_registry),
            *(() if plan_sourced else (
                "--owner-authorization", "Continue this exact plan through the fourth review.",
            )),
            "--output", str(standing),
        ]
        self.run_cli(*registration, check=True)
        (self.repo / "allowed.txt").write_text("standing authorization product candidate\n")
        return {
            "origin": origin, "lifecycle": lifecycle, "run_id": run_id,
            "standing": standing, "registration": registration,
        }

    def standing_arguments(
        self, fixture: dict, predecessor: Path, epoch: int, middle: Path | None = None,
    ) -> list[str]:
        arguments = [
            "derive-authorization", str(self.base / f"standing-epoch-{epoch}.json"),
            "--standing-authorization", str(fixture["standing"]),
            "--epoch-zero-state", str(fixture["origin"]),
            "--predecessor-state", str(predecessor),
            "--continuation-registry", str(self.continuation_registry),
            "--authorization", str(self.base / f"standing-auth-{epoch}.json"),
            "--receipt", str(self.base / f"standing-receipt-{epoch}.json"),
            "--source-head", self.head, "--run-id", f"standing-epoch-{epoch}",
            "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--lifecycle-state", str(self.base / f"standing-lifecycle-{epoch}.json"),
        ]
        if epoch > 1:
            arguments.extend(["--reviewer-registry", str(self.registry)])
        if middle is not None:
            arguments.extend(["--epoch-one-state", str(middle)])
        return arguments

    def continue_standing(self, arguments: list[str], epoch: int) -> Path:
        excluded = {"--standing-authorization", "--receipt"}
        if epoch == 1:
            excluded |= {"--epoch-zero-state", "--source-head"}
        command = ["continue" if epoch == 1 else
                   "continue-final" if epoch == 2 else "continue-fourth-review", arguments[1]]
        for index in range(2, len(arguments), 2):
            if arguments[index] not in excluded:
                command.extend(arguments[index:index + 2])
        command.extend(["--implementation-mode", "parent_direct"])
        self.run_cli(*command, check=True)
        return Path(arguments[1])

    def test_standing_grouped_continuation_requires_live_group_authority(self) -> None:
        subprocess.run(
            ["git", "remote", "add", "origin", "https://example.invalid/owner/repo.git"],
            cwd=self.repo, check=True,
        )
        members = []
        for plan, plan_id, scope in (
            (self.plan, "001", "allowed.txt"), (self.child_plan, "002", "child.txt"),
        ):
            plan.write_text(
                "plan_purpose: implementation\n"
                + plan.read_text().replace("  - allowed.txt\n", f"  - {scope}\n")
            )
            members.append({
                "plan_id": plan_id, "plan_path": plan.relative_to(self.repo).as_posix(),
                "plan_digest": digest(plan.read_bytes()),
                "write_scope_digest": STATE_MODULE.canonical_digest([scope]),
            })
        target_ref = subprocess.check_output(
            ["git", "symbolic-ref", "HEAD"], cwd=self.repo, text=True,
        ).strip()
        description = self.repo / "docs/plan/execution-groups/standing.json"
        description.parent.mkdir()
        description.write_text(json.dumps({
            "schema_version": 1, "group_id": "standing", "target_ref": target_ref,
            "declared_independence": "Separate fixture product files with no shared interface.",
            "members": members,
        }))
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "enroll standing fixtures"], cwd=self.repo, check=True)
        self.head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True,
        ).strip()
        group = self.base / "standing-group.json"
        permit = self.base / "standing-permit.json"
        for command in (
            ["group-init", str(group), "--group-description",
             description.relative_to(self.repo).as_posix(), "--target-ref", target_ref,
             "--start-commit", self.head],
            ["permit-issue", str(group), "--member", members[0]["plan_path"],
             "--permit-id", "standing-permit", "--workspace-digest", digest("standing workspace"),
             "--output", str(permit)],
        ):
            subprocess.run(
                [sys.executable, str(GROUP_SCRIPT), *command], cwd=self.repo,
                check=True, capture_output=True, text=True,
            )
        authority = ["--group-permit", str(permit), "--group-state", str(group)]
        run_cli = self.run_cli

        def grouped_cli(*arguments, check=False):
            extra = authority if arguments[0] in {"init", "review-route-check"} else []
            return run_cli(*arguments, *extra, check=check)

        self.run_cli = grouped_cli
        fixture = self.standing_fixture("grouped-standing")
        self.staged_parent_review_fixture(
            fixture["origin"], fixture["lifecycle"], "grouped-stop", medium=True,
        )
        arguments = self.standing_arguments(fixture, fixture["origin"], 1)
        before = self.continuation_registry.read_bytes()
        refused = self.run_cli(*arguments)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(Path(arguments[arguments.index("--authorization") + 1]).exists())
        self.assertEqual(self.continuation_registry.read_bytes(), before)
        arguments.extend(authority)
        self.run_cli(*arguments, check=True)
        self.run_cli("verify-authorization", *arguments[1:], check=True)
        child = self.continue_standing(arguments, 1)
        self.assertEqual(STATE_MODULE.execution_epoch(STATE_MODULE.read_state(child))["epoch"], 1)

    def test_standing_interrupted_registration_cannot_mint_a_replacement(self) -> None:
        origin, _, run_id = self.initialize_execution(
            "standing-interruption", mode="parent_direct", require_preflight=True,
        )
        output = self.base / "interrupted-standing.json"
        arguments = [
            "standing-authorization", str(origin), "--run-id", run_id,
            "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--continuation-registry", str(self.continuation_registry),
            "--owner-authorization", "Continue this exact plan through the fourth review.",
            "--output", str(output),
        ]
        write_private = STATE_MODULE.atomic_write_private_bytes

        def interrupt_after_publication(*args, **kwargs):
            write_private(*args, **kwargs)
            raise OSError("interrupted publication")

        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            mock.patch.object(
                STATE_MODULE, "atomic_write_private_bytes", side_effect=interrupt_after_publication,
            ),
            self.assertRaisesRegex(OSError, "interrupted publication"),
        ):
            STATE_MODULE.register_standing_authorization(
                STATE_MODULE.parser().parse_args(arguments),
            )
        replacement = self.base / "replacement-standing.json"
        arguments[-1] = str(replacement)
        refused = self.run_cli(*arguments)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(replacement.exists())
        self.assertEqual(
            sum(event["event_type"] == "standing_authorization_recorded"
                for event in STATE_MODULE.read_state(origin)["events"]),
            1,
        )

    def test_standing_interrupted_derivation_grants_no_continuation(self) -> None:
        fixture = self.standing_fixture("standing-derivation-interruption")
        self.staged_parent_review_fixture(
            fixture["origin"], fixture["lifecycle"], "standing-interrupted-stop", medium=True,
        )
        arguments = self.standing_arguments(fixture, fixture["origin"], 1)
        authorization = Path(arguments[arguments.index("--authorization") + 1])
        receipt = Path(arguments[arguments.index("--receipt") + 1])
        write_private = STATE_MODULE.atomic_write_private_bytes

        def interrupt_after_publication(*args, **kwargs):
            write_private(*args, **kwargs)
            raise OSError("interrupted publication")

        with (
            chdir(self.repo),
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            mock.patch.object(
                STATE_MODULE, "atomic_write_private_bytes", side_effect=interrupt_after_publication,
            ),
            self.assertRaisesRegex(OSError, "interrupted publication"),
        ):
            STATE_MODULE.derive_standing_authorization(
                STATE_MODULE.parser().parse_args(arguments),
            )
        self.assertFalse(authorization.exists())
        self.assertTrue(receipt.exists())
        with self.assertRaises(subprocess.CalledProcessError):
            self.continue_standing(arguments, 1)
        self.assertFalse(Path(arguments[1]).exists())

    def test_standing_registration_is_private_single_and_before_review(self) -> None:
        fixture = self.standing_fixture()
        origin, standing = fixture["origin"], fixture["standing"]
        record = json.loads(standing.read_text())
        self.assertEqual(standing.stat().st_mode & 0o777, 0o600)
        self.assertEqual(record["epoch_zero_genesis_digest"], STATE_MODULE.read_state(origin)["genesis_digest"])
        before = origin.read_bytes()
        second = list(fixture["registration"])
        second[-1] = str(self.base / "second-standing.json")
        self.assertNotEqual(self.run_cli(*second).returncode, 0)
        self.assertEqual(origin.read_bytes(), before)
        self.assertFalse(Path(second[-1]).exists())
        late, lifecycle, run_id = self.initialize_execution(
            "late-standing", mode="parent_direct", require_preflight=True,
        )
        self.staged_parent_review_fixture(late, lifecycle, "late-review")
        second[1] = str(late)
        second[second.index("--run-id") + 1] = run_id
        self.assertNotEqual(self.run_cli(*second).returncode, 0)
        self.assertFalse(Path(second[-1]).exists())

    def test_standing_registration_refuses_wrong_plan_quote_and_unsafe_output(self) -> None:
        state, _, run_id = self.initialize_execution(
            "refused-standing", mode="parent_direct", require_preflight=True,
        )
        output = self.base / "refused-standing.json"
        arguments = [
            "standing-authorization", str(state), "--run-id", run_id,
            "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--continuation-registry", str(self.continuation_registry),
            "--owner-authorization", "Continue through the fourth review.",
            "--output", str(output),
        ]
        before = state.read_bytes()
        for option, value in (
            ("--plan", self.child_plan.relative_to(self.repo).as_posix()),
            ("--run-id", "another-execution"),
            *(("--owner-authorization", value) for value in (
                "TODO", "pending", "unknown", "xxx", "TBD.", "t.b.d.", "-", "?", "N/A",
            )),
            ("--owner-authorization", "x" * 401),
            ("--output", str(self.repo / "standing.json")),
            ("--output", str(self.base / ".." / self.base.name / "repo" / "standing.json")),
            ("--output", str(state)),
            ("--output", str(state) + ".lock"),
        ):
            with self.subTest(option=option, value=value):
                changed = list(arguments)
                changed[changed.index(option) + 1] = value
                self.assertNotEqual(self.run_cli(*changed).returncode, 0)
                self.assertEqual(state.read_bytes(), before)
                self.assertFalse(output.exists())

    def test_standing_derivation_refuses_traversal_into_repository(self) -> None:
        fixture = self.standing_fixture("standing-traversal")
        self.staged_parent_review_fixture(
            fixture["origin"], fixture["lifecycle"], "standing-traversal-stop", medium=True,
        )
        arguments = self.standing_arguments(fixture, fixture["origin"], 1)
        before = fixture["origin"].read_bytes(), self.continuation_registry.read_bytes()
        for option in ("--authorization", "--receipt"):
            with self.subTest(option=option):
                inside = self.repo / (option[2:] + ".json")
                traversal = self.base / ".." / self.base.name / "repo" / inside.name
                changed = list(arguments)
                changed[changed.index(option) + 1] = str(traversal)
                refused = self.run_cli(*changed)
                self.assertNotEqual(refused.returncode, 0)
                self.assertFalse(inside.exists())
                self.assertEqual(
                    (fixture["origin"].read_bytes(), self.continuation_registry.read_bytes()), before,
                )
                for output_option in ("--authorization", "--receipt"):
                    self.assertFalse(Path(arguments[arguments.index(output_option) + 1]).exists())

    def test_standing_derives_three_continuations_but_never_a_fifth_review(self) -> None:
        fixture = self.standing_fixture()
        predecessor, lifecycle = fixture["origin"], fixture["lifecycle"]
        middle = None
        histories = {}
        for epoch in (1, 2, 3):
            self.staged_parent_review_fixture(
                predecessor, lifecycle, f"standing-review-{epoch}", medium=True,
            )
            histories[predecessor] = predecessor.read_bytes()
            arguments = self.standing_arguments(fixture, predecessor, epoch, middle if epoch == 3 else None)
            self.run_cli(*arguments, check=True)
            authorization = Path(arguments[arguments.index("--authorization") + 1])
            receipt = Path(arguments[arguments.index("--receipt") + 1])
            self.assertEqual(authorization.stat().st_mode & 0o777, 0o600)
            self.assertEqual(receipt.stat().st_mode & 0o777, 0o600)
            auth = json.loads(authorization.read_text())
            self.assertEqual(auth["schema_version"], epoch)
            self.assertEqual(auth["owner_authorization"], json.loads(fixture["standing"].read_text())["owner_authorization"])
            self.run_cli("verify-authorization", *arguments[1:], check=True)
            predecessor = self.continue_standing(arguments, epoch)
            self.run_cli("verify-authorization", *arguments[1:], check=True)
            if epoch == 1:
                middle = predecessor
            lifecycle = Path(arguments[arguments.index("--lifecycle-state") + 1])
            for path, content in histories.items():
                self.assertEqual(path.read_bytes(), content)
        self.staged_parent_review_fixture(predecessor, lifecycle, "standing-review-four", medium=True)
        extra = self.standing_arguments(fixture, predecessor, 4, middle)
        self.assertNotEqual(self.run_cli(*extra).returncode, 0)
        self.assertFalse(Path(extra[extra.index("--authorization") + 1]).exists())
        self.assertEqual(STATE_MODULE.formal_review_count(STATE_MODULE.read_state(predecessor)), 1)
        self.assertEqual(STATE_MODULE.execution_epoch(STATE_MODULE.read_state(predecessor))["cumulative_review_limit"], 4)

    def test_standing_receipt_refuses_substitutions_and_consumed_predecessor(self) -> None:
        fixture = self.standing_fixture()
        self.staged_parent_review_fixture(
            fixture["origin"], fixture["lifecycle"], "standing-stopped", medium=True,
        )
        arguments = self.standing_arguments(fixture, fixture["origin"], 1)
        self.run_cli(*arguments, check=True)
        receipt = Path(arguments[arguments.index("--receipt") + 1])
        original = receipt.read_bytes()
        for field, value in (
            ("plan_digest", digest("another plan")),
            ("epoch_zero_genesis_digest", digest("another genesis")),
            ("predecessor_genesis_digest", digest("another predecessor")),
            ("next_epoch", 2),
            ("authorization_digest", digest("another authorization")),
            ("schema_version", True),
        ):
            with self.subTest(field=field):
                altered = json.loads(original)
                altered[field] = value
                receipt.write_text(json.dumps(altered))
                self.assertNotEqual(self.run_cli("verify-authorization", *arguments[1:]).returncode, 0)
        receipt.write_bytes(original)
        self.continue_standing(arguments, 1)
        fork = list(arguments)
        fork[1] = str(self.base / "fork-child.json")
        for option in ("--authorization", "--receipt"):
            fork[fork.index(option) + 1] += ".fork"
        self.assertNotEqual(self.run_cli(*fork).returncode, 0)
        self.assertFalse(Path(fork[fork.index("--authorization") + 1]).exists())
        other, _, _ = self.initialize_execution(
            "foreign-standing", mode="parent_direct", require_preflight=True,
        )
        wrong = list(arguments)
        wrong[wrong.index("--epoch-zero-state") + 1] = str(other)
        self.assertNotEqual(self.run_cli("verify-authorization", *wrong[1:]).returncode, 0)

    def test_standing_keeps_two_local_review_terminal_refusal(self) -> None:
        fixture = self.standing_fixture()
        self.staged_parent_review_fixture(
            fixture["origin"], fixture["lifecycle"], "standing-origin-stop", medium=True,
        )
        first = self.standing_arguments(fixture, fixture["origin"], 1)
        self.run_cli(*first, check=True)
        child = self.continue_standing(first, 1)
        lifecycle = Path(first[first.index("--lifecycle-state") + 1])
        self.staged_parent_review_fixture(child, lifecycle, "standing-local-clear")
        self.staged_parent_review_fixture(child, lifecycle, "standing-local-stop", medium=True)
        arguments = self.standing_arguments(fixture, child, 2)
        before = self.continuation_registry.read_bytes()
        refused = self.run_cli(*arguments)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("one local review", refused.stderr)
        self.assertEqual(self.continuation_registry.read_bytes(), before)
        self.assertFalse(Path(arguments[arguments.index("--authorization") + 1]).exists())

    def test_standing_record_cannot_substitute_for_fresh_owner_decisions(self) -> None:
        standing = self.standing_fixture()["standing"]
        fixture = self.owner_resolution_fixture()
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--authorization") + 1] = str(standing)
        before = self.continuation_registry.read_bytes()
        self.assertNotEqual(self.run_cli(*arguments).returncode, 0)
        self.assertEqual(self.continuation_registry.read_bytes(), before)
        self.run_cli(*fixture["arguments"], check=True)
        state = fixture["child"]
        result = self.run_cli(
            "owner-accept", str(state), "--run-id", STATE_MODULE.read_state(state)["run_id"],
            "--event-id", "no-standing-owner-accept", "--acceptance", str(standing),
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertNotEqual(STATE_MODULE.read_state(state)["state"], "accepted")

    def test_plan_standing_words_become_the_standing_quotation(self) -> None:
        fixture = self.standing_fixture("plan-standing", plan_sourced=True)
        record = json.loads(fixture["standing"].read_text(encoding="utf-8"))
        self.assertEqual(record["owner_authorization"], PLAN_STANDING_WORDS)
        self.assertEqual(set(record), STATE_MODULE.STANDING_KEYS)
        plan = self.plan.relative_to(self.repo).as_posix()
        for label, quotation, accepted in (
            ("plan-standing-same", PLAN_STANDING_WORDS, True),
            ("plan-standing-other", "Continue through the fourth review.", False),
        ):
            with self.subTest(quotation=quotation):
                state, _, run_id = self.initialize_execution(
                    label, mode="parent_direct", require_preflight=True,
                )
                output = self.base / f"{label}.json"
                before = state.read_bytes()
                result = self.run_cli(
                    "standing-authorization", str(state), "--run-id", run_id, "--plan", plan,
                    "--continuation-registry", str(self.continuation_registry),
                    "--owner-authorization", quotation, "--output", str(output),
                )
                if accepted:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(
                        json.loads(output.read_text())["owner_authorization"], PLAN_STANDING_WORDS,
                    )
                    continue
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("differs from the plan's", result.stderr)
                self.assertEqual(state.read_bytes(), before)
                self.assertFalse(output.exists())

    def test_malformed_plan_standing_words_and_absent_quotation_refuse(self) -> None:
        plan = self.plan.relative_to(self.repo).as_posix()
        original = self.plan.read_text(encoding="utf-8")
        line = "standing_continuation_authorization:"
        cases = [
            ("absent", "", None),
            ("blank", f"{line}\n", "not bounded"),
            ("space-only", f"{line} \n", "not bounded"),
            *(
                (f"placeholder-{index}", f"{line} {value}\n", "not bounded")
                for index, value in enumerate(
                    ("TODO", "pending", "unknown", "xxx", "TBD.", "t.b.d.", "-", "?", "N/A")
                )
            ),
            ("oversized", f"{line} {'x' * 401}\n", "not bounded"),
            ("padded", f"{line}  {PLAN_STANDING_WORDS}\n", "single-line"),
            ("unseparated", f"{line}{PLAN_STANDING_WORDS}\n", "not bounded"),
            ("duplicated", f"{line} {PLAN_STANDING_WORDS}\n" * 2, "more than once"),
            ("line-separator", f"{line} {PLAN_STANDING_WORDS}\u2028tail\n", "single-line"),
            ("spaced-colon", f"standing_continuation_authorization : {PLAN_STANDING_WORDS}\n", "noncanonically"),
            ("tab-indented", f"\t{line} {PLAN_STANDING_WORDS}\n", "noncanonically"),
            ("spelled-twice", f"{line} {PLAN_STANDING_WORDS}\nstanding_continuation_authorization\t: {PLAN_STANDING_WORDS}\n", "noncanonically"),
            ("body-spaced", f"## Notes\n\nstanding_continuation_authorization : {PLAN_STANDING_WORDS}\n", "outside its leading manifest"),
            ("body-line", f"## Notes\n\n{line} {PLAN_STANDING_WORDS}\n", "outside its leading manifest"),
        ]
        for label, declaration, message in cases:
            with self.subTest(case=label):
                self.plan.write_text(original, encoding="utf-8")
                if declaration.startswith("## "):
                    self.plan.write_text(original + "\n" + declaration, encoding="utf-8")
                    self.declare_plan_standing("")
                elif declaration:
                    self.declare_plan_standing(declaration)
                state, _, run_id = self.initialize_execution(
                    f"malformed-{label}", mode="parent_direct", require_preflight=True,
                )
                output = self.base / f"malformed-{label}.json"
                before = state.read_bytes()
                quotations = [None, PLAN_STANDING_WORDS] if declaration else [None]
                for quotation in quotations:
                    result = self.run_cli(
                        "standing-authorization", str(state), "--run-id", run_id,
                        "--plan", plan, "--continuation-registry", str(self.continuation_registry),
                        *(() if quotation is None else ("--owner-authorization", quotation)),
                        "--output", str(output),
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(message or "supply --owner-authorization", result.stderr)
                    self.assertEqual(state.read_bytes(), before)
                    self.assertFalse(output.exists())

    def test_uncommitted_plan_standing_changes_grant_nothing(self) -> None:
        original = self.plan.read_text(encoding="utf-8")
        declared = original.replace(
            "primary_invariant: ",
            f"standing_continuation_authorization: {PLAN_STANDING_WORDS}\nprimary_invariant: ",
            1,
        )
        for change in ("added", "deleted"):
            with self.subTest(change=change):
                if change == "deleted":
                    self.plan.write_text(declared, encoding="utf-8")
                    self.declare_plan_standing("")
                    self.plan.write_text(original, encoding="utf-8")
                else:
                    self.plan.write_text(declared, encoding="utf-8")
                state, lifecycle, run_id = self.initialize_execution(
                    f"uncommitted-{change}", mode="parent_direct", require_preflight=True,
                )
                output = self.base / f"uncommitted-{change}.json"
                before = state.read_bytes()
                for quotation in (None, PLAN_STANDING_WORDS, "Continue through the fourth review."):
                    result = self.run_cli(
                        "standing-authorization", str(state), "--run-id", run_id,
                        "--plan", self.plan.relative_to(self.repo).as_posix(),
                        "--continuation-registry", str(self.continuation_registry),
                        *(() if quotation is None else ("--owner-authorization", quotation)),
                        "--output", str(output),
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("must be committed at the ledger source head", result.stderr)
                    self.assertEqual(state.read_bytes(), before)
                    self.assertFalse(output.exists())
                (self.repo / "allowed.txt").write_text(f"uncommitted {change} candidate\n")
                registry = self.registry.read_bytes()
                refused = self.staged_parent_review_fixture(
                    state, lifecycle, f"uncommitted-{change}-review", check=False,
                )
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn("must be committed at the ledger source head", refused.stderr)
                self.assertEqual(self.registry.read_bytes(), registry)
                self.assertEqual(STATE_MODULE.formal_review_count(STATE_MODULE.read_state(state)), 0)

    def test_plan_standing_words_gate_the_first_formal_review(self) -> None:
        self.declare_plan_standing(f"standing_continuation_authorization: {PLAN_STANDING_WORDS}\n")
        state, lifecycle, run_id = self.initialize_execution(
            "plan-standing-gate", mode="parent_direct", require_preflight=True,
        )
        (self.repo / "allowed.txt").write_text("gated review candidate\n")
        registry = self.registry.read_bytes()
        refused = self.staged_parent_review_fixture(
            state, lifecycle, "plan-standing-gated", check=False,
        )
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("before the first formal review", refused.stderr)
        self.assertEqual(self.registry.read_bytes(), registry)
        self.assertEqual(STATE_MODULE.formal_review_count(STATE_MODULE.read_state(state)), 0)
        before = state.read_bytes()
        plain = self.run_cli(
            "record", str(state), "--run-id", run_id, "--event-id", "plain-gated",
            "--event-type", "parent_review", "--implementation-mode", "parent_direct",
            "--invariant-digest", STATE_MODULE.read_state(state)["primary_invariant_digest"],
            "--candidate-lifecycle-digest", digest("plain review identity"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(plain.returncode, 0)
        self.assertIn("before the first formal review", plain.stderr)
        self.assertEqual(state.read_bytes(), before)
        self.run_cli(
            "standing-authorization", str(state), "--run-id", run_id,
            "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--continuation-registry", str(self.continuation_registry),
            "--output", str(self.base / "plan-standing-gate.json"), check=True,
        )
        self.staged_parent_review_fixture(state, lifecycle, "plan-standing-admitted", check=True)
        self.assertEqual(STATE_MODULE.formal_review_count(STATE_MODULE.read_state(state)), 1)
        unmarked, unmarked_lifecycle, _ = self.initialize_execution(
            "plan-standing-absent", plan=self.child_plan, mode="parent_direct",
            require_preflight=True,
        )
        self.staged_parent_review_fixture(
            unmarked, unmarked_lifecycle, "plan-standing-absent-review", check=True,
        )
        self.assertEqual(STATE_MODULE.formal_review_count(STATE_MODULE.read_state(unmarked)), 1)

    def test_plan_sourced_standing_derives_like_an_explicit_record(self) -> None:
        fixture = self.standing_fixture("plan-chain", plan_sourced=True)
        predecessor, lifecycle = fixture["origin"], fixture["lifecycle"]
        ledgers = [predecessor]
        for epoch in (1, 2, 3):
            self.staged_parent_review_fixture(
                predecessor, lifecycle, f"plan-chain-review-{epoch}", medium=True,
            )
            arguments = self.standing_arguments(
                fixture, predecessor, epoch, ledgers[1] if epoch == 3 else None,
            )
            self.run_cli(*arguments, check=True)
            authorization = json.loads(
                Path(arguments[arguments.index("--authorization") + 1]).read_text()
            )
            self.assertEqual(authorization["schema_version"], epoch)
            self.assertEqual(authorization["owner_authorization"], PLAN_STANDING_WORDS)
            self.run_cli("verify-authorization", *arguments[1:], check=True)
            predecessor = self.continue_standing(arguments, epoch)
            ledgers.append(predecessor)
            lifecycle = Path(arguments[arguments.index("--lifecycle-state") + 1])
        self.staged_parent_review_fixture(predecessor, lifecycle, "plan-chain-review-4", medium=True)
        extra = self.standing_arguments(fixture, predecessor, 4, ledgers[1])
        self.assertNotEqual(self.run_cli(*extra).returncode, 0)
        evidence = self.owner_resolution_evidence_fixture(predecessor, "plan-chain-resolution")
        child = self.base / "plan-chain-resolution.json"
        fresh = self.continuation_authorization_fixture(
            predecessor, child, "plan-chain-resolution", final=True, resolution=True,
            source_head=self.head, finding_evidence_digest=digest(evidence.read_bytes()),
        )
        resolution = [
            "resolve-owner", str(child), "--predecessor-state", str(predecessor),
            "--epoch-zero-state", str(ledgers[0]), "--epoch-one-state", str(ledgers[1]),
            "--epoch-two-state", str(ledgers[2]), "--finding-evidence", str(evidence),
            "--continuation-registry", str(self.continuation_registry),
            "--reviewer-registry", str(self.registry),
            "--authorization", str(fixture["standing"]), "--source-head", self.head,
            "--run-id", "plan-chain-resolution",
            "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--lifecycle-state", str(self.base / "plan-chain-resolution-lifecycle.json"),
            "--implementation-mode", "parent_direct",
        ]
        before = self.continuation_registry.read_bytes()
        self.assertNotEqual(self.run_cli(*resolution).returncode, 0)
        self.assertEqual(self.continuation_registry.read_bytes(), before)
        self.assertFalse(child.exists())
        resolution[resolution.index("--authorization") + 1] = str(fresh)
        self.run_cli(*resolution, check=True)
        accepted = self.run_cli(
            "owner-accept", str(child), "--run-id", "plan-chain-resolution",
            "--event-id", "plan-standing-owner-accept", "--acceptance", str(fixture["standing"]),
        )
        self.assertNotEqual(accepted.returncode, 0)
        self.assertNotEqual(STATE_MODULE.read_state(child)["state"], "accepted")

    def continuation_authorization_fixture(
        self, state: Path, child: Path, run_id: str, *,
        final: bool = False, fourth: bool = False, source_head: str | None = None,
        resolution: bool = False, finding_evidence_digest: str | None = None,
        allowed_paths: list[str] | None = None,
    ) -> Path:
        payload = STATE_MODULE.read_state(state)
        registry = STATE_MODULE.read_continuation_registry(self.continuation_registry)
        authorization = {
            "schema_version": 3 if fourth else 2 if final else 1,
            **{key: payload[key] for key in (
                "plan_path", "plan_digest", "source_head",
                "primary_invariant_digest", "implementation_mode",
            )},
            "predecessor_state_digest": digest(state.read_bytes()),
            "predecessor_run_id": payload["run_id"],
            "predecessor_event_chain_digest": payload["event_chain_digest"],
            "next_epoch": STATE_MODULE.execution_epoch(payload)["epoch"] + 1,
            "child_run_id": run_id,
            "child_state_path_digest": digest(str(child.absolute())),
            "continuation_registry_identity_digest": registry["identity_digest"],
            "cumulative_review_limit": 4,
            "owner_authorization": "Use this bounded continuation without reopening stopped evidence.",
        }
        if final:
            authorization.update(
                source_head=source_head or payload["source_head"],
                predecessor_source_head=payload["source_head"],
                reviewer_registry=STATE_MODULE.reviewer_registry_reference(
                    STATE_MODULE.read_reviewer_registry(self.registry)
                ),
            )
        if resolution:
            authorization.update(
                schema_version=4,
                finding_evidence_digest=finding_evidence_digest,
                allowed_paths=["allowed.txt"] if allowed_paths is None else allowed_paths,
            )
        path = self.base / f"{run_id}-authorization.json"
        path.write_text(json.dumps(authorization, sort_keys=True, indent=2) + "\n")
        path.chmod(0o600)
        return path

    def final_continuation_fixture(
        self, *, adopt_policy: bool = False, spent_all_reviews: bool = False,
        origin_reviews: int = 2,
    ) -> dict:
        self.assertIn(origin_reviews, (1, 2))
        origin, origin_lifecycle, origin_run = self.initialize_execution(
            "final-origin", mode="parent_direct", require_preflight=True
        )
        (self.repo / "allowed.txt").write_text("preserved product candidate\n")
        for review in range(1, origin_reviews + 1):
            self.staged_parent_review_fixture(
                origin, origin_lifecycle, f"final-origin-review-{review}",
                medium=review == origin_reviews,
            )
        stopped = self.base / "final-stopped.json"
        stopped_lifecycle = self.base / "final-stopped-lifecycle.json"
        authorization = self.continuation_authorization_fixture(origin, stopped, "final-stopped")
        self.run_cli(
            "continue", str(stopped), "--predecessor-state", str(origin),
            "--continuation-registry", str(self.continuation_registry),
            "--authorization", str(authorization), "--run-id", "final-stopped",
            "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--lifecycle-state", str(stopped_lifecycle),
            "--implementation-mode", "parent_direct", check=True,
        )
        if spent_all_reviews:
            self.staged_parent_review_fixture(
                stopped, stopped_lifecycle, "final-stopped-first-review"
            )
        self.staged_parent_review_fixture(
            stopped, stopped_lifecycle, "final-stopped-review", medium=True
        )
        if adopt_policy:
            (self.repo / "AGENTS.md").write_text("accepted updated test policy\n")
            subprocess.run(["git", "add", "AGENTS.md"], cwd=self.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "adopt policy"], cwd=self.repo, check=True)
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        child = self.base / "final-child.json"
        lifecycle = self.base / "final-child-lifecycle.json"
        authorization = self.continuation_authorization_fixture(
            stopped, child, "final-child", final=True, source_head=head
        )
        return {
            "origin": origin, "stopped": stopped, "child": child, "lifecycle": lifecycle,
            "authorization": authorization,
            "arguments": [
                "continue-final", str(child), "--predecessor-state", str(stopped),
                "--epoch-zero-state", str(origin), "--continuation-registry",
                str(self.continuation_registry), "--reviewer-registry", str(self.registry),
                "--authorization", str(authorization), "--source-head", head,
                "--run-id", "final-child", "--plan", self.plan.relative_to(self.repo).as_posix(),
                "--lifecycle-state", str(lifecycle), "--implementation-mode", "parent_direct",
            ],
        }

    def test_final_continuation_preserves_history_and_spends_only_the_last_review(self) -> None:
        fixture = self.final_continuation_fixture(adopt_policy=True)
        before = {name: fixture[name].read_bytes() for name in ("origin", "stopped")}
        self.run_cli(*fixture["arguments"], check=True)
        self.run_cli(*fixture["arguments"], check=True)
        child = STATE_MODULE.read_state(fixture["child"])
        epoch = STATE_MODULE.execution_epoch(child)
        self.assertEqual((epoch["schema_version"], epoch["epoch"]), (2, 2))
        self.assertEqual((epoch["predecessor_review_count"], epoch["cumulative_review_limit"]), (3, 4))
        self.assertNotEqual(child["source_head"], self.head)
        self.assertEqual(epoch["predecessor_source_head"], self.head)
        registry_before = self.registry.read_bytes()
        reused = self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "final-reused-review",
            session="final-origin-review-1", check=False,
        )
        self.assertNotEqual(reused.returncode, 0)
        self.assertIn("cannot be reused", reused.stderr)
        self.assertEqual(self.registry.read_bytes(), registry_before)
        self.staged_parent_review_fixture(fixture["child"], fixture["lifecycle"], "final-fresh-review")
        registry_before = self.registry.read_bytes()
        child_before = fixture["child"].read_bytes()
        fifth = self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "final-fifth-review", check=False
        )
        self.assertNotEqual(fifth.returncode, 0)
        self.assertIn("cumulative review limit", fifth.stderr)
        self.assertEqual(self.registry.read_bytes(), registry_before)
        self.assertEqual(fixture["child"].read_bytes(), child_before)
        for name, content in before.items():
            self.assertEqual(fixture[name].read_bytes(), content)
        started = self.start_writable_attempt(
            fixture["child"], fixture["lifecycle"], "final-child", "forbidden-worker"
        )
        self.assertNotEqual(started.returncode, 0)
        self.assertIn("candidate implementation mode", started.stderr)

    def test_final_continuation_rejects_bad_bindings_before_consumption(self) -> None:
        fixture = self.final_continuation_fixture()
        authorization = fixture["authorization"]
        original = json.loads(authorization.read_text())
        registry_before = self.continuation_registry.read_bytes()
        stopped_before = fixture["stopped"].read_bytes()
        for key, value in (
            ("schema_version", 1), ("schema_version", True), ("next_epoch", 3),
            ("next_epoch", 2.0), ("cumulative_review_limit", 4.0),
            ("owner_authorization", ""), ("plan_digest", digest("different plan")),
            ("predecessor_source_head", "0" * 40), ("source_head", "0" * 40),
            ("child_state_path_digest", digest("another destination")),
            ("predecessor_event_chain_digest", digest("another chain")),
            ("reviewer_registry", {}),
        ):
            with self.subTest(field=key, value=value):
                authorization.write_text(json.dumps({**original, key: value}))
                refused = self.run_cli(*fixture["arguments"])
                self.assertNotEqual(refused.returncode, 0)
                self.assertFalse(fixture["child"].exists())
                self.assertEqual(self.continuation_registry.read_bytes(), registry_before)
                self.assertEqual(fixture["stopped"].read_bytes(), stopped_before)
        authorization.write_text(json.dumps(original, sort_keys=True, indent=2) + "\n")
        changed_plan = self.plan.read_bytes()
        self.plan.write_bytes(changed_plan + b"\nchanged plan\n")
        refused = self.run_cli(*fixture["arguments"])
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("plan digest differs", refused.stderr)
        self.plan.write_bytes(changed_plan)
        self.assertEqual(self.continuation_registry.read_bytes(), registry_before)
        self.run_cli(*fixture["arguments"], check=True)
        fork = list(fixture["arguments"])
        fork_path = self.base / "final-fork.json"
        fork_authorization = self.continuation_authorization_fixture(
            fixture["stopped"], fork_path, "final-fork", final=True
        )
        fork[1] = str(fork_path)
        fork[fork.index("--run-id") + 1] = "final-fork"
        fork[fork.index("--authorization") + 1] = str(fork_authorization)
        rejected = self.run_cli(*fork)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("already continued", rejected.stderr)
        self.assertFalse(fork_path.exists())

    def test_final_continuation_after_two_reviews_keeps_one_terminal_review(self) -> None:
        fixture = self.final_continuation_fixture(origin_reviews=1, adopt_policy=True)
        before = {name: fixture[name].read_bytes() for name in ("origin", "stopped")}
        self.run_cli(*fixture["arguments"], check=True)
        self.run_cli(*fixture["arguments"], check=True)
        child = STATE_MODULE.read_state(fixture["child"])
        epoch = STATE_MODULE.execution_epoch(child)
        self.assertEqual((epoch["predecessor_review_count"], epoch["cumulative_review_limit"]), (2, 4))
        self.assertNotEqual(child["source_head"], self.head)
        self.assertEqual(epoch["predecessor_source_head"], self.head)
        for name, content in before.items():
            self.assertEqual(fixture[name].read_bytes(), content)
        self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "two-prior-terminal-review"
        )
        child = STATE_MODULE.read_state(fixture["child"])
        child_before = fixture["child"].read_bytes()
        registry_before = self.registry.read_bytes()
        refused = self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "two-prior-second-terminal-review", check=False
        )
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("terminal continuation permits only one formal review", refused.stderr)
        self.assertEqual(fixture["child"].read_bytes(), child_before)
        self.assertEqual(self.registry.read_bytes(), registry_before)

        last = child["events"][-1]
        extra = {
            **last,
            "event_id": "forged-second-terminal-review",
            "sequence": len(child["events"]) + 1,
            "monotonic_ns": last["monotonic_ns"] + 1,
            "previous_event_digest": last["event_digest"],
            "independent_review_receipt_digest": digest("another terminal receipt"),
        }
        extra["event_digest"] = STATE_MODULE.canonical_digest(
            {key: value for key, value in extra.items() if key != "event_digest"}
        )
        with self.assertRaisesRegex(
            STATE_MODULE.StateError, "terminal continuation permits only one formal review"
        ):
            STATE_MODULE.validate_state({**child, "events": [*child["events"], extra]})

    def test_generated_final_continuation_after_two_reviews_keeps_one_terminal_review(self) -> None:
        generated = ROOT / "template/.project-agent-workflow/scripts/plan-execution-state.py"
        with mock.patch.dict(globals(), {"STATE_SCRIPT": generated}):
            self.test_final_continuation_after_two_reviews_keeps_one_terminal_review()

    def fourth_review_fixture(
        self, *, adopt_policy: bool = False, origin_reviews: int = 1,
    ) -> dict:
        previous = self.final_continuation_fixture(
            origin_reviews=origin_reviews, adopt_policy=adopt_policy
        )
        self.run_cli(*previous["arguments"], check=True)
        self.staged_parent_review_fixture(
            previous["child"], previous["lifecycle"], "fourth-predecessor-review", medium=True
        )
        if adopt_policy:
            (self.repo / "AGENTS.md").write_text("accepted fourth-review policy\n")
            subprocess.run(["git", "add", "AGENTS.md"], cwd=self.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "adopt fourth-review policy"], cwd=self.repo, check=True)
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        child = self.base / "fourth-child.json"
        lifecycle = self.base / "fourth-child-lifecycle.json"
        authorization = self.continuation_authorization_fixture(
            previous["child"], child, "fourth-child", final=True, fourth=True, source_head=head
        )
        return {
            "origin": previous["origin"], "middle": previous["stopped"],
            "stopped": previous["child"], "child": child, "lifecycle": lifecycle,
            "authorization": authorization,
            "arguments": [
                "continue-fourth-review", str(child),
                "--predecessor-state", str(previous["child"]),
                "--epoch-zero-state", str(previous["origin"]),
                "--epoch-one-state", str(previous["stopped"]),
                "--continuation-registry", str(self.continuation_registry),
                "--reviewer-registry", str(self.registry),
                "--authorization", str(authorization), "--source-head", head,
                "--run-id", "fourth-child", "--plan", self.plan.relative_to(self.repo).as_posix(),
                "--lifecycle-state", str(lifecycle), "--implementation-mode", "parent_direct",
            ],
        }

    def test_fourth_review_preserves_three_histories_and_has_no_fifth_review(self) -> None:
        fixture = self.fourth_review_fixture(adopt_policy=True)
        before = {name: fixture[name].read_bytes() for name in ("origin", "middle", "stopped")}
        self.run_cli(*fixture["arguments"], check=True)
        registry_after = self.continuation_registry.read_bytes()
        child_after = fixture["child"].read_bytes()
        self.run_cli(*fixture["arguments"], check=True)
        self.assertEqual(self.continuation_registry.read_bytes(), registry_after)
        self.assertEqual(fixture["child"].read_bytes(), child_after)
        child = STATE_MODULE.read_state(fixture["child"])
        epoch = STATE_MODULE.execution_epoch(child)
        self.assertEqual((epoch["schema_version"], epoch["epoch"]), (3, 3))
        self.assertEqual((epoch["predecessor_review_count"], epoch["cumulative_review_limit"]), (3, 4))
        predecessor = STATE_MODULE.read_state(fixture["stopped"])
        self.assertEqual(epoch["predecessor_source_head"], predecessor["source_head"])
        self.assertNotEqual(child["source_head"], predecessor["source_head"])
        reused = self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "fourth-reused-review",
            session="final-origin-review-1", check=False,
        )
        self.assertNotEqual(reused.returncode, 0)
        self.assertIn("cannot be reused", reused.stderr)
        self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "fourth-final-review"
        )
        child = STATE_MODULE.read_state(fixture["child"])
        child_before = fixture["child"].read_bytes()
        reviewers_before = self.registry.read_bytes()
        fifth = self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "fourth-forbidden-fifth-review", check=False
        )
        self.assertNotEqual(fifth.returncode, 0)
        self.assertIn("cumulative review limit", fifth.stderr)
        self.assertEqual(fixture["child"].read_bytes(), child_before)
        self.assertEqual(self.registry.read_bytes(), reviewers_before)
        last = child["events"][-1]
        extra = {
            **last, "event_id": "forged-fifth-review", "sequence": len(child["events"]) + 1,
            "monotonic_ns": last["monotonic_ns"] + 1, "previous_event_digest": last["event_digest"],
            "independent_review_receipt_digest": digest("fifth receipt"),
        }
        extra["event_digest"] = STATE_MODULE.canonical_digest(
            {key: value for key, value in extra.items() if key != "event_digest"}
        )
        with self.assertRaisesRegex(STATE_MODULE.StateError, "cumulative review budget"):
            STATE_MODULE.validate_state({**child, "events": [*child["events"], extra]})
        for name, content in before.items():
            self.assertEqual(fixture[name].read_bytes(), content)
        worker = self.start_writable_attempt(
            fixture["child"], fixture["lifecycle"], "fourth-child", "forbidden-fourth-worker"
        )
        self.assertNotEqual(worker.returncode, 0)
        self.assertIn("candidate implementation mode", worker.stderr)

    def test_generated_fourth_review_preserves_three_histories_and_has_no_fifth_review(self) -> None:
        generated = ROOT / "template/.project-agent-workflow/scripts/plan-execution-state.py"
        with mock.patch.dict(globals(), {"STATE_SCRIPT": generated}):
            self.test_fourth_review_preserves_three_histories_and_has_no_fifth_review()

    def owner_resolution_evidence_fixture(
        self, predecessor: Path, label: str, *,
        severities: list[str] | None = None, findings: list[str] | None = None,
        review_event_id: str | None = None,
    ) -> Path:
        payload = STATE_MODULE.read_state(predecessor)
        review = STATE_MODULE.latest_formal_review(payload)
        record = {
            "schema_version": 1,
            "plan_digest": payload["plan_digest"],
            "run_id": payload["run_id"],
            "review_event_id": review["event_id"] if review_event_id is None else review_event_id,
            "review_receipt_digest": review["independent_review_receipt_digest"],
            "review_target_digest": review["review_target_digest"],
            "finding_severities": (
                review["finding_severities"] if severities is None else severities
            ),
            "findings": findings or [
                "The terminal review left one bounded Medium finding in allowed.txt."
            ],
        }
        path = self.base / f"{label}-finding-evidence.json"
        path.write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
        path.chmod(0o600)
        return path

    def owner_resolution_fixture(self, *, adopt_policy: bool = False) -> dict:
        previous = self.fourth_review_fixture(adopt_policy=adopt_policy)
        self.run_cli(*previous["arguments"], check=True)
        self.staged_parent_review_fixture(
            previous["child"], previous["lifecycle"], "resolution-predecessor-review",
            medium=True,
        )
        if adopt_policy:
            (self.repo / "AGENTS.md").write_text("accepted owner-resolution policy\n")
            subprocess.run(["git", "add", "AGENTS.md"], cwd=self.repo, check=True)
            subprocess.run(
                ["git", "commit", "-qm", "adopt owner-resolution policy"],
                cwd=self.repo, check=True,
            )
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        evidence = self.owner_resolution_evidence_fixture(previous["child"], "resolution-child")
        child = self.base / "resolution-child.json"
        lifecycle = self.base / "resolution-child-lifecycle.json"
        authorization = self.continuation_authorization_fixture(
            previous["child"], child, "resolution-child", final=True, resolution=True,
            source_head=head, finding_evidence_digest=digest(evidence.read_bytes()),
        )
        return {
            "origin": previous["origin"], "first": previous["middle"],
            "second": previous["stopped"], "stopped": previous["child"],
            "child": child, "lifecycle": lifecycle, "authorization": authorization,
            "evidence": evidence, "head": head,
            "arguments": [
                "resolve-owner", str(child),
                "--predecessor-state", str(previous["child"]),
                "--epoch-zero-state", str(previous["origin"]),
                "--epoch-one-state", str(previous["middle"]),
                "--epoch-two-state", str(previous["stopped"]),
                "--finding-evidence", str(evidence),
                "--continuation-registry", str(self.continuation_registry),
                "--reviewer-registry", str(self.registry),
                "--authorization", str(authorization), "--source-head", head,
                "--run-id", "resolution-child",
                "--plan", self.plan.relative_to(self.repo).as_posix(),
                "--lifecycle-state", str(lifecycle),
                "--implementation-mode", "parent_direct",
            ],
        }

    def owner_acceptance_fixture(
        self, fixture: dict, label: str, *, overrides: dict | None = None
    ) -> Path:
        child = STATE_MODULE.read_state(fixture["child"])
        epoch = STATE_MODULE.execution_epoch(child)
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            diff = STATE_MODULE.owner_resolution_diff_digest(
                self.repo, child["source_head"], epoch["allowed_paths"]
            )
        events = {event["event_type"]: event for event in child["events"]}
        record = {
            "schema_version": 1,
            "plan_path": child["plan_path"],
            "plan_digest": child["plan_digest"],
            "source_head": child["source_head"],
            "primary_invariant_digest": child["primary_invariant_digest"],
            "run_id": child["run_id"],
            "genesis_digest": child["genesis_digest"],
            "execution_epoch": epoch["epoch"],
            "finding_evidence_digest": epoch["finding_evidence_digest"],
            "allowed_paths": epoch["allowed_paths"],
            "resolution_diff_digest": diff,
            "focused_validation_event_digest": events["focused_validation"]["event_digest"]
            if "focused_validation" in events else "",
            "authoritative_validation_event_digest": (
                events["authoritative_validation"]["event_digest"]
                if "authoritative_validation" in events else ""
            ),
            "owner_acceptance": (
                "I accept this bounded terminal correction and close the plan."
            ),
        }
        record.update(overrides or {})
        path = self.base / f"{label}-acceptance.json"
        path.write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
        path.chmod(0o600)
        return path

    def record_resolution_validations(self, fixture: dict) -> None:
        for event_type in ("focused_validation", "authoritative_validation"):
            fixture["lifecycle"].write_text(event_type + "\n", encoding="utf-8")
            self.run_cli(
                "record", str(fixture["child"]), "--run-id", "resolution-child",
                "--event-id", f"resolution-{event_type.replace('_', '-')}",
                "--event-type", event_type, "--implementation-mode", "parent_direct",
                "--candidate-lifecycle-digest",
                digest(fixture["lifecycle"].read_text(encoding="utf-8")),
                "--lifecycle-state", str(fixture["lifecycle"]), check=True,
            )

    def test_owner_resolution_closes_a_medium_only_stop_without_another_review(self) -> None:
        fixture = self.owner_resolution_fixture(adopt_policy=True)
        before = {
            name: fixture[name].read_bytes()
            for name in ("origin", "first", "second", "stopped")
        }
        self.run_cli(*fixture["arguments"], check=True)
        registry_after = self.continuation_registry.read_bytes()
        child_after = fixture["child"].read_bytes()
        self.run_cli(*fixture["arguments"], check=True)
        self.assertEqual(self.continuation_registry.read_bytes(), registry_after)
        self.assertEqual(fixture["child"].read_bytes(), child_after)
        child = STATE_MODULE.read_state(fixture["child"])
        epoch = STATE_MODULE.execution_epoch(child)
        self.assertEqual((epoch["schema_version"], epoch["epoch"]), (4, 4))
        self.assertEqual(
            (epoch["predecessor_review_count"], epoch["cumulative_review_limit"]), (4, 4)
        )
        self.assertEqual(epoch["allowed_paths"], ["allowed.txt"])
        for name, content in before.items():
            self.assertEqual(fixture[name].read_bytes(), content)

        refused = self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "resolution-forbidden-review", check=False
        )
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("owner resolution admits no review", refused.stderr)
        worker = self.start_writable_attempt(
            fixture["child"], fixture["lifecycle"], "resolution-child", "forbidden-worker"
        )
        self.assertNotEqual(worker.returncode, 0)
        self.assertIn("owner resolution admits no writable candidate attempt", worker.stderr)

        (self.repo / "allowed.txt").write_text("bounded terminal correction\n")
        self.record_resolution_validations(fixture)
        acceptance = self.owner_acceptance_fixture(fixture, "resolution")
        self.run_cli(
            "owner-accept", str(fixture["child"]), "--run-id", "resolution-child",
            "--event-id", "resolution-owner-acceptance", "--acceptance", str(acceptance),
            check=True,
        )
        for operation in ("completion", "archive"):
            self.run_cli(
                "check", str(fixture["child"]), "--run-id", "resolution-child",
                "--operation", operation, "--plan", self.plan.relative_to(self.repo).as_posix(),
                "--lifecycle-state", str(fixture["lifecycle"]), check=True,
            )
        (self.repo / "allowed.txt").write_text("a later unaccepted edit\n")
        drifted = self.run_cli(
            "check", str(fixture["child"]), "--run-id", "resolution-child",
            "--operation", "completion", "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--lifecycle-state", str(fixture["lifecycle"]),
        )
        self.assertNotEqual(drifted.returncode, 0)
        self.assertIn("changed after the owner acceptance", drifted.stderr)

    def test_generated_owner_resolution_closes_a_medium_only_stop(self) -> None:
        generated = ROOT / "template/.project-agent-workflow/scripts/plan-execution-state.py"
        with mock.patch.dict(globals(), {"STATE_SCRIPT": generated}):
            self.test_owner_resolution_closes_a_medium_only_stop_without_another_review()

    def test_owner_resolution_refuses_a_high_finding_and_altered_evidence(self) -> None:
        fixture = self.owner_resolution_fixture()
        registry_before = self.continuation_registry.read_bytes()
        for severities, expected in (
            (["High", "Medium"], "Medium findings and no High finding"),
            (["Low"], "Medium findings and no High finding"),
        ):
            evidence = self.owner_resolution_evidence_fixture(
                fixture["stopped"], f"resolution-{severities[0].lower()}",
                severities=severities,
            )
            authorization = self.continuation_authorization_fixture(
                fixture["stopped"],
                fixture["child"], "resolution-child", final=True, resolution=True,
                source_head=fixture["head"],
                finding_evidence_digest=digest(evidence.read_bytes()),
            )
            arguments = list(fixture["arguments"])
            arguments[arguments.index("--finding-evidence") + 1] = str(evidence)
            arguments[arguments.index("--authorization") + 1] = str(authorization)
            refused = self.run_cli(*arguments)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn(expected, refused.stderr)
            self.assertFalse(fixture["child"].exists())
        untethered = self.owner_resolution_evidence_fixture(
            fixture["stopped"], "resolution-untethered", review_event_id="not-the-review"
        )
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--finding-evidence") + 1] = str(untethered)
        mismatched = self.run_cli(*arguments)
        self.assertNotEqual(mismatched.returncode, 0)
        self.assertIn("binds different finding evidence", mismatched.stderr)
        self.assertFalse(fixture["child"].exists())
        self.assertEqual(self.continuation_registry.read_bytes(), registry_before)

    def test_owner_resolution_refuses_paths_outside_the_plan_write_scope(self) -> None:
        fixture = self.owner_resolution_fixture()
        for paths, expected in (
            (["outside.txt"], "outside the plan write scope"),
            (["allowed.txt", "allowed.txt"], "allowed paths are invalid"),
            (["b.txt", "allowed.txt"], "allowed paths are invalid"),
            (["../escape.txt"], "allowed path is invalid"),
            (["/etc/passwd"], "allowed path is invalid"),
        ):
            authorization = self.continuation_authorization_fixture(
                fixture["stopped"], fixture["child"], "resolution-child",
                final=True, resolution=True, source_head=fixture["head"],
                finding_evidence_digest=digest(fixture["evidence"].read_bytes()),
                allowed_paths=paths,
            )
            arguments = list(fixture["arguments"])
            arguments[arguments.index("--authorization") + 1] = str(authorization)
            refused = self.run_cli(*arguments)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn(expected, refused.stderr)
            self.assertFalse(fixture["child"].exists())

    def test_owner_resolution_refuses_a_directory_as_an_allowed_path(self) -> None:
        directory = self.repo / "box"
        directory.mkdir()
        (directory / "a.txt").write_text("committed box content\n")
        self.plan.write_text(
            self.plan.read_text(encoding="utf-8").replace(
                "write_scope:\n  - allowed.txt\n",
                "write_scope:\n  - allowed.txt\n  - box/\n",
            ),
            encoding="utf-8",
        )
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "add box"], cwd=self.repo, check=True)
        fixture = self.owner_resolution_fixture()
        authorization = self.continuation_authorization_fixture(
            fixture["stopped"], fixture["child"], "resolution-child",
            final=True, resolution=True, source_head=fixture["head"],
            finding_evidence_digest=digest(fixture["evidence"].read_bytes()),
            allowed_paths=["box"],
        )
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--authorization") + 1] = str(authorization)
        refused = self.run_cli(*arguments)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("names no committed or current file", refused.stderr)
        self.assertFalse(fixture["child"].exists())
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            with self.assertRaisesRegex(
                STATE_MODULE.StateError, "names no committed or current file"
            ):
                STATE_MODULE.owner_resolution_diff_digest(
                    self.repo, fixture["head"], ["box"]
                )

    def test_owner_acceptance_binds_the_correction_file_mode(self) -> None:
        fixture = self.owner_resolution_fixture()
        self.run_cli(*fixture["arguments"], check=True)
        target = self.repo / "allowed.txt"
        target.write_text("bounded terminal correction\n")
        self.record_resolution_validations(fixture)
        acceptance = self.owner_acceptance_fixture(fixture, "resolution-mode")
        self.run_cli(
            "owner-accept", str(fixture["child"]), "--run-id", "resolution-child",
            "--event-id", "resolution-owner-acceptance", "--acceptance", str(acceptance),
            check=True,
        )
        target.chmod(target.stat().st_mode | 0o111)
        drifted = self.run_cli(
            "check", str(fixture["child"]), "--run-id", "resolution-child",
            "--operation", "completion", "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--lifecycle-state", str(fixture["lifecycle"]),
        )
        self.assertNotEqual(drifted.returncode, 0)
        self.assertIn("changed after the owner acceptance", drifted.stderr)

    def test_owner_acceptance_requires_both_validations_and_the_exact_correction(self) -> None:
        fixture = self.owner_resolution_fixture()
        self.run_cli(*fixture["arguments"], check=True)
        (self.repo / "allowed.txt").write_text("bounded terminal correction\n")
        premature = self.owner_acceptance_fixture(fixture, "resolution-premature")
        refused = self.run_cli(
            "owner-accept", str(fixture["child"]), "--run-id", "resolution-child",
            "--event-id", "resolution-premature-acceptance", "--acceptance", str(premature),
        )
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("focused_validation_event_digest", refused.stderr)
        for operation in ("completion", "archive"):
            gated = self.run_cli(
                "check", str(fixture["child"]), "--run-id", "resolution-child",
                "--operation", operation, "--plan", self.plan.relative_to(self.repo).as_posix(),
                "--lifecycle-state", str(fixture["lifecycle"]),
            )
            self.assertNotEqual(gated.returncode, 0)
            self.assertIn("one recorded owner acceptance", gated.stderr)
        self.record_resolution_validations(fixture)
        stale = self.owner_acceptance_fixture(fixture, "resolution-stale")
        (self.repo / "allowed.txt").write_text("an edit made after the acceptance\n")
        drifted = self.run_cli(
            "owner-accept", str(fixture["child"]), "--run-id", "resolution-child",
            "--event-id", "resolution-stale-acceptance", "--acceptance", str(stale),
        )
        self.assertNotEqual(drifted.returncode, 0)
        self.assertIn("current owner-resolution correction", drifted.stderr)
        unbounded = self.owner_acceptance_fixture(
            fixture, "resolution-unbounded", overrides={"owner_acceptance": "TBD"}
        )
        refused = self.run_cli(
            "owner-accept", str(fixture["child"]), "--run-id", "resolution-child",
            "--event-id", "resolution-unbounded-acceptance", "--acceptance", str(unbounded),
        )
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("owner acceptance statement is not bounded", refused.stderr)
        accepted = self.owner_acceptance_fixture(fixture, "resolution-accepted")
        self.run_cli(
            "owner-accept", str(fixture["child"]), "--run-id", "resolution-child",
            "--event-id", "resolution-owner-acceptance", "--acceptance", str(accepted),
            check=True,
        )
        second = self.run_cli(
            "owner-accept", str(fixture["child"]), "--run-id", "resolution-child",
            "--event-id", "resolution-second-acceptance", "--acceptance", str(accepted),
        )
        self.assertNotEqual(second.returncode, 0)
        self.assertIn("one owner acceptance", second.stderr)

    def test_owner_resolution_requires_the_exact_four_epoch_history(self) -> None:
        fixture = self.owner_resolution_fixture()
        for option in ("--epoch-zero-state", "--epoch-one-state", "--epoch-two-state"):
            arguments = list(fixture["arguments"])
            arguments[arguments.index(option) + 1] = str(self.base / "absent.json")
            refused = self.run_cli(*arguments)
            self.assertNotEqual(refused.returncode, 0)
            self.assertFalse(fixture["child"].exists())
        swapped = list(fixture["arguments"])
        index_one = swapped.index("--epoch-one-state") + 1
        index_two = swapped.index("--epoch-two-state") + 1
        swapped[index_one], swapped[index_two] = swapped[index_two], swapped[index_one]
        refused = self.run_cli(*swapped)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("bound stopped epoch history", refused.stderr)
        self.assertFalse(fixture["child"].exists())

    def test_owner_resolution_has_no_continuation_of_its_own(self) -> None:
        fixture = self.owner_resolution_fixture()
        self.run_cli(*fixture["arguments"], check=True)
        successor = self.base / "resolution-successor.json"
        authorization = self.continuation_authorization_fixture(
            fixture["child"], successor, "resolution-successor",
        )
        refused = self.run_cli(
            "continue", str(successor), "--predecessor-state", str(fixture["child"]),
            "--continuation-registry", str(self.continuation_registry),
            "--authorization", str(authorization), "--run-id", "resolution-successor",
            "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--lifecycle-state", str(self.base / "resolution-successor-lifecycle.json"),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(successor.exists())

    def test_fourth_review_rejects_bad_authorizations_before_effects(self) -> None:
        fixture = self.fourth_review_fixture()
        authorization = fixture["authorization"]
        original = json.loads(authorization.read_text())
        preserved = {
            path: path.read_bytes() for path in (
                fixture["origin"], fixture["middle"], fixture["stopped"],
                self.registry, self.continuation_registry,
            )
        }
        for key, value in (
            ("schema_version", 1), ("schema_version", 2), ("schema_version", 3.0),
            ("next_epoch", 2), ("next_epoch", 3.0), ("next_epoch", 4),
            ("cumulative_review_limit", 5), ("cumulative_review_limit", 4.0),
            ("owner_authorization", ""), ("plan_digest", digest("different plan")),
            ("predecessor_source_head", "0" * 40), ("source_head", "0" * 40),
            ("child_state_path_digest", digest("other child")),
            ("predecessor_state_digest", digest("other stopped state")),
            ("reviewer_registry", {}),
        ):
            with self.subTest(field=key, value=value):
                authorization.write_text(json.dumps({**original, key: value}))
                refused = self.run_cli(*fixture["arguments"])
                self.assertNotEqual(refused.returncode, 0, refused.stdout)
                self.assertFalse(fixture["child"].exists())
                for path, content in preserved.items():
                    self.assertEqual(path.read_bytes(), content)
        authorization.write_text(json.dumps(original))

    def test_fourth_review_rejects_an_already_spent_fourth_review(self) -> None:
        fixture = self.fourth_review_fixture(origin_reviews=2)
        self.assert_final_refused_without_consumption(
            fixture, fixture["arguments"], "exactly three prior reviews"
        )

    def test_fourth_review_rejects_missing_and_relocated_ancestors(self) -> None:
        fixture = self.fourth_review_fixture()
        for option in ("--epoch-zero-state", "--epoch-one-state"):
            with self.subTest(option=option):
                arguments = list(fixture["arguments"])
                arguments[arguments.index(option) + 1] = str(self.base / "absent-ancestor.json")
                self.assert_final_refused_without_consumption(
                    fixture, arguments, "No such file"
                )
        copied_middle = self.base / "copied-epoch-one.json"
        copied_middle.write_bytes(fixture["middle"].read_bytes())
        copied_middle.chmod(0o600)
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--epoch-one-state") + 1] = str(copied_middle)
        self.assert_final_refused_without_consumption(
            fixture, arguments, "does not bind the prior continuation"
        )

    def test_fourth_review_keeps_the_predecessors_reviewer_registry_identity(self) -> None:
        fixture = self.fourth_review_fixture()
        copied = self.base / "copied-fourth-reviewers.jsonl"
        copied.write_bytes(self.registry.read_bytes())
        copied.chmod(0o600)
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--reviewer-registry") + 1] = str(copied)
        self.assert_final_refused_without_consumption(fixture, arguments, "copied to another path")
        replacement = self.base / "replacement-fourth-reviewers.jsonl"
        self.run_cli("registry-init", "--output", str(replacement), check=True)
        original_registry = STATE_MODULE.read_reviewer_registry(self.registry)
        replacement_registry = STATE_MODULE.read_reviewer_registry(replacement)
        previous = replacement_registry["event_chain_digest"]
        with replacement.open("ab") as handle:
            for original_event in original_registry["events"]:
                event = {
                    **original_event,
                    "registry_id": replacement_registry["header"]["registry_id"],
                    "previous_event_digest": previous,
                }
                event["event_digest"] = STATE_MODULE.canonical_digest(
                    {key: value for key, value in event.items() if key != "event_digest"}
                )
                handle.write(STATE_MODULE.canonical_registry_record(event))
                previous = event["event_digest"]
        replacement_registry = STATE_MODULE.read_reviewer_registry(replacement)
        self.assertEqual(len(replacement_registry["events"]), 3)
        authorization = json.loads(fixture["authorization"].read_text())
        authorization["reviewer_registry"] = STATE_MODULE.reviewer_registry_reference(
            replacement_registry
        )
        fixture["authorization"].write_text(json.dumps(authorization))
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--reviewer-registry") + 1] = str(replacement)
        self.assert_final_refused_without_consumption(fixture, arguments, "registry")

    def test_fourth_review_requires_both_continuation_edges_and_all_review_admissions(self) -> None:
        fixture = self.fourth_review_fixture()
        original = self.continuation_registry.read_bytes()
        self.continuation_registry.write_bytes(b"".join(original.splitlines(keepends=True)[:2]))
        self.assert_final_refused_without_consumption(
            fixture, fixture["arguments"], "does not bind the prior continuation"
        )
        self.continuation_registry.write_bytes(original)
        authorization = json.loads(fixture["authorization"].read_text())
        registry = STATE_MODULE.read_reviewer_registry(self.registry)
        authorization["reviewer_registry"].update(
            event_count=2, event_chain_digest=registry["events"][1]["event_digest"]
        )
        fixture["authorization"].write_text(json.dumps(authorization))
        self.assert_final_refused_without_consumption(
            fixture, fixture["arguments"], "omits a prior formal review"
        )

    def test_fourth_review_refuses_missing_child_after_consumption(self) -> None:
        fixture = self.fourth_review_fixture()
        unconsumed_registry = self.continuation_registry.read_bytes()
        three_review_prefix = self.registry.read_bytes()
        self.run_cli(*fixture["arguments"], check=True)
        original = fixture["child"].read_bytes()
        registry_before = self.continuation_registry.read_bytes()
        fixture["child"].unlink()
        self.assert_final_refused_without_consumption(
            fixture, fixture["arguments"], "cannot recover a missing consumed child"
        )
        self.assertEqual(self.registry.read_bytes(), three_review_prefix)
        self.assertEqual(self.continuation_registry.read_bytes(), registry_before)
        fixture["child"].write_bytes(original)
        fixture["child"].chmod(0o600)
        self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "fourth-before-lost-state"
        )
        reviewers_before = self.registry.read_bytes()
        fixture["child"].unlink()
        self.assert_final_refused_without_consumption(
            fixture, fixture["arguments"], "cannot recover an already reviewed child"
        )
        self.assertEqual(self.registry.read_bytes(), reviewers_before)
        self.assertEqual(self.continuation_registry.read_bytes(), registry_before)
        self.registry.write_bytes(three_review_prefix)
        self.assert_final_refused_without_consumption(
            fixture, fixture["arguments"], "cannot recover a missing consumed child"
        )
        self.registry.write_bytes(reviewers_before)
        self.continuation_registry.write_bytes(unconsumed_registry)
        self.assert_final_refused_without_consumption(
            fixture, fixture["arguments"], "cannot recover an already reviewed child"
        )

    def test_generated_fourth_review_refuses_missing_child_after_consumption(self) -> None:
        generated = ROOT / "template/.project-agent-workflow/scripts/plan-execution-state.py"
        with mock.patch.dict(globals(), {"STATE_SCRIPT": generated}):
            self.test_fourth_review_refuses_missing_child_after_consumption()

    def test_fourth_review_consumes_only_one_concurrent_child(self) -> None:
        fixture = self.fourth_review_fixture()
        fork = list(fixture["arguments"])
        fork_path = self.base / "fourth-fork.json"
        fork_authorization = self.continuation_authorization_fixture(
            fixture["stopped"], fork_path, "fourth-fork", final=True, fourth=True
        )
        fork[1] = str(fork_path)
        fork[fork.index("--run-id") + 1] = "fourth-fork"
        fork[fork.index("--authorization") + 1] = str(fork_authorization)
        before = {name: fixture[name].read_bytes() for name in ("origin", "middle", "stopped")}
        processes = [
            subprocess.Popen(
                [sys.executable, str(STATE_SCRIPT), *arguments], cwd=self.repo,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            for arguments in (fixture["arguments"], fork)
        ]
        try:
            outputs = [process.communicate(timeout=15) for process in processes]
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                    process.communicate()
        self.assertEqual(sorted(process.returncode for process in processes), [0, 1], outputs)
        self.assertEqual(sum(path.exists() for path in (fixture["child"], fork_path)), 1)
        self.assertEqual(len(STATE_MODULE.read_continuation_registry(self.continuation_registry)["events"]), 3)
        for name, content in before.items():
            self.assertEqual(fixture[name].read_bytes(), content)

    def test_fourth_review_checks_the_new_ancestor_path_and_its_lock(self) -> None:
        fixture = self.fourth_review_fixture()
        alias = self.base / "fourth-input-alias"
        alias.symlink_to(self.base, target_is_directory=True)
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--epoch-one-state") + 1] = str(alias / fixture["middle"].name)
        self.assert_final_refused_without_consumption(fixture, arguments, "symlink")
        arguments = list(fixture["arguments"])
        arguments[1] = str(fixture["middle"])
        self.assert_final_refused_without_consumption(fixture, arguments, "aliases an input")
        lock_alias = Path(str(fixture["middle"]) + ".lock")
        lock_alias.unlink()
        lock_alias.symlink_to(self.registry)
        self.assert_final_refused_without_consumption(fixture, fixture["arguments"], "symlink")

    def test_fourth_review_schema_has_exact_bounds(self) -> None:
        fixture = self.fourth_review_fixture()
        self.run_cli(*fixture["arguments"], check=True)
        epoch = STATE_MODULE.execution_epoch(STATE_MODULE.read_state(fixture["child"]))
        for key, value in (
            ("schema_version", 2), ("schema_version", 3.0), ("epoch", 2), ("epoch", 4),
            ("epoch", 3.0), ("predecessor_review_count", 2),
            ("predecessor_review_count", 4), ("predecessor_review_count", 3.0),
            ("cumulative_review_limit", 5), ("predecessor_source_head", ""),
            ("reviewer_registry", {}), ("extra", "not allowed"),
        ):
            with self.subTest(field=key, value=value):
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.validate_execution_epoch({**epoch, key: value})

    def test_fourth_review_has_no_continuation_after_an_uncleared_review(self) -> None:
        fixture = self.fourth_review_fixture()
        self.run_cli(*fixture["arguments"], check=True)
        self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "fourth-uncleared-review", medium=True
        )
        preserved = {
            path: path.read_bytes() for path in (
                fixture["origin"], fixture["middle"], fixture["stopped"], fixture["child"],
                self.registry, self.continuation_registry,
            )
        }
        for command in ("continue", "continue-final", "continue-fourth-review"):
            arguments = list(fixture["arguments"])
            arguments[0] = command
            arguments[1] = str(self.base / f"forbidden-{command}.json")
            arguments[arguments.index("--predecessor-state") + 1] = str(fixture["child"])
            if command != "continue-fourth-review":
                index = arguments.index("--epoch-one-state")
                del arguments[index:index + 2]
            if command == "continue":
                for option in ("--epoch-zero-state", "--reviewer-registry", "--source-head"):
                    index = arguments.index(option)
                    del arguments[index:index + 2]
            with self.subTest(command=command):
                refused = self.run_cli(*arguments)
                self.assertNotEqual(refused.returncode, 0)
                self.assertFalse(Path(arguments[1]).exists())
                for path, content in preserved.items():
                    self.assertEqual(path.read_bytes(), content)

    def test_final_epoch_schema_retains_historical_bounds(self) -> None:
        fixture = self.final_continuation_fixture()
        self.run_cli(*fixture["arguments"], check=True)
        epoch = STATE_MODULE.execution_epoch(STATE_MODULE.read_state(fixture["child"]))
        for key, value in (
            ("epoch", 3), ("epoch", 2.0), ("schema_version", 2.0),
            ("predecessor_review_count", 1), ("predecessor_review_count", 4),
            ("predecessor_review_count", 2.0), ("predecessor_review_count", 3.0),
            ("cumulative_review_limit", 5), ("predecessor_source_head", ""),
            ("reviewer_registry", {}),
            ("reviewer_registry", {**epoch["reviewer_registry"], "event_count": 2}),
            ("unrecognized", "field"),
        ):
            with self.subTest(field=key, value=value):
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.validate_execution_epoch({**epoch, key: value})
        historical = STATE_MODULE.execution_epoch(STATE_MODULE.read_state(fixture["stopped"]))
        with self.assertRaisesRegex(STATE_MODULE.StateError, "outside the supported bound"):
            STATE_MODULE.validate_execution_epoch({**historical, "epoch": 2})

    def test_final_continuation_refuses_an_exhausted_total(self) -> None:
        fixture = self.final_continuation_fixture(spent_all_reviews=True)
        before = self.continuation_registry.read_bytes()
        refused = self.run_cli(*fixture["arguments"])
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("one local review and one or two original reviews", refused.stderr)
        self.assertEqual(self.continuation_registry.read_bytes(), before)
        self.assertFalse(fixture["child"].exists())

    def test_final_continuation_refuses_two_local_reviews_even_with_three_total(self) -> None:
        fixture = self.final_continuation_fixture(origin_reviews=1, spent_all_reviews=True)
        before = {
            path: path.read_bytes() for path in (
                fixture["origin"], fixture["stopped"], self.registry, self.continuation_registry,
            )
        }
        refused = self.run_cli(*fixture["arguments"])
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("one local review and one or two original reviews", refused.stderr)
        self.assertFalse(fixture["child"].exists())
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)

    def test_final_continuation_has_no_further_epoch_after_an_uncleared_review(self) -> None:
        fixture = self.final_continuation_fixture()
        self.run_cli(*fixture["arguments"], check=True)
        self.staged_parent_review_fixture(
            fixture["child"], fixture["lifecycle"], "final-uncleared-review", medium=True
        )
        before = fixture["child"].read_bytes()
        registry_before = self.continuation_registry.read_bytes()
        arguments = list(fixture["arguments"])
        arguments[1] = str(self.base / "forbidden-next-epoch.json")
        arguments[arguments.index("--predecessor-state") + 1] = str(fixture["child"])
        refused = self.run_cli(*arguments)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("epoch one", refused.stderr)
        self.assertEqual(fixture["child"].read_bytes(), before)
        self.assertEqual(self.continuation_registry.read_bytes(), registry_before)

    def test_final_continuation_requires_the_complete_existing_reviewer_registry(self) -> None:
        fixture = self.final_continuation_fixture()
        original = json.loads(fixture["authorization"].read_text())
        before = self.continuation_registry.read_bytes()
        self.continuation_registry.write_bytes(before.splitlines(keepends=True)[0])
        refused = self.run_cli(*fixture["arguments"])
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("does not bind the prior continuation", refused.stderr)
        self.assertFalse(fixture["child"].exists())
        self.continuation_registry.write_bytes(before)
        registry = STATE_MODULE.read_reviewer_registry(self.registry)
        original["reviewer_registry"].update(
            event_count=0, event_chain_digest=registry["header"]["genesis_digest"]
        )
        fixture["authorization"].write_text(json.dumps(original))
        refused = self.run_cli(*fixture["arguments"])
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("omits a prior formal review", refused.stderr)
        self.assertEqual(self.continuation_registry.read_bytes(), before)
        self.assertFalse(fixture["child"].exists())

    def test_final_continuation_rejects_changed_committed_plan_bytes(self) -> None:
        fixture = self.final_continuation_fixture()
        plan_before = self.plan.read_bytes()
        self.plan.write_bytes(plan_before + b"\nchanged committed plan\n")
        subprocess.run(["git", "add", str(self.plan)], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "changed plan"], cwd=self.repo, check=True)
        self.plan.write_bytes(plan_before)
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        authorization = json.loads(fixture["authorization"].read_text())
        authorization["source_head"] = head
        fixture["authorization"].write_text(json.dumps(authorization))
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--source-head") + 1] = head
        before = self.continuation_registry.read_bytes()
        refused = self.run_cli(*arguments)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("unchanged committed plan bytes", refused.stderr)
        self.assertEqual(self.continuation_registry.read_bytes(), before)

    def test_final_continuation_refuses_an_unrelated_source_with_identical_plan_bytes(self) -> None:
        fixture = self.final_continuation_fixture()
        unrelated = subprocess.check_output(
            ["git", "commit-tree", f"{self.head}^{{tree}}"],
            cwd=self.repo, input="unrelated source\n", text=True,
        ).strip()
        subprocess.run(["git", "checkout", "--detach", "-q", unrelated], cwd=self.repo, check=True)
        authorization = json.loads(fixture["authorization"].read_text())
        authorization["source_head"] = unrelated
        fixture["authorization"].write_text(json.dumps(authorization))
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--source-head") + 1] = unrelated
        before = self.continuation_registry.read_bytes()
        refused = self.run_cli(*arguments)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("not a verified descendant", refused.stderr)
        self.assertEqual(self.continuation_registry.read_bytes(), before)
        self.assertFalse(fixture["child"].exists())

    def test_final_continuation_consumes_one_of_two_concurrent_children(self) -> None:
        fixture = self.final_continuation_fixture()
        fork = list(fixture["arguments"])
        fork_path = self.base / "concurrent-final-fork.json"
        fork_authorization = self.continuation_authorization_fixture(
            fixture["stopped"], fork_path, "concurrent-final-fork", final=True
        )
        fork[1] = str(fork_path)
        fork[fork.index("--run-id") + 1] = "concurrent-final-fork"
        fork[fork.index("--authorization") + 1] = str(fork_authorization)
        before = fixture["stopped"].read_bytes()
        processes = [
            subprocess.Popen(
                [sys.executable, str(STATE_SCRIPT), *arguments],
                cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            for arguments in (fixture["arguments"], fork)
        ]
        try:
            outputs = [process.communicate(timeout=15) for process in processes]
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                    process.communicate()
        self.assertEqual(sorted(process.returncode for process in processes), [0, 1], outputs)
        self.assertEqual(sum(path.exists() for path in (fixture["child"], fork_path)), 1)
        self.assertEqual(fixture["stopped"].read_bytes(), before)
        registry = STATE_MODULE.read_continuation_registry(self.continuation_registry)
        self.assertEqual(len(registry["events"]), 2)

    def test_final_continuation_refuses_occupied_or_aliased_destinations_before_consumption(self) -> None:
        fixture = self.final_continuation_fixture()
        registry_before = self.continuation_registry.read_bytes()
        stopped_before = fixture["stopped"].read_bytes()
        for source in (
            fixture["stopped"], fixture["origin"], fixture["authorization"],
            fixture["lifecycle"], self.continuation_registry, self.registry,
        ):
            with self.subTest(source=source.name):
                arguments = list(fixture["arguments"])
                arguments[1] = str(source)
                refused = self.run_cli(*arguments)
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn("aliases an input", refused.stderr)
                self.assertEqual(self.continuation_registry.read_bytes(), registry_before)
        fixture["child"].write_bytes(b"unrelated retained file\n")
        refused = self.run_cli(*fixture["arguments"])
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("already occupied", refused.stderr)
        self.assertEqual(fixture["child"].read_bytes(), b"unrelated retained file\n")
        self.assertEqual(fixture["stopped"].read_bytes(), stopped_before)
        self.assertEqual(self.continuation_registry.read_bytes(), registry_before)

    def forged_final_history_fixture(self, *, graft: bool) -> dict:
        fixture = self.final_continuation_fixture()
        unrelated = subprocess.check_output(
            ["git", "commit-tree", f"{self.head}^{{tree}}"],
            cwd=self.repo, input="unrelated terminal source\n", text=True,
        ).strip()
        subprocess.run(["git", "checkout", "--detach", "-q", unrelated], cwd=self.repo, check=True)
        if graft:
            (self.repo / ".git/info/grafts").write_text(f"{unrelated} {self.head}\n")
        else:
            replacement = subprocess.check_output(
                ["git", "commit-tree", f"{self.head}^{{tree}}", "-p", self.head],
                cwd=self.repo, input="replacement terminal source\n", text=True,
            ).strip()
            subprocess.run(["git", "replace", unrelated, replacement], cwd=self.repo, check=True)
        apparent_ancestor = subprocess.run(
            ["git", "merge-base", "--is-ancestor", self.head, unrelated],
            cwd=self.repo, check=False, capture_output=True, text=True,
            env=STATE_MODULE.sanitized_git_environment(),
        )
        self.assertEqual(apparent_ancestor.returncode, 0, apparent_ancestor.stderr)
        authorization = json.loads(fixture["authorization"].read_text())
        authorization["source_head"] = unrelated
        fixture["authorization"].write_text(json.dumps(authorization))
        fixture["arguments"][fixture["arguments"].index("--source-head") + 1] = unrelated
        return fixture

    def assert_final_refused_without_consumption(
        self, fixture: dict, arguments: list[str], reason: str,
    ) -> None:
        preserved = {
            path: path.read_bytes() for path in (
                fixture["origin"], fixture["stopped"], self.continuation_registry, self.registry,
            )
        }
        refused = self.run_cli(*arguments)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn(reason, refused.stderr)
        for path, before in preserved.items():
            self.assertEqual(path.read_bytes(), before)
        self.assertFalse(fixture["child"].exists())

    def test_final_continuation_refuses_replace_ref_ancestry(self) -> None:
        fixture = self.forged_final_history_fixture(graft=False)
        self.assert_final_refused_without_consumption(
            fixture, fixture["arguments"], "not a verified descendant"
        )

    def test_final_continuation_refuses_grafted_ancestry(self) -> None:
        fixture = self.forged_final_history_fixture(graft=True)
        self.assert_final_refused_without_consumption(
            fixture, fixture["arguments"], "not a verified descendant"
        )

    def test_final_continuation_refuses_a_symlinked_lifecycle_alias(self) -> None:
        fixture = self.final_continuation_fixture()
        alias = self.base / "external-alias"
        alias.symlink_to(self.base, target_is_directory=True)
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--lifecycle-state") + 1] = str(alias / fixture["child"].name)
        self.assert_final_refused_without_consumption(fixture, arguments, "symlink")

    def test_final_continuation_refuses_a_symlinked_repository_lifecycle(self) -> None:
        fixture = self.final_continuation_fixture()
        alias = self.base / "repository-alias"
        alias.symlink_to(self.repo, target_is_directory=True)
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--lifecycle-state") + 1] = str(alias / "lifecycle.json")
        self.assert_final_refused_without_consumption(fixture, arguments, "symlink")
        self.assertFalse((self.repo / "lifecycle.json").exists())

    def test_final_continuation_refuses_symlink_components_for_every_input(self) -> None:
        fixture = self.final_continuation_fixture()
        alias = self.base / "input-alias"
        alias.symlink_to(self.base, target_is_directory=True)
        positions = [1] + [
            fixture["arguments"].index(option) + 1 for option in (
                "--predecessor-state", "--epoch-zero-state", "--continuation-registry",
                "--reviewer-registry", "--authorization", "--lifecycle-state",
            )
        ]
        for position in positions:
            with self.subTest(position=position):
                arguments = list(fixture["arguments"])
                arguments[position] = str(alias / Path(arguments[position]).relative_to(self.base))
                self.assert_final_refused_without_consumption(fixture, arguments, "symlink")

    def test_final_continuation_refuses_canonical_path_aliases(self) -> None:
        fixture = self.final_continuation_fixture()
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--lifecycle-state") + 1] = "//" + str(fixture["child"]).lstrip("/")
        self.assert_final_refused_without_consumption(fixture, arguments, "aliases an input")

    def test_final_continuation_refuses_derived_lock_path_aliases(self) -> None:
        fixture = self.final_continuation_fixture()
        arguments = list(fixture["arguments"])
        arguments[arguments.index("--lifecycle-state") + 1] = str(fixture["child"]) + ".lock"
        self.assert_final_refused_without_consumption(fixture, arguments, "lock path")

    def test_final_continuation_refuses_symlinked_input_lock_paths(self) -> None:
        fixture = self.final_continuation_fixture()
        Path(str(fixture["lifecycle"]) + ".lock").symlink_to(self.continuation_registry)
        self.assert_final_refused_without_consumption(fixture, fixture["arguments"], "symlink")

    def test_final_continuation_refuses_hardlinked_lock_aliases(self) -> None:
        fixture = self.final_continuation_fixture()
        lock_path = Path(str(fixture["child"]) + ".lock")
        lock_path.touch(mode=0o600)
        os.link(lock_path, fixture["lifecycle"])
        self.assert_final_refused_without_consumption(fixture, fixture["arguments"], "single-link")

    def test_same_plan_continuation_requires_preflight_and_refuses_replay(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "continuation-source", mode="parent_direct", require_preflight=True
        )
        (self.repo / "allowed.txt").write_text("continued candidate\n", encoding="utf-8")
        plan_digest = digest(self.plan.read_text())
        invariant = digest("one invariant")
        source_target = digest(
            subprocess.check_output(
                [
                    "git", "diff", "--binary", "--full-index",
                    self.head, "--", "allowed.txt",
                ],
                cwd=self.repo,
            )
        )
        source_identity = STATE_MODULE.canonical_digest(
            {
                "implementation_mode": "parent_direct",
                "source_head": self.head,
                "admitted_diff_digest": source_target,
            }
        )
        source_preflight = self.base / "continuation-source-preflight.json"
        source_preflight.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "plan_digest": plan_digest,
                    "review_target_digest": source_target,
                    "review_identity_digest": source_identity,
                    "applicable_specification_digests": [
                        digest((self.repo / "AGENTS.md").read_bytes())
                    ],
                    "cases": [
                        {
                            "id": "source-target",
                            "result": "passed",
                            "evidence_digest": digest("source preflight"),
                        }
                    ],
                },
                sort_keys=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        source_preflight.chmod(0o600)
        source_preflight_result = self.run_cli(
            "preflight", str(state), "--run-id", run_id,
            "--event-id", "continuation-source-preflight",
            "--implementation-mode", "parent_direct",
            "--preflight-evidence", str(source_preflight),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(
            source_preflight_result.returncode, 0, source_preflight_result.stderr
        )
        for round_value, severities in ((1, []), (2, ["Medium"])):
            receipt = self.review_receipt(
                f"continuation-source-{round_value}",
                plan_digest,
                round_value=round_value,
            )
            arguments = [
                "review", str(state), "--run-id", run_id,
                "--event-id", f"continuation-source-{round_value}",
                "--implementation-mode", "parent_direct",
                "--review-receipt", str(receipt),
                "--review-resource-manifest", str(self.review_manifests[receipt]),
                "--invariant-digest", invariant,
                "--lifecycle-state", str(lifecycle),
            ]
            for severity in severities:
                arguments.extend(("--finding-severity", severity))
            self.set_receipt_verdict(receipt, verdict_message(severities))
            reviewed = self.run_cli(*arguments)
            self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        stopped_bytes = state.read_bytes()
        stopped = json.loads(stopped_bytes)
        self.assertEqual(stopped["state"], "descope_pending")

        registry = self.continuation_registry
        registry_header = json.loads(
            registry.read_text(encoding="utf-8").splitlines()[0]
        )
        child = self.base / "continuation-child.json"
        child_lifecycle = self.base / "continuation-child-lifecycle.json"
        child_run = "run-continuation-child"
        authorization = self.base / "continuation-authorization.json"
        authorization.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "plan_path": "docs/plan/active/001-test.md",
                    "plan_digest": plan_digest,
                    "source_head": self.head,
                    "primary_invariant_digest": invariant,
                    "implementation_mode": "parent_direct",
                    "predecessor_state_digest": digest(stopped_bytes),
                    "predecessor_run_id": run_id,
                    "predecessor_event_chain_digest": stopped["event_chain_digest"],
                    "next_epoch": 1,
                    "child_run_id": child_run,
                    "child_state_path_digest": digest(str(child.absolute())),
                    "continuation_registry_identity_digest": registry_header[
                        "genesis_digest"
                    ],
                    "cumulative_review_limit": 4,
                    "owner_authorization": "Continue this unchanged plan once.",
                },
                sort_keys=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        authorization.chmod(0o644)
        insecure = self.run_cli(
            "continue", str(child),
            "--predecessor-state", str(state),
            "--continuation-registry", str(registry),
            "--authorization", str(authorization),
            "--run-id", child_run,
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(insecure.returncode, 0)
        self.assertIn("single-link mode-0600 regular file", insecure.stderr)
        authorization.chmod(0o600)
        copied_registry = self.base / "copied-continuation-registry.jsonl"
        shutil.copyfile(registry, copied_registry)
        copied_registry.chmod(0o600)
        copied = self.run_cli(
            "continue", str(child),
            "--predecessor-state", str(state),
            "--continuation-registry", str(copied_registry),
            "--authorization", str(authorization),
            "--run-id", child_run,
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(copied.returncode, 0)
        self.assertIn("identity mismatch", copied.stderr)
        hard_linked_authorization = self.base / "hard-linked-authorization.json"
        os.link(authorization, hard_linked_authorization)
        hard_linked = self.run_cli(
            "continue", str(child),
            "--predecessor-state", str(state),
            "--continuation-registry", str(registry),
            "--authorization", str(hard_linked_authorization),
            "--run-id", child_run,
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(hard_linked.returncode, 0)
        self.assertIn("single-link mode-0600 regular file", hard_linked.stderr)
        hard_linked_authorization.unlink()
        registry_before_invalid_run = registry.read_bytes()
        invalid_run = self.run_cli(
            "continue", str(child),
            "--predecessor-state", str(state),
            "--continuation-registry", str(registry),
            "--authorization", str(authorization),
            "--run-id", "invalid/run",
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(invalid_run.returncode, 0)
        self.assertEqual(registry.read_bytes(), registry_before_invalid_run)
        continued = self.run_cli(
            "continue", str(child),
            "--predecessor-state", str(state),
            "--continuation-registry", str(registry),
            "--authorization", str(authorization),
            "--run-id", child_run,
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertEqual(continued.returncode, 0, continued.stderr)
        self.assertEqual(state.read_bytes(), stopped_bytes)
        child_payload = json.loads(child.read_text(encoding="utf-8"))
        epoch = child_payload["events"][0]["execution_epoch"]
        self.assertEqual(epoch["epoch"], 1)
        self.assertEqual(epoch["predecessor_review_count"], 2)
        with self.assertRaisesRegex(
            STATE_MODULE.StateError,
            "already continued",
        ):
            with mock.patch.object(
                STATE_MODULE, "repository_root", return_value=self.repo
            ):
                STATE_MODULE.consume_continuation_authorization(
                    registry,
                    plan_digest=plan_digest,
                    predecessor_state_digest=digest("checkpoint-advanced state"),
                    predecessor_run_id=run_id,
                    predecessor_genesis_digest=stopped["genesis_digest"],
                    predecessor_event_chain_digest=digest(
                        "checkpoint-advanced event chain"
                    ),
                    authorization_digest=digest(authorization.read_bytes()),
                    child_run_id="run-continuation-after-checkpoint",
                    child_state_path_digest=digest(
                        str(
                            (
                                self.base
                                / "continuation-after-checkpoint.json"
                            ).absolute()
                        )
                    ),
                    child_genesis_digest=digest("another child genesis"),
                    expected_registry_identity_digest=registry_header[
                        "genesis_digest"
                    ],
                )
        registry_before_wrong_identity = registry.read_bytes()
        with self.assertRaisesRegex(
            STATE_MODULE.StateError,
            "differs from the predecessor execution",
        ):
            with mock.patch.object(
                STATE_MODULE, "repository_root", return_value=self.repo
            ):
                STATE_MODULE.consume_continuation_authorization(
                    registry,
                    plan_digest=plan_digest,
                    predecessor_state_digest=digest("other state"),
                    predecessor_run_id="run-other-predecessor",
                    predecessor_genesis_digest=digest("other predecessor genesis"),
                    predecessor_event_chain_digest=digest("other event chain"),
                    authorization_digest=digest("other authorization"),
                    child_run_id="run-other-child",
                    child_state_path_digest=digest("other child path"),
                    child_genesis_digest=digest("other child genesis"),
                    expected_registry_identity_digest=digest("wrong registry"),
                )
        self.assertEqual(registry.read_bytes(), registry_before_wrong_identity)
        child.unlink()
        recovered = self.run_cli(
            "continue", str(child),
            "--predecessor-state", str(state),
            "--continuation-registry", str(registry),
            "--authorization", str(authorization),
            "--run-id", child_run,
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        repeated = self.run_cli(
            "continue", str(child),
            "--predecessor-state", str(state),
            "--continuation-registry", str(registry),
            "--authorization", str(authorization),
            "--run-id", child_run,
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        forked_path = self.run_cli(
            "continue", str(self.base / "same-child-different-state.json"),
            "--predecessor-state", str(state),
            "--continuation-registry", str(registry),
            "--authorization", str(authorization),
            "--run-id", child_run,
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(forked_path.returncode, 0)
        self.assertIn("authorization differs", forked_path.stderr)
        reformatted_predecessor = self.base / "reformatted-predecessor.json"
        reformatted_predecessor.write_text(
            json.dumps(stopped, sort_keys=True, indent=4) + "\n",
            encoding="utf-8",
        )
        reformatted = self.run_cli(
            "continue", str(self.base / "reformatted-child.json"),
            "--predecessor-state", str(reformatted_predecessor),
            "--continuation-registry", str(registry),
            "--authorization", str(authorization),
            "--run-id", child_run,
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(reformatted.returncode, 0)
        self.assertIn("not canonical", reformatted.stderr)
        rogue_registry = self.base / "rogue-continuation-registry.jsonl"
        rogue_initialized = self.run_cli(
            "continuation-registry-init", "--output", str(rogue_registry)
        )
        self.assertEqual(rogue_initialized.returncode, 0, rogue_initialized.stderr)
        rogue_header = json.loads(
            rogue_registry.read_text(encoding="utf-8").splitlines()[0]
        )
        rogue_authorization = self.base / "rogue-continuation-authorization.json"
        rogue_payload = json.loads(authorization.read_text(encoding="utf-8"))
        rogue_payload["child_run_id"] = "run-continuation-rogue"
        rogue_payload["child_state_path_digest"] = digest(
            str((self.base / "continuation-rogue.json").absolute())
        )
        rogue_payload["continuation_registry_identity_digest"] = rogue_header[
            "genesis_digest"
        ]
        rogue_authorization.write_text(
            json.dumps(rogue_payload, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
        rogue_authorization.chmod(0o600)
        rogue = self.run_cli(
            "continue", str(self.base / "continuation-rogue.json"),
            "--predecessor-state", str(state),
            "--continuation-registry", str(rogue_registry),
            "--authorization", str(rogue_authorization),
            "--run-id", "run-continuation-rogue",
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(self.base / "continuation-rogue-lifecycle.json"),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(rogue.returncode, 0)
        self.assertIn("differs from the predecessor execution", rogue.stderr)

        receipt = self.review_receipt(
            "continuation-child-review", plan_digest, round_value=1
        )
        blocked = self.run_cli(
            "review", str(child), "--run-id", child_run,
            "--event-id", "continuation-child-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", invariant,
            "--lifecycle-state", str(child_lifecycle),
        )
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("requires a passing adversarial preflight", blocked.stderr)

        target = digest(
            subprocess.check_output(
                [
                    "git", "diff", "--binary", "--full-index",
                    self.head, "--", "allowed.txt",
                ],
                cwd=self.repo,
            )
        )
        identity = STATE_MODULE.canonical_digest(
            {
                "implementation_mode": "parent_direct",
                "source_head": self.head,
                "admitted_diff_digest": target,
            }
        )
        evidence = self.base / "continuation-preflight.json"
        evidence.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "plan_digest": plan_digest,
                    "review_target_digest": target,
                    "review_identity_digest": identity,
                    "applicable_specification_digests": [
                        digest((self.repo / "AGENTS.md").read_bytes())
                    ],
                    "cases": [
                        {
                            "id": "stopped-ledger-immutable",
                            "result": "passed",
                            "evidence_digest": digest("preflight result"),
                        }
                    ],
                },
                sort_keys=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        evidence.chmod(0o600)
        preflight = self.run_cli(
            "preflight", str(child), "--run-id", child_run,
            "--event-id", "continuation-preflight",
            "--implementation-mode", "parent_direct",
            "--preflight-evidence", str(evidence),
            "--lifecycle-state", str(child_lifecycle),
        )
        self.assertEqual(preflight.returncode, 0, preflight.stderr)
        reviewed = self.run_cli(
            "review", str(child), "--run-id", child_run,
            "--event-id", "continuation-child-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", invariant,
            "--lifecycle-state", str(child_lifecycle),
        )
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)

        replay_authorization = self.base / "continuation-replay.json"
        replay_payload = json.loads(authorization.read_text(encoding="utf-8"))
        replay_payload["child_run_id"] = "run-continuation-fork"
        replay_payload["child_state_path_digest"] = digest(
            str((self.base / "continuation-fork.json").absolute())
        )
        replay_authorization.write_text(
            json.dumps(replay_payload, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
        replay_authorization.chmod(0o600)
        replayed = self.run_cli(
            "continue", str(self.base / "continuation-fork.json"),
            "--predecessor-state", str(state),
            "--continuation-registry", str(registry),
            "--authorization", str(replay_authorization),
            "--run-id", "run-continuation-fork",
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(self.base / "continuation-fork-lifecycle.json"),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(replayed.returncode, 0)
        self.assertIn("already continued", replayed.stderr)

        second_receipt = self.review_receipt(
            "continuation-child-review-2", plan_digest, round_value=2
        )
        self.set_receipt_verdict(second_receipt, verdict_message(["Medium"]))
        second_review = self.run_cli(
            "review", str(child), "--run-id", child_run,
            "--event-id", "continuation-child-review-2",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(second_receipt),
            "--review-resource-manifest", str(self.review_manifests[second_receipt]),
            "--invariant-digest", invariant,
            "--finding-severity", "Medium",
            "--lifecycle-state", str(child_lifecycle),
        )
        self.assertEqual(second_review.returncode, 0, second_review.stderr)
        exhausted = self.run_cli(
            "continue", str(self.base / "continuation-epoch-2.json"),
            "--predecessor-state", str(child),
            "--continuation-registry", str(registry),
            "--authorization", str(authorization),
            "--run-id", "run-continuation-epoch-2",
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(self.base / "continuation-epoch-2-lifecycle.json"),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(exhausted.returncode, 0)
        self.assertIn("epoch limit is exhausted", exhausted.stderr)

    def test_same_plan_continuation_accepts_one_review_and_rejects_zero(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "continuation-one-review", mode="parent_direct", require_preflight=True
        )
        (self.repo / "allowed.txt").write_text(
            "one-review continued candidate\n", encoding="utf-8"
        )
        plan_digest = digest(self.plan.read_text(encoding="utf-8"))
        invariant = digest("one invariant")
        target = digest(
            subprocess.check_output(
                [
                    "git", "diff", "--binary", "--full-index",
                    self.head, "--", "allowed.txt",
                ],
                cwd=self.repo,
            )
        )
        identity = STATE_MODULE.canonical_digest(
            {
                "implementation_mode": "parent_direct",
                "source_head": self.head,
                "admitted_diff_digest": target,
            }
        )
        preflight_evidence = self.base / "continuation-one-review-preflight.json"
        preflight_evidence.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "plan_digest": plan_digest,
                    "review_target_digest": target,
                    "review_identity_digest": identity,
                    "applicable_specification_digests": [
                        digest((self.repo / "AGENTS.md").read_bytes())
                    ],
                    "cases": [
                        {
                            "id": "one-review-lower-bound",
                            "result": "passed",
                            "evidence_digest": digest("one-review preflight"),
                        }
                    ],
                },
                sort_keys=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        preflight_evidence.chmod(0o600)
        preflight = self.run_cli(
            "preflight", str(state), "--run-id", run_id,
            "--event-id", "continuation-one-review-preflight",
            "--implementation-mode", "parent_direct",
            "--preflight-evidence", str(preflight_evidence),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(preflight.returncode, 0, preflight.stderr)

        receipt = self.review_receipt(
            "continuation-one-review", plan_digest,
            round_value=1, review_target=target,
        )
        self.set_receipt_verdict(receipt, verdict_message(["Medium"]))
        reviewed = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "continuation-one-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", invariant,
            "--finding-severity", "Medium",
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        stopped_bytes = state.read_bytes()
        stopped = json.loads(stopped_bytes)
        self.assertEqual(stopped["state"], "descope_pending")
        self.assertEqual(STATE_MODULE.formal_review_count(stopped), 1)

        registry_header = json.loads(
            self.continuation_registry.read_text(encoding="utf-8").splitlines()[0]
        )
        child = self.base / "continuation-one-review-child.json"
        child_lifecycle = self.base / "continuation-one-review-child-lifecycle.json"
        child_run = "run-continuation-one-review-child"
        authorization = self.base / "continuation-one-review-authorization.json"
        authorization.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "plan_path": "docs/plan/active/001-test.md",
                    "plan_digest": plan_digest,
                    "source_head": self.head,
                    "primary_invariant_digest": invariant,
                    "implementation_mode": "parent_direct",
                    "predecessor_state_digest": digest(stopped_bytes),
                    "predecessor_run_id": run_id,
                    "predecessor_event_chain_digest": stopped["event_chain_digest"],
                    "next_epoch": 1,
                    "child_run_id": child_run,
                    "child_state_path_digest": digest(str(child.absolute())),
                    "continuation_registry_identity_digest": registry_header[
                        "genesis_digest"
                    ],
                    "cumulative_review_limit": 4,
                    "owner_authorization": "Continue this unchanged plan once.",
                },
                sort_keys=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        authorization.chmod(0o600)
        continued = self.run_cli(
            "continue", str(child),
            "--predecessor-state", str(state),
            "--continuation-registry", str(self.continuation_registry),
            "--authorization", str(authorization),
            "--run-id", child_run,
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertEqual(continued.returncode, 0, continued.stderr)
        self.assertEqual(state.read_bytes(), stopped_bytes)
        child_payload = json.loads(child.read_text(encoding="utf-8"))
        child_epoch = child_payload["events"][0]["execution_epoch"]
        self.assertEqual(child_epoch["predecessor_review_count"], 1)
        self.assertEqual(child_epoch["cumulative_review_limit"], 4)

        zero_state, zero_lifecycle, zero_run = self.initialize_execution(
            "continuation-zero-review", mode="parent_direct", require_preflight=True
        )
        (self.repo / "allowed.txt").write_text("zero-review-stop\n", encoding="utf-8")
        zero_lifecycle_digest = self.materialize_parent_direct_lifecycle(
            zero_state, zero_lifecycle
        )
        zero_stopped = self.run_cli(
            "record", str(zero_state), "--run-id", zero_run,
            "--event-id", "continuation-zero-review-stop",
            "--event-type", "parent_review",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", zero_lifecycle_digest,
            "--lifecycle-state", str(zero_lifecycle),
            "--invariant-digest", invariant,
            "--finding-severity", "Medium",
            "--independent-review-receipt-digest", digest("non-formal-review"),
        )
        self.assertEqual(zero_stopped.returncode, 0, zero_stopped.stderr)
        zero_payload = json.loads(zero_state.read_text(encoding="utf-8"))
        self.assertEqual(zero_payload["state"], "descope_pending")
        self.assertEqual(STATE_MODULE.formal_review_count(zero_payload), 0)
        zero_continuation = self.run_cli(
            "continue", str(self.base / "continuation-zero-review-child.json"),
            "--predecessor-state", str(zero_state),
            "--continuation-registry", str(self.continuation_registry),
            "--authorization", str(authorization),
            "--run-id", "run-continuation-zero-review-child",
            "--plan", "docs/plan/active/001-test.md",
            "--lifecycle-state", str(self.base / "continuation-zero-review-lifecycle.json"),
            "--implementation-mode", "parent_direct",
        )
        self.assertNotEqual(zero_continuation.returncode, 0)
        self.assertIn(
            "requires exactly one or two prior formal reviews",
            zero_continuation.stderr,
        )

    def test_preflight_is_bound_to_the_exact_current_target(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "preflight-target",
            mode="parent_direct",
            require_preflight=True,
        )
        (self.repo / "allowed.txt").write_text("first target\n", encoding="utf-8")
        payload = json.loads(state.read_text(encoding="utf-8"))
        target = digest(
            subprocess.check_output(
                [
                    "git", "diff", "--binary", "--full-index",
                    self.head, "--", "allowed.txt",
                ],
                cwd=self.repo,
            )
        )
        identity = STATE_MODULE.canonical_digest(
            {
                "implementation_mode": "parent_direct",
                "source_head": self.head,
                "admitted_diff_digest": target,
            }
        )
        evidence = self.base / "preflight-target.json"
        evidence.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "plan_digest": digest(self.plan.read_text()),
                    "review_target_digest": target,
                    "review_identity_digest": identity,
                    "applicable_specification_digests": [
                        digest((self.repo / "AGENTS.md").read_bytes())
                    ],
                    "cases": [
                        {
                            "id": "target-one",
                            "result": "passed",
                            "evidence_digest": digest("target one"),
                        }
                    ],
                },
                sort_keys=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        evidence.chmod(0o600)
        recorded = self.run_cli(
            "preflight", str(state), "--run-id", run_id,
            "--event-id", "target-one",
            "--implementation-mode", "parent_direct",
            "--preflight-evidence", str(evidence),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        tampered = json.loads(state.read_text(encoding="utf-8"))
        preflight_event = tampered["events"][-1]
        preflight_event["preflight_evidence_digest"] = digest("forged evidence")
        preflight_event["event_digest"] = STATE_MODULE.canonical_digest(
            {
                key: preflight_event[key]
                for key in preflight_event
                if key != "event_digest"
            }
        )
        tampered["event_chain_digest"] = preflight_event["event_digest"]
        with self.assertRaisesRegex(
            STATE_MODULE.StateError,
            "preflight evidence digest mismatch",
        ):
            STATE_MODULE.validate_state(tampered)
        forged = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "forged-preflight",
            "--event-type", "adversarial_preflight",
            "--implementation-mode", "parent_direct",
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(forged.returncode, 0)
        policy = self.repo / "AGENTS.md"
        original_policy = policy.read_text(encoding="utf-8")
        policy.write_text("changed policy\n", encoding="utf-8")
        changed_spec_receipt = self.review_receipt(
            "preflight-changed-spec",
            digest(self.plan.read_text()),
            round_value=1,
        )
        changed_spec = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "changed-spec-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(changed_spec_receipt),
            "--review-resource-manifest",
            str(self.review_manifests[changed_spec_receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(changed_spec.returncode, 0)
        self.assertIn(
            "specifications differ from adversarial preflight",
            changed_spec.stderr,
        )
        policy.write_text(original_policy, encoding="utf-8")
        (self.repo / "allowed.txt").write_text("second target\n", encoding="utf-8")
        receipt = self.review_receipt(
            "preflight-stale-target",
            digest(self.plan.read_text()),
            round_value=1,
        )
        stale = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "stale-preflight-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(stale.returncode, 0)
        self.assertIn("requires a passing adversarial preflight", stale.stderr)

    def test_candidate_preflight_binds_admitted_candidate_identity(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "candidate-preflight",
            mode="candidate",
            require_preflight=True,
        )
        self.record_review_route_fixture(state, run_id, "candidate-preflight-route")
        attempt_id = "candidate-preflight-attempt"
        started = self.start_writable_attempt(
            state, lifecycle, run_id, attempt_id
        )
        self.assertEqual(started.returncode, 0, started.stderr)
        manifest = self.base / "candidate-preflight-manifest.json"
        manifest.write_text("{}\n", encoding="utf-8")
        target = digest("candidate patch")
        candidate_digest = digest(manifest.read_bytes())
        identity = STATE_MODULE.review_candidate_identity_digest(
            attempt_id, candidate_digest, target
        )
        evidence = self.base / "candidate-preflight-evidence.json"
        evidence.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "plan_digest": digest(self.plan.read_text()),
                    "review_target_digest": target,
                    "review_identity_digest": identity,
                    "applicable_specification_digests": [
                        digest((self.repo / "AGENTS.md").read_bytes())
                    ],
                    "cases": [
                        {
                            "id": "candidate-identity",
                            "result": "passed",
                            "evidence_digest": digest("candidate evidence"),
                        }
                    ],
                },
                sort_keys=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        evidence.chmod(0o600)
        args = SimpleNamespace(
            state=str(state),
            run_id=run_id,
            event_id="candidate-preflight",
            implementation_mode="candidate",
            preflight_evidence=str(evidence),
            candidate_manifest=str(manifest),
            lifecycle_state=str(lifecycle),
        )
        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            mock.patch.object(
                STATE_MODULE,
                "candidate_review_identity",
                return_value=(
                    target,
                    identity,
                    attempt_id,
                    candidate_digest,
                    [digest("worker receipt")],
                ),
            ),
        ):
            STATE_MODULE.record_adversarial_preflight(args)
        payload = json.loads(state.read_text(encoding="utf-8"))
        event = payload["events"][-1]
        self.assertEqual(event["event_type"], "adversarial_preflight")
        self.assertEqual(event["attempt_id"], attempt_id)
        self.assertEqual(event["candidate_digest"], candidate_digest)
        self.assertEqual(event["candidate_lifecycle_digest"], identity)

    def test_reviewer_registry_is_required_for_review_and_checkpoint(self) -> None:
        review = subprocess.run(
            [
                sys.executable, str(STATE_SCRIPT), "review", str(self.state),
                "--run-id", "run-1", "--event-id", "missing-registry",
                "--implementation-mode", "candidate",
                "--review-receipt", "missing-receipt",
                "--review-resource-manifest", "missing-manifest",
                "--candidate-manifest", "missing-candidate",
                "--invariant-digest", digest("one invariant"),
                "--lifecycle-state", str(self.lifecycle),
            ],
            cwd=self.repo, check=False, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertNotEqual(review.returncode, 0)
        self.assertIn("--reviewer-registry", review.stderr)

        checkpoint = subprocess.run(
            [
                sys.executable, str(STATE_SCRIPT), "checkpoint", str(self.state),
                "--run-id", "run-1", "--output", str(self.base / "missing.json"),
                "--boundary", "checked", "--resource-manifest", "missing-manifest",
            ],
            cwd=self.repo, check=False, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertNotEqual(checkpoint.returncode, 0)
        self.assertIn("--reviewer-registry", checkpoint.stderr)

    def test_reviewer_registry_supports_long_chains_and_rejects_copies(self) -> None:
        for index in range(80):
            STATE_MODULE.admit_reviewer_session(
                self.registry,
                reviewer_session_digest=digest(f"reviewer-{index}"),
                plan_digest=digest(f"plan-{index}"),
                run_id=f"run-{index}",
                event_id=f"review-{index}",
                execution_genesis_digest=digest(f"genesis-{index}"),
                review_receipt_digest=digest(f"receipt-{index}"),
                predecessor_reference=None,
            )
        registry = STATE_MODULE.read_reviewer_registry(self.registry)
        self.assertEqual(len(registry["events"]), 80)
        self.assertEqual(
            STATE_MODULE.reviewer_registry_reference(registry)["event_count"],
            80,
        )

        copied = self.base / "copied-registry.jsonl"
        shutil.copyfile(self.registry, copied)
        with self.assertRaisesRegex(
            STATE_MODULE.StateError,
            "copied to another path",
        ):
            STATE_MODULE.read_reviewer_registry(copied)

    def test_reviewer_registry_recovers_an_admission_without_a_ledger_event(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "registry-crash-recovery", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("registry recovery\n", encoding="utf-8")
        receipt = self.review_receipt(
            "registry-recovery",
            digest(self.plan.read_text()),
            round_value=1,
        )
        receipt_payload = json.loads(receipt.read_text(encoding="utf-8"))
        state_payload = json.loads(state.read_text(encoding="utf-8"))
        STATE_MODULE.admit_reviewer_session(
            self.registry,
            reviewer_session_digest=receipt_payload["reviewer_session_digest"],
            plan_digest=digest(self.plan.read_text()),
            run_id=run_id,
            event_id="registry-recovery",
            execution_genesis_digest=state_payload["genesis_digest"],
            review_receipt_digest=digest(receipt.read_bytes()),
            predecessor_reference=None,
        )
        recovered = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "registry-recovery",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        registry = STATE_MODULE.read_reviewer_registry(self.registry)
        self.assertEqual(len(registry["events"]), 1)
        with self.assertRaisesRegex(
            STATE_MODULE.StateError,
            "reviewer session cannot be reused across numbered plans",
        ):
            STATE_MODULE.admit_reviewer_session(
                self.registry,
                reviewer_session_digest=receipt_payload["reviewer_session_digest"],
                plan_digest=digest(self.plan.read_text()),
                run_id=run_id,
                event_id="registry-recovery",
                execution_genesis_digest=digest("different-ledger-genesis"),
                review_receipt_digest=digest(receipt.read_bytes()),
                predecessor_reference=None,
            )

    def test_invalid_review_event_does_not_modify_the_registry(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "invalid-registry-event", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("invalid registry event\n", encoding="utf-8")
        receipt = self.review_receipt(
            "invalid-registry-event",
            digest(self.plan.read_text()),
            round_value=1,
        )
        rejected = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "invalid/event",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("invalid event_id", rejected.stderr)
        registry = STATE_MODULE.read_reviewer_registry(self.registry)
        self.assertEqual(registry["events"], [])

    def test_checkpoint_binds_registry_and_rejects_reviewer_reuse(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "registry-parent", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("registry parent\n", encoding="utf-8")
        lifecycle_digest = self.materialize_parent_direct_lifecycle(state, lifecycle)
        self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "authoritative", "--event-type", "authoritative_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
            check=True,
        )
        review = self.review_receipt(
            "registry-shared",
            digest(self.plan.read_text()),
            round_value=1,
            reviewer_session="shared-reviewer",
        )
        self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "registry-shared",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(review),
            "--review-resource-manifest", str(self.review_manifests[review]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
            check=True,
        )
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "registry parent"], cwd=self.repo, check=True)
        checkpoint = self.base / "registry-checkpoint.json"
        self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(checkpoint), "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("registry-parent")),
            "--review-receipt", str(review),
            check=True,
        )
        checkpoint_payload = json.loads(checkpoint.read_text(encoding="utf-8"))
        self.assertEqual(
            set(checkpoint_payload["reviewer_registry"]),
            STATE_MODULE.REVIEWER_REGISTRY_REFERENCE_KEYS,
        )
        self.assertNotIn("reviewer_session_digests", checkpoint_payload)

        with self.assertRaisesRegex(
            STATE_MODULE.StateError,
            "reviewer session cannot be reused across numbered plans",
        ):
            STATE_MODULE.admit_reviewer_session(
                self.registry,
                reviewer_session_digest=digest("shared-reviewer"),
                plan_digest=digest(self.child_plan.read_text()),
                run_id="registry-child",
                event_id="registry-child-review",
                execution_genesis_digest=digest("registry-child-genesis"),
                review_receipt_digest=digest("child-receipt"),
                predecessor_reference=checkpoint_payload["reviewer_registry"],
            )

    def test_checkpoint_claim_rejects_a_registry_advanced_after_issuance(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "stale-registry-checkpoint", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("stale registry\n", encoding="utf-8")
        lifecycle_digest = self.materialize_parent_direct_lifecycle(state, lifecycle)
        self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "authoritative", "--event-type", "authoritative_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
            check=True,
        )
        review = self.review_receipt(
            "stale-registry-review",
            digest(self.plan.read_text()),
            round_value=1,
        )
        self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "stale-registry-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(review),
            "--review-resource-manifest", str(self.review_manifests[review]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
            check=True,
        )
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "stale registry"], cwd=self.repo, check=True)
        checked_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        checkpoint = self.base / "stale-registry-checkpoint.json"
        self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(checkpoint), "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("stale-registry")),
            "--review-receipt", str(review),
            check=True,
        )
        STATE_MODULE.admit_reviewer_session(
            self.registry,
            reviewer_session_digest=digest("later-reviewer"),
            plan_digest=digest("later-plan"),
            run_id="later-run",
            event_id="later-review",
            execution_genesis_digest=digest("later-genesis"),
            review_receipt_digest=digest("later-receipt"),
            predecessor_reference=None,
        )
        rejected = self.run_cli(
            "init", str(self.base / "stale-child.json"),
            "--run-id", "stale-child",
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--plan-digest", digest(self.child_plan.read_text()),
            "--source-head", checked_head,
            "--primary-invariant-digest", digest("child invariant"),
            "--lifecycle-state", str(self.base / "stale-child-lifecycle.json"),
            "--implementation-mode", "candidate",
            "--predecessor-state", str(state),
            "--predecessor-checkpoint", str(checkpoint),
            "--root-session-manifest", str(
                self.resource_manifest("stale-child", session="stale-child")
            ),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("advanced or diverged", rejected.stderr)

    def test_normal_checkpoint_reserves_capacity_before_writing_output(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "checkpoint-capacity", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("checkpoint capacity\n", encoding="utf-8")
        lifecycle_digest = self.materialize_parent_direct_lifecycle(state, lifecycle)
        self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "authoritative", "--event-type", "authoritative_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
            check=True,
        )
        review = self.review_receipt(
            "checkpoint-capacity-review",
            digest(self.plan.read_text()),
            round_value=1,
        )
        self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "checkpoint-capacity-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(review),
            "--review-resource-manifest", str(self.review_manifests[review]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
            check=True,
        )
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "checkpoint capacity"], cwd=self.repo, check=True)
        payload = json.loads(state.read_text(encoding="utf-8"))
        while len(payload["events"]) < STATE_MODULE.MAX_EVENTS - 2:
            last = payload["events"][-1]
            event = dict(payload["events"][0])
            sequence = len(payload["events"]) + 1
            event.update({
                "sequence": sequence,
                "event_id": f"capacity-padding-{sequence}",
                "event_type": "elapsed_checkpoint",
                "invariant_digests": [],
                "finding_severities": [],
                "independent_review_receipt_digest": "",
                "candidate_lifecycle_digest": "",
                "elapsed_seconds": 0.0,
                "monotonic_ns": last["monotonic_ns"] + 1,
                "previous_event_digest": last["event_digest"],
            })
            event["event_digest"] = digest(json.dumps(
                {key: value for key, value in event.items() if key != "event_digest"},
                sort_keys=True,
                separators=(",", ":"),
            ))
            payload["events"].append(event)
        payload["last_monotonic_ns"] = payload["events"][-1]["monotonic_ns"]
        payload["event_chain_digest"] = payload["events"][-1]["event_digest"]
        STATE_MODULE.validate_state(payload)
        state.write_text(json.dumps(payload), encoding="utf-8")
        output = self.base / "capacity-checkpoint.json"
        rejected = self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(output), "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("checkpoint-capacity")),
            "--review-receipt", str(review),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("reserved event capacity", rejected.stderr)
        self.assertFalse(output.exists())

    def test_migration_compatibility_suffix_crosses_each_budget_boundary(self) -> None:
        sequence = [
            "session_checkpoint_migrated",
            "session_checkpoint_claimed",
            "successor_claimed",
        ]
        for migration_sequence in (62, 63, 64):
            with self.subTest(migration_sequence=migration_sequence):
                events = [
                    {"event_type": "elapsed_checkpoint"}
                    for _ in range(migration_sequence - 1)
                ]
                events.extend({"event_type": event_type} for event_type in sequence)
                STATE_MODULE.validate_event_budget(events)
        with self.assertRaisesRegex(
            STATE_MODULE.StateError,
            "compatibility suffix",
        ):
            STATE_MODULE.validate_event_budget(
                [{"event_type": "elapsed_checkpoint"} for _ in range(64)]
                + [{"event_type": "session_checkpoint_claimed"}]
            )

    def test_legacy_checkpoint_migrates_into_the_reviewer_registry(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "legacy-checkpoint", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("legacy checkpoint\n", encoding="utf-8")
        lifecycle_digest = self.materialize_parent_direct_lifecycle(state, lifecycle)
        self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "authoritative", "--event-type", "authoritative_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
            check=True,
        )
        review = self.review_receipt(
            "legacy-checkpoint-review",
            digest(self.plan.read_text()),
            round_value=1,
        )
        self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "legacy-checkpoint-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(review),
            "--review-resource-manifest", str(self.review_manifests[review]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
            check=True,
        )
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "legacy checkpoint"], cwd=self.repo, check=True)
        current_checkpoint = self.base / "current-checkpoint.json"
        self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(current_checkpoint), "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("legacy-checkpoint")),
            "--review-receipt", str(review),
            check=True,
        )
        current = json.loads(current_checkpoint.read_text(encoding="utf-8"))
        legacy = {
            key: value for key, value in current.items()
            if key not in {"schema_version", "reviewer_registry", "checkpoint_digest"}
        }
        legacy["schema_version"] = 1
        legacy["reviewer_session_digests"] = [
            json.loads(review.read_text(encoding="utf-8"))["reviewer_session_digest"]
        ]
        legacy["checkpoint_digest"] = ""
        legacy["checkpoint_digest"] = STATE_MODULE.checkpoint_payload_digest(legacy)
        legacy_path = self.base / "legacy-checkpoint.json"
        legacy_path.write_text(json.dumps(legacy), encoding="utf-8")

        state_payload = json.loads(state.read_text(encoding="utf-8"))
        issuance = state_payload["events"][-1]
        self.assertEqual(issuance["event_type"], "session_checkpoint_emitted")
        issuance["candidate_digest"] = legacy["checkpoint_digest"]
        issuance["review_target_digest"] = legacy["checkpoint_digest"]
        issuance["event_digest"] = digest(json.dumps(
            {key: value for key, value in issuance.items() if key != "event_digest"},
            sort_keys=True,
            separators=(",", ":"),
        ))
        prior_events = state_payload["events"][:-1]
        padded_events = list(prior_events)
        for index in range(
            len(prior_events) + 1,
            STATE_MODULE.MAX_EVENTS,
        ):
            elapsed = dict(prior_events[0])
            elapsed.update({
                "sequence": index,
                "event_id": f"legacy-padding-{index}",
                "event_type": "elapsed_checkpoint",
                "invariant_digests": [],
                "finding_severities": [],
                "independent_review_receipt_digest": "",
                "candidate_lifecycle_digest": "",
                "elapsed_seconds": 0.0,
                "monotonic_ns": padded_events[-1]["monotonic_ns"] + 1,
                "previous_event_digest": padded_events[-1]["event_digest"],
            })
            elapsed["event_digest"] = digest(json.dumps(
                {key: value for key, value in elapsed.items() if key != "event_digest"},
                sort_keys=True,
                separators=(",", ":"),
            ))
            padded_events.append(elapsed)
        legacy["execution_event_chain_digest"] = padded_events[-1]["event_digest"]
        legacy["checkpoint_digest"] = ""
        legacy["checkpoint_digest"] = STATE_MODULE.checkpoint_payload_digest(legacy)
        legacy_path.write_text(json.dumps(legacy), encoding="utf-8")
        issuance["candidate_digest"] = legacy["checkpoint_digest"]
        issuance["review_target_digest"] = legacy["checkpoint_digest"]
        issuance["sequence"] = STATE_MODULE.MAX_EVENTS
        issuance["monotonic_ns"] = padded_events[-1]["monotonic_ns"] + 1
        issuance["previous_event_digest"] = padded_events[-1]["event_digest"]
        issuance["event_digest"] = digest(json.dumps(
            {key: value for key, value in issuance.items() if key != "event_digest"},
            sort_keys=True,
            separators=(",", ":"),
        ))
        padded_events.append(issuance)
        state_payload["events"] = padded_events
        state_payload["last_monotonic_ns"] = issuance["monotonic_ns"]
        state_payload["event_chain_digest"] = issuance["event_digest"]
        state.write_text(json.dumps(state_payload), encoding="utf-8")
        STATE_MODULE.validate_state(state_payload)

        claimed_state = self.base / "claimed-legacy-state.json"
        claimed_payload = json.loads(json.dumps(state_payload))
        claimed_issuance = dict(claimed_payload["events"][-1])
        claimed_payload["events"] = claimed_payload["events"][:2]
        claimed_legacy = dict(legacy)
        claimed_legacy["execution_event_chain_digest"] = claimed_payload["events"][-1][
            "event_digest"
        ]
        claimed_legacy["checkpoint_digest"] = ""
        claimed_legacy["checkpoint_digest"] = STATE_MODULE.checkpoint_payload_digest(
            claimed_legacy
        )
        claimed_legacy_path = self.base / "claimed-legacy-checkpoint.json"
        claimed_legacy_path.write_text(json.dumps(claimed_legacy), encoding="utf-8")
        claimed_issuance["sequence"] = 3
        claimed_issuance["monotonic_ns"] = (
            claimed_payload["events"][-1]["monotonic_ns"] + 1
        )
        claimed_issuance["previous_event_digest"] = claimed_payload["events"][-1][
            "event_digest"
        ]
        claimed_issuance["candidate_digest"] = claimed_legacy["checkpoint_digest"]
        claimed_issuance["review_target_digest"] = claimed_legacy["checkpoint_digest"]
        claimed_issuance["event_digest"] = digest(json.dumps(
            {
                key: value for key, value in claimed_issuance.items()
                if key != "event_digest"
            },
            sort_keys=True,
            separators=(",", ":"),
        ))
        claimed_payload["events"].append(claimed_issuance)
        claimed_payload["last_monotonic_ns"] = claimed_issuance["monotonic_ns"]
        claimed_payload["event_chain_digest"] = claimed_issuance["event_digest"]
        STATE_MODULE.append_checkpoint_event(
            claimed_payload,
            event_type="session_checkpoint_claimed",
            checkpoint=claimed_legacy,
            successor={
                "run_id": "claimed-child",
                "plan_digest": digest("claimed child plan"),
                "source_head": subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
                ).strip(),
                "primary_invariant_digest": digest("claimed child invariant"),
                "genesis_digest": digest("claimed child genesis"),
            },
        )
        claimed_state.write_text(json.dumps(claimed_payload), encoding="utf-8")
        claimed = self.run_cli(
            "migrate-checkpoint",
            "--legacy-checkpoint", str(claimed_legacy_path),
            "--state", str(claimed_state),
            "--reviewer-registry", str(self.registry),
            "--review-receipt", str(review),
            "--checkpoint-review-receipt", str(review),
            "--output", str(self.base / "claimed-migration.json"),
        )
        self.assertNotEqual(claimed.returncode, 0)
        self.assertIn("claimed legacy checkpoint cannot be migrated", claimed.stderr)

        migrated = self.base / "migrated-checkpoint.json"
        result = self.run_cli(
            "migrate-checkpoint",
            "--legacy-checkpoint", str(legacy_path),
            "--state", str(state),
            "--reviewer-registry", str(self.registry),
            "--review-receipt", str(review),
            "--checkpoint-review-receipt", str(review),
            "--output", str(migrated),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        migrated_payload = json.loads(migrated.read_text(encoding="utf-8"))
        self.assertEqual(
            migrated_payload["schema_version"],
            STATE_MODULE.SESSION_CHECKPOINT_SCHEMA_VERSION,
        )
        self.assertIn("reviewer_registry", migrated_payload)
        verified = self.run_cli(
            "verify-checkpoint", str(migrated), "--state", str(state)
        )
        self.assertEqual(verified.returncode, 0, verified.stderr)
        accepted_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        child_state = self.base / "legacy-migration-child.json"
        child_lifecycle = self.base / "legacy-migration-child-lifecycle.json"
        child_manifest = self.resource_manifest(
            "legacy-migration-child",
            session="legacy-migration-child",
        )
        initialized = self.run_cli(
            "init", str(child_state), "--run-id", "legacy-migration-child",
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--plan-digest", digest(self.child_plan.read_text()),
            "--source-head", accepted_head,
            "--primary-invariant-digest", digest("child invariant"),
            "--lifecycle-state", str(child_lifecycle),
            "--implementation-mode", "candidate",
            "--predecessor-state", str(state),
            "--predecessor-checkpoint", str(migrated),
            "--root-session-manifest", str(child_manifest),
        )
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        parent_after_claim = json.loads(state.read_text(encoding="utf-8"))
        self.assertEqual(
            [event["event_type"] for event in parent_after_claim["events"][-2:]],
            ["session_checkpoint_migrated", "session_checkpoint_claimed"],
        )
        started = self.run_cli(
            "start", str(child_state), "--run-id", "legacy-migration-child",
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--attempt-id", "legacy-migration-child-attempt",
            "--attempt-kind", "initial",
            "--predecessor-state", str(state),
            "--predecessor-checkpoint", str(migrated),
            "--root-session-manifest", str(child_manifest),
            "--lifecycle-state", str(child_lifecycle),
        )
        self.assertEqual(started.returncode, 0, started.stderr)

        parsed = STATE_MODULE.parser().parse_args([
            "migrate-checkpoint",
            "--legacy-checkpoint", str(legacy_path),
            "--state", str(state),
            "--reviewer-registry", str(self.registry),
            "--output", str(self.base / "zero-review-migration.json"),
        ])
        self.assertEqual(parsed.review_receipt, [])
        self.assertEqual(parsed.checkpoint_review_receipt, [])

    def record_review_route_fixture(self, state: Path, run_id: str, label: str) -> Path:
        payload = STATE_MODULE.read_state(state)
        packet = STATE_MODULE.review_route_probe_packet(payload)
        manifest = self.resource_manifest(
            label, session=label, review_packet_digest=STATE_MODULE.canonical_digest(packet)
        )
        self.record_route(state, run_id, manifest, label, check=True)
        return manifest

    def record_route(
        self, state: Path, run_id: str, manifest: Path, event_id: str, *, check: bool = False
    ) -> subprocess.CompletedProcess[str]:
        resources = json.loads(manifest.read_text())["resource_observations"]
        return self.run_cli(
            "review-route-check", str(state), "--run-id", run_id, "--event-id", event_id,
            "--probe-manifest", str(manifest), "--inheritance-evidence-digest",
            resources["evidence_digests"]["codex_hooks"], check=check,
        )

    def test_epoch_execution_refuses_writes_without_a_recorded_route_check(self) -> None:
        for mode in ("candidate", "parent_direct"):
            with self.subTest(mode=mode):
                state, lifecycle, run_id = self.initialize_execution(
                    f"missing-route-{mode}", mode=mode, require_preflight=True
                )
                before = state.read_bytes()
                result = self.run_cli(
                    "check", str(state), "--run-id", run_id,
                    "--operation", "execution", "--lifecycle-state", str(lifecycle),
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("recorded review-route check before writes", result.stderr)
                if mode == "candidate":
                    result = self.start_writable_attempt(
                        state, lifecycle, run_id, "unchecked-attempt"
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("recorded review-route check before writes", result.stderr)
                self.assertEqual(STATE_MODULE.read_state(state)["state"], "active")
                self.assertEqual(state.read_bytes(), before)

    def test_valid_review_route_releases_writes_without_admitting_a_review(self) -> None:
        for mode in ("candidate", "parent_direct"):
            with self.subTest(mode=mode):
                label = f"valid-route-{mode}"
                state, lifecycle, run_id = self.initialize_execution(
                    label, mode=mode, require_preflight=True
                )
                before = state.read_bytes()
                declaration = self.run_cli(
                    "review-route-packet", str(state), "--run-id", run_id, check=True
                )
                packet = STATE_MODULE.review_route_probe_packet(STATE_MODULE.read_state(state))
                self.assertEqual(declaration.stdout.splitlines(), [
                    f"ReviewPacket: {STATE_MODULE.canonical_digest(packet)}",
                    json.dumps(packet, sort_keys=True, separators=(",", ":")),
                ])
                self.assertEqual(state.read_bytes(), before)
                registry_before = self.registry.read_bytes()
                manifest = self.record_review_route_fixture(state, run_id, label)
                payload = STATE_MODULE.read_state(state)
                self.assertEqual(len(payload["events"]), 2)
                self.assertEqual(payload["events"][-1]["event_type"], "review_route_checked")
                evidence = payload["events"][-1]["review_route_evidence"]
                self.assertEqual(evidence["manifest_digest"], digest(manifest.read_bytes()))
                self.assertEqual(evidence["tool_call_count"], 3)
                self.assertEqual(evidence["inherited_turns"], 0)
                self.assertEqual(STATE_MODULE.formal_review_count(payload), 0)
                self.assertEqual(self.registry.read_bytes(), registry_before)
                self.run_cli(
                    "check", str(state), "--run-id", run_id, "--operation", "execution",
                    "--lifecycle-state", str(lifecycle), check=True,
                )
                before_replay = state.read_bytes()
                replay = self.record_route(state, run_id, manifest, "repeated-route")
                self.assertNotEqual(replay.returncode, 0)
                self.assertIn("already recorded", replay.stderr)
                self.assertEqual(state.read_bytes(), before_replay)
                if mode == "candidate":
                    started = self.start_writable_attempt(
                        state, lifecycle, run_id, "checked-attempt"
                    )
                    self.assertEqual(started.returncode, 0, started.stderr)

    def test_review_route_check_accepts_probe_evidence_without_a_verdict(self) -> None:
        for variant in ("no-transcript", "probe-reply", "default-fixture"):
            with self.subTest(variant=variant):
                label = f"route-evidence-{variant}"
                state, lifecycle, run_id = self.initialize_execution(
                    label, mode="parent_direct", require_preflight=True
                )
                packet = STATE_MODULE.review_route_probe_packet(STATE_MODULE.read_state(state))
                manifest = self.resource_manifest(
                    label, session=label,
                    review_packet_digest=STATE_MODULE.canonical_digest(packet),
                )
                if variant == "no-transcript":
                    self.unbind_review_transcript(manifest)
                elif variant == "probe-reply":
                    self.set_review_verdict(manifest, "ok")
                registry_before = self.registry.read_bytes()
                result = self.record_route(state, run_id, manifest, label)
                self.assertEqual(result.returncode, 0, result.stderr)
                payload = STATE_MODULE.read_state(state)
                self.assertEqual(payload["events"][-1]["event_type"], "review_route_checked")
                self.assertEqual(self.registry.read_bytes(), registry_before)

    def test_invalid_route_probe_leaves_no_check_or_registry_effect(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "rejected-route", mode="parent_direct", require_preflight=True
        )
        packet_digest = STATE_MODULE.canonical_digest(
            STATE_MODULE.review_route_probe_packet(STATE_MODULE.read_state(state))
        )
        before = state.read_bytes()
        registry_before = self.registry.read_bytes()
        cases = (
            ("missing-packet", None, 0, 3),
            ("wrong-packet", digest("another packet"), 0, 3),
            ("inherited-turn", packet_digest, 1, 3),
            ("zero-calls", packet_digest, 0, 0),
            ("unobserved-calls", packet_digest, 0, None),
        )
        for label, declared_packet, inherited_turns, count in cases:
            with self.subTest(case=label):
                manifest = self.resource_manifest(
                    label, session=label, review_packet_digest=declared_packet,
                    inherited_turns=inherited_turns,
                )
                payload = json.loads(manifest.read_text())
                payload["resource_observations"]["metrics"]["tool_call_count"] = (
                    {"status": "not_observed", "value": None, "provenance": "not_observed"}
                    if count is None else
                    {"status": "observed", "value": count, "provenance": "deterministic_proxy"}
                )
                manifest.write_text(json.dumps(payload))
                rejected = self.record_route(state, run_id, manifest, label)
                self.assertNotEqual(rejected.returncode, 0)
                self.assertEqual(state.read_bytes(), before)
                self.assertEqual(self.registry.read_bytes(), registry_before)
        refused = self.run_cli(
            "check", str(state), "--run-id", run_id, "--lifecycle-state", str(lifecycle)
        )
        self.assertNotEqual(refused.returncode, 0)

    def test_review_route_requires_and_accepts_current_group_authority(self) -> None:
        subprocess.run(
            ["git", "remote", "add", "origin", "https://example.invalid/owner/repo.git"],
            cwd=self.repo, check=True,
        )
        members = []
        for plan, plan_id, scope in (
            (self.plan, "001", "allowed.txt"),
            (self.child_plan, "002", "child.txt"),
        ):
            plan.write_text(
                "plan_purpose: implementation\n"
                + plan.read_text().replace("  - allowed.txt\n", f"  - {scope}\n")
            )
            members.append({
                "plan_id": plan_id,
                "plan_path": plan.relative_to(self.repo).as_posix(),
                "plan_digest": digest(plan.read_bytes()),
                "write_scope_digest": STATE_MODULE.canonical_digest([scope]),
            })
        target_ref = subprocess.check_output(
            ["git", "symbolic-ref", "HEAD"], cwd=self.repo, text=True
        ).strip()
        description = self.repo / "docs/plan/execution-groups/route.json"
        description.parent.mkdir()
        description.write_text(json.dumps({
            "schema_version": 1,
            "group_id": "route",
            "target_ref": target_ref,
            "declared_independence": "Separate fixture product files with no shared interface.",
            "members": members,
        }))
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "enroll route fixtures"], cwd=self.repo, check=True)
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        group_state = self.base / "route-group.json"
        permit = self.base / "route-permit.json"
        for arguments in (
            ["group-init", str(group_state), "--group-description",
             description.relative_to(self.repo).as_posix(), "--target-ref", target_ref,
             "--start-commit", head],
            ["permit-issue", str(group_state), "--member", members[0]["plan_path"],
             "--permit-id", "route-permit", "--workspace-digest", digest("route workspace"),
             "--output", str(permit)],
        ):
            subprocess.run(
                [sys.executable, str(GROUP_SCRIPT), *arguments], cwd=self.repo,
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
        state = self.base / "grouped-route-execution.json"
        lifecycle = self.base / "grouped-route-lifecycle.json"
        run_id = "grouped-route"
        authority = ["--group-permit", str(permit), "--group-state", str(group_state)]
        self.run_cli(
            "init", str(state), "--run-id", run_id, "--plan", members[0]["plan_path"],
            "--plan-digest", members[0]["plan_digest"], "--source-head", head,
            "--primary-invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle), "--implementation-mode", "parent_direct",
            "--require-adversarial-preflight", "--continuation-registry",
            str(self.continuation_registry), *authority, check=True,
        )
        packet = STATE_MODULE.review_route_probe_packet(STATE_MODULE.read_state(state))
        manifest = self.resource_manifest(
            "grouped-route-probe", review_packet_digest=STATE_MODULE.canonical_digest(packet)
        )
        evidence = json.loads(manifest.read_text())["resource_observations"]["evidence_digests"]
        arguments = [
            "review-route-check", str(state), "--run-id", run_id, "--event-id", "route",
            "--probe-manifest", str(manifest),
            "--inheritance-evidence-digest", evidence["codex_hooks"],
        ]
        before = state.read_bytes()
        for incomplete in ([], authority[:2], authority[2:]):
            with self.subTest(authority=incomplete):
                refused = self.run_cli(*arguments, *incomplete)
                self.assertEqual(refused.returncode, 1, refused.stderr)
                self.assertRegex(refused.stderr, "verified group member permit|live group execution state")
                self.assertEqual(state.read_bytes(), before)
        accepted = self.run_cli(*arguments, *authority)
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertEqual(STATE_MODULE.read_state(state)["events"][-1]["event_type"],
                         "review_route_checked")
        self.run_cli(
            "check", str(state), "--run-id", run_id, "--operation", "execution",
            "--lifecycle-state", str(lifecycle), *authority, check=True,
        )

    def test_route_probe_is_bound_to_one_execution_and_is_not_a_real_review(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "probe-owner", mode="parent_direct", require_preflight=True
        )
        manifest = self.record_review_route_fixture(state, run_id, "probe-runtime")
        other, _, other_run = self.initialize_execution(
            "probe-other", mode="parent_direct", require_preflight=True
        )
        other_before = other.read_bytes()
        rejected = self.record_route(other, other_run, manifest, "copied-probe")
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("does not observe this review packet", rejected.stderr)
        self.assertEqual(other.read_bytes(), other_before)

        (self.repo / "allowed.txt").write_text("real review target\n")
        receipt = self.review_receipt(
            "real-review", digest(self.plan.read_text()), round_value=1
        )
        real_manifest = self.review_manifests[receipt]
        rejected = self.record_route(other, other_run, real_manifest, "review-as-probe")
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("does not observe this review packet", rejected.stderr)
        self.assertEqual(other.read_bytes(), other_before)

        receipt_payload = json.loads(receipt.read_text())
        resources = json.loads(manifest.read_text())["resource_observations"]
        receipt_payload["reviewer_session_digest"] = resources["root_session_identity"]["digest"]
        receipt_payload["inheritance_evidence_digest"] = resources["evidence_digests"]["codex_hooks"]
        receipt.write_text(json.dumps(receipt_payload))
        before = state.read_bytes()
        rejected = self.run_cli(
            "review", str(state), "--run-id", run_id, "--event-id", "probe-as-review",
            "--implementation-mode", "parent_direct", "--review-receipt", str(receipt),
            "--review-resource-manifest", str(manifest), "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("does not observe this review packet", rejected.stderr)
        self.assertEqual(state.read_bytes(), before)

    def test_legacy_execution_keeps_its_existing_gate_and_start_behavior(self) -> None:
        before = self.state.read_bytes()
        self.run_cli(
            "check", str(self.state), "--run-id", "run-1",
            "--lifecycle-state", str(self.lifecycle), check=True,
        )
        self.assertIsNone(STATE_MODULE.execution_epoch(STATE_MODULE.read_state(self.state)))
        self.assertEqual(self.state.read_bytes(), before)
        started = self.start_writable_attempt(self.state, self.lifecycle, "run-1", "legacy-start")
        self.assertEqual(started.returncode, 0, started.stderr)
        before_probe = self.state.read_bytes()
        rejected = self.run_cli("review-route-packet", str(self.state), "--run-id", "run-1")
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("legacy execution ledger", rejected.stderr)
        self.assertEqual(self.state.read_bytes(), before_probe)

    def test_review_route_evidence_schema_and_probe_binding_are_verified_on_read(self) -> None:
        state, _, run_id = self.initialize_execution(
            "route-evidence", mode="parent_direct", require_preflight=True
        )
        self.record_review_route_fixture(state, run_id, "route-evidence-runtime")
        original = STATE_MODULE.read_state(state)
        for field, value in (
            ("schema_version", True), ("tool_call_count", 0), ("tool_call_count", True),
            ("inherited_turns", 1), ("probe_packet_digest", digest("other execution")),
            ("manifest_digest", ""), ("prompt", "must never be retained"),
        ):
            with self.subTest(field=field, value=value):
                tampered = json.loads(json.dumps(original))
                event = tampered["events"][-1]
                event["review_route_evidence"][field] = value
                event["event_digest"] = STATE_MODULE.canonical_digest(
                    {key: item for key, item in event.items() if key != "event_digest"}
                )
                tampered["event_chain_digest"] = event["event_digest"]
                with self.assertRaisesRegex(STATE_MODULE.StateError, "review-route"):
                    STATE_MODULE.validate_state(tampered)
        forged = self.run_cli(
            "record", str(state), "--run-id", run_id, "--event-id", "forged-route",
            "--event-type", "review_route_checked", "--implementation-mode", "parent_direct",
            "--lifecycle-state", str(self.lifecycle),
        )
        self.assertNotEqual(forged.returncode, 0)
        self.assertEqual(STATE_MODULE.read_state(state), original)

    def pre_update_attempt_with_probe_fixture(
        self, label: str, *, closed: bool
    ) -> tuple[Path, Path, str, Path]:
        state, lifecycle, run_id = self.initialize_execution(label, require_preflight=True)
        attempt_id = f"{label}-attempt"
        arguments = STATE_MODULE.parser().parse_args([
            "start", str(state), "--run-id", run_id,
            "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--attempt-id", attempt_id, "--attempt-kind", "initial",
            "--lifecycle-state", str(lifecycle),
        ])
        # Simulate the old writer, before it acquired the new route precondition.
        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            mock.patch.object(STATE_MODULE, "require_review_route", return_value=None),
        ):
            arguments.handler(arguments)
        if closed:
            result = self.close_writable_attempt(
                state, lifecycle, run_id, attempt_id,
                invariant=STATE_MODULE.read_state(state)["primary_invariant_digest"],
                outcome="correction_requested", reason="acceptance_unmet",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        payload = STATE_MODULE.read_state(state)
        self.assertEqual(payload["open_attempt_id"], "" if closed else attempt_id)
        self.assertEqual(payload["state"], "active")
        packet = STATE_MODULE.review_route_probe_packet(payload)
        manifest = self.resource_manifest(
            label, session=label, review_packet_digest=STATE_MODULE.canonical_digest(packet)
        )
        return state, lifecycle, run_id, manifest

    def test_late_review_route_is_refused_after_open_or_closed_pre_update_attempt(self) -> None:
        for closed in (False, True):
            with self.subTest(closed=closed):
                state, lifecycle, run_id, manifest = self.pre_update_attempt_with_probe_fixture(
                    f"late-route-writer-{closed}", closed=closed
                )
                before = state.read_bytes()
                registry_before = self.registry.read_bytes()
                refused = self.record_route(state, run_id, manifest, "late-route")
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn("before any writable attempt", refused.stderr)
                self.assertEqual(state.read_bytes(), before)
                self.assertEqual(self.registry.read_bytes(), registry_before)
                self.assertEqual(STATE_MODULE.read_state(state)["state"], "active")
                gate = self.run_cli(
                    "check", str(state), "--run-id", run_id,
                    "--lifecycle-state", str(lifecycle),
                )
                self.assertNotEqual(gate.returncode, 0)
                self.assertIn("recorded review-route check before writes", gate.stderr)
                self.assertEqual(state.read_bytes(), before)

    def test_late_review_route_is_rejected_by_reader_with_valid_event_hashes(self) -> None:
        for closed in (False, True):
            with self.subTest(closed=closed):
                state, lifecycle, run_id, manifest = self.pre_update_attempt_with_probe_fixture(
                    f"late-route-reader-{closed}", closed=closed
                )
                payload = STATE_MODULE.read_state(state)
                observations = json.loads(manifest.read_text())["resource_observations"]
                evidence = {
                    "schema_version": 1,
                    "probe_packet_digest": STATE_MODULE.canonical_digest(
                        STATE_MODULE.review_route_probe_packet(payload)
                    ),
                    "manifest_digest": digest(manifest.read_bytes()),
                    "reviewer_session_digest": observations["root_session_identity"]["digest"],
                    "inheritance_evidence_digest": observations["evidence_digests"]["codex_hooks"],
                    "inherited_turns": 0,
                    "tool_call_count": observations["metrics"]["tool_call_count"]["value"],
                }
                STATE_MODULE.validate_review_route_evidence(evidence, payload)
                event = STATE_MODULE.empty_execution_event(
                    payload, event_id="late-route", event_type="review_route_checked"
                )
                event["review_route_evidence"] = evidence
                event["event_digest"] = STATE_MODULE.canonical_digest(event)
                payload["events"].append(event)
                payload["last_monotonic_ns"] = event["monotonic_ns"]
                payload["event_chain_digest"] = event["event_digest"]
                with self.assertRaisesRegex(STATE_MODULE.StateError, "before any writable attempt"):
                    STATE_MODULE.validate_state(payload)
                state.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")
                before = state.read_bytes()
                refused = self.run_cli(
                    "check", str(state), "--run-id", run_id,
                    "--lifecycle-state", str(lifecycle),
                )
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn("before any writable attempt", refused.stderr)
                self.assertEqual(state.read_bytes(), before)

    def test_execution_gate_reads_and_checks_under_the_ledger_lock(self) -> None:
        def verify_lock(args, state):
            with STATE_MODULE.with_lock(self.state) as competing:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(competing.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            with STATE_MODULE.with_lock(self.state) as runner_lease:
                fcntl.flock(runner_lease.fileno(), fcntl.LOCK_SH | fcntl.LOCK_NB)
                fcntl.flock(runner_lease.fileno(), fcntl.LOCK_UN)

        with mock.patch.object(STATE_MODULE, "check_gate_locked", side_effect=verify_lock) as checked:
            STATE_MODULE.check_gate(SimpleNamespace(state=str(self.state)))
        checked.assert_called_once()
        with STATE_MODULE.with_lock(self.state) as released:
            fcntl.flock(released.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(released.fileno(), fcntl.LOCK_UN)

    def test_review_route_manifest_bounds_and_change_are_refused_before_recording(self) -> None:
        state, _, run_id = self.initialize_execution(
            "route-manifest-boundary", mode="parent_direct", require_preflight=True
        )
        payload = STATE_MODULE.read_state(state)
        packet_digest = STATE_MODULE.canonical_digest(STATE_MODULE.review_route_probe_packet(payload))
        manifest = self.resource_manifest(
            "route-manifest-boundary", review_packet_digest=packet_digest
        )
        resources = json.loads(manifest.read_text())["resource_observations"]
        args = SimpleNamespace(
            state=str(state), run_id=run_id, event_id="route-manifest",
            probe_manifest=str(manifest),
            inheritance_evidence_digest=resources["evidence_digests"]["codex_hooks"],
        )
        before = state.read_bytes()
        original = manifest.read_bytes()
        manifest.write_bytes(b" " * (STATE_MODULE.MAX_BYTES + 1))
        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            self.assertRaisesRegex(STATE_MODULE.StateError, "exceeds size limit"),
        ):
            STATE_MODULE.record_review_route_check(args)
        self.assertEqual(state.read_bytes(), before)
        manifest.write_bytes(original)
        verify = STATE_MODULE.review_turn_zero_from_manifest

        def change_after_verification(*values):
            verify(*values)
            manifest.write_bytes(original + b" ")

        with (
            mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo),
            mock.patch.object(
                STATE_MODULE, "review_turn_zero_from_manifest",
                side_effect=change_after_verification,
            ),
            self.assertRaisesRegex(STATE_MODULE.StateError, "manifest changed during verification"),
        ):
            STATE_MODULE.record_review_route_check(args)
        self.assertEqual(state.read_bytes(), before)

    def test_staged_review_requires_at_least_one_observed_tool_call(self) -> None:
        for count in (None, 0, 1, 3):
            with self.subTest(count=count):
                label = f"tool-count-{count}"
                state, lifecycle, run_id = self.initialize_execution(label, mode="parent_direct")
                (self.repo / "allowed.txt").write_text("review candidate\n", encoding="utf-8")
                receipt = self.review_receipt(
                    label, digest(self.plan.read_text()), round_value=1
                )
                manifest_path = self.review_manifests[receipt]
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                manifest["resource_observations"]["metrics"]["tool_call_count"] = (
                    {"status": "not_observed", "value": None, "provenance": "not_observed"}
                    if count is None else
                    {"status": "observed", "value": count, "provenance": "deterministic_proxy"}
                )
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                before = state.read_bytes()
                registry_before = self.registry.read_bytes()
                result = self.run_cli(
                    "review", str(state), "--run-id", run_id,
                    "--event-id", label, "--implementation-mode", "parent_direct",
                    "--review-receipt", str(receipt),
                    "--review-resource-manifest", str(manifest_path),
                    "--invariant-digest", digest("one invariant"),
                    "--lifecycle-state", str(lifecycle),
                )
                if count is None or count == 0:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("at least one observed reviewer tool call", result.stderr)
                    self.assertEqual(state.read_bytes(), before)
                    self.assertEqual(self.registry.read_bytes(), registry_before)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    recorded = STATE_MODULE.read_state(state)
                    self.assertEqual(len(recorded["events"]), 1)
                    self.assertTrue(recorded["events"][0]["review_target_digest"])

    def test_plain_parent_review_still_needs_no_tool_count_manifest(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "plain-review-without-tool-metric", mode="parent_direct"
        )
        result = self.run_cli(
            "record", str(state), "--run-id", run_id, "--event-id", "plain-review",
            "--event-type", "parent_review", "--implementation-mode", "parent_direct",
            "--invariant-digest", digest("one invariant"),
            "--independent-review-receipt-digest", digest("plain independent review"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        before = state.read_bytes()
        recorded = STATE_MODULE.read_state(state)
        self.assertEqual(recorded["events"][0]["review_target_digest"], "")
        self.assertEqual(state.read_bytes(), before)

        epoch_state, epoch_lifecycle, epoch_run = self.initialize_execution(
            "plain-epoch-review", mode="parent_direct", require_preflight=True
        )
        (self.repo / "allowed.txt").write_text(
            "plain epoch review\n", encoding="utf-8"
        )
        epoch_before = epoch_state.read_bytes()
        rejected = self.run_cli(
            "record", str(epoch_state), "--run-id", epoch_run,
            "--event-id", "plain-epoch-review",
            "--event-type", "parent_review",
            "--implementation-mode", "parent_direct",
            "--invariant-digest", digest("one invariant"),
            "--independent-review-receipt-digest", digest("plain epoch review"),
            "--lifecycle-state", str(epoch_lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("requires a bound lifecycle digest", rejected.stderr)
        self.assertEqual(epoch_state.read_bytes(), epoch_before)
        self.assertFalse(epoch_lifecycle.exists())

    def test_epoch_plain_parent_review_cannot_authorize_completion(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "plain-epoch-review-gate", mode="parent_direct", require_preflight=True
        )
        (self.repo / "allowed.txt").write_text(
            "plain epoch review gate\n", encoding="utf-8"
        )
        payload = STATE_MODULE.read_state(state)
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            _target, lifecycle_digest, lifecycle_bytes = (
                STATE_MODULE.parent_direct_review_identity(payload)
            )
        lifecycle.write_bytes(lifecycle_bytes)
        recorded = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "plain-epoch-review-gate",
            "--event-type", "parent_review",
            "--implementation-mode", "parent_direct",
            "--invariant-digest", digest("one invariant"),
            "--independent-review-receipt-digest", digest("plain epoch review"),
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)

        rejected = self.run_cli(
            "check", str(state), "--run-id", run_id,
            "--operation", "completion",
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("lacks a matching recorded formal review", rejected.stderr)

    def test_review_turn_zero_requires_matching_runtime_packet_evidence(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "runtime-review-evidence", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("runtime review\n", encoding="utf-8")
        invariant = digest("one invariant")

        session_start_only = self.review_receipt(
            "session-start-only", digest(self.plan.read_text()), round_value=1
        )
        no_observation = self.resource_manifest(
            "session-start-only-runtime", session="session-start-only"
        )
        no_observation_payload = json.loads(no_observation.read_text(encoding="utf-8"))
        session_start_payload = json.loads(session_start_only.read_text(encoding="utf-8"))
        session_start_payload["inheritance_evidence_digest"] = no_observation_payload[
            "resource_observations"
        ]["evidence_digests"]["codex_hooks"]
        session_start_only.write_text(json.dumps(session_start_payload), encoding="utf-8")
        missing = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "session-start-only", "--implementation-mode", "parent_direct",
            "--review-receipt", str(session_start_only),
            "--review-resource-manifest", str(no_observation),
            "--invariant-digest", invariant, "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("exactly one packet turn observation", missing.stderr)

        fabricated = self.review_receipt(
            "fabricated-runtime", digest(self.plan.read_text()), round_value=1
        )
        fabricated_payload = json.loads(fabricated.read_text(encoding="utf-8"))
        fabricated_payload["inheritance_evidence_digest"] = digest("caller supplied")
        fabricated.write_text(json.dumps(fabricated_payload), encoding="utf-8")
        rejected_fabricated = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "fabricated-runtime", "--implementation-mode", "parent_direct",
            "--review-receipt", str(fabricated),
            "--review-resource-manifest", str(self.review_manifests[fabricated]),
            "--invariant-digest", invariant, "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected_fabricated.returncode, 0)
        self.assertIn("not bound by the runtime manifest", rejected_fabricated.stderr)

        mismatched = self.review_receipt(
            "mismatched-packet", digest(self.plan.read_text()), round_value=1
        )
        review_manifest = self.review_manifests[mismatched]
        manifest_payload = json.loads(review_manifest.read_text(encoding="utf-8"))
        event_path = review_manifest.parent / manifest_payload["hook_event_log"]
        records = [
            json.loads(line) for line in event_path.read_text(encoding="utf-8").splitlines()
        ]
        records[-1]["payload"]["review_packet_digest"] = digest("other packet")
        event_path.write_text(
            "".join(json.dumps(item, sort_keys=True) + "\n" for item in records),
            encoding="utf-8",
        )
        changed_digest = digest(event_path.read_bytes())
        manifest_payload["resource_observations"]["evidence_digests"][
            "codex_hooks"
        ] = changed_digest
        review_manifest.write_text(json.dumps(manifest_payload), encoding="utf-8")
        mismatched_payload = json.loads(mismatched.read_text(encoding="utf-8"))
        mismatched_payload["inheritance_evidence_digest"] = changed_digest
        mismatched.write_text(json.dumps(mismatched_payload), encoding="utf-8")
        rejected_mismatch = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "mismatched-packet", "--implementation-mode", "parent_direct",
            "--review-receipt", str(mismatched),
            "--review-resource-manifest", str(review_manifest),
            "--invariant-digest", invariant, "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected_mismatch.returncode, 0)
        self.assertIn("does not observe this review packet", rejected_mismatch.stderr)

        changed = self.review_receipt(
            "changed-runtime", digest(self.plan.read_text()), round_value=1
        )
        changed_manifest = self.review_manifests[changed]
        changed_payload = json.loads(changed_manifest.read_text(encoding="utf-8"))
        changed_event = changed_manifest.parent / changed_payload["hook_event_log"]
        changed_event.write_text(
            changed_event.read_text(encoding="utf-8") + "{}\n", encoding="utf-8"
        )
        rejected_changed = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "changed-runtime", "--implementation-mode", "parent_direct",
            "--review-receipt", str(changed),
            "--review-resource-manifest", str(changed_manifest),
            "--invariant-digest", invariant, "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected_changed.returncode, 0)
        self.assertIn("does not match recomputed source file digest", rejected_changed.stderr)

    def test_execution_state_rejects_more_than_two_reviews_for_one_candidate_identity(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("review-state-budget")
        attempt_id = "review-state-budget-attempt"
        self.assertEqual(
            self.start_writable_attempt(state, lifecycle, run_id, attempt_id).returncode,
            0,
        )
        candidate_digest = digest("candidate")
        patch_digest = hashlib.sha256(b"patch").hexdigest()
        invariant = digest("one invariant")
        self.append_candidate_review_fixture(
            state, lifecycle, run_id, attempt_id, candidate_digest, patch_digest,
            invariant, label="review-budget-1",
        )
        self.append_candidate_review_fixture(
            state, lifecycle, run_id, attempt_id, candidate_digest, patch_digest,
            invariant, label="review-budget-2",
        )
        with self.assertRaisesRegex(
            STATE_MODULE.StateError,
            "one initial review and one bounded rereview",
        ):
            self.append_candidate_review_fixture(
                state, lifecycle, run_id, attempt_id, candidate_digest, patch_digest,
                invariant, label="review-budget-3",
            )

    def test_review_receipt_must_bind_applicable_specs_and_worker_receipts(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "review-packet", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("review packet\n", encoding="utf-8")
        bad_specs = self.review_receipt(
            "bad-specs", digest(self.plan.read_text()), round_value=1
        )
        payload = json.loads(bad_specs.read_text(encoding="utf-8"))
        payload["applicable_specification_digests"] = [digest("wrong spec")]
        packet = {
            key: payload[key]
            for key in (
                "plan_digest", "review_target_digest", "admitted_diff_digest",
                "worker_receipt_digests", "applicable_specification_digests",
            )
        }
        payload["packet_digest"] = STATE_MODULE.canonical_digest(packet)
        bad_specs.write_text(json.dumps(payload), encoding="utf-8")
        self.rebind_review_runtime(bad_specs)
        rejected_specs = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "bad-specs", "--implementation-mode", "parent_direct",
            "--review-receipt", str(bad_specs),
            "--review-resource-manifest", str(self.review_manifests[bad_specs]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected_specs.returncode, 0)
        self.assertIn("applicable specifications", rejected_specs.stderr)

        bad_worker = self.review_receipt(
            "bad-worker", digest(self.plan.read_text()), round_value=1
        )
        payload = json.loads(bad_worker.read_text(encoding="utf-8"))
        payload["worker_receipt_digests"] = [digest("unexpected worker")]
        packet = {
            key: payload[key]
            for key in (
                "plan_digest", "review_target_digest", "admitted_diff_digest",
                "worker_receipt_digests", "applicable_specification_digests",
            )
        }
        payload["packet_digest"] = STATE_MODULE.canonical_digest(packet)
        bad_worker.write_text(json.dumps(payload), encoding="utf-8")
        self.rebind_review_runtime(bad_worker)
        rejected_worker = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "bad-worker", "--implementation-mode", "parent_direct",
            "--review-receipt", str(bad_worker),
            "--review-resource-manifest", str(self.review_manifests[bad_worker]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected_worker.returncode, 0)
        self.assertIn("verified worker receipt", rejected_worker.stderr)

    def test_candidate_review_identity_survives_phase_and_serialization_changes(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("candidate-review")
        attempt_id = "candidate-review-attempt"
        started = self.start_writable_attempt(state, lifecycle, run_id, attempt_id)
        self.assertEqual(started.returncode, 0, started.stderr)
        state_payload = json.loads(state.read_text(encoding="utf-8"))
        patch_digest = hashlib.sha256(b"candidate patch").hexdigest()
        manifest = {
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": attempt_id,
            "plan_path": state_payload["plan_path"],
            "plan_digest": state_payload["plan_digest"].removeprefix("sha256:"),
            "source_head": state_payload["source_head"],
            "patch_digest": patch_digest,
        }
        manifest_content = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
        manifest_path = self.base / "candidate-review-manifest.json"
        manifest_path.write_text(manifest_content, encoding="utf-8")
        lifecycle_payload = {
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": attempt_id,
            "current_manifest_digest": hashlib.sha256(
                manifest_content.encode()
            ).hexdigest(),
            "current_patch_digest": patch_digest,
            "correction_round": 0,
            "candidate_generations": 1,
            "phase": "admitted",
            "focused_required": True,
            "focused_validation_count": 0,
            "authoritative_validation_count": 0,
            "parent_review_rejections": 0,
        }
        lifecycle.write_text(json.dumps(lifecycle_payload), encoding="utf-8")
        review_target = f"sha256:{patch_digest}"
        first = self.review_receipt(
            "candidate-review-1",
            digest(self.plan.read_text()),
            round_value=1,
            review_target=review_target,
        )
        reviewed = self.run_candidate_review(
            state, lifecycle, run_id, "candidate-review-1", first, manifest_path,
            digest("one invariant"),
        )
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        lifecycle.write_text(
            json.dumps(lifecycle_payload, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
        second = self.review_receipt(
            "candidate-review-2",
            digest(self.plan.read_text()),
            round_value=2,
            review_target=review_target,
        )
        rereviewed = self.run_candidate_review(
            state, lifecycle, run_id, "candidate-review-2", second, manifest_path,
            digest("one invariant"),
        )
        self.assertEqual(rereviewed.returncode, 0, rereviewed.stderr)
        reset = self.review_receipt(
            "candidate-review-reset",
            digest(self.plan.read_text()),
            round_value=1,
            review_target=review_target,
        )
        reset_result = self.run_candidate_review(
            state, lifecycle, run_id, "candidate-review-reset", reset, manifest_path,
            digest("one invariant"),
        )
        self.assertNotEqual(reset_result.returncode, 0)
        self.assertIn("one initial review and one bounded rereview", reset_result.stderr)

    def test_candidate_review_rejects_a_manifest_without_runner_admission_evidence(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("unverified-candidate")
        attempt_id = "unverified-attempt"
        self.assertEqual(
            self.start_writable_attempt(state, lifecycle, run_id, attempt_id).returncode,
            0,
        )
        state_payload = json.loads(state.read_text(encoding="utf-8"))
        patch_digest = hashlib.sha256(b"candidate patch").hexdigest()
        manifest = {
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": attempt_id,
            "plan_path": state_payload["plan_path"],
            "plan_digest": state_payload["plan_digest"].removeprefix("sha256:"),
            "source_head": state_payload["source_head"],
            "patch_digest": patch_digest,
        }
        content = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
        manifest_path = self.base / "unverified-manifest.json"
        manifest_path.write_text(content, encoding="utf-8")
        lifecycle.write_text(json.dumps({
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": attempt_id,
            "current_manifest_digest": hashlib.sha256(content.encode()).hexdigest(),
            "current_patch_digest": patch_digest,
            "correction_round": 0,
            "candidate_generations": 1,
            "phase": "admitted",
            "focused_required": False,
            "focused_validation_count": 0,
            "authoritative_validation_count": 0,
            "parent_review_rejections": 0,
        }), encoding="utf-8")
        receipt = self.review_receipt(
            "unverified-candidate", digest(self.plan.read_text()), round_value=1,
            review_target=f"sha256:{patch_digest}",
        )
        rejected = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "unverified-candidate", "--implementation-mode", "candidate",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--candidate-manifest", str(manifest_path),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("failed admission verification", rejected.stderr)

    def test_candidate_review_rejects_manifest_substitution_for_one_attempt(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("candidate-substitution")
        attempt_id = "candidate-substitution-attempt"
        self.assertEqual(
            self.start_writable_attempt(state, lifecycle, run_id, attempt_id).returncode,
            0,
        )
        state_payload = json.loads(state.read_text(encoding="utf-8"))
        patch_digest = hashlib.sha256(b"candidate patch").hexdigest()

        def write_manifest(label: str) -> Path:
            path = self.base / f"{label}.json"
            path.write_text(json.dumps({
                "schema_version": 2,
                "orchestration_run_id": run_id,
                "plan_execution_attempt_id": attempt_id,
                "plan_path": state_payload["plan_path"],
                "plan_digest": state_payload["plan_digest"].removeprefix("sha256:"),
                "source_head": state_payload["source_head"],
                "patch_digest": patch_digest,
                "label": label,
            }, sort_keys=True), encoding="utf-8")
            lifecycle.write_text(json.dumps({
                "schema_version": 2,
                "orchestration_run_id": run_id,
                "plan_execution_attempt_id": attempt_id,
                "current_manifest_digest": hashlib.sha256(path.read_bytes()).hexdigest(),
                "current_patch_digest": patch_digest,
                "correction_round": 0,
                "candidate_generations": 1,
                "phase": "admitted",
                "focused_required": False,
                "focused_validation_count": 0,
                "authoritative_validation_count": 0,
                "parent_review_rejections": 0,
            }), encoding="utf-8")
            return path

        first_manifest = write_manifest("first-candidate")
        first_receipt = self.review_receipt(
            "first-candidate", digest(self.plan.read_text()), round_value=1,
            review_target=f"sha256:{patch_digest}",
        )
        self.assertEqual(
            self.run_candidate_review(
                state, lifecycle, run_id, "first-candidate", first_receipt,
                first_manifest, digest("one invariant"),
            ).returncode,
            0,
        )
        replacement_manifest = write_manifest("replacement-candidate")
        replacement_receipt = self.review_receipt(
            "replacement-candidate", digest(self.plan.read_text()), round_value=1,
            review_target=f"sha256:{patch_digest}",
        )
        rejected = self.run_candidate_review(
            state, lifecycle, run_id, "replacement-candidate", replacement_receipt,
            replacement_manifest, digest("one invariant"),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("already bound to another admitted candidate", rejected.stderr)

    def test_candidate_identity_change_does_not_reset_the_review_budget(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("same-patch-correction")
        invariant = digest("one invariant")
        first_attempt = "first-attempt"
        self.assertEqual(
            self.start_writable_attempt(state, lifecycle, run_id, first_attempt).returncode,
            0,
        )
        state_payload = json.loads(state.read_text(encoding="utf-8"))
        original = (self.repo / "allowed.txt").read_text(encoding="utf-8")
        accepted_content = "same reviewed patch\n"
        (self.repo / "allowed.txt").write_text(accepted_content, encoding="utf-8")
        patch = subprocess.check_output(
            ["git", "diff", "--binary", "--full-index", self.head, "--", "allowed.txt"],
            cwd=self.repo,
        )
        patch_digest = hashlib.sha256(patch).hexdigest()
        (self.repo / "allowed.txt").write_text(original, encoding="utf-8")

        def candidate(attempt_id: str, round_value: int) -> tuple[Path, str]:
            manifest = {
                "schema_version": 2,
                "orchestration_run_id": run_id,
                "plan_execution_attempt_id": attempt_id,
                "plan_path": state_payload["plan_path"],
                "plan_digest": state_payload["plan_digest"].removeprefix("sha256:"),
                "source_head": state_payload["source_head"],
                "patch_digest": patch_digest,
            }
            content = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
            path = self.base / f"{attempt_id}-manifest.json"
            path.write_text(content, encoding="utf-8")
            lifecycle.write_text(
                json.dumps(
                    {
                        "schema_version": 2,
                        "orchestration_run_id": run_id,
                        "plan_execution_attempt_id": attempt_id,
                        "current_manifest_digest": hashlib.sha256(content.encode()).hexdigest(),
                        "current_patch_digest": patch_digest,
                        "correction_round": round_value,
                        "candidate_generations": round_value + 1,
                        "phase": "admitted",
                        "focused_required": False,
                        "focused_validation_count": 0,
                        "authoritative_validation_count": 0,
                        "parent_review_rejections": round_value,
                    },
                    sort_keys=True,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            return path, digest(content)

        first_manifest, first_digest = candidate(first_attempt, 0)
        first_receipt = self.review_receipt(
            "same-patch-first", digest(self.plan.read_text()), round_value=1,
            review_target=f"sha256:{patch_digest}",
        )
        self.assertEqual(
            self.run_candidate_review(
                state, lifecycle, run_id, "same-patch-first", first_receipt,
                first_manifest, invariant,
            ).returncode,
            0,
        )
        first_lifecycle_digest = digest(lifecycle.read_bytes())
        closed = self.run_cli(
            "close", str(state), "--run-id", run_id, "--attempt-id", first_attempt,
            "--outcome", "correction_requested", "--review-author", "parent",
            "--review-reason-code", "acceptance_unmet",
            "--review-evidence-digest", digest("correction"),
            "--invariant-digest", invariant, "--candidate-digest", first_digest,
            "--candidate-manifest", str(first_manifest),
            "--candidate-lifecycle-digest", first_lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(closed.returncode, 0, closed.stderr)
        second_attempt = "second-attempt"
        self.assertEqual(
            self.start_writable_attempt(
                state, lifecycle, run_id, second_attempt, kind="correction"
            ).returncode,
            0,
        )
        second_manifest, _ = candidate(second_attempt, 1)
        second_receipt = self.review_receipt(
            "same-patch-second", digest(self.plan.read_text()), round_value=2,
            review_target=f"sha256:{patch_digest}",
        )
        second_review = self.run_candidate_review(
            state, lifecycle, run_id, "same-patch-second", second_receipt,
            second_manifest, invariant,
        )
        self.assertEqual(second_review.returncode, 0, second_review.stderr)
        third_receipt = self.review_receipt(
            "same-patch-third", digest(self.plan.read_text()), round_value=2,
            review_target=f"sha256:{patch_digest}",
        )
        third_review = self.run_candidate_review(
            state, lifecycle, run_id, "same-patch-third", third_receipt,
            second_manifest, invariant,
        )
        self.assertNotEqual(third_review.returncode, 0)
        self.assertIn(
            "review budget permits one initial review and one bounded rereview",
            third_review.stderr,
        )
        second_manifest_content = second_manifest.read_text(encoding="utf-8")
        lifecycle_payload = json.loads(lifecycle.read_text(encoding="utf-8"))
        lifecycle_payload.update({
            "phase": "applied",
            "authoritative_validation_count": 1,
        })
        lifecycle_content = json.dumps(lifecycle_payload, sort_keys=True, indent=2) + "\n"
        lifecycle.write_text(lifecycle_content, encoding="utf-8")
        (self.repo / "allowed.txt").write_text(accepted_content, encoding="utf-8")
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "accept same patch correction"], cwd=self.repo, check=True)
        accepted_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        accepted = self.run_cli(
            "close", str(state), "--run-id", run_id, "--attempt-id", second_attempt,
            "--outcome", "accepted", "--review-author", "parent",
            "--review-evidence-digest", digest("accepted correction"),
            "--invariant-digest", invariant,
            "--candidate-digest", digest(second_manifest_content),
            "--candidate-manifest", str(second_manifest),
            "--candidate-lifecycle-digest", digest(lifecycle_content),
            "--accepted-source-head", accepted_head,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        checkpoint = self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(self.base / "same-patch-checkpoint.json"),
            "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("same-patch")),
            "--review-receipt", str(second_receipt),
        )
        self.assertEqual(checkpoint.returncode, 0, checkpoint.stderr)

    def test_checked_candidate_matches_the_reviewed_leaf_after_apply(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("accepted-review-leaf")
        attempt_id = "accepted-review-attempt"
        self.assertEqual(
            self.start_writable_attempt(state, lifecycle, run_id, attempt_id).returncode,
            0,
        )
        target = self.repo / "allowed.txt"
        target.write_text("reviewed accepted candidate\n", encoding="utf-8")
        patch = subprocess.check_output(
            ["git", "diff", "--binary", "--full-index", self.head, "--", "allowed.txt"],
            cwd=self.repo,
        )
        patch_digest = hashlib.sha256(patch).hexdigest()
        state_payload = json.loads(state.read_text(encoding="utf-8"))
        manifest = {
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": attempt_id,
            "plan_path": state_payload["plan_path"],
            "plan_digest": state_payload["plan_digest"].removeprefix("sha256:"),
            "source_head": state_payload["source_head"],
            "patch_digest": patch_digest,
        }
        manifest_content = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
        manifest_path = self.base / "accepted-review-manifest.json"
        manifest_path.write_text(manifest_content, encoding="utf-8")
        lifecycle_payload = {
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": attempt_id,
            "current_manifest_digest": hashlib.sha256(manifest_content.encode()).hexdigest(),
            "current_patch_digest": patch_digest,
            "correction_round": 0,
            "candidate_generations": 1,
            "phase": "admitted",
            "focused_required": False,
            "focused_validation_count": 0,
            "authoritative_validation_count": 0,
            "parent_review_rejections": 0,
        }
        lifecycle.write_text(
            json.dumps(lifecycle_payload, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
        receipt = self.review_receipt(
            "accepted-review",
            digest(self.plan.read_text()),
            round_value=1,
            review_target=f"sha256:{patch_digest}",
        )
        reviewed = self.run_candidate_review(
            state, lifecycle, run_id, "accepted-review", receipt, manifest_path,
            digest("one invariant"),
        )
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        lifecycle_payload.update({
            "phase": "applied",
            "authoritative_validation_count": 1,
        })
        lifecycle_content = json.dumps(lifecycle_payload, sort_keys=True, indent=2) + "\n"
        lifecycle.write_text(lifecycle_content, encoding="utf-8")
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "accept reviewed candidate"], cwd=self.repo, check=True)
        accepted_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        closed = self.run_cli(
            "close", str(state), "--run-id", run_id, "--attempt-id", attempt_id,
            "--outcome", "accepted", "--review-author", "parent",
            "--review-evidence-digest", digest("accepted review"),
            "--invariant-digest", digest("one invariant"),
            "--candidate-digest", digest(manifest_content),
            "--candidate-manifest", str(manifest_path),
            "--candidate-lifecycle-digest", digest(lifecycle_content),
            "--accepted-source-head", accepted_head,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(closed.returncode, 0, closed.stderr)
        checkpoint = self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(self.base / "accepted-review-checkpoint.json"),
            "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("accepted-review")),
            "--review-receipt", str(receipt),
        )
        self.assertEqual(checkpoint.returncode, 0, checkpoint.stderr)

    def test_accepted_candidate_closure_requires_a_matching_review(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("accepted-without-review")
        attempt_id = "accepted-without-review-attempt"
        self.assertEqual(
            self.start_writable_attempt(state, lifecycle, run_id, attempt_id).returncode,
            0,
        )
        target = self.repo / "allowed.txt"
        target.write_text("unreviewed accepted candidate\n", encoding="utf-8")
        patch = subprocess.check_output(
            ["git", "diff", "--binary", "--full-index", self.head, "--", "allowed.txt"],
            cwd=self.repo,
        )
        patch_digest = hashlib.sha256(patch).hexdigest()
        state_payload = json.loads(state.read_text(encoding="utf-8"))
        manifest = {
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": attempt_id,
            "plan_path": state_payload["plan_path"],
            "plan_digest": state_payload["plan_digest"].removeprefix("sha256:"),
            "source_head": state_payload["source_head"],
            "patch_digest": patch_digest,
        }
        manifest_content = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
        manifest_path = self.base / "accepted-without-review-manifest.json"
        manifest_path.write_text(manifest_content, encoding="utf-8")
        candidate_digest = digest(manifest_content)
        lifecycle_digest = self.write_applied_lifecycle(
            lifecycle, run_id, attempt_id, candidate_digest, patch_digest
        )
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "accept without review"], cwd=self.repo, check=True)
        accepted_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        rejected = self.run_cli(
            "close", str(state), "--run-id", run_id, "--attempt-id", attempt_id,
            "--outcome", "accepted", "--review-author", "parent",
            "--review-evidence-digest", digest("unreviewed"),
            "--invariant-digest", digest("one invariant"),
            "--candidate-digest", candidate_digest,
            "--candidate-manifest", str(manifest_path),
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--accepted-source-head", accepted_head,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("lacks a bounded review", rejected.stderr)
        self.append_candidate_review_fixture(
            state, lifecycle, run_id, attempt_id, candidate_digest, patch_digest,
            digest("one invariant"), finding_severities=["High"],
        )
        unresolved = self.run_cli(
            "close", str(state), "--run-id", run_id, "--attempt-id", attempt_id,
            "--outcome", "accepted", "--review-author", "parent",
            "--review-evidence-digest", digest("unresolved"),
            "--invariant-digest", digest("one invariant"),
            "--candidate-digest", candidate_digest,
            "--candidate-manifest", str(manifest_path),
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--accepted-source-head", accepted_head,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(unresolved.returncode, 0)
        self.assertIn("unresolved findings", unresolved.stderr)

    def test_checked_parent_direct_diff_must_equal_reviewed_target(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "post-review-mutation", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("reviewed candidate\n", encoding="utf-8")
        receipt = self.review_receipt(
            "post-review-mutation", digest(self.plan.read_text()), round_value=1
        )
        reviewed = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "post-review-mutation",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        lifecycle_digest = digest(lifecycle.read_bytes())
        self.assertEqual(
            self.run_cli(
                "record", str(state), "--run-id", run_id,
                "--event-id", "authoritative",
                "--event-type", "authoritative_validation",
                "--implementation-mode", "parent_direct",
                "--candidate-lifecycle-digest", lifecycle_digest,
                "--lifecycle-state", str(lifecycle),
            ).returncode,
            0,
        )
        (self.repo / "allowed.txt").write_text("mutated after review\n", encoding="utf-8")
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "mutate reviewed candidate"], cwd=self.repo, check=True)
        checkpoint = self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(self.base / "mutated-checkpoint.json"),
            "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("mutated-checkpoint")),
            "--review-receipt", str(receipt),
        )
        self.assertNotEqual(checkpoint.returncode, 0)
        self.assertIn("differs from the checked target", checkpoint.stderr)

    def test_checked_parent_direct_commit_rejects_out_of_scope_changes(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "out-of-scope-commit", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("reviewed candidate\n", encoding="utf-8")
        receipt = self.review_receipt(
            "out-of-scope-commit", digest(self.plan.read_text()), round_value=1
        )
        reviewed = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "out-of-scope-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(receipt),
            "--review-resource-manifest", str(self.review_manifests[receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        lifecycle_digest = digest(lifecycle.read_bytes())
        self.assertEqual(
            self.run_cli(
                "record", str(state), "--run-id", run_id,
                "--event-id", "out-of-scope-authoritative",
                "--event-type", "authoritative_validation",
                "--implementation-mode", "parent_direct",
                "--candidate-lifecycle-digest", lifecycle_digest,
                "--lifecycle-state", str(lifecycle),
            ).returncode,
            0,
        )
        (self.repo / "AGENTS.md").write_text("unreviewed policy change\n", encoding="utf-8")
        subprocess.run(["git", "add", "allowed.txt", "AGENTS.md"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "commit out of scope"], cwd=self.repo, check=True)
        rejected = self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(self.base / "out-of-scope-checkpoint.json"),
            "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("out-of-scope")),
            "--review-receipt", str(receipt),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("outside write_scope", rejected.stderr)

    def test_parent_direct_checkpoint_requires_receipts_for_final_reviewed_patch(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "final-parent-review", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("first review\n", encoding="utf-8")
        first_receipt = self.review_receipt(
            "first-parent-review", digest(self.plan.read_text()), round_value=1
        )
        first = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "first-parent-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(first_receipt),
            "--review-resource-manifest", str(self.review_manifests[first_receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        (self.repo / "allowed.txt").write_text("final review\n", encoding="utf-8")
        second_receipt = self.review_receipt(
            "final-parent-review", digest(self.plan.read_text()), round_value=2
        )
        second = self.run_cli(
            "review", str(state), "--run-id", run_id,
            "--event-id", "final-parent-review",
            "--implementation-mode", "parent_direct",
            "--review-receipt", str(second_receipt),
            "--review-resource-manifest", str(self.review_manifests[second_receipt]),
            "--invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        lifecycle_digest = digest(lifecycle.read_bytes())
        self.assertEqual(
            self.run_cli(
                "record", str(state), "--run-id", run_id,
                "--event-id", "final-parent-authoritative",
                "--event-type", "authoritative_validation",
                "--implementation-mode", "parent_direct",
                "--candidate-lifecycle-digest", lifecycle_digest,
                "--lifecycle-state", str(lifecycle),
            ).returncode,
            0,
        )
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "commit final reviewed patch"], cwd=self.repo, check=True)
        rejected = self.run_cli(
            "checkpoint", str(state), "--run-id", run_id,
            "--output", str(self.base / "wrong-parent-receipt-checkpoint.json"),
            "--boundary", "checked",
            "--resource-manifest", str(self.resource_manifest("wrong-parent-receipt")),
            "--review-receipt", str(first_receipt),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("differs from the checked target", rejected.stderr)

    def test_parent_direct_revision_does_not_reset_the_review_budget(self) -> None:
        state, lifecycle, run_id = self.initialize_execution(
            "parent-review-budget", mode="parent_direct"
        )
        invariant = digest("one invariant")

        def parent_review(label: str, round_value: int) -> subprocess.CompletedProcess[str]:
            receipt = self.review_receipt(
                label, digest(self.plan.read_text()), round_value=round_value
            )
            return self.run_cli(
                "review", str(state), "--run-id", run_id,
                "--event-id", label,
                "--implementation-mode", "parent_direct",
                "--review-receipt", str(receipt),
                "--review-resource-manifest", str(self.review_manifests[receipt]),
                "--invariant-digest", invariant,
                "--lifecycle-state", str(lifecycle),
            )

        (self.repo / "allowed.txt").write_text("budget review one\n", encoding="utf-8")
        first = parent_review("parent-budget-1", 1)
        self.assertEqual(first.returncode, 0, first.stderr)
        (self.repo / "allowed.txt").write_text("budget review two\n", encoding="utf-8")
        second = parent_review("parent-budget-2", 2)
        self.assertEqual(second.returncode, 0, second.stderr)
        (self.repo / "allowed.txt").write_text("budget review three\n", encoding="utf-8")
        third = parent_review("parent-budget-3", 2)
        self.assertNotEqual(third.returncode, 0)
        self.assertIn(
            "review budget permits one initial review and one bounded rereview",
            third.stderr,
        )

    def test_legacy_v4_event_without_successor_genesis_remains_appendable(self) -> None:
        recorded = self.record(
            "legacy-review", "parent_review", "--invariant-digest", digest("one invariant")
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        value = self.payload()
        event = value["events"][0]  # type: ignore[index]
        del event["successor_genesis_digest"]
        unsigned = {key: item for key, item in event.items() if key != "event_digest"}
        event["event_digest"] = digest(json.dumps(unsigned, sort_keys=True, separators=(",", ":")))
        value["event_chain_digest"] = event["event_digest"]
        self.state.write_text(json.dumps(value), encoding="utf-8")

        appended = self.record("after-legacy", "elapsed_checkpoint")
        self.assertEqual(appended.returncode, 0, appended.stderr)
        self.assertEqual(len(self.payload()["events"]), 2)  # type: ignore[arg-type]

    def test_failure_diagnosis_fixture_freezes_confirmation_and_fail_closed_cases(self) -> None:
        fixture = json.loads(DIAGNOSIS_SCENARIOS.read_text(encoding="utf-8"))
        self.assertEqual(fixture["schema_version"], 1)
        scenarios = {item["id"]: item for item in fixture["scenarios"]}
        self.assertEqual(
            set(scenarios),
            {
                "confirmed-single-invariant",
                "inconclusive-read-only-stop",
                "disputed-read-only-stop",
                "receipt-replay-rejected",
                "failure-identity-mutation-rejected",
                "validation-authority-drift-rejected",
            },
        )
        self.assertEqual(
            scenarios["confirmed-single-invariant"]["expected"]["next_action"],
            "classify_repair_or_replan",
        )
        for scenario in scenarios.values():
            self.assertEqual(scenario["expected"]["state"], "diagnosis_required")

    def initialize_execution(
        self,
        label: str,
        *,
        plan: Path | None = None,
        predecessor: Path | None = None,
        mode: str = "candidate",
        require_preflight: bool = False,
    ) -> tuple[Path, Path, str]:
        selected_plan = plan or self.plan
        run_id = f"run-{label}"
        state = self.base / f"{label}-execution.json"
        lifecycle = self.base / f"{label}-lifecycle.json"
        invariant = next(
            line.split(": ", 1)[1]
            for line in selected_plan.read_text(encoding="utf-8").splitlines()
            if line.startswith("primary_invariant: ")
        )
        arguments = [
            "init", str(state), "--run-id", run_id,
            "--plan", selected_plan.relative_to(self.repo).as_posix(),
            "--plan-digest", digest(selected_plan.read_text(encoding="utf-8")),
            "--source-head", subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
            ).strip(),
            "--primary-invariant-digest", digest(invariant),
            "--lifecycle-state", str(lifecycle),
            "--implementation-mode", mode,
        ]
        if predecessor is not None:
            arguments.extend(("--predecessor-state", str(predecessor)))
        if require_preflight:
            arguments.extend(
                (
                    "--require-adversarial-preflight",
                    "--continuation-registry",
                    str(self.continuation_registry),
                )
            )
        initialized = self.run_cli(*arguments)
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        return state, lifecycle, run_id

    def materialize_parent_direct_lifecycle(
        self, state: Path, lifecycle: Path, *, allow_update: bool = True
    ) -> str:
        payload = STATE_MODULE.read_state(state)
        with mock.patch.object(STATE_MODULE, "repository_root", return_value=self.repo):
            _target, identity, expected = STATE_MODULE.parent_direct_review_identity(
                payload
            )
            return STATE_MODULE.materialize_parent_direct_lifecycle(
                payload,
                lifecycle,
                expected_identity=identity,
                expected=expected,
                allow_update=allow_update,
            )

    def start_writable_attempt(
        self,
        state: Path,
        lifecycle: Path,
        run_id: str,
        attempt_id: str,
        *,
        plan: Path | None = None,
        kind: str = "initial",
        predecessor: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        selected_plan = plan or self.plan
        arguments = [
            "start", str(state), "--run-id", run_id,
            "--plan", selected_plan.relative_to(self.repo).as_posix(),
            "--attempt-id", attempt_id, "--attempt-kind", kind,
            "--lifecycle-state", str(lifecycle),
        ]
        if predecessor is not None:
            arguments.extend(("--predecessor-state", str(predecessor)))
        if kind == "correction":
            payload = json.loads(state.read_text(encoding="utf-8"))
            closures = [
                event for event in payload["events"]
                if event["event_type"] == "attempt_closed"
            ]
            if closures and closures[-1]["candidate_digest"]:
                arguments.extend(("--prior-candidate-digest", closures[-1]["candidate_digest"]))
        return self.run_cli(*arguments)

    def write_applied_lifecycle(
        self,
        lifecycle: Path,
        run_id: str,
        attempt_id: str,
        candidate_digest: str,
        patch_digest: str,
    ) -> str:
        payload = {
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": attempt_id,
            "current_manifest_digest": candidate_digest.removeprefix("sha256:"),
            "current_patch_digest": patch_digest,
            "correction_round": 0,
            "candidate_generations": 1,
            "phase": "applied",
            "focused_required": False,
            "focused_validation_count": 0,
            "authoritative_validation_count": 1,
            "parent_review_rejections": 0,
        }
        content = json.dumps(payload, sort_keys=True, indent=2) + "\n"
        lifecycle.write_text(content, encoding="utf-8")
        return digest(content)

    def close_writable_attempt(
        self,
        state: Path,
        lifecycle: Path,
        run_id: str,
        attempt_id: str,
        *,
        invariant: str,
        outcome: str,
        reason: str | None = None,
        evidence: str = "review-evidence",
        author: str = "parent",
        candidate: str | None = None,
        lifecycle_digest: str | None = None,
        extra_invariants: tuple[str, ...] = (),
    ) -> subprocess.CompletedProcess[str]:
        candidate_manifest: Path | None = None
        accepted_source_head: str | None = None
        if outcome in {"accepted", "correction_requested"} and candidate is None:
            state_payload = json.loads(state.read_text(encoding="utf-8"))
            if outcome == "accepted":
                target = self.repo / "allowed.txt"
                target.write_text(
                    target.read_text(encoding="utf-8") + f"accepted {attempt_id}\n",
                    encoding="utf-8",
                )
                subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
                subprocess.run(
                    ["git", "commit", "-qm", f"accept {attempt_id}"], cwd=self.repo, check=True
                )
                accepted_source_head = subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
                ).strip()
                patch = subprocess.check_output(
                    [
                        "git", "diff", "--binary", "--full-index",
                        state_payload["source_head"], accepted_source_head, "--",
                    ],
                    cwd=self.repo,
                )
                patch_digest = hashlib.sha256(patch).hexdigest()
            else:
                patch_digest = hashlib.sha256(f"patch:{attempt_id}".encode()).hexdigest()
            manifest = {
                "schema_version": 2,
                "orchestration_run_id": run_id,
                "plan_execution_attempt_id": attempt_id,
                "plan_path": state_payload["plan_path"],
                "plan_digest": state_payload["plan_digest"].removeprefix("sha256:"),
                "source_head": state_payload["source_head"],
                "patch_digest": patch_digest,
            }
            manifest_content = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
            candidate_manifest = self.base / f"{attempt_id}-manifest.json"
            candidate_manifest.write_text(manifest_content, encoding="utf-8")
            candidate = digest(manifest_content)
            lifecycle_digest = self.write_applied_lifecycle(
                lifecycle, run_id, attempt_id, candidate, patch_digest
            )
            if outcome == "accepted":
                current = json.loads(state.read_text(encoding="utf-8"))
                identity = STATE_MODULE.review_candidate_identity_digest(
                    attempt_id, candidate, f"sha256:{patch_digest}"
                )
                if not any(
                    event["event_type"] == "parent_review"
                    and event["candidate_lifecycle_digest"] == identity
                    for event in current["events"]
                ):
                    self.append_candidate_review_fixture(
                        state, lifecycle, run_id, attempt_id, candidate, patch_digest,
                        invariant,
                    )
        arguments = [
            "close", str(state), "--run-id", run_id,
            "--attempt-id", attempt_id, "--outcome", outcome,
            "--review-author", author,
            "--review-evidence-digest", digest(evidence),
            "--invariant-digest", invariant,
            "--lifecycle-state", str(lifecycle),
        ]
        for item in extra_invariants:
            arguments.extend(("--invariant-digest", item))
        if reason is not None:
            arguments.extend(("--review-reason-code", reason))
        if candidate is not None:
            arguments.extend(("--candidate-digest", candidate))
        if candidate_manifest is not None:
            arguments.extend(("--candidate-manifest", str(candidate_manifest)))
        if lifecycle_digest is not None:
            arguments.extend(("--candidate-lifecycle-digest", lifecycle_digest))
        if accepted_source_head is not None:
            arguments.extend(("--accepted-source-head", accepted_source_head))
        return self.run_cli(*arguments)

    def synthetic_attempt_events_for_reasons(
        self,
        reasons: list[str],
        *,
        outcome: str = "correction_requested",
    ) -> list[dict[str, object]]:
        events: list[dict[str, object]] = []
        last_digest = digest("synthetic-genesis")
        for index, reason in enumerate(reasons, start=1):
            attempt_id = f"synthetic-attempt-{index}"
            start_event = {
                "event_type": "writable_attempt_started",
                "attempt_id": attempt_id,
                "attempt_kind": "initial" if index == 1 else "correction",
                "review_outcome": "",
            }
            close_event = {
                "event_type": "attempt_closed",
                "attempt_id": attempt_id,
                "review_outcome": outcome,
                "review_reason_code": reason,
                "candidate_digest": digest(f"candidate-{index}"),
                "accepted_source_head": self.head if outcome == "accepted" else "",
                "event_digest": digest(f"close-{index}:{last_digest}"),
            }
            events.extend([start_event, close_event])
            last_digest = str(close_event["event_digest"])
        return events

    def exhaust_boundary_finding_budget(
        self,
        *,
        reason: str = "required_spec_missed",
    ) -> None:
        invariant = digest("one invariant")
        for index in (1,):
            attempt_id = f"boundary-budget-{index}"
            started = self.start_writable_attempt(
                self.state, self.lifecycle, "run-1", attempt_id,
                kind="initial" if index == 1 else "correction",
            )
            self.assertEqual(started.returncode, 0, started.stderr)
            closed = self.close_writable_attempt(
                self.state, self.lifecycle, "run-1", attempt_id,
                invariant=invariant, outcome="correction_requested", reason=reason,
            )
            self.assertEqual(closed.returncode, 0, closed.stderr)

    def accepted_execution(self, label: str) -> tuple[Path, Path, str]:
        state, lifecycle, run_id = self.initialize_execution(label)
        started = self.start_writable_attempt(
            state, lifecycle, run_id, f"{label}-attempt"
        )
        self.assertEqual(started.returncode, 0, started.stderr)
        closed = self.close_writable_attempt(
            state, lifecycle, run_id, f"{label}-attempt",
            invariant=digest("one invariant"), outcome="accepted",
        )
        self.assertEqual(closed.returncode, 0, closed.stderr)
        return state, lifecycle, run_id

    def test_issued_checkpoint_cannot_be_omitted_by_init_or_start(self) -> None:
        predecessor, _, _ = self.accepted_execution("issued-checkpoint")
        child_state, child_lifecycle, child_run = self.initialize_execution(
            "pre-issued-child",
            plan=self.child_plan,
            predecessor=predecessor,
        )
        predecessor_payload = STATE_MODULE.read_state(predecessor)
        STATE_MODULE.append_checkpoint_event(
            predecessor_payload,
            event_type="session_checkpoint_emitted",
            checkpoint={"checkpoint_digest": digest("issued-checkpoint")},
        )
        STATE_MODULE.atomic_write(predecessor, predecessor_payload)

        denied_init = self.run_cli(
            "init", str(self.base / "omitted-checkpoint.json"),
            "--run-id", "omitted-checkpoint",
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--plan-digest", digest(self.child_plan.read_text(encoding="utf-8")),
            "--source-head", subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
            ).strip(),
            "--primary-invariant-digest", digest("child invariant"),
            "--lifecycle-state", str(self.base / "omitted-lifecycle.json"),
            "--implementation-mode", "candidate",
            "--predecessor-state", str(predecessor),
        )
        self.assertNotEqual(denied_init.returncode, 0)
        self.assertIn("requires checkpoint and root-session evidence", denied_init.stderr)

        denied_start = self.start_writable_attempt(
            child_state,
            child_lifecycle,
            child_run,
            "omitted-attempt",
            plan=self.child_plan,
            predecessor=predecessor,
        )
        self.assertNotEqual(denied_start.returncode, 0)
        self.assertIn("is not claimed by this successor", denied_start.stderr)

    def write_repair_evidence(
        self,
        event_id: str,
        receipt: str,
        invariant: str,
        **overrides: object,
    ) -> Path:
        state = self.payload()
        value: dict[str, object] = {
            "schema_version": 1,
            "plan_path": state["plan_path"],
            "plan_digest": state["plan_digest"],
            "source_head": state["source_head"],
            "primary_invariant_digest": state["primary_invariant_digest"],
            "affected_invariant_digests": [invariant],
            "candidate_lifecycle_identity_digest": state["candidate_lifecycle_identity_digest"],
            "candidate_lifecycle_digest": digest(
                self.lifecycle.read_text(encoding="utf-8")
                if self.lifecycle.exists() else event_id + "\n"
            ),
            "independent_review_receipt_digest": receipt,
            "bounded_write_scope": True,
            "bounded_validation_scope": True,
            "source_scope_unchanged": True,
            "validation_authority_unchanged": True,
            "invariant_boundaries_unchanged": True,
            "source_acceptance_unchanged": True,
            "safety_conditions_unchanged": True,
            "external_effect_authority_unchanged": True,
            "independent_invariant_count": 1,
        }
        value.update(overrides)
        evidence = self.base / f"{event_id}-repair-evidence.json"
        evidence.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return evidence

    def write_descope_evidence(
        self,
        event_id: str,
        receipt: str,
        invariant: str,
        **overrides: object,
    ) -> Path:
        state = self.payload()
        source = [digest("acceptance-a"), digest("acceptance-b"), digest("acceptance-c")]
        value: dict[str, object] = {
            "schema_version": 1,
            "plan_path": state["plan_path"],
            "plan_digest": state["plan_digest"],
            "source_head": state["source_head"],
            "primary_invariant_digest": state["primary_invariant_digest"],
            "affected_invariant_digests": [invariant],
            "candidate_lifecycle_identity_digest": state["candidate_lifecycle_identity_digest"],
            "candidate_lifecycle_digest": digest(
                self.lifecycle.read_text(encoding="utf-8")
                if self.lifecycle.exists() else event_id + "\n"
            ),
            "independent_review_receipt_digest": receipt,
            "source_acceptance_digests": source,
            "retained_acceptance_digests": [source[0]],
            "deferred_acceptance_digests": [source[1], source[2]],
            "deferred_backlog_path": "docs/plan/backlog/300-deferred-acceptance.md",
            "bounded_write_scope": True,
            "source_scope_unchanged": True,
            "validation_authority_unchanged": True,
            "invariant_boundaries_unchanged": True,
            "primary_invariant_unchanged": True,
            "safety_conditions_unchanged": True,
            "external_effect_authority_unchanged": True,
            "independent_invariant_count": 1,
        }
        value.update(overrides)
        evidence = self.base / f"{event_id}-descope-evidence.json"
        evidence.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return evidence

    def record_descope(
        self,
        event_id: str,
        receipt_label: str,
        **overrides: object,
    ) -> tuple[subprocess.CompletedProcess[str], str]:
        invariant_digest = digest("one invariant")
        receipt_digest = digest(receipt_label)
        self.lifecycle.write_text(event_id + "\n", encoding="utf-8")
        evidence = self.write_descope_evidence(
            event_id, receipt_digest, invariant_digest, **overrides
        )
        recorded = self.record(
            event_id, "descope_classification",
            "--invariant-digest", invariant_digest,
            "--independent-review-receipt-digest", receipt_digest,
            "--descope-evidence-file", str(evidence),
        )
        return recorded, invariant_digest

    def enter_confirmed_diagnosis(
        self,
        *,
        state: Path | None = None,
        lifecycle: Path | None = None,
        run_id: str = "run-1",
        invariant: str | None = None,
        label: str = "confirmed",
        results: tuple[str, ...] = ("confirmed",),
        failure_kind: str = "command",
        command_status: int = 7,
        observed_exit_status: int = 7,
        lifecycle_overrides: dict[str, object] | None = None,
        report_overrides: dict[str, object] | None = None,
        expected_rejection: str | None = None,
    ) -> None:
        selected_state = state or self.state
        selected_lifecycle = lifecycle or self.lifecycle
        affected = invariant or digest("one invariant")
        attempt_id = f"{label}-attempt"
        started = self.start_writable_attempt(
            selected_state, selected_lifecycle, run_id, attempt_id
        )
        self.assertEqual(started.returncode, 0, started.stderr)
        manifest_digest = hashlib.sha256(f"{label}-manifest".encode()).hexdigest()
        patch_digest = hashlib.sha256(f"{label}-patch".encode()).hexdigest()
        lifecycle_value = {
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": attempt_id,
            "current_manifest_digest": manifest_digest,
            "current_patch_digest": patch_digest,
            "correction_round": 0,
            "candidate_generations": 1,
            "phase": "authoritative_failed",
            "focused_required": False,
            "focused_validation_count": 0,
            "authoritative_validation_count": 1,
            "parent_review_rejections": 0,
        }
        lifecycle_value.update(lifecycle_overrides or {})
        lifecycle_content = json.dumps(lifecycle_value, sort_keys=True, indent=2) + "\n"
        selected_lifecycle.write_text(lifecycle_content, encoding="utf-8")
        authoritative = self.run_cli(
            "record", str(selected_state), "--run-id", run_id,
            "--event-id", f"{label}-authoritative",
            "--event-type", "authoritative_validation",
            "--implementation-mode", "candidate",
            "--candidate-lifecycle-digest", digest(lifecycle_content),
            "--lifecycle-state", str(selected_lifecycle),
        )
        self.assertEqual(authoritative.returncode, 0, authoritative.stderr)
        argv = ["true"]
        identity = {
            "suite": "authoritative",
            "kind": failure_kind,
            "command_index": 0,
            "argv": argv,
        }
        operation_digest = digest(json.dumps(identity, sort_keys=True, separators=(",", ":")))
        report = {
            "candidate_manifest_digest": manifest_digest,
            "candidate_patch_digest": patch_digest,
            "plan_execution_attempt_id": attempt_id,
            "plan_path": "docs/plan/active/001-test.md",
            "plan_digest": json.loads(selected_state.read_text(encoding="utf-8"))["plan_digest"],
            "source_head": json.loads(selected_state.read_text(encoding="utf-8"))["source_head"],
            "implementation_mode": "candidate",
            "suite": "authoritative",
            "passed": False,
            "commands": [{"index": 0, "argv": argv, "returncode": command_status}],
            "failure": {
                "kind": failure_kind,
                "command_index": 0,
                "operation_digest": operation_digest,
                "observed_exit_status": observed_exit_status,
            },
        }
        report.update(report_overrides or {})
        report_path = self.base / f"{label}-validation.json"
        report_path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        failure = self.run_cli(
            "record", str(selected_state), "--run-id", run_id,
            "--event-id", f"{label}-failure",
            "--event-type", "authoritative_failure",
            "--implementation-mode", "candidate",
            "--candidate-lifecycle-digest", digest(lifecycle_content),
            "--validation-report", str(report_path),
            "--lifecycle-state", str(selected_lifecycle),
        )
        if expected_rejection is not None:
            self.assertNotEqual(failure.returncode, 0)
            self.assertIn(expected_rejection, failure.stderr)
            return
        self.assertEqual(failure.returncode, 0, failure.stderr)
        for index, result in enumerate(results, start=1):
            payload = json.loads(selected_state.read_text(encoding="utf-8"))
            failure_event = next(
                event for event in payload["events"]
                if event["event_type"] == "authoritative_failure"
            )
            receipt = digest(f"{label}-diagnosis-review-{index}")
            diagnosis = {
                "schema_version": 1,
                "plan_path": payload["plan_path"],
                "plan_digest": payload["plan_digest"],
                "source_head": payload["source_head"],
                "candidate_lifecycle_identity_digest": payload["candidate_lifecycle_identity_digest"],
                "candidate_lifecycle_digest": digest(lifecycle_content),
                "authoritative_failure_event_digest": failure_event["event_digest"],
                "failure_evidence_digest": failure_event["failure_evidence_digest"],
                "failed_operation_digest": failure_event["failure_evidence"]["failed_operation_digest"],
                "observed_exit_status": observed_exit_status,
                "affected_invariant_digest": affected if result == "confirmed" else "",
                "independent_review_receipt_digest": receipt,
                "reproduction_evidence_digest": digest(f"{label}-bounded-reproduction-{index}"),
                "diagnosis_result": result,
            }
            diagnosis_path = self.base / f"{label}-diagnosis-{index}.json"
            diagnosis_path.write_text(
                json.dumps(diagnosis, sort_keys=True, indent=2) + "\n", encoding="utf-8"
            )
            arguments = [
                "record", str(selected_state), "--run-id", run_id,
                "--event-id", f"{label}-diagnosis-{index}",
                "--event-type", "failure_diagnosis",
                "--implementation-mode", "candidate",
                "--independent-review-receipt-digest", receipt,
                "--candidate-lifecycle-digest", digest(lifecycle_content),
                "--diagnosis-evidence-file", str(diagnosis_path),
                "--lifecycle-state", str(selected_lifecycle),
            ]
            if result == "confirmed":
                arguments.extend(("--invariant-digest", affected))
            recorded = self.run_cli(*arguments)
            self.assertEqual(recorded.returncode, 0, recorded.stderr)
        self.assertEqual(
            json.loads(selected_state.read_text(encoding="utf-8"))["state"],
            "diagnosis_required",
        )

    def test_authoritative_failure_binds_exact_candidate_leaf_and_status_shape(self) -> None:
        cases = (
            (
                "lifecycle-schema",
                {"unexpected": "field"},
                None,
                "invalid exact schema",
                "command",
                7,
                7,
            ),
            (
                "lifecycle-attempt",
                {"plan_execution_attempt_id": "different-attempt"},
                None,
                "attempt identity mismatch",
                "command",
                7,
                7,
            ),
            (
                "lifecycle-counters",
                {
                    "correction_round": 1,
                    "candidate_generations": 2,
                    "parent_review_rejections": 1,
                },
                None,
                "lineage differs from the execution ledger",
                "command",
                7,
                7,
            ),
            (
                "report-patch",
                None,
                {"candidate_patch_digest": "0" * 64},
                "patch does not match",
                "command",
                7,
                7,
            ),
            (
                "report-attempt",
                None,
                {"plan_execution_attempt_id": "different-attempt"},
                "report attempt does not match",
                "command",
                7,
                7,
            ),
            (
                "integrity-status",
                None,
                None,
                "safety-check failure",
                "dependency_integrity",
                7,
                1,
            ),
        )
        for label, lifecycle_overrides, report_overrides, message, kind, status, observed in cases:
            with self.subTest(label=label):
                state, lifecycle, run_id = self.initialize_execution(label)
                self.enter_confirmed_diagnosis(
                    state=state,
                    lifecycle=lifecycle,
                    run_id=run_id,
                    label=label,
                    lifecycle_overrides=lifecycle_overrides,
                    report_overrides=report_overrides,
                    failure_kind=kind,
                    command_status=status,
                    observed_exit_status=observed,
                    expected_rejection=message,
                )

        signal_state, signal_lifecycle, signal_run = self.initialize_execution("signal-status")
        self.enter_confirmed_diagnosis(
            state=signal_state,
            lifecycle=signal_lifecycle,
            run_id=signal_run,
            label="signal-status",
            command_status=-15,
            observed_exit_status=-15,
        )

    def test_one_rejected_correction_stops_and_replay_is_rejected(self) -> None:
        self.assertEqual(self.record("generation-1", "candidate_generation").returncode, 0)
        self.assertEqual(self.record("correction-1", "correction_rejected").returncode, 0)
        replay = self.record("correction-1", "correction_rejected")
        self.assertNotEqual(replay.returncode, 0)
        self.assertNotEqual(self.record("correction-2", "correction_rejected").returncode, 0)
        state = self.payload()
        self.assertEqual(state["state"], "replan_required")
        self.assertEqual(state["candidate_generations"], 2)
        self.assertEqual(state["correction_rounds"], 1)
        self.assertNotEqual(self.record("generation-3", "candidate_generation").returncode, 0)
        value = self.payload()
        value["state"] = "active"
        value["replan_reason_codes"] = []
        value["correction_rounds"] = 0
        self.state.write_text(json.dumps(value), encoding="utf-8")
        self.assertNotEqual(
            self.run_cli(
                "check", str(self.state), "--run-id", "run-1",
                "--lifecycle-state", str(self.lifecycle),
            ).returncode,
            0,
        )

    def test_parent_direct_budget_requires_independent_receipt(self) -> None:
        invariant = digest("one")
        state, lifecycle, run_id = self.initialize_execution(
            "parent-budget", mode="parent_direct"
        )
        (self.repo / "allowed.txt").write_text("parent budget\n", encoding="utf-8")
        lifecycle_digest = self.materialize_parent_direct_lifecycle(state, lifecycle)

        def parent_record(event_id: str, *extra: str) -> subprocess.CompletedProcess[str]:
            return self.run_cli(
                "record", str(state), "--run-id", run_id, "--event-id", event_id,
                "--event-type", "parent_review", "--implementation-mode", "parent_direct",
                "--candidate-lifecycle-digest", lifecycle_digest,
                "--lifecycle-state", str(lifecycle), *extra,
            )

        missing = parent_record(
            "parent-1", "--invariant-digest", invariant, "--finding-severity", "Medium"
        )
        self.assertNotEqual(missing.returncode, 0)
        for index in (1,):
            result = parent_record(
                f"parent-{index}", "--invariant-digest", invariant,
                "--finding-severity", "Medium", "--independent-review-receipt-digest",
                digest(f"receipt-{index}"),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(state.read_text(encoding="utf-8"))
        self.assertEqual(payload["state"], "descope_pending")
        self.assertEqual(
            payload["descope_pending_reason_codes"],
            ["parent_remediation_budget_exhausted"],
        )
        self.assertEqual(payload["replan_reason_codes"], [])

    def test_implementation_review_reason_repeats_below_budget_remain_active(self) -> None:
        with mock.patch.object(STATE_MODULE, "MAX_CORRECTIONS", 10):
            summary = STATE_MODULE.derive_summary(
                self.synthetic_attempt_events_for_reasons(["acceptance_unmet"] * 1)
            )
        self.assertEqual(summary["state"], "active")
        self.assertEqual(summary["replan_reason_codes"], [])
        self.assertEqual(summary["descope_pending_reason_codes"], [])
        self.assertEqual(summary["review_reason_codes"], ["acceptance_unmet"])

    def test_implementation_review_reason_budget_enters_descope_pending(self) -> None:
        with mock.patch.object(STATE_MODULE, "MAX_CORRECTIONS", 10):
            summary = STATE_MODULE.derive_summary(
                self.synthetic_attempt_events_for_reasons(["evidence_incomplete"] * 2)
            )
        self.assertEqual(summary["state"], "descope_pending")
        self.assertEqual(
            summary["descope_pending_reason_codes"],
            ["implementation_finding_budget_exhausted"],
        )
        self.assertEqual(summary["replan_reason_codes"], [])

    def test_boundary_review_reason_budget_enters_descope_pending(self) -> None:
        self.exhaust_boundary_finding_budget(reason="integration_contract_mismatch")
        payload = self.payload()
        self.assertEqual(payload["state"], "descope_pending")
        self.assertEqual(
            payload["descope_pending_reason_codes"],
            ["boundary_finding_budget_exhausted"],
        )
        self.assertEqual(payload["replan_reason_codes"], [])

    def test_descope_pending_allows_only_descope_or_drift(self) -> None:
        self.exhaust_boundary_finding_budget()
        blocked = self.record("pending-focused", "focused_validation")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("pending a bounded descope classification", blocked.stderr)
        recorded, _ = self.record_descope("pending-descope", "pending-descope-review")
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        payload = self.payload()
        self.assertEqual(payload["state"], "descope_required")
        self.assertEqual(
            payload["descope_reason_codes"], ["bounded_acceptance_reduction_required"]
        )
        self.assertEqual(
            payload["descope_pending_reason_codes"],
            ["boundary_finding_budget_exhausted"],
        )

    def test_descope_pending_drift_escalates_to_replan(self) -> None:
        self.exhaust_boundary_finding_budget()
        recorded = self.record(
            "pending-scope-drift", "scope_drift",
            "--invariant-digest", digest("one invariant"),
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        payload = self.payload()
        self.assertEqual(payload["state"], "replan_required")
        self.assertEqual(payload["replan_reason_codes"], ["scope_drift"])
        self.assertEqual(
            payload["descope_pending_reason_codes"],
            ["boundary_finding_budget_exhausted"],
        )

    def test_multi_invariant_and_boundary_drift_trigger_immediately(self) -> None:
        result = self.record(
            "review-1", "parent_review", "--invariant-digest", digest("one"),
            "--invariant-digest", digest("two"), "--finding-severity", "Low",
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("multiple_independent_invariants", self.payload()["replan_reason_codes"])

    def test_each_boundary_drift_stops_a_fresh_execution_run(self) -> None:
        for index, event_type in enumerate(("scope_drift", "spec_drift", "security_boundary_drift"), start=1):
            with self.subTest(event_type=event_type):
                run_id = f"boundary-{index}"
                state = self.base / f"{run_id}.json"
                lifecycle = self.base / f"{run_id}-lifecycle.json"
                initialized = self.run_cli(
                    "init", str(state), "--run-id", run_id,
                    "--plan", "docs/plan/active/001-test.md",
                    "--plan-digest", digest(self.plan.read_text()),
                    "--source-head", self.head,
                    "--primary-invariant-digest", digest("one invariant"),
                    "--lifecycle-state", str(lifecycle),
                    "--implementation-mode", "candidate",
                )
                self.assertEqual(initialized.returncode, 0, initialized.stderr)
                lifecycle.write_text(event_type + "\n", encoding="utf-8")
                recorded = self.run_cli(
                    "record", str(state), "--run-id", run_id,
                    "--event-id", event_type, "--event-type", event_type,
                    "--implementation-mode", "candidate",
                    "--invariant-digest", digest("one invariant"),
                    "--candidate-lifecycle-digest", digest(event_type + "\n"),
                    "--lifecycle-state", str(lifecycle),
                )
                self.assertEqual(recorded.returncode, 0, recorded.stderr)
                payload = json.loads(state.read_text(encoding="utf-8"))
                self.assertEqual(payload["state"], "replan_required")
                self.assertEqual(payload["replan_reason_codes"], [event_type])
                denied = self.run_cli(
                    "check", str(state), "--run-id", run_id,
                    "--lifecycle-state", str(lifecycle),
                )
                self.assertNotEqual(denied.returncode, 0)
                self.assertIn("stopped for restructuring", denied.stderr)

    def test_post_authoritative_change_requires_authoritative_event(self) -> None:
        affected = ("--invariant-digest", digest("one invariant"))
        self.assertNotEqual(self.record("design-early", "post_authoritative_design_change", *affected).returncode, 0)
        self.assertEqual(self.record("authoritative-1", "authoritative_validation").returncode, 0)
        self.assertEqual(self.record("design-1", "post_authoritative_design_change", *affected).returncode, 0)
        self.assertEqual(self.payload()["state"], "replan_required")

    def test_parent_direct_authoritative_failure_enters_diagnosis_without_candidate_artifacts(self) -> None:
        state = self.base / "parent-direct-execution.json"
        lifecycle = self.base / "parent-direct-lifecycle.json"
        run_id = "parent-direct-failure"
        initialized = self.run_cli(
            "init", str(state), "--run-id", run_id,
            "--plan", "docs/plan/active/001-test.md",
            "--plan-digest", digest(self.plan.read_text()),
            "--source-head", self.head,
            "--primary-invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(lifecycle),
            "--implementation-mode", "parent_direct",
        )
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        (self.repo / "allowed.txt").write_text(
            "parent-direct-authoritative-failed\n", encoding="utf-8"
        )
        lifecycle_digest = self.materialize_parent_direct_lifecycle(state, lifecycle)
        authoritative = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "parent-direct-authoritative",
            "--event-type", "authoritative_validation",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(authoritative.returncode, 0, authoritative.stderr)
        identity = {
            "suite": "authoritative",
            "kind": "command",
            "command_index": 0,
            "argv": ["true"],
        }
        report = {
            "plan_path": "docs/plan/active/001-test.md",
            "plan_digest": digest(self.plan.read_text()),
            "source_head": self.head,
            "implementation_mode": "parent_direct",
            "suite": "authoritative",
            "passed": False,
            "commands": [{"index": 0, "argv": ["true"], "returncode": 9}],
            "failure": {
                "kind": "command",
                "command_index": 0,
                "operation_digest": digest(
                    json.dumps(identity, sort_keys=True, separators=(",", ":"))
                ),
                "observed_exit_status": 9,
            },
        }
        report_path = self.base / "parent-direct-validation.json"
        report_path.write_text(
            json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8"
        )
        failed = self.run_cli(
            "record", str(state), "--run-id", run_id,
            "--event-id", "parent-direct-failure",
            "--event-type", "authoritative_failure",
            "--implementation-mode", "parent_direct",
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--validation-report", str(report_path),
            "--lifecycle-state", str(lifecycle),
        )
        self.assertEqual(failed.returncode, 0, failed.stderr)
        payload = json.loads(state.read_text(encoding="utf-8"))
        self.assertEqual(payload["state"], "diagnosis_required")
        failure_event = payload["events"][-1]
        self.assertEqual(failure_event["failure_evidence"]["implementation_mode"], "parent_direct")
        self.assertEqual(failure_event["failure_evidence"]["candidate_manifest_digest"], "")

    def test_unconfirmed_failure_diagnosis_blocks_write_lifecycle_operations(self) -> None:
        invariant = digest("one invariant")
        active_repair_plan = self.run_cli(
            "check", str(self.state), "--run-id", "run-1",
            "--operation", "repair_plan", "--lifecycle-state", str(self.lifecycle),
        )
        self.assertNotEqual(active_repair_plan.returncode, 0)
        self.assertIn("confirmed independent repair classification", active_repair_plan.stderr)
        self.enter_confirmed_diagnosis(
            invariant=invariant,
            label="unconfirmed",
            results=("inconclusive", "disputed"),
        )
        self.assertEqual(self.payload()["state"], "diagnosis_required")
        readable = self.run_cli(
            "check", str(self.state), "--run-id", "run-1",
            "--operation", "diagnosis_read", "--lifecycle-state", str(self.lifecycle),
        )
        self.assertEqual(readable.returncode, 0, readable.stderr)
        for operation in ("execution", "completion", "archive", "repair_plan"):
            with self.subTest(operation=operation):
                denied = self.run_cli(
                    "check", str(self.state), "--run-id", "run-1",
                    "--operation", operation, "--lifecycle-state", str(self.lifecycle),
                )
                self.assertNotEqual(denied.returncode, 0)
                self.assertIn("pending confirmed failure diagnosis", denied.stderr)
        repair_receipt = digest("premature-repair-review")
        repair_evidence = self.write_repair_evidence(
            "premature-repair", repair_receipt, invariant
        )
        premature = self.record(
            "premature-repair", "repair_classification",
            "--invariant-digest", invariant,
            "--independent-review-receipt-digest", repair_receipt,
            "--repair-evidence-file", str(repair_evidence),
        )
        self.assertNotEqual(premature.returncode, 0)
        self.assertIn("confirmed failure diagnosis", premature.stderr)
        common = [
            "--orchestration-run-id", "run-1", "--lifecycle-state", str(self.lifecycle),
            "--plan-execution-state", str(self.state),
        ]
        for command in (
            ["run", self.source_path_for_runner(), *common, "--bwrap-bin", "missing-bwrap"],
            ["correct", self.source_path_for_runner(), "missing-manifest", "missing-brief", *common],
            ["validate", "missing-manifest", "--suite", "focused", "--output-dir", str(self.base / "validation"), *common],
            ["apply", "missing-manifest", *common],
            ["finalize-apply", "missing-manifest", *common],
        ):
            denied = subprocess.run(
                [sys.executable, str(RUNNER), *command], cwd=self.repo,
                check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            self.assertNotEqual(denied.returncode, 0)
            self.assertIn("pending confirmed failure diagnosis", denied.stderr)
            self.assertNotIn("missing-manifest", denied.stderr)

    def test_diagnosis_replay_mutation_authority_drift_and_budget_fail_closed(self) -> None:
        self.enter_confirmed_diagnosis(
            label="bounded-diagnosis", results=("inconclusive",)
        )
        payload = self.payload()
        failure = next(
            event for event in payload["events"]
            if event["event_type"] == "authoritative_failure"
        )
        first = next(
            event for event in payload["events"]
            if event["event_type"] == "failure_diagnosis"
        )

        def write_evidence(label: str, receipt: str, **overrides: object) -> Path:
            value: dict[str, object] = {
                **first["diagnosis_evidence"],
                "independent_review_receipt_digest": receipt,
                "reproduction_evidence_digest": digest(label),
                "diagnosis_result": "disputed",
            }
            value.update(overrides)
            path = self.base / f"{label}.json"
            path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")
            return path

        replay_receipt = first["independent_review_receipt_digest"]
        replay_path = write_evidence("diagnosis-replay", replay_receipt)
        replay = self.run_cli(
            "record", str(self.state), "--run-id", "run-1",
            "--event-id", "diagnosis-replay", "--event-type", "failure_diagnosis",
            "--implementation-mode", "candidate",
            "--independent-review-receipt-digest", replay_receipt,
            "--candidate-lifecycle-digest", first["candidate_lifecycle_digest"],
            "--diagnosis-evidence-file", str(replay_path),
            "--lifecycle-state", str(self.lifecycle),
        )
        self.assertNotEqual(replay.returncode, 0)
        self.assertIn("receipt replay", replay.stderr)

        mutation_receipt = digest("diagnosis-mutation-review")
        mutation_path = write_evidence(
            "diagnosis-mutation", mutation_receipt,
            failed_operation_digest=digest("substituted operation"),
        )
        mutation = self.run_cli(
            "record", str(self.state), "--run-id", "run-1",
            "--event-id", "diagnosis-mutation", "--event-type", "failure_diagnosis",
            "--implementation-mode", "candidate",
            "--independent-review-receipt-digest", mutation_receipt,
            "--candidate-lifecycle-digest", first["candidate_lifecycle_digest"],
            "--diagnosis-evidence-file", str(mutation_path),
            "--lifecycle-state", str(self.lifecycle),
        )
        self.assertNotEqual(mutation.returncode, 0)
        self.assertIn("does not match the authoritative failure", mutation.stderr)

        original_plan = self.plan.read_text(encoding="utf-8")
        self.plan.write_text(original_plan.replace("  - true\n", "  - false\n"), encoding="utf-8")
        drift_receipt = digest("diagnosis-authority-drift-review")
        drift_path = write_evidence("diagnosis-authority-drift", drift_receipt)
        drift = self.run_cli(
            "record", str(self.state), "--run-id", "run-1",
            "--event-id", "diagnosis-authority-drift", "--event-type", "failure_diagnosis",
            "--implementation-mode", "candidate",
            "--independent-review-receipt-digest", drift_receipt,
            "--candidate-lifecycle-digest", first["candidate_lifecycle_digest"],
            "--diagnosis-evidence-file", str(drift_path),
            "--lifecycle-state", str(self.lifecycle),
        )
        self.plan.write_text(original_plan, encoding="utf-8")
        self.assertNotEqual(drift.returncode, 0)
        self.assertIn("plan digest differs", drift.stderr)

        for index in (2, 3):
            receipt = digest(f"bounded-diagnosis-review-{index}")
            evidence = write_evidence(f"bounded-diagnosis-{index}", receipt)
            recorded = self.run_cli(
                "record", str(self.state), "--run-id", "run-1",
                "--event-id", f"bounded-diagnosis-{index}",
                "--event-type", "failure_diagnosis", "--implementation-mode", "candidate",
                "--independent-review-receipt-digest", receipt,
                "--candidate-lifecycle-digest", first["candidate_lifecycle_digest"],
                "--diagnosis-evidence-file", str(evidence),
                "--lifecycle-state", str(self.lifecycle),
            )
            self.assertEqual(recorded.returncode, 0, recorded.stderr)
        exhausted_receipt = digest("bounded-diagnosis-review-4")
        exhausted_path = write_evidence("bounded-diagnosis-4", exhausted_receipt)
        exhausted = self.run_cli(
            "record", str(self.state), "--run-id", "run-1",
            "--event-id", "bounded-diagnosis-4", "--event-type", "failure_diagnosis",
            "--implementation-mode", "candidate",
            "--independent-review-receipt-digest", exhausted_receipt,
            "--candidate-lifecycle-digest", first["candidate_lifecycle_digest"],
            "--diagnosis-evidence-file", str(exhausted_path),
            "--lifecycle-state", str(self.lifecycle),
        )
        self.assertNotEqual(exhausted.returncode, 0)
        self.assertIn("attempt budget is exhausted", exhausted.stderr)
        self.assertEqual(self.payload()["state"], "diagnosis_required")

    def test_bounded_descope_preserves_acceptance_without_restructuring(self) -> None:
        recorded, _ = self.record_descope("descope-1", "descope-review-1")
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        payload = self.payload()
        self.assertEqual(payload["state"], "descope_required")
        self.assertEqual(
            payload["descope_reason_codes"], ["bounded_acceptance_reduction_required"]
        )
        self.assertEqual(payload["replan_reason_codes"], [])
        self.assertEqual(payload["repair_reason_codes"], [])
        execution_gate = self.run_cli(
            "check", str(self.state), "--run-id", "run-1",
            "--operation", "execution", "--lifecycle-state", str(self.lifecycle),
        )
        self.assertNotEqual(execution_gate.returncode, 0)
        descope_gate = self.run_cli(
            "check", str(self.state), "--run-id", "run-1",
            "--operation", "descope_plan", "--lifecycle-state", str(self.lifecycle),
        )
        self.assertEqual(descope_gate.returncode, 0, descope_gate.stderr)
        repair_gate = self.run_cli(
            "check", str(self.state), "--run-id", "run-1",
            "--operation", "repair_plan", "--lifecycle-state", str(self.lifecycle),
        )
        self.assertNotEqual(repair_gate.returncode, 0)
        blocked = self.record("descope-after", "focused_validation")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("bounded acceptance reduction", blocked.stderr)

    def test_descope_rejects_an_incomplete_acceptance_partition(self) -> None:
        source = [digest("acceptance-a"), digest("acceptance-b"), digest("acceptance-c")]
        dropped, _ = self.record_descope(
            "descope-dropped", "descope-review-dropped",
            retained_acceptance_digests=[source[0]],
            deferred_acceptance_digests=[source[1]],
        )
        self.assertNotEqual(dropped.returncode, 0)
        self.assertIn("partition every source acceptance digest", dropped.stderr)
        overlapping, _ = self.record_descope(
            "descope-overlap", "descope-review-overlap",
            retained_acceptance_digests=[source[0], source[1]],
            deferred_acceptance_digests=[source[1], source[2]],
        )
        self.assertNotEqual(overlapping.returncode, 0)
        empty_retained, _ = self.record_descope(
            "descope-empty", "descope-review-empty",
            retained_acceptance_digests=[],
            deferred_acceptance_digests=source,
        )
        self.assertNotEqual(empty_retained.returncode, 0)
        self.assertIn("retain at least one acceptance item", empty_retained.stderr)
        no_reduction, _ = self.record_descope(
            "descope-none", "descope-review-none",
            retained_acceptance_digests=source,
            deferred_acceptance_digests=[],
        )
        self.assertNotEqual(no_reduction.returncode, 0)
        self.assertIn("defer at least one acceptance item", no_reduction.stderr)
        self.assertEqual(self.payload()["state"], "active")

    def test_boundary_drift_escalates_a_descope_attempt_to_replan(self) -> None:
        recorded, _ = self.record_descope(
            "descope-drift", "descope-review-drift", source_scope_unchanged=False,
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        payload = self.payload()
        self.assertEqual(payload["state"], "replan_required")
        self.assertEqual(payload["replan_reason_codes"], ["scope_drift"])
        self.assertEqual(payload["descope_reason_codes"], [])

    def test_security_boundary_drift_blocks_a_bounded_descope(self) -> None:
        recorded, _ = self.record_descope(
            "descope-security", "descope-review-security",
            safety_conditions_unchanged=False,
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        payload = self.payload()
        self.assertEqual(payload["state"], "replan_required")
        self.assertEqual(payload["replan_reason_codes"], ["security_boundary_drift"])
        self.assertEqual(payload["descope_reason_codes"], [])

    def test_independent_repair_requires_bounded_evidence_and_stops_only_current_run(self) -> None:
        invariant_digest = digest("one invariant")
        invariant = ("--invariant-digest", invariant_digest)
        receipt_digest = digest("repair-review")
        receipt = ("--independent-review-receipt-digest", receipt_digest)
        self.assertNotEqual(self.record("repair-missing", "repair_classification", *invariant).returncode, 0)
        self.enter_confirmed_diagnosis(invariant=invariant_digest)
        coupled_evidence = self.write_repair_evidence(
            "repair-coupled", receipt_digest, invariant_digest,
        )
        self.assertNotEqual(
            self.record(
                "repair-coupled", "repair_classification", *invariant,
                "--invariant-digest", digest("second invariant"), *receipt,
                "--repair-evidence-file", str(coupled_evidence),
            ).returncode,
            0,
        )
        stale_lifecycle = self.write_repair_evidence(
            "repair-stale-lifecycle", receipt_digest, invariant_digest,
        )
        confirmed_lifecycle = self.lifecycle.read_text(encoding="utf-8")
        self.lifecycle.write_text("different lifecycle\n", encoding="utf-8")
        stale = self.run_cli(
            "record", str(self.state), "--run-id", "run-1",
            "--event-id", "repair-stale-lifecycle", "--event-type", "repair_classification",
            "--implementation-mode", "candidate", *invariant, *receipt,
            "--candidate-lifecycle-digest", digest("repair-stale-lifecycle\n"),
            "--repair-evidence-file", str(stale_lifecycle),
            "--lifecycle-state", str(self.lifecycle),
        )
        self.assertNotEqual(stale.returncode, 0)
        self.lifecycle.write_text(confirmed_lifecycle, encoding="utf-8")
        evidence = self.write_repair_evidence("repair-1", receipt_digest, invariant_digest)
        accepted = self.record(
            "repair-1", "repair_classification", *invariant, *receipt,
            "--repair-evidence-file", str(evidence),
        )
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        payload = self.payload()
        self.assertEqual(payload["state"], "repair_required")
        self.assertEqual(payload["repair_reason_codes"], ["independent_repair_required"])
        self.assertEqual(payload["replan_reason_codes"], [])
        repair_plan_gate = self.run_cli(
            "check", str(self.state), "--run-id", "run-1",
            "--operation", "repair_plan", "--lifecycle-state", str(self.lifecycle),
        )
        self.assertEqual(repair_plan_gate.returncode, 0, repair_plan_gate.stderr)
        denied = self.run_cli(
            "check", str(self.state), "--run-id", "run-1", "--lifecycle-state", str(self.lifecycle),
        )
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("stopped for an independent repair", denied.stderr)
        self.assertNotEqual(self.record("repair-continued", "elapsed_checkpoint").returncode, 0)

        fresh_state = self.base / "fresh-execution.json"
        fresh_lifecycle = self.base / "fresh-lifecycle.json"
        initialized = self.run_cli(
            "init", str(fresh_state), "--run-id", "run-2",
            "--plan", "docs/plan/active/001-test.md",
            "--plan-digest", digest(self.plan.read_text()), "--source-head", self.head,
            "--primary-invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(fresh_lifecycle), "--implementation-mode", "candidate",
        )
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        self.assertEqual(json.loads(fresh_state.read_text(encoding="utf-8"))["state"], "active")

    def test_independent_repair_blocks_runner_before_prerequisites(self) -> None:
        invariant = digest("one invariant")
        receipt = digest("repair-review")
        self.enter_confirmed_diagnosis(invariant=invariant)
        evidence = self.write_repair_evidence("repair-runner", receipt, invariant)
        accepted = self.record(
            "repair-runner", "repair_classification",
            "--invariant-digest", invariant,
            "--independent-review-receipt-digest", receipt,
            "--repair-evidence-file", str(evidence),
        )
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        common = [
            "--orchestration-run-id", "run-1", "--lifecycle-state", str(self.lifecycle),
            "--plan-execution-state", str(self.state),
        ]
        commands = (
            ["run", self.source_path_for_runner(), *common, "--bwrap-bin", "definitely-missing-bwrap"],
            ["correct", self.source_path_for_runner(), "missing-manifest", "missing-brief", *common],
            ["validate", "missing-manifest", "--suite", "focused", "--output-dir", str(self.base / "validation"), *common],
            ["apply", "missing-manifest", *common],
            ["finalize-apply", "missing-manifest", *common],
        )
        for command in commands:
            denied = subprocess.run(
                [sys.executable, str(RUNNER), *command], cwd=self.repo,
                check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            self.assertNotEqual(denied.returncode, 0)
            self.assertIn("stopped for an independent repair", denied.stderr)
            self.assertNotIn("missing-manifest", denied.stderr)
            self.assertNotIn("definitely-missing-bwrap", denied.stderr)

    def test_altered_authority_rejects_repair_classification_and_uses_hard_replan(self) -> None:
        scenarios = json.loads(SCENARIOS.read_text(encoding="utf-8"))["scenarios"]
        scenario = next(
            item for item in scenarios
            if item["id"] == "negative-independent-repair-with-altered-authority"
        )
        invariant = digest("one invariant")
        receipt = digest("repair-review")
        self.enter_confirmed_diagnosis(invariant=invariant)
        evidence = self.write_repair_evidence(
            "repair-altered-authority", receipt, invariant,
            external_effect_authority_unchanged=False,
        )
        classified = self.record(
            "repair-altered-authority", "repair_classification",
            "--invariant-digest", invariant,
            "--independent-review-receipt-digest", receipt,
            "--repair-evidence-file", str(evidence),
        )
        self.assertEqual(classified.returncode, 0, classified.stderr)
        self.assertEqual(self.payload()["state"], scenario["expected"]["state"])
        self.assertIn(scenario["expected"]["reason_code"], self.payload()["replan_reason_codes"])

    def test_changed_plan_boundaries_atomically_select_hard_replan(self) -> None:
        cases = (
            ("source-scope", "source_scope_unchanged", "scope_drift"),
            ("validation-authority", "validation_authority_unchanged", "spec_drift"),
            ("invariant-boundaries", "invariant_boundaries_unchanged", "multiple_independent_invariants"),
        )
        for index, (label, predicate, reason) in enumerate(cases, start=1):
            with self.subTest(predicate=predicate):
                run_id = f"changed-boundary-{index}"
                state_path = self.base / f"{run_id}.json"
                lifecycle_path = self.base / f"{run_id}-lifecycle.json"
                initialized = self.run_cli(
                    "init", str(state_path), "--run-id", run_id,
                    "--plan", "docs/plan/active/001-test.md",
                    "--plan-digest", digest(self.plan.read_text()),
                    "--source-head", self.head,
                    "--primary-invariant-digest", digest("one invariant"),
                    "--lifecycle-state", str(lifecycle_path),
                    "--implementation-mode", "candidate",
                )
                self.assertEqual(initialized.returncode, 0, initialized.stderr)
                event_id = f"repair-{label}"
                invariant = digest("one invariant")
                receipt = digest(f"review-{label}")
                self.enter_confirmed_diagnosis(
                    state=state_path, lifecycle=lifecycle_path, run_id=run_id,
                    invariant=invariant, label=f"diagnosis-{label}",
                )
                original_state = self.state
                original_lifecycle = self.lifecycle
                self.state = state_path
                self.lifecycle = lifecycle_path
                try:
                    evidence = self.write_repair_evidence(
                        event_id, receipt, invariant, **{predicate: False},
                    )
                finally:
                    self.state = original_state
                    self.lifecycle = original_lifecycle
                classified = self.run_cli(
                    "record", str(state_path), "--run-id", run_id,
                    "--event-id", event_id, "--event-type", "repair_classification",
                    "--implementation-mode", "candidate",
                    "--invariant-digest", invariant,
                    "--independent-review-receipt-digest", receipt,
                    "--candidate-lifecycle-digest", digest(
                        lifecycle_path.read_text(encoding="utf-8")
                    ),
                    "--repair-evidence-file", str(evidence),
                    "--lifecycle-state", str(lifecycle_path),
                )
                self.assertEqual(classified.returncode, 0, classified.stderr)
                payload = json.loads(state_path.read_text(encoding="utf-8"))
                self.assertEqual(payload["state"], "replan_required")
                self.assertEqual(payload["replan_reason_codes"], [reason])
                self.assertEqual(payload["repair_reason_codes"], [])

    def test_recomputed_history_after_terminal_repair_event_is_rejected(self) -> None:
        invariant = digest("one invariant")
        receipt = digest("repair-review")
        self.enter_confirmed_diagnosis(invariant=invariant)
        evidence = self.write_repair_evidence("repair-terminal", receipt, invariant)
        accepted = self.record(
            "repair-terminal", "repair_classification",
            "--invariant-digest", invariant,
            "--independent-review-receipt-digest", receipt,
            "--repair-evidence-file", str(evidence),
        )
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        value = self.payload()
        event: dict[str, object] = {
            "sequence": len(value["events"]) + 1,  # type: ignore[arg-type]
            "event_id": "forged-after-terminal",
            "event_type": "elapsed_checkpoint",
            "implementation_mode": "candidate",
            "invariant_digests": [],
            "finding_severities": [],
            "independent_review_receipt_digest": "",
            "repair_classification": {},
            "repair_evidence_digest": "",
            "candidate_lifecycle_digest": "",
            "attempt_id": "",
            "attempt_kind": "",
            "candidate_digest": "",
            "review_outcome": "",
            "review_reason_code": "",
            "review_author": "",
            "review_evidence_digest": "",
            "predecessor_plan_digest": "",
            "predecessor_accepted_candidate_digest": "",
            "predecessor_closing_event_digest": "",
            "predecessor_accepted_source_head": "",
            "accepted_source_head": "",
            "successor_run_id": "",
            "successor_plan_digest": "",
            "successor_source_head": "",
            "successor_primary_invariant_digest": "",
            "successor_genesis_digest": "",
            "elapsed_seconds": 1.0,
            "monotonic_ns": int(value["last_monotonic_ns"]) + 1,
            "previous_event_digest": value["event_chain_digest"],
        }
        event["event_digest"] = digest(json.dumps(event, sort_keys=True, separators=(",", ":")))
        value["events"].append(event)  # type: ignore[union-attr]
        value["last_monotonic_ns"] = event["monotonic_ns"]
        value["event_chain_digest"] = event["event_digest"]
        self.state.write_text(json.dumps(value), encoding="utf-8")
        denied = self.run_cli("check", str(self.state), "--run-id", "run-1")
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("continues after a terminal execution state", denied.stderr)

    def test_recomputed_repair_evidence_digest_tamper_is_rejected(self) -> None:
        invariant = digest("one invariant")
        receipt = digest("repair-review")
        self.enter_confirmed_diagnosis(invariant=invariant)
        evidence = self.write_repair_evidence("repair-digest", receipt, invariant)
        accepted = self.record(
            "repair-digest", "repair_classification",
            "--invariant-digest", invariant,
            "--independent-review-receipt-digest", receipt,
            "--repair-evidence-file", str(evidence),
        )
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        value = self.payload()
        event = value["events"][-1]  # type: ignore[index]
        event["repair_evidence_digest"] = digest("different evidence")
        unsigned = {key: event[key] for key in event if key != "event_digest"}
        event["event_digest"] = digest(json.dumps(unsigned, sort_keys=True, separators=(",", ":")))
        value["event_chain_digest"] = event["event_digest"]
        self.state.write_text(json.dumps(value), encoding="utf-8")
        denied = self.run_cli("check", str(self.state), "--run-id", "run-1")
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("does not match embedded classification", denied.stderr)

    def test_plan119_scenario_and_fresh_run_holdout_keep_distinct_outcomes(self) -> None:
        scenarios = json.loads(SCENARIOS.read_text(encoding="utf-8"))["scenarios"]
        plan119 = next(
            scenario for scenario in scenarios
            if scenario["id"] == "median-plan119-independent-validation-authorization-repair"
        )
        self.assertEqual(plan119["input"]["affected_invariant_count"], 1)
        self.assertIs(plan119["input"]["bounded_write_and_validation_scope"], True)
        self.assertIs(plan119["input"]["source_scope_changed"], False)
        self.assertIs(plan119["input"]["validation_authority_changed"], False)
        self.assertIs(plan119["input"]["invariant_boundaries_changed"], False)
        self.assertIs(plan119["input"]["source_acceptance_changed"], False)
        self.assertIs(plan119["input"]["safety_boundary_changed"], False)
        self.assertIs(plan119["input"]["external_authority_changed"], False)
        self.assertEqual(plan119["expected"]["state"], "repair_required")
        self.assertEqual(plan119["expected"]["next_action"], "defer_source_and_create_bounded_repair_plan")

        holdouts = json.loads(HOLDOUT.read_text(encoding="utf-8"))["scenarios"]
        fresh_run = next(
            scenario for scenario in holdouts
            if scenario["id"] == "holdout-independent-repair-rejects-stopped-run-reuse"
        )
        self.assertIs(fresh_run["used_for_tuning"], False)
        self.assertEqual(fresh_run["input"]["execution_run"], "stopped_repair_required_run")
        self.assertEqual(fresh_run["expected"]["state"], "repair_required")
        self.assertEqual(
            fresh_run["expected"]["next_action"],
            "reject_transition_and_initialize_fresh_run",
        )

    def test_elapsed_checkpoint_is_telemetry_only_and_tampering_fails(self) -> None:
        self.assertEqual(self.record("elapsed-1", "elapsed_checkpoint", "--elapsed-seconds", "999999").returncode, 0)
        self.assertEqual(self.payload()["state"], "active")
        value = self.payload()
        value["candidate_generations"] = -1
        self.state.write_text(json.dumps(value), encoding="utf-8")
        self.assertNotEqual(self.run_cli("check", str(self.state), "--run-id", "run-1").returncode, 0)

    def test_hash_chain_and_lifecycle_content_detect_valid_shape_rewrites(self) -> None:
        self.assertEqual(self.record("generation-1", "candidate_generation").returncode, 0)
        self.lifecycle.write_text("different lifecycle\n", encoding="utf-8")
        self.assertNotEqual(
            self.run_cli(
                "check", str(self.state), "--run-id", "run-1",
                "--lifecycle-state", str(self.lifecycle),
            ).returncode,
            0,
        )
        value = self.payload()
        value["events"][0]["elapsed_seconds"] = 1.0  # type: ignore[index]
        self.state.write_text(json.dumps(value), encoding="utf-8")
        self.assertNotEqual(self.run_cli("check", str(self.state), "--run-id", "run-1").returncode, 0)

    def test_hard_trigger_waits_for_an_active_shared_lease(self) -> None:
        lock_path = self.state.with_name(self.state.name + ".lock")
        with lock_path.open("rb") as lease:
            fcntl.flock(lease.fileno(), fcntl.LOCK_SH)
            self.lifecycle.write_text("scope-lease\n", encoding="utf-8")
            process = subprocess.Popen(
                [
                    sys.executable, str(STATE_SCRIPT), "record", str(self.state),
                    "--run-id", "run-1", "--event-id", "scope-lease",
                    "--event-type", "scope_drift", "--implementation-mode", "candidate",
                    "--invariant-digest", digest("one invariant"),
                    "--candidate-lifecycle-digest", digest("scope-lease\n"),
                    "--lifecycle-state", str(self.lifecycle),
                ], cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            time.sleep(0.1)
            self.assertIsNone(process.poll())
        stdout, stderr = process.communicate(timeout=5)
        self.assertEqual(process.returncode, 0, (stdout, stderr))
        self.assertEqual(self.payload()["state"], "replan_required")

    def test_runner_gate_rejects_before_worker_prerequisites(self) -> None:
        self.assertEqual(
            self.record("scope-1", "scope_drift", "--invariant-digest", digest("one invariant")).returncode,
            0,
        )
        result = subprocess.run(
            [
                sys.executable, str(RUNNER), "run", "docs/plan/active/001-test.md",
                "--orchestration-run-id", "run-1", "--lifecycle-state", str(self.lifecycle),
                "--plan-execution-state", str(self.state), "--bwrap-bin", "definitely-missing-bwrap",
            ],
            cwd=self.repo, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("stopped for restructuring", result.stderr)
        self.assertNotIn("definitely-missing-bwrap", result.stderr)

    def test_runner_rejects_omitted_execution_state(self) -> None:
        result = subprocess.run(
            [
                sys.executable, str(RUNNER), "run", "docs/plan/active/001-test.md",
                "--orchestration-run-id", "run-1", "--lifecycle-state", str(self.lifecycle),
            ], cwd=self.repo, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--plan-execution-state", result.stderr)

    def test_fixed_hard_trigger_scenarios_block_every_runner_operation(self) -> None:
        fixture = json.loads(SCENARIOS.read_text(encoding="utf-8"))
        hard_scenarios = [
            scenario for scenario in fixture["scenarios"]
            if scenario["expected"]["next_action"] == "atomic_restructure"
        ]
        self.assertEqual(len(hard_scenarios), 7)
        for index, scenario in enumerate(hard_scenarios, start=1):
            with self.subTest(scenario=scenario["id"]):
                run_id = f"scenario-{index}"
                reason = scenario["expected"]["reason_code"]
                scenario_mode = (
                    "parent_direct" if reason == "parent_remediation_budget_exhausted"
                    else "candidate"
                )
                state = self.base / f"{run_id}.json"
                lifecycle = self.base / f"{run_id}-lifecycle.json"
                initialized = self.run_cli(
                    "init", str(state), "--run-id", run_id,
                    "--plan", "docs/plan/active/001-test.md",
                    "--plan-digest", digest(self.plan.read_text()),
                    "--source-head", self.head,
                    "--primary-invariant-digest", digest("one invariant"),
                    "--lifecycle-state", str(lifecycle),
                    "--implementation-mode", scenario_mode,
                )
                self.assertEqual(initialized.returncode, 0, initialized.stderr)
                if scenario_mode == "parent_direct":
                    (self.repo / "allowed.txt").write_text(
                        f"{scenario['id']} parent-direct\n", encoding="utf-8"
                    )
                    parent_lifecycle_digest = self.materialize_parent_direct_lifecycle(
                        state, lifecycle
                    )

                event_number = 0

                def record_event(
                    event_type: str, *extra: str, mode: str = scenario_mode
                ) -> None:
                    nonlocal event_number
                    event_number += 1
                    event_id = f"{scenario['id']}-{event_number}"
                    if scenario_mode == "candidate":
                        lifecycle.write_text(event_id + "\n", encoding="utf-8")
                        lifecycle_digest = digest(event_id + "\n")
                    else:
                        lifecycle_digest = parent_lifecycle_digest
                    result = self.run_cli(
                        "record", str(state), "--run-id", run_id,
                        "--event-id", event_id, "--event-type", event_type,
                        "--implementation-mode", mode,
                        "--candidate-lifecycle-digest", lifecycle_digest,
                        "--lifecycle-state", str(lifecycle), *extra,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)

                invariant = ("--invariant-digest", digest("one invariant"))
                if reason == "multiple_independent_invariants":
                    record_event(
                        "parent_review", *invariant,
                        "--invariant-digest", digest("second invariant"),
                        "--finding-severity", "Low",
                    )
                elif reason == "candidate_correction_budget_exhausted":
                    record_event("candidate_generation")
                    record_event("correction_rejected")
                elif reason == "parent_remediation_budget_exhausted":
                    for round_number in (1,):
                        record_event(
                            "parent_review", *invariant,
                            "--finding-severity", "Medium",
                            "--independent-review-receipt-digest", digest(f"receipt-{round_number}"),
                            mode="parent_direct",
                        )
                elif reason == "post_authoritative_design_change":
                    record_event("authoritative_validation")
                    record_event("post_authoritative_design_change", *invariant)
                else:
                    record_event(reason, *invariant)

                payload = json.loads(state.read_text(encoding="utf-8"))
                if reason == "parent_remediation_budget_exhausted":
                    self.assertEqual(payload["state"], "descope_pending")
                    self.assertEqual(payload["replan_reason_codes"], [])
                    self.assertEqual(
                        payload["descope_pending_reason_codes"],
                        ["parent_remediation_budget_exhausted"],
                    )
                    stopped_fragment = "pending a bounded descope classification"
                else:
                    self.assertEqual(payload["state"], "replan_required")
                    self.assertIn(reason, payload["replan_reason_codes"])
                    stopped_fragment = "stopped for restructuring"
                common = [
                    "--orchestration-run-id", run_id,
                    "--lifecycle-state", str(lifecycle),
                    "--plan-execution-state", str(state),
                ]
                commands = (
                    ["run", self.source_path_for_runner(), *common],
                    ["correct", self.source_path_for_runner(), "missing-manifest", "missing-brief", *common],
                    ["validate", "missing-manifest", "--suite", "focused", "--output-dir", str(self.base / "validation"), *common],
                    ["apply", "missing-manifest", *common],
                    ["finalize-apply", "missing-manifest", *common],
                )
                for command in commands:
                    denied = subprocess.run(
                        [sys.executable, str(RUNNER), *command], cwd=self.repo,
                        check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    )
                    self.assertNotEqual(denied.returncode, 0)
                    self.assertIn(stopped_fragment, denied.stderr)
                    self.assertNotIn("missing-manifest", denied.stderr)

    def test_untuned_holdout_security_drift_stops_the_runner(self) -> None:
        scenario = json.loads(HOLDOUT.read_text(encoding="utf-8"))["scenarios"][0]
        self.assertIs(scenario["used_for_tuning"], False)
        self.assertEqual(scenario["input"]["event"], "security_boundary_drift")
        event_id = scenario["id"]
        self.lifecycle.write_text(event_id + "\n", encoding="utf-8")
        recorded = self.run_cli(
            "record", str(self.state), "--run-id", "run-1",
            "--event-id", event_id, "--event-type", scenario["input"]["event"],
            "--implementation-mode", "candidate",
            "--invariant-digest", digest("one invariant"),
            "--candidate-lifecycle-digest", digest(event_id + "\n"),
            "--lifecycle-state", str(self.lifecycle),
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        payload = self.payload()
        self.assertEqual(payload["state"], scenario["expected"]["state"])
        self.assertIn(scenario["expected"]["reason_code"], payload["replan_reason_codes"])
        denied = subprocess.run(
            [
                sys.executable, str(RUNNER), "run", self.source_path_for_runner(),
                "--orchestration-run-id", "run-1", "--lifecycle-state", str(self.lifecycle),
                "--plan-execution-state", str(self.state),
            ],
            cwd=self.repo, check=False, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("stopped for restructuring", denied.stderr)

    def test_accepted_two_plan_chain_is_exact_sequential_and_helper_reads_do_not_lock_it(self) -> None:
        predecessor, _, _ = self.accepted_execution("predecessor")
        child_state, child_lifecycle, child_run = self.initialize_execution(
            "child", plan=self.child_plan, predecessor=predecessor
        )
        started = self.start_writable_attempt(
            child_state, child_lifecycle, child_run, "child-attempt",
            plan=self.child_plan, predecessor=predecessor,
        )
        self.assertEqual(started.returncode, 0, started.stderr)
        before_helper = child_state.read_bytes()
        helper_check = self.run_cli(
            "check", str(child_state), "--run-id", child_run,
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--lifecycle-state", str(child_lifecycle),
        )
        self.assertEqual(helper_check.returncode, 0, helper_check.stderr)
        self.assertEqual(child_state.read_bytes(), before_helper)
        overlapping = self.start_writable_attempt(
            child_state, child_lifecycle, child_run, "overlap",
            plan=self.child_plan, predecessor=predecessor,
        )
        self.assertNotEqual(overlapping.returncode, 0)
        self.assertIn("already open", overlapping.stderr)

        payload = json.loads(child_state.read_text(encoding="utf-8"))
        predecessor_payload = json.loads(predecessor.read_text(encoding="utf-8"))
        self.assertEqual(payload["writable_attempt_starts"], 1)
        self.assertEqual(payload["open_attempt_id"], "child-attempt")
        self.assertEqual(
            payload["predecessor_closing_event_digest"],
            predecessor_payload["accepted_closing_event_digest"],
        )

    def test_rejected_or_substituted_predecessor_cannot_admit_a_dependent_start(self) -> None:
        rejected_state, rejected_lifecycle, rejected_run = self.initialize_execution("rejected")
        self.assertEqual(
            self.start_writable_attempt(
                rejected_state, rejected_lifecycle, rejected_run, "rejected-attempt"
            ).returncode,
            0,
        )
        rejected = self.close_writable_attempt(
            rejected_state, rejected_lifecycle, rejected_run, "rejected-attempt",
            invariant=digest("one invariant"), outcome="rejected",
            reason="acceptance_unmet",
        )
        self.assertEqual(rejected.returncode, 0, rejected.stderr)
        child_state = self.base / "rejected-child.json"
        denied_init = self.run_cli(
            "init", str(child_state), "--run-id", "rejected-child",
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--plan-digest", digest(self.child_plan.read_text(encoding="utf-8")),
            "--source-head", self.head,
            "--primary-invariant-digest", digest("child invariant"),
            "--lifecycle-state", str(self.base / "rejected-child-lifecycle.json"),
            "--implementation-mode", "candidate",
            "--predecessor-state", str(rejected_state),
        )
        self.assertNotEqual(denied_init.returncode, 0)
        self.assertIn("lacks an accepted closing transition", denied_init.stderr)

        first, _, _ = self.accepted_execution("accepted-first")
        second, _, _ = self.accepted_execution("accepted-second")
        bound_state, bound_lifecycle, bound_run = self.initialize_execution(
            "bound-child", plan=self.child_plan, predecessor=first
        )
        substituted = self.start_writable_attempt(
            bound_state, bound_lifecycle, bound_run, "substituted",
            plan=self.child_plan, predecessor=second,
        )
        self.assertNotEqual(substituted.returncode, 0)
        self.assertIn("stale or mismatched", substituted.stderr)

    def test_parent_review_reason_authority_replay_and_crash_recovery_fail_closed(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("classification")
        invariant = digest("one invariant")
        self.assertEqual(
            self.start_writable_attempt(state, lifecycle, run_id, "classification-1").returncode,
            0,
        )
        unknown = self.close_writable_attempt(
            state, lifecycle, run_id, "classification-1", invariant=invariant,
            outcome="correction_requested", reason="unknown_reason",
        )
        self.assertNotEqual(unknown.returncode, 0)
        worker_authored = self.close_writable_attempt(
            state, lifecycle, run_id, "classification-1", invariant=invariant,
            outcome="correction_requested", reason="acceptance_unmet", author="worker",
        )
        self.assertNotEqual(worker_authored.returncode, 0)
        missing_evidence = self.run_cli(
            "close", str(state), "--run-id", run_id,
            "--attempt-id", "classification-1", "--outcome", "correction_requested",
            "--review-author", "parent", "--review-reason-code", "acceptance_unmet",
            "--invariant-digest", invariant, "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(missing_evidence.returncode, 0)

        closed = self.close_writable_attempt(
            state, lifecycle, run_id, "classification-1", invariant=invariant,
            outcome="correction_requested", reason="acceptance_unmet",
        )
        self.assertEqual(closed.returncode, 0, closed.stderr)
        replay = self.close_writable_attempt(
            state, lifecycle, run_id, "classification-1", invariant=invariant,
            outcome="correction_requested", reason="acceptance_unmet",
        )
        self.assertNotEqual(replay.returncode, 0)
        self.assertEqual(
            self.start_writable_attempt(
                state, lifecycle, run_id, "classification-2", kind="correction"
            ).returncode,
            0,
        )
        repeated = self.close_writable_attempt(
            state, lifecycle, run_id, "classification-2", invariant=invariant,
            outcome="correction_requested", reason="acceptance_unmet",
        )
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        payload = json.loads(state.read_text(encoding="utf-8"))
        self.assertEqual(payload["state"], "replan_required")
        self.assertEqual(
            payload["replan_reason_codes"], ["candidate_correction_budget_exhausted"]
        )
        self.assertEqual(
            payload["descope_pending_reason_codes"],
            ["implementation_finding_budget_exhausted"],
        )
        exhausted = self.start_writable_attempt(
            state, lifecycle, run_id, "classification-3", kind="correction"
        )
        self.assertNotEqual(exhausted.returncode, 0)

        crashed_state, crashed_lifecycle, crashed_run = self.initialize_execution("crashed")
        self.assertEqual(
            self.start_writable_attempt(
                crashed_state, crashed_lifecycle, crashed_run, "crashed-attempt"
            ).returncode,
            0,
        )
        recovered = self.close_writable_attempt(
            crashed_state, crashed_lifecycle, crashed_run, "crashed-attempt",
            invariant=invariant, outcome="rejected", reason="evidence_incomplete",
        )
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        self.assertEqual(
            json.loads(crashed_state.read_text(encoding="utf-8"))["state"], "rejected"
        )

    def test_changed_reasons_use_one_correction_then_budget_and_coupling_stop(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("changed-reasons")
        invariant = digest("one invariant")
        reasons = ("acceptance_unmet", "required_spec_missed")
        kinds = ("initial", "correction")
        for index, (reason, kind) in enumerate(zip(reasons, kinds), start=1):
            attempt = f"changed-{index}"
            started = self.start_writable_attempt(
                state, lifecycle, run_id, attempt, kind=kind
            )
            self.assertEqual(started.returncode, 0, started.stderr)
            closed = self.close_writable_attempt(
                state, lifecycle, run_id, attempt, invariant=invariant,
                outcome="correction_requested", reason=reason,
            )
            self.assertEqual(closed.returncode, 0, closed.stderr)
        payload = json.loads(state.read_text(encoding="utf-8"))
        self.assertEqual(payload["state"], "replan_required")
        self.assertIn("candidate_correction_budget_exhausted", payload["replan_reason_codes"])
        self.assertEqual(payload["correction_rounds"], 1)

        coupled_state, coupled_lifecycle, coupled_run = self.initialize_execution("coupled")
        self.assertEqual(
            self.start_writable_attempt(
                coupled_state, coupled_lifecycle, coupled_run, "coupled-attempt"
            ).returncode,
            0,
        )
        coupled = self.close_writable_attempt(
            coupled_state, coupled_lifecycle, coupled_run, "coupled-attempt",
            invariant=invariant, extra_invariants=(digest("second invariant"),),
            outcome="correction_requested", reason="multiple_invariants_coupled",
        )
        self.assertEqual(coupled.returncode, 0, coupled.stderr)
        self.assertEqual(
            json.loads(coupled_state.read_text(encoding="utf-8"))["state"],
            "replan_required",
        )
        self.assertEqual(
            json.loads(coupled_state.read_text(encoding="utf-8"))["replan_reason_codes"],
            ["multiple_invariants_coupled"],
        )

        rejected_state, rejected_lifecycle, rejected_run = self.initialize_execution(
            "final-correction-rejected"
        )
        for index, outcome in enumerate(
            ("correction_requested", "rejected"), start=1
        ):
            kind = "initial" if index == 1 else "correction"
            attempt = f"final-rejected-{index}"
            started = self.start_writable_attempt(
                rejected_state, rejected_lifecycle, rejected_run, attempt, kind=kind
            )
            self.assertEqual(started.returncode, 0, started.stderr)
            closed = self.close_writable_attempt(
                rejected_state, rejected_lifecycle, rejected_run, attempt,
                invariant=invariant, outcome=outcome,
                reason=("acceptance_unmet", "evidence_incomplete")[index - 1],
            )
            self.assertEqual(closed.returncode, 0, closed.stderr)
        final_payload = json.loads(rejected_state.read_text(encoding="utf-8"))
        self.assertEqual(final_payload["state"], "replan_required")
        self.assertIn("candidate_correction_budget_exhausted", final_payload["replan_reason_codes"])

    def test_runner_records_open_attempt_before_prerequisite_failure(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("runner-start")
        command = [
            sys.executable, str(RUNNER), "run", self.source_path_for_runner(),
            "--orchestration-run-id", run_id,
            "--lifecycle-state", str(lifecycle),
            "--plan-execution-state", str(state),
            "--bwrap-bin", "definitely-missing-bwrap",
        ]
        failed = subprocess.run(
            command, cwd=self.repo, check=False, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("definitely-missing-bwrap", failed.stderr)
        payload = json.loads(state.read_text(encoding="utf-8"))
        self.assertEqual(payload["writable_attempt_starts"], 1)
        self.assertTrue(payload["open_attempt_id"])
        overlapping = subprocess.run(
            command, cwd=self.repo, check=False, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertNotEqual(overlapping.returncode, 0)
        self.assertIn("already open", overlapping.stderr)
        self.assertNotIn("definitely-missing-bwrap", overlapping.stderr)

    def test_plan_head_and_genesis_drift_fail_before_writable_start(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("baseline-drift")
        self.plan.write_text(self.plan.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        plan_drift = self.start_writable_attempt(
            state, lifecycle, run_id, "plan-drift"
        )
        self.assertNotEqual(plan_drift.returncode, 0)
        self.assertIn("plan digest differs", plan_drift.stderr)
        subprocess.run(["git", "restore", self.plan.relative_to(self.repo)], cwd=self.repo, check=True)
        (self.repo / "later.txt").write_text("later\n", encoding="utf-8")
        subprocess.run(["git", "add", "later.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "advance"], cwd=self.repo, check=True)
        head_drift = self.start_writable_attempt(
            state, lifecycle, run_id, "head-drift"
        )
        self.assertNotEqual(head_drift.returncode, 0)
        self.assertIn("source HEAD differs", head_drift.stderr)

        value = json.loads(state.read_text(encoding="utf-8"))
        value["source_head"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        state.write_text(json.dumps(value), encoding="utf-8")
        tampered = self.run_cli("check", str(state), "--run-id", run_id)
        self.assertNotEqual(tampered.returncode, 0)
        self.assertIn("genesis identity digest mismatch", tampered.stderr)

    def test_predecessor_source_ancestry_and_single_successor_claim_fail_closed(self) -> None:
        predecessor, _, _ = self.accepted_execution("chain-root")
        first_state, first_lifecycle, first_run = self.initialize_execution(
            "chain-first", plan=self.child_plan, predecessor=predecessor
        )
        second_state, second_lifecycle, second_run = self.initialize_execution(
            "chain-second", plan=self.child_plan, predecessor=predecessor
        )

        commands = []
        for state, lifecycle, run_id, attempt in (
            (first_state, first_lifecycle, first_run, "first-attempt"),
            (second_state, second_lifecycle, second_run, "second-attempt"),
        ):
            commands.append([
                sys.executable, str(STATE_SCRIPT), "start", str(state),
                "--run-id", run_id,
                "--plan", self.child_plan.relative_to(self.repo).as_posix(),
                "--attempt-id", attempt, "--attempt-kind", "initial",
                "--predecessor-state", str(predecessor),
                "--lifecycle-state", str(lifecycle),
            ])
        processes = [
            subprocess.Popen(
                command, cwd=self.repo, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            for command in commands
        ]
        results = [(*process.communicate(timeout=10), process.returncode) for process in processes]
        self.assertEqual(sorted(result[2] for result in results), [0, 1])
        self.assertTrue(any("already claimed" in result[1] for result in results if result[2]))
        predecessor_payload = json.loads(predecessor.read_text(encoding="utf-8"))
        self.assertTrue(predecessor_payload["successor_claim_digest"])
        self.assertEqual(
            sum(
                1 for event in predecessor_payload["events"]
                if event["event_type"] == "successor_claimed"
            ),
            1,
        )

        duplicate_predecessor, _, _ = self.accepted_execution("duplicate-root")
        duplicate_run = "same-successor-run"
        duplicate_states = (
            (self.base / "duplicate-a.json", self.base / "duplicate-a-lifecycle.json"),
            (self.base / "duplicate-b.json", self.base / "duplicate-b-lifecycle.json"),
        )
        duplicate_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        for state_path, lifecycle_path in duplicate_states:
            initialized = self.run_cli(
                "init", str(state_path), "--run-id", duplicate_run,
                "--plan", self.child_plan.relative_to(self.repo).as_posix(),
                "--plan-digest", digest(self.child_plan.read_text(encoding="utf-8")),
                "--source-head", duplicate_head,
                "--primary-invariant-digest", digest("child invariant"),
                "--lifecycle-state", str(lifecycle_path),
                "--implementation-mode", "candidate",
                "--predecessor-state", str(duplicate_predecessor),
            )
            self.assertEqual(initialized.returncode, 0, initialized.stderr)
        first_duplicate = self.start_writable_attempt(
            duplicate_states[0][0], duplicate_states[0][1], duplicate_run,
            "duplicate-attempt-a", plan=self.child_plan, predecessor=duplicate_predecessor,
        )
        self.assertEqual(first_duplicate.returncode, 0, first_duplicate.stderr)
        second_duplicate = self.start_writable_attempt(
            duplicate_states[1][0], duplicate_states[1][1], duplicate_run,
            "duplicate-attempt-b", plan=self.child_plan, predecessor=duplicate_predecessor,
        )
        self.assertNotEqual(second_duplicate.returncode, 0)
        self.assertIn("already claimed", second_duplicate.stderr)

        tree = subprocess.check_output(
            ["git", "rev-parse", "HEAD^{tree}"], cwd=self.repo, text=True
        ).strip()
        unrelated = subprocess.run(
            ["git", "commit-tree", tree, "-m", "unrelated root"],
            cwd=self.repo, check=True, text=True, stdout=subprocess.PIPE,
        ).stdout.strip()
        subprocess.run(["git", "switch", "-q", "--detach", unrelated], cwd=self.repo, check=True)
        denied_state = self.base / "unrelated-child.json"
        denied = self.run_cli(
            "init", str(denied_state), "--run-id", "unrelated-child",
            "--plan", self.child_plan.relative_to(self.repo).as_posix(),
            "--plan-digest", digest(self.child_plan.read_text(encoding="utf-8")),
            "--source-head", unrelated,
            "--primary-invariant-digest", digest("child invariant"),
            "--lifecycle-state", str(self.base / "unrelated-lifecycle.json"),
            "--implementation-mode", "candidate",
            "--predecessor-state", str(predecessor),
        )
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("not based on the accepted predecessor source", denied.stderr)

    def test_attempt_binding_and_post_start_recheck_reject_closed_attempt(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("attempt-binding")
        attempt = "bound-attempt"
        self.assertEqual(
            self.start_writable_attempt(state, lifecycle, run_id, attempt).returncode,
            0,
        )
        mismatched_lifecycle = {
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": "different-attempt",
            "current_manifest_digest": "1" * 64,
            "current_patch_digest": "2" * 64,
            "correction_round": 0,
            "candidate_generations": 1,
            "phase": "applied",
            "focused_required": False,
            "focused_validation_count": 0,
            "authoritative_validation_count": 1,
            "parent_review_rejections": 0,
        }
        lifecycle_content = json.dumps(mismatched_lifecycle, sort_keys=True, indent=2) + "\n"
        lifecycle.write_text(lifecycle_content, encoding="utf-8")
        mismatch = self.close_writable_attempt(
            state, lifecycle, run_id, attempt,
            invariant=digest("one invariant"), outcome="rejected",
            reason="integration_contract_mismatch", candidate="sha256:" + "1" * 64,
            lifecycle_digest=digest(lifecycle_content),
        )
        self.assertNotEqual(mismatch.returncode, 0)
        self.assertIn("attempt identity mismatch", mismatch.stderr)

        lifecycle.unlink()
        closed = self.close_writable_attempt(
            state, lifecycle, run_id, attempt,
            invariant=digest("one invariant"), outcome="correction_requested",
            reason="evidence_incomplete",
        )
        self.assertEqual(closed.returncode, 0, closed.stderr)
        post_close = self.run_cli(
            "check", str(state), "--run-id", run_id,
            "--plan", self.plan.relative_to(self.repo).as_posix(),
            "--lifecycle-state", str(lifecycle),
            "--open-attempt-id", attempt,
        )
        self.assertNotEqual(post_close.returncode, 0)
        self.assertIn("no longer the exact open writable attempt", post_close.stderr)

    def test_accepted_close_rejects_a_multi_commit_cumulative_patch(self) -> None:
        state, lifecycle, run_id = self.initialize_execution("multi-commit")
        attempt = "multi-commit-attempt"
        self.assertEqual(
            self.start_writable_attempt(state, lifecycle, run_id, attempt).returncode,
            0,
        )
        baseline = json.loads(state.read_text(encoding="utf-8"))["source_head"]
        (self.repo / "temporary-extra.txt").write_text("temporary\n", encoding="utf-8")
        subprocess.run(["git", "add", "temporary-extra.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "temporary intermediate"], cwd=self.repo, check=True)
        (self.repo / "temporary-extra.txt").unlink()
        (self.repo / "allowed.txt").write_text("accepted candidate\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "candidate after revert"], cwd=self.repo, check=True)
        accepted_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        patch = subprocess.check_output(
            ["git", "diff", "--binary", "--full-index", baseline, accepted_head, "--"],
            cwd=self.repo,
        )
        patch_digest = hashlib.sha256(patch).hexdigest()
        state_payload = json.loads(state.read_text(encoding="utf-8"))
        manifest = {
            "schema_version": 2,
            "orchestration_run_id": run_id,
            "plan_execution_attempt_id": attempt,
            "plan_path": state_payload["plan_path"],
            "plan_digest": state_payload["plan_digest"].removeprefix("sha256:"),
            "source_head": baseline,
            "patch_digest": patch_digest,
        }
        manifest_content = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
        manifest_path = self.base / "multi-commit-manifest.json"
        manifest_path.write_text(manifest_content, encoding="utf-8")
        candidate = digest(manifest_content)
        lifecycle_digest = self.write_applied_lifecycle(
            lifecycle, run_id, attempt, candidate, patch_digest
        )
        denied = self.run_cli(
            "close", str(state), "--run-id", run_id,
            "--attempt-id", attempt, "--outcome", "accepted",
            "--review-author", "parent",
            "--review-evidence-digest", digest("multi-commit-review"),
            "--invariant-digest", digest("one invariant"),
            "--candidate-digest", candidate,
            "--candidate-manifest", str(manifest_path),
            "--candidate-lifecycle-digest", lifecycle_digest,
            "--accepted-source-head", accepted_head,
            "--lifecycle-state", str(lifecycle),
        )
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("exactly one non-merge commit", denied.stderr)

    def test_runner_consumes_exact_predecessor_proof_before_prerequisites(self) -> None:
        subprocess.run(
            ["git", "remote", "add", "origin", "https://example.invalid/test/repo.git"],
            cwd=self.repo, check=True,
        )
        predecessor, _, _ = self.accepted_execution("runner-predecessor")
        child_state, child_lifecycle, child_run = self.initialize_execution(
            "runner-child", plan=self.child_plan, predecessor=predecessor
        )
        result = subprocess.run(
            [
                sys.executable, str(RUNNER), "run",
                self.child_plan.relative_to(self.repo).as_posix(),
                "--orchestration-run-id", child_run,
                "--lifecycle-state", str(child_lifecycle),
                "--plan-execution-state", str(child_state),
                "--predecessor-plan-execution-state", str(predecessor),
                "--bwrap-bin", "definitely-missing-bwrap",
            ],
            cwd=self.repo, check=False, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("definitely-missing-bwrap", result.stderr)
        child_payload = json.loads(child_state.read_text(encoding="utf-8"))
        self.assertTrue(child_payload["open_attempt_id"])
        predecessor_payload = json.loads(predecessor.read_text(encoding="utf-8"))
        self.assertTrue(predecessor_payload["successor_claim_digest"])

    def test_runner_rejects_checkpoint_controls_without_predecessor_state(self) -> None:
        subprocess.run(
            ["git", "remote", "add", "origin", "https://example.invalid/test/repo.git"],
            cwd=self.repo, check=True,
        )
        state, lifecycle, run_id = self.initialize_execution(
            "runner-checkpoint-controls", plan=self.child_plan
        )
        result = subprocess.run(
            [
                sys.executable, str(RUNNER), "run",
                self.child_plan.relative_to(self.repo).as_posix(),
                "--orchestration-run-id", run_id,
                "--lifecycle-state", str(lifecycle),
                "--plan-execution-state", str(state),
                "--predecessor-session-checkpoint", str(self.base / "checkpoint.json"),
                "--root-session-manifest", str(
                    self.resource_manifest("runner-current", session="runner-current")
                ),
                "--bwrap-bin", "definitely-missing-bwrap",
            ],
            cwd=self.repo, check=False, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "require --predecessor-plan-execution-state",
            result.stderr,
        )

    def test_atomic_ledger_replace_fsyncs_file_and_parent_directory(self) -> None:
        target = self.base / "durable-state.json"
        observed_modes: list[int] = []
        original_fsync = STATE_MODULE.os.fsync

        def tracked_fsync(descriptor: int) -> None:
            observed_modes.append(os.fstat(descriptor).st_mode)
            original_fsync(descriptor)

        with mock.patch.object(STATE_MODULE.os, "fsync", side_effect=tracked_fsync):
            STATE_MODULE.atomic_write(target, {"durable": True})
        self.assertTrue(any(stat.S_ISREG(mode) for mode in observed_modes))
        self.assertTrue(any(stat.S_ISDIR(mode) for mode in observed_modes))

    def test_review_sequencing_fixtures_keep_tuned_and_holdout_boundaries(self) -> None:
        fixture = json.loads(SEQUENCING_SCENARIOS.read_text(encoding="utf-8"))
        holdout = json.loads(SEQUENCING_HOLDOUT.read_text(encoding="utf-8"))
        self.assertIs(fixture["used_for_tuning"], True)
        self.assertEqual(len(fixture["requirements"]), 4)
        scenario_ids = {scenario["id"] for scenario in fixture["scenarios"]}
        self.assertEqual(len(scenario_ids), 15)
        self.assertIn("negative-global-lock-or-shared-write", scenario_ids)
        self.assertIs(holdout["used_for_tuning"], False)
        self.assertEqual(
            holdout["scenarios"][0]["expected"], "dependent_start_rejected"
        )

    def source_path_for_runner(self) -> str:
        return self.plan.relative_to(self.repo).as_posix()


class ParallelPlanGroupTest(unittest.TestCase):
    """Group description admission and parent-owned parallel execution authority."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary.name)
        self.repo = self.base / "repo"
        (self.repo / "docs/plan/active").mkdir(parents=True)
        (self.repo / "docs/plan/execution-groups").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.repo, check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.invalid"], cwd=self.repo, check=True
        )
        subprocess.run(
            ["git", "remote", "add", "origin", "https://example.invalid/owner/repo.git"],
            cwd=self.repo,
            check=True,
        )
        self.alpha = self.write_plan("284", "alpha", ["src/alpha.py"])
        self.beta = self.write_plan("285", "beta", ["src/beta.py"])
        self.solo = self.write_plan("290", "solo", ["src/solo.py"])
        self.alpha_path = "docs/plan/active/284-alpha.md"
        self.beta_path = "docs/plan/active/285-beta.md"
        self.solo_path = "docs/plan/active/290-solo.md"
        self.description = self.repo / "docs/plan/execution-groups/alpha-beta.json"
        self.write_description(self.group_document())
        self.commit()
        self.state = self.base / "group-state.json"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    # -- fixture helpers ------------------------------------------------

    def write_plan(
        self,
        plan_id: str,
        slug: str,
        write_scope: list[str],
        *,
        extra: str = "",
    ) -> Path:
        body = (
            f"# Plan {plan_id}\n\n"
            "status: in_progress\n"
            "plan_purpose: implementation\n"
            f"primary_invariant: invariant {plan_id}\n"
            "write_scope:\n"
            + "".join(f"  - {entry}\n" for entry in write_scope)
            + extra
            + "context_files:\n  - AGENTS.md\n"
            "\n## Tasks\n\n- [ ] implement\n"
        )
        path = self.repo / f"docs/plan/active/{plan_id}-{slug}.md"
        path.write_text(body, encoding="utf-8")
        return path

    def write_description(self, document: dict) -> None:
        self.description.write_text(
            json.dumps(document, indent=2) + "\n", encoding="utf-8"
        )

    def scope_digest(self, entries: list[str]) -> str:
        canonical = json.dumps(
            [entry.rstrip("/") for entry in entries],
            sort_keys=True,
            separators=(",", ":"),
        )
        return digest(canonical)

    def group_document(self) -> dict:
        return {
            "schema_version": 1,
            "group_id": "alpha-beta",
            "target_ref": "refs/heads/main",
            "declared_independence": "disjoint product modules with no shared interface",
            "members": [
                {
                    "plan_id": "284",
                    "plan_path": self.alpha_path,
                    "plan_digest": digest(self.alpha.read_bytes()),
                    "write_scope_digest": self.scope_digest(["src/alpha.py"]),
                },
                {
                    "plan_id": "285",
                    "plan_path": self.beta_path,
                    "plan_digest": digest(self.beta.read_bytes()),
                    "write_scope_digest": self.scope_digest(["src/beta.py"]),
                },
            ],
        }

    def commit(self, message: str = "fixture") -> str:
        subprocess.run(["git", "add", "-A"], cwd=self.repo, check=True)
        subprocess.run(
            ["git", "commit", "-q", "--allow-empty", "-m", message], cwd=self.repo, check=True
        )
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()

    def run_group(self, *arguments: str, check: bool = False) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(GROUP_SCRIPT), *arguments],
            cwd=self.repo,
            check=check,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def initialize_group(self) -> str:
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        completed = self.run_group(
            "group-init",
            str(self.state),
            "--group-description",
            "docs/plan/execution-groups/alpha-beta.json",
            "--target-ref",
            "refs/heads/main",
            "--start-commit",
            head,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return head

    def issue_permit(self, member: str, permit_id: str, workspace: str) -> Path:
        output = self.base / f"{permit_id}.json"
        completed = self.run_group(
            "permit-issue",
            str(self.state),
            "--member",
            member,
            "--permit-id",
            permit_id,
            "--workspace-digest",
            digest(workspace),
            "--output",
            str(output),
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return output

    def payload(self) -> dict:
        return json.loads(self.state.read_text(encoding="utf-8"))

    # -- committed group description admission --------------------------

    def test_valid_group_description_is_admitted(self) -> None:
        completed = self.run_group("validate-descriptions")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("alpha-beta.json", completed.stdout)

    def test_group_description_rejects_unsound_membership(self) -> None:
        overlapping = self.write_plan("285", "beta", ["src/alpha.py/inner.py"])
        document = self.group_document()
        document["members"][1]["plan_digest"] = digest(overlapping.read_bytes())
        document["members"][1]["write_scope_digest"] = self.scope_digest(
            ["src/alpha.py/inner.py"]
        )
        self.write_description(document)
        self.commit("overlap")
        completed = self.run_group("validate-descriptions")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("overlapping write scope", completed.stderr)

    def test_group_description_rejects_validation_authority_scope(self) -> None:
        self.write_plan("285", "beta", ["scripts/plan-execution-state.py"])
        document = self.group_document()
        document["members"][1]["plan_digest"] = digest(
            (self.repo / self.beta_path).read_bytes()
        )
        document["members"][1]["write_scope_digest"] = self.scope_digest(
            ["scripts/plan-execution-state.py"]
        )
        self.write_description(document)
        self.commit("authority")
        completed = self.run_group("validate-descriptions")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("validation or specification authority", completed.stderr)

    def test_group_description_rejects_grouped_adapter_scope(self) -> None:
        for adapter in (
            "scripts/run-parallel-plans.py",
            ".project-agent-workflow/scripts/run-parallel-plans.py",
        ):
            with self.subTest(adapter=adapter):
                self.write_plan("285", "beta", [adapter])
                document = self.group_document()
                document["members"][1]["plan_digest"] = digest(
                    (self.repo / self.beta_path).read_bytes()
                )
                document["members"][1]["write_scope_digest"] = self.scope_digest([adapter])
                self.write_description(document)
                self.commit("adapter authority")
                completed = self.run_group("validate-descriptions")
                self.assertEqual(completed.returncode, 1)
                self.assertIn("validation or specification authority", completed.stderr)

    def test_group_target_ref_stays_pinned_to_the_committed_description(self) -> None:
        self.initialize_group()
        document = json.loads(self.state.read_text(encoding="utf-8"))
        document["target_ref"] = "refs/heads/attacker"
        self.state.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        completed = self.run_group(
            "check-enrollment",
            "--plan",
            self.alpha_path,
            "--operation",
            "completion",
            "--group-state",
            str(self.state),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("target ref changed after admission", completed.stderr)

    def test_group_description_rejects_member_to_member_dependency(self) -> None:
        self.write_plan(
            "284",
            "alpha",
            ["src/alpha.py"],
            extra=f"predecessor_plans:\n  - {self.beta_path}\n",
        )
        document = self.group_document()
        document["members"][0]["plan_digest"] = digest(self.alpha.read_bytes())
        self.write_description(document)
        self.commit("dependency")
        completed = self.run_group("validate-descriptions")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("member-to-member predecessor edge", completed.stderr)

    def test_group_description_rejects_duplicate_and_short_membership(self) -> None:
        duplicated = self.group_document()
        duplicated["members"][1] = dict(duplicated["members"][0])
        self.write_description(duplicated)
        self.commit("duplicate")
        completed = self.run_group("validate-descriptions")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("duplicate member", completed.stderr)

        single = self.group_document()
        single["members"] = single["members"][:1]
        self.write_description(single)
        self.commit("single")
        completed = self.run_group("validate-descriptions")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("exactly 2 independent members", completed.stderr)

    def test_group_description_cannot_contain_its_own_commit_or_digest(self) -> None:
        embedded = self.group_document()
        embedded["target_ref"] = "0" * 40
        self.write_description(embedded)
        self.commit("embedded commit")
        completed = self.run_group("validate-descriptions")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("exact local branch ref", completed.stderr)

        self_referential = self.group_document()
        self_referential["description_digest"] = digest("self")
        self.write_description(self_referential)
        self.commit("self digest")
        completed = self.run_group("validate-descriptions")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("unexpected keys", completed.stderr)

    def test_group_description_rejects_stale_member_digests(self) -> None:
        document = self.group_document()
        self.write_plan("284", "alpha", ["src/alpha.py", "src/alpha-extra.py"])
        self.write_description(document)
        self.commit("stale")
        completed = self.run_group("validate-descriptions")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("plan digest does not match live bytes", completed.stderr)

    def test_uncommitted_group_description_is_refused(self) -> None:
        pending = self.group_document()
        pending["group_id"] = "pending-group"
        (self.repo / "docs/plan/execution-groups/pending.json").write_text(
            json.dumps(pending, indent=2) + "\n", encoding="utf-8"
        )
        completed = self.run_group("validate-descriptions")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("committed", completed.stderr)

    def test_invalid_description_fails_every_enrollment_gate_closed(self) -> None:
        broken = self.group_document()
        broken["declared_independence"] = "   "
        self.write_description(broken)
        self.commit("blank independence")
        completed = self.run_group(
            "check-enrollment", "--plan", self.solo_path, "--operation", "run"
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("declared_independence", completed.stderr)

    # -- parent-owned runtime authority ---------------------------------

    def test_group_state_is_private_and_bound_to_repository_identity(self) -> None:
        self.initialize_group()
        self.assertEqual(stat.S_IMODE(self.state.stat().st_mode), 0o600)
        payload = self.payload()
        self.assertEqual(payload["group_id"], "alpha-beta")
        self.assertEqual(payload["target_ref"], "refs/heads/main")
        self.assertEqual(sorted(payload["members"]), [self.alpha_path, self.beta_path])
        self.assertNotIn("example.invalid/owner/repo.git", json.dumps(payload))

    def test_group_state_rejects_a_foreign_clone(self) -> None:
        self.initialize_group()
        subprocess.run(
            ["git", "remote", "set-url", "origin", "https://example.invalid/other/repo.git"],
            cwd=self.repo,
            check=True,
        )
        completed = self.run_group(
            "permit-issue",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a1",
            "--workspace-digest",
            digest("workspace"),
            "--output",
            str(self.base / "permit.json"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("repository", completed.stderr)

    def test_group_state_rejects_description_drift_after_admission(self) -> None:
        self.initialize_group()
        drifted = self.group_document()
        drifted["declared_independence"] = "changed rationale after admission"
        self.write_description(drifted)
        self.commit("drift")
        completed = self.run_group(
            "permit-issue",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a1",
            "--workspace-digest",
            digest("workspace"),
            "--output",
            str(self.base / "permit.json"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("changed after admission", completed.stderr)

    def test_member_permit_is_exclusive_and_not_replayable(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        completed = self.run_group(
            "permit-issue",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a2",
            "--workspace-digest",
            digest("workspace-a"),
            "--output",
            str(self.base / "second.json"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("already holds an exclusive candidate permit", completed.stderr)

        self.issue_permit(self.beta_path, "permit-b1", "workspace-b")
        self.run_group(
            "permit-release",
            str(self.state),
            "--member",
            self.beta_path,
            "--permit-id",
            "permit-b1",
            check=True,
        )
        completed = self.run_group(
            "permit-issue",
            str(self.state),
            "--member",
            self.beta_path,
            "--permit-id",
            "permit-b1",
            "--workspace-digest",
            digest("workspace-b"),
            "--output",
            str(self.base / "replay.json"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("replay", completed.stderr)

    def test_independent_members_hold_separate_permits(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        self.issue_permit(self.beta_path, "permit-b1", "workspace-b")
        payload = self.payload()
        self.assertTrue(payload["members"][self.alpha_path]["permit"]["open"])
        self.assertTrue(payload["members"][self.beta_path]["permit"]["open"])

    def test_upstream_claim_is_consumed_exactly_once(self) -> None:
        self.initialize_group()
        self.run_group(
            "claim-upstream", str(self.state), "--leaf-digest", digest("leaf"), check=True
        )
        completed = self.run_group(
            "claim-upstream", str(self.state), "--leaf-digest", digest("other-leaf")
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("upstream accepted chain leaf", completed.stderr)

    def test_publication_lease_has_one_owner_across_workspaces(self) -> None:
        self.initialize_group()
        self.run_group(
            "lease-acquire",
            str(self.state),
            "--member",
            self.alpha_path,
            "--owner",
            "parent-one",
            check=True,
        )
        completed = self.run_group(
            "lease-acquire",
            str(self.state),
            "--member",
            self.beta_path,
            "--owner",
            "parent-two",
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("publication lease", completed.stderr)
        self.run_group(
            "lease-release", str(self.state), "--owner", "parent-one", check=True
        )
        completed = self.run_group(
            "lease-acquire",
            str(self.state),
            "--member",
            self.beta_path,
            "--owner",
            "parent-two",
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_releasing_an_unheld_publication_lease_changes_nothing(self) -> None:
        self.initialize_group()
        before = self.state.read_bytes()
        for owner in ("", "parent-one"):
            completed = self.run_group(
                "lease-release", str(self.state), "--owner", owner
            )
            self.assertNotEqual(completed.returncode, 0, completed.stdout)
            self.assertEqual(before, self.state.read_bytes())

    def test_group_state_rejects_a_foreign_member(self) -> None:
        self.initialize_group()
        completed = self.run_group(
            "permit-issue",
            str(self.state),
            "--member",
            self.solo_path,
            "--permit-id",
            "permit-x",
            "--workspace-digest",
            digest("workspace"),
            "--output",
            str(self.base / "foreign.json"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn(self.solo_path, completed.stderr)

    def test_group_events_stay_bounded_and_hash_chained(self) -> None:
        self.initialize_group()
        payload = self.payload()
        self.assertLessEqual(len(payload["events"]), 64)
        self.assertTrue(payload["events"][0]["event_chain_digest"].startswith("sha256:"))
        tampered = self.payload()
        tampered["events"][0]["event_type"] = "forged"
        self.state.write_text(json.dumps(tampered), encoding="utf-8")
        completed = self.run_group("show", str(self.state))
        self.assertEqual(completed.returncode, 1)
        self.assertIn("event chain", completed.stderr)

    # -- per-member bounded budgets -------------------------------------

    def test_member_budgets_are_bounded_and_independent(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        for index in range(2):
            completed = self.run_group(
                "record-review",
                str(self.state),
                "--member",
                self.alpha_path,
                "--registry-path-digest",
                digest("registry"),
                "--registry-event-count",
                str(index + 1),
                "--registry-event-chain-digest",
                digest(f"chain-{index}"),
                "--assembly-record-digest",
                digest("assembly"),
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
        completed = self.run_group(
            "record-review",
            str(self.state),
            "--member",
            self.alpha_path,
            "--registry-path-digest",
            digest("registry"),
            "--registry-event-count",
            "3",
            "--registry-event-chain-digest",
            digest("chain-3"),
            "--assembly-record-digest",
            digest("assembly"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("exhausted its independent review budget", completed.stderr)

        completed = self.run_group(
            "record-review",
            str(self.state),
            "--member",
            self.beta_path,
            "--registry-path-digest",
            digest("registry"),
            "--registry-event-count",
            "4",
            "--registry-event-chain-digest",
            digest("chain-4"),
            "--assembly-record-digest",
            digest("assembly"),
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_parent_adjustment_has_one_exclusive_unresolved_slot(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        self.run_group(
            "adjust-reserve",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a1",
            "--incoming-candidate-digest",
            digest("candidate"),
            "--base-digest",
            digest("base"),
            check=True,
        )
        completed = self.run_group(
            "adjust-reserve",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a1",
            "--incoming-candidate-digest",
            digest("other-candidate"),
            "--base-digest",
            digest("base"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("already reserved and unresolved", completed.stderr)

        completed = self.run_group(
            "adjust-close",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a1",
            "--incoming-candidate-digest",
            digest("other-candidate"),
            "--patch-digest",
            digest("patch"),
        )
        self.assertEqual(completed.returncode, 1)

        self.run_group(
            "adjust-close",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a1",
            "--incoming-candidate-digest",
            digest("candidate"),
            "--patch-digest",
            digest("patch"),
            check=True,
        )
        completed = self.run_group(
            "adjust-reserve",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a1",
            "--incoming-candidate-digest",
            digest("third"),
            "--base-digest",
            digest("base"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("single correction slot", completed.stderr)

    def test_initial_generation_is_spent_once_per_logical_member(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        self.run_group(
            "permit-release",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a1",
            check=True,
        )
        completed = self.run_group(
            "permit-issue",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a2",
            "--workspace-digest",
            digest("workspace-a-second"),
            "--output",
            str(self.base / "second-generation.json"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("single initial generation", completed.stderr)

    # -- baseline transfer ----------------------------------------------

    def test_baseline_transfer_carries_counters_and_registry_proof(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        self.run_group(
            "record-review",
            str(self.state),
            "--member",
            self.alpha_path,
            "--registry-path-digest",
            digest("registry"),
            "--registry-event-count",
            "1",
            "--registry-event-chain-digest",
            digest("chain-1"),
            "--assembly-record-digest",
            digest("assembly"),
            check=True,
        )
        before = self.payload()["members"][self.alpha_path]
        head = self.commit("new baseline")
        completed = self.run_group(
            "transfer-baseline",
            str(self.state),
            "--member",
            self.alpha_path,
            "--prior-permit-id",
            "permit-a1",
            "--new-permit-id",
            "permit-a2",
            "--new-base-commit",
            head,
            "--workspace-digest",
            digest("workspace-a-transferred"),
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        after = self.payload()["members"][self.alpha_path]
        self.assertEqual(after["counters"], before["counters"])
        self.assertEqual(
            after["reviewer_registry_proof"], before["reviewer_registry_proof"]
        )
        self.assertEqual(after["baseline_generation"], before["baseline_generation"] + 1)
        self.assertEqual(after["permit"]["permit_id"], "permit-a2")
        self.assertNotEqual(
            after["permit"]["workspace_digest"], before["permit"]["workspace_digest"]
        )

        completed = self.run_group(
            "record-review",
            str(self.state),
            "--member",
            self.alpha_path,
            "--registry-path-digest",
            digest("registry"),
            "--registry-event-count",
            "2",
            "--registry-event-chain-digest",
            digest("chain-2"),
            "--assembly-record-digest",
            digest("assembly"),
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        completed = self.run_group(
            "record-review",
            str(self.state),
            "--member",
            self.alpha_path,
            "--registry-path-digest",
            digest("registry"),
            "--registry-event-count",
            "3",
            "--registry-event-chain-digest",
            digest("chain-3"),
            "--assembly-record-digest",
            digest("assembly"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("exhausted its independent review budget", completed.stderr)

    def test_baseline_transfer_requires_the_exact_prior_permit(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        head = self.commit("new baseline")
        completed = self.run_group(
            "transfer-baseline",
            str(self.state),
            "--member",
            self.alpha_path,
            "--prior-permit-id",
            "permit-unknown",
            "--new-permit-id",
            "permit-a2",
            "--new-base-commit",
            head,
            "--workspace-digest",
            digest("workspace"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("prior", completed.stderr)

    def test_stopped_member_is_terminal_for_transfer_and_permits(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        self.run_group(
            "member-stop",
            str(self.state),
            "--member",
            self.alpha_path,
            "--reason",
            "replan_required",
            check=True,
        )
        head = self.commit("new baseline")
        completed = self.run_group(
            "transfer-baseline",
            str(self.state),
            "--member",
            self.alpha_path,
            "--prior-permit-id",
            "permit-a1",
            "--new-permit-id",
            "permit-a2",
            "--new-base-commit",
            head,
            "--workspace-digest",
            digest("workspace"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("terminal", completed.stderr)
        completed = self.run_group(
            "record-review",
            str(self.state),
            "--member",
            self.alpha_path,
            "--registry-path-digest",
            digest("registry"),
            "--registry-event-count",
            "1",
            "--registry-event-chain-digest",
            digest("chain"),
            "--assembly-record-digest",
            digest("assembly"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("stopped", completed.stderr)

    def test_member_stop_rejects_an_unknown_reason(self) -> None:
        self.initialize_group()
        completed = self.run_group(
            "member-stop",
            str(self.state),
            "--member",
            self.alpha_path,
            "--reason",
            "looks_fine",
        )
        self.assertEqual(completed.returncode, 1)

    # -- fail-closed legacy gates ---------------------------------------

    def test_every_gated_operation_refuses_an_enrolled_member(self) -> None:
        for operation in (
            "run",
            "correct",
            "validate",
            "apply",
            "execution",
            "completion",
            "finalization",
            "archive",
        ):
            with self.subTest(operation=operation):
                completed = self.run_group(
                    "check-enrollment",
                    "--plan",
                    self.alpha_path,
                    "--operation",
                    operation,
                )
                self.assertEqual(completed.returncode, 1, completed.stdout)
                self.assertIn("enrolled in execution group", completed.stderr)

    def test_valid_permit_is_admitted_once_the_adapter_is_installed(self) -> None:
        self.initialize_group()
        permit = self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        completed = self.run_group(
            "check-enrollment",
            "--plan",
            self.alpha_path,
            "--operation",
            "run",
            "--group-permit",
            str(permit),
            "--group-state",
            str(self.state),
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("permitted", completed.stdout)

    def test_permit_without_the_live_state_record_is_refused(self) -> None:
        self.initialize_group()
        permit = self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        completed = self.run_group(
            "check-enrollment",
            "--plan",
            self.alpha_path,
            "--operation",
            "run",
            "--group-permit",
            str(permit),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("live group execution state", completed.stderr)

    def test_missing_adapter_keeps_every_enrolled_member_refused(self) -> None:
        self.initialize_group()
        permit = self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        detached = self.base / "no-adapter"
        detached.mkdir()
        shutil.copy2(GROUP_SCRIPT, detached / GROUP_SCRIPT.name)
        completed = subprocess.run(
            [
                sys.executable,
                str(detached / GROUP_SCRIPT.name),
                "check-enrollment",
                "--plan",
                self.alpha_path,
                "--operation",
                "run",
                "--group-permit",
                str(permit),
                "--group-state",
                str(self.state),
            ],
            cwd=self.repo,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("grouped execution adapter", completed.stderr)

    def test_lifecycle_operations_require_a_verified_publication(self) -> None:
        self.initialize_group()
        for operation in ("completion", "finalization", "archive"):
            with self.subTest(operation=operation):
                completed = self.run_group(
                    "check-enrollment",
                    "--plan",
                    self.alpha_path,
                    "--operation",
                    operation,
                    "--group-state",
                    str(self.state),
                )
                self.assertEqual(completed.returncode, 1)
                self.assertIn("has not published a verified result", completed.stderr)

    def test_published_member_reaches_the_lifecycle_paths(self) -> None:
        self.initialize_group()
        permit_id = "permit-a1"
        self.issue_permit(self.alpha_path, permit_id, "workspace-a")
        head = self.commit("published product change")
        lease = self.run_group(
            "lease-acquire", str(self.state), "--member", self.alpha_path, "--owner", "parent-1"
        )
        self.assertEqual(lease.returncode, 0, lease.stderr)
        recorded = self.run_group(
            "publication-record",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            permit_id,
            "--commit",
            head,
            "--assembly-digest",
            digest("assembly"),
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)
        for operation in ("completion", "finalization", "archive"):
            with self.subTest(operation=operation):
                completed = self.run_group(
                    "check-enrollment",
                    "--plan",
                    self.alpha_path,
                    "--operation",
                    operation,
                    "--group-state",
                    str(self.state),
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
        incomplete = self.run_group("group-complete", str(self.state))
        self.assertEqual(incomplete.returncode, 1)
        self.assertIn(self.beta_path, incomplete.stderr)

    def publish_alpha(self) -> str:
        """Publish member alpha's result and return the published commit."""

        permit_id = "permit-a1"
        self.issue_permit(self.alpha_path, permit_id, "workspace-a")
        head = self.commit("published product change")
        self.run_group(
            "lease-acquire",
            str(self.state),
            "--member",
            self.alpha_path,
            "--owner",
            "parent-1",
            check=True,
        )
        self.run_group(
            "publication-record",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            permit_id,
            "--commit",
            head,
            "--assembly-digest",
            digest("assembly"),
            check=True,
        )
        return head

    def test_published_member_may_take_its_own_lifecycle_edits(self) -> None:
        self.initialize_group()
        self.publish_alpha()
        self.alpha.write_text(
            self.alpha.read_text(encoding="utf-8").replace(
                "status: in_progress", "status: ready_to_archive"
            )
            + "\n## Validation Notes\n\n1. Published.\n",
            encoding="utf-8",
        )
        self.commit("published member completion")
        completed = self.run_group(
            "check-enrollment",
            "--plan",
            self.alpha_path,
            "--operation",
            "finalization",
            "--group-state",
            str(self.state),
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_unpublished_partner_plan_bytes_stay_pinned(self) -> None:
        self.initialize_group()
        self.publish_alpha()
        self.beta.write_text(
            self.beta.read_text(encoding="utf-8") + "\nunreviewed drift\n",
            encoding="utf-8",
        )
        self.commit("partner drift")
        completed = self.run_group(
            "check-enrollment",
            "--plan",
            self.alpha_path,
            "--operation",
            "finalization",
            "--group-state",
            str(self.state),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("does not match live bytes", completed.stderr)

    def test_archived_member_plan_does_not_block_the_remaining_member(self) -> None:
        self.initialize_group()
        self.publish_alpha()
        beta_bytes = self.beta.read_bytes()
        self.beta.unlink()
        detached = self.run_group(
            "check-enrollment",
            "--plan",
            self.alpha_path,
            "--operation",
            "finalization",
            "--group-state",
            str(self.state),
        )
        self.assertEqual(detached.returncode, 1)
        self.assertIn("tracked but missing from the working tree", detached.stderr)
        self.beta.write_bytes(beta_bytes)
        self.alpha.unlink()
        self.commit("archive the published member")
        completed = self.run_group(
            "check-enrollment",
            "--plan",
            self.beta_path,
            "--operation",
            "completion",
            "--group-state",
            str(self.state),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("has not published a verified result", completed.stderr)
        ungrouped = self.run_group(
            "check-enrollment",
            "--plan",
            self.solo_path,
            "--operation",
            "completion",
        )
        self.assertEqual(ungrouped.returncode, 0, ungrouped.stderr)
        self.assertEqual(ungrouped.stdout.strip(), "ungrouped")

    def test_publication_requires_the_lease_and_the_exact_open_permit(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        head = self.commit("product change")
        without_lease = self.run_group(
            "publication-record",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a1",
            "--commit",
            head,
            "--assembly-digest",
            digest("assembly"),
        )
        self.assertEqual(without_lease.returncode, 1)
        self.assertIn("publication lease", without_lease.stderr)
        self.run_group(
            "lease-acquire", str(self.state), "--member", self.alpha_path, "--owner", "parent-1",
            check=True,
        )
        wrong_permit = self.run_group(
            "publication-record",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a9",
            "--commit",
            head,
            "--assembly-digest",
            digest("assembly"),
        )
        self.assertEqual(wrong_permit.returncode, 1)
        self.assertIn("exact open member permit", wrong_permit.stderr)

    def test_one_member_keeps_a_single_baseline_transfer(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        first = self.commit("first target move")
        transferred = self.run_group(
            "transfer-baseline",
            str(self.state),
            "--member",
            self.alpha_path,
            "--prior-permit-id",
            "permit-a1",
            "--new-permit-id",
            "permit-a2",
            "--new-base-commit",
            first,
            "--workspace-digest",
            digest("workspace-a2"),
        )
        self.assertEqual(transferred.returncode, 0, transferred.stderr)
        second = self.commit("second target move")
        again = self.run_group(
            "transfer-baseline",
            str(self.state),
            "--member",
            self.alpha_path,
            "--prior-permit-id",
            "permit-a2",
            "--new-permit-id",
            "permit-a3",
            "--new-base-commit",
            second,
            "--workspace-digest",
            digest("workspace-a3"),
        )
        self.assertEqual(again.returncode, 1)
        self.assertIn("single baseline transfer", again.stderr)

    def test_forged_permit_is_refused_before_the_adapter_check(self) -> None:
        self.initialize_group()
        permit = self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        forged = json.loads(permit.read_text(encoding="utf-8"))
        forged["group_description_digest"] = digest("forged")
        forged_path = self.base / "forged.json"
        forged_path.write_text(json.dumps(forged), encoding="utf-8")
        completed = self.run_group(
            "check-enrollment",
            "--plan",
            self.alpha_path,
            "--operation",
            "run",
            "--group-permit",
            str(forged_path),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("different committed bytes", completed.stderr)

    def test_ungrouped_plan_keeps_existing_behavior(self) -> None:
        completed = self.run_group(
            "check-enrollment", "--plan", self.solo_path, "--operation", "completion"
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("ungrouped", completed.stdout)

    def test_repository_without_group_directory_is_ungrouped(self) -> None:
        shutil.rmtree(self.repo / "docs/plan/execution-groups")
        self.commit("remove groups")
        completed = self.run_group(
            "check-enrollment", "--plan", self.alpha_path, "--operation", "run"
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("ungrouped", completed.stdout)

    def test_legacy_ledger_entrypoints_refuse_an_enrolled_member(self) -> None:
        state = self.base / "execution.json"
        completed = subprocess.run(
            [
                sys.executable,
                str(STATE_SCRIPT),
                "init",
                str(state),
                "--run-id",
                "run-1",
                "--plan",
                self.alpha_path,
                "--plan-digest",
                digest(self.alpha.read_text(encoding="utf-8")),
                "--source-head",
                subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
                ).strip(),
                "--primary-invariant-digest",
                digest("invariant 284"),
                "--lifecycle-state",
                str(self.base / "lifecycle.json"),
                "--implementation-mode",
                "candidate",
            ],
            cwd=self.repo,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn("enrolled in execution group", completed.stderr)
        self.assertFalse(state.exists())

    def test_legacy_ledger_gate_check_refuses_an_enrolled_member(self) -> None:
        """The gate must refuse on enrolment, not merely on a missing ledger."""

        ledger = self.base / "execution.json"
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        opened = subprocess.run(
            [
                sys.executable,
                str(STATE_SCRIPT),
                "init",
                str(ledger),
                "--run-id",
                "run-1",
                "--plan",
                self.solo_path,
                "--plan-digest",
                digest(self.solo.read_text(encoding="utf-8")),
                "--source-head",
                head,
                "--primary-invariant-digest",
                digest("invariant 290"),
                "--lifecycle-state",
                str(self.base / "lifecycle.json"),
                "--implementation-mode",
                "candidate",
            ],
            cwd=self.repo,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(opened.returncode, 0, opened.stderr)

        enrolling = self.group_document()
        enrolling["group_id"] = "solo-group"
        enrolling["members"][1] = {
            "plan_id": "290",
            "plan_path": self.solo_path,
            "plan_digest": digest(self.solo.read_bytes()),
            "write_scope_digest": self.scope_digest(["src/solo.py"]),
        }
        (self.repo / "docs/plan/execution-groups/solo-group.json").write_text(
            json.dumps(enrolling, indent=2) + "\n", encoding="utf-8"
        )
        (self.repo / "docs/plan/execution-groups/alpha-beta.json").unlink()
        self.commit("enroll the previously ungrouped plan")

        completed = subprocess.run(
            [
                sys.executable,
                str(STATE_SCRIPT),
                "check",
                str(ledger),
                "--run-id",
                "run-1",
                "--plan",
                self.solo_path,
                "--operation",
                "execution",
            ],
            cwd=self.repo,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn("enrolled in execution group", completed.stderr)

    # -- regressions from independent review ----------------------------

    def test_uncommitted_worktree_deletion_does_not_unenroll_a_member(self) -> None:
        """A tracked description removed only in the worktree must fail closed."""

        self.description.unlink()
        completed = self.run_group(
            "check-enrollment", "--plan", self.alpha_path, "--operation", "completion"
        )
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn("tracked but missing from the working tree", completed.stderr)

    def test_staged_removal_does_not_unenroll_a_member(self) -> None:
        """A committed description keeps enrolling until its removal is committed."""

        subprocess.run(
            ["git", "rm", "-q", "docs/plan/execution-groups/alpha-beta.json"],
            cwd=self.repo,
            check=True,
        )
        completed = self.run_group(
            "check-enrollment", "--plan", self.alpha_path, "--operation", "completion"
        )
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn("tracked but missing from the working tree", completed.stderr)

        self.commit("commit the group removal")
        completed = self.run_group(
            "check-enrollment", "--plan", self.alpha_path, "--operation", "completion"
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("ungrouped", completed.stdout)

    def test_truncated_description_fails_closed(self) -> None:
        self.description.write_text("", encoding="utf-8")
        completed = self.run_group(
            "check-enrollment", "--plan", self.alpha_path, "--operation", "run"
        )
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn("differs from its committed bytes", completed.stderr)

    def test_stray_files_do_not_block_ungrouped_plan_lifecycle(self) -> None:
        """A scratch file beside a description must not brick serial execution."""

        directory = self.repo / "docs/plan/execution-groups"
        for stray in (".alpha-beta.json.swp", ".DS_Store", "notes.md", "alpha-beta.json.bak"):
            with self.subTest(stray=stray):
                scratch = directory / stray
                scratch.write_text("scratch\n", encoding="utf-8")
                try:
                    completed = self.run_group(
                        "check-enrollment",
                        "--plan",
                        self.solo_path,
                        "--operation",
                        "completion",
                    )
                    self.assertEqual(completed.returncode, 0, completed.stderr)
                    self.assertIn("ungrouped", completed.stdout)
                    enrolled = self.run_group(
                        "check-enrollment",
                        "--plan",
                        self.alpha_path,
                        "--operation",
                        "completion",
                    )
                    self.assertEqual(enrolled.returncode, 1, enrolled.stdout)
                    self.assertIn("enrolled in execution group", enrolled.stderr)
                finally:
                    scratch.unlink()

    def test_worktree_rename_does_not_unenroll_a_member(self) -> None:
        self.description.rename(self.description.with_suffix(".json.bak"))
        completed = self.run_group(
            "check-enrollment", "--plan", self.alpha_path, "--operation", "run"
        )
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn("tracked but missing from the working tree", completed.stderr)

    def test_baseline_transfer_cannot_replenish_generation_budget(self) -> None:
        """Transfers must advance a real baseline, not mint fresh permits."""

        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()

        def transfer(prior: str, new: str, commit: str) -> subprocess.CompletedProcess[str]:
            return self.run_group(
                "transfer-baseline",
                str(self.state),
                "--member",
                self.alpha_path,
                "--prior-permit-id",
                prior,
                "--new-permit-id",
                new,
                "--new-base-commit",
                commit,
                "--workspace-digest",
                digest(new),
            )

        completed = transfer("permit-a1", "permit-a2", head)
        self.assertEqual(completed.returncode, 1)
        self.assertIn("advance the recorded member baseline", completed.stderr)

        completed = transfer("permit-a1", "permit-a2", "b" * 40)
        self.assertEqual(completed.returncode, 1)
        self.assertIn("does not name a commit", completed.stderr)

        unrelated = subprocess.check_output(
            ["git", "commit-tree", f"{head}^{{tree}}", "-m", "unrelated"],
            cwd=self.repo,
            text=True,
        ).strip()
        completed = transfer("permit-a1", "permit-a2", unrelated)
        self.assertEqual(completed.returncode, 1)
        self.assertIn("descendant of the recorded member baseline", completed.stderr)

        advanced = self.commit("advance the baseline")
        completed = transfer("permit-a1", "permit-a2", advanced)
        self.assertEqual(completed.returncode, 0, completed.stderr)

        self.run_group(
            "permit-release",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a2",
            check=True,
        )
        further = self.commit("advance again")
        completed = transfer("permit-a2", "permit-a3", further)
        self.assertEqual(completed.returncode, 1)
        self.assertIn("exact open prior member permit", completed.stderr)

    def test_terminal_stop_stays_recordable_after_event_pressure(self) -> None:
        self.initialize_group()
        for index in range(64):
            acquired = self.run_group(
                "lease-acquire",
                str(self.state),
                "--member",
                self.alpha_path,
                "--owner",
                f"parent-{index}",
            )
            released = self.run_group(
                "lease-release", str(self.state), "--owner", f"parent-{index}"
            )
            if acquired.returncode != 0 or released.returncode != 0:
                break
        completed = self.run_group(
            "member-stop",
            str(self.state),
            "--member",
            self.alpha_path,
            "--reason",
            "owner_stop",
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            self.payload()["members"][self.alpha_path]["state"], "stopped"
        )

    def test_publication_lease_rejects_an_idempotent_reacquire(self) -> None:
        self.initialize_group()
        self.run_group(
            "lease-acquire",
            str(self.state),
            "--member",
            self.alpha_path,
            "--owner",
            "parent-one",
            check=True,
        )
        completed = self.run_group(
            "lease-acquire",
            str(self.state),
            "--member",
            self.alpha_path,
            "--owner",
            "parent-one",
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("already holds the publication lease", completed.stderr)

    def test_group_state_must_live_outside_the_repository(self) -> None:
        outside = self.base / "outside"
        outside.mkdir()
        traversal = outside / ".." / "repo" / "state.json"
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        completed = self.run_group(
            "group-init",
            str(traversal),
            "--group-description",
            "docs/plan/execution-groups/alpha-beta.json",
            "--target-ref",
            "refs/heads/main",
            "--start-commit",
            head,
        )
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn("must be outside the repository", completed.stderr)
        self.assertFalse((self.repo / "state.json").exists())

    def test_non_canonical_write_scope_spellings_are_refused(self) -> None:
        for spelling in ("./src/alpha.py", "src//alpha.py", "src/./alpha.py", "/src/alpha.py"):
            with self.subTest(spelling=spelling):
                self.write_plan("284", "alpha", [spelling])
                document = self.group_document()
                document["members"][0]["plan_digest"] = digest(self.alpha.read_bytes())
                document["members"][0]["write_scope_digest"] = self.scope_digest([spelling])
                self.write_description(document)
                self.commit(f"scope {spelling}")
                completed = self.run_group("validate-descriptions")
                self.assertEqual(completed.returncode, 1, completed.stdout)
                self.assertIn("write scope entries must", completed.stderr)

    def test_reviews_must_advance_one_canonical_reviewer_registry(self) -> None:
        self.initialize_group()
        self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        self.run_group(
            "record-review",
            str(self.state),
            "--member",
            self.alpha_path,
            "--registry-path-digest",
            digest("registry"),
            "--registry-event-count",
            "2",
            "--registry-event-chain-digest",
            digest("chain-2"),
            "--assembly-record-digest",
            digest("assembly"),
            check=True,
        )
        completed = self.run_group(
            "record-review",
            str(self.state),
            "--member",
            self.alpha_path,
            "--registry-path-digest",
            digest("other-registry"),
            "--registry-event-count",
            "3",
            "--registry-event-chain-digest",
            digest("chain-3"),
            "--assembly-record-digest",
            digest("assembly"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("one canonical reviewer registry", completed.stderr)

        completed = self.run_group(
            "record-review",
            str(self.state),
            "--member",
            self.alpha_path,
            "--registry-path-digest",
            digest("registry"),
            "--registry-event-count",
            "2",
            "--registry-event-chain-digest",
            digest("chain-9"),
            "--assembly-record-digest",
            digest("assembly"),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("event count must advance", completed.stderr)

    def test_released_permit_is_refused_against_the_runtime_record(self) -> None:
        self.initialize_group()
        permit = self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        self.run_group(
            "permit-release",
            str(self.state),
            "--member",
            self.alpha_path,
            "--permit-id",
            "permit-a1",
            check=True,
        )
        completed = self.run_group(
            "check-enrollment",
            "--plan",
            self.alpha_path,
            "--operation",
            "run",
            "--group-permit",
            str(permit),
            "--group-state",
            str(self.state),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("not the current open permit", completed.stderr)

    def test_stopped_member_permit_is_refused_against_the_runtime_record(self) -> None:
        self.initialize_group()
        permit = self.issue_permit(self.alpha_path, "permit-a1", "workspace-a")
        self.run_group(
            "member-stop",
            str(self.state),
            "--member",
            self.alpha_path,
            "--reason",
            "owner_stop",
            check=True,
        )
        completed = self.run_group(
            "check-enrollment",
            "--plan",
            self.alpha_path,
            "--operation",
            "run",
            "--group-permit",
            str(permit),
            "--group-state",
            str(self.state),
        )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("stopped", completed.stderr)

    def test_root_and_generated_group_authority_stay_identical(self) -> None:
        generated = ROOT / "template/.project-agent-workflow/scripts/parallel-plan-state.py"
        self.assertTrue(generated.exists())
        self.assertEqual(GROUP_SCRIPT.read_bytes(), generated.read_bytes())
        self.assertTrue(os.access(generated, os.X_OK))

    def enable_session_group(self) -> None:
        document = self.group_document()
        document["schema_version"] = 2
        for member in document["members"]:
            member["implementation_mode"] = "parent_direct"
        self.write_description(document)
        head = self.commit("session group")
        location = self.run_group(
            "session-state-path", "--group-description",
            "docs/plan/execution-groups/alpha-beta.json", check=True,
        )
        self.state = Path(location.stdout.strip())
        self.addCleanup(self.state.unlink, missing_ok=True)
        self.addCleanup(self.state.with_name(self.state.name + ".lock").unlink, missing_ok=True)
        self.run_group(
            "group-init", str(self.state), "--group-description",
            "docs/plan/execution-groups/alpha-beta.json", "--target-ref",
            "refs/heads/main", "--start-commit", head,
            "--integration-session-id", "integration-session",
            "--integration-session-pid", str(os.getpid()), check=True,
        )
        self.managed = self.base / "managed"
        self.managed.mkdir(mode=0o700)
        spec = importlib.util.spec_from_file_location("session_group_fixture", GROUP_SCRIPT)
        group = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(group)
        manager = group.worktree_manager()
        identity = manager.repository_identity(self.repo)
        for plan in (self.alpha_path, self.beta_path):
            paths = manager.metadata_paths(
                identity, {"kind": "plan", "identity": {"path": plan}},
            )
            for key in ("record", "journal", "lock", "publication"):
                self.addCleanup(paths[key].unlink, missing_ok=True)

    def session_process(self, identity: str) -> subprocess.Popen:
        process = subprocess.Popen(
            [
                sys.executable, "-u", "-c",
                "import json,os,subprocess,sys\n"
                "for line in sys.stdin:\n"
                " request=json.loads(line)\n"
                " command=[sys.executable,request.get('script',sys.argv[1]),*request['arguments']]\n"
                " if request.get('owner',True):\n"
                "  command+=['--session-id',sys.argv[2],'--session-pid',str(os.getpid())]\n"
                " result=subprocess.run(command,cwd=request['cwd'],text=True,"
                "stdout=subprocess.PIPE,stderr=subprocess.PIPE)\n"
                " print(json.dumps({'returncode':result.returncode,"
                "'stdout':result.stdout,'stderr':result.stderr}),flush=True)\n",
                str(ROOT / "scripts/manage-plan-worktrees.py"), identity,
            ],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )

        def finish() -> None:
            process.communicate(timeout=10)

        self.addCleanup(finish)
        return process

    def session_request(
        self, process: subprocess.Popen, plan: str, operation: str = "prepare",
        *, extra: tuple[str, ...] = (), owner: bool = True,
    ) -> dict:
        arguments = [
            operation, plan, "--allowed-root", str(self.managed), *extra,
        ]
        if operation == "resume":
            arguments.extend(["--owner-id", "parent"])
        process.stdin.write(json.dumps({
            "arguments": arguments, "cwd": str(self.repo), "owner": owner,
        }) + "\n")
        process.stdin.flush()
        result = json.loads(process.stdout.readline())
        if result["returncode"] == 0 and operation in {"prepare", "resume"}:
            record = Path(json.loads(result["stdout"])["record"])
            self.addCleanup(record.unlink, missing_ok=True)
        return result

    def test_separate_sessions_bind_distinct_worktrees_and_refuse_duplicate_start(self) -> None:
        self.enable_session_group()
        first = self.session_process("session-alpha")
        second = self.session_process("session-beta")
        alpha = self.session_request(first, self.alpha_path)
        beta = self.session_request(second, self.beta_path)
        self.assertEqual(alpha["returncode"], 0, alpha)
        self.assertEqual(beta["returncode"], 0, beta)
        a, b = json.loads(alpha["stdout"]), json.loads(beta["stdout"])
        self.assertNotEqual(a["worktree"], b["worktree"])
        self.assertTrue(a["execution_enabled"])
        self.assertFalse(b["publication_enabled"])
        before = self.state.read_bytes()
        duplicate = self.session_request(first, self.alpha_path)
        self.assertNotEqual(duplicate["returncode"], 0, duplicate)
        self.assertIn("already started", duplicate["stderr"])
        self.assertEqual(before, self.state.read_bytes())
        publication = self.session_request(
            first, self.alpha_path, "publish", owner=False,
        )
        self.assertNotEqual(publication["returncode"], 0, publication)
        self.assertIn("publication is closed", publication["stderr"])

    def test_session_resume_refuses_live_process_even_with_same_owner_string(self) -> None:
        self.enable_session_group()
        first = self.session_process("session-alpha")
        second = self.session_process("session-alpha")
        initial = self.session_request(first, self.alpha_path)
        self.assertEqual(initial["returncode"], 0, initial)
        before = self.state.read_bytes()
        rejected = self.session_request(second, self.alpha_path, "resume")
        self.assertNotEqual(rejected["returncode"], 0, rejected)
        self.assertIn("still live", rejected["stderr"])
        self.assertEqual(before, self.state.read_bytes())
        first.stdin.close()
        first.stdin = None
        first.wait(timeout=10)
        resumed = self.session_request(second, self.alpha_path, "resume")
        self.assertEqual(resumed["returncode"], 0, resumed)
        old, new = json.loads(initial["stdout"]), json.loads(resumed["stdout"])
        self.assertEqual(old["worktree"], new["worktree"])
        self.assertEqual(new["session_generation"], 1)

    def test_session_identity_cannot_own_both_members_or_integration(self) -> None:
        self.enable_session_group()
        first = self.session_process("shared-session")
        second = self.session_process("shared-session")
        integrator = self.session_process("integration-session")
        self.assertEqual(self.session_request(first, self.alpha_path)["returncode"], 0)
        for process in (first, second, integrator):
            with self.subTest(pid=process.pid):
                before = self.state.read_bytes()
                rejected = self.session_request(process, self.beta_path)
                self.assertNotEqual(rejected["returncode"], 0, rejected)
                self.assertEqual(before, self.state.read_bytes())

    def test_integration_process_cannot_register_or_resume_under_a_different_session(self) -> None:
        self.enable_session_group()
        before = self.state.read_bytes()
        for operation in ("prepare", "resume"):
            rejected = subprocess.run([
                sys.executable, str(ROOT / "scripts/manage-plan-worktrees.py"),
                operation, self.alpha_path, "--allowed-root", str(self.managed),
                "--owner-id", "parent", "--session-id", "different-session",
                "--session-pid", str(os.getpid()),
            ], cwd=self.repo, text=True, capture_output=True)
            self.assertNotEqual(rejected.returncode, 0, rejected.stdout)
            self.assertIn("sessions and processes must be distinct", rejected.stderr)
            self.assertEqual(before, self.state.read_bytes())
            self.assertEqual(list(self.managed.iterdir()), [])

    def test_integration_process_binding_is_checked_against_admission_history(self) -> None:
        self.enable_session_group()
        state = self.payload()
        state["integration_process_identity"]["start_ticks"] += 1
        self.state.write_text(json.dumps(state))
        worker = self.session_process("session-alpha")
        rejected = self.session_request(worker, self.alpha_path)
        self.assertNotEqual(rejected["returncode"], 0, rejected)
        self.assertIn("integration owner differs", rejected["stderr"])
        self.assertEqual(list(self.managed.iterdir()), [])

    def test_session_resume_preserves_checkout_after_wrong_path_or_symlink(self) -> None:
        self.enable_session_group()
        first = self.session_process("session-alpha")
        second = self.session_process("new-session")
        initial = self.session_request(first, self.alpha_path)
        self.assertEqual(initial["returncode"], 0, initial)
        first.stdin.close()
        first.stdin = None
        first.wait(timeout=10)
        link = self.base / "alias"
        link.symlink_to(self.managed, target_is_directory=True)
        before = self.state.read_bytes()
        rejected = self.session_request(
            second, self.alpha_path, "resume", extra=("--allowed-root", str(link)),
        )
        self.assertNotEqual(rejected["returncode"], 0, rejected)
        self.assertEqual(before, self.state.read_bytes())
        self.assertTrue(Path(json.loads(initial["stdout"])["worktree"]).is_dir())

    def test_same_member_concurrent_session_starts_have_one_owner(self) -> None:
        self.enable_session_group()
        workers = [self.session_process(f"session-{index}") for index in range(2)]
        for worker in workers:
            worker.stdin.write(json.dumps({
                "arguments": ["prepare", self.alpha_path, "--allowed-root", str(self.managed)],
                "cwd": str(self.repo),
            }) + "\n")
            worker.stdin.flush()
        results = [json.loads(worker.stdout.readline()) for worker in workers]
        self.assertEqual(sorted(result["returncode"] for result in results), [0, 1], results)
        self.assertEqual(self.payload()["members"][self.alpha_path]["session_binding"]["generation"], 0)
        self.assertEqual(len(list(self.managed.iterdir())), 1)

    def test_partial_session_preparation_recovers_only_exact_owner(self) -> None:
        self.enable_session_group()
        worker = self.session_process("session-alpha")
        crash = self.base / "interrupt-session-binding.py"
        crash.write_text(
            "import importlib.util,sys\n"
            f"spec=importlib.util.spec_from_file_location('manager',{str(ROOT / 'scripts/manage-plan-worktrees.py')!r})\n"
            "manager=importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(manager)\n"
            "original=manager.guard.parallel_group_module\n"
            "def load():\n"
            " group=original()\n"
            " write=group.atomic_write\n"
            " def interrupt(path,state):\n"
            "  if state['events'][-1]['event_type']=='member_session_bound':\n"
            "   raise SystemExit(9)\n"
            "  write(path,state)\n"
            " group.atomic_write=interrupt\n"
            " return group\n"
            "manager.guard.parallel_group_module=load\n"
            "raise SystemExit(manager.main())\n",
            encoding="utf-8",
        )
        worker.stdin.write(json.dumps({
            "script": str(crash), "cwd": str(self.repo),
            "arguments": ["prepare", self.alpha_path, "--allowed-root", str(self.managed)],
        }) + "\n")
        worker.stdin.flush()
        failed = json.loads(worker.stdout.readline())
        self.assertEqual(failed["returncode"], 9, failed)
        binding = self.payload()["members"][self.alpha_path]["session_binding"]
        self.assertEqual(binding["state"], "preparing")
        self.assertTrue(Path(binding["worktree_path"]).is_dir())
        foreign = self.session_process("session-foreign")
        rejected = self.session_request(foreign, self.alpha_path)
        self.assertNotEqual(rejected["returncode"], 0)
        recovered = self.session_request(worker, self.alpha_path)
        self.assertEqual(recovered["returncode"], 0, recovered)
        self.assertEqual(json.loads(recovered["stdout"])["session_generation"], 0)

    def test_explicit_stopped_handoff_allows_new_session_without_lease_wait(self) -> None:
        self.enable_session_group()
        first = self.session_process("session-alpha")
        second = self.session_process("session-new")
        self.assertEqual(self.session_request(first, self.alpha_path)["returncode"], 0)
        first.stdin.write(json.dumps({
            "script": str(GROUP_SCRIPT), "owner": False, "cwd": str(self.repo),
            "arguments": ["session-stop", str(self.state), "--member", self.alpha_path,
                          "--session-id", "session-alpha"],
        }) + "\n")
        first.stdin.flush()
        stopped = json.loads(first.stdout.readline())
        self.assertEqual(stopped["returncode"], 0, stopped)
        resumed = self.session_request(second, self.alpha_path, "resume")
        self.assertEqual(resumed["returncode"], 0, resumed)
        self.assertEqual(json.loads(resumed["stdout"])["session_generation"], 1)

    def test_session_group_rejects_reinitialization_and_copied_private_state(self) -> None:
        self.enable_session_group()
        before = self.state.read_bytes()
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True,
        ).strip()
        for target in (self.state, self.base / "second-state.json"):
            rejected = self.run_group(
                "group-init", str(target), "--group-description",
                "docs/plan/execution-groups/alpha-beta.json", "--target-ref",
                "refs/heads/main", "--start-commit", head,
                "--integration-session-id", "another-integration-session",
                "--integration-session-pid", str(os.getpid()),
            )
            self.assertNotEqual(rejected.returncode, 0, rejected.stdout)
        self.assertEqual(before, self.state.read_bytes())
        self.assertFalse((self.base / "second-state.json").exists())

    def test_session_group_does_not_enable_candidate_permits_or_publication(self) -> None:
        self.enable_session_group()
        before = self.state.read_bytes()
        rejected = self.run_group(
            "permit-issue", str(self.state), "--member", self.alpha_path,
            "--permit-id", "worker-permit", "--workspace-digest", digest("workspace"),
            "--output", str(self.base / "permit.json"),
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual(before, self.state.read_bytes())
        for operation, message in (
            ("run", "no live member session binding"),
            ("correct", "no live member session binding"),
            ("validate", "no live member session binding"),
            ("apply", "no live member session binding"),
            ("completion", "members never publish or accept"),
            ("archive", "members never publish or accept"),
        ):
            rejected = self.run_group(
                "check-enrollment", "--plan", self.alpha_path, "--operation", operation,
                "--group-state", str(self.state),
            )
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn(message, rejected.stderr)

    def test_session_group_refuses_legacy_terminal_stop_of_either_member(self) -> None:
        self.enable_session_group()
        worker = self.session_process("session-alpha")
        self.assertEqual(self.session_request(worker, self.alpha_path)["returncode"], 0)
        before = self.state.read_bytes()
        for member in (self.alpha_path, self.beta_path):
            worker.stdin.write(json.dumps({
                "script": str(GROUP_SCRIPT), "owner": False, "cwd": str(self.repo),
                "arguments": ["member-stop", str(self.state), "--member", member,
                              "--reason", "owner_stop"],
            }) + "\n")
            worker.stdin.flush()
            rejected = json.loads(worker.stdout.readline())
            self.assertNotEqual(rejected["returncode"], 0, rejected)
            self.assertIn("legacy member-stop is closed", rejected["stderr"])
            self.assertEqual(before, self.state.read_bytes())
            self.assertEqual(self.payload()["members"][member]["state"], "active")

    def test_session_group_refuses_legacy_publication_lease_release(self) -> None:
        self.enable_session_group()
        before = self.state.read_bytes()
        self.assertEqual(self.payload()["publication_lease"]["owner"], "")
        for owner in ("", "integration-owner"):
            rejected = self.run_group(
                "lease-release", str(self.state), "--owner", owner,
            )
            self.assertNotEqual(rejected.returncode, 0, rejected.stdout)
            self.assertEqual(before, self.state.read_bytes())
        self.assertNotIn(
            "publication_lease_released",
            [event["event_type"] for event in self.payload()["events"]],
        )

    # -- parent-direct member execution ---------------------------------

    def group_request(
        self, process: subprocess.Popen, arguments: list[str], *, session_id: str | None = None,
    ) -> dict:
        """Run one group authority command from inside a live member session."""

        if session_id is not None:
            arguments = [*arguments, "--session-id", session_id]
        process.stdin.write(json.dumps({
            "script": str(GROUP_SCRIPT), "owner": False,
            "cwd": str(self.repo), "arguments": arguments,
        }) + "\n")
        process.stdin.flush()
        return json.loads(process.stdout.readline())

    def bound_member_session(self, identity: str = "session-alpha") -> subprocess.Popen:
        self.enable_session_group()
        process = self.session_process(identity)
        prepared = self.session_request(process, self.alpha_path)
        self.assertEqual(prepared["returncode"], 0, prepared)
        self.assertTrue(json.loads(prepared["stdout"])["execution_enabled"])
        return process

    def handoff_artifacts(
        self, *, record: str = "handoff-record", generation: int = 0,
        changed: list[str] | None = None, scope: list[str] | None = None,
    ) -> dict:
        """Write the private artifacts a real member readiness would produce."""

        state = self.payload()
        member = state["members"][self.alpha_path]
        binding = member["session_binding"]
        changed = changed or ["docs/plan/active/alpha.md"]
        scope = scope if scope is not None else list(changed)
        patch_path = self.base / f"{record}.patch"
        patch = b"diff --git a/docs/plan/active/alpha.md b/docs/plan/active/alpha.md\n"
        patch_path.write_bytes(patch)
        patch_path.chmod(0o600)
        document = {
            "group_id": state["group_id"],
            "group_description_digest": state["group_description_digest"],
            "plan_path": self.alpha_path,
            "plan_digest": member["plan_digest"],
            "base_commit": member["base_commit"],
            "session_digest": binding["session_digest"],
            "session_generation": generation,
            "worktree_path": binding["worktree_path"],
            "patch_path": str(patch_path),
            "patch_digest": digest(patch),
            "changed_paths": changed,
            "changed_paths_digest": canonical_digest(changed),
            "write_scope": scope,
            "acceptance": "not_accepted",
            "record_digest": "",
        }
        document["record_digest"] = canonical_digest(
            {key: value for key, value in document.items() if key != "record_digest"}
        )
        record_path = self.base / record
        record_path.write_text(json.dumps(document, sort_keys=True), encoding="utf-8")
        record_path.chmod(0o600)
        document["record_path"] = str(record_path)
        return document

    def submit_handoff(
        self, process: subprocess.Popen, *, identity: str = "session-alpha",
        record: str = "handoff-record", generation: int = 0,
        document: dict | None = None,
    ) -> dict:
        member = self.payload()["members"][self.alpha_path]
        document = document or self.handoff_artifacts(
            record=record, generation=generation
        )
        return self.group_request(process, [
            "session-handoff", str(self.state), "--member", self.alpha_path,
            "--generation", str(generation),
            "--base-commit", member["base_commit"],
            "--plan-digest", member["plan_digest"],
            "--patch-digest", document["patch_digest"],
            "--changed-paths-digest", document["changed_paths_digest"],
            "--record-digest", document["record_digest"],
            "--record", document["record_path"],
        ], session_id=identity)

    def test_member_execution_opens_only_inside_its_own_bound_live_session(self) -> None:
        self.enable_session_group()
        for operation in ("run", "correct", "validate", "apply"):
            unbound = self.run_group(
                "check-enrollment", "--plan", self.alpha_path, "--operation", operation,
                "--group-state", str(self.state),
            )
            self.assertNotEqual(unbound.returncode, 0, unbound.stdout)
            self.assertIn("no live member session binding", unbound.stderr)
        worker = self.session_process("session-alpha")
        self.assertEqual(self.session_request(worker, self.alpha_path)["returncode"], 0)
        for operation in ("run", "correct", "validate", "apply"):
            admitted = self.group_request(worker, [
                "check-enrollment", "--plan", self.alpha_path,
                "--operation", operation, "--group-state", str(self.state),
            ])
            self.assertEqual(admitted["returncode"], 0, admitted)
        # A member never reaches a lifecycle path: integration owns the
        # published and accepted result.
        for operation in ("completion", "finalization", "archive"):
            refused = self.group_request(worker, [
                "check-enrollment", "--plan", self.alpha_path,
                "--operation", operation, "--group-state", str(self.state),
            ])
            self.assertNotEqual(refused["returncode"], 0, refused)
            self.assertIn("members never publish or accept", refused["stderr"])

    def test_member_handoff_closes_writing_and_refuses_stale_or_foreign_submissions(self) -> None:
        worker = self.bound_member_session()
        member = self.payload()["members"][self.alpha_path]
        document = self.handoff_artifacts()
        for label, overrides, message in (
            ("stale-generation", {"--generation": "1"}, "stale ownership generation"),
            ("foreign-base", {"--base-commit": "0" * 40}, "superseded member baseline"),
            ("foreign-plan", {"--plan-digest": digest("other")}, "different plan bytes"),
        ):
            with self.subTest(label=label):
                arguments = {
                    "--generation": "0",
                    "--base-commit": member["base_commit"],
                    "--plan-digest": member["plan_digest"],
                    "--patch-digest": document["patch_digest"],
                    "--changed-paths-digest": document["changed_paths_digest"],
                    "--record-digest": document["record_digest"],
                    "--record": document["record_path"],
                }
                arguments.update(overrides)
                before = self.state.read_bytes()
                flat = [item for pair in arguments.items() for item in pair]
                refused = self.group_request(worker, [
                    "session-handoff", str(self.state), "--member", self.alpha_path, *flat,
                ], session_id="session-alpha")
                self.assertNotEqual(refused["returncode"], 0, refused)
                self.assertIn(message, refused["stderr"])
                self.assertEqual(before, self.state.read_bytes())
        foreign = self.submit_handoff(
            worker, identity="session-beta", document=document
        )
        self.assertNotEqual(foreign["returncode"], 0, foreign)
        self.assertIn("only the current member session", foreign["stderr"])
        accepted = self.submit_handoff(worker, document=document)
        self.assertEqual(accepted["returncode"], 0, accepted)
        report = json.loads(accepted["stdout"])
        self.assertFalse(report["member_writing_open"])
        self.assertFalse(report["publication_enabled"])
        self.assertEqual(report["acceptance"], "not_accepted")
        state = self.payload()["members"][self.alpha_path]
        self.assertEqual(state["session_binding"]["state"], "stopped")
        self.assertEqual(state["handoff"]["record_digest"], document["record_digest"])
        repeated = self.submit_handoff(worker, record="second-record")
        self.assertNotEqual(repeated["returncode"], 0, repeated)
        self.assertIn("closed its writing claim", repeated["stderr"])

    def integration_identity(self) -> list[str]:
        """This test process is the integration session the group admitted."""

        return [
            "--integration-session-id", "integration-session",
            "--integration-session-pid", str(os.getpid()),
        ]

    def test_member_reviews_once_and_reserves_the_integration_review(self) -> None:
        worker = self.bound_member_session()
        first = self.run_group(
            "record-review", str(self.state), "--member", self.alpha_path,
            "--assembly-record-digest", digest("member-candidate"),
            "--registry-path-digest", digest("registry"),
            "--registry-event-count", "1",
            "--registry-event-chain-digest", digest("chain-1"),
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(self.payload()["members"][self.alpha_path]["counters"]["reviews"], 1)
        before = self.state.read_bytes()
        second = self.run_group(
            "record-review", str(self.state), "--member", self.alpha_path,
            "--assembly-record-digest", digest("member-candidate-2"),
            "--registry-path-digest", digest("registry"),
            "--registry-event-count", "2",
            "--registry-event-chain-digest", digest("chain-2"),
        )
        self.assertNotEqual(second.returncode, 0, second.stdout)
        self.assertIn("reserved for integration", second.stderr)
        self.assertEqual(before, self.state.read_bytes())
        self.assertEqual(self.submit_handoff(worker)["returncode"], 0)
        # The post-handoff review is the one publication consumes, so it is
        # reserved for the authenticated integration session.
        unnamed = self.run_group(
            "record-review", str(self.state), "--member", self.alpha_path,
            "--assembly-record-digest", digest("integration-assembly"),
            "--registry-path-digest", digest("registry"),
            "--registry-event-count", "2",
            "--registry-event-chain-digest", digest("chain-2"),
        )
        self.assertNotEqual(unnamed.returncode, 0, unnamed.stdout)
        self.assertIn("integration session identity", unnamed.stderr)
        self.assertEqual(self.payload()["members"][self.alpha_path]["counters"]["reviews"], 1)
        integration = self.run_group(
            "record-review", str(self.state), "--member", self.alpha_path,
            "--assembly-record-digest", digest("integration-assembly"),
            "--registry-path-digest", digest("registry"),
            "--registry-event-count", "2",
            "--registry-event-chain-digest", digest("chain-2"),
            *self.integration_identity(),
        )
        self.assertEqual(integration.returncode, 0, integration.stderr)
        self.assertEqual(self.payload()["members"][self.alpha_path]["counters"]["reviews"], 2)
        exhausted = self.run_group(
            "record-review", str(self.state), "--member", self.alpha_path,
            "--assembly-record-digest", digest("integration-assembly-2"),
            "--registry-path-digest", digest("registry"),
            "--registry-event-count", "3",
            "--registry-event-chain-digest", digest("chain-3"),
            *self.integration_identity(),
        )
        self.assertNotEqual(exhausted.returncode, 0, exhausted.stdout)
        self.assertIn("exhausted its independent review budget", exhausted.stderr)

    def test_member_reviews_must_use_one_canonical_reviewer_registry(self) -> None:
        self.bound_member_session()
        first = self.run_group(
            "record-review", str(self.state), "--member", self.alpha_path,
            "--assembly-record-digest", digest("member-candidate"),
            "--registry-path-digest", digest("registry"),
            "--registry-event-count", "1",
            "--registry-event-chain-digest", digest("chain-1"),
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        before = self.state.read_bytes()
        reused = self.run_group(
            "record-review", str(self.state), "--member", self.alpha_path,
            "--assembly-record-digest", digest("member-candidate"),
            "--registry-path-digest", digest("registry"),
            "--registry-event-count", "1",
            "--registry-event-chain-digest", digest("chain-1"),
        )
        self.assertNotEqual(reused.returncode, 0, reused.stdout)
        self.assertEqual(before, self.state.read_bytes())

    def test_member_correction_and_parent_adjustment_share_one_allowance(self) -> None:
        worker = self.bound_member_session()
        spent = self.group_request(worker, [
            "session-correction", str(self.state), "--member", self.alpha_path,
        ], session_id="session-alpha")
        self.assertEqual(spent["returncode"], 0, spent)
        self.assertEqual(
            self.payload()["members"][self.alpha_path]["counters"]["corrections"], 1
        )
        before = self.state.read_bytes()
        repeated = self.group_request(worker, [
            "session-correction", str(self.state), "--member", self.alpha_path,
        ], session_id="session-alpha")
        self.assertNotEqual(repeated["returncode"], 0, repeated)
        self.assertIn("share one allowance", repeated["stderr"])
        self.assertEqual(before, self.state.read_bytes())
        document = self.handoff_artifacts()
        self.assertEqual(
            self.submit_handoff(worker, document=document)["returncode"], 0
        )
        before = self.state.read_bytes()
        adjustment = self.run_group(
            "adjust-reserve", str(self.state), "--member", self.alpha_path,
            "--permit-id", document["record_digest"],
            "--incoming-candidate-digest", digest("incoming"),
            "--base-digest", digest("base"),
        )
        self.assertNotEqual(adjustment.returncode, 0, adjustment.stdout)
        self.assertIn("already spent its single correction slot", adjustment.stderr)
        self.assertEqual(before, self.state.read_bytes())

    def test_member_budgets_and_ledger_claim_survive_a_session_restart(self) -> None:
        first = self.bound_member_session()
        spent = self.group_request(first, [
            "session-correction", str(self.state), "--member", self.alpha_path,
        ], session_id="session-alpha")
        self.assertEqual(spent["returncode"], 0, spent)
        claimed = self.group_request(first, [
            "session-ledger-claim", str(self.state), "--member", self.alpha_path,
            "--run-id", "plan-284-run-001",
            "--execution-state", str(self.base / "execution.json"),
            "--lifecycle-state", str(self.base / "lifecycle.json"),
        ], session_id="session-alpha")
        self.assertEqual(claimed["returncode"], 0, claimed)
        first.stdin.close()
        first.stdin = None
        first.wait(timeout=10)
        second = self.session_process("session-alpha")
        resumed = self.session_request(second, self.alpha_path, "resume")
        self.assertEqual(resumed["returncode"], 0, resumed)
        self.assertEqual(json.loads(resumed["stdout"])["session_generation"], 1)
        member = self.payload()["members"][self.alpha_path]
        self.assertEqual(member["counters"]["corrections"], 1)
        self.assertEqual(member["ledger_binding"]["run_id"], "plan-284-run-001")
        self.assertEqual(member["ledger_binding"]["generation"], 0)
        before = self.state.read_bytes()
        replenished = self.group_request(second, [
            "session-correction", str(self.state), "--member", self.alpha_path,
        ], session_id="session-alpha")
        self.assertNotEqual(replenished["returncode"], 0, replenished)
        self.assertEqual(before, self.state.read_bytes())

    def test_member_ledger_claim_is_one_use_across_run_names_and_destinations(self) -> None:
        worker = self.bound_member_session()
        claimed = self.group_request(worker, [
            "session-ledger-claim", str(self.state), "--member", self.alpha_path,
            "--run-id", "plan-284-run-001",
            "--execution-state", str(self.base / "execution.json"),
            "--lifecycle-state", str(self.base / "lifecycle.json"),
        ], session_id="session-alpha")
        self.assertEqual(claimed["returncode"], 0, claimed)
        before = self.state.read_bytes()
        duplicate = self.group_request(worker, [
            "session-ledger-claim", str(self.state), "--member", self.alpha_path,
            "--run-id", "plan-284-run-002",
            "--execution-state", str(self.base / "second-execution.json"),
            "--lifecycle-state", str(self.base / "second-lifecycle.json"),
        ], session_id="session-alpha")
        self.assertNotEqual(duplicate["returncode"], 0, duplicate)
        self.assertIn("a second initialization is refused", duplicate["stderr"])
        self.assertEqual(before, self.state.read_bytes())

    def test_a_claimed_ledger_and_a_submitted_handoff_stay_readable(self) -> None:
        worker = self.bound_member_session()
        claimed = self.group_request(worker, [
            "session-ledger-claim", str(self.state), "--member", self.alpha_path,
            "--run-id", "plan-284-run-001",
            "--execution-state", str(self.base / "execution.json"),
            "--lifecycle-state", str(self.base / "lifecycle.json"),
        ], session_id="session-alpha")
        self.assertEqual(claimed["returncode"], 0, claimed)
        self.assertEqual(self.submit_handoff(worker)["returncode"], 0)
        member = self.payload()["members"][self.alpha_path]
        self.assertIsNotNone(member["ledger_binding"])
        self.assertIsNotNone(member["handoff"])
        shown = self.run_group("show", str(self.state))
        self.assertEqual(shown.returncode, 0, shown.stderr)

    def test_handoff_digests_must_describe_real_private_artifacts(self) -> None:
        worker = self.bound_member_session()
        member = self.payload()["members"][self.alpha_path]
        forged = self.group_request(worker, [
            "session-handoff", str(self.state), "--member", self.alpha_path,
            "--generation", "0",
            "--base-commit", member["base_commit"],
            "--plan-digest", member["plan_digest"],
            "--patch-digest", digest("patch"),
            "--changed-paths-digest", digest("changed"),
            "--record-digest", digest("handoff-record"),
            "--record", str(self.base / "absent-record"),
        ], session_id="session-alpha")
        self.assertNotEqual(forged["returncode"], 0, forged)
        document = self.handoff_artifacts()
        altered = self.group_request(worker, [
            "session-handoff", str(self.state), "--member", self.alpha_path,
            "--generation", "0",
            "--base-commit", member["base_commit"],
            "--plan-digest", member["plan_digest"],
            "--patch-digest", digest("another patch"),
            "--changed-paths-digest", document["changed_paths_digest"],
            "--record-digest", document["record_digest"],
            "--record", document["record_path"],
        ], session_id="session-alpha")
        self.assertNotEqual(altered["returncode"], 0, altered)
        self.assertIn("different patch digest", altered["stderr"])
        Path(document["patch_path"]).unlink()
        missing = self.submit_handoff(worker, document=document)
        self.assertNotEqual(missing["returncode"], 0, missing)
        self.assertIsNone(self.payload()["members"][self.alpha_path]["handoff"])

    def test_a_handoff_record_cannot_leave_the_declared_member_write_scope(self) -> None:
        worker = self.bound_member_session()
        document = self.handoff_artifacts(
            changed=["scripts/lint-project-workflow.sh"], scope=["docs/plan/active/alpha.md"]
        )
        refused = self.submit_handoff(worker, document=document)
        self.assertNotEqual(refused["returncode"], 0, refused)
        self.assertIn("outside its declared write scope", refused["stderr"])
        self.assertIsNone(self.payload()["members"][self.alpha_path]["handoff"])



class ParentDirectPreparationTest(unittest.TestCase):
    """One composed fresh-start operation must refuse more than it creates."""

    PLAN_BODY = (
        "status: in_progress\n"
        "task_types:\n  - template_workflow\n"
        "review_class: B\n"
        "human_design_required: no\n"
        "human_approval_status: not_required\n"
        "primary_invariant: one parent-direct invariant\n"
        "write_scope:\n  - allowed.txt\n"
        "context_files:\n  - AGENTS.md\n"
        "required_specs:\n  - AGENTS.md\n"
        "validation:\n  - true\n"
        "acceptance:\n  - Test acceptance.\n"
        "checked_summary_ja: fixture\n"
    )

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary.name)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.repo, check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.invalid"], cwd=self.repo, check=True
        )
        self.plan = self.repo / "docs/plan/active/001-test.md"
        self.plan.parent.mkdir(parents=True)
        self.plan.write_text(self.PLAN_BODY, encoding="utf-8")
        (self.repo / "AGENTS.md").write_text("test policy\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "plan"], cwd=self.repo, check=True)
        self.head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        self.external = self.base / "external"
        self.external.mkdir()
        self.state = self.external / "execution.json"
        self.lifecycle = self.external / "candidate-lifecycle.json"
        self.registry = self.external / "reviewer-registry.jsonl"
        self.continuation = self.external / "epoch-registry.jsonl"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def arguments(self, **overrides: str) -> list[str]:
        values = {
            "state": str(self.state),
            "--run-id": "run-1",
            "--plan": "docs/plan/active/001-test.md",
            "--source-head": self.head,
            "--lifecycle-state": str(self.lifecycle),
            "--reviewer-registry": str(self.registry),
            "--continuation-registry": str(self.continuation),
        }
        values.update(overrides)
        command = ["prepare-parent-direct", values.pop("state")]
        for flag, value in values.items():
            command.extend([flag, value])
        return command

    def run_cli(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(STATE_SCRIPT), *arguments], cwd=self.repo, check=False,
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

    def namespace(self, **overrides: str) -> SimpleNamespace:
        values = {
            "state": str(self.state),
            "run_id": "run-1",
            "plan": "docs/plan/active/001-test.md",
            "source_head": self.head,
            "lifecycle_state": str(self.lifecycle),
            "reviewer_registry": str(self.registry),
            "continuation_registry": str(self.continuation),
        }
        values.update(overrides)
        return SimpleNamespace(**values)

    def prepare_in_process(self, **overrides: str) -> None:
        previous = Path.cwd()
        os.chdir(self.repo)
        try:
            STATE_MODULE.prepare_parent_direct_execution(self.namespace(**overrides))
        finally:
            os.chdir(previous)

    def assert_nothing_created(self) -> None:
        for path in (self.registry, self.continuation, self.state):
            self.assertFalse(path.exists(), f"{path} must not be created")

    def test_fresh_preparation_creates_and_verifies_every_record(self) -> None:
        result = self.run_cli(*self.arguments())
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report["ready"])
        self.assertFalse(report["grants_authority"])
        self.assertEqual(report["implementation_mode"], "parent_direct")
        self.assertEqual(report["execution_epoch"], 0)
        self.assertEqual(report["plan_path"], "docs/plan/active/001-test.md")
        self.assertEqual(report["plan_digest"], digest(self.PLAN_BODY))
        self.assertEqual(
            report["primary_invariant_digest"], digest("one parent-direct invariant")
        )
        self.assertEqual(report["source_head"], self.head)
        for path in (self.registry, self.continuation, self.state):
            self.assertTrue(path.exists())
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        state = STATE_MODULE.read_state(self.state)
        continuation = STATE_MODULE.read_continuation_registry(self.continuation)
        epochs = [
            event["execution_epoch"]
            for event in state["events"]
            if event["event_type"] == "execution_epoch_started"
        ]
        self.assertEqual(len(epochs), 1)
        self.assertEqual(
            epochs[0]["continuation_registry_identity_digest"],
            continuation["identity_digest"],
        )
        self.assertEqual(
            report["continuation_registry_identity_digest"], continuation["identity_digest"]
        )
        self.assertEqual(report["execution_genesis_digest"], state["genesis_digest"])

    def test_preparation_grants_no_execution_authority(self) -> None:
        self.assertEqual(self.run_cli(*self.arguments()).returncode, 0)
        state = STATE_MODULE.read_state(self.state)
        self.assertEqual(state["writable_attempt_starts"], 0)
        self.assertEqual(state["writable_attempt_closures"], 0)
        self.assertEqual(state["open_attempt_id"], "")
        self.assertEqual(state["candidate_generations"], 0)
        self.assertEqual(state["authoritative_validation_events"], 0)
        self.assertEqual(
            [
                event["event_type"]
                for event in state["events"]
                if event["event_type"] != "execution_epoch_started"
            ],
            [],
        )
        registry = STATE_MODULE.read_reviewer_registry(self.registry)
        self.assertEqual(registry["events"], [])
        self.assertEqual(
            STATE_MODULE.read_continuation_registry(self.continuation)["events"], []
        )

    def test_an_occupied_later_destination_fails_before_the_first_record(self) -> None:
        self.state.write_text("foreign\n", encoding="utf-8")
        result = self.run_cli(*self.arguments())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already occupied", result.stderr)
        self.assertFalse(self.registry.exists())
        self.assertFalse(self.continuation.exists())
        self.assertEqual(self.state.read_text(encoding="utf-8"), "foreign\n")

    def test_an_occupied_first_destination_is_refused(self) -> None:
        self.registry.write_text("foreign\n", encoding="utf-8")
        result = self.run_cli(*self.arguments())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already occupied", result.stderr)
        self.assertFalse(self.continuation.exists())
        self.assertFalse(self.state.exists())
        self.assertEqual(self.registry.read_text(encoding="utf-8"), "foreign\n")

    def test_shared_destination_paths_are_refused(self) -> None:
        result = self.run_cli(
            *self.arguments(**{"--continuation-registry": str(self.registry)})
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must not reuse", result.stderr)
        self.assert_nothing_created()

    def test_nested_destination_paths_are_refused(self) -> None:
        result = self.run_cli(
            *self.arguments(state=str(self.registry / "execution.json"))
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must not contain or sit inside", result.stderr)
        self.assert_nothing_created()

    def test_a_destination_inside_the_repository_is_refused(self) -> None:
        result = self.run_cli(
            *self.arguments(**{"--reviewer-registry": str(self.repo / "registry.jsonl")})
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must be outside the repository", result.stderr)
        self.assert_nothing_created()

    def test_a_symlinked_destination_ancestor_is_refused(self) -> None:
        link = self.base / "link"
        link.symlink_to(self.external, target_is_directory=True)
        result = self.run_cli(
            *self.arguments(**{"--reviewer-registry": str(link / "registry.jsonl")})
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("symlink path component", result.stderr)
        self.assert_nothing_created()

    def test_an_uncommitted_plan_change_is_refused(self) -> None:
        self.plan.write_text(self.PLAN_BODY + "extra: value\n", encoding="utf-8")
        result = self.run_cli(*self.arguments())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("uncommitted changes", result.stderr)
        self.assert_nothing_created()

    def test_a_source_head_mismatch_is_refused(self) -> None:
        result = self.run_cli(*self.arguments(**{"--source-head": "0" * 40}))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source HEAD mismatch", result.stderr)
        self.assert_nothing_created()

    def test_a_plan_outside_the_active_directory_is_refused(self) -> None:
        result = self.run_cli(*self.arguments(**{"--plan": "AGENTS.md"}))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("numbered active plan", result.stderr)
        self.assert_nothing_created()

    def test_a_candidate_mode_plan_is_refused(self) -> None:
        self.plan.write_text(
            self.PLAN_BODY + "implementation_mode: candidate\n", encoding="utf-8"
        )
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "mode"], cwd=self.repo, check=True)
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        result = self.run_cli(*self.arguments(**{"--source-head": head}))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("implementation_mode", result.stderr)
        self.assert_nothing_created()

    def test_partial_failure_retains_created_records_and_names_them(self) -> None:
        with mock.patch.object(
            STATE_MODULE, "init_state", side_effect=STATE_MODULE.StateError("injected")
        ):
            with mock.patch("builtins.print") as printed:
                with self.assertRaises(STATE_MODULE.StateError) as caught:
                    self.prepare_in_process()
        self.assertIn("retained 2 created record(s)", str(caught.exception))
        report = json.loads(printed.call_args[0][0])
        self.assertFalse(report["ready"])
        self.assertEqual(
            report["retained_records"],
            [str(self.registry.absolute()), str(self.continuation.absolute())],
        )
        self.assertIn("injected", report["failure"])
        self.assertTrue(self.registry.exists())
        self.assertTrue(self.continuation.exists())
        self.assertFalse(self.state.exists())

    def test_a_concurrent_creator_is_refused_without_overwriting(self) -> None:
        original = STATE_MODULE.initialize_reviewer_registry
        marker = "raced\n"

        def racing(arguments: Any) -> None:
            original(arguments)
            self.continuation.write_text(marker, encoding="utf-8")

        with mock.patch.object(STATE_MODULE, "initialize_reviewer_registry", racing):
            with mock.patch("builtins.print"):
                with self.assertRaises(STATE_MODULE.StateError) as caught:
                    self.prepare_in_process()
        self.assertIn("continuation registry already exists", str(caught.exception))
        self.assertEqual(self.continuation.read_text(encoding="utf-8"), marker)
        self.assertTrue(self.registry.exists())
        self.assertFalse(self.state.exists())

    def test_readiness_requires_every_named_reader(self) -> None:
        """A reader that rejects a prepared record must block readiness.

        `read_continuation_registry` also runs inside the existing ledger
        constructor, so its refusal stops earlier and retains two records
        instead of three. Both shapes must still refuse readiness.
        """

        for reader, retained in (
            ("read_state", 3),
            ("read_reviewer_registry", 3),
            ("read_continuation_registry", 2),
        ):
            with self.subTest(reader=reader):
                self.tearDown()
                self.setUp()
                with mock.patch.object(
                    STATE_MODULE, reader, side_effect=STATE_MODULE.StateError("reader")
                ):
                    with mock.patch("builtins.print") as printed:
                        with self.assertRaises(STATE_MODULE.StateError):
                            self.prepare_in_process()
                report = json.loads(printed.call_args[0][0])
                self.assertFalse(report["ready"])
                self.assertEqual(len(report["retained_records"]), retained)
                self.assertEqual(self.state.exists(), retained == 3)
                for path in report["retained_records"]:
                    self.assertTrue(Path(path).exists())

    def test_a_mismatched_prepared_record_refuses_readiness(self) -> None:
        real = STATE_MODULE.read_state

        def altered(path: Path) -> dict[str, Any]:
            state = real(path)
            state["source_head"] = "0" * 40
            return state

        with mock.patch.object(STATE_MODULE, "read_state", altered):
            with mock.patch("builtins.print") as printed:
                with self.assertRaises(STATE_MODULE.StateError) as caught:
                    self.prepare_in_process()
        self.assertIn("unexpected source_head", str(caught.exception))
        report = json.loads(printed.call_args[0][0])
        self.assertFalse(report["ready"])

    def test_an_invalid_run_id_is_refused_before_any_check(self) -> None:
        result = self.run_cli(*self.arguments(**{"--run-id": "bad id"}))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("run id is invalid", result.stderr)
        self.assert_nothing_created()

    def test_a_traversing_destination_is_refused(self) -> None:
        escaping = self.external / ".." / "repo" / "inside.jsonl"
        result = self.run_cli(
            *self.arguments(**{"--reviewer-registry": str(escaping)})
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("relative traversal component", result.stderr)
        self.assertFalse((self.repo / "inside.jsonl").exists())
        self.assert_nothing_created()

    def test_a_traversing_alias_of_another_destination_is_refused(self) -> None:
        alias = self.external / "unused" / ".." / "execution.json"
        result = self.run_cli(*self.arguments(**{"--lifecycle-state": str(alias)}))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("relative traversal component", result.stderr)
        self.assert_nothing_created()

    def test_a_traversing_plan_path_is_refused(self) -> None:
        result = self.run_cli(
            *self.arguments(**{"--plan": "docs/plan/active/../active/001-test.md"})
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("relative traversal component", result.stderr)
        self.assert_nothing_created()

    def test_an_unrecognised_implementation_mode_is_refused(self) -> None:
        self.plan.write_text(
            self.PLAN_BODY + "implementation_mode: worker\n", encoding="utf-8"
        )
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "mode"], cwd=self.repo, check=True)
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True
        ).strip()
        result = self.run_cli(*self.arguments(**{"--source-head": head}))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("implementation_mode", result.stderr)
        self.assert_nothing_created()

    def test_a_foreign_state_file_created_after_the_check_is_not_replaced(self) -> None:
        real = STATE_MODULE.atomic_write

        def intercepted(path: Path, value: dict[str, Any], **keywords: Any) -> None:
            if path == self.state and not self.state.exists():
                self.state.write_text("foreign\n", encoding="utf-8")
            real(path, value, **keywords)

        with mock.patch.object(STATE_MODULE, "atomic_write", intercepted):
            with mock.patch("builtins.print"):
                with self.assertRaises(STATE_MODULE.StateError):
                    self.prepare_in_process()
        self.assertEqual(self.state.read_text(encoding="utf-8"), "foreign\n")

    def test_a_failed_first_publication_leaves_no_unusable_record(self) -> None:
        """A retry must not be blocked by a placeholder from a failed attempt."""

        real = os.link

        def failing(source: str, target: str, **keywords: Any) -> None:
            if target == self.state.name:
                raise OSError("injected publication failure")
            real(source, target, **keywords)

        with mock.patch("os.link", failing):
            with mock.patch("builtins.print"):
                with self.assertRaises(STATE_MODULE.StateError):
                    self.prepare_in_process()
        self.assertFalse(self.state.exists())
        self.assertEqual(list(self.state.parent.glob(f".{self.state.name}.*.tmp")), [])
        self.registry.unlink()
        self.continuation.unlink()
        self.assertEqual(self.run_cli(*self.arguments()).returncode, 0)
        self.assertTrue(self.state.exists())

    def test_an_occupied_lifecycle_destination_blocks_readiness(self) -> None:
        real = STATE_MODULE.init_state

        def occupying(arguments: Any) -> None:
            real(arguments)
            self.lifecycle.write_text("foreign\n", encoding="utf-8")

        with mock.patch.object(STATE_MODULE, "init_state", occupying):
            with mock.patch("builtins.print") as printed:
                with self.assertRaises(STATE_MODULE.StateError) as caught:
                    self.prepare_in_process()
        self.assertIn("lifecycle state destination became occupied", str(caught.exception))
        self.assertFalse(json.loads(printed.call_args[0][0])["ready"])

    def test_a_record_published_before_a_late_failure_is_still_reported(self) -> None:
        real = STATE_MODULE.initialize_continuation_registry

        def failing_after_publication(arguments: Any) -> None:
            real(arguments)
            raise OSError("injected metadata failure")

        with mock.patch.object(
            STATE_MODULE, "initialize_continuation_registry", failing_after_publication
        ):
            with mock.patch("builtins.print") as printed:
                with self.assertRaises(STATE_MODULE.StateError):
                    self.prepare_in_process()
        report = json.loads(printed.call_args[0][0])
        self.assertEqual(report["created_records"], [str(self.registry.absolute())])
        self.assertEqual(
            report["retained_records"],
            [str(self.registry.absolute()), str(self.continuation.absolute())],
        )
        self.assertTrue(self.continuation.exists())

    def test_the_composed_result_matches_the_three_call_sequence(self) -> None:
        """The composed operation must grant no authority the three calls lack."""

        self.assertEqual(self.run_cli(*self.arguments()).returncode, 0)
        composed = json.loads(self.state.read_text(encoding="utf-8"))
        separate_state = self.external / "separate-execution.json"
        separate_registry = self.external / "separate-reviewers.jsonl"
        separate_continuation = self.external / "separate-epochs.jsonl"

        def cli(*arguments: str) -> None:
            result = subprocess.run(
                [sys.executable, str(STATE_SCRIPT), *arguments], cwd=self.repo,
                check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

        cli("registry-init", "--output", str(separate_registry))
        cli("continuation-registry-init", "--output", str(separate_continuation))
        cli(
            "init", str(separate_state), "--run-id", "run-1",
            "--plan", "docs/plan/active/001-test.md",
            "--plan-digest", digest(self.PLAN_BODY),
            "--source-head", self.head,
            "--primary-invariant-digest", digest("one parent-direct invariant"),
            "--lifecycle-state", str(self.lifecycle),
            "--implementation-mode", "parent_direct",
            "--require-adversarial-preflight",
            "--continuation-registry", str(separate_continuation),
        )
        separate = json.loads(separate_state.read_text(encoding="utf-8"))

        def normalize(state: dict[str, Any]) -> dict[str, Any]:
            copy = json.loads(json.dumps(state))
            for event in copy["events"]:
                epoch = event.get("execution_epoch")
                if epoch:
                    epoch["continuation_registry_identity_digest"] = ""
                event["event_digest"] = ""
                event["monotonic_ns"] = 0
            copy["event_chain_digest"] = ""
            return copy

        self.assertEqual(normalize(composed), normalize(separate))

    def test_repeated_preparation_is_refused(self) -> None:
        self.assertEqual(self.run_cli(*self.arguments()).returncode, 0)
        first = self.state.read_bytes()
        result = self.run_cli(*self.arguments())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already occupied", result.stderr)
        self.assertEqual(self.state.read_bytes(), first)


class DispatchManifestConsumerTest(unittest.TestCase):
    def test_unchanged_execution_state_loads_current_and_legacy_dispatch_verifier(self) -> None:
        worker = STATE_MODULE.load_sandboxed_worker_module()
        self.assertEqual(worker.SCHEMA_VERSION, 3)
        self.assertEqual(worker.LEGACY_MANIFEST_SCHEMA_VERSION, 2)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "manifest.json"
            legacy = {"schema_version": 2}
            worker.verify_dispatch_records(legacy, path, {})
            current = {"schema_version": 3, "worker_result": {"kind": "custom"},
                       "worker_attempt_id": "initial-0-custom-test"}
            with self.assertRaisesRegex(worker.RunnerError, "coverage"):
                worker.verify_dispatch_records(current, path, {})


class DelegatedCloudReviewTest(unittest.TestCase):
    """Synthetic public captures test consistency, never real service provenance."""

    def setUp(self) -> None:
        self.f = PlanExecutionStateTest()
        self.f.setUp()
        self.addCleanup(self.f.tearDown)
        subprocess.run(
            [
                "git",
                "config",
                "remote.origin.url",
                "https://example.invalid/cloud/fixture.git",
            ],
            cwd=self.f.repo,
            check=True,
        )
        self.f.plan.write_text(
            self.f.plan.read_text() + "focused_validation:\n  - true\n"
        )
        subprocess.run(["git", "add", "."], cwd=self.f.repo, check=True)
        subprocess.run(
            ["git", "commit", "-qm", "cloud fixture plan"], cwd=self.f.repo, check=True
        )
        self.head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.f.repo, text=True
        ).strip()
        self.state = self.f.base / "cloud-state.json"
        self.lifecycle = self.f.base / "cloud-lifecycle.json"
        with chdir(self.f.repo):
            repository_digest = STATE_MODULE.cloud_repository_digest()
        self.owner = {
            "schema_version": 1,
            "record_type": "parent_owner_review_selection",
            "review_mode": "delegated_cloud",
            "trust_boundary": "parent_acquisition",
            "owner_quotation": "Use the bounded separate cloud review mode for this fixture.",
            "approval_source": "synthetic owner fixture",
            "repository_digest": repository_digest,
            "plan_digest": digest(self.f.plan.read_bytes()),
            "primary_invariant_digest": digest("one invariant"),
            "source_head": self.head,
            "scope_digest": canonical_digest(["allowed.txt"]),
            "specification_digests": [digest((self.f.repo / "AGENTS.md").read_bytes())],
            "parent_task_id": "implementation-task",
            "connector": "synthetic-cloud",
            "create_tool": "public-create",
            "read_tool": "public-read",
            "requested_model": "Sol",
            "requested_effort": "high",
            "budget": {
                "task_creations": 3,
                "formal_reviews": 2,
                "deadline_unix_s": int(time.time()) + 1800,
                "monetary_hardcap_required": False,
            },
        }
        self.owner_path = self.file("owner.json", self.owner)
        self.init_cloud()

    def file(self, name: str, value: object) -> Path:
        path = self.f.base / name
        path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")
        path.chmod(0o600)
        return path

    def cli(
        self, *arguments: str, check: bool = True
    ) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, str(STATE_SCRIPT), *map(str, arguments)],
            cwd=self.f.repo,
            capture_output=True,
            text=True,
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def init_cloud(
        self, *, path: Path | None = None, owner: Path | None = None, check: bool = True
    ) -> subprocess.CompletedProcess[str]:
        return self.cli(
            "init",
            path or self.state,
            "--run-id",
            "cloud-run",
            "--plan",
            "docs/plan/active/001-test.md",
            "--plan-digest",
            self.owner["plan_digest"],
            "--source-head",
            self.head,
            "--primary-invariant-digest",
            digest("one invariant"),
            "--lifecycle-state",
            self.lifecycle,
            "--implementation-mode",
            "parent_direct",
            "--require-adversarial-preflight",
            "--continuation-registry",
            self.f.continuation_registry,
            "--review-mode",
            "delegated_cloud",
            "--cloud-owner-selection",
            owner or self.owner_path,
            "--reviewer-registry",
            self.f.registry,
            check=check,
        )

    def payload(self) -> dict[str, Any]:
        return json.loads(self.state.read_text())

    def reserve(self, identifier: str, purpose: str = "route", *, check: bool = True):
        result = self.cli(
            "cloud-reserve",
            self.state,
            "--run-id",
            "cloud-run",
            "--event-id",
            identifier,
            "--request-id",
            identifier,
            "--purpose",
            purpose,
            "--lifecycle-state",
            self.lifecycle,
            check=check,
        )
        if check:
            return json.loads(
                result.stdout.removeprefix(STATE_MODULE.CLOUD_REQUEST_PREFIX)
            )
        return result

    def capture(
        self, request: dict[str, Any], *, findings: list[str] | None = None
    ) -> dict[str, Any]:
        identifier = request["request_id"]
        selection = {
            "thread_id": f"review-task-{identifier}",
            "turn_id": f"turn-{identifier}",
            "result_id": f"result-{identifier}",
        }
        result = {
            "schema_version": 1,
            **{
                key: request[key]
                for key in (
                    "request_id",
                    "review_mode",
                    "owner_selection_digest",
                    "packet_digest",
                    "review_target_digest",
                    "preflight_digest",
                )
            },
            "verdict": "REVIEW-VERDICT: " + (",".join(findings or []) or "none"),
            "findings": [
                {
                    "severity": s,
                    "reason_code": "acceptance_unmet",
                    "text": "Synthetic bounded finding.",
                    "evidence_digest": digest("synthetic finding"),
                }
                for s in findings or []
            ],
        }
        text = STATE_MODULE.CLOUD_PREFIX + json.dumps(result, sort_keys=True)
        stamp = time.time_ns()
        created = {
            "structuredContent": {
                "threadId": selection["thread_id"],
                "turnId": selection["turn_id"],
                "admissionOutcome": "started",
                "attachmentMessageId": "public-attachment",
            }
        }
        body = {
            "threadId": selection["thread_id"],
            "parentThreadId": None,
            "latestTurn": {
                "id": selection["turn_id"],
                "status": "completed",
                "error": None,
            },
            "items": [
                {
                    "id": selection["result_id"],
                    "turnId": selection["turn_id"],
                    "role": "assistant",
                    "text": text,
                    "truncated": False,
                }
            ],
            "nextCursor": None,
        }

        def page(offset: int):
            return {
                "tool": self.owner["read_tool"],
                "input": {"threadId": selection["thread_id"]},
                "response_json": json.dumps(
                    {"structuredContent": body, "isError": False}
                ),
                "observed_unix_ns": stamp + offset,
            }

        return {
            "schema_version": 1,
            "record_type": "parent_cloud_capture",
            "review_mode": "delegated_cloud",
            "owner_selection_digest": request["owner_selection_digest"],
            "request": request,
            "selection": selection,
            "create": {
                "tool": self.owner["create_tool"],
                "input": {
                    "title": "Synthetic read-only review",
                    "fork_turns": "none",
                    "prompt": STATE_MODULE.CLOUD_REQUEST_PREFIX
                    + json.dumps(request, sort_keys=True, separators=(",", ":"))
                    + "\nRead-only review.\nReturn the fixed structured result.",
                },
                "response_json": json.dumps(created),
                "observed_unix_ns": stamp,
            },
            "read": [page(1)],
            "reread": [page(2)],
        }

    def accept(
        self,
        request: dict[str, Any],
        capture: dict[str, Any] | None = None,
        *,
        check: bool = True,
    ):
        path = self.file(
            request["request_id"] + "-capture.json", capture or self.capture(request)
        )
        output = self.f.base / (request["request_id"] + "-receipt.json")
        result = self.cli(
            "cloud-result",
            self.state,
            "--run-id",
            "cloud-run",
            "--event-id",
            request["request_id"] + "-result",
            "--request-id",
            request["request_id"],
            "--capture",
            path,
            "--output-receipt",
            output,
            "--reviewer-registry",
            self.f.registry,
            "--lifecycle-state",
            self.lifecycle,
            check=check,
        )
        return output if check else result

    def route(self):
        return self.accept(self.reserve("route"))

    def ready_target(self):
        self.route()
        (self.f.repo / "allowed.txt").write_text("cloud review target\n")
        with chdir(self.f.repo):
            target, identity, _ = STATE_MODULE.parent_direct_review_identity(
                self.payload()
            )
        preflight = self.file(
            "cloud-preflight.json",
            {
                "schema_version": 1,
                "plan_digest": self.owner["plan_digest"],
                "review_target_digest": target,
                "review_identity_digest": identity,
                "applicable_specification_digests": self.owner["specification_digests"],
                "cases": [
                    {
                        "id": "synthetic-counterexample",
                        "result": "passed",
                        "evidence_digest": digest("synthetic preflight"),
                    }
                ],
            },
        )
        self.cli(
            "preflight",
            self.state,
            "--run-id",
            "cloud-run",
            "--event-id",
            "preflight",
            "--implementation-mode",
            "parent_direct",
            "--lifecycle-state",
            self.lifecycle,
            "--preflight-evidence",
            preflight,
        )
        self.validation(target, "focused_validation")
        return target

    def validation(
        self, target: str, stage: str, *, check: bool = True, exit_status: int = 0
    ):
        commands = (
            ["true"] if stage == "focused_validation" else ["true", "git diff --check"]
        )
        if exit_status != 0:
            commands = commands[:1]
        stamp = time.time_ns()
        evidence = self.file(
            stage + "-evidence.json",
            {
                "review_mode": "delegated_cloud",
                "owner_selection_digest": canonical_digest(self.owner),
                "stage": stage,
                "review_target_digest": target,
                "started_unix_ns": stamp,
                "finished_unix_ns": stamp,
                "commands": [
                    {
                        "command": cmd,
                        "exit_status": exit_status,
                        "output_digest": digest("synthetic output"),
                    }
                    for cmd in commands
                ],
            },
        )
        return self.cli(
            "cloud-validation",
            self.state,
            "--run-id",
            "cloud-run",
            "--event-id",
            stage,
            "--lifecycle-state",
            self.lifecycle,
            "--evidence",
            evidence,
            check=check,
        )

    def test_native_defaults_and_new_owner_selected_genesis(self):
        self.assertEqual(json.loads(self.f.state.read_text())["schema_version"], 6)
        self.assertEqual(self.payload()["schema_version"], 7)
        self.assertEqual(
            self.payload()["cloud_owner_digest"], canonical_digest(self.owner)
        )
        unchanged = self.state.read_bytes()
        self.assertNotEqual(self.init_cloud(check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), unchanged)

    def test_actual_route_has_separate_tagged_identity_and_unknown_guarantees(self):
        receipt = json.loads(self.route().read_text())
        self.assertNotIn("reviewer_session_digest", receipt)
        self.assertEqual(receipt["guarantees"], STATE_MODULE.CLOUD_GUARANTEES)
        registry = STATE_MODULE.read_reviewer_registry(self.f.registry)
        self.assertEqual(len(registry["cloud_tasks"]), 1)
        self.assertEqual(len(registry["reviewers"]), 0)
        self.assertEqual(STATE_MODULE.formal_review_count(self.payload()), 0)

    def test_clear_exact_target_review_and_actual_validation_complete(self):
        target = self.ready_target()
        self.accept(self.reserve("review", "review"))
        self.assertEqual(STATE_MODULE.formal_review_count(self.payload()), 1)
        self.validation(target, "authoritative_validation")
        self.cli(
            "check",
            self.state,
            "--run-id",
            "cloud-run",
            "--operation",
            "completion",
            "--lifecycle-state",
            self.lifecycle,
        )

    def test_duplicate_keys_bounds_and_self_asserted_sources_are_refused(self):
        for raw in (
            '{"x":1,"x":2}',
            '{"x":1,"\\u0078":2}',
            '{"x":NaN}',
            b"\xff",
            '{"x":' + "[" * 34 + "0" + "]" * 34 + "}",
        ):
            with (
                self.subTest(raw=repr(raw)[:40]),
                self.assertRaises(STATE_MODULE.StateError),
            ):
                STATE_MODULE.cloud_json(raw)
        for key in ("source_verified", "signature", "role"):
            owner = dict(self.owner, **{key: True})
            path = self.f.base / (key + "-state.json")
            rejected = self.init_cloud(
                path=path, owner=self.file(key + "-owner.json", owner), check=False
            )
            self.assertNotEqual(rejected.returncode, 0)
            self.assertFalse(path.exists())

    def test_public_capture_counterexamples_refuse_before_source_admission(self):
        request = self.reserve("counterexamples")
        baseline = self.payload()
        original = self.capture(request)

        def body(cap, field="read"):
            return json.loads(cap[field][0]["response_json"])

        def replace_body(cap, value, field="read"):
            cap[field][0]["response_json"] = json.dumps(value)

        for case in (
            "wrong_task",
            "wrong_turn",
            "newer_turn",
            "wrong_target",
            "truncated",
            "missing",
            "duplicate",
            "multiple",
            "conflicting",
            "pagination",
            "reread_changed",
            "reread_missing",
            "self_claim",
            "tool",
            "fork",
            "is_error",
            "before_reservation",
        ):
            with self.subTest(case=case):
                cap = json.loads(json.dumps(original))
                value = body(cap)
                page = value["structuredContent"]
                if case == "wrong_task":
                    cap["selection"]["thread_id"] = "other-task"
                elif case == "wrong_turn":
                    cap["selection"]["turn_id"] = "other-turn"
                elif case == "newer_turn":
                    page["latestTurn"]["id"] = "newer-turn"
                elif case == "wrong_target":
                    result = json.loads(
                        page["items"][0]["text"][len(STATE_MODULE.CLOUD_PREFIX) :]
                    )
                    result["review_target_digest"] = digest("other target")
                    page["items"][0]["text"] = STATE_MODULE.CLOUD_PREFIX + json.dumps(
                        result
                    )
                    replace_body(cap, value, "reread")
                elif case == "truncated":
                    page["items"][0]["truncated"] = True
                elif case == "missing":
                    page["items"] = []
                elif case == "duplicate":
                    page["items"].append(dict(page["items"][0]))
                elif case == "multiple":
                    page["items"].append(dict(page["items"][0], id="other-result"))
                elif case == "conflicting":
                    page["items"].append(
                        dict(
                            page["items"][0],
                            id="other-result",
                            text="REVIEW-VERDICT: High",
                        )
                    )
                elif case == "pagination":
                    page["nextCursor"] = "missing-page"
                elif case == "reread_changed":
                    second = body(cap, "reread")
                    second["structuredContent"]["items"][0]["text"] += " "
                    replace_body(cap, second, "reread")
                elif case == "reread_missing":
                    cap["reread"] = []
                elif case == "self_claim":
                    cap["source_verified"] = True
                elif case == "tool":
                    cap["create"]["tool"] = "unselected-tool"
                elif case == "fork":
                    cap["create"]["input"]["fork_turns"] = "all"
                elif case == "is_error":
                    value["isError"] = True
                elif case == "before_reservation":
                    cap["create"]["observed_unix_ns"] = 1
                replace_body(cap, value)
                before = self.state.read_bytes(), self.f.registry.read_bytes()
                rejected = self.accept(request, cap, check=False)
                self.assertNotEqual(rejected.returncode, 0)
                self.assertEqual(
                    (self.state.read_bytes(), self.f.registry.read_bytes()), before
                )
                self.assertEqual(STATE_MODULE.formal_review_count(self.payload()), 0)
        self.assertEqual(STATE_MODULE.cloud_usage(self.payload())["task_creations"], 1)
        self.assertEqual(
            self.payload()["event_chain_digest"], baseline["event_chain_digest"]
        )

    def test_pagination_is_complete_ordered_and_result_is_fixed(self):
        request = self.reserve("pages")
        cap = self.capture(request)
        for key in ("read", "reread"):
            first = json.loads(cap[key][0]["response_json"])
            first["structuredContent"]["nextCursor"] = "page-two"
            cap[key][0]["response_json"] = json.dumps(first)
            second = json.loads(json.dumps(cap[key][0]))
            second["input"]["cursor"] = "page-two"
            second["observed_unix_ns"] += 1
            body = json.loads(second["response_json"])
            body["structuredContent"]["items"] = [
                {
                    "id": "older-public-user",
                    "turnId": "older-turn",
                    "role": "user",
                    "text": "Synthetic older input.",
                    "truncated": False,
                }
            ]
            body["structuredContent"]["nextCursor"] = None
            second["response_json"] = json.dumps(body)
            cap[key].append(second)
        self.accept(request, cap)
        self.assertEqual(
            len(STATE_MODULE.read_reviewer_registry(self.f.registry)["cloud_tasks"]), 1
        )

    def test_failed_route_creation_retains_capacity_and_bounded_retry(self):
        self.reserve("failed-route")
        self.cli(
            "cloud-failure",
            self.state,
            "--run-id",
            "cloud-run",
            "--event-id",
            "failed",
            "--request-id",
            "failed-route",
            "--reason",
            "timeout",
        )
        self.assertEqual(STATE_MODULE.cloud_usage(self.payload())["task_creations"], 1)
        self.assertEqual(STATE_MODULE.formal_review_count(self.payload()), 0)
        self.accept(self.reserve("retry-route"))
        self.assertEqual(STATE_MODULE.cloud_usage(self.payload())["task_creations"], 2)

    def test_create_failure_timeout_crash_and_invalid_source_keep_review_reservations(
        self,
    ):
        self.ready_target()
        for identifier, reason in (
            ("failed-review", "create_failed"),
            ("crashed-review", "crash"),
        ):
            self.reserve(identifier, "review")
            self.cli(
                "cloud-failure",
                self.state,
                "--run-id",
                "cloud-run",
                "--event-id",
                identifier + "-failed",
                "--request-id",
                identifier,
                "--reason",
                reason,
            )
        before = self.state.read_bytes()
        self.assertNotEqual(
            self.reserve("over-budget", "review", check=False).returncode, 0
        )
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(
            STATE_MODULE.cloud_usage(self.payload()),
            {"task_creations": 3, "formal_reviews": 2},
        )
        self.assertEqual(STATE_MODULE.formal_review_count(self.payload()), 0)
        rejected = self.cli(
            "check",
            self.state,
            "--run-id",
            "cloud-run",
            "--operation",
            "completion",
            "--lifecycle-state",
            self.lifecycle,
            check=False,
        )
        self.assertNotEqual(rejected.returncode, 0)

    def test_high_medium_review_consumes_formal_slot_and_blocks_acceptance(self):
        self.ready_target()
        request = self.reserve("blocking", "review")
        self.accept(request, self.capture(request, findings=["High", "Medium"]))
        state = self.payload()
        self.assertEqual(STATE_MODULE.formal_review_count(state), 1)
        self.assertEqual(
            STATE_MODULE.latest_formal_review(state)["finding_severities"],
            ["High", "Medium"],
        )
        self.assertEqual(STATE_MODULE.cloud_usage(state)["formal_reviews"], 1)
        rejected = self.cli(
            "check",
            self.state,
            "--run-id",
            "cloud-run",
            "--operation",
            "completion",
            "--lifecycle-state",
            self.lifecycle,
            check=False,
        )
        self.assertNotEqual(rejected.returncode, 0)

    def test_duplicate_result_accept_and_implementation_task_are_refused(self):
        request = self.reserve("once")
        cap = self.capture(request)
        self.accept(request, cap)
        before = self.state.read_bytes(), self.f.registry.read_bytes()
        rejected = self.accept(request, cap, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual(
            (self.state.read_bytes(), self.f.registry.read_bytes()), before
        )
        cap["selection"]["thread_id"] = self.owner["parent_task_id"]
        with self.assertRaisesRegex(STATE_MODULE.StateError, "review itself"):
            STATE_MODULE.validate_cloud_capture(
                cap,
                self.payload(),
                STATE_MODULE.cloud_reservation(self.payload(), request["request_id"]),
            )

    def test_registry_refuses_task_reuse_even_with_another_turn_or_result(self):
        receipt = json.loads(self.route().read_text())
        altered = json.loads(json.dumps(receipt))
        altered["source_identity"]["turn_id"] = "another-turn"
        altered["source_identity"]["result_id"] = "another-result"
        before = self.f.registry.read_bytes()
        with self.assertRaisesRegex(STATE_MODULE.StateError, "reused"):
            STATE_MODULE.admit_cloud_source(
                self.f.registry,
                self.payload(),
                "different-event",
                altered,
                digest("another receipt"),
                "review",
            )
        self.assertEqual(self.f.registry.read_bytes(), before)

    def test_target_change_and_failed_actual_validation_refuse(self):
        target = self.ready_target()
        before = self.state.read_bytes()
        rejected = self.validation(
            target, "authoritative_validation", check=False, exit_status=1
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        request = self.reserve("stale", "review")
        (self.f.repo / "allowed.txt").write_text("another target\n")
        rejected = self.accept(request, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual(STATE_MODULE.formal_review_count(self.payload()), 0)

    def test_native_receipt_or_route_and_in_place_mode_changes_refuse(self):
        native = self.cli(
            "review-route-check",
            self.state,
            "--run-id",
            "cloud-run",
            "--event-id",
            "native",
            "--probe-manifest",
            "/nonexistent/native-manifest",
            "--inheritance-evidence-digest",
            digest("native"),
            check=False,
        )
        self.assertNotEqual(native.returncode, 0)
        self.assertIn("cloud route", native.stderr)
        route = self.route()
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.require_receipt_mode(
                json.loads(route.read_text()), json.loads(self.f.state.read_text())
            )
        forged = self.payload()
        forged["review_mode"] = "native"
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.validate_state(forged)
        forged = json.loads(self.f.state.read_text())
        forged["review_mode"] = "delegated_cloud"
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.validate_state(forged)

    def test_newer_pending_review_cannot_be_ignored_at_completion(self):
        target = self.ready_target()
        self.accept(self.reserve("clear", "review"))
        self.validation(target, "authoritative_validation")
        self.reserve("later", "review")
        rejected = self.cli(
            "check",
            self.state,
            "--run-id",
            "cloud-run",
            "--operation",
            "completion",
            "--lifecycle-state",
            self.lifecycle,
            check=False,
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("newer reserved review", rejected.stderr)

    def test_expired_deadline_monetary_cap_and_stopped_state_refuse(self):
        for key, value in (("deadline_unix_s", 1), ("monetary_hardcap_required", True)):
            owner = json.loads(json.dumps(self.owner))
            owner["budget"][key] = value
            path = self.f.base / (key + "-state.json")
            self.assertNotEqual(
                self.init_cloud(
                    path=path, owner=self.file(key + ".json", owner), check=False
                ).returncode,
                0,
            )
            self.assertFalse(path.exists())
        self.ready_target()
        request = self.reserve("stop", "review")
        self.accept(request, self.capture(request, findings=["Medium"]))
        before = self.state.read_bytes()
        self.assertNotEqual(
            self.reserve("stopped-retry", "review", check=False).returncode, 0
        )
        self.assertEqual(self.state.read_bytes(), before)

    def test_root_and_installed_capture_parsers_have_same_behavior(self):
        request = self.reserve("mirrored")
        cap = self.capture(request)
        spec = importlib.util.spec_from_file_location(
            "installed_cloud_state",
            ROOT / "template/.project-agent-workflow/scripts/plan-execution-state.py",
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        state = self.payload()
        reservation = STATE_MODULE.cloud_reservation(state, request["request_id"])
        self.assertEqual(
            module.validate_cloud_capture(cap, state, reservation),
            STATE_MODULE.validate_cloud_capture(cap, state, reservation),
        )
        cap["read"][0]["response_json"] = (
            '{"structuredContent": {}, "structuredContent": {}}'
        )
        for implementation in (module, STATE_MODULE):
            with (
                self.subTest(implementation=implementation.__name__),
                self.assertRaises(implementation.StateError),
            ):
                implementation.validate_cloud_capture(cap, state, reservation)

    def test_checked_checkpoint_binds_cloud_source_and_successor_selection(self):
        target = self.ready_target()
        receipt = self.accept(self.reserve("checkpoint-review", "review"))
        self.validation(target, "authoritative_validation")
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.f.repo, check=True)
        subprocess.run(
            ["git", "commit", "-qm", "reviewed fixture target"],
            cwd=self.f.repo,
            check=True,
        )
        checkpoint = self.f.base / "cloud-checkpoint.json"
        self.cli(
            "checkpoint",
            self.state,
            "--run-id",
            "cloud-run",
            "--output",
            checkpoint,
            "--boundary",
            "checked",
            "--review-receipt",
            receipt,
            "--reviewer-registry",
            self.f.registry,
        )
        payload = STATE_MODULE.read_session_checkpoint(checkpoint)
        self.assertEqual(payload["review_mode"], "delegated_cloud")
        self.assertEqual(
            payload["owner_selection_digest"], canonical_digest(self.owner)
        )
        self.assertEqual(payload["root_session_identity"]["status"], "not_observed")
        self.cli("verify-checkpoint", checkpoint, "--state", self.state)
        child_owner = json.loads(json.dumps(self.owner))
        child_owner["plan_digest"] = digest(self.f.child_plan.read_bytes())
        child_owner["primary_invariant_digest"] = digest("child invariant")
        child_owner["source_head"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.f.repo, text=True
        ).strip()
        child_owner["parent_task_id"] = "child-implementation-task"
        owner = self.file("child-owner.json", child_owner)
        child = self.f.base / "child-cloud-state.json"
        arguments = [
            "init",
            child,
            "--run-id",
            "cloud-child",
            "--plan",
            "docs/plan/active/002-child.md",
            "--plan-digest",
            child_owner["plan_digest"],
            "--source-head",
            child_owner["source_head"],
            "--primary-invariant-digest",
            child_owner["primary_invariant_digest"],
            "--lifecycle-state",
            self.f.base / "child-cloud-lifecycle.json",
            "--implementation-mode",
            "parent_direct",
            "--require-adversarial-preflight",
            "--continuation-registry",
            self.f.continuation_registry,
            "--review-mode",
            "delegated_cloud",
            "--cloud-owner-selection",
            owner,
            "--predecessor-state",
            self.state,
            "--predecessor-checkpoint",
            checkpoint,
            "--reviewer-registry",
            self.f.registry,
        ]
        self.cli(*arguments)
        self.assertEqual(
            json.loads(child.read_text())["cloud_owner_digest"],
            canonical_digest(child_owner),
        )
        before = self.state.read_bytes()
        arguments[1] = self.f.base / "duplicate-child.json"
        arguments[arguments.index("--run-id") + 1] = "another-child"
        self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertFalse(Path(arguments[1]).exists())

    def test_two_concurrent_result_claims_record_once(self):
        request = self.reserve("race")
        capture = self.file("race-capture.json", self.capture(request))
        output = self.f.base / "race-receipt.json"
        command = [
            sys.executable,
            str(STATE_SCRIPT),
            "cloud-result",
            str(self.state),
            "--run-id",
            "cloud-run",
            "--event-id",
            "race-result",
            "--request-id",
            "race",
            "--capture",
            str(capture),
            "--output-receipt",
            str(output),
            "--reviewer-registry",
            str(self.f.registry),
            "--lifecycle-state",
            str(self.lifecycle),
        ]
        a = subprocess.Popen(
            command, cwd=self.f.repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        b = subprocess.Popen(
            command, cwd=self.f.repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        a.communicate(timeout=20)
        b.communicate(timeout=20)
        self.assertEqual(sorted((a.returncode, b.returncode)), [0, 1])
        self.assertEqual(
            sum(
                e["event_type"] == "review_route_checked"
                for e in self.payload()["events"]
            ),
            1,
        )
        self.assertEqual(
            len(STATE_MODULE.read_reviewer_registry(self.f.registry)["cloud_tasks"]), 1
        )

    def test_wrong_lifecycle_path_refuses_before_any_receipt_or_registry_effect(self):
        self.ready_target()
        request = self.reserve("wrong-lifecycle", "review")
        cap = self.file("wrong-life-capture.json", self.capture(request))
        output = self.f.base / "wrong-life-receipt.json"
        other = self.f.base / "foreign-lifecycle.json"
        other.write_bytes(b"preserve me")
        before = (
            self.state.read_bytes(),
            self.f.registry.read_bytes(),
            other.read_bytes(),
        )
        rejected = self.cli(
            "cloud-result",
            self.state,
            "--run-id",
            "cloud-run",
            "--event-id",
            "wrong-life",
            "--request-id",
            request["request_id"],
            "--capture",
            cap,
            "--output-receipt",
            output,
            "--reviewer-registry",
            self.f.registry,
            "--lifecycle-state",
            other,
            check=False,
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse(output.exists())
        self.assertEqual(
            (self.state.read_bytes(), self.f.registry.read_bytes(), other.read_bytes()),
            before,
        )

    def test_failed_authoritative_capture_records_attempt_and_diagnosis_atomically(
        self,
    ):
        target = self.ready_target()
        receipt = self.accept(self.reserve("failed-authoritative-review", "review"))
        self.validation(target, "authoritative_validation", exit_status=1)
        state = self.payload()
        self.assertEqual(state["state"], "diagnosis_required")
        self.assertEqual(state["authoritative_validation_events"], 1)
        failure = STATE_MODULE.authoritative_failure_event(state)
        self.assertEqual(failure["failure_evidence"]["observed_exit_status"], 1)
        self.assertEqual(
            failure["failure_evidence"]["failed_operation_digest"],
            STATE_MODULE.validation_operation_digest(
                suite="authoritative", kind="command", command_index=0, argv=["true"]
            ),
        )
        failed_capture = self.f.base / "authoritative_validation-evidence.json"
        self.assertEqual(
            failure["failure_evidence"]["validation_report_digest"],
            digest(failed_capture.read_bytes()),
        )
        attempt = next(
            e for e in state["events"] if e["event_type"] == "authoritative_validation"
        )
        self.assertEqual(attempt["cloud_evidence"]["commands"][0]["exit_status"], 1)
        before = self.state.read_bytes()
        self.assertNotEqual(
            self.validation(target, "authoritative_validation", check=False).returncode,
            0,
        )
        self.assertNotEqual(
            self.reserve("after-failure", "review", check=False).returncode, 0
        )
        self.assertNotEqual(
            self.cli(
                "check",
                self.state,
                "--run-id",
                "cloud-run",
                "--operation",
                "completion",
                "--lifecycle-state",
                self.lifecycle,
                check=False,
            ).returncode,
            0,
        )
        self.assertEqual(self.state.read_bytes(), before)
        # Failure checkpoints use the existing diagnosis boundary rather than a
        # passing validation witness or a synthetic native manifest.
        checkpoint = self.f.base / "failed-cloud-checkpoint.json"
        self.cli(
            "checkpoint",
            self.state,
            "--run-id",
            "cloud-run",
            "--output",
            checkpoint,
            "--boundary",
            "authoritative_failure",
            "--review-receipt",
            receipt,
            "--reviewer-registry",
            self.f.registry,
        )
        self.assertEqual(
            STATE_MODULE.read_session_checkpoint(checkpoint)["execution_state"],
            "diagnosis_required",
        )

    def test_failed_focused_capture_is_retained_and_blocks_review_retry(self):
        target = self.ready_target()
        evidence = json.loads(
            (self.f.base / "focused_validation-evidence.json").read_text()
        )
        evidence["commands"][0]["exit_status"] = -9
        path = self.file("focused-failure.json", evidence)
        self.cli(
            "cloud-validation",
            self.state,
            "--run-id",
            "cloud-run",
            "--event-id",
            "focused-failure",
            "--lifecycle-state",
            self.lifecycle,
            "--evidence",
            path,
        )
        state = self.payload()
        self.assertEqual(state["state"], "rejected")
        self.assertEqual(state["focused_validation_events"], 2)
        self.assertEqual(
            state["events"][-1]["cloud_evidence"]["commands"][0]["exit_status"], -9
        )
        before = self.state.read_bytes()
        self.assertNotEqual(
            self.reserve("after-focused-failure", "review", check=False).returncode, 0
        )
        self.assertNotEqual(
            self.validation(target, "focused_validation", check=False).returncode, 0
        )
        self.assertEqual(self.state.read_bytes(), before)

    def test_validation_failure_capture_rejects_wrong_prefix_and_post_failure_commands(
        self,
    ):
        target = self.ready_target()
        self.accept(self.reserve("failure-shape-review", "review"))
        stamp = time.time_ns()
        evidence = {
            "review_mode": "delegated_cloud",
            "owner_selection_digest": canonical_digest(self.owner),
            "stage": "authoritative_validation",
            "review_target_digest": target,
            "started_unix_ns": stamp,
            "finished_unix_ns": stamp,
            "commands": [
                {
                    "command": "true",
                    "exit_status": 1,
                    "output_digest": digest("failed output"),
                }
            ],
        }
        for case in ("wrong-command", "after-failure", "status-bool", "status-range"):
            with self.subTest(case=case):
                value = json.loads(json.dumps(evidence))
                if case == "wrong-command":
                    value["commands"][0]["command"] = "not-the-plan-command"
                elif case == "after-failure":
                    value["commands"].append(
                        {
                            "command": "git diff --check",
                            "exit_status": 0,
                            "output_digest": digest("extra output"),
                        }
                    )
                elif case == "status-bool":
                    value["commands"][0]["exit_status"] = True
                else:
                    value["commands"][0]["exit_status"] = 256
                before = self.state.read_bytes(), self.lifecycle.read_bytes()
                result = self.cli(
                    "cloud-validation",
                    self.state,
                    "--run-id",
                    "cloud-run",
                    "--event-id",
                    case,
                    "--lifecycle-state",
                    self.lifecycle,
                    "--evidence",
                    self.file(case + ".json", value),
                    check=False,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(
                    (self.state.read_bytes(), self.lifecycle.read_bytes()), before
                )

    def test_genesis_registry_swap_and_local_admission_truncation_refuse_before_effects(
        self,
    ):
        self.ready_target()
        request = self.reserve("registry-binding-review", "review")
        capture = self.file("registry-binding-capture.json", self.capture(request))
        output = self.f.base / "registry-binding-receipt.json"
        replacement = self.f.base / "replacement-registry.jsonl"
        self.cli("registry-init", "--output", replacement)
        before = (
            self.state.read_bytes(),
            self.lifecycle.read_bytes(),
            replacement.read_bytes(),
        )
        rejected = self.cli(
            "cloud-result",
            self.state,
            "--run-id",
            "cloud-run",
            "--event-id",
            "registry-binding-result",
            "--request-id",
            request["request_id"],
            "--capture",
            capture,
            "--output-receipt",
            output,
            "--reviewer-registry",
            replacement,
            "--lifecycle-state",
            self.lifecycle,
            check=False,
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("registry identity", rejected.stderr)
        self.assertFalse(output.exists())
        self.assertEqual(
            (
                self.state.read_bytes(),
                self.lifecycle.read_bytes(),
                replacement.read_bytes(),
            ),
            before,
        )
        # Keeping the original valid header does not permit dropping its already
        # admitted route. Restore the fixture bytes after checking the refusal.
        original = self.f.registry.read_bytes()
        self.f.registry.write_bytes(original.splitlines(keepends=True)[0])
        try:
            rejected = self.accept(request, check=False)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("retained admission", rejected.stderr)
            self.assertFalse(
                (self.f.base / "registry-binding-review-receipt.json").exists()
            )
            self.assertEqual(self.state.read_bytes(), before[0])
        finally:
            self.f.registry.write_bytes(original)
        self.accept(request)

    def test_checkpoint_child_cannot_replace_bound_registry_or_reuse_source_task(self):
        self.test_checked_checkpoint_binds_cloud_source_and_successor_selection()
        child = self.f.base / "child-cloud-state.json"
        life = self.f.base / "child-cloud-lifecycle.json"
        state = json.loads(child.read_text())
        self.owner = state["cloud_owner"]
        replacement = self.f.base / "child-replacement-registry.jsonl"
        self.cli("registry-init", "--output", replacement)
        result = self.cli(
            "cloud-reserve",
            child,
            "--run-id",
            "cloud-child",
            "--event-id",
            "route",
            "--request-id",
            "route",
            "--purpose",
            "route",
            "--lifecycle-state",
            life,
        )
        request = json.loads(
            result.stdout.removeprefix(STATE_MODULE.CLOUD_REQUEST_PREFIX)
        )
        capture = self.file("child-source-reuse.json", self.capture(request))
        output = self.f.base / "child-source-reuse-receipt.json"
        before = (
            child.read_bytes(),
            replacement.read_bytes(),
            self.f.registry.read_bytes(),
        )
        for registry, error in (
            (replacement, "registry identity"),
            (self.f.registry, "reused"),
        ):
            rejected = self.cli(
                "cloud-result",
                child,
                "--run-id",
                "cloud-child",
                "--event-id",
                "child-route-result",
                "--request-id",
                "route",
                "--capture",
                capture,
                "--output-receipt",
                output,
                "--reviewer-registry",
                registry,
                "--lifecycle-state",
                life,
                check=False,
            )
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn(error, rejected.stderr)
            self.assertFalse(output.exists())
            self.assertEqual(
                (
                    child.read_bytes(),
                    replacement.read_bytes(),
                    self.f.registry.read_bytes(),
                ),
                before,
            )

    def test_cloud_continuation_keeps_registry_prefix_usage_and_stopped_parent(self):
        self.owner["budget"].update(task_creations=5, formal_reviews=4)
        self.owner_path = self.file("epoch-owner.json", self.owner)
        self.state = self.f.base / "epoch-zero-cloud.json"
        self.lifecycle = self.f.base / "epoch-zero-life.json"
        self.init_cloud()
        self.ready_target()
        request = self.reserve("epoch-zero-review", "review")
        self.accept(request, self.capture(request, findings=["Medium"]))
        parent = self.state
        original = parent.read_bytes()
        child = self.f.base / "epoch-one-cloud.json"
        life = self.f.base / "epoch-one-life.json"
        authorization = self.f.continuation_authorization_fixture(
            parent, child, "cloud-epoch-one"
        )
        replacement = self.f.base / "epoch-replacement-registry.jsonl"
        self.cli("registry-init", "--output", replacement)
        arguments = [
            "continue",
            child,
            "--predecessor-state",
            parent,
            "--continuation-registry",
            self.f.continuation_registry,
            "--authorization",
            authorization,
            "--run-id",
            "cloud-epoch-one",
            "--plan",
            "docs/plan/active/001-test.md",
            "--lifecycle-state",
            life,
            "--implementation-mode",
            "parent_direct",
        ]
        self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
        self.assertNotEqual(
            self.cli(
                *arguments, "--reviewer-registry", replacement, check=False
            ).returncode,
            0,
        )
        self.assertFalse(child.exists())
        self.assertEqual(parent.read_bytes(), original)
        self.cli(*arguments, "--reviewer-registry", self.f.registry)
        state = json.loads(child.read_text())
        self.assertEqual(state["review_mode"], "delegated_cloud")
        self.assertEqual(state["cloud_owner_digest"], canonical_digest(self.owner))
        self.assertEqual(
            state["cloud_prior_usage"], {"task_creations": 2, "formal_reviews": 1}
        )
        self.assertEqual(
            state["cloud_reviewer_registry"],
            STATE_MODULE.reviewer_registry_reference(
                STATE_MODULE.read_reviewer_registry(self.f.registry)
            ),
        )
        self.assertEqual(parent.read_bytes(), original)

    def test_older_result_cannot_hide_newer_pending_reservation_before_authoritative(
        self,
    ):
        target = self.ready_target()
        older = self.reserve("older-result", "review")
        newer = self.reserve("newer-pending", "review")
        self.assertEqual((older["review_round"], newer["review_round"]), (1, 2))
        self.accept(older)
        before = self.state.read_bytes()
        self.assertNotEqual(
            self.validation(target, "authoritative_validation", check=False).returncode,
            0,
        )
        self.assertNotEqual(
            self.cli(
                "check",
                self.state,
                "--run-id",
                "cloud-run",
                "--operation",
                "completion",
                "--lifecycle-state",
                self.lifecycle,
                check=False,
            ).returncode,
            0,
        )
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(STATE_MODULE.cloud_usage(self.payload())["formal_reviews"], 2)
        self.assertEqual(STATE_MODULE.formal_review_count(self.payload()), 1)
        self.accept(newer)
        self.validation(target, "authoritative_validation")
        self.cli(
            "check",
            self.state,
            "--run-id",
            "cloud-run",
            "--operation",
            "completion",
            "--lifecycle-state",
            self.lifecycle,
        )

    def test_reverse_result_arrival_and_older_open_reservation_do_not_bypass_latest_request(
        self,
    ):
        target = self.ready_target()
        older = self.reserve("older-open", "review")
        newer = self.reserve("newer-first", "review")
        self.accept(newer)
        before = self.state.read_bytes()
        self.assertNotEqual(
            self.validation(target, "authoritative_validation", check=False).returncode,
            0,
        )
        self.assertEqual(self.state.read_bytes(), before)
        self.accept(older)
        self.assertEqual(STATE_MODULE.formal_review_count(self.payload()), 2)
        before = self.state.read_bytes()
        result = self.validation(target, "authoritative_validation", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("latest reserved review", result.stderr)
        self.assertEqual(self.state.read_bytes(), before)

    def test_plan_standing_guard_precedes_formal_reservation_and_result_effects(self):
        self.f.plan.write_text(
            self.f.plan.read_text()
            + "standing_continuation_authorization: "
            + PLAN_STANDING_WORDS
            + "\n"
        )
        subprocess.run(
            ["git", "add", "docs/plan/active/001-test.md"], cwd=self.f.repo, check=True
        )
        subprocess.run(
            ["git", "commit", "-qm", "fixture standing declaration"],
            cwd=self.f.repo,
            check=True,
        )
        self.head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.f.repo, text=True
        ).strip()
        self.owner.update(
            plan_digest=digest(self.f.plan.read_bytes()), source_head=self.head
        )
        self.owner_path = self.file("standing-owner.json", self.owner)
        self.state = self.f.base / "standing-cloud.json"
        self.lifecycle = self.f.base / "standing-cloud-life.json"
        self.init_cloud()
        self.ready_target()
        before = (
            self.state.read_bytes(),
            self.f.registry.read_bytes(),
            self.lifecycle.read_bytes(),
        )
        rejected = self.reserve("unregistered-formal", "review", check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("standing-authorization", rejected.stderr)
        self.assertEqual(
            (
                self.state.read_bytes(),
                self.f.registry.read_bytes(),
                self.lifecycle.read_bytes(),
            ),
            before,
        )
        self.assertEqual(STATE_MODULE.cloud_usage(self.payload())["formal_reviews"], 0)
        # Reproduce an already-reserved pre-correction input to verify the result
        # entrypoint independently of the newly guarded reservation command.
        state = self.payload()
        with chdir(self.f.repo):
            args = SimpleNamespace(
                purpose="review", lifecycle_state=str(self.lifecycle)
            )
            packet, preflight = STATE_MODULE.cloud_target_packet(state, args)
        request = {
            "review_mode": "delegated_cloud",
            "owner_selection_digest": state["cloud_owner_digest"],
            "execution_genesis_digest": state["genesis_digest"],
            "request_id": "preexisting-reservation",
            "purpose": "review",
            "plan_digest": state["plan_digest"],
            "source_head": state["source_head"],
            "scope_digest": self.owner["scope_digest"],
            "review_target_digest": packet["review_target_digest"],
            "packet_digest": canonical_digest(packet),
            "preflight_digest": preflight,
            "review_round": 1,
            "worker_receipt_digests": [],
            "applicable_specification_digests": self.owner["specification_digests"],
        }
        event = STATE_MODULE.empty_execution_event(
            state, event_id="preexisting-reservation", event_type="cloud_reserved"
        )
        event["cloud_evidence"] = {
            "schema_version": 1,
            "request_id": request["request_id"],
            "purpose": "review",
            "reserved_unix_ns": time.time_ns(),
            "request": request,
        }
        STATE_MODULE.cloud_append(state, event)
        STATE_MODULE.atomic_write(self.state, state)
        before_result = (
            self.state.read_bytes(),
            self.f.registry.read_bytes(),
            self.lifecycle.read_bytes(),
        )
        rejected = self.accept(request, check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("standing-authorization", rejected.stderr)
        self.assertFalse(
            (self.f.base / "preexisting-reservation-receipt.json").exists()
        )
        self.assertEqual(
            (
                self.state.read_bytes(),
                self.f.registry.read_bytes(),
                self.lifecycle.read_bytes(),
            ),
            before_result,
        )
        self.assertEqual(STATE_MODULE.formal_review_count(self.payload()), 0)
        self.cli(
            "standing-authorization",
            self.state,
            "--run-id",
            "cloud-run",
            "--plan",
            "docs/plan/active/001-test.md",
            "--continuation-registry",
            self.f.continuation_registry,
            "--output",
            self.f.base / "standing-record.json",
        )
        self.accept(request)
        self.assertEqual(STATE_MODULE.formal_review_count(self.payload()), 1)
        self.assertEqual(
            sum(
                e["event_type"] == "standing_authorization_recorded"
                for e in self.payload()["events"]
            ),
            1,
        )

    def publication_command(self, request, capture=None, output=None):
        path = self.file("publication-capture.json", capture or self.capture(request))
        return ["cloud-result", self.state, "--run-id", "cloud-run",
                "--event-id", request["request_id"] + "-result",
                "--request-id", request["request_id"], "--capture", path,
                "--output-receipt", output or self.f.base / "publication-receipt.json",
                "--reviewer-registry", self.f.registry, "--lifecycle-state", self.lifecycle]

    def assert_unpublished_result_stops(self, target, request, severities):
        state = self.payload()
        STATE_MODULE.validate_state(state)  # Evidence remains inspectable.
        observations = [e["cloud_evidence"] for e in state["events"]
                        if e["event_type"] == "cloud_result_observed"
                        and e["cloud_evidence"]["request_id"] == request["request_id"]]
        self.assertEqual(len(observations), 1)
        receipt = observations[0]
        self.assertEqual(receipt["finding_severities"], severities)
        self.assertEqual(receipt["review_target_digest"], target)
        self.assertEqual(receipt["source_identity"]["thread_id"],
                         "review-task-" + request["request_id"])
        self.assertEqual({f["severity"] for f in receipt["findings"]}, set(severities))
        self.assertEqual(STATE_MODULE.formal_review_count(state), 0)
        usage = STATE_MODULE.cloud_usage(state)
        with self.assertRaisesRegex(STATE_MODULE.StateError, "unpublished cloud result"):
            STATE_MODULE.read_state(self.state)
        with self.assertRaisesRegex(STATE_MODULE.StateError, "unpublished cloud result"):
            STATE_MODULE.read_state_with_digest(self.state, require_canonical=True)
        with self.assertRaisesRegex(STATE_MODULE.StateError, "unpublished cloud result"):
            STATE_MODULE.require_cloud_completion(state)
        before = (self.state.read_bytes(), self.f.registry.read_bytes(),
                  self.lifecycle.read_bytes(), self.f.continuation_registry.read_bytes())
        # Every CLI starts a fresh process; no in-memory marker survives restart.
        for reason in ("crash", "timeout", "source_invalid", "create_failed"):
            result = self.cli("cloud-failure", self.state, "--run-id", "cloud-run",
                              "--event-id", "failed-" + reason, "--request-id",
                              request["request_id"], "--reason", reason, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("unpublished cloud result", result.stderr)
        self.assertNotEqual(self.reserve("replacement-clear", "review", check=False).returncode, 0)
        self.assertNotEqual(self.accept(request, check=False).returncode, 0)
        for stage in ("focused_validation", "authoritative_validation"):
            result = self.validation(target, stage, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("unpublished cloud result", result.stderr)
        for operation in ("execution", "completion", "archive"):
            result = self.cli("check", self.state, "--run-id", "cloud-run",
                              "--operation", operation, "--lifecycle-state",
                              self.lifecycle, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("unpublished cloud result", result.stderr)
        checkpoint = self.f.base / "unpublished-checkpoint.json"
        result = self.cli("checkpoint", self.state, "--run-id", "cloud-run",
                          "--output", checkpoint, "--boundary", "checked",
                          "--reviewer-registry", self.f.registry, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unpublished cloud result", result.stderr)
        self.assertFalse(checkpoint.exists())
        child = self.f.base / "unpublished-child.json"
        authorization = self.file("unpublished-authorization.json", {})
        result = self.cli("continue", child, "--predecessor-state", self.state,
                          "--continuation-registry", self.f.continuation_registry,
                          "--reviewer-registry", self.f.registry, "--authorization", authorization,
                          "--run-id", "unpublished-child", "--plan", "docs/plan/active/001-test.md",
                          "--lifecycle-state", self.f.base / "unpublished-child-lifecycle.json",
                          "--implementation-mode", "parent_direct", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unpublished cloud result", result.stderr)
        self.assertFalse(child.exists())
        self.assertEqual((self.state.read_bytes(), self.f.registry.read_bytes(),
                          self.lifecycle.read_bytes(), self.f.continuation_registry.read_bytes()), before)
        self.assertEqual(STATE_MODULE.cloud_usage(self.payload()), usage)

    def publication_fault_command(self, request, point):
        # A child-only audit hook injects an error or scheduling barrier at an
        # OS call boundary. Runtime functions, validation, clocks and locks are
        # neither replaced nor mocked; ordinary successful writes really run.
        wrapper = self.f.base / "publication-fault-child.py"
        wrapper.write_text(
            "import importlib.util, os, sys\n"
            f"spec=importlib.util.spec_from_file_location('publication_runtime', {str(STATE_SCRIPT)!r})\n"
            "module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)\n"
            f"registry={str(self.f.registry)!r}; state_name={self.state.name!r}; lifecycle_name={self.lifecycle.name!r}\n"
            f"point={point!r}; state_renames=0\n"
            "def audit(event, args):\n"
            "    global state_renames\n"
            "    if event=='open' and args[0]==registry and isinstance(args[2],int) and args[2]&os.O_APPEND:\n"
            "        if point=='registry-kill':\n"
            "            sys.stdout.write('durable-observation-ready\\n'); sys.stdout.flush(); sys.stdin.read(1)\n"
            "        elif point=='registry': raise OSError(5, 'injected registry append failure')\n"
            "    if event=='os.rename' and args[1]==lifecycle_name and point=='lifecycle':\n"
            "        raise OSError(5, 'injected lifecycle publication failure')\n"
            "    if event=='os.rename' and args[1]==state_name:\n"
            "        state_renames+=1\n"
            "        if state_renames==2 and point=='final-ledger': raise OSError(5, 'injected final ledger publication failure')\n"
            "sys.addaudithook(audit)\n"
            "sys.argv=[sys.argv[0]]+sys.argv[1:]\n"
            "raise SystemExit(module.main())\n"
        )
        return [sys.executable, str(wrapper), *map(str, self.publication_command(request))]

    def test_receipt_io_failure_retains_high_medium_and_blocks_clear_after_restart(self):
        target = self.ready_target()
        request = self.reserve("blocking-publication", "review")
        blocker = self.f.base / "receipt-parent-is-file"
        blocker.write_text("real receipt I/O failure\n")
        result = self.cli(*self.publication_command(
            request, self.capture(request, findings=["High", "Medium"]), blocker / "receipt.json"), check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("File exists", result.stderr)
        self.assert_unpublished_result_stops(target, request, ["High", "Medium"])

    def test_incomplete_publication_blocks_single_severity_and_clear_results(self):
        for severities in (["High"], ["Medium"], []):
            with self.subTest(severities=severities):
                case = DelegatedCloudReviewTest()
                case.setUp()
                try:
                    target = case.ready_target()
                    request = case.reserve("severity-publication", "review")
                    blocker = case.f.base / "receipt-parent-is-file"
                    blocker.write_text("real receipt I/O failure\n")
                    result = case.cli(*case.publication_command(
                        request, case.capture(request, findings=severities), blocker / "receipt.json"), check=False)
                    case.assertNotEqual(result.returncode, 0)
                    case.assert_unpublished_result_stops(target, request, severities)
                finally:
                    case.doCleanups()

    def test_existing_conflicting_receipt_cannot_discard_a_validated_blocking_result(self):
        target = self.ready_target()
        request = self.reserve("conflicting-receipt", "review")
        output = self.file("conflicting-output.json", {"other": "already present"})
        before = output.read_bytes()
        result = self.cli(*self.publication_command(
            request, self.capture(request, findings=["High"]), output), check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(output.read_bytes(), before)
        self.assert_unpublished_result_stops(target, request, ["High"])

    def test_registry_lifecycle_and_final_ledger_faults_keep_known_findings(self):
        for point in ("registry", "lifecycle", "final-ledger"):
            with self.subTest(point=point):
                case = DelegatedCloudReviewTest()
                case.setUp()
                try:
                    target = case.ready_target()
                    request = case.reserve("fault-publication", "review")
                    command = case.publication_fault_command(request, point)
                    case.file("publication-capture.json", case.capture(request, findings=["High", "Medium"]))
                    result = subprocess.run(command, cwd=case.f.repo, capture_output=True, text=True)
                    case.assertNotEqual(result.returncode, 0)
                    case.assertIn("injected", result.stderr)
                    case.assert_unpublished_result_stops(target, request, ["High", "Medium"])
                finally:
                    case.doCleanups()

    def test_real_process_kill_after_observation_does_not_erase_high_medium(self):
        target = self.ready_target()
        request = self.reserve("killed-publication", "review")
        command = self.publication_fault_command(request, "registry-kill")
        self.file("publication-capture.json", self.capture(request, findings=["High", "Medium"]))
        process = subprocess.Popen(command, cwd=self.f.repo, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            ready, _, _ = select.select([process.stdout], [], [], 15)
            self.assertTrue(ready, "child did not reach durable observation barrier")
            self.assertEqual(process.stdout.readline(), "durable-observation-ready\n")
            # The child is stopped immediately before the real registry append.
            process.kill()
            _, stderr = process.communicate(timeout=15)
            self.assertLess(process.returncode, 0, stderr)
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=15)
        self.assert_unpublished_result_stops(target, request, ["High", "Medium"])

    def test_preexisting_later_clear_and_reordered_arrivals_cannot_cover_pending_result(self):
        target = self.ready_target()
        request = self.reserve("earlier-blocking", "review")
        later = self.reserve("later-clear", "review")
        blocker = self.f.base / "receipt-parent-is-file"
        blocker.write_text("real receipt I/O failure\n")
        result = self.cli(*self.publication_command(
            request, self.capture(request, findings=["High", "Medium"]), blocker / "receipt.json"), check=False)
        self.assertNotEqual(result.returncode, 0)
        before = self.state.read_bytes()
        self.assertNotEqual(self.accept(later, check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        self.assert_unpublished_result_stops(target, request, ["High", "Medium"])
        self.assertEqual(STATE_MODULE.cloud_usage(self.payload())["formal_reviews"], 2)

    def test_pending_history_rejects_failure_and_changed_or_missing_observations(self):
        target = self.ready_target()
        request = self.reserve("history-publication", "review")
        blocker = self.f.base / "receipt-parent-is-file"
        blocker.write_text("real receipt I/O failure\n")
        self.assertNotEqual(self.cli(*self.publication_command(
            request, self.capture(request, findings=["High"]), blocker / "receipt.json"), check=False).returncode, 0)
        pending = self.payload()
        for kind in ("cloud_failed", "cloud_reserved"):
            forged = json.loads(json.dumps(pending))
            event = STATE_MODULE.empty_execution_event(forged, event_id="forged-" + kind, event_type=kind)
            if kind == "cloud_failed":
                event["cloud_evidence"] = {"request_id": request["request_id"], "reason": "crash"}
            else:
                # Keep the new reservation complete and within its remaining
                # budget, so the pending-result guard is the refused predicate.
                reservation = json.loads(json.dumps(STATE_MODULE.cloud_reservation(
                    forged, request["request_id"])))
                reservation["request_id"] = "forged-next"
                reservation["request"]["request_id"] = "forged-next"
                reservation["request"]["review_round"] = 2
                event["cloud_evidence"] = reservation
            with self.assertRaisesRegex(STATE_MODULE.StateError, "unpublished cloud result"):
                STATE_MODULE.cloud_append(forged, event)
        self.assert_unpublished_result_stops(target, request, ["High"])

    def test_completed_results_retain_observation_and_count_formal_review_once(self):
        target = self.ready_target()
        self.accept(self.reserve("completed-observation", "review"))
        state = self.payload()
        self.assertEqual(STATE_MODULE.formal_review_count(state), 1)
        self.assertEqual(STATE_MODULE.cloud_usage(state)["formal_reviews"], 1)
        observed = [e for e in state["events"] if e["event_type"] == "cloud_result_observed"]
        finalized = [e for e in state["events"] if e["event_type"] in {"parent_review", "review_route_checked"}]
        self.assertEqual(len(observed), 2)
        for event in finalized:
            matches = [o for o in observed if o["cloud_evidence"]["request_id"] == event["cloud_evidence"]["request_id"]]
            self.assertEqual(matches[0]["cloud_evidence"], event["cloud_evidence"])
            self.assertLess(matches[0]["sequence"], event["sequence"])
        # A rehashed history cannot remove the old observation or change its
        # full receipt to let the exact same finalization assert clear instead.
        for change in ("remove", "severity"):
            forged = json.loads(json.dumps(state))
            index = next(i for i,e in enumerate(forged["events"]) if e["event_type"] == "cloud_result_observed"
                         and e["cloud_evidence"]["request_id"] == "completed-observation")
            if change == "remove":
                forged["events"].pop(index)
            else:
                receipt = forged["events"][index]["cloud_evidence"]
                receipt["finding_severities"] = ["High"]
                receipt["findings"] = [{"severity":"High", "reason_code":"acceptance_unmet",
                                        "text":"synthetic retained blocking finding", "evidence_digest":digest("retained high")}]
            previous = forged["genesis_digest"]
            for i,event in enumerate(forged["events"],1):
                event["sequence"] = i
                event["previous_event_digest"] = previous
                event["event_digest"] = canonical_digest({k:v for k,v in event.items() if k != "event_digest"})
                previous = event["event_digest"]
            forged["event_chain_digest"] = previous
            with self.assertRaisesRegex(STATE_MODULE.StateError, "retained observation"):
                STATE_MODULE.validate_state(forged)
        self.validation(target, "authoritative_validation")
        self.cli("check", self.state, "--run-id", "cloud-run", "--operation", "completion",
                 "--lifecycle-state", self.lifecycle)

    def test_native_schema_refuses_cloud_observation_event(self):
        native = json.loads(self.f.state.read_text())
        event = STATE_MODULE.empty_execution_event(native, event_id="native-observation", event_type="cloud_result_observed")
        with self.assertRaisesRegex(STATE_MODULE.StateError, "native run cannot contain cloud events"):
            STATE_MODULE.cloud_append(native, event)



class FiniteCloudAdditionTest(unittest.TestCase):
    """Offline425 history; public captures are synthetic, never service proof."""

    PLAN = "docs/plan/active/425-finite-fixture.md"
    RUN = "fixture425-epoch1"

    def setUp(self):
        self.c = DelegatedCloudReviewTest()
        self.c.setUp()
        self.addCleanup(self.c.doCleanups)
        self.base, self.repository = self.c.f.base, self.c.f.repo
        self.git("branch", "-m", "dev")
        with (self.repository / ".git/info/exclude").open("a") as handle:
            handle.write("__pycache__/\n*.pyc\n.agent-artifacts/\n")
        self.worktree = self.base / "managed" / "425-finite-fixture"
        self.worktree.parent.mkdir(mode=0o700)
        self.owner_id = "finite-fixture-owner"
        self.source = self.base / "425-old-source.json"
        self.destination = self.base / "425-working.json"
        self.life = self.base / "425-working-life.json"
        self.plan = self.repository / self.PLAN
        scope = STATE_MODULE.CLOUD_ADDITION_PRODUCT_PATHS
        self.plan.write_text(
            "status: in_progress\nprimary_invariant: one invariant\n"
            "write_scope:\n" + "".join("  - " + p + "\n" for p in scope)
            + "required_specs:\n  - AGENTS.md\n"
            "focused_validation:\n  - true\n"
            "validation:\n  - true\n  - git diff --check\n"
            "acceptance:\n  - Retain the fixture requirement.\n"
            "checked_summary_ja: 有限追加の試験\n"
            "\n## Tasks\n\n- [x] Bounded offline fixture.\n"
            "\n## Validation Notes\n\n- Original historical note.\n"
        )
        (self.repository / "docs/plan/plan.md").write_text("# Active Plan\n\nid\tpath\tstatus\n001\tdocs/plan/active/001-test.md\tin_progress\n425\t" + self.PLAN + "\tin_progress\n")
        (self.repository / "docs/plan/checked.md").write_text("# Checked Plan Index\n\nid\tpath\n")
        for path in scope:
            if path == "scripts/project_workflow/agent_eval_models.py":
                continue  # The original425 source lacks this product module.
            target = self.repository / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("original fixture product\n")
            target.chmod(0o755 if path in {"scripts/agent-eval.py", "scripts/check-copier-template.py"} else 0o644)
        self.c.f.plan.write_text(self.c.f.plan.read_text().replace(
            "write_scope:\n  - allowed.txt\n", "write_scope:\n  - allowed.txt\n"
            "  - scripts/plan-execution-state.py\n"
            "  - template/.project-agent-workflow/scripts/plan-execution-state.py\n"))
        self.c.f.plan.write_text(self.c.f.plan.read_text() + "\n## Validation Notes\n\n- Bounded offline control validation.\n")
        for path in STATE_MODULE.CLOUD_ADDITION_CONTROL_PATHS:
            target = self.repository / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / path, target)
        for path in ("references/orchestration.md", "docs/agent/SPEC_PLAN_WORKFLOW.md",
                     "scripts/complete-plan.sh", "scripts/finalize-active-plan.sh"):
            target = self.repository / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / path, target)
        # Synthetic previously accepted code version. The marker makes the
        # reviewed adoption a real Git delta without requiring source history
        # in a shallow checkout. This proves ledger geometry and binding,
        # never provenance of a production b525 controller release.
        old = STATE_SCRIPT.read_bytes() + b"\n# Synthetic previous offline controller version.\n"
        (self.repository / "scripts/plan-execution-state.py").write_bytes(old)
        (self.repository / "template/.project-agent-workflow/scripts/plan-execution-state.py").write_bytes(old)
        hook = self.repository / ".githooks/pre-commit"
        hook.parent.mkdir()
        hook.write_text("#!/bin/sh\nexit 0\n")
        hook.chmod(0o755)
        self.git("add", ".")
        self.git("commit", "-qm", "historical425 and adopted control baseline")
        self.old_head = self.git("rev-parse", "HEAD").stdout.strip()
        self.old_plan = self.plan.read_bytes()
        self.c.head = self.old_head
        self.c.owner.update(source_head=self.old_head, plan_digest=digest(self.c.f.plan.read_bytes()),
            scope_digest=canonical_digest(["allowed.txt", "scripts/plan-execution-state.py",
                "template/.project-agent-workflow/scripts/plan-execution-state.py"]))
        self.c.owner_path = self.c.file("control-owner.json", self.c.owner)
        self.c.state = self.base / "accepted-control-state.json"
        self.c.lifecycle = self.base / "accepted-control-life.json"
        control_report = json.loads(self.manager("prepare", "docs/plan/active/001-test.md", "--owner-id", self.owner_id,
            "--allowed-root", self.worktree.parent).stdout)
        control_worktree = Path(control_report["worktree"])
        self.addCleanup(self.retire, "docs/plan/active/001-test.md")
        self.c.f.repo = control_worktree
        self.c.init_cloud()
        self.c.route()
        (control_worktree / "allowed.txt").write_text("independently reviewed control target\n")
        for path in ("scripts/plan-execution-state.py", "template/.project-agent-workflow/scripts/plan-execution-state.py"):
            (control_worktree / path).write_bytes(STATE_SCRIPT.read_bytes())
        self.control_target = self.prepare_target(self.c.state, "cloud-run", self.c.lifecycle, self.c.owner)
        self.c.accept(self.c.reserve("control-final", "review"))
        self.c.validation(self.control_target, "authoritative_validation")
        self.control_snapshot = self.c.file("accepted-control-snapshot.json", self.c.payload())
        self.c.cli("check", self.c.state, "--run-id", "cloud-run", "--operation", "completion", "--lifecycle-state", self.c.lifecycle)
        self.lifecycle_scripts("docs/plan/active/001-test.md", control_worktree)
        self.git("add", ".", cwd=control_worktree)
        self.git("commit", "-qm", "independently accepted offline control", cwd=control_worktree)
        self.control_commit = self.git("rev-parse", "HEAD", cwd=control_worktree).stdout.strip()
        self.manager("publish", "docs/plan/active/001-test.md", "--owner-id", self.owner_id, "--allowed-root", self.worktree.parent,
                     "--accepted-commit", self.control_commit)
        self.c.f.repo = self.repository
        # Build the frozen expired epoch1 input as an offline fixture. Its
        # geometry is the original epoch, inherited2/1 plus one failed route.
        source = json.loads(self.control_snapshot.read_text())
        source.update(plan_path=self.PLAN, plan_digest=digest(self.old_plan), source_head=self.old_head,
                      candidate_lifecycle_identity_digest=STATE_MODULE.lifecycle_identity_digest(self.RUN, self.base / "missing-old-life.json"),
                      run_id=self.RUN, cloud_prior_usage={"task_creations": 2, "formal_reviews": 1}, events=[])
        self.old_owner = {**self.c.owner, "plan_digest": source["plan_digest"], "source_head": self.old_head,
            "scope_digest": canonical_digest(list(scope)), "budget": {"task_creations": 4, "formal_reviews": 2,
            "deadline_unix_s": 1, "monetary_hardcap_required": False}}
        source["cloud_owner"] = self.old_owner
        source["cloud_owner_digest"] = canonical_digest(self.old_owner)
        source["cloud_reviewer_registry"] = STATE_MODULE.reviewer_registry_reference(STATE_MODULE.read_reviewer_registry(self.c.f.registry))
        source.update(STATE_MODULE.derive_summary([]))
        source["last_monotonic_ns"] = 0
        source["genesis_digest"] = STATE_MODULE.state_genesis_digest(source)
        source["event_chain_digest"] = source["genesis_digest"]
        registry = STATE_MODULE.read_continuation_registry(self.c.f.continuation_registry)
        predecessor = {"predecessor_run_id": "fixture425-epoch0", "predecessor_state_digest": digest("old425 bytes"),
                       "predecessor_event_chain_digest": digest("old425 leaf")}
        claim = STATE_MODULE.consume_continuation_authorization(self.c.f.continuation_registry,
            plan_digest=source["plan_digest"], predecessor_state_digest=predecessor["predecessor_state_digest"],
            predecessor_run_id=predecessor["predecessor_run_id"], predecessor_genesis_digest=digest("old425 genesis"),
            predecessor_event_chain_digest=predecessor["predecessor_event_chain_digest"], authorization_digest=digest("old425 continuation"),
            child_run_id=self.RUN, child_state_path_digest=STATE_MODULE.continuation_state_path_digest(self.source),
            child_genesis_digest=source["genesis_digest"], expected_registry_identity_digest=registry["identity_digest"])
        event = STATE_MODULE.empty_execution_event(source, event_id="old-epoch", event_type="execution_epoch_started")
        event["execution_epoch"] = {"schema_version": 1, "epoch": 1, "predecessor_review_count": 1,
            "cumulative_review_limit": 4, "owner_authorization_digest": digest("old425 continuation"),
            "continuation_registry_identity_digest": registry["identity_digest"], "continuation_registry_event_digest": claim,
            **predecessor}
        STATE_MODULE.cloud_append(source, event)
        packet = STATE_MODULE.review_route_probe_packet(source)
        request = {"review_mode": "delegated_cloud", "owner_selection_digest": source["cloud_owner_digest"],
            "execution_genesis_digest": source["genesis_digest"], "request_id": "old-invalid-route", "purpose": "route",
            "plan_digest": source["plan_digest"], "source_head": source["source_head"], "scope_digest": self.old_owner["scope_digest"],
            "review_target_digest": canonical_digest(packet), "packet_digest": canonical_digest(packet), "preflight_digest": "",
            "review_round": 1, "worker_receipt_digests": [], "applicable_specification_digests": []}
        event = STATE_MODULE.empty_execution_event(source, event_id="old-reserve", event_type="cloud_reserved")
        event["cloud_evidence"] = {"schema_version": 1, "request_id": "old-invalid-route", "purpose": "route",
                                   "reserved_unix_ns": 1, "request": request}
        STATE_MODULE.cloud_append(source, event)
        event = STATE_MODULE.empty_execution_event(source, event_id="old-source-invalid", event_type="cloud_failed")
        event["cloud_evidence"] = {"request_id": "old-invalid-route", "reason": "source_invalid"}
        STATE_MODULE.cloud_append(source, event)
        self.c.file(self.source.name, source)
        self.original_source = self.source.read_bytes()
        self.plan.write_text(self.plan.read_text().replace("status: in_progress", "status: deferred")
                             + "- Deferred without changing the original requirement.\n")
        self.git("add", ".")
        self.git("commit", "-qm", "deferred425 lifecycle")
        # Activation is separately published through the unchanged manager.
        report = json.loads(self.manager("prepare", "--direct-task", "fixture425-activation", "--purpose", "offline activation",
            "--owner-id", self.owner_id, "--allowed-root", self.worktree.parent).stdout)
        activation = Path(report["worktree"])
        self.addCleanup(self.retire, "--direct-task", "fixture425-activation")
        active_plan = activation / self.PLAN
        active_plan.write_text(active_plan.read_text().replace("status: deferred", "status: in_progress")
                               + "- Explicit offline activation.\n")
        self.git("add", ".", cwd=activation)
        self.git("commit", "-qm", "activate offline425", cwd=activation)
        self.manager("publish", "--direct-task", "fixture425-activation", "--owner-id", self.owner_id,
                     "--allowed-root", self.worktree.parent)
        report = json.loads(self.manager("prepare", self.PLAN, "--owner-id", self.owner_id,
                                        "--allowed-root", self.worktree.parent, "--worktree", self.worktree).stdout)
        self.addCleanup(self.retire, self.PLAN)
        self.current_head = self.git("rev-parse", "HEAD", cwd=self.worktree).stdout.strip()
        self.new_owner = {**self.old_owner, "owner_quotation": "Synthetic owner permits425 creation5/formal2, one route, one correction and two full cycles.",
            "approval_source": canonical_digest({"source_thread": "offline-owner", "message_id": "one-approval"}),
            "source_head": self.current_head, "plan_digest": digest((self.worktree / self.PLAN).read_bytes()),
            "budget": {"task_creations": 5, "formal_reviews": 2, "deadline_unix_s": int(time.time()) + 600,
                       "monetary_hardcap_required": False}}
        self.proof = {"schema_version": 1, "record_type": "owner_finite_cloud_addition",
            "approval_identity": {"source_thread": "offline-owner", "message_id": "one-approval"},
            "owner_quotation": self.new_owner["owner_quotation"], "source_path": str(self.source),
            "source_digest": digest(self.original_source), "source_leaf": source["event_chain_digest"],
            "source_owner_digest": source["cloud_owner_digest"], "source_genesis_digest": source["genesis_digest"],
            "destination": str(self.destination), "lifecycle_path": str(self.life), "managed_owner": self.owner_id,
            "continuation_registry": str(self.c.f.continuation_registry), "reviewer_registry": str(self.c.f.registry),
            "registry_identity": registry["identity_digest"], "reviewer_reference": source["cloud_reviewer_registry"],
            "accepted_control": {"commit": self.control_commit, "state_path": str(self.control_snapshot),
                                  "state_digest": digest(self.control_snapshot.read_bytes()), "source_ref": "refs/heads/dev"},
            "binding": {"source_head": self.current_head, "plan_digest": self.new_owner["plan_digest"],
                        "candidate_lifecycle_identity_digest": STATE_MODULE.lifecycle_identity_digest(self.RUN, self.life)},
            "owner_selection": self.new_owner, "ordinary_corrections": 1, "validation_cycles": 2, "event_id": "admit-one", "worktree_path": str(self.worktree),
            "file_identities": {key: {"device": Path(path).stat().st_dev, "inode": Path(path).stat().st_ino}
                for key, path in (("source_path", self.source), ("continuation_registry", self.c.f.continuation_registry),
                                  ("reviewer_registry", self.c.f.registry))}}
        self.approval = self.c.file("finite-approval.json", self.proof)
        self.c.f.repo = self.worktree

    def git(self, *args, cwd=None):
        return subprocess.run(["git", *map(str, args)], cwd=cwd or self.repository, check=True, capture_output=True, text=True)

    def manager(self, *args, check=True):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/manage-plan-worktrees.py"), *map(str, args)],
                                cwd=self.repository, capture_output=True, text=True)
        if check:
            detail = result.stderr
            if result.returncode and self.c.f.repo.exists():
                detail += subprocess.run(["git", "status", "--porcelain"], cwd=self.c.f.repo, capture_output=True, text=True).stdout
            self.assertEqual(result.returncode, 0, detail)
        return result

    def lifecycle_scripts(self, plan, worktree):
        for script in ("scripts/complete-plan.sh", "scripts/finalize-active-plan.sh"):
            result = subprocess.run(["sh", script, plan], cwd=worktree, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def retire(self, *args):
        self.manager("retire", *args, "--owner-id", self.owner_id, "--allowed-root", self.worktree.parent, "--stopped", check=False)

    def admit(self, check=True):
        return self.c.cli("cloud-admit-addition", self.destination, "--source-state", self.source,
            "--approval", self.approval, "--run-id", self.RUN, "--event-id", "admit-one", check=check)

    def prepare_target(self, state, run, life, owner):
        with chdir(self.c.f.repo):
            value = STATE_MODULE.read_state(state)
            target, identity, _ = STATE_MODULE.parent_direct_review_identity(value)
        evidence = self.c.file("finite-preflight.json", {"schema_version": 1, "plan_digest": owner["plan_digest"],
            "review_target_digest": target, "review_identity_digest": identity,
            "applicable_specification_digests": owner["specification_digests"],
            "cases": [{"id": "offline-refusal-boundaries", "result": "passed", "evidence_digest": digest("offline adversarial cases")}]})
        self.c.cli("preflight", state, "--run-id", run, "--event-id", "fixture-preflight",
            "--implementation-mode", "parent_direct", "--lifecycle-state", life, "--preflight-evidence", evidence)
        self.validation(state, run, life, owner, target, "focused_validation", "fixture-focused")
        return target

    def validation(self, state, run, life, owner, target, stage, event, status=0):
        stamp = time.time_ns()
        evidence = self.c.file("finite-" + event + ".json", {"review_mode": "delegated_cloud", "owner_selection_digest": canonical_digest(owner),
            "stage": stage, "review_target_digest": target, "started_unix_ns": stamp, "finished_unix_ns": stamp,
            "commands": [{"command": command, "exit_status": status, "output_digest": digest("offline output")}
                for command in (["true"] if stage == "focused_validation" or status else ["true", "git diff --check"])]})
        return self.c.cli("cloud-validation", state, "--run-id", run, "--event-id", event, "--lifecycle-state", life, "--evidence", evidence)

    def reserve(self, identifier, purpose="route", check=True):
        result = self.c.cli("cloud-reserve", self.destination, "--run-id", self.RUN, "--event-id", identifier,
            "--request-id", identifier, "--purpose", purpose, "--lifecycle-state", self.life, check=check)
        return json.loads(result.stdout.removeprefix(STATE_MODULE.CLOUD_REQUEST_PREFIX)) if check else result

    def accept(self, request):
        self.c.owner = self.new_owner
        capture = self.c.file(request["request_id"] + "-capture.json", self.c.capture(request))
        self.c.cli("cloud-result", self.destination, "--run-id", self.RUN, "--event-id", request["request_id"] + "-result",
            "--request-id", request["request_id"], "--capture", capture, "--output-receipt", self.base / (request["request_id"] + "-receipt.json"),
            "--reviewer-registry", self.c.f.registry, "--lifecycle-state", self.life)

    def test_real_cli_admits_preserves_and_normally_publishes425(self):
        self.admit()
        admitted = json.loads(self.destination.read_text())
        old = json.loads(self.original_source)
        self.assertEqual(admitted["events"][:3], old["events"])
        for key in ("genesis_digest", "cloud_owner", "cloud_owner_digest", "cloud_prior_usage", "source_head", "plan_digest"):
            self.assertEqual(admitted[key], old[key])
        self.assertEqual(STATE_MODULE.cloud_usage(admitted), {"task_creations": 3, "formal_reviews": 1})
        self.assertEqual(self.source.read_bytes(), self.original_source)
        self.assertFalse((self.base / "missing-old-life.json").exists())
        self.accept(self.reserve("replacement-route"))
        (self.worktree / "scripts/agent-eval.py").write_text("corrected offline product\n")
        target = self.prepare_target(self.destination, self.RUN, self.life, self.new_owner)
        self.accept(self.reserve("final-formal", "review"))
        self.validation(self.destination, self.RUN, self.life, self.new_owner, target, "authoritative_validation", "full-validation")
        self.c.cli("check", self.destination, "--run-id", self.RUN, "--operation", "completion", "--lifecycle-state", self.life)
        final = json.loads(self.destination.read_text())
        self.assertEqual(STATE_MODULE.cloud_usage(final), {"task_creations": 5, "formal_reviews": 2})
        self.assertNotEqual(self.reserve("forbidden-sixth", check=False).returncode, 0)
        self.assertEqual(self.source.read_bytes(), self.original_source)
        self.lifecycle_scripts(self.PLAN, self.worktree)
        self.git("add", ".", cwd=self.worktree)
        self.git("commit", "-qm", "accepted offline425 product", cwd=self.worktree)
        commit = self.git("rev-parse", "HEAD", cwd=self.worktree).stdout.strip()
        self.manager("publish", self.PLAN, "--owner-id", self.owner_id, "--allowed-root", self.worktree.parent, "--accepted-commit", commit)
        self.assertFalse(self.worktree.exists())
        self.assertEqual(self.git("rev-parse", "HEAD").stdout.strip(), commit)
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_checkpoint_issues_claims_and_consumes_prospective_binding(self):
        self.admit()
        self.accept(self.reserve("checkpoint-route"))
        (self.worktree / "scripts/agent-eval.py").write_text("checkpoint offline product\n")
        target = self.prepare_target(self.destination, self.RUN, self.life, self.new_owner)
        self.accept(self.reserve("checkpoint-formal", "review"))
        self.validation(self.destination, self.RUN, self.life, self.new_owner, target,
                        "authoritative_validation", "checkpoint-full")
        self.git("add", "scripts/agent-eval.py", cwd=self.worktree)
        self.git("commit", "-qm", "offline checkpoint product", cwd=self.worktree)
        checkpoint = self.base / "finite-checkpoint.json"
        self.c.cli("checkpoint", self.destination, "--run-id", self.RUN, "--output", checkpoint,
                   "--boundary", "checked", "--review-receipt", self.base / "checkpoint-formal-receipt.json",
                   "--reviewer-registry", self.c.f.registry)
        payload = STATE_MODULE.read_session_checkpoint(checkpoint)
        old = json.loads(self.original_source)
        self.assertEqual(payload["plan_digest"], self.new_owner["plan_digest"])
        self.assertNotEqual(payload["plan_digest"], old["plan_digest"])
        self.assertEqual(payload["owner_selection_digest"], canonical_digest(self.new_owner))
        self.assertNotEqual(payload["owner_selection_digest"], old["cloud_owner_digest"])
        self.c.cli("verify-checkpoint", checkpoint, "--state", self.destination)
        changed = json.loads(json.dumps(payload))
        changed["owner_selection_digest"] = old["cloud_owner_digest"]
        changed["checkpoint_digest"] = STATE_MODULE.checkpoint_payload_digest(changed)
        wrong = self.c.file("old-owner-checkpoint.json", changed)
        before = self.destination.read_bytes()
        self.assertNotEqual(self.c.cli("verify-checkpoint", wrong, "--state", self.destination, check=False).returncode, 0)
        self.assertEqual(self.destination.read_bytes(), before)
        child = {"run_id": "finite-child", "plan_path": "docs/plan/active/002-child.md",
                 "plan_digest": digest("child plan"), "source_head": self.git("rev-parse", "HEAD", cwd=self.worktree).stdout.strip(),
                 "primary_invariant_digest": digest("child invariant"), "genesis_digest": digest("child genesis"),
                 "review_mode": "delegated_cloud", "cloud_owner": self.new_owner,
                 "cloud_owner_digest": canonical_digest(self.new_owner)}
        with chdir(self.worktree):
            STATE_MODULE.claim_session_checkpoint(checkpoint, self.destination, child,
                {"status": "not_observed", "digest": None}, self.c.f.registry)
            STATE_MODULE.require_claimed_session_checkpoint(payload, self.destination, child)
            before = self.destination.read_bytes()
            other = {**child, "run_id": "another-child", "genesis_digest": digest("another genesis")}
            with self.assertRaisesRegex(STATE_MODULE.StateError, "already claimed"):
                STATE_MODULE.claim_session_checkpoint(checkpoint, self.destination, other,
                    {"status": "not_observed", "digest": None}, self.c.f.registry)
        self.assertEqual(self.destination.read_bytes(), before)
        self.assertEqual(self.source.read_bytes(), self.original_source)

    def snapshot(self):
        return (self.source.read_bytes(), self.c.f.continuation_registry.read_bytes(), self.c.f.registry.read_bytes())

    def assert_refusal_preserves(self):
        before = self.snapshot()
        result = self.admit(check=False)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.destination.exists())
        self.assertFalse(self.life.exists())
        return result

    def write_approval(self, value=None):
        self.c.file(self.approval.name, value or self.proof)

    def test_finite_owner_limits_and_bindings_refuse_before_claim(self):
        variants = [
            ("creation credit", lambda p: p["owner_selection"]["budget"].update(task_creations=4)),
            ("creation expansion", lambda p: p["owner_selection"]["budget"].update(task_creations=6)),
            ("quality expansion", lambda p: p["owner_selection"]["budget"].update(formal_reviews=3)),
            ("expiry", lambda p: p["owner_selection"]["budget"].update(deadline_unix_s=1)),
            ("mode", lambda p: p["owner_selection"].update(review_mode="native")),
            ("scope", lambda p: p["owner_selection"].update(scope_digest=digest("broader scope"))),
            ("model", lambda p: p["owner_selection"].update(requested_model="different")),
            ("owner", lambda p: p.update(managed_owner="foreign-owner")),
            ("genesis", lambda p: p.update(source_genesis_digest=digest("other genesis"))),
            ("leaf", lambda p: p.update(source_leaf=digest("other leaf"))),
            ("source bytes", lambda p: p.update(source_digest=digest("other bytes"))),
            ("correction expansion", lambda p: p.update(ordinary_corrections=2)),
            ("full cycle expansion", lambda p: p.update(validation_cycles=3)),
            ("approval substitution", lambda p: p.update(approval_identity={"source_thread": "other", "message_id": "other"})),
        ]
        for label, mutate in variants:
            with self.subTest(label=label):
                value = json.loads(json.dumps(self.proof))
                mutate(value)
                self.write_approval(value)
                self.assert_refusal_preserves()
        self.write_approval()

    def test_source_inside_repository_refuses_before_lock_creation(self):
        source = self.worktree / "scripts/agent-eval.py"
        value = json.loads(json.dumps(self.proof))
        value["source_path"] = str(source)
        self.write_approval(value)
        args = SimpleNamespace(state=str(self.destination), source_state=str(source),
                               approval=str(self.approval), run_id=self.RUN, event_id="admit-one")
        with chdir(self.worktree), mock.patch.object(STATE_MODULE, "with_lock",
                side_effect=AssertionError("source lock preceded private-source admission")) as lock:
            with self.assertRaisesRegex(STATE_MODULE.StateError, "outside the repository"):
                STATE_MODULE.admit_cloud_addition(args)
            lock.assert_not_called()
        self.assertFalse(source.with_name(source.name + ".lock").exists())
        self.assertEqual(self.source.read_bytes(), self.original_source)
        self.assertFalse(self.destination.exists())

    def test_unsafe_copies_links_replacement_and_truncated_registry(self):
        original = self.source.with_name("source-retained.json")
        self.source.rename(original)
        try:
            for label in ("copy", "symlink", "hardlink"):
                with self.subTest(label=label):
                    if label == "copy":
                        shutil.copy2(original, self.source)
                    elif label == "symlink":
                        self.source.symlink_to(original)
                    else:
                        os.link(original, self.source)
                    result = self.admit(check=False)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(self.destination.exists())
                    self.source.unlink()
        finally:
            original.rename(self.source)
        for path in (self.source, self.c.f.continuation_registry, self.c.f.registry):
            with self.subTest(path=str(path), case="unsafe mode"):
                path.chmod(0o644)
                self.assert_refusal_preserves()
                path.chmod(0o600)
            with self.subTest(path=str(path), case="same-byte inode substitution"):
                retained = path.with_name(path.name + "-retained")
                path.rename(retained)
                shutil.copy2(retained, path)
                self.assert_refusal_preserves()
                path.unlink()
                retained.rename(path)
        registry = self.c.f.continuation_registry
        raw = registry.read_bytes()
        registry.write_bytes(raw[:-1])
        self.assert_refusal_preserves()
        registry.write_bytes(raw)
        with chdir(self.worktree), mock.patch.object(STATE_MODULE.os, "geteuid", return_value=os.geteuid() + 1):
            with self.assertRaisesRegex(STATE_MODULE.StateError, "owned"):
                STATE_MODULE.addition_private_bytes(self.source, "foreign owner")

    def test_current_product_control_and_requirement_drift_refuse(self):
        target = self.worktree / "scripts/agent-eval.py"
        original = target.read_bytes()
        target.write_bytes(original + b"different product\n")
        self.assert_refusal_preserves()
        target.write_bytes(original)
        module = self.worktree / "scripts/project_workflow/agent_eval_models.py"
        module.write_text("unapproved new product\n")
        self.assert_refusal_preserves()
        module.unlink()
        for path in ("scripts/project_workflow/worktree_guard.py", "scripts/plan-execution-state.py"):
            file = self.worktree / path
            raw = file.read_bytes()
            file.write_bytes(raw + b"\n# unaccepted control change\n")
            self.assert_refusal_preserves()
            file.write_bytes(raw)
        plan = self.worktree / self.PLAN
        raw = plan.read_bytes()
        plan.write_bytes(raw.replace(b"Retain the fixture requirement.", b"Drop the fixture requirement."))
        self.assert_refusal_preserves()
        plan.write_bytes(raw)
        self.proof["accepted_control"]["commit"] = self.old_head
        self.write_approval()
        self.assert_refusal_preserves()

    def test_single_claim_replay_and_copied_working_ledger(self):
        self.admit()
        registry = self.c.f.continuation_registry.read_bytes()
        state = self.destination.read_bytes()
        self.admit()  # Exact idempotent observation grants no second increment.
        self.assertEqual(registry, self.c.f.continuation_registry.read_bytes())
        self.assertEqual(state, self.destination.read_bytes())
        altered = json.loads(json.dumps(self.proof))
        altered["owner_selection"]["budget"]["deadline_unix_s"] += 1
        self.write_approval(altered)
        self.assertNotEqual(self.admit(check=False).returncode, 0)
        self.assertEqual(registry, self.c.f.continuation_registry.read_bytes())
        copied = self.base / "copied-working.json"
        shutil.copy2(self.destination, copied)
        result = self.c.cli("cloud-reserve", copied, "--run-id", self.RUN, "--event-id", "fork-route",
            "--request-id", "fork-route", "--purpose", "route", "--lifecycle-state", self.life, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(state, copied.read_bytes())
        self.assertEqual(state, self.destination.read_bytes())

    def test_racing_distinct_destinations_have_one_claim_winner(self):
        alternate = json.loads(json.dumps(self.proof))
        alternate["destination"] = str(self.base / "alternate-working.json")
        alternate["lifecycle_path"] = str(self.base / "alternate-life.json")
        alternate["binding"]["candidate_lifecycle_identity_digest"] = STATE_MODULE.lifecycle_identity_digest(self.RUN, Path(alternate["lifecycle_path"]))
        alternate_file = self.c.file("alternate-approval.json", alternate)
        commands = [
            [sys.executable, str(STATE_SCRIPT), "cloud-admit-addition", dest, "--source-state", str(self.source),
             "--approval", approval, "--run-id", self.RUN, "--event-id", "admit-one"]
            for dest, approval in ((str(self.destination), str(self.approval)), (alternate["destination"], str(alternate_file)))]
        processes = [subprocess.Popen(command, cwd=self.worktree, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for command in commands]
        results = [process.communicate(timeout=30) for process in processes]
        self.assertEqual(sorted(process.returncode for process in processes), [0, 1], results)
        events = STATE_MODULE.read_continuation_registry(self.c.f.continuation_registry)["events"]
        self.assertEqual(sum(event["record_type"] == "cloud_addition_consumed" for event in events), 1)
        self.assertEqual(self.source.read_bytes(), self.original_source)

    def test_post_claim_crash_keeps_spent_binding_and_exact_recovery_only(self):
        append = STATE_MODULE.append_continuation_claim_locked
        def crash_after_claim(*args):
            append(*args)
            raise STATE_MODULE.StateError("injected post-claim crash")
        arguments = SimpleNamespace(state=str(self.destination), source_state=str(self.source), approval=str(self.approval),
                                    run_id=self.RUN, event_id="admit-one")
        with chdir(self.worktree), mock.patch.object(STATE_MODULE, "append_continuation_claim_locked", side_effect=crash_after_claim):
            with self.assertRaisesRegex(STATE_MODULE.StateError, "post-claim"):
                STATE_MODULE.admit_cloud_addition(arguments)
        self.assertFalse(self.destination.exists())
        claimed = self.c.f.continuation_registry.read_bytes()
        altered = json.loads(json.dumps(self.proof))
        altered["owner_selection"]["budget"]["deadline_unix_s"] += 1
        self.write_approval(altered)
        self.assert_refusal_preserves()
        self.assertEqual(claimed, self.c.f.continuation_registry.read_bytes())
        self.write_approval()
        self.admit()
        self.assertEqual(claimed, self.c.f.continuation_registry.read_bytes())
        self.assertEqual(STATE_MODULE.cloud_usage(json.loads(self.destination.read_text())), {"task_creations": 3, "formal_reviews": 1})

    def correction_proof(self):
        value = json.loads(self.destination.read_text())
        failed = [e for e in value["events"] if e["event_type"] in {"focused_validation", "authoritative_validation"}][-1]
        command = failed["cloud_evidence"]["commands"][-1]
        return {"admission_digest": STATE_MODULE.cloud_addition(value)["event_digest"],
            "failed_event_digest": failed["event_digest"], "operation_digest": canonical_digest(command["command"]),
            "observed_exit_status": command["exit_status"], "output_digest": command["output_digest"],
            "review_target_digest": failed["cloud_evidence"]["review_target_digest"], "cause": "The bounded offline fixture deliberately failed its declared check.",
            "invariant_digest": value["primary_invariant_digest"], "boundary_digest": canonical_digest({"binding": STATE_MODULE.execution_binding(value),
                "scope": list(STATE_MODULE.CLOUD_ADDITION_PRODUCT_PATHS)})}

    def correct(self, value=None, check=True):
        evidence = self.c.file("ordinary-cause.json", value or self.correction_proof())
        return self.c.cli("cloud-validation", self.destination, "--run-id", self.RUN, "--event-id", "ordinary-correction",
            "--lifecycle-state", self.life, "--evidence", evidence, "--ordinary-correction", check=check)

    def test_ordinary_focused_failure_retained_one_correction_and_fresh_review(self):
        self.admit()
        self.accept(self.reserve("replacement-route"))
        (self.worktree / "scripts/agent-eval.py").write_text("offline initial target\n")
        with chdir(self.worktree):
            target = STATE_MODULE.parent_direct_review_identity(STATE_MODULE.read_state(self.destination))[0]
        self.validation(self.destination, self.RUN, self.life, self.new_owner, target, "focused_validation", "failed-focused", status=1)
        failed = self.destination.read_bytes()
        cause = self.correction_proof()
        for key, value in (("cause", "unknown cause"), ("output_digest", digest("different output")),
                           ("boundary_digest", digest("different boundary")), ("observed_exit_status", 0)):
            variant = {**cause, key: value}
            self.assertNotEqual(self.correct(variant, check=False).returncode, 0)
            self.assertEqual(failed, self.destination.read_bytes())
        self.correct()
        (self.worktree / "scripts/agent-eval.py").write_text("offline corrected target\n")
        target = self.prepare_target(self.destination, self.RUN, self.life, self.new_owner)
        self.accept(self.reserve("final-formal", "review"))
        self.validation(self.destination, self.RUN, self.life, self.new_owner, target, "authoritative_validation", "corrected-full")
        self.c.cli("check", self.destination, "--run-id", self.RUN, "--operation", "completion", "--lifecycle-state", self.life)
        value = json.loads(self.destination.read_text())
        self.assertEqual(value["state"], "active")
        self.assertEqual(sum(e["event_type"] == "cloud_ordinary_correction" for e in value["events"]), 1)
        retained = [e for e in value["events"] if e["event_id"] == "failed-focused"]
        self.assertEqual(retained[0]["cloud_evidence"]["commands"][-1]["exit_status"], 1)

    def test_authoritative_failure_requires_one_cause_and_unchanged_full_rerun(self):
        self.admit()
        self.accept(self.reserve("replacement-route"))
        (self.worktree / "scripts/agent-eval.py").write_text("offline reviewed target\n")
        target = self.prepare_target(self.destination, self.RUN, self.life, self.new_owner)
        self.accept(self.reserve("final-formal", "review"))
        self.validation(self.destination, self.RUN, self.life, self.new_owner, target, "authoritative_validation", "failed-full", status=1)
        self.assertEqual(json.loads(self.destination.read_text())["state"], "diagnosis_required")
        self.correct()
        self.validation(self.destination, self.RUN, self.life, self.new_owner, target, "authoritative_validation", "full-rerun")
        self.c.cli("check", self.destination, "--run-id", self.RUN, "--operation", "completion", "--lifecycle-state", self.life)
        value = json.loads(self.destination.read_text())
        self.assertEqual(value["authoritative_validation_events"], 2)
        self.assertEqual(sum(e["event_type"] == "authoritative_failure" for e in value["events"]), 1)
        self.assertEqual(self.source.read_bytes(), self.original_source)
        self.assertNotEqual(self.correct(check=False).returncode, 0)

    def test_pending_review_and_changed_final_target_cannot_complete(self):
        self.admit()
        self.accept(self.reserve("replacement-route"))
        (self.worktree / "scripts/agent-eval.py").write_text("offline reviewed target\n")
        target = self.prepare_target(self.destination, self.RUN, self.life, self.new_owner)
        request = self.reserve("final-formal", "review")
        result = self.c.cli("check", self.destination, "--run-id", self.RUN, "--operation", "completion", "--lifecycle-state", self.life, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.accept(request)
        (self.worktree / "scripts/agent-eval.py").write_text("changed after the final formal slot\n")
        self.assertNotEqual(self.reserve("extra-quality", "review", check=False).returncode, 0)
        result = self.c.cli("check", self.destination, "--run-id", self.RUN, "--operation", "completion", "--lifecycle-state", self.life, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(STATE_MODULE.cloud_usage(json.loads(self.destination.read_text())), {"task_creations": 5, "formal_reviews": 2})

    def test_failed_replacement_route_has_no_second_route_or_refund(self):
        self.admit()
        self.reserve("only-replacement")
        self.c.cli("cloud-failure", self.destination, "--run-id", self.RUN, "--event-id", "replacement-failed",
            "--request-id", "only-replacement", "--reason", "source_invalid", "--lifecycle-state", self.life)
        self.assertNotEqual(self.reserve("second-replacement", check=False).returncode, 0)
        self.assertEqual(STATE_MODULE.cloud_usage(json.loads(self.destination.read_text())), {"task_creations": 4, "formal_reviews": 1})

    def test_expiry_and_foreign_execution_context_stop_live_use(self):
        self.admit()
        value = STATE_MODULE.read_state(self.destination)
        before = self.destination.read_bytes()
        args = SimpleNamespace(run_id=self.RUN, lifecycle_state=str(self.life), group_state=None, group_permit=None)
        with chdir(self.worktree), mock.patch.object(STATE_MODULE.time, "time", return_value=self.new_owner["budget"]["deadline_unix_s"] + 1):
            with self.assertRaisesRegex(STATE_MODULE.StateError, "expired"):
                STATE_MODULE.cloud_live(value, args)
        with chdir(self.repository):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.cloud_live(value, args)
        self.assertEqual(before, self.destination.read_bytes())

    def test_admitted_context_refuses_changed_runtime_controls(self):
        self.admit()
        file = self.worktree / "scripts/project_workflow/worktree_guard.py"
        original = file.read_bytes()
        file.write_bytes(original + b"\n# changed after admission\n")
        before = self.destination.read_bytes()
        self.assertNotEqual(self.reserve("unaccepted-runtime", check=False).returncode, 0)
        self.assertEqual(before, self.destination.read_bytes())
        file.write_bytes(original)
        target = self.worktree / "scripts/agent-eval.py"
        original_mode = target.stat().st_mode
        target.chmod(0o644)
        # Product edits are permitted after admission but are included in its
        # exact target; this mode change cannot alter the adopted controller.
        self.accept(self.reserve("replacement-route"))
        target.chmod(original_mode & 0o777)

    def test_high_result_stays_stopped_and_cannot_be_corrected_as_validation(self):
        self.admit()
        self.accept(self.reserve("replacement-route"))
        (self.worktree / "scripts/agent-eval.py").write_text("offline reviewed target\n")
        self.prepare_target(self.destination, self.RUN, self.life, self.new_owner)
        request = self.reserve("final-formal", "review")
        self.c.owner = self.new_owner
        capture = self.c.file("high-capture.json", self.c.capture(request, findings=["High"]))
        self.c.cli("cloud-result", self.destination, "--run-id", self.RUN, "--event-id", "final-high",
            "--request-id", request["request_id"], "--capture", capture,
            "--output-receipt", self.base / "high-receipt.json", "--reviewer-registry", self.c.f.registry,
            "--lifecycle-state", self.life)
        before = self.destination.read_bytes()
        self.assertEqual(json.loads(before)["state"], "descope_pending")
        self.assertNotEqual(self.correct(check=False).returncode, 0)
        self.assertNotEqual(self.reserve("after-high", "review", check=False).returncode, 0)
        self.assertEqual(before, self.destination.read_bytes())

class NecessityExecutionTest(unittest.TestCase):
    """Disposable offline receipts exercise admission; they prove no service invocation."""

    def setUp(self):
        self.f = PlanExecutionStateTest()
        self.f.setUp()
        self.repo, self.base = self.f.repo, self.f.base
        self.state = self.base / "necessity.json"
        self.lifecycle = self.base / "necessity-lifecycle.json"
        self.run_id = "necessity-fixture"
        self.driver = STATE_SCRIPT
        self.serial = 0

    def tearDown(self):
        self.f.tearDown()

    def cli(self, *arguments, check=True, timeout=None):
        result = subprocess.run([sys.executable, str(self.driver), *map(str, arguments)],
                                cwd=self.repo, text=True, capture_output=True, timeout=timeout)
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def seed_legacy_repair_control(self, scripts):
        """An executable offline compatibility baseline, not a released-version claim."""
        fixture_api = load_state_module(scripts / "plan-execution-state.py")
        helper = next(path for _relative, path in fixture_api.necessity_control_paths(self.repo)
                      if path.name == "repair_validation.py")
        replacements = {
            scripts / "restructure-plan.py": ("validate_schema_three_spec", "operation in REPAIR_OPERATIONS",
                                              "RestructureError", "Published fixture control does not support repair metadata yet"),
            helper: ("verify_transition", "reference is None", "api.StateError",
                     "changed controller policy has no explicit corrected-repair transition"),
        }
        for path, (function, condition, error_type, message) in replacements.items():
            tree = ast.parse(path.read_bytes())
            selected = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == function)
            branch = next(node for node in selected.body if isinstance(node, ast.If) and ast.unparse(node.test) == condition)
            branch.body = ast.parse(f"raise {error_type}({message!r})").body
            path.write_text(ast.unparse(ast.fix_missing_locations(tree)) + "\n")

    def setup_policy(self, *, generated=False, owner=True, adopted=True, validation=None, single=False,
                     legacy_repair_control=False):
        self.f.child_plan.write_text(self.f.child_plan.read_text().replace("status: in_progress", "status: deferred"))
        (self.repo / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n001\tdocs/plan/active/001-test.md\tin_progress\n"
            "002\tdocs/plan/active/002-child.md\tdeferred\n")
        self.f.child_plan.write_text(self.f.child_plan.read_text().replace(
            "context_files:\n  - AGENTS.md\n", "context_files:\n  - AGENTS.md\n  -  docs/plan/active/001-test.md\n"))
        if single:
            self.f.child_plan.unlink()
            (self.repo / "docs/plan/plan.md").write_text(
                "# Active Plan\n\nid\tpath\tstatus\n001\tdocs/plan/active/001-test.md\tin_progress\n")
        self.f.plan.write_text(self.f.plan.read_text().replace("validation:\n", "focused_validation:\n  - true\nvalidation:\n"))
        self.validation_commands = validation or ["true", "git diff --check"]
        if validation:
            self.f.plan.write_text(self.f.plan.read_text().replace("validation:\n  - true\n  - git diff --check\n",
                "validation:\n" + "".join("  - " + command + "\n" for command in validation)))
        self.f.plan.write_text(self.f.plan.read_text() + "\n## Tasks\n\n- [ ] implement\n\n## Validation Notes\n\n")
        (self.repo / "docs/plan/checked.md").write_text("# Checked Plan Index\n\nid\tpath\n")
        (self.repo / ".git/info/exclude").write_text(".agent-logs/\n.agent-artifacts/\n")
        for name in ("complete-plan.sh", "finalize-active-plan.sh", "parallel-plan-state.py"):
            destination = self.repo / "scripts" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2((INSTALLED_SCRIPTS or ROOT / "scripts") / name, destination)
        (self.repo / "docs/plan/replanned.md").write_text("# Replanned Plan Index\n\nid\tpath\tcontract\n")
        for name in ("SPEC_JAPANESE_TECH_WRITING.md", "SPEC_USER_COMMUNICATION.md", "SPEC_PLAN_WORKFLOW.md"):
            destination = self.repo / "docs/agent" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            source_specs = (INSTALLED_SCRIPTS.parent / "docs/agent" if INSTALLED_SCRIPTS else
                            ROOT / "template/.project-agent-workflow/docs/agent" if generated else ROOT / "docs/agent")
            shutil.copy2(source_specs / name, destination)
            if generated:
                managed_spec = self.repo / ".project-agent-workflow/docs/agent" / name
                managed_spec.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source_specs / name, managed_spec)
        if generated:
            prefix = ".project-agent-workflow/scripts/"
            shutil.copytree(INSTALLED_SCRIPTS or ROOT / "template" / prefix,
                            self.repo / prefix, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            self.driver = self.repo / prefix / "plan-execution-state.py"
            if INSTALLED_SCRIPTS:
                shutil.copytree(source_specs, self.repo / ".project-agent-workflow/docs/agent", dirs_exist_ok=True)
                shutil.copy2(INSTALLED_SCRIPTS.parent.parent / "docs/agent/PROJECT_POLICY.md",
                             self.repo / "docs/agent/PROJECT_POLICY.md")
            routing = self.repo / ".project-agent-workflow/docs/agent/spec-index.yaml"
            routing.parent.mkdir(parents=True, exist_ok=True)
            source_routing = INSTALLED_SCRIPTS.parent / "docs/agent/spec-index.yaml" if INSTALLED_SCRIPTS else ROOT / "docs/agent/spec-index.yaml"
            shutil.copy2(source_routing, routing)
            spec = importlib.util.spec_from_file_location("necessity_fixture_planlib", self.driver.with_name("planlib.py"))
            self.generated_planlib = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = self.generated_planlib
            with chdir(self.repo), mock.patch.object(sys, "dont_write_bytecode", True):
                spec.loader.exec_module(self.generated_planlib)
            for fixture_plan in (self.f.plan, self.f.child_plan):
                if not fixture_plan.exists():
                    continue
                text = fixture_plan.read_text().replace(
                    "task_types:\n  - template_workflow\n", "task_types:\n  - planning_docs\n")
                task_types = self.generated_planlib.parse_manifest_text(text)["task_types"]
                required = sorted({"AGENTS.md", *self.generated_planlib.required_specs_for(task_types, routing)})
                fixture_plan.write_text(text.replace("required_specs:\n  - AGENTS.md\n",
                    "required_specs:\n" + "".join("  - " + path + "\n" for path in required)))
        else:
            for relative, physical in STATE_MODULE.necessity_control_paths(self.repo):
                destination = self.repo / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative if relative.endswith("spec-index.yaml") else physical, destination)
            for relative in ("scripts/create-root-plan.py", "scripts/project_workflow/plan_authoring.py"):
                shutil.copy2(ROOT / relative, self.repo / relative)
        if legacy_repair_control:
            self.seed_legacy_repair_control(self.repo / (".project-agent-workflow/scripts" if generated else "scripts"))
        policy_source = (INSTALLED_SCRIPTS.parent.parent / "docs/agent/delegation-policy.json"
                         if INSTALLED_SCRIPTS else ROOT / "template/docs/agent/delegation-policy.json.jinja")
        self.policy = json.loads(policy_source.read_text())
        if owner:
            self.policy.update(owner_instruction="Use necessary independent review and correction without repetition ceilings in this offline fixture only.",
                               owner_source="offline test instruction; not operational adoption")
        self.policy_file = self.repo / "docs/agent/delegation-policy.json"
        self.policy_file.parent.mkdir(parents=True, exist_ok=True)
        self.policy_file.write_text(json.dumps(self.policy))
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Offline controller"], cwd=self.repo, check=True)
        control = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        if adopted:
            self.policy["controller_adoption_commit"] = control
            self.policy_file.write_text(json.dumps(self.policy))
            subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "Offline adoption"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()

    def initialize(self, *, check=True):
        return self.cli("init", self.state, "--run-id", self.run_id, "--plan", "docs/plan/active/001-test.md",
                        "--plan-digest", digest(self.f.plan.read_bytes()), "--source-head", self.source,
                        "--primary-invariant-digest", digest("one invariant"), "--lifecycle-state", self.lifecycle,
                        "--implementation-mode", "parent_direct", "--reviewer-registry", self.f.registry,
                        "--execution-policy", "docs/agent/delegation-policy.json",
                        "--execution-policy-commit", self.source, check=check)

    def snapshot(self):
        with chdir(self.repo):
            return STATE_MODULE.read_state(self.state)

    def file(self, label, value):
        path = self.base / (label + ".json")
        path.write_text(json.dumps(value))
        path.chmod(0o600)
        return path

    def record(self, kind, evidence=None, *, check=True):
        self.serial += 1
        arguments = ["record", self.state, "--run-id", self.run_id, "--event-id", f"event-{self.serial}",
                     "--event-type", kind, "--implementation-mode", "parent_direct", "--lifecycle-state", self.lifecycle]
        if evidence is not None:
            option = ("--validation-report" if kind in {"focused_validation", "authoritative_validation"}
                      else "--diagnosis-evidence-file" if kind == "failure_diagnosis"
                      else "--repair-evidence-file" if kind == "repair_classification" else "--continuation-evidence")
            arguments += [option, self.file(f"evidence-{self.serial}", evidence)]
        return self.cli(*arguments, check=check)

    def target(self):
        return digest(subprocess.check_output(["git", "diff", "--binary", "--full-index", self.source,
                                               "--", "allowed.txt"], cwd=self.repo))

    def route(self):
        state = self.snapshot()
        packet = STATE_MODULE.canonical_digest(STATE_MODULE.review_route_probe_packet(state))
        manifest = self.f.resource_manifest(self.run_id + "-route", session=self.run_id + "-route", review_packet_digest=packet)
        resources = json.loads(manifest.read_text())["resource_observations"]
        self.cli("review-route-check", self.state, "--run-id", self.run_id, "--event-id", "route",
                 "--probe-manifest", manifest, "--inheritance-evidence-digest", resources["evidence_digests"]["codex_hooks"])

    def assess(self, action="review", *, label=None, long=False, check=True):
        state = self.snapshot()
        work = state["current_work"]
        basis = work["failure"] or work["review"] or work["assessment"]
        label = label or f"observation-{self.serial}"
        evidence = {"basis_event_digest": basis["event_digest"] if basis else state["genesis_digest"],
                    "cause": "C" * 390 if long else "Observed retained cause " + label,
                    "strategy": "S" * 390 if long else "Inspect and resolve " + label,
                    "risk_evidence_digest": digest("risk:" + label), "progress_evidence_digest": digest("progress:" + label),
                    "next_action": action, "invariant_digest": state["primary_invariant_digest"],
                    "boundary_digest": canonical_digest({"plan": state["plan_digest"],
                        "policy": state["execution_policy"]["digest"], "invariant": state["primary_invariant_digest"]})}
        return self.record("continuation_assessed", evidence, check=check)

    def reserve_review(self):
        state = self.snapshot()
        target = self.target()
        identity = canonical_digest({"implementation_mode": "parent_direct", "source_head": self.source,
                                     "admitted_diff_digest": target})
        with chdir(self.repo):
            specifications = STATE_MODULE.applicable_specification_digests(state)
        preflight = self.file(f"preflight-{self.serial}", {"schema_version": 1, "plan_digest": state["plan_digest"],
            "review_target_digest": target, "review_identity_digest": identity,
            "applicable_specification_digests": specifications,
            "cases": [{"id": "target-boundary", "result": "passed", "evidence_digest": digest("observed preflight")}]})
        self.serial += 1
        self.cli("preflight", self.state, "--run-id", self.run_id, "--event-id", f"preflight-{self.serial}",
                 "--implementation-mode", "parent_direct", "--preflight-evidence", preflight, "--lifecycle-state", self.lifecycle)
        self.assess()
        state = self.snapshot()
        self.record("review_started", {"assessment_digest": state["current_work"]["assessment"]["event_digest"],
                                      "review_round": state["current_work"]["formal_reviews"] + 1})

    def receipt(self, findings=None, *, session=None):
        state = self.snapshot()
        round_value = state["current_work"]["formal_reviews"] + 1
        session = session or f"necessity-review-{round_value}"
        with chdir(self.repo):
            specifications = STATE_MODULE.applicable_specification_digests(state)
        packet = {"plan_digest": state["plan_digest"], "review_target_digest": self.target(),
                  "admitted_diff_digest": self.target(), "worker_receipt_digests": [],
                  "applicable_specification_digests": specifications,
                  "execution_genesis_digest": state["genesis_digest"],
                  "execution_policy_digest": state["execution_policy"]["digest"],
                  "review_reservation_digest": state["current_work"]["open_review"]["event_digest"]}
        packet_digest = canonical_digest(packet)
        manifest = self.f.resource_manifest(f"review-{self.serial}", session=session, review_packet_digest=packet_digest,
                                           final_message=verdict_message(findings))
        value = json.loads(manifest.read_text())
        value["plans"] = [state["plan_path"]]
        manifest.write_text(json.dumps(value))
        resources = json.loads(manifest.read_text())["resource_observations"]
        return self.file(f"receipt-{self.serial}", {"schema_version": 2, **packet, "packet_digest": packet_digest,
            "reviewer_session_digest": digest(session), "review_round": round_value,
            "inheritance_evidence": "observed", "inherited_turns": 0,
            "inheritance_evidence_digest": resources["evidence_digests"]["codex_hooks"]}), manifest

    def review(self, findings=None, *, session=None, check=True):
        self.reserve_review()
        receipt, manifest = self.receipt(findings, session=session)
        arguments = ["review", self.state, "--run-id", self.run_id, "--event-id", f"review-{self.serial}",
                     "--implementation-mode", "parent_direct", "--review-receipt", receipt,
                     "--review-resource-manifest", manifest, "--reviewer-registry", self.f.registry,
                     "--lifecycle-state", self.lifecycle, "--invariant-digest", self.snapshot()["primary_invariant_digest"]]
        for severity in findings or []:
            arguments += ["--finding-severity", severity]
        return self.cli(*arguments, check=check)

    def gate(self, operation="completion", *, check=False):
        return self.cli("check", self.state, "--run-id", self.run_id, "--operation", operation, check=check)

    def ready(self, *, generated=False, single=False):
        self.setup_policy(generated=generated, single=single)
        self.initialize()
        (self.repo / "allowed.txt").write_text("first product target\n")
        self.route()

    def candidate_acceptance_fixture(self, *, generated=False, source_filter_attributes=False):
        from types import SimpleNamespace
        from validation_tools.pr_review_intake import PrReviewIntakeTest, snapshot as pr_snapshot

        (self.repo / "checks.py").write_text("# Inert selected validation input, never executed by verification.\n")
        if source_filter_attributes:
            (self.repo / ".gitattributes").write_text("unselected.txt filter=acceptance_fixture\n")
            (self.repo / "unselected.txt").write_text("original unselected source\n")
        self.setup_policy(generated=generated, validation=["git diff --check"], single=True)
        self.f.plan.write_text(self.f.plan.read_text().replace(
            "focused_validation:\n  - true\n", "focused_validation:\n  - git diff --check\n"))
        public_head = self.commit("Declare real allowlisted validation for the disposable candidate")
        original = (self.repo / "allowed.txt").read_bytes()
        (self.repo / "allowed.txt").write_text("first product target\n")
        patch = subprocess.check_output(["git", "diff", "--binary", "--full-index", public_head,
                                         "--", "allowed.txt"], cwd=self.repo)
        (self.repo / "allowed.txt").write_bytes(original)
        intake = PrReviewIntakeTest()
        intake.setUp()
        self.addCleanup(intake.tearDown)
        observation = pr_snapshot()
        observation["pull_request"]["head"]["sha"] = public_head
        observation["ci"]["head_sha"] = public_head
        observation["ci"]["checks"][0]["head_sha"] = public_head
        observation["review_comments"][0].update(path="allowed.txt", line=1,
                                                body="Preserve the exact requested text change.")
        selected = intake.item(intake.ingest(observation))
        request = {
            "schema_version": 1, "repository": "example/project", "pr": 7,
            "item": selected["item"], "revision": selected["revision"],
            "head_sha": public_head, "target_digest": selected["target_digest"],
            "requirements": ["Change only allowed.txt to the first product target and preserve other bytes."],
            "read_scope": ["allowed.txt", "checks.py"], "write_scope": ["allowed.txt"],
            "validation_scope": ["checks.py"],
            "validation": [["python3", "-I", "-S", "-B", "checks.py"]], "timeout_seconds": 20,
        }
        request_digest = digest(json.dumps(request, sort_keys=True, separators=(",", ":")) + "\n")
        decisions = (
            f"- Bind advisory PR request {request_digest} and patch {digest(patch)}.\n"
            + "".join("- Candidate requirement: " + text + "\n" for text in request["requirements"])
        )
        text = self.f.plan.read_text()
        if "\n## Decisions\n" in text:
            text = text.replace("\n## Decisions\n", "\n## Decisions\n\n" + decisions, 1)
        else:
            text = text.replace("\n## Tasks\n", "\n## Decisions\n\n" + decisions + "\n## Tasks\n", 1)
        self.f.plan.write_text(text)
        self.source = self.commit("Bind exact disposable candidate requirements")
        self.initialize()
        (self.repo / "allowed.txt").write_text("first product target\n")
        self.route()
        self.review()
        self.accept_and_archive("docs/plan/active/001-test.md")
        # These are offline canonical fixtures, not operational service evidence.
        # Add inert remote identity only for the subsequent read-only bridge.
        subprocess.run(["git", "config", "remote.origin.url", "https://github.com/example/project.git"],
                       cwd=self.repo, check=True)
        public = self.base / "candidate-public-source"
        subprocess.run(["git", "worktree", "add", "--detach", str(public), public_head],
                       cwd=self.repo, check=True, capture_output=True)
        parent_scripts = INSTALLED_SCRIPTS or ROOT / "scripts"
        common = parent_scripts if parent_scripts.parent.name == ".project-agent-workflow" else parent_scripts / "project_workflow"
        spec = importlib.util.spec_from_file_location("candidate_bridge_repair_fixture", common / "pr_review_repair.py")
        repair = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = repair
        spec.loader.exec_module(repair)
        tool_root = parent_scripts.parent.parent if INSTALLED_SCRIPTS else ROOT
        support = repair._support(parent_scripts, tool_root=tool_root,
                                  manifest_path=self.base / "unused-parent-pin.json", manifest_digest=digest("fixture pin"))
        support.scripts = self.driver.parent
        args = SimpleNamespace(accepted_repository_root=self.repo, accepted_execution_state=self.state,
                               repository_root=public)
        candidate = {"candidate": {"changed_paths": ["allowed.txt"], "patch_digest": digest(patch)}}
        files = repair._source(support, public, request)
        output = self.base / "private-candidate-index"
        output.mkdir(mode=0o700)
        cli_scripts = parent_scripts
        if generated and not INSTALLED_SCRIPTS:
            shutil.copytree(ROOT / "template/.project-agent-workflow",
                            intake.generated / ".project-agent-workflow", dirs_exist_ok=True)
            shutil.copy2(self.repo / ".project-agent-workflow/docs/agent/spec-index.yaml",
                         intake.generated / ".project-agent-workflow/docs/agent/spec-index.yaml")
            subprocess.run(["git", "init", "-q", str(intake.generated)], check=True, capture_output=True)
            cli_scripts = intake.generated / ".project-agent-workflow/scripts"
        bootstrap = repair._load(cli_scripts / "pr-review-repair.py", "acceptance_bootstrap_fixture")
        _root, _content, manifest = bootstrap.inventory(cli_scripts)
        manifest_path = intake.base / "accepted-verifier-tools.json"
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        manifest_path.chmod(0o600)
        request_path = intake.base / "bound-request.json"
        request_path.write_bytes(support.intake.canonical(request))
        request_path.chmod(0o600)
        candidate_dir = intake.base / "unapplied-candidate"
        candidate_dir.mkdir(mode=0o700)
        (candidate_dir / "candidate.patch").write_bytes(patch)
        (candidate_dir / "candidate.patch").chmod(0o600)
        binding = {key: request[key] for key in ("repository", "pr", "item", "revision", "head_sha", "target_digest")}
        original_source = next(row for row in files if row["path"] == "allowed.txt")
        candidate_report = {
            "schema_version": 1, "advisory_only": True, "grants_authority": False, "applied": False,
            "formal_review": "not_performed", "outcome": "validated_candidate", "phase": "complete",
            "binding": binding, "request_digest": request_digest,
            "tool_manifest_digest": digest("explicit synthetic advisory generation, not service proof"),
            "judgment": {"binding": binding, "judgment": "valid", "reason": "Owned offline input data.",
                         "evidence": [{"path": "allowed.txt", "sha256": original_source["sha256"],
                                       "start_line": 1, "end_line": 1}]},
            "candidate": {**candidate["candidate"], "validation_passed": True, "validation": [
                {"command": request["validation"][0], "exit_status": 0,
                 "stdout_digest": digest(b""), "stderr_digest": digest(b"")}]},
        }
        (candidate_dir / "report.json").write_bytes(support.intake.canonical(candidate_report))
        (candidate_dir / "report.json").chmod(0o600)
        return SimpleNamespace(repair=repair, support=support, args=args,
                               request=request, candidate=candidate, files=files, patch=patch,
                               public=public, output=output, intake=intake, observation=observation,
                               cli_scripts=cli_scripts, manifest=manifest_path,
                               manifest_digest=bootstrap.digest(manifest_path.read_bytes()),
                               request_path=request_path, candidate_dir=candidate_dir)

    def candidate_acceptance_cli(self, case, label, *, mode="normal", canonical_evidence=None, selectors=()):
        environment = case.intake.fake_github(case.observation, mode)
        environment["INTAKE_CONTACT"] = str(case.intake.base / (label + "-contact"))
        if mode in ("replace-candidate-report", "remove-candidate-report"):
            environment["INTAKE_CANDIDATE_REPORT"] = str(case.candidate_dir / "report.json")
        if canonical_evidence is not None:
            environment["INTAKE_CANONICAL_EVIDENCE"] = str(canonical_evidence)
        return subprocess.run([
            sys.executable, "-I", "-S", "-B", str(case.cli_scripts / "pr-review-repair.py"), "verify-acceptance",
            "--state", str(case.intake.state), "--request", str(case.request_path),
            "--repository-root", str(case.public), "--candidate-dir", str(case.candidate_dir),
            "--accepted-repository-root", str(self.repo), "--accepted-execution-state", str(self.state),
            "--output-dir", str(case.intake.base / label),
            "--tools-manifest", str(case.manifest), "--tools-digest", case.manifest_digest,
            "--provider-configured", "--task-authorized",
            *selectors,
        ], cwd=case.cli_scripts.parent, env=environment, capture_output=True, text=True, timeout=120)

    def assert_candidate_acceptance_cli(self, case):
        source_before = {row["path"]: (case.public / row["path"]).read_bytes() for row in case.files}
        state_before, intake_before = self.state.read_bytes(), case.intake.state.read_bytes()
        checked = self.candidate_acceptance_cli(case, "verified")
        failure = checked.stderr
        failure_report = case.intake.base / "verified/verification.json"
        if checked.returncode and failure_report.exists():
            failure += failure_report.read_text()
        self.assertEqual(checked.returncode, 0, failure)
        report = json.loads(checked.stdout)
        self.assertTrue(report["formal_acceptance_verified"])
        self.assertEqual(report["outcome"], "verified_existing_parent_acceptance")
        self.assertFalse(report["applied"] or report["grants_authority"])
        stale = self.candidate_acceptance_cli(case, "stale-head", mode="head-change")
        self.assertNotEqual(stale.returncode, 0)
        refused = json.loads((case.intake.base / "stale-head/verification.json").read_text())
        self.assertFalse(refused["formal_acceptance_verified"])
        for mode in ("head-after-finding", "base-after-finding"):
            with self.subTest(late_revision_change=mode):
                late = self.candidate_acceptance_cli(case, mode, mode=mode)
                self.assertNotEqual(late.returncode, 0)
                refused = json.loads((case.intake.base / mode / "verification.json").read_text())
                self.assertFalse(refused["formal_acceptance_verified"])
        self.assertEqual(self.state.read_bytes(), state_before)
        self.assertEqual(case.intake.state.read_bytes(), intake_before)
        self.assertEqual(source_before, {path: (case.public / path).read_bytes() for path in source_before})
        self.assert_candidate_acceptance_selected_ci(case)

    def assert_candidate_acceptance_selected_ci(self, case):
        original_observation = json.loads(json.dumps(case.observation))
        original_state = case.intake.state.read_bytes()
        parent_before = self.state.read_bytes()
        candidate_before = (case.candidate_dir / "candidate.patch").read_bytes()
        source_before = {row["path"]: (case.public / row["path"]).read_bytes() for row in case.files}
        check = original_observation["ci"]["checks"][0]
        scenarios = [
            ("fresh-failure", [{**check, "conclusion": "failure"}], [], ("--required-check", "required"), "failure"),
            ("fresh-app-success", [{**check, "app": {"id": 19}}], [],
             ("--required-check-app", "19:required"), "success"),
            ("fresh-other-app", [{**check, "app": {"id": 77}}], [],
             ("--required-check-app", "19:required"), "missing"),
            ("fresh-unknown-app", [{**check, "app": {"id": 19}}, {**check, "id": 96}], [],
             ("--required-check-app", "19:required"), "unknown"),
            ("fresh-rerun", [{**check, "app": {"id": 19}}, {**check, "id": 96, "app": {"id": 19}}], [],
             ("--required-check-app", "19:required"), "ambiguous"),
            ("fresh-queued", [{**check, "status": "queued", "conclusion": None}], [],
             ("--required-check", "required"), "queued"),
            ("fresh-null", [{**check, "conclusion": None}], [],
             ("--required-check", "required"), "unknown"),
            ("fresh-missing", [], [], ("--required-check", "required"), "missing"),
            ("fresh-status", [check], original_observation["ci"]["statuses"],
             ("--required-status", "legacy"), "pending"),
        ]
        try:
            for label, checks, statuses, selectors, outcome in scenarios:
                with self.subTest(selected_ci=label):
                    case.observation = json.loads(json.dumps(original_observation))
                    case.observation["ci"].update(checks=checks, statuses=statuses)
                    observed = self.candidate_acceptance_cli(case, label, selectors=selectors)
                    self.assertEqual(observed.returncode, 0 if outcome == "success" else 1, observed.stderr)
                    report = json.loads(observed.stdout)
                    self.assertTrue(report["formal_acceptance_verified"])
                    self.assertEqual(report["selected_ci_verified"], outcome == "success")
                    self.assertEqual(report["selected_ci"]["requirements"][0]["outcome"], outcome)
                    self.assertEqual(report["selected_ci"]["scope"], "fresh_github_observation")
                    self.assertEqual(report["selected_ci"]["provenance"], "github_get")
                    self.assertFalse(report["applied"] or report["grants_authority"])
                    self.assertEqual(report, json.loads((case.intake.base / label / "verification.json").read_bytes()))
                    self.assertEqual(case.intake.state.read_bytes(), original_state)
            saved_failure = json.loads(json.dumps(original_observation))
            saved_failure["ci"]["checks"][0]["conclusion"] = "failure"
            case.intake.ingest(saved_failure)
            saved_bytes = case.intake.state.read_bytes()
            case.observation = json.loads(json.dumps(original_observation))
            case.observation["ci"]["statuses"][0]["state"] = "success"
            success = self.candidate_acceptance_cli(
                case, "saved-failure-fresh-success",
                selectors=("--required-check", "required", "--required-status", "legacy"))
            self.assertEqual(success.returncode, 0, success.stderr)
            report = json.loads(success.stdout)
            self.assertEqual(report["outcome"], "verified_existing_parent_acceptance_and_selected_ci")
            self.assertTrue(report["formal_acceptance_verified"] and report["selected_ci_verified"])
            self.assertEqual([row["outcome"] for row in report["selected_ci"]["requirements"]], ["success", "success"])
            self.assertEqual(case.intake.state.read_bytes(), saved_bytes)
            for index, selectors in enumerate((
                    ("--required-check", ""),
                    ("--required-check", "required", "--required-check", "required"),
                    ("--required-check-app", "019:required"))):
                label = "invalid-ci-selection-" + str(index)
                refused = self.candidate_acceptance_cli(case, label, selectors=selectors)
                self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                self.assertFalse((case.intake.base / label).exists())
                self.assertFalse((case.intake.base / (label + "-contact")).exists())
            for mode in ("head-change", "head-after-finding"):
                label = "selected-ci-" + mode
                refused = self.candidate_acceptance_cli(
                    case, label, mode=mode, selectors=("--required-check", "required"))
                self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                self.assertFalse(json.loads((case.intake.base / label / "verification.json").read_bytes())[
                    "formal_acceptance_verified"])
            case.observation["ci"]["checks"][0]["head_sha"] = "f" * 40
            stale = self.candidate_acceptance_cli(
                case, "selected-ci-foreign-head", selectors=("--required-check", "required"))
            self.assertEqual((stale.returncode, stale.stdout), (1, ""))
            self.assertFalse(json.loads((case.intake.base / "selected-ci-foreign-head/verification.json").read_bytes())[
                "formal_acceptance_verified"])
        finally:
            case.observation = original_observation
            case.intake.state.write_bytes(original_state)
        self.assertEqual(self.state.read_bytes(), parent_before)
        self.assertEqual((case.candidate_dir / "candidate.patch").read_bytes(), candidate_before)
        self.assertEqual(source_before, {path: (case.public / path).read_bytes() for path in source_before})

    def assert_candidate_report_snapshot_bound(self, case):
        retained = case.candidate_dir / "report.json"
        original = retained.read_bytes()
        patch_before = (case.candidate_dir / "candidate.patch").read_bytes()
        state_before, intake_before = self.state.read_bytes(), case.intake.state.read_bytes()
        for mode in ("replace-candidate-report", "remove-candidate-report"):
            with self.subTest(concurrent_report_change=mode):
                try:
                    changed = self.candidate_acceptance_cli(case, mode, mode=mode)
                    if mode == "remove-candidate-report":
                        self.assertFalse(retained.exists())
                    else:
                        self.assertNotEqual(retained.read_bytes(), original)
                    self.assertNotEqual(changed.returncode, 0)
                    report = json.loads((case.intake.base / mode / "verification.json").read_text())
                    self.assertFalse(report["formal_acceptance_verified"])
                    self.assertEqual((case.candidate_dir / "candidate.patch").read_bytes(), patch_before)
                    self.assertEqual(self.state.read_bytes(), state_before)
                    self.assertEqual(case.intake.state.read_bytes(), intake_before)
                finally:
                    retained.write_bytes(original)
                    retained.chmod(0o600)
        unchanged = self.candidate_acceptance_cli(case, "report-snapshot-bound")
        self.assertEqual(unchanged.returncode, 0, unchanged.stderr)
        report = json.loads(unchanged.stdout)
        self.assertTrue(report["formal_acceptance_verified"])
        self.assertEqual(report.get("candidate_report_digest"), digest(original))

    def test_pr_candidate_acceptance_binds_report_snapshot_and_refuses_concurrent_changes(self):
        self.assert_candidate_report_snapshot_bound(self.candidate_acceptance_fixture())

    def assert_canonical_evidence_remains_valid(self, case):
        state_before, intake_before = self.state.read_bytes(), case.intake.state.read_bytes()
        for label, retained in (
                ("policy", self.repo / "docs/agent/delegation-policy.json"),
                ("journal", Path(str(self.state) + ".events.jsonl"))):
            original = retained.read_bytes()
            original_conclusion = case.observation["ci"]["checks"][0]["conclusion"]
            for conclusion in (None, "success", "failure"):
                identity = label + "-" + str(conclusion)
                with self.subTest(canonical_dependency=label, selected_ci=conclusion):
                    try:
                        case.observation["ci"]["checks"][0]["conclusion"] = conclusion or original_conclusion
                        changed = self.candidate_acceptance_cli(
                            case, "changed-canonical-" + identity, mode="mutate-canonical-evidence",
                            canonical_evidence=retained,
                            selectors=() if conclusion is None else ("--required-check", "required"))
                        self.assertNotEqual(retained.read_bytes(), original)
                        self.assertEqual((changed.returncode, changed.stdout), (1, ""))
                        report = json.loads((case.intake.base / ("changed-canonical-" + identity) /
                                             "verification.json").read_text())
                        self.assertFalse(report["formal_acceptance_verified"])
                        self.assertEqual(self.state.read_bytes(), state_before)
                        self.assertEqual(case.intake.state.read_bytes(), intake_before)
                    finally:
                        retained.write_bytes(original)
                        case.observation["ci"]["checks"][0]["conclusion"] = original_conclusion
        unchanged = self.candidate_acceptance_cli(case, "canonical-still-valid")
        self.assertEqual(unchanged.returncode, 0, unchanged.stderr)
        self.assertTrue(json.loads(unchanged.stdout)["formal_acceptance_verified"])

    def test_pr_candidate_acceptance_rechecks_canonical_evidence_after_live_refresh(self):
        self.assert_canonical_evidence_remains_valid(self.candidate_acceptance_fixture())

    def test_generated_pr_candidate_acceptance_rechecks_canonical_evidence_after_live_refresh(self):
        self.assert_canonical_evidence_remains_valid(self.candidate_acceptance_fixture(generated=True))

    def assert_candidate_acceptance_mapping(self, case):
        state_before = self.state.read_bytes()
        public_before = {row["path"]: (case.public / row["path"]).read_bytes() for row in case.files}
        repository, _path, _initial, state, proof = case.repair._accept_canonical(
            case.support, case.args, case.request, case.candidate)
        mapped = case.repair._accept_mapping(case.support, case.request, case.files,
                                             case.patch, case.candidate, repository, state, case.output)
        self.assertEqual(set(mapped), {"allowed.txt"})
        self.assertNotEqual(mapped["allowed.txt"]["before"]["object_id"], mapped["allowed.txt"]["after"]["object_id"])
        self.assertEqual(proof["accepted_source_head"], state["accepted_source_head"])
        self.assertEqual(state_before, self.state.read_bytes())
        self.assertEqual(public_before, {path: (case.public / path).read_bytes() for path in public_before})

    def test_pr_candidate_mapping_requires_exact_accepted_requirements_and_blobs(self):
        case = self.candidate_acceptance_fixture()
        self.assert_candidate_acceptance_mapping(case)
        changed_request = dict(case.request, requirements=["A different requirement for the identical file change."])
        with self.assertRaises(case.repair.RepairError):
            case.repair._accept_canonical(case.support, case.args, changed_request, case.candidate)
        repository, _path, _initial, state, _proof = case.repair._accept_canonical(
            case.support, case.args, case.request, case.candidate)
        altered = case.patch.replace(b"first product target", b"other product target")
        with self.assertRaises(case.repair.RepairError):
            case.repair._accept_mapping(case.support, case.request, case.files,
                                        altered, case.candidate, repository, state, case.output)
        evidence = state["current_work"]["review"]["evidence"]
        with chdir(self.repo):
            manifest = STATE_MODULE.necessity_resolve_manifest(evidence["manifest_reference"],
                                                              evidence["manifest_digest"], state)
        payload = json.loads(manifest.read_text())
        transcript = manifest.parent / payload[STATE_MODULE.RESOURCE_EVIDENCE_SOURCES["external_transcript"]]
        transcript.write_bytes(transcript.read_bytes() + b"{}\n")
        with self.assertRaises(case.repair.RepairError):
            case.repair._accept_canonical(case.support, case.args, case.request, case.candidate)

    def assert_candidate_git_drivers_ignored(self, case):
        state_before = self.state.read_bytes()
        attributes = self.repo / ".git/info/attributes"
        for driver in ("external", "textconv"):
            with self.subTest(driver=driver):
                marker = self.base / (driver + "-executed")
                program = self.base / (driver + "-fixture-driver")
                program.write_text("#!" + sys.executable + "\nfrom pathlib import Path\n"
                                   + f"Path({str(marker)!r}).write_text('executed')\n"
                                   + "print('untrusted configured driver output')\n")
                program.chmod(0o700)
                key = "diff.external" if driver == "external" else "diff.acceptance_fixture.textconv"
                subprocess.run(["git", "config", key, str(program)], cwd=self.repo, check=True)
                if driver == "textconv":
                    attributes.write_text("allowed.txt diff=acceptance_fixture\n")
                try:
                    try:
                        _repository, _path, _initial, state, proof = case.repair._accept_canonical(
                            case.support, case.args, case.request, case.candidate)
                    finally:
                        self.assertFalse(marker.exists(), "read-only acceptance executed a configured Git driver")
                    self.assertEqual(proof["accepted_source_head"], state["accepted_source_head"])
                    self.assertEqual(state_before, self.state.read_bytes())
                finally:
                    subprocess.run(["git", "config", "--unset", key], cwd=self.repo, check=True)
                    if driver == "textconv":
                        attributes.unlink()

    def assert_candidate_source_filters_refused(self, case):
        source = case.public / "unselected.txt"
        original = source.read_bytes()
        state_before, intake_before = self.state.read_bytes(), case.intake.state.read_bytes()
        for suffix in ("clean", "process"):
            with self.subTest(filter=suffix):
                marker = self.base / (suffix + "-filter-executed")
                program = self.base / (suffix + "-fixture-filter")
                program.write_text("#!" + sys.executable + "\nfrom pathlib import Path\n"
                                   + f"Path({str(marker)!r}).write_text('executed')\n"
                                   + "raise SystemExit(1)\n")
                program.chmod(0o700)
                key = "filter.acceptance_fixture." + suffix
                subprocess.run(["git", "config", key, str(program)], cwd=case.public, check=True)
                # A size mismatch can be rejected without content conversion.
                dirty = b"X" * len(original)
                source.write_bytes(dirty)
                stamp = source.stat().st_mtime_ns - 2_000_000_000
                os.utime(source, ns=(stamp, stamp))
                try:
                    with self.assertRaises(case.repair.RepairError):
                        case.repair._source(case.support, case.public, case.request)
                    self.assertFalse(marker.exists(), "source checking executed a configured Git filter")
                    self.assertEqual(source.read_bytes(), dirty)
                    self.assertEqual(self.state.read_bytes(), state_before)
                    self.assertEqual(case.intake.state.read_bytes(), intake_before)
                finally:
                    subprocess.run(["git", "config", "--unset", key], cwd=case.public, check=True)
                    source.write_bytes(original)
        self.assertEqual(case.repair._source(case.support, case.public, case.request), case.files)

    def test_pr_candidate_source_refuses_filters_on_unselected_tracked_files(self):
        self.assert_candidate_source_filters_refused(
            self.candidate_acceptance_fixture(source_filter_attributes=True))

    def test_pr_candidate_acceptance_never_executes_configured_git_drivers(self):
        self.assert_candidate_git_drivers_ignored(self.candidate_acceptance_fixture())

    def test_generated_pr_candidate_mapping_preserves_source_and_formal_history(self):
        case = self.candidate_acceptance_fixture(generated=True, source_filter_attributes=True)
        self.assert_candidate_git_drivers_ignored(case)
        self.assert_candidate_source_filters_refused(case)
        self.assert_candidate_acceptance_mapping(case)
        self.assert_candidate_acceptance_cli(case)
        self.assert_candidate_report_snapshot_bound(case)

    def capture(self, stage):
        with chdir(self.repo):
            commands = STATE_MODULE.plan_list_field(self.snapshot(), "focused_validation" if stage == "focused_validation" else "validation")
        start = time.time_ns()
        observed = []
        for command in commands:
            execution = subprocess.run(command, shell=True, cwd=self.repo, capture_output=True)
            observed.append({"command": command, "exit_status": execution.returncode,
                             "output_digest": digest(execution.stdout + execution.stderr)})
            if execution.returncode:
                break
        return {"stage": stage, "commands": observed, "started_unix_ns": start, "finished_unix_ns": time.time_ns(),
                "execution_genesis_digest": self.snapshot()["genesis_digest"], "review_target_digest": self.target()}

    def governed_checkout(self):
        self.publication_repo = self.repo
        managed = (self.repo / ".project-agent-workflow/scripts/plan-execution-state.py").is_file()
        prefix = Path(".project-agent-workflow/scripts" if managed else "scripts")
        sources = INSTALLED_SCRIPTS or ROOT / ("template/.project-agent-workflow/scripts" if managed else "scripts")
        manager = self.repo / prefix / "manage-plan-worktrees.py"
        shutil.copy2(sources / manager.name, manager)
        if managed:
            hook = self.repo / ".githooks/pre-commit"
            hook.parent.mkdir(parents=True, exist_ok=True)
            origin = (INSTALLED_SCRIPTS.parent.parent if INSTALLED_SCRIPTS else ROOT / "template")
            shutil.copy2(origin / ".githooks/pre-commit", hook)
            hook.chmod(hook.stat().st_mode | 0o111)
        # A generated fixture already contains the installed manager.
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish actual task worktree manager", "--allow-empty"],
                       cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        subprocess.run(["git", "remote", "add", "origin", "https://example.invalid/necessity/fixture.git"],
                       cwd=self.repo, check=True)
        allowed = self.base / "managed-tasks"
        allowed.mkdir(mode=0o700)
        prepared = subprocess.run([sys.executable, str(manager), "prepare", "docs/plan/active/001-test.md",
            "--allowed-root", str(allowed), "--owner-id", "necessity-fixture-owner"],
            cwd=self.repo, text=True, capture_output=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(prepared.returncode, 0, prepared.stderr)
        result = json.loads(prepared.stdout)
        self.repo = Path(result["worktree"])
        self.f.repo = self.repo
        self.f.plan = self.repo / "docs/plan/active/001-test.md"
        self.f.child_plan = self.repo / "docs/plan/active/002-child.md"
        self.policy_file = self.repo / "docs/agent/delegation-policy.json"
        self.driver = self.repo / prefix / "plan-execution-state.py"
        self.ownership = Path(result["record"])
        from types import ModuleType
        guard = ModuleType("necessity_fixture_guard")
        guard.__file__ = str(next(path for path in (
            self.repo / prefix / "worktree_guard.py",
            self.repo / prefix / "project_workflow/worktree_guard.py",
        ) if path.is_file()))
        sys.modules[guard.__name__] = guard
        exec(compile(Path(guard.__file__).read_bytes(), guard.__file__, "exec"), guard.__dict__)
        record = json.loads(self.ownership.read_bytes())
        owned = guard.metadata_paths(guard.repository_identity(self.repo), record["task"])
        for label, path in owned.items():
            if label != "directory":
                self.addCleanup(path.unlink, missing_ok=True)
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        self.addCleanup(pointer.unlink, missing_ok=True)
        self.addCleanup(Path(str(pointer) + ".lock").unlink, missing_ok=True)
        return guard

    def prepare_serial_publication(self):
        self.setup_policy(generated=INSTALLED_SCRIPTS is not None,
                          validation=["git diff --check"], single=True)
        guard = self.governed_checkout()
        self.initialize()
        (self.repo / "allowed.txt").write_text("accepted product\n")
        self.route()
        self.review()
        archive = self.accept_and_archive("docs/plan/active/001-test.md")
        record = json.loads(self.ownership.read_bytes())
        paths = guard.metadata_paths(guard.repository_identity(self.repo), record["task"])
        return archive, record, paths

    def publish_serial_candidate(self, *, environment=None):
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        return subprocess.run(
            [sys.executable, str(self.driver.with_name("manage-plan-worktrees.py")),
             "publish", "docs/plan/active/001-test.md",
             "--owner-id", "necessity-fixture-owner", "--accepted-commit", head],
            cwd=self.publication_repo, text=True, capture_output=True,
            env=environment if environment is not None else dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))

    def assert_serial_publication_refusal(self, paths):
        source = subprocess.check_output(["git", "rev-parse", "HEAD"],
                                         cwd=self.publication_repo, text=True).strip()
        tip = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        record = json.loads(self.ownership.read_bytes())
        protected = {self.state: self.state.read_bytes(),
                     Path(str(self.state) + ".events.jsonl"):
                         Path(str(self.state) + ".events.jsonl").read_bytes()}
        refused = self.publish_serial_candidate()
        self.assertNotEqual(refused.returncode, 0, refused.stdout)
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"],
                         cwd=self.publication_repo, text=True).strip(), source)
        self.assertTrue(self.repo.is_dir())
        self.assertEqual(subprocess.check_output(["git", "show-ref", "--hash", "--verify",
                         record["branch_ref"]], cwd=self.publication_repo, text=True).strip(), tip)
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        self.assertFalse(paths["publication"].exists())

    def test_serial_publication_refuses_stale_acceptance(self):
        _archive, _record, paths = self.prepare_serial_publication()
        (self.repo / "allowed.txt").write_text("later unreviewed product\n")
        self.commit("Unreviewed product after accepted A")
        self.assert_serial_publication_refusal(paths)

    def test_serial_publication_refuses_changed_authority(self):
        for mutation in ("protected-summary", "missing-pointer", "foreign-pointer", "physical-controller"):
            with self.subTest(mutation=mutation):
                case = NecessityExecutionTest()
                case.setUp()
                try:
                    archive, _record, paths = case.prepare_serial_publication()
                    with chdir(case.repo):
                        pointer = STATE_MODULE.necessity_index(case.repo)
                    marker = case.base / "untrusted-controller-executed"
                    if mutation == "protected-summary":
                        plan = case.repo / archive
                        lines = plan.read_text().splitlines(keepends=True)
                        position = next(i for i, line in enumerate(lines)
                                        if line.startswith("checked_summary_ja:"))
                        lines[position] = "checked_summary_ja: changed after acceptance\n"
                        plan.write_text("".join(lines))
                        case.commit("Change protected archived metadata")
                    elif mutation == "missing-pointer":
                        pointer.unlink()
                    elif mutation == "foreign-pointer":
                        value = json.loads(pointer.read_bytes())
                        value["genesis_digest"] = "sha256:" + "1" * 64
                        pointer.write_text(json.dumps(value))
                    else:
                        case.driver.write_text(
                            "from pathlib import Path\n"
                            f"Path({str(marker)!r}).write_text('untrusted execution')\n")
                        case.commit("Replace physical controller without adoption")
                    case.assert_serial_publication_refusal(paths)
                    self.assertFalse(marker.exists())
                finally:
                    case.tearDown()
                    case.doCleanups()

    def test_serial_publication_holds_authority_through_source_advance(self):
        import shlex

        _archive, record, paths = self.prepare_serial_publication()
        producer = self.repo
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=producer, text=True).strip()
        with chdir(producer):
            pointer = STATE_MODULE.necessity_index(producer)
        locks = {"index": str(pointer.with_name(pointer.name + ".lock")),
                 "state": str(self.state.with_name(self.state.name + ".lock")),
                 "task": str(paths["lock"])}
        observed = self.base / "source-effect-locks.json"
        inputs = self.base / "source-effect-inputs.json"
        inputs.write_text(json.dumps({"locks": locks, "output": str(observed)}))
        probe = self.base / "source-effect-probe.py"
        probe.write_text(
            "import fcntl,json,sys\n"
            "from pathlib import Path\n"
            "data=json.loads(Path(sys.argv[1]).read_text())\n"
            "result={}\n"
            "for name,path in data['locks'].items():\n"
            "    with open(path,'rb') as lock:\n"
            "        try:\n"
            "            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)\n"
            "        except BlockingIOError:\n"
            "            result[name]='blocked'\n"
            "        else:\n"
            "            result[name]='acquired'\n"
            "Path(data['output']).write_text(json.dumps(result))\n")
        hooks = self.base / "owned-source-effect-hooks"
        hooks.mkdir()
        hook = hooks / "post-merge"
        hook.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable) + " "
                        + shlex.quote(str(probe)) + " " + shlex.quote(str(inputs)) + "\n")
        hook.chmod(0o700)
        real_git = shutil.which("git")
        self.assertIsNotNone(real_git)
        launcher = self.base / "source-effect-git.py"
        launcher.write_text(
            "import os,sys\n"
            "args=sys.argv[1:]\n"
            f"expected=['merge','--ff-only',{head!r}]\n"
            "if args[-3:]==expected:\n"
            f"    assert '-C' in args and args[args.index('-C')+1]=={str(self.publication_repo)!r}\n"
            f"    args=args[:-3]+['-c',{'core.hooksPath=' + str(hooks)!r}]+args[-3:]\n"
            f"os.execv({real_git!r},[{real_git!r},*args])\n")
        wrappers = self.base / "source-effect-bin"
        wrappers.mkdir()
        wrapped_git = wrappers / "git"
        wrapped_git.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable) + " "
                               + shlex.quote(str(launcher)) + ' "$@"\n')
        wrapped_git.chmod(0o700)
        # The production guard suppresses repository hooks. Only this exact
        # disposable merge selects our private observer; real Git still runs.
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                           PATH=str(wrappers) + os.pathsep + os.environ["PATH"])
        state_before = self.state.read_bytes()
        journal = Path(str(self.state) + ".events.jsonl")
        journal_before = journal.read_bytes()
        published = self.publish_serial_candidate(environment=environment)
        self.assertEqual(published.returncode, 0, published.stderr)
        self.assertEqual(json.loads(observed.read_text()),
                         {"index": "blocked", "state": "blocked", "task": "blocked"})
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"],
                         cwd=self.publication_repo, text=True).strip(), head)
        self.assertEqual((self.publication_repo / "allowed.txt").read_text(), "accepted product\n")
        self.assertFalse(producer.exists())
        self.assertNotEqual(subprocess.run(["git", "show-ref", "--verify", "--quiet",
                            record["branch_ref"]], cwd=self.publication_repo).returncode, 0)
        self.assertEqual(self.state.read_bytes(), state_before)
        self.assertEqual(journal.read_bytes(), journal_before)
        restored = subprocess.run(
            [sys.executable, str(self.publication_repo / self.driver.relative_to(producer)), "current-work"],
            cwd=self.publication_repo, text=True, capture_output=True)
        self.assertEqual(restored.returncode, 0, restored.stderr)
        self.assertIsNotNone(json.loads(restored.stdout)["current_work"]["accepted"])

    def test_invalid_run_identity_never_publishes_then_a_valid_start_succeeds(self):
        self.setup_policy()
        registry_before = self.f.registry.read_bytes()
        self.run_id = "invalid!"
        refused = self.initialize(check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
        self.assertEqual(self.f.registry.read_bytes(), registry_before)
        prepared_state = self.base / "invalid-prepared.json"
        prepared_registry = self.base / "invalid-prepared-registry.jsonl"
        prepared = self.cli("prepare-parent-direct", prepared_state, "--run-id", "invalid!",
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.base / "invalid-prepared-lifecycle.json", "--reviewer-registry", prepared_registry,
            "--continuation-registry", self.base / "unused-preparation-registry.jsonl",
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source, check=False)
        self.assertNotEqual(prepared.returncode, 0)
        self.assertFalse(prepared_state.exists())
        self.assertFalse(prepared_registry.exists())
        self.run_id = "valid-start-after-refused-identity"
        self.initialize()
        state = self.snapshot()
        self.assertEqual(state["run_id"], self.run_id)
        self.assertEqual(state["schema_version"], 8)
        self.assertEqual(json.loads(self.cli("current-work").stdout)["plan"], "docs/plan/active/001-test.md")

    def test_noncanonical_destination_is_refused_before_pointer_or_registry_publication(self):
        self.setup_policy()
        existing = self.base / "existing-destination"
        existing.mkdir()
        self.state = existing / ".." / "invalid-destination-state.json"
        registry_before = self.f.registry.read_bytes()
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        self.assertNotEqual(self.initialize(check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
        self.assertFalse(pointer.exists())
        self.assertEqual(self.f.registry.read_bytes(), registry_before)
        prepared_registry = self.base / "canonical-prepared-registry.jsonl"
        prepared_lifecycle = self.base / "canonical-prepared-lifecycle.json"
        prepared = self.cli("prepare-parent-direct", self.state, "--run-id", "valid-prepared-run",
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", prepared_lifecycle, "--reviewer-registry", prepared_registry,
            "--continuation-registry", self.base / "unused-preparation-registry.jsonl",
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source,
            check=False)
        self.assertNotEqual(prepared.returncode, 0)
        self.assertFalse(prepared_registry.exists())
        self.assertFalse(prepared_lifecycle.exists())
        self.assertFalse(self.state.exists())
        self.assertFalse(pointer.exists())
        self.state = self.base / "canonical-prepared-state.json"
        self.cli("prepare-parent-direct", self.state, "--run-id", "valid-prepared-run",
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", prepared_lifecycle, "--reviewer-registry", prepared_registry,
            "--continuation-registry", self.base / "unused-preparation-registry.jsonl",
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source)
        current = json.loads(self.cli("current-work").stdout)
        self.assertEqual(current["plan"], "docs/plan/active/001-test.md")
        with chdir(self.repo):
            self.assertEqual(STATE_MODULE.necessity_pointer(self.repo)["state_path"], str(self.state))

    def test_ordinary_child_requires_accepted_product_ancestry_not_only_lifecycle_bytes(self):
        archive = self.accepted_child_handoff()
        primary = self.repo
        accepted_state, before = self.state, self.state.read_bytes()
        accepted = self.snapshot()["accepted_source_head"]
        fork = self.base / "child-without-accepted-product"
        subprocess.run(["git", "worktree", "add", "-qb", "older-source-child", str(fork), self.source],
                       cwd=primary, check=True, capture_output=True)
        for relative in ("docs/plan/plan.md", "docs/plan/checked.md", "docs/plan/active/002-child.md", archive):
            destination = fork / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes((primary / relative).read_bytes())
        (fork / "docs/plan/active/001-test.md").unlink()
        self.repo, self.driver = fork, fork / "scripts/plan-execution-state.py"
        self.commit("Publish matching lifecycle without the accepted predecessor product")
        missing = subprocess.run(["git", "merge-base", "--is-ancestor", accepted, "HEAD"], cwd=fork, capture_output=True)
        self.assertEqual(missing.returncode, 1)
        refused = self.initialize_plan("docs/plan/active/002-child.md", "missing-accepted-product", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(accepted_state.read_bytes(), before)
        self.repo, self.driver = primary, primary / "scripts/plan-execution-state.py"
        self.initialize_plan("docs/plan/active/002-child.md", "accepted-product-present")
        self.assertEqual(self.snapshot()["plan_path"], "docs/plan/active/002-child.md")
        self.assertEqual(accepted_state.read_bytes(), before)

    def test_post_validation_design_stop_survives_a_matching_paused_manifest(self):
        self.ready(); self.review()
        self.record("focused_validation", self.capture("focused_validation"))
        self.record("authoritative_validation", self.capture("authoritative_validation"))
        self.f.plan.write_text(self.f.plan.read_text().replace("status: in_progress", "status: deferred"))
        index = self.repo / "docs/plan/plan.md"
        index.write_text(index.read_text().replace("001\tdocs/plan/active/001-test.md\tin_progress",
                                                  "001\tdocs/plan/active/001-test.md\tdeferred"))
        self.record("post_authoritative_design_change", {
            "cause": "Actual passing declared commands exposed a design boundary requiring reconstruction.",
            "evidence_digest": digest("actual post-validation design boundary")})
        state = self.snapshot()
        self.assertEqual(state["state"], "replan_required")
        self.assertEqual(state["replan_reason_codes"], ["post_authoritative_design_change"])
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertEqual(json.loads(self.cli("current-work").stdout)["next_action"], "preserve_requirements_and_reconstruct")

    def test_stopped_manifest_cannot_authorize_execution_or_journal_product_work(self):
        self.ready()
        self.gate("execution", check=True)
        original = self.f.plan.read_text()
        index = self.repo / "docs/plan/plan.md"
        original_index = index.read_text()
        before = self.state.read_bytes()
        journal = Path(self.snapshot()["journal"]["path"])
        journal_before = journal.read_bytes()
        for status in ("deferred", "replan_required"):
            with self.subTest(status=status):
                stopped = original.replace("status: in_progress", "status: " + status)
                if status == "replan_required":
                    stopped = stopped.replace("primary_invariant: one invariant\n",
                        "replan_reason_codes:\n  - scope_drift\nprimary_invariant: one invariant\n")
                self.f.plan.write_text(stopped)
                index.write_text(original_index.replace("001\tdocs/plan/active/001-test.md\tin_progress",
                                                        "001\tdocs/plan/active/001-test.md\t" + status))
                try:
                    self.assertNotEqual(self.gate("execution").returncode, 0)
                    self.assertNotEqual(self.assess(check=False).returncode, 0)
                    self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
                    self.assertEqual(self.state.read_bytes(), before)
                    self.assertEqual(journal.read_bytes(), journal_before)
                finally:
                    self.f.plan.write_text(original); index.write_text(original_index)
        self.gate("execution", check=True)
        self.record("scope_drift", {"cause": "Observed boundary requires source-preserving reconstruction.",
                                   "evidence_digest": digest("actual stopped lifecycle boundary")})
        self.assertEqual(self.snapshot()["state"], "replan_required")
        self.assertEqual(json.loads(self.cli("current-work").stdout)["next_action"], "preserve_requirements_and_reconstruct")

    def promoted_worktree_fixture(self, *, generated=False, legacy_repair_control=False, large_repair_source=False):
        self.setup_policy(generated=generated, validation=["git diff --check"],
                          legacy_repair_control=legacy_repair_control)
        if legacy_repair_control:
            self.f.plan.write_text(self.f.plan.read_text() + "- Published offline compatibility baseline precedes source admission.\n")
        self.repair_proposal_content = self.f.plan.read_text()
        guard = self.governed_checkout()
        self.initialize()
        old_state, old_lifecycle, old_run = self.state, self.lifecycle, self.run_id
        self.record("scope_drift", {"cause": "Necessary additional product interface under unchanged requirements.",
                                   "evidence_digest": digest("actual offline scope boundary")})
        retained = Path(self.snapshot()["journal"]["path"])
        retained_bytes = retained.read_bytes()
        with chdir(self.repo):
            module = STATE_MODULE.necessity_reconstruction_module()
        spec_loader = importlib.util.spec_from_file_location("necessity_promoted_fixtures", ROOT / "tests/test-plan-restructure.py")
        fixture_module = importlib.util.module_from_spec(spec_loader)
        spec_loader.loader.exec_module(fixture_module)
        builder = fixture_module.PlanRestructureTest()
        builder.repo, builder.base = self.repo, self.base
        source_path = "docs/plan/active/001-test.md"
        with chdir(self.repo):
            specification = builder.direct_active_spec(module, [source_path], successor_id="003")
            stopped = module.derive_stopped_source_content(self.f.plan.read_text(), ["scope_drift"])
        self.f.plan.write_text(stopped)
        index = self.repo / "docs/plan/plan.md"
        index.write_text(index.read_text().replace("\tin_progress\n", "\treplan_required\n"))
        request = self.file("actual-promotion-reservation", {"schema_version": 1, "source_plan": source_path,
            "lifecycle": "active", "slug": "promoted-successor", "owner": "necessity-fixture-owner"})
        reserved = subprocess.run([sys.executable, str(self.driver.with_name("restructure-plan.py")),
            "--reserve-successor-id", str(request)], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(reserved.returncode, 0, reserved.stderr)
        reservation = json.loads(reserved.stdout)
        specification.update(schema_version=4, owner_continuation_authorization=self.policy["owner_instruction"],
                             dirty_product_paths=["allowed.txt"], promoted_dirty_paths=["allowed.txt"],
                             successor_id_reservations=[reservation])
        specification["sources"][0].update(reason_codes=["scope_drift"],
                                          original_plan_digest=digest(stopped), stopped_plan_digest=digest(stopped))
        successor = specification["successors"][0]
        old_path = successor["path"]
        successor.update(id=reservation["id"], path=reservation["path"])
        successor["content"] = successor["content"].replace(old_path, successor["path"]).replace(
            "write_scope:\n  - coupled/\n", "write_scope:\n  - allowed.txt\n").replace("focused_validation:\n",
            "implementation_mode: parent_direct\nimplementation_tier: 2\n" +
            builder.admission_block(["Preserve the exact source acceptance."], "git diff --check") + "focused_validation:\n", 1)
        if generated:
            routing = self.repo / ".project-agent-workflow/docs/agent/spec-index.yaml"
            required = sorted({"AGENTS.md", *self.generated_planlib.required_specs_for(["planning_docs"], routing)})
            old_required = "required_specs:\n" + "".join("  - " + path + "\n" for path in module.items(
                module.parse_manifest(successor["content"]), "required_specs"))
            successor["content"] = successor["content"].replace(old_required,
                "required_specs:\n" + "".join("  - " + path + "\n" for path in required), 1)
        if large_repair_source:
            if "\n## Validation Notes\n" not in successor["content"]:
                successor["content"] += "\n## Validation Notes\n\n"
            successor["content"] += "Original source observation remains unchanged.\n" * 5400
        (self.repo / "allowed.txt").write_text("unaccepted product preserved through actual promotion\n")
        result = builder.run_spec_data(specification, "actual-task-promotion.json",
                                       script=self.driver.with_name("restructure-plan.py"))
        self.assertEqual(result.returncode, 0, result.stderr)
        with chdir(self.repo):
            journals = list(module.journal_directory().glob("*.json"))
        self.assertEqual(len(journals), 1)
        journal = journals[0]
        operations = [entry["path"] for entry in json.loads(journal.read_bytes())["operations"]]
        subprocess.run(["git", "add", "--", *operations], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish only promoted lifecycle", "--only", "--", *operations],
                       cwd=self.repo, check=True)
        transition_tip = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        held = self.initialize_plan(successor["path"], "promoted-successor-execution", check=False)
        self.assertNotEqual(held.returncode, 0)
        self.assertFalse(self.state.exists())
        self.state, self.lifecycle, self.run_id = old_state, old_lifecycle, old_run
        published = subprocess.run([sys.executable, str(self.driver.with_name("manage-plan-worktrees.py")),
            "publish", source_path, "--owner-id", "necessity-fixture-owner", "--accepted-commit", transition_tip,
            "--retain-worktree", "--transition-journal", str(journal)],
            cwd=self.repo, text=True, capture_output=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(published.returncode, 0, published.stderr)
        self.assertEqual(json.loads(self.ownership.read_bytes())["task"]["identity"]["path"], source_path)
        self.initialize_plan(successor["path"], "promoted-successor-execution")
        self.assertEqual(self.snapshot()["plan_path"], successor["path"])
        self.assertEqual(json.loads(self.cli("current-work").stdout)["observed_consumption"]["reconstructions"], 1)
        self.assertEqual(retained.read_bytes(), retained_bytes)
        self.assertEqual((self.repo / "allowed.txt").read_text(), "unaccepted product preserved through actual promotion\n")
        return {"guard": guard, "source_path": source_path, "successor": successor,
                "module": module, "builder": builder, "predecessor_state": old_state}

    def test_archived_promoted_source_can_settle_only_its_matching_hold_under_original_custody(self):
        context = self.promoted_worktree_fixture()
        first_promoted = self.snapshot()["plan_path"]
        self.route()
        self.review(["Medium"], session="promoted-source-before-second-reconstruction")
        self.reserve_review()
        pending = self.snapshot()["current_work"]["open_review"]
        self.record("review_failed", {"reservation_digest": pending["event_digest"], "reason": "capacity",
                                     "evidence_digest": digest("settled offline promoted capacity denial")})
        self.record("multiple_independent_invariants", {"cause": "promoted source needs preserved reconstruction",
                                                       "evidence_digest": digest("offline coupled source observation")})
        module, builder = context["module"], context["builder"]
        with chdir(self.repo):
            stopped = module.derive_stopped_source_content((self.repo / first_promoted).read_text(),
                                                          ["multiple_independent_invariants"])
        (self.repo / first_promoted).write_text(stopped)
        index = self.repo / "docs/plan/plan.md"
        index.write_text(index.read_text().replace("\tin_progress\n", "\treplan_required\n"))
        with chdir(self.repo):
            specification = builder.direct_active_spec(module, [first_promoted], successor_id="003",
                                                       kinds=["contract_successor"])
        request = self.file("second-promoted-reservation", {"schema_version": 1, "source_plan": first_promoted,
            "lifecycle": "active", "slug": "second-promoted-successor", "owner": "necessity-fixture-owner"})
        reserved = subprocess.run([sys.executable, str(self.repo / "scripts/restructure-plan.py"),
            "--reserve-successor-id", str(request)], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(reserved.returncode, 0, reserved.stderr)
        reservation = json.loads(reserved.stdout)
        specification.update(schema_version=4, owner_continuation_authorization=self.policy["owner_instruction"],
            dirty_product_paths=["allowed.txt"], promoted_dirty_paths=["allowed.txt"],
            successor_id_reservations=[reservation])
        specification["sources"][0].update(reason_codes=["multiple_independent_invariants"],
            original_plan_digest=digest(stopped), stopped_plan_digest=digest(stopped))
        successor = specification["successors"][0]
        original_path = successor["path"]
        successor.update(id=reservation["id"], path=reservation["path"])
        successor["content"] = successor["content"].replace(original_path, successor["path"]).replace(
            "write_scope:\n  - coupled/\n", "write_scope:\n  - allowed.txt\n").replace("focused_validation:\n",
            "implementation_mode: parent_direct\nimplementation_tier: 2\n" +
            builder.admission_block(["Preserve the exact source acceptance."], "git diff --check") +
            "focused_validation:\n", 1)
        rebuilt = builder.run_spec_data(specification, "second-managed-promotion.json")
        self.assertEqual(rebuilt.returncode, 0, rebuilt.stderr)
        with chdir(self.repo):
            journal = next(path for path in module.journal_directory().glob("*.json")
                if any(entry["path"] == successor["path"] for entry in json.loads(path.read_bytes())["operations"]))
        operations = [entry["path"] for entry in json.loads(journal.read_bytes())["operations"]]
        subprocess.run(["git", "add", "--", *operations], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish only second promoted lifecycle", "--only", "--", *operations],
                       cwd=self.repo, check=True)
        tip = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        published = subprocess.run([sys.executable, str(self.repo / "scripts/manage-plan-worktrees.py"),
            "publish", context["source_path"], "--owner-id", "necessity-fixture-owner", "--accepted-commit", tip,
            "--retain-worktree", "--transition-journal", str(journal)], cwd=self.repo, text=True, capture_output=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(published.returncode, 0, published.stderr)
        ownership_before = self.ownership.read_bytes()
        self.assertEqual(json.loads(ownership_before)["task"]["identity"]["path"], context["source_path"])
        stopped_state, stopped_lifecycle, stopped_run = self.state, self.lifecycle, self.run_id
        held = self.snapshot()["current_work"]["hold"]
        preserved = stopped_state.read_bytes()
        self.assertNotEqual(self.initialize_plan(successor["path"], "held-promoted-child", check=False).returncode, 0)
        self.state, self.lifecycle, self.run_id = stopped_state, stopped_lifecycle, stopped_run
        self.assertEqual(stopped_state.read_bytes(), preserved)
        expired = json.loads(ownership_before)
        expired["owner"]["lease_expires_at"] = int(time.time()) - 1
        self.ownership.write_text(json.dumps(context["guard"].add_content_digest(expired)))
        try:
            self.assertNotEqual(self.record("authority_revalidated",
                {"hold_digest": held["event_digest"], "evidence_digest": digest("offline restored promoted capacity")},
                check=False).returncode, 0)
            self.assertEqual(stopped_state.read_bytes(), preserved)
        finally:
            self.ownership.write_bytes(ownership_before)
        self.assertNotEqual(self.record("authority_revalidated",
            {"hold_digest": digest("different promoted hold"), "evidence_digest": digest("offline restored capacity")},
            check=False).returncode, 0)
        self.assertEqual(stopped_state.read_bytes(), preserved)
        self.record("authority_revalidated",
            {"hold_digest": held["event_digest"], "evidence_digest": digest("actual offline matching capacity recovery")})
        released = stopped_state.read_bytes()
        journal_path = Path(self.snapshot()["journal"]["path"])
        journal_before = journal_path.read_bytes()
        stopped_state.write_bytes(preserved)
        self.ownership.write_text(json.dumps(context["guard"].add_content_digest(expired)))
        try:
            self.assertNotEqual(self.cli("recover-state", stopped_state, "--run-id", stopped_run,
                                        check=False).returncode, 0)
            self.assertEqual(stopped_state.read_bytes(), preserved)
            self.assertEqual(journal_path.read_bytes(), journal_before)
        finally:
            self.ownership.write_bytes(ownership_before)
        self.cli("recover-state", stopped_state, "--run-id", stopped_run)
        self.assertEqual(stopped_state.read_bytes(), released)
        self.assertEqual(journal_path.read_bytes(), journal_before)
        current = json.loads(self.cli("current-work").stdout)
        self.assertEqual(current["current_work"]["review"]["evidence"]["finding_severities"], ["Medium"])
        self.assertEqual(current["next_action"], "initialize_verified_reconstruction_successor")
        self.assertEqual(self.snapshot()["state"], "replan_required")
        for operation in ("execution", "completion", "archive"):
            self.assertNotEqual(self.gate(operation).returncode, 0)
        self.assertEqual(self.ownership.read_bytes(), ownership_before)
        self.initialize_plan(successor["path"], "verified-second-promoted-child")
        self.assertEqual(self.snapshot()["plan_path"], successor["path"])
        self.assertEqual(json.loads(self.cli("current-work").stdout)["observed_consumption"]["reconstructions"], 2)
        self.assertEqual(stopped_state.read_bytes(), released)

    def test_real_promoted_publication_reuses_only_its_original_live_task_binding(self):
        guard = self.promoted_worktree_fixture()["guard"]
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.necessity_task_binding("docs/plan/active/002-child.md", "unrelated prospective task")
        promoted = self.snapshot()["plan_path"]
        self.route(); self.review(session="actually-managed-promoted-fixture-review")
        self.accept_and_archive(promoted)
        accepted_bytes = self.state.read_bytes()
        self.cli("recover-state", self.state, "--run-id", self.run_id)
        self.assertEqual(self.state.read_bytes(), accepted_bytes)
        self.assertNotEqual(self.gate("execution").returncode, 0)
        record = json.loads(self.ownership.read_bytes())
        record["owner"]["lease_expires_at"] = int(time.time()) - 1
        self.ownership.write_text(json.dumps(guard.add_content_digest(record)))
        self.assertNotEqual(self.gate("archive").returncode, 0)
        self.assertNotEqual(self.cli("recover-state", self.state, "--run-id", self.run_id, check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), accepted_bytes)

    def accepted_child_handoff(self):
        self.ready(); self.review()
        archive = self.accept_and_archive("docs/plan/active/001-test.md")
        self.f.child_plan.write_text(self.f.child_plan.read_text().replace("status: deferred", "status: in_progress") +
                                     "\n## Tasks\n\n- [ ] complete child requirement\n")
        (self.repo / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n002\tdocs/plan/active/002-child.md\tin_progress\n")
        self.commit("Publish accepted predecessor and pending child")
        return archive

    def test_missing_checked_index_or_symlinked_archive_cannot_admit_a_child(self):
        archive = self.accepted_child_handoff()
        accepted, accepted_bytes = self.state, self.state.read_bytes()
        registry_bytes = self.f.registry.read_bytes()
        index = self.repo / "docs/plan/checked.md"
        index_bytes = index.read_bytes()
        for fault in ("missing_checked_binding", "symlinked_checked_archive"):
            with self.subTest(fault=fault):
                if fault == "missing_checked_binding":
                    index.write_text("# Checked Plan Index\n\nid\tpath\n")
                    self.commit("Publish missing checked binding fixture")
                else:
                    checked = self.repo / archive
                    outside = self.base / "same-bytes-untrusted-archive"
                    outside.write_bytes(checked.read_bytes())
                    checked.unlink(); checked.symlink_to(outside)
                result = self.initialize_plan("docs/plan/active/002-child.md", fault, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.state.exists())
                self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
                self.assertEqual(accepted.read_bytes(), accepted_bytes)
                self.assertEqual(self.f.registry.read_bytes(), registry_bytes)
                if fault == "missing_checked_binding":
                    index.write_bytes(index_bytes)
                    self.commit("Restore published checked binding fixture")

    def test_explicit_retained_manifest_binding_cannot_be_displaced_by_an_active_file(self):
        self.ready(); self.review()
        archive = self.accept_and_archive("docs/plan/active/001-test.md")
        state = self.snapshot()
        reference = state["current_work"]["review"]["evidence"]["manifest_reference"]
        manifest = self.repo / reference["path"]
        original = manifest.read_bytes()
        active = self.repo / state["plan_path"]
        active.write_bytes(subprocess.check_output(["git", "show", f"{state['source_head']}:{state['plan_path']}"], cwd=self.repo))
        checked = self.repo / archive
        binding = {state["plan_path"]: {"path": archive, "digest": digest(checked.read_bytes())}}
        (self.repo / "docs/plan/checked.md").write_text("# Checked Plan Index\n\nid\tpath\n")
        with chdir(self.repo):
            checker = STATE_MODULE.necessity_manifest_checker()
            with self.assertRaises(checker.ValidationError):
                checker.validate_manifest(manifest, retained_plan_paths=binding)
        self.assertEqual(manifest.read_bytes(), original)
        self.assertTrue(active.is_file())

    def test_old_supplier_active_path_and_conflicting_current_index_remain_held(self):
        self.test_accepted_handoff_restores_published_pending_requirements_without_new_authority()
        primary = self.f.repo
        original_index = (primary / "docs/plan/checked.md").read_bytes()
        accepted_bytes = self.state.read_bytes()
        index = self.repo / "docs/plan/checked.md"
        index.write_bytes(original_index + b"001\tdocs/plan/checked/other/001-conflicting.md\n")
        self.commit("Publish contradictory current checkout index")
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
        self.assertEqual((primary / "docs/plan/checked.md").read_bytes(), original_index)
        index.write_bytes(original_index)
        self.commit("Restore current checkout checked index")
        supplier_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=primary, text=True).strip()
        accepted = self.state
        subprocess.run(["git", "checkout", "--detach", self.source], cwd=primary, check=True, capture_output=True)
        self.assertTrue((primary / "docs/plan/active/001-test.md").is_file())
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), accepted_bytes)
        rejected = self.initialize_plan("docs/plan/active/002-child.md", "invalid-supplier-child", check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(accepted.read_bytes(), accepted_bytes)
        subprocess.run(["git", "checkout", "--detach", supplier_head], cwd=primary, check=True, capture_output=True)
        self.initialize_plan("docs/plan/active/002-child.md", "valid-supplier-child")
        self.assertEqual(self.snapshot()["plan_path"], "docs/plan/active/002-child.md")
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["acceptance"], ["Test child acceptance."])
        self.assertEqual(restored["observed_consumption"]["formal_reviews"], 1)
        self.assertEqual(accepted.read_bytes(), accepted_bytes)

    def test_expired_real_task_lease_closes_execution_and_journal_mutation(self):
        self.setup_policy()
        guard = self.governed_checkout()
        self.initialize()
        (self.repo / "allowed.txt").write_text("actual governed product target\n")
        self.route()
        self.gate("execution", check=True)
        record = json.loads(self.ownership.read_bytes())
        record["owner"]["lease_expires_at"] = int(time.time()) - 1
        self.ownership.write_text(json.dumps(guard.add_content_digest(record)))
        before, journal = self.state.read_bytes(), Path(self.snapshot()["journal"]["path"])
        journal_before = journal.read_bytes()
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertNotEqual(self.assess(check=False).returncode, 0)
        self.assertNotEqual(self.cli("recover-state", self.state, "--run-id", self.run_id, check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(journal.read_bytes(), journal_before)
        self.assertEqual(json.loads(self.cli("current-work").stdout)["plan"], "docs/plan/active/001-test.md")

    def test_alternate_policy_cannot_execute_default_policy_head_source(self):
        self.setup_policy()
        alternate = self.repo / "docs/agent/alternate-policy.json"
        alternate.write_text(json.dumps(self.policy))
        self.policy["controller_adoption_commit"] = None
        self.policy_file.write_text(json.dumps(self.policy))
        helper = self.repo / "scripts/restructure-plan.py"
        original = helper.read_bytes()
        marker = self.base / "wrong-policy-source-effect"
        helper.write_bytes(original + f"\nopen({str(marker)!r}, 'w').close()\n".encode())
        self.source = self.commit("Publish pending default but separately adopted alternate policy")
        helper.write_bytes(original)
        result = self.cli("init", self.state, "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--plan-digest", digest(self.f.plan.read_bytes()),
            "--source-head", self.source, "--primary-invariant-digest", digest("one invariant"),
            "--lifecycle-state", self.lifecycle, "--implementation-mode", "parent_direct",
            "--reviewer-registry", self.f.registry, "--execution-policy", "docs/agent/alternate-policy.json",
            "--execution-policy-commit", self.source, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(marker.exists())
        self.assertFalse(self.state.exists())

    def test_external_schema_one_enrollment_cannot_enter_serial_execution(self):
        self.setup_policy()
        self.f.child_plan.write_text(self.f.child_plan.read_text().replace(
            "  -  docs/plan/active/001-test.md\n", "").replace("  - allowed.txt\n", "  - child.txt\n"))
        description = {"schema_version": 1, "group_id": "actual-offline-pair",
            "target_ref": subprocess.check_output(["git", "symbolic-ref", "HEAD"], cwd=self.repo, text=True).strip(),
            "declared_independence": "Disjoint allowed.txt and child.txt outputs with no member inputs.",
            "members": [{"plan_id": path.name[:3], "plan_path": path.relative_to(self.repo).as_posix(),
                "plan_digest": digest(path.read_bytes()), "write_scope_digest": canonical_digest([scope])}
                for path, scope in ((self.f.plan, "allowed.txt"), (self.f.child_plan, "child.txt"))]}
        group = self.repo / "docs/plan/execution-groups/actual-offline-pair.json"
        group.parent.mkdir(parents=True)
        group.write_text(json.dumps(description))
        self.source = self.commit("Publish externally enrolled serial-looking plans")
        with chdir(self.repo):
            enrollment = STATE_MODULE.load_parallel_plan_module().enrolled_member(self.repo, "docs/plan/active/001-test.md")
        self.assertEqual(enrollment["schema_version"], 1)
        result = self.initialize(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.state.exists())

    def test_checked_archive_index_rejects_conflicts_extra_columns_and_symlinks(self):
        self.ready(); self.review()
        archived = self.accept_and_archive("docs/plan/active/001-test.md")
        index = self.repo / "docs/plan/checked.md"
        original = index.read_text()
        for label, changed in (("conflicting identifier", original + "001\tdocs/plan/checked/other/001-other.md\n"),
                               ("extra column", original.replace(archived + "\n", archived + "\tunchecked\n"))):
            with self.subTest(label=label):
                index.write_text(changed)
                self.commit("Publish malformed checked index fixture: " + label)
                self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
                index.write_text(original)
                self.commit("Restore canonical checked index")
        outside = self.base / "unpublished-checked-index"
        outside.write_text(original)
        index.unlink()
        index.symlink_to(outside)
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)

    def test_pending_advisory_never_executes_unpublished_verifier(self):
        self.setup_policy(adopted=False)
        self.driver = self.repo / "scripts/plan-execution-state.py"
        marker = self.base / "unpublished-pending-effect"
        helper = self.repo / "scripts/restructure-plan.py"
        helper.write_text(helper.read_text() + f"\nfrom pathlib import Path\nPath({str(marker)!r}).write_text('unpublished effect')\n")
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["authority"], "advisory_only")
        self.assertEqual(restored["acceptance"], ["Test acceptance."])
        self.assertFalse(marker.exists())
        self.assertFalse(self.state.exists())

    def test_valid_timestamp_cache_cannot_substitute_for_adopted_source(self):
        import py_compile
        self.setup_policy()
        self.driver = self.repo / "scripts/plan-execution-state.py"
        helper = self.repo / "scripts/restructure-plan.py"
        original = helper.read_bytes()
        metadata = helper.stat()
        rows = original.splitlines(keepends=True)
        payload = b'open("unadopted-cache-effect", "w").close()'
        index = next(index for index, row in enumerate(rows)
                     if row.startswith(b"#") and len(row.rstrip(b"\n")) > len(payload))
        rows[index] = payload + b" " * (len(rows[index]) - len(payload) - 1) + b"\n"
        helper.write_bytes(b"".join(rows))
        os.utime(helper, ns=(metadata.st_atime_ns, metadata.st_mtime_ns))
        py_compile.compile(str(helper), doraise=True)
        helper.write_bytes(original)
        os.utime(helper, ns=(metadata.st_atime_ns, metadata.st_mtime_ns))
        self.initialize()
        self.assertEqual(self.snapshot()["schema_version"], 8)
        self.assertFalse((self.repo / "unadopted-cache-effect").exists())
        self.assertEqual(helper.read_bytes(), original)

    def test_selected_parallel_shadow_pins_its_adjacent_validation_parser(self):
        self.setup_policy()
        self.driver = self.repo / "scripts/plan-execution-state.py"
        directory = self.repo / "scripts/project_workflow"
        shadow = directory / "parallel-plan-state.py"
        parser = directory / "plan_validation_commands.py"
        shutil.copy2(self.repo / "scripts/parallel-plan-state.py", shadow)
        shutil.copy2(self.repo / "scripts/plan_validation_commands.py", parser)
        adopted = self.commit("Publish selected parallel authority and adjacent parser")
        self.policy["controller_adoption_commit"] = adopted
        self.policy_file.write_text(json.dumps(self.policy))
        self.source = self.commit("Adopt the complete selected closure")
        parser.write_text(parser.read_text() + "\n# Unadopted adjacent validation authority\n")
        self.assertNotEqual(self.initialize(check=False).returncode, 0)
        self.assertFalse(self.state.exists())

    def test_preparation_checks_adopted_guard_before_import_or_registry_creation(self):
        self.setup_policy()
        self.driver = self.repo / "scripts/plan-execution-state.py"
        marker = self.base / "unadopted-guard-effect"
        guard = self.repo / "scripts/project_workflow/worktree_guard.py"
        guard.write_text(guard.read_text() + f"\nfrom pathlib import Path\nPath({str(marker)!r}).write_text('unadopted effect')\n")
        registry = self.base / "new-registry.jsonl"
        result = self.cli("prepare-parent-direct", self.state, "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.lifecycle, "--reviewer-registry", registry,
            "--continuation-registry", self.base / "unused-continuation.json",
            "--execution-policy", "docs/agent/delegation-policy.json",
            "--execution-policy-commit", self.source, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(marker.exists())
        self.assertFalse(registry.exists())
        self.assertFalse(self.state.exists())

    def test_fresh_admission_refuses_unadopted_parallel_authority(self):
        self.setup_policy()
        self.driver = self.repo / "scripts/plan-execution-state.py"
        parallel = self.repo / "scripts/parallel-plan-state.py"
        parallel.write_text(parallel.read_text() + "\n# Unadopted parallel authority change\n")
        self.assertNotEqual(self.initialize(check=False).returncode, 0)
        self.assertFalse(self.state.exists())

    def test_preferred_guard_shadow_cannot_execute_during_preparation(self):
        self.setup_policy()
        self.driver = self.repo / "scripts/plan-execution-state.py"
        marker = self.base / "shadow-guard-effect"
        guard = self.repo / "scripts/worktree_guard.py"
        original = self.repo / "scripts/project_workflow/worktree_guard.py"
        guard.write_text(original.read_text() + f"\nfrom pathlib import Path\nPath({str(marker)!r}).write_text('shadow effect')\n")
        result = self.cli("prepare-parent-direct", self.state, "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.lifecycle, "--reviewer-registry", self.f.registry,
            "--continuation-registry", self.base / "unused-continuation.json",
            "--execution-policy", "docs/agent/delegation-policy.json",
            "--execution-policy-commit", self.source, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(marker.exists())
        self.assertFalse(self.state.exists())

    def test_generated_default_and_pending_adoption_do_not_grant_execution(self):
        self.setup_policy(owner=False, adopted=False)
        self.assertEqual(json.loads(self.cli("current-work").stdout), {})
        self.assertNotEqual(self.initialize(check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.policy.update(owner_instruction="No repetition ceilings for this offline fixture only.", owner_source="offline fixture", controller_adoption_commit=None)
        self.policy_file.write_text(json.dumps(self.policy))
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Pending adoption"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        advisory = json.loads(self.cli("current-work").stdout)
        self.assertEqual(advisory["acceptance"], ["Test acceptance."])
        self.assertEqual(advisory["controller_adoption"], "pending")
        self.assertIsNone(advisory["observed_consumption"])
        self.assertNotEqual(self.initialize(check=False).returncode, 0)
        self.assertFalse(self.state.exists())

    def test_many_retained_events_allow_necessary_review_and_exact_cache_recovery(self):
        self.ready()
        for number in range(96):
            self.assess(label=f"observed-{number}", long=True)
        before = self.state.read_bytes()
        self.assess(label="after-cache", long=True)
        latest = self.snapshot()
        journal = Path(latest["journal"]["path"])
        self.assertGreater(journal.stat().st_size, 128 * 1024)
        self.state.write_bytes(before)
        advisory = json.loads(self.cli("current-work").stdout)
        self.assertEqual(advisory["current_work"]["assessment"]["event_digest"], latest["current_work"]["assessment"]["event_digest"])
        self.assertEqual(self.state.read_bytes(), before)
        self.cli("recover-state", self.state, "--run-id", self.run_id)
        self.assertEqual(json.loads(self.state.read_bytes()), latest)
        self.review()
        self.gate("execution", check=True)
        replay = self.assess(label="after-cache", long=True, check=False)
        self.assertEqual(replay.returncode, 0, replay.stderr)
        duplicate = self.assess(label="after-cache", long=True, check=False)
        self.assertNotEqual(duplicate.returncode, 0)

    def test_review_rounds_beyond_four_and_findings_are_not_corrections(self):
        self.ready()
        for number in range(6):
            self.review(["Medium"] if number < 5 else [])
            if number < 5:
                self.assertNotEqual(self.gate().returncode, 0)
        advisory = json.loads(self.cli("current-work").stdout)
        self.assertEqual(advisory["observed_consumption"]["formal_reviews"], 6)
        self.assertEqual(advisory["observed_consumption"]["corrections_started"], 0)
        self.assertNotEqual(self.gate().returncode, 0)
        self.record("focused_validation", self.capture("focused_validation"))
        self.record("authoritative_validation", self.capture("authoritative_validation"))
        self.assertNotEqual(self.gate().returncode, 0)
        self.assertNotEqual(self.record("implementation_accepted", {"accepted_source_head": self.source}, check=False).returncode, 0)
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Reviewed product"], cwd=self.repo, check=True)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.record("implementation_accepted", {"accepted_source_head": head})
        self.gate("archive", check=True)
        (self.repo / "allowed.txt").write_text("unreviewed later target\n")
        self.assertNotEqual(self.gate("archive").returncode, 0)

    def test_actual_corrections_need_a_changed_target_and_current_clear_review(self):
        self.ready()
        self.review(["High"])
        for number in range(3):
            self.assess("correct", label=f"cause-{number}")
            assessment = self.snapshot()["current_work"]["assessment"]
            self.record("correction_started", {"assessment_digest": assessment["event_digest"]})
            started = self.snapshot()["current_work"]["open_correction"]
            evidence = {"start_digest": started["event_digest"], "change_evidence_digest": digest(f"change-{number}")}
            self.assertNotEqual(self.record("correction_completed", evidence, check=False).returncode, 0)
            (self.repo / "allowed.txt").write_text(f"actual corrected product {number}\n")
            self.record("correction_completed", evidence)
            self.assertNotEqual(self.gate().returncode, 0)
            self.review(["Medium"] if number < 2 else [])
        advisory = json.loads(self.cli("current-work").stdout)
        self.assertEqual(advisory["observed_consumption"]["corrections_completed"], 3)
        self.assertEqual(advisory["observed_consumption"]["formal_reviews"], 4)

    def test_raw_record_cannot_substitute_runtime_provenance_or_reuse_a_reviewer(self):
        self.ready()
        self.review()
        before = self.state.read_bytes()
        self.assertNotEqual(self.record("parent_review", {}, check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertNotEqual(self.review(session="necessity-review-1", check=False).returncode, 0)
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertEqual(self.snapshot()["current_work"]["formal_reviews"], 1)

    def test_truncated_tail_swapped_identity_and_contradictory_state_remain_held(self):
        self.ready()
        self.assess()
        journal = Path(self.snapshot()["journal"]["path"])
        raw = journal.read_bytes()
        with journal.open("ab") as handle:
            handle.write(b'{"partial":')
        damaged = journal.read_bytes()
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
        self.assertNotEqual(self.cli("recover-state", self.state, "--run-id", self.run_id, check=False).returncode, 0)
        self.assertEqual(journal.read_bytes(), damaged)
        journal.write_bytes(raw)
        relocated = journal.with_name("swapped")
        shutil.copy2(journal, relocated)
        os.replace(relocated, journal)
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)

    def test_generated_entrypoint_uses_same_findings_and_refusal_holds(self):
        self.ready(generated=True)
        self.review(["Medium"])
        self.reserve_review()
        reserved = self.snapshot()["current_work"]["open_review"]
        self.record("review_failed", {"reservation_digest": reserved["event_digest"], "reason": "capacity",
                                      "evidence_digest": digest("actual fixture capacity response")})
        advisory = json.loads(self.cli("current-work").stdout)
        self.assertEqual(advisory["next_action"], "resolve_actual_hold")
        self.assertEqual(advisory["current_work"]["review"]["evidence"]["finding_severities"], ["Medium"])
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertNotEqual(self.record("authoritative_validation", self.capture("authoritative_validation"), check=False).returncode, 0)


    def commit(self, message):
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", message], cwd=self.repo, check=True)
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()

    def initialize_plan(self, path, label, *, check=True):
        self.state = self.base / (label + ".json")
        self.lifecycle = self.base / (label + "-lifecycle.json")
        self.run_id = label
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        plan = self.repo / path
        invariant = next(line[19:] for line in plan.read_text().splitlines() if line.startswith("primary_invariant: "))
        return self.cli("init", self.state, "--run-id", label, "--plan", path,
            "--plan-digest", digest(plan.read_bytes()), "--source-head", self.source,
            "--primary-invariant-digest", digest(invariant), "--lifecycle-state", self.lifecycle,
            "--implementation-mode", "parent_direct", "--reviewer-registry", self.f.registry,
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source, check=check)

    def accept_and_archive(self, path):
        self.record("focused_validation", self.capture("focused_validation"))
        self.record("authoritative_validation", self.capture("authoritative_validation"))
        self.assertNotEqual(self.gate("archive").returncode, 0)
        head = self.commit("Accept the actually reviewed offline product")
        self.record("implementation_accepted", {"accepted_source_head": head})
        self.gate("completion", check=True)
        plan = self.repo / path
        text = plan.read_text().replace("- [ ] ", "- [x] ")
        if "\n## Validation Notes\n" not in text:
            text += "\n## Validation Notes\n\n"
        plan.write_text(text + "- Actual declared validation and independent offline-fixture review passed.\n")
        completed = subprocess.run([str(self.driver.with_name("complete-plan.sh")), path], cwd=self.repo, capture_output=True, text=True,
                                   env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.gate("archive", check=True)
        archived = subprocess.run([str(self.driver.with_name("finalize-active-plan.sh")), path], cwd=self.repo, capture_output=True, text=True,
                                  env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(archived.returncode, 0, archived.stderr)
        archive = next(line for line in archived.stdout.splitlines() if line.startswith("docs/plan/checked/"))
        self.gate("archive", check=True)
        self.commit("Publish actual checked lifecycle")
        return archive

    def test_accepted_handoff_restores_published_pending_requirements_without_new_authority(self):
        self.ready(); self.review()
        self.accept_and_archive("docs/plan/active/001-test.md")
        accepted_state = self.state
        accepted_bytes = self.state.read_bytes()
        self.f.child_plan.write_text(self.f.child_plan.read_text().replace("status: deferred", "status: in_progress") + "\n## Tasks\n\n- [ ] complete child requirement\n")
        (self.repo / "docs/plan/plan.md").write_text("# Active Plan\n\nid\tpath\tstatus\n002\tdocs/plan/active/002-child.md\tin_progress\n")
        self.commit("Publish accepted-to-pending task handoff")
        publication_root = self.repo
        live = publication_root / ".agent-logs"
        relocated = self.base / "published-review-logs"
        shutil.move(live, relocated)
        retired = live / "retired-tasks" / publication_root.name
        retired.parent.mkdir(parents=True)
        shutil.move(relocated, retired)
        linked = self.base / "next-task-worktree"
        subprocess.run(["git", "worktree", "add", "-qb", "next-task", str(linked), "HEAD"],
            cwd=publication_root, capture_output=True, check=True)
        self.repo = linked
        self.driver = linked / "scripts/plan-execution-state.py"
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["plan"], "docs/plan/active/002-child.md")
        self.assertEqual(restored["acceptance"], ["Test child acceptance."])
        self.assertEqual(restored["remaining_tasks"], ["complete child requirement"])
        self.assertIsNone(restored["current_work"])
        self.assertEqual(restored["observed_consumption"]["formal_reviews"], 1)
        self.assertEqual(restored["retained_execution"]["state_path"], str(accepted_state))
        self.assertTrue(Path(restored["retained_execution"]["review_evidence"]["transcript"]).is_file())
        self.assertEqual(accepted_state.read_bytes(), accepted_bytes)
        index = publication_root / "docs/plan/checked.md"
        original = index.read_bytes()
        try:
            index.write_bytes(original + b"009\tdocs/plan/checked/other/009-unpublished.md\n")
            held = self.cli("current-work", check=False)
            self.assertNotEqual(held.returncode, 0)
            self.assertEqual(accepted_state.read_bytes(), accepted_bytes)
        finally:
            index.write_bytes(original)

    def test_stale_validation_capture_cannot_be_relabelled_as_current(self):
        self.ready()
        self.review()
        capture = self.capture("focused_validation")
        foreign = dict(capture, execution_genesis_digest=digest("different execution"))
        self.assertNotEqual(self.record("focused_validation", foreign, check=False).returncode, 0)
        (self.repo / "allowed.txt").write_text("different product target\n")
        self.assertNotEqual(self.record("focused_validation", capture, check=False).returncode, 0)
        self.assertIsNone(self.snapshot()["current_work"]["focused"])

    def test_actual_archive_retains_concrete_findings_after_log_relocation(self):
        self.ready()
        self.review()
        archive = self.accept_and_archive("docs/plan/active/001-test.md")
        self.assertEqual(json.loads(self.cli("current-work").stdout)["acceptance"], ["Test acceptance."])
        live = self.repo / ".agent-logs"
        relocated = self.base / "preserved-logs"
        shutil.move(live, relocated)
        retired = live / "retired-tasks" / self.repo.name
        retired.parent.mkdir(parents=True)
        shutil.move(relocated, retired)
        recovered = json.loads(self.cli("current-work").stdout)
        transcript = self.repo / recovered["review_evidence"]["transcript"]
        messages = [json.loads(line) for line in transcript.read_text().splitlines()]
        final = next(item for item in reversed(messages) if item.get("role") == "assistant")
        self.assertIn("REVIEW-VERDICT: none", str(final["content"]))
        self.assertEqual(self.snapshot()["state"], "accepted")
        self.assertFalse((self.repo / "docs/plan/active/001-test.md").exists())
        self.assertIn(archive, (self.repo / "docs/plan/checked.md").read_text())
        transcript.write_text(transcript.read_text() + "{}\n")
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)

    def test_actual_last_archive_accepts_canonical_empty_active_index(self):
        self.ready(single=True)
        self.review()
        self.accept_and_archive("docs/plan/active/001-test.md")
        self.assertEqual((self.repo / "docs/plan/plan.md").read_text(), "# Active Plan\n\nNo active development items.\n")

    def test_five_real_reconstructions_preserve_source_journals_and_acceptance(self):
        self.setup_policy(validation=["git diff --check"])
        self.initialize()
        with chdir(self.repo):
            module = STATE_MODULE.necessity_reconstruction_module()
        spec_loader = importlib.util.spec_from_file_location("necessity_restructure_fixtures", ROOT / "tests/test-plan-restructure.py")
        fixture_module = importlib.util.module_from_spec(spec_loader)
        spec_loader.loader.exec_module(fixture_module)
        builder = fixture_module.PlanRestructureTest()
        builder.repo, builder.base = self.repo, self.base
        source_path = "docs/plan/active/001-test.md"
        retained = []
        for number in range(5):
            (self.repo / "allowed.txt").write_text(f"product awaiting reconstruction {number}\n")
            self.route()
            self.review(["Medium"], session=f"reviewed-reconstruction-{number}")
            self.assess("correct", label=f"correction-before-coupling-{number}")
            self.record("correction_started", {"assessment_digest": self.snapshot()["current_work"]["assessment"]["event_digest"]})
            started = self.snapshot()["current_work"]["open_correction"]["event_digest"]
            interruption = {"start_digest": started, "effect_evidence_digest": digest(f"observed local correction effects {number}"), "external_effects": "settled"}
            base = {"cause": f"Independently observed coupled boundaries {number}", "evidence_digest": digest(f"offline boundary observations {number}")}
            self.assertNotEqual(self.record("multiple_independent_invariants", base, check=False).returncode, 0)
            self.record("multiple_independent_invariants", dict(base, correction_interruption=interruption))
            self.assertIsNone(self.snapshot()["current_work"]["open_correction"])
            self.assertEqual(self.snapshot()["current_work"]["interrupted_correction"]["start"]["event_digest"], started)
            self.assertEqual(self.snapshot()["current_work"]["corrections_completed"], 0)
            journal = Path(self.snapshot()["journal"]["path"])
            retained.append((journal, journal.read_bytes()))
            with chdir(self.repo):
                stopped = module.derive_stopped_source_content((self.repo / source_path).read_text(), ["multiple_independent_invariants"])
            (self.repo / source_path).write_text(stopped)
            index = self.repo / "docs/plan/plan.md"
            index.write_text(index.read_text().replace("\tin_progress\n", "\treplan_required\n"))
            self.commit(f"Publish stopped source generation {number}")
            with chdir(self.repo):
                specification = builder.direct_active_spec(module, [source_path], successor_id=f"{number + 3:03d}",
                    kinds=["direct_active" if number == 0 else "contract_successor"])
            specification["schema_version"] = 4
            specification["owner_continuation_authorization"] = self.policy["owner_instruction"]
            successor = specification["successors"][0]
            successor["content"] = successor["content"].replace("write_scope:\n  - coupled/\n", "write_scope:\n  - allowed.txt\n")
            successor["content"] = successor["content"].replace("focused_validation:\n",
                "implementation_mode: parent_direct\nimplementation_tier: 2\n" +
                builder.admission_block(["Preserve the exact source acceptance."], "git diff --check") + "focused_validation:\n", 1)
            result = builder.run_spec_data(specification, f"reconstruction-{number}.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.commit(f"Publish verified successor generation {number}")
            restored_source = json.loads(self.cli("current-work").stdout)
            self.assertEqual(restored_source["plan"], source_path)
            self.assertEqual(restored_source["acceptance"], ["Test acceptance."])
            self.assertEqual(restored_source["current_work"]["review"]["evidence"]["finding_severities"], ["Medium"])
            self.assertEqual(restored_source["next_action"], "initialize_verified_reconstruction_successor")
            if number == 0:
                supplier = self.repo
                registry_bytes = self.f.registry.read_bytes()
                try:
                    self.f.registry.write_bytes(b"")
                    self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
                finally:
                    self.f.registry.write_bytes(registry_bytes)
                self.assertEqual(json.loads(self.cli("current-work").stdout)["next_action"],
                                 "initialize_verified_reconstruction_successor")
                receiver = self.base / "reconstructed-history-receiver"
                subprocess.run(["git", "worktree", "add", "--detach", str(receiver), "HEAD"],
                               cwd=supplier, check=True, capture_output=True)
                self.repo = receiver
                supplier_index = supplier / "docs/plan/replanned.md"
                original_index = supplier_index.read_bytes()
                try:
                    linked = json.loads(self.cli("current-work").stdout)
                    self.assertEqual(linked["current_work"]["review"]["event_digest"],
                                     restored_source["current_work"]["review"]["event_digest"])
                    supplier_index.write_bytes(original_index.replace(b"# Replanned Plan Index", b"# Invalid supplier history"))
                    self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
                    supplier_index.write_bytes(original_index)
                    self.assertEqual(json.loads(self.cli("current-work").stdout)["next_action"],
                                     "initialize_verified_reconstruction_successor")
                finally:
                    supplier_index.write_bytes(original_index)
                    self.repo = supplier
                    subprocess.run(["git", "worktree", "remove", str(receiver)],
                                   cwd=supplier, check=True, capture_output=True)
            source_path = successor["path"]
            self.initialize_plan(source_path, f"reconstructed-generation-{number}")
            recovered = json.loads(self.cli("current-work").stdout)
            self.assertEqual(recovered["acceptance"], ["Test acceptance."])
            self.assertEqual(recovered["observed_consumption"]["reconstructions"], number + 1)
            for path, raw in retained:
                self.assertEqual(path.read_bytes(), raw)

    def repair_classification(self):
        state = self.snapshot()
        classification = {key: True for key in (
            "bounded_write_scope", "bounded_validation_scope", "source_scope_unchanged", "validation_authority_unchanged",
            "invariant_boundaries_unchanged", "source_acceptance_unchanged", "safety_conditions_unchanged",
            "external_effect_authority_unchanged")}
        classification.update(schema_version=1, plan_path=state["plan_path"], plan_digest=state["plan_digest"],
            source_head=state["source_head"], primary_invariant_digest=state["primary_invariant_digest"],
            affected_invariant_digests=[state["primary_invariant_digest"]], independent_invariant_count=1,
            candidate_lifecycle_identity_digest=state["candidate_lifecycle_identity_digest"],
            candidate_lifecycle_digest=self.target(),
            independent_review_receipt_digest=state["current_work"]["diagnosis"]["evidence"]["review_receipt_digest"])
        return {"failure_digest": state["current_work"]["failure"]["event_digest"],
            "diagnosis_digest": state["current_work"]["diagnosis"]["event_digest"], "classification": classification,
            "repair_write_scope": ["allowed.txt"], "repair_validation": ["git diff --check"]}

    def make_repair_diagnostic(self):
        tests = self.repo / "tests"
        tests.mkdir()
        (tests / "test-repair-diagnostic.py").write_text(
            "import unittest\nfrom pathlib import Path\n"
            "class DiagnosticCase(unittest.TestCase):\n"
            "    def test_product(self):\n"
            "        self.assertEqual(Path('allowed.txt').read_text(), 'repaired\\n')\n"
            "if __name__ == '__main__': unittest.main()\n")

    def confirmed_repair_failure(self, *, generated=False):
        self.make_repair_diagnostic()
        self.setup_policy(generated=generated, validation=["git diff --check"])
        self.f.plan.write_text(self.f.plan.read_text() + "- Original stopped-source observation.\n")
        self.source = self.commit("Publish the original observation before fixture genesis")
        self.initialize()
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        self.addCleanup(pointer.unlink, missing_ok=True)
        self.addCleanup(Path(str(pointer) + ".lock").unlink, missing_ok=True)
        self.confirm_current_repair_failure()

    def confirm_current_repair_failure(self, *, diagnosis_session="independent-repair-diagnosis"):
        (self.repo / "allowed.txt").write_text("broken \n")
        if self.snapshot()["current_work"]["route"] is None:
            self.route()
        self.review()
        failed = self.capture("authoritative_validation")
        self.assertNotEqual(failed["commands"][0]["exit_status"], 0)
        self.record("authoritative_validation", failed)
        self.review(session=diagnosis_session)
        state = self.snapshot()
        self.record("failure_diagnosis", {
            "failure_digest": state["current_work"]["failure"]["event_digest"],
            "review_receipt_digest": state["current_work"]["review"]["evidence"]["receipt_digest"],
            "result": "confirmed", "invariant_digest": state["primary_invariant_digest"],
            "reproduction_digest": canonical_digest(failed)})

    def retained_repair_inputs(self):
        state = self.snapshot()
        journal = Path(state["journal"]["path"])
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        files = [self.state, journal, self.f.registry, pointer, *sorted(journal.with_name(journal.name + ".records").iterdir())]
        return {path: path.read_bytes() for path in files}

    def test_repair_declaration_rejects_unadmittable_commands_before_any_event_effect(self):
        self.confirmed_repair_failure()
        evidence = self.repair_classification()
        protected = self.retained_repair_inputs()
        selector = "python3 tests/test-repair-diagnostic.py DiagnosticCase.test_product"
        for commands in ([selector, "git diff --check"], ["true"], ["git diff --check"] * 2):
            with self.subTest(commands=commands):
                evidence["repair_validation"] = commands
                next_identity = digest(f"event-{self.serial + 1}").removeprefix("sha256:") + ".json"
                refused = self.record("repair_classification", evidence, check=False)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual(self.retained_repair_inputs(), protected)
                identities = Path(self.snapshot()["journal"]["path"] + ".records")
                self.assertFalse((identities / next_identity).exists())
        evidence["repair_validation"] = ["git diff --check"]
        self.record("repair_classification", evidence)
        self.assertEqual(self.snapshot()["state"], "repair_required")
        self.assertEqual(self.gate("repair_plan").returncode, 0)

    def historical_misplaced_selector(self, *, generated=False, commands=None):
        self.confirmed_repair_failure(generated=generated)
        return self.append_historical_repair_declaration(commands)

    def append_historical_repair_declaration(self, commands=None):
        self.review(["Medium"], session="later-review-does-not-replace-confirmed-diagnosis")
        evidence = self.repair_classification()
        evidence["repair_validation"] = commands if commands is not None else [
            "python3 tests/test-repair-diagnostic.py DiagnosticCase.test_product", "git diff --check"]
        # Build a retained pre-precheck record with the unchanged historical
        # reducer, not by providing a bypass to the new operational CLI.
        with chdir(self.repo):
            controller = load_state_module(self.driver)
            state = controller.read_state(self.state)
            event = controller.necessity_new_event(state, SimpleNamespace(event_id="retained-old-classification"),
                "repair_classification", self.target(), evidence)
            controller.necessity_append(self.state, state, event)
        return evidence

    def install_adopted_fixture(self, *, generated=False):
        source_checkout = self.repo
        installation = self.base / "adopted-controller"
        subprocess.run(["git", "worktree", "add", "--quiet", "--detach", str(installation), "HEAD"],
                       cwd=source_checkout, check=True)
        self.repo = installation
        self.f.repo = installation
        prefix = ".project-agent-workflow/scripts" if generated else "scripts"
        self.driver = installation / prefix / "plan-execution-state.py"
        self.policy_file = installation / "docs/agent/delegation-policy.json"
        self.policy = json.loads(self.policy_file.read_text())
        self.policy["controller_adoption_commit"] = self.source
        self.policy_file.write_text(json.dumps(self.policy))
        self.commit("Owner-selected offline controller adoption, independent of frozen source")
        return source_checkout

    def test_correction_requires_live_original_promoted_task_custody(self):
        self.make_repair_diagnostic()
        context = self.promoted_worktree_fixture()
        self.confirm_current_repair_failure()
        self.append_historical_repair_declaration()
        protected = self.retained_repair_inputs()
        ownership = self.ownership.read_bytes()
        self.assertNotEqual(json.loads(ownership)["task"]["identity"]["path"], self.snapshot()["plan_path"])
        source_checkout = self.install_adopted_fixture()
        arguments = ("correct-repair-validation", self.state, "--run-id", self.run_id,
                     "--event-id", "promoted-source-correction", "--source-worktree", source_checkout)
        expired = json.loads(ownership)
        expired["owner"]["lease_expires_at"] = int(time.time()) - 1
        self.ownership.write_text(json.dumps(context["guard"].add_content_digest(expired)))
        try:
            self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
            self.assertFalse(self.state.with_name(self.state.name + ".repair-validation-correction.json").exists())
            self.assertFalse(self.state.with_name(self.state.name + ".repair-validation-correction.patch").exists())
            self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        finally:
            self.ownership.write_bytes(ownership)
        corrected = json.loads(self.cli(*arguments).stdout)
        evidence = json.loads(Path(corrected["path"]).read_bytes())["evidence"]
        self.assertEqual(evidence["source_checkout"], str(source_checkout))
        self.assertEqual(evidence["source_custody_digest"], canonical_digest(json.loads(ownership)))
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        self.assertEqual(self.ownership.read_bytes(), ownership)

    def test_correction_refuses_foreign_stale_changed_authority_and_wrong_orphan(self):
        self.historical_misplaced_selector()
        protected = self.retained_repair_inputs()
        source_checkout = self.install_adopted_fixture()
        arguments = ["correct-repair-validation", self.state, "--run-id", self.run_id,
                     "--event-id", "recover-source-correction", "--source-worktree", source_checkout]
        record = self.state.with_name(self.state.name + ".repair-validation-correction.json")
        patch = self.state.with_name(self.state.name + ".repair-validation-correction.patch")
        foreign = self.base / "foreign-repository"
        foreign.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=foreign, check=True)
        alias = self.base / "source-alias"
        alias.symlink_to(source_checkout, target_is_directory=True)
        for wrong_source in (foreign, alias):
            with self.subTest(source=wrong_source):
                wrong = [*arguments[:-1], wrong_source]
                self.assertNotEqual(self.cli(*wrong, check=False).returncode, 0)
                self.assertFalse(record.exists())
                self.assertFalse(patch.exists())
        product = source_checkout / "allowed.txt"
        original_product = product.read_bytes()
        product.write_text("different retained target \n")
        try:
            self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
            self.assertFalse(patch.exists())
        finally:
            product.write_bytes(original_product)
        plan = self.repo / self.snapshot()["plan_path"]
        original_plan = plan.read_bytes()
        plan.write_bytes(original_plan.replace(b"Test acceptance.", b"A different acceptance."))
        try:
            self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
            self.assertFalse(patch.exists())
        finally:
            plan.write_bytes(original_plan)
        patch.write_bytes(b"another candidate's orphan patch\n")
        patch.chmod(0o600)
        self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
        self.assertFalse(record.exists())
        self.assertEqual(patch.read_bytes(), b"another candidate's orphan patch\n")
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        retained_patch = subprocess.check_output(["git", "--no-optional-locks", "diff", "--binary", "--full-index",
                                                 self.source, "--", "allowed.txt"], cwd=source_checkout)
        patch.write_bytes(retained_patch)
        corrected = json.loads(self.cli(*arguments).stdout)
        self.assertEqual(corrected["repair_validation"], ["git diff --check"])
        self.assertEqual(patch.read_bytes(), retained_patch)
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)

    def test_correction_never_replaces_an_arbitrary_historical_command(self):
        self.historical_misplaced_selector(commands=["python3 -c 'print(1)'", "git diff --check"])
        protected = self.retained_repair_inputs()
        source_checkout = self.install_adopted_fixture()
        refused = self.cli("correct-repair-validation", self.state, "--run-id", self.run_id,
                           "--event-id", "not-a-diagnostic", "--source-worktree", source_checkout, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(self.state.with_name(self.state.name + ".repair-validation-correction.json").exists())
        self.assertFalse(self.state.with_name(self.state.name + ".repair-validation-correction.patch").exists())
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)

    def test_corrected_repair_retains_source_and_refuses_duplicate_or_missing_patch(self):
        self.exercise_corrected_repair(generated=INSTALLED_SCRIPTS is not None)

    def test_generated_corrected_repair_composes_with_installed_authoring(self):
        self.exercise_corrected_repair(generated=True)

    def exercise_corrected_repair(self, *, generated):
        self.historical_misplaced_selector(generated=generated)
        self.assertEqual(json.loads(self.cli("current-work").stdout)["current_work"]["classification"]["evidence"]["repair_validation"][0],
            "python3 tests/test-repair-diagnostic.py DiagnosticCase.test_product")
        source_checkout = self.repo
        protected = self.retained_repair_inputs()
        source_index = Path(subprocess.check_output(
            ["git", "rev-parse", "--git-path", "index"], cwd=source_checkout, text=True).strip())
        if not source_index.is_absolute():
            source_index = source_checkout / source_index
        index_bytes = source_index.read_bytes()
        self.install_adopted_fixture(generated=generated)
        for checkout in (source_checkout, self.repo):
            plan = checkout / "docs/plan/active/001-test.md"
            text = plan.read_text().replace("status: in_progress\n", "status: deferred\n")
            if checkout == source_checkout:
                text = text.replace("status: deferred\n",
                    "status: deferred\ncompletion_deferred_reason: independently classified repair\n")
            plan.write_text(text + "- Parent recorded the repair stop before correction.\n")
            active = checkout / "docs/plan/plan.md"
            active.write_text(active.read_text().replace(
                "001\tdocs/plan/active/001-test.md\tin_progress",
                "001\tdocs/plan/active/001-test.md\tdeferred"))
        self.commit("Publish parent-recorded repair deferral before correction")
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["current_work"]["classification"]["event_digest"],
                         self.snapshot()["current_work"]["classification"]["event_digest"])
        policy_file, policy = self.policy_file, self.policy
        arguments = ("correct-repair-validation", self.state, "--run-id", self.run_id,
                     "--event-id", "immutable-correction", "--source-worktree", source_checkout)
        for checkout in (source_checkout, self.repo):
            plan = checkout / "docs/plan/active/001-test.md"
            original = plan.read_text()
            mutations = {
                "acceptance": original.replace("Test acceptance.", "Changed acceptance."),
                "original_note": original.replace("Original stopped-source observation.", "Rewritten original observation."),
                "replan": original.replace("status: deferred\n", "status: deferred\nreplan_reason_codes:\n  - scope_drift\n"),
                "shelving": original.replace("status: deferred\n", "status: deferred\nshelved_reason: changed\n"),
            }
            for name, changed in mutations.items():
                with self.subTest(checkout=checkout.name, boundary=name):
                    try:
                        plan.write_text(changed)
                        self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
                        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
                        self.assertFalse(self.state.with_name(self.state.name + ".repair-validation-correction.json").exists())
                    finally:
                        plan.write_text(original)
        # The installation has no candidate diff and cannot stand in for it.
        wrong_source = list(arguments)
        wrong_source[-1] = self.repo
        self.assertNotEqual(self.cli(*wrong_source, check=False).returncode, 0)
        corrected = json.loads(self.cli(*arguments).stdout)
        self.assertEqual(corrected["authority"], "separate_repair_only")
        self.assertEqual(corrected["repair_validation"], ["git diff --check"])
        self.assertEqual(corrected["focused_validation"],
                         ["python3 tests/test-repair-diagnostic.py DiagnosticCase.test_product"])
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        self.assertEqual(source_index.read_bytes(), index_bytes)
        record = Path(corrected["path"])
        record_bytes = record.read_bytes()
        self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
        self.assertEqual(record.read_bytes(), record_bytes)
        self.assertEqual(self.gate("repair_plan").returncode, 0)
        self.assertNotEqual(self.gate("execution").returncode, 0)
        # Later source edits do not replace the retained classified patch.
        (source_checkout / "allowed.txt").write_text("later source bytes\n")
        recovered = json.loads(self.cli("current-work").stdout)
        self.assertEqual(recovered["repair_validation_correction"]["digest"], corrected["digest"])
        patch = self.state.with_name(self.state.name + ".repair-validation-correction.patch")
        saved_patch = patch.read_bytes()
        patch.unlink()
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
        self.assertNotEqual(self.gate("repair_plan").returncode, 0)
        patch.write_bytes(saved_patch)
        patch.chmod(0o600)
        self.assertEqual(self.gate("repair_plan").returncode, 0)
        # A later separately adopted descendant must not reinterpret the saved
        # C1 policy using today's C2 working bytes or require replacing history.
        policy["controller_adoption_commit"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        policy_file.write_text(json.dumps(policy))
        self.commit("Owner-selected second offline descendant adoption")
        self.assertEqual(json.loads(self.cli("current-work").stdout)["repair_validation_correction"]["digest"], corrected["digest"])
        self.assertEqual(self.gate("repair_plan").returncode, 0)
        self.assertEqual(record.read_bytes(), record_bytes)
        self.compose_corrected_repair(corrected, generated=generated, original_inputs=protected)

    def compose_corrected_repair(self, correction, *, generated, original_inputs):
        profile = "generated" if generated else "root"
        cases = json.loads((ROOT / "tests/fixtures/plan-authoring/cases.json").read_text())["cases"]
        document = next(case["input"] for case in cases if case["expect"] == "accept" and case["input"]["profile"] == "root")
        document["profile"] = profile
        document["primary_invariant"] = "one invariant"
        document["summary"] = "Repair the classified offline fixture"
        document["summary_ja"] = "隔離fixtureの確認済み欠陥を修復する。"
        document["feasibility_evidence"] = [{"kind": "reproduced_defect",
            "evidence": "Actual git diff --check rejects the fixture's trailing whitespace."}]
        document["write_paths"][0]["path"] = "allowed.txt"
        document["witnesses"][0].update(command=correction["focused_validation"][0],
            claim="The actual unittest diagnostic checks the repaired fixture value.")
        document["witnesses"][1].update(command=correction["repair_validation"][0],
            claim="The actual diff check rejects whitespace defects in the repair.")
        document["completion_conditions"][0]["text"] = "The classified fixture contains the exact repaired value."
        document["acceptance_items"][0]["text"] = "The repaired value passes the actual focused diagnostic."
        document["acceptance_items"][1]["text"] = "The repair diff has no whitespace errors."
        document["requirements"][0]["text"] = "Repair the independently classified fixture defect."
        document["context_files"] = ["AGENTS.md"]
        document["validation"] = correction["repair_validation"]
        document["decisions"] = ["Preserve validation roles and bind the explicit existing invariant."]
        document["tasks"] = ["Repair the classified fixture value."]
        if generated:
            for key in ("implementation_tier", "implementation_risk", "implementation_ambiguity"):
                document.pop(key)
            document.update(target_json=["none"], acceptance_focus=["The classified fixture defect."],
                problem=["The actual diff check rejects the fixture's trailing whitespace."],
                goal=["Repair the value while preserving stopped history and command roles."],
                implementation_instructions=["Repair the value and run its exact focused diagnostic."],
                required_specs=sorted(self.generated_planlib.required_specs_for(document["task_types"],
                    self.repo / ".project-agent-workflow/docs/agent/spec-index.yaml")))
        authoring = self.repo / (".project-agent-workflow/scripts/create-plan.sh" if generated else "scripts/create-root-plan.py")
        source = self.file("corrected-repair-authoring", document)
        environment = os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}
        def author(*arguments):
            command = [str(authoring)] if generated else [sys.executable, str(authoring), "--root", str(self.repo)]
            result = subprocess.run([*command, *map(str, arguments)],
                                    cwd=self.repo, text=True, capture_output=True, env=environment)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()
        if generated:
            author("--check", "--input", source)
            repair_path = author("--input", source).splitlines()[-1]
        else:
            checked = author("check", "--input", source, "--print-digest")
            repair_path = author("write", "--input", source, "--expect-input-sha256", checked)
        repair_text = (self.repo / repair_path).read_text()
        with chdir(self.repo):
            repair_manifest = STATE_MODULE.necessity_reconstruction_module().parse_manifest(repair_text)
        self.assertEqual(repair_manifest["validation"], correction["repair_validation"])
        self.assertEqual(repair_manifest["focused_validation"], correction["focused_validation"])
        source_path = "docs/plan/active/001-test.md"
        source_plan = self.repo / source_path
        source_plan.write_text(source_plan.read_text().replace("status: in_progress", "status: deferred").replace(
            "primary_invariant: one invariant\n", "primary_invariant: one invariant\npredecessor_plans:\n  - " + repair_path + "\n"))
        index = self.repo / "docs/plan/plan.md"
        index.write_text(index.read_text().replace("001\t" + source_path + "\tin_progress", "001\t" + source_path + "\tdeferred"))
        self.commit("Publish checked-authoring separate repair and exact source prerequisite")
        original_state = self.state
        self.initialize_plan(repair_path, "corrected-separate-repair")
        transition = self.snapshot()["prior_execution"]["transition"]
        self.assertEqual(transition["repair_validation_correction"], {"path": correction["path"], "digest": correction["digest"]})
        self.validation_commands = correction["repair_validation"]
        self.f.plan = self.repo / repair_path
        (self.repo / "allowed.txt").write_text("repaired\n")
        self.route()
        self.review(session="corrected-repair-clearing-review")
        archive = self.accept_and_archive(repair_path)
        # A checked, accepted repair—not the correction record—permits a fresh
        # source execution. Its original stopped journal is never reopened.
        source_plan.write_text(source_plan.read_text().replace("status: deferred", "status: in_progress").replace(repair_path, archive))
        index.write_text(index.read_text().replace("001\t" + source_path + "\tdeferred", "001\t" + source_path + "\tin_progress"))
        self.commit("Publish source activation after accepted checked repair")
        self.f.plan = source_plan
        self.initialize_plan(source_path, "corrected-fresh-source")
        resumed = self.snapshot()["prior_execution"]["transition"]
        self.assertEqual(resumed["kind"], "checked_repair_resume")
        self.assertEqual(resumed["repair_validation_correction"], transition["repair_validation_correction"])
        (self.repo / "allowed.txt").write_text("repaired\nsource product completed\n")
        self.route()
        self.review(session="fresh-source-product-clearing-review")
        self.assertEqual(json.loads(self.cli("current-work").stdout)["current_work"]["review"]["evidence"]["finding_severities"], [])
        self.accept_and_archive(source_path)
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        mutable = {self.f.registry, pointer}
        self.assertEqual({path: path.read_bytes() for path in original_inputs if path not in mutable},
                         {path: raw for path, raw in original_inputs.items() if path not in mutable})
        self.assertTrue(self.f.registry.read_bytes().startswith(original_inputs[self.f.registry]))
        self.assertEqual(json.loads(pointer.read_bytes())["genesis_digest"], self.snapshot()["genesis_digest"])
        with chdir(self.repo):
            retained_source = STATE_MODULE.read_state(original_state)
            self.assertEqual(retained_source["state"], "repair_required")
            self.assertEqual(retained_source["current_work"]["review"]["evidence"]["finding_severities"], ["Medium"])
        record = Path(correction["path"])
        saved = record.read_bytes()
        record.unlink()
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
        record.write_bytes(saved)
        record.chmod(0o600)
        restored = json.loads(self.cli("current-work").stdout)
        retained = restored.get("retained_execution", restored)
        self.assertEqual(retained["state_path"], str(self.state))
        self.assertEqual(retained["current_work"]["accepted"]["target_digest"], self.snapshot()["accepted_candidate_digest"])

    def test_diagnosis_capacity_revalidation_keeps_confirmed_classification_gate(self):
        self.setup_policy(validation=["false"])
        self.initialize()
        (self.repo / "allowed.txt").write_text("offline failing product\n")
        self.route()
        self.review()
        self.record("focused_validation", self.capture("focused_validation"))
        failed = self.capture("authoritative_validation")
        self.assertEqual(failed["commands"][0]["exit_status"], 1)
        self.record("authoritative_validation", failed)
        failure = self.snapshot()["current_work"]["failure"]["event_digest"]
        self.reserve_review()
        reservation = self.snapshot()["current_work"]["open_review"]
        self.record("review_failed", {"reservation_digest": reservation["event_digest"], "reason": "unknown",
                                      "evidence_digest": digest("offline request outcome not yet settled")})
        hold = self.snapshot()["current_work"]["hold"]
        self.assertNotEqual(self.record("authority_revalidated",
            {"hold_digest": hold["event_digest"], "evidence_digest": digest("capacity available but request unknown")},
            check=False).returncode, 0)
        self.record("review_failed", {"reservation_digest": reservation["event_digest"], "reason": "capacity",
                                      "evidence_digest": digest("offline request confirmed failed for capacity")})
        hold = self.snapshot()["current_work"]["hold"]
        preserved = self.state.read_bytes()
        self.assertNotEqual(self.record("authority_revalidated",
            {"hold_digest": digest("different hold"), "evidence_digest": digest("offline restored capacity")},
            check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), preserved)
        self.record("authority_revalidated",
            {"hold_digest": hold["event_digest"], "evidence_digest": digest("offline actual restored capacity")})
        self.assertIsNone(self.snapshot()["current_work"]["hold"])
        self.assertEqual(self.snapshot()["state"], "diagnosis_required")
        self.assertEqual(self.snapshot()["current_work"]["failure"]["event_digest"], failure)
        for operation in ("execution", "completion", "archive", "repair_plan"):
            self.assertNotEqual(self.gate(operation).returncode, 0)
        preserved = self.state.read_bytes()
        self.assertNotEqual(self.record("post_authoritative_design_change",
            {"cause": "offline design drift after failure", "evidence_digest": digest("offline design drift")},
            check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), preserved)
        self.review()
        receipt = self.snapshot()["current_work"]["review"]["evidence"]["receipt_digest"]
        self.record("failure_diagnosis", {"failure_digest": failure, "review_receipt_digest": receipt,
            "result": "confirmed", "invariant_digest": self.snapshot()["primary_invariant_digest"],
            "reproduction_digest": digest("actual declared false command reproduced in offline fixture")})
        self.assertEqual(self.snapshot()["state"], "diagnosis_required")
        classification = self.repair_classification()
        classification["classification"]["affected_invariant_digests"].append(digest("coupled second invariant"))
        classification["classification"]["independent_invariant_count"] = 2
        self.record("repair_classification", classification)
        self.assertEqual(self.snapshot()["state"], "replan_required")
        self.assertEqual(self.snapshot()["replan_reason_codes"], ["multiple_independent_invariants"])
        self.assertEqual(self.snapshot()["current_work"]["failure"]["event_digest"], failure)

    def test_matching_hold_revalidation_preserves_each_stopped_phase(self):
        for mode in ("supported_reconstruction", "independent_repair", "coupled_reconstruction"):
            with self.subTest(mode=mode):
                fixture = NecessityExecutionTest()
                fixture.setUp()
                try:
                    if mode == "supported_reconstruction":
                        fixture.ready()
                        fixture.review(["Medium"])
                    else:
                        fixture.setup_policy(validation=["false"])
                        fixture.initialize()
                        (fixture.repo / "allowed.txt").write_text("offline failing target\n")
                        fixture.route()
                        fixture.review()
                        fixture.record("focused_validation", fixture.capture("focused_validation"))
                        fixture.record("authoritative_validation", fixture.capture("authoritative_validation"))
                        fixture.review()
                        work = fixture.snapshot()["current_work"]
                        fixture.record("failure_diagnosis", {"failure_digest": work["failure"]["event_digest"],
                            "review_receipt_digest": work["review"]["evidence"]["receipt_digest"], "result": "confirmed",
                            "invariant_digest": fixture.snapshot()["primary_invariant_digest"],
                            "reproduction_digest": digest("actual offline false command")})
                    fixture.reserve_review()
                    reservation = fixture.snapshot()["current_work"]["open_review"]
                    fixture.record("review_failed", {"reservation_digest": reservation["event_digest"], "reason": "capacity",
                                                     "evidence_digest": digest("settled offline capacity failure")})
                    if mode == "supported_reconstruction":
                        fixture.record("scope_drift", {"cause": "offline source boundary changed while capacity held",
                                                     "evidence_digest": digest("offline boundary observation")})
                    else:
                        classification = fixture.repair_classification()
                        if mode == "coupled_reconstruction":
                            classification["classification"]["affected_invariant_digests"].append(digest("second invariant"))
                            classification["classification"]["independent_invariant_count"] = 2
                        fixture.record("repair_classification", classification)
                    stopped = fixture.snapshot()
                    preserved = fixture.state.read_bytes()
                    self.assertNotEqual(fixture.record("authority_revalidated",
                        {"hold_digest": digest("unrelated hold"), "evidence_digest": digest("offline restored capacity")},
                        check=False).returncode, 0)
                    self.assertEqual(fixture.state.read_bytes(), preserved)
                    fixture.record("authority_revalidated", {"hold_digest": stopped["current_work"]["hold"]["event_digest"],
                                                             "evidence_digest": digest("offline actual capacity recovery")})
                    restored = fixture.snapshot()
                    self.assertIsNone(restored["current_work"]["hold"])
                    self.assertEqual(restored["state"], stopped["state"])
                    for field in ("failure", "diagnosis", "classification", "review"):
                        self.assertEqual(restored["current_work"][field], stopped["current_work"][field])
                    self.assertEqual(restored["replan_reason_codes"], stopped["replan_reason_codes"])
                    self.assertEqual(restored["repair_reason_codes"], stopped["repair_reason_codes"])
                    for operation in ("execution", "completion", "archive"):
                        self.assertNotEqual(fixture.gate(operation).returncode, 0)
                    preserved = fixture.state.read_bytes()
                    self.assertNotEqual(fixture.record("correction_started", {"assessment_digest": digest("no product authority")},
                                                      check=False).returncode, 0)
                    self.assertEqual(fixture.state.read_bytes(), preserved)
                    self.assertNotEqual(fixture.record("authority_revalidated",
                        {"hold_digest": stopped["current_work"]["hold"]["event_digest"],
                         "evidence_digest": digest("already settled capacity")}, check=False).returncode, 0)
                    self.assertEqual(fixture.state.read_bytes(), preserved)
                    if mode == "independent_repair":
                        self.assertEqual(fixture.gate("repair_plan").returncode, 0)
                    else:
                        self.assertNotEqual(fixture.gate("repair_plan").returncode, 0)
                finally:
                    fixture.tearDown()
                    fixture.doCleanups()

    def test_confirmed_coupled_failure_requires_reconstruction_not_independent_repair(self):
        command = "python3 -c 'from pathlib import Path; assert Path(\"allowed.txt\").read_text() == \"repaired\\n\"'"
        self.setup_policy(validation=[command]); self.initialize()
        (self.repo / "allowed.txt").write_text("broken\n")
        self.route(); self.review()
        capture = self.capture("authoritative_validation")
        self.assertNotEqual(capture["commands"][0]["exit_status"], 0)
        self.record("authoritative_validation", capture)
        self.review()
        state = self.snapshot()
        self.record("failure_diagnosis", {"failure_digest": state["current_work"]["failure"]["event_digest"],
            "review_receipt_digest": state["current_work"]["review"]["evidence"]["receipt_digest"],
            "result": "confirmed", "invariant_digest": state["primary_invariant_digest"],
            "reproduction_digest": canonical_digest(capture)})
        evidence = self.repair_classification()
        evidence["classification"].update(affected_invariant_digests=[state["primary_invariant_digest"], digest("second independently observed affected invariant")], independent_invariant_count=2)
        self.record("repair_classification", evidence)
        self.assertEqual(self.snapshot()["state"], "replan_required")
        self.assertEqual(self.snapshot()["replan_reason_codes"], ["multiple_independent_invariants"])
        self.assertNotEqual(self.gate("repair_plan").returncode, 0)

    def test_transcript_only_native_review_restores_findings_with_missing_hook_explicit(self):
        self.ready(); self.reserve_review()
        receipt, manifest = self.receipt(["Medium"], session="transcript-only-review")
        payload, receipt_payload = json.loads(manifest.read_text()), json.loads(receipt.read_text())
        transcript_digest = self.f.write_review_transcript(manifest.parent, payload["run_id"], "transcript-only-review", verdict_message(["Medium"]),
            extra_records=[{"schema_version": 1, "record_type": "review_packet_start", "created_at": "2026-08-23T00:00:01Z",
                "run_id": payload["run_id"], "turn_id": "turn-1", "role": "system_event", "content": "{}",
                "metadata": {"session_id": "transcript-only-review", "review_packet_digest": receipt_payload["packet_digest"], "inherited_turns": 0}}])
        payload.update(hook_event_log=None, raw_logs=["raw/transcript.jsonl"], missing_sources=["codex_hooks"])
        payload["coverage"]["codex_hooks"] = {"present": False, "path": None, "status": "missing", "redaction_status": "not_applicable"}
        payload["resource_observations"]["evidence_digests"].update(codex_hooks=None, external_transcript=transcript_digest)
        manifest.write_text(json.dumps(payload))
        receipt_payload["inheritance_evidence_digest"] = transcript_digest
        receipt.write_text(json.dumps(receipt_payload))
        self.cli("review", self.state, "--run-id", self.run_id, "--event-id", "transcript-only-result",
            "--implementation-mode", "parent_direct", "--review-receipt", receipt, "--review-resource-manifest", manifest,
            "--reviewer-registry", self.f.registry, "--lifecycle-state", self.lifecycle,
            "--invariant-digest", digest("one invariant"), "--finding-severity", "Medium")
        before = self.state.read_bytes()
        restored = json.loads(self.cli("current-work").stdout)
        self.assertIsNone(restored["review_evidence"]["hook_events"])
        self.assertEqual(restored["current_work"]["review"]["evidence"]["finding_severities"], ["Medium"])
        self.assertEqual(restored["acceptance"], ["Test acceptance."])
        self.assertEqual(self.state.read_bytes(), before)

    def test_failure_needs_fresh_post_failure_diagnosis_without_three_attempt_ceiling(self):
        command = "python3 -c 'import pathlib,sys; sys.exit(0 if pathlib.Path(\"allowed.txt\").read_text() == \"repaired\\n\" else 1)'"
        self.setup_policy(validation=[command, "git diff --check"])
        self.initialize()
        (self.repo / "allowed.txt").write_text("broken\n")
        self.route()
        self.review()
        capture = self.capture("authoritative_validation")
        self.assertEqual([c["exit_status"] for c in capture["commands"]], [1])
        self.record("authoritative_validation", capture)
        failure = self.snapshot()["current_work"]["failure"]
        def diagnosis():
            return {"failure_digest": failure["event_digest"],
                    "review_receipt_digest": self.snapshot()["current_work"]["review"]["evidence"]["receipt_digest"],
                    "result": "confirmed", "invariant_digest": digest("one invariant"),
                    "reproduction_digest": canonical_digest(capture)}
        self.assertNotEqual(self.record("failure_diagnosis", diagnosis(), check=False).returncode, 0)
        for number in range(5):
            self.review()
            evidence = diagnosis()
            evidence["result"] = "inconclusive" if number < 4 else "confirmed"
            self.record("failure_diagnosis", evidence)
            if number < 4:
                self.assertEqual(self.snapshot()["state"], "diagnosis_required")
                self.assertNotEqual(self.record("failure_diagnosis", evidence, check=False).returncode, 0)
        self.assertEqual(self.snapshot()["current_work"]["diagnosis_attempts"], 5)
        self.assertEqual(self.snapshot()["state"], "diagnosis_required")
        self.assess("correct", label="confirmed-independent-cause")
        self.assertNotEqual(self.record("correction_started", {"assessment_digest": self.snapshot()["current_work"]["assessment"]["event_digest"]}, check=False).returncode, 0)
        self.assertNotEqual(self.record("authoritative_validation", capture, check=False).returncode, 0)
        self.record("repair_classification", self.repair_classification())
        self.assertEqual(self.snapshot()["state"], "repair_required")
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertNotEqual(self.gate("archive").returncode, 0)
        events = [json.loads(line) for line in Path(self.snapshot()["journal"]["path"]).read_text().splitlines()[1:]]
        failures = [event for event in events if event["event_type"] == "authoritative_validation"]
        self.assertEqual(failures[0]["evidence"]["commands"][0]["exit_status"], 1)
        stopped_state = self.state
        stopped_journal = Path(self.snapshot()["journal"]["path"])
        stopped_bytes = stopped_journal.read_bytes()
        source_path = "docs/plan/active/001-test.md"
        repair_path = "docs/plan/active/002-child.md"
        source_plan = self.repo / source_path
        repair_plan = self.repo / repair_path
        source_plan.write_text(source_plan.read_text().replace("status: in_progress", "status: deferred").replace(
            "primary_invariant: one invariant\n", "primary_invariant: one invariant\npredecessor_plans:\n  - " + repair_path + "\n"))
        repair_plan.write_text(source_plan.read_text().replace("status: deferred", "status: in_progress").replace(
            "predecessor_plans:\n  - " + repair_path + "\n", ""))
        repair_plan.write_text(repair_plan.read_text().replace(
            "validation:\n" + "".join("  - " + value + "\n" for value in self.validation_commands),
            "validation:\n  - git diff --check\n"))
        (self.repo / "docs/plan/plan.md").write_text("# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path + "\tdeferred\n002\t" + repair_path + "\tin_progress\n")
        self.commit("Publish the separately classified repair prerequisite")
        verifier = self.repo / "scripts/restructure-plan.py"
        original_verifier = verifier.read_bytes()
        original_driver = self.driver
        marker = self.base / "unadopted-verifier-executed"
        verifier.write_text(verifier.read_text() + "\nfrom pathlib import Path\nPath(" + repr(str(marker)) + ").write_text('unadopted verifier executed')\n")
        self.driver = self.repo / "scripts/plan-execution-state.py"
        self.assertNotEqual(self.initialize_plan(repair_path, "invalid-unadopted-verifier", check=False).returncode, 0)
        self.assertFalse(marker.exists())
        self.assertFalse(self.state.exists())
        verifier.write_bytes(original_verifier)
        self.driver = original_driver
        self.initialize_plan(repair_path, "separate-repair")
        self.validation_commands = ["git diff --check"]
        (self.repo / "allowed.txt").write_text("repaired\n")
        self.route()
        self.review(session="separate-repair-clearing-review")
        archive = self.accept_and_archive(repair_path)
        unrelated_path = "docs/plan/active/003-independent.md"
        unrelated = self.repo / unrelated_path
        unrelated.write_text((self.repo / archive).read_text().replace("status: checked", "status: in_progress").replace(
            "validation:\n" + "".join("  - " + command + "\n" for command in self.validation_commands), "validation:\n  - true\n  - git diff --check\n"))
        (self.repo / "docs/plan/plan.md").write_text("# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path + "\tdeferred\n003\t" + unrelated_path + "\tin_progress\n")
        self.commit("Publish independently admitted work between repair and source resumption")
        old_registry = self.f.registry
        empty_registry = self.base / "replacement-reviewer-registry.jsonl"
        self.cli("registry-init", "--output", empty_registry)
        self.f.registry = empty_registry
        self.assertNotEqual(self.initialize_plan(unrelated_path, "invalid-registry-reset", check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.f.registry = old_registry
        self.initialize_plan(unrelated_path, "unrelated-completed-work")
        original_commands = [command, "git diff --check"]
        self.validation_commands = ["true", "git diff --check"]
        (self.repo / "allowed.txt").write_text("independently completed product\n")
        self.route(); self.review(session="unrelated-work-clearing-review")
        self.review(["Medium"], session="unresolved-intervening-review")
        unfinished_state, unfinished_lifecycle, unfinished_run = self.state, self.lifecycle, self.run_id
        saved_source, saved_unrelated = source_plan.read_bytes(), unrelated.read_bytes()
        index = self.repo / "docs/plan/plan.md"
        saved_index = index.read_bytes()
        source_plan.write_text(source_plan.read_text().replace("status: deferred", "status: in_progress").replace(repair_path, archive))
        unrelated.write_text(unrelated.read_text().replace("status: in_progress", "status: deferred"))
        index.write_text("# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path + "\tin_progress\n003\t" + unrelated_path + "\tdeferred\n")
        self.commit("Probe ancestor resumption while current work is unfinished")
        self.assertNotEqual(self.initialize_plan(source_path, "invalid-abandoned-current-work", check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        source_plan.write_bytes(saved_source); unrelated.write_bytes(saved_unrelated); index.write_bytes(saved_index)
        self.commit("Restore the still-owned unfinished task lifecycle")
        self.state, self.lifecycle, self.run_id = unfinished_state, unfinished_lifecycle, unfinished_run
        self.source = self.snapshot()["source_head"]
        self.assess("correct", label="resolve-intervening-medium-finding")
        self.record("correction_started", {"assessment_digest": self.snapshot()["current_work"]["assessment"]["event_digest"]})
        started = self.snapshot()["current_work"]["open_correction"]
        (self.repo / "allowed.txt").write_text("independently corrected intervening product\n")
        self.record("correction_completed", {"start_digest": started["event_digest"], "change_evidence_digest": digest("actual intervening product correction")})
        self.review(session="corrected-intervening-clearing-review")
        self.accept_and_archive(unrelated_path)
        self.validation_commands = original_commands
        # Neither an active predecessor nor a checked archive label alone can reopen the source.
        source_plan.write_text(source_plan.read_text().replace("status: deferred", "status: in_progress"))
        (self.repo / "docs/plan/plan.md").write_text("# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path + "\tin_progress\n")
        self.commit("Attempt source activation before rebinding its checked prerequisite")
        self.assertNotEqual(self.initialize_plan(source_path, "invalid-source-resume", check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        source_plan.write_text(source_plan.read_text().replace(repair_path, archive))
        self.commit("Publish exact checked-repair source activation")
        checked = self.repo / archive
        checked_bytes = checked.read_bytes()
        index = self.repo / "docs/plan/checked.md"
        index_bytes = index.read_bytes()
        for corruption in ("changed_repair_acceptance", "invalid_checked_header"):
            with self.subTest(corruption=corruption):
                if corruption == "changed_repair_acceptance":
                    checked.write_bytes(checked_bytes.replace(b"acceptance:\n  - Test acceptance.",
                                                              b"acceptance:\n  - Changed unreviewed repair acceptance."))
                else:
                    index.write_bytes(index_bytes.replace(b"# Checked Plan Index", b"# Invalid Header"))
                self.commit("Publish corrupt checked repair fixture: " + corruption)
                try:
                    refused = self.initialize_plan(source_path, corruption, check=False)
                    self.assertNotEqual(refused.returncode, 0)
                    self.assertFalse(self.state.exists())
                    self.assertEqual(stopped_journal.read_bytes(), stopped_bytes)
                finally:
                    checked.write_bytes(checked_bytes); index.write_bytes(index_bytes)
                    self.commit("Restore exact checked repair custody")
        with chdir(self.repo):
            current_pointer = STATE_MODULE.necessity_pointer(self.repo)
            intervening = STATE_MODULE.read_state(Path(current_pointer["state_path"]))
        evidence = intervening["current_work"]["review"]["evidence"]
        manifest_path = self.repo / evidence["manifest_reference"]["path"]
        manifest = json.loads(manifest_path.read_bytes())
        transcript = manifest_path.parent / manifest["transcript_log"]
        transcript_bytes = transcript.read_bytes()
        transcript.write_bytes(transcript_bytes + b"{}\n")
        try:
            refused = self.initialize_plan(source_path, "invalid-intervening-review-custody", check=False)
            self.assertNotEqual(refused.returncode, 0)
            self.assertFalse(self.state.exists())
            self.assertEqual(stopped_journal.read_bytes(), stopped_bytes)
        finally:
            transcript.write_bytes(transcript_bytes)
        self.initialize_plan(source_path, "fresh-source-resume")
        self.assertEqual(self.snapshot()["prior_execution"]["transition"]["kind"], "checked_repair_resume")
        self.assertEqual(stopped_journal.read_bytes(), stopped_bytes)
        with chdir(self.repo):
            self.assertEqual(STATE_MODULE.read_state(stopped_state)["state"], "repair_required")
        (self.repo / "allowed.txt").write_text("repaired\nsource continuation\n")
        self.route()
        self.review(session="resumed-source-independent-review")
        recovered = json.loads(self.cli("current-work").stdout)
        self.assertEqual(recovered["acceptance"], ["Test acceptance."])
        self.assertEqual(recovered["observed_consumption"]["diagnosis_attempts"], 5)
        self.assertEqual(recovered["observed_consumption"]["formal_reviews"], 11)

    def exercise_versioned_repair_metadata_composition(self, *, generated=False, nested_repair=False):
        """Real managed publication/recovery; all reviewer receipts are offline fixtures."""
        global STATE_MODULE
        original_api = STATE_MODULE
        self.addCleanup(setattr, sys.modules[__name__], "STATE_MODULE", original_api)
        runtime = INSTALLED_SCRIPTS or ROOT / ("template/.project-agent-workflow/scripts" if generated else "scripts")
        helper_relative = "repair_validation.py" if generated else "project_workflow/repair_validation.py"
        installed = {relative: (runtime / relative).read_bytes()
                     for relative in ("restructure-plan.py", helper_relative)}
        context = self.promoted_worktree_fixture(generated=generated, legacy_repair_control=True,
                                                 large_repair_source=True)
        if nested_repair:
            self.repair_proposal_content = re.sub(
                r"(?m)^primary_invariant: .+$",
                "primary_invariant: the separate repair restores its original source prerequisite",
                self.repair_proposal_content, count=1)
        STATE_MODULE = load_state_module(self.driver)
        source, publication = self.repo, self.publication_repo
        source_path, task_path = context["successor"]["path"], context["source_path"]
        repair_path = "docs/plan/active/002-child.md"
        prefix = self.driver.parent.relative_to(source)
        source_ref = subprocess.check_output(["git", "symbolic-ref", "HEAD"], cwd=publication, text=True).strip()
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        self.route()
        self.review(["Medium"], session="versioned-source-before-bounded-correction")
        self.assess("correct", label="preserve-one-versioned-source-invariant")
        self.record("correction_started", {"assessment_digest": self.snapshot()["current_work"]["assessment"]["event_digest"]})
        correction = self.snapshot()["current_work"]["open_correction"]["event_digest"]
        (source / "allowed.txt").write_text("actual first bounded correction\n")
        self.record("correction_completed", {"start_digest": correction, "change_evidence_digest": digest("actual correction bytes")})
        self.confirm_current_repair_failure()
        self.record("repair_classification", self.repair_classification())
        stopped = self.snapshot()
        source_state = self.state
        with chdir(source):
            source_pointer = STATE_MODULE.necessity_index(source)
        source_owned = json.loads(self.ownership.read_bytes())
        protected = {path: path.read_bytes() for path in (
            source_state, Path(stopped["journal"]["path"]), self.ownership,
            source / source_path, source / "docs/plan/plan.md", source / "allowed.txt")}
        with chdir(source):
            index = Path(STATE_MODULE.git_output(source, "rev-parse", "--git-path", "index").decode().strip())
        if not index.is_absolute():
            index = source / index
        protected[index] = index.read_bytes()
        pointer_before = source_pointer.read_bytes()
        original_acceptance = json.loads(self.cli("current-work").stdout)["acceptance"]
        self.assertGreater(stopped["current_work"]["formal_reviews"], 0)
        self.assertGreater(stopped["current_work"]["corrections_completed"], 0)
        with chdir(source):
            self.assertIsNone(STATE_MODULE.necessity_repair_validation().read_correction(STATE_MODULE, stopped))

        def prepare(task, owner, *, direct=False):
            selector = ["--direct-task", task] if direct else [task]
            process = subprocess.run([sys.executable, "-B", str(publication / prefix / "manage-plan-worktrees.py"),
                "prepare", *selector, "--source-ref", source_ref, "--allowed-root", str(self.base / "managed-tasks"),
                "--owner-id", owner, "--purpose", "Exercise versioned separate-repair metadata with original stopped evidence."],
                cwd=publication, text=True, capture_output=True, env=environment)
            self.assertEqual(process.returncode, 0, process.stderr)
            prepared = json.loads(process.stdout)
            checkout = Path(prepared["worktree"])
            bound = json.loads(Path(prepared["record"]).read_bytes())
            for label, path in context["guard"].metadata_paths(context["guard"].repository_identity(checkout), bound["task"]).items():
                if label != "directory":
                    self.addCleanup(path.unlink, missing_ok=True)
            return checkout, prepared

        def commit(checkout, message):
            subprocess.run(["git", "add", "--all"], cwd=checkout, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-qm", message], cwd=checkout, check=True, capture_output=True)
            return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()

        def publish(task, owner, checkout, prepared, *, direct=False):
            tip = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
            selector = ["--direct-task", task] if direct else [task]
            process = subprocess.run([sys.executable, "-B", str(checkout / prefix / "manage-plan-worktrees.py"),
                "publish", *selector, "--owner-id", owner, "--accepted-commit", tip],
                cwd=checkout, text=True, capture_output=True, env=environment)
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertTrue(json.loads(process.stdout)["worktree_removed"])
            self.assertTrue(json.loads(process.stdout)["branch_removed"])
            self.assertFalse(checkout.exists())
            self.assertNotEqual(subprocess.run(["git", "show-ref", "--verify", "--quiet", prepared["branch_ref"]],
                                               cwd=publication, capture_output=True).returncode, 0)

        def select(checkout):
            global STATE_MODULE
            self.repo = self.f.repo = checkout
            self.driver = checkout / prefix / "plan-execution-state.py"
            STATE_MODULE = load_state_module(self.driver)
            self.policy_file = checkout / "docs/agent/delegation-policy.json"
            self.f.plan, self.f.child_plan = checkout / source_path, checkout / repair_path

        def assert_source_held():
            for path, original in protected.items():
                self.assertEqual(path.read_bytes(), original, str(path))

        def exercise_metadata_recovery(reader, checkout, request_path, specification, unavailable, original_source):
            pointer = source_pointer.read_bytes()
            with chdir(checkout):
                for phase in ("after_journal", "after_temps", "after_operation_1", "after_operation_2", "after_commit_point"):
                    with self.subTest(repair_operation=specification["operation"], repair_recovery_phase=phase):
                        request_path.write_text(json.dumps(specification))
                        with self.assertRaises(reader.SimulatedCrash):
                            reader.execute(request_path, crash_phase=phase)
                        journals = list(reader.journal_directory().glob("*.json"))
                        self.assertEqual(len(journals), 1)
                        journal = journals[0]
                        payload = json.loads(journal.read_bytes())
                        self.assertGreater(journal.stat().st_size, 1_048_576)
                        request_path.unlink()
                        hidden = []
                        unrelated = reader.repair_actor_record()[0].parent / (
                            "unrelated-repair-recovery-" + digest(str(self.base)).split(":")[1] + ".json")
                        with unrelated.open("x") as stream:
                            os.chmod(unrelated, 0o600)
                            stream.write("{not a custody record")
                        try:
                            for path in unavailable:
                                destination = path.with_name(path.name + ".temporarily-unavailable")
                                path.rename(destination)
                                hidden.append((path, destination))
                            interrupted = {"after_operation_2": "rollback_after_operation_1",
                                           "after_commit_point": "replay_before_verify"}.get(phase)
                            if interrupted:
                                with self.assertRaises(reader.SimulatedCrash):
                                    reader.recover_transaction(journal, payload["journal_identity"], crash_phase=interrupted)
                            reader.recover_transaction(journal, payload["journal_identity"])
                            reader.recover_transaction(journal, payload["journal_identity"])
                        finally:
                            unrelated.unlink(missing_ok=True)
                            for path, destination in reversed(hidden):
                                destination.rename(path)
                        self.assertEqual(json.loads(journal.read_bytes())["phase"],
                                         "complete" if phase == "after_commit_point" else "rolled_back")
                        assert_source_held()
                        self.assertEqual(source_pointer.read_bytes(), pointer)
                        if phase != "after_commit_point":
                            self.assertEqual((checkout / source_path).read_bytes(), original_source)
                            journal.unlink()


        declaration, declaration_record = prepare("versioned-repair-declaration", "versioned-declaration-owner", direct=True)
        proposal = self.repair_proposal_content.replace("status: in_progress\n", "status: deferred\n"
            "completion_deferred_reason: publish the classified source prerequisite before admitting this repair\n", 1)
        (declaration / repair_path).write_text(proposal)
        request = self.file("versioned-repair-metadata", {
            "schema_version": 3, "operation": "bind_independent_repair",
            "source_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=declaration, text=True).strip(),
            "repair": {"plan_path": source_path, "source_execution_state": str(source_state),
                       "source_worktree": str(source), "repair_plan_path": repair_path, "control_worktree": None,
                       "completion_deferred_reason": "the confirmed single-invariant defect requires its classified separate repair"}})
        before = (declaration / source_path).read_bytes()
        rejected = subprocess.run([sys.executable, str(declaration / prefix / "restructure-plan.py"), str(request)],
                                   cwd=declaration, text=True, capture_output=True, env=environment)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual((declaration / source_path).read_bytes(), before)
        assert_source_held()
        for relative, data in installed.items():
            (declaration / prefix / relative).write_bytes(data)
        code_commit = commit(declaration, "Install the actual repair-metadata and pin-inheritance implementation")
        value = json.loads(request.read_bytes())
        value["source_head"] = code_commit
        value["repair"]["control_worktree"] = str(source)
        request.write_text(json.dumps(value))
        spec = importlib.util.spec_from_file_location("versioned_actual_repair_metadata", declaration / prefix / "restructure-plan.py")
        reader = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = reader
        with chdir(declaration):
            spec.loader.exec_module(reader)
            for label, change in (
                ("wrong-source-canonical-stop", lambda data: data["repair"].update(source_execution_state=str(context["predecessor_state"]))),
                ("wrong-frozen-source", lambda data: data["repair"].update(source_worktree=str(publication))),
                ("invalid-schema-four-repair", lambda data: data.update(schema_version=4)),
            ):
                altered = json.loads(json.dumps(value))
                change(altered)
                bad_request = self.file("repair-refusal-" + label, altered)
                refused = subprocess.run([sys.executable, str(declaration / prefix / "restructure-plan.py"), str(bad_request)],
                                         cwd=declaration, text=True, capture_output=True, env=environment)
                self.assertNotEqual(refused.returncode, 0, label)
                self.assertEqual((declaration / source_path).read_bytes(), before)
                self.assertEqual(source_pointer.read_bytes(), pointer_before)
                assert_source_held()
            candidate_path = source / "allowed.txt"
            candidate_original = candidate_path.read_bytes()
            candidate_path.write_text("unclassified source drift\n")
            try:
                refused = subprocess.run([sys.executable, str(declaration / prefix / "restructure-plan.py"), str(request)],
                                         cwd=declaration, text=True, capture_output=True, env=environment)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual((declaration / source_path).read_bytes(), before)
                self.assertEqual(source_pointer.read_bytes(), pointer_before)
            finally:
                candidate_path.write_bytes(candidate_original)
            marker = self.base / "mutable-actor-guard-executed"
            guard_path = next(declaration / relative for relative, physical in STATE_MODULE.necessity_control_paths(declaration)
                              if physical.name == "worktree_guard.py")
            guard_bytes = guard_path.read_bytes()
            guard_path.write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('untrusted callback')\n")
            try:
                refused = subprocess.run([sys.executable, str(declaration / prefix / "restructure-plan.py"), str(request)],
                                         cwd=declaration, text=True, capture_output=True, env=environment)
                self.assertNotEqual(refused.returncode, 0)
                self.assertFalse(marker.exists())
                self.assertEqual((declaration / source_path).read_bytes(), before)
                self.assertEqual(source_pointer.read_bytes(), pointer_before)
            finally:
                guard_path.write_bytes(guard_bytes)
            assert_source_held()
            exercise_metadata_recovery(reader, declaration, request, value, [source_state], before)
        commit(declaration, "Publish the exact non-runnable classified repair prerequisite")
        publish("versioned-repair-declaration", "versioned-declaration-owner", declaration, declaration_record, direct=True)
        assert_source_held()

        adoption, adoption_record = prepare("versioned-repair-control-adoption", "versioned-adoption-owner", direct=True)
        policy_file = adoption / "docs/agent/delegation-policy.json"
        policy = json.loads(policy_file.read_bytes())
        policy["controller_adoption_commit"] = code_commit
        policy_file.write_text(json.dumps(policy))
        commit(adoption, "Adopt only the accepted descendant repair controller snapshot")
        publish("versioned-repair-control-adoption", "versioned-adoption-owner", adoption, adoption_record, direct=True)
        activation, activation_record = prepare("versioned-repair-plan-activation", "versioned-repair-activation-owner", direct=True)
        (activation / repair_path).write_text(self.repair_proposal_content)
        active = activation / "docs/plan/plan.md"
        active.write_text(active.read_text().replace(repair_path + "\tdeferred", repair_path + "\tin_progress"))
        commit(activation, "Admit only the separate repair after controller adoption")
        publish("versioned-repair-plan-activation", "versioned-repair-activation-owner", activation, activation_record, direct=True)
        assert_source_held()

        repair, repair_record = prepare(repair_path, "versioned-repair-owner")
        select(repair)
        self.initialize_plan(repair_path, "versioned-actually-adopted-independent-repair")
        linked = self.snapshot()
        self.assertEqual(linked["prior_execution"]["transition"], {
            "kind": "independent_repair", "source_genesis_digest": stopped["genesis_digest"],
            "classification_digest": stopped["current_work"]["classification"]["event_digest"]})
        self.assertNotEqual(linked["execution_policy"]["digest"], stopped["execution_policy"]["digest"])
        self.assertEqual(linked["prior_execution"]["cumulative_known"]["corrections_completed"],
                         stopped["current_work"]["corrections_completed"])
        if nested_repair:
            self.confirm_current_repair_failure(diagnosis_session="nested-repair-independent-diagnosis")
            self.record("repair_classification", self.repair_classification())
            failed_repair = self.snapshot()
            failed_repair_state = self.state
            protected[failed_repair_state] = failed_repair_state.read_bytes()
            protected[Path(failed_repair["journal"]["path"])] = Path(failed_repair["journal"]["path"]).read_bytes()
            held_repair = {path: path.read_bytes() for path in (
                repair / repair_path, repair / "docs/plan/plan.md", repair / "allowed.txt",
                Path(repair_record["record"]))}
            subrepair_path = "docs/plan/active/005-subrepair.md"
            declaration, prepared = prepare("nested-subrepair-declaration", "nested-subrepair-author", direct=True)
            (declaration / repair_path).write_text(reader.repair_metadata_content(
                (declaration / repair_path).read_text(), subrepair_path, checked=False,
                reason="the confirmed repair failure needs its independently classified subrepair"))
            subrepair_text = re.sub(
                r"(?m)^primary_invariant: .+$", "primary_invariant: the subrepair preserves its own distinct product condition",
                self.repair_proposal_content, count=1)
            (declaration / subrepair_path).write_text(subrepair_text)
            active = declaration / "docs/plan/plan.md"
            active.write_text(active.read_text().replace(repair_path + "\tin_progress", repair_path + "\tdeferred")
                              + "005\t" + subrepair_path + "\tin_progress\n")
            commit(declaration, "Publish the classified repair's own independent subrepair")
            publish("nested-subrepair-declaration", "nested-subrepair-author", declaration, prepared, direct=True)
            subrepair, prepared = prepare(subrepair_path, "nested-subrepair-owner")
            select(subrepair)
            self.initialize_plan(subrepair_path, "actual-nested-independent-subrepair")
            self.assertEqual(self.snapshot()["prior_execution"]["transition"]["source_genesis_digest"],
                             failed_repair["genesis_digest"])
            (subrepair / "allowed.txt").write_text("the actual subrepair product\n")
            self.route()
            self.review(session="nested-subrepair-offline-clearing")
            subrepair_archive = self.accept_and_archive(subrepair_path)
            accepted_subrepair, subrepair_state = self.snapshot(), self.state
            protected[subrepair_state] = subrepair_state.read_bytes()
            publish(subrepair_path, "nested-subrepair-owner", subrepair, prepared)
            for path, original in held_repair.items():
                self.assertEqual(path.read_bytes(), original, str(path))
            assert_source_held()
            # A checked repair need not be the immediately preceding execution.
            unrelated_path = "docs/plan/active/006-intervening.md"
            declaration, prepared = prepare("nested-intervening-declaration", "nested-intervening-author", direct=True)
            (declaration / repair_path).write_text(
                (declaration / repair_path).read_text().replace(subrepair_path, subrepair_archive))
            (declaration / unrelated_path).write_text(re.sub(
                r"(?m)^primary_invariant: .+$", "primary_invariant: preserve independently accepted intervening work",
                self.repair_proposal_content, count=1))
            active = declaration / "docs/plan/plan.md"
            active.write_text(active.read_text() + "006\t" + unrelated_path + "\tin_progress\n")
            commit(declaration, "Publish unrelated work without reopening either stopped source")
            publish("nested-intervening-declaration", "nested-intervening-author", declaration, prepared, direct=True)
            unrelated, prepared = prepare(unrelated_path, "nested-intervening-owner")
            select(unrelated)
            self.initialize_plan(unrelated_path, "actual-intervening-accepted-work")
            (unrelated / "allowed.txt").write_text("independently accepted intervening product\n")
            self.route()
            self.review(session="nested-intervening-offline-clearing")
            self.accept_and_archive(unrelated_path)
            accepted_unrelated = self.snapshot()
            unrelated_state = self.state
            publish(unrelated_path, "nested-intervening-owner", unrelated, prepared)
            activation, prepared = prepare("nested-repair-activation", "nested-repair-activation-owner", direct=True)
            (activation / repair_path).write_text(reader.repair_metadata_content(
                (activation / repair_path).read_text(), subrepair_archive, checked=True))
            active = activation / "docs/plan/plan.md"
            active.write_text(active.read_text().replace(repair_path + "\tdeferred", repair_path + "\tin_progress"))
            commit(activation, "Activate only the unchanged repair with its checked subrepair")
            publish("nested-repair-activation", "nested-repair-activation-owner", activation, prepared, direct=True)
            for path, original in held_repair.items():
                self.assertEqual(path.read_bytes(), original, str(path))
            failed_product = (repair / "allowed.txt").read_bytes()
            subprocess.run(["git", "stash", "push", "-m", "Preserve the classified failed repair", "--", "allowed.txt"],
                           cwd=repair, check=True, capture_output=True)
            repair_stash = subprocess.check_output(["git", "rev-parse", "refs/stash"], cwd=repair, text=True).strip()
            self.assertEqual(subprocess.check_output(["git", "show", repair_stash + ":allowed.txt"], cwd=repair), failed_product)
            subprocess.run(["git", "merge", "--ff-only", source_ref], cwd=repair, check=True, capture_output=True)
            resumed = subprocess.run([sys.executable, str(repair / prefix / "manage-plan-worktrees.py"), "resume", repair_path,
                "--owner-id", "versioned-repair-owner"], cwd=repair, text=True, capture_output=True, env=environment)
            self.assertEqual(resumed.returncode, 0, resumed.stderr)
            select(repair)
            self.initialize_plan(repair_path, "actual-fresh-same-repair-after-checked-subrepair")
            fresh_repair = self.snapshot()
            self.assertEqual(fresh_repair["prior_execution"]["genesis_digest"], accepted_unrelated["genesis_digest"])
            self.assertEqual(fresh_repair["prior_execution"]["transition"]["source_genesis_digest"],
                             failed_repair["genesis_digest"])
            self.assertEqual(fresh_repair["prior_execution"]["transition"]["repair_genesis_digest"],
                             accepted_subrepair["genesis_digest"])
            self.assertNotEqual(fresh_repair["primary_invariant_digest"], stopped["primary_invariant_digest"])
            self.assertNotEqual(fresh_repair["primary_invariant_digest"], accepted_subrepair["primary_invariant_digest"])
            self.assertGreaterEqual(fresh_repair["prior_execution"]["cumulative_known"]["formal_reviews"],
                                    failed_repair["current_work"]["formal_reviews"])
            assert_source_held()
        (repair / "allowed.txt").write_text("repaired\n")
        self.route()
        self.review(session="versioned-independent-repair-offline-clearing")
        archive = self.accept_and_archive(repair_path)
        accepted_repair = self.snapshot()
        repair_state = self.state
        protected[self.state] = self.state.read_bytes()
        publish(repair_path, "versioned-repair-owner", repair, repair_record)
        assert_source_held()

        receiver, receiver_record = prepare("versioned-checked-repair-activation", "versioned-checked-activation-owner", direct=True)
        spec_value = {"schema_version": 3, "operation": "activate_checked_repair",
            "source_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=receiver, text=True).strip(),
            "repair": {"plan_path": source_path, "source_execution_state": str(source_state), "source_worktree": str(source),
                       "repair_plan_path": repair_path, "control_worktree": None, "repair_execution_state": str(self.state)}}
        activation_request = self.file("versioned-checked-repair-metadata", spec_value)
        activation_before = (receiver / source_path).read_bytes()
        activation_spec = importlib.util.spec_from_file_location("actual_checked_repair_metadata", receiver / prefix / "restructure-plan.py")
        activation_reader = importlib.util.module_from_spec(activation_spec)
        sys.modules[activation_spec.name] = activation_reader
        with chdir(receiver):
            activation_spec.loader.exec_module(activation_reader)
        if nested_repair:
            index_before = (receiver / "docs/plan/plan.md").read_bytes()
            pointer_before_activation = source_pointer.read_bytes()
            def refused_nested_proof(label, request_value):
                bad = self.file("nested-proof-refusal-" + label, request_value)
                result = subprocess.run([sys.executable, str(receiver / prefix / "restructure-plan.py"), str(bad)],
                                        cwd=receiver, text=True, capture_output=True, env=environment)
                self.assertNotEqual(result.returncode, 0, label)
                self.assertEqual((receiver / "docs/plan/plan.md").read_bytes(), index_before)
                self.assertEqual(source_pointer.read_bytes(), pointer_before_activation)
                assert_source_held()
            wrong = json.loads(json.dumps(spec_value))
            wrong["repair"]["repair_execution_state"] = str(subrepair_state)
            refused_nested_proof("accepted-descendant-is-not-the-required-repair", wrong)
            for label, changed in (
                ("source-invariant", re.sub(r"(?m)^primary_invariant: .+$",
                                           "primary_invariant: an unauthorized replacement invariant",
                                           activation_before.decode(), count=1)),
                ("source-scope", activation_before.decode().replace(
                    "write_scope:\n", "write_scope:\n  - unauthorized.txt\n", 1)),
            ):
                self.assertNotEqual(changed.encode(), activation_before)
                (receiver / source_path).write_text(changed)
                try:
                    refused_nested_proof(label, spec_value)
                    self.assertEqual((receiver / source_path).read_text(), changed)
                finally:
                    (receiver / source_path).write_bytes(activation_before)
            hidden = failed_repair_state.with_name(failed_repair_state.name + ".unavailable-nested-proof")
            failed_repair_state.rename(hidden)
            try:
                # The absent original admission cannot be replaced by the final accepted title or HEAD.
                bad = self.file("nested-missing-original-admission", spec_value)
                result = subprocess.run([sys.executable, str(receiver / prefix / "restructure-plan.py"), str(bad)],
                                        cwd=receiver, text=True, capture_output=True, env=environment)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual((receiver / source_path).read_bytes(), activation_before)
                self.assertEqual((receiver / "docs/plan/plan.md").read_bytes(), index_before)
                self.assertEqual(source_pointer.read_bytes(), pointer_before_activation)
            finally:
                hidden.rename(failed_repair_state)
            registry = self.f.registry
            original_registry = registry.with_name(registry.name + ".retained-original-registry")
            registry.rename(original_registry)
            try:
                with chdir(receiver):
                    STATE_MODULE.initialize_reviewer_registry(SimpleNamespace(output=registry))
                refused_nested_proof("replaced-canonical-registry-identity", spec_value)
            finally:
                registry.unlink(missing_ok=True)
                original_registry.rename(registry)
            checked_subrepair = receiver / subrepair_archive
            checked_bytes = checked_subrepair.read_bytes()
            changed_checked = checked_bytes.replace(b"status: checked", b"status: in_progress", 1)
            self.assertNotEqual(changed_checked, checked_bytes)
            checked_subrepair.write_bytes(changed_checked)
            try:
                refused_nested_proof("changed-checked-subrepair-publication", spec_value)
            finally:
                checked_subrepair.write_bytes(checked_bytes)
            assert_source_held()
        exercise_metadata_recovery(activation_reader, receiver, activation_request, spec_value,
                                   [source_state, repair_state], activation_before)
        self.assertIn("  - " + archive + "\n", (receiver / source_path).read_text())
        assert_source_held()
        commit(receiver, "Bind actual checked repair without reopening the stopped source")
        publish("versioned-checked-repair-activation", "versioned-checked-activation-owner", receiver, receiver_record, direct=True)
        assert_source_held()

        candidate = (source / "allowed.txt").read_bytes()
        subprocess.run(["git", "stash", "push", "-m", "Preserve the classified original candidate", "--", "allowed.txt"],
                       cwd=source, check=True, capture_output=True)
        stash = subprocess.check_output(["git", "rev-parse", "refs/stash"], cwd=source, text=True).strip()
        self.assertEqual(subprocess.check_output(["git", "show", stash + ":allowed.txt"], cwd=source), candidate)
        subprocess.run(["git", "merge", "--ff-only", source_ref], cwd=source, check=True, capture_output=True)
        resumed = subprocess.run([sys.executable, str(source / prefix / "manage-plan-worktrees.py"), "resume", task_path,
                                  "--owner-id", "necessity-fixture-owner"], cwd=source, text=True, capture_output=True, env=environment)
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        select(source)
        self.initialize_plan(source_path, "fresh-versioned-source-after-real-checked-repair")
        transition = self.snapshot()["prior_execution"]["transition"]
        self.assertEqual(transition["kind"], "checked_repair_resume")
        self.assertEqual(transition["source_genesis_digest"], stopped["genesis_digest"])
        self.assertEqual(transition["repair_genesis_digest"], accepted_repair["genesis_digest"])
        (source / "allowed.txt").write_text("repaired\ncompleted source continuation\n")
        self.route()
        self.review(session="fresh-versioned-source-offline-clearing")
        self.accept_and_archive(source_path)
        protected[self.state] = self.state.read_bytes()
        accepted_view = json.loads(self.cli("current-work").stdout)
        source_prepared = {"branch_ref": source_owned["branch_ref"]}
        publish(task_path, "necessity-fixture-owner", source, source_prepared)
        # Source files legitimately advanced only after fresh admission; canonical old states never did.
        for path in (source_state, Path(stopped["journal"]["path"])):
            self.assertEqual(path.read_bytes(), protected[path])
        observer, observer_record = prepare("versioned-repair-history-observer", "versioned-observer-owner", direct=True)
        select(observer)
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["authority"], "advisory_only")
        self.assertEqual(restored["acceptance"], original_acceptance)
        self.assertEqual(restored["observed_consumption"], accepted_view["observed_consumption"])
        self.assertEqual(restored["prior_execution"]["transition"], transition)
        self.assertTrue(restored["unknown_historical_consumption"])
        verified = subprocess.run([sys.executable, str(observer / prefix / "restructure-plan.py"), "--verify"],
                                  cwd=observer, text=True, capture_output=True, env=environment)
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertEqual(subprocess.check_output(["git", "show", stash + ":allowed.txt"], cwd=publication), candidate)
        runtime_states = [context["predecessor_state"], source_state, repair_state, self.state]
        if nested_repair:
            runtime_states.extend((failed_repair_state, subrepair_state, unrelated_state))
        unavailable = [source_pointer, self.f.registry]
        for state_path in runtime_states:
            runtime = json.loads(state_path.read_bytes())
            journal = Path(runtime["journal"]["path"])
            unavailable.extend((state_path, journal, journal.with_name(journal.name + ".records")))
        unavailable = list(dict.fromkeys(path for path in unavailable if path.exists()))
        hidden = []
        try:
            for path in unavailable:
                destination = path.with_name(path.name + ".history-verification-unavailable")
                path.rename(destination)
                hidden.append((path, destination))
            historical = subprocess.run([sys.executable, str(observer / prefix / "restructure-plan.py"), "--verify"],
                                        cwd=observer, text=True, capture_output=True, env=environment)
            self.assertEqual(historical.returncode, 0, historical.stderr)
            for path, _ in hidden:
                self.assertFalse(path.exists(), str(path))
        finally:
            for path, destination in reversed(hidden):
                destination.rename(path)
        following_path = "docs/plan/active/004-following-work.md"
        (observer / following_path).parent.mkdir(parents=True, exist_ok=True)
        (observer / following_path).write_text(self.repair_proposal_content)
        (observer / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n004\t" + following_path + "\tin_progress\n")
        commit(observer, "Publish actual following work after checked source completion")
        publish("versioned-repair-history-observer", "versioned-observer-owner", observer, observer_record, direct=True)
        following, following_record = prepare(following_path, "versioned-following-owner")
        select(following)
        self.initialize_plan(following_path, "actual-work-after-versioned-repair-retirement")
        (following / "allowed.txt").write_text("actual independently accepted following product\n")
        self.route()
        self.review(session="following-product-offline-clearing")
        self.accept_and_archive(following_path)
        following_view = json.loads(self.cli("current-work").stdout)
        publish(following_path, "versioned-following-owner", following, following_record)
        final_observer, _ = prepare("versioned-final-history-reader", "versioned-final-reader-owner", direct=True)
        select(final_observer)
        final_view = json.loads(self.cli("current-work").stdout)
        self.assertEqual(final_view["observed_consumption"], following_view["observed_consumption"])
        self.assertGreater(final_view["observed_consumption"]["formal_reviews"], accepted_view["observed_consumption"]["formal_reviews"])
        self.assertTrue(final_view["unknown_historical_consumption"])
        self.assertEqual(final_view["authority"], "advisory_only")
        for path in (source_state, repair_state):
            self.assertEqual(path.read_bytes(), protected[path])
        verified = subprocess.run([sys.executable, str(final_observer / prefix / "restructure-plan.py"), "--verify"],
                                  cwd=final_observer, text=True, capture_output=True, env=environment)
        self.assertEqual(verified.returncode, 0, verified.stderr)

    def test_versioned_repair_rebind_maintenance_pin_composition(self):
        self.exercise_versioned_repair_metadata_composition(generated=INSTALLED_SCRIPTS is not None)

    def test_generated_versioned_repair_rebind_maintenance_pin_composition(self):
        self.exercise_versioned_repair_metadata_composition(generated=True)

    def test_versioned_checked_resumed_repair_preserves_original_source(self):
        self.exercise_versioned_repair_metadata_composition(
            generated=INSTALLED_SCRIPTS is not None, nested_repair=True)

    def test_checked_repair_resume_restores_after_managed_publication(self):
        """Actual managed history composition; receipts remain explicitly offline."""
        self.setup_policy(validation=["git diff --check"])
        self.policy["unknown_historical_consumption"] = True
        self.policy_file.write_text(json.dumps(self.policy))
        publication = self.repo
        source_ref = subprocess.check_output(
            ["git", "symbolic-ref", "HEAD"], cwd=publication, text=True).strip()
        guard = self.governed_checkout()
        source = self.repo
        source_record = json.loads(self.ownership.read_bytes())
        source_path = "docs/plan/active/001-test.md"
        repair_path = "docs/plan/active/002-child.md"
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

        def prepare_task(task, owner, *, direct=False):
            selector = ["--direct-task", task] if direct else [task]
            process = subprocess.run(
                [sys.executable, "-B", str(publication / "scripts/manage-plan-worktrees.py"),
                 "prepare", *selector, "--source-ref", source_ref,
                 "--allowed-root", str(self.base / "managed-tasks"), "--owner-id", owner,
                 "--purpose", "Exercise the bounded managed checked-repair history fixture."],
                cwd=publication, text=True, capture_output=True, env=environment)
            self.assertEqual(process.returncode, 0, process.stderr)
            result = json.loads(process.stdout)
            worktree = Path(result["worktree"])
            record = json.loads(Path(result["record"]).read_bytes())
            for label, path in guard.metadata_paths(guard.repository_identity(worktree), record["task"]).items():
                if label != "directory":
                    self.addCleanup(path.unlink, missing_ok=True)
            return worktree, result

        def publish_task(task, owner, worktree, prepared, *, direct=False):
            head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=worktree, text=True).strip()
            selector = ["--direct-task", task] if direct else [task]
            process = subprocess.run(
                [sys.executable, "-B", str(worktree / "scripts/manage-plan-worktrees.py"),
                 "publish", *selector, "--owner-id", owner, "--accepted-commit", head],
                cwd=worktree, text=True, capture_output=True, env=environment)
            self.assertEqual(process.returncode, 0, process.stderr)
            result = json.loads(process.stdout)
            self.assertTrue(result["worktree_removed"])
            self.assertTrue(result["branch_removed"])
            self.assertFalse(worktree.exists())
            branch = subprocess.run(
                ["git", "show-ref", "--verify", "--quiet", prepared["branch_ref"]],
                cwd=publication, capture_output=True)
            self.assertNotEqual(branch.returncode, 0)

        self.initialize()
        self.confirm_current_repair_failure()
        self.record("repair_classification", self.repair_classification())
        stopped = self.snapshot()
        protected = {
            self.state: self.state.read_bytes(),
            Path(stopped["journal"]["path"]): Path(stopped["journal"]["path"]).read_bytes(),
        }
        candidate = (source / "allowed.txt").read_bytes()
        original_view = json.loads(self.cli("current-work").stdout)

        declaration, declaration_record = prepare_task(
            "checked-repair-declaration", "repair-declaration-owner", direct=True)
        original_plan = (declaration / source_path).read_text()
        deferred_plan = original_plan.replace("status: in_progress\n", "status: deferred\n").replace(
            "primary_invariant: one invariant\n",
            "primary_invariant: one invariant\npredecessor_plans:\n  - " + repair_path + "\n")
        deferred_index = (
            "# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path
            + "\tdeferred\n002\t" + repair_path + "\tin_progress\n")
        (declaration / source_path).write_text(deferred_plan)
        (declaration / repair_path).write_text(original_plan)
        (declaration / "docs/plan/plan.md").write_text(deferred_index)
        (source / source_path).write_text(deferred_plan)
        (source / "docs/plan/plan.md").write_text(deferred_index)
        subprocess.run(
            ["git", "add", "--", source_path, repair_path, "docs/plan/plan.md"],
            cwd=declaration, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-qm", "Publish the classified separate repair"],
            cwd=declaration, check=True, capture_output=True)
        publish_task(
            "checked-repair-declaration", "repair-declaration-owner",
            declaration, declaration_record, direct=True)

        repair, repair_record = prepare_task(repair_path, "separate-repair-owner")
        self.repo = self.f.repo = repair
        self.f.plan, self.f.child_plan = repair / source_path, repair / repair_path
        self.driver = repair / "scripts/plan-execution-state.py"
        self.policy_file = repair / "docs/agent/delegation-policy.json"
        self.initialize_plan(repair_path, "managed-separate-repair")
        (repair / "allowed.txt").write_text("repaired\n")
        self.route()
        self.review(session="managed-separate-repair-offline-review")
        repair_archive = self.accept_and_archive(repair_path)
        repair_accepted = self.snapshot()
        protected[self.state] = self.state.read_bytes()
        publish_task(repair_path, "separate-repair-owner", repair, repair_record)

        activation, activation_record = prepare_task(
            "checked-source-activation", "source-activation-owner", direct=True)
        (activation / source_path).write_text(
            (activation / source_path).read_text().replace(
                "status: deferred\n", "status: in_progress\n").replace(repair_path, repair_archive))
        (activation / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path + "\tin_progress\n")
        subprocess.run(
            ["git", "add", "--", source_path, "docs/plan/plan.md"],
            cwd=activation, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-qm", "Bind the exact checked repair before source resumption"],
            cwd=activation, check=True, capture_output=True)
        publish_task(
            "checked-source-activation", "source-activation-owner",
            activation, activation_record, direct=True)
        subprocess.run(
            ["git", "stash", "push", "-m", "Retain the original stopped candidate"],
            cwd=source, check=True, capture_output=True)
        stash = subprocess.check_output(["git", "rev-parse", "refs/stash"], cwd=source, text=True).strip()
        self.assertEqual(subprocess.check_output(["git", "show", stash + ":allowed.txt"], cwd=source), candidate)
        subprocess.run(["git", "merge", "--ff-only", source_ref], cwd=source, check=True, capture_output=True)
        resumed_task, _ = prepare_task(source_path, "necessity-fixture-owner")
        self.assertEqual(resumed_task, source)

        self.repo = self.f.repo = source
        self.f.plan, self.f.child_plan = source / source_path, source / repair_path
        self.driver = source / "scripts/plan-execution-state.py"
        self.policy_file = source / "docs/agent/delegation-policy.json"
        self.initialize_plan(source_path, "managed-fresh-source-resume")
        transition = self.snapshot()["prior_execution"]["transition"]
        self.assertEqual(transition["kind"], "checked_repair_resume")
        self.assertEqual(transition["source_genesis_digest"], stopped["genesis_digest"])
        self.assertEqual(transition["repair_genesis_digest"], repair_accepted["genesis_digest"])
        (source / "allowed.txt").write_text("repaired\nsource continuation\n")
        self.route()
        self.review(session="managed-source-resume-offline-review")
        self.accept_and_archive(source_path)
        protected[self.state] = self.state.read_bytes()
        accepted_view = json.loads(self.cli("current-work").stdout)
        publish_task(source_path, "necessity-fixture-owner", source, source_record)

        receiver, _ = prepare_task("checked-repair-history-reader", "history-reader-owner", direct=True)
        self.repo = self.f.repo = receiver
        self.driver = receiver / "scripts/plan-execution-state.py"
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["authority"], "advisory_only")
        self.assertEqual(restored["acceptance"], original_view["acceptance"])
        self.assertEqual(restored["prior_execution"]["transition"], transition)
        self.assertEqual(restored["observed_consumption"], accepted_view["observed_consumption"])
        self.assertTrue(restored["unknown_historical_consumption"])
        self.assertNotEqual(self.cli(
            "check", self.state, "--run-id", self.run_id, "--operation", "archive", check=False).returncode, 0)
        for path, original in protected.items():
            self.assertEqual(path.read_bytes(), original)

        transcript = Path(restored["review_evidence"]["transcript"])
        if not transcript.is_absolute():
            transcript = receiver / transcript
        transcript_bytes = transcript.read_bytes()
        try:
            transcript.write_bytes(transcript_bytes + b"{}\n")
            self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
            for path, original in protected.items():
                self.assertEqual(path.read_bytes(), original)
        finally:
            transcript.write_bytes(transcript_bytes)
        recovered = json.loads(self.cli("current-work").stdout)
        self.assertEqual(recovered["authority"], "advisory_only")
        self.assertEqual(recovered["acceptance"], original_view["acceptance"])
        self.assertEqual(recovered["prior_execution"]["transition"], transition)
        self.assertEqual(recovered["observed_consumption"], accepted_view["observed_consumption"])
        for path, original in protected.items():
            self.assertEqual(path.read_bytes(), original)
        self.assertEqual(subprocess.check_output(
            ["git", "show", stash + ":allowed.txt"], cwd=publication), candidate)
        # The receiver made no commit; existing fixture teardown owns its cleanup,
        # not a fabricated empty-commit publication or inherited source custody.

    def independent_setup(self, *, generated=False, managed=False, changed_policy=False):
        self.setup_policy(generated=generated)
        source_guard = self.governed_checkout() if managed else None
        prefix = ".project-agent-workflow/scripts" if generated else "scripts"
        self.driver = self.repo / prefix / "plan-execution-state.py"
        self.initialize()
        (self.repo / "allowed.txt").write_text("retained source candidate with unresolved findings\n")
        self.route()
        self.review(["High", "Medium"], session="retained-unresolved-source")
        source_checkout, source_state, source_run = self.repo, self.state, self.run_id
        source_lifecycle = self.lifecycle
        source = self.snapshot()
        source_path = "docs/plan/active/001-test.md"
        retained_path = "docs/plan/backlog/001-test.md"
        child_path = "docs/plan/active/002-child.md"
        candidate = self.base / "frozen-independent-source.patch"
        candidate.write_bytes(subprocess.check_output(
            ["git", "diff", "--binary", "--full-index", self.source, "--"], cwd=source_checkout))
        candidate.chmod(0o600)
        publication = self.base / "independent-publication"
        subprocess.run(["git", "worktree", "add", "-qb", "independent-metadata", str(publication), self.source],
                       cwd=source_checkout, check=True, capture_output=True)
        self.repo = publication
        source_plan = publication / source_path
        original_plan = source_plan.read_text()
        retained_plan = publication / retained_path
        retained_plan.parent.mkdir(parents=True)
        retained_plan.write_text(original_plan.replace("status: in_progress", "status: backlog", 1))
        source_plan.unlink()
        child_plan = publication / child_path
        child_plan.write_text(child_plan.read_text().replace("status: deferred", "status: in_progress")
            .replace(source_path, retained_path).replace("validation:\n", "focused_validation:\n  - true\nvalidation:\n")
            + "\n## Tasks\n\n- [ ] implement independent requirement\n\n## Validation Notes\n\n")
        (publication / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n002\t" + child_path + "\tin_progress\n")
        self.source = self.commit("Publish independently approved task with exact retained backlog source")
        if changed_policy:
            policy_path = publication / "docs/agent/delegation-policy.json"
            policy = json.loads(policy_path.read_text())
            policy["controller_adoption_commit"] = self.source
            policy_path.write_text(json.dumps(policy))
            self.source = self.commit("Separately adopt the compatible descendant in this offline fixture")
        if managed:
            prepared = subprocess.run([sys.executable, "-B", str(publication / "scripts/manage-plan-worktrees.py"),
                "prepare", child_path, "--allowed-root", str(self.base / "managed-tasks"),
                "--source-ref", "refs/heads/independent-metadata",
                "--owner-id", "independent-fixture-owner"], cwd=publication, capture_output=True, text=True,
                env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            self.assertEqual(prepared.returncode, 0, prepared.stderr)
            result = json.loads(prepared.stdout)
            self.repo = Path(result["worktree"])
            record_path = Path(result["record"])
            record = json.loads(record_path.read_bytes())
            for label, path in source_guard.metadata_paths(source_guard.repository_identity(self.repo), record["task"]).items():
                if label != "directory":
                    self.addCleanup(path.unlink, missing_ok=True)
        self.f.repo = self.repo
        self.driver = self.repo / prefix / "plan-execution-state.py"
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.state = self.base / "independent-work.json"
        self.lifecycle = self.base / "independent-work-lifecycle.json"
        self.run_id = "independent-work"
        with chdir(self.repo), mock.patch.object(sys, "dont_write_bytecode", True):
            controller = load_state_module(self.driver)
            snapshot = controller.necessity_independent_snapshot(source, str(source_checkout))
            policy = controller.necessity_policy("docs/agent/delegation-policy.json", self.source, adopted=True)
            pointer = controller.necessity_index(self.repo)
        authorization = {
            "schema_version": 1,
            "owner_authorization": "Permit only the distinct offline child requirement while retaining the source stop.",
            "owner_source": "Synthetic independent-work fixture; not operational authorization.",
            "source_stop": "Retain the source's unresolved findings and stop. Refused request identity is not identified; no source retry is authorized.",
            "source_state_path": str(source_state), "source_state_digest": digest(source_state.read_bytes()),
            "source_snapshot": snapshot, "source_candidate": {"path": str(candidate), "digest": digest(candidate.read_bytes())},
            "retained_plan_path": retained_path, "new_run_id": self.run_id, "new_state_path": str(self.state),
            "new_plan_path": child_path, "new_plan_digest": digest((self.repo / child_path).read_bytes()),
            "new_source_head": self.source, "new_policy_digest": policy["digest"],
        }
        authorization_file = self.file("independent-authorization", authorization)
        index_name = subprocess.check_output(["git", "rev-parse", "--git-path", "index"],
                                             cwd=source_checkout, text=True).strip()
        source_index = Path(index_name) if Path(index_name).is_absolute() else source_checkout / index_name
        originals = {path: path.read_bytes() for path in (
            source_state, Path(source["journal"]["path"]), source_checkout / source_path,
            source_checkout / "docs/plan/plan.md", source_index)}
        return {"checkout": source_checkout, "state": source_state, "run": source_run, "source": source,
                "source_lifecycle": source_lifecycle,
                "child": child_path, "publication": publication, "candidate": candidate,
                "authorization": authorization, "authorization_file": authorization_file,
                "originals": originals, "registry_prefix": self.f.registry.read_bytes(),
                "guard": source_guard,
                "pointer": pointer, "pointer_bytes": pointer.read_bytes(), "managed": managed, "prefix": prefix}

    def independent_start(self, fixture, *, prepare=False, check=True):
        common = ["--run-id", self.run_id, "--plan", fixture["child"], "--source-head", self.source,
                  "--lifecycle-state", self.lifecycle, "--reviewer-registry", self.f.registry,
                  "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source,
                  "--independent-work-evidence", fixture["authorization_file"]]
        if prepare:
            return self.cli("prepare-parent-direct", self.state, *common,
                            "--continuation-registry", self.base / "unused-independent-legacy-registry.jsonl", check=check)
        return self.cli("init", self.state, *common, "--implementation-mode", "parent_direct",
            "--plan-digest", digest((self.repo / fixture["child"]).read_bytes()),
            "--primary-invariant-digest", digest("child invariant"), check=check)

    def assert_independent_originals(self, fixture):
        for path, original in fixture["originals"].items():
            self.assertEqual(path.read_bytes(), original, str(path))
        self.assertEqual(fixture["candidate"].read_bytes(), subprocess.check_output(
            ["git", "-c", "core.fsmonitor=false", "--no-optional-locks", "diff",
             "--binary", "--full-index", fixture["source"]["source_head"], "--"],
            cwd=fixture["checkout"], env=dict(os.environ, GIT_NO_REPLACE_OBJECTS="1")))
        self.assertTrue(self.f.registry.read_bytes().startswith(fixture["registry_prefix"]))

    def test_independent_work_preserves_source_through_managed_completion_and_restore(self):
        fixture = self.independent_setup(managed=True, changed_policy=True)
        self.independent_start(fixture)
        self.assertEqual(self.snapshot()["prior_execution"]["transition"]["kind"], "independent_work")
        (self.repo / "allowed.txt").write_text("independent accepted result, not the retained source candidate\n")
        self.route()
        self.review(session="independent-clearing-review")
        self.accept_and_archive(fixture["child"])
        accepted_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.cli("check", self.state, "--run-id", self.run_id, "--operation", "archive")
        accepted_state_bytes = self.state.read_bytes()
        published = subprocess.run([sys.executable, "-B", str(self.repo / "scripts/manage-plan-worktrees.py"),
            "publish", fixture["child"], "--owner-id", "independent-fixture-owner",
            "--accepted-commit", accepted_head], cwd=self.repo, capture_output=True, text=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(published.returncode, 0, published.stderr)
        publication_result = json.loads(published.stdout)
        self.assertTrue(publication_result["worktree_removed"])
        self.assertTrue(publication_result["branch_removed"])
        publication = fixture["publication"]
        fresh = subprocess.run([sys.executable, "-B", str(publication / "scripts/manage-plan-worktrees.py"),
            "prepare", "--direct-task", "independent-read-only-restoration",
            "--purpose", "Read-only restoration of accepted independent work and retained source obligations.",
            "--source-ref", "refs/heads/independent-metadata", "--allowed-root", str(self.base / "managed-tasks"),
            "--owner-id", "independent-restoration-owner"], cwd=publication, capture_output=True, text=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(fresh.returncode, 0, fresh.stderr)
        fresh_result = json.loads(fresh.stdout)
        self.repo = Path(fresh_result["worktree"])
        record = json.loads(Path(fresh_result["record"]).read_bytes())
        guard = fixture["guard"]
        for label, path in guard.metadata_paths(guard.repository_identity(self.repo), record["task"]).items():
            if label != "directory":
                self.addCleanup(path.unlink, missing_ok=True)
        self.f.repo = self.repo
        self.driver = self.repo / "scripts/plan-execution-state.py"
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["authority"], "advisory_only")
        retained = restored["retained_unfinished_executions"][0]
        self.assertEqual(retained["state_path"], str(fixture["state"]))
        self.assertEqual(retained["owner_stop"], fixture["authorization"]["source_stop"])
        self.assertEqual(retained["current_work"]["review"]["evidence"]["finding_severities"], ["High", "Medium"])
        self.assertEqual(restored["observed_consumption"]["formal_reviews"], 2)
        self.assertTrue(retained["unknown_historical_consumption"])
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                cwd=self.repo, text=True).strip(), accepted_head)
        self.assertEqual(self.state.read_bytes(), accepted_state_bytes)
        self.assertNotEqual(self.cli("check", self.state, "--run-id", self.run_id,
                                    "--operation", "archive", check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), accepted_state_bytes)
        self.assert_independent_originals(fixture)

    def test_generated_independent_work_preparation_retains_source_and_registry(self):
        fixture = self.independent_setup(generated=True, changed_policy=True)
        self.file("independent-authorization", dict(fixture["authorization"], new_plan_digest="sha256:" + "0" * 64))
        self.assertNotEqual(self.independent_start(fixture, prepare=True, check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assertEqual(self.f.registry.read_bytes(), fixture["registry_prefix"])
        self.file("independent-authorization", fixture["authorization"])
        self.independent_start(fixture, prepare=True)
        self.assertFalse((self.base / "unused-independent-legacy-registry.jsonl").exists())
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["plan"], fixture["child"])
        self.assertEqual(restored["observed_consumption"]["formal_reviews"], 1)
        retained = restored["retained_unfinished_executions"][0]
        self.assertEqual(retained["current_work"]["review"]["evidence"]["finding_severities"], ["High", "Medium"])
        self.assertEqual(retained["candidate"]["digest"], digest(fixture["candidate"].read_bytes()))
        self.assertEqual(self.snapshot()["reviewer_registry_path"], str(self.f.registry))
        self.assert_independent_originals(fixture)

    def test_independent_work_refuses_changed_approval_and_source_without_effects(self):
        fixture = self.independent_setup()
        bad_values = [
            {"owner_authorization": "TODO"}, {"source_stop": ""},
            {"new_run_id": "another-run"}, {"new_state_path": str(fixture["state"])},
            {"new_plan_digest": digest("unapproved plan")}, {"source_state_digest": digest("substituted source")},
            {"retained_plan_path": "docs/plan/backlog/003-other.md"},
            {"source_snapshot": dict(fixture["authorization"]["source_snapshot"], index_digest=digest("changed index"))},
            {"source_snapshot": dict(fixture["authorization"]["source_snapshot"], candidate_digest=digest("changed candidate"))},
        ]
        for values in bad_values:
            with self.subTest(changed_fields=list(values)):
                self.file("independent-authorization", dict(fixture["authorization"], **values))
                self.assertNotEqual(self.independent_start(fixture, check=False).returncode, 0)
                self.assertFalse(self.state.exists())
                self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
                self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                self.assert_independent_originals(fixture)

    def test_independent_preparation_does_not_create_a_replacement_registry(self):
        fixture = self.independent_setup()
        replacement = self.base / "forbidden-independent-registry.jsonl"
        old_registry = self.f.registry
        self.f.registry = replacement
        result = self.independent_start(fixture, prepare=True, check=False)
        self.f.registry = old_registry
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(replacement.exists())
        self.assertFalse(self.state.exists())
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assert_independent_originals(fixture)

    def test_independent_work_does_not_release_source_product_authority(self):
        fixture = self.independent_setup()
        self.independent_start(fixture)
        current_state, current_run, current_root, current_driver = self.state, self.run_id, self.repo, self.driver
        self.repo = fixture["checkout"]
        self.driver = self.repo / fixture["prefix"] / "plan-execution-state.py"
        denied = self.cli("check", fixture["state"], "--run-id", fixture["run"], "--operation", "execution", check=False)
        self.assertNotEqual(denied.returncode, 0)
        self.repo, self.driver, self.state, self.run_id = current_root, current_driver, current_state, current_run
        self.assert_independent_originals(fixture)
        fresh = self.base / "replayed-independent.json"
        self.assertNotEqual(self.cli("init", fresh, "--run-id", "replayed-independent",
            "--plan", fixture["child"], "--source-head", self.source,
            "--plan-digest", digest((self.repo / fixture["child"]).read_bytes()),
            "--primary-invariant-digest", digest("child invariant"), "--lifecycle-state", self.base / "replayed-lifecycle.json",
            "--implementation-mode", "parent_direct", "--reviewer-registry", self.f.registry,
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source,
            "--independent-work-evidence", fixture["authorization_file"], check=False).returncode, 0)
        self.assertFalse(fresh.exists())
        self.assert_independent_originals(fixture)

    def test_independent_work_retains_authorization_and_candidate_verification(self):
        fixture = self.independent_setup(changed_policy=True)
        self.independent_start(fixture)
        for path in (fixture["authorization_file"], fixture["candidate"]):
            original = path.read_bytes()
            path.write_bytes(original + b"changed evidence\n")
            try:
                self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
            finally:
                path.write_bytes(original)
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["retained_unfinished_executions"][0]["state"], "active")
        self.assert_independent_originals(fixture)

    def test_independent_admission_never_executes_a_source_fsmonitor(self):
        fixture = self.independent_setup()
        marker = self.base / "unexpected-source-code-executed"
        hook = self.base / "source-fsmonitor.sh"
        hook.write_text("#!/bin/sh\nprintf invoked > " + str(marker) + "\nexit 0\n")
        hook.chmod(0o700)
        subprocess.run(["git", "config", "core.fsmonitor", str(hook)], cwd=fixture["checkout"], check=True)
        self.independent_start(fixture)
        self.assertFalse(marker.exists())
        self.assert_independent_originals(fixture)

    def test_independent_work_keeps_new_private_inputs_outside_retained_checkouts(self):
        fixture = self.independent_setup()
        original_state, original_lifecycle = self.state, self.lifecycle
        original_authorization_file = fixture["authorization_file"]
        for kind in ("authorization", "candidate", "state", "lifecycle"):
            with self.subTest(private_input=kind):
                inside = fixture["checkout"] / ".git" / ("independent-" + kind)
                authorization = dict(fixture["authorization"])
                try:
                    if kind == "authorization":
                        shutil.copy2(original_authorization_file, inside)
                        fixture["authorization_file"] = inside
                    elif kind == "candidate":
                        shutil.copy2(fixture["candidate"], inside)
                        authorization["source_candidate"] = dict(authorization["source_candidate"], path=str(inside))
                    elif kind == "state":
                        self.state = inside
                        authorization["new_state_path"] = str(inside)
                    else:
                        self.lifecycle = inside
                    self.file("independent-authorization", authorization)
                    self.assertNotEqual(self.independent_start(fixture, check=False).returncode, 0)
                    self.assertFalse(self.state.exists())
                    self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
                    self.assertFalse(self.lifecycle.exists())
                    self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                    self.assert_independent_originals(fixture)
                finally:
                    self.state, self.lifecycle = original_state, original_lifecycle
                    fixture["authorization_file"] = original_authorization_file
                    self.file("independent-authorization", fixture["authorization"])

    def test_independent_work_refuses_current_genesis_with_a_retained_state_pointer(self):
        fixture = self.independent_setup()
        self.independent_start(fixture)
        self.route()
        current = fixture["pointer"].read_bytes()
        stale = dict(json.loads(current), state_path=str(fixture["state"]))
        fixture["pointer"].write_text(json.dumps(stale))
        try:
            denied = self.cli("check", self.state, "--run-id", self.run_id, "--operation", "execution", check=False)
            self.assertNotEqual(denied.returncode, 0)
            self.assert_independent_originals(fixture)
        finally:
            fixture["pointer"].write_bytes(current)
        self.cli("check", self.state, "--run-id", self.run_id, "--operation", "execution")

    def test_independent_work_refuses_retained_source_recovery_without_source_writes(self):
        fixture = self.independent_setup()
        self.independent_start(fixture)
        current = fixture["pointer"].read_bytes()
        source_identity = fixture["state"].stat()
        current_root, current_driver = self.repo, self.driver
        self.repo = fixture["checkout"]
        self.driver = self.repo / fixture["prefix"] / "plan-execution-state.py"
        try:
            denied = self.cli("recover-state", fixture["state"], "--run-id", fixture["run"], check=False)
            self.assertNotEqual(denied.returncode, 0)
            self.assertEqual(fixture["state"].stat().st_ino, source_identity.st_ino)
            self.assertEqual(fixture["pointer"].read_bytes(), current)
        finally:
            self.repo, self.driver = current_root, current_driver
        self.cli("recover-state", self.state, "--run-id", self.run_id)
        self.assert_independent_originals(fixture)

    def test_independent_work_reads_fixed_objects_without_replacement_refs(self):
        fixture = self.independent_setup()
        tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=self.repo, text=True).strip()
        replacement = subprocess.check_output(
            ["git", "-c", "commit.gpgsign=false", "commit-tree", tree, "-m", "Unrelated replacement-only fixture tree"],
            cwd=self.repo, text=True).strip()
        subprocess.run(["git", "replace", fixture["source"]["source_head"], replacement], cwd=self.repo, check=True)
        self.independent_start(fixture)
        self.assertEqual(self.snapshot()["prior_execution"]["genesis_digest"], fixture["source"]["genesis_digest"])
        self.assert_independent_originals(fixture)

    def test_independent_snapshot_refuses_an_unrelated_managed_source_task(self):
        self.setup_policy()
        guard = self.governed_checkout()
        self.initialize()
        (self.repo / "allowed.txt").write_text("actual source candidate with unresolved findings\n")
        self.route()
        self.review(["High", "Medium"], session="snapshot-source-findings")
        source = self.snapshot()
        source_ref = subprocess.check_output(["git", "symbolic-ref", "HEAD"],
                                             cwd=self.repo, text=True).strip()
        prepared = subprocess.run([sys.executable, "-B", str(self.repo / "scripts/manage-plan-worktrees.py"),
            "prepare", "docs/plan/active/002-child.md", "--source-ref", source_ref,
            "--allowed-root", str(self.base / "managed-tasks"), "--owner-id", "unrelated-snapshot-owner"],
            cwd=self.repo, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(prepared.returncode, 0, prepared.stderr)
        result = json.loads(prepared.stdout)
        unrelated = Path(result["worktree"])
        record_path = Path(result["record"])
        record = json.loads(record_path.read_bytes())
        for label, path in guard.metadata_paths(guard.repository_identity(unrelated), record["task"]).items():
            if label != "directory":
                self.addCleanup(path.unlink, missing_ok=True)
        guard.require_task_worktree(unrelated, kind="plan")
        self.assertNotEqual(record["task"]["identity"]["path"], source["plan_path"])
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                cwd=unrelated, text=True).strip(), source["source_head"])
        for relative in (source["plan_path"], "docs/plan/plan.md"):
            self.assertEqual((unrelated / relative).read_bytes(), (self.repo / relative).read_bytes())
        index_name = guard.git_text(self.repo, "rev-parse", "--git-path", "index")
        index = Path(index_name) if Path(index_name).is_absolute() else self.repo / index_name
        originals = {path: (path.read_bytes(), path.stat().st_ino) for path in (
            self.state, Path(source["journal"]["path"]), index, self.ownership, record_path,
            self.repo / source["plan_path"], self.repo / "docs/plan/plan.md", self.repo / "allowed.txt")}
        with chdir(self.repo):
            controller = load_state_module(self.driver)
            with self.assertRaises(controller.StateError):
                controller.necessity_independent_snapshot(source, str(unrelated))
        for path, original in originals.items():
            self.assertEqual((path.read_bytes(), path.stat().st_ino), original, str(path))

    def test_independent_snapshot_preserves_expired_promoted_source_custody(self):
        context = self.promoted_worktree_fixture()
        guard = context["guard"]
        source, source_root = self.snapshot(), self.repo
        record = json.loads(self.ownership.read_bytes())
        self.assertNotEqual(record["task"]["identity"]["path"], source["plan_path"])
        record["owner"]["lease_expires_at"] = int(time.time()) - 1
        record = guard.add_content_digest(record)
        self.ownership.write_text(json.dumps(record))
        observer = self.base / "historical-snapshot-observer"
        subprocess.run(["git", "worktree", "add", "-q", "--detach", str(observer), source["source_head"]],
                       cwd=source_root, check=True, capture_output=True)
        index_name = guard.git_text(source_root, "rev-parse", "--git-path", "index")
        index = Path(index_name) if Path(index_name).is_absolute() else source_root / index_name
        originals = {path: (path.read_bytes(), path.stat().st_ino) for path in (
            self.state, Path(source["journal"]["path"]), index, self.ownership,
            source_root / source["plan_path"], source_root / "docs/plan/plan.md", source_root / "allowed.txt")}
        patch = subprocess.check_output(
            ["git", "-c", "core.fsmonitor=false", "--no-optional-locks", "diff", "--no-ext-diff", "--no-textconv",
             "--binary", "--full-index", source["source_head"], "--"], cwd=source_root,
            env=dict(os.environ, GIT_NO_REPLACE_OBJECTS="1"))
        with self.assertRaises(guard.WorktreeError):
            guard.require_task_worktree(source_root, kind="plan")
        with chdir(observer):
            controller = load_state_module(observer / "scripts/plan-execution-state.py")
            snapshot = controller.necessity_independent_snapshot(source, str(source_root))
        self.assertEqual(snapshot["candidate_digest"], digest(patch))
        self.assertEqual(snapshot["custody_digest"], canonical_digest(record))
        for path, original in originals.items():
            self.assertEqual((path.read_bytes(), path.stat().st_ino), original, str(path))

    def test_independent_snapshot_refuses_candidate_filters_before_source_diff(self):
        self.setup_policy()
        attributes = self.repo / ".gitattributes"
        attributes.write_text("allowed.txt -filter\n")
        self.source = self.commit("Publish source without checkout filters")
        self.governed_checkout()
        self.initialize()
        source, source_root = self.snapshot(), self.repo
        observer = self.base / "filter-snapshot-observer"
        subprocess.run(["git", "worktree", "add", "-q", "--detach", str(observer), source["source_head"]],
                       cwd=source_root, check=True, capture_output=True)
        attributes = source_root / ".gitattributes"
        (source_root / "allowed.txt").write_text("unaccepted candidate product\n")
        with chdir(observer):
            controller = load_state_module(observer / "scripts/plan-execution-state.py")
            baseline = controller.necessity_independent_snapshot(source, str(source_root))
        patch = subprocess.check_output(["git", "-c", "core.fsmonitor=false", "--no-optional-locks", "diff",
            "--no-ext-diff", "--no-textconv", "--binary", "--full-index", source["source_head"], "--"],
            cwd=source_root, env=dict(os.environ, GIT_NO_REPLACE_OBJECTS="1"))
        self.assertEqual(baseline["candidate_digest"], digest(patch))
        markers = []
        filters = []
        for name in ("unapproved", "unspecified", "unset"):
            for driver in ("clean", "process"):
                marker = self.base / ("unexpected-source-filter-" + name + "-" + driver)
                hook = self.base / ("source-filter-" + name + "-" + driver + ".sh")
                hook.write_text("#!/bin/sh\nprintf invoked > " + str(marker) + "\nexit 0\n")
                hook.chmod(0o700)
                filters.append((name, driver, hook))
                markers.append(marker)
        index_name = subprocess.check_output(["git", "rev-parse", "--git-path", "index"],
                                             cwd=source_root, text=True).strip()
        index = Path(index_name) if Path(index_name).is_absolute() else source_root / index_name
        for name, driver, hook in filters:
            subprocess.run(["git", "config", "filter." + name + "." + driver, str(hook)],
                           cwd=source_root, check=True)
            for location in ("worktree", "cached"):
                with self.subTest(filter_name=name, driver=driver, attribute_location=location):
                    attributes.write_text("allowed.txt -filter\n")
                    subprocess.run(["git", "add", "--", ".gitattributes"], cwd=source_root, check=True)
                    attributes.write_text("allowed.txt filter=" + name + "\n")
                    if location == "cached":
                        subprocess.run(["git", "add", "--", ".gitattributes"], cwd=source_root, check=True)
                        attributes.write_text("allowed.txt -filter\n")
                    originals = {path: (path.read_bytes(), path.stat().st_ino) for path in (
                        self.state, Path(source["journal"]["path"]), index, self.ownership, attributes,
                        source_root / source["plan_path"], source_root / "docs/plan/plan.md", source_root / "allowed.txt")}
                    with chdir(observer):
                        with self.assertRaises(controller.StateError):
                            controller.necessity_independent_snapshot(source, str(source_root))
                    self.assertFalse(any(marker.exists() for marker in markers))
                    for path, original in originals.items():
                        self.assertEqual((path.read_bytes(), path.stat().st_ino), original, str(path))
            subprocess.run(["git", "config", "--unset", "filter." + name + "." + driver],
                           cwd=source_root, check=True)

    def test_independent_activation_history_reader_preserves_source_without_callbacks(self):
        spec = importlib.util.spec_from_file_location(
            "independent_activation_reader_fixtures", ROOT / "tests/test-plan-restructure.py")
        fixtures = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixtures)
        builder = fixtures.PlanRestructureTest()
        builder.setUp()
        self.addCleanup(builder.tearDown)
        self.addCleanup(builder.doCleanups)
        if INSTALLED_SCRIPTS is not None:
            for name in ("restructure-plan.py", "plan_validation_commands.py"):
                shutil.copy2(INSTALLED_SCRIPTS / name, builder.repo / "scripts" / name)
            subprocess.run(["git", "add", "--", "scripts/restructure-plan.py", "scripts/plan_validation_commands.py"],
                           cwd=builder.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "Use actual installed activation readers", "--allow-empty"],
                           cwd=builder.repo, check=True)
            builder.spec = builder.make_spec()
            builder.write_spec()
        product = "coupled/generated.txt"
        coupled, _, target, successor = builder.prepare_coupled_spec(include_rebind=True, promotion_path=product)
        prepared = builder.run_spec_data(coupled, "independent-reader-coupled.json")
        self.assertEqual(prepared.returncode, 0, prepared.stderr)
        checked = builder.check_successor(successor, product_path=product)
        module = builder.load_restructure_module("independent_activation_reader")
        activation = builder.activation_spec(module=module, target_path=target, successor_path=successor,
                                              checked_path=checked, promoted_path=product)
        activated = builder.run_spec_data(activation, "independent-reader-activation.json")
        self.assertEqual(activated.returncode, 0, activated.stderr)
        index_name = subprocess.check_output(["git", "rev-parse", "--git-path", "index"],
                                             cwd=builder.repo, text=True).strip()
        index = Path(index_name) if Path(index_name).is_absolute() else builder.repo / index_name
        marker = builder.base / "unexpected-activation-source-callback"
        hook = builder.base / "activation-source-fsmonitor.sh"
        hook.write_text("#!/bin/sh\nprintf invoked > " + str(marker) + "\nexit 0\n")
        hook.chmod(0o700)
        subprocess.run(["git", "config", "core.fsmonitor", str(hook)], cwd=builder.repo, check=True)
        originals = {path: (path.read_bytes(), path.stat().st_ino) for path in (
            index, builder.repo / product, builder.repo / target, builder.repo / checked,
            builder.repo / module.REBIND_BASELINE_PATH)}
        verified = module.verify_repository_contracts()
        self.assertTrue(any(record.get("promoted_preservation_path") == product
                            for record in verified["rebind_records"]))
        self.assertFalse(marker.exists())
        for path, original in originals.items():
            self.assertEqual((path.read_bytes(), path.stat().st_ino), original, str(path))
        subprocess.run(["git", "config", "--unset", "core.fsmonitor"], cwd=builder.repo, check=True)
        filter_markers = []
        filters = []
        for name in ("unapproved", "unspecified", "unset"):
            for driver in ("clean", "process"):
                filter_marker = builder.base / ("unexpected-activation-filter-" + name + "-" + driver)
                filter_hook = builder.base / ("activation-filter-" + name + "-" + driver + ".sh")
                filter_hook.write_text("#!/bin/sh\nprintf invoked > " + str(filter_marker) + "\nexit 0\n")
                filter_hook.chmod(0o700)
                filters.append((name, driver, filter_hook))
                filter_markers.append(filter_marker)
        attributes = builder.repo / ".gitattributes"
        with (builder.repo / product).open("a") as handle:
            handle.write("unaccepted changed context product\n")
        for name, driver, filter_hook in filters:
            subprocess.run(["git", "config", "filter." + name + "." + driver, str(filter_hook)],
                           cwd=builder.repo, check=True)
            for location in ("worktree", "cached"):
                with self.subTest(filter_name=name, driver=driver, attribute_location=location):
                    attributes.write_text(product + " -filter\n")
                    subprocess.run(["git", "add", "--", ".gitattributes"], cwd=builder.repo, check=True)
                    attributes.write_text(product + " filter=" + name + "\n")
                    if location == "cached":
                        subprocess.run(["git", "add", "--", ".gitattributes"], cwd=builder.repo, check=True)
                        attributes.write_text(product + " -filter\n")
                    protected = {path: (path.read_bytes(), path.stat().st_ino) for path in (
                        index, attributes, builder.repo / product, builder.repo / target, builder.repo / checked,
                        builder.repo / module.REBIND_BASELINE_PATH)}
                    with self.assertRaises(module.RestructureError):
                        module.verify_repository_contracts()
                    self.assertFalse(any(path.exists() for path in filter_markers))
                    for path, original in protected.items():
                        self.assertEqual((path.read_bytes(), path.stat().st_ino), original, str(path))
            subprocess.run(["git", "config", "--unset", "filter." + name + "." + driver],
                           cwd=builder.repo, check=True)

    def test_independent_work_refuses_pending_source_review_without_mutating_it(self):
        fixture = self.independent_setup()
        child_context = self.repo, self.driver, self.state, self.run_id, self.source, self.lifecycle
        self.repo = fixture["checkout"]
        self.f.repo = self.repo
        self.driver = self.repo / fixture["prefix"] / "plan-execution-state.py"
        self.state, self.run_id = fixture["state"], fixture["run"]
        self.source, self.lifecycle = fixture["source"]["source_head"], fixture["source_lifecycle"]
        self.reserve_review()  # Offline reservation only; no model or service is invoked.
        pending_source = self.snapshot()
        pending_state_bytes = self.state.read_bytes()
        pending_journal_bytes = Path(pending_source["journal"]["path"]).read_bytes()
        self.repo, self.driver, self.state, self.run_id, self.source, self.lifecycle = child_context
        self.f.repo = self.repo
        authorization = dict(fixture["authorization"], source_state_digest=digest(pending_state_bytes))
        self.file("independent-authorization", authorization)
        self.assertNotEqual(self.independent_start(fixture, check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assertEqual(fixture["state"].read_bytes(), pending_state_bytes)
        self.assertEqual(Path(pending_source["journal"]["path"]).read_bytes(), pending_journal_bytes)
        self.assertIsNotNone(pending_source["current_work"]["open_review"])

    def test_independent_work_refuses_changed_owner_policy(self):
        fixture = self.independent_setup()
        policy_path = self.repo / "docs/agent/delegation-policy.json"
        policy = json.loads(policy_path.read_text())
        policy["owner_instruction"] = "Different owner policy is not an equivalent admission."
        policy_path.write_text(json.dumps(policy))
        self.source = self.commit("Publish incompatible owner policy in the isolated refusal fixture")
        authorization = dict(fixture["authorization"], new_source_head=self.source,
                             new_policy_digest=digest(policy_path.read_bytes()))
        self.file("independent-authorization", authorization)
        self.assertNotEqual(self.independent_start(fixture, check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assert_independent_originals(fixture)

    def parent_timeout_fixture(self, *, generated=False, workflow_required=False, large_history=False, source_findings=None):
        """Synthetic parent observations test protocol, not runtime or service authenticity."""
        self.setup_policy(generated=generated, validation=["git diff --check"])
        if workflow_required and not generated:
            self.f.plan.write_text(self.f.plan.read_text().replace("required_specs:\n  - AGENTS.md\n",
                "required_specs:\n  - AGENTS.md\n  - docs/agent/SPEC_PLAN_WORKFLOW.md\n"))
            self.source = self.commit("Declare the canonical workflow as a protected source specification")
        self.initialize()
        if large_history:
            with chdir(self.repo):
                controller = load_state_module(self.driver)
                state = controller.read_state(self.state)
                for index in range(384):
                    event = controller.necessity_new_event(state, controller.argparse.Namespace(event_id=f"retained-history-{index}"),
                        "elapsed_checkpoint", "", {})
                    controller.necessity_append(self.state, state, event)
                    controller.necessity_fold(state, event)
        (self.repo / "allowed.txt").write_text("unaccepted original candidate\n")
        self.route(); self.review()
        before = self.snapshot()
        start = time.time_ns()
        finish = start + 2_000_000_000
        capture = self.file("timeout-capture", {"command": "uv run --locked git diff --check",
            "cwd": str(self.repo), "environment": {"VIRTUAL_ENV": str(self.repo / ".venv"),
            "PYTHONDONTWRITEBYTECODE": "1"}, "exit_status": 143, "started_unix_ns": start,
            "finished_unix_ns": finish, "stdout": "synthetic incomplete validation", "stderr": ""})
        process = self.file("timeout-process", {"capture": str(capture), "command": ["uv", "run", "--locked", "git", "diff", "--check"],
            "cwd": str(self.repo), "exit_status": 143, "started_unix_ns": start,
            "finished_unix_ns": finish, "pid": 12345, "process_group": 12345,
            "process_started": True, "timed_out": True})
        prefix = {"stage": "authoritative_validation", "commands": [{"command": "git diff --check",
            "exit_status": 143, "output_digest": digest(capture.read_bytes())}], "started_unix_ns": start,
            "finished_unix_ns": finish, "execution_genesis_digest": before["genesis_digest"],
            "review_target_digest": self.target()}
        prefix_path = self.file("timeout-prefix", prefix)
        self.record("authoritative_validation", prefix)
        failed = self.snapshot()
        forensic = self.file("timeout-forensic", {"schema_version": 1,
            "execution_genesis_digest": failed["genesis_digest"], "failure_event_digest": failed["current_work"]["failure"]["event_digest"],
            "affected_invariant_digest": failed["primary_invariant_digest"], "review_target_digest": self.target(),
            "plan_digest": failed["plan_digest"], "original_operation": {
                "capture_digest": digest(capture.read_bytes()), "process_digest": digest(process.read_bytes()),
                "failed_prefix_report_digest": digest(prefix_path.read_bytes()), "command": "uv run --locked git diff --check",
                "configured_parent_timeout_seconds": 1, "exit_status": 143, "timed_out": True,
                "observed_duration_seconds": 2.0}})
        self.review(source_findings, session="offline-post-timeout-diagnosis")
        state = self.snapshot()
        self.record("failure_diagnosis", {"failure_digest": state["current_work"]["failure"]["event_digest"],
            "review_receipt_digest": state["current_work"]["review"]["evidence"]["receipt_digest"],
            "result": "confirmed", "invariant_digest": state["primary_invariant_digest"],
            "reproduction_digest": digest(forensic.read_bytes())})
        source = self.snapshot()
        source_path = self.state
        journal = Path(source["journal"]["path"])
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        saved_pointer = self.base / "timeout-original-pointer.json"
        saved_pointer.write_bytes(pointer.read_bytes()); saved_pointer.chmod(0o600)
        candidate = self.base / "timeout-original-candidate.patch"
        candidate.write_bytes(subprocess.check_output(["git", "diff", "--binary", "--full-index", self.source, "--", "allowed.txt"], cwd=self.repo))
        candidate.chmod(0o600)
        self.f.plan.write_text(self.f.plan.read_text() + "- Retained offline parent-timeout observation.\n")
        saved_plan = self.base / "timeout-saved-plan.md"
        saved_plan.write_bytes(self.f.plan.read_bytes()); saved_plan.chmod(0o600)
        subprocess.run(["git", "add", "--", str(self.f.plan.relative_to(self.repo))], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish preserved timeout notes without accepting the candidate"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        current_candidate = self.base / "timeout-current-candidate.patch"
        current_candidate.write_bytes(subprocess.check_output(
            ["git", "diff", "--binary", "--full-index", self.source, "--", "allowed.txt"], cwd=self.repo))
        current_candidate.chmod(0o600)
        original_paths = [source_path, journal, self.f.registry, *journal.with_name(journal.name + ".records").iterdir()]
        originals = {path: path.read_bytes() for path in original_paths}
        self.state, self.lifecycle, self.run_id = self.base / "fresh-timeout.json", self.base / "fresh-timeout-lifecycle.json", "fresh-after-timeout"
        def reference(path):
            return {"path": str(path), "digest": digest(path.read_bytes())}
        authorization = {"schema_version": 1,
            "owner_authorization": "Start one fresh execution with unchanged requirements in this offline fixture only.",
            "owner_source": "explicit synthetic owner instruction; not operational adoption",
            "parent_disposition": "no_product_defect_or_boundary_change_established",
            "parent_judgment": "Synthetic fixture asserts only parent-deadline observations; no product defect or boundary drift established.",
            "source_state": reference(source_path), "source_journal": reference(journal), "source_pointer": reference(saved_pointer),
            "source_candidate": reference(candidate), "saved_plan": reference(saved_plan), "capture": reference(capture),
            "current_candidate": reference(current_candidate),
            "candidate_provenance": "Explicit offline current task snapshot after separately published notes; no old review or validation credit.",
            "process": reference(process), "forensic": reference(forensic), "failed_prefix": reference(prefix_path),
            "source_checkout": str(self.repo), "new_run_id": self.run_id, "new_state_path": str(self.state),
            "new_lifecycle_path": str(self.lifecycle), "new_plan_path": source["plan_path"],
            "new_plan_digest": digest(self.f.plan.read_bytes()), "new_source_head": self.source,
            "new_policy_digest": digest(self.policy_file.read_bytes())}
        return {"authorization": authorization, "source": source, "source_state": source_path,
                "originals": originals, "pointer": pointer, "pointer_bytes": pointer.read_bytes(),
                "path": self.file("timeout-authorization", authorization)}

    def parent_timeout_start(self, fixture, *, prepare=False, explicit=True, check=True, extra=(), policy=True, timeout=None):
        arguments = ["prepare-parent-direct" if prepare else "init"]
        if not prepare:
            arguments += [self.state, "--plan-digest", digest(self.f.plan.read_bytes()),
                          "--primary-invariant-digest", digest("one invariant"), "--implementation-mode", "parent_direct"]
        else:
            arguments += [self.state, "--continuation-registry", self.base / "unused-timeout-continuations.jsonl"]
        arguments += ["--run-id", self.run_id, "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.lifecycle, "--reviewer-registry", self.f.registry]
        if policy:
            arguments += ["--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source]
        if explicit:
            arguments += ["--parent-timeout-evidence", fixture["path"]]
        return self.cli(*arguments, *extra, check=check, timeout=timeout)

    def assert_parent_timeout_refusal(self, fixture, *, prepare=False, explicit=True, extra=()):
        result = self.parent_timeout_start(fixture, prepare=prepare, explicit=explicit, check=False, extra=extra)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.state.exists())
        self.assertFalse(self.lifecycle.exists())
        self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
        self.assertFalse(Path(str(self.state) + ".events.jsonl.records").exists())
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
        return result

    def exercise_parent_timeout_contract(self, *, generated=False, prepare=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        self.assert_parent_timeout_refusal(fixture, prepare=prepare, explicit=False)
        original = fixture["path"].read_bytes()
        for field, invalid in (("owner_authorization", "TODO"), ("parent_disposition", "product_defect_established"),
                               ("new_run_id", "another-run"), ("new_plan_path", "docs/plan/active/002-child.md"),
                               ("new_policy_digest", digest("changed owner policy"))):
            with self.subTest(field=field):
                changed = dict(fixture["authorization"], **{field: invalid})
                fixture["path"].write_text(json.dumps(changed))
                self.assert_parent_timeout_refusal(fixture, prepare=prepare)
        fixture["path"].write_bytes(original)
        for key in ("source_state", "source_journal", "source_candidate", "current_candidate", "saved_plan", "capture", "forensic", "failed_prefix"):
            with self.subTest(digest=key):
                changed = json.loads(original)
                changed[key]["digest"] = digest("replaced retained evidence")
                fixture["path"].write_text(json.dumps(changed))
                self.assert_parent_timeout_refusal(fixture, prepare=prepare)
        fixture["path"].write_bytes(original)
        process = Path(fixture["authorization"]["process"]["path"])
        process_original = process.read_bytes()
        non_timeout = json.loads(process_original); non_timeout["timed_out"] = False
        process.write_text(json.dumps(non_timeout))
        changed = json.loads(original); changed["process"]["digest"] = digest(process.read_bytes())
        fixture["path"].write_text(json.dumps(changed))
        self.assert_parent_timeout_refusal(fixture, prepare=prepare)
        process.write_bytes(process_original); fixture["path"].write_bytes(original)
        self.assert_parent_timeout_refusal(fixture, prepare=prepare,
            extra=("--independent-work-evidence", fixture["path"]))
        self.parent_timeout_start(fixture, prepare=prepare)
        child = self.snapshot()
        self.assertEqual(child["current_work"], STATE_MODULE.necessity_initial_work())
        self.assertNotEqual(child["genesis_digest"], fixture["source"]["genesis_digest"])
        self.assertEqual(child["state"], "active")
        prior = child["prior_execution"]
        self.assertEqual(prior["transition"]["kind"], "parent_validation_timeout")
        self.assertEqual(prior["genesis_digest"], fixture["source"]["genesis_digest"])
        self.assertEqual(prior["event_chain_digest"], fixture["source"]["event_chain_digest"])
        self.assertEqual(prior["state"], "diagnosis_required")
        self.assertEqual(prior["cumulative_known"], {key: fixture["source"]["current_work"][key] for key in STATE_MODULE.NECESSITY_COUNTERS})
        self.assertEqual(child["execution_policy"]["value"]["unknown_historical_consumption"],
                         fixture["source"]["execution_policy"]["value"]["unknown_historical_consumption"])
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
        self.assertEqual(json.loads(fixture["pointer"].read_text())["genesis_digest"], child["genesis_digest"])
        self.assertNotEqual(self.gate("completion").returncode, 0)
        old_mutation = self.cli("record", fixture["source_state"], "--run-id", fixture["source"]["run_id"],
            "--event-id", "cannot-reopen-timeout", "--event-type", "elapsed_checkpoint", check=False)
        self.assertNotEqual(old_mutation.returncode, 0)
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_fresh_execution_contract(self):
        self.exercise_parent_timeout_contract()

    def test_parent_timeout_preparation_contract(self):
        self.exercise_parent_timeout_contract(prepare=True)

    def test_generated_parent_timeout_fresh_execution_contract(self):
        self.exercise_parent_timeout_contract(generated=True)

    def test_generated_parent_timeout_preparation_contract(self):
        self.exercise_parent_timeout_contract(generated=True, prepare=True)

    def test_parent_timeout_private_paths_and_destinations_refuse_without_effects(self):
        fixture = self.parent_timeout_fixture()
        authorization = fixture["path"].read_bytes()
        capture = Path(fixture["authorization"]["capture"]["path"])
        for kind in ("symlink", "hardlink", "public"):
            with self.subTest(ownership=kind):
                alias = self.base / ("unsafe-timeout-" + kind)
                changed = json.loads(authorization)
                if kind == "symlink":
                    alias.symlink_to(capture)
                    changed["capture"]["path"] = str(alias)
                elif kind == "hardlink":
                    os.link(capture, alias)
                    changed["capture"]["path"] = str(alias)
                else:
                    capture.chmod(0o644)
                fixture["path"].write_text(json.dumps(changed))
                try:
                    self.assert_parent_timeout_refusal(fixture)
                finally:
                    alias.unlink(missing_ok=True)
                    capture.chmod(0o600)
                    fixture["path"].write_bytes(authorization)
        original_state, original_lifecycle = self.state, self.lifecycle
        for alias in (fixture["source_state"], Path(fixture["authorization"]["source_candidate"]["path"]),
                      self.f.registry, fixture["path"], Path(fixture["source"]["journal"]["path"] + ".records") / "reserved.json"):
            with self.subTest(destination=str(alias)):
                changed = json.loads(authorization)
                changed["new_state_path"] = str(alias)
                self.state = alias
                fixture["path"].write_text(json.dumps(changed))
                self.assertNotEqual(self.parent_timeout_start(fixture, check=False).returncode, 0)
                self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
                self.assertFalse(original_state.exists())
                self.assertFalse(original_lifecycle.exists())
        self.state = original_state
        fixture["path"].write_bytes(authorization)
        self.lifecycle = self.base / "necessity-lifecycle.json"  # Original absent lifecycle must stay reserved.
        changed = json.loads(authorization); changed["new_lifecycle_path"] = str(self.lifecycle)
        fixture["path"].write_text(json.dumps(changed))
        self.assert_parent_timeout_refusal(fixture)
        self.lifecycle = original_lifecycle
        fixture["path"].write_bytes(authorization)
        self.parent_timeout_start(fixture)
        self.assertEqual(self.snapshot()["prior_execution"]["state"], "diagnosis_required")

    def exercise_timeout_registry_first_effects(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        for parent in (self.base / "missing-timeout-registry", self.repo / "missing-timeout-registry"):
            with self.subTest(registry_parent=str(parent)):
                registry = parent / "reviewers.jsonl"
                self.assertFalse(parent.exists())
                self.assert_parent_timeout_refusal(fixture, extra=("--reviewer-registry", registry))
                self.assertFalse(parent.exists())
                self.assertFalse(registry.exists())
                self.assertFalse(Path(str(registry) + ".lock").exists())
                self.assertFalse(Path(str(self.state) + ".lock").exists())
        self.parent_timeout_start(fixture)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())

    def test_parent_timeout_direct_init_rejects_registry_before_filesystem_effects(self):
        self.exercise_timeout_registry_first_effects()

    def test_generated_parent_timeout_direct_init_rejects_registry_before_filesystem_effects(self):
        self.exercise_timeout_registry_first_effects(generated=True)

    def exercise_timeout_registry_private_inputs(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        for path in (self.f.registry, Path(str(self.f.registry) + ".lock")):
            original = path.read_bytes()
            for kind in ("missing", "public", "hardlink", "fifo"):
                with self.subTest(registry_input=str(path), unsafe=kind):
                    alias = self.base / "unsafe-existing-registry-alias"
                    if kind == "missing":
                        path.unlink()
                    elif kind == "public":
                        path.chmod(0o644)
                    elif kind == "fifo":
                        path.unlink()
                        os.mkfifo(path, 0o600)
                    else:
                        os.link(path, alias)
                    try:
                        result = self.parent_timeout_start(fixture, check=False, timeout=20)
                        self.assertNotEqual(result.returncode, 0, result.stdout)
                        self.assertFalse(self.state.exists())
                        self.assertFalse(self.lifecycle.exists())
                        self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
                        self.assertFalse(Path(str(self.state) + ".events.jsonl.records").exists())
                        self.assertFalse(Path(str(self.state) + ".lock").exists())
                        if kind == "missing":
                            self.assertFalse(path.exists())
                        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                    finally:
                        alias.unlink(missing_ok=True)
                        if kind == "fifo":
                            path.unlink()
                        if kind in ("missing", "fifo"):
                            path.write_bytes(original)
                        path.chmod(0o600)
                    self.assertEqual(path.read_bytes(), original)
                    self.assertEqual({item: item.read_bytes() for item in fixture["originals"]}, fixture["originals"])
        self.parent_timeout_start(fixture)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())

    def test_parent_timeout_direct_init_requires_existing_private_registry_and_lock(self):
        self.exercise_timeout_registry_private_inputs()

    def test_generated_parent_timeout_direct_init_requires_existing_private_registry_and_lock(self):
        self.exercise_timeout_registry_private_inputs(generated=True)

    def exercise_timeout_first_preparation(self, *, generated=False):
        self.setup_policy(generated=generated)
        self.f.registry = self.base / "fresh-default-reviewer-registry.jsonl"
        missing_input = self.file("irrelevant-first-timeout-input", {})
        arguments = ["prepare-parent-direct", self.state, "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.lifecycle, "--reviewer-registry", self.f.registry,
            "--continuation-registry", self.base / "unused-default-continuations.jsonl"]
        refused = self.cli(*arguments, "--parent-timeout-evidence", missing_input, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(self.f.registry.exists())
        self.assertFalse(self.state.exists())
        self.assertFalse(self.lifecycle.exists())
        self.cli(*arguments)
        state = self.snapshot()
        self.assertEqual(state["schema_version"], 8)
        self.assertIsNone(state["prior_execution"])
        self.assertEqual(state["current_work"], STATE_MODULE.necessity_initial_work())
        self.assertEqual(state["reviewer_registry_path"], str(self.f.registry))
        self.assertEqual(state["reviewer_registry"]["event_count"], 0)

    def test_timeout_option_preserves_first_preparation_registry_creation(self):
        self.exercise_timeout_first_preparation()

    def test_generated_timeout_option_preserves_first_preparation_registry_creation(self):
        self.exercise_timeout_first_preparation(generated=True)

    def test_timeout_option_never_falls_back_to_legacy_policy(self):
        self.setup_policy()
        self.policy_file.unlink()
        fixture = {"path": self.file("irrelevant-legacy-timeout-input", {})}
        registry_before = self.f.registry.read_bytes()
        for prepare in (False, True):
            with self.subTest(prepare=prepare):
                self.assertNotEqual(self.parent_timeout_start(fixture, prepare=prepare, policy=False, check=False).returncode, 0)
                self.assertFalse(self.state.exists())
                self.assertFalse(self.lifecycle.exists())
                self.assertEqual(self.f.registry.read_bytes(), registry_before)

    def test_parent_timeout_preserves_manifest_notes_specs_and_owner_policy(self):
        fixture = self.parent_timeout_fixture()
        authorization = fixture["path"].read_bytes()
        plan_before = self.f.plan.read_bytes()
        spec = self.repo / "AGENTS.md"
        spec_before = spec.read_bytes()
        policy_before = self.policy_file.read_bytes()

        def publish_context(*paths):
            subprocess.run(["git", "add", "--", *(str(path.relative_to(self.repo)) for path in paths)], cwd=self.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "Publish an offline protected-boundary counterexample"], cwd=self.repo, check=True)
            self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
            changed = json.loads(authorization)
            changed.update(new_source_head=self.source, new_plan_digest=digest(self.f.plan.read_bytes()),
                           new_policy_digest=digest(self.policy_file.read_bytes()))
            fixture["path"].write_text(json.dumps(changed))

        self.f.plan.write_bytes(plan_before.replace(b"Test acceptance.", b"Different source acceptance."))
        self.assertNotEqual(self.f.plan.read_bytes(), plan_before)
        publish_context(self.f.plan)
        self.assert_parent_timeout_refusal(fixture)
        self.f.plan.write_bytes(plan_before.replace(b"- Retained offline parent-timeout observation.\n", b""))
        publish_context(self.f.plan)
        self.assert_parent_timeout_refusal(fixture)
        self.f.plan.write_bytes(plan_before)
        spec.write_bytes(spec_before + b"\nChanged required safety specification.\n")
        publish_context(self.f.plan, spec)
        self.assert_parent_timeout_refusal(fixture)
        spec.write_bytes(spec_before)
        policy = json.loads(policy_before)
        policy["owner_instruction"] = "Changed owner approval is not inherited authorization."
        self.policy_file.write_text(json.dumps(policy))
        publish_context(spec, self.policy_file)
        self.assert_parent_timeout_refusal(fixture)
        self.policy_file.write_bytes(policy_before)
        publish_context(self.policy_file)
        self.parent_timeout_start(fixture)
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.route()
        self.gate("execution", check=True)
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_revalidates_retained_authorization_after_admission(self):
        fixture = self.parent_timeout_fixture()
        self.parent_timeout_start(fixture)
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.route()
        self.gate("execution", check=True)
        current_before = self.state.read_bytes()
        authorization = fixture["path"].read_bytes()
        changed = json.loads(authorization)
        changed["owner_authorization"] = "A different instruction cannot replace the admitted original."
        fixture["path"].write_text(json.dumps(changed))
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertEqual(self.state.read_bytes(), current_before)
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
        fixture["path"].write_bytes(authorization)
        self.gate("execution", check=True)

    def exercise_timeout_adopted_workflow(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated, workflow_required=True)
        relative = (".project-agent-workflow/" if generated else "") + "docs/agent/SPEC_PLAN_WORKFLOW.md"
        spec = self.repo / relative
        spec.write_text(spec.read_text() + "\nOffline separately adopted timeout-control procedure.\n")
        subprocess.run(["git", "add", "--", relative], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish offline control maintenance before separate adoption"], cwd=self.repo, check=True)
        control = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.source = control
        changed = dict(fixture["authorization"], new_source_head=self.source)
        fixture["path"].write_text(json.dumps(changed))
        self.assert_parent_timeout_refusal(fixture)
        policy = json.loads(self.policy_file.read_text())
        policy["controller_adoption_commit"] = control
        self.policy_file.write_text(json.dumps(policy))
        subprocess.run(["git", "add", "--", "docs/agent/delegation-policy.json"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Explicit synthetic offline adoption; preserve all other owner obligations"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        changed.update(new_source_head=self.source, new_policy_digest=digest(self.policy_file.read_bytes()))
        fixture["path"].write_text(json.dumps(changed))
        self.parent_timeout_start(fixture)
        child = self.snapshot()
        self.assertEqual(child["execution_policy"]["value"]["controller_adoption_commit"], control)
        self.assertEqual(child["prior_execution"]["state"], "diagnosis_required")
        self.assertEqual(child["current_work"], STATE_MODULE.necessity_initial_work())
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_accepts_only_separately_adopted_workflow_delta(self):
        self.exercise_timeout_adopted_workflow()

    def test_generated_parent_timeout_accepts_only_separately_adopted_workflow_delta(self):
        self.exercise_timeout_adopted_workflow(generated=True)

    def test_parent_timeout_refuses_unrecorded_current_target(self):
        fixture = self.parent_timeout_fixture()
        product = self.repo / "allowed.txt"
        original = product.read_bytes()
        product.write_text("unrecorded new target must not receive a fresh genesis\n")
        self.assert_parent_timeout_refusal(fixture)
        product.write_bytes(original)
        self.parent_timeout_start(fixture)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())

    def exercise_parent_timeout_admission_race(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        state_parent = self.base / "absent-raced-state-parent"
        self.state = state_parent / "fresh-timeout.json"
        authorization = dict(fixture["authorization"], new_state_path=str(self.state))
        fixture["path"].write_text(json.dumps(authorization))
        product = self.repo / "allowed.txt"
        original = product.read_bytes()
        controller = load_state_module(self.driver)
        original_lock = controller.necessity_read_lock

        @controller.contextlib.contextmanager
        def changed_at_source_lock(path):
            with original_lock(path) as lock:
                if path == fixture["source_state"]:
                    product.write_text("unrecorded target changed after the initial admission check\n")
                yield lock

        args = controller.parser().parse_args(["init", str(self.state), "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--plan-digest", digest(self.f.plan.read_bytes()),
            "--source-head", self.source, "--primary-invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(self.lifecycle), "--implementation-mode", "parent_direct",
            "--reviewer-registry", str(self.f.registry), "--execution-policy", "docs/agent/delegation-policy.json",
            "--execution-policy-commit", self.source, "--parent-timeout-evidence", str(fixture["path"])])
        try:
            with chdir(self.repo), mock.patch.object(controller, "necessity_read_lock", changed_at_source_lock):
                with self.assertRaises(controller.StateError):
                    controller.necessity_init(args)
            self.assertFalse(self.state.exists())
            self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
            self.assertFalse(Path(str(self.state) + ".events.jsonl.records").exists())
            self.assertFalse(Path(str(self.state) + ".lock").exists())
            self.assertFalse(state_parent.exists())
            self.assertFalse(self.lifecycle.exists())
            self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
            self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
        finally:
            product.write_bytes(original)
        self.parent_timeout_start(fixture)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())

    def test_parent_timeout_rechecks_current_target_under_admission_locks(self):
        self.exercise_parent_timeout_admission_race()

    def test_generated_parent_timeout_rechecks_current_target_under_admission_locks(self):
        self.exercise_parent_timeout_admission_race(generated=True)

    def exercise_parent_timeout_fifo_evidence(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        authorization = fixture["path"].read_bytes()
        for key in ("authorization", "capture", "source_state", "source_journal", "referenced_journal"):
            with self.subTest(fifo_input=key):
                saved = self.base / "saved-regular-timeout-input"
                if key == "referenced_journal":
                    path = self.base / "unbound-fifo-journal"
                    changed = json.loads(authorization)
                    changed["source_journal"]["path"] = str(path)
                    fixture["path"].write_text(json.dumps(changed))
                else:
                    path = fixture["path"] if key == "authorization" else Path(fixture["authorization"][key]["path"])
                    path.rename(saved)
                os.mkfifo(path, 0o600)
                try:
                    refused = self.parent_timeout_start(fixture, prepare=generated, check=False, timeout=5)
                    self.assertNotEqual(refused.returncode, 0, refused.stdout)
                    self.assertFalse(self.state.exists())
                    self.assertFalse(self.lifecycle.exists())
                    self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
                    self.assertFalse(Path(str(self.state) + ".events.jsonl.records").exists())
                    self.assertFalse(Path(str(self.state) + ".lock").exists())
                    self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                finally:
                    path.unlink()
                    if key != "referenced_journal":
                        saved.rename(path)
                    fixture["path"].write_bytes(authorization)
                self.assertEqual({item: item.read_bytes() for item in fixture["originals"]}, fixture["originals"])
        self.parent_timeout_start(fixture, prepare=generated)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())

    def test_parent_timeout_rejects_fifo_evidence_without_effects(self):
        self.exercise_parent_timeout_fifo_evidence()

    def test_generated_parent_timeout_rejects_fifo_evidence_without_effects(self):
        self.exercise_parent_timeout_fifo_evidence(generated=True)

    def exercise_parent_timeout_registry_recheck_races(self, *, generated=False):
        for kind in ("missing_lock", "fifo_registry", "public_registry", "hardlink_registry"):
            with self.subTest(registry_race=kind):
                case = NecessityExecutionTest()
                case.setUp()
                original_driver = None
                try:
                    fixture = case.parent_timeout_fixture(generated=generated)
                    registry = case.f.registry
                    lock = Path(str(registry) + ".lock")
                    saved = case.base / "saved-registry-race-input"
                    alias = case.base / "raced-registry-hardlink"
                    original_driver = case.driver
                    actor = case.base / "registry-race-controller.py"
                    actor.write_text(f"""
import importlib.util
import os
from pathlib import Path
import sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("raced_timeout_controller", {str(original_driver)!r})
controller = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = controller
spec.loader.exec_module(controller)
registry = Path({str(registry)!r})
lock = Path({str(lock)!r})
saved = Path({str(saved)!r})
alias = Path({str(alias)!r})
kind = {kind!r}
original = controller.read_reviewer_registry
changed = False
def mutate_after_initial_private_read(path, **kwargs):
    global changed
    value = original(path, **kwargs)
    if path == registry and kwargs.get("require_private") and not changed:
        changed = True
        if kind == "missing_lock":
            lock.rename(saved)
        elif kind == "fifo_registry":
            registry.rename(saved)
            os.mkfifo(registry, 0o600)
        elif kind == "public_registry":
            registry.chmod(0o644)
        else:
            os.link(registry, alias)
    return value
controller.read_reviewer_registry = mutate_after_initial_private_read
try:
    controller.necessity_init(controller.parser().parse_args())
except (controller.StateError, OSError):
    raise SystemExit(77)
""")
                    case.driver = actor
                    refused = case.parent_timeout_start(fixture, check=False, timeout=5)
                    self.assertEqual(refused.returncode, 77, refused.stderr)
                    self.assertFalse(case.state.exists())
                    self.assertFalse(case.lifecycle.exists())
                    self.assertFalse(Path(str(case.state) + ".events.jsonl").exists())
                    self.assertFalse(Path(str(case.state) + ".events.jsonl.records").exists())
                    self.assertFalse(Path(str(case.state) + ".lock").exists())
                    self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                    if kind == "missing_lock":
                        self.assertTrue(saved.is_file())
                        self.assertFalse(lock.exists())
                    elif kind == "fifo_registry":
                        self.assertTrue(stat.S_ISFIFO(registry.stat().st_mode))
                    elif kind == "public_registry":
                        self.assertEqual(stat.S_IMODE(registry.stat().st_mode), 0o644)
                    else:
                        self.assertEqual(registry.stat().st_nlink, 2)
                finally:
                    try:
                        if original_driver is not None:
                            case.driver = original_driver
                            if saved.exists():
                                target = lock if kind == "missing_lock" else registry
                                target.unlink(missing_ok=True)
                                saved.rename(target)
                            registry.chmod(0o600)
                            alias.unlink(missing_ok=True)
                            self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
                    finally:
                        case.tearDown()

    def test_parent_timeout_registry_races_refuse_without_recreating_locks(self):
        self.exercise_parent_timeout_registry_recheck_races()

    def test_generated_parent_timeout_registry_races_refuse_without_recreating_locks(self):
        self.exercise_parent_timeout_registry_recheck_races(generated=True)

    def exercise_parent_timeout_unsafe_state_lock(self, *, generated=False):
        for kind in ("fifo", "public", "hardlink"):
            with self.subTest(state_lock=kind):
                case = NecessityExecutionTest()
                case.setUp()
                try:
                    fixture = case.parent_timeout_fixture(generated=generated)
                    lock = Path(str(case.state) + ".lock")
                    unrelated = case.base / "unrelated-private-lock-storage"
                    unrelated.write_bytes(b"preserve independent storage\n")
                    unrelated.chmod(0o600)
                    if kind == "fifo":
                        os.mkfifo(lock, 0o600)
                    elif kind == "public":
                        lock.write_bytes(b"preserve public lock\n")
                        lock.chmod(0o644)
                    else:
                        os.link(unrelated, lock)
                    before = lock.stat()
                    refused = case.parent_timeout_start(fixture, prepare=generated, check=False, timeout=5)
                    self.assertNotEqual(refused.returncode, 0, refused.stdout)
                    self.assertFalse(case.state.exists())
                    self.assertFalse(case.lifecycle.exists())
                    self.assertFalse(Path(str(case.state) + ".events.jsonl").exists())
                    self.assertFalse(Path(str(case.state) + ".events.jsonl.records").exists())
                    self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                    self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
                    after = lock.stat()
                    self.assertEqual((after.st_dev, after.st_ino, after.st_mode, after.st_uid, after.st_nlink),
                                     (before.st_dev, before.st_ino, before.st_mode, before.st_uid, before.st_nlink))
                    self.assertEqual(unrelated.read_bytes(), b"preserve independent storage\n")
                    if kind == "public":
                        self.assertEqual(lock.read_bytes(), b"preserve public lock\n")
                    lock.unlink()
                    lock.write_bytes(b"existing private regular execution lock\n")
                    lock.chmod(0o600)
                    case.parent_timeout_start(fixture, prepare=generated)
                    self.assertEqual(case.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())
                finally:
                    case.tearDown()

    def test_parent_timeout_rejects_unsafe_existing_state_locks(self):
        self.exercise_parent_timeout_unsafe_state_lock()

    def test_generated_parent_timeout_rejects_unsafe_existing_state_locks(self):
        self.exercise_parent_timeout_unsafe_state_lock(generated=True)

    def test_parent_timeout_refuses_another_registered_checkout(self):
        fixture = self.parent_timeout_fixture()
        original_repo, original_driver = self.repo, self.driver
        original_plan, original_child = self.f.plan, self.f.child_plan
        other = self.base / "different-registered-timeout-checkout"
        subprocess.run(["git", "worktree", "add", "--quiet", "--detach", str(other), self.source], cwd=self.repo, check=True)
        (other / "allowed.txt").write_bytes((self.repo / "allowed.txt").read_bytes())
        self.repo = self.f.repo = other
        self.f.plan = other / original_plan.relative_to(original_repo)
        self.f.child_plan = other / original_child.relative_to(original_repo)
        try:
            self.assert_parent_timeout_refusal(fixture)
        finally:
            self.repo = self.f.repo = original_repo
            self.driver = original_driver
            self.f.plan, self.f.child_plan = original_plan, original_child
        self.parent_timeout_start(fixture)
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def exercise_parent_timeout_operational_paths(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        authorization = fixture["path"].read_bytes()
        current_candidate = Path(fixture["authorization"]["current_candidate"]["path"])
        identities = [fixture["source_state"], Path(fixture["source"]["journal"]["path"]), self.f.registry, fixture["pointer"]]
        for identity in identities:
            lock = identity.with_name(identity.name + ".lock")
            before = lock.read_bytes() if lock.exists() else None
            mode = lock.stat().st_mode & 0o777 if lock.exists() else None
            with self.subTest(lock=str(lock)):
                lock.write_bytes(current_candidate.read_bytes())
                lock.chmod(0o600)
                changed = json.loads(authorization)
                changed["current_candidate"] = {"path": str(lock), "digest": digest(lock.read_bytes())}
                fixture["path"].write_text(json.dumps(changed))
                try:
                    self.assert_parent_timeout_refusal(fixture)
                finally:
                    if before is None:
                        lock.unlink()
                    else:
                        lock.write_bytes(before)
                        lock.chmod(mode)
                    fixture["path"].write_bytes(authorization)
        original_lifecycle = self.lifecycle
        journal = Path(str(self.state) + ".events.jsonl")
        for parent in (self.state, journal, Path(str(journal) + ".records"), Path(str(self.state) + ".lock")):
            with self.subTest(output_parent=str(parent)):
                self.lifecycle = parent / "nested-lifecycle.json"
                changed = json.loads(authorization)
                changed["new_lifecycle_path"] = str(self.lifecycle)
                fixture["path"].write_text(json.dumps(changed))
                self.assert_parent_timeout_refusal(fixture)
        self.lifecycle = original_lifecycle
        fixture["path"].write_bytes(authorization)
        self.parent_timeout_start(fixture)

    def test_parent_timeout_refuses_operational_lock_inputs_and_output_ancestry(self):
        self.exercise_parent_timeout_operational_paths()

    def test_generated_parent_timeout_refuses_operational_lock_inputs_and_output_ancestry(self):
        self.exercise_parent_timeout_operational_paths(generated=True)

    def exercise_parent_timeout_large_history_restoration(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated, large_history=True)
        journal = Path(fixture["source"]["journal"]["path"])
        self.assertGreater(journal.stat().st_size, 128 * 1024)
        self.parent_timeout_start(fixture)
        child = self.snapshot()
        self.assertEqual(child["current_work"], STATE_MODULE.necessity_initial_work())
        self.assertEqual(child["prior_execution"]["cumulative_known"],
            {key: fixture["source"]["current_work"][key] for key in STATE_MODULE.NECESSITY_COUNTERS})
        restored = json.loads(self.cli("current-work", "--state", self.state).stdout)
        rows = restored["retained_unfinished_executions"]
        self.assertEqual([row["state_path"] for row in rows], [str(fixture["source_state"])])
        self.assertEqual(rows[0]["authority"], "retained_non_runnable")
        self.assertEqual(rows[0]["state"], "diagnosis_required")
        self.assertEqual(rows[0]["current_work"], fixture["source"]["current_work"])
        self.assertEqual(rows[0]["candidate"], fixture["authorization"]["source_candidate"])
        self.assertEqual(rows[0]["admitted_candidate"], fixture["authorization"]["current_candidate"])
        self.assertIsNone(restored["current_work"]["review"])
        self.assertIsNone(restored["current_work"]["authoritative"])
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_large_history_and_retained_restoration(self):
        self.exercise_parent_timeout_large_history_restoration()

    def test_generated_parent_timeout_large_history_and_retained_restoration(self):
        self.exercise_parent_timeout_large_history_restoration(generated=True)

    def exercise_parent_timeout_retained_findings(self, *, generated=False, severity="High"):
        fixture = self.parent_timeout_fixture(generated=generated, source_findings=[severity])
        self.assert_parent_timeout_refusal(fixture)
        restored = json.loads(self.cli("current-work", "--state", fixture["source_state"]).stdout)
        self.assertEqual(restored["current_work"]["review"]["evidence"]["finding_severities"], [severity])
        self.assertEqual(restored["current_work"]["failure"], fixture["source"]["current_work"]["failure"])
        self.assertEqual(restored["current_work"]["diagnosis"], fixture["source"]["current_work"]["diagnosis"])
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_refuses_retained_high_findings(self):
        self.exercise_parent_timeout_retained_findings()

    def test_generated_parent_timeout_refuses_retained_medium_findings(self):
        self.exercise_parent_timeout_retained_findings(generated=True, severity="Medium")

    def exercise_parent_timeout_explicit_published_context(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        old_candidate = Path(fixture["authorization"]["source_candidate"]["path"])
        old_candidate_before = old_candidate.read_bytes()
        product = self.repo / "allowed.txt"
        unaccepted = product.read_bytes()
        baseline = subprocess.check_output(["git", "show", self.source + ":allowed.txt"], cwd=self.repo)
        prefix = b"Separately authorized offline published context\n"
        product.write_bytes(prefix + baseline)
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish only separately authorized synthetic context, never the stopped candidate"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        product.write_bytes(prefix + unaccepted)
        changed = dict(fixture["authorization"], new_source_head=self.source)
        fixture["path"].write_text(json.dumps(changed))
        self.assert_parent_timeout_refusal(fixture)
        current = self.base / "explicit-published-context-candidate.patch"
        current.write_bytes(subprocess.check_output(["git", "diff", "--binary", "--full-index", self.source,
                                                     "--", "allowed.txt"], cwd=self.repo))
        current.chmod(0o600)
        self.assertNotEqual(current.read_bytes(), old_candidate_before)
        changed.update(current_candidate={"path": str(current), "digest": digest(current.read_bytes())},
            candidate_provenance="Separately authorized synthetic context adds a published prefix; the explicitly retained current patch targets that new baseline. No stopped candidate was accepted or changed.")
        fixture["path"].write_text(json.dumps(changed))
        self.parent_timeout_start(fixture)
        self.assertEqual(old_candidate.read_bytes(), old_candidate_before)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_binds_explicit_published_context_without_reusing_old_credit(self):
        self.exercise_parent_timeout_explicit_published_context()

    def test_generated_parent_timeout_binds_explicit_published_context_without_reusing_old_credit(self):
        self.exercise_parent_timeout_explicit_published_context(generated=True)








if __name__ == "__main__":
    unittest.main()
