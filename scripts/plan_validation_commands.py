#!/usr/bin/env python3
"""Validate plan manifest validation commands without invoking a shell."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib.util
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from types import ModuleType


class ValidationCommandError(ValueError):
    pass


SHELL_METACHARS = frozenset(";|&<>`$\\\n\r")
UNSUPPORTED_CHARS = frozenset("\"'~*?[]{}()")
ENV_ASSIGNMENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")

PYTHON_SCRIPT_ARGUMENTS = {
    "scripts/check-root-agent-policy.py": {(), ("--include-holdout",)},
    "scripts/check-codex-toml.py": {()},
    # Retained under the B7 entry pruning (Amendment 5, consultation
    # 2026-12-13-stageD5-impl-b7-prose-sweep Q1b): the root
    # validate-changes selector still emits these commands for a tree
    # that keeps a managed plan index and the helpers, and
    # ValidateChangesTest binds selector-to-allowlist admission. The
    # helpers themselves retired in B5; the entries are the selector's
    # contract, not a live root command surface.
    "scripts/lint-plan-docs.py": {()},
    "scripts/format-plan-docs.py": {("--check",)},
    "scripts/security-static-check.py": {(), ("--changed",), ("--managed",)},
    "scripts/structure-map.py": {("--check",)},
    "scripts/plan_validation_commands.py": {("--self-test",)},
    "scripts/check-copier-template.py": {()},
    # Retained under the B7 entry pruning (Amendment 5, consultation
    # 2026-12-13-stageD5-impl-b7-prose-sweep Q1b): reconstructed historical
    # plan manifests declare this exact command, and the retained
    # reconstructed-command tests bind its acceptance. The tool itself is
    # retired; the entry is historical-manifest data, not a live command.
    "scripts/restructure-plan.py": {("--verify",)},
    "scripts/project_workflow/copier_fixture.py": {("--check", "tests/copier-update.sh")},
    "scripts/project_workflow/copier_fixture_validator.py": {("--check", "tests/copier-update.sh")},
    "tests/test-copier-fixture.py": {()},
    "tests/test-shell-lexical.py": {()},
    "tests/test-shell-functions.py": {()},
    "tests/test-shell-execution.py": {()},
    "tests/test-copier-fixture-validator.py": {()},
    "tests/copier_fixture_validator/contract.py": {()},
    "tests/copier_fixture_validator/inventory.py": {()},
    "tests/copier_fixture_validator/execution.py": {()},
    "tests/copier_fixture_validator/grammar.py": {()},
    "tests/copier_fixture_validator/placement.py": {()},
    "tests/test-copier-migration.py": {()},
    "tests/test-git-retirement.py": {()},
    "tests/test-validation-tools.py": {()},
    "tests/test-harness-comparison.py": {(), ("--generated",)},
    "tests/test-harness-profiles.py": {()},
    "tests/test-agent-eval.py": {()},
    "tests/test-referent-contract.py": {()},
    "tests/test-hooks.py": {()},
    "tests/test-verify-copier-update.py": {()},
}
# The lint wrapper decides which Ruff runs, so a declared lint check that an
# inherited environment can redirect would report success without linting. Only
# the isolated launch is declarable, and it stays a separate table so adding an
# ordinary allowlist entry can never grant that weaker form.
PYTHON_ISOLATED_SCRIPT_ARGUMENTS = {
    "scripts/lint-python.py": {()},
}
VALIDATE_CHANGES_FLAGS = frozenset({"--all", "--staged", "--print-only", "--json"})
COPIER_FIXTURE_VALIDATOR_SELECTOR = "tests/select-copier-fixture-validator-tests.py"
SHELL_SCRIPT_ARGUMENTS = {
    # Shell spellings of the retained lint/format family above.
    "scripts/lint-plan-docs.sh": {()},
    "scripts/format-plan-docs.sh": {("--check",)},
    "scripts/check-agent-completion.sh": {()},
}
DIRECT_SCRIPT_ARGUMENTS = {
    "scripts/lint-project-workflow.sh": {()},
    "tests/copier-minimum.sh": {()},
    "tests/copier-update.sh": {(), ("--require-copier",)},
    "tests/smoke.sh": {()},
}
NPM_VALIDATION_SCRIPTS = frozenset({"build", "test", "test:unit", "lint", "typecheck", "verify"})
PYTEST_PREFIXES = (("pytest",), ("python3", "-m", "pytest"), ("uv", "run", "pytest"))
RECONSTRUCTED_PLAN_PYTHON_COMPILE = (
    "python3",
    "-m",
    "py_compile",
    "scripts/project_workflow/copier_fixture.py",
    "tests/test-copier-fixture.py",
)
DECOMPOSED_LAYER_COMPILES: tuple[tuple[str, ...], ...] = (
    (
        "python3", "-m", "py_compile",
        "scripts/project_workflow/shell_lexical.py",
        "tests/test-shell-lexical.py",
    ),
    (
        "python3", "-m", "py_compile",
        "scripts/project_workflow/shell_functions.py",
        "tests/test-shell-functions.py",
    ),
    (
        "python3", "-m", "py_compile",
        "scripts/project_workflow/shell_execution.py",
        "tests/test-shell-execution.py",
    ),
    (
        "python3", "-m", "py_compile",
        "scripts/project_workflow/copier_fixture_validator.py",
        "tests/test-copier-fixture-validator.py",
    ),
)
DECOMPOSED_AGGREGATE_COMPILE = (
    "python3", "-m", "py_compile",
    "scripts/project_workflow/shell_lexical.py",
    "tests/test-shell-lexical.py",
    "scripts/project_workflow/shell_functions.py",
    "tests/test-shell-functions.py",
    "scripts/project_workflow/shell_execution.py",
    "tests/test-shell-execution.py",
    "scripts/project_workflow/copier_fixture_validator.py",
    "tests/test-copier-fixture-validator.py",
)
_DECOMPOSED_PATHS = frozenset(
    Path(p) for argv in DECOMPOSED_LAYER_COMPILES for p in argv[3:]
)
RECONSTRUCTED_PLAN_PYTHON_COMPILE_PATHS = frozenset(
    Path(raw_path) for raw_path in RECONSTRUCTED_PLAN_PYTHON_COMPILE[3:]
) | _DECOMPOSED_PATHS


@dataclass(frozen=True)
class ValidationCommand:
    raw: str
    argv: tuple[str, ...]


def extract_validation_commands(plan_path: Path) -> list[str]:
    lines = plan_path.read_text(encoding="utf-8").splitlines()
    commands: list[str] = []
    in_validation = False
    for line in lines:
        if line.startswith("## "):
            break
        if line == "validation:":
            in_validation = True
            continue
        if in_validation:
            if line.startswith("  - "):
                commands.append(line[4:])
                continue
            if line and not line.startswith(" "):
                break
    if not commands:
        raise ValidationCommandError(f"validation list is empty in {plan_path}")
    return commands


def parse_validation_command(command: str) -> ValidationCommand:
    if not command.strip():
        raise ValidationCommandError("validation command must not be empty")
    if command != command.strip():
        raise ValidationCommandError(f"validation command has surrounding whitespace: {command!r}")

    bad_shell = sorted({char for char in command if char in SHELL_METACHARS})
    if bad_shell:
        raise ValidationCommandError(
            f"shell metacharacter is not allowed in validation command: {''.join(bad_shell)!r}"
        )

    bad_unsupported = sorted({char for char in command if char in UNSUPPORTED_CHARS})
    if bad_unsupported:
        raise ValidationCommandError(
            f"unsupported character is not allowed in validation command: {''.join(bad_unsupported)!r}"
        )

    try:
        argv = tuple(shlex.split(command, posix=True))
    except ValueError as exc:
        raise ValidationCommandError(f"could not parse validation command: {exc}") from exc

    if not argv:
        raise ValidationCommandError("validation command must not be empty")
    if ENV_ASSIGNMENT_RE.match(argv[0]):
        raise ValidationCommandError("environment assignment is not allowed in validation command")

    validate_argv(argv, command)
    return ValidationCommand(raw=command, argv=argv)


def validate_argv(argv: tuple[str, ...], command: str) -> None:
    if any(
        checker(argv)
        for checker in (
            is_git_diff_check,
            is_python_script_check,
            is_isolated_python_script_check,
            is_validate_changes,
            is_copier_fixture_validator_selector,
            is_shell_script_check,
            is_direct_script_check,
            is_npm_script_check,
            is_script_syntax_check,
            is_python_compile,
            is_pytest_check,
        )
    ):
        return
    raise ValidationCommandError(f"validation command is not allowlisted: {command}")


def has_allowed_suffix(
    argv: tuple[str, ...],
    prefix: tuple[str, ...],
    suffixes: set[tuple[str, ...]],
) -> bool:
    return argv[: len(prefix)] == prefix and argv[len(prefix) :] in suffixes


def is_git_diff_check(argv: tuple[str, ...]) -> bool:
    return has_allowed_suffix(argv, ("git", "diff"), {("--check",), ("--cached", "--check")})


def is_python_script_check(argv: tuple[str, ...]) -> bool:
    if len(argv) < 2 or argv[0] != "python3":
        return False
    script = argv[1]
    suffixes = PYTHON_SCRIPT_ARGUMENTS.get(script)
    return suffixes is not None and tuple(argv[2:]) in suffixes


def is_isolated_python_script_check(argv: tuple[str, ...]) -> bool:
    if len(argv) < 3 or argv[:2] != ("python3", "-I"):
        return False
    suffixes = PYTHON_ISOLATED_SCRIPT_ARGUMENTS.get(argv[2])
    return suffixes is not None and tuple(argv[3:]) in suffixes


def is_validate_changes(argv: tuple[str, ...]) -> bool:
    if argv[:2] != ("python3", "scripts/validate-changes.py"):
        return False
    flags = argv[2:]
    if len(flags) != len(set(flags)) or any(flag not in VALIDATE_CHANGES_FLAGS for flag in flags):
        return False
    return not ({"--all", "--staged"} <= set(flags))


def is_copier_fixture_validator_selector(argv: tuple[str, ...]) -> bool:
    if argv[:2] != ("python3", COPIER_FIXTURE_VALIDATOR_SELECTOR):
        return False
    flags = argv[2:]
    if len(flags) != len(set(flags)) or any(flag not in VALIDATE_CHANGES_FLAGS for flag in flags):
        return False
    return not ({"--all", "--staged"} <= set(flags))


def is_shell_script_check(argv: tuple[str, ...]) -> bool:
    if len(argv) < 2 or argv[0] != "sh":
        return False
    suffixes = SHELL_SCRIPT_ARGUMENTS.get(argv[1])
    return suffixes is not None and tuple(argv[2:]) in suffixes


def is_direct_script_check(argv: tuple[str, ...]) -> bool:
    suffixes = DIRECT_SCRIPT_ARGUMENTS.get(argv[0])
    return suffixes is not None and tuple(argv[1:]) in suffixes


def is_npm_script_check(argv: tuple[str, ...]) -> bool:
    return len(argv) == 3 and argv[:2] == ("npm", "run") and argv[2] in NPM_VALIDATION_SCRIPTS


def is_script_syntax_check(argv: tuple[str, ...]) -> bool:
    if len(argv) != 3 or argv[:2] not in {("sh", "-n"), ("bash", "-n")}:
        return False
    script = Path(argv[2])
    # A syntax check parses the named file and never runs it, so containment is
    # the whole boundary. Which repository root a contained path sits under
    # would only encode one project's layout. The suffix restriction stays
    # because the change-aware selector emits this check for a .sh path only.
    return not (script.is_absolute() or ".." in script.parts or script.suffix != ".sh")


def is_python_compile(argv: tuple[str, ...]) -> bool:
    if len(argv) < 4 or argv[:3] != ("python3", "-m", "py_compile"):
        return False
    if RECONSTRUCTED_PLAN_PYTHON_COMPILE_PATHS.intersection(map(Path, argv[3:])):
        return (
            argv == RECONSTRUCTED_PLAN_PYTHON_COMPILE
            or argv in DECOMPOSED_LAYER_COMPILES
            or argv == DECOMPOSED_AGGREGATE_COMPILE
        )
    for raw_path in argv[3:]:
        path = Path(raw_path)
        if path.is_absolute() or ".." in path.parts or path.suffix != ".py":
            return False
        if path.parts[0] not in {
            "scripts",
            "tests",
            ".codex",
            ".project-agent-workflow",
            "template",
        }:
            return False
    return True


def is_pytest_check(argv: tuple[str, ...]) -> bool:
    prefix = next((candidate for candidate in PYTEST_PREFIXES if argv[: len(candidate)] == candidate), None)
    if prefix is None:
        return False
    paths = argv[len(prefix) :]
    for raw_path in paths:
        path = Path(raw_path)
        if path.is_absolute() or ".." in path.parts or path.parts[0] != "tests":
            return False
    return True


def parse_validation_commands(commands: list[str]) -> list[ValidationCommand]:
    return [parse_validation_command(command) for command in commands]


def load_planlib() -> ModuleType:
    candidates = (
        Path(__file__).with_name("planlib.py"),
        Path(__file__).resolve().parents[1]
        / "template/.project-agent-workflow/scripts/planlib.py",
        # Stage D-5R B3/B4 retired both live planlib copies; the
        # witness-map validation this module performs is over
        # historical manifests, so the pinned era planlib is the
        # surviving implementation (Amendment 11).
        Path(__file__).resolve().parents[1]
        / "tests/fixtures/execution-state-era/managed/planlib.py",
    )
    for candidate in candidates:
        if not candidate.is_file():
            continue
        spec = importlib.util.spec_from_file_location("plan_validation_commands_planlib", candidate)
        if spec is None or spec.loader is None:
            continue
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    raise ValidationCommandError("could not locate managed planlib.py")


def check_plan(path: Path) -> list[ValidationCommand]:
    commands = parse_validation_commands(extract_validation_commands(path))
    planlib = load_planlib()
    try:
        planlib.validate_validation_witness_map(planlib.parse_manifest(path), plan_path=path)
    except ValueError as exc:
        raise ValidationCommandError(str(exc)) from exc
    return commands


def run_plan(path: Path) -> None:
    for command in check_plan(path):
        print(f"+ {shlex.join(command.argv)}", flush=True)
        subprocess.run(command.argv, check=True)


def self_test() -> None:
    parse_validation_command("git diff --check")
    parse_validation_command("python3 -m py_compile scripts/example.py tests/example.py")
    parse_validation_command("python3 -m pytest")
    parse_validation_command("npm run typecheck")
    parse_validation_command("sh -n scripts/example.sh")
    parse_validation_command("scripts/lint-project-workflow.sh")
    parse_validation_command("tests/smoke.sh")
    for bad in (
        "git diff --check; rm -rf .",
        "FOO=1 pytest",
        "python3 - <<EOF",
        "npm run prepublish",
        "python3 -m pytest -q",
    ):
        try:
            parse_validation_command(bad)
        except ValidationCommandError:
            continue
        raise ValidationCommandError(f"self-test accepted unsafe command: {bad}")
    with tempfile.TemporaryDirectory() as tmp:
        plan = Path(tmp) / "plan.md"
        plan.write_text(
            "# Plan title\n\nvalidation:\n  - git diff --check\n\n## Tasks\n\n- [ ] example\n",
            encoding="utf-8",
        )
        if [item.raw for item in check_plan(plan)] != ["git diff --check"]:
            raise ValidationCommandError("self-test did not parse validation after the plan title")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command")

    check_parser = subparsers.add_parser("check-plan")
    check_parser.add_argument("plan_path", type=Path)

    run_parser = subparsers.add_parser("run-plan")
    run_parser.add_argument("plan_path", type=Path)

    commands_parser = subparsers.add_parser("check-commands")
    commands_parser.add_argument("commands", nargs="+")

    parser.add_argument("--self-test", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.self_test:
            self_test()
        elif args.command == "check-plan":
            check_plan(args.plan_path)
        elif args.command == "run-plan":
            run_plan(args.plan_path)
        elif args.command == "check-commands":
            parse_validation_commands(args.commands)
        else:
            parser.print_help()
            return 2
    except ValidationCommandError as exc:
        print(f"error: {exc}", file=sys.stderr)
        print(
            "Next: keep validation entries as single allowlisted commands, then rerun "
            "`python3 scripts/plan_validation_commands.py check-plan <plan>`.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
