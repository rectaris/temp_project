#!/usr/bin/env python3
"""Maintain historical and prospective parent-owned plan execution state."""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import importlib.util
import itertools
import json
import math
import os
import re
import secrets
import shlex
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import ModuleType
from typing import Any



def _adopted_core_differs(core_path: Path) -> bool:
    """Whether the filesystem core differs from the adopted controller bytes.

    Callers that execute this wrapper from the adoption pin (for example
    manage-task-worktrees.py and restructure-plan.py) authenticate the
    wrapper's Git bytes before running them, and executing the wrapper
    immediately loads the adjacent core. When this checkout's wrapper is
    byte-identical to the adopted one, the core must be identical to the
    adopted core too, so a modified core cannot run before
    necessity_verify_control gets a chance to check it. Contexts without
    an adoption pin, with a pin that predates the extraction, or with a
    candidate wrapper that differs from the pin keep the previous
    behaviour; necessity_verify_control remains the gate there.
    """
    try:
        wrapper = Path(__file__)
        completed = subprocess.run(
            ["git", "-C", str(wrapper.parent), "rev-parse", "--show-toplevel"],
            check=False, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if completed.returncode != 0:
            return False
        root = Path(completed.stdout.decode("utf-8", "strict").strip()).resolve()
        policy = json.loads(
            (root / "docs" / "agent" / "delegation-policy.json").read_text(encoding="utf-8"))
        if not isinstance(policy, dict):
            return False
        pin = policy.get("controller_adoption_commit")
        if not isinstance(pin, str) or re.fullmatch(r"[0-9a-f]{40}", pin) is None:
            return False

        def adopted_blob(relative: str) -> bytes | None:
            shown = subprocess.run(
                ["git", "-C", str(root), "show", f"{pin}:{relative}"],
                check=False, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            return shown.stdout if shown.returncode == 0 else None

        adopted_core = adopted_blob(core_path.resolve().relative_to(root).as_posix())
        if adopted_core is None:
            return False
        adopted_wrapper = adopted_blob(wrapper.resolve().relative_to(root).as_posix())
        if adopted_wrapper is None or wrapper.read_bytes() != adopted_wrapper:
            return False
        return core_path.read_bytes() != adopted_core
    except Exception:
        return False


def _load_execution_state_core() -> ModuleType:
    """Load the plan-independent execution state core (stage D-2, Issue #136).

    The necessity state, acceptance, reviewer-registry and lineage machinery
    lives in execution-state-core.py, shared with native review, PR review
    repair and the hooks. This controller keeps the plan-side CLI surface
    and re-exports the core names, so existing callers that load this file
    as a module keep working unchanged.
    """
    path = Path(__file__).with_name("execution-state-core.py")
    if _adopted_core_differs(path):
        raise RuntimeError("execution state core differs from the adopted controller bytes")
    # Execute the exact source bytes read here instead of going through
    # the spec loader: a __pycache__ entry whose timestamp and size match
    # the source would otherwise make exec_module run cached bytecode
    # rather than the bytes the adoption check just verified
    # (dont_write_bytecode prevents cache writes, not cache reads). This
    # also preserves the previous boundary, where the combined controller
    # was always executed from its verified Git bytes.
    raw = path.read_bytes()
    module = ModuleType("execution_state_core")
    module.__file__ = str(path)
    module.__package__ = ""
    sys.modules[module.__name__] = module
    # The core is loaded at import time, before dispatch can set its usual
    # bytecode guards; a __pycache__ directory beside the controller would
    # otherwise appear as an undeclared new file in staged-tree checks.
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        exec(compile(raw, str(path), "exec"), module.__dict__)
    finally:
        sys.dont_write_bytecode = previous
    return module


_EXECUTION_STATE_CORE = _load_execution_state_core()
annotations = _EXECUTION_STATE_CORE.annotations
argparse = _EXECUTION_STATE_CORE.argparse
contextlib = _EXECUTION_STATE_CORE.contextlib
fcntl = _EXECUTION_STATE_CORE.fcntl
hashlib = _EXECUTION_STATE_CORE.hashlib
importlib = _EXECUTION_STATE_CORE.importlib
itertools = _EXECUTION_STATE_CORE.itertools
json = _EXECUTION_STATE_CORE.json
math = _EXECUTION_STATE_CORE.math
os = _EXECUTION_STATE_CORE.os
re = _EXECUTION_STATE_CORE.re
secrets = _EXECUTION_STATE_CORE.secrets
shlex = _EXECUTION_STATE_CORE.shlex
stat = _EXECUTION_STATE_CORE.stat
subprocess = _EXECUTION_STATE_CORE.subprocess
sys = _EXECUTION_STATE_CORE.sys
tempfile = _EXECUTION_STATE_CORE.tempfile
time = _EXECUTION_STATE_CORE.time
Path = _EXECUTION_STATE_CORE.Path
ModuleType = _EXECUTION_STATE_CORE.ModuleType
Any = _EXECUTION_STATE_CORE.Any
SCHEMA_VERSION = _EXECUTION_STATE_CORE.SCHEMA_VERSION
NECESSITY_SCHEMA_VERSION = _EXECUTION_STATE_CORE.NECESSITY_SCHEMA_VERSION
NECESSITY_POLICY_VERSION = _EXECUTION_STATE_CORE.NECESSITY_POLICY_VERSION
NECESSITY_EVENT_MAX_BYTES = _EXECUTION_STATE_CORE.NECESSITY_EVENT_MAX_BYTES
NECESSITY_RECORD_TYPES = _EXECUTION_STATE_CORE.NECESSITY_RECORD_TYPES
MAX_BYTES = _EXECUTION_STATE_CORE.MAX_BYTES
EXECUTION_STATE_MAX_BYTES = _EXECUTION_STATE_CORE.EXECUTION_STATE_MAX_BYTES
CANDIDATE_MANIFEST_MAX_BYTES = _EXECUTION_STATE_CORE.CANDIDATE_MANIFEST_MAX_BYTES
NATIVE_STDOUT_MAX_BYTES = _EXECUTION_STATE_CORE.NATIVE_STDOUT_MAX_BYTES
NATIVE_STDERR_MAX_BYTES = _EXECUTION_STATE_CORE.NATIVE_STDERR_MAX_BYTES
RESOURCE_EVIDENCE_MAX_BYTES = _EXECUTION_STATE_CORE.RESOURCE_EVIDENCE_MAX_BYTES
MAX_EVENTS = _EXECUTION_STATE_CORE.MAX_EVENTS
MAX_MIGRATION_COMPATIBILITY_EVENTS = _EXECUTION_STATE_CORE.MAX_MIGRATION_COMPATIBILITY_EVENTS
INDEPENDENT_REVIEW_LIMIT = _EXECUTION_STATE_CORE.INDEPENDENT_REVIEW_LIMIT
MAX_CORRECTIONS = _EXECUTION_STATE_CORE.MAX_CORRECTIONS
MAX_PARENT_REMEDIATIONS = _EXECUTION_STATE_CORE.MAX_PARENT_REMEDIATIONS
MAX_DIAGNOSIS_ATTEMPTS = _EXECUTION_STATE_CORE.MAX_DIAGNOSIS_ATTEMPTS
REVIEW_RECEIPT_SCHEMA_VERSION = _EXECUTION_STATE_CORE.REVIEW_RECEIPT_SCHEMA_VERSION
REVIEWER_REGISTRY_SCHEMA_VERSION = _EXECUTION_STATE_CORE.REVIEWER_REGISTRY_SCHEMA_VERSION
CONTINUATION_REGISTRY_SCHEMA_VERSION = _EXECUTION_STATE_CORE.CONTINUATION_REGISTRY_SCHEMA_VERSION
ADVERSARIAL_PREFLIGHT_SCHEMA_VERSION = _EXECUTION_STATE_CORE.ADVERSARIAL_PREFLIGHT_SCHEMA_VERSION
MAX_REGISTRY_RECORD_BYTES = _EXECUTION_STATE_CORE.MAX_REGISTRY_RECORD_BYTES
MAX_CONTINUATION_EPOCH = _EXECUTION_STATE_CORE.MAX_CONTINUATION_EPOCH
MAX_CUMULATIVE_REVIEWS = _EXECUTION_STATE_CORE.MAX_CUMULATIVE_REVIEWS
OWNER_RESOLUTION_EPOCH = _EXECUTION_STATE_CORE.OWNER_RESOLUTION_EPOCH
OWNER_RESOLUTION_EPOCH_SCHEMA_VERSION = _EXECUTION_STATE_CORE.OWNER_RESOLUTION_EPOCH_SCHEMA_VERSION
OWNER_ACCEPTANCE_SCHEMA_VERSION = _EXECUTION_STATE_CORE.OWNER_ACCEPTANCE_SCHEMA_VERSION
MAX_OWNER_RESOLUTION_PATHS = _EXECUTION_STATE_CORE.MAX_OWNER_RESOLUTION_PATHS
MAX_OWNER_RESOLUTION_TEXT_BYTES = _EXECUTION_STATE_CORE.MAX_OWNER_RESOLUTION_TEXT_BYTES
PLACEHOLDER_AUTHORIZATIONS = _EXECUTION_STATE_CORE.PLACEHOLDER_AUTHORIZATIONS
ID_RE = _EXECUTION_STATE_CORE.ID_RE
PLAN_RE = _EXECUTION_STATE_CORE.PLAN_RE
BACKLOG_RE = _EXECUTION_STATE_CORE.BACKLOG_RE
DIGEST_RE = _EXECUTION_STATE_CORE.DIGEST_RE
REASON_CODES = _EXECUTION_STATE_CORE.REASON_CODES
REPAIR_REASON_CODES = _EXECUTION_STATE_CORE.REPAIR_REASON_CODES
DESCOPE_REASON_CODES = _EXECUTION_STATE_CORE.DESCOPE_REASON_CODES
DESCOPE_PENDING_REASON_CODES = _EXECUTION_STATE_CORE.DESCOPE_PENDING_REASON_CODES
REVIEW_REASON_CODES = _EXECUTION_STATE_CORE.REVIEW_REASON_CODES
IMPLEMENTATION_REVIEW_REASON_CODES = _EXECUTION_STATE_CORE.IMPLEMENTATION_REVIEW_REASON_CODES
BOUNDARY_REVIEW_REASON_CODES = _EXECUTION_STATE_CORE.BOUNDARY_REVIEW_REASON_CODES
DESIGN_REVIEW_REASON_CODES = _EXECUTION_STATE_CORE.DESIGN_REVIEW_REASON_CODES
IMPLEMENTATION_FINDING_BUDGET = _EXECUTION_STATE_CORE.IMPLEMENTATION_FINDING_BUDGET
BOUNDARY_FINDING_BUDGET = _EXECUTION_STATE_CORE.BOUNDARY_FINDING_BUDGET
MODES = _EXECUTION_STATE_CORE.MODES
ATTEMPT_KINDS = _EXECUTION_STATE_CORE.ATTEMPT_KINDS
REVIEW_OUTCOMES = _EXECUTION_STATE_CORE.REVIEW_OUTCOMES
EVENT_TYPES = _EXECUTION_STATE_CORE.EVENT_TYPES
EXACT_KEYS = _EXECUTION_STATE_CORE.EXACT_KEYS
EVENT_KEYS = _EXECUTION_STATE_CORE.EVENT_KEYS
PRE_REVIEW_TARGET_EVENT_KEYS = _EXECUTION_STATE_CORE.PRE_REVIEW_TARGET_EVENT_KEYS
PRE_SUCCESSOR_GENESIS_EVENT_KEYS = _EXECUTION_STATE_CORE.PRE_SUCCESSOR_GENESIS_EVENT_KEYS
LEGACY_EVENT_KEYS = _EXECUTION_STATE_CORE.LEGACY_EVENT_KEYS
DIAGNOSIS_EVENT_KEYS = _EXECUTION_STATE_CORE.DIAGNOSIS_EVENT_KEYS
PRE_REVIEW_TARGET_DIAGNOSIS_EVENT_KEYS = _EXECUTION_STATE_CORE.PRE_REVIEW_TARGET_DIAGNOSIS_EVENT_KEYS
PRE_SUCCESSOR_GENESIS_DIAGNOSIS_EVENT_KEYS = _EXECUTION_STATE_CORE.PRE_SUCCESSOR_GENESIS_DIAGNOSIS_EVENT_KEYS
LEGACY_DIAGNOSIS_EVENT_KEYS = _EXECUTION_STATE_CORE.LEGACY_DIAGNOSIS_EVENT_KEYS
DESCOPE_EVENT_KEYS = _EXECUTION_STATE_CORE.DESCOPE_EVENT_KEYS
EPOCH_EVENT_KEYS = _EXECUTION_STATE_CORE.EPOCH_EVENT_KEYS
PREFLIGHT_EVENT_KEYS = _EXECUTION_STATE_CORE.PREFLIGHT_EVENT_KEYS
REVIEW_EVENT_KEYS = _EXECUTION_STATE_CORE.REVIEW_EVENT_KEYS
REVIEW_ROUTE_EVENT_KEYS = _EXECUTION_STATE_CORE.REVIEW_ROUTE_EVENT_KEYS
OWNER_ACCEPTANCE_EVENT_KEYS = _EXECUTION_STATE_CORE.OWNER_ACCEPTANCE_EVENT_KEYS
REVIEW_ROUTE_EVIDENCE_KEYS = _EXECUTION_STATE_CORE.REVIEW_ROUTE_EVIDENCE_KEYS
EXECUTION_EPOCH_KEYS = _EXECUTION_STATE_CORE.EXECUTION_EPOCH_KEYS
FINAL_CONTINUATION_FIELDS = _EXECUTION_STATE_CORE.FINAL_CONTINUATION_FIELDS
OWNER_RESOLUTION_FIELDS = _EXECUTION_STATE_CORE.OWNER_RESOLUTION_FIELDS
OWNER_ACCEPTANCE_KEYS = _EXECUTION_STATE_CORE.OWNER_ACCEPTANCE_KEYS
PREFLIGHT_EVIDENCE_KEYS = _EXECUTION_STATE_CORE.PREFLIGHT_EVIDENCE_KEYS
PREFLIGHT_CASE_KEYS = _EXECUTION_STATE_CORE.PREFLIGHT_CASE_KEYS
CONTINUATION_REGISTRY_HEADER_KEYS = _EXECUTION_STATE_CORE.CONTINUATION_REGISTRY_HEADER_KEYS
CONTINUATION_REGISTRY_EVENT_KEYS = _EXECUTION_STATE_CORE.CONTINUATION_REGISTRY_EVENT_KEYS
REPAIR_CLASSIFICATION_KEYS = _EXECUTION_STATE_CORE.REPAIR_CLASSIFICATION_KEYS
DESCOPE_CLASSIFICATION_KEYS = _EXECUTION_STATE_CORE.DESCOPE_CLASSIFICATION_KEYS
FAILURE_EVIDENCE_KEYS = _EXECUTION_STATE_CORE.FAILURE_EVIDENCE_KEYS
DIAGNOSIS_EVIDENCE_KEYS = _EXECUTION_STATE_CORE.DIAGNOSIS_EVIDENCE_KEYS
DIAGNOSIS_RESULTS = _EXECUTION_STATE_CORE.DIAGNOSIS_RESULTS
RESOURCE_METRICS = _EXECUTION_STATE_CORE.RESOURCE_METRICS
RESOURCE_EVIDENCE_SOURCES = _EXECUTION_STATE_CORE.RESOURCE_EVIDENCE_SOURCES
REVIEW_VERDICT_PREFIX = _EXECUTION_STATE_CORE.REVIEW_VERDICT_PREFIX
REVIEW_VERDICT_SEVERITIES = _EXECUTION_STATE_CORE.REVIEW_VERDICT_SEVERITIES
TRUNCATED_CONTENT_KEYS = _EXECUTION_STATE_CORE.TRUNCATED_CONTENT_KEYS
TRUNCATED_CONTENT_HEAD_LENGTH = _EXECUTION_STATE_CORE.TRUNCATED_CONTENT_HEAD_LENGTH
REVIEW_VERDICT_INSTRUCTIONS = _EXECUTION_STATE_CORE.REVIEW_VERDICT_INSTRUCTIONS
REVIEWER_REGISTRY_REFERENCE_KEYS = _EXECUTION_STATE_CORE.REVIEWER_REGISTRY_REFERENCE_KEYS
REVIEWER_REGISTRY_HEADER_KEYS = _EXECUTION_STATE_CORE.REVIEWER_REGISTRY_HEADER_KEYS
MAINTENANCE_REVIEW_REGISTRY_EVENT_KEYS = _EXECUTION_STATE_CORE.MAINTENANCE_REVIEW_REGISTRY_EVENT_KEYS
REVIEWER_REGISTRY_EVENT_KEYS = _EXECUTION_STATE_CORE.REVIEWER_REGISTRY_EVENT_KEYS
REVIEW_RECEIPT_KEYS = _EXECUTION_STATE_CORE.REVIEW_RECEIPT_KEYS
StateError = _EXECUTION_STATE_CORE.StateError
_WORKTREE_GUARD_MODULE = _EXECUTION_STATE_CORE._WORKTREE_GUARD_MODULE
CLOUD_STATE_KEYS = _EXECUTION_STATE_CORE.CLOUD_STATE_KEYS
CLOUD_EVENT_KEYS = _EXECUTION_STATE_CORE.CLOUD_EVENT_KEYS
CLOUD_REVIEW_EVENT_KEYS = _EXECUTION_STATE_CORE.CLOUD_REVIEW_EVENT_KEYS
CLOUD_RECEIPT_KEYS = _EXECUTION_STATE_CORE.CLOUD_RECEIPT_KEYS
CLOUD_GUARANTEES = _EXECUTION_STATE_CORE.CLOUD_GUARANTEES
CLOUD_OWNER_KEYS = _EXECUTION_STATE_CORE.CLOUD_OWNER_KEYS
CLOUD_RESERVATION_KEYS = _EXECUTION_STATE_CORE.CLOUD_RESERVATION_KEYS
CLOUD_REQUEST_KEYS = _EXECUTION_STATE_CORE.CLOUD_REQUEST_KEYS
CONTINUATION_ADDITION_EVENT_KEYS = _EXECUTION_STATE_CORE.CONTINUATION_ADDITION_EVENT_KEYS
CLOUD_ADDITION_KEYS = _EXECUTION_STATE_CORE.CLOUD_ADDITION_KEYS
CLOUD_ADDITION_PRODUCT_PATHS = _EXECUTION_STATE_CORE.CLOUD_ADDITION_PRODUCT_PATHS
cloud_addition = _EXECUTION_STATE_CORE.cloud_addition
execution_binding = _EXECUTION_STATE_CORE.execution_binding
execution_value = _EXECUTION_STATE_CORE.execution_value
binding_view = _EXECUTION_STATE_CORE.binding_view
addition_private_bytes = _EXECUTION_STATE_CORE.addition_private_bytes
validate_addition_approval = _EXECUTION_STATE_CORE.validate_addition_approval
validate_addition_event = _EXECUTION_STATE_CORE.validate_addition_event
require_addition_files = _EXECUTION_STATE_CORE.require_addition_files
require_addition_file_identities = _EXECUTION_STATE_CORE.require_addition_file_identities
validate_cloud_ordinary_correction = _EXECUTION_STATE_CORE.validate_cloud_ordinary_correction
review_mode = _EXECUTION_STATE_CORE.review_mode
cloud_exact = _EXECUTION_STATE_CORE.cloud_exact
cloud_text = _EXECUTION_STATE_CORE.cloud_text
cloud_json = _EXECUTION_STATE_CORE.cloud_json
cloud_repository_digest = _EXECUTION_STATE_CORE.cloud_repository_digest
validate_cloud_owner = _EXECUTION_STATE_CORE.validate_cloud_owner
cloud_usage = _EXECUTION_STATE_CORE.cloud_usage
cloud_reservation = _EXECUTION_STATE_CORE.cloud_reservation
require_cloud_results_published = _EXECUTION_STATE_CORE.require_cloud_results_published
validate_cloud_receipt = _EXECUTION_STATE_CORE.validate_cloud_receipt
require_receipt_mode = _EXECUTION_STATE_CORE.require_receipt_mode
cloud_receipt_bytes = _EXECUTION_STATE_CORE.cloud_receipt_bytes
validate_cloud_events = _EXECUTION_STATE_CORE.validate_cloud_events
validate_cloud_validation = _EXECUTION_STATE_CORE.validate_cloud_validation
require_cloud_review_reservations_closed = _EXECUTION_STATE_CORE.require_cloud_review_reservations_closed
cloud_registry_event_valid = _EXECUTION_STATE_CORE.cloud_registry_event_valid
cloud_task_key = _EXECUTION_STATE_CORE.cloud_task_key
require_cloud_registry_binding = _EXECUTION_STATE_CORE.require_cloud_registry_binding
sanitized_git_environment = _EXECUTION_STATE_CORE.sanitized_git_environment
digest = _EXECUTION_STATE_CORE.digest
file_digest = _EXECUTION_STATE_CORE.file_digest
load_worktree_guard_module = _EXECUTION_STATE_CORE.load_worktree_guard_module
lifecycle_identity_digest = _EXECUTION_STATE_CORE.lifecycle_identity_digest
parent_direct_lifecycle_bytes = _EXECUTION_STATE_CORE.parent_direct_lifecycle_bytes
reject_symlink_ancestors = _EXECUTION_STATE_CORE.reject_symlink_ancestors
repository_root = _EXECUTION_STATE_CORE.repository_root
git_output = _EXECUTION_STATE_CORE.git_output
current_head = _EXECUTION_STATE_CORE.current_head
canonical_digest = _EXECUTION_STATE_CORE.canonical_digest
resource_observations_from_manifest = _EXECUTION_STATE_CORE.resource_observations_from_manifest
source_session_digests = _EXECUTION_STATE_CORE.source_session_digests
read_bound_resource_evidence = _EXECUTION_STATE_CORE.read_bound_resource_evidence
validate_resource_identity_evidence = _EXECUTION_STATE_CORE.validate_resource_identity_evidence
review_turn_zero_from_manifest = _EXECUTION_STATE_CORE.review_turn_zero_from_manifest
parse_review_verdict_line = _EXECUTION_STATE_CORE.parse_review_verdict_line
review_message_text = _EXECUTION_STATE_CORE.review_message_text
review_verdict_from_manifest = _EXECUTION_STATE_CORE.review_verdict_from_manifest
validate_resource_observations = _EXECUTION_STATE_CORE.validate_resource_observations
validate_review_receipt = _EXECUTION_STATE_CORE.validate_review_receipt
state_genesis_digest = _EXECUTION_STATE_CORE.state_genesis_digest
require_outside_repository = _EXECUTION_STATE_CORE.require_outside_repository
require_digest = _EXECUTION_STATE_CORE.require_digest
open_read = _EXECUTION_STATE_CORE.open_read
read_external_artifact = _EXECUTION_STATE_CORE.read_external_artifact
read_bounded_json = _EXECUTION_STATE_CORE.read_bounded_json
classify_repair = _EXECUTION_STATE_CORE.classify_repair
validate_repair_classification = _EXECUTION_STATE_CORE.validate_repair_classification
classify_descope = _EXECUTION_STATE_CORE.classify_descope
validate_descope_classification = _EXECUTION_STATE_CORE.validate_descope_classification
authoritative_failure_event = _EXECUTION_STATE_CORE.authoritative_failure_event
validate_diagnosis_evidence = _EXECUTION_STATE_CORE.validate_diagnosis_evidence
validate_event_budget = _EXECUTION_STATE_CORE.validate_event_budget
execution_epoch = _EXECUTION_STATE_CORE.execution_epoch
require_bounded_owner_text = _EXECUTION_STATE_CORE.require_bounded_owner_text
validate_owner_resolution_paths = _EXECUTION_STATE_CORE.validate_owner_resolution_paths
latest_formal_review = _EXECUTION_STATE_CORE.latest_formal_review
validate_owner_acceptance_shape = _EXECUTION_STATE_CORE.validate_owner_acceptance_shape
validate_execution_epoch = _EXECUTION_STATE_CORE.validate_execution_epoch
validate_preflight_evidence = _EXECUTION_STATE_CORE.validate_preflight_evidence
review_route_probe_packet = _EXECUTION_STATE_CORE.review_route_probe_packet
validate_review_route_evidence = _EXECUTION_STATE_CORE.validate_review_route_evidence
validate_state = _EXECUTION_STATE_CORE.validate_state
derive_summary = _EXECUTION_STATE_CORE.derive_summary
read_state = _EXECUTION_STATE_CORE.read_state
read_state_with_digest = _EXECUTION_STATE_CORE.read_state_with_digest
require_predecessor_ancestry = _EXECUTION_STATE_CORE.require_predecessor_ancestry
atomic_write_private_bytes = _EXECUTION_STATE_CORE.atomic_write_private_bytes
with_lock = _EXECUTION_STATE_CORE.with_lock
reviewer_registry_path_digest = _EXECUTION_STATE_CORE.reviewer_registry_path_digest
canonical_registry_record = _EXECUTION_STATE_CORE.canonical_registry_record
initialize_reviewer_registry = _EXECUTION_STATE_CORE.initialize_reviewer_registry
continuation_registry_path_digest = _EXECUTION_STATE_CORE.continuation_registry_path_digest
continuation_state_path_digest = _EXECUTION_STATE_CORE.continuation_state_path_digest
read_continuation_registry = _EXECUTION_STATE_CORE.read_continuation_registry
read_reviewer_registry = _EXECUTION_STATE_CORE.read_reviewer_registry
reviewer_registry_reference = _EXECUTION_STATE_CORE.reviewer_registry_reference
validate_reviewer_registry_reference_shape = _EXECUTION_STATE_CORE.validate_reviewer_registry_reference_shape
validate_reviewer_registry_reference = _EXECUTION_STATE_CORE.validate_reviewer_registry_reference
snapshot_reviewer_registry = _EXECUTION_STATE_CORE.snapshot_reviewer_registry
admit_reviewer_session = _EXECUTION_STATE_CORE.admit_reviewer_session
admit_maintenance_reviewer_session = _EXECUTION_STATE_CORE.admit_maintenance_reviewer_session
_admit_maintenance_reviewer_session_locked = _EXECUTION_STATE_CORE._admit_maintenance_reviewer_session_locked
initial_state = _EXECUTION_STATE_CORE.initial_state
reject_unassigned_verification = _EXECUTION_STATE_CORE.reject_unassigned_verification
plan_list_field = _EXECUTION_STATE_CORE.plan_list_field
plan_write_scope = _EXECUTION_STATE_CORE.plan_write_scope
applicable_specification_digests = _EXECUTION_STATE_CORE.applicable_specification_digests
resolve_specification_path = _EXECUTION_STATE_CORE.resolve_specification_path
review_candidate_identity_digest = _EXECUTION_STATE_CORE.review_candidate_identity_digest
review_route_manifest_digest = _EXECUTION_STATE_CORE.review_route_manifest_digest
recorded_lifecycle_path = _EXECUTION_STATE_CORE.recorded_lifecycle_path
resolve_lifecycle_path = _EXECUTION_STATE_CORE.resolve_lifecycle_path
NECESSITY_POLICY_KEYS = _EXECUTION_STATE_CORE.NECESSITY_POLICY_KEYS
NECESSITY_SAFETY = _EXECUTION_STATE_CORE.NECESSITY_SAFETY
NECESSITY_WORK_KEYS = _EXECUTION_STATE_CORE.NECESSITY_WORK_KEYS
NECESSITY_COUNTERS = _EXECUTION_STATE_CORE.NECESSITY_COUNTERS
NECESSITY_IDENTITY_KEYS = _EXECUTION_STATE_CORE.NECESSITY_IDENTITY_KEYS
NECESSITY_EVENT_KEYS = _EXECUTION_STATE_CORE.NECESSITY_EVENT_KEYS
NECESSITY_REPLAN_EVENTS = _EXECUTION_STATE_CORE.NECESSITY_REPLAN_EVENTS
NECESSITY_ALLOWED_EVENTS = _EXECUTION_STATE_CORE.NECESSITY_ALLOWED_EVENTS
RETIREMENT_EVENT_KIND = _EXECUTION_STATE_CORE.RETIREMENT_EVENT_KIND
RETIREMENT_TRANSITION_KIND = _EXECUTION_STATE_CORE.RETIREMENT_TRANSITION_KIND
RETIREMENT_RULES_ID = _EXECUTION_STATE_CORE.RETIREMENT_RULES_ID
RETIREMENT_INSTRUCTION_TYPE = _EXECUTION_STATE_CORE.RETIREMENT_INSTRUCTION_TYPE
ADVANCEMENT_DIGEST_VERSION = _EXECUTION_STATE_CORE.ADVANCEMENT_DIGEST_VERSION
ADVANCEMENT_INSTRUCTION_TYPE = _EXECUTION_STATE_CORE.ADVANCEMENT_INSTRUCTION_TYPE
NECESSITY_ADVANCEMENT_INSTRUCTION_KEYS = _EXECUTION_STATE_CORE.NECESSITY_ADVANCEMENT_INSTRUCTION_KEYS
RETIREMENT_EVIDENCE_KEYS = _EXECUTION_STATE_CORE.RETIREMENT_EVIDENCE_KEYS
RETIREMENT_ELIGIBILITY_KEYS = _EXECUTION_STATE_CORE.RETIREMENT_ELIGIBILITY_KEYS
RETIREMENT_BENIGN_EVENT_KINDS = _EXECUTION_STATE_CORE.RETIREMENT_BENIGN_EVENT_KINDS
RETIREMENT_LIFECYCLE_REQUIRED_COMMANDS = _EXECUTION_STATE_CORE.RETIREMENT_LIFECYCLE_REQUIRED_COMMANDS
necessity_private_read = _EXECUTION_STATE_CORE.necessity_private_read
necessity_bytes = _EXECUTION_STATE_CORE.necessity_bytes
necessity_common_identity = _EXECUTION_STATE_CORE.necessity_common_identity
necessity_index = _EXECUTION_STATE_CORE.necessity_index
necessity_private_destination = _EXECUTION_STATE_CORE.necessity_private_destination
necessity_pointer = _EXECUTION_STATE_CORE.necessity_pointer
necessity_policy = _EXECUTION_STATE_CORE.necessity_policy
necessity_control_paths = _EXECUTION_STATE_CORE.necessity_control_paths
necessity_published_module = _EXECUTION_STATE_CORE.necessity_published_module
necessity_repair_validation = _EXECUTION_STATE_CORE.necessity_repair_validation
necessity_reconstruction_module = _EXECUTION_STATE_CORE.necessity_reconstruction_module
necessity_task_plan_identity = _EXECUTION_STATE_CORE.necessity_task_plan_identity
necessity_task_binding = _EXECUTION_STATE_CORE.necessity_task_binding
necessity_active_rows = _EXECUTION_STATE_CORE.necessity_active_rows
necessity_lifecycle_paths = _EXECUTION_STATE_CORE.necessity_lifecycle_paths
necessity_verify_control = _EXECUTION_STATE_CORE.necessity_verify_control
necessity_manifest_checker = _EXECUTION_STATE_CORE.necessity_manifest_checker
necessity_retained_binding = _EXECUTION_STATE_CORE.necessity_retained_binding
necessity_context = _EXECUTION_STATE_CORE.necessity_context
necessity_initial_work = _EXECUTION_STATE_CORE.necessity_initial_work
necessity_accepted_history = _EXECUTION_STATE_CORE.necessity_accepted_history
validate_retirement_reference = _EXECUTION_STATE_CORE.validate_retirement_reference
necessity_projection = _EXECUTION_STATE_CORE.necessity_projection
necessity_inherited_correspondence_digest = _EXECUTION_STATE_CORE.necessity_inherited_correspondence_digest
necessity_retirement_eligibility = _EXECUTION_STATE_CORE.necessity_retirement_eligibility
necessity_fold_retirement = _EXECUTION_STATE_CORE.necessity_fold_retirement
necessity_fold = _EXECUTION_STATE_CORE.necessity_fold
necessity_require_completion = _EXECUTION_STATE_CORE.necessity_require_completion
necessity_read_state = _EXECUTION_STATE_CORE.necessity_read_state
necessity_publish = _EXECUTION_STATE_CORE.necessity_publish
necessity_append = _EXECUTION_STATE_CORE.necessity_append
necessity_new_event = _EXECUTION_STATE_CORE.necessity_new_event
necessity_published = _EXECUTION_STATE_CORE.necessity_published
necessity_replan_transition = _EXECUTION_STATE_CORE.necessity_replan_transition
necessity_independent_external_paths = _EXECUTION_STATE_CORE.necessity_independent_external_paths
necessity_independent_snapshot = _EXECUTION_STATE_CORE.necessity_independent_snapshot
necessity_independent_reference = _EXECUTION_STATE_CORE.necessity_independent_reference
necessity_parent_timeout_read = _EXECUTION_STATE_CORE.necessity_parent_timeout_read
necessity_parent_timeout_reference = _EXECUTION_STATE_CORE.necessity_parent_timeout_reference
necessity_retained_unfinished = _EXECUTION_STATE_CORE.necessity_retained_unfinished
necessity_prior_states = _EXECUTION_STATE_CORE.necessity_prior_states
necessity_repair_source = _EXECUTION_STATE_CORE.necessity_repair_source
_necessity_checked_repair_proof = _EXECUTION_STATE_CORE._necessity_checked_repair_proof
necessity_checked_repair = _EXECUTION_STATE_CORE.necessity_checked_repair
necessity_init = _EXECUTION_STATE_CORE.necessity_init
necessity_validate_commands = _EXECUTION_STATE_CORE.necessity_validate_commands
necessity_operation = _EXECUTION_STATE_CORE.necessity_operation
necessity_read_lock = _EXECUTION_STATE_CORE.necessity_read_lock
necessity_pending_work = _EXECUTION_STATE_CORE.necessity_pending_work
necessity_manifest_reference = _EXECUTION_STATE_CORE.necessity_manifest_reference
necessity_resolve_manifest = _EXECUTION_STATE_CORE.necessity_resolve_manifest
necessity_retirement_instruction = _EXECUTION_STATE_CORE.necessity_retirement_instruction
necessity_advancement_instruction_value = _EXECUTION_STATE_CORE.necessity_advancement_instruction_value
necessity_advancement_instruction = _EXECUTION_STATE_CORE.necessity_advancement_instruction
necessity_unsettled_dispatch_claim = _EXECUTION_STATE_CORE.necessity_unsettled_dispatch_claim
necessity_retire_unstarted_fresh = _EXECUTION_STATE_CORE.necessity_retire_unstarted_fresh
necessity_current_work = _EXECUTION_STATE_CORE.necessity_current_work
necessity_dispatch = _EXECUTION_STATE_CORE.necessity_dispatch
necessity_unsupported_operation = _EXECUTION_STATE_CORE.necessity_unsupported_operation
core_parser = _EXECUTION_STATE_CORE.core_parser
main = _EXECUTION_STATE_CORE.main
for _core_name in vars(_EXECUTION_STATE_CORE):
    if not _core_name.startswith("__") and _core_name not in globals():
        raise RuntimeError(f"execution state core name is not re-exported: {_core_name}")
_CORE_MODULE = _EXECUTION_STATE_CORE
del _core_name, _EXECUTION_STATE_CORE


class _ReexportingModule(ModuleType):
    """Mirror assignments to re-exported core names into the core module.

    Before the stage D-2 extraction, every controller function shared one
    module namespace, so a caller (a test, or a generated actor script)
    that replaced a controller attribute changed what the internal calls
    resolved. Core functions now resolve names in the core module's
    namespace, so an assignment to a name the core also defines is
    mirrored into the core; internal core calls then observe the same
    replacement the combined module would have shown them.
    """

    def __setattr__(self, name: str, value: Any) -> None:
        super().__setattr__(name, value)
        core = self.__dict__.get("_CORE_MODULE")
        if core is not None and name in core.__dict__:
            setattr(core, name, value)

    def __delattr__(self, name: str) -> None:
        core = self.__dict__.get("_CORE_MODULE")
        super().__delattr__(name)
        if core is not None and name in core.__dict__:
            delattr(core, name)


_own_module = sys.modules.get(__name__)
if _own_module is not None:
    _own_module.__class__ = _ReexportingModule
del _own_module
SESSION_CHECKPOINT_SCHEMA_VERSION = 2
CONTINUATION_AUTHORIZATION_SCHEMA_VERSION = 1
OWNER_RESOLUTION_AUTHORIZATION_SCHEMA_VERSION = 4
OWNER_RESOLUTION_EVIDENCE_SCHEMA_VERSION = 1
OWNER_RESOLUTION_DIFF_SCHEMA_VERSION = 1
MAX_OWNER_RESOLUTION_FINDINGS = 16
SESSION_BOUNDARIES = {
    "checked",
    "replanned",
    "repair_required",
    "descope_required",
    "replan_required",
    "authoritative_failure",
}
RECORD_EVENT_TYPES = EVENT_TYPES - {
    "writable_attempt_started",
    "attempt_closed",
    "execution_epoch_started",
    "adversarial_preflight",
    "review_route_checked",
    "required_evidence_reserved",
    "owner_acceptance",
    "standing_authorization_recorded",
    "cloud_reserved", "cloud_failed", "cloud_result_observed", "cloud_addition_admitted", "cloud_ordinary_correction",
}
CONTINUATION_AUTHORIZATION_KEYS = {
    "schema_version", "plan_path", "plan_digest", "source_head",
    "primary_invariant_digest", "implementation_mode",
    "predecessor_state_digest", "predecessor_run_id",
    "predecessor_event_chain_digest", "next_epoch", "child_run_id",
    "child_state_path_digest", "continuation_registry_identity_digest",
    "cumulative_review_limit", "owner_authorization",
}
OWNER_RESOLUTION_EVIDENCE_KEYS = {
    "schema_version", "plan_digest", "run_id", "review_event_id",
    "review_receipt_digest", "review_target_digest", "finding_severities",
    "findings",
}
SESSION_CHECKPOINT_KEYS = {
    "schema_version", "plan_path", "plan_digest", "source_head", "run_id",
    "execution_state", "execution_event_chain_digest", "boundary",
    "root_session_identity", "resource_observations", "reviewer_registry",
    "checkpoint_digest", "successor_claim",
}
SUCCESSOR_CLAIM_KEYS = {
    "run_id", "plan_digest", "source_head", "primary_invariant_digest", "genesis_digest",
}
VALIDATION_FAILURE_KINDS = {
    "command", "dependency_integrity", "runtime_integrity",
    "head_immutability", "ref_immutability", "runner_setup", "source_integrity",
}
CANDIDATE_LIFECYCLE_KEYS = {
    "schema_version", "orchestration_run_id", "current_manifest_digest",
    "current_patch_digest", "correction_round", "candidate_generations", "phase",
    "focused_required", "focused_validation_count", "authoritative_validation_count",
    "parent_review_rejections",
    "plan_execution_attempt_id",
}
EMPTY_CHAIN_DIGEST = "sha256:" + hashlib.sha256(b"").hexdigest()


# json.loads raises JSONDecodeError and UnicodeDecodeError, but it also raises
# a plain ValueError when a numeric literal exceeds the interpreter's integer
# string conversion limit. Every external parse therefore converts ValueError,
# not only those two subclasses, so digest-bound legacy bytes cannot escape as
# an uncaught crash past a caller that recovers from StateError. StateError is
# itself a ValueError, so a parse handler must never wrap a validator call.


_SANDBOXED_WORKER_MODULE: ModuleType | None = None
_PARALLEL_PLAN_MODULE: ModuleType | None = None
CLOUD_CHECKPOINT_KEYS = SESSION_CHECKPOINT_KEYS | {"review_mode", "owner_selection_digest"}
CLOUD_RESULT_KEYS = {
    "schema_version", "request_id", "review_mode", "owner_selection_digest",
    "packet_digest", "review_target_digest", "preflight_digest", "verdict", "findings",
}
CLOUD_PREFIX = "CLOUD-REVIEW-RESULT: "
CLOUD_REQUEST_PREFIX = "CLOUD-REVIEW-REQUEST: "
CLOUD_ADDITION_CONTROL_PATHS = (
    "scripts/plan-execution-state.py", "scripts/run-sandboxed-plan-worker.py",
    "scripts/parallel-plan-state.py", "scripts/manage-plan-worktrees.py",
    "scripts/plan_validation_commands.py", "scripts/project_workflow/worktree_guard.py",
    "scripts/project_workflow/worker_backends.py", "scripts/project_workflow/plan_authoring.py",
    "scripts/create-root-plan.py", "scripts/check-root-agent-policy.py",
    "template/.project-agent-workflow/scripts/planlib.py",
    "template/.project-agent-workflow/scripts/plan-execution-state.py",
    "template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py",
    "template/.project-agent-workflow/scripts/parallel-plan-state.py",
    "template/.project-agent-workflow/scripts/manage-plan-worktrees.py",
    "template/.project-agent-workflow/scripts/worktree_guard.py",
    "template/.project-agent-workflow/scripts/plan_validation_commands.py",
    "template/.project-agent-workflow/scripts/worker_backends.py",
    "scripts/AGENTS.md", "scripts/check-copier-template.py", "scripts/project_workflow/copier_inventory.py",
)


def addition_git_entry(root: Path, commit: str, path: str) -> bytes:
    return git_output(root, "ls-tree", "-z", commit, "--", path)


def addition_commit_spelling(root: Path, commit: str, relative: str) -> str:
    # The workflow specification was renamed in #136 D-4 B5
    # (SPEC_PLAN_WORKFLOW.md -> SPEC_PRESERVED_PLANS.md). A preserved
    # plan declares the spelling of its era; resolve the entry to the
    # spelling the given commit actually contains, never rewriting the
    # plan bytes. Any other entry, and a declared spelling the commit
    # does contain, passes through unchanged.
    if Path(relative).name != "SPEC_PLAN_WORKFLOW.md":
        return relative
    if addition_git_entry(root, commit, relative):
        return relative
    renamed = relative[: -len("SPEC_PLAN_WORKFLOW.md")] + "SPEC_PRESERVED_PLANS.md"
    if addition_git_entry(root, commit, renamed):
        return renamed
    return relative


CLOUD_ADDITION_CORE_PATHS = (
    "scripts/execution-state-core.py",
    "template/.project-agent-workflow/scripts/execution-state-core.py",
)

# (historical, current) pairs for inventory members renamed after the
# frozen inventory was accepted: the template worktree manager became
# manage-task-worktrees.py in stage D-4 (#136). The root manager path
# needs no pair — the root keeps a compatibility entrypoint there.
CLOUD_ADDITION_RENAMED_PATHS = (
    ("template/.project-agent-workflow/scripts/manage-plan-worktrees.py",
     "template/.project-agent-workflow/scripts/manage-task-worktrees.py"),
)

# Executable dependencies of pinned inventory members that did not
# exist when the frozen inventory was accepted: the sandbox runtime
# the pinned worker loads (extracted in stage D-4 B1x, #136) and the
# real worktree manager the pinned root entrypoint forwards to (stage
# D-4 B4). Like the extracted core, they join the effective inventory
# only for control commits whose tree actually publishes them.
CLOUD_ADDITION_DERIVED_PATHS = (
    "scripts/project_workflow/sandbox_runtime.py",
    "template/.project-agent-workflow/scripts/sandbox_runtime.py",
    "scripts/manage-task-worktrees.py",
)


def addition_control_paths(root: Path, commit: str) -> set[str]:
    """The finite-cloud control inventory for one accepted control commit.

    CLOUD_ADDITION_CONTROL_PATHS is the frozen inventory the retained
    finite executions were accepted against, so it is not rewritten.
    The extracted core (stage D-2, #136) joins the inventory only for
    control commits whose tree actually publishes it: a post-extraction
    control commit gets the same executable-dependency pinning the
    combined controller had, while a pre-extraction control commit
    keeps the exact historical closure. The same per-commit derivation
    covers the stage D-4 worktree-manager rename: a control commit
    whose tree publishes only the current manager name is pinned under
    that name, while a tree that still publishes the historical name
    (or neither) keeps the frozen entry unchanged. Executable
    dependencies that pinned members acquired after the inventory was
    accepted (CLOUD_ADDITION_DERIVED_PATHS) join the same way, only
    for trees that publish them.
    """
    paths = set(CLOUD_ADDITION_CONTROL_PATHS)
    for relative in CLOUD_ADDITION_CORE_PATHS:
        if addition_git_entry(root, commit, relative):
            paths.add(relative)
    for relative in CLOUD_ADDITION_DERIVED_PATHS:
        if addition_git_entry(root, commit, relative):
            paths.add(relative)
    for historical, current in CLOUD_ADDITION_RENAMED_PATHS:
        if (not addition_git_entry(root, commit, historical)
                and addition_git_entry(root, commit, current)):
            paths.discard(historical)
            paths.add(current)
    return paths


def addition_plan_projection(raw: bytes) -> tuple[str, str]:
    text = raw.decode("utf-8", "strict")
    if len(re.findall(r"(?m)^status: (?:in_progress|deferred)$", text)) != 1:
        raise StateError("finite source/current plan lifecycle status is ambiguous")
    if len(re.findall(r"(?m)^completion_deferred_reason:", text)) > 1:
        raise StateError("finite plan deferral annotation is repeated")
    before, marker, notes = text.partition("\n## Validation Notes\n")
    if not marker:
        raise StateError("finite addition plan must retain Validation Notes")
    # Only the documented lifecycle annotations may differ. Preserve every
    # other byte, including acceptance order, validation and witness mapping.
    before = re.sub(r"(?m)^status: (?:in_progress|deferred)\n", "", before)
    before = re.sub(r"(?m)^completion_deferred_reason: [^\n]*\n", "", before)
    return before, notes


def require_addition_control(proof: dict[str, Any], source: dict[str, Any]) -> None:
    root = repository_root()
    control = proof["accepted_control"]
    raw = addition_private_bytes(Path(control["state_path"]), "accepted control execution")
    if digest(raw) != control["state_digest"]:
        raise StateError("accepted control execution changed")
    accepted = validate_state(cloud_json(raw))
    if accepted["genesis_digest"] == source["genesis_digest"] or cloud_addition(accepted):
        raise StateError("finite admission cannot accept its own control implementation")
    require_cloud_completion(accepted, target_override=latest_formal_review(accepted)["review_target_digest"]
                             if latest_formal_review(accepted) else "")
    latest = latest_formal_review(accepted)
    accepted_plan = git_output(root, "show", f'{accepted["source_head"]}:{accepted["plan_path"]}')
    if digest(accepted_plan) != accepted["plan_digest"]:
        raise StateError("accepted control plan bytes changed")
    commit = control["commit"]
    control_paths = addition_control_paths(root, commit)
    require_predecessor_ancestry(accepted["source_head"], commit)
    require_predecessor_ancestry(commit, git_output(root, "rev-parse", "--verify", control["source_ref"]).decode().strip())
    archives = [path for path in git_output(root, "ls-tree", "-rz", "--name-only", commit, "--", "docs/plan/checked").decode().split("\0")
                if path and Path(path).name == Path(accepted["plan_path"]).name]
    if len(archives) != 1 or not re.search(r"(?m)^status: checked$", git_output(root, "show", f"{commit}:{archives[0]}").decode()):
        raise StateError("finite control has no unique normally checked implementation archive")
    reviewed_scope = addition_plan_list(accepted_plan, "write_scope")
    for controller in ("scripts/plan-execution-state.py", "template/.project-agent-workflow/scripts/plan-execution-state.py"):
        if controller not in reviewed_scope or addition_git_entry(root, accepted["source_head"], controller) == addition_git_entry(root, commit, controller):
            raise StateError("finite addition controller was not part of the independently reviewed change")
    accepted_patch = git_output(root, "diff", "--binary", "--full-index", accepted["source_head"], commit,
                                "--", *addition_plan_list(accepted_plan, "write_scope"))
    for path in git_output(root, "diff", "--name-only", accepted["source_head"], commit).decode().splitlines():
        if path in control_paths and path not in reviewed_scope:
            raise StateError("accepted commit includes unreviewed control changes: " + path)
    if not latest or digest(accepted_patch) != latest["review_target_digest"]:
        raise StateError("control commit differs from its independently reviewed exact patch")
    require_predecessor_ancestry(commit, proof["binding"]["source_head"])
    require_predecessor_ancestry(source["source_head"], proof["binding"]["source_head"])
    # Pin the actual executable and every fixed runtime/validation dependency.
    # Candidate bytes or an unaccepted dependency cannot self-certify admission.
    paths = set(control_paths)
    paths.update(addition_commit_spelling(root, commit, path)
                 for path in addition_plan_list(accepted_plan, "context_files") if path != source["plan_path"])
    paths.update(addition_commit_spelling(root, commit, path)
                 for path in addition_plan_list(accepted_plan, "required_specs") if path != "references/orchestration.md")
    # The workflow specification was renamed in #136 D-4 B5; pin the
    # spelling the control commit actually contains.
    paths.update(("AGENTS.md", "references/orchestration.md",
                  "docs/agent/SPEC_PRESERVED_PLANS.md"
                  if addition_git_entry(root, commit, "docs/agent/SPEC_PRESERVED_PLANS.md")
                  else "docs/agent/SPEC_PLAN_WORKFLOW.md"))
    script = Path(__file__).resolve()
    if script.read_bytes() != git_output(root, "show", f"{commit}:scripts/plan-execution-state.py"):
        raise StateError("finite admission requires the independently accepted controller bytes")
    physical_root = script.parent.parent
    for path in paths:
        if addition_git_entry(root, commit, path) != addition_git_entry(root, proof["binding"]["source_head"], path):
            raise StateError("finite admission control dependency drift: " + path)
        file = root / path
        reject_symlink_ancestors(file, include_target=True)
        expected = git_output(root, "show", f"{commit}:{path}")
        physical_file = physical_root / path
        reject_symlink_ancestors(physical_file, include_target=True)
        mode = addition_git_entry(root, commit, path).split(b" ", 1)[0]
        if (not file.is_file() or file.read_bytes() != expected
                or bool(file.stat().st_mode & 0o111) != (mode == b"100755")
                or (path in control_paths and (not physical_file.is_file()
                    or physical_file.read_bytes() != expected
                    or bool(physical_file.stat().st_mode & 0o111) != (mode == b"100755")))):
            raise StateError("finite admission dirty or missing control dependency: " + path)
    for path in CLOUD_ADDITION_PRODUCT_PATHS:
        if addition_git_entry(root, source["source_head"], path) != addition_git_entry(root, proof["binding"]["source_head"], path):
            raise StateError("finite admission product mode/blob/absence drift: " + path)
    if (git_output(root, "diff", "--name-only", "HEAD", "--", *CLOUD_ADDITION_PRODUCT_PATHS)
            or git_output(root, "ls-files", "--others", "--exclude-standard", "--", *CLOUD_ADDITION_PRODUCT_PATHS)):
        raise StateError("finite admission requires unchanged product bytes before admission")
    old_plan = git_output(root, "show", f'{source["source_head"]}:{source["plan_path"]}')
    new_plan = git_output(root, "show", f'{proof["binding"]["source_head"]}:{source["plan_path"]}')
    old_body, old_notes = addition_plan_projection(old_plan)
    new_body, new_notes = addition_plan_projection(new_plan)
    if old_body != new_body or not new_notes.startswith(old_notes):
        raise StateError("finite admission protected plan requirements or history changed")
    if len(re.findall(r"(?m)^status: in_progress$", new_plan.decode())) != 1:
        raise StateError("finite admission requires normally published425 activation")
    if plan_write_scope(source) != list(CLOUD_ADDITION_PRODUCT_PATHS):
        raise StateError("finite admission excludes overlapping442 recovery scope")


def admit_cloud_addition(args: argparse.Namespace) -> None:
    path, source_path, approval_path = Path(args.state), Path(args.source_state), Path(args.approval)
    # Lock source first, then the existing canonical continuation registry. Every
    # refused preflight has zero durable effect; the append is never refunded.
    raw_approval = addition_private_bytes(approval_path, "finite owner approval")
    proof = cloud_exact(cloud_json(raw_approval), CLOUD_ADDITION_KEYS, "finite owner approval")
    if proof["source_path"] != str(source_path) or proof["destination"] != str(path):
        raise StateError("finite approval source/destination mismatch")
    addition_private_bytes(source_path, "finite old source before locking")
    with with_lock(source_path) as source_lock:
        fcntl.flock(source_lock.fileno(), fcntl.LOCK_EX)
        require_addition_file_identities(proof)
        raw = addition_private_bytes(source_path, "finite old source")
        source = validate_state(cloud_json(raw))
        require_cloud_results_published(source)
        validate_addition_approval(proof, source, raw)
        if proof["source_path"] != str(source_path) or proof["destination"] != str(path):
            raise StateError("finite approval source/destination mismatch")
        if source["run_id"] != args.run_id or not ID_RE.fullmatch(args.event_id) or proof["event_id"] != args.event_id:
            raise StateError("finite admission run/event mismatch")
        if any(event["event_id"] == args.event_id for event in source["events"]):
            raise StateError("finite admission event replay")
        binding = addition_task_binding(source["plan_path"], "finite cloud addition")
        if (binding is None or binding.record["owner"]["id"] != proof["managed_owner"]
                or str(binding.worktree) != proof["worktree_path"]
                or binding.record["source_ref"] != proof["accepted_control"]["source_ref"]):
            raise StateError("finite admission requires its exact managed task owner")
        working = {**source, **proof["binding"]}
        require_repository_baseline(working)
        validate_cloud_owner(proof["owner_selection"], working, current=True)
        require_addition_control(proof, source)
        for destination in (path, Path(proof["lifecycle_path"])):
            reject_symlink_ancestors(destination, include_target=True)
            parent = destination.parent.stat()
            if parent.st_uid != os.geteuid() or stat.S_IMODE(parent.st_mode) != 0o700:
                raise StateError("finite destination parent must be owned mode0700")
        registry_path = Path(proof["continuation_registry"])
        reviewer_path = Path(proof["reviewer_registry"])
        addition_private_bytes(registry_path, "finite continuation registry")
        addition_private_bytes(reviewer_path, "finite reviewer registry")
        with with_lock(registry_path) as registry_lock:
            fcntl.flock(registry_lock.fileno(), fcntl.LOCK_EX)
            with with_lock(reviewer_path) as reviewer_lock:
                fcntl.flock(reviewer_lock.fileno(), fcntl.LOCK_EX)
                registry = read_continuation_registry(registry_path)
                reviewer = read_reviewer_registry(reviewer_path)
                if registry["identity_digest"] != proof["registry_identity"]:
                    raise StateError("finite continuation registry identity mismatch")
                validate_reviewer_registry_reference(proof["reviewer_reference"], reviewer, exact=False)
                require_cloud_registry_binding(source, reviewer)
                epoch = execution_epoch(source)
                origins = [e for e in registry["events"] if e["event_digest"] == epoch["continuation_registry_event_digest"]
                           and e["child_genesis_digest"] == source["genesis_digest"]
                           and e["child_state_path_digest"] == continuation_state_path_digest(source_path)]
                if len(origins) != 1:
                    raise StateError("finite source is not the canonical claimed child path")
                authorization_digest = canonical_digest(proof["approval_identity"])
                identity = {"plan_digest": source["plan_digest"], "predecessor_state_digest": digest(raw),
                            "predecessor_run_id": source["run_id"], "predecessor_genesis_digest": source["genesis_digest"],
                            "predecessor_event_chain_digest": source["event_chain_digest"],
                            "authorization_digest": authorization_digest, "approval_digest": canonical_digest(proof), "child_run_id": source["run_id"],
                            "child_state_path_digest": continuation_state_path_digest(path),
                            "child_genesis_digest": source["genesis_digest"]}
                prior = [item for item in registry["events"] if item["predecessor_genesis_digest"] == source["genesis_digest"]
                         or item["authorization_digest"] == authorization_digest]
                if prior and (len(prior) != 1 or any(prior[0][k] != v for k, v in identity.items())):
                    raise StateError("finite source or actual approval was already consumed")
                if not prior and (path.exists() or Path(proof["lifecycle_path"]).exists()):
                    raise StateError("finite destination or lifecycle is already occupied")
                require_addition_file_identities(proof)
                if addition_private_bytes(approval_path, "finite approval recheck") != raw_approval:
                    raise StateError("finite owner approval changed under locks")
                if addition_private_bytes(source_path, "finite source recheck") != raw:
                    raise StateError("finite old source changed under its claim lock")
                claim = prior[0] if prior else {"record_type": "cloud_addition_consumed", "schema_version": 1,
                    "sequence": len(registry["events"]) + 1, "registry_id": registry["header"]["registry_id"],
                    **identity, "previous_event_digest": registry["event_chain_digest"]}
                if not prior:
                    claim["event_digest"] = canonical_digest(claim)
                if path.exists():
                    existing = read_state(path)
                    admitted = cloud_addition(existing)
                    if admitted is None or admitted["event_id"] != args.event_id or admitted["cloud_evidence"]["approval"] != proof:
                        raise StateError("finite crash recovery differs from the durable operation")
                    print(admitted["event_digest"])
                    return
                if Path(proof["lifecycle_path"]).exists():
                    raise StateError("finite crash recovery cannot guess an occupied lifecycle")
                event = empty_execution_event(source, event_id=args.event_id, event_type="cloud_addition_admitted")
                event["cloud_evidence"] = {"approval": proof, "approval_digest": canonical_digest(proof),
                                           "claim_digest": claim["event_digest"], "source_bytes": raw.decode()}
                cloud_append(source, event)
                data = (json.dumps(source, sort_keys=True, indent=2) + "\n").encode()
                if len(data) > MAX_BYTES:
                    raise StateError("finite working ledger exceeds bounded cloud JSON limit")
                if not prior:
                    append_continuation_claim_locked(registry_path, registry, claim)
                require_addition_file_identities(proof)
                atomic_write_private_bytes(path, (json.dumps(source, sort_keys=True, indent=2) + "\n").encode(), create_new=True)
                print(event["event_digest"])


def append_continuation_claim_locked(path: Path, registry: dict[str, Any], event: dict[str, Any]) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CLOEXEC | os.O_NOFOLLOW)
    with os.fdopen(descriptor, "ab") as handle:
        metadata = os.fstat(handle.fileno())
        if (not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1
                or stat.S_IMODE(metadata.st_mode) != 0o600 or metadata.st_uid != os.geteuid()
                or (metadata.st_dev, metadata.st_ino) != registry["file_identity"]):
            raise StateError("continuation registry changed under its claim lock")
        handle.write(canonical_registry_record(event))
        handle.flush()
        os.fsync(handle.fileno())


def addition_plan_list(raw: bytes, field: str) -> list[str]:
    lines = raw.decode("utf-8", "strict").splitlines()
    if lines.count(field + ":") != 1:
        raise StateError("accepted control plan field is missing or repeated: " + field)
    result = []
    for line in lines[lines.index(field + ":") + 1:]:
        if line.startswith("  - "):
            result.append(line[4:])
        elif line and not line.startswith(" "):
            break
        elif line.strip():
            raise StateError("accepted control plan field is malformed: " + field)
    if not result or len(result) != len(set(result)):
        raise StateError("accepted control plan field is empty or repeated: " + field)
    return result


def record_cloud_ordinary_correction(args: argparse.Namespace) -> None:
    path = Path(args.state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        if review_mode(state) != "delegated_cloud" or cloud_addition(state) is None:
            raise StateError("ordinary correction requires one admitted finite cloud context")
        if state["run_id"] != args.run_id:
            raise StateError("finite ordinary correction run mismatch")
        require_repository_baseline(state)
        require_lifecycle_identity(state, args.run_id, Path(args.lifecycle_state))
        if execution_value(state, "cloud_owner")["budget"]["deadline_unix_s"] <= time.time():
            raise StateError("finite ordinary correction allowance expired")
        proof = read_cloud_json(Path(args.evidence), "parent confirmed ordinary cause")
        validate_cloud_ordinary_correction(proof, state)
        event = empty_execution_event(state, event_id=args.event_id, event_type="cloud_ordinary_correction")
        event["cloud_evidence"] = proof
        cloud_append(state, event)
        atomic_write(path, state)



def require_addition_execution_context(state: dict[str, Any]) -> None:
    addition = cloud_addition(state)
    if addition is None:
        return
    proof = addition["cloud_evidence"]["approval"]
    if cloud_repository_digest() != proof["owner_selection"]["repository_digest"]:
        raise StateError("finite working repository identity changed")
    binding = addition_task_binding(state["plan_path"], "using finite working context")
    if (binding is None or str(binding.worktree) != proof["worktree_path"]
            or binding.record["owner"]["id"] != proof["managed_owner"]):
        raise StateError("finite working context owner/worktree changed")
    if proof["owner_selection"]["budget"]["deadline_unix_s"] <= time.time():
        raise StateError("finite working allowance expired")
    require_addition_runtime_control(state, proof)




def require_addition_runtime_control(state: dict[str, Any], proof: dict[str, Any]) -> None:
    root = repository_root()
    control_paths = addition_control_paths(root, proof["accepted_control"]["commit"])
    paths = control_paths - set(CLOUD_ADDITION_PRODUCT_PATHS)
    # The workflow specification was renamed in #136 D-4 B5; pin the
    # spelling the accepted control commit actually contains.
    paths.update({"AGENTS.md", "references/orchestration.md",
                  "docs/agent/SPEC_PRESERVED_PLANS.md"
                  if addition_git_entry(root, proof["accepted_control"]["commit"],
                                        "docs/agent/SPEC_PRESERVED_PLANS.md")
                  else "docs/agent/SPEC_PLAN_WORKFLOW.md"})
    paths.update(addition_commit_spelling(root, proof["accepted_control"]["commit"], path)
                 for path in plan_list_field(state, "required_specs") if path not in CLOUD_ADDITION_PRODUCT_PATHS)
    entries = git_output(root, "ls-tree", "-r", "-z", proof["accepted_control"]["commit"], "--", *sorted(paths))
    expected = {}
    for entry in entries.split(b"\0"):
        if entry:
            metadata, path = entry.split(b"\t", 1)
            mode, kind, blob = metadata.split()
            if kind != b"blob" or mode not in {b"100644", b"100755"}:
                raise StateError("finite runtime control is not a regular Git file")
            expected[path.decode()] = (mode, blob.decode())
    if set(expected) != paths:
        raise StateError("finite runtime control closure is incomplete")
    physical_root = Path(__file__).resolve().parent.parent
    for path, (mode, blob) in expected.items():
        files = [root / path]
        if path in control_paths:
            files.append(physical_root / path)
        for file in files:
            reject_symlink_ancestors(file, include_target=True)
            raw = file.read_bytes()
            identity = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            if identity != blob or bool(file.stat().st_mode & 0o111) != (mode == b"100755"):
                raise StateError("finite runtime control changed: " + path)


def addition_task_binding(plan: str, action: str) -> Any:
    guard = load_worktree_guard_module()
    try:
        return guard.require_task_worktree(repository_root(), kind="plan", plan=plan, action=action)
    except guard.WorktreeError as exc:
        raise StateError(str(exc)) from exc


def read_cloud_json(path: Path, label: str) -> Any:
    return cloud_json(read_external_artifact(path, label))


def cloud_append(state: dict[str, Any], event: dict[str, Any]) -> None:
    event["event_digest"] = canonical_digest({k: v for k, v in event.items() if k != "event_digest"})
    state["events"].append(event)
    state["last_monotonic_ns"] = event["monotonic_ns"]
    state["event_chain_digest"] = event["event_digest"]
    state.update(derive_summary(state["events"]))
    validate_state(state)


def cloud_live(state: dict[str, Any], args: argparse.Namespace) -> None:
    if review_mode(state) != "delegated_cloud" or state["run_id"] != args.run_id:
        raise StateError("cloud operation mode/run binding mismatch")
    if state["state"] != "active":
        raise StateError(stopped_message(state))
    require_repository_baseline(state)
    if getattr(args, "lifecycle_state", None):
        require_lifecycle_identity(state, args.run_id, Path(args.lifecycle_state))
    require_group_execution_permit(state["plan_path"], "execution", args)
    if execution_value(state, "cloud_owner")["budget"]["deadline_unix_s"] <= time.time():
        raise StateError("cloud deadline expired")


def cloud_target_packet(state: dict[str, Any], args: argparse.Namespace) -> tuple[dict[str, Any], str]:
    if args.purpose == "route":
        packet = review_route_probe_packet(state)
        return packet, ""
    require_review_route(state)
    if not args.lifecycle_state:
        raise StateError("cloud review requires the bound lifecycle path")
    if state["implementation_mode"] == "candidate":
        target, identity, _, _, workers = candidate_review_identity(
            state, Path(args.lifecycle_state), Path(args.candidate_manifest))
    else:
        target, identity, _ = parent_direct_review_identity(state)
        workers = []
    preflights = [e for e in state["events"] if e["event_type"] == "adversarial_preflight"
                 and e["review_target_digest"] == target
                 and e["candidate_lifecycle_digest"] == identity]
    if not preflights:
        raise StateError("cloud review requires exact-target adversarial preflight")
    return {
        "plan_digest": execution_value(state, "plan_digest"), "review_target_digest": target,
        "admitted_diff_digest": target, "worker_receipt_digests": workers,
        "applicable_specification_digests": applicable_specification_digests(state),
    }, preflights[-1]["event_digest"]


def reserve_cloud_review(args: argparse.Namespace) -> None:
    path = Path(args.state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        cloud_live(state, args)
        if args.purpose == "review":
            require_plan_standing_registration(state)
        cloud_text(args.request_id, "cloud request id", 128)
        if any(e.get("cloud_evidence", {}).get("request_id") == args.request_id for e in state["events"]):
            raise StateError("cloud request id cannot be reused")
        usage = cloud_usage(state)
        budget = execution_value(state, "cloud_owner")["budget"]
        if usage["task_creations"] >= budget["task_creations"]:
            raise StateError("cloud creation budget exhausted")
        local_reviews = sum(e["event_type"] == "cloud_reserved"
                            and e["cloud_evidence"]["purpose"] == "review" for e in state["events"])
        epoch = execution_epoch(state)
        local_limit = 1 if epoch and epoch["epoch"] >= 2 else INDEPENDENT_REVIEW_LIMIT
        if args.purpose == "review" and (usage["formal_reviews"] >= budget["formal_reviews"]
                                         or local_reviews >= local_limit):
            raise StateError("cloud reserved review budget exhausted")
        if args.purpose == "route":
            addition = cloud_addition(state)
            if addition and any(e["event_type"] == "cloud_reserved" and e["cloud_evidence"]["purpose"] == "route"
                                for e in state["events"][addition["sequence"]:]):
                raise StateError("finite addition permits only one replacement route")
            failed = {e["cloud_evidence"]["request_id"] for e in state["events"] if e["event_type"] == "cloud_failed"}
            if any(e["event_type"] == "review_route_checked" or (e["event_type"] == "cloud_reserved"
                   and e["cloud_evidence"]["purpose"] == "route" and e["cloud_evidence"]["request_id"] not in failed)
                   for e in state["events"]):
                raise StateError("cloud route creation is already open or checked")
        packet, preflight = cloud_target_packet(state, args)
        request = {
            "review_mode": "delegated_cloud", "owner_selection_digest": execution_value(state, "cloud_owner_digest"),
            "execution_genesis_digest": state["genesis_digest"], "request_id": args.request_id,
            "purpose": args.purpose, "plan_digest": execution_value(state, "plan_digest"),
            "source_head": execution_value(state, "source_head"), "scope_digest": execution_value(state, "cloud_owner")["scope_digest"],
            "review_target_digest": packet.get("review_target_digest", canonical_digest(packet)),
            "packet_digest": canonical_digest(packet), "preflight_digest": preflight,
            "review_round": local_reviews + 1 if args.purpose == "review" else 1,
            "worker_receipt_digests": packet.get("worker_receipt_digests", []),
            "applicable_specification_digests": packet.get("applicable_specification_digests", []),
        }
        event = empty_execution_event(state, event_id=args.event_id, event_type="cloud_reserved")
        event["cloud_evidence"] = {"schema_version": 1, "request_id": args.request_id,
                                   "purpose": args.purpose, "reserved_unix_ns": time.time_ns(),
                                   "request": request}
        cloud_append(state, event)
        atomic_write(path, state)
        print(CLOUD_REQUEST_PREFIX + json.dumps(request, sort_keys=True, separators=(",", ":")))


def capture_response(value: Any, tool: str, reservation: dict[str, Any]) -> tuple[dict[str, Any], int]:
    cloud_exact(value, {"tool", "input", "response_json", "observed_unix_ns"}, "parent tool capture")
    if value["tool"] != tool:
        raise StateError("cloud capture tool differs from owner-selected tool")
    timestamp = value["observed_unix_ns"]
    if (type(timestamp) is not int or timestamp <= reservation["reserved_unix_ns"]
            or timestamp > time.time_ns() + 5_000_000_000):
        raise StateError("cloud capture must follow reservation and not be future dated")
    response = cloud_json(value["response_json"])
    if not isinstance(response, dict) or response.get("isError", False) is not False:
        raise StateError("cloud tool failed or returned a malformed public response")
    body = response.get("structuredContent")
    if not isinstance(body, dict):
        raise StateError("cloud tool capture requires its actual structuredContent")
    return body, timestamp


def cloud_read_pages(pages: Any, owner: dict[str, Any], reservation: dict[str, Any],
                     selection: dict[str, str]) -> tuple[str, int]:
    if not isinstance(pages, list) or not 1 <= len(pages) <= 16:
        raise StateError("cloud public read requires a bounded complete page set")
    cursor = None
    seen: set[str] = set()
    results: list[str] = []
    previous_time = reservation["reserved_unix_ns"]
    for page in pages:
        body, stamp = capture_response(page, owner["read_tool"], reservation)
        cloud_exact(body, {"threadId", "parentThreadId", "latestTurn", "items", "nextCursor"}, "cloud read body")
        request = page["input"]
        if (not isinstance(request, dict) or not {"threadId"} <= set(request)
                or set(request) - {"threadId", "limit", "cursor"}
                or request["threadId"] != selection["thread_id"]
                or request.get("cursor") != cursor or stamp < previous_time):
            raise StateError("cloud page request/cursor/time binding mismatch")
        turn = body["latestTurn"]
        if (body["threadId"] != selection["thread_id"] or not isinstance(turn, dict)
                or turn.get("id") != selection["turn_id"] or turn.get("status") != "completed"
                or turn.get("error") is not None):
            raise StateError("selected fixed cloud turn has no public completed status")
        items = body["items"]
        if not isinstance(items, list) or len(items) > 128:
            raise StateError("cloud public items exceed bounds")
        for item in items:
            if not isinstance(item, dict):
                raise StateError("cloud public item must be an object")
            item_id = cloud_text(item.get("id"), "cloud item id", 200)
            if item_id in seen:
                raise StateError("cloud public pages repeat an item")
            seen.add(item_id)
            if item.get("turnId") == selection["turn_id"] and item.get("role") == "assistant":
                if item.get("truncated") is not False or not isinstance(item.get("text"), str):
                    raise StateError("cloud selected-turn item is truncated or missing text")
                text = item["text"]
                if text.startswith(CLOUD_PREFIX):
                    if item_id != selection["result_id"]:
                        raise StateError("cloud selected turn contains another structured result")
                    results.append(text)
                elif "REVIEW-VERDICT:" in text or CLOUD_PREFIX in text:
                    raise StateError("cloud selected turn contains ambiguous review results")
        cursor = body["nextCursor"]
        if cursor is not None:
            cloud_text(cursor, "cloud next cursor", 1024)
        previous_time = stamp
        if cursor is None and page is not pages[-1]:
            raise StateError("cloud capture adds pages after pagination ended")
    if cursor is not None or len(results) != 1:
        raise StateError("cloud result missing, conflicting or incompletely paginated")
    return results[0], previous_time


def validate_cloud_capture(value: Any, state: dict[str, Any], reservation: dict[str, Any]) -> dict[str, Any]:
    cloud_exact(value, {"schema_version", "record_type", "review_mode", "owner_selection_digest",
                        "request", "selection", "create", "read", "reread"}, "cloud acquisition")
    if (type(value["schema_version"]) is not int or value["schema_version"] != 1 or value["record_type"] != "parent_cloud_capture"
            or value["review_mode"] != "delegated_cloud"
            or value["owner_selection_digest"] != execution_value(state, "cloud_owner_digest")
            or value["request"] != reservation["request"]):
        raise StateError("cloud acquisition mode/owner/reserved request mismatch")
    owner = execution_value(state, "cloud_owner")
    selection = cloud_exact(value["selection"], {"thread_id", "turn_id", "result_id"}, "fixed cloud selection")
    for item in selection.values():
        cloud_text(item, "fixed cloud identity", 200)
    if selection["thread_id"] == owner["parent_task_id"]:
        raise StateError("implementation task cannot review itself")
    created, create_time = capture_response(value["create"], owner["create_tool"], reservation)
    if (created.get("threadId") != selection["thread_id"]
            or created.get("turnId") != selection["turn_id"]
            or created.get("admissionOutcome") != "started"):
        raise StateError("cloud selection differs from its fresh create admission")
    creation_input = value["create"]["input"]
    prefix = CLOUD_REQUEST_PREFIX + json.dumps(value["request"], sort_keys=True, separators=(",", ":"))
    if (not isinstance(creation_input, dict) or not isinstance(creation_input.get("prompt"), str)
            or not creation_input["prompt"].startswith(prefix + "\nRead-only review.\n")
            or creation_input["prompt"].count(CLOUD_REQUEST_PREFIX) != 1
            or creation_input.get("fork_turns") != "none"):
        raise StateError("cloud create must carry the exact fixed read-only request and request no history fork")
    first, read_time = cloud_read_pages(value["read"], owner, reservation, selection)
    second, reread_time = cloud_read_pages(value["reread"], owner, reservation, selection)
    if (first != second or not create_time <= read_time <= reread_time
            or time.time_ns() - reread_time > 60_000_000_000):
        raise StateError("cloud result changed or lacks an immediate preaccept reread")
    result = cloud_json(first[len(CLOUD_PREFIX):])
    cloud_exact(result, CLOUD_RESULT_KEYS, "structured cloud review result")
    request = reservation["request"]
    for key in ("request_id", "review_mode", "owner_selection_digest", "packet_digest",
                "review_target_digest", "preflight_digest"):
        if result[key] != request[key]:
            raise StateError(f"cloud result {key} differs from the reserved exact request")
    if type(result["schema_version"]) is not int or result["schema_version"] != 1:
        raise StateError("unsupported cloud result schema")
    severities = list(parse_review_verdict_line(result["verdict"]))
    findings = result["findings"]
    if not isinstance(findings, list) or len(findings) > 16:
        raise StateError("cloud findings must be bounded")
    observed = set()
    for finding in findings:
        cloud_exact(finding, {"severity", "reason_code", "text", "evidence_digest"}, "cloud finding")
        if finding["severity"] not in REVIEW_VERDICT_SEVERITIES or finding["reason_code"] not in REVIEW_REASON_CODES:
            raise StateError("cloud finding severity/reason is invalid")
        cloud_text(finding["text"], "cloud finding text")
        require_digest(finding["evidence_digest"], "cloud finding evidence")
        observed.add(finding["severity"])
    if set(severities) != observed:
        raise StateError("cloud verdict contradicts its findings")
    return {"schema_version": 2, "record_type": "delegated_cloud_review_receipt",
            "review_mode": "delegated_cloud", "owner_selection_digest": execution_value(state, "cloud_owner_digest"),
            "request_id": request["request_id"], "plan_digest": execution_value(state, "plan_digest"),
            "review_target_digest": request["review_target_digest"],
            "admitted_diff_digest": request["review_target_digest"],
            "worker_receipt_digests": request["worker_receipt_digests"],
            "applicable_specification_digests": request["applicable_specification_digests"],
            "review_round": request["review_round"], "packet_digest": request["packet_digest"],
            "preflight_digest": request["preflight_digest"],
            "source_identity": {"connector": owner["connector"], **selection},
            "capture_digest": canonical_digest(value), "result_digest": digest(first),
            "finding_severities": severities, "findings": findings, "guarantees": dict(CLOUD_GUARANTEES),
            "model_observations": {"requested_model": owner["requested_model"], "requested_effort": owner["requested_effort"],
                                   "reported_model": created.get("model"), "reported_effort": created.get("effort"),
                                   "provider_execution": "unknown"}}


def receipt_identity(receipt: dict[str, Any]) -> tuple[str, str]:
    if review_mode(receipt) == "delegated_cloud":
        return "delegated_cloud", canonical_digest(receipt["source_identity"])
    return "native", receipt["reviewer_session_digest"]


def require_checkpoint_mode(checkpoint: dict[str, Any], state: dict[str, Any]) -> None:
    if review_mode(checkpoint) != review_mode(state):
        raise StateError("checkpoint review mode mismatch")
    if checkpoint["plan_digest"] == execution_value(state, "plan_digest"):
        require_receipt_mode(checkpoint, state)


def cloud_unknown_resources() -> dict[str, Any]:
    return {"schema_version": 1, "root_session_identity": {"status": "not_observed", "digest": None},
            "evidence_digests": {key: None for key in RESOURCE_EVIDENCE_SOURCES},
            "metrics": {key: {"status": "not_observed", "value": None, "provenance": "not_observed"}
                        for key in RESOURCE_METRICS}}


def record_cloud_failure(args: argparse.Namespace) -> None:
    path = Path(args.state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        cloud_live(state, args)
        cloud_reservation(state, args.request_id)
        event = empty_execution_event(state, event_id=args.event_id, event_type="cloud_failed")
        event["cloud_evidence"] = {"request_id": args.request_id, "reason": args.reason}
        cloud_append(state, event)
        atomic_write(path, state)


def record_cloud_result(args: argparse.Namespace) -> None:
    path = Path(args.state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        cloud_live(state, args)
        reservation = cloud_reservation(state, args.request_id)
        args.purpose = reservation["purpose"]
        packet, preflight = cloud_target_packet(state, args)
        if (canonical_digest(packet) != reservation["request"]["packet_digest"]
                or preflight != reservation["request"]["preflight_digest"]):
            raise StateError("cloud target/preflight changed after reservation")
        capture = read_cloud_json(Path(args.capture), "parent cloud acquisition")
        receipt = validate_cloud_capture(capture, state, reservation)
        is_route = reservation["purpose"] == "route"
        if not is_route:
            require_plan_standing_registration(state)
        if is_route and receipt["finding_severities"]:
            raise StateError("cloud route probe cannot have findings")
        if is_route and any(e["event_type"] == "review_route_checked" for e in state["events"]):
            raise StateError("cloud route already checked")
        if not is_route:
            focused = [e for e in state["events"] if e["event_type"] == "focused_validation"
                       and e.get("cloud_evidence", {}).get("review_target_digest") == receipt["review_target_digest"]]
            if not focused:
                raise StateError("cloud review lacks actual exact-target focused validation capture")
        output = Path(args.output_receipt)
        # Retain the validated result before every fallible external publication.
        # This observation is not an admitted formal review and grants no gate.
        observed = cloud_json(json.dumps(state))
        observation = empty_execution_event(
            observed, event_id="cloud-observed-" + digest(args.event_id).removeprefix("sha256:"),
            event_type="cloud_result_observed")
        observation["cloud_evidence"] = receipt
        cloud_append(observed, observation)
        lifecycle_bytes = None
        event = empty_execution_event(observed, event_id=args.event_id,
                                      event_type="review_route_checked" if is_route else "parent_review")
        event["cloud_evidence"] = receipt
        if is_route:
            event["review_route_evidence"] = receipt
        else:
            if state["implementation_mode"] == "candidate":
                _, identity, attempt, candidate, _ = candidate_review_identity(
                    state, Path(args.lifecycle_state), Path(args.candidate_manifest))
                event["attempt_id"] = attempt
                event["candidate_digest"] = candidate
            else:
                _, identity, lifecycle_bytes = parent_direct_review_identity(state)
            event["invariant_digests"] = [state["primary_invariant_digest"]]
            event["candidate_lifecycle_digest"] = identity
            event["review_target_digest"] = receipt["review_target_digest"]
            event["independent_review_receipt_digest"] = digest(cloud_receipt_bytes(receipt))
            event["finding_severities"] = receipt["finding_severities"]
            event["review_specification_digests"] = receipt["applicable_specification_digests"]
        # Validate both events, including capacity and formal gates, before
        # publishing the observation or claiming the one-use source.
        prospective = cloud_json(json.dumps(observed))
        cloud_append(prospective, event)
        def observe_result() -> None:
            atomic_write(path, observed)

        def publish_result() -> None:
            require_outside_repository(output, "cloud review receipt")
            if output.exists():
                if (read_cloud_json(output, "cloud review receipt") != receipt
                        or file_digest(output) != digest(cloud_receipt_bytes(receipt))):
                    raise StateError("cloud receipt output already contains other evidence or bytes")
            else:
                atomic_write(output, receipt, create_new=True)
            if lifecycle_bytes is not None:
                atomic_write_private_bytes(Path(args.lifecycle_state), lifecycle_bytes, create_new=False)
            atomic_write(path, prospective)

        admit_cloud_source(Path(args.reviewer_registry), state, args.event_id, receipt,
                           digest(cloud_receipt_bytes(receipt)), "route" if is_route else "review",
                           observe=observe_result, publish=publish_result)


def record_cloud_validation(args: argparse.Namespace) -> None:
    if getattr(args, "ordinary_correction", False):
        record_cloud_ordinary_correction(args)
        return
    path = Path(args.state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        cloud_live(state, args)
        if not args.lifecycle_state:
            raise StateError("cloud validation requires the bound lifecycle path")
        capture_bytes = read_external_artifact(Path(args.evidence), "parent actual validation capture")
        value = cloud_json(capture_bytes)
        validate_cloud_validation(value, state)
        candidate_digest = ""
        if state["implementation_mode"] == "candidate":
            target, _, _, candidate_digest, _ = candidate_review_identity(state, Path(args.lifecycle_state), Path(args.candidate_manifest))
            identity = file_digest(Path(args.lifecycle_state))
            lifecycle_bytes = None
        else:
            target, identity, lifecycle_bytes = parent_direct_review_identity(state)
        if value["review_target_digest"] != target:
            raise StateError("cloud validation target differs from current diff")
        stage = value["stage"]
        expected = plan_list_field(state, "focused_validation" if stage == "focused_validation" else "validation")
        failed = value["commands"][-1]["exit_status"] != 0
        observed = [entry["command"] for entry in value["commands"]]
        if observed != (expected[:len(observed)] if failed else expected) or len(observed) > len(expected):
            raise StateError("cloud validation command coverage differs from declared plan")
        if stage == "authoritative_validation":
            require_cloud_review_reservations_closed(state)
            if cloud_addition(state) and state["authoritative_validation_events"]:
                previous = [e for e in state["events"] if e["event_type"] == "authoritative_validation"][-1]
                if (all(c["exit_status"] == 0 for c in previous["cloud_evidence"]["commands"])
                        or not any(e["event_type"] == "cloud_ordinary_correction" and e["sequence"] > previous["sequence"]
                                   for e in state["events"])):
                    raise StateError("finite full rerun requires one retained failed cycle and confirmed correction")
            latest = latest_formal_review(state)
            if (latest is None or latest["review_target_digest"] != target
                    or set(latest["finding_severities"]) & {"High", "Medium"}
                    or state["authoritative_validation_events"] >= (2 if cloud_addition(state) else 1)):
                raise StateError("cloud authoritative validation requires latest accepted exact review once")
        event = empty_execution_event(state, event_id=args.event_id, event_type=stage)
        event["candidate_lifecycle_digest"] = identity
        event["cloud_evidence"] = value
        cloud_append(state, event)
        if failed and stage == "authoritative_validation":
            # Record the actual attempt and its failure together, never a passing
            # witness followed by an optional failure-report operation.
            failure = empty_execution_event(state, event_id=args.event_id, event_type="authoritative_failure")
            failure["event_id"] = args.event_id + ":failure"
            if not ID_RE.fullmatch(failure["event_id"]):
                failure["event_id"] = "cloud-failure-" + digest(args.event_id).removeprefix("sha256:")
            failure["candidate_lifecycle_digest"] = identity
            index = len(value["commands"]) - 1
            failure_evidence = {
                "schema_version": 1, "plan_path": state["plan_path"], "plan_digest": execution_value(state, "plan_digest"),
                "source_head": execution_value(state, "source_head"), "implementation_mode": state["implementation_mode"],
                "candidate_lifecycle_identity_digest": execution_value(state, "candidate_lifecycle_identity_digest"),
                "candidate_lifecycle_digest": identity, "candidate_manifest_digest": candidate_digest,
                "validation_report_digest": digest(capture_bytes),
                "failed_operation_digest": validation_operation_digest(
                    suite="authoritative", kind="command", command_index=index,
                    argv=authoritative_plan_commands(repository_root() / state["plan_path"])[index]),
                "observed_exit_status": value["commands"][-1]["exit_status"],
            }
            failure.update({"failure_evidence": failure_evidence,
                            "failure_evidence_digest": canonical_digest(failure_evidence),
                            "diagnosis_evidence": {}, "diagnosis_evidence_digest": ""})
            cloud_append(state, failure)
        if lifecycle_bytes is not None:
            atomic_write_private_bytes(Path(args.lifecycle_state), lifecycle_bytes, create_new=False)
        atomic_write(path, state)


def require_cloud_completion(state: dict[str, Any], target_override: str | None = None) -> None:
    require_cloud_results_published(state)
    latest = latest_formal_review(state)
    target = target_override or (parent_direct_review_identity(state)[0] if state["implementation_mode"] == "parent_direct"
                                 else latest["review_target_digest"] if latest else "")
    if (latest is None or latest["review_target_digest"] != target
            or set(latest["finding_severities"]) & {"High", "Medium"}):
        raise StateError("cloud completion requires latest clear exact-target formal review")
    require_cloud_review_reservations_closed(state)
    for kind in ("focused_validation", "authoritative_validation"):
        matches = [e for e in state["events"] if e["event_type"] == kind
                   and e.get("cloud_evidence", {}).get("review_target_digest") == target
                   and all(command["exit_status"] == 0 for command in e["cloud_evidence"]["commands"])]
        if not matches or (kind == "authoritative_validation" and len(matches) != 1):
            raise StateError("cloud completion requires exact-target actual validation captures")
    if not 1 <= state["authoritative_validation_events"] <= (2 if cloud_addition(state) else 1):
        raise StateError("cloud completion requires the unchanged authoritative suite within its finite limit")


def admit_cloud_source(path: Path, state: dict[str, Any], event_id: str,
                       receipt: dict[str, Any], receipt_digest: str, purpose: str, *, observe=None, publish=None) -> None:
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        registry = read_reviewer_registry(path)
        require_cloud_registry_binding(state, registry)
        source = receipt["source_identity"]
        task_key = cloud_task_key(source)
        identity = {"review_mode": "delegated_cloud", "owner_selection_digest": execution_value(state, "cloud_owner_digest"),
                    "cloud_source_identity": source, "purpose": purpose,
                    "plan_digest": execution_value(state, "plan_digest"), "run_id": state["run_id"], "event_id": event_id,
                    "execution_genesis_digest": state["genesis_digest"], "review_receipt_digest": receipt_digest}
        prior = registry["cloud_tasks"].get(task_key)
        if prior is not None:
            if all(prior[key] == value for key, value in identity.items()):
                if observe is not None:
                    observe()
                if publish is not None:
                    publish()
                return
            raise StateError("cloud review task/result cannot be reused")
        event = {"record_type": "cloud_source_admission", "schema_version": 2,
                 "sequence": len(registry["events"]) + 1, "registry_id": registry["header"]["registry_id"],
                 **identity, "previous_event_digest": registry["event_chain_digest"], "event_digest": ""}
        event["event_digest"] = canonical_digest({key: item for key, item in event.items() if key != "event_digest"})
        if observe is not None:
            observe()
        descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CLOEXEC | os.O_NOFOLLOW)
        with os.fdopen(descriptor, "ab") as handle:
            handle.write(canonical_registry_record(event))
            handle.flush()
            os.fsync(handle.fileno())
        if publish is not None:
            publish()


def load_sandboxed_worker_module() -> ModuleType:
    global _SANDBOXED_WORKER_MODULE
    if _SANDBOXED_WORKER_MODULE is not None:
        return _SANDBOXED_WORKER_MODULE
    path = Path(__file__).with_name("run-sandboxed-plan-worker.py")
    spec = importlib.util.spec_from_file_location("plan_execution_state_worker", path)
    if spec is None or spec.loader is None:
        raise StateError("could not load the sandboxed plan worker verifier")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _SANDBOXED_WORKER_MODULE = module
    return module


def load_parallel_plan_module() -> ModuleType:
    global _PARALLEL_PLAN_MODULE
    if _PARALLEL_PLAN_MODULE is not None:
        return _PARALLEL_PLAN_MODULE
    path = Path(__file__).with_name("parallel-plan-state.py")
    spec = importlib.util.spec_from_file_location("plan_execution_state_group", path)
    if spec is None or spec.loader is None:
        raise StateError("could not load the parallel plan group authority")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _PARALLEL_PLAN_MODULE = module
    return module


def require_group_execution_permit(
    plan_path: str,
    operation: str,
    args: argparse.Namespace | None = None,
) -> None:
    """Admit a grouped member only through verified group authority.

    An ungrouped plan is unaffected. An enrolled member passes only with the
    grouped execution adapter installed and either its exact current member
    permit or, for lifecycle operations, its recorded verified publication.
    """

    module = load_parallel_plan_module()
    permit = getattr(args, "group_permit", None) if args is not None else None
    state = getattr(args, "group_state", None) if args is not None else None
    try:
        module.require_group_permit(
            repository_root(), plan_path, operation, permit=permit, state=state
        )
    except module.GroupError as exc:
        raise StateError(str(exc)) from exc


def validate_parent_direct_lifecycle(
    raw: bytes, state: dict[str, Any]
) -> dict[str, str]:
    try:
        value = json.loads(raw)
    except ValueError as exc:
        raise StateError("parent-direct lifecycle record is invalid JSON") from exc
    expected_keys = {
        "implementation_mode", "source_head", "admitted_diff_digest"
    }
    if not isinstance(value, dict) or set(value) != expected_keys:
        raise StateError("parent-direct lifecycle record has an invalid exact shape")
    if (
        value["implementation_mode"] != "parent_direct"
        or value["source_head"] != execution_value(state, "source_head")
    ):
        raise StateError("parent-direct lifecycle record differs from the execution baseline")
    require_digest(value["admitted_diff_digest"], "parent-direct admitted diff digest")
    if raw != parent_direct_lifecycle_bytes(value):
        raise StateError("parent-direct lifecycle record is not canonical")
    return value


def validate_legacy_parent_direct_lifecycle(
    raw: bytes, state: dict[str, Any]
) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for line in raw.splitlines(keepends=True):
        if len(line) > MAX_REGISTRY_RECORD_BYTES or not line.endswith(b"\n"):
            raise StateError("legacy parent-direct lifecycle registry is truncated")
        try:
            record = json.loads(line)
        except ValueError as exc:
            raise StateError(
                "legacy parent-direct lifecycle record is invalid JSON"
            ) from exc
        if not isinstance(record, dict) or canonical_registry_record(record) != line:
            raise StateError(
                "legacy parent-direct lifecycle registry record is not canonical"
            )
        records.append(record)
    if not records:
        raise StateError("legacy parent-direct lifecycle registry is empty")
    header = records[0]
    if set(header) != CONTINUATION_REGISTRY_HEADER_KEYS:
        raise StateError(
            "legacy parent-direct lifecycle registry header has an invalid exact shape"
        )
    if (
        header["record_type"] != "continuation_registry"
        or header["schema_version"] != CONTINUATION_REGISTRY_SCHEMA_VERSION
    ):
        raise StateError("legacy parent-direct lifecycle record is unsupported")
    for field in ("registry_id", "path_digest", "genesis_digest"):
        require_digest(header[field], f"legacy parent-direct {field}")
    identity = {
        key: header[key]
        for key in CONTINUATION_REGISTRY_HEADER_KEYS - {"genesis_digest"}
    }
    if header["genesis_digest"] != canonical_digest(identity):
        raise StateError("legacy parent-direct lifecycle registry digest mismatch")
    previous = header["genesis_digest"]
    consumed: set[str] = set()
    for sequence, event in enumerate(records[1:], start=1):
        if set(event) != CONTINUATION_REGISTRY_EVENT_KEYS:
            raise StateError(
                "legacy parent-direct lifecycle registry event has an invalid exact shape"
            )
        if (
            event["record_type"] != "continuation_consumed"
            or event["schema_version"] != CONTINUATION_REGISTRY_SCHEMA_VERSION
            or event["sequence"] != sequence
            or event["registry_id"] != header["registry_id"]
            or event["previous_event_digest"] != previous
        ):
            raise StateError(
                "legacy parent-direct lifecycle registry event identity mismatch"
            )
        for field in (
            "plan_digest",
            "predecessor_state_digest",
            "predecessor_genesis_digest",
            "predecessor_event_chain_digest",
            "authorization_digest",
            "child_state_path_digest",
            "child_genesis_digest",
            "event_digest",
        ):
            require_digest(event[field], f"legacy parent-direct {field}")
        if (
            not ID_RE.fullmatch(event["predecessor_run_id"])
            or not ID_RE.fullmatch(event["child_run_id"])
        ):
            raise StateError(
                "legacy parent-direct lifecycle registry run id is invalid"
            )
        expected = canonical_digest(
            {key: event[key] for key in event if key != "event_digest"}
        )
        if event["event_digest"] != expected:
            raise StateError(
                "legacy parent-direct lifecycle registry event digest mismatch"
            )
        continuation_identity = canonical_digest({
            "plan_digest": event["plan_digest"],
            "predecessor_run_id": event["predecessor_run_id"],
            "predecessor_genesis_digest": event["predecessor_genesis_digest"],
        })
        if continuation_identity in consumed:
            raise StateError(
                "legacy parent-direct lifecycle registry contains a replay"
            )
        consumed.add(continuation_identity)
        previous = event["event_digest"]
    epoch = execution_epoch(state)
    if (
        epoch is None
        or epoch["continuation_registry_identity_digest"] != header["genesis_digest"]
    ):
        raise StateError(
            "legacy parent-direct lifecycle registry differs from the execution epoch"
        )
    return header


def require_clean_repository(root: Path) -> None:
    if git_output(root, "status", "--porcelain=1", "--untracked-files=all"):
        raise StateError("accepted closure requires a clean repository")


def root_session_identity(value: str | None) -> dict[str, Any]:
    if not isinstance(value, str) or not value:
        return {"status": "not_observed", "digest": None}
    return {"status": "observed", "digest": digest(value)}


def print_review_verdict_instructions(args: argparse.Namespace) -> None:
    del args
    sys.stdout.write(REVIEW_VERDICT_INSTRUCTIONS)


def checkpoint_payload_digest(value: dict[str, Any]) -> str:
    return canonical_digest({
        key: item for key, item in value.items()
        if key not in {"checkpoint_digest", "successor_claim"}
    })


def validate_session_checkpoint(value: Any) -> dict[str, Any]:
    cloud = isinstance(value, dict) and value.get("review_mode") == "delegated_cloud"
    expected_keys = CLOUD_CHECKPOINT_KEYS if cloud else SESSION_CHECKPOINT_KEYS
    if not isinstance(value, dict) or set(value) != expected_keys:
        raise StateError("session checkpoint has an invalid exact field shape")
    if cloud:
        require_digest(value["owner_selection_digest"], "cloud checkpoint owner selection")
    if value["schema_version"] != (3 if cloud else SESSION_CHECKPOINT_SCHEMA_VERSION):
        raise StateError("session checkpoint has an unsupported schema version")
    if not PLAN_RE.fullmatch(value["plan_path"]):
        raise StateError("session checkpoint plan path is invalid")
    for field in ("plan_digest", "execution_event_chain_digest", "checkpoint_digest"):
        require_digest(value[field], field)
    if not re.fullmatch(r"[0-9a-f]{40}", value["source_head"]):
        raise StateError("session checkpoint source HEAD is invalid")
    if not ID_RE.fullmatch(value["run_id"]):
        raise StateError("session checkpoint run id is invalid")
    if value["boundary"] not in SESSION_BOUNDARIES:
        raise StateError("session checkpoint boundary is invalid")
    boundary_states = {
        "checked": {"active", "accepted"},
        "replanned": {"replan_required"},
        "replan_required": {"replan_required"},
        "repair_required": {"repair_required"},
        "authoritative_failure": {"diagnosis_required"},
    }
    if value["execution_state"] not in boundary_states[value["boundary"]]:
        raise StateError("session checkpoint state does not match its boundary")
    identity = value["root_session_identity"]
    if not isinstance(identity, dict) or set(identity) != {"status", "digest"}:
        raise StateError("checkpoint root-session identity has an invalid exact field shape")
    if identity["status"] == "observed":
        require_digest(identity["digest"], "checkpoint root-session identity digest")
    elif identity != {"status": "not_observed", "digest": None}:
        raise StateError("unavailable checkpoint root-session identity must remain not_observed")
    validate_resource_observations(value["resource_observations"])
    registry = value["reviewer_registry"]
    if not isinstance(registry, dict) or set(registry) != REVIEWER_REGISTRY_REFERENCE_KEYS:
        raise StateError("checkpoint reviewer registry has an invalid exact shape")
    for field in ("registry_id", "path_digest", "event_chain_digest"):
        require_digest(registry[field], field)
    if (
        isinstance(registry["event_count"], bool)
        or not isinstance(registry["event_count"], int)
        or registry["event_count"] < 0
    ):
        raise StateError("checkpoint reviewer registry event count is invalid")
    claim = value["successor_claim"]
    if claim is not None:
        if not isinstance(claim, dict) or set(claim) != SUCCESSOR_CLAIM_KEYS:
            raise StateError("checkpoint successor claim has an invalid exact field shape")
        if not ID_RE.fullmatch(claim["run_id"]):
            raise StateError("checkpoint successor run id is invalid")
        for field in ("plan_digest", "primary_invariant_digest", "genesis_digest"):
            require_digest(claim[field], field)
        if not re.fullmatch(r"[0-9a-f]{40}", claim["source_head"]):
            raise StateError("checkpoint successor source HEAD is invalid")
    if checkpoint_payload_digest(value) != value["checkpoint_digest"]:
        raise StateError("session checkpoint digest mismatch")
    return value


def read_session_checkpoint(path: Path) -> dict[str, Any]:
    require_outside_repository(path, "session checkpoint")
    _, data = open_read(path)
    if len(data) > MAX_BYTES:
        raise StateError("session checkpoint exceeds size limit")
    try:
        parsed = json.loads(data)
    except ValueError as exc:
        raise StateError(f"invalid session checkpoint JSON: {exc}") from exc
    if isinstance(parsed, dict) and review_mode(parsed) == "delegated_cloud":
        parsed = cloud_json(data)
    return validate_session_checkpoint(parsed)


def require_repository_baseline(state: dict[str, Any]) -> None:
    root = repository_root()
    require_addition_execution_context(state)
    if current_head(root) != execution_value(state, "source_head"):
        raise StateError("repository source HEAD differs from the execution baseline")
    plan = root / state["plan_path"]
    reject_symlink_ancestors(plan, include_target=True)
    try:
        plan_bytes = plan.read_bytes()
    except OSError as exc:
        raise StateError("execution plan is unavailable") from exc
    if digest(plan_bytes) != execution_value(state, "plan_digest"):
        raise StateError("repository plan digest differs from the execution baseline")
    try:
        plan_text = plan_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StateError("execution plan must be UTF-8") from exc
    invariants = re.findall(r"^primary_invariant: (.+)$", plan_text, flags=re.MULTILINE)
    if len(invariants) != 1 or digest(invariants[0]) != state["primary_invariant_digest"]:
        raise StateError("repository primary invariant differs from the execution baseline")


def load_repair_classification(
    path: Path,
    state: dict[str, Any],
    invariants: list[str],
    receipt: str,
    lifecycle_digest: str,
) -> tuple[dict[str, Any], str]:
    data = read_external_artifact(path, "repair classification evidence")
    try:
        value = json.loads(data)
    except ValueError as exc:
        raise StateError("repair classification evidence is invalid JSON") from exc
    classification = validate_repair_classification(value, state, invariants, receipt, lifecycle_digest)
    canonical = (json.dumps(classification, sort_keys=True, indent=2) + "\n").encode()
    if data != canonical:
        raise StateError("repair classification evidence is not canonical JSON")
    return classification, digest(data)


def load_descope_classification(
    path: Path,
    state: dict[str, Any],
    invariants: list[str],
    receipt: str,
    lifecycle_digest: str,
) -> tuple[dict[str, Any], str]:
    data = read_external_artifact(path, "descope classification evidence")
    try:
        value = json.loads(data)
    except ValueError as exc:
        raise StateError("descope classification evidence is invalid JSON") from exc
    classification = validate_descope_classification(
        value, state, invariants, receipt, lifecycle_digest
    )
    canonical = (json.dumps(classification, sort_keys=True, indent=2) + "\n").encode()
    if data != canonical:
        raise StateError("descope classification evidence is not canonical JSON")
    return classification, digest(data)


def validation_operation_digest(
    *, suite: str, kind: str, command_index: int, argv: list[str]
) -> str:
    identity = {
        "suite": suite,
        "kind": kind,
        "command_index": command_index,
        "argv": argv,
    }
    return digest(json.dumps(identity, sort_keys=True, separators=(",", ":")))


def authoritative_plan_commands(plan_path: Path) -> list[list[str]]:
    commands: list[list[str]] = []
    in_validation = False
    for line in plan_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            break
        if line == "validation:":
            in_validation = True
            continue
        if in_validation:
            if line.startswith("  - "):
                try:
                    argv = shlex.split(line[4:], posix=True)
                except ValueError as exc:
                    raise StateError("execution plan has an invalid authoritative command") from exc
                if not argv:
                    raise StateError("execution plan has an empty authoritative command")
                commands.append(argv)
                continue
            if line and not line.startswith(" "):
                break
    if not commands:
        raise StateError("execution plan has no authoritative validation commands")
    return commands


def load_authoritative_failure(
    path: Path,
    state: dict[str, Any],
    lifecycle_path: Path,
    lifecycle_digest: str,
) -> tuple[dict[str, Any], str]:
    data = read_external_artifact(
        path, "authoritative validation report", CANDIDATE_MANIFEST_MAX_BYTES
    )
    try:
        report = json.loads(data)
    except ValueError as exc:
        raise StateError("authoritative validation report is invalid JSON") from exc
    if not isinstance(report, dict):
        raise StateError("authoritative validation report must be a JSON object")
    if report.get("suite") != "authoritative" or report.get("passed") is not False:
        raise StateError("diagnosis requires a failed authoritative validation report")
    if report.get("plan_path") != state["plan_path"]:
        raise StateError("authoritative validation report does not match the execution plan")
    if report.get("implementation_mode") != state["implementation_mode"]:
        raise StateError("authoritative validation report has the wrong implementation mode")
    if report.get("plan_digest") != execution_value(state, "plan_digest"):
        raise StateError("authoritative validation report does not match the plan digest")
    if report.get("source_head") != execution_value(state, "source_head"):
        raise StateError("authoritative validation report does not match the source HEAD")
    failure = report.get("failure")
    if not isinstance(failure, dict) or set(failure) != {
        "kind", "command_index", "operation_digest", "observed_exit_status"
    }:
        raise StateError("authoritative validation report lacks exact failure identity")
    kind = failure["kind"]
    command_index = failure["command_index"]
    observed_exit_status = failure["observed_exit_status"]
    if kind not in VALIDATION_FAILURE_KINDS:
        raise StateError("authoritative validation report has an unknown failure kind")
    if type(command_index) is not int or command_index < 0:
        raise StateError("authoritative validation report has an invalid command index")
    if type(observed_exit_status) is not int or not -255 <= observed_exit_status <= 255:
        raise StateError("authoritative validation report has an invalid observed exit status")
    commands = report.get("commands")
    if not isinstance(commands, list) or command_index >= len(commands):
        raise StateError("authoritative validation report failure does not identify one command")
    if len(commands) != command_index + 1:
        raise StateError("authoritative validation report contains operations after the failure")
    command = commands[command_index]
    if not isinstance(command, dict) or not isinstance(command.get("argv"), list) or any(
        not isinstance(item, str) for item in command.get("argv", [])
    ):
        raise StateError("authoritative validation report has an invalid failed command")
    command_status = command.get("returncode")
    if type(command_status) is not int or not -255 <= command_status <= 255:
        raise StateError("authoritative validation report has an invalid command status")
    for index, item in enumerate(commands):
        if not isinstance(item, dict) or item.get("index") != index:
            raise StateError("authoritative validation report command sequence is inconsistent")
        prior_status = item.get("returncode")
        if type(prior_status) is not int or not -255 <= prior_status <= 255:
            raise StateError("authoritative validation report has an invalid command status")
        if index < command_index and prior_status != 0:
            raise StateError("authoritative validation report continues after an earlier failure")
    if kind == "command":
        if command_status == 0 or observed_exit_status != command_status:
            raise StateError("authoritative command failure status is inconsistent")
    elif command_status != 0 or observed_exit_status != 1:
        raise StateError("authoritative safety-check failure must use exit status 1")
    plan_commands = authoritative_plan_commands(repository_root() / state["plan_path"])
    if len(plan_commands) <= command_index or any(
        not isinstance(item, dict)
        or item.get("argv") != plan_commands[index]
        for index, item in enumerate(commands)
    ):
        raise StateError("authoritative validation report operation differs from plan authority")
    expected_operation = validation_operation_digest(
        suite="authoritative",
        kind=kind,
        command_index=command_index,
        argv=command["argv"],
    )
    if failure["operation_digest"] != expected_operation:
        raise StateError("authoritative failed-operation identity is inconsistent")
    candidate_manifest_digest = ""
    if state["implementation_mode"] == "candidate":
        lifecycle_data = read_external_artifact(lifecycle_path, "candidate lifecycle")
        try:
            lifecycle = json.loads(lifecycle_data)
        except ValueError as exc:
            raise StateError("candidate lifecycle is invalid JSON") from exc
        if not isinstance(lifecycle, dict) or set(lifecycle) != CANDIDATE_LIFECYCLE_KEYS:
            raise StateError("candidate lifecycle state has an invalid exact schema")
        if lifecycle.get("schema_version") != 2 or lifecycle.get(
            "orchestration_run_id"
        ) != state["run_id"]:
            raise StateError("candidate lifecycle run identity mismatch")
        attempt_id = state["open_attempt_id"]
        if not attempt_id or lifecycle.get("plan_execution_attempt_id") != attempt_id:
            raise StateError("failed candidate lifecycle attempt identity mismatch")
        for key in ("current_manifest_digest", "current_patch_digest"):
            if not isinstance(lifecycle[key], str) or not re.fullmatch(
                r"[0-9a-f]{64}", lifecycle[key]
            ):
                raise StateError(f"candidate lifecycle state has an invalid digest: {key}")
        for key in (
            "correction_round", "candidate_generations", "focused_validation_count",
            "authoritative_validation_count", "parent_review_rejections",
        ):
            value = lifecycle[key]
            if type(value) is not int or not 0 <= value <= 3:
                raise StateError(f"candidate lifecycle state has an invalid counter: {key}")
        if lifecycle["candidate_generations"] != lifecycle["correction_round"] + 1 or lifecycle[
            "parent_review_rejections"
        ] != lifecycle["correction_round"]:
            raise StateError("candidate lifecycle state has inconsistent correction lineage")
        if (
            lifecycle["candidate_generations"] != state["candidate_generations"]
            or lifecycle["correction_round"] != state["correction_rounds"]
            or lifecycle["focused_validation_count"] != state["focused_validation_events"]
            or lifecycle["authoritative_validation_count"]
            != state["authoritative_validation_events"]
        ):
            raise StateError("failed candidate lifecycle lineage differs from the execution ledger")
        if type(lifecycle["focused_required"]) is not bool:
            raise StateError("candidate lifecycle focused_required must be boolean")
        if lifecycle.get("phase") != "authoritative_failed" or lifecycle.get(
            "authoritative_validation_count"
        ) != 1 or (lifecycle["focused_required"] and lifecycle["focused_validation_count"] != 1):
            raise StateError("diagnosis requires one completed authoritative_failed lifecycle")
        raw_candidate_digest = report.get("candidate_manifest_digest")
        if not isinstance(raw_candidate_digest, str) or not re.fullmatch(
            r"[0-9a-f]{64}", raw_candidate_digest
        ):
            raise StateError("authoritative validation report has an invalid candidate digest")
        if lifecycle.get("current_manifest_digest") != raw_candidate_digest:
            raise StateError("validation report does not match the failed candidate lifecycle")
        raw_patch_digest = report.get("candidate_patch_digest")
        if not isinstance(raw_patch_digest, str) or not re.fullmatch(
            r"[0-9a-f]{64}", raw_patch_digest
        ) or lifecycle["current_patch_digest"] != raw_patch_digest:
            raise StateError("validation report patch does not match the failed candidate lifecycle")
        if report.get("plan_execution_attempt_id") != attempt_id:
            raise StateError("validation report attempt does not match the failed candidate lifecycle")
        candidate_manifest_digest = "sha256:" + raw_candidate_digest
    elif report.get("candidate_manifest_digest") not in {None, ""}:
        raise StateError("parent-direct failure cannot claim a candidate manifest")
    evidence = {
        "schema_version": 1,
        "plan_path": state["plan_path"],
        "plan_digest": execution_value(state, "plan_digest"),
        "source_head": execution_value(state, "source_head"),
        "implementation_mode": state["implementation_mode"],
        "candidate_lifecycle_identity_digest": execution_value(state, "candidate_lifecycle_identity_digest"),
        "candidate_lifecycle_digest": lifecycle_digest,
        "candidate_manifest_digest": candidate_manifest_digest,
        "validation_report_digest": digest(data),
        "failed_operation_digest": expected_operation,
        "observed_exit_status": observed_exit_status,
    }
    return evidence, digest(json.dumps(evidence, sort_keys=True, separators=(",", ":")))


def confirmed_diagnosis_invariant(state: dict[str, Any]) -> str:
    confirmed = [
        event for event in state["events"]
        if event["event_type"] == "failure_diagnosis"
        and event["diagnosis_evidence"]["diagnosis_result"] == "confirmed"
    ]
    if len(confirmed) > 1:
        raise StateError("execution state contains multiple confirmed diagnoses")
    return confirmed[0]["invariant_digests"][0] if confirmed else ""


def load_diagnosis_evidence(
    path: Path,
    state: dict[str, Any],
    invariants: list[str],
    receipt: str,
    lifecycle_digest: str,
) -> tuple[dict[str, Any], str]:
    data = read_external_artifact(path, "failure diagnosis evidence")
    try:
        value = json.loads(data)
    except ValueError as exc:
        raise StateError("failure diagnosis evidence is invalid JSON") from exc
    evidence = validate_diagnosis_evidence(value, state, invariants, receipt, lifecycle_digest)
    canonical = (json.dumps(evidence, sort_keys=True, indent=2) + "\n").encode()
    if data != canonical:
        raise StateError("failure diagnosis evidence is not canonical JSON")
    return evidence, digest(data)


def formal_review_count(state: dict[str, Any]) -> int:
    if state.get("schema_version") == NECESSITY_SCHEMA_VERSION:
        return state["current_work"]["formal_reviews"]
    return sum(
        event["event_type"] == "parent_review"
        and bool(event["independent_review_receipt_digest"])
        and bool(event.get("review_target_digest", ""))
        for event in state["events"]
    )


def owner_resolution_epoch(state: dict[str, Any]) -> dict[str, Any] | None:
    epoch = execution_epoch(state)
    if epoch and epoch["schema_version"] == OWNER_RESOLUTION_EPOCH_SCHEMA_VERSION:
        return epoch
    return None


def validate_owner_resolution_evidence(
    value: Any,
    *,
    predecessor: dict[str, Any],
    review: dict[str, Any],
) -> dict[str, Any]:
    """Bind the external finding record to the exact fourth formal review.

    Owner resolution is admitted by what the last review actually found, so the
    evidence must name that review's identity and repeat its recorded
    severities. A High finding, or any severity list the ledger does not carry,
    refuses here rather than at the later acceptance.
    """

    if not isinstance(value, dict) or set(value) != OWNER_RESOLUTION_EVIDENCE_KEYS:
        raise StateError("owner-resolution finding evidence has an invalid exact shape")
    if value["schema_version"] != OWNER_RESOLUTION_EVIDENCE_SCHEMA_VERSION:
        raise StateError(
            "owner-resolution finding evidence has an unsupported schema version"
        )
    if (
        value["plan_digest"] != predecessor["plan_digest"]
        or value["run_id"] != predecessor["run_id"]
        or value["review_event_id"] != review["event_id"]
        or value["review_receipt_digest"]
        != review["independent_review_receipt_digest"]
        or value["review_target_digest"] != review["review_target_digest"]
    ):
        raise StateError(
            "owner-resolution finding evidence differs from the fourth formal review"
        )
    severities = value["finding_severities"]
    if (
        not isinstance(severities, list)
        or severities != review["finding_severities"]
        or "High" in severities
        or "Medium" not in severities
    ):
        raise StateError(
            "owner resolution requires a latest review with Medium findings and no High finding"
        )
    findings = value["findings"]
    if (
        not isinstance(findings, list)
        or not 1 <= len(findings) <= MAX_OWNER_RESOLUTION_FINDINGS
        or len(findings) != len(set(findings))
    ):
        raise StateError("owner-resolution finding evidence has an invalid finding list")
    for finding in findings:
        require_bounded_owner_text(finding, "owner-resolution finding")
    return value


def owner_resolution_diff_digest(
    root: Path, source_head: str, allowed_paths: list[str]
) -> str:
    """Digest the exact current content of the allowed paths against a commit.

    A textual diff would depend on rename detection and diff settings, so the
    identity is derived from the committed blob digest and the working-file
    digest and mode of each allowed path. An added path and a deleted path are
    therefore as visible as a modified one. A path that is neither committed
    nor a current regular file has no content identity to bind, so it is
    refused instead of digested as a constant: a directory entry would
    otherwise make this check pass for every write beneath it.
    """

    guard = load_worktree_guard_module()
    entries = []
    for relative in allowed_paths:
        target = root / relative
        require_plain_path_components(Path(relative), "owner-resolution allowed path")
        reject_symlink_ancestors(target, include_target=True)
        committed = guard.git(
            root, "cat-file", "blob", f"{source_head}:{relative}", check=False
        )
        tracked = committed.returncode == 0
        present = target.is_file()
        if not tracked and not present:
            raise StateError(
                "owner-resolution allowed path names no committed or current file: "
                f"{relative}"
            )
        entries.append(
            {
                "path": relative,
                "committed": digest(committed.stdout) if tracked else "",
                "current": file_digest(target) if present else "",
                "current_executable": (
                    bool(target.stat().st_mode & 0o111) if present else False
                ),
            }
        )
    return canonical_digest(
        {
            "schema_version": OWNER_RESOLUTION_DIFF_SCHEMA_VERSION,
            "source_head": source_head,
            "entries": entries,
        }
    )


def require_review_route(state: dict[str, Any]) -> None:
    epoch = execution_epoch(state)
    if epoch is None or epoch["schema_version"] == OWNER_RESOLUTION_EPOCH_SCHEMA_VERSION:
        # Owner resolution spends no review slot, so no review route applies.
        return
    if not any(event["event_type"] == "review_route_checked" for event in state["events"]):
        raise StateError("epoch-enabled execution requires a recorded review-route check before writes")


def predecessor_acceptance_from_state(predecessor: dict[str, Any]) -> dict[str, str]:
    if predecessor["state"] != "accepted" or predecessor["open_attempt_id"]:
        raise StateError("predecessor execution state lacks an accepted closing transition")
    return {
        "predecessor_plan_digest": predecessor["plan_digest"],
        "predecessor_accepted_candidate_digest": predecessor["accepted_candidate_digest"],
        "predecessor_closing_event_digest": predecessor["accepted_closing_event_digest"],
        "predecessor_accepted_source_head": predecessor["accepted_source_head"],
    }


def read_predecessor_acceptance(path: Path) -> tuple[dict[str, str], bool]:
    require_outside_repository(path, "predecessor execution state")
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_SH)
        predecessor = read_state(path)
    checkpoint_emitted = any(
        event["event_type"] == "session_checkpoint_emitted"
        for event in predecessor["events"]
    )
    return predecessor_acceptance_from_state(predecessor), checkpoint_emitted


def successor_identity(state: dict[str, Any]) -> dict[str, str]:
    return {
        "successor_run_id": state["run_id"],
        "successor_plan_digest": state["plan_digest"],
        "successor_source_head": state["source_head"],
        "successor_primary_invariant_digest": state["primary_invariant_digest"],
        "successor_genesis_digest": state["genesis_digest"],
    }


def checkpoint_successor_claim(state: dict[str, Any]) -> dict[str, str]:
    return {
        "run_id": state["run_id"],
        "plan_digest": execution_value(state, "plan_digest"),
        "source_head": execution_value(state, "source_head"),
        "primary_invariant_digest": state["primary_invariant_digest"],
        "genesis_digest": state["genesis_digest"],
    }


def claim_predecessor_for_successor(
    predecessor_path: Path,
    expected: dict[str, str],
    successor: dict[str, Any],
    elapsed_seconds: float,
) -> None:
    require_outside_repository(predecessor_path, "predecessor execution state")
    with with_lock(predecessor_path) as predecessor_lock:
        fcntl.flock(predecessor_lock.fileno(), fcntl.LOCK_EX)
        predecessor = read_state(predecessor_path)
        observed = predecessor_acceptance_from_state(predecessor)
        if observed != expected:
            raise StateError("predecessor acceptance proof is stale or mismatched")
        identity = successor_identity(successor)
        emitted_checkpoints = [
            event for event in predecessor["events"]
            if event["event_type"] == "session_checkpoint_emitted"
        ]
        if emitted_checkpoints:
            matching_claims = [
                event for event in predecessor["events"]
                if event["event_type"] == "session_checkpoint_claimed"
                and all(
                    event[field] == value
                    for field, value in identity.items()
                )
            ]
            if len(matching_claims) != 1:
                raise StateError(
                    "issued session checkpoint is not claimed by this successor"
                )
        prior_claims = [
            event for event in predecessor["events"]
            if event["event_type"] == "successor_claimed"
        ]
        if prior_claims:
            prior = prior_claims[0]
            if any(prior[key] != value for key, value in identity.items()):
                raise StateError("accepted predecessor is already claimed by another successor")
            return
        monotonic_ns = max(time.monotonic_ns(), predecessor["last_monotonic_ns"] + 1)
        event = {
            "sequence": len(predecessor["events"]) + 1,
            "event_id": f"successor:{successor['run_id']}",
            "event_type": "successor_claimed",
            "implementation_mode": predecessor["implementation_mode"],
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
            "review_target_digest": "",
            "predecessor_plan_digest": "",
            "predecessor_accepted_candidate_digest": "",
            "predecessor_closing_event_digest": "",
            "predecessor_accepted_source_head": "",
            "accepted_source_head": "",
            **identity,
            "elapsed_seconds": elapsed_seconds,
            "monotonic_ns": monotonic_ns,
            "previous_event_digest": predecessor["event_chain_digest"],
        }
        event["event_digest"] = digest(
            json.dumps(event, sort_keys=True, separators=(",", ":"))
        )
        predecessor["events"].append(event)
        predecessor["last_monotonic_ns"] = monotonic_ns
        predecessor["event_chain_digest"] = event["event_digest"]
        for key, value in derive_summary(predecessor["events"]).items():
            predecessor[key] = value
        validate_state(predecessor)
        atomic_write(predecessor_path, predecessor)


def atomic_write(path: Path, value: dict[str, Any], create_new: bool = False) -> None:
    """Publish one complete state file.

    A later update replaces the previous record, so a replacing rename is
    right. The very first publication must not replace anything, including a
    foreign file that appears after the caller's absence check, so it is
    published with a link that fails when the name is taken. Either way the
    final name only ever appears once the content is written and flushed;
    a failure leaves the temporary file, never an unusable final record.
    """

    reject_symlink_ancestors(path, include_target=False)
    data = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    if len(data) > EXECUTION_STATE_MAX_BYTES:
        raise StateError("execution state exceeds size limit")
    path.parent.mkdir(parents=True, exist_ok=True)
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW
    directory_descriptor = os.open(path.parent, directory_flags)
    temporary_name = f".{path.name}.{secrets.token_hex(16)}.tmp"
    descriptor = -1
    try:
        descriptor = os.open(
            temporary_name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW,
            0o600,
            dir_fd=directory_descriptor,
        )
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as handle:
            descriptor = -1
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if create_new:
            try:
                os.link(
                    temporary_name, path.name,
                    src_dir_fd=directory_descriptor, dst_dir_fd=directory_descriptor,
                )
            except FileExistsError as exc:
                raise StateError("execution state already exists") from exc
        else:
            os.replace(
                temporary_name, path.name,
                src_dir_fd=directory_descriptor, dst_dir_fd=directory_descriptor,
            )
        os.fsync(directory_descriptor)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        try:
            os.unlink(temporary_name, dir_fd=directory_descriptor)
        except FileNotFoundError:
            pass
        os.close(directory_descriptor)


def initialize_continuation_registry(args: argparse.Namespace) -> None:
    path = Path(args.output)
    require_outside_repository(path, "continuation registry")
    reject_symlink_ancestors(path, include_target=True)
    if path.exists() or path.is_symlink():
        raise StateError("continuation registry already exists")
    registry_id = digest(secrets.token_bytes(32))
    identity = {
        "record_type": "continuation_registry",
        "schema_version": CONTINUATION_REGISTRY_SCHEMA_VERSION,
        "registry_id": registry_id,
        "path_digest": continuation_registry_path_digest(path),
    }
    header = {**identity, "genesis_digest": canonical_digest(identity)}
    data = canonical_registry_record(header)
    path.parent.mkdir(parents=True, exist_ok=True)
    directory_descriptor = os.open(
        path.parent,
        os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW,
    )
    descriptor = -1
    try:
        descriptor = os.open(
            path.name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW,
            0o600,
            dir_fd=directory_descriptor,
        )
        with os.fdopen(descriptor, "wb") as handle:
            descriptor = -1
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.fsync(directory_descriptor)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        os.close(directory_descriptor)


def consume_continuation_authorization(
    path: Path,
    *,
    plan_digest: str,
    predecessor_state_digest: str,
    predecessor_run_id: str,
    predecessor_genesis_digest: str,
    predecessor_event_chain_digest: str,
    authorization_digest: str,
    child_run_id: str,
    child_state_path_digest: str,
    child_genesis_digest: str,
    expected_registry_identity_digest: str,
) -> str:
    require_digest(plan_digest, "continuation plan digest")
    require_digest(predecessor_state_digest, "continuation predecessor state digest")
    require_digest(predecessor_genesis_digest, "continuation predecessor genesis digest")
    require_digest(
        predecessor_event_chain_digest,
        "continuation predecessor event-chain digest",
    )
    require_digest(authorization_digest, "continuation authorization digest")
    require_digest(child_state_path_digest, "continuation child state path digest")
    require_digest(child_genesis_digest, "continuation child genesis digest")
    require_digest(
        expected_registry_identity_digest,
        "continuation registry identity digest",
    )
    if not ID_RE.fullmatch(predecessor_run_id) or not ID_RE.fullmatch(child_run_id):
        raise StateError("continuation run id is invalid")
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        registry = read_continuation_registry(path)
        if registry["identity_digest"] != expected_registry_identity_digest:
            raise StateError(
                "continuation registry differs from the predecessor execution"
            )
        identity = {
            "plan_digest": plan_digest,
            "predecessor_state_digest": predecessor_state_digest,
            "predecessor_run_id": predecessor_run_id,
            "predecessor_genesis_digest": predecessor_genesis_digest,
            "predecessor_event_chain_digest": predecessor_event_chain_digest,
            "authorization_digest": authorization_digest,
            "child_run_id": child_run_id,
            "child_state_path_digest": child_state_path_digest,
            "child_genesis_digest": child_genesis_digest,
        }
        continuation_identity = canonical_digest(
            {
                "plan_digest": plan_digest,
                "predecessor_run_id": predecessor_run_id,
                "predecessor_genesis_digest": predecessor_genesis_digest,
            }
        )
        prior = registry["consumed"].get(continuation_identity)
        if prior is not None:
            if all(prior[key] == value for key, value in identity.items()):
                return prior["event_digest"]
            raise StateError("stopped execution ledger is already continued")
        event = {
            "record_type": "continuation_consumed",
            "schema_version": CONTINUATION_REGISTRY_SCHEMA_VERSION,
            "sequence": len(registry["events"]) + 1,
            "registry_id": registry["header"]["registry_id"],
            **identity,
            "previous_event_digest": registry["event_chain_digest"],
            "event_digest": "",
        }
        event["event_digest"] = canonical_digest(
            {key: event[key] for key in event if key != "event_digest"}
        )
        descriptor = os.open(
            path,
            os.O_WRONLY | os.O_APPEND | os.O_CLOEXEC | os.O_NOFOLLOW,
        )
        with os.fdopen(descriptor, "ab") as handle:
            metadata = os.fstat(handle.fileno())
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_nlink != 1
                or stat.S_IMODE(metadata.st_mode) != 0o600
                or (metadata.st_dev, metadata.st_ino) != registry["file_identity"]
            ):
                raise StateError("continuation registry changed while consuming authorization")
            handle.write(canonical_registry_record(event))
            handle.flush()
            os.fsync(handle.fileno())
        return event["event_digest"]


def empty_execution_event(
    state: dict[str, Any],
    *,
    event_id: str,
    event_type: str,
    candidate_lifecycle_digest: str = "",
    attempt_id: str = "",
    candidate_digest: str = "",
    review_target_digest: str = "",
) -> dict[str, Any]:
    monotonic_ns = max(time.monotonic_ns(), state["last_monotonic_ns"] + 1)
    return {
        "sequence": len(state["events"]) + 1,
        "event_id": event_id,
        "event_type": event_type,
        "implementation_mode": state["implementation_mode"],
        "invariant_digests": [],
        "finding_severities": [],
        "independent_review_receipt_digest": "",
        "repair_classification": {},
        "repair_evidence_digest": "",
        "candidate_lifecycle_digest": candidate_lifecycle_digest,
        "attempt_id": attempt_id,
        "attempt_kind": "",
        "candidate_digest": candidate_digest,
        "review_outcome": "",
        "review_reason_code": "",
        "review_author": "",
        "review_evidence_digest": "",
        "review_target_digest": review_target_digest,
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
        "elapsed_seconds": 0.0,
        "monotonic_ns": monotonic_ns,
        "previous_event_digest": state["event_chain_digest"],
    }


def append_execution_epoch(
    state: dict[str, Any],
    epoch: dict[str, Any],
) -> None:
    event = empty_execution_event(
        state,
        event_id=f"epoch:{epoch['epoch']}",
        event_type="execution_epoch_started",
    )
    event["monotonic_ns"] = state["last_monotonic_ns"] + 1
    event["execution_epoch"] = epoch
    event["event_digest"] = canonical_digest(
        {key: event[key] for key in event if key != "event_digest"}
    )
    state["events"].append(event)
    state["last_monotonic_ns"] = event["monotonic_ns"]
    state["event_chain_digest"] = event["event_digest"]


def init_state(args: argparse.Namespace) -> None:
    path = Path(args.state)
    lifecycle_path = Path(args.lifecycle_state)
    require_outside_repository(path, "execution state")
    require_outside_repository(lifecycle_path, "candidate lifecycle state")
    require_group_execution_permit(args.plan, "execution", args)
    require_group_member_ledger_binding(args)
    if path.exists() or path.is_symlink():
        raise StateError("execution state already exists")
    plan = Path(args.plan)
    plan_bytes = plan.read_bytes()
    if digest(plan_bytes) != args.plan_digest:
        raise StateError("plan digest mismatch")
    invariant_digest = require_digest(args.primary_invariant_digest, "primary_invariant_digest")
    plan_text = plan_bytes.decode("utf-8")
    mode_matches = re.findall(
        r"^implementation_mode: (candidate|parent_direct)$",
        plan_text,
        flags=re.MULTILINE,
    )
    if len(mode_matches) > 1 or (
        mode_matches and mode_matches[0] != args.implementation_mode
    ):
        raise StateError("plan implementation_mode does not match the execution mode")
    invariant_matches = re.findall(r"^primary_invariant: (.+)$", plan_text, flags=re.MULTILINE)
    if len(invariant_matches) > 1 or (invariant_matches and digest(invariant_matches[0]) != invariant_digest):
        raise StateError("primary invariant digest mismatch")
    actual_head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True, env=sanitized_git_environment()
    ).strip()
    if actual_head != args.source_head:
        raise StateError("source HEAD mismatch")
    predecessor = {
        "predecessor_plan_digest": "",
        "predecessor_accepted_candidate_digest": "",
        "predecessor_closing_event_digest": "",
        "predecessor_accepted_source_head": "",
    }
    predecessor_checkpoint_emitted = False
    if args.predecessor_state:
        try:
            predecessor, predecessor_checkpoint_emitted = read_predecessor_acceptance(
                Path(args.predecessor_state)
            )
        except StateError:
            if not args.predecessor_checkpoint:
                raise
        if predecessor["predecessor_accepted_source_head"]:
            require_predecessor_ancestry(
                predecessor["predecessor_accepted_source_head"], args.source_head
            )
    cloud_registry = None
    if getattr(args, "review_mode", "native") == "delegated_cloud":
        if not args.reviewer_registry:
            raise StateError("new cloud genesis requires its parent-owned reviewer registry")
        cloud_registry = reviewer_registry_reference(snapshot_reviewer_registry(Path(args.reviewer_registry)))
    state = initial_state(
        run_id=args.run_id,
        plan_path=args.plan,
        plan_digest=args.plan_digest,
        source_head=args.source_head,
        invariant_digest=invariant_digest,
        lifecycle_path=lifecycle_path,
        implementation_mode=args.implementation_mode,
        predecessor=predecessor,
        cloud_owner=read_cloud_json(Path(args.cloud_owner_selection), "parent owner selection")
            if getattr(args, "review_mode", "native") == "delegated_cloud" and args.cloud_owner_selection else None,
        cloud_reviewer_registry=cloud_registry,
    )
    if getattr(args, "review_mode", "native") == "delegated_cloud":
        if not args.cloud_owner_selection or not args.require_adversarial_preflight:
            raise StateError("new cloud genesis requires owner selection and adversarial preflight")
        validate_cloud_owner(state["cloud_owner"], state, current=True)
    elif getattr(args, "cloud_owner_selection", None):
        raise StateError("native genesis cannot receive cloud owner selection")
    if args.require_adversarial_preflight:
        if not args.continuation_registry:
            raise StateError(
                "epoch-enabled execution requires a continuation registry"
            )
        registry = read_continuation_registry(Path(args.continuation_registry))
        append_execution_epoch(
            state,
            {
                "schema_version": 1,
                "epoch": 0,
                "predecessor_state_digest": "",
                "predecessor_run_id": "",
                "predecessor_event_chain_digest": "",
                "predecessor_review_count": 0,
                "cumulative_review_limit": INDEPENDENT_REVIEW_LIMIT,
                "owner_authorization_digest": "",
                "continuation_registry_identity_digest": registry["identity_digest"],
                "continuation_registry_event_digest": "",
            },
        )
    elif args.continuation_registry:
        raise StateError(
            "a continuation registry is only valid with adversarial preflight"
        )
    validate_state(state)
    checkpoint_inputs = (args.predecessor_checkpoint,) if review_mode(state) == "delegated_cloud" else (args.predecessor_checkpoint, args.root_session_manifest, args.reviewer_registry)
    if review_mode(state) == "delegated_cloud" and args.root_session_manifest:
        raise StateError("cloud checkpoint claim does not reinterpret native root manifests")
    if len([item for item in checkpoint_inputs if item]) not in {0, len(checkpoint_inputs)}:
        raise StateError(
            "predecessor checkpoint, root session manifest, and reviewer registry "
            "must be supplied together"
        )
    if predecessor_checkpoint_emitted and not args.predecessor_checkpoint:
        raise StateError(
            "issued predecessor session checkpoint requires checkpoint and root-session evidence"
        )
    if args.predecessor_checkpoint:
        if not args.predecessor_state:
            raise StateError("predecessor checkpoint requires predecessor execution state")
        successor_resources = (cloud_unknown_resources() if review_mode(state) == "delegated_cloud"
                               else resource_observations_from_manifest(Path(args.root_session_manifest)))
        claim_session_checkpoint(
            Path(args.predecessor_checkpoint),
            Path(args.predecessor_state),
            state,
            successor_resources["root_session_identity"],
            Path(args.reviewer_registry),
        )
        bind_checkpoint_to_successor_state(
            state,
            read_session_checkpoint(Path(args.predecessor_checkpoint)),
        )
        validate_state(state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        if path.exists() or path.is_symlink():
            raise StateError("execution state already exists")
        atomic_write(path, state, create_new=True)


PARENT_DIRECT_PREPARATION_SCHEMA_VERSION = 1

PARENT_DIRECT_PREPARATION_DESTINATIONS = (
    ("reviewer_registry", "reviewer session registry"),
    ("continuation_registry", "continuation registry"),
    ("state", "execution state"),
    ("lifecycle_state", "candidate lifecycle state"),
)


def require_plain_path_components(path: Path, label: str) -> None:
    """Refuse `.` and `..` so one lexical form identifies one destination.

    `Path.absolute()` keeps traversal components, so repository containment,
    duplicate detection, nesting detection and the recorded path digests would
    otherwise compare unequal strings that name the same file.
    """

    if any(part in {".", ".."} for part in path.parts):
        raise StateError(f"{label} must not use a relative traversal component")


def preparation_destinations(args: argparse.Namespace) -> list[tuple[str, str, Path]]:
    return [
        (name, label, Path(getattr(args, name)))
        for name, label in PARENT_DIRECT_PREPARATION_DESTINATIONS
    ]


def require_free_preparation_destinations(
    destinations: list[tuple[str, str, Path]]
) -> None:
    """Refuse every occupied, unsafe, shared or nested destination before any write.

    This runs before the first constructor so a later occupied path cannot leave
    an earlier record behind. The constructors keep their own checks, so a
    concurrent creator is still refused rather than overwritten.
    """

    claimed: list[tuple[str, Path]] = []
    for name, label, path in destinations:
        require_plain_path_components(path, label)
        require_outside_repository(path, label)
        reject_symlink_ancestors(path, include_target=True)
        absolute = path.absolute()
        for other_name, other in claimed:
            if absolute == other:
                raise StateError(
                    f"{label} must not reuse the {other_name} destination"
                )
            if absolute in other.parents or other in absolute.parents:
                raise StateError(
                    f"{label} must not contain or sit inside the {other_name} destination"
                )
        claimed.append((name, absolute))
        if path.exists() or path.is_symlink():
            raise StateError(f"{label} destination is already occupied")


def require_committed_active_plan(plan_arg: str, source_head: str) -> dict[str, str]:
    """Bind preparation to the exact committed bytes of one active plan.

    Digests are derived from the committed plan rather than supplied, so a
    fresh start cannot be bound to a plan revision that is not published.
    """

    root = repository_root()
    require_plain_path_components(Path(plan_arg), "execution plan")
    absolute = Path(plan_arg).absolute()
    try:
        relative = absolute.relative_to(root).as_posix()
    except ValueError as exc:
        raise StateError("execution plan must live inside the repository") from exc
    if not PLAN_RE.fullmatch(relative):
        raise StateError(
            "parent-direct preparation requires a numbered active plan under docs/plan/active/"
        )
    reject_symlink_ancestors(absolute, include_target=True)
    if not absolute.is_file():
        raise StateError(f"missing active plan: {relative}")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], check=False, cwd=root,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        env=sanitized_git_environment(),
    )
    if head.returncode != 0 or head.stdout.strip() != source_head:
        raise StateError("source HEAD mismatch")
    committed = subprocess.run(
        ["git", "cat-file", "blob", f"{source_head}:{relative}"], check=False, cwd=root,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env=sanitized_git_environment(),
    )
    if committed.returncode != 0:
        raise StateError(f"active plan is not committed at the baseline: {relative}")
    plan_bytes = absolute.read_bytes()
    if committed.stdout != plan_bytes:
        raise StateError(f"active plan has uncommitted changes: {relative}")
    try:
        plan_text = plan_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StateError("execution plan must be UTF-8") from exc
    reject_unassigned_verification(plan_text)
    statuses = re.findall(r"^status: (.+)$", plan_text, flags=re.MULTILINE)
    if statuses[:1] != ["in_progress"]:
        raise StateError("parent-direct preparation requires an in_progress active plan")
    modes = re.findall(r"^implementation_mode:(.*)$", plan_text, flags=re.MULTILINE)
    if len(modes) > 1 or (modes and modes[0].strip() != "parent_direct"):
        raise StateError("plan implementation_mode does not match the execution mode")
    invariants = re.findall(r"^primary_invariant: (.+)$", plan_text, flags=re.MULTILINE)
    if len(invariants) != 1 or not invariants[0].strip():
        raise StateError("execution plan must declare exactly one nonblank primary_invariant")
    return {
        "path": relative,
        "plan_digest": digest(plan_bytes),
        "primary_invariant_digest": digest(invariants[0]),
    }


def verify_parent_direct_preparation(
    args: argparse.Namespace, plan: dict[str, str]
) -> dict[str, Any]:
    """Report readiness only after the existing readers accept every record."""

    lifecycle = Path(args.lifecycle_state)
    if lifecycle.exists() or lifecycle.is_symlink():
        raise StateError("candidate lifecycle state destination became occupied")
    state = read_state(Path(args.state))
    reviewer = read_reviewer_registry(Path(args.reviewer_registry))
    continuation = read_continuation_registry(Path(args.continuation_registry))
    expected = {
        "run_id": args.run_id,
        "plan_path": plan["path"],
        "plan_digest": plan["plan_digest"],
        "source_head": args.source_head,
        "primary_invariant_digest": plan["primary_invariant_digest"],
        "implementation_mode": "parent_direct",
        "state": "active",
        "candidate_lifecycle_identity_digest": lifecycle_identity_digest(
            args.run_id, Path(args.lifecycle_state)
        ),
    }
    for key, value in expected.items():
        if state[key] != value:
            raise StateError(f"prepared execution state has an unexpected {key}")
    if state["events"] and any(
        event["event_type"] != "execution_epoch_started" for event in state["events"]
    ):
        raise StateError("prepared execution state must hold no execution event yet")
    epochs = [
        event["execution_epoch"]
        for event in state["events"]
        if event["event_type"] == "execution_epoch_started"
    ]
    if len(epochs) != 1 or epochs[0]["epoch"] != 0:
        raise StateError("prepared execution state must hold exactly one epoch-zero record")
    if epochs[0]["continuation_registry_identity_digest"] != continuation["identity_digest"]:
        raise StateError(
            "prepared epoch zero is not bound to the prepared continuation registry"
        )
    if reviewer["events"] or reviewer["header"]["path_digest"] != reviewer_registry_path_digest(
        Path(args.reviewer_registry)
    ):
        raise StateError(
            "prepared reviewer session registry is not a fresh registry at its own path"
        )
    if continuation["events"] or continuation["header"][
        "path_digest"
    ] != continuation_registry_path_digest(Path(args.continuation_registry)):
        raise StateError(
            "prepared continuation registry is not a fresh registry at its own path"
        )
    return {
        "schema_version": PARENT_DIRECT_PREPARATION_SCHEMA_VERSION,
        "record_type": "parent_direct_execution_preparation",
        "ready": True,
        "run_id": args.run_id,
        "plan_path": plan["path"],
        "plan_digest": plan["plan_digest"],
        "source_head": args.source_head,
        "primary_invariant_digest": plan["primary_invariant_digest"],
        "implementation_mode": "parent_direct",
        "execution_genesis_digest": state["genesis_digest"],
        "execution_epoch": 0,
        "cumulative_review_limit": epochs[0]["cumulative_review_limit"],
        "reviewer_registry_id": reviewer["header"]["registry_id"],
        "reviewer_registry_path_digest": reviewer["header"]["path_digest"],
        "continuation_registry_identity_digest": continuation["identity_digest"],
        "created_records": [
            str(Path(args.reviewer_registry).absolute()),
            str(Path(args.continuation_registry).absolute()),
            str(Path(args.state).absolute()),
        ],
        "grants_authority": False,
        "establishes_global_run_uniqueness": False,
    }


def emit_preparation_report(report: dict[str, Any]) -> None:
    print(json.dumps(report, indent=2, sort_keys=True))


def retained_preparation_records(args: argparse.Namespace) -> list[str]:
    """Name every record that is present now, in creation order.

    A constructor can publish its file and then fail while flushing metadata,
    so a list built from returned calls can understate what survived. Probing
    the destinations reports what a parent actually has to deal with.
    """

    retained: list[str] = []
    for name in ("reviewer_registry", "continuation_registry", "state"):
        path = Path(getattr(args, name))
        try:
            present = path.exists() or path.is_symlink()
        except OSError:
            present = True
        if present:
            retained.append(str(path.absolute()))
    return retained


def claim_group_member_ledger(args: argparse.Namespace) -> dict[str, Any] | None:
    """Claim the one execution ledger a parent-direct group member may own.

    An ungrouped plan is unaffected. A registered member claims once, before
    any ledger record exists, so a retained partial setup refuses a second
    initialization and no new run name, session or checkout replenishes a
    member budget.
    """

    module = load_parallel_plan_module()
    root = repository_root()
    try:
        enrolment = module.session_enrolment(root, args.plan)
    except module.GroupError as exc:
        raise StateError(str(exc)) from exc
    if enrolment is None:
        return None
    group_state = getattr(args, "group_state", None)
    if group_state is None:
        raise StateError(
            f"{args.plan} is a parent-direct session group member; its preparation "
            "requires the live session group state that records its one-use "
            "execution ledger claim"
        )
    try:
        return module.claim_member_ledger(
            root,
            Path(group_state),
            args.plan,
            run_id=args.run_id,
            state_path=Path(args.state),
            lifecycle_path=Path(args.lifecycle_state),
            session_id=getattr(args, "session_id", None),
        )
    except module.GroupError as exc:
        raise StateError(str(exc)) from exc


def require_group_member_ledger_binding(args: argparse.Namespace) -> None:
    """Admit a fresh member ledger only where its one-use claim already names it.

    An ungrouped plan is unaffected. A registered parent-direct member reaches
    this path through every fresh initialization, so the claim taken during
    preparation is the only ledger it can ever own.
    """

    module = load_parallel_plan_module()
    root = repository_root()
    try:
        enrolment = module.session_enrolment(root, args.plan)
    except module.GroupError as exc:
        raise StateError(str(exc)) from exc
    if enrolment is None:
        return
    group_state = getattr(args, "group_state", None)
    if group_state is None:
        raise StateError(
            f"{args.plan} is a parent-direct session group member; initializing its "
            "execution ledger requires the live session group state that records "
            "its one-use ledger claim"
        )
    try:
        module.require_member_ledger_binding(
            root,
            Path(group_state),
            args.plan,
            run_id=args.run_id,
            state_path=Path(args.state),
            lifecycle_path=Path(args.lifecycle_state),
        )
    except module.GroupError as exc:
        raise StateError(str(exc)) from exc


def prepare_parent_direct_execution(args: argparse.Namespace) -> None:
    """Compose fresh epoch-zero parent-direct setup into one refusable operation.

    This replaces three separate fresh-start calls. It reduces the chance of an
    omitted record; it grants no implementation, review, continuation or
    publication authority, and it satisfies no later review or completion
    evidence.

    Freshness is checked per destination, exactly as the three calls it
    composes check it. Like those calls, it establishes no global uniqueness
    for a plan or run identity, so choosing unused destinations for a plan
    that already has a ledger remains as possible, and as prohibited, as it
    was before. The report states this rather than implying otherwise.
    """

    if not ID_RE.fullmatch(args.run_id):
        raise StateError("run id is invalid")
    destinations = preparation_destinations(args)
    require_free_preparation_destinations(destinations)
    plan = require_committed_active_plan(args.plan, args.source_head)
    ledger_claim = claim_group_member_ledger(args)
    created: list[str] = []
    try:
        initialize_reviewer_registry(
            argparse.Namespace(output=args.reviewer_registry)
        )
        created.append(str(Path(args.reviewer_registry).absolute()))
        initialize_continuation_registry(
            argparse.Namespace(output=args.continuation_registry)
        )
        created.append(str(Path(args.continuation_registry).absolute()))
        init_state(
            argparse.Namespace(
                state=args.state,
                run_id=args.run_id,
                plan=plan["path"],
                group_permit=None,
                group_state=getattr(args, "group_state", None),
                plan_digest=plan["plan_digest"],
                source_head=args.source_head,
                primary_invariant_digest=plan["primary_invariant_digest"],
                lifecycle_state=args.lifecycle_state,
                predecessor_state=None,
                predecessor_checkpoint=None,
                root_session_manifest=None,
                reviewer_registry=None,
                implementation_mode="parent_direct",
                require_adversarial_preflight=True,
                continuation_registry=args.continuation_registry,
            )
        )
        created.append(str(Path(args.state).absolute()))
        report = verify_parent_direct_preparation(args, plan)
        report["group_member_ledger_claim"] = ledger_claim
    except (OSError, UnicodeError, StateError) as exc:
        retained = retained_preparation_records(args)
        emit_preparation_report(
            {
                "schema_version": PARENT_DIRECT_PREPARATION_SCHEMA_VERSION,
                "record_type": "parent_direct_execution_preparation",
                "ready": False,
                "run_id": args.run_id,
                "created_records": created,
                "retained_records": retained,
                "failure": str(exc),
            }
        )
        raise StateError(
            "parent-direct preparation stopped and retained "
            f"{len(retained)} created record(s): {exc}"
        ) from exc
    emit_preparation_report(report)


def read_private_json(path: Path, label: str) -> tuple[dict[str, Any], str]:
    require_outside_repository(path, label)
    reject_symlink_ancestors(path, include_target=True)
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        metadata = os.fstat(descriptor)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_nlink != 1
            or stat.S_IMODE(metadata.st_mode) != 0o600
        ):
            raise StateError(f"{label} must be a single-link mode-0600 regular file")
        data = os.read(descriptor, MAX_BYTES + 1)
    finally:
        os.close(descriptor)
    if len(data) > MAX_BYTES:
        raise StateError(f"{label} exceeds size limit")
    try:
        value = json.loads(data)
    except ValueError as exc:
        raise StateError(f"{label} is invalid JSON") from exc
    if not isinstance(value, dict):
        raise StateError(f"{label} must be an object")
    return value, digest(data)


