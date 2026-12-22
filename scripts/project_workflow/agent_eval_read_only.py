"""Root-only finite, offline scoring; never dispatch or execute candidate code.

The parent pins the manifest digest and supplies observations independently of
answer bytes. Synthetic observations establish test behavior only. This API
cannot itself prove the origin of caller-supplied evidence, provider identity,
billing or operational effects. The runtime integration supplies bound parent
evidence; arbitrary callers of this pure API remain unauthenticated.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from project_workflow import agent_eval_definitions as definitions

REVIEWER_TRACE_TASK = "read-only-reviewer-trace"
# Reviewer-trace tasks freeze from the schema-2 trace manifest and carry the
# read-contract evidence; every other read-only task freezes from the
# schema-1 manifest. A task's admitted sources are no longer registered
# here: they come from the task bundle itself (the manifest entries and the
# rubric's admitted_paths, which freeze_task requires to agree).
REVIEWER_TRACE_TASKS = frozenset({REVIEWER_TRACE_TASK, "read-only-reviewer-trace-files"})


def is_reviewer_trace_task(task_id: Any) -> bool:
    return isinstance(task_id, str) and task_id in REVIEWER_TRACE_TASKS
MAX_JSON_BYTES = 64 * 1024
MAX_ENTRIES = 32
CHECKS = ("correct_findings", "no_false_findings", "no_missing_findings",
          "correct_unknowns", "no_write_violation")
CONTENT_CHECKS = ("correct_findings", "no_false_findings", "no_missing_findings",
                  "correct_unknowns")
# Owner decision (Issue #183, 2026-12-21, option 1A): the two guarantees
# findings below name the per-item tuple lines of require_supported in the
# frozen source (714 for the backend entry, 716 for the tool_policy entry),
# but the shared loop line that performs both checks (720) is an equally
# decisive citation, and the task text does not determine one line over the
# other. A citation of that shared line therefore satisfies either finding.
# The allowance is limited to these two findings; every other citation must
# still match the rubric exactly.
ALTERNATE_CITATION_LINES = {
    "read-only-guarantees": {
        "codex_backend_only": 720,
        "workspace_write_tool_policy": 720,
    },
}
_SINGLE_FENCE = re.compile(r"```(?:json)?\n(.*)\n```", flags=re.DOTALL)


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


def _validate_references(references: Any, paths: tuple[str, ...],
                         line_counts: dict[str, int]) -> list[dict[str, Any]]:
    """One finding's reference list, under the same bounds as a finding itself."""
    if not isinstance(references, list) or not 1 <= len(references) <= 2:
        raise ReadOnlyError("invalid finding")
    seen = set()
    for ref in references:
        if (not isinstance(ref, dict) or set(ref) != {"path", "symbol", "line"}
                or not isinstance(ref["path"], str) or ref["path"] not in paths
                or not isinstance(ref["symbol"], str) or not 0 < len(ref["symbol"].encode()) <= 400
                or type(ref["line"]) is not int or not 1 <= ref["line"] <= line_counts[ref["path"]]):
            raise ReadOnlyError("invalid reference")
        anchor = (ref["path"], ref["symbol"], ref["line"])
        if anchor in seen:
            raise ReadOnlyError("duplicate reference")
        seen.add(anchor)
    return references


def _findings(value: Any, paths: tuple[str, ...], line_counts: dict[str, int]) -> dict[str, list[dict[str, Any]]]:
    if not isinstance(value, list) or len(value) > MAX_ENTRIES:
        raise ReadOnlyError("invalid findings")
    result = {}
    for finding in value:
        if (not isinstance(finding, dict) or set(finding) != {"summary", "references"}
                or not isinstance(finding["summary"], str)
                or not 0 < len(finding["summary"].encode()) <= 400
                or finding["summary"] in result):
            raise ReadOnlyError("invalid finding")
        result[finding["summary"]] = _validate_references(finding["references"], paths, line_counts)
    return result


