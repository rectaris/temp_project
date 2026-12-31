"""Accepted-bundle identity, recovery and fixed-import regression tests."""

from __future__ import annotations
from contextlib import chdir

import ctypes
import hashlib
import os
import json
import stat
import sys
from pathlib import Path, PurePosixPath
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from .support import ROOT, load_module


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


class SyntheticPhysicalView:
    """Model declared mount identities without borrowing the host mount layout.

    Host observations supply existence, types and inode equivalence only. Their
    device/inode pairs are interned within the independently declared fixture
    device, so separate host filesystems cannot create false inode aliases.
    """

    def __init__(self, real_class, rows, *, real=True, backing_device=None,
                 fold=False, missing=(), errors=(), equivalents=None, subvolumes=None,
                 devices=None, aliases=None):
        self.error_type = real_class.__init__.__globals__["AuthorityError"]
        self.rows, self.nodes, self.missing = rows, {}, set()
        self.real, self.fold = real, fold
        # Declared btrfs subvolume boundaries, keyed by filesystem coordinate
        # prefix. A coordinate not under any prefix belongs to the subvolume
        # its covering mount row declares.
        self.subvolumes = {str(key): value for key, value in (subvolumes or {}).items()}
        # Declared descriptor devices for non-btrfs coordinates, keyed by
        # filesystem coordinate prefix. A coordinate not under any prefix
        # reports its covering row's device. This models an overlay
        # non-directory reporting a base-layer device instead of the view's.
        self.devices = {str(key): tuple(value) for key, value in (devices or {}).items()}
        # Declared identity aliases: a coordinate interned under another
        # coordinate's identity, modeling one underlying file reached at
        # two coordinates (an overlay view path and its base-layer path).
        self.aliases = {str(key): str(value) for key, value in (aliases or {}).items()}
        if real and backing_device is None:
            raise ValueError("host-backed fixtures require an independent device")
        self.backing_device = backing_device
        self.absent, self.errors = {Path(p) for p in missing}, {Path(p) for p in errors}
        self.equivalents = equivalents or {}
        self.opened, self.inodes = [], {}
        for name in ["chain", "identity", "row", "mount_row", "verify_binding", "attachment", "shadowed_region",
                     "shadowed_regions", "mirrored_descendants", "identified_region",
                     "coordinate", "projected",
                     "layer_regions", "assert_projected_disjoint", "assert_regions_disjoint"]:
            setattr(self, name, getattr(real_class, name).__get__(self, type(self)) if name != "identity" else real_class.identity)

    def subvolume(self, node):
        # Synthetic fixtures do not model statx; btrfs binding evidence is
        # unavailable here unless a case declares it on the node itself.
        return node.get("subvolume")

    def canonical(self, path):
        parts = [self.equivalents.get(part, part.lower() if self.fold else part) for part in path.parts]
        return Path(*parts)

    def device_for(self, coordinate):
        best = None
        for prefix, device in self.devices.items():
            point = PurePosixPath(prefix)
            if coordinate == point or point in coordinate.parents:
                if best is None or len(point.parts) > len(best[0].parts):
                    best = (point, device)
        return best[1] if best is not None else None

    def subvolume_for(self, row, coordinate):
        best = None
        for prefix, subvolume in self.subvolumes.items():
            point = PurePosixPath(prefix)
            if coordinate == point or point in coordinate.parents:
                if best is None or len(point.parts) > len(best[0].parts):
                    best = (point, subvolume)
        if best is not None:
            return best[1], coordinate.relative_to(best[0])
        return row["subvolid"], coordinate.relative_to(row["root"])

    def node(self, path):
        from types import SimpleNamespace
        if path in self.nodes:
            return self.nodes[path]
        if path in self.errors:
            raise PermissionError("synthetic inaccessible required suffix")
        if path in self.absent:
            raise FileNotFoundError("synthetic exact missing leaf")
        if path != Path("/"):
            parent = self.node(path.parent)
            if not stat.S_ISDIR(parent["info"].st_mode):
                raise self.error_type("synthetic nondirectory path parent")
        self.opened.append(path)
        canonical = self.canonical(path)
        candidates = [row for row in self.rows if canonical == self.canonical(row["point"])
                      or self.canonical(row["point"]) in canonical.parents]
        if not candidates:
            raise OSError("synthetic missing mount view")
        row = max(candidates, key=lambda r: (len(r["point"].parts), int(r["id"])))
        coordinate = self.canonical(row["root"] / canonical.relative_to(self.canonical(row["point"]))) if row["root"] is not None else Path("/opaque") / row["id"]
        device = os.makedev(*row["device"])
        subvolume = None
        kind = stat.S_IFDIR
        if row["filesystem"] == "nsfs" or path.name.endswith(".txt"):
            kind = stat.S_IFREG
        if self.real and row["root"] is not None:
            info = coordinate.stat(follow_symlinks=False)
            device = self.backing_device
            inode = self.inodes.setdefault(
                ("host", info.st_dev, info.st_ino), len(self.inodes) + 1)
            kind = stat.S_IFMT(info.st_mode)
            if kind == stat.S_IFLNK:
                raise self.error_type("synthetic symlink path")
        else:
            if row["filesystem"] == "btrfs":
                subvolume, relative = self.subvolume_for(row, coordinate)
                inode = self.inodes.setdefault(
                    (row["device"], subvolume, str(relative)), len(self.inodes) + 1)
                device = os.makedev(240, subvolume)
            else:
                declared = self.device_for(coordinate)
                if declared is not None:
                    device = os.makedev(*declared)
                inode = self.inodes.setdefault(
                    (device, self.aliases.get(str(coordinate), str(coordinate))),
                    len(self.inodes) + 1)
        node = {"fd": -1, "info": SimpleNamespace(st_dev=device, st_ino=inode, st_mode=kind | 0o700),
                "mount_id": row["id"], "path": path}
        if row["filesystem"] == "btrfs":
            node["subvolume"] = subvolume
            node["unit"] = row["device"]
        self.nodes[path] = node
        return node

    def __enter__(self):
        return self

    def __exit__(self, *args):
        # This model pins immutable fixture identities. Separate tests exercise
        # the real descriptor recheck and FD cleanup against changed metadata.
        return False


class ParentAuthorityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module(ROOT / "scripts/project_workflow/parent_authority.py", "authority_test")

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="parent-authority-test-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "dev")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("remote", "add", "origin", "https://example.invalid/project.git")
        (self.repo / "scripts").mkdir()
        (self.repo / "scripts/control.py").write_text("import helper\nprint(helper.MARKER)\n")
        (self.repo / "scripts/helper.py").write_text("MARKER = 'accepted'\n")
        (self.repo / "policy.txt").write_text("fixed policy\n")
        self.git("add", ".")
        self.git("commit", "-qm", "accepted")
        self.commit = self.git("rev-parse", "HEAD")
        self.bundle = self.base / "bundle"
        self.real_view = self.module.PhysicalView
        def view(rows):
            if any(row.get("source") == "fixture" for row in rows):
                result = SyntheticPhysicalView(
                    self.real_view, rows, backing_device=self.base.stat().st_dev)
                result.error_type = self.module.AuthorityError
                return result
            return self.real_view(rows)
        patcher = patch.object(self.module, "PhysicalView", side_effect=view)
        patcher.start()
        self.addCleanup(patcher.stop)

    def git(self, *args: str) -> str:
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.DEVNULL).decode().strip()

    def materialize(self, *, operation: str = "fixture-1", commit: str | None = None) -> dict:
        return self.module.materialize(self.repo, self.bundle, commit or self.commit, "refs/heads/dev", operation)

    def verify(self, result: dict, *, repo: Path | None = None) -> dict:
        return self.module.verify_bundle(repo or self.repo, self.bundle, self.commit, "refs/heads/dev", result["manifest_digest"])

    def test_root_generated_modules_and_commands_are_identical(self) -> None:
        # Distribution freeze (Issue #288): the generated library module is
        # pinned to the v1.12.0 distribution baseline instead of matching the
        # root module byte for byte. The digest below is the same value
        # pinned in FROZEN_DISTRIBUTION_FILES in
        # scripts/check-copier-template.py; the two are updated together by
        # the freeze-baseline update procedure. The generated CLI below keeps
        # its byte identity with the root CLI.
        self.assertEqual(
            hashlib.sha256((ROOT / "template/.project-agent-workflow/scripts/parent_authority.py").read_bytes()).hexdigest(),
            "9eb45dcc40c802fc4298f458227ab9f3dbab740b13ba9aabff064e2395bd3d72",
        )
        self.assertEqual((ROOT / "scripts/parent-authority.py").read_bytes(), (ROOT / "template/.project-agent-workflow/scripts/parent-authority.py").read_bytes())
        for path in [ROOT / "scripts/parent-authority.py", ROOT / "template/.project-agent-workflow/scripts/parent-authority.py"]:
            process = subprocess.run(["python3", "-I", "-S", str(path), "--help"], capture_output=True, text=True, timeout=10)
            self.assertEqual(process.returncode, 0, process.stderr)

    def test_exact_full_tree_and_idempotent_recovery(self) -> None:
        result = self.materialize()
        manifest = self.verify(result)
        self.assertEqual({entry["path"] for entry in manifest["inventory"]}, {"policy.txt", "scripts/control.py", "scripts/helper.py"})
        self.assertFalse(result["member_write_admitted"])
        self.assertEqual(self.materialize(), result)
        self.assertEqual((self.bundle / "tree/policy.txt").read_text(), "fixed policy\n")

    def test_relative_repository_query_selects_the_same_commit(self) -> None:
        runtime = self.module._local_processes()
        with chdir(self.base):
            result = runtime.immutable_git_capture(Path("repo"), "rev-parse", "HEAD")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.decode().strip(), self.commit)

    def test_unsupported_git_capability_never_falls_back_to_an_unprotected_query(self) -> None:
        runtime = self.module._local_processes()
        executable = self.base / "older-git"
        marker = self.base / "unprotected-query-started"
        executable.write_text(
            f"#!{sys.executable}\nimport sys\nfrom pathlib import Path\n"
            "if '--no-lazy-fetch' in sys.argv:\n    sys.exit(129)\n"
            f"Path({str(marker)!r}).write_text('unprotected')\n")
        executable.chmod(0o700)
        with patch.object(runtime.shutil, "which", return_value=str(executable)):
            with self.assertRaises(runtime.GitCapabilityError):
                runtime.immutable_git_capture(self.repo, "rev-parse", "--git-dir")
        self.assertFalse(marker.exists())

    def test_capability_probe_shares_the_original_query_deadline(self) -> None:
        runtime = self.module._local_processes()
        executable = self.base / "slow-git"
        query_finished = self.base / "initial-query-finished"
        probe_started = self.base / "capability-probe-started"
        overrun = self.base / "probe-exceeded-original-deadline"
        executable.write_text(
            f"#!{sys.executable}\nimport sys,time\nfrom pathlib import Path\n"
            "if '--version' in sys.argv:\n"
            f"    Path({str(probe_started)!r}).touch()\n"
            "    time.sleep(1.5)\n"
            f"    Path({str(overrun)!r}).touch()\n"
            "    sys.exit(0)\n"
            "time.sleep(1)\n"
            f"Path({str(query_finished)!r}).touch()\n"
            "sys.exit(129)\n")
        executable.chmod(0o700)
        with patch.object(runtime.shutil, "which", return_value=str(executable)):
            with self.assertRaises(runtime.CommandError):
                runtime.immutable_git_capture(self.repo, "fixture-refusal", timeout=2)
        self.assertTrue(query_finished.exists())
        self.assertTrue(probe_started.exists())
        self.assertFalse(overrun.exists())

    def test_capable_git_keeps_malformed_query_status(self) -> None:
        runtime = self.module._local_processes()
        result = runtime.immutable_git_capture(self.repo, "--offline-fixture-invalid-option")
        self.assertEqual(result.returncode, 129)

    def test_immutable_inventory_ignores_replacements_and_unrelated_worktree_executors(self) -> None:
        original = self.git("rev-parse", f"{self.commit}:policy.txt")
        replacement = self.base / "replacement"
        replacement.write_text("not the accepted policy\n")
        replaced = self.git("hash-object", "-w", str(replacement))
        self.git("replace", original, replaced)
        marker = self.base / "worktree-executor-started"
        executor = self.base / "worktree-executor"
        executor.write_text(f"#!/bin/sh\nprintf started > '{marker}'\nexit 23\n")
        executor.chmod(0o700)
        for setting in ("core.fsmonitor", "filter.offline.clean", "filter.offline.process",
                        "diff.offline.textconv", "diff.external"):
            self.git("config", setting, str(executor))
        (self.repo / ".gitattributes").write_text("* filter=offline diff=offline\n")
        inventory = self.module.accepted_inventory(self.repo, self.commit, "refs/heads/dev")
        policy = next(entry for entry in inventory if entry["path"] == "policy.txt")
        self.assertEqual(policy["sha256"], self.module.digest(b"fixed policy\n"))
        self.assertFalse(marker.exists())
        with self.assertRaises(self.module.AuthorityError):
            self.module.git(self.repo, "cat-file", "blob", "0" * 40)

    def test_unaccepted_candidate_and_dirty_product_do_not_supply_authority(self) -> None:
        self.git("switch", "-qc", "candidate")
        (self.repo / "scripts/helper.py").write_text("MARKER = 'candidate'\n")
        self.git("commit", "-qam", "unaccepted")
        candidate = self.git("rev-parse", "HEAD")
        with self.assertRaises(self.module.AuthorityError):
            self.materialize(commit=candidate)
        self.assertFalse(self.bundle.exists())
        result = self.materialize()
        self.verify(result)
        self.assertIn("accepted", (self.bundle / "tree/scripts/helper.py").read_text())

    def test_wrong_repository_and_parent_manifest_pin_refuse(self) -> None:
        result = self.materialize()
        self.git("remote", "set-url", "origin", "https://example.invalid/foreign.git")
        with self.assertRaises(self.module.AuthorityError):
            self.verify(result)
        self.git("remote", "set-url", "origin", "https://example.invalid/project.git")
        with self.assertRaises(self.module.AuthorityError):
            self.verify({"manifest_digest": "sha256:" + "0" * 64})

    def test_foreign_destination_and_different_operation_remain_retained(self) -> None:
        self.bundle.mkdir()
        sentinel = self.bundle / "foreign"
        sentinel.write_bytes(b"retain me")
        with self.assertRaises(self.module.AuthorityError):
            self.materialize()
        self.assertEqual(sentinel.read_bytes(), b"retain me")
        sentinel.unlink()
        self.bundle.rmdir()
        result = self.materialize()
        before = (self.bundle / "manifest.json").read_bytes()
        with self.assertRaises(self.module.AuthorityError):
            self.materialize(operation="fixture-2")
        self.assertEqual((self.bundle / "manifest.json").read_bytes(), before)
        self.verify(result)

    def test_blob_mode_missing_and_extra_inventory_refuse(self) -> None:
        result = self.materialize()
        path = self.bundle / "tree/policy.txt"
        path.chmod(0o600)
        with self.assertRaises(self.module.AuthorityError):
            self.verify(result)
        path.write_text("changed\n")
        path.chmod(0o400)
        with self.assertRaises(self.module.AuthorityError):
            self.verify(result)
        path.chmod(0o600)
        path.write_text("fixed policy\n")
        path.unlink()
        with self.assertRaises(self.module.AuthorityError):
            self.verify(result)
        path.write_text("fixed policy\n")
        path.chmod(0o400)
        (self.bundle / "tree/unclassified").write_text("extra")
        with self.assertRaises(self.module.AuthorityError):
            self.verify(result)

    def test_symlink_hardlink_and_nonregular_manifest_refuse(self) -> None:
        result = self.materialize()
        manifest = self.bundle / "manifest.json"
        os.link(manifest, self.base / "alias")
        with self.assertRaises(self.module.AuthorityError):
            self.verify(result)
        (self.base / "alias").unlink()
        content = manifest.read_bytes()
        manifest.unlink()
        manifest.symlink_to(self.base / "saved")
        (self.base / "saved").write_bytes(content)
        with self.assertRaises(self.module.AuthorityError):
            self.verify(result)
        manifest.unlink()
        manifest.mkdir()
        with self.assertRaises(self.module.AuthorityError):
            self.verify(result)

    def test_tracked_symlink_and_gitlink_are_not_materialized(self) -> None:
        (self.repo / "scripts/link.py").symlink_to("helper.py")
        self.git("add", ".")
        self.git("commit", "-qm", "link")
        commit = self.git("rev-parse", "HEAD")
        with self.assertRaises(self.module.AuthorityError):
            self.materialize(commit=commit)
        self.assertFalse(self.bundle.exists())
        self.git("rm", "scripts/link.py")
        self.git("update-index", "--add", "--cacheinfo", f"160000,{self.commit},submodule")
        self.git("commit", "-qm", "gitlink")
        with self.assertRaises(self.module.AuthorityError):
            self.materialize(commit=self.git("rev-parse", "HEAD"))

    def test_bundle_cannot_be_inside_worktree_or_symlink_parent(self) -> None:
        self.bundle = self.repo / "bundle"
        with self.assertRaises(self.module.AuthorityError):
            self.materialize()
        alias = self.base / "alias"
        alias.symlink_to(self.base, target_is_directory=True)
        self.bundle = alias / "bundle"
        with self.assertRaises(self.module.AuthorityError):
            self.materialize()

    def test_atomic_rename_interruption_recovers_same_operation_only(self) -> None:
        with patch.object(self.module.os, "rename", side_effect=OSError("fixture interruption")):
            with self.assertRaises(OSError):
                self.materialize()
        self.assertFalse(self.bundle.exists())
        result = self.materialize()
        self.verify(result)
        self.assertTrue((self.base / ".bundle.authority-intent.json").exists())

    def test_missing_bound_lock_is_not_recreated_during_recovery(self) -> None:
        self.materialize()
        lock_path = self.base / ".bundle.authority-lock"
        intent_path = self.base / ".bundle.authority-intent.json"
        manifest = self.bundle / "manifest.json"
        before = (intent_path.read_bytes(), manifest.read_bytes())
        with lock_path.open("rb") as held:
            self.module.fcntl.flock(held.fileno(), self.module.fcntl.LOCK_EX)
            lock_path.unlink()
            with self.assertRaises(self.module.AuthorityError):
                self.materialize()
            self.assertFalse(lock_path.exists())
            self.assertEqual((intent_path.read_bytes(), manifest.read_bytes()), before)

    def test_substituted_bound_lock_cannot_split_recovery_exclusion(self) -> None:
        self.materialize()
        lock_path = self.base / ".bundle.authority-lock"
        retained = self.base / "retained-original-lock"
        intent_path = self.base / ".bundle.authority-intent.json"
        manifest = self.bundle / "manifest.json"
        before = (intent_path.read_bytes(), manifest.read_bytes())
        with lock_path.open("rb") as held:
            self.module.fcntl.flock(held.fileno(), self.module.fcntl.LOCK_EX)
            lock_path.rename(retained)
            self.module.write_new(lock_path, b"")
            replacement_identity = (lock_path.stat().st_dev, lock_path.stat().st_ino)
            with self.assertRaises(self.module.AuthorityError):
                self.materialize()
            self.assertEqual((lock_path.stat().st_dev, lock_path.stat().st_ino), replacement_identity)
            self.assertEqual((retained.stat().st_dev, retained.stat().st_ino),
                             (os.fstat(held.fileno()).st_dev, os.fstat(held.fileno()).st_ino))
            self.assertEqual((intent_path.read_bytes(), manifest.read_bytes()), before)

    def test_unbound_lock_and_orphaned_next_are_retained_without_new_operation_state(self) -> None:
        for orphaned_next in (False, True):
            with self.subTest(orphaned_next=orphaned_next):
                self.bundle = self.base / ("unbound-" + str(orphaned_next))
                prefix = "." + self.bundle.name + ".authority"
                lock_path = self.base / (prefix + "-lock")
                intent_path = self.base / (prefix + "-intent.json")
                next_path = intent_path.with_name(intent_path.name + ".next")
                self.module.write_new(lock_path, b"retained unbound lock")
                if orphaned_next:
                    self.module.write_new(next_path, b"retained unknown next record")
                with lock_path.open("rb") as held:
                    before = (os.fstat(held.fileno()).st_dev, os.fstat(held.fileno()).st_ino)
                    with self.assertRaises((self.module.AuthorityError, OSError)):
                        self.materialize(operation="different-request")
                    self.assertFalse(intent_path.exists())
                    self.assertFalse((self.base / (prefix + "-stage")).exists())
                    self.assertFalse(self.bundle.exists())
                    self.assertEqual((lock_path.stat().st_dev, lock_path.stat().st_ino), before)
                    self.assertEqual(lock_path.read_bytes(), b"retained unbound lock")
                    if orphaned_next:
                        self.assertEqual(next_path.read_bytes(), b"retained unknown next record")

    def test_bound_intent_with_orphaned_next_cannot_create_a_stage(self) -> None:
        with patch.object(self.module.Path, "mkdir", side_effect=OSError("stage creation interruption")):
            with self.assertRaises(OSError):
                self.materialize()
        intent_path = self.base / ".bundle.authority-intent.json"
        next_path = intent_path.with_name(intent_path.name + ".next")
        before = intent_path.read_bytes()
        self.module.write_new(next_path, b"retained interrupted intent update")
        with self.assertRaises((self.module.AuthorityError, OSError)):
            self.materialize()
        self.assertFalse((self.base / ".bundle.authority-stage").exists())
        self.assertFalse(self.bundle.exists())
        self.assertEqual(intent_path.read_bytes(), before)
        self.assertEqual(next_path.read_bytes(), b"retained interrupted intent update")

    def test_corrupted_staging_is_never_repaired_or_deleted(self) -> None:
        with patch.object(self.module.os, "rename", side_effect=OSError("fixture interruption")):
            with self.assertRaises(OSError):
                self.materialize()
        retained = self.base / ".bundle.authority-stage/tree/policy.txt"
        retained.chmod(0o600)
        retained.write_bytes(b"retain corrupt evidence")
        with self.assertRaises(self.module.AuthorityError):
            self.materialize()
        self.assertEqual(retained.read_bytes(), b"retain corrupt evidence")
        self.assertFalse(self.bundle.exists())

    def test_completed_stage_missing_inventory_is_retained_without_repair(self) -> None:
        for missing in ("blob", "tree"):
            with self.subTest(missing=missing):
                self.bundle = self.base / ("completed-" + missing)
                with patch.object(self.module.os, "rename", side_effect=OSError("fixture interruption")):
                    with self.assertRaises(OSError):
                        self.materialize()
                stage = self.base / ("." + self.bundle.name + ".authority-stage")
                manifest = stage / "manifest.json"
                original_manifest = manifest.read_bytes()
                original_identity = (stage.stat().st_dev, stage.stat().st_ino)
                absent = stage / "tree/policy.txt" if missing == "blob" else stage / "tree"
                if missing == "blob":
                    absent.unlink()
                else:
                    self.module.shutil.rmtree(absent)
                with self.assertRaises(self.module.AuthorityError):
                    self.materialize()
                self.assertFalse(absent.exists())
                self.assertFalse(self.bundle.exists())
                self.assertEqual(manifest.read_bytes(), original_manifest)
                self.assertEqual((stage.stat().st_dev, stage.stat().st_ino), original_identity)

    def test_fixed_import_contract_ignores_candidate_and_python_environment(self) -> None:
        result = self.materialize()
        contract = self.module.launch_contract(self.repo, self.bundle, self.commit, "refs/heads/dev", result["manifest_digest"], "scripts/control.py", [])
        candidate = self.base / "candidate"
        candidate.mkdir()
        (candidate / "helper.py").write_text("MARKER = 'poisoned'\n")
        env = {**contract["environment"], "PYTHONPATH": str(candidate), "PYTHONHOME": str(candidate)}
        process = subprocess.run(contract["argv"], cwd=candidate, env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stdout, "accepted\n")
        self.verify(result)
        self.assertFalse(any(self.bundle.rglob("__pycache__")))
        self.assertEqual(contract["cwd"], str(self.bundle / "tree"))
        self.assertFalse(contract["execution_authorized"])
        self.assertFalse(contract["member_write_admitted"])
        self.assertIn("verified member-excluded native entrypoint", contract["blocking_requirements"])
        with self.assertRaises(self.module.AuthorityError):
            self.module.launch_contract(self.repo, self.bundle, self.commit, "refs/heads/dev", result["manifest_digest"], "../candidate/helper.py", [])

    def test_arguments_are_fixed_inventory_paths_and_cwd_is_bound(self) -> None:
        result = self.materialize()
        def contract(arguments):
            return self.module.launch_contract(self.repo, self.bundle, self.commit, "refs/heads/dev", result["manifest_digest"], "scripts/control.py", arguments)
        value = contract(["policy.txt"])
        self.assertEqual(value["argv"][-1], str(self.bundle / "tree/policy.txt"))
        self.assertEqual(value["cwd"], str(self.bundle / "tree"))
        for arguments in [[str(self.repo / "policy.txt")], ["../policy.txt"], ["--config", "policy.txt"], ["--config=policy.txt"], ["missing.json"], ["."]]:
            with self.subTest(arguments=arguments):
                with self.assertRaises(self.module.AuthorityError):
                    contract(arguments)

    def test_worktree_quoted_paths_are_not_external_destinations(self) -> None:
        for name in ["日本語", "quoted\"name", "line\nname"]:
            with self.subTest(name=name):
                worktree = self.base / name
                self.git("worktree", "add", "--detach", str(worktree), self.commit)
                with self.assertRaises(self.module.AuthorityError):
                    self.module.external_destination(self.repo, worktree / "bundle")
        self.assertEqual(self.module.external_destination(self.repo, self.base / "outside"), self.base / "outside")

    def test_review_evidence_destination_uses_write_authority_level(self) -> None:
        # A destination inside a repository worktree is refused.
        with self.assertRaises(self.module.AuthorityError):
            self.module.review_evidence_destination(self.repo, self.repo / "evidence")
        # A destination whose parent directory is group- or world-accessible
        # is refused by the owned directory conditions.
        open_parent = self.base / "open-parent"
        open_parent.mkdir()
        open_parent.chmod(0o755)
        with self.assertRaises(self.module.AuthorityError):
            self.module.review_evidence_destination(self.repo, open_parent / "evidence")
        # The mount table is not consulted: even a view that cannot be read
        # does not change the decision for an outside destination.
        with patch.object(self.module, "mount_view", side_effect=self.module.AuthorityError("view unavailable")):
            self.assertEqual(
                self.module.review_evidence_destination(self.repo, self.base / "evidence"),
                self.base / "evidence")

    def test_manifest_is_parsed_from_the_exact_pinned_read(self) -> None:
        result = self.materialize()
        manifest = self.bundle / "manifest.json"
        original = self.module.read_owned
        reads = []
        def read(path, **kwargs):
            data = original(path, **kwargs)
            if path == manifest:
                reads.append(data)
                if len(reads) > 1:
                    return data.replace(b'"fixture-1"', b'"unverified-change"')
            return data
        with patch.object(self.module, "read_owned", side_effect=read):
            verified = self.verify(result)
        self.assertEqual(len(reads), 1)
        self.assertEqual(verified["operation_id"], "fixture-1")
        for raw in [b'{"a":1,"a":2}', b'[]', b'invalid']:
            with self.subTest(raw=raw):
                with self.assertRaises(self.module.AuthorityError):
                    self.module.parse_record(raw)

    def test_missing_host_capability_and_runtime_drift_refuse(self) -> None:
        result = self.materialize()
        with patch.object(self.module, "runtime_inventory", return_value={"changed": True}):
            with self.assertRaises(self.module.AuthorityError):
                self.verify(result)
        self.assertFalse(self.verify(result)["runtime"]["native_entrypoint_verified"])

    def test_serial_upgrade_preserves_old_bundle_and_run_identity(self) -> None:
        old = self.materialize()
        old_bytes = (self.bundle / "manifest.json").read_bytes()
        old_bundle = self.bundle
        (self.repo / "policy.txt").write_text("new accepted policy\n")
        self.git("commit", "-qam", "serial accepted update")
        self.bundle = self.base / "bundle-new"
        new = self.materialize(operation="upgrade-1", commit=self.git("rev-parse", "HEAD"))
        self.assertNotEqual(new["manifest_digest"], old["manifest_digest"])
        self.assertEqual((old_bundle / "manifest.json").read_bytes(), old_bytes)
        self.module.verify_bundle(self.repo, old_bundle, self.commit, "refs/heads/dev", old["manifest_digest"])

    def test_all_wrapper_entries_ignore_startup_path_and_sibling_poison(self) -> None:
        poison = self.base / "poison"
        poison.mkdir()
        sentinel = self.base / "poison-executed"
        payload = f"open({str(sentinel)!r}, 'w').write('poison')\nraise RuntimeError('poison')\n"
        (poison / "sitecustomize.py").write_text(payload)
        (poison / "usercustomize.py").write_text(payload)
        (poison / "python3").write_text("#!/bin/sh\necho poison > " + str(sentinel) + "\nexit 91\n")
        (poison / "python3").chmod(0o700)
        env = {**os.environ, "PATH": str(poison), "PYTHONPATH": str(poison), "PYTHONHOME": str(poison)}
        for relative in ["scripts/parent-authority.py", "template/.project-agent-workflow/scripts/parent-authority.py"]:
            with self.subTest(entry=relative):
                directory = self.base / ("root-entry" if relative.startswith("scripts/") else "generated-entry")
                directory.mkdir()
                wrapper = directory / "parent-authority.py"
                wrapper.write_bytes((ROOT / relative).read_bytes())
                wrapper.chmod(0o700)
                (directory / "parent_authority.py").write_text("def main():\n    import sys\n    print(sys.flags.isolated, sys.flags.no_site, sys.flags.dont_write_bytecode)\n    return 0\n")
                (directory / "pathlib.py").write_text(payload)
                (directory / "importlib.py").write_text(payload)
                for command in [[str(wrapper)], ["/bin/sh", str(wrapper)]]:
                    process = subprocess.run(command, cwd=poison, env=env, capture_output=True, text=True, timeout=10)
                    self.assertEqual(process.returncode, 0, process.stderr)
                    self.assertEqual(process.stdout.strip(), "1 1 1")
                    self.assertFalse(sentinel.exists())
        for relative in ["scripts/parent-authority.py", "template/.project-agent-workflow/scripts/parent-authority.py"]:
            process = subprocess.run([str(ROOT / relative), "--help"], cwd=poison, env=env, capture_output=True, text=True, timeout=10)
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertFalse(sentinel.exists())

    def test_physical_worktree_aliases_refuse_every_bundle_entry(self) -> None:
        result = self.materialize()
        # Case-insensitive/bind-alias identity is emulated on this Linux fixture.
        # Path.samefile performs the production inode/device comparison.
        original = Path.samefile
        def samefile(path, other):
            if path == self.base and other == self.repo:
                return True
            return original(path, other)
        with patch.object(Path, "samefile", samefile):
            for operation in [
                lambda: self.module.materialize(self.repo, self.base / "alias-bundle", self.commit, "refs/heads/dev", "alias"),
                lambda: self.verify(result),
                lambda: self.module.launch_contract(self.repo, self.bundle, self.commit, "refs/heads/dev", result["manifest_digest"], "scripts/control.py", []),
            ]:
                with self.subTest(operation=operation):
                    with self.assertRaises(self.module.AuthorityError):
                        operation()
        self.verify(result)

    def test_nonregular_inputs_refuse_without_waiting_in_all_roles(self) -> None:
        # Each subprocess timeout detects the historical FIFO-open hang.
        result = self.materialize()
        paths = [self.bundle / "manifest.json", self.bundle / "tree/policy.txt",
                 self.base / ".bundle.authority-intent.json", self.base / ".bundle.authority-lock"]
        source = ROOT / "scripts/project_workflow/parent_authority.py"
        for path in paths:
            content, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
            for kind in ["fifo", "directory", "symlink", "hardlink"]:
                with self.subTest(role=path.name, kind=kind):
                    path.unlink()
                    saved = self.base / "saved-input"
                    saved.write_bytes(content)
                    saved.chmod(mode)
                    if kind == "fifo":
                        os.mkfifo(path, mode)
                    elif kind == "directory":
                        path.mkdir()
                    elif kind == "symlink":
                        path.symlink_to(saved)
                    else:
                        os.link(saved, path)
                    command = [sys.executable, "-I", "-S", "-B", "-c",
                               "import importlib.util;from pathlib import Path;"
                               "s=importlib.util.spec_from_file_location('authority'," + repr(str(source)) + ");"
                               "m=importlib.util.module_from_spec(s);s.loader.exec_module(m);"
                               "m.materialize(Path(" + repr(str(self.repo)) + "),Path(" + repr(str(self.bundle))
                               + ")," + repr(self.commit) + ",'refs/heads/dev','fixture-1')"]
                    process = subprocess.run(command, capture_output=True, timeout=3)
                    self.assertNotEqual(process.returncode, 0)
                    self.assertTrue(path.is_symlink() or path.exists())
                    self.assertEqual(saved.read_bytes(), content)
                    if kind == "directory":
                        path.rmdir()
                    else:
                        path.unlink()
                    saved.unlink()
                    path.write_bytes(content)
                    path.chmod(mode)
        self.verify(result)

    def test_owned_reader_bounds_metadata_parent_walk_and_fd_release(self) -> None:
        path = self.base / "owned"
        path.write_bytes(b"fixture")
        path.chmod(0o600)
        before = len(list(Path("/proc/self/fd").iterdir()))
        for _ in range(10):
            with self.assertRaises(self.module.AuthorityError):
                self.module.read_owned(path, limit=2)
        self.assertEqual(len(list(Path("/proc/self/fd").iterdir())), before)
        path.chmod(0o622)
        with self.assertRaises(self.module.AuthorityError):
            self.module.read_owned(path)
        path.chmod(0o600)
        original_read = os.read
        def change(fd, size):
            data = original_read(fd, size)
            if data:
                path.write_bytes(b"changed")
            return data
        with patch.object(self.module.os, "read", side_effect=change):
            with self.assertRaises(self.module.AuthorityError):
                self.module.read_owned(path)
        directory = self.base / "parent"
        directory.mkdir()
        (directory / "leaf").write_bytes(b"original")
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "leaf").write_bytes(b"foreign")
        original_open = os.open
        def switch(name, flags, *args, **kwargs):
            if name == "parent" and kwargs.get("dir_fd") is not None and directory.is_dir():
                directory.rename(self.base / "retained-parent")
                directory.symlink_to(outside, target_is_directory=True)
            return original_open(name, flags, *args, **kwargs)
        with patch.object(self.module.os, "open", side_effect=switch):
            with self.assertRaises(OSError):
                self.module.read_owned(directory / "leaf")
        self.assertEqual((outside / "leaf").read_bytes(), b"foreign")
        self.assertEqual(len(list(Path("/proc/self/fd").iterdir())), before)

    def test_subdirectory_and_nested_bind_views_refuse_all_entries(self) -> None:
        result = self.materialize()
        device = f"{os.major(self.base.stat().st_dev)}:{os.minor(self.base.stat().st_dev)}"
        # Synthetic existing kernel mappings; no actual host mount is created.
        root = f"1 0 {device} / / rw - ext4 fixture rw\n"
        for target in [self.repo / "scripts", self.repo / "scripts/nested"]:
            raw = (root + f"2 1 {device} {target} {self.base} rw - ext4 fixture rw\n").encode()
            rows = self.module.parse_mount_view(raw)
            with patch.object(self.module, "mount_view", return_value=rows):
                for entry in [lambda: self.materialize(), lambda: self.verify(result),
                              lambda: self.module.launch_contract(self.repo, self.bundle, self.commit,
                              "refs/heads/dev", result["manifest_digest"], "scripts/control.py", [])]:
                    with self.subTest(target=target, entry=entry):
                        with self.assertRaises(self.module.AuthorityError):
                            entry()
        self.verify(result)

    def test_host_inode_collisions_preserve_synthetic_alias_decisions(self) -> None:
        from types import SimpleNamespace
        rows = self.module.parse_mount_view(b"1 0 0:42 / / rw - ext4 fixture rw\n")
        for alias in (False, True):
            observations = {
                Path("/"): SimpleNamespace(st_dev=1, st_ino=7, st_mode=stat.S_IFDIR),
                Path("/work"): SimpleNamespace(st_dev=2, st_ino=7, st_mode=stat.S_IFDIR),
                Path("/authority"): SimpleNamespace(
                    st_dev=2, st_ino=7 if alias else 8, st_mode=stat.S_IFDIR),
            }
            factory = lambda snapshot: SyntheticPhysicalView(
                self.real_view, snapshot, backing_device=os.makedev(0, 42))
            with self.subTest(alias=alias), \
                    patch.object(Path, "stat", lambda path, **kwargs: observations[path]), \
                    patch.object(self.module, "PhysicalView", side_effect=factory), \
                    patch.object(self.module, "mount_view", return_value=rows):
                if alias:
                    with self.assertRaises(self.module.AuthorityError):
                        self.module.reject_mount_alias(Path("/work"), Path("/authority"), rows)
                else:
                    self.module.reject_mount_alias(Path("/work"), Path("/authority"), rows)

    def test_mount_parser_and_physical_projection_fail_closed(self) -> None:
        device = f"{os.major(self.base.stat().st_dev)}:{os.minor(self.base.stat().st_dev)}"
        root = f"1 0 {device} / / rw - ext4 fixture rw\n"
        bad = [b"", b"malformed", (root + root).encode(),
               root.replace("ext4", "unknownfs").encode(),
               root.replace(device, "0:99999").encode(),
               (root + f"2 1 {device} / {self.base} rw - ext4 fixture rw\n"
                + f"3 1 {device} / {self.base} rw - ext4 fixture rw\n").encode(),
               (root + f"2 1 {device} /wrong {self.base} rw - ext4 fixture rw\n").encode(),
               root.replace(" / / ", " / /bad\\999 ").encode()]
        for raw in bad:
            with self.subTest(raw=raw):
                with self.assertRaises((self.module.AuthorityError, OSError)):
                    rows = self.module.parse_mount_view(raw)
                    with patch.object(self.module, "mount_view", return_value=rows):
                        self.module.external_destination(self.repo, self.bundle)
        rows = self.module.parse_mount_view(root.encode())
        with patch.object(self.module, "mount_view", return_value=rows):
            self.assertEqual(self.module.external_destination(self.repo, self.bundle), self.bundle)
        escaped = self.module.parse_mount_view(
            (root + f"2 1 {device} /root\\040name /point\\134name rw - ext4 fixture rw\n").encode())
        self.assertEqual(str(escaped[1]["root"]), "/root name")
        self.assertEqual(str(escaped[1]["point"]), "/point\\name")
        with patch.object(self.module.sys, "platform", "unsupported"):
            with self.assertRaises(self.module.AuthorityError):
                self.module.mount_view()

    def test_unrelated_nsfs_namespace_root_is_retained_without_projection(self) -> None:
        device = f"{os.major(self.base.stat().st_dev)}:{os.minor(self.base.stat().st_dev)}"
        # N01-N10: real classes, child selectors and a future opaque class.
        names = ["mnt", "cgroup", "ipc", "net", "pid", "time", "user", "uts",
                 "pid_for_children", "time_for_children", "future_ns"]
        result = self.materialize()
        for name in names:
            raw = (f"1 0 {device} / / rw - ext4 fixture rw\n"
                   f"2 1 0:5 {name}:[4026532921] /namespace-fixture rw - nsfs nsfs rw\n")
            rows = self.module.parse_mount_view(raw.encode())
            with self.subTest(namespace=name):
                self.assertEqual(len(rows), 2)
                self.assertIsNone(rows[1]["root"])
                self.assertEqual(rows[1]["point"], Path("/namespace-fixture"))
                self.assertEqual(rows[1]["device"], (0, 5))
                with patch.object(self.module, "mount_view", return_value=rows):
                    self.assertEqual(self.materialize(), result)
                    self.verify(result)
                    self.module.launch_contract(self.repo, self.bundle, self.commit,
                                                "refs/heads/dev", result["manifest_digest"],
                                                "scripts/control.py", [])

    def test_nsfs_namespace_roots_relevant_to_placement_or_alias_refuse(self) -> None:
        device = f"{os.major(self.base.stat().st_dev)}:{os.minor(self.base.stat().st_dev)}"
        root = f"1 0 {device} / / rw - ext4 fixture rw\n"
        cases = [("0:5", self.base), ("0:5", self.repo),
                 ("0:5", self.repo / "subtree"), ("0:5", self.bundle / "tree"),
                 (device, self.repo / "subtree"), (device, Path("/namespace-fixture"))]
        for name in ["mnt", "cgroup", "ipc", "net", "pid", "time", "user", "uts",
                     "pid_for_children", "time_for_children", "future_ns"]:
            for mount_device, point in cases:
                rows = self.module.parse_mount_view(
                    (root + f"2 1 {mount_device} {name}:[4026532921] {point} rw - nsfs nsfs rw\n").encode())
                with self.subTest(namespace=name, device=mount_device, point=point):
                    with patch.object(self.module, "mount_view", return_value=rows):
                        with self.assertRaises(self.module.AuthorityError):
                            self.module.external_destination(self.repo, self.bundle)

    def test_nsfs_exception_does_not_relax_mount_path_validation(self) -> None:
        prefix = "1 0 0:5 "
        bad = ["mnt:[0]", "net:[abc]", "mnt:[x]", "mnt:[18446744073709551616]",
               "net:[2]suffix", "net:[2]\\040", "Upper:[2]", ": [2]",
               "a" * 65 + ":[2]",
               "mnt:[4026532921]/..", "mnt:[4026532921]\\040", "relative", "/../root"]
        for value in bad:
            with self.subTest(root=value):
                with self.assertRaises(self.module.AuthorityError):
                    self.module.parse_mount_view(
                        (prefix + value + " /namespace-fixture rw - nsfs nsfs rw\n").encode())
        for filesystem, point in [("ext4", "/namespace-fixture"),
                                  ("unknownfs", "/namespace-fixture"),
                                  ("nsfs", "relative"), ("nsfs", "/../bad"),
                                  ("nsfs", "/bad\\999")]:
            with self.subTest(filesystem=filesystem, point=point):
                with self.assertRaises(self.module.AuthorityError):
                    self.module.parse_mount_view(
                        (prefix + f"mnt:[4026532921] {point} rw - {filesystem} fixture rw\n").encode())
        row = prefix + "mnt:[4026532921] /namespace-fixture rw - nsfs nsfs rw\n"
        with self.assertRaises(self.module.AuthorityError):
            self.module.parse_mount_view((row + row).encode())

    def test_independent_alias_counterexample_matrix(self) -> None:
        from types import SimpleNamespace
        # A01-A24 use synthetic kernel rows and physical inode identities.
        # No host mount is made; case folding is a synthetic identity model.
        root = "1 0 0:42 / / rw - ext4 fixture rw\n"
        cases = [
            ("A01", "/repo", "/parent/bundle", "", False),
            ("A02", "/repo", "/repo/bundle", "", True),
            ("A03", "/repo", "/parent/bundle", "2 1 0:42 /parent/bundle/tree /repo rw - ext4 fixture rw\n", True),
            ("A04", "/repo", "/parent/bundle", "2 1 0:42 /parent/bundle /repo/control rw - ext4 fixture rw\n", True),
            ("A05", "/repo", "/parent/bundle", "2 1 0:42 /parent /repo/control rw - ext4 fixture rw\n", True),
            ("A06", "/repo", "/parent/bundle", "2 1 0:42 /parent/bundle/tree/deep /repo/control rw - ext4 fixture rw\n", True),
            ("A07", "/repo", "/parent/bundle", "2 1 0:42 /parent/bundle/tree /repo rw - ext4 fixture rw\n", True),
            ("A08", "/visible/tree", "/parent/bundle", "2 1 0:42 /parent/bundle /visible rw - ext4 fixture rw\n", True),
            ("A09", "/repo", "/parent/bundle", "2 1 0:42 / /repo/control rw - ext4 fixture rw\n", True),
            ("A10", "/repo", "/parent/bundle", "2 1 0:42 /repo/child /parent/bundle rw - ext4 fixture rw\n", True),
            ("A11", "/repo", "/parent/bundle", "2 1 0:42 /unrelated /repo/control rw - ext4 fixture rw\n", False),
            ("A12", "/repo", "/parent/bundle", "2 1 0:43 / /repo rw - tmpfs fixture rw\n3 2 0:42 /parent /repo/control rw - ext4 fixture rw\n", True),
            ("A13", "/repo", "/parent/bundle", "2 1 0:43 / /repo rw - tmpfs fixture rw\n3 2 0:42 /parent/bundle/tree /repo/control rw - ext4 fixture rw\n", True),
            ("A14", "/repo", "/parent/bundle", "2 1 0:43 /source /parent/bundle/tree rw - tmpfs fixture rw\n3 1 0:43 /source /repo/control rw - tmpfs fixture rw\n", True),
            ("A15", "/repo", "/parent/bundle", "2 1 0:42 /parent/bundle/tree/policy.txt /repo/control/file rw - ext4 fixture rw\n", True),
            ("A16", "/repo", "/parent/bundle", "2 1 0:42 / /repo/control rw - ext4 fixture rw\n3 1 0:42 / /repo/control rw - ext4 fixture rw\n", True),
            ("A17", "/repo", "/parent/bundle", "2 1 0:42 /unrelated /repo/control rw - ext4 fixture rw\n3 2 0:42 /hidden /repo/control/nested rw - ext4 fixture rw\n4 1 0:43 / /unrelated rw - tmpfs fixture rw\n", True),
            ("A18", "/repo", "/parent/bundle", "2 1 0:42 / /parent rw - overlay fixture rw\n", True),
            ("A19", "/repo", "/parent/bundle", "2 1 0:5 net:[42] /namespace rw - nsfs nsfs rw\n", False),
            ("A20", "/repo", "/parent/bundle", "2 1 0:5 net:[42] /parent/bundle/tree rw - nsfs nsfs rw\n", True),
            ("A21", "/repo", "/parent/bundle", "1 0 0:42 / / rw - ext4 fixture rw\n", True),
            ("A22", "/repo", "/parent/BUNDLE", "2 1 0:42 /parent/bundle/tree /repo/control rw - ext4 fixture rw\n", True),
            ("A23", "/parent/repo", "/parent/bundle", "", False),
            ("A24", "/repo", "/parent/bundle", "2 1 0:42 /repo/stage /parent/bundle rw - ext4 fixture rw\n", True),
        ]
        for case_id, worktree, authority, extra, refuse in cases:
            with self.subTest(case=case_id):
                if case_id == "A21":
                    with self.assertRaises(self.module.AuthorityError):
                        self.module.parse_mount_view((root + extra).encode())
                    continue
                rows = self.module.parse_mount_view((root + extra).encode())
                factory = lambda rows: SyntheticPhysicalView(self.real_view, rows, real=False,
                                                            fold=case_id == "A22",
                                                            missing=[authority] if case_id == "A23" else [])
                with patch.object(self.module, "PhysicalView", side_effect=factory), patch.object(self.module, "mount_view", return_value=rows):
                    if refuse:
                        with self.assertRaises(self.module.AuthorityError):
                            self.module.reject_mount_alias(Path(worktree), Path(authority), rows)
                    else:
                        self.module.reject_mount_alias(Path(worktree), Path(authority), rows)

    def test_btrfs_alias_counterexample_matrix(self) -> None:
        # A25-A40 use synthetic btrfs rows. A node's subvolume is declared by
        # filesystem coordinate prefix; an undeclared coordinate belongs to
        # the subvolume its covering mount row declares. Inode numbers are
        # interned per (row device, subvolume, path within the subvolume),
        # so equal relative names in different subvolumes share a name but
        # never an identity.
        anchor = "1 0 0:42 / / rw - ext4 fixture rw\n"
        base = "1 0 0:96 / / rw - btrfs fixture rw,subvolid=5,subvol=/\n"
        cases = [
            # A25: sibling directories in one subvolume, row device differs
            # from every descriptor device: permit.
            ("A25", base, "/tree/repo", "/tree/parent/bundle", "", False,
             {"/tree": 256}),
            # A26: a bind of an authority subtree into the worktree: refuse.
            ("A26", base, "/tree/repo", "/tree/parent/bundle",
             "2 1 0:96 /tree/parent/bundle/tree /tree/repo/control rw - btrfs fixture rw,subvolid=256,subvol=/tree/parent\n",
             True, {"/tree": 256}),
            # A27: a child subvolume of the worktree mounted outside as the
            # authority: refuse.
            ("A27", base, "/tree/repo", "/tree/parent/bundle",
             "2 1 0:96 /tree/repo/sub /tree/parent/bundle rw - btrfs fixture rw,subvolid=300,subvol=/tree/repo/sub\n",
             True, {"/tree": 256, "/tree/repo/sub": 300}),
            # A28: A27 with the worktree and the authority exchanged: refuse.
            ("A28", base, "/tree/parent/bundle", "/tree/repo/sub/evidence",
             "2 1 0:96 /tree/repo/sub /tree/parent/bundle rw - btrfs fixture rw,subvolid=300,subvol=/tree/repo/sub\n",
             True, {"/tree": 256, "/tree/repo/sub": 300}),
            # A29: the authority sits in a child subvolume of the worktree
            # whose transition appears in no mount row: refuse.
            ("A29", base, "/tree/repo", "/tree/repo/sub/bundle", "", True,
             {"/tree": 256, "/tree/repo/sub": 300}),
            # A30: sibling subvolumes whose relative names coincide; the
            # subvolume component separates the identities: permit.
            ("A30", base, "/vol1/dir", "/vol2/dir", "", False,
             {"/vol1": 256, "/vol2": 257}),
            # A31: a snapshot subvolume shares blocks with its origin but is
            # placed independently of the authority: permit.
            ("A31", base, "/snap/dir", "/tree/parent/bundle", "", False,
             {"/snap": 400, "/tree": 256}),
            # A32: no full-filesystem root row, but one narrower mount covers
            # both coordinates: permit.
            ("A32", anchor, "/mnt/repo", "/mnt/parent/bundle",
             "2 1 0:96 /data /mnt rw - btrfs fixture rw,subvolid=256,subvol=/data\n",
             False, {}),
            # A33: no full-filesystem root row and the two subvolumes are
            # compared through disjoint mounts only: refuse.
            ("A33", anchor, "/a/repo", "/b/bundle",
             "2 1 0:96 /vol1 /a rw - btrfs fixture rw,subvolid=256,subvol=/vol1\n"
             "3 1 0:96 /vol2 /b rw - btrfs fixture rw,subvolid=257,subvol=/vol2\n",
             True, {}),
            # A34: two binds with different roots reach the authority region,
            # one of them as the worktree itself: refuse.
            ("A34", base, "/tree/repo", "/tree/parent/bundle",
             "2 1 0:96 /tree/parent/bundle /tree/repo rw - btrfs fixture rw,subvolid=256,subvol=/tree/parent\n"
             "3 1 0:96 /tree/parent /mirror rw - btrfs fixture rw,subvolid=256,subvol=/tree\n",
             True, {"/tree": 256}),
            # A35: one authority file bind-mounted into the worktree: refuse.
            ("A35", base, "/tree/repo", "/tree/parent/bundle",
             "2 1 0:96 /tree/parent/bundle/policy.txt /tree/repo/control/file.txt rw - btrfs fixture rw,subvolid=256,subvol=/tree/parent\n",
             True, {"/tree": 256}),
            # A36: the measured subvolume at a mount root contradicts the
            # subvolume its row declares: refuse.
            ("A36", anchor, "/mnt/repo", "/mnt/parent/bundle",
             "2 1 0:96 /data /mnt rw - btrfs fixture rw,subvolid=256,subvol=/data\n",
             True, {"/data": 999}),
            # A37: an alias bind as in A26. The proof never consults f_fsid,
            # so differing f_fsid values cannot split this comparison: refuse.
            ("A37", base, "/tree/repo", "/tree/parent/bundle",
             "2 1 0:96 /tree/parent/bundle/tree /tree/repo/control rw - btrfs fixture rw,subvolid=256,subvol=/tree/parent\n",
             True, {"/tree": 256}),
            # A38: a different btrfs whose subvolume and relative names
            # coincide with the worktree's filesystem: permit.
            ("A38", base, "/repo", "/other/bundle",
             "2 1 0:97 / /other rw - btrfs fixture rw,subvolid=256,subvol=/\n",
             False, {}),
            # A39: the subvolume measured in the filesystem tree at the end
            # of the original path differs from the subvolume the bind row
            # claims for the same place: refuse.
            ("A39", base, "/tree/repo/sub/deep", "/tree/parent/bundle",
             "2 1 0:96 /data/sub /tree/repo/sub rw - btrfs fixture rw,subvolid=300,subvol=/data/sub\n",
             True, {"/tree": 256, "/data/sub": 301}),
            # A40: a mounted subvolume entry inside the worktree whose row
            # claims a subvolume identity that measurement contradicts, so
            # the entry's identity cannot be verified: refuse.
            ("A40", base, "/tree/repo", "/tree/parent/bundle",
             "2 1 0:96 /tree/parent/bundle /tree/repo/vault rw - btrfs fixture rw,subvolid=401,subvol=/tree/parent/bundle\n",
             True, {"/tree": 256, "/tree/parent/bundle": 400}),
        ]
        for case_id, root, worktree, authority, extra, refuse, subvolumes in cases:
            with self.subTest(case=case_id):
                rows = self.module.parse_mount_view((root + extra).encode())
                factory = lambda rows: SyntheticPhysicalView(
                    self.real_view, rows, real=False, subvolumes=subvolumes)
                with patch.object(self.module, "PhysicalView", side_effect=factory), \
                        patch.object(self.module, "mount_view", return_value=rows):
                    if refuse:
                        with self.assertRaises(self.module.AuthorityError):
                            self.module.reject_mount_alias(Path(worktree), Path(authority), rows)
                    else:
                        self.module.reject_mount_alias(Path(worktree), Path(authority), rows)

    def test_overlay_alias_counterexample_matrix(self) -> None:
        # B23-B43 use synthetic rows. One overlay view is the set of rows
        # sharing one (overlay, row device) unit; identities are interned
        # per (descriptor device, filesystem coordinate), so two views of
        # one overlay filesystem agree on identities while distinct
        # coordinates never alias. Comparisons within one view are proven
        # in the view. A comparison crossing between an overlay unit and
        # any other unit is proven through the overlay's base layers: each
        # side is expanded to its layer regions and every pair is compared.
        # A layer that cannot be opened, an overlay whose layers are
        # undeclared, and a layer correspondence left unproven by
        # redirect_dir or metacopy all refuse.
        anchor = "1 0 0:42 / / rw - ext4 fixture rw\n"
        overlay = "lowerdir=/lower,upperdir=/upper,workdir=/work"
        cases = [
            # B23: two views of one overlay with different roots reach the
            # same directory; the authority sits inside the worktree's
            # coordinate through the other view: refuse.
            ("B23", anchor, "/w/repo", "/v/data/repo/bundle",
             f"2 1 0:50 /data /w rw - overlay fixture rw,{overlay}\n"
             f"3 1 0:50 / /v rw - overlay fixture rw,{overlay}\n",
             True, {}, {}),
            # B24: two views of one overlay with different roots and
            # disjoint coordinates: permit within the view. The base-layer
            # independence half of this case belongs to the next stage.
            ("B24", anchor, "/w/repo", "/v/other/bundle",
             f"2 1 0:50 /data /w rw - overlay fixture rw,{overlay}\n"
             f"3 1 0:50 / /v rw - overlay fixture rw,{overlay}\n",
             False, {}, {}),
            # B27: two overlays with different row devices share part of a
            # lower layer, and the compared regions face each other across
            # the views: refuse (cross-unit overlay comparison).
            ("B27", anchor, "/w/repo", "/v/repo/bundle",
             "2 1 0:50 / /w rw - overlay fixture rw,lowerdir=/shared:/lower1,upperdir=/upper1,workdir=/work1\n"
             "3 1 0:51 / /v rw - overlay fixture rw,lowerdir=/shared:/lower2,upperdir=/upper2,workdir=/work2\n",
             True, {}, {}),
            # B28: two overlays with different row devices use the same
            # upper layer: refuse (cross-unit overlay comparison).
            ("B28", anchor, "/w/repo", "/v/parent/bundle",
             "2 1 0:50 / /w rw - overlay fixture rw,lowerdir=/lower1,upperdir=/same-upper,workdir=/work1\n"
             "3 1 0:51 / /v rw - overlay fixture rw,lowerdir=/lower2,upperdir=/same-upper,workdir=/work2\n",
             True, {}, {}),
            # B29: the worktree is on btrfs and the authority's overlay
            # names a directory inside the worktree as its upper layer:
            # refuse (cross-unit overlay comparison).
            ("B29", "1 0 0:96 / / rw - btrfs fixture rw,subvolid=5,subvol=/\n",
             "/tree/repo", "/v/parent/bundle",
             "2 1 0:50 / /v rw - overlay fixture rw,lowerdir=/lower,upperdir=/tree/repo/upper,workdir=/tree/repo/work\n",
             True, {"/tree": 256}, {}),
            # B31: one overlay view, disjoint directories. The proof never
            # consults f_fsid (the parser does not retain it), so an f_fsid
            # of 0 cannot change this outcome: permit.
            ("B31", "1 0 0:50 / / rw - overlay fixture rw," + overlay + "\n",
             "/repo", "/parent/bundle", "", False, {}, {}),
            # B32: a different overlay whose row declares no base layers,
            # so its base-layer correspondence is unknown. Equal f_fsid
            # values cannot merge the comparison, because the proof never
            # consults f_fsid: refuse.
            ("B32", anchor, "/w/repo", "/v/parent/bundle",
             f"2 1 0:50 / /w rw - overlay fixture rw,{overlay}\n"
             "3 1 0:51 / /v rw - overlay fixture rw\n",
             True, {}, {}),
            # B33: the authority is a non-directory on an overlay whose
            # descriptor device names a base layer (0:99) rather than the
            # view's device (0:50), so its identity cannot be verified
            # within the view: refuse.
            ("B33", "1 0 0:50 / / rw - overlay fixture rw," + overlay + "\n",
             "/repo", "/parent/evidence.txt", "", True, {},
             {"/parent/evidence.txt": (0, 99)}),
            # B35: redirect_dir and metacopy are in play and the base-layer
            # correspondence cannot be reconstructed: refuse (cross-unit
            # overlay comparison).
            ("B35", anchor, "/w/repo", "/parent/bundle",
             "2 1 0:50 /data /w rw - overlay fixture rw,lowerdir=/lower,upperdir=/upper,workdir=/work,redirect_dir=on,metacopy=on\n",
             True, {}, {}),
            # B42: an erofs mount exists at an unrelated place: permit.
            ("B42", anchor, "/repo", "/parent/bundle",
             "2 1 259:1 / /unrelated ro - erofs fixture ro\n",
             False, {}, {}),
            # B43: the compared region itself is on erofs, a kind with no
            # projection proof: refuse.
            ("B43", "1 0 259:1 / / rw - erofs fixture ro\n",
             "/repo", "/parent/bundle", "", True, {}, {}),
        ]
        for case_id, root, worktree, authority, extra, refuse, subvolumes, devices in cases:
            with self.subTest(case=case_id):
                rows = self.module.parse_mount_view((root + extra).encode())
                factory = lambda rows: SyntheticPhysicalView(
                    self.real_view, rows, real=False, subvolumes=subvolumes, devices=devices)
                with patch.object(self.module, "PhysicalView", side_effect=factory), \
                        patch.object(self.module, "mount_view", return_value=rows):
                    if refuse:
                        with self.assertRaises(self.module.AuthorityError):
                            self.module.reject_mount_alias(Path(worktree), Path(authority), rows)
                    else:
                        self.module.reject_mount_alias(Path(worktree), Path(authority), rows)

    def test_overlay_base_layer_counterexample_matrix(self) -> None:
        # The cross-unit half of the B series: an overlay side is expanded
        # to the regions of its declared base layers and every pair is
        # compared, so a permit requires every layer region to be proven
        # disjoint from the other side. N01/N02 cover the nested-overlay
        # recursion the design requires, M01 covers a declared layer
        # path that cannot be opened in this namespace, M02/M03 cover a
        # layer path overmounted after the overlay appeared versus a
        # layer mount that was already there, and P01-P07 cover the
        # lowerdir+ declaration form, an escaped colon inside a
        # lower layer path, a literal colon inside a lowerdir+ path,
        # a datadir+ layer the correspondence cannot account for,
        # and escaped colons inside the upperdir and workdir paths.
        anchor = "1 0 0:42 / / rw - ext4 fixture rw\n"
        layers = "lowerdir=/layers/lower,upperdir=/layers/upper,workdir=/layers/work"
        cases = [
            # B25: the authority overlay's upper layer is bind-mounted
            # into the worktree: refuse.
            ("B25", anchor, "/repo", "/v/parent/bundle",
             f"2 1 0:50 / /v rw - overlay fixture rw,{layers}\n"
             "3 1 0:42 /layers/upper /repo/control rw - ext4 fixture rw\n",
             True, {}),
            # B26: an existing file in the authority overlay's lower layer
            # is bind-mounted into the worktree: refuse.
            ("B26", anchor, "/repo", "/v/parent/bundle",
             f"2 1 0:50 / /v rw - overlay fixture rw,{layers}\n"
             "3 1 0:42 /layers/lower/evidence.txt /repo/control/file.txt rw - ext4 fixture rw\n",
             True, {}),
            # B30: the worktree is on btrfs, the authority is on an
            # overlay, and every base layer of that overlay is a region
            # proven disjoint from the worktree: permit.
            ("B30", "1 0 0:96 / / rw - btrfs fixture rw,subvolid=5,subvol=/\n",
             "/tree/repo", "/v/parent/bundle",
             f"2 1 0:50 / /v rw - overlay fixture rw,{layers}\n",
             False, {"/tree": 256}),
            # N01: the authority overlay's layers sit on a second overlay
            # whose own layers are all proven disjoint: permit. The
            # second overlay's row carries the smaller mount id: mount
            # ids order mounts by appearance, and the overlay at /v can
            # only name layers on a mount that was already there.
            ("N01", anchor, "/repo", "/v/parent/bundle",
             "3 1 0:50 / /v rw - overlay fixture rw,lowerdir=/mid/lower,upperdir=/mid/upper,workdir=/mid/work\n"
             "2 1 0:51 / /mid rw - overlay fixture rw,lowerdir=/deep/lower,upperdir=/deep/upper,workdir=/deep/work\n",
             False, {}),
            # N02: as N01, but the second overlay's upper layer is inside
            # the worktree: refuse.
            ("N02", anchor, "/repo", "/v/parent/bundle",
             "3 1 0:50 / /v rw - overlay fixture rw,lowerdir=/mid/lower,upperdir=/mid/upper,workdir=/mid/work\n"
             "2 1 0:51 / /mid rw - overlay fixture rw,lowerdir=/deep/lower,upperdir=/repo/upper,workdir=/deep/work\n",
             True, {}),
            # M01: a declared layer path cannot be opened in this
            # namespace, so the correspondence is unverifiable: refuse.
            ("M01", anchor, "/repo", "/v/parent/bundle",
             "2 1 0:50 / /v rw - overlay fixture rw,lowerdir=/layers/lower,upperdir=/gone/upper,workdir=/layers/work\n",
             True, {}),
            # M02: an unrelated tmpfs mounted at the declared lower
            # layer's own path after the overlay appeared replaces what
            # the reopened name resolves to, while the overlay still
            # references the original directory: the layer
            # correspondence is unproven, so refuse even though the
            # replacement's region is disjoint from the worktree.
            ("M02", anchor, "/repo", "/v/parent/bundle",
             f"2 1 0:50 / /v rw - overlay fixture rw,{layers}\n"
             "4 1 0:28 / /layers/lower rw - tmpfs fixture rw\n",
             True, {}),
            # M03: the declared lower layer is itself a mount that was
            # already there before the overlay appeared (smaller mount
            # id), and every layer region is disjoint: permit.
            ("M03", anchor, "/repo", "/v/parent/bundle",
             "2 1 0:43 / /layers/lower rw - ext4 fixture rw\n"
             f"3 1 0:50 / /v rw - overlay fixture rw,{layers}\n",
             False, {}),
            # P01: the newer mount interface reports the lower layer as
            # lowerdir+=...; that layer is the worktree itself, so
            # refuse. Ignoring the + form would check only the upper
            # and work layers and permit.
            ("P01", anchor, "/repo", "/v/parent/bundle",
             "2 1 0:50 / /v rw - overlay fixture rw,lowerdir+=/repo,upperdir=/upper,workdir=/work\n",
             True, {}),
            # P02: as P01, but every layer reported through lowerdir+
            # is disjoint from the worktree: permit.
            ("P02", anchor, "/repo", "/v/parent/bundle",
             "2 1 0:50 / /v rw - overlay fixture rw,lowerdir+=/layers/lower,upperdir=/layers/upper,workdir=/layers/work\n",
             False, {}),
            # P03: the lower layer's path contains a literal colon,
            # declared in the raw option text as /a\134:/b (the escape
            # \134 is the backslash that escaped the colon). That layer
            # is the worktree itself, so refuse; splitting the raw text
            # on ':' would name the unrelated directories /a\ and /b
            # instead and permit.
            ("P03", anchor, "/a:/b", "/v/parent/bundle",
             "2 1 0:50 / /v rw - overlay fixture rw,lowerdir=/a\\134:/b,upperdir=/upper,workdir=/work\n",
             True, {}),
            # P04: a lowerdir+ value is one literal pathname, not a
            # colon-separated list: lowerdir+=/a:/b names the single
            # directory /a:/b. That layer is the worktree itself, so
            # refuse; splitting the value on ':' would name the
            # unrelated directories /a and /b instead and permit.
            ("P04", anchor, "/a:/b", "/v/parent/bundle",
             "2 1 0:50 / /v rw - overlay fixture rw,lowerdir+=/a:/b,upperdir=/upper,workdir=/work\n",
             True, {}),
            # P05: a datadir+ layer supplies file contents under
            # metacopy, which the kernel may enable by default without
            # reporting metacopy=on. That layer is the worktree
            # itself, so refuse; ignoring the datadir+ declaration
            # would check only the named lower, upper and work layers
            # and permit.
            ("P05", anchor, "/repo", "/v/parent/bundle",
             "2 1 0:50 / /v rw - overlay fixture rw,lowerdir+=/lower,datadir+=/repo,upperdir=/upper,workdir=/work\n",
             True, {}),
            # P06: the upperdir declaration carries a \134: sequence.
            # Read as a string-based declaration it names /a:/b, read
            # as a file-descriptor declaration it names /a\:/b, and
            # the report does not say which form supplied the path,
            # so the correspondence is unproven: refuse. Checking
            # either single reading could name an unrelated directory
            # and permit.
            ("P06", anchor, "/a:/b", "/v/parent/bundle",
             "2 1 0:50 / /v rw - overlay fixture rw,lowerdir=/lower,upperdir=/a\\134:/b,workdir=/work\n",
             True, {}),
            # P07: as P06, but the ambiguous sequence is in the
            # workdir declaration.
            ("P07", anchor, "/a:/b", "/v/parent/bundle",
             "2 1 0:50 / /v rw - overlay fixture rw,lowerdir=/lower,upperdir=/upper,workdir=/a\\134:/b\n",
             True, {}),
        ]
        for case_id, root, worktree, authority, extra, refuse, subvolumes in cases:
            with self.subTest(case=case_id):
                rows = self.module.parse_mount_view((root + extra).encode())
                # M01's unopenable layer is modeled through the synthetic
                # error set: opening it raises before any identity is read.
                factory = lambda rows: SyntheticPhysicalView(
                    self.real_view, rows, real=False, subvolumes=subvolumes,
                    errors=["/gone", "/gone/upper"] if case_id == "M01" else [])
                with patch.object(self.module, "PhysicalView", side_effect=factory), \
                        patch.object(self.module, "mount_view", return_value=rows):
                    if refuse:
                        with self.assertRaises(self.module.AuthorityError):
                            self.module.reject_mount_alias(Path(worktree), Path(authority), rows)
                    else:
                        self.module.reject_mount_alias(Path(worktree), Path(authority), rows)

    def test_stacked_mount_counterexample_matrix(self) -> None:
        # B36-B39 use synthetic rows. A later mount at one point covers
        # the earlier rows at that point: the synthetic view resolves a
        # path to the covering row, as the kernel does. A covered row
        # whose point is an ancestor of both compared paths adds no
        # region, because both sides resolve through the visible mount,
        # whose own row is evaluated on its own; a duplicate mount of
        # the same subtree likewise leaves the projection to its visible
        # twin. A covered row at any other point, and a projection root
        # covered by a different subtree, still refuse.
        anchor = "1 0 0:42 / / rw - ext4 fixture rw\n"
        cases = [
            # B36: the /home/hatch shape. An overlay at /home is covered
            # by two duplicate btrfs mounts of the same subtree at the
            # same point; the visible rows separate the two sides: permit.
            ("B36", anchor, "/home/repo", "/home/parent/bundle",
             "2 1 0:42 / /home rw - overlay fixture rw,lowerdir=/sysroot,upperdir=/run/upper,workdir=/run/work\n"
             "3 2 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             False, {"/home": 256}),
            # B37: the B36 stack, but a bind of the authority subtree
            # into the worktree is itself covered at a point inside the
            # worktree only, so the covered row's relation to the two
            # sides cannot be resolved from the visible rows: refuse.
            ("B37", anchor, "/home/repo", "/home/parent/bundle",
             "2 1 0:42 / /home rw - overlay fixture rw,lowerdir=/sysroot,upperdir=/run/upper,workdir=/run/work\n"
             "3 2 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "5 4 0:96 /home/parent/bundle/tree /home/repo/control rw - btrfs fixture rw,subvolid=256,subvol=/home/parent\n"
             "6 5 0:96 /other /home/repo/control rw - btrfs fixture rw,subvolid=256,subvol=/other\n",
             True, {"/home": 256}),
            # B38: two tmpfs mounts stacked at /tmp; the visible top
            # mount is unique and separates the two sides: permit.
            ("B38", anchor, "/tmp/repo", "/tmp/parent/bundle",
             "2 1 0:84 / /tmp rw - tmpfs fixture rw\n"
             "3 2 0:90 / /tmp rw - tmpfs fixture rw\n",
             False, {}),
            # B39: the full-filesystem root row is covered at its own
            # point by a mount of a different subtree, so which entity
            # the point shows cannot be reconciled with the covered
            # row: refuse.
            ("B39", anchor, "/repo", "/parent/bundle",
             "2 1 0:42 /other / rw - ext4 fixture rw\n",
             True, {}),
        ]
        for case_id, root, worktree, authority, extra, refuse, subvolumes in cases:
            with self.subTest(case=case_id):
                rows = self.module.parse_mount_view((root + extra).encode())
                factory = lambda rows: SyntheticPhysicalView(
                    self.real_view, rows, real=False, subvolumes=subvolumes)
                with patch.object(self.module, "PhysicalView", side_effect=factory), \
                        patch.object(self.module, "mount_view", return_value=rows):
                    if refuse:
                        with self.assertRaises(self.module.AuthorityError):
                            self.module.reject_mount_alias(Path(worktree), Path(authority), rows)
                    else:
                        self.module.reject_mount_alias(Path(worktree), Path(authority), rows)

    def test_one_sided_shadowed_counterexample_matrix(self) -> None:
        # C01-C28 use synthetic rows. A mount row covered at its own
        # point by a later mount is not read as absent when it relates
        # to only one of the compared paths: its entity is identified
        # through a visible row of the same unit, and the subtree under
        # its root joins that side as an additional region whose
        # separation from every region of the other side is proven.
        # Identification requires the covering to be a same-point
        # stack linked by parent ids, and no mount attached under the
        # covered row may lack a mirrored counterpart under the
        # visible row. Anything unidentified keeps the refusal.
        anchor = "1 0 0:42 / / rw - ext4 fixture rw\n"
        stack = (
            "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
            "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n")
        twin_overlay = (
            "2 1 0:50 / /mnt rw - overlay fixture rw,lowerdir=/sysroot,upperdir=/run/upper,workdir=/run/work\n"
            "3 1 0:50 /home /home rw - overlay fixture rw,lowerdir=/sysroot,upperdir=/run/upper,workdir=/run/work\n"
            "4 3 0:28 / /home rw - tmpfs fixture rw\n")
        cases = [
            # C01: same point, kind and device, but a different root,
            # and no other identification: refuse.
            ("C01", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:96 /other /home rw - btrfs fixture rw,subvolid=256,subvol=/other\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             True, {"/home": 256}),
            # C02: same root and kind, but a different device, and the
            # entity cannot be identified: refuse.
            ("C02", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:97 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             True, {"/home": 256}),
            # C03: the covered row declares a different subvolume than
            # the visible row measures at the same root: refuse.
            ("C03", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=257,subvol=/home\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             True, {"/home": 256}),
            # C03b: the covered row declares no subvolume at all, so
            # its entity cannot be verified: refuse.
            ("C03b", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvol=/home\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             True, {"/home": 256}),
            # C04: the full stacked shape of this host, but the bottom
            # row is an overlay whose entity no visible row identifies:
            # refuse, although the two btrfs rows above it would
            # identify.
            ("C04", anchor, "/repo", "/home/parent/bundle",
             "2 1 0:50 /home/hatch /home rw - overlay fixture rw,lowerdir=/sysroot,upperdir=/run/upper,workdir=/run/work,redirect_dir=on,metacopy=on\n"
             + stack,
             True, {"/home": 256}),
            # C05: a visible bind of the authority subtree into the
            # worktree reaches into the covered entity's range outside
            # the visible twin's own point: refuse.
            ("C05", anchor, "/repo", "/home/parent/bundle",
             stack
             + "5 1 0:96 /home/parent/bundle/tree /repo/control rw - btrfs fixture rw,subvolid=256,subvol=/home/parent\n",
             True, {"/home": 256}),
            # C06: an alias of the covered entity's root itself is
            # mounted inside the other side's worktree: refuse.
            ("C06", anchor, "/repo", "/home/parent/bundle",
             stack
             + "5 1 0:96 /home /repo/alias rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             True, {"/home": 256}),
            # C07: the other side mounts an ancestor of the covered
            # entity (the whole filesystem), so the authority sits
            # inside the worktree's own region: refuse.
            ("C07", anchor, "/repo", "/home/parent/bundle",
             stack
             + "5 1 0:96 / /repo rw - btrfs fixture rw,subvolid=256,subvol=/\n",
             True, {"/home": 256}),
            # C08: the other side mounts a descendant of the covered
            # entity, and the authority sits inside that mount: refuse.
            ("C08", anchor, "/repo", "/home/parent/bundle",
             stack
             + "5 1 0:96 /home/parent /repo/alias rw - btrfs fixture rw,subvolid=256,subvol=/home/parent\n",
             True, {"/home": 256}),
            # C09: the worktree's own chain is separate, but a child
            # mount attached under the worktree's mount crosses into
            # the authority subtree: refuse.
            ("C09", anchor, "/repo", "/home/parent/bundle",
             stack
             + "5 1 0:42 / /repo rw - ext4 fixture rw\n"
             + "6 5 0:96 /home/parent/bundle/tree /repo/control rw - btrfs fixture rw,subvolid=256,subvol=/home/parent\n",
             True, {"/home": 256}),
            # C10: both sides carry a covered row, and the two covered
            # entities are one and the same entity: refuse.
            ("C10", anchor, "/repo/tree", "/home/parent/bundle",
             stack
             + "5 1 0:96 /home /repo rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             + "6 5 0:42 / /repo rw - ext4 fixture rw\n",
             True, {"/home": 256}),
            # C11: the only other mount of the covered entity is
            # itself covered, so no visible row identifies it: refuse.
            ("C11", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:28 / /home rw - tmpfs fixture rw\n"
             "5 1 0:96 /home /mnt rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "6 5 0:28 / /mnt rw - tmpfs fixture rw\n",
             True, {"/home": 256}),
            # C12: the row's mount id differs because an ancestor is
            # covered, not because of a stack at its own point: the
            # row hangs under the covered row, and no mount is stacked
            # at its own point to explain the covering: refuse.
            ("C12", anchor, "/repo", "/home/parent/bundle",
             stack
             + "5 3 0:96 /home/parent /home/parent rw - btrfs fixture rw,subvolid=256,subvol=/home/parent\n"
             + "6 4 0:96 /home/parent /home/parent rw - btrfs fixture rw,subvolid=256,subvol=/home/parent\n",
             True, {"/home": 256}),
            # C13: the parent link of the visible row does not lead
            # back to the covered row, so the stack at the point
            # cannot be established: refuse.
            ("C13", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             True, {"/home": 256}),
            # C14: the visible mount at the point is opaque, so its
            # entity cannot be told apart from the covered row's:
            # refuse.
            ("C14", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:200 nsfs:[4026531840] /home rw - nsfs nsfs rw\n",
             True, {}),
            # C15: a covered overlay identified through a visible twin
            # of the same view, but its upper layer sits inside the
            # other side's worktree: refuse.
            ("C15", anchor, "/repo", "/home/parent/bundle",
             twin_overlay.replace("/run/upper", "/repo/upper"),
             True, {}),
            # C16: as C15, but a lower layer sits inside the worktree:
            # refuse.
            ("C16", anchor, "/repo", "/home/parent/bundle",
             twin_overlay.replace("lowerdir=/sysroot", "lowerdir=/repo/lower"),
             True, {}),
            # C17: the layer path is spelled through a bind alias of
            # the worktree, so the strings differ while the entity is
            # the same: refuse.
            ("C17", anchor, "/repo", "/home/parent/bundle",
             twin_overlay.replace("/run/upper", "/alias/upper")
             + "5 1 0:42 /repo /alias rw - ext4 fixture rw\n",
             True, {}),
            # C18: the covered overlay is identified, but it declares
            # redirect_dir, so the base-layer correspondence is
            # unproven: refuse.
            ("C18", anchor, "/repo", "/home/parent/bundle",
             twin_overlay.replace("workdir=/run/work", "workdir=/run/work,redirect_dir=on"),
             True, {}),
            # C20: one of the duplicate mounts has a child mount the
            # visible twin lacks, binding the worktree into the
            # covered entity where the visible rows cannot represent
            # it: refuse.
            ("C20", anchor, "/repo", "/home/parent/bundle",
             stack
             + "5 3 0:42 /repo /home/control rw - ext4 fixture rw\n",
             True, {"/home": 256}),
            # C21: one side only carries a duplicate btrfs mount of
            # the same subtree; the visible twin identifies the
            # covered entity and every region is disjoint: permit.
            ("C21", anchor, "/repo", "/home/parent/bundle",
             stack,
             False, {"/home": 256}),
            # C22: the covered entity is identified from a visible
            # mount of the same filesystem elsewhere, and every region
            # is disjoint: permit.
            ("C22", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:28 / /home rw - tmpfs fixture rw\n"
             "5 1 0:96 / /mnt rw - btrfs fixture rw,subvolid=5,subvol=/\n",
             False, {"/home": 256}),
            # C23: a covered duplicate inside one filesystem, over
            # disjoint subtrees with no alias joining them: permit.
            ("C23", anchor, "/home/repo", "/home/parent/bundle",
             "2 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "3 2 0:96 /home/parent /home/parent rw - btrfs fixture rw,subvolid=256,subvol=/home/parent\n"
             "4 3 0:96 /home/parent /home/parent rw - btrfs fixture rw,subvolid=256,subvol=/home/parent\n",
             False, {"/home": 256}),
            # C24: the full three-row stack of this host, with the
            # covered overlay identified through a visible twin of the
            # same view and its base layers proven disjoint: permit.
            ("C24", anchor, "/repo", "/home/parent/bundle",
             "2 1 0:50 / /mnt rw - overlay fixture rw,lowerdir=/sysroot,upperdir=/run/upper,workdir=/run/work\n"
             "3 1 0:50 /home/hatch /home rw - overlay fixture rw,lowerdir=/sysroot,upperdir=/run/upper,workdir=/run/work\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "5 4 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             False, {"/home": 256}),
            # C25: as C24, but the overlay view declares redirect_dir,
            # so one piece of the layer evidence is missing and the
            # correspondence is unproven: refuse.
            ("C25", anchor, "/repo", "/home/parent/bundle",
             "2 1 0:50 / /mnt rw - overlay fixture rw,lowerdir=/sysroot,upperdir=/run/upper,workdir=/run/work,redirect_dir=on\n"
             "3 1 0:50 /home/hatch /home rw - overlay fixture rw,lowerdir=/sysroot,upperdir=/run/upper,workdir=/run/work,redirect_dir=on\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "5 4 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             True, {"/home": 256}),
            # C26: a covered row at a point that is an ancestor of
            # both compared paths keeps the established result:
            # permit.
            ("C26", anchor, "/home/repo", "/home/parent/bundle",
             stack,
             False, {"/home": 256}),
            # C27: as C22, but a bind of the worktree is attached
            # under the covered row at /home/control and mirrored by
            # a counterpart under the visible row. Mirroring alone
            # does not evaluate that child: its entity is the worktree
            # itself, inside the covered subtree the proof admits as
            # a whole, so the comparison must refuse.
            ("C27", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:28 / /home rw - tmpfs fixture rw\n"
             "5 1 0:96 / /mnt rw - btrfs fixture rw,subvolid=5,subvol=/\n"
             "6 3 0:42 /repo /home/control rw - ext4 fixture rw\n"
             "7 4 0:42 /repo /home/control rw - ext4 fixture rw\n",
             True, {"/home": 256}),
            # C28: as C27, but the mirrored child binds a subtree
            # disjoint from both sides, and its entity is identified
            # and proven disjoint as its own region: permit.
            ("C28", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:28 / /home rw - tmpfs fixture rw\n"
             "5 1 0:96 / /mnt rw - btrfs fixture rw,subvolid=5,subvol=/\n"
             "6 3 0:42 /elsewhere /home/control rw - ext4 fixture rw\n"
             "7 4 0:42 /elsewhere /home/control rw - ext4 fixture rw\n",
             False, {"/home": 256}),
        ]
        for case_id, root, worktree, authority, extra, refuse, subvolumes in cases:
            with self.subTest(case=case_id):
                rows = self.module.parse_mount_view((root + extra).encode())
                factory = lambda rows: SyntheticPhysicalView(
                    self.real_view, rows, real=False, subvolumes=subvolumes)
                with patch.object(self.module, "PhysicalView", side_effect=factory), \
                        patch.object(self.module, "mount_view", return_value=rows):
                    if refuse:
                        with self.assertRaises(self.module.AuthorityError):
                            self.module.reject_mount_alias(Path(worktree), Path(authority), rows)
                    else:
                        self.module.reject_mount_alias(Path(worktree), Path(authority), rows)

    def test_one_sided_shadowed_variations(self) -> None:
        # The C21 shape under the transformations the design pairs
        # with every candidate: the two sides exchanged, a deeper
        # stack, unrelated rows added, mount ids renumbered, and the
        # row order changed. The outcome must not move.
        anchor = "1 0 0:42 / / rw - ext4 fixture rw\n"
        cases = [
            # The covered row relates to the worktree side instead:
            # permit.
            ("swap", anchor, "/home/repo", "/parent/bundle",
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             False, {"/home": 256}),
            # Three duplicate mounts of the same subtree, the lower
            # two covered: permit.
            ("deep", anchor, "/repo", "/home/parent/bundle",
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "5 4 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             False, {"/home": 256}),
            # Unrelated rows elsewhere in the table: permit.
            ("unrelated", anchor, "/repo", "/home/parent/bundle",
             "2 1 0:28 / /var rw - tmpfs fixture rw\n"
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             False, {"/home": 256}),
            # Mount ids renumbered consistently: permit.
            ("renumbered", "10 0 0:42 / / rw - ext4 fixture rw\n", "/repo", "/home/parent/bundle",
             "30 10 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "40 30 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             False, {"/home": 256}),
            # The stack rows listed after the rows they relate to:
            # permit.
            ("reordered", anchor, "/repo", "/home/parent/bundle",
             "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
             "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n",
             False, {"/home": 256}),
        ]
        for case_id, root, worktree, authority, extra, refuse, subvolumes in cases:
            with self.subTest(case=case_id):
                rows = self.module.parse_mount_view((root + extra).encode())
                factory = lambda rows: SyntheticPhysicalView(
                    self.real_view, rows, real=False, subvolumes=subvolumes)
                with patch.object(self.module, "PhysicalView", side_effect=factory), \
                        patch.object(self.module, "mount_view", return_value=rows):
                    if refuse:
                        with self.assertRaises(self.module.AuthorityError):
                            self.module.reject_mount_alias(Path(worktree), Path(authority), rows)
                    else:
                        self.module.reject_mount_alias(Path(worktree), Path(authority), rows)

    def test_one_sided_shadowed_snapshot_change_refuses(self) -> None:
        # C19: the mount view changes during the observation, so the
        # snapshot the proof ran on no longer stands: refuse.
        rows = self.module.parse_mount_view((
            "1 0 0:42 / / rw - ext4 fixture rw\n"
            "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
            "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n").encode())
        changed = self.module.parse_mount_view((
            "1 0 0:42 / / rw - ext4 fixture rw\n"
            "3 1 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
            "4 3 0:96 /home /home rw - btrfs fixture rw,subvolid=256,subvol=/home\n"
            "5 4 0:28 / /new rw - tmpfs fixture rw\n").encode())
        factory = lambda rows: SyntheticPhysicalView(
            self.real_view, rows, real=False, subvolumes={"/home": 256})
        with patch.object(self.module, "PhysicalView", side_effect=factory), \
                patch.object(self.module, "mount_view", return_value=changed):
            with self.assertRaises(self.module.AuthorityError):
                self.module.reject_mount_alias(
                    Path("/repo"), Path("/home/parent/bundle"), rows)

    def test_overlay_layer_region_comparisons_are_deduplicated(self) -> None:
        # Two overlay levels on each side, with every lower directory
        # of the outer overlays sitting on one shared nested overlay:
        # expanding each lower directory re-expands that overlay's
        # whole layer list, so without deduplication the pair
        # comparison grows with the fourth power of the layer count.
        # Each side is expanded once and equivalent terminal regions
        # are deduplicated before the pairs are compared, so the
        # projected comparisons stay at the distinct regions' product:
        # per side, the nested overlay's ten lowers, its upper and
        # work, and the outer overlay's own upper and work (14).
        anchor = "1 0 0:42 / / rw - ext4 fixture rw\n"
        deep_a = ":".join(f"/deepA/l{i}" for i in range(10))
        deep_b = ":".join(f"/deepB/l{i}" for i in range(10))
        mid_a = ":".join(f"/midA/l{i}" for i in range(10))
        mid_b = ":".join(f"/midB/l{i}" for i in range(10))
        rows = self.module.parse_mount_view((
            anchor
            + f"2 1 0:61 / /midA rw - overlay fixture rw,lowerdir={deep_a},upperdir=/deepA/upper,workdir=/deepA/work\n"
            + f"3 1 0:51 / /midB rw - overlay fixture rw,lowerdir={deep_b},upperdir=/deepB/upper,workdir=/deepB/work\n"
            + f"4 1 0:60 / /w rw - overlay fixture rw,lowerdir={mid_a},upperdir=/wup,workdir=/wwork\n"
            + f"5 1 0:50 / /v rw - overlay fixture rw,lowerdir={mid_b},upperdir=/vup,workdir=/vwork\n"
        ).encode())
        created = []

        def factory(rows_):
            view = SyntheticPhysicalView(self.real_view, rows_, real=False)
            original = view.assert_projected_disjoint
            view.comparisons = 0

            def counting(*args, **kwargs):
                view.comparisons += 1
                return original(*args, **kwargs)

            view.assert_projected_disjoint = counting
            created.append(view)
            return view

        with patch.object(self.module, "PhysicalView", side_effect=factory), \
                patch.object(self.module, "mount_view", return_value=rows):
            self.module.reject_mount_alias(Path("/w/tree"), Path("/v/parent/bundle"), rows)
        self.assertLessEqual(created[0].comparisons, 2 * 14 * 14)

    def test_mount_parser_records_overlay_layers(self) -> None:
        rows = self.module.parse_mount_view(
            b"1 0 0:50 / / rw - overlay overlay rw,lowerdir=/lower1:/lower2,upperdir=/upper,workdir=/work,redirect_dir=on,metacopy=on\n"
            b"2 1 0:51 / /plain rw - overlay overlay ro,lowerdir=/only-lower\n"
            b"3 1 0:52 / /bare rw - overlay overlay rw\n"
            b"4 1 0:42 / /ext rw - ext4 fixture rw\n"
            b"5 1 0:53 / /plus rw - overlay overlay rw,lowerdir=/first,lowerdir+=/second:/third,upperdir=/upper,workdir=/work\n"
            b"6 1 0:54 / /escaped rw - overlay overlay rw,lowerdir=/a\\134:/b,upperdir=/upper,workdir=/work\n"
            b"7 1 0:55 / /plusupper rw - overlay overlay rw,lowerdir=/lower,upperdir+=/upper,workdir=/work\n"
            b"8 1 0:56 / /data rw - overlay overlay rw,lowerdir=/lower,datadir+=/data,upperdir=/upper,workdir=/work\n"
            b"9 1 0:57 / /escupper rw - overlay overlay rw,lowerdir=/lower,upperdir=/a\\134:/b,workdir=/w\\134:/x\n"
            b"10 1 0:58 / /escback rw - overlay overlay rw,lowerdir=/lower,upperdir=/a\\134\\134b,workdir=/work\n"
            b"11 1 0:59 / /escbad rw - overlay overlay rw,lowerdir=/lower,upperdir=/a\\134z,workdir=/work\n"
            b"12 1 0:60 / /escspace rw - overlay overlay rw,lowerdir=/lower,upperdir=/a\\040b,workdir=/work\n")
        self.assertEqual(rows[0]["layers"], {
            "upper": PurePosixPath("/upper"),
            "lowers": [PurePosixPath("/lower1"), PurePosixPath("/lower2")],
            "work": PurePosixPath("/work"), "redirect": True, "metacopy": True})
        self.assertEqual(rows[1]["layers"], {
            "upper": None, "lowers": [PurePosixPath("/only-lower")],
            "work": None, "redirect": False, "metacopy": False})
        self.assertIsNone(rows[2]["layers"])
        self.assertIsNone(rows[3]["layers"])
        # A lowerdir+ value is one literal pathname, not a
        # colon-separated list, so /second:/third stays a single
        # layer; lowerdir+ layers are layers all the same, in order.
        self.assertEqual(rows[4]["layers"], {
            "upper": PurePosixPath("/upper"),
            "lowers": [PurePosixPath("/first"), PurePosixPath("/second:/third")],
            "work": PurePosixPath("/work"), "redirect": False, "metacopy": False})
        # \134 followed by ':' is one literal colon inside the path,
        # not a separator between two layers.
        self.assertEqual(rows[5]["layers"]["lowers"], [PurePosixPath("/a:/b")])
        # An upperdir+ declaration has no interpretation here, so the
        # row records no layers: the correspondence is unproven.
        self.assertIsNone(rows[6]["layers"])
        # A datadir+ layer supplies file contents under metacopy,
        # which may be the kernel default without a metacopy=on
        # declaration, so the row records no layers either.
        self.assertIsNone(rows[7]["layers"])
        # An upperdir or workdir value reaches the kernel either as
        # a string, whose report keeps the overlay escaping, or as a
        # file descriptor, whose literal pathname is reported without
        # it. A \134: sequence reads as /a:/b under the first form and
        # as /a\:/b under the second, and the report does not say
        # which form supplied the path, so the row records no layers:
        # the correspondence is unproven.
        self.assertIsNone(rows[8]["layers"])
        # \134\134 is ambiguous the same way (one literal backslash
        # versus two), so that row records no layers either.
        self.assertIsNone(rows[9]["layers"])
        # Any other use of \134 in a layer path cannot be interpreted
        # reliably, so the row records no layers.
        self.assertIsNone(rows[10]["layers"])
        # An escape both readings decode the same way (here \040, a
        # space) is not ambiguous, so the layers are recorded.
        self.assertEqual(rows[11]["layers"]["upper"], PurePosixPath("/a b"))

    def test_overlay_non_directory_layer_device_verification(self) -> None:
        # An overlay non-directory reporting a base-layer device is
        # admitted only when the file at the same view coordinate in a
        # declared layer reproduces that device and inode. The synthetic
        # alias declares that the view coordinate and the upper-layer
        # coordinate are one underlying file; without the alias the layer
        # file is a different file and binding refuses.
        rows = self.module.parse_mount_view((
            "1 0 0:42 / / rw - ext4 fixture rw\n"
            "2 1 0:50 / /v rw - overlay fixture rw,lowerdir=/lower,upperdir=/upper,workdir=/work\n"
        ).encode())
        devices = {"/evidence.txt": (0, 99), "/upper/evidence.txt": (0, 99)}
        for aliases, refuse in [({"/upper/evidence.txt": "/evidence.txt"}, False), ({}, True)]:
            with self.subTest(aliases=aliases):
                factory = lambda rows: SyntheticPhysicalView(
                    self.real_view, rows, real=False, devices=devices, aliases=aliases)
                with patch.object(self.module, "PhysicalView", side_effect=factory), \
                        patch.object(self.module, "mount_view", return_value=rows):
                    if refuse:
                        with self.assertRaises(self.module.AuthorityError):
                            self.module.reject_mount_alias(
                                Path("/repo"), Path("/v/evidence.txt"), rows)
                    else:
                        self.module.reject_mount_alias(
                            Path("/repo"), Path("/v/evidence.txt"), rows)

    def test_operation_records_are_excluded_before_first_write(self) -> None:
        # A24: all exact operation records are excluded before the first write.
        device = f"{os.major(self.base.stat().st_dev)}:{os.minor(self.base.stat().st_dev)}"
        prefix = ".bundle.authority"
        for suffix in ["-stage", "-intent.json", "-intent.json.next", "-lock"]:
            protected = self.base / (prefix + suffix)
            rows = self.module.parse_mount_view((f"1 0 {device} / / rw - ext4 fixture rw\n"
                    f"2 1 {device} {self.repo} {protected} rw - ext4 fixture rw\n").encode())
            factory = lambda rows: SyntheticPhysicalView(self.real_view, rows, real=False, missing=[self.bundle])
            with self.subTest(record=suffix), patch.object(self.module, "mount_view", return_value=rows), patch.object(self.module, "PhysicalView", side_effect=factory):
                with self.assertRaises(self.module.AuthorityError):
                    self.materialize()
                self.assertFalse(self.bundle.exists())
                self.assertFalse(any(p.name.startswith(prefix) for p in self.base.iterdir()))

    def test_worktree_growth_does_not_enable_native_member_admission(self) -> None:
        # A26: registration changes do not grant the unproven native capability.
        result = self.materialize()
        extra = self.base / "another-member"
        self.git("worktree", "add", "--detach", str(extra), self.commit)
        contract = self.module.launch_contract(self.repo, self.bundle, self.commit,
                                              "refs/heads/dev", result["manifest_digest"],
                                              "scripts/control.py", [])
        self.assertFalse(contract["member_write_admitted"])
        self.assertFalse(contract["execution_authorized"])

    def test_fd_physical_row_counterexample_matrix(self) -> None:
        root = "1 999 0:42 / / rw - ext4 fixture rw\n"
        # Each fixture describes kernel-resolved FD/mount identities. Name
        # equivalences are only the declared fake kernel behavior, never a
        # userspace normalization algorithm in production.
        cases = [
            ("B01", "/repo", "/parent/BUNDLE", "2 1 0:43 /repo/control /parent/bundle/tree rw - tmpfs fixture rw\n", True, True, (), ()),
            ("B02", "/Repo", "/parent/bundle", "2 1 0:42 /parent/bundle/tree /repo/control rw - ext4 fixture rw\n", True, True, (), ()),
            ("B03", "/Repo", "/parent/bundle", "2 1 0:42 /parent/bundle/tree /repo rw - ext4 fixture rw\n", True, True, (), ()),
            ("B04", "/repo", "/parent/BUNDLE", "2 1 0:42 /parent/bundle/tree /repo/control rw - ext4 fixture rw\n", True, True, (), ()),
            ("B05", "/repo", "/parent/É", "2 1 0:42 /repo/control /parent/e\u0301/tree rw - ext4 fixture rw\n", True, False, (), ()),
            ("B07", "/repo", "/parent/bundle", "2 1 0:43 /source /unrelated/blocked rw - tmpfs fixture rw\n", False, False, (), ("/unrelated/blocked",)),
            ("B08", "/repo", "/parent/bundle", "2 1 0:43 /source /parent/bundle/blocked rw - tmpfs fixture rw\n", True, False, (), ("/parent/bundle/blocked",)),
            ("B09", "/repo", "/parent/bundle", "2 1 0:5 net:[42] /unrelated/ns rw - nsfs nsfs rw\n", False, False, (), ("/unrelated/ns",)),
            ("B10", "/repo", "/parent/BUNDLE", "2 1 0:5 net:[42] /parent/bundle/tree rw - nsfs nsfs rw\n", True, True, (), ()),
            ("B11", "/repo", "/parent/bundle", "2 1 0:42 /parent/bundle/tree/policy.txt /repo/control/file.txt rw - ext4 fixture rw\n", True, False, (), ()),
            ("B12", "/repo", "/parent/bundle", "2 1 0:42 /source/policy.txt /parent/bundle/policy.txt ro - ext4 fixture ro\n", True, False, (), ()),
            ("B13", "/repo", "/parent/bundle", "2 1 0:42 /parent/bundle/tree /repo rw - ext4 fixture rw\n", True, False, (), ()),
            ("B14", "/repo", "/parent/bundle", "2 1 0:43 /source /repo/control rw - tmpfs fixture rw\n3 1 0:43 /source /repo/control rw - tmpfs fixture rw\n", True, False, (), ()),
            ("B16", "/repo", "/parent/bundle", "2 1 0:43 /source /parent/bundle/deleted rw - tmpfs fixture rw\n", True, False, (), ("/parent/bundle/deleted",)),
            ("B17", "/parent/repo", "/parent/bundle", "", False, False, ("/parent/bundle",), ()),
            ("B18", "/repo", "/parent/bundle", "", False, False, (), ()),
            ("B19", "/repo", "/parent/bundle", "2 1 0:44 / /unrelated/autofs/blocked rw - autofs fixture rw\n", False, False, (), ("/unrelated/autofs",)),
            ("B20", "/repo", "/parent/bundle", "", False, False, (), ()),
            ("B22", "/repo", "/parent/bundle", "2 1 0:42 / /unrelated/blocked rw - ext4 fixture rw\n", True, False, (), ("/unrelated/blocked",)),
        ]
        for case_id, worktree, authority, extra, refuse, fold, missing, errors in cases:
            rows = self.module.parse_mount_view((root + extra).encode())
            models = []
            def factory(rows):
                model = SyntheticPhysicalView(self.real_view, rows, real=False, fold=fold,
                                              missing=missing, errors=errors,
                                              equivalents={"É": "e\u0301"} if case_id == "B05" else None)
                models.append(model)
                return model
            with self.subTest(case=case_id), patch.object(self.module, "PhysicalView", side_effect=factory), patch.object(self.module, "mount_view", return_value=rows):
                if refuse:
                    with self.assertRaises(self.module.AuthorityError):
                        self.module.reject_mount_alias(Path(worktree), Path(authority), rows)
                else:
                    self.module.reject_mount_alias(Path(worktree), Path(authority), rows)
                if case_id in {"B07", "B09", "B19"}:
                    self.assertTrue(all(Path(error) not in model.opened for error in errors for model in models))
        # B18: an external namespace-root parent is legal, a missing required
        # full-filesystem projection is not. No global parent-ID closure rule.
        rows = self.module.parse_mount_view(root.replace(" / / ", " /hidden / ").encode())
        factory = lambda rows: SyntheticPhysicalView(self.real_view, rows, real=False)
        with patch.object(self.module, "PhysicalView", side_effect=factory), patch.object(self.module, "mount_view", return_value=rows):
            with self.assertRaises(self.module.AuthorityError):
                self.module.reject_mount_alias(Path("/repo"), Path("/parent/bundle"), rows)
        for filesystem in ["ext4", "xfs", "tmpfs"]:
            rows = self.module.parse_mount_view(root.replace("ext4", filesystem).encode())
            with patch.object(self.module, "PhysicalView", side_effect=factory), patch.object(self.module, "mount_view", return_value=rows):
                self.module.reject_mount_alias(Path("/repo"), Path("/parent/bundle"), rows)

    def test_fd_capability_and_recheck_fail_closed(self) -> None:
        # B15/B16/B21: real metadata descriptors, injected identity drift or
        # unavailable proc metadata; no mount or global security setting changes.
        rows = self.module.mount_view()
        before = len(list(Path("/proc/self/fd").iterdir()))
        with self.assertRaises(self.module.AuthorityError):
            with self.real_view(rows) as view:
                chain = view.chain(self.repo)
                chain[-1]["mount_id"] += "0"
        self.assertEqual(len(list(Path("/proc/self/fd").iterdir())), before)
        with patch("builtins.open", side_effect=PermissionError("synthetic fdinfo denial")):
            with self.assertRaises(self.module.AuthorityError):
                with self.real_view(rows) as view:
                    view.chain(self.repo)
        self.assertEqual(len(list(Path("/proc/self/fd").iterdir())), before)
        # Exact future absence is separately rechecked without creating a file.
        future = self.base / "fd-future"
        with self.real_view(rows) as view:
            view.chain(future, missing=True)
            view.missing.add(self.repo)  # Inject contradiction to absence claim.
            with self.assertRaises(self.module.AuthorityError):
                view.recheck()
            view.missing.remove(self.repo)
        self.assertFalse(future.exists())

    def test_fd_preserves_byte_names_and_actual_mount_ids(self) -> None:
        # B03/B06: permitted ordinary read observation on private fixture data.
        raw = self.base / os.fsdecode(b"byte-\xff")
        raw.mkdir()
        rows = self.module.mount_view()
        with self.real_view(rows) as view:
            chain = view.chain(raw)
            self.assertEqual(os.fsencode(chain[-1]["path"].name), b"byte-\xff")
            row = view.row(chain[-1])
            self.assertEqual(row["id"], chain[-1]["mount_id"])
            self.assertEqual(row["device"], (os.major(raw.stat().st_dev), os.minor(raw.stat().st_dev)))
            self.assertEqual(view.identity(chain[-1], namespace=False)[:2], (raw.stat().st_dev, raw.stat().st_ino))

    def test_mount_view_and_descriptor_read_self_proc_entries(self) -> None:
        # A sandboxed pid namespace can omit the numeric /proc entry for the
        # reading process itself while /proc/self stays available. The mount
        # view and the descriptor metadata name the current process, so a
        # process number with no /proc entry must not change either result.
        rows = self.module.mount_view()
        with patch.object(os, "getpid", return_value=999999999):
            self.assertEqual(self.module.mount_view(), rows)
            with self.real_view(rows) as view:
                chain = view.chain(self.repo)
                self.assertEqual(chain[-1]["path"], self.repo)

    def test_mount_parser_records_btrfs_subvolume_identity(self) -> None:
        rows = self.module.parse_mount_view(
            b"1 0 0:96 /data / rw - btrfs fixture rw,subvolid=256,subvol=/data\n"
            b"2 1 0:96 /other /other rw - btrfs fixture rw\n"
            b"3 1 0:42 / /plain rw - ext4 fixture rw\n")
        self.assertEqual(rows[0]["subvolid"], 256)
        self.assertIsNone(rows[1]["subvolid"])
        self.assertIsNone(rows[2]["subvolid"])

    def test_subvolume_id_reports_only_kernel_supplied_values(self) -> None:
        self.assertIsNone(self.module.subvolume_id(-1))
        rows = self.module.mount_view()
        with self.real_view(rows) as view:
            chain = view.chain(self.base)
            row = view.mount_row(chain[-1])
            value = self.module.subvolume_id(chain[-1]["fd"])
            if row["filesystem"] == "btrfs":
                # The covering row declares the mounted subvolume, and the
                # descriptor at or below its point reports the same identity
                # only at the mount root; below it, any supplied value is a
                # subvolume of the same filesystem, never the row device.
                self.assertIsNotNone(value)
            else:
                self.assertTrue(value is None or isinstance(value, int))

    def test_subvolume_id_uses_the_kernel_statx_subvol_mask(self) -> None:
        # The fake replaces libc's statx itself rather than subvolume_id,
        # so the mask the implementation requests and accepts is checked
        # against the real kernel contract: STATX_SUBVOL is 0x00008000,
        # while 0x00000800 is STATX_BTIME and must not be read as one.
        requested = []

        class FakeLibc:
            def __init__(self, response_mask, subvolume):
                self.response_mask = response_mask
                self.subvolume = subvolume

            def statx(self, fd, path, flags, mask, buffer):
                requested.append(mask)
                ctypes.c_uint32.from_buffer(buffer, 0).value = self.response_mask
                ctypes.c_uint64.from_buffer(buffer, 160).value = self.subvolume
                return 0

        with patch.object(self.module.ctypes, "CDLL",
                          return_value=FakeLibc(0x00008000, 256)):
            self.assertEqual(self.module.subvolume_id(0), 256)
        self.assertTrue(requested[-1] & 0x00008000)
        with patch.object(self.module.ctypes, "CDLL",
                          return_value=FakeLibc(0x00000800, 256)):
            self.assertIsNone(self.module.subvolume_id(0))

    def test_btrfs_binding_uses_subvolume_identity(self) -> None:
        from types import SimpleNamespace
        rows = self.module.parse_mount_view(
            b"1 0 0:96 /data / rw - btrfs fixture rw,subvolid=256,subvol=/data\n")
        view = self.real_view(rows)
        # A btrfs descriptor device is per-subvolume (0:99 here) and never
        # equals the row's superblock device (0:96); binding must therefore
        # not consult device equality for this kind.
        info = SimpleNamespace(st_dev=os.makedev(0, 99), st_ino=7, st_mode=stat.S_IFDIR | 0o755)
        root_node = {"fd": -1, "info": info, "mount_id": "1", "path": Path("/")}
        child_node = {"fd": -1, "info": info, "mount_id": "1", "path": Path("/child")}
        with patch.object(self.module, "subvolume_id", return_value=256):
            view.verify_binding(root_node, rows[0])
        root_node.pop("subvolume", None)
        with patch.object(self.module, "subvolume_id", return_value=257):
            with self.assertRaises(self.module.AuthorityError):
                view.verify_binding(root_node, rows[0])
            # Below the mount point the descriptor's own subvolume is
            # recorded, not forced to the subvolume the row declares.
            view.verify_binding(child_node, rows[0])
            self.assertEqual(child_node["subvolume"], 257)
        with patch.object(self.module, "subvolume_id", return_value=None):
            with self.assertRaises(self.module.AuthorityError):
                view.verify_binding({"fd": -1, "info": info, "mount_id": "1", "path": Path("/other")}, rows[0])
        # With the btrfs projection in place, a bound btrfs node is admitted.
        root_node.pop("subvolume", None)
        with patch.object(self.module, "subvolume_id", return_value=256):
            self.assertEqual(view.row(root_node), rows[0])

    def test_recheck_accepts_unchanged_btrfs_binding(self) -> None:
        # The descriptor recheck must identify a reopened btrfs descriptor
        # the same way node() identified the pinned one: through the mount
        # row's superblock device and the subvolume identity. Comparing the
        # legacy (st_dev, st_ino, mount_id) tuple instead made every btrfs
        # placement fail the recheck even when nothing had changed, because
        # a btrfs descriptor device is per-subvolume. Substitution must
        # still be detected, so a tampered recorded inode is refused.
        from types import SimpleNamespace
        rows = self.module.parse_mount_view(
            b"1 0 0:96 / / rw - btrfs fixture rw,subvolid=256,subvol=/\n")
        view = self.real_view(rows)
        root, child = Path("/"), Path("/home")
        if not child.is_dir() or child.is_symlink():
            self.skipTest("a real directory child of the root is required")
        try:
            for path in (root, child):
                fd = os.open(path, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC)
                view.nodes[path] = {"fd": fd, "info": os.fstat(fd), "mount_id": "1",
                                    "path": path, "unit": rows[0]["device"]}

            def descriptor(fd):
                return os.fstat(fd), "1"

            with patch.object(self.module, "subvolume_id", return_value=256), \
                    patch.object(self.real_view, "descriptor", staticmethod(descriptor)):
                view.recheck()
                info = view.nodes[child]["info"]
                view.nodes[child]["info"] = SimpleNamespace(
                    st_dev=info.st_dev, st_ino=info.st_ino + 1, st_mode=info.st_mode)
                with self.assertRaises(self.module.AuthorityError):
                    view.recheck()
        finally:
            for node in view.nodes.values():
                os.close(node["fd"])
            view.nodes.clear()

    def test_recheck_refuses_overlay_identity_change(self) -> None:
        # B34: a copy-up during observation replaces a lower-layer file
        # with an upper-layer one, so the reopened path reports the view's
        # device and a new inode where the pinned node recorded the base
        # layer's device and inode. The recheck must refuse the changed
        # identity while accepting the unchanged one.
        from types import SimpleNamespace
        rows = self.module.parse_mount_view(
            b"1 0 0:50 / / rw - overlay fixture rw,lowerdir=/lower,upperdir=/upper,workdir=/work\n")
        view = self.real_view(rows)
        root, child = Path("/"), Path("/home")
        if not child.is_dir() or child.is_symlink():
            self.skipTest("a real directory child of the root is required")
        try:
            for path in (root, child):
                fd = os.open(path, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC)
                view.nodes[path] = {"fd": fd, "info": os.fstat(fd), "mount_id": "1", "path": path}
            child_ino = view.nodes[child]["info"].st_ino
            lower = SimpleNamespace(st_dev=os.makedev(0, 99), st_ino=7, st_mode=stat.S_IFREG | 0o644)
            view.nodes[child]["info"] = lower
            copied_up = SimpleNamespace(st_dev=os.makedev(0, 50), st_ino=8, st_mode=stat.S_IFREG | 0o644)

            def make(result):
                def descriptor(fd):
                    info = os.fstat(fd)
                    return (result if info.st_ino == child_ino else info), "1"
                return descriptor

            with patch.object(self.real_view, "descriptor", staticmethod(make(lower))):
                view.recheck()
            with patch.object(self.real_view, "descriptor", staticmethod(make(copied_up))):
                with self.assertRaises(self.module.AuthorityError):
                    view.recheck()
        finally:
            for node in view.nodes.values():
                os.close(node["fd"])
            view.nodes.clear()

    def test_overlay_binding_requires_matching_device(self) -> None:
        from types import SimpleNamespace
        rows = self.module.parse_mount_view(
            b"1 0 0:42 / / rw - overlay fixture rw,lowerdir=/lower,upperdir=/upper,workdir=/work\n")
        view = self.real_view(rows)
        info = SimpleNamespace(st_dev=os.makedev(0, 42), st_ino=7, st_mode=stat.S_IFDIR | 0o755)
        node = {"fd": -1, "info": info, "mount_id": "1", "path": Path("/")}
        view.verify_binding(node, rows[0])
        info.st_dev = os.makedev(0, 43)
        with self.assertRaises(self.module.AuthorityError):
            view.verify_binding(node, rows[0])
        info.st_dev = os.makedev(0, 42)
        # With the intra-overlay projection in place, a bound overlay node
        # is admitted. Separation from a different unit still refuses at the
        # comparison itself, which the overlay counterexample matrix covers.
        self.assertEqual(view.row(node), rows[0])
        # A non-directory whose descriptor device names a base layer rather
        # than this view cannot have its identity verified within the view,
        # so binding refuses it until the base-layer proof exists.
        file_info = SimpleNamespace(st_dev=os.makedev(0, 42), st_ino=9, st_mode=stat.S_IFREG | 0o644)
        file_node = {"fd": -1, "info": file_info, "mount_id": "1", "path": Path("/file.txt")}
        view.verify_binding(file_node, rows[0])
        file_info.st_dev = os.makedev(0, 43)
        with self.assertRaises(self.module.AuthorityError):
            view.verify_binding(file_node, rows[0])

    def test_file_identity_separates_mount_namespace(self) -> None:
        from types import SimpleNamespace
        node = {"info": SimpleNamespace(st_dev=12345, st_ino=67), "mount_id": "9"}
        self.assertEqual(self.real_view.file_identity(node), (12345, 67))
        self.assertEqual(self.real_view.identity(node), (12345, 67, "9"))
        self.assertEqual(self.real_view.identity(node, namespace=False), (12345, 67, None))

    def test_cli_rejects_operation_specific_extras_before_effects(self) -> None:
        common = ["--repository", str(self.repo), "--bundle", str(self.bundle),
                  "--accepted-commit", self.commit, "--accepted-ref", "refs/heads/dev"]
        matrices = {
            "materialize": (["--operation-id", "fixture"], [["--manifest-digest", ""], ["--entrypoint", ""], ["ignored"]]),
            "verify": (["--manifest-digest", "sha256:" + "0" * 64], [["--operation-id", ""], ["--entrypoint", ""], ["ignored"]]),
            "launch-contract": (["--manifest-digest", "sha256:" + "0" * 64, "--entrypoint", "scripts/control.py"], [["--operation-id", ""]]),
        }
        for operation, (required, extras) in matrices.items():
            for extra in extras:
                with self.subTest(operation=operation, extra=extra):
                    with patch.object(self.module, "materialize") as materialize, patch.object(self.module, "verify_bundle") as verify, patch.object(self.module, "launch_contract") as launch:
                        self.assertEqual(self.module.main([operation, *common, *required, *extra]), 1)
                        materialize.assert_not_called()
                        verify.assert_not_called()
                        launch.assert_not_called()
        self.assertFalse(self.bundle.exists())

    def test_persistence_dependency_order_and_recovered_bytes_resync(self) -> None:
        events = []
        original_sync, original_rename, original_fsync = self.module.sync_directory, os.rename, os.fsync
        def sync(path):
            events.append(("directory", str(path)))
            return original_sync(path)
        def fsync(fd):
            events.append(("file" if stat.S_ISREG(os.fstat(fd).st_mode) else "directory-fd",
                           os.readlink(f"/proc/self/fd/{fd}")))
            return original_fsync(fd)
        def rename(source, destination):
            events.append(("rename", str(source)))
            return original_rename(source, destination)
        with patch.object(self.module, "sync_directory", side_effect=sync), patch.object(self.module.os, "rename", side_effect=rename), patch.object(self.module.os, "fsync", side_effect=fsync):
            self.materialize()
        stage = self.base / ".bundle.authority-stage"
        rename_index = events.index(("rename", str(stage)))
        def last_before(kind, path):
            return max(i for i, event in enumerate(events[:rename_index]) if event == (kind, str(path)))
        self.assertLess(last_before("file", stage / "manifest.json"), last_before("directory", stage))
        self.assertLess(last_before("directory", stage / "tree/scripts"), last_before("directory", stage / "tree"))
        self.assertLess(last_before("directory", stage / "tree"), last_before("directory", stage))
        self.assertLess(last_before("directory", stage), last_before("directory", self.base))
        self.assertIn(("directory", str(self.base)), events[rename_index + 1:])
        events.clear()
        with patch.object(self.module.os, "fsync", side_effect=fsync):
            self.materialize()
        for path in [self.bundle / "manifest.json", self.bundle / "tree/policy.txt"]:
            self.assertIn(("file", str(path)), events)

    def test_each_durability_barrier_refuses_and_recognized_stage_resumes(self) -> None:
        original_sync = self.module.sync_directory
        for phase in ["nested", "tree", "stage", "pre-rename-parent", "post-rename-parent"]:
            with self.subTest(phase=phase):
                directory = self.base / phase
                directory.mkdir(mode=0o700)
                self.bundle = directory / "bundle"
                stage = directory / ".bundle.authority-stage"
                failed = False
                def sync(path):
                    nonlocal failed
                    trigger = ((phase == "nested" and path == stage / "tree/scripts")
                               or (phase == "tree" and path == stage / "tree")
                               or (phase == "stage" and path == stage)
                               or (phase == "pre-rename-parent" and path == directory and (stage / "manifest.json").exists())
                               or (phase == "post-rename-parent" and path == directory and self.bundle.exists()))
                    if trigger and not failed:
                        failed = True
                        raise OSError("injected durability barrier")
                    return original_sync(path)
                with patch.object(self.module, "sync_directory", side_effect=sync):
                    with self.assertRaises(OSError):
                        self.materialize()
                self.assertTrue(failed)
                self.assertEqual(self.bundle.exists(), phase == "post-rename-parent")
                if phase != "post-rename-parent":
                    self.assertTrue(stage.exists())
                result = self.materialize()
                self.verify(result)

    def test_file_fsync_and_intent_replace_failures_retain_unknown_bytes(self) -> None:
        original = os.fsync
        def fsync(fd):
            path = os.readlink(f"/proc/self/fd/{fd}")
            if path.endswith("/tree/policy.txt"):
                raise OSError("injected file sync")
            return original(fd)
        with patch.object(self.module.os, "fsync", side_effect=fsync):
            with self.assertRaises(OSError):
                self.materialize()
        self.assertFalse(self.bundle.exists())
        result = self.materialize()
        self.verify(result)
        original_replace = os.replace
        def replace(source, destination):
            if str(source).endswith("-intent.json.next"):
                raise OSError("injected intent replace")
            return original_replace(source, destination)
        with patch.object(self.module.os, "replace", side_effect=replace):
            with self.assertRaises(OSError):
                self.materialize()
        retained = self.base / ".bundle.authority-intent.json.next"
        before = retained.read_bytes()
        with self.assertRaises(OSError):
            self.materialize()
        self.assertEqual(retained.read_bytes(), before)
        self.verify(result)

    def test_unsafe_recovery_states_are_retained_without_recreation(self) -> None:
        result = self.materialize()
        manifest = self.bundle / "manifest.json"
        data = manifest.read_bytes()
        manifest.unlink()
        with self.assertRaises((self.module.AuthorityError, OSError)):
            self.materialize()
        self.assertFalse(manifest.exists())
        manifest.write_bytes(data)
        manifest.chmod(0o400)
        stage = self.base / ".bundle.authority-stage"
        stage.mkdir(mode=0o700)
        sentinel = stage / "unclassified"
        sentinel.write_bytes(b"retain")
        with self.assertRaises(self.module.AuthorityError):
            self.materialize()
        self.assertEqual(sentinel.read_bytes(), b"retain")
        sentinel.unlink()
        stage.rmdir()
        self.verify(result)
        intent_path = self.base / ".bundle.authority-intent.json"
        intent = json.loads(intent_path.read_bytes())
        intent["stage_identity"]["inode"] += 1
        intent_path.write_bytes(self.module.canonical(intent))
        with self.assertRaises(self.module.AuthorityError):
            self.materialize()
        self.assertEqual(manifest.read_bytes(), data)

    def test_socket_and_foreign_owner_metadata_refuse_every_role(self) -> None:
        # Synthetic fstat inputs keep this test independent of socket-bind permission.
        result = self.materialize()
        paths = [self.bundle / "manifest.json", self.bundle / "tree/policy.txt",
                 self.base / ".bundle.authority-intent.json", self.base / ".bundle.authority-lock"]
        original = os.fstat
        for path in paths:
            before = path.read_bytes()
            for field, replacement in [(0, stat.S_IFSOCK | 0o600), (4, os.getuid() + 1)]:
                def observe(fd):
                    info = original(fd)
                    if os.readlink(f"/proc/self/fd/{fd}") == str(path):
                        values = list(info)
                        values[field] = replacement
                        return os.stat_result(values)
                    return info
                with self.subTest(path=path, field=field):
                    with patch.object(self.module.os, "fstat", side_effect=observe):
                        with self.assertRaises(self.module.AuthorityError):
                            self.materialize()
                    self.assertEqual(path.read_bytes(), before)
        self.verify(result)

    def test_intent_record_types_and_manifest_schema_refuse(self) -> None:
        result = self.materialize()
        intent_path = self.base / ".bundle.authority-intent.json"
        original = intent_path.read_bytes()
        for mutation in [lambda value: value.update(state=[]),
                         lambda value: value.update(state="unknown"),
                         lambda value: value["request"].update(schema_version=True),
                         lambda value: value.update(stage_identity={"device": True, "inode": 1})]:
            value = json.loads(original)
            mutation(value)
            intent_path.write_bytes(self.module.canonical(value))
            before = intent_path.read_bytes()
            with self.assertRaises(self.module.AuthorityError):
                self.materialize()
            self.assertEqual(intent_path.read_bytes(), before)
        intent_path.write_bytes(original)
        manifest_path = self.bundle / "manifest.json"
        raw = manifest_path.read_bytes()
        for schema in [True, 2]:
            value = json.loads(raw)
            value["schema_version"] = schema
            changed = self.module.canonical(value)
            manifest_path.chmod(0o600)
            manifest_path.write_bytes(changed)
            manifest_path.chmod(0o400)
            with self.assertRaises(self.module.AuthorityError):
                self.verify({"manifest_digest": self.module.digest(changed)})
        manifest_path.chmod(0o600)
        manifest_path.write_bytes(raw)
        manifest_path.chmod(0o400)
        self.verify(result)

    def test_mount_view_change_refuses_before_publication(self) -> None:
        original = self.module.sync_bundle
        rows = self.module.mount_view()
        changed = [{**row, "id": row["id"] + "0"} for row in rows]
        view = rows
        def sync(bundle, entries):
            nonlocal view
            original(bundle, entries)
            view = changed
        with patch.object(self.module, "mount_view", side_effect=lambda: view), patch.object(self.module, "sync_bundle", side_effect=sync):
            with self.assertRaises(self.module.AuthorityError):
                self.materialize()
        self.assertFalse(self.bundle.exists())
        self.assertTrue((self.base / ".bundle.authority-stage/manifest.json").exists())
        self.verify(self.materialize())

    def test_worktree_submount_on_different_device_remains_excluded(self) -> None:
        rows = self.module.parse_mount_view((
            "1 0 0:42 / / rw - ext4 fixture rw\n"
            "2 1 0:999 / /internal rw - tmpfs fixture rw\n"
            "3 1 0:999 / /external rw - tmpfs fixture rw\n").encode())
        factory = lambda rows: SyntheticPhysicalView(self.real_view, rows, real=False)
        with patch.object(self.module, "PhysicalView", side_effect=factory):
            with self.assertRaises(self.module.AuthorityError):
                self.module.reject_mount_alias(Path("/internal"), Path("/external"), rows)
            rows[1]["point"] = Path("/worktree/internal")
            with self.assertRaises(self.module.AuthorityError):
                self.module.reject_mount_alias(Path("/worktree"), Path("/external"), rows)

    def test_git_both_stream_bounds_and_cleanup(self) -> None:
        executable = self.base / "fake-git"
        baseline = len(list(Path('/proc/self/fd').iterdir()))
        cases = [
            ("os.write(1,b'x'*128)", True),
            ("os.write(1,b'x'*129)", False),
            ("os.write(2,b'x'*128)", True),
            ("os.write(2,b'x'*129)", False),
            ("os.write(1,b'x'*128);os.write(2,b'y'*128)", True),
            ("os.write(1,b'x'*129);os.write(2,b'y'*129)", False),
            ("os.write(1,b'x');sys.exit(2)", False),
        ]
        for body, accepted in cases:
            executable.write_text(f"#!{sys.executable}\nimport os,sys\n{body}\n")
            executable.chmod(0o700)
            with self.subTest(body=body), patch.object(self.module.shutil, "which", return_value=str(executable)), patch.object(self.module, "MAX_FILE", 128):
                if accepted:
                    self.assertLessEqual(len(self.module.git(self.repo, "status")), 128)
                else:
                    with self.assertRaises(self.module.AuthorityError):
                        self.module.git(self.repo, "status")
            self.assertEqual(len(list(Path('/proc/self/fd').iterdir())), baseline)

    def test_runtime_regular_sparse_growth_and_fifo_bounds(self) -> None:
        executable = self.base / "executable"
        executable.write_bytes(b'x' * 128)
        with patch.object(self.module, "MAX_FILE", 128):
            self.assertEqual(self.module.runtime_digest(executable), self.module.digest(b'x' * 128))
            with executable.open('r+b') as stream:
                stream.truncate(129)
            with self.assertRaises(self.module.AuthorityError), patch.object(self.module.os, "read", side_effect=AssertionError('oversized sparse file must not be read')):
                self.module.runtime_digest(executable)
            executable.write_bytes(b'x')
            original = os.read
            def grow(fd, size):
                executable.write_bytes(b'y' * 129)
                return original(fd, size)
            with patch.object(self.module.os, "read", side_effect=grow):
                with self.assertRaises(self.module.AuthorityError):
                    self.module.runtime_digest(executable)
            executable.unlink()
            os.mkfifo(executable)
            with self.assertRaises(self.module.AuthorityError), patch.object(self.module.os, "read", side_effect=AssertionError('FIFO must not be read')):
                self.module.runtime_digest(executable)
            executable.unlink()
            executable.write_bytes(b'x')
            with patch.object(self.module.os, "read", side_effect=OSError('injected read failure')):
                with self.assertRaises(OSError):
                    self.module.runtime_digest(executable)
            self.assertEqual(self.module.runtime_digest(executable), self.module.digest(b'x'))

    @unittest.skipUnless(sys.platform == "linux", "isolated Linux subreaper fixture")
    def test_query_success_and_deadline_terminate_owned_descendants(self) -> None:
        runtime = ROOT / "scripts/project_workflow/process_runtime.py"
        for mode in ("closed", "inherited"):
            with self.subTest(mode=mode):
                result = subprocess.run(
                    [sys.executable, "-I", "-S", "-B", "-c", GROUP_DRIVER, str(runtime), mode],
                    cwd=self.base, env={"PATH": os.defpath, "LANG": "C", "LC_ALL": "C"},
                    capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                record = json.loads(result.stdout)
                self.assertEqual(record["deadline_reached"], mode == "inherited")
                if mode == "closed":
                    self.assertEqual(record["leader_status"], 0)
                self.assertTrue(record["leader_reaped_before_fixture_cleanup"])
                self.assertFalse(record["descendant_running_after_capture"])
                self.assertLess(record["descendant_exit"], 0)
                self.assertTrue(record["fixture_reaped_descendant"])

    def test_missing_query_custody_refuses_before_child_start(self) -> None:
        runtime = self.module._local_processes()
        marker = self.base / "unsupported-query-started"
        with patch.object(os, "waitid", None, create=True):
            with self.assertRaises(runtime.CommandError):
                runtime.capture(
                    [sys.executable, "-I", "-S", "-B", "-c",
                     f"from pathlib import Path; Path({str(marker)!r}).write_text('started')"],
                    cwd=self.base, env=runtime.local_environment())
        self.assertFalse(marker.exists())
