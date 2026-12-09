"""Local run-resource summary behavior tests."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from .support import (
    ROOT,
    build_model_observations,
    load_manifest_helper,
    write_model_evidence_hook_log,
    write_model_evidence_imported_log,
)


SUMMARY = ROOT / "template/.project-agent-workflow/scripts/summarize-agent-run.py"
ROOT_SUMMARY = ROOT / "scripts/summarize-agent-run.py"

RESOURCE_METRICS = (
    "provider_input_tokens",
    "provider_cached_input_tokens",
    "provider_output_tokens",
    "provider_reasoning_tokens",
    "model_response_count",
    "compaction_count",
    "helper_turn_count",
    "tool_call_count",
)


def digest_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def not_observed_metrics() -> dict[str, dict[str, object]]:
    return {
        metric: {"status": "not_observed", "value": None, "provenance": "not_observed"}
        for metric in RESOURCE_METRICS
    }


def run_manifest(
    run_id: str = "run-a",
    *,
    metrics: dict[str, dict[str, object]] | None = None,
    evidence: dict[str, str | None] | None = None,
    session_digest: str | None = "sha256:" + "a" * 64,
    billed_cost: object = None,
) -> dict[str, object]:
    observations: dict[str, object] = {
        "schema_version": 1,
        "root_session_identity": (
            {"status": "observed", "digest": session_digest}
            if session_digest
            else {"status": "not_observed", "digest": None}
        ),
        "evidence_digests": evidence
        or {"external_transcript": None, "codex_hooks": "sha256:" + "b" * 64},
        "metrics": metrics or not_observed_metrics(),
    }
    if billed_cost is not None:
        observations["billed_cost"] = billed_cost
    return {"run_id": run_id, "resource_observations": observations}


def candidate_manifest(
    *,
    run_id: str = "orch-1",
    attempt: str = "attempt-1",
    patch_digest: str = "c" * 64,
    runner_duration: float = 12.5,
    attempt_durations: list[float] | None = None,
) -> dict[str, object]:
    return {
        "schema_version": 2,
        "orchestration_run_id": run_id,
        "plan_execution_attempt_id": attempt,
        "patch_digest": patch_digest,
        "plan_path": "docs/plan/active/277-example.md",
        "telemetry": {
            "schema_version": 1,
            "attempt_durations_seconds": [4.0, 6.0] if attempt_durations is None else attempt_durations,
            "runner_duration_seconds": runner_duration,
            "model_starts": 1,
            "availability_failures": 0,
            "skipped_known_unavailable_starts": 0,
            "candidate_generations": 1,
            "full_validation_count": 0,
            "authoritative_validation_count": 0,
            "focused_validation_count": 0,
            "parent_review_rejections": 0,
            "correction_round": 0,
            "implementation_risk": "ordinary",
            "implementation_ambiguity": "low",
        },
    }


def execution_state(
    *,
    run_id: str = "exec-1",
    state: str = "descope_pending",
    elapsed: list[float] | None = None,
) -> dict[str, object]:
    events: list[dict[str, object]] = [
        {"event_type": "candidate_generation", "sequence": 1},
    ]
    for index, value in enumerate(elapsed or [30.0], start=2):
        events.append(
            {"event_type": "elapsed_checkpoint", "sequence": index, "elapsed_seconds": value}
        )
    return {
        "schema_version": 6,
        "run_id": run_id,
        "plan_path": "docs/plan/active/277-example.md",
        "state": state,
        "genesis_digest": "d" * 64,
        "events": events,
        "candidate_generations": 1,
        "correction_rounds": 0,
        "parent_direct_remediation_rounds": 1,
        "focused_validation_events": 1,
        "authoritative_validation_events": 0,
        "repair_reason_codes": [],
        "replan_reason_codes": [],
        "descope_reason_codes": [],
        "descope_pending_reason_codes": ["parent_remediation_budget_exhausted"],
        "review_reason_codes": [],
    }


def execution_projection(manifest_digest: str | None = None) -> dict:
    """Inert declared metadata, never a verified controller receipt."""
    payload = execution_state(state="replan_required")
    payload.update(schema_version=8, events=[], genesis_digest="sha256:" + "d" * 64)
    payload["journal"] = {"event_count": 6, "path": "PRIVATE_JOURNAL_PATH"}
    counters = {
        "review_requests": 1, "formal_reviews": 1, "corrections_started": 1,
        "corrections_completed": 0, "diagnosis_attempts": 0, "reconstructions": 0,
    }
    slots = (
        "route", "preflight", "review", "assessment", "open_review", "open_correction",
        "failure", "diagnosis", "focused", "authoritative", "hold", "accepted",
        "classification", "interrupted_correction",
    )
    work = {slot: None for slot in slots}
    def reference(sequence: int, target: str = "sha256:" + "a" * 64) -> dict:
        return {
            "sequence": sequence, "event_digest": digest_bytes(str(sequence).encode()),
            "target_digest": target, "evidence": {"cause": "PRIVATE_EVIDENCE_BODY"},
        }
    for sequence, slot in enumerate(("route", "preflight", "review", "assessment"), 1):
        work[slot] = reference(sequence, "" if slot == "route" else "sha256:" + "a" * 64)
    work["review"]["evidence"].update(
        finding_severities=["Medium"], manifest_digest=manifest_digest,
        manifest_reference={"path": "PRIVATE_MANIFEST_PATH"},
    )
    work["interrupted_correction"] = {
        "start": reference(5), "disposition": reference(6, "sha256:" + "b" * 64),
    }
    payload["current_work"] = {**work, **counters}
    return payload


def command_output_projection() -> tuple[dict, bytes]:
    """Inert capture declarations and opaque bytes, never genuine execution proof."""
    payload, raw = execution_projection(), b"\xffPRIVATE_COMMAND_CAPTURE\x00"
    payload["journal"]["event_count"] = 8
    for sequence, slot, commands in (
        (7, "focused", [
            {"command": "PRIVATE_COMMAND", "output_digest": digest_bytes(raw), "exit_status": 0},
            {"command": "PRIVATE_COMMAND", "output_digest": None, "exit_status": -15},
            {"command": "PRIVATE_COMMAND", "output_digest": digest_bytes(b""), "exit_status": None},
        ]),
        (8, "authoritative", [
            {"command": "PRIVATE_COMMAND", "output_digest": digest_bytes(raw), "exit_status": 143},
        ]),
    ):
        payload["current_work"][slot] = {
            "sequence": sequence, "event_digest": digest_bytes(str(sequence).encode()),
            "target_digest": "sha256:" + "a" * 64,
            "evidence": {"commands": commands, "path": "PRIVATE_CAPTURE_REFERENCE"},
        }
    payload["current_work"]["failure"] = copy.deepcopy(payload["current_work"]["authoritative"])
    return payload, raw


def diagnosis_projection() -> tuple[dict, dict]:
    """Declared references deliberately grant no diagnosis or workflow authority."""
    payload = execution_projection()
    declared = {
        "failure_digest": digest_bytes(b"declared-failure"),
        "review_receipt_digest": digest_bytes(b"declared-review"),
        "result": "confirmed",
        "invariant_digest": digest_bytes(b"declared-invariant"),
        "reproduction_digest": digest_bytes(b"declared-reproduction"),
    }
    payload["journal"]["event_count"] = 7
    payload["current_work"]["diagnosis"] = {
        "sequence": 7, "event_digest": digest_bytes(b"diagnosis"),
        "target_digest": "sha256:" + "a" * 64,
        "evidence": {**declared, "path": "PRIVATE_DIAGNOSIS_REFERENCE",
                     "cause": "PRIVATE_DIAGNOSIS_BODY"},
    }
    return payload, declared


def accepted_source_projection(commit: str = "a" * 40) -> dict:
    """Selected acceptance declarations are not authenticated workflow authority."""
    payload = execution_projection()
    payload["accepted_source_head"] = commit
    payload["journal"]["event_count"] = 7
    payload["current_work"]["accepted"] = {
        "sequence": 7, "event_digest": digest_bytes(("accepted:" + commit).encode()),
        "target_digest": "sha256:" + "b" * 64,
        "evidence": {"accepted_source_head": commit, "path": "PRIVATE_ACCEPTED_PATH",
                     "body": "PRIVATE_ACCEPTED_BODY"},
    }
    return payload


def execution_journal(
    count: int = 6, *, tick_base: int = 0, elapsed_base: float = 0.0,
) -> tuple[dict, list[bytes]]:
    """Inert source metadata with independent canonical content hashes."""
    snapshot = execution_projection()
    snapshot["journal"]["event_count"] = count
    genesis = copy.deepcopy(snapshot)
    genesis["journal"]["event_count"] = 0
    genesis["current_work"] = {
        key: 0 if isinstance(value, int) else None
        for key, value in genesis["current_work"].items()
    }
    def encoded(value):
        return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()
    rows = [encoded({"record_type": "prospective_execution_journal", "genesis": genesis})]
    previous = snapshot["genesis_digest"]
    kinds = ("review_route_checked", "adversarial_preflight", "parent_review",
             "continuation_assessed", "correction_started", "scope_drift")
    for sequence in range(1, count + 1):
        event = {
            "schema_version": 8, "sequence": sequence, "event_id": f"operation:{sequence}",
            "event_type": kinds[(sequence - 1) % len(kinds)],
            "target_digest": "" if sequence == 1 else "sha256:" + ("b" if sequence == 6 else "a") * 64,
            "evidence": {"cause": "PRIVATE_EVIDENCE_BODY", "command": "PRIVATE_COMMAND_BODY",
                         "path": "PRIVATE_REFERENCE_PATH", "unicode": "既存記録"},
            "elapsed_seconds": elapsed_base + sequence / 2, "monotonic_ns": tick_base + sequence * 1000,
            "previous_event_digest": previous,
        }
        event["event_digest"] = digest_bytes(encoded(event)[:-1])
        previous = event["event_digest"]
        rows.append(encoded(event))
        if sequence <= 6:
            slot = ("route", "preflight", "review", "assessment")[sequence - 1] if sequence <= 4 else None
            reference = (snapshot["current_work"][slot] if slot else
                         snapshot["current_work"]["interrupted_correction"][
                             "start" if sequence == 5 else "disposition"])
            reference["event_digest"] = event["event_digest"]
    return snapshot, rows


def declared_review_request_journal(
    count: int = 30, *, genesis_digest: str | None = None,
    evidence_overrides: dict[int, dict] | None = None,
) -> list[bytes]:
    """Inert hash-consistent declarations, including mutually inconsistent metadata."""
    _, rows = execution_journal(count)
    header = json.loads(rows[0])
    if genesis_digest is not None:
        header["genesis"]["genesis_digest"] = genesis_digest
    def encoded(value):
        return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()
    rows[0] = encoded(header)
    previous = header["genesis"]["genesis_digest"]
    for sequence in range(1, count + 1):
        event = json.loads(rows[sequence])
        event.pop("event_digest")
        event.update(event_type="elapsed_checkpoint", target_digest="sha256:" + "a" * 64,
                     previous_event_digest=previous)
        evidence = event["evidence"]
        if sequence in {1, 2, 3, 12, 14} or sequence > 30:
            event["event_type"] = "review_started"
            evidence["review_round"] = 2
        elif sequence in {5, 6, 8, 9, 11, 15, 16}:
            event["event_type"] = "review_failed"
            reservation = {5: 2, 6: 1, 8: 4, 15: 14}.get(sequence)
            evidence["reservation_digest"] = (
                json.loads(rows[reservation])["event_digest"] if reservation is not None else
                header["genesis"]["genesis_digest"] if sequence == 9 else
                digest_bytes(b"unobserved request") if sequence == 11 else None
            )
            evidence["reason"] = {5: "failed", 6: "refused", 15: "capacity", 16: "unknown"}.get(sequence)
        elif sequence in {7, 10, 13, 17, 18, 19, 30}:
            event["event_type"] = "parent_review"
            reservation = {7: 1, 13: 12, 30: 2}.get(sequence)
            if reservation is not None:
                evidence["receipt"] = {
                    "review_reservation_digest": json.loads(rows[reservation])["event_digest"],
                    "body": "PRIVATE_RECEIPT_BODY", "path": "PRIVATE_RECEIPT_PATH",
                }
            elif sequence == 17:
                evidence["receipt"] = None
            elif sequence == 18:
                evidence["receipt"] = {"review_reservation_digest": None}
            elif sequence == 19:
                evidence["receipt"] = {}
        if sequence in {12, 13, 15}:
            event["target_digest"] = ""
        elif sequence == 7:
            event["target_digest"] = "sha256:" + "b" * 64
        evidence.update((evidence_overrides or {}).get(sequence, {}))
        event["event_digest"] = digest_bytes(encoded(event)[:-1])
        previous = event["event_digest"]
        rows[sequence] = encoded(event)
    return rows


def declared_reconstruction_journals() -> tuple[list[bytes], dict]:
    """An older source prefix and a child declaration, never transition authority."""
    _, rows = execution_journal(30)
    child = json.loads(rows[0])
    source = child["genesis"]["genesis_digest"]
    chain = json.loads(rows[2])["event_digest"]
    child["genesis"]["genesis_digest"] = "sha256:" + "e" * 64
    child["genesis"]["prior_execution"] = {
        "genesis_digest": source, "event_chain_digest": chain,
        "state_path": "PRIVATE_REFERENCE_PATH", "findings": ["PRIVATE_FINDING_BODY"],
        "transition": {
            "kind": "reconstruction", "source_genesis_digest": source,
            "source_event_chain_digest": chain, "contract": "PRIVATE_CONTRACT_PATH",
        },
    }
    return rows, child


def declared_prior_execution_journals() -> tuple[list[bytes], dict]:
    """Declared accepted/null metadata, not authenticated predecessor authority."""
    rows, child = declared_reconstruction_journals()
    child["genesis"]["prior_execution"].update(state="accepted", transition=None)
    return rows, child


def declared_parent_timeout_journals() -> tuple[list[bytes], dict]:
    """Declared stopped-source metadata, never authorization to resume it."""
    rows, child = declared_prior_execution_journals()
    child["genesis"]["prior_execution"].update(
        state="diagnosis_required",
        transition={"kind": "parent_validation_timeout",
                    "authorization": "PRIVATE_AUTHORIZATION_PATH"},
    )
    return rows, child


def declared_checked_repair_journals(
    *, source_overrides: dict[int, dict] | None = None,
    repair_overrides: dict[int, dict] | None = None,
) -> tuple[list[bytes], list[bytes], dict]:
    """Three inert declarations with independent source and repair patch identities."""
    def encoded(value):
        return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()

    def rebuilt(count, genesis, changes):
        _, rows = execution_journal(count)
        header = json.loads(rows[0])
        if genesis is not None:
            header["genesis"]["genesis_digest"] = genesis
        header["genesis"]["prior_execution"] = None
        rows[0] = encoded(header)
        previous = header["genesis"]["genesis_digest"]
        for sequence in range(1, count + 1):
            event = json.loads(rows[sequence])
            event.pop("event_digest")
            event.update(changes.get(sequence, {}))
            event["previous_event_digest"] = previous
            event["event_digest"] = digest_bytes(encoded(event)[:-1])
            previous = event["event_digest"]
            rows[sequence] = encoded(event)
        return rows

    source_changes = {
        2: {"event_type": "focused_validation"}, 3: {"event_type": "failure_diagnosis"},
        4: {"event_type": "repair_classification"},
    }
    for sequence, changes in (source_overrides or {}).items():
        source_changes.setdefault(sequence, {}).update(changes)
    source = rebuilt(30, None, source_changes)
    repair_changes = {
        6: {"event_type": "implementation_accepted", "target_digest": digest_bytes(b"repair patch"),
            "evidence": {"accepted_source_head": "1" * 40, "body": "PRIVATE_REPAIR_BODY",
                         "receipt_path": "../PRIVATE_REPAIR_RECEIPT_PATH"}},
    }
    for sequence, changes in (repair_overrides or {}).items():
        repair_changes.setdefault(sequence, {}).update(changes)
    repair_genesis = digest_bytes(b"independent repair genesis")
    repair = rebuilt(6, repair_genesis, repair_changes)
    child = json.loads(source[0])
    child["genesis"]["genesis_digest"] = digest_bytes(b"checked repair successor genesis")
    child["genesis"]["prior_execution"] = {
        "state": "accepted", "genesis_digest": repair_genesis,
        "event_chain_digest": json.loads(repair[6])["event_digest"],
        "state_path": "../PRIVATE_REPAIR_STATE_PATH",
        "transition": {
            "kind": "checked_repair_resume",
            "source_genesis_digest": json.loads(source[0])["genesis"]["genesis_digest"],
            "failure_digest": json.loads(source[2])["event_digest"],
            "diagnosis_digest": json.loads(source[3])["event_digest"],
            "classification_digest": json.loads(source[4])["event_digest"],
            "repair_genesis_digest": repair_genesis, "repair_accepted_commit": "1" * 40,
            "checked_repair": "../PRIVATE_CHECKED_REPAIR_PATH",
            "contract": {"path": "../PRIVATE_CONTRACT_PATH", "body": "PRIVATE_CONTRACT_BODY"},
        },
    }
    return source, repair, child


def model_evidence_manifest(
    root: Path,
    run_id: str = "run-a",
    *,
    transcript: str | None = "imported.jsonl",
    hook_log: str | None = "hooks.jsonl",
) -> dict[str, object]:
    """Build a run manifest whose model observations come from the producer."""

    if transcript is not None:
        write_model_evidence_imported_log(root / transcript)
    if hook_log is not None:
        write_model_evidence_hook_log(root / hook_log)
    observations = build_model_observations(root, transcript=transcript, hook_log=hook_log)
    manifest = run_manifest(run_id)
    manifest["model_observations"] = observations
    # A real manifest names the sources it was derived from, and verification
    # depends on that declaration rather than on the summary.
    manifest["transcript_log"] = transcript
    manifest["hook_event_log"] = hook_log
    return manifest


def write_json(path: Path, value: object) -> Path:
    path.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")
    return path


def run_summary(*args: str, command: Path = SUMMARY) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(command), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def omp_records(session: str = "session-a") -> list[dict]:
    def response(identifier: str, start: int, finish: int, ttft: int) -> dict:
        return {"type": "message", "id": identifier, "timestamp": finish,
                "message": {"role": "assistant", "timestamp": start, "completedAt": finish,
                            "duration": finish - start, "ttft": ttft, "stopReason": "stop",
                            "content": [{"text": "PRIVATE_BODY_SENTINEL"}],
                            "credentialId": "PRIVATE_CREDENTIAL_SENTINEL"}}
    return [
        {"type": "session", "version": 3, "id": session, "timestamp": 0},
        response("response-a", 0, 10_000, 1000),
        response("response-b", 5000, 15_000, 2000),
        {"type": "custom", "id": "request-a", "timestamp": 8000,
         "customType": "tool_execution_start",
         "data": {"toolCallId": "call-a", "startedAt": 8000, "toolName": "read",
                  "args": {"path": "PRIVATE_ARGUMENT_SENTINEL"}}},
        {"type": "message", "id": "reply-a", "timestamp": 12_000,
         "message": {"role": "toolResult", "toolCallId": "call-a", "isError": False,
                     "content": "PRIVATE_TOOL_BODY_SENTINEL"}},
    ]


def write_omp(path: Path, records: list[dict]) -> Path:
    path.write_text("".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")
    return path


class ResourceSummaryTest(unittest.TestCase):
    def test_preserves_units_provenance_and_missingness(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            metrics = not_observed_metrics()
            metrics["provider_input_tokens"] = {
                "status": "observed",
                "value": 1200,
                "provenance": "provider",
            }
            metrics["tool_call_count"] = {
                "status": "observed",
                "value": 0,
                "provenance": "deterministic_proxy",
            }
            manifest = write_json(root / "manifest.json", run_manifest(metrics=metrics))
            result = run_summary(str(manifest), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)

            tokens = report["metrics"]["provider_input_tokens"]
            self.assertEqual(tokens["unit"], "tokens")
            self.assertEqual(tokens["totals_by_provenance"], {"provider": {"total": 1200, "records": 1}})

            # An observed zero is a measurement; a missing value never becomes one.
            calls = report["metrics"]["tool_call_count"]
            self.assertEqual(calls["unit"], "count")
            self.assertEqual(
                calls["totals_by_provenance"], {"deterministic_proxy": {"total": 0, "records": 1}}
            )
            self.assertEqual(calls["coverage"]["records_observed"], 1)

            missing = report["metrics"]["provider_output_tokens"]
            self.assertEqual(missing["totals_by_provenance"], {})
            self.assertEqual(missing["coverage"]["records_not_observed"], 1)

    def test_partial_hook_coverage_is_reported_beside_totals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            observed = not_observed_metrics()
            observed["compaction_count"] = {
                "status": "observed",
                "value": 3,
                "provenance": "deterministic_proxy",
            }
            first = write_json(root / "a.json", run_manifest("run-a", metrics=observed))
            second = write_json(root / "b.json", run_manifest("run-b"))
            result = run_summary(str(first), str(second), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            coverage = json.loads(result.stdout)["metrics"]["compaction_count"]["coverage"]
            self.assertEqual(coverage, {"records_total": 2, "records_observed": 1, "records_not_observed": 1})

    def test_duplicate_record_is_counted_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = run_manifest("run-a")
            first = write_json(root / "a.json", payload)
            second = write_json(root / "copy.json", payload)
            result = run_summary(str(first), str(second), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["record_counts"]["run_manifest"], 1)
            statuses = [entry["status"] for entry in report["inputs"]]
            self.assertEqual(statuses, ["included", "duplicate_ignored"])

    def test_same_identity_with_different_bytes_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            changed = not_observed_metrics()
            changed["helper_turn_count"] = {
                "status": "observed",
                "value": 2,
                "provenance": "deterministic_proxy",
            }
            first = write_json(root / "a.json", run_manifest("run-a"))
            second = write_json(root / "b.json", run_manifest("run-a", metrics=changed))
            result = run_summary(str(first), str(second))
            self.assertEqual(result.returncode, 1)
            self.assertIn("conflicting records", result.stderr)

    def test_proxy_count_cannot_claim_provider_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            metrics = not_observed_metrics()
            metrics["tool_call_count"] = {
                "status": "observed",
                "value": 9,
                "provenance": "provider",
            }
            manifest = write_json(root / "manifest.json", run_manifest(metrics=metrics))
            result = run_summary(str(manifest))
            self.assertEqual(result.returncode, 1)
            self.assertIn("incompatible provenance", result.stderr)

    def test_unsupported_schema_and_corrupt_input_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stale = run_manifest()
            stale["resource_observations"]["schema_version"] = 99  # type: ignore[index]
            unsupported = write_json(root / "stale.json", stale)
            self.assertEqual(run_summary(str(unsupported)).returncode, 1)

            corrupt = root / "corrupt.json"
            corrupt.write_text("{not json", encoding="utf-8")
            corrupt_result = run_summary(str(corrupt))
            self.assertEqual(corrupt_result.returncode, 1)
            self.assertIn("not valid UTF-8 JSON", corrupt_result.stderr)

            unknown = write_json(root / "unknown.json", {"hello": "world"})
            self.assertEqual(run_summary(str(unknown)).returncode, 1)

    def test_malformed_digest_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(
                root / "manifest.json",
                run_manifest(evidence={"external_transcript": None, "codex_hooks": "sha256:zz"}),
            )
            result = run_summary(str(manifest))
            self.assertEqual(result.returncode, 1)
            self.assertIn("well-formed sha256 digest", result.stderr)

    def test_evidence_verification_states(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence_file = root / "events.jsonl"
            evidence_file.write_text('{"event":"PreToolUse"}\n', encoding="utf-8")
            manifest = write_json(
                root / "manifest.json",
                run_manifest(
                    evidence={
                        "external_transcript": None,
                        "codex_hooks": digest_bytes(evidence_file.read_bytes()),
                    }
                ),
            )
            report = json.loads(
                run_summary(
                    str(manifest), "--evidence", str(evidence_file), "--format", "json"
                ).stdout
            )
            states = {entry["source"]: entry["verification"] for entry in report["evidence"]}
            self.assertEqual(states, {"codex_hooks": "verified", "external_transcript": "not_observed"})

            declared_only = json.loads(run_summary(str(manifest), "--format", "json").stdout)
            self.assertEqual(declared_only["evidence"][1]["verification"], "declared_only")

    def test_changed_evidence_bytes_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence_file = root / "events.jsonl"
            evidence_file.write_text('{"event":"PreToolUse"}\n', encoding="utf-8")
            manifest = write_json(
                root / "manifest.json",
                run_manifest(
                    evidence={
                        "external_transcript": None,
                        "codex_hooks": digest_bytes(evidence_file.read_bytes()),
                    }
                ),
            )
            evidence_file.write_text('{"event":"PreToolUse"}\n{"event":"Stop"}\n', encoding="utf-8")
            result = run_summary(str(manifest), "--evidence", str(evidence_file))
            self.assertEqual(result.returncode, 1)
            self.assertIn("matches no declared evidence digest", result.stderr)

    def test_unreadable_evidence_is_an_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", run_manifest())
            result = run_summary(str(manifest), "--evidence", str(root / "absent.jsonl"))
            self.assertEqual(result.returncode, 1)
            self.assertIn("evidence file is not a readable regular file", result.stderr)

    def test_symlinked_and_nonregular_inputs_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", run_manifest())
            link = root / "link.json"
            os.symlink(manifest, link)
            link_result = run_summary(str(link))
            self.assertEqual(link_result.returncode, 1)
            self.assertIn("not a readable regular file", link_result.stderr)

            directory_result = run_summary(str(root))
            self.assertEqual(directory_result.returncode, 1)

            # A blocking FIFO must be classified before any wait, not opened.
            fifo = root / "fifo.json"
            os.mkfifo(fifo)
            fifo_result = subprocess.run(
                [sys.executable, str(SUMMARY), str(fifo)],
                capture_output=True,
                text=True,
                check=False,
                timeout=20,
            )
            self.assertEqual(fifo_result.returncode, 1)
            self.assertIn("must be a regular file", fifo_result.stderr)

    def test_oversized_input_is_rejected_before_reading(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            huge = root / "huge.json"
            with huge.open("wb") as handle:
                handle.truncate(8 * 1024 * 1024 + 1)
            result = run_summary(str(huge))
            self.assertEqual(result.returncode, 1)
            self.assertIn("byte input bound", result.stderr)

    def test_input_file_count_is_bounded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = [
                str(write_json(root / f"m{index}.json", run_manifest(f"run-{index}")))
                for index in range(33)
            ]
            result = run_summary(*paths)
            self.assertEqual(result.returncode, 1)
            self.assertIn("at most 32 explicit input files", result.stderr)

    def test_duration_boundaries_stay_separate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            candidate = write_json(root / "candidate.json", candidate_manifest())
            state = write_json(root / "state.json", execution_state(elapsed=[30.0, 15.0]))
            report = json.loads(
                run_summary(str(candidate), str(state), "--format", "json").stdout
            )
            durations = report["durations"]
            self.assertEqual(durations["candidate_runner_duration"]["total"], 12.5)
            self.assertEqual(durations["candidate_attempt_duration"]["total"], 10.0)
            self.assertEqual(durations["execution_elapsed_checkpoint"]["total"], 45.0)
            for group in durations.values():
                self.assertEqual(group["unit"], "seconds")

    def test_candidate_manifest_schema_version_3_is_summarized(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = candidate_manifest()
            payload["schema_version"] = 3
            candidate = write_json(root / "candidate.json", payload)
            for command in (ROOT_SUMMARY, SUMMARY):
                result = run_summary(str(candidate), "--format", "json", command=command)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["durations"]["candidate_runner_duration"]["total"], 12.5)
            payload["schema_version"] = 4
            unsupported = write_json(root / "candidate-v4.json", payload)
            result = run_summary(str(unsupported), "--format", "json")
            self.assertEqual(result.returncode, 1)
            self.assertIn("candidate manifest has an unsupported schema version: 4", result.stderr)

    def test_execution_stop_reasons_are_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = write_json(root / "state.json", execution_state())
            report = json.loads(run_summary(str(state), "--format", "json").stdout)
            run = report["execution_runs"][0]
            self.assertEqual(run["state"], "descope_pending")
            self.assertEqual(
                run["reason_codes"]["descope_pending_reason_codes"],
                ["parent_remediation_budget_exhausted"],
            )
            self.assertEqual(run["counters"]["parent_direct_remediation_rounds"], 1)

    def test_projection_preserves_retained_targets_nulls_and_byte_correspondence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", run_manifest())
            original_digest = digest_bytes(manifest.read_bytes())
            state = write_json(root / "state.json", execution_projection(original_digest))
            original = state.read_bytes()
            for command in (ROOT_SUMMARY, SUMMARY):
                for fmt in ("json", "text"):
                    result = run_summary(str(state), str(manifest), "--format", fmt, command=command)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    for private in ("PRIVATE_EVIDENCE_BODY", "PRIVATE_JOURNAL_PATH", "PRIVATE_MANIFEST_PATH"):
                        self.assertNotIn(private, result.stdout)
                    if fmt == "text":
                        self.assertIn("declared_only", result.stdout)
                        self.assertIn("/current_work/interrupted_correction/disposition", result.stdout)
                        self.assertIn("matching_bytes", result.stdout)
                        self.assertIn("journal_verified=not_observed", result.stdout)
                        continue
                    run = json.loads(result.stdout)["execution_runs"][0]
                    self.assertEqual(run["source_digest"], digest_bytes(original))
                    self.assertEqual(run["event_count"], 6)
                    view = run["projection"]
                    self.assertEqual(view["verification"], "declared_only")
                    self.assertEqual(view["history"], "not_loaded")
                    self.assertEqual(view["genesis_digest"], "sha256:" + "d" * 64)
                    self.assertEqual(view["run_counts"]["corrections_completed"], 0)
                    self.assertIn("/current_work/hold", view["null_slots"])
                    references = view["retained_references"]
                    self.assertEqual([r["sequence"] for r in references], [1, 2, 3, 4, 5, 6])
                    by_pointer = {r["pointer"]: r for r in references}
                    self.assertEqual(by_pointer["/current_work/route"]["target_digest"], "")
                    self.assertEqual(by_pointer["/current_work/review"]["finding_severities"], ["Medium"])
                    self.assertEqual(by_pointer["/current_work/review"]["manifest_input_match"], "matching_bytes")
                    self.assertEqual(by_pointer["/current_work/interrupted_correction/start"]["target_digest"], "sha256:" + "a" * 64)
                    self.assertEqual(by_pointer["/current_work/interrupted_correction/disposition"]["target_digest"], "sha256:" + "b" * 64)
            # Same identity and path are not the same source bytes.
            manifest.write_text(json.dumps(run_manifest(), indent=2))
            changed = run_summary(str(state), str(manifest), "--format", "json")
            self.assertEqual(changed.returncode, 0, changed.stderr)
            references = json.loads(changed.stdout)["execution_runs"][0]["projection"]["retained_references"]
            review = next(r for r in references if r["pointer"] == "/current_work/review")
            self.assertEqual(review["manifest_input_match"], "no_matching_bytes")
            self.assertEqual(state.read_bytes(), original)

    def test_accepted_sources_bind_each_run_without_authenticating_acceptance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sources = []
            originals = []
            for index, commit in enumerate(("a" * 40, "b" * 40)):
                payload = accepted_source_projection(commit)
                payload["run_id"] = f"declared-{index}"
                source = write_json(root / f"state-{index}.json", payload)
                sources.append(source)
                originals.append(source.read_bytes())
            for command in (ROOT_SUMMARY, SUMMARY):
                for fmt in ("json", "text"):
                    result = run_summary(
                        *(str(source) for source in sources), "--accepted-source-references",
                        "--format", fmt, command=command,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                    if fmt == "text":
                        views = [json.loads(line.split("=", 1)[1])
                                 for line in result.stdout.splitlines()
                                 if line.strip().startswith("accepted_source_references=")]
                        self.assertEqual([view["snapshot"]["value"] for view in views],
                                         ["a" * 40, "b" * 40])
                        self.assertEqual([view["retained"]["value"] for view in views],
                                         ["a" * 40, "b" * 40])
                        continue
                    runs = json.loads(result.stdout)["execution_runs"]
                    for index, run in enumerate(runs):
                        commit = ("a" if index == 0 else "b") * 40
                        view = run["projection"]["accepted_source_references"]
                        self.assertEqual(run["source_digest"], digest_bytes(originals[index]))
                        self.assertEqual(run["state"], "replan_required")
                        self.assertEqual(view["snapshot"],
                                         {"pointer": "/accepted_source_head", "value": commit})
                        self.assertEqual(view["retained"], {
                            "pointer": "/current_work/accepted/evidence/accepted_source_head",
                            "value": commit, "sequence": 7,
                            "event_digest": digest_bytes(("accepted:" + commit).encode()),
                            "target_digest": "sha256:" + "b" * 64,
                        })
                        self.assertEqual(view["correspondence"], "matching_metadata")
                        self.assertEqual(run["projection"]["verification"], "declared_only")
                        self.assertEqual(run["projection"]["execution_authority"], "not_observed")
                        self.assertEqual(run["projection"]["causal_attribution"], "not_observed")
            self.assertEqual([source.read_bytes() for source in sources], originals)

    def test_accepted_source_unknowns_keep_known_values_and_absent_operations(self) -> None:
        missing = object()
        cases = [(value, "a" * 40, False) for value in (missing, None, "")]
        cases += [("a" * 40, value, False) for value in (missing, None)]
        cases += [(None, None, False), ("a" * 40, None, True), ("", None, True)]
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "state.json"
            for root_value, retained_value, absent in cases:
                payload = accepted_source_projection()
                if root_value is missing:
                    del payload["accepted_source_head"]
                else:
                    payload["accepted_source_head"] = root_value
                if absent:
                    payload["current_work"]["accepted"] = None
                elif retained_value is missing:
                    del payload["current_work"]["accepted"]["evidence"]["accepted_source_head"]
                else:
                    payload["current_work"]["accepted"]["evidence"]["accepted_source_head"] = retained_value
                write_json(source, payload)
                for command in (ROOT_SUMMARY, SUMMARY):
                    result = run_summary(str(source), "--accepted-source-references",
                                         "--format", "json", command=command)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    projection = json.loads(result.stdout)["execution_runs"][0]["projection"]
                    view = projection["accepted_source_references"]
                    self.assertEqual(view["snapshot"]["value"],
                                     None if root_value is missing else root_value)
                    self.assertEqual(view["correspondence"], "not_observed")
                    if absent:
                        self.assertIsNone(view["retained"])
                        self.assertIn("/current_work/accepted", projection["null_slots"])
                    else:
                        self.assertEqual(view["retained"]["value"],
                                         None if retained_value is missing else retained_value)
                        self.assertEqual(view["retained"]["sequence"], 7)

    def test_bad_accepted_commits_are_not_hidden_by_missing_other_declarations(self) -> None:
        invalid = (True, 42, [], {}, "A" * 40, "g" * 40, "a" * 39, "a" * 41,
                   "sha256:" + "a" * 64, "PRIVATE_INVALID_COMMIT\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "state.json"
            for role in ("root", "retained"):
                for value in invalid:
                    if role == "root" and value == "":
                        continue
                    with self.subTest(role=role, value=value):
                        payload = accepted_source_projection()
                        if role == "root":
                            payload["accepted_source_head"] = value
                            payload["current_work"]["accepted"] = None
                        else:
                            del payload["accepted_source_head"]
                            payload["current_work"]["accepted"]["evidence"]["accepted_source_head"] = value
                        write_json(source, payload)
                        for command in (ROOT_SUMMARY, SUMMARY):
                            ordinary = run_summary(str(source), command=command)
                            self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                            refused = run_summary(str(source), "--accepted-source-references",
                                                  command=command)
                            self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                            self.assertNotIn("PRIVATE_", refused.stderr)

    def test_conflicting_known_accepted_commits_refuse_before_stdout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            payload = accepted_source_projection()
            payload["current_work"]["accepted"]["evidence"]["accepted_source_head"] = "b" * 40
            source = write_json(Path(tmp) / "state.json", payload)
            for command in (ROOT_SUMMARY, SUMMARY):
                for fmt in ("json", "text"):
                    ordinary = run_summary(str(source), "--format", fmt, command=command)
                    self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                    refused = run_summary(str(source), "--accepted-source-references",
                                          "--format", fmt, command=command)
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                    self.assertNotIn("PRIVATE_", refused.stderr)

    def test_accepted_source_opt_in_refuses_duplicate_declarations_and_ancestors(self) -> None:
        payload = accepted_source_projection()
        encoded = json.dumps(payload)
        accepted = json.dumps(payload["current_work"]["accepted"])
        field = '"accepted_source_head": "' + "a" * 40 + '"'
        duplicates = (
            encoded[:-1] + ', ' + field + "}",
            encoded.replace(field, field + ", " + field, 1),
            encoded.replace('"accepted": ' + accepted,
                            '"accepted": null, "accepted": ' + accepted, 1),
            encoded[:-1] + ', "current_work": ' + json.dumps(payload["current_work"]) + "}",
        )
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "state.json"
            for raw in duplicates:
                source.write_text(raw)
                for command in (ROOT_SUMMARY, SUMMARY):
                    ordinary = run_summary(str(source), command=command)
                    self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                    refused = run_summary(str(source), "--accepted-source-references", command=command)
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))

    def test_accepted_sources_require_schema8_and_compose_with_existing_roles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for payload in (execution_state(), run_manifest()):
                source = write_json(root / "other.json", payload)
                for command in (ROOT_SUMMARY, SUMMARY):
                    refused = run_summary(str(source), "--accepted-source-references", command=command)
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            payload, raw = command_output_projection()
            accepted = accepted_source_projection()["current_work"]["accepted"]
            accepted["sequence"] = 9
            payload["accepted_source_head"] = "a" * 40
            payload["current_work"]["accepted"] = accepted
            diagnostic, declared = diagnosis_projection()
            diagnostic["current_work"]["diagnosis"]["sequence"] = 10
            payload["current_work"]["diagnosis"] = diagnostic["current_work"]["diagnosis"]
            payload["journal"]["event_count"] = 10
            receipt = root / "receipt"
            receipt.write_bytes(b"PRIVATE_OPAQUE_RECEIPT")
            payload["current_work"]["review"]["evidence"]["receipt_digest"] = digest_bytes(receipt.read_bytes())
            capture = root / "capture"
            capture.write_bytes(raw)
            source = write_json(root / "state.json", payload)
            journal = root / "selected.jsonl"
            journal.write_bytes(b"".join(declared_review_request_journal(
                genesis_digest=digest_bytes(b"separate selected journal"))))
            for command in (ROOT_SUMMARY, SUMMARY):
                result = run_summary(
                    str(source), "--accepted-source-references", "--diagnosis-references",
                    "--review-receipt", str(receipt), "--command-output", str(capture),
                    "--execution-journal", str(journal), "--review-request-links",
                    "--reconstruction-links", "--prior-execution-links",
                    "--parent-timeout-links", "--checked-repair-links",
                    "--format", "json", command=command,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                report = json.loads(result.stdout)
                projection = report["execution_runs"][0]["projection"]
                view = projection["accepted_source_references"]
                self.assertEqual(view["retained"]["sequence"], 9)
                self.assertEqual(view["snapshot"]["value"], "a" * 40)
                self.assertEqual(view["correspondence"], "matching_metadata")
                references = {row["pointer"]: row for row in projection["retained_references"]}
                self.assertEqual(references["/current_work/diagnosis"]["diagnosis_references"], declared)
                self.assertEqual(references["/current_work/review"]["receipt_input_match"], "matching_bytes")
                self.assertEqual(references["/current_work/focused"]["command_outputs"][0]["output_input_match"],
                                 "matching_bytes")
                self.assertEqual(projection["receipt_verified"], "not_observed")
                self.assertEqual(report["execution_journals"]["execution_authority"], "not_observed")

    def test_diagnosis_references_are_explicit_private_and_declared_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            payload, declared = diagnosis_projection()
            source = write_json(Path(tmp) / "state.json", payload)
            original = source.read_bytes()
            for command in (ROOT_SUMMARY, SUMMARY):
                ordinary = run_summary(str(source), "--format", "json", command=command)
                self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                default_view = json.loads(ordinary.stdout)["execution_runs"][0]["projection"]
                self.assertTrue(all("diagnosis_references" not in row
                                    for row in default_view["retained_references"]))
                for fmt in ("json", "text"):
                    result = run_summary(
                        str(source), "--diagnosis-references", "--format", fmt, command=command,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                    if fmt == "text":
                        line = next(line for line in result.stdout.splitlines()
                                    if line.strip().startswith("diagnosis_references="))
                        self.assertEqual(json.loads(line.split("=", 1)[1]), declared)
                        self.assertIn("execution_authority=not_observed", result.stdout)
                        continue
                    run = json.loads(result.stdout)["execution_runs"][0]
                    self.assertEqual(run["source_digest"], digest_bytes(original))
                    view = run["projection"]
                    self.assertEqual(view["verification"], "declared_only")
                    self.assertEqual(view["execution_authority"], "not_observed")
                    self.assertEqual(view["causal_attribution"], "not_observed")
                    diagnosis = next(row for row in view["retained_references"]
                                     if row["pointer"] == "/current_work/diagnosis")
                    self.assertEqual(diagnosis.pop("diagnosis_references"), declared)
                    self.assertEqual(view, default_view)
            self.assertEqual(source.read_bytes(), original)

    def test_diagnosis_reference_unknowns_do_not_invent_known_values_or_operations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "state.json"
            for evidence in ({}, dict.fromkeys(diagnosis_projection()[1]),
                             {"result": "disputed"}, {"result": "inconclusive"}):
                payload, declared = diagnosis_projection()
                payload["current_work"]["diagnosis"]["evidence"] = evidence
                write_json(source, payload)
                expected = {key: evidence.get(key) for key in declared}
                for command in (ROOT_SUMMARY, SUMMARY):
                    for fmt in ("json", "text"):
                        result = run_summary(
                            str(source), "--diagnosis-references", "--format", fmt, command=command,
                        )
                        self.assertEqual(result.returncode, 0, result.stderr)
                        if fmt == "text":
                            line = next(line for line in result.stdout.splitlines()
                                        if line.strip().startswith("diagnosis_references="))
                            actual = json.loads(line.split("=", 1)[1])
                        else:
                            view = json.loads(result.stdout)["execution_runs"][0]["projection"]
                            actual = next(row["diagnosis_references"] for row in view["retained_references"]
                                          if row["pointer"] == "/current_work/diagnosis")
                        self.assertEqual(actual, expected)
            payload["current_work"]["diagnosis"] = None
            write_json(source, payload)
            for command in (ROOT_SUMMARY, SUMMARY):
                result = run_summary(str(source), "--diagnosis-references", "--format", "json", command=command)
                self.assertEqual(result.returncode, 0, result.stderr)
                view = json.loads(result.stdout)["execution_runs"][0]["projection"]
                self.assertIn("/current_work/diagnosis", view["null_slots"])
                self.assertFalse(any("diagnosis_references" in row for row in view["retained_references"]))

    def test_malformed_diagnosis_declarations_refuse_only_when_requested(self) -> None:
        _, declared = diagnosis_projection()
        cases = [(key, True) for key in declared if key != "result"]
        cases += [("failure_digest", digest_bytes(b"failure") + "\n"),
                  ("result", "PRIVATE_INVALID_RESULT"), ("result", True), ("result", [])]
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "state.json"
            for key, value in cases:
                with self.subTest(field=key, value=value):
                    payload, _ = diagnosis_projection()
                    payload["current_work"]["diagnosis"]["evidence"][key] = value
                    write_json(source, payload)
                    for command in (ROOT_SUMMARY, SUMMARY):
                        ordinary = run_summary(str(source), "--format", "json", command=command)
                        self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                        refused = run_summary(
                            str(source), "--diagnosis-references", "--format", "json", command=command,
                        )
                        self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                        self.assertNotIn("PRIVATE_", refused.stderr)

    def test_diagnosis_opt_in_rejects_ambiguous_snapshot_ancestors(self) -> None:
        payload, _ = diagnosis_projection()
        encoded = json.dumps(payload)
        diagnosis = json.dumps(payload["current_work"]["diagnosis"])
        duplicates = (
            encoded.replace('"result": "confirmed"', '"result": "confirmed", "result": "disputed"', 1),
            encoded.replace('"diagnosis": ' + diagnosis,
                            '"diagnosis": null, "diagnosis": ' + diagnosis, 1),
            encoded[:-1] + ', "current_work": ' + json.dumps(payload["current_work"]) + "}",
        )
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "state.json"
            for raw in duplicates:
                source.write_text(raw)
                for command in (ROOT_SUMMARY, SUMMARY):
                    ordinary = run_summary(str(source), "--format", "json", command=command)
                    self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                    refused = run_summary(str(source), "--diagnosis-references", command=command)
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))

    def test_diagnosis_references_require_schema8_and_compose_with_existing_roles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for payload in (execution_state(), run_manifest()):
                source = write_json(root / "other.json", payload)
                for command in (ROOT_SUMMARY, SUMMARY):
                    refused = run_summary(str(source), "--diagnosis-references", command=command)
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            payload, raw = command_output_projection()
            diagnostic, declared = diagnosis_projection()
            diagnosis = diagnostic["current_work"]["diagnosis"]
            diagnosis["sequence"] = 9
            payload["journal"]["event_count"] = 9
            payload["current_work"]["diagnosis"] = diagnosis
            receipt = root / "receipt"
            receipt.write_bytes(b"PRIVATE_OPAQUE_RECEIPT")
            payload["current_work"]["review"]["evidence"]["receipt_digest"] = digest_bytes(receipt.read_bytes())
            capture = root / "capture"
            capture.write_bytes(raw)
            source = write_json(root / "state.json", payload)
            journal = root / "selected.jsonl"
            journal.write_bytes(b"".join(declared_review_request_journal(
                genesis_digest=digest_bytes(b"separate selected journal"))))
            for command in (ROOT_SUMMARY, SUMMARY):
                result = run_summary(
                    str(source), "--diagnosis-references", "--review-receipt", str(receipt),
                    "--command-output", str(capture), "--execution-journal", str(journal),
                    "--review-request-links", "--reconstruction-links", "--prior-execution-links",
                    "--parent-timeout-links", "--format", "json", command=command,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                view = json.loads(result.stdout)["execution_runs"][0]["projection"]
                references = {row["pointer"]: row for row in view["retained_references"]}
                self.assertEqual(references["/current_work/diagnosis"]["diagnosis_references"], declared)
                self.assertEqual(references["/current_work/review"]["receipt_input_match"], "matching_bytes")
                self.assertEqual(references["/current_work/focused"]["command_outputs"][0]["output_input_match"],
                                 "matching_bytes")
                self.assertEqual(view["receipt_verified"], "not_observed")
                self.assertEqual(view["execution_authority"], "not_observed")
                journals = json.loads(result.stdout)["execution_journals"]
                self.assertEqual(journals["review_request_links"]["links"][0]["request_correspondence"],
                                 "matching_metadata")
                self.assertEqual(journals["execution_authority"], "not_observed")

    def test_review_receipt_matches_only_explicit_raw_bytes_without_authority(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = b"\xffPRIVATE_RECEIPT_BODY\x00not a receipt schema"
            receipt, changed, alias = (root / name for name in
                                       ("PRIVATE_RECEIPT_FILE", "PRIVATE_CHANGED_FILE", "PRIVATE_COPY_FILE"))
            receipt.write_bytes(raw)
            changed.write_bytes(raw + b"\n")
            alias.write_bytes(raw)
            payload = execution_projection()
            payload["current_work"]["review"]["evidence"].update(
                receipt_digest=digest_bytes(raw),
                receipt_reference={"path": "PRIVATE_UNREAD_RECEIPT_PATH"},
            )
            state = write_json(root / "state.json", payload)
            original = state.read_bytes()
            arguments = [str(state)]
            for source in (receipt, changed, alias):
                arguments.extend(("--review-receipt", str(source)))
            for command in (ROOT_SUMMARY, SUMMARY):
                for fmt in ("json", "text"):
                    result = run_summary(*arguments, "--format", fmt, command=command)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                    if fmt == "text":
                        self.assertIn("receipt_input_match=matching_bytes", result.stdout)
                        self.assertIn("receipt_input_numbers=[1, 3]", result.stdout)
                        self.assertIn("receipt_verified=not_observed", result.stdout)
                        continue
                    report = json.loads(result.stdout)
                    view = report["execution_runs"][0]["projection"]
                    review = next(row for row in view["retained_references"]
                                  if row["pointer"] == "/current_work/review")
                    self.assertEqual((review["receipt_digest"], review["receipt_input_match"],
                                      review["receipt_input_numbers"]),
                                     (digest_bytes(raw), "matching_bytes", [1, 3]))
                    self.assertEqual(view["receipt_verified"], "not_observed")
                    self.assertEqual(view["execution_authority"], "not_observed")
                    self.assertEqual(view["run_counts"]["corrections_completed"], 0)
                    self.assertEqual([row["source_digest"] for row in report["review_receipt_inputs"]],
                                     [digest_bytes(raw), digest_bytes(raw + b"\n"), digest_bytes(raw)])
            receipt.write_bytes(raw + b"\n")
            result = run_summary(str(state), "--review-receipt", str(receipt), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            view = json.loads(result.stdout)["execution_runs"][0]["projection"]
            review = next(row for row in view["retained_references"]
                          if row["pointer"] == "/current_work/review")
            self.assertEqual((review["receipt_input_match"], review["receipt_input_numbers"]),
                             ("no_matching_bytes", []))
            self.assertEqual((state.read_bytes(), alias.read_bytes()), (original, raw))
            refused = run_summary(str(state), "--evidence", str(alias), "--format", "json")
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))

    def test_review_receipt_missing_and_malformed_declarations_remain_distinct(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            receipt = root / "PRIVATE_SOURCE"
            receipt.write_bytes(b"opaque bytes")
            for case, value, expected in (
                ("missing", None, "not_observed"),
                ("null", None, "not_observed"),
                ("different", digest_bytes(b"different"), "no_matching_bytes"),
                ("object", {"private": "PRIVATE_DECLARATION"}, None),
                ("boolean", True, None),
                ("empty", "", None),
            ):
                with self.subTest(case=case):
                    payload = execution_projection()
                    evidence = payload["current_work"]["review"]["evidence"]
                    if case != "missing":
                        evidence["receipt_digest"] = value
                    state = write_json(root / "state.json", payload)
                    default = run_summary(str(state), "--format", "json")
                    self.assertEqual(default.returncode, 0, default.stderr)
                    report = json.loads(default.stdout)
                    self.assertNotIn("review_receipt_inputs", report)
                    references = report["execution_runs"][0]["projection"]["retained_references"]
                    review = next(row for row in references if row["pointer"] == "/current_work/review")
                    self.assertEqual(review["finding_severities"], ["Medium"])
                    self.assertNotIn("receipt_digest", review)
                    result = run_summary(str(state), "--review-receipt", str(receipt), "--format", "json")
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                    if expected is None:
                        self.assertEqual((result.returncode, result.stdout), (1, ""))
                        continue
                    self.assertEqual(result.returncode, 0, result.stderr)
                    view = json.loads(result.stdout)["execution_runs"][0]["projection"]
                    review = next(row for row in view["retained_references"]
                                  if row["pointer"] == "/current_work/review")
                    self.assertEqual((review["receipt_input_match"], review["receipt_input_numbers"]),
                                     (expected, []))
                    self.assertEqual(view["receipt_verified"], "not_observed")
            payload = execution_projection()
            payload["current_work"]["review"] = None
            state = write_json(root / "state.json", payload)
            result = run_summary(str(state), "--review-receipt", str(receipt), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            view = json.loads(result.stdout)["execution_runs"][0]["projection"]
            self.assertIn("/current_work/review", view["null_slots"])
            self.assertEqual(view["receipt_verified"], "not_observed")
            legacy = write_json(root / "legacy.json", execution_state())
            refused = run_summary(str(legacy), "--review-receipt", str(receipt))
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))

    def test_review_receipt_acquisition_and_shared_input_byte_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = execution_projection()
            payload["current_work"]["review"]["evidence"]["receipt_digest"] = digest_bytes(b"")
            state = write_json(root / "state.json", payload)
            sources = [root / f"source-{index}" for index in range(32)]
            for source in sources:
                source.write_bytes(b"")
            arguments = [str(state), "--format", "json"]
            for source in sources[:31]:
                arguments.extend(("--review-receipt", str(source)))
            result = run_summary(*arguments)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            view = report["execution_runs"][0]["projection"]
            review = next(row for row in view["retained_references"]
                          if row["pointer"] == "/current_work/review")
            self.assertEqual((review["receipt_input_match"], review["receipt_input_numbers"]),
                             ("matching_bytes", list(range(1, 32))))
            self.assertEqual([row["source_bytes"] for row in report["review_receipt_inputs"]], [0] * 31)
            refused = run_summary(*arguments, "--review-receipt", str(sources[-1]))
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            link, ancestor, fifo = root / "leaf-link", root / "parent-link", root / "fifo"
            link.symlink_to(sources[0])
            ancestor.symlink_to(root, target_is_directory=True)
            os.mkfifo(fifo)
            for unsafe in (link, ancestor / sources[0].name, fifo, root):
                with self.subTest(unsafe=unsafe.name):
                    refused = subprocess.run(
                        [sys.executable, str(SUMMARY), str(state), "--review-receipt", str(unsafe)],
                        capture_output=True, text=True, check=False, timeout=20,
                    )
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            large = root / "large"
            with large.open("wb") as stream:
                stream.truncate(8 * 1024 * 1024)
            result = run_summary(str(state), "--review-receipt", str(large), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["review_receipt_inputs"][0]["source_bytes"], 8 * 1024 * 1024)
            view = report["execution_runs"][0]["projection"]
            review = next(row for row in view["retained_references"]
                          if row["pointer"] == "/current_work/review")
            self.assertEqual((review["receipt_input_match"], review["receipt_input_numbers"]),
                             ("no_matching_bytes", []))
            with large.open("wb") as stream:
                stream.truncate(8 * 1024 * 1024 + 1)
            refused = run_summary(str(state), "--review-receipt", str(large))
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))

    def test_review_receipt_refuses_ancestor_substitution_after_leaf_open(self) -> None:
        script = """
