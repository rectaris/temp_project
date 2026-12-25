"""Test-only subprocess entry for the native review procedures (Issue #154 PR-3).

NativeReviewInputsTest used to drive the prepare / dispatch / collect
procedures through the retired worker's CLI (run-sandboxed-plan-worker.py).
The attribution collation in PR3-PREP.md showed that every asserted
observation point of the remaining methods is decided by the current
modules (native_review_inputs.prepare, native_review_execution.dispatch /
collect); the worker's CLI layer only parsed arguments, loaded the
fixture-installed module copies, delegated, and converted exceptions to
an exit code. This entry reproduces exactly that thin layer for the
three native review subcommands so the suite keeps its subprocess
observation points (exit code, stdout, request trace, process.json)
without the retired worker. It is not a distributed or user-facing CLI:
it lives under tests/, is absent from the template inventory, and has no
other subcommands.

Module location: the era worker loaded the modules installed next to
itself inside the fixture tree. This entry is invoked with the fixture
repository root as the working directory, so it resolves the same
fixture-installed copies from there, checking the root layout
(scripts/project_workflow/) and the generated layout
(.project-agent-workflow/scripts/) with the worker's own resolution
rule. The layout under test is anchored by the fixture-installed
runner file: the metadata fixtures copy both layouts' module files
into the repository, so module existence alone cannot disambiguate,
while exactly one layout directory carries the runner. The
source-tree copies are never substituted: several methods verify the
consumers that a Copier copy/update actually installed.

Retired CLI-form guarantees (never asserted by the suite, recorded in
PR3-PREP.md §2.4): the era worker's argparse refusal form (exit code 2
with usage text), the "sandboxed plan worker failed: ..." stderr
prefix, and the fixed generic message that replaced the text of
(OSError, ValueError, KeyError, TypeError) exceptions. This entry
converts refusals to exit code 1 and prints the exception text to
stderr for diagnosis only; that text is not an observation point.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
from pathlib import Path
import sys


class EntryError(Exception):
    """The fixture-installed native review modules are unavailable."""


def _module_path(filename: str) -> Path:
    root = Path.cwd()
    candidates = []
    for scripts in (root / "scripts", root / ".project-agent-workflow" / "scripts"):
        module_path = scripts / "project_workflow" / filename
        if not module_path.parent.is_dir():
            module_path = scripts / filename
        if module_path.is_file() and not module_path.is_symlink():
            anchored = (scripts / "run-sandboxed-plan-worker.py").is_file()
            candidates.append((anchored, module_path))
    for anchored, module_path in candidates:
        if anchored:
            return module_path
    if candidates:
        return candidates[0][1]
    raise EntryError("native review common module is unavailable")


def _load_module(filename: str):
    """Load one fixture-installed module copy, mirroring the era worker."""
    sys.dont_write_bytecode = True
    sys.pycache_prefix = os.devnull
    module_path = _module_path(filename)
    spec = importlib.util.spec_from_file_location(
        "native_review_test_entry_" + Path(filename).stem, module_path)
    if spec is None or spec.loader is None:
        raise EntryError("native review common module is unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except OSError as exc:
        raise EntryError("native review common module is unavailable") from exc
    return module


def _native_review(args: argparse.Namespace) -> int:
    inputs = _load_module("native_review_inputs.py")
    effects = None if args.command == "prepare-native-review" else _load_module(
        "native_review_execution.py")
    try:
        if args.command == "prepare-native-review":
            request = inputs.prepare(
                state_path=args.plan_execution_state, run_id=args.orchestration_run_id,
                lifecycle_state=args.lifecycle_state, purpose=args.purpose,
                before_evidence=args.before_evidence, after_evidence=args.after_evidence,
                authoring_input=args.authoring_input,
                output_format=args.format, previous_inputs=args.previous_inputs,
                diff_locations=args.diff_locations, review_locations=args.review_locations,
                read_guidance=args.read_guidance,
                diagnosis_observations=args.diagnosis_observations,
                diagnosis_observations_digest=args.diagnosis_observations_digest,
                reviewer_session_digest=args.reviewer_session_digest,
                candidate_worktree=args.candidate_worktree,
            )
            sys.stdout.buffer.write(request.encode("utf-8"))
            return 0
        try:
            # dispatch() may express a refusal as its return value (1)
            # rather than an exception; the value is the exit code, as
            # with the era worker (PR3-PREP.md §3.3).
            return effects.dispatch(args, inputs) if args.command == "dispatch-native-review" \
                else effects.collect(args, inputs)
        except effects.ExecutionError as exc:
            raise EntryError(str(exc)) from exc
    except inputs.PreparationError as exc:
        raise EntryError(str(exc)) from exc
    except (OSError, ValueError, KeyError, TypeError) as exc:
        # parent_authority.AuthorityError reaches this branch through
        # its ValueError base, exactly as it did in the era worker.
        raise EntryError(
            "native evidence is unavailable or inconsistent; "
            "retain originals and inspect local diagnostics") from exc


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Test-only entry for the native review procedures; "
                    "not a distributed or user-facing CLI.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare-native-review", "dispatch-native-review"):
        native = subparsers.add_parser(name)
        native.add_argument("--plan-execution-state", required=True)
        native.add_argument("--orchestration-run-id", required=True)
        native.add_argument("--lifecycle-state")
        native.add_argument("--purpose", choices=("route", "review", "diagnosis"),
                            required=name == "dispatch-native-review")
        native.add_argument("--before-evidence", action="append", default=[])
        native.add_argument("--after-evidence", action="append", default=[])
        native.add_argument("--authoring-input")
        native.add_argument("--read-guidance", action="store_true")
        native.add_argument("--previous-inputs")
        native.add_argument("--diagnosis-observations")
        native.add_argument("--diagnosis-observations-digest")
        native.add_argument("--reviewer-session-digest")
        native.add_argument("--candidate-worktree")
        if name == "prepare-native-review":
            native.add_argument("--format", choices=("text", "json"), default="text")
            native.add_argument("--diff-locations", action="store_true")
            native.add_argument("--review-locations", action="store_true")
        if name == "dispatch-native-review":
            native.add_argument("--trial-candidate-worktree")
            native.add_argument("--native-run-id", required=True)
            native.add_argument("--evidence-directory", required=True)
            native.add_argument("--native-executable")
            native.add_argument("--native-executable-digest")
            native.add_argument("--native-account-home")
            native.add_argument("--provider-configured", action="store_true")
            native.add_argument("--task-authorized", action="store_true")
        native.set_defaults(handler=_native_review)
    intake = subparsers.add_parser("collect-native-review")
    intake.add_argument("--evidence-directory", required=True)
    intake.add_argument("--event-id", required=True)
    intake.set_defaults(handler=_native_review)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        return int(args.handler(args))
    except EntryError as exc:
        print(f"native review test entry failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
