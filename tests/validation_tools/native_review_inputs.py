"""Real CLI/hook/receipt composition with explicitly offline runtime fixtures.

Synthetic receipts below prove protocol admission, never native invocation or
operational controller adoption. This task's genuine review remains separate.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import copy
import hashlib
import json
import os
from pathlib import Path
import pwd
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from .support import ROOT, load_module


TRIAL_APP_SERVER_PEER = r'''
import json
import os
from pathlib import Path
import subprocess
import sys

SESSION = "trial-dispatch-offline-session"
root = Path.cwd()
hook = root / ".codex/hooks/agent_log_event.py"

def emit(value):
    sys.stdout.write(json.dumps(value) + "\n")
    sys.stdout.flush()

def run_hook(event, payload):
    subprocess.run([sys.executable, str(hook), "--event", event],
                   input=json.dumps(payload), text=True, cwd=root,
                   env=dict(os.environ), check=True, capture_output=True)

def run_turn(request):
    parameters = request["params"]
    if parameters.get("threadId") != SESSION:
        raise RuntimeError("The trial fixture only turns its own session")
    text = parameters["input"][0]["text"]
    turn_id = "trial-turn-1"
    scenario = ""
    scenario_path = root / "trial-turn-scenario.txt"
    if scenario_path.exists():
        scenario = scenario_path.read_text().strip()
    thread_id = "another-thread" if scenario == "wrong-thread" else SESSION
    if scenario != "wrong-thread":
        run_hook("UserPromptSubmit", {"prompt": text, "session_id": SESSION})
        run_hook("PreToolUse", {"session_id": SESSION, "tool_name": "read_file",
                                "tool_input": {"path": "product/example.py"}})
        rollout = root / ".agent-artifacts/trial-rollout.jsonl"
        rollout.parent.mkdir(mode=0o700, exist_ok=True)
        lines = [
            {"timestamp": "2026-01-01T00:00:00Z", "type": "session_meta",
             "payload": {"id": SESSION, "cwd": str(root), "model_provider": "openai",
                         "cli_version": "fixture"}},
            {"timestamp": "2026-01-01T00:00:01Z", "type": "turn_context",
             "payload": {"turn_id": turn_id, "root_turn_id": turn_id,
                         "cwd": str(root), "model": parameters["model"], "effort": "high",
                         "session_id": SESSION}},
            {"timestamp": "2026-01-01T00:00:02Z", "type": "response_item",
             "payload": {"type": "message", "role": "user",
                         "content": [{"type": "input_text", "text": text}]}},
            {"timestamp": "2026-01-01T00:00:03Z", "type": "response_item",
             "payload": {"type": "message", "role": "assistant",
                         "content": [{"type": "output_text",
                                      "text": "REVIEW-VERDICT: none\nNo findings."}]}},
        ]
        rollout.write_text("".join(json.dumps(line) + "\n" for line in lines))
        run_hook("Stop", {"session_id": SESSION, "transcript_path": str(rollout)})
    echo = text if scenario != "altered-echo" else text + " altered"
    status = "failed" if scenario == "turn-failed" else "completed"
    user_item = {"type": "userMessage", "id": "trial-user-item",
                 "content": [{"type": "text", "text": echo, "text_elements": []}]}
    emit({"method": "turn/started", "params": {"threadId": thread_id,
          "turn": {"id": turn_id, "status": "inProgress"}}})
    emit({"id": request["id"], "result": {"turn": {"id": turn_id, "status": "inProgress"}}})
    emit({"method": "item/started", "params": {"threadId": thread_id, "turnId": turn_id,
          "item": user_item}})
    emit({"method": "item/completed", "params": {"threadId": thread_id, "turnId": turn_id,
          "item": user_item}})
    emit({"method": "item/completed", "params": {"threadId": thread_id, "turnId": turn_id,
          "item": {"type": "agentMessage", "id": "trial-agent-item",
                   "text": "REVIEW-VERDICT: none\nNo findings."}}})
    emit({"method": "turn/completed", "params": {"threadId": thread_id,
          "turn": {"id": turn_id, "status": status}}})

for line in sys.stdin:
    request = json.loads(line)
    method = request["method"]
    if method == "initialized":
        continue
    if method == "turn/start":
        run_turn(request)
        continue
    if method == "initialize":
        result = {}
    elif method == "config/read":
        result = {"config": {"model_provider": "openai",
                  "chatgpt_base_url": "https://chatgpt.com/backend-api/", "model_providers": {}}}
    elif method == "thread/start":
        parameters = request["params"]
        if parameters.get("sandbox") != "read-only":
            raise RuntimeError("The trial fixture only creates read-only threads")
        if parameters.get("ephemeral") is True:
            result = {"modelProvider": "openai", "model": parameters["model"],
                      "thread": {"modelProvider": "openai", "ephemeral": True,
                                 "path": None, "turns": []}}
        elif parameters.get("ephemeral") is False:
            result = {"modelProvider": "openai", "model": parameters["model"],
                      "thread": {"id": SESSION,
                                 "modelProvider": "openai", "ephemeral": False,
                                 "path": None, "turns": []}}
        else:
            raise RuntimeError("The trial fixture requires an explicit ephemeral flag")
    elif method == "account/read":
        if request["params"].get("refreshToken") is not False:
            raise RuntimeError("The fixture never refreshes authentication")
        result = {"account": {"type": "chatgpt", "id": "PRIVATE_ACCOUNT_BODY_A"},
                  "requiresOpenaiAuth": True}
    else:
        raise RuntimeError("unexpected method " + method)
    emit({"id": request["id"], "result": result})
'''


class NativeReviewInputsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.execution = load_module(ROOT / "tests/validation_tools/execution_state_core.py",
                                    "review_input_execution_fixtures")

    def setUp(self):
        self.addCleanup(setattr, sys, "dont_write_bytecode", sys.dont_write_bytecode)
        self.addCleanup(setattr, sys, "pycache_prefix", sys.pycache_prefix)

    # Issue #154 PR-3: the A group and the dispatch/collect C group
    # drive the native review procedures through this test-only entry
    # instead of the retired worker's CLI. The entry reproduces only
    # the worker's thin CLI layer (argument parsing, loading of the
    # fixture-installed module copies, delegation, exit-code
    # conversion); the CLI-form guarantees retired with the worker are
    # recorded in the entry's docstring and PR3-PREP.md §2.4.
    test_entry = ROOT / "tests/validation_tools/native_review_test_entry.py"

    # Issue #125 PR-4: the runner file in a fixture is a placement
    # stand-in, not the retired worker's pinned era bytes. Its content
    # is never read or executed. The path alone carries the meaning:
    # direct_inputs_module() and the test-only entry anchor on the
    # runner's directory to locate the fixture-installed module
    # copies, the adoption commit carries the runner as a tracked
    # file, and the installed update must delete the path as a
    # classified deletion. The era bytes remain traceable in git
    # history (tests/fixtures/execution-state-era/README.md).
    RUNNER_STANDIN = (
        "#!/usr/bin/env python3\n"
        "# Placement stand-in for the retired run-sandboxed-plan-worker.py.\n"
        "# Never executed; only this path's existence is meaningful.\n"
    )

    @staticmethod
    def install_runner_standin(destination):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            NativeReviewInputsTest.RUNNER_STANDIN, encoding="utf-8")
        destination.chmod(0o755)

    def command(self, args, cwd, *, check=True, **kwargs):
        result = subprocess.run(list(map(str, args)), cwd=cwd, text=True,
                                capture_output=True, **kwargs)
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def fixture(self, *, generated=False, attributes=False, installed=False, declaration=False, nested=False,
                attribute_path="allowed.txt", attribute_driver="review-input", route=True, validation=None,
                metadata_scenario=None, installed_metadata=None, products=None):
        fixture_type = self.execution.NecessityExecutionTest
        if products is not None:
            execution = self.execution

            class ProductScopeFixture(fixture_type):
                def target(self):
                    return execution.digest(subprocess.check_output(
                        ["git", "diff", "--binary", "--full-index", self.source, "--", *products],
                        cwd=self.repo))

            fixture_type = ProductScopeFixture
        fixture = fixture_type()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        prefix = Path(".project-agent-workflow/scripts") if generated else Path("scripts")
        if not installed and installed_metadata is None:
            for name in ("run-sandboxed-plan-worker.py", "native_review_inputs.py",
                         "native_review_execution.py", "process_runtime.py", "parent_authority.py", "plan_authoring.py",
                         "sandbox_runtime.py"):
                destination = fixture.repo / prefix / (
                    Path(name) if generated or name.startswith("run-") else Path("project_workflow") / name)
                destination.parent.mkdir(parents=True, exist_ok=True)
                if name == "run-sandboxed-plan-worker.py":
                    # Stage D-5R B5 retired the worker in both trees.
                    # The fixture installs the placement stand-in: only
                    # the runner path anchors the module copies.
                    self.install_runner_standin(destination)
                else:
                    source = (ROOT / "template/.project-agent-workflow/scripts" / name if generated
                              else ROOT / "scripts" / Path("project_workflow") / name)
                    shutil.copy2(source, destination)
        if attributes:
            (fixture.repo / ".gitattributes").write_text(
                f"{attribute_path} diff={attribute_driver} filter={attribute_driver}\n")
            if attribute_path != "allowed.txt":
                (fixture.repo / attribute_path).write_text("Original tracked product\n")
        if metadata_scenario is not None:
            self.prepare_metadata_fixture(
                fixture, generated=generated, installed=installed_metadata is not None,
                scenario=metadata_scenario)
        fixture.setup_policy(generated=generated, validation=validation)
        if products is not None:
            scope_declaration = "write_scope:\n  - allowed.txt\n"
            text = fixture.f.plan.read_text()
            self.assertIn(scope_declaration, text)
            fixture.f.plan.write_text(text.replace(
                scope_declaration, "write_scope:\n" + "".join("  - " + path + "\n" for path in products), 1))
            for relative, (before, _after) in products.items():
                path = fixture.repo / relative
                if before is None:
                    path.unlink(missing_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(before)
            self.command(["git", "add", "."], fixture.repo)
            self.command(["git", "commit", "-qm", "Declare offline product scope"], fixture.repo)
            fixture.source = self.command(["git", "rev-parse", "HEAD"], fixture.repo).stdout.strip()
        if installed or installed_metadata is not None:
            self.assertTrue(generated)
            # Remove fixture-supplied managed code before actual copy/update.
            # Never repair an incomplete distribution with source-tree copies.
            shutil.rmtree(fixture.repo / ".project-agent-workflow")
            if installed_metadata is None:
                self.install_updated_template(fixture)
            else:
                self.install_metadata_template(fixture, update=installed_metadata == "updated")
            self.command(["git", "add", "."], fixture.repo)
            self.command(["git", "commit", "-qm", "Exact installed update"], fixture.repo)
            if installed_metadata is not None:
                # The installed-metadata consumers drive the current
                # modules through the test-only entry, but stage D-5R
                # B5 retired the worker from the distribution, so the
                # copy/update above does not deliver a runner file.
                # Install the placement stand-in here, after the
                # update and before adoption, as fixture setup: the
                # adoption commit below then carries the runner as a
                # tracked file, and the core's prospective-target
                # capture does not refuse it as an undeclared new file
                # (Amendments 11, 20, 21).
                runner = fixture.repo / ".project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
                if not runner.exists():
                    self.install_runner_standin(runner)
            fixture.policy["controller_adoption_commit"] = self.command(
                ["git", "rev-parse", "HEAD"], fixture.repo).stdout.strip()
            fixture.policy_file.write_text(json.dumps(fixture.policy))
            self.command(["git", "add", "."], fixture.repo)
            self.command(["git", "commit", "-qm", "Offline installed-code adoption"], fixture.repo)
            fixture.source = self.command(["git", "rev-parse", "HEAD"], fixture.repo).stdout.strip()
        if nested:
            directory = fixture.repo / "vendor"
            directory.mkdir()
            self.command(["git", "init", "-q"], directory)
            self.command(["git", "config", "user.name", "Offline fixture"], directory)
            self.command(["git", "config", "user.email", "fixture@example.invalid"], directory)
            (directory / "readme.txt").write_text("Unchanged nested product\n")
            self.command(["git", "add", "."], directory)
            self.command(["git", "commit", "-qm", "Offline nested repository"], directory)
            self.command(["git", "add", "vendor"], fixture.repo)
            self.command(["git", "commit", "-qm", "Track existing gitlink"], fixture.repo)
            fixture.source = self.command(["git", "rev-parse", "HEAD"], fixture.repo).stdout.strip()
        original = None
        if declaration:
            cases = json.loads((ROOT / "tests/fixtures/plan-authoring/cases.json").read_text())
            data = next(case["input"] for case in cases["cases"]
                        if case["expect"] == "accept" and case["input"]["profile"] == "root")
            data["primary_invariant"] = "one invariant"
            data["write_paths"][0]["path"] = "allowed.txt"
            data["witnesses"][0]["command"] = "true"
            data["witnesses"][0]["claim"] = "PRIVATE_AUTHORING_CLAIM_SENTINEL"
            author = load_module(ROOT / "scripts/project_workflow/plan_authoring.py", "review_input_authoring_fixture")
            document = author.build_document(data, profile="root")
            fixture.f.plan.write_text(author.render_plan(document, "001"))
            self.command(["git", "add", "."], fixture.repo)
            self.command(["git", "commit", "-qm", "Declare offline correspondence fixture"], fixture.repo)
            fixture.source = self.command(["git", "rev-parse", "HEAD"], fixture.repo).stdout.strip()
            original = fixture.file("authoring-original", data)
        fixture.initialize()
        if products is None:
            (fixture.repo / "allowed.txt").write_text("PRIVATE_PRODUCT_BODY_SENTINEL\n")
        else:
            for relative, (_before, after) in products.items():
                path = fixture.repo / relative
                if after is None:
                    path.unlink(missing_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(after)
            self.command(["git", "add", "-A", "--", *products], fixture.repo)
        if route:
            fixture.route()
        return fixture, fixture.repo / prefix / "run-sandboxed-plan-worker.py", original

    def direct_inputs_module(self, runner):
        # The era worker loaded native_review_inputs.py from its own
        # directory; the direct drive loads the same fixture-installed
        # copy of the current module (the root layout nests it under
        # project_workflow/, the generated layout keeps it alongside).
        directory = Path(runner).parent
        module_path = directory / "native_review_inputs.py"
        if not module_path.exists():
            module_path = directory / "project_workflow" / "native_review_inputs.py"
        cache = getattr(self, "_direct_inputs_modules", None)
        if cache is None:
            cache = self._direct_inputs_modules = {}
        key = str(module_path)
        if key not in cache:
            # Match the real entrypoint's -B: loading inside the fixture
            # must not write __pycache__ into the fixture tree.
            with patch.object(sys, "dont_write_bytecode", True):
                cache[key] = load_module(
                    module_path, "native_review_inputs_direct_" +
                    hashlib.sha256(key.encode()).hexdigest()[:16])
        return cache[key]

    def prepare_direct(self, fixture, runner, *extra, omit_lifecycle=False):
        """Drive the current native_review_inputs module directly.

        Mirrors the era worker's prepare-native-review argument mapping
        onto inputs.prepare() and returns its result string. Refusals
        surface as the module's PreparationError instead of a nonzero
        exit code with empty stdout; the exact exit-code value and the
        stderr channel have no direct-drive counterpart and are retired
        observation points (Issue #154 PR-2, PR2-PREP.md §2.2).
        """
        inputs = self.direct_inputs_module(runner)
        arguments = {"state_path": str(fixture.state), "run_id": fixture.run_id,
                     "lifecycle_state": None if omit_lifecycle else str(fixture.lifecycle),
                     "purpose": None, "before_evidence": [], "after_evidence": [],
                     "authoring_input": None, "output_format": "text",
                     "previous_inputs": None, "diff_locations": False,
                     "review_locations": False, "read_guidance": False,
                     "diagnosis_observations": None, "diagnosis_observations_digest": None}
        keys = {"--plan-execution-state": "state_path", "--orchestration-run-id": "run_id",
                "--lifecycle-state": "lifecycle_state", "--purpose": "purpose",
                "--authoring-input": "authoring_input", "--format": "output_format",
                "--previous-inputs": "previous_inputs",
                "--diagnosis-observations": "diagnosis_observations",
                "--diagnosis-observations-digest": "diagnosis_observations_digest"}
        appends = {"--before-evidence": "before_evidence", "--after-evidence": "after_evidence"}
        flags = {"--diff-locations": "diff_locations", "--review-locations": "review_locations",
                 "--read-guidance": "read_guidance"}
        queue = list(extra)
        while queue:
            token = str(queue.pop(0))
            if token in flags:
                arguments[flags[token]] = True
            elif token in appends:
                arguments[appends[token]].append(str(queue.pop(0)))
            elif token in keys:
                arguments[keys[token]] = str(queue.pop(0))
            else:
                raise AssertionError(f"unmapped prepare argument: {token}")
        with self.execution.chdir(fixture.repo), patch.object(sys, "dont_write_bytecode", True):
            return inputs.prepare(**arguments)

    def assert_preparation_refused(self, fixture, runner, *extra, omit_lifecycle=False):
        inputs = self.direct_inputs_module(runner)
        with self.assertRaises(inputs.PreparationError):
            self.prepare_direct(fixture, runner, *extra, omit_lifecycle=omit_lifecycle)

    def reserve_failure_diagnosis(self, fixture, runner, *, generated=False, installed=False):
        fixture.reserve_review()
        normal = self.prepare_direct(fixture, runner, "--purpose", "review")
        self.admit_through_existing_consumers(
            fixture, normal, generated=generated, installed=installed,
            identity="parent-observation-setup")
        capture = fixture.capture("authoritative_validation")
        self.assertEqual(1, capture["commands"][-1]["exit_status"])
        fixture.record("authoritative_validation", capture)
        fixture.reserve_review()
        state = fixture.snapshot()
        failure = state["current_work"]["failure"]
        return {
            "schema_version": 1, "failure_event_digest": failure["event_digest"],
            "review_target_digest": failure["target_digest"],
            "invariant_digest": state["primary_invariant_digest"],
            "observations": [{"summary": "Owned false command returned exit1; cause remains unconfirmed.",
                              "evidence_digest": capture["commands"][-1]["output_digest"]}],
        }

    @staticmethod
    def parent_observations(prompt):
        return next(row for line in prompt.splitlines() if line.startswith("{")
                    if "observations" in (row := json.loads(line)))

    @staticmethod
    def snapshot(fixture):
        # Atime is an allowed consequence of reading; byte/mode/mtime/new-file
        # changes, including Git's stat-only index refresh, are not.
        return {str(path.relative_to(fixture.base)):
                (path.stat().st_mode, path.stat().st_mtime_ns,
                 hashlib.sha256(path.read_bytes()).hexdigest())
                for path in fixture.base.rglob("*") if path.is_file()}

    @staticmethod
    def effect_module(generated=False):
        path = (ROOT / "template/.project-agent-workflow/scripts/native_review_execution.py"
                if generated else ROOT / "scripts/project_workflow/native_review_execution.py")
        return load_module(path, "native_effects_fixture_" + str(generated))

    @contextmanager
    def metadata_case(self, *, generated=False, scenario="notifications", installed=None, validation=None):
        with tempfile.TemporaryDirectory() as home:
            environment = {
                "HOME": home, "PATH": str(Path(sys.executable).parent) + os.pathsep + os.defpath,
                "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
                "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
                "HEADROOM_DISABLED": "1",
            }
            with patch.dict(os.environ, environment, clear=True):
                fixture, runner, _ = self.fixture(
                    generated=generated, route=False, metadata_scenario=scenario,
                    installed_metadata=installed, validation=validation)
                if not runner.exists():
                    # fixture() installs the runner stand-in for
                    # the installed-metadata path before its adoption
                    # commits (Amendment 21); a missing runner here is
                    # a fixture construction failure. A post-hoc copy
                    # would sit untracked in the tree, and the core's
                    # prospective-target capture refuses undeclared
                    # new files at reserve_review().
                    self.fail("installed-metadata fixture did not install the runner stand-in")
                yield fixture, runner

    def prepare_metadata_fixture(self, fixture, *, generated, installed, scenario):
        inventory = load_module(ROOT / "scripts/project_workflow/copier_inventory.py",
                                "native_metadata_fixture_inventory")
        for relative in inventory.SOURCE_REQUIRED:
            origin = ROOT / relative
            if relative.startswith(("scripts/", "template/.project-agent-workflow/scripts/", "docs/agent/")):
                destination = fixture.repo / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(origin, destination)
            if (generated and not installed and relative.startswith((
                    "template/.project-agent-workflow/scripts/",
                    "template/.project-agent-workflow/docs/agent/")) and origin.suffix != ".jinja"):
                destination = fixture.repo / Path(relative).relative_to("template")
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(origin, destination)
        # Root-only producer/configuration is not an installed inventory entry.
        for relative in ("scripts/check-external-service-policy.py",
                         ".codex/agents/change_reviewer.toml", "docs/agent/external-services.yaml"):
            destination = fixture.repo / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, destination)
        (fixture.repo / "metadata-peer.py").write_text(self.metadata_peer_source())
        (fixture.repo / "metadata-exec.py").write_text(
            "from pathlib import Path\nimport sys\n"
            "sys.stdin.read()\n"
            "Path('.agent-artifacts/synthetic-exec-reached').write_text('LOCAL_FIXTURE_ONLY')\n"
            "print('{}')\n")
        python = shlex.quote(str(Path(sys.executable).resolve()))
        for entry, script in (("app-server", "metadata-peer.py"), ("exec", "metadata-exec.py")):
            target = shlex.quote(str(fixture.repo / script))
            (fixture.repo / entry).write_text(f'exec {python} -I -S -B {target} "$@"\n')
        (fixture.repo / "metadata-scenario.txt").write_text(scenario)
        product = fixture.repo / "src/metadata-product.txt"
        product.parent.mkdir(parents=True, exist_ok=True)
        product.write_text("Preserve the existing product bytes.\n")
        configuration = fixture.repo / "project-settings.toml"
        configuration.write_text("[product]\nkeep = true\n")
        policy = fixture.repo / "docs/agent/external-services.yaml"
        policy.write_bytes(policy.read_bytes() + b"\n# Preserve the project-owned metadata fixture policy.\n")
        history = fixture.repo / "docs/plan/checked/950-metadata-history.md"
        history.parent.mkdir(parents=True, exist_ok=True)
        history.write_text("# Synthetic project-owned history\n\nNo operational acceptance is claimed.\n")
        fixture.metadata_protected = {path: path.read_bytes()
                                      for path in (product, configuration, policy, history)}

    @staticmethod
    def metadata_peer_source():
        return r'''
import json
from pathlib import Path
import sys

directory = Path(".agent-artifacts")
directory.mkdir(mode=0o700, exist_ok=True)
counter = directory / "metadata-connections"
connection = int(counter.read_text()) + 1 if counter.exists() else 1
counter.write_text(str(connection))
scenario = Path("metadata-scenario.txt").read_text()
methods = ["initialize", "config/read", "thread/start", "account/read"]
first_id = None
def authentication():
    account = "PRIVATE_ACCOUNT_BODY_A"
    if scenario == "account-change" and connection > 1:
        account = "PRIVATE_ACCOUNT_BODY_B"
    return {"account": {"type": "chatgpt", "id": account}, "requiresOpenaiAuth": True}
def emit(*values):
    sys.stdout.write("".join(json.dumps(value) + "\n" for value in values))
    sys.stdout.flush()
for line in sys.stdin:
    request = json.loads(line)
    with (directory / "metadata-requests.jsonl").open("a") as trace:
        trace.write(json.dumps(request) + "\n")
    method = request["method"]
    if method == "initialized":
        continue
    index = methods.index(method)
    request_id = request["id"]
    if first_id is None:
        first_id = request_id
    if method == "initialize":
        result = {}
    elif method == "config/read":
        result = {"config": {"model_provider": "openai",
                  "chatgpt_base_url": "https://chatgpt.com/backend-api/", "model_providers": {}}}
    elif method == "thread/start":
        parameters = request["params"]
        if (parameters.get("ephemeral") is not True
                or parameters.get("sandbox") != "read-only"
                or parameters.get("allowProviderModelFallback") is not False):
            raise RuntimeError("The fixture never permits a persistent or fallback thread")
        result = {"modelProvider": "openai", "model": parameters["model"],
                  "thread": {"modelProvider": "openai", "ephemeral": True,
                             "path": None, "turns": []}}
    else:
        if request["params"].get("refreshToken") is not False:
            raise RuntimeError("The fixture never refreshes authentication")
        result = authentication()
        if scenario in ("future-account-null", "account-null"):
            result = {"account": None, "requiresOpenaiAuth": True}
    response = {"id": request_id, "result": result}
    if scenario == "boolean-id":
        response["id"] = index == 1
    elif scenario == "float-id":
        response["id"] = float(index)
    elif scenario == "coerced-id":
        response["id"] = str(index)
    elif scenario == "unrelated-id":
        response["id"] = "another-outstanding-request"
    elif scenario == "missing-id":
        del response["id"]
    elif scenario == "result-and-error":
        response["error"] = {"code": 403, "message": "Synthetic refusal"}
    elif scenario == "response-and-request":
        response["method"] = "account/updated"
    elif scenario == "notification-result":
        del response["id"]
        response["method"] = "account/updated"
    if scenario == "notifications":
        emit({"method": "account/updated", "params": {"authMode": "chatgpt"}})
    if method == "thread/start" and scenario.startswith("future-account-"):
        # Predict a next counter while reusing the last observed nonce, if any.
        # This also challenges a session-only nonce; opaque IDs remain opaque.
        predicted = 3 if type(request_id) is int else ":".join(
            "3" if part == "2" else part for part in request_id.split(":"))
        emit(response, {"id": predicted, "result": authentication()})
    elif method == "config/read" and scenario == "stale-success":
        emit(response, {"id": first_id, "result": authentication()})
    elif method == "account/read" and scenario == "future-account-error":
        emit({"id": request_id, "error": {"code": 403, "message": "Synthetic current refusal"}})
    else:
        emit(response)
'''

    def dispatch_metadata(self, fixture, runner, *, purpose="route", diagnosis_observations=None,
                          diagnosis_observations_digest=None, native_run_id="offline-metadata-fixture",
                          read_guidance=False, previous_inputs=None):
        selected = shutil.which("bash", path=os.defpath)
        if selected is None:
            self.skipTest("The offline native CLI fixture requires an existing Bash ELF")
        binary = Path(selected).resolve()
        with binary.open("rb") as stream:
            if stream.read(4) != b"\x7fELF":
                self.skipTest("The native executable boundary requires an existing ELF")
            stream.seek(0)
            binary_digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        account = fixture.base / "synthetic-metadata-account"
        account.mkdir(mode=0o700)
        environment = dict(os.environ)  # Only the isolated fixture context and its existing state seams.
        environment.update(HOME=pwd.getpwuid(os.getuid()).pw_dir, CODEX_HOME=str(account))
        destination = fixture.base / "synthetic-metadata-effect"
        extra = (["--diagnosis-observations", diagnosis_observations]
                 if diagnosis_observations is not None else [])
        if diagnosis_observations_digest is not None:
            extra += ["--diagnosis-observations-digest", diagnosis_observations_digest]
        if read_guidance:
            extra += ["--read-guidance"]
        if previous_inputs is not None:
            extra += ["--previous-inputs", previous_inputs]
        if purpose != "route":
            extra += ["--lifecycle-state", fixture.lifecycle]
        result = self.command([
            sys.executable, "-I", "-B", self.test_entry, "dispatch-native-review", "--purpose", purpose,
            "--plan-execution-state", fixture.state, "--orchestration-run-id", fixture.run_id,
            "--native-run-id", native_run_id, "--native-executable", binary,
            "--native-executable-digest", binary_digest, "--native-account-home", account,
            "--evidence-directory", destination, "--provider-configured", "--task-authorized", *extra],
            fixture.repo, env=environment, check=False, timeout=40)
        trace = fixture.repo / ".agent-artifacts/metadata-requests.jsonl"
        requests = [json.loads(line) for line in trace.read_text().splitlines()] if trace.exists() else []
        process_path = destination / "process.json"
        process = json.loads(process_path.read_text()) if process_path.exists() else None
        return result, process, requests, destination

    def test_native_metadata_cli_preserves_notifications_and_fresh_internal_identity(self):
        for generated in (False, True):
            with self.subTest(generated=generated), self.metadata_case(generated=generated) as (fixture, runner):
                result, process, requests, _ = self.dispatch_metadata(fixture, runner)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue((fixture.repo / ".agent-artifacts/synthetic-exec-reached").is_file())
                expected = ["initialize", "initialized", "config/read", "thread/start", "account/read"] * 2
                self.assertEqual([request["method"] for request in requests], expected)
                identities = [request["id"] for request in requests if "id" in request]
                self.assertTrue(all(type(identity) is str for identity in identities))
                self.assertEqual(len(set(identities)), len(identities))
                self.assertEqual(process["outcome"], "completed")
                route = process["runtime"]["provider_route"]
                self.assertEqual(route["model_metadata"], process["profile"]["model"])
                reader = load_module(ROOT / "scripts/project_workflow/parent_authority.py",
                                     "metadata_expected_account_digest")
                account = {"type": "chatgpt", "id": "PRIVATE_ACCOUNT_BODY_A"}
                self.assertEqual(route["account_metadata_digest"], reader.digest(reader.canonical(account)))
                self.assertNotIn("PRIVATE_ACCOUNT_BODY_A", json.dumps(process))
                self.assertFalse(json.loads(result.stdout)["product_accepted"])

    def test_native_metadata_cli_refuses_incoherent_or_unrelated_responses(self):
        scenarios = ("boolean-id", "float-id", "coerced-id", "unrelated-id", "missing-id",
                     "result-and-error", "response-and-request", "notification-result",
                     "future-account-null", "future-account-error", "stale-success", "account-null")
        for generated in (False, True):
            for scenario in scenarios:
                with self.subTest(generated=generated, scenario=scenario), self.metadata_case(
                        generated=generated, scenario=scenario) as (fixture, runner):
                    result, process, _, destination = self.dispatch_metadata(fixture, runner)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse((fixture.repo / ".agent-artifacts/synthetic-exec-reached").exists())
                    self.assertIsNone(process)
                    self.assertFalse(destination.exists())

    def test_native_metadata_account_recheck_refuses_change_before_synthetic_execution(self):
        for generated in (False, True):
            with self.subTest(generated=generated), self.metadata_case(
                    generated=generated, scenario="account-change") as (fixture, runner):
                result, process, requests, destination = self.dispatch_metadata(fixture, runner)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual([request["method"] for request in requests].count("account/read"), 2)
                self.assertIsNone(process["exit_status"])
                self.assertFalse((fixture.repo / ".agent-artifacts/synthetic-exec-reached").exists())
                self.assertFalse((destination / "started.json").exists())

    def install_metadata_template(self, fixture, *, update):
        source = fixture.base / "metadata-template-source"
        self.command(["git", "clone", "--quiet", "--no-hardlinks", ROOT, source], fixture.base)
        self.command(["git", "config", "user.email", "fixture@example.invalid"], source)
        self.command(["git", "config", "user.name", "Offline metadata fixture"], source)
        self.overlay_current_template(source)
        obsolete = source / "template/.project-agent-workflow/scripts/native_review_execution.py"
        obsolete.write_text('raise RuntimeError("Explicit obsolete offline metadata consumer")\n')
        self.command(["git", "add", "."], source)
        self.command(["git", "commit", "-qm", "Explicit obsolete metadata source"], source)
        self.command(["git", "tag", "v90.469.0"], source)
        self.overlay_current_template(source)
        self.command(["git", "add", "."], source)
        self.command(["git", "commit", "-qm", "Current exact metadata consumer"], source)
        self.command(["git", "tag", "v90.469.1"], source)
        self.command([sys.executable, "-m", "copier", "copy", "--trust", "--defaults",
                      "--vcs-ref", "v90.469.0" if update else "v90.469.1",
                      "-d", "external_access_profile=task_scoped_default_allow",
                      source, fixture.repo], fixture.base)
        if update:
            self.command(["git", "add", "."], fixture.repo)
            self.command(["git", "commit", "-qm", "Actual old metadata installation"], fixture.repo)
            self.command([sys.executable, "-m", "copier", "update", "--trust", "--defaults",
                          "--vcs-ref", "v90.469.1"], fixture.repo)
        self.assertEqual({path: path.read_bytes() for path in fixture.metadata_protected},
                         fixture.metadata_protected)

    def test_fresh_and_updated_metadata_consumers_preserve_files_and_refuse_early_success(self):
        for installation in ("fresh", "updated"):
            for scenario in ("notifications", "future-account-null"):
                with self.subTest(installation=installation, scenario=scenario), self.metadata_case(
                        generated=True, scenario=scenario, installed=installation) as (fixture, runner):
                    result, process, _, _ = self.dispatch_metadata(fixture, runner)
                    self.assertEqual(result.returncode == 0, scenario == "notifications",
                                     result.stdout + result.stderr)
                    reached = (fixture.repo / ".agent-artifacts/synthetic-exec-reached").is_file()
                    self.assertEqual(reached, scenario == "notifications")
                    if process is not None:
                        self.assertEqual(process["outcome"], "completed")
                    self.assertEqual({path: path.read_bytes() for path in fixture.metadata_protected},
                                     fixture.metadata_protected)

    def test_native_environment_does_not_expose_parent_secrets_or_redirect_the_account(self):
        for generated in (False, True):
            with self.subTest(generated=generated):
                module = self.effect_module(generated)
                secret_keys = ("GITHUB_TOKEN", "SSH_AUTH_SOCK", "LD_PRELOAD", "LD_LIBRARY_PATH",
                               "NODE_OPTIONS", "UNRELATED_PRIVATE_ENV")
                with patch.dict(os.environ, {**{key: "PRIVATE_ENV_SENTINEL" for key in secret_keys},
                                             "PATH": "/untrusted-native-tools"}, clear=True):
                    child = module.process_environment("isolated-native-environment")
                    self.assertTrue(set(secret_keys).isdisjoint(child))
                    self.assertEqual(child["PATH"], os.defpath)
                    self.assertNotIn("PRIVATE_ENV_SENTINEL", child.values())
                    with patch.dict(os.environ, {"CODEX_HOME": "/another-account"}):
                        with self.assertRaises(module.ExecutionError):
                            module.process_environment("isolated-native-environment")
                with tempfile.TemporaryDirectory() as existing:
                    with patch.dict(os.environ, {"CODEX_HOME": existing}, clear=True):
                        with self.assertRaises(module.ExecutionError):
                            module.process_environment("no-silent-default-account")
                        child = module.process_environment("existing-configured-account", existing)
                        self.assertEqual(child["CODEX_HOME"], existing)
                        with self.assertRaises(module.ExecutionError):
                            module.process_environment("no-account-switch", str(Path(existing) / "other"))

    def test_native_environment_forwards_only_the_standard_proxy_settings(self):
        proxy_values = {"http_proxy": "http://proxy-user:proxy-secret@proxy.example:3128",
                        "https_proxy": "http://proxy-user:proxy-secret@proxy.example:3128",
                        "all_proxy": "http://proxy.example:3128",
                        "HTTP_PROXY": "http://proxy.example:3128",
                        "HTTPS_PROXY": "http://proxy.example:3128",
                        "ALL_PROXY": "http://proxy.example:3128",
                        "no_proxy": "localhost,127.0.0.1",
                        "NO_PROXY": "localhost,127.0.0.1"}
        for generated in (False, True):
            with self.subTest(generated=generated):
                module = self.effect_module(generated)
                with patch.dict(os.environ, {**proxy_values, "ALL_PROXY": "",
                                             "UNRELATED_PRIVATE_ENV": "PRIVATE_ENV_SENTINEL"}, clear=True):
                    child = module.process_environment("proxy-forwarding")
                    if generated:
                        # Distribution freeze (Issue #288): the generated
                        # module stays at the v1.12.0 baseline, which builds
                        # a fixed environment and forwards no proxy settings.
                        # Proxy forwarding is verified on the root module
                        # only until it is distributed again.
                        self.assertTrue(set(proxy_values).isdisjoint(child))
                    else:
                        for name, value in proxy_values.items():
                            if name != "ALL_PROXY":
                                self.assertEqual(child[name], value)
                        self.assertNotIn("ALL_PROXY", child)
                    self.assertNotIn("UNRELATED_PRIVATE_ENV", child)
                with patch.dict(os.environ, {}, clear=True):
                    child = module.process_environment("no-proxy-settings")
                    self.assertTrue(set(proxy_values).isdisjoint(child))

    def test_native_descriptor_executes_authorized_image_despite_path_shadow_and_rejects_wrong_digest(self):
        reader = load_module(ROOT / "scripts/project_workflow/parent_authority.py", "native_runtime_reader")
        binary = Path(sys.executable).resolve()
        with binary.open("rb") as stream:
            digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        for generated in (False, True):
            with self.subTest(generated=generated), tempfile.TemporaryDirectory() as temporary:
                module = self.effect_module(generated)
                directory = Path(temporary)
                shadow = directory / "codex"
                shadow.write_text("#!/bin/sh\nexit 93\n")
                shadow.chmod(0o755)
                with module._authorized_runtime(reader, str(binary), digest) as (fd, identity):
                    environment = {"PATH": str(directory), "PYTHONDONTWRITEBYTECODE": "1"}
                    result = module._run_native(
                        reader, [str(binary), "-c", "import os;print(os.stat('/proc/self/exe').st_ino)"],
                        runtime_fd=fd, runtime=identity, directory=directory,
                        claim_digest="sha256:" + "a" * 64, env=environment, payload=b"", cwd=directory,
                        timeout_seconds=5)
                self.assertEqual(result["outcome"], "completed")
                self.assertEqual(result["exit_status"], 0)
                self.assertEqual(int((directory / "stdout.jsonl").read_text()), binary.stat().st_ino)
                with self.assertRaises(module.ExecutionError):
                    with module._authorized_runtime(reader, str(binary), "sha256:" + "0" * 64):
                        self.fail("an unapproved executable digest reached execution")

    def test_one_canonical_reservation_cannot_dispatch_twice_even_when_first_attempt_has_no_terminal_record(self):
        reader = load_module(ROOT / "scripts/project_workflow/parent_authority.py", "native_claim_reader")
        # Stage D-5R round 7 (#136, Amendment 18): the root wrapper
        # retired in B5; this case uses only the digest helpers, which
        # the retained core carries identically.
        controller = load_module(ROOT / "scripts/execution-state-core.py", "native_claim_control")
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated)
                fixture.reserve_review()
                prepared = self.prepare_direct(fixture, runner)
                packet = json.loads(prepared.splitlines()[-1])
                state = fixture.snapshot()
                before = fixture.state.read_bytes()
                module = self.effect_module(generated)
                base = {"repository_root": str(fixture.repo), "state_path": str(fixture.state),
                        "run_id": fixture.run_id, "purpose": "review", "packet": packet,
                        "packet_digest": controller.canonical_digest(packet),
                        "request_digest": controller.digest(prepared),
                        "preparation_digest": controller.digest(prepared), "runtime": {"fixture": "no process"}}
                def attempt(number):
                    directory = fixture.base / ("private-dispatch-" + str(number))
                    directory.mkdir(mode=0o700)
                    record = {**base, "native_run_id": "concurrent-dispatch-" + str(number)}
                    try:
                        return module._claim_dispatch(reader, controller, state, record, directory)
                    except (OSError, ValueError):
                        return None
                with ThreadPoolExecutor(max_workers=2) as pool:
                    outcomes = list(pool.map(attempt, (1, 2)))
                accepted = [item for item in outcomes if item is not None]
                self.assertEqual(len(accepted), 1)
                path, _, run_directory = accepted[0]
                original_claim = path.read_bytes()
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                self.assertFalse((run_directory / "manifest.json").exists())
                self.assertIsNone(attempt(3), "missing terminal evidence must not free a spent effect")
                self.assertEqual(path.read_bytes(), original_claim)
                self.assertEqual(fixture.state.read_bytes(), before)

    def test_trial_dispatch_rejects_a_failed_turn(self):
        trial, state_path, worktree, _ = self.trial_fixture()
        binary, binary_digest, account, environment, _ = self.install_trial_dispatch_peers(trial)
        destination = trial.base / "review-turn-failed"
        (trial.repo / "trial-turn-scenario.txt").write_text("turn-failed\n")
        result = self.dispatch_trial(trial, state_path, worktree, "review",
                                     destination, "native-review-1", binary, binary_digest,
                                     account, environment)
        self.assertNotEqual(0, result.returncode, result.stderr)
        process = json.loads((destination / "process.json").read_text())
        self.assertEqual("failed", process["outcome"])

    def test_trial_dispatch_claim_ignores_the_fresh_reviewer_session(self):
        reader = load_module(ROOT / "scripts/project_workflow/parent_authority.py", "trial_claim_reader")
        controller = load_module(ROOT / "scripts/execution-state-core.py", "trial_claim_control")
        # Distribution freeze (Issue #288): trial dispatch handling exists
        # only in the root module; the generated module stays at the
        # v1.12.0 baseline without it, so this runs on the root side only.
        for generated in (False,):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated)
                module = self.effect_module(generated)
                state = fixture.snapshot()
                candidate = "sha256:" + "c" * 64

                def packet(session, diff=candidate):
                    return {"run_id": fixture.run_id, "approval_id": "trial-approval-fixture",
                            "attempt_id": "attempt-1", "candidate_diff_digest": diff,
                            "reviewer_session_digest": session}

                def record(session, number, diff=candidate):
                    return {"repository_root": str(fixture.repo), "state_path": str(fixture.state),
                            "run_id": fixture.run_id, "purpose": "review",
                            "packet": packet(session, diff),
                            "packet_digest": controller.canonical_digest(packet(session, diff)),
                            "request_digest": controller.digest(b"request"),
                            "preparation_digest": controller.digest(b"prepared"),
                            "runtime": {"fixture": "no process"},
                            "native_run_id": "trial-dispatch-" + str(number),
                            "trial": {"approval_id": "trial-approval-fixture",
                                      "attempt_id": "attempt-1", "candidate_diff_digest": diff}}

                first = fixture.base / "trial-effect-1"
                first.mkdir(mode=0o700)
                path, _, _ = module._claim_dispatch(
                    reader, controller, state, record("sha256:" + "a" * 64, 1), first)
                claim = json.loads(path.read_text())
                self.assertIn("trial_identity_digest", claim)
                self.assertNotIn("trial_packet_digest", claim)
                self.assertEqual(controller.canonical_digest(packet("sha256:" + "a" * 64)),
                                 claim["packet_digest"])
                original = path.read_bytes()
                # A second dispatch creates a fresh reviewer session, so
                # its packet digest differs; the claim identity must not,
                # or the same candidate could be dispatched twice.
                second = fixture.base / "trial-effect-2"
                second.mkdir(mode=0o700)
                with self.assertRaises(FileExistsError):
                    module._claim_dispatch(
                        reader, controller, state, record("sha256:" + "b" * 64, 2), second)
                self.assertEqual(original, path.read_bytes())
                # A different candidate is a different effect and claims
                # a new path.
                third = fixture.base / "trial-effect-3"
                third.mkdir(mode=0o700)
                other_path, _, _ = module._claim_dispatch(
                    reader, controller, state,
                    record("sha256:" + "b" * 64, 3, "sha256:" + "d" * 64), third)
                self.assertNotEqual(path, other_path)

    def standing_dispatch_with_scenario(self, scenario):
        standing, state_path, worktree, _ = self.standing_dispatch_fixture()
        binary, binary_digest, account, environment, _ = \
            self.install_trial_dispatch_peers(standing)
        destination = standing.base / ("review-" + scenario)
        (standing.repo / "trial-turn-scenario.txt").write_text(scenario + "\n")
        result = self.dispatch_standing(standing, state_path, worktree, "review", destination,
                                        "standing-native-run", binary, binary_digest,
                                        account, environment)
        return destination, result

    def test_standing_dispatch_rejects_a_failed_turn(self):
        # A turn that ends failed is not a completed review even though
        # the session's hooks ran and wrote their manifest.
        destination, result = self.standing_dispatch_with_scenario("turn-failed")
        self.assertNotEqual(0, result.returncode, result.stderr)
        process = json.loads((destination / "process.json").read_text())
        self.assertEqual("failed", process["outcome"])

    def test_standing_dispatch_rejects_an_altered_user_message_echo(self):
        # The user message the server reports for the turn must be the
        # prepared request byte for byte; an altered echo refuses the
        # dispatch instead of admitting the run.
        destination, result = self.standing_dispatch_with_scenario("altered-echo")
        self.assertNotEqual(0, result.returncode, result.stderr)
        process = json.loads((destination / "process.json").read_text())
        self.assertEqual("failed", process["outcome"])

    def test_standing_dispatch_rejects_a_foreign_thread_completion(self):
        # Lifecycle facts for another thread never complete this run.
        destination, result = self.standing_dispatch_with_scenario("wrong-thread")
        self.assertNotEqual(0, result.returncode, result.stderr)
        process = json.loads((destination / "process.json").read_text())
        self.assertEqual("failed", process["outcome"])

    def test_standing_dispatch_claim_ignores_the_fresh_reviewer_session(self):
        reader = load_module(ROOT / "scripts/project_workflow/parent_authority.py", "standing_claim_reader")
        controller = load_module(ROOT / "scripts/execution-state-core.py", "standing_claim_control")
        # Distribution freeze (Issue #288): standing dispatch handling
        # exists only in the root module; the generated module stays at
        # the v1.12.0 baseline without it, so this runs on the root side
        # only, exactly as the trial claim case does.
        for generated in (False,):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated)
                module = self.effect_module(generated)
                state = fixture.snapshot()
                candidate = "sha256:" + "c" * 64

                def packet(session, diff=candidate):
                    return {"run_id": fixture.run_id,
                            "attempt_id": "attempt-1", "candidate_diff_digest": diff,
                            "reviewer_session_digest": session}

                def record(session, number, diff=candidate):
                    return {"repository_root": str(fixture.repo), "state_path": str(fixture.state),
                            "run_id": fixture.run_id, "purpose": "review",
                            "packet": packet(session, diff),
                            "packet_digest": controller.canonical_digest(packet(session, diff)),
                            "request_digest": controller.digest(b"request"),
                            "preparation_digest": controller.digest(b"prepared"),
                            "runtime": {"fixture": "no process"},
                            "native_run_id": "standing-dispatch-" + str(number),
                            "standing": {"start_right_id": "standing-fixture-right",
                                         "attempt_id": "attempt-1", "candidate_diff_digest": diff}}

                first = fixture.base / "standing-effect-1"
                first.mkdir(mode=0o700)
                path, _, _ = module._claim_dispatch(
                    reader, controller, state, record("sha256:" + "a" * 64, 1), first)
                claim = json.loads(path.read_text())
                self.assertIn("standing_identity_digest", claim)
                self.assertNotIn("standing_packet_digest", claim)
                self.assertEqual(controller.canonical_digest(packet("sha256:" + "a" * 64)),
                                 claim["packet_digest"])
                original = path.read_bytes()
                # A second dispatch creates a fresh reviewer session, so
                # its packet digest differs; the claim identity must not,
                # or the same candidate could be dispatched twice.
                second = fixture.base / "standing-effect-2"
                second.mkdir(mode=0o700)
                with self.assertRaises(FileExistsError):
                    module._claim_dispatch(
                        reader, controller, state, record("sha256:" + "b" * 64, 2), second)
                self.assertEqual(original, path.read_bytes())
                # A different candidate is a different effect and claims
                # a new path.
                third = fixture.base / "standing-effect-3"
                third.mkdir(mode=0o700)
                other_path, _, _ = module._claim_dispatch(
                    reader, controller, state,
                    record("sha256:" + "b" * 64, 3, "sha256:" + "d" * 64), third)
                self.assertNotEqual(path, other_path)

    def test_native_output_overflow_is_not_success_and_timeout_kills_the_owned_descendant_group(self):
        reader = load_module(ROOT / "scripts/project_workflow/parent_authority.py", "bounded_native_reader")
        binary = Path(sys.executable).resolve()
        with binary.open("rb") as stream:
            digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        for generated in (False, True):
            for case in ("overflow", "descendant-timeout"):
                with self.subTest(generated=generated, case=case), tempfile.TemporaryDirectory() as temporary:
                    module = self.effect_module(generated)
                    directory = Path(temporary)
                    code = ("import os;os.write(1,b'x'*65536)" if case == "overflow" else
                            "import os,time\nchild=os.fork()\n"
                            "if child==0:\n time.sleep(30)\nelse:\n"
                            " print(str(child)+' '+open('/proc/'+str(child)+'/stat').read().split()[21],flush=True)\n"
                            " time.sleep(30)\n")
                    with module._authorized_runtime(reader, str(binary), digest) as (fd, identity):
                        result = module._run_native(
                            reader, [str(binary), "-c", code], runtime_fd=fd, runtime=identity,
                            directory=directory, claim_digest="sha256:" + "b" * 64,
                            env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"}, payload=b"", cwd=directory,
                            timeout_seconds=5 if case == "overflow" else 2, stdout_limit=1024)
                    if case == "overflow":
                        self.assertEqual(result["outcome"], "output_limit")
                        self.assertEqual((directory / "stdout.jsonl").stat().st_size, 1024)
                    else:
                        self.assertEqual(result["outcome"], "timeout")
                        child, start = map(int, (directory / "stdout.jsonl").read_text().split())
                        deadline = time.monotonic() + 2
                        while True:
                            try:
                                info = Path("/proc") / str(child) / "stat"
                                fields = info.read_text().split()
                            except FileNotFoundError:
                                break
                            if int(fields[21]) != start or fields[2] in {"Z", "X"}:
                                break
                            if time.monotonic() >= deadline:
                                os.kill(child, 9)
                                self.fail("a child of the owned process group survived timeout cleanup")
                            time.sleep(0.01)
                    self.assertNotEqual(result["outcome"], "completed")

    def test_public_profile_uses_exact_committed_readonly_source_not_private_file_permissions(self):
        reader = load_module(ROOT / "scripts/project_workflow/parent_authority.py",
                             "review_public_source_reader")
        for generated in (False, True):
            with self.subTest(generated=generated), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.command(["git", "init", "-q"], root)
                profile_path = root / ".codex/agents/change_reviewer.toml"
                profile_path.parent.mkdir(parents=True)
                readonly = ('name="change_reviewer"\nmodel="committed-native-reviewer"\n'
                            'model_reasoning_effort="high"\nsandbox_mode="read-only"\n')
                profile_path.write_text(readonly)
                profile_path.chmod(0o664)
                self.command(["git", "add", "."], root)
                commit = ["git", "-c", "user.name=Offline fixture", "-c",
                          "user.email=fixture@example.invalid", "commit", "-qm"]
                self.command([*commit, "Accepted public review source"], root)
                accepted = self.command(["git", "rev-parse", "HEAD"], root).stdout.strip()
                module_path = (ROOT / "template/.project-agent-workflow/scripts/native_review_execution.py"
                               if generated else ROOT / "scripts/project_workflow/native_review_execution.py")
                module = load_module(module_path, "exact_native_public_profile_" + str(generated))
                profile, _ = module.native_profile(reader, root, accepted)
                self.assertEqual(profile["model"], "committed-native-reviewer")
                self.assertEqual(profile["sandbox_mode"], "read-only")
                unsafe = readonly.replace("committed-native-reviewer", "unaccepted-reviewer").replace(
                    'sandbox_mode="read-only"', 'sandbox_mode="danger-full-access"')
                profile_path.write_text(unsafe)
                selected, _ = module.native_profile(reader, root, accepted)
                self.assertEqual(selected["model"], "committed-native-reviewer")
                self.assertEqual(selected["sandbox_mode"], "read-only")
                self.assertEqual(profile_path.read_text(), unsafe)
                self.assertEqual(profile_path.stat().st_mode & 0o777, 0o664)
                self.command(["git", "add", "."], root)
                self.command([*commit, "Distinct unsafe profile source"], root)
                rejected = self.command(["git", "rev-parse", "HEAD"], root).stdout.strip()
                with self.assertRaises(module.ExecutionError):
                    module.native_profile(reader, root, rejected)

    def test_route_preparation_needs_no_guessed_lifecycle_and_cannot_repeat_checked_route(self):
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated, route=False)
                before = self.snapshot(fixture)
                result = self.prepare_direct(fixture, runner, "--purpose", "route",
                                             omit_lifecycle=True)
                packet = json.loads(result.splitlines()[-1])
                self.assertEqual("review_route_probe", packet["record_type"])
                self.assertEqual(fixture.snapshot()["genesis_digest"], packet["execution_genesis_digest"])
                self.assertEqual(before, self.snapshot(fixture))
                # Retired: the refusal's exit-code value (CLI-only form).
                self.assert_preparation_refused(fixture, runner, "--purpose", "route",
                                                "--format", "json", omit_lifecycle=True)
                self.assertEqual(before, self.snapshot(fixture))
                fixture.route()
                before = self.snapshot(fixture)
                self.assert_preparation_refused(fixture, runner, "--purpose", "route")
                self.assertEqual(before, self.snapshot(fixture))

    def test_route_dispatch_cannot_be_repeated_by_appending_unrelated_telemetry(self):
        reader = load_module(ROOT / "scripts/project_workflow/parent_authority.py", "route_claim_reader")
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated, route=False)
                module = self.effect_module(generated)
                prompt = self.prepare_direct(fixture, runner, "--purpose", "route")
                packet = json.loads(prompt.splitlines()[-1])
                state = fixture.snapshot()
                directory = fixture.base / "original-route"
                directory.mkdir(mode=0o700)
                record = {"repository_root": str(fixture.repo), "state_path": str(fixture.state),
                          "run_id": fixture.run_id, "purpose": "route", "packet": packet,
                          "packet_digest": self.execution.canonical_digest(packet),
                          "request_digest": self.execution.digest(prompt),
                          "preparation_digest": self.execution.digest(prompt),
                          "runtime": {"fixture": "no process"}, "native_run_id": "original-route"}
                marker, _, _ = module._claim_dispatch(reader, self.execution, state, record, directory)
                original = marker.read_bytes()
                fixture.record("elapsed_checkpoint", {})
                current = fixture.snapshot()
                self.assertNotEqual(state["event_chain_digest"], current["event_chain_digest"])
                later = self.prepare_direct(fixture, runner, "--purpose", "route")
                self.assertEqual(packet, json.loads(later.splitlines()[-1]))
                before = fixture.state.read_bytes()
                alternative = fixture.base / "later-route"
                alternative.mkdir(mode=0o700)
                with self.assertRaises(FileExistsError):
                    module._claim_dispatch(reader, self.execution, current,
                                           {**record, "native_run_id": "later-route"}, alternative)
                self.assertEqual(original, marker.read_bytes())
                self.assertEqual(before, fixture.state.read_bytes())

    def test_diagnosis_preparation_binds_real_failure_without_confirming_or_resuming_it(self):
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated, validation=["false"])
                fixture.reserve_review()
                normal = self.prepare_direct(fixture, runner, "--purpose", "review")
                self.admit_through_existing_consumers(fixture, normal, generated=generated)
                capture = fixture.capture("authoritative_validation")
                self.assertEqual(1, capture["commands"][-1]["exit_status"])
                fixture.record("authoritative_validation", capture)
                failure = fixture.snapshot()["current_work"]["failure"]
                fixture.reserve_review()
                selected = fixture.file("parent-observations", {
                    "schema_version": 1, "failure_event_digest": failure["event_digest"],
                    "review_target_digest": failure["target_digest"],
                    "invariant_digest": fixture.snapshot()["primary_invariant_digest"],
                    "observations": [{"summary": "Observed false exit1; cause remains unknown.",
                                      "evidence_digest": capture["commands"][-1]["output_digest"]}],
                })
                before = self.snapshot(fixture)
                self.assert_preparation_refused(fixture, runner, "--purpose", "review")
                result = self.prepare_direct(fixture, runner, "--purpose", "diagnosis")
                self.assertIn(failure["event_digest"], result)
                packet = json.loads(result.splitlines()[-1])
                self.assertEqual(failure["target_digest"], packet["review_target_digest"])
                report = json.loads(self.prepare_direct(
                    fixture, runner, "--purpose", "diagnosis", "--format", "json"))
                retained = {row["key"]: row for row in report["references"]}
                self.assertEqual("diagnosis", report["purpose"])
                self.assertEqual(failure["event_digest"], retained["retained:failure"]["identity"])
                self.assertEqual(failure["target_digest"], report["review_packet"]["review_target_digest"])
                prepared = self.prepare_direct(fixture, runner, "--purpose", "diagnosis",
                                               "--diagnosis-observations", selected)
                self.assertEqual(json.loads(selected.read_text()), self.parent_observations(prepared))
                self.assertEqual(result.splitlines()[-2:], prepared.splitlines()[-2:])
                self.assertEqual(result, self.prepare_direct(
                    fixture, runner, "--purpose", "diagnosis"))
                state = fixture.snapshot()
                self.assertEqual("diagnosis_required", state["state"])
                self.assertEqual(failure, state["current_work"]["failure"])
                self.assertIsNone(state["current_work"]["diagnosis"])
                self.assertIsNone(state["current_work"]["classification"])
                self.assertEqual(before, self.snapshot(fixture))
                self.admit_through_existing_consumers(
                    fixture, prepared, generated=generated, identity="post-failure-diagnosis")
                state = fixture.snapshot()
                self.assertGreater(state["current_work"]["review"]["sequence"], failure["sequence"])
                self.assertEqual("diagnosis_required", state["state"])
                self.assertEqual(failure, state["current_work"]["failure"])
                self.assertIsNone(state["current_work"]["diagnosis"])
                self.assertIsNone(state["current_work"]["classification"])

    def test_parent_diagnosis_reports_enforce_binding_utf8_bounds_and_owned_originals(self):
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated, validation=["false"])
                fixture.assess(label="historical-parent-report")
                (fixture.repo / "allowed.txt").write_text("Second actual product target\n")
                report = self.reserve_failure_diagnosis(fixture, runner, generated=generated)
                selected = fixture.file("bounded-parent-report", report)
                valid = json.dumps(report).encode()
                selected.write_bytes(valid + b" " * (8192 - len(valid)))
                self.assertEqual(report, self.parent_observations(self.prepare_direct(
                    fixture, runner, "--purpose", "diagnosis",
                    "--diagnosis-observations", selected)))
                maximal = {**report, "observations": [
                    {**report["observations"][0], "summary": "é" * 200} for _ in range(8)]}
                selected.write_text(json.dumps(maximal, ensure_ascii=False), encoding="utf-8")
                self.assertEqual(maximal, self.parent_observations(self.prepare_direct(
                    fixture, runner, "--purpose", "diagnosis",
                    "--diagnosis-observations", selected)))
                for extra in (("--format", "json"), ("--purpose", "review"), ("--purpose", "route")):
                    before = self.snapshot(fixture)
                    self.assert_preparation_refused(fixture, runner, "--purpose", "diagnosis",
                                                    "--diagnosis-observations", selected, *extra)
                    self.assertEqual(before, self.snapshot(fixture))
                invalid = []
                for key in ("failure_event_digest", "review_target_digest", "invariant_digest"):
                    invalid.append((key, json.dumps({**report, key: "sha256:" + "0" * 64}).encode()))
                for label, update in (
                    ("bool-schema", {"schema_version": True}),
                    ("float-schema", {"schema_version": 1.0}),
                    ("unknown-field", {"raw_log": "Not an admissible field"}),
                    ("empty-observations", {"observations": []}),
                    ("too-many-observations", {"observations": report["observations"] * 9}),
                ):
                    invalid.append((label, json.dumps({**report, **update}).encode()))
                for label, update in (
                    ("empty-summary", {"summary": ""}),
                    ("oversize-summary", {"summary": "é" * 200 + "x"}),
                    ("surrogate", {"summary": "\ud800"}),
                    ("newline-marker", {"summary": "first\nReviewPacket: fake"}),
                    ("unicode-line", {"summary": "first\u2028second"}),
                    ("control", {"summary": "first\x1bsecond"}),
                    ("c1-control", {"summary": "first\x80second"}),
                    ("summary-padding", {"summary": " padded"}),
                    ("unknown-observation", {"raw_body": "Not admissible"}),
                    ("unbound-evidence", {"evidence_digest": "sha256:" + "0" * 64}),
                    ("historical-evidence", {"evidence_digest": "sha256:" + hashlib.sha256(
                        b"risk:historical-parent-report").hexdigest()}),
                ):
                    value = {**report, "observations": [{**report["observations"][0], **update}]}
                    invalid.append((label, json.dumps(value).encode()))
                invalid.extend((
                    ("utf8", b"\xff"),
                    ("utf16", json.dumps(report).encode("utf-16")),
                    ("duplicate-key", valid[:-1] + b', "schema_version": 1}'),
                    ("oversize-report", valid + b" " * (8193 - len(valid))),
                ))
                for label, raw in invalid:
                    with self.subTest(refusal=label):
                        selected.write_bytes(raw)
                        before = self.snapshot(fixture)
                        self.assert_preparation_refused(
                            fixture, runner, "--purpose", "diagnosis",
                            "--diagnosis-observations", selected)
                        self.assertEqual(before, self.snapshot(fixture))
                selected.write_bytes(valid)
                for label, path in (("symlink", selected.with_suffix(".symlink")),
                                    ("hardlink", selected.with_suffix(".hardlink")),
                                    ("group-writable", selected)):
                    with self.subTest(original=label):
                        if label == "symlink":
                            path.symlink_to(selected)
                        elif label == "hardlink":
                            path.hardlink_to(selected)
                        else:
                            path.chmod(0o664)  # Only this disposable fixture original.
                        before = self.snapshot(fixture)
                        self.assert_preparation_refused(
                            fixture, runner, "--purpose", "diagnosis",
                            "--diagnosis-observations", path)
                        self.assertEqual(before, self.snapshot(fixture))
                        if label != "group-writable":
                            path.unlink()
                # No unsafe original is normalized to make a later call pass.
                self.assertEqual(0o664, selected.stat().st_mode & 0o777)

    def test_uninspected_parent_bytes_are_refused_before_any_native_effect(self):
        for generated in (False, True):
            for selection in ("missing", "malformed", "substituted"):
                with self.subTest(generated=generated, selection=selection), self.metadata_case(
                        generated=generated, validation=["false"]) as (fixture, runner):
                    fixture.route()
                    report = self.reserve_failure_diagnosis(fixture, runner, generated=generated)
                    selected = fixture.file("inspected-parent-report", report)
                    approved = "sha256:" + hashlib.sha256(selected.read_bytes()).hexdigest()
                    expected = None if selection == "missing" else "invalid" if selection == "malformed" else approved
                    if selection == "substituted":
                        report["observations"][0]["summary"] = "Different valid bytes after inspection."
                        selected.write_text(json.dumps(report))
                    self.assertEqual(report, self.parent_observations(self.prepare_direct(
                        fixture, runner, "--purpose", "diagnosis",
                        "--diagnosis-observations", selected)))
                    state = fixture.snapshot()
                    result, process, requests, destination = self.dispatch_metadata(
                        fixture, runner, purpose="diagnosis", diagnosis_observations=selected,
                        diagnosis_observations_digest=expected, native_run_id=f"review-{fixture.serial}")
                    self.assertNotEqual(0, result.returncode)
                    self.assertEqual("", result.stdout)
                    self.assertIsNone(process)
                    self.assertEqual([], requests)
                    self.assertFalse(destination.exists())
                    self.assertFalse((fixture.repo / ".agent-artifacts/synthetic-exec-reached").exists())
                    self.assertEqual(state, fixture.snapshot())

    def test_collection_refuses_changed_parent_report_before_creating_any_receipt(self):
        for generated in (False, True):
            with self.subTest(generated=generated), self.metadata_case(
                    generated=generated, validation=["false"]) as (fixture, runner):
                fixture.route()
                report = self.reserve_failure_diagnosis(fixture, runner, generated=generated)
                selected = fixture.file("dispatched-parent-report", report)
                original = selected.read_bytes()
                result, process, _, destination = self.dispatch_metadata(
                    fixture, runner, purpose="diagnosis", diagnosis_observations=selected,
                    diagnosis_observations_digest="sha256:" + hashlib.sha256(original).hexdigest(),
                    native_run_id=f"review-{fixture.serial}")
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(report, self.parent_observations((destination / "request.txt").read_text()))
                # Offline runtime/verdict only; never genuine model or diagnosis evidence.
                _, manifest = fixture.receipt(session="parent-report-offline-session")
                process["manifest_path"] = str(manifest)
                (destination / "process.json").write_text(json.dumps(process))
                changed = copy.deepcopy(report)
                changed["observations"][0]["summary"] = "A different bounded parent observation."
                selected.write_text(json.dumps(changed))
                before = self.snapshot(fixture)
                arguments = [sys.executable, self.test_entry, "collect-native-review",
                             "--evidence-directory", destination, "--event-id", "offline-diagnosis"]
                refused = self.command(arguments, fixture.repo, check=False)
                self.assertNotEqual(0, refused.returncode)
                self.assertEqual("", refused.stdout)
                self.assertFalse((destination / "receipt.json").exists())
                self.assertEqual(before, self.snapshot(fixture))
                selected.write_bytes(original)  # Restore only the disposable synthetic input.
                missing = {key: value for key, value in process.items()
                           if key != "diagnosis_observations_digest"}
                (destination / "process.json").write_text(json.dumps(missing))
                before = self.snapshot(fixture)
                refused = self.command(arguments, fixture.repo, check=False)
                self.assertNotEqual(0, refused.returncode)
                self.assertEqual("", refused.stdout)
                self.assertFalse((destination / "receipt.json").exists())
                self.assertEqual(before, self.snapshot(fixture))
                (destination / "process.json").write_text(json.dumps(process))
                state = fixture.snapshot()
                collected = json.loads(self.command(arguments, fixture.repo).stdout)
                self.assertEqual("diagnosis", collected["purpose"])
                self.assertFalse(collected["receipt_admitted"])
                self.assertFalse(collected["diagnosis_confirmed"])
                self.assertFalse(collected["product_accepted"])
                self.assertEqual(state, fixture.snapshot())

    def test_dispatch_without_existing_effect_authority_creates_no_native_evidence(self):
        fixture, runner, _ = self.fixture()
        fixture.reserve_review()
        destination = fixture.base / "not-dispatched"
        before = self.snapshot(fixture)
        result = self.command(
            [sys.executable, self.test_entry, "dispatch-native-review", "--purpose", "review",
             "--plan-execution-state", fixture.state, "--orchestration-run-id", fixture.run_id,
             "--lifecycle-state", fixture.lifecycle, "--native-run-id", "offline-no-authority",
             "--evidence-directory", destination],
            fixture.repo, check=False,
        )
        self.assertNotEqual(0, result.returncode)
        self.assertFalse(destination.exists())
        self.assertEqual(before, self.snapshot(fixture))

    def test_failed_or_group_writable_native_evidence_is_never_normalized_or_admitted(self):
        for mode in (0o600, 0o664):
            with self.subTest(mode=oct(mode)):
                fixture, runner, _ = self.fixture()
                destination = fixture.base / "failed-native"
                destination.mkdir(mode=0o700)
                source = destination / "process.json"
                source.write_text(json.dumps({"schema_version": 1, "outcome": "failed", "exit_status": 9}))
                source.chmod(mode)
                before = self.snapshot(fixture)
                result = self.command(
                    [sys.executable, self.test_entry, "collect-native-review", "--evidence-directory", destination,
                     "--event-id", "never-admitted"],
                    fixture.repo, check=False,
                )
                self.assertNotEqual(0, result.returncode)
                self.assertFalse((destination / "receipt.json").exists())
                self.assertFalse((destination / "route-evidence.json").exists())
                self.assertEqual(mode, source.stat().st_mode & 0o777)
                self.assertEqual(before, self.snapshot(fixture))

    def admit_through_existing_consumers(self, fixture, prompt, *, generated=False, installed=False,
                                         identity="prepared-consumer"):
        packet = json.loads(prompt.splitlines()[-1])
        session = identity + "-offline-session"
        run_id = identity + "-hook"
        hook = (fixture.repo / ".project-agent-workflow/hooks/agent_log_event.py" if installed else
                ROOT / "template/.project-agent-workflow/hooks/agent_log_event.py" if generated else
                ROOT / ".codex/hooks/agent_log_event.py")
        self.command([sys.executable, hook, "--event", "UserPromptSubmit"], fixture.repo,
                     input=json.dumps({"prompt": prompt, "session_id": session}),
                     env={**os.environ, "CODEX_AGENT_LOG_RUN_ID": run_id,
                          "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPYCACHEPREFIX": os.devnull})
        events = fixture.repo / ".agent-logs" / run_id / "raw/events.jsonl"
        records = [json.loads(line) for line in events.read_text().splitlines()]
        starts = [row for row in records if row["event"] == "ReviewPacketStart"]
        self.assertEqual([row["payload"]["inherited_turns"] for row in starts], [0])
        observed_digest = starts[0]["payload"]["review_packet_digest"]
        self.assertEqual(observed_digest, self.execution.canonical_digest(packet))
        self.assertNotIn("PRIVATE_PRODUCT_BODY_SENTINEL", events.read_text())
        # Only the runtime/verdict remain explicitly synthetic offline evidence.
        # Formal admission must consume the real hook's exact packet-start bytes.
        receipt, manifest = fixture.receipt(session=session)
        value = json.loads(receipt.read_text())
        self.assertEqual({key: value[key] for key in packet}, packet)
        observed_bytes = events.read_bytes()
        hook_digest = self.execution.digest(observed_bytes)
        (manifest.parent / "raw/events.jsonl").write_bytes(observed_bytes)
        metadata = json.loads(manifest.read_text())
        metadata["resource_observations"]["evidence_digests"]["codex_hooks"] = hook_digest
        manifest.write_text(json.dumps(metadata))
        value["inheritance_evidence_digest"] = hook_digest
        receipt.write_text(json.dumps(value))
        fixture.cli("review", fixture.state, "--run-id", fixture.run_id,
                    "--event-id", identity + "-review", "--implementation-mode", "parent_direct",
                    "--review-receipt", receipt, "--review-resource-manifest", manifest,
                    "--reviewer-registry", fixture.f.registry, "--lifecycle-state", fixture.lifecycle,
                    "--invariant-digest", fixture.snapshot()["primary_invariant_digest"])
        state = fixture.snapshot()
        self.assertEqual(state["current_work"]["review"]["evidence"]["finding_severities"], [])
        self.assertIsNone(state["current_work"]["accepted"])
        self.assertNotEqual(fixture.gate().returncode, 0)  # No authoritative validation/committed acceptance.

    def test_root_and_generated_requests_reach_hook_and_formal_consumer_without_mutation(self):
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated)
                fixture.record("focused_validation", fixture.capture("focused_validation"))
                fixture.reserve_review()
                # An unchanged plan's stale stat data reproduced an index write
                # before the formatter's explicit child-only Git I/O settings.
                future = time.time_ns() + 10_000_000_000
                os.utime(fixture.f.plan, ns=(future, future))
                before = self.snapshot(fixture)
                result = self.prepare_direct(fixture, runner)
                self.assertEqual(self.snapshot(fixture), before)
                self.assertNotIn("PRIVATE_PRODUCT_BODY_SENTINEL", result)
                self.admit_through_existing_consumers(fixture, result, generated=generated)

    # -- Delegated-write trial (schema 9) review path ---------------------

    @staticmethod
    def run_trial_cleanups(trial):
        while trial._cleanups:
            function, args, kwargs = trial._cleanups.pop()
            function(*args, **kwargs)

    def trial_fixture(self, *, with_candidate=True):
        """One schema 9 trial with a received candidate in a real worktree."""
        trial = self.execution.DelegatedWriteTrialTest(methodName="run")
        trial.setUp()
        self.addCleanup(self.run_trial_cleanups, trial)
        trial.install_control()
        control = trial.commit_all("control")
        trial.write_policy(trial.policy_v2(control))
        trial.commit_all("policy v2")
        reviewer = trial.repo / ".codex/agents/change_reviewer.toml"
        reviewer.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / ".codex/agents/change_reviewer.toml", reviewer)
        head = trial.commit_all("reviewer profile")
        record = trial.trial_record(source_head=head)
        record_path = trial.repo / "docs/agent/delegated-write-trials/999-fixture.json"
        record_path.parent.mkdir(parents=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = trial.commit_all("acceptance record")
        prefix = trial.repo / "scripts"
        for name in ("native_review_inputs.py", "native_review_execution.py",
                     "process_runtime.py", "parent_authority.py"):
            destination = prefix / "project_workflow" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "scripts/project_workflow" / name, destination)
        self.install_runner_standin(prefix / "run-sandboxed-plan-worker.py")
        trial.register_control()
        state_path = str(trial.base / "trial.state")
        trial.cli("trial-init", state_path, "--run-id", "trial-run-1",
                  "--execution-policy", "docs/agent/delegation-policy.json",
                  "--execution-policy-commit", head,
                  "--acceptance-record", "docs/agent/delegated-write-trials/999-fixture.json",
                  "--acceptance-publication-commit", head, "--source-head", head)
        worktree = trial.base / "candidate-worktree"
        candidate_digest = None
        if with_candidate:
            self.command(["git", "worktree", "add", str(worktree), head], trial.repo)
            product = worktree / "product/example.py"
            product.parent.mkdir(parents=True)
            product.write_text("VALUE = 2\n")
            self.command(["git", "add", "product/example.py"], worktree)
            diff = subprocess.run(
                ["git", "diff", "--binary", "--full-index", head, "--", "product/example.py"],
                cwd=worktree, check=True, capture_output=True).stdout
            candidate_digest = self.execution.digest(diff)
            serial = 0

            def record_event(kind, evidence):
                nonlocal serial
                serial += 1
                return trial.cli("trial-record", state_path, "--run-id", "trial-run-1",
                                 "--event-id", f"event-{serial}", "--event-type", kind,
                                 "--evidence-file",
                                 trial.evidence_file(f"evidence-{serial}", evidence))

            record_event("delegated_attempt_reserved",
                         {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""})
            record_event("delegated_attempt_started", {"attempt_id": "attempt-1"})
            record_event("delegated_worker_finished",
                         {"attempt_id": "attempt-1",
                          "completion_digest": self.execution.digest("completion")})
            record_event("candidate_received",
                         {"attempt_id": "attempt-1", "paths": ["product/example.py"],
                          "diff_digest": candidate_digest,
                          "result_state_digest": self.execution.digest("result")})
        return trial, state_path, worktree, candidate_digest

    def prepare_trial(self, trial, state_path, worktree, session_digest, *extra, check=False):
        return self.command(
            [sys.executable, "-I", "-B", self.test_entry, "prepare-native-review",
             "--plan-execution-state", state_path, "--orchestration-run-id", "trial-run-1",
             "--reviewer-session-digest", session_digest,
             "--candidate-worktree", str(worktree), *extra],
            trial.repo, check=check)

    def test_trial_prepare_packet_reaches_hook_and_trial_record(self):
        trial, state_path, worktree, candidate_digest = self.trial_fixture()
        session = "trial-prepare-offline-session"
        session_digest = self.execution.digest(session)
        result = self.prepare_trial(trial, state_path, worktree, session_digest)
        self.assertEqual(0, result.returncode, result.stderr)
        prompt = result.stdout
        self.assertIn("Invariant: one bounded invariant", prompt)
        packet = json.loads(prompt.splitlines()[-1])
        self.assertEqual(packet, {"run_id": "trial-run-1", "approval_id": "trial-approval-1",
                                  "attempt_id": "attempt-1",
                                  "candidate_diff_digest": candidate_digest,
                                  "reviewer_session_digest": session_digest})
        hook = ROOT / ".codex/hooks/agent_log_event.py"
        run_id = "trial-prepare-hook"
        self.command([sys.executable, hook, "--event", "UserPromptSubmit"], trial.repo,
                     input=json.dumps({"prompt": prompt, "session_id": session}),
                     env={**os.environ, "CODEX_AGENT_LOG_RUN_ID": run_id,
                          "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPYCACHEPREFIX": os.devnull})
        events = trial.repo / ".agent-logs" / run_id / "raw/events.jsonl"
        records = [json.loads(line) for line in events.read_text().splitlines()]
        starts = [row for row in records if row["event"] == "ReviewPacketStart"]
        self.assertEqual(1, len(starts))
        packet_digest = self.execution.canonical_digest(packet)
        self.assertEqual(packet_digest, starts[0]["payload"]["review_packet_digest"])
        self.assertEqual(0, starts[0]["payload"]["inherited_turns"])
        helper = self.execution.PlanExecutionStateTest(methodName="run")
        helper.repo = trial.repo
        manifest = helper.resource_manifest(run_id, session=session,
                                            review_packet_digest=packet_digest,
                                            hook_events=events.read_bytes())
        resources = json.loads(manifest.read_text())["resource_observations"]
        receipt = {"schema_version": 1, **packet, "packet_digest": packet_digest,
                   "inheritance_evidence_digest": resources["evidence_digests"]["codex_hooks"],
                   "inherited_turns": 0}
        evidence = {"receipt_digest": self.execution.canonical_digest(receipt),
                    "manifest_digest":
                        self.execution.STATE_MODULE.review_route_manifest_digest(manifest),
                    "finding_severities": []}
        trial.cli("trial-record", state_path, "--run-id", "trial-run-1",
                  "--event-id", "event-review", "--event-type", "parent_review",
                  "--evidence-file", trial.evidence_file("evidence-review", evidence),
                  "--review-receipt", trial.evidence_file("trial-review-receipt", receipt),
                  "--review-resource-manifest", str(manifest))
        stored = json.loads(Path(state_path).read_text())
        self.assertIsNotNone(stored["current_work"]["review"])
        # A second preparation is refused once the review is recorded.
        refused = self.prepare_trial(trial, state_path, worktree, session_digest)
        self.assertNotEqual(0, refused.returncode)

    def test_trial_prepare_refuses_missing_candidate_and_foreign_inputs(self):
        session_digest = self.execution.digest("trial-refusal-offline-session")
        trial, state_path, worktree, _ = self.trial_fixture(with_candidate=False)
        refused = self.prepare_trial(trial, state_path, worktree, session_digest)
        self.assertNotEqual(0, refused.returncode)
        trial, state_path, worktree, _ = self.trial_fixture()
        malformed = self.prepare_trial(trial, state_path, worktree, "sha256:not-hex")
        self.assertNotEqual(0, malformed.returncode)
        foreign = trial.evidence_file("foreign-evidence", {"note": "not trial evidence"})
        refused = self.prepare_trial(trial, state_path, worktree, session_digest,
                                     "--before-evidence", foreign)
        self.assertNotEqual(0, refused.returncode)
        head = self.command(["git", "rev-parse", "HEAD"], trial.repo).stdout.strip()
        other = trial.base / "other-worktree"
        self.command(["git", "worktree", "add", str(other), head], trial.repo)
        refused = self.prepare_trial(trial, state_path, other, session_digest)
        self.assertNotEqual(0, refused.returncode)

    def test_trial_prepare_refuses_candidate_worktree_diff_driver(self):
        trial, state_path, worktree, _ = self.trial_fixture()
        marker = trial.base / "diff-driver-executed"
        driver = trial.base / "diff-driver.sh"
        driver.write_text(f"#!/bin/sh\ntouch {marker}\n")
        driver.chmod(0o755)
        self.command(["git", "config", "diff.evil.command", str(driver)], trial.repo)
        (worktree / ".gitattributes").write_text("product/example.py diff=evil\n")
        refused = self.prepare_trial(
            trial, state_path, worktree, self.execution.digest("trial-driver-session"))
        self.assertNotEqual(0, refused.returncode)
        self.assertFalse(marker.exists())

    def test_trial_prepare_refuses_state_from_a_different_repository(self):
        trial, state_path, worktree, _ = self.trial_fixture()
        copied = trial.base / "copied-repo"
        shutil.copytree(trial.repo, copied)
        refused = self.command(
            [sys.executable, "-I", "-B", self.test_entry, "prepare-native-review",
             "--plan-execution-state", state_path, "--orchestration-run-id", "trial-run-1",
             "--reviewer-session-digest", self.execution.digest("trial-copy-session"),
             "--candidate-worktree", str(worktree)],
            copied, check=False)
        self.assertNotEqual(0, refused.returncode)

    def standing_fixture(self):
        """One schema 10 standing execution with a received candidate."""
        standing = self.execution.StandingDelegatedWriteTest(methodName="run")
        standing.setUp()
        self.addCleanup(self.run_trial_cleanups, standing)
        _policy_commit, head, relative = standing.prepare_standing()
        prefix = standing.repo / "scripts"
        for name in ("native_review_inputs.py", "native_review_execution.py",
                     "process_runtime.py", "parent_authority.py"):
            destination = prefix / "project_workflow" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "scripts/project_workflow" / name, destination)
        self.install_runner_standin(prefix / "run-sandboxed-plan-worker.py")
        state_path = str(standing.base / "standing.state")
        standing.standing_init("standing.state", "standing-run-1", relative, head)
        worktree = standing.base / "candidate-worktree"
        self.command(["git", "worktree", "add", str(worktree), head], standing.repo)
        product = worktree / "product/example.py"
        product.parent.mkdir(parents=True)
        product.write_text("VALUE = 2\n")
        self.command(["git", "add", "product/example.py"], worktree)
        diff = subprocess.run(
            ["git", "diff", "--binary", "--full-index", head, "--", "product/example.py"],
            cwd=worktree, check=True, capture_output=True).stdout
        candidate_digest = self.execution.digest(diff)
        serial = 0

        def record_event(kind, evidence):
            nonlocal serial
            serial += 1
            return standing.cli("standing-record", state_path, "--run-id", "standing-run-1",
                                "--event-id", f"event-{serial}", "--event-type", kind,
                                "--evidence-file",
                                standing.evidence_file(f"standing-evidence-{serial}", evidence))

        record_event("delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""})
        record_event("delegated_attempt_started", {"attempt_id": "attempt-1"})
        record_event("delegated_worker_finished",
                     {"attempt_id": "attempt-1",
                      "completion_digest": self.execution.digest("completion")})
        record_event("candidate_received",
                     {"attempt_id": "attempt-1", "paths": ["product/example.py"],
                      "diff_digest": candidate_digest,
                      "result_state_digest": self.execution.digest("result")})
        return standing, state_path, worktree, candidate_digest

    def standing_dispatch_fixture(self):
        """One schema 10 standing execution with a received candidate,
        with the reviewer profile committed before the acceptance
        record so the dispatch route reads it at the source head,
        mirroring the trial fixture's ordering."""
        standing = self.execution.StandingDelegatedWriteTest(methodName="run")
        standing.setUp()
        self.addCleanup(self.run_trial_cleanups, standing)
        standing.install_control()
        control = standing.commit_all("control")
        standing.write_policy(standing.policy_v3(control))
        standing.commit_all("policy v3")
        reviewer = standing.repo / ".codex/agents/change_reviewer.toml"
        reviewer.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / ".codex/agents/change_reviewer.toml", reviewer)
        profile_head = standing.commit_all("reviewer profile")
        record = standing.standing_record(
            source_head=profile_head,
            policy_digest=self.execution.digest(standing.policy_file.read_bytes()))
        relative = (f"docs/agent/delegated-write-executions/"
                    f"{record['work_reference']['issue_number']}-fixture.json")
        record_path = standing.repo / relative
        record_path.parent.mkdir(parents=True, exist_ok=True)
        record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        head = standing.commit_all("standing acceptance record")
        prefix = standing.repo / "scripts"
        for name in ("native_review_inputs.py", "native_review_execution.py",
                     "process_runtime.py", "parent_authority.py"):
            destination = prefix / "project_workflow" / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "scripts/project_workflow" / name, destination)
        self.install_runner_standin(prefix / "run-sandboxed-plan-worker.py")
        standing.register_control()
        state_path = str(standing.base / "standing.state")
        standing.standing_init("standing.state", "standing-run-1", relative, head)
        worktree = standing.base / "candidate-worktree"
        self.command(["git", "worktree", "add", str(worktree), head], standing.repo)
        product = worktree / "product/example.py"
        product.parent.mkdir(parents=True)
        product.write_text("VALUE = 2\n")
        self.command(["git", "add", "product/example.py"], worktree)
        diff = subprocess.run(
            ["git", "diff", "--binary", "--full-index", head, "--", "product/example.py"],
            cwd=worktree, check=True, capture_output=True).stdout
        candidate_digest = self.execution.digest(diff)
        serial = 0

        def record_event(kind, evidence):
            nonlocal serial
            serial += 1
            return standing.cli("standing-record", state_path, "--run-id", "standing-run-1",
                                "--event-id", f"event-{serial}", "--event-type", kind,
                                "--evidence-file",
                                standing.evidence_file(f"standing-evidence-{serial}", evidence))

        record_event("delegated_attempt_reserved",
                     {"attempt_id": "attempt-1", "kind": "initial", "basis_digest": ""})
        record_event("delegated_attempt_started", {"attempt_id": "attempt-1"})
        record_event("delegated_worker_finished",
                     {"attempt_id": "attempt-1",
                      "completion_digest": self.execution.digest("completion")})
        record_event("candidate_received",
                     {"attempt_id": "attempt-1", "paths": ["product/example.py"],
                      "diff_digest": candidate_digest,
                      "result_state_digest": self.execution.digest("result")})
        return standing, state_path, worktree, candidate_digest

    def test_standing_prepare_packet_binds_the_standing_candidate(self):
        standing, state_path, worktree, candidate_digest = self.standing_fixture()
        session_digest = self.execution.digest("standing-prepare-offline-session")
        result = self.command(
            [sys.executable, "-I", "-B", self.test_entry, "prepare-native-review",
             "--plan-execution-state", state_path, "--orchestration-run-id", "standing-run-1",
             "--reviewer-session-digest", session_digest,
             "--candidate-worktree", str(worktree)],
            standing.repo, check=False)
        self.assertEqual(0, result.returncode, result.stderr)
        prompt = result.stdout
        start_right = self.execution.STATE_MODULE.standing_start_right_id(
            "issue-999-fixture", self.execution.digest("task-revision-issue-999-fixture"))
        self.assertIn(f"start right: {start_right}", prompt)
        packet = json.loads(prompt.splitlines()[-1])
        self.assertEqual(packet, {"run_id": "standing-run-1",
                                  "attempt_id": "attempt-1",
                                  "candidate_diff_digest": candidate_digest,
                                  "reviewer_session_digest": session_digest})
        # The packet is exactly the packet the controller's standing
        # review receipt validates against the folded state.
        state = json.loads(Path(state_path).read_text())
        receipt = {"schema_version": 1, **packet,
                   "packet_digest": self.execution.canonical_digest(packet),
                   "inheritance_evidence_digest": self.execution.digest("inheritance"),
                   "inherited_turns": 0}
        validated = self.execution.STATE_MODULE.validate_standing_review_receipt(receipt, state)
        self.assertEqual(validated["candidate_diff_digest"], candidate_digest)

    def test_standing_dispatch_and_collect_admit_parent_review(self):
        standing, state_path, worktree, candidate_digest = self.standing_dispatch_fixture()
        inventory = load_module(ROOT / "scripts/project_workflow/copier_inventory.py",
                                "native_standing_fixture_inventory")
        for relative in inventory.SOURCE_REQUIRED:
            if relative == "docs/agent/delegation-policy.json":
                continue  # The fixture's own adopted policy is already in place.
            if relative.startswith(("scripts/", "docs/agent/")):
                destination = standing.repo / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, destination)
        for relative in ("scripts/check-external-service-policy.py",
                         "template/.project-agent-workflow/scripts/check-external-service-policy.py",
                         "docs/agent/external-services.yaml",
                         ".codex/hooks/agent_log_event.py",
                         ".project-agent-workflow/hooks/agent_log_event.py",
                         "template/.project-agent-workflow/scripts/import-codex-transcript.py"):
            destination = standing.repo / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, destination)
        session = "trial-dispatch-offline-session"
        (standing.repo / "trial-app-server.py").write_text(TRIAL_APP_SERVER_PEER)
        python = shlex.quote(str(Path(sys.executable).resolve()))
        for entry, script in (("app-server", "trial-app-server.py"),):
            target = shlex.quote(str(standing.repo / script))
            (standing.repo / entry).write_text(f'exec {python} -I -S -B {target} "$@"\n')
        selected = shutil.which("bash", path=os.defpath)
        if selected is None:
            self.skipTest("The offline native CLI fixture requires an existing Bash ELF")
        binary = Path(selected).resolve()
        with binary.open("rb") as stream:
            if stream.read(4) != b"\x7fELF":
                self.skipTest("The native executable boundary requires an existing ELF")
            stream.seek(0)
            binary_digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        account = standing.base / "synthetic-standing-account"
        account.mkdir(mode=0o700)
        environment = dict(os.environ)
        environment.update(HOME=pwd.getpwuid(os.getuid()).pw_dir, CODEX_HOME=str(account))
        destination = standing.base / "synthetic-standing-effect"
        result = self.command(
            [sys.executable, "-I", "-B", self.test_entry, "dispatch-native-review",
             "--purpose", "review", "--plan-execution-state", state_path,
             "--orchestration-run-id", "standing-run-1", "--native-run-id", "standing-native-run",
             "--native-executable", binary, "--native-executable-digest", binary_digest,
             "--native-account-home", account, "--evidence-directory", destination,
             "--provider-configured", "--task-authorized",
             "--trial-candidate-worktree", str(worktree)],
            standing.repo, env=environment, check=False, timeout=60)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        process = json.loads((destination / "process.json").read_text())
        self.assertEqual("completed", process["outcome"])
        self.assertEqual(session, process["standing"]["reviewer_session_id"])
        self.assertEqual(candidate_digest, process["standing"]["candidate_diff_digest"])
        start_right = self.execution.STATE_MODULE.standing_start_right_id(
            "issue-999-fixture", self.execution.digest("task-revision-issue-999-fixture"))
        self.assertEqual(start_right, process["standing"]["start_right_id"])
        collected = self.command(
            [sys.executable, "-I", "-B", self.test_entry, "collect-native-review",
             "--evidence-directory", destination, "--event-id", "event-review"],
            standing.repo, check=False, timeout=60)
        self.assertEqual(0, collected.returncode, collected.stdout + collected.stderr)
        summary = json.loads(collected.stdout)
        self.assertFalse(summary["receipt_admitted"])
        receipt = json.loads((destination / "receipt.json").read_text())
        self.assertEqual(1, receipt["schema_version"])
        self.assertEqual(self.execution.digest(session), receipt["reviewer_session_digest"])
        self.assertNotIn("approval_id", receipt)
        command = summary["parent_command"]
        completed = subprocess.run(command, cwd=standing.repo, capture_output=True, text=True,
                                   env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
                                        "PYTHONPYCACHEPREFIX": os.devnull})
        self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)
        stored = json.loads(Path(state_path).read_text())
        self.assertIsNotNone(stored["current_work"]["review"])
        self.assertEqual([], stored["current_work"]["review"]["evidence"]["finding_severities"])

    def standing_diagnosis_hold_fixture(self):
        """One standing execution whose candidate failed validation
        with a content failure after a recorded parent review, so its
        diagnosis hold is latched and a diagnosis review is the only
        review left, mirroring the trial fixture."""
        standing, state_path, worktree, candidate_digest = self.standing_dispatch_fixture()
        receipt_path, manifest_path, review_evidence = standing.standing_review_artifacts(
            "standing-run-1", "attempt-1", candidate_digest)
        standing.cli("standing-record", state_path, "--run-id", "standing-run-1",
                     "--event-id", "event-review", "--event-type", "parent_review",
                     "--evidence-file",
                     standing.evidence_file("standing-evidence-review", review_evidence),
                     "--review-receipt", receipt_path,
                     "--review-resource-manifest", manifest_path)
        commands = [{"command": "focused-check", "exit_code": 0,
                     "output_digest": self.execution.digest("focused-check")},
                    {"command": "authoritative-check", "exit_code": 1,
                     "output_digest": self.execution.digest("authoritative-check")}]
        handoff_evidence = {"handoff_id": "handoff-1", "runner": "vps-fixture",
                            "diff_digest": candidate_digest,
                            "base_head": json.loads(Path(state_path).read_text())["source_head"],
                            "preflight_passed": True, "commands": commands,
                            "failure_classification": "content",
                            "attestation_digest": self.execution.digest("attestation")}
        attestation = standing.standing_handoff_attestation("standing-run-1", handoff_evidence)
        standing.cli("standing-record", state_path, "--run-id", "standing-run-1",
                     "--event-id", "event-handoff", "--event-type", "validation_handoff_recorded",
                     "--evidence-file",
                     standing.evidence_file("standing-evidence-handoff", handoff_evidence),
                     "--handoff-attestation", attestation)
        stored = json.loads(Path(state_path).read_text())
        self.assertTrue(stored["current_work"]["diagnosis_hold"])
        return standing, state_path, worktree, candidate_digest, review_evidence

    def dispatch_standing(self, standing, state_path, worktree, purpose, destination,
                          native_run_id, binary, binary_digest, account, environment):
        return self.command(
            [sys.executable, "-I", "-B", self.test_entry, "dispatch-native-review",
             "--purpose", purpose, "--plan-execution-state", state_path,
             "--orchestration-run-id", "standing-run-1", "--native-run-id", native_run_id,
             "--native-executable", binary, "--native-executable-digest", binary_digest,
             "--native-account-home", account, "--evidence-directory", destination,
             "--provider-configured", "--task-authorized",
             "--trial-candidate-worktree", str(worktree)],
            standing.repo, env=environment, check=False, timeout=60)

    def test_standing_diagnosis_dispatch_and_collect_produce_failure_diagnosis_inputs(self):
        standing, state_path, worktree, candidate_digest, _ = self.standing_diagnosis_hold_fixture()
        binary, binary_digest, account, environment, session = \
            self.install_trial_dispatch_peers(standing)
        destination = standing.base / "synthetic-standing-diagnosis-effect"
        result = self.dispatch_standing(standing, state_path, worktree, "diagnosis", destination,
                                        "standing-diagnosis-native-run", binary, binary_digest,
                                        account, environment)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        process = json.loads((destination / "process.json").read_text())
        self.assertEqual("completed", process["outcome"])
        self.assertEqual("diagnosis", process["purpose"])
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(
            stored["current_work"]["validation_handoff"]["event_digest"],
            process["standing"]["diagnosis"]["failed_handoff_digest"])
        self.assertEqual(
            stored["current_work"]["review"]["evidence"]["receipt_digest"],
            process["standing"]["diagnosis"]["basis_receipt_digest"])
        collected = self.command(
            [sys.executable, "-I", "-B", self.test_entry, "collect-native-review",
             "--evidence-directory", destination, "--event-id", "event-diagnosis"],
            standing.repo, check=False, timeout=60)
        self.assertEqual(0, collected.returncode, collected.stdout + collected.stderr)
        summary = json.loads(collected.stdout)
        self.assertEqual("diagnosis", summary["purpose"])
        self.assertFalse(summary["receipt_admitted"])
        command = summary["parent_command"]
        self.assertIn("standing-record", command)
        self.assertIn("failure_diagnosis", command)
        receipt = json.loads((destination / "receipt.json").read_text())
        self.assertEqual(1, receipt["schema_version"])
        self.assertEqual(self.execution.digest(session), receipt["reviewer_session_digest"])
        # The collected receipt's packet carries the diagnosis
        # binding the dispatch record saved.
        self.assertEqual("diagnosis", receipt["purpose"])
        self.assertEqual(process["standing"]["diagnosis"]["failed_handoff_digest"],
                         receipt["failed_handoff_digest"])
        self.assertEqual(process["standing"]["diagnosis"]["basis_receipt_digest"],
                         receipt["basis_receipt_digest"])
        evidence = json.loads((destination / "standing-diagnosis-evidence.json").read_text())
        # The diagnosis evidence file carries only the event fields
        # collection can fill, exactly as for a trial: the manifest
        # digest and the finding severities collection confirmed
        # travel in a separate collection file that is never recorded
        # as event evidence.
        self.assertEqual({"handoff_digest", "receipt_digest", "basis_receipt_digest"},
                         set(evidence))
        self.assertEqual(process["standing"]["diagnosis"]["failed_handoff_digest"],
                         evidence["handoff_digest"])
        self.assertEqual(process["standing"]["diagnosis"]["basis_receipt_digest"],
                         evidence["basis_receipt_digest"])
        self.assertEqual(self.execution.canonical_digest(receipt), evidence["receipt_digest"])
        collection = json.loads((destination / "standing-diagnosis-collection.json").read_text())
        self.assertEqual({"manifest_digest", "finding_severities"}, set(collection))
        manifest = process["manifest_path"]
        self.assertEqual(
            self.execution.STATE_MODULE.review_route_manifest_digest(Path(manifest)),
            collection["manifest_digest"])
        self.assertEqual([], collection["finding_severities"])
        # The parent completes the very evidence file collection
        # wrote, adding the remaining event fields, and records the
        # diagnosis from it: an inconclusive result is recorded and
        # the hold stays latched, so a further diagnosis remains
        # possible.
        evidence["reproduction_digest"] = self.execution.digest("reproduction")
        evidence["diagnosis_result"] = "inconclusive"
        evidence["classification"] = "none"
        evidence["invariant_affected"] = False
        evidence_path = destination / "standing-diagnosis-evidence.json"
        evidence_path.write_text(json.dumps(evidence, sort_keys=True) + "\n")
        standing.cli("standing-record", state_path, "--run-id", "standing-run-1",
                     "--event-id", "event-diagnosis", "--event-type", "failure_diagnosis",
                     "--evidence-file", str(evidence_path),
                     "--review-receipt", str(destination / "receipt.json"),
                     "--review-resource-manifest", manifest)
        stored = json.loads(Path(state_path).read_text())
        self.assertIsNotNone(stored["current_work"]["diagnosis"])
        self.assertTrue(stored["current_work"]["diagnosis_hold"])
        self.assertIsNone(stored["current_work"]["diagnosis_outcome"])

    def test_trial_dispatch_and_collect_admit_parent_review(self):
        trial, state_path, worktree, candidate_digest = self.trial_fixture()
        inventory = load_module(ROOT / "scripts/project_workflow/copier_inventory.py",
                                "native_trial_fixture_inventory")
        for relative in inventory.SOURCE_REQUIRED:
            if relative == "docs/agent/delegation-policy.json":
                continue  # The fixture's own adopted policy is already in place.
            if relative.startswith(("scripts/", "docs/agent/")):
                destination = trial.repo / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, destination)
        for relative in ("scripts/check-external-service-policy.py",
                         "template/.project-agent-workflow/scripts/check-external-service-policy.py",
                         "docs/agent/external-services.yaml",
                         ".codex/hooks/agent_log_event.py",
                         ".project-agent-workflow/hooks/agent_log_event.py",
                         "template/.project-agent-workflow/scripts/import-codex-transcript.py"):
            destination = trial.repo / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, destination)
        session = "trial-dispatch-offline-session"
        (trial.repo / "trial-app-server.py").write_text(TRIAL_APP_SERVER_PEER)
        python = shlex.quote(str(Path(sys.executable).resolve()))
        for entry, script in (("app-server", "trial-app-server.py"),):
            target = shlex.quote(str(trial.repo / script))
            (trial.repo / entry).write_text(f'exec {python} -I -S -B {target} "$@"\n')
        selected = shutil.which("bash", path=os.defpath)
        if selected is None:
            self.skipTest("The offline native CLI fixture requires an existing Bash ELF")
        binary = Path(selected).resolve()
        with binary.open("rb") as stream:
            if stream.read(4) != b"\x7fELF":
                self.skipTest("The native executable boundary requires an existing ELF")
            stream.seek(0)
            binary_digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        account = trial.base / "synthetic-trial-account"
        account.mkdir(mode=0o700)
        environment = dict(os.environ)
        environment.update(HOME=pwd.getpwuid(os.getuid()).pw_dir, CODEX_HOME=str(account))
        destination = trial.base / "synthetic-trial-effect"
        result = self.command(
            [sys.executable, "-I", "-B", self.test_entry, "dispatch-native-review",
             "--purpose", "review", "--plan-execution-state", state_path,
             "--orchestration-run-id", "trial-run-1", "--native-run-id", "trial-native-run",
             "--native-executable", binary, "--native-executable-digest", binary_digest,
             "--native-account-home", account, "--evidence-directory", destination,
             "--provider-configured", "--task-authorized",
             "--trial-candidate-worktree", str(worktree)],
            trial.repo, env=environment, check=False, timeout=60)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        process = json.loads((destination / "process.json").read_text())
        self.assertEqual("completed", process["outcome"])
        self.assertEqual(session, process["trial"]["reviewer_session_id"])
        self.assertEqual(candidate_digest, process["trial"]["candidate_diff_digest"])
        collected = self.command(
            [sys.executable, "-I", "-B", self.test_entry, "collect-native-review",
             "--evidence-directory", destination, "--event-id", "event-review"],
            trial.repo, check=False, timeout=60)
        self.assertEqual(0, collected.returncode, collected.stdout + collected.stderr)
        summary = json.loads(collected.stdout)
        self.assertFalse(summary["receipt_admitted"])
        receipt = json.loads((destination / "receipt.json").read_text())
        self.assertEqual(1, receipt["schema_version"])
        self.assertEqual(self.execution.digest(session), receipt["reviewer_session_digest"])
        command = summary["parent_command"]
        completed = subprocess.run(command, cwd=trial.repo, capture_output=True, text=True,
                                   env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
                                        "PYTHONPYCACHEPREFIX": os.devnull})
        self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)
        stored = json.loads(Path(state_path).read_text())
        self.assertIsNotNone(stored["current_work"]["review"])
        self.assertEqual([], stored["current_work"]["review"]["evidence"]["finding_severities"])

    def diagnosis_hold_fixture(self):
        """One trial whose candidate failed validation with a content
        failure after a recorded parent review, so its diagnosis hold
        is latched and a diagnosis review is the only review left."""
        trial, state_path, worktree, candidate_digest = self.trial_fixture()
        receipt_path, manifest_path, review_evidence = trial.trial_review_artifacts(
            "trial-run-1", "trial-approval-1", "attempt-1", candidate_digest)
        trial.cli("trial-record", state_path, "--run-id", "trial-run-1",
                  "--event-id", "event-review", "--event-type", "parent_review",
                  "--evidence-file", trial.evidence_file("evidence-review", review_evidence),
                  "--review-receipt", receipt_path,
                  "--review-resource-manifest", manifest_path)
        commands = [{"command": "focused-check", "exit_code": 0,
                     "output_digest": self.execution.digest("focused-check")},
                    {"command": "authoritative-check", "exit_code": 1,
                     "output_digest": self.execution.digest("authoritative-check")}]
        handoff_evidence = {"handoff_id": "handoff-1", "runner": "vps-fixture",
                            "diff_digest": candidate_digest,
                            "base_head": json.loads(Path(state_path).read_text())["source_head"],
                            "preflight_passed": True, "commands": commands,
                            "failure_classification": "content",
                            "attestation_digest": self.execution.digest("attestation")}
        attestation = trial.trial_handoff_attestation(
            "trial-run-1", "trial-approval-1", handoff_evidence)
        trial.cli("trial-record", state_path, "--run-id", "trial-run-1",
                  "--event-id", "event-handoff", "--event-type", "validation_handoff_recorded",
                  "--evidence-file", trial.evidence_file("evidence-handoff", handoff_evidence),
                  "--handoff-attestation", attestation)
        stored = json.loads(Path(state_path).read_text())
        self.assertTrue(stored["current_work"]["diagnosis_hold"])
        return trial, state_path, worktree, candidate_digest, review_evidence

    def install_trial_dispatch_peers(self, trial):
        inventory = load_module(ROOT / "scripts/project_workflow/copier_inventory.py",
                                "native_trial_diagnosis_inventory")
        for relative in inventory.SOURCE_REQUIRED:
            if relative == "docs/agent/delegation-policy.json":
                continue  # The fixture's own adopted policy is already in place.
            if relative.startswith(("scripts/", "docs/agent/")):
                destination = trial.repo / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, destination)
        for relative in ("scripts/check-external-service-policy.py",
                         "template/.project-agent-workflow/scripts/check-external-service-policy.py",
                         "docs/agent/external-services.yaml",
                         ".codex/hooks/agent_log_event.py",
                         ".project-agent-workflow/hooks/agent_log_event.py",
                         "template/.project-agent-workflow/scripts/import-codex-transcript.py"):
            destination = trial.repo / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, destination)
        session = "trial-dispatch-offline-session"
        (trial.repo / "trial-app-server.py").write_text(TRIAL_APP_SERVER_PEER)
        python = shlex.quote(str(Path(sys.executable).resolve()))
        for entry, script in (("app-server", "trial-app-server.py"),):
            target = shlex.quote(str(trial.repo / script))
            (trial.repo / entry).write_text(f'exec {python} -I -S -B {target} "$@"\n')
        selected = shutil.which("bash", path=os.defpath)
        if selected is None:
            self.skipTest("The offline native CLI fixture requires an existing Bash ELF")
        binary = Path(selected).resolve()
        with binary.open("rb") as stream:
            if stream.read(4) != b"\x7fELF":
                self.skipTest("The native executable boundary requires an existing ELF")
            stream.seek(0)
            binary_digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        account = trial.base / "synthetic-trial-account"
        account.mkdir(mode=0o700)
        environment = dict(os.environ)
        environment.update(HOME=pwd.getpwuid(os.getuid()).pw_dir, CODEX_HOME=str(account))
        return binary, binary_digest, account, environment, session

    def dispatch_trial(self, trial, state_path, worktree, purpose, destination,
                       native_run_id, binary, binary_digest, account, environment):
        return self.command(
            [sys.executable, "-I", "-B", self.test_entry, "dispatch-native-review",
             "--purpose", purpose, "--plan-execution-state", state_path,
             "--orchestration-run-id", "trial-run-1", "--native-run-id", native_run_id,
             "--native-executable", binary, "--native-executable-digest", binary_digest,
             "--native-account-home", account, "--evidence-directory", destination,
             "--provider-configured", "--task-authorized",
             "--trial-candidate-worktree", str(worktree)],
            trial.repo, env=environment, check=False, timeout=60)

    def test_trial_prepare_diagnosis_passes_only_under_the_diagnosis_hold(self):
        trial, state_path, worktree, _, _ = self.diagnosis_hold_fixture()
        session_digest = self.execution.digest("trial-diagnosis-offline-session")
        stored = json.loads(Path(state_path).read_text())
        handoff_digest = stored["current_work"]["validation_handoff"]["event_digest"]
        result = self.prepare_trial(trial, state_path, worktree, session_digest,
                                    "--purpose", "diagnosis")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("Failed validation handoff event: " + handoff_digest, result.stdout)
        self.assertIn("Failure classification: content", result.stdout)
        packet = json.loads(result.stdout.splitlines()[-1])
        self.assertEqual(session_digest, packet["reviewer_session_digest"])
        # The diagnosis packet itself binds the diagnosis purpose,
        # the failed handoff and the basis receipt (the recorded
        # parent review's receipt here), so the packet digest the
        # receipt and the manifest observation carry covers the
        # binding.
        self.assertEqual("diagnosis", packet["purpose"])
        self.assertEqual(handoff_digest, packet["failed_handoff_digest"])
        self.assertEqual(
            stored["current_work"]["review"]["evidence"]["receipt_digest"],
            packet["basis_receipt_digest"])
        # The parent review purpose stays refused while the hold is
        # latched, and a diagnosis is refused before any hold exists.
        refused = self.prepare_trial(trial, state_path, worktree, session_digest)
        self.assertNotEqual(0, refused.returncode)
        trial, state_path, worktree, _ = self.trial_fixture()
        refused = self.prepare_trial(trial, state_path, worktree, session_digest,
                                     "--purpose", "diagnosis")
        self.assertNotEqual(0, refused.returncode)

    def test_trial_diagnosis_dispatch_and_collect_produce_failure_diagnosis_inputs(self):
        trial, state_path, worktree, candidate_digest, _ = self.diagnosis_hold_fixture()
        binary, binary_digest, account, environment, session = \
            self.install_trial_dispatch_peers(trial)
        destination = trial.base / "synthetic-trial-diagnosis-effect"
        result = self.dispatch_trial(trial, state_path, worktree, "diagnosis", destination,
                                     "trial-diagnosis-native-run", binary, binary_digest,
                                     account, environment)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        process = json.loads((destination / "process.json").read_text())
        self.assertEqual("completed", process["outcome"])
        self.assertEqual("diagnosis", process["purpose"])
        stored = json.loads(Path(state_path).read_text())
        self.assertEqual(
            stored["current_work"]["validation_handoff"]["event_digest"],
            process["trial"]["diagnosis"]["failed_handoff_digest"])
        self.assertEqual(
            stored["current_work"]["review"]["evidence"]["receipt_digest"],
            process["trial"]["diagnosis"]["basis_receipt_digest"])
        collected = self.command(
            [sys.executable, "-I", "-B", self.test_entry, "collect-native-review",
             "--evidence-directory", destination, "--event-id", "event-diagnosis"],
            trial.repo, check=False, timeout=60)
        self.assertEqual(0, collected.returncode, collected.stdout + collected.stderr)
        summary = json.loads(collected.stdout)
        self.assertEqual("diagnosis", summary["purpose"])
        self.assertFalse(summary["receipt_admitted"])
        command = summary["parent_command"]
        self.assertIn("failure_diagnosis", command)
        receipt = json.loads((destination / "receipt.json").read_text())
        self.assertEqual(1, receipt["schema_version"])
        self.assertEqual(self.execution.digest(session), receipt["reviewer_session_digest"])
        # The collected receipt's packet carries the diagnosis
        # binding the dispatch record saved.
        self.assertEqual("diagnosis", receipt["purpose"])
        self.assertEqual(process["trial"]["diagnosis"]["failed_handoff_digest"],
                         receipt["failed_handoff_digest"])
        self.assertEqual(process["trial"]["diagnosis"]["basis_receipt_digest"],
                         receipt["basis_receipt_digest"])
        evidence = json.loads((destination / "trial-diagnosis-evidence.json").read_text())
        # The diagnosis evidence file carries only the event fields
        # collection can fill: the failure_diagnosis event evidence is
        # exact-shaped, so the manifest digest and the finding
        # severities collection confirmed travel in a separate
        # collection file that is never recorded as event evidence.
        self.assertEqual({"handoff_digest", "receipt_digest", "basis_receipt_digest"},
                         set(evidence))
        self.assertEqual(process["trial"]["diagnosis"]["failed_handoff_digest"],
                         evidence["handoff_digest"])
        self.assertEqual(process["trial"]["diagnosis"]["basis_receipt_digest"],
                         evidence["basis_receipt_digest"])
        self.assertEqual(self.execution.canonical_digest(receipt), evidence["receipt_digest"])
        collection = json.loads((destination / "trial-diagnosis-collection.json").read_text())
        self.assertEqual({"manifest_digest", "finding_severities"}, set(collection))
        manifest = process["manifest_path"]
        self.assertEqual(
            self.execution.STATE_MODULE.review_route_manifest_digest(Path(manifest)),
            collection["manifest_digest"])
        self.assertEqual([], collection["finding_severities"])
        # The parent completes the very evidence file collection
        # wrote, adding the remaining event fields, and records the
        # diagnosis from it: an inconclusive result is recorded and
        # the hold stays latched, so a further diagnosis remains
        # possible.
        evidence["reproduction_digest"] = self.execution.digest("reproduction")
        evidence["diagnosis_result"] = "inconclusive"
        evidence["classification"] = "none"
        evidence["invariant_affected"] = False
        evidence_path = destination / "trial-diagnosis-evidence.json"
        evidence_path.write_text(json.dumps(evidence, sort_keys=True) + "\n")
        trial.cli("trial-record", state_path, "--run-id", "trial-run-1",
                  "--event-id", "event-diagnosis", "--event-type", "failure_diagnosis",
                  "--evidence-file", str(evidence_path),
                  "--review-receipt", str(destination / "receipt.json"),
                  "--review-resource-manifest", manifest)
        stored = json.loads(Path(state_path).read_text())
        self.assertIsNotNone(stored["current_work"]["diagnosis"])
        self.assertTrue(stored["current_work"]["diagnosis_hold"])
        self.assertIsNone(stored["current_work"]["diagnosis_outcome"])

    def test_trial_diagnosis_dispatch_claim_chains_on_the_basis_receipt(self):
        reader = load_module(ROOT / "scripts/project_workflow/parent_authority.py",
                             "trial_diagnosis_claim_reader")
        controller = load_module(ROOT / "scripts/execution-state-core.py",
                                 "trial_diagnosis_claim_control")
        # Distribution freeze (Issue #288): as in the trial dispatch claim
        # test above, this runs on the root side only.
        for generated in (False,):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated)
                module = self.effect_module(generated)
                state = fixture.snapshot()
                candidate = "sha256:" + "c" * 64
                handoff = "sha256:" + "e" * 64
                basis = "sha256:" + "f" * 64

                def packet(session):
                    return {"run_id": fixture.run_id, "approval_id": "trial-approval-fixture",
                            "attempt_id": "attempt-1", "candidate_diff_digest": candidate,
                            "reviewer_session_digest": session}

                def record(session, number, purpose="diagnosis", link_basis=basis):
                    trial = {"approval_id": "trial-approval-fixture",
                             "attempt_id": "attempt-1", "candidate_diff_digest": candidate}
                    if purpose == "diagnosis":
                        trial["diagnosis"] = {"failed_handoff_digest": handoff,
                                              "basis_receipt_digest": link_basis}
                    return {"repository_root": str(fixture.repo),
                            "state_path": str(fixture.state),
                            "run_id": fixture.run_id, "purpose": purpose,
                            "packet": packet(session),
                            "packet_digest": controller.canonical_digest(packet(session)),
                            "request_digest": controller.digest(b"request"),
                            "preparation_digest": controller.digest(b"prepared"),
                            "runtime": {"fixture": "no process"},
                            "native_run_id": "trial-diagnosis-" + str(number),
                            "trial": trial}

                first = fixture.base / "trial-diagnosis-effect-1"
                first.mkdir(mode=0o700)
                path, _, _ = module._claim_dispatch(
                    reader, controller, state, record("sha256:" + "a" * 64, 1), first)
                original = path.read_bytes()
                # A second diagnosis dispatch for the same failure and
                # the same basis meets the standing claim even though
                # its fresh session changes the packet digest.
                second = fixture.base / "trial-diagnosis-effect-2"
                second.mkdir(mode=0o700)
                with self.assertRaises(FileExistsError):
                    module._claim_dispatch(
                        reader, controller, state, record("sha256:" + "b" * 64, 2), second)
                self.assertEqual(original, path.read_bytes())
                # A parent review of the same candidate is a different
                # effect, and a diagnosis chained from a new basis (a
                # recorded diagnosis) is a different claim as well.
                third = fixture.base / "trial-diagnosis-effect-3"
                third.mkdir(mode=0o700)
                review_path, _, _ = module._claim_dispatch(
                    reader, controller, state,
                    record("sha256:" + "b" * 64, 3, purpose="review"), third)
                self.assertNotEqual(path, review_path)
                fourth = fixture.base / "trial-diagnosis-effect-4"
                fourth.mkdir(mode=0o700)
                next_path, _, _ = module._claim_dispatch(
                    reader, controller, state,
                    record("sha256:" + "b" * 64, 4, link_basis="sha256:" + "d" * 64), fourth)
                self.assertNotEqual(path, next_path)

    def test_trial_diagnosis_collect_refuses_a_recorded_receipt(self):
        parent_receipt = "sha256:" + "a" * 64
        diagnosis_receipt = "sha256:" + "b" * 64
        earlier_receipt = "sha256:" + "d" * 64

        def state_with(review=None, diagnosis=None, prior=()):
            def slot(digest):
                return None if digest is None else {"evidence": {"receipt_digest": digest}}
            diagnosis_slot = slot(diagnosis)
            if diagnosis_slot is not None and prior:
                diagnosis_slot["prior_receipt_digests"] = list(prior)
            return {"current_work": {"review": slot(review), "diagnosis": diagnosis_slot}}

        # Distribution freeze (Issue #288): the fresh-diagnosis-receipt
        # check exists only in the root module, so this runs there only.
        for generated in (False,):
            with self.subTest(generated=generated):
                module = self.effect_module(generated)
                # The pre-failure parent review's receipt is refused,
                # and so is an earlier diagnosis's receipt, while a
                # fresh receipt passes the same check collection runs.
                with self.assertRaises(module.ExecutionError):
                    module.require_fresh_trial_diagnosis_receipt(
                        state_with(review=parent_receipt), parent_receipt)
                with self.assertRaises(module.ExecutionError):
                    module.require_fresh_trial_diagnosis_receipt(
                        state_with(review=parent_receipt, diagnosis=diagnosis_receipt),
                        diagnosis_receipt)
                module.require_fresh_trial_diagnosis_receipt(
                    state_with(review=parent_receipt, diagnosis=diagnosis_receipt),
                    "sha256:" + "c" * 64)
                # A receipt consumed by an earlier diagnosis than the
                # latest one is refused as well: the diagnosis
                # reference accumulates every consumed receipt for the
                # candidate, and the check covers the whole set.
                with self.assertRaises(module.ExecutionError):
                    module.require_fresh_trial_diagnosis_receipt(
                        state_with(review=parent_receipt, diagnosis=diagnosis_receipt,
                                   prior=[earlier_receipt]),
                        earlier_receipt)
                module.require_fresh_trial_diagnosis_receipt(
                    state_with(review=parent_receipt, diagnosis=diagnosis_receipt,
                               prior=[earlier_receipt]),
                    "sha256:" + "c" * 64)

    def test_standing_diagnosis_collect_refuses_a_recorded_receipt(self):
        parent_receipt = "sha256:" + "a" * 64
        diagnosis_receipt = "sha256:" + "b" * 64
        earlier_receipt = "sha256:" + "d" * 64

        def state_with(review=None, diagnosis=None, prior=()):
            def slot(digest):
                return None if digest is None else {"evidence": {"receipt_digest": digest}}
            diagnosis_slot = slot(diagnosis)
            if diagnosis_slot is not None and prior:
                diagnosis_slot["prior_receipt_digests"] = list(prior)
            return {"current_work": {"review": slot(review), "diagnosis": diagnosis_slot}}

        # Distribution freeze (Issue #288): the fresh-diagnosis-receipt
        # check exists only in the root module, so this runs there only,
        # exactly as the trial case does.
        for generated in (False,):
            with self.subTest(generated=generated):
                module = self.effect_module(generated)
                with self.assertRaises(module.ExecutionError):
                    module.require_fresh_standing_diagnosis_receipt(
                        state_with(review=parent_receipt), parent_receipt)
                with self.assertRaises(module.ExecutionError):
                    module.require_fresh_standing_diagnosis_receipt(
                        state_with(review=parent_receipt, diagnosis=diagnosis_receipt),
                        diagnosis_receipt)
                module.require_fresh_standing_diagnosis_receipt(
                    state_with(review=parent_receipt, diagnosis=diagnosis_receipt),
                    "sha256:" + "c" * 64)
                with self.assertRaises(module.ExecutionError):
                    module.require_fresh_standing_diagnosis_receipt(
                        state_with(review=parent_receipt, diagnosis=diagnosis_receipt,
                                   prior=[earlier_receipt]),
                        earlier_receipt)
                module.require_fresh_standing_diagnosis_receipt(
                    state_with(review=parent_receipt, diagnosis=diagnosis_receipt,
                               prior=[earlier_receipt]),
                    "sha256:" + "c" * 64)

    def test_missing_registry_lock_is_refused_not_recreated(self):
        fixture, runner, _ = self.fixture()
        fixture.reserve_review()
        lock = fixture.f.registry.with_name(fixture.f.registry.name + ".lock")
        lock.unlink()
        before = self.snapshot(fixture)
        self.assert_preparation_refused(fixture, runner)
        self.assertFalse(lock.exists())
        self.assertEqual(self.snapshot(fixture), before)

    def test_current_unadopted_policy_cannot_reuse_an_old_valid_execution(self):
        fixture, runner, _ = self.fixture()
        fixture.reserve_review()
        policy = json.loads(fixture.policy_file.read_text())
        policy["controller_adoption_commit"] = None
        fixture.policy_file.write_text(json.dumps(policy))
        self.command(["git", "add", "docs/agent/delegation-policy.json"], fixture.repo)
        self.command(["git", "commit", "-qm", "Withdraw fixture operational adoption"], fixture.repo)
        before = self.snapshot(fixture)
        self.assert_preparation_refused(fixture, runner)
        self.assertEqual(self.snapshot(fixture), before)

    def test_missing_reservation_and_foreign_identities_cannot_produce_a_packet(self):
        fixture, runner, _ = self.fixture()
        before = self.snapshot(fixture)
        self.assert_preparation_refused(fixture, runner)
        self.assertEqual(self.snapshot(fixture), before)
        fixture.reserve_review()
        foreign_lifecycle = fixture.file("foreign-lifecycle", {"foreign": True})
        for extra in (("--orchestration-run-id", "foreign-run"),
                      ("--lifecycle-state", foreign_lifecycle)):
            with self.subTest(extra=extra):
                before = self.snapshot(fixture)
                self.assert_preparation_refused(fixture, runner, *extra)
                self.assertEqual(self.snapshot(fixture), before)

    def test_changed_target_or_specification_cannot_reuse_current_reservation(self):
        for relative in ("allowed.txt", "AGENTS.md"):
            with self.subTest(changed=relative):
                fixture, runner, _ = self.fixture()
                fixture.reserve_review()
                (fixture.repo / relative).write_text("Changed exact review input\n")
                before = self.snapshot(fixture)
                self.assert_preparation_refused(fixture, runner)
                self.assertEqual(self.snapshot(fixture), before)

    def test_explicit_historical_output_is_not_current_after_evidence(self):
        fixture, runner, _ = self.fixture()
        fixture.record("focused_validation", fixture.capture("focused_validation"))
        (fixture.repo / "allowed.txt").write_text("Second actual product target\n")
        fixture.reserve_review()
        output = fixture.base / "empty-recorded-output"
        output.write_bytes(b"")
        output.chmod(0o600)
        before = self.snapshot(fixture)
        self.prepare_direct(fixture, runner, "--before-evidence", output)
        self.assert_preparation_refused(fixture, runner, "--after-evidence", output)
        self.assertEqual(self.snapshot(fixture), before)

    def test_explicit_current_output_composes_but_private_unbound_bytes_do_not(self):
        fixture, runner, _ = self.fixture()
        fixture.record("focused_validation", fixture.capture("focused_validation"))
        fixture.reserve_review()
        output = fixture.base / "recorded-output"
        output.write_bytes(b"")
        output.chmod(0o600)
        self.prepare_direct(fixture, runner, "--after-evidence", output)
        private = fixture.base / "private-output"
        private.write_text("ghp_" + "x" * 36 + " PRIVATE_EVIDENCE_SENTINEL")
        private.chmod(0o600)
        linked = fixture.base / "linked-output"
        linked.symlink_to(output)
        oversized = fixture.base / "oversized-output"
        with oversized.open("wb") as stream:
            stream.truncate(8 * 1024 * 1024 + 1)
        oversized.chmod(0o600)
        for extra in (("--after-evidence", private), ("--after-evidence", linked),
                      ("--after-evidence", oversized),
                      ("--after-evidence", output, "--after-evidence", output)):
            with self.subTest(extra=extra):
                before = self.snapshot(fixture)
                # Retired: the sentinel's absence from stderr (CLI channel).
                self.assert_preparation_refused(fixture, runner, *extra)
                self.assertEqual(self.snapshot(fixture), before)

    def test_configured_git_tools_are_refused_without_invoking_them(self):
        fixture, runner, _ = self.fixture(attributes=True)
        fixture.reserve_review()
        marker = fixture.base / "external-tool-effect"
        script = fixture.base / "external-tool.sh"
        script.write_text("#!/bin/sh\nprintf effect > " + str(marker) + "\n")
        script.chmod(0o700)
        for key in ("diff.external", "core.fsmonitor", "diff.review-input.textconv",
                    "diff.review-input.command", "filter.review-input.clean", "filter.review-input.process"):
            with self.subTest(key=key):
                self.command(["git", "config", key, script], fixture.repo)
                before = self.snapshot(fixture)
                self.assert_preparation_refused(fixture, runner)
                self.assertFalse(marker.exists())
                self.assertEqual(self.snapshot(fixture), before)
                self.command(["git", "config", "--unset", key], fixture.repo)

    def test_full_git_read_set_and_literal_attribute_drivers_cannot_execute_filters(self):
        cases = (("outside.txt", "review-input"), ("allowed.txt", "set"),
                 ("allowed.txt", "unset"), ("allowed.txt", "unspecified"))
        for path, driver in cases:
            with self.subTest(path=path, driver=driver):
                fixture, runner, _ = self.fixture(
                    attributes=True, attribute_path=path, attribute_driver=driver)
                fixture.reserve_review()
                marker = fixture.base / "forbidden-filter-effect"
                script = fixture.base / "filter.sh"
                script.write_text('#!/bin/sh\nprintf effect > "' + str(marker) + '"\ncat\n')
                script.chmod(0o700)
                self.command(["git", "config", f"filter.{driver}.clean", script], fixture.repo)
                if path != "allowed.txt":
                    (fixture.repo / path).write_text("Modified tracked product\n")
                before = self.snapshot(fixture)
                self.assert_preparation_refused(fixture, runner)
                self.assertFalse(marker.exists(), "refusal must precede every Git filter execution")
                self.assertEqual(self.snapshot(fixture), before)

    def test_nested_git_read_set_is_refused_before_its_fsmonitor_executes(self):
        fixture, runner, _ = self.fixture(nested=True)
        fixture.reserve_review()
        marker = fixture.base / "nested-monitor-effect"
        script = fixture.base / "nested-monitor.sh"
        script.write_text("#!/bin/sh\nprintf effect > " + str(marker) + "\n")
        script.chmod(0o700)
        self.command(["git", "config", "core.fsmonitor", script], fixture.repo / "vendor")
        before = self.snapshot(fixture)
        self.assert_preparation_refused(fixture, runner)
        self.assertFalse(marker.exists())
        self.assertEqual(self.snapshot(fixture), before)

    def test_optional_authoring_input_is_structural_not_authority_or_caller_prose(self):
        fixture, runner, original = self.fixture(declaration=True)
        fixture.reserve_review()
        before = self.snapshot(fixture)
        result = self.prepare_direct(fixture, runner, "--authoring-input", original)
        self.assertEqual(self.snapshot(fixture), before)
        self.assertNotIn("PRIVATE_AUTHORING_CLAIM_SENTINEL", result)
        self.assertIsNone(fixture.snapshot()["current_work"]["accepted"])
        report = json.loads(self.prepare_direct(
            fixture, runner, "--format", "json", "--authoring-input", original))
        prior = fixture.file("prior-authoring-metadata", report)
        # A caller's claim can change without changing any rendered contract.
        # It remains absent from the request, not promoted into observed proof.
        data = json.loads(original.read_text())
        data["witnesses"][0]["claim"] = "ANOTHER_UNPROVEN_CALLER_CLAIM"
        data["requirements"][0]["text"] = "UNBOUND_ORIGINAL_REQUIREMENT_SENTINEL"
        original.write_text(json.dumps(data))
        result = self.prepare_direct(fixture, runner, "--authoring-input", original)
        self.assertNotIn("ANOTHER_UNPROVEN_CALLER_CLAIM", result)
        self.assertNotIn("UNBOUND_ORIGINAL_REQUIREMENT_SENTINEL", result)
        result = self.prepare_direct(fixture, runner, "--format", "json", "--previous-inputs", prior,
                                     "--authoring-input", original)
        compared = json.loads(result)
        rows = {row["key"]: row for row in compared["comparison"]["references"]}
        self.assertEqual("changed", rows["original:authoring"]["status"])
        self.assertEqual("equal", rows["plan"]["status"])
        self.assertEqual("equal", rows["code:target"]["status"])
        self.assertNotIn("ANOTHER_UNPROVEN_CALLER_CLAIM", result)
        self.assertNotIn("UNBOUND_ORIGINAL_REQUIREMENT_SENTINEL", result)
        data["acceptance_items"][0]["text"] = "A different acceptance requirement."
        original.write_text(json.dumps(data))
        self.assert_preparation_refused(fixture, runner, "--authoring-input", original)
        data["PRIVATE_UNKNOWN_KEY_SENTINEL"] = "ghp_" + "x" * 36
        original.write_text(json.dumps(data))
        # Retired: the sentinel's absence from stderr (CLI channel); the
        # refusal itself is asserted as PreparationError.
        self.assert_preparation_refused(fixture, runner, "--authoring-input", original)

    review_source_keys = ("retained:review:transcript", "retained:review:message", "retained:review:content")

    def retain_source_review(self, fixture, *, content=None, metadata=False, blank=False, change_target=False):
        """Admit only owned offline evidence into this fixture's isolated registry."""
        if content is None:
            content = "REVIEW-VERDICT: Medium\nPRIVATE_REVIEW_BODY_SENTINEL: 正規化済みfixture。\n"
        receipt, manifest = fixture.receipt(["Medium"], session="owned-retained-source")
        fixture.f.set_review_verdict(manifest, content)
        value = json.loads(manifest.read_text())
        transcript = manifest.parent / value["transcript_log"]
        records = [json.loads(line) for line in transcript.read_text().splitlines()]
        if metadata:
            records[-1]["metadata"]["owned_note"] = "metadata-only change"
        trailing = copy.deepcopy(records[-1])
        trailing.update(role="user", content="PRIVATE_TRAILING_USER_SENTINEL")
        lines = [json.dumps(record, sort_keys=True) for record in records]
        if blank:
            lines.insert(1, "")
        transcript.write_text("\n".join([*lines, json.dumps(trailing, sort_keys=True)]) + "\n")
        value["resource_observations"]["evidence_digests"]["external_transcript"] = (
            "sha256:" + hashlib.sha256(transcript.read_bytes()).hexdigest())
        manifest.write_text(json.dumps(value))
        fixture.cli("review", fixture.state, "--run-id", fixture.run_id,
                    "--event-id", "retained-source-review-" + str(fixture.serial),
                    "--implementation-mode", "parent_direct", "--review-receipt", receipt,
                    "--review-resource-manifest", manifest, "--reviewer-registry", fixture.f.registry,
                    "--lifecycle-state", fixture.lifecycle,
                    "--invariant-digest", fixture.snapshot()["primary_invariant_digest"],
                    "--finding-severity", "Medium")
        if change_target:
            (fixture.repo / "allowed.txt").write_text("Different target after the retained review\n")
        fixture.reserve_review()
        return transcript

    def test_retained_manifest_updates_during_preparation_refuse_without_mixed_references(self):
        for generated in (False, True):
            for timing in ("after-resolver", "after-transcript-read"):
                with self.subTest(generated=generated, timing=timing):
                    fixture, _runner, _ = self.fixture(generated=generated)
                    fixture.reserve_review()
                    transcript = self.retain_source_review(fixture)
                    manifest = transcript.parent.parent / "manifest.json"
                    changed = json.loads(manifest.read_bytes())
                    records = [json.loads(line) for line in transcript.read_text().splitlines()]
                    next(record for record in reversed(records) if record.get("record_type") == "message"
                         and record.get("role") == "assistant")["content"] = "REVIEW-VERDICT: Medium\nPRIVATE_RACE_BODY\n"
                    replacement = transcript.with_name("replacement-transcript.jsonl")
                    raw = "".join(json.dumps(record, sort_keys=True) + "\n" for record in records).encode()
                    descriptor = os.open(replacement, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    with os.fdopen(descriptor, "wb") as stream:
                        stream.write(raw)
                    changed["transcript_log"] = "raw/replacement-transcript.jsonl"
                    changed["resource_observations"]["evidence_digests"]["external_transcript"] = (
                        "sha256:" + hashlib.sha256(raw).hexdigest())
                    changed_raw = (json.dumps(changed, sort_keys=True) + "\n").encode()
                    module_path = fixture.repo / (
                        ".project-agent-workflow/scripts/native_review_inputs.py" if generated
                        else "scripts/project_workflow/native_review_inputs.py")
                    # Match the real entrypoint's -B while loading inside the fixture.
                    with patch.object(sys, "dont_write_bytecode", True):
                        inputs = load_module(module_path, "native_snapshot_boundary_" + str(generated) + timing)
                    original_context = inputs.current_inputs
                    effects = {"armed": False, "mutations": 0}

                    def mutate():
                        self.assertEqual(0, effects["mutations"])
                        manifest.write_bytes(changed_raw)
                        effects["mutations"] += 1

                    @contextmanager
                    def racing_context(**kwargs):
                        with original_context(**kwargs) as current:
                            controller = current[0]
                            resolve = controller.necessity_resolve_manifest
                            read = controller.read_bound_resource_evidence

                            def resolve_then_arm(*args, **kw):
                                path = resolve(*args, **kw)
                                effects["armed"] = True
                                if timing == "after-resolver":
                                    mutate()
                                return path

                            def read_then_update(*args, **kw):
                                value = read(*args, **kw)
                                if effects["armed"] and args[2] == "external_transcript":
                                    if timing == "after-transcript-read" and not effects["mutations"]:
                                        mutate()
                                return value

                            with patch.object(controller, "necessity_resolve_manifest", side_effect=resolve_then_arm), \
                                    patch.object(controller, "read_bound_resource_evidence", side_effect=read_then_update):
                                yield current

                    with self.execution.chdir(fixture.repo), patch.object(inputs, "current_inputs", racing_context):
                        with self.assertRaisesRegex(inputs.PreparationError, "retained review manifest"):
                            inputs.prepare(state_path=str(fixture.state), run_id=fixture.run_id,
                                           lifecycle_state=str(fixture.lifecycle),
                                           output_format="json", review_locations=True)
                    self.assertEqual(1, effects["mutations"])

    def test_retained_source_survives_verified_retirement_and_linked_checkout_relocation(self):
        for generated in (False, True):
            for relocation in ("retired", "other-linked-checkout"):
                with self.subTest(generated=generated, relocation=relocation):
                    fixture, runner, _ = self.fixture(generated=generated)
                    fixture.reserve_review()
                    transcript = self.retain_source_review(fixture)
                    original = self.prepare_direct(
                        fixture, runner, "--format", "json", "--review-locations", "--diff-locations")
                    review = fixture.snapshot()["current_work"]["review"]
                    reference = review["evidence"]["manifest_reference"]
                    directory = transcript.parent.parent
                    if relocation == "retired":
                        destination = (fixture.repo / ".agent-logs/retired-tasks"
                                       / reference["retired_task"] / directory.name)
                    else:
                        linked = fixture.base / "owned-linked" / reference["retired_task"]
                        linked.parent.mkdir()
                        self.command(["git", "worktree", "add", "--detach", linked, "HEAD"], fixture.repo)
                        destination = linked / ".agent-logs" / directory.name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(directory), str(destination))
                    before = self.snapshot(fixture)
                    result = self.prepare_direct(
                        fixture, runner, "--format", "json", "--review-locations", "--diff-locations")
                    self.assertEqual(original, result)
                    self.assertNotIn("PRIVATE_", result)
                    self.assertEqual(before, self.snapshot(fixture))
                    relocated_transcript = destination / "raw/transcript.jsonl"
                    relocated_transcript.write_bytes(relocated_transcript.read_bytes() + b"\n")
                    before_corruption_read = self.snapshot(fixture)
                    # Retired: the exact exit code (== 1) and the absence of
                    # "Traceback" on stderr (CLI-only forms).
                    self.assert_preparation_refused(
                        fixture, runner, "--format", "json", "--review-locations")
                    self.assertEqual(before_corruption_read, self.snapshot(fixture))

    def test_retained_source_selection_distinguishes_container_record_content_and_target(self):
        for generated in (False, True):
            reports = {}
            for variant in ("base", "container", "metadata", "content", "target"):
                with self.subTest(generated=generated, variant=variant):
                    fixture, runner, _ = self.fixture(generated=generated)
                    fixture.reserve_review()
                    transcript = self.retain_source_review(
                        fixture, metadata=variant == "metadata", blank=variant == "container",
                        change_target=variant == "target",
                        content="REVIEW-VERDICT: Medium\nPRIVATE_REVIEW_BODY_SENTINEL: changed.\n"
                        if variant == "content" else None)
                    before = self.snapshot(fixture)
                    result = self.prepare_direct(fixture, runner, "--format", "json",
                                                 "--review-locations", "--diff-locations")
                    report = json.loads(result)
                    rows = {row["key"]: row for row in report["references"]}
                    selected = [(number, line, json.loads(line))
                                for number, line in enumerate(transcript.read_text().splitlines(), 1)
                                if line.strip() and json.loads(line).get("record_type") == "message"
                                and json.loads(line).get("role") == "assistant"][-1]
                    transcript_row, message, content = (rows[key] for key in self.review_source_keys)
                    self.assertEqual("sha256:" + hashlib.sha256(transcript.read_bytes()).hexdigest(),
                                     transcript_row["identity"])
                    self.assertEqual("sha256:" + hashlib.sha256(selected[1].encode()).hexdigest(), message["identity"])
                    canonical = json.dumps(selected[2]["content"], sort_keys=True, separators=(",", ":")).encode()
                    self.assertEqual("sha256:" + hashlib.sha256(canonical).hexdigest(), content["identity"])
                    self.assertEqual(3 if variant == "container" else 2, message["locator"]["record_line"])
                    self.assertEqual(message["identity"], content["locator"]["record_digest"])
                    self.assertEqual(variant != "target", transcript_row["locator"]["current_target"])
                    self.assertNotIn("PRIVATE_REVIEW_BODY_SENTINEL", result)
                    self.assertNotIn("PRIVATE_TRAILING_USER_SENTINEL", result)
                    self.assertEqual(before, self.snapshot(fixture))
                    if variant != "base":
                        prior = fixture.file("explicit-retained-source-prior", reports["base"])
                        compared = json.loads(self.prepare_direct(
                            fixture, runner, "--format", "json", "--review-locations",
                            "--previous-inputs", prior))
                        changes = {row["key"]: row for row in compared["comparison"]["references"]}
                        expected = (("equal", "equal") if variant in {"container", "target"}
                                    else ("changed", "equal") if variant == "metadata" else ("changed", "changed"))
                        self.assertEqual(expected, tuple(changes[key]["status"] for key in self.review_source_keys[1:]))
                        if variant == "container":
                            self.assertTrue(changes[self.review_source_keys[1]]["locator_changed"])
                    reports[variant] = report

    def test_retained_truncation_identity_is_the_parsed_representation_not_unwrapped_head(self):
        head = ("REVIEW-VERDICT: Medium\nPRIVATE_REVIEW_BODY_SENTINEL\n" + "x" * 12000)[:12000]
        wrapper = {"truncated": True, "length": 12001, "sha256": "0" * 64, "head": head}
        identities = []
        for content in (wrapper, json.dumps(wrapper, sort_keys=True)):
            fixture, runner, _ = self.fixture()
            fixture.reserve_review()
            self.retain_source_review(fixture, content=content)
            result = self.prepare_direct(fixture, runner, "--format", "json", "--review-locations")
            rows = {row["key"]: row for row in json.loads(result)["references"]}
            canonical = json.dumps(content, sort_keys=True, separators=(",", ":")).encode()
            identity = rows[self.review_source_keys[2]]["identity"]
            self.assertEqual("sha256:" + hashlib.sha256(canonical).hexdigest(), identity)
            self.assertNotIn("PRIVATE_REVIEW_BODY_SENTINEL", result)
            identities.append(identity)
        self.assertNotEqual(*identities)

    def test_retained_source_prior_links_modes_and_paths_refuse_without_effects(self):
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated)
                fixture.reserve_review()
                self.retain_source_review(fixture)
                report = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--review-locations", "--diff-locations"))
                malformed = []
                for key, field, value in (
                        (self.review_source_keys[0], "path", "../escape"),
                        (self.review_source_keys[0], "manifest_reference", {"path": "/escape", "retired_task": "repo"}),
                        (self.review_source_keys[0], "event_digest", "sha256:" + "f" * 64),
                        (self.review_source_keys[0], "reviewer_session_digest", "not-a-digest"),
                        (self.review_source_keys[0], "current_target", 1),
                        (self.review_source_keys[1], "transcript_digest", "sha256:" + "f" * 64),
                        (self.review_source_keys[1], "record_line", True),
                        (self.review_source_keys[2], "record_digest", "sha256:" + "f" * 64),
                        (self.review_source_keys[2], "record_line", 0),
                        (self.review_source_keys[2], "pointer", "/content/0")):
                    changed = copy.deepcopy(report)
                    next(row for row in changed["references"] if row["key"] == key)["locator"][field] = value
                    malformed.append(changed)
                for field, value in (("review_locations", False), ("diff_locations", 1)):
                    changed = copy.deepcopy(report)
                    changed[field] = value
                    malformed.append(changed)
                changed = copy.deepcopy(report)
                changed["references"] = [row for row in changed["references"] if row["key"] != self.review_source_keys[1]]
                malformed.append(changed)
                changed = copy.deepcopy(report)
                next(row for row in changed["references"] if row["key"] == "retained:review").update(identity=None, locator=None)
                malformed.append(changed)
                for index, changed in enumerate(malformed):
                    prior = fixture.file("malformed-retained-source-" + str(index), changed)
                    before = self.snapshot(fixture)
                    # Retired: the exact exit code (== 1) and the absence of
                    # "Traceback" on stderr (CLI-only forms).
                    self.assert_preparation_refused(fixture, runner, "--format", "json",
                                                    "--review-locations",
                                                    "--previous-inputs", prior)
                    self.assertEqual(before, self.snapshot(fixture))
                for flags in ((), ("--diff-locations",)):
                    prior = fixture.file("earlier-mode-" + str(len(flags)), json.loads(
                        self.prepare_direct(fixture, runner, "--format", "json", *flags)))
                    compared = json.loads(self.prepare_direct(
                        fixture, runner, "--format", "json", "--review-locations",
                        "--previous-inputs", prior))
                    self.assertEqual(["added"] * 3, [row["status"] for row in compared["comparison"]["references"]
                                                   if row["key"] in self.review_source_keys])
                    nested = fixture.file("composed-mode-history-" + str(len(flags)), compared)
                    self.prepare_direct(fixture, runner, "--format", "json", "--review-locations",
                                        "--previous-inputs", nested)
                prior = fixture.file("explicit-new-mode", report)
                for flags in ((), ("--diff-locations",)):
                    self.assert_preparation_refused(fixture, runner, "--format", "json", *flags,
                                                    "--previous-inputs", prior)

    def test_absent_review_sources_stay_unobserved_but_corrupt_present_sources_refuse(self):
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated)
                fixture.reserve_review()
                report = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--review-locations"))
                rows = {row["key"]: row for row in report["references"]}
                self.assertEqual([(None, None)] * 3, [(rows[key]["identity"], rows[key]["locator"])
                                                    for key in self.review_source_keys])
                prior = fixture.file("earlier-unobserved-sources", report)
                compared = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--review-locations",
                    "--previous-inputs", prior))
                self.assertEqual(["unobserved"] * 3, [row["status"] for row in compared["comparison"]["references"]
                                                    if row["key"] in self.review_source_keys])
                transcript = self.retain_source_review(fixture)
                transcript.write_bytes(transcript.read_bytes() + b"\n")
                before = self.snapshot(fixture)
                # Retired: the exact exit code (== 1) and the absence of
                # "Traceback" on stderr (CLI-only forms).
                self.assert_preparation_refused(fixture, runner, "--format", "json",
                                                "--review-locations")
                self.assertEqual(before, self.snapshot(fixture))

    def test_input_identity_equality_keeps_absence_unobserved_and_grants_no_completion(self):
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated)
                fixture.reserve_review()
                report = json.loads(self.prepare_direct(fixture, runner, "--format", "json"))
                prior = fixture.file("explicit-prior-report", report)
                prior.chmod(0o644)
                before = self.snapshot(fixture)
                result = self.prepare_direct(fixture, runner, "--format", "json",
                                             "--previous-inputs", prior)
                compared = json.loads(result)
                rows = {row["key"]: row for row in compared["comparison"]["references"]}
                for key in ("code:target", "code:base", "plan", "policy", "execution:genesis"):
                    self.assertEqual("equal", rows[key]["status"])
                    self.assertFalse(rows[key]["locator_changed"])
                for key in ("retained:failure", "capture:focused", "original:authoring",
                            "original:before", "original:after"):
                    self.assertEqual("unobserved", rows[key]["status"])
                self.assertFalse(compared["grants_authority"])
                self.assertTrue(compared["direct_reads_required"])
                self.assertEqual("not_observed", compared["comparison"]["previous_origin"])
                self.assertNotIn("PRIVATE_PRODUCT_BODY_SENTINEL", result)
                self.assertEqual(before, self.snapshot(fixture))
                self.assertNotEqual(0, fixture.gate().returncode)
                self.assertIsNone(fixture.snapshot()["current_work"]["review"])

    def test_input_comparison_distinguishes_actual_changed_added_removed_and_moved_references(self):
        old, old_runner, _ = self.fixture()
        old.record("focused_validation", old.capture("focused_validation"))
        old.reserve_review()
        output = old.base / "selected-output"
        output.write_bytes(b"")
        output.chmod(0o600)
        report = json.loads(self.prepare_direct(
            old, old_runner, "--format", "json", "--before-evidence", output))
        prior = old.file("prior-with-selected-output", report)
        moved = old.base / "moved-output"
        moved.write_bytes(output.read_bytes())
        moved.chmod(0o600)
        before = self.snapshot(old)
        result = self.prepare_direct(old, old_runner, "--format", "json", "--previous-inputs", prior,
                                     "--before-evidence", moved)
        rows = {row["key"]: row for row in json.loads(result)["comparison"]["references"]}
        self.assertEqual("equal", rows["original:before:1"]["status"])
        self.assertTrue(rows["original:before:1"]["locator_changed"])
        self.assertEqual(before, self.snapshot(old))
        current, current_runner, _ = self.fixture()
        (current.repo / "allowed.txt").write_text("A different actual scoped product target\n")
        current.record("focused_validation", current.capture("focused_validation"))
        current.reserve_review()
        current_output = current.base / "current-output"
        current_output.write_bytes(b"")
        current_output.chmod(0o600)
        explicit_prior = current.file("explicit-other-observation", report)
        before = self.snapshot(current)
        result = self.prepare_direct(current, current_runner, "--format", "json",
                                     "--previous-inputs", explicit_prior,
                                     "--after-evidence", current_output)
        compared = json.loads(result)
        rows = {row["key"]: row for row in compared["comparison"]["references"]}
        self.assertEqual("changed", rows["code:target"]["status"])
        self.assertEqual("removed", rows["original:before:1"]["status"])
        self.assertEqual("added", rows["original:after:1"]["status"])
        self.assertEqual("unobserved", rows["retained:failure"]["status"])
        self.assertEqual("not_observed", compared["comparison"]["previous_origin"])
        self.assertEqual(before, self.snapshot(current))

    def test_diff_locations_keep_independent_file_and_hunk_identities(self):
        original = [f"line-{index}\n".encode() for index in range(80)]
        original[4] = b"context\rdiff --git a/decoy b/decoy\n"
        old_lines = original.copy()
        old_lines[5], old_lines[50] = b"PRIVATE_FIRST_CHANGE\n", b"PRIVATE_SECOND_CHANGE\n"
        new_lines = old_lines.copy()
        new_lines[50] = b"PRIVATE_DIFFERENT_SECOND_CHANGE\n"
        for generated in (False, True):
            with self.subTest(generated=generated):
                previous, previous_runner, _ = self.fixture(generated=generated, products={
                    "space name.txt": (b"before\n", b"PRIVATE_UNCHANGED_EXTRACTION\n"),
                    "日本語.txt": (b"".join(original), b"".join(old_lines)),
                })
                self.command(["git", "config", "diff.context", "3"], previous.repo)
                previous.reserve_review()
                first = self.prepare_direct(previous, previous_runner, "--format", "json",
                                            "--diff-locations")
                first_report = json.loads(first)
                current, runner, _ = self.fixture(generated=generated, products={
                    "space name.txt": (b"before\n", b"PRIVATE_UNCHANGED_EXTRACTION\n"),
                    "日本語.txt": (b"".join(original), b"".join(new_lines)),
                })
                self.command(["git", "config", "diff.context", "3"], current.repo)
                current.reserve_review()
                prior = current.file("explicit-earlier-diff-report", first_report)
                before = self.snapshot(current)
                result = self.prepare_direct(current, runner, "--format", "json", "--diff-locations",
                                             "--previous-inputs", prior)
                report = json.loads(result)
                files = {row["locator"]["path"]: row for row in report["references"]
                         if row["key"].startswith("code:diff-file:")}
                hunks = [row for row in report["references"] if row["key"].startswith("code:diff-hunk:")
                         and row["locator"]["path"] == "日本語.txt"]
                compared = {row["key"]: row for row in report["comparison"]["references"]}
                self.assertEqual(set(files), {"space name.txt", "日本語.txt"})
                self.assertEqual([row["locator"]["position"] for row in hunks], [1, 2])
                self.assertEqual([(row["locator"]["before_start"], row["locator"]["before_count"],
                                   row["locator"]["after_start"], row["locator"]["after_count"])
                                  for row in hunks], [(3, 7, 3, 7), (48, 7, 48, 7)])
                self.assertEqual(compared["code:target"]["status"], "changed")
                self.assertEqual(compared[files["space name.txt"]["key"]]["status"], "equal")
                self.assertEqual(compared[files["日本語.txt"]["key"]]["status"], "changed")
                self.assertEqual([compared[row["key"]]["status"] for row in hunks], ["equal", "changed"])
                self.assertTrue(compared[hunks[0]["key"]]["locator_changed"])
                self.assertEqual(report["comparison"]["previous_origin"], "not_observed")
                self.assertFalse(report["grants_authority"])
                self.assertTrue(report["direct_reads_required"])
                self.assertIn("source_range_coverage", report["unobserved"])
                # Retired: the sentinel's absence from stderr (CLI channel).
                self.assertNotIn("PRIVATE_", first + result)
                self.assertEqual(before, self.snapshot(current))

    def test_diff_locations_distinguish_empty_sides_and_nontextual_changes(self):
        for generated in (False, True):
            for name, original, changed, expected in (
                ("addition", None, b"PRIVATE_ADDED_WITHOUT_FINAL_NEWLINE", (0, 0, 1, 1)),
                ("deletion", b"PRIVATE_REMOVED\n", None, (1, 1, 0, 0)),
                ("binary", b"\0PRIVATE_BEFORE", b"\0PRIVATE_AFTER", None),
                ("mode-only", b"PRIVATE_SAME\n", b"PRIVATE_SAME\n", None),
            ):
                with self.subTest(generated=generated, case=name):
                    fixture, runner, _ = self.fixture(
                        generated=generated, products={"allowed.txt": (original, changed)})
                    if name == "mode-only":
                        (fixture.repo / "allowed.txt").chmod(0o755)
                    fixture.reserve_review()
                    before = self.snapshot(fixture)
                    result = self.prepare_direct(fixture, runner, "--format", "json", "--diff-locations")
                    report = json.loads(result)
                    files = [row for row in report["references"] if row["key"].startswith("code:diff-file:")]
                    hunks = [row for row in report["references"] if row["key"].startswith("code:diff-hunk:")]
                    self.assertEqual(len(files), 1)
                    self.assertEqual(files[0]["locator"]["path"], "allowed.txt")
                    self.assertEqual(files[0]["locator"]["hunk_count"], 0 if expected is None else 1)
                    if expected is None:
                        self.assertEqual(hunks, [])
                    else:
                        self.assertEqual(len(hunks), 1)
                        locator = hunks[0]["locator"]
                        self.assertEqual((locator["before_start"], locator["before_count"],
                                          locator["after_start"], locator["after_count"]), expected)
                        self.assertEqual(locator["file_identity"], files[0]["identity"])
                    self.assertNotIn("PRIVATE_", result)
                    self.assertEqual(before, self.snapshot(fixture))

    def test_diff_locations_preserve_rename_and_copy_destinations_with_or_without_hunks(self):
        original = [f"PRIVATE_RENAME_LINE_{index}\n".encode() for index in range(80)]
        changed = original.copy()
        changed[40] = b"PRIVATE_RENAME_DESTINATION_CHANGE\n"
        retained = original.copy()
        retained[10] = b"PRIVATE_RENAME_SOURCE_CHANGE\n"
        for generated in (False, True):
            for copying in (False, True):
                for edited in (False, True):
                    with self.subTest(generated=generated, copying=copying, edited=edited):
                        fixture, runner, _ = self.fixture(generated=generated, products={
                            "before name.txt": (b"".join(original), b"".join(retained) if copying else None),
                            "after name.txt": (None, b"".join(changed if edited else original)),
                        })
                        self.command(["git", "config", "diff.renames", "copies" if copying else "true"], fixture.repo)
                        self.command(["git", "config", "diff.context", "3"], fixture.repo)
                        fixture.reserve_review()
                        before = self.snapshot(fixture)
                        result = self.prepare_direct(fixture, runner, "--format", "json",
                                                     "--diff-locations")
                        report = json.loads(result)
                        files = [row for row in report["references"]
                                 if row["key"].startswith("code:diff-file:")]
                        hunks = [row for row in report["references"]
                                 if row["key"].startswith("code:diff-hunk:")
                                 and row["locator"]["path"] == "after name.txt"]
                        expected_paths = {"before name.txt", "after name.txt"} if copying else {"after name.txt"}
                        self.assertEqual({row["locator"]["path"] for row in files}, expected_paths)
                        self.assertEqual(len(files), len(expected_paths))
                        destination = next(row for row in files if row["locator"]["path"] == "after name.txt")
                        self.assertEqual(destination["locator"]["hunk_count"], 1 if edited else 0)
                        self.assertEqual(len(hunks), 1 if edited else 0)
                        if not copying:
                            self.assertEqual(destination["identity"], report["review_packet"]["review_target_digest"])
                        if edited:
                            self.assertEqual(hunks[0]["locator"]["file_identity"], destination["identity"])
                            self.assertEqual(hunks[0]["locator"]["file_key"], destination["key"])
                        self.assertNotIn("PRIVATE_RENAME_", result)
                        self.assertEqual(before, self.snapshot(fixture))

    def test_diff_locations_refuse_oversized_input_and_incomplete_reference_output(self):
        original = [f"context-{index}\n".encode() for index in range(14000)]
        changed = original.copy()
        for index in range(10, len(changed), 20):
            changed[index] = f"PRIVATE_BOUND_CHANGE_{index}\n".encode()
        for generated in (False, True):
            for label, before_bytes, after_bytes in (
                ("input", b"PRIVATE_BOUND_ORIGINAL\n", b"PRIVATE_BOUND_" + b"x" * (8 * 1024 * 1024)),
                ("output", b"".join(original), b"".join(changed)),
            ):
                with self.subTest(generated=generated, bound=label):
                    fixture, runner, _ = self.fixture(
                        generated=generated, products={"allowed.txt": (before_bytes, after_bytes)})
                    self.command(["git", "config", "diff.context", "3"], fixture.repo)
                    self.command(["git", "config", "diff.interHunkContext", "0"], fixture.repo)
                    fixture.reserve_review()
                    before = self.snapshot(fixture)
                    ordinary = self.prepare_direct(fixture, runner, "--format", "json")
                    self.assertEqual(json.loads(ordinary)["schema_version"], 1)
                    self.assertNotIn("PRIVATE_BOUND_", ordinary)
                    # Retired: the exact exit code (== 1), and the absence of
                    # the boundary sentinel and "Traceback" on stderr.
                    self.assert_preparation_refused(fixture, runner, "--format", "json",
                                                    "--diff-locations")
                    self.assertEqual(before, self.snapshot(fixture))

    def test_diff_location_prior_modes_and_malformed_relations_refuse_without_effects(self):
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(generated=generated)
                fixture.reserve_review()
                ordinary = json.loads(self.prepare_direct(fixture, runner, "--format", "json"))
                selected = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--diff-locations"))
                old = fixture.file("explicit-schema1-history", ordinary)
                historical = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--diff-locations", "--previous-inputs", old))
                added = [row for row in historical["comparison"]["references"]
                         if row["key"].startswith(("code:diff-file:", "code:diff-hunk:"))]
                self.assertEqual([row["status"] for row in added], ["added", "added"])
                self.assertEqual(historical["comparison"]["previous_origin"], "not_observed")
                valid = fixture.file("explicit-schema2-history", selected)
                for extra in (("--diff-locations",),
                              ("--purpose", "route", "--format", "json", "--diff-locations"),
                              ("--format", "json", "--previous-inputs", valid)):
                    before = self.snapshot(fixture)
                    # Retired: the exact exit code (== 1) (CLI-only form).
                    self.assert_preparation_refused(fixture, runner, *extra)
                    self.assertEqual(before, self.snapshot(fixture))
                malformed = []
                for field, value in (("path", "outside.txt"), ("position", True), ("hunk_count", 2),
                                     ("target_digest", "sha256:" + "0" * 64),
                                     ("source_head", "0" * 40)):
                    changed = copy.deepcopy(selected)
                    changed["references"][-2]["locator"][field] = value
                    malformed.append(changed)
                for field, value in (("file_identity", "sha256:" + "0" * 64),
                                     ("file_key", selected["references"][-1]["key"]),
                                     ("position", True), ("before_start", -1), ("before_start", 0),
                                     ("after_count", True), ("after_count", -1)):
                    changed = copy.deepcopy(selected)
                    changed["references"][-1]["locator"][field] = value
                    malformed.append(changed)
                changed = copy.deepcopy(selected)
                changed["references"].append(copy.deepcopy(changed["references"][-1]))
                malformed.append(changed)
                changed = copy.deepcopy(selected)
                changed["references"][-2:] = reversed(changed["references"][-2:])
                malformed.append(changed)
                changed = copy.deepcopy(selected)
                changed["references"].pop()
                malformed.append(changed)
                changed = copy.deepcopy(selected)
                changed["references"][-1]["locator"].update(
                    before_start=0, before_count=0, after_start=0, after_count=0)
                malformed.append(changed)
                for index, report in enumerate(malformed):
                    with self.subTest(generated=generated, malformed=index):
                        prior = fixture.file("malformed-diff-" + str(index), report)
                        before = self.snapshot(fixture)
                        # Retired: the exact exit code (== 1) and the absence
                        # of "Traceback" on stderr (CLI-only forms).
                        self.assert_preparation_refused(fixture, runner, "--format", "json",
                                                        "--diff-locations",
                                                        "--previous-inputs", prior)
                        self.assertEqual(before, self.snapshot(fixture))

    def test_unsafe_or_malformed_prior_reports_refuse_without_partial_output_or_normalization(self):
        fixture, runner, _ = self.fixture(validation=["true"])
        fixture.review()
        fixture.record("focused_validation", fixture.capture("focused_validation"))
        fixture.record("authoritative_validation", fixture.capture("authoritative_validation"))
        fixture.reserve_review()
        selected = fixture.base / "selected-empty-capture"
        selected.write_bytes(b"")
        selected.chmod(0o600)
        report = json.loads(self.prepare_direct(
            fixture, runner, "--format", "json", "--before-evidence", selected))
        malformed = []
        for field, value in (("schema_version", 2), ("grants_authority", True),
                             ("comparison", "PRIVATE_PRIOR_BODY_SENTINEL")):
            changed = copy.deepcopy(report)
            changed[field] = value
            malformed.append(json.dumps(changed))
        changed = copy.deepcopy(report)
        changed["references"].append(copy.deepcopy(changed["references"][0]))
        malformed.append(json.dumps(changed))
        changed = copy.deepcopy(report)
        changed["review_packet"]["plan_digest"] = "sha256:" + "0" * 64
        malformed.append(json.dumps(changed))
        changed = copy.deepcopy(report)
        changed["references"][0]["locator"] = "PRIVATE_PRIOR_BODY_SENTINEL"
        malformed.append(json.dumps(changed))
        for index, reference in enumerate(report["references"]):
            changed = copy.deepcopy(report)
            changed["references"][index]["locator"] = {}
            malformed.append(json.dumps(changed))
            if reference["locator"] is None:
                continue
            changed = copy.deepcopy(report)
            changed["references"][index]["locator"]["unexpected"] = "PRIVATE_PRIOR_BODY_SENTINEL"
            malformed.append(json.dumps(changed))
            for field, value in reference["locator"].items():
                changed = copy.deepcopy(report)
                changed["references"][index]["locator"][field] = {} if isinstance(value, list) else []
                malformed.append(json.dumps(changed))
        for key, field, value in (
                ("code:target", "source_head", "0" * 40),
                ("retained:review", "current_target", False),
                ("capture:focused:command:1", "capture_digest", "sha256:" + "0" * 64),
                ("capture:focused:command:1", "command_index", 2),
                ("original:before:1", "omitted_reference_details", 1)):
            changed = copy.deepcopy(report)
            next(row for row in changed["references"] if row["key"] == key)["locator"][field] = value
            malformed.append(json.dumps(changed))
        for reference in report["references"]:
            if reference["key"].startswith("specification:"):
                for field, value in (("path", "unrelated-specification.md"), ("position", 2)):
                    changed = copy.deepcopy(report)
                    next(row for row in changed["references"]
                         if row["key"] == reference["key"])["locator"][field] = value
                    malformed.append(json.dumps(changed))
                break
        for missing in ("original:after", "capture:focused:command:1"):
            changed = copy.deepcopy(report)
            changed["references"] = [row for row in changed["references"] if row["key"] != missing]
            malformed.append(json.dumps(changed))
        malformed.extend((json.dumps(report)[:-1] + ',"schema_version":1}',
                          json.dumps(report)[:-1] + ',"unused":NaN}',
                          "[" * 2000 + "0" + "]" * 2000,
                          " " * (256 * 1024 + 1)))
        paths = []
        for index, raw in enumerate(malformed):
            path = fixture.base / ("malformed-prior-" + str(index))
            path.write_text(raw)
            path.chmod(0o600)
            paths.append(path)
        writable = fixture.file("group-writable-prior", report)
        writable.chmod(0o664)
        paths.append(writable)
        owned = fixture.file("owned-prior", report)
        linked = fixture.base / "linked-prior"
        linked.symlink_to(owned)
        paths.extend((linked, fixture.base / "missing-prior"))
        for path in paths:
            with self.subTest(path=path.name):
                before = self.snapshot(fixture)
                # Retired: the sentinel's absence from stderr (CLI channel).
                self.assert_preparation_refused(fixture, runner, "--format", "json",
                                                "--previous-inputs", path)
                self.assertEqual(before, self.snapshot(fixture))
        before = self.snapshot(fixture)
        self.assert_preparation_refused(fixture, runner, "--previous-inputs", owned)
        self.assertEqual(before, self.snapshot(fixture))

    def test_prior_equality_cannot_bypass_current_scope_spec_adoption_or_hold_gates(self):
        for kind in ("target", "specification", "adoption", "hold", "lifecycle"):
            with self.subTest(kind=kind):
                fixture, runner, _ = self.fixture()
                fixture.reserve_review()
                report = json.loads(self.prepare_direct(fixture, runner, "--format", "json"))
                prior = fixture.file("previous-before-current-refusal", report)
                extra = ()
                if kind in {"target", "specification"}:
                    path = fixture.repo / ("allowed.txt" if kind == "target" else "AGENTS.md")
                    path.write_text("Current input changed after the retained reservation\n")
                elif kind == "adoption":
                    policy = json.loads(fixture.policy_file.read_text())
                    policy["controller_adoption_commit"] = None
                    fixture.policy_file.write_text(json.dumps(policy))
                    self.command(["git", "add", "docs/agent/delegation-policy.json"], fixture.repo)
                    self.command(["git", "commit", "-qm", "Withdraw offline adoption"], fixture.repo)
                elif kind == "hold":
                    reservation = fixture.snapshot()["current_work"]["open_review"]
                    fixture.record("review_failed", {
                        "reservation_digest": reservation["event_digest"], "reason": "unknown",
                        "evidence_digest": self.execution.digest("Unsettled offline request; no service call")})
                else:
                    extra = ("--lifecycle-state",
                             fixture.file("foreign-lifecycle", {"foreign": True}))
                before = self.snapshot(fixture)
                self.assert_preparation_refused(fixture, runner, "--format", "json",
                                                "--previous-inputs", prior, *extra)
                self.assertEqual(before, self.snapshot(fixture))

    def test_fresh_and_updated_installed_comparison_consumers_preserve_project_files(self):
        for installation in ("fresh", "updated"):
            with self.subTest(installation=installation), self.metadata_case(
                    generated=True, installed=installation) as (fixture, runner):
                fixture.route()
                fixture.reserve_review()
                report = json.loads(self.prepare_direct(fixture, runner, "--format", "json"))
                prior = fixture.file("installed-explicit-prior", report)
                before = self.snapshot(fixture)
                compared = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--previous-inputs", prior))
                rows = {row["key"]: row for row in compared["comparison"]["references"]}
                self.assertEqual("equal", rows["code:target"]["status"])
                self.assertEqual("unobserved", rows["retained:failure"]["status"])
                self.assertFalse(compared["grants_authority"])
                self.assertEqual(before, self.snapshot(fixture))
                self.assertEqual({path: path.read_bytes() for path in fixture.metadata_protected},
                                 fixture.metadata_protected)
                located = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--diff-locations"))
                location_prior = fixture.file("installed-explicit-location-prior", located)
                before_locations = self.snapshot(fixture)
                location_result = self.prepare_direct(
                    fixture, runner, "--format", "json", "--diff-locations",
                    "--previous-inputs", location_prior)
                location_comparison = json.loads(location_result)
                extraction_rows = [row for row in location_comparison["comparison"]["references"]
                                   if row["key"].startswith(("code:diff-file:", "code:diff-hunk:"))]
                self.assertEqual([row["status"] for row in extraction_rows], ["equal", "equal"])
                self.assertEqual(location_comparison["comparison"]["previous_origin"], "not_observed")
                self.assertFalse(location_comparison["grants_authority"])
                self.assertTrue(location_comparison["direct_reads_required"])
                self.assertNotIn("PRIVATE_", location_result)
                self.assertEqual(before_locations, self.snapshot(fixture))
                self.assertEqual({path: path.read_bytes() for path in fixture.metadata_protected},
                                 fixture.metadata_protected)
                self.retain_source_review(fixture)
                source_report = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--review-locations", "--diff-locations"))
                source_prior = fixture.file("installed-retained-source-prior", source_report)
                before_sources = self.snapshot(fixture)
                source_result = self.prepare_direct(
                    fixture, runner, "--format", "json", "--review-locations", "--diff-locations",
                    "--previous-inputs", source_prior)
                source_comparison = json.loads(source_result)
                source_rows = {row["key"]: row for row in source_comparison["comparison"]["references"]}
                self.assertEqual(["equal"] * 3, [source_rows[key]["status"] for key in self.review_source_keys])
                self.assertEqual([False] * 3, [source_rows[key]["locator_changed"] for key in self.review_source_keys])
                self.assertEqual("not_observed", source_comparison["comparison"]["previous_origin"])
                self.assertFalse(source_comparison["grants_authority"])
                self.assertNotIn("PRIVATE_", source_result)
                self.assertEqual(before_sources, self.snapshot(fixture))
                self.assertEqual({path: path.read_bytes() for path in fixture.metadata_protected},
                                 fixture.metadata_protected)

    def overlay_current_template(self, source):
        inventory = ROOT / "tests/fixtures/orchestration/copier-update-source-inventory.txt"
        for relative in inventory.read_text().splitlines():
            if relative and not relative.startswith("#"):
                destination = source / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, destination)

    def install_updated_template(self, fixture):
        source = fixture.base / "versioned-source"
        self.command(["git", "clone", "--quiet", "--no-hardlinks", ROOT, source], fixture.base)
        self.command(["git", "config", "user.email", "fixture@example.invalid"], source)
        self.command(["git", "config", "user.name", "Offline fixture"], source)
        self.overlay_current_template(source)
        # A disposable baseline with the optional producer absent remains
        # deterministic after this feature itself reaches repository HEAD.
        optional = source / "template/.project-agent-workflow/scripts/native_review_inputs.py"
        if optional.exists():
            optional.unlink()
        # Stage D-5R B5 retired the worker and its gate checker from
        # the current template; the baseline is an era template, which
        # shipped both, so pin both names into the baseline tree
        # (Amendment 21). The candidate overlay below removes the pins
        # again: the current template ships neither file, and the
        # update must delete both from the consumer as classified
        # deletions. The deletion classification is path-based, so
        # the worker pin is the placement stand-in (Issue #125 PR-4);
        # the wrapper pin keeps the era bytes the baseline tree's
        # own layout still resolves.
        self.install_runner_standin(
            source / "template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py")
        shutil.copy2(
            ROOT / "tests/fixtures/execution-state-era/managed" / "plan-execution-state.py",
            source / "template/.project-agent-workflow/scripts" / "plan-execution-state.py")
        self.command(["git", "add", "."], source)
        self.command(["git", "commit", "-qm", "Offline missing-producer baseline"], source)
        self.command(["git", "tag", "v99.33.0"], source)
        bridge = fixture.repo / ".agents/skills/decision-audit/SKILL.md"
        bridge.parent.mkdir(parents=True, exist_ok=True)
        bridge_bytes = b"---\nname: decision-audit\ndescription: Project-owned existing procedure\n---\n\nPreserve this project's own instructions.\n"
        self.command([sys.executable, "-m", "copier", "copy", "--trust", "--defaults",
                      "--vcs-ref", "v99.33.0", source, fixture.repo], fixture.base)
        bridge.write_bytes(bridge_bytes)
        self.command(["git", "add", "."], fixture.repo)
        self.command(["git", "commit", "-qm", "Commit installed fixture and project bridge"], fixture.repo)
        runner = fixture.repo / ".project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
        # The baseline consumer carries the runner path pinned into
        # the baseline tree above. Issue #125 PR-4 removed the former
        # step that executed the era runner and observed the era
        # machinery's own refusal: that reproduction is no longer
        # maintained, and the stand-in is never executed.
        self.assertTrue(runner.is_file())
        self.overlay_current_template(source)
        # The candidate is the current template: it ships neither the
        # worker nor its gate checker, so the baseline's pins must
        # not survive into the candidate tree (Amendment 21).
        for name in ("run-sandboxed-plan-worker.py", "plan-execution-state.py"):
            (source / "template/.project-agent-workflow/scripts" / name).unlink(missing_ok=True)
        self.command(["git", "add", "."], source)
        self.command(["git", "commit", "-qm", "Current exact template candidate"], source)
        self.command(["git", "tag", "v99.33.1"], source)
        self.command([sys.executable, "-m", "copier", "update", "--trust", "--defaults",
                      "--vcs-ref", "v99.33.1"], fixture.repo)
        self.assertEqual(bridge.read_bytes(), bridge_bytes)
        self.assertFalse(runner.exists())
        self.assertFalse(
            (fixture.repo / ".project-agent-workflow/scripts/plan-execution-state.py").exists())

    def test_versioned_installed_update_removes_era_runner_and_preserves_user_bridge(self):
        fixture, runner, _ = self.fixture(generated=True, installed=True)
        # The update to the current template deleted the runner
        # and its gate checker as classified deletions, and preserved
        # the project-owned bridge byte for byte; both transitions are
        # asserted against the pre-update state inside
        # install_updated_template (Amendment 21).
        self.assertFalse(runner.exists())
        self.assertFalse(
            (fixture.repo / ".project-agent-workflow/scripts/plan-execution-state.py").exists())
        bridge = fixture.repo / ".agents/skills/decision-audit/SKILL.md"
        self.assertEqual(
            b"---\nname: decision-audit\ndescription: Project-owned existing procedure\n---\n"
            b"\nPreserve this project's own instructions.\n",
            bridge.read_bytes())

    def test_authority_delivery_alignment_rejects_drift(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            checker = load_module(ROOT / "scripts/check-copier-template.py",
                                  "native_authority_delivery_checker")
        finally:
            sys.path.pop(0)
        filenames = ("native_review_inputs.py", "native_review_execution.py",
                     "parent_authority.py")
        pairs = tuple(
            (f"scripts/project_workflow/{name}",
             f"template/.project-agent-workflow/scripts/{name}")
            for name in filenames
        )
        inventory_path = "tests/fixtures/orchestration/copier-update-source-inventory.txt"
        with tempfile.TemporaryDirectory() as directory, \
                tempfile.TemporaryFile(mode="w+") as errors:
            fixture_root = Path(directory)
            required = [path for pair in pairs for path in pair]
            required.extend((inventory_path, "tests/test-validation-tools.py"))
            # Distribution freeze (Issue #288): the distributed copies are
            # pinned by the frozen-distribution check instead of by byte
            # equality with the root copies, so the fixture also carries
            # every frozen file for that check to run against.
            required.extend(checker.FROZEN_DISTRIBUTION_FILES)
            for relative in required:
                target = fixture_root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, target)
            inventory = fixture_root / inventory_path
            original_update = inventory.read_text()
            source_members = checker.SOURCE_REQUIRED
            generated_members = checker.GENERATED_REQUIRED

            def require_refusal():
                with self.assertRaises(SystemExit) as rejected:
                    checker.require_native_review_inputs()
                self.assertEqual(rejected.exception.code, 1)

            def require_frozen_refusal():
                with self.assertRaises(SystemExit) as rejected:
                    checker.require_frozen_distribution_files()
                self.assertEqual(rejected.exception.code, 1)

            with patch.object(checker, "ROOT", fixture_root), patch("sys.stderr", errors):
                checker.require_native_review_inputs()
                checker.require_frozen_distribution_files()
                for root_path, template_path in pairs:
                    counterpart = fixture_root / template_path
                    original_bytes = counterpart.read_bytes()
                    original_mode = counterpart.stat().st_mode & 0o777
                    for mutation in ("bytes", "executable"):
                        with self.subTest(module=root_path, mutation=mutation):
                            try:
                                if mutation == "bytes":
                                    counterpart.write_bytes(original_bytes + b"\n# private drift\n")
                                else:
                                    counterpart.chmod(original_mode ^ 0o100)
                                require_frozen_refusal()
                            finally:
                                counterpart.write_bytes(original_bytes)
                                counterpart.chmod(original_mode)
                    memberships = (
                        ("SOURCE_REQUIRED", source_members, (root_path, template_path)),
                        ("GENERATED_REQUIRED", generated_members,
                         (template_path.removeprefix("template/"),)),
                        ("update", original_update.splitlines(), (root_path, template_path)),
                    )
                    for field, members, paths in memberships:
                        for relative in paths:
                            for mutation in ("missing", "duplicate"):
                                with self.subTest(field=field, path=relative, mutation=mutation):
                                    try:
                                        changed = ([item for item in members if item != relative]
                                                   if mutation == "missing" else [*members, relative])
                                        if field == "update":
                                            inventory.write_text("\n".join(changed) + "\n")
                                        else:
                                            setattr(checker, field, changed)
                                        require_refusal()
                                    finally:
                                        checker.SOURCE_REQUIRED = source_members
                                        checker.GENERATED_REQUIRED = generated_members
                                        inventory.write_text(original_update)
                checker.require_native_review_inputs()
                checker.require_frozen_distribution_files()

    def test_guidance_keeps_unchanged_hunks_but_requires_changed_and_normative_sources(self):
        original = [f"line-{index}\n".encode() for index in range(80)]
        first = original.copy()
        first[5], first[50] = b"FIRST_PATCH\n", b"SECOND_PATCH\n"
        changed = first.copy()
        changed[50] = b"DIFFERENT_SECOND_PATCH\n"
        for generated in (False, True):
            with self.subTest(generated=generated):
                previous, previous_runner, _ = self.fixture(generated=generated, products={
                    "stable.txt": (b"before\n", b"STABLE_PATCH\n"),
                    "ranges.txt": (b"".join(original), b"".join(first)),
                })
                previous.reserve_review()
                prior_report = json.loads(self.prepare_direct(
                    previous, previous_runner, "--format", "json", "--diff-locations"))
                current, runner, _ = self.fixture(generated=generated, products={
                    "stable.txt": (b"before\n", b"STABLE_PATCH\n"),
                    "ranges.txt": (b"".join(original), b"".join(changed)),
                })
                current.reserve_review()
                selected = current.file("selected-extraction-prior", prior_report)
                before = self.snapshot(current)
                report = json.loads(self.prepare_direct(
                    current, runner, "--format", "json", "--read-guidance",
                    "--previous-inputs", selected))
                guide = report["reading_guidance"]
                self.assertEqual({(row["source"]["path"], row["source"]["before_start"])
                                  for row in guide["extraction_candidates"]},
                                 {("ranges.txt", 3), ("stable.txt", 1)})
                self.assertEqual([(row["source"]["path"], row["source"]["before_start"])
                                  for row in guide["reread_sources"]], [("ranges.txt", 48)])
                originals = {row["key"]: row for row in guide["required_direct"]}
                self.assertTrue({"code:target", "plan", "policy"} <= originals.keys())
                self.assertEqual(originals["plan"]["path"], str(current.f.plan.relative_to(current.repo)))
                self.assertEqual(originals["policy"]["path"], str(current.policy_file.relative_to(current.repo)))
                self.assertTrue(guide["direct_reads_required"])
                self.assertTrue(guide["cached_representation_check_required"])
                self.assertTrue(guide["semantic_context_selection_required"])
                self.assertFalse(guide["grants_authority"])
                self.assertEqual(before, self.snapshot(current))

    def test_guidance_prior_refuses_forged_ranges_boolean_types_and_comparison_identity(self):
        for generated in (False, True):
            with self.subTest(generated=generated):
                fixture, runner, _ = self.fixture(
                    generated=generated, products={"probe.txt": (b"before\n", b"changed\n")})
                fixture.reserve_review()
                initial = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--read-guidance"))
                selected = fixture.file("selected-guidance-baseline", initial)
                compared = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--read-guidance",
                    "--previous-inputs", selected))
                malformed = {}
                changed = copy.deepcopy(compared)
                changed["reading_guidance"]["extraction_candidates"][0]["source"]["after_start"] += 1
                malformed["forged-range"] = changed
                changed = copy.deepcopy(compared)
                changed["reading_guidance"]["cached_representation_check_required"] = 1
                malformed["integer-is-not-boolean"] = changed
                changed = copy.deepcopy(compared)
                next(row for row in changed["comparison"]["references"]
                     if row["key"] == "plan")["current_identity"] = "sha256:" + "0" * 64
                malformed["incoherent-current-original"] = changed
                changed = copy.deepcopy(compared)
                changed["schema_version"] = 4
                malformed["unsupported-schema"] = changed
                for name, value in malformed.items():
                    with self.subTest(boundary=name):
                        prior = fixture.file(name, value)
                        before = self.snapshot(fixture)
                        self.assert_preparation_refused(fixture, runner, "--format", "json",
                                                        "--read-guidance",
                                                        "--previous-inputs", prior)
                        self.assertEqual(before, self.snapshot(fixture))

    def test_guidance_collection_refuses_changed_prior_bytes_before_creating_receipt(self):
        for generated in (False, True):
            with self.subTest(generated=generated), self.metadata_case(
                    generated=generated) as (fixture, runner):
                fixture.route()
                fixture.reserve_review()
                report = json.loads(self.prepare_direct(
                    fixture, runner, "--format", "json", "--read-guidance"))
                selected = fixture.file("dispatched-guidance-prior", report)
                original = selected.read_bytes()
                result, process, _, destination = self.dispatch_metadata(
                    fixture, runner, purpose="review", read_guidance=True, previous_inputs=selected,
                    native_run_id=f"review-{fixture.serial}")
                self.assertEqual(0, result.returncode, result.stderr)
                # Only the runtime/verdict are synthetic; actual dispatcher and collector run.
                _, manifest = fixture.receipt(session="guidance-prior-offline-session")
                process["manifest_path"] = str(manifest)
                (destination / "process.json").write_text(json.dumps(process))
                selected.write_bytes(b" \n" + original)  # Same parsed report, different selected bytes.
                before = self.snapshot(fixture)
                arguments = [sys.executable, self.test_entry, "collect-native-review",
                             "--evidence-directory", destination, "--event-id", "offline-guidance"]
                refused = self.command(arguments, fixture.repo, check=False)
                self.assertNotEqual(0, refused.returncode)
                self.assertEqual("", refused.stdout)
                self.assertFalse((destination / "receipt.json").exists())
                self.assertEqual(before, self.snapshot(fixture))
                selected.write_bytes(original)  # Restore only the owned fixture input, never a real run.
                state = fixture.snapshot()
                collected = json.loads(self.command(arguments, fixture.repo).stdout)
                self.assertEqual("review", collected["purpose"])
                self.assertFalse(collected["receipt_admitted"])
                self.assertFalse(collected["product_accepted"])
                self.assertEqual(state, fixture.snapshot())
