"""Execute each frozen evaluation run once in its own Bubblewrap sandbox.

This module is root-only evaluation tooling for this repository. `run` reads
the experiment that `resolve` froze under `.agent-artifacts/evaluations/`,
refuses it when any bound digest no longer matches the current files, and then
executes every run of its matrix exactly once, in frozen order.

Each run starts from a fresh fixture repository at its case baseline. Codex
runs under Bubblewrap with only that writable clone and a fresh scratch
directory mounted, fresh HOME, TMPDIR and XDG directories inside the scratch,
a staged copy of `auth.json` as its only credential, and an allowlisted
environment. The run keeps only bounded, redacted evidence under
`runs/<run-id>/` of its experiment and removes its clone and scratch.
"""

from __future__ import annotations

import datetime
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import shlex
import stat
import subprocess
import tempfile
import threading
import time
from types import ModuleType
import urllib.parse
from typing import Any, Callable, Sequence

from project_workflow import agent_eval_definitions as definitions
from project_workflow import agent_eval_read_only as read_only
from project_workflow import worker_backends


SCHEMA_VERSION = 1
RUNNER_COMMAND = "scripts/project_workflow/sandbox_runtime.py"
RUNS_DIRECTORY = "runs"
EXECUTION_RECORD = "execution.json"
EVENTS_RECORD = "events.jsonl"
STDERR_RECORD = "stderr.txt"
PATCH_RECORD = "candidate.patch"
REDACTION_REPORT = "redaction-report.json"

# The comparison command accepts evidence files of at most 8 MiB, and every
# retained artifact must stay below that bound.
MAX_ARTIFACT_BYTES = 8 * 1024 * 1024
MAX_RECORD_BYTES = 8 * 1024 * 1024
EVENTS_CAPTURE_BYTES = 7 * 1024 * 1024
STDERR_CAPTURE_BYTES = 1024 * 1024
STDERR_RETAINED_BYTES = 64 * 1024
VERSION_TIMEOUT_SECONDS = 30
VERSION_OUTPUT_BYTES = 4096
MAX_OBSERVED_TEXT = 128
DRAIN_CHUNK_BYTES = 65536
JOIN_SECONDS = 5.0

# Bounds on reading the working tree the evaluated agent left behind.
MAX_WORKTREE_ENTRIES = 4096
MAX_WORKTREE_DEPTH = 32
MAX_WORKTREE_BYTES = 32 * 1024 * 1024

# A staged credential value shorter than this cannot be replaced without
# rewriting unrelated evidence, so an auth file holding one refuses the run.
MIN_REDACTABLE_VALUE_BYTES = 4
MAX_AUTH_BYTES = 256 * 1024
# A refreshed credential is accepted for redaction only in the shape of the
# staged value it replaces: a JWT for a JWT, otherwise a long run of token
# characters with no path or dot separators, so no event key, event type or
# file path can be chosen for redaction.
REFRESHED_JWT = re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")
REFRESHED_TOKEN = re.compile(r"[A-Za-z0-9_-]{32,}")
REDACTION_MARKER = b"[REDACTED]"

SUPPORTED_BACKEND = worker_backends.CODEX_BACKEND_ID
SUPPORTED_CONTEXT_POLICY = "task_frame_then_case_task"
SUPPORTED_TOOL_POLICY = "codex_exec_workspace_write"
SUPPORTED_SUBAGENT_TOPOLOGY = "single_agent"

OUTCOMES = ("completed", "failed", "timed_out", "model_unavailable")
TOKEN_FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")
NOT_OBSERVED = {"status": "not_observed"}

# The session rollout is the one place the current Codex CLI reports the
# model and reasoning effort of a run: its turn_context entries are written
# by the CLI itself at the start of a turn and carry the settings the CLI
# resolved for that turn. Whether the provider actually applied those
# values cannot be told from client-side records, so the source names
# exactly what the values are and nothing more.
ROLLOUT_SOURCE = "codex rollout turn_context (CLI-resolved settings)"
# Bounds on harvesting the rollout before the scratch is removed. One run
# writes one session, but a hostile or malfunctioning CLI could write many
# files or very large ones, so the harvest is capped like every other read:
# discovery stops at the file bound, and the walk itself is bounded in
# entries and depth.
MAX_ROLLOUT_FILES = 64
MAX_ROLLOUT_BYTES = 32 * 1024 * 1024
MAX_ROLLOUT_ENTRIES = 4096
MAX_ROLLOUT_DEPTH = 8

# The per-request timeline (C6, second half) records when each step of a
# run happened, so a timeout or a slow run can be split into its parts
# instead of only its total. Codex entries come from the rollout's own
# event_msg timestamps; OpenCode Go entries come from the relay's per
# request timings. Only the kind and the offset are kept, never content.
MAX_TIMELINE_ENTRIES = 2000
TIMELINE_EVENT_KINDS = {
    "task_started": "turn_started",
    "agent_message": "agent_message",
    "exec_command_begin": "tool_started",
    "exec_command_end": "tool_finished",
    "patch_apply_begin": "tool_started",
    "patch_apply_end": "tool_finished",
    "task_complete": "turn_completed",
}
TIMELINE_KINDS = frozenset(TIMELINE_EVENT_KINDS.values()) | frozenset(
    ("upstream_request_started", "upstream_response_started", "upstream_request_finished")
)
TIMELINE_SOURCE_BOUNDARIES = {
    ROLLOUT_SOURCE: "process_start",
    "opencode relay request timings": "transport_start",
}
OPENCODE_TIMELINE_SOURCE = "opencode relay request timings"


def rollout_timestamp(value: Any) -> float | None:
    """Parse one rollout line's UTC timestamp, or None when it is not one."""

    if not isinstance(value, str):
        return None
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.timestamp()


def timeline_entries(pairs: list[tuple[float, str]], start: float) -> list[dict[str, Any]] | None:
    """Offset sorted timestamp/kind pairs from a start, or None when any
    entry would fall before the start or the shape is not reportable."""

    entries: list[dict[str, Any]] = []
    # Sort by timestamp alone: Python's sort is stable, so events that
    # share a timestamp keep the rollout's own order instead of being
    # reordered alphabetically by kind (which would place a finish
    # before its start).
    for stamp, kind in sorted(pairs, key=lambda pair: pair[0]):
        offset = round(stamp - start, 3)
        if offset < 0:
            return None
        entries.append({"offset_seconds": offset, "kind": kind})
    return entries or None