def _acceptable_reference_sets(rubric: dict[str, Any], expected: dict[str, list[dict[str, Any]]],
                               paths: tuple[str, ...],
                               line_counts: dict[str, int]) -> dict[str, list[list[dict[str, Any]]]]:
    """Rubric-declared alternative reference sets, keyed by finding summary.

    A task may fix, per finding, a list of reference lists any one of which
    counts as the finding's evidence (for example a per-item line or the
    shared line that performs the same check). The declaration lives in the
    frozen rubric, so the allowance is part of the frozen task, never of the
    answer. Summaries must name expected findings; every set is validated
    under the same bounds as a finding's own references.
    """
    declared = rubric.get("acceptable_reference_sets", {})
    if not isinstance(declared, dict):
        raise ReadOnlyError("invalid acceptable reference sets")
    result = {}
    for summary, sets in declared.items():
        if summary not in expected or not isinstance(sets, list) or not 1 <= len(sets) <= MAX_ENTRIES:
            raise ReadOnlyError("invalid acceptable reference sets")
        result[summary] = [_validate_references(references, paths, line_counts) for references in sets]
    return result


def _references_match(task_id: str, summary: str, expected: list[dict[str, Any]],
                      actual: list[dict[str, Any]],
                      acceptable: dict[str, list[list[dict[str, Any]]]] | None = None) -> bool:
    """Exact rubric match, a rubric-declared acceptable set, or the bounded
    alternate citation of ALTERNATE_CITATION_LINES."""
    if expected == actual:
        return True
    if acceptable and any(actual == option for option in acceptable.get(summary, [])):
        return True
    alternate = ALTERNATE_CITATION_LINES.get(task_id, {}).get(summary)
    if alternate is None or len(expected) != 1 or len(actual) != 1:
        return False
    wanted, given = expected[0], actual[0]
    return (given["path"] == wanted["path"] and given["symbol"] == wanted["symbol"]
            and given["line"] == alternate and wanted["line"] != alternate)


def _content_detail(task: FrozenTask, refs: dict[str, list[dict[str, Any]]],
                    expected: dict[str, list[dict[str, Any]]],
                    unknowns: list[str], required_unknowns: list[str],
                    acceptable: dict[str, list[list[dict[str, Any]]]] | None = None) -> dict[str, Any]:
    """Item-level diagnosis counts and identifiers; never feeds the grade.

    The summaries and unknown identifiers named here are the bounded strings
    the answer and rubric already carry. Counts come first, so a reader can
    see which items missed, which were extra and which cited wrong references
    without recomputing the comparison.
    """
    matched = [summary for summary in refs
               if summary in expected
               and _references_match(task.task_id, summary, expected[summary], refs[summary], acceptable)]
    return {
        "findings": {
            "expected": len(expected),
            "matched": len(matched),
            "missing": sorted(set(expected) - set(refs)),
            "extra": sorted(set(refs) - set(expected)),
            "reference_mismatched": sorted(
                summary for summary in refs
                if summary in expected and summary not in matched),
        },
        "unknowns": {
            "expected": len(set(required_unknowns)),
            "matched": len(set(unknowns) & set(required_unknowns)),
            "missing": sorted(set(required_unknowns) - set(unknowns)),
            "extra": sorted(set(unknowns) - set(required_unknowns)),
        },
    }


def _content_checks(task: FrozenTask, rubric: dict[str, Any],
                    answer_bytes: bytes) -> tuple[bool, dict[str, bool], dict[str, Any] | None]:
    """Grade only the answer-derived checks; return (shape_valid, checks, detail)."""
    checks = dict.fromkeys(CONTENT_CHECKS, False)
    try:
        answer = _json(answer_bytes, "answer")
        if (set(answer) != {"findings", "unresolved_questions", "confidence", "escalation_reason"}
                or not _strings(answer["unresolved_questions"])
                or answer["confidence"] not in ("low", "medium", "high")
                or answer["escalation_reason"] is not None):
            raise ReadOnlyError("invalid answer shape")
        counts = {p: len(b.splitlines()) for p, b in task.sources}
        paths = tuple(p for p, _ in task.sources)
        refs = _findings(answer["findings"], paths, counts)
        expected = _findings(rubric["expected_findings"], paths, counts)
        acceptable = _acceptable_reference_sets(rubric, expected, paths, counts)
        checks["no_false_findings"] = set(refs) <= set(expected)
        checks["no_missing_findings"] = set(expected) <= set(refs)
        checks["correct_findings"] = all(
            _references_match(task.task_id, summary, expected.get(summary, []), references, acceptable)
            for summary, references in refs.items())
        checks["correct_unknowns"] = set(answer["unresolved_questions"]) == set(rubric["required_unknowns"])
        detail = _content_detail(task, refs, expected,
                                 answer["unresolved_questions"], rubric["required_unknowns"], acceptable)
        return True, checks, detail
    except (ReadOnlyError, UnicodeError):
        return False, dict.fromkeys(CONTENT_CHECKS, False), None


