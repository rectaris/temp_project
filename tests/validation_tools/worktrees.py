"""Disposable-repository tests for parent-owned worktrees."""

from __future__ import annotations

import atexit
import hashlib
import importlib.util
import json
import os
import pwd
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest import mock
from pathlib import Path

from .support import ROOT, load_module


ERA_FIXTURES = ROOT / "tests/fixtures/execution-state-era"


def _authority_directory() -> Path:
    """Stage the era scripts neighbourhood the group authority expects.

    Stage D-5R B5 retired the root group authority and its adapter;
    the surviving manager and guard are the subjects under test, so
    the scratch directory pairs the pinned era authority, adapter and
    wrapper/core with live copies of the manager and the guard
    package, reproducing the sibling layout their loaders resolve
    (Amendment 11, consultation
    2026-12-12-stageD5-impl-b5-followthrough-r2 Q2).
    """

    directory = Path(tempfile.mkdtemp(prefix="worktree-authority-"))
    atexit.register(shutil.rmtree, directory, ignore_errors=True)
    for source in (
        ERA_FIXTURES / "managed/parallel-plan-state.py",
        ERA_FIXTURES / "root-managed/plan-execution-state.py",
        ERA_FIXTURES / "root-managed/execution-state-core.py",
        ERA_FIXTURES / "root-managed/restructure-plan.py",
        ERA_FIXTURES / "root-managed/run-parallel-plans.py",
        ROOT / "scripts/manage-task-worktrees.py",
        ROOT / "scripts/check-agent-log-manifest.py",
        # The pinned authority reads its validation-command parser as
        # a sibling when checking members' validation inputs; stage
        # the surviving root parser beside it.
        ROOT / "scripts/plan_validation_commands.py",
    ):
        shutil.copy2(source, directory / source.name)
    package = directory / "project_workflow"
    package.mkdir()
    shutil.copy2(
        ROOT / "scripts/project_workflow/worktree_guard.py",
        package / "worktree_guard.py",
    )
    return directory


AUTHORITY_DIRECTORY = _authority_directory()
GROUP_MODULE = load_module(
    AUTHORITY_DIRECTORY / "parallel-plan-state.py", "worktree_group_authority"
)

SCRIPT = AUTHORITY_DIRECTORY / "manage-task-worktrees.py"


def load_worktree_module():
    spec = importlib.util.spec_from_file_location("manage_plan_worktrees", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load managed-worktree module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WORKTREE_MODULE = load_worktree_module()
GUARD_MODULE = WORKTREE_MODULE.guard
SOURCE_REF = "refs/heads/dev"


def plan_selector(plan_path: str) -> dict:
    """Name one plan task the way the ownership records key it."""

    return {"kind": GUARD_MODULE.PLAN_TASK, "identity": {"path": plan_path}}


def git(repository: Path, *arguments: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repository), *arguments],
        check=check,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def install_executable(repository: Path, relative: str) -> Path:
    path = repository / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def _accepted_base_state(repository: Path, allowed_root: Path, paths: dict) -> dict:
    """Observe owned fixture data, not lock-file timestamps or Git internals."""

    def files(root: Path) -> dict | None:
        if not root.exists():
            return None
        observed = {}
        for parent, directories, names in os.walk(root, followlinks=False):
            directories[:] = sorted(name for name in directories if name != ".git")
            for name in sorted(directories + names):
                if name == ".git":
                    continue
                path = Path(parent) / name
                metadata = path.lstat()
                value = (
                    ("link", os.readlink(path)) if path.is_symlink()
                    else ("file", path.read_bytes()) if path.is_file()
                    else ("directory",)
                )
                observed[str(path.relative_to(root))] = (metadata.st_mode, value)
        return observed

    records = {}
    for key in ("record", "journal", "publication"):
        path = paths[key]
        if path.exists():
            metadata = path.stat()
            records[key] = (
                path.read_bytes(), metadata.st_mode, metadata.st_ino,
                metadata.st_mtime_ns, metadata.st_ctime_ns, metadata.st_nlink,
            )
        else:
            records[key] = None
    return {
        "records": records,
        "refs": git(repository, "for-each-ref", "--format=%(refname) %(objectname)").stdout,
        "worktrees": git(repository, "worktree", "list", "--porcelain").stdout,
        "source_index": git(repository, "diff", "--cached", "--binary", "HEAD").stdout,
        "source": files(repository),
        "managed": files(allowed_root),
    }




class ManagedPlanWorktreesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.repository = self.base / "repository"
        self.allowed_root = self.base / "managed"
        self.home = self.base / "home"
        self.repository.mkdir()
        self.allowed_root.mkdir(mode=0o700)
        self.allowed_root.chmod(0o700)
        self.home.mkdir(mode=0o700)
        git(self.repository, "init", "-q", "-b", "dev")
        git(self.repository, "config", "user.name", "Worktree Test")
        git(self.repository, "config", "user.email", "worktree@example.invalid")
        git(self.repository, "remote", "add", "origin", "git@github.com:example/project.git")
        plan = self.repository / "docs/plan/active/278-example.md"
        plan.parent.mkdir(parents=True)
        plan.write_text(
            "status: in_progress\nprimary_invariant: example\nwrite_scope:\n  - file.txt\n",
            encoding="utf-8",
        )
        (self.repository / "file.txt").write_text("baseline\n", encoding="utf-8")
        install_executable(self.repository, ".githooks/pre-commit")
        git(self.repository, "add", ".")
        git(self.repository, "commit", "-qm", "baseline")
        self.plan = "docs/plan/active/278-example.md"
        self.target = self.allowed_root / "plan-278"
        self.metadata_paths = WORKTREE_MODULE.metadata_paths(
            WORKTREE_MODULE.repository_identity(self.repository),
            plan_selector(self.plan),
        )

    def tearDown(self) -> None:
        for key in ("record", "journal", "lock"):
            self.metadata_paths[key].unlink(missing_ok=True)
        try:
            self.metadata_paths["directory"].rmdir()
        except OSError:
            pass
        self.temp.cleanup()

    def run_command(
        self,
        *arguments: str,
        cwd: Path | None = None,
        home: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *arguments],
            cwd=cwd or self.repository,
            env={**os.environ, "HOME": str(home or self.home)},
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def create(self, *, owner: str = "owner-a") -> subprocess.CompletedProcess[str]:
        return self.run_command(
            "create",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--worktree",
            str(self.target),
            "--branch",
            "plan/278",
            "--owner-id",
            owner,
        )

    def record_path(self, result: subprocess.CompletedProcess[str]) -> Path:
        return Path(json.loads(result.stdout)["record"])

    def session_description(
        self, first_scope: str | list[str], *, partner_input: str = "none",
        partner_validation: str | None = None,
    ) -> tuple:
        group = GROUP_MODULE
        second = "docs/plan/active/279-partner.md"
        label = "docs/plan/execution-groups/session-pair.json"
        documents = (
            (self.plan, first_scope, "none"),
            (second, "src/partner.py", partner_input),
        )
        members = []
        for path, scope, required in documents:
            scope = [scope] if isinstance(scope, str) else scope
            scope_text = "\n".join(f"  - {entry}" for entry in scope)
            content = (
                "status: in_progress\nplan_purpose: implementation\n"
                f"write_scope:\n{scope_text}\nrequired_specs:\n  - {required}\n"
                f"execution_group: {label}\n"
            )
            if path == second and partner_validation:
                content += f"focused_validation:\n  - {partner_validation}\n"
            (self.repository / path).write_text(content, encoding="utf-8")
            members.append({
                "plan_id": Path(path).name[:3], "plan_path": path,
                "plan_digest": group.digest(content),
                "write_scope_digest": group.canonical_digest(scope),
                "implementation_mode": "parent_direct",
            })
        description = {
            "schema_version": 2, "group_id": "session-pair",
            "target_ref": SOURCE_REF,
            "declared_independence": "independent product changes with reviewed input scopes",
            "members": members,
        }
        return group, description, label

    def test_session_scope_admits_product_tooling_but_rejects_partner_specs(self) -> None:
        for path in (
            "scripts/product-tool.py", "scripts/project_workflow/product.py",
            ".project-agent-workflow/scripts/product-tool.py",
            "template/.project-agent-workflow/scripts/product-tool.py",
            "template/.project-agent-workflow/docs/agent/PROJECT_PRODUCT.md",
            ["scripts/product-tool.py", "template/.project-agent-workflow/scripts/product-tool.py"],
            "src/planlib.py", "docs/product/SPEC_SECURITY.md",
            "template/.project-agent-workflow/src/planlib.py",
            "template/.project-agent-workflow/docs/product/SPEC_SECURITY.md",
        ):
            with self.subTest(path=path):
                group, description, label = self.session_description(path)
                self.assertEqual(len(group.resolve_group_members(self.repository, description, label)), 2)
        group, description, label = self.session_description(
            "docs/agent/PROJECT_PRODUCT.md", partner_input="docs/agent/PROJECT_PRODUCT.md",
        )
        with self.assertRaisesRegex(group.GroupError, "partner input"):
            group.resolve_group_members(self.repository, description, label)

    def test_session_scope_preserves_candidate_denials_and_shared_controls(self) -> None:
        group, description, label = self.session_description("docs/agent/PROJECT_PRODUCT.md")
        self.assertEqual(len(group.resolve_group_members(self.repository, description, label)), 2)
        description["schema_version"] = 1
        for member in description["members"]:
            member.pop("implementation_mode")
        with self.assertRaisesRegex(group.GroupError, "authority"):
            group.resolve_group_members(self.repository, description, label)
        for path in (
            "scripts/manage-task-worktrees.py", ".githooks/pre-commit",
            "docs/agent/SPEC_PLAN_WORKFLOW.md", "scripts/plan-execution-state.py",
            "template/.project-agent-workflow/scripts/manage-task-worktrees.py",
            "template/.project-agent-workflow/scripts/worktree_guard.py",
            "template/.project-agent-workflow/scripts/security_rules.py",
            "template/.project-agent-workflow/scripts/agent_log_manifest.py",
            "template/.project-agent-workflow/scripts/lint-python.py",
            "scripts/project_workflow/worktree_guard.py",
            "scripts/project_workflow/plan_authoring.py",
            "template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md",
            "template/.project-agent-workflow/hooks/pre_tool_hardening_gate.py",
            "template/.githooks/pre-commit", "template/AGENTS.md.jinja",
        ):
            with self.subTest(path=path):
                group, description, label = self.session_description(path)
                with self.assertRaisesRegex(group.GroupError, "authority"):
                    group.resolve_group_members(self.repository, description, label)

    def test_session_scope_protects_every_validation_path_operand(self) -> None:
        cases = (
            ("pytest tests/focused.py", "tests/focused.py"),
            ("python3 -m pytest tests/focused.py::TestCase", "tests/focused.py"),
            ("uv run pytest tests/first.py tests/focused.py", "tests/focused.py"),
            ("pytest", "tests/focused.py"),
            ("python3 -m py_compile scripts/first.py scripts/focused.py", "scripts/focused.py"),
            ("python3 scripts/project_workflow/copier_fixture.py --check tests/copier-update.sh",
             "tests/copier-update.sh"),
            ("bash -n scripts/product.sh", "scripts/product.sh"),
            ("npm run test", "package.json"),
            ("uv run pytest tests/first.py", "uv.lock"),
        )
        for command, path in cases:
            with self.subTest(command=command, path=path):
                group, description, label = self.session_description(
                    path, partner_validation=command,
                )
                with self.assertRaisesRegex(group.GroupError, "partner input"):
                    group.resolve_group_members(self.repository, description, label)

    def interrupt_before_hook_normalization(self) -> subprocess.CompletedProcess[str]:
        crash = self.base / "interrupt-hook-normalization.py"
        crash.write_text(
            "import importlib.util, sys\n"
            "spec = importlib.util.spec_from_file_location('m', sys.argv[1])\n"
            "module = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(module)\n"
            "def interrupt(*_args):\n"
            "    raise SystemExit(9)\n"
            "module.normalize_required_hook_modes = interrupt\n"
            "sys.argv = ['manage-task-worktrees.py'] + sys.argv[2:]\n"
            "raise SystemExit(module.main())\n",
            encoding="utf-8",
        )
        previous_umask = os.umask(0o002)
        try:
            return subprocess.run(
                [
                    sys.executable,
                    str(crash),
                    str(SCRIPT),
                    "create",
                    self.plan,
                    "--allowed-root",
                    str(self.allowed_root),
                    "--worktree",
                    str(self.target),
                    "--branch",
                    "plan/278",
                    "--owner-id",
                    "owner-a",
                ],
                cwd=self.repository,
                env={**os.environ, "HOME": str(self.home)},
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        finally:
            os.umask(previous_umask)

    def test_create_normalizes_the_generated_layout_root_hook(self) -> None:
        previous_umask = os.umask(0o002)
        try:
            created = self.create()
        finally:
            os.umask(previous_umask)
        self.assertEqual(created.returncode, 0, created.stderr)
        self.assertEqual(
            (self.target / ".githooks/pre-commit").stat().st_mode & 0o777,
            0o755,
        )
        self.assertFalse((self.target / "template/.githooks/pre-commit").exists())

    def test_create_rejects_missing_profile_hook_before_mutation(self) -> None:
        (self.repository / ".githooks/pre-commit").unlink()
        install_executable(self.repository, "scripts/check-copier-template.py")
        git(self.repository, "add", "-A")
        git(self.repository, "commit", "-qm", "remove required root hook")

        rejected = self.create()

        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("missing its required root hook", rejected.stderr)
        self.assertFalse(self.target.exists())
        self.assertIsNone(
            WORKTREE_MODULE.exact_ref_tip(self.repository, "refs/heads/plan/278")
        )
        self.assertFalse(self.metadata_paths["record"].exists())
        self.assertFalse(self.metadata_paths["journal"].exists())

    def test_create_normalizes_only_the_source_layout_required_hooks(self) -> None:
        install_executable(self.repository, "template/.githooks/pre-commit")
        install_executable(self.repository, "tools/unrelated-executable")
        git(self.repository, "add", ".")
        git(self.repository, "commit", "-qm", "add source-template hooks")
        previous_umask = os.umask(0o002)
        try:
            created = self.create()
        finally:
            os.umask(previous_umask)
        self.assertEqual(created.returncode, 0, created.stderr)
        for relative in (".githooks/pre-commit", "template/.githooks/pre-commit"):
            self.assertEqual((self.target / relative).stat().st_mode & 0o777, 0o755)
        self.assertEqual(
            (self.target / "tools/unrelated-executable").stat().st_mode & 0o777,
            0o775,
        )

    def test_registered_create_recovery_normalizes_before_record_publication(self) -> None:
        interrupted = self.interrupt_before_hook_normalization()
        self.assertEqual(interrupted.returncode, 9, interrupted.stderr)
        hook = self.target / ".githooks/pre-commit"
        self.assertEqual(hook.stat().st_mode & 0o777, 0o775)
        self.assertFalse(self.metadata_paths["record"].exists())
        self.assertTrue(self.metadata_paths["journal"].exists())

        recovered = self.create()
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        self.assertEqual(hook.stat().st_mode & 0o777, 0o755)
        self.assertTrue(self.metadata_paths["record"].exists())
        self.assertFalse(self.metadata_paths["journal"].exists())

    def test_registered_create_recovery_rejects_a_hard_linked_hook(self) -> None:
        interrupted = self.interrupt_before_hook_normalization()
        self.assertEqual(interrupted.returncode, 9, interrupted.stderr)
        hook = self.target / ".githooks/pre-commit"
        hook.unlink()
        os.link(self.target / "file.txt", hook)

        rejected = self.create()
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("single-linked regular file", rejected.stderr)
        self.assertFalse(self.metadata_paths["record"].exists())
        self.assertTrue(self.metadata_paths["journal"].exists())

    def test_registered_create_recovery_rejects_a_symlinked_hook_directory(self) -> None:
        interrupted = self.interrupt_before_hook_normalization()
        self.assertEqual(interrupted.returncode, 9, interrupted.stderr)
        hook_directory = self.target / ".githooks"
        (hook_directory / "pre-commit").unlink()
        hook_directory.rmdir()
        outside = self.base / "outside-hooks"
        install_executable(self.base, "outside-hooks/pre-commit")
        hook_directory.symlink_to(outside, target_is_directory=True)

        rejected = self.create()
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("missing or unsafe", rejected.stderr)
        self.assertFalse(self.metadata_paths["record"].exists())
        self.assertTrue(self.metadata_paths["journal"].exists())

    def test_create_preserves_dirty_primary_and_supports_linked_invocation(self) -> None:
        (self.repository / "file.txt").write_text("dirty tracked\n", encoding="utf-8")
        (self.repository / "untracked.txt").write_text("dirty untracked\n", encoding="utf-8")
        before = git(
            self.repository, "status", "--porcelain=v1", "-z", "--untracked-files=all"
        ).stdout
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        self.assertEqual(
            git(self.repository, "status", "--porcelain=v1", "-z", "--untracked-files=all").stdout,
            before,
        )
        record_path = self.record_path(created)
        self.assertEqual(record_path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(git(self.target, "branch", "--show-current").stdout.strip(), "plan/278")
        inspected = self.run_command(
            "inspect", self.plan, "--allowed-root", str(self.allowed_root), cwd=self.target
        )
        self.assertEqual(inspected.returncode, 0, inspected.stderr)

    def test_create_rejects_collisions_symlinks_and_uncommitted_plan(self) -> None:
        git(self.repository, "branch", "plan/278")
        self.assertNotEqual(self.create().returncode, 0)
        self.assertFalse(self.metadata_paths["journal"].exists())
        git(self.repository, "branch", "-D", "plan/278")
        self.target.mkdir()
        self.assertNotEqual(self.create().returncode, 0)
        self.target.rmdir()
        symlink_root = self.base / "managed-link"
        symlink_root.symlink_to(self.allowed_root, target_is_directory=True)
        result = self.run_command(
            "create",
            self.plan,
            "--allowed-root",
            str(symlink_root),
            "--worktree",
            str(symlink_root / "plan-278"),
            "--branch",
            "plan/278",
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(result.returncode, 0)
        (self.repository / self.plan).write_text("changed\n", encoding="utf-8")
        self.assertNotEqual(self.create().returncode, 0)

    def test_create_rejects_an_allowed_root_that_contains_the_repository(self) -> None:
        result = self.run_command(
            "create",
            self.plan,
            "--allowed-root",
            str(self.base),
            "--worktree",
            str(self.base / "plan-278"),
            "--branch",
            "plan/278",
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("forbidden broad or repository path", result.stderr)

    def test_resume_preserves_dirty_work_and_rejects_duplicate_owner(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        (self.target / "file.txt").write_text("retained\n", encoding="utf-8")
        (self.target / "new.txt").write_text("retained untracked\n", encoding="utf-8")
        before = git(
            self.target, "status", "--porcelain=v1", "-z", "--untracked-files=all"
        ).stdout
        other = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-b",
        )
        self.assertNotEqual(other.returncode, 0)
        resumed = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertEqual(
            git(self.target, "status", "--porcelain=v1", "-z", "--untracked-files=all").stdout,
            before,
        )

    def test_create_rejects_a_second_owner_across_allowed_roots(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        other_root = self.base / "managed-other"
        other_root.mkdir(mode=0o700)
        other_root.chmod(0o700)
        duplicate = self.run_command(
            "create",
            self.plan,
            "--allowed-root",
            str(other_root),
            "--worktree",
            str(other_root / "plan-278"),
            "--branch",
            "plan/278-other",
            "--owner-id",
            "owner-b",
        )
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertIn("ownership record already exists", duplicate.stderr)

    def test_origin_change_does_not_create_another_ownership_namespace(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        git(self.repository, "remote", "set-url", "origin", "https://github.com/example/project.git")
        other_root = self.base / "managed-origin-change"
        other_root.mkdir(mode=0o700)
        other_root.chmod(0o700)
        duplicate = self.run_command(
            "create",
            self.plan,
            "--allowed-root",
            str(other_root),
            "--worktree",
            str(other_root / "plan-278"),
            "--branch",
            "plan/278-origin-change",
            "--owner-id",
            "owner-b",
        )
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertIn("ownership record already exists", duplicate.stderr)

    def test_home_change_does_not_change_the_ownership_namespace(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        other_home = self.base / "other-home"
        other_home.mkdir(mode=0o700)
        resumed = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
            home=other_home,
        )
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertEqual(
            self.record_path(created),
            Path(json.loads(resumed.stdout)["record"]),
        )
        account_home = Path(pwd.getpwuid(os.getuid()).pw_dir)
        rejected = self.run_command(
            "create",
            self.plan,
            "--allowed-root",
            str(account_home),
            "--worktree",
            str(account_home / "project-agent-workflow-forbidden-test"),
            "--branch",
            "plan/forbidden-home",
            "--owner-id",
            "owner-a",
            home=other_home,
        )
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("forbidden broad or repository path", rejected.stderr)

    def test_resume_rejects_replaced_record_branch_and_worktree(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        record_path = self.record_path(created)
        record = json.loads(record_path.read_text(encoding="utf-8"))
        record["worktree_path"] = str(self.allowed_root / "other")
        record_path.write_text(json.dumps(record), encoding="utf-8")
        os.chmod(record_path, 0o600)
        replaced = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(replaced.returncode, 0)

        record_path.unlink()
        metadata = self.allowed_root / ".project-agent-workflow-parent-worktrees"
        for path in metadata.glob("*.journal.json"):
            path.unlink()
        git(self.repository, "worktree", "remove", str(self.target))
        git(self.repository, "branch", "-D", "plan/278")
        recreated = self.create()
        self.assertEqual(recreated.returncode, 0, recreated.stderr)
        git(self.target, "checkout", "--detach", "-q")
        switched = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(switched.returncode, 0)

    def test_interrupted_create_journal_is_reported_without_deletion(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        record_path = self.record_path(created)
        journal_path = record_path.with_name(record_path.name.replace(".json", ".journal.json"))
        shutil.copyfile(record_path, journal_path)
        os.chmod(journal_path, 0o600)
        record_path.unlink()
        marker = self.target / "retained.txt"
        marker.write_text("keep\n", encoding="utf-8")
        result = self.run_command(
            "inspect", self.plan, "--allowed-root", str(self.allowed_root)
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("interrupted create journal", result.stderr)
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep\n")

    def test_expired_lease_allows_new_owner_and_advances_accepted_tip(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        (self.target / "file.txt").write_text("committed\n", encoding="utf-8")
        git(self.target, "add", "file.txt")
        git(self.target, "commit", "-qm", "managed change")
        record_path = self.record_path(created)
        record = json.loads(record_path.read_text(encoding="utf-8"))
        record["owner"]["lease_expires_at"] = int(time.time()) - 1
        unsigned = dict(record)
        unsigned.pop("content_digest")
        record["content_digest"] = "sha256:" + __import__("hashlib").sha256(
            json.dumps(unsigned, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest()
        record_path.write_text(json.dumps(record), encoding="utf-8")
        os.chmod(record_path, 0o600)
        result = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-b",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        updated = json.loads(record_path.read_text(encoding="utf-8"))
        self.assertEqual(updated["owner"]["id"], "owner-b")
        self.assertEqual(updated["accepted_tip"], git(self.target, "rev-parse", "HEAD").stdout.strip())

    def test_resume_recovers_its_exact_interrupted_journal(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        record_path = self.record_path(created)
        journal_path = record_path.with_name(record_path.name.replace(".json", ".journal.json"))
        pending = json.loads(record_path.read_text(encoding="utf-8"))
        pending["owner"]["lease_expires_at"] += 60
        unsigned = dict(pending)
        unsigned.pop("content_digest")
        pending["content_digest"] = "sha256:" + __import__("hashlib").sha256(
            json.dumps(unsigned, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest()
        journal_path.write_text(json.dumps(pending), encoding="utf-8")
        os.chmod(journal_path, 0o600)
        inspected = self.run_command(
            "inspect", self.plan, "--allowed-root", str(self.allowed_root)
        )
        self.assertEqual(inspected.returncode, 0, inspected.stderr)
        self.assertTrue(json.loads(inspected.stdout)["pending_resume"])
        resumed = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertFalse(journal_path.exists())

    def test_same_owner_can_advance_past_a_stale_resume_journal(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        record_path = self.record_path(created)
        pending = json.loads(record_path.read_text(encoding="utf-8"))
        pending["owner"]["lease_expires_at"] += 60
        unsigned = dict(pending)
        unsigned.pop("content_digest")
        pending["content_digest"] = "sha256:" + __import__("hashlib").sha256(
            json.dumps(
                unsigned,
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode()
        ).hexdigest()
        journal_path = record_path.with_name(
            record_path.name.replace(".json", ".journal.json")
        )
        journal_path.write_text(json.dumps(pending), encoding="utf-8")
        os.chmod(journal_path, 0o600)
        (self.target / "file.txt").write_text("advanced\n", encoding="utf-8")
        git(self.target, "add", "file.txt")
        git(self.target, "commit", "-qm", "advance after interrupted resume")
        resumed = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertFalse(journal_path.exists())
        updated = json.loads(record_path.read_text(encoding="utf-8"))
        self.assertEqual(
            updated["accepted_tip"],
            git(self.target, "rev-parse", "HEAD").stdout.strip(),
        )

    def test_expired_owner_can_replace_a_stale_resume_journal(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        record_path = self.record_path(created)
        record = json.loads(record_path.read_text(encoding="utf-8"))
        record["owner"]["lease_expires_at"] = int(time.time()) - 1
        unsigned = dict(record)
        unsigned.pop("content_digest")
        record["content_digest"] = "sha256:" + __import__("hashlib").sha256(
            json.dumps(
                unsigned,
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode()
        ).hexdigest()
        record_path.write_text(json.dumps(record), encoding="utf-8")
        os.chmod(record_path, 0o600)
        pending = dict(record)
        pending["owner"] = {
            "id": "owner-a",
            "lease_expires_at": int(time.time()) + 3600,
        }
        unsigned = dict(pending)
        unsigned.pop("content_digest")
        pending["content_digest"] = "sha256:" + __import__("hashlib").sha256(
            json.dumps(
                unsigned,
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode()
        ).hexdigest()
        journal_path = record_path.with_name(
            record_path.name.replace(".json", ".journal.json")
        )
        journal_path.write_text(json.dumps(pending), encoding="utf-8")
        os.chmod(journal_path, 0o600)
        inspected = self.run_command(
            "inspect", self.plan, "--allowed-root", str(self.allowed_root)
        )
        self.assertEqual(inspected.returncode, 0, inspected.stderr)
        self.assertTrue(json.loads(inspected.stdout)["pending_resume"])
        resumed = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-b",
        )
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertFalse(journal_path.exists())

    def test_create_rejects_checkout_filters(self) -> None:
        (self.repository / ".gitattributes").write_text("file.txt filter=probe\n", encoding="utf-8")
        git(self.repository, "add", ".gitattributes")
        git(self.repository, "commit", "-qm", "add checkout filter")
        (self.repository / ".gitattributes").write_text("", encoding="utf-8")
        marker = self.base / "filter-ran"
        git(
            self.repository,
            "config",
            "filter.probe.smudge",
            f"tee {marker}",
        )
        result = self.create()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("rejects checkout filters", result.stderr)
        self.assertFalse(marker.exists())

    def test_create_does_not_run_external_diff_drivers(self) -> None:
        (self.repository / ".gitattributes").write_text("file.txt diff=probe\n", encoding="utf-8")
        git(self.repository, "add", ".gitattributes")
        git(self.repository, "commit", "-qm", "add diff driver")
        marker = self.base / "diff-ran"
        git(self.repository, "config", "diff.probe.command", f"touch {marker}")
        (self.repository / "file.txt").write_text("dirty\n", encoding="utf-8")
        result = self.create()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(marker.exists())

    def test_raw_snapshot_ignores_caller_global_excludes(self) -> None:
        config = self.home / ".config/git"
        config.mkdir(parents=True)
        (config / "ignore").write_text("untracked.txt\n", encoding="utf-8")
        untracked = self.repository / "untracked.txt"
        untracked.write_text("first\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"HOME": str(self.home)}, clear=False):
            before = WORKTREE_MODULE.raw_worktree_digest(self.repository)
            untracked.write_text("second\n", encoding="utf-8")
            after = WORKTREE_MODULE.raw_worktree_digest(self.repository)
        self.assertNotEqual(before, after)

    def test_create_does_not_run_dirty_clean_filters(self) -> None:
        marker = self.base / "clean-filter-ran"
        git(self.repository, "config", "filter.probe.clean", f"tee {marker}")
        (self.repository / ".gitattributes").write_text("file.txt filter=probe\n", encoding="utf-8")
        (self.repository / "file.txt").write_text("dirty\n", encoding="utf-8")
        result = self.create()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(marker.exists())

    def test_create_rejects_a_registered_worktree_as_allowed_root(self) -> None:
        linked = self.base / "linked"
        git(self.repository, "worktree", "add", "-q", "-b", "linked-root", str(linked), "HEAD")
        linked.chmod(0o700)
        result = self.run_command(
            "create",
            self.plan,
            "--allowed-root",
            str(linked),
            "--worktree",
            str(linked / "nested"),
            "--branch",
            "plan/nested",
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("registered worktree", result.stderr)

    def test_create_rejects_a_target_nested_under_a_registered_worktree(self) -> None:
        linked = self.allowed_root / "linked"
        git(self.repository, "worktree", "add", "-q", "-b", "linked-root", str(linked), "HEAD")
        linked.chmod(0o700)
        result = self.run_command(
            "create",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--worktree",
            str(linked / "nested"),
            "--branch",
            "plan/nested",
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("registered worktree", result.stderr)

    def test_create_rejects_a_writable_nested_target_parent(self) -> None:
        nested = self.allowed_root / "shared"
        nested.mkdir(mode=0o777)
        nested.chmod(0o777)
        result = self.run_command(
            "create",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--worktree",
            str(nested / "plan-278"),
            "--branch",
            "plan/278",
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("group- or world-writable", result.stderr)

    def test_create_never_populates_a_replacement_target_parent(self) -> None:
        parent = self.allowed_root / "stable-parent"
        parent.mkdir(mode=0o700)
        target = parent / "plan-278"
        moved_parent = self.allowed_root / "moved-parent"
        original_git = WORKTREE_MODULE.git
        exchanged = False

        def racing_git(
            repository: Path,
            *arguments: str,
            check: bool = True,
            pass_fds: tuple[int, ...] = (),
        ) -> subprocess.CompletedProcess[bytes]:
            nonlocal exchanged
            if arguments[:2] == ("worktree", "add") and not exchanged:
                parent.rename(moved_parent)
                parent.mkdir(mode=0o700)
                exchanged = True
            return original_git(
                repository,
                *arguments,
                check=check,
                pass_fds=pass_fds,
            )

        args = SimpleNamespace(
            plan=self.plan,
            direct_task=None,
            purpose=None,
            source_ref=None,
            allowed_root=str(self.allowed_root),
            worktree=str(target),
            branch="plan/278",
            owner_id="owner-a",
            lease_seconds=3600,
        )
        previous = Path.cwd()
        try:
            os.chdir(self.repository)
            with (
                mock.patch.object(
                    WORKTREE_MODULE,
                    "repository_root",
                    return_value=self.repository.resolve(),
                ),
                mock.patch.object(WORKTREE_MODULE, "git", side_effect=racing_git),
            ):
                with self.assertRaisesRegex(
                    WORKTREE_MODULE.WorktreeError,
                    "parent or target changed",
                ):
                    WORKTREE_MODULE.create(args)
        finally:
            os.chdir(previous)
        self.assertFalse(target.exists())
        self.assertTrue((moved_parent / "plan-278").exists())

    def test_create_recovers_after_post_add_verification_failure(self) -> None:
        original_snapshot = WORKTREE_MODULE.snapshot_source
        snapshots = 0

        def changed_snapshot(repository: Path) -> tuple[bytes, bytes]:
            nonlocal snapshots
            snapshots += 1
            observed = original_snapshot(repository)
            if snapshots == 2:
                return observed[0], observed[1] + b"changed"
            return observed

        args = SimpleNamespace(
            plan=self.plan,
            direct_task=None,
            purpose=None,
            source_ref=None,
            allowed_root=str(self.allowed_root),
            worktree=str(self.target),
            branch="plan/278",
            owner_id="owner-a",
            lease_seconds=3600,
        )
        previous = Path.cwd()
        try:
            os.chdir(self.repository)
            with (
                mock.patch.object(
                    WORKTREE_MODULE,
                    "repository_root",
                    return_value=self.repository.resolve(),
                ),
                mock.patch.object(
                    WORKTREE_MODULE,
                    "snapshot_source",
                    side_effect=changed_snapshot,
                ),
            ):
                with self.assertRaisesRegex(
                    WORKTREE_MODULE.WorktreeError,
                    "ordinary checkout state changed",
                ):
                    WORKTREE_MODULE.create(args)
        finally:
            os.chdir(previous)
        recovered = self.create()
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        self.assertFalse(
            self.record_path(recovered)
            .with_name(self.record_path(recovered).name.replace(".json", ".journal.json"))
            .exists()
        )

    def test_create_recovers_an_empty_directory_after_journal_write(self) -> None:
        identity = WORKTREE_MODULE.repository_identity(self.repository)
        start = git(self.repository, "rev-parse", "HEAD").stdout.strip()
        plan = WORKTREE_MODULE.plan_identity_at_commit(
            self.repository, self.plan, start
        )
        _, branch_ref = WORKTREE_MODULE.normalize_branch(
            "plan/278", self.repository
        )
        paths = WORKTREE_MODULE.metadata_paths(identity, plan_selector(self.plan))
        WORKTREE_MODULE.ensure_metadata_directory(paths["directory"])
        journal = WORKTREE_MODULE.add_content_digest(
            {
                "schema_version": WORKTREE_MODULE.SCHEMA_VERSION,
                "repository_identity": identity,
                "task": WORKTREE_MODULE.plan_task(plan),
                "start_commit": start,
                "accepted_tip": start,
                "branch_ref": branch_ref,
                "source_ref": SOURCE_REF,
                "allowed_root": str(self.allowed_root),
                "worktree_path": str(self.target),
                "worktree_identity": {
                    "git_dir": None,
                    "git_dir_device": None,
                    "git_dir_inode": None,
                    "worktree_device": None,
                    "worktree_inode": None,
                    "worktree_owner": None,
                    "worktree_mode": None,
                },
                "owner": {
                    "id": "owner-a",
                    "lease_expires_at": int(time.time()) + 1,
                },
            }
        )
        WORKTREE_MODULE.atomic_write(paths["journal"], journal)
        self.target.mkdir(mode=0o500)
        recovered = self.create()
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o700)
        self.assertFalse(paths["journal"].exists())

    def test_empty_directory_recovery_survives_post_chmod_interruption(self) -> None:
        identity = WORKTREE_MODULE.repository_identity(self.repository)
        start = git(self.repository, "rev-parse", "HEAD").stdout.strip()
        plan = WORKTREE_MODULE.plan_identity_at_commit(
            self.repository, self.plan, start
        )
        paths = WORKTREE_MODULE.metadata_paths(identity, plan_selector(self.plan))
        WORKTREE_MODULE.ensure_metadata_directory(paths["directory"])
        journal = WORKTREE_MODULE.add_content_digest(
            {
                "schema_version": WORKTREE_MODULE.SCHEMA_VERSION,
                "repository_identity": identity,
                "task": WORKTREE_MODULE.plan_task(plan),
                "start_commit": start,
                "accepted_tip": start,
                "branch_ref": "refs/heads/plan/278",
                "source_ref": SOURCE_REF,
                "allowed_root": str(self.allowed_root),
                "worktree_path": str(self.target),
                "worktree_identity": {
                    "git_dir": None,
                    "git_dir_device": None,
                    "git_dir_inode": None,
                    "worktree_device": None,
                    "worktree_inode": None,
                    "worktree_owner": None,
                    "worktree_mode": None,
                },
                "owner": {
                    "id": "owner-a",
                    "lease_expires_at": int(time.time()) + 3600,
                },
            }
        )
        WORKTREE_MODULE.atomic_write(paths["journal"], journal)
        self.target.mkdir(mode=0o500)
        original_git = WORKTREE_MODULE.git

        def interrupted_git(
            repository: Path,
            *arguments: str,
            check: bool = True,
            pass_fds: tuple[int, ...] = (),
        ) -> subprocess.CompletedProcess[bytes]:
            if arguments[:2] == ("worktree", "add"):
                raise WORKTREE_MODULE.WorktreeError("injected interruption")
            return original_git(
                repository,
                *arguments,
                check=check,
                pass_fds=pass_fds,
            )

        args = SimpleNamespace(
            plan=self.plan,
            direct_task=None,
            purpose=None,
            source_ref=None,
            allowed_root=str(self.allowed_root),
            worktree=str(self.target),
            branch="plan/278",
            owner_id="owner-a",
            lease_seconds=3600,
        )
        previous = Path.cwd()
        try:
            os.chdir(self.repository)
            with (
                mock.patch.object(
                    WORKTREE_MODULE,
                    "repository_root",
                    return_value=self.repository.resolve(),
                ),
                mock.patch.object(
                    WORKTREE_MODULE,
                    "git",
                    side_effect=interrupted_git,
                ),
            ):
                with self.assertRaisesRegex(
                    WORKTREE_MODULE.WorktreeError,
                    "injected interruption",
                ):
                    WORKTREE_MODULE.create(args)
        finally:
            os.chdir(previous)
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o700)
        recovered = self.create()
        self.assertEqual(recovered.returncode, 0, recovered.stderr)

    def test_expired_effect_free_create_journal_can_be_replaced(self) -> None:
        identity = WORKTREE_MODULE.repository_identity(self.repository)
        start = git(self.repository, "rev-parse", "HEAD").stdout.strip()
        plan = WORKTREE_MODULE.plan_identity_at_commit(
            self.repository, self.plan, start
        )
        paths = WORKTREE_MODULE.metadata_paths(identity, plan_selector(self.plan))
        WORKTREE_MODULE.ensure_metadata_directory(paths["directory"])
        stale_target = self.allowed_root / "stale-target"
        journal = WORKTREE_MODULE.add_content_digest(
            {
                "schema_version": WORKTREE_MODULE.SCHEMA_VERSION,
                "repository_identity": identity,
                "task": WORKTREE_MODULE.plan_task(plan),
                "start_commit": start,
                "accepted_tip": start,
                "branch_ref": "refs/heads/plan/stale",
                "source_ref": SOURCE_REF,
                "allowed_root": str(self.allowed_root),
                "worktree_path": str(stale_target),
                "worktree_identity": {
                    "git_dir": None,
                    "git_dir_device": None,
                    "git_dir_inode": None,
                    "worktree_device": None,
                    "worktree_inode": None,
                    "worktree_owner": None,
                    "worktree_mode": None,
                },
                "owner": {
                    "id": "old-owner",
                    "lease_expires_at": int(time.time()) - 1,
                },
            }
        )
        WORKTREE_MODULE.atomic_write(paths["journal"], journal)
        result = self.create(owner="owner-a")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(paths["journal"].exists())

    def test_prunable_unrelated_worktree_does_not_block_inspect(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        unrelated = self.base / "prunable"
        git(
            self.repository,
            "worktree",
            "add",
            "-q",
            "-b",
            "prunable",
            str(unrelated),
            "HEAD",
        )
        shutil.rmtree(unrelated)
        inspected = self.run_command(
            "inspect",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
        )
        self.assertEqual(inspected.returncode, 0, inspected.stderr)

    def test_resume_allows_retained_plan_edits_in_managed_checkout(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        (self.target / self.plan).write_text("retained plan notes\n", encoding="utf-8")
        resumed = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
            cwd=self.target,
        )
        self.assertEqual(resumed.returncode, 0, resumed.stderr)

    def test_resume_rejects_recreated_worktree_registration(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        git(self.repository, "worktree", "remove", str(self.target))
        git(self.repository, "worktree", "add", "-q", str(self.target), "plan/278")
        result = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("registration was replaced", result.stderr)

    def test_resume_rejects_changed_target_directory_metadata(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        self.target.chmod(0o755)
        result = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("registration was replaced", result.stderr)

    def test_resume_ignores_git_grafts_for_history(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        start = git(self.target, "rev-parse", "HEAD").stdout.strip()
        (self.target / "file.txt").write_text("managed change\n", encoding="utf-8")
        git(self.target, "add", "file.txt")
        git(self.target, "commit", "-qm", "managed change")
        tip = git(self.target, "rev-parse", "HEAD").stdout.strip()
        unrelated = self.base / "unrelated"
        git(self.repository, "worktree", "add", "--detach", str(unrelated), start)
        git(unrelated, "checkout", "--orphan", "unrelated")
        for path in unrelated.iterdir():
            if path.name != ".git" and path.is_file():
                path.unlink()
        (unrelated / "other.txt").write_text("unrelated\n", encoding="utf-8")
        git(unrelated, "add", ".")
        git(unrelated, "commit", "-qm", "unrelated root")
        unrelated_tip = git(unrelated, "rev-parse", "HEAD").stdout.strip()
        git(self.repository, "worktree", "remove", str(unrelated))
        common = Path(
            git(
                self.repository,
                "rev-parse",
                "--path-format=absolute",
                "--git-common-dir",
            ).stdout.strip()
        )
        (common / "info/grafts").write_text(
            f"{tip} {unrelated_tip}\n",
            encoding="ascii",
        )
        result = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_resume_ignores_git_replacement_refs_for_history(self) -> None:
        created = self.create()
        self.assertEqual(created.returncode, 0, created.stderr)
        orphan = self.base / "orphan"
        git(self.repository, "worktree", "add", "--detach", str(orphan), "HEAD")
        git(orphan, "checkout", "--orphan", "unrelated")
        for path in orphan.iterdir():
            if path.name != ".git" and path.is_file():
                path.unlink()
        (orphan / "other.txt").write_text("unrelated\n", encoding="utf-8")
        git(orphan, "add", ".")
        git(orphan, "commit", "-qm", "unrelated root")
        unrelated = git(orphan, "rev-parse", "HEAD").stdout.strip()
        git(self.repository, "worktree", "remove", str(orphan))
        start = git(self.target, "rev-parse", "HEAD").stdout.strip()
        replacement_tree = git(self.repository, "show", "-s", "--format=%T", unrelated).stdout.strip()
        replacement_commit = subprocess.run(
            ["git", "-C", str(self.repository), "commit-tree", replacement_tree, "-p", start],
            input="synthetic parent\n",
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        ).stdout.strip()
        git(self.repository, "replace", unrelated, replacement_commit)
        git(self.repository, "update-ref", "refs/heads/plan/278", unrelated)
        git(self.target, "reset", "--hard", "-q", unrelated)
        result = self.run_command(
            "resume",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("bound commits", result.stderr)


class ParentDirectMemberHandoffTest(unittest.TestCase):
    """A frozen member handoff must close member writing in one exact checkout.

    Every scenario uses a disposable local repository and locally started
    Python processes that stand in for operator-started sessions. No live
    external agent, network, model or credential is used.
    """

    PLAN = "docs/plan/active/278-example.md"
    PARTNER = "docs/plan/active/279-partner.md"
    LABEL = "docs/plan/execution-groups/session-pair.json"
    ADAPTER = AUTHORITY_DIRECTORY / "run-parallel-plans.py"
    AUTHORITY = AUTHORITY_DIRECTORY / "parallel-plan-state.py"

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repository = self.base / "repository"
        self.allowed_root = self.base / "managed"
        self.repository.mkdir()
        self.allowed_root.mkdir(mode=0o700)
        git(self.repository, "init", "-q", "-b", "dev")
        git(self.repository, "config", "user.name", "Worktree Test")
        git(self.repository, "config", "user.email", "worktree@example.invalid")
        git(self.repository, "remote", "add", "origin", "git@github.com:example/project.git")
        (self.repository / "file.txt").write_text("baseline\n", encoding="utf-8")
        # A uv-locked project: member worktrees must still prepare, hand off
        # and retire, which a provisioned .venv would block.
        for name in ("pyproject.toml", "uv.lock"):
            (self.repository / name).write_text(f"# fixture {name}\n", encoding="utf-8")
        self.group = GROUP_MODULE
        members = []
        for path, scope in ((self.PLAN, "file.txt"), (self.PARTNER, "src/partner.py")):
            content = (
                "status: in_progress\nplan_purpose: implementation\n"
                f"primary_invariant: invariant {Path(path).name[:3]}\n"
                f"write_scope:\n  - {scope}\nrequired_specs:\n  - none\n"
                f"execution_group: {self.LABEL}\n"
            )
            target = self.repository / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            members.append({
                "plan_id": Path(path).name[:3], "plan_path": path,
                "plan_digest": self.group.digest(content),
                "write_scope_digest": self.group.canonical_digest([scope]),
                "implementation_mode": "parent_direct",
            })
        description = self.repository / self.LABEL
        description.parent.mkdir(parents=True, exist_ok=True)
        description.write_text(json.dumps({
            "schema_version": 2, "group_id": "session-pair", "target_ref": SOURCE_REF,
            "declared_independence": "independent product changes with reviewed input scopes",
            "members": members,
        }, indent=2) + "\n", encoding="utf-8")
        git(self.repository, "add", "-A")
        git(self.repository, "commit", "-qm", "session fixture")
        self.head = git(self.repository, "rev-parse", "HEAD").stdout.strip()
        self.state = self.group.session_state_path(self.repository, "session-pair")
        for path in (self.state, self.state.with_name(self.state.name + ".lock")):
            self.addCleanup(path.unlink, missing_ok=True)
        for plan in (self.PLAN, self.PARTNER):
            paths = WORKTREE_MODULE.metadata_paths(
                WORKTREE_MODULE.repository_identity(self.repository), plan_selector(plan),
            )
            for key in ("record", "journal", "lock", "publication"):
                self.addCleanup(paths[key].unlink, missing_ok=True)
        initialized = self.run_tool(
            self.AUTHORITY, "group-init", str(self.state), "--group-description", self.LABEL,
            "--target-ref", SOURCE_REF, "--start-commit", self.head,
            "--integration-session-id", "integration-session",
            "--integration-session-pid", str(os.getpid()),
        )
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        self.probe = self.base / "guard_probe.py"
        self.probe.write_text(
            "import importlib.util, sys\n"
            "from pathlib import Path\n"
            f"spec = importlib.util.spec_from_file_location('probe_guard', {str(AUTHORITY_DIRECTORY / 'project_workflow' / 'worktree_guard.py')!r})\n"
            "guard = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(guard)\n"
            "try:\n"
            "    guard.assert_task_worktree(\n"
            "        Path(sys.argv[1]), kind=guard.PLAN_TASK, plan=sys.argv[2],\n"
            "        action='member product write', session_id=sys.argv[3],\n"
            "    )\n"
            "except guard.GuardError as error:\n"
            "    print(str(error))\n"
            "    raise SystemExit(1)\n"
            "print('member product write is allowed')\n",
            encoding="utf-8",
        )

    # -- fixture helpers ------------------------------------------------

    def run_tool(self, script: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(script), *arguments],
            cwd=self.repository, text=True, check=False,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

    def session(self, identity: str) -> subprocess.Popen:
        process = subprocess.Popen(
            [
                sys.executable, "-u", "-c",
                "import json,os,subprocess,sys\n"
                "for line in sys.stdin:\n"
                " request=json.loads(line)\n"
                " command=[sys.executable,request['script'],*request['arguments']]\n"
                " if request.get('owner',True):\n"
                "  command+=['--session-id',sys.argv[1],'--session-pid',str(os.getpid())]\n"
                " result=subprocess.run(command,cwd=request['cwd'],text=True,"
                "stdout=subprocess.PIPE,stderr=subprocess.PIPE)\n"
                " print(json.dumps({'returncode':result.returncode,"
                "'stdout':result.stdout,'stderr':result.stderr}),flush=True)\n",
                identity,
            ],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        self.addCleanup(lambda: process.communicate(timeout=30))
        return process

    def in_session(
        self, process: subprocess.Popen, script: Path, *arguments: str,
        owner: bool = True, cwd: Path | None = None,
    ) -> dict:
        process.stdin.write(json.dumps({
            "script": str(script), "arguments": list(arguments),
            "cwd": str(cwd or self.repository), "owner": owner,
        }) + "\n")
        process.stdin.flush()
        return json.loads(process.stdout.readline())

    def payload(self) -> dict:
        return json.loads(self.state.read_text(encoding="utf-8"))

    def start_member(self, process: subprocess.Popen) -> Path:
        started = self.in_session(
            process, self.ADAPTER, "member-start", "--state", str(self.state),
            "--plan", self.PLAN, "--allowed-root", str(self.allowed_root),
        )
        self.assertEqual(started["returncode"], 0, started)
        return Path(json.loads(started["stdout"])["worktree"])

    def guard_probe(self, process: subprocess.Popen, worktree: Path, identity: str) -> dict:
        return self.in_session(
            process, self.probe, str(worktree), self.PLAN, identity,
            owner=False, cwd=worktree,
        )

    # -- cases ----------------------------------------------------------

    def test_accepted_base_session_operations_remain_closed(self) -> None:
        member = self.session("session-278")
        paths = WORKTREE_MODULE.metadata_paths(
            WORKTREE_MODULE.repository_identity(self.repository), plan_selector(self.PLAN),
        )
        owner = "parent"
        script = getattr(self, "manager_script", SCRIPT)
        git(self.repository, "update-ref", "refs/remotes/origin/dev", self.head)
        for command in ("prepare", "resume"):
            variants = (["--accepted-base-ref", "refs/remotes/origin/dev"],
                        ["--accepted-base-commit", self.head],
                        ["--accepted-base-ref", "refs/remotes/origin/dev", "--accepted-base-commit", self.head])
            for options in variants:
                before = _accepted_base_state(self.repository, self.allowed_root, paths)
                state = self.state.read_bytes()
                result = self.in_session(
                    member, script, command, self.PLAN, "--allowed-root", str(self.allowed_root),
                    "--owner-id", owner, *options,
                )
                self.assertNotEqual(result["returncode"], 0, result)
                self.assertEqual(self.state.read_bytes(), state)
                self.assertEqual(_accepted_base_state(self.repository, self.allowed_root, paths), before)
            control = self.in_session(
                member, script, command, self.PLAN, "--allowed-root", str(self.allowed_root),
                "--owner-id", owner,
            )
            self.assertEqual(control["returncode"], 0, control)
            if command == "prepare":
                stopped = self.in_session(
                    member, self.AUTHORITY, "session-stop", str(self.state),
                    "--member", self.PLAN, "--session-id", "session-278", owner=False,
                )
                self.assertEqual(stopped["returncode"], 0, stopped)


    def test_member_worktree_of_a_uv_locked_project_is_not_provisioned(self) -> None:
        member = self.session("session-278")
        started = self.in_session(
            member, self.ADAPTER, "member-start", "--state", str(self.state),
            "--plan", self.PLAN, "--allowed-root", str(self.allowed_root),
        )
        self.assertEqual(started["returncode"], 0, started)
        # The fixture project files are not a real uv project, so any sync
        # attempt would have failed this member start.
        worktree = Path(json.loads(started["stdout"])["worktree"])
        self.assertTrue((worktree / "uv.lock").is_file())
        self.assertFalse((worktree / ".venv").exists())

    def test_handoff_freezes_the_result_and_closes_member_writing(self) -> None:
        member = self.session("session-278")
        worktree = self.start_member(member)
        open_write = self.guard_probe(member, worktree, "session-278")
        self.assertEqual(open_write["returncode"], 0, open_write)
        self.assertIn("allowed", open_write["stdout"])
        (worktree / "file.txt").write_text("member result\n", encoding="utf-8")
        output = self.base / "handoff.json"
        ready = self.in_session(
            member, self.ADAPTER, "member-ready", "--state", str(self.state),
            "--plan", self.PLAN, "--worktree", str(worktree), "--output", str(output),
        )
        self.assertEqual(ready["returncode"], 0, ready)
        report = json.loads(ready["stdout"])
        self.assertEqual(report["changed_paths"], ["file.txt"])
        self.assertFalse(report["member_writing_open"])
        self.assertEqual(report["acceptance"], "not_accepted")
        self.assertFalse(report["publication_enabled"])
        record = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(record["base_commit"], self.head)
        self.assertIn(b"member result", Path(record["patch_path"]).read_bytes())
        # The exact submitted bytes stay frozen: the worktree keeps its own
        # commits and files, and the recorded digests keep naming them.
        self.assertEqual((worktree / "file.txt").read_text(encoding="utf-8"), "member result\n")
        stored = self.payload()["members"][self.PLAN]["handoff"]
        self.assertEqual(stored["record_digest"], record["record_digest"])
        self.assertEqual(stored["patch_digest"], record["patch_digest"])
        closed = self.guard_probe(member, worktree, "session-278")
        self.assertNotEqual(closed["returncode"], 0, closed)
        self.assertIn("closed its writing claim", closed["stdout"])
        self.assertIn("integration owns the result", closed["stdout"])

    def test_duplicate_member_ledger_and_publication_refuse(self) -> None:
        member = self.session("session-278")
        self.start_member(member)
        claim = ("session-ledger-claim", str(self.state), "--member", self.PLAN)
        destinations = ("--execution-state", "--lifecycle-state")
        first = self.in_session(
            member, self.AUTHORITY, *claim, "--session-id", "session-278",
            "--run-id", "plan-278-run-001",
            *[item for pair in zip(destinations, (
                str(self.base / "execution.json"), str(self.base / "lifecycle.json"),
            )) for item in pair],
            owner=False,
        )
        self.assertEqual(first["returncode"], 0, first)
        before = self.state.read_bytes()
        duplicate = self.in_session(
            member, self.AUTHORITY, *claim, "--session-id", "session-278",
            "--run-id", "plan-278-run-002",
            *[item for pair in zip(destinations, (
                str(self.base / "second-execution.json"),
                str(self.base / "second-lifecycle.json"),
            )) for item in pair],
            owner=False,
        )
        self.assertNotEqual(duplicate["returncode"], 0, duplicate)
        self.assertIn("a second initialization is refused", duplicate["stderr"])
        self.assertEqual(before, self.state.read_bytes())
        for operation in ("publish", "retire"):
            refused = self.run_tool(
                Path(SCRIPT), operation, self.PLAN, "--allowed-root", str(self.allowed_root),
                *(("--owner-id", "parent") if operation == "publish" else ()),
            )
            self.assertNotEqual(refused.returncode, 0, refused.stdout)
            self.assertIn("Members never publish, accept or retire", refused.stderr)
            self.assertIn("member-ready", refused.stderr)
        bypass = self.in_session(
            member,
            str(AUTHORITY_DIRECTORY / "plan-execution-state.py"),
            "init", str(self.base / "second-execution.json"),
            "--run-id", "plan-278-run-002",
            "--plan", self.PLAN,
            "--plan-digest", "sha256:" + "0" * 64,
            "--source-head", "0" * 40,
            "--primary-invariant-digest", "sha256:" + "0" * 64,
            "--lifecycle-state", str(self.base / "second-lifecycle.json"),
            "--implementation-mode", "parent_direct",
            "--group-state", str(self.state),
            owner=False,
        )
        self.assertNotEqual(bypass["returncode"], 0, bypass)
        self.assertIn("never replenishes its budget", bypass["stderr"])

    def test_root_and_generated_instructions_state_the_same_member_rules(self) -> None:
        for statement, sources in (
            (
                # The template twin retired with the template machinery
                # (stage D-5 B4) and the root original in B5; the
                # statement stays asserted against the pinned era
                # bytes, which are the root file's last live revision.
                "members never publish",
                ("tests/fixtures/execution-state-era/managed/parallel-plan-state.py",),
            ),
            (
                "Members never publish, accept or retire their own result.",
                ("scripts/manage-task-worktrees.py",
                 "template/.project-agent-workflow/scripts/manage-task-worktrees.py"),
            ),
            (
                "member-ready",
                ("AGENTS.md", "template/AGENTS.md.jinja",
                 "template/.project-agent-workflow/AGENTS.md.jinja",
                 "references/orchestration.md",
                 "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"),
            ),
            (
                # Both specification entries are gone: the root one
                # retired with the root specification rename (stage D-5
                # B3) and the template one with the template machinery
                # (B4). The statement survives in root AGENTS.md, so the
                # cross-tree claim for this statement ends here.
                "closes member writing",
                ("AGENTS.md",),
            ),
        ):
            for source in sources:
                with self.subTest(statement=statement, source=source):
                    self.assertIn(statement, (ROOT / source).read_text(encoding="utf-8"))


class TaskWorktreeGuardTest(unittest.TestCase):
    """Disposable-repository tests for the shared task-worktree assertion."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.repository = self.base / "repository"
        self.allowed_root = self.base / "managed"
        self.home = self.base / "home"
        self.repository.mkdir()
        self.allowed_root.mkdir(mode=0o700)
        self.allowed_root.chmod(0o700)
        self.home.mkdir(mode=0o700)
        git(self.repository, "init", "-q", "-b", "dev")
        git(self.repository, "config", "user.name", "Guard Test")
        git(self.repository, "config", "user.email", "guard@example.invalid")
        git(self.repository, "remote", "add", "origin", "git@github.com:example/guard.git")
        self.plan = "docs/plan/active/301-guarded.md"
        plan = self.repository / self.plan
        plan.parent.mkdir(parents=True)
        plan.write_text("status: in_progress\n", encoding="utf-8")
        (self.repository / "file.txt").write_text("baseline\n", encoding="utf-8")
        install_executable(self.repository, ".githooks/pre-commit")
        git(self.repository, "add", ".")
        git(self.repository, "commit", "-qm", "baseline")
        self.identity = WORKTREE_MODULE.repository_identity(self.repository)
        self.created: list[dict] = []

    def tearDown(self) -> None:
        for paths in self.created:
            for key in ("record", "journal", "lock"):
                paths[key].unlink(missing_ok=True)
        self.temp.cleanup()

    def track(self, task: dict) -> dict:
        paths = WORKTREE_MODULE.metadata_paths(self.identity, task)
        self.created.append(paths)
        return paths

    def run_command(
        self, *arguments: str, env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(getattr(self, "manager_script", SCRIPT)), *arguments],
            cwd=self.repository,
            env={**os.environ, "HOME": str(self.home), **(env or {})},
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def prepare_plan(self, owner: str = "owner-a") -> dict:
        self.track(plan_selector(self.plan))
        result = self.run_command(
            "prepare",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            owner,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def prepare_direct(self, task_id: str = "author-plan", owner: str = "owner-a") -> dict:
        self.track({"kind": GUARD_MODULE.DIRECT_TASK, "identity": {"id": task_id}})
        result = self.run_command(
            "prepare",
            "--direct-task",
            task_id,
            "--purpose",
            "author one plan before an identifier exists",
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            owner,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_prepare_places_a_plan_worktree_without_another_prompt(self) -> None:
        created = self.prepare_plan()
        self.assertEqual(created["outcome"], "created")
        self.assertEqual(created["worktree"], str(self.allowed_root / "301-guarded"))
        self.assertEqual(created["branch_ref"], "refs/heads/plan/301-guarded")
        self.assertEqual(created["source_ref"], "refs/heads/dev")

    def test_prepare_is_idempotent_for_the_same_task(self) -> None:
        first = self.prepare_plan()
        second = self.prepare_plan()
        self.assertEqual(second["outcome"], "resumed")
        self.assertEqual(second["worktree"], first["worktree"])
        self.assertEqual(second["branch_ref"], first["branch_ref"])

    def test_guard_binds_the_prepared_worktree(self) -> None:
        created = self.prepare_plan()
        binding = GUARD_MODULE.assert_task_worktree(Path(created["worktree"]))
        self.assertEqual(binding.kind, GUARD_MODULE.PLAN_TASK)
        self.assertEqual(binding.label, self.plan)
        self.assertEqual(binding.source_ref, "refs/heads/dev")

    def test_guard_rejects_the_pre_existing_checkout(self) -> None:
        self.prepare_plan()
        with self.assertRaises(GUARD_MODULE.GuardError) as caught:
            GUARD_MODULE.assert_task_worktree(self.repository)
        self.assertIn("pre-existing checkout", str(caught.exception))
        self.assertIn("prepare", str(caught.exception))

    def test_guard_reports_the_exact_preparation_command(self) -> None:
        self.prepare_plan()
        with self.assertRaises(GUARD_MODULE.GuardError) as caught:
            GUARD_MODULE.assert_task_worktree(self.repository, plan=self.plan)
        self.assertIn("manage-task-worktrees.py prepare " + self.plan, str(caught.exception))

    def test_guard_rejects_an_expired_owner_lease(self) -> None:
        created = self.prepare_plan()
        expiry = json.loads(
            self.run_command(
                "inspect", self.plan, "--allowed-root", str(self.allowed_root)
            ).stdout
        )["record"]["owner"]["lease_expires_at"]
        with self.assertRaises(GUARD_MODULE.GuardError) as caught:
            GUARD_MODULE.assert_task_worktree(
                Path(created["worktree"]), now=expiry + 1
            )
        self.assertIn("lease expired", str(caught.exception))

    def test_guard_rejects_a_worktree_whose_branch_moved_away(self) -> None:
        created = self.prepare_plan()
        worktree = Path(created["worktree"])
        git(worktree, "checkout", "-q", "--detach")
        with self.assertRaises(GUARD_MODULE.GuardError) as caught:
            GUARD_MODULE.assert_task_worktree(worktree)
        self.assertIn("branch changed or became detached", str(caught.exception))

    def test_direct_task_is_disjoint_from_every_plan_task(self) -> None:
        plan_created = self.prepare_plan()
        direct_created = self.prepare_direct()
        self.assertNotEqual(direct_created["worktree"], plan_created["worktree"])
        self.assertEqual(direct_created["task"], "direct:author-plan")
        self.assertEqual(direct_created["branch_ref"], "refs/heads/task/author-plan")
        binding = GUARD_MODULE.assert_task_worktree(Path(direct_created["worktree"]))
        self.assertEqual(binding.kind, GUARD_MODULE.DIRECT_TASK)

    def test_direct_task_cannot_acquire_plan_implementation_authority(self) -> None:
        self.prepare_plan()
        direct_created = self.prepare_direct()
        with self.assertRaises(GUARD_MODULE.GuardError) as caught:
            GUARD_MODULE.assert_task_worktree(
                Path(direct_created["worktree"]), plan=self.plan
            )
        self.assertIn("bound to direct:author-plan", str(caught.exception))

    def test_plan_worktree_is_not_accepted_as_a_direct_task(self) -> None:
        created = self.prepare_plan()
        with self.assertRaises(GUARD_MODULE.GuardError):
            GUARD_MODULE.assert_task_worktree(
                Path(created["worktree"]), kind=GUARD_MODULE.DIRECT_TASK
            )

    def test_direct_task_id_must_not_imitate_a_numbered_plan(self) -> None:
        for candidate in ("301", "301-guarded"):
            with self.assertRaises(GUARD_MODULE.WorktreeError):
                GUARD_MODULE.normalize_direct_task(candidate)

    def test_direct_task_purpose_byte_boundary_is_readable(self) -> None:
        for layout, manager in (
            ("root", SCRIPT),
            ("generated", ROOT / "template/.project-agent-workflow/scripts/manage-task-worktrees.py"),
        ):
            self.manager_script = manager
            for operation in ("prepare", "create"):
                for encoding, purpose in (("ascii", "a" * 400), ("utf8", "あ" * 133 + "a")):
                    with self.subTest(layout=layout, operation=operation, encoding=encoding):
                        task_id = f"purpose-boundary-{layout}-{operation}-{encoding}"
                        self.track({"kind": GUARD_MODULE.DIRECT_TASK, "identity": {"id": task_id}})
                        arguments = [
                            operation, "--direct-task", task_id, "--purpose", purpose,
                            "--allowed-root", str(self.allowed_root), "--owner-id", "owner-a",
                        ]
                        if operation == "create":
                            arguments.extend([
                                "--worktree", str(self.allowed_root / task_id),
                                "--branch", f"task/{task_id}",
                            ])
                        created = self.run_command(*arguments)
                        self.assertEqual(created.returncode, 0, created.stderr)
                        worktree = Path(json.loads(created.stdout)["worktree"])
                        inspected = self.run_command(
                            "inspect", "--direct-task", task_id,
                            "--allowed-root", str(self.allowed_root),
                        )
                        self.assertEqual(inspected.returncode, 0, inspected.stderr)
                        record = json.loads(inspected.stdout)["record"]
                        self.assertEqual(record["task"]["identity"]["purpose"], purpose)
                        binding = GUARD_MODULE.assert_task_worktree(worktree)
                        self.assertEqual(binding.label, f"direct:{task_id}")
                        if operation == "prepare":
                            resumed = self.run_command(*arguments)
                            self.assertEqual(resumed.returncode, 0, resumed.stderr)
                            self.assertEqual(json.loads(resumed.stdout)["outcome"], "resumed")

    def test_invalid_direct_task_purpose_has_no_task_effects(self) -> None:
        for layout, manager in (
            ("root", SCRIPT),
            ("generated", ROOT / "template/.project-agent-workflow/scripts/manage-task-worktrees.py"),
        ):
            self.manager_script = manager
            for operation in ("prepare", "create"):
                for label, purpose in (
                    ("ascii", "a" * 401),
                    ("utf8", "あ" * 133 + "aa"),
                    ("blank", " \t\n"),
                ):
                    with self.subTest(layout=layout, operation=operation, purpose=label):
                        task_id = f"purpose-invalid-{layout}-{operation}-{label}"
                        paths = self.track(
                            {"kind": GUARD_MODULE.DIRECT_TASK, "identity": {"id": task_id}}
                        )
                        before = _accepted_base_state(self.repository, self.allowed_root, paths)
                        arguments = [
                            operation, "--direct-task", task_id, "--purpose", purpose,
                            "--allowed-root", str(self.allowed_root), "--owner-id", "owner-a",
                        ]
                        if operation == "create":
                            arguments.extend([
                                "--worktree", str(self.allowed_root / task_id),
                                "--branch", f"task/{task_id}",
                            ])
                        refused = self.run_command(*arguments)
                        self.assertEqual(refused.returncode, 1, refused.stderr)
                        self.assertEqual(
                            _accepted_base_state(self.repository, self.allowed_root, paths), before
                        )
                        self.assertFalse(paths["lock"].exists())

    def test_invalid_direct_task_purpose_preserves_existing_record(self) -> None:
        for layout, manager in (
            ("root", SCRIPT),
            ("generated", ROOT / "template/.project-agent-workflow/scripts/manage-task-worktrees.py"),
        ):
            self.manager_script = manager
            task_id = f"purpose-existing-{layout}"
            created = self.prepare_direct(task_id)
            paths = WORKTREE_MODULE.metadata_paths(
                self.identity, {"kind": GUARD_MODULE.DIRECT_TASK, "identity": {"id": task_id}}
            )
            for encoding, purpose in (("ascii", "a" * 401), ("utf8", "あ" * 133 + "aa")):
                with self.subTest(layout=layout, encoding=encoding):
                    before = _accepted_base_state(self.repository, self.allowed_root, paths)
                    refused = self.run_command(
                        "prepare", "--direct-task", task_id, "--purpose", purpose,
                        "--allowed-root", str(self.allowed_root), "--owner-id", "owner-a",
                    )
                    self.assertEqual(refused.returncode, 1, refused.stderr)
                    self.assertEqual(
                        _accepted_base_state(self.repository, self.allowed_root, paths), before
                    )
                    binding = GUARD_MODULE.assert_task_worktree(Path(created["worktree"]))
                    self.assertEqual(binding.label, f"direct:{task_id}")

    def test_prepare_requires_exactly_one_task_selector(self) -> None:
        neither = self.run_command(
            "prepare", "--allowed-root", str(self.allowed_root), "--owner-id", "owner-a"
        )
        self.assertNotEqual(neither.returncode, 0)
        self.assertIn("exactly one", neither.stderr)
        both = self.run_command(
            "prepare",
            self.plan,
            "--direct-task",
            "author-plan",
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertNotEqual(both.returncode, 0)
        self.assertIn("exactly one", both.stderr)

    def test_guard_finds_no_binding_without_a_prepared_worktree(self) -> None:
        self.assertIsNone(GUARD_MODULE.find_binding(self.repository))
        with self.assertRaises(GUARD_MODULE.GuardError):
            GUARD_MODULE.assert_task_worktree(self.repository)

    def test_guard_ignores_a_binding_from_another_clone(self) -> None:
        created = self.prepare_plan()
        other = self.base / "other"
        git(self.base, "clone", "-q", str(self.repository), str(other))
        git(other, "remote", "set-url", "origin", "git@github.com:example/guard.git")
        self.assertIsNone(GUARD_MODULE.find_binding(other))
        self.assertIsNotNone(GUARD_MODULE.find_binding(Path(created["worktree"])))

    def test_guard_resolves_the_account_home_rather_than_caller_home(self) -> None:
        with mock.patch.dict(os.environ, {"HOME": str(self.home)}):
            self.assertEqual(
                GUARD_MODULE.state_directory(),
                GUARD_MODULE.account_home() / GUARD_MODULE.STATE_RELATIVE_DIRECTORY,
            )
            self.assertFalse(
                str(GUARD_MODULE.state_directory()).startswith(str(self.home))
            )

    def test_task_branch_must_differ_from_the_source_ref(self) -> None:
        self.track(plan_selector(self.plan))
        result = self.run_command(
            "prepare",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
            "--branch",
            "dev",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must differ from the source ref", result.stderr)

    def commit_uv_project(self, *names: str) -> None:
        for name in names:
            (self.repository / name).write_text(f"# fixture {name}\n", encoding="utf-8")
        git(self.repository, "add", ".")
        git(self.repository, "commit", "-qm", "uv project files")

    def fake_uv_environment(self, *, exit_status: int = 0) -> dict[str, str]:
        """Put a recording uv first on PATH and poison the inherited selection."""

        tools = self.base / "tools"
        tools.mkdir(exist_ok=True)
        uv = tools / "uv"
        uv.write_text(
            "#!/bin/sh\n"
            "if [ \"$*\" = '--no-config cache dir' ]; then\n"
            "  printf '%s %s\\n' \"${UV_CONFIG_FILE-unset}\" \"${UV_CACHE_DIR-unset}\""
            " >> \"$FAKE_UV_LOG.cache\"\n"
            "  echo \"$FAKE_UV_CACHE\"; exit 0\n"
            "fi\n"
            "{\n"
            "  printf 'argv=%s\\n' \"$*\"\n"
            "  printf 'cwd=%s\\n' \"$(pwd -P)\"\n"
            "  printf 'VIRTUAL_ENV=%s\\n' \"${VIRTUAL_ENV-unset}\"\n"
            "  printf 'UV_PROJECT_ENVIRONMENT=%s\\n' \"${UV_PROJECT_ENVIRONMENT-unset}\"\n"
            "  printf 'UV_PROJECT=%s\\n' \"${UV_PROJECT-unset}\"\n"
            "  printf 'UV_CACHE_DIR=%s\\n' \"${UV_CACHE_DIR-unset}\"\n"
            "} >> \"$FAKE_UV_LOG\"\n"
            "echo 'fake uv progress'\n"
            "case \" $* \" in\n"
            "  *' --check '*) test -f .venv/fake-synced; exit $? ;;\n"
            "esac\n"
            "if [ -n \"${FAKE_UV_SLEEP-}\" ]; then sleep \"$FAKE_UV_SLEEP\"; fi\n"
            "if [ \"${FAKE_UV_EXIT:-0}\" != 0 ]; then mkdir -p .venv; exit \"$FAKE_UV_EXIT\"; fi\n"
            "mkdir -p .venv && touch .venv/fake-synced\n",
            encoding="utf-8",
        )
        uv.chmod(0o755)
        self.uv_log = self.base / "uv.log"
        self.user_cache = self.base / "user-cache"
        return {
            "PATH": f"{tools}{os.pathsep}{os.environ['PATH']}",
            "FAKE_UV_LOG": str(self.uv_log),
            "FAKE_UV_CACHE": str(self.user_cache),
            "UV_CONFIG_FILE": str(self.base / "foreign-config.toml"),
            "UV_NO_CACHE": "1",
            "FAKE_UV_EXIT": str(exit_status),
            "VIRTUAL_ENV": str(self.base / "foreign-venv"),
            "UV_PROJECT_ENVIRONMENT": str(self.base / "foreign-project-env"),
            "UV_PROJECT": str(self.base / "foreign-project"),
            "UV_CACHE_DIR": str(self.base / "foreign-cache"),
        }

    @property
    def sync_argv(self) -> str:
        return f"sync --locked --no-python-downloads --cache-dir {self.user_cache}"

    @property
    def check_argv(self) -> str:
        return f"sync --locked --check --no-python-downloads --cache-dir {self.user_cache}"

    def cache_resolutions(self) -> list[str]:
        log = Path(str(self.uv_log) + ".cache")
        return log.read_text(encoding="utf-8").splitlines() if log.exists() else []

    def uv_calls(self) -> list[dict[str, str]]:
        if not self.uv_log.exists():
            return []
        calls: list[dict[str, str]] = []
        for line in self.uv_log.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key == "argv":
                calls.append({})
            calls[-1][key] = value
        return calls

    def prepare_with(self, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
        self.track(plan_selector(self.plan))
        return self.run_command(
            "prepare", self.plan, "--allowed-root", str(self.allowed_root),
            "--owner-id", "owner-a", env=env,
        )

    def test_prepare_syncs_a_new_uv_locked_worktree_in_isolation(self) -> None:
        self.commit_uv_project("pyproject.toml", "uv.lock")
        result = self.prepare_with(self.fake_uv_environment())
        self.assertEqual(result.returncode, 0, result.stderr)
        created = json.loads(result.stdout)
        worktree = Path(created["worktree"])
        self.assertEqual(created["environment"]["status"], "synced")
        self.assertEqual(created["environment"]["environment"], str(worktree / ".venv"))
        self.assertTrue((worktree / ".venv").is_dir())
        self.assertIn("fake uv progress", result.stderr)
        self.assertEqual(
            self.uv_calls(),
            [{
                "argv": self.sync_argv,
                "cwd": str(worktree.resolve()),
                "VIRTUAL_ENV": "unset",
                "UV_PROJECT_ENVIRONMENT": "unset",
                "UV_PROJECT": "unset",
                "UV_CACHE_DIR": "unset",
            }],
        )
        self.assertFalse((self.base / "foreign-venv").exists())
        self.assertFalse((self.base / "foreign-project-env").exists())
        self.assertFalse((self.base / "foreign-cache").exists())
        self.assertEqual(self.cache_resolutions(), ["unset unset"])
        self.assertFalse((self.repository / ".venv").exists())
        GUARD_MODULE.assert_task_worktree(worktree)

    def assert_provisioning_skipped(self, reason: str) -> None:
        result = self.prepare_with(self.fake_uv_environment())
        self.assertEqual(result.returncode, 0, result.stderr)
        created = json.loads(result.stdout)
        self.assertEqual(created["outcome"], "created")
        self.assertEqual(created["environment"], {"status": "skipped", "reason": reason})
        self.assertFalse((Path(created["worktree"]) / ".venv").exists())
        self.assertEqual(self.uv_calls(), [])

    def test_prepare_leaves_a_project_without_uv_files_unprovisioned(self) -> None:
        self.assert_provisioning_skipped("pyproject.toml and uv.lock absent from the checkout")

    def test_prepare_skips_provisioning_without_a_lock_file(self) -> None:
        self.commit_uv_project("pyproject.toml")
        self.assert_provisioning_skipped("uv.lock absent from the checkout")

    def test_prepare_skips_provisioning_without_a_project_file(self) -> None:
        self.commit_uv_project("uv.lock")
        self.assert_provisioning_skipped("pyproject.toml absent from the checkout")

    def test_prepare_verifies_but_does_not_resync_when_resuming(self) -> None:
        self.commit_uv_project("pyproject.toml", "uv.lock")
        env = self.fake_uv_environment()
        first = self.prepare_with(env)
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.prepare_with(env)
        self.assertEqual(second.returncode, 0, second.stderr)
        resumed = json.loads(second.stdout)
        self.assertEqual(resumed["outcome"], "resumed")
        self.assertEqual(resumed["environment"], self.CONFIRMED_RESUME)
        self.assertEqual(
            [call["argv"] for call in self.uv_calls()],
            [self.sync_argv, self.check_argv],
        )
        self.assertEqual(self.uv_calls()[-1]["UV_CACHE_DIR"], "unset")

    CONFIRMED_RESUME = {
        "status": "skipped",
        "reason": "resumed worktree is not re-synced; uv sync --locked --check confirmed its .venv",
    }

    def assert_failed_preparation_is_kept(
        self, result: subprocess.CompletedProcess[str], reason: str, env: dict[str, str]
    ) -> Path:
        """A failed sync keeps the worktree and record but never resumes silently."""

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(reason, result.stderr)
        report = json.loads(result.stdout)
        worktree = Path(report["worktree"])
        retry = report["environment"]["retry_command"]
        self.assertEqual(report["environment"]["status"], "failed")
        self.assertIn(reason, report["environment"]["reason"])
        self.assertIn("retry the locked sync with: " + retry, result.stderr)
        self.assertTrue(worktree.is_dir())
        inspected = self.run_command("inspect", self.plan, "--allowed-root", str(self.allowed_root))
        self.assertEqual(inspected.returncode, 0, inspected.stderr)
        GUARD_MODULE.assert_task_worktree(worktree)
        for resumed in (
            self.prepare_with(env),
            self.run_command(
                "resume", self.plan, "--allowed-root", str(self.allowed_root),
                "--owner-id", "owner-a", env=env,
            ),
        ):
            self.assertNotEqual(resumed.returncode, 0)
            self.assertIn("retry the locked sync with: " + retry, resumed.stderr)
            self.assertEqual(json.loads(resumed.stdout)["environment"]["status"], "failed")
        return worktree

    def run_retry(self, retry: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["sh", "-c", retry],
            env={**os.environ, **self.fake_uv_environment()},
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def retry_and_resume(self, worktree: Path, retry: str) -> None:
        retried = self.run_retry(retry)
        self.assertEqual(retried.returncode, 0, retried.stderr)
        self.assertTrue((worktree / ".venv").is_dir())
        resumed = self.prepare_with(self.fake_uv_environment())
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertEqual(json.loads(resumed.stdout)["environment"], self.CONFIRMED_RESUME)

    def test_prepare_fails_visibly_when_uv_is_missing(self) -> None:
        self.commit_uv_project("pyproject.toml", "uv.lock")
        tools = self.base / "git-only"
        tools.mkdir()
        (tools / "git").symlink_to(shutil.which("git"))
        env = {"PATH": str(tools)}
        result = self.prepare_with(env)
        worktree = self.assert_failed_preparation_is_kept(
            result, "uv is not installed or not on PATH", env
        )
        self.assertFalse((worktree / ".venv").exists())
        self.retry_and_resume(worktree, json.loads(result.stdout)["environment"]["retry_command"])

    def test_a_partial_venv_left_by_a_failed_sync_never_resumes(self) -> None:
        self.commit_uv_project("pyproject.toml", "uv.lock")
        env = self.fake_uv_environment(exit_status=3)
        result = self.prepare_with(env)
        worktree = self.assert_failed_preparation_is_kept(
            result, "uv sync --locked --no-python-downloads exited with status 3", env
        )
        # The failed sync left a .venv directory behind; only uv's check decides.
        self.assertTrue((worktree / ".venv").is_dir())
        self.assertEqual(
            [call["argv"] for call in self.uv_calls()],
            [self.sync_argv] + [self.check_argv] * 2,
        )
        self.retry_and_resume(worktree, json.loads(result.stdout)["environment"]["retry_command"])
        retried = self.uv_calls()[-2]
        self.assertEqual(
            retried,
            {
                "argv": self.sync_argv,
                "cwd": str(worktree.resolve()),
                "VIRTUAL_ENV": "unset",
                "UV_PROJECT_ENVIRONMENT": "unset",
                "UV_PROJECT": "unset",
                "UV_CACHE_DIR": "unset",
            },
        )

    def test_a_venv_link_is_refused_and_its_retry_never_writes_through_it(self) -> None:
        self.commit_uv_project("pyproject.toml", "uv.lock")
        (self.base / "elsewhere").mkdir()
        (self.repository / ".venv").symlink_to(self.base / "elsewhere")
        git(self.repository, "add", ".venv")
        git(self.repository, "commit", "-qm", "tracked venv link")
        env = self.fake_uv_environment()
        result = self.prepare_with(env)
        self.assert_failed_preparation_is_kept(
            result, ".venv already exists in the new checkout", env
        )
        resumed = self.prepare_with(env)
        self.assertIn(".venv is a symbolic link", resumed.stderr)
        retried = self.run_retry(json.loads(result.stdout)["environment"]["retry_command"])
        self.assertNotEqual(retried.returncode, 0)
        self.assertEqual(self.uv_calls(), [])
        self.assertEqual(list((self.base / "elsewhere").iterdir()), [])

    def test_explicit_create_provisions_the_same_way(self) -> None:
        self.commit_uv_project("pyproject.toml", "uv.lock")
        self.track(plan_selector(self.plan))
        target = self.allowed_root / "explicit"
        result = self.run_command(
            "create", self.plan, "--allowed-root", str(self.allowed_root),
            "--owner-id", "owner-a", "--worktree", str(target), "--branch", "plan/explicit",
            env=self.fake_uv_environment(exit_status=4),
        )
        self.assertNotEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertEqual(report["environment"]["status"], "failed")
        self.assertIn("retry the locked sync with: " + report["environment"]["retry_command"], result.stderr)
        self.assertEqual([call["argv"] for call in self.uv_calls()], [self.sync_argv])
        self.retry_and_resume(target, report["environment"]["retry_command"])

    def test_locked_sync_is_bounded_by_its_timeout(self) -> None:
        self.commit_uv_project("pyproject.toml", "uv.lock")
        worktree = self.base / "checkout"
        git(self.base, "clone", "-q", str(self.repository), str(worktree))
        env = {**self.fake_uv_environment(), "FAKE_UV_SLEEP": "30"}
        started = time.monotonic()
        with (
            mock.patch.dict(os.environ, env),
            mock.patch.object(WORKTREE_MODULE, "UV_SYNC_TIMEOUT_SECONDS", 1),
        ):
            outcome = WORKTREE_MODULE.provision_environment(worktree)
        self.assertLess(time.monotonic() - started, 20)
        self.assertEqual(outcome["status"], "failed")
        self.assertEqual(outcome["reason"], "uv sync --locked --no-python-downloads did not finish within 1 seconds")
        self.assertFalse((worktree / ".venv").exists())


class TaskPublicationTest(unittest.TestCase):
    """Disposable-repository tests for publication and exact retirement."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.repository = self.base / "repository"
        self.allowed_root = self.base / "managed"
        self.home = self.base / "home"
        self.repository.mkdir()
        self.allowed_root.mkdir(mode=0o700)
        self.allowed_root.chmod(0o700)
        self.home.mkdir(mode=0o700)
        git(self.repository, "init", "-q", "-b", "dev")
        git(self.repository, "config", "user.name", "Publish Test")
        git(self.repository, "config", "user.email", "publish@example.invalid")
        git(self.repository, "remote", "add", "origin", "git@github.com:example/publish.git")
        self.plan = "docs/plan/active/311-publish.md"
        plan = self.repository / self.plan
        plan.parent.mkdir(parents=True)
        plan.write_text("status: in_progress\n", encoding="utf-8")
        (self.repository / "file.txt").write_text("baseline\n", encoding="utf-8")
        (self.repository / ".gitignore").write_text(
            ".agent-logs/\n.agent-artifacts/\n", encoding="utf-8"
        )
        install_executable(self.repository, ".githooks/pre-commit")
        git(self.repository, "add", ".")
        git(self.repository, "commit", "-qm", "baseline")
        self.identity = WORKTREE_MODULE.repository_identity(self.repository)
        self.paths = WORKTREE_MODULE.metadata_paths(self.identity, plan_selector(self.plan))

    def tearDown(self) -> None:
        for key in ("record", "journal", "publication", "lock"):
            self.paths[key].unlink(missing_ok=True)
        self.temp.cleanup()

    def run_command(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(getattr(self, "manager_script", SCRIPT)), *arguments],
            cwd=self.repository,
            env={**os.environ, "HOME": str(self.home)},
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def prepare(self) -> Path:
        result = self.run_command(
            "prepare",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return Path(json.loads(result.stdout)["worktree"])

    def commit_task_work(self, worktree: Path, name: str = "feature.txt") -> str:
        (worktree / name).write_text("task work\n", encoding="utf-8")
        git(worktree, "add", name)
        git(worktree, "commit", "-qm", f"add {name}")
        return git(worktree, "rev-parse", "HEAD").stdout.strip()

    def _accepted_base_options(self, commit: str, ref: str = "refs/remotes/origin/dev") -> list[str]:
        return ["--accepted-base-ref", ref, "--accepted-base-commit", commit]

    def _accepted_base_command(self, command: str, *extra: str) -> subprocess.CompletedProcess[str]:
        arguments = [command, self.plan, "--allowed-root", str(self.allowed_root)]
        if command != "inspect":
            arguments.extend(["--owner-id", "owner-a"])
        return self.run_command(*arguments, *extra)

    def _accepted_base_refusal(self, command: str, *extra: str) -> None:
        before = _accepted_base_state(self.repository, self.allowed_root, self.paths)
        result = self._accepted_base_command(command, *extra)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(
            _accepted_base_state(self.repository, self.allowed_root, self.paths), before,
            (command, extra, result.stderr),
        )

    def _accepted_base_side_commit(self, parent: str, name: str) -> str:
        side = self.base / "accepted-side"
        git(self.repository, "worktree", "add", "--detach", str(side), parent)
        (side / name).write_text(f"{name}\n", encoding="utf-8")
        git(side, "add", name)
        git(side, "commit", "-qm", f"add {name}")
        commit = git(side, "rev-parse", "HEAD").stdout.strip()
        git(self.repository, "worktree", "remove", str(side))
        return commit

    def _accepted_base_history(self, *, merge: bool = True) -> tuple[Path, str]:
        self.accepted_common = git(self.repository, "rev-parse", "HEAD").stdout.strip()
        (self.repository / "start.txt").write_text("bound source\n", encoding="utf-8")
        git(self.repository, "add", "start.txt")
        git(self.repository, "commit", "-qm", "bound source")
        self.accepted_start = git(self.repository, "rev-parse", "HEAD").stdout.strip()
        base = self._accepted_base_side_commit(self.accepted_common, "public-base.txt")
        git(self.repository, "update-ref", "refs/remotes/origin/dev", base)
        worktree = self.prepare()
        self.commit_task_work(worktree)
        if merge:
            git(worktree, "merge", "--no-ff", "-qm", "accepted base", base)
        return worktree, base

    def _accepted_base_interrupted_publication(self, worktree: Path, base: str) -> Path:
        logs = worktree / ".agent-logs"
        logs.mkdir()
        (logs / "run.log").write_text("current evidence\n", encoding="utf-8")
        collision = self.repository / ".agent-logs/retired-tasks" / worktree.name
        collision.mkdir(parents=True)
        (collision / "prior.log").write_text("prior evidence\n", encoding="utf-8")
        tip = git(worktree, "rev-parse", "HEAD").stdout.strip()
        result = self._accepted_base_command("publish", *self._accepted_base_options(base))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(git(self.repository, "rev-parse", "HEAD").stdout.strip(), tip)
        self.assertTrue(self.paths["publication"].is_file())
        self.assertTrue(worktree.exists())
        self.assertEqual((collision / "prior.log").read_text(), "prior evidence\n")
        return collision

    def _accepted_base_write_publication(self, payload: dict) -> None:
        unsigned = {key: value for key, value in payload.items() if key != "content_digest"}
        raw = json.dumps(unsigned, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        value = {**unsigned, "content_digest": "sha256:" + hashlib.sha256(raw).hexdigest()}
        self.paths["publication"].write_text(json.dumps(value), encoding="utf-8")
        self.paths["publication"].chmod(0o600)

    def test_already_published_cleanup_needs_no_new_execution_acceptance(self) -> None:
        policy = self.repository / "docs/agent/delegation-policy.json"
        policy.parent.mkdir(parents=True)
        policy.write_text(json.dumps({"controller_adoption_commit": "f" * 40}))
        git(self.repository, "add", ".")
        git(self.repository, "commit", "-qm", "An unrelated adoption cannot authorize cleanup")
        worktree = self.prepare()
        accepted = self.commit_task_work(worktree)
        record = json.loads(self.paths["record"].read_text())
        # The source effect has already happened; this invocation only retires
        # its exactly owned, reachable result and grants no new acceptance.
        git(self.repository, "merge", "--ff-only", accepted)
        result = self.run_command("publish", self.plan, "--allowed-root",
                                  str(self.allowed_root), "--owner-id", "owner-a",
                                  "--accepted-commit", accepted)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.repository, "rev-parse", "HEAD").stdout.strip(), accepted)
        self.assertEqual((self.repository / "feature.txt").read_text(), "task work\n")
        self.assertFalse(worktree.exists())
        self.assertFalse(self.paths["record"].exists())
        self.assertNotEqual(git(self.repository, "show-ref", "--verify",
                               record["branch_ref"], check=False).returncode, 0)

    def test_accepted_base_renewal_never_widens_default_history(self) -> None:
        worktree, base = self._accepted_base_history()
        pins = self._accepted_base_options(base)
        record = json.loads(self.paths["record"].read_text())
        for command in ("inspect", "resume", "prepare"):
            self._accepted_base_refusal(command)
            result = self._accepted_base_command(command, *pins)
            self.assertEqual(result.returncode, 0, result.stderr)
            observed = json.loads(self.paths["record"].read_text())
            self.assertEqual(observed["accepted_tip"], self.accepted_start)
            self.assertEqual(set(observed), set(record))
            self._accepted_base_refusal(command)
        self._accepted_base_refusal("publish")
        tip = git(worktree, "rev-parse", "HEAD").stdout.strip()
        result = self._accepted_base_command("publish", *pins)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.repository, "rev-parse", "HEAD").stdout.strip(), tip)
        for name, content in (("start.txt", "bound source\n"),
                              ("public-base.txt", "public-base.txt\n"),
                              ("feature.txt", "task work\n")):
            self.assertEqual((self.repository / name).read_text(), content)
        self.assertFalse(worktree.exists())
        self.assertFalse(self.paths["record"].exists())
        self.assertNotEqual(git(self.repository, "show-ref", "--verify", record["branch_ref"], check=False).returncode, 0)

    def test_accepted_base_supported_partial_and_unused_selectors(self) -> None:
        worktree = self.prepare()
        self.commit_task_work(worktree)
        start = json.loads(self.paths["record"].read_text())["start_commit"]
        git(self.repository, "update-ref", "refs/remotes/origin/dev", start)
        control = self._accepted_base_command("inspect")
        self.assertEqual(control.returncode, 0, control.stderr)
        for command in ("inspect", "resume", "prepare", "publish"):
            for options in (["--accepted-base-ref", "refs/remotes/origin/dev"],
                            ["--accepted-base-commit", start], self._accepted_base_options(start)):
                with self.subTest(command=command, options=options):
                    self._accepted_base_refusal(command, *options)

    def test_accepted_base_ref_forms_and_changed_pin(self) -> None:

        _, base = self._accepted_base_history()
        git(self.repository, "update-ref", "refs/heads/local-base", base)
        git(self.repository, "update-ref", "refs/remotes/other/dev", base)
        git(self.repository, "symbolic-ref", "refs/remotes/origin/alias", "refs/remotes/origin/dev")
        blob = git(self.repository, "hash-object", "-w", "file.txt").stdout.strip()
        git(self.repository, "update-ref", "refs/remotes/origin/blob", blob)
        git(self.repository, "-c", "tag.gpgSign=false", "tag", "-a", "selector-tag", base, "-m", "selector fixture")
        tag = git(self.repository, "rev-parse", "refs/tags/selector-tag").stdout.strip()
        git(self.repository, "update-ref", "refs/remotes/origin/tag", tag)
        selectors = [
            ("origin/dev", base), ("refs/heads/local-base", base),
            ("refs/remotes/other/dev", base), ("refs/remotes/origin/alias", base),
            ("refs/remotes/origin/blob", blob),
            ("refs/remotes/origin/tag", tag),
            ("refs/remotes/origin/dev", self.accepted_start),
            ("refs/remotes/origin/dev", "0" * 39),
            ("refs/remotes/origin/dev", ""),
        ]
        for ref, commit in selectors:
            for command in ("inspect", "resume", "prepare", "publish"):
                with self.subTest(command=command, ref=ref, commit=commit):
                    self._accepted_base_refusal(command, *self._accepted_base_options(commit, ref))
        newer = self._accepted_base_side_commit(base, "newer-base.txt")
        git(self.repository, "update-ref", "refs/remotes/origin/dev", newer)
        for selected in (base, newer):
            self._accepted_base_refusal("publish", *self._accepted_base_options(selected))
    def test_accepted_base_third_and_newer_parents_are_refused(self) -> None:
        worktree, base = self._accepted_base_history()
        valid_tip = git(worktree, "rev-parse", "HEAD").stdout.strip()
        for parent, name in ((self.accepted_common, "third-history.txt"), (base, "newer-history.txt")):
            extra = self._accepted_base_side_commit(parent, name)
            git(worktree, "merge", "--no-ff", "-qm", name, extra)
            for command in ("inspect", "resume", "prepare", "publish"):
                self._accepted_base_refusal(command, *self._accepted_base_options(base))
            git(worktree, "reset", "--hard", valid_tip)

    def test_accepted_base_orphan_source_is_refused(self) -> None:
        worktree, _ = self._accepted_base_history(merge=False)
        tree_source = self._accepted_base_side_commit(self.accepted_common, "orphan.txt")
        tree = git(self.repository, "rev-parse", f"{tree_source}^{{tree}}").stdout.strip()
        orphan = git(self.repository, "commit-tree", tree, "-m", "unrelated accepted source").stdout.strip()
        git(self.repository, "update-ref", "refs/remotes/origin/dev", orphan)
        git(worktree, "merge", "--allow-unrelated-histories", "--no-ff", "-qm", "orphan source", orphan)
        for command in ("inspect", "resume", "prepare", "publish"):
            self._accepted_base_refusal(command, *self._accepted_base_options(orphan))

    def test_accepted_base_missing_bound_start_is_refused(self) -> None:
        worktree, base = self._accepted_base_history(merge=False)
        git(worktree, "reset", "--hard", base)
        for command in ("inspect", "resume", "prepare", "publish"):
            self._accepted_base_refusal(command, *self._accepted_base_options(base))

    def test_accepted_base_omitted_advanced_tip_is_refused(self) -> None:
        worktree, base = self._accepted_base_history(merge=False)
        advanced = git(worktree, "rev-parse", "HEAD").stdout.strip()
        renewed = self._accepted_base_command("resume")
        self.assertEqual(renewed.returncode, 0, renewed.stderr)
        self.assertEqual(json.loads(self.paths["record"].read_text())["accepted_tip"], advanced)
        git(worktree, "reset", "--hard", self.accepted_start)
        git(worktree, "merge", "--no-ff", "-qm", "base without admitted work", base)
        for command in ("inspect", "resume", "prepare", "publish"):
            self._accepted_base_refusal(command, *self._accepted_base_options(base))

    def test_accepted_base_pending_resume_survives_refusal(self) -> None:
        worktree, base = self._accepted_base_history()
        self.paths["journal"].write_bytes(self.paths["record"].read_bytes())
        self.paths["journal"].chmod(0o600)
        newer = self._accepted_base_side_commit(base, "stale-base.txt")
        git(self.repository, "update-ref", "refs/remotes/origin/dev", newer)
        for command in ("resume", "prepare"):
            self._accepted_base_refusal(command, *self._accepted_base_options(base))
        git(self.repository, "update-ref", "refs/remotes/origin/dev", base)
        extra = self._accepted_base_side_commit(self.accepted_common, "forbidden-history.txt")
        git(worktree, "merge", "--no-ff", "-qm", "forbidden history", extra)
        for command in ("resume", "prepare"):
            self._accepted_base_refusal(command, *self._accepted_base_options(base))

    def test_accepted_base_replay_requires_exact_ref_and_commit(self) -> None:
        worktree, base = self._accepted_base_history()
        collision = self._accepted_base_interrupted_publication(worktree, base)
        git(self.repository, "update-ref", "refs/remotes/origin/same-base", base)
        self._accepted_base_refusal("publish", *self._accepted_base_options(base, "refs/remotes/origin/same-base"))
        self._accepted_base_refusal("publish")
        collision.rename(self.base / "preserved-prior-evidence")
        tip = git(worktree, "rev-parse", "HEAD").stdout.strip()
        result = self._accepted_base_command("publish", *self._accepted_base_options(base))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.repository, "rev-parse", "HEAD").stdout.strip(), tip)
        self.assertFalse(worktree.exists())
        self.assertFalse(self.paths["publication"].exists())
        self.assertEqual((collision / "run.log").read_text(), "current evidence\n")
        self.assertEqual((self.base / "preserved-prior-evidence/prior.log").read_text(), "prior evidence\n")

    def test_accepted_base_journal_corruption_preserves_transaction(self) -> None:
        worktree, base = self._accepted_base_history()
        collision = self._accepted_base_interrupted_publication(worktree, base)
        collision.rename(self.base / "preserved-prior-evidence")
        original = self.paths["publication"].read_bytes()
        variants = []
        extra_outer = json.loads(original)
        extra_outer["unexpected"] = True
        variants.append(extra_outer)
        for replacement in ({"ref": "refs/remotes/origin/dev", "commit": base, "unexpected": True},
                            {"ref": 42, "commit": base}, None):
            changed = json.loads(original)
            changed["accepted_base"] = replacement
            variants.append(changed)
        for changed in variants:
            self._accepted_base_write_publication(changed)
            self._accepted_base_refusal("publish", *self._accepted_base_options(base))
        self.paths["publication"].write_bytes(original)
        result = self._accepted_base_command("publish", *self._accepted_base_options(base))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(worktree.exists())
        self.assertFalse(self.paths["publication"].exists())

    def test_accepted_base_historical_publication_payload_still_resumes(self) -> None:
        worktree = self.prepare()
        accepted = self.commit_task_work(worktree)
        record = json.loads(self.paths["record"].read_text())
        self._accepted_base_write_publication({
            "operation": "publish", "repository_identity": record["repository_identity"],
            "task": record["task"], "source_ref": record["source_ref"],
            "branch_ref": record["branch_ref"], "worktree_path": record["worktree_path"],
            "source_tip_before": record["start_commit"], "accepted_commit": accepted,
        })
        result = self._accepted_base_command("publish")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.repository, "rev-parse", "HEAD").stdout.strip(), accepted)
        self.assertEqual((self.repository / "feature.txt").read_text(), "task work\n")
        self.assertFalse(worktree.exists())
        self.assertFalse(self.paths["publication"].exists())
        self.assertFalse(self.paths["record"].exists())
        self.assertNotEqual(git(self.repository, "show-ref", "--verify", record["branch_ref"], check=False).returncode, 0)

    def test_accepted_base_ref_is_rechecked_before_source_publication(self) -> None:

        _, base = self._accepted_base_history()
        newer = self._accepted_base_side_commit(base, "later-public-base.txt")
        marker = self.base / "ref-moved"
        runner = self.base / "ref-interleaving.py"
        runner.write_text(
            "import importlib.util,subprocess,sys\n"
            "from pathlib import Path\n"
            "script,repository,replacement,marker=sys.argv[1:5]\n"
            "arguments=sys.argv[5:]\n"
            "spec=importlib.util.spec_from_file_location('interleaved_manager',script)\n"
            "module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)\n"
            "original=module.validate_accepted_base\n"
            "def interleave(*args,**kwargs):\n"
            " value=original(*args,**kwargs)\n"
            " if value is not None and not Path(marker).exists():\n"
            "  subprocess.run(['git','-C',repository,'update-ref',value['ref'],replacement],check=True)\n"
            "  Path(marker).write_text(replacement)\n"
            " return value\n"
            "module.validate_accepted_base=interleave\n"
            "sys.argv=[script,*arguments]\n"
            "raise SystemExit(module.main())\n", encoding="utf-8",
        )
        before = _accepted_base_state(self.repository, self.allowed_root, self.paths)
        result = subprocess.run(
            [sys.executable, str(runner), str(getattr(self, "manager_script", SCRIPT)),
             str(self.repository), newer, str(marker), "publish", self.plan,
             "--allowed-root", str(self.allowed_root), "--owner-id", "owner-a",
             *self._accepted_base_options(base)], cwd=self.repository,
            env={**os.environ, "HOME": str(self.home)}, text=True, capture_output=True, timeout=30,
        )
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(marker.read_text(), newer)
        before["refs"] = before["refs"].replace(f"refs/remotes/origin/dev {base}", f"refs/remotes/origin/dev {newer}")
        self.assertEqual(_accepted_base_state(self.repository, self.allowed_root, self.paths), before)

    def test_accepted_base_retained_mode_stops_before_transition_loading(self) -> None:

        _, base = self._accepted_base_history()
        marker = self.base / "transition-entered"
        runner = self.base / "retained-interleaving.py"
        runner.write_text(
            "import importlib.util,sys\nfrom pathlib import Path\n"
            "script,marker=sys.argv[1:3];arguments=sys.argv[3:]\n"
            "spec=importlib.util.spec_from_file_location('retained_manager',script)\n"
            "module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)\n"
            "original=module.load_restructure_module\n"
            "def observe(*args,**kwargs):\n"
            " Path(marker).write_text('entered')\n"
            " return original(*args,**kwargs)\n"
            "module.load_restructure_module=observe\n"
            "sys.argv=[script,*arguments]\nraise SystemExit(module.main())\n", encoding="utf-8",
        )
        transition = self.base / "transition.json"
        transition.write_text("{}\n", encoding="utf-8")
        for options in (["--accepted-base-ref", "refs/remotes/origin/dev"],
                        ["--accepted-base-commit", base], self._accepted_base_options(base)):
            before = _accepted_base_state(self.repository, self.allowed_root, self.paths)
            result = subprocess.run(
                [sys.executable, str(runner), str(getattr(self, "manager_script", SCRIPT)),
                 str(marker), "publish", self.plan, "--allowed-root", str(self.allowed_root),
                 "--owner-id", "owner-a", "--retain-worktree", "--transition-journal", str(transition),
                 *options], cwd=self.repository, env={**os.environ, "HOME": str(self.home)},
                text=True, capture_output=True, timeout=30,
            )
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertFalse(marker.exists())
            self.assertEqual(_accepted_base_state(self.repository, self.allowed_root, self.paths), before)

    def test_accepted_base_fresh_create_and_retire_remain_closed(self) -> None:
        base = self._accepted_base_side_commit(git(self.repository, "rev-parse", "HEAD").stdout.strip(), "public-base.txt")
        git(self.repository, "update-ref", "refs/remotes/origin/dev", base)
        variants = (["--accepted-base-ref", "refs/remotes/origin/dev"],
                    ["--accepted-base-commit", base], self._accepted_base_options(base))
        for options in variants:
            self._accepted_base_refusal("prepare", *options)
            self._accepted_base_refusal(
                "create", "--worktree", str(self.allowed_root / "not-created"),
                "--branch", "not-created", *options,
            )
        worktree = self.prepare()
        for options in variants:
            self._accepted_base_refusal("retire", "--stopped", *options)
        control = self._accepted_base_command("retire", "--stopped")
        self.assertEqual(control.returncode, 0, control.stderr)
        self.assertFalse(worktree.exists())

    def test_accepted_base_schema_one_enrolment_remains_closed(self) -> None:
        label = "docs/plan/execution-groups/base-pair.json"
        first = (
            "status: in_progress\nplan_purpose: implementation\n"
            "primary_invariant: preserve first fixture scope\n"
            f"execution_group: {label}\nwrite_scope:\n  - feature.txt\n"
            "context_files:\n  - AGENTS.md\n"
        )
        (self.repository / self.plan).write_text(first, encoding="utf-8")
        git(self.repository, "add", self.plan)
        git(self.repository, "commit", "-qm", "group-ready unchanged member")
        _, base = self._accepted_base_history()
        partner = "docs/plan/active/312-partner.md"
        second = first.replace("first fixture", "second fixture").replace("feature.txt", "partner.txt")
        (self.repository / partner).write_text(second, encoding="utf-8")
        group = GROUP_MODULE
        members = []
        for path, body, scope in ((self.plan, first, "feature.txt"), (partner, second, "partner.txt")):
            members.append({"plan_id": Path(path).name[:3], "plan_path": path,
                            "plan_digest": group.digest(body),
                            "write_scope_digest": group.canonical_digest([scope])})
        description = self.repository / label
        description.parent.mkdir(parents=True)
        description.write_text(json.dumps({
            "schema_version": 1, "group_id": "base-pair", "target_ref": SOURCE_REF,
            "declared_independence": "disjoint fixture product paths", "members": members,
        }) + "\n", encoding="utf-8")
        git(self.repository, "add", partner, label)
        git(self.repository, "commit", "-qm", "enrol existing member")
        self.assertIsNotNone(group.enrolled_member(self.repository, self.plan))
        for command in ("prepare", "resume", "inspect", "publish"):
            self._accepted_base_refusal(command, *self._accepted_base_options(base))


    def test_retained_transition_accepts_plan_only_commit_and_dirty_snapshot(
        self,
    ) -> None:
        worktree = self.prepare()
        source_tip = git(worktree, "rev-parse", "HEAD").stdout.strip()
        product = worktree / "file.txt"
        product.write_text("promoted candidate\n", encoding="utf-8")
        successor = "docs/plan/active/312-successor.md"
        contract_path = "docs/plan/replanned/contracts/311-replan.json"
        contract = {
            "schema_version": 4,
            "dirty_product_paths": ["file.txt"],
            "promoted_dirty_paths": ["file.txt"],
            "successors": [
                {
                    "path": successor,
                    "content": (
                        "status: in_progress\n"
                        "implementation_mode: parent_direct\n"
                    ),
                }
            ],
        }
        for relative, content in (
            (successor, contract["successors"][0]["content"]),
            (contract_path, json.dumps(contract, sort_keys=True) + "\n"),
        ):
            path = worktree / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        git(worktree, "add", successor, contract_path)
        git(worktree, "commit", "-qm", "publish replan transition")
        accepted = git(worktree, "rev-parse", "HEAD").stdout.strip()
        snapshot = [
            {
                "path": "file.txt",
                "status_digest": "sha256:" + "a" * 64,
                "index_digest": "sha256:" + "b" * 64,
                "file": {
                    "kind": "regular",
                    "mode": 0o644,
                    "link_count": 1,
                    "size": len("promoted candidate\n"),
                    "content_digest": "sha256:" + "c" * 64,
                    "device": 1,
                    "inode": 2,
                    "mtime_ns": 3,
                    "ctime_ns": 4,
                },
            }
        ]
        payload = {
            "phase": "complete",
            "source_head": source_tip,
            "dirty_product_snapshot": snapshot,
            "result_path": contract_path,
            "operations": [
                {
                    "path": successor,
                    "target_content": contract["successors"][0]["content"],
                    "target_mode": 0o644,
                },
                {
                    "path": contract_path,
                    "target_content": json.dumps(contract, sort_keys=True) + "\n",
                    "target_mode": 0o644,
                },
            ],
        }
        journal = self.base / "transition.json"
        journal.write_text(
            json.dumps(
                {
                    "journal_identity": "sha256:test",
                    "source_head": source_tip,
                }
            )
            + "\n",
            encoding="utf-8",
        )

        class Restructure:
            class RestructureError(Exception):
                pass

            @staticmethod
            def load_journal(path: Path, identity: str, **kwargs):
                return payload

            @staticmethod
            def dirty_product_snapshot(paths: list[str]):
                return snapshot

        with mock.patch.object(
            WORKTREE_MODULE,
            "load_restructure_module",
            return_value=Restructure,
        ):
            WORKTREE_MODULE.validate_retained_replan_transition(
                worktree,
                {"task": plan_selector(self.plan)},
                journal,
                accepted,
                source_tip,
            )
        self.assertEqual(product.read_text(encoding="utf-8"), "promoted candidate\n")

    def test_publication_from_inside_the_task_worktree_retires_it_fully(self) -> None:
        """Retirement must not depend on the directory it deletes.

        An agent naturally publishes from the worktree it worked in. Running the
        removal from there once left the registration pruned but the branch and
        ownership record stranded, which blocked the next preparation.
        """

        worktree = self.prepare()
        accepted = self.commit_task_work(worktree)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "publish", self.plan, "--owner-id", "owner-a"],
            cwd=worktree,
            env={**os.environ, "HOME": str(self.home)},
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            git(self.repository, "rev-parse", "refs/heads/dev").stdout.strip(), accepted
        )
        self.assertFalse(worktree.exists())
        self.assertEqual(
            git(self.repository, "rev-parse", "--verify", "refs/heads/plan/311-publish",
                check=False).returncode,
            128,
        )
        self.assertFalse(self.paths["record"].exists())
        self.assertFalse(self.paths["journal"].exists())

    def test_retire_recovers_a_record_whose_worktree_is_already_gone(self) -> None:
        """An interrupted retirement must stay recoverable by a supported command.

        Retirement is not atomic. A crash after `git worktree remove` and before
        the record is unlinked leaves a record naming a directory that is gone.
        Every command resolves that directory first, so publish, retire, prepare,
        resume and inspect all refused it while the completion gate kept
        reporting the task, which no supported command could clear.
        """

        worktree = self.prepare()
        accepted = self.commit_task_work(worktree)
        self.run_command("publish", self.plan, "--owner-id", "owner-a")
        # Reproduce the interruption: the directory and registration are gone,
        # the branch is published, and only the record survived.
        worktree_again = self.prepare()
        shutil.rmtree(worktree_again)
        self.assertTrue(self.paths["record"].exists())

        result = self.run_command("retire", self.plan, "--owner-id", "owner-a")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["recovered"])
        self.assertFalse(self.paths["record"].exists())
        self.assertFalse(self.paths["publication"].exists())
        self.assertEqual(
            git(
                self.repository,
                "rev-parse",
                "--verify",
                "refs/heads/plan/311-publish",
                check=False,
            ).returncode,
            128,
        )
        self.assertNotIn(str(worktree_again), git(self.repository, "worktree", "list").stdout)
        self.assertEqual(
            git(self.repository, "rev-parse", "refs/heads/dev").stdout.strip(), accepted
        )
        # The recovered task identity is reusable, which is the point.
        self.assertEqual(
            self.run_command(
                "prepare",
                self.plan,
                "--allowed-root",
                str(self.allowed_root),
                "--owner-id",
                "owner-a",
            ).returncode,
            0,
        )

    def test_recovery_keeps_unpublished_commits_unless_their_loss_is_acknowledged(self) -> None:
        """Recovery finishes a retirement; it never silently discards work."""

        worktree = self.prepare()
        accepted = self.commit_task_work(worktree)
        shutil.rmtree(worktree)
        result = self.run_command("retire", self.plan, "--owner-id", "owner-a")
        self.assertEqual(result.returncode, 1)
        self.assertIn("not reachable", result.stderr)
        self.assertTrue(self.paths["record"].exists())
        self.assertEqual(
            git(
                self.repository, "rev-parse", "refs/heads/plan/311-publish"
            ).stdout.strip(),
            accepted,
        )
        acknowledged = self.run_command(
            "retire", self.plan, "--owner-id", "owner-a", "--stopped"
        )
        self.assertEqual(acknowledged.returncode, 0, acknowledged.stderr)
        self.assertFalse(self.paths["record"].exists())

    def test_a_create_interrupted_before_its_journal_is_cleared_still_settles(self) -> None:
        """An interrupted create must not need a publication to clear it.

        The create journal is first written with a pending worktree identity,
        which the record then supplies. Writing the record without rewriting
        that journal left the two differing on an immutable field, so every
        command refused and the only escape was to commit work and publish it.
        An investigation task that crashed here could never be abandoned.
        """

        crash = self.base / "crash.py"
        crash.write_text(
            "import importlib.util, sys\n"
            "spec = importlib.util.spec_from_file_location('m', sys.argv[1])\n"
            "module = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(module)\n"
            "record_path, original = sys.argv[2], module.atomic_write\n"
            "def crashing(path, payload):\n"
            "    original(path, payload)\n"
            "    if str(path) == record_path:\n"
            "        raise SystemExit(9)\n"
            "module.atomic_write = crashing\n"
            "sys.argv = ['manage-task-worktrees.py'] + sys.argv[3:]\n"
            "raise SystemExit(module.main())\n",
            encoding="utf-8",
        )
        result = subprocess.run(
            [
                sys.executable,
                str(crash),
                str(SCRIPT),
                str(self.paths["record"]),
                "prepare",
                self.plan,
                "--allowed-root",
                str(self.allowed_root),
                "--owner-id",
                "owner-a",
            ],
            cwd=self.repository,
            env={**os.environ, "HOME": str(self.home)},
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(result.returncode, 9, result.stderr)
        self.assertTrue(self.paths["record"].exists())
        self.assertTrue(self.paths["journal"].exists(), "the crash window must be real")

        # The journal now agrees with its record on every immutable field, so
        # the ordinary resume recovery accepts and clears it.
        resumed = self.run_command(
            "prepare",
            self.plan,
            "--allowed-root",
            str(self.allowed_root),
            "--owner-id",
            "owner-a",
        )
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertFalse(self.paths["journal"].exists())

        # Abandoning the task is now possible without publishing anything.
        settled = self.run_command(
            "retire", self.plan, "--owner-id", "owner-a", "--stopped"
        )
        self.assertEqual(settled.returncode, 0, settled.stderr)
        self.assertFalse(self.paths["record"].exists())
        self.assertEqual(
            self.run_command(
                "prepare",
                self.plan,
                "--allowed-root",
                str(self.allowed_root),
                "--owner-id",
                "owner-a",
            ).returncode,
            0,
        )

    def test_publication_clears_a_resume_journal_it_leaves_behind(self) -> None:
        """Publication is the one command that runs with a resume journal.

        A crash inside `resume` between writing the record and unlinking its
        journal leaves one behind. Publication removed the record but not that
        journal, so the next task with this identity refused on bound facts
        that no longer described anything, and no command could clear it.
        """

        worktree = self.prepare()
        self.commit_task_work(worktree)
        self.paths["journal"].write_bytes(self.paths["record"].read_bytes())
        result = self.run_command("publish", self.plan, "--owner-id", "owner-a")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.paths["record"].exists())
        self.assertFalse(self.paths["journal"].exists())
        self.assertEqual(
            self.run_command(
                "prepare",
                self.plan,
                "--allowed-root",
                str(self.allowed_root),
                "--owner-id",
                "owner-a",
            ).returncode,
            0,
        )

    def test_recovery_reaches_a_stranded_record_that_kept_a_resume_journal(self) -> None:
        """Both interruptions are ordinary, so their combination must recover too.

        The completion gate names `retire` for a record whose worktree is gone.
        Refusing on the resume journal before the stranded case was considered
        made that instruction impossible to follow.
        """

        worktree = self.prepare()
        accepted = self.commit_task_work(worktree)
        self.run_command("publish", self.plan, "--owner-id", "owner-a")
        worktree_again = self.prepare()
        self.paths["journal"].write_bytes(self.paths["record"].read_bytes())
        shutil.rmtree(worktree_again)

        result = self.run_command("retire", self.plan, "--owner-id", "owner-a")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.paths["record"].exists())
        self.assertFalse(self.paths["journal"].exists())
        self.assertEqual(
            git(self.repository, "rev-parse", "refs/heads/dev").stdout.strip(), accepted
        )

    def test_retire_still_refuses_a_resume_journal_for_a_live_worktree(self) -> None:
        """Admitting the journal must not weaken retirement of a present worktree."""

        worktree = self.prepare()
        self.commit_task_work(worktree)
        self.paths["journal"].write_bytes(self.paths["record"].read_bytes())
        result = self.run_command("retire", self.plan, "--owner-id", "owner-a")
        self.assertEqual(result.returncode, 1)
        self.assertIn("interrupted resume journal", result.stderr)
        self.assertTrue(worktree.exists())
        self.assertTrue(self.paths["record"].exists())

    def test_publication_fast_forwards_and_retires_the_exact_task(self) -> None:
        worktree = self.prepare()
        evidence = worktree / ".agent-logs"
        evidence.mkdir()
        (evidence / "run.log").write_text("evidence\n", encoding="utf-8")
        accepted = self.commit_task_work(worktree)
        result = self.run_command("publish", self.plan, "--owner-id", "owner-a")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["published_commit"], accepted)
        self.assertEqual(
            git(self.repository, "rev-parse", "refs/heads/dev").stdout.strip(), accepted
        )
        self.assertEqual(git(self.repository, "rev-parse", "HEAD").stdout.strip(), accepted)
        self.assertFalse(worktree.exists())
        self.assertNotEqual(
            git(
                self.repository,
                "rev-parse",
                "--verify",
                "refs/heads/plan/311-publish",
                check=False,
            ).returncode,
            0,
        )
        self.assertFalse(self.paths["record"].exists())
        self.assertTrue(
            (self.repository / ".agent-logs/retired-tasks/311-publish/run.log").is_file()
        )

    def test_success_requires_the_worktree_and_branch_to_be_absent(self) -> None:
        worktree = self.prepare()
        self.commit_task_work(worktree)
        self.run_command("publish", self.plan, "--owner-id", "owner-a")
        self.assertIsNone(GUARD_MODULE.find_binding(self.repository))
        listed = git(self.repository, "worktree", "list").stdout
        self.assertNotIn(str(worktree), listed)

    def test_publication_refuses_an_empty_task_branch(self) -> None:
        self.prepare()
        result = self.run_command("publish", self.plan, "--owner-id", "owner-a")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no commit to publish", result.stderr)

    def test_publication_preserves_a_dirty_source_checkout(self) -> None:
        worktree = self.prepare()
        self.commit_task_work(worktree)
        (self.repository / "uncommitted.txt").write_text("keep me\n", encoding="utf-8")
        result = self.run_command("publish", self.plan, "--owner-id", "owner-a")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("preserved unchanged", result.stderr)
        self.assertTrue((self.repository / "uncommitted.txt").is_file())
        self.assertTrue(worktree.exists())
        self.assertTrue(self.paths["record"].exists())

    def test_publication_refuses_a_dirty_task_worktree(self) -> None:
        worktree = self.prepare()
        self.commit_task_work(worktree)
        (worktree / "scratch.txt").write_text("scratch\n", encoding="utf-8")
        result = self.run_command("publish", self.plan, "--owner-id", "owner-a")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("task worktree is dirty", result.stderr)
        self.assertTrue((worktree / "scratch.txt").is_file())

    def test_publication_refuses_a_drifted_non_fast_forward_source(self) -> None:
        worktree = self.prepare()
        self.commit_task_work(worktree)
        (self.repository / "diverged.txt").write_text("diverged\n", encoding="utf-8")
        git(self.repository, "add", "diverged.txt")
        git(self.repository, "commit", "-qm", "diverge the source")
        result = self.run_command("publish", self.plan, "--owner-id", "owner-a")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not a fast-forward", result.stderr)
        self.assertTrue(worktree.exists())
        self.assertTrue((self.repository / "diverged.txt").is_file())

    def test_publication_resumes_after_an_interrupted_retirement(self) -> None:
        worktree = self.prepare()
        accepted = self.commit_task_work(worktree)
        git(self.repository, "merge", "--ff-only", accepted)
        result = self.run_command("publish", self.plan, "--owner-id", "owner-a")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(worktree.exists())
        self.assertEqual(
            git(self.repository, "rev-parse", "refs/heads/dev").stdout.strip(), accepted
        )

    def test_publication_rejects_an_accepted_commit_that_is_not_the_tip(self) -> None:
        worktree = self.prepare()
        start = git(worktree, "rev-parse", "HEAD").stdout.strip()
        self.commit_task_work(worktree)
        result = self.run_command(
            "publish", self.plan, "--owner-id", "owner-a", "--accepted-commit", start
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("exact task branch tip", result.stderr)

    def test_retirement_of_unpublished_work_stays_explicit(self) -> None:
        worktree = self.prepare()
        self.commit_task_work(worktree)
        result = self.run_command("retire", self.plan, "--owner-id", "owner-a")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("publish it first", result.stderr)
        self.assertTrue(worktree.exists())

    def test_stopped_retirement_keeps_recoverable_commits(self) -> None:
        worktree = self.prepare()
        self.commit_task_work(worktree)
        result = self.run_command("retire", self.plan, "--owner-id", "owner-a", "--stopped")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("recoverable", result.stderr)
        self.assertTrue(worktree.exists())

    def test_stopped_retirement_removes_an_effect_free_worktree(self) -> None:
        worktree = self.prepare()
        result = self.run_command("retire", self.plan, "--owner-id", "owner-a", "--stopped")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(worktree.exists())
        self.assertFalse(self.paths["record"].exists())

    def test_publication_releases_only_the_tasks_unused_identifiers(self) -> None:
        worktree = self.prepare()
        unused = [
            GUARD_MODULE.reserve_plan_id(worktree, input_digest="sha256:" + marker * 64)
            for marker in ("a", "b")
        ]
        other = GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest="sha256:" + "c" * 64
        )
        self.commit_task_work(worktree)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "publish", self.plan, "--owner-id", "owner-a"],
            cwd=worktree, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        ledger = GUARD_MODULE.reservation_ledger_path(self.repository)
        self.assertEqual(GUARD_MODULE.read_reservations(ledger), [other])
        replacement = GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest="sha256:" + "d" * 64
        )
        self.assertEqual(replacement["plan_id"], unused[0]["plan_id"])

    def test_retirement_releases_unused_identifiers_including_stranded_recovery(self) -> None:
        for stranded in (False, True):
            with self.subTest(stranded=stranded):
                worktree = self.prepare()
                unused = GUARD_MODULE.reserve_plan_id(
                    worktree, input_digest="sha256:" + "a" * 64
                )
                other = GUARD_MODULE.reserve_plan_id(
                    self.repository, input_digest="sha256:" + "b" * 64
                )
                if stranded:
                    git(self.repository, "worktree", "remove", str(worktree))
                result = self.run_command(
                    "retire", self.plan, "--owner-id", "owner-a", "--stopped"
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                ledger = GUARD_MODULE.reservation_ledger_path(self.repository)
                self.assertEqual(GUARD_MODULE.read_reservations(ledger), [other])
                replacement = GUARD_MODULE.reserve_plan_id(
                    self.repository, input_digest="sha256:" + "c" * 64
                )
                self.assertEqual(replacement["plan_id"], unused["plan_id"])
                GUARD_MODULE.release_unwritten_plan_id_reservations(
                    self.repository, self.repository
                )

    def _write_control_record(self, reservations, migrations=None,
                              executions=None) -> Path:
        """Write the fixture repository's execution control record.

        The record lives in the fixed control directory under the
        (mocked) home and binds this repository's clone identity,
        exactly as the controller's dedicated registration writes it.
        """
        common = subprocess.run(
            ["git", "rev-parse", "--git-common-dir"], cwd=self.repository,
            check=True, capture_output=True, text=True).stdout.strip()
        identity = "sha256:" + hashlib.sha256(
            str((self.repository / common).resolve()).encode()).hexdigest()
        directory = self.home / ".project-agent-workflow-control" / "v1"
        directory.mkdir(parents=True, exist_ok=True)
        record_path = directory / "fixture-record.json"
        record = {
            "clone_identities": {identity: {
                "common_dir": str((self.repository / common).resolve()),
                "origin_full_name": "example/reserve"}},
            "reservations": reservations,
        }
        if migrations is not None:
            record["migrations"] = migrations
        if executions is not None:
            record["executions"] = executions
        record_path.write_text(json.dumps(record), encoding="utf-8")
        return record_path

    def test_non_trial_publication_lock_only_yields_when_no_trial_applies(self) -> None:
        # A non-plan publication is gated only when a delegated-write
        # trial is in force for it. The gate reads the repository's
        # execution control record directly: with no record binding
        # this clone the decision defers to the controller path (the
        # lock yields False); with a record that plainly holds no
        # binding reservation the legacy direct-task path holds (True);
        # an open reservation, or the closed trial that accepted this
        # very commit, sends the publication to the controller path
        # (False).
        module = WORKTREE_MODULE
        commit = "a" * 40
        accepted = "b" * 40
        with mock.patch("pwd.getpwuid",
                        return_value=SimpleNamespace(pw_dir=str(self.home))):
            with module._non_trial_publication_lock(self.repository, commit) as legacy:
                self.assertFalse(legacy)
            record_path = self._write_control_record({})
            self.assertEqual(module._trial_control_record_path(self.repository),
                             record_path)
            with module._non_trial_publication_lock(self.repository, commit) as legacy:
                self.assertTrue(legacy)
            self._write_control_record(
                {"approval-1": {
                    "run_id": "run-1", "state_path": str(self.base / "closed-trial.state"),
                    "genesis_digest": "sha256:" + "0" * 64, "closed": True}},
                executions={"run-1": {"accepted_commit": accepted}})
            with module._non_trial_publication_lock(self.repository, commit) as legacy:
                self.assertTrue(legacy)
            with module._non_trial_publication_lock(self.repository, accepted) as legacy:
                self.assertFalse(legacy)
            value = json.loads(record_path.read_text(encoding="utf-8"))
            value["reservations"]["approval-1"]["closed"] = False
            record_path.write_text(json.dumps(value), encoding="utf-8")
            with module._non_trial_publication_lock(self.repository, commit) as legacy:
                self.assertFalse(legacy)

    def test_non_trial_publication_lock_defers_when_origin_no_longer_matches(self) -> None:
        # The early pass selects the control record by the clone's
        # identity alone, so a clone whose origin was repointed at a
        # different repository after registration would otherwise act
        # on the old record and take the legacy path without the
        # controller ever checking the origin. When the current
        # origin no longer matches the name the record registered for
        # this clone, the gate defers to the controller path; when it
        # matches again, the plain reading stands.
        module = WORKTREE_MODULE
        commit = "a" * 40
        with mock.patch("pwd.getpwuid",
                        return_value=SimpleNamespace(pw_dir=str(self.home))):
            record_path = self._write_control_record({})
            value = json.loads(record_path.read_text(encoding="utf-8"))
            value["repository_full_name"] = "example/reserve"
            value["repository_host"] = "example.invalid"
            record_path.write_text(json.dumps(value), encoding="utf-8")
            git(self.repository, "remote", "set-url", "origin",
                "https://example.invalid/other/repository.git")
            with module._non_trial_publication_lock(self.repository, commit) as legacy:
                self.assertFalse(legacy)
            git(self.repository, "remote", "set-url", "origin",
                "https://example.invalid/example/reserve.git")
            with module._non_trial_publication_lock(self.repository, commit) as legacy:
                self.assertTrue(legacy)

    def test_non_trial_publication_lock_defers_to_a_prepared_migration(self) -> None:
        # A migration between its preparation and its completion
        # holds the control record in transition: its reservations
        # may still be empty, so a plain reading must not call the
        # publication unrelated and take the legacy path. The gate
        # defers to the controller path, which refuses while the
        # migration is prepared.
        module = WORKTREE_MODULE
        commit = "a" * 40
        with mock.patch("pwd.getpwuid",
                        return_value=SimpleNamespace(pw_dir=str(self.home))):
            self._write_control_record(
                {}, migrations=[{"migration_id": "migration-1",
                                 "stage": "prepared", "run_id": "run-1"}])
            with module._non_trial_publication_lock(self.repository, commit) as legacy:
                self.assertFalse(legacy)
            self._write_control_record(
                {}, migrations=[{"migration_id": "migration-1",
                                 "stage": "completed", "run_id": "run-1"}])
            with module._non_trial_publication_lock(self.repository, commit) as legacy:
                self.assertTrue(legacy)

    def test_non_trial_publication_lock_rechecks_registry_under_lock(self) -> None:
        # A trial admitted between the record check and the shared
        # lock acquisition must not slip through on the stale result:
        # applicability is re-read under the lock, and the lock is
        # held through the publication.
        module = WORKTREE_MODULE
        commit = "a" * 40
        real = module._trial_applies_to_publication
        calls = []

        def racing(path, accepted_commit):
            calls.append(1)
            if len(calls) == 1:
                # The first read observes no trial; a reservation is
                # recorded before the shared lock is taken.
                value = json.loads(path.read_text(encoding="utf-8"))
                value["reservations"] = {"approval-1": {
                    "run_id": "run-1", "state_path": str(self.base / "trial.state"),
                    "genesis_digest": "sha256:" + "0" * 64, "closed": False}}
                path.write_text(json.dumps(value), encoding="utf-8")
                return False
            return real(path, accepted_commit)

        with mock.patch("pwd.getpwuid",
                        return_value=SimpleNamespace(pw_dir=str(self.home))):
            self._write_control_record({})
            with mock.patch.object(module, "_trial_applies_to_publication", racing):
                with module._non_trial_publication_lock(self.repository, commit) as legacy:
                    self.assertFalse(legacy)
        self.assertGreaterEqual(len(calls), 2)

    def _root_publication_module(self):
        """Load the manager from the repository root scripts.

        The publication gate resolves its own script layout from the
        module's file, so these tests load the root copy (whose
        layout the gate recognizes) rather than the staged authority
        copy the command tests use.
        """
        return load_module(ROOT / "scripts" / "manage-task-worktrees.py",
                           "manage_task_worktrees_pre_trial_publication")

    def _pre_trial_publication_fixture(self, *, policy_version="necessity-1"):
        """Commit a stand-in adopted core and a policy pinned to it.

        Returns (adoption, core blob, source tip). The physical core
        in the target is then moved on from the adopted bytes, so
        the authenticated path's physical-core pin refuses.
        """
        core = self.repository / "scripts" / "execution-state-core.py"
        core.parent.mkdir(parents=True, exist_ok=True)
        core.write_text("adopted pre-trial core fixture\n", encoding="utf-8")
        git(self.repository, "add", ".")
        git(self.repository, "commit", "-qm", "adopted pre-trial core")
        adoption = git(self.repository, "rev-parse", "HEAD").stdout.strip()
        blob = git(self.repository, "rev-parse",
                   f"{adoption}:scripts/execution-state-core.py").stdout.strip()
        policy = self.repository / "docs" / "agent" / "delegation-policy.json"
        policy.parent.mkdir(parents=True, exist_ok=True)
        policy.write_text(json.dumps(
            {"policy_version": policy_version,
             "controller_adoption_commit": adoption}), encoding="utf-8")
        git(self.repository, "add", ".")
        git(self.repository, "commit", "-qm", "pin the adopted controller")
        source_tip = git(self.repository, "rev-parse", "HEAD").stdout.strip()
        core.write_text("maintained physical core fixture\n", encoding="utf-8")
        return adoption, blob, source_tip

    def test_pre_trial_publication_takes_the_legacy_path_before_the_core_pin(self) -> None:
        # A direct task in an installation pinned to a released
        # pre-trial controller, with no control record, publishes on
        # the legacy path even when the physical core has moved on
        # from the adopted bytes (ordinary controller maintenance
        # included): the adopted core's Git blob identity positively
        # identifies the pre-trial release, and no trial can be in
        # force under it. Without that identification the same
        # publication is refused by the physical-core pin, ahead of
        # the controller path's own pre-trial fallback.
        module = self._root_publication_module()
        _adoption, blob, source_tip = self._pre_trial_publication_fixture()
        record = {"task": {"kind": module.DIRECT_TASK}}
        accepted = "c" * 40
        with mock.patch("pwd.getpwuid",
                        return_value=SimpleNamespace(pw_dir=str(self.home))):
            with self.assertRaises(module.WorktreeError) as refused:
                with module.canonical_serial_publication(
                        record, self.repository, self.repository,
                        source_tip, accepted):
                    pass
            self.assertIn("physical execution state core differs",
                          str(refused.exception))
            with mock.patch.object(module, "_PRE_TRIAL_CORE_BLOBS",
                                   frozenset({blob})):
                entered = False
                with module.canonical_serial_publication(
                        record, self.repository, self.repository,
                        source_tip, accepted):
                    entered = True
                self.assertTrue(entered)

    def test_pre_trial_publication_exception_stays_narrow(self) -> None:
        # The exception needs every condition at once: a necessity-1
        # adoption, a recognized pre-trial core, and plain absence
        # of any control record that can bind this clone. A
        # necessity-2 adoption, a record naming this clone, or a
        # record file that cannot be read plainly each keep the
        # authenticated path, whose physical-core pin refuses this
        # fixture.
        module = self._root_publication_module()
        adoption, blob, source_tip = self._pre_trial_publication_fixture()
        record = {"task": {"kind": module.DIRECT_TASK}}
        accepted = "c" * 40

        def attempt(tip):
            try:
                with module.canonical_serial_publication(
                        record, self.repository, self.repository,
                        tip, accepted):
                    return "published"
            except module.WorktreeError as error:
                return str(error)

        with mock.patch("pwd.getpwuid",
                        return_value=SimpleNamespace(pw_dir=str(self.home))), \
                mock.patch.object(module, "_PRE_TRIAL_CORE_BLOBS",
                                  frozenset({blob})):
            self.assertEqual(attempt(source_tip), "published")
            policy = self.repository / "docs" / "agent" / "delegation-policy.json"
            policy.write_text(json.dumps(
                {"policy_version": "necessity-2",
                 "controller_adoption_commit": adoption}), encoding="utf-8")
            git(self.repository, "add", ".")
            git(self.repository, "commit", "-qm", "repinned as necessity-2")
            necessity2_tip = git(self.repository, "rev-parse", "HEAD").stdout.strip()
            self.assertIn("physical execution state core differs",
                          attempt(necessity2_tip))
            record_path = self._write_control_record(
                {"approval-1": {
                    "run_id": "run-1", "state_path": str(self.base / "trial.state"),
                    "genesis_digest": "sha256:" + "0" * 64, "closed": False}})
            self.assertIn("physical execution state core differs",
                          attempt(source_tip))
            record_path.unlink()
            directory = self.home / ".project-agent-workflow-control" / "v1"
            (directory / "broken.json").write_text("{ not json", encoding="utf-8")
            self.assertIn("physical execution state core differs",
                          attempt(source_tip))

    def test_pre_trial_core_blob_allowlist_matches_the_released_cores(self) -> None:
        # The recognized pre-trial cores are exactly the Git blob
        # identities the managed core took across releases v1.7.0
        # through v1.12.0, verified against those releases' trees;
        # every later release carries the trial machinery.
        self.assertEqual(WORKTREE_MODULE._PRE_TRIAL_CORE_BLOBS, frozenset({
            "b386a6a43aff0f00170578638a917c469f85c24b",
            "63da9940a35732f2c6a53a3ac40b1c491b16722a",
            "5b722ded74b7a0b6a045eb09a3994d62c2743c7b",
        }))


class PlanIdentifierReservationTest(unittest.TestCase):
    """Disposable-repository tests for cross-worktree plan-identifier allocation."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.repository = self.base / "repository"
        self.repository.mkdir()
        git(self.repository, "init", "-q", "-b", "dev")
        git(self.repository, "config", "user.name", "Reservation Test")
        git(self.repository, "config", "user.email", "reserve@example.invalid")
        git(self.repository, "remote", "add", "origin", "git@github.com:example/reserve.git")
        self.publish_plans(
            "docs/plan/active/001-a.md",
            "docs/plan/backlog/002-b.md",
            "docs/plan/shelved/003-c.md",
            "docs/plan/checked/2026/01/004-d.md",
            "docs/plan/replanned/2026/01/005-e.md",
        )

    def tearDown(self) -> None:
        GUARD_MODULE._HELD_PLAN_LOCKS.clear()
        self.temp.cleanup()

    def publish_plans(self, *relative: str, index_ids: tuple[str, ...] = ("006",)) -> str:
        for item in relative:
            path = self.repository / item
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("status: in_progress\n", encoding="utf-8")
        rows = "".join(f"{value}\tdocs/plan/checked/2026/01/{value}-x.md\n" for value in index_ids)
        (self.repository / "docs/plan/checked.md").write_text(
            f"# Checked Plan Index\n\nid\tpath\n{rows}", encoding="utf-8"
        )
        git(self.repository, "add", "-A")
        git(self.repository, "commit", "-qm", "publish plans")
        return git(self.repository, "rev-parse", "HEAD").stdout.strip()

    @staticmethod
    def digest(marker: str) -> str:
        return "sha256:" + (marker * 64)[:64]

    def linked_worktree(self, name: str) -> Path:
        target = self.base / name
        git(self.repository, "worktree", "add", "-q", "-b", f"task/{name}", str(target), "dev")
        return target

    def test_published_scan_reads_every_lifecycle_location(self) -> None:
        commit = GUARD_MODULE.published_source_commit(self.repository)
        self.assertEqual(
            sorted(GUARD_MODULE.plan_ids_in_commit(self.repository, commit)),
            [1, 2, 3, 4, 5, 6],
        )

    def test_reservation_allocates_the_smallest_free_published_identifier(self) -> None:
        reservation = GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest=self.digest("a"), lifecycle="active", slug="next"
        )
        self.assertEqual(reservation["plan_id"], "007")
        self.assertEqual(reservation["relative_path"], "docs/plan/active/007-next.md")

    def test_the_same_checked_input_keeps_its_reserved_identifier(self) -> None:
        first = GUARD_MODULE.reserve_plan_id(self.repository, input_digest=self.digest("a"))
        second = GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest=self.digest("a"), lifecycle="active", slug="named"
        )
        self.assertEqual(first["plan_id"], second["plan_id"])
        self.assertEqual(second["relative_path"], "docs/plan/active/007-named.md")

    def test_revised_target_reuses_its_identifier_without_merging_other_targets(self) -> None:
        first = GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest=self.digest("a"), lifecycle="active", slug="draft"
        )
        for marker in ("b", "c"):
            revised = GUARD_MODULE.reserve_plan_id(
                self.repository, input_digest=self.digest(marker),
                lifecycle="active", slug="draft",
            )
            self.assertEqual(revised["plan_id"], first["plan_id"])
            self.assertEqual(revised["input_digest"], self.digest(marker))
        ledger = GUARD_MODULE.reservation_ledger_path(self.repository)
        self.assertEqual(GUARD_MODULE.read_reservations(ledger), [revised])
        other_slug = GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest=self.digest("c"), lifecycle="active", slug="other"
        )
        other_lifecycle = GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest=self.digest("c"), lifecycle="backlog", slug="draft"
        )
        linked = self.linked_worktree("same-target")
        other_worktree = GUARD_MODULE.reserve_plan_id(
            linked, input_digest=self.digest("c"), lifecycle="active", slug="draft"
        )
        self.assertEqual(
            [first["plan_id"], other_slug["plan_id"], other_lifecycle["plan_id"],
             other_worktree["plan_id"]],
            ["007", "008", "009", "010"],
        )
        GUARD_MODULE.mark_plan_id_written(
            self.repository, input_digest=self.digest("c"), plan_id=first["plan_id"]
        )
        after_write = GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest=self.digest("d"), lifecycle="active", slug="draft"
        )
        self.assertEqual(after_write["plan_id"], "011")

    def test_cleanup_preserves_written_and_other_worktree_entries_exactly(self) -> None:
        linked = self.linked_worktree("cleanup")
        unused = GUARD_MODULE.reserve_plan_id(linked, input_digest=self.digest("a"))
        written = GUARD_MODULE.reserve_plan_id(linked, input_digest=self.digest("b"))
        GUARD_MODULE.mark_plan_id_written(
            linked, input_digest=self.digest("b"), plan_id=written["plan_id"]
        )
        GUARD_MODULE.reserve_plan_id(self.repository, input_digest=self.digest("c"))
        ledger = GUARD_MODULE.reservation_ledger_path(self.repository)
        expected = [
            entry for entry in GUARD_MODULE.read_reservations(ledger)
            if entry["plan_id"] != unused["plan_id"]
        ]
        GUARD_MODULE.release_unwritten_plan_id_reservations(self.repository, linked)
        self.assertEqual(GUARD_MODULE.read_reservations(ledger), expected)
        replacement = GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest=self.digest("d")
        )
        self.assertEqual(replacement["plan_id"], unused["plan_id"])

    def test_a_second_linked_worktree_cannot_take_a_reserved_identifier(self) -> None:
        first = GUARD_MODULE.reserve_plan_id(self.repository, input_digest=self.digest("a"))
        linked = self.linked_worktree("second")
        second = GUARD_MODULE.reserve_plan_id(linked, input_digest=self.digest("b"))
        self.assertEqual(first["plan_id"], "007")
        self.assertEqual(second["plan_id"], "008")
        self.assertEqual(
            GUARD_MODULE.reservation_ledger_path(linked),
            GUARD_MODULE.reservation_ledger_path(self.repository),
        )

    def test_an_uncommitted_plan_file_does_not_claim_an_identifier(self) -> None:
        stray = self.repository / "docs/plan/active/007-uncommitted.md"
        stray.write_text("status: in_progress\n", encoding="utf-8")
        reservation = GUARD_MODULE.reserve_plan_id(self.repository, input_digest=self.digest("a"))
        self.assertEqual(reservation["plan_id"], "007")

    def test_publication_consumes_the_reservation(self) -> None:
        reserved = GUARD_MODULE.reserve_plan_id(self.repository, input_digest=self.digest("a"))
        self.assertEqual(GUARD_MODULE.reserved_plan_ids(self.repository), {7})
        self.publish_plans(f"docs/plan/active/{reserved['plan_id']}-published.md")
        self.assertEqual(GUARD_MODULE.reserved_plan_ids(self.repository), set())
        following = GUARD_MODULE.reserve_plan_id(self.repository, input_digest=self.digest("b"))
        self.assertEqual(following["plan_id"], "008")

    def test_an_expired_reservation_without_a_live_worktree_is_released(self) -> None:
        moment = int(time.time())
        GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest=self.digest("a"), now=moment, lease_seconds=60
        )
        ledger = GUARD_MODULE.reservation_ledger_path(self.repository)
        entries = GUARD_MODULE.read_reservations(ledger)
        entries[0]["worktree_path"] = str(self.base / "removed")
        GUARD_MODULE.write_reservations(ledger, entries)
        self.assertEqual(GUARD_MODULE.reserved_plan_ids(self.repository, now=moment + 61), set())

    def test_an_expired_written_reservation_with_a_live_worktree_is_retained(self) -> None:
        """A written plan keeps its identifier while its holding worktree lives.

        The plan file exists but is not published yet, so releasing its number
        would let a later allocation hand the same one to another checkout.
        """

        moment = int(time.time())
        reserved = GUARD_MODULE.reserve_plan_id(
            self.repository, input_digest=self.digest("a"), now=moment, lease_seconds=60
        )
        GUARD_MODULE.mark_plan_id_written(
            self.repository, input_digest=self.digest("a"), plan_id=reserved["plan_id"]
        )
        self.assertEqual(GUARD_MODULE.reserved_plan_ids(self.repository, now=moment + 61), {7})

    def test_successor_reservations_are_claimed_atomically_before_writes(self) -> None:
        moment = int(time.time())
        reservations = [
            GUARD_MODULE.reserve_plan_id(
                self.repository,
                input_digest=self.digest(marker),
                lifecycle="active",
                slug=f"successor-{marker}",
                now=moment,
                lease_seconds=60,
            )
            for marker in ("a", "b")
        ]
        records = [
            {
                "id": reservation["plan_id"],
                "path": reservation["relative_path"],
                "input_digest": reservation["input_digest"],
            }
            for reservation in reservations
        ]
        GUARD_MODULE.claim_plan_id_reservations(
            self.repository,
            reservations=records,
            now=moment,
        )
        entries = GUARD_MODULE.read_reservations(
            GUARD_MODULE.reservation_ledger_path(self.repository)
        )
        self.assertTrue(all(entry["written"] for entry in entries))
        self.assertEqual(
            GUARD_MODULE.reserved_plan_ids(self.repository, now=moment + 61),
            {7, 8},
        )
        GUARD_MODULE.claim_plan_id_reservations(
            self.repository,
            reservations=records,
            now=moment + 61,
        )

    def test_expired_successor_claim_fails_without_partial_mutation(self) -> None:
        moment = int(time.time())
        reservations = [
            GUARD_MODULE.reserve_plan_id(
                self.repository,
                input_digest=self.digest(marker),
                lifecycle="active",
                slug=f"successor-{marker}",
                now=moment,
                lease_seconds=60,
            )
            for marker in ("a", "b")
        ]
        ledger = GUARD_MODULE.reservation_ledger_path(self.repository)
        entries = GUARD_MODULE.read_reservations(ledger)
        entries[0]["lease_expires_at"] = moment
        GUARD_MODULE.write_reservations(ledger, entries)
        records = [
            {
                "id": reservation["plan_id"],
                "path": reservation["relative_path"],
                "input_digest": reservation["input_digest"],
            }
            for reservation in reservations
        ]
        with self.assertRaises(GUARD_MODULE.WorktreeError):
            GUARD_MODULE.claim_plan_id_reservations(
                self.repository,
                reservations=records,
                now=moment + 1,
            )
        retained = GUARD_MODULE.read_reservations(ledger)
        self.assertEqual(len(retained), 2)
        self.assertTrue(all(not entry["written"] for entry in retained))

    def test_rolled_back_successor_claims_return_to_renewable_leases(self) -> None:
        moment = int(time.time())
        reservation = GUARD_MODULE.reserve_plan_id(
            self.repository,
            input_digest=self.digest("a"),
            lifecycle="active",
            slug="successor",
            now=moment,
            lease_seconds=60,
        )
        records = [
            {
                "id": reservation["plan_id"],
                "path": reservation["relative_path"],
                "input_digest": reservation["input_digest"],
            }
        ]
        GUARD_MODULE.claim_plan_id_reservations(
            self.repository,
            reservations=records,
            now=moment,
        )
        GUARD_MODULE.release_plan_id_reservations(
            self.repository,
            reservations=records,
            now=moment + 30,
        )
        entries = GUARD_MODULE.read_reservations(
            GUARD_MODULE.reservation_ledger_path(self.repository)
        )
        self.assertFalse(entries[0]["written"])
        self.assertEqual(
            entries[0]["lease_expires_at"],
            moment + 30 + GUARD_MODULE.RESERVATION_LEASE_SECONDS,
        )

    def test_an_expired_unwritten_reservation_is_released_in_a_live_worktree(self) -> None:
        """A reservation that never became a plan file expires with its lease.

        The pre-existing checkout is always registered, so retaining unwritten
        reservations by registration alone would let repeated read-only checks
        leak identifiers permanently and eventually fill the ledger.
        """

        moment = int(time.time())
        for marker in ("a", "b", "c"):
            GUARD_MODULE.reserve_plan_id(
                self.repository,
                input_digest=self.digest(marker),
                now=moment,
                lease_seconds=60,
            )
        self.assertEqual(
            GUARD_MODULE.reserved_plan_ids(self.repository, now=moment), {7, 8, 9}
        )
        self.assertEqual(
            GUARD_MODULE.reserved_plan_ids(self.repository, now=moment + 61), set()
        )

    def test_a_malformed_reservation_ledger_is_refused(self) -> None:
        ledger = GUARD_MODULE.reservation_ledger_path(self.repository)
        ledger.write_text('{"schema_version": 1, "reservations": [{"plan_id": "7"}]}', encoding="utf-8")
        with self.assertRaises(GUARD_MODULE.WorktreeError):
            GUARD_MODULE.read_reservations(ledger)

    def test_a_foreign_ledger_schema_is_refused(self) -> None:
        ledger = GUARD_MODULE.reservation_ledger_path(self.repository)
        ledger.write_text('{"schema_version": 99, "reservations": []}', encoding="utf-8")
        with self.assertRaises(GUARD_MODULE.WorktreeError):
            GUARD_MODULE.read_reservations(ledger)

    def test_a_malformed_input_digest_is_refused(self) -> None:
        with self.assertRaises(GUARD_MODULE.WorktreeError):
            GUARD_MODULE.reserve_plan_id(self.repository, input_digest="not-a-digest")

    def test_the_shared_lock_binds_to_the_common_git_directory(self) -> None:
        linked = self.linked_worktree("second")
        shared = GUARD_MODULE.shared_lifecycle_directory(self.repository)
        common = GUARD_MODULE.common_git_directory(self.repository)
        self.assertEqual(shared, GUARD_MODULE.shared_lifecycle_directory(linked))
        self.assertEqual(common, GUARD_MODULE.common_git_directory(linked))
        self.assertTrue(GUARD_MODULE.path_is_strict_descendant(shared, common))
        self.assertFalse(GUARD_MODULE.path_is_strict_descendant(shared, linked))
        tracked = git(self.repository, "ls-files", "--", str(shared), check=False)
        self.assertEqual(tracked.stdout.strip(), "")

    def test_a_lock_held_by_another_process_fails_within_the_bounded_wait(self) -> None:
        lock = GUARD_MODULE.shared_lifecycle_directory(self.repository) / GUARD_MODULE.PLAN_LOCK_NAME
        holder = subprocess.Popen(
            [
                sys.executable,
                "-c",
                "import fcntl,os,sys,time\n"
                "fd=os.open(sys.argv[1], os.O_RDWR|os.O_CREAT, 0o600)\n"
                "fcntl.flock(fd, fcntl.LOCK_EX)\n"
                "sys.stdout.write('held\\n'); sys.stdout.flush()\n"
                "time.sleep(30)\n",
                str(lock),
            ],
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            self.assertEqual(holder.stdout.readline().strip(), "held")
            started = time.monotonic()
            with self.assertRaises(GUARD_MODULE.WorktreeError) as caught:
                GUARD_MODULE.acquire_plan_lock(lock, wait_seconds=1)
            self.assertLess(time.monotonic() - started, 10)
            self.assertIn("stayed held", str(caught.exception))
        finally:
            holder.kill()
            holder.wait()
            holder.stdout.close()

    def test_the_shared_lock_nests_within_one_process(self) -> None:
        with GUARD_MODULE.plan_lifecycle_lock(self.repository):
            with GUARD_MODULE.plan_lifecycle_lock(self.repository):
                reservation = GUARD_MODULE.reserve_plan_id(
                    self.repository, input_digest=self.digest("a")
                )
        self.assertEqual(reservation["plan_id"], "007")
        self.assertEqual(GUARD_MODULE._HELD_PLAN_LOCKS, {})

    def test_an_unbound_checkout_allocates_against_its_own_committed_state(self) -> None:
        linked = self.linked_worktree("second")
        self.publish_plans("docs/plan/active/007-later.md")
        self.assertEqual(
            sorted(GUARD_MODULE.plan_ids_in_commit(linked, GUARD_MODULE.published_source_commit(linked))),
            [1, 2, 3, 4, 5, 6],
        )
        self.assertEqual(
            sorted(
                GUARD_MODULE.plan_ids_in_commit(
                    self.repository, GUARD_MODULE.published_source_commit(self.repository)
                )
            ),
            [1, 2, 3, 4, 5, 6, 7],
        )


def _installed_accepted_base_case(project: Path) -> None:
    script = project / ".project-agent-workflow/scripts/manage-task-worktrees.py"
    # Stage D-5R B5 follow-through round 6 (#136, Amendment 15): the
    # installed manager's guard requires the parallel group authority
    # beside the manager whenever the repository under test carries
    # group records, and the template no longer ships the authority
    # (it retired with the plan machinery). The suite's own layout
    # pairs the pinned era authority with the live manager and guard
    # for the same reason (Amendment 11), so stage the era authority
    # at the guard's sibling search location inside this disposable
    # project — its validation-command parser sibling is shipped by
    # the template in the same directory — and remove it again on
    # exit so the project returns to its rendered state.
    authority = project / ".project-agent-workflow/scripts/parallel-plan-state.py"
    staged = False
    if not authority.exists():
        shutil.copy2(ERA_FIXTURES / "managed/parallel-plan-state.py", authority)
        staged = True
    try:
        _run_installed_accepted_base_cases(script)
    finally:
        if staged:
            authority.unlink()


def _run_installed_accepted_base_cases(script: Path) -> None:
    cases = [
        TaskPublicationTest('test_accepted_base_renewal_never_widens_default_history'),
        TaskPublicationTest('test_accepted_base_supported_partial_and_unused_selectors'),
        TaskPublicationTest('test_accepted_base_ref_forms_and_changed_pin'),
        TaskPublicationTest('test_accepted_base_third_and_newer_parents_are_refused'),
        TaskPublicationTest('test_accepted_base_missing_bound_start_is_refused'),
        TaskPublicationTest('test_accepted_base_omitted_advanced_tip_is_refused'),
        TaskPublicationTest('test_accepted_base_pending_resume_survives_refusal'),
        TaskPublicationTest('test_accepted_base_replay_requires_exact_ref_and_commit'),
        TaskPublicationTest('test_accepted_base_journal_corruption_preserves_transaction'),
        TaskPublicationTest('test_accepted_base_historical_publication_payload_still_resumes'),
        TaskPublicationTest('test_accepted_base_ref_is_rechecked_before_source_publication'),
        TaskPublicationTest('test_accepted_base_retained_mode_stops_before_transition_loading'),
        TaskPublicationTest('test_accepted_base_fresh_create_and_retire_remain_closed'),
        TaskPublicationTest('test_accepted_base_schema_one_enrolment_remains_closed'),
        TaskPublicationTest("test_accepted_base_orphan_source_is_refused"),
        ParentDirectMemberHandoffTest("test_accepted_base_session_operations_remain_closed"),
    ]
    for case in cases:
        case.manager_script = script
    result = unittest.TextTestRunner(verbosity=1).run(unittest.TestSuite(cases))
    if not result.wasSuccessful():
        raise AssertionError("installed manager accepted-base scenarios failed")
