"""Change-selection tests."""

import ast
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace

from .support import PLAN_COMMAND_MODULES, ROOT, VALIDATE_CHANGE_MODULES, load_module


SELECTOR = ROOT / "tests/select-copier-fixture-validator-tests.py"
AGGREGATE_ENTRYPOINT = ROOT / "tests/test-copier-fixture-validator.py"
DOMAIN_MODULE_NAMES = ("contract", "inventory", "execution", "grammar", "placement")
AGGREGATE_ARGV = ["python3", "tests/test-copier-fixture-validator.py"]


def load_selector(name: str) -> object:
    return load_module(SELECTOR, name)


def domain_test_ids(module_name: str) -> set[str]:
    """Collect the unittest ids a Copier fixture validator module contributes."""
    path = (
        AGGREGATE_ENTRYPOINT
        if module_name == "aggregate"
        else ROOT / f"tests/copier_fixture_validator/{module_name}.py"
    )
    tests_dir = str(ROOT / "tests")
    if tests_dir not in sys.path:
        sys.path.insert(0, tests_dir)
    module = load_module(path, f"copier_fixture_validator_inventory_{module_name}")
    ids: set[str] = set()

    def walk(suite: unittest.TestSuite) -> None:
        for item in suite:
            if isinstance(item, unittest.TestSuite):
                walk(item)
            else:
                ids.add(item.id().rsplit(".", 2)[-2] + "." + item.id().rsplit(".", 1)[-1])

    walk(unittest.defaultTestLoader.loadTestsFromModule(module))
    return ids