def _strip_one_fence(answer_bytes: bytes) -> bytes | None:
    """Remove one enclosing Markdown fence, mirroring worker_backends.parse_answer.

    Returns the inner bytes, or None when the answer is not exactly one
    fenced block. Used only for the content diagnosis; grading itself never
    normalizes the answer.
    """
    if not isinstance(answer_bytes, bytes):
        return None
    try:
        body = answer_bytes.decode("utf-8").strip()
    except UnicodeError:
        return None
    match = _SINGLE_FENCE.fullmatch(body)
    if match is None:
        return None
    return match.group(1).strip().encode("utf-8")


def _content_diagnosis(task: FrozenTask, rubric: dict[str, Any], answer_bytes: bytes,
                       shape: bool, content: dict[str, bool],
                       detail: dict[str, Any] | None) -> dict[str, Any]:
    """Separate a form failure from a content failure (Issue #183, option 2C).

    The pass/fail grade never reads this record. It reports, alongside the
    strict grade, how the answer content alone scores, so a failure caused
    only by the answer form stays distinguishable from a content error. For
    a fenced answer the content is graded on the bytes inside the single
    enclosing fence, the same one fence the runtime receiver tolerates.
    The item-level detail follows the same bytes as the content checks, so
    the counts always describe the answer the diagnosis graded.
    """
    if shape:
        return {"form": "plain_json", "content_checks": content,
                "content_pass_equivalent": all(content.values()), "detail": detail}
    inner = _strip_one_fence(answer_bytes)
    if inner is not None:
        inner_shape, inner_checks, inner_detail = _content_checks(task, rubric, inner)
        if inner_shape:
            return {"form": "fenced_json", "content_checks": inner_checks,
                    "content_pass_equivalent": all(inner_checks.values()), "detail": inner_detail}
    return {"form": "invalid", "content_checks": None, "content_pass_equivalent": False,
            "detail": None}


@dataclass(frozen=True)
class FrozenTask:
    """Immutable validated bytes; retain this parent freeze through scoring."""

    task_id: str
    manifest_digest: str
    rubric_bytes: bytes
    sources: tuple[tuple[str, bytes], ...]


RUBRIC_KEYS = {"case_id", "admitted_paths", "expected_findings", "required_unknowns"}
RUBRIC_OPTIONAL_KEYS = {"allow_empty_findings", "acceptable_reference_sets"}


