"""Generated CI and security tests."""

import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

from .support import (
    LEGACY_MIGRATOR,
    PLAN_COMMAND_MODULES,
    ROOT,
    SECURITY_CHECK_MODULE,
    SECURITY_RULE_MODULE,
    VALIDATE_CHANGE_MODULES,
    load_module,
)

ROOT_HOOK = ROOT / ".githooks/pre-commit"
TEMPLATE_HOOK = ROOT / "template/.githooks/pre-commit"
ROOT_COPILOT_HOOKS = ROOT / ".github/hooks/stop-review-gate.json"
TEMPLATE_COPILOT_HOOKS = ROOT / "template/.github/hooks/stop-review-gate.json"
GATE_PLAN_BODY = (
    "# Fixture plan\n\n"
    "status: {lifecycle}\n"
    "checked_summary_ja: 完了ゲートの境界を確認する。\n\n"
    "## Tasks\n\n"
    "- [{task}] fixture task\n\n"
    "## Validation Notes\n\n"
    "- {notes}\n"
)


class GeneratedCiTest(unittest.TestCase):
    GENERATED_LINT = ROOT / "template/.project-agent-workflow/scripts/lint-plan-docs.py"
    GENERATED_GROUP_AUTHORITY = (
        ROOT / "template/.project-agent-workflow/scripts/parallel-plan-state.py"
    )

    AUTOFIX_PROCESSES = load_module(
        ROOT / "scripts/project_workflow/process_runtime.py", "generated_ci_local_processes"
    )
    AUTOFIX_DRIVER = r"""
const fs = require("node:fs");
const vm = require("node:vm");
const fixture = JSON.parse(fs.readFileSync(0, "utf8"));
const outputs = {};
const calls = [];
const read = (kind, query) => {
  calls.push(kind);
  if (fixture.api_errors.includes(kind)) throw new Error("Synthetic metadata read unavailable");
  if (query.owner !== fixture.repository.owner || query.repo !== fixture.repository.repo) {
    throw new Error("Synthetic repository not found");
  }
  let data;
  if (kind === "pull") data = fixture.prs[String(query.pull_number)];
  if (kind === "run") data = fixture.runs[String(query.run_id)];
  if (kind === "list") data = fixture.list;
  if (data === undefined) throw new Error("Synthetic requested object not found");
  return {data};
};
const github = {rest: {
  pulls: {get: async (query) => read("pull", query)},
  actions: {
    getWorkflowRun: async (query) => read("run", query),
    listWorkflowRunsForRepo: async (query) => read("list", query),
  },
}};
const core = {
  setOutput: (name, value) => {outputs[name] = value;},
  notice: () => {},
};
const context = {repo: fixture.repository, eventName: fixture.event, payload: fixture.payload};
(async () => {
  let error = null;
  try {
    await vm.runInNewContext("(async () => {\n" + fixture.script + "\n})()",
      {github, context, core}, {timeout: 1000});
  } catch (caught) {
    error = String(caught);
    process.exitCode = 1;
  }
  console.log(JSON.stringify({outputs, calls, error, executable: process.execPath, version: process.version}));
})().catch((error) => {console.error(String(error)); process.exitCode = 1;});
"""

    def autofix_node(self) -> str:
        if not hasattr(self, "_autofix_node"):
            binary = shutil.which("node")
            if binary is None:
                self.skipTest("Offline CI preparation consumers require an existing Node20+ runtime")
            binary = str(Path(binary).resolve(strict=True))
            result = self.AUTOFIX_PROCESSES.capture(
                [binary, "--version"], cwd=ROOT,
                env=self.AUTOFIX_PROCESSES.local_environment(), timeout=5,
            )
            version = re.fullmatch(rb"v([0-9]+)\.[0-9]+\.[0-9]+\s*", result.stdout)
            if result.returncode != 0 or version is None or int(version[1]) < 20:
                self.skipTest("Selected local Node does not support the existing node20 action contract")
            self._autofix_node = binary
        return self._autofix_node

    def autofix_workflows(self) -> tuple[Path, Path]:
        return (
            ROOT / ".github/workflows/codex-ci-autofix.yml",
            ROOT / "template/.github/workflows/codex-ci-autofix.yml.jinja",
        )

    def autofix_fixture(self) -> dict:
        pr = {
            "number": 22,
            "head": {"repo": {"full_name": "fixture/project"}, "ref": "topic", "sha": "2" * 40},
            "base": {"repo": {"full_name": "fixture/project"}, "ref": "main"},
        }
        run = {
            "id": 101, "name": "CI", "event": "pull_request", "status": "completed",
            "conclusion": "failure", "head_sha": "1" * 40,
            "repository": {"full_name": "fixture/project"},
            "head_repository": {"full_name": "fixture/project"},
            "pull_requests": [{"number": 22}],
        }
        return {
            "repository": {"owner": "fixture", "repo": "project"},
            "event": "workflow_dispatch",
            "payload": {"inputs": {"pr_number": "22", "failed_run_id": "101"}},
            "prs": {"22": pr}, "runs": {"101": run},
            "list": {"workflow_runs": []}, "api_errors": [],
        }

    def run_autofix(self, workflow: Path, fixture: dict):
        workflow_data = yaml.safe_load(workflow.read_text(encoding="utf-8"))
        script = next(
            step for step in workflow_data["jobs"]["prepare"]["steps"]
            if step.get("id") == "context"
        )["with"]["script"]
        payload = {**fixture, "script": script}
        node = self.autofix_node()
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            empty_tools = directory / "no-git-or-auth-tools"
            empty_tools.mkdir()
            environment = self.AUTOFIX_PROCESSES.local_environment()
            environment["PATH"] = str(empty_tools)
            result = self.AUTOFIX_PROCESSES.capture(
                [node, "-e", self.AUTOFIX_DRIVER], cwd=directory, env=environment,
                data=json.dumps(payload).encode(), timeout=10, limit=256 * 1024,
            )
        return result, json.loads(result.stdout)

    def assert_autofix_refused(self, result, response) -> None:
        self.assertNotEqual(response["outputs"].get("should_run"), "true", response)
        self.assertNotIn("failed_run_id", response["outputs"], response)
        self.assertNotIn("head_sha", response["outputs"], response)
        self.assertIn(result.returncode, (0, 1), response)

    def test_ci_autofix_accepts_real_manual_inputs_and_older_same_pr_contexts(self) -> None:
        for workflow in self.autofix_workflows():
            for selection in ("explicit", "automatic", "normalized-input"):
                with self.subTest(workflow=workflow, selection=selection):
                    fixture = self.autofix_fixture()
                    if selection == "automatic":
                        fixture["event"] = "workflow_run"
                        fixture["payload"] = {"workflow_run": fixture["runs"]["101"]}
                    if selection == "normalized-input":
                        fixture["payload"]["inputs"] = {"pr_number": " 0022 ", "failed_run_id": " 00101 "}
                    result, response = self.run_autofix(workflow, fixture)
                    self.assertEqual(result.returncode, 0, response)
                    self.assertEqual(response["outputs"]["should_run"], "true", response)
                    self.assertEqual(response["outputs"]["pr_number"], "22")
                    self.assertEqual(response["outputs"]["failed_run_id"], "101")
                    self.assertEqual(response["outputs"]["head_sha"], "2" * 40)
                    self.assertEqual(response["outputs"]["mode"], "patch-only")

    def test_ci_autofix_refuses_malformed_or_changed_requested_metadata(self) -> None:
        cases = []
        for field in ("pr_number", "failed_run_id"):
            for value in (True, 22, "0", "-1", "1.5", "9007199254740993", "not-an-id"):
                fixture = self.autofix_fixture()
                fixture["payload"]["inputs"][field] = value
                cases.append((f"input-{field}-{value!r}", fixture))
        for value in (True, "22", 23, 22.5):
            fixture = self.autofix_fixture()
            fixture["prs"]["22"]["number"] = value
            cases.append((f"pr-id-{value!r}", fixture))
        for value in (True, "101", 102, 101.5, 9007199254740992):
            fixture = self.autofix_fixture()
            fixture["runs"]["101"]["id"] = value
            cases.append((f"run-id-{value!r}", fixture))
        for field, value in (
            ("name", "Other CI"), ("event", "push"), ("status", "in_progress"),
            ("conclusion", "success"), ("repository", {"full_name": "other/project"}),
            ("head_repository", {"full_name": "fork/project"}),
            ("pull_requests", [{"number": 23}]), ("pull_requests", [{"number": "22"}]),
            ("pull_requests", []), ("pull_requests", None),
        ):
            fixture = self.autofix_fixture()
            fixture["runs"]["101"][field] = value
            cases.append((f"run-{field}-{value!r}", fixture))
        for field in ("head", "base"):
            fixture = self.autofix_fixture()
            fixture["prs"]["22"][field]["repo"]["full_name"] = "other/project"
            cases.append((f"pr-{field}-repo", fixture))
        for field, value in (("sha", "main"), ("sha", None), ("ref", "")):
            fixture = self.autofix_fixture()
            fixture["prs"]["22"]["head"][field] = value
            cases.append((f"pr-head-{field}-{value!r}", fixture))
        for endpoint in ("pull", "run"):
            fixture = self.autofix_fixture()
            fixture["api_errors"] = [endpoint]
            cases.append((f"api-{endpoint}", fixture))
        for kind in ("pr", "run"):
            fixture = self.autofix_fixture()
            fixture["prs" if kind == "pr" else "runs"]["22" if kind == "pr" else "101"] = None
            cases.append((f"missing-{kind}", fixture))
        for workflow in self.autofix_workflows():
            for name, fixture in cases:
                with self.subTest(workflow=workflow, case=name):
                    self.assert_autofix_refused(*self.run_autofix(workflow, fixture))

    def test_ci_autofix_fallback_preserves_pr_head_and_thirty_result_boundary(self) -> None:
        eligible = self.autofix_fixture()["runs"]["101"]
        eligible.update({"id": 404, "head_sha": "2" * 40})
        other_pr = copy.deepcopy(eligible)
        other_pr.update({"id": 303, "pull_requests": [{"number": 23}]})
        old_head = copy.deepcopy(eligible)
        old_head.update({"id": 202, "head_sha": "1" * 40})
        for workflow in self.autofix_workflows():
            for name, candidates, expected in (
                ("same-sha-other-pr-first", [other_pr, old_head, eligible], "404"),
                ("older-only", [old_head], None),
                ("empty", [], None),
                ("eligible-only-at-31", [other_pr] * 30 + [eligible], None),
            ):
                with self.subTest(workflow=workflow, case=name):
                    fixture = self.autofix_fixture()
                    fixture["payload"]["inputs"]["failed_run_id"] = ""
                    fixture["list"]["workflow_runs"] = candidates
                    result, response = self.run_autofix(workflow, fixture)
                    if expected is None:
                        self.assert_autofix_refused(result, response)
                    else:
                        self.assertEqual(result.returncode, 0, response)
                        self.assertEqual(response["outputs"]["should_run"], "true", response)
                        self.assertEqual(response["outputs"]["failed_run_id"], expected)
                        self.assertEqual(response["outputs"]["head_sha"], "2" * 40)
            for value in (None, {"workflow_runs": None}, {"workflow_runs": {}}):
                fixture = self.autofix_fixture()
                fixture["payload"]["inputs"].pop("failed_run_id")
                fixture["list"] = value
                with self.subTest(workflow=workflow, malformed_list=value):
                    self.assert_autofix_refused(*self.run_autofix(workflow, fixture))
            fixture = self.autofix_fixture()
            fixture["payload"]["inputs"]["failed_run_id"] = ""
            fixture["api_errors"] = ["list"]
            with self.subTest(workflow=workflow, case="list-api-error"):
                self.assert_autofix_refused(*self.run_autofix(workflow, fixture))

    def test_ci_autofix_refuses_ineligible_automatic_metadata(self) -> None:
        for workflow in self.autofix_workflows():
            for field, value in (
                ("id", True), ("name", "Other"), ("event", "push"),
                ("status", "queued"), ("conclusion", "cancelled"),
                ("repository", {"full_name": "other/project"}),
                ("head_repository", None), ("pull_requests", []),
                ("pull_requests", [{"number": True}]),
            ):
                fixture = self.autofix_fixture()
                run = fixture["runs"]["101"]
                run[field] = value
                fixture.update({"event": "workflow_run", "payload": {"workflow_run": run}})
                with self.subTest(workflow=workflow, field=field, value=value):
                    self.assert_autofix_refused(*self.run_autofix(workflow, fixture))

    def install_autofix_consumers(self, base: Path):
        binary = shutil.which("git", path=os.defpath)
        if binary is None:
            self.skipTest("Git is required only for disposable Copier delivery")
        source = base / "upstream"
        home = base / "private-tool-home"
        home.mkdir(mode=0o700)
        environment = self.AUTOFIX_PROCESSES.local_environment()
        environment.update({
            "HOME": str(home), "XDG_CONFIG_HOME": str(home / "config"),
            "XDG_CACHE_HOME": str(home / "cache"), "XDG_DATA_HOME": str(home / "data"),
            "PATH": str(Path(sys.executable).parent) + os.pathsep + os.defpath,
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
        })

        def command(arguments, cwd=base):
            result = self.AUTOFIX_PROCESSES.capture(
                [str(argument) for argument in arguments], cwd=cwd, env=environment,
                timeout=120, limit=512 * 1024,
            )
            self.assertEqual(result.returncode, 0, (result.stdout + (result.stderr or b"")).decode(errors="replace"))
            return result

        def git(directory, *arguments):
            return command([binary, "-C", directory, *arguments])

        def commit(directory, message):
            git(directory, "add", "-A")
            git(directory, "commit", "-qm", message)

        command([binary, "clone", "-q", "--no-tags", "--no-hardlinks", ROOT, source])
        git(source, "config", "user.name", "Offline CI delivery fixture")
        git(source, "config", "user.email", "fixture@example.invalid")
        inventory = load_module(ROOT / "scripts/project_workflow/copier_inventory.py", "autofix_delivery_inventory")

        def overlay_current():
            for relative in inventory.SOURCE_REQUIRED:
                destination = source / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, destination)

        overlay_current()
        obsolete = source / "template/.github/workflows/codex-ci-autofix.yml.jinja"
        text = obsolete.read_text(encoding="utf-8")
        start = text.index("          script: |\n") + len("          script: |\n")
        end = text.index("\n  generate-fix:", start)
        obsolete.write_text(
            text[:start] + '            throw new Error("Explicit obsolete CI fixture; update required");\n' + text[end:],
            encoding="utf-8",
        )
        commit(source, "Explicit obsolete CI consumer predecessor")
        git(source, "tag", "v90.470.0")
        overlay_current()
        commit(source, "Current CI source inventory")
        git(source, "tag", "v90.470.1")
        projects = []
        for name, version, mode in (
            ("fresh", "v90.470.1", "patch_only"),
            ("update", "v90.470.0", "direct_push"),
        ):
            project = base / name
            command([
                sys.executable, "-I", "-m", "copier", "copy", "--quiet", "--trust", "--defaults",
                "--vcs-ref", version, "-d", f"ci_autofix_mode={mode}", source, project,
            ])
            product = project / "src/product.py"
            product.parent.mkdir(parents=True, exist_ok=True)
            product.write_text("project_owned_product = 470\n", encoding="utf-8")
            configuration = project / "project-settings.toml"
            configuration.write_text("[product]\nkeep = true\n", encoding="utf-8")
            policy = project / "docs/agent/external-services.yaml"
            policy.write_bytes(policy.read_bytes() + b"\n# Project-owned CI delivery marker.\n")
            history = project / "docs/plan/checked/001-project-owned-history.md"
            history.parent.mkdir(parents=True, exist_ok=True)
            history.write_text("# Synthetic preserved history\n\nNo operational acceptance claimed.\n", encoding="utf-8")
            protected = {path: path.read_bytes() for path in (product, configuration, policy, history)}
            git(project, "init", "-q", "-b", "main")
            git(project, "config", "user.name", "Offline CI project")
            git(project, "config", "user.email", "fixture@example.invalid")
            commit(project, "Committed project-owned baseline")
            if name == "update":
                old, old_response = self.run_autofix(project / ".github/workflows/codex-ci-autofix.yml", self.autofix_fixture())
                self.assertEqual(old.returncode, 1, old_response)
                self.assert_autofix_refused(old, old_response)
                command([
                    sys.executable, "-I", "-m", "copier", "update", "--quiet", "--trust", "--defaults",
                    "--vcs-ref", "v90.470.1", project,
                ])
            projects.append((project, protected))
        return projects

    def test_ci_autofix_fresh_and_updated_installed_consumers_preserve_project_bytes(self) -> None:
        self.autofix_node()
        with tempfile.TemporaryDirectory() as raw:
            for project, protected in self.install_autofix_consumers(Path(raw)):
                workflow = project / ".github/workflows/codex-ci-autofix.yml"
                for wrong_target in (False, True):
                    fixture = self.autofix_fixture()
                    if wrong_target:
                        fixture["runs"]["101"]["pull_requests"] = [{"number": 23}]
                    with self.subTest(project=project.name, wrong_target=wrong_target):
                        result, response = self.run_autofix(workflow, fixture)
                        if wrong_target:
                            self.assert_autofix_refused(result, response)
                        else:
                            self.assertEqual(result.returncode, 0, response)
                            self.assertEqual(response["outputs"]["should_run"], "true", response)
                            self.assertEqual(response["outputs"]["failed_run_id"], "101")
                            self.assertEqual(response["outputs"]["head_sha"], "2" * 40)
                            self.assertEqual(response["outputs"]["mode"], "patch-only")
                        self.assertEqual({path: path.read_bytes() for path in protected}, protected)

    def build_generated_group_project(self, directory: Path, *, valid: bool = True) -> None:
        """Create a generated-layout project holding one execution group description."""

        import hashlib
        import json

        workflow = directory / ".project-agent-workflow"
        (directory / "docs/plan/active").mkdir(parents=True)
        (directory / "docs/plan/execution-groups").mkdir(parents=True)
        (workflow / "scripts").mkdir(parents=True)
        for name in (
            "parallel-plan-state.py",
            "lint-plan-docs.py",
            "planlib.py",
            "plan_validation_commands.py",
        ):
            source = ROOT / "template/.project-agent-workflow/scripts" / name
            (workflow / "scripts" / name).write_bytes(source.read_bytes())
        subprocess.run(["git", "init", "-q", "-b", "main", str(directory)], check=True)
        subprocess.run(["git", "-C", str(directory), "config", "user.name", "Test"], check=True)
        subprocess.run(
            ["git", "-C", str(directory), "config", "user.email", "test@example.invalid"],
            check=True,
        )

        def group_digest(value) -> str:
            data = value if isinstance(value, bytes) else str(value).encode("utf-8")
            return "sha256:" + hashlib.sha256(data).hexdigest()

        members = []
        for plan_id, slug, scope in (("284", "alpha", "src/alpha.py"), ("285", "beta", "src/beta.py")):
            relative = f"docs/plan/active/{plan_id}-{slug}.md"
            body = (
                f"# Plan {plan_id}\n\n"
                "status: in_progress\n"
                "plan_purpose: implementation\n"
                f"primary_invariant: invariant {plan_id}\n"
                "execution_group: docs/plan/execution-groups/alpha-beta.json\n"
                f"write_scope:\n  - {scope}\n"
                "context_files:\n  - AGENTS.md\n"
                "\n## Tasks\n\n- [ ] implement\n"
            )
            (directory / relative).write_text(body, encoding="utf-8")
            members.append(
                {
                    "plan_id": plan_id,
                    "plan_path": relative,
                    "plan_digest": group_digest(body.encode("utf-8")),
                    "write_scope_digest": group_digest(
                        json.dumps([scope], sort_keys=True, separators=(",", ":"))
                    ),
                }
            )
        if not valid:
            members[1]["write_scope_digest"] = group_digest("wrong")
        description = {
            "schema_version": 1,
            "group_id": "alpha-beta",
            "target_ref": "refs/heads/main",
            "declared_independence": "disjoint modules with no shared interface",
            "members": members,
        }
        (
            directory / "docs/plan/execution-groups/alpha-beta.json"
        ).write_text(json.dumps(description, indent=2) + "\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(directory), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(directory), "commit", "-qm", "fixture"], check=True)

    def run_generated_group_lint(self, directory: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                sys.executable,
                ".project-agent-workflow/scripts/lint-plan-docs.py",
                "--check-execution-groups",
            ],
            cwd=directory,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def test_generated_lint_accepts_a_valid_execution_group(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "project"
            directory.mkdir()
            self.build_generated_group_project(directory)
            completed = self.run_generated_group_lint(directory)
            self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_generated_lint_rejects_an_invalid_execution_group(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "project"
            directory.mkdir()
            self.build_generated_group_project(directory, valid=False)
            completed = self.run_generated_group_lint(directory)
            self.assertEqual(completed.returncode, 1)
            self.assertIn("write scope digest", completed.stderr)

    def test_generated_lint_accepts_a_project_without_execution_groups(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "project"
            directory.mkdir()
            self.build_generated_group_project(directory)
            for path in (directory / "docs/plan/execution-groups").iterdir():
                path.unlink()
            for plan_id, slug in (("284", "alpha"), ("285", "beta")):
                plan = directory / f"docs/plan/active/{plan_id}-{slug}.md"
                plan.write_text(
                    plan.read_text(encoding="utf-8").replace(
                        "execution_group: docs/plan/execution-groups/alpha-beta.json\n",
                        "",
                    ),
                    encoding="utf-8",
                )
            subprocess.run(["git", "-C", str(directory), "add", "-A"], check=True)
            subprocess.run(
                ["git", "-C", str(directory), "commit", "-qm", "remove groups"], check=True
            )
            completed = self.run_generated_group_lint(directory)
            self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_generated_lint_fails_closed_on_a_worktree_only_group_deletion(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "project"
            directory.mkdir()
            self.build_generated_group_project(directory)
            (directory / "docs/plan/execution-groups/alpha-beta.json").unlink()
            completed = self.run_generated_group_lint(directory)
            self.assertEqual(completed.returncode, 1, completed.stdout)
            self.assertIn("tracked but missing from the working tree", completed.stderr)

    def test_generated_group_authority_matches_the_root_authority(self) -> None:
        root_authority = ROOT / "scripts/parallel-plan-state.py"
        self.assertEqual(
            root_authority.read_bytes(), self.GENERATED_GROUP_AUTHORITY.read_bytes()
        )
        self.assertTrue(os.access(self.GENERATED_GROUP_AUTHORITY, os.X_OK))

    def test_group_authority_is_registered_in_the_install_inventory(self) -> None:
        inventory = load_module(
            ROOT / "scripts/project_workflow/copier_inventory.py", "group_inventory"
        )
        self.assertIn("scripts/parallel-plan-state.py", inventory.SOURCE_REQUIRED)
        self.assertIn(
            "template/.project-agent-workflow/scripts/parallel-plan-state.py",
            inventory.SOURCE_REQUIRED,
        )
        self.assertIn(
            ".project-agent-workflow/scripts/parallel-plan-state.py",
            inventory.GENERATED_REQUIRED,
        )

    def test_generated_parallel_session_tools_match_the_root_tools(self) -> None:
        for name in ("run-parallel-plans.py", "verify-parallel-plan-sessions.py"):
            root_tool = ROOT / "scripts" / name
            generated = ROOT / "template/.project-agent-workflow/scripts" / name
            self.assertEqual(root_tool.read_bytes(), generated.read_bytes(), name)
            self.assertTrue(os.access(root_tool, os.X_OK), name)
            self.assertTrue(os.access(generated, os.X_OK), name)

    def test_parallel_session_tools_are_registered_in_the_install_inventory(self) -> None:
        inventory = load_module(
            ROOT / "scripts/project_workflow/copier_inventory.py", "session_inventory"
        )
        for name in ("run-parallel-plans.py", "verify-parallel-plan-sessions.py"):
            self.assertIn(f"scripts/{name}", inventory.SOURCE_REQUIRED)
            self.assertIn(
                f"template/.project-agent-workflow/scripts/{name}",
                inventory.SOURCE_REQUIRED,
            )
            self.assertIn(
                f".project-agent-workflow/scripts/{name}", inventory.GENERATED_REQUIRED
            )

    def test_generated_lifecycle_gates_consult_the_live_evidence_verifier(self) -> None:
        # Stage D-3 (#136) removed the generated complete/finalize
        # entrypoints; the completion gate is the surviving generated
        # lifecycle gate.
        for name in ("check-agent-completion.sh",):
            text = (ROOT / "template/.project-agent-workflow/scripts" / name).read_text(
                encoding="utf-8"
            )
            self.assertIn(
                ".project-agent-workflow/scripts/verify-parallel-plan-sessions.py", text, name
            )

    def test_every_command_the_template_gate_names_is_shipped(self) -> None:
        # Stage D-4 (#136) class guard: the completion gate's remedies
        # name the commands a preserved plan needs (the evidence probe,
        # the completer, the finalizer, the live-evidence verifier).
        # If a future deletion removes one of them, a preserved plan
        # blocks forever on a "restore the command" remedy that can
        # never be satisfied, so the gate text and the shipped template
        # are pinned together here: every script path the template gate
        # names must exist in the template scripts directory, and shell
        # commands must be executable there (a fresh generation copies
        # those bytes and modes verbatim).
        gate = (
            ROOT / "template/.project-agent-workflow/scripts/check-agent-completion.sh"
        ).read_text(encoding="utf-8")
        named = set(
            re.findall(r"\.project-agent-workflow/scripts/([A-Za-z0-9._-]+\.(?:sh|py))", gate)
        )
        self.assertTrue(
            {
                "check-completion-evidence.sh",
                "complete-plan.sh",
                "finalize-active-plan.sh",
                "verify-parallel-plan-sessions.py",
            }
            <= named,
            f"the gate no longer names its preserved-plan commands: {sorted(named)}",
        )
        scripts = ROOT / "template/.project-agent-workflow/scripts"
        for name in sorted(named):
            candidate = scripts / name
            self.assertTrue(candidate.is_file(), f"gate-named command not shipped: {name}")
            if name.endswith(".sh"):
                self.assertTrue(
                    candidate.stat().st_mode & 0o111,
                    f"gate-named shell command not executable: {name}",
                )

    def test_generated_live_evidence_records_stay_outside_the_project(self) -> None:
        """The obligation record is evidence about a project, not project bytes.

        A generated project installs the verifier, so its record identity must
        still resolve under the account home. A repository-local location would
        let an install, a template update or a second checkout lose or replace
        historical evidence.
        """

        verifier = load_module(
            ROOT / "template/.project-agent-workflow/scripts/verify-parallel-plan-sessions.py",
            "generated_live_verifier",
        )
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / "project"
            (project / "docs/plan/active").mkdir(parents=True)
            subprocess.run(
                ["git", "init", "-q", "-b", "main"], cwd=project, check=True
            )
            subprocess.run(
                [
                    "git", "remote", "add", "origin",
                    "https://example.invalid/owner/generated.git",
                ],
                cwd=project,
                check=True,
            )
            plan = "docs/plan/active/900-generated.md"
            (project / plan).write_text("# Generated\n", encoding="utf-8")
            record = verifier.requirement_path(project, plan)
            transfers = verifier.transfer_directory()
            home = verifier.account_home()
            self.assertFalse(record.is_relative_to(project))
            self.assertFalse(transfers.is_relative_to(project))
            self.assertTrue(record.is_relative_to(home))
            self.assertTrue(transfers.is_relative_to(home))

    def test_generated_policy_documents_the_obligation_transfer(self) -> None:
        workflow = (
            ROOT
            / "template/.project-agent-workflow/docs/agent/SPEC_PRESERVED_PLANS.md"
        ).read_text(encoding="utf-8")
        self.assertIn(
            ".project-agent-workflow/scripts/verify-parallel-plan-sessions.py transfer",
            workflow,
        )
        self.assertIn("records custody, never completed live acceptance", workflow)
        orchestration = (
            ROOT / "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "Do not delegate the live-evidence obligation transfer", orchestration
        )

    def test_default_generated_lint_checks_execution_groups(self) -> None:
        text = self.GENERATED_LINT.read_text(encoding="utf-8")
        self.assertIn("--check-execution-groups", text)
        self.assertIn("lint_execution_groups()", text)

    def test_generated_workflow_is_namespaced_and_workflow_scoped(self) -> None:
        root_workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        workflow = (ROOT / "template/.github/workflows/project-agent-workflow.yml").read_text(encoding="utf-8")
        self.assertIn('git diff --check "$BASE_SHA...$PR_HEAD_SHA"', root_workflow)
        self.assertIn('[ "$REF_TYPE" = tag ]', root_workflow)
        self.assertIn('git diff --check "$HEAD_SHA^..$HEAD_SHA"', root_workflow)
        self.assertIn('git diff --check "$BEFORE_SHA..$HEAD_SHA"', root_workflow)
        self.assertIn('git diff --check "$EMPTY_TREE" "$HEAD_SHA"', root_workflow)
        self.assertIn('name: Project agent workflow', workflow)
        self.assertIn('      - ".project-agent-workflow/**"', workflow)
        # Stage D-3 (#136) removed the plan steps from the generated
        # validate job; plan documents are no longer linted there.
        self.assertNotIn('lint-plan-docs.py', workflow)
        self.assertIn('python3 -I .project-agent-workflow/scripts/lint-python.py', workflow)
        self.assertIn(
            'python3 -m pip install -r .project-agent-workflow/tools/python-quality/requirements.txt',
            workflow,
        )
        self.assertIn('python3 .project-agent-workflow/scripts/security-static-check.py --managed', workflow)
        self.assertNotIn('npm run test', workflow)
        self.assertIn("fetch-depth: 0", workflow)

    def assert_only_classify_needs(self, job_text: str) -> None:
        # Stage-1 CI job selection gates these jobs on the lightweight
        # classify job only. Depending on any other job would serialize
        # the suites this test keeps running in parallel from the start,
        # so classify is the one permitted dependency, in its exact form.
        self.assertEqual(job_text.count("    needs:"), 1)
        self.assertIn("    needs: classify\n", job_text)

    def test_large_python_suites_run_as_independent_root_ci_jobs(self) -> None:
        jobs = self.root_workflow_jobs()
        dedicated = {
            "plan-restructure": "python3 tests/test-plan-restructure.py",
            "sandboxed-plan-worker": "python3 tests/test-sandboxed-plan-worker.py",
        }
        for job, command in dedicated.items():
            with self.subTest(job=job):
                self.assertIn(job, jobs)
                self.assertIn(f"        run: {command}\n", jobs[job])
                self.assertIn("    runs-on: ubuntu-latest\n", jobs[job])
                self.assertIn("        uses: actions/checkout@v4\n", jobs[job])
                self.assert_only_classify_needs(jobs[job])
                self.assertNotIn(command, jobs["validate-static"])
        self.assertIn("bubblewrap", jobs["sandboxed-plan-worker"])
        # The plan-execution-state suite runs as one matrix job split into
        # four shards instead of one direct command.
        self.assertIn("plan-execution-state", jobs)
        shard_job = jobs["plan-execution-state"]
        self.assertIn("    runs-on: ubuntu-latest\n", shard_job)
        self.assertIn("        uses: actions/checkout@v4\n", shard_job)
        self.assert_only_classify_needs(shard_job)
        self.assertIn("        shard: [0, 1, 2, 3]\n", shard_job)
        self.assertIn("tests/test-plan-execution-state.py", shard_job)
        self.assertIn('SHARD_COUNT: "4"', shard_job)
        self.assertNotIn("tests/test-plan-execution-state.py", jobs["validate-static"])
        # The Copier update flow runs as one matrix job split into four
        # section shards instead of one serial script run inside
        # validate-smoke.
        self.assertIn("copier-update", jobs)
        update_job = jobs["copier-update"]
        self.assertIn("    runs-on: ubuntu-latest\n", update_job)
        self.assertIn("        uses: actions/checkout@v4\n", update_job)
        self.assert_only_classify_needs(update_job)
        self.assertIn("COPIER_UPDATE_SECTIONS", update_job)
        self.assertIn("tests/copier-update-shard.sh", update_job)
        self.assertNotIn("tests/copier-update.sh", jobs["validate-smoke"])
        # The matrix shards partition the shard runner's section list
        # exactly: every section runs in exactly one shard, with no
        # omission or duplication.
        runner_text = (ROOT / "tests/copier-update-shard.sh").read_text(encoding="utf-8")
        runner_match = re.search(r'^sections="([^"]+)"$', runner_text, re.MULTILINE)
        self.assertIsNotNone(runner_match)
        runner_sections = runner_match.group(1).split()
        shard_sections: list[str] = []
        for shard_match in re.finditer(r'sections: "([^"]+)"', update_job):
            shard_sections.extend(shard_match.group(1).split(","))
        self.assertEqual(sorted(shard_sections), sorted(runner_sections))
        self.assertEqual(len(shard_sections), len(runner_sections))

    def test_existing_ci_jobs_and_commands_are_preserved(self) -> None:
        jobs = self.root_workflow_jobs()
        for job in (
            "validate-static",
            "validate-tests-template",
            "validate-tests-harness",
            "validate-tests-feedback",
            "validate-tests-tools",
            "validate-smoke",
            "copier-update",
            "shell-and-fixture",
            "copier-fixture-validator",
            "minimum-compatibility",
        ):
            self.assertIn(job, jobs)
        for job, command in (
            ("validate-static", "scripts/lint-project-workflow.sh"),
            ("validate-static", "scripts/check-yaml.py"),
            ("validate-static", "scripts/lint-github-actions.sh"),
            ("validate-smoke", "tests/smoke.sh"),
            ("copier-update", "tests/copier-update-shard.sh"),
            ("validate-tests-template", "tests/test-hooks.py"),
            ("validate-tests-tools", "tests/validation-tools-shard.py"),
        ):
            with self.subTest(job=job, command=command):
                self.assertIn(command, jobs[job])
        self.assertIn("python3 tests/test-copier-fixture-validator.py", jobs["copier-fixture-validator"])
        self.assertIn("tests/copier-minimum.sh", jobs["minimum-compatibility"])
        # The validation-tools matrix groups match the shard runner's
        # groups: the runner partitions the aggregate suite by module,
        # and "rest" is its catch-all group.
        tools_job = jobs["validate-tests-tools"]
        matrix_match = re.search(r"group: \[([^\]]+)\]", tools_job)
        self.assertIsNotNone(matrix_match)
        self.assertEqual(
            sorted(name.strip() for name in matrix_match.group(1).split(",")),
            ["intake", "plan", "rest", "worktrees"],
        )
        runner_text = (ROOT / "tests/validation-tools-shard.py").read_text(encoding="utf-8")
        for module_name in (
            "validation_tools.pr_review_intake",
            "validation_tools.worktrees",
            "validation_tools.plan",
            "validation_tools.plan_authoring",
        ):
            self.assertIn(module_name, runner_text)

    @staticmethod
    def root_workflow_jobs() -> dict[str, str]:
        text = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        jobs: dict[str, list[str]] = {}
        current: str | None = None
        seen_jobs_key = False
        for line in text.splitlines(keepends=True):
            if not seen_jobs_key:
                seen_jobs_key = line.rstrip("\n") == "jobs:"
                continue
            match = re.fullmatch(r"  ([A-Za-z0-9_-]+):\n", line)
            if match:
                current = match.group(1)
                jobs[current] = []
            elif current is not None:
                jobs[current].append(line)
        return {name: "".join(body) for name, body in jobs.items()}

    def test_empty_tree_range_checks_the_full_initial_push_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            bad = repo / "bad.md"
            bad.write_text("trailing whitespace \n", encoding="utf-8")
            subprocess.run(["git", "add", "bad.md"], cwd=repo, check=True)
            self.commit(repo, "first")
            (repo / "clean.md").write_text("clean\n", encoding="utf-8")
            subprocess.run(["git", "add", "clean.md"], cwd=repo, check=True)
            self.commit(repo, "second")
            empty_tree = subprocess.run(
                ["git", "hash-object", "-t", "tree", "/dev/null"],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                check=True,
            ).stdout.strip()
            result = subprocess.run(
                ["git", "diff", "--check", empty_tree, "HEAD"],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("bad.md:1: trailing whitespace", result.stdout)

    def test_tag_range_checks_only_the_tagged_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            historical = repo / "historical.md"
            historical.write_text("historical trailing whitespace \n", encoding="utf-8")
            subprocess.run(["git", "add", "historical.md"], cwd=repo, check=True)
            self.commit(repo, "historical")
            (repo / "clean.md").write_text("clean\n", encoding="utf-8")
            subprocess.run(["git", "add", "clean.md"], cwd=repo, check=True)
            self.commit(repo, "release")

            clean_result = subprocess.run(
                ["git", "diff", "--check", "HEAD^..HEAD"],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(clean_result.returncode, 0)

            (repo / "new.md").write_text("new trailing whitespace \n", encoding="utf-8")
            subprocess.run(["git", "add", "new.md"], cwd=repo, check=True)
            self.commit(repo, "bad release")
            bad_result = subprocess.run(
                ["git", "diff", "--check", "HEAD^..HEAD"],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(bad_result.returncode, 2)
            self.assertIn("new.md:1: trailing whitespace", bad_result.stdout)

    @staticmethod
    def commit(repo: Path, message: str) -> None:
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Validation Test",
                "-c",
                "user.email=validation@example.invalid",
                "commit",
                "-qm",
                message,
            ],
            cwd=repo,
            check=True,
        )

    def build_gate_tree(
        self,
        directory: Path,
        *,
        lifecycle: str = "in_progress",
        indexed: str = "in_progress",
        task: str = "x",
        notes: str = "Fixture validation passed.",
        plan: bool = True,
    ) -> None:
        (directory / "scripts").mkdir(parents=True)
        for name in ("check-agent-completion.sh", "complete-plan.sh"):
            (directory / "scripts" / name).write_bytes((ROOT / "scripts" / name).read_bytes())
        (directory / "docs/plan/active").mkdir(parents=True)
        rows = ["# Active Plan", ""]
        if plan:
            (directory / "docs/plan/active/001-fixture.md").write_text(
                GATE_PLAN_BODY.format(lifecycle=lifecycle, task=task, notes=notes),
                encoding="utf-8",
            )
            rows.append("id\tpath\tstatus")
            rows.append(f"001\tdocs/plan/active/001-fixture.md\t{indexed}")
        else:
            rows.append("No active development items.")
        (directory / "docs/plan/plan.md").write_text("\n".join(rows) + "\n", encoding="utf-8")

    def run_gate(self, directory: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["sh", "scripts/check-agent-completion.sh", "--plans-only"],
            cwd=directory,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def test_gate_rejects_a_completed_in_progress_plan(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            self.build_gate_tree(directory)
            completed = self.run_gate(directory)
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn("completed plan is not marked ready", completed.stderr)
        self.assertIn("scripts/complete-plan.sh", completed.stderr)

    def test_gate_rejects_a_ready_to_archive_plan_with_the_finalization_command(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            self.build_gate_tree(directory, lifecycle="ready_to_archive", indexed="ready_to_archive")
            completed = self.run_gate(directory)
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn("ready-to-archive plan blocks completion", completed.stderr)
        self.assertIn("scripts/finalize-active-plan.sh", completed.stderr)

    def test_gate_accepts_sampled_unfinished_states(self) -> None:
        samples = {
            "unchecked task": {"task": " "},
            "pending validation notes": {"notes": "Pending validation."},
            "deferred plan": {"lifecycle": "deferred", "indexed": "deferred"},
            "replan required": {"lifecycle": "replan_required", "indexed": "replan_required"},
            "no active plan": {"plan": False},
        }
        for label, options in samples.items():
            with self.subTest(sample=label), tempfile.TemporaryDirectory() as raw:
                directory = Path(raw)
                self.build_gate_tree(directory, **options)
                completed = self.run_gate(directory)
                self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_root_ci_runs_the_gate_against_the_checked_out_commit_tree(self) -> None:
        jobs = self.root_workflow_jobs()
        self.assertIn("sh scripts/check-agent-completion.sh --plans-only", jobs["validate-static"])

    def test_generated_workflow_runs_the_gate_and_watches_both_hook_surfaces(self) -> None:
        workflow = (
            ROOT / "template/.github/workflows/project-agent-workflow.yml"
        ).read_text(encoding="utf-8")
        # Stage D-3 (#136) removed the plan-step invocation from the
        # generated workflow; the root CI keeps running the gate.
        self.assertNotIn("check-agent-completion.sh --plans-only", workflow)
        self.assertEqual(workflow.count('      - ".githooks/**"'), 2)
        self.assertEqual(workflow.count('      - ".github/hooks/**"'), 2)
        self.assertNotIn("core.hooksPath", workflow)

    def test_hook_surfaces_are_registered_in_the_install_inventory(self) -> None:
        inventory = load_module(
            ROOT / "scripts/project_workflow/copier_inventory.py", "gate_inventory"
        )
        for path in (
            ".githooks/pre-commit",
            ".github/hooks/stop-review-gate.json",
            "template/.githooks/pre-commit",
            "template/.github/hooks/stop-review-gate.json",
        ):
            with self.subTest(path=path):
                self.assertIn(path, inventory.SOURCE_REQUIRED)
        for path in (".githooks/pre-commit", ".github/hooks/stop-review-gate.json"):
            with self.subTest(path=path):
                self.assertIn(path, inventory.GENERATED_REQUIRED)
        self.assertIn(".githooks/pre-commit", inventory.SOURCE_SHELL_LINT)
        self.assertIn("template/.githooks/pre-commit", inventory.SOURCE_SHELL_LINT)

    def test_hook_surfaces_are_byte_and_mode_aligned(self) -> None:
        self.assertEqual(ROOT_HOOK.read_bytes(), TEMPLATE_HOOK.read_bytes())
        self.assertEqual(
            ROOT_COPILOT_HOOKS.read_bytes(), TEMPLATE_COPILOT_HOOKS.read_bytes()
        )
        for path in (ROOT_HOOK, TEMPLATE_HOOK):
            with self.subTest(path=str(path)):
                self.assertEqual(path.stat().st_mode & 0o777, 0o755)
                self.assertTrue(os.access(path, os.X_OK))

    def test_generated_projects_receive_no_activation_detector(self) -> None:
        ownership = (
            ROOT / "template/.project-agent-workflow/ownership.yaml"
        ).read_text(encoding="utf-8")
        self.assertIn("  - .githooks/pre-commit", ownership)
        self.assertIn("  - .github/hooks/stop-review-gate.json", ownership)
        inventory = load_module(
            ROOT / "scripts/project_workflow/copier_inventory.py", "gate_inventory_detector"
        )
        self.assertNotIn("scripts/lint-project-workflow.sh", inventory.GENERATED_REQUIRED)
        detector = (ROOT / "scripts/lint-project-workflow.sh").read_text(encoding="utf-8")
        self.assertIn("--check-hook-activation", detector)
        copier = (ROOT / "copier.yml").read_text(encoding="utf-8")
        self.assertIn("git config core.hooksPath .githooks", copier)
        self.assertEqual(
            copier.count("core.hooksPath"), copier.count("git config core.hooksPath .githooks")
        )

    def test_both_gates_resolve_in_the_same_order_as_the_stop_adapter(self) -> None:
        hook = ROOT_HOOK.read_text(encoding="utf-8")
        managed = hook.index(".project-agent-workflow/scripts/check-agent-completion.sh")
        fallback = hook.index("\n  scripts/check-agent-completion.sh")
        self.assertLess(managed, fallback)
        adapter = (
            ROOT / ".project-agent-workflow/hooks/stop_review_gate.py"
        ).read_text(encoding="utf-8")
        self.assertLess(
            adapter.index('".project-agent-workflow/scripts/check-agent-completion.sh"'),
            adapter.index('"scripts/check-agent-completion.sh"'),
        )


UNSAFE_DISPLAY = 'echo "${API_TOKEN:-unset}"\n'
SAFE_PRESENCE = 'if [ -n "${API_TOKEN:+set}" ]; then echo "configured"; fi\n'


class CredentialDisplayCases:
    """Cases for the scan that reads committed shell files.

    It is defence in depth. It reads bytes that reached the repository and
    cannot see the throwaway command that caused the incident; the pre-tool
    gate owns that boundary.
    """

    def check_module(self):
        rules = load_module(SECURITY_RULE_MODULE, "security_rules")
        sys.modules["security_rules"] = rules
        return load_module(SECURITY_CHECK_MODULE, "security_static_check")

    def test_the_shared_credential_name_classifier_is_the_one_this_scan_uses(self) -> None:
        rules = load_module(SECURITY_RULE_MODULE, "security_rules")
        self.assertTrue(callable(getattr(rules, "is_credential_name", None)))
        source = SECURITY_CHECK_MODULE.read_text(encoding="utf-8")
        self.assertIn("security_rules.is_credential_name(", source)

    def test_an_unsafe_display_form_is_reported_and_the_safe_presence_form_is_not(self) -> None:
        module = self.check_module()
        self.assertTrue(module.credential_display_findings(UNSAFE_DISPLAY))
        self.assertEqual([], module.credential_display_findings(SAFE_PRESENCE))

    def test_the_reported_forms_stay_the_enumerated_ones(self) -> None:
        module = self.check_module()
        reported = (
            'echo "$API_TOKEN"',
            'printf %s "${GITHUB_TOKEN}"',
            'DUMMY=1 echo "$API_TOKEN"',
            'if true; then echo "$DB_PASSWORD"; fi',
            'cat /etc/hosts && logger "${AWS_SECRET_ACCESS_KEY}"',
            'echo "${API_TOKEN:+$OTHER}"',
        )
        for line in reported:
            with self.subTest(line=line):
                self.assertTrue(module.credential_display_findings(line + "\n"), line)
        allowed = (
            'echo "the token is configured"',
            "echo '$API_TOKEN'",
            'echo "$SORT_KEY"',
            'echo "${#API_TOKEN}"',
            '# echo "$API_TOKEN"',
            'curl -H "x-token: $API_TOKEN" https://api.example.invalid',
            'echo "$PATH" # $API_TOKEN',
        )
        for line in allowed:
            with self.subTest(line=line):
                self.assertEqual([], module.credential_display_findings(line + "\n"), line)

    def test_a_declared_exemption_clears_the_same_unsafe_line(self) -> None:
        module = self.check_module()
        marker = f"# {module.CREDENTIAL_DISPLAY_EXEMPTION}\n"
        self.assertEqual([], module.credential_display_findings(marker + UNSAFE_DISPLAY))
        self.assertTrue(module.credential_display_findings(UNSAFE_DISPLAY))

    def test_an_exemption_does_not_clear_a_later_line_in_the_same_file(self) -> None:
        module = self.check_module()
        marker = f"# {module.CREDENTIAL_DISPLAY_EXEMPTION}\n"
        text = marker + UNSAFE_DISPLAY + "echo ok\n" + UNSAFE_DISPLAY
        findings = module.credential_display_findings(text)
        self.assertEqual(1, len(findings), findings)
        self.assertIn("line 4", findings[0])

    def test_an_expanded_here_document_body_is_read_as_what_the_command_shows(self) -> None:
        module = self.check_module()
        expanded = "cat <<EOF\n$API_TOKEN\nEOF\n"
        self.assertTrue(module.credential_display_findings(expanded))
        self.assertIn("line 1", module.credential_display_findings(expanded)[0])
        quoted = "cat <<'EOF'\n$API_TOKEN\nEOF\n"
        self.assertEqual([], module.credential_display_findings(quoted))

    def test_a_quoted_here_document_delimiter_keeps_its_literal_body_literal(self) -> None:
        module = self.check_module()
        # Reproduced under bash with a sentinel: each of these prints the text
        # rather than the value, so reporting them would break real scripts.
        for text in (
            "cat <<'EOF'\necho \"$API_TOKEN\"\nEOF\n",
            'cat <<"EOF"\necho "$API_TOKEN"\nEOF\n',
            'cat <<\\EOF\necho "$API_TOKEN"\nEOF\n',
        ):
            with self.subTest(text=text):
                self.assertEqual([], module.credential_display_findings(text))

    def test_an_escaped_expansion_character_prints_the_name_not_the_value(self) -> None:
        module = self.check_module()
        self.assertEqual(
            [],
            module.credential_display_findings(
                'echo "Please export \\$API_TOKEN before running"\n'
            ),
        )
        self.assertEqual(
            [],
            module.credential_display_findings("cat <<EOF\nexport \\$API_TOKEN\nEOF\n"),
        )

    def test_a_here_document_does_not_shift_the_lines_reported_after_it(self) -> None:
        module = self.check_module()
        findings = module.credential_display_findings(
            'cat <<EOF\na\nb\nEOF\necho "$API_TOKEN"\n'
        )
        self.assertEqual(1, len(findings), findings)
        self.assertIn("line 5", findings[0])
        # An unterminated here-document must still reach the end of the file.
        self.assertTrue(module.credential_display_findings("cat <<EOF\n$API_TOKEN\n"))

    def test_quoting_state_decides_what_the_shell_will_not_expand(self) -> None:
        module = self.check_module()
        # An apostrophe and a `#` inside double quotes are ordinary characters,
        # so neither hides the expansion that follows it.
        for line in ('echo "can\'t show $API_TOKEN" \'x\'', 'echo "pre #$API_TOKEN"'):
            with self.subTest(line=line):
                self.assertTrue(module.credential_display_findings(line + "\n"), line)

    def test_a_scanned_shell_file_fails_and_an_exempt_one_with_the_same_line_passes(self) -> None:
        module = self.check_module()
        for exempt in (False, True):
            with self.subTest(exempt=exempt), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                script = repo / "tools/deploy.sh"
                script.parent.mkdir(parents=True)
                prefix = f"# {module.CREDENTIAL_DISPLAY_EXEMPTION}\n" if exempt else ""
                script.write_text(f"#!/bin/sh\n{prefix}{UNSAFE_DISPLAY}", encoding="utf-8")
                module.ROOT = repo
                result = module.main([])
                self.assertEqual(0 if exempt else 1, result)

    def test_a_python_file_that_reads_a_credential_is_not_scanned_by_this_rule(self) -> None:
        module = self.check_module()
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            source = repo / "app/client.py"
            source.parent.mkdir(parents=True)
            source.write_text(
                "import os\n\n"
                'TOKEN = os.environ["API_TOKEN"]\n'
                'print(f"using {TOKEN}")\n',
                encoding="utf-8",
            )
            module.ROOT = repo
            self.assertEqual(0, module.main([]))

    def test_a_changed_shell_file_outside_the_workflow_directories_selects_the_scan(self) -> None:
        dependency = load_module(PLAN_COMMAND_MODULES[1], "plan_validation_commands")
        sys.modules["plan_validation_commands"] = dependency
        module = load_module(VALIDATE_CHANGE_MODULES[1], "template_validate_changes_security")
        module.existing = lambda path: True
        expected = [
            "python3",
            ".project-agent-workflow/scripts/security-static-check.py",
            "--changed",
        ]
        for path in ("tools/deploy.sh", "scripts/release.sh", "bin/run.bash"):
            for mode in ("staged", "all"):
                with self.subTest(path=path, mode=mode):
                    # The selection is asserted, not executed. The shipped
                    # allowlist still refuses `sh -n` for a shell path outside
                    # the roots it enumerates, which is a separate defect this
                    # plan does not own.
                    self.assertIn(expected, module.select_commands([path], mode))
        self.assertNotIn(expected, module.select_commands(["README.md"], "all"))

    def test_the_generated_workflow_scans_changed_files_against_the_merge_base(self) -> None:
        workflow = (ROOT / "template/.github/workflows/project-agent-workflow.yml").read_text(
            encoding="utf-8"
        )
        for marker in (
            "BASE_SHA: ${{ github.event.pull_request.base.sha }}",
            'CHECK=.project-agent-workflow/scripts/security-static-check.py',
            'python3 "$CHECK" --base "$BASE_SHA"',
            'python3 "$CHECK" --base "$BEFORE_SHA"',
        ):
            self.assertIn(marker, workflow)

    def test_the_base_scope_reads_the_range_rather_than_the_working_tree(self) -> None:
        module = self.check_module()
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
            commit = [
                "git",
                "-c",
                "user.name=Validation Test",
                "-c",
                "user.email=validation@example.invalid",
                "commit",
                "-qm",
            ]
            (repo / "start.sh").write_text("#!/bin/sh\necho start\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run([*commit, "initial"], cwd=repo, check=True)
            base = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=repo,
                check=True,
                text=True,
                stdout=subprocess.PIPE,
            ).stdout.strip()
            script = repo / "tools/deploy.sh"
            script.parent.mkdir(parents=True)
            script.write_text(f"#!/bin/sh\n{UNSAFE_DISPLAY}", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run([*commit, "add deploy"], cwd=repo, check=True)
            module.ROOT = repo

            self.assertEqual([script], module.iter_files("changed", base))
            # Nothing is staged or unstaged, so the local scope sees nothing.
            self.assertEqual([], module.iter_files("changed"))
            self.assertEqual(1, module.main(["--base", base]))
            self.assertEqual(0, module.main(["--changed"]))

    def test_both_security_specifications_name_the_safe_presence_form(self) -> None:
        for path in (
            ROOT / "docs/agent/SPEC_SECURITY.md",
            ROOT / "template/.project-agent-workflow/docs/agent/SPEC_SECURITY.md",
        ):
            with self.subTest(path=path):
                text = path.read_text(encoding="utf-8")
                self.assertIn('${API_TOKEN:+set}', text)
                self.assertIn("default operator", text)


class SecurityStaticCheckTest(CredentialDisplayCases, unittest.TestCase):
    def test_changed_scope_fails_when_git_query_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            result = subprocess.run(
                [sys.executable, "-B", str(SECURITY_CHECK_MODULE), "--changed"],
                cwd=repo,
                env={**os.environ, "GIT_DIR": str(repo / "missing-git-dir")},
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("static security check failed: Git query failed", result.stderr)

    def test_changed_and_managed_scopes_exclude_unchanged_project_fixtures(self) -> None:
        rules = load_module(SECURITY_RULE_MODULE, "security_rules")
        sys.modules["security_rules"] = rules
        module = load_module(SECURITY_CHECK_MODULE, "security_static_check")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            fixture = repo / "tests/security-fixture.md"
            fixture.parent.mkdir(parents=True)
            fixture.write_text("curl https://example.invalid/install " + "|" + " sh\n", encoding="utf-8")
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
            managed = repo / ".project-agent-workflow/docs/new.md"
            managed.parent.mkdir(parents=True)
            managed.write_text("managed workflow change\n", encoding="utf-8")
            module.ROOT = repo

            self.assertEqual(module.iter_files("changed"), [managed])
            self.assertEqual(module.iter_files("managed"), [managed])
            self.assertIn(fixture, module.iter_files("repository"))
            fixture.write_text(
                "curl https://example.invalid/install " + "|" + " sh\nchanged fixture\n",
                encoding="utf-8",
            )
            self.assertIn(fixture, module.iter_files("changed"))


class LegacyExternalServiceMigrationTest(unittest.TestCase):
    def test_ambiguous_credential_description_is_preserved_for_review(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            policy = repo / "docs/agent/external-services.yaml"
            policy.parent.mkdir(parents=True)
            policy.write_text(
                "external_services:\n  mcp:\n    credential_env: provider-specific credentials\n",
                encoding="utf-8",
            )
            (repo / ".copier-answers.yml").write_text(
                "skillspector_mode: disabled\n",
                encoding="utf-8",
            )
            before = policy.read_text(encoding="utf-8")
            result = subprocess.run(
                ["python3", str(LEGACY_MIGRATOR)],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )

            self.assertEqual(result.returncode, 1)
            self.assertIn("cannot be represented as one environment-variable reference", result.stderr)
            self.assertEqual(policy.read_text(encoding="utf-8"), before)


if __name__ == "__main__":
    unittest.main()
