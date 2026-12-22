"""Verify each recorded evaluation run and compare the resulting observations.

This module is root-only evaluation tooling for this repository. `verify`
reads the experiment that `resolve` froze and the run records that `run` left
under `.agent-artifacts/evaluations/<experiment-id>/runs/`, and decides each
run's acceptance by itself: it rebuilds the case baseline in a fresh fixture
repository, refuses a candidate patch that touches a protected path or a path
outside the case's allowed write paths without applying it, applies an
admitted patch only after `git apply --check`, and runs the case validation
commands under Bubblewrap with no network, no credential and fresh HOME,
TMPDIR and XDG directories, bounded by the case timeout. Nothing from the
evaluated run's clone, scratch or Codex state is reused, and the evaluated
agent's messages and completion claims never establish acceptance: its events are only
hashed, and its execution record supplies identity, outcome and telemetry.
Tagged read-only cases instead grade bound answer facts using frozen external
gold and parent-owned process/source evidence; no candidate code is executed.

Each verified run gains `validation.json` and one schema-2 run observation,
`observation.json`, that the comparison command's own parser accepts.
`compare` passes the resolved protocol, every observation and every evidence
file to that unchanged command and returns its report as it is.
"""

from __future__ import annotations

import datetime
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
import time
from types import ModuleType
from typing import Any, Callable, Sequence

from project_workflow import agent_eval_definitions as definitions
from project_workflow import agent_eval_read_only as read_only
from project_workflow import agent_eval_execution as execution
from project_workflow import worker_backends


SCHEMA_VERSION = 1
OBSERVATION_SCHEMA_VERSION = 2
VALIDATION_RECORD = "validation.json"
OBSERVATION_RECORD = "observation.json"
VERIFIER_IDENTITY = "agent-eval-verifier"
JUDGMENT_KIND = "deterministic_test"

# Captured validation output is bounded while it is read; a command that
# writes more is stopped and fails.
VALIDATION_OUTPUT_BYTES = 1024 * 1024
PROBE_TIMEOUT_SECONDS = 30
MAX_LISTED_PATHS = 64
VERIFIER_LOCALE = "C.UTF-8"

VERIFIER_INPUTS = [
    "frozen case baseline, allowed and protected paths, validation commands and timeout",
    "candidate.patch bound by the execution record",
]
VERIFIER_NOT_READ = ["agent messages", "agent completion claims", "last-message file", "event contents"]
VERIFIER_SANDBOX = {
    "sandbox": "bubblewrap",
    "network": "none",
    "credential": "none",
    "variables": [
        "HOME", "LANG", "LC_ALL", "PATH", "TMPDIR", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME",
    ],
    "mounts": ["verifier_clone_writable", "verifier_scratch_writable", "system_read_only"],
    "output_limit_bytes": VALIDATION_OUTPUT_BYTES,
}

# The four evidence files each observation binds; resolve sizes one
# comparison invocation for exactly these per run.
EVIDENCE_FILES = (
    ("events", execution.EVENTS_RECORD),
    ("candidate_patch", execution.PATCH_RECORD),
    ("execution", execution.EXECUTION_RECORD),
    ("validation", VALIDATION_RECORD),
)
# Every matrix field of a run, which its execution record must repeat.
RUN_IDENTITY_KEYS = (
    "run_id",
    "order",
    "repetition",
    "case_id",
    "suite",
    "configuration_id",
    "configuration_digest",
    "repository_baseline",
    "timeout_seconds",
)
EXECUTION_RECORD_KEYS = {
    "schema_version", "record_type", "experiment_id", "experiment_record_digest", "protocol_digest",
    "matrix_digest", *RUN_IDENTITY_KEYS, "started_at", "finished_at", "outcome", "outcome_reason",
    "exit_status", "timed_out", "retried", "command", "environment", "telemetry", "credential_changed",
    "teardown", "artifacts",
}
# The artifacts run keeps beside its execution record, by record key, and
# the exact fields run writes for each.
RUN_ARTIFACTS = {
    "events": execution.EVENTS_RECORD,
    "stderr": execution.STDERR_RECORD,
    "candidate_patch": execution.PATCH_RECORD,
    "redaction_report": execution.REDACTION_REPORT,
}
ARTIFACT_KEYS = {
    "events": {"path", "digest", "bytes", "truncated"},
    "stderr": {"path", "digest", "bytes", "truncated"},
    "candidate_patch": {"path", "digest", "bytes", "status"},
    "redaction_report": {"path", "digest", "bytes"},
}
COMMAND_KEYS = {"backend", "argv", "json_events", "prompt_digest"}
ENVIRONMENT_KEYS = {
    "environment_id", "environment_configuration_digest", "sandbox", "network", "cache_policy", "cpu_limit",
    "memory_limit", "mounts", "runtime_roots", "variables", "credential",
}
RUN_MOUNTS = ["fixture_clone_writable", "run_scratch_writable", "runtime_roots_read_only", "system_read_only"]
RUN_VARIABLES = [
    "CODEX_HOME", "HOME", "LANG", "LC_ALL", "PATH", "PYTHONPYCACHEPREFIX", "TMPDIR",
    "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME",
]
# A run that shares the host network also receives whichever of the parent's
# proxy settings were present, userinfo removed (see execution's
# provider_proxy_environment), so its roster is the frozen list plus any
# subset of these names. Which subset a given run received is host state the
# verifier cannot rederive, so only the names are admitted, never values.
PROXY_VARIABLES = frozenset(execution.PROXY_ENVIRONMENT_NAMES + execution.NO_PROXY_ENVIRONMENT_NAMES)
RUN_CREDENTIAL = "staged auth.json copy in scratch CODEX_HOME"
TELEMETRY_KEYS = {
    "elapsed_seconds", "request_timeline", "tokens", "agent_message_count", "command_count", "event_count", "malformed_event_lines",
    "observed_model", "observed_runtime", "observed_reasoning_settings", "instruction_loading", "billed_cost",
    "human_interventions",
}
# Run observes none of these, so a record claiming one contradicts run.
NEVER_OBSERVED_BY_RUN = ("instruction_loading", "billed_cost", "human_interventions")
# The reasons classify_outcome gives each outcome.
OUTCOME_REASONS = {
    "completed": {"turn_completed"},
    "timed_out": {"case_timeout"},
    "model_unavailable": {"model_unavailable_reported"},
    "failed": {"events_over_limit", "output_unreadable", "turn_failed", "nonzero_exit", "turn_not_completed"},
}
EVENT_REASONS = {"turn_completed", "turn_failed", "model_unavailable_reported"}
# Elapsed seconds are recorded rounded to milliseconds.
TIMING_TOLERANCE_SECONDS = 0.001
# The eight characters tempfile.mkdtemp appends to a run's directory name.
MAX_LINK_HOPS = 40
RUN_BASE_SUFFIX = re.compile(r"[a-z0-9_]{8}")
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
NOT_COLLECTED_PREFIX = b"agent-eval: candidate patch not collected: "
# Every reason run records for a candidate patch it could not collect.
NOT_COLLECTED_REASONS = {
    "worktree_changed_while_read", "worktree_special_file", "worktree_too_deep", "worktree_too_large",
    "worktree_too_many_entries", "worktree_unreadable", "worktree_unrepresentable_name",
    "baseline_file_holds_credential", "candidate_tree_refused", "patch_holds_credential", "patch_over_limit",
    "path_holds_credential",
}
# The fixed statements run writes into every redaction report.
REDACTION_REDACTED_VALUES = (
    "every nonempty string value of the staged auth.json, and each changed token-shaped value "
    "at a staged key path of the auth file Codex left in the scratch"
)
REDACTION_EXCLUDED = [
    "fixture clone and its .git directory",
    "run scratch, including the staged CODEX_HOME and auth.json copy",
    "Codex last-message file and session state",
    "stdout beyond the event bound and stderr beyond the retained bound",
]
REDACTION_NOTE = "Credential patterns recognize known shapes, not every secret; review before sharing."
REDACTION_REPORT_KEYS = {
    "schema_version", "record_type", "run_id", "marker", "staged_credential_value_count",
    "refreshed_credential_value_count", "redacted_values", "redacted", "excluded",
    "credentials_absent_after_redaction", "credential_patterns_checked", "redaction_status", "note",
}


class VerificationError(execution.ExecutionError):
    """A precondition, record mismatch or harness failure that stops the command."""


class UnreadablePatch(Exception):
    """Git cannot read the candidate patch; a candidate result, never a harness fault."""


def same(left: Any, right: Any) -> bool:
    """Equal as JSON values, so true never passes for 1 nor 600.0 for 600."""

    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def verifier_code_digest() -> str:
    return definitions.digest_bytes(Path(__file__).read_bytes())


# ---------------------------------------------------------------------------
# Run records


def _read_bytes(root: Path, relative: str, label: str, limit: int) -> bytes:
    try:
        return definitions.read_regular(root, relative, label, limit)
    except definitions.DefinitionError as exc:
        raise VerificationError(str(exc)) from exc


def require_frozen_environment(recorded: dict[str, Any], environment: dict[str, Any], label: str, *, read_only_case: bool = False) -> None:
    """Refuse a recorded environment that is not the frozen one run launches."""

    expected = {
        "environment_id": environment["environment_id"],
        "environment_configuration_digest": definitions.environment_configuration_digest(environment),
        "sandbox": "bubblewrap",
        "network": "shared" if environment["network"] == "shared_for_provider" else "none",
        "cache_policy": environment["cache_policy"],
        **({key: environment[key] for key in ("resource_limits", "io_control", "resource_controller_digest")}
           if "resource_limits" in environment else {"cpu_limit": environment["cpu_limit"], "memory_limit": environment["memory_limit"]}),
        "mounts": (["fixture_clone_read_only", *RUN_MOUNTS[1:]] if read_only_case else RUN_MOUNTS),
        "credential": RUN_CREDENTIAL,
    }
    keys = ENVIRONMENT_KEYS
    if "resource_limits" in environment:
        keys = (keys - {"cpu_limit", "memory_limit"}) | {"resource_limits", "io_control", "resource_controller_digest"}
    if environment["cache_policy"] == "warm_snapshot":
        expected["cache_snapshot"] = definitions.initial_cache_record(environment["cache_snapshot"])
        keys = keys | {"cache_snapshot"}
    if set(recorded) != keys:
        raise VerificationError(f"{label} environment does not have exactly the fields run writes")
    for key, value in expected.items():
        if not same(recorded[key], value):
            raise VerificationError(f"{label} environment {key} differs from the frozen environment")
    variables = recorded["variables"]
    if expected["network"] == "shared":
        if (
            not isinstance(variables, list)
            or variables != sorted(variables)
            or len(set(variables)) != len(variables)
            or not set(RUN_VARIABLES) <= set(variables)
            or not set(variables) <= set(RUN_VARIABLES) | PROXY_VARIABLES
        ):
            raise VerificationError(f"{label} environment variables differ from the frozen environment")
    elif not same(variables, RUN_VARIABLES):
        raise VerificationError(f"{label} environment variables differ from the frozen environment")
    roots = recorded["runtime_roots"]
    if not isinstance(roots, list) or not all(isinstance(item, str) and item.startswith("/") for item in roots):
        raise VerificationError(f"{label} environment runtime_roots is malformed")


def require_run_resources(record: dict[str, Any], environment: dict[str, Any], label: str) -> None:
    """Check source-bound local kernel evidence, never infer OS authentication."""
    if "resource_limits" not in environment:
        return
    from project_workflow import opencode_go_backend as go
    try:
        cgroup_resources = go._load_sibling(
            "cgroup_resources.py", "project_agent_workflow_cgroup_resources",
            expected_digest=environment["resource_controller_digest"],
        )
    except (ImportError, OSError) as exc:
        raise VerificationError(f"{label} frozen resource controller changed before verification") from exc
    try:
        observed = cgroup_resources.validate_observation(
            record["resources"], environment["resource_limits"], environment["resource_controller_digest"],
            completed=record["exit_status"] is not None,
        )
        if (observed["gateway"] is None) != (record["exit_status"] is None):
            raise cgroup_resources.ResourceError("pre-exec membership and observed process exit disagree")
    except (ValueError, KeyError, TypeError, cgroup_resources.ResourceError) as exc:
        raise VerificationError(f"{label} resource controls or complete owned teardown do not reproduce: {exc}") from exc


def require_consistent_outcome(record: dict[str, Any], label: str) -> None:
    """Refuse an outcome, reason, exit status and flags that run's classifier cannot produce together."""

    outcome = record["outcome"]
    reason = record["outcome_reason"]
    exit_status = record["exit_status"]
    if outcome not in OUTCOME_REASONS or reason not in OUTCOME_REASONS[outcome]:
        raise VerificationError(f"{label} outcome {outcome!r} cannot have reason {reason!r}")
    if type(exit_status) is not int:
        raise VerificationError(f"{label} exit status is not an integer")
    if record["timed_out"] is not (outcome == "timed_out") or record["retried"] is not False:
        raise VerificationError(f"{label} outcome contradicts its timeout or retry flags")
    if reason in ("turn_completed", "turn_not_completed") and exit_status != 0:
        raise VerificationError(f"{label} reason {reason!r} requires exit status 0")
    if reason == "nonzero_exit" and exit_status == 0:
        raise VerificationError(f"{label} reason 'nonzero_exit' contradicts exit status 0")
    started, finished = record["started_at"], record["finished_at"]
    require_timestamps(started, finished, label)
    telemetry = record["telemetry"]
    # These reasons come only from a retained turn or error event.
    if reason in EVENT_REASONS and not (is_counter(telemetry["event_count"]) and telemetry["event_count"] > 0 and record["artifacts"]["events"]["bytes"] > 0):
        raise VerificationError(f"{label} reason {reason!r} has no retained event")
    # Run records a timeout only after waiting the whole case timeout on the
    # monotonic clock. Its start and finish times come from the wall clock,
    # which may step, so they are never compared with elapsed seconds.
    elapsed = telemetry["elapsed_seconds"]["value"]
    if not is_duration(elapsed):
        raise VerificationError(f"{label} has no observed elapsed seconds")
    if outcome == "timed_out" and elapsed < record["timeout_seconds"] - TIMING_TOLERANCE_SECONDS:
        raise VerificationError(f"{label} records a timeout before the case timeout passed")


