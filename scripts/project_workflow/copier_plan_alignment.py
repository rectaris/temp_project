"""Root-only Copier checks for plan source alignment."""

from pathlib import Path
from typing import Callable


def require_plan_restructuring_alignment(
    root: Path, fail: Callable[[str], None]
) -> None:
    root_restructure = root / "scripts/restructure-plan.py"
    template_restructure = root / "template/.project-agent-workflow/scripts/restructure-plan.py"
    # Stage D-5R B4 allowance: the template restructuring tool retired
    # with the template plan machinery; the correspondence binds the
    # template copy only while it exists. The root copy retires in B5,
    # and this allowance leaves with it.
    if not template_restructure.exists():
        return
    if root_restructure.read_bytes() != template_restructure.read_bytes():
        fail("plan restructuring root/template scripts differ")
    if (root_restructure.stat().st_mode & 0o777) != (template_restructure.stat().st_mode & 0o777):
        fail("plan restructuring root/template script modes differ")


def require_plan_authoring_library_alignment(
    root: Path, fail: Callable[[str], None]
) -> None:
    root_authoring = root / "scripts/project_workflow/plan_authoring.py"
    template_authoring = root / "template/.project-agent-workflow/scripts/plan_authoring.py"
    if root_authoring.read_bytes() != template_authoring.read_bytes():
        fail("plan authoring root/template libraries differ")
    if (root_authoring.stat().st_mode & 0o777) != (template_authoring.stat().st_mode & 0o777):
        fail("plan authoring root/template library modes differ")


def require_plan_scope_candidates_alignment(
    root: Path, fail: Callable[[str], None]
) -> None:
    root_scope = root / "scripts/project_workflow/plan_scope_candidates.py"
    template_scope = root / "template/.project-agent-workflow/scripts/plan_scope_candidates.py"
    if root_scope.read_bytes() != template_scope.read_bytes():
        fail("plan scope candidate root/template helpers differ")
    if (root_scope.stat().st_mode & 0o777) != (template_scope.stat().st_mode & 0o777):
        fail("plan scope candidate root/template helper modes differ")


def require_plan_repair_validation_alignment(
    root: Path, fail: Callable[[str], None]
) -> None:
    root_repair = root / "scripts/project_workflow/repair_validation.py"
    template_repair = root / "template/.project-agent-workflow/scripts/repair_validation.py"
    if root_repair.read_bytes() != template_repair.read_bytes():
        fail("repair validation root/template libraries differ")
    if (root_repair.stat().st_mode & 0o777) != (template_repair.stat().st_mode & 0o777):
        fail("repair validation root/template library modes differ")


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
    for marker in ('"--profile"', "PROFILE_ROOT", "default_profile"):
        if marker not in authoring_text:
            fail(f"plan authoring CLI missing marker: {marker}")


def require_plan_execution_state_alignment(
    root: Path, fail: Callable[[str], None]
) -> None:
    root_execution_state = root / "scripts/plan-execution-state.py"
    template_execution_state = root / "template/.project-agent-workflow/scripts/plan-execution-state.py"
    # Stage D-5R B4 allowance: the template execution-state wrapper
    # retired with the template plan machinery; the wrapper
    # correspondence binds it only while it exists. The root wrapper
    # retires in B5, and this allowance leaves with it. The core
    # correspondence below stays strict.
    if template_execution_state.exists():
        if root_execution_state.read_bytes() != template_execution_state.read_bytes():
            fail("plan execution state root/template scripts differ")
        if (root_execution_state.stat().st_mode & 0o777) != (template_execution_state.stat().st_mode & 0o777):
            fail("plan execution state root/template script modes differ")
    root_core = root / "scripts/execution-state-core.py"
    template_core = root / "template/.project-agent-workflow/scripts/execution-state-core.py"
    if root_core.read_bytes() != template_core.read_bytes():
        fail("execution state core root/template scripts differ")
    if (root_core.stat().st_mode & 0o777) != (template_core.stat().st_mode & 0o777):
        fail("execution state core root/template script modes differ")
    execution_state_text = (root_execution_state.read_text(encoding="utf-8")
                            + root_core.read_text(encoding="utf-8"))
    for marker in (
        '"diagnosis_required"', "MAX_DIAGNOSIS_ATTEMPTS",
        '"authoritative_failure"', '"failure_diagnosis"',
        "def load_authoritative_failure", "def load_diagnosis_evidence",
        '"diagnosis_read"', '"repair_plan"',
        "def initialize_reviewer_registry", "def admit_reviewer_session",
        '"registry-init"', '"--reviewer-registry"',
        '"reviewer_registry"', '"event_chain_digest"',
        '"execution_genesis_digest"', '"predecessor_checkpoint_bound"',
        '"session_checkpoint_migrated"',
        "MAX_MIGRATION_COMPATIBILITY_EVENTS", "reserved event capacity",
    ):
        if marker not in execution_state_text:
            fail(f"plan execution state missing confirmed-diagnosis marker: {marker}")


def require_plan_validation_witness_alignment(
    read: Callable[[str], str], fail: Callable[[str], None]
) -> None:
    # Stage D-5R B4: the witness-map validators lived in the template
    # planlib, which retired with the template plan machinery; their
    # marker assertions retire with it. The plan_validation_commands
    # copies survive, and their load_planlib / witness-check surface is
    # pruned in B7 (design Amendment 5).
    for relative in (
        "scripts/plan_validation_commands.py",
        "template/.project-agent-workflow/scripts/plan_validation_commands.py",
    ):
        text = read(relative)
        for marker in ("def load_planlib", "validate_validation_witness_map"):
            if marker not in text:
                fail(f"{relative} missing validation-witness check marker: {marker}")
