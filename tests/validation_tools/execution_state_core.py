"""Execution-state core consumer tests.

Relocated from tests/test-plan-execution-state.py in stage D-5R B2
(DESIGN-stageD5-revised.md §1.6): these classes exercise the retained
execution-state core through its surviving consumers (necessity
execution, specification-alias history), so their coverage lives with
the validation-tools suite that outlives the dedicated
plan-execution-state CI job. The fixture builders they share with the
retiring suite are imported from it until that suite retires. Stage
D-5R B5 made the core the standalone driver (the wrapper retired) and
pinned the era bytes the fixtures still need under
tests/fixtures/execution-state-era/.
"""

from __future__ import annotations

from contextlib import ExitStack, chdir
import ast
import hashlib
import fcntl
import importlib.util
import json
import os
import re
import shutil
import select
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import time
import zlib
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

# ROOT is derived from this file rather than imported from .support so the
# module also loads by file location (maintenance subprocesses and hook
# fixtures load it through spec_from_file_location, where a relative import
# has no package context).
ROOT = Path(__file__).resolve().parents[2]

# The deferred cross-suite imports below (validation_tools.*) assume the
# tests directory is importable, which the aggregate entrypoint's own
# directory used to guarantee. Since stage D-5R B6 retired that
# entrypoint, standalone runs of this file (the installed-scripts
# subprocesses) must establish the same context themselves
# (B5 follow-through round 9, Amendment 20).
_TESTS_DIRECTORY = str(ROOT / "tests")
if _TESTS_DIRECTORY not in sys.path:
    sys.path.insert(0, _TESTS_DIRECTORY)


# Stage D-5R B5 (#136): the core is the standalone necessity-state CLI
# since the wrapper retired, so the live driver is the core itself.
# Installed trees are era trees and keep their wrapper driver.
STATE_SCRIPT = ROOT / "scripts/execution-state-core.py"
# The installed-scripts variant is selected by the entrypoint argument,
# mirroring tests/test-plan-execution-state.py. Nothing is removed from
# sys.argv here: the borrowed suite module parses the same argument itself.
INSTALLED_SCRIPTS = None
if "--installed-scripts" in sys.argv:
    _installed_argument = sys.argv.index("--installed-scripts")
    INSTALLED_SCRIPTS = Path(sys.argv[_installed_argument + 1])
    if not INSTALLED_SCRIPTS.is_absolute() or not INSTALLED_SCRIPTS.is_dir():
        raise ValueError("installed fixture scripts must be an existing absolute directory")
    STATE_SCRIPT = INSTALLED_SCRIPTS / "plan-execution-state.py"
# Era bytes pinned for the fixtures (DESIGN-stageD5-revised.md
# Amendment 8, Q5): the managed toolset and the scaffolding pair.
ERA_FIXTURES = ROOT / "tests/fixtures/execution-state-era"
ERA_MANAGED = ERA_FIXTURES / "managed"
ERA_ROOT_MANAGED = ERA_FIXTURES / "root-managed"
ERA_SCAFFOLDING = ERA_FIXTURES / "scaffolding"
SCENARIOS = ROOT / "tests/fixtures/orchestration/plan-restructuring-scenarios.json"
HOLDOUT = ROOT / "tests/fixtures/orchestration/plan-restructuring-holdout.json"
SEQUENCING_SCENARIOS = ROOT / "tests/fixtures/orchestration/review-sequencing-scenarios.json"
SEQUENCING_HOLDOUT = ROOT / "tests/fixtures/orchestration/review-sequencing-holdout.json"
DIAGNOSIS_SCENARIOS = ROOT / "tests/fixtures/orchestration/failure-diagnosis-scenarios.json"


def load_state_module(script=STATE_SCRIPT):
    name = "plan_execution_state" if script == STATE_SCRIPT else "fixture_plan_execution_state"
    spec = importlib.util.spec_from_file_location(name, script)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load plan execution state module")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    with mock.patch.object(sys, "dont_write_bytecode", True):
        spec.loader.exec_module(module)
    return module


STATE_MODULE = load_state_module()


def load_parallel_plan_module(script: Path) -> ModuleType:
    # Mirror of the era wrapper's loader (same module name and sibling
    # semantics): since B5 the retained core no longer exposes the
    # wrapper's load_parallel_plan_module, so consumers that need the
    # group authority load the fixture's installed era pin directly
    # (stage D-5R round 7, Amendment 18).
    spec = importlib.util.spec_from_file_location("plan_execution_state_group", script)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load the parallel plan group authority")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    with mock.patch.object(sys, "dont_write_bytecode", True):
        spec.loader.exec_module(module)
    return module
PLAN_STANDING_WORDS = "4回目のレビューまで、この計画の続行を承認する。"


def digest(value: str | bytes) -> str:
    data = value.encode() if isinstance(value, str) else value
    return "sha256:" + hashlib.sha256(data).hexdigest()


def canonical_digest(value: object) -> str:
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")))


def verdict_message(severities: list[str] | None = None) -> str:
    stated = ",".join(severities or []) or "none"
    return f"REVIEW-VERDICT: {stated}\nFindings follow.\n"


def _load_suite_class(name: str):
    # Stage D-5R B6 (#136, Amendment 16): the live suite file retired
    # with its CI lane; the borrowed scaffolding is loaded from the
    # pinned era bytes under tests/fixtures/execution-state-era/
    # scaffolding/. The module is still presented under its original
    # tests/ path, so every path the suite derives from __file__
    # resolves exactly as it did for the live file.
    suite_path = ROOT / "tests/test-plan-execution-state.py"
    pin_path = (ERA_SCAFFOLDING / "test-plan-execution-state.py")
    source = pin_path.read_text(encoding="utf-8")
    # Stage D-5R B5 (#136): the borrowed setUp scaffolding builds a
    # legacy-era state, so its driver is the pinned era wrapper under
    # tests/fixtures/execution-state-era/scaffolding/; the suite file's
    # own default names the retired live wrapper. Only that one
    # assignment line is rewritten, in memory, before the module runs.
    live_line = 'STATE_SCRIPT = ROOT / "scripts/plan-execution-state.py"'
    era_line = ('STATE_SCRIPT = ROOT / "tests/fixtures/execution-state-era/'
                'scaffolding/plan-execution-state.py"')
    if live_line not in source:
        raise RuntimeError("borrowed suite driver line not found")
    source = source.replace(live_line, era_line, 1)
    module = ModuleType("plan_execution_state_suite")
    module.__file__ = str(suite_path)
    sys.modules[module.__name__] = module
    with mock.patch.object(sys, "dont_write_bytecode", True):
        exec(compile(source, str(suite_path), "exec"), module.__dict__)
    return getattr(module, name)


PlanExecutionStateTest = _load_suite_class("PlanExecutionStateTest")


def _load_restructure_fixtures(name: str):
    # Stage D-5R B6 (#136, Amendment 16): the live restructure suite
    # retired with its CI lane; the fixture builder is loaded from the
    # pinned era bytes, presented under its original tests/ path so
    # its __file__-derived paths resolve as they did for the live
    # file. Its SCRIPT global names the retired live restructure
    # tool; following the PES suite's own fallback pattern, it
    # repoints to the pinned era tool when the live file is absent.
    spec = importlib.util.spec_from_file_location(
        name, ERA_SCAFFOLDING / "test-plan-restructure.py")
    module = importlib.util.module_from_spec(spec)
    module.__file__ = str(ROOT / "tests/test-plan-restructure.py")
    spec.loader.exec_module(module)
    if not module.SCRIPT.is_file():
        module.SCRIPT = ERA_ROOT_MANAGED / "restructure-plan.py"
    return module


def _adopt_installed_scripts(installed: Path) -> None:
    """Adopt an entrypoint-parsed --installed-scripts selection.

    The pinned suite module consumes the argument before this module
    is loaded, so the selection is handed over explicitly and
    propagated to the borrowed suite module.
    """
    global INSTALLED_SCRIPTS, STATE_SCRIPT, STATE_MODULE
    INSTALLED_SCRIPTS = installed
    STATE_SCRIPT = installed / "plan-execution-state.py"
    # Both loaders bind script=STATE_SCRIPT as a default argument at
    # definition time, so the adopted selection must be passed explicitly;
    # a no-argument call would still load the root implementation.
    STATE_MODULE = load_state_module(STATE_SCRIPT)
    suite = sys.modules.get("plan_execution_state_suite")
    if suite is not None:
        suite.INSTALLED_SCRIPTS = installed
        suite.STATE_SCRIPT = STATE_SCRIPT
        suite.STATE_MODULE = suite.load_state_module(suite.STATE_SCRIPT)


class NecessityExecutionTest(unittest.TestCase):
    """Disposable offline receipts exercise admission; they prove no service invocation."""

    def setUp(self):
        self.f = PlanExecutionStateTest()
        self.f.setUp()
        self.repo, self.base = self.f.repo, self.f.base
        self.state = self.base / "necessity.json"
        self.lifecycle = self.base / "necessity-lifecycle.json"
        self.run_id = "necessity-fixture"
        self.driver = STATE_SCRIPT
        self.serial = 0
        # Admission now requires the repository's execution control
        # record: register the fixture repository under its own
        # numeric identity before any execution starts, and remove
        # the record again when the test ends.
        self.repository_id = 3_000_000_000 + zlib.crc32(str(self.base).encode("utf-8")) % 100_000_000
        # Era-pinned installed trees keep the era driver, which has
        # no control record and needs none: its admission predates
        # the registration. Only a driver that knows the record stem
        # registers the fixture repository here.
        if hasattr(STATE_MODULE, "control_record_stem"):
            stem = STATE_MODULE.control_record_stem(f"example.invalid/{self.repository_id}")
            self.addCleanup(stem.with_suffix(".json").unlink, missing_ok=True)
            self.addCleanup(stem.with_suffix(".lock").unlink, missing_ok=True)
            self.cli("execution-control-init",
                     "--repository-id", str(self.repository_id),
                     "--repository-full-name", "necessity/fixture",
                     "--repository-host", "example.invalid",
                     "--basis", "validation fixture registration")

    def tearDown(self):
        self.f.tearDown()

    def cli(self, *arguments, check=True, timeout=None, env=None):
        result = subprocess.run([sys.executable, str(self.driver), *map(str, arguments)],
                                cwd=self.repo, text=True, capture_output=True, timeout=timeout, env=env)
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result














    def setup_policy(self, *, generated=False, owner=True, adopted=True, validation=None, single=False):
        self.f.child_plan.write_text(self.f.child_plan.read_text().replace("status: in_progress", "status: deferred"))
        (self.repo / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n001\tdocs/plan/active/001-test.md\tin_progress\n"
            "002\tdocs/plan/active/002-child.md\tdeferred\n")
        self.f.child_plan.write_text(self.f.child_plan.read_text().replace(
            "context_files:\n  - AGENTS.md\n", "context_files:\n  - AGENTS.md\n  -  docs/plan/active/001-test.md\n"))
        if single:
            self.f.child_plan.unlink()
            (self.repo / "docs/plan/plan.md").write_text(
                "# Active Plan\n\nid\tpath\tstatus\n001\tdocs/plan/active/001-test.md\tin_progress\n")
        self.f.plan.write_text(self.f.plan.read_text().replace("validation:\n", "focused_validation:\n  - true\nvalidation:\n"))
        self.validation_commands = validation or ["true", "git diff --check"]
        if validation:
            self.f.plan.write_text(self.f.plan.read_text().replace("validation:\n  - true\n  - git diff --check\n",
                "validation:\n" + "".join("  - " + command + "\n" for command in validation)))
        self.f.plan.write_text(self.f.plan.read_text() + "\n## Tasks\n\n- [ ] implement\n\n## Validation Notes\n\n")
        (self.repo / "docs/plan/checked.md").write_text("# Checked Plan Index\n\nid\tpath\n")
        (self.repo / ".git/info/exclude").write_text(".agent-logs/\n.agent-artifacts/\n")
        # Stage D-5R B5 (#136): the era group authority and lifecycle
        # transitions no longer exist in the live tree; the fixture's
        # era copies come from the pinned fixture bytes (Amendment 8,
        # Q5). Installed trees are era trees and supply their own.
        for name in ("parallel-plan-state.py",):
            destination = self.repo / "scripts" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2((INSTALLED_SCRIPTS or ERA_MANAGED) / name, destination)
        # The group adapter retired with the same machinery; group
        # member operations in the retained tests drive the pinned era
        # adapter rather than a live copy (Amendment 12).
        destination = self.repo / "scripts" / "run-parallel-plans.py"
        shutil.copy2((INSTALLED_SCRIPTS or ERA_ROOT_MANAGED) / "run-parallel-plans.py",
                     destination)
        for name in ("complete-plan.sh", "finalize-active-plan.sh"):
            destination = self.repo / "scripts" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(
                (INSTALLED_SCRIPTS or ERA_MANAGED) / name,
                destination,
            )
        # The core reads the reconstruction module's adopted bytes from
        # the fixture's own tree; the era copy is pinned scenery.
        shutil.copy2((INSTALLED_SCRIPTS or ERA_SCAFFOLDING) / "restructure-plan.py",
                     self.repo / "scripts/restructure-plan.py")
        (self.repo / "docs/plan/replanned.md").write_text("# Replanned Plan Index\n\nid\tpath\tcontract\n")
        for name in ("SPEC_JAPANESE_TECH_WRITING.md", "SPEC_USER_COMMUNICATION.md", "SPEC_PRESERVED_PLANS.md"):
            # Stage D-5R B3 (#136) renamed the root canonical spec to
            # SPEC_EXECUTION_STATE.md. The fixture's base plans declare
            # the current name while adopted era plans declare the era
            # spelling, and the era machinery resolves only the
            # SPEC_PLAN_WORKFLOW alias, so root fixtures install the
            # current canonical bytes under BOTH names (Amendment 12).
            # The generated side keeps its own preserved-plans name.
            source_name = (
                "SPEC_EXECUTION_STATE.md"
                if name == "SPEC_PRESERVED_PLANS.md" and not generated and not INSTALLED_SCRIPTS
                else name
            )
            destination = self.repo / "docs/agent" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            source_specs = (INSTALLED_SCRIPTS.parent / "docs/agent" if INSTALLED_SCRIPTS else
                            ROOT / "template/.project-agent-workflow/docs/agent" if generated else ROOT / "docs/agent")
            # Stage D-5R B5 (#136): the template's preserved-plans
            # specification retired in B4; the generated fixture's copy
            # is the pinned fixture bytes, as in MemberSnapshotsTest.
            # Stage D-5R B5 follow-through round 10 (#136, Amendment
            # 21): a fresh render carries neither spec name — the
            # template ships no execution-state spec either — so the
            # generated installed composition takes the current
            # canonical spec bytes from the root tree under the era
            # name, the root fixture's both-names arrangement above.
            spec_source = (ROOT / "tests/fixtures/member-snapshots/SPEC_PRESERVED_PLANS.md"
                           if generated and not INSTALLED_SCRIPTS and name == "SPEC_PRESERVED_PLANS.md"
                           else ROOT / "docs/agent/SPEC_EXECUTION_STATE.md"
                           if generated and INSTALLED_SCRIPTS and name == "SPEC_PRESERVED_PLANS.md"
                           else source_specs / source_name)
            shutil.copy2(spec_source, destination)
            if generated:
                managed_spec = self.repo / ".project-agent-workflow/docs/agent" / name
                managed_spec.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(spec_source, managed_spec)
            elif name == "SPEC_PRESERVED_PLANS.md" and not INSTALLED_SCRIPTS:
                shutil.copy2(spec_source,
                             self.repo / "docs/agent" / "SPEC_EXECUTION_STATE.md")
        if generated:
            prefix = ".project-agent-workflow/scripts/"
            shutil.copytree(INSTALLED_SCRIPTS or ROOT / "template" / prefix,
                            self.repo / prefix, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            # Stage D-5R B5 follow-through round 11 (#136, Amendment
            # 22): an installed era tree carries the wrapper beside its
            # core, and the wrapper is that tree's CLI entry point —
            # the era core's own parser exposes only the review
            # commands, so driving the copied core rejects init. Drive
            # the copied wrapper when the copied tree carries one, as
            # the era fixture did; the current template carries no
            # wrapper and its core remains the driver.
            wrapper = self.repo / prefix / "plan-execution-state.py"
            self.driver = wrapper if wrapper.is_file() else self.repo / prefix / "execution-state-core.py"
            if not INSTALLED_SCRIPTS:
                # Stage D-5R B5 (#136): the template's plan machinery
                # retired in B4, so the generated fixture's era toolset
                # (transitions, plan library, group authority) is the
                # pinned fixture set, installed over the surviving
                # template scripts the copytree brought.
                for name in ("complete-plan.sh", "finalize-active-plan.sh", "lint-plan-docs.py",
                             "planlib.py", "parallel-plan-state.py", "run-parallel-plans.py"):
                    shutil.copy2(ERA_MANAGED / name, self.repo / prefix / name)
                shutil.copy2(ERA_SCAFFOLDING / "restructure-plan.py", self.repo / prefix / "restructure-plan.py")
                shared_planlib = self.repo / "template/.project-agent-workflow/scripts/planlib.py"
                shared_planlib.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ERA_MANAGED / "planlib.py", shared_planlib)
            if INSTALLED_SCRIPTS:
                shutil.copytree(source_specs, self.repo / ".project-agent-workflow/docs/agent", dirs_exist_ok=True)
                shutil.copy2(INSTALLED_SCRIPTS.parent.parent / "docs/agent/PROJECT_POLICY.md",
                             self.repo / "docs/agent/PROJECT_POLICY.md")
            routing = self.repo / ".project-agent-workflow/docs/agent/spec-index.yaml"
            routing.parent.mkdir(parents=True, exist_ok=True)
            if INSTALLED_SCRIPTS:
                shutil.copy2(INSTALLED_SCRIPTS.parent / "docs/agent/spec-index.yaml", routing)
            else:
                # Stage D-5R B5 (#136, Amendment 4 addendum 4): the
                # generated fixture owns a minimal routing index naming
                # only the specifications it installs; the root index
                # names the root engine specification, which a
                # generated fixture does not carry.
                routing.write_text(
                    "version: 1\n"
                    "\n"
                    "default_reads:\n"
                    "  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md\n"
                    "  - docs/agent/SPEC_USER_COMMUNICATION.md\n"
                    "\n"
                    "task_types:\n"
                    "  planning_docs:\n"
                    "    required:\n"
                    "      - docs/agent/SPEC_PRESERVED_PLANS.md\n",
                    encoding="utf-8")
            spec = importlib.util.spec_from_file_location("necessity_fixture_planlib", self.driver.with_name("planlib.py"))
            self.generated_planlib = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = self.generated_planlib
            with chdir(self.repo), mock.patch.object(sys, "dont_write_bytecode", True):
                spec.loader.exec_module(self.generated_planlib)
            for fixture_plan in (self.f.plan, self.f.child_plan):
                if not fixture_plan.exists():
                    continue
                text = fixture_plan.read_text().replace(
                    "task_types:\n  - template_workflow\n", "task_types:\n  - planning_docs\n")
                task_types = self.generated_planlib.parse_manifest_text(text)["task_types"]
                required = sorted({"AGENTS.md", *self.generated_planlib.required_specs_for(task_types, routing)})
                fixture_plan.write_text(text.replace("required_specs:\n  - AGENTS.md\n",
                    "required_specs:\n" + "".join("  - " + path + "\n" for path in required)))
        else:
            for relative, physical in STATE_MODULE.necessity_control_paths(self.repo):
                destination = self.repo / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative if relative.endswith("spec-index.yaml") else physical, destination)
            if not INSTALLED_SCRIPTS:
                # The repair controller authenticates the adopted
                # wrapper at the adoption pin; the live control paths
                # no longer publish one (the core is the driver since
                # B5), so the fixture publishes the pinned era wrapper
                # beside the live core (Amendment 12).
                shutil.copy2(ERA_ROOT_MANAGED / "plan-execution-state.py",
                             self.repo / "scripts/plan-execution-state.py")
                # Stage D-5R B5 follow-through round 3 (#136, Amendment
                # 12): the live routing index now names the renamed
                # SPEC_EXECUTION_STATE.md, while the era machinery and
                # the borrowed successor manifests route planning work
                # to SPEC_PRESERVED_PLANS.md. The root fixture is
                # era-shaped, so its routing index is the pinned era
                # index (the last index routing the era name).
                shutil.copy2(ERA_FIXTURES / "spec-index.yaml",
                             self.repo / "docs/agent/spec-index.yaml")
            for relative in ("scripts/project_workflow/plan_authoring.py",):
                shutil.copy2(ROOT / relative, self.repo / relative)
            # Stage D-5R B5 (#136, Amendment 4 addendum 2): the root
            # fixture's managed toolset is the pinned era set; the
            # acceptance flow executes these transitions from the
            # fixture's managed scripts directory.
            managed_scripts = self.repo / ".project-agent-workflow/scripts"
            managed_scripts.mkdir(parents=True, exist_ok=True)
            for name in ("complete-plan.sh", "finalize-active-plan.sh", "lint-plan-docs.py",
                         "planlib.py", "parallel-plan-state.py"):
                shutil.copy2((INSTALLED_SCRIPTS or ERA_MANAGED) / name, managed_scripts / name)
            # The era lint imports the validation-command table from
            # its own directory; that module survives, so the managed
            # copy is the live template one.
            shutil.copy2((INSTALLED_SCRIPTS or ROOT / "template/.project-agent-workflow/scripts")
                         / "plan_validation_commands.py", managed_scripts / "plan_validation_commands.py")
            # The file-edit startup gate binds the group authority's
            # sibling worktree manager as a published dependency; the
            # manager survives, so the managed copy is the live
            # template one, as with the validation-command table above.
            shutil.copy2((INSTALLED_SCRIPTS or ROOT / "template/.project-agent-workflow/scripts")
                         / "manage-task-worktrees.py", managed_scripts / "manage-task-worktrees.py")
            if not INSTALLED_SCRIPTS:
                # Stage D-5R B5 follow-through (#136, Amendment 10): the
                # era root completion chain is the root transitions, not
                # the generated ones — the root scripts never invoked
                # the generated manifest lint, whose allowlist rejects
                # the suite's era fixture plans. Install the pinned
                # root transitions at the fixture's scripts/ (replacing
                # the generated pins the common install placed there),
                # plus the era plan library at the canonical path the
                # root transitions read it from.
                for name in ("complete-plan.sh", "finalize-active-plan.sh"):
                    shutil.copy2(ERA_ROOT_MANAGED / name, self.repo / "scripts" / name)
                shared_planlib = self.repo / "template/.project-agent-workflow/scripts/planlib.py"
                shared_planlib.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ERA_MANAGED / "planlib.py", shared_planlib)
            # The era lint reads the routing index from the managed
            # docs path; the fixture's routing is the root index the
            # control copy installed, mirrored there.
            managed_routing = self.repo / ".project-agent-workflow/docs/agent/spec-index.yaml"
            managed_routing.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.repo / "docs/agent/spec-index.yaml", managed_routing)
            # The fixture plans must declare the routed specifications
            # the lint requires, as the generated branch already does:
            # expand each plan's required_specs from the fixture's own
            # routing, using the era plan library's routing contract.
            planlib_spec = importlib.util.spec_from_file_location(
                "necessity_root_fixture_planlib", (INSTALLED_SCRIPTS or ERA_MANAGED) / "planlib.py")
            routing_planlib = importlib.util.module_from_spec(planlib_spec)
            sys.modules[planlib_spec.name] = routing_planlib
            with mock.patch.object(sys, "dont_write_bytecode", True):
                planlib_spec.loader.exec_module(routing_planlib)
            for fixture_plan in (self.f.plan, self.f.child_plan):
                if not fixture_plan.exists():
                    continue
                text = fixture_plan.read_text()
                task_types = routing_planlib.parse_manifest_text(text)["task_types"]
                required = sorted({"AGENTS.md", *routing_planlib.required_specs_for(
                    task_types, self.repo / "docs/agent/spec-index.yaml")})
                fixture_plan.write_text(text.replace("required_specs:\n  - AGENTS.md\n",
                    "required_specs:\n" + "".join("  - " + path + "\n" for path in required)))
        policy_source = (INSTALLED_SCRIPTS.parent.parent / "docs/agent/delegation-policy.json"
                         if INSTALLED_SCRIPTS else ROOT / "template/docs/agent/delegation-policy.json.jinja")
        self.policy = json.loads(policy_source.read_text())
        if INSTALLED_SCRIPTS is not None:
            # The installed composition drives the pinned era core, whose
            # policy contract is the necessity-1 shape alone. The seed
            # advances to necessity-2 at adoption; the installed fixture
            # pins the necessity-1 shape explicitly instead of inheriting
            # the seed, as the trial fixture's v1 policy does.
            self.policy["schema_version"] = 1
            self.policy["policy_version"] = "necessity-1"
            self.policy.pop("write_delegation", None)
        if owner:
            self.policy.update(owner_instruction="Use necessary independent review and correction without repetition ceilings in this offline fixture only.",
                               owner_source="offline test instruction; not operational adoption")
        self.policy_file = self.repo / "docs/agent/delegation-policy.json"
        self.policy_file.parent.mkdir(parents=True, exist_ok=True)
        self.policy_file.write_text(json.dumps(self.policy))
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Offline controller"], cwd=self.repo, check=True)
        control = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        if adopted:
            self.policy["controller_adoption_commit"] = control
            self.policy_file.write_text(json.dumps(self.policy))
            subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "Offline adoption"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()

    def initialize(self, *, check=True):
        return self.cli("init", self.state, "--run-id", self.run_id, "--plan", "docs/plan/active/001-test.md",
                        "--plan-digest", digest(self.f.plan.read_bytes()), "--source-head", self.source,
                        "--primary-invariant-digest", digest("one invariant"), "--lifecycle-state", self.lifecycle,
                        "--implementation-mode", "parent_direct", "--reviewer-registry", self.f.registry,
                        "--execution-policy", "docs/agent/delegation-policy.json",
                        "--execution-policy-commit", self.source, check=check)

    def snapshot(self):
        with chdir(self.repo):
            return STATE_MODULE.read_state(self.state)

    def file(self, label, value):
        path = self.base / (label + ".json")
        path.write_text(json.dumps(value))
        path.chmod(0o600)
        return path

    def record(self, kind, evidence=None, *, check=True):
        self.serial += 1
        arguments = ["record", self.state, "--run-id", self.run_id, "--event-id", f"event-{self.serial}",
                     "--event-type", kind, "--implementation-mode", "parent_direct", "--lifecycle-state", self.lifecycle]
        if evidence is not None:
            option = ("--validation-report" if kind in {"focused_validation", "authoritative_validation"}
                      else "--diagnosis-evidence-file" if kind == "failure_diagnosis"
                      else "--repair-evidence-file" if kind == "repair_classification" else "--continuation-evidence")
            arguments += [option, self.file(f"evidence-{self.serial}", evidence)]
        return self.cli(*arguments, check=check)

    def target(self):
        return digest(subprocess.check_output(["git", "diff", "--binary", "--full-index", self.source,
                                               "--", "allowed.txt"], cwd=self.repo))

    def route(self):
        state = self.snapshot()
        packet = STATE_MODULE.canonical_digest(STATE_MODULE.review_route_probe_packet(state))
        manifest = self.f.resource_manifest(self.run_id + "-route", session=self.run_id + "-route", review_packet_digest=packet)
        resources = json.loads(manifest.read_text())["resource_observations"]
        self.cli("review-route-check", self.state, "--run-id", self.run_id, "--event-id", "route",
                 "--probe-manifest", manifest, "--inheritance-evidence-digest", resources["evidence_digests"]["codex_hooks"])

    def assess(self, action="review", *, label=None, long=False, check=True):
        state = self.snapshot()
        work = state["current_work"]
        basis = work["failure"] or work["review"] or work["assessment"]
        label = label or f"observation-{self.serial}"
        evidence = {"basis_event_digest": basis["event_digest"] if basis else state["genesis_digest"],
                    "cause": "C" * 390 if long else "Observed retained cause " + label,
                    "strategy": "S" * 390 if long else "Inspect and resolve " + label,
                    "risk_evidence_digest": digest("risk:" + label), "progress_evidence_digest": digest("progress:" + label),
                    "next_action": action, "invariant_digest": state["primary_invariant_digest"],
                    "boundary_digest": canonical_digest({"plan": state["plan_digest"],
                        "policy": state["execution_policy"]["digest"], "invariant": state["primary_invariant_digest"]})}
        return self.record("continuation_assessed", evidence, check=check)

    def reserve_review(self):
        state = self.snapshot()
        target = self.target()
        identity = canonical_digest({"implementation_mode": "parent_direct", "source_head": self.source,
                                     "admitted_diff_digest": target})
        with chdir(self.repo):
            specifications = STATE_MODULE.applicable_specification_digests(state)
        preflight = self.file(f"preflight-{self.serial}", {"schema_version": 1, "plan_digest": state["plan_digest"],
            "review_target_digest": target, "review_identity_digest": identity,
            "applicable_specification_digests": specifications,
            "cases": [{"id": "target-boundary", "result": "passed", "evidence_digest": digest("observed preflight")}]})
        self.serial += 1
        self.cli("preflight", self.state, "--run-id", self.run_id, "--event-id", f"preflight-{self.serial}",
                 "--implementation-mode", "parent_direct", "--preflight-evidence", preflight, "--lifecycle-state", self.lifecycle)
        self.assess()
        state = self.snapshot()
        self.record("review_started", {"assessment_digest": state["current_work"]["assessment"]["event_digest"],
                                      "review_round": state["current_work"]["formal_reviews"] + 1})

    def receipt(self, findings=None, *, session=None):
        state = self.snapshot()
        round_value = state["current_work"]["formal_reviews"] + 1
        session = session or f"necessity-review-{round_value}"
        with chdir(self.repo):
            specifications = STATE_MODULE.applicable_specification_digests(state)
        packet = {"plan_digest": state["plan_digest"], "review_target_digest": self.target(),
                  "admitted_diff_digest": self.target(), "worker_receipt_digests": [],
                  "applicable_specification_digests": specifications,
                  "execution_genesis_digest": state["genesis_digest"],
                  "execution_policy_digest": state["execution_policy"]["digest"],
                  "review_reservation_digest": state["current_work"]["open_review"]["event_digest"]}
        packet_digest = canonical_digest(packet)
        manifest = self.f.resource_manifest(f"review-{self.serial}", session=session, review_packet_digest=packet_digest,
                                           final_message=verdict_message(findings))
        value = json.loads(manifest.read_text())
        value["plans"] = [state["plan_path"]]
        manifest.write_text(json.dumps(value))
        resources = json.loads(manifest.read_text())["resource_observations"]
        return self.file(f"receipt-{self.serial}", {"schema_version": 2, **packet, "packet_digest": packet_digest,
            "reviewer_session_digest": digest(session), "review_round": round_value,
            "inheritance_evidence": "observed", "inherited_turns": 0,
            "inheritance_evidence_digest": resources["evidence_digests"]["codex_hooks"]}), manifest

    def review(self, findings=None, *, session=None, check=True):
        self.reserve_review()
        receipt, manifest = self.receipt(findings, session=session)
        arguments = ["review", self.state, "--run-id", self.run_id, "--event-id", f"review-{self.serial}",
                     "--implementation-mode", "parent_direct", "--review-receipt", receipt,
                     "--review-resource-manifest", manifest, "--reviewer-registry", self.f.registry,
                     "--lifecycle-state", self.lifecycle, "--invariant-digest", self.snapshot()["primary_invariant_digest"]]
        for severity in findings or []:
            arguments += ["--finding-severity", severity]
        return self.cli(*arguments, check=check)

    def gate(self, operation="completion", *, check=False):
        return self.cli("check", self.state, "--run-id", self.run_id, "--operation", operation, check=check)

    def ready(self, *, generated=False, single=False):
        self.setup_policy(generated=generated, single=single)
        self.initialize()
        (self.repo / "allowed.txt").write_text("first product target\n")
        self.route()

    def candidate_acceptance_fixture(self, *, generated=False, source_filter_attributes=False):
        from types import SimpleNamespace
        from validation_tools.pr_review_intake import PrReviewIntakeTest, snapshot as pr_snapshot

        (self.repo / "checks.py").write_text("# Inert selected validation input, never executed by verification.\n")
        if source_filter_attributes:
            (self.repo / ".gitattributes").write_text("unselected.txt filter=acceptance_fixture\n")
            (self.repo / "unselected.txt").write_text("original unselected source\n")
        self.setup_policy(generated=generated, validation=["git diff --check"], single=True)
        self.f.plan.write_text(self.f.plan.read_text().replace(
            "focused_validation:\n  - true\n", "focused_validation:\n  - git diff --check\n"))
        public_head = self.commit("Declare real allowlisted validation for the disposable candidate")
        original = (self.repo / "allowed.txt").read_bytes()
        (self.repo / "allowed.txt").write_text("first product target\n")
        patch = subprocess.check_output(["git", "diff", "--binary", "--full-index", public_head,
                                         "--", "allowed.txt"], cwd=self.repo)
        (self.repo / "allowed.txt").write_bytes(original)
        intake = PrReviewIntakeTest()
        intake.setUp()
        self.addCleanup(intake.tearDown)
        observation = pr_snapshot()
        observation["pull_request"]["head"]["sha"] = public_head
        observation["ci"]["head_sha"] = public_head
        observation["ci"]["checks"][0]["head_sha"] = public_head
        observation["review_comments"][0].update(path="allowed.txt", line=1,
                                                body="Preserve the exact requested text change.")
        selected = intake.item(intake.ingest(observation))
        request = {
            "schema_version": 1, "repository": "example/project", "pr": 7,
            "item": selected["item"], "revision": selected["revision"],
            "head_sha": public_head, "target_digest": selected["target_digest"],
            "requirements": ["Change only allowed.txt to the first product target and preserve other bytes."],
            "read_scope": ["allowed.txt", "checks.py"], "write_scope": ["allowed.txt"],
            "validation_scope": ["checks.py"],
            "validation": [["python3", "-I", "-S", "-B", "checks.py"]], "timeout_seconds": 20,
        }
        request_digest = digest(json.dumps(request, sort_keys=True, separators=(",", ":")) + "\n")
        decisions = (
            f"- Bind advisory PR request {request_digest} and patch {digest(patch)}.\n"
            + "".join("- Candidate requirement: " + text + "\n" for text in request["requirements"])
        )
        text = self.f.plan.read_text()
        if "\n## Decisions\n" in text:
            text = text.replace("\n## Decisions\n", "\n## Decisions\n\n" + decisions, 1)
        else:
            text = text.replace("\n## Tasks\n", "\n## Decisions\n\n" + decisions + "\n## Tasks\n", 1)
        self.f.plan.write_text(text)
        self.source = self.commit("Bind exact disposable candidate requirements")
        self.initialize()
        (self.repo / "allowed.txt").write_text("first product target\n")
        self.route()
        self.review()
        self.accept_and_archive("docs/plan/active/001-test.md")
        # These are offline canonical fixtures, not operational service evidence.
        # Add inert remote identity only for the subsequent read-only bridge.
        subprocess.run(["git", "config", "remote.origin.url", "https://github.com/example/project.git"],
                       cwd=self.repo, check=True)
        public = self.base / "candidate-public-source"
        subprocess.run(["git", "worktree", "add", "--detach", str(public), public_head],
                       cwd=self.repo, check=True, capture_output=True)
        parent_scripts = INSTALLED_SCRIPTS or ROOT / "scripts"
        common = parent_scripts if parent_scripts.parent.name == ".project-agent-workflow" else parent_scripts / "project_workflow"
        spec = importlib.util.spec_from_file_location("candidate_bridge_repair_fixture", common / "pr_review_repair.py")
        repair = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = repair
        spec.loader.exec_module(repair)
        tool_root = parent_scripts.parent.parent if INSTALLED_SCRIPTS else ROOT
        support = repair._support(parent_scripts, tool_root=tool_root,
                                  manifest_path=self.base / "unused-parent-pin.json", manifest_digest=digest("fixture pin"))
        support.scripts = self.driver.parent
        args = SimpleNamespace(accepted_repository_root=self.repo, accepted_execution_state=self.state,
                               repository_root=public)
        candidate = {"candidate": {"changed_paths": ["allowed.txt"], "patch_digest": digest(patch)}}
        files = repair._source(support, public, request)
        output = self.base / "private-candidate-index"
        output.mkdir(mode=0o700)
        cli_scripts = parent_scripts
        if generated and not INSTALLED_SCRIPTS:
            shutil.copytree(ROOT / "template/.project-agent-workflow",
                            intake.generated / ".project-agent-workflow", dirs_exist_ok=True)
            shutil.copy2(self.repo / ".project-agent-workflow/docs/agent/spec-index.yaml",
                         intake.generated / ".project-agent-workflow/docs/agent/spec-index.yaml")
            subprocess.run(["git", "init", "-q", str(intake.generated)], check=True, capture_output=True)
            cli_scripts = intake.generated / ".project-agent-workflow/scripts"
        bootstrap = repair._load(cli_scripts / "pr-review-repair.py", "acceptance_bootstrap_fixture")
        _root, _content, manifest = bootstrap.inventory(cli_scripts)
        manifest_path = intake.base / "accepted-verifier-tools.json"
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        manifest_path.chmod(0o600)
        request_path = intake.base / "bound-request.json"
        request_path.write_bytes(support.intake.canonical(request))
        request_path.chmod(0o600)
        candidate_dir = intake.base / "unapplied-candidate"
        candidate_dir.mkdir(mode=0o700)
        (candidate_dir / "candidate.patch").write_bytes(patch)
        (candidate_dir / "candidate.patch").chmod(0o600)
        binding = {key: request[key] for key in ("repository", "pr", "item", "revision", "head_sha", "target_digest")}
        original_source = next(row for row in files if row["path"] == "allowed.txt")
        candidate_report = {
            "schema_version": 1, "advisory_only": True, "grants_authority": False, "applied": False,
            "formal_review": "not_performed", "outcome": "validated_candidate", "phase": "complete",
            "binding": binding, "request_digest": request_digest,
            "tool_manifest_digest": digest("explicit synthetic advisory generation, not service proof"),
            "judgment": {"binding": binding, "judgment": "valid", "reason": "Owned offline input data.",
                         "evidence": [{"path": "allowed.txt", "sha256": original_source["sha256"],
                                       "start_line": 1, "end_line": 1}]},
            "candidate": {**candidate["candidate"], "validation_passed": True, "validation": [
                {"command": request["validation"][0], "exit_status": 0,
                 "stdout_digest": digest(b""), "stderr_digest": digest(b"")}]},
        }
        (candidate_dir / "report.json").write_bytes(support.intake.canonical(candidate_report))
        (candidate_dir / "report.json").chmod(0o600)
        return SimpleNamespace(repair=repair, support=support, args=args,
                               request=request, candidate=candidate, files=files, patch=patch,
                               public=public, output=output, intake=intake, observation=observation,
                               cli_scripts=cli_scripts, manifest=manifest_path,
                               manifest_digest=bootstrap.digest(manifest_path.read_bytes()),
                               request_path=request_path, candidate_dir=candidate_dir)

    def candidate_acceptance_cli(self, case, label, *, mode="normal", canonical_evidence=None, selectors=()):
        environment = case.intake.fake_github(case.observation, mode)
        environment["INTAKE_CONTACT"] = str(case.intake.base / (label + "-contact"))
        if mode in ("replace-candidate-report", "remove-candidate-report"):
            environment["INTAKE_CANDIDATE_REPORT"] = str(case.candidate_dir / "report.json")
        if canonical_evidence is not None:
            environment["INTAKE_CANONICAL_EVIDENCE"] = str(canonical_evidence)
        return subprocess.run([
            sys.executable, "-I", "-S", "-B", str(case.cli_scripts / "pr-review-repair.py"), "verify-acceptance",
            "--state", str(case.intake.state), "--request", str(case.request_path),
            "--repository-root", str(case.public), "--candidate-dir", str(case.candidate_dir),
            "--accepted-repository-root", str(self.repo), "--accepted-execution-state", str(self.state),
            "--output-dir", str(case.intake.base / label),
            "--tools-manifest", str(case.manifest), "--tools-digest", case.manifest_digest,
            "--provider-configured", "--task-authorized",
            *selectors,
        ], cwd=case.cli_scripts.parent, env=environment, capture_output=True, text=True, timeout=120)

    def assert_candidate_acceptance_cli(self, case):
        source_before = {row["path"]: (case.public / row["path"]).read_bytes() for row in case.files}
        state_before, intake_before = self.state.read_bytes(), case.intake.state.read_bytes()
        checked = self.candidate_acceptance_cli(case, "verified")
        failure = checked.stderr
        failure_report = case.intake.base / "verified/verification.json"
        if checked.returncode and failure_report.exists():
            failure += failure_report.read_text()
        self.assertEqual(checked.returncode, 0, failure)
        report = json.loads(checked.stdout)
        self.assertTrue(report["formal_acceptance_verified"])
        self.assertEqual(report["outcome"], "verified_existing_parent_acceptance")
        self.assertFalse(report["applied"] or report["grants_authority"])
        stale = self.candidate_acceptance_cli(case, "stale-head", mode="head-change")
        self.assertNotEqual(stale.returncode, 0)
        refused = json.loads((case.intake.base / "stale-head/verification.json").read_text())
        self.assertFalse(refused["formal_acceptance_verified"])
        for mode in ("head-after-finding", "base-after-finding"):
            with self.subTest(late_revision_change=mode):
                late = self.candidate_acceptance_cli(case, mode, mode=mode)
                self.assertNotEqual(late.returncode, 0)
                refused = json.loads((case.intake.base / mode / "verification.json").read_text())
                self.assertFalse(refused["formal_acceptance_verified"])
        self.assertEqual(self.state.read_bytes(), state_before)
        self.assertEqual(case.intake.state.read_bytes(), intake_before)
        self.assertEqual(source_before, {path: (case.public / path).read_bytes() for path in source_before})
        self.assert_candidate_acceptance_selected_ci(case)

    def assert_candidate_acceptance_selected_ci(self, case):
        original_observation = json.loads(json.dumps(case.observation))
        original_state = case.intake.state.read_bytes()
        parent_before = self.state.read_bytes()
        candidate_before = (case.candidate_dir / "candidate.patch").read_bytes()
        source_before = {row["path"]: (case.public / row["path"]).read_bytes() for row in case.files}
        check = original_observation["ci"]["checks"][0]
        scenarios = [
            ("fresh-failure", [{**check, "conclusion": "failure"}], [], ("--required-check", "required"), "failure"),
            ("fresh-app-success", [{**check, "app": {"id": 19}}], [],
             ("--required-check-app", "19:required"), "success"),
            ("fresh-other-app", [{**check, "app": {"id": 77}}], [],
             ("--required-check-app", "19:required"), "missing"),
            ("fresh-unknown-app", [{**check, "app": {"id": 19}}, {**check, "id": 96}], [],
             ("--required-check-app", "19:required"), "unknown"),
            ("fresh-rerun", [{**check, "app": {"id": 19}}, {**check, "id": 96, "app": {"id": 19}}], [],
             ("--required-check-app", "19:required"), "ambiguous"),
            ("fresh-queued", [{**check, "status": "queued", "conclusion": None}], [],
             ("--required-check", "required"), "queued"),
            ("fresh-null", [{**check, "conclusion": None}], [],
             ("--required-check", "required"), "unknown"),
            ("fresh-missing", [], [], ("--required-check", "required"), "missing"),
            ("fresh-status", [check], original_observation["ci"]["statuses"],
             ("--required-status", "legacy"), "pending"),
        ]
        try:
            for label, checks, statuses, selectors, outcome in scenarios:
                with self.subTest(selected_ci=label):
                    case.observation = json.loads(json.dumps(original_observation))
                    case.observation["ci"].update(checks=checks, statuses=statuses)
                    observed = self.candidate_acceptance_cli(case, label, selectors=selectors)
                    self.assertEqual(observed.returncode, 0 if outcome == "success" else 1, observed.stderr)
                    report = json.loads(observed.stdout)
                    self.assertTrue(report["formal_acceptance_verified"])
                    self.assertEqual(report["selected_ci_verified"], outcome == "success")
                    self.assertEqual(report["selected_ci"]["requirements"][0]["outcome"], outcome)
                    self.assertEqual(report["selected_ci"]["scope"], "fresh_github_observation")
                    self.assertEqual(report["selected_ci"]["provenance"], "github_get")
                    self.assertFalse(report["applied"] or report["grants_authority"])
                    self.assertEqual(report, json.loads((case.intake.base / label / "verification.json").read_bytes()))
                    self.assertEqual(case.intake.state.read_bytes(), original_state)
            saved_failure = json.loads(json.dumps(original_observation))
            saved_failure["ci"]["checks"][0]["conclusion"] = "failure"
            case.intake.ingest(saved_failure)
            saved_bytes = case.intake.state.read_bytes()
            case.observation = json.loads(json.dumps(original_observation))
            case.observation["ci"]["statuses"][0]["state"] = "success"
            success = self.candidate_acceptance_cli(
                case, "saved-failure-fresh-success",
                selectors=("--required-check", "required", "--required-status", "legacy"))
            self.assertEqual(success.returncode, 0, success.stderr)
            report = json.loads(success.stdout)
            self.assertEqual(report["outcome"], "verified_existing_parent_acceptance_and_selected_ci")
            self.assertTrue(report["formal_acceptance_verified"] and report["selected_ci_verified"])
            self.assertEqual([row["outcome"] for row in report["selected_ci"]["requirements"]], ["success", "success"])
            self.assertEqual(case.intake.state.read_bytes(), saved_bytes)
            for index, selectors in enumerate((
                    ("--required-check", ""),
                    ("--required-check", "required", "--required-check", "required"),
                    ("--required-check-app", "019:required"))):
                label = "invalid-ci-selection-" + str(index)
                refused = self.candidate_acceptance_cli(case, label, selectors=selectors)
                self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                self.assertFalse((case.intake.base / label).exists())
                self.assertFalse((case.intake.base / (label + "-contact")).exists())
            for mode in ("head-change", "head-after-finding"):
                label = "selected-ci-" + mode
                refused = self.candidate_acceptance_cli(
                    case, label, mode=mode, selectors=("--required-check", "required"))
                self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                self.assertFalse(json.loads((case.intake.base / label / "verification.json").read_bytes())[
                    "formal_acceptance_verified"])
            case.observation["ci"]["checks"][0]["head_sha"] = "f" * 40
            stale = self.candidate_acceptance_cli(
                case, "selected-ci-foreign-head", selectors=("--required-check", "required"))
            self.assertEqual((stale.returncode, stale.stdout), (1, ""))
            self.assertFalse(json.loads((case.intake.base / "selected-ci-foreign-head/verification.json").read_bytes())[
                "formal_acceptance_verified"])
        finally:
            case.observation = original_observation
            case.intake.state.write_bytes(original_state)
        self.assertEqual(self.state.read_bytes(), parent_before)
        self.assertEqual((case.candidate_dir / "candidate.patch").read_bytes(), candidate_before)
        self.assertEqual(source_before, {path: (case.public / path).read_bytes() for path in source_before})

    def assert_candidate_report_snapshot_bound(self, case):
        retained = case.candidate_dir / "report.json"
        original = retained.read_bytes()
        patch_before = (case.candidate_dir / "candidate.patch").read_bytes()
        state_before, intake_before = self.state.read_bytes(), case.intake.state.read_bytes()
        for mode in ("replace-candidate-report", "remove-candidate-report"):
            with self.subTest(concurrent_report_change=mode):
                try:
                    changed = self.candidate_acceptance_cli(case, mode, mode=mode)
                    if mode == "remove-candidate-report":
                        self.assertFalse(retained.exists())
                    else:
                        self.assertNotEqual(retained.read_bytes(), original)
                    self.assertNotEqual(changed.returncode, 0)
                    report = json.loads((case.intake.base / mode / "verification.json").read_text())
                    self.assertFalse(report["formal_acceptance_verified"])
                    self.assertEqual((case.candidate_dir / "candidate.patch").read_bytes(), patch_before)
                    self.assertEqual(self.state.read_bytes(), state_before)
                    self.assertEqual(case.intake.state.read_bytes(), intake_before)
                finally:
                    retained.write_bytes(original)
                    retained.chmod(0o600)
        unchanged = self.candidate_acceptance_cli(case, "report-snapshot-bound")
        self.assertEqual(unchanged.returncode, 0, unchanged.stderr)
        report = json.loads(unchanged.stdout)
        self.assertTrue(report["formal_acceptance_verified"])
        self.assertEqual(report.get("candidate_report_digest"), digest(original))

    def test_pr_candidate_acceptance_binds_report_snapshot_and_refuses_concurrent_changes(self):
        self.assert_candidate_report_snapshot_bound(self.candidate_acceptance_fixture())

    def assert_canonical_evidence_remains_valid(self, case):
        state_before, intake_before = self.state.read_bytes(), case.intake.state.read_bytes()
        for label, retained in (
                ("policy", self.repo / "docs/agent/delegation-policy.json"),
                ("journal", Path(str(self.state) + ".events.jsonl"))):
            original = retained.read_bytes()
            original_conclusion = case.observation["ci"]["checks"][0]["conclusion"]
            for conclusion in (None, "success", "failure"):
                identity = label + "-" + str(conclusion)
                with self.subTest(canonical_dependency=label, selected_ci=conclusion):
                    try:
                        case.observation["ci"]["checks"][0]["conclusion"] = conclusion or original_conclusion
                        changed = self.candidate_acceptance_cli(
                            case, "changed-canonical-" + identity, mode="mutate-canonical-evidence",
                            canonical_evidence=retained,
                            selectors=() if conclusion is None else ("--required-check", "required"))
                        self.assertNotEqual(retained.read_bytes(), original)
                        self.assertEqual((changed.returncode, changed.stdout), (1, ""))
                        report = json.loads((case.intake.base / ("changed-canonical-" + identity) /
                                             "verification.json").read_text())
                        self.assertFalse(report["formal_acceptance_verified"])
                        self.assertEqual(self.state.read_bytes(), state_before)
                        self.assertEqual(case.intake.state.read_bytes(), intake_before)
                    finally:
                        retained.write_bytes(original)
                        case.observation["ci"]["checks"][0]["conclusion"] = original_conclusion
        unchanged = self.candidate_acceptance_cli(case, "canonical-still-valid")
        self.assertEqual(unchanged.returncode, 0, unchanged.stderr)
        self.assertTrue(json.loads(unchanged.stdout)["formal_acceptance_verified"])

    def test_pr_candidate_acceptance_rechecks_canonical_evidence_after_live_refresh(self):
        self.assert_canonical_evidence_remains_valid(self.candidate_acceptance_fixture())

    def test_generated_pr_candidate_acceptance_rechecks_canonical_evidence_after_live_refresh(self):
        self.assert_canonical_evidence_remains_valid(self.candidate_acceptance_fixture(generated=True))

    def assert_candidate_acceptance_mapping(self, case):
        state_before = self.state.read_bytes()
        public_before = {row["path"]: (case.public / row["path"]).read_bytes() for row in case.files}
        repository, _path, _initial, state, proof = case.repair._accept_canonical(
            case.support, case.args, case.request, case.candidate)
        mapped = case.repair._accept_mapping(case.support, case.request, case.files,
                                             case.patch, case.candidate, repository, state, case.output)
        self.assertEqual(set(mapped), {"allowed.txt"})
        self.assertNotEqual(mapped["allowed.txt"]["before"]["object_id"], mapped["allowed.txt"]["after"]["object_id"])
        self.assertEqual(proof["accepted_source_head"], state["accepted_source_head"])
        self.assertEqual(state_before, self.state.read_bytes())
        self.assertEqual(public_before, {path: (case.public / path).read_bytes() for path in public_before})

    def test_pr_candidate_mapping_requires_exact_accepted_requirements_and_blobs(self):
        case = self.candidate_acceptance_fixture()
        self.assert_candidate_acceptance_mapping(case)
        changed_request = dict(case.request, requirements=["A different requirement for the identical file change."])
        with self.assertRaises(case.repair.RepairError):
            case.repair._accept_canonical(case.support, case.args, changed_request, case.candidate)
        repository, _path, _initial, state, _proof = case.repair._accept_canonical(
            case.support, case.args, case.request, case.candidate)
        altered = case.patch.replace(b"first product target", b"other product target")
        with self.assertRaises(case.repair.RepairError):
            case.repair._accept_mapping(case.support, case.request, case.files,
                                        altered, case.candidate, repository, state, case.output)
        evidence = state["current_work"]["review"]["evidence"]
        with chdir(self.repo):
            manifest = STATE_MODULE.necessity_resolve_manifest(evidence["manifest_reference"],
                                                              evidence["manifest_digest"], state)
        payload = json.loads(manifest.read_text())
        transcript = manifest.parent / payload[STATE_MODULE.RESOURCE_EVIDENCE_SOURCES["external_transcript"]]
        transcript.write_bytes(transcript.read_bytes() + b"{}\n")
        with self.assertRaises(case.repair.RepairError):
            case.repair._accept_canonical(case.support, case.args, case.request, case.candidate)

    def assert_candidate_git_drivers_ignored(self, case):
        state_before = self.state.read_bytes()
        attributes = self.repo / ".git/info/attributes"
        for driver in ("external", "textconv"):
            with self.subTest(driver=driver):
                marker = self.base / (driver + "-executed")
                program = self.base / (driver + "-fixture-driver")
                program.write_text("#!" + sys.executable + "\nfrom pathlib import Path\n"
                                   + f"Path({str(marker)!r}).write_text('executed')\n"
                                   + "print('untrusted configured driver output')\n")
                program.chmod(0o700)
                key = "diff.external" if driver == "external" else "diff.acceptance_fixture.textconv"
                subprocess.run(["git", "config", key, str(program)], cwd=self.repo, check=True)
                if driver == "textconv":
                    attributes.write_text("allowed.txt diff=acceptance_fixture\n")
                try:
                    try:
                        _repository, _path, _initial, state, proof = case.repair._accept_canonical(
                            case.support, case.args, case.request, case.candidate)
                    finally:
                        self.assertFalse(marker.exists(), "read-only acceptance executed a configured Git driver")
                    self.assertEqual(proof["accepted_source_head"], state["accepted_source_head"])
                    self.assertEqual(state_before, self.state.read_bytes())
                finally:
                    subprocess.run(["git", "config", "--unset", key], cwd=self.repo, check=True)
                    if driver == "textconv":
                        attributes.unlink()

    def assert_candidate_source_filters_refused(self, case):
        source = case.public / "unselected.txt"
        original = source.read_bytes()
        state_before, intake_before = self.state.read_bytes(), case.intake.state.read_bytes()
        for suffix in ("clean", "process"):
            with self.subTest(filter=suffix):
                marker = self.base / (suffix + "-filter-executed")
                program = self.base / (suffix + "-fixture-filter")
                program.write_text("#!" + sys.executable + "\nfrom pathlib import Path\n"
                                   + f"Path({str(marker)!r}).write_text('executed')\n"
                                   + "raise SystemExit(1)\n")
                program.chmod(0o700)
                key = "filter.acceptance_fixture." + suffix
                subprocess.run(["git", "config", key, str(program)], cwd=case.public, check=True)
                # A size mismatch can be rejected without content conversion.
                dirty = b"X" * len(original)
                source.write_bytes(dirty)
                stamp = source.stat().st_mtime_ns - 2_000_000_000
                os.utime(source, ns=(stamp, stamp))
                try:
                    with self.assertRaises(case.repair.RepairError):
                        case.repair._source(case.support, case.public, case.request)
                    self.assertFalse(marker.exists(), "source checking executed a configured Git filter")
                    self.assertEqual(source.read_bytes(), dirty)
                    self.assertEqual(self.state.read_bytes(), state_before)
                    self.assertEqual(case.intake.state.read_bytes(), intake_before)
                finally:
                    subprocess.run(["git", "config", "--unset", key], cwd=case.public, check=True)
                    source.write_bytes(original)
        self.assertEqual(case.repair._source(case.support, case.public, case.request), case.files)

    def test_pr_candidate_source_refuses_filters_on_unselected_tracked_files(self):
        self.assert_candidate_source_filters_refused(
            self.candidate_acceptance_fixture(source_filter_attributes=True))

    def test_pr_candidate_acceptance_never_executes_configured_git_drivers(self):
        self.assert_candidate_git_drivers_ignored(self.candidate_acceptance_fixture())

    def test_generated_pr_candidate_mapping_preserves_source_and_formal_history(self):
        case = self.candidate_acceptance_fixture(generated=True, source_filter_attributes=True)
        self.assert_candidate_git_drivers_ignored(case)
        self.assert_candidate_source_filters_refused(case)
        self.assert_candidate_acceptance_mapping(case)
        self.assert_candidate_acceptance_cli(case)
        self.assert_candidate_report_snapshot_bound(case)

    def capture(self, stage):
        with chdir(self.repo):
            commands = STATE_MODULE.plan_list_field(self.snapshot(), "focused_validation" if stage == "focused_validation" else "validation")
        start = time.time_ns()
        observed = []
        for command in commands:
            execution = subprocess.run(command, shell=True, cwd=self.repo, capture_output=True)
            observed.append({"command": command, "exit_status": execution.returncode,
                             "output_digest": digest(execution.stdout + execution.stderr)})
            if execution.returncode:
                break
        return {"stage": stage, "commands": observed, "started_unix_ns": start, "finished_unix_ns": time.time_ns(),
                "execution_genesis_digest": self.snapshot()["genesis_digest"], "review_target_digest": self.target()}

    def governed_checkout(self):
        self.publication_repo = self.repo
        managed = (self.repo / ".project-agent-workflow/scripts/execution-state-core.py").is_file()
        prefix = Path(".project-agent-workflow/scripts" if managed else "scripts")
        sources = INSTALLED_SCRIPTS or ROOT / ("template/.project-agent-workflow/scripts" if managed else "scripts")
        manager = self.repo / prefix / "manage-task-worktrees.py"
        shutil.copy2(sources / manager.name, manager)
        if managed:
            hook = self.repo / ".githooks/pre-commit"
            hook.parent.mkdir(parents=True, exist_ok=True)
            origin = (INSTALLED_SCRIPTS.parent.parent if INSTALLED_SCRIPTS else ROOT / "template")
            shutil.copy2(origin / ".githooks/pre-commit", hook)
            hook.chmod(hook.stat().st_mode | 0o111)
        # A generated fixture already contains the installed manager.
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish actual task worktree manager", "--allow-empty"],
                       cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        subprocess.run(["git", "remote", "add", "origin", "https://example.invalid/necessity/fixture.git"],
                       cwd=self.repo, check=True)
        allowed = self.base / "managed-tasks"
        allowed.mkdir(mode=0o700)
        prepared = subprocess.run([sys.executable, str(manager), "prepare", "docs/plan/active/001-test.md",
            "--allowed-root", str(allowed), "--owner-id", "necessity-fixture-owner"],
            cwd=self.repo, text=True, capture_output=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(prepared.returncode, 0, prepared.stderr)
        result = json.loads(prepared.stdout)
        self.repo = Path(result["worktree"])
        self.f.repo = self.repo
        self.f.plan = self.repo / "docs/plan/active/001-test.md"
        self.f.child_plan = self.repo / "docs/plan/active/002-child.md"
        self.policy_file = self.repo / "docs/agent/delegation-policy.json"
        self.driver = self.repo / prefix / "execution-state-core.py"
        self.ownership = Path(result["record"])
        from types import ModuleType
        guard = ModuleType("necessity_fixture_guard")
        guard.__file__ = str(next(path for path in (
            self.repo / prefix / "worktree_guard.py",
            self.repo / prefix / "project_workflow/worktree_guard.py",
        ) if path.is_file()))
        sys.modules[guard.__name__] = guard
        exec(compile(Path(guard.__file__).read_bytes(), guard.__file__, "exec"), guard.__dict__)
        record = json.loads(self.ownership.read_bytes())
        owned = guard.metadata_paths(guard.repository_identity(self.repo), record["task"])
        for label, path in owned.items():
            if label != "directory":
                self.addCleanup(path.unlink, missing_ok=True)
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        self.addCleanup(pointer.unlink, missing_ok=True)
        self.addCleanup(Path(str(pointer) + ".lock").unlink, missing_ok=True)
        return guard

    def test_necessity_admission_refuses_unassigned_verification_before_effects(self):
        self.setup_policy()
        record = json.dumps({"acceptance_sha256": digest("Test acceptance."),
                             "reason": "Live integration verification is not designed."})
        text = self.f.plan.read_text()
        self.assertIn("\n## Tasks\n", text)
        self.f.plan.write_text(text.replace(
            "\n## Tasks\n", f"validation_witness_unassigned:\n  - {record}\n\n## Tasks\n", 1))
        self.source = self.commit("Publish pending verification")
        refused = self.initialize(check=False)
        self.assertNotEqual(refused.returncode, 0, refused.stdout)
        self.assertIn("unassigned verification", refused.stderr)
        self.assertFalse(self.state.exists())
        self.assertFalse(self.lifecycle.exists())
        prepared = self.cli("prepare-parent-direct", self.state, "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.lifecycle, "--reviewer-registry", self.f.registry,
            "--continuation-registry", self.base / "unused-unassigned-continuations.jsonl",
            check=False)
        self.assertNotEqual(prepared.returncode, 0, prepared.stdout)
        self.assertIn("unassigned verification", prepared.stderr)
        self.assertFalse(self.state.exists())
        self.assertFalse(self.lifecycle.exists())

    def test_necessity_admission_refuses_parent_direct_under_necessity3(self):
        # A necessity-3 (standing) policy admits no parent-direct start
        # (necessity_policy_permissions: parent_direct_start is False),
        # so both parent-direct admission paths must refuse it instead
        # of creating a schema-8 parent-direct execution under it.
        self.setup_policy()
        self.policy["schema_version"] = 3
        self.policy["policy_version"] = "necessity-3"
        self.policy["execution_mode"] = STATE_MODULE.STANDING_EXECUTION_MODE
        self.policy["write_delegation"] = json.loads(
            json.dumps(STATE_MODULE.NECESSITY_WRITE_DELEGATION_STANDING))
        self.policy_file.write_text(json.dumps(self.policy))
        self.source = self.commit("Adopt necessity-3 policy")
        refused = self.initialize(check=False)
        self.assertNotEqual(refused.returncode, 0, refused.stdout)
        self.assertIn("not permitted by the adopted policy generation", refused.stderr)
        self.assertFalse(self.state.exists())
        self.assertFalse(self.lifecycle.exists())
        prepared = self.cli("prepare-parent-direct", self.state, "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.lifecycle, "--reviewer-registry", self.f.registry,
            "--continuation-registry", self.base / "unused-necessity3-continuations.jsonl",
            check=False)
        self.assertNotEqual(prepared.returncode, 0, prepared.stdout)
        self.assertIn("not permitted by the adopted policy generation", prepared.stderr)
        self.assertFalse(self.state.exists())
        self.assertFalse(self.lifecycle.exists())

    def test_necessity_admission_waits_for_the_control_record_lock(self):
        # Schema 8 admission holds the execution control record's
        # lock from its final trial check through the state and index
        # installation, in the same order trial admission takes it
        # (record, index, state): while another holder keeps that
        # lock, admission cannot complete, and once the lock is
        # released the same admission proceeds. Without the lock,
        # admission completed without ever waiting on it, and a trial
        # reserved from another clone in that window was invisible to
        # the final check.
        if not hasattr(STATE_MODULE, "control_record_stem"):
            self.skipTest("the era driver predates the execution control record")
        self.setup_policy()
        stem = STATE_MODULE.control_record_stem(f"example.invalid/{self.repository_id}")
        with open(stem.with_suffix(".lock"), "a") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            process = subprocess.Popen(
                [sys.executable, str(self.driver), "init", str(self.state),
                 "--run-id", self.run_id, "--plan", "docs/plan/active/001-test.md",
                 "--plan-digest", digest(self.f.plan.read_bytes()),
                 "--source-head", self.source,
                 "--primary-invariant-digest", digest("one invariant"),
                 "--lifecycle-state", str(self.lifecycle),
                 "--implementation-mode", "parent_direct",
                 "--reviewer-registry", str(self.f.registry),
                 "--execution-policy", "docs/agent/delegation-policy.json",
                 "--execution-policy-commit", self.source],
                cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                with self.assertRaises(subprocess.TimeoutExpired):
                    process.wait(timeout=5)
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                self.assertEqual(process.wait(timeout=60), 0)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
        self.assertEqual(self.snapshot()["run_id"], self.run_id)

    def test_serial_file_edit_startup_rejects_guard_drift_before_callbacks(self):
        self.setup_policy(generated=INSTALLED_SCRIPTS is not None,
                          validation=["git diff --check"], single=True)
        self.governed_checkout()
        self.initialize()
        self.route()
        state = self.snapshot()
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        protected = [self.state, Path(state["journal"]["path"]), self.ownership, self.f.registry, pointer]
        before = {path: path.read_bytes() for path in protected}
        target = self.repo / "allowed.txt"
        target_before = target.read_bytes(), stat.S_IMODE(target.stat().st_mode)
        hook = (INSTALLED_SCRIPTS.parent / "hooks/pre_tool_hardening_gate.py" if INSTALLED_SCRIPTS else
                ROOT / ".project-agent-workflow/hooks/pre_tool_hardening_gate.py")

        def decision(*, command=False):
            arguments = {"file_path": "allowed.txt", "content": "proposed edit"}
            if command:
                arguments["command"] = "git add allowed.txt"
            result = subprocess.run([sys.executable, str(hook)], cwd=self.repo, text=True,
                input=json.dumps({"tool_name": "write", "tool_input": arguments, "cwd": str(self.repo)}),
                capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

        self.assertNotEqual(decision().get("decision"), "block")
        source_ref = json.loads(self.ownership.read_bytes())["source_ref"]
        subprocess.run(["git", "switch", "-c", "different-primary-source"],
                       cwd=self.publication_repo, check=True, capture_output=True)
        primary_policy = self.publication_repo / "docs/agent/delegation-policy.json"
        changed = json.loads(primary_policy.read_bytes())
        changed["controller_adoption_commit"] = None
        primary_policy.write_text(json.dumps(changed, indent=2) + "\n")
        subprocess.run(["git", "add", "docs/agent/delegation-policy.json"],
                       cwd=self.publication_repo, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "Fixture primary is not the actual task source"],
                       cwd=self.publication_repo, check=True, capture_output=True)
        primary_ref = subprocess.check_output(["git", "symbolic-ref", "HEAD"],
                                              cwd=self.publication_repo, text=True).strip()
        self.assertNotEqual(source_ref, primary_ref)
        self.assertNotEqual(decision().get("decision"), "block")
        guard = self.repo / (".project-agent-workflow/scripts/worktree_guard.py" if INSTALLED_SCRIPTS else
                             "scripts/project_workflow/worktree_guard.py")
        original, mode = guard.read_bytes(), stat.S_IMODE(guard.stat().st_mode)
        marker = self.base / "untrusted-file-edit-guard-executed"
        group_marker = self.repo / "docs/plan/execution-groups/forged-startup.json"
        variants = {
            "fake_direct_kind": "\ndef require_task_worktree(*args, **kwargs):\n    return type('Fake', (), {'kind': 'direct'})()\n",
            "fake_git_policy": "\ndef git(*args, **kwargs):\n    raise RuntimeError('untrusted Git callback executed')\n",
            "fake_group_marker": "\ndef require_task_worktree(*args, **kwargs):\n    return type('Fake', (), {'kind': 'direct'})()\n",
            "deleted_guard": None,
        }
        for name, body in variants.items():
            for command in (False, True):
                with self.subTest(drift=name, mixed_command=command):
                    try:
                        if name == "fake_group_marker":
                            group_marker.parent.mkdir(parents=True, exist_ok=True)
                            group_marker.write_text(json.dumps({
                                "schema_version": 2, "group_id": "forged-startup", "target_ref": source_ref,
                                "declared_independence": "Untrusted worktree data grants no group routing.",
                                "members": [{
                                    "plan_id": number, "plan_path": "docs/plan/active/" + number + "-test.md",
                                    "plan_digest": digest(self.f.plan.read_bytes()) if number == "001" else digest("untrusted"),
                                    "write_scope_digest": digest(json.dumps([path], separators=(",", ":"))),
                                    "implementation_mode": "parent_direct",
                                } for number, path in (("001", "allowed.txt"), ("002", "group-other.txt"))],
                            }))
                        if body is None:
                            guard.unlink()
                        else:
                            guard.write_text("from pathlib import Path\nPath(" + repr(str(marker))
                                             + ").write_text('unsafe')\n" + body)
                        self.assertEqual(decision(command=command).get("decision"), "block")
                        self.assertFalse(marker.exists())
                        self.assertEqual((target.read_bytes(), stat.S_IMODE(target.stat().st_mode)),
                                         target_before)
                        self.assertEqual({path: path.read_bytes() for path in protected}, before)
                    finally:
                        guard.write_bytes(original)
                        guard.chmod(mode)
                        group_marker.unlink(missing_ok=True)
        self.assertNotEqual(decision().get("decision"), "block")
        self.assertNotEqual(decision(command=True).get("decision"), "block")
        self.assertEqual({path: path.read_bytes() for path in protected}, before)
        self.assertEqual((target.read_bytes(), stat.S_IMODE(target.stat().st_mode)), target_before)


    def test_serial_file_edit_startup_refuses_promisor_fetch_without_effects(self):
        self.setup_policy(generated=INSTALLED_SCRIPTS is not None,
                          validation=["git diff --check"], single=True)
        self.governed_checkout()
        self.initialize()
        self.route()
        state = self.snapshot()
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        protected = [self.state, Path(state["journal"]["path"]), self.ownership, self.f.registry, pointer]
        before = {path: path.read_bytes() for path in protected}
        target = self.repo / "allowed.txt"
        target_before = target.read_bytes(), stat.S_IMODE(target.stat().st_mode)
        hook = (INSTALLED_SCRIPTS.parent / "hooks/pre_tool_hardening_gate.py" if INSTALLED_SCRIPTS else
                ROOT / ".project-agent-workflow/hooks/pre_tool_hardening_gate.py")
        helper_directory = self.base / "startup-promisor-helpers"
        helper_directory.mkdir()
        marker = self.base / "startup-promisor-external-helper-called"
        helper = helper_directory / "git-remote-startupfixture"
        helper.write_text('#!/bin/sh\nprintf called > "$PAW_TEST_FETCH_MARKER"\nexit 1\n')
        helper.chmod(0o700)
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        environment.update(PATH=str(helper_directory) + os.pathsep + os.environ["PATH"],
                           PAW_TEST_FETCH_MARKER=str(marker), GIT_NO_LAZY_FETCH="0",
                           GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0",
                           PYTHONDONTWRITEBYTECODE="1")

        def git(*arguments):
            return subprocess.run(
                ["git", "--no-replace-objects", "-c", "core.fsmonitor=false", "-c",
                 "core.hooksPath=" + os.devnull, "-C", str(self.repo), *arguments],
                env=environment, capture_output=True, check=False, timeout=15)

        source_ref = json.loads(self.ownership.read_bytes())["source_ref"]
        tree_result = git("rev-parse", source_ref + "^{tree}")
        self.assertEqual(tree_result.returncode, 0, tree_result.stderr)
        tree = tree_result.stdout.decode().strip()
        for key, value in (
            ("core.repositoryformatversion", "1"),
            ("extensions.partialClone", "origin"),
            ("remote.origin.url", "startupfixture::unused"),
            ("remote.origin.promisor", "true"),
            ("protocol.startupfixture.allow", "always"),
        ):
            configured = git("config", key, value)
            self.assertEqual(configured.returncode, 0, configured.stderr)
        object_result = git("rev-parse", "--git-path", "objects/" + tree[:2] + "/" + tree[2:])
        self.assertEqual(object_result.returncode, 0, object_result.stderr)
        object_path = Path(object_result.stdout.decode().strip())
        if not object_path.is_absolute():
            object_path = self.repo / object_path
        original, mode = object_path.read_bytes(), stat.S_IMODE(object_path.stat().st_mode)
        try:
            object_path.unlink()
            control = git("ls-tree", "-z", source_ref, "--", "docs/agent/delegation-policy.json")
            self.assertNotEqual(control.returncode, 0)
            self.assertTrue(marker.is_file(), control.stderr)
            marker.unlink()
            result = subprocess.run(
                [sys.executable, str(hook)], cwd=self.repo, text=True,
                input=json.dumps({"tool_name": "write", "tool_input": {
                    "file_path": "allowed.txt", "content": "proposed edit"}, "cwd": str(self.repo)}),
                capture_output=True, env=environment, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout).get("decision"), "block")
            self.assertFalse(marker.exists())
            self.assertEqual((target.read_bytes(), stat.S_IMODE(target.stat().st_mode)), target_before)
            self.assertEqual({path: path.read_bytes() for path in protected}, before)
        finally:
            object_path.write_bytes(original)
            object_path.chmod(mode)


    @mock.patch.object(sys, "dont_write_bytecode", True)
    def test_serial_file_edit_startup_preserves_adopted_group_session_route(self):
        self.setup_policy(generated=INSTALLED_SCRIPTS is not None,
                          validation=["git diff --check"])
        managed = (self.repo / ".project-agent-workflow/scripts/execution-state-core.py").is_file()
        prefix = Path(".project-agent-workflow/scripts" if managed else "scripts")
        sources = INSTALLED_SCRIPTS or ROOT / ("template/.project-agent-workflow/scripts" if managed else "scripts")
        shutil.copytree(sources, self.repo / prefix, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        hook = self.repo / ".githooks/pre-commit"
        hook.parent.mkdir(parents=True, exist_ok=True)
        origin = (INSTALLED_SCRIPTS.parent.parent if INSTALLED_SCRIPTS else
                  ROOT / "template" if managed else ROOT)
        shutil.copy2(origin / ".githooks/pre-commit", hook)
        hook.chmod(hook.stat().st_mode | 0o111)
        child = self.f.child_plan.read_text().replace("status: deferred", "status: in_progress")
        child = re.sub(r"(?m)^write_scope:\n(?:[ \t]+.*\n)+",
                       "write_scope:\n  - group-other.txt\n", child, count=1)
        # This group is independent, unlike the shared serial parent/child fixture.
        child = child.replace("  -  docs/plan/active/001-test.md\n", "")
        self.f.child_plan.write_text(child)
        for plan in (self.f.plan, self.f.child_plan):
            text = re.sub(
                r"(?m)^((?:focused_)?validation:)\n  - true\n",
                r"\1\n  - git diff --check\n", plan.read_text())
            if not managed:
                text = text.replace(
                    "required_specs:\n  - AGENTS.md\n",
                    "required_specs:\n  - AGENTS.md\n"
                    "  - docs/agent/SPEC_PRESERVED_PLANS.md\n", 1)
            plan.write_text(text)
        (self.repo / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n"
            "001\tdocs/plan/active/001-test.md\tin_progress\n"
            "002\tdocs/plan/active/002-child.md\tin_progress\n")
        guard_path = self.repo / prefix / ("worktree_guard.py" if managed else "project_workflow/worktree_guard.py")
        with guard_path.open("a") as stream:
            stream.write("\n# Published group controls are not the serial adoption snapshot.\n")
        group_script = self.repo / prefix / "parallel-plan-state.py"
        spec = importlib.util.spec_from_file_location("startup_group_fixture", group_script)
        group = importlib.util.module_from_spec(spec)
        with mock.patch.object(sys, "dont_write_bytecode", True):
            spec.loader.exec_module(group)
        source_ref = subprocess.check_output(["git", "symbolic-ref", "HEAD"],
                                             cwd=self.repo, text=True).strip()
        members = []
        with chdir(self.repo):
            for number, plan in (("001", self.f.plan), ("002", self.f.child_plan)):
                label = plan.relative_to(self.repo).as_posix()
                scope = STATE_MODULE.plan_list_field({"plan_path": label}, "write_scope")
                members.append({"plan_id": number, "plan_path": label,
                                "plan_digest": group.digest(plan.read_bytes()),
                                "write_scope_digest": group.canonical_digest(scope),
                                "implementation_mode": "parent_direct"})
        description_label = "docs/plan/execution-groups/startup-hooks.json"
        description = self.repo / description_label
        description.parent.mkdir(parents=True)
        description.write_text(json.dumps({
            "schema_version": 2, "group_id": "startup-hooks", "target_ref": source_ref,
            "declared_independence": "Separate fixture product files with shared read-only controls.",
            "members": members,
        }))
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish adopted-policy group fixture"],
                       cwd=self.repo, check=True)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        subprocess.run(["git", "remote", "add", "origin",
                        f"https://example.invalid/startup/{self.base.name}.git"],
                       cwd=self.repo, check=True)
        state_path = group.session_state_path(self.repo, "startup-hooks")
        for path in (state_path, state_path.with_name(state_path.name + ".lock")):
            self.addCleanup(path.unlink, missing_ok=True)
        manager = group.worktree_manager()
        identity = manager.repository_identity(self.repo)
        metadata_before = {}
        ownership = None
        for member in members:
            paths = manager.metadata_paths(identity, {"kind": "plan",
                                           "identity": {"path": member["plan_path"]}})
            for label, path in paths.items():
                if label != "directory":
                    self.addCleanup(path.unlink, missing_ok=True)
                    metadata_before[path] = (
                        (path.read_bytes(), stat.S_IMODE(path.stat().st_mode))
                        if path.exists() else None)
            if member["plan_id"] == "001":
                ownership = paths["record"]
        workflow = self.repo / (
            ".project-agent-workflow/docs/agent/SPEC_PRESERVED_PLANS.md" if managed
            else "docs/agent/SPEC_PRESERVED_PLANS.md")
        workflow_before = workflow.read_bytes(), stat.S_IMODE(workflow.stat().st_mode)
        description_before = description.read_bytes()
        source_target = self.repo / "allowed.txt"
        source_target_before = source_target.read_bytes(), stat.S_IMODE(source_target.stat().st_mode)
        alias = self.base / "unsafe-required-spec"
        initialization_arguments = [
            sys.executable, str(group_script), "group-init", str(state_path),
            "--group-description", description_label, "--target-ref", source_ref,
            "--integration-session-id", "startup-integrator",
            "--integration-session-pid", str(os.getppid()),
        ]
        for invalid in ("oversized-description", "oversized-spec", "symlink-spec", "hardlinked-spec"):
            with self.subTest(invalid_group_input=invalid):
                try:
                    if invalid == "oversized-description":
                        description.write_bytes(description_before + b" " * (64 * 1024))
                    elif invalid == "oversized-spec":
                        workflow.write_bytes(workflow_before[0] + b" " * (512 * 1024))
                    elif invalid == "symlink-spec":
                        alias.write_bytes(workflow_before[0])
                        workflow.unlink()
                        workflow.symlink_to(alias)
                    else:
                        os.link(workflow, alias)
                    subprocess.run(
                        ["git", "add", "--", description_label, workflow.relative_to(self.repo).as_posix()],
                        cwd=self.repo, check=True)
                    subprocess.run(
                        ["git", "commit", "--allow-empty", "-qm", f"Publish invalid group input {invalid}"],
                        cwd=self.repo, check=True)
                    invalid_head = subprocess.check_output(
                        ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
                    refused = subprocess.run(
                        [*initialization_arguments, "--start-commit", invalid_head],
                        cwd=self.repo, text=True, capture_output=True,
                        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
                    self.assertNotEqual(refused.returncode, 0, refused.stdout)
                    self.assertFalse(state_path.exists())
                    for path, original in metadata_before.items():
                        observed = ((path.read_bytes(), stat.S_IMODE(path.stat().st_mode))
                                    if path.exists() else None)
                        self.assertEqual(observed, original)
                    self.assertEqual(
                        (source_target.read_bytes(), stat.S_IMODE(source_target.stat().st_mode)),
                        source_target_before)
                finally:
                    workflow.unlink(missing_ok=True)
                    alias.unlink(missing_ok=True)
                    workflow.write_bytes(workflow_before[0])
                    workflow.chmod(workflow_before[1])
                    description.write_bytes(description_before)
                    subprocess.run(
                        ["git", "add", "--", description_label, workflow.relative_to(self.repo).as_posix()],
                        cwd=self.repo, check=True)
                    subprocess.run(
                        ["git", "commit", "--allow-empty", "-qm", "Restore valid group inputs"],
                        cwd=self.repo, check=True)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        initialized = subprocess.run(
            [*initialization_arguments, "--start-commit", head],
            cwd=self.repo, text=True, capture_output=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        allowed = self.base / "group-managed"
        allowed.mkdir(mode=0o700)
        started = subprocess.run(
            [sys.executable, str(self.repo / prefix / "run-parallel-plans.py"), "member-start",
             "--state", str(state_path), "--plan", members[0]["plan_path"],
             "--allowed-root", str(allowed), "--session-id", "startup-member",
             "--session-pid", str(os.getpid())],
            cwd=self.repo, text=True, capture_output=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
                 group.SESSION_ENVIRONMENT_VARIABLE: "startup-member"})
        self.assertEqual(started.returncode, 0, started.stderr)
        worktree = Path(json.loads(started.stdout)["worktree"])
        target = worktree / "allowed.txt"
        target_before = target.read_bytes(), stat.S_IMODE(target.stat().st_mode)
        before = {path: path.read_bytes() for path in (state_path, ownership)}
        hook = (INSTALLED_SCRIPTS.parent / "hooks/pre_tool_hardening_gate.py" if INSTALLED_SCRIPTS else
                ROOT / ".project-agent-workflow/hooks/pre_tool_hardening_gate.py")
        for session in ("startup-member", "foreign-startup-member"):
            for mixed in (False, True):
                with self.subTest(session=session, mixed_command=mixed):
                    arguments = {"file_path": "allowed.txt", "content": "unexecuted edit"}
                    if mixed:
                        arguments["command"] = "git add allowed.txt"
                    result = subprocess.run(
                        [sys.executable, str(hook)], cwd=worktree, text=True,
                        input=json.dumps({"tool_name": "write", "tool_input": arguments,
                                          "session_id": session, "cwd": str(worktree)}),
                        capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                        timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    decision = json.loads(result.stdout)
                    if session == "startup-member":
                        self.assertNotEqual(decision.get("decision"), "block", decision)
                    else:
                        self.assertEqual(decision.get("decision"), "block")
                    self.assertEqual({path: path.read_bytes() for path in before}, before)
                    self.assertEqual((target.read_bytes(), stat.S_IMODE(target.stat().st_mode)), target_before)
        with chdir(worktree):
            serial_pointer = STATE_MODULE.necessity_index(worktree)
        self.assertFalse(serial_pointer.exists())
        self.assertFalse(self.state.exists())

        published = json.loads(description.read_text())
        callback = self.base / "malformed-published-group-callback"
        candidate_guard = worktree / guard_path.relative_to(self.repo)
        guard_path.write_bytes(
            candidate_guard.read_bytes()
            + ("\nfrom pathlib import Path as _StartupCallbackPath\n"
               f"_StartupCallbackPath({str(callback)!r}).write_bytes(b'candidate guard executed')\n").encode())
        for malformed in ("target_ref", "write_scope_digest", "partner_plan_digest"):
            changed = json.loads(json.dumps(published))
            if malformed == "target_ref":
                changed["target_ref"] = "refs/heads/not-startup-target"
            elif malformed == "write_scope_digest":
                changed["members"][0]["write_scope_digest"] = "sha256:" + "0" * 64
            else:
                changed["members"][1]["plan_digest"] = "sha256:" + "0" * 64
            description.write_text(json.dumps(changed))
            subprocess.run(["git", "add", description_label, guard_path.relative_to(self.repo).as_posix()],
                           cwd=self.repo, check=True)
            subprocess.run(["git", "commit", "-qm", f"Publish malformed group {malformed}"],
                           cwd=self.repo, check=True)
            subprocess.run(["git", "merge", "--ff-only", source_ref],
                           cwd=worktree, check=True, capture_output=True, text=True)
            for mixed in (False, True):
                with self.subTest(malformed_published_group=malformed, mixed_command=mixed):
                    arguments = {"file_path": "allowed.txt", "content": "unexecuted edit"}
                    if mixed:
                        arguments["command"] = "git add allowed.txt"
                    result = subprocess.run(
                        [sys.executable, str(hook)], cwd=worktree, text=True,
                        input=json.dumps({"tool_name": "write", "tool_input": arguments,
                                          "session_id": "startup-member", "cwd": str(worktree)}),
                        capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                        timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout).get("decision"), "block")
                    self.assertFalse(callback.exists())
                    self.assertEqual({path: path.read_bytes() for path in before}, before)
                    self.assertEqual((target.read_bytes(), stat.S_IMODE(target.stat().st_mode)), target_before)
                    self.assertFalse(serial_pointer.exists())
                    self.assertFalse(self.state.exists())


    def prepare_serial_publication(self):
        self.setup_policy(generated=INSTALLED_SCRIPTS is not None,
                          validation=["git diff --check"], single=True)
        if INSTALLED_SCRIPTS is None:
            # Stage D-5R B5 follow-through round 6 (#136, Amendment 15):
            # the base adoption publishes the era wrapper beside the
            # live core (Amendment 12 item 8), and the manager's
            # canonical publication gate can never execute that pin —
            # the wrapper binds the cut maintenance-admission name from
            # the adjacent live core. Amendment 14 resolved the same
            # pairing for the repair publishes by adopting a core-only
            # descendant before the initialize that binds the policy;
            # this composition's subject is the plain serial publish,
            # so it adopts its core-only descendant the same way. The
            # era-wrapper pin stays in place for the compositions that
            # authenticate it.
            (self.repo / "scripts/plan-execution-state.py").unlink()
            subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "Offline core-only controller adoption"],
                           cwd=self.repo, check=True)
            pin = subprocess.check_output(["git", "rev-parse", "HEAD"],
                                          cwd=self.repo, text=True).strip()
            self.policy["controller_adoption_commit"] = pin
            self.policy_file.write_text(json.dumps(self.policy))
            subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "Offline adoption"], cwd=self.repo, check=True)
            self.source = subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                  cwd=self.repo, text=True).strip()
        guard = self.governed_checkout()
        self.initialize()
        (self.repo / "allowed.txt").write_text("accepted product\n")
        self.route()
        self.review()
        archive = self.accept_and_archive("docs/plan/active/001-test.md")
        record = json.loads(self.ownership.read_bytes())
        paths = guard.metadata_paths(guard.repository_identity(self.repo), record["task"])
        return archive, record, paths

    def publish_serial_candidate(self, *, environment=None):
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        return subprocess.run(
            [sys.executable, str(self.driver.with_name("manage-task-worktrees.py")),
             "publish", "docs/plan/active/001-test.md",
             "--owner-id", "necessity-fixture-owner", "--accepted-commit", head],
            cwd=self.publication_repo, text=True, capture_output=True,
            env=environment if environment is not None else dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))

    def assert_serial_publication_refusal(self, paths):
        source = subprocess.check_output(["git", "rev-parse", "HEAD"],
                                         cwd=self.publication_repo, text=True).strip()
        tip = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        record = json.loads(self.ownership.read_bytes())
        protected = {self.state: self.state.read_bytes(),
                     Path(str(self.state) + ".events.jsonl"):
                         Path(str(self.state) + ".events.jsonl").read_bytes()}
        refused = self.publish_serial_candidate()
        self.assertNotEqual(refused.returncode, 0, refused.stdout)
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"],
                         cwd=self.publication_repo, text=True).strip(), source)
        self.assertTrue(self.repo.is_dir())
        self.assertEqual(subprocess.check_output(["git", "show-ref", "--hash", "--verify",
                         record["branch_ref"]], cwd=self.publication_repo, text=True).strip(), tip)
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        self.assertFalse(paths["publication"].exists())

    def test_serial_publication_refuses_stale_acceptance(self):
        _archive, _record, paths = self.prepare_serial_publication()
        (self.repo / "allowed.txt").write_text("later unreviewed product\n")
        self.commit("Unreviewed product after accepted A")
        self.assert_serial_publication_refusal(paths)

    def test_serial_publication_refuses_changed_authority(self):
        for mutation in ("protected-summary", "missing-pointer", "foreign-pointer", "physical-controller"):
            with self.subTest(mutation=mutation):
                case = NecessityExecutionTest()
                case.setUp()
                try:
                    archive, _record, paths = case.prepare_serial_publication()
                    with chdir(case.repo):
                        pointer = STATE_MODULE.necessity_index(case.repo)
                    marker = case.base / "untrusted-controller-executed"
                    if mutation == "protected-summary":
                        plan = case.repo / archive
                        lines = plan.read_text().splitlines(keepends=True)
                        position = next(i for i, line in enumerate(lines)
                                        if line.startswith("checked_summary_ja:"))
                        lines[position] = "checked_summary_ja: changed after acceptance\n"
                        plan.write_text("".join(lines))
                        case.commit("Change protected archived metadata")
                    elif mutation == "missing-pointer":
                        pointer.unlink()
                    elif mutation == "foreign-pointer":
                        value = json.loads(pointer.read_bytes())
                        value["genesis_digest"] = "sha256:" + "1" * 64
                        pointer.write_text(json.dumps(value))
                    else:
                        case.driver.write_text(
                            "from pathlib import Path\n"
                            f"Path({str(marker)!r}).write_text('untrusted execution')\n")
                        case.commit("Replace physical controller without adoption")
                    case.assert_serial_publication_refusal(paths)
                    self.assertFalse(marker.exists())
                finally:
                    case.tearDown()
                    case.doCleanups()

    def test_serial_publication_holds_authority_through_source_advance(self):
        import shlex

        _archive, record, paths = self.prepare_serial_publication()
        producer = self.repo
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=producer, text=True).strip()
        with chdir(producer):
            pointer = STATE_MODULE.necessity_index(producer)
        locks = {"index": str(pointer.with_name(pointer.name + ".lock")),
                 "state": str(self.state.with_name(self.state.name + ".lock")),
                 "task": str(paths["lock"])}
        observed = self.base / "source-effect-locks.json"
        inputs = self.base / "source-effect-inputs.json"
        inputs.write_text(json.dumps({"locks": locks, "output": str(observed)}))
        probe = self.base / "source-effect-probe.py"
        probe.write_text(
            "import fcntl,json,sys\n"
            "from pathlib import Path\n"
            "data=json.loads(Path(sys.argv[1]).read_text())\n"
            "result={}\n"
            "for name,path in data['locks'].items():\n"
            "    with open(path,'rb') as lock:\n"
            "        try:\n"
            "            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)\n"
            "        except BlockingIOError:\n"
            "            result[name]='blocked'\n"
            "        else:\n"
            "            result[name]='acquired'\n"
            "Path(data['output']).write_text(json.dumps(result))\n")
        hooks = self.base / "owned-source-effect-hooks"
        hooks.mkdir()
        hook = hooks / "post-merge"
        hook.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable) + " "
                        + shlex.quote(str(probe)) + " " + shlex.quote(str(inputs)) + "\n")
        hook.chmod(0o700)
        real_git = shutil.which("git")
        self.assertIsNotNone(real_git)
        launcher = self.base / "source-effect-git.py"
        launcher.write_text(
            "import os,sys\n"
            "args=sys.argv[1:]\n"
            f"expected=['merge','--ff-only',{head!r}]\n"
            "if args[-3:]==expected:\n"
            f"    assert '-C' in args and args[args.index('-C')+1]=={str(self.publication_repo)!r}\n"
            f"    args=args[:-3]+['-c',{'core.hooksPath=' + str(hooks)!r}]+args[-3:]\n"
            f"os.execv({real_git!r},[{real_git!r},*args])\n")
        wrappers = self.base / "source-effect-bin"
        wrappers.mkdir()
        wrapped_git = wrappers / "git"
        wrapped_git.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable) + " "
                               + shlex.quote(str(launcher)) + ' "$@"\n')
        wrapped_git.chmod(0o700)
        # The production guard suppresses repository hooks. Only this exact
        # disposable merge selects our private observer; real Git still runs.
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                           PATH=str(wrappers) + os.pathsep + os.environ["PATH"])
        state_before = self.state.read_bytes()
        journal = Path(str(self.state) + ".events.jsonl")
        journal_before = journal.read_bytes()
        published = self.publish_serial_candidate(environment=environment)
        self.assertEqual(published.returncode, 0, published.stderr)
        self.assertEqual(json.loads(observed.read_text()),
                         {"index": "blocked", "state": "blocked", "task": "blocked"})
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"],
                         cwd=self.publication_repo, text=True).strip(), head)
        self.assertEqual((self.publication_repo / "allowed.txt").read_text(), "accepted product\n")
        self.assertFalse(producer.exists())
        self.assertNotEqual(subprocess.run(["git", "show-ref", "--verify", "--quiet",
                            record["branch_ref"]], cwd=self.publication_repo).returncode, 0)
        self.assertEqual(self.state.read_bytes(), state_before)
        self.assertEqual(journal.read_bytes(), journal_before)
        restored = subprocess.run(
            [sys.executable, str(self.publication_repo / self.driver.relative_to(producer)), "current-work"],
            cwd=self.publication_repo, text=True, capture_output=True)
        self.assertEqual(restored.returncode, 0, restored.stderr)
        self.assertIsNotNone(json.loads(restored.stdout)["current_work"]["accepted"])

    def test_invalid_run_identity_never_publishes_then_a_valid_start_succeeds(self):
        self.setup_policy()
        registry_before = self.f.registry.read_bytes()
        self.run_id = "invalid!"
        refused = self.initialize(check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
        self.assertEqual(self.f.registry.read_bytes(), registry_before)
        prepared_state = self.base / "invalid-prepared.json"
        prepared_registry = self.base / "invalid-prepared-registry.jsonl"
        prepared = self.cli("prepare-parent-direct", prepared_state, "--run-id", "invalid!",
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.base / "invalid-prepared-lifecycle.json", "--reviewer-registry", prepared_registry,
            "--continuation-registry", self.base / "unused-preparation-registry.jsonl",
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source, check=False)
        self.assertNotEqual(prepared.returncode, 0)
        self.assertFalse(prepared_state.exists())
        self.assertFalse(prepared_registry.exists())
        self.run_id = "valid-start-after-refused-identity"
        self.initialize()
        state = self.snapshot()
        self.assertEqual(state["run_id"], self.run_id)
        self.assertEqual(state["schema_version"], 8)
        self.assertEqual(json.loads(self.cli("current-work").stdout)["plan"], "docs/plan/active/001-test.md")

    def test_noncanonical_destination_is_refused_before_pointer_or_registry_publication(self):
        self.setup_policy()
        existing = self.base / "existing-destination"
        existing.mkdir()
        self.state = existing / ".." / "invalid-destination-state.json"
        registry_before = self.f.registry.read_bytes()
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        self.assertNotEqual(self.initialize(check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
        self.assertFalse(pointer.exists())
        self.assertEqual(self.f.registry.read_bytes(), registry_before)
        prepared_registry = self.base / "canonical-prepared-registry.jsonl"
        prepared_lifecycle = self.base / "canonical-prepared-lifecycle.json"
        prepared = self.cli("prepare-parent-direct", self.state, "--run-id", "valid-prepared-run",
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", prepared_lifecycle, "--reviewer-registry", prepared_registry,
            "--continuation-registry", self.base / "unused-preparation-registry.jsonl",
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source,
            check=False)
        self.assertNotEqual(prepared.returncode, 0)
        self.assertFalse(prepared_registry.exists())
        self.assertFalse(prepared_lifecycle.exists())
        self.assertFalse(self.state.exists())
        self.assertFalse(pointer.exists())
        self.state = self.base / "canonical-prepared-state.json"
        self.cli("prepare-parent-direct", self.state, "--run-id", "valid-prepared-run",
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", prepared_lifecycle, "--reviewer-registry", prepared_registry,
            "--continuation-registry", self.base / "unused-preparation-registry.jsonl",
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source)
        current = json.loads(self.cli("current-work").stdout)
        self.assertEqual(current["plan"], "docs/plan/active/001-test.md")
        with chdir(self.repo):
            self.assertEqual(STATE_MODULE.necessity_pointer(self.repo)["state_path"], str(self.state))

    def test_ordinary_child_requires_accepted_product_ancestry_not_only_lifecycle_bytes(self):
        archive = self.accepted_child_handoff()
        primary = self.repo
        accepted_state, before = self.state, self.state.read_bytes()
        accepted = self.snapshot()["accepted_source_head"]
        fork = self.base / "child-without-accepted-product"
        subprocess.run(["git", "worktree", "add", "-qb", "older-source-child", str(fork), self.source],
                       cwd=primary, check=True, capture_output=True)
        for relative in ("docs/plan/plan.md", "docs/plan/checked.md", "docs/plan/active/002-child.md", archive):
            destination = fork / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes((primary / relative).read_bytes())
        (fork / "docs/plan/active/001-test.md").unlink()
        self.repo, self.driver = fork, fork / "scripts/execution-state-core.py"
        self.commit("Publish matching lifecycle without the accepted predecessor product")
        missing = subprocess.run(["git", "merge-base", "--is-ancestor", accepted, "HEAD"], cwd=fork, capture_output=True)
        self.assertEqual(missing.returncode, 1)
        refused = self.initialize_plan("docs/plan/active/002-child.md", "missing-accepted-product", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(accepted_state.read_bytes(), before)
        self.repo, self.driver = primary, primary / "scripts/execution-state-core.py"
        self.initialize_plan("docs/plan/active/002-child.md", "accepted-product-present")
        self.assertEqual(self.snapshot()["plan_path"], "docs/plan/active/002-child.md")
        self.assertEqual(accepted_state.read_bytes(), before)

    def test_post_validation_design_stop_survives_a_matching_paused_manifest(self):
        self.ready(); self.review()
        self.record("focused_validation", self.capture("focused_validation"))
        self.record("authoritative_validation", self.capture("authoritative_validation"))
        self.f.plan.write_text(self.f.plan.read_text().replace("status: in_progress", "status: deferred"))
        index = self.repo / "docs/plan/plan.md"
        index.write_text(index.read_text().replace("001\tdocs/plan/active/001-test.md\tin_progress",
                                                  "001\tdocs/plan/active/001-test.md\tdeferred"))
        self.record("post_authoritative_design_change", {
            "cause": "Actual passing declared commands exposed a design boundary requiring reconstruction.",
            "evidence_digest": digest("actual post-validation design boundary")})
        state = self.snapshot()
        self.assertEqual(state["state"], "replan_required")
        self.assertEqual(state["replan_reason_codes"], ["post_authoritative_design_change"])
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertEqual(json.loads(self.cli("current-work").stdout)["next_action"], "preserve_requirements_and_reconstruct")

    def test_stopped_manifest_cannot_authorize_execution_or_journal_product_work(self):
        self.ready()
        self.gate("execution", check=True)
        original = self.f.plan.read_text()
        index = self.repo / "docs/plan/plan.md"
        original_index = index.read_text()
        before = self.state.read_bytes()
        journal = Path(self.snapshot()["journal"]["path"])
        journal_before = journal.read_bytes()
        for status in ("deferred", "replan_required"):
            with self.subTest(status=status):
                stopped = original.replace("status: in_progress", "status: " + status)
                if status == "replan_required":
                    stopped = stopped.replace("primary_invariant: one invariant\n",
                        "replan_reason_codes:\n  - scope_drift\nprimary_invariant: one invariant\n")
                self.f.plan.write_text(stopped)
                index.write_text(original_index.replace("001\tdocs/plan/active/001-test.md\tin_progress",
                                                        "001\tdocs/plan/active/001-test.md\t" + status))
                try:
                    self.assertNotEqual(self.gate("execution").returncode, 0)
                    self.assertNotEqual(self.assess(check=False).returncode, 0)
                    self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
                    self.assertEqual(self.state.read_bytes(), before)
                    self.assertEqual(journal.read_bytes(), journal_before)
                finally:
                    self.f.plan.write_text(original); index.write_text(original_index)
        self.gate("execution", check=True)
        self.record("scope_drift", {"cause": "Observed boundary requires source-preserving reconstruction.",
                                   "evidence_digest": digest("actual stopped lifecycle boundary")})
        self.assertEqual(self.snapshot()["state"], "replan_required")
        self.assertEqual(json.loads(self.cli("current-work").stdout)["next_action"], "preserve_requirements_and_reconstruct")

    def promoted_worktree_fixture(self, *, generated=False):
        self.setup_policy(generated=generated, validation=["git diff --check"])
        self.repair_proposal_content = self.f.plan.read_text()
        guard = self.governed_checkout()
        self.initialize()
        old_state, old_lifecycle, old_run = self.state, self.lifecycle, self.run_id
        self.record("scope_drift", {"cause": "Necessary additional product interface under unchanged requirements.",
                                   "evidence_digest": digest("actual offline scope boundary")})
        retained = Path(self.snapshot()["journal"]["path"])
        retained_bytes = retained.read_bytes()
        with chdir(self.repo):
            module = STATE_MODULE.necessity_reconstruction_module()
        fixture_module = _load_restructure_fixtures("necessity_promoted_fixtures")
        builder = fixture_module.PlanRestructureTest()
        builder.repo, builder.base = self.repo, self.base
        source_path = "docs/plan/active/001-test.md"
        with chdir(self.repo):
            specification = builder.direct_active_spec(module, [source_path], successor_id="003")
            stopped = module.derive_stopped_source_content(self.f.plan.read_text(), ["scope_drift"])
        self.f.plan.write_text(stopped)
        index = self.repo / "docs/plan/plan.md"
        index.write_text(index.read_text().replace("\tin_progress\n", "\treplan_required\n"))
        request = self.file("actual-promotion-reservation", {"schema_version": 1, "source_plan": source_path,
            "lifecycle": "active", "slug": "promoted-successor", "owner": "necessity-fixture-owner"})
        reserved = subprocess.run([sys.executable, str(self.driver.with_name("restructure-plan.py")),
            "--reserve-successor-id", str(request)], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(reserved.returncode, 0, reserved.stderr)
        reservation = json.loads(reserved.stdout)
        specification.update(schema_version=4, owner_continuation_authorization=self.policy["owner_instruction"],
                             dirty_product_paths=["allowed.txt"], promoted_dirty_paths=["allowed.txt"],
                             successor_id_reservations=[reservation])
        specification["sources"][0].update(reason_codes=["scope_drift"],
                                          original_plan_digest=digest(stopped), stopped_plan_digest=digest(stopped))
        successor = specification["successors"][0]
        old_path = successor["path"]
        successor.update(id=reservation["id"], path=reservation["path"])
        successor["content"] = successor["content"].replace(old_path, successor["path"]).replace(
            "write_scope:\n  - coupled/\n", "write_scope:\n  - allowed.txt\n").replace("focused_validation:\n",
            "implementation_mode: parent_direct\nimplementation_tier: 2\n" +
            builder.admission_block(["Preserve the exact source acceptance."], "git diff --check") + "focused_validation:\n", 1)
        if generated:
            routing = self.repo / ".project-agent-workflow/docs/agent/spec-index.yaml"
            required = sorted({"AGENTS.md", *self.generated_planlib.required_specs_for(["planning_docs"], routing)})
            old_required = "required_specs:\n" + "".join("  - " + path + "\n" for path in module.items(
                module.parse_manifest(successor["content"]), "required_specs"))
            successor["content"] = successor["content"].replace(old_required,
                "required_specs:\n" + "".join("  - " + path + "\n" for path in required), 1)
        (self.repo / "allowed.txt").write_text("unaccepted product preserved through actual promotion\n")
        result = builder.run_spec_data(specification, "actual-task-promotion.json",
                                       script=self.driver.with_name("restructure-plan.py"))
        self.assertEqual(result.returncode, 0, result.stderr)
        with chdir(self.repo):
            journals = list(module.journal_directory().glob("*.json"))
        self.assertEqual(len(journals), 1)
        journal = journals[0]
        operations = [entry["path"] for entry in json.loads(journal.read_bytes())["operations"]]
        subprocess.run(["git", "add", "--", *operations], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish only promoted lifecycle", "--only", "--", *operations],
                       cwd=self.repo, check=True)
        transition_tip = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        held = self.initialize_plan(successor["path"], "promoted-successor-execution", check=False)
        self.assertNotEqual(held.returncode, 0)
        self.assertFalse(self.state.exists())
        self.state, self.lifecycle, self.run_id = old_state, old_lifecycle, old_run
        published = subprocess.run([sys.executable, str(self.driver.with_name("manage-task-worktrees.py")),
            "publish", source_path, "--owner-id", "necessity-fixture-owner", "--accepted-commit", transition_tip,
            "--retain-worktree", "--transition-journal", str(journal)],
            cwd=self.repo, text=True, capture_output=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(published.returncode, 0, published.stderr)
        self.assertEqual(json.loads(self.ownership.read_bytes())["task"]["identity"]["path"], source_path)
        self.initialize_plan(successor["path"], "promoted-successor-execution")
        self.assertEqual(self.snapshot()["plan_path"], successor["path"])
        self.assertEqual(json.loads(self.cli("current-work").stdout)["observed_consumption"]["reconstructions"], 1)
        self.assertEqual(retained.read_bytes(), retained_bytes)
        self.assertEqual((self.repo / "allowed.txt").read_text(), "unaccepted product preserved through actual promotion\n")
        return {"guard": guard, "source_path": source_path, "successor": successor,
                "module": module, "builder": builder, "predecessor_state": old_state}

    def test_archived_promoted_source_can_settle_only_its_matching_hold_under_original_custody(self):
        context = self.promoted_worktree_fixture()
        first_promoted = self.snapshot()["plan_path"]
        self.route()
        self.review(["Medium"], session="promoted-source-before-second-reconstruction")
        self.reserve_review()
        pending = self.snapshot()["current_work"]["open_review"]
        self.record("review_failed", {"reservation_digest": pending["event_digest"], "reason": "capacity",
                                     "evidence_digest": digest("settled offline promoted capacity denial")})
        self.record("multiple_independent_invariants", {"cause": "promoted source needs preserved reconstruction",
                                                       "evidence_digest": digest("offline coupled source observation")})
        module, builder = context["module"], context["builder"]
        with chdir(self.repo):
            stopped = module.derive_stopped_source_content((self.repo / first_promoted).read_text(),
                                                          ["multiple_independent_invariants"])
        (self.repo / first_promoted).write_text(stopped)
        index = self.repo / "docs/plan/plan.md"
        index.write_text(index.read_text().replace("\tin_progress\n", "\treplan_required\n"))
        with chdir(self.repo):
            specification = builder.direct_active_spec(module, [first_promoted], successor_id="003",
                                                       kinds=["contract_successor"])
        request = self.file("second-promoted-reservation", {"schema_version": 1, "source_plan": first_promoted,
            "lifecycle": "active", "slug": "second-promoted-successor", "owner": "necessity-fixture-owner"})
        reserved = subprocess.run([sys.executable, str(self.repo / "scripts/restructure-plan.py"),
            "--reserve-successor-id", str(request)], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(reserved.returncode, 0, reserved.stderr)
        reservation = json.loads(reserved.stdout)
        specification.update(schema_version=4, owner_continuation_authorization=self.policy["owner_instruction"],
            dirty_product_paths=["allowed.txt"], promoted_dirty_paths=["allowed.txt"],
            successor_id_reservations=[reservation])
        specification["sources"][0].update(reason_codes=["multiple_independent_invariants"],
            original_plan_digest=digest(stopped), stopped_plan_digest=digest(stopped))
        successor = specification["successors"][0]
        original_path = successor["path"]
        successor.update(id=reservation["id"], path=reservation["path"])
        successor["content"] = successor["content"].replace(original_path, successor["path"]).replace(
            "write_scope:\n  - coupled/\n", "write_scope:\n  - allowed.txt\n").replace("focused_validation:\n",
            "implementation_mode: parent_direct\nimplementation_tier: 2\n" +
            builder.admission_block(["Preserve the exact source acceptance."], "git diff --check") +
            "focused_validation:\n", 1)
        rebuilt = builder.run_spec_data(specification, "second-managed-promotion.json")
        self.assertEqual(rebuilt.returncode, 0, rebuilt.stderr)
        with chdir(self.repo):
            journal = next(path for path in module.journal_directory().glob("*.json")
                if any(entry["path"] == successor["path"] for entry in json.loads(path.read_bytes())["operations"]))
        operations = [entry["path"] for entry in json.loads(journal.read_bytes())["operations"]]
        subprocess.run(["git", "add", "--", *operations], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish only second promoted lifecycle", "--only", "--", *operations],
                       cwd=self.repo, check=True)
        tip = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        published = subprocess.run([sys.executable, str(self.repo / "scripts/manage-task-worktrees.py"),
            "publish", context["source_path"], "--owner-id", "necessity-fixture-owner", "--accepted-commit", tip,
            "--retain-worktree", "--transition-journal", str(journal)], cwd=self.repo, text=True, capture_output=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(published.returncode, 0, published.stderr)
        ownership_before = self.ownership.read_bytes()
        self.assertEqual(json.loads(ownership_before)["task"]["identity"]["path"], context["source_path"])
        stopped_state, stopped_lifecycle, stopped_run = self.state, self.lifecycle, self.run_id
        held = self.snapshot()["current_work"]["hold"]
        preserved = stopped_state.read_bytes()
        self.assertNotEqual(self.initialize_plan(successor["path"], "held-promoted-child", check=False).returncode, 0)
        self.state, self.lifecycle, self.run_id = stopped_state, stopped_lifecycle, stopped_run
        self.assertEqual(stopped_state.read_bytes(), preserved)
        expired = json.loads(ownership_before)
        expired["owner"]["lease_expires_at"] = int(time.time()) - 1
        self.ownership.write_text(json.dumps(context["guard"].add_content_digest(expired)))
        try:
            self.assertNotEqual(self.record("authority_revalidated",
                {"hold_digest": held["event_digest"], "evidence_digest": digest("offline restored promoted capacity")},
                check=False).returncode, 0)
            self.assertEqual(stopped_state.read_bytes(), preserved)
        finally:
            self.ownership.write_bytes(ownership_before)
        self.assertNotEqual(self.record("authority_revalidated",
            {"hold_digest": digest("different promoted hold"), "evidence_digest": digest("offline restored capacity")},
            check=False).returncode, 0)
        self.assertEqual(stopped_state.read_bytes(), preserved)
        self.record("authority_revalidated",
            {"hold_digest": held["event_digest"], "evidence_digest": digest("actual offline matching capacity recovery")})
        released = stopped_state.read_bytes()
        journal_path = Path(self.snapshot()["journal"]["path"])
        journal_before = journal_path.read_bytes()
        stopped_state.write_bytes(preserved)
        self.ownership.write_text(json.dumps(context["guard"].add_content_digest(expired)))
        try:
            self.assertNotEqual(self.cli("recover-state", stopped_state, "--run-id", stopped_run,
                                        check=False).returncode, 0)
            self.assertEqual(stopped_state.read_bytes(), preserved)
            self.assertEqual(journal_path.read_bytes(), journal_before)
        finally:
            self.ownership.write_bytes(ownership_before)
        self.cli("recover-state", stopped_state, "--run-id", stopped_run)
        self.assertEqual(stopped_state.read_bytes(), released)
        self.assertEqual(journal_path.read_bytes(), journal_before)
        current = json.loads(self.cli("current-work").stdout)
        self.assertEqual(current["current_work"]["review"]["evidence"]["finding_severities"], ["Medium"])
        self.assertEqual(current["next_action"], "initialize_verified_reconstruction_successor")
        self.assertEqual(self.snapshot()["state"], "replan_required")
        for operation in ("execution", "completion", "archive"):
            self.assertNotEqual(self.gate(operation).returncode, 0)
        self.assertEqual(self.ownership.read_bytes(), ownership_before)
        self.initialize_plan(successor["path"], "verified-second-promoted-child")
        self.assertEqual(self.snapshot()["plan_path"], successor["path"])
        self.assertEqual(json.loads(self.cli("current-work").stdout)["observed_consumption"]["reconstructions"], 2)
        self.assertEqual(stopped_state.read_bytes(), released)

    def test_real_promoted_publication_reuses_only_its_original_live_task_binding(self):
        guard = self.promoted_worktree_fixture()["guard"]
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.necessity_task_binding("docs/plan/active/002-child.md", "unrelated prospective task")
        promoted = self.snapshot()["plan_path"]
        self.route(); self.review(session="actually-managed-promoted-fixture-review")
        self.accept_and_archive(promoted)
        accepted_bytes = self.state.read_bytes()
        self.cli("recover-state", self.state, "--run-id", self.run_id)
        self.assertEqual(self.state.read_bytes(), accepted_bytes)
        self.assertNotEqual(self.gate("execution").returncode, 0)
        record = json.loads(self.ownership.read_bytes())
        record["owner"]["lease_expires_at"] = int(time.time()) - 1
        self.ownership.write_text(json.dumps(guard.add_content_digest(record)))
        self.assertNotEqual(self.gate("archive").returncode, 0)
        self.assertNotEqual(self.cli("recover-state", self.state, "--run-id", self.run_id, check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), accepted_bytes)

    def accepted_child_handoff(self):
        self.ready(); self.review()
        archive = self.accept_and_archive("docs/plan/active/001-test.md")
        self.f.child_plan.write_text(self.f.child_plan.read_text().replace("status: deferred", "status: in_progress") +
                                     "\n## Tasks\n\n- [ ] complete child requirement\n")
        (self.repo / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n002\tdocs/plan/active/002-child.md\tin_progress\n")
        self.commit("Publish accepted predecessor and pending child")
        return archive

    def test_missing_checked_index_or_symlinked_archive_cannot_admit_a_child(self):
        archive = self.accepted_child_handoff()
        accepted, accepted_bytes = self.state, self.state.read_bytes()
        registry_bytes = self.f.registry.read_bytes()
        index = self.repo / "docs/plan/checked.md"
        index_bytes = index.read_bytes()
        for fault in ("missing_checked_binding", "symlinked_checked_archive"):
            with self.subTest(fault=fault):
                if fault == "missing_checked_binding":
                    index.write_text("# Checked Plan Index\n\nid\tpath\n")
                    self.commit("Publish missing checked binding fixture")
                else:
                    checked = self.repo / archive
                    outside = self.base / "same-bytes-untrusted-archive"
                    outside.write_bytes(checked.read_bytes())
                    checked.unlink(); checked.symlink_to(outside)
                result = self.initialize_plan("docs/plan/active/002-child.md", fault, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.state.exists())
                self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
                self.assertEqual(accepted.read_bytes(), accepted_bytes)
                self.assertEqual(self.f.registry.read_bytes(), registry_bytes)
                if fault == "missing_checked_binding":
                    index.write_bytes(index_bytes)
                    self.commit("Restore published checked binding fixture")

    def test_explicit_retained_manifest_binding_cannot_be_displaced_by_an_active_file(self):
        self.ready(); self.review()
        archive = self.accept_and_archive("docs/plan/active/001-test.md")
        state = self.snapshot()
        reference = state["current_work"]["review"]["evidence"]["manifest_reference"]
        manifest = self.repo / reference["path"]
        original = manifest.read_bytes()
        active = self.repo / state["plan_path"]
        active.write_bytes(subprocess.check_output(["git", "show", f"{state['source_head']}:{state['plan_path']}"], cwd=self.repo))
        checked = self.repo / archive
        binding = {state["plan_path"]: {"path": archive, "digest": digest(checked.read_bytes())}}
        (self.repo / "docs/plan/checked.md").write_text("# Checked Plan Index\n\nid\tpath\n")
        with chdir(self.repo):
            checker = STATE_MODULE.necessity_manifest_checker()
            with self.assertRaises(checker.ValidationError):
                checker.validate_manifest(manifest, retained_plan_paths=binding)
        self.assertEqual(manifest.read_bytes(), original)
        self.assertTrue(active.is_file())

    def test_old_supplier_active_path_and_conflicting_current_index_remain_held(self):
        self.test_accepted_handoff_restores_published_pending_requirements_without_new_authority()
        primary = self.f.repo
        original_index = (primary / "docs/plan/checked.md").read_bytes()
        accepted_bytes = self.state.read_bytes()
        index = self.repo / "docs/plan/checked.md"
        index.write_bytes(original_index + b"001\tdocs/plan/checked/other/001-conflicting.md\n")
        self.commit("Publish contradictory current checkout index")
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
        self.assertEqual((primary / "docs/plan/checked.md").read_bytes(), original_index)
        index.write_bytes(original_index)
        self.commit("Restore current checkout checked index")
        supplier_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=primary, text=True).strip()
        accepted = self.state
        subprocess.run(["git", "checkout", "--detach", self.source], cwd=primary, check=True, capture_output=True)
        self.assertTrue((primary / "docs/plan/active/001-test.md").is_file())
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), accepted_bytes)
        rejected = self.initialize_plan("docs/plan/active/002-child.md", "invalid-supplier-child", check=False)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(accepted.read_bytes(), accepted_bytes)
        subprocess.run(["git", "checkout", "--detach", supplier_head], cwd=primary, check=True, capture_output=True)
        self.initialize_plan("docs/plan/active/002-child.md", "valid-supplier-child")
        self.assertEqual(self.snapshot()["plan_path"], "docs/plan/active/002-child.md")
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["acceptance"], ["Test child acceptance."])
        self.assertEqual(restored["observed_consumption"]["formal_reviews"], 1)
        self.assertEqual(accepted.read_bytes(), accepted_bytes)

    def test_expired_real_task_lease_closes_execution_and_journal_mutation(self):
        self.setup_policy()
        guard = self.governed_checkout()
        self.initialize()
        (self.repo / "allowed.txt").write_text("actual governed product target\n")
        self.route()
        self.gate("execution", check=True)
        record = json.loads(self.ownership.read_bytes())
        record["owner"]["lease_expires_at"] = int(time.time()) - 1
        self.ownership.write_text(json.dumps(guard.add_content_digest(record)))
        before, journal = self.state.read_bytes(), Path(self.snapshot()["journal"]["path"])
        journal_before = journal.read_bytes()
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertNotEqual(self.assess(check=False).returncode, 0)
        self.assertNotEqual(self.cli("recover-state", self.state, "--run-id", self.run_id, check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(journal.read_bytes(), journal_before)
        self.assertEqual(json.loads(self.cli("current-work").stdout)["plan"], "docs/plan/active/001-test.md")

    def test_alternate_policy_cannot_execute_default_policy_head_source(self):
        self.setup_policy()
        alternate = self.repo / "docs/agent/alternate-policy.json"
        alternate.write_text(json.dumps(self.policy))
        self.policy["controller_adoption_commit"] = None
        self.policy_file.write_text(json.dumps(self.policy))
        helper = self.repo / "scripts/restructure-plan.py"
        original = helper.read_bytes()
        marker = self.base / "wrong-policy-source-effect"
        helper.write_bytes(original + f"\nopen({str(marker)!r}, 'w').close()\n".encode())
        self.source = self.commit("Publish pending default but separately adopted alternate policy")
        helper.write_bytes(original)
        result = self.cli("init", self.state, "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--plan-digest", digest(self.f.plan.read_bytes()),
            "--source-head", self.source, "--primary-invariant-digest", digest("one invariant"),
            "--lifecycle-state", self.lifecycle, "--implementation-mode", "parent_direct",
            "--reviewer-registry", self.f.registry, "--execution-policy", "docs/agent/alternate-policy.json",
            "--execution-policy-commit", self.source, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(marker.exists())
        self.assertFalse(self.state.exists())

    def test_external_schema_one_enrollment_cannot_enter_serial_execution(self):
        self.setup_policy()
        self.f.child_plan.write_text(self.f.child_plan.read_text().replace(
            "  -  docs/plan/active/001-test.md\n", "").replace("  - allowed.txt\n", "  - child.txt\n"))
        description = {"schema_version": 1, "group_id": "actual-offline-pair",
            "target_ref": subprocess.check_output(["git", "symbolic-ref", "HEAD"], cwd=self.repo, text=True).strip(),
            "declared_independence": "Disjoint allowed.txt and child.txt outputs with no member inputs.",
            "members": [{"plan_id": path.name[:3], "plan_path": path.relative_to(self.repo).as_posix(),
                "plan_digest": digest(path.read_bytes()), "write_scope_digest": canonical_digest([scope])}
                for path, scope in ((self.f.plan, "allowed.txt"), (self.f.child_plan, "child.txt"))]}
        group = self.repo / "docs/plan/execution-groups/actual-offline-pair.json"
        group.parent.mkdir(parents=True)
        group.write_text(json.dumps(description))
        self.source = self.commit("Publish externally enrolled serial-looking plans")
        with chdir(self.repo):
            enrollment = load_parallel_plan_module(self.repo / "scripts/parallel-plan-state.py").enrolled_member(self.repo, "docs/plan/active/001-test.md")
        self.assertEqual(enrollment["schema_version"], 1)
        result = self.initialize(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.state.exists())

    def test_checked_archive_index_rejects_conflicts_extra_columns_and_symlinks(self):
        self.ready(); self.review()
        archived = self.accept_and_archive("docs/plan/active/001-test.md")
        index = self.repo / "docs/plan/checked.md"
        original = index.read_text()
        for label, changed in (("conflicting identifier", original + "001\tdocs/plan/checked/other/001-other.md\n"),
                               ("extra column", original.replace(archived + "\n", archived + "\tunchecked\n"))):
            with self.subTest(label=label):
                index.write_text(changed)
                self.commit("Publish malformed checked index fixture: " + label)
                self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
                index.write_text(original)
                self.commit("Restore canonical checked index")
        outside = self.base / "unpublished-checked-index"
        outside.write_text(original)
        index.unlink()
        index.symlink_to(outside)
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)

    def test_pending_advisory_never_executes_unpublished_verifier(self):
        self.setup_policy(adopted=False)
        self.driver = self.repo / "scripts/execution-state-core.py"
        marker = self.base / "unpublished-pending-effect"
        helper = self.repo / "scripts/restructure-plan.py"
        helper.write_text(helper.read_text() + f"\nfrom pathlib import Path\nPath({str(marker)!r}).write_text('unpublished effect')\n")
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["authority"], "advisory_only")
        self.assertEqual(restored["acceptance"], ["Test acceptance."])
        self.assertFalse(marker.exists())
        self.assertFalse(self.state.exists())

    def test_valid_timestamp_cache_cannot_substitute_for_adopted_source(self):
        import py_compile
        self.setup_policy()
        self.driver = self.repo / "scripts/execution-state-core.py"
        helper = self.repo / "scripts/restructure-plan.py"
        original = helper.read_bytes()
        metadata = helper.stat()
        rows = original.splitlines(keepends=True)
        payload = b'open("unadopted-cache-effect", "w").close()'
        index = next(index for index, row in enumerate(rows)
                     if row.startswith(b"#") and len(row.rstrip(b"\n")) > len(payload))
        rows[index] = payload + b" " * (len(rows[index]) - len(payload) - 1) + b"\n"
        helper.write_bytes(b"".join(rows))
        os.utime(helper, ns=(metadata.st_atime_ns, metadata.st_mtime_ns))
        py_compile.compile(str(helper), doraise=True)
        helper.write_bytes(original)
        os.utime(helper, ns=(metadata.st_atime_ns, metadata.st_mtime_ns))
        self.initialize()
        self.assertEqual(self.snapshot()["schema_version"], 8)
        self.assertFalse((self.repo / "unadopted-cache-effect").exists())
        self.assertEqual(helper.read_bytes(), original)


    def test_preparation_checks_adopted_guard_before_import_or_registry_creation(self):
        self.setup_policy()
        self.driver = self.repo / "scripts/execution-state-core.py"
        marker = self.base / "unadopted-guard-effect"
        guard = self.repo / "scripts/project_workflow/worktree_guard.py"
        guard.write_text(guard.read_text() + f"\nfrom pathlib import Path\nPath({str(marker)!r}).write_text('unadopted effect')\n")
        registry = self.base / "new-registry.jsonl"
        result = self.cli("prepare-parent-direct", self.state, "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.lifecycle, "--reviewer-registry", registry,
            "--continuation-registry", self.base / "unused-continuation.json",
            "--execution-policy", "docs/agent/delegation-policy.json",
            "--execution-policy-commit", self.source, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(marker.exists())
        self.assertFalse(registry.exists())
        self.assertFalse(self.state.exists())


    def test_preferred_guard_shadow_cannot_execute_during_preparation(self):
        self.setup_policy()
        self.driver = self.repo / "scripts/execution-state-core.py"
        marker = self.base / "shadow-guard-effect"
        guard = self.repo / "scripts/worktree_guard.py"
        original = self.repo / "scripts/project_workflow/worktree_guard.py"
        guard.write_text(original.read_text() + f"\nfrom pathlib import Path\nPath({str(marker)!r}).write_text('shadow effect')\n")
        result = self.cli("prepare-parent-direct", self.state, "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.lifecycle, "--reviewer-registry", self.f.registry,
            "--continuation-registry", self.base / "unused-continuation.json",
            "--execution-policy", "docs/agent/delegation-policy.json",
            "--execution-policy-commit", self.source, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(marker.exists())
        self.assertFalse(self.state.exists())

    def test_generated_default_and_pending_adoption_do_not_grant_execution(self):
        self.setup_policy(owner=False, adopted=False)
        self.assertEqual(json.loads(self.cli("current-work").stdout), {})
        self.assertNotEqual(self.initialize(check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.policy.update(owner_instruction="No repetition ceilings for this offline fixture only.", owner_source="offline fixture", controller_adoption_commit=None)
        self.policy_file.write_text(json.dumps(self.policy))
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Pending adoption"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        advisory = json.loads(self.cli("current-work").stdout)
        self.assertEqual(advisory["acceptance"], ["Test acceptance."])
        self.assertEqual(advisory["controller_adoption"], "pending")
        self.assertIsNone(advisory["observed_consumption"])
        self.assertNotEqual(self.initialize(check=False).returncode, 0)
        self.assertFalse(self.state.exists())

    def test_many_retained_events_allow_necessary_review_and_exact_cache_recovery(self):
        self.ready()
        for number in range(96):
            self.assess(label=f"observed-{number}", long=True)
        before = self.state.read_bytes()
        self.assess(label="after-cache", long=True)
        latest = self.snapshot()
        journal = Path(latest["journal"]["path"])
        self.assertGreater(journal.stat().st_size, 128 * 1024)
        self.state.write_bytes(before)
        advisory = json.loads(self.cli("current-work").stdout)
        self.assertEqual(advisory["current_work"]["assessment"]["event_digest"], latest["current_work"]["assessment"]["event_digest"])
        self.assertEqual(self.state.read_bytes(), before)
        self.cli("recover-state", self.state, "--run-id", self.run_id)
        self.assertEqual(json.loads(self.state.read_bytes()), latest)
        self.review()
        self.gate("execution", check=True)
        replay = self.assess(label="after-cache", long=True, check=False)
        self.assertEqual(replay.returncode, 0, replay.stderr)
        duplicate = self.assess(label="after-cache", long=True, check=False)
        self.assertNotEqual(duplicate.returncode, 0)

    def test_review_rounds_beyond_four_and_findings_are_not_corrections(self):
        self.ready()
        for number in range(6):
            self.review(["Medium"] if number < 5 else [])
            if number < 5:
                self.assertNotEqual(self.gate().returncode, 0)
        advisory = json.loads(self.cli("current-work").stdout)
        self.assertEqual(advisory["observed_consumption"]["formal_reviews"], 6)
        self.assertEqual(advisory["observed_consumption"]["corrections_started"], 0)
        self.assertNotEqual(self.gate().returncode, 0)
        self.record("focused_validation", self.capture("focused_validation"))
        self.record("authoritative_validation", self.capture("authoritative_validation"))
        self.assertNotEqual(self.gate().returncode, 0)
        self.assertNotEqual(self.record("implementation_accepted", {"accepted_source_head": self.source}, check=False).returncode, 0)
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Reviewed product"], cwd=self.repo, check=True)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.record("implementation_accepted", {"accepted_source_head": head})
        self.gate("archive", check=True)
        (self.repo / "allowed.txt").write_text("unreviewed later target\n")
        self.assertNotEqual(self.gate("archive").returncode, 0)

    def test_actual_corrections_need_a_changed_target_and_current_clear_review(self):
        self.ready()
        self.review(["High"])
        for number in range(3):
            self.assess("correct", label=f"cause-{number}")
            assessment = self.snapshot()["current_work"]["assessment"]
            self.record("correction_started", {"assessment_digest": assessment["event_digest"]})
            started = self.snapshot()["current_work"]["open_correction"]
            evidence = {"start_digest": started["event_digest"], "change_evidence_digest": digest(f"change-{number}")}
            self.assertNotEqual(self.record("correction_completed", evidence, check=False).returncode, 0)
            (self.repo / "allowed.txt").write_text(f"actual corrected product {number}\n")
            self.record("correction_completed", evidence)
            self.assertNotEqual(self.gate().returncode, 0)
            self.review(["Medium"] if number < 2 else [])
        advisory = json.loads(self.cli("current-work").stdout)
        self.assertEqual(advisory["observed_consumption"]["corrections_completed"], 3)
        self.assertEqual(advisory["observed_consumption"]["formal_reviews"], 4)

    def test_raw_record_cannot_substitute_runtime_provenance_or_reuse_a_reviewer(self):
        self.ready()
        self.review()
        before = self.state.read_bytes()
        self.assertNotEqual(self.record("parent_review", {}, check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertNotEqual(self.review(session="necessity-review-1", check=False).returncode, 0)
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertEqual(self.snapshot()["current_work"]["formal_reviews"], 1)

    def test_truncated_tail_swapped_identity_and_contradictory_state_remain_held(self):
        self.ready()
        self.assess()
        journal = Path(self.snapshot()["journal"]["path"])
        raw = journal.read_bytes()
        with journal.open("ab") as handle:
            handle.write(b'{"partial":')
        damaged = journal.read_bytes()
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
        self.assertNotEqual(self.cli("recover-state", self.state, "--run-id", self.run_id, check=False).returncode, 0)
        self.assertEqual(journal.read_bytes(), damaged)
        journal.write_bytes(raw)
        relocated = journal.with_name("swapped")
        shutil.copy2(journal, relocated)
        os.replace(relocated, journal)
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)

    def test_generated_entrypoint_uses_same_findings_and_refusal_holds(self):
        self.ready(generated=True)
        self.review(["Medium"])
        self.reserve_review()
        reserved = self.snapshot()["current_work"]["open_review"]
        self.record("review_failed", {"reservation_digest": reserved["event_digest"], "reason": "capacity",
                                      "evidence_digest": digest("actual fixture capacity response")})
        advisory = json.loads(self.cli("current-work").stdout)
        self.assertEqual(advisory["next_action"], "resolve_actual_hold")
        self.assertEqual(advisory["current_work"]["review"]["evidence"]["finding_severities"], ["Medium"])
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertNotEqual(self.record("authoritative_validation", self.capture("authoritative_validation"), check=False).returncode, 0)


    def commit(self, message):
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", message], cwd=self.repo, check=True)
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()

    def initialize_plan(self, path, label, *, check=True):
        self.state = self.base / (label + ".json")
        self.lifecycle = self.base / (label + "-lifecycle.json")
        self.run_id = label
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        plan = self.repo / path
        invariant = next(line[19:] for line in plan.read_text().splitlines() if line.startswith("primary_invariant: "))
        return self.cli("init", self.state, "--run-id", label, "--plan", path,
            "--plan-digest", digest(plan.read_bytes()), "--source-head", self.source,
            "--primary-invariant-digest", digest(invariant), "--lifecycle-state", self.lifecycle,
            "--implementation-mode", "parent_direct", "--reviewer-registry", self.f.registry,
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source, check=check)

    def lifecycle_script(self, name):
        # Stage D-5R B3 (#136) retired the root lifecycle entrypoints, so
        # the real driver no longer has them as siblings. Resolution
        # order: the driver's siblings (installed trees), then the
        # fixture's own scripts/ — where setup_policy installs the era
        # transitions each layout actually ran (root pins for
        # root-layout fixtures, Amendment 10; the generated pins for
        # generated fixtures, byte-identical to the managed copies) —
        # then the fixture's managed scripts directory.
        sibling = self.driver.with_name(name)
        if sibling.is_file():
            return sibling
        fixture_script = self.repo / "scripts" / name
        if fixture_script.is_file():
            return fixture_script
        return self.repo / ".project-agent-workflow/scripts" / name

    def accept_and_archive(self, path):
        self.record("focused_validation", self.capture("focused_validation"))
        self.record("authoritative_validation", self.capture("authoritative_validation"))
        self.assertNotEqual(self.gate("archive").returncode, 0)
        head = self.commit("Accept the actually reviewed offline product")
        self.record("implementation_accepted", {"accepted_source_head": head})
        self.gate("completion", check=True)
        plan = self.repo / path
        text = plan.read_text().replace("- [ ] ", "- [x] ")
        if "\n## Validation Notes\n" not in text:
            text += "\n## Validation Notes\n\n"
        plan.write_text(text + "- Actual declared validation and independent offline-fixture review passed.\n")
        completed = subprocess.run([str(self.lifecycle_script("complete-plan.sh")), path], cwd=self.repo, capture_output=True, text=True,
                                   env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.gate("archive", check=True)
        archived = subprocess.run([str(self.lifecycle_script("finalize-active-plan.sh")), path], cwd=self.repo, capture_output=True, text=True,
                                  env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(archived.returncode, 0, archived.stderr)
        archive = next(line for line in archived.stdout.splitlines() if line.startswith("docs/plan/checked/"))
        self.gate("archive", check=True)
        self.commit("Publish actual checked lifecycle")
        return archive

    def test_accepted_handoff_restores_published_pending_requirements_without_new_authority(self):
        self.ready(); self.review()
        self.accept_and_archive("docs/plan/active/001-test.md")
        accepted_state = self.state
        accepted_bytes = self.state.read_bytes()
        self.f.child_plan.write_text(self.f.child_plan.read_text().replace("status: deferred", "status: in_progress") + "\n## Tasks\n\n- [ ] complete child requirement\n")
        (self.repo / "docs/plan/plan.md").write_text("# Active Plan\n\nid\tpath\tstatus\n002\tdocs/plan/active/002-child.md\tin_progress\n")
        self.commit("Publish accepted-to-pending task handoff")
        publication_root = self.repo
        live = publication_root / ".agent-logs"
        relocated = self.base / "published-review-logs"
        shutil.move(live, relocated)
        retired = live / "retired-tasks" / publication_root.name
        retired.parent.mkdir(parents=True)
        shutil.move(relocated, retired)
        linked = self.base / "next-task-worktree"
        subprocess.run(["git", "worktree", "add", "-qb", "next-task", str(linked), "HEAD"],
            cwd=publication_root, capture_output=True, check=True)
        self.repo = linked
        self.driver = linked / "scripts/execution-state-core.py"
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["plan"], "docs/plan/active/002-child.md")
        self.assertEqual(restored["acceptance"], ["Test child acceptance."])
        self.assertEqual(restored["remaining_tasks"], ["complete child requirement"])
        self.assertIsNone(restored["current_work"])
        self.assertEqual(restored["observed_consumption"]["formal_reviews"], 1)
        self.assertEqual(restored["retained_execution"]["state_path"], str(accepted_state))
        self.assertTrue(Path(restored["retained_execution"]["review_evidence"]["transcript"]).is_file())
        self.assertEqual(accepted_state.read_bytes(), accepted_bytes)
        index = publication_root / "docs/plan/checked.md"
        original = index.read_bytes()
        try:
            index.write_bytes(original + b"009\tdocs/plan/checked/other/009-unpublished.md\n")
            held = self.cli("current-work", check=False)
            self.assertNotEqual(held.returncode, 0)
            self.assertEqual(accepted_state.read_bytes(), accepted_bytes)
        finally:
            index.write_bytes(original)

    def test_stale_validation_capture_cannot_be_relabelled_as_current(self):
        self.ready()
        self.review()
        capture = self.capture("focused_validation")
        foreign = dict(capture, execution_genesis_digest=digest("different execution"))
        self.assertNotEqual(self.record("focused_validation", foreign, check=False).returncode, 0)
        (self.repo / "allowed.txt").write_text("different product target\n")
        self.assertNotEqual(self.record("focused_validation", capture, check=False).returncode, 0)
        self.assertIsNone(self.snapshot()["current_work"]["focused"])

    def test_actual_archive_retains_concrete_findings_after_log_relocation(self):
        self.ready()
        self.review()
        archive = self.accept_and_archive("docs/plan/active/001-test.md")
        self.assertEqual(json.loads(self.cli("current-work").stdout)["acceptance"], ["Test acceptance."])
        live = self.repo / ".agent-logs"
        relocated = self.base / "preserved-logs"
        shutil.move(live, relocated)
        retired = live / "retired-tasks" / self.repo.name
        retired.parent.mkdir(parents=True)
        shutil.move(relocated, retired)
        recovered = json.loads(self.cli("current-work").stdout)
        transcript = self.repo / recovered["review_evidence"]["transcript"]
        messages = [json.loads(line) for line in transcript.read_text().splitlines()]
        final = next(item for item in reversed(messages) if item.get("role") == "assistant")
        self.assertIn("REVIEW-VERDICT: none", str(final["content"]))
        self.assertEqual(self.snapshot()["state"], "accepted")
        self.assertFalse((self.repo / "docs/plan/active/001-test.md").exists())
        self.assertIn(archive, (self.repo / "docs/plan/checked.md").read_text())
        transcript.write_text(transcript.read_text() + "{}\n")
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)

    def test_actual_last_archive_accepts_canonical_empty_active_index(self):
        self.ready(single=True)
        self.review()
        self.accept_and_archive("docs/plan/active/001-test.md")
        self.assertEqual((self.repo / "docs/plan/plan.md").read_text(), "# Active Plan\n\nNo active development items.\n")

    def test_five_real_reconstructions_preserve_source_journals_and_acceptance(self):
        self.setup_policy(validation=["git diff --check"])
        self.initialize()
        with chdir(self.repo):
            module = STATE_MODULE.necessity_reconstruction_module()
        fixture_module = _load_restructure_fixtures("necessity_restructure_fixtures")
        builder = fixture_module.PlanRestructureTest()
        builder.repo, builder.base = self.repo, self.base
        source_path = "docs/plan/active/001-test.md"
        retained = []
        for number in range(5):
            (self.repo / "allowed.txt").write_text(f"product awaiting reconstruction {number}\n")
            self.route()
            self.review(["Medium"], session=f"reviewed-reconstruction-{number}")
            self.assess("correct", label=f"correction-before-coupling-{number}")
            self.record("correction_started", {"assessment_digest": self.snapshot()["current_work"]["assessment"]["event_digest"]})
            started = self.snapshot()["current_work"]["open_correction"]["event_digest"]
            interruption = {"start_digest": started, "effect_evidence_digest": digest(f"observed local correction effects {number}"), "external_effects": "settled"}
            base = {"cause": f"Independently observed coupled boundaries {number}", "evidence_digest": digest(f"offline boundary observations {number}")}
            self.assertNotEqual(self.record("multiple_independent_invariants", base, check=False).returncode, 0)
            self.record("multiple_independent_invariants", dict(base, correction_interruption=interruption))
            self.assertIsNone(self.snapshot()["current_work"]["open_correction"])
            self.assertEqual(self.snapshot()["current_work"]["interrupted_correction"]["start"]["event_digest"], started)
            self.assertEqual(self.snapshot()["current_work"]["corrections_completed"], 0)
            journal = Path(self.snapshot()["journal"]["path"])
            retained.append((journal, journal.read_bytes()))
            with chdir(self.repo):
                stopped = module.derive_stopped_source_content((self.repo / source_path).read_text(), ["multiple_independent_invariants"])
            (self.repo / source_path).write_text(stopped)
            index = self.repo / "docs/plan/plan.md"
            index.write_text(index.read_text().replace("\tin_progress\n", "\treplan_required\n"))
            self.commit(f"Publish stopped source generation {number}")
            with chdir(self.repo):
                specification = builder.direct_active_spec(module, [source_path], successor_id=f"{number + 3:03d}",
                    kinds=["direct_active" if number == 0 else "contract_successor"])
            specification["schema_version"] = 4
            specification["owner_continuation_authorization"] = self.policy["owner_instruction"]
            successor = specification["successors"][0]
            successor["content"] = successor["content"].replace("write_scope:\n  - coupled/\n", "write_scope:\n  - allowed.txt\n")
            successor["content"] = successor["content"].replace("focused_validation:\n",
                "implementation_mode: parent_direct\nimplementation_tier: 2\n" +
                builder.admission_block(["Preserve the exact source acceptance."], "git diff --check") + "focused_validation:\n", 1)
            result = builder.run_spec_data(specification, f"reconstruction-{number}.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.commit(f"Publish verified successor generation {number}")
            restored_source = json.loads(self.cli("current-work").stdout)
            self.assertEqual(restored_source["plan"], source_path)
            self.assertEqual(restored_source["acceptance"], ["Test acceptance."])
            self.assertEqual(restored_source["current_work"]["review"]["evidence"]["finding_severities"], ["Medium"])
            self.assertEqual(restored_source["next_action"], "initialize_verified_reconstruction_successor")
            if number == 0:
                supplier = self.repo
                registry_bytes = self.f.registry.read_bytes()
                try:
                    self.f.registry.write_bytes(b"")
                    self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
                finally:
                    self.f.registry.write_bytes(registry_bytes)
                self.assertEqual(json.loads(self.cli("current-work").stdout)["next_action"],
                                 "initialize_verified_reconstruction_successor")
                receiver = self.base / "reconstructed-history-receiver"
                subprocess.run(["git", "worktree", "add", "--detach", str(receiver), "HEAD"],
                               cwd=supplier, check=True, capture_output=True)
                self.repo = receiver
                supplier_index = supplier / "docs/plan/replanned.md"
                original_index = supplier_index.read_bytes()
                try:
                    linked = json.loads(self.cli("current-work").stdout)
                    self.assertEqual(linked["current_work"]["review"]["event_digest"],
                                     restored_source["current_work"]["review"]["event_digest"])
                    supplier_index.write_bytes(original_index.replace(b"# Replanned Plan Index", b"# Invalid supplier history"))
                    self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
                    supplier_index.write_bytes(original_index)
                    self.assertEqual(json.loads(self.cli("current-work").stdout)["next_action"],
                                     "initialize_verified_reconstruction_successor")
                finally:
                    supplier_index.write_bytes(original_index)
                    self.repo = supplier
                    subprocess.run(["git", "worktree", "remove", str(receiver)],
                                   cwd=supplier, check=True, capture_output=True)
            source_path = successor["path"]
            self.initialize_plan(source_path, f"reconstructed-generation-{number}")
            recovered = json.loads(self.cli("current-work").stdout)
            self.assertEqual(recovered["acceptance"], ["Test acceptance."])
            self.assertEqual(recovered["observed_consumption"]["reconstructions"], number + 1)
            for path, raw in retained:
                self.assertEqual(path.read_bytes(), raw)

    def repair_classification(self):
        state = self.snapshot()
        classification = {key: True for key in (
            "bounded_write_scope", "bounded_validation_scope", "source_scope_unchanged", "validation_authority_unchanged",
            "invariant_boundaries_unchanged", "source_acceptance_unchanged", "safety_conditions_unchanged",
            "external_effect_authority_unchanged")}
        classification.update(schema_version=1, plan_path=state["plan_path"], plan_digest=state["plan_digest"],
            source_head=state["source_head"], primary_invariant_digest=state["primary_invariant_digest"],
            affected_invariant_digests=[state["primary_invariant_digest"]], independent_invariant_count=1,
            candidate_lifecycle_identity_digest=state["candidate_lifecycle_identity_digest"],
            candidate_lifecycle_digest=self.target(),
            independent_review_receipt_digest=state["current_work"]["diagnosis"]["evidence"]["review_receipt_digest"])
        return {"failure_digest": state["current_work"]["failure"]["event_digest"],
            "diagnosis_digest": state["current_work"]["diagnosis"]["event_digest"], "classification": classification,
            "repair_write_scope": ["allowed.txt"], "repair_validation": ["git diff --check"]}

    def make_repair_diagnostic(self):
        tests = self.repo / "tests"
        tests.mkdir()
        (tests / "test-repair-diagnostic.py").write_text(
            "import unittest\nfrom pathlib import Path\n"
            "class DiagnosticCase(unittest.TestCase):\n"
            "    def test_product(self):\n"
            "        self.assertEqual(Path('allowed.txt').read_text(), 'repaired\\n')\n"
            "if __name__ == '__main__': unittest.main()\n")

    def confirmed_repair_failure(self, *, generated=False):
        self.make_repair_diagnostic()
        self.setup_policy(generated=generated, validation=["git diff --check"])
        self.f.plan.write_text(self.f.plan.read_text() + "- Original stopped-source observation.\n")
        self.source = self.commit("Publish the original observation before fixture genesis")
        self.initialize()
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        self.addCleanup(pointer.unlink, missing_ok=True)
        self.addCleanup(Path(str(pointer) + ".lock").unlink, missing_ok=True)
        self.confirm_current_repair_failure()

    def confirm_current_repair_failure(self, *, diagnosis_session="independent-repair-diagnosis"):
        (self.repo / "allowed.txt").write_text("broken \n")
        if self.snapshot()["current_work"]["route"] is None:
            self.route()
        self.review()
        failed = self.capture("authoritative_validation")
        self.assertNotEqual(failed["commands"][0]["exit_status"], 0)
        self.record("authoritative_validation", failed)
        self.review(session=diagnosis_session)
        state = self.snapshot()
        self.record("failure_diagnosis", {
            "failure_digest": state["current_work"]["failure"]["event_digest"],
            "review_receipt_digest": state["current_work"]["review"]["evidence"]["receipt_digest"],
            "result": "confirmed", "invariant_digest": state["primary_invariant_digest"],
            "reproduction_digest": canonical_digest(failed)})

    def retained_repair_inputs(self):
        state = self.snapshot()
        journal = Path(state["journal"]["path"])
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        files = [self.state, journal, self.f.registry, pointer, *sorted(journal.with_name(journal.name + ".records").iterdir())]
        return {path: path.read_bytes() for path in files}

    def test_repair_declaration_rejects_unadmittable_commands_before_any_event_effect(self):
        self.confirmed_repair_failure()
        evidence = self.repair_classification()
        protected = self.retained_repair_inputs()
        selector = "python3 tests/test-repair-diagnostic.py DiagnosticCase.test_product"
        for commands in ([selector, "git diff --check"], ["true"], ["git diff --check"] * 2):
            with self.subTest(commands=commands):
                evidence["repair_validation"] = commands
                next_identity = digest(f"event-{self.serial + 1}").removeprefix("sha256:") + ".json"
                refused = self.record("repair_classification", evidence, check=False)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual(self.retained_repair_inputs(), protected)
                identities = Path(self.snapshot()["journal"]["path"] + ".records")
                self.assertFalse((identities / next_identity).exists())
        evidence["repair_validation"] = ["git diff --check"]
        self.record("repair_classification", evidence)
        self.assertEqual(self.snapshot()["state"], "repair_required")
        # The repair-plan gate was retired with the repair-validation
        # module (Issue #125): the operation stays rejected for a
        # repair-required state instead of admitting a repair plan.
        self.assertNotEqual(self.gate("repair_plan").returncode, 0)

    def test_retained_repair_maintenance_and_retirement_links_are_refused(self):
        import copy

        self.confirmed_repair_failure()
        self.record("repair_classification", self.repair_classification())
        previous = self.snapshot()
        self.assertEqual(previous["state"], "repair_required")
        with chdir(self.repo):
            registry = STATE_MODULE.snapshot_reviewer_registry(
                Path(previous["reviewer_registry_path"]), existing_private=True)
        reference = {"state_path": str(self.state), "genesis_digest": previous["genesis_digest"],
                     "event_chain_digest": previous["event_chain_digest"], "plan": previous["plan_path"],
                     "state": previous["state"],
                     "cumulative_known": {key: previous["current_work"][key]
                                          for key in STATE_MODULE.NECESSITY_COUNTERS}}

        def child(transition):
            value = copy.deepcopy(previous)
            value["run_id"] = "refused-link-child"
            value["genesis_digest"] = digest("refused link child genesis")
            value["prior_execution"] = {**reference, "transition": transition}
            return value

        # An unchanged-policy link without a transition still verifies.
        with chdir(self.repo):
            self.assertEqual([state["genesis_digest"] for state in
                              STATE_MODULE.necessity_prior_states(child(None), registry=registry)],
                             [previous["genesis_digest"]])
        refused = {
            "accepted maintenance resume": {"kind": "accepted_maintenance_resume"},
            "execution retirement": {"kind": STATE_MODULE.RETIREMENT_TRANSITION_KIND},
            "independent repair": {"kind": "independent_repair"},
            "checked repair resume": {"kind": "checked_repair_resume"},
            "repair-validation correction": {"kind": "reconstruction",
                "repair_validation_correction": {"path": "correction.json", "digest": digest("correction")}},
        }
        for label, transition in refused.items():
            with self.subTest(transition=label):
                with chdir(self.repo):
                    with self.assertRaises(STATE_MODULE.StateError):
                        list(STATE_MODULE.necessity_prior_states(child(transition), registry=registry))

    def test_unsettled_maintenance_claim_blocks_fresh_admission(self):
        self.confirmed_repair_failure()
        self.record("repair_classification", self.repair_classification())
        state = self.snapshot()
        self.assertEqual(state["state"], "repair_required")
        with chdir(self.repo):
            self.assertFalse(STATE_MODULE.maintenance_pending(state))
            claim = STATE_MODULE.maintenance_claim_path(state)
        # The claim path keeps the derivation the retired repair module
        # used, so a claim left behind by the old version is still seen.
        self.assertTrue(claim.name.startswith("maintenance-native-"))
        self.assertTrue(claim.name.endswith(".json"))
        claim.write_text("{}\n")
        with chdir(self.repo):
            self.assertTrue(STATE_MODULE.maintenance_pending(state))
        successor = self.base / "successor.json"
        refused = self.cli("init", successor, "--run-id", "successor-run",
                           "--plan", "docs/plan/active/001-test.md",
                           "--plan-digest", digest(self.f.plan.read_bytes()), "--source-head", self.source,
                           "--primary-invariant-digest", digest("one invariant"),
                           "--lifecycle-state", self.base / "successor-lifecycle.json",
                           "--implementation-mode", "parent_direct", "--reviewer-registry", self.f.registry,
                           "--execution-policy", "docs/agent/delegation-policy.json",
                           "--execution-policy-commit", self.source, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("unsettled", refused.stderr)
        self.assertFalse(successor.exists())

    def test_historical_policy_accepts_only_adoption_commit_advance(self):
        import copy

        self.setup_policy()
        self.initialize()
        state = self.snapshot()
        policy_path = self.repo / "docs/agent/delegation-policy.json"
        advanced = json.loads(policy_path.read_text())
        advanced["controller_adoption_commit"] = None
        policy_path.write_text(json.dumps(advanced, indent=2) + "\n")
        subprocess.run(["git", "add", "docs/agent/delegation-policy.json"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Advance controller adoption"], cwd=self.repo, check=True)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        advanced["controller_adoption_commit"] = head
        policy_path.write_text(json.dumps(advanced, indent=2) + "\n")
        subprocess.run(["git", "add", "docs/agent/delegation-policy.json"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Pin controller adoption"], cwd=self.repo, check=True)
        current_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        with chdir(self.repo):
            current = STATE_MODULE.necessity_policy("docs/agent/delegation-policy.json", current_head, adopted=True)
            # Acceptance is the absence of a refusal: the historical
            # policy resolves when only the adoption commit advanced.
            self.assertIsNone(STATE_MODULE.historical_policy(state, current))
        tampered = copy.deepcopy(current)
        tampered["value"] = {**current["value"], "owner_instruction": "a different owner instruction"}
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.historical_policy(state, tampered)











    def test_diagnosis_capacity_revalidation_keeps_confirmed_classification_gate(self):
        self.setup_policy(validation=["false"])
        self.initialize()
        (self.repo / "allowed.txt").write_text("offline failing product\n")
        self.route()
        self.review()
        self.record("focused_validation", self.capture("focused_validation"))
        failed = self.capture("authoritative_validation")
        self.assertEqual(failed["commands"][0]["exit_status"], 1)
        self.record("authoritative_validation", failed)
        failure = self.snapshot()["current_work"]["failure"]["event_digest"]
        self.reserve_review()
        reservation = self.snapshot()["current_work"]["open_review"]
        self.record("review_failed", {"reservation_digest": reservation["event_digest"], "reason": "unknown",
                                      "evidence_digest": digest("offline request outcome not yet settled")})
        hold = self.snapshot()["current_work"]["hold"]
        self.assertNotEqual(self.record("authority_revalidated",
            {"hold_digest": hold["event_digest"], "evidence_digest": digest("capacity available but request unknown")},
            check=False).returncode, 0)
        self.record("review_failed", {"reservation_digest": reservation["event_digest"], "reason": "capacity",
                                      "evidence_digest": digest("offline request confirmed failed for capacity")})
        hold = self.snapshot()["current_work"]["hold"]
        preserved = self.state.read_bytes()
        self.assertNotEqual(self.record("authority_revalidated",
            {"hold_digest": digest("different hold"), "evidence_digest": digest("offline restored capacity")},
            check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), preserved)
        self.record("authority_revalidated",
            {"hold_digest": hold["event_digest"], "evidence_digest": digest("offline actual restored capacity")})
        self.assertIsNone(self.snapshot()["current_work"]["hold"])
        self.assertEqual(self.snapshot()["state"], "diagnosis_required")
        self.assertEqual(self.snapshot()["current_work"]["failure"]["event_digest"], failure)
        for operation in ("execution", "completion", "archive", "repair_plan"):
            self.assertNotEqual(self.gate(operation).returncode, 0)
        preserved = self.state.read_bytes()
        self.assertNotEqual(self.record("post_authoritative_design_change",
            {"cause": "offline design drift after failure", "evidence_digest": digest("offline design drift")},
            check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), preserved)
        self.review()
        receipt = self.snapshot()["current_work"]["review"]["evidence"]["receipt_digest"]
        self.record("failure_diagnosis", {"failure_digest": failure, "review_receipt_digest": receipt,
            "result": "confirmed", "invariant_digest": self.snapshot()["primary_invariant_digest"],
            "reproduction_digest": digest("actual declared false command reproduced in offline fixture")})
        self.assertEqual(self.snapshot()["state"], "diagnosis_required")
        classification = self.repair_classification()
        classification["classification"]["affected_invariant_digests"].append(digest("coupled second invariant"))
        classification["classification"]["independent_invariant_count"] = 2
        self.record("repair_classification", classification)
        self.assertEqual(self.snapshot()["state"], "replan_required")
        self.assertEqual(self.snapshot()["replan_reason_codes"], ["multiple_independent_invariants"])
        self.assertEqual(self.snapshot()["current_work"]["failure"]["event_digest"], failure)

    def test_matching_hold_revalidation_preserves_each_stopped_phase(self):
        # The independent_repair and coupled_reconstruction modes share
        # one build up to the recorded review failure: both set the same
        # policy, initialize, drive, diagnose the failure, and record
        # the review failure, and they first diverge at the repair
        # classification recorded afterwards. The shared build therefore
        # runs once, under independent_repair, and saves itself at that
        # point; coupled_reconstruction restores the saved build at the
        # same path before diverging, under the same in-place snapshot
        # contract as the parent-timeout exercises (restoration keeps
        # the state file's journal identity, and any restore failure
        # raises instead of driving a partial tree). If the shared
        # build never reached its save point, coupled_reconstruction
        # builds in full, so each mode's result stays independent.
        shared_fixture = None
        shared_snapshot = None
        shared_saved = None
        for mode in ("supported_reconstruction", "independent_repair", "coupled_reconstruction"):
            with self.subTest(mode=mode):
                restored = mode == "coupled_reconstruction" and shared_fixture is not None
                if restored:
                    fixture = shared_fixture
                else:
                    fixture = NecessityExecutionTest()
                    fixture.setUp()
                keep_shared = False
                try:
                    if restored:
                        self.parent_timeout_restore_case(fixture, shared_snapshot, shared_saved)
                    elif mode == "supported_reconstruction":
                        fixture.ready()
                        fixture.review(["Medium"])
                    else:
                        fixture.setup_policy(validation=["false"])
                        fixture.initialize()
                        (fixture.repo / "allowed.txt").write_text("offline failing target\n")
                        fixture.route()
                        fixture.review()
                        fixture.record("focused_validation", fixture.capture("focused_validation"))
                        fixture.record("authoritative_validation", fixture.capture("authoritative_validation"))
                        fixture.review()
                        work = fixture.snapshot()["current_work"]
                        fixture.record("failure_diagnosis", {"failure_digest": work["failure"]["event_digest"],
                            "review_receipt_digest": work["review"]["evidence"]["receipt_digest"], "result": "confirmed",
                            "invariant_digest": fixture.snapshot()["primary_invariant_digest"],
                            "reproduction_digest": digest("actual offline false command")})
                    if not restored:
                        fixture.reserve_review()
                        reservation = fixture.snapshot()["current_work"]["open_review"]
                        fixture.record("review_failed", {"reservation_digest": reservation["event_digest"], "reason": "capacity",
                                                         "evidence_digest": digest("settled offline capacity failure")})
                        if mode == "independent_repair":
                            shared_snapshot = self.base / "matching-hold-revalidation-snapshot"
                            shared_saved = self.parent_timeout_snapshot_case(fixture, shared_snapshot)
                            shared_fixture = fixture
                            keep_shared = True
                    if mode == "supported_reconstruction":
                        fixture.record("scope_drift", {"cause": "offline source boundary changed while capacity held",
                                                     "evidence_digest": digest("offline boundary observation")})
                    else:
                        classification = fixture.repair_classification()
                        if mode == "coupled_reconstruction":
                            classification["classification"]["affected_invariant_digests"].append(digest("second invariant"))
                            classification["classification"]["independent_invariant_count"] = 2
                        fixture.record("repair_classification", classification)
                    stopped = fixture.snapshot()
                    preserved = fixture.state.read_bytes()
                    self.assertNotEqual(fixture.record("authority_revalidated",
                        {"hold_digest": digest("unrelated hold"), "evidence_digest": digest("offline restored capacity")},
                        check=False).returncode, 0)
                    self.assertEqual(fixture.state.read_bytes(), preserved)
                    fixture.record("authority_revalidated", {"hold_digest": stopped["current_work"]["hold"]["event_digest"],
                                                             "evidence_digest": digest("offline actual capacity recovery")})
                    restored = fixture.snapshot()
                    self.assertIsNone(restored["current_work"]["hold"])
                    self.assertEqual(restored["state"], stopped["state"])
                    for field in ("failure", "diagnosis", "classification", "review"):
                        self.assertEqual(restored["current_work"][field], stopped["current_work"][field])
                    self.assertEqual(restored["replan_reason_codes"], stopped["replan_reason_codes"])
                    self.assertEqual(restored["repair_reason_codes"], stopped["repair_reason_codes"])
                    for operation in ("execution", "completion", "archive"):
                        self.assertNotEqual(fixture.gate(operation).returncode, 0)
                    preserved = fixture.state.read_bytes()
                    self.assertNotEqual(fixture.record("correction_started", {"assessment_digest": digest("no product authority")},
                                                      check=False).returncode, 0)
                    self.assertEqual(fixture.state.read_bytes(), preserved)
                    self.assertNotEqual(fixture.record("authority_revalidated",
                        {"hold_digest": stopped["current_work"]["hold"]["event_digest"],
                         "evidence_digest": digest("already settled capacity")}, check=False).returncode, 0)
                    self.assertEqual(fixture.state.read_bytes(), preserved)
                    # The repair-plan gate was retired with the
                    # repair-validation module (Issue #125): every stopped
                    # phase now rejects it.
                    self.assertNotEqual(fixture.gate("repair_plan").returncode, 0)
                finally:
                    if not keep_shared:
                        fixture.tearDown()
                        fixture.doCleanups()

    def test_confirmed_coupled_failure_requires_reconstruction_not_independent_repair(self):
        command = "python3 -c 'from pathlib import Path; assert Path(\"allowed.txt\").read_text() == \"repaired\\n\"'"
        self.setup_policy(validation=[command]); self.initialize()
        (self.repo / "allowed.txt").write_text("broken\n")
        self.route(); self.review()
        capture = self.capture("authoritative_validation")
        self.assertNotEqual(capture["commands"][0]["exit_status"], 0)
        self.record("authoritative_validation", capture)
        self.review()
        state = self.snapshot()
        self.record("failure_diagnosis", {"failure_digest": state["current_work"]["failure"]["event_digest"],
            "review_receipt_digest": state["current_work"]["review"]["evidence"]["receipt_digest"],
            "result": "confirmed", "invariant_digest": state["primary_invariant_digest"],
            "reproduction_digest": canonical_digest(capture)})
        evidence = self.repair_classification()
        evidence["classification"].update(affected_invariant_digests=[state["primary_invariant_digest"], digest("second independently observed affected invariant")], independent_invariant_count=2)
        self.record("repair_classification", evidence)
        self.assertEqual(self.snapshot()["state"], "replan_required")
        self.assertEqual(self.snapshot()["replan_reason_codes"], ["multiple_independent_invariants"])
        self.assertNotEqual(self.gate("repair_plan").returncode, 0)

    def test_transcript_only_native_review_restores_findings_with_missing_hook_explicit(self):
        self.ready(); self.reserve_review()
        receipt, manifest = self.receipt(["Medium"], session="transcript-only-review")
        payload, receipt_payload = json.loads(manifest.read_text()), json.loads(receipt.read_text())
        transcript_digest = self.f.write_review_transcript(manifest.parent, payload["run_id"], "transcript-only-review", verdict_message(["Medium"]),
            extra_records=[{"schema_version": 1, "record_type": "review_packet_start", "created_at": "2026-08-23T00:00:01Z",
                "run_id": payload["run_id"], "turn_id": "turn-1", "role": "system_event", "content": "{}",
                "metadata": {"session_id": "transcript-only-review", "review_packet_digest": receipt_payload["packet_digest"], "inherited_turns": 0}}])
        payload.update(hook_event_log=None, raw_logs=["raw/transcript.jsonl"], missing_sources=["codex_hooks"])
        payload["coverage"]["codex_hooks"] = {"present": False, "path": None, "status": "missing", "redaction_status": "not_applicable"}
        payload["resource_observations"]["evidence_digests"].update(codex_hooks=None, external_transcript=transcript_digest)
        manifest.write_text(json.dumps(payload))
        receipt_payload["inheritance_evidence_digest"] = transcript_digest
        receipt.write_text(json.dumps(receipt_payload))
        self.cli("review", self.state, "--run-id", self.run_id, "--event-id", "transcript-only-result",
            "--implementation-mode", "parent_direct", "--review-receipt", receipt, "--review-resource-manifest", manifest,
            "--reviewer-registry", self.f.registry, "--lifecycle-state", self.lifecycle,
            "--invariant-digest", digest("one invariant"), "--finding-severity", "Medium")
        before = self.state.read_bytes()
        restored = json.loads(self.cli("current-work").stdout)
        self.assertIsNone(restored["review_evidence"]["hook_events"])
        self.assertEqual(restored["current_work"]["review"]["evidence"]["finding_severities"], ["Medium"])
        self.assertEqual(restored["acceptance"], ["Test acceptance."])
        self.assertEqual(self.state.read_bytes(), before)

    def test_failure_needs_fresh_post_failure_diagnosis_without_three_attempt_ceiling(self):
        command = "python3 -c 'import pathlib,sys; sys.exit(0 if pathlib.Path(\"allowed.txt\").read_text() == \"repaired\\n\" else 1)'"
        self.setup_policy(validation=[command, "git diff --check"])
        self.initialize()
        (self.repo / "allowed.txt").write_text("broken\n")
        self.route()
        self.review()
        capture = self.capture("authoritative_validation")
        self.assertEqual([c["exit_status"] for c in capture["commands"]], [1])
        self.record("authoritative_validation", capture)
        failure = self.snapshot()["current_work"]["failure"]
        def diagnosis():
            return {"failure_digest": failure["event_digest"],
                    "review_receipt_digest": self.snapshot()["current_work"]["review"]["evidence"]["receipt_digest"],
                    "result": "confirmed", "invariant_digest": digest("one invariant"),
                    "reproduction_digest": canonical_digest(capture)}
        self.assertNotEqual(self.record("failure_diagnosis", diagnosis(), check=False).returncode, 0)
        for number in range(5):
            self.review()
            evidence = diagnosis()
            evidence["result"] = "inconclusive" if number < 4 else "confirmed"
            self.record("failure_diagnosis", evidence)
            if number < 4:
                self.assertEqual(self.snapshot()["state"], "diagnosis_required")
                self.assertNotEqual(self.record("failure_diagnosis", evidence, check=False).returncode, 0)
        self.assertEqual(self.snapshot()["current_work"]["diagnosis_attempts"], 5)
        self.assertEqual(self.snapshot()["state"], "diagnosis_required")
        self.assess("correct", label="confirmed-independent-cause")
        self.assertNotEqual(self.record("correction_started", {"assessment_digest": self.snapshot()["current_work"]["assessment"]["event_digest"]}, check=False).returncode, 0)
        self.assertNotEqual(self.record("authoritative_validation", capture, check=False).returncode, 0)
        self.record("repair_classification", self.repair_classification())
        self.assertEqual(self.snapshot()["state"], "repair_required")
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertNotEqual(self.gate("archive").returncode, 0)
        events = [json.loads(line) for line in Path(self.snapshot()["journal"]["path"]).read_text().splitlines()[1:]]
        failures = [event for event in events if event["event_type"] == "authoritative_validation"]
        self.assertEqual(failures[0]["evidence"]["commands"][0]["exit_status"], 1)
        stopped_state = self.state
        stopped_journal = Path(self.snapshot()["journal"]["path"])
        stopped_bytes = stopped_journal.read_bytes()
        source_path = "docs/plan/active/001-test.md"
        repair_path = "docs/plan/active/002-child.md"
        source_plan = self.repo / source_path
        repair_plan = self.repo / repair_path
        source_plan.write_text(source_plan.read_text().replace("status: in_progress", "status: deferred").replace(
            "primary_invariant: one invariant\n", "primary_invariant: one invariant\npredecessor_plans:\n  - " + repair_path + "\n"))
        repair_plan.write_text(source_plan.read_text().replace("status: deferred", "status: in_progress").replace(
            "predecessor_plans:\n  - " + repair_path + "\n", ""))
        repair_plan.write_text(repair_plan.read_text().replace(
            "validation:\n" + "".join("  - " + value + "\n" for value in self.validation_commands),
            "validation:\n  - git diff --check\n"))
        (self.repo / "docs/plan/plan.md").write_text("# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path + "\tdeferred\n002\t" + repair_path + "\tin_progress\n")
        self.commit("Publish the separately classified repair prerequisite")
        # The separate repair form is retired (Issue #125, DESIGN-removal
        # section 2.2): admitting the repair plan against the retained
        # repair_required stop is refused, no state is created, and the
        # stopped journal stays byte-identical.
        refused = self.initialize_plan(repair_path, "retired-separate-repair-admission", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("separate repair admission is no longer supported", refused.stderr)
        self.assertFalse(self.state.exists())
        self.assertEqual(stopped_journal.read_bytes(), stopped_bytes)
        with chdir(self.repo):
            self.assertEqual(STATE_MODULE.read_state(stopped_state)["state"], "repair_required")

    def load_native_review_execution_module(self):
        candidates = (STATE_SCRIPT.parent / "project_workflow" / "native_review_execution.py",
                      STATE_SCRIPT.parent / "native_review_execution.py")
        path = next(candidate for candidate in candidates if candidate.is_file())
        spec = importlib.util.spec_from_file_location("native_review_execution_fixture", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        with mock.patch.object(sys, "dont_write_bytecode", True):
            spec.loader.exec_module(module)
        return module

    def test_native_capture_and_acceptance_bounds_agree(self):
        api = STATE_MODULE
        native = self.load_native_review_execution_module()
        self.assertEqual(native.STDOUT_MAX_BYTES, api.NATIVE_STDOUT_MAX_BYTES)
        self.assertEqual(native.STDERR_MAX_BYTES, api.NATIVE_STDERR_MAX_BYTES)
        self.assertEqual(api.RESOURCE_EVIDENCE_MAX_BYTES, api.NATIVE_STDOUT_MAX_BYTES)
        self.assertEqual(api.NATIVE_STDOUT_MAX_BYTES, 16 * 1024 * 1024)
        self.assertEqual(api.NATIVE_STDERR_MAX_BYTES, 4 * 1024 * 1024)
        self.assertGreater(api.NATIVE_STDOUT_MAX_BYTES, api.CANDIDATE_MANIFEST_MAX_BYTES)























        # The receiver made no commit; existing fixture teardown owns its cleanup,
        # not a fabricated empty-commit publication or inherited source custody.

    def independent_setup(self, *, generated=False, managed=False, changed_policy=False):
        self.setup_policy(generated=generated)
        source_guard = self.governed_checkout() if managed else None
        prefix = ".project-agent-workflow/scripts" if generated else "scripts"
        self.driver = self.repo / prefix / "execution-state-core.py"
        self.initialize()
        (self.repo / "allowed.txt").write_text("retained source candidate with unresolved findings\n")
        self.route()
        self.review(["High", "Medium"], session="retained-unresolved-source")
        source_checkout, source_state, source_run = self.repo, self.state, self.run_id
        source_lifecycle = self.lifecycle
        source = self.snapshot()
        source_path = "docs/plan/active/001-test.md"
        retained_path = "docs/plan/backlog/001-test.md"
        child_path = "docs/plan/active/002-child.md"
        candidate = self.base / "frozen-independent-source.patch"
        candidate.write_bytes(subprocess.check_output(
            ["git", "diff", "--binary", "--full-index", self.source, "--"], cwd=source_checkout))
        candidate.chmod(0o600)
        publication = self.base / "independent-publication"
        subprocess.run(["git", "worktree", "add", "-qb", "independent-metadata", str(publication), self.source],
                       cwd=source_checkout, check=True, capture_output=True)
        self.repo = publication
        source_plan = publication / source_path
        original_plan = source_plan.read_text()
        retained_plan = publication / retained_path
        retained_plan.parent.mkdir(parents=True)
        retained_plan.write_text(original_plan.replace("status: in_progress", "status: backlog", 1))
        source_plan.unlink()
        child_plan = publication / child_path
        child_plan.write_text(child_plan.read_text().replace("status: deferred", "status: in_progress")
            .replace(source_path, retained_path).replace("validation:\n", "focused_validation:\n  - true\nvalidation:\n")
            + "\n## Tasks\n\n- [ ] implement independent requirement\n\n## Validation Notes\n\n")
        (publication / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n002\t" + child_path + "\tin_progress\n")
        self.source = self.commit("Publish independently approved task with exact retained backlog source")
        if changed_policy:
            policy_path = publication / "docs/agent/delegation-policy.json"
            policy = json.loads(policy_path.read_text())
            policy["controller_adoption_commit"] = self.source
            policy_path.write_text(json.dumps(policy))
            self.source = self.commit("Separately adopt the compatible descendant in this offline fixture")
        if managed and changed_policy:
            # Stage D-5R B5 follow-through round 8 (#136, Amendment
            # 19): the managed child's publish below passes the
            # manager's canonical gate under the policy adopted
            # here, whose pin pairs the era wrapper with the live
            # core. The independent-work flow authenticates no era
            # repair controller, so — the Amendment 14 split
            # transplanted by controller role — the publication
            # lineage first adopts a core-only descendant, and the
            # gate falls back to the core itself.
            (publication / "scripts/plan-execution-state.py").unlink()
            core_only = self.commit("Publish the core-only descendant for the managed independent-work lineage")
            policy = json.loads(policy_path.read_text())
            policy["controller_adoption_commit"] = core_only
            policy_path.write_text(json.dumps(policy))
            self.source = self.commit("Adopt the core-only descendant for the managed independent-work lineage")
        if managed:
            prepared = subprocess.run([sys.executable, "-B", str(publication / "scripts/manage-task-worktrees.py"),
                "prepare", child_path, "--allowed-root", str(self.base / "managed-tasks"),
                "--source-ref", "refs/heads/independent-metadata",
                "--owner-id", "independent-fixture-owner"], cwd=publication, capture_output=True, text=True,
                env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            self.assertEqual(prepared.returncode, 0, prepared.stderr)
            result = json.loads(prepared.stdout)
            self.repo = Path(result["worktree"])
            record_path = Path(result["record"])
            record = json.loads(record_path.read_bytes())
            for label, path in source_guard.metadata_paths(source_guard.repository_identity(self.repo), record["task"]).items():
                if label != "directory":
                    self.addCleanup(path.unlink, missing_ok=True)
        self.f.repo = self.repo
        self.driver = self.repo / prefix / "execution-state-core.py"
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.state = self.base / "independent-work.json"
        self.lifecycle = self.base / "independent-work-lifecycle.json"
        self.run_id = "independent-work"
        with chdir(self.repo), mock.patch.object(sys, "dont_write_bytecode", True):
            controller = load_state_module(self.driver)
            snapshot = controller.necessity_independent_snapshot(source, str(source_checkout))
            policy = controller.necessity_policy("docs/agent/delegation-policy.json", self.source, adopted=True)
            pointer = controller.necessity_index(self.repo)
        authorization = {
            "schema_version": 1,
            "owner_authorization": "Permit only the distinct offline child requirement while retaining the source stop.",
            "owner_source": "Synthetic independent-work fixture; not operational authorization.",
            "source_stop": "Retain the source's unresolved findings and stop. Refused request identity is not identified; no source retry is authorized.",
            "source_state_path": str(source_state), "source_state_digest": digest(source_state.read_bytes()),
            "source_snapshot": snapshot, "source_candidate": {"path": str(candidate), "digest": digest(candidate.read_bytes())},
            "retained_plan_path": retained_path, "new_run_id": self.run_id, "new_state_path": str(self.state),
            "new_plan_path": child_path, "new_plan_digest": digest((self.repo / child_path).read_bytes()),
            "new_source_head": self.source, "new_policy_digest": policy["digest"],
        }
        authorization_file = self.file("independent-authorization", authorization)
        index_name = subprocess.check_output(["git", "rev-parse", "--git-path", "index"],
                                             cwd=source_checkout, text=True).strip()
        source_index = Path(index_name) if Path(index_name).is_absolute() else source_checkout / index_name
        originals = {path: path.read_bytes() for path in (
            source_state, Path(source["journal"]["path"]), source_checkout / source_path,
            source_checkout / "docs/plan/plan.md", source_index)}
        return {"checkout": source_checkout, "state": source_state, "run": source_run, "source": source,
                "source_lifecycle": source_lifecycle,
                "child": child_path, "publication": publication, "candidate": candidate,
                "authorization": authorization, "authorization_file": authorization_file,
                "originals": originals, "registry_prefix": self.f.registry.read_bytes(),
                "guard": source_guard,
                "pointer": pointer, "pointer_bytes": pointer.read_bytes(), "managed": managed, "prefix": prefix}

    def independent_start(self, fixture, *, prepare=False, check=True):
        common = ["--run-id", self.run_id, "--plan", fixture["child"], "--source-head", self.source,
                  "--lifecycle-state", self.lifecycle, "--reviewer-registry", self.f.registry,
                  "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source,
                  "--independent-work-evidence", fixture["authorization_file"]]
        if prepare:
            return self.cli("prepare-parent-direct", self.state, *common,
                            "--continuation-registry", self.base / "unused-independent-legacy-registry.jsonl", check=check)
        return self.cli("init", self.state, *common, "--implementation-mode", "parent_direct",
            "--plan-digest", digest((self.repo / fixture["child"]).read_bytes()),
            "--primary-invariant-digest", digest("child invariant"), check=check)

    def assert_independent_originals(self, fixture):
        for path, original in fixture["originals"].items():
            self.assertEqual(path.read_bytes(), original, str(path))
        self.assertEqual(fixture["candidate"].read_bytes(), subprocess.check_output(
            ["git", "-c", "core.fsmonitor=false", "--no-optional-locks", "diff",
             "--binary", "--full-index", fixture["source"]["source_head"], "--"],
            cwd=fixture["checkout"], env=dict(os.environ, GIT_NO_REPLACE_OBJECTS="1")))
        self.assertTrue(self.f.registry.read_bytes().startswith(fixture["registry_prefix"]))

    def test_independent_work_preserves_source_through_managed_completion_and_restore(self):
        fixture = self.independent_setup(managed=True, changed_policy=True)
        self.independent_start(fixture)
        self.assertEqual(self.snapshot()["prior_execution"]["transition"]["kind"], "independent_work")
        (self.repo / "allowed.txt").write_text("independent accepted result, not the retained source candidate\n")
        self.route()
        self.review(session="independent-clearing-review")
        self.accept_and_archive(fixture["child"])
        accepted_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.cli("check", self.state, "--run-id", self.run_id, "--operation", "archive")
        accepted_state_bytes = self.state.read_bytes()
        published = subprocess.run([sys.executable, "-B", str(self.repo / "scripts/manage-task-worktrees.py"),
            "publish", fixture["child"], "--owner-id", "independent-fixture-owner",
            "--accepted-commit", accepted_head], cwd=self.repo, capture_output=True, text=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(published.returncode, 0, published.stderr)
        publication_result = json.loads(published.stdout)
        self.assertTrue(publication_result["worktree_removed"])
        self.assertTrue(publication_result["branch_removed"])
        publication = fixture["publication"]
        fresh = subprocess.run([sys.executable, "-B", str(publication / "scripts/manage-task-worktrees.py"),
            "prepare", "--direct-task", "independent-read-only-restoration",
            "--purpose", "Read-only restoration of accepted independent work and retained source obligations.",
            "--source-ref", "refs/heads/independent-metadata", "--allowed-root", str(self.base / "managed-tasks"),
            "--owner-id", "independent-restoration-owner"], cwd=publication, capture_output=True, text=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(fresh.returncode, 0, fresh.stderr)
        fresh_result = json.loads(fresh.stdout)
        self.repo = Path(fresh_result["worktree"])
        record = json.loads(Path(fresh_result["record"]).read_bytes())
        guard = fixture["guard"]
        for label, path in guard.metadata_paths(guard.repository_identity(self.repo), record["task"]).items():
            if label != "directory":
                self.addCleanup(path.unlink, missing_ok=True)
        self.f.repo = self.repo
        self.driver = self.repo / "scripts/execution-state-core.py"
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["authority"], "advisory_only")
        retained = restored["retained_unfinished_executions"][0]
        self.assertEqual(retained["state_path"], str(fixture["state"]))
        self.assertEqual(retained["owner_stop"], fixture["authorization"]["source_stop"])
        self.assertEqual(retained["current_work"]["review"]["evidence"]["finding_severities"], ["High", "Medium"])
        self.assertEqual(restored["observed_consumption"]["formal_reviews"], 2)
        self.assertTrue(retained["unknown_historical_consumption"])
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                cwd=self.repo, text=True).strip(), accepted_head)
        self.assertEqual(self.state.read_bytes(), accepted_state_bytes)
        self.assertNotEqual(self.cli("check", self.state, "--run-id", self.run_id,
                                    "--operation", "archive", check=False).returncode, 0)
        self.assertEqual(self.state.read_bytes(), accepted_state_bytes)
        self.assert_independent_originals(fixture)

    def test_generated_independent_work_preparation_retains_source_and_registry(self):
        fixture = self.independent_setup(generated=True, changed_policy=True)
        self.file("independent-authorization", dict(fixture["authorization"], new_plan_digest="sha256:" + "0" * 64))
        self.assertNotEqual(self.independent_start(fixture, prepare=True, check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assertEqual(self.f.registry.read_bytes(), fixture["registry_prefix"])
        self.file("independent-authorization", fixture["authorization"])
        self.independent_start(fixture, prepare=True)
        self.assertFalse((self.base / "unused-independent-legacy-registry.jsonl").exists())
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["plan"], fixture["child"])
        self.assertEqual(restored["observed_consumption"]["formal_reviews"], 1)
        retained = restored["retained_unfinished_executions"][0]
        self.assertEqual(retained["current_work"]["review"]["evidence"]["finding_severities"], ["High", "Medium"])
        self.assertEqual(retained["candidate"]["digest"], digest(fixture["candidate"].read_bytes()))
        self.assertEqual(self.snapshot()["reviewer_registry_path"], str(self.f.registry))
        self.assert_independent_originals(fixture)

    def test_independent_work_refuses_changed_approval_and_source_without_effects(self):
        fixture = self.independent_setup()
        bad_values = [
            {"owner_authorization": "TODO"}, {"source_stop": ""},
            {"new_run_id": "another-run"}, {"new_state_path": str(fixture["state"])},
            {"new_plan_digest": digest("unapproved plan")}, {"source_state_digest": digest("substituted source")},
            {"retained_plan_path": "docs/plan/backlog/003-other.md"},
            {"source_snapshot": dict(fixture["authorization"]["source_snapshot"], index_digest=digest("changed index"))},
            {"source_snapshot": dict(fixture["authorization"]["source_snapshot"], candidate_digest=digest("changed candidate"))},
        ]
        for values in bad_values:
            with self.subTest(changed_fields=list(values)):
                self.file("independent-authorization", dict(fixture["authorization"], **values))
                self.assertNotEqual(self.independent_start(fixture, check=False).returncode, 0)
                self.assertFalse(self.state.exists())
                self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
                self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                self.assert_independent_originals(fixture)

    def test_independent_preparation_does_not_create_a_replacement_registry(self):
        fixture = self.independent_setup()
        replacement = self.base / "forbidden-independent-registry.jsonl"
        old_registry = self.f.registry
        self.f.registry = replacement
        result = self.independent_start(fixture, prepare=True, check=False)
        self.f.registry = old_registry
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(replacement.exists())
        self.assertFalse(self.state.exists())
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assert_independent_originals(fixture)

    def test_independent_work_does_not_release_source_product_authority(self):
        fixture = self.independent_setup()
        self.independent_start(fixture)
        current_state, current_run, current_root, current_driver = self.state, self.run_id, self.repo, self.driver
        self.repo = fixture["checkout"]
        self.driver = self.repo / fixture["prefix"] / "execution-state-core.py"
        denied = self.cli("check", fixture["state"], "--run-id", fixture["run"], "--operation", "execution", check=False)
        self.assertNotEqual(denied.returncode, 0)
        self.repo, self.driver, self.state, self.run_id = current_root, current_driver, current_state, current_run
        self.assert_independent_originals(fixture)
        fresh = self.base / "replayed-independent.json"
        self.assertNotEqual(self.cli("init", fresh, "--run-id", "replayed-independent",
            "--plan", fixture["child"], "--source-head", self.source,
            "--plan-digest", digest((self.repo / fixture["child"]).read_bytes()),
            "--primary-invariant-digest", digest("child invariant"), "--lifecycle-state", self.base / "replayed-lifecycle.json",
            "--implementation-mode", "parent_direct", "--reviewer-registry", self.f.registry,
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source,
            "--independent-work-evidence", fixture["authorization_file"], check=False).returncode, 0)
        self.assertFalse(fresh.exists())
        self.assert_independent_originals(fixture)

    def test_independent_work_retains_authorization_and_candidate_verification(self):
        fixture = self.independent_setup(changed_policy=True)
        self.independent_start(fixture)
        for path in (fixture["authorization_file"], fixture["candidate"]):
            original = path.read_bytes()
            path.write_bytes(original + b"changed evidence\n")
            try:
                self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
            finally:
                path.write_bytes(original)
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["retained_unfinished_executions"][0]["state"], "active")
        self.assert_independent_originals(fixture)

    def test_independent_admission_never_executes_a_source_fsmonitor(self):
        fixture = self.independent_setup()
        marker = self.base / "unexpected-source-code-executed"
        hook = self.base / "source-fsmonitor.sh"
        hook.write_text("#!/bin/sh\nprintf invoked > " + str(marker) + "\nexit 0\n")
        hook.chmod(0o700)
        subprocess.run(["git", "config", "core.fsmonitor", str(hook)], cwd=fixture["checkout"], check=True)
        self.independent_start(fixture)
        self.assertFalse(marker.exists())
        self.assert_independent_originals(fixture)

    def test_independent_work_keeps_new_private_inputs_outside_retained_checkouts(self):
        fixture = self.independent_setup()
        original_state, original_lifecycle = self.state, self.lifecycle
        original_authorization_file = fixture["authorization_file"]
        for kind in ("authorization", "candidate", "state", "lifecycle"):
            with self.subTest(private_input=kind):
                inside = fixture["checkout"] / ".git" / ("independent-" + kind)
                authorization = dict(fixture["authorization"])
                try:
                    if kind == "authorization":
                        shutil.copy2(original_authorization_file, inside)
                        fixture["authorization_file"] = inside
                    elif kind == "candidate":
                        shutil.copy2(fixture["candidate"], inside)
                        authorization["source_candidate"] = dict(authorization["source_candidate"], path=str(inside))
                    elif kind == "state":
                        self.state = inside
                        authorization["new_state_path"] = str(inside)
                    else:
                        self.lifecycle = inside
                    self.file("independent-authorization", authorization)
                    self.assertNotEqual(self.independent_start(fixture, check=False).returncode, 0)
                    self.assertFalse(self.state.exists())
                    self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
                    self.assertFalse(self.lifecycle.exists())
                    self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                    self.assert_independent_originals(fixture)
                finally:
                    self.state, self.lifecycle = original_state, original_lifecycle
                    fixture["authorization_file"] = original_authorization_file
                    self.file("independent-authorization", fixture["authorization"])

    def test_independent_work_refuses_current_genesis_with_a_retained_state_pointer(self):
        fixture = self.independent_setup()
        self.independent_start(fixture)
        self.route()
        current = fixture["pointer"].read_bytes()
        stale = dict(json.loads(current), state_path=str(fixture["state"]))
        fixture["pointer"].write_text(json.dumps(stale))
        try:
            denied = self.cli("check", self.state, "--run-id", self.run_id, "--operation", "execution", check=False)
            self.assertNotEqual(denied.returncode, 0)
            self.assert_independent_originals(fixture)
        finally:
            fixture["pointer"].write_bytes(current)
        self.cli("check", self.state, "--run-id", self.run_id, "--operation", "execution")

    def test_independent_work_refuses_retained_source_recovery_without_source_writes(self):
        fixture = self.independent_setup()
        self.independent_start(fixture)
        current = fixture["pointer"].read_bytes()
        source_identity = fixture["state"].stat()
        current_root, current_driver = self.repo, self.driver
        self.repo = fixture["checkout"]
        self.driver = self.repo / fixture["prefix"] / "execution-state-core.py"
        try:
            denied = self.cli("recover-state", fixture["state"], "--run-id", fixture["run"], check=False)
            self.assertNotEqual(denied.returncode, 0)
            self.assertEqual(fixture["state"].stat().st_ino, source_identity.st_ino)
            self.assertEqual(fixture["pointer"].read_bytes(), current)
        finally:
            self.repo, self.driver = current_root, current_driver
        self.cli("recover-state", self.state, "--run-id", self.run_id)
        self.assert_independent_originals(fixture)

    def test_independent_work_reads_fixed_objects_without_replacement_refs(self):
        fixture = self.independent_setup()
        tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=self.repo, text=True).strip()
        replacement = subprocess.check_output(
            ["git", "-c", "commit.gpgsign=false", "commit-tree", tree, "-m", "Unrelated replacement-only fixture tree"],
            cwd=self.repo, text=True).strip()
        subprocess.run(["git", "replace", fixture["source"]["source_head"], replacement], cwd=self.repo, check=True)
        self.independent_start(fixture)
        self.assertEqual(self.snapshot()["prior_execution"]["genesis_digest"], fixture["source"]["genesis_digest"])
        self.assert_independent_originals(fixture)

    def test_independent_snapshot_refuses_an_unrelated_managed_source_task(self):
        self.setup_policy()
        guard = self.governed_checkout()
        self.initialize()
        (self.repo / "allowed.txt").write_text("actual source candidate with unresolved findings\n")
        self.route()
        self.review(["High", "Medium"], session="snapshot-source-findings")
        source = self.snapshot()
        source_ref = subprocess.check_output(["git", "symbolic-ref", "HEAD"],
                                             cwd=self.repo, text=True).strip()
        prepared = subprocess.run([sys.executable, "-B", str(self.repo / "scripts/manage-task-worktrees.py"),
            "prepare", "docs/plan/active/002-child.md", "--source-ref", source_ref,
            "--allowed-root", str(self.base / "managed-tasks"), "--owner-id", "unrelated-snapshot-owner"],
            cwd=self.repo, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(prepared.returncode, 0, prepared.stderr)
        result = json.loads(prepared.stdout)
        unrelated = Path(result["worktree"])
        record_path = Path(result["record"])
        record = json.loads(record_path.read_bytes())
        for label, path in guard.metadata_paths(guard.repository_identity(unrelated), record["task"]).items():
            if label != "directory":
                self.addCleanup(path.unlink, missing_ok=True)
        guard.require_task_worktree(unrelated, kind="plan")
        self.assertNotEqual(record["task"]["identity"]["path"], source["plan_path"])
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                cwd=unrelated, text=True).strip(), source["source_head"])
        for relative in (source["plan_path"], "docs/plan/plan.md"):
            self.assertEqual((unrelated / relative).read_bytes(), (self.repo / relative).read_bytes())
        index_name = guard.git_text(self.repo, "rev-parse", "--git-path", "index")
        index = Path(index_name) if Path(index_name).is_absolute() else self.repo / index_name
        originals = {path: (path.read_bytes(), path.stat().st_ino) for path in (
            self.state, Path(source["journal"]["path"]), index, self.ownership, record_path,
            self.repo / source["plan_path"], self.repo / "docs/plan/plan.md", self.repo / "allowed.txt")}
        with chdir(self.repo):
            controller = load_state_module(self.driver)
            with self.assertRaises(controller.StateError):
                controller.necessity_independent_snapshot(source, str(unrelated))
        for path, original in originals.items():
            self.assertEqual((path.read_bytes(), path.stat().st_ino), original, str(path))

    def test_independent_snapshot_preserves_expired_promoted_source_custody(self):
        context = self.promoted_worktree_fixture()
        guard = context["guard"]
        source, source_root = self.snapshot(), self.repo
        record = json.loads(self.ownership.read_bytes())
        self.assertNotEqual(record["task"]["identity"]["path"], source["plan_path"])
        record["owner"]["lease_expires_at"] = int(time.time()) - 1
        record = guard.add_content_digest(record)
        self.ownership.write_text(json.dumps(record))
        observer = self.base / "historical-snapshot-observer"
        subprocess.run(["git", "worktree", "add", "-q", "--detach", str(observer), source["source_head"]],
                       cwd=source_root, check=True, capture_output=True)
        index_name = guard.git_text(source_root, "rev-parse", "--git-path", "index")
        index = Path(index_name) if Path(index_name).is_absolute() else source_root / index_name
        originals = {path: (path.read_bytes(), path.stat().st_ino) for path in (
            self.state, Path(source["journal"]["path"]), index, self.ownership,
            source_root / source["plan_path"], source_root / "docs/plan/plan.md", source_root / "allowed.txt")}
        patch = subprocess.check_output(
            ["git", "-c", "core.fsmonitor=false", "--no-optional-locks", "diff", "--no-ext-diff", "--no-textconv",
             "--binary", "--full-index", source["source_head"], "--"], cwd=source_root,
            env=dict(os.environ, GIT_NO_REPLACE_OBJECTS="1"))
        with self.assertRaises(guard.WorktreeError):
            guard.require_task_worktree(source_root, kind="plan")
        with chdir(observer):
            controller = load_state_module(observer / "scripts/execution-state-core.py")
            snapshot = controller.necessity_independent_snapshot(source, str(source_root))
        self.assertEqual(snapshot["candidate_digest"], digest(patch))
        self.assertEqual(snapshot["custody_digest"], canonical_digest(record))
        for path, original in originals.items():
            self.assertEqual((path.read_bytes(), path.stat().st_ino), original, str(path))

    def test_independent_snapshot_refuses_candidate_filters_before_source_diff(self):
        self.setup_policy()
        attributes = self.repo / ".gitattributes"
        attributes.write_text("allowed.txt -filter\n")
        self.source = self.commit("Publish source without checkout filters")
        self.governed_checkout()
        self.initialize()
        source, source_root = self.snapshot(), self.repo
        observer = self.base / "filter-snapshot-observer"
        subprocess.run(["git", "worktree", "add", "-q", "--detach", str(observer), source["source_head"]],
                       cwd=source_root, check=True, capture_output=True)
        attributes = source_root / ".gitattributes"
        (source_root / "allowed.txt").write_text("unaccepted candidate product\n")
        with chdir(observer):
            controller = load_state_module(observer / "scripts/execution-state-core.py")
            baseline = controller.necessity_independent_snapshot(source, str(source_root))
        patch = subprocess.check_output(["git", "-c", "core.fsmonitor=false", "--no-optional-locks", "diff",
            "--no-ext-diff", "--no-textconv", "--binary", "--full-index", source["source_head"], "--"],
            cwd=source_root, env=dict(os.environ, GIT_NO_REPLACE_OBJECTS="1"))
        self.assertEqual(baseline["candidate_digest"], digest(patch))
        markers = []
        filters = []
        for name in ("unapproved", "unspecified", "unset"):
            for driver in ("clean", "process"):
                marker = self.base / ("unexpected-source-filter-" + name + "-" + driver)
                hook = self.base / ("source-filter-" + name + "-" + driver + ".sh")
                hook.write_text("#!/bin/sh\nprintf invoked > " + str(marker) + "\nexit 0\n")
                hook.chmod(0o700)
                filters.append((name, driver, hook))
                markers.append(marker)
        index_name = subprocess.check_output(["git", "rev-parse", "--git-path", "index"],
                                             cwd=source_root, text=True).strip()
        index = Path(index_name) if Path(index_name).is_absolute() else source_root / index_name
        for name, driver, hook in filters:
            subprocess.run(["git", "config", "filter." + name + "." + driver, str(hook)],
                           cwd=source_root, check=True)
            for location in ("worktree", "cached"):
                with self.subTest(filter_name=name, driver=driver, attribute_location=location):
                    attributes.write_text("allowed.txt -filter\n")
                    subprocess.run(["git", "add", "--", ".gitattributes"], cwd=source_root, check=True)
                    attributes.write_text("allowed.txt filter=" + name + "\n")
                    if location == "cached":
                        subprocess.run(["git", "add", "--", ".gitattributes"], cwd=source_root, check=True)
                        attributes.write_text("allowed.txt -filter\n")
                    originals = {path: (path.read_bytes(), path.stat().st_ino) for path in (
                        self.state, Path(source["journal"]["path"]), index, self.ownership, attributes,
                        source_root / source["plan_path"], source_root / "docs/plan/plan.md", source_root / "allowed.txt")}
                    with chdir(observer):
                        with self.assertRaises(controller.StateError):
                            controller.necessity_independent_snapshot(source, str(source_root))
                    self.assertFalse(any(marker.exists() for marker in markers))
                    for path, original in originals.items():
                        self.assertEqual((path.read_bytes(), path.stat().st_ino), original, str(path))
            subprocess.run(["git", "config", "--unset", "filter." + name + "." + driver],
                           cwd=source_root, check=True)

    def test_independent_activation_history_reader_preserves_source_without_callbacks(self):
        fixtures = _load_restructure_fixtures("independent_activation_reader_fixtures")
        builder = fixtures.PlanRestructureTest()
        builder.setUp()
        self.addCleanup(builder.tearDown)
        self.addCleanup(builder.doCleanups)
        if INSTALLED_SCRIPTS is not None:
            for name in ("restructure-plan.py", "plan_validation_commands.py"):
                shutil.copy2(INSTALLED_SCRIPTS / name, builder.repo / "scripts" / name)
            subprocess.run(["git", "add", "--", "scripts/restructure-plan.py", "scripts/plan_validation_commands.py"],
                           cwd=builder.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "Use actual installed activation readers", "--allow-empty"],
                           cwd=builder.repo, check=True)
            builder.spec = builder.make_spec()
            builder.write_spec()
        else:
            # Stage D-5R round 7 (#136, Amendment 18): the borrowed
            # builder's setUp installs the live routing index, which
            # names the renamed SPEC_EXECUTION_STATE.md, while the era
            # restructure tool and the borrowed successor manifests
            # route planning work to SPEC_PRESERVED_PLANS.md. The
            # fixture is era-shaped, so its routing index is the pinned
            # era index (mirrors the setup_policy staging in this
            # module).
            (builder.repo / "docs/agent/spec-index.yaml").write_bytes(
                (ERA_FIXTURES / "spec-index.yaml").read_bytes())
            subprocess.run(["git", "add", "--", "docs/agent/spec-index.yaml"],
                           cwd=builder.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "Use the era routing index for the coupled fixture"],
                           cwd=builder.repo, check=True)
            builder.spec = builder.make_spec()
            builder.write_spec()
        product = "coupled/generated.txt"
        coupled, _, target, successor = builder.prepare_coupled_spec(include_rebind=True, promotion_path=product)
        prepared = builder.run_spec_data(coupled, "independent-reader-coupled.json")
        self.assertEqual(prepared.returncode, 0, prepared.stderr)
        checked = builder.check_successor(successor, product_path=product)
        module = builder.load_restructure_module("independent_activation_reader")
        activation = builder.activation_spec(module=module, target_path=target, successor_path=successor,
                                              checked_path=checked, promoted_path=product)
        activated = builder.run_spec_data(activation, "independent-reader-activation.json")
        self.assertEqual(activated.returncode, 0, activated.stderr)
        index_name = subprocess.check_output(["git", "rev-parse", "--git-path", "index"],
                                             cwd=builder.repo, text=True).strip()
        index = Path(index_name) if Path(index_name).is_absolute() else builder.repo / index_name
        marker = builder.base / "unexpected-activation-source-callback"
        hook = builder.base / "activation-source-fsmonitor.sh"
        hook.write_text("#!/bin/sh\nprintf invoked > " + str(marker) + "\nexit 0\n")
        hook.chmod(0o700)
        subprocess.run(["git", "config", "core.fsmonitor", str(hook)], cwd=builder.repo, check=True)
        originals = {path: (path.read_bytes(), path.stat().st_ino) for path in (
            index, builder.repo / product, builder.repo / target, builder.repo / checked,
            builder.repo / module.REBIND_BASELINE_PATH)}
        verified = module.verify_repository_contracts()
        self.assertTrue(any(record.get("promoted_preservation_path") == product
                            for record in verified["rebind_records"]))
        self.assertFalse(marker.exists())
        for path, original in originals.items():
            self.assertEqual((path.read_bytes(), path.stat().st_ino), original, str(path))
        subprocess.run(["git", "config", "--unset", "core.fsmonitor"], cwd=builder.repo, check=True)
        filter_markers = []
        filters = []
        for name in ("unapproved", "unspecified", "unset"):
            for driver in ("clean", "process"):
                filter_marker = builder.base / ("unexpected-activation-filter-" + name + "-" + driver)
                filter_hook = builder.base / ("activation-filter-" + name + "-" + driver + ".sh")
                filter_hook.write_text("#!/bin/sh\nprintf invoked > " + str(filter_marker) + "\nexit 0\n")
                filter_hook.chmod(0o700)
                filters.append((name, driver, filter_hook))
                filter_markers.append(filter_marker)
        attributes = builder.repo / ".gitattributes"
        with (builder.repo / product).open("a") as handle:
            handle.write("unaccepted changed context product\n")
        for name, driver, filter_hook in filters:
            subprocess.run(["git", "config", "filter." + name + "." + driver, str(filter_hook)],
                           cwd=builder.repo, check=True)
            for location in ("worktree", "cached"):
                with self.subTest(filter_name=name, driver=driver, attribute_location=location):
                    attributes.write_text(product + " -filter\n")
                    subprocess.run(["git", "add", "--", ".gitattributes"], cwd=builder.repo, check=True)
                    attributes.write_text(product + " filter=" + name + "\n")
                    if location == "cached":
                        subprocess.run(["git", "add", "--", ".gitattributes"], cwd=builder.repo, check=True)
                        attributes.write_text(product + " -filter\n")
                    protected = {path: (path.read_bytes(), path.stat().st_ino) for path in (
                        index, attributes, builder.repo / product, builder.repo / target, builder.repo / checked,
                        builder.repo / module.REBIND_BASELINE_PATH)}
                    with self.assertRaises(module.RestructureError):
                        module.verify_repository_contracts()
                    self.assertFalse(any(path.exists() for path in filter_markers))
                    for path, original in protected.items():
                        self.assertEqual((path.read_bytes(), path.stat().st_ino), original, str(path))
            subprocess.run(["git", "config", "--unset", "filter." + name + "." + driver],
                           cwd=builder.repo, check=True)

    def test_independent_work_refuses_pending_source_review_without_mutating_it(self):
        fixture = self.independent_setup()
        child_context = self.repo, self.driver, self.state, self.run_id, self.source, self.lifecycle
        self.repo = fixture["checkout"]
        self.f.repo = self.repo
        self.driver = self.repo / fixture["prefix"] / "execution-state-core.py"
        self.state, self.run_id = fixture["state"], fixture["run"]
        self.source, self.lifecycle = fixture["source"]["source_head"], fixture["source_lifecycle"]
        self.reserve_review()  # Offline reservation only; no model or service is invoked.
        pending_source = self.snapshot()
        pending_state_bytes = self.state.read_bytes()
        pending_journal_bytes = Path(pending_source["journal"]["path"]).read_bytes()
        self.repo, self.driver, self.state, self.run_id, self.source, self.lifecycle = child_context
        self.f.repo = self.repo
        authorization = dict(fixture["authorization"], source_state_digest=digest(pending_state_bytes))
        self.file("independent-authorization", authorization)
        self.assertNotEqual(self.independent_start(fixture, check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assertEqual(fixture["state"].read_bytes(), pending_state_bytes)
        self.assertEqual(Path(pending_source["journal"]["path"]).read_bytes(), pending_journal_bytes)
        self.assertIsNotNone(pending_source["current_work"]["open_review"])

    def test_independent_work_refuses_changed_owner_policy(self):
        fixture = self.independent_setup()
        policy_path = self.repo / "docs/agent/delegation-policy.json"
        policy = json.loads(policy_path.read_text())
        policy["owner_instruction"] = "Different owner policy is not an equivalent admission."
        policy_path.write_text(json.dumps(policy))
        self.source = self.commit("Publish incompatible owner policy in the isolated refusal fixture")
        authorization = dict(fixture["authorization"], new_source_head=self.source,
                             new_policy_digest=digest(policy_path.read_bytes()))
        self.file("independent-authorization", authorization)
        self.assertNotEqual(self.independent_start(fixture, check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assert_independent_originals(fixture)

    def parent_timeout_fixture(self, *, generated=False, workflow_required=False, large_history=False, source_findings=None):
        """Synthetic parent observations test protocol, not runtime or service authenticity."""
        self.setup_policy(generated=generated, validation=["git diff --check"])
        if workflow_required and not generated:
            # Stage D-5R B5 follow-through round 6 (#136, Amendment 15):
            # setup_policy already expands the root fixture's
            # required_specs from the era routing index, which routes
            # planning work to SPEC_PRESERVED_PLANS.md, and the expanded
            # block still begins with the AGENTS.md anchor — the blind
            # append below used to insert a duplicate entry, which the
            # core's unique-list check then refused at review time.
            # Declare the workflow spec only when it is not already
            # declared; the declaration commit is skipped in that case
            # because it would be empty.
            plan_text = self.f.plan.read_text()
            entries = []
            for line in plan_text.split("required_specs:\n", 1)[1].splitlines():
                if line.startswith("  - "):
                    entries.append(line[4:])
                elif entries:
                    break
            if "docs/agent/SPEC_PRESERVED_PLANS.md" not in entries:
                self.f.plan.write_text(plan_text.replace("required_specs:\n  - AGENTS.md\n",
                    "required_specs:\n  - AGENTS.md\n  - docs/agent/SPEC_PRESERVED_PLANS.md\n"))
                self.source = self.commit("Declare the canonical workflow as a protected source specification")
        self.initialize()
        if large_history:
            with chdir(self.repo):
                controller = load_state_module(self.driver)
                state = controller.read_state(self.state)
                for index in range(384):
                    event = controller.necessity_new_event(state, controller.argparse.Namespace(event_id=f"retained-history-{index}"),
                        "elapsed_checkpoint", "", {})
                    controller.necessity_append(self.state, state, event)
                    controller.necessity_fold(state, event)
        (self.repo / "allowed.txt").write_text("unaccepted original candidate\n")
        self.route(); self.review()
        before = self.snapshot()
        start = time.time_ns()
        finish = start + 2_000_000_000
        capture = self.file("timeout-capture", {"command": "uv run --locked git diff --check",
            "cwd": str(self.repo), "environment": {"VIRTUAL_ENV": str(self.repo / ".venv"),
            "PYTHONDONTWRITEBYTECODE": "1"}, "exit_status": 143, "started_unix_ns": start,
            "finished_unix_ns": finish, "stdout": "synthetic incomplete validation", "stderr": ""})
        process = self.file("timeout-process", {"capture": str(capture), "command": ["uv", "run", "--locked", "git", "diff", "--check"],
            "cwd": str(self.repo), "exit_status": 143, "started_unix_ns": start,
            "finished_unix_ns": finish, "pid": 12345, "process_group": 12345,
            "process_started": True, "timed_out": True})
        prefix = {"stage": "authoritative_validation", "commands": [{"command": "git diff --check",
            "exit_status": 143, "output_digest": digest(capture.read_bytes())}], "started_unix_ns": start,
            "finished_unix_ns": finish, "execution_genesis_digest": before["genesis_digest"],
            "review_target_digest": self.target()}
        prefix_path = self.file("timeout-prefix", prefix)
        self.record("authoritative_validation", prefix)
        failed = self.snapshot()
        forensic = self.file("timeout-forensic", {"schema_version": 1,
            "execution_genesis_digest": failed["genesis_digest"], "failure_event_digest": failed["current_work"]["failure"]["event_digest"],
            "affected_invariant_digest": failed["primary_invariant_digest"], "review_target_digest": self.target(),
            "plan_digest": failed["plan_digest"], "original_operation": {
                "capture_digest": digest(capture.read_bytes()), "process_digest": digest(process.read_bytes()),
                "failed_prefix_report_digest": digest(prefix_path.read_bytes()), "command": "uv run --locked git diff --check",
                "configured_parent_timeout_seconds": 1, "exit_status": 143, "timed_out": True,
                "observed_duration_seconds": 2.0}})
        self.review(source_findings, session="offline-post-timeout-diagnosis")
        state = self.snapshot()
        self.record("failure_diagnosis", {"failure_digest": state["current_work"]["failure"]["event_digest"],
            "review_receipt_digest": state["current_work"]["review"]["evidence"]["receipt_digest"],
            "result": "confirmed", "invariant_digest": state["primary_invariant_digest"],
            "reproduction_digest": digest(forensic.read_bytes())})
        source = self.snapshot()
        source_path = self.state
        journal = Path(source["journal"]["path"])
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        saved_pointer = self.base / "timeout-original-pointer.json"
        saved_pointer.write_bytes(pointer.read_bytes()); saved_pointer.chmod(0o600)
        candidate = self.base / "timeout-original-candidate.patch"
        candidate.write_bytes(subprocess.check_output(["git", "diff", "--binary", "--full-index", self.source, "--", "allowed.txt"], cwd=self.repo))
        candidate.chmod(0o600)
        self.f.plan.write_text(self.f.plan.read_text() + "- Retained offline parent-timeout observation.\n")
        saved_plan = self.base / "timeout-saved-plan.md"
        saved_plan.write_bytes(self.f.plan.read_bytes()); saved_plan.chmod(0o600)
        subprocess.run(["git", "add", "--", str(self.f.plan.relative_to(self.repo))], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish preserved timeout notes without accepting the candidate"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        current_candidate = self.base / "timeout-current-candidate.patch"
        current_candidate.write_bytes(subprocess.check_output(
            ["git", "diff", "--binary", "--full-index", self.source, "--", "allowed.txt"], cwd=self.repo))
        current_candidate.chmod(0o600)
        original_paths = [source_path, journal, self.f.registry, *journal.with_name(journal.name + ".records").iterdir()]
        originals = {path: path.read_bytes() for path in original_paths}
        self.state, self.lifecycle, self.run_id = self.base / "fresh-timeout.json", self.base / "fresh-timeout-lifecycle.json", "fresh-after-timeout"
        def reference(path):
            return {"path": str(path), "digest": digest(path.read_bytes())}
        authorization = {"schema_version": 1,
            "owner_authorization": "Start one fresh execution with unchanged requirements in this offline fixture only.",
            "owner_source": "explicit synthetic owner instruction; not operational adoption",
            "parent_disposition": "no_product_defect_or_boundary_change_established",
            "parent_judgment": "Synthetic fixture asserts only parent-deadline observations; no product defect or boundary drift established.",
            "source_state": reference(source_path), "source_journal": reference(journal), "source_pointer": reference(saved_pointer),
            "source_candidate": reference(candidate), "saved_plan": reference(saved_plan), "capture": reference(capture),
            "current_candidate": reference(current_candidate),
            "candidate_provenance": "Explicit offline current task snapshot after separately published notes; no old review or validation credit.",
            "process": reference(process), "forensic": reference(forensic), "failed_prefix": reference(prefix_path),
            "source_checkout": str(self.repo), "new_run_id": self.run_id, "new_state_path": str(self.state),
            "new_lifecycle_path": str(self.lifecycle), "new_plan_path": source["plan_path"],
            "new_plan_digest": digest(self.f.plan.read_bytes()), "new_source_head": self.source,
            "new_policy_digest": digest(self.policy_file.read_bytes())}
        return {"authorization": authorization, "source": source, "source_state": source_path,
                "originals": originals, "pointer": pointer, "pointer_bytes": pointer.read_bytes(),
                "path": self.file("timeout-authorization", authorization)}

    def parent_timeout_start(self, fixture, *, prepare=False, explicit=True, check=True, extra=(), policy=True, timeout=None):
        arguments = ["prepare-parent-direct" if prepare else "init"]
        if not prepare:
            arguments += [self.state, "--plan-digest", digest(self.f.plan.read_bytes()),
                          "--primary-invariant-digest", digest("one invariant"), "--implementation-mode", "parent_direct"]
        else:
            arguments += [self.state, "--continuation-registry", self.base / "unused-timeout-continuations.jsonl"]
        arguments += ["--run-id", self.run_id, "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.lifecycle, "--reviewer-registry", self.f.registry]
        if policy:
            arguments += ["--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source]
        if explicit:
            arguments += ["--parent-timeout-evidence", fixture["path"]]
        return self.cli(*arguments, *extra, check=check, timeout=timeout)

    def assert_parent_timeout_refusal(self, fixture, *, prepare=False, explicit=True, extra=()):
        result = self.parent_timeout_start(fixture, prepare=prepare, explicit=explicit, check=False, extra=extra)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.state.exists())
        self.assertFalse(self.lifecycle.exists())
        self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
        self.assertFalse(Path(str(self.state) + ".events.jsonl.records").exists())
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
        return result

    def parent_timeout_tree_manifest(self, root):
        """Content manifest of a built case tree.

        The repeated-build parent-timeout exercises compare a restored
        tree against this manifest before driving it, so a restore that
        lost or altered any entry fails explicitly instead of letting a
        later case run on a partial tree.
        """
        manifest = {}
        for directory, dirnames, filenames in os.walk(root):
            dirnames.sort()
            for name in dirnames + filenames:
                path = Path(directory) / name
                relative = str(path.relative_to(root))
                mode = path.lstat().st_mode
                if stat.S_ISLNK(mode):
                    manifest[relative] = ("link", os.readlink(path))
                elif stat.S_ISDIR(mode):
                    manifest[relative] = ("dir", stat.S_IMODE(mode))
                elif stat.S_ISREG(mode):
                    manifest[relative] = ("file", stat.S_IMODE(mode),
                                          digest(path.read_bytes()))
                else:
                    manifest[relative] = ("other", stat.S_IMODE(mode))
        return manifest

    def parent_timeout_tree_entries(self, root):
        """Entry kinds of a case tree, without reading file content.

        Used on a tree a case has driven, which may contain entries
        (such as a fifo lock) whose content must never be read.
        """
        entries = {}
        for directory, dirnames, filenames in os.walk(root):
            dirnames.sort()
            for name in dirnames + filenames:
                path = Path(directory) / name
                mode = path.lstat().st_mode
                if stat.S_ISLNK(mode):
                    kind = "link"
                elif stat.S_ISDIR(mode):
                    kind = "dir"
                elif stat.S_ISREG(mode):
                    kind = "file"
                else:
                    kind = "other"
                entries[str(path.relative_to(root))] = kind
        return entries

    def parent_timeout_snapshot_case(self, case, snapshot):
        """Save one fully built parent-timeout case tree for same-path reuse.

        Issue #141 goal 2 (L-1): the build itself stays a real CLI run;
        only the identical rebuild at the start of each later case is
        replaced by restoring this snapshot at the same path. The
        snapshot lives outside the case tree, inside the owning test's
        own disposable base, and is never shared across test methods or
        runs. Returns the tree manifest and the case attributes the
        build established, for restoration before each later case.
        """
        shutil.copytree(case.base, snapshot, symlinks=True)
        manifest = self.parent_timeout_tree_manifest(case.base)
        if manifest != self.parent_timeout_tree_manifest(snapshot):
            raise AssertionError("parent-timeout snapshot does not match the built case tree")
        # In-place restoration rewrites file content, so two paths
        # sharing one inode would corrupt each other; refuse such a
        # tree instead of snapshotting it unsafely.
        identities = {}
        for relative, entry in manifest.items():
            if entry[0] != "file":
                continue
            info = (case.base / relative).lstat()
            if info.st_nlink > 1:
                identities.setdefault((info.st_dev, info.st_ino), []).append(relative)
        shared = {key: paths for key, paths in identities.items() if len(paths) > 1}
        if shared:
            raise AssertionError(f"parent-timeout snapshot cannot cover hardlinked files: {sorted(shared.values())}")
        attributes = {name: getattr(case, name) for name in
                      ("state", "lifecycle", "run_id", "source", "driver", "serial")}
        return manifest, attributes

    def parent_timeout_restore_case(self, case, snapshot, saved):
        """Restore a case tree to its saved snapshot at the same path.

        Restoration is in place rather than destroy-and-copy: the
        execution-state core binds a state file to its journal by
        (device, inode), so a copied tree is refused as a replaced
        journal. Files the snapshot contains therefore keep their
        identity and have only their bytes and permissions rewritten;
        entries a case added are removed, and entries a case removed
        are recreated. Any failure raises, so a case never drives a
        partially restored tree and a broken restore cannot pass
        silently.
        """
        manifest, attributes = saved

        def make_writable(function, path, _error):
            os.chmod(path, 0o700)
            function(path)

        current = self.parent_timeout_tree_entries(case.base)
        for relative in sorted(set(current) - set(manifest),
                               key=lambda name: name.count("/"), reverse=True):
            path = case.base / relative
            if current[relative] == "dir":
                path.rmdir()
            else:
                path.unlink()
        for relative, entry in manifest.items():
            path = case.base / relative
            kind = current.get(relative)
            if entry[0] == "dir":
                if kind not in (None, "dir"):
                    path.unlink()
                    kind = None
                if kind is None:
                    path.mkdir()
                os.chmod(path, entry[1])
            elif entry[0] == "link":
                if kind == "link" and os.readlink(path) == entry[1]:
                    continue
                if kind == "dir":
                    shutil.rmtree(path, onexc=make_writable)
                elif kind is not None:
                    path.unlink()
                path.symlink_to(entry[1])
            elif entry[0] == "file":
                data = (snapshot / relative).read_bytes()
                if kind == "file":
                    os.chmod(path, 0o600)
                    path.write_bytes(data)
                else:
                    if kind == "dir":
                        shutil.rmtree(path, onexc=make_writable)
                    elif kind is not None:
                        path.unlink()
                    path.write_bytes(data)
                os.chmod(path, entry[1])
            else:
                raise AssertionError(f"parent-timeout snapshot holds an unrestorable entry: {relative}")
        if self.parent_timeout_tree_manifest(case.base) != manifest:
            raise AssertionError("restored parent-timeout case tree does not match its snapshot")
        self.assert_parent_timeout_journal_identity(case)
        for name, value in attributes.items():
            setattr(case, name, value)

    def assert_parent_timeout_journal_identity(self, case):
        """Fail explicitly if restoration lost a bound journal's identity.

        The source state built by parent_timeout_fixture records its
        journal's (device, inode); the core refuses a state whose
        journal was replaced. Catching a lost identity here names the
        restoration as the cause instead of surfacing later as a
        product refusal inside a case.
        """
        source_state = case.base / "necessity.json"
        if not source_state.is_file():
            return
        journal = json.loads(source_state.read_text())["journal"]
        info = Path(journal["path"]).lstat()
        if (info.st_dev, info.st_ino) != (journal["device"], journal["inode"]):
            raise AssertionError("restored parent-timeout case tree lost its journal identity")

    def exercise_parent_timeout_contract(self, *, generated=False, prepare=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        self.assert_parent_timeout_refusal(fixture, prepare=prepare, explicit=False)
        original = fixture["path"].read_bytes()
        for field, invalid in (("owner_authorization", "TODO"), ("parent_disposition", "product_defect_established"),
                               ("new_run_id", "another-run"), ("new_plan_path", "docs/plan/active/002-child.md"),
                               ("new_policy_digest", digest("changed owner policy"))):
            with self.subTest(field=field):
                changed = dict(fixture["authorization"], **{field: invalid})
                fixture["path"].write_text(json.dumps(changed))
                self.assert_parent_timeout_refusal(fixture, prepare=prepare)
        fixture["path"].write_bytes(original)
        for key in ("source_state", "source_journal", "source_candidate", "current_candidate", "saved_plan", "capture", "forensic", "failed_prefix"):
            with self.subTest(digest=key):
                changed = json.loads(original)
                changed[key]["digest"] = digest("replaced retained evidence")
                fixture["path"].write_text(json.dumps(changed))
                self.assert_parent_timeout_refusal(fixture, prepare=prepare)
        fixture["path"].write_bytes(original)
        process = Path(fixture["authorization"]["process"]["path"])
        process_original = process.read_bytes()
        non_timeout = json.loads(process_original); non_timeout["timed_out"] = False
        process.write_text(json.dumps(non_timeout))
        changed = json.loads(original); changed["process"]["digest"] = digest(process.read_bytes())
        fixture["path"].write_text(json.dumps(changed))
        self.assert_parent_timeout_refusal(fixture, prepare=prepare)
        process.write_bytes(process_original); fixture["path"].write_bytes(original)
        self.assert_parent_timeout_refusal(fixture, prepare=prepare,
            extra=("--independent-work-evidence", fixture["path"]))
        self.parent_timeout_start(fixture, prepare=prepare)
        child = self.snapshot()
        self.assertEqual(child["current_work"], STATE_MODULE.necessity_initial_work())
        self.assertNotEqual(child["genesis_digest"], fixture["source"]["genesis_digest"])
        self.assertEqual(child["state"], "active")
        prior = child["prior_execution"]
        self.assertEqual(prior["transition"]["kind"], "parent_validation_timeout")
        self.assertEqual(prior["genesis_digest"], fixture["source"]["genesis_digest"])
        self.assertEqual(prior["event_chain_digest"], fixture["source"]["event_chain_digest"])
        self.assertEqual(prior["state"], "diagnosis_required")
        self.assertEqual(prior["cumulative_known"], {key: fixture["source"]["current_work"][key] for key in STATE_MODULE.NECESSITY_COUNTERS})
        self.assertEqual(child["execution_policy"]["value"]["unknown_historical_consumption"],
                         fixture["source"]["execution_policy"]["value"]["unknown_historical_consumption"])
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
        self.assertEqual(json.loads(fixture["pointer"].read_text())["genesis_digest"], child["genesis_digest"])
        self.assertNotEqual(self.gate("completion").returncode, 0)
        old_mutation = self.cli("record", fixture["source_state"], "--run-id", fixture["source"]["run_id"],
            "--event-id", "cannot-reopen-timeout", "--event-type", "elapsed_checkpoint", check=False)
        self.assertNotEqual(old_mutation.returncode, 0)
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_fresh_execution_contract(self):
        self.exercise_parent_timeout_contract()

    def test_parent_timeout_preparation_contract(self):
        self.exercise_parent_timeout_contract(prepare=True)

    def test_generated_parent_timeout_fresh_execution_contract(self):
        self.exercise_parent_timeout_contract(generated=True)

    def test_generated_parent_timeout_preparation_contract(self):
        self.exercise_parent_timeout_contract(generated=True, prepare=True)

    def test_parent_timeout_private_paths_and_destinations_refuse_without_effects(self):
        fixture = self.parent_timeout_fixture()
        authorization = fixture["path"].read_bytes()
        capture = Path(fixture["authorization"]["capture"]["path"])
        for kind in ("symlink", "hardlink", "public"):
            with self.subTest(ownership=kind):
                alias = self.base / ("unsafe-timeout-" + kind)
                changed = json.loads(authorization)
                if kind == "symlink":
                    alias.symlink_to(capture)
                    changed["capture"]["path"] = str(alias)
                elif kind == "hardlink":
                    os.link(capture, alias)
                    changed["capture"]["path"] = str(alias)
                else:
                    capture.chmod(0o644)
                fixture["path"].write_text(json.dumps(changed))
                try:
                    self.assert_parent_timeout_refusal(fixture)
                finally:
                    alias.unlink(missing_ok=True)
                    capture.chmod(0o600)
                    fixture["path"].write_bytes(authorization)
        original_state, original_lifecycle = self.state, self.lifecycle
        for alias in (fixture["source_state"], Path(fixture["authorization"]["source_candidate"]["path"]),
                      self.f.registry, fixture["path"], Path(fixture["source"]["journal"]["path"] + ".records") / "reserved.json"):
            with self.subTest(destination=str(alias)):
                changed = json.loads(authorization)
                changed["new_state_path"] = str(alias)
                self.state = alias
                fixture["path"].write_text(json.dumps(changed))
                self.assertNotEqual(self.parent_timeout_start(fixture, check=False).returncode, 0)
                self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
                self.assertFalse(original_state.exists())
                self.assertFalse(original_lifecycle.exists())
        self.state = original_state
        fixture["path"].write_bytes(authorization)
        self.lifecycle = self.base / "necessity-lifecycle.json"  # Original absent lifecycle must stay reserved.
        changed = json.loads(authorization); changed["new_lifecycle_path"] = str(self.lifecycle)
        fixture["path"].write_text(json.dumps(changed))
        self.assert_parent_timeout_refusal(fixture)
        self.lifecycle = original_lifecycle
        fixture["path"].write_bytes(authorization)
        self.parent_timeout_start(fixture)
        self.assertEqual(self.snapshot()["prior_execution"]["state"], "diagnosis_required")

    def exercise_timeout_registry_first_effects(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        for parent in (self.base / "missing-timeout-registry", self.repo / "missing-timeout-registry"):
            with self.subTest(registry_parent=str(parent)):
                registry = parent / "reviewers.jsonl"
                self.assertFalse(parent.exists())
                self.assert_parent_timeout_refusal(fixture, extra=("--reviewer-registry", registry))
                self.assertFalse(parent.exists())
                self.assertFalse(registry.exists())
                self.assertFalse(Path(str(registry) + ".lock").exists())
                self.assertFalse(Path(str(self.state) + ".lock").exists())
        self.parent_timeout_start(fixture)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())

    def test_parent_timeout_direct_init_rejects_registry_before_filesystem_effects(self):
        self.exercise_timeout_registry_first_effects()

    def test_generated_parent_timeout_direct_init_rejects_registry_before_filesystem_effects(self):
        self.exercise_timeout_registry_first_effects(generated=True)

    def exercise_timeout_registry_private_inputs(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        for path in (self.f.registry, Path(str(self.f.registry) + ".lock")):
            original = path.read_bytes()
            for kind in ("missing", "public", "hardlink", "fifo"):
                with self.subTest(registry_input=str(path), unsafe=kind):
                    alias = self.base / "unsafe-existing-registry-alias"
                    if kind == "missing":
                        path.unlink()
                    elif kind == "public":
                        path.chmod(0o644)
                    elif kind == "fifo":
                        path.unlink()
                        os.mkfifo(path, 0o600)
                    else:
                        os.link(path, alias)
                    try:
                        result = self.parent_timeout_start(fixture, check=False, timeout=20)
                        self.assertNotEqual(result.returncode, 0, result.stdout)
                        self.assertFalse(self.state.exists())
                        self.assertFalse(self.lifecycle.exists())
                        self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
                        self.assertFalse(Path(str(self.state) + ".events.jsonl.records").exists())
                        self.assertFalse(Path(str(self.state) + ".lock").exists())
                        if kind == "missing":
                            self.assertFalse(path.exists())
                        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                    finally:
                        alias.unlink(missing_ok=True)
                        if kind == "fifo":
                            path.unlink()
                        if kind in ("missing", "fifo"):
                            path.write_bytes(original)
                        path.chmod(0o600)
                    self.assertEqual(path.read_bytes(), original)
                    self.assertEqual({item: item.read_bytes() for item in fixture["originals"]}, fixture["originals"])
        self.parent_timeout_start(fixture)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())

    def test_parent_timeout_direct_init_requires_existing_private_registry_and_lock(self):
        self.exercise_timeout_registry_private_inputs()

    def test_generated_parent_timeout_direct_init_requires_existing_private_registry_and_lock(self):
        self.exercise_timeout_registry_private_inputs(generated=True)

    def exercise_timeout_first_preparation(self, *, generated=False):
        self.setup_policy(generated=generated)
        self.f.registry = self.base / "fresh-default-reviewer-registry.jsonl"
        missing_input = self.file("irrelevant-first-timeout-input", {})
        arguments = ["prepare-parent-direct", self.state, "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--source-head", self.source,
            "--lifecycle-state", self.lifecycle, "--reviewer-registry", self.f.registry,
            "--continuation-registry", self.base / "unused-default-continuations.jsonl"]
        refused = self.cli(*arguments, "--parent-timeout-evidence", missing_input, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(self.f.registry.exists())
        self.assertFalse(self.state.exists())
        self.assertFalse(self.lifecycle.exists())
        self.cli(*arguments)
        state = self.snapshot()
        self.assertEqual(state["schema_version"], 8)
        self.assertIsNone(state["prior_execution"])
        self.assertEqual(state["current_work"], STATE_MODULE.necessity_initial_work())
        self.assertEqual(state["reviewer_registry_path"], str(self.f.registry))
        self.assertEqual(state["reviewer_registry"]["event_count"], 0)

    def test_timeout_option_preserves_first_preparation_registry_creation(self):
        self.exercise_timeout_first_preparation()

    def test_generated_timeout_option_preserves_first_preparation_registry_creation(self):
        self.exercise_timeout_first_preparation(generated=True)

    def test_timeout_option_never_falls_back_to_legacy_policy(self):
        self.setup_policy()
        self.policy_file.unlink()
        fixture = {"path": self.file("irrelevant-legacy-timeout-input", {})}
        registry_before = self.f.registry.read_bytes()
        for prepare in (False, True):
            with self.subTest(prepare=prepare):
                self.assertNotEqual(self.parent_timeout_start(fixture, prepare=prepare, policy=False, check=False).returncode, 0)
                self.assertFalse(self.state.exists())
                self.assertFalse(self.lifecycle.exists())
                self.assertEqual(self.f.registry.read_bytes(), registry_before)

    def test_parent_timeout_preserves_manifest_notes_specs_and_owner_policy(self):
        fixture = self.parent_timeout_fixture()
        authorization = fixture["path"].read_bytes()
        plan_before = self.f.plan.read_bytes()
        spec = self.repo / "AGENTS.md"
        spec_before = spec.read_bytes()
        policy_before = self.policy_file.read_bytes()

        def publish_context(*paths):
            subprocess.run(["git", "add", "--", *(str(path.relative_to(self.repo)) for path in paths)], cwd=self.repo, check=True)
            subprocess.run(["git", "commit", "-qm", "Publish an offline protected-boundary counterexample"], cwd=self.repo, check=True)
            self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
            changed = json.loads(authorization)
            changed.update(new_source_head=self.source, new_plan_digest=digest(self.f.plan.read_bytes()),
                           new_policy_digest=digest(self.policy_file.read_bytes()))
            fixture["path"].write_text(json.dumps(changed))

        self.f.plan.write_bytes(plan_before.replace(b"Test acceptance.", b"Different source acceptance."))
        self.assertNotEqual(self.f.plan.read_bytes(), plan_before)
        publish_context(self.f.plan)
        self.assert_parent_timeout_refusal(fixture)
        self.f.plan.write_bytes(plan_before.replace(b"- Retained offline parent-timeout observation.\n", b""))
        publish_context(self.f.plan)
        self.assert_parent_timeout_refusal(fixture)
        self.f.plan.write_bytes(plan_before)
        spec.write_bytes(spec_before + b"\nChanged required safety specification.\n")
        publish_context(self.f.plan, spec)
        self.assert_parent_timeout_refusal(fixture)
        spec.write_bytes(spec_before)
        policy = json.loads(policy_before)
        policy["owner_instruction"] = "Changed owner approval is not inherited authorization."
        self.policy_file.write_text(json.dumps(policy))
        publish_context(spec, self.policy_file)
        self.assert_parent_timeout_refusal(fixture)
        self.policy_file.write_bytes(policy_before)
        publish_context(self.policy_file)
        self.parent_timeout_start(fixture)
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.route()
        self.gate("execution", check=True)
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_revalidates_retained_authorization_after_admission(self):
        fixture = self.parent_timeout_fixture()
        self.parent_timeout_start(fixture)
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.route()
        self.gate("execution", check=True)
        current_before = self.state.read_bytes()
        authorization = fixture["path"].read_bytes()
        changed = json.loads(authorization)
        changed["owner_authorization"] = "A different instruction cannot replace the admitted original."
        fixture["path"].write_text(json.dumps(changed))
        self.assertNotEqual(self.gate("execution").returncode, 0)
        self.assertEqual(self.state.read_bytes(), current_before)
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
        fixture["path"].write_bytes(authorization)
        self.gate("execution", check=True)

    def exercise_timeout_adopted_workflow(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated, workflow_required=True)
        relative = (".project-agent-workflow/" if generated else "") + "docs/agent/SPEC_PRESERVED_PLANS.md"
        spec = self.repo / relative
        spec.write_text(spec.read_text() + "\nOffline separately adopted timeout-control procedure.\n")
        subprocess.run(["git", "add", "--", relative], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish offline control maintenance before separate adoption"], cwd=self.repo, check=True)
        control = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.source = control
        changed = dict(fixture["authorization"], new_source_head=self.source)
        fixture["path"].write_text(json.dumps(changed))
        self.assert_parent_timeout_refusal(fixture)
        policy = json.loads(self.policy_file.read_text())
        policy["controller_adoption_commit"] = control
        self.policy_file.write_text(json.dumps(policy))
        subprocess.run(["git", "add", "--", "docs/agent/delegation-policy.json"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Explicit synthetic offline adoption; preserve all other owner obligations"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        changed.update(new_source_head=self.source, new_policy_digest=digest(self.policy_file.read_bytes()))
        fixture["path"].write_text(json.dumps(changed))
        self.parent_timeout_start(fixture)
        child = self.snapshot()
        self.assertEqual(child["execution_policy"]["value"]["controller_adoption_commit"], control)
        self.assertEqual(child["prior_execution"]["state"], "diagnosis_required")
        self.assertEqual(child["current_work"], STATE_MODULE.necessity_initial_work())
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_accepts_only_separately_adopted_workflow_delta(self):
        self.exercise_timeout_adopted_workflow()

    def test_generated_parent_timeout_accepts_only_separately_adopted_workflow_delta(self):
        self.exercise_timeout_adopted_workflow(generated=True)

    def test_parent_timeout_refuses_unrecorded_current_target(self):
        fixture = self.parent_timeout_fixture()
        product = self.repo / "allowed.txt"
        original = product.read_bytes()
        product.write_text("unrecorded new target must not receive a fresh genesis\n")
        self.assert_parent_timeout_refusal(fixture)
        product.write_bytes(original)
        self.parent_timeout_start(fixture)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())

    def exercise_parent_timeout_admission_race(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        state_parent = self.base / "absent-raced-state-parent"
        self.state = state_parent / "fresh-timeout.json"
        authorization = dict(fixture["authorization"], new_state_path=str(self.state))
        fixture["path"].write_text(json.dumps(authorization))
        product = self.repo / "allowed.txt"
        original = product.read_bytes()
        controller = load_state_module(self.driver)
        original_lock = controller.necessity_read_lock

        @controller.contextlib.contextmanager
        def changed_at_source_lock(path):
            with original_lock(path) as lock:
                if path == fixture["source_state"]:
                    product.write_text("unrecorded target changed after the initial admission check\n")
                yield lock

        # Stage D-5R B5 follow-through round 6 (#136, Amendment 15):
        # the argparse factory's name differs by driver generation —
        # the era wrapper exposes parser(), the standalone live core
        # exposes core_parser() — while necessity_init, the admission
        # path under test, is the driver's own in both modes. Resolve
        # the factory lazily: an eager getattr default would evaluate
        # core_parser on the wrapper, which does not have one.
        parser = controller.parser if hasattr(controller, "parser") else controller.core_parser
        args = parser().parse_args(["init", str(self.state), "--run-id", self.run_id,
            "--plan", "docs/plan/active/001-test.md", "--plan-digest", digest(self.f.plan.read_bytes()),
            "--source-head", self.source, "--primary-invariant-digest", digest("one invariant"),
            "--lifecycle-state", str(self.lifecycle), "--implementation-mode", "parent_direct",
            "--reviewer-registry", str(self.f.registry), "--execution-policy", "docs/agent/delegation-policy.json",
            "--execution-policy-commit", self.source, "--parent-timeout-evidence", str(fixture["path"])])
        try:
            with chdir(self.repo), mock.patch.object(controller, "necessity_read_lock", changed_at_source_lock):
                with self.assertRaises(controller.StateError):
                    controller.necessity_init(args)
            self.assertFalse(self.state.exists())
            self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
            self.assertFalse(Path(str(self.state) + ".events.jsonl.records").exists())
            self.assertFalse(Path(str(self.state) + ".lock").exists())
            self.assertFalse(state_parent.exists())
            self.assertFalse(self.lifecycle.exists())
            self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
            self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
        finally:
            product.write_bytes(original)
        self.parent_timeout_start(fixture)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())

    def test_parent_timeout_rechecks_current_target_under_admission_locks(self):
        self.exercise_parent_timeout_admission_race()

    def test_generated_parent_timeout_rechecks_current_target_under_admission_locks(self):
        self.exercise_parent_timeout_admission_race(generated=True)

    def exercise_parent_timeout_fifo_evidence(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        authorization = fixture["path"].read_bytes()
        for key in ("authorization", "capture", "source_state", "source_journal", "referenced_journal"):
            with self.subTest(fifo_input=key):
                saved = self.base / "saved-regular-timeout-input"
                if key == "referenced_journal":
                    path = self.base / "unbound-fifo-journal"
                    changed = json.loads(authorization)
                    changed["source_journal"]["path"] = str(path)
                    fixture["path"].write_text(json.dumps(changed))
                else:
                    path = fixture["path"] if key == "authorization" else Path(fixture["authorization"][key]["path"])
                    path.rename(saved)
                os.mkfifo(path, 0o600)
                try:
                    refused = self.parent_timeout_start(fixture, prepare=generated, check=False, timeout=30)
                    self.assertNotEqual(refused.returncode, 0, refused.stdout)
                    self.assertFalse(self.state.exists())
                    self.assertFalse(self.lifecycle.exists())
                    self.assertFalse(Path(str(self.state) + ".events.jsonl").exists())
                    self.assertFalse(Path(str(self.state) + ".events.jsonl.records").exists())
                    self.assertFalse(Path(str(self.state) + ".lock").exists())
                    self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                finally:
                    path.unlink()
                    if key != "referenced_journal":
                        saved.rename(path)
                    fixture["path"].write_bytes(authorization)
                self.assertEqual({item: item.read_bytes() for item in fixture["originals"]}, fixture["originals"])
        self.parent_timeout_start(fixture, prepare=generated)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())

    def test_parent_timeout_rejects_fifo_evidence_without_effects(self):
        self.exercise_parent_timeout_fifo_evidence()

    def test_generated_parent_timeout_rejects_fifo_evidence_without_effects(self):
        self.exercise_parent_timeout_fifo_evidence(generated=True)

    def exercise_parent_timeout_registry_recheck_races(self, *, generated=False):
        case = NecessityExecutionTest()
        case.setUp()
        try:
            fixture = case.parent_timeout_fixture(generated=generated)
            snapshot = self.base / "parent-timeout-registry-race-snapshot"
            snapshot_saved = self.parent_timeout_snapshot_case(case, snapshot)
            for index, kind in enumerate(("missing_lock", "fifo_registry", "public_registry", "hardlink_registry")):
                with self.subTest(registry_race=kind):
                    if index:
                        self.parent_timeout_restore_case(case, snapshot, snapshot_saved)
                    original_driver = None
                    try:
                        registry = case.f.registry
                        lock = Path(str(registry) + ".lock")
                        saved = case.base / "saved-registry-race-input"
                        alias = case.base / "raced-registry-hardlink"
                        original_driver = case.driver
                        actor = case.base / "registry-race-controller.py"
                        actor.write_text(f"""
import importlib.util
import os
from pathlib import Path
import sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("raced_timeout_controller", {str(original_driver)!r})
controller = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = controller
spec.loader.exec_module(controller)
registry = Path({str(registry)!r})
lock = Path({str(lock)!r})
saved = Path({str(saved)!r})
alias = Path({str(alias)!r})
kind = {kind!r}
original = controller.read_reviewer_registry
changed = False
def mutate_after_initial_private_read(path, **kwargs):
    global changed
    value = original(path, **kwargs)
    if path == registry and kwargs.get("require_private") and not changed:
        changed = True
        if kind == "missing_lock":
            lock.rename(saved)
        elif kind == "fifo_registry":
            registry.rename(saved)
            os.mkfifo(registry, 0o600)
        elif kind == "public_registry":
            registry.chmod(0o644)
        else:
            os.link(registry, alias)
    return value
controller.read_reviewer_registry = mutate_after_initial_private_read
# Amendment 15 (round 6): the argparse factory is parser() on the era
# wrapper driver and core_parser() on the standalone live core.
parser = controller.parser if hasattr(controller, "parser") else controller.core_parser
try:
    controller.necessity_init(parser().parse_args())
except (controller.StateError, OSError):
    raise SystemExit(77)
                        """)
                        case.driver = actor
                        refused = case.parent_timeout_start(fixture, check=False, timeout=30)
                        self.assertEqual(refused.returncode, 77, refused.stderr)
                        self.assertFalse(case.state.exists())
                        self.assertFalse(case.lifecycle.exists())
                        self.assertFalse(Path(str(case.state) + ".events.jsonl").exists())
                        self.assertFalse(Path(str(case.state) + ".events.jsonl.records").exists())
                        self.assertFalse(Path(str(case.state) + ".lock").exists())
                        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                        if kind == "missing_lock":
                            self.assertTrue(saved.is_file())
                            self.assertFalse(lock.exists())
                        elif kind == "fifo_registry":
                            self.assertTrue(stat.S_ISFIFO(registry.stat().st_mode))
                        elif kind == "public_registry":
                            self.assertEqual(stat.S_IMODE(registry.stat().st_mode), 0o644)
                        else:
                            self.assertEqual(registry.stat().st_nlink, 2)
                    finally:
                        if original_driver is not None:
                            case.driver = original_driver
                            if saved.exists():
                                target = lock if kind == "missing_lock" else registry
                                target.unlink(missing_ok=True)
                                saved.rename(target)
                            registry.chmod(0o600)
                            alias.unlink(missing_ok=True)
                            self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
        finally:
            case.tearDown()

    def test_parent_timeout_registry_races_refuse_without_recreating_locks(self):
        self.exercise_parent_timeout_registry_recheck_races()

    def test_generated_parent_timeout_registry_races_refuse_without_recreating_locks(self):
        self.exercise_parent_timeout_registry_recheck_races(generated=True)

    def exercise_parent_timeout_unsafe_state_lock(self, *, generated=False):
        case = NecessityExecutionTest()
        case.setUp()
        try:
            fixture = case.parent_timeout_fixture(generated=generated)
            snapshot = self.base / "parent-timeout-unsafe-state-lock-snapshot"
            saved = self.parent_timeout_snapshot_case(case, snapshot)
            for index, kind in enumerate(("fifo", "public", "hardlink")):
                with self.subTest(state_lock=kind):
                    if index:
                        self.parent_timeout_restore_case(case, snapshot, saved)
                    lock = Path(str(case.state) + ".lock")
                    unrelated = case.base / "unrelated-private-lock-storage"
                    unrelated.write_bytes(b"preserve independent storage\n")
                    unrelated.chmod(0o600)
                    if kind == "fifo":
                        os.mkfifo(lock, 0o600)
                    elif kind == "public":
                        lock.write_bytes(b"preserve public lock\n")
                        lock.chmod(0o644)
                    else:
                        os.link(unrelated, lock)
                    before = lock.stat()
                    # The timeout is a hang guard: the command must refuse the
                    # unsafe lock instead of blocking on it. Thirty seconds
                    # leaves room for startup on a slow 2 vCPU host, where the
                    # refusal itself was measured beyond the former five.
                    refused = case.parent_timeout_start(fixture, prepare=generated, check=False, timeout=30)
                    self.assertNotEqual(refused.returncode, 0, refused.stdout)
                    self.assertFalse(case.state.exists())
                    self.assertFalse(case.lifecycle.exists())
                    self.assertFalse(Path(str(case.state) + ".events.jsonl").exists())
                    self.assertFalse(Path(str(case.state) + ".events.jsonl.records").exists())
                    self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
                    self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])
                    after = lock.stat()
                    self.assertEqual((after.st_dev, after.st_ino, after.st_mode, after.st_uid, after.st_nlink),
                                     (before.st_dev, before.st_ino, before.st_mode, before.st_uid, before.st_nlink))
                    self.assertEqual(unrelated.read_bytes(), b"preserve independent storage\n")
                    if kind == "public":
                        self.assertEqual(lock.read_bytes(), b"preserve public lock\n")
                    lock.unlink()
                    lock.write_bytes(b"existing private regular execution lock\n")
                    lock.chmod(0o600)
                    case.parent_timeout_start(fixture, prepare=generated)
                    self.assertEqual(case.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())
        finally:
            case.tearDown()

    def test_parent_timeout_rejects_unsafe_existing_state_locks(self):
        self.exercise_parent_timeout_unsafe_state_lock()

    def test_generated_parent_timeout_rejects_unsafe_existing_state_locks(self):
        self.exercise_parent_timeout_unsafe_state_lock(generated=True)

    def test_parent_timeout_refuses_another_registered_checkout(self):
        fixture = self.parent_timeout_fixture()
        original_repo, original_driver = self.repo, self.driver
        original_plan, original_child = self.f.plan, self.f.child_plan
        other = self.base / "different-registered-timeout-checkout"
        subprocess.run(["git", "worktree", "add", "--quiet", "--detach", str(other), self.source], cwd=self.repo, check=True)
        (other / "allowed.txt").write_bytes((self.repo / "allowed.txt").read_bytes())
        self.repo = self.f.repo = other
        self.f.plan = other / original_plan.relative_to(original_repo)
        self.f.child_plan = other / original_child.relative_to(original_repo)
        try:
            self.assert_parent_timeout_refusal(fixture)
        finally:
            self.repo = self.f.repo = original_repo
            self.driver = original_driver
            self.f.plan, self.f.child_plan = original_plan, original_child
        self.parent_timeout_start(fixture)
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def exercise_parent_timeout_operational_paths(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        authorization = fixture["path"].read_bytes()
        current_candidate = Path(fixture["authorization"]["current_candidate"]["path"])
        identities = [fixture["source_state"], Path(fixture["source"]["journal"]["path"]), self.f.registry, fixture["pointer"]]
        for identity in identities:
            lock = identity.with_name(identity.name + ".lock")
            before = lock.read_bytes() if lock.exists() else None
            mode = lock.stat().st_mode & 0o777 if lock.exists() else None
            with self.subTest(lock=str(lock)):
                lock.write_bytes(current_candidate.read_bytes())
                lock.chmod(0o600)
                changed = json.loads(authorization)
                changed["current_candidate"] = {"path": str(lock), "digest": digest(lock.read_bytes())}
                fixture["path"].write_text(json.dumps(changed))
                try:
                    self.assert_parent_timeout_refusal(fixture)
                finally:
                    if before is None:
                        lock.unlink()
                    else:
                        lock.write_bytes(before)
                        lock.chmod(mode)
                    fixture["path"].write_bytes(authorization)
        original_lifecycle = self.lifecycle
        journal = Path(str(self.state) + ".events.jsonl")
        for parent in (self.state, journal, Path(str(journal) + ".records"), Path(str(self.state) + ".lock")):
            with self.subTest(output_parent=str(parent)):
                self.lifecycle = parent / "nested-lifecycle.json"
                changed = json.loads(authorization)
                changed["new_lifecycle_path"] = str(self.lifecycle)
                fixture["path"].write_text(json.dumps(changed))
                self.assert_parent_timeout_refusal(fixture)
        self.lifecycle = original_lifecycle
        fixture["path"].write_bytes(authorization)
        self.parent_timeout_start(fixture)

    def test_parent_timeout_refuses_operational_lock_inputs_and_output_ancestry(self):
        self.exercise_parent_timeout_operational_paths()

    def test_generated_parent_timeout_refuses_operational_lock_inputs_and_output_ancestry(self):
        self.exercise_parent_timeout_operational_paths(generated=True)

    def exercise_parent_timeout_large_history_restoration(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated, large_history=True)
        journal = Path(fixture["source"]["journal"]["path"])
        self.assertGreater(journal.stat().st_size, 128 * 1024)
        self.parent_timeout_start(fixture)
        child = self.snapshot()
        self.assertEqual(child["current_work"], STATE_MODULE.necessity_initial_work())
        self.assertEqual(child["prior_execution"]["cumulative_known"],
            {key: fixture["source"]["current_work"][key] for key in STATE_MODULE.NECESSITY_COUNTERS})
        restored = json.loads(self.cli("current-work", "--state", self.state).stdout)
        rows = restored["retained_unfinished_executions"]
        self.assertEqual([row["state_path"] for row in rows], [str(fixture["source_state"])])
        self.assertEqual(rows[0]["authority"], "retained_non_runnable")
        self.assertEqual(rows[0]["state"], "diagnosis_required")
        self.assertEqual(rows[0]["current_work"], fixture["source"]["current_work"])
        self.assertEqual(rows[0]["candidate"], fixture["authorization"]["source_candidate"])
        self.assertEqual(rows[0]["admitted_candidate"], fixture["authorization"]["current_candidate"])
        self.assertIsNone(restored["current_work"]["review"])
        self.assertIsNone(restored["current_work"]["authoritative"])
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_large_history_and_retained_restoration(self):
        self.exercise_parent_timeout_large_history_restoration()

    def test_generated_parent_timeout_large_history_and_retained_restoration(self):
        self.exercise_parent_timeout_large_history_restoration(generated=True)

    def exercise_parent_timeout_retained_findings(self, *, generated=False, severity="High"):
        fixture = self.parent_timeout_fixture(generated=generated, source_findings=[severity])
        self.assert_parent_timeout_refusal(fixture)
        restored = json.loads(self.cli("current-work", "--state", fixture["source_state"]).stdout)
        self.assertEqual(restored["current_work"]["review"]["evidence"]["finding_severities"], [severity])
        self.assertEqual(restored["current_work"]["failure"], fixture["source"]["current_work"]["failure"])
        self.assertEqual(restored["current_work"]["diagnosis"], fixture["source"]["current_work"]["diagnosis"])
        self.assertEqual(fixture["pointer"].read_bytes(), fixture["pointer_bytes"])
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_refuses_retained_high_findings(self):
        self.exercise_parent_timeout_retained_findings()

    def test_generated_parent_timeout_refuses_retained_medium_findings(self):
        self.exercise_parent_timeout_retained_findings(generated=True, severity="Medium")

    def exercise_parent_timeout_explicit_published_context(self, *, generated=False):
        fixture = self.parent_timeout_fixture(generated=generated)
        old_candidate = Path(fixture["authorization"]["source_candidate"]["path"])
        old_candidate_before = old_candidate.read_bytes()
        product = self.repo / "allowed.txt"
        unaccepted = product.read_bytes()
        baseline = subprocess.check_output(["git", "show", self.source + ":allowed.txt"], cwd=self.repo)
        prefix = b"Separately authorized offline published context\n"
        product.write_bytes(prefix + baseline)
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish only separately authorized synthetic context, never the stopped candidate"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        product.write_bytes(prefix + unaccepted)
        changed = dict(fixture["authorization"], new_source_head=self.source)
        fixture["path"].write_text(json.dumps(changed))
        self.assert_parent_timeout_refusal(fixture)
        current = self.base / "explicit-published-context-candidate.patch"
        current.write_bytes(subprocess.check_output(["git", "diff", "--binary", "--full-index", self.source,
                                                     "--", "allowed.txt"], cwd=self.repo))
        current.chmod(0o600)
        self.assertNotEqual(current.read_bytes(), old_candidate_before)
        changed.update(current_candidate={"path": str(current), "digest": digest(current.read_bytes())},
            candidate_provenance="Separately authorized synthetic context adds a published prefix; the explicitly retained current patch targets that new baseline. No stopped candidate was accepted or changed.")
        fixture["path"].write_text(json.dumps(changed))
        self.parent_timeout_start(fixture)
        self.assertEqual(old_candidate.read_bytes(), old_candidate_before)
        self.assertEqual(self.snapshot()["current_work"], STATE_MODULE.necessity_initial_work())
        self.assertEqual({path: path.read_bytes() for path in fixture["originals"]}, fixture["originals"])

    def test_parent_timeout_binds_explicit_published_context_without_reusing_old_credit(self):
        self.exercise_parent_timeout_explicit_published_context()

    def test_generated_parent_timeout_binds_explicit_published_context_without_reusing_old_credit(self):
        self.exercise_parent_timeout_explicit_published_context(generated=True)

    # --- Issue #117: recorded lifecycle paths and unstarted-fresh retirement ---












    def strip_recorded_lifecycle_path(self):
        """Rewrite this execution as an old-form ledger without the record.

        Both the stored projection and the retained journal genesis lose
        the field, exactly as a ledger written before the recording rule.
        """
        payload = json.loads(self.state.read_text())
        del payload["candidate_lifecycle_path"]
        self.state.write_bytes(STATE_MODULE.necessity_bytes(payload))
        journal = Path(payload["journal"]["path"])
        lines = journal.read_bytes().splitlines(keepends=True)
        header = json.loads(lines[0])
        del header["genesis"]["candidate_lifecycle_path"]
        lines[0] = STATE_MODULE.necessity_bytes(header)
        journal.write_bytes(b"".join(lines))

    def test_necessity_lifecycle_path_recorded_and_omission_resolves(self):
        self.setup_policy()
        self.initialize()
        state = self.snapshot()
        self.assertEqual(state["candidate_lifecycle_path"], str(Path(self.lifecycle).resolve()))
        (self.repo / "allowed.txt").write_text("first product target\n")
        self.serial += 1
        omitted = self.cli("record", self.state, "--run-id", self.run_id,
                           "--event-id", f"event-{self.serial}", "--event-type", "elapsed_checkpoint",
                           "--implementation-mode", "parent_direct", check=False)
        self.assertEqual(omitted.returncode, 0, omitted.stderr)
        other = self.base / "necessity-other-lifecycle.json"
        other.write_text("other lifecycle\n")
        self.serial += 1
        mismatched = self.cli("record", self.state, "--run-id", self.run_id,
                              "--event-id", f"event-{self.serial}", "--event-type", "elapsed_checkpoint",
                              "--implementation-mode", "parent_direct", "--lifecycle-state", other,
                              check=False)
        self.assertNotEqual(mismatched.returncode, 0)
        self.assertIn("candidate lifecycle identity mismatch", mismatched.stderr)

    def test_necessity_old_form_ledger_keeps_previous_lifecycle_route(self):
        self.setup_policy()
        self.initialize()
        (self.repo / "allowed.txt").write_text("first product target\n")
        self.strip_recorded_lifecycle_path()
        self.assertNotIn("candidate_lifecycle_path", self.snapshot())
        self.serial += 1
        refused = self.cli("record", self.state, "--run-id", self.run_id,
                           "--event-id", f"event-{self.serial}", "--event-type", "elapsed_checkpoint",
                           "--implementation-mode", "parent_direct", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("requires its lifecycle path", refused.stderr)
        self.serial += 1
        supplied = self.cli("record", self.state, "--run-id", self.run_id,
                            "--event-id", f"event-{self.serial}", "--event-type", "elapsed_checkpoint",
                            "--implementation-mode", "parent_direct", "--lifecycle-state", self.lifecycle,
                            check=False)
        self.assertEqual(supplied.returncode, 0, supplied.stderr)

    def test_necessity_tampered_recorded_lifecycle_path_refuses(self):
        self.setup_policy()
        self.initialize()
        payload = json.loads(self.state.read_text())
        payload["candidate_lifecycle_path"] = str(self.base / "tampered-lifecycle.json")
        self.state.write_text(json.dumps(payload))
        self.serial += 1
        refused = self.cli("record", self.state, "--run-id", self.run_id,
                           "--event-id", f"event-{self.serial}", "--event-type", "elapsed_checkpoint",
                           "--implementation-mode", "parent_direct", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("diverged from its retained journal prefix", refused.stderr)
        gate = self.gate("execution")
        self.assertNotEqual(gate.returncode, 0)





































class SpecificationAliasTest(unittest.TestCase):
    """The renamed workflow specification resolves from history (#136 D-4).

    A preserved plan declares SPEC_PLAN_WORKFLOW.md. Since stage D-5R
    B5 the live tree carries neither spelling, so the core resolves
    the alias only against the state's own era commit: the renamed
    spelling wins only when that commit contains it and not the
    declared one. The parallel group authority's own resolver retired
    with its host in B5, and the finite-admission spelling reader with
    the abandoned admission in the same batch.
    """

    def test_core_resolver_uses_the_era_commit(self) -> None:
        state = load_state_module(STATE_SCRIPT)

        def git(root: Path, *args: str) -> str:
            return subprocess.run(["git", "-C", str(root), *args], check=True,
                                  capture_output=True, text=True).stdout.strip()

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            git(root, "init", "-q", "-b", "main")
            git(root, "config", "user.email", "test@example.invalid")
            git(root, "config", "user.name", "Test")
            (root / "docs" / "agent").mkdir(parents=True)
            (root / "docs" / "agent" / "SPEC_PRESERVED_PLANS.md").write_text(
                "# preserved plans\n", encoding="utf-8")
            git(root, "add", ".")
            git(root, "commit", "-qm", "renamed tree")
            commit = git(root, "rev-parse", "HEAD")
            declared = "docs/agent/SPEC_PLAN_WORKFLOW.md"
            # Live-tree presence no longer resolves the alias: without
            # the era commit the declared spelling stands, even though
            # the renamed spelling is the only one on disk.
            self.assertEqual(state.resolve_specification_path(root, declared), declared)
            self.assertEqual(state.resolve_specification_path(root, declared, commit),
                             "docs/agent/SPEC_PRESERVED_PLANS.md")
            unchanged = "docs/agent/SPEC_VALIDATION.md"
            self.assertEqual(state.resolve_specification_path(root, unchanged, commit), unchanged)
            (root / "docs" / "agent" / "SPEC_PLAN_WORKFLOW.md").write_text(
                "# historical spelling present\n", encoding="utf-8")
            git(root, "add", ".")
            git(root, "commit", "-qm", "both spellings")
            commit = git(root, "rev-parse", "HEAD")
            self.assertEqual(state.resolve_specification_path(root, declared, commit), declared)


class DelegatedWriteTrialTest(unittest.TestCase):
    """Delegated-write vessel stage 2: necessity-2 policy reading, the
    schema 8 historical split in published_policy, and the schema 9
    trial machinery (acceptance records, genesis, fold, reservation)."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="delegated-write-trial-"))
        self.addCleanup(shutil.rmtree, self.base, True)
        # Each test registers its fixture repositories under its own
        # numeric repository identity, so the shared control directory
        # never mixes two tests' records; the record and lock files
        # are removed again when the test ends.
        self.repository_id = 2_000_000_000 + zlib.crc32(str(self.base).encode("utf-8")) % 100_000_000
        for candidate_id in (self.repository_id, self.repository_id + 1):
            stem = STATE_MODULE.control_record_stem(f"example.invalid/{candidate_id}")
            self.addCleanup(stem.with_suffix(".json").unlink, missing_ok=True)
            self.addCleanup(stem.with_suffix(".lock").unlink, missing_ok=True)
            self.addCleanup(shutil.rmtree,
                            STATE_MODULE.control_history_directory(stem),
                            ignore_errors=True)

            def remove_payloads(stem=stem):
                for payload in STATE_MODULE.control_directory().glob(
                        stem.name + ".pending-*"):
                    payload.unlink(missing_ok=True)
            self.addCleanup(remove_payloads)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        for arguments in (["init", "-q"], ["config", "user.email", "trial@example.invalid"],
                          ["config", "user.name", "Trial Fixture"],
                          ["config", "commit.gpgsign", "false"]):
            subprocess.run(["git", *arguments], cwd=self.repo, check=True)
        self.policy_file = self.repo / "docs/agent/delegation-policy.json"
        self.policy_file.parent.mkdir(parents=True)

    def git(self, *arguments):
        return subprocess.run(["git", *arguments], cwd=self.repo, check=True,
                              stdout=subprocess.PIPE, text=True).stdout.strip()

    def commit_all(self, message):
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", message], cwd=self.repo, check=True)
        return self.git("rev-parse", "HEAD")

    def write_policy(self, value):
        self.policy_file.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")

    def policy_v1(self, adoption=None):
        value = json.loads((ROOT / "template/docs/agent/delegation-policy.json.jinja").read_text())
        value.update(owner_instruction="Necessity trial fixture instruction.",
                     owner_source="offline fixture; not operational adoption",
                     controller_adoption_commit=adoption)
        # The seed advances to necessity-2 at adoption; the v1 fixture pins
        # the necessity-1 shape explicitly instead of inheriting the seed.
        value["schema_version"] = 1
        value["policy_version"] = "necessity-1"
        value.pop("write_delegation", None)
        return value

    def policy_v2(self, adoption=None):
        value = self.policy_v1(adoption)
        value["schema_version"] = 2
        value["policy_version"] = "necessity-2"
        value["write_delegation"] = json.loads(json.dumps(STATE_MODULE.NECESSITY_WRITE_DELEGATION))
        return value

    def policy_v3(self, adoption=None):
        value = self.policy_v2(adoption)
        value["schema_version"] = 3
        value["policy_version"] = "necessity-3"
        value["execution_mode"] = STATE_MODULE.STANDING_EXECUTION_MODE
        value["write_delegation"] = json.loads(
            json.dumps(STATE_MODULE.NECESSITY_WRITE_DELEGATION_STANDING))
        return value

    def read_policy(self, commit, *, adopted=False):
        with chdir(self.repo):
            return STATE_MODULE.necessity_policy(
                "docs/agent/delegation-policy.json", commit, adopted=adopted)

    def test_necessity1_policy_still_reads(self):
        self.write_policy(self.policy_v1())
        self.commit_all("policy v1")
        policy = self.read_policy(None)
        self.assertEqual(policy["value"]["policy_version"], "necessity-1")

    def test_necessity2_policy_reads_only_the_canonical_permission(self):
        self.write_policy(self.policy_v2())
        self.commit_all("policy v2")
        policy = self.read_policy(None)
        self.assertEqual(policy["value"]["policy_version"], "necessity-2")
        weakened = self.policy_v2()
        weakened["write_delegation"]["profiles"] = ["scoped_worker"]
        self.write_policy(weakened)
        with self.assertRaises(STATE_MODULE.StateError):
            self.read_policy(None)
        widened = self.policy_v2()
        widened["write_delegation"]["capability"] = "plan_implementation"
        self.write_policy(widened)
        with self.assertRaises(STATE_MODULE.StateError):
            self.read_policy(None)
        unsafe = self.policy_v2()
        unsafe["safety"]["refusal_bypass"] = True
        self.write_policy(unsafe)
        with self.assertRaises(STATE_MODULE.StateError):
            self.read_policy(None)
        missing = self.policy_v2()
        del missing["write_delegation"]
        missing["schema_version"] = 1
        missing["policy_version"] = "necessity-1"
        self.write_policy(missing)
        self.assertEqual(self.read_policy(None)["value"]["policy_version"], "necessity-1")

    def test_published_policy_accepts_only_the_necessity2_step(self):
        (self.repo / "seed.txt").write_text("seed\n")
        control = self.commit_all("control")
        self.write_policy(self.policy_v1(control))
        first = self.commit_all("policy v1")
        old = self.read_policy(first, adopted=True)
        self.write_policy(self.policy_v2(first))
        second = self.commit_all("policy v2")
        current = self.read_policy(second, adopted=True)
        with chdir(self.repo):
            STATE_MODULE.published_policy(old, current)
        changed = self.policy_v2(first)
        changed["owner_instruction"] = "A different owner instruction."
        self.write_policy(changed)
        third = self.commit_all("policy v2 changed")
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.published_policy(old, self.read_policy(third, adopted=True))

    def test_necessity3_policy_reads_only_the_canonical_standing_permission(self):
        self.write_policy(self.policy_v3())
        self.commit_all("policy v3")
        policy = self.read_policy(None)
        self.assertEqual(policy["value"]["policy_version"], "necessity-3")
        self.assertEqual(policy["value"]["execution_mode"],
                         STATE_MODULE.STANDING_EXECUTION_MODE)
        # The trial state is not the standing permission: a necessity-3
        # policy still carrying the one-shot trial state is refused.
        trial_state = self.policy_v3()
        trial_state["write_delegation"] = json.loads(
            json.dumps(STATE_MODULE.NECESSITY_WRITE_DELEGATION))
        self.write_policy(trial_state)
        with self.assertRaises(STATE_MODULE.StateError):
            self.read_policy(None)
        # The standing form does not admit the parent-direct form.
        parent_form = self.policy_v3()
        parent_form["execution_mode"] = "parent_direct"
        self.write_policy(parent_form)
        with self.assertRaises(STATE_MODULE.StateError):
            self.read_policy(None)
        # A narrowed profile list weakens the fixed permission.
        weakened = self.policy_v3()
        weakened["write_delegation"]["profiles"] = ["scoped_worker"]
        self.write_policy(weakened)
        with self.assertRaises(STATE_MODULE.StateError):
            self.read_policy(None)
        # The version markers must advance together.
        mismatched = self.policy_v3()
        mismatched["policy_version"] = "necessity-2"
        self.write_policy(mismatched)
        with self.assertRaises(STATE_MODULE.StateError):
            self.read_policy(None)

    def test_published_policy_accepts_only_the_necessity3_step(self):
        (self.repo / "seed.txt").write_text("seed\n")
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        first = self.commit_all("policy v2")
        old = self.read_policy(first, adopted=True)
        self.write_policy(self.policy_v3(first))
        second = self.commit_all("policy v3")
        current = self.read_policy(second, adopted=True)
        with chdir(self.repo):
            STATE_MODULE.published_policy(old, current)
        # An owner change inside the step is refused.
        changed = self.policy_v3(first)
        changed["owner_instruction"] = "A different owner instruction."
        self.write_policy(changed)
        third = self.commit_all("policy v3 changed")
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.published_policy(old, self.read_policy(third, adopted=True))
        # Skipping a generation (necessity-1 straight to necessity-3) is
        # refused.
        self.write_policy(self.policy_v1(control))
        fourth = self.commit_all("policy v1 again")
        older = self.read_policy(fourth, adopted=True)
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.published_policy(older, current)
        # Going back from necessity-3 to necessity-2 is refused.
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.published_policy(current, old)

    def test_policy_permissions_follow_the_generation(self):
        self.write_policy(self.policy_v1())
        self.commit_all("policy v1")
        first = STATE_MODULE.necessity_policy_permissions(self.read_policy(None)["value"])
        self.assertEqual(first, {
            "generation": "necessity-1", "execution_mode": "parent_direct",
            "parent_direct_start": True, "trial_start": False, "standing_start": False,
        })
        self.write_policy(self.policy_v2())
        self.commit_all("policy v2")
        second = STATE_MODULE.necessity_policy_permissions(self.read_policy(None)["value"])
        self.assertEqual(second, {
            "generation": "necessity-2", "execution_mode": "parent_direct",
            "parent_direct_start": True, "trial_start": True, "standing_start": False,
        })
        self.write_policy(self.policy_v3())
        self.commit_all("policy v3")
        third = STATE_MODULE.necessity_policy_permissions(self.read_policy(None)["value"])
        self.assertEqual(third, {
            "generation": "necessity-3",
            "execution_mode": STATE_MODULE.STANDING_EXECUTION_MODE,
            "parent_direct_start": False, "trial_start": False, "standing_start": True,
        })

    def trial_record(self, source_head="a" * 40):
        scope = ["scripts/lint-project-workflow.sh", "tests/smoke.sh"]
        return {
            "work_reference": {"type": "issue_trial", "issue_number": 999,
                               "issue_url": "https://example.invalid/issues/999"},
            "trial_approval_id": "trial-approval-1",
            "source_head": source_head,
            "invariant": "one bounded invariant",
            "acceptance": "one acceptance condition",
            "write_scope": ["product/example.py"],
            "risk": "low", "ambiguity": "medium", "tier": 1,
            "validation": {"focused": ["focused-check"], "authoritative": ["authoritative-check"]},
            "validation_authority": {"rule_id": "mandatory-validation-fixed-scope-v1",
                                     "scope": scope,
                                     "scope_digest": canonical_digest(
                                         {"rule_id": "mandatory-validation-fixed-scope-v1",
                                          "scope": scope})},
            "backend": "codex", "profile": "scoped_worker",
            "profile_config_digest": digest("profile"),
            "validation_route": "vps_handoff",
            "candidate_attempts": {"initial": 1, "correction": 1},
        }

    def test_trial_acceptance_validation(self):
        STATE_MODULE.validate_trial_acceptance(self.trial_record())
        for mutate in (
                lambda record: record.update(risk="high"),
                lambda record: record.update(profile="other_worker"),
                lambda record: record.update(tier=2),
                lambda record: record.update(validation_route="local"),
                lambda record: record.update(candidate_attempts={"initial": 2, "correction": 1}),
                lambda record: record["validation_authority"].update(scope_digest=digest("tampered")),
                lambda record: record["validation_authority"].update(rule_id="declared-rule-v9"),
                lambda record: record.update(write_scope=["../outside.py"]),
        ):
            record = self.trial_record()
            mutate(record)
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.validate_trial_acceptance(record)

    def make_trial_state(self):
        policy = {"path": "docs/agent/delegation-policy.json", "commit": "b" * 40,
                  "digest": digest("policy"), "value": self.policy_v2("c" * 40),
                  "repository_digest": digest("repository")}
        record = self.trial_record()
        binding = {
            "approval_id": record["trial_approval_id"],
            "acceptance_path": "docs/agent/delegated-write-trials/999-fixture.json",
            "acceptance_record_digest": digest("record"),
            "acceptance_publication_commit": "d" * 40,
            "acceptance_source_head": record["source_head"],
            "invariant_digest": digest(record["invariant"]),
            "acceptance_condition_digest": digest(record["acceptance"]),
            "write_scope_digest": canonical_digest(record["write_scope"]),
            "validation_authority_rule_id": record["validation_authority"]["rule_id"],
            "validation_authority_scope_digest": record["validation_authority"]["scope_digest"],
            "validation_authority_floor_digest":
                STATE_MODULE.trial_authority_fixed_scope_digest(),
            "validation_commands": record["validation"],
            "backend": record["backend"], "profile": record["profile"],
            "profile_config_digest": record["profile_config_digest"],
            "validation_route": record["validation_route"],
        }
        journal_path = self.base / "trial.state.events.jsonl"
        state = {"schema_version": STATE_MODULE.TRIAL_SCHEMA_VERSION, "run_id": "trial-run-1",
                 "state": "active", "work_reference": record["work_reference"],
                 "source_head": record["source_head"], "implementation_mode": "candidate",
                 "execution_policy": policy, "trial": binding,
                 "journal": {"path": str(journal_path), "path_digest": digest(str(journal_path)),
                             "store_id": digest("store"), "device": 1, "inode": 2, "event_count": 0},
                 "current_work": STATE_MODULE.trial_initial_work(),
                 "genesis_digest": "", "event_chain_digest": "", "last_monotonic_ns": 0}
        state["genesis_digest"] = STATE_MODULE.canonical_digest(
            {key: state[key] for key in STATE_MODULE.TRIAL_IDENTITY_KEYS}
            | {"store_id": state["journal"]["store_id"]})
        state["event_chain_digest"] = state["genesis_digest"]
        STATE_MODULE.trial_projection(state)
        return state

    def fold(self, state, kind, evidence, event_id):
        arguments = SimpleNamespace(event_id=event_id, elapsed_seconds=0.0)
        event = STATE_MODULE.trial_new_event(state, arguments, kind, "", evidence)
        STATE_MODULE.trial_fold(state, event)
        return event

    def run_attempt(self, state, prefix, attempt_id):
        self.fold(state, "delegated_attempt_reserved",
                  {"attempt_id": attempt_id, "kind": "initial" if prefix == "initial" else "correction",
                   "basis_digest": "" if prefix == "initial" else self.basis}, f"{prefix}-reserve")
        self.fold(state, "delegated_attempt_started", {"attempt_id": attempt_id}, f"{prefix}-start")
        self.fold(state, "delegated_worker_finished",
                  {"attempt_id": attempt_id, "completion_digest": digest("completion")},
                  f"{prefix}-finish")
        self.fold(state, "candidate_received",
                  {"attempt_id": attempt_id, "paths": ["product/example.py"],
                   "diff_digest": digest("diff-" + attempt_id),
                   "result_state_digest": digest("result")}, f"{prefix}-candidate")

    def test_trial_fold_happy_path_and_reservation_bounds(self):
        state = self.make_trial_state()
        self.basis = ""
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "candidate_received",
                      {"attempt_id": "attempt-0", "paths": ["product/example.py"],
                       "diff_digest": digest("early"), "result_state_digest": digest("result")},
                      "early-candidate")
        self.run_attempt(state, "initial", "attempt-1")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_reserved",
                      {"attempt_id": "attempt-2", "kind": "initial", "basis_digest": ""},
                      "second-initial")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "candidate_ready_to_apply", {"diff_digest": digest("diff-attempt-1")},
                      "ready-early")
        self.fold(state, "parent_review",
                  {"receipt_digest": digest("receipt"), "manifest_digest": digest("manifest"),
                   "finding_severities": []}, "review")
        commands = [{"command": name, "exit_code": 0, "output_digest": digest(name)}
                    for name in ("focused-check", "authoritative-check")]
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-1", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": True, "commands": commands,
                   "failure_classification": "none", "attestation_digest": digest("attestation")},
                  "handoff")
        self.fold(state, "candidate_ready_to_apply", {"diff_digest": digest("diff-attempt-1")}, "ready")
        self.fold(state, "delegated_attempt_closed", {"outcome": "applied"}, "closed")
        self.fold(state, "implementation_accepted", {"commit": "e" * 40}, "accepted")
        self.assertEqual(state["state"], "accepted")
        self.assertEqual(state["current_work"]["accepted_commit"], "e" * 40)
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_reserved",
                      {"attempt_id": "attempt-3", "kind": "initial", "basis_digest": ""},
                      "after-acceptance")

    def test_trial_fold_scheme_redesign_closure(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        # The scheme-redesign closure must carry its reason: the bare
        # outcome alone does not record why the admitted scheme was
        # retired, so the closure is refused without one.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_closed",
                      {"outcome": "aborted_scheme_redesign"}, "close-aborted-no-reason")
        # A reason belongs to the scheme-redesign outcome alone: the
        # other outcomes keep their exact evidence shape.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_closed",
                      {"outcome": "rejected", "reason": "not a redesign"},
                      "close-rejected-with-reason")
        closed = self.fold(state, "delegated_attempt_closed",
                           {"outcome": "aborted_scheme_redesign",
                            "reason": "the vessel scheme was redesigned (judgments M-P)"},
                           "close-aborted")
        self.assertEqual(closed["evidence"]["outcome"], "aborted_scheme_redesign")
        # The closure is terminal without being an acceptance or an
        # application: the approval stays consumed, no acceptance can
        # follow, and no further attempt can be reserved.
        self.assertTrue(STATE_MODULE.trial_terminal(state))
        self.assertEqual(state["state"], "active")
        self.assertIsNone(state["current_work"]["accepted_commit"])
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "implementation_accepted", {"commit": "e" * 40},
                      "accept-after-abort")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_reserved",
                      {"attempt_id": "attempt-2", "kind": "initial", "basis_digest": ""},
                      "reserve-after-abort")

    def test_trial_fold_reservation_cancellation_unblocks_closure(self):
        state = self.make_trial_state()
        self.fold(state, "delegated_attempt_reserved",
                  {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""},
                  "cancel-reserve")
        # The cancellation names the reserved attempt and carries its
        # reason: a mismatched identity, or the bare identity alone,
        # records nothing.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_reservation_cancelled",
                      {"attempt_id": "attempt-other",
                       "reason": "the worker launch failed"}, "cancel-wrong-attempt")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_reservation_cancelled",
                      {"attempt_id": "attempt-1"}, "cancel-no-reason")
        # While the reservation stands, no closure can be recorded.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_closed", {"outcome": "rejected"},
                      "close-before-cancel")
        self.fold(state, "delegated_attempt_reservation_cancelled",
                  {"attempt_id": "attempt-1", "reason": "the worker launch failed"},
                  "cancel-attempt")
        work = state["current_work"]
        self.assertIsNone(work["open_attempt"])
        # The reservation stays consumed: the approval it spent is not
        # returned, and no new initial attempt can be reserved.
        self.assertEqual(work["reservations"], {"initial": 1, "correction": 0})
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_reserved",
                      {"attempt_id": "attempt-2", "kind": "initial", "basis_digest": ""},
                      "reserve-after-cancel")
        # The ordinary rejection closure now records.
        self.fold(state, "delegated_attempt_closed", {"outcome": "rejected"}, "close-after-cancel")
        self.assertTrue(STATE_MODULE.trial_terminal(state))

    def test_trial_fold_reservation_cancellation_refuses_a_started_attempt(self):
        state = self.make_trial_state()
        self.fold(state, "delegated_attempt_reserved",
                  {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""},
                  "started-reserve")
        self.fold(state, "delegated_attempt_started", {"attempt_id": "attempt-1"},
                  "started-start")
        # A started attempt may have a running worker, so the
        # cancellation never applies to it.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_reservation_cancelled",
                      {"attempt_id": "attempt-1", "reason": "the worker launch failed"},
                      "cancel-started")

    def test_trial_fold_launch_failure_unblocks_closure(self):
        state = self.make_trial_state()
        self.fold(state, "delegated_attempt_reserved",
                  {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""},
                  "launch-reserve")
        self.fold(state, "delegated_attempt_started", {"attempt_id": "attempt-1"},
                  "launch-start")
        # The launch failure names the started attempt and carries its
        # reason: a mismatched identity, or the bare identity alone,
        # records nothing.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_launch_failed",
                      {"attempt_id": "attempt-other",
                       "reason": "the profile model is not served"}, "launch-wrong-attempt")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_launch_failed",
                      {"attempt_id": "attempt-1"}, "launch-no-reason")
        # While the started attempt stands, no closure can be recorded.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_closed", {"outcome": "rejected"},
                      "close-before-launch-failure")
        self.fold(state, "delegated_attempt_launch_failed",
                  {"attempt_id": "attempt-1",
                   "reason": "the profile model is not served"}, "launch-failed")
        work = state["current_work"]
        self.assertIsNone(work["open_attempt"])
        # The reservation stays consumed: the approval it spent is not
        # returned, and no new initial attempt can be reserved.
        self.assertEqual(work["reservations"], {"initial": 1, "correction": 0})
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_reserved",
                      {"attempt_id": "attempt-2", "kind": "initial", "basis_digest": ""},
                      "reserve-after-launch-failure")
        # The ordinary rejection closure now records.
        self.fold(state, "delegated_attempt_closed", {"outcome": "rejected"},
                  "close-after-launch-failure")
        self.assertTrue(STATE_MODULE.trial_terminal(state))

    def test_trial_fold_launch_failure_refuses_a_reserved_attempt(self):
        state = self.make_trial_state()
        self.fold(state, "delegated_attempt_reserved",
                  {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""},
                  "reserved-only-reserve")
        # A reserved attempt has no start to fail: the reservation
        # cancellation is its ending, never the launch failure.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_launch_failed",
                      {"attempt_id": "attempt-1", "reason": "the worker launch failed"},
                      "launch-fail-reserved")

    def test_trial_fold_correction_launch_failure_drops_candidate(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        closed = self.fold(state, "delegated_attempt_closed", {"outcome": "correction_requested"},
                           "correction-close")
        self.fold(state, "delegated_attempt_reserved",
                  {"attempt_id": "attempt-2", "kind": "correction",
                   "basis_digest": closed["event_digest"]}, "correction-reserve")
        self.fold(state, "delegated_attempt_started", {"attempt_id": "attempt-2"},
                  "correction-start")
        self.assertIsNotNone(state["current_work"]["candidate"])
        self.fold(state, "delegated_attempt_launch_failed",
                  {"attempt_id": "attempt-2",
                   "reason": "the correction worker launch failed"},
                  "correction-launch-failed")
        work = state["current_work"]
        self.assertIsNone(work["open_attempt"])
        # The superseded candidate is dropped with its correction: it
        # cannot be reviewed, validated or applied afterwards.
        self.assertIsNone(work["candidate"])
        self.assertIsNone(work["review"])
        self.assertIsNone(work["validation_handoff"])
        self.assertFalse(work["ready_to_apply"])
        # The correction slot stays consumed, so no replacement
        # correction can be reserved; the trial closes by rejection.
        self.assertEqual(work["reservations"], {"initial": 1, "correction": 1})
        self.fold(state, "delegated_attempt_closed", {"outcome": "rejected"},
                  "correction-close-after-launch-failure")
        self.assertTrue(STATE_MODULE.trial_terminal(state))

    def test_trial_fold_correction_reservation_cancellation_drops_candidate(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        closed = self.fold(state, "delegated_attempt_closed", {"outcome": "correction_requested"},
                           "correction-close")
        self.fold(state, "delegated_attempt_reserved",
                  {"attempt_id": "attempt-2", "kind": "correction",
                   "basis_digest": closed["event_digest"]}, "correction-reserve")
        self.assertIsNotNone(state["current_work"]["candidate"])
        self.fold(state, "delegated_attempt_reservation_cancelled",
                  {"attempt_id": "attempt-2",
                   "reason": "the correction worker launch was aborted"},
                  "correction-cancel")
        work = state["current_work"]
        self.assertIsNone(work["open_attempt"])
        # The superseded candidate is dropped with its correction: it
        # cannot be reviewed, validated or applied afterwards.
        self.assertIsNone(work["candidate"])
        self.assertIsNone(work["review"])
        self.assertIsNone(work["validation_handoff"])
        self.assertFalse(work["ready_to_apply"])
        # The correction slot stays consumed, so no replacement
        # correction can be reserved; the trial closes by rejection.
        self.assertEqual(work["reservations"], {"initial": 1, "correction": 1})
        self.fold(state, "delegated_attempt_closed", {"outcome": "rejected"},
                  "correction-close-after-cancel")
        self.assertTrue(STATE_MODULE.trial_terminal(state))

    def test_trial_fold_correction_round(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        closed = self.fold(state, "delegated_attempt_closed", {"outcome": "correction_requested"},
                           "close-correction")
        self.basis = closed["event_digest"]
        self.run_attempt(state, "correction", "attempt-2")
        self.assertEqual(state["current_work"]["candidate"]["attempt_id"], "attempt-2")
        self.assertEqual(state["current_work"]["reservations"], {"initial": 1, "correction": 1})
        # Evidence recorded for the first candidate cannot be replayed for
        # its correction: the handoff binds the candidate diff digest.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded",
                      {"handoff_id": "handoff-replay", "runner": "vps-fixture",
                       "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                       "preflight_passed": True,
                       "commands": [{"command": name, "exit_code": 0,
                                     "output_digest": digest(name)}
                                    for name in ("focused-check", "authoritative-check")],
                       "failure_classification": "none",
                       "attestation_digest": digest("attestation")}, "handoff-replay")

    def test_repair_accepts_necessity2_policy_only_for_parent_direct_state(self):
        self.write_policy(self.policy_v2())
        self.commit_all("policy v2")
        raw_bytes = self.policy_file.read_bytes()
        spec = importlib.util.spec_from_file_location(
            "delegated_write_repair_fixture", ROOT / "scripts/project_workflow/pr_review_repair.py")
        repair = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = repair
        spec.loader.exec_module(repair)
        support = repair._support(ROOT / "scripts", tool_root=ROOT,
                                  manifest_path=self.base / "unused-parent-pin.json",
                                  manifest_digest=digest("fixture pin"))

        def state_with(value, schema=8, mode="parent_direct"):
            return {"schema_version": schema, "implementation_mode": mode,
                    "execution_policy": {"path": "docs/agent/delegation-policy.json",
                                         "digest": digest(raw_bytes), "value": value}}

        repair._accept_policy(support, self.repo, state_with(json.loads(raw_bytes)))
        future = self.policy_v2()
        future["policy_version"] = "necessity-3"
        with self.assertRaises(repair.RepairError):
            repair._accept_policy(support, self.repo, state_with(future))
        with self.assertRaises(repair.RepairError):
            repair._accept_policy(support, self.repo,
                                  state_with(json.loads(raw_bytes), schema=9, mode="candidate"))
    def test_trial_fold_partial_and_preflight_handoffs(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        # Validation stopped after the focused command failed: the
        # handoff records only the commands actually run.
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-1", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": True,
                   "commands": [{"command": "focused-check", "exit_code": 1,
                                 "output_digest": digest("focused-check")}],
                   "failure_classification": "content",
                   "attestation_digest": digest("attestation")},
                  "handoff-partial")
        self.assertIsNotNone(state["current_work"]["validation_handoff"])
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "candidate_ready_to_apply",
                      {"diff_digest": digest("diff-attempt-1")}, "ready-after-failure")

    def content_failure_handoff(self, state, handoff_id="handoff-1"):
        return {"handoff_id": handoff_id, "runner": "vps-fixture",
                "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                "preflight_passed": True,
                "commands": [{"command": "focused-check", "exit_code": 0,
                              "output_digest": digest("focused-check")},
                             {"command": "authoritative-check", "exit_code": 1,
                              "output_digest": digest("authoritative-check")}],
                "failure_classification": "content",
                "attestation_digest": digest("attestation")}

    def passing_handoff(self, handoff_id="handoff-2"):
        return {"handoff_id": handoff_id, "runner": "vps-fixture",
                "diff_digest": digest("diff-attempt-1"), "base_head": None,
                "preflight_passed": True,
                "commands": [{"command": name, "exit_code": 0, "output_digest": digest(name)}
                             for name in ("focused-check", "authoritative-check")],
                "failure_classification": "none",
                "attestation_digest": digest("attestation")}

    def test_trial_fold_content_failure_diagnosis_latch(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        self.fold(state, "parent_review",
                  {"receipt_digest": digest("receipt"), "manifest_digest": digest("manifest"),
                   "finding_severities": []}, "review")
        failing = self.fold(state, "validation_handoff_recorded",
                            self.content_failure_handoff(state), "handoff-content-failure")
        self.assertTrue(state["current_work"]["diagnosis_hold"])
        passing = self.passing_handoff()
        passing["base_head"] = state["source_head"]
        # A later passing handoff for the unchanged candidate cannot
        # replace the failure, and no ready decision, correction
        # request or application follows while the hold is latched.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded", passing, "handoff-replacement")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "candidate_ready_to_apply",
                      {"diff_digest": digest("diff-attempt-1")}, "ready-under-hold")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_closed",
                      {"outcome": "correction_requested"}, "correction-under-hold")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_closed",
                      {"outcome": "applied"}, "applied-under-hold")
        # A diagnosis that does not bind the failing handoff is
        # refused, and an unconfirmed diagnosis keeps the hold latched.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "failure_diagnosis",
                      {"handoff_digest": digest("other-handoff"),
                       "receipt_digest": digest("diagnosis-receipt"),
                       "reproduction_digest": digest("reproduction"),
                       "diagnosis_result": "confirmed",
                       "classification": "repair_required",
                       "invariant_affected": True}, "diagnosis-wrong-handoff")
        # The pre-failure parent review's own receipt is not a fresh
        # independent diagnosis either.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "failure_diagnosis",
                      {"handoff_digest": failing["event_digest"],
                       "receipt_digest": digest("receipt"),
                       "reproduction_digest": digest("reproduction"),
                       "diagnosis_result": "confirmed",
                       "classification": "repair_required",
                       "invariant_affected": True}, "diagnosis-parent-receipt")
        self.fold(state, "failure_diagnosis",
                  {"handoff_digest": failing["event_digest"],
                   "receipt_digest": digest("diagnosis-receipt"),
                   "reproduction_digest": digest("reproduction"),
                   "diagnosis_result": "inconclusive", "classification": "none",
                   "invariant_affected": False}, "diagnosis-inconclusive")
        self.assertTrue(state["current_work"]["diagnosis_hold"])
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded", passing, "handoff-still-held")
        # A confirmed diagnosis classifying the failure as repairable
        # releases the hold into the correction path. The failed
        # candidate itself still cannot be revalidated: the correction
        # request and reservation follow, and the new candidate clears
        # the diagnosis state.
        # A later diagnosis must be a fresh review too: reusing the
        # earlier diagnosis's receipt releases nothing.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "failure_diagnosis",
                      {"handoff_digest": failing["event_digest"],
                       "receipt_digest": digest("diagnosis-receipt"),
                       "reproduction_digest": digest("reproduction-2"),
                       "diagnosis_result": "confirmed",
                       "classification": "repair_required",
                       "invariant_affected": True}, "diagnosis-reused-receipt")
        self.fold(state, "failure_diagnosis",
                  {"handoff_digest": failing["event_digest"],
                   "receipt_digest": digest("diagnosis-receipt-2"),
                   "reproduction_digest": digest("reproduction-2"),
                   "diagnosis_result": "confirmed",
                   "classification": "repair_required",
                   "invariant_affected": True}, "diagnosis-confirmed")
        self.assertFalse(state["current_work"]["diagnosis_hold"])
        self.assertEqual(state["current_work"]["diagnosis_outcome"], "repair_required")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded", passing, "handoff-after-diagnosis")
        closed = self.fold(state, "delegated_attempt_closed",
                           {"outcome": "correction_requested"}, "close-correction")
        self.basis = closed["event_digest"]
        self.run_attempt(state, "correction", "attempt-2")
        self.assertIsNone(state["current_work"]["diagnosis_outcome"])
        self.assertFalse(state["current_work"]["diagnosis_hold"])

    def test_trial_fold_diagnosis_receipt_reuse_across_two_diagnoses(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        self.fold(state, "parent_review",
                  {"receipt_digest": digest("receipt"), "manifest_digest": digest("manifest"),
                   "finding_severities": []}, "review")
        failing = self.fold(state, "validation_handoff_recorded",
                            self.content_failure_handoff(state), "handoff-content-failure")

        def diagnosis(receipt, result="inconclusive", classification="none",
                      invariant=False):
            return {"handoff_digest": failing["event_digest"],
                    "receipt_digest": digest(receipt),
                    "reproduction_digest": digest("reproduction-" + receipt),
                    "diagnosis_result": result, "classification": classification,
                    "invariant_affected": invariant}

        # Two diagnoses that do not settle the failure are recorded.
        # The first diagnosis's reference carries no accumulated
        # list, so a history with one diagnosis keeps the exact
        # folded shape it had before the accumulation existed.
        self.fold(state, "failure_diagnosis", diagnosis("diagnosis-receipt-1"),
                  "diagnosis-first")
        self.assertNotIn("prior_receipt_digests", state["current_work"]["diagnosis"])
        self.fold(state, "failure_diagnosis", diagnosis("diagnosis-receipt-2"),
                  "diagnosis-second")
        self.assertEqual([digest("diagnosis-receipt-1")],
                         state["current_work"]["diagnosis"]["prior_receipt_digests"])
        # The first diagnosis's receipt stays consumed: reusing it
        # for a third diagnosis is refused even though it differs
        # from the latest diagnosis's receipt, so an old receipt
        # cannot settle the failure without a fresh review. The
        # latest diagnosis's receipt is consumed as well.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "failure_diagnosis",
                      diagnosis("diagnosis-receipt-1", "confirmed",
                                "repair_required", True),
                      "diagnosis-reused-first-receipt")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "failure_diagnosis",
                      diagnosis("diagnosis-receipt-2", "confirmed",
                                "repair_required", True),
                      "diagnosis-reused-second-receipt")
        # A fresh receipt still records its diagnosis.
        self.fold(state, "failure_diagnosis",
                  diagnosis("diagnosis-receipt-3", "confirmed",
                            "repair_required", True),
                  "diagnosis-fresh-third")
        self.assertEqual(state["current_work"]["diagnosis_outcome"], "repair_required")
        self.assertFalse(state["current_work"]["diagnosis_hold"])

    def test_trial_fold_diagnosis_basis_binding(self):
        # A diagnosis recorded before the basis binding existed
        # carries no basis field and folds exactly as it did when it
        # was recorded: the retained history replays unchanged.
        legacy = self.make_trial_state()
        self.basis = ""
        self.run_attempt(legacy, "initial", "attempt-1")
        legacy_failing = self.fold(
            legacy, "validation_handoff_recorded",
            self.content_failure_handoff(legacy), "legacy-handoff-content-failure")
        self.fold(legacy, "failure_diagnosis",
                  {"handoff_digest": legacy_failing["event_digest"],
                   "receipt_digest": digest("legacy-diagnosis-receipt"),
                   "reproduction_digest": digest("reproduction"),
                   "diagnosis_result": "confirmed",
                   "classification": "repair_required",
                   "invariant_affected": True}, "legacy-diagnosis-confirmed")
        self.assertFalse(legacy["current_work"]["diagnosis_hold"])
        # A diagnosis whose evidence carries a basis digest verifies
        # it against the basis the folded work records: the recorded
        # parent review's receipt for the first diagnosis, and the
        # recorded diagnosis's receipt for the next one.
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        self.fold(state, "parent_review",
                  {"receipt_digest": digest("receipt"), "manifest_digest": digest("manifest"),
                   "finding_severities": []}, "review")
        failing = self.fold(state, "validation_handoff_recorded",
                            self.content_failure_handoff(state), "handoff-content-failure")

        def diagnosis(receipt, basis, result="inconclusive",
                      classification="none", invariant=False):
            return {"handoff_digest": failing["event_digest"],
                    "receipt_digest": digest(receipt),
                    "basis_receipt_digest": basis,
                    "reproduction_digest": digest("reproduction-" + receipt),
                    "diagnosis_result": result, "classification": classification,
                    "invariant_affected": invariant}

        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "failure_diagnosis",
                      diagnosis("diagnosis-receipt-1", digest("other-receipt")),
                      "diagnosis-wrong-basis")
        self.fold(state, "failure_diagnosis",
                  diagnosis("diagnosis-receipt-1", digest("receipt")),
                  "diagnosis-first")
        self.assertTrue(state["current_work"]["diagnosis_hold"])
        # The basis has moved to the first diagnosis's receipt: the
        # parent review's receipt no longer binds a diagnosis.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "failure_diagnosis",
                      diagnosis("diagnosis-receipt-2", digest("receipt")),
                      "diagnosis-stale-basis")
        self.fold(state, "failure_diagnosis",
                  diagnosis("diagnosis-receipt-2", digest("diagnosis-receipt-1"),
                            "confirmed", "repair_required", True),
                  "diagnosis-second")
        self.assertFalse(state["current_work"]["diagnosis_hold"])
        self.assertEqual(state["current_work"]["diagnosis_outcome"], "repair_required")

    def test_trial_fold_content_failure_replan_classification_stops_trial(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        failing = self.fold(state, "validation_handoff_recorded",
                            self.content_failure_handoff(state), "handoff-content-failure")
        self.fold(state, "failure_diagnosis",
                  {"handoff_digest": failing["event_digest"],
                   "receipt_digest": digest("diagnosis-receipt"),
                   "reproduction_digest": digest("reproduction"),
                   "diagnosis_result": "confirmed",
                   "classification": "replan_required",
                   "invariant_affected": True}, "diagnosis-replan")
        self.assertEqual(state["current_work"]["diagnosis_outcome"], "replan_required")
        # Nothing continues the trial after a replan classification:
        # no correction request, no new handoff; only the rejected
        # closure remains.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_closed",
                      {"outcome": "correction_requested"}, "correction-after-replan")
        passing = self.passing_handoff()
        passing["base_head"] = state["source_head"]
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded", passing, "handoff-after-replan")
        self.fold(state, "delegated_attempt_closed", {"outcome": "rejected"}, "close-rejected")
        self.assertIsNotNone(state["current_work"]["closed"])

    def test_trial_fold_preflight_failure_handoff(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        # Preflight failed before any command ran: the handoff records
        # an empty command list and an environment classification.
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-1", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": False, "commands": [],
                   "failure_classification": "environment",
                   "attestation_digest": digest("attestation")},
                  "handoff-preflight")
        self.assertIsNotNone(state["current_work"]["validation_handoff"])

    def test_trial_fold_environment_retry_allowance(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        # The first environment failure is recorded against the
        # candidate's single retry allowance.
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-1", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": False, "commands": [],
                   "failure_classification": "environment",
                   "attestation_digest": digest("attestation")},
                  "handoff-env-1")
        self.assertEqual(state["current_work"]["environment_retries"], 1)
        # The one permitted retry from the preflight may pass and
        # support the ready decision.
        self.fold(state, "parent_review",
                  {"receipt_digest": digest("receipt"), "manifest_digest": digest("manifest"),
                   "finding_severities": []}, "review")
        commands = [{"command": name, "exit_code": 0, "output_digest": digest(name)}
                    for name in ("focused-check", "authoritative-check")]
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-2", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": True, "commands": commands,
                   "failure_classification": "none",
                   "attestation_digest": digest("attestation")},
                  "handoff-retry-pass")
        self.fold(state, "candidate_ready_to_apply",
                  {"diff_digest": digest("diff-attempt-1")}, "ready")
        self.assertTrue(state["current_work"]["ready_to_apply"])

    def test_trial_fold_environment_retry_allowance_exhausted(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")

        def env_failure(handoff_id):
            return {"handoff_id": handoff_id, "runner": "vps-fixture",
                    "diff_digest": digest("diff-attempt-1"),
                    "base_head": state["source_head"], "preflight_passed": False,
                    "commands": [], "failure_classification": "environment",
                    "attestation_digest": digest("attestation")}

        self.fold(state, "validation_handoff_recorded", env_failure("handoff-1"), "env-1")
        self.fold(state, "validation_handoff_recorded", env_failure("handoff-2"), "env-2")
        self.assertEqual(state["current_work"]["environment_retries"], 2)
        # Once the first failure and its single retry are both spent,
        # no further handoff is recorded for this candidate: neither
        # another environment failure nor a passing rerun may replace
        # the latest handoff and continue validation past the
        # allowance.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded", env_failure("handoff-3"), "env-3")
        commands = [{"command": name, "exit_code": 0, "output_digest": digest(name)}
                    for name in ("focused-check", "authoritative-check")]
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded",
                      {"handoff_id": "handoff-4", "runner": "vps-fixture",
                       "diff_digest": digest("diff-attempt-1"),
                       "base_head": state["source_head"], "preflight_passed": True,
                       "commands": commands, "failure_classification": "none",
                       "attestation_digest": digest("attestation")},
                      "handoff-after-allowance")

    def test_trial_fold_environment_retry_consumed_by_passing_retry(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-1", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": False, "commands": [],
                   "failure_classification": "environment",
                   "attestation_digest": digest("attestation")},
                  "handoff-env-1")
        self.assertEqual(state["current_work"]["environment_retries"], 1)
        # The single permitted retry passes. Its outcome does not
        # refund the allowance: the retry itself is the second and
        # final handoff this candidate may record.
        commands = [{"command": name, "exit_code": 0, "output_digest": digest(name)}
                    for name in ("focused-check", "authoritative-check")]
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-2", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": True, "commands": commands,
                   "failure_classification": "none",
                   "attestation_digest": digest("attestation")},
                  "handoff-retry-pass")
        self.assertEqual(state["current_work"]["environment_retries"], 2)
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded",
                      {"handoff_id": "handoff-3", "runner": "vps-fixture",
                       "diff_digest": digest("diff-attempt-1"),
                       "base_head": state["source_head"], "preflight_passed": True,
                       "commands": commands, "failure_classification": "none",
                       "attestation_digest": digest("attestation")},
                      "handoff-after-passing-retry")
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded",
                      {"handoff_id": "handoff-4", "runner": "vps-fixture",
                       "diff_digest": digest("diff-attempt-1"),
                       "base_head": state["source_head"], "preflight_passed": False,
                       "commands": [], "failure_classification": "environment",
                       "attestation_digest": digest("attestation")},
                      "handoff-env-after-passing-retry")

    def test_trial_fold_new_handoff_supersedes_ready_decision(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        self.fold(state, "parent_review",
                  {"receipt_digest": digest("receipt"), "manifest_digest": digest("manifest"),
                   "finding_severities": []}, "review")
        commands = [{"command": name, "exit_code": 0, "output_digest": digest(name)}
                    for name in ("focused-check", "authoritative-check")]
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-1", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": True, "commands": commands,
                   "failure_classification": "none", "attestation_digest": digest("attestation")},
                  "handoff")
        self.fold(state, "candidate_ready_to_apply", {"diff_digest": digest("diff-attempt-1")},
                  "ready")
        self.assertTrue(state["current_work"]["ready_to_apply"])
        # A later handoff recording a validation failure supersedes
        # the passing one: the ready decision no longer stands and
        # the candidate cannot be applied or accepted.
        failed = [{"command": "focused-check", "exit_code": 1,
                   "output_digest": digest("focused-check")}]
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-2", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": True, "commands": failed,
                   "failure_classification": "content",
                   "attestation_digest": digest("attestation")},
                  "handoff-failed")
        self.assertFalse(state["current_work"]["ready_to_apply"])
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_closed", {"outcome": "applied"}, "apply-after-failure")

    def test_trial_fold_handoff_after_applied_closure_and_acceptance_recheck(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        self.fold(state, "parent_review",
                  {"receipt_digest": digest("receipt"), "manifest_digest": digest("manifest"),
                   "finding_severities": []}, "review")
        commands = [{"command": name, "exit_code": 0, "output_digest": digest(name)}
                    for name in ("focused-check", "authoritative-check")]
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-1", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": True, "commands": commands,
                   "failure_classification": "none", "attestation_digest": digest("attestation")},
                  "handoff")
        self.fold(state, "candidate_ready_to_apply", {"diff_digest": digest("diff-attempt-1")},
                  "ready")
        self.fold(state, "delegated_attempt_closed", {"outcome": "applied"}, "closed")
        # Once the applied closure is recorded, no further handoff is
        # recorded for the candidate: a content failure arriving after
        # application cannot latch the diagnosis hold behind the
        # closure's back, and a passing one cannot replace the handoff
        # the application was based on either.
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded",
                      self.content_failure_handoff(state, "handoff-2"),
                      "handoff-after-applied")
        passing = self.passing_handoff("handoff-3")
        passing["base_head"] = state["source_head"]
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "validation_handoff_recorded", passing, "passing-after-applied")
        self.assertFalse(state["current_work"]["diagnosis_hold"])
        self.assertTrue(state["current_work"]["ready_to_apply"])
        # Acceptance rechecks the current gates instead of trusting
        # the earlier closure alone: a state whose diagnosis hold is
        # latched, or whose ready decision no longer stands, is not
        # accepted even with the applied closure recorded.
        state["current_work"]["diagnosis_hold"] = True
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "implementation_accepted", {"commit": "e" * 40},
                      "accepted-under-hold")
        state["current_work"]["diagnosis_hold"] = False
        state["current_work"]["ready_to_apply"] = False
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "implementation_accepted", {"commit": "e" * 40},
                      "accepted-without-ready")
        state["current_work"]["ready_to_apply"] = True
        self.fold(state, "implementation_accepted", {"commit": "e" * 40}, "accepted")
        self.assertEqual(state["state"], "accepted")

    def test_trial_fold_correction_supersedes_ready_candidate(self):
        state = self.make_trial_state()
        self.basis = ""
        self.run_attempt(state, "initial", "attempt-1")
        self.fold(state, "parent_review",
                  {"receipt_digest": digest("receipt"), "manifest_digest": digest("manifest"),
                   "finding_severities": []}, "review")
        commands = [{"command": name, "exit_code": 0, "output_digest": digest(name)}
                    for name in ("focused-check", "authoritative-check")]
        self.fold(state, "validation_handoff_recorded",
                  {"handoff_id": "handoff-1", "runner": "vps-fixture",
                   "diff_digest": digest("diff-attempt-1"), "base_head": state["source_head"],
                   "preflight_passed": True, "commands": commands,
                   "failure_classification": "none", "attestation_digest": digest("attestation")},
                  "handoff")
        self.fold(state, "candidate_ready_to_apply", {"diff_digest": digest("diff-attempt-1")},
                  "ready")
        closed = self.fold(state, "delegated_attempt_closed", {"outcome": "correction_requested"},
                           "close-correction")
        self.basis = closed["event_digest"]
        self.fold(state, "delegated_attempt_reserved",
                  {"attempt_id": "attempt-2", "kind": "correction",
                   "basis_digest": self.basis}, "correction-reserve")
        # Reserving the correction clears the previous candidate's
        # readiness, and the previous candidate cannot be applied
        # while the correction attempt is live.
        self.assertFalse(state["current_work"]["ready_to_apply"])
        self.assertIsNone(state["current_work"]["review"])
        self.assertIsNone(state["current_work"]["validation_handoff"])
        with self.assertRaises(STATE_MODULE.StateError):
            self.fold(state, "delegated_attempt_closed", {"outcome": "applied"},
                      "apply-during-correction")

    def test_trial_registry_path_is_scoped_to_the_repository(self):
        # The execution control record is per repository: two
        # repositories share the control directory, but each resolves
        # to its own record's lock stem, or one project's active trial
        # would gate an unrelated project's publication. An
        # unregistered repository stops instead of inventing a record.
        other = self.base / "other-repo"
        other.mkdir()
        for repo in (self.repo, other):
            for arguments in (["init", "-q"], ["config", "user.email", "trial@example.invalid"],
                              ["config", "user.name", "Trial Fixture"],
                              ["config", "commit.gpgsign", "false"]):
                subprocess.run(["git", *arguments], cwd=repo, check=True)
            subprocess.run(["git", "config", "remote.origin.url",
                            "https://example.invalid/fixture/" + repo.name + ".git"],
                           cwd=repo, check=True)
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.trial_registry_path(self.repo)
        self.register_control(full_name="fixture/repo")
        self.register_control(repo=other, repository_id=self.repository_id + 1,
                              full_name="fixture/other-repo")
        own = STATE_MODULE.trial_registry_path(self.repo)
        foreign = STATE_MODULE.trial_registry_path(other)
        self.assertNotEqual(own, foreign)
        self.assertEqual(own.parent, foreign.parent)
        self.assertEqual(own.parent, STATE_MODULE.control_directory())
        self.assertEqual(own, STATE_MODULE.control_record_stem(
            f"example.invalid/{self.repository_id}"))
        self.assertEqual(foreign, STATE_MODULE.control_record_stem(
            f"example.invalid/{self.repository_id + 1}"))

    def register_control(self, repo=None, repository_id=None,
                         full_name="fixture/trial-repo"):
        """Run the dedicated control-record registration for a fixture
        repository, as the operator would before any trial starts."""
        repo = self.repo if repo is None else repo
        result = subprocess.run(
            [sys.executable, str(STATE_SCRIPT), "execution-control-init",
             "--repository-id", str(self.repository_id if repository_id is None
                                    else repository_id),
             "--repository-full-name", full_name,
             "--repository-host", "example.invalid",
             "--basis", "validation fixture registration"],
            cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            raise AssertionError(f"control registration failed: {result.stderr}")
        return result

    def install_control(self):
        for relative, physical in STATE_MODULE.necessity_control_paths(self.repo):
            destination = self.repo / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative if relative.endswith("spec-index.yaml") else physical,
                         destination)

    def cli(self, *arguments, check=True):
        result = subprocess.run([sys.executable, str(STATE_SCRIPT), *arguments], cwd=self.repo,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if check and result.returncode != 0:
            raise AssertionError(f"trial CLI failed: {arguments}: {result.stderr}")
        return result

    def evidence_file(self, label, value):
        path = self.base / (label + ".json")
        path.write_text(json.dumps(value))
        path.chmod(0o600)
        return str(path)

    def trial_review_artifacts(self, run_id, approval_id, attempt_id, candidate_digest,
                               findings=None, session="trial-review-session", label=None,
                               diagnosis=None):
        """Build the actual review receipt and resource manifest a
        trial parent review is recorded from, mirroring the schema 8
        review fixtures: the manifest binds the reviewer session, the
        packet start and the transcript carrying the verdict. With
        diagnosis=(failed_handoff_digest, basis_receipt_digest), the
        packet instead carries the diagnosis binding a diagnosis
        review's packet carries, as preparation builds it."""
        helper = PlanExecutionStateTest()
        helper.repo = self.repo
        packet = {"run_id": run_id, "approval_id": approval_id, "attempt_id": attempt_id,
                  "candidate_diff_digest": candidate_digest,
                  "reviewer_session_digest": digest(session)}
        if diagnosis is not None:
            packet.update({"purpose": "diagnosis",
                           "failed_handoff_digest": diagnosis[0],
                           "basis_receipt_digest": diagnosis[1]})
        packet_digest = canonical_digest(packet)
        manifest = helper.resource_manifest(
            label or run_id, session=session, review_packet_digest=packet_digest,
            final_message=verdict_message(findings))
        resources = json.loads(manifest.read_text())["resource_observations"]
        receipt = {"schema_version": 1, **packet, "packet_digest": packet_digest,
                   "inheritance_evidence_digest": resources["evidence_digests"]["codex_hooks"],
                   "inherited_turns": 0}
        evidence = {"receipt_digest": canonical_digest(receipt),
                    "manifest_digest": STATE_MODULE.review_route_manifest_digest(manifest),
                    "finding_severities": list(findings or [])}
        return self.evidence_file("trial-review-receipt", receipt), str(manifest), evidence

    def trial_handoff_attestation(self, run_id, approval_id, evidence):
        """Build the actual approved-route attestation a trial
        validation handoff is recorded from: the document binds the
        trial and the candidate and carries the reported runner and
        command results; the event evidence records its canonical
        digest. Mutates the evidence's attestation digest to match."""
        attestation = {"schema_version": 1, "run_id": run_id, "approval_id": approval_id,
                       "handoff_id": evidence["handoff_id"], "runner": evidence["runner"],
                       "candidate_diff_digest": evidence["diff_digest"],
                       "base_head": evidence["base_head"],
                       "preflight_passed": evidence["preflight_passed"],
                       "commands": evidence["commands"],
                       "failure_classification": evidence["failure_classification"]}
        evidence["attestation_digest"] = canonical_digest(attestation)
        return self.evidence_file(
            f"trial-handoff-attestation-{evidence['handoff_id']}", attestation)

    def test_trial_init_and_record_through_cli(self):
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        policy_commit = self.commit_all("policy v2")
        record = self.trial_record(source_head=policy_commit)
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        self.register_control()
        # The second acceptance record is committed before the first
        # trial starts, so it cannot enter the first trial's history
        # between its source head and its accepted commit; otherwise
        # the accepted commit's changed paths would include
        # 1000-fixture.json and differ from the candidate paths.
        second = self.trial_record(source_head=head)
        second["trial_approval_id"] = "trial-approval-2"
        second["work_reference"] = {"type": "issue_trial", "issue_number": 1000,
                                    "issue_url": "https://example.invalid/issues/1000"}
        second_path = self.repo / "docs/agent/delegated-write-trials/1000-fixture.json"
        second_path.write_text(json.dumps(second, indent=2, sort_keys=True) + "\n")
        second_head = self.commit_all("second acceptance record")
        state_path = str(self.base / "trial.state")
        self.cli("trial-init", state_path, "--run-id", "trial-run-1",
                 "--execution-policy", "docs/agent/delegation-policy.json",
                 "--execution-policy-commit", second_head,
                 "--acceptance-record", "docs/agent/delegated-write-trials/999-fixture.json",
                 "--acceptance-publication-commit", second_head, "--source-head", second_head)
        duplicate = self.cli("trial-init", str(self.base / "trial-again.state"),
                             "--run-id", "trial-run-2",
                             "--execution-policy", "docs/agent/delegation-policy.json",
                             "--execution-policy-commit", second_head,
                             "--acceptance-record",
                             "docs/agent/delegated-write-trials/999-fixture.json",
                             "--acceptance-publication-commit", second_head, "--source-head", second_head,
                             check=False)
        self.assertNotEqual(duplicate.returncode, 0)
        # A different approval identity is refused as well while the first
        # trial is unclosed: simultaneously running executions stay at one
        # across both execution forms.
        refused = self.cli("trial-init", str(self.base / "trial-second.state"),
                           "--run-id", "trial-run-3",
                           "--execution-policy", "docs/agent/delegation-policy.json",
                           "--execution-policy-commit", second_head,
                           "--acceptance-record",
                           "docs/agent/delegated-write-trials/1000-fixture.json",
                           "--acceptance-publication-commit", second_head,
                           "--source-head", second_head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        serial = 0

        def record_event(kind, evidence, *extra):
            nonlocal serial
            serial += 1
            return self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                            "--event-id", f"event-{serial}", "--event-type", kind,
                            "--evidence-file", self.evidence_file(f"evidence-{serial}", evidence),
                            *extra)

        record_event("delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""})
        record_event("delegated_attempt_started", {"attempt_id": "attempt-1"})
        record_event("delegated_worker_finished",
                     {"attempt_id": "attempt-1", "completion_digest": digest("completion")})
        # The accepted commit is a real commit on top of the source
        # HEAD and the candidate digest is the real diff digest, so
        # the parent's independent acceptance check can verify it.
        product_file = self.repo / "product/example.py"
        product_file.parent.mkdir(parents=True)
        product_file.write_text("VALUE = 2\n")
        accepted_commit = self.commit_all("candidate change")
        candidate_diff = subprocess.run(
            ["git", "diff", "--binary", "--full-index", second_head, accepted_commit,
             "--", "product/example.py"],
            cwd=self.repo, check=True, capture_output=True).stdout
        candidate_digest = digest(candidate_diff)
        record_event("candidate_received",
                     {"attempt_id": "attempt-1", "paths": ["product/example.py"],
                      "diff_digest": candidate_digest, "result_state_digest": digest("result")})
        outside = self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                           "--event-id", "event-outside", "--event-type", "candidate_received",
                           "--evidence-file", self.evidence_file(
                               "evidence-outside",
                               {"attempt_id": "attempt-1", "paths": ["scripts/escape.py"],
                                "diff_digest": digest("diff-2"),
                                "result_state_digest": digest("result")}),
                           check=False)
        self.assertNotEqual(outside.returncode, 0)
        # Declared digests alone no longer record a review: without the
        # actual receipt and manifest the operation is refused.
        forged = self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                          "--event-id", "event-forged-review", "--event-type", "parent_review",
                          "--evidence-file", self.evidence_file(
                              "evidence-forged-review",
                              {"receipt_digest": digest("receipt"),
                               "manifest_digest": digest("manifest"),
                               "finding_severities": []}),
                          check=False)
        self.assertNotEqual(forged.returncode, 0)
        receipt_path, manifest_path, review_evidence = self.trial_review_artifacts(
            "trial-run-1", "trial-approval-1", "attempt-1", candidate_digest)
        serial += 1
        self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                 "--event-id", f"event-{serial}", "--event-type", "parent_review",
                 "--evidence-file", self.evidence_file(f"evidence-{serial}", review_evidence),
                 "--review-receipt", receipt_path,
                 "--review-resource-manifest", manifest_path)
        handoff_evidence = {"handoff_id": "handoff-1", "runner": "vps-fixture",
                            "diff_digest": candidate_digest, "base_head": second_head,
                            "preflight_passed": True,
                            "commands": [{"command": name, "exit_code": 0,
                                          "output_digest": digest(name)}
                                         for name in ("focused-check", "authoritative-check")],
                            "failure_classification": "none",
                            "attestation_digest": digest("attestation")}
        attestation_path = self.trial_handoff_attestation(
            "trial-run-1", "trial-approval-1", handoff_evidence)
        # Declared evidence alone records no handoff: without the
        # actual attestation the operation is refused, and evidence
        # whose runner is not the attested runner, or whose digest is
        # not the attestation's own digest, is refused as well.
        missing = self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                           "--event-id", "event-handoff-missing",
                           "--event-type", "validation_handoff_recorded",
                           "--evidence-file", self.evidence_file(
                               "evidence-handoff-missing", handoff_evidence),
                           check=False)
        self.assertNotEqual(missing.returncode, 0)
        forged_evidence = dict(handoff_evidence,
                               runner="local-never-used-approved-vps",
                               attestation_digest="0" * 64)
        forged = self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                          "--event-id", "event-handoff-forged",
                          "--event-type", "validation_handoff_recorded",
                          "--evidence-file", self.evidence_file(
                              "evidence-handoff-forged", forged_evidence),
                          "--handoff-attestation", attestation_path,
                          check=False)
        self.assertNotEqual(forged.returncode, 0)
        record_event("validation_handoff_recorded", handoff_evidence,
                     "--handoff-attestation", attestation_path)
        record_event("candidate_ready_to_apply", {"diff_digest": candidate_digest})
        record_event("delegated_attempt_closed", {"outcome": "applied"})
        record_event("implementation_accepted", {"commit": accepted_commit})
        with chdir(self.repo):
            registry = STATE_MODULE.trial_read_registry(self.repo)
        self.assertTrue(registry["reservations"]["trial-approval-1"]["closed"])
        # An interruption between the acceptance append and the
        # reservation closure leaves the accepted state with its
        # reservation still open: every other start is refused, and
        # the recovery operation closes the reservation alone, without
        # appending an event, and is idempotent once closed. Appends
        # now close the reservation in the same commit, so the test
        # rebuilds that legacy on-disk shape explicitly.
        def reopen(record):
            record["reservations"]["trial-approval-1"]["closed"] = False
        self.rewrite_control_record(reopen)
        blocked = self.cli("trial-init", str(self.base / "trial-blocked.state"),
                           "--run-id", "trial-run-blocked",
                           "--execution-policy", "docs/agent/delegation-policy.json",
                           "--execution-policy-commit", second_head,
                           "--acceptance-record",
                           "docs/agent/delegated-write-trials/1000-fixture.json",
                           "--acceptance-publication-commit", second_head,
                           "--source-head", second_head, check=False)
        self.assertNotEqual(blocked.returncode, 0)
        self.cli("trial-close-reservation", state_path, "--run-id", "trial-run-1")
        with chdir(self.repo):
            registry = STATE_MODULE.trial_read_registry(self.repo)
        self.assertTrue(registry["reservations"]["trial-approval-1"]["closed"])
        self.cli("trial-close-reservation", state_path, "--run-id", "trial-run-1")
        # The same state file presented from a different repository is
        # refused before any event is folded or any reservation in
        # that repository is touched.
        foreign = self.base / "foreign"
        foreign.mkdir()
        for arguments in (["init", "-q"], ["config", "user.email", "trial@example.invalid"],
                          ["config", "user.name", "Trial Fixture"],
                          ["config", "commit.gpgsign", "false"]):
            subprocess.run(["git", *arguments], cwd=foreign, check=True)
        foreign_args = SimpleNamespace(
            state=state_path, run_id="trial-run-1", event_id="foreign-1",
            event_type="parent_review",
            evidence_file=self.evidence_file("evidence-foreign", {}),
            target_digest="", elapsed_seconds=0.0)
        with self.assertRaises(STATE_MODULE.StateError) as caught:
            STATE_MODULE.trial_operation(foreign_args, root=foreign)
        self.assertIn("no execution control record", str(caught.exception))

    def remove_control_record(self):
        """Remove the fixture repository's whole control record —
        body, history units, pending payloads and the clone's
        registration pointer — simulating a repository the dedicated
        registration never reached."""
        stem = STATE_MODULE.control_record_stem(
            f"example.invalid/{self.repository_id}")
        stem.with_suffix(".json").unlink(missing_ok=True)
        stem.with_suffix(".lock").unlink(missing_ok=True)
        shutil.rmtree(STATE_MODULE.control_history_directory(stem),
                      ignore_errors=True)
        for payload in STATE_MODULE.control_directory().glob(
                stem.name + ".pending-*"):
            payload.unlink(missing_ok=True)
        STATE_MODULE.control_pointer_path(self.repo).unlink(missing_ok=True)

    def rewrite_control_record(self, mutate):
        """Rebuild the fixture repository's control record from its
        logical contents after applying mutate. The on-disk shape a
        legacy interruption left — a closed reservation still open in
        the body, nothing archived yet — cannot be produced by
        writing a merged record back, because archived history never
        changes, so the fabrication rebuilds the record instead."""
        with chdir(self.repo):
            path, record = STATE_MODULE.control_read_record(self.repo)
            mutate(record)
            history = STATE_MODULE.control_history_directory(
                path.with_suffix(""))
            if history.is_dir():
                shutil.rmtree(history)
            path.unlink()
            record["history"] = {"units": 0, "tip_digest": None}
            record["update_counter"] = 1
            STATE_MODULE.control_write_record(path, record)

    def start_cli_trial(self):
        """A minimal CLI trial: control installed, necessity-2 policy
        adopted, acceptance record committed, control record
        registered, and the trial initialised. Returns the fixture's
        key values."""
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")
        record = self.trial_record(source_head=self.git("rev-parse", "HEAD"))
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        self.register_control()
        state_path = str(self.base / "trial.state")
        self.cli("trial-init", state_path, "--run-id", "trial-run-1",
                 "--execution-policy", "docs/agent/delegation-policy.json",
                 "--execution-policy-commit", head,
                 "--acceptance-record", "docs/agent/delegated-write-trials/999-fixture.json",
                 "--acceptance-publication-commit", head, "--source-head", head)
        return {"state_path": state_path, "head": head, "control": control}

    def record_cli_event(self, state_path, kind, evidence, event_id, check=True):
        return self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                        "--event-id", event_id, "--event-type", kind,
                        "--evidence-file", self.evidence_file(event_id, evidence),
                        check=check)

    def read_control_entry(self):
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        return record["executions"]["trial-run-1"]

    def test_trial_init_refuses_adopted_necessity3_policy(self):
        # Stage 4: once the standing form is adopted, the trial entry
        # is closed for new starts. trial-init requires the adopted
        # necessity-2 policy exactly, so presenting the adopted
        # necessity-3 policy is refused before any state file is
        # created and before anything is reserved.
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v3(control))
        policy_commit = self.commit_all("policy v3")
        record = self.trial_record(source_head=policy_commit)
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        self.register_control()
        refused = self.cli("trial-init", str(self.base / "trial-v3.state"),
                           "--run-id", "trial-run-v3",
                           "--execution-policy", "docs/agent/delegation-policy.json",
                           "--execution-policy-commit", head,
                           "--acceptance-record",
                           "docs/agent/delegated-write-trials/999-fixture.json",
                           "--acceptance-publication-commit", head,
                           "--source-head", head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("requires the adopted necessity-2 policy", refused.stderr)
        self.assertFalse((self.base / "trial-v3.state").exists())
        with chdir(self.repo):
            _record_path, control_record = STATE_MODULE.control_read_record(self.repo)
        self.assertNotIn("trial-run-v3", control_record["executions"])
        self.assertNotIn("trial-approval-1", control_record["reservations"])

    def test_trial_operations_stop_without_control_registration(self):
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")
        record = self.trial_record(source_head=self.git("rev-parse", "HEAD"))
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        refused = self.cli("trial-init", str(self.base / "trial.state"),
                           "--run-id", "trial-run-1",
                           "--execution-policy", "docs/agent/delegation-policy.json",
                           "--execution-policy-commit", head,
                           "--acceptance-record",
                           "docs/agent/delegated-write-trials/999-fixture.json",
                           "--acceptance-publication-commit", head,
                           "--source-head", head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("no execution control record", refused.stderr)
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_read_registry(self.repo)

    def test_control_registration_is_shared_across_clones(self):
        # One record per repository, mapped from every clone: an
        # approval reserved through one clone is consumed for all of
        # them, and a second clone sees the first clone's active trial.
        for repo in (self.repo,):
            subprocess.run(["git", "config", "remote.origin.url",
                            "https://example.invalid/fixture/trial-repo.git"],
                           cwd=repo, check=True)
        clone = self.base / "clone2"
        subprocess.run(["git", "clone", "-q", str(self.repo), str(clone)], check=True)
        subprocess.run(["git", "config", "remote.origin.url",
                        "https://example.invalid/fixture/trial-repo.git"],
                       cwd=clone, check=True)
        self.register_control()
        self.register_control(repo=clone)
        with chdir(self.repo):
            STATE_MODULE.trial_reserve_approval(
                self.repo, "trial-approval-x", run_id="trial-run-x",
                state_path=str(self.base / "x.state"),
                genesis_digest=digest("genesis"))
        with chdir(clone):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_require_no_active_reservation(root=clone)
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_reserve_approval(
                    clone, "trial-approval-x", run_id="trial-run-y",
                    state_path=str(self.base / "y.state"),
                    genesis_digest=digest("genesis-y"))
            registry = STATE_MODULE.trial_read_registry(clone)
        self.assertIn("trial-approval-x", registry["reservations"])

    def two_registered_clones(self):
        """The fixture repository and a second clone of it, both
        mapped into the fixture's one execution control record."""
        subprocess.run(["git", "config", "remote.origin.url",
                        "https://example.invalid/fixture/trial-repo.git"],
                       cwd=self.repo, check=True)
        clone = self.base / "clone2"
        subprocess.run(["git", "clone", "-q", str(self.repo), str(clone)], check=True)
        subprocess.run(["git", "config", "remote.origin.url",
                        "https://example.invalid/fixture/trial-repo.git"],
                       cwd=clone, check=True)
        self.register_control()
        self.register_control(repo=clone)
        return clone

    def fabricate_schema8_execution(self, clone, state_path, *, state_value="active"):
        """Install a schema 8 current execution in another clone by
        writing its journal, state and current-execution pointer with
        the module's own builders, in the shape a real admission
        leaves behind: a genesis-only journal whose header and whose
        published state are the same projection."""
        state = STATE_MODULE.initial_state(
            run_id="schema8-fixture", plan_path="docs/plan/active/001-test.md",
            plan_digest=digest("plan"), source_head="a" * 40,
            invariant_digest=digest("invariant"),
            lifecycle_path=self.base / "clone2-schema8-lifecycle.json",
            implementation_mode="parent_direct")
        state.update({
            "schema_version": STATE_MODULE.NECESSITY_SCHEMA_VERSION,
            "execution_policy": {
                "path": "docs/agent/delegation-policy.json", "commit": "b" * 40,
                "digest": digest("policy"), "value": {},
                "repository_digest": STATE_MODULE.necessity_common_identity(clone)},
            "reviewer_registry": {
                "registry_id": digest("registry"), "path_digest": digest("registry-path"),
                "event_count": 0, "event_chain_digest": digest("registry-chain")},
            "reviewer_registry_path": str(self.base / "reviewer-registry.json"),
            "prior_execution": None,
            "current_work": STATE_MODULE.necessity_initial_work()})
        state["state"] = state_value
        journal = state_path.with_name(state_path.name + ".events.jsonl")
        state["journal"] = {"path": str(journal), "path_digest": digest(str(journal)),
                            "store_id": digest("store"), "device": 0, "inode": 0,
                            "event_count": 0}
        state["genesis_digest"] = STATE_MODULE.canonical_digest(
            {k: state[k] for k in STATE_MODULE.NECESSITY_IDENTITY_KEYS}
            | {"store_id": state["journal"]["store_id"]})
        state["event_chain_digest"] = state["genesis_digest"]
        STATE_MODULE.necessity_projection(state)
        journal.parent.mkdir(parents=True, exist_ok=True)
        records = journal.with_name(journal.name + ".records")
        records.mkdir(mode=0o700)
        descriptor = os.open(journal, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                             | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
        try:
            metadata = os.fstat(descriptor)
            state["journal"].update({"device": metadata.st_dev, "inode": metadata.st_ino})
            raw = STATE_MODULE.necessity_bytes(
                {"record_type": "prospective_execution_journal", "genesis": state})
            with os.fdopen(descriptor, "wb", closefd=False) as handle:
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(descriptor)
        STATE_MODULE.atomic_write_private_bytes(
            state_path, STATE_MODULE.necessity_bytes(state), create_new=True)
        index = STATE_MODULE.necessity_index(clone)
        self.addCleanup(index.unlink, missing_ok=True)
        self.addCleanup(Path(str(index) + ".lock").unlink, missing_ok=True)
        index.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        STATE_MODULE.atomic_write_private_bytes(index, STATE_MODULE.necessity_bytes({
            "schema_version": 1,
            "repository_digest": STATE_MODULE.necessity_common_identity(clone),
            "state_path": str(state_path), "genesis_digest": state["genesis_digest"]}),
            create_new=True)
        return state

    def remove_fabricated_schema8_execution(self, clone, state_path):
        index = STATE_MODULE.necessity_index(clone)
        index.unlink(missing_ok=True)
        journal = state_path.with_name(state_path.name + ".events.jsonl")
        shutil.rmtree(journal.with_name(journal.name + ".records"), ignore_errors=True)
        journal.unlink(missing_ok=True)
        state_path.unlink(missing_ok=True)

    def prepare_trial_admission(self):
        """The start_cli_trial setup without the trial itself:
        control installed, necessity-2 policy adopted and the
        acceptance record committed. Returns the head."""
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")
        record = self.trial_record(source_head=self.git("rev-parse", "HEAD"))
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        return self.commit_all("acceptance record")

    def run_trial_init(self, head, check=True):
        return self.cli("trial-init", str(self.base / "trial.state"),
                        "--run-id", "trial-run-1",
                        "--execution-policy", "docs/agent/delegation-policy.json",
                        "--execution-policy-commit", head,
                        "--acceptance-record",
                        "docs/agent/delegated-write-trials/999-fixture.json",
                        "--acceptance-publication-commit", head,
                        "--source-head", head, check=check)

    def test_trial_init_refuses_schema8_execution_active_in_another_clone(self):
        # The current-execution index is per clone, so a schema 8
        # execution admitted in another clone — sequentially, long
        # before the trial start — was invisible to trial admission,
        # and both forms ended up active in one repository. Trial
        # admission now judges every registered clone's index: the
        # other clone's unfinished execution refuses the start, and
        # once that execution is accepted the same start proceeds.
        head = self.prepare_trial_admission()
        clone = self.two_registered_clones()
        state_path = self.base / "clone2-schema8.state"
        self.fabricate_schema8_execution(clone, state_path)
        refused = self.run_trial_init(head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("complete the current parent-direct execution", refused.stderr)
        with chdir(self.repo):
            registry = STATE_MODULE.trial_read_registry(self.repo)
        self.assertEqual(registry["reservations"], {})
        self.remove_fabricated_schema8_execution(clone, state_path)
        self.fabricate_schema8_execution(clone, state_path, state_value="accepted")
        self.run_trial_init(head)
        with chdir(self.repo):
            registry = STATE_MODULE.trial_read_registry(self.repo)
        self.assertIn("trial-approval-1", registry["reservations"])

    def test_trial_init_refuses_schema8_execution_in_clone_registered_before_it_gained_an_origin(self):
        # A clone registered without an origin records
        # origin_full_name as None, and re-running registration after
        # it gains the matching origin is a no-op that leaves that
        # None in place. necessity_index resolves from the live
        # origin, so the clone's schema 8 index then lives in the
        # shared state directory, not beside its Git common directory.
        # Trial admission must check both locations: checking only the
        # recorded shape read the live index as absence and admitted
        # the trial over the other clone's active execution.
        head = self.prepare_trial_admission()
        subprocess.run(["git", "config", "remote.origin.url",
                        "https://example.invalid/fixture/trial-repo.git"],
                       cwd=self.repo, check=True)
        self.register_control()
        clone = self.base / "clone2"
        subprocess.run(["git", "clone", "-q", str(self.repo), str(clone)], check=True)
        subprocess.run(["git", "remote", "remove", "origin"], cwd=clone, check=True)
        self.register_control(repo=clone)
        subprocess.run(["git", "config", "remote.origin.url",
                        "https://example.invalid/fixture/trial-repo.git"],
                       cwd=clone, check=True)
        self.register_control(repo=clone)
        state_path = self.base / "clone2-schema8.state"
        self.fabricate_schema8_execution(clone, state_path)
        refused = self.run_trial_init(head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("complete the current parent-direct execution", refused.stderr)
        with chdir(self.repo):
            registry = STATE_MODULE.trial_read_registry(self.repo)
        self.assertEqual(registry["reservations"], {})

    def test_trial_init_stops_when_another_clones_index_cannot_be_read(self):
        # A registered clone whose current-execution index is present
        # but unreadable does not read as "no execution": the trial
        # start stops and consumes no reservation, because a damaged
        # registration must not silently reopen the exclusion.
        head = self.prepare_trial_admission()
        clone = self.two_registered_clones()
        index = STATE_MODULE.necessity_index(clone)
        self.addCleanup(index.unlink, missing_ok=True)
        self.addCleanup(Path(str(index) + ".lock").unlink, missing_ok=True)
        index.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        index.write_bytes(b"not a current-execution pointer\n")
        index.chmod(0o600)
        refused = self.run_trial_init(head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        with chdir(self.repo):
            registry = STATE_MODULE.trial_read_registry(self.repo)
        self.assertEqual(registry["reservations"], {})

    def test_trial_control_entry_records_reservation_counters(self):
        # The control record's per-execution counters are what the
        # position confirmation and the migration import read back:
        # they must carry the trial's actual reservation consumption,
        # not a permanent zero. Reserving the initial attempt syncs
        # the entry in the same append commit, and the next append's
        # confirmed read checks the position against the same
        # counters, so the sync and the confirmation must agree.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        entry = self.read_control_entry()
        self.assertEqual(entry["initial_reservations"], 0)
        self.assertEqual(entry["correction_reservations"], 0)
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        entry = self.read_control_entry()
        self.assertEqual(entry["initial_reservations"], 1)
        self.assertEqual(entry["correction_reservations"], 0)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        entry = self.read_control_entry()
        self.assertEqual(entry["initial_reservations"], 1)
        self.assertEqual(entry["correction_reservations"], 0)

    def test_trial_confirmed_read_refuses_legacy_zero_counters(self):
        # A trial whose reservation was synced by the earlier
        # controller carries control-record counters of zero while
        # the trial's own reservations record the consumption. The
        # corrected confirmation reads the actual reservations, so
        # the next confirmed read refuses with the position
        # disagreement instead of proceeding on the stale zeros.
        # The refusal is the accepted compatibility boundary for
        # that legacy shape (Issue #254): it appends nothing and
        # resets no consumption.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        with chdir(self.repo):
            record_path, record = STATE_MODULE.control_read_record(self.repo)
            entry = record["executions"]["trial-run-1"]
            entry["initial_reservations"] = 0
            entry["correction_reservations"] = 0
            STATE_MODULE.control_write_record(record_path, record)
        refused = self.record_cli_event(
            state_path, "delegated_attempt_started",
            {"attempt_id": "attempt-1"}, "event-2", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn(
            "trial position disagrees with the execution control record",
            refused.stderr)
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(stored["journal"]["event_count"], 1)
        self.assertEqual(stored["current_work"]["reservations"]["initial"], 1)

    def test_trial_read_state_refuses_legacy_retry_projection(self):
        # A journal recorded under the earlier counting — an
        # environment failure followed by its passing retry — was
        # published with environment_retries at 1. The corrected
        # fold counts the retry itself, so it replays the same
        # journal to 2 and the retained published state no longer
        # matches its own journal prefix: the read refuses with
        # the projection divergence. The same journal read against
        # the corrected published count passes, which pins the
        # refusal to the counting change and nothing else.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        self.record_cli_event(state_path, "delegated_worker_finished",
                              {"attempt_id": "attempt-1",
                               "completion_digest": digest("completion")},
                              "event-3")
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=self.repo)
            commands = [{"command": name, "exit_code": 0,
                         "output_digest": digest(name)}
                        for name in ("focused-check", "authoritative-check")]
            events = []
            for kind, event_id, evidence in (
                    ("candidate_received", "event-4",
                     {"attempt_id": "attempt-1",
                      "paths": ["product/example.py"],
                      "diff_digest": digest("diff-attempt-1"),
                      "result_state_digest": digest("result")}),
                    ("validation_handoff_recorded", "event-5",
                     {"handoff_id": "handoff-1", "runner": "vps-fixture",
                      "diff_digest": digest("diff-attempt-1"),
                      "base_head": state["source_head"],
                      "preflight_passed": False, "commands": [],
                      "failure_classification": "environment",
                      "attestation_digest": digest("attestation")}),
                    ("validation_handoff_recorded", "event-6",
                     {"handoff_id": "handoff-2", "runner": "vps-fixture",
                      "diff_digest": digest("diff-attempt-1"),
                      "base_head": state["source_head"],
                      "preflight_passed": True, "commands": commands,
                      "failure_classification": "none",
                      "attestation_digest": digest("attestation")})):
                event = STATE_MODULE.trial_new_event(
                    state, SimpleNamespace(event_id=event_id,
                                           elapsed_seconds=0.0),
                    kind, "", evidence)
                STATE_MODULE.trial_fold(state, event)
                events.append(event)
            self.assertEqual(state["current_work"]["environment_retries"], 2)
            journal = Path(state["journal"]["path"])
            records = journal.with_name(journal.name + ".records")
            with open(journal, "ab") as handle:
                for event in events:
                    raw = STATE_MODULE.necessity_bytes(event)
                    handle.write(raw)
                    key = (digest(event["event_id"]).removeprefix("sha256:")
                           + ".json")
                    STATE_MODULE.atomic_write_private_bytes(
                        records / key, raw, create_new=True)
            STATE_MODULE.trial_publish(Path(state_path), state)
            stored = json.loads(Path(state_path).read_text())
            STATE_MODULE.trial_read_state(Path(state_path), stored)
            legacy = json.loads(json.dumps(state))
            legacy["current_work"]["environment_retries"] = 1
            STATE_MODULE.trial_publish(Path(state_path), legacy)
            stored = json.loads(Path(state_path).read_text())
            with self.assertRaises(STATE_MODULE.StateError) as caught:
                STATE_MODULE.trial_read_state(Path(state_path), stored)
            self.assertIn(
                "trial projection diverged from its retained journal prefix",
                str(caught.exception))

    def test_trial_read_state_accepts_pre_accumulation_diagnosis_projection(self):
        # A projection published before the diagnosis receipt
        # accumulation existed (Issue #268) records its second
        # diagnosis without prior_receipt_digests, while replaying the
        # same journal under the current fold adds the accumulated
        # earlier receipt. The read accepts exactly that one missing
        # key, returns the replayed state with the accumulation
        # restored — so every consumed receipt stays refused — and
        # leaves the retained projection file untouched. The same
        # missing key combined with any other difference still
        # refuses as a projection divergence.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        self.record_cli_event(state_path, "delegated_worker_finished",
                              {"attempt_id": "attempt-1",
                               "completion_digest": digest("completion")},
                              "event-3")
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=self.repo)
            failing = None
            events = []
            for kind, event_id, evidence in (
                    ("candidate_received", "event-4",
                     {"attempt_id": "attempt-1",
                      "paths": ["product/example.py"],
                      "diff_digest": digest("diff-attempt-1"),
                      "result_state_digest": digest("result")}),
                    ("validation_handoff_recorded", "event-5",
                     self.content_failure_handoff(state)),
                    ("failure_diagnosis", "event-6",
                     {"handoff_digest": None,
                      "receipt_digest": digest("diagnosis-receipt-1"),
                      "reproduction_digest": digest("reproduction-1"),
                      "diagnosis_result": "inconclusive",
                      "classification": "none",
                      "invariant_affected": False}),
                    ("failure_diagnosis", "event-7",
                     {"handoff_digest": None,
                      "receipt_digest": digest("diagnosis-receipt-2"),
                      "reproduction_digest": digest("reproduction-2"),
                      "diagnosis_result": "disputed",
                      "classification": "none",
                      "invariant_affected": False})):
                if kind == "failure_diagnosis":
                    evidence = dict(evidence,
                                    handoff_digest=failing["event_digest"])
                event = STATE_MODULE.trial_new_event(
                    state, SimpleNamespace(event_id=event_id,
                                           elapsed_seconds=0.0),
                    kind, "", evidence)
                STATE_MODULE.trial_fold(state, event)
                if kind == "validation_handoff_recorded":
                    failing = event
                events.append(event)
            self.assertEqual(
                [digest("diagnosis-receipt-1")],
                state["current_work"]["diagnosis"]["prior_receipt_digests"])
            journal = Path(state["journal"]["path"])
            records = journal.with_name(journal.name + ".records")
            with open(journal, "ab") as handle:
                for event in events:
                    raw = STATE_MODULE.necessity_bytes(event)
                    handle.write(raw)
                    key = (digest(event["event_id"]).removeprefix("sha256:")
                           + ".json")
                    STATE_MODULE.atomic_write_private_bytes(
                        records / key, raw, create_new=True)
            STATE_MODULE.trial_publish(Path(state_path), state)
            legacy = json.loads(json.dumps(state))
            del legacy["current_work"]["diagnosis"]["prior_receipt_digests"]
            STATE_MODULE.trial_publish(Path(state_path), legacy)
            retained = Path(state_path).read_bytes()
            stored = json.loads(retained)
            replayed, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored)
            self.assertEqual(
                [digest("diagnosis-receipt-1")],
                replayed["current_work"]["diagnosis"]["prior_receipt_digests"])
            self.assertEqual(retained, Path(state_path).read_bytes())
            # The missing key together with any other difference is
            # still a divergence, not the pre-accumulation shape.
            tampered = json.loads(json.dumps(legacy))
            tampered["current_work"]["environment_retries"] = 1
            STATE_MODULE.trial_publish(Path(state_path), tampered)
            stored = json.loads(Path(state_path).read_text())
            with self.assertRaises(STATE_MODULE.StateError) as caught:
                STATE_MODULE.trial_read_state(Path(state_path), stored)
            self.assertIn(
                "trial projection diverged from its retained journal prefix",
                str(caught.exception))
            STATE_MODULE.trial_publish(Path(state_path), legacy)
            stored = json.loads(Path(state_path).read_text())
            replayed, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored)
        # Both consumed receipts stay refused on the replayed state,
        # and a fresh receipt still records its diagnosis, extending
        # the accumulation in order.
        def diagnosis(receipt, event_id):
            return (event_id, {"handoff_digest": failing["event_digest"],
                               "receipt_digest": digest(receipt),
                               "reproduction_digest": digest("reproduction-3"),
                               "diagnosis_result": "confirmed",
                               "classification": "repair_required",
                               "invariant_affected": True})

        for receipt in ("diagnosis-receipt-1", "diagnosis-receipt-2"):
            event_id, evidence = diagnosis(receipt, "diagnosis-reused-" + receipt)
            with self.assertRaises(STATE_MODULE.StateError):
                self.fold(replayed, "failure_diagnosis", evidence, event_id)
        event_id, evidence = diagnosis("diagnosis-receipt-3", "diagnosis-fresh-third")
        self.fold(replayed, "failure_diagnosis", evidence, event_id)
        self.assertEqual(
            [digest("diagnosis-receipt-1"), digest("diagnosis-receipt-2")],
            replayed["current_work"]["diagnosis"]["prior_receipt_digests"])
        self.assertEqual(replayed["current_work"]["diagnosis_outcome"],
                         "repair_required")

    def test_trial_journal_replacement_with_same_content_is_accepted(self):
        # The journal file is replaced by a byte-identical copy (a new
        # file) inside one boot generation: the layer 1 replay passes
        # and the control record's position check judges content and
        # confirmed position alone, so the append proceeds. The
        # physical identity recorded at genesis is a record only and
        # no operation judges it. The replacement is built while the
        # original file stays open, and the test itself verifies the
        # two files carry different physical identities before the
        # swap, so the acceptance cannot pass vacuously on a
        # filesystem that reuses the freed identity at once.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        journal = Path(state_path + ".events.jsonl")
        raw = journal.read_bytes()
        replacement = Path(state_path + ".events.replacement")
        with open(journal, "rb") as original:
            original_stat = os.fstat(original.fileno())
            replacement.write_bytes(raw)
            replacement.chmod(0o600)
            replacement_stat = replacement.stat()
            self.assertNotEqual(
                (original_stat.st_dev, original_stat.st_ino),
                (replacement_stat.st_dev, replacement_stat.st_ino))
            os.replace(replacement, journal)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        entry = self.read_control_entry()
        self.assertEqual(entry["event_count"], 2)

    def test_trial_new_environment_leaves_the_recorded_identity_untouched(self):
        # After a boot change the full replay is the revalidation and
        # the append proceeds on content alone: the physical identity
        # in the control record is the observation taken at genesis,
        # so the operation neither updates it nor appends an
        # environment-change entry.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        with chdir(self.repo):
            record_path, record = STATE_MODULE.control_read_record(self.repo)
            record["executions"]["trial-run-1"]["physical"] = {
                "boot_id": "11111111-2222-3333-4444-555555555555",
                "device": 1, "inode": 2}
            STATE_MODULE.control_write_record(record_path, record)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        entry = self.read_control_entry()
        self.assertEqual(entry["physical"], {
            "boot_id": "11111111-2222-3333-4444-555555555555",
            "device": 1, "inode": 2})
        self.assertEqual(len(entry["environment_history"]), 0)
        self.assertEqual(entry["event_count"], 2)

    def test_trial_position_rollback_is_refused(self):
        # Journal and published state are rolled back together to the
        # first event: the layer 1 replay agrees with the published
        # state, and the refusal comes from the control record's
        # confirmed position being ahead of the replay.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        snapshot = Path(state_path).read_bytes()
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        journal = Path(state_path + ".events.jsonl")
        lines = journal.read_bytes().split(b"\n")
        journal.write_bytes(b"\n".join(lines[:2]) + b"\n")
        journal.chmod(0o600)
        record_file = journal.with_name(journal.name + ".records") / (
            digest("event-2").removeprefix("sha256:") + ".json")
        record_file.unlink()
        Path(state_path).write_bytes(snapshot)
        refused = self.record_cli_event(
            state_path, "delegated_worker_finished",
            {"attempt_id": "attempt-1", "completion_digest": digest("completion")},
            "event-3", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("control record", refused.stderr)

    def test_trial_pending_operation_completion_and_resume(self):
        # An append that landed but was never confirmed in the control
        # record is completed by re-running the same operation, without
        # appending twice; an append that never landed is resumed from
        # the payload its pending marker fixed, by re-running the same
        # operation with the same content.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        chain_one = self.read_control_entry()["event_chain_digest"]
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        chain_two = self.read_control_entry()["event_chain_digest"]
        journal = Path(state_path + ".events.jsonl")
        record_file = journal.with_name(journal.name + ".records") / (
            digest("event-2").removeprefix("sha256:") + ".json")
        with chdir(self.repo):
            record_path, record = STATE_MODULE.control_read_record(self.repo)
            payload_digest = STATE_MODULE.control_write_pending_payload(
                record_path, "trial-run-1", "event-2", record_file.read_bytes())
            entry = record["executions"]["trial-run-1"]
            entry["event_count"] = 1
            entry["event_chain_digest"] = chain_one
            entry["pending_operation"] = {
                "operation_id": "event-2", "kind": "delegated_attempt_started",
                "from_event_count": 1, "expected_event_count": 2,
                "expected_event_chain_digest": chain_two,
                "payload_digest": payload_digest}
            STATE_MODULE.control_write_record(record_path, record)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(stored["journal"]["event_count"], 2)
        self.assertEqual(self.read_control_entry()["event_count"], 2)
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=self.repo)
            event = STATE_MODULE.trial_new_event(
                state, SimpleNamespace(event_id="event-3", elapsed_seconds=0.0),
                "delegated_worker_finished", "",
                {"attempt_id": "attempt-1",
                 "completion_digest": digest("completion")})
            preview = json.loads(json.dumps(state))
            STATE_MODULE.trial_fold(preview, event)
            record_path, record = STATE_MODULE.control_read_record(self.repo)
            payload_digest = STATE_MODULE.control_write_pending_payload(
                record_path, "trial-run-1", "event-3", STATE_MODULE.necessity_bytes(event))
            record["executions"]["trial-run-1"]["pending_operation"] = {
                "operation_id": "event-3", "kind": "delegated_worker_finished",
                "from_event_count": 2, "expected_event_count": 3,
                "expected_event_chain_digest": preview["event_chain_digest"],
                "payload_digest": payload_digest}
            STATE_MODULE.control_write_record(record_path, record)
        self.record_cli_event(state_path, "delegated_worker_finished",
                              {"attempt_id": "attempt-1",
                               "completion_digest": digest("completion")}, "event-3")
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(stored["journal"]["event_count"], 3)

    def test_trial_pending_record_file_resume(self):
        # An append interrupted after creating its per-event record
        # file but before writing the journal line leaves one record
        # file ahead of the journal. The recovery replay must permit
        # and validate that specifically recorded pending file so the
        # same operation can resume, while an ordinary read still
        # refuses any extra record file.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=self.repo)
        event = STATE_MODULE.trial_new_event(
            state, SimpleNamespace(event_id="event-2", elapsed_seconds=0.0),
            "delegated_attempt_started", "", {"attempt_id": "attempt-1"})
        preview = json.loads(json.dumps(state))
        STATE_MODULE.trial_fold(preview, event)
        with chdir(self.repo):
            record_path, record = STATE_MODULE.control_read_record(self.repo)
            payload_digest = STATE_MODULE.control_write_pending_payload(
                record_path, "trial-run-1", "event-2", STATE_MODULE.necessity_bytes(event))
            record["executions"]["trial-run-1"]["pending_operation"] = {
                "operation_id": "event-2", "kind": "delegated_attempt_started",
                "from_event_count": 1, "expected_event_count": 2,
                "expected_event_chain_digest": preview["event_chain_digest"],
                "payload_digest": payload_digest}
            STATE_MODULE.control_write_record(record_path, record)
        journal = Path(state["journal"]["path"])
        records = journal.with_name(journal.name + ".records")
        index = records / (digest("event-2").removeprefix("sha256:") + ".json")
        STATE_MODULE.atomic_write_private_bytes(
            index, STATE_MODULE.necessity_bytes(event), create_new=True)
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_read_state(Path(state_path), stored)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(stored["journal"]["event_count"], 2)
        entry = self.read_control_entry()
        self.assertEqual(entry["event_count"], 2)
        self.assertIsNone(entry["pending_operation"])

    def test_trial_pending_append_refuses_a_different_operation(self):
        # A pending append is resolved only by its own retry, against
        # the payload the marker fixed. A different event requested
        # while the append is pending — the round-4 finding's case, a
        # closure requested while only the start event was retained —
        # must be refused without appending anything and without
        # closing the reservation, and the same operation retried
        # with different content is refused as well. Only the pending
        # operation itself, retried with its own content, completes.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=self.repo)
            event = STATE_MODULE.trial_new_event(
                state, SimpleNamespace(event_id="event-2", elapsed_seconds=0.0),
                "delegated_attempt_started", "", {"attempt_id": "attempt-1"})
            preview = json.loads(json.dumps(state))
            STATE_MODULE.trial_fold(preview, event)
            record_path, record = STATE_MODULE.control_read_record(self.repo)
            payload_digest = STATE_MODULE.control_write_pending_payload(
                record_path, "trial-run-1", "event-2", STATE_MODULE.necessity_bytes(event))
            record["executions"]["trial-run-1"]["pending_operation"] = {
                "operation_id": "event-2", "kind": "delegated_attempt_started",
                "from_event_count": 1, "expected_event_count": 2,
                "expected_event_chain_digest": preview["event_chain_digest"],
                "payload_digest": payload_digest}
            STATE_MODULE.control_write_record(record_path, record)
        refused = self.record_cli_event(
            state_path, "delegated_attempt_closed",
            {"outcome": "rejected"}, "event-9", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("different operation", refused.stderr)
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(stored["journal"]["event_count"], 1)
        entry = self.read_control_entry()
        self.assertIsNotNone(entry["pending_operation"])
        self.assertFalse(entry["closed"])
        with chdir(self.repo):
            registry = STATE_MODULE.trial_read_registry(self.repo)
        self.assertFalse(registry["reservations"]["trial-approval-1"]["closed"])
        refused = self.record_cli_event(
            state_path, "delegated_attempt_started",
            {"attempt_id": "attempt-2"}, "event-2", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("different content", refused.stderr)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(stored["journal"]["event_count"], 2)
        entry = self.read_control_entry()
        self.assertIsNone(entry["pending_operation"])
        self.assertEqual(entry["event_count"], 2)

    def test_trial_pending_append_survives_boot_change(self):
        # A pending append and a boot change together: the retry's
        # full replay is the revalidation and the saved operation then
        # completes — the pending state does not turn the environment
        # change into a refusal, and the recorded physical identity is
        # left as it stands, with no environment-change entry.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=self.repo)
            event = STATE_MODULE.trial_new_event(
                state, SimpleNamespace(event_id="event-2", elapsed_seconds=0.0),
                "delegated_attempt_started", "", {"attempt_id": "attempt-1"})
            preview = json.loads(json.dumps(state))
            STATE_MODULE.trial_fold(preview, event)
            record_path, record = STATE_MODULE.control_read_record(self.repo)
            payload_digest = STATE_MODULE.control_write_pending_payload(
                record_path, "trial-run-1", "event-2", STATE_MODULE.necessity_bytes(event))
            entry = record["executions"]["trial-run-1"]
            entry["pending_operation"] = {
                "operation_id": "event-2", "kind": "delegated_attempt_started",
                "from_event_count": 1, "expected_event_count": 2,
                "expected_event_chain_digest": preview["event_chain_digest"],
                "payload_digest": payload_digest}
            entry["physical"] = {
                "boot_id": "11111111-2222-3333-4444-555555555555",
                "device": entry["physical"]["device"],
                "inode": entry["physical"]["inode"]}
            STATE_MODULE.control_write_record(record_path, record)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        entry = self.read_control_entry()
        self.assertEqual(entry["event_count"], 2)
        self.assertIsNone(entry["pending_operation"])
        self.assertEqual(entry["physical"]["boot_id"],
                         "11111111-2222-3333-4444-555555555555")
        self.assertEqual(len(entry["environment_history"]), 0)

    def test_trial_append_payload_retained_before_marker_is_reused(self):
        # An append interrupted after its payload file is fixed but
        # before the pending marker is recorded leaves the payload
        # retained with no marker. The identical retry must validate
        # and reuse the retained event — its monotonic value included —
        # instead of generating a new event that can never match the
        # retained bytes, and a retry carrying different content is
        # refused against the retained payload without appending.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        original = STATE_MODULE.control_write_record

        def interrupted(path, record):
            raise STATE_MODULE.StateError("simulated interruption")

        STATE_MODULE.control_write_record = interrupted
        try:
            with chdir(self.repo):
                args = SimpleNamespace(
                    state=state_path, run_id="trial-run-1", event_id="event-2",
                    event_type="delegated_attempt_started",
                    evidence_file=self.evidence_file(
                        "event-2", {"attempt_id": "attempt-1"}),
                    target_digest="", elapsed_seconds=0.0)
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.trial_operation(args, root=self.repo)
        finally:
            STATE_MODULE.control_write_record = original
        with chdir(self.repo):
            record_path, record = STATE_MODULE.control_read_record(self.repo)
        payload_path = STATE_MODULE.control_pending_payload_path(
            record_path, "trial-run-1", "event-2")
        self.assertTrue(payload_path.is_file())
        entry = record["executions"]["trial-run-1"]
        self.assertIsNone(entry["pending_operation"])
        self.assertEqual(entry["event_count"], 1)
        retained = json.loads(payload_path.read_bytes())
        refused = self.record_cli_event(
            state_path, "delegated_attempt_started",
            {"attempt_id": "attempt-2"}, "event-2", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("different payload", refused.stderr)
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(stored["journal"]["event_count"], 1)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(stored["journal"]["event_count"], 2)
        self.assertEqual(stored["last_monotonic_ns"],
                         retained["monotonic_ns"])
        entry = self.read_control_entry()
        self.assertEqual(entry["event_count"], 2)
        self.assertIsNone(entry["pending_operation"])
        self.assertFalse(payload_path.exists())

    def test_pending_payload_paths_are_scoped_per_trial(self):
        # Pending payload files were named from the operation
        # identity alone. Event identities repeat across trials, so
        # a payload retained by one trial — for example the leftover
        # of a completed trial whose deletion never ran — sat at the
        # very path a later trial computed for its own same-named
        # event, and the later trial stopped on the earlier trial's
        # bytes. The payload location now takes the owning trial's
        # run identity as a required scope: the same operation
        # identity under two trials names two files, each trial
        # reads back and deletes only its own payload, and one
        # trial's retained payload never refuses the other's write.
        fixture = self.start_cli_trial()
        with chdir(self.repo):
            record_path, _record = STATE_MODULE.control_read_record(self.repo)
        first = STATE_MODULE.control_pending_payload_path(
            record_path, "trial-run-1", "event-2")
        second = STATE_MODULE.control_pending_payload_path(
            record_path, "trial-run-2", "event-2")
        self.assertNotEqual(first, second)
        STATE_MODULE.control_write_pending_payload(
            record_path, "trial-run-1", "event-2", b"first trial payload")
        STATE_MODULE.control_write_pending_payload(
            record_path, "trial-run-2", "event-2", b"second trial payload")
        self.assertEqual(
            STATE_MODULE.control_retained_pending_payload(
                record_path, "trial-run-1", "event-2"),
            b"first trial payload")
        self.assertEqual(
            STATE_MODULE.control_retained_pending_payload(
                record_path, "trial-run-2", "event-2"),
            b"second trial payload")
        STATE_MODULE.control_delete_pending_payload(
            record_path, "trial-run-1", "event-2")
        self.assertFalse(first.exists())
        self.assertTrue(second.exists())

    def test_trial_start_payload_retained_before_marker_is_reused(self):
        # A start interrupted after its payload file is fixed but
        # before the reservation marker is recorded leaves the payload
        # retained with no execution entry. The identical retry must
        # validate and reuse the saved genesis — its random store
        # identity included — instead of generating a new start whose
        # bytes can never match the retained payload.
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")
        record = self.trial_record(source_head=self.git("rev-parse", "HEAD"))
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        self.register_control()
        state_path = str(self.base / "trial.state")
        arguments = SimpleNamespace(
            state=state_path, run_id="trial-run-1",
            execution_policy="docs/agent/delegation-policy.json",
            execution_policy_commit=head,
            acceptance_record="docs/agent/delegated-write-trials/999-fixture.json",
            acceptance_publication_commit=head, source_head=head)
        original = STATE_MODULE.control_write_record

        def interrupted(path, record):
            raise STATE_MODULE.StateError("simulated interruption")

        STATE_MODULE.control_write_record = interrupted
        try:
            with chdir(self.repo):
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.trial_init(arguments, root=self.repo)
        finally:
            STATE_MODULE.control_write_record = original
        with chdir(self.repo):
            control_path, control_record = STATE_MODULE.control_read_record(
                self.repo)
        self.assertNotIn("trial-run-1", control_record["executions"])
        payload_path = STATE_MODULE.control_pending_payload_path(
            control_path, "trial-run-1", "trial-start:trial-run-1")
        self.assertTrue(payload_path.is_file())
        saved = json.loads(payload_path.read_bytes())
        self.assertFalse(Path(state_path).exists())
        self.assertFalse(Path(state_path + ".events.jsonl").exists())
        with chdir(self.repo):
            STATE_MODULE.trial_init(arguments, root=self.repo)
        entry = self.read_control_entry()
        self.assertEqual(entry["genesis_digest"], saved["genesis_digest"])
        self.assertIsNotNone(entry["physical"])
        self.assertIsNone(entry["pending_operation"])
        self.assertFalse(payload_path.exists())
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.assertEqual(self.read_control_entry()["event_count"], 1)

    def test_trial_pending_start_reuses_verified_records_directory(self):
        # A start interrupted after creating the per-event record
        # directory but before opening the journal leaves the empty
        # directory behind with the start still pending: completing
        # the pending start must validate and reuse that directory
        # instead of failing on its existence. A directory that is
        # not empty, or whose permissions are not the safe ones, is
        # refused rather than adopted.
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")
        record = self.trial_record(source_head=self.git("rev-parse", "HEAD"))
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        self.register_control()
        state_path = str(self.base / "trial.state")
        arguments = SimpleNamespace(
            state=state_path, run_id="trial-run-1",
            execution_policy="docs/agent/delegation-policy.json",
            execution_policy_commit=head,
            acceptance_record="docs/agent/delegated-write-trials/999-fixture.json",
            acceptance_publication_commit=head, source_head=head)
        journal_path = Path(state_path + ".events.jsonl")
        real_open = os.open

        def interrupted(path, flags, mode=0o777, *, dir_fd=None):
            if Path(path) == journal_path and flags & os.O_EXCL:
                raise STATE_MODULE.StateError("simulated interruption")
            if dir_fd is not None:
                return real_open(path, flags, mode, dir_fd=dir_fd)
            return real_open(path, flags, mode)

        with mock.patch.object(os, "open", interrupted):
            with chdir(self.repo):
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.trial_init(arguments, root=self.repo)
        records = journal_path.with_name(journal_path.name + ".records")
        self.assertTrue(records.is_dir())
        self.assertFalse(journal_path.exists())
        self.assertFalse(Path(state_path).exists())
        entry = self.read_control_entry()
        self.assertEqual(entry["pending_operation"]["kind"], "trial_start")
        stray = records / "stray.json"
        stray.write_text("{}\n")
        stray.chmod(0o600)
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_init(arguments, root=self.repo)
        stray.unlink()
        records.chmod(0o755)
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_init(arguments, root=self.repo)
        records.chmod(0o700)
        with chdir(self.repo):
            STATE_MODULE.trial_init(arguments, root=self.repo)
        entry = self.read_control_entry()
        self.assertIsNotNone(entry["physical"])
        self.assertIsNone(entry["pending_operation"])
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.assertEqual(self.read_control_entry()["event_count"], 1)

    def test_trial_pending_start_recovers_empty_journal(self):
        # A start interrupted immediately after creating the journal
        # file but before writing its header leaves an empty journal
        # behind with the start still pending: completing the pending
        # start must rebuild the header from the saved genesis into
        # that same file instead of failing to parse the empty file.
        # An empty journal whose permissions are not the safe ones is
        # refused rather than adopted.
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")
        record = self.trial_record(source_head=self.git("rev-parse", "HEAD"))
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        self.register_control()
        state_path = str(self.base / "trial.state")
        arguments = SimpleNamespace(
            state=state_path, run_id="trial-run-1",
            execution_policy="docs/agent/delegation-policy.json",
            execution_policy_commit=head,
            acceptance_record="docs/agent/delegated-write-trials/999-fixture.json",
            acceptance_publication_commit=head, source_head=head)
        journal_path = Path(state_path + ".events.jsonl")
        real_open = os.open

        def interrupted(path, flags, mode=0o777, *, dir_fd=None):
            if Path(path) == journal_path and flags & os.O_EXCL:
                descriptor = real_open(path, flags, mode)
                os.close(descriptor)
                raise STATE_MODULE.StateError("simulated interruption")
            if dir_fd is not None:
                return real_open(path, flags, mode, dir_fd=dir_fd)
            return real_open(path, flags, mode)

        with mock.patch.object(os, "open", interrupted):
            with chdir(self.repo):
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.trial_init(arguments, root=self.repo)
        self.assertTrue(journal_path.is_file())
        self.assertEqual(journal_path.stat().st_size, 0)
        self.assertFalse(Path(state_path).exists())
        entry = self.read_control_entry()
        self.assertEqual(entry["pending_operation"]["kind"], "trial_start")
        journal_path.chmod(0o644)
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_init(arguments, root=self.repo)
        journal_path.chmod(0o600)
        with chdir(self.repo):
            STATE_MODULE.trial_init(arguments, root=self.repo)
        entry = self.read_control_entry()
        self.assertIsNotNone(entry["physical"])
        self.assertIsNone(entry["pending_operation"])
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.assertEqual(self.read_control_entry()["event_count"], 1)

    def test_trial_start_interrupted_before_genesis_confirmation_recovers(self):
        # A start interrupted after the reservation and the files are
        # written but before the genesis confirmation leaves the
        # execution without a confirmed position: the round-4
        # finding's dead end. The start is a designated pending
        # operation, and re-running trial-init with the same admission
        # completes exactly that start — no new reservation, no new
        # genesis — after which the trial records events normally.
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")
        record = self.trial_record(source_head=self.git("rev-parse", "HEAD"))
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        self.register_control()
        state_path = str(self.base / "trial.state")
        arguments = SimpleNamespace(
            state=state_path, run_id="trial-run-1",
            execution_policy="docs/agent/delegation-policy.json",
            execution_policy_commit=head,
            acceptance_record="docs/agent/delegated-write-trials/999-fixture.json",
            acceptance_publication_commit=head, source_head=head)
        original = STATE_MODULE.control_confirm_trial_genesis

        def interrupted(*call_args, **call_kwargs):
            raise STATE_MODULE.StateError("simulated interruption")

        STATE_MODULE.control_confirm_trial_genesis = interrupted
        try:
            with chdir(self.repo):
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.trial_init(arguments, root=self.repo)
        finally:
            STATE_MODULE.control_confirm_trial_genesis = original
        entry = self.read_control_entry()
        self.assertIsNone(entry["physical"])
        self.assertIsNone(entry["genesis_header_digest"])
        self.assertEqual(entry["pending_operation"]["kind"], "trial_start")
        refused = self.record_cli_event(
            state_path, "delegated_attempt_reserved",
            {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""},
            "event-1", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("start is still pending", refused.stderr)
        with chdir(self.repo):
            STATE_MODULE.trial_init(arguments, root=self.repo)
        entry = self.read_control_entry()
        self.assertIsNotNone(entry["physical"])
        self.assertIsNotNone(entry["genesis_header_digest"])
        self.assertIsNone(entry["pending_operation"])
        self.assertEqual(entry["event_count"], 0)
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.assertEqual(self.read_control_entry()["event_count"], 1)

    def test_control_record_history_growth_keeps_the_body_bounded(self):
        # Closed reservations and executions accumulate as history:
        # the round-4 finding's growth case, where the eighty-third
        # reservation pushed a single-file record past its own read
        # limit and stopped every repository sharing the directory.
        # With the body/history split the body stays within the limit
        # however many trials close, every consumed approval stays
        # consumed, and another repository's record is unaffected.
        self.register_control()
        with chdir(self.repo):
            for serial in range(90):
                STATE_MODULE.trial_reserve_approval(
                    self.repo, f"trial-approval-{serial}",
                    run_id=f"trial-run-{serial}",
                    state_path=str(self.base / f"history-{serial}.state"),
                    genesis_digest=digest(f"genesis-{serial}"))
                STATE_MODULE.trial_close_reservation(
                    self.repo, f"trial-approval-{serial}")
            record_path, record = STATE_MODULE.control_read_record(self.repo)
        body = json.loads(record_path.read_bytes())
        self.assertLessEqual(len(record_path.read_bytes()),
                             STATE_MODULE.CONTROL_RECORD_MAX_BYTES)
        self.assertEqual(body["reservations"], {})
        self.assertEqual(body["executions"], {})
        self.assertGreaterEqual(body["history"]["units"], 1)
        self.assertEqual(len(record["reservations"]), 90)
        self.assertTrue(all(entry["closed"]
                            for entry in record["reservations"].values()))
        self.assertEqual(len(record["executions"]), 90)
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_reserve_approval(
                    self.repo, "trial-approval-0", run_id="trial-run-new",
                    state_path=str(self.base / "history-new.state"),
                    genesis_digest=digest("genesis-new"))
        other = self.base / "other-repo"
        other.mkdir()
        for arguments in (["init", "-q"], ["config", "user.email", "trial@example.invalid"],
                          ["config", "user.name", "Trial Fixture"],
                          ["config", "commit.gpgsign", "false"]):
            subprocess.run(["git", *arguments], cwd=other, check=True)
        self.register_control(repo=other,
                              repository_id=self.repository_id + 1,
                              full_name="fixture/other-repo")
        with chdir(other):
            _other_path, other_record = STATE_MODULE.control_read_record(other)
        self.assertEqual(other_record["repository_id"],
                         self.repository_id + 1)

    def test_control_record_write_recovers_history_unit_left_before_body(self):
        # An interruption after the history unit is created but
        # before the body replacement leaves the unit unreferenced:
        # the body still holds the old history position. Retrying the
        # same operation recomputes the identical unit for the
        # identical sequence and must reuse the retained unit instead
        # of failing on its existence, while a different unit under
        # that sequence is a stop.
        self.register_control()
        with chdir(self.repo):
            record_path, _record = STATE_MODULE.control_read_record(self.repo)
            STATE_MODULE.trial_reserve_approval(
                self.repo, "trial-approval-1", run_id="trial-run-1",
                state_path=str(self.base / "trial.state"),
                genesis_digest=digest("genesis-1"))
            original = STATE_MODULE.atomic_write_private_bytes

            def interrupted(path, data, *, create_new):
                if Path(path) == record_path:
                    raise STATE_MODULE.StateError("simulated interruption")
                return original(path, data, create_new=create_new)

            STATE_MODULE.atomic_write_private_bytes = interrupted
            try:
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.trial_close_reservation(
                        self.repo, "trial-approval-1")
            finally:
                STATE_MODULE.atomic_write_private_bytes = original
            body = json.loads(record_path.read_bytes())
            self.assertEqual(body["history"]["units"], 0)
            stem = record_path.with_suffix("")
            unit_path = STATE_MODULE.control_history_unit_path(stem, 1)
            self.assertTrue(unit_path.is_file())
            retained = unit_path.read_bytes()
            unit_path.write_bytes(b"{}\n")
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_close_reservation(
                    self.repo, "trial-approval-1")
            unit_path.write_bytes(retained)
            STATE_MODULE.trial_close_reservation(self.repo, "trial-approval-1")
            _path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertEqual(record["history"]["units"], 1)
        self.assertTrue(record["reservations"]["trial-approval-1"]["closed"])

    def test_trial_start_interrupted_before_state_file_recovers(self):
        # A start interrupted after the journal header is written but
        # before the state file exists leaves the journal without its
        # published state: completing the pending start must replay
        # the journal against its genesis and recreate the state file
        # from the saved genesis, not fail reading the missing file.
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")
        record = self.trial_record(source_head=self.git("rev-parse", "HEAD"))
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        self.register_control()
        state_path = str(self.base / "trial.state")
        arguments = SimpleNamespace(
            state=state_path, run_id="trial-run-1",
            execution_policy="docs/agent/delegation-policy.json",
            execution_policy_commit=head,
            acceptance_record="docs/agent/delegated-write-trials/999-fixture.json",
            acceptance_publication_commit=head, source_head=head)
        original = STATE_MODULE.atomic_write_private_bytes
        state_target = Path(state_path)

        def interrupted(path, data, *, create_new):
            if Path(path) == state_target:
                raise STATE_MODULE.StateError("simulated interruption")
            return original(path, data, create_new=create_new)

        STATE_MODULE.atomic_write_private_bytes = interrupted
        try:
            with chdir(self.repo):
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.trial_init(arguments, root=self.repo)
        finally:
            STATE_MODULE.atomic_write_private_bytes = original
        self.assertTrue(Path(state_path + ".events.jsonl").is_file())
        self.assertFalse(state_target.exists())
        entry = self.read_control_entry()
        self.assertEqual(entry["pending_operation"]["kind"], "trial_start")
        with chdir(self.repo):
            STATE_MODULE.trial_init(arguments, root=self.repo)
        self.assertTrue(state_target.is_file())
        entry = self.read_control_entry()
        self.assertIsNotNone(entry["physical"])
        self.assertIsNone(entry["pending_operation"])
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.assertEqual(self.read_control_entry()["event_count"], 1)

    def test_closed_trial_reservation_recovery_ignores_boot_change(self):
        # A trial that already closed (its execution archived into a
        # history unit) and a later boot change: the reservation
        # recovery's confirmed read judges content and position alone,
        # so the recovery succeeds and stays idempotent without
        # rewriting the history unit, without materialising an overlay
        # in the body, and without touching the recorded physical
        # identity or adding an environment-change entry.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        self.record_cli_event(state_path, "delegated_worker_finished",
                              {"attempt_id": "attempt-1",
                               "completion_digest": digest("completion")}, "event-3")
        self.record_cli_event(state_path, "delegated_attempt_closed",
                              {"outcome": "rejected"}, "event-4")
        with chdir(self.repo):
            record_path, record = STATE_MODULE.control_read_record(self.repo)
        body = json.loads(record_path.read_bytes())
        self.assertEqual(body["executions"], {})
        self.assertGreaterEqual(body["history"]["units"], 1)
        stem = record_path.with_suffix("")
        unit_path = STATE_MODULE.control_history_unit_path(
            stem, body["history"]["units"])
        retained_unit = unit_path.read_bytes()
        recover = SimpleNamespace(state=state_path, run_id="trial-run-1")
        with mock.patch.object(
                STATE_MODULE, "current_boot_id",
                return_value="99999999-8888-7777-6666-555555555555"):
            with chdir(self.repo):
                STATE_MODULE.trial_recover_reservation(recover, root=self.repo)
                STATE_MODULE.trial_recover_reservation(recover, root=self.repo)
        self.assertEqual(unit_path.read_bytes(), retained_unit)
        entry = self.read_control_entry()
        self.assertEqual(entry["physical"]["boot_id"],
                         STATE_MODULE.current_boot_id())
        self.assertEqual(len(entry["environment_history"]), 0)
        body = json.loads(record_path.read_bytes())
        self.assertEqual(body["executions"], {})

    def test_trial_reused_run_id_does_not_replace_execution_record(self):
        # A run identity, once registered, names one execution for
        # good: starting another trial under the same run identity
        # after the first trial closed must be refused before the new
        # approval is consumed, and the first execution's confirmed
        # record must survive intact.
        self.start_cli_trial()
        with chdir(self.repo):
            STATE_MODULE.trial_close_reservation(self.repo, "trial-approval-1")
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_reserve_approval(
                    self.repo, "trial-approval-2", run_id="trial-run-1",
                    state_path=str(self.base / "other.state"),
                    genesis_digest=digest("other"))
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertEqual(record["executions"]["trial-run-1"]["approval_id"],
                         "trial-approval-1")
        self.assertNotIn("trial-approval-2", record["reservations"])

    def test_migration_restores_candidate_from_retained_index(self):
        # The candidate worktree's directory is gone while its Git
        # registration and staged index survive: restoration rebuilds
        # the working files from the retained index, because applying
        # the saved diff again would fail against an index that
        # already contains it. When the index is gone as well, the
        # saved diff is applied onto the HEAD files instead.
        product = self.repo / "product"
        product.mkdir()
        (product / "example.py").write_text("VALUE = 1\n")
        head = self.commit_all("base")
        worktree = self.base / "candidate-worktree"
        subprocess.run(["git", "worktree", "add", "-q", str(worktree), head],
                       cwd=self.repo, check=True)
        (worktree / "product/example.py").write_text("VALUE = 2\n")
        subprocess.run(["git", "add", "product/example.py"],
                       cwd=worktree, check=True)
        staged = subprocess.run(
            ["git", "diff", "--cached", "--binary", "--full-index"],
            cwd=worktree, check=True, capture_output=True).stdout
        diff_path = self.base / "candidate.diff"
        diff_path.write_bytes(staged)
        state = {"source_head": head,
                 "current_work": {"candidate": {
                     "attempt_id": "attempt-1", "paths": ["product/example.py"],
                     "diff_digest": digest(staged),
                     "result_state_digest": digest("result")}}}
        shutil.rmtree(worktree)
        with chdir(self.repo):
            restored = STATE_MODULE.migrate_restore_candidate(
                self.repo, state, worktree, diff_path)
        self.assertTrue(restored["restored"])
        self.assertEqual((worktree / "product/example.py").read_text(),
                         "VALUE = 2\n")
        common = Path(subprocess.run(
            ["git", "rev-parse", "--git-common-dir"], cwd=self.repo,
            check=True, capture_output=True, text=True).stdout.strip())
        if not common.is_absolute():
            common = (self.repo / common).resolve()
        admin = next(entry for entry in (common / "worktrees").iterdir()
                     if (entry / "gitdir").read_text().strip()
                     == str(worktree / ".git"))
        shutil.rmtree(worktree)
        (admin / "index").unlink()
        with chdir(self.repo):
            restored = STATE_MODULE.migrate_restore_candidate(
                self.repo, state, worktree, diff_path)
        self.assertTrue(restored["restored"])
        self.assertEqual((worktree / "product/example.py").read_text(),
                         "VALUE = 2\n")

    def test_migration_registers_a_trial_created_without_a_record(self):
        # The frozen-trial situation: the trial's state and journal
        # exist but no control record was ever created for the
        # repository (here simulated by removing the record the
        # registration wrote). The formal migration registers the
        # execution at its replayed position, and the trial then
        # continues through the normal confirmed path.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.remove_control_record()
        cross_check = self.evidence_file("migration-cross-check", {
            "clones_examined": 1, "duplicate_reservation_found": False,
            "unexamined": [], "github_state_checked": True,
            "review_residue_checked": True,
            "notes": "validation fixture cross-check"})
        arguments = ["execution-control-migrate", state_path,
                     "--run-id", "trial-run-1",
                     "--execution-policy", "docs/agent/delegation-policy.json",
                     "--execution-policy-commit", fixture["head"],
                     "--controller-commit", fixture["control"],
                     "--repository-id", str(self.repository_id),
                     "--repository-full-name", "fixture/trial-repo",
                     "--repository-host", "example.invalid",
                     "--basis", "validation fixture migration",
                     "--cross-check-file", cross_check]
        migrated = self.cli(*arguments)
        self.assertIn('"stage":"completed"', migrated.stdout)
        entry = self.read_control_entry()
        self.assertEqual(entry["event_count"], 1)
        self.assertIsNotNone(entry["physical"])
        repeated = self.cli(*arguments)
        self.assertIn('"already_migrated":true', repeated.stdout)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        self.assertEqual(self.read_control_entry()["event_count"], 2)

    def test_migration_requires_candidate_worktree_for_received_candidate(self):
        # A trial holding a received candidate must not migrate to
        # completion unverified: omitting --candidate-worktree stops
        # the migration at the prepared stage even though the
        # candidate worktree still exists, naming the worktree then
        # completes it with the verification recorded, and a later
        # re-run needs no worktree because the record shows the
        # candidate was verified. A completed record whose candidate
        # was never verified — the shape the earlier form could leave
        # — is not reported as completed on a re-run either: without
        # the worktree it refuses, and with it the re-run verifies
        # the candidate and records the result.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        head = fixture["head"]
        worktree = self.base / "candidate-worktree"
        subprocess.run(["git", "worktree", "add", "-q", str(worktree), head],
                       cwd=self.repo, check=True)
        (worktree / "product").mkdir()
        (worktree / "product/example.py").write_text("VALUE = 2\n")
        subprocess.run(["git", "add", "product/example.py"],
                       cwd=worktree, check=True)
        staged = subprocess.run(
            ["git", "diff", "--cached", "--binary", "--full-index"],
            cwd=worktree, check=True, capture_output=True).stdout
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        self.record_cli_event(state_path, "delegated_worker_finished",
                              {"attempt_id": "attempt-1",
                               "completion_digest": digest("completion")},
                              "event-3")
        self.record_cli_event(state_path, "candidate_received",
                              {"attempt_id": "attempt-1",
                               "paths": ["product/example.py"],
                               "diff_digest": digest(staged),
                               "result_state_digest": digest("result")},
                              "event-4")
        self.remove_control_record()
        cross_check = self.evidence_file("migration-cross-check", {
            "clones_examined": 1, "duplicate_reservation_found": False,
            "unexamined": [], "github_state_checked": True,
            "review_residue_checked": True,
            "notes": "validation fixture cross-check"})
        arguments = ["execution-control-migrate", state_path,
                     "--run-id", "trial-run-1",
                     "--execution-policy", "docs/agent/delegation-policy.json",
                     "--execution-policy-commit", fixture["head"],
                     "--controller-commit", fixture["control"],
                     "--repository-id", str(self.repository_id),
                     "--repository-full-name", "fixture/trial-repo",
                     "--repository-host", "example.invalid",
                     "--basis", "validation fixture migration",
                     "--cross-check-file", cross_check]
        refused = self.cli(*arguments, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("--candidate-worktree", refused.stderr)
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertEqual(record["migrations"][0]["stage"], "prepared")
        self.assertIsNone(record["migrations"][0]["candidate"])
        self.assertNotIn("trial-run-1", record["executions"])
        migrated = self.cli(*arguments, "--candidate-worktree", str(worktree))
        self.assertIn('"stage":"completed"', migrated.stdout)
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertEqual(record["migrations"][0]["candidate"]["diff_digest"],
                         digest(staged))
        self.assertFalse(record["migrations"][0]["candidate"]["restored"])
        repeated = self.cli(*arguments)
        self.assertIn('"already_migrated":true', repeated.stdout)

        def unverified(record):
            record["migrations"][0]["candidate"] = None
        self.rewrite_control_record(unverified)
        refused = self.cli(*arguments, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("did not verify", refused.stderr)
        repaired = self.cli(*arguments, "--candidate-worktree", str(worktree))
        self.assertIn('"already_migrated":true', repaired.stdout)
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertEqual(record["migrations"][0]["candidate"]["diff_digest"],
                         digest(staged))
        repeated = self.cli(*arguments)
        self.assertIn('"already_migrated":true', repeated.stdout)

    def test_completed_migration_ignores_candidate_received_after_completion(self):
        # A completed migration is judged at the position it
        # confirmed. This trial had received no candidate at that
        # position, so receiving one afterwards must not make the
        # earlier migration look unverified: a re-run reports the
        # completed migration without naming or recording the later
        # candidate, with or without a candidate worktree argument.
        # The later candidate remains for the trial's ordinary
        # verification path.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        head = fixture["head"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        self.record_cli_event(state_path, "delegated_worker_finished",
                              {"attempt_id": "attempt-1",
                               "completion_digest": digest("completion")},
                              "event-3")
        self.remove_control_record()
        cross_check = self.evidence_file("migration-cross-check", {
            "clones_examined": 1, "duplicate_reservation_found": False,
            "unexamined": [], "github_state_checked": True,
            "review_residue_checked": True,
            "notes": "validation fixture cross-check"})
        arguments = ["execution-control-migrate", state_path,
                     "--run-id", "trial-run-1",
                     "--execution-policy", "docs/agent/delegation-policy.json",
                     "--execution-policy-commit", fixture["head"],
                     "--controller-commit", fixture["control"],
                     "--repository-id", str(self.repository_id),
                     "--repository-full-name", "fixture/trial-repo",
                     "--repository-host", "example.invalid",
                     "--basis", "validation fixture migration",
                     "--cross-check-file", cross_check]
        migrated = self.cli(*arguments)
        self.assertIn('"stage":"completed"', migrated.stdout)
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertIsNone(record["migrations"][0]["candidate"])
        self.assertEqual(record["migrations"][0]["confirmed"]["event_count"], 3)

        worktree = self.base / "candidate-worktree"
        subprocess.run(["git", "worktree", "add", "-q", str(worktree), head],
                       cwd=self.repo, check=True)
        (worktree / "product").mkdir()
        (worktree / "product/example.py").write_text("VALUE = 2\n")
        subprocess.run(["git", "add", "product/example.py"],
                       cwd=worktree, check=True)
        staged = subprocess.run(
            ["git", "diff", "--cached", "--binary", "--full-index"],
            cwd=worktree, check=True, capture_output=True).stdout
        self.record_cli_event(state_path, "candidate_received",
                              {"attempt_id": "attempt-1",
                               "paths": ["product/example.py"],
                               "diff_digest": digest(staged),
                               "result_state_digest": digest("result")},
                              "event-4")
        repeated = self.cli(*arguments)
        self.assertIn('"already_migrated":true', repeated.stdout)
        repeated_with_worktree = self.cli(
            *arguments, "--candidate-worktree", str(worktree))
        self.assertIn('"already_migrated":true', repeated_with_worktree.stdout)
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertIsNone(record["migrations"][0]["candidate"])
        self.assertEqual(record["migrations"][0]["confirmed"]["event_count"], 3)
        self.assertEqual(self.read_control_entry()["event_count"], 4)

    def test_completed_migration_rerun_accepts_position_ahead_of_published_state(self):
        # An append that reached the journal before its publication
        # was interrupted leaves the journal ahead of the published
        # state file. The migration replays the journal, so the
        # position it confirms on completion can sit ahead of the
        # published event count. A re-run judges the completed
        # migration at that confirmed position: the position is
        # inside the journal that was actually replayed, so the
        # re-run must report the migration as completed instead of
        # refusing the position as outside the journal.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        published_after_first = Path(state_path).read_bytes()
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        # Recreate the interruption residue: the second event is in
        # the journal, but its publication never landed, so the
        # published state still shows the first position.
        Path(state_path).write_bytes(published_after_first)
        self.remove_control_record()
        cross_check = self.evidence_file("migration-cross-check", {
            "clones_examined": 1, "duplicate_reservation_found": False,
            "unexamined": [], "github_state_checked": True,
            "review_residue_checked": True,
            "notes": "validation fixture cross-check"})
        arguments = ["execution-control-migrate", state_path,
                     "--run-id", "trial-run-1",
                     "--execution-policy", "docs/agent/delegation-policy.json",
                     "--execution-policy-commit", fixture["head"],
                     "--controller-commit", fixture["control"],
                     "--repository-id", str(self.repository_id),
                     "--repository-full-name", "fixture/trial-repo",
                     "--repository-host", "example.invalid",
                     "--basis", "validation fixture migration",
                     "--cross-check-file", cross_check]
        migrated = self.cli(*arguments)
        self.assertIn('"stage":"completed"', migrated.stdout)
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertEqual(record["migrations"][0]["confirmed"]["event_count"], 2)
        repeated = self.cli(*arguments)
        self.assertIn('"already_migrated":true', repeated.stdout)

    def build_two_trial_history(self, stray_unclosed=False):
        """One closed (rejected) trial and one active trial, both
        created while a control record existed, with the record then
        removed and a legacy reservation registry written beside the
        current-execution index, as the pre-redesign code left it.
        Returns the fixture values the migration tests assert on."""
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")

        def acceptance(approval_id, issue_number, source_head):
            record = self.trial_record(source_head=source_head)
            record["trial_approval_id"] = approval_id
            record["work_reference"] = {
                "type": "issue_trial", "issue_number": issue_number,
                "issue_url": f"https://example.invalid/issues/{issue_number}"}
            relative = f"docs/agent/delegated-write-trials/{issue_number}-fixture.json"
            path = self.repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
            return relative

        def init_trial(state_name, run_id, relative, publication, source_head):
            state_path = str(self.base / state_name)
            self.cli("trial-init", state_path, "--run-id", run_id,
                     "--execution-policy", "docs/agent/delegation-policy.json",
                     "--execution-policy-commit", source_head,
                     "--acceptance-record", relative,
                     "--acceptance-publication-commit", publication,
                     "--source-head", source_head)
            return state_path

        def record_event(state_path, run_id, kind, evidence, event_id):
            return self.cli("trial-record", state_path, "--run-id", run_id,
                            "--event-id", event_id, "--event-type", kind,
                            "--evidence-file",
                            self.evidence_file(event_id, evidence))

        old_relative = acceptance("trial-approval-old", 998,
                                  self.git("rev-parse", "HEAD"))
        old_publication = self.commit_all("old acceptance record")
        target_relative = acceptance("trial-approval-1", 999,
                                     self.git("rev-parse", "HEAD"))
        head = self.commit_all("target acceptance record")
        self.register_control()
        old_state = init_trial("old.state", "trial-run-0", old_relative,
                               old_publication, head)
        record_event(old_state, "trial-run-0", "delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial",
                      "basis_digest": ""}, "event-old-1")
        record_event(old_state, "trial-run-0", "delegated_attempt_started",
                     {"attempt_id": "attempt-1"}, "event-old-2")
        record_event(old_state, "trial-run-0", "delegated_worker_finished",
                     {"attempt_id": "attempt-1",
                      "completion_digest": digest("completion")}, "event-old-3")
        record_event(old_state, "trial-run-0", "delegated_attempt_closed",
                     {"outcome": "rejected"}, "event-old-4")
        target_state = init_trial("trial.state", "trial-run-1",
                                  target_relative, head, head)
        self.record_cli_event(target_state, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        old_stored = json.loads(Path(old_state).read_text())
        target_stored = json.loads(Path(target_state).read_text())
        self.remove_control_record()
        reservations = {
            "trial-approval-old": {
                "run_id": "trial-run-0", "state_path": old_state,
                "genesis_digest": old_stored["genesis_digest"],
                "closed": True},
            "trial-approval-1": {
                "run_id": "trial-run-1", "state_path": target_state,
                "genesis_digest": target_stored["genesis_digest"],
                "closed": False},
        }
        if stray_unclosed:
            reservations["trial-approval-stray"] = {
                "run_id": "trial-run-stray",
                "state_path": str(self.base / "stray.state"),
                "genesis_digest": digest("stray"), "closed": False}
        index = STATE_MODULE.necessity_index(self.repo)
        legacy = index.with_name(index.stem + ".trial-reservations.json")
        STATE_MODULE.atomic_write_private_bytes(
            legacy, STATE_MODULE.necessity_bytes(
                {"schema_version": 1, "reservations": reservations}),
            create_new=True)
        cross_check = self.evidence_file("migration-cross-check", {
            "clones_examined": 1, "duplicate_reservation_found": False,
            "unexamined": [], "github_state_checked": True,
            "review_residue_checked": True,
            "notes": "validation fixture cross-check"})
        arguments = ["execution-control-migrate", target_state,
                     "--run-id", "trial-run-1",
                     "--execution-policy", "docs/agent/delegation-policy.json",
                     "--execution-policy-commit", head,
                     "--controller-commit", control,
                     "--repository-id", str(self.repository_id),
                     "--repository-full-name", "fixture/trial-repo",
                     "--repository-host", "example.invalid",
                     "--basis", "validation fixture migration",
                     "--cross-check-file", cross_check]
        return {"arguments": arguments, "old_state": old_state,
                "target_state": target_state, "head": head, "control": control}

    def test_migration_imports_legacy_reservation_history(self):
        # The legacy reservation registry beside the current-execution
        # index is the only record of approvals consumed before the
        # control record existed. Migration must carry that history
        # into the control record — the closed trial's reservation and
        # its confirmed execution entry alike — or the consumed
        # approval becomes reusable once the migrated trial closes.
        fixture = self.build_two_trial_history()
        migrated = self.cli(*fixture["arguments"])
        self.assertIn('"stage":"completed"', migrated.stdout)
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertEqual(set(record["reservations"]),
                         {"trial-approval-old", "trial-approval-1"})
        self.assertTrue(record["reservations"]["trial-approval-old"]["closed"])
        self.assertFalse(record["reservations"]["trial-approval-1"]["closed"])
        imported = record["executions"]["trial-run-0"]
        self.assertEqual(imported["approval_id"], "trial-approval-old")
        self.assertTrue(imported["closed"])
        self.assertEqual(record["current_trial"], "trial-run-1")
        # The imported closed trial still reads through the confirmed
        # path, and its approval stays consumed.
        stored = json.loads(Path(fixture["old_state"]).read_text())
        with chdir(self.repo):
            STATE_MODULE.trial_read_state(
                Path(fixture["old_state"]), stored, root=self.repo)
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_reserve_approval(
                    self.repo, "trial-approval-old", run_id="trial-run-9",
                    state_path=str(self.base / "other.state"),
                    genesis_digest=digest("other"))

    def test_trial_pending_marker_survives_failed_resume(self):
        # While a pending operation is being resumed, its marker in
        # the control record is the only designation under which the
        # retained record file may be read. A failure after the resume
        # resolution — here an evidence file that does not exist —
        # must leave the marker in place, or the retry stops at the
        # replay with the record file held as an unpublished
        # reservation and the operation can never complete.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=self.repo)
        event = STATE_MODULE.trial_new_event(
            state, SimpleNamespace(event_id="event-2", elapsed_seconds=0.0),
            "delegated_attempt_started", "", {"attempt_id": "attempt-1"})
        preview = json.loads(json.dumps(state))
        STATE_MODULE.trial_fold(preview, event)
        with chdir(self.repo):
            record_path, record = STATE_MODULE.control_read_record(self.repo)
            payload_digest = STATE_MODULE.control_write_pending_payload(
                record_path, "trial-run-1", "event-2", STATE_MODULE.necessity_bytes(event))
            record["executions"]["trial-run-1"]["pending_operation"] = {
                "operation_id": "event-2", "kind": "delegated_attempt_started",
                "from_event_count": 1, "expected_event_count": 2,
                "expected_event_chain_digest": preview["event_chain_digest"],
                "payload_digest": payload_digest}
            STATE_MODULE.control_write_record(record_path, record)
        journal = Path(state["journal"]["path"])
        records = journal.with_name(journal.name + ".records")
        index = records / (digest("event-2").removeprefix("sha256:") + ".json")
        STATE_MODULE.atomic_write_private_bytes(
            index, STATE_MODULE.necessity_bytes(event), create_new=True)
        refused = self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                           "--event-id", "event-2",
                           "--event-type", "delegated_attempt_started",
                           "--evidence-file", str(self.base / "missing.json"),
                           check=False)
        self.assertNotEqual(refused.returncode, 0)
        entry = self.read_control_entry()
        self.assertIsNotNone(entry["pending_operation"])
        self.assertEqual(entry["event_count"], 1)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        entry = self.read_control_entry()
        self.assertEqual(entry["event_count"], 2)
        self.assertIsNone(entry["pending_operation"])

    def test_trial_landed_recovery_adopts_same_content_journal(self):
        # An append that landed in the journal but was never confirmed
        # is completed by the recovery path from the replay alone. The
        # confirmation basis is the retained per-event record file
        # matching the saved payload, so a journal replaced by
        # identical bytes at a different inode is adopted: the
        # confirmed position advances and the pending operation
        # clears. A same-content replacement is not distinguished —
        # the specification states this handling for trials.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=self.repo)
        event = STATE_MODULE.trial_new_event(
            state, SimpleNamespace(event_id="event-2", elapsed_seconds=0.0),
            "delegated_attempt_started", "", {"attempt_id": "attempt-1"})
        preview = json.loads(json.dumps(state))
        STATE_MODULE.trial_fold(preview, event)
        with chdir(self.repo):
            record_path, record = STATE_MODULE.control_read_record(self.repo)
            payload_digest = STATE_MODULE.control_write_pending_payload(
                record_path, "trial-run-1", "event-2", STATE_MODULE.necessity_bytes(event))
            record["executions"]["trial-run-1"]["pending_operation"] = {
                "operation_id": "event-2", "kind": "delegated_attempt_started",
                "from_event_count": 1, "expected_event_count": 2,
                "expected_event_chain_digest": preview["event_chain_digest"],
                "payload_digest": payload_digest}
            STATE_MODULE.control_write_record(record_path, record)
            STATE_MODULE.trial_append(Path(state_path), state, event,
                                      root=self.repo)
        journal = Path(state["journal"]["path"])
        data = journal.read_bytes()
        replacement = journal.with_name(journal.name + ".replacement")
        replacement.write_bytes(data)
        os.chmod(replacement, 0o600)
        os.replace(replacement, journal)
        self.assertEqual(journal.read_bytes(), data)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        entry = self.read_control_entry()
        self.assertEqual(entry["event_count"], 2)
        self.assertIsNone(entry["pending_operation"])

    def test_trial_landed_recovery_refuses_different_content(self):
        # An append that landed in the journal but was never confirmed
        # in the control record is resolved only by a retry carrying
        # the pending operation's own content. A retry with different
        # evidence, or with a different target digest, is refused
        # without confirming the recovery: the pending marker stays
        # and the confirmed position does not advance, so the journal
        # keeps the content it actually carries. Only the identical
        # retry completes the recovery.
        fixture = self.start_cli_trial()
        state_path = fixture["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=self.repo)
        event = STATE_MODULE.trial_new_event(
            state, SimpleNamespace(event_id="event-2", elapsed_seconds=0.0),
            "delegated_attempt_started", "", {"attempt_id": "attempt-1"})
        preview = json.loads(json.dumps(state))
        STATE_MODULE.trial_fold(preview, event)
        with chdir(self.repo):
            record_path, record = STATE_MODULE.control_read_record(self.repo)
            payload_digest = STATE_MODULE.control_write_pending_payload(
                record_path, "trial-run-1", "event-2", STATE_MODULE.necessity_bytes(event))
            record["executions"]["trial-run-1"]["pending_operation"] = {
                "operation_id": "event-2", "kind": "delegated_attempt_started",
                "from_event_count": 1, "expected_event_count": 2,
                "expected_event_chain_digest": preview["event_chain_digest"],
                "payload_digest": payload_digest}
            STATE_MODULE.control_write_record(record_path, record)
            STATE_MODULE.trial_append(Path(state_path), state, event,
                                      root=self.repo)
        refused = self.record_cli_event(
            state_path, "delegated_attempt_started",
            {"attempt_id": "attempt-2"}, "event-2", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("different content", refused.stderr)
        entry = self.read_control_entry()
        self.assertIsNotNone(entry["pending_operation"])
        self.assertEqual(entry["event_count"], 1)
        refused = self.cli("trial-record", state_path,
                           "--run-id", "trial-run-1",
                           "--event-id", "event-2",
                           "--event-type", "delegated_attempt_started",
                           "--evidence-file", self.evidence_file(
                               "event-2-target", {"attempt_id": "attempt-1"}),
                           "--target-digest", digest("other"), check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("different content", refused.stderr)
        entry = self.read_control_entry()
        self.assertIsNotNone(entry["pending_operation"])
        self.assertEqual(entry["event_count"], 1)
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        entry = self.read_control_entry()
        self.assertEqual(entry["event_count"], 2)
        self.assertIsNone(entry["pending_operation"])

    def test_prepared_migration_refuses_normal_operations(self):
        # A migration that fails after writing its control record
        # leaves the record at the prepared stage, before the legacy
        # history is imported and the target execution registered.
        # Until the migration completes, normal operations must
        # refuse: the record's empty reservations would otherwise let
        # another execution start and let a consumed legacy approval
        # be reserved again. The migration itself stays resumable.
        fixture = self.build_two_trial_history()
        old_state = Path(fixture["old_state"])
        saved = old_state.read_bytes()
        old_state.unlink()
        refused = self.cli(*fixture["arguments"], check=False)
        self.assertNotEqual(refused.returncode, 0)
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertEqual(record["migrations"][0]["stage"], "prepared")
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_reserve_approval(
                    self.repo, "trial-approval-old", run_id="trial-run-9",
                    state_path=str(self.base / "other.state"),
                    genesis_digest=digest("other"))
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_require_no_active_reservation(
                    root=self.repo)
        old_state.write_bytes(saved)
        os.chmod(old_state, 0o600)
        migrated = self.cli(*fixture["arguments"])
        self.assertIn('"stage":"completed"', migrated.stdout)

    def test_initial_registration_refuses_legacy_trial_history(self):
        # Initial registration creates an empty control record. If
        # the repository still carries a legacy reservation registry,
        # that registry is the only record of trials run before the
        # control record existed: registering over it would discard
        # the consumed approvals and any unclosed trial, so the
        # registration must refuse and leave the repository to the
        # formal migration, which adopts the history.
        self.build_two_trial_history()
        with self.assertRaises(AssertionError) as caught:
            self.register_control()
        self.assertIn("legacy reservation registry", str(caught.exception))
        stem = STATE_MODULE.control_record_stem(
            f"example.invalid/{self.repository_id}")
        self.assertFalse(stem.with_suffix(".json").exists())

    def build_second_clone_legacy_history(self):
        """Two clones of one repository. The second clone ran a
        closed trial and an active trial while it alone was
        registered; the record is then removed and a legacy
        reservation registry is written beside the second clone's
        current-execution index, as the pre-redesign code left it.
        The record is finally created from the first clone, which
        carries no legacy history, so the second clone's history
        stands outside an existing record. Returns the fixture
        values the registration and migration tests assert on."""
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")

        def acceptance(approval_id, issue_number, source_head):
            record = self.trial_record(source_head=source_head)
            record["trial_approval_id"] = approval_id
            record["work_reference"] = {
                "type": "issue_trial", "issue_number": issue_number,
                "issue_url": f"https://example.invalid/issues/{issue_number}"}
            relative = f"docs/agent/delegated-write-trials/{issue_number}-fixture.json"
            path = self.repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
            return relative

        old_relative = acceptance("trial-approval-old", 998,
                                  self.git("rev-parse", "HEAD"))
        old_publication = self.commit_all("old acceptance record")
        target_relative = acceptance("trial-approval-1", 999,
                                     self.git("rev-parse", "HEAD"))
        head = self.commit_all("target acceptance record")
        subprocess.run(["git", "config", "remote.origin.url",
                        "https://example.invalid/fixture/trial-repo.git"],
                       cwd=self.repo, check=True)
        clone = self.base / "clone2"
        subprocess.run(["git", "clone", "-q", str(self.repo), str(clone)],
                       check=True)
        subprocess.run(["git", "config", "remote.origin.url",
                        "https://example.invalid/fixture/trial-repo.git"],
                       cwd=clone, check=True)

        def cli_clone(*arguments, check=True):
            result = subprocess.run(
                [sys.executable, str(STATE_SCRIPT), *arguments], cwd=clone,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if check and result.returncode != 0:
                raise AssertionError(
                    f"trial CLI failed in the second clone: {arguments}: "
                    f"{result.stderr}")
            return result

        def record_event(state_path, run_id, kind, evidence, event_id):
            return cli_clone("trial-record", state_path, "--run-id", run_id,
                             "--event-id", event_id, "--event-type", kind,
                             "--evidence-file",
                             self.evidence_file(event_id, evidence))

        self.register_control(repo=clone)
        old_state = str(self.base / "clone2-old.state")
        cli_clone("trial-init", old_state, "--run-id", "trial-run-0",
                  "--execution-policy", "docs/agent/delegation-policy.json",
                  "--execution-policy-commit", head,
                  "--acceptance-record", old_relative,
                  "--acceptance-publication-commit", old_publication,
                  "--source-head", head)
        record_event(old_state, "trial-run-0", "delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial",
                      "basis_digest": ""}, "event-old-1")
        record_event(old_state, "trial-run-0", "delegated_attempt_started",
                     {"attempt_id": "attempt-1"}, "event-old-2")
        record_event(old_state, "trial-run-0", "delegated_worker_finished",
                     {"attempt_id": "attempt-1",
                      "completion_digest": digest("completion")}, "event-old-3")
        record_event(old_state, "trial-run-0", "delegated_attempt_closed",
                     {"outcome": "rejected"}, "event-old-4")
        target_state = str(self.base / "clone2-trial.state")
        cli_clone("trial-init", target_state, "--run-id", "trial-run-1",
                  "--execution-policy", "docs/agent/delegation-policy.json",
                  "--execution-policy-commit", head,
                  "--acceptance-record", target_relative,
                  "--acceptance-publication-commit", head,
                  "--source-head", head)
        record_event(target_state, "trial-run-1", "delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial",
                      "basis_digest": ""}, "event-1")
        old_stored = json.loads(Path(old_state).read_text())
        target_stored = json.loads(Path(target_state).read_text())
        self.remove_control_record()
        STATE_MODULE.control_pointer_path(clone).unlink(missing_ok=True)
        index = STATE_MODULE.necessity_index(clone)
        legacy = index.with_name(index.stem + ".trial-reservations.json")
        self.addCleanup(legacy.unlink, missing_ok=True)
        self.addCleanup(index.unlink, missing_ok=True)
        STATE_MODULE.atomic_write_private_bytes(
            legacy, STATE_MODULE.necessity_bytes(
                {"schema_version": 1, "reservations": {
                    "trial-approval-old": {
                        "run_id": "trial-run-0", "state_path": old_state,
                        "genesis_digest": old_stored["genesis_digest"],
                        "closed": True},
                    "trial-approval-1": {
                        "run_id": "trial-run-1", "state_path": target_state,
                        "genesis_digest": target_stored["genesis_digest"],
                        "closed": False}}}),
            create_new=True)
        self.register_control()
        cross_check = self.evidence_file("migration-cross-check", {
            "clones_examined": 2, "duplicate_reservation_found": False,
            "unexamined": [], "github_state_checked": True,
            "review_residue_checked": True,
            "notes": "validation fixture cross-check"})
        arguments = ["execution-control-migrate", target_state,
                     "--run-id", "trial-run-1",
                     "--execution-policy", "docs/agent/delegation-policy.json",
                     "--execution-policy-commit", head,
                     "--controller-commit", control,
                     "--repository-id", str(self.repository_id),
                     "--repository-full-name", "fixture/trial-repo",
                     "--repository-host", "example.invalid",
                     "--basis", "validation fixture migration",
                     "--cross-check-file", cross_check]
        return {"arguments": arguments, "clone": clone,
                "old_state": old_state, "target_state": target_state,
                "head": head, "control": control}

    def test_registration_refuses_clone_with_unimported_legacy_history(self):
        # A second clone whose own legacy reservation registry holds
        # trial history the existing control record does not carry
        # must not be added to the record by the dedicated
        # registration: a later start consults the record alone, so
        # registering would discard the consumed approval and the
        # unclosed trial the registry records. The registration
        # refuses, adds no mapping, and leaves the clone to the
        # formal migration.
        fixture = self.build_second_clone_legacy_history()
        clone = fixture["clone"]
        with self.assertRaises(AssertionError) as caught:
            self.register_control(repo=clone)
        self.assertIn("legacy reservation registry", str(caught.exception))
        self.assertIn("does not carry", str(caught.exception))
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        clone_id = STATE_MODULE.necessity_common_identity(clone)
        self.assertNotIn(clone_id, record["clone_identities"])
        self.assertEqual(record["reservations"], {})

    def test_registration_names_closed_only_legacy_history_as_unsupported(self):
        # A second clone whose legacy reservation registry holds
        # only closed trials the existing control record does not
        # carry has no import path at all: closed history is adopted
        # only as part of a formal migration whose target is an
        # unclosed trial, so directing the clone to the migration
        # would name a remedy that cannot accept it. The refusal
        # names the unsupported state, asks for the evidence to be
        # preserved for recovery assessment, and leaves the control
        # record byte-for-byte unchanged. The same exclusion applies
        # when no control record exists yet — an absent record
        # carries no reservations — so initial registration of the
        # same clone refuses with the same diagnostic and creates
        # no record.
        fixture = self.build_second_clone_legacy_history()
        clone = fixture["clone"]
        index = STATE_MODULE.necessity_index(clone)
        legacy = index.with_name(index.stem + ".trial-reservations.json")
        registry = json.loads(legacy.read_text())
        registry["reservations"] = {
            approval_id: entry
            for approval_id, entry in registry["reservations"].items()
            if entry["closed"]}
        STATE_MODULE.atomic_write_private_bytes(
            legacy, STATE_MODULE.necessity_bytes(registry),
            create_new=False)
        stem = STATE_MODULE.control_record_stem(
            f"example.invalid/{self.repository_id}")
        record_file = stem.with_suffix(".json")
        before = record_file.read_bytes()
        with self.assertRaises(AssertionError) as caught:
            self.register_control(repo=clone)
        self.assertIn("only closed trial history", str(caught.exception))
        self.assertIn("cannot be imported", str(caught.exception))
        self.assertIn("recovery assessment", str(caught.exception))
        self.assertNotIn("use the formal migration", str(caught.exception))
        self.assertEqual(record_file.read_bytes(), before)
        self.remove_control_record()
        with self.assertRaises(AssertionError) as caught:
            self.register_control(repo=clone)
        self.assertIn("only closed trial history", str(caught.exception))
        self.assertFalse(record_file.exists())

    def test_migration_registers_clone_and_imports_its_legacy_history(self):
        # The formal migration is the path the registration refusal
        # names: run from the unregistered second clone, it maps the
        # clone into the existing record in the same write that
        # prepares the migration and carries the clone's legacy
        # history into the record — the closed trial's reservation
        # and confirmed execution entry alike — before completing.
        # With the history adopted, the dedicated registration then
        # finds the clone already registered and passes its check.
        fixture = self.build_second_clone_legacy_history()
        clone = fixture["clone"]
        migrated = subprocess.run(
            [sys.executable, str(STATE_SCRIPT), *fixture["arguments"]],
            cwd=clone, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True)
        self.assertEqual(migrated.returncode, 0, migrated.stderr)
        self.assertIn('"stage":"completed"', migrated.stdout)
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        clone_id = STATE_MODULE.necessity_common_identity(clone)
        self.assertIn(clone_id, record["clone_identities"])
        self.assertEqual(set(record["reservations"]),
                         {"trial-approval-old", "trial-approval-1"})
        self.assertTrue(record["reservations"]["trial-approval-old"]["closed"])
        imported = record["executions"]["trial-run-0"]
        self.assertEqual(imported["approval_id"], "trial-approval-old")
        self.assertTrue(imported["closed"])
        self.assertEqual(record["current_trial"], "trial-run-1")
        registered = self.register_control(repo=clone)
        self.assertIn('"already_registered":true', registered.stdout)

    def test_registration_accepts_closure_confirmed_after_migration(self):
        # After the formal migration adopts a clone's legacy history,
        # the migrated trial closes under the control record. The
        # legacy registry is never written again, so its entry for
        # that trial keeps reading open while the record's reservation
        # stands closed. Re-registering the clone must accept that
        # state: the registration comparison binds the reservation's
        # identity — run, state path and genesis — and a closure the
        # record has confirmed carries the legacy entry. The exact
        # comparison this replaces refused the registration
        # permanently, and re-running the migration only reported the
        # completed migration without repairing it.
        fixture = self.build_second_clone_legacy_history()
        clone = fixture["clone"]
        migrated = subprocess.run(
            [sys.executable, str(STATE_SCRIPT), *fixture["arguments"]],
            cwd=clone, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True)
        self.assertEqual(migrated.returncode, 0, migrated.stderr)

        def record_event(kind, evidence, event_id):
            result = subprocess.run(
                [sys.executable, str(STATE_SCRIPT), "trial-record",
                 fixture["target_state"], "--run-id", "trial-run-1",
                 "--event-id", event_id, "--event-type", kind,
                 "--evidence-file", self.evidence_file(event_id, evidence)],
                cwd=clone, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True)
            if result.returncode != 0:
                raise AssertionError(
                    f"trial CLI failed in the second clone: {kind}: "
                    f"{result.stderr}")
            return result

        record_event("delegated_attempt_started",
                     {"attempt_id": "attempt-1"}, "event-close-1")
        record_event("delegated_worker_finished",
                     {"attempt_id": "attempt-1",
                      "completion_digest": digest("completion")},
                     "event-close-2")
        record_event("delegated_attempt_closed",
                     {"outcome": "rejected"}, "event-close-3")
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertTrue(record["reservations"]["trial-approval-1"]["closed"])
        index = STATE_MODULE.necessity_index(clone)
        legacy = json.loads(
            (index.with_name(index.stem + ".trial-reservations.json")
             ).read_text())
        self.assertFalse(
            legacy["reservations"]["trial-approval-1"]["closed"])
        registered = self.register_control(repo=clone)
        self.assertIn('"already_registered":true', registered.stdout)

    def test_migration_refuses_record_bound_to_a_different_repository_name(self):
        # A control record bound to a different repository full name
        # under the same numeric identity is another repository's
        # record. The formal migration must refuse it before mapping
        # the clone or adopting any history, exactly as the dedicated
        # registration refuses it: the numeric identity alone does
        # not establish that the record belongs to the repository the
        # operator names. Before this fix the migration checked only
        # the identity, mapped the foreign clone into that record and
        # completed the migration there; only the final confirmed
        # read stopped, over a record already holding the foreign
        # trial as its active execution.
        fixture = self.build_second_clone_legacy_history()
        clone = fixture["clone"]
        self.remove_control_record()
        subprocess.run(["git", "config", "remote.origin.url",
                        "https://example.invalid/fixture/different-repo.git"],
                       cwd=self.repo, check=True)
        try:
            self.register_control(full_name="fixture/different-repo")
        finally:
            subprocess.run(["git", "config", "remote.origin.url",
                            "https://example.invalid/fixture/trial-repo.git"],
                           cwd=self.repo, check=True)
        refused = subprocess.run(
            [sys.executable, str(STATE_SCRIPT), *fixture["arguments"]],
            cwd=clone, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("different repository binding", refused.stderr)
        stem = STATE_MODULE.control_record_stem(
            f"example.invalid/{self.repository_id}")
        record = STATE_MODULE.control_read_record_file(
            stem.with_suffix(".json"))
        self.assertEqual(record["repository_full_name"],
                         "fixture/different-repo")
        clone_id = STATE_MODULE.necessity_common_identity(clone)
        self.assertNotIn(clone_id, record["clone_identities"])
        self.assertEqual(record["executions"], {})
        self.assertEqual(record["reservations"], {})
        self.assertEqual(record["migrations"], [])

    def test_migration_refuses_record_with_another_active_trial(self):
        # A migration into an existing control record completes by
        # fixing its target as the record's current trial. When the
        # record already holds another unclosed trial, completing
        # would displace it — the simultaneous execution a normal
        # start refuses. The migration must stop before writing
        # anything, leaving the active trial and the record's current
        # trial untouched.
        fixture = self.build_two_trial_history()
        index = STATE_MODULE.necessity_index(self.repo)
        legacy = index.with_name(index.stem + ".trial-reservations.json")
        legacy_bytes = legacy.read_bytes()
        legacy.unlink()
        self.register_control()
        record = self.trial_record(source_head=self.git("rev-parse", "HEAD"))
        record["trial_approval_id"] = "trial-approval-active"
        record["work_reference"] = {
            "type": "issue_trial", "issue_number": 1000,
            "issue_url": "https://example.invalid/issues/1000"}
        relative = "docs/agent/delegated-write-trials/1000-fixture.json"
        active_path = self.repo / relative
        active_path.parent.mkdir(parents=True, exist_ok=True)
        active_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("active acceptance record")
        active_state = str(self.base / "active.state")
        self.cli("trial-init", active_state, "--run-id", "trial-run-active",
                 "--execution-policy", "docs/agent/delegation-policy.json",
                 "--execution-policy-commit", head,
                 "--acceptance-record", relative,
                 "--acceptance-publication-commit", head,
                 "--source-head", head)
        STATE_MODULE.atomic_write_private_bytes(
            legacy, legacy_bytes, create_new=True)
        refused = self.cli(*fixture["arguments"], check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("another unclosed trial", refused.stderr)
        with chdir(self.repo):
            _record_path, record_after = STATE_MODULE.control_read_record(self.repo)
        self.assertEqual(record_after["current_trial"], "trial-run-active")
        self.assertNotIn("trial-run-1", record_after["executions"])
        self.assertEqual(record_after["migrations"], [])

    def test_migration_refuses_schema8_execution_active_in_another_clone(self):
        # The formal migration registers its target as a trial in
        # force, but it never applied the cross-clone exclusion the
        # ordinary start and the pending-start completion apply: a
        # schema 8 execution still active in another registered
        # clone was invisible to it, and the migration completed
        # over that execution. The migration now runs the same
        # shared check under the record lock, before anything is
        # prepared or registered; the refusal leaves no migration
        # behind, and the same migration completes once the other
        # clone's execution is accepted.
        fixture = self.build_two_trial_history()
        clone = self.two_registered_clones()
        state_path = self.base / "clone2-schema8.state"
        self.fabricate_schema8_execution(clone, state_path)
        refused = self.cli(*fixture["arguments"], check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("complete the current parent-direct execution",
                      refused.stderr)
        with chdir(self.repo):
            _record_path, record = STATE_MODULE.control_read_record(self.repo)
        self.assertEqual(record["migrations"], [])
        self.assertNotIn("trial-run-1", record["executions"])
        self.assertIsNone(record["current_trial"])
        self.remove_fabricated_schema8_execution(clone, state_path)
        self.fabricate_schema8_execution(clone, state_path,
                                         state_value="accepted")
        migrated = self.cli(*fixture["arguments"])
        self.assertIn('"stage":"completed"', migrated.stdout)
        entry = self.read_control_entry()
        self.assertEqual(entry["event_count"], 1)

    def test_migration_stops_on_unclosed_legacy_reservation(self):
        # A legacy registry holding another unclosed reservation
        # means another trial is still in force; migration must stop
        # rather than drop or adopt that unknown consumption.
        fixture = self.build_two_trial_history(stray_unclosed=True)
        refused = self.cli(*fixture["arguments"], check=False)
        self.assertNotEqual(refused.returncode, 0)
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.control_read_record(self.repo)

    def test_trial_diagnosis_through_cli_requires_fresh_independent_review(self):
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        policy_commit = self.commit_all("policy v2")
        record = self.trial_record(source_head=policy_commit)
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        self.register_control()
        state_path = str(self.base / "trial.state")
        self.cli("trial-init", state_path, "--run-id", "trial-run-1",
                 "--execution-policy", "docs/agent/delegation-policy.json",
                 "--execution-policy-commit", head,
                 "--acceptance-record", "docs/agent/delegated-write-trials/999-fixture.json",
                 "--acceptance-publication-commit", head, "--source-head", head)
        serial = 0

        def record_event(kind, evidence, *extra, check=True):
            nonlocal serial
            serial += 1
            return self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                            "--event-id", f"event-{serial}", "--event-type", kind,
                            "--evidence-file", self.evidence_file(f"evidence-{serial}", evidence),
                            *extra, check=check)

        record_event("delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""})
        record_event("delegated_attempt_started", {"attempt_id": "attempt-1"})
        record_event("delegated_worker_finished",
                     {"attempt_id": "attempt-1", "completion_digest": digest("completion")})
        product_file = self.repo / "product/example.py"
        product_file.parent.mkdir(parents=True)
        product_file.write_text("VALUE = 2\n")
        accepted_commit = self.commit_all("candidate change")
        candidate_diff = subprocess.run(
            ["git", "diff", "--binary", "--full-index", head, accepted_commit,
             "--", "product/example.py"],
            cwd=self.repo, check=True, capture_output=True).stdout
        candidate_digest = digest(candidate_diff)
        record_event("candidate_received",
                     {"attempt_id": "attempt-1", "paths": ["product/example.py"],
                      "diff_digest": candidate_digest, "result_state_digest": digest("result")})
        receipt_path, manifest_path, review_evidence = self.trial_review_artifacts(
            "trial-run-1", "trial-approval-1", "attempt-1", candidate_digest)
        record_event("parent_review", review_evidence,
                     "--review-receipt", receipt_path,
                     "--review-resource-manifest", manifest_path)
        handoff_evidence = {"handoff_id": "handoff-1", "runner": "vps-fixture",
                            "diff_digest": candidate_digest, "base_head": head,
                            "preflight_passed": True,
                            "commands": [{"command": "focused-check", "exit_code": 0,
                                          "output_digest": digest("focused-check")},
                                         {"command": "authoritative-check", "exit_code": 1,
                                          "output_digest": digest("authoritative-check")}],
                            "failure_classification": "content",
                            "attestation_digest": digest("attestation")}
        attestation_path = self.trial_handoff_attestation(
            "trial-run-1", "trial-approval-1", handoff_evidence)
        record_event("validation_handoff_recorded", handoff_evidence,
                     "--handoff-attestation", attestation_path)
        stored = json.loads(Path(state_path).read_text())
        self.assertTrue(stored["current_work"]["diagnosis_hold"])
        diagnosis = {"handoff_digest": stored["current_work"]["validation_handoff"]["event_digest"],
                     "receipt_digest": digest("declared-diagnosis"),
                     "basis_receipt_digest": review_evidence["receipt_digest"],
                     "reproduction_digest": digest("reproduction"),
                     "diagnosis_result": "confirmed", "classification": "repair_required",
                     "invariant_affected": True}
        # Declared digests alone no longer record a diagnosis: without
        # the actual receipt and manifest of a fresh independent
        # review the operation is refused.
        missing = record_event("failure_diagnosis", diagnosis, check=False)
        self.assertNotEqual(missing.returncode, 0)
        # The pre-failure parent review's own receipt is not a fresh
        # independent diagnosis.
        reused = record_event(
            "failure_diagnosis",
            dict(diagnosis, receipt_digest=review_evidence["receipt_digest"]),
            "--review-receipt", receipt_path,
            "--review-resource-manifest", manifest_path, check=False)
        self.assertNotEqual(reused.returncode, 0)
        # A fresh review whose receipt digest the evidence does not
        # reproduce is refused as well.
        diag_receipt, diag_manifest, diag_evidence = self.trial_review_artifacts(
            "trial-run-1", "trial-approval-1", "attempt-1", candidate_digest,
            session="trial-diagnosis-session", label="trial-run-1-diagnosis",
            diagnosis=(diagnosis["handoff_digest"], review_evidence["receipt_digest"]))
        forged = record_event("failure_diagnosis", diagnosis,
                              "--review-receipt", diag_receipt,
                              "--review-resource-manifest", diag_manifest, check=False)
        self.assertNotEqual(forged.returncode, 0)
        # The fresh independent review's actual artifacts, with the
        # evidence carrying the receipt's own canonical digest,
        # release the hold into the correction path.
        record_event("failure_diagnosis",
                     dict(diagnosis, receipt_digest=diag_evidence["receipt_digest"]),
                     "--review-receipt", diag_receipt,
                     "--review-resource-manifest", diag_manifest)
        stored = json.loads(Path(state_path).read_text())
        self.assertFalse(stored["current_work"]["diagnosis_hold"])
        self.assertEqual(stored["current_work"]["diagnosis_outcome"], "repair_required")

    def test_trial_diagnosis_through_cli_refuses_pre_validation_review_receipt(self):
        # An ordinary review collected before validation — its
        # receipt and manifest are genuine, but its packet binds only
        # the plain review purpose — cannot record a diagnosis after
        # the content failure, even though the receipt was never
        # recorded as a parent review. Only a receipt whose packet
        # binds the diagnosis purpose, the failed handoff and the
        # basis receipt releases the hold.
        fixture = self.start_cli_trial()
        state_path, head = fixture["state_path"], fixture["head"]
        candidate_digest = digest("diff-attempt-1")
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "event-1")
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "event-2")
        self.record_cli_event(state_path, "delegated_worker_finished",
                              {"attempt_id": "attempt-1",
                               "completion_digest": digest("completion")}, "event-3")
        self.record_cli_event(state_path, "candidate_received",
                              {"attempt_id": "attempt-1",
                               "paths": ["product/example.py"],
                               "diff_digest": candidate_digest,
                               "result_state_digest": digest("result")}, "event-4")
        # Collected before validation, for the ordinary review
        # purpose, and never recorded as a parent review.
        plain_receipt, plain_manifest, plain_evidence = self.trial_review_artifacts(
            "trial-run-1", "trial-approval-1", "attempt-1", candidate_digest,
            session="trial-pre-validation-session", label="trial-run-1-pre-validation")
        handoff_evidence = {"handoff_id": "handoff-1", "runner": "vps-fixture",
                            "diff_digest": candidate_digest, "base_head": head,
                            "preflight_passed": True,
                            "commands": [{"command": "focused-check", "exit_code": 0,
                                          "output_digest": digest("focused-check")},
                                         {"command": "authoritative-check", "exit_code": 1,
                                          "output_digest": digest("authoritative-check")}],
                            "failure_classification": "content",
                            "attestation_digest": digest("attestation")}
        attestation_path = self.trial_handoff_attestation(
            "trial-run-1", "trial-approval-1", handoff_evidence)
        self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                 "--event-id", "event-5", "--event-type", "validation_handoff_recorded",
                 "--evidence-file", self.evidence_file("evidence-5", handoff_evidence),
                 "--handoff-attestation", attestation_path)
        stored = json.loads(Path(state_path).read_text())
        self.assertTrue(stored["current_work"]["diagnosis_hold"])
        handoff_digest = stored["current_work"]["validation_handoff"]["event_digest"]
        diagnosis = {"handoff_digest": handoff_digest,
                     "receipt_digest": plain_evidence["receipt_digest"],
                     "basis_receipt_digest": "",
                     "reproduction_digest": digest("reproduction"),
                     "diagnosis_result": "confirmed", "classification": "repair_required",
                     "invariant_affected": True}
        refused = self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                           "--event-id", "event-6", "--event-type", "failure_diagnosis",
                           "--evidence-file", self.evidence_file("evidence-6", diagnosis),
                           "--review-receipt", plain_receipt,
                           "--review-resource-manifest", plain_manifest, check=False)
        self.assertNotEqual(refused.returncode, 0)
        stored = json.loads(Path(state_path).read_text())
        self.assertTrue(stored["current_work"]["diagnosis_hold"])
        self.assertIsNone(stored["current_work"]["diagnosis"])
        # A diagnosis-bound packet naming a different basis is
        # refused as well: the binding must be the one the folded
        # state records (here the empty basis, because no review or
        # diagnosis is recorded yet).
        wrong_receipt, wrong_manifest, wrong_evidence = self.trial_review_artifacts(
            "trial-run-1", "trial-approval-1", "attempt-1", candidate_digest,
            session="trial-wrong-basis-session", label="trial-run-1-wrong-basis",
            diagnosis=(handoff_digest, digest("not-the-basis")))
        refused = self.cli(
            "trial-record", state_path, "--run-id", "trial-run-1",
            "--event-id", "event-7", "--event-type", "failure_diagnosis",
            "--evidence-file", self.evidence_file(
                "evidence-7", dict(diagnosis,
                                   receipt_digest=wrong_evidence["receipt_digest"],
                                   basis_receipt_digest=digest("not-the-basis"))),
            "--review-receipt", wrong_receipt,
            "--review-resource-manifest", wrong_manifest, check=False)
        self.assertNotEqual(refused.returncode, 0)
        # The diagnosis-bound receipt for this exact failure records
        # the diagnosis and releases the hold, and the recorded
        # evidence carries the basis digest the packet bound.
        diag_receipt, diag_manifest, diag_evidence = self.trial_review_artifacts(
            "trial-run-1", "trial-approval-1", "attempt-1", candidate_digest,
            session="trial-diagnosis-session", label="trial-run-1-diagnosis",
            diagnosis=(handoff_digest, ""))
        self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                 "--event-id", "event-8", "--event-type", "failure_diagnosis",
                 "--evidence-file", self.evidence_file(
                     "evidence-8", dict(diagnosis,
                                        receipt_digest=diag_evidence["receipt_digest"])),
                 "--review-receipt", diag_receipt,
                 "--review-resource-manifest", diag_manifest)
        stored = json.loads(Path(state_path).read_text())
        self.assertFalse(stored["current_work"]["diagnosis_hold"])
        self.assertEqual(stored["current_work"]["diagnosis_outcome"], "repair_required")
        self.assertEqual(
            "", stored["current_work"]["diagnosis"]["evidence"]["basis_receipt_digest"])

    def test_trial_acceptance_refuses_rename_from_outside_candidate_paths(self):
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        self.commit_all("policy v2")
        protected = self.repo / "scripts/mandatory-check.py"
        protected.parent.mkdir(parents=True, exist_ok=True)
        protected.write_text("# protected check\n")
        protected_head = self.commit_all("protected script")
        record = self.trial_record(source_head=protected_head)
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        self.register_control()
        state_path = str(self.base / "trial-rename.state")
        self.cli("trial-init", state_path, "--run-id", "trial-run-1",
                 "--execution-policy", "docs/agent/delegation-policy.json",
                 "--execution-policy-commit", head,
                 "--acceptance-record", "docs/agent/delegated-write-trials/999-fixture.json",
                 "--acceptance-publication-commit", head, "--source-head", head)
        serial = 0

        def record_event(kind, evidence, *extra):
            nonlocal serial
            serial += 1
            return self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                            "--event-id", f"event-{serial}", "--event-type", kind,
                            "--evidence-file", self.evidence_file(f"evidence-rename-{serial}", evidence),
                            *extra, check=False)

        self.assertEqual(record_event(
            "delegated_attempt_reserved",
            {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""}).returncode, 0)
        self.assertEqual(record_event(
            "delegated_attempt_started", {"attempt_id": "attempt-1"}).returncode, 0)
        self.assertEqual(record_event(
            "delegated_worker_finished",
            {"attempt_id": "attempt-1", "completion_digest": digest("completion")}).returncode, 0)
        # The candidate commit renames the protected script into the
        # one candidate path: with rename detection the inventory
        # names only the destination, so the out-of-scope source
        # deletion used to escape both the scope comparison and the
        # destination-scoped digest comparison.
        destination = self.repo / "product/example.py"
        destination.parent.mkdir(parents=True)
        subprocess.run(["git", "mv", "scripts/mandatory-check.py", "product/example.py"],
                       cwd=self.repo, check=True)
        accepted_commit = self.commit_all("rename candidate")
        candidate_diff = subprocess.run(
            ["git", "diff", "--binary", "--full-index", head, accepted_commit,
             "--", "product/example.py"],
            cwd=self.repo, check=True, capture_output=True).stdout
        candidate_digest = digest(candidate_diff)
        self.assertEqual(record_event(
            "candidate_received",
            {"attempt_id": "attempt-1", "paths": ["product/example.py"],
             "diff_digest": candidate_digest,
             "result_state_digest": digest("result")}).returncode, 0)
        receipt_path, manifest_path, review_evidence = self.trial_review_artifacts(
            "trial-run-1", "trial-approval-1", "attempt-1", candidate_digest)
        serial += 1
        reviewed = self.cli("trial-record", state_path, "--run-id", "trial-run-1",
                            "--event-id", f"event-{serial}", "--event-type", "parent_review",
                            "--evidence-file", self.evidence_file(
                                f"evidence-rename-{serial}", review_evidence),
                            "--review-receipt", receipt_path,
                            "--review-resource-manifest", manifest_path, check=False)
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        rename_handoff = {"handoff_id": "handoff-1", "runner": "vps-fixture",
                          "diff_digest": candidate_digest, "base_head": head,
                          "preflight_passed": True,
                          "commands": [{"command": name, "exit_code": 0,
                                        "output_digest": digest(name)}
                                       for name in ("focused-check", "authoritative-check")],
                          "failure_classification": "none",
                          "attestation_digest": digest("attestation")}
        rename_attestation = self.trial_handoff_attestation(
            "trial-run-1", "trial-approval-1", rename_handoff)
        self.assertEqual(record_event(
            "validation_handoff_recorded", rename_handoff,
            "--handoff-attestation", rename_attestation).returncode, 0)
        self.assertEqual(record_event(
            "candidate_ready_to_apply", {"diff_digest": candidate_digest}).returncode, 0)
        self.assertEqual(record_event(
            "delegated_attempt_closed", {"outcome": "applied"}).returncode, 0)
        refused = record_event("implementation_accepted", {"commit": accepted_commit})
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("paths differ", refused.stderr)

    def test_trial_authority_classifier_and_fixed_scope_digest(self):
        for path in ("scripts/mandatory-check.py", "tests/smoke.sh",
                     "docs/agent/SPEC_EXECUTION_STATE.md", ".github/workflows/ci.yml",
                     "template/docs/agent/policy.md", "pyproject.toml",
                     "src/test_widget.py", "src/widget.config.ts", "AGENTS.md"):
            self.assertTrue(STATE_MODULE.trial_authority_classified(path), path)
        for path in ("product/example.py", "src/widget.py", "evals/experiments/x.json",
                     "tools/helper.py",
                     "evals/cases/coding-core-dev/small-fix/repository/new_helper.py"):
            self.assertFalse(STATE_MODULE.trial_authority_classified(path), path)
        # The fixed-scope digest binds the classification's definition
        # itself: it is stable across calls and trees, and it is the
        # digest a trial genesis records for the authority range.
        fixed = STATE_MODULE.trial_authority_fixed_scope_digest()
        self.assertEqual(fixed, STATE_MODULE.trial_authority_fixed_scope_digest())
        state = self.make_trial_state()
        self.assertEqual(state["trial"]["validation_authority_floor_digest"], fixed)

    def write_directory_validation_fixture(self):
        # Mandatory validation reaches a whole directory: smoke runs
        # the lint script, the lint script runs the agent-eval test,
        # and that test enumerates the fixture repository directory.
        smoke = self.repo / "tests/smoke.sh"
        smoke.parent.mkdir(parents=True, exist_ok=True)
        smoke.write_text("#!/bin/sh\npython3 \"$root/scripts/lint-project-workflow.sh\"\n")
        lint = self.repo / "scripts/lint-project-workflow.sh"
        lint.parent.mkdir(parents=True, exist_ok=True)
        lint.write_text("#!/bin/sh\npython3 \"$root/tests/test-agent-eval.py\"\n")
        agent_eval = self.repo / "tests/test-agent-eval.py"
        agent_eval.write_text(
            "FIXTURE = \"evals/cases/coding-core-dev/small-fix/repository\"\n")
        original = self.repo / "evals/cases/coding-core-dev/small-fix/repository/original.py"
        original.parent.mkdir(parents=True, exist_ok=True)
        original.write_text("VALUE = 1\n")
        sibling = self.repo / "evals/cases/coding-core-dev/small-fix/case.json"
        sibling.write_text("{}\n")

    def test_trial_init_admits_write_scope_under_reached_directory(self):
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        policy_commit = self.commit_all("policy v2")
        self.write_directory_validation_fixture()
        self.commit_all("mandatory validation directory fixture")
        # The write scope names a new file beneath the directory
        # mandatory validation enumerates. No selector classifies it
        # and the declared scope does not name it, so under the fixed
        # classification the path sits outside the protected range and
        # admission accepts it: no reachability scan widens the range.
        record = self.trial_record(source_head=policy_commit)
        record["write_scope"] = [
            "evals/cases/coding-core-dev/small-fix/repository/new_helper.py"]
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True, exist_ok=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record with directory write scope")
        self.register_control()
        admitted = self.cli("trial-init", str(self.base / "trial-a.state"),
                            "--run-id", "trial-run-a",
                            "--execution-policy", "docs/agent/delegation-policy.json",
                            "--execution-policy-commit", head,
                            "--acceptance-record",
                            "docs/agent/delegated-write-trials/999-fixture.json",
                            "--acceptance-publication-commit", head, "--source-head", head,
                            check=False)
        self.assertEqual(admitted.returncode, 0, admitted.stderr)

    def test_trial_candidate_admits_path_under_reached_directory(self):
        # A candidate that adds a file beneath a directory mandatory
        # validation enumerates is received when the path sits inside
        # the admitted write scope: the candidate check applies the
        # fixed classification and the declared scope, nothing wider.
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        policy_commit = self.commit_all("policy v2")
        self.write_directory_validation_fixture()
        self.commit_all("mandatory validation directory fixture")
        new_path = "evals/cases/coding-core-dev/small-fix/repository/new_helper.py"
        record = self.trial_record(source_head=policy_commit)
        record["write_scope"] = [new_path, "product/example.py"]
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True, exist_ok=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        arguments = SimpleNamespace(
            state=str(self.base / "trial.state"), run_id="trial-run-1",
            execution_policy="docs/agent/delegation-policy.json",
            execution_policy_commit=head,
            acceptance_record="docs/agent/delegated-write-trials/999-fixture.json",
            acceptance_publication_commit=head, source_head=head)
        self.register_control()
        with chdir(self.repo):
            STATE_MODULE.trial_init(arguments, root=self.repo)

        def operate(kind, evidence, event_id):
            call = SimpleNamespace(
                state=arguments.state, run_id="trial-run-1", event_id=event_id,
                event_type=kind, evidence_file=self.evidence_file(event_id, evidence),
                target_digest="", elapsed_seconds=0.0,
                review_receipt=None, review_resource_manifest=None)
            with chdir(self.repo):
                STATE_MODULE.trial_operation(call, root=self.repo)

        operate("delegated_attempt_reserved",
                {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""}, "op-1")
        operate("delegated_attempt_started", {"attempt_id": "attempt-1"}, "op-2")
        operate("delegated_worker_finished",
                {"attempt_id": "attempt-1", "completion_digest": digest("completion")}, "op-3")
        operate("candidate_received",
                {"attempt_id": "attempt-1", "paths": [new_path],
                 "diff_digest": digest("diff"), "result_state_digest": digest("result")},
                "op-4")
        stored = json.loads(Path(arguments.state).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(arguments.state), stored, root=self.repo)
        self.assertEqual(state["current_work"]["candidate"]["paths"], [new_path])

    def test_trial_init_refuses_write_scope_touching_authority(self):
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        policy_commit = self.commit_all("policy v2")
        smoke = self.repo / "tests/smoke.sh"
        smoke.parent.mkdir(parents=True)
        smoke.write_text("#!/bin/sh\npython3 \"$root/tools/helper.py\"\n")
        helper = self.repo / "tools/helper.py"
        helper.parent.mkdir(parents=True)
        helper.write_text("# helper\n")
        self.commit_all("mandatory validation fixture")
        # The reviewer's reproduction: the candidate path is a
        # validation script the declared scope omits. Admission refuses
        # it through the common selector classification.
        record = self.trial_record(source_head=policy_commit)
        record["write_scope"] = ["scripts/mandatory-check.py"]
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record with authority write scope")
        self.register_control()
        refused = self.cli("trial-init", str(self.base / "trial-a.state"),
                           "--run-id", "trial-run-a",
                           "--execution-policy", "docs/agent/delegation-policy.json",
                           "--execution-policy-commit", head,
                           "--acceptance-record",
                           "docs/agent/delegated-write-trials/999-fixture.json",
                           "--acceptance-publication-commit", head, "--source-head", head,
                           check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("validation-authority", refused.stderr)
        # A write scope path outside every selector prefix and outside
        # the declared scope is admitted even when the mandatory
        # validation reaches it: the fixed classification is the whole
        # rule-derived range, and no reachability scan widens it.
        record = self.trial_record(source_head=policy_commit)
        record["trial_approval_id"] = "trial-approval-2"
        record["work_reference"] = {"type": "issue_trial", "issue_number": 1000,
                                    "issue_url": "https://example.invalid/issues/1000"}
        record["write_scope"] = ["tools/helper.py"]
        record_path = self.repo / "docs/agent/delegated-write-trials/1000-fixture.json"
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record with reachable write scope")
        admitted = self.cli("trial-init", str(self.base / "trial-b.state"),
                            "--run-id", "trial-run-b",
                            "--execution-policy", "docs/agent/delegation-policy.json",
                            "--execution-policy-commit", head,
                            "--acceptance-record",
                            "docs/agent/delegated-write-trials/1000-fixture.json",
                            "--acceptance-publication-commit", head, "--source-head", head,
                            check=False)
        self.assertEqual(admitted.returncode, 0, admitted.stderr)

    def test_trial_candidate_refuses_authority_path_beyond_declared_scope(self):
        # A state admitted with the classification patched out (to
        # simulate an admission that never applied it) still cannot
        # receive a candidate whose path the common rules protect but
        # the declared scope omits: the candidate check applies the
        # adopted rules itself.
        self.install_control()
        control = self.commit_all("control")
        self.write_policy(self.policy_v2(control))
        policy_commit = self.commit_all("policy v2")
        record = self.trial_record(source_head=policy_commit)
        record["write_scope"] = ["product/example.py", "scripts/mandatory-check.py"]
        record_path = self.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("acceptance record")
        arguments = SimpleNamespace(
            state=str(self.base / "trial.state"), run_id="trial-run-1",
            execution_policy="docs/agent/delegation-policy.json",
            execution_policy_commit=head,
            acceptance_record="docs/agent/delegated-write-trials/999-fixture.json",
            acceptance_publication_commit=head, source_head=head)
        self.register_control()
        with mock.patch.object(STATE_MODULE, "trial_authority_classified",
                               return_value=False):
            with chdir(self.repo):
                STATE_MODULE.trial_init(arguments, root=self.repo)

        def operate(kind, evidence, event_id):
            call = SimpleNamespace(
                state=arguments.state, run_id="trial-run-1", event_id=event_id,
                event_type=kind, evidence_file=self.evidence_file(event_id, evidence),
                target_digest="", elapsed_seconds=0.0,
                review_receipt=None, review_resource_manifest=None)
            with chdir(self.repo):
                STATE_MODULE.trial_operation(call, root=self.repo)

        operate("delegated_attempt_reserved",
                {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""}, "op-1")
        operate("delegated_attempt_started", {"attempt_id": "attempt-1"}, "op-2")
        operate("delegated_worker_finished",
                {"attempt_id": "attempt-1", "completion_digest": digest("completion")}, "op-3")
        with self.assertRaises(STATE_MODULE.StateError) as caught:
            operate("candidate_received",
                    {"attempt_id": "attempt-1", "paths": ["scripts/mandatory-check.py"],
                     "diff_digest": digest("diff"), "result_state_digest": digest("result")},
                    "op-4")
        self.assertIn("validation-authority", str(caught.exception))
        # Reservation recovery refuses a trial with no recorded
        # terminal outcome.
        recover = SimpleNamespace(state=arguments.state, run_id="trial-run-1")
        with chdir(self.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.trial_recover_reservation(recover, root=self.repo)

    def test_trial_handoff_refuses_attestation_for_a_different_candidate(self):
        # Stage 2, item 9, trial side: a handoff whose attestation
        # honestly reports validation of a different diff than the
        # received candidate's is refused. The attestation must bind
        # the current candidate, so validation performed on another
        # target records nothing for this one.
        info = self.start_cli_trial()
        state_path = info["state_path"]
        self.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "mismatch-event-1")
        self.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "mismatch-event-2")
        self.record_cli_event(state_path, "delegated_worker_finished",
                              {"attempt_id": "attempt-1",
                               "completion_digest": digest("completion")},
                              "mismatch-event-3")
        candidate_digest = digest("candidate-diff")
        self.record_cli_event(state_path, "candidate_received",
                              {"attempt_id": "attempt-1",
                               "paths": ["product/example.py"],
                               "diff_digest": candidate_digest,
                               "result_state_digest": digest("result")},
                              "mismatch-event-4")
        receipt_path, manifest_path, review_evidence = (
            self.trial_review_artifacts(
                "trial-run-1", "trial-approval-1", "attempt-1",
                candidate_digest))
        reviewed = self.cli(
            "trial-record", state_path, "--run-id", "trial-run-1",
            "--event-id", "mismatch-event-5", "--event-type", "parent_review",
            "--evidence-file",
            self.evidence_file("mismatch-event-5", review_evidence),
            "--review-receipt", receipt_path,
            "--review-resource-manifest", manifest_path, check=False)
        self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
        other_handoff = {
            "handoff_id": "handoff-1", "runner": "vps-fixture",
            "diff_digest": digest("other-diff"), "base_head": info["head"],
            "preflight_passed": True,
            "commands": [{"command": name, "exit_code": 0,
                          "output_digest": digest(name)}
                         for name in ("focused-check", "authoritative-check")],
            "failure_classification": "none",
            "attestation_digest": digest("attestation")}
        attestation_path = self.trial_handoff_attestation(
            "trial-run-1", "trial-approval-1", other_handoff)
        refused = self.cli(
            "trial-record", state_path, "--run-id", "trial-run-1",
            "--event-id", "mismatch-event-6",
            "--event-type", "validation_handoff_recorded",
            "--evidence-file",
            self.evidence_file("mismatch-event-6", other_handoff),
            "--handoff-attestation", attestation_path, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("does not bind the current candidate", refused.stderr)
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=self.repo)
        self.assertIsNone(state["current_work"]["validation_handoff"])


class StandingDelegatedWriteTest(unittest.TestCase):
    """Schema 10 (standing delegated write) coverage: the acceptance
    record's shape and admitted ranges, the start-right reservation in
    the shared execution control record, and the lifecycle from start
    to acceptance, exercised through the CLI the way an operator runs
    it. The fixture mirrors DelegatedWriteTrialTest's repository."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="standing-fixture-"))
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        # Each test registers its fixture repository under its own
        # numeric repository identity, so the shared control directory
        # never mixes two tests' records; the record and lock files
        # are removed again when the test ends.
        self.repository_id = 2_000_000_000 + zlib.crc32(str(self.base).encode("utf-8")) % 100_000_000
        for candidate_id in (self.repository_id, self.repository_id + 1):
            stem = STATE_MODULE.control_record_stem(f"example.invalid/{candidate_id}")
            self.addCleanup(stem.with_suffix(".json").unlink, missing_ok=True)
            self.addCleanup(stem.with_suffix(".lock").unlink, missing_ok=True)
            self.addCleanup(shutil.rmtree,
                            STATE_MODULE.control_history_directory(stem),
                            ignore_errors=True)

            def remove_payloads(stem=stem):
                for payload in STATE_MODULE.control_directory().glob(
                        stem.name + ".pending-*"):
                    payload.unlink(missing_ok=True)
            self.addCleanup(remove_payloads)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        for arguments in (["init", "-q"], ["config", "user.email", "standing@example.invalid"],
                          ["config", "user.name", "Standing Fixture"],
                          ["config", "commit.gpgsign", "false"]):
            subprocess.run(["git", *arguments], cwd=self.repo, check=True)
        self.policy_file = self.repo / "docs/agent/delegation-policy.json"
        self.policy_file.parent.mkdir(parents=True)

    def git(self, *arguments):
        return subprocess.run(["git", *arguments], cwd=self.repo, check=True,
                              stdout=subprocess.PIPE, text=True).stdout.strip()

    def commit_all(self, message):
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", message], cwd=self.repo, check=True)
        return self.git("rev-parse", "HEAD")

    def write_policy(self, policy):
        self.policy_file.write_text(json.dumps(policy, indent=2, sort_keys=True) + "\n")

    def policy_v2(self, adoption_commit):
        value = json.loads((ROOT / "template/docs/agent/delegation-policy.json.jinja").read_text())
        value.update(owner_instruction="Standing fixture instruction.",
                     owner_source="offline fixture; not operational adoption",
                     controller_adoption_commit=adoption_commit)
        value["schema_version"] = 2
        value["policy_version"] = "necessity-2"
        value["write_delegation"] = json.loads(json.dumps(STATE_MODULE.NECESSITY_WRITE_DELEGATION))
        return value

    def policy_v3(self, adoption_commit):
        policy = self.policy_v2(adoption_commit)
        policy["schema_version"] = 3
        policy["policy_version"] = "necessity-3"
        policy["execution_mode"] = STATE_MODULE.STANDING_EXECUTION_MODE
        policy["write_delegation"] = json.loads(
            json.dumps(STATE_MODULE.NECESSITY_WRITE_DELEGATION_STANDING))
        return policy

    def install_control(self):
        for relative, physical in STATE_MODULE.necessity_control_paths(self.repo):
            destination = self.repo / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative if relative.endswith("spec-index.yaml") else physical,
                         destination)

    def register_control(self, repo=None):
        result = subprocess.run(
            [sys.executable, str(STATE_SCRIPT), "execution-control-init",
             "--repository-id", str(self.repository_id),
             "--repository-full-name", "fixture/standing-repo",
             "--repository-host", "example.invalid",
             "--basis", "validation fixture registration"],
            cwd=self.repo if repo is None else repo,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            raise AssertionError(f"control registration failed: {result.stderr}")
        return result

    def cli(self, *arguments, check=True, repo=None):
        result = subprocess.run([sys.executable, str(STATE_SCRIPT), *arguments],
                                cwd=self.repo if repo is None else repo,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
        if check and result.returncode != 0:
            raise AssertionError(f"standing CLI failed: {arguments}: {result.stderr}")
        return result

    def evidence_file(self, name, value):
        path = self.base / f"{name}.json"
        path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
        path.chmod(0o600)
        return str(path)

    def standing_record(self, *, number=999, task_id="issue-999-fixture",
                        source_head, policy_digest, **overrides):
        authority_scope = ["scripts/lint-project-workflow.sh", "tests/smoke.sh"]
        record = {
            "work_reference": {
                "type": "issue",
                "issue_number": number,
                "issue_url": f"https://example.invalid/issues/{number}",
            },
            "task_id": task_id,
            "task_revision_digest": digest(f"task-revision-{task_id}"),
            "specification": "Implement the fixture change.",
            "decision_basis": "Stage 1 design section 5.3.",
            "source_head": source_head,
            "write_scope": ["product/example.py"],
            "acceptance": "The fixture check passes.",
            "validation": {"focused": ["focused-check"],
                           "authoritative": ["authoritative-check"]},
            "validation_authority": {
                "rule_id": "mandatory-validation-fixed-scope-v1",
                "scope": authority_scope,
                "scope_digest": canonical_digest(
                    {"rule_id": "mandatory-validation-fixed-scope-v1",
                     "scope": authority_scope}),
            },
            "policy_identity": {
                "policy_version": "necessity-3",
                "policy_digest": policy_digest,
            },
            "owner_decisions": [],
            "risk": "low",
            "ambiguity": "low",
            "tier": 1,
            "backend": "codex",
            "profile": "scoped_worker",
            "profile_config_digest": digest("profile-config"),
            "validation_route": "vps_handoff",
            "candidate_attempts": {"initial": 1, "correction": 1},
        }
        record.update(overrides)
        return record

    def standing_review_artifacts(self, run_id, attempt_id, candidate_diff_digest):
        helper = PlanExecutionStateTest()
        helper.repo = self.repo
        packet = {"run_id": run_id, "attempt_id": attempt_id,
                  "candidate_diff_digest": candidate_diff_digest,
                  "reviewer_session_digest": digest("standing-review-session")}
        packet_digest = canonical_digest(packet)
        manifest = helper.resource_manifest(
            run_id, session="standing-review-session",
            review_packet_digest=packet_digest,
            final_message=verdict_message())
        resources = json.loads(manifest.read_text())["resource_observations"]
        receipt = {"schema_version": 1, **packet, "packet_digest": packet_digest,
                   "inheritance_evidence_digest": resources["evidence_digests"]["codex_hooks"],
                   "inherited_turns": 0}
        evidence = {"receipt_digest": canonical_digest(receipt),
                    "manifest_digest": STATE_MODULE.review_route_manifest_digest(manifest),
                    "finding_severities": []}
        return (self.evidence_file("standing-review-receipt", receipt),
                str(manifest), evidence)

    def standing_handoff_attestation(self, run_id, evidence):
        attestation = {"schema_version": 1, "run_id": run_id,
                       "handoff_id": evidence["handoff_id"],
                       "runner": evidence["runner"],
                       "candidate_diff_digest": evidence["diff_digest"],
                       "base_head": evidence["base_head"],
                       "preflight_passed": evidence["preflight_passed"],
                       "commands": evidence["commands"],
                       "failure_classification": evidence["failure_classification"]}
        evidence["attestation_digest"] = canonical_digest(attestation)
        return self.evidence_file(
            f"standing-handoff-attestation-{evidence['handoff_id']}", attestation)

    def test_standing_acceptance_validation(self):
        record = self.standing_record(source_head="a" * 40,
                                      policy_digest=digest("policy"))
        self.assertEqual(STATE_MODULE.validate_standing_acceptance(record), record)
        refused = [
            ("risk", "high"), ("ambiguity", "high"), ("tier", 2),
            ("profile", "unbounded_worker"), ("validation_route", "local"),
            ("backend", ""),
        ]
        for key, value in refused:
            candidate = json.loads(json.dumps(record))
            candidate[key] = value
            with self.assertRaises(STATE_MODULE.StateError, msg=key):
                STATE_MODULE.validate_standing_acceptance(candidate)
        candidate = json.loads(json.dumps(record))
        candidate["policy_identity"]["policy_version"] = "necessity-2"
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.validate_standing_acceptance(candidate)
        candidate = json.loads(json.dumps(record))
        candidate["owner_decisions"] = [
            {"kind": "unknown_kind", "status": "decided", "note": "n"}]
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.validate_standing_acceptance(candidate)
        candidate = json.loads(json.dumps(record))
        candidate["owner_decisions"] = [
            {"kind": "release", "status": "decided", "note": "n"},
            {"kind": "release", "status": "decided", "note": "n"}]
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.validate_standing_acceptance(candidate)
        candidate = json.loads(json.dumps(record))
        candidate["candidate_attempts"] = {"initial": 2, "correction": 1}
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.validate_standing_acceptance(candidate)
        # The start right is a pure function of the task identity and
        # its revision digest: the same task at the same revision maps
        # to the same right, and any other revision maps elsewhere.
        right = STATE_MODULE.standing_start_right_id(
            record["task_id"], record["task_revision_digest"])
        self.assertEqual(right, STATE_MODULE.standing_start_right_id(
            record["task_id"], record["task_revision_digest"]))
        self.assertNotEqual(right, STATE_MODULE.standing_start_right_id(
            record["task_id"], digest("another-revision")))

    def prepare_standing(self, record_overrides=None, policy="v3"):
        """Control installed and registered, the chosen policy adopted,
        and one standing acceptance record committed. Returns
        (policy_commit, head)."""
        self.install_control()
        control = self.commit_all("control")
        if policy == "v3":
            self.write_policy(self.policy_v3(control))
        else:
            self.write_policy(self.policy_v2(control))
        policy_commit = self.commit_all(f"policy {policy}")
        policy_digest = digest(self.policy_file.read_bytes())
        record = self.standing_record(
            source_head=policy_commit, policy_digest=policy_digest,
            **(record_overrides or {}))
        relative = (f"docs/agent/delegated-write-executions/"
                    f"{record['work_reference']['issue_number']}-fixture.json")
        target = self.repo / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("standing acceptance record")
        self.register_control()
        return policy_commit, head, relative

    def standing_init(self, state_name, run_id, relative, head, check=True,
                      repo=None):
        return self.cli("standing-init", str(self.base / state_name),
                        "--run-id", run_id,
                        "--execution-policy", "docs/agent/delegation-policy.json",
                        "--execution-policy-commit", head,
                        "--acceptance-record", relative,
                        "--acceptance-publication-commit", head,
                        "--source-head", head, check=check, repo=repo)

    def test_standing_init_refuses_necessity2_policy(self):
        _policy_commit, head, relative = self.prepare_standing(policy="v2")
        refused = self.standing_init("standing-v2.state", "standing-run-v2",
                                     relative, head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse((self.base / "standing-v2.state").exists())

    def test_standing_init_refuses_pending_owner_decision(self):
        _policy_commit, head, relative = self.prepare_standing(
            record_overrides={"owner_decisions": [
                {"kind": "release", "status": "pending",
                 "note": "Owner decision still open."}]})
        refused = self.standing_init("standing-pending.state", "standing-run-pending",
                                     relative, head, check=False)
        self.assertNotEqual(refused.returncode, 0)

    def test_standing_init_refuses_policy_identity_mismatch(self):
        _policy_commit, head, relative = self.prepare_standing()
        target = self.repo / relative
        record = json.loads(target.read_text())
        record["policy_identity"]["policy_digest"] = digest("another-policy")
        target.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("mismatched policy identity")
        refused = self.standing_init("standing-mismatch.state", "standing-run-mismatch",
                                     relative, head, check=False)
        self.assertNotEqual(refused.returncode, 0)

    def prepare_standing_with_adoption(self, adoption_commit):
        """Like prepare_standing, but the necessity-3 policy carries
        the given controller adoption commit value (or a callable
        receiving the control commit and returning the value), so a
        test can present a policy whose adoption is missing or does
        not bind to this repository's history."""
        self.install_control()
        control = self.commit_all("control")
        adoption = (adoption_commit(control) if callable(adoption_commit)
                    else adoption_commit)
        self.write_policy(self.policy_v3(adoption))
        policy_commit = self.commit_all("policy v3 custom adoption")
        policy_digest = digest(self.policy_file.read_bytes())
        record = self.standing_record(
            source_head=policy_commit, policy_digest=policy_digest)
        relative = (f"docs/agent/delegated-write-executions/"
                    f"{record['work_reference']['issue_number']}-fixture.json")
        target = self.repo / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = self.commit_all("standing acceptance record")
        self.register_control()
        return policy_commit, head, relative

    def test_standing_acceptance_refuses_trial_approval_id_field(self):
        # Stage 2, item 3: the trial scheme's one-shot approval
        # identity has no place in a schema 10 acceptance record. The
        # record's admitted shape is exact, so a trial_approval_id
        # field is refused, and the start right stays the value
        # derived from the task identity and its revision digest,
        # never the presented trial approval identity.
        record = self.standing_record(source_head="a" * 40,
                                      policy_digest=digest("policy"))
        candidate = json.loads(json.dumps(record))
        candidate["trial_approval_id"] = "trial-approval-1"
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.validate_standing_acceptance(candidate)
        right = STATE_MODULE.standing_start_right_id(
            record["task_id"], record["task_revision_digest"])
        self.assertNotEqual(right, "trial-approval-1")
        self.assertTrue(right.startswith("standing-"))

    def test_standing_init_refuses_record_with_trial_approval_id(self):
        # Stage 2, item 3, through the CLI: an acceptance record
        # carrying the trial approval identity cannot start a
        # schema 10 execution, creates no state file, and reserves
        # nothing under the trial approval identity.
        _policy_commit, head, relative = self.prepare_standing(
            record_overrides={"trial_approval_id": "trial-approval-1"})
        refused = self.standing_init("standing-trial-id.state",
                                     "standing-run-trial-id",
                                     relative, head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse((self.base / "standing-trial-id.state").exists())
        with chdir(self.repo):
            _path, control = STATE_MODULE.control_read_record(self.repo)
        self.assertNotIn("trial-approval-1", control["reservations"])
        self.assertNotIn("standing-run-trial-id", control["executions"])

    def test_standing_init_refuses_trial_approval_id_argument(self):
        # Stage 2, item 3: the standing start command itself has no
        # entrance for a trial approval identity, so presenting one
        # is refused before anything starts.
        _policy_commit, head, relative = self.prepare_standing()
        refused = self.cli("standing-init",
                           str(self.base / "standing-trial-arg.state"),
                           "--run-id", "standing-run-trial-arg",
                           "--execution-policy",
                           "docs/agent/delegation-policy.json",
                           "--execution-policy-commit", head,
                           "--acceptance-record", relative,
                           "--acceptance-publication-commit", head,
                           "--source-head", head,
                           "--trial-approval-id", "trial-approval-1",
                           check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse((self.base / "standing-trial-arg.state").exists())

    def test_standing_init_refuses_unadopted_policy(self):
        # Stage 2, item 5: a necessity-3 policy whose controller
        # adoption commit is still missing has not been adopted, so
        # presenting it directly to a standing start is refused.
        _policy_commit, head, relative = self.prepare_standing_with_adoption(None)
        refused = self.standing_init("standing-unadopted.state",
                                     "standing-run-unadopted",
                                     relative, head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("adoption is pending", refused.stderr)
        self.assertFalse((self.base / "standing-unadopted.state").exists())

    def test_standing_init_refuses_policy_adoption_commit_not_in_history(self):
        # Stage 2, item 5: a policy whose adoption commit exists but
        # is not part of this repository's history does not bind the
        # policy identity to the adopted record, so the start is
        # refused even though the acceptance record names the
        # presented policy's digest exactly.
        def unrelated_with_controller_tree(control_commit):
            # An unrelated root commit carrying the control commit's
            # tree, so the installed controller content at the adoption
            # commit is valid and only the missing ancestry relation
            # can refuse the start. An empty tree would also fail the
            # controller-content check, which would let this test pass
            # even if ancestry enforcement were removed.
            tree = subprocess.run(
                ["git", "rev-parse", f"{control_commit}^{{tree}}"],
                cwd=self.repo, check=True, stdout=subprocess.PIPE,
                text=True).stdout.strip()
            return subprocess.run(
                ["git", "commit-tree", tree, "-m", "unrelated adoption"],
                cwd=self.repo, check=True, stdout=subprocess.PIPE,
                text=True).stdout.strip()

        _policy_commit, head, relative = self.prepare_standing_with_adoption(
            unrelated_with_controller_tree)
        refused = self.standing_init("standing-unrelated.state",
                                     "standing-run-unrelated",
                                     relative, head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("not based on the accepted predecessor",
                      refused.stderr)
        self.assertFalse((self.base / "standing-unrelated.state").exists())

    def test_standing_init_refuses_owner_decision_with_unsupported_status(self):
        # Stage 2, item 5: beyond a pending owner decision, an owner
        # decision whose status is neither decided nor pending is
        # another missing-approval shape, and the start is refused.
        _policy_commit, head, relative = self.prepare_standing(
            record_overrides={"owner_decisions": [
                {"kind": "release", "status": "not_decided"}]})
        refused = self.standing_init("standing-bad-status.state",
                                     "standing-run-bad-status",
                                     relative, head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse((self.base / "standing-bad-status.state").exists())

    def test_standing_init_refuses_owner_decision_missing_status(self):
        # Stage 2, item 5: an owner decision entry that omits its
        # status altogether does not show a decided approval, and
        # the start is refused.
        _policy_commit, head, relative = self.prepare_standing(
            record_overrides={"owner_decisions": [{"kind": "release"}]})
        refused = self.standing_init("standing-no-status.state",
                                     "standing-run-no-status",
                                     relative, head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse((self.base / "standing-no-status.state").exists())

    def test_standing_init_refuses_same_task_started_in_another_clone(self):
        # Stage 2, item 6: the control record is shared by every
        # clone of one repository, so a standing execution started
        # through one clone reserves its start right for all of
        # them. A second clone presenting the same task at the same
        # revision is refused: it creates no state file, adds no
        # execution entry, and leaves the first clone's open
        # reservation untouched.
        subprocess.run(
            ["git", "config", "remote.origin.url",
             "https://example.invalid/fixture/standing-repo.git"],
            cwd=self.repo, check=True)
        _policy_commit, head, relative = self.prepare_standing()
        clone = self.base / "clone2"
        subprocess.run(["git", "clone", "-q", str(self.repo), str(clone)],
                       check=True)
        subprocess.run(
            ["git", "config", "remote.origin.url",
             "https://example.invalid/fixture/standing-repo.git"],
            cwd=clone, check=True)
        self.register_control(repo=clone)
        self.standing_init("standing-clone1.state", "standing-run-clone1",
                           relative, head)
        start_right = STATE_MODULE.standing_start_right_id(
            "issue-999-fixture", digest("task-revision-issue-999-fixture"))
        refused = self.standing_init(
            "standing-clone2.state", "standing-run-clone2",
            relative, head, check=False, repo=clone)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse((self.base / "standing-clone2.state").exists())
        with chdir(clone):
            _path, control = STATE_MODULE.control_read_record(clone)
        self.assertIn(start_right, control["reservations"])
        self.assertEqual(
            control["reservations"][start_right]["run_id"],
            "standing-run-clone1")
        self.assertFalse(control["reservations"][start_right]["closed"])
        self.assertIn("standing-run-clone1", control["executions"])
        self.assertNotIn("standing-run-clone2", control["executions"])
        # Closing the first clone's execution does not revive the
        # start right in the other clone either: the reservation
        # stays in the shared record as consumed, so the same task
        # at the same revision is refused there specifically as an
        # already consumed start right, not merely as an active
        # execution.
        state_path = str(self.base / "standing-clone1.state")
        for serial, (kind, evidence) in enumerate([
                ("delegated_attempt_reserved",
                 {"attempt_id": "attempt-1", "kind": "initial",
                  "basis_digest": ""}),
                ("delegated_attempt_started", {"attempt_id": "attempt-1"}),
                ("delegated_worker_finished",
                 {"attempt_id": "attempt-1",
                  "completion_digest": digest("completion")}),
                ("delegated_attempt_closed",
                 {"outcome": "aborted_scheme_redesign",
                  "reason": "Fixture terminal closure."})], start=1):
            self.cli("standing-record", state_path,
                     "--run-id", "standing-run-clone1",
                     "--event-id", f"clone-event-{serial}",
                     "--event-type", kind,
                     "--evidence-file",
                     self.evidence_file(f"standing-clone-evidence-{serial}",
                                        evidence))
        with chdir(clone):
            _path, control = STATE_MODULE.control_read_record(clone)
        self.assertTrue(control["reservations"][start_right]["closed"])
        revival = self.standing_init(
            "standing-clone2-revival.state", "standing-run-clone2-revival",
            relative, head, check=False, repo=clone)
        self.assertNotEqual(revival.returncode, 0)
        self.assertIn("standing start right is already consumed",
                      revival.stderr)
        self.assertFalse(
            (self.base / "standing-clone2-revival.state").exists())
        with chdir(clone):
            _path, control = STATE_MODULE.control_read_record(clone)
        self.assertNotIn("standing-run-clone2-revival",
                         control["executions"])

    def test_standing_init_refuses_write_scope_touching_authority(self):
        # Stage 2, item 8, standing side: a write scope naming a
        # validation-authority path is refused at the start, before
        # any state exists. The path reaches the refusal through the
        # fixed selector classification: it is not part of the
        # record's declared authority scope, so no other check can
        # produce this refusal.
        _policy_commit, head, relative = self.prepare_standing(
            record_overrides={"write_scope": ["scripts/mandatory-check.py"]})
        refused = self.standing_init("standing-authority-scope.state",
                                     "standing-run-authority-scope",
                                     relative, head, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("validation-authority", refused.stderr)
        self.assertFalse(
            (self.base / "standing-authority-scope.state").exists())

    def test_standing_candidate_refuses_path_outside_write_scope(self):
        # Stage 2, item 7, standing side: a candidate naming a path
        # outside the admitted write scope is refused when it is
        # received, and no candidate is recorded for the finished
        # attempt.
        _policy_commit, head, relative = self.prepare_standing()
        state_path = str(self.base / "standing-outside.state")
        self.standing_init("standing-outside.state", "standing-run-outside",
                           relative, head)
        serial = 0

        def record_event(kind, evidence, check=True):
            nonlocal serial
            serial += 1
            return self.cli(
                "standing-record", state_path,
                "--run-id", "standing-run-outside",
                "--event-id", f"outside-event-{serial}",
                "--event-type", kind,
                "--evidence-file",
                self.evidence_file(f"standing-outside-{serial}", evidence),
                check=check)

        record_event("delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial",
                      "basis_digest": ""})
        record_event("delegated_attempt_started",
                     {"attempt_id": "attempt-1"})
        record_event("delegated_worker_finished",
                     {"attempt_id": "attempt-1",
                      "completion_digest": digest("completion")})
        refused = record_event(
            "candidate_received",
            {"attempt_id": "attempt-1", "paths": ["scripts/escape.py"],
             "diff_digest": digest("diff"),
             "result_state_digest": digest("result")},
            check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("outside the admitted write scope", refused.stderr)
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.standing_read_state(
                Path(state_path), stored)
        self.assertIsNone(state["current_work"]["candidate"])

    def test_standing_candidate_refuses_authority_path_beyond_declared_scope(self):
        # Stage 2, item 8, standing side: a state admitted with the
        # classification patched out (to simulate an admission that
        # never applied it) still cannot receive a candidate whose
        # path the adopted rules protect but the record's declared
        # authority scope omits: the candidate check applies the
        # adopted rules itself. The path sits inside the admitted
        # write scope, so only the authority check can refuse it.
        _policy_commit, head, relative = self.prepare_standing(
            record_overrides={"write_scope": ["product/example.py",
                                              "scripts/mandatory-check.py"]})
        arguments = SimpleNamespace(
            state=str(self.base / "standing.state"),
            run_id="standing-run-1",
            execution_policy="docs/agent/delegation-policy.json",
            execution_policy_commit=head,
            acceptance_record=relative,
            acceptance_publication_commit=head, source_head=head)
        with mock.patch.object(STATE_MODULE, "trial_authority_classified",
                               return_value=False):
            with chdir(self.repo):
                STATE_MODULE.standing_init(arguments, root=self.repo)

        def operate(kind, evidence, event_id):
            call = SimpleNamespace(
                state=arguments.state, run_id="standing-run-1",
                event_id=event_id, event_type=kind,
                evidence_file=self.evidence_file(event_id, evidence),
                target_digest="", elapsed_seconds=0.0,
                review_receipt=None, review_resource_manifest=None,
                handoff_attestation=None)
            with chdir(self.repo):
                STATE_MODULE.standing_operation(call, root=self.repo)

        operate("delegated_attempt_reserved",
                {"attempt_id": "attempt-1", "kind": "initial",
                 "basis_digest": ""}, "op-1")
        operate("delegated_attempt_started",
                {"attempt_id": "attempt-1"}, "op-2")
        operate("delegated_worker_finished",
                {"attempt_id": "attempt-1",
                 "completion_digest": digest("completion")}, "op-3")
        with self.assertRaises(STATE_MODULE.StateError) as caught:
            operate("candidate_received",
                    {"attempt_id": "attempt-1",
                     "paths": ["scripts/mandatory-check.py"],
                     "diff_digest": digest("diff"),
                     "result_state_digest": digest("result")}, "op-4")
        self.assertIn("validation-authority", str(caught.exception))

    def test_standing_acceptance_refuses_rename_from_outside_candidate_paths(self):
        # Stage 2, item 7, standing side: the candidate commit
        # renames a protected script into the one candidate path.
        # Enumerated without rename coalescing, the accepted commit
        # names the out-of-scope source deletion as well, so
        # acceptance refuses it as a path difference even though
        # the candidate itself named only the destination.
        _policy_commit, _head, relative = self.prepare_standing()
        protected = self.repo / "scripts/mandatory-check.py"
        protected.parent.mkdir(parents=True, exist_ok=True)
        protected.write_text("# protected check\n")
        protected_head = self.commit_all("protected script")
        state_path = str(self.base / "standing-rename.state")
        self.standing_init("standing-rename.state", "standing-run-rename",
                           relative, protected_head)
        serial = 0

        def record_event(kind, evidence, *extra, check=True):
            nonlocal serial
            serial += 1
            return self.cli(
                "standing-record", state_path,
                "--run-id", "standing-run-rename",
                "--event-id", f"rename-event-{serial}",
                "--event-type", kind,
                "--evidence-file",
                self.evidence_file(f"standing-rename-{serial}", evidence),
                *extra, check=check)

        record_event("delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial",
                      "basis_digest": ""})
        record_event("delegated_attempt_started",
                     {"attempt_id": "attempt-1"})
        record_event("delegated_worker_finished",
                     {"attempt_id": "attempt-1",
                      "completion_digest": digest("completion")})
        destination = self.repo / "product/example.py"
        destination.parent.mkdir(parents=True)
        subprocess.run(
            ["git", "mv", "scripts/mandatory-check.py", "product/example.py"],
            cwd=self.repo, check=True)
        accepted_commit = self.commit_all("rename candidate")
        candidate_diff = subprocess.run(
            ["git", "diff", "--binary", "--full-index", protected_head,
             accepted_commit, "--", "product/example.py"],
            cwd=self.repo, check=True, capture_output=True).stdout
        candidate_digest = digest(candidate_diff)
        record_event("candidate_received",
                     {"attempt_id": "attempt-1",
                      "paths": ["product/example.py"],
                      "diff_digest": candidate_digest,
                      "result_state_digest": digest("result")})
        receipt_path, manifest_path, review_evidence = (
            self.standing_review_artifacts(
                "standing-run-rename", "attempt-1", candidate_digest))
        record_event("parent_review", review_evidence,
                     "--review-receipt", receipt_path,
                     "--review-resource-manifest", manifest_path)
        handoff_evidence = {
            "handoff_id": "handoff-1", "runner": "vps-fixture",
            "diff_digest": candidate_digest, "base_head": protected_head,
            "preflight_passed": True,
            "commands": [{"command": name, "exit_code": 0,
                          "output_digest": digest(name)}
                         for name in ("focused-check", "authoritative-check")],
            "failure_classification": "none",
            "attestation_digest": digest("attestation")}
        attestation_path = self.standing_handoff_attestation(
            "standing-run-rename", handoff_evidence)
        record_event("validation_handoff_recorded", handoff_evidence,
                     "--handoff-attestation", attestation_path)
        record_event("candidate_ready_to_apply",
                     {"diff_digest": candidate_digest})
        record_event("delegated_attempt_closed", {"outcome": "applied"})
        refused = record_event("implementation_accepted",
                               {"commit": accepted_commit}, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("paths differ", refused.stderr)

    def test_standing_handoff_refuses_attestation_for_a_different_candidate(self):
        # Stage 2, item 9, standing side: a handoff whose
        # attestation honestly reports validation of a different
        # diff than the received candidate's is refused. The
        # attestation must bind the current candidate, so validation
        # performed on another target records nothing for this one.
        _policy_commit, head, relative = self.prepare_standing()
        state_path = str(self.base / "standing-mismatch.state")
        self.standing_init("standing-mismatch.state",
                           "standing-run-mismatch", relative, head)
        serial = 0

        def record_event(kind, evidence, *extra, check=True):
            nonlocal serial
            serial += 1
            return self.cli(
                "standing-record", state_path,
                "--run-id", "standing-run-mismatch",
                "--event-id", f"mismatch-event-{serial}",
                "--event-type", kind,
                "--evidence-file",
                self.evidence_file(f"standing-mismatch-{serial}", evidence),
                *extra, check=check)

        record_event("delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial",
                      "basis_digest": ""})
        record_event("delegated_attempt_started",
                     {"attempt_id": "attempt-1"})
        record_event("delegated_worker_finished",
                     {"attempt_id": "attempt-1",
                      "completion_digest": digest("completion")})
        candidate_digest = digest("candidate-diff")
        record_event("candidate_received",
                     {"attempt_id": "attempt-1",
                      "paths": ["product/example.py"],
                      "diff_digest": candidate_digest,
                      "result_state_digest": digest("result")})
        receipt_path, manifest_path, review_evidence = (
            self.standing_review_artifacts(
                "standing-run-mismatch", "attempt-1", candidate_digest))
        record_event("parent_review", review_evidence,
                     "--review-receipt", receipt_path,
                     "--review-resource-manifest", manifest_path)
        other_handoff = {
            "handoff_id": "handoff-1", "runner": "vps-fixture",
            "diff_digest": digest("other-diff"), "base_head": head,
            "preflight_passed": True,
            "commands": [{"command": name, "exit_code": 0,
                          "output_digest": digest(name)}
                         for name in ("focused-check", "authoritative-check")],
            "failure_classification": "none",
            "attestation_digest": digest("attestation")}
        attestation_path = self.standing_handoff_attestation(
            "standing-run-mismatch", other_handoff)
        refused = record_event("validation_handoff_recorded", other_handoff,
                               "--handoff-attestation", attestation_path,
                               check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("does not bind the current candidate", refused.stderr)
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.standing_read_state(
                Path(state_path), stored)
        self.assertIsNone(state["current_work"]["validation_handoff"])

    def test_standing_handoff_refuses_ci_results_as_validation(self):
        # Stage 2, item 10, standing side: CI results cannot stand
        # in for the mandatory validation. Presenting the handoff
        # evidence without the actual approved-route attestation
        # records nothing, and an attestation whose reported results
        # are CI jobs instead of the admitted validation commands is
        # refused as well: the handoff must record the record's own
        # validation, run through the approved route.
        _policy_commit, head, relative = self.prepare_standing()
        state_path = str(self.base / "standing-ci.state")
        self.standing_init("standing-ci.state", "standing-run-ci",
                           relative, head)
        serial = 0

        def record_event(kind, evidence, *extra, check=True):
            nonlocal serial
            serial += 1
            return self.cli(
                "standing-record", state_path, "--run-id", "standing-run-ci",
                "--event-id", f"ci-event-{serial}", "--event-type", kind,
                "--evidence-file",
                self.evidence_file(f"standing-ci-{serial}", evidence),
                *extra, check=check)

        record_event("delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial",
                      "basis_digest": ""})
        record_event("delegated_attempt_started",
                     {"attempt_id": "attempt-1"})
        record_event("delegated_worker_finished",
                     {"attempt_id": "attempt-1",
                      "completion_digest": digest("completion")})
        candidate_digest = digest("candidate-diff")
        record_event("candidate_received",
                     {"attempt_id": "attempt-1",
                      "paths": ["product/example.py"],
                      "diff_digest": candidate_digest,
                      "result_state_digest": digest("result")})
        receipt_path, manifest_path, review_evidence = (
            self.standing_review_artifacts(
                "standing-run-ci", "attempt-1", candidate_digest))
        record_event("parent_review", review_evidence,
                     "--review-receipt", receipt_path,
                     "--review-resource-manifest", manifest_path)
        # Declared results alone, with no attestation document from
        # the approved route, record nothing.
        declared = {
            "handoff_id": "handoff-1", "runner": "vps-fixture",
            "diff_digest": candidate_digest, "base_head": head,
            "preflight_passed": True,
            "commands": [{"command": name, "exit_code": 0,
                          "output_digest": digest(name)}
                         for name in ("focused-check", "authoritative-check")],
            "failure_classification": "none",
            "attestation_digest": digest("attestation")}
        refused = record_event("validation_handoff_recorded", declared,
                               check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("approved-route attestation", refused.stderr)
        # An attestation whose results are CI jobs does not record
        # the admitted validation either.
        ci_handoff = {
            "handoff_id": "handoff-2", "runner": "github-actions",
            "diff_digest": candidate_digest, "base_head": head,
            "preflight_passed": True,
            "commands": [{"command": name, "exit_code": 0,
                          "output_digest": digest(name)}
                         for name in ("ci-gate", "validate-tests-tools")],
            "failure_classification": "none",
            "attestation_digest": digest("attestation")}
        ci_attestation = self.standing_handoff_attestation(
            "standing-run-ci", ci_handoff)
        refused = record_event("validation_handoff_recorded", ci_handoff,
                               "--handoff-attestation", ci_attestation,
                               check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("not the admitted validation prefix", refused.stderr)
        stored = json.loads(Path(state_path).read_text())
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.standing_read_state(
                Path(state_path), stored)
        self.assertIsNone(state["current_work"]["validation_handoff"])

    def test_standing_init_and_record_through_cli(self):
        policy_commit, head, relative = self.prepare_standing()
        # A second task's record, committed after the first, so the
        # first record's own publication checks stay exact.
        policy_digest = digest(self.policy_file.read_bytes())
        second = self.standing_record(
            number=1000, task_id="issue-1000-fixture",
            source_head=policy_commit, policy_digest=policy_digest)
        second_relative = "docs/agent/delegated-write-executions/1000-fixture.json"
        second_target = self.repo / second_relative
        second_target.write_text(json.dumps(second, indent=2, sort_keys=True) + "\n")
        second_head = self.commit_all("second standing acceptance record")
        state_path = str(self.base / "standing-run-1.state")
        self.standing_init("standing-run-1.state", "standing-run-1",
                           relative, second_head)
        start_right = STATE_MODULE.standing_start_right_id(
            "issue-999-fixture", digest("task-revision-issue-999-fixture"))
        with chdir(self.repo):
            _path, control = STATE_MODULE.control_read_record(self.repo)
        self.assertIn(start_right, control["reservations"])
        self.assertFalse(control["reservations"][start_right]["closed"])
        entry = control["executions"]["standing-run-1"]
        self.assertEqual(entry["schema_version"], 10)
        self.assertEqual(entry["start_right_id"], start_right)
        # The same task at the same revision can never reserve its
        # start right twice, and no second standing execution may
        # start while this one is open.
        duplicate = self.standing_init("standing-run-2.state", "standing-run-2",
                                       relative, second_head, check=False)
        self.assertNotEqual(duplicate.returncode, 0)
        blocked = self.cli("standing-init", str(self.base / "standing-run-3.state"),
                           "--run-id", "standing-run-3",
                           "--execution-policy", "docs/agent/delegation-policy.json",
                           "--execution-policy-commit", second_head,
                           "--acceptance-record", second_relative,
                           "--acceptance-publication-commit", second_head,
                           "--source-head", second_head, check=False)
        self.assertNotEqual(blocked.returncode, 0)
        serial = 0

        def record_event(kind, evidence, *extra):
            nonlocal serial
            serial += 1
            self.cli("standing-record", state_path, "--run-id", "standing-run-1",
                     "--event-id", f"event-{serial}", "--event-type", kind,
                     "--evidence-file",
                     self.evidence_file(f"standing-evidence-{serial}", evidence),
                     *extra)

        record_event("delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""})
        record_event("delegated_attempt_started", {"attempt_id": "attempt-1"})
        record_event("delegated_worker_finished",
                     {"attempt_id": "attempt-1", "completion_digest": digest("completion")})
        product = self.repo / "product/example.py"
        product.parent.mkdir(parents=True, exist_ok=True)
        product.write_text("VALUE = 1\n")
        accepted_commit = self.commit_all("product change")
        candidate_diff = subprocess.run(
            ["git", "diff", "--binary", "--full-index", second_head, accepted_commit,
             "--", "product/example.py"],
            cwd=self.repo, check=True, capture_output=True).stdout
        candidate_digest = digest(candidate_diff)
        record_event("candidate_received",
                     {"attempt_id": "attempt-1", "paths": ["product/example.py"],
                      "diff_digest": candidate_digest,
                      "result_state_digest": digest("result")})
        receipt_path, manifest_path, review_evidence = self.standing_review_artifacts(
            "standing-run-1", "attempt-1", candidate_digest)
        record_event("parent_review", review_evidence,
                     "--review-receipt", receipt_path,
                     "--review-resource-manifest", manifest_path)
        handoff_evidence = {"handoff_id": "handoff-1", "runner": "vps-fixture",
                            "diff_digest": candidate_digest, "base_head": second_head,
                            "preflight_passed": True,
                            "commands": [{"command": name, "exit_code": 0,
                                          "output_digest": digest(name)}
                                         for name in ("focused-check", "authoritative-check")],
                            "failure_classification": "none",
                            "attestation_digest": digest("attestation")}
        attestation_path = self.standing_handoff_attestation(
            "standing-run-1", handoff_evidence)
        record_event("validation_handoff_recorded", handoff_evidence,
                     "--handoff-attestation", attestation_path)
        record_event("candidate_ready_to_apply", {"diff_digest": candidate_digest})
        record_event("delegated_attempt_closed", {"outcome": "applied"})
        record_event("implementation_accepted", {"commit": accepted_commit})
        with chdir(self.repo):
            _path, control = STATE_MODULE.control_read_record(self.repo)
        self.assertTrue(control["reservations"][start_right]["closed"])
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.standing_read_state(
                Path(state_path), json.loads(Path(state_path).read_text()))
        self.assertEqual(state["schema_version"], 10)
        self.assertEqual(state["state"], "accepted")
        # Closure does not revive the start right: the same task at
        # the same revision stays refused, while the second task may
        # now start and close through the terminal path. Both later
        # admissions name the repository's current head, which the
        # accepted product commit advanced past second_head.
        revival = self.cli("standing-init", str(self.base / "standing-run-4.state"),
                           "--run-id", "standing-run-4",
                           "--execution-policy", "docs/agent/delegation-policy.json",
                           "--execution-policy-commit", accepted_commit,
                           "--acceptance-record", relative,
                           "--acceptance-publication-commit", accepted_commit,
                           "--source-head", accepted_commit, check=False)
        self.assertNotEqual(revival.returncode, 0)
        second_state = str(self.base / "standing-run-3.state")
        self.cli("standing-init", second_state,
                 "--run-id", "standing-run-3",
                 "--execution-policy", "docs/agent/delegation-policy.json",
                 "--execution-policy-commit", accepted_commit,
                 "--acceptance-record", second_relative,
                 "--acceptance-publication-commit", accepted_commit,
                 "--source-head", accepted_commit)
        serial = 100

        def record_second(kind, evidence):
            nonlocal serial
            serial += 1
            self.cli("standing-record", second_state, "--run-id", "standing-run-3",
                     "--event-id", f"event-{serial}", "--event-type", kind,
                     "--evidence-file",
                     self.evidence_file(f"standing-evidence-{serial}", evidence))

        record_second("delegated_attempt_reserved",
                      {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""})
        record_second("delegated_attempt_started", {"attempt_id": "attempt-1"})
        record_second("delegated_worker_finished",
                      {"attempt_id": "attempt-1", "completion_digest": digest("completion")})
        record_second("delegated_attempt_closed",
                      {"outcome": "aborted_scheme_redesign",
                       "reason": "Fixture terminal closure."})
        second_right = STATE_MODULE.standing_start_right_id(
            "issue-1000-fixture", digest("task-revision-issue-1000-fixture"))
        with chdir(self.repo):
            _path, control = STATE_MODULE.control_read_record(self.repo)
        self.assertTrue(control["reservations"][second_right]["closed"])

    def test_standing_launch_failure_unblocks_closure(self):
        _policy_commit, head, relative = self.prepare_standing()
        state_path = str(self.base / "standing-launch.state")
        self.standing_init("standing-launch.state", "standing-launch-run",
                           relative, head)
        serial = 0

        def record_event(kind, evidence, check=True):
            nonlocal serial
            serial += 1
            return self.cli("standing-record", state_path,
                            "--run-id", "standing-launch-run",
                            "--event-id", f"launch-event-{serial}",
                            "--event-type", kind,
                            "--evidence-file",
                            self.evidence_file(
                                f"standing-launch-evidence-{serial}", evidence),
                            check=check)

        record_event("delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""})
        record_event("delegated_attempt_started", {"attempt_id": "attempt-1"})
        # While the started attempt stands, no closure can be recorded,
        # and the launch failure needs its reason.
        refused = record_event("delegated_attempt_closed", {"outcome": "rejected"},
                               check=False)
        self.assertNotEqual(refused.returncode, 0)
        refused = record_event("delegated_attempt_launch_failed",
                               {"attempt_id": "attempt-1"}, check=False)
        self.assertNotEqual(refused.returncode, 0)
        record_event("delegated_attempt_launch_failed",
                     {"attempt_id": "attempt-1",
                      "reason": "the profile model is not served"})
        record_event("delegated_attempt_closed", {"outcome": "rejected"})
        start_right = STATE_MODULE.standing_start_right_id(
            "issue-999-fixture", digest("task-revision-issue-999-fixture"))
        with chdir(self.repo):
            _path, control = STATE_MODULE.control_read_record(self.repo)
        self.assertTrue(control["reservations"][start_right]["closed"])
        with chdir(self.repo):
            state, _evidence = STATE_MODULE.standing_read_state(
                Path(state_path), json.loads(Path(state_path).read_text()))
        self.assertIsNone(state["current_work"]["open_attempt"])
        self.assertIsNotNone(state["current_work"]["closed"])


class HistoryReplayTest(unittest.TestCase):
    """Stage 1 PR-3: the schema 8 and schema 9 histories still replay
    under their original conditions after the PR-1 and PR-2 changes.
    Schema 8 replays through the common reader
    (read_state_with_digest); schema 9 replays through its dedicated
    reader (trial_read_state), which the common reader does not
    dispatch to. Schema 10, added in PR-2, follows the same shape as
    schema 9: its callers check the schema number and call the
    dedicated reader (standing_read_state), so the common reader
    refuses it as well. That shared shape is the recorded reason for
    keeping the current dispatch as the intended form.

    The closed trial below mirrors the shape of the trial for Issue
    #225 (candidate received, then closed by scheme redesign) using
    fixture material: the #225 execution state and journal themselves
    are not in this repository, only its acceptance record is."""

    def borrow(self, case):
        case.setUp()
        self.addCleanup(case.doCleanups)
        return case

    def test_schema8_history_replays_through_common_reader(self):
        case = self.borrow(NecessityExecutionTest())
        self.addCleanup(case.tearDown)
        case.setup_policy()
        case.initialize()
        (case.repo / "allowed.txt").write_text("history replay product change\n")
        case.assess()
        stored = json.loads(case.state.read_text())
        self.assertEqual(stored["schema_version"],
                         STATE_MODULE.NECESSITY_SCHEMA_VERSION)
        self.assertEqual(stored["journal"]["event_count"], 1)
        with chdir(case.repo):
            replayed, _evidence = STATE_MODULE.read_state_with_digest(case.state)
        self.assertEqual(replayed, stored)
        # A journal that no longer matches the stored state is refused,
        # not silently accepted.
        journal = case.state.with_name(case.state.name + ".events.jsonl")
        with journal.open("ab") as handle:
            handle.write(b"garbage\n")
        with chdir(case.repo):
            with self.assertRaises(STATE_MODULE.StateError):
                STATE_MODULE.read_state_with_digest(case.state)

    def test_schema9_closed_trial_history_replays(self):
        case = self.borrow(DelegatedWriteTrialTest())
        info = case.start_cli_trial()
        state_path = info["state_path"]
        case.record_cli_event(state_path, "delegated_attempt_reserved",
                              {"attempt_id": "attempt-1", "kind": "initial",
                               "basis_digest": ""}, "history-event-1")
        case.record_cli_event(state_path, "delegated_attempt_started",
                              {"attempt_id": "attempt-1"}, "history-event-2")
        case.record_cli_event(state_path, "delegated_worker_finished",
                              {"attempt_id": "attempt-1",
                               "completion_digest": digest("completion")},
                              "history-event-3")
        case.record_cli_event(state_path, "candidate_received",
                              {"attempt_id": "attempt-1",
                               "paths": ["product/example.py"],
                               "diff_digest": digest("diff"),
                               "result_state_digest": digest("result")},
                              "history-event-4")
        case.record_cli_event(state_path, "delegated_attempt_closed",
                              {"outcome": "aborted_scheme_redesign",
                               "reason": "Fixture scheme redesign closure."},
                              "history-event-5")
        with chdir(case.repo):
            registry = STATE_MODULE.trial_read_registry(case.repo)
        self.assertTrue(registry["reservations"]["trial-approval-1"]["closed"])
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(stored["schema_version"],
                         STATE_MODULE.TRIAL_SCHEMA_VERSION)
        self.assertEqual(stored["journal"]["event_count"], 5)
        self.assertEqual(
            stored["current_work"]["closed"]["evidence"]["outcome"],
            "aborted_scheme_redesign")
        # The dedicated reader replays the journal, including the
        # check against the control record's position.
        with chdir(case.repo):
            replayed, _evidence = STATE_MODULE.trial_read_state(
                Path(state_path), stored, root=case.repo)
        self.assertEqual(replayed, stored)
        # The common reader does not dispatch schema 9 to the
        # dedicated reader: presented with a trial state it refuses,
        # which pins the current dispatch shape.
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.read_state_with_digest(Path(state_path))
        journal = Path(state_path + ".events.jsonl")
        with journal.open("ab") as handle:
            handle.write(b"garbage\n")
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.trial_read_state(Path(state_path), stored)

    def test_schema10_uses_the_same_dedicated_reader_shape(self):
        case = self.borrow(StandingDelegatedWriteTest())
        _policy_commit, head, relative = case.prepare_standing()
        case.standing_init("standing-history.state", "standing-history-run",
                           relative, head)
        state_path = case.base / "standing-history.state"
        stored = json.loads(state_path.read_text())
        self.assertEqual(stored["schema_version"],
                         STATE_MODULE.STANDING_SCHEMA_VERSION)
        with chdir(case.repo):
            replayed, _evidence = STATE_MODULE.standing_read_state(
                state_path, stored, root=case.repo)
        self.assertEqual(replayed, stored)
        # Like schema 9, schema 10 is not dispatched by the common
        # reader; its callers select the dedicated reader themselves.
        with self.assertRaises(STATE_MODULE.StateError):
            STATE_MODULE.read_state_with_digest(state_path)


if __name__ == "__main__":
    unittest.main()