def validate_continuation_authorization(
    value: dict[str, Any],
    *,
    predecessor: dict[str, Any],
    predecessor_state_digest: str,
    child_run_id: str,
    child_state_path_digest: str,
    continuation_registry_identity_digest: str,
) -> dict[str, Any]:
    if set(value) != CONTINUATION_AUTHORIZATION_KEYS:
        raise StateError("continuation authorization has an invalid exact shape")
    if value["schema_version"] != CONTINUATION_AUTHORIZATION_SCHEMA_VERSION:
        raise StateError("continuation authorization has an unsupported schema version")
    current_epoch = execution_epoch(predecessor)
    prior_epoch = current_epoch["epoch"] if current_epoch else 0
    expected = {
        "plan_path": predecessor["plan_path"],
        "plan_digest": predecessor["plan_digest"],
        "source_head": predecessor["source_head"],
        "primary_invariant_digest": predecessor["primary_invariant_digest"],
        "implementation_mode": predecessor["implementation_mode"],
        "predecessor_state_digest": predecessor_state_digest,
        "predecessor_run_id": predecessor["run_id"],
        "predecessor_event_chain_digest": predecessor["event_chain_digest"],
        "next_epoch": prior_epoch + 1,
        "child_run_id": child_run_id,
        "child_state_path_digest": child_state_path_digest,
        "continuation_registry_identity_digest": (
            continuation_registry_identity_digest
        ),
        "cumulative_review_limit": MAX_CUMULATIVE_REVIEWS,
    }
    if any(value.get(key) != expected_value for key, expected_value in expected.items()):
        raise StateError("continuation authorization differs from the stopped execution")
    authorization = value["owner_authorization"]
    if (
        not isinstance(authorization, str)
        or not authorization.strip()
        or len(authorization.encode("utf-8")) > 400
        or authorization.strip().lower() in {"todo", "tbd", "placeholder"}
    ):
        raise StateError("owner continuation authorization is not bounded")
    return value


