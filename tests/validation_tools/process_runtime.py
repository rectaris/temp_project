"""Offline consumer boundaries; no real provider credentials or requests.

The update fixture creates its obsolete companion in the disposable source,
so committed and dirty checkouts exercise the same real delivery transition.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import selectors
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from .python_lint import UNNEEDED_CONTEXT_NAMES, observing_ruff_interpreter
from .support import ROOT, load_module


POLICY_V1 = """version: 1
external_services:
  openai:
    state: configured_read_only
    connection: offline_fixture
    authentication: none
    credential_reference: ""
    allowed_reads:
      - inference.fixture
    allowed_writes: []
    write_authorization_rule: ""
    dry_run_or_local_validation: offline_fixture
    unavailable_fallback: stop
"""

JANUARY = 1767225600  # 2026-01-01T00:00:00Z


def git_environment(when: int | None = None) -> dict[str, str]:
    environment = {
        "PATH": os.defpath, "LANG": "C", "LC_ALL": "C",
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull, "GIT_NO_LAZY_FETCH": "1",
        "GIT_OPTIONAL_LOCKS": "0",
    }
    if when is not None:
        stamp = f"@{when} +0000"
        environment.update({"GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp})
    return environment


def plan_text(
    title: str,
    *,
    status: str = "backlog",
    label: str | None = "high",
    manifest: str = "",
    body: str = "",
    tasks: str = "- [ ] Do the work.\n",
) -> str:
    label_line = "" if label is None else f"implementation_risk: {label}\n"
    return (
        f"# {title}\n\n"
        f"status: {status}\n"
        "task_types:\n  - planning_docs\n"
        "human_approval_status: pending\n"
        f"{label_line}"
        "implementation_ambiguity: ordinary\n"
        f"{manifest}"
        "write_scope:\n  - scripts/example.py\n\n"
        "## Decisions\n\n- Keep it small.\n\n"
        f"## Tasks\n\n{tasks}{body}"
    )


class HistoryRepository:
    """A throwaway git repository with deterministic commit timestamps."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.hooksPath", os.devnull)

    def git(self, *args: str, when: int | None = None) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.root, env=git_environment(when), text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
        ).stdout

    def commit(self, when: int, files: dict[str, str | None]) -> str:
        for relative, text in files.items():
            path = self.root / relative
            if text is None:
                path.unlink()
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", f"change at {when}", when=when)
        return self.git("rev-parse", "HEAD").strip()


GROUP_DRIVER = r'''
import ctypes, importlib.util, json, os, signal, subprocess, sys, tempfile, time
from pathlib import Path
libc = ctypes.CDLL(None, use_errno=True)
if libc.prctl(36, 1, 0, 0, 0):
    raise OSError(ctypes.get_errno(), "isolated fixture subreaper setup")
spec = importlib.util.spec_from_file_location("owned_query_fixture", sys.argv[1])
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
mode = sys.argv[2]
started = []
original = subprocess.Popen
def recording(*args, **kwargs):
    process = original(*args, **kwargs)
    started.append(process)
    return process
subprocess.Popen = recording
with tempfile.TemporaryDirectory() as name:
    trace = Path(name) / "descendant"
    program = """import subprocess,sys
from pathlib import Path
options = {'stdin': subprocess.DEVNULL}
if sys.argv[2] == 'closed':
    options.update(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
p = subprocess.Popen([sys.executable,'-I','-S','-B','-c','import time; time.sleep(30)'], **options)
Path(sys.argv[1]).write_text(str(p.pid))
print(p.pid, flush=True)
"""
    record = {"deadline_reached": False}
    descendant = None
    reaped = False
    try:
        try:
            result = module.capture(
                [sys.executable, '-I', '-S', '-B', '-c', program, str(trace), mode],
                cwd=name, env={'PATH': os.defpath, 'LANG': 'C', 'LC_ALL': 'C'}, timeout=2)
            record['leader_status'] = result.returncode
        except module.CommandError:
            record['deadline_reached'] = True
        record['leader_reaped_before_fixture_cleanup'] = bool(started) and all(
            process.returncode is not None for process in started)
        descendant = int(trace.read_text())
        deadline = time.monotonic() + 1
        while os.waitid(os.P_PID, descendant, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None:
            if time.monotonic() >= deadline:
                break
            time.sleep(0.01)
        state = os.waitid(os.P_PID, descendant, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        record['descendant_running_after_capture'] = state is None
        if state is None:
            # Still our adopted unreaped child: the identifier cannot be reused.
            os.kill(descendant, signal.SIGKILL)
        waited, status = os.waitpid(descendant, 0)
        reaped = waited == descendant
        record['fixture_reaped_descendant'] = reaped
        record['descendant_exit'] = os.waitstatus_to_exitcode(status)
    finally:
        subprocess.Popen = original
        for process in started:
            if process.returncode is None:
                os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=5)
            for stream in (process.stdout, process.stderr):
                stream.close()
        if descendant is not None and not reaped:
            os.waitid(os.P_PID, descendant, os.WEXITED | os.WNOHANG | os.WNOWAIT)
            os.kill(descendant, signal.SIGKILL)
            os.waitpid(descendant, 0)
    print(json.dumps(record))
'''


