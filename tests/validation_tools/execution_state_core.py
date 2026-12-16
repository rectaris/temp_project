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

    def tearDown(self):
        self.f.tearDown()

    def cli(self, *arguments, check=True, timeout=None, env=None):
        result = subprocess.run([sys.executable, str(self.driver), *map(str, arguments)],
                                cwd=self.repo, text=True, capture_output=True, timeout=timeout, env=env)
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def maintenance_private(self, path, raw):
        path = Path(path)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
        return {"path": str(path), "digest": digest(raw)}

    def maintenance_json(self, label, value):
        return self.maintenance_private(self.base / (label + ".json"),
                                        (json.dumps(value, sort_keys=True, indent=2) + "\n").encode())

    def maintenance_capture_commands(self, label, checkout, declarations, binding):
        """Actual local commands in the original parent-capture format; no verdict is synthesized."""
        import shlex
        directory = self.base / label
        directory.mkdir(mode=0o700)
        request = {"schema_version": 1, "cwd": str(checkout), "output_directory": str(directory),
                   "binding": binding, "commands": declarations}
        input_ref = self.maintenance_json(label + "-input", request)
        capture = {"schema_version": 1, "input_digest": input_ref["digest"], "cwd": str(checkout),
                   "binding": binding, "started_unix_ns": time.time_ns(), "commands": [], "missing_sources": []}
        environment = dict(os.environ)
        for key in list(environment):
            if key.startswith(("UV_", "VIRTUAL_ENV")) or key in {"CODEX_HOME", "OPENAI_API_KEY", "CODEX_API_KEY",
                    "ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN", "OPENAI_BASE_URL"}:
                environment.pop(key)
        for number, declaration in enumerate(declarations, 1):
            argv = declaration["argv"]
            actual = [shutil.which("uv"), *argv[1:]] if argv[0] == "uv" else argv
            started = time.time_ns()
            process = subprocess.run(actual, cwd=checkout, env=environment, capture_output=True)
            row = {**declaration, "command": shlex.join(argv), "exit_status": process.returncode,
                   "started_unix_ns": started, "finished_unix_ns": time.time_ns()}
            for key, suffix, raw in (("stdout", "stdout", process.stdout), ("stderr", "stderr", process.stderr),
                                     ("output", "log", process.stdout + process.stderr)):
                path = directory / f"command-{number}.{suffix}"
                self.maintenance_private(path, raw)
                row[key], row[key + "_digest"] = str(path), digest(raw)
            self.maintenance_private(directory / f"command-{number}.json",
                                     (json.dumps(row, sort_keys=True, indent=2) + "\n").encode())
            capture["commands"].append(row)
            if process.returncode:
                break
        capture.update(finished_unix_ns=time.time_ns(), exit_status=capture["commands"][-1]["exit_status"])
        capture_ref = self.maintenance_private(directory / "capture.json",
                                              (json.dumps(capture, sort_keys=True, indent=2) + "\n").encode())
        return {"input": input_ref, "capture": capture_ref}, capture

    def maintenance_native_support(self, *, generated):
        """Real Bash ELF and local synthetic peer; never an OpenAI service proof."""
        import shlex
        from validation_tools.native_review_inputs import NativeReviewInputsTest
        support = self.base / "maintenance-local-runtime"
        support.mkdir(mode=0o700)
        account = support / "synthetic-original-account"
        account.mkdir(mode=0o700)
        self.maintenance_runtime = support
        self.maintenance_account = account
        self.maintenance_scenario = support / "scenario"
        self.maintenance_scenario.write_text("notifications")
        self.maintenance_runtime_config = support / "execution.json"
        self.maintenance_runtime_config.write_text(json.dumps({"scenario": "normal", "session": None}))
        self.maintenance_runtime_config.chmod(0o600)
        (self.repo / "pyproject.toml").write_text(
            '[project]\nname = "offline-maintenance-fixture"\nversion = "0.0.0"\nrequires-python = ">=3.11"\ndependencies = []\n'
            '[tool.uv]\npackage = false\n')
        locked = subprocess.run(["uv", "lock", "--offline", "--python", sys.executable],
                                cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(locked.returncode, 0, locked.stderr)
        prefix = ".project-agent-workflow/scripts" if generated else "scripts"
        runtime = INSTALLED_SCRIPTS or ROOT / ("template/" + prefix if generated else prefix)
        if generated:
            shutil.copytree(runtime, self.repo / prefix, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            spec = importlib.util.spec_from_file_location("maintenance_fixture_supply", ROOT / "scripts/project_workflow/copier_inventory.py")
            inventory = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = inventory
            spec.loader.exec_module(inventory)
            for relative in inventory.SOURCE_REQUIRED:
                if relative.startswith(("scripts/", "template/.project-agent-workflow/scripts/", "docs/agent/")):
                    destination = self.repo / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / relative, destination)
        if not INSTALLED_SCRIPTS:
            # Stage D-5R B5 (#136): the maintenance transaction is an
            # era programme; its repository runs the pinned era closure
            # (wrapper, core, restructuring tool, group authority and
            # the un-narrowed repair validation) over the copied tree,
            # and the resulting records are what the live core reads.
            era_scripts = self.repo / prefix
            shutil.copy2(ERA_SCAFFOLDING / "plan-execution-state.py", era_scripts / "plan-execution-state.py")
            shutil.copy2(ERA_SCAFFOLDING / "execution-state-core.py", era_scripts / "execution-state-core.py")
            shutil.copy2(ERA_SCAFFOLDING / "restructure-plan.py", era_scripts / "restructure-plan.py")
            shutil.copy2(ERA_MANAGED / "parallel-plan-state.py", era_scripts / "parallel-plan-state.py")
            repair_destination = (era_scripts / "repair_validation.py" if generated
                                  else era_scripts / "project_workflow/repair_validation.py")
            repair_destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ERA_SCAFFOLDING / "repair_validation.py", repair_destination)
        # These are explicit fixture profile/policy inputs, not replacement C/R actors.
        for relative in ("scripts/check-external-service-policy.py",
                         ".codex/agents/change_reviewer.toml", "docs/agent/external-services.yaml"):
            destination = self.repo / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, destination)
        hooks = (INSTALLED_SCRIPTS.parent / "hooks" if INSTALLED_SCRIPTS else
                 ROOT / "template/.project-agent-workflow/hooks" if generated else ROOT / ".codex/hooks")
        hook_relative = ".project-agent-workflow/hooks" if generated else ".codex/hooks"
        shutil.copytree(hooks, self.repo / hook_relative, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        if not generated:
            shutil.copytree(ROOT / ".project-agent-workflow/hooks", self.repo / ".project-agent-workflow/hooks",
                            dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        peer = NativeReviewInputsTest.metadata_peer_source().replace(
            'Path("metadata-scenario.txt")', 'Path(' + repr(str(self.maintenance_scenario)) + ')')
        (self.repo / "maintenance-peer.py").write_text(peer)
        execution = r'''import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

payload = sys.stdin.read()
configuration = json.loads(Path(CONFIGURATION).read_text())
session = configuration.get("session") or str(uuid.uuid4())
final_text = configuration.get("stdout_final_message") or {
    "no-verdict": "Understood. What would you like me to work on in temp_project?",
    "verdict-high": "REVIEW-VERDICT: High\nOne synthetic finding remains unresolved.",
}.get(configuration["scenario"], "REVIEW-VERDICT: none\nOffline local fixture only.")
transcript_text = configuration.get("transcript_final_message") or "REVIEW-VERDICT: none\nOffline local fixture only."
print(json.dumps({"type": "thread.started", "thread_id": session}), flush=True)
lines = payload.splitlines()
if len(lines) > 1 and lines[-2].startswith("ReviewPacket: "):
    run_id = os.environ["CODEX_AGENT_LOG_RUN_ID"]
    hook = Path.cwd() / HOOK / "agent_log_event.py"
    prompts = (["not a valid first packet", payload] if configuration["scenario"] == "invalid-first" else [payload])
    for prompt in prompts:
        result = subprocess.run([sys.executable, str(hook), "--event", "UserPromptSubmit"],
            input=json.dumps({"prompt": prompt, "session_id": session}), text=True, capture_output=True)
        if result.returncode:
            raise RuntimeError(result.stderr)
    # Actual harmless local queries accompany explicitly synthetic reviewer/verdict data.
    for _ in range(3):
        subprocess.run(["git", "rev-parse", "HEAD"], check=True, stdout=subprocess.DEVNULL)
    events = Path(".agent-logs") / run_id / "raw/events.jsonl"
    observed = events.read_bytes()
    sys.argv = [TEST_FILE, "--installed-scripts", str(Path.cwd() / SCRIPTS)]
    spec = importlib.util.spec_from_file_location("maintenance_runtime_fixture_data", TEST_FILE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    fixture = module.PlanExecutionStateTest()
    fixture.repo = Path.cwd()
    fixture.resource_manifest(run_id, session=session, review_packet_digest=lines[-2].split(": ", 1)[1],
                              final_message=transcript_text, hook_events=observed)
padding = int(configuration.get("padding_bytes") or 0)
while padding > 0:
    chunk = min(padding, 100000)
    print(json.dumps({"type": "item.completed", "item": {"type": "command_execution",
          "aggregated_output": "x" * chunk}}), flush=True)
    padding -= chunk
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message",
      "text": final_text}}), flush=True)
'''
        execution = execution.replace("CONFIGURATION", repr(str(self.maintenance_runtime_config))).replace("HOOK", repr(hook_relative))
        execution = execution.replace("TEST_FILE", repr(str(Path(__file__))))
        execution = execution.replace("SCRIPTS", repr(prefix))
        (self.repo / "maintenance-execution.py").write_text(execution)
        python = shlex.quote(str(Path(sys.executable).resolve()))
        # Resolve the current checkout at runtime; managed FF/copy never uses a Root actor instead.
        for name, source in (("app-server", "maintenance-peer.py"), ("exec", "maintenance-execution.py")):
            (self.repo / name).write_text(f'exec {python} -I -B "$(pwd)/{source}" "$@"\n')
        with (self.repo / ".git/info/exclude").open("a") as excluded:
            excluded.write(".venv/\n")


    def maintenance_native_environment(self):
        import pwd
        environment = dict(os.environ)
        for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL", "ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN"):
            environment.pop(key, None)
        environment.update(HOME=pwd.getpwuid(os.getuid()).pw_dir, CODEX_HOME=str(self.maintenance_account),
                           PYTHONDONTWRITEBYTECODE="1")
        return environment

    def maintenance_prior_capture(self, checkout, base, scope, target, plan):
        binary = Path(shutil.which("bash", path=os.defpath)).resolve()
        self.assertEqual(binary.read_bytes()[:4], b"\x7fELF")
        directory = self.base / "actual-prior-maintenance-native"
        prefix = self.driver.parent.relative_to(self.repo).as_posix()
        request = {"schema_version": 1, "task_root": str(checkout), "source_head": base,
                   "product_scope": scope, "product_diff_digest": target, "plan": plan,
                   "output_directory": str(directory), "native_run_id": "offline-prior-maintenance",
                   "native_executable": str(binary), "native_executable_digest": digest(binary.read_bytes()),
                   "native_account_home": str(self.maintenance_account),
                   "prompt": "Offline original noncanonical assessment fixture; no repository or external service execution.\n",
                   "resolution": {"backend": "codex", "capability": "deep_review", "kind": "native_profile",
                       "process_started": False, "profiles": ["change_reviewer"],
                       "record_type": "read_only_resolution", "schema_version": 1}}
        input_ref = self.maintenance_json("actual-prior-maintenance-input", request)
        source = r'''import importlib.util
import json
from pathlib import Path
import sys
import time

raw = Path(sys.argv[1]).read_bytes()
request = json.loads(raw)
sys.argv = [TEST_FILE, "--installed-scripts", str(Path.cwd() / SCRIPTS)]
spec = importlib.util.spec_from_file_location("actual_prior_maintenance_actor", TEST_FILE)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
api = module.STATE_MODULE
helper = api.necessity_repair_validation()
reader, native, processes = helper.maintenance_native_modules(api)
root = Path.cwd()
directory = Path(request["output_directory"])
environment = native.process_environment(request["native_run_id"], request["native_account_home"])
with native._authorized_runtime(reader, request["native_executable"], request["native_executable_digest"]) as (descriptor, runtime):
    runtime["account_home"] = native._account_identity(reader, environment["CODEX_HOME"])
    profile, profile_digest = native.native_profile(reader, root, request["source_head"])
    runtime["provider_route"] = native._configured_route(reader, descriptor, runtime, environment, root, profile["model"])
    authorization = native._local_python(processes, [str(root / SCRIPTS / "check-external-service-policy.py"), "authorize",
        "openai", "read", "inference.native_review", "--provider-configured", "--task-authorized",
        "--target", "offline-prior-maintenance-only", "--effect", "ordinary"], root)
    if authorization.returncode:
        raise RuntimeError("Actual ordinary offline fixture policy refused: " + authorization.stderr.decode(errors="replace"))
    directory.mkdir(mode=0o700)
    payload = request["prompt"].encode()
    reader.write_new(directory / "request.txt", payload)
    reader.write_new(directory / "selection.json", reader.canonical(request["resolution"]))
    reader.write_new(directory / "authorization.stdout", authorization.stdout)
    reader.write_new(directory / "authorization.stderr", authorization.stderr or b"")
    record = {"schema_version": 1, "record_type": "parent_owner_directed_independent_installation_review_process",
              "input_digest": reader.digest(raw), "source_head": request["source_head"],
              "product_diff_digest": request["product_diff_digest"], "request_digest": reader.digest(payload),
              "runtime": runtime, "profile": profile, "profile_digest": profile_digest,
              "started_unix_ns": time.time_ns(), "canonical_receipt": False,
              "diagnosis_confirmed": False, "product_accepted": False,
              "named_profile_execution": "not_observed", "provider_resolved_model": "not_observed"}
    record.update(native._run_native(reader, [runtime["path"], "exec", "--sandbox", profile["sandbox_mode"],
        "--model", profile["model"], "-c", "model_reasoning_effort=" + json.dumps(profile["model_reasoning_effort"]),
        "--json", "--cd", str(root), "-"], runtime_fd=descriptor, runtime=runtime, directory=directory,
        claim_digest=reader.digest(raw), env=environment, payload=payload, cwd=root))
    record["finished_unix_ns"] = time.time_ns()
    reader.write_new(directory / "process.json", reader.canonical(record))
    reader.sync_directory(directory)
if record["outcome"] != "completed" or record["exit_status"] != 0:
    raise RuntimeError("Actual prior offline native process failed")
'''
        source = source.replace("TEST_FILE", repr(str(Path(__file__)))).replace("SCRIPTS", repr(prefix))
        script = self.base / "capture-actual-prior-maintenance.py"
        self.maintenance_private(script, source.encode())
        result = subprocess.run([sys.executable, "-I", "-B", str(script), input_ref["path"]],
            cwd=checkout, env=self.maintenance_native_environment(), capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        process = directory / "process.json"
        return {"input": input_ref, "process": {"path": str(process), "digest": digest(process.read_bytes())}}

    def maintenance_supersession_instruction(self, failed_repair, *, failure_digest=None, label=None):
        work = failed_repair["current_work"]
        return self.maintenance_json(label or "maintenance-supersession-owner-instruction", {
            "schema_version": 1, "record_type": "accepted_maintenance_supersession_instruction",
            "instruction": "Supersede the mechanically failed maintenance review claim once.",
            "source_genesis_digest": failed_repair["genesis_digest"],
            "failure_digest": failure_digest or work["failure"]["event_digest"],
            "classification_digest": work["classification"]["event_digest"]})

    def maintenance_supersession_path_for(self, claim, failed_repair):
        work = failed_repair["current_work"]
        identity = {"source_genesis_digest": failed_repair["genesis_digest"],
                    "failure_digest": work["failure"]["event_digest"],
                    "classification_digest": work["classification"]["event_digest"]}
        return claim.parent / ("maintenance-native-supersession-" + canonical_digest(identity)[7:] + ".json")

    def maintenance_supersession_flow(self, *, failed_repair, originals, destination, claim, actual_claim,
                                      binary, protected, assert_source_held, expected_pins=None):
        """A no-verdict dispatch is superseded once and recovered by a fresh dispatch."""
        refusal = self.cli("maintenance-review-accept", "--evidence-directory", destination, check=False)
        self.assertNotEqual(refusal.returncode, 0)
        self.assertIn("stated no verdict", refusal.stderr)
        self.assertFalse((destination / "correspondence.json").exists())
        self.assertFalse((destination / "retained-runtime").exists())
        supersession_path = self.maintenance_supersession_path_for(claim, failed_repair)
        self.assertFalse(supersession_path.exists())
        wrong = self.maintenance_supersession_instruction(
            failed_repair, failure_digest=digest("another stopped failure"),
            label="maintenance-supersession-wrong-instruction")
        refused = self.cli("maintenance-review-supersede-claim", "--maintenance-originals", originals["path"],
            "--maintenance-originals-digest", originals["digest"], "--owner-instruction", wrong["path"],
            "--owner-instruction-digest", wrong["digest"], check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(supersession_path.exists())
        instruction = self.maintenance_supersession_instruction(failed_repair)
        superseded = json.loads(self.cli("maintenance-review-supersede-claim",
            "--maintenance-originals", originals["path"], "--maintenance-originals-digest", originals["digest"],
            "--owner-instruction", instruction["path"], "--owner-instruction-digest", instruction["digest"]).stdout)
        self.assertEqual(superseded["classification"], "reviewer_stated_no_verdict")
        self.assertEqual(superseded["generation"], 2)
        self.assertEqual(Path(superseded["supersession"]["path"]), supersession_path)
        record = json.loads(supersession_path.read_bytes())
        self.assertEqual(record["superseded_claim"]["digest"], digest(actual_claim))
        self.assertEqual(record["owner_instruction"], instruction)
        if expected_pins is not None:
            self.assertEqual(record["predecessor_adopted_control_commit"], expected_pins[0])
            self.assertEqual(record["successor_adopted_control_commit"], expected_pins[1])
        self.assertEqual(claim.read_bytes(), actual_claim)
        repeated = self.cli("maintenance-review-supersede-claim", "--maintenance-originals", originals["path"],
            "--maintenance-originals-digest", originals["digest"], "--owner-instruction", instruction["path"],
            "--owner-instruction-digest", instruction["digest"], check=False)
        self.assertNotEqual(repeated.returncode, 0)
        self.maintenance_runtime_config.write_text(json.dumps({"scenario": "normal", "session": None}))
        second = self.base / "actual-fresh-maintenance-native-second"
        arguments = ["maintenance-review-dispatch", "--maintenance-originals", originals["path"],
            "--maintenance-originals-digest", originals["digest"], "--native-run-id", "offline-fresh-maintenance-second",
            "--native-executable", binary, "--native-executable-digest", digest(binary.read_bytes()),
            "--native-account-home", self.maintenance_account, "--evidence-directory", second,
            "--provider-configured", "--task-authorized"]
        dispatched = self.cli(*arguments, env=self.maintenance_native_environment(), timeout=90, check=False)
        self.assertEqual(dispatched.returncode, 0, dispatched.stderr)
        identity = {"source_genesis_digest": failed_repair["genesis_digest"],
                    "failure_digest": failed_repair["current_work"]["failure"]["event_digest"],
                    "classification_digest": failed_repair["current_work"]["classification"]["event_digest"],
                    "predecessor_claim_digest": digest(actual_claim),
                    "supersession_record_digest": superseded["supersession"]["digest"]}
        successor_claim = claim.parent / ("maintenance-native-" + canonical_digest(identity)[7:] + ".json")
        self.assertTrue(successor_claim.is_file())
        self.assertEqual(claim.read_bytes(), actual_claim)
        redirected = self.base / "must-not-dispatch-a-third-maintenance-generation"
        retry = list(arguments); retry[retry.index("--evidence-directory") + 1] = redirected
        retry[retry.index("--native-run-id") + 1] = "offline-fresh-maintenance-third"
        self.assertNotEqual(self.cli(*retry, env=self.maintenance_native_environment(), check=False).returncode, 0)
        self.assertFalse(redirected.exists())
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        assert_source_held()
        return second

    def maintenance_supersession_same_session_flow(self, *, failed_repair, originals, destination, claim,
                                                   actual_claim, binary, protected, assert_source_held):
        """A superseding dispatch that reuses the failed session is refused at acceptance."""
        refusal = self.cli("maintenance-review-accept", "--evidence-directory", destination, check=False)
        self.assertNotEqual(refusal.returncode, 0)
        self.assertIn("stated no verdict", refusal.stderr)
        instruction = self.maintenance_supersession_instruction(failed_repair)
        superseded = json.loads(self.cli("maintenance-review-supersede-claim",
            "--maintenance-originals", originals["path"], "--maintenance-originals-digest", originals["digest"],
            "--owner-instruction", instruction["path"], "--owner-instruction-digest", instruction["digest"]).stdout)
        self.assertEqual(superseded["generation"], 2)
        self.maintenance_runtime_config.write_text(json.dumps(
            {"scenario": "normal", "session": "supersede-reused-reviewer-session"}))
        second = self.base / "actual-fresh-maintenance-native-second"
        arguments = ["maintenance-review-dispatch", "--maintenance-originals", originals["path"],
            "--maintenance-originals-digest", originals["digest"], "--native-run-id", "offline-fresh-maintenance-second",
            "--native-executable", binary, "--native-executable-digest", digest(binary.read_bytes()),
            "--native-account-home", self.maintenance_account, "--evidence-directory", second,
            "--provider-configured", "--task-authorized"]
        dispatched = self.cli(*arguments, env=self.maintenance_native_environment(), timeout=90, check=False)
        self.assertEqual(dispatched.returncode, 0, dispatched.stderr)
        refused = self.cli("maintenance-review-accept", "--evidence-directory", second, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("reused the failed generation's reviewer session", refused.stderr)
        self.assertFalse((second / "correspondence.json").exists())
        self.assertFalse((second / "retained-runtime").exists())
        self.assertEqual(claim.read_bytes(), actual_claim)
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        assert_source_held()

    def maintenance_nested_transaction(self, *, repair_path, failed_repair, failed_repair_state,
            held_repair, source_ref, publication, prefix, environment, prepare, commit, publish,
            select, assert_source_held, mode, target_form="full-index",
            maintenance_padding=0, maintenance_transcript_final=None):
        """Actual managed publication and local native protocol; all model semantics remain synthetic."""
        source_checkout = self.repo
        core_scope = failed_repair["current_work"]["classification"]["evidence"]["repair_write_scope"]
        self.assertEqual(core_scope, ["allowed.txt"])
        scope = [*core_scope, "maintenance-supply.txt"]
        failed_patch = subprocess.check_output(["git", "diff", "--binary", "--full-index", self.source,
                                                "--", "allowed.txt"], cwd=source_checkout)
        assessed_options = (["--binary", "--full-index"] if target_form == "full-index"
                            else ["--no-ext-diff", "--no-textconv", "--binary"])
        foreign_patch = subprocess.check_output(["git", "diff", *assessed_options, self.source,
                                                 "--", "allowed.txt"], cwd=source_checkout)
        self.assertEqual(digest(failed_patch), failed_repair["current_work"]["failure"]["target_digest"])
        candidate_ref = self.maintenance_private(self.base / "exact-original-failed-maintenance-source.patch", failed_patch)
        source_ref_data = {"path": str(failed_repair_state), "digest": digest(failed_repair_state.read_bytes())}
        journal_path = Path(failed_repair["journal"]["path"])
        journal_ref = {"path": str(journal_path), "digest": digest(journal_path.read_bytes())}
        main_owner = self.maintenance_json("maintenance-original-owner", {
            "source": failed_repair["genesis_digest"], "scope": core_scope,
            "instruction": "Approve only the classified offline fixture maintenance product.",
            "proposal": "Preserve the exact stopped failure, requirements and original validation; no source retry or adoption.",
            "answer": {"maintenance": "explicitly-approved-offline-fixture"}})
        additional_owner = self.maintenance_json("maintenance-ancillary-owner", {
            "scope": scope, "extra": "maintenance-supply.txt", "parent": main_owner,
            "instruction": "Approve only the disclosed additional supply path in the same fixture transaction.",
            "proposal": "Original classified scope remains unchanged; the additional path needs this separate explicit approval.",
            "answer": {"ancillary": "explicitly-approved-offline-fixture"}})
        def owner_binding(reference, *, ancillary=False):
            return {"original": reference, "scope_field": ["scope"], "instruction_field": ["instruction"],
                    "proposal_field": ["proposal"], "answer_field": ["answer"],
                    "affirmative_answer": {"ancillary" if ancillary else "maintenance": "explicitly-approved-offline-fixture"},
                    "source_genesis_field": None if ancillary else ["source"],
                    "parent_field": ["parent"] if ancillary else None}
        plan = "docs/plan/active/005-accepted-maintenance.md"
        author, author_record = prepare("accepted-maintenance-author", "accepted-maintenance-author-owner", direct=True)
        source_text = (author / repair_path).read_text()
        self.assertIn("status: in_progress\n", source_text)
        (author / repair_path).write_text(source_text.replace("status: in_progress\n", "status: deferred\n"
            "completion_deferred_reason: hold the original classified failure during separately accepted maintenance\n", 1))
        maintenance_text = self.repair_proposal_content.replace("status: in_progress\n", "status: deferred\n"
            "completion_deferred_reason: offline parent-owned first implementation with original source evidence retained\n", 1)
        maintenance_text = re.sub(r"(?m)^primary_invariant: .+$", "primary_invariant: repair only the classified whitespace prerequisite", maintenance_text, count=1)
        self.assertIn("write_scope:\n  - allowed.txt\n", maintenance_text)
        maintenance_text = maintenance_text.replace("write_scope:\n  - allowed.txt\n", "write_scope:\n  - maintenance-supply.txt\n  - allowed.txt\n", 1)
        (author / plan).write_text(maintenance_text)
        index = author / "docs/plan/plan.md"
        index.write_text(index.read_text().replace(repair_path + "\tin_progress", repair_path + "\tdeferred")
                         + "005\t" + plan + "\tdeferred\n")
        commit(author, "Publish only the exact deferred accepted-maintenance fixture plan")
        publish("accepted-maintenance-author", "accepted-maintenance-author-owner", author, author_record, direct=True)
        assert_source_held()
        for path, original in held_repair.items():
            self.assertEqual(path.read_bytes(), original)
        maintenance, managed = prepare(plan, "accepted-maintenance-product-owner")
        if not INSTALLED_SCRIPTS:
            # Stage D-5R B5 follow-through round 8 (#136, Amendment
            # 19): the maintenance tree descends from the repair
            # lineage's core-only adoption (Amendment 14), whose
            # tree carries no wrapper, so the prior capture and the
            # actor load below have no plan-execution-state.py to
            # read. Install the layout-matched era pair at the actor
            # path in this tree's own publication lineage — scoped
            # to the maintenance assembly, not setup_policy-wide —
            # before the base the product diff is measured from.
            era_pair = (ERA_SCAFFOLDING if prefix.as_posix() == ".project-agent-workflow/scripts"
                        else ERA_ROOT_MANAGED)
            (maintenance / prefix / "plan-execution-state.py").write_bytes(
                (era_pair / "plan-execution-state.py").read_bytes())
            (maintenance / prefix / "execution-state-core.py").write_bytes(
                (era_pair / "execution-state-core.py").read_bytes())
            commit(maintenance, "Install the era pair at the accepted-maintenance actor path")
        base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=maintenance, text=True).strip()
        (maintenance / "allowed.txt").write_text("maintenance-safe intermediate\n")
        (maintenance / "maintenance-supply.txt").write_text("explicitly approved fixture supply\n")
        subprocess.run(["git", "add", "--intent-to-add", "--", *scope], cwd=maintenance, check=True, capture_output=True)
        patch = subprocess.check_output(["git", "diff", *assessed_options, base, "--", *scope], cwd=maintenance)
        target = digest(patch)
        prior = self.maintenance_prior_capture(maintenance, base, scope, target, plan)
        # Read fixture declarations, not a Root controller substituted for the installed actor.
        with chdir(maintenance):
            actor = load_state_module(maintenance / prefix / "plan-execution-state.py")
            reader = actor.necessity_reconstruction_module()
            admitted = reader.parse_manifest((maintenance / plan).read_text())
            focused_commands = reader.items(admitted, "focused_validation")
            authoritative_commands = reader.items(admitted, "validation")
        import shlex
        def validation(label, commands):
            declared = [{"argv": ["uv", "run", "--locked", *shlex.split(command)], "declared_command": command}
                        for command in commands]
            reference, capture = self.maintenance_capture_commands(label, maintenance, declared, {"target": target, "scope": scope})
            self.assertEqual(capture["exit_status"], 0)
            return {**reference, "target_field": ["target"], "scope_field": ["scope"]}
        focused = validation("maintenance-original-focused", focused_commands)
        authoritative = validation("maintenance-original-authoritative", authoritative_commands)
        product_commit = commit(maintenance, "Commit only the actual scoped accepted-maintenance fixture product")
        self.assertEqual(subprocess.check_output(["git", "diff", *assessed_options, base, product_commit,
                                                 "--", *scope], cwd=maintenance), patch)
        completed = (maintenance / plan).read_text().replace("- [ ] ", "- [x] ")
        completed = completed.replace("status: deferred\n", "status: in_progress\n", 1)
        completed = re.sub(r"(?m)^completion_deferred_reason:.*\n", "", completed)
        (maintenance / plan).write_text(completed + "- Parent actual original native/capture evidence is complete; publication/retirement remain mandatory.\n")
        index = maintenance / "docs/plan/plan.md"
        index.write_text(index.read_text().replace(plan + "\tdeferred", plan + "\tin_progress"))
        for name in ("complete-plan.sh", "finalize-active-plan.sh"):
            process = subprocess.run([str(maintenance / prefix / name), plan],
                cwd=maintenance, env=environment, text=True, capture_output=True)
            self.assertEqual(process.returncode, 0, process.stderr)
        rows = (maintenance / "docs/plan/checked.md").read_text().splitlines()
        archives = [line.split("\t")[1] for line in rows if "\t" in line and line.split("\t")[1].endswith(Path(plan).name)]
        self.assertEqual(len(archives), 1)
        archive = archives[0]
        closing = commit(maintenance, "Close only the accepted-maintenance fixture lifecycle")
        transport_owner = self.maintenance_json("maintenance-exact-transport-owner", {
            "source": failed_repair["genesis_digest"], "commit": closing, "source_ref": source_ref,
            "instruction": "Explicitly authorize this exact no-edit offline local publication transaction only.",
            "proposal": {"commit": closing, "source_ref": source_ref, "no_new_commit": True,
                         "no_source_restart_or_operational_permission": True},
            "answer": {"transport": "explicitly-approved-offline-fixture"}})
        transport, transported = prepare("accepted-maintenance-exact-transport", "accepted-maintenance-transport-owner", direct=True)
        advanced = subprocess.run(["git", "merge", "--ff-only", closing], cwd=transport, capture_output=True, text=True)
        self.assertEqual(advanced.returncode, 0, advanced.stderr)
        declaration = [{"argv": [sys.executable, "-B", str(transport / prefix / "manage-task-worktrees.py"),
            "publish", "--direct-task", "accepted-maintenance-exact-transport", "--owner-id",
            "accepted-maintenance-transport-owner", "--accepted-commit", closing],
            "declared_command": "normal exact-owner offline no-edit publication and transport retirement"}]
        publication_capture, publication_result = self.maintenance_capture_commands("maintenance-normal-publication", transport,
            declaration, {"owner": transport_owner, "accepted_commit": closing})
        self.assertEqual(publication_result["exit_status"], 0)
        self.assertFalse(transport.exists())
        declaration = [{"argv": [sys.executable, "-B", str(publication / prefix / "manage-task-worktrees.py"),
            "retire", plan, "--owner-id", "accepted-maintenance-product-owner"],
            "declared_command": "normal original accepted-maintenance implementation retirement"}]
        retirement_capture, retirement_result = self.maintenance_capture_commands("maintenance-normal-retirement", publication,
            declaration, {"owner": main_owner, "accepted_commit": closing})
        self.assertEqual(retirement_result["exit_status"], 0)
        self.assertFalse(maintenance.exists())
        assert_source_held()
        for path, original in held_repair.items():
            self.assertEqual(path.read_bytes(), original)
        record = {"schema_version": 1, "record_type": "accepted_maintenance_originals",
            "source_state": source_ref_data, "source_journal": journal_ref, "failed_candidate": candidate_ref,
            "product": {"base_commit": base, "product_commit": product_commit, "published_commit": closing,
                        "plan": plan, "checked": archive, "scope": scope, "target_digest": target,
                        "worktree": str(maintenance), "branch_ref": managed["branch_ref"]},
            "approval": owner_binding(main_owner),
            "ancillary_approvals": [{"approval": owner_binding(additional_owner, ancillary=True), "paths_field": ["extra"]}],
            "focused_validation": focused, "authoritative_validation": authoritative, "prior_assessment": prior,
            "publication": {"source_ref": source_ref,
                "publish": {"capture": publication_capture, "cwd": str(transport), "row": 1, "actor_commit": closing},
                "retire": {"capture": retirement_capture, "cwd": str(publication), "row": 1, "actor_commit": closing},
                "transport": {"original": transport_owner, "commit_field": ["commit"], "source_ref_field": ["source_ref"],
                    "source_genesis_field": ["source"], "instruction_field": ["instruction"], "proposal_field": ["proposal"],
                    "answer_field": ["answer"], "affirmative_answer": {"transport": "explicitly-approved-offline-fixture"}}}}
        originals = self.maintenance_json("actual-accepted-maintenance-originals", record)
        select(publication)
        if not INSTALLED_SCRIPTS:
            # Stage D-5R B5 follow-through round 8 (#136, Amendment
            # 19): the era programme in the segment below
            # authenticates its published modules against the
            # policy's adopted pin, and the lineage's governing pin
            # at this point is the repair phase's core-only
            # descendant, whose tree carries no wrapper. Publish an
            # era adoption for the maintenance segment (the era pin,
            # then the policy commit adopting it) and fast-forward
            # this checkout onto it, mirroring the checked
            # activation's era window (Amendment 14 item 3); the
            # segment's end re-adopts a core-only descendant before
            # its own fast-forward. (Consultation
            # 2026-12-13-stageD5-impl-b5-followthrough-r8-c3a-era-adoption,
            # option A.)
            era_adoption, era_adoption_record = prepare(
                "accepted-maintenance-era-adoption", "accepted-maintenance-era-owner", direct=True)
            (era_adoption / prefix / "plan-execution-state.py").write_bytes(
                (era_pair / "plan-execution-state.py").read_bytes())
            (era_adoption / prefix / "execution-state-core.py").write_bytes(
                (era_pair / "execution-state-core.py").read_bytes())
            # The era programme's dispatch reaches the maintenance
            # surface of repair_validation, which the live narrowed
            # copy no longer carries (B5 pruned it by reachability
            # from the retained consumers); the era pin publishes
            # the un-narrowed era copy at the layout's path, as in
            # maintenance_native_support's closure. The exit
            # adoption below restores the live copy.
            era_validation = (era_adoption / prefix / "repair_validation.py"
                              if prefix.as_posix() == ".project-agent-workflow/scripts"
                              else era_adoption / prefix / "project_workflow/repair_validation.py")
            era_validation.parent.mkdir(parents=True, exist_ok=True)
            era_validation.write_bytes((ERA_SCAFFOLDING / "repair_validation.py").read_bytes())
            # The maintenance assembly's own lineage already
            # carries the era pair (its actor install above), so
            # the install commit exists only where the bytes
            # actually change; the pin is the worktree's HEAD
            # either way.
            pending = subprocess.check_output(["git", "status", "--porcelain"], cwd=era_adoption, text=True)
            maintenance_era_pin = (commit(era_adoption, "Publish the era closure for the accepted-maintenance programme")
                                   if pending.strip() else subprocess.check_output(
                                       ["git", "rev-parse", "HEAD"], cwd=era_adoption, text=True).strip())
            era_policy_path = era_adoption / "docs/agent/delegation-policy.json"
            era_policy = json.loads(era_policy_path.read_bytes())
            era_policy["controller_adoption_commit"] = maintenance_era_pin
            era_policy_path.write_text(json.dumps(era_policy))
            commit(era_adoption, "Adopt the era closure for the accepted-maintenance programme")
            publish("accepted-maintenance-era-adoption", "accepted-maintenance-era-owner",
                    era_adoption, era_adoption_record, direct=True)
            advanced = subprocess.run(["git", "merge", "--ff-only", source_ref],
                                      cwd=publication, capture_output=True, text=True)
            self.assertEqual(advanced.returncode, 0, advanced.stderr)
        # Stage D-5R B5 follow-through round 8 (#136, Amendment 19):
        # the segment below is the era maintenance programme --
        # originals check, dispatch, acceptance, supersession --
        # whose commands only the era wrapper serves, and the
        # wrapper executes only beside the era core. The publication
        # checkout's committed core is the live one (its lineage is
        # not changed), so the era core is overlaid in its working
        # tree for this segment only and the driver points at the
        # era wrapper; the saved live bytes and the core driver are
        # restored in the finally, on every exit, before the fresh
        # source execution's live-core flows resume. (Consultation
        # 2026-12-13-stageD5-impl-b5-followthrough-r8-c3a-era-window,
        # option A.)
        era_window_core = publication / prefix / "execution-state-core.py"
        era_window_saved = era_window_core.read_bytes()
        era_window_driver = self.driver
        if not INSTALLED_SCRIPTS:
            era_window_core.write_bytes(
                ((ERA_SCAFFOLDING if prefix.as_posix() == ".project-agent-workflow/scripts"
                  else ERA_ROOT_MANAGED) / "execution-state-core.py").read_bytes())
            self.driver = publication / prefix / "plan-execution-state.py"
        try:
            protected = {path: path.read_bytes() for path in (failed_repair_state, journal_path, self.f.registry)}
            with chdir(publication):
                pointer = STATE_MODULE.necessity_index(publication)
            protected[pointer] = pointer.read_bytes()
            claim_key = canonical_digest({"source_genesis_digest": failed_repair["genesis_digest"],
                "failure_digest": failed_repair["current_work"]["failure"]["event_digest"],
                "classification_digest": failed_repair["current_work"]["classification"]["event_digest"]})
            claim = failed_repair_state.parent / ("maintenance-native-" + claim_key[7:] + ".json")
            checked = json.loads(self.cli("maintenance-originals-check", "--maintenance-originals", originals["path"],
                                         "--maintenance-originals-digest", originals["digest"]).stdout)
            self.assertTrue(checked["fresh_native_review_required"])
            self.assertFalse(claim.exists())
            self.assertEqual({path: path.read_bytes() for path in protected}, protected)
            unsafe_owner = self.maintenance_json("unsafe-maintenance-owner",
                                                 json.loads(Path(main_owner["path"]).read_bytes()))
            Path(unsafe_owner["path"]).chmod(0o644)
            for label, mutate in (
                ("wrong-target", lambda item: item["product"].update(target_digest=digest("another target"))),
                ("foreign-product-target", lambda item: item["product"].update(target_digest=digest(foreign_patch))),
                ("unapproved-path", lambda item: item["product"]["scope"].append("unapproved.txt")),
                ("missing-ancillary", lambda item: item.update(ancillary_approvals=[])),
                ("foreign-source", lambda item: item["source_state"].update(path=str(self.base / "foreign-source.json"))),
                ("changed-validation", lambda item: item["authoritative_validation"].update(target_field=["missing-original-target"])),
                ("wrong-publication", lambda item: item["publication"].update(source_ref="refs/heads/another-source")),
                ("changed-runtime", lambda item: item["prior_assessment"]["process"].update(digest=digest("changed actual runtime evidence"))),
                ("changed-retained-history", lambda item: item["source_journal"].update(digest=digest("changed source history"))),
                ("unsafe-original", lambda item: item["approval"].update(original=unsafe_owner)),
            ):
                altered = json.loads(json.dumps(record)); mutate(altered)
                rejected = self.maintenance_json("rejected-maintenance-" + label, altered)
                process = self.cli("maintenance-originals-check", "--maintenance-originals", rejected["path"],
                                   "--maintenance-originals-digest", rejected["digest"], check=False)
                self.assertNotEqual(process.returncode, 0, label)
                self.assertFalse(claim.exists())
                self.assertEqual({path: path.read_bytes() for path in protected}, protected)
            config = {"scenario": mode, "session": "nested-repair-independent-diagnosis" if mode == "reuse-session" else None}
            if mode in ("supersede", "supersede-pin-advance"):
                config["scenario"] = "no-verdict"
            elif mode == "supersede-verdict":
                config["scenario"] = "verdict-high"
            elif mode == "supersede-same-session":
                config["scenario"] = "no-verdict"
                config["session"] = "supersede-reused-reviewer-session"
            if maintenance_padding:
                config["padding_bytes"] = maintenance_padding
            if maintenance_transcript_final is not None:
                config["transcript_final_message"] = maintenance_transcript_final
            self.maintenance_runtime_config.write_text(json.dumps(config))
            binary = Path(shutil.which("bash", path=os.defpath)).resolve()
            destination = self.base / "actual-fresh-maintenance-native"
            arguments = ["maintenance-review-dispatch", "--maintenance-originals", originals["path"],
                "--maintenance-originals-digest", originals["digest"], "--native-run-id", "offline-fresh-maintenance",
                "--native-executable", binary, "--native-executable-digest", digest(binary.read_bytes()),
                "--native-account-home", self.maintenance_account, "--evidence-directory", destination,
                "--provider-configured", "--task-authorized"]
            dispatched = self.cli(*arguments, env=self.maintenance_native_environment(), timeout=90, check=False)
            diagnostics = {}
            if dispatched.returncode:
                for name in ("process.json", "stderr.txt", "stdout.jsonl"):
                    path = destination / name
                    if path.is_file():
                        diagnostics[name] = path.read_text(errors="replace")
            self.assertEqual(dispatched.returncode, 0, dispatched.stderr + "\n" + json.dumps(diagnostics, sort_keys=True))
            self.assertTrue(claim.is_file())
            actual_claim = claim.read_bytes()
            if mode == "supersede-verdict":
                refusal = self.cli("maintenance-review-accept", "--evidence-directory", destination, check=False)
                self.assertNotEqual(refusal.returncode, 0)
                self.assertIn("findings remain unresolved", refusal.stderr)
                self.assertFalse((destination / "correspondence.json").exists())
                instruction = self.maintenance_supersession_instruction(failed_repair)
                refused = self.cli("maintenance-review-supersede-claim", "--maintenance-originals", originals["path"],
                    "--maintenance-originals-digest", originals["digest"], "--owner-instruction", instruction["path"],
                    "--owner-instruction-digest", instruction["digest"], check=False)
                self.assertNotEqual(refused.returncode, 0)
                self.assertFalse(self.maintenance_supersession_path_for(claim, failed_repair).exists())
                self.assertEqual(claim.read_bytes(), actual_claim)
                self.assertEqual({path: path.read_bytes() for path in protected}, protected)
                assert_source_held()
                return False
            if mode == "supersede-same-session":
                self.maintenance_supersession_same_session_flow(
                    failed_repair=failed_repair, originals=originals, destination=destination,
                    claim=claim, actual_claim=actual_claim, binary=binary, protected=protected,
                    assert_source_held=assert_source_held)
                return False
            if mode == "supersede-pin-advance":
                def advance_adoption_pin(label):
                    adoption, adoption_record = prepare(label, label + "-owner", direct=True)
                    subprocess.run(["git", "commit", "--allow-empty", "-qm",
                                    "Advance only the offline maintenance adoption target"],
                                   cwd=adoption, check=True, capture_output=True)
                    target = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=adoption, text=True).strip()
                    advanced_path = adoption / "docs/agent/delegation-policy.json"
                    advanced_policy = json.loads(advanced_path.read_bytes())
                    advanced_policy["controller_adoption_commit"] = target
                    advanced_path.write_text(json.dumps(advanced_policy))
                    commit(adoption, "Publish only the advanced offline maintenance adoption pin")
                    publish(label, label + "-owner", adoption, adoption_record, direct=True)
                    return target
                predecessor_pin = json.loads(actual_claim)["packet"]["adopted_control_commit"]
                successor_pin = advance_adoption_pin("maintenance-adoption-advance-one")
                self.assertNotEqual(successor_pin, predecessor_pin)
                # Rewriting the retained packet's pin to the advanced value
                # breaks the claim's packet-digest binding, so supersession
                # refuses and writes no record; the original claim is restored
                # byte for byte before the genuine supersession below.
                forged = json.loads(actual_claim)
                forged["packet"]["adopted_control_commit"] = successor_pin
                claim.write_bytes((json.dumps(forged, sort_keys=True, indent=2) + "\n").encode())
                try:
                    instruction = self.maintenance_supersession_instruction(
                        failed_repair, label="maintenance-supersession-forged-claim-instruction")
                    refused = self.cli("maintenance-review-supersede-claim", "--maintenance-originals", originals["path"],
                        "--maintenance-originals-digest", originals["digest"], "--owner-instruction", instruction["path"],
                        "--owner-instruction-digest", instruction["digest"], check=False)
                    self.assertNotEqual(refused.returncode, 0)
                    self.assertFalse(self.maintenance_supersession_path_for(claim, failed_repair).exists())
                finally:
                    claim.write_bytes(actual_claim)
                destination = self.maintenance_supersession_flow(
                    failed_repair=failed_repair, originals=originals, destination=destination,
                    claim=claim, actual_claim=actual_claim, binary=binary, protected=protected,
                    assert_source_held=assert_source_held,
                    expected_pins=(predecessor_pin, successor_pin))
                # Adoption advances once more after the superseding dispatch;
                # the acceptance below still verifies the second generation
                # under its own recorded pin (the symmetric substitution).
                advance_adoption_pin("maintenance-adoption-advance-two")
            elif mode == "supersede":
                destination = self.maintenance_supersession_flow(
                    failed_repair=failed_repair, originals=originals, destination=destination,
                    claim=claim, actual_claim=actual_claim, binary=binary, protected=protected,
                    assert_source_held=assert_source_held)
            elif mode != "normal":
                refusal = self.cli("maintenance-review-accept", "--evidence-directory", destination, check=False)
                self.assertNotEqual(refusal.returncode, 0)
                self.assertFalse((destination / "correspondence.json").exists())
                self.assertFalse((destination / "retained-runtime").exists())
                self.assertEqual({path: path.read_bytes() for path in protected}, protected)
                redirected = self.base / "must-not-resend-maintenance"
                retry = list(arguments); retry[retry.index("--evidence-directory") + 1] = redirected
                self.assertNotEqual(self.cli(*retry, env=self.maintenance_native_environment(), check=False).returncode, 0)
                self.assertFalse(redirected.exists())
                self.assertEqual(claim.read_bytes(), actual_claim)
                assert_source_held()
                return False
            accepted = json.loads(self.cli("maintenance-review-accept", "--evidence-directory", destination).stdout)["correspondence"]
            self.maintenance_correspondence = accepted
            with chdir(publication):
                registry = STATE_MODULE.read_reviewer_registry(self.f.registry)
            correspondence = json.loads(Path(accepted["path"]).read_bytes())
            self.assertEqual(correspondence["core"]["observed_counts"],
                             {"review_requests": 2 if mode in ("supersede", "supersede-pin-advance") else 1,
                              "formal_reviews": 1})
            entry = registry["reviewers"][correspondence["core"]["reviewer_session_digest"]]
            self.assertEqual(entry["record_type"], "accepted_maintenance_review_admission")
            self.assertNotIn("execution_genesis_digest", entry)
            self.assertEqual({path: path.read_bytes() for path in protected if path != self.f.registry},
                             {path: raw for path, raw in protected.items() if path != self.f.registry})
            registry_after = self.f.registry.read_bytes()
            self.cli("maintenance-review-accept", "--evidence-directory", destination)
            self.assertEqual(self.f.registry.read_bytes(), registry_after)
            activation, prepared = prepare("accepted-maintenance-source-activation", "accepted-maintenance-source-activation-owner", direct=True)
            text = (activation / repair_path).read_text().replace("status: deferred\n", "status: in_progress\n", 1)
            text = re.sub(r"(?m)^completion_deferred_reason:.*\n", "", text)
            (activation / repair_path).write_text(text)
            index = activation / "docs/plan/plan.md"
            index.write_text(index.read_text().replace(repair_path + "\tdeferred", repair_path + "\tin_progress"))
            commit(activation, "Activate only the unchanged original repair with actual accepted-maintenance correspondence")
            publish("accepted-maintenance-source-activation", "accepted-maintenance-source-activation-owner", activation, prepared, direct=True)
            if not INSTALLED_SCRIPTS:
                # Amendment 19: the era-governed segment is over.
                # Re-adopt a core-only descendant built on the
                # post-activation tip (live core restored, wrapper
                # dropped), so the fast-forward below lands this
                # checkout on the core-only lineage and the fresh
                # source execution binds that policy (Amendment 14
                # item 4, mirrored).
                core_adoption, core_adoption_record = prepare(
                    "accepted-maintenance-core-adoption", "accepted-maintenance-core-owner", direct=True)
                (core_adoption / prefix / "execution-state-core.py").write_bytes(
                    (ROOT / "scripts/execution-state-core.py").read_bytes()
                    if prefix.as_posix() == "scripts" else
                    (ROOT / "template/.project-agent-workflow/scripts/execution-state-core.py").read_bytes())
                # Restore the live repair validation beside the
                # live core: the era pin above published the
                # un-narrowed era copy for the maintenance
                # programme, and the core-only lineage the fresh
                # source execution reads must publish the same
                # narrowed copy every other core-only pin carries.
                live_validation = (core_adoption / prefix / "repair_validation.py"
                                   if prefix.as_posix() == ".project-agent-workflow/scripts"
                                   else core_adoption / prefix / "project_workflow/repair_validation.py")
                live_validation.write_bytes(
                    (ROOT / "template/.project-agent-workflow/scripts/repair_validation.py").read_bytes()
                    if prefix.as_posix() == ".project-agent-workflow/scripts" else
                    (ROOT / "scripts/project_workflow/repair_validation.py").read_bytes())
                (core_adoption / prefix / "plan-execution-state.py").unlink()
                maintenance_core_pin = commit(core_adoption, "Publish the core-only descendant after the accepted-maintenance programme")
                core_policy_path = core_adoption / "docs/agent/delegation-policy.json"
                core_policy = json.loads(core_policy_path.read_bytes())
                core_policy["controller_adoption_commit"] = maintenance_core_pin
                core_policy_path.write_text(json.dumps(core_policy))
                commit(core_adoption, "Adopt the core-only descendant after the accepted-maintenance programme")
                publish("accepted-maintenance-core-adoption", "accepted-maintenance-core-owner",
                        core_adoption, core_adoption_record, direct=True)
            failed_product = (source_checkout / "allowed.txt").read_bytes()
            subprocess.run(["git", "stash", "push", "-m", "Retain the exact classified maintenance-source candidate", "--", "allowed.txt"],
                           cwd=source_checkout, check=True, capture_output=True)
            retained = subprocess.check_output(["git", "rev-parse", "refs/stash"], cwd=source_checkout, text=True).strip()
            self.assertEqual(subprocess.check_output(["git", "show", retained + ":allowed.txt"], cwd=source_checkout), failed_product)
            advanced = subprocess.run(["git", "merge", "--ff-only", source_ref], cwd=source_checkout, capture_output=True, text=True)
            self.assertEqual(advanced.returncode, 0, advanced.stderr)
            resumed = subprocess.run([sys.executable, "-B", str(source_checkout / prefix / "manage-task-worktrees.py"),
                "resume", repair_path, "--owner-id", "versioned-repair-owner"], cwd=source_checkout,
                env=environment, capture_output=True, text=True)
            self.assertEqual(resumed.returncode, 0, resumed.stderr)
        finally:
            if not INSTALLED_SCRIPTS:
                era_window_core.write_bytes(era_window_saved)
            self.driver = era_window_driver
        select(source_checkout)
        self.state, self.lifecycle, self.run_id = self.base / "fresh-maintenance-source.json", self.base / "fresh-maintenance-lifecycle.json", "actual-fresh-maintenance-source"
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source_checkout, text=True).strip()
        init_arguments = ["init", self.state, "--run-id", self.run_id, "--plan", repair_path,
            "--plan-digest", digest((source_checkout / repair_path).read_bytes()), "--source-head", self.source,
            "--primary-invariant-digest", failed_repair["primary_invariant_digest"], "--lifecycle-state", self.lifecycle,
            "--implementation-mode", "parent_direct", "--reviewer-registry", self.f.registry,
            "--execution-policy", "docs/agent/delegation-policy.json", "--execution-policy-commit", self.source,
            "--maintenance-correspondence", accepted["path"], "--maintenance-correspondence-digest", accepted["digest"]]
        plan_path = source_checkout / repair_path
        plan_bytes = plan_path.read_bytes()
        registry_before_resume = self.f.registry.read_bytes()
        for label, changed in (
            ("requirements", plan_bytes.replace(b"acceptance:\n", b"acceptance:\n  - Replace an original requirement without owner authority.\n", 1)),
            ("validation", plan_bytes.replace(b"validation:\n", b"validation:\n  - false\n", 1)),
            ("scope", plan_bytes.replace(b"write_scope:\n", b"write_scope:\n  - unauthorized.txt\n", 1)),
        ):
            self.assertNotEqual(changed, plan_bytes)
            plan_path.write_bytes(changed)
            try:
                attempted = list(init_arguments)
                attempted[attempted.index("--plan-digest") + 1] = digest(changed)
                refusal = self.cli(*attempted, check=False)
                self.assertNotEqual(refusal.returncode, 0, label)
                self.assertFalse(self.state.exists())
                self.assertFalse(self.lifecycle.exists())
                self.assertEqual(pointer.read_bytes(), protected[pointer])
                self.assertEqual(failed_repair_state.read_bytes(), protected[failed_repair_state])
                self.assertEqual(journal_path.read_bytes(), protected[journal_path])
                self.assertEqual(self.f.registry.read_bytes(), registry_before_resume)
            finally:
                plan_path.write_bytes(plan_bytes)
        self.cli(*init_arguments)
        fresh = self.snapshot()
        self.assertEqual(fresh["prior_execution"]["genesis_digest"], failed_repair["genesis_digest"])
        self.assertEqual(fresh["prior_execution"]["transition"]["kind"], "accepted_maintenance_resume")
        self.assertEqual(failed_repair_state.read_bytes(), protected[failed_repair_state])
        self.assertEqual(journal_path.read_bytes(), protected[journal_path])
        self.assertEqual(fresh["prior_execution"]["cumulative_known"]["formal_reviews"],
            failed_repair["current_work"]["formal_reviews"] + failed_repair["prior_execution"]["cumulative_known"]["formal_reviews"] + 1)
        self.assertEqual(fresh["execution_policy"]["value"]["unknown_historical_consumption"],
                         failed_repair["execution_policy"]["value"]["unknown_historical_consumption"])
        assert_source_held()
        return True

    def seed_legacy_repair_control(self, scripts):
        """An executable offline compatibility baseline, not a released-version claim."""
        # Stage D-5R B5 (#136): the fixture's driver copy is the core;
        # the legacy baseline's restructuring tool is pinned era bytes.
        if not INSTALLED_SCRIPTS:
            shutil.copy2(ERA_SCAFFOLDING / "restructure-plan.py", scripts / "restructure-plan.py")
        fixture_api = load_state_module(scripts / "execution-state-core.py")
        helper = next(path for _relative, path in fixture_api.necessity_control_paths(self.repo)
                      if path.name == "repair_validation.py")
        replacements = {
            scripts / "restructure-plan.py": ("validate_schema_three_spec", "operation in REPAIR_OPERATIONS",
                                              "RestructureError", "Published fixture control does not support repair metadata yet"),
            helper: ("verify_transition", "reference is None", "api.StateError",
                     "changed controller policy has no explicit corrected-repair transition"),
        }
        for path, (function, condition, error_type, message) in replacements.items():
            tree = ast.parse(path.read_bytes())
            selected = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == function)
            branch = next(node for node in selected.body if isinstance(node, ast.If) and ast.unparse(node.test) == condition)
            branch.body = ast.parse(f"raise {error_type}({message!r})").body
            path.write_text(ast.unparse(ast.fix_missing_locations(tree)) + "\n")

    def setup_policy(self, *, generated=False, owner=True, adopted=True, validation=None, single=False,
                     legacy_repair_control=False):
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
        if legacy_repair_control:
            self.seed_legacy_repair_control(self.repo / (".project-agent-workflow/scripts" if generated else "scripts"))
        policy_source = (INSTALLED_SCRIPTS.parent.parent / "docs/agent/delegation-policy.json"
                         if INSTALLED_SCRIPTS else ROOT / "template/docs/agent/delegation-policy.json.jinja")
        self.policy = json.loads(policy_source.read_text())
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

    def promoted_worktree_fixture(self, *, generated=False, legacy_repair_control=False, large_repair_source=False):
        self.setup_policy(generated=generated, validation=["git diff --check"],
                          legacy_repair_control=legacy_repair_control)
        if legacy_repair_control:
            self.f.plan.write_text(self.f.plan.read_text() + "- Published offline compatibility baseline precedes source admission.\n")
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
        if large_repair_source:
            if "\n## Validation Notes\n" not in successor["content"]:
                successor["content"] += "\n## Validation Notes\n\n"
            successor["content"] += "Original source observation remains unchanged.\n" * 5400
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
        self.assertEqual(self.gate("repair_plan").returncode, 0)

    def historical_misplaced_selector(self, *, generated=False, commands=None):
        self.confirmed_repair_failure(generated=generated)
        return self.append_historical_repair_declaration(commands)

    def append_historical_repair_declaration(self, commands=None):
        self.review(["Medium"], session="later-review-does-not-replace-confirmed-diagnosis")
        evidence = self.repair_classification()
        evidence["repair_validation"] = commands if commands is not None else [
            "python3 tests/test-repair-diagnostic.py DiagnosticCase.test_product", "git diff --check"]
        # Build a retained pre-precheck record with the unchanged historical
        # reducer, not by providing a bypass to the new operational CLI.
        with chdir(self.repo):
            controller = load_state_module(self.driver)
            state = controller.read_state(self.state)
            event = controller.necessity_new_event(state, SimpleNamespace(event_id="retained-old-classification"),
                "repair_classification", self.target(), evidence)
            controller.necessity_append(self.state, state, event)
        return evidence

    def install_adopted_fixture(self, *, generated=False):
        source_checkout = self.repo
        installation = self.base / "adopted-controller"
        subprocess.run(["git", "worktree", "add", "--quiet", "--detach", str(installation), "HEAD"],
                       cwd=source_checkout, check=True)
        self.repo = installation
        self.f.repo = installation
        prefix = ".project-agent-workflow/scripts" if generated else "scripts"
        self.driver = installation / prefix / "execution-state-core.py"
        self.policy_file = installation / "docs/agent/delegation-policy.json"
        self.policy = json.loads(self.policy_file.read_text())
        self.policy["controller_adoption_commit"] = self.source
        self.policy_file.write_text(json.dumps(self.policy))
        self.commit("Owner-selected offline controller adoption, independent of frozen source")
        return source_checkout

    def test_correction_requires_live_original_promoted_task_custody(self):
        self.make_repair_diagnostic()
        context = self.promoted_worktree_fixture()
        self.confirm_current_repair_failure()
        self.append_historical_repair_declaration()
        protected = self.retained_repair_inputs()
        ownership = self.ownership.read_bytes()
        self.assertNotEqual(json.loads(ownership)["task"]["identity"]["path"], self.snapshot()["plan_path"])
        source_checkout = self.install_adopted_fixture()
        arguments = ("correct-repair-validation", self.state, "--run-id", self.run_id,
                     "--event-id", "promoted-source-correction", "--source-worktree", source_checkout)
        expired = json.loads(ownership)
        expired["owner"]["lease_expires_at"] = int(time.time()) - 1
        self.ownership.write_text(json.dumps(context["guard"].add_content_digest(expired)))
        try:
            self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
            self.assertFalse(self.state.with_name(self.state.name + ".repair-validation-correction.json").exists())
            self.assertFalse(self.state.with_name(self.state.name + ".repair-validation-correction.patch").exists())
            self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        finally:
            self.ownership.write_bytes(ownership)
        corrected = json.loads(self.cli(*arguments).stdout)
        evidence = json.loads(Path(corrected["path"]).read_bytes())["evidence"]
        self.assertEqual(evidence["source_checkout"], str(source_checkout))
        self.assertEqual(evidence["source_custody_digest"], canonical_digest(json.loads(ownership)))
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        self.assertEqual(self.ownership.read_bytes(), ownership)

    def test_correction_refuses_foreign_stale_changed_authority_and_wrong_orphan(self):
        self.historical_misplaced_selector()
        protected = self.retained_repair_inputs()
        source_checkout = self.install_adopted_fixture()
        arguments = ["correct-repair-validation", self.state, "--run-id", self.run_id,
                     "--event-id", "recover-source-correction", "--source-worktree", source_checkout]
        record = self.state.with_name(self.state.name + ".repair-validation-correction.json")
        patch = self.state.with_name(self.state.name + ".repair-validation-correction.patch")
        foreign = self.base / "foreign-repository"
        foreign.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=foreign, check=True)
        alias = self.base / "source-alias"
        alias.symlink_to(source_checkout, target_is_directory=True)
        for wrong_source in (foreign, alias):
            with self.subTest(source=wrong_source):
                wrong = [*arguments[:-1], wrong_source]
                self.assertNotEqual(self.cli(*wrong, check=False).returncode, 0)
                self.assertFalse(record.exists())
                self.assertFalse(patch.exists())
        product = source_checkout / "allowed.txt"
        original_product = product.read_bytes()
        product.write_text("different retained target \n")
        try:
            self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
            self.assertFalse(patch.exists())
        finally:
            product.write_bytes(original_product)
        plan = self.repo / self.snapshot()["plan_path"]
        original_plan = plan.read_bytes()
        plan.write_bytes(original_plan.replace(b"Test acceptance.", b"A different acceptance."))
        try:
            self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
            self.assertFalse(patch.exists())
        finally:
            plan.write_bytes(original_plan)
        patch.write_bytes(b"another candidate's orphan patch\n")
        patch.chmod(0o600)
        self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
        self.assertFalse(record.exists())
        self.assertEqual(patch.read_bytes(), b"another candidate's orphan patch\n")
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        retained_patch = subprocess.check_output(["git", "--no-optional-locks", "diff", "--binary", "--full-index",
                                                 self.source, "--", "allowed.txt"], cwd=source_checkout)
        patch.write_bytes(retained_patch)
        corrected = json.loads(self.cli(*arguments).stdout)
        self.assertEqual(corrected["repair_validation"], ["git diff --check"])
        self.assertEqual(patch.read_bytes(), retained_patch)
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)

    def test_correction_never_replaces_an_arbitrary_historical_command(self):
        self.historical_misplaced_selector(commands=["python3 -c 'print(1)'", "git diff --check"])
        protected = self.retained_repair_inputs()
        source_checkout = self.install_adopted_fixture()
        refused = self.cli("correct-repair-validation", self.state, "--run-id", self.run_id,
                           "--event-id", "not-a-diagnostic", "--source-worktree", source_checkout, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse(self.state.with_name(self.state.name + ".repair-validation-correction.json").exists())
        self.assertFalse(self.state.with_name(self.state.name + ".repair-validation-correction.patch").exists())
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)

    def test_corrected_repair_retains_source_and_refuses_duplicate_or_missing_patch(self):
        self.exercise_corrected_repair(generated=INSTALLED_SCRIPTS is not None)

    def test_generated_corrected_repair_composes_with_installed_authoring(self):
        self.exercise_corrected_repair(generated=True)

    def exercise_corrected_repair(self, *, generated):
        self.historical_misplaced_selector(generated=generated)
        self.assertEqual(json.loads(self.cli("current-work").stdout)["current_work"]["classification"]["evidence"]["repair_validation"][0],
            "python3 tests/test-repair-diagnostic.py DiagnosticCase.test_product")
        source_checkout = self.repo
        protected = self.retained_repair_inputs()
        source_index = Path(subprocess.check_output(
            ["git", "rev-parse", "--git-path", "index"], cwd=source_checkout, text=True).strip())
        if not source_index.is_absolute():
            source_index = source_checkout / source_index
        index_bytes = source_index.read_bytes()
        self.install_adopted_fixture(generated=generated)
        for checkout in (source_checkout, self.repo):
            plan = checkout / "docs/plan/active/001-test.md"
            text = plan.read_text().replace("status: in_progress\n", "status: deferred\n")
            if checkout == source_checkout:
                text = text.replace("status: deferred\n",
                    "status: deferred\ncompletion_deferred_reason: independently classified repair\n")
            plan.write_text(text + "- Parent recorded the repair stop before correction.\n")
            active = checkout / "docs/plan/plan.md"
            active.write_text(active.read_text().replace(
                "001\tdocs/plan/active/001-test.md\tin_progress",
                "001\tdocs/plan/active/001-test.md\tdeferred"))
        self.commit("Publish parent-recorded repair deferral before correction")
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["current_work"]["classification"]["event_digest"],
                         self.snapshot()["current_work"]["classification"]["event_digest"])
        policy_file, policy = self.policy_file, self.policy
        arguments = ("correct-repair-validation", self.state, "--run-id", self.run_id,
                     "--event-id", "immutable-correction", "--source-worktree", source_checkout)
        for checkout in (source_checkout, self.repo):
            plan = checkout / "docs/plan/active/001-test.md"
            original = plan.read_text()
            mutations = {
                "acceptance": original.replace("Test acceptance.", "Changed acceptance."),
                "original_note": original.replace("Original stopped-source observation.", "Rewritten original observation."),
                "replan": original.replace("status: deferred\n", "status: deferred\nreplan_reason_codes:\n  - scope_drift\n"),
                "shelving": original.replace("status: deferred\n", "status: deferred\nshelved_reason: changed\n"),
            }
            for name, changed in mutations.items():
                with self.subTest(checkout=checkout.name, boundary=name):
                    try:
                        plan.write_text(changed)
                        self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
                        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
                        self.assertFalse(self.state.with_name(self.state.name + ".repair-validation-correction.json").exists())
                    finally:
                        plan.write_text(original)
        # The installation has no candidate diff and cannot stand in for it.
        wrong_source = list(arguments)
        wrong_source[-1] = self.repo
        self.assertNotEqual(self.cli(*wrong_source, check=False).returncode, 0)
        corrected = json.loads(self.cli(*arguments).stdout)
        self.assertEqual(corrected["authority"], "separate_repair_only")
        self.assertEqual(corrected["repair_validation"], ["git diff --check"])
        self.assertEqual(corrected["focused_validation"],
                         ["python3 tests/test-repair-diagnostic.py DiagnosticCase.test_product"])
        self.assertEqual({path: path.read_bytes() for path in protected}, protected)
        self.assertEqual(source_index.read_bytes(), index_bytes)
        record = Path(corrected["path"])
        record_bytes = record.read_bytes()
        self.assertNotEqual(self.cli(*arguments, check=False).returncode, 0)
        self.assertEqual(record.read_bytes(), record_bytes)
        self.assertEqual(self.gate("repair_plan").returncode, 0)
        self.assertNotEqual(self.gate("execution").returncode, 0)
        # Later source edits do not replace the retained classified patch.
        (source_checkout / "allowed.txt").write_text("later source bytes\n")
        recovered = json.loads(self.cli("current-work").stdout)
        self.assertEqual(recovered["repair_validation_correction"]["digest"], corrected["digest"])
        patch = self.state.with_name(self.state.name + ".repair-validation-correction.patch")
        saved_patch = patch.read_bytes()
        patch.unlink()
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
        self.assertNotEqual(self.gate("repair_plan").returncode, 0)
        patch.write_bytes(saved_patch)
        patch.chmod(0o600)
        self.assertEqual(self.gate("repair_plan").returncode, 0)
        # A later separately adopted descendant must not reinterpret the saved
        # C1 policy using today's C2 working bytes or require replacing history.
        policy["controller_adoption_commit"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        policy_file.write_text(json.dumps(policy))
        self.commit("Owner-selected second offline descendant adoption")
        self.assertEqual(json.loads(self.cli("current-work").stdout)["repair_validation_correction"]["digest"], corrected["digest"])
        self.assertEqual(self.gate("repair_plan").returncode, 0)
        self.assertEqual(record.read_bytes(), record_bytes)
        self.compose_corrected_repair(corrected, generated=generated, original_inputs=protected)

    def compose_corrected_repair(self, correction, *, generated, original_inputs):
        profile = "generated" if generated else "root"
        cases = json.loads((ROOT / "tests/fixtures/plan-authoring/cases.json").read_text())["cases"]
        document = next(case["input"] for case in cases if case["expect"] == "accept" and case["input"]["profile"] == "root")
        document["profile"] = profile
        document["primary_invariant"] = "one invariant"
        document["summary"] = "Repair the classified offline fixture"
        document["summary_ja"] = "隔離fixtureの確認済み欠陥を修復する。"
        document["feasibility_evidence"] = [{"kind": "reproduced_defect",
            "evidence": "Actual git diff --check rejects the fixture's trailing whitespace."}]
        document["write_paths"][0]["path"] = "allowed.txt"
        document["witnesses"][0].update(command=correction["focused_validation"][0],
            claim="The actual unittest diagnostic checks the repaired fixture value.")
        document["witnesses"][1].update(command=correction["repair_validation"][0],
            claim="The actual diff check rejects whitespace defects in the repair.")
        document["completion_conditions"][0]["text"] = "The classified fixture contains the exact repaired value."
        document["acceptance_items"][0]["text"] = "The repaired value passes the actual focused diagnostic."
        document["acceptance_items"][1]["text"] = "The repair diff has no whitespace errors."
        document["requirements"][0]["text"] = "Repair the independently classified fixture defect."
        document["context_files"] = ["AGENTS.md"]
        document["validation"] = correction["repair_validation"]
        document["decisions"] = ["Preserve validation roles and bind the explicit existing invariant."]
        document["tasks"] = ["Repair the classified fixture value."]
        if generated:
            for key in ("implementation_tier", "implementation_risk", "implementation_ambiguity"):
                document.pop(key)
            document.update(target_json=["none"], acceptance_focus=["The classified fixture defect."],
                problem=["The actual diff check rejects the fixture's trailing whitespace."],
                goal=["Repair the value while preserving stopped history and command roles."],
                implementation_instructions=["Repair the value and run its exact focused diagnostic."],
                required_specs=sorted(self.generated_planlib.required_specs_for(document["task_types"],
                    self.repo / ".project-agent-workflow/docs/agent/spec-index.yaml")))
        authoring = self.repo / (".project-agent-workflow/scripts/plan_authoring.py" if generated else "scripts/project_workflow/plan_authoring.py")
        source = self.file("corrected-repair-authoring", document)
        environment = os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}
        def author(*arguments):
            command = [sys.executable, str(authoring)] if generated else [sys.executable, str(authoring), "--root", str(self.repo)]
            result = subprocess.run([*command, *map(str, arguments)],
                                    cwd=self.repo, text=True, capture_output=True, env=environment)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()
        if generated:
            # The generated create-plan.sh entrypoint was removed in stage
            # D-3 (#136); author through the retained library's checked
            # flow directly (check, digest-bound write, admission lint).
            author("check", "--profile", "generated", "--input", source)
            checked = author("check", "--profile", "generated", "--input", source, "--print-digest")
            repair_path = author("write", "--profile", "generated", "--input", source,
                                 "--expect-input-sha256", checked).splitlines()[-1]
            admission = subprocess.run(
                [sys.executable, str(self.driver.with_name("lint-plan-docs.py")),
                 "--check-admission", repair_path],
                cwd=self.repo, text=True, capture_output=True, env=environment)
            self.assertEqual(admission.returncode, 0, admission.stderr)
        else:
            checked = author("check", "--profile", "root", "--input", source, "--print-digest")
            repair_path = author("write", "--profile", "root", "--input", source, "--expect-input-sha256", checked)
        repair_text = (self.repo / repair_path).read_text()
        with chdir(self.repo):
            repair_manifest = STATE_MODULE.necessity_reconstruction_module().parse_manifest(repair_text)
        self.assertEqual(repair_manifest["validation"], correction["repair_validation"])
        self.assertEqual(repair_manifest["focused_validation"], correction["focused_validation"])
        source_path = "docs/plan/active/001-test.md"
        source_plan = self.repo / source_path
        source_plan.write_text(source_plan.read_text().replace("status: in_progress", "status: deferred").replace(
            "primary_invariant: one invariant\n", "primary_invariant: one invariant\npredecessor_plans:\n  - " + repair_path + "\n"))
        index = self.repo / "docs/plan/plan.md"
        index.write_text(index.read_text().replace("001\t" + source_path + "\tin_progress", "001\t" + source_path + "\tdeferred"))
        self.commit("Publish checked-authoring separate repair and exact source prerequisite")
        original_state = self.state
        self.initialize_plan(repair_path, "corrected-separate-repair")
        transition = self.snapshot()["prior_execution"]["transition"]
        self.assertEqual(transition["repair_validation_correction"], {"path": correction["path"], "digest": correction["digest"]})
        self.validation_commands = correction["repair_validation"]
        self.f.plan = self.repo / repair_path
        (self.repo / "allowed.txt").write_text("repaired\n")
        self.route()
        self.review(session="corrected-repair-clearing-review")
        archive = self.accept_and_archive(repair_path)
        # A checked, accepted repair—not the correction record—permits a fresh
        # source execution. Its original stopped journal is never reopened.
        source_plan.write_text(source_plan.read_text().replace("status: deferred", "status: in_progress").replace(repair_path, archive))
        index.write_text(index.read_text().replace("001\t" + source_path + "\tdeferred", "001\t" + source_path + "\tin_progress"))
        self.commit("Publish source activation after accepted checked repair")
        self.f.plan = source_plan
        self.initialize_plan(source_path, "corrected-fresh-source")
        resumed = self.snapshot()["prior_execution"]["transition"]
        self.assertEqual(resumed["kind"], "checked_repair_resume")
        self.assertEqual(resumed["repair_validation_correction"], transition["repair_validation_correction"])
        (self.repo / "allowed.txt").write_text("repaired\nsource product completed\n")
        self.route()
        self.review(session="fresh-source-product-clearing-review")
        self.assertEqual(json.loads(self.cli("current-work").stdout)["current_work"]["review"]["evidence"]["finding_severities"], [])
        self.accept_and_archive(source_path)
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        mutable = {self.f.registry, pointer}
        self.assertEqual({path: path.read_bytes() for path in original_inputs if path not in mutable},
                         {path: raw for path, raw in original_inputs.items() if path not in mutable})
        self.assertTrue(self.f.registry.read_bytes().startswith(original_inputs[self.f.registry]))
        self.assertEqual(json.loads(pointer.read_bytes())["genesis_digest"], self.snapshot()["genesis_digest"])
        with chdir(self.repo):
            retained_source = STATE_MODULE.read_state(original_state)
            self.assertEqual(retained_source["state"], "repair_required")
            self.assertEqual(retained_source["current_work"]["review"]["evidence"]["finding_severities"], ["Medium"])
        record = Path(correction["path"])
        saved = record.read_bytes()
        record.unlink()
        self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
        record.write_bytes(saved)
        record.chmod(0o600)
        restored = json.loads(self.cli("current-work").stdout)
        retained = restored.get("retained_execution", restored)
        self.assertEqual(retained["state_path"], str(self.state))
        self.assertEqual(retained["current_work"]["accepted"]["target_digest"], self.snapshot()["accepted_candidate_digest"])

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
        for mode in ("supported_reconstruction", "independent_repair", "coupled_reconstruction"):
            with self.subTest(mode=mode):
                fixture = NecessityExecutionTest()
                fixture.setUp()
                try:
                    if mode == "supported_reconstruction":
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
                    fixture.reserve_review()
                    reservation = fixture.snapshot()["current_work"]["open_review"]
                    fixture.record("review_failed", {"reservation_digest": reservation["event_digest"], "reason": "capacity",
                                                     "evidence_digest": digest("settled offline capacity failure")})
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
                    if mode == "independent_repair":
                        self.assertEqual(fixture.gate("repair_plan").returncode, 0)
                    else:
                        self.assertNotEqual(fixture.gate("repair_plan").returncode, 0)
                finally:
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
        verifier = self.repo / "scripts/restructure-plan.py"
        original_verifier = verifier.read_bytes()
        original_driver = self.driver
        marker = self.base / "unadopted-verifier-executed"
        verifier.write_text(verifier.read_text() + "\nfrom pathlib import Path\nPath(" + repr(str(marker)) + ").write_text('unadopted verifier executed')\n")
        self.driver = self.repo / "scripts/execution-state-core.py"
        # Stage D-5R round 7 (#136, Amendment 18): since B5 the
        # transition verifier is a published-only dependency — init
        # executes the adopted-commit bytes and never the live file —
        # so a tampered working-tree copy is inert: init succeeds and
        # the marker is never written. The refusal witness for the
        # binding itself is the next segment, whose adoption commit
        # omits the verifier entirely. The probe's own execution is
        # removed afterwards (index pointer restored, probe files
        # deleted) so the scenario below resumes the source exactly
        # as it did when this probe refused.
        index_path = STATE_MODULE.necessity_index(self.repo)
        index_bytes = index_path.read_bytes() if index_path.exists() else None
        self.assertEqual(self.initialize_plan(repair_path, "tampered-verifier-adopted-bytes", check=False).returncode, 0)
        self.assertFalse(marker.exists())
        self.assertTrue(self.state.exists())
        if index_bytes is None:
            index_path.unlink(missing_ok=True)
        else:
            index_path.write_bytes(index_bytes)
        for probe_file in self.base.glob("tampered-verifier-adopted-bytes*"):
            if probe_file.is_dir():
                shutil.rmtree(probe_file)
            else:
                probe_file.unlink()
        verifier.write_bytes(original_verifier)
        saved_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        policy_path = self.repo / "docs/agent/delegation-policy.json"
        policy = json.loads(policy_path.read_text())
        subprocess.run(["git", "rm", "-q", "--", "scripts/restructure-plan.py"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Omit the transition verifier from the adopted tree"], cwd=self.repo, check=True)
        policy["controller_adoption_commit"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        policy_path.write_text(json.dumps(policy))
        subprocess.run(["git", "add", "--", "docs/agent/delegation-policy.json"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Adopt the verifier-omitting tree"], cwd=self.repo, check=True)
        verifier.write_text(original_verifier.decode() + "\nfrom pathlib import Path\nPath(" + repr(str(marker)) + ").write_text('unadopted verifier executed')\n")
        self.assertNotEqual(self.initialize_plan(repair_path, "unadopted-verifier-refused", check=False).returncode, 0)
        self.assertFalse(marker.exists())
        self.assertFalse(self.state.exists())
        self.driver = original_driver
        subprocess.run(["git", "reset", "-q", "--hard", saved_head], cwd=self.repo, check=True)
        self.initialize_plan(repair_path, "separate-repair")
        self.validation_commands = ["git diff --check"]
        (self.repo / "allowed.txt").write_text("repaired\n")
        self.route()
        self.review(session="separate-repair-clearing-review")
        archive = self.accept_and_archive(repair_path)
        unrelated_path = "docs/plan/active/003-independent.md"
        unrelated = self.repo / unrelated_path
        unrelated.write_text((self.repo / archive).read_text().replace("status: checked", "status: in_progress").replace(
            "validation:\n" + "".join("  - " + command + "\n" for command in self.validation_commands), "validation:\n  - true\n  - git diff --check\n"))
        (self.repo / "docs/plan/plan.md").write_text("# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path + "\tdeferred\n003\t" + unrelated_path + "\tin_progress\n")
        self.commit("Publish independently admitted work between repair and source resumption")
        old_registry = self.f.registry
        empty_registry = self.base / "replacement-reviewer-registry.jsonl"
        self.cli("registry-init", "--output", empty_registry)
        self.f.registry = empty_registry
        self.assertNotEqual(self.initialize_plan(unrelated_path, "invalid-registry-reset", check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        self.f.registry = old_registry
        self.initialize_plan(unrelated_path, "unrelated-completed-work")
        original_commands = [command, "git diff --check"]
        self.validation_commands = ["true", "git diff --check"]
        (self.repo / "allowed.txt").write_text("independently completed product\n")
        self.route(); self.review(session="unrelated-work-clearing-review")
        self.review(["Medium"], session="unresolved-intervening-review")
        unfinished_state, unfinished_lifecycle, unfinished_run = self.state, self.lifecycle, self.run_id
        saved_source, saved_unrelated = source_plan.read_bytes(), unrelated.read_bytes()
        index = self.repo / "docs/plan/plan.md"
        saved_index = index.read_bytes()
        source_plan.write_text(source_plan.read_text().replace("status: deferred", "status: in_progress").replace(repair_path, archive))
        unrelated.write_text(unrelated.read_text().replace("status: in_progress", "status: deferred"))
        index.write_text("# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path + "\tin_progress\n003\t" + unrelated_path + "\tdeferred\n")
        self.commit("Probe ancestor resumption while current work is unfinished")
        self.assertNotEqual(self.initialize_plan(source_path, "invalid-abandoned-current-work", check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        source_plan.write_bytes(saved_source); unrelated.write_bytes(saved_unrelated); index.write_bytes(saved_index)
        self.commit("Restore the still-owned unfinished task lifecycle")
        self.state, self.lifecycle, self.run_id = unfinished_state, unfinished_lifecycle, unfinished_run
        self.source = self.snapshot()["source_head"]
        self.assess("correct", label="resolve-intervening-medium-finding")
        self.record("correction_started", {"assessment_digest": self.snapshot()["current_work"]["assessment"]["event_digest"]})
        started = self.snapshot()["current_work"]["open_correction"]
        (self.repo / "allowed.txt").write_text("independently corrected intervening product\n")
        self.record("correction_completed", {"start_digest": started["event_digest"], "change_evidence_digest": digest("actual intervening product correction")})
        self.review(session="corrected-intervening-clearing-review")
        self.accept_and_archive(unrelated_path)
        self.validation_commands = original_commands
        # Neither an active predecessor nor a checked archive label alone can reopen the source.
        source_plan.write_text(source_plan.read_text().replace("status: deferred", "status: in_progress"))
        (self.repo / "docs/plan/plan.md").write_text("# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path + "\tin_progress\n")
        self.commit("Attempt source activation before rebinding its checked prerequisite")
        self.assertNotEqual(self.initialize_plan(source_path, "invalid-source-resume", check=False).returncode, 0)
        self.assertFalse(self.state.exists())
        source_plan.write_text(source_plan.read_text().replace(repair_path, archive))
        self.commit("Publish exact checked-repair source activation")
        checked = self.repo / archive
        checked_bytes = checked.read_bytes()
        index = self.repo / "docs/plan/checked.md"
        index_bytes = index.read_bytes()
        for corruption in ("changed_repair_acceptance", "invalid_checked_header"):
            with self.subTest(corruption=corruption):
                if corruption == "changed_repair_acceptance":
                    checked.write_bytes(checked_bytes.replace(b"acceptance:\n  - Test acceptance.",
                                                              b"acceptance:\n  - Changed unreviewed repair acceptance."))
                else:
                    index.write_bytes(index_bytes.replace(b"# Checked Plan Index", b"# Invalid Header"))
                self.commit("Publish corrupt checked repair fixture: " + corruption)
                try:
                    refused = self.initialize_plan(source_path, corruption, check=False)
                    self.assertNotEqual(refused.returncode, 0)
                    self.assertFalse(self.state.exists())
                    self.assertEqual(stopped_journal.read_bytes(), stopped_bytes)
                finally:
                    checked.write_bytes(checked_bytes); index.write_bytes(index_bytes)
                    self.commit("Restore exact checked repair custody")
        with chdir(self.repo):
            current_pointer = STATE_MODULE.necessity_pointer(self.repo)
            intervening = STATE_MODULE.read_state(Path(current_pointer["state_path"]))
        evidence = intervening["current_work"]["review"]["evidence"]
        manifest_path = self.repo / evidence["manifest_reference"]["path"]
        manifest = json.loads(manifest_path.read_bytes())
        transcript = manifest_path.parent / manifest["transcript_log"]
        transcript_bytes = transcript.read_bytes()
        transcript.write_bytes(transcript_bytes + b"{}\n")
        try:
            refused = self.initialize_plan(source_path, "invalid-intervening-review-custody", check=False)
            self.assertNotEqual(refused.returncode, 0)
            self.assertFalse(self.state.exists())
            self.assertEqual(stopped_journal.read_bytes(), stopped_bytes)
        finally:
            transcript.write_bytes(transcript_bytes)
        self.initialize_plan(source_path, "fresh-source-resume")
        self.assertEqual(self.snapshot()["prior_execution"]["transition"]["kind"], "checked_repair_resume")
        self.assertEqual(stopped_journal.read_bytes(), stopped_bytes)
        with chdir(self.repo):
            self.assertEqual(STATE_MODULE.read_state(stopped_state)["state"], "repair_required")
        (self.repo / "allowed.txt").write_text("repaired\nsource continuation\n")
        self.route()
        self.review(session="resumed-source-independent-review")
        recovered = json.loads(self.cli("current-work").stdout)
        self.assertEqual(recovered["acceptance"], ["Test acceptance."])
        self.assertEqual(recovered["observed_consumption"]["diagnosis_attempts"], 5)
        self.assertEqual(recovered["observed_consumption"]["formal_reviews"], 11)

    def exercise_versioned_repair_metadata_composition(
            self, *, generated=False, nested_repair=False, readopt_accepted_history=False, maintenance_mode=None,
            maintenance_target_form="full-index", maintenance_padding=0, maintenance_transcript_final=None):
        """Real managed publication/recovery; all reviewer receipts are offline fixtures."""
        global STATE_MODULE
        original_api = STATE_MODULE
        self.addCleanup(setattr, sys.modules[__name__], "STATE_MODULE", original_api)
        runtime = INSTALLED_SCRIPTS or ROOT / ("template/.project-agent-workflow/scripts" if generated else "scripts")
        helper_relative = "repair_validation.py" if generated else "project_workflow/repair_validation.py"
        installed = {relative: (runtime / relative).read_bytes()
                     for relative in (helper_relative,)}
        # Stage D-5R B4/B5 (#136) retired both live restructure-plan.py
        # copies; the versioned implementation this composition installs
        # is the pinned era tool (Amendment 12). An installed-scripts
        # tree is an era installation and keeps its own bytes.
        restructure_source = (runtime / "restructure-plan.py") if INSTALLED_SCRIPTS else (
            ERA_SCAFFOLDING / "restructure-plan.py" if generated
            else ERA_ROOT_MANAGED / "restructure-plan.py")
        installed["restructure-plan.py"] = restructure_source.read_bytes()
        if maintenance_mode is not None:
            nested_repair = True
            self.maintenance_native_support(generated=generated)
        context = self.promoted_worktree_fixture(generated=generated, legacy_repair_control=True,
                                                 large_repair_source=True)
        if nested_repair:
            self.repair_proposal_content = re.sub(
                r"(?m)^primary_invariant: .+$",
                "primary_invariant: the separate repair restores its original source prerequisite",
                self.repair_proposal_content, count=1)
        STATE_MODULE = load_state_module(self.driver)
        source, publication = self.repo, self.publication_repo
        source_path, task_path = context["successor"]["path"], context["source_path"]
        repair_path = "docs/plan/active/002-child.md"
        prefix = self.driver.parent.relative_to(source)
        source_ref = subprocess.check_output(["git", "symbolic-ref", "HEAD"], cwd=publication, text=True).strip()
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        self.route()
        self.review(["Medium"], session="versioned-source-before-bounded-correction")
        self.assess("correct", label="preserve-one-versioned-source-invariant")
        self.record("correction_started", {"assessment_digest": self.snapshot()["current_work"]["assessment"]["event_digest"]})
        correction = self.snapshot()["current_work"]["open_correction"]["event_digest"]
        (source / "allowed.txt").write_text("actual first bounded correction\n")
        self.record("correction_completed", {"start_digest": correction, "change_evidence_digest": digest("actual correction bytes")})
        self.confirm_current_repair_failure()
        self.record("repair_classification", self.repair_classification())
        stopped = self.snapshot()
        source_state = self.state
        with chdir(source):
            source_pointer = STATE_MODULE.necessity_index(source)
        source_owned = json.loads(self.ownership.read_bytes())
        protected = {path: path.read_bytes() for path in (
            source_state, Path(stopped["journal"]["path"]), self.ownership,
            source / source_path, source / "docs/plan/plan.md", source / "allowed.txt")}
        with chdir(source):
            index = Path(STATE_MODULE.git_output(source, "rev-parse", "--git-path", "index").decode().strip())
        if not index.is_absolute():
            index = source / index
        protected[index] = index.read_bytes()
        pointer_before = source_pointer.read_bytes()
        original_acceptance = json.loads(self.cli("current-work").stdout)["acceptance"]
        self.assertGreater(stopped["current_work"]["formal_reviews"], 0)
        self.assertGreater(stopped["current_work"]["corrections_completed"], 0)
        with chdir(source):
            self.assertIsNone(STATE_MODULE.necessity_repair_validation().read_correction(STATE_MODULE, stopped))

        def prepare(task, owner, *, direct=False):
            selector = ["--direct-task", task] if direct else [task]
            process = subprocess.run([sys.executable, "-B", str(publication / prefix / "manage-task-worktrees.py"),
                "prepare", *selector, "--source-ref", source_ref, "--allowed-root", str(self.base / "managed-tasks"),
                "--owner-id", owner, "--purpose", "Exercise versioned separate-repair metadata with original stopped evidence."],
                cwd=publication, text=True, capture_output=True, env=environment)
            self.assertEqual(process.returncode, 0, process.stderr)
            prepared = json.loads(process.stdout)
            checkout = Path(prepared["worktree"])
            bound = json.loads(Path(prepared["record"]).read_bytes())
            for label, path in context["guard"].metadata_paths(context["guard"].repository_identity(checkout), bound["task"]).items():
                if label != "directory":
                    self.addCleanup(path.unlink, missing_ok=True)
            return checkout, prepared

        def commit(checkout, message):
            subprocess.run(["git", "add", "--all"], cwd=checkout, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-qm", message], cwd=checkout, check=True, capture_output=True)
            return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()

        def publish(task, owner, checkout, prepared, *, direct=False):
            tip = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
            selector = ["--direct-task", task] if direct else [task]
            process = subprocess.run([sys.executable, "-B", str(checkout / prefix / "manage-task-worktrees.py"),
                "publish", *selector, "--owner-id", owner, "--accepted-commit", tip],
                cwd=checkout, text=True, capture_output=True, env=environment)
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertTrue(json.loads(process.stdout)["worktree_removed"])
            self.assertTrue(json.loads(process.stdout)["branch_removed"])
            self.assertFalse(checkout.exists())
            self.assertNotEqual(subprocess.run(["git", "show-ref", "--verify", "--quiet", prepared["branch_ref"]],
                                               cwd=publication, capture_output=True).returncode, 0)

        def select(checkout):
            global STATE_MODULE
            self.repo = self.f.repo = checkout
            self.driver = checkout / prefix / "execution-state-core.py"
            STATE_MODULE = load_state_module(self.driver)
            self.policy_file = checkout / "docs/agent/delegation-policy.json"
            self.f.plan, self.f.child_plan = checkout / source_path, checkout / repair_path

        def assert_source_held():
            for path, original in protected.items():
                self.assertEqual(path.read_bytes(), original, str(path))

        def exercise_metadata_recovery(reader, checkout, request_path, specification, unavailable, original_source):
            pointer = source_pointer.read_bytes()
            with chdir(checkout):
                for phase in ("after_journal", "after_temps", "after_operation_1", "after_operation_2", "after_commit_point"):
                    with self.subTest(repair_operation=specification["operation"], repair_recovery_phase=phase):
                        request_path.write_text(json.dumps(specification))
                        with self.assertRaises(reader.SimulatedCrash):
                            reader.execute(request_path, crash_phase=phase)
                        journals = list(reader.journal_directory().glob("*.json"))
                        self.assertEqual(len(journals), 1)
                        journal = journals[0]
                        payload = json.loads(journal.read_bytes())
                        self.assertGreater(journal.stat().st_size, 1_048_576)
                        request_path.unlink()
                        hidden = []
                        unrelated = reader.repair_actor_record()[0].parent / (
                            "unrelated-repair-recovery-" + digest(str(self.base)).split(":")[1] + ".json")
                        with unrelated.open("x") as stream:
                            os.chmod(unrelated, 0o600)
                            stream.write("{not a custody record")
                        try:
                            for path in unavailable:
                                destination = path.with_name(path.name + ".temporarily-unavailable")
                                path.rename(destination)
                                hidden.append((path, destination))
                            interrupted = {"after_operation_2": "rollback_after_operation_1",
                                           "after_commit_point": "replay_before_verify"}.get(phase)
                            if interrupted:
                                with self.assertRaises(reader.SimulatedCrash):
                                    reader.recover_transaction(journal, payload["journal_identity"], crash_phase=interrupted)
                            reader.recover_transaction(journal, payload["journal_identity"])
                            reader.recover_transaction(journal, payload["journal_identity"])
                        finally:
                            unrelated.unlink(missing_ok=True)
                            for path, destination in reversed(hidden):
                                destination.rename(path)
                        self.assertEqual(json.loads(journal.read_bytes())["phase"],
                                         "complete" if phase == "after_commit_point" else "rolled_back")
                        assert_source_held()
                        self.assertEqual(source_pointer.read_bytes(), pointer)
                        if phase != "after_commit_point":
                            self.assertEqual((checkout / source_path).read_bytes(), original_source)
                            journal.unlink()


        if not INSTALLED_SCRIPTS:
            # Stage D-5R B5 follow-through round 4 (#136, Amendment
            # 13): the bind's repair controller authenticates the era
            # wrapper against the adoption pin carried by the shared
            # publication branch's policy, and recovery requires the
            # actor checkout to descend from that pin with a
            # digest-matching policy. Publish the era closure as an
            # adoption first, so the declaration prepared below
            # descends from it: its tree carries the era core and
            # its policy already adopts the era pin. Round 8
            # (Amendment 19) mirrors the closure for the generated
            # layout, whose fixture tree publishes no wrapper at
            # all: the era pin additionally installs the wrapper at
            # the managed-layout path, beside the era core and the
            # installed pair.
            era_adoption, era_adoption_record = prepare(
                "versioned-repair-era-adoption", "versioned-era-adoption-owner", direct=True)
            for relative, data in installed.items():
                (era_adoption / prefix / relative).write_bytes(data)
            (era_adoption / prefix / "execution-state-core.py").write_bytes(
                ((ERA_SCAFFOLDING if generated else ERA_ROOT_MANAGED)
                 / "execution-state-core.py").read_bytes())
            if generated:
                (era_adoption / prefix / "plan-execution-state.py").write_bytes(
                    (ERA_SCAFFOLDING / "plan-execution-state.py").read_bytes())
            era_pin = commit(era_adoption, "Publish the era repair closure for the versioned bind")
            era_policy_path = era_adoption / "docs/agent/delegation-policy.json"
            era_policy = json.loads(era_policy_path.read_bytes())
            era_policy["controller_adoption_commit"] = era_pin
            era_policy_path.write_text(json.dumps(era_policy))
            commit(era_adoption, "Adopt the era repair closure for the versioned bind")
            publish("versioned-repair-era-adoption", "versioned-era-adoption-owner",
                    era_adoption, era_adoption_record, direct=True)
        declaration, declaration_record = prepare("versioned-repair-declaration", "versioned-declaration-owner", direct=True)
        proposal = self.repair_proposal_content.replace("status: in_progress\n", "status: deferred\n"
            "completion_deferred_reason: publish the classified source prerequisite before admitting this repair\n", 1)
        (declaration / repair_path).write_text(proposal)
        if not INSTALLED_SCRIPTS:
            # Amendment 13: the era pin publishes the full repair
            # implementation (above), but the first bind below must
            # still meet the control the fixture actually published
            # at setup time — for the legacy-control compositions
            # that is the seeded compatibility baseline, whose
            # restructure entry point refuses repair metadata.
            # Restore the setup-published entry point in the
            # declaration's working tree until the implementation
            # installation below replaces it for real. (Round 8:
            # the generated layout's setup-published entry point is
            # its own seeded baseline at the managed-layout path.)
            (declaration / prefix / "restructure-plan.py").write_bytes(
                (source / prefix / "restructure-plan.py").read_bytes())
        request = self.file("versioned-repair-metadata", {
            "schema_version": 3, "operation": "bind_independent_repair",
            "source_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=declaration, text=True).strip(),
            "repair": {"plan_path": source_path, "source_execution_state": str(source_state),
                       "source_worktree": str(source), "repair_plan_path": repair_path, "control_worktree": None,
                       "completion_deferred_reason": "the confirmed single-invariant defect requires its classified separate repair"}})
        before = (declaration / source_path).read_bytes()
        rejected = subprocess.run([sys.executable, str(declaration / prefix / "restructure-plan.py"), str(request)],
                                   cwd=declaration, text=True, capture_output=True, env=environment)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual((declaration / source_path).read_bytes(), before)
        assert_source_held()
        for relative, data in installed.items():
            (declaration / prefix / relative).write_bytes(data)
        if not INSTALLED_SCRIPTS:
            # Amendment 13: the implementation commit itself carries
            # the live core, so the snapshot the adoption phase later
            # adopts by number publishes the same core every
            # descending worktree physically runs. The era core is a
            # working-tree overlay for the bind window only (below).
            # The live core's bytes are the runtime tree's own (the
            # root scripts or the template scripts, per layout).
            (declaration / prefix / "execution-state-core.py").write_bytes(
                (runtime / "execution-state-core.py").read_bytes())
        code_commit = commit(declaration, "Install the actual repair-metadata and pin-inheritance implementation")
        value = json.loads(request.read_bytes())
        value["source_head"] = code_commit
        if not INSTALLED_SCRIPTS:
            # Amendment 13: the declaration is its own control. The
            # spec validation accepts the actor checkout as control,
            # and the repair controller then skips the
            # actor-dependency comparison, authenticating the
            # declaration's era pair against the era pin it descends
            # from. The source checkout keeps the live core its
            # driver flows require and is never the control here.
            # (Round 8: the generated layout takes the same form;
            # its source checkout carries no wrapper at all, so it
            # could not authenticate against the era pin either.)
            value["repair"]["control_worktree"] = None
        else:
            value["repair"]["control_worktree"] = str(source)
        request.write_text(json.dumps(value))
        if not INSTALLED_SCRIPTS:
            # Amendment 13: overlay the era core for the bind window.
            # The repair controller authenticates the declaration's
            # physical core against the era pin and executes the era
            # wrapper against it; the live core is restored before
            # the declaration's publication commit below.
            (declaration / prefix / "execution-state-core.py").write_bytes(
                ((ERA_SCAFFOLDING if generated else ERA_ROOT_MANAGED)
                 / "execution-state-core.py").read_bytes())
        spec = importlib.util.spec_from_file_location("versioned_actual_repair_metadata", declaration / prefix / "restructure-plan.py")
        reader = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = reader
        with chdir(declaration):
            spec.loader.exec_module(reader)
            for label, change in (
                ("wrong-source-canonical-stop", lambda data: data["repair"].update(source_execution_state=str(context["predecessor_state"]))),
                ("wrong-frozen-source", lambda data: data["repair"].update(source_worktree=str(publication))),
                ("invalid-schema-four-repair", lambda data: data.update(schema_version=4)),
            ):
                altered = json.loads(json.dumps(value))
                change(altered)
                bad_request = self.file("repair-refusal-" + label, altered)
                refused = subprocess.run([sys.executable, str(declaration / prefix / "restructure-plan.py"), str(bad_request)],
                                         cwd=declaration, text=True, capture_output=True, env=environment)
                self.assertNotEqual(refused.returncode, 0, label)
                self.assertEqual((declaration / source_path).read_bytes(), before)
                self.assertEqual(source_pointer.read_bytes(), pointer_before)
                assert_source_held()
            candidate_path = source / "allowed.txt"
            candidate_original = candidate_path.read_bytes()
            candidate_path.write_text("unclassified source drift\n")
            try:
                refused = subprocess.run([sys.executable, str(declaration / prefix / "restructure-plan.py"), str(request)],
                                         cwd=declaration, text=True, capture_output=True, env=environment)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual((declaration / source_path).read_bytes(), before)
                self.assertEqual(source_pointer.read_bytes(), pointer_before)
            finally:
                candidate_path.write_bytes(candidate_original)
            marker = self.base / "mutable-actor-guard-executed"
            guard_path = next(declaration / relative for relative, physical in STATE_MODULE.necessity_control_paths(declaration)
                              if physical.name == "worktree_guard.py")
            guard_bytes = guard_path.read_bytes()
            guard_path.write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('untrusted callback')\n")
            try:
                refused = subprocess.run([sys.executable, str(declaration / prefix / "restructure-plan.py"), str(request)],
                                         cwd=declaration, text=True, capture_output=True, env=environment)
                self.assertNotEqual(refused.returncode, 0)
                self.assertFalse(marker.exists())
                self.assertEqual((declaration / source_path).read_bytes(), before)
                self.assertEqual(source_pointer.read_bytes(), pointer_before)
            finally:
                guard_path.write_bytes(guard_bytes)
            assert_source_held()
            exercise_metadata_recovery(reader, declaration, request, value, [source_state], before)
        if not INSTALLED_SCRIPTS:
            # Amendment 13: the bind window is over. Restore the
            # live core so the declaration's publication commit adds
            # no core change and every worktree descending from the
            # shared publication branch runs the live driver.
            (declaration / prefix / "execution-state-core.py").write_bytes(
                (runtime / "execution-state-core.py").read_bytes())
        commit(declaration, "Publish the exact non-runnable classified repair prerequisite")
        publish("versioned-repair-declaration", "versioned-declaration-owner", declaration, declaration_record, direct=True)
        assert_source_held()

        adoption, adoption_record = prepare("versioned-repair-control-adoption", "versioned-adoption-owner", direct=True)
        policy_file = adoption / "docs/agent/delegation-policy.json"
        policy = json.loads(policy_file.read_bytes())
        adopted_pin = code_commit
        if not INSTALLED_SCRIPTS:
            # Stage D-5R B5 follow-through round 5 (#136, Amendment
            # 14): the phase-split pin. Every publish the repair
            # execution drives passes the manager's canonical gate,
            # which executes the governing pin's wrapper against the
            # target's physical core; the implementation pin pairs
            # the era wrapper with the live core and cannot satisfy
            # it. Adopt a core-only descendant instead (created here,
            # before the policy commit and before the repair
            # execution initializes, whose admission digest the gate
            # compares): its tree drops the wrapper entry, so the
            # gate falls back to the core itself as the controller.
            # (Round 8, Amendment 19: the generated layout takes the
            # same split — its implementation pin now pairs the era
            # wrapper with the live core by descent from the era
            # adoption, per consultation
            # 2026-12-13-stageD5-impl-b5-followthrough-r8-c4-phase-split.)
            (adoption / prefix / "plan-execution-state.py").unlink()
            adopted_pin = commit(adoption, "Publish the core-only descendant of the repair implementation snapshot")
        policy["controller_adoption_commit"] = adopted_pin
        policy_file.write_text(json.dumps(policy))
        commit(adoption, "Adopt only the accepted descendant repair controller snapshot")
        publish("versioned-repair-control-adoption", "versioned-adoption-owner", adoption, adoption_record, direct=True)
        activation, activation_record = prepare("versioned-repair-plan-activation", "versioned-repair-activation-owner", direct=True)
        (activation / repair_path).write_text(self.repair_proposal_content)
        active = activation / "docs/plan/plan.md"
        active.write_text(active.read_text().replace(repair_path + "\tdeferred", repair_path + "\tin_progress"))
        commit(activation, "Admit only the separate repair after controller adoption")
        publish("versioned-repair-plan-activation", "versioned-repair-activation-owner", activation, activation_record, direct=True)
        assert_source_held()

        repair, repair_record = prepare(repair_path, "versioned-repair-owner")
        select(repair)
        self.initialize_plan(repair_path, "versioned-actually-adopted-independent-repair")
        linked = self.snapshot()
        self.assertEqual(linked["prior_execution"]["transition"], {
            "kind": "independent_repair", "source_genesis_digest": stopped["genesis_digest"],
            "classification_digest": stopped["current_work"]["classification"]["event_digest"]})
        self.assertNotEqual(linked["execution_policy"]["digest"], stopped["execution_policy"]["digest"])
        self.assertEqual(linked["prior_execution"]["cumulative_known"]["corrections_completed"],
                         stopped["current_work"]["corrections_completed"])
        if nested_repair:
            self.confirm_current_repair_failure(diagnosis_session="nested-repair-independent-diagnosis")
            self.record("repair_classification", self.repair_classification())
            failed_repair = self.snapshot()
            failed_repair_state = self.state
            protected[failed_repair_state] = failed_repair_state.read_bytes()
            protected[Path(failed_repair["journal"]["path"])] = Path(failed_repair["journal"]["path"]).read_bytes()
            held_repair = {path: path.read_bytes() for path in (
                repair / repair_path, repair / "docs/plan/plan.md", repair / "allowed.txt",
                Path(repair_record["record"]))}
            if maintenance_mode is not None:
                if not self.maintenance_nested_transaction(repair_path=repair_path, failed_repair=failed_repair,
                        failed_repair_state=failed_repair_state, held_repair=held_repair, source_ref=source_ref,
                        publication=publication, prefix=prefix, environment=environment, prepare=prepare, commit=commit,
                        publish=publish, select=select, assert_source_held=assert_source_held, mode=maintenance_mode,
                        target_form=maintenance_target_form, maintenance_padding=maintenance_padding,
                        maintenance_transcript_final=maintenance_transcript_final):
                    return
            else:
                subrepair_path = "docs/plan/active/005-subrepair.md"
                declaration, prepared = prepare("nested-subrepair-declaration", "nested-subrepair-author", direct=True)
                (declaration / repair_path).write_text(reader.repair_metadata_content(
                    (declaration / repair_path).read_text(), subrepair_path, checked=False,
                    reason="the confirmed repair failure needs its independently classified subrepair"))
                subrepair_text = re.sub(
                    r"(?m)^primary_invariant: .+$", "primary_invariant: the subrepair preserves its own distinct product condition",
                    self.repair_proposal_content, count=1)
                (declaration / subrepair_path).write_text(subrepair_text)
                active = declaration / "docs/plan/plan.md"
                active.write_text(active.read_text().replace(repair_path + "\tin_progress", repair_path + "\tdeferred")
                                  + "005\t" + subrepair_path + "\tin_progress\n")
                commit(declaration, "Publish the classified repair's own independent subrepair")
                publish("nested-subrepair-declaration", "nested-subrepair-author", declaration, prepared, direct=True)
                subrepair, prepared = prepare(subrepair_path, "nested-subrepair-owner")
                select(subrepair)
                self.initialize_plan(subrepair_path, "actual-nested-independent-subrepair")
                self.assertEqual(self.snapshot()["prior_execution"]["transition"]["source_genesis_digest"],
                                 failed_repair["genesis_digest"])
                (subrepair / "allowed.txt").write_text("the actual subrepair product\n")
                self.route()
                self.review(session="nested-subrepair-offline-clearing")
                subrepair_archive = self.accept_and_archive(subrepair_path)
                accepted_subrepair, subrepair_state = self.snapshot(), self.state
                protected[subrepair_state] = subrepair_state.read_bytes()
                publish(subrepair_path, "nested-subrepair-owner", subrepair, prepared)
                for path, original in held_repair.items():
                    self.assertEqual(path.read_bytes(), original, str(path))
                assert_source_held()
                # A checked repair need not be the immediately preceding execution.
                unrelated_path = "docs/plan/active/006-intervening.md"
                declaration, prepared = prepare("nested-intervening-declaration", "nested-intervening-author", direct=True)
                (declaration / repair_path).write_text(
                    (declaration / repair_path).read_text().replace(subrepair_path, subrepair_archive))
                (declaration / unrelated_path).write_text(re.sub(
                    r"(?m)^primary_invariant: .+$", "primary_invariant: preserve independently accepted intervening work",
                    self.repair_proposal_content, count=1))
                active = declaration / "docs/plan/plan.md"
                active.write_text(active.read_text() + "006\t" + unrelated_path + "\tin_progress\n")
                commit(declaration, "Publish unrelated work without reopening either stopped source")
                publish("nested-intervening-declaration", "nested-intervening-author", declaration, prepared, direct=True)
                unrelated, prepared = prepare(unrelated_path, "nested-intervening-owner")
                select(unrelated)
                self.initialize_plan(unrelated_path, "actual-intervening-accepted-work")
                (unrelated / "allowed.txt").write_text("independently accepted intervening product\n")
                self.route()
                self.review(session="nested-intervening-offline-clearing")
                self.accept_and_archive(unrelated_path)
                accepted_unrelated = self.snapshot()
                unrelated_state = self.state
                publish(unrelated_path, "nested-intervening-owner", unrelated, prepared)
                activation, prepared = prepare("nested-repair-activation", "nested-repair-activation-owner", direct=True)
                (activation / repair_path).write_text(reader.repair_metadata_content(
                    (activation / repair_path).read_text(), subrepair_archive, checked=True))
                active = activation / "docs/plan/plan.md"
                active.write_text(active.read_text().replace(repair_path + "\tdeferred", repair_path + "\tin_progress"))
                commit(activation, "Activate only the unchanged repair with its checked subrepair")
                publish("nested-repair-activation", "nested-repair-activation-owner", activation, prepared, direct=True)
                for path, original in held_repair.items():
                    self.assertEqual(path.read_bytes(), original, str(path))
                failed_product = (repair / "allowed.txt").read_bytes()
                subprocess.run(["git", "stash", "push", "-m", "Preserve the classified failed repair", "--", "allowed.txt"],
                               cwd=repair, check=True, capture_output=True)
                repair_stash = subprocess.check_output(["git", "rev-parse", "refs/stash"], cwd=repair, text=True).strip()
                self.assertEqual(subprocess.check_output(["git", "show", repair_stash + ":allowed.txt"], cwd=repair), failed_product)
                subprocess.run(["git", "merge", "--ff-only", source_ref], cwd=repair, check=True, capture_output=True)
                resumed = subprocess.run([sys.executable, str(repair / prefix / "manage-task-worktrees.py"), "resume", repair_path,
                    "--owner-id", "versioned-repair-owner"], cwd=repair, text=True, capture_output=True, env=environment)
                self.assertEqual(resumed.returncode, 0, resumed.stderr)
                select(repair)
                self.initialize_plan(repair_path, "actual-fresh-same-repair-after-checked-subrepair")
                fresh_repair = self.snapshot()
                self.assertEqual(fresh_repair["prior_execution"]["genesis_digest"], accepted_unrelated["genesis_digest"])
                self.assertEqual(fresh_repair["prior_execution"]["transition"]["source_genesis_digest"],
                                 failed_repair["genesis_digest"])
                self.assertEqual(fresh_repair["prior_execution"]["transition"]["repair_genesis_digest"],
                                 accepted_subrepair["genesis_digest"])
                self.assertNotEqual(fresh_repair["primary_invariant_digest"], stopped["primary_invariant_digest"])
                self.assertNotEqual(fresh_repair["primary_invariant_digest"], accepted_subrepair["primary_invariant_digest"])
                self.assertGreaterEqual(fresh_repair["prior_execution"]["cumulative_known"]["formal_reviews"],
                                        failed_repair["current_work"]["formal_reviews"])
                assert_source_held()
        (repair / "allowed.txt").write_text("repaired\n")
        self.route()
        self.review(session="versioned-independent-repair-offline-clearing")
        archive = self.accept_and_archive(repair_path)
        accepted_repair = self.snapshot()
        repair_state = self.state
        protected[self.state] = self.state.read_bytes()
        publish(repair_path, "versioned-repair-owner", repair, repair_record)
        assert_source_held()
        if readopt_accepted_history:
            adoption, adopted = prepare("accepted-history-pin-adoption", "accepted-history-pin-owner", direct=True)
            adopted_head = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=adoption, text=True).strip()
            adopted_policy = adoption / "docs/agent/delegation-policy.json"
            adopted_value = json.loads(adopted_policy.read_bytes())
            self.assertNotEqual(adopted_head, adopted_value["controller_adoption_commit"])
            if not INSTALLED_SCRIPTS:
                # Amendment 14: the descendant-pin checks in the
                # receiver below run under a core-only pin, so the
                # accepted snapshot is adopted through a core-only
                # descendant of its head. The accepted head descends
                # from the core-only repair adoption, so its tree
                # already publishes no wrapper; create the
                # descendant only where a lineage still carries one.
                # (Round 8: the same wrapper-presence rule covers a
                # generated lineage if one is ever readopted.)
                accepted_wrapper = adoption / prefix / "plan-execution-state.py"
                if accepted_wrapper.exists():
                    accepted_wrapper.unlink()
                    adopted_head = commit(adoption, "Publish the core-only descendant of the accepted history snapshot")
            adopted_value["controller_adoption_commit"] = adopted_head
            adopted_policy.write_text(json.dumps(adopted_value))
            self.assertNotEqual(digest(adopted_policy.read_bytes()), accepted_repair["execution_policy"]["digest"])
            commit(adoption, "Adopt the accepted descendant snapshot without reopening the original source")
            publish("accepted-history-pin-adoption", "accepted-history-pin-owner", adoption, adopted, direct=True)
            assert_source_held()

        receiver, receiver_record = prepare("versioned-checked-repair-activation", "versioned-checked-activation-owner", direct=True)
        spec_value = {"schema_version": 3, "operation": "activate_checked_repair",
            "source_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=receiver, text=True).strip(),
            "repair": {"plan_path": source_path, "source_execution_state": str(source_state), "source_worktree": str(source),
                       "repair_plan_path": repair_path, "control_worktree": None, "repair_execution_state": str(self.state)}}
        activation_request = self.file("versioned-checked-repair-metadata", spec_value)
        activation_before = (receiver / source_path).read_bytes()
        if readopt_accepted_history:
            select(receiver)
            history_pointer = source_pointer.read_bytes()
            history_index = (receiver / "docs/plan/plan.md").read_bytes()
            with chdir(receiver):
                for flags in (
                        {"historical": False}, {"historical": True, "target": True},
                        {"historical": True, "runnable": True}, {"historical": True, "stopped_read": True}):
                    with self.subTest(accepted_history_flags=flags), self.assertRaises(STATE_MODULE.StateError):
                        STATE_MODULE.necessity_context(accepted_repair, **flags)
                for field in ("digest", "commit"):
                    changed = json.loads(json.dumps(accepted_repair))
                    changed["execution_policy"][field] = digest("wrong original policy") if field == "digest" else "f" * 40
                    with self.subTest(accepted_policy_field=field), self.assertRaises(STATE_MODULE.StateError):
                        STATE_MODULE.necessity_accepted_history(changed)
                for field in ("owner_instruction", "owner_source", "safety", "historical_references"):
                    changed = json.loads(json.dumps(accepted_repair))
                    changed["execution_policy"]["value"][field] = None
                    with self.subTest(accepted_owner_policy_field=field), self.assertRaises(STATE_MODULE.StateError):
                        STATE_MODULE.necessity_accepted_history(changed)
                changed = json.loads(json.dumps(accepted_repair))
                changed["current_work"]["review"] = None
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.necessity_accepted_history(changed)
                changed = json.loads(json.dumps(accepted_repair))
                changed["accepted_source_head"] = "f" * 40
                with self.assertRaises(STATE_MODULE.StateError):
                    STATE_MODULE.necessity_accepted_history(changed)
                history_guard = next(physical for _relative, physical in STATE_MODULE.necessity_control_paths(receiver)
                                     if physical.name == "worktree_guard.py")
                guard_bytes = history_guard.read_bytes()
                marker = self.base / "accepted-history-mutable-guard-callback"
                history_guard.write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('executed')\n")
                try:
                    with self.assertRaises(STATE_MODULE.StateError):
                        STATE_MODULE.necessity_accepted_history(accepted_repair)
                    self.assertFalse(marker.exists())
                finally:
                    history_guard.write_bytes(guard_bytes)
            self.assertEqual(source_pointer.read_bytes(), history_pointer)
            self.assertEqual((receiver / "docs/plan/plan.md").read_bytes(), history_index)
            self.assertEqual((receiver / source_path).read_bytes(), activation_before)
            assert_source_held()
            accepted_bytes = repair_state.read_bytes()
            changed = json.loads(accepted_bytes)
            changed["execution_policy"]["digest"] = digest("forged accepted history")
            tampered = json.dumps(changed).encode()
            repair_state.write_bytes(tampered)
            try:
                refused = subprocess.run(
                    [sys.executable, str(receiver / prefix / "restructure-plan.py"), str(activation_request)],
                    cwd=receiver, text=True, capture_output=True, env=environment)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual(repair_state.read_bytes(), tampered)
                self.assertEqual(source_pointer.read_bytes(), history_pointer)
                self.assertEqual((receiver / "docs/plan/plan.md").read_bytes(), history_index)
                self.assertEqual((receiver / source_path).read_bytes(), activation_before)
            finally:
                repair_state.write_bytes(accepted_bytes)
            assert_source_held()
        if not INSTALLED_SCRIPTS:
            # Stage D-5R B5 follow-through round 5 (#136, Amendment
            # 14): the era window for the checked activation. The
            # activation enters the era controller, which requires a
            # wrapper-publishing pin and an actor presenting that
            # pin's full closure (Amendment 13 item 4's live-core
            # assumption is wrong — see Amendment 14). Publish a new
            # descendant era pin from its own adoption worktree and
            # fast-forward the already-prepared receiver onto it, so
            # the checks above still ran under the core-only pin
            # while the activation and the nested-proof refusals
            # below meet the era closure by descent. (Round 8: the
            # generated layout opens the same window, with its
            # layout-matched era sources.)
            era_adoption, era_adoption_record = prepare(
                "versioned-checked-era-adoption", "versioned-checked-era-owner", direct=True)
            for relative, data in installed.items():
                (era_adoption / prefix / relative).write_bytes(data)
            (era_adoption / prefix / "execution-state-core.py").write_bytes(
                ((ERA_SCAFFOLDING if generated else ERA_ROOT_MANAGED)
                 / "execution-state-core.py").read_bytes())
            (era_adoption / prefix / "plan-execution-state.py").write_bytes(
                ((ERA_SCAFFOLDING if generated else ERA_ROOT_MANAGED)
                 / "plan-execution-state.py").read_bytes())
            checked_era_pin = commit(era_adoption, "Publish the era closure for the checked activation")
            era_policy_path = era_adoption / "docs/agent/delegation-policy.json"
            era_policy = json.loads(era_policy_path.read_bytes())
            era_policy["controller_adoption_commit"] = checked_era_pin
            era_policy_path.write_text(json.dumps(era_policy))
            commit(era_adoption, "Adopt the era closure for the checked activation")
            publish("versioned-checked-era-adoption", "versioned-checked-era-owner",
                    era_adoption, era_adoption_record, direct=True)
            subprocess.run(["git", "merge", "--ff-only", source_ref], cwd=receiver, check=True, capture_output=True)
            spec_value["source_head"] = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=receiver, text=True).strip()
            activation_request.write_text(json.dumps(spec_value))
            assert_source_held()
        if nested_repair:
            index_before = (receiver / "docs/plan/plan.md").read_bytes()
            pointer_before_activation = source_pointer.read_bytes()
            def refused_nested_proof(label, request_value):
                bad = self.file("nested-proof-refusal-" + label, request_value)
                result = subprocess.run([sys.executable, str(receiver / prefix / "restructure-plan.py"), str(bad)],
                                        cwd=receiver, text=True, capture_output=True, env=environment)
                self.assertNotEqual(result.returncode, 0, label)
                self.assertEqual((receiver / "docs/plan/plan.md").read_bytes(), index_before)
                self.assertEqual(source_pointer.read_bytes(), pointer_before_activation)
                assert_source_held()
            wrong = json.loads(json.dumps(spec_value))
            wrong["repair"]["repair_execution_state"] = str(subrepair_state if maintenance_mode is None else failed_repair_state)
            refused_nested_proof("accepted-descendant-is-not-the-required-repair" if maintenance_mode is None
                                 else "unaccepted-original-is-not-the-required-repair", wrong)
            for label, changed in (
                ("source-invariant", re.sub(r"(?m)^primary_invariant: .+$",
                                           "primary_invariant: an unauthorized replacement invariant",
                                           activation_before.decode(), count=1)),
                ("source-scope", activation_before.decode().replace(
                    "write_scope:\n", "write_scope:\n  - unauthorized.txt\n", 1)),
                ("source-validation", activation_before.decode().replace(
                    "\nvalidation:\n", "\nvalidation:\n  - false\n", 1)),
            ):
                self.assertNotEqual(changed.encode(), activation_before)
                (receiver / source_path).write_text(changed)
                try:
                    refused_nested_proof(label, spec_value)
                    self.assertEqual((receiver / source_path).read_text(), changed)
                finally:
                    (receiver / source_path).write_bytes(activation_before)
            hidden = failed_repair_state.with_name(failed_repair_state.name + ".unavailable-nested-proof")
            failed_repair_state.rename(hidden)
            try:
                # The absent original admission cannot be replaced by the final accepted title or HEAD.
                bad = self.file("nested-missing-original-admission", spec_value)
                result = subprocess.run([sys.executable, str(receiver / prefix / "restructure-plan.py"), str(bad)],
                                        cwd=receiver, text=True, capture_output=True, env=environment)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual((receiver / source_path).read_bytes(), activation_before)
                self.assertEqual((receiver / "docs/plan/plan.md").read_bytes(), index_before)
                self.assertEqual(source_pointer.read_bytes(), pointer_before_activation)
            finally:
                hidden.rename(failed_repair_state)
            registry = self.f.registry
            original_registry = registry.with_name(registry.name + ".retained-original-registry")
            registry.rename(original_registry)
            try:
                with chdir(receiver):
                    STATE_MODULE.initialize_reviewer_registry(SimpleNamespace(output=registry))
                refused_nested_proof("replaced-canonical-registry-identity", spec_value)
            finally:
                registry.unlink(missing_ok=True)
                original_registry.rename(registry)
            if maintenance_mode is None:
                checked_subrepair = receiver / subrepair_archive
                checked_bytes = checked_subrepair.read_bytes()
                changed_checked = checked_bytes.replace(b"status: checked", b"status: in_progress", 1)
                self.assertNotEqual(changed_checked, checked_bytes)
                checked_subrepair.write_bytes(changed_checked)
                try:
                    refused_nested_proof("changed-checked-subrepair-publication", spec_value)
                finally:
                    checked_subrepair.write_bytes(checked_bytes)
            else:
                receipt_path = Path(self.maintenance_correspondence["path"])
                receipt_bytes = receipt_path.read_bytes()
                unavailable_receipt = receipt_path.with_name(receipt_path.name + ".unavailable-for-R")
                receipt_path.rename(unavailable_receipt)
                try:
                    refused_nested_proof("missing-accepted-maintenance-correspondence", spec_value)
                finally:
                    unavailable_receipt.rename(receipt_path)
                changed_receipt = json.loads(receipt_bytes)
                changed_receipt["core"]["original_failure_digest"] = digest("a foreign failed operation")
                receipt_path.write_text(json.dumps(changed_receipt))
                try:
                    refused_nested_proof("changed-accepted-maintenance-correspondence", spec_value)
                finally:
                    receipt_path.write_bytes(receipt_bytes)
            assert_source_held()
        # The activation reader is loaded only now (Amendment 14):
        # the receiver has just fast-forwarded onto the era
        # adoption, so the era controller it loads binds the era
        # core it descends from; loading it earlier would have
        # bound the live core the receiver started on.
        activation_spec = importlib.util.spec_from_file_location("actual_checked_repair_metadata", receiver / prefix / "restructure-plan.py")
        activation_reader = importlib.util.module_from_spec(activation_spec)
        sys.modules[activation_spec.name] = activation_reader
        with chdir(receiver):
            activation_spec.loader.exec_module(activation_reader)
        exercise_metadata_recovery(activation_reader, receiver, activation_request, spec_value,
                                   [source_state, repair_state], activation_before)
        self.assertIn("  - " + archive + "\n", (receiver / source_path).read_text())
        assert_source_held()
        commit(receiver, "Bind actual checked repair without reopening the stopped source")
        publish("versioned-checked-repair-activation", "versioned-checked-activation-owner", receiver, receiver_record, direct=True)
        assert_source_held()
        if not INSTALLED_SCRIPTS:
            # Stage D-5R B5 follow-through round 5 (#136, Amendment
            # 14): the era window is over. Adopt a core-only
            # descendant again — live core restored, wrapper entry
            # dropped — before the source checkout fast-forwards
            # below and the fresh source execution initializes, and
            # keep the following-work publish under it. (Round 8:
            # the generated layout restores its own runtime tree's
            # live core at the managed-layout path.)
            core_adoption, core_adoption_record = prepare(
                "versioned-post-activation-core-adoption", "versioned-post-activation-owner", direct=True)
            (core_adoption / prefix / "execution-state-core.py").write_bytes(
                (runtime / "execution-state-core.py").read_bytes())
            (core_adoption / prefix / "plan-execution-state.py").unlink()
            post_activation_pin = commit(core_adoption, "Publish the core-only descendant after the checked activation")
            core_policy_path = core_adoption / "docs/agent/delegation-policy.json"
            core_policy = json.loads(core_policy_path.read_bytes())
            core_policy["controller_adoption_commit"] = post_activation_pin
            core_policy_path.write_text(json.dumps(core_policy))
            commit(core_adoption, "Adopt the core-only descendant after the checked activation")
            publish("versioned-post-activation-core-adoption", "versioned-post-activation-owner",
                    core_adoption, core_adoption_record, direct=True)
            assert_source_held()

        candidate = (source / "allowed.txt").read_bytes()
        subprocess.run(["git", "stash", "push", "-m", "Preserve the classified original candidate", "--", "allowed.txt"],
                       cwd=source, check=True, capture_output=True)
        stash = subprocess.check_output(["git", "rev-parse", "refs/stash"], cwd=source, text=True).strip()
        self.assertEqual(subprocess.check_output(["git", "show", stash + ":allowed.txt"], cwd=source), candidate)
        subprocess.run(["git", "merge", "--ff-only", source_ref], cwd=source, check=True, capture_output=True)
        resumed = subprocess.run([sys.executable, str(source / prefix / "manage-task-worktrees.py"), "resume", task_path,
                                  "--owner-id", "necessity-fixture-owner"], cwd=source, text=True, capture_output=True, env=environment)
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        select(source)
        if readopt_accepted_history:
            before_init = {path: path.read_bytes() for path in (
                source / source_path, source / "docs/plan/plan.md", source / "allowed.txt",
                source_state, Path(stopped["journal"]["path"]), source_pointer)}
            accepted_bytes = repair_state.read_bytes()
            changed = json.loads(accepted_bytes)
            changed["execution_policy"]["digest"] = digest("forged accepted history")
            tampered = json.dumps(changed).encode()
            repair_state.write_bytes(tampered)
            try:
                refused = self.initialize_plan(source_path, "refused-cross-adoption-source", check=False)
                self.assertNotEqual(refused.returncode, 0)
                self.assertFalse(self.state.exists())
                self.assertFalse(self.state.with_name(self.state.name + ".events.jsonl").exists())
                self.assertFalse(self.lifecycle.exists())
                self.assertEqual(repair_state.read_bytes(), tampered)
                for path, original in before_init.items():
                    self.assertEqual(path.read_bytes(), original, str(path))
            finally:
                repair_state.write_bytes(accepted_bytes)
            before_owned_init = {**before_init, index: index.read_bytes(),
                                 Path(self.f.registry): Path(self.f.registry).read_bytes(), repair_state: accepted_bytes}
            current_owner_bytes = self.ownership.read_bytes()
            unavailable_owner = self.ownership.with_name(self.ownership.name + ".unavailable-current-authority-probe")
            self.ownership.rename(unavailable_owner)
            try:
                refused = self.initialize_plan(source_path, "refused-unowned-cross-adoption-source", check=False)
                self.assertNotEqual(refused.returncode, 0)
                self.assertFalse(self.state.exists())
                refused_journal = self.state.with_name(self.state.name + ".events.jsonl")
                self.assertFalse(refused_journal.exists())
                self.assertFalse(refused_journal.with_name(refused_journal.name + ".records").exists())
                self.assertFalse(self.lifecycle.exists())
                self.assertFalse(self.ownership.exists())
                for path, original in before_owned_init.items():
                    self.assertEqual(path.read_bytes(), original, str(path))
            finally:
                unavailable_owner.rename(self.ownership)
            self.assertEqual(self.ownership.read_bytes(), current_owner_bytes)
        self.initialize_plan(source_path, "fresh-versioned-source-after-real-checked-repair")
        transition = self.snapshot()["prior_execution"]["transition"]
        self.assertEqual(transition["kind"], "checked_repair_resume")
        self.assertEqual(transition["source_genesis_digest"], stopped["genesis_digest"])
        self.assertEqual(transition["repair_genesis_digest"], accepted_repair["genesis_digest"])
        (source / "allowed.txt").write_text("repaired\ncompleted source continuation\n")
        self.route()
        self.review(session="fresh-versioned-source-offline-clearing")
        self.accept_and_archive(source_path)
        protected[self.state] = self.state.read_bytes()
        accepted_view = json.loads(self.cli("current-work").stdout)
        source_prepared = {"branch_ref": source_owned["branch_ref"]}
        publish(task_path, "necessity-fixture-owner", source, source_prepared)
        # Source files legitimately advanced only after fresh admission; canonical old states never did.
        for path in (source_state, Path(stopped["journal"]["path"])):
            self.assertEqual(path.read_bytes(), protected[path])
        observer, observer_record = prepare("versioned-repair-history-observer", "versioned-observer-owner", direct=True)
        select(observer)
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["authority"], "advisory_only")
        self.assertEqual(restored["acceptance"], original_acceptance)
        self.assertEqual(restored["observed_consumption"], accepted_view["observed_consumption"])
        self.assertEqual(restored["prior_execution"]["transition"], transition)
        self.assertTrue(restored["unknown_historical_consumption"])
        verified = subprocess.run([sys.executable, str(observer / prefix / "restructure-plan.py"), "--verify"],
                                  cwd=observer, text=True, capture_output=True, env=environment)
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertEqual(subprocess.check_output(["git", "show", stash + ":allowed.txt"], cwd=publication), candidate)
        runtime_states = [context["predecessor_state"], source_state, repair_state, self.state]
        if nested_repair:
            runtime_states.append(failed_repair_state)
            if maintenance_mode is None:
                runtime_states.extend((subrepair_state, unrelated_state))
        unavailable = [source_pointer, self.f.registry]
        for state_path in runtime_states:
            runtime = json.loads(state_path.read_bytes())
            journal = Path(runtime["journal"]["path"])
            unavailable.extend((state_path, journal, journal.with_name(journal.name + ".records")))
        unavailable = list(dict.fromkeys(path for path in unavailable if path.exists()))
        hidden = []
        try:
            for path in unavailable:
                destination = path.with_name(path.name + ".history-verification-unavailable")
                path.rename(destination)
                hidden.append((path, destination))
            historical = subprocess.run([sys.executable, str(observer / prefix / "restructure-plan.py"), "--verify"],
                                        cwd=observer, text=True, capture_output=True, env=environment)
            self.assertEqual(historical.returncode, 0, historical.stderr)
            for path, _ in hidden:
                self.assertFalse(path.exists(), str(path))
        finally:
            for path, destination in reversed(hidden):
                destination.rename(path)
        if readopt_accepted_history:
            following_policy_path = observer / "docs/agent/delegation-policy.json"
            following_policy = json.loads(following_policy_path.read_bytes())
            following_control = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=observer, text=True).strip()
            self.assertNotEqual(following_control, following_policy["controller_adoption_commit"])
            following_policy["controller_adoption_commit"] = following_control
            following_policy_path.write_text(json.dumps(following_policy))
        following_path = "docs/plan/active/004-following-work.md"
        (observer / following_path).parent.mkdir(parents=True, exist_ok=True)
        (observer / following_path).write_text(self.repair_proposal_content)
        (observer / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n004\t" + following_path + "\tin_progress\n")
        commit(observer, "Publish actual following work after checked source completion")
        publish("versioned-repair-history-observer", "versioned-observer-owner", observer, observer_record, direct=True)
        following, following_record = prepare(following_path, "versioned-following-owner")
        select(following)
        if readopt_accepted_history:
            completed_source_state = self.state
            completed_source_bytes = completed_source_state.read_bytes()
        self.initialize_plan(following_path, "actual-work-after-versioned-repair-retirement")
        if readopt_accepted_history:
            following_init = self.snapshot()
            self.assertIsNone(following_init["prior_execution"]["transition"])
            self.assertEqual(following_init["prior_execution"]["genesis_digest"],
                             json.loads(completed_source_bytes)["genesis_digest"])
            self.assertNotEqual(following_init["genesis_digest"], json.loads(completed_source_bytes)["genesis_digest"])
            self.assertEqual(completed_source_state.read_bytes(), completed_source_bytes)
        (following / "allowed.txt").write_text("actual independently accepted following product\n")
        self.route()
        self.review(session="following-product-offline-clearing")
        self.accept_and_archive(following_path)
        following_view = json.loads(self.cli("current-work").stdout)
        publish(following_path, "versioned-following-owner", following, following_record)
        final_observer, _ = prepare("versioned-final-history-reader", "versioned-final-reader-owner", direct=True)
        select(final_observer)
        final_view = json.loads(self.cli("current-work").stdout)
        self.assertEqual(final_view["observed_consumption"], following_view["observed_consumption"])
        self.assertGreater(final_view["observed_consumption"]["formal_reviews"], accepted_view["observed_consumption"]["formal_reviews"])
        self.assertTrue(final_view["unknown_historical_consumption"])
        self.assertEqual(final_view["authority"], "advisory_only")
        for path in (source_state, repair_state):
            self.assertEqual(path.read_bytes(), protected[path])
        verified = subprocess.run([sys.executable, str(final_observer / prefix / "restructure-plan.py"), "--verify"],
                                  cwd=final_observer, text=True, capture_output=True, env=environment)
        self.assertEqual(verified.returncode, 0, verified.stderr)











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






    def test_maintenance_predecessor_evidence_recheck_binds_content_digests(self):
        helper = self.load_repair_validation_module()
        api = STATE_MODULE
        directory = Path(tempfile.mkdtemp(prefix="maintenance-recheck-evidence-"))
        self.addCleanup(shutil.rmtree, directory, True)
        for name in ("request.txt", "selection.json", "authorization.json", "started.json"):
            (directory / name).write_bytes(b"{}")
        stdout_raw = b'{"type":"thread.started","thread_id":"fixture-session"}\n'
        (directory / "stdout.jsonl").write_bytes(stdout_raw)
        # stderr exceeds its acceptance bound, which is the size ground the
        # record rests on; its content is bound by digest, not only by size.
        stderr_raw = b"e" * (api.NATIVE_STDERR_MAX_BYTES + 10)
        (directory / "stderr.txt").write_bytes(stderr_raw)
        process = directory / "process.json"
        process.write_text(json.dumps({"claim_path": str(directory / "claim.json")}))
        for path in directory.iterdir():
            path.chmod(0o600)
        basis = helper.maintenance_evidence_sizes(api, directory)
        record = {"classification": "evidence_exceeds_acceptance_bound",
                  "classification_basis": basis}
        predecessor = {"evidence_directory": str(directory)}
        with mock.patch.object(helper, "maintenance_native_modules", lambda _api: (None, None, None)):
            helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)
            # A same-length replacement of the captured output changes its
            # digest, so the recheck refuses even though every size matches.
            (directory / "stdout.jsonl").write_bytes(stdout_raw.replace(b"fixture", b"Fixture"))
            with self.assertRaises(api.StateError):
                helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)
            (directory / "stdout.jsonl").write_bytes(stdout_raw)
            # The same holds for the oversized evidence file itself.
            (directory / "stderr.txt").write_bytes(b"E" + stderr_raw[1:])
            with self.assertRaises(api.StateError):
                helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)

    def test_maintenance_predecessor_evidence_recheck_binds_predecessor_manifest(self):
        helper = self.load_repair_validation_module()
        api = STATE_MODULE
        directory = Path(tempfile.mkdtemp(prefix="maintenance-recheck-evidence-"))
        self.addCleanup(shutil.rmtree, directory, True)
        manifest_dir = Path(tempfile.mkdtemp(prefix="maintenance-recheck-manifest-"))
        self.addCleanup(shutil.rmtree, manifest_dir, True)
        for name in ("request.txt", "selection.json", "authorization.json", "started.json"):
            (directory / name).write_bytes(b"{}")
        (directory / "stdout.jsonl").write_bytes(
            b'{"type":"thread.started","thread_id":"fixture-session"}\n')
        # stderr exceeds its acceptance bound, which is the size ground the
        # record rests on.
        (directory / "stderr.txt").write_bytes(b"e" * (api.NATIVE_STDERR_MAX_BYTES + 10))
        manifest = manifest_dir / "manifest.json"

        def write_manifest(session_digest):
            manifest.write_text(json.dumps({"resource_observations": {
                "root_session_identity": {"status": "observed", "digest": session_digest}}}))
            manifest.chmod(0o600)

        write_manifest(api.digest("fixture-session"))
        process = directory / "process.json"
        process.write_text(json.dumps({
            "claim_path": str(directory / "claim.json"), "manifest_path": str(manifest)}))
        for path in directory.iterdir():
            path.chmod(0o600)
        basis = helper.maintenance_evidence_sizes(api, directory)
        basis["evidence_files"].update(helper.maintenance_manifest_evidence_sizes(api, directory))
        # The manifest itself is part of the basis, not only the resource
        # files it declares (this manifest declares none).
        self.assertIn("manifest:manifest", basis["evidence_files"])
        record = {"classification": "evidence_exceeds_acceptance_bound",
                  "classification_basis": basis}
        predecessor = {"evidence_directory": str(directory)}
        with mock.patch.object(helper, "maintenance_native_modules", lambda _api: (None, None, None)):
            helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)
            # Changing only the manifest's recorded root session identity
            # (same byte length, different digest) invalidates the record:
            # that identity is the fallback predecessor session, so leaving
            # the manifest unbound would let a successor evade the reuse
            # check against the failed generation's actual session.
            write_manifest(api.digest("altered-session"))
            with self.assertRaises(api.StateError):
                helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)
            # The process record itself is bound too: restoring the manifest
            # and repointing process.json at a byte-identical copy of it
            # still changes the record that directs the evidence reads, so
            # the recheck refuses instead of authorizing a successor whose
            # acceptance would reject the altered path.
            write_manifest(api.digest("fixture-session"))
            manifest_copy = manifest_dir / "manifest-copy.json"
            manifest_copy.write_bytes(manifest.read_bytes())
            manifest_copy.chmod(0o600)
            process.write_text(json.dumps({
                "claim_path": str(directory / "claim.json"),
                "manifest_path": str(manifest_copy)}))
            with self.assertRaises(api.StateError):
                helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)

    def test_maintenance_predecessor_evidence_recheck_binds_all_evidence_for_no_verdict(self):
        helper = self.load_repair_validation_module()
        api = STATE_MODULE
        reader = self.load_parent_authority_module()
        directory = Path(tempfile.mkdtemp(prefix="maintenance-recheck-evidence-"))
        self.addCleanup(shutil.rmtree, directory, True)
        manifest_dir = Path(tempfile.mkdtemp(prefix="maintenance-recheck-manifest-"))
        self.addCleanup(shutil.rmtree, manifest_dir, True)
        for name in ("request.txt", "selection.json", "authorization.json", "started.json"):
            (directory / name).write_bytes(b"{}")
        stdout_raw = b'{"type":"thread.started","thread_id":"fixture-session"}\n'
        (directory / "stdout.jsonl").write_bytes(stdout_raw)
        (directory / "stderr.txt").write_bytes(b"fixture stderr\n")
        manifest = manifest_dir / "manifest.json"
        manifest.write_text(json.dumps({"resource_observations": {
            "root_session_identity": {"status": "observed",
                                      "digest": api.digest("fixture-session")}}}))
        manifest.chmod(0o600)
        process = directory / "process.json"
        process.write_text(json.dumps({
            "claim_path": str(directory / "claim.json"), "manifest_path": str(manifest)}))
        for path in directory.iterdir():
            path.chmod(0o600)
        # The basis the no-verdict classification records: the captured output
        # plus the complete retained evidence, manifest included.
        basis = {"stdout_digest": api.digest(stdout_raw),
                 "stdout_bytes": len(stdout_raw), "reviewer_messages": 1}
        basis.update(helper.maintenance_evidence_sizes(api, directory))
        basis["evidence_files"].update(helper.maintenance_manifest_evidence_sizes(api, directory))
        self.assertIn("manifest:manifest", basis["evidence_files"])
        self.assertIn("stderr.txt", basis["evidence_files"])
        self.assertIn("process.json", basis["evidence_files"])
        record = {"classification": "reviewer_stated_no_verdict",
                  "classification_basis": basis}
        predecessor = {"evidence_directory": str(directory)}
        with mock.patch.object(helper, "maintenance_native_modules", lambda _api: (reader, None, None)):
            helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)
            # Deleting the predecessor manifest after supersession refuses:
            # acceptance reads the predecessor session back from it, so a
            # missing manifest must stop the superseding dispatch, not only
            # fail the successor's acceptance after the generation is spent.
            manifest.unlink()
            with self.assertRaises(api.StateError):
                helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)


    def test_maintenance_adoption_pin_advancement_proof(self):
        helper = self.load_repair_validation_module()
        api = STATE_MODULE
        root = Path(tempfile.mkdtemp(prefix="maintenance-pin-advancement-"))
        self.addCleanup(shutil.rmtree, root, True)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
        policy = root / "docs/agent/delegation-policy.json"
        policy.parent.mkdir(parents=True)

        def commit(message, pin, marker=None):
            policy.write_text(json.dumps({"controller_adoption_commit": pin}))
            if marker is not None:
                (root / marker).write_text("unrelated fixture change\n")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", message], cwd=root, check=True)
            return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

        first = commit("Publish the policy before any adoption", None)
        second = commit("Publish the first adoption value", first)
        unpublished = commit("Advance the head without publishing a new adoption value",
                             first, marker="unrelated.txt")
        self.assertNotEqual(unpublished, second)
        third = commit("Publish the second adoption value", second)
        fourth = commit("Publish the third adoption value", third)
        tree = subprocess.check_output(["git", "rev-parse", fourth + "^{tree}"], cwd=root, text=True).strip()
        side = subprocess.check_output(["git", "commit-tree", tree, "-m", "Unreachable side commit"],
                                       cwd=root, text=True).strip()
        registry = api.read_reviewer_registry(self.f.registry)
        reference = api.reviewer_registry_reference(registry)

        def packet(pin):
            return {"schema_version": 1, "purpose": "accepted_maintenance_correspondence",
                    "source_genesis_digest": digest("source genesis"),
                    "source_plan_digest": digest("source plan"),
                    "failure_digest": digest("failure"), "diagnosis_digest": digest("diagnosis"),
                    "classification_digest": digest("classification"),
                    "maintenance_originals_digest": digest("originals"),
                    "maintenance_product_commit": "a" * 40,
                    "maintenance_product_digest": digest("product"),
                    "adopted_control_commit": pin, "reviewer_registry": reference}

        with chdir(root):
            # The scan reports exactly the values the policy actually
            # published, in publication order; a head commit that never
            # carried a new value publishes nothing.
            self.assertEqual(helper.maintenance_published_adoption_values(api),
                             [first, second, third])
            # Each generation's recorded pin proves under its own value,
            # including the current pin itself.
            helper.maintenance_prove_recorded_pin(api, first, third)
            helper.maintenance_prove_recorded_pin(api, second, third)
            helper.maintenance_prove_recorded_pin(api, third, third)
            # An ancestor commit that was never a published adoption value
            # does not prove, and neither does a commit that is not an
            # ancestor of the current pin at all.
            for recorded in (unpublished, side, fourth, "not-a-commit"):
                with self.assertRaises(api.StateError, msg=recorded):
                    helper.maintenance_prove_recorded_pin(api, recorded, third)
            predecessor = {"packet": packet(second)}
            record = {"predecessor_adopted_control_commit": second,
                      "successor_adopted_control_commit": third}
            # A genuine advancement along the record's binding matches.
            helper.maintenance_packet_matches_predecessor(api, predecessor, packet(third), registry, record)
            # The record's predecessor pin must be the predecessor packet's
            # own pin.
            with self.assertRaises(api.StateError):
                helper.maintenance_packet_matches_predecessor(
                    api, predecessor, packet(third), registry,
                    {**record, "predecessor_adopted_control_commit": first})
            # A successor pin that is not a descendant of the predecessor pin
            # (a backward move) refuses.
            with self.assertRaises(api.StateError):
                helper.maintenance_packet_matches_predecessor(
                    api, {"packet": packet(third)}, packet(first), registry,
                    {"predecessor_adopted_control_commit": third,
                     "successor_adopted_control_commit": first})
            # A superseding packet whose pin is not the record's successor
            # pin refuses (an adoption intervened after supersession).
            with self.assertRaises(api.StateError):
                helper.maintenance_packet_matches_predecessor(
                    api, predecessor, packet(second), registry, record)
            # Every other packet field stays exact-match across generations.
            altered = packet(third)
            altered["failure_digest"] = digest("another failure")
            with self.assertRaises(api.StateError):
                helper.maintenance_packet_matches_predecessor(api, predecessor, altered, registry, record)


    def test_maintenance_predecessor_evidence_recheck_detects_changed_evidence(self):
        helper = self.load_repair_validation_module()
        api = STATE_MODULE
        reader = self.load_parent_authority_module()

        def evidence_directory(stdout_raw):
            directory = Path(tempfile.mkdtemp(prefix="maintenance-recheck-evidence-"))
            self.addCleanup(shutil.rmtree, directory, True)
            for name in ("request.txt", "selection.json", "authorization.json",
                         "started.json", "stderr.txt"):
                (directory / name).write_bytes(b"{}")
            (directory / "process.json").write_bytes(b"{}")
            (directory / "stdout.jsonl").write_bytes(stdout_raw)
            for path in directory.iterdir():
                path.chmod(0o600)
            return directory

        with mock.patch.object(
                helper, "maintenance_native_modules", lambda _api: (reader, None, None)):
            # The no-verdict basis binds the captured output by digest and size
            # and the complete retained evidence besides: unchanged evidence
            # passes, changed or deleted output refuses.
            stdout_raw = b"{}\n"
            directory = evidence_directory(stdout_raw)
            predecessor = {"evidence_directory": str(directory)}
            no_verdict_basis = {"stdout_digest": api.digest(stdout_raw),
                                "stdout_bytes": len(stdout_raw),
                                "reviewer_messages": 1}
            no_verdict_basis.update(helper.maintenance_evidence_sizes(api, directory))
            record = {"classification": "reviewer_stated_no_verdict",
                      "classification_basis": no_verdict_basis}
            helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)
            (directory / "stdout.jsonl").write_bytes(b"{\"changed\": true}\n")
            with self.assertRaises(api.StateError) as raised:
                helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)
            self.assertIn("changed after its supersession", str(raised.exception))
            (directory / "stdout.jsonl").write_bytes(stdout_raw)
            # Deleting another retained evidence file (stderr) refuses too:
            # the no-verdict recheck is not limited to the captured output.
            (directory / "stderr.txt").unlink()
            with self.assertRaises(api.StateError):
                helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)
            (directory / "stdout.jsonl").unlink()
            with self.assertRaises(api.StateError):
                helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)

            # The size basis binds every evidence file's size and bound: the
            # oversized file shrunk back under its bound, or deleted, refuses.
            directory = evidence_directory(b"{}\n")
            predecessor = {"evidence_directory": str(directory)}
            os.truncate(directory / "stderr.txt", api.NATIVE_STDERR_MAX_BYTES + 1)
            record = {"classification": "evidence_exceeds_acceptance_bound",
                      "classification_basis": helper.maintenance_evidence_sizes(api, directory)}
            helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)
            os.truncate(directory / "stderr.txt", 0)
            with self.assertRaises(api.StateError) as raised:
                helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)
            self.assertIn("changed after its supersession", str(raised.exception))
            (directory / "stderr.txt").unlink()
            with self.assertRaises(api.StateError):
                helper.maintenance_predecessor_evidence_recheck(api, predecessor, record)



    def load_repair_validation_module(self):
        candidates = (STATE_SCRIPT.parent / "project_workflow" / "repair_validation.py",
                      STATE_SCRIPT.parent / "repair_validation.py")
        path = next(candidate for candidate in candidates if candidate.is_file())
        spec = importlib.util.spec_from_file_location("repair_validation_fixture", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        with mock.patch.object(sys, "dont_write_bytecode", True):
            spec.loader.exec_module(module)
        return module

    def load_parent_authority_module(self):
        candidates = (STATE_SCRIPT.parent / "project_workflow" / "parent_authority.py",
                      STATE_SCRIPT.parent / "parent_authority.py")
        path = next(candidate for candidate in candidates if candidate.is_file())
        spec = importlib.util.spec_from_file_location("parent_authority_fixture", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        with mock.patch.object(sys, "dont_write_bytecode", True):
            spec.loader.exec_module(module)
        return module

    def test_maintenance_patch_forms_change_only_genuine_index_lines(self):
        helper = self.load_repair_validation_module()
        genuine_old, genuine_new = "a" * 40, "b" * 40
        added_old, added_new = "c" * 40, "d" * 40
        context_old, context_new = "e" * 40, "f" * 40
        plain_old, plain_new = "0" * 40, "9" * 40
        patch = (
            b"diff --git a/one.txt b/one.txt\n"
            + b"index " + genuine_old.encode() + b".." + genuine_new.encode() + b" 100644\n"
            + b"--- a/one.txt\n+++ b/one.txt\n@@ -1 +1 @@\n-old\n"
            + b"+index " + added_old.encode() + b".." + added_new.encode() + b" 100644\n"
            + b" index " + context_old.encode() + b".." + context_new.encode() + b" 100644\n"
            + b"diff --git a/two.txt b/two.txt\n"
            + b"index " + plain_old.encode() + b".." + plain_new.encode() + b"\n"
            + b"--- a/two.txt\n+++ b/two.txt\n@@ -1 +1 @@\n-x\n+y\n")
        forms = helper.maintenance_patch_forms(patch)
        self.assertEqual(forms[0], patch)
        self.assertEqual(len(set(forms)), len(forms))
        expected_abbreviated = (
            patch.replace(genuine_old.encode(), genuine_old[:8].encode())
                 .replace(genuine_new.encode(), genuine_new[:8].encode())
                 .replace(plain_old.encode(), plain_old[:8].encode())
                 .replace(plain_new.encode(), plain_new[:8].encode()))
        self.assertIn(expected_abbreviated, forms)
        for form in forms:
            self.assertIn(b"+index " + added_old.encode() + b".." + added_new.encode() + b" 100644\n", form)
            self.assertIn(b" index " + context_old.encode() + b".." + context_new.encode() + b" 100644\n", form)

    def test_maintenance_patch_forms_accept_assessed_form_and_reject_other_product(self):
        helper = self.load_repair_validation_module()
        api = STATE_MODULE
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Fixture"], cwd=repo, check=True)
            (repo / "one.txt").write_text("before\n")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-qm", "base"], cwd=repo, check=True)
            base = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            (repo / "one.txt").write_text("after\n")
            subprocess.run(["git", "commit", "-qam", "product"], cwd=repo, check=True)
            product = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            scope = ["one.txt"]
            full = api.git_output(repo, "diff", "--binary", "--full-index", "--no-ext-diff", "--no-textconv",
                                  base, product, "--", *scope)
            assessed = api.git_output(repo, "diff", "--binary", "--no-ext-diff", "--no-textconv",
                                      base, product, "--", *scope)
            accepted = {api.digest(form) for form in helper.maintenance_patch_forms(full)}
            self.assertIn(api.digest(assessed), accepted)
            self.assertIn(api.digest(full), accepted)
            (repo / "one.txt").write_text("different\n")
            subprocess.run(["git", "commit", "-qam", "other product"], cwd=repo, check=True)
            other = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            other_assessed = api.git_output(repo, "diff", "--binary", "--no-ext-diff", "--no-textconv",
                                            base, other, "--", *scope)
            self.assertNotIn(api.digest(other_assessed), accepted)

    def test_versioned_repair_rebind_maintenance_pin_composition(self):
        self.exercise_versioned_repair_metadata_composition(generated=INSTALLED_SCRIPTS is not None)

    def test_generated_versioned_repair_rebind_maintenance_pin_composition(self):
        self.exercise_versioned_repair_metadata_composition(generated=True)

    def test_versioned_checked_resumed_repair_preserves_original_source(self):
        self.exercise_versioned_repair_metadata_composition(
            generated=INSTALLED_SCRIPTS is not None, nested_repair=True)

    def test_versioned_accepted_history_survives_descendant_pin(self):
        self.exercise_versioned_repair_metadata_composition(
            generated=INSTALLED_SCRIPTS is not None, nested_repair=True, readopt_accepted_history=True)

    def test_checked_repair_resume_restores_after_managed_publication(self):
        """Actual managed history composition; receipts remain explicitly offline."""
        self.setup_policy(validation=["git diff --check"])
        # Stage D-5R B5 follow-through round 8 (#136, Amendment 19):
        # the fixture adoption pin pairs the era wrapper with the
        # live core, and the managed publishes below pass the
        # manager's canonical gate, which executes the governing
        # pin's wrapper against the target's physical core. No
        # operation in this composition authenticates the era
        # repair controller, so — the Amendment 14 split
        # transplanted by controller role — the lineage adopts a
        # core-only descendant before the initialize that binds the
        # policy, and the gate falls back to the core itself.
        (self.repo / "scripts/plan-execution-state.py").unlink()
        core_only = self.commit("Publish the core-only descendant for the managed checked-repair lineage")
        self.policy["controller_adoption_commit"] = core_only
        self.policy_file.write_text(json.dumps(self.policy))
        subprocess.run(["git", "add", "docs/agent/delegation-policy.json"],
                       cwd=self.repo, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "Adopt the core-only descendant for the managed checked-repair lineage"],
                       cwd=self.repo, check=True, capture_output=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.policy["unknown_historical_consumption"] = True
        self.policy_file.write_text(json.dumps(self.policy))
        publication = self.repo
        source_ref = subprocess.check_output(
            ["git", "symbolic-ref", "HEAD"], cwd=publication, text=True).strip()
        guard = self.governed_checkout()
        source = self.repo
        source_record = json.loads(self.ownership.read_bytes())
        source_path = "docs/plan/active/001-test.md"
        repair_path = "docs/plan/active/002-child.md"
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

        def prepare_task(task, owner, *, direct=False):
            selector = ["--direct-task", task] if direct else [task]
            process = subprocess.run(
                [sys.executable, "-B", str(publication / "scripts/manage-task-worktrees.py"),
                 "prepare", *selector, "--source-ref", source_ref,
                 "--allowed-root", str(self.base / "managed-tasks"), "--owner-id", owner,
                 "--purpose", "Exercise the bounded managed checked-repair history fixture."],
                cwd=publication, text=True, capture_output=True, env=environment)
            self.assertEqual(process.returncode, 0, process.stderr)
            result = json.loads(process.stdout)
            worktree = Path(result["worktree"])
            record = json.loads(Path(result["record"]).read_bytes())
            for label, path in guard.metadata_paths(guard.repository_identity(worktree), record["task"]).items():
                if label != "directory":
                    self.addCleanup(path.unlink, missing_ok=True)
            return worktree, result

        def publish_task(task, owner, worktree, prepared, *, direct=False):
            head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=worktree, text=True).strip()
            selector = ["--direct-task", task] if direct else [task]
            process = subprocess.run(
                [sys.executable, "-B", str(worktree / "scripts/manage-task-worktrees.py"),
                 "publish", *selector, "--owner-id", owner, "--accepted-commit", head],
                cwd=worktree, text=True, capture_output=True, env=environment)
            self.assertEqual(process.returncode, 0, process.stderr)
            result = json.loads(process.stdout)
            self.assertTrue(result["worktree_removed"])
            self.assertTrue(result["branch_removed"])
            self.assertFalse(worktree.exists())
            branch = subprocess.run(
                ["git", "show-ref", "--verify", "--quiet", prepared["branch_ref"]],
                cwd=publication, capture_output=True)
            self.assertNotEqual(branch.returncode, 0)

        self.initialize()
        self.confirm_current_repair_failure()
        self.record("repair_classification", self.repair_classification())
        stopped = self.snapshot()
        protected = {
            self.state: self.state.read_bytes(),
            Path(stopped["journal"]["path"]): Path(stopped["journal"]["path"]).read_bytes(),
        }
        candidate = (source / "allowed.txt").read_bytes()
        original_view = json.loads(self.cli("current-work").stdout)

        declaration, declaration_record = prepare_task(
            "checked-repair-declaration", "repair-declaration-owner", direct=True)
        original_plan = (declaration / source_path).read_text()
        deferred_plan = original_plan.replace("status: in_progress\n", "status: deferred\n").replace(
            "primary_invariant: one invariant\n",
            "primary_invariant: one invariant\npredecessor_plans:\n  - " + repair_path + "\n")
        deferred_index = (
            "# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path
            + "\tdeferred\n002\t" + repair_path + "\tin_progress\n")
        (declaration / source_path).write_text(deferred_plan)
        (declaration / repair_path).write_text(original_plan)
        (declaration / "docs/plan/plan.md").write_text(deferred_index)
        (source / source_path).write_text(deferred_plan)
        (source / "docs/plan/plan.md").write_text(deferred_index)
        subprocess.run(
            ["git", "add", "--", source_path, repair_path, "docs/plan/plan.md"],
            cwd=declaration, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-qm", "Publish the classified separate repair"],
            cwd=declaration, check=True, capture_output=True)
        publish_task(
            "checked-repair-declaration", "repair-declaration-owner",
            declaration, declaration_record, direct=True)

        repair, repair_record = prepare_task(repair_path, "separate-repair-owner")
        self.repo = self.f.repo = repair
        self.f.plan, self.f.child_plan = repair / source_path, repair / repair_path
        self.driver = repair / "scripts/execution-state-core.py"
        self.policy_file = repair / "docs/agent/delegation-policy.json"
        self.initialize_plan(repair_path, "managed-separate-repair")
        (repair / "allowed.txt").write_text("repaired\n")
        self.route()
        self.review(session="managed-separate-repair-offline-review")
        repair_archive = self.accept_and_archive(repair_path)
        repair_accepted = self.snapshot()
        protected[self.state] = self.state.read_bytes()
        publish_task(repair_path, "separate-repair-owner", repair, repair_record)

        activation, activation_record = prepare_task(
            "checked-source-activation", "source-activation-owner", direct=True)
        (activation / source_path).write_text(
            (activation / source_path).read_text().replace(
                "status: deferred\n", "status: in_progress\n").replace(repair_path, repair_archive))
        (activation / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n001\t" + source_path + "\tin_progress\n")
        subprocess.run(
            ["git", "add", "--", source_path, "docs/plan/plan.md"],
            cwd=activation, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-qm", "Bind the exact checked repair before source resumption"],
            cwd=activation, check=True, capture_output=True)
        publish_task(
            "checked-source-activation", "source-activation-owner",
            activation, activation_record, direct=True)
        subprocess.run(
            ["git", "stash", "push", "-m", "Retain the original stopped candidate"],
            cwd=source, check=True, capture_output=True)
        stash = subprocess.check_output(["git", "rev-parse", "refs/stash"], cwd=source, text=True).strip()
        self.assertEqual(subprocess.check_output(["git", "show", stash + ":allowed.txt"], cwd=source), candidate)
        subprocess.run(["git", "merge", "--ff-only", source_ref], cwd=source, check=True, capture_output=True)
        resumed_task, _ = prepare_task(source_path, "necessity-fixture-owner")
        self.assertEqual(resumed_task, source)

        self.repo = self.f.repo = source
        self.f.plan, self.f.child_plan = source / source_path, source / repair_path
        self.driver = source / "scripts/execution-state-core.py"
        self.policy_file = source / "docs/agent/delegation-policy.json"
        self.initialize_plan(source_path, "managed-fresh-source-resume")
        transition = self.snapshot()["prior_execution"]["transition"]
        self.assertEqual(transition["kind"], "checked_repair_resume")
        self.assertEqual(transition["source_genesis_digest"], stopped["genesis_digest"])
        self.assertEqual(transition["repair_genesis_digest"], repair_accepted["genesis_digest"])
        (source / "allowed.txt").write_text("repaired\nsource continuation\n")
        self.route()
        self.review(session="managed-source-resume-offline-review")
        self.accept_and_archive(source_path)
        protected[self.state] = self.state.read_bytes()
        accepted_view = json.loads(self.cli("current-work").stdout)
        publish_task(source_path, "necessity-fixture-owner", source, source_record)

        receiver, _ = prepare_task("checked-repair-history-reader", "history-reader-owner", direct=True)
        self.repo = self.f.repo = receiver
        self.driver = receiver / "scripts/execution-state-core.py"
        restored = json.loads(self.cli("current-work").stdout)
        self.assertEqual(restored["authority"], "advisory_only")
        self.assertEqual(restored["acceptance"], original_view["acceptance"])
        self.assertEqual(restored["prior_execution"]["transition"], transition)
        self.assertEqual(restored["observed_consumption"], accepted_view["observed_consumption"])
        self.assertTrue(restored["unknown_historical_consumption"])
        self.assertNotEqual(self.cli(
            "check", self.state, "--run-id", self.run_id, "--operation", "archive", check=False).returncode, 0)
        for path, original in protected.items():
            self.assertEqual(path.read_bytes(), original)

        transcript = Path(restored["review_evidence"]["transcript"])
        if not transcript.is_absolute():
            transcript = receiver / transcript
        transcript_bytes = transcript.read_bytes()
        try:
            transcript.write_bytes(transcript_bytes + b"{}\n")
            self.assertNotEqual(self.cli("current-work", check=False).returncode, 0)
            for path, original in protected.items():
                self.assertEqual(path.read_bytes(), original)
        finally:
            transcript.write_bytes(transcript_bytes)
        recovered = json.loads(self.cli("current-work").stdout)
        self.assertEqual(recovered["authority"], "advisory_only")
        self.assertEqual(recovered["acceptance"], original_view["acceptance"])
        self.assertEqual(recovered["prior_execution"]["transition"], transition)
        self.assertEqual(recovered["observed_consumption"], accepted_view["observed_consumption"])
        for path, original in protected.items():
            self.assertEqual(path.read_bytes(), original)
        self.assertEqual(subprocess.check_output(
            ["git", "show", stash + ":allowed.txt"], cwd=publication), candidate)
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

    def retirement_instruction(self, state, *, label="retirement-instruction", genesis=None):
        return self.file(label, {
            "schema_version": 1, "record_type": "unstarted_fresh_retirement_instruction",
            "instruction": "Retire this exact unstarted fresh execution in the offline fixture only.",
            "execution_genesis_digest": genesis or state["genesis_digest"],
            "plan_digest": state["plan_digest"]})

    def retire(self, *, instruction=None, instruction_digest=None, lifecycle="recorded", check=True):
        state = self.snapshot()
        instruction = instruction or self.retirement_instruction(state)
        arguments = ["retire-unstarted-fresh", self.state, "--run-id", self.run_id,
                     "--event-id", "retire-1", "--owner-instruction", instruction,
                     "--owner-instruction-digest",
                     instruction_digest or digest(instruction.read_bytes())]
        if lifecycle == "recorded":
            arguments += ["--lifecycle-state", self.lifecycle]
        elif lifecycle == "other":
            arguments += ["--lifecycle-state", self.base / "other-lifecycle.json"]
        return self.cli(*arguments, check=check)

    def admit_retirement_successor(self, label, *, policy_commit=None, check=True, advancement=None):
        state_path = self.base / f"{label}.json"
        lifecycle_path = self.base / f"{label}-lifecycle.json"
        arguments = ["init", state_path, "--run-id", label, "--plan", "docs/plan/active/001-test.md",
                     "--plan-digest", digest(self.f.plan.read_bytes()), "--source-head", self.source,
                     "--primary-invariant-digest", digest("one invariant"),
                     "--lifecycle-state", lifecycle_path,
                     "--implementation-mode", "parent_direct", "--reviewer-registry", self.f.registry,
                     "--execution-policy", "docs/agent/delegation-policy.json",
                     "--execution-policy-commit", policy_commit or self.source]
        if advancement is not None:
            instruction_path = Path(advancement)
            arguments += ["--advancement-instruction", str(instruction_path),
                          "--advancement-instruction-digest", digest(instruction_path.read_bytes())]
        result = self.cli(*arguments, check=check)
        if check:
            self.state, self.lifecycle, self.run_id = state_path, lifecycle_path, label
        return result

    def retired_timeout_execution(self):
        """Admit one fresh parent-timeout execution and retire it unstarted."""
        fixture = self.fresh_timeout_execution()
        self.retire()
        return fixture

    def advance_baseline(self, content, *, message="Advance the product baseline"):
        """Commit an allowed.txt change and publish a policy pin at it.

        Returns the advancement commit, which becomes the successor's
        advancement anchor once the policy names it.
        """
        (self.repo / "allowed.txt").write_text(content, encoding="utf-8")
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", message], cwd=self.repo, check=True)
        anchor = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        policy_path = self.repo / "docs/agent/delegation-policy.json"
        policy = json.loads(policy_path.read_text())
        policy["controller_adoption_commit"] = anchor
        policy_path.write_text(json.dumps(policy))
        subprocess.run(["git", "add", "docs/agent/delegation-policy.json"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish the advanced adoption pin"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        return anchor

    def advancement_instruction(self, anchor, retired_head, successor_head, *, label="advancement-instruction",
                                retired=None, plan_digest=None, digest_value=None):
        """Write one advancement owner instruction for a retired-to-successor move."""
        retired = retired if retired is not None else self.snapshot()
        with chdir(self.repo):
            module = STATE_MODULE.necessity_repair_validation()
            computed = module.advancement_digest(STATE_MODULE, retired_head, successor_head, ["allowed.txt"])
        value = {
            "schema_version": 1,
            "record_type": "retirement_advancement_instruction",
            "instruction": "Advance the retired execution's product baseline by the digest named here, in the offline fixture only.",
            "advancement_digest": digest_value or computed,
            "definition_version": STATE_MODULE.ADVANCEMENT_DIGEST_VERSION,
            "anchor": anchor,
            "execution_genesis_digest": retired["genesis_digest"],
            "plan_digest": plan_digest or retired["plan_digest"],
        }
        return self.file(label, value)

    def successor_transition(self, transition, retired, child):
        """Call the transition verifier in the test repository."""
        with chdir(self.repo):
            module = STATE_MODULE.necessity_repair_validation()
            return module.retirement_successor_transition(STATE_MODULE, transition, retired, child)

    def successor_child(self, state, *, source_head=None, pin=None):
        """Build one successor child record from a retained state snapshot."""
        policy = json.loads(json.dumps(state["execution_policy"]))
        if pin is not None:
            policy["value"]["controller_adoption_commit"] = pin
        return {
            "plan_path": state["plan_path"],
            "primary_invariant_digest": state["primary_invariant_digest"],
            "source_head": source_head or state["source_head"],
            "plan_digest": state["plan_digest"],
            "execution_policy": policy,
        }

    def successor_transition_record(self, retired):
        """Build the five-key successor transition for one retired execution."""
        reference = retired["retirement"]
        return {
            "kind": STATE_MODULE.RETIREMENT_TRANSITION_KIND,
            "predecessor_genesis_digest": retired["genesis_digest"],
            "retirement_record_digest": reference["event_digest"],
            "source_genesis_digest": retired["prior_execution"]["genesis_digest"],
            "correspondence_digest": reference["evidence"]["predecessor"]["correspondence_digest"],
        }

    def diverged_branch(self, base, *, allowed_content, pin="anchor", plan_head=None, branch="diverged"):
        """Create a branch from base whose plan matches plan_head.

        The branch holds the plan, index and required specifications copied
        from plan_head, the given allowed.txt content, and a policy naming
        the pin (the advancement commit itself when pin is "anchor").
        Returns the branch head and the anchor.
        """
        plan_head = plan_head or self.source
        plan_bytes = subprocess.check_output(
            ["git", "show", f"{plan_head}:docs/plan/active/001-test.md"], cwd=self.repo)
        index_bytes = subprocess.check_output(
            ["git", "show", f"{plan_head}:docs/plan/plan.md"], cwd=self.repo)
        agents_bytes = subprocess.check_output(["git", "show", f"{plan_head}:AGENTS.md"], cwd=self.repo)
        spec_bytes = subprocess.check_output(
            ["git", "show", f"{plan_head}:docs/agent/SPEC_PRESERVED_PLANS.md"], cwd=self.repo)
        policy_bytes = subprocess.check_output(
            ["git", "show", f"{plan_head}:docs/agent/delegation-policy.json"], cwd=self.repo)
        subprocess.run(["git", "checkout", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "checkout", "-q", "-b", branch, base], cwd=self.repo, check=True)
        # The branch carries the controller files from the plan head, so a
        # branch rooted before the controller was published still names an
        # anchor the controller can load its published module from. This
        # covers the root scripts, the template copies, and the routing
        # file, which the published-module binding reads from the pin.
        subprocess.run(["git", "checkout", "-q", plan_head, "--", "scripts/",
                        "template/.project-agent-workflow/scripts/", "docs/agent/spec-index.yaml"],
                       cwd=self.repo, check=True)
        (self.repo / "docs/plan/active/001-test.md").write_bytes(plan_bytes)
        (self.repo / "docs/plan/plan.md").write_bytes(index_bytes)
        (self.repo / "AGENTS.md").write_bytes(agents_bytes)
        (self.repo / "docs/agent").mkdir(parents=True, exist_ok=True)
        (self.repo / "docs/agent/SPEC_PRESERVED_PLANS.md").write_bytes(spec_bytes)
        (self.repo / "allowed.txt").write_text(allowed_content, encoding="utf-8")
        subprocess.run(["git", "add", "--", "docs/plan/active/001-test.md", "docs/plan/plan.md",
                        "AGENTS.md", "docs/agent/SPEC_PRESERVED_PLANS.md", "allowed.txt"],
                       cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Diverged successor baseline"], cwd=self.repo, check=True)
        advancement = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        anchor = advancement if pin == "anchor" else pin
        policy = json.loads(policy_bytes)
        policy["controller_adoption_commit"] = anchor
        (self.repo / "docs/agent/delegation-policy.json").write_text(json.dumps(policy))
        subprocess.run(["git", "add", "docs/agent/delegation-policy.json"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish the diverged adoption pin"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        return self.source, anchor

    def fresh_timeout_execution(self):
        fixture = self.parent_timeout_fixture()
        self.parent_timeout_start(fixture)
        return fixture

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

    def test_retirement_and_successor_admission_end_to_end(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        self.assertEqual(fresh["candidate_lifecycle_path"], str(Path(self.lifecycle).resolve()))
        self.route()
        routed = self.snapshot()
        settled_claim = {"schema_version": 1, "record_type": "native_dispatch_claim",
                         "route_packet_digest": routed["current_work"]["route"]["evidence"]["probe_packet_digest"],
                         "execution_genesis_digest": routed["genesis_digest"],
                         "state_path": str(self.state), "run_id": self.run_id, "purpose": "route",
                         "native_run_id": "native-claim-settled",
                         "evidence_directory": str(self.base / "native-claim-settled-evidence"),
                         "packet_digest": routed["current_work"]["route"]["evidence"]["probe_packet_digest"],
                         "request_digest": digest("settled route request"),
                         "preparation_digest": digest("settled route preparation"),
                         "runtime": {}}
        settled_path = self.base / ("native-dispatch-" + digest("settled claim key")[7:] + ".json")
        settled_path.write_text(json.dumps(settled_claim))
        settled_path.chmod(0o600)
        with chdir(self.repo):
            pointer = STATE_MODULE.necessity_index(self.repo)
        pointer_before = pointer.read_bytes()
        retired = self.retire(lifecycle="omit")
        self.assertIn('"retired": true', retired.stdout)
        state = self.snapshot()
        self.assertEqual(state["state"], "active")
        self.assertEqual(state["retirement"]["evidence"]["lifecycle_path"],
                         {"state": "verified", "path": str(Path(self.lifecycle).resolve())})
        self.assertEqual(state["retirement"]["evidence"]["predecessor"]["transition_kind"],
                         "parent_validation_timeout")
        self.assertEqual(pointer.read_bytes(), pointer_before)
        self.serial += 1
        refused = self.cli("record", self.state, "--run-id", self.run_id,
                           "--event-id", f"event-{self.serial}", "--event-type", "elapsed_checkpoint",
                           "--implementation-mode", "parent_direct", "--lifecycle-state", self.lifecycle,
                           check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("retired execution is terminal", refused.stderr)
        check = self.cli("check", self.state, "--run-id", self.run_id,
                         "--operation", "execution", check=False)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("retired execution is terminal", check.stderr)
        with chdir(self.repo):
            with self.assertRaisesRegex(STATE_MODULE.StateError, "retired execution is terminal"):
                STATE_MODULE.necessity_context(state, runnable=True)
            STATE_MODULE.necessity_context(state)
        self.admit_retirement_successor("retirement-successor")
        successor = self.snapshot()
        transition = successor["prior_execution"]["transition"]
        self.assertEqual(transition["kind"], "retired_fresh_successor")
        self.assertEqual(transition["predecessor_genesis_digest"], fresh["genesis_digest"])
        self.assertEqual(transition["source_genesis_digest"], fresh["prior_execution"]["genesis_digest"])
        self.assertIsNone(transition["correspondence_digest"])
        self.route()
        self.assertEqual(self.gate("execution").returncode, 0)
        competing = self.admit_retirement_successor("retirement-competitor", check=False)
        self.assertNotEqual(competing.returncode, 0)
        self.assertFalse((self.base / "retirement-competitor.json").exists())

    def test_retirement_refuses_unsettled_native_dispatch_claim(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        claim = {"schema_version": 1, "record_type": "native_dispatch_claim",
                 "route_packet_digest": digest("unsettled route packet"),
                 "execution_genesis_digest": fresh["genesis_digest"],
                 "state_path": str(self.state), "run_id": self.run_id, "purpose": "route",
                 "native_run_id": "native-claim-fixture",
                 "evidence_directory": str(self.base / "native-claim-evidence"),
                 "packet_digest": digest("unsettled route packet"),
                 "request_digest": digest("unsettled route request"),
                 "preparation_digest": digest("unsettled route preparation"),
                 "runtime": {}}
        claim_path = self.base / ("native-dispatch-" + digest("claim key")[7:] + ".json")
        claim_path.write_text(json.dumps(claim))
        claim_path.chmod(0o600)
        refused = self.retire(check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("bound native dispatch claim is unsettled", refused.stderr)
        # A claim bound to another execution does not block this retirement.
        claim["execution_genesis_digest"] = digest("another execution")
        claim_path.write_text(json.dumps(claim))
        self.retire()
        self.assertIn("retirement", self.snapshot())

    def test_retirement_refusals(self):
        self.fresh_timeout_execution()
        wrong_digest = self.retire(instruction_digest=digest("another instruction"), check=False)
        self.assertNotEqual(wrong_digest.returncode, 0)
        self.assertNotIn("retirement", self.snapshot())
        foreign = self.retirement_instruction(self.snapshot(), label="foreign-instruction",
                                              genesis=digest("another execution"))
        refused = self.retire(instruction=foreign, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertNotIn("retirement", self.snapshot())
        self.assess()
        product = self.retire(check=False)
        self.assertNotEqual(product.returncode, 0)
        self.assertNotIn("retirement", self.snapshot())

    def test_retirement_refuses_open_review(self):
        self.fresh_timeout_execution()
        self.route()
        self.reserve_review()
        refused = self.retire(check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertNotIn("retirement", self.snapshot())

    def test_retirement_refuses_unrecognized_journal_record(self):
        self.fresh_timeout_execution()
        with chdir(self.repo):
            state = STATE_MODULE.read_state(self.state)
            event = STATE_MODULE.necessity_new_event(
                state, STATE_MODULE.argparse.Namespace(event_id="observed-scope-drift"),
                "scope_drift", "", {"cause": "Observed fixture drift outside the retirement rules.",
                                    "evidence_digest": digest("fixture drift evidence")})
            STATE_MODULE.necessity_append(self.state, state, event)
        refused = self.retire(check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertNotIn("retirement", self.snapshot())

    def test_retirement_with_unknown_lifecycle_path_and_successor(self):
        self.fresh_timeout_execution()
        self.strip_recorded_lifecycle_path()
        retired = self.retire(lifecycle="omit")
        self.assertIn('"retired": true', retired.stdout)
        state = self.snapshot()
        self.assertEqual(state["retirement"]["evidence"]["lifecycle_path"],
                         {"state": "unknown", "existence": "unverified", "contents": "unverified"})
        self.admit_retirement_successor("unknown-path-successor")
        self.assertEqual(self.snapshot()["prior_execution"]["transition"]["kind"],
                         "retired_fresh_successor")

    def test_retirement_successor_refuses_protected_plan_drift(self):
        self.fresh_timeout_execution()
        self.retire()
        plan_bytes = self.f.plan.read_bytes()
        changed = plan_bytes.replace(b"acceptance:\n", b"acceptance:\n  - Replace an original requirement without owner authority.\n", 1)
        self.assertNotEqual(changed, plan_bytes)
        self.f.plan.write_bytes(changed)
        subprocess.run(["git", "add", "--", "docs/plan/active/001-test.md"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Change protected plan contents after retirement"],
                       cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        refused = self.admit_retirement_successor("plan-drift-successor", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("protected plan contents", refused.stderr)
        self.assertFalse((self.base / "plan-drift-successor.json").exists())

    def test_retirement_successor_refuses_committed_unaccepted_candidate(self):
        self.fresh_timeout_execution()
        self.retire()
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Commit the retained unaccepted candidate after retirement"],
                       cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        refused = self.admit_retirement_successor("baseline-drift-successor", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("product baseline", refused.stderr)
        self.assertFalse((self.base / "baseline-drift-successor.json").exists())

    def test_retirement_successor_refuses_required_spec_drift(self):
        self.fresh_timeout_execution()
        self.retire()
        agents = self.repo / "AGENTS.md"
        agents.write_text(agents.read_text() + "\nChanged protected specification contents after retirement.\n")
        subprocess.run(["git", "add", "--", "AGENTS.md"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Change a required specification after retirement"],
                       cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        refused = self.admit_retirement_successor("spec-drift-successor", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("protected required specification", refused.stderr)
        self.assertFalse((self.base / "spec-drift-successor.json").exists())

    def test_retirement_pin_advancement_and_stale_pin_refusal(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        original_pin = fresh["execution_policy"]["value"]["controller_adoption_commit"]
        subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "Advance adoption boundary"],
                       cwd=self.repo, check=True)
        advanced = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.policy["controller_adoption_commit"] = advanced
        self.policy_file.write_text(json.dumps(self.policy))
        subprocess.run(["git", "add", "docs/agent/delegation-policy.json"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Publish advanced adoption pin"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.retire()
        evidence = self.snapshot()["retirement"]["evidence"]
        self.assertEqual(evidence["recorded_pin"], original_pin)
        self.assertEqual(evidence["current_pin"], advanced)
        stale = self.admit_retirement_successor("stale-pin-successor",
                                                policy_commit=fresh["source_head"], check=False)
        self.assertNotEqual(stale.returncode, 0)
        self.assertFalse((self.base / "stale-pin-successor.json").exists())
        self.admit_retirement_successor("advanced-pin-successor")
        self.assertEqual(self.snapshot()["prior_execution"]["transition"]["kind"],
                         "retired_fresh_successor")

    def test_retirement_successor_inherits_maintenance_correspondence(self):
        captured = {}
        original_transaction = self.maintenance_nested_transaction

        def capturing_transaction(**kwargs):
            result = original_transaction(**kwargs)
            captured.update(state=self.state, lifecycle=self.lifecycle,
                            run_id=self.run_id, repo=self.repo)
            # Stop the shared exercise here: the later steps consume the
            # fresh execution, while this test needs it unstarted.
            _ = result
            return False

        self.maintenance_nested_transaction = capturing_transaction
        try:
            self.exercise_versioned_repair_metadata_composition(
                generated=INSTALLED_SCRIPTS is not None, maintenance_mode="normal")
        finally:
            self.maintenance_nested_transaction = original_transaction
        self.state, self.lifecycle, self.run_id, self.repo = (
            captured["state"], captured["lifecycle"], captured["run_id"], captured["repo"])
        fresh = self.snapshot()
        self.assertEqual(fresh["prior_execution"]["transition"]["kind"], "accepted_maintenance_resume")
        correspondence_digest = STATE_MODULE.canonical_digest(
            fresh["prior_execution"]["transition"]["correspondence"])
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.retire()
        retired = self.snapshot()
        self.assertEqual(retired["retirement"]["evidence"]["predecessor"]["correspondence_digest"],
                         correspondence_digest)
        plan_path = fresh["plan_path"]
        self.state, self.lifecycle, self.run_id = (
            self.base / "correspondence-successor.json",
            self.base / "correspondence-successor-lifecycle.json", "correspondence-successor")
        self.cli("init", self.state, "--run-id", self.run_id, "--plan", plan_path,
                 "--plan-digest", digest((self.repo / plan_path).read_bytes()),
                 "--source-head", self.source,
                 "--primary-invariant-digest", fresh["primary_invariant_digest"],
                 "--lifecycle-state", self.lifecycle, "--implementation-mode", "parent_direct",
                 "--reviewer-registry", self.f.registry,
                 "--execution-policy", "docs/agent/delegation-policy.json",
                 "--execution-policy-commit", self.source)
        successor = self.snapshot()
        transition = successor["prior_execution"]["transition"]
        self.assertEqual(transition["kind"], "retired_fresh_successor")
        self.assertEqual(transition["correspondence_digest"], correspondence_digest)
        self.assertEqual(transition["source_genesis_digest"], fresh["prior_execution"]["genesis_digest"])
        # The pair is permitted at most once per correspondence: retiring the
        # successor is recorded, but a second successor through it refuses.
        # The second instruction needs its own retained file: the lineage
        # validation re-reads the first instruction when it walks the chain.
        self.retire(instruction=self.retirement_instruction(
            successor, label="retirement-instruction-successor"))
        self.state, self.lifecycle, self.run_id = (
            self.base / "correspondence-second.json",
            self.base / "correspondence-second-lifecycle.json", "correspondence-second")
        refused = self.cli("init", self.state, "--run-id", self.run_id, "--plan", plan_path,
                           "--plan-digest", digest((self.repo / plan_path).read_bytes()),
                           "--source-head", self.source,
                           "--primary-invariant-digest", fresh["primary_invariant_digest"],
                           "--lifecycle-state", self.lifecycle, "--implementation-mode", "parent_direct",
                           "--reviewer-registry", self.f.registry,
                           "--execution-policy", "docs/agent/delegation-policy.json",
                           "--execution-policy-commit", self.source, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("at most once per correspondence", refused.stderr)
        self.assertFalse(self.state.exists())

    def test_retirement_successor_without_advancement_when_baseline_unchanged(self):
        self.fresh_timeout_execution()
        self.retire()
        self.admit_retirement_successor("unchanged-successor")
        transition = self.snapshot()["prior_execution"]["transition"]
        self.assertEqual(set(transition), {
            "kind", "predecessor_genesis_digest", "retirement_record_digest",
            "source_genesis_digest", "correspondence_digest"})
        self.assertEqual(transition["kind"], "retired_fresh_successor")

    def test_retirement_successor_advancement_with_retired_ancestor_of_anchor(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        retirement_pin = fresh["execution_policy"]["value"]["controller_adoption_commit"]
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("advanced product target\n")
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        self.admit_retirement_successor("advanced-successor", advancement=instruction)
        successor = self.snapshot()
        transition = successor["prior_execution"]["transition"]
        self.assertEqual(transition["kind"], "retired_fresh_successor")
        advancement = transition["advancement"]
        self.assertEqual(advancement["anchor"], anchor)
        self.assertEqual(advancement["merge_base"], retired_head)
        self.assertEqual(advancement["definition_version"], STATE_MODULE.ADVANCEMENT_DIGEST_VERSION)
        with chdir(self.repo):
            module = STATE_MODULE.necessity_repair_validation()
            expected = module.advancement_digest(STATE_MODULE, retired_head, self.source, ["allowed.txt"])
        self.assertEqual(advancement["advancement_digest"], expected)
        # The retirement-time pin is an ancestor of the successor's pin.
        self.assertEqual(
            subprocess.run(["git", "merge-base", "--is-ancestor", retirement_pin, anchor],
                           cwd=self.repo).returncode, 0)
        # Retained-history verification re-walks the chain on a plain read.
        self.cli("current-work", check=True)
        # A competing successor through the same retired execution refuses.
        competing = self.admit_retirement_successor("advanced-competing", check=False)
        self.assertNotEqual(competing.returncode, 0)
        self.assertFalse((self.base / "advanced-competing.json").exists())

    def test_issue133_diverged_advancement_walker_repro(self):
        # Issue #133 regression. Geometry, mirroring the documented
        # recovery case: the retired execution's policy was published at
        # commit S, its own source_head R is a later local commit
        # descending from S that changes no in-scope path, and the
        # successor is based on the adopted anchor line descending from
        # S, so R is not an ancestor of the successor head while the
        # merge-base guard is satisfied. retirement_successor_transition
        # accepts this exact move in isolation, and the successor
        # admission must accept it too: for a retirement link the
        # lineage walker defers to that transition validation instead of
        # unconditionally requiring the retired source_head to be an
        # ancestor of the successor source_head.
        fixture = self.parent_timeout_fixture()
        published = self.source
        (self.repo / "notes.txt").write_text("local-only successor-era note\n", encoding="utf-8")
        subprocess.run(["git", "add", "--", "notes.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Local-only commit above the published policy"], cwd=self.repo, check=True)
        retired_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.source = retired_head
        authorization = dict(fixture["authorization"], new_source_head=retired_head)
        fixture["path"].write_text(json.dumps(authorization))
        self.cli("init", self.state, "--run-id", self.run_id, "--plan", "docs/plan/active/001-test.md",
                 "--plan-digest", digest(self.f.plan.read_bytes()), "--source-head", retired_head,
                 "--primary-invariant-digest", digest("one invariant"),
                 "--lifecycle-state", self.lifecycle, "--implementation-mode", "parent_direct",
                 "--reviewer-registry", self.f.registry,
                 "--execution-policy", "docs/agent/delegation-policy.json",
                 "--execution-policy-commit", published,
                 "--parent-timeout-evidence", fixture["path"])
        fresh = self.snapshot()
        self.assertEqual(fresh["source_head"], retired_head)
        self.assertEqual(fresh["execution_policy"]["commit"], published)
        self.retire()
        retired = self.snapshot()
        head, anchor = self.diverged_branch(published, allowed_content="advanced product target\n",
                                            plan_head=retired_head, branch="issue133-diverged")
        self.assertNotEqual(
            subprocess.run(["git", "merge-base", "--is-ancestor", retired_head, head],
                           cwd=self.repo).returncode, 0)
        instruction = self.advancement_instruction(anchor, retired_head, head, retired=retired,
                                                   label="advancement-issue133")
        instruction_value = json.loads(instruction.read_bytes())
        transition = self.successor_transition_record(retired)
        transition["advancement"] = {
            "anchor": anchor,
            "advancement_digest": instruction_value["advancement_digest"],
            "definition_version": STATE_MODULE.ADVANCEMENT_DIGEST_VERSION,
            "owner_instruction": {"path": str(instruction), "digest": digest(instruction.read_bytes())},
            "merge_base": published,
        }
        child = self.successor_child(retired, source_head=head, pin=anchor)
        accepted = self.successor_transition(transition, retired, child)
        self.assertEqual(accepted["kind"], "retired_fresh_successor")
        refused = self.admit_retirement_successor("issue133-successor", advancement=instruction, check=False)
        self.assertEqual(refused.returncode, 0, refused.stderr)
        self.assertTrue((self.base / "issue133-successor.json").exists())
        self.state, self.lifecycle, self.run_id = (
            self.base / "issue133-successor.json",
            self.base / "issue133-successor-lifecycle.json", "issue133-successor")
        # Retained-history verification re-walks the chain on a plain read.
        self.cli("current-work", check=True)


    def test_retirement_successor_advancement_from_maintenance_resume(self):
        captured = {}
        original_transaction = self.maintenance_nested_transaction

        def capturing_transaction(**kwargs):
            result = original_transaction(**kwargs)
            captured.update(state=self.state, lifecycle=self.lifecycle,
                            run_id=self.run_id, repo=self.repo)
            # Stop the shared exercise here: the later steps consume the
            # fresh execution, while this test needs it unstarted.
            _ = result
            return False

        self.maintenance_nested_transaction = capturing_transaction
        try:
            self.exercise_versioned_repair_metadata_composition(
                generated=INSTALLED_SCRIPTS is not None, maintenance_mode="normal")
        finally:
            self.maintenance_nested_transaction = original_transaction
        self.state, self.lifecycle, self.run_id, self.repo = (
            captured["state"], captured["lifecycle"], captured["run_id"], captured["repo"])
        fresh = self.snapshot()
        self.assertEqual(fresh["prior_execution"]["transition"]["kind"], "accepted_maintenance_resume")
        retired_head = fresh["source_head"]
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.assertEqual(self.source, retired_head)
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("maintenance-advanced product target\n")
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        plan_path = fresh["plan_path"]
        self.state, self.lifecycle, self.run_id = (
            self.base / "maintenance-advancement-successor.json",
            self.base / "maintenance-advancement-successor-lifecycle.json",
            "maintenance-advancement-successor")
        self.cli("init", self.state, "--run-id", self.run_id, "--plan", plan_path,
                 "--plan-digest", digest((self.repo / plan_path).read_bytes()),
                 "--source-head", self.source,
                 "--primary-invariant-digest", fresh["primary_invariant_digest"],
                 "--lifecycle-state", self.lifecycle, "--implementation-mode", "parent_direct",
                 "--reviewer-registry", self.f.registry,
                 "--execution-policy", "docs/agent/delegation-policy.json",
                 "--execution-policy-commit", self.source,
                 "--advancement-instruction", str(instruction),
                 "--advancement-instruction-digest", digest(instruction.read_bytes()),
                 check=True)
        successor = self.snapshot()
        transition = successor["prior_execution"]["transition"]
        self.assertEqual(transition["kind"], "retired_fresh_successor")
        self.assertEqual(transition["advancement"]["anchor"], anchor)
        self.assertEqual(transition["advancement"]["merge_base"], retired_head)
        # Retained-history verification re-walks the chain on a plain read.
        self.cli("current-work", check=True)

    def test_retirement_successor_refuses_advancement_without_owner_instruction(self):
        self.fresh_timeout_execution()
        self.retire()
        self.advance_baseline("advanced product target\n")
        refused = self.admit_retirement_successor("uninstructed-successor", check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("without an adopted advancement owner instruction", refused.stderr)
        self.assertFalse((self.base / "uninstructed-successor.json").exists())

    def test_retirement_successor_refuses_stale_advancement_digest(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("advanced product target\n")
        # A digest that names no actual baseline move refuses.
        tampered = self.advancement_instruction(
            anchor, retired_head, self.source, retired=retired, label="advancement-tampered",
            digest_value=digest("tampered advancement"))
        refused = self.admit_retirement_successor("tampered-successor", advancement=tampered, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("advancement digest does not match recomputation", refused.stderr)
        self.assertFalse((self.base / "tampered-successor.json").exists())
        # A difference that changed after the instruction was written refuses.
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        (self.repo / "allowed.txt").write_text("changed after the instruction\n", encoding="utf-8")
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Change the baseline after the instruction"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        refused = self.admit_retirement_successor("stale-successor", advancement=instruction, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("does not match its advancement anchor", refused.stderr)
        self.assertFalse((self.base / "stale-successor.json").exists())

    def test_retirement_successor_refuses_successor_tree_mismatch_with_anchor(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("advanced product target\n")
        (self.repo / "allowed.txt").write_text("another product target\n", encoding="utf-8")
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Change the baseline beyond the anchor"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        # The digest names the actual successor tree, so only the anchor match fails.
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        refused = self.admit_retirement_successor("mismatched-successor", advancement=instruction, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("does not match its advancement anchor", refused.stderr)
        self.assertFalse((self.base / "mismatched-successor.json").exists())

    def test_retirement_successor_refused_admission_consumes_nothing(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("advanced product target\n")
        wrong = self.advancement_instruction(
            anchor, retired_head, self.source, retired=retired, label="advancement-wrong",
            digest_value=digest("wrong advancement"))
        refused = self.admit_retirement_successor("refused-successor", advancement=wrong, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse((self.base / "refused-successor.json").exists())
        # The current execution is still the retired one, so a retry can use it.
        self.assertEqual(self.snapshot()["genesis_digest"], retired["genesis_digest"])
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        self.admit_retirement_successor("retried-successor", advancement=instruction)
        self.assertEqual(self.snapshot()["prior_execution"]["transition"]["kind"], "retired_fresh_successor")

    def test_retirement_successor_retry_after_refusal_creates_no_second_successor(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("advanced product target\n")
        wrong = self.advancement_instruction(
            anchor, retired_head, self.source, retired=retired, label="advancement-wrong",
            digest_value=digest("wrong advancement"))
        refused = self.admit_retirement_successor("first-attempt", advancement=wrong, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse((self.base / "first-attempt.json").exists())
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        self.admit_retirement_successor("retry-successor", advancement=instruction)
        successor = self.snapshot()
        self.assertEqual(successor["prior_execution"]["transition"]["kind"], "retired_fresh_successor")
        # A further attempt through the same retired execution creates no second successor.
        competing = self.admit_retirement_successor("second-successor", advancement=instruction, check=False)
        self.assertNotEqual(competing.returncode, 0)
        self.assertFalse((self.base / "second-successor.json").exists())
        self.assertEqual(self.snapshot()["genesis_digest"], successor["genesis_digest"])

    def test_retirement_successor_rehearsal_void_after_pin_moves(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("advanced product target\n")
        rehearsed = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        # The pin moves again after the rehearsal: the rehearsed instruction is void.
        later_anchor = self.advance_baseline("later product target\n", message="Advance the product baseline again")
        refused = self.admit_retirement_successor("void-successor", advancement=rehearsed, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("belongs to another advancement", refused.stderr)
        self.assertFalse((self.base / "void-successor.json").exists())
        # A fresh instruction for the moved state admits one successor.
        fresh_instruction = self.advancement_instruction(later_anchor, retired_head, self.source, retired=retired,
                                                         label="advancement-fresh")
        self.admit_retirement_successor("fresh-successor", advancement=fresh_instruction)
        successor = self.snapshot()
        # The rehearsed instruction cannot admit a second successor once the pointer moved.
        competing = self.admit_retirement_successor("rehearsed-competing", advancement=rehearsed, check=False)
        self.assertNotEqual(competing.returncode, 0)
        self.assertFalse((self.base / "rehearsed-competing.json").exists())
        self.assertEqual(self.snapshot()["genesis_digest"], successor["genesis_digest"])

    def test_retirement_successor_completion_and_archive_with_advancement(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("advanced product target\n")
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        self.admit_retirement_successor("advancing-successor", advancement=instruction)
        (self.repo / "allowed.txt").write_text("successor product target\n")
        self.route()
        # The successor is a new execution, so its review needs its own
        # reviewer session; the default round session is already bound to
        # the retired execution's review.
        self.review(session="advancing-successor-clearing-review")
        self.record("focused_validation", self.capture("focused_validation"))
        self.record("authoritative_validation", self.capture("authoritative_validation"))
        subprocess.run(["git", "add", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Reviewed successor product"], cwd=self.repo, check=True)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        self.record("implementation_accepted", {"accepted_source_head": head})
        self.gate("archive", check=True)
        archived = self.snapshot()
        self.assertEqual(archived["state"], "accepted")
        self.assertEqual(archived["prior_execution"]["transition"]["advancement"]["anchor"], anchor)

    def test_retirement_successor_refuses_retired_only_change(self):
        (self.repo / "allowed.txt").write_text("retired baseline target\n")
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Retire the baseline target"], cwd=self.repo, check=True)
        base = self.f.head
        main_branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=self.repo, text=True).strip()
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        # A side branch from before the retired-only change, merged back with
        # the retired line so the successor still descends from the retired policy.
        _head, anchor = self.diverged_branch(base, allowed_content="advanced product target\n",
                                             plan_head=retired_head, branch="retired-only")
        merged = subprocess.run(["git", "merge", "--no-ff", main_branch], cwd=self.repo,
                                capture_output=True, text=True)
        self.assertNotEqual(merged.returncode, 0)
        (self.repo / "allowed.txt").write_text("advanced product target\n", encoding="utf-8")
        policy = json.loads(subprocess.check_output(
            ["git", "show", f"{retired_head}:docs/agent/delegation-policy.json"], cwd=self.repo))
        policy["controller_adoption_commit"] = anchor
        (self.repo / "docs/agent/delegation-policy.json").write_text(json.dumps(policy))
        subprocess.run(["git", "add", "--", "allowed.txt", "docs/agent/delegation-policy.json"],
                       cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Merge the retired line back"], cwd=self.repo, check=True)
        self.source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        refused = self.admit_retirement_successor("retired-only-successor", advancement=instruction, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("exists only in the retired baseline", refused.stderr)
        self.assertFalse((self.base / "retired-only-successor.json").exists())

    def test_retirement_successor_refuses_anchor_ancestor_with_retired_only_change(self):
        # The guard itself is called directly here: an anchor that is an
        # ancestor of the retired head and predates the retired-only change
        # cannot be a published adoption pin in the shared fixture, because
        # the fixture publishes the controller only once, after the change.
        # The admission wiring for the anchor-ancestor case is the same
        # advancement_merge_base the admission calls.
        self.setup_policy()
        anchor = subprocess.check_output(["git", "rev-parse", "HEAD~1"], cwd=self.repo, text=True).strip()
        (self.repo / "allowed.txt").write_text("retired baseline target\n", encoding="utf-8")
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Retire the baseline target"], cwd=self.repo, check=True)
        retired_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        with chdir(self.repo):
            module = STATE_MODULE.necessity_repair_validation()
            retired_entries = module.advancement_tree_entries(STATE_MODULE, retired_head, ["allowed.txt"])
            with self.assertRaises(STATE_MODULE.StateError) as caught:
                module.advancement_merge_base(STATE_MODULE, retired_head, anchor, ["allowed.txt"], retired_entries)
            self.assertIn("exists only in the retired baseline", str(caught.exception))

    def test_retirement_successor_refuses_advancement_without_merge_base(self):
        # The admission's own predecessor-ancestry gate refuses an orphan
        # successor before the advancement check, so the missing merge base
        # is verified on the guard itself: two histories with no common
        # ancestor have no unique merge base.
        self.setup_policy()
        first = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        subprocess.run(["git", "checkout", "-q", "--orphan", "orphan-line"], cwd=self.repo, check=True)
        (self.repo / "allowed.txt").write_text("orphan product target\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Orphan line"], cwd=self.repo, check=True)
        second = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        with chdir(self.repo):
            module = STATE_MODULE.necessity_repair_validation()
            retired_entries = module.advancement_tree_entries(STATE_MODULE, first, ["allowed.txt"])
            with self.assertRaises(STATE_MODULE.StateError) as caught:
                module.advancement_merge_base(STATE_MODULE, first, second, ["allowed.txt"], retired_entries)
            self.assertIn("no unique merge base", str(caught.exception))

    def test_retirement_successor_refuses_advancement_with_multiple_merge_bases(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        subprocess.run(["git", "checkout", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "checkout", "-q", "-b", "cross-x"], cwd=self.repo, check=True)
        (self.repo / "allowed.txt").write_text("cross x target\n", encoding="utf-8")
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Cross branch x"], cwd=self.repo, check=True)
        branch_x = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        subprocess.run(["git", "checkout", "-q", "-b", "cross-y", retired_head], cwd=self.repo, check=True)
        (self.repo / "cross-y.txt").write_text("cross y marker\n", encoding="utf-8")
        subprocess.run(["git", "add", "--", "cross-y.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Cross branch y"], cwd=self.repo, check=True)
        branch_y = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        subprocess.run(["git", "checkout", "-q", "cross-x"], cwd=self.repo, check=True)
        subprocess.run(["git", "merge", "-q", "--no-ff", "cross-y", "-m", "Cross merge one"], cwd=self.repo, check=True)
        merge_one = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        subprocess.run(["git", "checkout", "-q", "cross-y"], cwd=self.repo, check=True)
        # Merge the original branch-x commit, not the cross-x branch (which
        # now points at merge_one): merging merge_one would be a descendant
        # merge, not the second arm of the criss-cross.
        subprocess.run(["git", "merge", "-q", "--no-ff", branch_x, "-m", "Cross merge two"], cwd=self.repo, check=True)
        (self.repo / "allowed.txt").write_text("cross child target\n", encoding="utf-8")
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Cross child baseline"], cwd=self.repo, check=True)
        child_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        with chdir(self.repo):
            module = STATE_MODULE.necessity_repair_validation()
            bases = module.advancement_merge_bases(STATE_MODULE, merge_one, child_head)
        self.assertEqual(set(bases), {branch_x, branch_y})
        instruction = self.advancement_instruction(
            child_head, merge_one, child_head, retired=retired, label="advancement-cross")
        instruction_value = json.loads(instruction.read_bytes())
        transition = self.successor_transition_record(retired)
        transition["advancement"] = {
            "anchor": child_head,
            "advancement_digest": instruction_value["advancement_digest"],
            "definition_version": STATE_MODULE.ADVANCEMENT_DIGEST_VERSION,
            "owner_instruction": {"path": str(instruction), "digest": digest(instruction.read_bytes())},
            "merge_base": branch_x,
        }
        retired_override = json.loads(json.dumps(retired))
        retired_override["source_head"] = merge_one
        child = self.successor_child(retired, source_head=child_head, pin=child_head)
        with self.assertRaises(STATE_MODULE.StateError) as caught:
            self.successor_transition(transition, retired_override, child)
        self.assertIn("no unique merge base", str(caught.exception))

    def test_retirement_successor_refuses_advancement_anchor_not_ancestor(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        policy_commit = fresh["execution_policy"]["commit"]
        self.retire()
        retired = self.snapshot()
        # A side line from the retired policy commit: its head is a valid
        # pin (it descends from the retired pin) but is not an ancestor of
        # the successor baseline, which descends from the same commit on
        # the diverged branch.
        subprocess.run(["git", "checkout", "-q", "-b", "anchor-side-line", policy_commit], cwd=self.repo, check=True)
        (self.repo / "allowed.txt").write_text("side line target\n", encoding="utf-8")
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Side line pin"], cwd=self.repo, check=True)
        side = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        head, _anchor = self.diverged_branch(policy_commit, allowed_content="diverged product target\n",
                                             plan_head=retired_head, branch="anchor-side")
        # The anchor names the side line, which is not an ancestor of the side branch.
        instruction = self.advancement_instruction(
            side, retired_head, head, retired=retired, label="advancement-anchor")
        instruction_value = json.loads(instruction.read_bytes())
        transition = self.successor_transition_record(retired)
        transition["advancement"] = {
            "anchor": side,
            "advancement_digest": instruction_value["advancement_digest"],
            "definition_version": STATE_MODULE.ADVANCEMENT_DIGEST_VERSION,
            "owner_instruction": {"path": str(instruction), "digest": digest(instruction.read_bytes())},
            "merge_base": retired_head,
        }
        child = self.successor_child(retired, source_head=head, pin=side)
        with self.assertRaises(STATE_MODULE.StateError) as caught:
            self.successor_transition(transition, retired, child)
        self.assertIn("anchor is not an ancestor", str(caught.exception))

    def test_retirement_successor_refuses_tampered_advancement_record(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("advanced product target\n")
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        self.admit_retirement_successor("tamper-successor", advancement=instruction)
        successor = self.snapshot()
        transition = successor["prior_execution"]["transition"]
        child = self.successor_child(successor)
        # A digest that no longer matches recomputation refuses. The
        # instruction is rewritten with the same tampered digest, so the
        # instruction binding passes and only recomputation refuses.
        tampered_instruction = self.advancement_instruction(
            anchor, retired_head, self.source, retired=retired, label="advancement-tampered-record",
            digest_value=digest("tampered advancement"))
        tampered = json.loads(json.dumps(transition))
        tampered["advancement"]["advancement_digest"] = digest("tampered advancement")
        tampered["advancement"]["owner_instruction"] = {
            "path": str(tampered_instruction), "digest": digest(tampered_instruction.read_bytes())}
        with self.assertRaises(STATE_MODULE.StateError) as caught:
            self.successor_transition(tampered, retired, child)
        self.assertIn("advancement digest does not match recomputation", str(caught.exception))
        # A merge-base base point that no longer matches recomputation refuses.
        tampered = json.loads(json.dumps(transition))
        tampered["advancement"]["merge_base"] = anchor
        with self.assertRaises(STATE_MODULE.StateError) as caught:
            self.successor_transition(tampered, retired, child)
        self.assertIn("merge base does not match recomputation", str(caught.exception))

    def test_retirement_successor_refuses_advancement_anchor_not_adopted_pin(self):
        # The bot's reproduction: rebind the recorded anchor to the
        # successor's source HEAD with a correspondingly bound owner
        # instruction. Every other check still passes, but the anchor is
        # not the successor's adopted pin, so verification must refuse.
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("advanced product target\n")
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        self.admit_retirement_successor("advancing-successor", advancement=instruction)
        successor = self.snapshot()
        successor_head = successor["source_head"]
        rebound = self.advancement_instruction(
            successor_head, retired_head, successor_head, retired=retired, label="advancement-rebound")
        transition = json.loads(json.dumps(successor["prior_execution"]["transition"]))
        transition["advancement"]["anchor"] = successor_head
        transition["advancement"]["owner_instruction"] = {
            "path": str(rebound), "digest": digest(rebound.read_bytes())}
        child = self.successor_child(retired, source_head=successor_head, pin=anchor)
        with self.assertRaises(STATE_MODULE.StateError) as caught:
            self.successor_transition(transition, retired, child)
        self.assertIn("anchor is not the successor's adopted pin", str(caught.exception))

    def test_retirement_advancement_digest_is_stable_across_git_config(self):
        self.setup_policy()
        (self.repo / "allowed.txt").write_text("changed product target\n")
        subprocess.run(["git", "add", "--", "allowed.txt"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "Change the product target"], cwd=self.repo, check=True)
        changed = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.repo, text=True).strip()
        with chdir(self.repo):
            module = STATE_MODULE.necessity_repair_validation()
            baseline = module.advancement_digest(STATE_MODULE, self.f.head, changed, ["allowed.txt"])
            subprocess.run(["git", "config", "diff.algorithm", "histogram"], cwd=self.repo, check=True)
            subprocess.run(["git", "config", "diff.renames", "false"], cwd=self.repo, check=True)
            configured = module.advancement_digest(STATE_MODULE, self.f.head, changed, ["allowed.txt"])
            with mock.patch.dict(os.environ, {
                    "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "diff.algorithm",
                    "GIT_CONFIG_VALUE_0": "patience", "GIT_CONFIG_KEY_1": "diff.renames",
                    "GIT_CONFIG_VALUE_1": "true"}):
                environ = module.advancement_digest(STATE_MODULE, self.f.head, changed, ["allowed.txt"])
        self.assertEqual(configured, baseline)
        self.assertEqual(environ, baseline)

    def test_retirement_successor_refuses_partial_advancement_record(self):
        self.fresh_timeout_execution()
        fresh = self.snapshot()
        retired_head = fresh["source_head"]
        self.retire()
        retired = self.snapshot()
        anchor = self.advance_baseline("advanced product target\n")
        instruction = self.advancement_instruction(anchor, retired_head, self.source, retired=retired)
        instruction_value = json.loads(instruction.read_bytes())
        record = {
            "anchor": anchor,
            "advancement_digest": instruction_value["advancement_digest"],
            "definition_version": STATE_MODULE.ADVANCEMENT_DIGEST_VERSION,
            "owner_instruction": {"path": str(instruction), "digest": digest(instruction.read_bytes())},
            "merge_base": retired_head,
        }
        child = self.successor_child(retired, source_head=self.source, pin=anchor)
        # A record missing one key refuses.
        partial = self.successor_transition_record(retired)
        partial["advancement"] = {key: value for key, value in record.items() if key != "owner_instruction"}
        with self.assertRaises(STATE_MODULE.StateError) as caught:
            self.successor_transition(partial, retired, child)
        self.assertIn("retirement successor advancement", str(caught.exception))
        # A record with an unknown key refuses.
        unknown = self.successor_transition_record(retired)
        unknown["advancement"] = dict(record, unknown_key="unexpected")
        with self.assertRaises(STATE_MODULE.StateError):
            self.successor_transition(unknown, retired, child)
        # A transition in the no-advancement shape refuses when the recomputed difference is not empty.
        bare = self.successor_transition_record(retired)
        with self.assertRaises(STATE_MODULE.StateError) as caught:
            self.successor_transition(bare, retired, child)
        self.assertIn("changed the retired execution's in-scope product baseline", str(caught.exception))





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


if __name__ == "__main__":
    unittest.main()
