"""Prepare the existing native packet; never run or accept a review.

Only maintained metadata and explicit, digest-bound references enter the request.
Private evidence bodies and caller-authored witness claims are not reproduced.
"""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
from types import ModuleType
from typing import Any, Sequence

MAX_EVIDENCE_BYTES = 8 * 1024 * 1024
MAX_EVIDENCE_FILES = 32
MAX_REFERENCE_DETAILS = 20
MAX_REQUEST_BYTES = 256 * 1024
MAX_MODULE_BYTES = 2 * 1024 * 1024
MAX_GIT_TRACKED_METADATA_BYTES = 8 * 1024 * 1024


class PreparationError(Exception):
    """Current, verified review input cannot be prepared."""


def source_module(path: Path, name: str) -> ModuleType:
    # The installed entrypoint is the bootstrap. Its indirect repository readers
    # are loaded only after the adopted controller has verified its closure.
    if path.is_symlink() or not path.is_file():
        raise PreparationError("required installed source module is unavailable")
    with path.open("rb") as stream:
        raw = stream.read(MAX_MODULE_BYTES + 1)
    if len(raw) > MAX_MODULE_BYTES:
        raise PreparationError("installed source module exceeds its resource bound")
    module = ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def scripts_directory() -> Path:
    parent = Path(__file__).absolute().parent
    return parent.parent if parent.name == "project_workflow" else parent


def shared_module(scripts: Path, filename: str, name: str) -> ModuleType:
    path = scripts / "project_workflow" / filename if (scripts / "project_workflow").is_dir() else scripts / filename
    return source_module(path, name)


