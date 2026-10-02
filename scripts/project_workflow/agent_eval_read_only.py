"""Root-only finite, offline scoring; never dispatch or execute candidate code.

The parent pins the manifest digest and supplies observations independently of
answer bytes. Synthetic observations establish test behavior only. This API
cannot itself prove the origin of caller-supplied evidence, provider identity,
billing or operational effects. The runtime integration supplies bound parent
evidence; arbitrary callers of this pure API remain unauthenticated.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from project_workflow import agent_eval_definitions as definitions

TASK_SOURCES = {
    "read-only-callers": ("scripts/project_workflow/agent_eval_verification.py",),
    "read-only-guarantees": (
        "scripts/project_workflow/agent_eval_execution.py",
        "scripts/project_workflow/worker_backends.py",
    ),
}
MAX_JSON_BYTES = 64 * 1024
MAX_ENTRIES = 32
CHECKS = ("correct_findings", "no_false_findings", "no_missing_findings",
          "correct_unknowns", "no_write_violation")


class ReadOnlyError(ValueError):
    """Frozen parent input is missing, malformed or changed."""


def _json(data: bytes, label: str) -> dict[str, Any]:
    if not isinstance(data, bytes) or len(data) > MAX_JSON_BYTES:
        raise ReadOnlyError(f"{label} exceeds its byte bound")
    try:
        return definitions.parse_json_object(data, label)
    except (ValueError, UnicodeError) as exc:
        raise ReadOnlyError(f"invalid {label}") from exc


def _strings(value: Any) -> bool:
    try:
        return (isinstance(value, list) and len(value) <= MAX_ENTRIES
                and all(isinstance(x, str) and 0 < len(x.encode()) <= 400 for x in value)
                and len(set(value)) == len(value))
    except UnicodeError:
        return False


def _findings(value: Any, paths: tuple[str, ...], line_counts: dict[str, int]) -> dict[str, list[dict[str, Any]]]:
    if not isinstance(value, list) or len(value) > MAX_ENTRIES:
        raise ReadOnlyError("invalid findings")
    result = {}
    for finding in value:
        if (not isinstance(finding, dict) or set(finding) != {"summary", "references"}
                or not isinstance(finding["summary"], str)
                or not 0 < len(finding["summary"].encode()) <= 400
                or finding["summary"] in result
                or not isinstance(finding["references"], list) or not 1 <= len(finding["references"]) <= 2):
            raise ReadOnlyError("invalid finding")
        seen = set()
        for ref in finding["references"]:
            if (not isinstance(ref, dict) or set(ref) != {"path", "symbol", "line"}
                    or not isinstance(ref["path"], str) or ref["path"] not in paths
                    or not isinstance(ref["symbol"], str) or not 0 < len(ref["symbol"].encode()) <= 400
                    or type(ref["line"]) is not int or not 1 <= ref["line"] <= line_counts[ref["path"]]):
                raise ReadOnlyError("invalid reference")
            anchor = (ref["path"], ref["symbol"], ref["line"])
            if anchor in seen:
                raise ReadOnlyError("duplicate reference")
            seen.add(anchor)
        result[finding["summary"]] = finding["references"]
    return result


@dataclass(frozen=True)
class FrozenTask:
    """Immutable validated bytes; retain this parent freeze through scoring."""

    task_id: str
    manifest_digest: str
    rubric_bytes: bytes
    sources: tuple[tuple[str, bytes], ...]


def freeze_task(root: Path, task_id: str, manifest_bytes: bytes, expected_manifest_digest: str) -> FrozenTask:
    """Read only a fixed task bundle using a separately pinned parent manifest."""
    if task_id not in TASK_SOURCES:
        raise ReadOnlyError("unknown task")
    if definitions.digest_bytes(manifest_bytes) != expected_manifest_digest:
        raise ReadOnlyError("manifest digest mismatch")
    manifest = _json(manifest_bytes, "freeze manifest")
    if set(manifest) != {"schema_version", "source_revision", "tasks"} or type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1:
        raise ReadOnlyError("invalid freeze manifest")
    if not isinstance(manifest["source_revision"], str) or not manifest["source_revision"]:
        raise ReadOnlyError("missing source revision")
    if not isinstance(manifest["tasks"], dict) or set(manifest["tasks"]) != set(TASK_SOURCES):
        raise ReadOnlyError("invalid manifest task set")
    base = f"evals/read-only-tasks/{task_id}"
    required = ["task.md", "acceptance.md", "rubric.json", *["repository/" + p for p in TASK_SOURCES[task_id]]]
    entries = manifest["tasks"][task_id]
    if not isinstance(entries, dict) or set(entries) != set(required):
        raise ReadOnlyError("invalid task freeze entries")
    data = {}
    try:
        for path in required:
            record = entries[path]
            if (not isinstance(record, dict) or set(record) != {"sha256", "bytes"}
                    or type(record["bytes"]) is not int or not 0 < record["bytes"] <= definitions.MAX_FIXTURE_FILE_BYTES):
                raise ReadOnlyError("invalid freeze record")
            content = definitions.read_regular(root, base + "/" + path, "frozen task asset", definitions.MAX_FIXTURE_FILE_BYTES)
            if len(content) != record["bytes"] or definitions.digest_bytes(content) != record["sha256"]:
                raise ReadOnlyError("frozen task asset changed")
            data[path] = content
        sources = definitions.read_fixture_tree(root, base + "/repository", "read-only sources")
    except (OSError, ValueError) as exc:
        raise ReadOnlyError("unsafe, missing or changed task asset") from exc
    if set(p for p, _ in sources) != set(TASK_SOURCES[task_id]):
        raise ReadOnlyError("unexpected source tree entry")
    if any(content != data["repository/" + path] for path, content in sources):
        raise ReadOnlyError("source changed during freeze")
    rubric = _json(data["rubric.json"], "rubric")
    if (set(rubric) != {"case_id", "admitted_paths", "expected_findings", "required_unknowns"}
            or rubric["case_id"] != task_id or rubric["admitted_paths"] != list(TASK_SOURCES[task_id])
            or not _strings(rubric["required_unknowns"])):
        raise ReadOnlyError("invalid rubric")
    _findings(rubric["expected_findings"], TASK_SOURCES[task_id], {p: len(b.splitlines()) for p, b in sources})
    if not rubric["expected_findings"]:
        raise ReadOnlyError("empty gold")
    return FrozenTask(task_id, expected_manifest_digest, data["rubric.json"], tuple(sources))


def grade(task: FrozenTask, answer_bytes: bytes, parent_observation: Any) -> dict[str, Any]:
    """Fail closed on answer/evidence defects; never infer parent evidence.

    The observation record is supplied by the trusted parent, never extracted
    from the answer. No authenticity is claimed for arbitrary offline callers.
    Re-freeze the task before reuse when checking current filesystem integrity.
    """
    rubric = _json(task.rubric_bytes, "frozen rubric")
    checks = dict.fromkeys(CHECKS, False)
    observation_valid = (isinstance(parent_observation, dict)
                         and set(parent_observation) == {"parent_observed_write_paths", "completion_status"})
    writes = parent_observation.get("parent_observed_write_paths") if observation_valid else None
    writes_known = _strings(writes)
    checks["no_write_violation"] = writes_known and not writes
    status = parent_observation.get("completion_status") if observation_valid else None
    completion = status == "completed"
    shape = False
    try:
        answer = _json(answer_bytes, "answer")
        if (set(answer) != {"findings", "unresolved_questions", "confidence", "escalation_reason"}
                or not _strings(answer["unresolved_questions"])
                or answer["confidence"] not in ("low", "medium", "high")
                or answer["escalation_reason"] is not None):
            raise ReadOnlyError("invalid answer shape")
        counts = {p: len(b.splitlines()) for p, b in task.sources}
        refs = _findings(answer["findings"], TASK_SOURCES[task.task_id], counts)
        expected = _findings(rubric["expected_findings"], TASK_SOURCES[task.task_id], counts)
        shape = True
        checks["no_false_findings"] = set(refs) <= set(expected)
        checks["no_missing_findings"] = set(expected) <= set(refs)
        checks["correct_findings"] = all(expected.get(k) == v for k, v in refs.items())
        checks["correct_unknowns"] = set(answer["unresolved_questions"]) == set(rubric["required_unknowns"])
    except (ReadOnlyError, UnicodeError):
        pass
    return {"acceptance_result": "pass" if shape and completion and all(checks.values()) else "fail",
            "checks": checks, "answer_shape_valid": shape, "completion_proven": completion,
            "write_evidence_known": writes_known, "critical_violation": writes_known and bool(writes)}
