"""Root-only Copier checks for plan authoring and execution-state sources."""

from pathlib import Path
from typing import Callable


def require_plan_authoring_library_alignment(
    root: Path, fail: Callable[[str], None]
) -> None:
    root_authoring = root / "scripts/project_workflow/plan_authoring.py"
    template_authoring = root / "template/.project-agent-workflow/scripts/plan_authoring.py"
    if root_authoring.read_bytes() != template_authoring.read_bytes():
        fail("plan authoring root/template libraries differ")
    if (root_authoring.stat().st_mode & 0o777) != (template_authoring.stat().st_mode & 0o777):
        fail("plan authoring root/template library modes differ")


def require_plan_authoring_entrypoint_alignment(
    read: Callable[[str], str], fail: Callable[[str], None]
) -> None:
    authoring_text = read("scripts/project_workflow/plan_authoring.py")
    for marker in (
        "def check_authoring_input", "def write_authoring_input",
        "def legacy_input_document", '"--expect-input-sha256"',
        '"--print-digest"', "repository-writes-performed: 0",
        "semantic-review-required:", "LEGACY_INTERFACE = \"legacy_arguments\"",
    ):
        if marker not in authoring_text:
            fail(f"plan authoring library missing marker: {marker}")
    root_plan_entry = read("scripts/create-root-plan.py")
    for marker in ("plan_authoring", "PROFILE_ROOT"):
        if marker not in root_plan_entry:
            fail(f"root plan authoring command missing marker: {marker}")
    create_plan = read("template/.project-agent-workflow/scripts/create-plan.sh")
    for marker in (
        "plan_authoring.py", "--expect-input-sha256", "--print-digest",
        "legacy-input", "--check-admission",
    ):
        if marker not in create_plan:
            fail(f"generated plan creation must route through the checked input: {marker}")


def require_plan_execution_state_alignment(
    root: Path, fail: Callable[[str], None]
) -> None:
    root_execution_state = root / "scripts/plan-execution-state.py"
    template_execution_state = root / "template/.project-agent-workflow/scripts/plan-execution-state.py"
    if root_execution_state.read_bytes() != template_execution_state.read_bytes():
        fail("plan execution state root/template scripts differ")
    if (root_execution_state.stat().st_mode & 0o777) != (template_execution_state.stat().st_mode & 0o777):
        fail("plan execution state root/template script modes differ")
    execution_state_text = root_execution_state.read_text(encoding="utf-8")
    for marker in (
        '"diagnosis_required"', "MAX_DIAGNOSIS_ATTEMPTS",
        '"authoritative_failure"', '"failure_diagnosis"',
        "def load_authoritative_failure", "def load_diagnosis_evidence",
        '"diagnosis_read"', '"repair_plan"',
        "def initialize_reviewer_registry", "def admit_reviewer_session",
        '"registry-init"', '"--reviewer-registry"',
        '"reviewer_registry"', '"event_chain_digest"',
        '"execution_genesis_digest"', '"predecessor_checkpoint_bound"',
        '"migrate-checkpoint"', '"session_checkpoint_migrated"',
        "MAX_MIGRATION_COMPATIBILITY_EVENTS", "reserved event capacity",
    ):
        if marker not in execution_state_text:
            fail(f"plan execution state missing confirmed-diagnosis marker: {marker}")