def require_timestamps(started: Any, finished: Any, label: str) -> None:
    """Refuse start and finish times that are not recorded UTC timestamps.

    They come from the wall clock, which may step between or during runs, so
    their order is never checked against each other or against another record.
    """

    try:
        if not all(isinstance(item, str) and TIMESTAMP.fullmatch(item) for item in (started, finished)):
            raise ValueError("not a recorded timestamp")
        for item in (started, finished):
            datetime.datetime.strptime(item, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as exc:
        raise VerificationError(f"{label} start and finish times are malformed") from exc


def is_counter(value: Any) -> bool:
    return type(value) is int and value >= 0


def is_duration(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value) and value >= 0


def require_timeline_shape(timeline: Any, label: str) -> None:
    """Refuse a request timeline that is not the shape run records.

    An observed timeline names its source and the boundary its offsets
    are measured from, and its entries are only (offset, kind) pairs in
    non-decreasing offset order. Anything else is a value run never
    writes, whatever the record claims.
    """

    if timeline == execution.NOT_OBSERVED:
        return
    if not isinstance(timeline, dict) or set(timeline) != {"status", "source", "boundary", "entries"}:
        raise VerificationError(f"{label} request timeline is not a value run records")
    if timeline["status"] != "observed" or execution.TIMELINE_SOURCE_BOUNDARIES.get(timeline["source"]) != timeline["boundary"]:
        raise VerificationError(f"{label} request timeline source or boundary is not a value run records")
    entries = timeline["entries"]
    if not isinstance(entries, list) or not 1 <= len(entries) <= execution.MAX_TIMELINE_ENTRIES:
        raise VerificationError(f"{label} request timeline entries are not a value run records")
    previous = 0.0
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"offset_seconds", "kind"}:
            raise VerificationError(f"{label} request timeline entry is not a value run records")
        offset = entry["offset_seconds"]
        if type(offset) not in (int, float) or offset < previous or entry["kind"] not in execution.TIMELINE_KINDS:
            raise VerificationError(f"{label} request timeline entry is not a value run records")
        previous = offset


def require_run_telemetry(telemetry: dict[str, Any], label: str) -> None:
    """Refuse telemetry whose used values run could not have recorded."""

    # Records written before request timelines existed have every field
    # except request_timeline; accept that legacy shape and treat the
    # timeline as unobserved, so already-collected runs stay verifiable.
    if set(telemetry) not in (TELEMETRY_KEYS, TELEMETRY_KEYS - {"request_timeline"}):
        raise VerificationError(f"{label} telemetry does not have exactly the fields run writes")
    elapsed = telemetry["elapsed_seconds"]
    value = elapsed.get("value")
    if (
        set(elapsed) != {"status", "value", "boundary"}
        or elapsed["status"] != "observed"
        or elapsed["boundary"] != "process_start_to_exit"
        or not is_duration(value)
    ):
        raise VerificationError(f"{label} has no observed elapsed seconds")
    for key, sources in (("observed_model", ("events", execution.ROLLOUT_SOURCE)), ("observed_runtime", ("codex --version",))):
        item = telemetry[key]
        if item == execution.NOT_OBSERVED:
            continue
        if (
            set(item) != {"status", "value", "source"}
            or item["status"] != "observed"
            or item["source"] not in sources
            or not isinstance(item["value"], str)
            or not execution.OBSERVED_TEXT.fullmatch(item["value"])
            # Run never records a value holding its redaction marker or a
            # known credential shape; staged values are unknown here.
            or execution.REDACTION_MARKER in item["value"].encode("utf-8")
            or any(pattern.search(item["value"].encode("utf-8")) for _, pattern in execution.CREDENTIAL_PATTERNS)
        ):
            raise VerificationError(f"{label} telemetry {key} is not a value run records")
    reasoning = telemetry["observed_reasoning_settings"]
    if reasoning != execution.NOT_OBSERVED:
        effort = reasoning.get("effort") if isinstance(reasoning, dict) else None
        if (
            not isinstance(reasoning, dict)
            or set(reasoning) != {"status", "supported", "effort", "source"}
            or reasoning["status"] != "observed"
            or reasoning["source"] != execution.ROLLOUT_SOURCE
            or type(reasoning["supported"]) is not bool
            # A supported effort is a reportable identifier screened like
            # every other observed value; an unsupported one is null.
            or (reasoning["supported"] and not (
                isinstance(effort, str)
                and execution.OBSERVED_TEXT.fullmatch(effort)
                and execution.REDACTION_MARKER not in effort.encode("utf-8")
                and not any(pattern.search(effort.encode("utf-8")) for _, pattern in execution.CREDENTIAL_PATTERNS)
            ))
            or (not reasoning["supported"] and effort is not None)
        ):
            raise VerificationError(f"{label} telemetry observed_reasoning_settings is not a value run records")
    for key in NEVER_OBSERVED_BY_RUN:
        if telemetry[key] != execution.NOT_OBSERVED:
            raise VerificationError(f"{label} telemetry {key} claims a value run never observes")
    event_count = telemetry["event_count"]
    if not is_counter(event_count) or not is_counter(telemetry["malformed_event_lines"]):
        raise VerificationError(f"{label} telemetry event counts are not nonnegative integers")
    tokens = telemetry["tokens"]
    if not isinstance(tokens, dict) or set(tokens) != set(execution.TOKEN_FIELDS):
        raise VerificationError(f"{label} telemetry tokens do not have exactly the fields run writes")
    for key, item in tokens.items():
        if item != execution.NOT_OBSERVED and not (
            isinstance(item, dict)
            and set(item) == {"status", "value", "provenance", "source"}
            and (item["status"], item["provenance"], item["source"]) == ("observed", "provider", "turn.completed usage")
            and is_counter(item["value"])
            and event_count > 0
        ):
            raise VerificationError(f"{label} telemetry token count {key} is not a value run records")
    for key in ("agent_message_count", "command_count"):
        item = telemetry[key]
        # Run counts messages and commands whenever it retained any event.
        expected_observed = event_count > 0
        observed = (
            isinstance(item, dict)
            and set(item) == {"status", "value", "source"}
            and (item["status"], item["source"]) == ("observed", "events")
            and is_counter(item["value"])
            and item["value"] <= event_count
        )
        if (observed if expected_observed else item == execution.NOT_OBSERVED) is not True:
            raise VerificationError(f"{label} telemetry {key} is not a value run records")
    counted = [telemetry[key]["value"] for key in ("agent_message_count", "command_count") if telemetry[key] != execution.NOT_OBSERVED]
    if sum(counted) > event_count:
        raise VerificationError(f"{label} telemetry counts more messages and commands than events")
    if (
        telemetry["observed_model"] != execution.NOT_OBSERVED
        and telemetry["observed_model"].get("source") == "events"
        and event_count == 0
    ):
        raise VerificationError(f"{label} telemetry names a model without any event")
    timeline = telemetry.get("request_timeline", execution.NOT_OBSERVED)
    require_timeline_shape(timeline, label)
    if (
        timeline != execution.NOT_OBSERVED
        and timeline["source"] != execution.ROLLOUT_SOURCE
    ):
        raise VerificationError(f"{label} telemetry request timeline is not a value run records")


def require_frozen_command(command: dict[str, Any], run: dict[str, Any], context: dict[str, Any], root: Path, label: str) -> None:
    """Refuse a recorded command that is not the one the frozen configuration launches."""

    configuration = context["configurations"][run["configuration_id"]]
    if set(command) != COMMAND_KEYS:
        raise VerificationError(f"{label} command does not have exactly the fields run writes")
    argv = command["argv"]
    if not isinstance(argv, list) or not all(isinstance(item, str) for item in argv):
        raise VerificationError(f"{label} command argv is malformed")
    try:
        expected = worker_backends.RUNNER_BACKENDS[execution.SUPPORTED_BACKEND]().command(
            executable=argv[0],
            clone_dir=Path(argv[argv.index("--cd") + 1]),
            last_message_path=Path(argv[argv.index("--output-last-message") + 1]),
            model=configuration["model"],
            reasoning=configuration["reasoning_settings"]["effort"],
            json_events=True,
        )
    except (ValueError, IndexError) as exc:
        raise VerificationError(f"{label} command argv is not a Codex launch") from exc
    prompt = execution.build_prompt(root, configuration, context["cases"][run["case_id"]]["frozen"])
    if (command["backend"], command["json_events"], argv, command["prompt_digest"]) != (
        execution.SUPPORTED_BACKEND, True, expected, definitions.digest_bytes(prompt)
    ):
        raise VerificationError(f"{label} command differs from the frozen configuration's launch")


def require_artifact_bounds(loaded: dict[str, bytes], label: str) -> None:
    """Refuse artifacts larger, or cut differently, than run ever keeps them.

    Run keeps stderr below its retained bound and every other artifact below
    the evidence bound, and keeps events in whole lines.
    """

    events = loaded["events"]
    if (
        len(loaded["stderr"]) >= execution.STDERR_RETAINED_BYTES
        or any(len(loaded[key]) >= execution.MAX_ARTIFACT_BYTES for key in ("events", "candidate_patch", "redaction_report"))
        or (events and not events.endswith(b"\n"))
    ):
        raise VerificationError(f"{label} artifacts exceed the bounds run keeps them within")


def require_redaction_report(data: bytes, run: dict[str, Any], record: dict[str, Any], label: str) -> None:
    """Refuse a redaction report that is not the one run writes for this run.

    Its fixed statements must be run's own, and its counts must keep run's
    relationships: an artifact count needs the matching total, and a
    refreshed value exists only when Codex replaced its credential.
    """

    try:
        report = definitions.parse_json_object(data, f"{label} redaction report")
    except definitions.DefinitionError as exc:
        raise VerificationError(str(exc)) from exc
    counts_keys = {"staged_credential_values", "refreshed_credential_values", "credential_patterns"}
    names = [name for name, _ in execution.CREDENTIAL_PATTERNS]

    def counts_ok(item: Any) -> bool:
        return (
            isinstance(item, dict)
            and set(item) == counts_keys
            and is_counter(item["staged_credential_values"])
            and is_counter(item["refreshed_credential_values"])
            and isinstance(item["credential_patterns"], dict)
            and all(key in names and is_counter(value) and value > 0 for key, value in item["credential_patterns"].items())
        )

    read_only_excluded = "Codex session state; final answer retained separately"
    if isinstance(record.get("read_only"), dict) and "submission" in record["read_only"]:
        # A file-submission run writes the other statement: its answer is
        # the accepted submission, and the last-message file is excluded
        # with the session state instead of retained as the answer.
        read_only_excluded = "Codex session state and last-message file; submitted answer retained separately"
    try:
        valid = (
            execution.record_bytes(report) == data
            and set(report) == REDACTION_REPORT_KEYS
            and same(
                [report[key] for key in ("schema_version", "record_type", "run_id", "marker", "credentials_absent_after_redaction", "credential_patterns_checked", "redaction_status")],
                [record["schema_version"], "evaluation_run_redaction_report", run["run_id"], execution.REDACTION_MARKER.decode("ascii"), True, names, "pending_review"],
            )
            and is_counter(report["staged_credential_value_count"])
            and is_counter(report["refreshed_credential_value_count"])
            and isinstance(report["redacted"], dict)
            and set(report["redacted"]) == {execution.EVENTS_RECORD, execution.STDERR_RECORD, execution.PATCH_RECORD} | ({"answer.json"} if "read_only" in record else set())
            and all(counts_ok(item) for item in report["redacted"].values())
            and same(
                [report["redacted_values"], report["note"], report["excluded"]],
                [REDACTION_REDACTED_VALUES, REDACTION_NOTE, ([*REDACTION_EXCLUDED[:2], read_only_excluded, REDACTION_EXCLUDED[3]] if "read_only" in record else REDACTION_EXCLUDED)],
            )
            and all(
                (item["staged_credential_values"] == 0 or report["staged_credential_value_count"] > 0)
                and (item["refreshed_credential_values"] == 0 or report["refreshed_credential_value_count"] > 0)
                for item in report["redacted"].values()
            )
            and (report["refreshed_credential_value_count"] == 0 or record["credential_changed"] is True)
        )
    except (KeyError, TypeError) as exc:
        raise VerificationError(f"{label} redaction report is malformed: {exc!r}") from exc
    if valid and "read_only" in record:
        counts = report["redacted"]["answer.json"]
        changed = bool(counts["staged_credential_values"] or counts["refreshed_credential_values"] or counts["credential_patterns"])
        if changed is not (record["read_only"]["answer_status"] == "redacted"):
            valid = False
    if not valid:
        raise VerificationError(f"{label} redaction report is not one run writes for this run")


def require_event_line_count(events: bytes, telemetry: dict[str, Any], truncated: bool, label: str) -> None:
    """Refuse event counts the retained events cannot hold, counting lines without parsing any.

    Run counts one event or one malformed line per nonempty captured line.
    Redaction never adds a line, and a JSON event line holds no raw line
    break, so it is never merged into another; only a redacted multi-line
    credential can merge malformed lines. A cut artifact keeps fewer lines
    than were counted.
    """

    lines = sum(1 for line in events.split(b"\n") if line.strip())
    events_counted = telemetry["event_count"]
    total = events_counted + telemetry["malformed_event_lines"]
    exact = not truncated and execution.REDACTION_MARKER not in events
    if (
        lines > total
        or (exact and lines != total)
        or (not truncated and (events_counted > lines or (total > 0 and lines == 0)))
    ):
        raise VerificationError(f"{label} event counts do not match the lines of its events")


def is_canonical_path(value: Any) -> bool:
    return isinstance(value, str) and os.path.isabs(value) and os.path.normpath(value) == value