class ValidateChangesTest(unittest.TestCase):
    def test_early_unknown_changes_retain_declared_full_validation(self) -> None:
        for source in VALIDATE_CHANGE_MODULES:
            for invalid in (False, True):
                with self.subTest(source=source, invalid=invalid), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    (root / "docs/plan/active").mkdir(parents=True)
                    plan = "docs/plan/active/900-example.md"
                    (root / "docs/plan/plan.md").write_text(
                        "# Active Plan\n\nid\tpath\tstatus\n900\t" + plan + "\tin_progress\n"
                    )
                    declared = "npm run publish" if invalid else "git diff --check"
                    (root / plan).write_text("# Example\n\nvalidation:\n  - " + declared + "\n")
                    (root / "README.md").write_text("original\n")
                    subprocess.run(["git", "init", "-q", str(root)], check=True)
                    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
                    subprocess.run([
                        "git", "-C", str(root), "-c", "user.name=Fixture",
                        "-c", "user.email=fixture@example.invalid", "commit", "-qm", "baseline",
                    ], check=True)
                    (root / "README.md").write_text("changed\n")
                    result = subprocess.run(
                        [sys.executable, str(source), "--early", "--all", "--json"],
                        cwd=root, capture_output=True, text=True, check=False,
                    )
                    report = json.loads(result.stdout)
                    self.assertEqual(["README.md"], report["uncovered_paths"])
                    self.assertEqual([plan], report["remaining_validation"]["sources"])
                    self.assertNotEqual("passed", report["status"])
                    if invalid:
                        self.assertEqual(2, result.returncode)
                        self.assertEqual([plan], report["remaining_validation"]["unresolved"])
                    else:
                        self.assertEqual(0, result.returncode, result.stderr)
                        self.assertEqual(
                            [["git", "diff", "--check"]],
                            [item["argv"] for item in report["remaining_validation"]["commands"]],
                        )
                    self.assertTrue(all(item["returncode"] == 0 for item in report["results"]))

    def test_early_selection_retains_unavailable_correspondence(self) -> None:
        for index, source in enumerate(VALIDATE_CHANGE_MODULES):
            dependency = load_module(PLAN_COMMAND_MODULES[index], "plan_validation_commands")
            sys.modules["plan_validation_commands"] = dependency
            module = load_module(source, f"early_unavailable_{index}")
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                module.ROOT = Path(tmp)
                prefix = ".project-agent-workflow/" if index else ""
                script = prefix + "scripts/structure-map.py" if index else "scripts/check-root-agent-policy.py"
                target = module.ROOT / script
                target.parent.mkdir(parents=True)
                target.symlink_to(ROOT / ("template/" + script if index else script))
                changed = prefix + "docs/agent/SPEC_DECISION_AUDIT.md"
                selected, _, uncovered = module.early_commands([changed], "all")
                self.assertIn(changed, uncovered)
                self.assertFalse(any(script in argv for argv in selected))

    def test_early_partial_family_availability_never_clears_unproven_coverage(self) -> None:
        dependency = load_module(PLAN_COMMAND_MODULES[0], "plan_validation_commands")
        sys.modules["plan_validation_commands"] = dependency
        module = load_module(VALIDATE_CHANGE_MODULES[0], "early_partial_families")
        changed = "template/.project-agent-workflow/scripts/validate-changes.py"
        required = (
            "scripts/check-copier-template.py", "tests/copier-update.sh",
            "tests/test-validation-tools.py",
        )
        for missing in (*required, None):
            with self.subTest(missing=missing), tempfile.TemporaryDirectory() as tmp:
                module.ROOT = Path(tmp)
                for path in (*required, changed):
                    if path == missing:
                        continue
                    target = module.ROOT / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text("# Availability input only; never executed.\n")
                selected, _, uncovered = module.early_commands([changed], "all")
                self.assertEqual([changed] if missing else [], uncovered)
                if missing:
                    self.assertFalse(any(missing in argv for argv in selected))

    def test_early_known_copier_inputs_preserve_uncovered_scope(self) -> None:
        inputs = [
            "tests/copier-update.sh",
            "tests/validation_tools/plan_authoring.py",
            "tests/validation_tools/worktrees.py",
        ]
        consumer = ["tests/copier-update.sh", "--require-copier"]
        distributed = "template/.project-agent-workflow/scripts/validate-changes.py"
        for index, source in enumerate(VALIDATE_CHANGE_MODULES):
            dependency = load_module(PLAN_COMMAND_MODULES[index], "plan_validation_commands")
            sys.modules["plan_validation_commands"] = dependency
            module = load_module(source, f"early_copier_inputs_{index}")
            module.ROOT = ROOT
            for changed in ([path] for path in inputs):
                with self.subTest(source=source, changed=changed):
                    selected, reasons, uncovered = module.early_commands(changed, "all")
                    self.assertEqual(0 if index else 1, selected.count(consumer))
                    self.assertTrue(set(changed).issubset(uncovered))
                    if not index:
                        explained = {
                            path for item in reasons if item["argv"] == consumer
                            for path in item["paths"]
                        }
                        self.assertEqual(set(changed), explained)
                    module.validate_selected_commands(selected)
            with self.subTest(source=source, distribution=True):
                selected, reasons, uncovered = module.early_commands([*inputs, distributed], "all")
                self.assertEqual(0 if index else 1, selected.count(consumer))
                self.assertTrue(set(inputs).issubset(uncovered))
                if not index:
                    explained = {
                        path for item in reasons if item["argv"] == consumer
                        for path in item["paths"]
                    }
                    self.assertEqual({*inputs, distributed}, explained)
                module.validate_selected_commands(selected)

    def test_early_copier_inputs_do_not_grant_unsafe_or_unknown_execution(self) -> None:
        dependency = load_module(PLAN_COMMAND_MODULES[0], "plan_validation_commands")
        sys.modules["plan_validation_commands"] = dependency
        module = load_module(VALIDATE_CHANGE_MODULES[0], "early_copier_input_boundaries")
        fixture = "tests/validation_tools/plan_authoring.py"
        consumer = ["tests/copier-update.sh", "--require-copier"]
        for unavailable in ("input-missing", "input-symlink", "parent-symlink", "check-missing", "check-symlink", "unregistered"):
            with self.subTest(unavailable=unavailable), tempfile.TemporaryDirectory() as tmp:
                module.ROOT = Path(tmp)
                script = module.ROOT / consumer[0]
                script.parent.mkdir(parents=True)
                if unavailable == "check-symlink":
                    script.symlink_to(ROOT / consumer[0])
                elif unavailable != "check-missing":
                    shutil.copy2(ROOT / consumer[0], script)
                changed = (
                    "tests/validation_tools/unregistered_copier_fixture.py"
                    if unavailable == "unregistered" else fixture
                )
                target = module.ROOT / changed
                if unavailable == "parent-symlink":
                    target.parent.symlink_to(ROOT / "tests/validation_tools")
                else:
                    target.parent.mkdir(parents=True)
                    if unavailable == "input-symlink":
                        target.symlink_to(ROOT / fixture)
                    elif unavailable != "input-missing":
                        shutil.copy2(ROOT / fixture, target)
                selected, _, uncovered = module.early_commands([changed], "all")
                self.assertNotIn(consumer, selected)
                self.assertIn(changed, uncovered)
                module.validate_selected_commands(selected)

    def test_early_unregistered_prefixed_paths_stay_uncovered(self) -> None:
        dependency = load_module(PLAN_COMMAND_MODULES[0], "plan_validation_commands")
        sys.modules["plan_validation_commands"] = dependency
        module = load_module(VALIDATE_CHANGE_MODULES[0], "early_unregistered_paths")
        module.ROOT = ROOT
        paths = [
            "references/unregistered-issue34-guide.md",
            "docs/agent/UNREGISTERED_ISSUE34.md",
            ".codex/skills/unregistered-issue34/references/example.md",
            "template/.project-agent-workflow/docs/agent/UNREGISTERED_ISSUE34.md",
            "template/unregistered-issue34-guide.md",
        ]
        selected, _, uncovered = module.early_commands(paths, "all")
        self.assertEqual(sorted(paths), uncovered)
        self.assertFalse(any("scripts/check-root-agent-policy.py" in argv for argv in selected))

    def test_early_default_script_symlinks_are_not_executed_in_either_layout(self) -> None:
        for index, source in enumerate(VALIDATE_CHANGE_MODULES):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                prefix = ".project-agent-workflow/" if index else ""
                scripts = root / prefix / "scripts"
                scripts.mkdir(parents=True)
                (scripts / "actual-lint.py").write_text("raise SystemExit(19)\n")
                (scripts / "example.py").write_text("value = 1\n")
                (scripts / "lint-python.py").symlink_to("actual-lint.py")
                subprocess.run(["git", "init", "-q", str(root)], check=True)
                result = subprocess.run(
                    [sys.executable, str(source), "--early", "--all", "--json"],
                    cwd=root, capture_output=True, text=True, check=False,
                )
                report = json.loads(result.stdout)
                self.assertEqual(2, result.returncode, result.stdout + result.stderr)
                self.assertEqual("full_validation_unresolved", report["status"])
                rejected = [
                    item["argv"] for item in report["selection_reasons"] if not item["selected"]
                ]
                self.assertIn(["python3", "-I", prefix + "scripts/lint-python.py"], rejected)
                self.assertTrue(any(argv[:3] == ["python3", "-m", "py_compile"] for argv in rejected))
                self.assertFalse(any(
                    prefix + "scripts/lint-python.py" in item["argv"] for item in report["results"]
                ))
                self.assertIn(prefix + "scripts/example.py", report["uncovered_paths"])

    def test_early_root_selection_connects_registered_check_families(self) -> None:
        dependency = load_module(PLAN_COMMAND_MODULES[0], "plan_validation_commands")
        sys.modules["plan_validation_commands"] = dependency
        module = load_module(VALIDATE_CHANGE_MODULES[0], "early_root_families")
        module.ROOT = ROOT
        reference = ".codex/skills/decision-audit/references/implementation-preflight.md"
        distributed = "template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md"
        caller = "scripts/validate-changes.py"
        commands, reasons, uncovered = module.early_commands([reference, distributed, caller], "all")
        self.assertEqual(
            ["python3", "scripts/check-root-agent-policy.py", "--include-holdout"], commands[0]
        )
        for argv, path in (
            (commands[0], reference),
            (["python3", "scripts/check-copier-template.py"], distributed),
            (["tests/copier-update.sh", "--require-copier"], distributed),
            (["python3", "tests/test-validation-tools.py"], caller),
        ):
            self.assertTrue(any(item["argv"] == argv and path in item["paths"] for item in reasons))
        self.assertEqual([], uncovered)
        module.validate_selected_commands(commands)

    def test_registration_selection_does_not_execute_declared_owners(self) -> None:
        dependency = load_module(PLAN_COMMAND_MODULES[0], "plan_validation_commands")
        sys.modules["plan_validation_commands"] = dependency
        module = load_module(VALIDATE_CHANGE_MODULES[0], "inert_registration_selection")
        reference = ".codex/skills/decision-audit/references/implementation-preflight.md"
        stale_reference = "references/stale-entrypoint-registration.md"
        foreign_required = "docs/agent/foreign-shared-registration.md"
        command = ["python3", "scripts/check-root-agent-policy.py", "--include-holdout"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            marker = root / "registration-source-executed"
            canary = (
                "from pathlib import Path\n"
                f"Path({str(marker)!r}).write_text('executed', encoding='utf-8')\n"
            )
            entrypoint = root / "scripts/check-root-agent-policy.py"
            entrypoint.parent.mkdir(parents=True)
            entrypoint.write_text(
                "REQUIRED_ROOT_FILES = ['docs/agent/existing-policy.md']\n"
                f"DECISION_REUSE_REFERENCE = {stale_reference!r}\n"
                "DECISION_REUSE_GENERATED_REFERENCE = 'references/stale-generated.md'\n"
                + canary,
                encoding="utf-8",
            )
            shared = root / "scripts/project_workflow/decision_reuse_contract.py"
            shared.parent.mkdir()
            declarations = (
                f"DECISION_REUSE_REFERENCE = {reference!r}\n"
                "DECISION_REUSE_GENERATED_REFERENCE = "
                "'.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md'\n"
                f"REQUIRED_ROOT_FILES = [{foreign_required!r}]\n"
            )
            shared.write_text(declarations + canary, encoding="utf-8")
            module.ROOT = root
            commands, _, uncovered = module.early_commands(
                [reference, stale_reference, foreign_required], "all"
            )
            self.assertIn(command, commands)
            self.assertNotIn(reference, uncovered)
            self.assertIn(stale_reference, uncovered)
            self.assertIn(foreign_required, uncovered)
            self.assertFalse(marker.exists(), "selection executed a declaration owner")
            for name, source in (
                ("duplicate", declarations + f"DECISION_REUSE_REFERENCE = {reference!r}\n" + canary),
                ("syntax", "import (\n"),
                ("missing", None),
            ):
                with self.subTest(source=name):
                    if source is None:
                        shared.unlink()
                    else:
                        shared.write_text(source, encoding="utf-8")
                    commands, _, uncovered = module.early_commands([reference], "all")
                    self.assertNotIn(command, commands)
                    self.assertIn(reference, uncovered)
                    self.assertFalse(marker.exists(), "refused selection executed its input")

    def test_early_actual_reference_violation_stops_before_broad_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(
                ["git", "clone", "-q", "--no-hardlinks", "--", str(ROOT), str(root)], check=True,
            )
            tracked = subprocess.run(
                ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True,
            ).stdout.split(b"\0")
            for raw in tracked:
                if not raw:
                    continue
                path = os.fsdecode(raw)
                source = ROOT / path
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                if source.is_symlink():
                    target.unlink(missing_ok=True)
                    target.symlink_to(os.readlink(source))
                elif source.is_file():
                    if target.is_symlink():
                        target.unlink()
                    shutil.copy2(source, target)
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            # A clean source may have no overlay delta; still establish its baseline.
            subprocess.run([
                "git", "-C", str(root), "-c", "user.name=Fixture",
                "-c", "user.email=fixture@example.invalid", "commit", "--allow-empty", "-qm", "baseline",
            ], check=True)
            reference = root / ".codex/skills/decision-audit/references/implementation-preflight.md"
            original = reference.read_text()
            counterpart = root / "template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md"
            counterpart_original = counterpart.read_text()
            reference.write_text(original + "\nA bounded diagnostic observation grants no authority.\n")
            counterpart.write_text(counterpart_original + "\nA bounded diagnostic observation grants no authority.\n")
            subprocess.run(["git", "-C", str(root), "add", "--", str(reference.relative_to(root))], check=True)
            command = [sys.executable, "scripts/validate-changes.py", "--early", "--staged", "--json"]
            positive = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
            self.assertEqual(0, positive.returncode, positive.stdout + positive.stderr)
            reference.write_text(original + "\n```text\nnot plain prose\n```\n")
            counterpart.write_text(counterpart_original + "\n```text\nnot plain prose\n```\n")
            subprocess.run(["git", "-C", str(root), "add", "--", str(reference.relative_to(root))], check=True)
            negative = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
            report = json.loads(negative.stdout)
            self.assertNotEqual(0, negative.returncode)
            self.assertEqual("early_diagnostic_failed", report["status"])
            self.assertEqual(
                [["python3", "scripts/check-root-agent-policy.py", "--include-holdout"]],
                [item["argv"] for item in report["results"]],
            )
            self.assertNotEqual(0, report["results"][0]["returncode"])
            self.assertEqual(
                [["scripts/lint-project-workflow.sh"], ["tests/smoke.sh"]],
                [item["argv"] for item in report["remaining_validation"]["commands"]],
            )

    def test_python_lint_selection_stays_inside_each_layout(self) -> None:
        for index, source in enumerate(VALIDATE_CHANGE_MODULES):
            dependency = load_module(PLAN_COMMAND_MODULES[index], "plan_validation_commands")
            sys.modules["plan_validation_commands"] = dependency
            module = load_module(source, f"lint_selection_{index}")
            module.existing = lambda path: True
            prefix = ".project-agent-workflow/" if index else ""
            command = ["python3", "-I", f"{prefix}scripts/lint-python.py"]
            for path in (
                f"{prefix}scripts/example.py",
                f"{prefix}tools/python-quality/requirements.txt",
                f"{prefix}tools/python-quality/ruff.toml",
            ):
                with self.subTest(source=source, path=path):
                    selected = module.select_commands([path], "all")
                    self.assertIn(command, selected)
                    module.validate_selected_commands(selected)
            self.assertNotIn(command, module.select_commands(["src/product.py"], "all"))

    def test_all_mode_checks_staged_and_unstaged_whitespace(self) -> None:
        for index, (plan_path, validate_path) in enumerate(
            zip(PLAN_COMMAND_MODULES, VALIDATE_CHANGE_MODULES, strict=True)
        ):
            with self.subTest(module=validate_path):
                dependency = load_module(plan_path, "plan_validation_commands")
                sys.modules["plan_validation_commands"] = dependency
                module = load_module(validate_path, f"validate_changes_{index}")
                self.assertEqual(
                    module.select_commands(["README.md"], "all")[:2],
                    [
                        ["git", "diff", "--cached", "--check"],
                        ["git", "diff", "--check"],
                    ],
                )
                self.assertEqual(
                    module.select_commands(["README.md"], "staged")[:1],
                    [["git", "diff", "--cached", "--check"]],
                )

    GENERATED_PROJECT_SOURCE_CHANGES = (
        ("src/build/lookup.py",),
        ("app/api/routes.py",),
        ("lib/pkg/helper.py",),
        ("packages/core/src/index.py",),
        ("scripts/tool.py", "tests/test_thing.py"),
        ("src/build/lookup.py", "app/api/routes.py"),
        (".project-agent-workflow/scripts/planlib.py",),
        ("domain/model.py",),
        (".project-agent-workflow/skills/release/scripts/check.py",),
    )

    def test_every_compile_the_template_selector_emits_for_a_source_change_is_admitted(
        self,
    ) -> None:
        """The shipped selector may not emit a py_compile the shipped allowlist refuses.

        This covers the compile emission only, which is the invariant this guard
        is scoped to. The selector's `sh -n` emission is measured against the
        same allowlist in the selector-agreement module, which asserts the
        agreement directly.

        The root selector keeps its own narrower allowlist, so this guard binds
        the shipped pair a generated project actually runs.
        """

        dependency = load_module(PLAN_COMMAND_MODULES[1], "plan_validation_commands")
        sys.modules["plan_validation_commands"] = dependency
        module = load_module(VALIDATE_CHANGE_MODULES[1], "template_validate_changes_compile")
        module.existing = lambda path: True
        for paths in self.GENERATED_PROJECT_SOURCE_CHANGES:
            for mode in ("staged", "all"):
                with self.subTest(changed=paths, mode=mode):
                    commands = module.select_commands(list(paths), mode)
                    compiles = [
                        command
                        for command in commands
                        if command[:3] == ["python3", "-m", "py_compile"]
                    ]
                    self.assertEqual(
                        [["python3", "-m", "py_compile", *paths]],
                        compiles,
                        "the selector no longer emits one compile command per change",
                    )
                    # The command validates its own selection before running it,
                    # so this is the exact gate a generated project hits.
                    module.validate_selected_commands(commands)

    def test_a_refused_selection_ends_with_a_stated_reason_in_both_modes(self) -> None:
        """A command the allowlist refuses may not leave as a traceback.

        Widening the shell admission removes the common way to reach this
        refusal, so the remaining paths to it are driven directly. Both shipped
        copies are checked, and both output modes, because the plain mode and
        the JSON mode return through different branches of the same function.
        """

        refused = ["sh", "-n", "../escape.sh"]
        for index, source in enumerate(VALIDATE_CHANGE_MODULES):
            dependency = load_module(PLAN_COMMAND_MODULES[index], "plan_validation_commands")
            sys.modules["plan_validation_commands"] = dependency

            def forbidden_run(*args: object, **kwargs: object) -> None:
                raise AssertionError("no command may run after the selection is refused")

            for json_mode in (False, True):
                with self.subTest(source=source.name, json=json_mode):
                    module = load_module(source, f"refused_selection_{index}_{json_mode}")
                    module.active_plan_index_fault = lambda: None
                    module.changed_files = lambda mode: (["../escape.sh"], "all")
                    module.select_commands = lambda paths, diff_mode: [list(refused)]
                    module.subprocess = SimpleNamespace(run=forbidden_run)
                    out = io.StringIO()
                    err = io.StringIO()
                    with redirect_stdout(out), redirect_stderr(err):
                        status = module.main(["--all", "--json"] if json_mode else ["--all"])
                    self.assertEqual(status, 1, "a refused selection reported success")
                    if json_mode:
                        payload = json.loads(out.getvalue())
                        self.assertEqual(payload["status"], "refused_command")
                        self.assertTrue(payload["error"], "the refusal carries no reason")
                        self.assertEqual(
                            [record["argv"] for record in payload["commands"]], [refused]
                        )
                    else:
                        self.assertIn("refused selected command", err.getvalue())
                        self.assertEqual(out.getvalue(), "")

    def test_the_template_selector_restricts_its_compile_emission_to_the_suffix(self) -> None:
        """The corpus above is representative only while no root narrows emission.

        Derive that condition from the selector's own source: if a future
        selector filters compile paths by repository root, this guard fails and
        the admission corpus must be rebuilt rather than silently narrowed.
        """

        source = VALIDATE_CHANGE_MODULES[1].read_text(encoding="utf-8")
        tree = ast.parse(source)
        definitions = [
            node
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == "select_commands"
        ]
        self.assertEqual(
            1,
            len(definitions),
            "the module defines the selector more than once",
        )
        selector = definitions[0]
        # A decorator or a rebinding filters the result without touching any
        # statement this guard reads, so the definition itself is pinned too.
        self.assertEqual([], selector.decorator_list, "the selector is decorated")
        helpers = [
            node
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == "add_command"
        ]
        self.assertEqual(1, len(helpers), "the module defines add_command more than once")
        self.assertEqual([], helpers[0].decorator_list, "add_command is decorated")
        rebound = [
            ast.unparse(node)
            for node in ast.walk(tree)
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name)
                and target.id in {"add_command", "select_commands"}
                for target in node.targets
            )
        ]
        self.assertEqual([], rebound, "the selector or its emitter is rebound")
        emitted: list[str] = []
        for node in ast.walk(selector):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                continue
            if node.func.id != "add_command" or len(node.args) != 2:
                continue
            argument = node.args[1]
            if not isinstance(argument, ast.List):
                continue
            literals = [
                item.value
                for item in argument.elts
                if isinstance(item, ast.Constant) and isinstance(item.value, str)
            ]
            if literals[:3] != ["python3", "-m", "py_compile"]:
                continue
            starred = [item for item in argument.elts if isinstance(item, ast.Starred)]
            self.assertEqual(1, len(starred), ast.dump(node))
            self.assertIsInstance(starred[0].value, ast.Name)
            emitted.append(starred[0].value.id)
        self.assertEqual(1, len(emitted), "the selector no longer emits exactly one compile")

        # Checking individual write forms loses to the next one nobody listed,
        # so pin the statement sequence instead: the comprehension binds the
        # name, and the very next statement is the guarded emission. Anything
        # between them, and any other mention of the name anywhere else in the
        # function, fails here and forces a deliberate rewrite of this guard.
        statements = [
            index
            for index, statement in enumerate(selector.body)
            if isinstance(statement, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == emitted[0]
                for target in statement.targets
            )
        ]
        self.assertEqual(
            1,
            len(statements),
            "the compile path list is not bound by exactly one top-level statement",
        )
        index = statements[0]
        assignment = selector.body[index]
        self.assertEqual(
            [emitted[0]],
            [
                target.id
                for target in assignment.targets
                if isinstance(target, ast.Name)
            ],
            "the compile path list is bound together with another name",
        )
        self.assertLess(
            index + 1,
            len(selector.body),
            "the compile path list is no longer followed by its emission",
        )
        emission = selector.body[index + 1]
        self.assertIsInstance(emission, ast.If)
        self.assertIsInstance(emission.test, ast.Name)
        self.assertEqual(emitted[0], emission.test.id)
        self.assertEqual([], emission.orelse)
        # Exempting the guarded block would let the narrowing move inside it,
        # so the emission is pinned to exactly one direct call.
        self.assertEqual(
            1,
            len(emission.body),
            "the guarded block carries more than the emission",
        )
        statement = emission.body[0]
        self.assertIsInstance(statement, ast.Expr)
        self.assertEqual(
            f"add_command(commands, ['python3', '-m', 'py_compile', *{emitted[0]}])",
            ast.unparse(statement.value),
        )
        elsewhere = [
            position
            for position, statement in enumerate(selector.body)
            if position not in {index, index + 1}
            and any(
                isinstance(node, ast.Name) and node.id == emitted[0]
                for node in ast.walk(statement)
            )
        ]
        self.assertEqual(
            [],
            elsewhere,
            "the compile path list is touched outside its binding and emission",
        )
        self.assertIsInstance(assignment.value, ast.ListComp)
        self.assertEqual(
            1,
            len(assignment.value.generators),
            "the compile comprehension gained a generator this guard does not read",
        )
        generator = assignment.value.generators[0]
        # Mapping the element to another path narrows emission without changing
        # any condition, so the element must be the generator target itself.
        self.assertIsInstance(generator.target, ast.Name)
        self.assertIsInstance(assignment.value.elt, ast.Name)
        self.assertEqual(generator.target.id, assignment.value.elt.id)
        # Narrowing through the iterable leaves the conditions untouched, so the
        # source of the paths is part of what this guard must pin.
        self.assertIsInstance(generator.iter, ast.Name)
        self.assertEqual("paths", generator.iter.id)
        conditions: set[str] = set()
        pending = list(generator.ifs)
        while pending:
            condition = pending.pop()
            if isinstance(condition, ast.BoolOp) and isinstance(condition.op, ast.And):
                pending.extend(condition.values)
                continue
            conditions.add(ast.unparse(condition))
        self.assertEqual({"path.endswith('.py')", "existing(path)"}, conditions)

    def test_changed_files_exclude_migration_backup(self) -> None:
        for index, (plan_path, validate_path) in enumerate(
            zip(PLAN_COMMAND_MODULES, VALIDATE_CHANGE_MODULES, strict=True)
        ):
            with self.subTest(module=validate_path):
                dependency = load_module(plan_path, "plan_validation_commands")
                sys.modules["plan_validation_commands"] = dependency
                module = load_module(validate_path, f"validate_changes_migration_backup_{index}")

                def fake_git(args: list[str]) -> list[str]:
                    values = {
                        ("diff", "--cached", "--name-only"): [],
                        ("diff", "--name-only"): ["src/current.py"],
                        ("ls-files", "--others", "--exclude-standard"): [
                            ".project-agent-workflow-migration/v1-pre-namespace/scripts/old.sh",
                            "docs/current.md",
                        ],
                    }
                    return values.get(tuple(args), [])

                module.git = fake_git
                paths, mode = module.changed_files("all")
                self.assertEqual(paths, ["docs/current.md", "src/current.py"])
                self.assertEqual(mode, "all")

    def test_git_query_failure_is_reported_in_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            scripts = repo / "scripts"
            scripts.mkdir()
            for source in (ROOT / "scripts").glob("*.py"):
                shutil.copy2(source, scripts)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)

            for validate_path in (
                scripts / "validate-changes.py",
                ROOT / "template/.project-agent-workflow/scripts/validate-changes.py",
            ):
                result = subprocess.run(
                    [sys.executable, "-B", str(validate_path), "--all", "--json"],
                    cwd=repo,
                    env={**os.environ, "GIT_DIR": str(repo / "missing-git-dir")},
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                with self.subTest(validator=validate_path):
                    self.assertEqual(result.returncode, 1)
                    payload = json.loads(result.stdout)
                    self.assertEqual(payload["status"], "git_query_failed")
                    self.assertIn("git diff --cached --name-only", payload["error"])

    def test_managed_plan_validation_follows_the_index_being_kept(self) -> None:
        """Keeping docs/plan/plan.md selects the plan commands; its contents do not."""

        for index, (plan_path, validate_path) in enumerate(
            zip(PLAN_COMMAND_MODULES, VALIDATE_CHANGE_MODULES, strict=True)
        ):
            with self.subTest(module=validate_path), tempfile.TemporaryDirectory() as tmp:
                dependency = load_module(plan_path, "plan_validation_commands")
                sys.modules["plan_validation_commands"] = dependency
                module = load_module(validate_path, f"validate_changes_plan_format_{index}")
                repo = Path(tmp)
                plan_index = repo / "docs/plan/plan.md"
                plan_index.parent.mkdir(parents=True)
                module.ROOT = repo
                module.existing = lambda _path: True

                absent_commands = module.select_commands(["docs/plan/active/.gitkeep"], "all")
                self.assertFalse(
                    any(any(part.endswith("lint-plan-docs.py") for part in command) for command in absent_commands)
                )
                self.assertFalse(
                    any(any(part.endswith("format-plan-docs.py") for part in command) for command in absent_commands)
                )

                for text in (
                    "# アクティブプラン\n\n既存プロジェクト形式\n",
                    "# Active Plan\n\nNo active development items.\n",
                ):
                    plan_index.write_text(text, encoding="utf-8")
                    managed_commands = module.select_commands(["docs/plan/active/.gitkeep"], "all")
                    self.assertTrue(
                        any(
                            any(part.endswith("lint-plan-docs.py") for part in command)
                            for command in managed_commands
                        )
                    )
                    self.assertTrue(
                        any(
                            any(part.endswith("format-plan-docs.py") for part in command)
                            for command in managed_commands
                        )
                    )

    def test_malformed_managed_plan_index_fails_instead_of_deselecting(self) -> None:
        malformed = {
            "escaped separators": "# Active Plan\n\nid\\tpath\\tstatus\n281\\tdocs/plan/active/281-a.md\\tin_progress\n",
            "header without rows": "# Active Plan\n\nid\tpath\tstatus\n",
            "rows without header": "# Active Plan\n\n281\tdocs/plan/active/281-a.md\tin_progress\n",
            "empty marker with a row": (
                "# Active Plan\n\nNo active development items.\n"
                "281\tdocs/plan/active/281-a.md\tin_progress\n"
            ),
            "carriage returns": "# Active Plan\r\n\r\nNo active development items.\r\n",
            "content before the title": (
                "<<<<<<< HEAD\n# Active Plan\n\nNo active development items.\n"
            ),
            "blank document": "",
            "newline only": "\n",
        }
        for index, (plan_path, validate_path) in enumerate(
            zip(PLAN_COMMAND_MODULES, VALIDATE_CHANGE_MODULES, strict=True)
        ):
            dependency = load_module(plan_path, "plan_validation_commands")
            sys.modules["plan_validation_commands"] = dependency
            module = load_module(validate_path, f"validate_changes_malformed_index_{index}")
            for case, text in malformed.items():
                with self.subTest(module=validate_path, rejected=case), tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    plan_index = repo / "docs/plan/plan.md"
                    (repo / "docs/plan/active").mkdir(parents=True)
                    plan_index.write_bytes(text.encode("utf-8"))
                    module.ROOT = repo
                    self.assertTrue(module.uses_managed_plan_format())
                    fault = module.active_plan_index_fault()
                    self.assertIsNotNone(fault)
                    self.assertIn("active plan index", str(fault))

            with self.subTest(module=validate_path, accepted="canonical"), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                plan_index = repo / "docs/plan/plan.md"
                plan_index.parent.mkdir(parents=True)
                module.ROOT = repo
                plan_index.write_text(
                    "# Active Plan\n\nNo active development items.\n", encoding="utf-8"
                )
                self.assertIsNone(module.active_plan_index_fault())
                plan_index.write_text(
                    "# Active Plan\n\nid\tpath\tstatus\n281\tdocs/plan/active/281-a.md\tin_progress\n",
                    encoding="utf-8",
                )
                self.assertIsNone(module.active_plan_index_fault())

            with self.subTest(module=validate_path, reported="unadopted index"), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                plan_index = repo / "docs/plan/plan.md"
                plan_index.parent.mkdir(parents=True)
                plan_index.write_text("# アクティブプラン\n\n既存プロジェクト形式\n", encoding="utf-8")
                module.ROOT = repo
                self.assertTrue(module.uses_managed_plan_format())
                fault = module.active_plan_index_fault()
                self.assertIsNotNone(fault)
                self.assertIn("has not adopted the index format", str(fault))
                self.assertIn("confirm the change with its owner", str(fault))

            with self.subTest(module=validate_path, reported="unadopted without a newline"), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                plan_index = repo / "docs/plan/plan.md"
                plan_index.parent.mkdir(parents=True)
                plan_index.write_text("# アクティブプラン\r\n\r\n既存形式", encoding="utf-8")
                module.ROOT = repo
                self.assertIn("has not adopted the index format", str(module.active_plan_index_fault()))

            with self.subTest(module=validate_path, skipped="no index"), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                (repo / "docs/plan/active").mkdir(parents=True)
                module.ROOT = repo
                self.assertFalse(module.uses_managed_plan_format())
                self.assertIsNone(module.active_plan_index_fault())

    def test_both_enforcing_commands_judge_one_index_alike(self) -> None:
        """The validator and the completion gate must not disagree about one file."""

        cases = (
            ("# アクティブプラン\n\n既存プロジェクト形式\n", False),
            ("# アクティブプラン\n\n改行のない既存形式", False),
            ("# Active Plan\n\nid\tpath\tstatus\n", False),
            ("# Active Plan\n\nNo active development items.\n", True),
            (
                "# Active Plan\n\nid\tpath\tstatus\n109\tdocs/plan/active/109-a.md\tin_progress\n",
                True,
            ),
        )
        dependency = load_module(PLAN_COMMAND_MODULES[1], "plan_validation_commands")
        sys.modules["plan_validation_commands"] = dependency
        module = load_module(VALIDATE_CHANGE_MODULES[1], "validate_changes_agreement")
        completion = ROOT / "template/.project-agent-workflow/scripts/check-agent-completion.sh"
        for text, accepted in cases:
            with self.subTest(text=text), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                (repo / "docs/plan/active").mkdir(parents=True)
                (repo / "docs/plan/plan.md").write_text(text, encoding="utf-8")
                (repo / "docs/plan/active/109-a.md").write_text(
                    "# A\n\nstatus: in_progress\n", encoding="utf-8"
                )
                shutil.copytree(
                    ROOT / "template/.project-agent-workflow/scripts",
                    repo / ".project-agent-workflow/scripts",
                )
                module.ROOT = repo
                validator_accepts = module.active_plan_index_fault() is None
                gate = subprocess.run(
                    ["sh", str(completion), "--plans-only"],
                    cwd=repo,
                    check=False,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                self.assertEqual(accepted, validator_accepts)
                if accepted:
                    self.assertEqual(0, gate.returncode, gate.stderr)
                    self.assertNotIn("active plan index", gate.stderr)
                else:
                    self.assertNotEqual(0, gate.returncode, gate.stdout)
                    self.assertIn("active plan index", gate.stderr)

    def test_the_plan_formatter_never_repairs_a_malformed_active_index(self) -> None:
        formatter = ROOT / "template/.project-agent-workflow/scripts/format-plan-docs.py"
        malformed = {
            "trailing blank line": "# Active Plan\n\nNo active development items.\n\n",
            "missing trailing newline": "# Active Plan\n\nNo active development items.",
            "four columns": (
                "# Active Plan\n\nid\tpath\tstatus\n"
                "281\tdocs/plan/active/281-a.md\tin_progress\t\n"
            ),
        }
        for case, index_text in malformed.items():
            with self.subTest(preserved=case), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                plan_index = repo / "docs/plan/plan.md"
                (repo / "docs/plan/active").mkdir(parents=True)
                plan_index.write_text(index_text, encoding="utf-8")
                other = repo / "docs/plan/active/281-a.md"
                other.write_text("# Plan   \n\nstatus: in_progress   \n", encoding="utf-8")
                result = subprocess.run(
                    [sys.executable, "-B", str(formatter)],
                    cwd=repo,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(plan_index.read_text(encoding="utf-8"), index_text)
                self.assertEqual(
                    other.read_text(encoding="utf-8"), "# Plan\n\nstatus: in_progress\n"
                )

    def test_template_selects_external_service_policy_check(self) -> None:
        dependency = load_module(PLAN_COMMAND_MODULES[1], "plan_validation_commands")
        sys.modules["plan_validation_commands"] = dependency
        module = load_module(VALIDATE_CHANGE_MODULES[1], "template_validate_changes_external_service")
        managed_script = ".project-agent-workflow/scripts/check-external-service-policy.py"
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            policy = repo / "docs/agent/external-services.yaml"
            policy.parent.mkdir(parents=True)
            module.ROOT = repo
            module.existing = lambda path: path == managed_script
            command = ["python3", managed_script, "check"]

            policy.write_text("credential_env: LEGACY_TOKEN\n", encoding="utf-8")
            self.assertNotIn(
                command,
                module.select_commands(["docs/agent/external-services.yaml"], "all"),
            )

            policy.write_text(
                "version: 1\nauthentication: environment\ncredential_reference: CURRENT_TOKEN\n",
                encoding="utf-8",
            )
            self.assertIn(command, module.select_commands(["docs/agent/external-services.yaml"], "all"))
            self.assertIn(
                command,
                module.select_commands(
                    [".project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md"], "all"
                ),
            )
            self.assertIn(command, module.select_commands([managed_script], "all"))

            policy.write_text(
                "version: 2\n"
                "access_profile: task_scoped_default_allow\n"
                "provider_requirement: runtime_configured\n",
                encoding="utf-8",
            )
            self.assertIn(command, module.select_commands(["docs/agent/external-services.yaml"], "all"))

    def test_all_mode_runs_both_whitespace_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            scripts = repo / "scripts"
            scripts.mkdir()
            shutil.copy2(ROOT / "scripts/validate-changes.py", scripts)
            shutil.copy2(ROOT / "scripts/plan_validation_commands.py", scripts)
            staged = repo / "staged.md"
            unstaged = repo / "unstaged.md"
            staged.write_text("clean\n", encoding="utf-8")
            unstaged.write_text("clean\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Validation Test",
                    "-c",
                    "user.email=validation@example.invalid",
                    "commit",
                    "-qm",
                    "initial",
                ],
                cwd=repo,
                check=True,
            )

            staged.write_text("staged trailing whitespace \n", encoding="utf-8")
            subprocess.run(["git", "add", "staged.md"], cwd=repo, check=True)
            unstaged.write_text("unstaged trailing whitespace \n", encoding="utf-8")
            first = self.run_validate_all(repo)
            self.assertEqual(first.returncode, 2)
            first_result = json.loads(first.stdout)
            self.assertEqual(first_result["results"][0]["argv"], ["git", "diff", "--cached", "--check"])
            self.assertEqual(first_result["results"][0]["returncode"], 2)

            staged.write_text("staged clean\n", encoding="utf-8")
            subprocess.run(["git", "add", "staged.md"], cwd=repo, check=True)
            second = self.run_validate_all(repo)
            self.assertEqual(second.returncode, 2)
            second_result = json.loads(second.stdout)
            self.assertEqual(
                [result["argv"] for result in second_result["results"]],
                [
                    ["git", "diff", "--cached", "--check"],
                    ["git", "diff", "--check"],
                ],
            )
            self.assertEqual(second_result["results"][0]["returncode"], 0)
            self.assertEqual(second_result["results"][1]["returncode"], 2)

    def test_no_change_fixture_remains_git_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            scripts = repo / "scripts"
            scripts.mkdir()
            shutil.copy2(ROOT / "scripts/validate-changes.py", scripts)
            shutil.copy2(ROOT / "scripts/plan_validation_commands.py", scripts)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Validation Test",
                    "-c",
                    "user.email=validation@example.invalid",
                    "commit",
                    "-qm",
                    "initial",
                ],
                cwd=repo,
                check=True,
            )

            result = subprocess.run(
                [sys.executable, "-B", "scripts/validate-changes.py", "--all", "--json"],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)["status"], "no_changes")
            status = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                check=True,
            )
            self.assertEqual(status.stdout, "")

    @staticmethod
    def run_validate_all(repo: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["python3", "scripts/validate-changes.py", "--all", "--json"],
            cwd=repo,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    # --- Copier fixture validator selector -------------------------------
    # The root-only selector maps Git-visible changes to fixed test commands.

    def selector(self, name: str):
        return load_selector(f"copier_fixture_validator_selector_{name}")

    def test_a_domain_module_change_selects_only_its_own_command(self) -> None:
        module = self.selector("domain")
        for name in DOMAIN_MODULE_NAMES:
            with self.subTest(domain=name):
                path = f"tests/copier_fixture_validator/{name}.py"
                self.assertEqual(
                    module.select_commands([path]),
                    [["python3", path]],
                )

    def test_several_domain_changes_select_each_command_once(self) -> None:
        module = self.selector("dedupe")
        paths = [
            "tests/copier_fixture_validator/grammar.py",
            "tests/copier_fixture_validator/grammar.py",
            "tests/copier_fixture_validator/contract.py",
            "README.md",
        ]
        self.assertEqual(
            module.select_commands(paths),
            [
                ["python3", "tests/copier_fixture_validator/grammar.py"],
                ["python3", "tests/copier_fixture_validator/contract.py"],
            ],
        )

    def test_shared_and_unclassified_relevant_paths_select_the_complete_suite(self) -> None:
        module = self.selector("shared")
        shared = [
            "tests/copier_fixture_validator/support.py",
            "tests/copier_fixture_validator/__init__.py",
            "tests/test-copier-fixture-validator.py",
            "tests/select-copier-fixture-validator-tests.py",
            "tests/validation_tools/changes.py",
            "tests/validation_tools/plan.py",
            "scripts/plan_validation_commands.py",
            "scripts/project_workflow/copier_fixture_validator.py",
            "scripts/project_workflow/shell_lexical.py",
            "scripts/project_workflow/shell_functions.py",
            "scripts/project_workflow/shell_execution.py",
            "tests/copier_fixture_validator/unclassified.py",
            "scripts/project_workflow/unclassified.py",
        ]
        for path in shared:
            with self.subTest(path=path):
                self.assertEqual(module.select_commands([path]), [AGGREGATE_ARGV])
        self.assertEqual(
            module.select_commands(
                ["tests/copier_fixture_validator/contract.py", "tests/copier_fixture_validator/support.py"]
            ),
            [AGGREGATE_ARGV],
        )

    def test_a_missing_domain_module_falls_back_to_the_complete_suite(self) -> None:
        module = self.selector("missing")
        module.ROOT = Path("/nonexistent-selector-root")
        self.assertEqual(
            module.select_commands(["tests/copier_fixture_validator/contract.py"]),
            [AGGREGATE_ARGV],
        )

    def test_unrelated_paths_select_no_command(self) -> None:
        module = self.selector("unrelated")
        self.assertEqual(module.select_commands(["README.md", "docs/plan/plan.md"]), [])

    def test_unsafe_changed_paths_never_reach_a_selected_command(self) -> None:
        module = self.selector("unsafe")
        unsafe = [
            "tests/copier_fixture_validator/contract.py; rm -rf .",
            "tests/copier_fixture_validator/$(id).py",
            "../tests/copier_fixture_validator/contract.py",
            "/etc/passwd",
        ]
        for path in unsafe:
            with self.subTest(path=path):
                commands = module.select_commands([path])
                self.assertIn(commands, ([], [AGGREGATE_ARGV]))
                module.validate_selected_commands(commands)
                for command in commands:
                    for word in command:
                        self.assertNotIn(path, word)

    def test_selected_commands_stay_allowlisted(self) -> None:
        module = self.selector("allowlisted")
        commands = [AGGREGATE_ARGV, *(list(value) for value in module.DOMAIN_COMMANDS.values())]
        module.validate_selected_commands(commands)

    def test_staged_paths_take_precedence_over_unstaged_paths(self) -> None:
        module = self.selector("staged")

        def fake_git(args: list[str]) -> list[str]:
            if args[:2] == ["diff", "--cached"]:
                return ["tests/copier_fixture_validator/contract.py"]
            if args[:1] == ["diff"]:
                return ["README.md"]
            return []

        module.git = fake_git
        self.assertEqual(
            module.changed_files("auto"),
            (["tests/copier_fixture_validator/contract.py"], "staged", ["README.md"]),
        )
        self.assertEqual(
            module.changed_files("all"),
            (["README.md", "tests/copier_fixture_validator/contract.py"], "all", []),
        )

    def test_a_relevant_unstaged_path_still_forces_the_complete_suite(self) -> None:
        module = self.selector("deferred")
        self.assertEqual(
            module.select_commands(
                ["tests/copier_fixture_validator/contract.py"],
                ["tests/copier_fixture_validator/support.py"],
            ),
            [AGGREGATE_ARGV],
        )
        self.assertEqual(
            module.select_commands(["tests/copier_fixture_validator/contract.py"], ["README.md"]),
            [["python3", "tests/copier_fixture_validator/contract.py"]],
        )

    def test_git_paths_are_read_unquoted_and_null_separated(self) -> None:
        module = self.selector("quoting")
        recorded: list[list[str]] = []

        def fake_run(argv, **kwargs):
            recorded.append(list(argv))
            return SimpleNamespace(
                returncode=0,
                stdout="tests/copier_fixture_validator/\u65e5\u672c\u8a9e.py\0README.md\0",
            )

        module.subprocess = SimpleNamespace(run=fake_run, PIPE=subprocess.PIPE, DEVNULL=subprocess.DEVNULL)
        self.assertEqual(
            module.git(["diff", "--name-only"]),
            ["tests/copier_fixture_validator/\u65e5\u672c\u8a9e.py", "README.md"],
        )
        self.assertEqual(
            recorded[0],
            ["git", "-c", "core.quotePath=false", "diff", "--name-only", "-z"],
        )
        self.assertEqual(
            module.select_commands(["tests/copier_fixture_validator/\u65e5\u672c\u8a9e.py"]),
            [AGGREGATE_ARGV],
        )

    def test_a_rejected_command_exits_nonzero_without_running_tests(self) -> None:
        module = self.selector("rejected_command")

        def forbidden_run(*args: object, **kwargs: object) -> None:
            raise AssertionError("no test command may run after command validation fails")

        module.git = lambda args: []
        module.select_commands = lambda paths, deferred=None: [["python3", "tests/unlisted.py"]]
        module.subprocess = SimpleNamespace(run=forbidden_run)
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            self.assertEqual(module.main(["--all", "--json"]), 1)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["status"], "command_rejected")
        self.assertEqual(payload["commands"], [])

    def test_a_failed_git_query_exits_nonzero_without_running_tests(self) -> None:
        module = self.selector("git_failure")

        def failing_git(args: list[str]) -> list[str]:
            raise module.GitQueryError("Git query failed (128): git diff --cached --name-only")

        def forbidden_run(*args: object, **kwargs: object) -> None:
            raise AssertionError("no test command may run after a Git query failure")

        module.git = failing_git
        module.subprocess = SimpleNamespace(run=forbidden_run)
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            self.assertEqual(module.main(["--all", "--json"]), 1)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["status"], "git_query_failed")
        self.assertEqual(payload["commands"], [])

    def test_json_selection_reports_the_changed_paths_and_commands(self) -> None:
        module = self.selector("json")
        module.git = lambda args: (
            ["tests/copier_fixture_validator/execution.py"] if args[:2] == ["diff", "--cached"] else []
        )
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            self.assertEqual(module.main(["--print-only", "--json"]), 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["status"], "selected")
        self.assertEqual(payload["diff_mode"], "staged")
        self.assertEqual(payload["changed_files"], ["tests/copier_fixture_validator/execution.py"])
        self.assertEqual(
            [record["argv"] for record in payload["commands"]],
            [["python3", "tests/copier_fixture_validator/execution.py"]],
        )

    def test_unrelated_changes_report_no_required_test(self) -> None:
        module = self.selector("no_match")
        module.git = lambda args: ["README.md"] if args[:2] == ["diff", "--cached"] else []
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            self.assertEqual(module.main(["--json"]), 0)
        self.assertEqual(json.loads(buffer.getvalue())["status"], "no_matching_tests")

    def test_the_aggregate_inventory_is_the_disjoint_union_of_the_domains(self) -> None:
        aggregate = domain_test_ids("aggregate")
        collected: set[str] = set()
        for name in DOMAIN_MODULE_NAMES:
            ids = domain_test_ids(name)
            with self.subTest(domain=name):
                self.assertTrue(ids)
                self.assertTrue(ids < aggregate, f"{name} must be a strict subset")
                self.assertFalse(ids & collected, f"{name} duplicates an inherited case")
            collected |= ids
        self.assertEqual(collected, aggregate)

    def test_each_domain_module_runs_directly(self) -> None:
        for name in DOMAIN_MODULE_NAMES:
            with self.subTest(domain=name):
                selected = sorted(domain_test_ids(name))[0]
                path = ROOT / f"tests/copier_fixture_validator/{name}.py"
                result = subprocess.run(
                    [sys.executable, "-B", str(path), selected],
                    cwd=ROOT,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Ran 1 test", result.stderr)


if __name__ == "__main__":
    unittest.main()