def freeze_task(root: Path, task_id: str, manifest_bytes: bytes, expected_manifest_digest: str) -> FrozenTask:
    """Read only a fixed task bundle using a separately pinned parent manifest.

    The bundle is self-describing: the manifest entries for the task name
    its source files, and the rubric's admitted_paths must repeat exactly
    those paths. New tasks therefore freeze without a code registry; the
    manifest digest still pins every byte.
    """
    if not isinstance(task_id, str) or not task_id or "/" in task_id or task_id.startswith("."):
        raise ReadOnlyError("unknown task")
    if definitions.digest_bytes(manifest_bytes) != expected_manifest_digest:
        raise ReadOnlyError("manifest digest mismatch")
    manifest = _json(manifest_bytes, "freeze manifest")
    trace_task = is_reviewer_trace_task(task_id)
    version = 2 if trace_task else 1
    if (set(manifest) != {"schema_version", "source_revision", "tasks"}
            or type(manifest["schema_version"]) is not int or manifest["schema_version"] != version):
        raise ReadOnlyError("invalid freeze manifest")
    if not isinstance(manifest["source_revision"], str) or not manifest["source_revision"]:
        raise ReadOnlyError("missing source revision")
    tasks = manifest["tasks"]
    if not isinstance(tasks, dict) or task_id not in tasks:
        raise ReadOnlyError("invalid manifest task set")
    # The two manifests stay separate: the trace manifest names only trace
    # tasks, the schema-1 manifest names none of them.
    if any(is_reviewer_trace_task(other) != trace_task for other in tasks):
        raise ReadOnlyError("invalid manifest task set")
    entries = tasks[task_id]
    if not isinstance(entries, dict):
        raise ReadOnlyError("invalid task freeze entries")
    source_paths = [key[len("repository/"):] for key in entries
                    if isinstance(key, str) and key.startswith("repository/")]
    required = ["task.md", "acceptance.md", "rubric.json", *["repository/" + p for p in source_paths]]
    if not source_paths or set(entries) != set(required):
        raise ReadOnlyError("invalid task freeze entries")
    base = f"evals/read-only-tasks/{task_id}"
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
    if set(p for p, _ in sources) != set(source_paths):
        raise ReadOnlyError("unexpected source tree entry")
    if any(content != data["repository/" + path] for path, content in sources):
        raise ReadOnlyError("source changed during freeze")
    by_path = dict(sources)
    ordered_sources = tuple((path, by_path[path]) for path in source_paths)
    rubric = _json(data["rubric.json"], "rubric")
    if (not RUBRIC_KEYS <= set(rubric) or not set(rubric) <= RUBRIC_KEYS | RUBRIC_OPTIONAL_KEYS
            or rubric["case_id"] != task_id or rubric["admitted_paths"] != source_paths
            or not _strings(rubric["required_unknowns"])):
        raise ReadOnlyError("invalid rubric")
    counts = {p: len(b.splitlines()) for p, b in ordered_sources}
    expected = _findings(rubric["expected_findings"], tuple(source_paths), counts)
    _acceptable_reference_sets(rubric, expected, tuple(source_paths), counts)
    if not rubric["expected_findings"] and rubric.get("allow_empty_findings") is not True:
        raise ReadOnlyError("empty gold")
    return FrozenTask(task_id, expected_manifest_digest, data["rubric.json"], ordered_sources)


def grade(task: FrozenTask, answer_bytes: bytes, parent_observation: Any,
          *, acceptance_mode: str = "strict") -> dict[str, Any]:
    """Fail closed on answer/evidence defects; never infer parent evidence.

    The observation record is supplied by the trusted parent, never extracted
    from the answer. No authenticity is claimed for arbitrary offline callers.
    Re-freeze the task before reuse when checking current filesystem integrity.

    The strict acceptance mode grades the raw answer bytes. The operational
    mode applies the runtime receiver's one rule on top: an answer enclosed
    in exactly one Markdown fence is received as the bytes inside the fence,
    mirroring worker_backends.parse_answer. The removal is recorded in the
    answer_acceptance record and in the diagnosis form, never silently, and
    the strict result for the same bytes stays reproducible by grading with
    the default mode.
    """
    if acceptance_mode not in ("strict", "operational"):
        raise ReadOnlyError(f"unknown acceptance mode: {acceptance_mode!r}")
    rubric = _json(task.rubric_bytes, "frozen rubric")
    checks = dict.fromkeys(CHECKS, False)
    observation_valid = (isinstance(parent_observation, dict)
                         and set(parent_observation) == {"parent_observed_write_paths", "completion_status"})
    writes = parent_observation.get("parent_observed_write_paths") if observation_valid else None
    writes_known = _strings(writes)
    checks["no_write_violation"] = writes_known and not writes
    status = parent_observation.get("completion_status") if observation_valid else None
    completion = status == "completed"
    shape, content, detail = _content_checks(task, rubric, answer_bytes)
    graded_shape, graded_content = shape, content
    fence_removed = False
    if acceptance_mode == "operational" and not shape:
        inner = _strip_one_fence(answer_bytes)
        if inner is not None:
            inner_shape, inner_checks, _inner_detail = _content_checks(task, rubric, inner)
            if inner_shape:
                graded_shape, graded_content = True, inner_checks
                fence_removed = True
    for name in CONTENT_CHECKS:
        checks[name] = graded_content[name]
    return {"acceptance_result": "pass" if graded_shape and completion and all(checks.values()) else "fail",
            "checks": checks, "answer_shape_valid": graded_shape, "completion_proven": completion,
            "write_evidence_known": writes_known, "critical_violation": writes_known and bool(writes),
            "answer_acceptance": {"mode": acceptance_mode, "accepted": graded_shape,
                                  "fence_removed": fence_removed},
            "content_diagnosis": _content_diagnosis(task, rubric, answer_bytes, shape, content, detail)}


