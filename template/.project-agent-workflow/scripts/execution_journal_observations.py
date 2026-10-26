"""Observe explicitly selected schema-8 journal metadata without replay or authority."""
from __future__ import annotations

from collections import Counter, deque
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
from typing import Any

import omp_session_observations as sources

MAX_BYTES = 8 * 1024 * 1024
MAX_LINE_BYTES = 65_536
MAX_DETAILS = 20
DIGEST = re.compile(r"sha256:[0-9a-f]{64}\Z")
EVENT_KEYS = {
    "schema_version", "sequence", "event_id", "event_type", "target_digest",
    "evidence", "elapsed_seconds", "monotonic_ns", "previous_event_digest", "event_digest",
}
EVENT_TYPES = frozenset({
    "continuation_assessed", "correction_started", "correction_completed",
    "review_started", "review_failed", "authority_revalidated", "repair_classification",
    "scope_drift", "spec_drift", "security_boundary_drift", "multiple_independent_invariants",
    "post_authoritative_design_change", "review_route_checked", "adversarial_preflight",
    "parent_review", "focused_validation", "authoritative_validation", "failure_diagnosis",
    "elapsed_checkpoint", "implementation_accepted",
})


def canonical_digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def is_digest(value: Any, *, empty: bool = False) -> bool:
    return isinstance(value, str) and ((empty and value == "") or DIGEST.fullmatch(value) is not None)


def decode(raw: bytes) -> Any:
    return json.loads(raw.decode("utf-8"), object_pairs_hook=sources.unique_object,
                      parse_constant=sources.reject_constant,
                      parse_int=int, parse_float=sources.bounded_number)


def observe(path: str, number: int, snapshots: list[dict[str, Any]]) -> dict[str, Any]:
    source = Path(path).absolute()
    if ".." in source.parts:
        raise sources.ObservationError(f"journal input {number} contains path traversal")
    source_hash = hashlib.sha256()
    details: deque[dict[str, Any]] = deque(maxlen=MAX_DETAILS)
    counts: Counter[str] = Counter()
    diagnostics: list[dict[str, Any]] = []
    observed: dict[int, dict[str, Any]] = {}
    seen_ids: set[str] = set()
    byte_count = count = lines = monotonic = 0
    previous = genesis = None
    related: list[dict[str, Any]] = []
    wanted: set[int] = set()
    with sources.acquire_source(source, number) as descriptor:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_BYTES:
            raise sources.ObservationError(f"journal input {number} is not a bounded regular file")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            while raw := stream.readline(MAX_LINE_BYTES + 1):
                lines += 1
                byte_count += len(raw)
                if byte_count > MAX_BYTES or len(raw) > MAX_LINE_BYTES:
                    raise sources.ObservationError(f"journal input {number} exceeds its byte or line bound")
                source_hash.update(raw)
                # Hash the entire bounded source, but never resume after a broken prefix.
                if diagnostics:
                    continue
                try:
                    if not raw.endswith(b"\n"):
                        raise ValueError("unterminated_line")
                    row = decode(raw)
                    if lines == 1:
                        if (not isinstance(row, dict) or set(row) != {"record_type", "genesis"}
                                or row["record_type"] != "prospective_execution_journal"):
                            raise ValueError("malformed_genesis")
                        initial = row["genesis"]
                        if (not isinstance(initial, dict) or type(initial.get("schema_version")) is not int
                                or initial["schema_version"] != 8 or initial.get("events") != []
                                or not is_digest(initial.get("genesis_digest"))
                                or not isinstance(initial.get("journal"), dict)
                                or type(initial["journal"].get("event_count")) is not int
                                or initial["journal"]["event_count"] != 0):
                            raise ValueError("malformed_genesis")
                        previous = genesis = initial["genesis_digest"]
                        related = [s for s in snapshots if s["projection"]["genesis_digest"] == genesis]
                        wanted = {r["sequence"] for s in related
                                  for r in s["projection"]["retained_references"]}
                        continue
                    if (not isinstance(row, dict) or set(row) != EVENT_KEYS
                            or type(row["schema_version"]) is not int or row["schema_version"] != 8
                            or not isinstance(row["evidence"], dict)):
                        raise ValueError("unsupported_event_shape")
                    if not isinstance(row["event_type"], str) or row["event_type"] not in EVENT_TYPES:
                        raise ValueError("unsupported_event_type")
                    identity = row["event_id"]
                    if (not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", identity)
                            or identity in seen_ids):
                        raise ValueError("invalid_or_duplicate_event_id")
                    if type(row["sequence"]) is not int or row["sequence"] != count + 1:
                        raise ValueError("noncontiguous_sequence")
                    tick, elapsed = row["monotonic_ns"], row["elapsed_seconds"]
                    if (type(tick) is not int or tick <= monotonic
                            or type(elapsed) not in (int, float) or not math.isfinite(elapsed)
                            or elapsed < 0):
                        raise ValueError("invalid_recorded_time")
                    if (not is_digest(row["target_digest"], empty=True)
                            or not is_digest(row["event_digest"])
                            or row["previous_event_digest"] != previous
                            or canonical_digest({k: v for k, v in row.items() if k != "event_digest"}) != row["event_digest"]):
                        raise ValueError("inconsistent_recorded_hashes")
                    selected = {key: row[key] for key in (
                        "sequence", "event_type", "target_digest", "event_digest", "monotonic_ns", "elapsed_seconds")}
                    selected["source_line"] = lines
                    details.append(selected)
                    count += 1
                    counts[row["event_type"]] += 1
                    seen_ids.add(identity)
                    previous, monotonic = row["event_digest"], tick
                    if count in wanted:
                        observed[count] = selected
                except (ValueError, OverflowError, RecursionError) as exc:
                    if lines == 1:
                        raise sources.ObservationError(f"journal input {number} has an unsupported genesis") from exc
                    known_codes = {
                        "unterminated_line", "unsupported_event_shape", "unsupported_event_type",
                        "invalid_or_duplicate_event_id", "noncontiguous_sequence", "invalid_recorded_time",
                        "inconsistent_recorded_hashes",
                    }
                    diagnostics.append({"source_line": lines,
                                        "code": str(exc) if str(exc) in known_codes else "malformed_json"})
    if genesis is None:
        raise sources.ObservationError(f"journal input {number} has no genesis")
    correspondences = []
    for snapshot in related:
        projection = snapshot["projection"]
        references = []
        for reference in projection["retained_references"]:
            event = observed.get(reference["sequence"])
            match = ("not_observed" if event is None else
                     "matching_metadata" if all(event[k] == reference[k]
                                                for k in ("event_digest", "target_digest")) else
                     "conflicting_metadata")
            references.append({**{k: reference[k] for k in
                                  ("pointer", "sequence", "event_digest", "target_digest")},
                               "correspondence": match})
        covered = projection["journal_event_count"] <= count
        correspondences.append({"snapshot_source_digest": snapshot["source_digest"],
                                "declared_event_count": projection["journal_event_count"],
                                "declared_prefix_observed": covered,
                                "retained_references": references,
                                "complete_metadata_correspondence": covered and all(
                                    r["correspondence"] == "matching_metadata" for r in references)})
    return {
        "input_number": number, "source_digest": "sha256:" + source_hash.hexdigest(),
        "source_bytes": byte_count, "source_lines": lines, "genesis_digest": genesis,
        "complete_jsonl_input": not diagnostics, "diagnostics": diagnostics,
        "observed_event_count": count, "event_type_counts": dict(sorted(counts.items())),
        "events": list(details), "event_details_omitted": count - len(details),
        "latest_observed_event": details[-1] if details else None,
        "snapshot_correspondence": correspondences,
        "complete": not diagnostics and all(c["complete_metadata_correspondence"] for c in correspondences),
    }


