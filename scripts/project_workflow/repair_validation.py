"""Repair declarations and immutable corrections; no execution or review ledger.

The controller loads this module only after verifying its adopted dependency
closure. Historical journal reduction deliberately does not call the stricter
new-declaration check below.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import stat
from types import ModuleType
from typing import Any


CORRECTION_TYPE = "repair_validation_correction"
DIAGNOSTIC = re.compile(r"python3 (tests/test-[A-Za-z0-9_-]+\.py) ([A-Za-z_][A-Za-z0-9_]*\.test_[A-Za-z0-9_]+)")
EVIDENCE_KEYS = {
    "source_state_path", "source_state_digest", "source_journal_digest",
    "source_genesis_digest", "failure_digest", "diagnosis_digest", "classification_digest",
    "original_policy", "current_policy", "repair_write_scope", "original_validation",
    "corrected_validation", "focused_validation", "reviewer_registry", "source_checkout",
    "source_custody_digest", "source_index_digest", "candidate_patch_digest",
}


def parser(api: ModuleType) -> ModuleType:
    return api.necessity_published_module(
        Path(api.__file__).with_name("plan_validation_commands.py"), "repair_validation_commands"
    )


def check_authoritative(api: ModuleType, commands: Any) -> None:
    if (not isinstance(commands, list) or not 1 <= len(commands) <= 32
            or any(not isinstance(command, str) or not command or len(command.encode()) > 400
                   for command in commands)
            or len(set(commands)) != len(commands)):
        raise api.StateError("repair validation needs one unique bounded authoritative command list")
    module = parser(api)
    try:
        module.parse_validation_commands(commands)
    except module.ValidationCommandError as exc:
        raise api.StateError(
            "repair validation is not admitted by the installed authoring parser; "
            "diagnostic selectors belong in focused_validation"
        ) from exc


def split_declaration(api: ModuleType, state: dict[str, Any]) -> tuple[list[str], list[str]]:
    original = classification(api, state)["evidence"]["repair_validation"]
    if (not isinstance(original, list) or not 1 <= len(original) <= 32
            or any(not isinstance(command, str) for command in original)
            or len(set(original)) != len(original)):
        raise api.StateError("retained repair declaration is not a bounded unique list")
    module = parser(api)
    authoritative, focused = [], []
    for command in original:
        try:
            module.parse_validation_command(command)
        except module.ValidationCommandError as exc:
            match = DIAGNOSTIC.fullmatch(command)
            if not match:
                raise api.StateError("correction cannot replace an arbitrary invalid validation command") from exc
            entry = api.git_output(api.repository_root(), "ls-tree", state["source_head"], "--", match[1]).split()
            if len(entry) != 4 or entry[0] not in {b"100644", b"100755"} or entry[1] != b"blob":
                raise api.StateError("focused diagnostic must name an existing tracked canonical test script")
            focused.append(command)
        else:
            authoritative.append(command)
    if not focused:
        raise api.StateError("retained validation has no misplaced diagnostic selector to correct")
    check_authoritative(api, authoritative)
    return authoritative, focused


def classification(api: ModuleType, state: dict[str, Any]) -> dict[str, Any]:
    if state["schema_version"] != api.NECESSITY_SCHEMA_VERSION or state["state"] != "repair_required":
        raise api.StateError("validation correction requires a retained prospective independent-repair stop")
    work = state["current_work"]
    if (any(work[key] for key in ("hold", "open_review", "open_correction", "accepted"))
            or not all(work[key] for key in ("failure", "diagnosis", "classification", "review"))):
        raise api.StateError("repair correction retains an unresolved operation or lacks original evidence")
    failure, diagnosis, value = work["failure"], work["diagnosis"], work["classification"]
    evidence = value["evidence"]
    target = failure["target_digest"]
    if (diagnosis["evidence"]["result"] != "confirmed"
            or diagnosis["evidence"]["failure_digest"] != failure["event_digest"]
            or evidence["failure_digest"] != failure["event_digest"]
            or evidence["diagnosis_digest"] != diagnosis["event_digest"]
            or any(item["target_digest"] != target for item in (diagnosis, value))):
        raise api.StateError("repair correction does not bind the exact independently confirmed stopped failure")
    checked = api.validate_repair_classification(
        evidence["classification"], state, [state["primary_invariant_digest"]],
        diagnosis["evidence"]["review_receipt_digest"], target,
    )
    if api.classify_repair(checked) != "independent_repair_required":
        raise api.StateError("validation correction cannot change a protected repair boundary")
    return value


def paths(api: ModuleType, state: dict[str, Any]) -> tuple[Path, Path, Path]:
    journal = Path(state["journal"]["path"])
    if not journal.name.endswith(".events.jsonl"):
        raise api.StateError("retained journal has no canonical source-state location")
    source = journal.with_name(journal.name.removesuffix(".events.jsonl"))
    source = api.necessity_private_destination(str(source), "retained repair source")
    return source, source.with_name(source.name + ".repair-validation-correction.json"), source.with_name(source.name + ".repair-validation-correction.patch")


def hash_file(api: ModuleType, path: Path, *, private: bool = True) -> str:
    api.reject_symlink_ancestors(path, include_target=True)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != os.getuid() or before.st_nlink != 1
                or private and stat.S_IMODE(before.st_mode) != 0o600):
            raise api.StateError("retained correction input is not an owned regular single-link file")
        result = hashlib.sha256()
        while block := os.read(fd, 65536):
            result.update(block)
        after = os.fstat(fd)
        if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise api.StateError("retained correction input changed while observed")
        current = path.stat(follow_symlinks=False)
        if (after.st_dev, after.st_ino, after.st_ctime_ns) != (current.st_dev, current.st_ino, current.st_ctime_ns):
            raise api.StateError("retained correction input binding changed")
        return "sha256:" + result.hexdigest()
    finally:
        os.close(fd)


def published_policy(api: ModuleType, old: Any, current: dict[str, Any]) -> None:
    api.cloud_exact(old, set(current), "retained published policy")
    if (old["repository_digest"] != current["repository_digest"] or old["path"] != current["path"]
            or not isinstance(old["commit"], str) or not re.fullmatch(r"[0-9a-f]{40}", old["commit"])):
        raise api.StateError("retained policy has another repository, path or invalid publication")
    raw = api.git_output(api.repository_root(), "show", f"{old['commit']}:{old['path']}")
    if len(raw) > api.MAX_BYTES or api.digest(raw) != old["digest"] or api.cloud_json(raw) != old["value"]:
        raise api.StateError("retained policy differs from its exact published original")
    api.cloud_exact(old["value"], set(current["value"]), "retained owner policy")
    old_value, current_value = dict(old["value"]), dict(current["value"])
    old_control = old_value.pop("controller_adoption_commit")
    current_control = current_value.pop("controller_adoption_commit")
    if (not isinstance(old_control, str) or not re.fullmatch(r"[0-9a-f]{40}", old_control)
            or api.necessity_bytes(old_value) != api.necessity_bytes(current_value)):
        raise api.StateError("corrected repair cannot change owner policy, safety or historical obligations")
    api.require_predecessor_ancestry(old_control, old["commit"])
    api.require_predecessor_ancestry(old["commit"], api.current_head(api.repository_root()))
    api.require_predecessor_ancestry(old_control, current_control)


def historical_policy(api: ModuleType, state: dict[str, Any], current: dict[str, Any]) -> None:
    published_policy(api, state["execution_policy"], current)
    api.require_predecessor_ancestry(state["execution_policy"]["commit"], state["source_head"])
    api.require_predecessor_ancestry(state["source_head"], api.current_head(api.repository_root()))


def source_binding(api: ModuleType, state: dict[str, Any], root: Path) -> str | None:
    if (not root.is_absolute() or str(root) != os.path.normpath(str(root))):
        raise api.StateError("source worktree path must be exact and canonical")
    api.reject_symlink_ancestors(root, include_target=True)
    if not root.is_dir() or api.necessity_common_identity(root) != api.necessity_common_identity(api.repository_root()):
        raise api.StateError("correction source is not the same registered repository")
    registered = api.git_output(api.repository_root(), "worktree", "list", "--porcelain", "-z").split(b"\0")
    if b"worktree " + os.fsencode(root) not in registered:
        raise api.StateError("correction source worktree is not registered")
    binding = api.necessity_task_binding(state["plan_path"], "correcting retained repair validation", data_root=root)
    return api.canonical_digest(binding.record) if binding is not None else None


def _validate_stopped_plan(module: ModuleType, original: str, live: str, label: str) -> None:
    """Compare a parent-recorded repair stop, never a product activation."""
    before, after = module.parse_manifest(original), module.parse_manifest(live)
    if module.scalar(before, "status") != "in_progress" or module.scalar(after, "status") != "deferred":
        module.validate_lifecycle_evolution(original, live, label)
        return
    for field in set(before) | set(after):
        if field not in {"status", "completion_deferred_reason"} and before.get(field) != after.get(field):
            raise module.RestructureError(f"{label} changes protected manifest field: {field}")
    module.validate_lifecycle_body_transition(original, live, label)


def capture_source(api: ModuleType, state: dict[str, Any], root: Path) -> tuple[bytes, str, str | None]:
    custody = source_binding(api, state, root)
    module = api.necessity_reconstruction_module()
    original = api.git_output(root, "show", f"{state['source_head']}:{state['plan_path']}").decode()
    live = (root / state["plan_path"]).read_text()
    try:
        _validate_stopped_plan(module, original, live, "frozen repair source")
        before_rows = module.parse_active_index(api.git_output(root, "show", f"{state['source_head']}:docs/plan/plan.md").decode())
        after_rows = module.parse_active_index((root / "docs/plan/plan.md").read_text())
    except (module.RestructureError, module.ActiveIndexError) as exc:
        raise api.StateError("frozen source plan or index changed its protected boundary") from exc
    if [row for row in before_rows if row[1] != state["plan_path"]] != [row for row in after_rows if row[1] != state["plan_path"]]:
        raise api.StateError("frozen source index includes unrelated work")
    allowed = api.plan_write_scope(state)
    changed = api.git_output(root, "--no-optional-locks", "diff", "--name-only", "-z", state["source_head"], "--").decode().split("\0")
    if any(path and path not in {*allowed, state["plan_path"], "docs/plan/plan.md"} for path in changed):
        raise api.StateError("frozen source changes a path outside its exact original scope")
    if api.git_output(root, "--no-optional-locks", "ls-files", "--others", "--exclude-standard", "-z"):
        raise api.StateError("frozen source has unstaged new files or unrelated untracked inputs")
    index_name = api.git_output(root, "rev-parse", "--git-path", "index").decode().strip()
    index = Path(index_name) if Path(index_name).is_absolute() else root / index_name
    before = hash_file(api, index, private=False)
    patch = api.git_output(root, "--no-optional-locks", "diff", "--no-ext-diff", "--no-textconv",
                           "--binary", "--full-index", state["source_head"], "--", *allowed)
    if (not patch or len(patch) > api.CANDIDATE_MANIFEST_MAX_BYTES
            or api.digest(patch) != classification(api, state)["target_digest"]
            or hash_file(api, index, private=False) != before
            or source_binding(api, state, root) != custody):
        raise api.StateError("frozen candidate, index or live custody differs from the classified target")
    return patch, before, custody


def read_correction(api: ModuleType, state: dict[str, Any], *, required: bool = False) -> dict[str, Any] | None:
    source, record, patch = paths(api, state)
    if not record.exists() and not record.is_symlink():
        if required:
            raise api.StateError("corrected repair lacks its immutable correction record")
        return None
    raw = api.necessity_private_read(record, api.NECESSITY_EVENT_MAX_BYTES)
    event = api.cloud_exact(api.cloud_json(raw), api.NECESSITY_EVENT_KEYS, "immutable repair validation correction")
    if (raw != api.necessity_bytes(event)
            or type(event["schema_version"]) is not int or event["schema_version"] != api.NECESSITY_SCHEMA_VERSION
            or event["event_type"] != CORRECTION_TYPE or not isinstance(event["event_id"], str)
            or not api.ID_RE.fullmatch(event["event_id"])
            or type(event["sequence"]) is not int or event["sequence"] != state["journal"]["event_count"] + 1
            or type(event["elapsed_seconds"]) not in {int, float} or event["elapsed_seconds"] != 0
            or type(event["monotonic_ns"]) is not int or event["monotonic_ns"] <= state["last_monotonic_ns"]
            or event["previous_event_digest"] != state["event_chain_digest"]
            or event["target_digest"] != classification(api, state)["target_digest"]
            or event["event_digest"] != api.canonical_digest({key: value for key, value in event.items() if key != "event_digest"})):
        raise api.StateError("repair correction changed its canonical stopped-source event binding")
    evidence = api.cloud_exact(event["evidence"], EVIDENCE_KEYS, "immutable correction evidence")
    authoritative, focused = split_declaration(api, state)
    expected = {
        "source_state_path": str(source), "source_state_digest": hash_file(api, source),
        "source_journal_digest": hash_file(api, Path(state["journal"]["path"])),
        "source_genesis_digest": state["genesis_digest"],
        "failure_digest": state["current_work"]["failure"]["event_digest"],
        "diagnosis_digest": state["current_work"]["diagnosis"]["event_digest"],
        "classification_digest": state["current_work"]["classification"]["event_digest"],
        "original_policy": state["execution_policy"],
        "repair_write_scope": classification(api, state)["evidence"]["repair_write_scope"],
        "original_validation": classification(api, state)["evidence"]["repair_validation"],
        "corrected_validation": authoritative, "focused_validation": focused,
        "candidate_patch_digest": event["target_digest"],
    }
    if any(evidence[key] != value for key, value in expected.items()):
        raise api.StateError("repair correction changed original history, scope or validation roles")
    current = api.necessity_policy("docs/agent/delegation-policy.json", api.current_head(api.repository_root()), adopted=True)
    historical_policy(api, state, current)
    published_policy(api, evidence["current_policy"], current)
    api.validate_reviewer_registry_reference(evidence["reviewer_registry"],
        api.snapshot_reviewer_registry(Path(state["reviewer_registry_path"])), exact=False)
    api.require_digest(evidence["source_index_digest"], "frozen source index")
    if evidence["source_custody_digest"] is not None:
        api.require_digest(evidence["source_custody_digest"], "frozen source task custody")
    api.cloud_text(evidence["source_checkout"], "frozen source checkout", 4096)
    saved_patch = api.necessity_private_read(patch, api.CANDIDATE_MANIFEST_MAX_BYTES)
    if api.digest(saved_patch) != event["target_digest"]:
        raise api.StateError("retained original candidate patch is missing or changed")
    return {"path": str(record), "digest": api.digest(raw), "event": event}


def create_correction(api: ModuleType, args: Any, state: dict[str, Any]) -> None:
    source, record, patch_file = paths(api, state)
    if record.exists() or record.is_symlink():
        raise api.StateError("this stopped source already has a correction; duplicate or competing creation refused")
    classification(api, state)
    authoritative, focused = split_declaration(api, state)
    current = api.necessity_policy("docs/agent/delegation-policy.json", api.current_head(api.repository_root()), adopted=True)
    historical_policy(api, state, current)
    if not api.ID_RE.fullmatch(args.event_id):
        raise api.StateError("invalid correction event identity")
    identity = Path(state["journal"]["path"] + ".records") / (api.digest(args.event_id).removeprefix("sha256:") + ".json")
    if identity.exists() or identity.is_symlink():
        raise api.StateError("correction identity was already consumed by retained history")
    api.necessity_context(state, historical=True, stopped_read=True)
    review = state["current_work"]["review"]["evidence"]
    api.necessity_resolve_manifest(review["manifest_reference"], review["manifest_digest"], state)
    root = Path(args.source_worktree)
    patch, index_digest, custody = capture_source(api, state, root)
    state_raw = api.necessity_private_read(source)
    journal_digest = hash_file(api, Path(state["journal"]["path"]))
    if api.read_state(source) != state:
        raise api.StateError("stopped source changed during correction preparation")
    registry = api.snapshot_reviewer_registry(Path(state["reviewer_registry_path"]))
    api.validate_reviewer_registry_reference(state["reviewer_registry"], registry, exact=False)
    api.validate_reviewer_registry_reference(review["registry_reference"], registry, exact=False)
    evidence = {
        "source_state_path": str(source), "source_state_digest": api.digest(state_raw),
        "source_journal_digest": journal_digest, "source_genesis_digest": state["genesis_digest"],
        "failure_digest": state["current_work"]["failure"]["event_digest"],
        "diagnosis_digest": state["current_work"]["diagnosis"]["event_digest"],
        "classification_digest": state["current_work"]["classification"]["event_digest"],
        "original_policy": state["execution_policy"], "current_policy": current,
        "repair_write_scope": classification(api, state)["evidence"]["repair_write_scope"],
        "original_validation": classification(api, state)["evidence"]["repair_validation"],
        "corrected_validation": authoritative, "focused_validation": focused,
        "reviewer_registry": api.reviewer_registry_reference(registry),
        "source_checkout": str(root), "source_custody_digest": custody,
        "source_index_digest": index_digest, "candidate_patch_digest": api.digest(patch),
    }
    event = api.necessity_new_event(state, args, CORRECTION_TYPE, api.digest(patch), evidence)
    raw = api.necessity_bytes(event)
    if len(raw) > api.NECESSITY_EVENT_MAX_BYTES:
        raise api.StateError("individual correction evidence exceeds its bounded record size")
    if patch_file.exists() or patch_file.is_symlink():
        if api.necessity_private_read(patch_file, api.CANDIDATE_MANIFEST_MAX_BYTES) != patch:
            raise api.StateError("incomplete correction patch belongs to another source or target")
    else:
        api.atomic_write_private_bytes(patch_file, patch, create_new=True)
    # An orphan patch has no authority. Only the unchanged same-source operation
    # can recover it; the correction record is the exclusive publication point.
    if (api.necessity_private_read(source) != state_raw
            or hash_file(api, Path(state["journal"]["path"])) != journal_digest
            or capture_source(api, state, root) != (patch, index_digest, custody)
            or api.necessity_pointer(api.repository_root())["genesis_digest"] != state["genesis_digest"]):
        raise api.StateError("source history, candidate, custody or pointer changed before correction publication")
    api.atomic_write_private_bytes(record, raw, create_new=True)
    result = read_correction(api, state, required=True)
    print(api.json.dumps({"record_type": CORRECTION_TYPE, "path": result["path"],
        "digest": result["digest"], "source_state": "repair_required", "authority": "separate_repair_only",
        "repair_validation": authoritative, "focused_validation": focused}, sort_keys=True))


def verify_reference(api: ModuleType, reference: Any, source: dict[str, Any]) -> dict[str, Any]:
    api.cloud_exact(reference, {"path", "digest"}, "retained repair correction reference")
    result = read_correction(api, source, required=True)
    if reference != {key: result[key] for key in ("path", "digest")}:
        raise api.StateError("retained repair transition changed its immutable correction")
    return result


def effective(api: ModuleType, source: dict[str, Any]) -> tuple[list[str], list[str] | None, dict[str, Any] | None]:
    result = read_correction(api, source)
    if result is None:
        return classification(api, source)["evidence"]["repair_validation"], None, None
    evidence = result["event"]["evidence"]
    return evidence["corrected_validation"], evidence["focused_validation"], {key: result[key] for key in ("path", "digest")}


def verify_transition(api: ModuleType, transition: dict[str, Any], source: dict[str, Any], child: dict[str, Any]) -> None:
    reference = transition.get(CORRECTION_TYPE)
    if reference is None:
        if CORRECTION_TYPE in transition:
            raise api.StateError("changed controller policy has no explicit corrected-repair transition")
        value = classification(api, source)
        if (child.get("schema_version") != api.NECESSITY_SCHEMA_VERSION
                or child.get("plan_path") == source["plan_path"]
                or transition != {
                    "kind": "independent_repair",
                    "source_genesis_digest": source["genesis_digest"],
                    "classification_digest": value["event_digest"],
                }):
            raise api.StateError("maintenance pin transition requires the exact distinct classified repair")
        if any(path.exists() or path.is_symlink() for path in paths(api, source)[1:]):
            raise api.StateError("independent repair omits immutable diagnostic correction evidence")
        evidence = value["evidence"]
        check_authoritative(api, evidence["repair_validation"])
        root = api.repository_root()
        current = api.necessity_policy(
            "docs/agent/delegation-policy.json", api.current_head(root), adopted=True,
        )
        # Authenticate both retained publications; continuity is not adoption.
        historical_policy(api, child, current)
        historical_policy(api, source, child["execution_policy"])
        if (source["execution_policy"]["value"]["controller_adoption_commit"]
                == child["execution_policy"]["value"]["controller_adoption_commit"]):
            raise api.StateError("pin continuity requires a changed controller adoption")
        original = api.git_output(root, "show", f"{child['source_head']}:{child['plan_path']}")
        if api.digest(original) != child["plan_digest"]:
            raise api.StateError("independent repair's admitted plan differs from its bound digest")
        if (api.plan_write_scope(child) != evidence["repair_write_scope"]
                or api.plan_list_field(child, "validation") != evidence["repair_validation"]):
            raise api.StateError("maintenance pin transition changed classified repair scope or validation")
        return
    result = verify_reference(api, reference, source)
    if (transition.get("source_genesis_digest") != source["genesis_digest"]
            or transition.get("classification_digest") != source["current_work"]["classification"]["event_digest"]):
        raise api.StateError("corrected repair transition changed source classification or adopted policy")
    published_policy(api, result["event"]["evidence"]["current_policy"], child["execution_policy"])


def verify_resume_reference(api: ModuleType, transition: dict[str, Any]) -> None:
    reference = api.cloud_exact(transition[CORRECTION_TYPE], {"path", "digest"}, "resumed correction reference")
    path = api.cloud_text(reference["path"], "resumed correction path", 4096)
    suffix = ".repair-validation-correction.json"
    if not path.endswith(suffix):
        raise api.StateError("resumed correction has no canonical source-state location")
    source = api.read_state(api.necessity_private_destination(path.removesuffix(suffix), "resumed stopped source"))
    verify_reference(api, reference, source)
    expected = {"source_genesis_digest": source["genesis_digest"],
        "failure_digest": source["current_work"]["failure"]["event_digest"],
        "diagnosis_digest": source["current_work"]["diagnosis"]["event_digest"],
        "classification_digest": source["current_work"]["classification"]["event_digest"]}
    if any(transition.get(key) != value for key, value in expected.items()):
        raise api.StateError("resumed correction changed its exact stopped failure")


def stopped_context(api: ModuleType, state: dict[str, Any], *, target: bool) -> str:
    """Verify stopped requirements without treating an installation as its target."""
    classification(api, state)
    root = api.repository_root()
    module = api.necessity_reconstruction_module()
    original = api.git_output(root, "show", f"{state['source_head']}:{state['plan_path']}").decode()
    live_path = root / state["plan_path"]
    api.reject_symlink_ancestors(live_path, include_target=True)
    live = live_path.read_text()
    before, after = module.parse_manifest(original), module.parse_manifest(live)
    old_predecessors, new_predecessors = module.items(before, "predecessor_plans"), module.items(after, "predecessor_plans")
    if new_predecessors != old_predecessors:
        if len(new_predecessors) != len(old_predecessors) + 1 or new_predecessors[:-1] != old_predecessors:
            raise api.StateError("stopped source changed its repair prerequisite boundary")
        api.necessity_repair_source(state, new_predecessors[-1], checked=module.scalar(after, "status") == "in_progress")
    else:
        try:
            _validate_stopped_plan(module, original, live, "retained stopped repair source")
        except module.RestructureError as exc:
            raise api.StateError("stopped source changed its protected requirements") from exc
    rows = module.parse_active_index(api.necessity_published("docs/plan/plan.md").decode())
    own = [row for row in rows if row[1] == state["plan_path"]]
    if len(own) != 1 or own[0][2] != module.scalar(after, "status"):
        raise api.StateError("stopped source lifecycle is contradictory")
    result = read_correction(api, state)
    if target and result is None:
        raise api.StateError("stopped target needs its adopted immutable validation correction first")
    return result["event"]["target_digest"] if target else ""