import os, runpy, sys
from pathlib import Path
from unittest.mock import patch
_, summary, state, source_name, target_name, retained_name = sys.argv
source, target, retained = map(Path, (source_name, target_name, retained_name))
original = os.open
swapped = []
def race(name, *args, **kwargs):
    descriptor = original(name, *args, **kwargs)
    if (os.fspath(name) == source.name and kwargs.get("dir_fd") is not None
            and not swapped):
        source.parent.rename(retained)
        source.parent.symlink_to(target, target_is_directory=True)
        swapped.append(True)
    return descriptor
sys.argv = [summary, state, "--review-receipt", str(source), "--format", "json"]
try:
    with patch.object(os, "open", side_effect=race):
        runpy.run_path(summary, run_name="__main__")
finally:
    assert swapped, "substitution was not exercised"
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            selected, attacker, retained = (root / name for name in ("selected", "attacker", "retained"))
            selected.mkdir()
            attacker.mkdir()
            source = selected / "receipt"
            original_bytes, substituted_bytes = b"PRIVATE_ORIGINAL_RECEIPT", b"PRIVATE_SUBSTITUTED_RECEIPT"
            source.write_bytes(original_bytes)
            (attacker / source.name).write_bytes(substituted_bytes)
            payload = execution_projection()
            payload["current_work"]["review"]["evidence"]["receipt_digest"] = digest_bytes(original_bytes)
            state = write_json(root / "state.json", payload)
            ordinary = run_summary(str(state), "--review-receipt", str(source), "--format", "json")
            self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
            view = json.loads(ordinary.stdout)["execution_runs"][0]["projection"]
            review = next(row for row in view["retained_references"]
                          if row["pointer"] == "/current_work/review")
            self.assertEqual((review["receipt_input_match"], review["receipt_input_numbers"]),
                             ("matching_bytes", [1]))
            result = subprocess.run(
                [sys.executable, "-c", script, str(SUMMARY), str(state), str(source),
                 str(attacker), str(retained)],
                capture_output=True, text=True, check=False, timeout=20,
            )
            self.assertEqual((result.returncode, result.stdout), (1, ""))
            self.assertNotIn("Traceback", result.stderr)
            self.assertNotIn("PRIVATE_", result.stderr)
            self.assertTrue(selected.is_symlink())
            self.assertEqual(selected.resolve(), attacker)
            self.assertEqual((retained / source.name).read_bytes(), original_bytes)
            self.assertEqual(source.read_bytes(), substituted_bytes)

    def test_review_receipt_refuses_ambiguous_snapshot_keys_only_when_opted_in(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            receipt = root / "receipt"
            receipt.write_bytes(b"opaque selected bytes")
            payload = execution_projection()
            review = payload["current_work"]["review"]
            review["evidence"]["receipt_digest"] = digest_bytes(receipt.read_bytes())
            serialized = json.dumps(payload, sort_keys=True)
            state = root / "state.json"
            for key, value, conflicting in (
                ("receipt_digest", review["evidence"]["receipt_digest"], digest_bytes(b"different")),
                ("evidence", review["evidence"], None),
                ("review", review, None),
                ("current_work", payload["current_work"], None),
            ):
                with self.subTest(key=key):
                    entry = json.dumps(key) + ": " + json.dumps(value, sort_keys=True)
                    duplicate = json.dumps(key) + ": " + json.dumps(conflicting) + ", " + entry
                    state.write_text(serialized.replace(entry, duplicate, 1), encoding="utf-8")
                    default = run_summary(str(state), "--format", "json")
                    self.assertEqual(default.returncode, 0, default.stderr)
                    view = json.loads(default.stdout)["execution_runs"][0]["projection"]
                    retained = next(row for row in view["retained_references"]
                                    if row["pointer"] == "/current_work/review")
                    self.assertEqual(retained["finding_severities"], ["Medium"])
                    refused = run_summary(str(state), "--review-receipt", str(receipt), "--format", "json")
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            state.write_text(serialized, encoding="utf-8")
            legacy = execution_state()
            legacy["run_id"] = "legacy-duplicate"
            legacy_entry = '"state": ' + json.dumps(legacy["state"])
            legacy_path = root / "legacy.json"
            legacy_path.write_text(json.dumps(legacy, sort_keys=True).replace(
                legacy_entry, '"state": "ignored", ' + legacy_entry, 1), encoding="utf-8")
            manifest_path = root / "manifest.json"
            manifest = run_manifest("manifest-duplicate")
            manifest["schema_version"] = 8  # An unrelated root tag does not change the manifest kind.
            manifest_entry = '"run_id": "manifest-duplicate"'
            manifest_path.write_text(json.dumps(manifest, sort_keys=True).replace(
                manifest_entry, '"run_id": "ignored", ' + manifest_entry, 1), encoding="utf-8")
            result = run_summary(str(state), str(legacy_path), str(manifest_path),
                                 "--review-receipt", str(receipt), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual((report["record_counts"]["execution_state"], report["record_counts"]["run_manifest"]),
                             (2, 1))
            self.assertEqual(report["sessions"][0]["run_id"], "manifest-duplicate")
            legacy_run = next(run for run in report["execution_runs"] if run["run_id"] == "legacy-duplicate")
            self.assertEqual(legacy_run["state"], legacy["state"])
            view = next(run["projection"] for run in report["execution_runs"] if "projection" in run)
            retained = next(row for row in view["retained_references"] if row["pointer"] == "/current_work/review")
            self.assertEqual((retained["receipt_input_match"], retained["receipt_input_numbers"]),
                             ("matching_bytes", [1]))

    def test_command_references_without_capture_and_composes_with_raw_role(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload, raw = command_output_projection()
            state = write_json(root / "state.json", payload)
            original = state.read_bytes()
            for command in (ROOT_SUMMARY, SUMMARY):
                for fmt in ("json", "text"):
                    baseline = run_summary(str(state), "--format", fmt, command=command)
                    result = run_summary(str(state), "--command-references", "--format", fmt, command=command)
                    self.assertEqual((baseline.returncode, result.returncode), (0, 0), result.stderr)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                    self.assertNotIn("output_input_match", result.stdout)
                    self.assertNotIn("output_input_numbers", result.stdout)
                    if fmt == "text":
                        statuses, pointer = {}, None
                        for line in result.stdout.splitlines():
                            if line.strip().startswith("/current_work/"):
                                pointer = line.strip().split(":", 1)[0]
                            elif line.strip().startswith("command_outputs="):
                                rows = json.loads(line.split("=", 1)[1])
                                statuses[pointer] = [row["exit_status"] for row in rows]
                        self.assertEqual(statuses, {"/current_work/failure": [143],
                                                    "/current_work/focused": [0, -15, None],
                                                    "/current_work/authoritative": [143]})
                        stripped = "\n".join(line for line in result.stdout.splitlines()
                                             if not line.strip().startswith("command_outputs=")) + "\n"
                        self.assertEqual(stripped, baseline.stdout)
                        continue
                    report = json.loads(result.stdout)
                    self.assertNotIn("command_output_inputs", report)
                    view = report["execution_runs"][0]["projection"]
                    self.assertEqual((view["verification"], view["execution_authority"]),
                                     ("declared_only", "not_observed"))
                    observed = {}
                    for ref in view["retained_references"]:
                        if "command_outputs" in ref:
                            rows = ref.pop("command_outputs")
                            observed[ref["pointer"]] = [row["exit_status"] for row in rows]
                            self.assertTrue(all(set(row) == {"command_index", "output_digest", "exit_status"}
                                                for row in rows))
                            self.assertEqual([row["command_index"] for row in rows], list(range(1, len(rows) + 1)))
                    self.assertEqual(observed, {"/current_work/failure": [143],
                                                "/current_work/focused": [0, -15, None],
                                                "/current_work/authoritative": [143]})
                    self.assertEqual(report, json.loads(baseline.stdout))
            # The declaration-only calls above had no raw capture file to select.
            capture = root / "PRIVATE_RAW"
            capture.write_bytes(raw)
            for command in (ROOT_SUMMARY, SUMMARY):
                for fmt in ("json", "text"):
                    arguments = (str(state), "--command-output", str(capture), "--format", fmt)
                    old = run_summary(*arguments, command=command)
                    combined = run_summary(*arguments, "--command-references", command=command)
                    self.assertEqual((old.returncode, combined.returncode), (0, 0), combined.stderr)
                    self.assertEqual(combined.stdout, old.stdout)
            self.assertEqual((state.read_bytes(), capture.read_bytes()), (original, raw))

    def test_command_references_preserve_unknown_empty_and_absent_slots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, _ = command_output_projection()
            for variant in ("missing", "null", "empty", "absent"):
                payload = copy.deepcopy(base)
                focused = payload["current_work"]["focused"]
                if variant == "missing":
                    focused["evidence"].pop("commands")
                elif variant == "absent":
                    payload["current_work"]["focused"] = None
                else:
                    focused["evidence"]["commands"] = [] if variant == "empty" else None
                state = write_json(root / "state.json", payload)
                for command in (ROOT_SUMMARY, SUMMARY):
                    with self.subTest(variant=variant, command=command):
                        result = run_summary(str(state), "--command-references", "--format", "json", command=command)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        view = json.loads(result.stdout)["execution_runs"][0]["projection"]
                        refs = {ref["pointer"]: ref for ref in view["retained_references"]}
                        if variant == "absent":
                            self.assertNotIn("/current_work/focused", refs)
                            self.assertIn("/current_work/focused", view["null_slots"])
                        else:
                            self.assertEqual(refs["/current_work/focused"]["command_outputs"],
                                             [] if variant == "empty" else None)
                        self.assertEqual(refs["/current_work/failure"]["command_outputs"][0]["exit_status"], 143)

    def test_command_references_reject_known_invalid_and_alias_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, _ = command_output_projection()
            for variant in ("array", "item", "digest", "status", "alias_digest", "alias_count", "partial_alias"):
                payload = copy.deepcopy(base)
                evidence = payload["current_work"]["focused"]["evidence"]
                if variant == "array":
                    evidence["commands"] = "PRIVATE_BAD_ARRAY"
                elif variant == "item":
                    evidence["commands"][0] = False
                elif variant == "digest":
                    evidence["commands"][0] = {"output_digest": "PRIVATE_BAD_DIGEST"}
                elif variant == "status":
                    evidence["commands"][0] = {"exit_status": True}
                elif variant == "alias_digest":
                    payload["current_work"]["failure"]["evidence"]["commands"][0]["output_digest"] = digest_bytes(b"other")
                elif variant == "alias_count":
                    payload["current_work"]["failure"]["evidence"]["commands"] = []
                else:
                    known = payload["current_work"]["authoritative"]
                    payload["current_work"]["focused"] = copy.deepcopy(known)
                    payload["current_work"]["focused"]["evidence"]["commands"][0].update(
                        output_digest=None, exit_status=None)
                    payload["current_work"]["failure"]["evidence"]["commands"][0]["exit_status"] = 0
                state = write_json(root / "state.json", payload)
                for command in (ROOT_SUMMARY, SUMMARY):
                    with self.subTest(variant=variant, command=command):
                        default = run_summary(str(state), command=command)
                        self.assertEqual(default.returncode, 0, default.stderr)
                        refused = run_summary(str(state), "--command-references", command=command)
                        self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                        self.assertNotIn("PRIVATE_", refused.stdout + refused.stderr)

    def test_command_references_require_snapshot_and_strict_selected_decoding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload, _ = command_output_projection()
            state = write_json(root / "state.json", payload)
            legacy = execution_state()
            legacy["run_id"] = "unrelated-legacy-command-run"
            legacy_path = write_json(root / "legacy.json", legacy)
            manifest = run_manifest("unrelated-manifest")
            manifest["schema_version"] = 8
            manifest_path = write_json(root / "manifest.json", manifest)
            for command in (ROOT_SUMMARY, SUMMARY):
                for unselected in (legacy_path, manifest_path):
                    refused = run_summary(str(unselected), "--command-references", command=command)
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                encoded = json.dumps(payload, sort_keys=True)
                for ambiguous in (
                    encoded.replace('"exit_status": 0', '"exit_status": 9, "exit_status": 0', 1),
                    encoded.replace('"current_work": {', '"current_work": {}, "current_work": {', 1),
                ):
                    state.write_text(ambiguous, encoding="utf-8")
                    self.assertEqual(run_summary(str(state), command=command).returncode, 0)
                    refused = run_summary(str(state), "--command-references", command=command)
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                    self.assertNotIn("PRIVATE_", refused.stdout + refused.stderr)
                write_json(state, payload)
                legacy_entry = '"state": ' + json.dumps(legacy["state"])
                legacy_path.write_text(json.dumps(legacy, sort_keys=True).replace(
                    legacy_entry, '"state": "ignored", ' + legacy_entry, 1), encoding="utf-8")
                manifest_path.write_text(json.dumps(manifest, sort_keys=True).replace(
                    '"run_id": "unrelated-manifest"', '"run_id": "ignored", "run_id": "unrelated-manifest"', 1),
                    encoding="utf-8")
                result = run_summary(str(state), str(legacy_path), str(manifest_path),
                                     "--command-references", "--format", "json", command=command)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["sessions"][0]["run_id"], "unrelated-manifest")
                old_run = next(run for run in report["execution_runs"] if "projection" not in run)
                self.assertEqual(old_run["state"], legacy["state"])

    def test_command_output_matches_opaque_aliases_and_preserves_declared_statuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload, raw = command_output_projection()
            state = write_json(root / "state.json", payload)
            original = state.read_bytes()
            sources = [root / name for name in ("PRIVATE_RAW", "PRIVATE_CHANGED", "PRIVATE_ALIAS", "PRIVATE_EMPTY")]
            for source, data in zip(sources, (raw, raw + b"\n", raw, b""), strict=True):
                source.write_bytes(data)
            arguments = [str(state)]
            for source in sources:
                arguments.extend(("--command-output", str(source)))
            for command in (ROOT_SUMMARY, SUMMARY):
                baseline = run_summary(str(state), "--format", "json", command=command)
                self.assertEqual(baseline.returncode, 0, baseline.stderr)
                for fmt in ("json", "text"):
                    result = run_summary(*arguments, "--format", fmt, command=command)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                    if fmt == "text":
                        self.assertIn('"exit_status": 143', result.stdout)
                        self.assertIn('"exit_status": -15', result.stdout)
                        self.assertIn('"output_input_numbers": [1, 3]', result.stdout)
                        continue
                    report = json.loads(result.stdout)
                    inputs = report.pop("command_output_inputs")
                    self.assertEqual([(r["source_digest"], r["source_bytes"]) for r in inputs],
                                     [(digest_bytes(data), len(data)) for data in (raw, raw + b"\n", raw, b"")])
                    refs = report["execution_runs"][0]["projection"]["retained_references"]
                    for reference in refs:
                        outputs = reference.pop("command_outputs", None)
                        if reference["pointer"] == "/current_work/focused":
                            self.assertEqual([(r["exit_status"], r["output_input_match"], r["output_input_numbers"])
                                              for r in outputs],
                                             [(0, "matching_bytes", [1, 3]), (-15, "not_observed", []),
                                              (None, "matching_bytes", [4])])
                        elif reference["pointer"] in ("/current_work/authoritative", "/current_work/failure"):
                            self.assertEqual((outputs[0]["exit_status"], outputs[0]["output_input_match"],
                                              outputs[0]["output_input_numbers"]), (143, "matching_bytes", [1, 3]))
                    self.assertEqual(report, json.loads(baseline.stdout))
            result = run_summary(str(state), "--command-output", str(sources[1]), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            refs = json.loads(result.stdout)["execution_runs"][0]["projection"]["retained_references"]
            focused = next(r for r in refs if r["pointer"] == "/current_work/focused")
            self.assertEqual((focused["command_outputs"][0]["output_input_match"],
                              focused["command_outputs"][0]["output_input_numbers"]), ("no_matching_bytes", []))
            self.assertEqual((state.read_bytes(), sources[0].read_bytes(), sources[2].read_bytes()),
                             (original, raw, raw))
            unbound = run_summary(str(state), "--command-output", str(sources[0]), "--evidence", str(sources[0]))
            self.assertEqual((unbound.returncode, unbound.stdout), (1, ""))

    def test_command_output_keeps_unknown_empty_and_malformed_metadata_separate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, raw = command_output_projection()
            source = root / "raw"
            source.write_bytes(raw)
            for variant, expected in (("missing", None), ("null", None), ("empty", [])):
                with self.subTest(variant=variant):
                    payload = copy.deepcopy(base)
                    evidence = payload["current_work"]["focused"]["evidence"]
                    if variant == "missing":
                        evidence.pop("commands")
                    else:
                        evidence["commands"] = None if variant == "null" else []
                    state = write_json(root / "state.json", payload)
                    result = run_summary(str(state), "--command-output", str(source), "--format", "json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    refs = json.loads(result.stdout)["execution_runs"][0]["projection"]["retained_references"]
                    self.assertEqual(next(r for r in refs if r["pointer"] == "/current_work/focused")[
                        "command_outputs"], expected)
            for variant in ("array_type", "item_type", "bad_digest_missing_status", "bad_status_missing_digest"):
                with self.subTest(variant=variant):
                    payload = copy.deepcopy(base)
                    evidence = payload["current_work"]["focused"]["evidence"]
                    if variant == "array_type":
                        evidence["commands"] = "PRIVATE_BAD_ARRAY"
                    elif variant == "item_type":
                        evidence["commands"][0] = False
                    elif variant == "bad_digest_missing_status":
                        evidence["commands"][0].update(output_digest="PRIVATE_BAD_DIGEST")
                        evidence["commands"][0].pop("exit_status")
                    else:
                        evidence["commands"][0].update(exit_status=True)
                        evidence["commands"][0].pop("output_digest")
                    state = write_json(root / "state.json", payload)
                    default = run_summary(str(state), "--format", "json")
                    receipt_only = run_summary(str(state), "--review-receipt", str(source))
                    self.assertEqual((default.returncode, receipt_only.returncode), (0, 0))
                    self.assertNotIn("command_output_inputs", json.loads(default.stdout))
                    refused = run_summary(str(state), "--command-output", str(source))
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                    self.assertNotIn("PRIVATE_", refused.stdout + refused.stderr)
            payload = copy.deepcopy(base)
            payload["current_work"]["review"]["evidence"]["receipt_digest"] = True
            state = write_json(root / "state.json", payload)
            result = run_summary(str(state), "--command-output", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            refs = json.loads(result.stdout)["execution_runs"][0]["projection"]["retained_references"]
            self.assertNotIn("receipt_digest", next(r for r in refs if r["pointer"] == "/current_work/review"))
            self.assertEqual(next(r for r in refs if r["pointer"] == "/current_work/focused")[
                "command_outputs"][0]["output_input_match"], "matching_bytes")

    def test_command_output_preserves_partial_aliases_and_rejects_known_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, raw = command_output_projection()
            source = root / "raw"
            source.write_bytes(raw)
            slots = ("failure", "focused", "authoritative")
            for unknown in slots:
                with self.subTest(unknown=unknown):
                    payload = copy.deepcopy(base)
                    original = payload["current_work"]["authoritative"]
                    for slot in slots:
                        payload["current_work"][slot] = copy.deepcopy(original)
                    payload["current_work"][unknown]["evidence"]["commands"][0].update(
                        output_digest=None, exit_status=None)
                    known = [slot for slot in slots if slot != unknown]
                    payload["current_work"][known[0]]["evidence"]["commands"][0]["exit_status"] = 0
                    state = write_json(root / "state.json", payload)
                    result = run_summary(str(state), "--command-output", str(source))
                    self.assertEqual((result.returncode, result.stdout), (1, ""))
            for variant in ("digest", "count"):
                payload = copy.deepcopy(base)
                evidence = payload["current_work"]["authoritative"]["evidence"]
                if variant == "digest":
                    evidence["commands"][0]["output_digest"] = digest_bytes(b"different")
                else:
                    evidence["commands"] = []
                state = write_json(root / "state.json", payload)
                result = run_summary(str(state), "--command-output", str(source))
                self.assertEqual((result.returncode, result.stdout), (1, ""))
            payload = copy.deepcopy(base)
            payload["current_work"]["failure"]["evidence"]["commands"][0].update(
                output_digest=None, exit_status=None)
            state = write_json(root / "state.json", payload)
            result = run_summary(str(state), "--command-output", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            refs = json.loads(result.stdout)["execution_runs"][0]["projection"]["retained_references"]
            partial = next(r for r in refs if r["pointer"] == "/current_work/failure")["command_outputs"][0]
            known = next(r for r in refs if r["pointer"] == "/current_work/authoritative")["command_outputs"][0]
            self.assertEqual((partial["output_digest"], partial["exit_status"],
                              partial["output_input_match"], partial["output_input_numbers"]),
                             (None, None, "not_observed", []))
            self.assertEqual((known["exit_status"], known["output_input_match"]), (143, "matching_bytes"))

    def test_command_output_refuses_duplicate_snapshot_keys_without_changing_other_kinds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload, raw = command_output_projection()
            source = root / "raw"
            source.write_bytes(raw)
            serialized = json.dumps(payload, sort_keys=True)
            state = root / "state.json"
            reference = payload["current_work"]["authoritative"]
            for key, value in (("output_digest", digest_bytes(raw)), ("commands", reference["evidence"]["commands"]),
                               ("authoritative", reference), ("current_work", payload["current_work"])):
                with self.subTest(key=key):
                    entry = json.dumps(key) + ": " + json.dumps(value, sort_keys=True)
                    state.write_text(serialized.replace(entry, json.dumps(key) + ": null, " + entry, 1))
                    baseline = run_summary(str(state))
                    self.assertEqual(baseline.returncode, 0, baseline.stderr)
                    refused = run_summary(str(state), "--command-output", str(source))
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            state.write_text(serialized)
            legacy = execution_state(run_id="legacy-output-source")
            legacy_entry = '"state": ' + json.dumps(legacy["state"])
            legacy_path = root / "legacy.json"
            legacy_path.write_text(json.dumps(legacy).replace(legacy_entry, '"state": "ignored", ' + legacy_entry))
            refused = run_summary(str(legacy_path), "--command-output", str(source))
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            manifest = run_manifest("manifest-output-source")
            manifest["schema_version"] = 8
            manifest_path = root / "manifest.json"
            entry = '"run_id": "manifest-output-source"'
            manifest_path.write_text(json.dumps(manifest).replace(entry, '"run_id": "ignored", ' + entry))
            result = run_summary(str(state), str(legacy_path), str(manifest_path),
                                 "--command-output", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual((report["record_counts"]["execution_state"], report["record_counts"]["run_manifest"]),
                             (2, 1))
            self.assertEqual(report["sessions"][0]["run_id"], "manifest-output-source")

    def test_command_output_keeps_shared_input_acquisition_and_output_bounds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload, raw = command_output_projection()
            source = root / "raw"
            source.write_bytes(raw)
            payload["current_work"]["review"]["evidence"]["receipt_digest"] = digest_bytes(raw)
            state = write_json(root / "state.json", payload)
            arguments = [str(state), "--review-receipt", str(source), "--format", "json"]
            for _ in range(30):
                arguments.extend(("--command-output", str(source)))
            result = run_summary(*arguments)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            focused = next(r for r in report["execution_runs"][0]["projection"]["retained_references"]
                           if r["pointer"] == "/current_work/focused")
            self.assertEqual(focused["command_outputs"][0]["output_input_numbers"], list(range(1, 31)))
            self.assertEqual(len(report["command_output_inputs"]), 30)
            refused = run_summary(*arguments, "--command-output", str(source))
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            leaf, ancestor, fifo = root / "leaf", root / "ancestor", root / "fifo"
            leaf.symlink_to(source)
            ancestor.symlink_to(root, target_is_directory=True)
            os.mkfifo(fifo)
            for unsafe in (leaf, ancestor / source.name, fifo, root):
                with self.subTest(unsafe=unsafe.name):
                    refused = subprocess.run(
                        [sys.executable, str(SUMMARY), str(state), "--command-output", str(unsafe)],
                        capture_output=True, text=True, check=False, timeout=20)
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            large = root / "large"
            with large.open("wb") as stream:
                stream.truncate(8 * 1024 * 1024 + 1)
            refused = run_summary(str(state), "--command-output", str(large))
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            payload["current_work"]["focused"]["evidence"]["commands"] = [
                {"output_digest": digest_bytes(raw), "exit_status": 0} for _ in range(5000)]
            state = write_json(root / "state.json", payload)
            refused = run_summary(str(state), "--command-output", str(source))
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))

    def test_projection_retains_unknown_hold_and_rejects_malformed_references(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = execution_projection()
            payload["current_work"]["hold"] = copy.deepcopy(payload["current_work"]["review"])
            payload["current_work"]["hold"]["evidence"] = {"reason": "unknown"}
            state = write_json(root / "state.json", payload)
            result = run_summary(str(state), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            view = json.loads(result.stdout)["execution_runs"][0]["projection"]
            self.assertIn("/current_work/hold", [r["pointer"] for r in view["retained_references"]])
            self.assertEqual(view["execution_authority"], "not_observed")
            self.assertEqual(view["causal_attribution"], "not_observed")
            for field, value in (
                ("sequence", True), ("sequence", 0), ("sequence", 7),
                ("event_digest", None), ("target_digest", None),
                ("target_digest", "not-a-digest"),
                ("evidence", []),
            ):
                with self.subTest(field=field, value=value):
                    broken = copy.deepcopy(payload)
                    broken["current_work"]["review"][field] = value
                    write_json(state, broken)
                    refused = run_summary(str(state), "--format", "json")
                    self.assertEqual(refused.returncode, 1)
                    self.assertEqual(refused.stdout, "")
            for corrupt in ("counter", "missing_slot", "embedded_history", "conflicting_sequence"):
                with self.subTest(corrupt=corrupt):
                    broken = copy.deepcopy(payload)
                    if corrupt == "counter":
                        broken["current_work"]["formal_reviews"] = None
                    elif corrupt == "missing_slot":
                        del broken["current_work"]["hold"]
                    elif corrupt == "embedded_history":
                        broken["events"] = [{"sequence": 1}]
                    else:
                        broken["current_work"]["assessment"]["sequence"] = 3
                    write_json(state, broken)
                    refused = run_summary(str(state))
                    self.assertEqual(refused.returncode, 1)
                    self.assertEqual(refused.stdout, "")

    def test_projection_requires_canonical_review_severities(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for severities, expected_status in (
                ([], 0), (["Low"], 0), (["High", "Medium", "Low"], 0),
                (["High", "High"], 1), (["Low", "High"], 1),
                (["Medium", "Low", "High"], 1), (["Unknown"], 1),
            ):
                for fmt in ("json", "text"):
                    with self.subTest(severities=severities, fmt=fmt):
                        payload = execution_projection()
                        payload["current_work"]["review"]["evidence"]["finding_severities"] = severities
                        source = write_json(root / "state.json", payload)
                        result = run_summary(str(source), "--format", fmt)
                        self.assertEqual(result.returncode, expected_status, result.stderr)
                        if expected_status:
                            self.assertEqual(result.stdout, "")
                        elif fmt == "json":
                            view = json.loads(result.stdout)["execution_runs"][0]["projection"]
                            review = next(r for r in view["retained_references"]
                                          if r["pointer"] == "/current_work/review")
                            self.assertEqual(review["finding_severities"], severities)
                            self.assertEqual(view["verification"], "declared_only")

    def test_review_requests_use_exact_prior_identity_and_keep_target_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            journal = Path(tmp) / "selected.jsonl"
            rows = declared_review_request_journal()
            original = b"".join(rows)
            journal.write_bytes(original)
            positions = [5, 6, 7, 8, 9, 10, 11, 13, 15, 16, 17, 18, 19, 30]
            references = [2, 1, 1, 4, 0, None, None, 12, 14, None, None, None, None, 2]
            identities = ["matching_metadata"] * 3 + ["conflicting_metadata"] * 2 + [
                "not_observed"] * 2 + ["matching_metadata"] * 2 + ["not_observed"] * 4 + ["matching_metadata"]
            targets = ["matching_metadata", "matching_metadata", "conflicting_metadata"] + [
                "not_observed"] * 10 + ["matching_metadata"]
            for command in (ROOT_SUMMARY, SUMMARY):
                ordinary = run_summary("--execution-journal", str(journal), "--format", "json", command=command)
                self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                self.assertNotIn("review_request_links", json.loads(ordinary.stdout)["execution_journals"])
                selected = run_summary("--execution-journal", str(journal), "--review-request-links",
                                       "--format", "json", command=command)
                self.assertEqual(selected.returncode, 0, selected.stderr)
                self.assertNotIn("PRIVATE_", selected.stdout + selected.stderr)
                self.assertNotIn("operation:", selected.stdout)
                view = json.loads(selected.stdout)["execution_journals"]
                self.assertEqual(view["journal_verified"], "not_observed")
                self.assertEqual(view["execution_authority"], "not_observed")
                self.assertEqual(view["causal_attribution"], "not_observed")
                self.assertEqual(view["journals"][0]["event_details_omitted"], 10)
                projected = view["review_request_links"]
                links = projected["links"]
                self.assertEqual([row["closure"]["sequence"] for row in links], positions)
                self.assertEqual([row["referenced_sequence"] for row in links], references)
                self.assertEqual([row["request_correspondence"] for row in links], identities)
                self.assertEqual([row["target_correspondence"] for row in links], targets)
                for link, sequence, request_sequence in zip(links, positions, references, strict=True):
                    self.assertEqual(link["closure"]["event_digest"], json.loads(rows[sequence])["event_digest"])
                    self.assertEqual(link["closure"]["source_line"], sequence + 1)
                    if link["request_correspondence"] == "matching_metadata":
                        self.assertEqual(link["request"]["event_digest"],
                                         json.loads(rows[request_sequence])["event_digest"])
                        self.assertEqual(link["request"]["source_line"], request_sequence + 1)
                    else:
                        self.assertIsNone(link["request"])
                self.assertEqual(links[1]["failure_reason"], "refused")
                self.assertEqual(links[8]["failure_reason"], "capacity")
                self.assertEqual(links[9]["failure_reason"], "unknown")
                self.assertIsNone(links[6]["failure_reason"])
                self.assertNotIn("failure_reason", links[2])
                pending = projected["requests_without_observed_closure"]
                self.assertEqual([row["sequence"] for row in pending], [3])
                self.assertEqual(pending[0]["event_digest"], json.loads(rows[3])["event_digest"])
                text = run_summary("--execution-journal", str(journal), "--review-request-links",
                                   "--format", "text", command=command)
                self.assertEqual(text.returncode, 0, text.stderr)
                self.assertNotIn("PRIVATE_", text.stdout + text.stderr)
                rendered = [json.loads(line.split("review request link: ", 1)[1])
                            for line in text.stdout.splitlines() if "review request link: " in line]
                self.assertEqual(rendered, links)
            self.assertEqual(journal.read_bytes(), original)

    def test_review_request_scope_does_not_search_other_selected_journals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = declared_review_request_journal()
            reservation = json.loads(rows[3])["event_digest"]
            other = declared_review_request_journal(
                genesis_digest=digest_bytes(b"another journal"),
                evidence_overrides={11: {"reservation_digest": reservation}},
            )
            first, second = root / "first.jsonl", root / "second.jsonl"
            first.write_bytes(b"".join(rows))
            second.write_bytes(b"".join(other))
            payload = execution_projection()
            payload["journal"]["event_count"] = 30
            payload["current_work"] = {
                key: 0 if isinstance(value, int) else None
                for key, value in payload["current_work"].items()
            }
            checkpoint = json.loads(rows[4])
            payload["current_work"]["assessment"] = {
                key: checkpoint[key] for key in ("sequence", "event_digest", "target_digest", "evidence")
            }
            snapshot = write_json(root / "snapshot.json", payload)
            for command in (ROOT_SUMMARY, SUMMARY):
                refused = run_summary(str(snapshot), "--review-request-links", command=command)
                self.assertEqual((refused.returncode, refused.stdout), (2, ""))
                indexed = run_summary(str(snapshot), "--execution-journal", str(first),
                                      "--review-request-links", "--format", "json", command=command)
                self.assertEqual(indexed.returncode, 0, indexed.stderr)
                view = json.loads(indexed.stdout)["execution_journals"]
                self.assertTrue(view["journals"][0]["snapshot_correspondence"][0]["complete_metadata_correspondence"])
                wrong_kind = next(row for row in view["review_request_links"]["links"]
                                  if row["closure"]["sequence"] == 8)
                self.assertEqual(wrong_kind["referenced_sequence"], 4)
                self.assertEqual(wrong_kind["request_correspondence"], "conflicting_metadata")
                self.assertIsNone(wrong_kind["request"])
                for paths in ((first, second), (second, first)):
                    result = run_summary("--execution-journal", str(paths[0]), "--execution-journal",
                                         str(paths[1]), "--review-request-links", "--format", "json", command=command)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    links = json.loads(result.stdout)["execution_journals"]["review_request_links"]["links"]
                    declaration = next(row for row in links if
                                       row["genesis_digest"] == json.loads(other[0])["genesis"]["genesis_digest"]
                                       and row["closure"]["sequence"] == 11)
                    self.assertEqual(declaration["reservation_digest"], reservation)
                    self.assertIsNone(declaration["referenced_sequence"])
                    self.assertIsNone(declaration["request"])
                    self.assertEqual(declaration["request_correspondence"], "not_observed")
                    self.assertEqual(declaration["target_correspondence"], "not_observed")
            self.assertEqual(first.read_bytes(), b"".join(rows))
            self.assertEqual(second.read_bytes(), b"".join(other))

    def test_review_request_malformed_metadata_stops_only_the_requested_valid_prefix(self) -> None:
        cases = [(6, {"reason": value}) for value in (False, [], "", "PRIVATE_BAD_REASON")]
        cases += [(6, {"reservation_digest": value}) for value in
                  (False, {}, "", digest_bytes(b"request") + "\n")]
        cases += [(10, {"receipt": value}) for value in (False, 0, [], "")]
        cases += [(10, {"receipt": {"review_reservation_digest": value}})
                  for value in (False, {}, digest_bytes(b"request") + "\n")]
        with tempfile.TemporaryDirectory() as tmp:
            journal = Path(tmp) / "selected.jsonl"
            for sequence, evidence in cases:
                original = b"".join(declared_review_request_journal(evidence_overrides={sequence: evidence}))
                journal.write_bytes(original)
                for command in (ROOT_SUMMARY, SUMMARY):
                    with self.subTest(sequence=sequence, evidence=evidence, command=command):
                        ordinary = run_summary("--execution-journal", str(journal), "--format", "json", command=command)
                        self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                        self.assertEqual(json.loads(ordinary.stdout)["execution_journals"]["journals"][0][
                            "observed_event_count"], 30)
                        result = run_summary("--execution-journal", str(journal), "--review-request-links",
                                             "--format", "json", command=command)
                        self.assertEqual(result.returncode, 1, result.stderr)
                        self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                        view = json.loads(result.stdout)["execution_journals"]
                        observed = view["journals"][0]
                        self.assertEqual(observed["observed_event_count"], sequence - 1)
                        self.assertEqual(observed["source_digest"], digest_bytes(original))
                        self.assertEqual(observed["diagnostics"], [
                            {"source_line": sequence + 1, "code": "unsupported_event_shape"}])
                        self.assertFalse(observed["complete_jsonl_input"])
                        self.assertFalse(view["complete"])
                        projected = view["review_request_links"]
                        self.assertEqual([row["closure"]["sequence"] for row in projected["links"]],
                                         [5] if sequence == 6 else [5, 6, 7, 8, 9])
                        self.assertEqual([row["sequence"] for row in projected["requests_without_observed_closure"]],
                                         [1, 3] if sequence == 6 else [3])
                self.assertEqual(journal.read_bytes(), original)

    def test_review_request_data_bounds_do_not_count_duplicate_sources(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            journal = Path(tmp) / "selected.jsonl"
            journal.write_bytes(b"".join(declared_review_request_journal(230)))
            arguments = [part for _ in range(20) for part in ("--execution-journal", str(journal))]
            for command in (ROOT_SUMMARY, SUMMARY):
                result = run_summary(*arguments, "--review-request-links", "--format", "json", command=command)
                self.assertEqual(result.returncode, 0, result.stderr)
                view = json.loads(result.stdout)["execution_journals"]
                self.assertEqual(view["duplicate_inputs_ignored"], 19)
                self.assertEqual([row["sequence"] for row in
                                  view["review_request_links"]["requests_without_observed_closure"]],
                                 [3] + list(range(31, 231)))
            original = b"".join(declared_review_request_journal(4000))
            journal.write_bytes(original)
            for command in (ROOT_SUMMARY, SUMMARY):
                ordinary = run_summary("--execution-journal", str(journal), "--format", "json", command=command)
                self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                refused = run_summary("--execution-journal", str(journal), "--review-request-links",
                                      "--format", "json", command=command)
                self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                self.assertNotIn("PRIVATE_", refused.stderr)
            self.assertEqual(journal.read_bytes(), original)

    def test_journal_preserves_source_order_privacy_and_snapshot_correspondence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            snapshot, rows = execution_journal()
            state = write_json(root / "snapshot.json", snapshot)
            journal = root / "selected.jsonl"
            original = b"".join(rows)
            journal.write_bytes(original)
            for command in (ROOT_SUMMARY, SUMMARY):
                for fmt in ("json", "text"):
                    result = run_summary(str(state), "--execution-journal", str(journal),
                                         "--format", fmt, command=command)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    for marker in ("PRIVATE_EVIDENCE_BODY", "PRIVATE_COMMAND_BODY",
                                   "PRIVATE_REFERENCE_PATH", "PRIVATE_JOURNAL_PATH", "operation:"):
                        self.assertNotIn(marker, result.stdout)
                    if fmt == "text":
                        self.assertIn("selected_source_prefix_only", result.stdout)
                        self.assertIn("causal_attribution=not_observed", result.stdout)
                        continue
                    view = json.loads(result.stdout)["execution_journals"]
                    self.assertEqual(view["execution_authority"], "not_observed")
                    observed = view["journals"][0]
                    self.assertEqual(observed["source_digest"], digest_bytes(original))
                    self.assertEqual(observed["observed_event_count"], 6)
                    self.assertEqual([e["source_line"] for e in observed["events"]], list(range(2, 8)))
                    self.assertEqual(observed["latest_observed_event"]["event_type"], "scope_drift")
                    self.assertEqual(observed["events"][0]["target_digest"], "")
                    self.assertEqual(observed["events"][2]["elapsed_seconds"], 1.5)
                    self.assertEqual(observed["events"][2]["monotonic_ns"], 3000)
                    related = observed["snapshot_correspondence"][0]
                    self.assertTrue(related["complete_metadata_correspondence"])
                    self.assertEqual([r["correspondence"] for r in related["retained_references"]],
                                     ["matching_metadata"] * 6)
                    self.assertEqual(related["retained_references"][-1]["pointer"],
                                     "/current_work/interrupted_correction/disposition")
            self.assertEqual(journal.read_bytes(), original)
            duplicate = run_summary("--execution-journal", str(journal),
                                    "--execution-journal", str(journal), "--format", "json")
            view = json.loads(duplicate.stdout)["execution_journals"]
            self.assertEqual(view["duplicate_inputs_ignored"], 1)
            self.assertEqual(view["journals"][0]["event_type_counts"]["parent_review"], 1)

    def test_declared_reconstruction_matches_omitted_prefix_without_exposing_bodies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, child = declared_reconstruction_journals()
            source, alias, successor = root / "source.jsonl", root / "alias.jsonl", root / "child.jsonl"
            source_bytes = b"".join(rows)
            child_bytes = (json.dumps(child) + "\n").encode()
            source.write_bytes(source_bytes)
            alias.write_bytes(source_bytes)
            successor.write_bytes(child_bytes)
            for command in (ROOT_SUMMARY, SUMMARY):
                for fmt in ("json", "text"):
                    result = run_summary(
                        "--execution-journal", str(successor), "--execution-journal", str(source),
                        "--execution-journal", str(alias), "--reconstruction-links",
                        "--format", fmt, command=command,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                    self.assertNotIn("operation:", result.stdout)
                    if fmt == "text":
                        self.assertIn('"source_sequence": 2', result.stdout)
                        self.assertIn('"correspondence": "matching_metadata"', result.stdout)
                        continue
                    view = json.loads(result.stdout)["execution_journals"]
                    self.assertEqual(view["duplicate_inputs_ignored"], 1)
                    link = view["reconstruction_links"][0]
                    self.assertEqual(link["child_genesis_digest"], child["genesis"]["genesis_digest"])
                    self.assertEqual(link["correspondence"], "matching_metadata")
                    self.assertEqual((link["source_input_number"], link["source_sequence"], link["source_line"]),
                                     (2, 2, 3))
                    observed_source = view["journals"][1]
                    self.assertEqual(observed_source["events"][0]["sequence"], 11)
                    self.assertEqual(observed_source["event_details_omitted"], 10)
                    self.assertEqual(view["execution_authority"], "not_observed")
            self.assertEqual(source.read_bytes(), source_bytes)
            self.assertEqual(successor.read_bytes(), child_bytes)
            missing = run_summary("--execution-journal", str(successor),
                                  "--reconstruction-links", "--format", "json")
            self.assertEqual(missing.returncode, 0, missing.stderr)
            link = json.loads(missing.stdout)["execution_journals"]["reconstruction_links"][0]
            self.assertEqual(link["correspondence"], "source_not_supplied")

    def test_declared_reconstruction_keeps_missing_conflicting_and_partial_sources_distinct(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, child = declared_reconstruction_journals()
            source, successor = root / "source.jsonl", root / "child.jsonl"
            source.write_bytes(b"".join(rows))
            for variant, declaration in (
                ("missing_prior", "not_observed"), ("null_prior", "no_reconstruction_declared"),
                ("missing_transition", "not_observed"), ("null_transition", "no_reconstruction_declared"),
                ("missing_identities", "not_observed"),
            ):
                with self.subTest(variant=variant):
                    current = copy.deepcopy(child)
                    if variant == "missing_prior":
                        del current["genesis"]["prior_execution"]
                    elif variant == "null_prior":
                        current["genesis"]["prior_execution"] = None
                    else:
                        prior = current["genesis"]["prior_execution"]
                        if variant == "missing_transition":
                            del prior["transition"]
                        elif variant == "null_transition":
                            prior["transition"] = None
                        else:
                            del prior["transition"]["source_event_chain_digest"]
                    successor.write_text(json.dumps(current) + "\n")
                    result = run_summary("--execution-journal", str(successor),
                                         "--reconstruction-links", "--format", "json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    link = json.loads(result.stdout)["execution_journals"]["reconstruction_links"][0]
                    self.assertEqual(link["declaration"], declaration)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
            successor.write_text(json.dumps(child) + "\n")
            for selected_rows, expected, expected_exit in (
                (rows[:2], "not_observed", 0),
                (rows[:2] + [b'{"broken":\n'] + rows[2:], "not_observed", 1),
                (rows[:3] + [b'{"broken":\n'] + rows[3:], "matching_metadata", 1),
            ):
                with self.subTest(expected=expected, expected_exit=expected_exit):
                    source.write_bytes(b"".join(selected_rows))
                    result = run_summary("--execution-journal", str(successor),
                                         "--execution-journal", str(source),
                                         "--reconstruction-links", "--format", "json")
                    self.assertEqual(result.returncode, expected_exit, result.stderr)
                    view = json.loads(result.stdout)["execution_journals"]
                    self.assertEqual(view["complete"], expected_exit == 0)
                    self.assertEqual(view["reconstruction_links"][0]["correspondence"], expected)
            source.write_bytes(b"".join(rows))
            unobserved = copy.deepcopy(child)
            unobserved["genesis"]["prior_execution"]["event_chain_digest"] = "sha256:" + "f" * 64
            unobserved["genesis"]["prior_execution"]["transition"]["source_event_chain_digest"] = "sha256:" + "f" * 64
            successor.write_text(json.dumps(unobserved) + "\n")
            result = run_summary("--execution-journal", str(successor), "--execution-journal", str(source),
                                 "--reconstruction-links", "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            view = json.loads(result.stdout)["execution_journals"]
            self.assertEqual(view["reconstruction_links"][0]["correspondence"], "not_observed")
            zero = copy.deepcopy(child)
            prior = zero["genesis"]["prior_execution"]
            prior["event_chain_digest"] = prior["genesis_digest"]
            prior["transition"]["source_event_chain_digest"] = prior["genesis_digest"]
            successor.write_text(json.dumps(zero) + "\n")
            result = run_summary("--execution-journal", str(successor), "--execution-journal", str(source),
                                 "--reconstruction-links", "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            link = json.loads(result.stdout)["execution_journals"]["reconstruction_links"][0]
            self.assertEqual((link["correspondence"], link["source_sequence"], link["source_line"]),
                             ("matching_metadata", 0, 1))

    def test_declared_reconstruction_refuses_malformed_self_and_contradictory_identities_only_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, child = declared_reconstruction_journals()
            successor = root / "child.jsonl"
            for variant in ("prior_type", "transition_type", "identity_type", "source_conflict",
                            "chain_conflict", "self", "partial_source_conflict", "partial_self"):
                with self.subTest(variant=variant):
                    current = copy.deepcopy(child)
                    prior = current["genesis"]["prior_execution"]
                    if variant == "prior_type":
                        current["genesis"]["prior_execution"] = "PRIVATE_INVALID_PRIOR"
                    elif variant == "transition_type":
                        prior["transition"] = ["PRIVATE_INVALID_TRANSITION"]
                    elif variant == "identity_type":
                        prior["transition"]["source_event_chain_digest"] = True
                    elif variant == "source_conflict":
                        prior["genesis_digest"] = "sha256:" + "f" * 64
                    elif variant == "chain_conflict":
                        prior["event_chain_digest"] = "sha256:" + "f" * 64
                    elif variant == "partial_source_conflict":
                        prior["genesis_digest"] = "sha256:" + "f" * 64
                        del prior["transition"]["source_event_chain_digest"]
                    elif variant == "partial_self":
                        prior["genesis_digest"] = current["genesis"]["genesis_digest"]
                        del prior["transition"]["source_genesis_digest"]
                    else:
                        prior["genesis_digest"] = current["genesis"]["genesis_digest"]
                        prior["transition"]["source_genesis_digest"] = current["genesis"]["genesis_digest"]
                    successor.write_text(json.dumps(current) + "\n")
                    default = run_summary("--execution-journal", str(successor), "--format", "json")
                    self.assertEqual(default.returncode, 0, default.stderr)
                    self.assertNotIn("reconstruction_links", json.loads(default.stdout)["execution_journals"])
                    refused = run_summary("--execution-journal", str(successor), "--reconstruction-links")
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                    self.assertNotIn("PRIVATE_", default.stdout + refused.stderr)
            missing = run_summary("--reconstruction-links")
            self.assertEqual((missing.returncode, missing.stdout), (2, ""))
            arguments = [value for i in range(33)
                         for value in ("--execution-journal", str(root / f"absent-{i}.jsonl"))]
            bounded = run_summary(*arguments, "--reconstruction-links")
            self.assertEqual((bounded.returncode, bounded.stdout), (1, ""))

    def test_declared_prior_execution_matches_explicit_prefix_and_keeps_roles_distinct(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, child = declared_prior_execution_journals()
            source, alias, successor = root / "source.jsonl", root / "alias.jsonl", root / "child.jsonl"
            original_source = b"".join(rows)
            original_child = (json.dumps(child) + "\n").encode()
            source.write_bytes(original_source)
            alias.write_bytes(original_source)
            successor.write_bytes(original_child)
            for command in (ROOT_SUMMARY, SUMMARY):
                for fmt in ("json", "text"):
                    result = run_summary(
                        "--execution-journal", str(successor), "--execution-journal", str(source),
                        "--execution-journal", str(alias), "--prior-execution-links",
                        "--reconstruction-links", "--format", fmt, command=command,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                    self.assertNotIn("operation:", result.stdout)
                    if fmt == "text":
                        self.assertIn('"source_sequence": 2', result.stdout)
                        self.assertIn('"source_line": 3', result.stdout)
                        self.assertIn('"correspondence": "matching_metadata"', result.stdout)
                        continue
                    view = json.loads(result.stdout)["execution_journals"]
                    link = view["prior_execution_links"][0]
                    self.assertEqual((link["correspondence"], link["source_input_number"],
                                      link["source_sequence"], link["source_line"]),
                                     ("matching_metadata", 2, 2, 3))
                    self.assertEqual(link["source_genesis_digest"],
                                     child["genesis"]["prior_execution"]["genesis_digest"])
                    self.assertEqual(view["reconstruction_links"][0]["declaration"],
                                     "no_reconstruction_declared")
                    self.assertEqual(view["duplicate_inputs_ignored"], 1)
                    self.assertEqual(view["journals"][1]["event_details_omitted"], 10)
                    self.assertEqual(view["execution_authority"], "not_observed")
            self.assertEqual(source.read_bytes(), original_source)
            self.assertEqual(successor.read_bytes(), original_child)
            reconstructed = copy.deepcopy(child)
            reconstructed["genesis"]["prior_execution"]["state"] = "replan_required"
            reconstructed["genesis"]["prior_execution"]["transition"] = (
                declared_reconstruction_journals()[1]["genesis"]["prior_execution"]["transition"]
            )
            successor.write_text(json.dumps(reconstructed) + "\n")
            result = run_summary("--execution-journal", str(successor), "--execution-journal", str(source),
                                 "--prior-execution-links", "--reconstruction-links", "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            view = json.loads(result.stdout)["execution_journals"]
            self.assertEqual(view["prior_execution_links"][0]["declaration"], "not_observed")
            self.assertEqual(view["reconstruction_links"][0]["correspondence"], "matching_metadata")

    def test_declared_prior_execution_preserves_absence_unknown_and_partial_prefixes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, child = declared_prior_execution_journals()
            source, successor = root / "source.jsonl", root / "child.jsonl"
            source.write_bytes(b"".join(rows))
            for variant, declaration in (
                ("missing_prior", "not_observed"), ("null_prior", "no_prior_execution_declared"),
                ("missing_state", "not_observed"), ("missing_transition", "not_observed"),
                ("other_state", "not_observed"), ("missing_source", "not_observed"),
                ("missing_chain", "not_observed"),
            ):
                with self.subTest(variant=variant):
                    current = copy.deepcopy(child)
                    prior = current["genesis"]["prior_execution"]
                    if variant == "missing_prior":
                        del current["genesis"]["prior_execution"]
                    elif variant == "null_prior":
                        current["genesis"]["prior_execution"] = None
                    elif variant == "other_state":
                        prior["state"] = "repair_required"
                    else:
                        key = {"missing_state": "state", "missing_transition": "transition",
                               "missing_source": "genesis_digest", "missing_chain": "event_chain_digest"}[variant]
                        del prior[key]
                    successor.write_text(json.dumps(current) + "\n")
                    result = run_summary("--execution-journal", str(successor),
                                         "--prior-execution-links", "--format", "json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    link = json.loads(result.stdout)["execution_journals"]["prior_execution_links"][0]
                    self.assertEqual(link["declaration"], declaration)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
            successor.write_text(json.dumps(child) + "\n")
            missing = run_summary("--execution-journal", str(successor),
                                  "--prior-execution-links", "--format", "json")
            self.assertEqual(missing.returncode, 0, missing.stderr)
            link = json.loads(missing.stdout)["execution_journals"]["prior_execution_links"][0]
            self.assertEqual(link["correspondence"], "source_not_supplied")
            for selected_rows, correspondence, status in (
                (rows[:2], "not_observed", 0),
                (rows[:2] + [b'{"broken":\n'], "not_observed", 1),
                (rows[:3] + [b'{"broken":\n'], "matching_metadata", 1),
            ):
                with self.subTest(correspondence=correspondence, status=status):
                    source.write_bytes(b"".join(selected_rows))
                    result = run_summary("--execution-journal", str(successor),
                                         "--execution-journal", str(source),
                                         "--prior-execution-links", "--format", "json")
                    self.assertEqual(result.returncode, status, result.stderr)
                    view = json.loads(result.stdout)["execution_journals"]
                    self.assertEqual(view["complete"], status == 0)
                    self.assertEqual(view["prior_execution_links"][0]["correspondence"], correspondence)
            source.write_bytes(b"".join(rows))
            for chain, correspondence in (
                ("sha256:" + "f" * 64, "not_observed"),
                (child["genesis"]["prior_execution"]["genesis_digest"], "matching_metadata"),
            ):
                current = copy.deepcopy(child)
                current["genesis"]["prior_execution"]["event_chain_digest"] = chain
                successor.write_text(json.dumps(current) + "\n")
                result = run_summary("--execution-journal", str(successor), "--execution-journal", str(source),
                                     "--prior-execution-links", "--format", "json")
                self.assertEqual(result.returncode, 0, result.stderr)
                link = json.loads(result.stdout)["execution_journals"]["prior_execution_links"][0]
                self.assertEqual(link["correspondence"], correspondence)
                if correspondence == "matching_metadata":
                    self.assertEqual((link["source_sequence"], link["source_line"]), (0, 1))

    def test_declared_prior_execution_rejects_known_bad_ids_without_masking_or_default_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, child = declared_prior_execution_journals()
            successor = root / "child.jsonl"
            for variant in ("prior_type", "bad_source", "bad_chain", "self",
                            "self_missing_chain", "self_missing_state"):
                with self.subTest(variant=variant):
                    current = copy.deepcopy(child)
                    prior = current["genesis"]["prior_execution"]
                    if variant == "prior_type":
                        current["genesis"]["prior_execution"] = ["PRIVATE_INVALID_PRIOR"]
                    elif variant == "bad_source":
                        prior["genesis_digest"] = True
                        del prior["event_chain_digest"]
                    elif variant == "bad_chain":
                        prior["event_chain_digest"] = "PRIVATE_INVALID_DIGEST"
                        del prior["genesis_digest"]
                    else:
                        prior["genesis_digest"] = current["genesis"]["genesis_digest"]
                        if variant == "self_missing_chain":
                            del prior["event_chain_digest"]
                        elif variant == "self_missing_state":
                            del prior["state"]
                    successor.write_text(json.dumps(current) + "\n")
                    default = run_summary("--execution-journal", str(successor), "--format", "json")
                    self.assertEqual(default.returncode, 0, default.stderr)
                    self.assertNotIn("prior_execution_links", json.loads(default.stdout)["execution_journals"])
                    refused = run_summary("--execution-journal", str(successor), "--prior-execution-links")
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                    self.assertNotIn("PRIVATE_", default.stdout + refused.stdout + refused.stderr)

    def test_declared_parent_timeout_keeps_roles_prefix_positions_privacy_and_nonmutation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, child = declared_parent_timeout_journals()
            source, alias, successor = root / "source.jsonl", root / "alias.jsonl", root / "child.jsonl"
            original_source = b"".join(rows)
            original_child = (json.dumps(child) + "\n").encode()
            source.write_bytes(original_source)
            alias.write_bytes(original_source)
            successor.write_bytes(original_child)
            inputs = ["--execution-journal", str(successor), "--execution-journal", str(source),
                      "--execution-journal", str(alias), "--prior-execution-links", "--reconstruction-links"]
            for command in (ROOT_SUMMARY, SUMMARY):
                baseline = run_summary(*inputs, "--format", "json", command=command)
                self.assertEqual(baseline.returncode, 0, baseline.stderr)
                for fmt in ("json", "text"):
                    result = run_summary(*inputs, "--parent-timeout-links", "--format", fmt, command=command)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                    self.assertNotIn("operation:", result.stdout)
                    if fmt == "text":
                        self.assertIn('"source_sequence": 2', result.stdout)
                        self.assertIn('"source_line": 3', result.stdout)
                        self.assertIn('"correspondence": "matching_metadata"', result.stdout)
                        continue
                    data = json.loads(result.stdout)
                    view = data["execution_journals"]
                    link = view.pop("parent_timeout_links")[0]
                    self.assertEqual(data, json.loads(baseline.stdout))
                    self.assertEqual((link["declaration"], link["correspondence"],
                                      link["source_input_number"], link["source_sequence"], link["source_line"]),
                                     ("parent_validation_timeout", "matching_metadata", 2, 2, 3))
                    self.assertEqual(view["prior_execution_links"][0]["declaration"], "not_observed")
                    self.assertEqual(view["reconstruction_links"][0]["declaration"], "not_observed")
                    self.assertEqual(view["duplicate_inputs_ignored"], 1)
                    self.assertEqual(view["journals"][1]["event_details_omitted"], 10)
                    self.assertEqual(view["execution_authority"], "not_observed")
            self.assertEqual(source.read_bytes(), original_source)
            self.assertEqual(successor.read_bytes(), original_child)

    def test_declared_parent_timeout_preserves_explicit_absence_unknown_and_partial_sources(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows, child = declared_parent_timeout_journals()
            source, successor = root / "source.jsonl", root / "child.jsonl"
            for variant, declaration in (
                ("missing_prior", "not_observed"), ("null_prior", "no_parent_timeout_declared"),
                ("null_transition", "no_parent_timeout_declared"), ("missing_state", "not_observed"),
                ("other_state", "not_observed"), ("missing_transition", "not_observed"),
                ("missing_kind", "not_observed"), ("other_family", "not_observed"),
                ("missing_source", "not_observed"), ("missing_chain", "not_observed"),
            ):
                with self.subTest(variant=variant):
                    current = copy.deepcopy(child)
                    prior = current["genesis"]["prior_execution"]
                    if variant == "missing_prior":
                        del current["genesis"]["prior_execution"]
                    elif variant == "null_prior":
                        current["genesis"]["prior_execution"] = None
                    elif variant == "null_transition":
                        prior["transition"] = None
                    elif variant == "other_state":
                        prior["state"] = "accepted"
                    elif variant == "missing_kind":
                        del prior["transition"]["kind"]
                    elif variant == "other_family":
                        prior["transition"]["kind"] = "reconstruction"
                    else:
                        key = {"missing_state": "state", "missing_transition": "transition",
                               "missing_source": "genesis_digest", "missing_chain": "event_chain_digest"}[variant]
                        del prior[key]
                    successor.write_text(json.dumps(current) + "\n")
                    result = run_summary("--execution-journal", str(successor),
                                         "--parent-timeout-links", "--format", "json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    link = json.loads(result.stdout)["execution_journals"]["parent_timeout_links"][0]
                    self.assertEqual(link["declaration"], declaration)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
            successor.write_text(json.dumps(child) + "\n")
            missing = run_summary("--execution-journal", str(successor),
                                  "--parent-timeout-links", "--format", "json")
            self.assertEqual(missing.returncode, 0, missing.stderr)
            self.assertEqual(json.loads(missing.stdout)["execution_journals"]["parent_timeout_links"][0][
                "correspondence"], "source_not_supplied")
            for selected_rows, correspondence, status in (
                (rows[:2], "not_observed", 0),
                (rows[:2] + [b'{"broken":\n'], "not_observed", 1),
                (rows[:3] + [b'{"broken":\n'], "matching_metadata", 1),
                (rows[:1], "not_observed", 0),
            ):
                with self.subTest(correspondence=correspondence, status=status):
                    source.write_bytes(b"".join(selected_rows))
                    result = run_summary("--execution-journal", str(successor), "--execution-journal", str(source),
                                         "--parent-timeout-links", "--format", "json")
                    self.assertEqual(result.returncode, status, result.stderr)
                    view = json.loads(result.stdout)["execution_journals"]
                    self.assertEqual(view["complete"], status == 0)
                    self.assertEqual(view["parent_timeout_links"][0]["correspondence"], correspondence)

    def test_declared_parent_timeout_refuses_known_invalid_ids_before_missing_qualifiers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, child = declared_parent_timeout_journals()
            successor = root / "child.jsonl"
            for variant in ("prior_type", "transition_type", "bad_source", "bad_chain",
                            "self", "self_missing_chain", "self_missing_state", "self_missing_transition"):
                with self.subTest(variant=variant):
                    current = copy.deepcopy(child)
                    prior = current["genesis"]["prior_execution"]
                    if variant == "prior_type":
                        current["genesis"]["prior_execution"] = ["PRIVATE_INVALID_PRIOR"]
                    elif variant == "transition_type":
                        prior["transition"] = ["PRIVATE_INVALID_TRANSITION"]
                    elif variant == "bad_source":
                        prior["genesis_digest"] = True
                        del prior["event_chain_digest"]
                    elif variant == "bad_chain":
                        prior["event_chain_digest"] = "PRIVATE_INVALID_DIGEST"
                        del prior["genesis_digest"]
                    else:
                        prior["genesis_digest"] = current["genesis"]["genesis_digest"]
                        if variant != "self":
                            del prior[{"self_missing_chain": "event_chain_digest", "self_missing_state": "state",
                                       "self_missing_transition": "transition"}[variant]]
                    successor.write_text(json.dumps(current) + "\n")
                    default = run_summary("--execution-journal", str(successor), "--format", "json")
                    self.assertEqual(default.returncode, 0, default.stderr)
                    self.assertNotIn("parent_timeout_links", json.loads(default.stdout)["execution_journals"])
                    refused = run_summary("--execution-journal", str(successor), "--parent-timeout-links")
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                    self.assertNotIn("PRIVATE_", default.stdout + refused.stdout + refused.stderr)
            snapshot = write_json(root / "snapshot.json", execution_projection())
            baseline = run_summary(str(snapshot))
            self.assertEqual(baseline.returncode, 0, baseline.stderr)
            missing_journal = run_summary(str(snapshot), "--parent-timeout-links")
            self.assertEqual((missing_journal.returncode, missing_journal.stdout), (2, ""))

    def test_checked_repair_links_keep_typed_old_prefixes_and_old_mode_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_rows, repair_rows, child = declared_checked_repair_journals()
            source, repair, successor, alias = [root / name for name in (
                "source.jsonl", "repair.jsonl", "child.jsonl", "source-alias.jsonl",
            )]
            source.write_bytes(b"".join(source_rows))
            repair.write_bytes(b"".join(repair_rows))
            successor.write_text(json.dumps(child) + "\n")
            alias.write_bytes(source.read_bytes())
            original = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in (source, repair, successor, alias)}
            inputs = []
            for path in (successor, source, repair, alias):
                inputs += ["--execution-journal", str(path)]
            modes = ["--prior-execution-links", "--reconstruction-links",
                     "--parent-timeout-links", "--review-request-links"]
            baseline = run_summary(*inputs, *modes, "--format", "json")
            result = run_summary(*inputs, *modes, "--checked-repair-links", "--format", "json")
            self.assertEqual((baseline.returncode, result.returncode), (0, 0), result.stderr)
            data = json.loads(result.stdout)
            view = data["execution_journals"]
            link = view.pop("checked_repair_links")[0]
            self.assertEqual(data, json.loads(baseline.stdout))
            self.assertEqual(view["duplicate_inputs_ignored"], 1)
            self.assertEqual(view["journals"][1]["event_details_omitted"], 10)
            self.assertNotIn(2, [event["sequence"] for event in view["journals"][1]["events"]])
            self.assertEqual(link["declaration"], "checked_repair_resume")
            for role, rows, sequence, number in (
                ("failure", source_rows, 2, 2), ("diagnosis", source_rows, 3, 2),
                ("classification", source_rows, 4, 2), ("repair", repair_rows, 6, 3),
            ):
                actual = json.loads(rows[sequence])
                self.assertEqual(link[role]["correspondence"], "matching_metadata")
                self.assertEqual(link[role]["source_input_number"], number)
                self.assertEqual(link[role]["reference"], {
                    "sequence": sequence, "source_line": sequence + 1,
                    "event_digest": actual["event_digest"], "target_digest": actual["target_digest"],
                    "event_type": actual["event_type"],
                })
            self.assertEqual(link["repair"]["commit_correspondence"], "matching_metadata")
            self.assertEqual(link["repair"]["observed_accepted_commit"], "1" * 40)
            self.assertNotEqual(link["failure"]["reference"]["target_digest"],
                                link["repair"]["reference"]["target_digest"])
            self.assertEqual(view["execution_authority"], "not_observed")
            text = run_summary(*inputs, "--checked-repair-links", "--format", "text")
            self.assertEqual(text.returncode, 0, text.stderr)
            self.assertNotIn("PRIVATE_", result.stdout + text.stdout + result.stderr + text.stderr)
            self.assertNotIn("operation:", result.stdout + text.stdout)
            reordered = run_summary(
                "--execution-journal", str(repair), "--execution-journal", str(source),
                "--execution-journal", str(successor), "--checked-repair-links", "--format", "json",
            )
            self.assertEqual(reordered.returncode, 0, reordered.stderr)
            reordered_link = json.loads(reordered.stdout)["execution_journals"]["checked_repair_links"][2]
            self.assertEqual(reordered_link["child_input_number"], 3)
            for role in ("failure", "diagnosis", "classification", "repair"):
                self.assertEqual(reordered_link[role]["reference"], link[role]["reference"])
            self.assertEqual(reordered_link["repair"]["source_input_number"], 1)
            self.assertEqual(original, {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in original})

    def test_checked_repair_links_distinguish_explicit_absence_and_incomplete_declarations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            successor = Path(tmp) / "child.jsonl"
            _, _, child = declared_checked_repair_journals()
            cases = [
                ("missing_prior", "not_observed"), ("null_prior", "no_checked_repair_declared"),
                ("missing_transition", "not_observed"), ("null_transition", "no_checked_repair_declared"),
                ("missing_state", "not_observed"), ("other_state", "not_observed"),
                ("missing_kind", "not_observed"), ("other_kind", "not_observed"),
            ]
            cases += [(f"{operation}:{key}", "not_observed") for operation in ("missing", "null") for key in (
                "outer_genesis", "outer_chain", "source_genesis_digest", "failure_digest",
                "diagnosis_digest", "classification_digest", "repair_genesis_digest", "repair_accepted_commit",
            )]
            for variant, expected in cases:
                with self.subTest(variant=variant):
                    current = copy.deepcopy(child)
                    initial = current["genesis"]
                    prior = initial["prior_execution"]
                    if variant == "missing_prior":
                        del initial["prior_execution"]
                    elif variant == "null_prior":
                        initial["prior_execution"] = None
                    elif variant == "null_transition":
                        prior["transition"] = None
                    elif variant in {"missing_transition", "missing_state"}:
                        del prior[variant.removeprefix("missing_")]
                    elif variant == "other_state":
                        prior["state"] = "repair_required"
                    elif variant == "missing_kind":
                        del prior["transition"]["kind"]
                    elif variant == "other_kind":
                        prior["transition"]["kind"] = "unknown_future_transition"
                    else:
                        operation, key = variant.split(":")
                        container = prior if key.startswith("outer_") else prior["transition"]
                        key = {"outer_genesis": "genesis_digest", "outer_chain": "event_chain_digest"}.get(key, key)
                        if operation == "missing":
                            del container[key]
                        else:
                            container[key] = None
                    successor.write_text(json.dumps(current) + "\n")
                    result = run_summary("--execution-journal", str(successor),
                                         "--checked-repair-links", "--format", "json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    link = json.loads(result.stdout)["execution_journals"]["checked_repair_links"][0]
                    self.assertEqual(link["declaration"], expected)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
            for ignored in (None, ["PRIVATE_IGNORED_PATH"], {"path": "../PRIVATE_IGNORED_PATH"},
                            "../PRIVATE_\x00_PATH"):
                current = copy.deepcopy(child)
                current["genesis"]["prior_execution"]["transition"]["checked_repair"] = ignored
                successor.write_text(json.dumps(current) + "\n")
                result = run_summary("--execution-journal", str(successor),
                                     "--checked-repair-links", "--format", "json")
                self.assertEqual(result.returncode, 0, result.stderr)
                link = json.loads(result.stdout)["execution_journals"]["checked_repair_links"][0]
                self.assertEqual(link["declaration"], "checked_repair_resume")
                self.assertEqual([link[role]["correspondence"] for role in (
                    "failure", "diagnosis", "classification", "repair",
                )], ["source_not_supplied"] * 4)
                self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
            refused = run_summary("--checked-repair-links")
            self.assertEqual((refused.returncode, refused.stdout), (2, ""))

    def test_checked_repair_links_refuse_known_bad_ids_before_missing_qualifiers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            successor = Path(tmp) / "child.jsonl"
            _, _, child = declared_checked_repair_journals()
            cases = ["prior_type", "transition_type", "outer_self_missing_transition",
                     "source_self", "repair_self", "source_equals_repair", "outer_inner_conflict"]
            cases += ["bad:" + key for key in (
                "outer_genesis", "outer_chain", "source_genesis_digest", "failure_digest",
                "diagnosis_digest", "classification_digest", "repair_genesis_digest", "repair_accepted_commit",
            )]
            for variant in cases:
                with self.subTest(variant=variant):
                    current = copy.deepcopy(child)
                    initial = current["genesis"]
                    prior = initial["prior_execution"]
                    transition = prior["transition"]
                    del prior["state"]
                    if variant == "prior_type":
                        initial["prior_execution"] = ["PRIVATE_INVALID_PRIOR"]
                    elif variant == "transition_type":
                        prior["transition"] = ["PRIVATE_INVALID_TRANSITION"]
                    elif variant == "outer_self_missing_transition":
                        prior["genesis_digest"] = initial["genesis_digest"]
                        del prior["transition"]
                    elif variant == "source_self":
                        transition["source_genesis_digest"] = initial["genesis_digest"]
                    elif variant == "repair_self":
                        transition["repair_genesis_digest"] = initial["genesis_digest"]
                    elif variant == "source_equals_repair":
                        transition["source_genesis_digest"] = prior["genesis_digest"]
                    elif variant == "outer_inner_conflict":
                        transition["repair_genesis_digest"] = digest_bytes(b"another repair")
                    else:
                        key = variant.removeprefix("bad:")
                        container = prior if key.startswith("outer_") else transition
                        key = {"outer_genesis": "genesis_digest", "outer_chain": "event_chain_digest"}.get(key, key)
                        container[key] = True
                    successor.write_text(json.dumps(current) + "\n")
                    baseline = run_summary("--execution-journal", str(successor), "--format", "json")
                    self.assertEqual(baseline.returncode, 0, baseline.stderr)
                    refused = run_summary("--execution-journal", str(successor), "--checked-repair-links")
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                    self.assertNotIn("PRIVATE_", refused.stdout + refused.stderr)

    def test_checked_repair_links_separate_record_types_commits_and_missing_prefixes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, repair, successor = [root / name for name in ("source.jsonl", "repair.jsonl", "child.jsonl")]
            cases = [
                ("authoritative", {2: {"event_type": "authoritative_validation"}}, {}, "failure", "matching_metadata",
                 "matching_metadata"),
                ("wrong_failure", {2: {"event_type": "failure_diagnosis"}}, {}, "failure", "conflicting_metadata",
                 "matching_metadata"),
                ("wrong_diagnosis", {3: {"event_type": "elapsed_checkpoint"}}, {}, "diagnosis", "conflicting_metadata",
                 "matching_metadata"),
                ("wrong_classification", {4: {"event_type": "elapsed_checkpoint"}}, {}, "classification",
                 "conflicting_metadata", "matching_metadata"),
                ("wrong_repair", {}, {6: {"event_type": "elapsed_checkpoint"}}, "repair", "conflicting_metadata",
                 "not_observed"),
                ("other_commit", {}, {6: {"evidence": {"accepted_source_head": "2" * 40}}}, "repair",
                 "matching_metadata", "conflicting_metadata"),
                ("missing_commit", {}, {6: {"evidence": {"private": "PRIVATE_IGNORED_BODY"}}}, "repair",
                 "matching_metadata", "not_observed"),
                ("null_commit", {}, {6: {"evidence": {"accepted_source_head": None}}}, "repair",
                 "matching_metadata", "not_observed"),
            ]
            for name, source_changes, repair_changes, role, expected, commit_expected in cases:
                with self.subTest(case=name):
                    source_rows, repair_rows, child = declared_checked_repair_journals(
                        source_overrides=source_changes, repair_overrides=repair_changes,
                    )
                    source.write_bytes(b"".join(source_rows))
                    repair.write_bytes(b"".join(repair_rows))
                    successor.write_text(json.dumps(child) + "\n")
                    result = run_summary("--execution-journal", str(successor), "--execution-journal", str(source),
                                         "--execution-journal", str(repair), "--checked-repair-links", "--format", "json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    link = json.loads(result.stdout)["execution_journals"]["checked_repair_links"][0]
                    self.assertEqual(link[role]["correspondence"], expected)
                    self.assertEqual(link["repair"]["commit_correspondence"], commit_expected)
                    for other in {"failure", "diagnosis", "classification", "repair"} - {role}:
                        self.assertEqual(link[other]["correspondence"], "matching_metadata")
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
            source_rows, repair_rows, child = declared_checked_repair_journals()
            successor.write_text(json.dumps(child) + "\n")
            for name, selected_source, selected_repair, expected, repair_expected, status in (
                ("unselected_source", None, repair_rows, ["source_not_supplied"] * 3, "matching_metadata", 0),
                ("unselected_repair", source_rows, None, ["matching_metadata"] * 3, "source_not_supplied", 0),
                ("short_source", source_rows[:3], repair_rows,
                 ["matching_metadata", "not_observed", "not_observed"], "matching_metadata", 0),
                ("broken_source", source_rows[:5] + [b'{"broken":\n'], repair_rows,
                 ["matching_metadata"] * 3, "matching_metadata", 1),
                ("short_repair", source_rows, repair_rows[:6], ["matching_metadata"] * 3, "not_observed", 0),
                ("broken_repair", source_rows, repair_rows + [b'{"broken":\n'],
                 ["matching_metadata"] * 3, "matching_metadata", 1),
            ):
                with self.subTest(case=name):
                    inputs = ["--execution-journal", str(successor)]
                    for path, rows in ((source, selected_source), (repair, selected_repair)):
                        if rows is not None:
                            path.write_bytes(b"".join(rows))
                            inputs += ["--execution-journal", str(path)]
                    result = run_summary(*inputs, "--checked-repair-links", "--format", "json")
                    self.assertEqual(result.returncode, status, result.stderr)
                    view = json.loads(result.stdout)["execution_journals"]
                    link = view["checked_repair_links"][0]
                    self.assertEqual([link[role]["correspondence"] for role in (
                        "failure", "diagnosis", "classification",
                    )], expected)
                    self.assertEqual(link["repair"]["correspondence"], repair_expected)
                    self.assertEqual(view["complete"], status == 0)
            source.write_bytes(b"".join(source_rows))
            repair.write_bytes(b"".join(repair_rows))
            for role in ("failure", "diagnosis", "classification", "repair"):
                for location in ("opaque", "genesis"):
                    with self.subTest(role=role, location=location):
                        current = copy.deepcopy(child)
                        prior = current["genesis"]["prior_execution"]
                        original_genesis = prior["transition"]["source_genesis_digest"]
                        value = (digest_bytes(b"unselected event") if location == "opaque"
                                 else prior["genesis_digest"] if role == "repair" else original_genesis)
                        if role == "repair":
                            prior["event_chain_digest"] = value
                        else:
                            prior["transition"][role + "_digest"] = value
                        successor.write_text(json.dumps(current) + "\n")
                        result = run_summary("--execution-journal", str(successor), "--execution-journal", str(source),
                                             "--execution-journal", str(repair), "--checked-repair-links", "--format", "json")
                        self.assertEqual(result.returncode, 0, result.stderr)
                        link = json.loads(result.stdout)["execution_journals"]["checked_repair_links"][0]
                        self.assertEqual(link[role]["correspondence"],
                                         "not_observed" if location == "opaque" else "conflicting_metadata")

    def test_checked_repair_links_do_not_treat_malformed_present_commit_as_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_rows, repair_rows, child = declared_checked_repair_journals(
                repair_overrides={6: {"evidence": {"accepted_source_head": "PRIVATE_BAD_COMMIT"}}},
            )
            paths = [root / name for name in ("child.jsonl", "source.jsonl", "repair.jsonl")]
            for path, raw in zip(paths, ((json.dumps(child) + "\n").encode(),
                                         b"".join(source_rows), b"".join(repair_rows))):
                path.write_bytes(raw)
            inputs = [value for path in paths for value in ("--execution-journal", str(path))]
            default = run_summary(*inputs, "--format", "json")
            observed = run_summary(*inputs, "--checked-repair-links", "--format", "json")
            self.assertEqual(default.returncode, 0, default.stderr)
            self.assertEqual(observed.returncode, 1, observed.stderr)
            view = json.loads(observed.stdout)["execution_journals"]
            self.assertFalse(view["complete"])
            self.assertEqual(view["journals"][2]["observed_event_count"], 5)
            self.assertEqual(view["checked_repair_links"][0]["repair"]["correspondence"], "not_observed")
            self.assertNotIn("PRIVATE_", default.stdout + observed.stdout + observed.stderr)

    def test_journal_preserves_producer_time_values_and_text_source_completeness(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for tick_base, elapsed_base in ((0, 31_536_001.0), (2**63, 0), (10**400, 0)):
                with self.subTest(tick_base=tick_base, elapsed_base=elapsed_base):
                    snapshot, rows = execution_journal(tick_base=tick_base, elapsed_base=elapsed_base)
                    state = write_json(root / "snapshot.json", snapshot)
                    journal = root / "journal.jsonl"
                    original = b"".join(rows)
                    journal.write_bytes(original)
                    for command in (ROOT_SUMMARY, SUMMARY):
                        for fmt in ("json", "text"):
                            result = run_summary(str(state), "--execution-journal", str(journal),
                                                 "--format", fmt, command=command)
                            self.assertEqual(result.returncode, 0, result.stderr)
                            if fmt == "text":
                                line = next(line for line in result.stdout.splitlines()
                                            if line.startswith("- input="))
                                fields = dict(token.split("=", 1) for token in line.split()[1:])
                                self.assertEqual(int(fields["source_lines"]), 7)
                                self.assertEqual(int(fields["source_bytes"]), len(original))
                                self.assertEqual(fields["complete_jsonl_input"], "True")
                            else:
                                observed = json.loads(result.stdout)["execution_journals"]["journals"][0]
                                latest = observed["latest_observed_event"]
                                self.assertEqual(latest["monotonic_ns"], tick_base + 6000)
                                self.assertEqual(latest["elapsed_seconds"], elapsed_base + 3)
                                self.assertTrue(observed["complete_jsonl_input"])
                                self.assertTrue(observed["complete"])

    def test_journal_broken_tails_never_resume_or_claim_complete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            snapshot, rows = execution_journal()
            state = write_json(root / "snapshot.json", snapshot)
            second = json.loads(rows[2])
            for corrupt in ("truncated", "duplicate_key", "sequence", "duplicate_id",
                            "unknown_type", "time", "hash", "json"):
                with self.subTest(corrupt=corrupt):
                    bad = copy.deepcopy(second)
                    if corrupt == "sequence":
                        bad["sequence"] = 3
                    elif corrupt == "duplicate_id":
                        bad["event_id"] = "operation:1"
                    elif corrupt == "unknown_type":
                        bad["event_type"] = "PRIVATE_UNKNOWN_EVENT"
                    elif corrupt == "time":
                        bad["monotonic_ns"] = 1000
                    elif corrupt == "hash":
                        bad["event_digest"] = "sha256:" + "f" * 64
                    raw = (json.dumps(bad, sort_keys=True, separators=(",", ":")) + "\n").encode()
                    if corrupt == "truncated":
                        raw = raw[:-4]
                    elif corrupt == "duplicate_key":
                        raw = raw.replace(b'"sequence":2', b'"sequence":2,"sequence":2')
                    elif corrupt == "json":
                        raw = b'{"private":"PRIVATE_EVIDENCE_BODY"\n'
                    journal = root / "broken.jsonl"
                    original = b"".join(rows[:2]) + raw + b"".join(rows[3:])
                    journal.write_bytes(original)
                    for fmt in ("json", "text"):
                        result = run_summary(str(state), "--execution-journal", str(journal), "--format", fmt)
                        self.assertEqual(result.returncode, 1, result.stderr)
                        self.assertNotIn("PRIVATE_", result.stdout)
                        if fmt == "text":
                            self.assertIn("complete=False", result.stdout)
                            continue
                        observed = json.loads(result.stdout)["execution_journals"]["journals"][0]
                        self.assertEqual(observed["observed_event_count"], 1)
                        self.assertFalse(observed["complete_jsonl_input"])
                        self.assertEqual(observed["latest_observed_event"]["sequence"], 1)
                        self.assertEqual(observed["source_digest"], digest_bytes(original))
                        self.assertFalse(observed["snapshot_correspondence"][0]["declared_prefix_observed"])

    def test_journal_conflicting_snapshots_sources_and_bounded_details(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            snapshot, rows = execution_journal()
            journal = root / "journal.jsonl"
            journal.write_bytes(b"".join(rows))
            snapshot["current_work"]["assessment"]["target_digest"] = "sha256:" + "c" * 64
            state = write_json(root / "snapshot.json", snapshot)
            result = run_summary(str(state), "--execution-journal", str(journal), "--format", "json")
            self.assertEqual(result.returncode, 1, result.stderr)
            related = json.loads(result.stdout)["execution_journals"]["journals"][0]["snapshot_correspondence"][0]
            self.assertFalse(related["complete_metadata_correspondence"])
            self.assertEqual(related["retained_references"][3]["correspondence"], "conflicting_metadata")
            other = root / "other.jsonl"
            other.write_bytes(rows[0])
            refused = run_summary("--execution-journal", str(journal), "--execution-journal", str(other))
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            _, many = execution_journal(30)
            journal.write_bytes(b"".join(many))
            result = run_summary("--execution-journal", str(journal), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            observed = json.loads(result.stdout)["execution_journals"]["journals"][0]
            self.assertEqual(observed["observed_event_count"], 30)
            self.assertEqual(observed["event_details_omitted"], 10)
            self.assertEqual(observed["events"][0]["sequence"], 11)
            self.assertEqual(observed["latest_observed_event"]["sequence"], 30)
            self.assertEqual(observed["event_type_counts"]["parent_review"], 5)

    def test_journal_refuses_unsafe_acquisition_genesis_and_input_bounds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, rows = execution_journal()
            journal = root / "source.jsonl"
            journal.write_bytes(b"".join(rows))
            link = root / "linked.jsonl"
            link.symlink_to(journal)
            ancestor = root / "ancestor"
            ancestor.symlink_to(root, target_is_directory=True)
            fifo = root / "fifo"
            os.mkfifo(fifo)
            for unsafe in (link, ancestor / journal.name, fifo):
                refused = run_summary("--execution-journal", str(unsafe))
                self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            for raw in (b"", b"{}\n", rows[0][:-1], b'{"record_type":"prospective_execution_journal","genesis":{}}\n'):
                journal.write_bytes(raw)
                refused = run_summary("--execution-journal", str(journal))
                self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            with journal.open("wb") as stream:
                stream.truncate(8 * 1024 * 1024 + 1)
            refused = run_summary("--execution-journal", str(journal))
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            refused = run_summary(*(["--execution-journal", str(root / "absent")] * 33))
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            self.assertIn("at most 32", refused.stderr)

    def test_billed_cost_and_derived_values_remain_not_observed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", run_manifest())
            report = json.loads(run_summary(str(manifest), "--format", "json").stdout)
            self.assertEqual(report["billed_cost"]["status"], "not_observed")
            self.assertEqual(report["billed_cost"]["totals_by_currency"], {})
            self.assertEqual(
                report["never_inferred"],
                [
                    "billed_cost",
                    "human_intervention_count",
                    "phase_durations_seconds",
                    "replan_count",
                    "wall_clock_total_seconds",
                ],
            )

    def test_explicit_billed_amount_is_reported_with_its_currency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(
                root / "manifest.json",
                run_manifest(
                    billed_cost={"status": "observed", "amount": 1.25, "currency": "USD"}
                ),
            )
            report = json.loads(run_summary(str(manifest), "--format", "json").stdout)
            self.assertEqual(report["billed_cost"]["status"], "observed")
            self.assertEqual(
                report["billed_cost"]["totals_by_currency"], {"USD": {"total": 1.25, "records": 1}}
            )

            without_currency = write_json(
                root / "bad.json",
                run_manifest("run-b", billed_cost={"status": "observed", "amount": 1.25, "currency": None}),
            )
            self.assertEqual(run_summary(str(without_currency)).returncode, 1)

    def test_report_writes_nothing_and_leaves_sources_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", run_manifest())
            state = write_json(root / "state.json", execution_state())
            before = {path.name: path.read_bytes() for path in sorted(root.iterdir())}
            result = run_summary(str(manifest), str(state), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            after = {path.name: path.read_bytes() for path in sorted(root.iterdir())}
            self.assertEqual(before, after)


    def test_text_report_shows_evidence_identity_and_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence_file = root / "events.jsonl"
            evidence_file.write_text('{"event":"PreToolUse"}\n', encoding="utf-8")
            metrics = not_observed_metrics()
            metrics["provider_output_tokens"] = {
                "status": "observed",
                "value": 42,
                "provenance": "provider",
            }
            manifest = write_json(
                root / "manifest.json",
                run_manifest(
                    metrics=metrics,
                    evidence={
                        "external_transcript": None,
                        "codex_hooks": digest_bytes(evidence_file.read_bytes()),
                    },
                ),
            )
            candidate = write_json(root / "candidate.json", candidate_manifest())
            state = write_json(root / "state.json", execution_state())
            result = run_summary(
                str(manifest), str(candidate), str(state), "--evidence", str(evidence_file)
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            text = result.stdout

            self.assertIn("## Sources", text)
            self.assertIn("## Evidence", text)
            self.assertIn("codex_hooks: verified", text)
            self.assertIn("external_transcript: not_observed", text)
            self.assertIn("root_session_identity: observed", text)
            self.assertIn("42 tokens [provenance=provider] (1/1 records observed)", text)
            self.assertIn("provider_input_tokens: not_observed (0/1 records)", text)
            self.assertIn("## Candidate runs", text)
            self.assertIn("## Execution runs", text)
            self.assertIn("source_digest=sha256:", text)

    def test_report_output_is_bounded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Enough distinct record identities that the rendered report itself
            # exceeds the 256 KiB bound even though every input is in bounds.
            paths = [
                str(write_json(root / f"m{index}.json", run_manifest("run-" + str(index) * 20000)))
                for index in range(8)
            ]
            result = run_summary(*paths, "--format", "json")
            self.assertEqual(result.returncode, 1)
            self.assertIn("output bound", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_different_currencies_are_not_merged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            usd = write_json(
                root / "usd.json",
                run_manifest(
                    "run-usd", billed_cost={"status": "observed", "amount": 2.0, "currency": "USD"}
                ),
            )
            jpy = write_json(
                root / "jpy.json",
                run_manifest(
                    "run-jpy", billed_cost={"status": "observed", "amount": 300.0, "currency": "JPY"}
                ),
            )
            plain = write_json(root / "plain.json", run_manifest("run-plain"))
            report = json.loads(run_summary(str(usd), str(jpy), str(plain), "--format", "json").stdout)
            billed = report["billed_cost"]
            self.assertEqual(
                billed["totals_by_currency"],
                {"USD": {"total": 2.0, "records": 1}, "JPY": {"total": 300.0, "records": 1}},
            )
            self.assertEqual(billed["coverage"], {"records_total": 3, "records_observed": 2, "records_not_observed": 1})

    def test_model_statements_are_reported_by_evidence_class_and_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            manifest = write_json(root / "manifest.json", payload)
            report = json.loads(
                run_summary(
                    str(manifest),
                    "--evidence",
                    str(root / "imported.jsonl"),
                    "--evidence",
                    str(root / "hooks.jsonl"),
                    "--format",
                    "json",
                ).stdout
            )
            model = report["model_evidence"]
            self.assertEqual(model["manifests_with_observations"], 1)
            self.assertEqual(model["manifests_without_observations"], 0)

            runtime = model["values_by_evidence_class"]["runtime_reported"]
            self.assertEqual(
                sorted(bucket["value"] for bucket in runtime["model"]),
                ["example-model-a", "example-model-b"],
            )
            self.assertEqual(
                sorted(bucket["value"] for bucket in runtime["reasoning_effort"]),
                ["high", "medium"],
            )
            self.assertNotIn("requested", model["values_by_evidence_class"])
            self.assertNotIn("provider_reported", model["values_by_evidence_class"])

            for statement in model["statements"]:
                self.assertIn(statement["source_kind"], {
                    "transcript_turn_context",
                    "hook_event_metadata",
                })
                self.assertIsNotNone(statement["session_digest"])
                self.assertGreaterEqual(statement["record_line"], 1)
                # A session identity alone does not separate two executions,
                # so only a turn-scoped shape confirms a comparable scope.
                self.assertEqual(
                    statement["scope_confirmed"],
                    statement["source_kind"] == "transcript_turn_context",
                )
            self.assertEqual(model["unconfirmed_scope_statements"], 2)

            self.assertEqual(
                {statement["verification"] for statement in model["statements"]},
                {"recomputed"},
            )

    def test_model_evidence_never_reattributes_run_totals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            metrics = not_observed_metrics()
            metrics["provider_output_tokens"] = {
                "status": "observed",
                "value": 900,
                "provenance": "provider",
            }
            payload = model_evidence_manifest(root)
            payload["resource_observations"]["metrics"] = metrics  # type: ignore[index]
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(str(manifest), "--format", "json")
            report = json.loads(result.stdout)

            totals = report["metrics"]["provider_output_tokens"]["totals_by_provenance"]
            self.assertEqual(totals["provider"]["total"], 900)
            self.assertEqual(totals["provider"]["records"], 1)
            self.assertEqual(
                report["model_evidence"]["attribution_unavailable"],
                [
                    "per_model_token_totals",
                    "per_model_billed_cost",
                    "per_model_completed_task_counts",
                ],
            )
            serialized = json.dumps(report["model_evidence"])
            self.assertNotIn("900", serialized)
            self.assertNotIn("tokens", serialized)

            text = run_summary(str(manifest)).stdout
            self.assertIn("A model statement names an observed model, never its resource usage.", text)
            self.assertIn("per_model_token_totals: not attributable", text)

    def test_distinct_turns_reporting_distinct_models_are_not_a_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", model_evidence_manifest(root))
            report = json.loads(run_summary(str(manifest), "--format", "json").stdout)
            self.assertEqual(report["model_evidence"]["conflicts"], [])

    def test_incompatible_statements_in_one_scope_are_reported_as_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            observations = payload["model_observations"]
            statements = observations["statements"]  # type: ignore[index]
            twin = dict(statements[2])
            twin["turn_id"] = statements[0]["turn_id"]
            twin["root_turn_id"] = statements[0]["root_turn_id"]
            twin["record_line"] = 99
            twin["source_line"] = 99
            statements.append(twin)
            manifest = write_json(root / "manifest.json", payload)
            report = json.loads(run_summary(str(manifest), "--format", "json").stdout)
            conflicts = report["model_evidence"]["conflicts"]
            self.assertEqual(len(conflicts), 1)
            self.assertEqual(conflicts[0]["kind"], "execution_scope")
            self.assertEqual(conflicts[0]["attribute"], "model")
            self.assertEqual(conflicts[0]["evidence_class"], "runtime_reported")
            self.assertEqual(conflicts[0]["values"], ["example-model-a", "example-model-b"])

    def test_summary_is_verified_by_recomputing_the_supplied_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = model_evidence_manifest(root)
            evidence = ["--evidence", str(root / "imported.jsonl"),
                        "--evidence", str(root / "hooks.jsonl")]

            def forged(mutate) -> None:
                payload = json.loads(json.dumps(base))
                mutate(payload["model_observations"])
                manifest = write_json(root / "bad.json", payload)
                result = run_summary(str(manifest), *evidence)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("does not reproduce the summary", result.stderr)

            def forge_value(observations: dict) -> None:
                for statement in observations["statements"]:
                    if statement["source"] == "external_transcript":
                        statement["value"] = "forged-model"
                        return

            def omit_evidence(observations: dict) -> None:
                observations["statements"] = [
                    statement
                    for statement in observations["statements"]
                    if statement["source"] != "external_transcript"
                ]

            def inflate_count(observations: dict) -> None:
                observations["coverage"]["external_transcript"]["records_scanned"] = 99

            def forge_scope(observations: dict) -> None:
                for statement in observations["statements"]:
                    if statement["source"] == "external_transcript":
                        statement["turn_id"] = "turn-forged"
                        return

            def forge_identity_count(observations: dict) -> None:
                observations["identity_counts"]["turn_ids"] = 99

            def forge_diagnostic(observations: dict) -> None:
                observations["diagnostics"] = ["source_too_large"]

            def forge_truncation(observations: dict) -> None:
                observations["truncated"] = True

            def forge_provider(observations: dict) -> None:
                observations["provider_context"]["model_provider"] = {
                    "status": "observed",
                    "values": ["forged-provider"],
                }

            forged(forge_value)
            forged(omit_evidence)
            forged(inflate_count)
            forged(forge_scope)
            forged(forge_identity_count)
            forged(forge_diagnostic)
            forged(forge_truncation)
            forged(forge_provider)

            manifest = write_json(root / "good.json", base)
            result = run_summary(str(manifest), *evidence, "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            model = json.loads(result.stdout)["model_evidence"]
            self.assertTrue(model["statements"])
            self.assertEqual(
                {item["verification"] for item in model["statements"]}, {"recomputed"}
            )

    def test_partial_evidence_verifies_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            payload["model_observations"]["provider_context"]["model_provider"] = {
                "status": "observed",
                "values": ["forged-provider"],
            }
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(
                str(manifest), "--evidence", str(root / "hooks.jsonl"), "--format", "json"
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            model = json.loads(result.stdout)["model_evidence"]
            # One supplied source cannot check a summary derived from both, so
            # nothing in this manifest may be presented as recomputed.
            self.assertEqual(
                {statement["verification"] for statement in model["statements"]},
                {"declared_only"},
            )
            self.assertEqual(
                {entry["verification"] for entry in model["coverage"]}, {"declared_only"}
            )

    def test_producer_truncated_summary_still_recomputes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            helper = load_manifest_helper()
            records = []
            for index in range(1, 40):
                observation = helper.build_model_observation(
                    "transcript_turn_context",
                    runtime_model=f"example-model-{index}",
                    runtime_effort="medium",
                    session_id="session-parent",
                    turn_id=f"turn-{index}",
                )
                records.append(
                    {
                        "kind": "transcript",
                        "metadata": {
                            "source_type": "turn_context",
                            "source_line": index,
                            "model_observation": observation,
                        },
                    }
                )
            (root / "imported.jsonl").write_text(
                "\n".join(json.dumps(record) for record in records) + "\n", encoding="utf-8"
            )
            observations = build_model_observations(root, transcript="imported.jsonl")
            # The producer bounds its own output; the reader must accept that
            # bounded output rather than reimplement the bound and reject it.
            self.assertTrue(observations["truncated"])
            self.assertIn("statements_truncated", observations["diagnostics"])
            payload = run_manifest("run-trunc")
            payload["model_observations"] = observations
            payload["transcript_log"] = "imported.jsonl"
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(
                str(manifest), "--evidence", str(root / "imported.jsonl"), "--format", "json"
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            model = json.loads(result.stdout)["model_evidence"]
            self.assertEqual(
                {statement["verification"] for statement in model["statements"]}, {"recomputed"}
            )
            self.assertTrue(model["diagnostics"][0]["truncated"])

    def test_unrescannable_evidence_is_rejected_without_a_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            hostile = root / "imported.jsonl"
            body = '{"n": ' + "9" * 6000 + "}\n"
            hostile.write_text(body, encoding="utf-8")
            observations = payload["model_observations"]
            observations["evidence_digests"]["external_transcript"] = digest_bytes(
                body.encode("utf-8")
            )
            observations["statements"] = [
                statement
                for statement in observations["statements"]
                if statement["source"] != "external_transcript"
            ]
            observations["coverage"]["external_transcript"] = {
                "status": "present",
                "records_scanned": 1,
                "records_with_model_observation": 0,
            }
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(
                str(manifest),
                "--evidence",
                str(hostile),
                "--evidence",
                str(root / "hooks.jsonl"),
            )
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertNotIn("Traceback", result.stderr)

    def test_source_kind_must_match_the_file_that_can_hold_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            statements = payload["model_observations"]["statements"]
            forged = dict(statements[0])
            self.assertEqual(forged["source"], "external_transcript")
            forged["source"] = "codex_hooks"
            statements.append(forged)
            manifest = write_json(root / "bad.json", payload)
            result = run_summary(str(manifest))
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("cannot hold it", result.stderr)

    def test_unsupplied_source_is_never_called_recomputed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", model_evidence_manifest(root))
            report = json.loads(run_summary(str(manifest), "--format", "json").stdout)
            model = report["model_evidence"]
            self.assertEqual(
                {statement["verification"] for statement in model["statements"]},
                {"declared_only"},
            )
            self.assertEqual(
                {entry["verification"] for entry in model["coverage"]}, {"declared_only"}
            )

    def test_stored_value_must_satisfy_every_producer_refusal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = model_evidence_manifest(root)
            for bad in ("ghp_" + "a" * 20, " padded-model", "model\u0007bell", "[REDACTED]"):
                payload = json.loads(json.dumps(base))
                payload["model_observations"]["statements"][0]["value"] = bad
                manifest = write_json(root / "bad.json", payload)
                result = run_summary(str(manifest))
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertNotIn(bad, result.stdout)

    def test_undecodable_report_text_is_rejected_without_a_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            payload["model_observations"]["statements"][0]["value"] = "model-\ud800"
            manifest = root / "bad.json"
            manifest.write_text(
                json.dumps(payload).replace("\\\\ud800", "\\ud800"), encoding="utf-8"
            )
            result = run_summary(str(manifest))
            self.assertEqual(result.returncode, 1)
            self.assertNotIn("Traceback", result.stderr)

    def test_contradictory_scope_for_one_record_is_kept_and_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = model_evidence_manifest(root, "run-a")
            second = json.loads(json.dumps(first))
            second["run_id"] = "run-b"
            for statement in second["model_observations"]["statements"]:
                if statement["source"] == "external_transcript":
                    statement["turn_id"] = "turn-other"
                    statement["root_turn_id"] = "turn-other"
                    break
            paths = [
                str(write_json(root / "a.json", first)),
                str(write_json(root / "b.json", second)),
            ]
            report = json.loads(run_summary(*paths, "--format", "json").stdout)
            model = report["model_evidence"]
            turns = {
                statement["turn_id"]
                for statement in model["statements"]
                if statement["source"] == "external_transcript"
                and statement["record_line"] == 2
                and statement["attribute"] == "model"
            }
            self.assertEqual(turns, {"turn-1", "turn-other"})
            self.assertIn(
                "record_position", [conflict["kind"] for conflict in model["conflicts"]]
            )

    def test_source_line_cannot_hide_a_record_position_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            statements = payload["model_observations"]["statements"]
            twin = dict(statements[0])
            twin["value"] = "example-model-forged"
            twin["source_line"] = 999
            twin["turn_id"] = None
            twin["root_turn_id"] = None
            statements.append(twin)
            manifest = write_json(root / "manifest.json", payload)
            report = json.loads(run_summary(str(manifest), "--format", "json").stdout)
            self.assertIn(
                "record_position",
                [conflict["kind"] for conflict in report["model_evidence"]["conflicts"]],
            )

    def test_session_only_shape_never_confirms_an_execution_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", model_evidence_manifest(root))
            report = json.loads(run_summary(str(manifest), "--format", "json").stdout)
            model = report["model_evidence"]
            hooks = [
                statement
                for statement in model["statements"]
                if statement["source_kind"] == "hook_event_metadata"
            ]
            self.assertTrue(hooks)
            for statement in hooks:
                self.assertIsNotNone(statement["session_digest"])
                self.assertFalse(statement["scope_confirmed"])
            self.assertEqual(model["unconfirmed_scope_statements"], len(hooks))

    def test_statement_cannot_claim_an_unobservable_evidence_class(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = model_evidence_manifest(root)
            for source, source_kind, evidence_class in (
                ("external_transcript", "transcript_turn_context", "provider_reported"),
                ("external_transcript", "transcript_turn_context", "requested"),
                ("codex_hooks", "hook_event_metadata", "provider_reported"),
                ("external_transcript", "transcript_session_meta", "runtime_reported"),
            ):
                payload = json.loads(json.dumps(base))
                statements = payload["model_observations"]["statements"]
                forged = dict(statements[0])
                forged["source"] = source
                forged["source_kind"] = source_kind
                forged["evidence_class"] = evidence_class
                if source_kind != "transcript_turn_context":
                    forged["turn_id"] = None
                    forged["root_turn_id"] = None
                statements.append(forged)
                manifest = write_json(root / "bad.json", payload)
                result = run_summary(str(manifest))
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("cannot observe", result.stderr)

    def test_two_sources_disagreeing_about_one_turn_are_a_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = model_evidence_manifest(root, "run-a")
            other = root / "other"
            other.mkdir()
            write_model_evidence_imported_log(other / "imported.jsonl")
            (other / "imported.jsonl").write_text(
                (other / "imported.jsonl")
                .read_text(encoding="utf-8")
                .replace("example-model-a", "example-model-q"),
                encoding="utf-8",
            )
            second = run_manifest("run-b")
            second["model_observations"] = build_model_observations(
                other, transcript="imported.jsonl", hook_log=None
            )
            paths = [
                str(write_json(root / "a.json", first)),
                str(write_json(root / "b.json", second)),
            ]
            report = json.loads(run_summary(*paths, "--format", "json").stdout)
            conflicts = report["model_evidence"]["conflicts"]
            kinds = {conflict["kind"] for conflict in conflicts}
            self.assertEqual(kinds, {"execution_scope"})
            for conflict in conflicts:
                self.assertIsNotNone(conflict["turn_id"])
                self.assertEqual(len(conflict["records"]), 2)

    def test_one_record_position_cannot_hold_two_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            statements = payload["model_observations"]["statements"]  # type: ignore[index]
            twin = dict(statements[0])
            twin["value"] = "example-model-forged"
            statements.append(twin)
            manifest = write_json(root / "manifest.json", payload)
            report = json.loads(run_summary(str(manifest), "--format", "json").stdout)
            kinds = [conflict["kind"] for conflict in report["model_evidence"]["conflicts"]]
            self.assertIn("record_position", kinds)

    def test_same_record_seen_through_two_manifests_is_counted_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = model_evidence_manifest(root, "run-a")
            second = run_manifest("run-b")
            second["model_observations"] = first["model_observations"]
            manifests = [
                str(write_json(root / "a.json", first)),
                str(write_json(root / "b.json", second)),
            ]
            report = json.loads(run_summary(*manifests, "--format", "json").stdout)
            model = report["model_evidence"]
            self.assertEqual(model["manifests_with_observations"], 2)
            self.assertEqual(len(model["statements"]), 6)
            for statement in model["statements"]:
                self.assertEqual(statement["run_ids"], ["run-a", "run-b"])
            for bucket in model["values_by_evidence_class"]["runtime_reported"]["model"]:
                if bucket["value"] == "example-model-a":
                    self.assertEqual(bucket["statement_count"], 3)
            self.assertEqual(model["conflicts"], [])

    def test_manifest_without_model_observations_stays_valid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", run_manifest())
            result = run_summary(str(manifest), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            model = json.loads(result.stdout)["model_evidence"]
            self.assertEqual(model["manifests_with_observations"], 0)
            self.assertEqual(model["manifests_without_observations"], 1)
            self.assertEqual(model["statements"], [])
            self.assertEqual(model["coverage"], [])
            text = run_summary(str(manifest)).stdout
            self.assertIn("no supplied run manifest carries model observations", text)

    def test_statement_without_its_source_digest_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            payload["model_observations"]["evidence_digests"]["codex_hooks"] = None  # type: ignore[index]
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(str(manifest))
            self.assertEqual(result.returncode, 1)
            self.assertIn("no evidence digest", result.stderr)

    def test_session_scoped_source_cannot_claim_a_turn(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            statements = payload["model_observations"]["statements"]  # type: ignore[index]
            forged = dict(statements[4])
            self.assertEqual(forged["source_kind"], "hook_event_metadata")
            forged["turn_id"] = "turn-1"
            statements.append(forged)
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(str(manifest))
            self.assertEqual(result.returncode, 1)
            self.assertIn("cannot establish", result.stderr)

    def test_model_observation_shape_and_bounds_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = model_evidence_manifest(root)

            def rejected(mutate, expected: str) -> None:
                payload = json.loads(json.dumps(base))
                mutate(payload["model_observations"])
                manifest = write_json(root / "bad.json", payload)
                result = run_summary(str(manifest))
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(expected, result.stderr)

            def set_schema(observations: dict) -> None:
                observations["schema_version"] = 2

            def add_field(observations: dict) -> None:
                observations["extra"] = True

            def bad_class(observations: dict) -> None:
                observations["statements"][0]["evidence_class"] = "guessed"

            def bad_kind(observations: dict) -> None:
                observations["statements"][0]["source_kind"] = "inferred_from_text"

            def long_value(observations: dict) -> None:
                observations["statements"][0]["value"] = "m" * 129

            def bad_digest(observations: dict) -> None:
                observations["statements"][0]["session_digest"] = "sha256:zz"

            def bad_diagnostic(observations: dict) -> None:
                observations["diagnostics"] = ["guessed_from_usage"]

            def unbounded_statements(observations: dict) -> None:
                observations["statements"] = [observations["statements"][0]] * 65

            def empty_provider(observations: dict) -> None:
                observations["provider_context"]["cli_version"] = {
                    "status": "observed",
                    "values": [],
                }

            rejected(set_schema, "unsupported model observation schema version")
            rejected(add_field, "unsupported field set")
            rejected(bad_class, "unsupported evidence class")
            rejected(bad_kind, "unsupported source kind")
            rejected(long_value, "bounded non-empty value")
            rejected(bad_digest, "model session digest")
            rejected(bad_diagnostic, "unsupported code")
            rejected(unbounded_statements, "bounded list")
            rejected(empty_provider, "requires a value")

    def test_model_evidence_matches_between_wrapper_and_generated_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", model_evidence_manifest(root))
            evidence = str(root / "imported.jsonl")
            direct = run_summary(str(manifest), "--evidence", evidence, "--format", "json")
            wrapped = run_summary(
                str(manifest), "--evidence", evidence, "--format", "json", command=ROOT_SUMMARY
            )
            self.assertEqual(direct.returncode, 0, direct.stderr)
            self.assertEqual(wrapped.returncode, 0, wrapped.stderr)
            self.assertEqual(direct.stdout, wrapped.stdout)
            self.assertNotEqual(json.loads(direct.stdout)["model_evidence"]["statements"], [])

    def test_summary_omitting_a_declared_source_never_verifies(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # The summary covers only the transcript, but the manifest declares
            # a hook log too, so the producer would have read both.
            payload = model_evidence_manifest(root, hook_log=None)
            write_model_evidence_hook_log(root / "hooks.jsonl")
            payload["hook_event_log"] = "hooks.jsonl"
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(
                str(manifest), "--evidence", str(root / "imported.jsonl"), "--format", "json"
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            model = json.loads(result.stdout)["model_evidence"]
            self.assertTrue(model["statements"])
            self.assertEqual(
                {statement["verification"] for statement in model["statements"]},
                {"declared_only"},
            )

    def test_producer_recorded_unreadable_source_is_unverified_not_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root, hook_log=None)
            # The manifest declares a hook log the producer could not read, so
            # its digest is absent and no bytes exist to rebuild it from.
            payload["hook_event_log"] = "missing.jsonl"
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(
                str(manifest), "--evidence", str(root / "imported.jsonl"), "--format", "json"
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            model = json.loads(result.stdout)["model_evidence"]
            # Absence belongs to the coverage status, not to the verification
            # label, which states only what this manifest was checked against.
            self.assertEqual(
                {entry["verification"] for entry in model["coverage"]}, {"declared_only"}
            )
            self.assertEqual(
                {entry["source"]: entry["status"] for entry in model["coverage"]},
                {"external_transcript": "present", "codex_hooks": "missing"},
            )

    def test_coverage_of_an_undeclared_source_still_reports_the_manifest_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root, hook_log=None)
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(
                str(manifest), "--evidence", str(root / "imported.jsonl"), "--format", "json"
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            model = json.loads(result.stdout)["model_evidence"]
            self.assertEqual(
                {entry["verification"] for entry in model["coverage"]}, {"recomputed"}
            )
            absent = [
                entry for entry in model["coverage"] if entry["source"] == "codex_hooks"
            ]
            self.assertEqual([entry["digest"] for entry in absent], [None])

    def test_unrepresentable_number_fails_without_a_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = run_manifest()
            payload["resource_observations"]["billed_cost"] = {
                "status": "observed",
                "amount": 10 ** 4000,
                "currency": "USD",
            }
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(str(manifest))
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("outside the supported bound", result.stderr)

    def test_aliased_source_paths_with_different_digests_never_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            # One file cannot hold two different sets of bytes, so a manifest
            # naming one path for both sources with two digests is unverifiable.
            payload["hook_event_log"] = "imported.jsonl"
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(
                str(manifest),
                "--evidence",
                str(root / "imported.jsonl"),
                "--evidence",
                str(root / "hooks.jsonl"),
                "--format",
                "json",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            model = json.loads(result.stdout)["model_evidence"]
            self.assertEqual(
                {statement["verification"] for statement in model["statements"]},
                {"declared_only"},
            )

    def test_text_report_names_the_record_behind_each_statement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", model_evidence_manifest(root))
            result = run_summary(
                str(manifest),
                "--evidence",
                str(root / "imported.jsonl"),
                "--evidence",
                str(root / "hooks.jsonl"),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            json_result = run_summary(
                str(manifest),
                "--evidence",
                str(root / "imported.jsonl"),
                "--evidence",
                str(root / "hooks.jsonl"),
                "--format",
                "json",
            )
            statements = json.loads(json_result.stdout)["model_evidence"]["statements"]
            self.assertTrue(statements)
            for statement in statements:
                # The default format has to let a reader reach the record, not
                # only the aggregate.
                self.assertIn(statement["source_digest"], result.stdout)
                self.assertIn(f"record {statement['record_line']} ", result.stdout)
                self.assertIn(f"{statement['run_ids'][0]}:", result.stdout)

    def test_unrenderable_aggregate_fails_without_a_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = []
            for index, run_id in enumerate(("run-a", "run-b")):
                metrics = not_observed_metrics()
                metrics["provider_input_tokens"] = {
                    "status": "observed",
                    "value": 5 * 10 ** 4299,
                    "provenance": "provider",
                }
                paths.append(
                    str(write_json(root / f"m{index}.json", run_manifest(metrics=metrics, run_id=run_id)))
                )
            result = run_summary(*paths)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("could not be rendered", result.stderr)

    def test_report_is_written_regardless_of_the_stdout_encoding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", run_manifest("run-\u00e9"))
            environment = dict(os.environ, PYTHONIOENCODING="ascii")
            result = subprocess.run(
                [sys.executable, str(SUMMARY), str(manifest)],
                capture_output=True,
                check=False,
                env=environment,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("run-\u00e9".encode("utf-8"), result.stdout)

    def test_deeply_nested_manifest_fails_without_a_traceback(self) -> None:
        """Reject the non-object even if JSON decoding supports this depth."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "manifest.json"
            manifest.write_text("[" * 40000 + "]" * 40000, encoding="utf-8")
            result = run_summary(str(manifest))
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)

    def test_oversized_integer_in_a_manifest_fails_without_a_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "manifest.json"
            manifest.write_text('{"run_id": ' + "9" * 5001 + "}", encoding="utf-8")
            result = run_summary(str(manifest))
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("not valid UTF-8 JSON", result.stderr)

    def test_line_separator_in_a_model_value_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            payload["model_observations"]["statements"][0]["value"] = (
                "example-model\u2028- forged: recomputed"
            )
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(str(manifest))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("cannot be reported", result.stderr)
            self.assertNotIn("forged", result.stdout)

    def test_model_evidence_report_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_json(root / "manifest.json", model_evidence_manifest(root))
            before = {path.name: path.read_bytes() for path in sorted(root.iterdir())}
            result = run_summary(
                str(root / "manifest.json"),
                "--evidence",
                str(root / "imported.jsonl"),
                "--evidence",
                str(root / "hooks.jsonl"),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            # A report that reads the evidence and still leaves every byte in
            # place is the claim under test, so the reading has to be real.
            self.assertIn("## Model evidence", result.stdout)
            self.assertIn("recomputed", result.stdout)
            after = {path.name: path.read_bytes() for path in sorted(root.iterdir())}
            self.assertEqual(before, after)

    def test_documentation_describes_model_evidence_reporting(self) -> None:
        for spec in (
            ROOT / "docs/agent/SPEC_AGENT_LOGGING.md",
            ROOT / "template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md",
        ):
            text = spec.read_text(encoding="utf-8")
            self.assertIn("model_evidence", text)
            self.assertIn("per_model_token_totals", text)
            # The specification has to carry the claims the reader enforces,
            # not merely mention the section name.
            self.assertIn("all or nothing", text)
            self.assertIn("Rebuild from the bytes whose digest was verified", text)
            self.assertIn("Label every reported model component", text)
            self.assertIn("by type as well as by value", text)
            self.assertIn("never certifies", text)
            self.assertIn("bidirectional override", text)

    def test_every_model_component_carries_a_verification_label(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = write_json(root / "manifest.json", model_evidence_manifest(root))
            result = run_summary(str(manifest), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            model = json.loads(result.stdout)["model_evidence"]
            for section in ("coverage", "statements", "provider_context",
                            "diagnostics", "identity_counts"):
                self.assertTrue(model[section], section)
                for entry in model[section]:
                    self.assertIn("verification", entry, section)
                    self.assertEqual(entry["verification"], "declared_only", section)

    def test_verification_does_not_depend_on_manifest_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Both manifests report the same transcript bytes, so they share
            # statements, but only one of them is fully supplied here.
            full = write_json(
                root / "full.json", model_evidence_manifest(root, "run-full")
            )
            partial = write_json(
                root / "partial.json",
                model_evidence_manifest(root, "run-partial", hook_log=None),
            )
            evidence = ["--evidence", str(root / "imported.jsonl")]
            first = run_summary(str(full), str(partial), *evidence, "--format", "json")
            second = run_summary(str(partial), str(full), *evidence, "--format", "json")
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(second.returncode, 0, second.stderr)
            statements = json.loads(first.stdout)["model_evidence"]["statements"]
            self.assertEqual(
                statements, json.loads(second.stdout)["model_evidence"]["statements"]
            )
            shared = [item for item in statements if len(item["runs"]) > 1]
            self.assertTrue(shared)
            for item in shared:
                self.assertEqual(item["verification"], "recomputed")
                self.assertEqual(
                    {run["run_id"]: run["verification"] for run in item["runs"]},
                    {"run-full": "declared_only", "run-partial": "recomputed"},
                )

    def test_same_digest_declared_for_both_sources_is_reported_consistently(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            digests = payload["model_observations"]["evidence_digests"]
            digests["codex_hooks"] = digests["external_transcript"]
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(
                str(manifest), "--evidence", str(root / "imported.jsonl"), "--format", "json"
            )
            # One file cannot be both declared sources, so the rebuild must not
            # reproduce the summary and the report must refuse it.
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("model observations", result.stderr)

    def test_format_character_in_a_model_value_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            statement = payload["model_observations"]["statements"][0]
            statement["value"] = "example-model\u202egnol"
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(str(manifest), "--format", "json")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("cannot be reported", result.stderr)

    def test_newline_in_a_run_id_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            payload["run_id"] = "run-a\n- forged: line"
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(str(manifest))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("cannot be reported", result.stderr)

    def test_boolean_declared_for_a_count_is_not_an_exact_match(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = model_evidence_manifest(root)
            counts = payload["model_observations"]["identity_counts"]
            self.assertEqual(counts["turn_ids"], 2)
            counts["turn_ids"] = 2.0
            manifest = write_json(root / "manifest.json", payload)
            result = run_summary(
                str(manifest),
                "--evidence",
                str(root / "imported.jsonl"),
                "--evidence",
                str(root / "hooks.jsonl"),
                "--format",
                "json",
            )
            self.assertNotEqual(result.returncode, 0)

    def test_omp_actual_root_consumer_preserves_units_overlap_and_private_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = write_omp(Path(tmp) / "source.jsonl", omp_records())
            result = run_summary("--omp-session", str(source), "--format", "json", command=ROOT_SUMMARY)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)["omp_sessions"]
            row = report["sessions"][0]
            self.assertEqual(row["source_digest"], digest_bytes(source.read_bytes()))
            self.assertEqual(row["reported_response_duration"]["sum"], 20.0)
            self.assertEqual(row["reported_ttft"]["sum"], 3.0)
            self.assertEqual(row["tool_request_reply_duration"]["sum"], 4.0)
            self.assertEqual(row["timing"]["recorded_interval_sum"], 24.0)
            self.assertEqual(row["timing"]["recorded_interval_union"], 15.0)
            self.assertEqual(row["timing"]["wall_span"], 15.0)
            self.assertEqual(row["timing"]["uncovered_recorded_span"], 0.0)
            self.assertEqual(row["slow_tool_replies"][0]["request_line"], 4)
            self.assertEqual(row["slow_tool_replies"][0]["reply_line"], 5)
            self.assertEqual(row["last_recorded_activity"]["line"], 5)
            self.assertEqual(report["authority"], "advisory_only")
            self.assertEqual(report["workflow_acceptance"], "not_observed")
            for value in ("PRIVATE_BODY_SENTINEL", "PRIVATE_CREDENTIAL_SENTINEL",
                          "PRIVATE_ARGUMENT_SENTINEL", "PRIVATE_TOOL_BODY_SENTINEL"):
                self.assertNotIn(value, result.stdout + result.stderr)

    def test_omp_duplicate_inputs_and_parallel_sessions_do_not_inflate_union(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = write_omp(root / "a.jsonl", omp_records())
            second = write_omp(root / "b.jsonl", omp_records("session-b"))
            result = run_summary("--omp-session", str(first), "--omp-session", str(first),
                                 "--omp-session", str(second), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)["omp_sessions"]
            self.assertEqual([row["status"] for row in report["inputs"]],
                             ["included", "duplicate_ignored", "included"])
            self.assertEqual(report["recorded_interval_sum_seconds"], 48.0)
            self.assertEqual(report["recorded_interval_union_seconds"], 15.0)
            changed = omp_records()
            changed[1]["message"]["duration"] = 9000
            conflict = write_omp(root / "conflict.jsonl", changed)
            refused = run_summary("--omp-session", str(first), "--omp-session", str(conflict))
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(refused.stdout, "")

    def test_omp_duplicate_record_and_conflicting_identity_are_distinct(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            records = omp_records()
            same = write_omp(root / "same.jsonl", records + [records[1]])
            result = run_summary("--omp-session", str(same), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            row = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
            self.assertEqual(row["duplicate_records_ignored"], 1)
            self.assertEqual(row["model_responses"], 2)
            self.assertEqual(row["reported_response_duration"]["sum"], 20.0)
            altered = json.loads(json.dumps(records[1]))
            altered["message"]["duration"] = 5000
            different = write_omp(root / "different.jsonl", records + [altered])
            result = run_summary("--omp-session", str(different), "--format", "json")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def test_omp_missing_and_malformed_timing_remain_unknown_not_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            records = omp_records()[:2]
            message = records[1]["message"]
            message.update(timestamp=None, completedAt=None, duration=True, ttft=None,
                           stopReason={"private": "PRIVATE_UNKNOWN_SENTINEL"},
                           errorId=True, errorMessage="PRIVATE_FAILURE_SENTINEL")
            source = write_omp(Path(tmp) / "unknown.jsonl", records)
            result = run_summary("--omp-session", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            row = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
            self.assertEqual(row["reported_response_duration"]["not_observed"], 1)
            self.assertIsNone(row["reported_response_duration"]["sum"])
            self.assertIsNone(row["reported_ttft"]["sum"])
            self.assertIsNone(row["timing"]["recorded_interval_union"])
            self.assertNotIn("PRIVATE_UNKNOWN_SENTINEL", result.stdout + result.stderr)
            self.assertNotIn("PRIVATE_FAILURE_SENTINEL", result.stdout + result.stderr)

    def test_omp_retains_recovered_failure_and_missing_tool_reply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            records = omp_records()[:-1]
            records[1]["message"].update(stopReason="error", errorId=135168,
                errorMessage="PRIVATE_SERVER_DETAILS_SENTINEL",
                retryRecovery={"kind": "auto-retry", "status": "recovered",
                               "attempt": 1, "recoveredAt": 16_000,
                               "note": "PRIVATE_RECOVERY_SENTINEL"})
            records[3]["data"]["toolName"] = ["PRIVATE_TOOL_SENTINEL"]
            source = write_omp(Path(tmp) / "incomplete.jsonl", records)
            result = run_summary("--omp-session", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            row = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
            self.assertEqual(row["incomplete_tool_pairs"], 1)
            self.assertEqual(row["tool_request_reply_duration"]["not_observed"], 1)
            self.assertIsNone(row["tool_request_reply_duration"]["sum"])
            error = row["retained_errors"][0]
            self.assertEqual(error["recorded_error_id"], 135168)
            self.assertEqual(error["service_error_category"], "not_observed")
            self.assertEqual(error["reported_recovery"]["status"], "recovered")
            self.assertEqual(error["reported_recovery"]["attempt"], 1)
            self.assertEqual(row["retained_error_count"], 1)
            for sentinel in ("PRIVATE_SERVER_DETAILS_SENTINEL", "PRIVATE_RECOVERY_SENTINEL",
                             "PRIVATE_TOOL_SENTINEL"):
                self.assertNotIn(sentinel, result.stdout + result.stderr)

    def test_omp_invalid_or_truncated_records_never_return_success(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = write_omp(root / "broken.jsonl", omp_records())
            clean = source.read_bytes()
            for tail in (b'{"message":', b'{"type":"message","type":"session"}\n',
                         b'{"type":"message","timestamp":NaN}\n', b'\xff\n',
                         b'{"type":"message"}'):
                with self.subTest(tail=tail):
                    source.write_bytes(clean + tail)
                    result = run_summary("--omp-session", str(source), "--format", "json")
                    self.assertNotEqual(result.returncode, 0)
                    report = json.loads(result.stdout)["omp_sessions"]
                    self.assertFalse(report["complete_jsonl_inputs"])
                    self.assertEqual(report["sessions"][0]["parse_status"], "incomplete")
                    self.assertEqual(report["sessions"][0]["reported_response_duration"]["sum"], 20.0)
                    self.assertEqual(report["workflow_acceptance"], "not_observed")

    def test_omp_refuses_unsupported_header_and_symlinked_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = write_omp(root / "log.jsonl", omp_records())
            linked = root / "linked.jsonl"
            linked.symlink_to(source)
            self.assertNotEqual(run_summary("--omp-session", str(linked)).returncode, 0)
            records = omp_records()
            records[0]["version"] = 4
            source = write_omp(source, records)
            result = run_summary("--omp-session", str(source))
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def test_omp_extension_keeps_manifest_resource_values_and_text_references(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = write_omp(root / "log.jsonl", omp_records())
            metrics = not_observed_metrics()
            metrics["provider_input_tokens"] = {"status": "observed", "value": 123,
                                                "provenance": "provider"}
            manifest = write_json(root / "manifest.json", run_manifest(metrics=metrics))
            result = run_summary(str(manifest), "--omp-session", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            provider = report["metrics"]["provider_input_tokens"]["totals_by_provenance"]["provider"]
            self.assertEqual(provider["total"], 123)
            self.assertEqual(provider["records"], 1)
            self.assertIn("provider_tokens", report["omp_sessions"]["sessions"][0]["not_observed"])
            text = run_summary("--omp-session", str(source), "--format", "text")
            self.assertEqual(text.returncode, 0, text.stderr)
            self.assertIn(digest_bytes(source.read_bytes()), text.stdout)
            self.assertIn('"request_line": 4', text.stdout)
            self.assertIn('"reply_line": 5', text.stdout)
            self.assertNotIn("PRIVATE_BODY_SENTINEL", text.stdout)

    def test_omp_installed_consumer_preserves_project_owned_skill_collision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            shutil.copy2(ROOT / "copier.yml", source / "copier.yml")
            shutil.copytree(
                ROOT / "template", source / "template",
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
            (source / "scripts").mkdir()
            for task_script in ("update_agent_model_profiles.py", "normalize_generated_modes.py"):
                shutil.copy2(
                    ROOT / "scripts" / task_script,
                    source / "scripts" / task_script,
                )
            log = write_omp(root / "session.jsonl", omp_records())
            existing = root / "existing"
            bridge = existing / ".agents/skills/inspect-agent-session/SKILL.md"
            bridge.parent.mkdir(parents=True)
            project_skill = b"project-owned skill: preserve exact bytes\n"
            bridge.write_bytes(project_skill)

            for destination in (root / "fresh", existing):
                with self.subTest(project_skill_exists=destination == existing):
                    copied = subprocess.run(
                        [sys.executable, "-m", "copier", "copy", "--defaults",
                         "--trust", "--overwrite", "-d", "primary_language=docs",
                         str(source), str(destination)],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(copied.returncode, 0, copied.stderr)
                    installed = destination / ".project-agent-workflow/scripts/summarize-agent-run.py"
                    result = run_summary(
                        "--omp-session", str(log), "--format", "json", command=installed,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    observed = json.loads(result.stdout)["omp_sessions"]
                    self.assertEqual(observed["sessions"][0]["model_responses"], 2)
                    self.assertEqual(observed["recorded_interval_union_seconds"], 15.0)
                    self.assertEqual(observed["inputs"][0]["source_digest"], digest_bytes(log.read_bytes()))
                    self.assertNotIn("PRIVATE_BODY_SENTINEL", result.stdout)
                    self.assertNotIn("PRIVATE_CREDENTIAL_SENTINEL", result.stdout)
            self.assertEqual(bridge.read_bytes(), project_skill)


    def test_omp_unknown_outcome_does_not_inflate_observed_failures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            records = omp_records()[:3]
            records[1]["message"].pop("stopReason")
            records[2]["message"]["stopReason"] = "error"
            source = write_omp(Path(tmp) / "outcomes.jsonl", records)
            result = run_summary("--omp-session", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            observed = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
            self.assertEqual(observed["retained_error_count"], 1)
            self.assertEqual(observed["retained_errors"][0]["outcome"], "error")
            self.assertEqual(observed["model_outcome_not_observed"], 1)
            self.assertEqual(observed["model_responses"], 2)

    def test_omp_requires_header_before_observations_and_bound_record_identities(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            header, response = omp_records()[:2]
            missing = copy.deepcopy(response)
            missing.pop("id")
            blank = copy.deepcopy(response)
            blank["id"] = ""
            whitespace = copy.deepcopy(response)
            whitespace["id"] = " \t"
            numeric = copy.deepcopy(response)
            numeric["id"] = 17
            for label, records in (
                ("late-header", [response, header]),
                ("missing-identities", [header, missing, copy.deepcopy(missing)]),
                ("blank-identity", [header, blank]),
                ("whitespace-identity", [header, whitespace]),
                ("nonstring-identity", [header, numeric]),
            ):
                with self.subTest(boundary=label):
                    source = write_omp(Path(tmp) / f"{label}.jsonl", records)
                    result = run_summary("--omp-session", str(source), "--format", "json")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")
                    self.assertNotIn("Traceback", result.stderr)

    def test_omp_default_text_reports_each_omitted_reference_category(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            records = [omp_records()[0]]
            for index in range(25):
                model = copy.deepcopy(omp_records()[1])
                model["id"] = f"model-{index}"
                model["message"]["stopReason"] = "error"
                records.extend([
                    model,
                    {"type": "custom", "id": f"start-{index}", "timestamp": 100000 + index * 1000,
                     "customType": "tool_execution_start",
                     "data": {"toolCallId": f"call-{index}", "startedAt": 100000 + index * 1000,
                              "toolName": "read"}},
                    {"type": "message", "id": f"reply-{index}", "timestamp": 100500 + index * 1000,
                     "message": {"role": "toolResult", "toolCallId": f"call-{index}", "isError": False}},
                    {"type": "custom", "id": f"dangling-{index}", "timestamp": 200000 + index * 1000,
                     "customType": "tool_execution_start",
                     "data": {"toolCallId": f"missing-{index}", "startedAt": 200000 + index * 1000,
                              "toolName": "read"}},
                ])
            source = write_omp(Path(tmp) / "omissions.jsonl", records)
            result = run_summary("--omp-session", str(source))
            self.assertEqual(result.returncode, 0, result.stderr)
            expected = {key: 5 for key in (
                "model_details_omitted", "tool_details_omitted",
                "error_details_omitted", "diagnostics_omitted",
            )}
            actual = next((
                json.loads(line[line.index("{"):]) for line in result.stdout.splitlines()
                if all(key in line for key in expected)
            ), {})
            self.assertEqual(actual, expected)


    def test_omp_administrative_preamble_is_not_session_activity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            records = omp_records()[:2]
            records.insert(0, {"type": "title", "v": 1, "title": "PRIVATE_PREAMBLE_SENTINEL",
                               "timestamp": -100000, "updatedAt": -100000})
            source = write_omp(Path(tmp) / "preamble.jsonl", records)
            result = run_summary("--omp-session", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            observed = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
            self.assertEqual(observed["model_responses"], 1)
            self.assertEqual(observed["reported_response_duration"]["sum"], 10.0)
            self.assertEqual(observed["timing"]["wall_span"], 10.0)
            self.assertIn(
                {"line": 1, "reason": "preheader_metadata_not_attributed"},
                observed["diagnostics"],
            )
            self.assertNotIn("PRIVATE_PREAMBLE_SENTINEL", result.stdout + result.stderr)


    def test_omp_unknown_metadata_cannot_extend_bound_activity_span(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            records = omp_records()[:2]
            records.extend([
                {"type": "message", "id": "user-activity", "timestamp": 12000,
                 "message": {"role": "user", "content": "PRIVATE_USER_SENTINEL"}},
                {"type": "title", "timestamp": 1000000, "title": "PRIVATE_TITLE_SENTINEL"},
                {"type": "message", "id": "unknown-role", "timestamp": 2000000,
                 "message": {"role": "unknown", "content": "PRIVATE_ROLE_SENTINEL"}},
            ])
            source = write_omp(Path(tmp) / "unbound-metadata.jsonl", records)
            result = run_summary("--omp-session", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            observed = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
            self.assertEqual(observed["timing"]["wall_span"], 12.0)
            self.assertEqual(observed["timing"]["uncovered_recorded_span"], 2.0)
            self.assertEqual(observed["last_recorded_activity"]["line"], 3)
            self.assertIn(
                {"line": 4, "reason": "unrecognized_record_timing_not_attributed"},
                observed["diagnostics"],
            )
            self.assertIn(
                {"line": 5, "reason": "message_role_not_observed"},
                observed["diagnostics"],
            )
            for sentinel in ("PRIVATE_USER_SENTINEL", "PRIVATE_TITLE_SENTINEL", "PRIVATE_ROLE_SENTINEL"):
                self.assertNotIn(sentinel, result.stdout + result.stderr)

    def test_omp_blank_tool_correlations_never_form_observed_intervals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for blank in ("", " \t"):
                with self.subTest(correlation=blank):
                    records = omp_records()
                    records[3]["data"]["toolCallId"] = blank
                    records[4]["message"]["toolCallId"] = blank
                    source = write_omp(Path(tmp) / "blank-correlations.jsonl", records)
                    result = run_summary("--omp-session", str(source), "--format", "json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    observed = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
                    self.assertIsNone(observed["tool_request_reply_duration"]["sum"])
                    self.assertEqual(observed["tool_request_reply_duration"]["observed"], 0)
                    self.assertEqual(observed["timing"]["recorded_interval_sum"], 20.0)
                    self.assertIn(
                        {"line": 4, "reason": "tool_start_identity_not_observed"},
                        observed["diagnostics"],
                    )
                    self.assertIn(
                        {"line": 5, "reason": "tool_reply_identity_not_observed"},
                        observed["diagnostics"],
                    )


    def test_omp_unrepresentable_numbers_do_not_claim_complete_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for token in ("1e999", "-1e999", "1e-999", "9" * 400):
                with self.subTest(number=token):
                    source = write_omp(Path(tmp) / "numeric.jsonl", omp_records()[:2])
                    source.write_text(source.read_text().replace('"timestamp": 10000', f'"timestamp": {token}', 1))
                    result = run_summary("--omp-session", str(source), "--format", "json")
                    self.assertEqual(result.returncode, 1, result.stderr)
                    report = json.loads(result.stdout)["omp_sessions"]
                    self.assertFalse(report["complete_jsonl_inputs"])
                    self.assertEqual(report["sessions"][0]["parse_status"], "incomplete")
                    self.assertEqual(report["sessions"][0]["model_responses"], 0)

    def test_omp_unpaired_and_partial_endpoints_remain_in_wall_span(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            request = copy.deepcopy(omp_records()[3])
            request.pop("timestamp")
            request["data"]["startedAt"] = 30000
            partial = copy.deepcopy(omp_records()[1])
            partial["id"] = "partial-response"
            partial.pop("timestamp")
            partial["message"].update(timestamp=None, completedAt=40000, duration=None)
            for record, endpoint in ((request, 30.0), (partial, 40.0)):
                with self.subTest(endpoint=endpoint):
                    source = write_omp(Path(tmp) / "endpoint.jsonl", omp_records()[:2] + [record])
                    result = run_summary("--omp-session", str(source), "--format", "json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    observed = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
                    self.assertEqual(observed["timing"]["wall_span"], endpoint)
                    self.assertEqual(observed["timing"]["uncovered_recorded_span"], endpoint - 10.0)
                    self.assertEqual(observed["timing"]["recorded_interval_sum"], 10.0)
                    self.assertEqual(observed["timing"]["intervals_observed"], 1)

    def test_omp_unsupported_records_are_diagnosed_without_timestamps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = write_omp(Path(tmp) / "metadata.jsonl", omp_records()[:2] + [{"type": "title"}])
            result = run_summary("--omp-session", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            observed = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
            self.assertEqual(observed["timing"]["wall_span"], 10.0)
            self.assertEqual([row["line"] for row in observed["diagnostics"]], [3])
            self.assertEqual(observed["last_recorded_activity"]["line"], 2)

    def test_omp_missing_session_and_user_times_survive_later_activity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for missing in (None, "not-a-timestamp"):
                with self.subTest(timestamp=missing):
                    records = omp_records()[:2]
                    records[0]["timestamp"] = missing
                    records.insert(1, {"type": "message", "id": "untimed-user", "timestamp": missing,
                                       "message": {"role": "user", "content": "PRIVATE_UNTIMED_USER"}})
                    source = write_omp(Path(tmp) / "missing-time.jsonl", records)
                    result = run_summary("--omp-session", str(source), "--format", "json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    observed = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
                    self.assertEqual(observed["last_recorded_activity"]["line"], 3)
                    self.assertEqual([row["line"] for row in observed["diagnostics"]], [1, 2])
                    self.assertNotIn("PRIVATE_UNTIMED_USER", result.stdout + result.stderr)

    def test_omp_default_text_preserves_inventory_concurrency_and_hidden_tool_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            records = omp_records()[:2]
            for number in range(21):
                request, reply = copy.deepcopy(omp_records()[3:])
                request["id"], reply["id"] = f"request-{number}", f"reply-{number}"
                request["timestamp"] = request["data"]["startedAt"] = 0
                request["data"]["toolCallId"] = reply["message"]["toolCallId"] = f"call-{number}"
                reply["timestamp"] = 21 - number
                reply["message"]["isError"] = True if number == 20 else None
                records.extend((request, reply))
            records.append(copy.deepcopy(records[1]))
            first = write_omp(root / "first.jsonl", records)
            second_records = copy.deepcopy(records)
            second_records[0]["id"] = "parallel-session"
            second = write_omp(root / "second.jsonl", second_records)
            result = run_summary("--omp-session", str(first), "--omp-session", str(first),
                                 "--omp-session", str(second))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("duplicate_ignored", result.stdout)
            payloads = []
            for line in result.stdout.splitlines():
                start = line.find("{")
                if start >= 0:
                    try:
                        payloads.append(json.loads(line[start:]))
                    except json.JSONDecodeError:
                        pass
            totals = next(row for row in payloads if "recorded_interval_sum_seconds" in row)
            self.assertAlmostEqual(totals["recorded_interval_sum_seconds"], 20.462)
            self.assertEqual(totals["recorded_interval_union_seconds"], 10.0)
            counts = [row for row in payloads if "tool_reply_errors" in row]
            self.assertEqual(len(counts), 2)
            for row in counts:
                self.assertEqual(row["tool_reply_errors"], 1)
                self.assertEqual(row["tool_reply_error_not_observed"], 20)
                self.assertEqual(row["duplicate_records_ignored"], 1)

    def test_omp_cli_refuses_parent_substitution_before_directory_or_file_open(self) -> None:
        script = """
import os, runpy, sys
from pathlib import Path
from unittest.mock import patch
_, summary, source_name, target_name, retained_name, moment = sys.argv
source, target, retained = map(Path, (source_name, target_name, retained_name))
selected = source.parent
original = os.open
swapped = []
def race(name, *args, **kwargs):
    text = os.fspath(name)
    trigger = text == str(source)
    if kwargs.get("dir_fd") is not None:
        trigger = text == (selected.name if moment == "directory" else source.name)
    if trigger and not swapped:
        selected.rename(retained)
        selected.symlink_to(target, target_is_directory=True)
        swapped.append(True)
    return original(name, *args, **kwargs)
sys.argv = [summary, "--omp-session", str(source), "--format", "json"]
try:
    with patch.object(os, "open", side_effect=race):
        runpy.run_path(summary, run_name="__main__")
finally:
    assert swapped, "substitution was not exercised"
"""
        with tempfile.TemporaryDirectory() as tmp:
            for moment in ("directory", "file"):
                with self.subTest(moment=moment):
                    root = Path(tmp) / moment
                    selected, attacker = root / "selected", root / "attacker"
                    selected.mkdir(parents=True)
                    attacker.mkdir()
                    source = write_omp(selected / "source.jsonl", omp_records("selected-session"))
                    write_omp(attacker / source.name, omp_records("substituted-session"))
                    result = subprocess.run(
                        [sys.executable, "-c", script, str(SUMMARY), str(source),
                         str(attacker), str(root / "retained"), moment],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertNotIn("substitution was not exercised", result.stderr)
                    self.assertEqual(result.stdout, "")

    def test_omp_uncorrelated_records_keep_activity_errors_and_unknown_pairing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for correlation in ("", " \t", None, 17):
                with self.subTest(correlation=correlation):
                    records = omp_records()[:2]
                    request, reply = copy.deepcopy(omp_records()[3:])
                    request["timestamp"], request["data"]["startedAt"] = 20000, 21000
                    request["data"]["toolCallId"] = reply["message"]["toolCallId"] = correlation
                    reply["timestamp"], reply["message"]["isError"] = 30000, True
                    source = write_omp(Path(tmp) / "uncorrelated.jsonl", records + [request, reply])
                    result = run_summary("--omp-session", str(source), "--format", "json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    observed = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
                    self.assertEqual(observed["tool_requests"], 1)
                    self.assertEqual(observed["tool_replies"], 1)
                    self.assertEqual(observed["tool_reply_errors"], 1)
                    self.assertEqual(observed["uncorrelated_tool_requests"], 1)
                    self.assertEqual(observed["uncorrelated_tool_replies"], 1)
                    self.assertEqual(observed["tool_request_reply_duration"]["not_observed"], 2)
                    self.assertIsNone(observed["tool_request_reply_duration"]["sum"])
                    self.assertEqual(observed["timing"]["wall_span"], 30.0)
                    self.assertEqual(observed["timing"]["uncovered_recorded_span"], 20.0)
                    self.assertEqual(observed["timing"]["intervals_observed"], 1)
                    self.assertEqual(observed["last_recorded_activity"],
                                     {"line": 4, "timestamp": "1970-01-01T00:00:30+00:00",
                                      "event": "tool_reply", "reply_error": True})

    def test_omp_preamble_identities_are_deduplicated_or_refused_without_attribution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            preamble = {"type": "title", "id": "metadata-record", "title": "PRIVATE_PREAMBLE"}
            records = [preamble, copy.deepcopy(preamble), *omp_records()[:2]]
            source = write_omp(Path(tmp) / "preamble-identities.jsonl", records)
            result = run_summary("--omp-session", str(source), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            observed = json.loads(result.stdout)["omp_sessions"]["sessions"][0]
            self.assertEqual(observed["duplicate_records_ignored"], 1)
            self.assertEqual(observed["model_responses"], 1)
            self.assertEqual(observed["timing"]["wall_span"], 10.0)
            records[1]["title"] = "PRIVATE_CONFLICTING_PREAMBLE"
            write_omp(source, records)
            conflict = run_summary("--omp-session", str(source), "--format", "json")
            self.assertEqual(conflict.returncode, 1, conflict.stderr)
            self.assertEqual(conflict.stdout, "")
            self.assertNotIn("PRIVATE_", result.stdout + result.stderr + conflict.stderr)

    def test_omp_real_cli_never_attempts_network_or_model_process_for_valid_or_partial_input(self) -> None:
        script = """
import os, runpy, socket, subprocess, sys
from unittest.mock import patch
_, summary, source = sys.argv
attempts = []
def forbidden(*args, **kwargs):
    attempts.append(True)
    raise RuntimeError("forbidden external effect")
sys.argv = [summary, "--omp-session", source, "--format", "json"]
try:
    with patch.object(socket.socket, "connect", forbidden), \\
         patch.object(socket.socket, "connect_ex", forbidden), \\
         patch.object(socket.socket, "sendto", forbidden), \\
         patch.object(socket, "create_connection", forbidden), \\
         patch.object(socket, "getaddrinfo", forbidden), \\
         patch.object(subprocess, "Popen", forbidden), \\
         patch.object(os, "system", forbidden):
        runpy.run_path(summary, run_name="__main__")
finally:
    assert not attempts, "CLI attempted an external effect"
"""
        with tempfile.TemporaryDirectory() as tmp:
            source = write_omp(Path(tmp) / "offline.jsonl", omp_records())
            for incomplete in (False, True):
                with self.subTest(incomplete=incomplete):
                    if incomplete:
                        with source.open("a") as stream:
                            stream.write("{invalid-json}\n")
                    result = subprocess.run(
                        [sys.executable, "-c", script, str(ROOT_SUMMARY), str(source)],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(result.returncode, 1 if incomplete else 0, result.stderr)
                    report = json.loads(result.stdout)["omp_sessions"]
                    self.assertEqual(report["complete_jsonl_inputs"], not incomplete)
                    self.assertEqual(report["sessions"][0]["reported_response_duration"]["sum"], 20.0)
                    self.assertEqual(report["recorded_interval_union_seconds"], 15.0)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)

    def test_omp_versioned_fixture_update_installs_consumer_and_preserves_existing_bridge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, project = root / "source", root / "project"

            def git(directory: Path, *arguments: str) -> str:
                command = ["git", "-C", str(directory), "-c", "user.name=Fixture",
                           "-c", "user.email=fixture@example.invalid", *arguments]
                result = subprocess.run(command, capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                return result.stdout

            clone = subprocess.run(["git", "clone", "--quiet", "--shared", str(ROOT), str(source)],
                                   capture_output=True, text=True, check=False)
            self.assertEqual(clone.returncode, 0, clone.stderr)
            # Pin a real old consumer so a newer HEAD cannot mask a missing fixture overlay.
            for relative in ("template/.project-agent-workflow/scripts/summarize-agent-run.py",
                             "template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md"):
                (source / relative).write_text(git(source, "show", f"v1.4.6:{relative}"))
            git(source, "add", "--all")
            git(source, "commit", "--quiet", "--allow-empty", "-m", "fixture old consumer")
            git(source, "tag", "v99.31.0")
            bridge = project / ".agents/skills/inspect-agent-session/SKILL.md"
            bridge.parent.mkdir(parents=True)
            project_owned = b"project-owned inspection skill: preserve through update\n"
            bridge.write_bytes(project_owned)
            copied = subprocess.run(
                [sys.executable, "-m", "copier", "copy", "--defaults", "--trust", "--overwrite",
                 "--vcs-ref", "v99.31.0", "-d", "primary_language=docs", str(source), str(project)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(copied.returncode, 0, copied.stderr)
            git(project, "init", "--quiet")
            git(project, "add", "--all")
            git(project, "commit", "--quiet", "-m", "fixture generated project")
            inventory = ROOT / "tests/fixtures/orchestration/copier-update-source-inventory.txt"
            for relative in inventory.read_text().splitlines():
                destination = source / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, destination)
            git(source, "add", "--all")
            git(source, "commit", "--quiet", "--allow-empty", "-m", "fixture inventory target")
            git(source, "tag", "v99.31.1")
            fresh = root / "fresh"
            fresh_copy = subprocess.run(
                [sys.executable, "-m", "copier", "copy", "--defaults", "--trust",
                 "--vcs-ref", "v99.31.1", "-d", "primary_language=docs", str(source), str(fresh)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(fresh_copy.returncode, 0, fresh_copy.stdout + fresh_copy.stderr)
            rows, child = declared_reconstruction_journals()
            source_journal, child_journal = root / "source.jsonl", root / "child.jsonl"
            source_journal.write_bytes(b"".join(rows))
            child_journal.write_text(json.dumps(child) + "\n")
            _, prior_child = declared_prior_execution_journals()
            prior_journal = root / "prior-child.jsonl"
            prior_journal.write_text(json.dumps(prior_child) + "\n")
            _, timeout_child = declared_parent_timeout_journals()
            timeout_journal = root / "timeout-child.jsonl"
            timeout_journal.write_text(json.dumps(timeout_child) + "\n")
            receipt = root / "PRIVATE_INSTALLED_RECEIPT"
            receipt.write_bytes(b"\xffPRIVATE_INSTALLED_BYTES\x00")
            payload = execution_projection()
            payload["current_work"]["review"]["evidence"]["receipt_digest"] = digest_bytes(receipt.read_bytes())
            state = write_json(root / "receipt-state.json", payload)
            output_payload, output_bytes = command_output_projection()
            output_source = root / "PRIVATE_INSTALLED_OUTPUT"
            output_source.write_bytes(output_bytes)
            output_state = write_json(root / "output-state.json", output_payload)

            def check_installed_correspondence(command: Path) -> None:
                result = run_summary("--execution-journal", str(child_journal),
                                     "--execution-journal", str(source_journal),
                                     "--reconstruction-links", "--format", "json", command=command)
                self.assertEqual(result.returncode, 0, result.stderr)
                view = json.loads(result.stdout)["execution_journals"]
                link = view["reconstruction_links"][0]
                self.assertEqual((link["correspondence"], link["source_sequence"], link["source_line"]),
                                 ("matching_metadata", 2, 3))
                self.assertEqual(view["journals"][1]["event_details_omitted"], 10)
                self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                result = run_summary(str(state), "--review-receipt", str(receipt),
                                     "--format", "json", command=command)
                self.assertEqual(result.returncode, 0, result.stderr)
                view = json.loads(result.stdout)["execution_runs"][0]["projection"]
                review = next(row for row in view["retained_references"]
                              if row["pointer"] == "/current_work/review")
                self.assertEqual((review["receipt_digest"], review["receipt_input_match"],
                                  review["receipt_input_numbers"]),
                                 (digest_bytes(receipt.read_bytes()), "matching_bytes", [1]))
                self.assertEqual(view["receipt_verified"], "not_observed")
                self.assertEqual(view["execution_authority"], "not_observed")
                self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                result = run_summary("--execution-journal", str(prior_journal),
                                     "--execution-journal", str(source_journal),
                                     "--prior-execution-links", "--reconstruction-links",
                                     "--format", "json", command=command)
                self.assertEqual(result.returncode, 0, result.stderr)
                view = json.loads(result.stdout)["execution_journals"]
                link = view["prior_execution_links"][0]
                self.assertEqual((link["correspondence"], link["source_sequence"], link["source_line"]),
                                 ("matching_metadata", 2, 3))
                self.assertEqual(view["reconstruction_links"][0]["declaration"],
                                 "no_reconstruction_declared")
                self.assertEqual(view["execution_authority"], "not_observed")
                self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                result = run_summary("--execution-journal", str(timeout_journal),
                                     "--execution-journal", str(source_journal),
                                     "--parent-timeout-links", "--prior-execution-links", "--reconstruction-links",
                                     "--format", "json", command=command)
                self.assertEqual(result.returncode, 0, result.stderr)
                view = json.loads(result.stdout)["execution_journals"]
                link = view["parent_timeout_links"][0]
                self.assertEqual((link["declaration"], link["correspondence"],
                                  link["source_sequence"], link["source_line"]),
                                 ("parent_validation_timeout", "matching_metadata", 2, 3))
                self.assertEqual(view["prior_execution_links"][0]["declaration"], "not_observed")
                self.assertEqual(view["reconstruction_links"][0]["declaration"], "not_observed")
                self.assertEqual(view["execution_authority"], "not_observed")
                self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                for fmt in ("json", "text"):
                    result = run_summary(str(output_state), "--command-output", str(output_source),
                                         "--format", fmt, command=command)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("PRIVATE_", result.stdout + result.stderr)
                    if fmt == "text":
                        self.assertIn('"exit_status": 143', result.stdout)
                        self.assertIn('"output_input_match": "matching_bytes"', result.stdout)
                        continue
                    report = json.loads(result.stdout)
                    view = report["execution_runs"][0]["projection"]
                    outputs = next(r for r in view["retained_references"]
                                   if r["pointer"] == "/current_work/authoritative")["command_outputs"]
                    self.assertEqual((outputs[0]["exit_status"], outputs[0]["output_input_match"],
                                      outputs[0]["output_input_numbers"]), (143, "matching_bytes", [1]))
                    self.assertEqual(report["command_output_inputs"][0]["source_digest"], digest_bytes(output_bytes))
                    self.assertEqual(view["execution_authority"], "not_observed")

            check_installed_correspondence(fresh / ".project-agent-workflow/scripts/summarize-agent-run.py")
            updated = subprocess.run(
                [sys.executable, "-m", "copier", "update", "--defaults", "--trust",
                 "--vcs-ref", "v99.31.1"], cwd=project,
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(updated.returncode, 0, updated.stdout + updated.stderr)
            check_installed_correspondence(project / ".project-agent-workflow/scripts/summarize-agent-run.py")
            log = write_omp(root / "session.jsonl", omp_records())
            installed = project / ".project-agent-workflow/scripts/summarize-agent-run.py"
            result = run_summary("--omp-session", str(log), "--format", "json", command=installed)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)["omp_sessions"]
            self.assertEqual(report["sessions"][0]["model_responses"], 2)
            self.assertEqual(report["recorded_interval_union_seconds"], 15.0)
            self.assertEqual(report["inputs"][0]["source_digest"], digest_bytes(log.read_bytes()))
            self.assertEqual(bridge.read_bytes(), project_owned)
            self.assertNotIn("PRIVATE_", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