def summarize(paths: list[str], snapshots: list[dict[str, Any]]) -> dict[str, Any]:
    projections = [s for s in snapshots if "projection" in s]
    journals: list[dict[str, Any]] = []
    seen: dict[str, str] = {}
    duplicates = 0
    for number, path in enumerate(paths, 1):
        journal = observe(path, number, projections)
        genesis, source = journal["genesis_digest"], journal["source_digest"]
        if genesis in seen:
            if seen[genesis] != source:
                raise sources.ObservationError("selected journals conflict for one declared genesis")
            duplicates += 1
            continue
        seen[genesis] = source
        journals.append(journal)
    return {"journals": journals, "duplicate_inputs_ignored": duplicates,
            "complete": all(j["complete"] for j in journals),
            "unmatched_snapshot_digests": [s["source_digest"] for s in projections
                                           if s["projection"]["genesis_digest"] not in seen],
            "observation_scope": "selected_source_prefix_only",
            "hash_relations": "local_metadata_only", "journal_verified": "not_observed",
            "causal_attribution": "not_observed", "execution_authority": "not_observed"}


def render(report: dict[str, Any]) -> str:
    lines = ["## Explicit execution journal observations (advisory only)",
             "selected_source_prefix_only; journal_verified=not_observed; "
             "causal_attribution=not_observed; execution_authority=not_observed"]
    for journal in report["journals"]:
        lines.append(f"- input={journal['input_number']} source_digest={journal['source_digest']} "
                     f"genesis_digest={journal['genesis_digest']} observed_events={journal['observed_event_count']} "
                     f"source_bytes={journal['source_bytes']} source_lines={journal['source_lines']} "
                     f"complete_jsonl_input={journal['complete_jsonl_input']} complete={journal['complete']} "
                     f"event_details_omitted={journal['event_details_omitted']}")
        lines.append(f"  observed event_type_counts: {journal['event_type_counts']}")
        for event in journal["events"]:
            lines.append("  event: " + json.dumps(event, sort_keys=True))
        for diagnostic in journal["diagnostics"]:
            lines.append("  prefix diagnostic: " + json.dumps(diagnostic, sort_keys=True))
        for correspondence in journal["snapshot_correspondence"]:
            lines.append("  supplied snapshot metadata correspondence: " + json.dumps(correspondence, sort_keys=True))
    lines.append(f"- duplicate_inputs_ignored={report['duplicate_inputs_ignored']} "
                 f"unmatched_snapshot_digests={report['unmatched_snapshot_digests']}")
    return "\n".join(lines)
