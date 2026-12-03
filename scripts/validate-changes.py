#!/usr/bin/env python3
"""Select and run generic validation commands from changed files."""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import plan_validation_commands


ROOT = Path.cwd()
OUTPUT_LIMIT = 4000
EXCLUDED_CHANGE_PREFIXES = (".project-agent-workflow-migration/",)


class GitQueryError(RuntimeError):
    """A Git command needed to determine changed files failed."""


def git(args: list[str]) -> list[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if result.returncode != 0:
        raise GitQueryError(f"Git query failed ({result.returncode}): {shlex.join(['git', *args])}")
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def changed_files(mode: str) -> tuple[list[str], str]:
    staged = filter_changed_files(git(["diff", "--cached", "--name-only"]))
    if mode == "staged":
        return staged, "staged"
    if mode == "auto" and staged:
        return staged, "staged"
    paths = set(staged)
    paths.update(git(["diff", "--name-only"]))
    paths.update(git(["ls-files", "--others", "--exclude-standard"]))
    return filter_changed_files(paths), "all"


def filter_changed_files(paths: list[str] | set[str]) -> list[str]:
    return sorted(
        path
        for path in paths
        if not any(path.startswith(prefix) for prefix in EXCLUDED_CHANGE_PREFIXES)
    )


def existing(path: str) -> bool:
    return (ROOT / path).exists()


# --- active plan index grammar: keep byte-identical across enforcing commands ---
ACTIVE_INDEX_TITLE = "# Active Plan"
ACTIVE_INDEX_EMPTY_BODY = "No active development items."
ACTIVE_INDEX_HEADER = "id\tpath\tstatus"
ACTIVE_INDEX_STATUSES = ("in_progress", "ready_to_archive", "deferred", "replan_required")
ACTIVE_INDEX_ID_RE = re.compile(r"[0-9]{3}")
ACTIVE_INDEX_ROW_PATH_RE = re.compile(r"docs/plan/active/([0-9]{3})-[a-z0-9][a-z0-9-]*\.md")
ACTIVE_INDEX_NOT_ADOPTED = (
    "docs/plan/plan.md does not open with the active plan index title, so it has not "
    "adopted the index format. This is not a first-line defect: the whole document must "
    'be the title "# Active Plan", one blank line, and then either the single line '
    '"No active development items." or the tab header "id\\tpath\\tstatus" followed by '
    "one tab-separated row per active plan. Nothing else may remain. Adopting the format "
    "therefore discards whatever this document holds now, so when that content is owned "
    "by the project rather than the template, confirm the change with its owner instead "
    "of rewriting the document to satisfy this check."
)


class ActiveIndexError(ValueError):
    """Raised when the active plan index is not one accepted representation."""


def read_active_index(path: Path) -> str:
    """Read one active plan index without newline translation."""

    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ActiveIndexError(f"active plan index is not UTF-8 text: {exc}") from exc


def parse_active_index(text: str) -> list[tuple[str, str, str]]:
    """Return the rows of one exact accepted active plan index document.

    The empty representation is the title, one blank line, and the empty
    marker. The populated representation is the title, one blank line, the
    actual-tab header, and one or more actual-tab rows. Every other nonempty
    document is rejected whole instead of being partially parsed.

    Whether the document opens with the title is decided before the
    document-wide newline rules, because a document that never adopted this
    format must be named as such rather than reported for a stray line ending
    it was never expected to carry.
    """

    if text.split("\n", 1)[0].rstrip("\r") != ACTIVE_INDEX_TITLE:
        raise ActiveIndexError(ACTIVE_INDEX_NOT_ADOPTED)
    if "\r" in text or not text.endswith("\n") or text.endswith("\n\n"):
        raise ActiveIndexError("active plan index must end with exactly one trailing newline")
    lines = text.split("\n")[:-1]
    if lines[:2] != [ACTIVE_INDEX_TITLE, ""]:
        raise ActiveIndexError("active plan index must start with its title and one blank line")
    body = lines[2:]
    if not body:
        raise ActiveIndexError("active plan index must hold the empty marker or the header")
    if body[0] == ACTIVE_INDEX_EMPTY_BODY:
        if len(body) > 1:
            raise ActiveIndexError("empty active plan index must hold no other content")
        return []
    if body[0] != ACTIVE_INDEX_HEADER:
        raise ActiveIndexError(f"active plan index needs the exact tab header: {body[0]!r}")
    if len(body) == 1:
        raise ActiveIndexError("active plan index header must be followed by at least one row")
    rows: list[tuple[str, str, str]] = []
    for line in body[1:]:
        columns = line.split("\t")
        if len(columns) != 3:
            raise ActiveIndexError(f"active plan index row needs three tab columns: {line!r}")
        plan_id, path, status = columns
        if ACTIVE_INDEX_ID_RE.fullmatch(plan_id) is None:
            raise ActiveIndexError(f"active plan index row needs a three-digit id: {line!r}")
        match = ACTIVE_INDEX_ROW_PATH_RE.fullmatch(path)
        if match is None:
            raise ActiveIndexError(f"active plan index row needs a normalized path: {line!r}")
        if match.group(1) != plan_id:
            raise ActiveIndexError(f"active plan index row id does not match its file: {line!r}")
        if status not in ACTIVE_INDEX_STATUSES:
            raise ActiveIndexError(f"active plan index row status is not allowed: {line!r}")
        if any(plan_id == row[0] for row in rows):
            raise ActiveIndexError(f"duplicate active plan index id: {plan_id}")
        if any(path == row[1] for row in rows):
            raise ActiveIndexError(f"duplicate active plan index path: {path}")
        rows.append((plan_id, path, status))
    return rows


def render_active_index(rows: list[tuple[str, str, str]]) -> str:
    """Serialize fully parsed rows as the single canonical representation."""

    if rows:
        body = "\n".join("\t".join(row) for row in rows)
        text = f"{ACTIVE_INDEX_TITLE}\n\n{ACTIVE_INDEX_HEADER}\n{body}\n"
    else:
        text = f"{ACTIVE_INDEX_TITLE}\n\n{ACTIVE_INDEX_EMPTY_BODY}\n"
    if parse_active_index(text) != rows:
        raise ActiveIndexError("canonical active plan index serialization failed")
    return text
# --- end active plan index grammar ---

def managed_plan_index() -> Path | None:
    """Return the active plan index when this project keeps one.

    Every project that keeps ``docs/plan/plan.md`` is held to the same index
    grammar. Whether the project has adopted that grammar is not inferred from
    the presence of ``docs/plan/active/`` or from the document's own contents,
    because inferring it let a project that kept an unadopted document be
    reported as holding a malformed one, and let this command and
    ``check-agent-completion.sh`` reach different conclusions about the same
    file.
    """

    path = ROOT / "docs/plan/plan.md"
    return path if path.is_file() else None


def active_plan_index_fault() -> str | None:
    """Report one fault when a managed active plan index is not canonical."""

    path = managed_plan_index()
    if path is None:
        return None
    try:
        parse_active_index(read_active_index(path))
    except ActiveIndexError as exc:
        return str(exc)
    return None


def uses_managed_plan_format() -> bool:
    return managed_plan_index() is not None


def add_command(commands: list[list[str]], command: list[str]) -> None:
    if command not in commands:
        commands.append(command)


def select_commands(paths: list[str], diff_mode: str) -> list[list[str]]:
    commands: list[list[str]] = []
    if diff_mode == "staged":
        add_command(commands, ["git", "diff", "--cached", "--check"])
    else:
        add_command(commands, ["git", "diff", "--cached", "--check"])
        add_command(commands, ["git", "diff", "--check"])

    shell_paths = [path for path in paths if path.endswith(".sh") and existing(path)]
    for path in shell_paths:
        add_command(commands, ["sh", "-n", path])

    py_files = [path for path in paths if path.endswith(".py") and existing(path)]
    if py_files:
        add_command(commands, ["python3", "-m", "py_compile", *py_files])

    lint_inputs = {
        "pyproject.toml", "uv.lock", "tools/python-quality/requirements.txt",
        "tools/python-quality/ruff.toml",
        "template/.project-agent-workflow/tools/python-quality/requirements.txt",
        "template/.project-agent-workflow/tools/python-quality/ruff.toml",
    }
    if any(
        path in lint_inputs or (
            path.endswith(".py")
            and path.startswith(("scripts/", "tests/", "template/.project-agent-workflow/scripts/"))
        )
        for path in paths
    ) and existing("scripts/lint-python.py"):
        add_command(commands, ["python3", "-I", "scripts/lint-python.py"])

    if any(path.endswith(".toml") or path.startswith(".codex/") for path in paths) and existing("scripts/check-codex-toml.py"):
        add_command(commands, ["python3", "scripts/check-codex-toml.py"])

    managed_plan_format = uses_managed_plan_format()
    if managed_plan_format and any(path.startswith("docs/plan/") or path.startswith("scripts/") for path in paths) and existing("scripts/lint-plan-docs.py"):
        add_command(commands, ["python3", "scripts/lint-plan-docs.py"])

    if managed_plan_format and any(path.startswith("docs/plan/") for path in paths) and existing("scripts/format-plan-docs.py"):
        add_command(commands, ["python3", "scripts/format-plan-docs.py", "--check"])

    if any(path.startswith(".github/") or path.startswith("scripts/") for path in paths) and existing("scripts/security-static-check.py"):
        add_command(commands, ["python3", "scripts/security-static-check.py", "--changed"])

    if any(path in {"AGENTS.md", "docs/agent/spec-index.yaml"} or path.startswith("docs/agent/") for path in paths) and existing("scripts/structure-map.py"):
        add_command(commands, ["python3", "scripts/structure-map.py", "--check"])

    return commands


def validate_selected_commands(commands: list[list[str]]) -> None:
    raw_commands = [shlex.join(command) for command in commands]
    plan_validation_commands.parse_validation_commands(raw_commands)


def command_records(commands: list[list[str]]) -> list[dict[str, object]]:
    return [{"argv": command, "raw": shlex.join(command)} for command in commands]


def output_tail(value: str) -> str:
    if len(value) <= OUTPUT_LIMIT:
        return value
    return value[-OUTPUT_LIMIT:]


def print_json(value: dict[str, object]) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def regular_check(path: str) -> bool:
    """Do not introduce execution through an unavailable or symlinked check."""
    if Path(path).is_absolute() or ".." in Path(path).parts:
        return False
    target = ROOT
    for part in Path(path).parts:
        target /= part
        if target.is_symlink():
            return False
    return target.is_file()


def regular_command_files(command: list[str]) -> bool:
    if command[0] == "git":
        return True
    if command[:3] == ["python3", "-m", "py_compile"]:
        paths = command[3:]
    elif command[:2] in (["sh", "-n"], ["bash", "-n"]):
        paths = command[2:]
    elif command[:2] == ["python3", "-I"]:
        paths = command[2:3]
    elif command[0] == "python3":
        paths = command[1:2]
    elif "/" in command[0]:
        paths = command[:1]
    else:
        return False
    return bool(paths) and all(regular_check(path) for path in paths)


def normative_registrations() -> set[str]:
    """Read the two fixed declaration owners without importing their code."""
    sources = (
        ("scripts/check-root-agent-policy.py", {"REQUIRED_ROOT_FILES"}),
        (
            "scripts/project_workflow/decision_reuse_contract.py",
            {"DECISION_REUSE_REFERENCE", "DECISION_REUSE_GENERATED_REFERENCE"},
        ),
    )
    values: dict[str, object] = {}
    try:
        for source, names in sources:
            if not regular_check(source):
                return set()
            tree = ast.parse((ROOT / source).read_text(encoding="utf-8"))
            for node in tree.body:
                if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                    continue
                target = node.targets[0]
                if isinstance(target, ast.Name) and target.id in names:
                    if target.id in values:
                        return set()
                    values[target.id] = ast.literal_eval(node.value)
    except (OSError, UnicodeError, SyntaxError, ValueError):
        return set()
    required = values.get("REQUIRED_ROOT_FILES")
    reference = values.get("DECISION_REUSE_REFERENCE")
    generated = values.get("DECISION_REUSE_GENERATED_REFERENCE")
    if (not isinstance(required, (list, tuple))
            or not all(isinstance(path, str) for path in required)
            or not isinstance(reference, str) or not isinstance(generated, str)):
        return set()
    return set(required) | {reference, "template/" + generated}


def early_commands(paths: list[str], diff_mode: str) -> tuple[list[list[str]], list[dict[str, object]], list[str]]:
    commands: list[list[str]] = []
    reasons: list[dict[str, object]] = []
    uncovered = set(paths)
    unavailable = set()

    def choose(argv: list[str], matched: list[str], reason: str, source: str, *, covers: bool = True) -> None:
        script = argv[1] if argv[0] == "python3" else argv[0]
        if not matched:
            return
        if not regular_check(script):
            unavailable.update(matched)
            return
        add_command(commands, argv)
        reasons.append({"argv": argv, "paths": matched, "reason": reason, "source": source, "selected": True})
        if covers:
            uncovered.difference_update(matched)

    normative_candidates = [path for path in paths if path.startswith((
        "docs/agent/", "references/", ".codex/skills/",
        "template/.project-agent-workflow/docs/agent/",
        "template/.project-agent-workflow/skills/",
    )) or path in {"AGENTS.md", "SKILL.md"}]
    registered = normative_registrations()
    normative = [path for path in normative_candidates if path in registered]
    unavailable.update(path for path in normative_candidates if path not in registered)
    choose(
        ["python3", "scripts/check-root-agent-policy.py", "--include-holdout"],
        normative, "Existing normative, routing and preflight-reference prose checks.",
        "Root policy and shared decision-reuse contract:literal path registrations",
    )
    distribution = [
        path for path in paths if path.startswith("template/") or path in {
            "copier.yml", "tests/fixtures/orchestration/copier-update-source-inventory.txt",
        }
    ]
    choose(
        ["python3", "scripts/check-copier-template.py"], distribution,
        "Existing distribution inventory and alignment checks; unregistered content/caller coverage remains required.",
        "scripts/check-copier-template.py", covers=False,
    )
    choose(
        ["tests/copier-update.sh", "--require-copier"], distribution,
        "Existing update consumers and project-owned protection; unregistered content/caller coverage remains required.",
        "tests/copier-update.sh", covers=False,
    )
    copier_inputs = [path for path in paths if path in {
        "tests/copier-update.sh",
        "tests/validation_tools/plan_authoring.py",
        "tests/validation_tools/worktrees.py",
    } and regular_check(path)]
    choose(
        ["tests/copier-update.sh", "--require-copier"], copier_inputs,
        "Existing installed-source and accepted-base consumers; other fixture/caller coverage remains required.",
        "tests/copier-update.sh:run_python_source_case", covers=False,
    )
    callers = [path for path in paths if path in {
        ".github/workflows/codex-ci-autofix.yml",
        "template/.github/workflows/codex-ci-autofix.yml.jinja",
        "scripts/validate-changes.py",
        "template/.project-agent-workflow/scripts/validate-changes.py",
        "tests/validation_tools/changes.py", "tests/validation_tools/support.py",
        "scripts/project_workflow/process_runtime.py",
        "template/.project-agent-workflow/scripts/process_runtime.py",
        "scripts/project_workflow/parent_authority.py",
        "template/.project-agent-workflow/scripts/parent_authority.py",
        "scripts/build-plan-question-set.py",
        "scripts/project_workflow/publication_preflight.py",
        "template/.project-agent-workflow/scripts/publication_preflight.py",
        "scripts/project_workflow/native_review_execution.py",
        "template/.project-agent-workflow/scripts/native_review_execution.py",
        "scripts/run-read-only-worker.py",
        "template/.project-agent-workflow/scripts/run-read-only-worker.py",
        "scripts/check-external-service-policy.py",
        "scripts/validate-copier-update.py",
        "template/.project-agent-workflow/scripts/validate-copier-update.py",
        "scripts/lint-python.py",
        "template/.project-agent-workflow/scripts/lint-python.py",
        "tests/validation_tools/process_runtime.py",
        "tests/validation_tools/publication_preflight.py",
        "tests/validation_tools/native_review_inputs.py",
        "tests/validation_tools/external.py",
        "tests/validation_tools/python_lint.py",
        "tests/validation_tools/generated.py",
        "tests/test-validation-tools.py",
        "tests/validation_tools/parent_authority.py",
        "tests/validation_tools/question_set.py",
    }]
    choose(
        ["python3", "tests/test-validation-tools.py"], callers,
        "Existing local-child, policy, native/publication and generated-consumer regression tests.",
        "tests/test-validation-tools.py:registered behavioral domains",
    )
    backend_fixtures = [path for path in paths if path in {
        "tests/opencode_go_helpers.py",
        "scripts/run-read-only-worker.py",
        "template/.project-agent-workflow/scripts/run-read-only-worker.py",
        "scripts/project_workflow/process_runtime.py",
        "template/.project-agent-workflow/scripts/process_runtime.py",
    }]
    choose(
        ["python3", "tests/test-sandboxed-plan-worker.py"], backend_fixtures,
        "Existing read-only invocation/backend consumers; full validation and unresolved correspondence remain required.",
        "tests/test-sandboxed-plan-worker.py:read-only invocation test classes", covers=False,
    )
    defaults = select_commands(paths, diff_mode)
    validate_selected_commands(defaults)
    for command in defaults:
        if not regular_command_files(command):
            unavailable.update(paths)
            reasons.append({
                "argv": command, "paths": paths, "source": "select_commands", "selected": False,
                "reason": "Not selected: unavailable or symlinked repository file operand; retain full validation.",
            })
            continue
        if command not in commands:
            add_command(commands, command)
            reasons.append({
                "argv": command, "paths": [], "source": "select_commands", "selected": True,
                "reason": "Existing default change checks; syntax alone does not establish caller coverage.",
            })
    uncovered.update(unavailable)
    return commands, reasons, sorted(uncovered)


def remaining_validation() -> dict[str, object]:
    """Resolve declarations for reporting only; never run or waive them here."""
    sources: list[str] = []
    commands: list[list[str]] = []
    unresolved: list[str] = []
    index = managed_plan_index()
    rows = parse_active_index(read_active_index(index)) if index is not None else []
    for _, path, status in rows:
        if status != "in_progress":
            continue
        sources.append(path)
        try:
            if not regular_check(path):
                raise ValueError("unavailable validation source")
            declared = plan_validation_commands.extract_validation_commands(ROOT / path)
            for command in plan_validation_commands.parse_validation_commands(declared):
                add_command(commands, list(command.argv))
        except (OSError, UnicodeError, ValueError):
            unresolved.append(path)
    if not sources:
        mandatory = ["scripts/lint-project-workflow.sh", "tests/smoke.sh"]
        if all(regular_check(path) for path in mandatory):
            sources.append("AGENTS.md")
            commands = [[path] for path in mandatory]
            validate_selected_commands(commands)
        else:
            unresolved.append("No active plan or installed root mandatory-validation entrypoints.")
    return {
        "sources": sources, "commands": command_records(commands),
        "unresolved": unresolved, "status": "still_required",
    }


def run_early(paths: list[str], diff_mode: str, args: argparse.Namespace) -> int:
    started = time.monotonic()
    commands: list[list[str]] = []
    reasons: list[dict[str, object]] = []
    uncovered = list(paths)
    report: dict[str, object] = {
        "changed_files": paths, "commands": command_records(commands), "diff_mode": diff_mode,
        "selection_reasons": reasons, "uncovered_paths": uncovered,
        "purpose": "Early diagnosis only; not formal validation or acceptance.",
        "results": [], "status": "selected_early_diagnostics",
    }
    try:
        commands, reasons, uncovered = early_commands(paths, diff_mode)
        report.update(commands=command_records(commands), selection_reasons=reasons, uncovered_paths=uncovered)
        validate_selected_commands(commands)
        report["remaining_validation"] = remaining_validation()
    except (OSError, UnicodeError, ValueError) as error:
        report.update(status="refused_command", error=str(error))
        if args.json:
            print_json(report)
        else:
            print("validate-changes: refused early selection", file=sys.stderr)
        return 1
    if not args.json:
        for reason in reasons:
            print(f"{shlex.join(reason['argv'])}: {reason['reason']}")
        print(f"uncovered paths requiring full validation: {json.dumps(uncovered)}")
        print("Declared full validation remains required; diagnostic results grant no acceptance.")
        print("Remaining full validation: " + json.dumps(report["remaining_validation"], sort_keys=True))
    exit_code = 0
    results = []
    if not args.print_only:
        for command in commands:
            command_started = time.monotonic()
            env = os.environ.copy()
            env["PYTHONPYCACHEPREFIX"] = tempfile.gettempdir() + "/project-agent-workflow-pycache"
            try:
                result = subprocess.run(
                    command, cwd=ROOT, env=env, text=True,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                )
                result_code, stdout, stderr = result.returncode, result.stdout, result.stderr
            except OSError:
                result_code, stdout, stderr = 127, "", "Selected existing check could not start."
            results.append({
                "argv": command, "raw": shlex.join(command), "returncode": result_code,
                "stdout_tail": output_tail(stdout), "stderr_tail": output_tail(stderr),
                "elapsed_seconds": time.monotonic() - command_started,
            })
            if not args.json:
                print(stdout, end="")
                print(stderr, end="", file=sys.stderr)
            if result_code:
                exit_code = result_code
                break
        report["results"] = results
        report["status"] = "early_diagnostic_failed" if exit_code else "early_diagnostics_only"
        if not exit_code and report["remaining_validation"]["unresolved"]:
            report["status"] = "full_validation_unresolved"
            exit_code = 2
    report["elapsed_seconds"] = time.monotonic() - started
    if args.json:
        print_json(report)
    return exit_code


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="inspect staged, unstaged, and untracked files")
    parser.add_argument("--staged", action="store_true", help="inspect staged files only")
    parser.add_argument("--print-only", action="store_true", help="print selected commands without running them")
    parser.add_argument("--json", action="store_true", help="print machine-readable validation selection and results")
    parser.add_argument("--early", action="store_true", help="select existing early diagnostics; never replace formal validation")
    args = parser.parse_args(argv)

    if args.all and args.staged:
        parser.error("--all and --staged are mutually exclusive")

    mode = "staged" if args.staged else "all" if args.all else "auto"
    fault = active_plan_index_fault()
    if fault is not None:
        if args.json:
            print_json({"changed_files": [], "commands": [], "error": fault, "status": "invalid_active_plan_index"})
        else:
            print(f"validate-changes: {fault}", file=sys.stderr)
        return 1

    try:
        paths, diff_mode = changed_files(mode)
    except GitQueryError as error:
        if args.json:
            print_json({"changed_files": [], "commands": [], "error": str(error), "status": "git_query_failed"})
        else:
            print(f"validate-changes: {error}", file=sys.stderr)
        return 1
    if args.early:
        return run_early(paths, diff_mode, args)
    if not paths:
        if args.json:
            print_json({"changed_files": [], "commands": [], "diff_mode": diff_mode, "status": "no_changes"})
            return 0
        print("no changed files detected")
        return 0

    commands = select_commands(paths, diff_mode)
    try:
        validate_selected_commands(commands)
    except plan_validation_commands.ValidationCommandError as error:
        if args.json:
            print_json(
                {
                    "changed_files": paths,
                    "commands": command_records(commands),
                    "diff_mode": diff_mode,
                    "error": str(error),
                    "status": "refused_command",
                }
            )
        else:
            print(f"validate-changes: refused selected command: {error}", file=sys.stderr)
        return 1
    if args.json and args.print_only:
        print_json(
            {
                "changed_files": paths,
                "commands": command_records(commands),
                "diff_mode": diff_mode,
                "status": "selected",
            }
        )
        return 0
    if args.json:
        results = []
        status = "passed"
        exit_code = 0
        for command in commands:
            result = subprocess.run(
                command,
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            if result.returncode != 0 and status == "passed":
                status = "failed"
                exit_code = result.returncode
            results.append(
                {
                    "argv": command,
                    "raw": shlex.join(command),
                    "returncode": result.returncode,
                    "stdout_tail": output_tail(result.stdout),
                    "stderr_tail": output_tail(result.stderr),
                }
            )
            if result.returncode != 0:
                break
        print_json(
            {
                "changed_files": paths,
                "commands": command_records(commands),
                "diff_mode": diff_mode,
                "results": results,
                "status": status,
            }
        )
        return exit_code
    for command in commands:
        print(shlex.join(command))
    if args.print_only:
        return 0
    for command in commands:
        env = None
        if command[:3] == ["python3", "-m", "py_compile"]:
            env = os.environ.copy()
            env["PYTHONPYCACHEPREFIX"] = tempfile.gettempdir() + "/project-agent-workflow-pycache"
        result = subprocess.run(command, cwd=ROOT, env=env, check=False)
        if result.returncode != 0:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