GIT_PRIVACY_DRIVER = r'''
import os, runpy, shutil, sys
expected = shutil.which("git", path=os.defpath)
observed = set()
def audit(event, args):
    if event != "subprocess.Popen":
        return
    executable, _argv, _cwd, environment = args
    if os.path.realpath(executable) != os.path.realpath(expected):
        raise AssertionError("metadata consumer selected an ambient executable")
    forbidden = {"HOME", "GH_TOKEN", "GITHUB_TOKEN", "OPENAI_API_KEY", "PYTHONPATH",
                 "SSH_AUTH_SOCK", "GIT_SSH_COMMAND", "LD_PRELOAD", "NODE_OPTIONS"}
    if environment is None or forbidden.intersection(environment):
        raise AssertionError("metadata child received unrelated account or loader context")
    observed.add(os.path.realpath(executable))
sys.addaudithook(audit)
sys.argv = sys.argv[1:]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit as error:
    if error.code not in (None, 0):
        raise
if observed != {os.path.realpath(expected)}:
    raise AssertionError("actual Git subprocess boundary was not observed")
'''


class ProcessRuntimeTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="local-process-consumers-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        home = self.base / "home"
        home.mkdir(mode=0o700)
        self.environment = {
            "PATH": os.pathsep.join((str(Path(sys.executable).parent), os.defpath)),
            "HOME": str(home), "LANG": "C", "LC_ALL": "C",
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_SYSTEM": os.devnull, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0",
        }

    def command(self, argv, *, cwd=None, env=None, timeout=90):
        return subprocess.run(
            list(map(str, argv)), cwd=cwd or self.base,
            env=self.environment if env is None else env,
            capture_output=True, text=True, check=False, timeout=timeout)

    def runtime_paths(self):
        return (ROOT / "scripts/project_workflow/process_runtime.py",
                ROOT / "template/.project-agent-workflow/scripts/process_runtime.py")

    def git(self, directory, *args):
        binary = shutil.which("git", path=os.defpath)
        if binary is None:
            self.skipTest("Git is required for disposable repository consumers")
        result = self.command([binary, "-C", directory, *args])
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def initialize(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        self.git(directory, "init", "-q", "-b", "main")
        self.git(directory, "config", "user.name", "Offline local-child fixture")
        self.git(directory, "config", "user.email", "fixture@example.invalid")

    def commit(self, directory, message):
        self.git(directory, "add", ".")
        self.git(directory, "commit", "-qm", message)

    def test_capture_preserves_binary_streams_exit_and_private_stderr_digest(self):
        for index, path in enumerate(self.runtime_paths()):
            module = load_module(path, f"capture_binary_{index}")
            result = module.capture(
                [sys.executable, "-I", "-S", "-B", "-c",
                 "import os; os.write(1,b'out\\x00'); os.write(2,b'err\\xff'); raise SystemExit(7)"],
                cwd=self.base, env=module.local_environment(), keep_stderr=False)
            self.assertEqual(result.returncode, 7)
            self.assertEqual(result.stdout, b"out\x00")
            self.assertIsNone(result.stderr)
            self.assertEqual(result.stderr_digest, "sha256:" + hashlib.sha256(b"err\xff").hexdigest())
            split = module.capture(
                [sys.executable, "-I", "-S", "-B", "-c",
                 "import os; os.write(1,b'x'*40); os.write(2,b'y'*40)"],
                cwd=self.base, env=module.local_environment(), limit=64)
            self.assertEqual(split.stdout, b"x" * 40)
            self.assertEqual(split.stderr, b"y" * 40)
            for descriptor in (1, 2):
                with self.subTest(layout=index, overflowing_stream=descriptor):
                    with self.assertRaises(module.CommandError):
                        module.capture(
                            [sys.executable, "-I", "-S", "-B", "-c",
                             f"import os; os.write({descriptor}, b'x' * 65)"],
                            cwd=self.base, env=module.local_environment(), limit=64)

    def test_capture_keeps_independent_stdout_and_stderr_budgets(self):
        for index, path in enumerate(self.runtime_paths()):
            module = load_module(path, f"capture_asymmetric_{index}")
            result = module.capture(
                [sys.executable, "-I", "-S", "-B", "-c",
                 "import os; os.write(1,b'x'*70000); os.write(2,b'y'*64)"],
                cwd=self.base, env=module.local_environment(), limit=70000, stderr_limit=64)
            self.assertEqual(result.stdout, b"x" * 70000)
            self.assertEqual(result.stderr, b"y" * 64)
            with self.assertRaises(module.CommandError):
                module.capture(
                    [sys.executable, "-I", "-S", "-B", "-c",
                     "import os; os.write(1,b'x'); os.write(2,b'y'*65)"],
                    cwd=self.base, env=module.local_environment(), limit=70000, stderr_limit=64)

    @unittest.skipUnless(os.name == "posix", "owned Git subprocesses use POSIX custody")
    def test_actual_history_and_authority_clis_keep_credentials_and_ambient_git_out(self):
        repository = HistoryRepository(self.base / "privacy-repository")
        plans = {f"docs/plan/backlog/00{index}-{label}.md": plan_text(label, label=label)
                 for index, label in enumerate(("low", "ordinary", "high"), 1)}
        head = repository.commit(JANUARY, plans)
        self.git(repository.root, "remote", "add", "origin", "https://example.invalid/offline.git")
        hostile_bin = self.base / "caller-bin"
        hostile_bin.mkdir()
        fake_git = hostile_bin / "git"
        fake_git.write_text("#!/bin/sh\nexit 23\n")
        fake_git.chmod(0o700)
        global_config = self.base / "invalid-global-config"
        global_config.write_text("INVALID NONSECRET CONFIG\n")
        environment = self.adversarial_environment()
        environment.update({
            "PATH": str(hostile_bin), "GIT_CONFIG_GLOBAL": str(global_config),
            "GIT_DIR": "/nonexistent/ambient-git-directory",
            "GH_TOKEN": "NONSECRET_LOCAL_CHILD_CANARY",
            "GITHUB_TOKEN": "NONSECRET_LOCAL_CHILD_CANARY",
            "OPENAI_API_KEY": "NONSECRET_LOCAL_CHILD_CANARY",
            "SSH_AUTH_SOCK": "/nonexistent/ambient-agent",
        })
        for layout, entry in (("root", ROOT / "scripts/parent-authority.py"),
                              ("flat", ROOT / "template/.project-agent-workflow/scripts/parent-authority.py")):
            bundle = self.base / (layout + "-private-bundle")
            materialized = self.command(
                [sys.executable, "-I", "-S", "-B", "-c", GIT_PRIVACY_DRIVER, entry,
                 "materialize", "--repository", repository.root, "--bundle", bundle,
                 "--accepted-commit", head, "--accepted-ref", "refs/heads/main",
                 "--operation-id", "privacy-boundary"], env=environment)
            self.assertEqual(materialized.returncode, 0, materialized.stdout + materialized.stderr)
            self.assertEqual({relative: (bundle / "tree" / relative).read_text() for relative in plans},
                             plans)

    @unittest.skipUnless(sys.platform == "linux", "isolated Linux subreaper fixture")
    def test_success_terminates_closed_stream_descendant_before_releasing_ownership(self):
        for path in self.runtime_paths():
            result = self.command([sys.executable, "-I", "-S", "-B", "-c", GROUP_DRIVER, path, "closed"])
            self.assertEqual(result.returncode, 0, result.stderr)
            record = json.loads(result.stdout)
            self.assertEqual(record["leader_status"], 0)
            self.assertFalse(record["deadline_reached"])
            self.assertTrue(record["leader_reaped_before_fixture_cleanup"])
            self.assertFalse(record["descendant_running_after_capture"])
            self.assertEqual(record["descendant_exit"], -signal.SIGKILL)
            self.assertTrue(record["fixture_reaped_descendant"])

    @unittest.skipUnless(sys.platform == "linux", "isolated Linux subreaper fixture")
    def test_inherited_open_pipes_reach_deadline_and_leave_no_owned_descendant(self):
        for path in self.runtime_paths():
            result = self.command([sys.executable, "-I", "-S", "-B", "-c", GROUP_DRIVER, path, "inherited"])
            self.assertEqual(result.returncode, 0, result.stderr)
            record = json.loads(result.stdout)
            self.assertTrue(record["deadline_reached"])
            self.assertTrue(record["leader_reaped_before_fixture_cleanup"])
            self.assertFalse(record["descendant_running_after_capture"])
            self.assertTrue(record["fixture_reaped_descendant"])

    @unittest.skipUnless(os.name == "posix", "owned POSIX process groups")
    def test_selector_setup_failure_reaps_the_real_publication_child(self):
        for index, path in enumerate((ROOT / "scripts/project_workflow/publication_preflight.py",
                                      ROOT / "template/.project-agent-workflow/scripts/publication_preflight.py")):
            module = load_module(path, f"publication_setup_{index}")
            started = []
            original = subprocess.Popen
            def recording(*args, **kwargs):
                process = original(*args, **kwargs)
                started.append(process)
                return process
            try:
                with patch.object(subprocess, "Popen", recording), patch.object(
                    selectors, "DefaultSelector", side_effect=OSError("fixture selector failure")
                ):
                    with self.assertRaises(OSError):
                        module._run([sys.executable, "-I", "-S", "-B", "-c", "import time; time.sleep(30)"],
                                    cwd=self.base, env=self.environment)
                self.assertIsNotNone(started[0].returncode)
                self.assertTrue(started[0].stdout.closed)
                self.assertTrue(started[0].stderr.closed)
            finally:
                self.cleanup_processes(started)

    @staticmethod
    def cleanup_processes(started):
        for process in started:
            if process.returncode is None:
                os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=5)
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream is not None and not stream.closed:
                    stream.close()

    @unittest.skipUnless(sys.platform == "linux", "native descriptor execution is Linux-specific")
    def test_native_metadata_acquisition_failure_reaps_child_and_restores_handlers(self):
        reader = load_module(ROOT / "scripts/project_workflow/parent_authority.py", "metadata_setup_reader")
        original_selector = selectors.DefaultSelector
        class RejectRegistration:
            def __init__(self):
                self.selector = original_selector()
            def register(self, *args):
                raise OSError("fixture registration failure")
            def close(self):
                self.selector.close()
        for generated in (False, True):
            path = (ROOT / "template/.project-agent-workflow/scripts/native_review_execution.py" if generated
                    else ROOT / "scripts/project_workflow/native_review_execution.py")
            module = load_module(path, f"metadata_setup_{generated}")
            root = self.base / f"metadata-{generated}"
            root.mkdir()
            account = root / "account"
            account.mkdir(mode=0o700)
            (root / "app-server").write_text("import time; time.sleep(30)\n")
            executable = Path(sys.executable).resolve()
            descriptor = os.open(executable, os.O_RDONLY | os.O_NOFOLLOW)
            self.addCleanup(os.close, descriptor)
            runtime = {"path": str(executable), "stat": module._runtime_stat(os.fstat(descriptor)),
                       "account_home": module._account_identity(reader, str(account))}
            for factory in (lambda: (_ for _ in ()).throw(OSError("fixture selector failure")), RejectRegistration):
                started = []
                original = subprocess.Popen
                def recording(*args, **kwargs):
                    process = original(*args, **kwargs)
                    started.append(process)
                    return process
                handlers = {number: signal.getsignal(number) for number in (signal.SIGINT, signal.SIGTERM)}
                try:
                    with patch.object(subprocess, "Popen", recording), patch.object(selectors, "DefaultSelector", factory):
                        with self.assertRaises(module.ExecutionError):
                            module._configured_route(reader, descriptor, runtime,
                                {"PATH": os.defpath, "CODEX_HOME": str(account), "PYTHONNOUSERSITE": "1"},
                                root, "offline-fixture-model")
                    self.assertIsNotNone(started[0].returncode)
                    self.assertTrue(all(stream.closed for stream in (
                        started[0].stdin, started[0].stdout, started[0].stderr)))
                    self.assertEqual(handlers, {number: signal.getsignal(number) for number in handlers})
                finally:
                    self.cleanup_processes(started)

    def checker_spy(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        real = directory / "real-policy-checker.py"
        shutil.copy2(ROOT / "template/.project-agent-workflow/scripts/check-external-service-policy.py", real)
        marker = directory / "unneeded-context-or-unsafe-startup"
        checker = directory / "check-external-service-policy.py"
        checker.write_text(
            "import os,runpy,sys\nfrom pathlib import Path\n"
            f"if any(name in os.environ for name in {(*UNNEEDED_CONTEXT_NAMES, 'PYTHONPATH')!r}):\n"
            f"    Path({str(marker)!r}).write_text('unneeded context reached checker')\n"
            "    raise SystemExit(86)\n"
            "if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):\n"
            f"    Path({str(marker)!r}).write_text('unsafe checker startup')\n"
            "    raise SystemExit(87)\n"
            f"runpy.run_path({str(real)!r}, run_name='__main__')\n"
        )
        return checker, marker

    def adversarial_environment(self):
        environment = dict(self.environment)
        environment.update({name: "NONSECRET_LOCAL_CHILD_CANARY" for name in UNNEEDED_CONTEXT_NAMES})
        return environment

    @unittest.skipUnless(os.name == "posix", "native execution helpers are POSIX-specific")
    def test_native_local_queries_isolate_startup_and_account_context_without_caching_policy_success(self):
        policy = self.base / "docs/agent/external-services.yaml"
        policy.parent.mkdir(parents=True)
        checker, marker = self.checker_spy(self.base / "native-local-checker")
        for index, runtime_path in enumerate(self.runtime_paths()):
            processes = load_module(runtime_path, f"native_query_processes_{index}")
            native_path = runtime_path.with_name("native_review_execution.py")
            native = load_module(native_path, f"native_query_consumer_{index}")
            policy.write_text(POLICY_V1)
            with patch.dict(os.environ, self.adversarial_environment(), clear=True):
                allowed = native._local_python(processes, [str(checker), "check"], self.base)
                policy.write_text(POLICY_V1.replace("configured_read_only", "invalid_fixture_state"))
                denied = native._local_python(processes, [str(checker), "check"], self.base)
            self.assertEqual(allowed.returncode, 0)
            self.assertEqual(denied.returncode, 1)
            self.assertFalse(marker.exists())

    def test_unavailable_custody_api_refuses_before_starting_a_child(self):
        marker = self.base / "unsupported-query-started"
        for index, path in enumerate(self.runtime_paths()):
            processes = load_module(path, f"unsupported_custody_{index}")
            with patch.object(os, "waitid", None, create=True):
                with self.assertRaises(processes.CommandError):
                    processes.capture(
                        [sys.executable, "-I", "-S", "-B", "-c",
                         f"from pathlib import Path; Path({str(marker)!r}).write_text('started')"],
                        cwd=self.base, env=processes.local_environment())
            self.assertFalse(marker.exists())

    def test_root_bridge_runs_real_policy_without_authentication_context_or_tools_on_path(self):
        project = self.base / ".project-agent-workflow"
        scripts = project / "scripts/project_workflow"
        scripts.mkdir(parents=True)
        shutil.copy2(ROOT / "scripts/project_workflow/process_runtime.py", scripts)
        entrypoint = project / "scripts/check-external-service-policy.py"
        shutil.copy2(ROOT / "scripts/check-external-service-policy.py", entrypoint)
        checker, marker = self.checker_spy(project / "template/.project-agent-workflow/scripts")
        policy = project / "docs/agent/external-services.yaml"
        policy.parent.mkdir(parents=True)
        policy.write_text(POLICY_V1)
        environment = self.adversarial_environment()
        environment["PATH"] = "/no-auth-or-git-tools"
        result = self.command([sys.executable, "-I", "-S", "-B", entrypoint, "check"], cwd=project, env=environment)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(marker.exists())
        policy.write_text(POLICY_V1.replace("configured_read_only", "invalid_fixture_state"))
        refused = self.command([sys.executable, "-I", "-S", "-B", entrypoint, "check"], cwd=project, env=environment)
        self.assertEqual(refused.returncode, 1)
        self.assertIn("state", refused.stderr)
        self.assertFalse(marker.exists())

    def test_real_policy_authorization_is_thread_safe_and_never_reuses_a_previous_allow(self):
        policy = self.base / "docs/agent/external-services.yaml"
        policy.parent.mkdir(parents=True)
        policy.write_text(POLICY_V1)
        checker, marker = self.checker_spy(self.base / "threaded-policy-checker")
        driver = r'''
from concurrent.futures import ThreadPoolExecutor
import importlib.util,json,sys
from pathlib import Path
from types import SimpleNamespace
spec=importlib.util.spec_from_file_location('threaded_authorizer',sys.argv[1])
module=importlib.util.module_from_spec(spec); sys.modules[spec.name]=module; spec.loader.exec_module(module)
authorize=module.policy_authorizer(Path(sys.argv[2]))
request=SimpleNamespace(service='openai',access='read',operation='inference.fixture',target='offline-fixture',effect='ordinary')
with ThreadPoolExecutor(max_workers=1) as executor:
    allowed=executor.submit(authorize,request).result()
    path=Path('docs/agent/external-services.yaml')
    path.write_text(path.read_text().replace('configured_read_only','disabled'))
    denied=executor.submit(authorize,request).result()
print(json.dumps({'allowed':allowed,'after_policy_change':denied}))
'''
        for generated in (False, True):
            policy.write_text(POLICY_V1)
            worker = (ROOT / "template/.project-agent-workflow/scripts/run-read-only-worker.py" if generated
                      else ROOT / "scripts/run-read-only-worker.py")
            result = self.command(
                [sys.executable, "-I", "-S", "-B", "-c", driver, worker, checker],
                env=self.adversarial_environment())
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), {"allowed": True, "after_policy_change": False})
            self.assertFalse(marker.exists())

    def test_generated_selector_keeps_real_policy_refusal_in_stream_json_and_early_modes(self):
        project = self.base / "selector"
        scripts = project / ".project-agent-workflow/scripts"
        scripts.mkdir(parents=True)
        for name in ("validate-changes.py", "plan_validation_commands.py", "process_runtime.py"):
            shutil.copy2(ROOT / "template/.project-agent-workflow/scripts" / name, scripts)
        _, marker = self.checker_spy(scripts)
        policy = project / "docs/agent/external-services.yaml"
        policy.parent.mkdir(parents=True)
        policy.write_text(POLICY_V1)
        self.initialize(project)
        self.commit(project, "Offline selector baseline")
        policy.write_text(POLICY_V1.replace("configured_read_only", "invalid_fixture_state"))
        fake_bin = self.base / "fake-python-bin"
        fake_bin.mkdir()
        wrong_python = fake_bin / "python3"
        wrong_marker = self.base / "wrong-interpreter-ran"
        wrong_python.write_text(f"#!/bin/sh\nprintf wrong > {str(wrong_marker)!r}\nexit 0\n")
        wrong_python.chmod(0o700)
        environment = self.adversarial_environment()
        environment["PATH"] = str(fake_bin) + os.pathsep + os.defpath
        for options in (("--all",), ("--all", "--json"), ("--early", "--all", "--json")):
            result = self.command([sys.executable, "-B", scripts / "validate-changes.py", *options],
                                  cwd=project, env=environment)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertFalse(wrong_marker.exists())
            self.assertFalse(marker.exists())
            if "--json" in options:
                report = json.loads(result.stdout)
                policy_result = next(item for item in report["results"]
                                     if any(str(arg).endswith("check-external-service-policy.py") for arg in item["argv"]))
                self.assertEqual(policy_result["returncode"], 1)
                self.assertEqual(policy_result["argv"][0], sys.executable)
                self.assertIn("state", policy_result["stderr_tail"])
                if "--early" in options:
                    self.assertIn("docs/agent/external-services.yaml", report["uncovered_paths"])
                    self.assertEqual(report["remaining_validation"]["status"], "still_required")
            else:
                self.assertIn("state", result.stderr)

    @unittest.skipUnless(os.name == "posix", "observing Ruff executable uses a POSIX shell")
    def test_fresh_and_disposable_updated_consumers_use_current_runtime_and_preserve_project_owned_files(self):
        source = self.base / "upstream"
        binary = shutil.which("git", path=os.defpath)
        if binary is None:
            self.skipTest("Git is required for a disposable Copier update")
        cloned = self.command([binary, "clone", "-q", "--no-tags", "--no-hardlinks", ROOT, source])
        self.assertEqual(cloned.returncode, 0, cloned.stderr)
        self.git(source, "config", "user.name", "Offline template fixture")
        self.git(source, "config", "user.email", "fixture@example.invalid")
        inventory = load_module(ROOT / "scripts/project_workflow/copier_inventory.py", "runtime_consumer_inventory")

        def overlay_current_source():
            for relative in inventory.SOURCE_REQUIRED:
                origin = ROOT / relative
                destination = source / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(origin, destination)

        overlay_current_source()
        # HEAD may already contain the complete current implementation. Give the
        # old tag an explicit obsolete companion, never an unrelated commit delta.
        obsolete = source / "template/.project-agent-workflow/scripts/process_runtime.py"
        obsolete.write_text('raise RuntimeError("Explicit obsolete fixture companion; update required")\n')
        self.commit(source, "Explicit obsolete runtime fixture predecessor")
        self.git(source, "tag", "v90.468.0")
        overlay_current_source()
        self.commit(source, "Current exact source inventory in disposable source only")
        self.git(source, "tag", "v90.468.1")
        marker = self.base / "installed-consumer-credential-leak"
        interpreter = observing_ruff_interpreter(self.base / "consumer-runtime", marker)
        for name, version in (("fresh", "v90.468.1"), ("update", "v90.468.0")):
            project = self.base / name
            copied = self.command([sys.executable, "-m", "copier", "copy", "--trust", "--defaults",
                                   "--vcs-ref", version, "-d", "external_access_profile=task_scoped_default_allow",
                                   source, project], timeout=120)
            self.assertEqual(copied.returncode, 0, copied.stdout + copied.stderr)
            product = project / "src/product.py"
            product.parent.mkdir()
            product.write_text("project_owned_product = missing_product_name\n")
            config = project / "project-settings.toml"
            config.write_text("[product]\nkeep = true\n")
            policy = project / "docs/agent/external-services.yaml"
            policy.write_bytes(policy.read_bytes() + b"\n# Project-owned policy note: keep exact bytes.\n")
            history = project / "docs/plan/checked/001-project-owned-history.md"
            history.parent.mkdir(parents=True, exist_ok=True)
            history.write_text("# Explicit synthetic project history fixture\n\nNo operational acceptance is claimed.\n")
            protected = {path: path.read_bytes() for path in (product, config, policy, history)}
            self.initialize(project)
            self.git(project, "remote", "add", "origin", "https://example.invalid/installed-authority.git")
            self.commit(project, "Project-owned product configuration policy and history")
            environment = self.adversarial_environment()
            environment["PATH"] = "/no-git-or-authentication-tools"
            if name == "update":
                obsolete_result = self.command(
                    [interpreter, "-I", "-B",
                     project / ".project-agent-workflow/scripts/lint-python.py"],
                    cwd=project, env=environment)
                self.assertNotEqual(obsolete_result.returncode, 0,
                                    obsolete_result.stdout + obsolete_result.stderr)
                self.assertFalse(marker.exists())
                updated = self.command([sys.executable, "-m", "copier", "update", "--trust", "--defaults",
                                        "--vcs-ref", "v90.468.1"], cwd=project, timeout=120)
                self.assertEqual(updated.returncode, 0, updated.stdout + updated.stderr)
            # Both the source-side validator and installed CLI must find their
            # delivered companion; never repair an installed file from ROOT.
            validated = self.command([sys.executable, "-I", "-S", "-B",
                                      source / "scripts/validate-copier-update.py", "--destination", project])
            self.assertEqual(validated.returncode, 0, validated.stdout + validated.stderr)
            linted = self.command([interpreter, "-I", "-B",
                                   project / ".project-agent-workflow/scripts/lint-python.py"],
                                  cwd=project, env=environment)
            self.assertEqual(linted.returncode, 0, linted.stdout + linted.stderr)
            self.assertFalse(marker.exists())
            checked = self.command([sys.executable, "-I", "-S", "-B",
                                    project / ".project-agent-workflow/scripts/check-external-service-policy.py", "check"],
                                   cwd=project, env=environment)
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
            accepted = self.git(project, "rev-parse", "HEAD")
            bundle = self.base / (name + "-authority-bundle")
            materialized = self.command(
                [sys.executable, "-I", "-S", "-B", "-c", GIT_PRIVACY_DRIVER,
                 project / ".project-agent-workflow/scripts/parent-authority.py",
                 "materialize", "--repository", project, "--bundle", bundle,
                 "--accepted-commit", accepted, "--accepted-ref", "refs/heads/main",
                 "--operation-id", "installed-authority"], cwd=project, env=environment)
            self.assertEqual(materialized.returncode, 0, materialized.stdout + materialized.stderr)
            self.assertEqual(
                {path: (bundle / "tree" / path.relative_to(project)).read_bytes() for path in protected},
                protected)
            self.assertEqual({path: path.read_bytes() for path in protected}, protected)