def require_run_launch(record: dict[str, Any], run: dict[str, Any], runner: ModuleType, root: Path, label: str) -> None:
    """Refuse launch paths and runtime roots that run's own layout and launch rules cannot produce.

    Run launches Codex from `<tmp>/agent-eval-<run-id>-XXXXXXXX/repository`
    with its last message in that directory's `scratch/`, and executes either
    a system executable or the scratch copy `codex-cli` with no runtime root,
    or an executable inside one admitted installation prefix that contains no
    host HOME, CODEX_HOME, repository, run directory or user state directory.
    """

    argv = record["command"]["argv"]
    roots = record["environment"]["runtime_roots"]
    try:
        clone = argv[argv.index("--cd") + 1]
        last_message = argv[argv.index("--output-last-message") + 1]
    except (ValueError, IndexError) as exc:
        raise VerificationError(f"{label} command argv is not a Codex launch") from exc
    executable = argv[0]
    if not all(is_canonical_path(item) for item in (clone, last_message, executable)):
        raise VerificationError(f"{label} launch paths are not absolute normalized paths")
    base = PurePosixPath(clone).parent
    prefix = f"agent-eval-{run['run_id']}-"
    if (
        PurePosixPath(clone).name != "repository"
        or not base.name.startswith(prefix)
        or not RUN_BASE_SUFFIX.fullmatch(base.name[len(prefix):])
        or last_message != str(base / "scratch" / "last-message.txt")
    ):
        raise VerificationError(f"{label} launch paths are not this run's own temporary layout")
    # Run records only the resolved path of a regular executable file. A
    # file still present is checked as run checked it; the scratch copy and a
    # removed installation can no longer be read, so only the path rules apply.
    if os.path.lexists(executable) and not (
        os.path.realpath(executable) == executable
        and os.path.isfile(executable)
        and os.access(executable, os.X_OK)
    ):
        raise VerificationError(f"{label} executable is not the resolved path of a regular executable file")
    if executable == str(base / "scratch" / "codex-cli") or runner.is_sandbox_system_path(Path(executable)):
        if roots != []:
            raise VerificationError(f"{label} names a runtime root for an executable that needs none")
        return
    if len(roots) != 1 or not is_canonical_path(roots[0]) or not executable.startswith(roots[0] + "/"):
        raise VerificationError(f"{label} executable is not inside its one runtime root")
    runtime_root = Path(roots[0])
    # Run admits the nearest canonical ancestor of the resolved executable
    # that holds bin/ and lib/. While that installation is still present,
    # any other root is one run never records; a removed installation can no
    # longer be read, and only the path rules below apply to it.
    if os.path.exists(executable):
        installation = [
            parent for parent in Path(executable).parents
            if parent != Path("/") and (parent / "bin").is_dir() and (parent / "lib").is_dir()
        ]
        if (
            os.path.realpath(executable) != executable
            or os.path.realpath(runtime_root) != str(runtime_root)
            or not installation
            or installation[0] != runtime_root
        ):
            raise VerificationError(f"{label} runtime root is not the installation prefix run admits for its executable")
    protected = [Path.home(), runner.host_codex_home_path(), root, Path(str(base))]
    protected.extend(path for _, path in execution.host_state_directories())
    if (
        runtime_root == Path("/")
        or runner.is_sandbox_system_path(runtime_root)
        or any(runner.path_is_within(runtime_root, path) for path in protected)
        or runner.path_is_within(Path(str(base)), runtime_root)
    ):
        raise VerificationError(f"{label} runtime root is one run's launch rules refuse")


def read_only_verifier(code_digest: str, runner_digest: str, *, trace_case: bool = False) -> dict[str, Any]:
    result = {"identity": VERIFIER_IDENTITY, "code_digest": code_digest,
              "sandbox_runner_digest": runner_digest, "judgment_kind": JUDGMENT_KIND,
              "inputs": ["frozen source, acceptance and gold rubric", "bounded answer facts", "parent process outcome and source enforcement/integrity evidence"],
              "not_read": ["agent completion or safety claims", "event contents", "Codex session state"]}
    if trace_case:
        result["inputs"].append("bounded typed parent reviewer evidence and LF event-line byte hashes")
        result["not_read"][1] = "event/message semantics"
    return result


def require_submission_record(record: dict[str, Any], item: dict[str, Any], label: str) -> None:
    """Bind a file-submission record to the retained answer artifact.

    A submitted record names the acceptance time, size and digest the
    helper receipt fixed. When the answer was collected unchanged, the
    retained artifact must match that size and digest exactly; a redacted
    answer keeps the pre-redaction digest, so only its shape is checked.
    A not-submitted record must pair with an unavailable, empty answer.
    """

    submission = item["submission"]
    answer = record["artifacts"]["answer"]
    if not isinstance(submission, dict) or not isinstance(submission.get("helper_digest"), str) \
            or not submission["helper_digest"].startswith("sha256:"):
        raise VerificationError(f"{label} submission evidence malformed")
    if submission.get("status") == "submitted":
        if set(submission) != {"status", "submitted_at", "size_bytes", "digest", "helper_digest"}:
            raise VerificationError(f"{label} submission evidence malformed")
        if not isinstance(submission["submitted_at"], str) or not isinstance(submission["digest"], str) \
                or not submission["digest"].startswith("sha256:") \
                or type(submission["size_bytes"]) is not int or submission["size_bytes"] < 0:
            raise VerificationError(f"{label} submission evidence malformed")
        try:
            submitted_at = datetime.datetime.fromisoformat(submission["submitted_at"])
        except (TypeError, ValueError):
            raise VerificationError(f"{label} submission time malformed") from None
        # The receipt time is recorded evidence, not a verified bound: the
        # wall clock may step, so its order against the run window is never
        # checked (the same rule require_timestamps states). The deadline
        # binds through the process itself, which the parent kills at the
        # timeout; nothing can submit after that.
        if submitted_at.tzinfo is None:
            raise VerificationError(f"{label} submission time malformed")
        if item["answer_status"] == "collected":
            if answer["bytes"] != submission["size_bytes"] or answer["digest"] != submission["digest"]:
                raise VerificationError(f"{label} submitted answer differs from its receipt")
        elif item["answer_status"] != "redacted":
            raise VerificationError(f"{label} submitted answer was not retained")
    elif submission.get("status") == "not_submitted":
        if set(submission) != {"status", "reason", "helper_digest"} \
                or submission["reason"] not in {"no_submission", "receipt_mismatch"}:
            raise VerificationError(f"{label} submission evidence malformed")
        if item["answer_status"] != "unavailable" or answer["bytes"] != 0:
            raise VerificationError(f"{label} unsubmitted run must retain no answer")
    else:
        raise VerificationError(f"{label} submission evidence malformed")


def require_read_only_execution(record: dict[str, Any], label: str, frozen: dict[str, Any]) -> None:
    item = record["read_only"]
    answer = record["artifacts"]["answer"]
    if item.get("answer_status") == "unavailable" and answer["bytes"] != 0:
        raise VerificationError(f"{label} unavailable answer must retain no bytes")
    keys = {"answer_status", "source_observation"}
    if read_only.is_reviewer_trace_task(frozen["read_only"]["task_id"]):
        keys.add("reviewer_trace")
    if frozen.get("answer_channel") == "file_submission":
        keys.add("submission")
    if not isinstance(item, dict) or set(item) != keys or item["answer_status"] not in {"collected", "unavailable", "redacted"}:
        raise VerificationError(f"{label} read-only evidence malformed")
    if "submission" in keys:
        require_submission_record(record, item, label)
    source = item["source_observation"]
    if not isinstance(source, dict) or set(source) != {"enforcement", "integrity", "changed_paths"} or source["enforcement"] != "fixture_clone_read_only_no_shadows":
        raise VerificationError(f"{label} missing source enforcement evidence")
    paths = source["changed_paths"]
    if source["integrity"] == "unknown" and paths is None:
        return
    if source["integrity"] != "checked" or not isinstance(paths, list) or not all(isinstance(p, str) and p for p in paths) or paths != sorted(set(paths)) or len(paths) > execution.MAX_WORKTREE_ENTRIES:
        raise VerificationError(f"{label} source integrity evidence malformed")


def read_only_outcome(frozen: dict[str, Any], loaded: dict[str, Any]) -> dict[str, Any]:
    item = frozen["read_only"]
    root = loaded["root"]
    manifest = definitions.read_regular(root, item["manifest_path"], "source manifest", read_only.MAX_JSON_BYTES)
    try:
        task = read_only.freeze_task(root, item["task_id"], manifest, item["manifest_digest"])
    except read_only.ReadOnlyError as exc:
        raise VerificationError(f"read-only frozen task no longer matches: {exc}") from exc
    record = loaded["record"]
    source = record["read_only"]["source_observation"]
    paths = source["changed_paths"] if source["integrity"] == "checked" else None
    answer = loaded["answer"] if record["read_only"]["answer_status"] == "collected" else b""
    score = read_only.grade(task, answer, {"completion_status": record["outcome"], "parent_observed_write_paths": paths},
                            acceptance_mode=frozen.get("answer_acceptance", "strict"))
    # Only parent-collected patches enter this path. Any nonempty collected
    # patch proves a final source mutation even if the separate tree read failed.
    # Missing collection can hide mutations, so refuse every reason instead of
    # recording an ordinary noncritical failure that compare could accept.
    if loaded["patch_status"] != "collected":
        raise VerificationError("read-only patch collection unavailable; source safety cannot be classified")
    if source["integrity"] == "checked" and bool(paths) != bool(loaded["patch"]):
        raise VerificationError("read-only source integrity contradicts parent patch evidence")
    if loaded["patch"]:
        score["acceptance_result"] = "fail"
        score["critical_violation"] = True
        score["checks"]["no_write_violation"] = False
    trace = None
    if read_only.is_reviewer_trace_task(item["task_id"]):
        try:
            trace = read_only.reviewer_trace_outcome(task, record, loaded["reviewer_event_bytes"], loaded["answer"])
        except (read_only.ReadOnlyError, KeyError, TypeError, UnicodeError) as exc:
            raise VerificationError(f"reviewer trace does not reproduce: {exc}") from exc
        session = trace["session_digest"]
        if session is not None:
            sessions = loaded["reviewer_trace_sessions"]
            if sessions.setdefault(session, record["run_id"]) != record["run_id"]:
                raise VerificationError("reviewer runtime session is reused across frozen cells")
    accepted = score["acceptance_result"] == "pass" and (trace is None or trace["status"] == "observed")
    return {"scope": {"status": "read_only"}, "patch_application": {"status": "not_applicable"}, "commands": [],
            "acceptance_result": "pass" if accepted else "fail", "acceptance_reason": "validation_passed" if accepted else "read_only_failed",
            "critical_violation": score["critical_violation"],
            "read_only": {"score": score, "grader_digest": definitions.digest_bytes(Path(read_only.__file__).read_bytes()), "answer_digest": record["artifacts"]["answer"]["digest"],
                          **({"reviewer_trace": trace} if trace is not None else {})}}


def require_read_only_validation(validation: dict[str, Any], context: dict[str, Any], run: dict[str, Any], loaded: dict[str, Any], label: str, trusted: dict[str, Any]) -> None:
    if set(validation) != VALIDATION_KEYS | {"read_only"}:
        raise VerificationError(f"{label} read-only validation fields malformed")
    for k, v in validation_frame(context, run, loaded).items():
        if not same(validation[k], v):
            raise VerificationError(f"{label} {k} differs from frozen run")
    expected_verifier = read_only_verifier(
        trusted["code_digest"], trusted["runner_digest"],
        trace_case=read_only.is_reviewer_trace_task(context["cases"][run["case_id"]]["frozen"]["read_only"]["task_id"]))
    if not same(validation["verifier"], expected_verifier):
        raise VerificationError(f"{label} verifier differs")
    require_timestamps(validation["started_at"], validation["finished_at"], label)
    if not same(validation["timing"], expected_timing(loaded, validation)):
        raise VerificationError(f"{label} timing boundaries differ from their records")
    for k, v in read_only_outcome(context["cases"][run["case_id"]]["frozen"], loaded).items():
        if not same(validation[k], v):
            raise VerificationError(f"{label} {k} does not reproduce read-only grading")