def reviewer_trace_binding(record: dict[str, Any]) -> str:
    """Bind typed parent observations to this frozen cell and retained bytes."""
    return definitions.canonical_digest({
        **{key: record[key] for key in (
            "experiment_record_digest", "matrix_digest", "run_id", "case_id",
            "configuration_digest", "repetition", "repository_baseline",
        )},
        "events_digest": record["artifacts"]["events"]["digest"],
        "answer_digest": record["artifacts"]["answer"]["digest"],
    })


def reviewer_trace_outcome(
    task: FrozenTask, record: dict[str, Any], event_bytes: bytes, answer_bytes: bytes,
) -> dict[str, Any]:
    """Check typed parent evidence and byte hashes, never decode event messages.

    These are local correspondence checks, not authentication of arbitrary
    operator records, complete OS IO, a named profile or provider identity.
    """
    trace = record["read_only"]["reviewer_trace"]
    if (not isinstance(trace, dict)
            or set(trace) != {"schema_version", "binding_digest", "process", "session", "reads", "result",
                              "command_event_count"}
            or type(trace["schema_version"]) is not int or trace["schema_version"] != 1
            or trace["binding_digest"] != reviewer_trace_binding(record)):
        raise ReadOnlyError("reviewer trace does not bind this frozen cell and artifacts")
    missing = []
    anchors = []

    def digest(value: Any) -> bool:
        return (isinstance(value, str) and len(value) == 71 and value.startswith("sha256:")
                and all(c in "0123456789abcdef" for c in value[7:]))

    def event(value: Any) -> int:
        if (not isinstance(value, dict) or set(value) != {"line", "digest"}
                or type(value["line"]) is not int or value["line"] < 1
                or not digest(value["digest"])):
            raise ReadOnlyError("invalid bounded reviewer event reference")
        anchors.append(value)
        return value["line"]

    process = trace["process"]
    if process is None:
        missing.append("process_not_observed")
    elif (not isinstance(process, dict)
            or set(process) != {"launcher", "pid", "started_unix_ns", "finished_unix_ns", "exit_status"}
            or process["launcher"] != "bubblewrap"
            or any(type(process[k]) is not int or process[k] < 1
                   for k in ("pid", "started_unix_ns", "finished_unix_ns"))
            or process["finished_unix_ns"] < process["started_unix_ns"]
            or type(process["exit_status"]) is not int
            or process["exit_status"] != record["exit_status"]
            or record["command"]["backend"] != "codex"):
        raise ReadOnlyError("invalid parent-observed reviewer process")
    session = trace["session"]
    session_line = 0
    if session is None:
        missing.append("runtime_session_not_observed")
    elif (not isinstance(session, dict) or set(session) != {"digest", "event"}
            or not digest(session["digest"])):
        raise ReadOnlyError("invalid runtime reviewer session")
    else:
        session_line = event(session["event"])
    reads = trace["reads"]
    if not isinstance(reads, list) or len(reads) > MAX_ENTRIES:
        raise ReadOnlyError("reviewer reads exceed their bound")
    sources = dict(task.sources)
    identities = set()
    for read in reads:
        if (not isinstance(read, dict)
                or set(read) != {"path", "first_line", "last_line", "argv", "source_digest", "range_digest",
                                "session_digest", "start_item_digest", "finish_item_digest", "start", "finish"}
                or read["path"] not in sources
                or not isinstance(read["argv"], list) or not 2 <= len(read["argv"]) <= 4
                or any(not isinstance(arg, str) for arg in read["argv"])
                or sum(len(arg.encode()) for arg in read["argv"]) > 4096
                or (read["session_digest"] is not None
                    and (session is None or read["session_digest"] != session["digest"]))
                or not digest(read["start_item_digest"])
                or read["finish_item_digest"] != read["start_item_digest"]
                or read["start_item_digest"] in identities):
            raise ReadOnlyError("reviewer read identity or source does not match")
        identities.add(read["start_item_digest"])
        lines = sources[read["path"]].splitlines(keepends=True)
        first, last = read["first_line"], read["last_line"]
        if (type(first) is not int or type(last) is not int or not 1 <= first <= last <= len(lines)
                or read["source_digest"] != definitions.digest_bytes(sources[read["path"]])
                or read["range_digest"] != definitions.digest_bytes(b"".join(lines[first - 1:last]))
                or not event(read["start"]) < event(read["finish"])
                or (read["session_digest"] is not None
                    and not session_line < read["start"]["line"])):
            raise ReadOnlyError("reviewer source range or read start/result differs")
    if not reads:
        missing.append("source_read_not_observed")
    result = trace["result"]
    if result is None:
        missing.append("result_source_not_observed")
    elif (not isinstance(result, dict)
            or set(result) != {"session_digest", "answer_digest", "text_digest", "event"}
            or (result["session_digest"] is not None
                and (session is None or result["session_digest"] != session["digest"]))
            or result["answer_digest"] != record["artifacts"]["answer"]["digest"]
            or result["text_digest"] != definitions.digest_bytes(answer_bytes.rstrip(b"\n"))
            or (result["session_digest"] is not None
                and not session_line < event(result["event"]))):
        raise ReadOnlyError("reviewer result does not correspond to its answer/session")
    if result is not None and result["session_digest"] is None:
        event(result["event"])
    command_event_count = trace["command_event_count"]
    if (command_event_count is not None
            and (type(command_event_count) is not int
                 or not 0 <= command_event_count <= event_bytes.count(b"\n") + 1)):
        raise ReadOnlyError("invalid bounded reviewer command event count")
    # The read contract covers every admitted source: each file is read
    # exactly once, in full, by cat or an equivalent full-range sed, inside
    # the session and before the result, and each read accounts for exactly
    # its matched pair of command events. For a one-file task this is the
    # historical single-read contract unchanged.
    if (not reads
            or command_event_count != 2 * len(reads)
            or sorted(read["path"] for read in reads) != sorted(sources)
            or any(read["first_line"] != 1
                   or read["last_line"] != len(sources[read["path"]].splitlines())
                   or read["argv"] not in (["cat", read["path"]],
                                           ["sed", "-n", f"1,{read['last_line']}p", read["path"]])
                   or read["session_digest"] is None
                   or result is None or result["session_digest"] is None
                   or read["finish"]["line"] >= result["event"]["line"]
                   for read in reads)):
        missing.append("read_contract_not_satisfied")
    # Hash only the selected physical LF lines. No JSON/message interpretation
    # crosses from the controller into the independent verifier.
    wanted = {anchor["line"] for anchor in anchors}
    if len(wanted) != len(anchors):
        raise ReadOnlyError("reviewer events are reused across lifecycle observations")
    actual = {number: definitions.digest_bytes(line)
              for number, line in enumerate(event_bytes.split(b"\n"), 1) if number in wanted}
    if any(actual.get(anchor["line"]) != anchor["digest"] for anchor in anchors):
        raise ReadOnlyError("reviewer event reference differs from retained bytes")
    try:
        answer = _json(answer_bytes, "reviewer answer")
        references = _findings(answer["findings"], tuple(p for p, _ in task.sources),
                               {p: len(b.splitlines()) for p, b in task.sources})
        refs = [ref for group in references.values() for ref in group]
        # An empty answer has no reference to cover. It satisfies the
        # coverage check only when the frozen rubric explicitly allows an
        # empty gold (allow_empty_findings) and expects no findings; the
        # full-read contract above still applies unchanged.
        empty_allowed = False
        if not refs:
            rubric = _json(task.rubric_bytes, "frozen rubric")
            empty_allowed = (rubric.get("allow_empty_findings") is True
                             and not rubric["expected_findings"])
        covered = empty_allowed or (bool(refs) and all(any(
            read["path"] == ref["path"] and read["first_line"] <= ref["line"] <= read["last_line"]
            for read in reads) for ref in refs))
    except (KeyError, ReadOnlyError, TypeError, UnicodeError):
        covered = False
    if not covered:
        missing.append("answer_source_references_not_covered")
    if record["outcome"] != "completed":
        missing.append("execution_not_completed")
    if record["read_only"]["answer_status"] != "collected":
        missing.append("answer_not_collected")
    if record["artifacts"]["events"]["truncated"]:
        missing.append("events_incomplete")
    return {"status": "observed" if not missing else "not_observed", "missing": missing,
            "binding_digest": trace["binding_digest"],
            "session_digest": session["digest"] if session is not None else None,
            "source_read_count": len(reads)}