def continuation_authorization_input(
    path: Path, proposed: dict[str, Any] | None,
) -> tuple[dict[str, Any], str]:
    if proposed is None:
        return read_private_json(path, "continuation authorization")
    return proposed, digest(canonical_registry_record(proposed))


STANDING_BINDINGS = (
    "plan_path", "plan_digest", "source_head", "primary_invariant_digest",
    "implementation_mode",
)
STANDING_KEYS = {
    "schema_version", "record_type", *STANDING_BINDINGS, "owner_authorization",
    "epoch_zero_genesis_digest", "epoch_zero_state_path_digest",
    "continuation_registry_identity_digest", "path_digest",
}


def standing_paths(paths: list[Path]) -> None:
    """Reject aliases, links and lock collisions before any record effect."""
    canonical = []
    for path in paths:
        reject_symlink_ancestors(path, include_target=True)
        target = path.resolve()
        require_outside_repository(target, "standing authorization input or output")
        for candidate in (target, target.with_name(target.name + ".lock")):
            reject_symlink_ancestors(candidate, include_target=True)
            if candidate.exists():
                metadata = candidate.lstat()
                if (
                    not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1
                    or stat.S_IMODE(metadata.st_mode) != 0o600
                ):
                    raise StateError("standing paths must be single-link mode-0600 files")
        canonical.append(target)
    locks = {path.with_name(path.name + ".lock") for path in canonical}
    if len(set(canonical)) != len(canonical) or set(canonical) & locks:
        raise StateError("standing authorization paths alias an input or lock")