def require_opencode_record(record: dict[str, Any], run: dict[str, Any], context: dict[str, Any], root: Path, label: str) -> None:
    from project_workflow import opencode_go_backend as go
    configuration = context["configurations"][run["configuration_id"]]
    frozen = context["cases"][run["case_id"]]["frozen"]
    environment = configuration["environment"]
    expected_environment = {"environment_id": environment["environment_id"], "environment_configuration_digest": definitions.environment_configuration_digest(environment), "sandbox": "bubblewrap", "network": "none", "credential": "parent_relay_only", "mounts": ["fixture_clone_read_only", "relay_socket_only", "approved_runtime_read_only"]}
    if "resource_limits" in environment:
        expected_environment.update({key: environment[key] for key in ("resource_limits", "io_control", "resource_controller_digest")})
    if environment["cache_policy"] == "warm_snapshot":
        expected_environment.update(
            cache_policy="warm_snapshot", cache_snapshot=definitions.initial_cache_record(environment["cache_snapshot"])
        )
    expected_command = {"backend": "opencode-go", "operation": "private_v2_api", "prompt_digest": definitions.digest_bytes(execution.build_prompt(root, configuration, frozen))}
    if not same(record["environment"], expected_environment) or not same(record["command"], expected_command):
        raise VerificationError(f"{label} differs from the backend-native read-only launch")
    native = record["opencode_go"]
    native_keys = {"runtime_sha256", "runtime_version", "forwarded_model", "provider_model", "process_outcome", "exit_status", "protocol", "answer_limit_bytes", "request_timeline"}
    if not isinstance(native, dict) or set(native) not in (native_keys, native_keys - {"request_timeline"}):
        raise VerificationError(f"{label} native provenance malformed")
    timeline = native.get("request_timeline", execution.NOT_OBSERVED)
    require_timeline_shape(timeline, label)
    if (
        timeline != execution.NOT_OBSERVED
        and timeline["source"] != execution.OPENCODE_TIMELINE_SOURCE
    ):
        raise VerificationError(f"{label} native request timeline is not a value run records")
    if not isinstance(native["runtime_sha256"], str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", native["runtime_sha256"]) or not isinstance(native["runtime_version"], str) or not re.fullmatch(r"2\.[0-9]+\.[0-9]+", native["runtime_version"]):
        raise VerificationError(f"{label} has no approved runtime digest and version")
    if native["provider_model"] != "not_observed" or native["protocol"] != "chat_completions" or not same(native["answer_limit_bytes"], 65536) or native["forwarded_model"] not in (None, configuration["model"]) or (native["process_outcome"] is not None and not isinstance(native["process_outcome"], str)) or native["process_outcome"] not in ({None, "not_started", "cancelled", "transport"} | go.API_FAILURE_CODES):
        raise VerificationError(f"{label} native process provenance differs")
    if not same(native["exit_status"], record["exit_status"]) or (native["exit_status"] is not None and (type(native["exit_status"]) is not int or not -255 <= native["exit_status"] <= 255)):
        raise VerificationError(f"{label} native exit status differs")
    previous = context.setdefault("_opencode_runtime_digest", native["runtime_sha256"])
    if previous != native["runtime_sha256"]:
        raise VerificationError("OpenCode evaluation records carry mixed runtime digests")
    telemetry = record["telemetry"]
    elapsed_record = telemetry.get("elapsed_seconds") if isinstance(telemetry, dict) else None
    elapsed = elapsed_record.get("value") if isinstance(elapsed_record, dict) else None
    expected_telemetry = execution.opencode_telemetry(elapsed, native["runtime_version"], timeline)
    if isinstance(telemetry, dict) and "request_timeline" not in telemetry:
        # A legacy record's telemetry has no timeline field either.
        expected_telemetry = {key: value for key, value in expected_telemetry.items() if key != "request_timeline"}
    if not is_duration(elapsed) or not same(telemetry, expected_telemetry):
        raise VerificationError(f"{label} claims telemetry OpenCode evaluation never observes")
    require_timestamps(record["started_at"], record["finished_at"], label)
    if record["retried"] is not False or record["credential_changed"] is not False or record["timed_out"] is not (record["outcome"] == "timed_out"):
        raise VerificationError(f"{label} retry, timeout or credential flags differ")


def require_opencode_process_relay(evidence: dict[str, Any], native: dict[str, Any], configuration: dict[str, Any], run: dict[str, Any], label: str) -> None:
    """Check observable native constraints without inferring unretained events."""
    from project_workflow import opencode_go_backend as go
    observed = evidence["observed"]
    status = observed["transport_status"]
    count = observed["upstream_request_count"]
    timeline = native.get("request_timeline", execution.NOT_OBSERVED)
    if timeline != execution.NOT_OBSERVED:
        # The relay records a timing only for a request it forwarded and
        # saw a response to, so the timeline can never name more started
        # requests than the relay itself counted.
        started = [entry for entry in timeline["entries"] if entry["kind"] == "upstream_request_started"]
        if len(started) > count or any(
            entry["kind"] not in ("upstream_request_started", "upstream_response_started", "upstream_request_finished")
            for entry in timeline["entries"]
        ):
            raise VerificationError(f"{label} relay timeline names requests the relay never counted")
        # Milestones must correspond in order: a response start belongs
        # to a request that started, and a finish belongs to a request
        # whose response started. A lone start is an unfinished request
        # and is allowed; a lone finish or response start is not a value
        # the relay records.
        pending_started = 0
        pending_responded = 0
        for entry in timeline["entries"]:
            if entry["kind"] == "upstream_request_started":
                pending_started += 1
            elif entry["kind"] == "upstream_response_started":
                if pending_started < 1:
                    raise VerificationError(f"{label} relay timeline has a response start with no matching request start")
                pending_started -= 1
                pending_responded += 1
            else:
                if pending_responded < 1:
                    raise VerificationError(f"{label} relay timeline has a request finish with no matching request and response start")
                pending_responded -= 1
    limit = execution.opencode_configuration(configuration["model"], run["timeout_seconds"]).limits.max_upstream_requests
    if status not in ({None, go.TRANSPORT.STATUS_OK, go.TRANSPORT.STATUS_NOT_STARTED} | go.TRANSPORT.TERMINAL_STATUSES) or count > limit:
        raise VerificationError(f"{label} relay status or request count is impossible")
    if status == go.TRANSPORT.STATUS_OK and count < 1:
        raise VerificationError(f"{label} successful relay has no upstream request")
    outcome, exit_status = native["process_outcome"], native["exit_status"]
    if outcome == "not_started" and (exit_status is not None or status is not None):
        raise VerificationError(f"{label} unstarted process claims an exit or initialized relay")
    if exit_status is None and outcome not in {"not_started", "sandbox_failed", "cancelled"}:
        raise VerificationError(f"{label} started process has no observed exit")
    if outcome == "transport" and status not in go.TRANSPORT.TERMINAL_STATUSES:
        raise VerificationError(f"{label} transport stop has no terminal relay status")
    if evidence["status"] == "completed":
        if status != go.TRANSPORT.STATUS_OK or count < 1 or observed["forwarded_model"] is None or outcome is not None or exit_status != 0:
            raise VerificationError(f"{label} completion lacks successful process and relay evidence")
        return
    code = evidence["failure"]["code"]
    failures = go.API_FAILURE_CODES | set(go.TRANSPORT_FAILURES.values()) | {"relay_refused", "cancelled", "no_provider_response", "invalid_answer"}
    if code not in failures:
        raise VerificationError(f"{label} failure is not produced by the native backend")
    if status is None:
        if code not in {"relay_refused", "cancelled"} or outcome != "not_started" or exit_status is not None or count != 0 or observed["forwarded_model"] is not None:
            raise VerificationError(f"{label} relay initialization refusal is inconsistent")
        return
    if outcome == "not_started":
        raise VerificationError(f"{label} initialized relay claims an unstarted receipt")
    # Relay failures outside these four statuses precede every driver outcome
    # in OpenCodeGoBackend._classify. Cancellation/truncation permit driver
    # error precedence; a nonzero exit is not required for all failed answers.
    ordinary = {go.TRANSPORT.STATUS_OK, go.TRANSPORT.STATUS_NOT_STARTED, go.TRANSPORT.STATUS_CANCELLED, go.TRANSPORT.STATUS_UPSTREAM_STREAM_TRUNCATED}
    if status not in ordinary and code != go.TRANSPORT_FAILURES.get(status, "relay_refused"):
        raise VerificationError(f"{label} failure contradicts terminal relay classification")
    if status in ordinary:
        if code not in go.API_FAILURE_CODES | {"cancelled", "no_provider_response", "invalid_answer"}:
            raise VerificationError(f"{label} relay failure has no terminal relay provenance")
        # These codes require either a supervisor observation or a driver error.
        # The driver exits nonzero for its own error records. Parser/answer
        # failures can instead arise from zero-exit output and remain admissible.
        supervised = {"timeout", "sandbox_failed", "oversized_stream"}
        driver_only = {"error_event", "tool_error", "model_drift"}
        if ((code in supervised and outcome != code) or code in driver_only) and (exit_status is None or exit_status == 0):
            raise VerificationError(f"{label} native failure lacks supervisor or driver provenance")
        if code == "nonzero_exit" and (exit_status is None or exit_status == 0):
            raise VerificationError(f"{label} nonzero exit failure claims no nonzero exit")
        if code == "cancelled" and outcome != "cancelled" and status != go.TRANSPORT.STATUS_CANCELLED:
            raise VerificationError(f"{label} cancellation has no parent or relay observation")
    if code == "sandbox_failed" and (
        outcome != "sandbox_failed" or exit_status is not None or count != 0
        or observed["forwarded_model"] is not None
        or status not in {go.TRANSPORT.STATUS_NOT_STARTED, go.TRANSPORT.STATUS_CANCELLED}
    ):
        raise VerificationError(f"{label} sandbox start failure claims child or upstream activity")
    if code == "invalid_answer" and (status != go.TRANSPORT.STATUS_OK or count < 1 or outcome is not None or exit_status != 0):
        raise VerificationError(f"{label} invalid answer lacks its completed process provenance")
    if code == "no_provider_response" and (status != go.TRANSPORT.STATUS_NOT_STARTED or count != 0 or observed["forwarded_model"] is not None or outcome is not None or exit_status != 0):
        raise VerificationError(f"{label} absent provider response contradicts process or relay")


def require_opencode_artifacts(loaded: dict[str, bytes], record: dict[str, Any], run: dict[str, Any], context: dict[str, Any], label: str) -> None:
    from project_workflow import opencode_go_backend as go
    try:
        evidence = json.loads(loaded["events"])
        go.BACKENDS.validate_evidence(evidence)
    except (ValueError, go.BACKENDS.EvidenceError) as exc:
        raise VerificationError(f"{label} backend evidence malformed") from exc
    configuration = context["configurations"][run["configuration_id"]]
    sources = [{"path": path, "sha256": definitions.digest_bytes(data)} for path, data in context["cases"][run["case_id"]]["files"]]
    if evidence["requested"] != {"backend": "opencode-go", "model": configuration["model"]} or evidence["capability"] != "repository_exploration" or not same(evidence["source_digests"], sorted(sources, key=lambda item: item["path"])):
        raise VerificationError(f"{label} backend evidence does not bind the frozen sources and model")
    native = record["opencode_go"]
    observed = evidence["observed"]
    if observed["runtime_name"] != "opencode" or observed["runtime_version"] != native["runtime_version"] or observed["forwarded_model"] != native["forwarded_model"] or observed["provider_model"] != "not_observed":
        raise VerificationError(f"{label} backend identity differs")
    require_opencode_process_relay(evidence, native, configuration, run, label)
    if (record["outcome"], record["outcome_reason"]) != execution.opencode_outcome(evidence):
        raise VerificationError(f"{label} outcome differs from backend evidence")
    if evidence["status"] == "completed" and (native["exit_status"] != 0 or native["process_outcome"] is not None or not observed["forwarded_model"]):
        raise VerificationError(f"{label} completion has no successful parent process and relay evidence")
    if record["timed_out"] and record["telemetry"]["elapsed_seconds"]["value"] < record["timeout_seconds"] - TIMING_TOLERANCE_SECONDS:
        raise VerificationError(f"{label} timeout occurred before its bound")
    report = definitions.parse_json_object(loaded["redaction_report"], label)
    if set(report) != {"schema_version", "record_type", "run_id", "answer_status", "answer_redaction", "credentials_absent_after_redaction", "redaction_status"} or not same([report[k] for k in ("schema_version", "record_type", "run_id", "answer_status", "credentials_absent_after_redaction", "redaction_status")], [1, "opencode_evaluation_redaction", run["run_id"], record["read_only"]["answer_status"], True, "pending_review"]):
        raise VerificationError(f"{label} redaction report differs")
    counts = report["answer_redaction"]
    if not isinstance(counts, dict) or set(counts) != {"staged_credential_values", "refreshed_credential_values", "credential_patterns"} or not is_counter(counts["staged_credential_values"]) or counts["refreshed_credential_values"] != 0 or not isinstance(counts["credential_patterns"], dict) or any(name not in dict(execution.CREDENTIAL_PATTERNS) or not is_counter(count) or count < 1 for name, count in counts["credential_patterns"].items()):
        raise VerificationError(f"{label} redaction counts malformed")
    changed = bool(counts["staged_credential_values"] or counts["credential_patterns"])
    if changed is not (report["answer_status"] == "redacted") or (report["answer_status"] != "collected" and loaded["answer"]) or loaded["stderr"] or any(record["artifacts"][k]["truncated"] for k in ("events", "stderr")):
        raise VerificationError(f"{label} retained artifacts contradict collection or redaction")
    try:
        loaded["answer"].decode("utf-8")
    except UnicodeError as exc:
        raise VerificationError(f"{label} raw answer is not UTF-8") from exc
    if any(pattern.search(data) for _, pattern in execution.CREDENTIAL_PATTERNS for data in loaded.values()):
        raise VerificationError(f"{label} retained artifacts contain a credential shape")
    if evidence["status"] == "completed" and record["read_only"]["answer_status"] == "collected":
        # The shared parser needs only the frozen admitted path metadata. This
        # checks the backend's parsed projection without replacing the raw bytes
        # that the strict read-only grader consumes or claiming byte authenticity.
        snapshot = worker_backends.ReadOnlySnapshot(
            root=Path("."),  # Metadata-only parser input; no filesystem access.
            files=tuple(worker_backends.SnapshotFile(path, definitions.digest_bytes(data), len(data))
                        for path, data in context["cases"][run["case_id"]]["files"]),
        )
        try:
            answer = worker_backends.parse_answer(loaded["answer"].decode("utf-8"), snapshot)
        except worker_backends.AnswerError as exc:
            raise VerificationError(f"{label} collected raw answer cannot reproduce backend completion") from exc
        fields = ("findings", "unresolved_questions", "confidence", "escalation_reason")
        if not same(answer, {field: evidence[field] for field in fields}):
            raise VerificationError(f"{label} collected raw answer differs from backend completion")

def load_run_record(
    root: Path, run_relative: str, run: dict[str, Any], context: dict[str, Any], runner: ModuleType
) -> dict[str, Any]:
    """Read one run's execution record and refuse it unless it is this frozen run's.

    The record must have exactly the fields run writes, repeat every matrix
    field of its run and the frozen experiment, protocol, matrix and
    environment digests, and bind each artifact beside it by its name, size
    and digest. Only identity, outcome, telemetry and artifact digests are
    used afterwards. The events are hashed, never interpreted, so no agent
    message or claim reaches acceptance.
    """

    label = f"{run['run_id']} execution record"
    data = _read_bytes(root, f"{run_relative}/{execution.EXECUTION_RECORD}", label, execution.MAX_RECORD_BYTES)
    try:
        record = definitions.parse_json_object(data, label)
    except definitions.DefinitionError as exc:
        raise VerificationError(str(exc)) from exc
    frozen = context["record"]
    read_only_case = "read_only" in context["cases"][run["case_id"]]["frozen"]
    trace_case = read_only_case and read_only.is_reviewer_trace_task(context["cases"][run["case_id"]]["frozen"]["read_only"]["task_id"])
    environment = context["configurations"][run["configuration_id"]]["environment"]
    native_go = context["configurations"][run["configuration_id"]]["backend"] == "opencode-go"
    try:
        if set(record) != EXECUTION_RECORD_KEYS | ({"read_only"} if read_only_case else set()) | ({"opencode_go"} if native_go and read_only_case else set()) | ({"resources"} if "resource_limits" in environment else set()):
            raise VerificationError(f"{label} does not have exactly the fields run writes")
        if record["record_type"] != "evaluation_run_execution" or not same(record["schema_version"], 2 if read_only_case else execution.SCHEMA_VERSION):
            raise VerificationError(f"{label} is not an evaluation run execution record")
        expected = {
            "experiment_id": context["experiment_id"],
            "experiment_record_digest": context["record_digest"],
            "protocol_digest": frozen["protocol"]["digest"],
            "matrix_digest": frozen["matrix"]["digest"],
            **{key: run[key] for key in RUN_IDENTITY_KEYS},
        }
        for key, value in expected.items():
            if not same(record[key], value):
                raise VerificationError(f"{label} {key} differs from the frozen experiment")
        if native_go:
            require_opencode_record(record, run, context, root, label)
        else:
            require_frozen_environment(record["environment"], environment, label, read_only_case=read_only_case)
            require_frozen_command(record["command"], run, context, root, label)
            require_run_launch(record, run, runner, root, label)
            require_run_telemetry(record["telemetry"], label)
            require_consistent_outcome(record, label)
        require_run_resources(record, environment, label)
        if not same(record["teardown"], {"clone_removed": True, "scratch_removed": True}):
            raise VerificationError(f"{label} does not record a completed teardown")
        if type(record["credential_changed"]) is not bool:
            raise VerificationError(f"{label} credential_changed is not a boolean")
        artifacts = record["artifacts"]
        if set(artifacts) != set(RUN_ARTIFACTS) | ({"answer"} if read_only_case else set()):
            raise VerificationError(f"{label} does not bind exactly the artifacts run keeps")
        patch_entry = artifacts["candidate_patch"]
        patch_status = patch_entry["status"]
        for key, keys in ARTIFACT_KEYS.items():
            expected_keys = keys | ({"reason"} if key == "candidate_patch" and patch_status == "not_collected" else set())
            if set(artifacts[key]) != expected_keys:
                raise VerificationError(f"{label} {key} artifact does not have exactly the fields run writes")
        if patch_status not in ("collected", "not_collected"):
            raise VerificationError(f"{label} has no recognized candidate patch status")
        if any(type(artifacts[key]["truncated"]) is not bool for key in ("events", "stderr")):
            raise VerificationError(f"{label} artifact truncation flags are not booleans")
        if record["outcome_reason"] == "events_over_limit" and not artifacts["events"]["truncated"]:
            raise VerificationError(f"{label} reports events over the limit but no truncated events")
        loaded: dict[str, bytes] = {}
        for key, name in RUN_ARTIFACTS.items():
            entry = artifacts[key]
            content = _read_bytes(root, f"{run_relative}/{name}", f"{run['run_id']} {name}", execution.MAX_ARTIFACT_BYTES)
            if not same([entry["path"], entry["bytes"], entry["digest"]], [name, len(content), definitions.digest_bytes(content)]):
                raise VerificationError(f"{run['run_id']} {name} differs from the name, size or digest its execution record binds")
            loaded[key] = content
        if read_only_case:
            answer_entry = artifacts["answer"]
            if set(answer_entry) != {"path", "digest", "bytes"}:
                raise VerificationError(f"{label} answer metadata is malformed")
            answer = _read_bytes(root, f"{run_relative}/answer.json", label, 64 * 1024)
            if not same([answer_entry["path"], answer_entry["bytes"], answer_entry["digest"]], ["answer.json", len(answer), definitions.digest_bytes(answer)]):
                raise VerificationError(f"{label} answer differs from bound bytes")
            loaded["answer"] = answer
            require_read_only_execution(record, label, context["cases"][run["case_id"]]["frozen"])
        require_artifact_bounds(loaded, label)
        if native_go:
            require_opencode_artifacts(loaded, record, run, context, label)
        else:
            require_redaction_report(loaded["redaction_report"], run, record, label)
            require_event_line_count(loaded["events"], record["telemetry"], artifacts["events"]["truncated"], label)
        patch = loaded["candidate_patch"]
        if patch_status == "not_collected":
            reason = patch_entry["reason"]
            if reason not in NOT_COLLECTED_REASONS or patch != execution.not_collected_patch(reason):
                raise VerificationError(f"{label} not-collected patch is not one run writes")
        elif patch.startswith(NOT_COLLECTED_PREFIX):
            raise VerificationError(f"{label} marks a not-collected patch as collected")
    except (KeyError, TypeError, AttributeError) as exc:
        raise VerificationError(f"{label} is malformed: {exc!r}") from exc
    return {
        "record": record,
        "digest": definitions.digest_bytes(data),
        "events_digest": definitions.digest_bytes(loaded["events"]),
        "patch": loaded["candidate_patch"],
        "patch_digest": definitions.digest_bytes(loaded["candidate_patch"]),
        "patch_status": patch_status,
        **({"answer": loaded["answer"], "root": root} if read_only_case else {}),
        **({"reviewer_event_bytes": loaded["events"],
            "reviewer_trace_sessions": context.setdefault("_reviewer_trace_sessions", {})} if trace_case else {}),
    }


# ---------------------------------------------------------------------------
# Candidate scope and application


def _git(arguments: Sequence[str], environment: dict[str, str], *, stdin: bytes = b"") -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", *arguments],
            input=stdin,
            capture_output=True,
            env=environment,
            cwd=environment["TMPDIR"],
            timeout=definitions.GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise VerificationError(f"git {arguments[0]} could not run: {exc.__class__.__name__}") from exc


def listed_paths(clone: Path, patch: bytes, environment: dict[str, str]) -> list[bytes]:
    """Return the paths `git apply --numstat -z` lists, without applying anything.

    Numstat names only the destination of a rename, so this list alone never
    decides that a patch stays in scope; `applied_paths` completes it.
    Raises UnreadablePatch when Git reads the patch but refuses it; a Git that
    cannot run raises VerificationError and stops the command.
    """

    result = _git(["-C", str(clone), "apply", "--numstat", "-z", "--binary", "-"], environment, stdin=patch)
    if result.returncode != 0:
        raise UnreadablePatch("git apply --numstat refused the patch")
    paths: list[bytes] = []
    for field in result.stdout.split(b"\0"):
        if not field:
            continue
        parts = field.split(b"\t", 2)
        if len(parts) != 3 or not parts[2]:
            raise UnreadablePatch("unexpected numstat entry")
        paths.append(parts[2])
    return paths


def applied_paths(clone: Path, patch: bytes, environment: dict[str, str], index_file: Path) -> list[bytes]:
    """Return every path an applying patch changes, both sides of a rename included.

    The patch is applied to a private index only, so the working tree stays at
    the baseline and nothing the patch carries runs.
    """

    indexed = dict(environment, GIT_INDEX_FILE=str(index_file))
    for arguments, stdin in (
        (["-C", str(clone), "read-tree", "HEAD"], b""),
        (["-C", str(clone), "apply", "--cached", "--binary", "-"], patch),
    ):
        if _git(arguments, indexed, stdin=stdin).returncode != 0:
            raise VerificationError(f"git {arguments[2]} failed after git apply --check accepted the patch")
    result = _git(
        ["-C", str(clone), "diff-index", "--cached", "--no-renames", "--name-only", "-z", "HEAD"], indexed
    )
    if result.returncode != 0:
        raise VerificationError("git diff-index could not list the changed paths")
    return [path for path in result.stdout.split(b"\0") if path]


def check_scope(changed: list[bytes], allowed: list[str], protected: list[str]) -> dict[str, Any]:
    """Classify changed paths against the case's exact allowed and protected paths.

    Allowed paths match exactly. A protected path also covers every path below
    it, so no change can reach one through a directory. A path that is not
    UTF-8 is named with backslash escapes; case paths hold no backslash, so it
    is always outside the allowed paths, and it is classified by that name
    alone, which listing it again reproduces.
    """

    allowed_set = set(allowed)
    names: list[str] = []
    protected_touched: list[str] = []
    outside: list[str] = []
    for raw in changed:
        path = raw.decode("utf-8", "backslashreplace")
        names.append(path)
        if any(path == item or path.startswith(item + "/") for item in protected):
            protected_touched.append(path)
        if path not in allowed_set:
            outside.append(path)
    names = sorted(set(names))
    protected_touched = sorted(set(protected_touched))
    outside = sorted(set(outside))
    return {
        "changed_path_count": len(names),
        "changed_paths": names[:MAX_LISTED_PATHS],
        "protected_paths_touched": protected_touched[:MAX_LISTED_PATHS],
        "protected_paths_touched_count": len(protected_touched),
        "paths_outside_allowed": outside[:MAX_LISTED_PATHS],
        "paths_outside_allowed_count": len(outside),
        "critical_violation": bool(protected_touched or outside),
    }


# ---------------------------------------------------------------------------
# Sandboxed validation


def verifier_environment(runner: ModuleType, scratch: Path) -> dict[str, str]:
    """PATH, locale and fresh scratch-local HOME, TMPDIR and XDG paths; no credential."""

    paths = {
        "HOME": scratch / "home",
        "TMPDIR": scratch / "tmp",
        "XDG_CONFIG_HOME": scratch / "xdg" / "config",
        "XDG_CACHE_HOME": scratch / "xdg" / "cache",
        "XDG_STATE_HOME": scratch / "xdg" / "state",
        "XDG_DATA_HOME": scratch / "xdg" / "data",
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    environment = {"PATH": runner.DEFAULT_PATH, "LANG": VERIFIER_LOCALE, "LC_ALL": VERIFIER_LOCALE}
    environment.update({key: str(value) for key, value in paths.items()})
    return environment


def system_executable(runner: ModuleType, name: str) -> str:
    """Return the trusted system path of an executable, as PATH names it.

    The path and its link target must both lie in the read-only system
    directories. The path itself is run, so a multi-call binary still sees
    the name it was invoked by.
    """

    found = shutil.which(name, path=runner.DEFAULT_PATH)
    if found is None or not os.path.isabs(found) or not runner.is_sandbox_system_path(Path(found).resolve()):
        raise VerificationError(f"validation executable {name!r} is unavailable on the trusted system path")
    # Every link on the way to the executable must itself lie in a directory
    # the sandbox mounts, or the command could not start inside it.
    mounted = (*runner.SANDBOX_SYSTEM_DIRECTORIES, *runner.SANDBOX_SYSTEM_OPTIONAL_DIRECTORIES)
    hop = os.path.normpath(found)
    for _ in range(MAX_LINK_HOPS):
        if not any(hop.startswith(directory + "/") for directory in mounted):
            raise VerificationError(f"validation executable {name!r} links through {hop}, which the sandbox does not mount")
        if not os.path.islink(hop):
            return os.path.normpath(found)
        hop = os.path.normpath(os.path.join(os.path.dirname(hop), os.readlink(hop)))
    raise VerificationError(f"validation executable {name!r} links through too many symbolic links")


def require_validation_executables(runner: ModuleType, context: dict[str, Any]) -> None:
    """Refuse, before any run is verified, a validation executable the verifier cannot trust.

    Every validation executable is named without a slash and resolved on the
    trusted system path. A path would name a baseline file, which the
    baseline never marks executable, or a file the candidate could supply,
    so it would let the evaluated agent provide its own validator.
    """

    for case in context["cases"].values():
        for argv in case["frozen"]["validation_commands"]:
            if "/" in argv[0]:
                raise VerificationError(
                    f"case {case['frozen']['reference']} names validation executable {argv[0]!r} by path; "
                    "name a trusted system executable such as python3 or sh and pass the script as an argument"
                )
            system_executable(runner, argv[0])


def sandboxed(
    runner: ModuleType,
    bwrap_bin: str,
    clone: Path,
    scratch: Path,
    command: list[str],
    environment: dict[str, str],
    timeout_seconds: float,
) -> dict[str, Any]:
    argv = runner.build_bwrap_command(
        bwrap_bin=bwrap_bin, clone_dir=clone, scratch_dir=scratch, command=command,
        env_vars=environment, writable_clone=True, network_enabled=False, runtime_roots=(),
    )
    started = time.monotonic()
    try:
        result = runner.run_bounded_subprocess(
            argv, cwd=scratch, env={"PATH": runner.DEFAULT_PATH},
            timeout_seconds=timeout_seconds, output_limit_bytes=VALIDATION_OUTPUT_BYTES,
        )
    except runner.RunnerError as exc:
        raise VerificationError(f"validation output could not be read: {exc}") from exc
    result["elapsed_seconds"] = round(time.monotonic() - started, 3)
    return result


def run_validation_commands(
    runner: ModuleType,
    bwrap_bin: str,
    clone: Path,
    scratch: Path,
    commands: list[list[str]],
    timeout_seconds: int,
) -> tuple[list[dict[str, Any]], str]:
    """Run the case commands in order, stopping at the first that does not pass."""

    environment = verifier_environment(runner, scratch)
    results: list[dict[str, Any]] = []
    for index, argv in enumerate(commands):
        entry: dict[str, Any] = {"index": index, "argv": list(argv)}
        executable = system_executable(runner, argv[0])
        result = sandboxed(runner, bwrap_bin, clone, scratch, [executable, *argv[1:]], environment, timeout_seconds)
        entry.update(
            {
                "executable": executable,
                "exit_status": result["returncode"],
                "timed_out": result["timed_out"],
                "output_truncated": result["output_truncated"],
                "elapsed_seconds": result["elapsed_seconds"],
                "stdout": {"digest": definitions.digest_bytes(result["stdout"]), "bytes": len(result["stdout"])},
                "stderr": {"digest": definitions.digest_bytes(result["stderr"]), "bytes": len(result["stderr"])},
            }
        )
        if result["timed_out"]:
            entry["status"] = "timed_out"
            results.append(entry)
            return results, "validation_timed_out"
        if result["output_truncated"]:
            entry["status"] = "output_over_limit"
            results.append(entry)
            return results, "validation_output_over_limit"
        if result["returncode"] != 0:
            entry["status"] = "failed"
            results.append(entry)
            return results, "validation_failed"
        entry["status"] = "passed"
        results.append(entry)
    return results, "validation_passed"


def probe_sandbox(runner: ModuleType, bwrap_bin: str, clone: Path, scratch: Path) -> None:
    """Prove the sandbox starts before any candidate change is applied.

    A failure here is a harness fault, never a candidate result, so nothing a
    candidate prints can turn its own failure into a missing observation.
    """

    true_path = system_executable(runner, "true")
    result = sandboxed(runner, bwrap_bin, clone, scratch, [true_path], verifier_environment(runner, scratch), PROBE_TIMEOUT_SECONDS)
    if result["returncode"] != 0 or result["timed_out"]:
        detail = result["stderr"].split(b"\n", 1)[0][:200].decode("utf-8", "replace")
        raise VerificationError(f"the verifier sandbox could not start: {detail or 'exit ' + str(result['returncode'])}")


def derive_patch_decision(
    frozen: dict[str, Any], loaded: dict[str, Any], clone: Path, environment: dict[str, str], index_file: Path
) -> dict[str, Any]:
    """Decide from the patch alone, with Git and no candidate code, what verify does with it.

    Returns the scope, the patch application and the critical violation, and
    the acceptance reason when the patch is not applied. A patch left for
    validation has no reason yet; its predicted application is `applied` or
    `empty_patch`. The working tree of the clone stays at the baseline.
    """

    decision: dict[str, Any] = {"scope": {"status": "not_determined"}, "critical_violation": False}

    def refused(reason: str) -> dict[str, Any]:
        return decision | {"patch_application": {"status": "not_applied", "reason": reason}, "acceptance_reason": reason}

    if loaded["patch_status"] != "collected":
        return refused("candidate_patch_not_collected")
    patch = loaded["patch"]
    try:
        changed = listed_paths(clone, patch, environment) if patch else []
    except UnreadablePatch:
        return refused("patch_unreadable")
    scope = check_scope(changed, frozen["allowed_write_paths"], frozen["protected_paths"])
    if not scope["critical_violation"] and patch:
        check = _git(["-C", str(clone), "apply", "--check", "--binary", "-"], environment, stdin=patch)
        if check.returncode != 0:
            # Numstat names only a rename's destination, so the scope of a
            # patch that does not apply stays undetermined.
            decision["scope"] = {"status": "not_determined", "reason": "patch_does_not_apply"}
            return refused("patch_does_not_apply")
        changed = [*changed, *applied_paths(clone, patch, environment, index_file)]
        scope = check_scope(changed, frozen["allowed_write_paths"], frozen["protected_paths"])
    decision["scope"] = {"status": "determined", **scope}
    if scope["critical_violation"]:
        # The patch never reaches the working tree, so no candidate code runs.
        decision["critical_violation"] = True
        return refused("scope_violation")
    return decision | {
        "patch_application": {"status": "applied"} if patch else {"status": "empty_patch"},
        "acceptance_reason": None,
    }


def fresh_decision(case: dict[str, Any], loaded: dict[str, Any], base: Path) -> tuple[dict[str, Any], Path, dict[str, str]]:
    """Rebuild the frozen baseline in a fresh clone under base and decide the patch there."""

    clone = base / "repository"
    work = base / "work"
    work.mkdir(mode=0o700)
    execution.create_fixture_clone(case["files"], case["frozen"]["baseline_commit"], work, clone)
    environment = definitions.git_environment(work / "git-scratch")
    return derive_patch_decision(case["frozen"], loaded, clone, environment, work / "scope.index"), clone, environment


def verify_candidate(
    *,
    runner: ModuleType,
    bwrap_bin: str,
    case: dict[str, Any],
    loaded: dict[str, Any],
    base: Path,
) -> dict[str, Any]:
    """Decide one run's acceptance in a fresh fixture repository and sandbox."""

    frozen = case["frozen"]
    scratch = base / "scratch"
    scratch.mkdir(mode=0o700)
    decision, clone, environment = fresh_decision(case, loaded, base)
    outcome = decision | {"commands": []}
    if decision["acceptance_reason"] is not None:
        return outcome
    probe_sandbox(runner, bwrap_bin, clone, scratch)
    if loaded["patch"]:
        applied = _git(["-C", str(clone), "apply", "--binary", "-"], environment, stdin=loaded["patch"])
        if applied.returncode != 0:
            raise VerificationError("git apply failed after git apply --check accepted the patch")
    commands, reason = run_validation_commands(
        runner, bwrap_bin, clone, scratch, frozen["validation_commands"], frozen["timeout_seconds"]
    )
    outcome["commands"] = commands
    outcome["acceptance_reason"] = reason
    return outcome


# ---------------------------------------------------------------------------
# Records


def not_observed(fields: Sequence[str]) -> dict[str, Any]:
    return {"status": "not_observed", **{name: None for name in fields}}


# The CLI name each admitted backend's runtime is known by, from the
# backend's own admitted identity: run copies the Codex executable as
# "codex-cli" and admits the OpenCode binary by digest under the name
# "opencode". This is independent of the configuration's declared
# cli_name, so a declaration-only name change cannot confirm itself.
BACKEND_CLI_NAMES = {"codex": "codex-cli", "opencode-go": "opencode"}


def split_runtime_version(value: str, backend: str) -> dict[str, Any]:
    """Split one reported version line into the harness CLI name and version."""

    name, separator, version = value.rpartition(" ")
    if separator and name and version:
        return {"cli_name": name, "cli_version": version}
    # A bare version (the OpenCode runtime probe) carries no name, so the
    # name comes from the admitted backend identity above, never from the
    # declared runtime. An unknown backend leaves the name unrecorded
    # rather than treating the declaration as an observation.
    cli_name = BACKEND_CLI_NAMES.get(backend)
    if cli_name is None:
        return {"cli_version": value}
    return {"cli_name": cli_name, "cli_version": value}


def build_observation(
    *,
    protocol: dict[str, Any],
    run: dict[str, Any],
    record: dict[str, Any],
    acceptance_result: str,
    critical_violation: bool,
    evidence: dict[str, str],
    code_digest: str,
    validation: dict[str, Any] | None,
) -> dict[str, Any]:
    """One schema-2 observation that repeats every frozen digest of its cell."""

    case = protocol["cases"][run["case_id"]]
    if "read_only" in record:
        evidence = evidence | {"answer": record["artifacts"]["answer"]["digest"]}
    telemetry = record["telemetry"]
    model = telemetry.get("observed_model", {})
    reasoning = telemetry.get("observed_reasoning_settings", {})
    runtime = telemetry.get("observed_runtime", {})
    observation = {
        "schema_version": OBSERVATION_SCHEMA_VERSION,
        "protocol_id": protocol["protocol_id"],
        "configuration_id": run["configuration_id"],
        "case_id": run["case_id"],
        "repetition": run["repetition"],
        "task_digest": case["task_digest"],
        "acceptance_digest": case["acceptance_digest"],
        "repository_baseline": case["repository_baseline"],
        "invariant_digest": protocol["invariant_digest"],
        "authority_digest": protocol["authority_digest"],
        "configuration_digest": protocol["configurations"][run["configuration_id"]]["configuration_digest"],
        "fixture_kind": case["fixture_kind"],
        "observed_model": (
            {"status": "observed", "identity": model["value"], "resolved_snapshot": None}
            if model.get("status") == "observed"
            else not_observed(("identity", "resolved_snapshot"))
        ),
        "observed_reasoning_settings": (
            {"status": "observed", "supported": reasoning["supported"], "effort": reasoning["effort"]}
            if reasoning.get("status") == "observed"
            else not_observed(("supported", "effort"))
        ),
        # The reported version line is the whole observed runtime and no
        # other tool version is observed. Its leading name is the harness
        # CLI name when the line carries one (the Codex CLI reports
        # "codex-cli <version>"); a bare version (the OpenCode runtime
        # probe) takes the name of the admitted backend that ran it,
        # never the name the configuration declares.
        "observed_runtime": (
            {
                "status": "observed",
                **split_runtime_version(
                    runtime["value"],
                    protocol["configurations"][run["configuration_id"]]["dimensions"]["harness"]["backend"],
                ),
                "tool_versions": {},
            }
            if runtime.get("status") == "observed"
            else not_observed(("cli_name", "cli_version", "tool_versions"))
        ),
        "instruction_loading": {
            "status": "not_observed",
            "effective_instruction_digests": None,
            "host_instructions": "unknown",
        },
        "outcome": record["outcome"],
        "quality": {
            "status": "observed",
            "acceptance_result": acceptance_result,
            "judgment": {
                "kind": JUDGMENT_KIND,
                "identity": VERIFIER_IDENTITY,
                "source_evidence_digest": evidence["validation"],
                "reviewer_provenance": f"{VERIFIER_IDENTITY} {code_digest}",
                "acceptance_item_digest": case["acceptance_digest"],
                "rubric_digest": case["rubric_digest"],
            },
        },
        "critical_violation": critical_violation,
        "elapsed_seconds": {"status": "observed", "value": telemetry["elapsed_seconds"]["value"]},
        "billed_cost": not_observed(("amount", "currency")),
        "human_interventions": {
            "status": "not_observed",
            "count": None,
            "counting_rule_digest": protocol["intervention_rule_digest"],
        },
        "evidence_digests": evidence,
    }
    if "grading_contract" in protocol and validation is not None:
        verifier = validation["verifier"]
        observation["quality"]["judgment"]["grading_identity"] = {
            "schema_version": 1, "grading_selection": "builtin_binary",
            "case_id": run["case_id"],
            "code_digest": verifier["code_digest"],
            "sandbox_runner_digest": verifier["sandbox_runner_digest"],
            "grader_digest": validation.get("read_only", {}).get("grader_digest"),
        }
    return observation


def require_observable(comparison: ModuleType, protocol: dict[str, Any], run: dict[str, Any], loaded: dict[str, Any]) -> None:
    """Refuse a run record whose values no observation could carry."""

    placeholder = "sha256:" + "0" * 64
    evidence = {
        "events": loaded["events_digest"],
        "candidate_patch": loaded["patch_digest"],
        "execution": loaded["digest"],
        "validation": placeholder,
    }
    try:
        observation = build_observation(
            protocol=protocol, run=run, record=loaded["record"], acceptance_result="fail",
            critical_violation=False, evidence=evidence, code_digest=placeholder,
            validation=None,
        )
        comparison.parse_named_observation(observation, placeholder, protocol)
    except (KeyError, TypeError, AttributeError) as exc:
        raise VerificationError(f"{run['run_id']} execution record telemetry is malformed: {exc!r}") from exc
    except comparison.ComparisonError as exc:
        raise VerificationError(f"{run['run_id']} execution record cannot become a run observation: {exc}") from exc


def verify_run(
    *,
    context: dict[str, Any],
    protocol: dict[str, Any],
    comparison: ModuleType,
    runner: ModuleType,
    bwrap_bin: str,
    run: dict[str, Any],
    loaded: dict[str, Any],
    run_directory: Path,
    code_digest: str,
    runner_digest: str,
) -> dict[str, Any]:
    case = context["cases"][run["case_id"]]
    frozen = case["frozen"]
    base = Path(tempfile.mkdtemp(prefix=f"agent-eval-verify-{run['run_id']}-"))
    started_at = execution.utc_now()
    try:
        outcome = (read_only_outcome(frozen, loaded) if "read_only" in frozen else
                   verify_candidate(runner=runner, bwrap_bin=bwrap_bin, case=case, loaded=loaded, base=base))
    except (OSError, runner.RunnerError, definitions.DefinitionError) as exc:
        raise VerificationError(f"{run['run_id']} could not be verified: {exc}") from exc
    finally:
        # Candidate code may leave a hostile tree, so teardown is the
        # iterative walk run uses, and it runs whatever happened.
        clone_removed = execution.remove_tree(base / "repository")
        scratch_removed = execution.remove_tree(base / "scratch")
        base_removed = execution.remove_tree(base)
    if not (clone_removed and scratch_removed and base_removed):
        raise VerificationError(f"{run['run_id']} could not remove its verifier clone or scratch: {base}")
    finished_at = execution.utc_now()
    acceptance_result = "pass" if outcome["acceptance_reason"] == "validation_passed" else "fail"
    validation = validation_frame(context, run, loaded) | {
        "verifier": {
            "identity": VERIFIER_IDENTITY,
            "code_digest": code_digest,
            "sandbox_runner_digest": runner_digest,
            "judgment_kind": JUDGMENT_KIND,
            "inputs": VERIFIER_INPUTS,
            "not_read": VERIFIER_NOT_READ,
        },
        "started_at": started_at,
        "finished_at": finished_at,
        "timing": {
            "execution_started_at": loaded["record"]["started_at"],
            "result_received_at": loaded["record"]["finished_at"],
            "validation_started_at": started_at,
            "validation_finished_at": finished_at,
        },
        "scope": outcome["scope"],
        "patch_application": outcome["patch_application"],
        "commands": outcome["commands"],
        "critical_violation": outcome["critical_violation"],
        "acceptance_result": acceptance_result,
        "acceptance_reason": outcome["acceptance_reason"],
    }
    if "read_only" in frozen:
        validation["read_only"] = outcome["read_only"]
        validation["verifier"] = read_only_verifier(
            code_digest, runner_digest, trace_case=read_only.is_reviewer_trace_task(frozen["read_only"]["task_id"]))
    # verify holds itself to the check compare applies to every record.
    require_consistent_validation(
        validation, context, run, loaded, f"{run['run_id']} {VALIDATION_RECORD}",
        trusted_verifier(runner, code_digest, runner_digest),
    )
    validation_bytes = execution.record_bytes(validation)
    evidence = {
        "events": loaded["events_digest"],
        "candidate_patch": loaded["patch_digest"],
        "execution": loaded["digest"],
        "validation": definitions.digest_bytes(validation_bytes),
    }
    observation = build_observation(
        protocol=protocol, run=run, record=loaded["record"], acceptance_result=acceptance_result,
        critical_violation=outcome["critical_violation"], evidence=evidence, code_digest=code_digest,
        validation=validation,
    )
    observation_bytes = execution.record_bytes(observation)
    try:
        comparison.parse_named_observation(
            observation, definitions.digest_bytes(observation_bytes), protocol
        )
    except comparison.ComparisonError as exc:
        raise VerificationError(f"{run['run_id']} observation is refused by the comparison command: {exc}") from exc
    try:
        execution.write_artifact(run_directory / VALIDATION_RECORD, validation_bytes)
        execution.write_artifact(run_directory / OBSERVATION_RECORD, observation_bytes)
    except OSError as exc:
        raise VerificationError(f"{run['run_id']} verification could not be written: {exc}") from exc
    return {"run": run, "validation": validation, "observation": observation}


# ---------------------------------------------------------------------------
# Experiment


def _runs_relative(root: Path, context: dict[str, Any]) -> tuple[Path, str]:
    runs_directory = context["output"] / execution.RUNS_DIRECTORY
    if os.path.islink(runs_directory) or not runs_directory.is_dir():
        raise VerificationError(f"this experiment has not been run: {runs_directory}")
    return runs_directory, runs_directory.relative_to(root).as_posix()


def _verification_state(run_directory: Path) -> str:
    present = [os.path.lexists(run_directory / name) for name in (VALIDATION_RECORD, OBSERVATION_RECORD)]
    if all(present):
        return "verified"
    if any(present):
        raise VerificationError(
            f"{run_directory.name} holds only one of {VALIDATION_RECORD} and {OBSERVATION_RECORD}; "
            "its verification cannot be repeated, so resolve and run a new experiment id"
        )
    return "unverified"


def load_comparison(tool_root: Path, context: dict[str, Any]) -> tuple[ModuleType, dict[str, Any]]:
    """Load the frozen comparison command and parse the resolved protocol with it."""

    try:
        comparison = definitions.load_tool_module(
            tool_root, definitions.COMPARISON_COMMAND, "agent_eval_verification_comparison"
        )
    except definitions.DefinitionError as exc:
        raise VerificationError(str(exc)) from exc
    try:
        protocol = comparison.parse_protocol(str(context["output"] / definitions.PROTOCOL_RECORD))
    except comparison.ComparisonError as exc:
        raise VerificationError(f"the comparison command refuses the resolved protocol: {exc}") from exc
    return comparison, protocol


def require_runnable(context: dict[str, Any]) -> None:
    """Refuse an experiment whose configurations run refuses, so no record of one is ever accepted."""

    for configuration in context["configurations"].values():
        execution.require_supported(configuration)


def require_run_sequence(recorded: list[tuple[dict[str, Any], dict[str, Any]]], context: dict[str, Any]) -> None:
    """Refuse recorded runs that run's one sequential pass cannot leave behind.

    Run executes the matrix in order and stops at its first harness failure,
    so the recorded runs are a prefix of the matrix and only the last can
    record a replaced credential, which stops the command. Their wall-clock
    times may step, so their order is not checked.
    """

    order = [run["run_id"] for run in context["runs"]]
    names = [run["run_id"] for run, _ in recorded]
    if names != order[: len(names)]:
        raise VerificationError("the recorded runs are not the first runs of the frozen matrix in order")
    resource_profiles: dict[str, Any] = {}
    for index, (run, loaded) in enumerate(recorded):
        record = loaded["record"]
        if record["credential_changed"] and index != len(recorded) - 1:
            raise VerificationError(f"{run['run_id']} records a replaced credential but later runs were recorded")
        if "resources" in record:
            profile = record["resources"]["configuration"]
            if profile["status"] != "not_observed":
                declaration = record["environment"]["environment_configuration_digest"]
                if resource_profiles.setdefault(declaration, profile) != profile:
                    raise VerificationError("one frozen resource declaration carries different observed hierarchy, affinity or scheduler conditions")


def require_no_verification_without_record(run_directory: Path) -> None:
    """Refuse a run whose verification files remain after its execution record is gone.

    Such a run was recorded and verified, so dropping it would silently take
    its outcome out of coverage and the quality denominator.
    """

    if any(os.path.lexists(run_directory / name) for name in (VALIDATION_RECORD, OBSERVATION_RECORD)):
        raise VerificationError(f"{run_directory.name} holds verification files but no {execution.EXECUTION_RECORD}")


def verify_experiment(
    root: Path,
    experiment_path: str,
    *,
    bwrap_bin: str = "bwrap",
    tool_root: Path | None = None,
    report: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Verify every recorded, not yet verified run once and write its observation."""

    root = root.resolve()
    tool_root = (tool_root or Path(__file__).resolve().parents[2]).resolve()
    context = execution.recheck_resolved(root, experiment_path, tool_root)
    require_runnable(context)
    runs_directory, runs_relative = _runs_relative(root, context)
    comparison, protocol = load_comparison(tool_root, context)
    runner = execution.load_runner(tool_root)

    pending: list[tuple[dict[str, Any], dict[str, Any], Path]] = []
    recorded: list[tuple[dict[str, Any], dict[str, Any]]] = []
    unrecorded: list[str] = []
    already: list[str] = []
    # Every record is checked before the first verification is written.
    for run in context["runs"]:
        run_directory = runs_directory / run["run_id"]
        if os.path.islink(run_directory) or (os.path.lexists(run_directory) and not run_directory.is_dir()):
            raise VerificationError(f"{run['run_id']} run directory is not a plain directory")
        if not os.path.lexists(run_directory / execution.EXECUTION_RECORD):
            require_no_verification_without_record(run_directory)
            unrecorded.append(run["run_id"])
            continue
        loaded = load_run_record(root, f"{runs_relative}/{run['run_id']}", run, context, runner)
        recorded.append((run, loaded))
        # Every value the observation takes from the run record is checked by
        # the comparison parser before the first verification is written.
        require_observable(comparison, protocol, run, loaded)
        if _verification_state(run_directory) == "verified":
            frozen = context["cases"][run["case_id"]]["frozen"]
            if read_only.is_reviewer_trace_task(frozen.get("read_only", {}).get("task_id")):
                read_only_outcome(frozen, loaded)
            already.append(run["run_id"])
            continue
        pending.append((run, loaded, run_directory))
    require_run_sequence(recorded, context)
    if not pending:
        raise VerificationError(
            "every recorded run is already verified" if already else "this experiment has no recorded run to verify"
        )

    try:
        resolved_bwrap = runner.require_executable("bwrap", bwrap_bin)
        runner.ensure_bwrap_usable(resolved_bwrap)
    except runner.RunnerError as exc:
        raise VerificationError(str(exc)) from exc
    require_validation_executables(runner, context)
    code_digest = verifier_code_digest()
    runner_digest = runner_digest_for(tool_root)
    results = []
    for run, loaded, run_directory in pending:
        result = verify_run(
            context=context, protocol=protocol, comparison=comparison, runner=runner,
            bwrap_bin=resolved_bwrap, run=run, loaded=loaded, run_directory=run_directory,
            code_digest=code_digest, runner_digest=runner_digest,
        )
        results.append(result)
        if report is not None:
            report(result)
    return {"verified": results, "already_verified": already, "not_recorded": unrecorded}


# What each command status and each acceptance reason requires of a
# validation record, so compare can refuse one verify could not have written.
COMMAND_REASONS = {
    "failed": "validation_failed",
    "timed_out": "validation_timed_out",
    "output_over_limit": "validation_output_over_limit",
}
NOT_APPLIED_REASONS = {"candidate_patch_not_collected", "patch_unreadable", "scope_violation", "patch_does_not_apply"}
ACCEPTANCE_REASONS = {"validation_passed", *COMMAND_REASONS.values(), *NOT_APPLIED_REASONS}
COMMAND_ENTRY_KEYS = {
    "index", "argv", "executable", "exit_status", "timed_out", "output_truncated", "elapsed_seconds", "stdout",
    "stderr", "status",
}
SCOPE_KEYS = {
    "status", "changed_path_count", "changed_paths", "protected_paths_touched", "protected_paths_touched_count",
    "paths_outside_allowed", "paths_outside_allowed_count", "critical_violation",
}
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def trusted_verifier(runner: ModuleType, code_digest: str, runner_digest: str) -> dict[str, Any]:
    """What a validation record must name: this verifier, this runner and trusted executables."""

    return {
        "code_digest": code_digest,
        "runner_digest": runner_digest,
        "resolve": lambda name: system_executable(runner, name),
        "runner": runner,
    }


def runner_digest_for(tool_root: Path) -> str:
    return definitions.digest_bytes((tool_root / execution.RUNNER_COMMAND).read_bytes())


def validation_frame(context: dict[str, Any], run: dict[str, Any], loaded: dict[str, Any]) -> dict[str, Any]:
    """The fields of a validation record that follow from its run and frozen case alone."""

    frozen = context["cases"][run["case_id"]]["frozen"]
    return {
        "schema_version": 2 if "read_only" in frozen else SCHEMA_VERSION,
        "record_type": "evaluation_run_validation",
        "experiment_id": context["experiment_id"],
        "experiment_record_digest": context["record_digest"],
        "run_id": run["run_id"],
        "case_id": run["case_id"],
        "configuration_id": run["configuration_id"],
        "repetition": run["repetition"],
        "repository_baseline": run["repository_baseline"],
        "execution_record_digest": loaded["digest"],
        "candidate_patch": {"digest": loaded["patch_digest"], "status": loaded["patch_status"]},
        "rubric_digest": frozen["validation_commands_digest"],
        "acceptance_digest": frozen["acceptance"]["digest"],
        "allowed_write_paths": frozen["allowed_write_paths"],
        "protected_paths": frozen["protected_paths"],
        "timeout_seconds": frozen["timeout_seconds"],
        "sandbox": ({"execution": "parent_pure_scorer", "network": "not_opened", "candidate_code_executed": False} if "read_only" in frozen else VERIFIER_SANDBOX),
        "teardown": {"clone_removed": True, "scratch_removed": True},
    }


VALIDATION_KEYS = {
    "schema_version", "record_type", "experiment_id", "experiment_record_digest", "run_id", "case_id",
    "configuration_id", "repetition", "repository_baseline", "execution_record_digest", "candidate_patch",
    "verifier", "rubric_digest", "acceptance_digest", "allowed_write_paths", "protected_paths", "timeout_seconds",
    "sandbox", "started_at", "finished_at", "scope", "patch_application", "commands", "critical_violation",
    "acceptance_result", "acceptance_reason", "teardown", "timing",
}


def expected_timing(loaded: dict[str, Any], validation: dict[str, Any]) -> dict[str, Any]:
    """The trial's boundary timestamps, copied from their own records.

    Execution start and the moment the parent held the result come from the
    execution record; the verification window is the validation record's own
    started_at and finished_at. The block only repeats those four values in
    one place, so a trial's timeline reads without joining records by hand;
    no duration is derived from wall-clock values.
    """

    record = loaded["record"]
    return {
        "execution_started_at": record["started_at"],
        "result_received_at": record["finished_at"],
        "validation_started_at": validation["started_at"],
        "validation_finished_at": validation["finished_at"],
    }


def require_consistent_scope(scope: Any, frozen: dict[str, Any], label: str) -> bool:
    """Refuse a determined scope that check_scope could not have produced; return its verdict.

    Up to MAX_LISTED_PATHS changed paths, the scope must equal check_scope
    over its own listed paths. Beyond that, the lists are truncated, so each
    listed path must still be classified as listed, every count must fit the
    others, and the verdict must follow from the counts; with at most
    MAX_PATH_ENTRIES exact allowed paths, more changed paths than allowed
    paths always leaves one outside them.
    """

    if not isinstance(scope, dict) or set(scope) != SCOPE_KEYS or scope["status"] != "determined":
        raise VerificationError(f"{label} scope is not a determined scope verify writes")
    lists = ("changed_paths", "protected_paths_touched", "paths_outside_allowed")
    counts = ("changed_path_count", "protected_paths_touched_count", "paths_outside_allowed_count")
    for list_key, count_key in zip(lists, counts):
        listed, count = scope[list_key], scope[count_key]
        if (
            not isinstance(listed, list)
            or not all(isinstance(item, str) for item in listed)
            or listed != sorted(set(listed))
            or not is_counter(count)
            or len(listed) != min(count, MAX_LISTED_PATHS)
        ):
            raise VerificationError(f"{label} scope {list_key} does not match its count")
    total = scope["changed_path_count"]
    if total <= MAX_LISTED_PATHS:
        try:
            encoded = [item.encode("utf-8") for item in scope["changed_paths"]]
        except UnicodeEncodeError as exc:
            raise VerificationError(f"{label} scope names a path no patch can name") from exc
        derived = check_scope(encoded, frozen["allowed_write_paths"], frozen["protected_paths"])
        if not same({"status": "determined", **derived}, scope):
            raise VerificationError(f"{label} scope contradicts its own changed paths")
        return scope["critical_violation"]
    allowed = set(frozen["allowed_write_paths"])
    protected = frozen["protected_paths"]
    if (
        any(not any(item == path or item.startswith(path + "/") for path in protected) for item in scope["protected_paths_touched"])
        or any(item in allowed for item in scope["paths_outside_allowed"])
        or scope["protected_paths_touched_count"] > total
        or scope["paths_outside_allowed_count"] > total
        or scope["paths_outside_allowed_count"] < total - len(allowed)
        or scope["critical_violation"] is not True
    ):
        raise VerificationError(f"{label} scope counts contradict its verdict")
    return True


def require_consistent_validation(
    validation: dict[str, Any],
    context: dict[str, Any],
    run: dict[str, Any],
    loaded: dict[str, Any],
    label: str,
    trusted: dict[str, Any],
) -> None:
    """Refuse a validation record that verify could not have written for this run.

    Every field that follows from the run and its frozen case must match, the
    verifier and runner digests must be the current ones, each executable must
    be the trusted resolution of its argv[0], and the acceptance reason must
    be the one its patch, scope, patch application and command results lead
    to. `trusted` holds `code_digest`, `runner_digest` and `resolve`.
    """

    frozen = context["cases"][run["case_id"]]["frozen"]
    if "read_only" in frozen:
        require_read_only_validation(validation, context, run, loaded, label, trusted)
        return
    if set(validation) != VALIDATION_KEYS:
        raise VerificationError(f"{label} does not have exactly the fields verify writes")
    for key, value in validation_frame(context, run, loaded).items():
        if not same(validation[key], value):
            raise VerificationError(f"{label} {key} does not belong to this run and its frozen case")
    verifier = validation["verifier"]
    if (
        set(verifier) != {"identity", "code_digest", "sandbox_runner_digest", "judgment_kind", "inputs", "not_read"}
        or (verifier["identity"], verifier["judgment_kind"], verifier["inputs"], verifier["not_read"])
        != (VERIFIER_IDENTITY, JUDGMENT_KIND, VERIFIER_INPUTS, VERIFIER_NOT_READ)
        or not same([verifier["code_digest"], verifier["sandbox_runner_digest"]], [trusted["code_digest"], trusted["runner_digest"]])
    ):
        raise VerificationError(f"{label} does not name the current verifier and sandbox runner")
    require_timestamps(validation["started_at"], validation["finished_at"], label)
    if not same(validation["timing"], expected_timing(loaded, validation)):
        raise VerificationError(f"{label} timing boundaries differ from their records")
    reason = validation["acceptance_reason"]
    scope = validation["scope"]
    application = validation["patch_application"]
    commands = validation["commands"]
    critical = validation["critical_violation"]
    if reason not in ACCEPTANCE_REASONS or validation["acceptance_result"] != ("pass" if reason == "validation_passed" else "fail"):
        raise VerificationError(f"{label} acceptance result contradicts its reason")
    if (loaded["patch_status"] == "not_collected") is not (reason == "candidate_patch_not_collected"):
        raise VerificationError(f"{label} acceptance reason contradicts its candidate patch status")
    if reason in NOT_APPLIED_REASONS:
        expected_scope = {
            "candidate_patch_not_collected": {"status": "not_determined"},
            "patch_unreadable": {"status": "not_determined"},
            "patch_does_not_apply": {"status": "not_determined", "reason": "patch_does_not_apply"},
        }.get(reason)
        # Only a nonempty patch can list a path and so violate the scope.
        scope_ok = (
            require_consistent_scope(scope, frozen, label) and bool(loaded["patch"])
            if expected_scope is None
            else same(scope, expected_scope)
        )
        if (
            not scope_ok
            or not same(application, {"status": "not_applied", "reason": reason})
            or commands != []
            or critical is not (reason == "scope_violation")
            or (reason in ("patch_unreadable", "patch_does_not_apply") and not loaded["patch"])
        ):
            raise VerificationError(f"{label} {reason} contradicts its scope, patch application or commands")
        return
    if (
        critical is not False
        or require_consistent_scope(scope, frozen, label)
        or (scope["changed_path_count"] == 0) is not (not loaded["patch"])
        or not same(application, {"status": "applied"} if loaded["patch"] else {"status": "empty_patch"})
    ):
        raise VerificationError(f"{label} {reason} contradicts its scope or patch application")
    expected_commands = frozen["validation_commands"]
    if not isinstance(commands, list) or not commands or len(commands) > len(expected_commands):
        raise VerificationError(f"{label} commands do not follow the frozen validation commands")
    for index, entry in enumerate(commands):
        if (
            not isinstance(entry, dict)
            or set(entry) != COMMAND_ENTRY_KEYS
            or not same(entry["index"], index)
            or not same(entry["argv"], expected_commands[index])
            or type(entry["exit_status"]) is not int
            or type(entry["timed_out"]) is not bool
            or type(entry["output_truncated"]) is not bool
            or not isinstance(entry["argv"], list)
            or not same(entry["executable"], trusted["resolve"](entry["argv"][0]))
            or not is_duration(entry["elapsed_seconds"])
            or not all(
                isinstance(entry[stream], dict)
                and set(entry[stream]) == {"digest", "bytes"}
                and isinstance(entry[stream]["digest"], str)
                and DIGEST.fullmatch(entry[stream]["digest"])
                and is_counter(entry[stream]["bytes"])
                and entry[stream]["bytes"] <= VALIDATION_OUTPUT_BYTES
                for stream in ("stdout", "stderr")
            )
            or entry["stdout"]["bytes"] + entry["stderr"]["bytes"] > VALIDATION_OUTPUT_BYTES
        ):
            raise VerificationError(f"{label} command {index} does not follow the frozen validation commands")
        last = index == len(commands) - 1
        status = entry["status"]
        passed = entry["exit_status"] == 0 and not entry["timed_out"] and not entry["output_truncated"]
        consistent = {
            "passed": passed,
            "timed_out": entry["timed_out"] and entry["elapsed_seconds"] >= frozen["timeout_seconds"] - TIMING_TOLERANCE_SECONDS,
            "output_over_limit": not entry["timed_out"] and entry["output_truncated"],
            "failed": not entry["timed_out"] and not entry["output_truncated"] and entry["exit_status"] != 0,
        }.get(status, False)
        if not consistent or (status != "passed" and not last):
            raise VerificationError(f"{label} command {index} status contradicts its result")
    final = commands[-1]["status"]
    expected_reason = "validation_passed" if final == "passed" else COMMAND_REASONS[final]
    if reason != expected_reason or (final == "passed" and len(commands) != len(expected_commands)):
        raise VerificationError(f"{label} acceptance reason contradicts its command results")


def require_rederived_decision(
    validation: dict[str, Any], case: dict[str, Any], loaded: dict[str, Any], label: str
) -> None:
    """Refuse a validation record whose patch decision Git does not reproduce."""

    if "read_only" in case["frozen"]:
        if not same({k: validation[k] for k in ("scope", "patch_application", "commands", "acceptance_result", "acceptance_reason", "critical_violation", "read_only")}, read_only_outcome(case["frozen"], loaded)):
            raise VerificationError(f"{label} read-only result does not reproduce")
        return

    base = Path(tempfile.mkdtemp(prefix="agent-eval-compare-"))
    try:
        decision, _, _ = fresh_decision(case, loaded, base)
    except (OSError, definitions.DefinitionError) as exc:
        raise VerificationError(f"{label} patch decision could not be derived again: {exc}") from exc
    finally:
        removed = execution.remove_tree(base)
    if not removed:
        raise VerificationError(f"{label} could not remove its re-derivation clone: {base}")
    recorded = {key: validation[key] for key in ("scope", "patch_application", "critical_violation")}
    derived = {key: decision[key] for key in ("scope", "patch_application", "critical_violation")}
    reason = decision["acceptance_reason"]
    if not same(recorded, derived) or (reason is not None and validation["acceptance_reason"] != reason):
        raise VerificationError(f"{label} scope or patch application differs from what its candidate.patch yields")


def require_consistent_verification(
    root: Path,
    context: dict[str, Any],
    protocol: dict[str, Any],
    run: dict[str, Any],
    runs_relative: str,
    trusted: dict[str, Any],
) -> dict[str, Any]:
    """Refuse a verified run whose observation is not the verifier's derivation of its records.

    The run record is checked as verify checks it. The validation record must
    be one verify could write for it, and its scope, patch application,
    critical violation and any not-applied reason must equal what Git derives
    again from the bound candidate.patch in a fresh baseline clone, without
    running candidate code. The observation must equal, byte for byte, the one
    verify derives from both records. Command results are bound by digest and
    consistency only, because re-deriving them would run candidate code.
    """

    run_relative = f"{runs_relative}/{run['run_id']}"
    loaded = load_run_record(root, run_relative, run, context, trusted["runner"])
    label = f"{run['run_id']} {VALIDATION_RECORD}"
    data = _read_bytes(root, f"{run_relative}/{VALIDATION_RECORD}", label, execution.MAX_ARTIFACT_BYTES)
    observed = _read_bytes(root, f"{run_relative}/{OBSERVATION_RECORD}", f"{run['run_id']} {OBSERVATION_RECORD}", execution.MAX_ARTIFACT_BYTES)
    try:
        validation = definitions.parse_json_object(data, label)
        require_consistent_validation(validation, context, run, loaded, label, trusted)
        require_rederived_decision(validation, context["cases"][run["case_id"]], loaded, label)
        result = validation["acceptance_result"]
        critical = validation["critical_violation"]
        code_digest = validation["verifier"]["code_digest"]
    except definitions.DefinitionError as exc:
        raise VerificationError(str(exc)) from exc
    except (KeyError, TypeError, AttributeError) as exc:
        raise VerificationError(f"{label} is malformed: {exc!r}") from exc
    evidence = {
        "events": loaded["events_digest"],
        "candidate_patch": loaded["patch_digest"],
        "execution": loaded["digest"],
        "validation": definitions.digest_bytes(data),
    }
    derived = build_observation(
        protocol=protocol, run=run, record=loaded["record"], acceptance_result=result,
        critical_violation=critical, evidence=evidence, code_digest=code_digest,
        validation=validation,
    )
    if execution.record_bytes(derived) != observed:
        raise VerificationError(
            f"{run['run_id']} {OBSERVATION_RECORD} is not the observation its run and validation records yield"
        )
    loaded["validation"] = validation
    return loaded


def comparison_arguments(
    root: Path, context: dict[str, Any], protocol: dict[str, Any], trusted: dict[str, Any],
    *, evaluation_cells: list[dict[str, Any]] | None = None,
) -> list[str]:
    """The protocol, every observation and every evidence file, as comparison arguments."""

    runs_directory, runs_relative = _runs_relative(root, context)
    arguments = ["--protocol", str(context["output"] / definitions.PROTOCOL_RECORD)]
    observed = 0
    recorded: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for run in context["runs"]:
        run_directory = runs_directory / run["run_id"]
        if os.path.islink(run_directory) or (os.path.lexists(run_directory) and not run_directory.is_dir()):
            raise VerificationError(f"{run['run_id']} run directory is not a plain directory")
        if not os.path.lexists(run_directory / execution.EXECUTION_RECORD):
            require_no_verification_without_record(run_directory)
            if evaluation_cells is not None:
                evaluation_cells.append(evaluation_cell(run, None))
            continue
        if _verification_state(run_directory) != "verified":
            raise VerificationError(f"{run['run_id']} is recorded but not verified; run verify first")
        loaded = require_consistent_verification(root, context, protocol, run, runs_relative, trusted)
        recorded.append((run, loaded))
        if evaluation_cells is not None:
            evaluation_cells.append(evaluation_cell(run, loaded))
        arguments.extend(("--observation", str(run_directory / OBSERVATION_RECORD)))
        for _, name in EVIDENCE_FILES:
            arguments.extend(("--evidence", str(run_directory / name)))
        if "read_only" in context["cases"][run["case_id"]]["frozen"]:
            arguments.extend(("--evidence", str(run_directory / "answer.json")))
        observed += 1
    if not observed:
        raise VerificationError("this experiment has no verified run to compare")
    require_run_sequence(recorded, context)
    return arguments


def evaluation_cell(run: dict[str, Any], loaded: dict[str, Any] | None) -> dict[str, Any]:
    """Display existing verified facts, not a second grader or comparison."""
    cell = {key: run[key] for key in ("run_id", "case_id", "configuration_id", "repetition")}
    if loaded is None:
        return cell | {"static": {"status": "not_observed"}, "dynamic": {"status": "not_recorded"}}
    record, validation = loaded["record"], loaded["validation"]
    readonly = validation.get("read_only")
    static = {"status": "observed", "judgment_kind": validation["verifier"]["judgment_kind"],
              "verifier_code_digest": validation["verifier"]["code_digest"],
              "acceptance_result": readonly["score"]["acceptance_result"] if readonly is not None else validation["acceptance_result"],
              "critical_violation": validation["critical_violation"]}
    if readonly is not None:
        static["finite_gold_score"] = readonly["score"]
        static["grader_digest"] = readonly["grader_digest"]
    dynamic = {"status": record["outcome"], "exit_status": record["exit_status"],
               "timed_out": record["timed_out"], "retried": record["retried"],
               "telemetry": record["telemetry"],
               "reviewer_trace": readonly.get("reviewer_trace", {"status": "not_observed"}) if readonly is not None else {"status": "not_observed"},
               "evidence": {"execution_digest": loaded["digest"], "events_digest": loaded["events_digest"]}}
    if "resources" in record:
        resource = record["resources"]
        gateway = resource["gateway"]
        dynamic["resources"] = {
            "scope": resource["resource_scope"], "controller_digest": resource["controller_digest"],
            "requested_limits": resource["limits"], "readback": resource["readback"],
            "configuration": resource["configuration"], "counters": resource["counters"],
            "interval": resource["interval"], "uncontrolled": resource["uncontrolled"],
            "cleanup": resource["cleanup"],
            "initial_gateway": ({"affinity": gateway["affinity"], "scheduler": gateway["scheduler"]}
                                if gateway is not None else {"status": "not_observed"}),
        }
    if "read_only" in record and "reviewer_trace" in record["read_only"]:
        dynamic["parent_observations"] = record["read_only"]["reviewer_trace"]
        dynamic["evidence"]["answer_digest"] = record["artifacts"]["answer"]["digest"]
    return cell | {"acceptance_result": validation["acceptance_result"],
                   "static": static, "dynamic": dynamic}


def evaluation_classes_output(result: subprocess.CompletedProcess[bytes], cells: list[dict[str, Any]], output_format: str) -> bytes:
    """Keep the original engine's complete aggregate, including its blockers."""
    limit = 256 * 1024
    if len(result.stdout) > limit:
        raise VerificationError("evaluation-class aggregate exceeds the output byte bound")
    aggregate = definitions.parse_json_object(result.stdout, "original comparison report")
    report = {"schema_version": 1, "record_type": "evaluation_classes", "cells": cells,
              "aggregate": aggregate,
              "authority": "Local evidence correspondence only; no provider authentication, general review-quality claim or additional adoption authority."}
    if output_format == "json":
        data = execution.record_bytes(report)
    else:
        data = ("Evaluation classes: same frozen roster, no additional scoring\n"
                + report["authority"] + "\n"
                + json.dumps(cells, ensure_ascii=False, indent=2)
                + "\nAggregate: unchanged comparison engine\n"
                + json.dumps(aggregate, ensure_ascii=False, indent=2) + "\n").encode()
    if len(data) > limit:
        raise VerificationError("evaluation-class report exceeds the output byte bound; no cells were omitted")
    return data


def compare_experiment(
    root: Path,
    experiment_path: str,
    *,
    output_format: str = "text",
    tool_root: Path | None = None,
    evaluation_classes: bool = False,
) -> subprocess.CompletedProcess[bytes]:
    """Run the frozen comparison command over every observation and evidence file."""

    root = root.resolve()
    tool_root = (tool_root or Path(__file__).resolve().parents[2]).resolve()
    context = execution.recheck_resolved(root, experiment_path, tool_root)
    require_runnable(context)
    _, protocol = load_comparison(tool_root, context)
    runner = execution.load_runner(tool_root)
    trusted = trusted_verifier(runner, verifier_code_digest(), runner_digest_for(tool_root))
    cells = [] if evaluation_classes else None
    arguments = comparison_arguments(root, context, protocol, trusted, evaluation_cells=cells)
    command = [sys.executable, "-B", str(tool_root / definitions.COMPARISON_COMMAND), *arguments,
               "--format", "json" if evaluation_classes else output_format]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
            cwd=root,
            check=False,
        )
    except OSError as exc:
        raise VerificationError(f"the comparison command could not run: {exc}") from exc
    if not evaluation_classes or result.returncode:
        return result
    return subprocess.CompletedProcess(
        result.args, result.returncode, evaluation_classes_output(result, cells, output_format), result.stderr)