# Credential shapes redacted from events and stderr in addition to the staged
# auth.json values. They recognize known shapes, not every secret.
# Each token shape starts at a word boundary, so ordinary hyphenated words
# such as "task-..." or "disk-..." never match.
_TOKEN_START = rb"(?<![A-Za-z0-9])"
CREDENTIAL_PATTERNS: tuple[tuple[str, re.Pattern[bytes]], ...] = (
    ("openai_key", re.compile(_TOKEN_START + rb"sk-[A-Za-z0-9_-]{16,}")),
    ("github_token", re.compile(_TOKEN_START + rb"gh[pousr]_[A-Za-z0-9_]{16,}")),
    ("github_pat", re.compile(_TOKEN_START + rb"github_pat_[A-Za-z0-9_]{20,}")),
    ("slack_token", re.compile(_TOKEN_START + rb"xox[baprs]-[A-Za-z0-9-]{16,}")),
    ("aws_access_key", re.compile(_TOKEN_START + rb"AKIA[0-9A-Z]{16}(?![0-9A-Z])")),
    ("jwt", re.compile(_TOKEN_START + rb"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    ("bearer_token", re.compile(rb"(?i)(?<=bearer )[A-Za-z0-9._~+/-]{16,}=*")),
    (
        "private_key",
        re.compile(
            rb"-----BEGIN [A-Z ]*PRIVATE KEY-----[A-Za-z0-9+/=\\ \t\r\n]*?-----END [A-Z ]*PRIVATE KEY-----"
        ),
    ),
)

# A turn failure reports that one named model is unsupported, unavailable,
# missing or inaccessible. The model must be named, quoted or shaped like a
# model identifier, so ordinary stream or provider trouble that merely
# mentions "model" stays a failure.
_MODEL_NAME = r"(?:['\"`][^'\"`\s]{1,100}['\"`]|[A-Za-z][\w.:/-]*[-\d][\w.:/-]*)"
_MODEL_REFUSAL = r"(?:is\s+)?(?:not supported|unsupported|not available|unavailable|does not exist|not found)\b"
MODEL_UNAVAILABLE_PATTERNS = (
    re.compile(rf"{_MODEL_NAME}\s+model\s+{_MODEL_REFUSAL}", re.IGNORECASE),
    re.compile(rf"\bmodel\s+{_MODEL_NAME}\s+{_MODEL_REFUSAL}", re.IGNORECASE),
    re.compile(
        rf"(?:do(?:es)? not have access|no access|not allowed to (?:use|access))\s+(?:to\s+)?(?:the\s+)?model\s+{_MODEL_NAME}",
        re.IGNORECASE,
    ),
    re.compile(r"\bmodel_not_found\b"),
)
OBSERVED_TEXT = re.compile(r"[\x21-\x7e](?:[\x20-\x7e]{0,126}[\x21-\x7e])?")


class ExecutionError(ValueError):
    """A precondition, recheck or harness failure that stops `run`."""


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------
# Redaction


def credential_fields(auth_bytes: bytes) -> dict[tuple[Any, ...], str] | None:
    """Map every nonempty string value of a JSON auth file to its key path.

    Returns None when the file is not JSON.
    """

    try:
        parsed: Any = json.loads(auth_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        return None
    fields: dict[tuple[Any, ...], str] = {}
    pending: list[tuple[tuple[Any, ...], Any]] = [((), parsed)]
    while pending:
        path, item = pending.pop()
        if isinstance(item, dict):
            pending.extend((path + (key,), value) for key, value in item.items())
        elif isinstance(item, list):
            pending.extend((path + (index,), value) for index, value in enumerate(item))
        elif isinstance(item, str) and item:
            fields[path] = item
    return fields


def credential_leaves(auth_bytes: bytes) -> list[str]:
    """Return every nonempty string value of an auth file.

    A file that is not JSON contributes each nonempty stripped line instead.
    """

    fields = credential_fields(auth_bytes)
    if fields is None:
        leaves = [line.strip() for line in auth_bytes.decode("utf-8", "replace").splitlines()]
    else:
        leaves = list(fields.values())
    return sorted({leaf for leaf in leaves if leaf})


def read_staged_auth(scratch: Path) -> bytes | None:
    """Read scratch/codex-home/auth.json without following links, within a bound."""

    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0)
    descriptors: list[int] = []
    try:
        descriptors.append(os.open(scratch, directory_flags))
        descriptors.append(os.open("codex-home", directory_flags, dir_fd=descriptors[-1]))
        descriptors.append(os.open("auth.json", file_flags, dir_fd=descriptors[-1]))
        if not stat.S_ISREG(os.fstat(descriptors[-1]).st_mode):
            return None
        data = os.read(descriptors[-1], MAX_AUTH_BYTES + 1)
    except OSError:
        return None
    finally:
        for descriptor in descriptors:
            os.close(descriptor)
    return data if len(data) <= MAX_AUTH_BYTES else None


def refreshed_shape_matches(staged: str, value: str) -> bool:
    """Accept a refreshed value only in the staged value's shape and length range."""

    shape = REFRESHED_JWT if REFRESHED_JWT.fullmatch(staged) else REFRESHED_TOKEN
    return bool(shape.fullmatch(value)) and len(staged) // 2 <= len(value) <= 2 * len(staged)


class Redactor:
    """Replace staged credential values and credential shapes with one marker.

    Every nonempty string value of the staged auth.json is replaced, whatever
    its length. A value shorter than MIN_REDACTABLE_VALUE_BYTES refuses the
    run instead, because replacing it would rewrite unrelated evidence and
    keeping it would retain a staged value. Values Codex refreshed during the
    run are replaced too and counted separately.
    """

    def __init__(self, auth_bytes: bytes) -> None:
        leaves = credential_leaves(auth_bytes)
        short = [leaf for leaf in leaves if len(leaf.encode("utf-8")) < MIN_REDACTABLE_VALUE_BYTES]
        if short:
            raise ExecutionError(
                f"the Codex auth file holds {len(short)} string value(s) shorter than "
                f"{MIN_REDACTABLE_VALUE_BYTES} bytes, which cannot be redacted without rewriting "
                "unrelated evidence; run refuses rather than retain them"
            )
        if any(leaf.encode("utf-8") in REDACTION_MARKER for leaf in leaves):
            raise ExecutionError("the Codex auth file holds a value that the redaction marker itself contains")
        if any(json.dumps(leaf)[1:-1] != leaf for leaf in leaves):
            raise ExecutionError(
                "the Codex auth file holds a value that JSON escaping changes, so a quoted copy of it could "
                "escape redaction; run refuses rather than retain it"
            )
        self.staged_fields = credential_fields(auth_bytes) or {}
        self.staged_value_count = len(leaves)
        self.refreshed_value_count = 0
        self._kinds: dict[bytes, str] = {}
        self._add(leaves, "staged")

    @property
    def values(self) -> list[bytes]:
        # Replace longer values first, so a value that contains another is
        # replaced whole.
        return sorted(self._kinds, key=lambda value: (-len(value), value))

    def _add(self, leaves: list[str], kind: str) -> None:
        # No accepted value changes under JSON escaping, so its raw bytes also
        # find it however deeply it is quoted inside events.
        for leaf in leaves:
            self._kinds.setdefault(leaf.encode("utf-8"), kind)

    def add_refreshed(self, scratch: Path) -> bool:
        """Also replace credentials Codex refreshed in its staged auth file.

        Only a changed value at a key path that held a staged value, in that
        staged value's shape, is accepted, so the agent cannot make redaction
        rewrite event keys, event types, file paths or the marker. Other values
        in that file are not redacted. Returns whether any staged value
        changed, which means Codex replaced the credential during the run.
        """

        data = read_staged_auth(scratch)
        if data is None:
            return False
        current = credential_fields(data) or {}
        changed = [path for path, value in self.staged_fields.items() if current.get(path, value) != value]
        fresh = sorted(
            {
                current[path]
                for path in changed
                if isinstance(current.get(path), str)
                and refreshed_shape_matches(self.staged_fields[path], current[path])
            }
        )
        self.refreshed_value_count = len(fresh)
        self._add(fresh, "refreshed")
        return bool(changed)

    def redact_values(self, data: bytes) -> tuple[bytes, dict[str, int]]:
        counts = {"staged_credential_values": 0, "refreshed_credential_values": 0}
        for value in self.values:
            occurrences = data.count(value)
            if occurrences:
                counts[f"{self._kinds[value]}_credential_values"] += occurrences
                data = data.replace(value, REDACTION_MARKER)
        return data, counts

    def redact_all(self, data: bytes) -> tuple[bytes, dict[str, Any]]:
        data, counts = self.redact_values(data)
        patterns: dict[str, int] = {}
        for name, pattern in CREDENTIAL_PATTERNS:
            data, replaced = pattern.subn(REDACTION_MARKER, data)
            if replaced:
                patterns[name] = replaced
        return data, {**counts, "credential_patterns": patterns}

    def contains_value(self, data: bytes) -> bool:
        return any(value in data for value in self._kinds)

    def contains_credential(self, data: bytes) -> bool:
        return self.contains_value(data) or any(pattern.search(data) for _, pattern in CREDENTIAL_PATTERNS)


def drop_partial_line(data: bytes) -> bytes:
    """Drop bytes after the last newline, so a cut secret is never retained."""

    end = data.rfind(b"\n")
    return data[: end + 1] if end >= 0 else b""


def fit_lines(data: bytes, limit: int) -> tuple[bytes, bool]:
    """Keep whole lines below `limit` bytes; report whether anything was cut."""

    if len(data) < limit:
        return data, False
    return drop_partial_line(data[: limit - 1]), True


# ---------------------------------------------------------------------------
# Bounded process execution


def _kill_group(process: subprocess.Popen[bytes]) -> None:
    # Once the leader is reaped its id may be reused, so never signal it then.
    if process.returncode is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            process.kill()
        except OSError:
            pass


def run_bounded_process(
    argv: Sequence[str],
    *,
    env: dict[str, str],
    stdin: bytes,
    timeout_seconds: float,
    stdout_limit: int,
    stderr_limit: int,
    cwd: Path | None = None,
    capture_lifecycle: bool = False,
    resource_scope: Any = None,
) -> dict[str, Any]:
    """Run one command with stdin under a hard time bound and output bounds.

    The command starts in its own process group, which is killed when the
    time bound passes or stdout exceeds its bound. Stderr beyond its bound is
    drained and discarded. Neither bound is a retry signal.
    """

    started = time.monotonic()
    process = subprocess.Popen(  # noqa: S603 - argv is parent-owned and fully resolved
        list(argv) if resource_scope is None else resource_scope.command(list(argv)),
        cwd=cwd,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        **({"pass_fds": resource_scope.pass_fds} if resource_scope is not None else {}),
    )
    process_started_ns = time.time_ns()
    if resource_scope is not None:
        try:
            resource_scope.confirm_process(process, timeout_seconds)
        except BaseException:
            try:
                resource_scope.kill()
            finally:
                _kill_group(process)
                for stream in (process.stdin, process.stdout, process.stderr):
                    if stream is not None:
                        stream.close()
            raise
    lock = threading.Lock()
    buffers = {"stdout": bytearray(), "stderr": bytearray()}
    limits = {"stdout": max(0, int(stdout_limit)), "stderr": max(0, int(stderr_limit))}
    truncated = {"stdout": False, "stderr": False}
    read_failures: list[str] = []

    def feed() -> None:
        try:
            assert process.stdin is not None
            process.stdin.write(stdin)
        except (BrokenPipeError, OSError):
            pass
        finally:
            try:
                assert process.stdin is not None
                process.stdin.close()
            except OSError:
                pass

    def drain(stream: Any, key: str) -> None:
        try:
            while True:
                chunk = stream.read(DRAIN_CHUNK_BYTES)
                if not chunk:
                    return
                with lock:
                    room = limits[key] - len(buffers[key])
                    if room > 0:
                        buffers[key] += chunk[:room]
                    overflowed = len(chunk) > room
                    if overflowed:
                        truncated[key] = True
                if overflowed and key == "stdout":
                    _kill_group(process)
                    return
        except (OSError, MemoryError) as exc:
            with lock:
                read_failures.append(f"{key} reader stopped early: {exc.__class__.__name__}")
            _kill_group(process)
        finally:
            try:
                stream.close()
            except OSError:
                pass

    threads = [
        threading.Thread(target=feed, daemon=True),
        threading.Thread(target=drain, args=(process.stdout, "stdout"), daemon=True),
        threading.Thread(target=drain, args=(process.stderr, "stderr"), daemon=True),
    ]
    for thread in threads:
        thread.start()
    timed_out = False
    try:
        remaining = timeout_seconds if resource_scope is None else max(0.0, timeout_seconds - (time.monotonic() - started))
        process.wait(timeout=remaining)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_group(process)
        process.wait()
    except BaseException:
        # An interrupted parent never leaves the sandbox running.
        _kill_group(process)
        process.wait()
        raise
    elapsed = time.monotonic() - started
    if resource_scope is not None:
        resource_scope.kill()
    for thread in threads:
        thread.join(timeout=JOIN_SECONDS)
    if any(thread.is_alive() for thread in threads):
        _kill_group(process)
        for thread in threads:
            thread.join(timeout=JOIN_SECONDS)
        if any(thread.is_alive() for thread in threads):
            read_failures.append("a pipe reader did not finish after the process group was killed")
    return {
        "returncode": process.returncode,
        "stdout": bytes(buffers["stdout"]),
        "stderr": bytes(buffers["stderr"]),
        "stdout_truncated": truncated["stdout"],
        "stderr_truncated": truncated["stderr"],
        "timed_out": timed_out,
        "elapsed_seconds": elapsed,
        "process_started_unix_ns": process_started_ns,
        "read_failures": read_failures,
        **({"process": {"launcher": "bubblewrap", "pid": process.pid,
                        "started_unix_ns": process_started_ns, "finished_unix_ns": time.time_ns(),
                        "exit_status": process.returncode}} if capture_lifecycle else {}),
    }


# ---------------------------------------------------------------------------
# Event interpretation


def parse_events(stdout: bytes) -> tuple[list[dict[str, Any]], int]:
    """Return the JSON object events and the count of other nonempty lines."""

    events: list[dict[str, Any]] = []
    malformed = 0
    for line in stdout.split(b"\n"):
        if not line.strip():
            continue
        try:
            value = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
            malformed += 1
            continue
        if isinstance(value, dict) and isinstance(value.get("type"), str):
            events.append(value)
        else:
            malformed += 1
    return events, malformed


def _failure_messages(events: list[dict[str, Any]]) -> list[str]:
    messages: list[str] = []
    for event in events:
        if event["type"] == "error" and isinstance(event.get("message"), str):
            messages.append(event["message"])
        elif event["type"] == "turn.failed":
            error = event.get("error")
            if isinstance(error, dict) and isinstance(error.get("message"), str):
                messages.append(error["message"])
    return messages


def classify_outcome(result: dict[str, Any], events: list[dict[str, Any]]) -> tuple[str, str]:
    """Classify one run from its exit status and events; never retry."""

    if result["timed_out"]:
        return "timed_out", "case_timeout"
    failed_turn = any(event["type"] == "turn.failed" for event in events)
    completed_turn = any(event["type"] == "turn.completed" for event in events)
    complete_output = not result["stdout_truncated"] and not result["read_failures"]
    if complete_output and result["returncode"] == 0 and completed_turn and not failed_turn:
        return "completed", "turn_completed"
    for message in _failure_messages(events):
        if any(pattern.search(message) for pattern in MODEL_UNAVAILABLE_PATTERNS):
            return "model_unavailable", "model_unavailable_reported"
    if result["stdout_truncated"]:
        return "failed", "events_over_limit"
    if result["read_failures"]:
        return "failed", "output_unreadable"
    if failed_turn:
        return "failed", "turn_failed"
    if result["returncode"] != 0:
        return "failed", "nonzero_exit"
    return "failed", "turn_not_completed"


def observed_text(value: Any, redactor: Redactor) -> str | None:
    """Return a bounded printable identifier, or None when it cannot be reported."""

    if not isinstance(value, str) or not OBSERVED_TEXT.fullmatch(value):
        return None
    raw = value.encode("utf-8")
    if redactor.contains_value(raw) or REDACTION_MARKER in raw:
        return None
    if any(pattern.search(raw) for _, pattern in CREDENTIAL_PATTERNS):
        return None
    return value


def harvest_rollout_settings(scratch: Path, redactor: Redactor) -> dict[str, Any] | None:
    """Return the one CLI-resolved model and effort the run's rollouts record.

    The rollout files under the staged CODEX_HOME are read before the
    scratch is removed. The directory chain is opened relative to verified
    descriptors with O_NOFOLLOW, as read_staged_auth does, so a link the
    evaluated process planted in any component cannot redirect the read
    outside the scratch. Every turn_context entry must carry the same
    model and effort; no rollout, an unreadable or malformed record, a
    turn_context whose shape has changed, or entries that disagree yield
    None, which telemetry records as not_observed. Values pass the same
    reporting screen as event values, so a value holding a staged
    credential or a known credential shape is never reported; the rollout
    itself is never retained.

    The same walk also collects the per-request timeline: the timestamps
    and kinds of the rollout's event_msg entries, as (epoch, kind) pairs
    under "timeline". A line that cannot supply a timestamp costs only
    the timeline (recorded as None), never the settings.
    """

    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0)
    try:
        scratch_fd = os.open(scratch, directory_flags)
        try:
            codex_home_fd = os.open("codex-home", directory_flags, dir_fd=scratch_fd)
        finally:
            os.close(scratch_fd)
        try:
            sessions_fd = os.open("sessions", directory_flags, dir_fd=codex_home_fd)
        finally:
            os.close(codex_home_fd)
    except OSError:
        return None
    blobs: list[bytes] = []
    state = {"entries": 0, "bytes": 0, "overflow": False}

    def visit(directory_fd: int, depth: int) -> None:
        if state["overflow"]:
            return
        try:
            names = os.listdir(directory_fd)
        except OSError:
            state["overflow"] = True
            return
        for name in names:
            if state["overflow"]:
                return
            state["entries"] += 1
            if state["entries"] > MAX_ROLLOUT_ENTRIES:
                state["overflow"] = True
                return
            try:
                info = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
            except OSError:
                state["overflow"] = True
                return
            if stat.S_ISDIR(info.st_mode):
                if depth >= MAX_ROLLOUT_DEPTH:
                    state["overflow"] = True
                    return
                try:
                    child_fd = os.open(name, directory_flags, dir_fd=directory_fd)
                except OSError:
                    state["overflow"] = True
                    return
                try:
                    visit(child_fd, depth + 1)
                finally:
                    os.close(child_fd)
            elif stat.S_ISREG(info.st_mode) and name.startswith("rollout-") and name.endswith(".jsonl"):
                if len(blobs) >= MAX_ROLLOUT_FILES:
                    state["overflow"] = True
                    return
                try:
                    file_fd = os.open(name, file_flags, dir_fd=directory_fd)
                except OSError:
                    state["overflow"] = True
                    return
                try:
                    if not stat.S_ISREG(os.fstat(file_fd).st_mode):
                        state["overflow"] = True
                        return
                    chunks = []
                    while True:
                        chunk = os.read(file_fd, 1024 * 1024)
                        if not chunk:
                            break
                        state["bytes"] += len(chunk)
                        if state["bytes"] > MAX_ROLLOUT_BYTES:
                            state["overflow"] = True
                            return
                        chunks.append(chunk)
                finally:
                    os.close(file_fd)
                blobs.append(b"".join(chunks))
            # Links, special files and non-rollout files are not evidence
            # and are never followed or read.

    try:
        visit(sessions_fd, 0)
    finally:
        os.close(sessions_fd)
    if state["overflow"] or not blobs:
        return None
    pairs: set[tuple[str | None, str | None]] = set()
    timeline: list[tuple[float, str]] = []
    timeline_sound = True
    for blob in blobs:
        for line in blob.splitlines():
            try:
                record = json.loads(line)
            except (ValueError, RecursionError):
                # A malformed, truncated or excessively nested record may
                # carry settings the readable ones do not, so the harvest
                # as a whole is incomplete evidence and confirms nothing.
                return None
            if not isinstance(record, dict):
                continue
            if record.get("type") == "event_msg":
                # The timeline is a separate, weaker claim than the
                # settings: a line whose shape cannot be read costs only
                # the timeline, never the model and effort above.
                payload = record.get("payload")
                payload_type = payload.get("type") if isinstance(payload, dict) else None
                kind = (
                    TIMELINE_EVENT_KINDS.get(payload_type)
                    if isinstance(payload_type, str)
                    else None
                )
                if kind is not None:
                    stamp = rollout_timestamp(record.get("timestamp"))
                    if stamp is None or len(timeline) >= MAX_TIMELINE_ENTRIES:
                        timeline_sound = False
                    else:
                        timeline.append((stamp, kind))
            if record.get("type") != "turn_context":
                continue
            payload = record.get("payload")
            if not isinstance(payload, dict):
                return None
            # Both fields must be present: an absent effort is a changed
            # record shape, not a recorded null, and reading it as null
            # would claim the CLI reported reasoning as unsupported.
            if "model" not in payload or "effort" not in payload:
                return None
            model = payload["model"]
            effort = payload["effort"]
            if model is not None and not isinstance(model, str):
                return None
            if effort is not None and not isinstance(effort, str):
                return None
            pairs.add((model, effort))
    if len(pairs) != 1:
        return None
    model, effort = next(iter(pairs))
    if model is None:
        return None
    screened_model = observed_text(model, redactor)
    screened_effort = observed_text(effort, redactor) if effort is not None else None
    if screened_model is None or (effort is not None and screened_effort is None):
        return None
    return {
        "model": screened_model,
        "effort": screened_effort,
        "timeline": sorted(timeline, key=lambda entry: entry[0]) if timeline_sound and timeline else None,
    }


def telemetry(
    result: dict[str, Any],
    events: list[dict[str, Any]],
    malformed: int,
    cli_version: str | None,
    redactor: Redactor,
    rollout: dict[str, Any] | None = None,
    started_at: str | float | None = None,
) -> dict[str, Any]:
    """Keep only values the run observed; everything else is not_observed."""

    completed = [event for event in events if event["type"] == "turn.completed"]
    tokens: dict[str, Any] = {}
    for field in TOKEN_FIELDS:
        values = []
        for event in completed:
            usage = event.get("usage")
            value = usage.get(field) if isinstance(usage, dict) else None
            if type(value) is not int or value < 0:
                values = []
                break
            values.append(value)
        tokens[field] = (
            {
                "status": "observed",
                "value": sum(values),
                "provenance": "provider",
                "source": "turn.completed usage",
            }
            if completed and values
            else dict(NOT_OBSERVED)
        )

    def count(item_type: str) -> dict[str, Any]:
        if not events:
            return dict(NOT_OBSERVED)
        total = 0
        for event in events:
            item = event.get("item")
            if event["type"] == "item.completed" and isinstance(item, dict) and item.get("type") == item_type:
                total += 1
        return {"status": "observed", "value": total, "source": "events"}

    models = set()
    for event in events:
        model = event.get("model")
        if model is not None:
            models.add(observed_text(model, redactor))
    # The rollout is the primary source: it is the CLI's own record of the
    # settings it resolved. Event values remain a fallback for a CLI whose
    # events carry a model, which the current CLI's events do not.
    observed_model = (
        {"status": "observed", "value": rollout["model"], "source": ROLLOUT_SOURCE}
        if rollout is not None
        else (
            {"status": "observed", "value": next(iter(models)), "source": "events"}
            if len(models) == 1 and None not in models
            else dict(NOT_OBSERVED)
        )
    )
    observed_reasoning_settings = (
        {
            "status": "observed",
            "supported": rollout["effort"] is not None,
            "effort": rollout["effort"],
            "source": ROLLOUT_SOURCE,
        }
        if rollout is not None
        else dict(NOT_OBSERVED)
    )
    request_timeline: dict[str, Any] = dict(NOT_OBSERVED)
    if rollout is not None and rollout.get("timeline") and started_at is not None:
        start = (
            float(started_at)
            if isinstance(started_at, (int, float)) and not isinstance(started_at, bool)
            else rollout_timestamp(started_at)
        )
        entries = timeline_entries(rollout["timeline"], start) if start is not None else None
        if entries:
            request_timeline = {
                "status": "observed",
                "source": ROLLOUT_SOURCE,
                "boundary": TIMELINE_SOURCE_BOUNDARIES[ROLLOUT_SOURCE],
                "entries": entries,
            }
    return {
        "elapsed_seconds": {
            "status": "observed",
            "value": round(result["elapsed_seconds"], 3),
            "boundary": "process_start_to_exit",
        },
        "request_timeline": request_timeline,
        "tokens": tokens,
        "agent_message_count": count("agent_message"),
        "command_count": count("command_execution"),
        "event_count": len(events),
        "malformed_event_lines": malformed,
        "observed_model": observed_model,
        "observed_runtime": (
            {"status": "observed", "value": cli_version, "source": "codex --version"}
            if cli_version is not None
            else dict(NOT_OBSERVED)
        ),
        "observed_reasoning_settings": observed_reasoning_settings,
        "instruction_loading": dict(NOT_OBSERVED),
        "billed_cost": dict(NOT_OBSERVED),
        "human_interventions": dict(NOT_OBSERVED),
    }


# ---------------------------------------------------------------------------
# Resolved record recheck


def _read_record(root: Path, relative: str) -> tuple[dict[str, Any], bytes]:
    try:
        data = definitions.read_regular(root, relative, "resolved record", MAX_RECORD_BYTES)
        return definitions.parse_json_object(data, f"resolved record {relative}"), data
    except definitions.DefinitionError as exc:
        raise ExecutionError(str(exc)) from exc


def _require_equal(label: str, frozen: Any, current: Any) -> None:
    if frozen != current:
        raise ExecutionError(f"{label} no longer matches the current files; resolve a new experiment id")


def recheck_resolved(root: Path, experiment_path: str, tool_root: Path) -> dict[str, Any]:
    """Load the frozen experiment and refuse it unless the current files reproduce it.

    The three resolved records are compared byte for byte with a fresh resolve
    of the current inputs at the recorded freeze time, so a changed case,
    configuration, instruction asset, registry, environment or experiment, and
    a rewritten record, protocol or matrix, each refuse before any run.
    """

    try:
        _, experiment_id = definitions.require_experiment_path(experiment_path)
        output = definitions.evaluation_directory(root, experiment_id)
    except definitions.DefinitionError as exc:
        raise ExecutionError(str(exc)) from exc
    relative = output.relative_to(root).as_posix()
    stored = {
        name: _read_record(root, f"{relative}/{name}")
        for name in (definitions.EXPERIMENT_RECORD, definitions.PROTOCOL_RECORD, definitions.MATRIX_RECORD)
    }
    record = stored[definitions.EXPERIMENT_RECORD][0]
    matrix = stored[definitions.MATRIX_RECORD][0]
    if record.get("record_type") != "resolved_evaluation_experiment" or record.get("experiment_id") != experiment_id:
        raise ExecutionError(f"{relative}/{definitions.EXPERIMENT_RECORD} is not this experiment's resolved record")
    frozen_at = record.get("frozen_at")
    if not isinstance(frozen_at, str):
        raise ExecutionError("the resolved experiment record has no freeze time")

    temporary = Path(tempfile.mkdtemp(prefix="agent-eval-recheck-"))
    try:
        fresh = temporary / "resolved"
        try:
            definitions.resolve_experiment(
                root, experiment_path, tool_root=tool_root, frozen_at=frozen_at,
                output_directory=fresh,
            )
        except definitions.DefinitionError as exc:
            raise ExecutionError(f"the current files no longer resolve this experiment: {exc}") from exc
        for name, (_, data) in stored.items():
            if (fresh / name).read_bytes() != data:
                raise ExecutionError(
                    f"{relative}/{name} differs from a fresh resolve of the current files; "
                    "resolve a new experiment id"
                )
    finally:
        remove_tree(temporary)

    try:
        cases: dict[str, dict[str, Any]] = {}
        for index, frozen in enumerate(record["cases"]):
            current = definitions.parse_case(root, frozen["reference"], index)
            _require_equal(f"case {frozen['reference']} fixture tree", frozen["fixture_tree"], current["fixture_tree"])
            cases[frozen["case_id"]] = {"frozen": frozen, "files": current.pop("_files")}
        environments = {item["environment_id"]: item for item in record["environments"]}
        cache_files: dict[str, tuple[tuple[str, bytes, bool], ...]] = {}
        acquired: dict[tuple[str, str], tuple[tuple[str, bytes], ...]] = {}
        for identifier, environment in environments.items():
            if environment["cache_policy"] != "warm_snapshot":
                continue
            selected = environment["cache_snapshot"]
            identity = (selected["path"], selected["digest"])
            payload: dict[str, Any] = {"path": identity[0], "digest": identity[1]}
            if "executable_paths" in selected:
                payload["executable_paths"] = selected["executable_paths"]
            parsed = definitions.parse_cache_snapshot(root, payload)
            files = tuple(parsed.pop("_files"))
            _require_equal(f"environment {identifier} cache snapshot", selected, parsed)
            # Bytes are shared per (path, digest); the executable flag is an
            # environment-level declaration, so it is applied per environment.
            if identity not in acquired:
                acquired[identity] = files
            executables = set(parsed.get("executable_paths", ()))
            cache_files[identifier] = tuple(
                (path, data, path in executables) for path, data in acquired[identity]
            )
        configurations = {
            item["configuration_id"]: item | {"environment": environments[item["environment_id"]]}
            for item in record["configurations"]
        }
        runs = matrix["runs"]
    except definitions.DefinitionError as exc:
        raise ExecutionError(f"the resolved experiment no longer matches the current files: {exc}") from exc
    except (KeyError, TypeError) as exc:
        raise ExecutionError(f"the resolved experiment record is malformed: {exc!r}") from exc
    return {
        "experiment_id": experiment_id,
        "output": output,
        "record": record,
        "record_digest": definitions.digest_bytes(stored[definitions.EXPERIMENT_RECORD][1]),
        "runs": runs,
        "cases": cases,
        "configurations": configurations,
        "cache_files": cache_files,
    }


def declare_tuning_use(
    root: Path, experiment_path: str, run_id: str, *, tool_root: Path | None = None,
) -> bytes:
    """Emit an operator declaration, not evidence authenticating real-world use."""
    root = root.resolve()
    tool_root = (tool_root or Path(__file__).resolve().parents[2]).resolve()
    try:
        try:
            definitions.require_id(run_id, "declared tuning-use run_id")
        except definitions.DefinitionError:
            raise ExecutionError("declared tuning-use run_id must use the existing identifier syntax") from None
        context = recheck_resolved(root, experiment_path, tool_root)
        run = next((item for item in context["runs"] if item["run_id"] == run_id), None)
        if run is None:
            raise ExecutionError("declared tuning-use run is absent from the frozen matrix")
        relative = (context["output"] / RUNS_DIRECTORY / run_id / EXECUTION_RECORD).relative_to(root).as_posix()
        data = definitions.read_regular(root, relative, "declared tuning-use execution", MAX_RECORD_BYTES, single_link=True)
        recorded = definitions.parse_json_object(data, "declared tuning-use execution")
        if (type(recorded.get("schema_version")) is not int
                or recorded["schema_version"] not in (1, 2)
                or recorded.get("record_type") != "evaluation_run_execution"):
            raise ExecutionError("declared tuning-use source is not a recorded execution")
        expected = {
            "experiment_id": context["experiment_id"],
            "experiment_record_digest": context["record_digest"],
            "protocol_digest": context["record"]["protocol"]["digest"],
            "matrix_digest": context["record"]["matrix"]["digest"],
            **{key: run[key] for key in (
                "run_id", "order", "repetition", "case_id", "suite", "configuration_id",
                "configuration_digest", "repository_baseline", "timeout_seconds",
            )},
        }
        for key, value in expected.items():
            if type(recorded.get(key)) is not type(value) or recorded[key] != value:
                raise ExecutionError(f"declared tuning-use execution {key} differs from its frozen run")
        definitions.require_choice(recorded.get("outcome"), OUTCOMES, "declared tuning-use execution outcome")
        frozen_case = context["cases"][run["case_id"]]["frozen"]
        entry = {
            "case_id": run["case_id"], "experiment_id": context["experiment_id"], "run_id": run_id,
            "experiment_record_digest": context["record_digest"],
            "execution_record_digest": definitions.digest_bytes(data),
            "case_content_identity": {
                "task_digest": frozen_case["task"]["digest"],
                "acceptance_digest": frozen_case["acceptance"]["digest"],
                "fixture_tree_digest": frozen_case["fixture_tree"]["digest"],
                "validation_commands_digest": frozen_case["validation_commands_digest"],
            },
        }
        uses = list(context["record"].get("tuning_use", {}).get("uses", []))
        if entry not in uses:
            uses.append(entry)
        manifest = definitions.validated_tuning_use_manifest({
            "schema_version": definitions.SCHEMA_VERSION, "record_type": "declared_tuning_use_manifest",
            "declared_only": True, "uses": uses,
        })
        result = record_bytes(manifest)
        if len(result) > definitions.MAX_DEFINITION_BYTES:
            raise ExecutionError("declared tuning-use manifest exceeds the definition byte bound")
        return result
    except definitions.DefinitionError as exc:
        raise ExecutionError(str(exc)) from exc


# The provider each admitted backend actually executes through: the Codex
# backend runs through OpenAI, and the OpenCode Go backend through the
# OpenCode Go provider. Execution follows the backend, never the declared
# provider, so a provider the selected backend cannot implement would be
# silently ignored if it were admitted.
BACKEND_PROVIDERS = {
    worker_backends.CODEX_BACKEND_ID: "openai",
    worker_backends.OPENCODE_GO_BACKEND_ID: "opencode-go",
}


def require_supported(configuration: dict[str, Any]) -> None:
    """Refuse a configuration whose declared policy this runner does not implement."""

    label = f"run configuration {configuration['configuration_id']}"
    expected_provider = BACKEND_PROVIDERS.get(configuration["backend"])
    if expected_provider is not None and configuration["provider"] != expected_provider:
        raise ExecutionError(
            f"{label} provider {configuration['provider']!r} is not supported by run; "
            f"backend {configuration['backend']!r} executes through {expected_provider!r}"
        )
    if configuration["backend"] == "opencode-go":
        if configuration["context_policy"] != SUPPORTED_CONTEXT_POLICY or configuration["tool_policy"] != "opencode_read_only" or configuration["subagent_topology"] != SUPPORTED_SUBAGENT_TOPOLOGY or configuration["reasoning_settings"]["supported"] or configuration["environment"]["network"] != "none":
            raise ExecutionError("unsupported OpenCode evaluation configuration")
        return
    checks = (
        ("backend", configuration["backend"], SUPPORTED_BACKEND),
        ("context_policy", configuration["context_policy"], SUPPORTED_CONTEXT_POLICY),
        ("tool_policy", configuration["tool_policy"], SUPPORTED_TOOL_POLICY),
        ("subagent_topology", configuration["subagent_topology"], SUPPORTED_SUBAGENT_TOPOLOGY),
    )
    for key, value, supported in checks:
        if value != supported:
            raise ExecutionError(f"{label} {key} {value!r} is not supported by run; only {supported!r} is")
    if not configuration["reasoning_settings"]["supported"]:
        raise ExecutionError(f"{label} must declare a reasoning effort for the Codex backend")
    environment = configuration["environment"]
    if environment["sandbox"] != "bubblewrap" or environment["cache_policy"] not in definitions.CACHE_POLICIES:
        raise ExecutionError(f"{label} environment must be a supported Bubblewrap environment")


def build_prompt(root: Path, configuration: dict[str, Any], case: dict[str, Any]) -> bytes:
    """Concatenate the instruction assets, selected Harness Profile assets and task."""

    parts: list[tuple[str, str]] = [(item["path"], item["digest"]) for item in configuration["instruction_assets"]]
    selection = configuration["harness_profile_selection"]
    if selection is not None:
        parts.extend((item["asset_path"], item["content_digest"]) for item in selection["selected_revisions"])
    parts.append((case["task"]["path"], case["task"]["digest"]))
    chunks: list[bytes] = []
    for path, digest in parts:
        try:
            data = definitions.read_regular(root, path, "prompt input", definitions.MAX_INSTRUCTION_ASSET_BYTES)
        except definitions.DefinitionError as exc:
            raise ExecutionError(str(exc)) from exc
        _require_equal(f"prompt input {path}", digest, definitions.digest_bytes(data))
        chunks.append(data if data.endswith(b"\n") else data + b"\n")
    return b"\n".join(chunks)


# ---------------------------------------------------------------------------
# Fixture repository and candidate patch


def _git(arguments: Sequence[str], environment: dict[str, str], *, stdin: bytes = b"") -> bytes:
    try:
        result = subprocess.run(
            ["git", *arguments],
            input=stdin,
            capture_output=True,
            env=environment,
            cwd=environment["TMPDIR"],
            timeout=definitions.GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        raise ExecutionError(f"git {arguments[0]} could not run: {exc.__class__.__name__}") from exc
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip().splitlines()
        raise ExecutionError(f"git {arguments[0]} failed: " + (detail[-1] if detail else f"exit {result.returncode}"))
    return result.stdout


def create_fixture_clone(
    files: list[tuple[str, bytes]], commit: str, work: Path, clone: Path
) -> Path:
    """Rebuild the frozen baseline and check out a fresh writable clone of it."""

    bare = work / "baseline.git"
    built = definitions.build_fixture_baseline(files, bare, work / "git-scratch")
    if built != commit:
        raise ExecutionError(f"the rebuilt fixture baseline {built} differs from the frozen baseline {commit}")
    environment = definitions.git_environment(work / "git-scratch")
    _git(["clone", "--quiet", "--no-hardlinks", "--branch", definitions.BASELINE_IDENTITY["branch"], str(bare), str(clone)], environment)
    _git(["-C", str(clone), "remote", "remove", "origin"], environment)
    head = _git(["-C", str(clone), "rev-parse", "--verify", "HEAD^{commit}"], environment).decode().strip()
    if head != commit:
        raise ExecutionError(f"the fixture clone is at {head}, not at the frozen baseline {commit}")
    return bare


class Unrepresentable(Exception):
    """The working tree holds an entry a candidate patch cannot represent."""


def read_worktree(clone: Path) -> list[tuple[bytes, str, bytes]]:
    """Read the tree the agent left, without following any link.

    Returns (path, mode, data) for every regular file and symlink outside the
    top-level `.git`. Symlink data is the link text, never its target.
    """

    entries: list[tuple[bytes, str, bytes]] = []
    counters = {"entries": 0, "bytes": 0}
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0)

    def visit(descriptor: int, prefix: bytes, depth: int) -> None:
        if depth > MAX_WORKTREE_DEPTH:
            raise Unrepresentable("worktree_too_deep")
        names: list[str] = []
        # Entries are counted while they are listed, so a directory flood
        # stops at the bound instead of being read whole.
        with os.scandir(descriptor) as iterator:
            for entry in iterator:
                if depth == 0 and entry.name == ".git":
                    continue
                counters["entries"] += 1
                if counters["entries"] > MAX_WORKTREE_ENTRIES:
                    raise Unrepresentable("worktree_too_many_entries")
                names.append(entry.name)
        for name in sorted(names):
            raw = os.fsencode(name)
            if raw == b".git" or re.search(rb"[\x00-\x1f\x7f]", raw):
                raise Unrepresentable("worktree_unrepresentable_name")
            try:
                raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise Unrepresentable("worktree_unrepresentable_name") from exc
            info = os.lstat(name, dir_fd=descriptor)
            path = prefix + raw
            if stat.S_ISDIR(info.st_mode):
                child = os.open(name, directory_flags, dir_fd=descriptor)
                try:
                    visit(child, path + b"/", depth + 1)
                finally:
                    os.close(child)
            elif stat.S_ISLNK(info.st_mode):
                target = os.fsencode(os.readlink(name, dir_fd=descriptor))
                entries.append((path, "120000", target))
            elif stat.S_ISREG(info.st_mode):
                counters["bytes"] += info.st_size
                if counters["bytes"] > MAX_WORKTREE_BYTES:
                    raise Unrepresentable("worktree_too_large")
                handle = os.open(name, file_flags, dir_fd=descriptor)
                try:
                    chunks = []
                    remaining = info.st_size + 1
                    while remaining > 0:
                        chunk = os.read(handle, min(remaining, DRAIN_CHUNK_BYTES))
                        if not chunk:
                            break
                        chunks.append(chunk)
                        remaining -= len(chunk)
                finally:
                    os.close(handle)
                data = b"".join(chunks)
                if len(data) != info.st_size:
                    raise Unrepresentable("worktree_changed_while_read")
                mode = "100755" if info.st_mode & 0o111 else "100644"
                entries.append((path, mode, data))
            else:
                raise Unrepresentable("worktree_special_file")

    try:
        root = os.open(clone, directory_flags)
    except OSError as exc:
        raise Unrepresentable("worktree_unreadable") from exc
    try:
        visit(root, b"", 0)
    except OSError as exc:
        raise Unrepresentable("worktree_unreadable") from exc
    finally:
        os.close(root)
    return entries


def _quote_path(path: bytes) -> bytes:
    return b'"' + path.replace(b"\\", b"\\\\").replace(b'"', b'\\"') + b'"'


def candidate_import_stream(entries: list[tuple[bytes, str, bytes]]) -> bytes:
    identity = definitions.BASELINE_IDENTITY
    message = b"evaluation candidate\n"
    chunks = [
        b"commit refs/heads/candidate\n",
        f"committer {identity['committer']} {identity['timestamp']}\n".encode("utf-8"),
        f"data {len(message)}\n".encode("ascii"),
        message,
        b"deleteall\n",
    ]
    for path, mode, data in entries:
        chunks.append(f"M {mode} inline ".encode("ascii") + _quote_path(path) + b"\n")
        chunks.append(f"data {len(data)}\n".encode("ascii"))
        chunks.append(data)
        chunks.append(b"\n")
    chunks.append(b"done\n")
    return b"".join(chunks)


def not_collected_patch(reason: str) -> bytes:
    """The bounded patch evidence kept when no candidate patch could be built.

    It is no valid patch, so applying it fails rather than reading as an
    empty change.
    """

    return f"agent-eval: candidate patch not collected: {reason}\n".encode("ascii")


def collect_candidate_patch(
    clone: Path,
    bare: Path,
    work: Path,
    baseline_files: list[tuple[str, bytes]],
    redactor: Redactor,
) -> tuple[bytes | None, str | None, dict[str, Any]]:
    """Diff the agent's final tree against the baseline without its `.git`.

    Git runs only on the parent-built bare repository with no system or user
    configuration, so nothing the agent wrote into its clone's Git directory
    or attributes can run or alter the diff. Every changed file's bytes, link
    text and path lose staged credential values and credential shapes before
    they enter the candidate tree, so neither a text nor a binary patch can
    carry them. The patch must still apply to the frozen baseline, so it is
    refused, never rewritten, when a baseline file it touches or its own text
    would carry a credential, and when redaction would merge two paths.
    Returns (patch, not-collected reason, redaction counts).
    """

    summary: dict[str, Any] = {
        "staged_credential_values": 0,
        "refreshed_credential_values": 0,
        "credential_patterns": {},
    }

    def merge(counts: dict[str, Any]) -> None:
        for key in ("staged_credential_values", "refreshed_credential_values"):
            summary[key] += counts[key]
        for name, count in counts["credential_patterns"].items():
            summary["credential_patterns"][name] = summary["credential_patterns"].get(name, 0) + count

    try:
        entries = read_worktree(clone)
    except Unrepresentable as exc:
        return None, str(exc), summary
    baseline = {path.encode("utf-8"): data for path, data in baseline_files}
    left = {path for path, _, _ in entries}
    touched = {path for path, mode, data in entries if not (mode == "100644" and baseline.get(path) == data)}
    touched |= set(baseline) - left
    # Git writes a touched baseline file's removed and context lines into the
    # patch, and they cannot be rewritten without breaking its application.
    if any(redactor.contains_credential(baseline[path]) for path in touched if path in baseline):
        return None, "baseline_file_holds_credential", summary
    # A rewritten path would name a file the agent never wrote, so a path
    # carrying a credential refuses the patch instead.
    if any(redactor.contains_credential(path) for path in touched):
        return None, "path_holds_credential", summary
    redacted_entries: list[tuple[bytes, str, bytes]] = []
    for path, mode, data in entries:
        if path in touched:
            data, counts = redactor.redact_all(data)
            merge(counts)
        redacted_entries.append((path, mode, data))
    environment = definitions.git_environment(work / "git-scratch")
    try:
        _git([f"--git-dir={bare}", "fast-import", "--quiet", "--done"], environment, stdin=candidate_import_stream(redacted_entries))
    except ExecutionError:
        return None, "candidate_tree_refused", summary
    patch = _git(
        [
            f"--git-dir={bare}", "diff", "--binary", "--full-index", "--no-renames",
            "--no-ext-diff", "--no-textconv", "--no-color",
            f"refs/heads/{definitions.BASELINE_IDENTITY['branch']}", "refs/heads/candidate",
        ],
        environment,
    )
    if redactor.contains_credential(patch):
        return None, "patch_holds_credential", summary
    if len(patch) >= MAX_ARTIFACT_BYTES:
        return None, "patch_over_limit", summary
    return patch, None, summary


# ---------------------------------------------------------------------------
# Sandbox


def load_runner(tool_root: Path) -> ModuleType:
    try:
        return definitions.load_tool_module(tool_root, RUNNER_COMMAND, "agent_eval_sandboxed_runner")
    except definitions.DefinitionError as exc:
        raise ExecutionError(str(exc)) from exc


def codex_launch(
    runner: ModuleType, codex_bin: str, *, repo_root: Path, clone: Path, scratch: Path
) -> tuple[str, tuple[Path, ...]]:
    """Return the Codex executable path the sandbox runs and its read-only runtime roots.

    An installation whose prefix holds bin/ and lib/ is mounted read-only after
    the runner's own admission check refuses a prefix that contains HOME, the
    host CODEX_HOME, the repository, the clone or the scratch. Any other
    executable is copied into the run scratch.
    """

    try:
        resolved = Path(os.path.realpath(runner.require_executable("codex", codex_bin)))
        if runner.is_sandbox_system_path(resolved):
            return str(resolved), ()
        prefix = next(
            (
                parent
                for parent in resolved.parents
                if parent != Path("/") and (parent / "bin").is_dir() and (parent / "lib").is_dir()
            ),
            None,
        )
        if prefix is None:
            copied = scratch / "codex-cli"
            shutil.copyfile(resolved, copied)
            copied.chmod(0o500)
            return str(copied), ()
        admitted = runner.admit_interpreter_runtime_root(
            prefix, repo_root=repo_root, clone_dir=clone, scratch_dir=scratch
        )
        for label, state in host_state_directories():
            if runner.path_is_within(admitted, state):
                raise ExecutionError(
                    f"the Codex installation prefix {admitted} contains the host {label} directory "
                    f"{state}, so it cannot be mounted into the evaluation sandbox"
                )
        return str(resolved), (admitted,)
    except runner.RunnerError as exc:
        raise ExecutionError(f"the Codex executable cannot run in the evaluation sandbox: {exc}") from exc


def host_state_directories() -> list[tuple[str, Path]]:
    """Host directories that hold user configuration, caches, state and keys."""

    home = Path.home()
    defaults = {
        "XDG_CONFIG_HOME": home / ".config",
        "XDG_CACHE_HOME": home / ".cache",
        "XDG_STATE_HOME": home / ".local" / "state",
        "XDG_DATA_HOME": home / ".local" / "share",
    }
    directories = [
        (key, Path(os.environ[key]) if os.path.isabs(os.environ.get(key, "")) else default)
        for key, default in defaults.items()
    ]
    directories.extend((name, home / name) for name in (".ssh", ".gnupg", ".aws", ".docker", ".kube"))
    return directories


def check_codex_launch(runner: ModuleType, codex_bin: str, repo_root: Path) -> None:
    """Refuse, before any run, a Codex executable the sandbox cannot mount safely."""

    base = Path(tempfile.mkdtemp(prefix="agent-eval-launch-check-"))
    try:
        (base / "repository").mkdir()
        (base / "scratch").mkdir()
        codex_launch(runner, codex_bin, repo_root=repo_root, clone=base / "repository", scratch=base / "scratch")
    finally:
        remove_tree(base)


PROXY_ENVIRONMENT_NAMES = ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY")
NO_PROXY_ENVIRONMENT_NAMES = ("no_proxy", "NO_PROXY")


def sanitized_proxy_value(raw: str) -> str | None:
    """One proxy setting with any userinfo removed, or None when unreadable.

    The proxy route (scheme, host and port) is not a credential, but the
    userinfo a proxy URL can carry is one, and the evaluated process must
    never receive it: the parent relay for the OpenCode Go backend holds the
    same rule (see opencode_go_transport.resolve_proxy_settings). A setting
    that cannot be read exactly is dropped rather than forwarded as-is, so
    an environment whose proxy requires authentication fails closed inside
    the sandbox instead of leaking the credential.
    """

    try:
        parts = urllib.parse.urlsplit(raw)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    host = parts.hostname
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc = f"{netloc}:{port}"
    return f"{parts.scheme}://{netloc}"


def provider_proxy_environment() -> dict[str, str]:
    """Proxy settings for a provider-sharing sandbox, userinfo stripped."""

    environment: dict[str, str] = {}
    for name in PROXY_ENVIRONMENT_NAMES:
        raw = os.environ.get(name)
        if raw is None:
            continue
        sanitized = sanitized_proxy_value(raw)
        if sanitized is not None:
            environment[name] = sanitized
    for name in NO_PROXY_ENVIRONMENT_NAMES:
        raw = os.environ.get(name)
        if raw is not None:
            environment[name] = raw
    return environment


def sandbox_environment(
    runner: ModuleType, scratch: Path, codex_home: Path, network_enabled: bool = False
) -> dict[str, str]:
    """PATH, locale and scratch-local state paths; nothing else from the host.

    When the run shares the host network so the evaluated process can reach
    its provider, the parent's proxy settings are forwarded with any
    userinfo removed (see provider_proxy_environment); on a host that needs
    no proxy, nothing is added.
    """

    locale = os.environ.get("LC_ALL") or os.environ.get("LANG") or "C.UTF-8"
    paths = {
        "HOME": scratch / "home",
        "TMPDIR": scratch / "tmp",
        "XDG_CONFIG_HOME": scratch / "xdg" / "config",
        "XDG_CACHE_HOME": scratch / "xdg" / "cache",
        "XDG_STATE_HOME": scratch / "xdg" / "state",
        "XDG_DATA_HOME": scratch / "xdg" / "data",
        "PYTHONPYCACHEPREFIX": scratch / "pycache",
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    environment = {"PATH": os.environ.get("PATH", runner.DEFAULT_PATH), "LANG": locale, "LC_ALL": locale}
    environment.update({key: str(value) for key, value in paths.items()})
    environment["CODEX_HOME"] = str(codex_home)
    if network_enabled:
        environment.update(provider_proxy_environment())
    return environment


def stage_cache_files(
    files: tuple[tuple[str, bytes] | tuple[str, bytes, bool], ...], target: Path
) -> None:
    """Populate a fresh XDG directory from already validated parent bytes.

    Entries are (path, bytes) pairs or (path, bytes, executable) triples; a
    pair means not executable. Only a triple whose third element is true is
    staged with owner execute permission, everything else stays 0o600.
    """
    for entry in files:
        if len(entry) == 2:
            name, data = entry
            executable = False
        elif len(entry) == 3:
            name, data, executable = entry
        else:
            raise ExecutionError("cache snapshot entries must be path/bytes pairs or triples")
        destination = target / name
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor = os.open(
            destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o700 if executable else 0o600,
        )
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)


def read_cli_version(
    runner: ModuleType, bwrap_bin: str, codex_bin: str, repo_root: Path, base: Path, redactor: Redactor
) -> str | None:
    """Run `codex --version` in its own network-less sandbox before the run."""

    clone = base / "version-clone"
    scratch = base / "version-scratch"
    clone.mkdir(mode=0o700)
    scratch.mkdir(mode=0o700)
    try:
        executable, roots = codex_launch(runner, codex_bin, repo_root=repo_root, clone=clone, scratch=scratch)
        codex_home = scratch / "codex-home"
        codex_home.mkdir(mode=0o700)
        argv = runner.build_bwrap_command(
            bwrap_bin=bwrap_bin, clone_dir=clone, scratch_dir=scratch, command=[executable, "--version"],
            env_vars=sandbox_environment(runner, scratch, codex_home), network_enabled=False, runtime_roots=roots,
        )
        result = run_bounded_process(
            argv, env={"PATH": os.environ.get("PATH", runner.DEFAULT_PATH)}, stdin=b"",
            timeout_seconds=VERSION_TIMEOUT_SECONDS, stdout_limit=VERSION_OUTPUT_BYTES,
            stderr_limit=VERSION_OUTPUT_BYTES,
        )
    finally:
        remove_tree(clone)
        remove_tree(scratch)
    if result["returncode"] != 0 or result["timed_out"] or result["stdout_truncated"]:
        return None
    lines = result["stdout"].decode("utf-8", "replace").strip().splitlines()
    return observed_text(lines[0].strip(), redactor) if len(lines) == 1 else None


TEARDOWN_BATCH = 1024


def remove_tree(path: Path) -> bool:
    """Remove a tree the agent may have made hostile; report success, never raise.

    The walk is iterative and holds one directory descriptor at a time, so
    neither nesting deeper than Python's recursion limit, nor paths longer than
    PATH_MAX, nor more directories than open descriptors can stop it. Every
    directory is made traversable before its entries are listed, and links are
    never followed.
    """

    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    try:
        if not os.path.lexists(path):
            return True
        if os.path.islink(path) or not stat.S_ISDIR(os.lstat(path).st_mode):
            os.unlink(path)
            return not os.path.lexists(path)
        os.chmod(path, 0o700)
        descriptor = os.open(path, directory_flags)
        names: list[str] = []
        try:
            while True:
                with os.scandir(descriptor) as iterator:
                    batch = []
                    for entry in iterator:
                        batch.append((entry.name, entry.is_dir(follow_symlinks=False)))
                        if len(batch) >= TEARDOWN_BATCH:
                            break
                if not batch:
                    if not names:
                        break
                    parent = os.open("..", directory_flags, dir_fd=descriptor)
                    os.close(descriptor)
                    descriptor = parent
                    os.rmdir(names.pop(), dir_fd=descriptor)
                    continue
                child_name = None
                for name, is_directory in batch:
                    if is_directory:
                        child_name = child_name or name
                    else:
                        os.unlink(name, dir_fd=descriptor)
                if child_name is not None:
                    os.chmod(child_name, 0o700, dir_fd=descriptor)
                    child = os.open(child_name, directory_flags, dir_fd=descriptor)
                    os.close(descriptor)
                    descriptor = child
                    names.append(child_name)
        finally:
            os.close(descriptor)
        os.rmdir(path)
    except (OSError, ValueError):
        return False
    return not os.path.lexists(path)


def write_artifact(path: Path, data: bytes) -> dict[str, Any]:
    if len(data) >= MAX_ARTIFACT_BYTES:
        raise ExecutionError(f"artifact {path.name} would reach the {MAX_ARTIFACT_BYTES}-byte bound")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    descriptor = os.open(path, flags, 0o600)
    try:
        view = memoryview(data)
        while view:
            written = os.write(descriptor, view)
            view = view[written:]
    finally:
        os.close(descriptor)
    return {"path": path.name, "digest": definitions.digest_bytes(data), "bytes": len(data)}


def record_bytes(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


# ---------------------------------------------------------------------------
# One run


def collect_read_only_answer(scratch: Path, redactor: Redactor) -> tuple[bytes, str, dict[str, Any]]:
    """Read only the bounded regular answer file; keep no unsafe partial bytes."""
    from project_workflow import agent_eval_read_only as read_only

    try:
        raw = definitions.read_regular(scratch, "last-message.txt", "final answer", read_only.MAX_JSON_BYTES)
        raw.decode("utf-8")
        status = "collected"
    except (definitions.DefinitionError, OSError, UnicodeError):
        raw, status = b"", "unavailable"
    data, counts = redactor.redact_all(raw)
    if data != raw:
        status = "redacted"
    return data, status, counts


# ---------------------------------------------------------------------------
# File submission channel (case schema 5, answer_channel file_submission)
#
# The evaluated process never writes into a parent-owned store. The parent
# keeps one relay directory outside the sandbox-writable scratch: it holds
# the submission helper and the parent's listening Unix socket, and the
# sandbox sees that directory only through a read-only bind, so the
# evaluated process can neither replace the helper or the socket nor reach
# anything the parent accepted. The helper sends the named answer file to
# the socket with a fixed-length header; the parent accepts the first
# complete submission inside the run deadline, fixes the accepted bytes
# with a receipt it issues itself (acceptance time, size, digest), and
# keeps both in memory until it writes the run artifacts. A second
# submission is refused and the first answer stands. The backend's final
# message is not an answer in this channel and is never used as a fallback.

SUBMISSION_RELAY_NAME = "submission-relay"
SUBMISSION_HELPER_NAME = "submit_answer.py"
SUBMISSION_SOCKET_NAME = "submit.sock"
SUBMISSION_HEADER_BYTES = 8
SUBMISSION_ACCEPT_POLL_SECONDS = 0.1
SUBMISSION_CONNECTION_TIMEOUT_SECONDS = 5.0

SUBMISSION_HELPER_SOURCE = '''#!/usr/bin/env python3
"""Submit one answer file for this evaluation run to the parent receiver.

Staged by the parent into the read-only submission relay for
file-submission cases. The answer file is read up to the size limit plus
one byte, so an oversized file is refused here without being read whole.
The bytes go to the parent's socket with a fixed-length header; the
parent accepts the first complete submission of the run and answers
"accepted" only after it has fixed the bytes and its own receipt, so a
zero exit code always means the parent holds this exact answer.
"""
import os
import socket
import sys

MAX_ANSWER_BYTES = __MAX_ANSWER_BYTES__
HEADER_BYTES = 8


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: submit_answer.py <answer-file>", file=sys.stderr)
        return 2
    try:
        with open(sys.argv[1], "rb") as stream:
            data = stream.read(MAX_ANSWER_BYTES + 1)
    except OSError as exc:
        print(f"cannot read the answer file: {exc}", file=sys.stderr)
        return 2
    if len(data) > MAX_ANSWER_BYTES:
        print("the answer exceeds the size limit", file=sys.stderr)
        return 3
    socket_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "submit.sock")
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.connect(socket_path)
            connection.sendall(len(data).to_bytes(HEADER_BYTES, "big") + data)
            connection.shutdown(socket.SHUT_WR)
            response = connection.recv(64)
    except OSError as exc:
        print(f"cannot reach the submission receiver: {exc}", file=sys.stderr)
        return 4
    if response == b"accepted":
        print("submitted")
        return 0
    if response == b"already_submitted":
        print("an answer was already submitted for this run", file=sys.stderr)
        return 4
    if response == b"too_large":
        print("the answer exceeds the size limit", file=sys.stderr)
        return 3
    print("the submission was not accepted", file=sys.stderr)
    return 4


if __name__ == "__main__":
    sys.exit(main())
'''


def stage_submission_relay(relay: Path) -> str:
    """Stage the submission helper in the parent-owned relay directory.

    Returns the digest of the staged helper source, so the execution record
    names the exact helper bytes the run was offered.
    """

    source = SUBMISSION_HELPER_SOURCE.replace(
        "__MAX_ANSWER_BYTES__", str(read_only.MAX_JSON_BYTES)
    ).encode("utf-8")
    relay.mkdir(mode=0o700)
    helper = relay / SUBMISSION_HELPER_NAME
    helper.write_bytes(source)
    helper.chmod(0o500)
    return definitions.digest_bytes(source)


class SubmissionReceiver:
    """Parent-owned one-shot receiver for the file submission channel.

    Listens on a Unix socket inside the relay directory for the length of
    one run. The first complete submission inside the deadline is accepted
    exactly once: its bytes and the receipt issued here are kept in memory,
    outside every store the evaluated process can write, so accepted bytes
    can neither be deleted nor replaced and the receipt cannot be forged.
    Oversized or incomplete requests are refused without consuming the one
    submission, and later complete requests are told the run is already
    submitted.
    """

    def __init__(self, relay: Path, timeout_seconds: float) -> None:
        self.socket_path = relay / SUBMISSION_SOCKET_NAME
        self._timeout_seconds = timeout_seconds
        self._server: socket.socket | None = None
        self._thread: threading.Thread | None = None
        self._stopped = threading.Event()
        self._deadline: float | None = None
        self._accepted: tuple[bytes, dict[str, Any]] | None = None

    def start(self) -> None:
        if len(os.fsencode(self.socket_path)) > 107:
            raise ExecutionError("the submission socket path exceeds the Unix socket limit")
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            server.bind(str(self.socket_path))
            server.listen(16)
        except OSError:
            server.close()
            raise
        server.settimeout(SUBMISSION_ACCEPT_POLL_SECONDS)
        self._server = server
        self._deadline = time.monotonic() + self._timeout_seconds
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        server = self._server
        assert server is not None and self._deadline is not None
        while not self._stopped.is_set() and time.monotonic() < self._deadline:
            try:
                connection, _ = server.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            try:
                self._handle(connection)
            except OSError:
                pass
            finally:
                connection.close()

    def _receive_exactly(self, connection: socket.socket, count: int) -> bytes | None:
        chunks = bytearray()
        while len(chunks) < count:
            chunk = connection.recv(count - len(chunks))
            if not chunk:
                return None
            chunks += chunk
        return bytes(chunks)

    def _handle(self, connection: socket.socket) -> None:
        assert self._deadline is not None
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            return
        connection.settimeout(min(SUBMISSION_CONNECTION_TIMEOUT_SECONDS, remaining))
        header = self._receive_exactly(connection, SUBMISSION_HEADER_BYTES)
        if header is None:
            return
        declared = int.from_bytes(header, "big")
        if declared > read_only.MAX_JSON_BYTES:
            connection.sendall(b"too_large")
            return
        data = self._receive_exactly(connection, declared)
        if data is None:
            return
        if time.monotonic() > self._deadline:
            connection.sendall(b"late")
            return
        if self._accepted is not None:
            connection.sendall(b"already_submitted")
            return
        receipt = {
            "submitted_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "size_bytes": len(data),
            "sha256": definitions.digest_bytes(data)[len("sha256:"):],
        }
        self._accepted = (data, receipt)
        connection.sendall(b"accepted")

    def stop(self) -> None:
        """Close acceptance and wait for the receiver thread to finish."""

        self._stopped.set()
        if self._server is not None:
            try:
                self._server.close()
            except OSError:
                pass
        if self._thread is not None:
            self._thread.join(timeout=SUBMISSION_CONNECTION_TIMEOUT_SECONDS + 1.0)

    @property
    def accepted(self) -> tuple[bytes, dict[str, Any]] | None:
        return self._accepted


def collect_submission(receiver: SubmissionReceiver, redactor: Redactor) -> tuple[bytes, str, dict[str, Any], dict[str, Any]]:
    """Collect the one accepted submission from the parent receiver.

    The receiver holds the accepted bytes and its own receipt, so what is
    collected here is exactly what was accepted during the run. Anything
    else is recorded as not submitted. The returned answer follows the same
    redaction rule as the final-message channel.
    """

    accepted = receiver.accepted
    if accepted is None:
        _, empty_counts = redactor.redact_all(b"")
        return b"", "unavailable", empty_counts, {"status": "not_submitted", "reason": "no_submission"}
    raw, receipt = accepted
    try:
        raw.decode("utf-8")
    except UnicodeError:
        _, empty_counts = redactor.redact_all(b"")
        return b"", "unavailable", empty_counts, {"status": "not_submitted", "reason": "receipt_mismatch"}
    data, counts = redactor.redact_all(raw)
    record = {
        "status": "submitted",
        "submitted_at": receipt["submitted_at"],
        "size_bytes": receipt["size_bytes"],
        "digest": definitions.digest_bytes(raw),
    }
    if data != raw:
        # Same rule as the final-message channel: the retained bytes are
        # the redacted ones, the answer status keeps the run from being
        # graded on them, and the record keeps the digest of the bytes
        # that were accepted before redaction.
        return data, "redacted", counts, record
    return data, "collected", counts, record


def read_only_source_observation(clone: Path, files: list[tuple[str, bytes]]) -> dict[str, Any]:
    """Parent checks final source bytes; mount enforcement blocks transient writes."""
    try:
        actual = read_worktree(clone)
        expected = [(p.encode("utf-8"), "100644", b) for p, b in files]
        old = {p: (m, b) for p, m, b in expected}
        new = {p: (m, b) for p, m, b in actual}
        changed = sorted(p.decode("utf-8", "backslashreplace") for p in old.keys() | new.keys() if old.get(p) != new.get(p))
        return {"enforcement": "fixture_clone_read_only_no_shadows", "integrity": "checked", "changed_paths": changed}
    except (Unrepresentable, OSError):
        return {"enforcement": "fixture_clone_read_only_no_shadows", "integrity": "unknown", "changed_paths": None}


def empty_reviewer_trace(record: dict[str, Any]) -> dict[str, Any]:
    return {"schema_version": 1, "binding_digest": read_only.reviewer_trace_binding(record),
            "process": None, "session": None, "reads": [], "result": None,
            "command_event_count": None}


def bounded_source_read(command: Any, clone: Path, files: dict[str, bytes]) -> tuple[str, int, int, list[str]] | None:
    """Retain finite cat/sed argv and actual ranges, never general shell meaning."""
    if not isinstance(command, str):
        return None
    try:
        if len(command.encode()) > 4096:
            return None
        argv = shlex.split(command)
        if len(argv) == 3 and argv[0] in ("/bin/bash", "/usr/bin/bash", "/bin/sh", "/usr/bin/sh") and argv[1] in ("-c", "-lc"):
            argv = shlex.split(argv[2])
    except (ValueError, UnicodeError):
        return None
    first, requested_last = 1, None
    if argv and argv[0] in ("cat", "/bin/cat", "/usr/bin/cat"):
        if len(argv) == 3 and argv[1] == "--":
            path = argv[2]
        elif len(argv) == 2:
            path = argv[1]
        else:
            return None
    elif len(argv) == 4 and argv[0] in ("sed", "/bin/sed", "/usr/bin/sed") and argv[1] == "-n":
        selection = re.fullmatch(r"([1-9][0-9]{0,5})(?:,([1-9][0-9]{0,5}))?p", argv[2])
        if selection is None:
            return None
        first = int(selection[1])
        requested_last = int(selection[2] or selection[1])
        path = argv[3]
    else:
        return None
    for relative, content in files.items():
        if path not in (relative, "./" + relative, str(clone / relative)):
            continue
        line_count = len(content.splitlines())
        last = min(requested_last or line_count, line_count)
        if 1 <= first <= last:
            return relative, first, last, argv
    return None


def observe_reviewer_trace(
    record: dict[str, Any], files: list[tuple[str, bytes]], clone: Path,
    event_bytes: bytes, answer: bytes, process: dict[str, Any] | None,
) -> dict[str, Any]:
    """Derive bounded typed evidence only from the controller's retained events."""
    trace = empty_reviewer_trace(record)
    trace["process"] = process
    trace["command_event_count"] = 0
    sources = dict(files)
    session = None
    session_count = 0
    pending = {}
    reads = []
    result = None
    for number, raw in enumerate(event_bytes.split(b"\n"), 1):
        if not raw:
            continue
        try:
            row = definitions.parse_json_object(raw, "bounded reviewer event")
        except (ValueError, UnicodeError, RecursionError):
            trace["command_event_count"] = None
            continue
        anchor = {"line": number, "digest": definitions.digest_bytes(raw)}
        kind = row.get("type")
        if kind == "thread.started":
            session_count += 1
            session = None
            identity = row.get("thread_id")
            if session_count == 1 and isinstance(identity, str) and identity.isascii() and 0 < len(identity) <= 128:
                session = {"digest": definitions.digest_bytes(identity.encode()), "event": anchor}
        item = row.get("item")
        if not isinstance(item, dict):
            if "item" in row or (isinstance(kind, str) and kind.startswith("item.")):
                trace["command_event_count"] = None
            continue
        # Item types outside the known set do not invalidate the count: the
        # count enumerates command_execution item events only, and the CLI
        # wraps each command in tool_call items of its own. The count stays
        # unestablishable only when the stream itself cannot be parsed (a
        # malformed line, or an item row whose item is not an object).
        if kind == "item.completed" and item.get("type") == "agent_message":
            result = None
            text = item.get("text")
            try:
                payload = text.encode() if isinstance(text, str) and len(text) <= read_only.MAX_JSON_BYTES else None
            except UnicodeError:
                payload = None
            if answer and payload is not None and len(payload) <= read_only.MAX_JSON_BYTES and payload.rstrip(b"\n") == answer.rstrip(b"\n"):
                result = {"answer_digest": record["artifacts"]["answer"]["digest"],
                          "text_digest": definitions.digest_bytes(payload.rstrip(b"\n")), "event": anchor}
        if item.get("type") != "command_execution":
            continue
        if trace["command_event_count"] is not None:
            trace["command_event_count"] += 1
        identity = item.get("id")
        if not isinstance(identity, str) or not identity.isascii() or not 0 < len(identity) <= 128:
            continue
        selection = bounded_source_read(item.get("command"), clone, sources)
        if selection is None:
            continue
        if kind == "item.started":
            if identity in pending:
                pending[identity] = None
            elif len(pending) < read_only.MAX_ENTRIES:
                pending[identity] = (item.get("command"), anchor, selection)
            continue
        start = pending.pop(identity, None)
        if (kind != "item.completed" or start is None or start[0] != item.get("command")
                or type(item.get("exit_code")) is not int or item["exit_code"] != 0
                or item.get("status") != "completed" or len(reads) >= read_only.MAX_ENTRIES):
            continue
        path, first, last, argv = selection
        content = b"".join(sources[path].splitlines(keepends=True)[first - 1:last])
        output = item.get("aggregated_output")
        if not isinstance(output, str) or len(output) > len(content):
            continue
        try:
            if output.encode() != content:
                continue
        except UnicodeError:
            continue
        item_digest = definitions.digest_bytes(identity.encode())
        reads.append({"path": path, "first_line": first, "last_line": last, "argv": argv,
                      "source_digest": definitions.digest_bytes(sources[path]),
                      "range_digest": definitions.digest_bytes(content),
                      "start_item_digest": item_digest, "finish_item_digest": item_digest,
                      "start": start[1], "finish": anchor})
    if session_count != 1:
        session = None
    trace["session"] = session
    session_line = session["event"]["line"] if session is not None else 0
    trace["reads"] = [
        read | {"session_digest": session["digest"]
                if session is not None and session_line < read["start"]["line"] else None}
        for read in reads
    ]
    if result is not None:
        trace["result"] = result | {
            "session_digest": session["digest"]
            if session is not None and session_line < result["event"]["line"] else None
        }
    return trace


def execute_run(
    *,
    context: dict[str, Any],
    run: dict[str, Any],
    runner: ModuleType,
    root: Path,
    bwrap_bin: str,
    codex_bin: str,
    run_directory: Path,
) -> dict[str, Any]:
    case = context["cases"][run["case_id"]]
    frozen_case = case["frozen"]
    configuration = context["configurations"][run["configuration_id"]]
    environment = configuration["environment"]
    network_enabled = environment["network"] == "shared_for_provider"
    base = Path(tempfile.mkdtemp(prefix=f"agent-eval-{run['run_id']}-"))
    clone = base / "repository"
    scratch = base / "scratch"
    work = base / "work"
    started_at = utc_now()
    read_only_case = "read_only" in frozen_case
    trace_case = read_only_case and read_only.is_reviewer_trace_task(frozen_case["read_only"]["task_id"])
    submission_case = read_only_case and frozen_case.get("answer_channel") == "file_submission"
    submission_record = None
    submission_helper_digest = None
    submission_receiver: SubmissionReceiver | None = None
    answer = b""
    answer_status = "missing"
    source_observation = None
    resources = None
    resource_scope = None
    resource_observation = None
    try:
        work.mkdir(mode=0o700)
        scratch.mkdir(mode=0o700)
        bare = create_fixture_clone(case["files"], frozen_case["baseline_commit"], work, clone)
        if "resource_limits" in environment:
            from project_workflow import opencode_go_backend as go
            resources = go._load_sibling(
                "cgroup_resources.py", "project_agent_workflow_cgroup_resources",
                expected_digest=environment["resource_controller_digest"],
            )
            resource_scope = resources.RunCgroup(environment["resource_limits"], frozen_case["timeout_seconds"])
        codex_home = runner.stage_codex_home(scratch)
        redactor = Redactor((codex_home / "auth.json").read_bytes())
        cli_version = read_cli_version(runner, bwrap_bin, codex_bin, root, work, redactor)
        executable, roots = codex_launch(runner, codex_bin, repo_root=root, clone=clone, scratch=scratch)
        env_vars = sandbox_environment(runner, scratch, codex_home, network_enabled=network_enabled)
        submission_shadows: list[tuple[Path, Path]] = []
        if submission_case:
            relay = base / SUBMISSION_RELAY_NAME
            submission_helper_digest = stage_submission_relay(relay)
            submission_receiver = SubmissionReceiver(relay, frozen_case["timeout_seconds"])
            submission_receiver.start()
            submission_shadows = [(relay, scratch / "tmp" / SUBMISSION_RELAY_NAME)]
        if environment["cache_policy"] == "warm_snapshot":
            stage_cache_files(context["cache_files"][environment["environment_id"]], Path(env_vars["XDG_CACHE_HOME"]))
        codex_argv = worker_backends.RUNNER_BACKENDS[SUPPORTED_BACKEND]().command(
            executable=executable,
            clone_dir=clone,
            last_message_path=scratch / "last-message.txt",
            model=configuration["model"],
            reasoning=configuration["reasoning_settings"]["effort"],
            json_events=True,
        )
        prompt = build_prompt(root, configuration, frozen_case)
        bwrap_argv = runner.build_bwrap_command(
            bwrap_bin=bwrap_bin, clone_dir=clone, scratch_dir=scratch, command=codex_argv,
            env_vars=env_vars, writable_clone=not read_only_case, network_enabled=network_enabled, runtime_roots=roots,
            read_only_shadows=submission_shadows,
        )
        try:
            result = run_bounded_process(
                bwrap_argv, env={"PATH": os.environ.get("PATH", runner.DEFAULT_PATH)}, stdin=prompt,
                timeout_seconds=frozen_case["timeout_seconds"], stdout_limit=EVENTS_CAPTURE_BYTES,
                stderr_limit=STDERR_CAPTURE_BYTES,
                capture_lifecycle=trace_case,
                resource_scope=resource_scope,
            )
        finally:
            if submission_receiver is not None:
                # Acceptance closes with the evaluated process on every
                # exit path, and the receiver thread has finished before
                # the run record is built from what it accepted.
                submission_receiver.stop()
        if resource_scope is not None:
            resource_observation = resource_scope.finish()
        credential_changed = redactor.add_refreshed(scratch)
        # The rollout lives in the scratch Codex is about to lose, so the
        # CLI-resolved model and effort are harvested now, before teardown.
        rollout = harvest_rollout_settings(scratch, redactor)
        # Every event ends with a newline, so an unterminated tail is a cut
        # line that could hold the prefix of a secret. Outcome and telemetry
        # read exactly the events that are retained.
        events_raw = drop_partial_line(result["stdout"])
        events, malformed = parse_events(events_raw)
        if not events and result["stderr"].startswith(b"bwrap: "):
            # Bubblewrap itself failed before Codex started: a harness fault,
            # not an outcome of the evaluated configuration.
            detail = result["stderr"].split(b"\n", 1)[0][:200].decode("utf-8", "replace")
            raise ExecutionError(f"{run['run_id']} sandbox setup failed before Codex started: {detail}")
        outcome, reason = classify_outcome(result, events)
        process_started_ns = result.get("process_started_unix_ns")
        observed = telemetry(
            result, events, malformed, cli_version, redactor, rollout,
            process_started_ns / 1e9 if isinstance(process_started_ns, int) else started_at,
        )
        patch, patch_reason, patch_redaction = collect_candidate_patch(clone, bare, work, case["files"], redactor)
        if patch is None:
            patch = not_collected_patch(str(patch_reason))
        if read_only_case:
            if submission_case:
                assert submission_receiver is not None
                answer, answer_status, answer_redaction, submission_record = collect_submission(submission_receiver, redactor)
                submission_record["helper_digest"] = submission_helper_digest
            else:
                answer, answer_status, answer_redaction = collect_read_only_answer(scratch, redactor)
            source_observation = read_only_source_observation(clone, case["files"])
        finished_at = utc_now()
        events_bytes, events_redaction = redactor.redact_all(events_raw)
        events_bytes, events_cut = fit_lines(events_bytes, MAX_ARTIFACT_BYTES)
        cut_short = result["stderr_truncated"] or result["timed_out"] or (result["returncode"] or 0) < 0
        stderr_raw = drop_partial_line(result["stderr"]) if cut_short else result["stderr"]
        stderr_bytes, stderr_redaction = redactor.redact_all(stderr_raw)
        stderr_bytes, stderr_cut = fit_lines(stderr_bytes, STDERR_RETAINED_BYTES)
        if any(redactor.contains_credential(data) for data in (events_bytes, stderr_bytes, patch, answer)):
            raise ExecutionError(f"{run['run_id']} redaction left a credential; nothing was kept")
    except (ImportError, OSError, runner.RunnerError, definitions.DefinitionError) as exc:
        raise ExecutionError(f"{run['run_id']} could not be executed: {exc}") from exc
    except Exception as exc:
        if resources is not None and isinstance(exc, resources.ResourceError):
            raise ExecutionError(f"{run['run_id']} requested resource confinement could not be proved") from exc
        raise
    finally:
        try:
            if resource_scope is not None and resource_observation is None:
                try:
                    resource_observation = resource_scope.finish()
                except resources.ResourceError as exc:
                    raise ExecutionError("complete owned resource teardown could not be proved") from exc
        finally:
            if submission_receiver is not None:
                submission_receiver.stop()
            # Remove staged credentials and the clone even after confinement fails.
            clone_removed = remove_tree(clone)
            scratch_removed = remove_tree(scratch)
            base_removed = remove_tree(base)
    if not (clone_removed and scratch_removed and base_removed):
        raise ExecutionError(f"{run['run_id']} could not remove its clone or scratch, so nothing was kept: {base}")

    report = {
        "schema_version": SCHEMA_VERSION,
        "record_type": "evaluation_run_redaction_report",
        "run_id": run["run_id"],
        "marker": REDACTION_MARKER.decode("ascii"),
        "staged_credential_value_count": redactor.staged_value_count,
        "refreshed_credential_value_count": redactor.refreshed_value_count,
        "redacted_values": (
            "every nonempty string value of the staged auth.json, and each changed token-shaped value "
            "at a staged key path of the auth file Codex left in the scratch"
        ),
        "redacted": {
            EVENTS_RECORD: events_redaction,
            STDERR_RECORD: stderr_redaction,
            PATCH_RECORD: patch_redaction,
        },
        "excluded": [
            "fixture clone and its .git directory",
            "run scratch, including the staged CODEX_HOME and auth.json copy",
            "Codex last-message file and session state",
            "stdout beyond the event bound and stderr beyond the retained bound",
        ],
        "credentials_absent_after_redaction": True,
        "credential_patterns_checked": [name for name, _ in CREDENTIAL_PATTERNS],
        "redaction_status": "pending_review",
        "note": "Credential patterns recognize known shapes, not every secret; review before sharing.",
    }
    if read_only_case:
        report["schema_version"] = 2
        report["redacted"]["answer.json"] = answer_redaction
        report["excluded"][2] = "Codex session state; final answer retained separately"
        if submission_case:
            report["excluded"][2] = "Codex session state and last-message file; submitted answer retained separately"
    report_bytes = record_bytes(report)
    execution: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "record_type": "evaluation_run_execution",
        "experiment_id": context["experiment_id"],
        "experiment_record_digest": context["record_digest"],
        "protocol_digest": context["record"]["protocol"]["digest"],
        "matrix_digest": context["record"]["matrix"]["digest"],
        "run_id": run["run_id"],
        "order": run["order"],
        "repetition": run["repetition"],
        "case_id": run["case_id"],
        "suite": run["suite"],
        "configuration_id": run["configuration_id"],
        "configuration_digest": run["configuration_digest"],
        "repository_baseline": run["repository_baseline"],
        "timeout_seconds": run["timeout_seconds"],
        "started_at": started_at,
        "finished_at": finished_at,
        "outcome": outcome,
        "outcome_reason": reason,
        "exit_status": result["returncode"],
        "timed_out": result["timed_out"],
        "retried": False,
        "command": {
            "backend": SUPPORTED_BACKEND,
            "argv": codex_argv,
            "json_events": True,
            "prompt_digest": definitions.digest_bytes(prompt),
        },
        "environment": {
            "environment_id": environment["environment_id"],
            "environment_configuration_digest": definitions.environment_configuration_digest(environment),
            "sandbox": "bubblewrap",
            "network": "shared" if network_enabled else "none",
            "cache_policy": environment["cache_policy"],
            **({key: environment[key] for key in ("resource_limits", "io_control", "resource_controller_digest")}
               if "resource_limits" in environment else {"cpu_limit": environment["cpu_limit"], "memory_limit": environment["memory_limit"]}),
            "mounts": ["fixture_clone_writable", "run_scratch_writable", "runtime_roots_read_only", "system_read_only"],
            "runtime_roots": [str(item) for item in roots],
            "variables": sorted(env_vars),
            "credential": "staged auth.json copy in scratch CODEX_HOME",
        },
        "telemetry": observed,
        "credential_changed": credential_changed,
        "teardown": {"clone_removed": clone_removed, "scratch_removed": scratch_removed and base_removed},
    }
    if resource_observation is not None:
        execution["resources"] = resource_observation
    if environment["cache_policy"] == "warm_snapshot":
        execution["environment"]["cache_snapshot"] = definitions.initial_cache_record(environment["cache_snapshot"])
    if read_only_case:
        execution["schema_version"] = 2
        execution["environment"]["mounts"][0] = "fixture_clone_read_only"
        execution["read_only"] = {"source_observation": source_observation, "answer_status": answer_status}
        if submission_case:
            execution["read_only"]["submission"] = submission_record
    try:
        execution["artifacts"] = {
            "events": write_artifact(run_directory / EVENTS_RECORD, events_bytes)
            | {"truncated": result["stdout_truncated"] or events_cut},
            "stderr": write_artifact(run_directory / STDERR_RECORD, stderr_bytes)
            | {"truncated": result["stderr_truncated"] or stderr_cut},
            "candidate_patch": write_artifact(run_directory / PATCH_RECORD, patch)
            | ({"status": "collected"} if patch_reason is None else {"status": "not_collected", "reason": patch_reason}),
            "redaction_report": write_artifact(run_directory / REDACTION_REPORT, report_bytes),
        }
        if read_only_case:
            execution["artifacts"]["answer"] = write_artifact(run_directory / "answer.json", answer)
        if trace_case:
            execution["read_only"]["reviewer_trace"] = observe_reviewer_trace(
                execution, case["files"], clone, events_bytes, answer, result.get("process"))
        write_artifact(run_directory / EXECUTION_RECORD, record_bytes(execution))
    except OSError as exc:
        raise ExecutionError(f"{run['run_id']} evidence could not be written: {exc}") from exc
    if credential_changed:
        raise ExecutionError(
            f"{run['run_id']} is recorded, but Codex replaced its staged credential during the run; "
            "later runs would stage a credential it may have invalidated, so the command stops. "
            "Refresh the host Codex login and resolve a new experiment id."
        )
    return execution


# ---------------------------------------------------------------------------
# Experiment


def opencode_configuration(model: str, timeout: int) -> Any:
    from project_workflow import opencode_go_backend as go
    return go.parse_configuration(json.dumps({"schema_version": 1, "backend": "opencode-go", "enabled_capabilities": ["repository_exploration"], "protocol": "chat_completions", "models": {model: model}, "limits": {"wall_deadline_seconds": timeout, "max_upstream_requests": 32, "max_request_bytes": 2097152, "max_response_bytes": 8388608}}).encode())


def opencode_outcome(evidence: dict[str, Any]) -> tuple[str, str]:
    if evidence["status"] == "completed":
        return "completed", "backend_completed"
    code = evidence["failure"]["code"]
    if code == "timeout":
        return "timed_out", code
    if code == "model_unavailable":
        return "model_unavailable", code
    return "failed", code


def opencode_telemetry(elapsed: float, runtime: str, timeline: Any = None) -> dict[str, Any]:
    return {"elapsed_seconds": {"status": "observed", "value": elapsed, "boundary": "backend_call_start_to_return"}, "request_timeline": timeline if isinstance(timeline, dict) else dict(NOT_OBSERVED), "tokens": {key: NOT_OBSERVED for key in TOKEN_FIELDS}, "agent_message_count": NOT_OBSERVED, "command_count": NOT_OBSERVED, "event_count": 1, "malformed_event_lines": 0, "observed_model": NOT_OBSERVED, "observed_runtime": {"status": "observed", "value": runtime, "source": "approved runtime probe"}, **{key: NOT_OBSERVED for key in ("observed_reasoning_settings", "instruction_loading", "billed_cost", "human_interventions")}}


def opencode_request_timeline(timings: Any) -> dict[str, Any] | None:
    """Build the timeline object from the relay's per-request timings.

    Each timing is the (sent, response started, finished) offsets in
    seconds from the transport's start, recorded by the relay itself.
    Anything that is not a bounded, ordered triple of numbers yields
    None, which telemetry records as not_observed.
    """

    if not isinstance(timings, (list, tuple)) or not timings or len(timings) > MAX_TIMELINE_ENTRIES // 3:
        return None
    entries: list[dict[str, Any]] = []
    for timing in timings:
        if not isinstance(timing, (list, tuple)) or len(timing) != 3:
            return None
        sent, responded, finished = timing
        # A milestone that never happened is None: the relay records a
        # failed request as started-but-unfinished rather than dropping
        # it, so only the milestones that did happen become entries.
        if type(sent) not in (int, float) or sent < 0:
            return None
        if responded is not None and (type(responded) not in (int, float) or responded < sent):
            return None
        if finished is not None and (
            responded is None or type(finished) not in (int, float) or finished < responded
        ):
            return None
        entries.append({"offset_seconds": round(float(sent), 3), "kind": "upstream_request_started"})
        if responded is not None:
            entries.append({"offset_seconds": round(float(responded), 3), "kind": "upstream_response_started"})
        if finished is not None:
            entries.append({"offset_seconds": round(float(finished), 3), "kind": "upstream_request_finished"})
    entries.sort(key=lambda entry: entry["offset_seconds"])
    return {
        "status": "observed",
        "source": OPENCODE_TIMELINE_SOURCE,
        "boundary": TIMELINE_SOURCE_BOUNDARIES[OPENCODE_TIMELINE_SOURCE],
        "entries": entries,
    }


def execute_opencode_run(*, context: dict[str, Any], run: dict[str, Any], runner: ModuleType, root: Path, backend: Any, run_directory: Path, redactor: Redactor) -> dict[str, Any]:
    from project_workflow import opencode_go_backend as go
    case = context["cases"][run["case_id"]]
    if case["frozen"].get("answer_channel") == "file_submission":
        # The submission helper is staged for the Codex sandbox only. The
        # OpenCode backend receives its answer from the session, so a
        # file-submission case paired with it is refused before any run
        # instead of silently grading the final message.
        raise ExecutionError("the OpenCode Go backend does not implement the file submission channel")
    configuration = context["configurations"][run["configuration_id"]]
    environment = configuration["environment"]
    base = Path(tempfile.mkdtemp(prefix="agent-eval-opencode-"))
    clone, work, snapshot_path = base / "repository", base / "work", base / "source"
    work.mkdir(mode=0o700)
    snapshot_path.mkdir(mode=0o700)
    observed: list[dict[str, Any]] = []
    started_at = utc_now()
    try:
        bare = create_fixture_clone(case["files"], case["frozen"]["baseline_commit"], work, clone)
        snapshot = go.BACKENDS.build_snapshot(clone, [path for path, _ in case["files"]], snapshot_path)
        prompt = build_prompt(root, configuration, case["frozen"])
        backend.configuration = opencode_configuration(configuration["model"], run["timeout_seconds"])
        backend.evaluation_observer = observed.append
        start = time.monotonic()
        request = go.BACKENDS.ReadOnlyRequest("repository_exploration", prompt.decode("utf-8"), configuration["model"])
        options = {}
        if environment["cache_policy"] == "warm_snapshot":
            options["cache_files"] = context["cache_files"][environment["environment_id"]]
        if "resource_limits" in environment:
            options["resource_limits"] = environment["resource_limits"]
            options["resource_controller_digest"] = environment["resource_controller_digest"]
        evidence = backend.run(request, snapshot, **options)
        elapsed = time.monotonic() - start
        source = read_only_source_observation(snapshot_path, case["files"])
        # Construct the parent-collected Git diff from the actual bounded source
        # tree; the model never receives this writable evidence clone.
        try:
            actual = read_worktree(snapshot_path)
            actual_paths = {path.decode("utf-8") for path, _mode, _data in actual}
            for path, _data in case["files"]:
                if path not in actual_paths:
                    (clone / path).unlink(missing_ok=True)
            for path, mode, data in actual:
                destination = clone / path.decode("utf-8")
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
                destination.chmod(0o755 if mode == "100755" else 0o644)
            patch, patch_reason, _counts = collect_candidate_patch(clone, bare, work, case["files"], redactor)
        except (Unrepresentable, OSError, UnicodeError):
            patch, patch_reason = None, "worktree_unreadable"
        if patch is None:
            patch = not_collected_patch(str(patch_reason))
        receipt = observed[0] if len(observed) == 1 else {"process_outcome": "not_started", "exit_status": None, "answer_status": "unavailable", "answer": b""}
        raw = receipt["answer"]
        answer, counts = redactor.redact_all(raw)
        answer_status = "redacted" if answer != raw else receipt["answer_status"]
        if answer_status == "redacted":
            answer = b""  # redaction never substitutes a different answer for scoring
        events, _event_counts = redactor.redact_all(json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode() + b"\n")
        patch, _patch_counts = redactor.redact_all(patch)
        if any(redactor.contains_credential(item) for item in (events, patch, answer)):
            raise ExecutionError("OpenCode evidence retains a credential")
        outcome, reason = opencode_outcome(evidence)
        native = {"runtime_sha256": backend.binary_sha256, "runtime_version": backend.probe().version, "forwarded_model": evidence["observed"]["forwarded_model"], "provider_model": "not_observed", "process_outcome": receipt["process_outcome"], "exit_status": receipt["exit_status"], "protocol": "chat_completions", "answer_limit_bytes": 65536}
        timeline = opencode_request_timeline(receipt.get("request_timings"))
        native["request_timeline"] = timeline if timeline is not None else dict(NOT_OBSERVED)
        if "resource_limits" in environment:
            cgroup_resources = go._load_sibling(
                "cgroup_resources.py", "project_agent_workflow_cgroup_resources",
                expected_digest=environment["resource_controller_digest"],
            )
            if len(observed) != 1 or "resources" not in receipt:
                raise ExecutionError("OpenCode did not retain its required resource observation")
            try:
                cgroup_resources.validate_observation(
                    receipt["resources"], environment["resource_limits"], environment["resource_controller_digest"],
                    completed=receipt["exit_status"] is not None,
                )
            except (ValueError, cgroup_resources.ResourceError) as exc:
                raise ExecutionError("OpenCode resource evidence differs from its frozen controls") from exc
        report = {"schema_version": 1, "record_type": "opencode_evaluation_redaction", "run_id": run["run_id"], "answer_status": answer_status, "answer_redaction": counts, "credentials_absent_after_redaction": True, "redaction_status": "pending_review"}
    except (ImportError, OSError, go.BACKENDS.ReadOnlyInputError, go.ConfigurationError, go.BackendUnavailable) as exc:
        raise ExecutionError("OpenCode evaluation refused before retaining evidence") from exc
    finally:
        removed = remove_tree(base)
    if not removed:
        raise ExecutionError("OpenCode evaluation scratch teardown failed")
    record = {"schema_version": 2, "record_type": "evaluation_run_execution", "experiment_id": context["experiment_id"], "experiment_record_digest": context["record_digest"], "protocol_digest": context["record"]["protocol"]["digest"], "matrix_digest": context["record"]["matrix"]["digest"], **{key: run[key] for key in ("run_id", "order", "repetition", "case_id", "suite", "configuration_id", "configuration_digest", "repository_baseline", "timeout_seconds")}, "started_at": started_at, "finished_at": utc_now(), "outcome": outcome, "outcome_reason": reason, "exit_status": receipt["exit_status"], "timed_out": outcome == "timed_out", "retried": False, "command": {"backend": "opencode-go", "operation": "private_v2_api", "prompt_digest": definitions.digest_bytes(prompt)}, "environment": {"environment_id": environment["environment_id"], "environment_configuration_digest": definitions.environment_configuration_digest(environment), "sandbox": "bubblewrap", "network": "none", "credential": "parent_relay_only", "mounts": ["fixture_clone_read_only", "relay_socket_only", "approved_runtime_read_only"]}, "telemetry": opencode_telemetry(elapsed, native["runtime_version"], native["request_timeline"]), "credential_changed": False, "teardown": {"clone_removed": True, "scratch_removed": True}, "read_only": {"source_observation": source, "answer_status": answer_status}, "opencode_go": native}
    if "resource_limits" in environment:
        record["environment"].update({key: environment[key] for key in ("resource_limits", "io_control", "resource_controller_digest")})
        record["resources"] = receipt["resources"]
    if environment["cache_policy"] == "warm_snapshot":
        record["environment"].update(
            cache_policy="warm_snapshot", cache_snapshot=definitions.initial_cache_record(environment["cache_snapshot"])
        )
    record["artifacts"] = {"events": write_artifact(run_directory / EVENTS_RECORD, events) | {"truncated": False}, "stderr": write_artifact(run_directory / STDERR_RECORD, b"") | {"truncated": False}, "candidate_patch": write_artifact(run_directory / PATCH_RECORD, patch) | ({"status": "collected"} if patch_reason is None else {"status": "not_collected", "reason": patch_reason}), "redaction_report": write_artifact(run_directory / REDACTION_REPORT, record_bytes(report)), "answer": write_artifact(run_directory / "answer.json", answer)}
    if read_only.is_reviewer_trace_task(case["frozen"]["read_only"]["task_id"]):
        record["read_only"]["reviewer_trace"] = empty_reviewer_trace(record)
    write_artifact(run_directory / EXECUTION_RECORD, record_bytes(record))
    return record

def run_experiment(
    root: Path,
    experiment_path: str,
    *,
    codex_bin: str = "codex",
    bwrap_bin: str = "bwrap",
    tool_root: Path | None = None,
    report: Callable[[dict[str, Any]], None] | None = None,
    opencode_bin: Path | None = None,
    opencode_sha256: str | None = None,
    credential_env: str = "OPENCODE_API_KEY",
    provider_configured: bool = False,
    task_authorized: bool = False,
) -> list[dict[str, Any]]:
    """Execute every frozen run once, in frozen order, and return the records."""

    root = root.resolve()
    tool_root = (tool_root or Path(__file__).resolve().parents[2]).resolve()
    context = recheck_resolved(root, experiment_path, tool_root)
    for configuration in context["configurations"].values():
        require_supported(configuration)
    if any(item["backend"] == "opencode-go" for item in context["configurations"].values()) and (provider_configured is not True or task_authorized is not True):
        raise ExecutionError("OpenCode evaluation requires parent-confirmed provider authentication and current-task authorization")
    # Validate every frozen cell before acquiring credentials/runtime or making
    # the single-run directory. The common case timeout supports other backends.
    try:
        for model, timeout in {
            (context["configurations"][run["configuration_id"]]["model"], run["timeout_seconds"])
            for run in context["runs"]
            if context["configurations"][run["configuration_id"]]["backend"] == "opencode-go"
        }:
            opencode_configuration(model, timeout)
    except ValueError as exc:
        raise ExecutionError("OpenCode evaluation cell configuration is unsupported") from exc
    runner = load_runner(tool_root)
    # Import after this module is initialized: verification also imports execution.
    from project_workflow import agent_eval_verification as verification
    try:
        verification.require_validation_executables(runner, context)
    except verification.VerificationError as exc:
        raise ExecutionError(str(exc)) from exc
    go_backend = None
    try:
        resolved_bwrap = runner.require_executable("bwrap", bwrap_bin)
        runner.ensure_bwrap_usable(resolved_bwrap)
        if any(item["backend"] == "opencode-go" for item in context["configurations"].values()):
            from project_workflow import opencode_go_backend as go
            if opencode_bin is None or opencode_sha256 is None:
                raise ExecutionError("OpenCode evaluation requires an approved executable and SHA-256")
            credential = go.credential_source(environment_name=credential_env, file_path=None)
            # Use the relay's credential parser, including its whitespace and
            # HTTP-header validation, before cells become non-rerunnable. The
            # parent process environment is unchanged throughout this run.
            try:
                value = credential.load().reveal()
            except go.TRANSPORT.TransportError as exc:
                raise ExecutionError("OpenCode evaluation credential is unavailable or invalid") from exc
            if len(value.encode()) < MIN_REDACTABLE_VALUE_BYTES:
                raise ExecutionError("OpenCode evaluation requires a parent-held redactable credential")
            go_redactor = Redactor(json.dumps({"key": value}).encode())
            invocation = definitions.load_tool_module(tool_root, "scripts/run-read-only-worker.py", "agent_eval_go_invocation")
            first = next(item for item in context["configurations"].values() if item["backend"] == "opencode-go")
            try:
                go_backend = go.OpenCodeGoBackend(configuration=opencode_configuration(first["model"], 300), binary=opencode_bin, expected_binary_sha256=opencode_sha256, bwrap=resolved_bwrap, credential_source=credential, authorize=invocation.policy_authorizer(tool_root / "scripts/check-external-service-policy.py"), evaluation_observer=lambda item: None, max_answer_bytes=65536)
            except go.BackendUnavailable as exc:
                raise ExecutionError("OpenCode evaluation approved runtime is unavailable") from exc
            try:
                go_backend.probe()
            except go.BackendUnavailable as exc:
                go_backend.close()
                raise ExecutionError("OpenCode evaluation approved runtime is unavailable") from exc
            except BaseException:
                go_backend.close()
                raise
        if any(item["backend"] == SUPPORTED_BACKEND for item in context["configurations"].values()):
            check_codex_launch(runner, codex_bin, root)
            host_auth = runner.host_codex_home_path() / "auth.json"
            if not host_auth.is_file():
                raise ExecutionError(f"run requires a Codex auth file: {host_auth}")
            probe = Path(tempfile.mkdtemp(prefix="agent-eval-version-check-"))
            try:
                version = read_cli_version(runner, resolved_bwrap, codex_bin, root, probe, Redactor(host_auth.read_bytes()))
            finally:
                remove_tree(probe)
            if version is None:
                raise ExecutionError("Codex does not report its version inside the evaluation sandbox; no run was started")
    except (runner.RunnerError, OSError, ValueError) as exc:
        if go_backend is not None:
            go_backend.close()
        if isinstance(exc, ExecutionError):
            raise
        raise ExecutionError(str(exc)) from exc
    try:
        runs_directory = context["output"] / RUNS_DIRECTORY
        try:
            os.mkdir(runs_directory, 0o700)
        except FileExistsError as exc:
            raise ExecutionError(
                f"this experiment has already been run; every run executes once: {runs_directory}"
            ) from exc
        records = []
        for run in context["runs"]:
            run_directory = runs_directory / run["run_id"]
            os.mkdir(run_directory, 0o700)
            if context["configurations"][run["configuration_id"]]["backend"] == "opencode-go":
                record = execute_opencode_run(context=context, run=run, runner=runner, root=root, backend=go_backend, run_directory=run_directory, redactor=go_redactor)
            else:
                record = execute_run(
                    context=context, run=run, runner=runner, root=root,
                    bwrap_bin=resolved_bwrap, codex_bin=codex_bin, run_directory=run_directory,
                )
            records.append(record)
            if report is not None:
                report(record)
        return records
    finally:
        if go_backend is not None:
            go_backend.close()