# The same placeholder vocabulary plan authoring, planlib admission and the
# root checker refuse, so no path admits a placeholder as the owner's words.
STANDING_PLACEHOLDER_VALUES = frozenset({
    "-", "?", "n/a", "na", "none", "pending", "placeholder",
    "t.b.d.", "tbd", "todo", "unknown", "xxx",
})


def bounded_owner_quotation(value: Any) -> None:
    normalized = value.strip().lower() if isinstance(value, str) else ""
    if (
        not normalized
        or len(value.encode("utf-8")) > 400
        or normalized in STANDING_PLACEHOLDER_VALUES
        or normalized.strip(" .") in STANDING_PLACEHOLDER_VALUES
    ):
        raise StateError("standing owner authorization is not bounded")


STANDING_PLAN_FIELD = "standing_continuation_authorization"


def plan_standing_quotation(plan_text: str) -> str | None:
    """Return the owner's verbatim words a plan records as its standing authorization.

    Absence keeps the explicit --owner-authorization path. Keys are recognized
    exactly as the restructuring and plan-library parsers recognize them: an
    unindented line whose text before the first colon strips to the key, in
    the leading manifest that ends at the first `## ` heading. The field is
    then admitted only in its canonical spelling, once, and as one bounded
    single-line value; a body occurrence, a noncanonical spelling, a
    duplicate, or a blank, placeholder, padded, over-400-byte or not strictly
    single-line value refuses rather than being normalized.
    """
    in_manifest = True
    found: list[str] = []
    for line in plan_text.splitlines(keepends=True):
        bare = line.rstrip()
        if bare.startswith("## "):
            in_manifest = False
        if bare.startswith(" ") or ":" not in bare:
            continue
        if bare.split(":", 1)[0].strip() != STANDING_PLAN_FIELD:
            continue
        if not in_manifest:
            raise StateError(
                f"plan declares {STANDING_PLAN_FIELD} outside its leading manifest"
            )
        if not line.startswith(STANDING_PLAN_FIELD + ":"):
            raise StateError(f"plan spells {STANDING_PLAN_FIELD} noncanonically")
        found.append(line)
    if not found:
        return None
    if len(found) != 1:
        raise StateError(f"plan declares {STANDING_PLAN_FIELD} more than once")
    line = found[0][:-1] if found[0].endswith("\n") else found[0]
    raw = line[len(STANDING_PLAN_FIELD) + 1:]
    value = raw[1:] if raw.startswith(" ") else ""
    if (
        value != value.strip()
        or (value and value.splitlines() != [value])
        or any(ord(char) < 0x20 or ord(char) == 0x7F for char in value)
    ):
        raise StateError(f"plan {STANDING_PLAN_FIELD} is not one bounded single-line value")
    bounded_owner_quotation(value)
    return value