def configured_git_value(controller: ModuleType, root: Path, key: str) -> bytes | None:
    result = subprocess.run(["git", "config", "--get", key], cwd=root,
                            env=controller.sanitized_git_environment(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode == 1:
        return None
    if result.returncode:
        raise PreparationError("cannot verify repository Git execution configuration")
    return result.stdout.strip()


def refuse_git_effects(controller: ModuleType, root: Path, scope: Sequence[str] = ()) -> None:
    if configured_git_value(controller, root, "diff.autoRefreshIndex") != b"false":
        raise PreparationError("Git cannot establish the required index-read-only setting")
    # Even an ultimately refused diff can already have executed diff.external.
    # Refuse, rather than execute or silently override the owner's configuration.
    monitor = configured_git_value(controller, root, "core.fsmonitor")
    if configured_git_value(controller, root, "diff.external") is not None or (
            monitor is not None and monitor.lower() not in {b"false", b"no", b"off", b"0"}):
        raise PreparationError("read-only preparation cannot use configured external Git tools")
    if not scope:
        # Even --name-only may inspect a populated gitlink through nested Git,
        # whose own fsmonitor/configuration is outside this operation's reader.
        tracked = controller.git_output(root, "ls-files", "--stage", "-z")
        if len(tracked) > MAX_GIT_TRACKED_METADATA_BYTES:
            raise PreparationError("tracked Git metadata exceeds the read-set resource bound")
        if any(record.startswith(b"160000 ") for record in tracked.split(b"\0")):
            raise PreparationError("read-only preparation does not execute nested Git repositories")
        return
    result = subprocess.run(["git", "check-attr", "-z", "--stdin", "diff", "filter"], cwd=root,
                            input=b"".join(path.encode() + b"\0" for path in scope),
                            env=controller.sanitized_git_environment(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode:
        raise PreparationError("cannot verify scoped Git conversion attributes")
    fields = result.stdout.split(b"\0")
    if fields[-1:] == [b""]:
        fields.pop()
    if len(fields) % 3:
        raise PreparationError("scoped Git attribute response is malformed")
    checked: set[tuple[bytes, bytes]] = set()
    for index in range(0, len(fields), 3):
        attribute, value = fields[index + 1:index + 3]
        # Git renders both boolean states and literal drivers named "set",
        # "unset" or "unspecified" identically. Never skip their executors.
        if (attribute, value) in checked:
            continue
        checked.add((attribute, value))
        try:
            driver = value.decode("utf-8")
        except UnicodeError as exc:
            raise PreparationError("scoped Git driver identity is unavailable") from exc
        suffixes = ("command", "textconv") if attribute == b"diff" else ("clean", "process")
        for suffix in suffixes:
            if configured_git_value(controller, root, attribute.decode() + "." + driver + "." + suffix) is not None:
                raise PreparationError("read-only preparation cannot use configured scoped Git tools")


def evidence_bytes(reader: ModuleType, path: str, limit: int, label: str) -> bytes:
    try:
        return reader.read_owned(Path(path), limit=limit)
    except (OSError, ValueError, reader.AuthorityError) as exc:
        raise PreparationError(label + " is not a stable owned regular input within its bound") from exc


def journal_references(controller: ModuleType, reader: ModuleType, state: dict[str, Any],
                       wanted: set[str], target: str) -> dict[str, tuple[int, list[dict[str, Any]]]]:
    result: dict[str, tuple[int, list[dict[str, Any]]]] = {digest: (0, []) for digest in wanted}
    if not wanted:
        return result
    descriptor = reader.open_owned(Path(state["journal"]["path"]))
    try:
        before = os.fstat(descriptor)
        if (before.st_dev, before.st_ino) != (state["journal"]["device"], state["journal"]["inode"]):
            raise PreparationError("retained journal identity changed")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            header = stream.readline(controller.NECESSITY_EVENT_MAX_BYTES + 1)
            if not header.endswith(b"\n"):
                raise PreparationError("retained journal header is incomplete")
            count = 0
            while raw := stream.readline(controller.NECESSITY_EVENT_MAX_BYTES + 1):
                if len(raw) > controller.NECESSITY_EVENT_MAX_BYTES or not raw.endswith(b"\n"):
                    raise PreparationError("retained journal record is incomplete or oversized")
                event = controller.cloud_json(raw)
                count += 1
                references: list[tuple[str, str, dict[str, Any]]] = []
                evidence = event["evidence"]
                if event["event_type"] in {"focused_validation", "authoritative_validation"}:
                    for index, command in enumerate(evidence["commands"], 1):
                        references.append((command["output_digest"], "recorded_command_output", {
                            "command_index": index, "command": command["command"],
                            "exit_status": command["exit_status"],
                            "execution_genesis_digest": evidence["execution_genesis_digest"]}))
                for key in ("risk_evidence_digest", "progress_evidence_digest", "change_evidence_digest",
                            "reproduction_digest", "evidence_digest"):
                    if key in evidence:
                        references.append((evidence[key], "parent_selected_" + key, {}))
                if event["event_type"] == "adversarial_preflight":
                    references.extend((case["evidence_digest"], "preflight_case", {})
                                      for case in evidence["cases"])
                for digest, relation, fields in references:
                    if digest not in wanted:
                        continue
                    reference = {"sequence": event["sequence"], "event_digest": event["event_digest"],
                                 "event_type": event["event_type"], "target_digest": event["target_digest"],
                                 "relation": relation, **fields}
                    total, details = result[digest]
                    details.append(reference)
                    details.sort(key=lambda row: (row["target_digest"] != target, -row["sequence"]))
                    result[digest] = total + 1, details[:MAX_REFERENCE_DETAILS]
            if count != state["journal"]["event_count"]:
                raise PreparationError("retained journal changed during reference extraction")
        after = os.fstat(descriptor)
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise PreparationError("retained journal changed during reference extraction")
    finally:
        os.close(descriptor)
    return result


def authoring_correspondence(scripts: Path, controller: ModuleType, reader: ModuleType,
                            reconstruction: ModuleType, state: dict[str, Any], source: str,
                            manifest: dict[str, Any], path: str | None) -> list[str]:
    if path is None:
        return ["Original authoring correspondence: not_observed; rendered declarations remain references, not proof."]
    author = shared_module(scripts, "plan_authoring.py", "native_review_authoring")
    raw = evidence_bytes(reader, path, author.MAX_INPUT_BYTES, "authoring declaration")
    try:
        data = author.parse_input(raw)
        document = author.build_document(data, profile=data.get("profile"))
        expected_text = author.render_plan(document, Path(state["plan_path"]).name.split("-", 1)[0])
        expected = reconstruction.parse_manifest(expected_text)
        for key, value in expected.items():
            if key != "status" and manifest.get(key) != value:
                raise PreparationError("authoring declaration differs from admitted plan field: " + key)
        if source.splitlines()[0] != expected_text.splitlines()[0]:
            raise PreparationError("authoring declaration differs from admitted plan title")
        reconstruction.validate_lifecycle_body_transition(expected_text, source, "authoring declaration")
    except (author.AuthoringError, reconstruction.RestructureError) as exc:
        raise PreparationError("authoring declaration failed existing structural correspondence checks") from exc
    lines = ["Supplied declaration with matching rendered correspondence: " + controller.digest(raw),
             "Original input authenticity and original requirement wording/grouping: not_observed; structural correspondence is not behavioural sufficiency."]
    for index, requirement in enumerate(document["requirements"], 1):
        # Extra caller prose, identifiers and witness claims need not be safe to
        # send to a reviewer. Emit only positions and values bound to the plan.
        paths = [document["write_paths"][item]["path"] for item in requirement["write_paths"]]
        conditions = [author.text_digest(document["completion_conditions"][item]["text"])
                      for item in requirement["completion_conditions"]]
        acceptance = [author.text_digest(document["acceptance_items"][item]["text"])
                      for item in requirement["acceptance_items"]]
        lines.append(f"Declaration {index}: paths={paths}; conditions={conditions}; acceptance={acceptance}")
    return lines


@contextmanager
def current_inputs(*, state_path: str, run_id: str, lifecycle_state: str | None,
                   purpose: str | None = None):
    """Share the existing read-only gates; never reserve, dispatch or admit."""
    sys.dont_write_bytecode = True
    sys.pycache_prefix = os.devnull
    scripts = scripts_directory()
    controller = source_module(scripts / "plan-execution-state.py", "native_review_controller")
    original_environment = controller.sanitized_git_environment

    def read_only_environment() -> dict[str, str]:
        return {**original_environment(), "GIT_OPTIONAL_LOCKS": "0",
                "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "diff.autoRefreshIndex",
                "GIT_CONFIG_VALUE_0": "false",
                "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPYCACHEPREFIX": os.devnull}

    controller.sanitized_git_environment = read_only_environment
    try:
        root = controller.repository_root()
        refuse_git_effects(controller, root)
        policy = controller.necessity_policy("docs/agent/delegation-policy.json",
                                            controller.current_head(root), adopted=True)
        controller.necessity_verify_control(policy)
        path = Path(state_path).absolute()
        with controller.necessity_read_lock(controller.necessity_index(root)) as index_lock, \
                controller.necessity_read_lock(path) as state_lock:
            fcntl.flock(index_lock.fileno(), fcntl.LOCK_SH)
            fcntl.flock(state_lock.fileno(), fcntl.LOCK_SH)
            projection = controller.cloud_json(controller.necessity_private_read(path))
            if (not isinstance(projection, dict)
                    or projection.get("schema_version") != controller.NECESSITY_SCHEMA_VERSION
                    or projection.get("run_id") != run_id):
                raise PreparationError("preparation requires the named prospective serial native execution")
            state = controller.read_state(path)
            pointer = controller.necessity_pointer(root)
            if pointer["genesis_digest"] != state["genesis_digest"] or Path(pointer["state_path"]) != path:
                raise PreparationError("retained history is not the current review owner")
            if state["execution_policy"]["value"] != policy["value"]:
                raise PreparationError("current execution policy does not match operational adoption")
            work = state["current_work"]
            if state["state"] not in {"active", "diagnosis_required"} or work["hold"] or work["open_correction"]:
                raise PreparationError("current phase, actual hold or open correction cannot prepare a new review")
            kind = purpose or ("diagnosis" if state["state"] == "diagnosis_required" else "review")
            if kind not in {"route", "review", "diagnosis"}:
                raise PreparationError("unsupported native purpose")
            if (kind in {"route", "review"} and state["state"] != "active"
                    or kind == "diagnosis" and state["state"] != "diagnosis_required"):
                raise PreparationError("native purpose differs from the retained execution phase")
            if lifecycle_state is None:
                if kind != "route":
                    raise PreparationError("original lifecycle path is required; its digest is not a snapshot")
            elif controller.lifecycle_identity_digest(run_id, Path(lifecycle_state)) != state["candidate_lifecycle_identity_digest"]:
                raise PreparationError("parent lifecycle identity changed")
            scope = controller.plan_write_scope(state)
            refuse_git_effects(controller, root, scope)
            with controller.necessity_read_lock(Path(state["reviewer_registry_path"])):
                pass
            target = controller.necessity_context(state, target=kind != "route",
                                                 runnable=state["state"] == "active")
            specs = controller.applicable_specification_digests(state)
            if kind == "route":
                if work["route"] or work["open_review"] or work["review_requests"]:
                    raise PreparationError("native route is already checked or a review remains reserved")
            else:
                reservation, preflight = work["open_review"], work["preflight"]
                if not reservation or reservation["target_digest"] != target:
                    raise PreparationError("current review reservation is missing or stale")
                identity = controller.canonical_digest({"implementation_mode": "parent_direct",
                    "source_head": state["source_head"], "admitted_diff_digest": target})
                if not preflight or preflight["target_digest"] != target or (
                        preflight["evidence"]["review_identity_digest"] != identity or
                        preflight["evidence"]["applicable_specification_digests"] != specs):
                    raise PreparationError("current review preflight or specification binding is missing or stale")
                if kind == "diagnosis":
                    failure = work["failure"]
                    if (not failure or failure["target_digest"] != target
                            or reservation["sequence"] <= failure["sequence"]):
                        raise PreparationError("diagnosis requires a fresh reservation for the exact retained failure")
                if work["review"]:
                    review = work["review"]["evidence"]
                    controller.necessity_resolve_manifest(review["manifest_reference"], review["manifest_digest"], state)
            yield controller, state, target, specs, scope, kind
    except (controller.StateError, OSError, ValueError, KeyError, TypeError) as exc:
        raise PreparationError("current verified review input unavailable; use existing local controller diagnostics") from exc


def prepare(*, state_path: str, run_id: str, lifecycle_state: str | None,
            before_evidence: Sequence[str] = (), after_evidence: Sequence[str] = (),
            authoring_input: str | None = None, purpose: str | None = None) -> str:
    """Return ordinary instructions followed by the unchanged canonical packet."""
    with current_inputs(state_path=state_path, run_id=run_id,
                        lifecycle_state=lifecycle_state, purpose=purpose) as inputs:
        controller, state, target, specs, scope, kind = inputs
        if kind == "route":
            if before_evidence or after_evidence or authoring_input:
                raise PreparationError("route preparation uses no product or private evidence inputs")
            packet = controller.review_route_probe_packet(state)
            lines = ["Fresh independent read-only native route probe; this is not a product review or diagnosis.",
                     f"Perform one bounded noninteractive read of the admitted plan {state['plan_path']} and return exactly ROUTE-READY.",
                     "Do not run repository code, tests, builds, network calls, extra agents or writes. Read no credentials, private settings, symlinks or logs.",
                     "Automatically loaded governing context remains governing; no finding, review acceptance or provider-resolved claim is requested.",
                     "", "ReviewPacket: " + controller.canonical_digest(packet),
                     json.dumps(packet, sort_keys=True, separators=(",", ":"))]
            return "\n".join(lines) + "\n"
        scripts = scripts_directory()
        root = controller.repository_root()
        work = state["current_work"]
        reservation = work["open_review"]
        reconstruction = controller.necessity_reconstruction_module()
        source = controller.git_output(root, "show", f"{state['source_head']}:{state['plan_path']}").decode("utf-8")
        try:
            manifest = reconstruction.parse_manifest(source)
            if reconstruction.scalar(manifest, "plan_purpose"):
                reconstruction.validate_created_plan_admission(manifest, "admitted review plan")
            witnesses = reconstruction.witness_records(manifest, "admitted review plan")
        except reconstruction.RestructureError as exc:
            raise PreparationError("admitted plan correspondence failed existing checks") from exc
        reader = shared_module(scripts, "parent_authority.py", "native_review_owned_reads")
        selected: list[tuple[str, str]] = []
        if len(before_evidence) + len(after_evidence) > MAX_EVIDENCE_FILES:
            raise PreparationError("too many explicit evidence files for one bounded request")
        for role, files in (("before", before_evidence), ("after", after_evidence)):
            for filename in files:
                raw = evidence_bytes(reader, filename, MAX_EVIDENCE_BYTES, role + " evidence")
                digest = controller.digest(raw)
                if (role, digest) in selected:
                    raise PreparationError("duplicate explicit evidence reference")
                selected.append((role, digest))
        references = journal_references(controller, reader, state, {digest for _, digest in selected}, target)
        lines = ["Read-only preparation; formatting is not a review, receipt, execution permission or acceptance.",
                 "Read the original admitted plan, every required specification and the complete exact scoped diff directly.",
                 "Do not replace normative sources with this prologue or copy private logs, evidence bodies or credentials.",
                 "Use the existing independently authorized native review route; this command calls no model.",
                 f"Run: {run_id}; source: {state['source_head']}; plan: {state['plan_path']}",
                 f"Invariant reference: {state['primary_invariant_digest']}; target: {target}",
                 f"Execution genesis: {state['genesis_digest']}; policy: {state['execution_policy']['digest']}",
                 f"Unknown historical consumption: {state['execution_policy']['value']['unknown_historical_consumption']}",
                 "Observed counts are retained history, never repetition ceilings.",
                 "Write scope:"]
        lines.extend("- " + relative for relative in scope)
        lines.append("Required specification references, in admitted order:")
        lines.extend(f"- {relative}: {digest}" for relative, digest in
                     zip(controller.plan_list_field(state, "required_specs"), specs, strict=True))
        lines.extend(authoring_correspondence(scripts, controller, reader, reconstruction,
                                             state, source, manifest, authoring_input))
        lines.append("Rendered condition/witness declarations (semantic sufficiency not assessed):")
        conditions = reconstruction.items(manifest, "completion_witness_map")
        lines.extend("- " + entry for entry in conditions)
        if not conditions:
            lines.append("- not_observed")
        lines.append("Rendered acceptance/witness declarations (not observed results):")
        lines.extend("- " + json.dumps(record, sort_keys=True) for record in witnesses)
        if not witnesses:
            lines.append("- not_observed")
        for slot in ("failure", "diagnosis", "classification", "review"):
            retained = work[slot]
            if retained:
                lines.append(f"Retained {slot}: event {retained['sequence']} {retained['event_digest']}; target {retained['target_digest']}")
                if slot == "review":
                    lines.append("Recorded finding severities: " + ",".join(retained["evidence"]["finding_severities"]) +
                                 "; receipt " + retained["evidence"]["receipt_digest"])
        for slot in ("focused", "authoritative"):
            capture = work[slot]
            if not capture:
                lines.append(f"{slot} command observations: not_observed")
                continue
            qualification = "current target" if capture["target_digest"] == target else "historical, not current proof"
            lines.append(f"{slot} capture: event {capture['sequence']} {capture['event_digest']}; {qualification}")
            for command in capture["evidence"]["commands"]:
                lines.append(f"- parent-recorded command {command['command']!r}; exit {command['exit_status']}; output {command['output_digest']}")
        for role in ("before", "after"):
            chosen = [digest for selected_role, digest in selected if selected_role == role]
            if not chosen:
                lines.append(role + " explicit originals: not_observed")
            for digest in chosen:
                count, details = references[digest]
                if not count:
                    raise PreparationError(role + " evidence has no retained execution binding")
                if role == "after" and not any(row["target_digest"] == target for row in details):
                    raise PreparationError("after evidence is historical, not bound to the current target")
                lines.append(f"{role} explicit bytes: {digest}; matching retained references {count}; file origin and semantic sufficiency not_observed")
                for reference in details:
                    context = "current" if reference["target_digest"] == target else "historical"
                    lines.append(f"- {context} event {reference['sequence']} {reference['event_digest']}; target {reference['target_digest']}; {reference['relation']}")
                    if "exit_status" in reference:
                        lines.append(f"  parent-recorded exit {reference['exit_status']}; command {reference['command']!r}; genesis {reference['execution_genesis_digest']}")
                if count > len(details):
                    lines.append(f"- additional metadata references omitted: {count - len(details)}; no observation or count is reset")
        lines.extend(("Before/after labels are parent selections, not a machine finding that a failure was repaired.",
                      "Missing originals, semantic sufficiency and provider/runtime provenance are never inferred.",
                      "Preparation never clears retained findings. Genuine runtime evidence, reviewer uniqueness, the latest clearing exact-target verdict and all declared validations remain mandatory.",
                      controller.REVIEW_VERDICT_INSTRUCTIONS.rstrip()))
        packet = {"plan_digest": state["plan_digest"], "review_target_digest": target,
                  "admitted_diff_digest": target, "worker_receipt_digests": [],
                  "applicable_specification_digests": specs,
                  "execution_genesis_digest": state["genesis_digest"],
                  "execution_policy_digest": state["execution_policy"]["digest"],
                  "review_reservation_digest": reservation["event_digest"]}
        if kind == "diagnosis":
            failure = work["failure"]
            command = failure["evidence"]["commands"][-1]
            lines.extend(("Purpose: independent diagnosis of the exact retained validation failure, not product acceptance.",
                          f"Failure event: {failure['event_digest']}; affected invariant: {state['primary_invariant_digest']}",
                          f"Parent-recorded failed operation: {command['command']!r}; exit {command['exit_status']}; output {command['output_digest']}",
                          "Inspect source and supplied metadata only. Do not run repository code, change state or infer confirmed diagnosis from this request.",
                          "Explain the cause, counterexamples and uncertainty. The parent alone records diagnosis and classification through the existing controller."))
        lines.extend(("", "ReviewPacket: " + controller.canonical_digest(packet),
                      json.dumps(packet, sort_keys=True, separators=(",", ":"))))
        result = "\n".join(lines) + "\n"
        if len(result.encode("utf-8")) > MAX_REQUEST_BYTES:
            raise PreparationError("prepared request exceeds its output resource bound; no required source is omitted")
        return result