def execution_plan_standing(state: dict[str, Any]) -> str | None:
    """Return the standing words of the exact committed plan the ledger binds.

    Only the source-head blob whose digest is the ledger plan digest may supply
    the quotation. A ledger bound to other plan bytes keeps the explicit path
    only while neither those bytes nor the source-head blob declares the field,
    so neither an uncommitted addition nor an uncommitted deletion counts.
    """
    root = repository_root()
    committed = subprocess.run(
        ["git", "cat-file", "blob", f"{state['source_head']}:{state['plan_path']}"],
        check=False, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env=sanitized_git_environment(),
    )
    committed_bytes = committed.stdout if committed.returncode == 0 else None
    try:
        if committed_bytes is not None and digest(committed_bytes) == state["plan_digest"]:
            return plan_standing_quotation(committed_bytes.decode("utf-8"))
        plan = root / state["plan_path"]
        reject_symlink_ancestors(plan, include_target=True)
        try:
            working = plan.read_bytes()
        except OSError as exc:
            raise StateError("execution plan is unavailable") from exc
        if digest(working) != state["plan_digest"]:
            raise StateError("execution plan bytes matching the ledger plan digest are unavailable")
        declarations = [plan_standing_quotation(working.decode("utf-8"))]
        if committed_bytes is not None:
            declarations.append(plan_standing_quotation(committed_bytes.decode("utf-8")))
    except UnicodeDecodeError as exc:
        raise StateError("execution plan must be UTF-8") from exc
    if any(declaration is not None for declaration in declarations):
        raise StateError(
            f"plan {STANDING_PLAN_FIELD} must be committed at the ledger source head "
            "and bound by the ledger plan digest"
        )
    return None


def require_plan_standing_registration(state: dict[str, Any]) -> None:
    """Refuse an epoch-zero review before a plan-declared standing record exists."""
    epoch = execution_epoch(state)
    if epoch is None or epoch["epoch"] != 0 or any(
        event["event_type"] == "standing_authorization_recorded"
        for event in state["events"]
    ):
        return
    if execution_plan_standing(state) is not None:
        raise StateError(
            f"the plan declares {STANDING_PLAN_FIELD}; register it with "
            "standing-authorization before the first formal review"
        )


def register_standing_authorization(args: argparse.Namespace) -> None:
    path, output = Path(args.state), Path(args.output)
    registry_path = Path(args.continuation_registry)
    standing_paths([path, output, registry_path])
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        epoch = execution_epoch(state)
        if (
            state["run_id"] != args.run_id or state["plan_path"] != args.plan
            or state["state"] != "active" or epoch is None or epoch["epoch"] != 0
            or any(event["event_type"] in {
                "parent_review", "standing_authorization_recorded",
            } for event in state["events"])
        ):
            raise StateError("standing authorization requires the exact unreviewed epoch-zero run")
        require_repository_baseline(state)
        declared = execution_plan_standing(state)
        if declared is None:
            if args.owner_authorization is None:
                raise StateError(
                    f"the plan declares no {STANDING_PLAN_FIELD}; "
                    "supply --owner-authorization"
                )
            quotation = args.owner_authorization
        elif args.owner_authorization not in (None, declared):
            raise StateError(
                f"--owner-authorization differs from the plan's {STANDING_PLAN_FIELD}"
            )
        else:
            quotation = declared
        bounded_owner_quotation(quotation)
        if output.exists():
            raise StateError("standing authorization output already exists")
        with with_lock(registry_path) as registry_lock:
            fcntl.flock(registry_lock.fileno(), fcntl.LOCK_EX)
            registry = read_continuation_registry(registry_path)
            if registry["identity_digest"] != epoch["continuation_registry_identity_digest"]:
                raise StateError("standing authorization registry differs from epoch zero")
            record = {
                "schema_version": 1, "record_type": "standing_continuation_authorization",
                **{key: state[key] for key in STANDING_BINDINGS},
                "owner_authorization": quotation,
                "epoch_zero_genesis_digest": state["genesis_digest"],
                "epoch_zero_state_path_digest": continuation_state_path_digest(path),
                "continuation_registry_identity_digest": registry["identity_digest"],
                "path_digest": continuation_state_path_digest(output),
            }
            data = canonical_registry_record(record)
            event = empty_execution_event(
                state, event_id="standing-authorization",
                event_type="standing_authorization_recorded",
            )
            event["invariant_digests"] = [digest(data)]
            event["event_digest"] = canonical_digest(event)
            state["events"].append(event)
            state["event_chain_digest"] = event["event_digest"]
            state["last_monotonic_ns"] = event["monotonic_ns"]
            validate_state(state)
            # Consume registration before publishing the record. An interrupted
            # publication stays consumed rather than allowing another quotation.
            atomic_write(path, state)
            atomic_write_private_bytes(output, data, create_new=True)


def read_standing_authorization(
    path: Path, origin_path: Path, registry_path: Path,
) -> tuple[dict[str, Any], str, dict[str, Any]]:
    standing, standing_digest = read_private_json(path, "standing authorization")
    origin = read_state(origin_path)
    epoch = execution_epoch(origin)
    if (
        set(standing) != STANDING_KEYS
        or type(standing["schema_version"]) is not int or standing["schema_version"] != 1
        or standing["record_type"] != "standing_continuation_authorization"
        or epoch is None or epoch["epoch"] != 0
        or any(standing[key] != origin[key] for key in STANDING_BINDINGS)
        or standing["epoch_zero_genesis_digest"] != origin["genesis_digest"]
        or standing["epoch_zero_state_path_digest"] != continuation_state_path_digest(origin_path)
        or standing["path_digest"] != continuation_state_path_digest(path)
        or standing["continuation_registry_identity_digest"]
        != epoch["continuation_registry_identity_digest"]
        or read_continuation_registry(registry_path)["identity_digest"]
        != standing["continuation_registry_identity_digest"]
    ):
        raise StateError("standing authorization differs from its plan, genesis or registry")
    bounded_owner_quotation(standing["owner_authorization"])
    registered = [
        event for event in origin["events"]
        if event["event_type"] == "standing_authorization_recorded"
    ]
    if len(registered) != 1 or registered[0]["invariant_digests"] != [standing_digest]:
        raise StateError("standing authorization lacks its original pre-review registration")
    return standing, standing_digest, origin


def standing_derivation(args: argparse.Namespace, *, verify: bool) -> None:
    standing_path, origin_path = Path(args.standing_authorization), Path(args.epoch_zero_state)
    predecessor_path, registry_path = Path(args.predecessor_state), Path(args.continuation_registry)
    authorization_path, receipt_path = Path(args.authorization), Path(args.receipt)
    paths = [standing_path, origin_path, registry_path, authorization_path, receipt_path]
    if predecessor_path != origin_path:
        paths.append(predecessor_path)
    paths.extend([Path(args.state), Path(args.lifecycle_state)])
    if args.epoch_one_state:
        paths.append(Path(args.epoch_one_state))
    if args.reviewer_registry:
        paths.append(Path(args.reviewer_registry))
    standing_paths(paths)
    standing, standing_digest, origin = read_standing_authorization(
        standing_path, origin_path, registry_path,
    )
    predecessor, predecessor_digest = read_state_with_digest(
        predecessor_path, require_canonical=True,
    )
    epoch = execution_epoch(predecessor)
    if (
        epoch is None or epoch["epoch"] not in (0, 1, 2)
        or any(predecessor[key] != origin[key] for key in (
            "plan_path", "plan_digest", "primary_invariant_digest", "implementation_mode",
        ))
        or args.plan != origin["plan_path"]
        or (epoch["epoch"] == 0 and predecessor != origin)
    ):
        raise StateError("standing authorization permits only this plan's continuations through epoch three")
    next_epoch = epoch["epoch"] + 1
    if (
        predecessor["state"] != "descope_pending"
        or predecessor["descope_pending_reason_codes"] != ["parent_remediation_budget_exhausted"]
        or predecessor["open_attempt_id"]
        or (next_epoch == 1 and args.source_head != predecessor["source_head"])
    ):
        raise StateError("standing authorization requires the exact stopped predecessor and source")
    if next_epoch > 1 and not args.reviewer_registry:
        raise StateError("standing terminal derivation requires the reviewer registry")
    if next_epoch == 3 and not args.epoch_one_state:
        raise StateError("standing fourth-review derivation requires epoch one")
    chain = [(origin_path, origin)]
    if next_epoch == 3:
        middle_path = Path(args.epoch_one_state)
        chain.append((middle_path, read_state(middle_path)))
    if next_epoch > 1:
        chain.append((predecessor_path, predecessor))
    registry = read_continuation_registry(registry_path)
    for index, ((older_path, older), (newer_path, newer)) in enumerate(
        zip(chain, chain[1:]), start=1,
    ):
        newer_epoch = execution_epoch(newer)
        older_digest = read_state_with_digest(older_path, require_canonical=True)[1]
        if (
            newer_epoch is None or newer_epoch["epoch"] != index
            or newer_epoch["predecessor_state_digest"] != older_digest
            or newer_epoch["predecessor_run_id"] != older["run_id"]
            or newer_epoch["predecessor_event_chain_digest"] != older["event_chain_digest"]
            or newer_epoch["continuation_registry_identity_digest"] != registry["identity_digest"]
            or not any(
                event["event_digest"] == newer_epoch["continuation_registry_event_digest"]
                and event["predecessor_genesis_digest"] == older["genesis_digest"]
                and event["predecessor_state_digest"] == older_digest
                and event["predecessor_event_chain_digest"] == older["event_chain_digest"]
                and event["child_genesis_digest"] == newer["genesis_digest"]
                and event["child_run_id"] == newer["run_id"]
                and event["child_state_path_digest"] == continuation_state_path_digest(newer_path)
                and event["authorization_digest"] == newer_epoch["owner_authorization_digest"]
                for event in registry["events"]
            )
        ):
            raise StateError("standing authorization does not bind this continuation history")
    authorization = {
        "schema_version": next_epoch,
        **{key: predecessor[key] for key in STANDING_BINDINGS},
        "source_head": args.source_head,
        "predecessor_state_digest": predecessor_digest,
        "predecessor_run_id": predecessor["run_id"],
        "predecessor_event_chain_digest": predecessor["event_chain_digest"],
        "next_epoch": next_epoch, "child_run_id": args.run_id,
        "child_state_path_digest": continuation_state_path_digest(Path(args.state)),
        "continuation_registry_identity_digest": standing["continuation_registry_identity_digest"],
        "cumulative_review_limit": MAX_CUMULATIVE_REVIEWS,
        "owner_authorization": standing["owner_authorization"],
    }
    if next_epoch > 1:
        authorization["predecessor_source_head"] = predecessor["source_head"]
        authorization["reviewer_registry"] = reviewer_registry_reference(
            snapshot_reviewer_registry(Path(args.reviewer_registry))
        )
    if verify:
        actual, authorization_digest = read_private_json(authorization_path, "derived authorization")
        # A registry may grow after derivation; its bound prefix stays valid.
        if next_epoch > 1:
            validate_reviewer_registry_reference(
                actual.get("reviewer_registry"),
                snapshot_reviewer_registry(Path(args.reviewer_registry)), exact=False,
            )
            authorization["reviewer_registry"] = actual["reviewer_registry"]
        if canonical_registry_record(actual) != canonical_registry_record(authorization):
            raise StateError("derived authorization differs from its standing record or stopped ledger")
    else:
        if authorization_path.exists() or receipt_path.exists():
            raise StateError("standing derivation output already exists")
        continuation_args = argparse.Namespace(
            **vars(args), implementation_mode=predecessor["implementation_mode"],
            final_continuation=next_epoch > 1, fourth_review_continuation=next_epoch == 3,
            owner_resolution=False,
        )
        handler = continue_final_state if next_epoch > 1 else continue_state
        handler(continuation_args, proposed_authorization=authorization)
        authorization_digest = digest(canonical_registry_record(authorization))
    receipt = {
        "schema_version": 1, "record_type": "standing_continuation_derivation",
        "standing_record_digest": standing_digest,
        "authorization_digest": authorization_digest,
        "plan_digest": origin["plan_digest"],
        "epoch_zero_genesis_digest": origin["genesis_digest"],
        "predecessor_genesis_digest": predecessor["genesis_digest"],
        "predecessor_state_digest": predecessor_digest, "next_epoch": next_epoch,
    }
    if verify:
        actual_receipt, _ = read_private_json(receipt_path, "standing derivation receipt")
        if canonical_registry_record(actual_receipt) != canonical_registry_record(receipt):
            raise StateError("standing derivation receipt differs from its authorization or ledger")
    else:
        # Publish evidence first: a partial derivation must grant no authority.
        atomic_write_private_bytes(receipt_path, canonical_registry_record(receipt), create_new=True)
        atomic_write_private_bytes(
            authorization_path, canonical_registry_record(authorization), create_new=True,
        )


def derive_standing_authorization(args: argparse.Namespace) -> None:
    standing_derivation(args, verify=False)


def verify_standing_authorization(args: argparse.Namespace) -> None:
    standing_derivation(args, verify=True)


def continue_final_state(
    args: argparse.Namespace, *, proposed_authorization: dict[str, Any] | None = None,
) -> None:
    path = Path(args.state)
    references = (
        args.predecessor_state, args.epoch_zero_state, args.lifecycle_state,
        args.authorization, args.continuation_registry, args.reviewer_registry,
    )
    if getattr(args, "fourth_review_continuation", False):
        references += (args.epoch_one_state,)
    if getattr(args, "owner_resolution", False):
        references += (args.epoch_one_state, args.epoch_two_state, args.finding_evidence)
    canonical_paths = []
    for raw in (args.state, *references):
        candidate = Path(raw)
        require_plain_path_components(candidate, "final continuation path")
        reject_symlink_ancestors(candidate, include_target=True)
        canonical = candidate.resolve()
        require_outside_repository(canonical, "final continuation path")
        if not canonical.name:
            raise StateError("final continuation path must name a regular file")
        if canonical.exists():
            metadata = canonical.lstat()
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                raise StateError("final continuation path must name a single-link regular file")
        canonical_paths.append(canonical)
    if len(set(canonical_paths)) != len(canonical_paths):
        raise StateError("final continuation path aliases an input")
    lock_paths = [
        candidate.with_name(candidate.name + ".lock") for candidate in canonical_paths
    ]
    for lock_path in lock_paths:
        reject_symlink_ancestors(lock_path, include_target=True)
        if lock_path.exists():
            metadata = lock_path.lstat()
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                raise StateError("final continuation lock path must name a single-link regular file")
    if set(canonical_paths) & set(lock_paths):
        raise StateError("final continuation input aliases a lock path")
    require_group_execution_permit(args.plan, "execution", args)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        continue_state(args, proposed_authorization=proposed_authorization)


def bind_continuation_registry_event(state: dict[str, Any], event_digest: str) -> None:
    event = state["events"][0]
    event["execution_epoch"]["continuation_registry_event_digest"] = event_digest
    event["event_digest"] = canonical_digest(
        {key: event[key] for key in event if key != "event_digest"}
    )
    state["event_chain_digest"] = event["event_digest"]
    validate_state(state)


def publish_continuation_state(path: Path, state: dict[str, Any], *, create_new: bool) -> None:
    if path.exists() or path.is_symlink():
        if read_state(path) == state:
            return
        raise StateError("continuation execution state already exists")
    atomic_write(path, state, create_new=create_new)


def continue_state(
    args: argparse.Namespace, *, proposed_authorization: dict[str, Any] | None = None,
) -> None:
    path = Path(args.state)
    predecessor_path = Path(args.predecessor_state)
    lifecycle_path = Path(args.lifecycle_state)
    authorization_path = Path(args.authorization)
    registry_path = Path(args.continuation_registry)
    final = getattr(args, "final_continuation", False)
    fourth = getattr(args, "fourth_review_continuation", False)
    resolution = getattr(args, "owner_resolution", False)
    if resolution:
        final = True
        fourth = False
    for external, label in (
        (path, "execution state"),
        (predecessor_path, "predecessor execution state"),
        (lifecycle_path, "candidate lifecycle state"),
        (authorization_path, "continuation authorization"),
        (registry_path, "continuation registry"),
    ):
        require_outside_repository(external, label)
    if final:
        require_outside_repository(Path(args.epoch_zero_state), "epoch-zero execution state")
        require_outside_repository(Path(args.reviewer_registry), "reviewer registry")
        if fourth:
            require_outside_repository(Path(args.epoch_one_state), "epoch-one execution state")
        if resolution:
            require_outside_repository(Path(args.epoch_one_state), "epoch-one execution state")
            require_outside_repository(Path(args.epoch_two_state), "epoch-two execution state")
            require_outside_repository(
                Path(args.finding_evidence), "owner-resolution finding evidence"
            )
    require_group_execution_permit(args.plan, "execution", args)
    if final and load_parallel_plan_module().enrolled_member(repository_root(), args.plan):
        raise StateError("final continuation requires an ungrouped plan")
    if not ID_RE.fullmatch(args.run_id):
        raise StateError("invalid run_id")
    with with_lock(predecessor_path) as predecessor_lock:
        fcntl.flock(predecessor_lock.fileno(), fcntl.LOCK_EX)
        predecessor, predecessor_digest = read_state_with_digest(
            predecessor_path, require_canonical=True
        )
        if (
            predecessor["state"] != "descope_pending"
            or predecessor["descope_pending_reason_codes"]
            != ["parent_remediation_budget_exhausted"]
            or predecessor["open_attempt_id"]
        ):
            raise StateError(
                "continuation requires a closed parent-review budget exhaustion"
            )
        prior_epoch = execution_epoch(predecessor)
        if prior_epoch is None:
            raise StateError(
                "legacy execution ledger is not eligible for same-plan continuation"
            )
        if not final and prior_epoch["epoch"] >= MAX_CONTINUATION_EPOCH:
            raise StateError("same-plan continuation epoch limit is exhausted")
        prior_review_count = formal_review_count(predecessor)
        if not 1 <= prior_review_count <= INDEPENDENT_REVIEW_LIMIT:
            raise StateError(
                "continuation requires exactly one or two prior formal reviews"
            )
        final_reference = None
        if final:
            if resolution:
                expected_schema = MAX_CUMULATIVE_REVIEWS - 1
                expected_predecessor_reviews = MAX_CUMULATIVE_REVIEWS - 1
            elif fourth:
                expected_schema = 2
                expected_predecessor_reviews = 2
            else:
                expected_schema = 1
                expected_predecessor_reviews = None
            if (
                prior_epoch["schema_version"] != expected_schema
                or prior_epoch["epoch"] != expected_schema
                or predecessor["implementation_mode"] != "parent_direct"
                or args.implementation_mode != "parent_direct"
                or prior_review_count != 1
                or (
                    expected_predecessor_reviews is not None
                    and prior_epoch["predecessor_review_count"] != expected_predecessor_reviews
                )
                or (
                    expected_predecessor_reviews is None
                    and not 1 <= prior_epoch["predecessor_review_count"] <= INDEPENDENT_REVIEW_LIMIT
                )
            ):
                raise StateError(
                    "owner resolution requires epoch three with exactly four prior reviews"
                    if resolution else
                    "fourth-review continuation requires epoch two with exactly three prior reviews"
                    if fourth else
                    "final continuation requires epoch one with one local review "
                    "and one or two original reviews"
                )
            authorization, authorization_digest = continuation_authorization_input(
                authorization_path, proposed_authorization
            )
            origin, origin_digest = read_state_with_digest(
                Path(args.epoch_zero_state), require_canonical=True
            )
            if resolution:
                chain_specs = [
                    (Path(args.epoch_one_state), 1, 1, 1),
                    (Path(args.epoch_two_state), 2, 2, 2),
                ]
            elif fourth:
                chain_specs = [(Path(args.epoch_one_state), 1, 1, 1)]
            else:
                chain_specs = []
            history = []
            edges = []
            successor_state = predecessor
            successor_epoch = prior_epoch
            successor_path = predecessor_path
            for middle_path, middle_schema, middle_index, middle_reviews in reversed(chain_specs):
                middle, middle_digest = read_state_with_digest(
                    middle_path, require_canonical=True
                )
                middle_epoch = execution_epoch(middle)
                if (
                    middle_epoch is None
                    or middle_epoch["schema_version"] != middle_schema
                    or middle_epoch["epoch"] != middle_index
                    or middle_epoch["predecessor_review_count"] != middle_reviews
                    or formal_review_count(middle) != 1
                    or middle["state"] != "descope_pending"
                    or middle["descope_pending_reason_codes"]
                    != ["parent_remediation_budget_exhausted"]
                    or middle["open_attempt_id"]
                    or middle_digest != successor_epoch["predecessor_state_digest"]
                    or middle["run_id"] != successor_epoch["predecessor_run_id"]
                    or middle["event_chain_digest"]
                    != successor_epoch["predecessor_event_chain_digest"]
                    or middle["source_head"] != successor_epoch["predecessor_source_head"]
                    or any(middle[key] != predecessor[key] for key in (
                        "plan_path", "plan_digest", "primary_invariant_digest", "implementation_mode",
                    ))
                ):
                    raise StateError(
                        "owner resolution differs from its bound stopped epoch history"
                        if resolution else
                        "fourth-review continuation differs from the bound epoch-one ledger"
                    )
                history.insert(0, middle)
                edges.insert(0, (middle, middle_digest, successor_state, successor_path))
                successor_state = middle
                successor_epoch = middle_epoch
                successor_path = middle_path
            origin_successor = successor_state
            origin_successor_epoch = successor_epoch
            history.insert(0, origin)
            edges.insert(0, (origin, origin_digest, origin_successor, successor_path))
            if (
                origin_digest != origin_successor_epoch["predecessor_state_digest"]
                or origin["run_id"] != origin_successor_epoch["predecessor_run_id"]
                or origin["event_chain_digest"] != origin_successor_epoch["predecessor_event_chain_digest"]
                or execution_epoch(origin) is None
                or execution_epoch(origin)["epoch"] != 0
                or formal_review_count(origin) != origin_successor_epoch["predecessor_review_count"]
                or any(origin[key] != origin_successor[key] for key in (
                    "plan_path", "plan_digest", "source_head",
                    "primary_invariant_digest", "implementation_mode",
                ))
            ):
                raise StateError("final continuation origin differs from the bound epoch-zero ledger")
            if (fourth or resolution) and (
                origin["state"] != "descope_pending"
                or origin["descope_pending_reason_codes"] != ["parent_remediation_budget_exhausted"]
                or origin["open_attempt_id"]
            ):
                raise StateError(
                    "owner resolution requires four closed stopped histories"
                    if resolution else
                    "fourth-review continuation requires three closed stopped histories"
                )
            reviewers = snapshot_reviewer_registry(Path(args.reviewer_registry))
            if fourth or resolution:
                validate_reviewer_registry_reference(
                    prior_epoch["reviewer_registry"], reviewers, exact=False
                )
            final_reference = authorization.get("reviewer_registry")
            validate_reviewer_registry_reference(final_reference, reviewers, exact=False)
            covered_admissions = reviewers["events"][:final_reference["event_count"]]
            for previous in (*history, predecessor):
                for event in previous["events"]:
                    if event["event_type"] != "parent_review" or not event["review_target_digest"]:
                        continue
                    if not any(
                        admission["execution_genesis_digest"] == previous["genesis_digest"]
                        and admission["plan_digest"] == previous["plan_digest"]
                        and admission["run_id"] == previous["run_id"]
                        and admission["event_id"] == event["event_id"]
                        and admission["review_receipt_digest"]
                        == event["independent_review_receipt_digest"]
                        for admission in covered_admissions
                    ):
                        raise StateError("final continuation registry omits a prior formal review")
            prior_review_count += prior_epoch["predecessor_review_count"]
        registry = read_continuation_registry(registry_path)
        if (
            registry["identity_digest"]
            != prior_epoch["continuation_registry_identity_digest"]
        ):
            raise StateError(
                "continuation registry differs from the predecessor execution"
            )
        if final:
            if (fourth or resolution) and any(
                execution_epoch(previous)["continuation_registry_identity_digest"]
                != registry["identity_digest"]
                for previous in history
            ):
                raise StateError("fourth-review continuation history uses a different registry")
            for older, older_digest, newer, newer_path in edges:
                newer_epoch = execution_epoch(newer)
                if newer_epoch is None or (
                    newer_epoch["continuation_registry_identity_digest"] != registry["identity_digest"]
                    or not any(
                        event["event_digest"] == newer_epoch["continuation_registry_event_digest"]
                        and event["child_genesis_digest"] == newer["genesis_digest"]
                        and event["child_run_id"] == newer["run_id"]
                        and event["child_state_path_digest"] == continuation_state_path_digest(newer_path)
                        and event["predecessor_state_digest"] == older_digest
                        and event["predecessor_genesis_digest"] == older["genesis_digest"]
                        and event["predecessor_event_chain_digest"] == older["event_chain_digest"]
                        and event["authorization_digest"] == newer_epoch["owner_authorization_digest"]
                        for event in registry["events"]
                    )
                ):
                    raise StateError("final continuation registry does not bind the prior continuation")
        if not final:
            authorization, authorization_digest = continuation_authorization_input(
                authorization_path, proposed_authorization
            )
        source_head = predecessor["source_head"]
        checked_authorization = authorization
        authorization_predecessor = predecessor
        if final:
            source_head = args.source_head
            expected_keys = CONTINUATION_AUTHORIZATION_KEYS | FINAL_CONTINUATION_FIELDS
            expected_authorization_schema = 3 if fourth else 2
            if resolution:
                expected_keys = expected_keys | OWNER_RESOLUTION_FIELDS
                expected_authorization_schema = OWNER_RESOLUTION_AUTHORIZATION_SCHEMA_VERSION
            if (
                set(authorization) != expected_keys
                or type(authorization["schema_version"]) is not int
                or authorization["schema_version"] != expected_authorization_schema
                or type(authorization["next_epoch"]) is not int
                or type(authorization["cumulative_review_limit"]) is not int
                or authorization["predecessor_source_head"] != predecessor["source_head"]
                or authorization["reviewer_registry"] != final_reference
                or not isinstance(source_head, str)
                or not re.fullmatch(r"[0-9a-f]{40}", source_head)
            ):
                raise StateError("final continuation authorization has an invalid binding")
            checked_authorization = {
                key: authorization[key] for key in CONTINUATION_AUTHORIZATION_KEYS
            }
            checked_authorization["schema_version"] = CONTINUATION_AUTHORIZATION_SCHEMA_VERSION
            authorization_predecessor = {**predecessor, "source_head": source_head}
        validate_continuation_authorization(
            checked_authorization,
            predecessor=authorization_predecessor,
            predecessor_state_digest=predecessor_digest,
            child_run_id=args.run_id,
            child_state_path_digest=continuation_state_path_digest(path),
            continuation_registry_identity_digest=registry["identity_digest"],
        )
        if args.plan != predecessor["plan_path"]:
            raise StateError("continuation plan path differs from the stopped execution")
        if args.implementation_mode != predecessor["implementation_mode"]:
            raise StateError("continuation implementation mode differs from the stopped execution")
        plan = Path(args.plan)
        plan_bytes = plan.read_bytes()
        if digest(plan_bytes) != predecessor["plan_digest"]:
            raise StateError("continuation plan digest differs from the stopped execution")
        if current_head(repository_root()) != source_head:
            raise StateError("continuation source HEAD differs from the stopped execution")
        if final:
            root = repository_root()
            guard = load_worktree_guard_module()
            ancestry = guard.git(
                root, "merge-base", "--is-ancestor", predecessor["source_head"], source_head,
                check=False,
            )
            if ancestry.returncode != 0:
                raise StateError("final continuation source is not a verified descendant")
            for commit in (predecessor["source_head"], source_head):
                committed = guard.git(
                    root, "cat-file", "blob", f"{commit}:{args.plan}", check=False,
                )
                if committed.returncode != 0 or committed.stdout != plan_bytes:
                    raise StateError("final continuation requires unchanged committed plan bytes")
        invariant = re.findall(
            r"^primary_invariant: (.+)$",
            plan_bytes.decode("utf-8"),
            flags=re.MULTILINE,
        )
        if (
            len(invariant) != 1
            or digest(invariant[0]) != predecessor["primary_invariant_digest"]
        ):
            raise StateError("continuation primary invariant differs from the stopped execution")
        resolution_fields: dict[str, Any] = {}
        if resolution:
            review = latest_formal_review(predecessor)
            if review is None:
                raise StateError("owner resolution requires a recorded fourth formal review")
            evidence, evidence_digest = read_private_json(
                Path(args.finding_evidence), "owner-resolution finding evidence"
            )
            if evidence_digest != authorization["finding_evidence_digest"]:
                raise StateError(
                    "owner-resolution authorization binds different finding evidence"
                )
            validate_owner_resolution_evidence(
                evidence, predecessor=predecessor, review=review
            )
            allowed_paths = validate_owner_resolution_paths(authorization["allowed_paths"])
            scope = plan_list_field({"plan_path": args.plan}, "write_scope")
            outside = [
                entry for entry in allowed_paths if not path_is_in_write_scope(entry, scope)
            ]
            if outside:
                raise StateError(
                    "owner-resolution allowed paths fall outside the plan write scope: "
                    + ", ".join(outside)
                )
            owner_resolution_diff_digest(repository_root(), source_head, allowed_paths)
            resolution_fields = {
                "finding_evidence_digest": evidence_digest,
                "allowed_paths": allowed_paths,
            }
        cloud_registry = None
        if review_mode(predecessor) == "delegated_cloud":
            if not getattr(args, "reviewer_registry", None):
                raise StateError("cloud continuation requires its bound reviewer registry")
            reviewers = snapshot_reviewer_registry(Path(args.reviewer_registry))
            require_cloud_registry_binding(predecessor, reviewers)
            cloud_registry = reviewer_registry_reference(reviewers)
        state = initial_state(
            run_id=args.run_id,
            plan_path=args.plan,
            plan_digest=predecessor["plan_digest"],
            source_head=source_head,
            invariant_digest=predecessor["primary_invariant_digest"],
            lifecycle_path=lifecycle_path,
            implementation_mode=args.implementation_mode,
            cloud_owner=predecessor.get("cloud_owner"),
            cloud_prior_usage=cloud_usage(predecessor) if review_mode(predecessor) == "delegated_cloud" else None,
            cloud_reviewer_registry=cloud_registry,
        )
        append_execution_epoch(
            state,
            {
                "schema_version": (
                    OWNER_RESOLUTION_EPOCH_SCHEMA_VERSION if resolution
                    else 3 if fourth else 2 if final else 1
                ),
                "epoch": (
                    OWNER_RESOLUTION_EPOCH if resolution
                    else 3 if fourth else 2 if final else 1
                ),
                "predecessor_state_digest": predecessor_digest,
                "predecessor_run_id": predecessor["run_id"],
                "predecessor_event_chain_digest": predecessor["event_chain_digest"],
                "predecessor_review_count": prior_review_count,
                "cumulative_review_limit": MAX_CUMULATIVE_REVIEWS,
                "owner_authorization_digest": authorization_digest,
                "continuation_registry_identity_digest": registry[
                    "identity_digest"
                ],
                "continuation_registry_event_digest": digest("pending"),
                **({
                    "predecessor_source_head": predecessor["source_head"],
                    "reviewer_registry": final_reference,
                } if final else {}),
                **resolution_fields,
            },
        )
        validate_state(state)
        if (fourth or resolution) and not path.exists() and any(
            admission["execution_genesis_digest"] == state["genesis_digest"]
            for admission in reviewers["events"]
        ):
            raise StateError("fourth-review continuation cannot recover an already reviewed child")
        if final:
            consumed_identity = canonical_digest({
                "plan_digest": predecessor["plan_digest"],
                "predecessor_run_id": predecessor["run_id"],
                "predecessor_genesis_digest": predecessor["genesis_digest"],
            })
            prior_consumption = registry["consumed"].get(consumed_identity)
            if (fourth or resolution) and prior_consumption is not None and not path.exists():
                raise StateError("fourth-review continuation cannot recover a missing consumed child")
            if path.exists() or path.is_symlink():
                if prior_consumption is None:
                    raise StateError("final continuation destination is already occupied")
                expected = json.loads(json.dumps(state))
                bind_continuation_registry_event(expected, prior_consumption["event_digest"])
                if read_state(path) != expected:
                    raise StateError("final continuation destination differs from exact recovery")
        if proposed_authorization is not None:
            # Derivation exercises the existing admission predicates but cannot
            # consume a predecessor or create a child execution.
            identity = canonical_digest({
                "plan_digest": predecessor["plan_digest"],
                "predecessor_run_id": predecessor["run_id"],
                "predecessor_genesis_digest": predecessor["genesis_digest"],
            })
            if identity in registry["consumed"] or path.exists():
                raise StateError("standing derivation requires an unused child and predecessor")
            return
        registry_event_digest = consume_continuation_authorization(
            registry_path,
            plan_digest=predecessor["plan_digest"],
            predecessor_state_digest=predecessor_digest,
            predecessor_run_id=predecessor["run_id"],
            predecessor_genesis_digest=predecessor["genesis_digest"],
            predecessor_event_chain_digest=predecessor["event_chain_digest"],
            authorization_digest=authorization_digest,
            child_run_id=args.run_id,
            child_state_path_digest=continuation_state_path_digest(path),
            child_genesis_digest=state["genesis_digest"],
            expected_registry_identity_digest=prior_epoch[
                "continuation_registry_identity_digest"
            ],
        )
        bind_continuation_registry_event(state, registry_event_digest)
        if final:
            publish_continuation_state(path, state, create_new=True)
        else:
            with with_lock(path) as state_lock:
                fcntl.flock(state_lock.fileno(), fcntl.LOCK_EX)
                publish_continuation_state(path, state, create_new=False)


def checkpoint_boundary_matches(state: dict[str, Any], boundary: str) -> bool:
    if boundary == "checked":
        return (
            state["implementation_mode"] == "parent_direct"
            and state["state"] == "active"
            and 1 <= state["authoritative_validation_events"] <= (2 if cloud_addition(state) else 1)
        ) or state["state"] == "accepted"
    if boundary in {"replanned", "replan_required"}:
        return state["state"] == "replan_required"
    if boundary == "repair_required":
        return state["state"] == "repair_required"
    return state["state"] == "diagnosis_required"


def append_checkpoint_event(
    state: dict[str, Any],
    *,
    event_type: str,
    checkpoint: dict[str, Any],
    successor: dict[str, str] | None = None,
    migration_source_digest: str = "",
) -> None:
    successor = successor or {
        "run_id": "",
        "plan_digest": "",
        "source_head": "",
        "primary_invariant_digest": "",
        "genesis_digest": "",
    }
    monotonic_ns = max(time.monotonic_ns(), state["last_monotonic_ns"] + 1)
    event = {
        "sequence": len(state["events"]) + 1,
        "event_id": {
            "session_checkpoint_emitted":
                f"checkpoint:{checkpoint['checkpoint_digest'][7:23]}",
            "session_checkpoint_claimed":
                f"checkpoint-claim:{successor['run_id']}",
            "session_checkpoint_migrated":
                f"checkpoint-migrate:{checkpoint['checkpoint_digest'][7:23]}",
            "predecessor_checkpoint_bound":
                f"checkpoint-bound:{checkpoint['checkpoint_digest'][7:23]}",
        }[event_type],
        "event_type": event_type,
        "implementation_mode": state["implementation_mode"],
        "invariant_digests": [],
        "finding_severities": [],
        "independent_review_receipt_digest": "",
        "repair_classification": {},
        "repair_evidence_digest": "",
        "candidate_lifecycle_digest": "",
        "attempt_id": "",
        "attempt_kind": "",
        "candidate_digest": checkpoint["checkpoint_digest"],
        "review_outcome": "",
        "review_reason_code": "",
        "review_author": "",
        "review_evidence_digest": "",
        "review_target_digest": (
            migration_source_digest or checkpoint["checkpoint_digest"]
        ),
        "predecessor_plan_digest": "",
        "predecessor_accepted_candidate_digest": "",
        "predecessor_closing_event_digest": "",
        "predecessor_accepted_source_head": "",
        "accepted_source_head": "",
        "successor_run_id": successor["run_id"],
        "successor_plan_digest": successor["plan_digest"],
        "successor_source_head": successor["source_head"],
        "successor_primary_invariant_digest": successor["primary_invariant_digest"],
        "successor_genesis_digest": successor["genesis_digest"],
        "elapsed_seconds": 0.0,
        "monotonic_ns": monotonic_ns,
        "previous_event_digest": state["event_chain_digest"],
    }
    event["event_digest"] = digest(
        json.dumps(event, sort_keys=True, separators=(",", ":"))
    )
    state["events"].append(event)
    state["last_monotonic_ns"] = monotonic_ns
    state["event_chain_digest"] = event["event_digest"]
    for key, value in derive_summary(state["events"]).items():
        state[key] = value
    validate_state(state)


def bind_checkpoint_to_successor_state(
    state: dict[str, Any],
    checkpoint: dict[str, Any],
) -> None:
    require_checkpoint_mode(checkpoint, state)
    claims = [
        event for event in state["events"]
        if event["event_type"] == "predecessor_checkpoint_bound"
    ]
    if claims:
        if (
            len(claims) != 1
            or claims[0]["candidate_digest"] != checkpoint["checkpoint_digest"]
        ):
            raise StateError("execution ledger is already bound to another checkpoint")
        return
    append_checkpoint_event(
        state,
        event_type="predecessor_checkpoint_bound",
        checkpoint=checkpoint,
        successor=checkpoint_successor_claim(state),
    )


def create_session_checkpoint(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    registry_path = Path(args.reviewer_registry)
    with (
        with_lock(state_path) as state_lock,
        with_lock(registry_path) as registry_lock,
    ):
        fcntl.flock(state_lock.fileno(), fcntl.LOCK_EX)
        fcntl.flock(registry_lock.fileno(), fcntl.LOCK_SH)
        create_session_checkpoint_locked(args)


def create_session_checkpoint_locked(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_state(state_path)
    require_addition_execution_context(state)
    if state["run_id"] != args.run_id:
        raise StateError("run_id mismatch")
    if any(
        event["event_type"] == "session_checkpoint_emitted"
        for event in state["events"]
    ):
        raise StateError("execution boundary already emitted a session checkpoint")
    if len(state["events"]) > MAX_EVENTS - 3:
        raise StateError(
            "session checkpoint requires reserved event capacity for emission and claims"
        )
    checkpoint_source_head = execution_value(state, "source_head")
    if args.boundary == "checked":
        root = repository_root()
        plan = root / state["plan_path"]
        if digest(plan.read_bytes()) != execution_value(state, "plan_digest"):
            raise StateError("execution plan differs from the checkpoint baseline")
        require_clean_repository(root)
        checkpoint_source_head = current_head(root)
        if state["implementation_mode"] == "parent_direct":
            require_predecessor_ancestry(execution_value(state, "source_head"), checkpoint_source_head)
        elif checkpoint_source_head != state["accepted_source_head"]:
            raise StateError("accepted candidate source HEAD differs from the checkpoint source")
    else:
        require_repository_baseline(state)
    if not checkpoint_boundary_matches(state, args.boundary):
        raise StateError("execution state does not match the requested checkpoint boundary")
    if review_mode(state) == "delegated_cloud":
        resources = cloud_unknown_resources()
        if args.resource_manifest:
            raise StateError("cloud checkpoint does not reinterpret native resource manifests")
    else:
        if not args.resource_manifest:
            raise StateError("session checkpoint requires one resource manifest")
        resources = resource_observations_from_manifest(Path(args.resource_manifest))
    checkpoint_identity = resources["root_session_identity"]
    review_events = [
        event for event in state["events"]
        if event["event_type"] == "parent_review"
    ]
    accepted_identity = ""
    required_review_target = ""
    final_patch = b""
    if args.boundary == "checked" and state["implementation_mode"] == "candidate":
        accepted = next(
            event for event in reversed(state["events"])
            if event["event_type"] == "attempt_closed"
            and event["review_outcome"] == "accepted"
        )
        required_review_target = accepted["review_target_digest"]
        accepted_identity = review_candidate_identity_digest(
            accepted["attempt_id"],
            accepted["candidate_digest"],
            required_review_target,
        )
    elif args.boundary == "checked" and state["implementation_mode"] == "parent_direct":
        final_patch = require_commit_within_write_scope(
            root,
            execution_value(state, "source_head"),
            checkpoint_source_head,
            plan_write_scope(state),
        )
        required_review_target = digest(final_patch)
    if review_mode(state) == "delegated_cloud" and args.boundary == "checked":
        require_cloud_completion(state, required_review_target)
    reviewer_sessions: list[str] = []
    review_receipt_digests: list[str] = []
    checkpoint_review_target = ""
    for receipt_path in args.review_receipt or []:
        receipt_file = Path(receipt_path)
        receipt = validate_review_receipt(
            read_bounded_json(
                receipt_file,
                "review receipt",
                outside_repository=True,
            ),
            execution_value(state, "plan_digest"),
        )
        if checkpoint_review_target and receipt["review_target_digest"] != checkpoint_review_target:
            raise StateError("checkpoint review receipts must describe one accepted candidate")
        if required_review_target and receipt["review_target_digest"] != required_review_target:
            raise StateError("checkpoint review receipt differs from the checked target")
        checkpoint_review_target = receipt["review_target_digest"]
        require_receipt_mode(receipt, state)
        reviewer_sessions.append(receipt_identity(receipt))
        review_receipt_digests.append(file_digest(receipt_file))
    if len(reviewer_sessions) != len(set(reviewer_sessions)):
        raise StateError("reviewer session replay is not allowed")
    if args.boundary == "checked" and not reviewer_sessions:
        raise StateError("checked checkpoint requires at least one bounded review receipt")
    recorded_review_receipts = [
        event["independent_review_receipt_digest"]
        for event in state["events"]
        if event["event_type"] == "parent_review"
        and event["independent_review_receipt_digest"]
        and (
            event["candidate_lifecycle_digest"] == accepted_identity
            if accepted_identity
            else event.get("review_target_digest", "") == checkpoint_review_target
        )
    ]
    if review_receipt_digests != recorded_review_receipts:
        raise StateError("checkpoint review receipts differ from the execution review history")
    registry = read_reviewer_registry(Path(args.reviewer_registry))
    if review_mode(state) == "delegated_cloud":
        require_cloud_registry_binding(state, registry)
    all_review_events = [
        event for event in state["events"]
        if event["event_type"] == "parent_review"
        and event["independent_review_receipt_digest"]
    ]
    registry_events = [
        event for event in registry["events"]
        if event["plan_digest"] == execution_value(state, "plan_digest")
        and event["run_id"] == state["run_id"]
        and event["execution_genesis_digest"] == state["genesis_digest"]
        and event.get("purpose", "review") == "review"
    ]
    if len(registry_events) != len(all_review_events):
        raise StateError("reviewer registry differs from the execution review history")
    registry_by_receipt = {
        event["review_receipt_digest"]: event for event in registry_events
    }
    for review_event in all_review_events:
        admission = registry_by_receipt.get(
            review_event["independent_review_receipt_digest"]
        )
        if admission is None or admission["event_id"] != review_event["event_id"]:
            raise StateError("reviewer registry admission differs from the bounded review")
        require_receipt_mode(admission, state)
    for receipt_digest, reviewer_session in zip(
        review_receipt_digests,
        reviewer_sessions,
        strict=True,
    ):
        admission = registry_by_receipt.get(receipt_digest)
        if (
            admission is None
            or (("delegated_cloud", canonical_digest(admission["cloud_source_identity"]))
                if review_mode(admission) == "delegated_cloud" else ("native", admission["reviewer_session_digest"])) != reviewer_session
        ):
            raise StateError("reviewer registry admission differs from the bounded review")
    if args.boundary == "checked" and state["implementation_mode"] == "parent_direct":
        if not review_events or digest(final_patch) != review_events[-1]["review_target_digest"]:
            raise StateError("checked parent-direct diff differs from the reviewed target")
        if set(review_events[-1]["finding_severities"]) & {"High", "Medium"}:
            raise StateError("checked parent-direct review has unresolved findings")
    if args.boundary == "checked" and state["implementation_mode"] == "candidate":
        if not any(
            event["candidate_lifecycle_digest"] == accepted_identity
            for event in review_events
        ):
            raise StateError("accepted candidate identity lacks a bounded review")
    checkpoint = {
        "schema_version": SESSION_CHECKPOINT_SCHEMA_VERSION,
        "plan_path": state["plan_path"],
        "plan_digest": execution_value(state, "plan_digest"),
        "source_head": checkpoint_source_head,
        "run_id": state["run_id"],
        "execution_state": state["state"],
        "execution_event_chain_digest": state["event_chain_digest"],
        "boundary": args.boundary,
        "root_session_identity": checkpoint_identity,
        "resource_observations": resources,
        "reviewer_registry": reviewer_registry_reference(registry),
        "checkpoint_digest": "",
        "successor_claim": None,
    }
    if review_mode(state) == "delegated_cloud":
        checkpoint.update({"schema_version": 3, "review_mode": "delegated_cloud",
                           "owner_selection_digest": execution_value(state, "cloud_owner_digest")})
    checkpoint["checkpoint_digest"] = checkpoint_payload_digest(checkpoint)
    validate_session_checkpoint(checkpoint)
    output = Path(args.output)
    require_outside_repository(output, "session checkpoint")
    current = read_state(state_path)
    if current["event_chain_digest"] != checkpoint["execution_event_chain_digest"]:
        raise StateError("execution ledger changed while issuing the session checkpoint")
    if any(
        event["event_type"] == "successor_claimed"
        for event in current["events"]
    ):
        raise StateError("execution boundary is already claimed by a successor")
    if any(
        event["event_type"] == "session_checkpoint_emitted"
        for event in current["events"]
    ):
        raise StateError("execution boundary already emitted a session checkpoint")
    append_checkpoint_event(
        current,
        event_type="session_checkpoint_emitted",
        checkpoint=checkpoint,
    )
    if output.exists() or output.is_symlink():
        if read_session_checkpoint(output) != checkpoint:
            raise StateError("session checkpoint output already exists with other bytes")
    else:
        atomic_write(output, checkpoint)
    atomic_write(state_path, current)


def verify_session_checkpoint(args: argparse.Namespace) -> None:
    checkpoint = read_session_checkpoint(Path(args.checkpoint))
    state = read_state(Path(args.state))
    require_receipt_mode(checkpoint, state)
    issued = [
        event for event in state["events"]
        if event["event_type"] in {
            "session_checkpoint_emitted", "session_checkpoint_migrated",
        }
        and event["candidate_digest"] == checkpoint["checkpoint_digest"]
        and (
            event["previous_event_digest"] == checkpoint["execution_event_chain_digest"]
            or event["event_type"] == "session_checkpoint_migrated"
        )
    ]
    if len(issued) != 1:
        raise StateError("session checkpoint is not issued by the execution ledger")


def claim_session_checkpoint(
    path: Path,
    predecessor_state_path: Path,
    successor: dict[str, Any],
    successor_root_session: dict[str, Any],
    reviewer_registry_path: Path,
) -> None:
    if review_mode(successor) == "native" and successor_root_session["status"] != "observed":
        raise StateError("successor root-session identity is not observed")
    with with_lock(predecessor_state_path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        predecessor_state = read_state(predecessor_state_path)
        checkpoint = read_session_checkpoint(path)
        require_checkpoint_mode(checkpoint, successor)
        require_receipt_mode(checkpoint, predecessor_state)
        registry = snapshot_reviewer_registry(reviewer_registry_path)
        validate_reviewer_registry_reference(
            checkpoint["reviewer_registry"],
            registry,
            exact=True,
        )
        if (
            checkpoint["plan_digest"] != execution_value(predecessor_state, "plan_digest")
            or checkpoint["plan_path"] != predecessor_state["plan_path"]
        ):
            raise StateError("session checkpoint differs from the predecessor execution ledger")
        predecessor_identity = checkpoint["root_session_identity"]
        if review_mode(successor) == "native" and predecessor_identity["status"] != "observed":
            raise StateError("predecessor root-session identity is not observed")
        if review_mode(successor) == "native" and predecessor_identity["digest"] == successor_root_session["digest"]:
            raise StateError("successor plan cannot start in the checkpointed root session")
        if checkpoint["plan_path"] == successor["plan_path"]:
            raise StateError("session checkpoint must cross a numbered-plan boundary")
        require_predecessor_ancestry(checkpoint["source_head"], successor["source_head"])
        claim = checkpoint_successor_claim(successor)
        checkpoint_claims = [
            event for event in predecessor_state["events"]
            if event["event_type"] == "session_checkpoint_claimed"
            and event["candidate_digest"] == checkpoint["checkpoint_digest"]
        ]
        if checkpoint_claims:
            prior = checkpoint_claims[0]
            prior_claim = {
                "run_id": prior["successor_run_id"],
                "plan_digest": prior["successor_plan_digest"],
                "source_head": prior["successor_source_head"],
                "primary_invariant_digest": prior["successor_primary_invariant_digest"],
                "genesis_digest": prior["successor_genesis_digest"],
            }
            if prior_claim != claim:
                raise StateError("session checkpoint is already claimed by another successor")
            return
        emitted = [
            event for event in predecessor_state["events"]
            if event["event_type"] in {
                "session_checkpoint_emitted", "session_checkpoint_migrated",
            }
            and event["candidate_digest"] == checkpoint["checkpoint_digest"]
            and (
                event["previous_event_digest"] == checkpoint["execution_event_chain_digest"]
                or event["event_type"] == "session_checkpoint_migrated"
            )
        ]
        if len(emitted) != 1:
            raise StateError("session checkpoint lacks one ledger issuance event")
        append_checkpoint_event(
            predecessor_state,
            event_type="session_checkpoint_claimed",
            checkpoint=checkpoint,
            successor=claim,
        )
        atomic_write(predecessor_state_path, predecessor_state)


def require_claimed_session_checkpoint(
    checkpoint: dict[str, Any],
    predecessor_state_path: Path,
    successor: dict[str, Any],
) -> None:
    with with_lock(predecessor_state_path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_SH)
        predecessor = read_state(predecessor_state_path)
    if (
        checkpoint["plan_digest"] != execution_value(predecessor, "plan_digest")
        or checkpoint["plan_path"] != predecessor["plan_path"]
    ):
        raise StateError("review predecessor checkpoint differs from its execution ledger")
    identity = successor_identity(successor)
    matching_claims = [
        event for event in predecessor["events"]
        if event["event_type"] == "session_checkpoint_claimed"
        and event["candidate_digest"] == checkpoint["checkpoint_digest"]
        and all(event[field] == value for field, value in identity.items())
    ]
    if len(matching_claims) != 1:
        raise StateError("review predecessor checkpoint is not claimed by this execution")


def path_is_in_write_scope(path: str, write_scope: list[str]) -> bool:
    return any(
        path == allowed.rstrip("/") or path.startswith(allowed.rstrip("/") + "/")
        for allowed in write_scope
    )


def require_commit_within_write_scope(
    root: Path, baseline: str, checked_head: str, write_scope: list[str]
) -> bytes:
    changed = git_output(
        root, "diff", "--name-only", "-z", baseline, checked_head, "--"
    ).decode("utf-8").split("\0")
    outside = [
        path for path in changed if path and not path_is_in_write_scope(path, write_scope)
    ]
    if outside:
        raise StateError(
            "checked parent-direct commit changes paths outside write_scope: "
            + ", ".join(outside)
        )
    return git_output(
        root, "diff", "--binary", "--full-index", baseline, checked_head, "--"
    )


def parent_direct_review_identity(
    state: dict[str, Any],
) -> tuple[str, str, bytes]:
    root = repository_root()
    require_repository_baseline(state)
    patch = git_output(
        root,
        "diff",
        "--binary",
        "--full-index",
        execution_value(state, "source_head"),
        "--",
        *plan_write_scope(state),
    )
    if not patch:
        raise StateError("parent-direct review requires an admitted write-scope diff")
    target = digest(patch)
    lifecycle = {
        "implementation_mode": "parent_direct",
        "source_head": execution_value(state, "source_head"),
        "admitted_diff_digest": target,
    }
    raw = parent_direct_lifecycle_bytes(lifecycle)
    return target, digest(raw), raw


def materialize_parent_direct_lifecycle(
    state: dict[str, Any],
    lifecycle_path: Path,
    *,
    expected_identity: str,
    expected: bytes,
    allow_update: bool,
) -> str:
    require_lifecycle_identity(state, state["run_id"], lifecycle_path)
    require_outside_repository(lifecycle_path, "parent-direct lifecycle state")
    require_digest(expected_identity, "parent-direct lifecycle identity")
    validate_parent_direct_lifecycle(expected, state)
    if digest(expected) != expected_identity:
        raise StateError("parent-direct lifecycle identity mismatch")
    _target, current_identity, current = parent_direct_review_identity(state)
    if current_identity != expected_identity or current != expected:
        raise StateError(
            "parent-direct write-scope diff changed before lifecycle publication"
        )
    if lifecycle_path.exists() or lifecycle_path.is_symlink():
        raw = read_external_artifact(
            lifecycle_path, "parent-direct lifecycle state"
        )
        if raw == expected:
            return expected_identity
        validate_parent_direct_lifecycle(raw, state)
        if not allow_update:
            raise StateError(
                "parent-direct lifecycle record differs from the current reviewed target"
            )
        atomic_write_private_bytes(lifecycle_path, expected, create_new=False)
    else:
        atomic_write_private_bytes(lifecycle_path, expected, create_new=True)
    if file_digest(lifecycle_path) != expected_identity:
        raise StateError("parent-direct lifecycle record publication mismatch")
    return expected_identity


def verify_parent_direct_lifecycle(
    state: dict[str, Any], lifecycle_path: Path
) -> str:
    require_lifecycle_identity(state, state["run_id"], lifecycle_path)
    if not lifecycle_path.exists() and not lifecycle_path.is_symlink():
        raise StateError("parent-direct lifecycle state is unavailable")
    raw = read_external_artifact(
        lifecycle_path, "parent-direct lifecycle state"
    )
    validate_parent_direct_lifecycle(raw, state)
    return digest(raw)


def latest_recorded_lifecycle_digest(state: dict[str, Any]) -> str:
    latest_start = max(
        (
            index for index, event in enumerate(state["events"])
            if event["event_type"] == "writable_attempt_started"
        ),
        default=-1,
    )
    recorded = [
        event["candidate_lifecycle_digest"]
        for event in state["events"][latest_start + 1:]
        if event["candidate_lifecycle_digest"]
    ]
    return recorded[-1] if recorded else ""


def latest_parent_direct_review_digest(state: dict[str, Any]) -> str:
    reviewed = [
        event["candidate_lifecycle_digest"]
        for event in state["events"]
        if (
            event["event_type"] == "parent_review"
            and event["implementation_mode"] == "parent_direct"
            and event["candidate_lifecycle_digest"]
        )
    ]
    if not reviewed:
        raise StateError(
            "legacy parent-direct lifecycle recovery requires a recorded parent review"
        )
    return reviewed[-1]


def latest_formal_parent_direct_review_digest(state: dict[str, Any]) -> str:
    reviewed = [
        event["candidate_lifecycle_digest"]
        for event in state["events"]
        if (
            event["event_type"] == "parent_review"
            and event["implementation_mode"] == "parent_direct"
            and event["candidate_lifecycle_digest"]
            and event["review_target_digest"]
        )
    ]
    if not reviewed:
        raise StateError(
            "current parent-direct diff lacks a matching recorded formal review"
        )
    return reviewed[-1]


def recover_parent_direct_lifecycle(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    lifecycle_path = Path(args.lifecycle_state)
    source_path = Path(args.continuation_registry)
    with with_lock(state_path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(state_path)
        if state["run_id"] != args.run_id:
            raise StateError("run_id mismatch")
        if state["implementation_mode"] != "parent_direct":
            raise StateError("lifecycle recovery requires parent-direct execution")
        if state["state"] == "active":
            raise StateError("lifecycle recovery requires a stopped historical execution")
        require_lifecycle_identity(state, args.run_id, lifecycle_path)
        if lifecycle_path.exists() or lifecycle_path.is_symlink():
            raise StateError("bound lifecycle state is already occupied")
        registry = read_continuation_registry(source_path)
        epoch = execution_epoch(state)
        if (
            epoch is None
            or epoch["continuation_registry_identity_digest"]
            != registry["identity_digest"]
        ):
            raise StateError(
                "continuation registry differs from the execution epoch"
            )
        raw = read_external_artifact(
            source_path, "legacy continuation registry"
        )
        validate_legacy_parent_direct_lifecycle(raw, state)
        latest = latest_recorded_lifecycle_digest(state)
        if not latest or digest(raw) != latest:
            raise StateError(
                "continuation registry digest does not match the latest lifecycle event"
            )
        latest_parent_direct_review_digest(state)
        atomic_write_private_bytes(lifecycle_path, raw, create_new=True)
        if file_digest(lifecycle_path) != latest:
            raise StateError("legacy parent-direct lifecycle recovery mismatch")
        print(json.dumps({
            "record_type": "legacy_parent_direct_lifecycle_recovery",
            "schema_version": 1,
            "run_id": state["run_id"],
            "lifecycle_identity_digest": state[
                "candidate_lifecycle_identity_digest"
            ],
            "recovered_lifecycle_digest": latest,
            "continuation_registry_identity_digest": registry["identity_digest"],
            "ledger_rewritten": False,
        }, sort_keys=True))


def candidate_review_identity(
    state: dict[str, Any], lifecycle_path: Path, manifest_path: Path
) -> tuple[str, str, str, str, list[str]]:
    attempt_id = state["open_attempt_id"]
    if not attempt_id:
        raise StateError("candidate review requires one open writable attempt")
    raw = read_external_artifact(lifecycle_path, "candidate lifecycle state")
    lifecycle_digest = digest(raw)
    try:
        candidate_digest = f"sha256:{json.loads(raw)['current_manifest_digest']}"
    except (KeyError, TypeError, ValueError) as exc:
        raise StateError("candidate lifecycle state is invalid JSON") from exc
    lifecycle = load_candidate_lifecycle_for_close(
        lifecycle_path,
        state["run_id"],
        attempt_id,
        lifecycle_digest,
        candidate_digest,
    )
    if lifecycle["phase"] != "admitted":
        raise StateError("candidate review requires the admitted lifecycle phase")
    worker = load_sandboxed_worker_module()
    try:
        verified = worker.verify_candidate_manifest(
            repo_root=repository_root(),
            git_bin="git",
            planlib=worker.load_planlib(),
            manifest_path=manifest_path,
            expected_plan=state["plan_path"],
            require_applicable=True,
            require_clean=True,
        )
    except worker.RunnerError as exc:
        raise StateError(f"candidate manifest failed admission verification: {exc}") from exc
    if verified["manifest_digest"] != candidate_digest.removeprefix("sha256:"):
        raise StateError("verified candidate manifest differs from the lifecycle leaf")
    manifest = verified["manifest"]
    if manifest.get("plan_execution_attempt_id") != attempt_id:
        raise StateError("verified candidate manifest attempt differs from the open attempt")
    if lifecycle["current_patch_digest"] != verified["patch_digest"]:
        raise StateError("verified candidate patch differs from the lifecycle leaf")
    target = f"sha256:{verified['patch_digest']}"
    identity = review_candidate_identity_digest(
        attempt_id,
        candidate_digest,
        target,
    )
    return (
        target,
        identity,
        attempt_id,
        candidate_digest,
        [f"sha256:{verified['worker_completion_receipt_digest']}"],
    )


def print_review_route_packet(args: argparse.Namespace) -> None:
    state = read_state(Path(args.state))
    if state["run_id"] != args.run_id:
        raise StateError("run_id mismatch")
    if state["state"] != "active":
        raise StateError(stopped_message(state))
    if execution_epoch(state) is None:
        raise StateError("legacy execution ledger does not require a review-route check")
    require_repository_baseline(state)
    packet = review_route_probe_packet(state)
    print(f"ReviewPacket: {canonical_digest(packet)}")
    print(json.dumps(packet, sort_keys=True, separators=(",", ":")))


def record_review_route_check(args: argparse.Namespace) -> None:
    path = Path(args.state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        if state["run_id"] != args.run_id:
            raise StateError("run_id mismatch")
        if state["state"] != "active":
            raise StateError(stopped_message(state))
        if execution_epoch(state) is None:
            raise StateError("legacy execution ledger does not require a review-route check")
        if any(event["event_type"] == "review_route_checked" for event in state["events"]):
            raise StateError("review-route check is already recorded")
        if any(event["event_type"] == "writable_attempt_started" for event in state["events"]):
            raise StateError("review-route check must be recorded before any writable attempt")
        require_group_execution_permit(state["plan_path"], "execution", args)
        require_repository_baseline(state)
        if review_mode(state) == "delegated_cloud":
            raise StateError("cloud route requires cloud-result and parent public captures")
        manifest = Path(args.probe_manifest)
        manifest_digest = review_route_manifest_digest(manifest)
        observations = resource_observations_from_manifest(manifest)
        session_digest = observations["root_session_identity"]["digest"]
        packet_digest = canonical_digest(review_route_probe_packet(state))
        review_turn_zero_from_manifest(
            manifest, session_digest, packet_digest, args.inheritance_evidence_digest
        )
        if review_route_manifest_digest(manifest) != manifest_digest:
            raise StateError("review-route manifest changed during verification")
        evidence = {
            "schema_version": 1,
            "probe_packet_digest": packet_digest,
            "manifest_digest": manifest_digest,
            "reviewer_session_digest": session_digest,
            "inheritance_evidence_digest": args.inheritance_evidence_digest,
            "inherited_turns": 0,
            "tool_call_count": observations["metrics"]["tool_call_count"]["value"],
        }
        validate_review_route_evidence(evidence, state)
        event = empty_execution_event(
            state, event_id=args.event_id, event_type="review_route_checked"
        )
        event["review_route_evidence"] = evidence
        event["event_digest"] = canonical_digest(event)
        state["events"].append(event)
        state["last_monotonic_ns"] = event["monotonic_ns"]
        state["event_chain_digest"] = event["event_digest"]
        validate_state(state)
        atomic_write(path, state)


def record_adversarial_preflight(args: argparse.Namespace) -> None:
    path = Path(args.state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        if state["run_id"] != args.run_id:
            raise StateError("run_id mismatch")
        if state["implementation_mode"] != args.implementation_mode:
            raise StateError("preflight implementation mode differs from the execution ledger")
        if state["state"] != "active":
            raise StateError(stopped_message(state))
        if execution_epoch(state) is None:
            raise StateError("legacy execution ledger does not require adversarial preflight")
        require_repository_baseline(state)
        if args.implementation_mode == "candidate":
            if not args.candidate_manifest:
                raise StateError("candidate preflight requires the admitted candidate manifest")
            (
                review_target,
                review_identity,
                attempt_id,
                candidate_digest,
                _worker_receipts,
            ) = candidate_review_identity(
                state,
                Path(args.lifecycle_state),
                Path(args.candidate_manifest),
            )
        else:
            if args.candidate_manifest:
                raise StateError("parent-direct preflight cannot use a candidate manifest")
            review_target, review_identity, lifecycle_bytes = (
                parent_direct_review_identity(state)
            )
            attempt_id = ""
            candidate_digest = ""
        evidence, _evidence_digest = read_private_json(
            Path(args.preflight_evidence),
            "adversarial preflight evidence",
        )
        validate_preflight_evidence(
            evidence,
            state=state,
            review_target=review_target,
            review_identity=review_identity,
            expected_specification_digests=applicable_specification_digests(state),
        )
        if any(
            event["event_type"] == "adversarial_preflight"
            and event["review_target_digest"] == review_target
            and event["candidate_lifecycle_digest"] == review_identity
            for event in state["events"]
        ):
            raise StateError("adversarial preflight for this review target already exists")
        event = empty_execution_event(
            state,
            event_id=args.event_id,
            event_type="adversarial_preflight",
            candidate_lifecycle_digest=review_identity,
            attempt_id=attempt_id,
            candidate_digest=candidate_digest,
            review_target_digest=review_target,
        )
        event["preflight_evidence"] = evidence
        event["preflight_evidence_digest"] = canonical_digest(evidence)
        event["event_digest"] = canonical_digest(
            {key: event[key] for key in event if key != "event_digest"}
        )
        state["events"].append(event)
        state["last_monotonic_ns"] = event["monotonic_ns"]
        state["event_chain_digest"] = event["event_digest"]
        for key, value in derive_summary(state["events"]).items():
            state[key] = value
        validate_state(state)
        if args.implementation_mode == "parent_direct":
            materialized = materialize_parent_direct_lifecycle(
                state,
                Path(args.lifecycle_state),
                expected_identity=review_identity,
                expected=lifecycle_bytes,
                allow_update=True,
            )
            if materialized != review_identity:
                raise StateError("parent-direct lifecycle identity mismatch")
        atomic_write(path, state)


def spend_group_member_review(args: argparse.Namespace) -> None:
    """Spend the group review budget before this ledger records a member review.

    The execution ledger and the group authority must describe one review
    history, so a member cannot take a second pre-handoff review by recording
    it only here. The group budget is taken first, which keeps the documented
    lock order and leaves an interrupted review spent rather than repeatable.
    """

    module = load_parallel_plan_module()
    root = repository_root()
    state = read_state(Path(args.state))
    plan_path = state["plan_path"]
    try:
        enrolment = module.session_enrolment(root, plan_path)
    except module.GroupError as exc:
        raise StateError(str(exc)) from exc
    if enrolment is None:
        return
    group_state = getattr(args, "group_state", None)
    if group_state is None:
        raise StateError(
            f"{plan_path} is a parent-direct session group member; recording its "
            "formal review requires the live session group state that owns its "
            "review budget"
        )
    receipt = validate_review_receipt(
        read_bounded_json(
            Path(args.review_receipt), "review receipt", outside_repository=True
        ),
        state["plan_digest"],
    )
    registry = reviewer_registry_reference(
        read_reviewer_registry(Path(args.reviewer_registry))
    )
    try:
        module.spend_member_review(
            root,
            Path(group_state),
            plan_path,
            assembly_record_digest=receipt["review_target_digest"],
            registry_path_digest=registry["path_digest"],
            registry_event_count=registry["event_count"],
            registry_event_chain_digest=registry["event_chain_digest"],
            integration_session_id=getattr(args, "integration_session_id", None),
            integration_session_pid=getattr(args, "integration_session_pid", None),
        )
    except module.GroupError as exc:
        raise StateError(str(exc)) from exc


def record_bounded_review(args: argparse.Namespace) -> None:
    if review_mode(read_state(Path(args.state))) == "delegated_cloud":
        raise StateError("cloud run requires cloud-result, never native review manifests")
    if args.implementation_mode == "candidate":
        if not args.candidate_manifest:
            raise StateError("candidate review requires the admitted candidate manifest")
    elif args.candidate_manifest:
        raise StateError("parent-direct review cannot use a candidate manifest")
    record_event(argparse.Namespace(
        state=args.state,
        run_id=args.run_id,
        event_id=args.event_id,
        event_type="parent_review",
        implementation_mode=args.implementation_mode,
        invariant_digest=args.invariant_digest,
        finding_severity=args.finding_severity,
        independent_review_receipt_digest="",
        repair_evidence_file=None,
        validation_report=None,
        diagnosis_evidence_file=None,
        candidate_lifecycle_digest="",
        review_target_digest="",
        review_attempt_id="",
        review_candidate_digest="",
        bounded_review=True,
        review_receipt=args.review_receipt,
        review_resource_manifest=args.review_resource_manifest,
        candidate_manifest=args.candidate_manifest,
        predecessor_state=args.predecessor_state,
        predecessor_checkpoint=args.predecessor_checkpoint,
        reviewer_registry=args.reviewer_registry,
        lifecycle_state=args.lifecycle_state,
        elapsed_seconds=args.elapsed_seconds,
        group_state=getattr(args, "group_state", None),
    ))


def trigger(state: dict[str, Any], reason: str) -> None:
    state["state"] = "replan_required"
    if reason not in state["replan_reason_codes"]:
        state["replan_reason_codes"].append(reason)


def require_independent_repair(state: dict[str, Any]) -> None:
    state["state"] = "repair_required"
    if "independent_repair_required" not in state["repair_reason_codes"]:
        state["repair_reason_codes"].append("independent_repair_required")


def stopped_message(state: dict[str, Any]) -> str:
    if state["state"] == "replan_required":
        return "plan execution is stopped for restructuring"
    if state["state"] == "descope_required":
        return "plan execution is stopped for a bounded acceptance reduction"
    if state["state"] == "descope_pending":
        return (
            "plan execution is stopped pending a bounded descope classification "
            "or hard drift escalation"
        )
    if state["state"] == "accepted":
        return "plan execution is closed with an accepted candidate"
    if state["state"] == "rejected":
        return "plan execution is closed with a rejected candidate"
    if state["state"] == "diagnosis_required":
        return "plan execution is stopped pending confirmed failure diagnosis"
    return "plan execution is stopped for an independent repair"


def record_event(args: argparse.Namespace) -> None:
    path = Path(args.state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        if state["run_id"] != args.run_id:
            raise StateError("run_id mismatch")
        if state["implementation_mode"] != args.implementation_mode:
            raise StateError("event implementation mode differs from the execution ledger")
        if (
            args.event_type == "parent_review"
            and owner_resolution_epoch(state) is not None
        ):
            raise StateError(
                "owner resolution admits no review; record the owner acceptance instead"
            )
        if state["state"] == "active":
            if args.event_type == "failure_diagnosis":
                raise StateError("failure diagnosis requires an authoritative failure")
            if args.event_type == "repair_classification":
                raise StateError("repair classification requires a confirmed failure diagnosis")
        elif state["state"] == "diagnosis_required":
            if args.event_type not in {"failure_diagnosis", "repair_classification"}:
                raise StateError(stopped_message(state))
            if args.event_type == "failure_diagnosis" and confirmed_diagnosis_invariant(state):
                raise StateError("confirmed failure diagnosis already exists")
            diagnosis_attempts = sum(
                event["event_type"] == "failure_diagnosis" for event in state["events"]
            )
            if args.event_type == "failure_diagnosis" and diagnosis_attempts >= MAX_DIAGNOSIS_ATTEMPTS:
                raise StateError("failure diagnosis attempt budget is exhausted")
            if args.event_type == "repair_classification" and not confirmed_diagnosis_invariant(state):
                raise StateError("repair classification requires a confirmed failure diagnosis")
        elif state["state"] == "descope_pending":
            if args.event_type not in {
                "descope_classification",
                "scope_drift",
                "spec_drift",
                "security_boundary_drift",
                "post_authoritative_design_change",
            }:
                raise StateError(stopped_message(state))
        else:
            raise StateError(stopped_message(state))
        if any(event["event_id"] == args.event_id for event in state["events"]):
            raise StateError("event replay is not allowed")
        if not ID_RE.fullmatch(args.event_id):
            raise StateError("invalid event_id")
        if len(state["events"]) >= MAX_EVENTS:
            raise StateError("event budget exhausted")
        if args.event_type == "parent_review":
            # Before any receipt, registry or ledger effect: a plan that records
            # the owner's standing words must bind them before it spends a review.
            require_plan_standing_registration(state)
        if (
            args.event_type == "parent_review"
            and args.implementation_mode == "parent_direct"
            and execution_epoch(state) is not None
            and not getattr(args, "bounded_review", False)
            and not args.candidate_lifecycle_digest
        ):
            raise StateError(
                "epoch-enabled parent-direct review requires a bound lifecycle digest"
            )
        invariants = args.invariant_digest or []
        if len(invariants) != len(set(invariants)):
            raise StateError("invariant digests must be unique")
        for invariant in invariants:
            require_digest(invariant, "invariant_digest")
        severities = args.finding_severity or []
        if len(severities) != len(set(severities)) or any(
            severity not in {"High", "Medium", "Low"} for severity in severities
        ):
            raise StateError("invalid finding severities")
        if args.event_type == "required_evidence_reserved":
            if len(invariants) != 1:
                raise StateError(
                    "a required-evidence reservation carries exactly one invariant "
                    "digest, the record digest it binds"
                )
            if severities:
                raise StateError(
                    "a required-evidence reservation records no review findings"
                )
        if (
            not isinstance(args.elapsed_seconds, (int, float))
            or isinstance(args.elapsed_seconds, bool)
            or not math.isfinite(args.elapsed_seconds)
            or args.elapsed_seconds < 0
        ):
            raise StateError("elapsed_seconds must be finite and nonnegative")
        if review_mode(state) == "delegated_cloud" and args.event_type in {"parent_review", "focused_validation", "authoritative_validation"}:
            raise StateError("cloud review/validation requires its dedicated parent capture entrypoint")
        if getattr(args, "bounded_review", False):
            receipt_path = Path(args.review_receipt)
            review_receipt = validate_review_receipt(
                read_bounded_json(
                    receipt_path,
                    "review receipt",
                    outside_repository=True,
                ),
                execution_value(state, "plan_digest"),
            )
            if (
                review_receipt["inheritance_evidence"] != "observed"
                or review_receipt["inherited_turns"] != 0
            ):
                raise StateError("staged review requires observed zero inherited turns")
            review_manifest_digest = review_route_manifest_digest(
                Path(args.review_resource_manifest)
            )
            review_turn_zero_from_manifest(
                Path(args.review_resource_manifest),
                review_receipt["reviewer_session_digest"],
                review_receipt["packet_digest"],
                review_receipt["inheritance_evidence_digest"],
            )
            stated_severities = review_verdict_from_manifest(
                Path(args.review_resource_manifest),
                review_receipt["reviewer_session_digest"],
            )
            if (
                review_route_manifest_digest(Path(args.review_resource_manifest))
                != review_manifest_digest
            ):
                raise StateError("review resource manifest changed during verification")
            if set(severities) != set(stated_severities):
                stated = ",".join(stated_severities) or "none"
                recorded = ",".join(
                    severity for severity in REVIEW_VERDICT_SEVERITIES
                    if severity in severities
                ) or "none"
                raise StateError(
                    f"recorded finding severities ({recorded}) differ from the bound "
                    f"reviewer verdict ({stated})"
                )
            require_lifecycle_identity(
                state, args.run_id, Path(args.lifecycle_state)
            )
            if (
                args.implementation_mode == "parent_direct"
                and execution_epoch(state) is None
                and Path(args.lifecycle_state).exists()
            ):
                validate_parent_direct_lifecycle(
                    read_external_artifact(
                        Path(args.lifecycle_state),
                        "parent-direct lifecycle state",
                    ),
                    state,
                )
            if args.implementation_mode == "candidate":
                (
                    review_target,
                    review_identity,
                    review_attempt_id,
                    review_candidate_digest,
                    expected_worker_receipts,
                ) = candidate_review_identity(
                    state,
                    Path(args.lifecycle_state),
                    Path(args.candidate_manifest),
                )
                attempt_reviews = [
                    event for event in state["events"]
                    if event["event_type"] == "parent_review"
                    and event["attempt_id"] == review_attempt_id
                    and event["review_target_digest"]
                ]
                if any(
                    event["candidate_lifecycle_digest"] != review_identity
                    or event["candidate_digest"] != review_candidate_digest
                    or event["review_target_digest"] != review_target
                    for event in attempt_reviews
                ):
                    raise StateError(
                        "writable attempt is already bound to another admitted candidate"
                    )
            else:
                review_target, review_identity, lifecycle_bytes = (
                    parent_direct_review_identity(state)
                )
                review_attempt_id = ""
                review_candidate_digest = ""
                expected_worker_receipts = []
            epoch = execution_epoch(state)
            matching_preflight = [
                event
                for event in state["events"]
                if event["event_type"] == "adversarial_preflight"
                and event["review_target_digest"] == review_target
                and event["candidate_lifecycle_digest"] == review_identity
            ]
            if epoch:
                if not matching_preflight:
                    raise StateError(
                        "formal review requires a passing adversarial preflight "
                        "for the exact review target"
                    )
                if (
                    review_receipt["applicable_specification_digests"]
                    != matching_preflight[-1]["preflight_evidence"][
                        "applicable_specification_digests"
                    ]
                ):
                    raise StateError(
                        "formal review specifications differ from adversarial preflight"
                    )
            if (
                review_receipt["review_target_digest"] != review_target
                or review_receipt["admitted_diff_digest"] != review_target
            ):
                raise StateError("review receipt target differs from the admitted candidate diff")
            if review_receipt["worker_receipt_digests"] != expected_worker_receipts:
                raise StateError("review receipt does not bind the verified worker receipt")
            if (
                review_receipt["applicable_specification_digests"]
                != applicable_specification_digests(state)
            ):
                raise StateError(
                    "review receipt does not bind the applicable specifications"
                )
            prior_reviews = [
                event for event in state["events"]
                if event["event_type"] == "parent_review"
                and event["independent_review_receipt_digest"]
                and event["review_target_digest"]
            ]
            if (
                review_receipt["review_round"] != len(prior_reviews) + 1
                or len(prior_reviews) >= INDEPENDENT_REVIEW_LIMIT
            ):
                raise StateError(
                    "review budget permits one initial review and one bounded rereview"
                )
            if epoch and (
                epoch["predecessor_review_count"] + len(prior_reviews)
                >= epoch["cumulative_review_limit"]
            ):
                raise StateError("cumulative review limit is exhausted")
            if epoch and epoch["schema_version"] == OWNER_RESOLUTION_EPOCH_SCHEMA_VERSION:
                raise StateError(
                    "owner resolution admits no formal review; the review budget is spent"
                )
            if epoch and epoch["schema_version"] in (2, 3) and prior_reviews:
                raise StateError("terminal continuation permits only one formal review")
            has_predecessor = bool(state["predecessor_plan_digest"])
            checkpoint_claims = [
                event for event in state["events"]
                if event["event_type"] == "predecessor_checkpoint_bound"
            ]
            if (has_predecessor or checkpoint_claims) and not (
                args.predecessor_state and args.predecessor_checkpoint
            ):
                raise StateError(
                    "dependent plan review requires the predecessor state and session checkpoint"
                )
            predecessor_reference = (
                epoch["reviewer_registry"] if epoch and epoch["schema_version"] in (2, 3) else None
            )
            if args.predecessor_checkpoint:
                if not args.predecessor_state:
                    raise StateError(
                        "review predecessor checkpoint requires the predecessor execution state"
                    )
                checkpoint = read_session_checkpoint(Path(args.predecessor_checkpoint))
                if (
                    state["predecessor_plan_digest"]
                    and checkpoint["plan_digest"] != state["predecessor_plan_digest"]
                ):
                    raise StateError(
                        "review predecessor checkpoint differs from the execution ledger"
                    )
                require_claimed_session_checkpoint(
                    checkpoint,
                    Path(args.predecessor_state),
                    state,
                )
                if (
                    checkpoint_claims
                    and (
                        len(checkpoint_claims) != 1
                        or checkpoint_claims[0]["candidate_digest"]
                        != checkpoint["checkpoint_digest"]
                    )
                ):
                    raise StateError(
                        "review predecessor checkpoint differs from the claimed checkpoint"
                    )
                predecessor_reference = checkpoint["reviewer_registry"]
            receipt_digest = file_digest(receipt_path)
            if any(
                event["independent_review_receipt_digest"] == receipt_digest
                for event in state["events"]
            ):
                raise StateError("independent review receipt replay is not allowed")
            admit_reviewer_session(
                Path(args.reviewer_registry),
                reviewer_session_digest=review_receipt["reviewer_session_digest"],
                plan_digest=execution_value(state, "plan_digest"),
                run_id=state["run_id"],
                event_id=args.event_id,
                execution_genesis_digest=state["genesis_digest"],
                review_receipt_digest=receipt_digest,
                predecessor_reference=predecessor_reference,
            )
            spend_group_member_review(args)
            args.independent_review_receipt_digest = receipt_digest
            args.candidate_lifecycle_digest = review_identity
            args.review_target_digest = review_target
            args.review_attempt_id = review_attempt_id
            args.review_candidate_digest = review_candidate_digest
            args.review_specification_digests = (
                review_receipt["applicable_specification_digests"]
                if epoch
                else None
            )
        receipt = args.independent_review_receipt_digest or ""
        repair_classification: dict[str, Any] = {}
        repair_evidence = ""
        failure_evidence: dict[str, Any] = {}
        failure_evidence_digest = ""
        diagnosis_evidence: dict[str, Any] = {}
        diagnosis_evidence_digest = ""
        descope_classification: dict[str, Any] = {}
        descope_evidence_digest = ""
        descope_evidence_file = getattr(args, "descope_evidence_file", None)
        lifecycle = args.candidate_lifecycle_digest or ""
        if lifecycle:
            lifecycle_path = Path(args.lifecycle_state)
            require_lifecycle_identity(state, args.run_id, lifecycle_path)
            if args.implementation_mode == "parent_direct":
                if execution_epoch(state) is None:
                    if args.event_type == "parent_review":
                        _target, current_identity, lifecycle_bytes = (
                            parent_direct_review_identity(state)
                        )
                        if lifecycle != current_identity:
                            raise StateError(
                                "parent-direct lifecycle content digest mismatch"
                            )
                    else:
                        if (
                            not lifecycle_path.exists()
                            and not lifecycle_path.is_symlink()
                        ):
                            raise StateError(
                                "parent-direct lifecycle state is unavailable"
                            )
                        if file_digest(lifecycle_path) != lifecycle:
                            raise StateError(
                                "parent-direct lifecycle content digest mismatch"
                            )
                elif owner_resolution_epoch(state) is not None:
                    if file_digest(lifecycle_path) != lifecycle:
                        raise StateError(
                            "parent-direct lifecycle content digest mismatch"
                        )
                else:
                    _target, current_identity, lifecycle_bytes = (
                        parent_direct_review_identity(state)
                    )
                    if lifecycle != current_identity:
                        raise StateError("parent-direct lifecycle content digest mismatch")
                    if args.event_type != "parent_review":
                        recorded_identity = verify_parent_direct_lifecycle(
                            state, lifecycle_path
                        )
                        if lifecycle != recorded_identity:
                            raise StateError(
                                "parent-direct lifecycle content digest mismatch"
                            )
        if args.event_type == "parent_review" and (
            args.implementation_mode == "parent_direct" or receipt
        ):
            require_digest(receipt, "independent_review_receipt_digest")
        if args.event_type == "repair_classification":
            if not invariants:
                raise StateError("repair classification requires at least one affected invariant")
            require_digest(receipt, "independent_review_receipt_digest")
            if not args.repair_evidence_file:
                raise StateError("repair classification requires an evidence file")
            if any(event["independent_review_receipt_digest"] == receipt for event in state["events"]):
                raise StateError("independent review receipt replay is not allowed")
            if severities:
                raise StateError("repair classification cannot carry unresolved findings")
        elif args.repair_evidence_file:
            raise StateError("repair evidence is only valid for independent repair")
        if args.event_type == "authoritative_failure":
            if not args.validation_report:
                raise StateError("authoritative failure requires a validation report")
            if invariants or severities or receipt:
                raise StateError("authoritative failure cannot pre-claim diagnosis results")
            if state["authoritative_validation_events"] != 1:
                raise StateError("authoritative failure requires exactly one authoritative event")
        elif args.validation_report:
            raise StateError("validation report is only valid for authoritative failure")
        if args.event_type == "failure_diagnosis":
            require_digest(receipt, "independent_review_receipt_digest")
            if not args.diagnosis_evidence_file:
                raise StateError("failure diagnosis requires an evidence file")
            if severities:
                raise StateError("failure diagnosis cannot carry unresolved findings")
            if any(event["independent_review_receipt_digest"] == receipt for event in state["events"]):
                raise StateError("independent review receipt replay is not allowed")
        elif args.diagnosis_evidence_file:
            raise StateError("diagnosis evidence is only valid for failure diagnosis")
        if args.event_type == "descope_classification":
            if not invariants:
                raise StateError("descope classification requires at least one affected invariant")
            require_digest(receipt, "independent_review_receipt_digest")
            if not descope_evidence_file:
                raise StateError("descope classification requires an evidence file")
            if any(event["independent_review_receipt_digest"] == receipt for event in state["events"]):
                raise StateError("independent review receipt replay is not allowed")
            if severities:
                raise StateError("descope classification cannot carry unresolved findings")
        elif descope_evidence_file:
            raise StateError("descope evidence is only valid for a bounded descope")
        if args.event_type in {
            "parent_review", "scope_drift", "spec_drift", "security_boundary_drift",
            "post_authoritative_design_change",
        } and not invariants:
            raise StateError("this event requires at least one affected invariant digest")
        if args.event_type in {
            "candidate_generation", "correction_rejected", "focused_validation",
            "authoritative_validation", "authoritative_failure", "failure_diagnosis",
            "repair_classification", "descope_classification",
        }:
            require_digest(lifecycle, "candidate_lifecycle_digest")
            if lifecycle != file_digest(Path(args.lifecycle_state)):
                raise StateError("candidate lifecycle content digest mismatch")
        if args.event_type in {
            "authoritative_failure", "failure_diagnosis", "repair_classification"
        }:
            require_repository_baseline(state)
        if args.event_type == "repair_classification":
            confirmed = confirmed_diagnosis_invariant(state)
            if invariants != [confirmed]:
                raise StateError("repair classification must use the confirmed affected invariant")
            confirmed_event = next(
                event for event in state["events"]
                if event["event_type"] == "failure_diagnosis"
                and event["diagnosis_evidence"]["diagnosis_result"] == "confirmed"
            )
            if lifecycle != confirmed_event["candidate_lifecycle_digest"]:
                raise StateError("repair classification lifecycle differs from confirmed diagnosis")
            repair_classification, repair_evidence = load_repair_classification(
                Path(args.repair_evidence_file), state, invariants, receipt, lifecycle,
            )
        elif args.event_type == "authoritative_failure":
            failure_evidence, failure_evidence_digest = load_authoritative_failure(
                Path(args.validation_report), state, Path(args.lifecycle_state), lifecycle,
            )
        elif args.event_type == "failure_diagnosis":
            diagnosis_evidence, diagnosis_evidence_digest = load_diagnosis_evidence(
                Path(args.diagnosis_evidence_file), state, invariants, receipt, lifecycle,
            )
        elif args.event_type == "descope_classification":
            descope_classification, descope_evidence_digest = load_descope_classification(
                Path(descope_evidence_file), state, invariants, receipt, lifecycle,
            )
        monotonic_ns = time.monotonic_ns()
        if monotonic_ns <= state["last_monotonic_ns"]:
            monotonic_ns = state["last_monotonic_ns"] + 1
        event = {
            "sequence": len(state["events"]) + 1,
            "event_id": args.event_id,
            "event_type": args.event_type,
            "implementation_mode": args.implementation_mode,
            "invariant_digests": invariants,
            "finding_severities": severities,
            "independent_review_receipt_digest": receipt,
            "repair_classification": repair_classification,
            "repair_evidence_digest": repair_evidence,
            "candidate_lifecycle_digest": lifecycle,
            "attempt_id": getattr(args, "review_attempt_id", ""),
            "attempt_kind": "",
            "candidate_digest": getattr(args, "review_candidate_digest", ""),
            "review_outcome": "",
            "review_reason_code": "",
            "review_author": "",
            "review_evidence_digest": "",
            "review_target_digest": getattr(args, "review_target_digest", ""),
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
            "elapsed_seconds": args.elapsed_seconds,
            "monotonic_ns": monotonic_ns,
            "previous_event_digest": state["event_chain_digest"],
        }
        if getattr(args, "review_specification_digests", None) is not None:
            event["review_specification_digests"] = args.review_specification_digests
        if args.event_type in {"authoritative_failure", "failure_diagnosis"}:
            event.update(
                {
                    "failure_evidence": failure_evidence,
                    "failure_evidence_digest": failure_evidence_digest,
                    "diagnosis_evidence": diagnosis_evidence,
                    "diagnosis_evidence_digest": diagnosis_evidence_digest,
                }
            )
        if args.event_type == "descope_classification":
            event.update(
                {
                    "descope_classification": descope_classification,
                    "descope_evidence_digest": descope_evidence_digest,
                }
            )
        event["event_digest"] = digest(
            json.dumps(event, sort_keys=True, separators=(",", ":"))
        )
        state["events"].append(event)
        state["last_monotonic_ns"] = monotonic_ns
        state["event_chain_digest"] = event["event_digest"]
        if args.event_type == "post_authoritative_design_change" and not state[
            "authoritative_validation_events"
        ]:
            raise StateError("post-authoritative design change requires an authoritative event")
        for key, value in derive_summary(state["events"]).items():
            state[key] = value
        validate_state(state)
        if (
            args.event_type == "parent_review"
            and args.implementation_mode == "parent_direct"
            and lifecycle
        ):
            materialized = materialize_parent_direct_lifecycle(
                state,
                Path(args.lifecycle_state),
                expected_identity=lifecycle,
                expected=lifecycle_bytes,
                allow_update=True,
            )
            if materialized != lifecycle:
                raise StateError("parent-direct lifecycle identity mismatch")
        atomic_write(path, state)


def require_lifecycle_identity(state: dict[str, Any], run_id: str, lifecycle_path: Path) -> None:
    if execution_value(state, "candidate_lifecycle_identity_digest") != lifecycle_identity_digest(
        run_id, lifecycle_path
    ):
        raise StateError("candidate lifecycle identity mismatch")


def record_writable_attempt_start(args: argparse.Namespace) -> None:
    path = Path(args.state)
    lifecycle_path = Path(args.lifecycle_state)
    require_group_execution_permit(args.plan, "execution", args)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        if state["run_id"] != args.run_id:
            raise StateError("run_id mismatch")
        if state["plan_path"] != args.plan:
            raise StateError("plan path mismatch")
        if state["state"] != "active":
            raise StateError(stopped_message(state))
        if owner_resolution_epoch(state) is not None:
            raise StateError("owner resolution admits no writable candidate attempt")
        if state["implementation_mode"] != "candidate":
            raise StateError("writable attempt start requires candidate implementation mode")
        require_review_route(state)
        require_repository_baseline(state)
        require_lifecycle_identity(state, args.run_id, lifecycle_path)
        if state["open_attempt_id"]:
            raise StateError("a writable attempt is already open in this dependency chain")
        if any(event["attempt_id"] == args.attempt_id for event in state["events"]):
            raise StateError("attempt identifier replay is not allowed")
        prior_candidate_digest = args.prior_candidate_digest or ""
        if args.attempt_kind == "correction":
            require_digest(prior_candidate_digest, "prior_candidate_digest")
            closures = [
                event for event in state["events"] if event["event_type"] == "attempt_closed"
            ]
            if (
                not closures
                or closures[-1]["review_outcome"] != "correction_requested"
                or closures[-1]["candidate_digest"] != prior_candidate_digest
            ):
                raise StateError("correction start is not bound to the parent-rejected candidate")
        elif prior_candidate_digest:
            raise StateError("only a correction start may bind a prior candidate")
        predecessor = {
            "predecessor_plan_digest": state["predecessor_plan_digest"],
            "predecessor_accepted_candidate_digest": state[
                "predecessor_accepted_candidate_digest"
            ],
            "predecessor_closing_event_digest": state["predecessor_closing_event_digest"],
            "predecessor_accepted_source_head": state["predecessor_accepted_source_head"],
        }
        if args.attempt_kind == "initial" and any(predecessor.values()):
            if not args.predecessor_state:
                raise StateError("dependent writable start requires predecessor execution state")
            if len([
                item for item in (
                    args.predecessor_checkpoint,
                    args.root_session_manifest,
                    args.reviewer_registry,
                )
                if item
            ]) not in {0, 3}:
                raise StateError(
                    "predecessor checkpoint, root session manifest, and reviewer registry "
                    "must be supplied together"
                )
            predecessor_path = Path(args.predecessor_state)
            if predecessor_path.absolute() == path.absolute():
                raise StateError("predecessor execution state cannot be the current ledger")
            require_predecessor_ancestry(
                predecessor["predecessor_accepted_source_head"], state["source_head"]
            )
            claim_predecessor_for_successor(
                predecessor_path, predecessor, state, args.elapsed_seconds
            )
            if args.predecessor_checkpoint:
                successor_resources = resource_observations_from_manifest(
                    Path(args.root_session_manifest)
                )
                claim_session_checkpoint(
                    Path(args.predecessor_checkpoint),
                    predecessor_path,
                    state,
                    successor_resources["root_session_identity"],
                    Path(args.reviewer_registry),
                )
                bind_checkpoint_to_successor_state(
                    state,
                    read_session_checkpoint(Path(args.predecessor_checkpoint)),
                )
        elif (
            args.attempt_kind == "initial"
            and args.predecessor_state
            and args.predecessor_checkpoint
            and args.root_session_manifest
            and args.reviewer_registry
        ):
            successor_resources = resource_observations_from_manifest(
                Path(args.root_session_manifest)
            )
            claim_session_checkpoint(
                Path(args.predecessor_checkpoint),
                Path(args.predecessor_state),
                state,
                successor_resources["root_session_identity"],
                Path(args.reviewer_registry),
            )
            bind_checkpoint_to_successor_state(
                state,
                read_session_checkpoint(Path(args.predecessor_checkpoint)),
            )
        elif (
            args.predecessor_state
            or args.predecessor_checkpoint
            or args.root_session_manifest
            or args.reviewer_registry
        ):
            raise StateError(
                "predecessor execution state, checkpoint, and root session manifest "
                "are valid only for an initial dependent start"
            )
        monotonic_ns = max(time.monotonic_ns(), state["last_monotonic_ns"] + 1)
        event = {
            "sequence": len(state["events"]) + 1,
            "event_id": f"start:{args.attempt_id}",
            "event_type": "writable_attempt_started",
            "implementation_mode": "candidate",
            "invariant_digests": [],
            "finding_severities": [],
            "independent_review_receipt_digest": "",
            "repair_classification": {},
            "repair_evidence_digest": "",
            "candidate_lifecycle_digest": "",
            "attempt_id": args.attempt_id,
            "attempt_kind": args.attempt_kind,
            "candidate_digest": "",
            "review_outcome": "",
            "review_reason_code": "",
            "review_author": "",
            "review_evidence_digest": "",
            "review_target_digest": "",
            **predecessor,
            "accepted_source_head": "",
            "successor_run_id": "",
            "successor_plan_digest": "",
            "successor_source_head": "",
            "successor_primary_invariant_digest": "",
            "successor_genesis_digest": "",
            "elapsed_seconds": args.elapsed_seconds,
            "monotonic_ns": monotonic_ns,
            "previous_event_digest": state["event_chain_digest"],
        }
        event["event_digest"] = digest(
            json.dumps(event, sort_keys=True, separators=(",", ":"))
        )
        state["events"].append(event)
        state["last_monotonic_ns"] = monotonic_ns
        state["event_chain_digest"] = event["event_digest"]
        for key, value in derive_summary(state["events"]).items():
            state[key] = value
        validate_state(state)
        atomic_write(path, state)


def load_candidate_lifecycle_for_close(
    path: Path, run_id: str, attempt_id: str, lifecycle_digest: str, candidate_digest: str
) -> dict[str, Any]:
    require_digest(lifecycle_digest, "candidate_lifecycle_digest")
    raw = read_external_artifact(path, "candidate lifecycle state")
    if digest(raw) != lifecycle_digest:
        raise StateError("candidate lifecycle content digest mismatch")
    try:
        lifecycle = json.loads(raw)
    except ValueError as exc:
        raise StateError("candidate lifecycle state is invalid JSON") from exc
    if not isinstance(lifecycle, dict) or set(lifecycle) != CANDIDATE_LIFECYCLE_KEYS:
        raise StateError("candidate lifecycle state has an invalid exact schema")
    if lifecycle["schema_version"] != 2 or lifecycle["orchestration_run_id"] != run_id:
        raise StateError("candidate lifecycle run identity mismatch")
    if lifecycle["plan_execution_attempt_id"] != attempt_id:
        raise StateError("candidate lifecycle attempt identity mismatch")
    for key in ("current_manifest_digest", "current_patch_digest"):
        if not isinstance(lifecycle[key], str) or not re.fullmatch(r"[0-9a-f]{64}", lifecycle[key]):
            raise StateError(f"candidate lifecycle state has an invalid digest: {key}")
    for key in (
        "correction_round", "candidate_generations", "focused_validation_count",
        "authoritative_validation_count", "parent_review_rejections",
    ):
        value = lifecycle[key]
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 3:
            raise StateError(f"candidate lifecycle state has an invalid counter: {key}")
    if lifecycle["candidate_generations"] != lifecycle["correction_round"] + 1 or lifecycle[
        "parent_review_rejections"
    ] != lifecycle["correction_round"]:
        raise StateError("candidate lifecycle state has inconsistent correction lineage")
    if not isinstance(lifecycle["focused_required"], bool):
        raise StateError("candidate lifecycle focused_required must be boolean")
    phase = lifecycle["phase"]
    if phase not in {
        "admitted", "focused_passed", "focused_failed", "focused_running",
        "authoritative_passed", "authoritative_failed", "authoritative_running",
        "applying", "applied",
    }:
        raise StateError("candidate lifecycle state has an invalid phase")
    focused_count = lifecycle["focused_validation_count"]
    authoritative_count = lifecycle["authoritative_validation_count"]
    if phase == "admitted" and (focused_count or authoritative_count):
        raise StateError("candidate lifecycle admitted phase has validation events")
    if phase.startswith("focused_") and (focused_count != 1 or authoritative_count != 0):
        raise StateError("candidate lifecycle focused phase has inconsistent counters")
    if phase in {
        "authoritative_running", "authoritative_passed", "authoritative_failed",
        "applying", "applied",
    } and (authoritative_count != 1 or (lifecycle["focused_required"] and focused_count != 1)):
        raise StateError("candidate lifecycle authoritative phase has inconsistent counters")
    manifest_digest = lifecycle["current_manifest_digest"]
    if candidate_digest != f"sha256:{manifest_digest}":
        raise StateError("candidate identifier differs from the lifecycle manifest")
    return lifecycle


def load_candidate_manifest_for_close(
    path: Path,
    state: dict[str, Any],
    attempt_id: str,
    candidate_digest: str,
    lifecycle: dict[str, Any],
) -> dict[str, Any]:
    raw = read_external_artifact(
        path, "candidate manifest", CANDIDATE_MANIFEST_MAX_BYTES
    )
    if digest(raw) != candidate_digest:
        raise StateError("candidate manifest digest mismatch")
    try:
        manifest = json.loads(raw)
    except ValueError as exc:
        raise StateError("candidate manifest is invalid JSON") from exc
    if not isinstance(manifest, dict):
        raise StateError("candidate manifest must be a JSON object")
    expected = {
        "orchestration_run_id": state["run_id"],
        "plan_path": state["plan_path"],
        "plan_digest": execution_value(state, "plan_digest").removeprefix("sha256:"),
        "source_head": execution_value(state, "source_head"),
        "plan_execution_attempt_id": attempt_id,
    }
    if any(manifest.get(key) != value for key, value in expected.items()):
        raise StateError("candidate manifest differs from the ledger run baseline or attempt")
    patch_digest = manifest.get("patch_digest")
    if not isinstance(patch_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", patch_digest):
        raise StateError("candidate manifest has an invalid patch digest")
    if lifecycle["current_manifest_digest"] != candidate_digest.removeprefix("sha256:"):
        raise StateError("candidate manifest is not the current lifecycle leaf")
    if lifecycle["current_patch_digest"] != patch_digest:
        raise StateError("candidate manifest patch differs from the lifecycle leaf")
    return manifest


def require_accepted_candidate_commit(
    state: dict[str, Any], manifest: dict[str, Any], accepted_source_head: str
) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", accepted_source_head):
        raise StateError("accepted source HEAD must be a full Git object id")
    root = repository_root()
    require_clean_repository(root)
    if current_head(root) != accepted_source_head:
        raise StateError("accepted source HEAD differs from the current clean repository")
    require_predecessor_ancestry(execution_value(state, "source_head"), accepted_source_head)
    commit_line = git_output(
        root, "rev-list", "--parents", "-n", "1", accepted_source_head
    ).decode().strip().split()
    if commit_line != [accepted_source_head, execution_value(state, "source_head")]:
        raise StateError("accepted source must be exactly one non-merge commit after the ledger baseline")
    patch = git_output(
        root, "diff", "--binary", "--full-index", execution_value(state, "source_head"), accepted_source_head, "--"
    )
    if hashlib.sha256(patch).hexdigest() != manifest["patch_digest"]:
        raise StateError("accepted source commit does not exactly contain the admitted candidate")


def record_attempt_close(args: argparse.Namespace) -> None:
    path = Path(args.state)
    lifecycle_path = Path(args.lifecycle_state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        if state["run_id"] != args.run_id:
            raise StateError("run_id mismatch")
        if state["state"] != "active":
            raise StateError(stopped_message(state))
        require_lifecycle_identity(state, args.run_id, lifecycle_path)
        if not state["open_attempt_id"] or state["open_attempt_id"] != args.attempt_id:
            raise StateError("attempt closure does not match the open writable attempt")
        if args.review_author != "parent":
            raise StateError("review outcome reason must be parent-authored")
        evidence_digest = require_digest(args.review_evidence_digest, "review_evidence_digest")
        reason = args.review_reason_code or ""
        if args.outcome == "accepted":
            if reason:
                raise StateError("accepted attempt closure cannot include a review reason code")
        elif reason not in REVIEW_REASON_CODES:
            raise StateError("unknown review reason code")
        invariants = args.invariant_digest or []
        if len(invariants) != len(set(invariants)):
            raise StateError("invariant digests must be unique")
        for invariant in invariants:
            require_digest(invariant, "invariant_digest")
        if reason == "multiple_invariants_coupled":
            if len(invariants) < 2 or state["primary_invariant_digest"] not in invariants:
                raise StateError(
                    "multiple_invariants_coupled requires the primary and another affected invariant"
                )
        elif invariants != [state["primary_invariant_digest"]]:
            raise StateError("attempt closure must bind the primary invariant")
        candidate_digest = args.candidate_digest or ""
        lifecycle_digest = args.candidate_lifecycle_digest or ""
        lifecycle: dict[str, Any] | None = None
        manifest: dict[str, Any] | None = None
        if candidate_digest:
            require_digest(candidate_digest, "candidate_digest")
            if any(
                event["event_type"] == "attempt_closed"
                and event["candidate_digest"] == candidate_digest
                for event in state["events"]
                if event["candidate_digest"]
            ):
                raise StateError("candidate identifier replay is not allowed")
            lifecycle = load_candidate_lifecycle_for_close(
                lifecycle_path, args.run_id, args.attempt_id, lifecycle_digest, candidate_digest
            )
            if args.candidate_manifest:
                manifest = load_candidate_manifest_for_close(
                    Path(args.candidate_manifest), state, args.attempt_id, candidate_digest, lifecycle
                )
        elif lifecycle_digest or args.candidate_manifest:
            raise StateError("candidate lifecycle and manifest require a candidate identifier")
        accepted_source_head = args.accepted_source_head or ""
        if args.outcome == "accepted":
            if lifecycle is None or lifecycle.get("phase") != "applied":
                raise StateError("accepted attempt closure requires an applied candidate lifecycle")
            if manifest is None or not accepted_source_head:
                raise StateError("accepted closure requires candidate and source-commit evidence")
            require_accepted_candidate_commit(state, manifest, accepted_source_head)
            accepted_target = f"sha256:{manifest['patch_digest']}"
            accepted_identity = review_candidate_identity_digest(
                args.attempt_id, candidate_digest, accepted_target
            )
            matching_reviews = [
                event for event in state["events"]
                if event["event_type"] == "parent_review"
                and event["candidate_lifecycle_digest"] == accepted_identity
                and event["attempt_id"] == args.attempt_id
                and event["candidate_digest"] == candidate_digest
                and event["review_target_digest"] == accepted_target
            ]
            if not matching_reviews:
                raise StateError("accepted candidate identity lacks a bounded review")
            if set(matching_reviews[-1]["finding_severities"]) & {"High", "Medium"}:
                raise StateError("accepted candidate review has unresolved findings")
        else:
            if accepted_source_head:
                raise StateError("only an accepted closure may record an accepted source HEAD")
            require_repository_baseline(state)
        monotonic_ns = max(time.monotonic_ns(), state["last_monotonic_ns"] + 1)
        event = {
            "sequence": len(state["events"]) + 1,
            "event_id": f"close:{args.attempt_id}",
            "event_type": "attempt_closed",
            "implementation_mode": "candidate",
            "invariant_digests": invariants,
            "finding_severities": [],
            "independent_review_receipt_digest": "",
            "repair_classification": {},
            "repair_evidence_digest": "",
            "candidate_lifecycle_digest": lifecycle_digest,
            "attempt_id": args.attempt_id,
            "attempt_kind": "",
            "candidate_digest": candidate_digest,
            "review_outcome": args.outcome,
            "review_reason_code": reason,
            "review_author": "parent",
            "review_evidence_digest": evidence_digest,
            "review_target_digest": (
                f"sha256:{manifest['patch_digest']}" if manifest is not None else ""
            ),
            "predecessor_plan_digest": "",
            "predecessor_accepted_candidate_digest": "",
            "predecessor_closing_event_digest": "",
            "predecessor_accepted_source_head": "",
            "accepted_source_head": accepted_source_head,
            "successor_run_id": "",
            "successor_plan_digest": "",
            "successor_source_head": "",
            "successor_primary_invariant_digest": "",
            "successor_genesis_digest": "",
            "elapsed_seconds": args.elapsed_seconds,
            "monotonic_ns": monotonic_ns,
            "previous_event_digest": state["event_chain_digest"],
        }
        event["event_digest"] = digest(
            json.dumps(event, sort_keys=True, separators=(",", ":"))
        )
        state["events"].append(event)
        state["last_monotonic_ns"] = monotonic_ns
        state["event_chain_digest"] = event["event_digest"]
        for key, value in derive_summary(state["events"]).items():
            state[key] = value
        validate_state(state)
        atomic_write(path, state)


def record_owner_acceptance(args: argparse.Namespace) -> None:
    """Record the separate owner decision that closes one owner resolution.

    The correction and its acceptance are two decisions, so this refuses unless
    the bounded correction has already passed focused and authoritative
    validation, and it binds the exact content identity of that correction. A
    later edit inside the allowed paths therefore invalidates the acceptance at
    the completion gate instead of passing unnoticed.
    """

    path = Path(args.state)
    with with_lock(path) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = read_state(path)
        if state["run_id"] != args.run_id:
            raise StateError("run_id mismatch")
        if state["state"] != "active":
            raise StateError(stopped_message(state))
        epoch = owner_resolution_epoch(state)
        if epoch is None:
            raise StateError("owner acceptance requires an owner-resolution epoch")
        if not ID_RE.fullmatch(args.event_id):
            raise StateError("invalid event_id")
        if any(event["event_id"] == args.event_id for event in state["events"]):
            raise StateError("event replay is not allowed")
        require_repository_baseline(state)
        record, _record_digest = read_private_json(
            Path(args.acceptance), "owner acceptance"
        )
        validate_owner_acceptance_shape(record, state, epoch, state["events"])
        current = owner_resolution_diff_digest(
            repository_root(), state["source_head"], epoch["allowed_paths"]
        )
        if record["resolution_diff_digest"] != current:
            raise StateError(
                "owner acceptance does not bind the current owner-resolution correction"
            )
        event = empty_execution_event(
            state, event_id=args.event_id, event_type="owner_acceptance"
        )
        event["elapsed_seconds"] = args.elapsed_seconds
        event["owner_acceptance"] = record
        event["owner_acceptance_digest"] = canonical_digest(record)
        event["event_digest"] = canonical_digest(event)
        state["events"].append(event)
        state["last_monotonic_ns"] = event["monotonic_ns"]
        state["event_chain_digest"] = event["event_digest"]
        validate_state(state)
        atomic_write(path, state)


def check_gate(args: argparse.Namespace) -> None:
    path = Path(args.state)
    with with_lock(path) as lock:
        # Runner operations already hold a shared execution lease on this lock.
        fcntl.flock(lock.fileno(), fcntl.LOCK_SH)
        check_gate_locked(args, read_state(path))


def check_gate_locked(args: argparse.Namespace, state: dict[str, Any]) -> None:
    if cloud_addition(state) and execution_value(state, "cloud_owner")["budget"]["deadline_unix_s"] <= time.time():
        raise StateError("finite working allowance expired")
    if state["run_id"] != args.run_id:
        raise StateError("run_id mismatch")
    if args.operation in {"execution", "completion", "archive"}:
        require_group_execution_permit(state["plan_path"], args.operation, args)
    repair_plan = args.operation == "repair_plan"
    diagnosis_read = (
        state["state"] == "diagnosis_required" and args.operation == "diagnosis_read"
    )
    repair_plan_allowed = state["state"] == "repair_required" and repair_plan
    descope_plan = args.operation == "descope_plan"
    descope_plan_allowed = state["state"] == "descope_required" and descope_plan
    if state["state"] != "active" and not diagnosis_read and not repair_plan_allowed and (
        not descope_plan_allowed
    ):
        raise StateError(stopped_message(state))
    if repair_plan and state["state"] != "repair_required":
        raise StateError("repair-plan gate requires a confirmed independent repair classification")
    if descope_plan and state["state"] != "descope_required":
        raise StateError("descope-plan gate requires a bounded acceptance reduction classification")
    if args.plan and state["plan_path"] != args.plan:
        raise StateError("plan path mismatch")
    if args.open_attempt_id and state["open_attempt_id"] != args.open_attempt_id:
        raise StateError("plan execution attempt is no longer the exact open writable attempt")
    if args.operation == "execution":
        require_review_route(state)
    if review_mode(state) == "delegated_cloud" and args.operation in {"completion", "archive"}:
        require_cloud_completion(state)
    resolution_epoch = owner_resolution_epoch(state)
    if resolution_epoch is not None and args.operation in {"completion", "archive"}:
        acceptances = [
            event for event in state["events"] if event["event_type"] == "owner_acceptance"
        ]
        if len(acceptances) != 1:
            raise StateError(
                "owner resolution requires one recorded owner acceptance before completion"
            )
        record = acceptances[0]["owner_acceptance"]
        current = owner_resolution_diff_digest(
            repository_root(), execution_value(state, "source_head"), resolution_epoch["allowed_paths"]
        )
        if record["resolution_diff_digest"] != current:
            raise StateError(
                "owner-resolution correction changed after the owner acceptance"
            )
    require_repository_baseline(state)
    if args.lifecycle_state and execution_value(state, "candidate_lifecycle_identity_digest") != lifecycle_identity_digest(
        args.run_id, Path(args.lifecycle_state)
    ):
        raise StateError("candidate lifecycle identity mismatch")
    epoch = execution_epoch(state)
    if (
        state["implementation_mode"] == "parent_direct"
        and epoch is not None
        and resolution_epoch is None
        and args.operation in {
            "completion", "archive", "repair_plan", "descope_plan"
        }
    ):
        reviewed_identity = latest_formal_parent_direct_review_digest(state)
        current_identity = parent_direct_review_identity(state)[1]
        if current_identity != reviewed_identity:
            raise StateError(
                "current parent-direct diff lacks a matching recorded formal review"
            )
    latest_lifecycle = latest_recorded_lifecycle_digest(state)
    if latest_lifecycle:
        if not args.lifecycle_state:
            raise StateError("candidate lifecycle is required after a lifecycle-bound event")
        lifecycle_path = Path(args.lifecycle_state)
        if state["implementation_mode"] == "parent_direct":
            if epoch is None:
                lifecycle_digest = file_digest(lifecycle_path)
                if lifecycle_digest != latest_lifecycle:
                    raise StateError(
                        "candidate lifecycle changed after the latest budget event"
                    )
                return
            if resolution_epoch is not None:
                lifecycle_digest = file_digest(lifecycle_path)
                if lifecycle_digest != latest_lifecycle:
                    raise StateError(
                        "candidate lifecycle changed after the latest budget event"
                    )
                return
            raw = read_external_artifact(
                lifecycle_path, "parent-direct lifecycle state"
            )
            lifecycle_digest = digest(raw)
            if lifecycle_digest != latest_lifecycle:
                raise StateError(
                    "candidate lifecycle changed after the latest budget event"
                )
            try:
                validate_parent_direct_lifecycle(raw, state)
            except StateError as canonical_error:
                if epoch is None:
                    return
                try:
                    validate_legacy_parent_direct_lifecycle(raw, state)
                except StateError:
                    raise canonical_error
                current_identity = parent_direct_review_identity(state)[1]
                if current_identity != latest_parent_direct_review_digest(state):
                    raise StateError(
                        "current parent-direct diff differs from the recorded review"
                    )
            else:
                current_identity = parent_direct_review_identity(state)[1]
                if current_identity != latest_lifecycle:
                    raise StateError(
                        "current parent-direct diff differs from the recorded lifecycle"
                    )
        else:
            lifecycle_digest = file_digest(lifecycle_path)
        if lifecycle_digest != latest_lifecycle:
            raise StateError("candidate lifecycle changed after the latest budget event")


def report_retained_evidence(args: argparse.Namespace) -> None:
    """Display retained test_evidence, reviewer_outcome and acceptance_holds.

    Test outcomes in an explicitly supplied report are source declarations,
    not runtime attestation or formal admission. Only already recorded,
    attributed review events supply reviewer_outcome. acceptance_holds exposes
    original stops and missing evidence; it never evaluates or changes a gate.
    """
    target = require_digest(args.target_digest, "target digest")
    if len(args.evidence) > 16:
        raise StateError("retained reporting accepts at most sixteen evidence files")

    def read_json(path: Path, limit: int) -> tuple[Any, str]:
        # Nonblocking open prevents a replaced FIFO from hanging this reader.
        reject_symlink_ancestors(path, include_target=True)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        try:
            metadata = os.fstat(fd)
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > limit:
                raise StateError("retained input is not a bounded regular file")
            raw = os.read(fd, limit + 1)
        finally:
            os.close(fd)
        if len(raw) > limit:
            raise StateError("retained input exceeds its size bound")

        def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            value: dict[str, Any] = {}
            for key, item in pairs:
                if key in value:
                    raise StateError("retained input has duplicate JSON keys")
                value[key] = item
            return value

        def reject_constant(_value: str) -> Any:
            raise StateError("retained input has a nonfinite JSON constant")

        def finite_float(value: str) -> float:
            parsed = float(value)
            if not math.isfinite(parsed):
                raise StateError("retained input has an overflowing JSON number")
            return parsed

        return json.loads(
            raw, object_pairs_hook=unique_object, parse_constant=reject_constant,
            parse_float=finite_float,
        ), digest(raw)

    try:
        parsed, state_digest = read_json(Path(args.state), EXECUTION_STATE_MAX_BYTES)
    except (OSError, UnicodeError, ValueError, RecursionError, StateError) as exc:
        raise StateError("retained execution state is unavailable or invalid") from exc
    if isinstance(parsed, dict) and parsed.get("schema_version") == NECESSITY_SCHEMA_VERSION:
        try:
            necessity_projection(parsed)
        except StateError as exc:
            raise StateError("retained execution state is unavailable or invalid") from exc
        # Necessity states (schema 8) keep their history in the journal and
        # its projection, not in the flat event ledger this report reads.
        # Reporting missing_evidence for them would misstate the record, so
        # the report marks the state out of scope instead. The declared
        # schema version alone selects this branch; the report stays
        # read-only and grants no authority either way.
        print(json.dumps({
            "schema_version": 1, "read_only": True, "target_digest": target,
            "execution_state_digest": state_digest,
            "execution_state_schema_version": NECESSITY_SCHEMA_VERSION,
            "scope": "out_of_scope",
            "scope_reason": "necessity_execution_state_history_is_journal_based",
            "acceptance_holds": {
                "missing_evidence": [], "gate_decisions": "not_evaluated",
                "completion": "not_evaluated",
            },
            "report_grants_authority": False,
        }, indent=2, sort_keys=True))
        return
    try:
        state = validate_state(parsed)
    except (OSError, UnicodeError, ValueError, RecursionError, StateError) as exc:
        raise StateError("retained execution state is unavailable or invalid") from exc

    def display_test(path: Path, index: int) -> dict[str, Any]:
        view: dict[str, Any] = {
            "input_index": index, "source_digest": None,
            "binding_status": "unavailable", "evidence_class": "unknown",
            "reported_result": "not_observed", "exit_statuses": [],
            "provenance_verification": "declared_only",
            "formal_admission": "not_established_by_report",
        }
        try:
            report, view["source_digest"] = read_json(path, CANDIDATE_MANIFEST_MAX_BYTES)
        except (OSError, UnicodeError, ValueError, RecursionError, StateError):
            view["binding_status"] = "unreadable_or_malformed"
            return view
        if not isinstance(report, dict):
            view["binding_status"] = "malformed"
            return view
        view["missing_fields"] = [
            key for key in (
                "plan_path", "plan_digest", "source_head", "run_id",
                "execution_genesis_digest", "environment", "input", "expected_outcome",
            ) if key not in report or report[key] is None
        ]
        kind = report.get("record_type")
        suite = report.get("suite")
        if kind == "candidate_preflight_diagnostic":
            evidence_class = "diagnostic"
        elif kind is None and isinstance(suite, str) and suite in {"focused", "authoritative"}:
            evidence_class = "formal_validation_report"
        elif kind is None and suite is None and "exit" in report and "argv" in report:
            evidence_class = "captured_test_result"
        else:
            # An interim message or caller-supplied reviewer identity is not a
            # ledger-attributed final verdict, even if it says "passed".
            is_review = kind in ("review_outcome", "review_receipt") or (
                "reviewer_session_digest" in report
            )
            view["binding_status"] = "unattributed" if is_review else "unsupported_evidence"
            if is_review:
                view["evidence_class"] = "unverified_review_input"
                declared_target = report.get("review_target_digest")
                view["declared_target_matches"] = (
                    declared_target == target if isinstance(declared_target, str)
                    and DIGEST_RE.fullmatch(declared_target) else None
                )
            if isinstance(report.get("status"), str) and report["status"] in {
                "failed", "interim", "completed", "cancelled", "not_observed"
            }:
                view["reported_status"] = report["status"]
            return view
        view["evidence_class"] = evidence_class
        required = ("plan_path", "plan_digest", "source_head")
        if any(key in view["missing_fields"] for key in required):
            view["binding_status"] = "incomplete"
            return view
        bindings = {key: state[key] for key in required}
        bindings.update({
            "run_id": state["run_id"], "execution_genesis_digest": state["genesis_digest"],
            "implementation_mode": state["implementation_mode"],
        })
        if any(key in report and report[key] != value for key, value in bindings.items()):
            view["binding_status"] = "mismatch"
            return view
        targets: list[str] = []
        if "candidate_patch_digest" in report:
            value = report["candidate_patch_digest"]
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
                view["binding_status"] = "malformed"
                return view
            targets.append("sha256:" + value)
        if "admitted_diff_digest" in report:
            value = report["admitted_diff_digest"]
            if not isinstance(value, str) or not DIGEST_RE.fullmatch(value):
                view["binding_status"] = "malformed"
                return view
            targets.append(value)
        if not targets:
            view["binding_status"] = "incomplete"
            view["missing_fields"].append("candidate_patch_digest_or_admitted_diff_digest")
            return view
        if any(value != target for value in targets):
            view["binding_status"] = "mismatch"
            return view
        view["target_digest"] = target
        statuses: list[Any]
        if evidence_class == "diagnostic":
            statuses = [report.get("exit_status")]
            valid = (
                type(report.get("schema_version")) is int
                and report["schema_version"] == 1
                and report.get("evidence_class") == "diagnostic"
                and report.get("is_validation_evidence") is False
                and isinstance(report.get("status"), str) and report["status"] in {
                    "completed", "timed_out", "output_limit_exceeded"
                }
                and type(report.get("timed_out")) is bool
                and type(report.get("output_truncated")) is bool
                and type(report.get("passed")) is bool
            )
        elif evidence_class == "formal_validation_report":
            commands = report.get("commands")
            valid = (
                type(report.get("schema_version")) is int
                and report["schema_version"] == 1
                and type(report.get("passed")) is bool
                and isinstance(commands, list) and 0 < len(commands) <= 64
                and all(
                    isinstance(item, dict) and isinstance(item.get("argv"), list)
                    and bool(item["argv"]) and bool(item["argv"][0])
                    and all(isinstance(arg, str) for arg in item["argv"])
                    for item in commands
                )
                and report.get("implementation_mode") == state["implementation_mode"]
            )
            statuses = [item.get("returncode") for item in commands] if valid else []
            view["suite"] = suite
        else:
            statuses = [report.get("exit")]
            argv = report.get("argv")
            valid = isinstance(argv, list) and bool(argv) and bool(argv[0]) and all(
                isinstance(item, str) for item in argv
            )
            if "passed" in report:
                valid = valid and type(report["passed"]) is bool
            # These optional captured-result fields have defined meanings;
            # contradictory failure declarations must never derive a pass.
            for flag in ("timed_out", "output_truncated"):
                if flag in report:
                    valid = valid and type(report[flag]) is bool
            if "status" in report:
                valid = valid and isinstance(report["status"], str) and report["status"] in {
                    "completed", "failed", "timed_out", "output_limit_exceeded"
                }
            declared_failure = (
                report.get("failure") is not None
                or report.get("timed_out") is True
                or report.get("output_truncated") is True
                or report.get("status") in ("failed", "timed_out", "output_limit_exceeded")
            )
            if declared_failure:
                valid = valid and report.get("passed") is not True and (
                    report.get("exit") != 0 or report.get("passed") is False
                )
            if report.get("status") == "completed":
                valid = valid and not (
                    report.get("timed_out") is True or report.get("output_truncated") is True
                )
            if report.get("status") == "timed_out" and "timed_out" in report:
                valid = valid and report["timed_out"] is True
            if report.get("status") == "output_limit_exceeded" and "output_truncated" in report:
                valid = valid and report["output_truncated"] is True
        valid = valid and bool(statuses) and all(
            type(value) is int and -255 <= value <= 255 for value in statuses
        )
        if valid and evidence_class == "diagnostic":
            expected_status = (
                "timed_out" if report["timed_out"] else "output_limit_exceeded"
                if report["output_truncated"] else "completed"
            )
            valid = report["status"] == expected_status and report["passed"] == (
                expected_status == "completed" and statuses == [0]
            ) and not (report["passed"] and report.get("failure") is not None)
        if valid and evidence_class == "formal_validation_report":
            # Optional producer fields retain the same failure meanings as
            # captured results; omitted fields remain valid legacy reports.
            for flag in ("timed_out", "output_truncated"):
                if flag in report:
                    valid = valid and type(report[flag]) is bool
            if "status" in report:
                valid = valid and isinstance(report["status"], str) and report["status"] in {
                    "completed", "failed", "timed_out", "output_limit_exceeded"
                }
            declared_failure = (
                report.get("failure") is not None
                or report.get("timed_out") is True
                or report.get("output_truncated") is True
                or report.get("status") in ("failed", "timed_out", "output_limit_exceeded")
            )
            valid = valid and not (report["passed"] and declared_failure)
            if report.get("status") == "completed":
                valid = valid and not (
                    report.get("timed_out") is True or report.get("output_truncated") is True
                )
            if report.get("status") == "timed_out" and "timed_out" in report:
                valid = valid and report["timed_out"] is True
            if report.get("status") == "output_limit_exceeded" and "output_truncated" in report:
                valid = valid and report["output_truncated"] is True
        if valid and report.get("passed") is True:
            valid = all(value == 0 for value in statuses)
            if evidence_class == "diagnostic":
                valid = valid and report["status"] == "completed" and not (
                    report["timed_out"] or report["output_truncated"]
                )
        if not valid:
            view["binding_status"] = "malformed"
            return view
        view["binding_status"] = "matched_declared_target"
        view["exit_statuses"] = statuses
        view["reported_result"] = (
            "pass" if all(value == 0 for value in statuses)
            and report.get("passed", True) is True else "fail"
        )
        return view

    events = state["events"]
    reviews = [
        event for event in events if event["event_type"] == "parent_review"
        and event.get("review_target_digest", "") == target
        and event["independent_review_receipt_digest"]
        and event["candidate_lifecycle_digest"]
    ]
    review = reviews[-1] if reviews else None
    clearing = review is not None and not (
        set(review["finding_severities"]) & {"High", "Medium"}
    )
    review_view: dict[str, Any] = {"status": "not_recorded", "clearing_recorded": False}
    if review is not None:
        review_view = {
            "status": "clearing_recorded" if clearing else "findings_recorded",
            "clearing_recorded": clearing, "event_digest": review["event_digest"],
            "receipt_digest": review["independent_review_receipt_digest"],
            "finding_severities": review["finding_severities"],
            "provenance": "verified_execution_event_chain",
        }
    # Candidate reviews bind a stable attempt/manifest/patch identity, while
    # validation events bind the lifecycle file after its phase/counters change.
    # Attribute only validations inside that already reviewed candidate attempt;
    # legacy validations without an attributable attempt remain unassigned.
    candidate_validation_events: set[str] = set()
    current_attempt = ""
    current_candidate: tuple[str, str, str] | None = None
    reviewed_candidate = (
        (review["attempt_id"], review["candidate_digest"], target)
        if review is not None and review["implementation_mode"] == "candidate"
        else None
    )
    for event in events:
        kind = event["event_type"]
        if kind == "writable_attempt_started":
            current_attempt = event["attempt_id"]
            current_candidate = None
        elif kind in {"attempt_closed", "candidate_generation", "correction_rejected"}:
            current_candidate = None
            if kind == "attempt_closed":
                current_attempt = ""
        elif kind == "parent_review" and event.get("review_target_digest"):
            current_candidate = (
                (event["attempt_id"], event["candidate_digest"], event["review_target_digest"])
                if event["implementation_mode"] == "candidate"
                and event["attempt_id"] == current_attempt else None
            )
        elif kind in {"focused_validation", "authoritative_validation"}:
            if reviewed_candidate is not None and current_candidate == reviewed_candidate:
                candidate_validation_events.add(event["event_digest"])
    validations = [
        {"event_digest": event["event_digest"], "stage": event["event_type"]}
        for event in events if event["event_type"] in {
            "focused_validation", "authoritative_validation"
        } and review is not None and (
            event["event_digest"] in candidate_validation_events
            if review["implementation_mode"] == "candidate"
            else event["candidate_lifecycle_digest"] == review["candidate_lifecycle_digest"]
        )
    ]
    missing = []
    if not clearing:
        missing.append("target_clearing_review_not_recorded")
    if not any(item["stage"] == "authoritative_validation" for item in validations):
        missing.append("target_authoritative_validation_not_attributed")
    # The ledger state belongs to its whole run, not automatically to this
    # queried patch. This consumer does not admit or attribute an accepted close.
    if state["state"] == "accepted":
        missing.append("target_accepted_closure_not_attributed")
    supplied = [display_test(Path(path), index) for index, path in enumerate(args.evidence)]
    review_view["unverified_inputs"] = [
        item for item in supplied if item["evidence_class"] == "unverified_review_input"
    ]
    report = {
        "schema_version": 1, "read_only": True, "target_digest": target,
        "execution_state_digest": state_digest,
        "execution": {key: state[key] for key in (
            "run_id", "plan_path", "plan_digest", "source_head", "genesis_digest"
        )},
        "test_evidence": [
            item for item in supplied if item["evidence_class"] != "unverified_review_input"
        ],
        "reviewer_outcome": review_view,
        "recorded_validation_for_target": validations,
        "acceptance_holds": {
            "execution_state": state["state"], "execution_state_scope": "whole_run",
            "target_accepted_closure": "not_attributed_by_report",
            "original_stop_reasons": {key: state[key] for key in (
                "repair_reason_codes", "replan_reason_codes", "descope_reason_codes",
                "descope_pending_reason_codes", "review_reason_codes",
            )},
            "missing_evidence": missing, "gate_decisions": "not_evaluated",
            "completion": "not_evaluated", "shipment_or_adoption": "not_observed",
        },
        "consumption": {key: state[key] for key in (
            "candidate_generations", "correction_rounds", "parent_direct_remediation_rounds",
            "focused_validation_events", "authoritative_validation_events",
            "writable_attempt_starts", "writable_attempt_closures",
        )},
        "report_grants_authority": False,
    }
    print(json.dumps(report, indent=2, sort_keys=True))


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser()
    sub = root.add_subparsers(dest="command", required=True)
    retained = sub.add_parser("report-retained-evidence", help="read-only test, review and acceptance evidence for one retained patch target")
    retained.add_argument("state")
    retained.add_argument("--target-digest", required=True)
    retained.add_argument("--evidence", action="append", default=[], help="explicit retained diagnostic/validation/captured-test JSON; never admitted by this report")
    retained.set_defaults(handler=report_retained_evidence)
    correction = sub.add_parser("correct-repair-validation")
    correction.add_argument("state")
    correction.add_argument("--run-id", required=True)
    correction.add_argument("--event-id", required=True)
    correction.add_argument("--source-worktree", required=True)
    correction.set_defaults(handler=necessity_unsupported_operation)
    for name, handler in (("cloud-reserve", reserve_cloud_review), ("cloud-failure", record_cloud_failure),
                          ("cloud-result", record_cloud_result), ("cloud-validation", record_cloud_validation)):
        cloud = sub.add_parser(name)
        cloud.add_argument("state")
        cloud.add_argument("--run-id", required=True)
        cloud.add_argument("--event-id", required=True)
        cloud.add_argument("--group-permit")
        cloud.add_argument("--group-state")
        cloud.add_argument("--lifecycle-state")
        cloud.add_argument("--candidate-manifest")
        if name != "cloud-validation":
            cloud.add_argument("--request-id", required=True)
        if name == "cloud-reserve":
            cloud.add_argument("--purpose", choices=("route", "review"), required=True)
        if name == "cloud-failure":
            cloud.add_argument("--reason", choices=("create_failed", "timeout", "crash", "source_invalid"), required=True)
        if name == "cloud-result":
            cloud.add_argument("--capture", required=True)
            cloud.add_argument("--output-receipt", required=True)
            cloud.add_argument("--reviewer-registry", required=True)
        if name == "cloud-validation":
            cloud.add_argument("--evidence", required=True)
            cloud.add_argument("--ordinary-correction", action="store_true")
        cloud.set_defaults(handler=handler)
    addition = sub.add_parser("cloud-admit-addition")
    addition.add_argument("state")
    addition.add_argument("--source-state", required=True)
    addition.add_argument("--approval", required=True)
    addition.add_argument("--run-id", required=True)
    addition.add_argument("--event-id", required=True)
    addition.set_defaults(handler=admit_cloud_addition)
    registry_init = sub.add_parser("registry-init")
    registry_init.add_argument("--output", required=True)
    registry_init.set_defaults(handler=initialize_reviewer_registry)
    continuation_registry_init = sub.add_parser("continuation-registry-init")
    continuation_registry_init.add_argument("--output", required=True)
    continuation_registry_init.set_defaults(handler=initialize_continuation_registry)
    probe = sub.add_parser("review-route-packet")
    probe.add_argument("state")
    probe.add_argument("--run-id", required=True)
    probe.set_defaults(handler=print_review_route_packet)
    verdict_instructions = sub.add_parser("review-verdict-instructions")
    verdict_instructions.set_defaults(handler=print_review_verdict_instructions)
    route = sub.add_parser("review-route-check")
    route.add_argument("state")
    route.add_argument("--run-id", required=True)
    route.add_argument("--event-id", required=True)
    route.add_argument("--group-permit")
    route.add_argument("--group-state")
    route.add_argument("--probe-manifest", required=True)
    route.add_argument("--inheritance-evidence-digest", required=True)
    route.set_defaults(handler=record_review_route_check)
    recover = sub.add_parser("recover-parent-direct-lifecycle")
    recover.add_argument("state")
    recover.add_argument("--run-id", required=True)
    recover.add_argument("--lifecycle-state")
    recover.add_argument("--continuation-registry", required=True)
    recover.set_defaults(handler=recover_parent_direct_lifecycle)
    init = sub.add_parser("init")
    init.add_argument("state")
    init.add_argument("--run-id", required=True)
    init.add_argument("--plan", required=True)
    init.add_argument("--group-permit")
    init.add_argument("--group-state")
    init.add_argument("--plan-digest", required=True)
    init.add_argument("--source-head", required=True)
    init.add_argument("--primary-invariant-digest", required=True)
    init.add_argument("--lifecycle-state", required=True)
    init.add_argument("--predecessor-state")
    init.add_argument("--predecessor-checkpoint")
    init.add_argument("--root-session-manifest")
    init.add_argument("--reviewer-registry")
    init.add_argument("--implementation-mode", choices=sorted(MODES), required=True)
    init.add_argument("--require-adversarial-preflight", action="store_true")
    init.add_argument("--continuation-registry")
    init.add_argument("--review-mode", choices=("native", "delegated_cloud"), default="native")
    init.add_argument("--cloud-owner-selection")
    init.add_argument("--execution-policy")
    init.add_argument("--execution-policy-commit")
    init.add_argument("--independent-work-evidence")
    init.add_argument("--parent-timeout-evidence")
    init.add_argument("--maintenance-correspondence")
    init.add_argument("--maintenance-correspondence-digest")
    init.add_argument("--advancement-instruction")
    init.add_argument("--advancement-instruction-digest")
    init.set_defaults(handler=init_state)
    standing = sub.add_parser("standing-authorization")
    standing.add_argument("state")
    standing.add_argument("--run-id", required=True)
    standing.add_argument("--plan", required=True)
    standing.add_argument("--continuation-registry", required=True)
    standing.add_argument("--owner-authorization")
    standing.add_argument("--output", required=True)
    standing.set_defaults(handler=register_standing_authorization)
    for command, handler in (
        ("derive-authorization", derive_standing_authorization),
        ("verify-authorization", verify_standing_authorization),
    ):
        derivation = sub.add_parser(command)
        derivation.add_argument("state")
        for option in (
            "standing-authorization", "epoch-zero-state", "predecessor-state",
            "continuation-registry", "authorization", "receipt", "source-head",
            "run-id", "plan",
        ):
            derivation.add_argument("--" + option, required=True)
        derivation.add_argument("--lifecycle-state")
        derivation.add_argument("--epoch-one-state")
        derivation.add_argument("--reviewer-registry")
        derivation.add_argument("--group-permit")
        derivation.add_argument("--group-state")
        derivation.set_defaults(handler=handler)
    continuation = sub.add_parser("continue")
    continuation.add_argument("state")
    continuation.add_argument("--predecessor-state", required=True)
    continuation.add_argument("--continuation-registry", required=True)
    continuation.add_argument("--reviewer-registry")
    continuation.add_argument("--authorization", required=True)
    continuation.add_argument("--run-id", required=True)
    continuation.add_argument("--plan", required=True)
    continuation.add_argument("--group-permit")
    continuation.add_argument("--group-state")
    continuation.add_argument("--lifecycle-state", required=True)
    continuation.add_argument(
        "--implementation-mode", choices=sorted(MODES), required=True
    )
    continuation.set_defaults(handler=continue_state)
    for name in ("continue-final", "continue-fourth-review", "resolve-owner"):
        final_continuation = sub.add_parser(name)
        final_continuation.add_argument("state")
        final_continuation.add_argument("--predecessor-state", required=True)
        final_continuation.add_argument("--epoch-zero-state", required=True)
        if name in ("continue-fourth-review", "resolve-owner"):
            final_continuation.add_argument("--epoch-one-state", required=True)
        if name == "resolve-owner":
            final_continuation.add_argument("--epoch-two-state", required=True)
            final_continuation.add_argument("--finding-evidence", required=True)
        final_continuation.add_argument("--continuation-registry", required=True)
        final_continuation.add_argument("--reviewer-registry", required=True)
        final_continuation.add_argument("--authorization", required=True)
        final_continuation.add_argument("--source-head", required=True)
        final_continuation.add_argument("--run-id", required=True)
        final_continuation.add_argument("--plan", required=True)
        final_continuation.add_argument("--lifecycle-state", required=True)
        final_continuation.add_argument("--implementation-mode", choices=["parent_direct"], required=True)
        final_continuation.set_defaults(
            handler=continue_final_state, final_continuation=True,
            fourth_review_continuation=name == "continue-fourth-review",
            owner_resolution=name == "resolve-owner",
        )
    owner_accept = sub.add_parser("owner-accept")
    owner_accept.add_argument("state")
    owner_accept.add_argument("--run-id", required=True)
    owner_accept.add_argument("--event-id", required=True)
    owner_accept.add_argument("--acceptance", required=True)
    owner_accept.add_argument("--elapsed-seconds", type=float, default=0.0)
    owner_accept.set_defaults(handler=record_owner_acceptance)
    record = sub.add_parser("record")
    record.add_argument("state")
    record.add_argument("--run-id", required=True)
    record.add_argument("--event-id", required=True)
    record.add_argument("--event-type", choices=sorted(RECORD_EVENT_TYPES | NECESSITY_ALLOWED_EVENTS), required=True)
    record.add_argument("--implementation-mode", choices=sorted(MODES), required=True)
    record.add_argument("--invariant-digest", action="append")
    record.add_argument("--finding-severity", action="append", choices=("High", "Medium", "Low"))
    record.add_argument("--independent-review-receipt-digest")
    record.add_argument("--repair-evidence-file")
    record.add_argument("--validation-report")
    record.add_argument("--diagnosis-evidence-file")
    record.add_argument("--descope-evidence-file")
    record.add_argument("--continuation-evidence")
    record.add_argument("--candidate-lifecycle-digest")
    record.add_argument("--lifecycle-state")
    record.add_argument("--elapsed-seconds", type=float, default=0.0)
    record.set_defaults(handler=record_event)
    start = sub.add_parser("start")
    start.add_argument("state")
    start.add_argument("--run-id", required=True)
    start.add_argument("--plan", required=True)
    start.add_argument("--group-permit")
    start.add_argument("--group-state")
    start.add_argument("--attempt-id", required=True)
    start.add_argument("--attempt-kind", choices=sorted(ATTEMPT_KINDS), required=True)
    start.add_argument("--predecessor-state")
    start.add_argument("--predecessor-checkpoint")
    start.add_argument("--root-session-manifest")
    start.add_argument("--reviewer-registry")
    start.add_argument("--prior-candidate-digest")
    start.add_argument("--lifecycle-state")
    start.add_argument("--elapsed-seconds", type=float, default=0.0)
    start.set_defaults(handler=record_writable_attempt_start)
    close = sub.add_parser("close")
    close.add_argument("state")
    close.add_argument("--run-id", required=True)
    close.add_argument("--attempt-id", required=True)
    close.add_argument("--outcome", choices=sorted(REVIEW_OUTCOMES), required=True)
    close.add_argument("--review-author", required=True)
    close.add_argument("--review-reason-code")
    close.add_argument("--review-evidence-digest", required=True)
    close.add_argument("--invariant-digest", action="append", required=True)
    close.add_argument("--candidate-digest")
    close.add_argument("--candidate-manifest")
    close.add_argument("--candidate-lifecycle-digest")
    close.add_argument("--accepted-source-head")
    close.add_argument("--lifecycle-state")
    close.add_argument("--elapsed-seconds", type=float, default=0.0)
    close.set_defaults(handler=record_attempt_close)
    check = sub.add_parser("check")
    check.add_argument("state")
    check.add_argument("--run-id", required=True)
    check.add_argument("--plan")
    check.add_argument("--group-permit")
    check.add_argument("--group-state")
    check.add_argument("--lifecycle-state")
    check.add_argument("--open-attempt-id")
    check.add_argument(
        "--operation",
        choices=(
            "execution", "completion", "archive", "repair_plan", "descope_plan",
            "diagnosis_read",
        ),
        default="execution",
    )
    check.set_defaults(handler=check_gate)
    checkpoint = sub.add_parser("checkpoint")
    checkpoint.add_argument("state")
    checkpoint.add_argument("--run-id", required=True)
    checkpoint.add_argument("--output", required=True)
    checkpoint.add_argument("--boundary", choices=sorted(SESSION_BOUNDARIES), required=True)
    checkpoint.add_argument("--resource-manifest")
    checkpoint.add_argument("--review-receipt", action="append")
    checkpoint.add_argument("--reviewer-registry", required=True)
    checkpoint.set_defaults(handler=create_session_checkpoint)
    verify_checkpoint = sub.add_parser("verify-checkpoint")
    verify_checkpoint.add_argument("checkpoint")
    verify_checkpoint.add_argument("--state", required=True)
    verify_checkpoint.set_defaults(handler=verify_session_checkpoint)
    review = sub.add_parser("review")
    review.add_argument("state")
    review.add_argument("--run-id", required=True)
    review.add_argument("--event-id", required=True)
    review.add_argument("--implementation-mode", choices=sorted(MODES), required=True)
    review.add_argument("--review-receipt", required=True)
    review.add_argument("--review-resource-manifest", required=True)
    review.add_argument("--candidate-manifest")
    review.add_argument("--predecessor-state")
    review.add_argument("--predecessor-checkpoint")
    review.add_argument("--reviewer-registry", required=True)
    review.add_argument("--invariant-digest", action="append", required=True)
    review.add_argument("--finding-severity", action="append", choices=("High", "Medium", "Low"))
    review.add_argument("--lifecycle-state")
    review.add_argument("--elapsed-seconds", type=float, default=0.0)
    review.add_argument("--group-state")
    review.add_argument("--integration-session-id")
    review.add_argument("--integration-session-pid", type=int)
    review.set_defaults(handler=record_bounded_review)
    preflight = sub.add_parser("preflight")
    preflight.add_argument("state")
    preflight.add_argument("--run-id", required=True)
    preflight.add_argument("--event-id", required=True)
    preflight.add_argument(
        "--implementation-mode", choices=sorted(MODES), required=True
    )
    preflight.add_argument("--preflight-evidence", required=True)
    preflight.add_argument("--candidate-manifest")
    preflight.add_argument("--lifecycle-state")
    preflight.set_defaults(handler=record_adversarial_preflight)
    prepare = sub.add_parser("prepare-parent-direct")
    prepare.add_argument("state")
    prepare.add_argument("--run-id", required=True)
    prepare.add_argument("--plan", required=True)
    prepare.add_argument("--source-head", required=True)
    prepare.add_argument("--lifecycle-state", required=True)
    prepare.add_argument("--reviewer-registry", required=True)
    prepare.add_argument("--continuation-registry", required=True)
    prepare.add_argument("--group-state")
    prepare.add_argument("--session-id")
    prepare.add_argument("--execution-policy")
    prepare.add_argument("--execution-policy-commit")
    prepare.add_argument("--independent-work-evidence")
    prepare.add_argument("--parent-timeout-evidence")
    prepare.add_argument("--maintenance-correspondence")
    prepare.add_argument("--maintenance-correspondence-digest")
    prepare.set_defaults(handler=prepare_parent_direct_execution)
    for name in ("maintenance-originals-check", "maintenance-review-dispatch", "maintenance-review-accept",
                 "maintenance-review-supersede-claim"):
        maintenance = sub.add_parser(name)
        if name != "maintenance-review-accept":
            maintenance.add_argument("--maintenance-originals", required=True)
            maintenance.add_argument("--maintenance-originals-digest", required=True)
        if name in {"maintenance-review-dispatch", "maintenance-review-accept"}:
            maintenance.add_argument("--evidence-directory", required=True)
        if name == "maintenance-review-dispatch":
            maintenance.add_argument("--native-run-id", required=True)
            maintenance.add_argument("--native-executable", required=True)
            maintenance.add_argument("--native-executable-digest", required=True)
            maintenance.add_argument("--native-account-home")
            maintenance.add_argument("--provider-configured", action="store_true")
            maintenance.add_argument("--task-authorized", action="store_true")
        if name == "maintenance-review-supersede-claim":
            maintenance.add_argument("--owner-instruction", required=True)
            maintenance.add_argument("--owner-instruction-digest", required=True)
        maintenance.set_defaults(handler=necessity_unsupported_operation)
    retire = sub.add_parser("retire-unstarted-fresh")
    retire.add_argument("state")
    retire.add_argument("--run-id", required=True)
    retire.add_argument("--event-id", required=True)
    retire.add_argument("--owner-instruction", required=True)
    retire.add_argument("--owner-instruction-digest", required=True)
    retire.add_argument("--lifecycle-state")
    retire.add_argument("--elapsed-seconds", type=float, default=0.0)
    retire.set_defaults(handler=necessity_unsupported_operation)
    current_work = sub.add_parser("current-work")
    current_work.add_argument("--state")
    current_work.set_defaults(handler=necessity_current_work)
    recover = sub.add_parser("recover-state")
    recover.add_argument("state")
    recover.add_argument("--run-id", required=True)
    recover.set_defaults(handler=necessity_unsupported_operation)
    return root


LIFECYCLE_RESOLUTION_COMMANDS = {
    "record", "start", "close", "review", "preflight",
    "recover-parent-direct-lifecycle", "derive-authorization", "verify-authorization",
}
LIFECYCLE_FILL_COMMANDS = {
    "check", "cloud-reserve", "cloud-failure", "cloud-result", "cloud-validation",
}


def apply_recorded_lifecycle(args: argparse.Namespace) -> None:
    """Resolve a legacy lifecycle-bound operation's effective lifecycle path.

    The recorded path and the bound identity digest are genesis-immutable,
    so resolving them before the handler takes its lock cannot race a
    legitimate change. A supplied path must equal the recorded path; an
    omitted path resolves to the recorded path when one exists and
    verifies. For a retained old-form ledger, an omission on a command
    whose lifecycle path was historically required refuses, exactly as
    the previous required argument did.
    """
    command = args.command
    if command not in LIFECYCLE_RESOLUTION_COMMANDS | LIFECYCLE_FILL_COMMANDS:
        return
    supplied = getattr(args, "lifecycle_state", None)
    state_path = getattr(args, "state", None)
    if not state_path or not Path(state_path).exists():
        if supplied is None and command in LIFECYCLE_RESOLUTION_COMMANDS:
            raise StateError("lifecycle-bound operation requires its --lifecycle-state path")
        return
    try:
        _mode, raw = open_read(Path(state_path), EXECUTION_STATE_MAX_BYTES)
        probe = json.loads(raw)
    except (OSError, UnicodeError, ValueError, StateError):
        return
    if not isinstance(probe, dict) or "candidate_lifecycle_identity_digest" not in probe \
            or "run_id" not in probe:
        return
    resolved = resolve_lifecycle_path(probe, supplied)
    if resolved is None:
        if command in LIFECYCLE_RESOLUTION_COMMANDS:
            raise StateError(
                "lifecycle-bound operation requires its --lifecycle-state path "
                "for a ledger without a recorded lifecycle path")
        return
    args.lifecycle_state = str(resolved)


def main() -> int:
    args = parser().parse_args()
    try:
        if not necessity_dispatch(args):
            apply_recorded_lifecycle(args)
            args.handler(args)
    except (OSError, UnicodeError, StateError) as exc:
        print(f"plan execution state failed: {exc}", file=os.sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
