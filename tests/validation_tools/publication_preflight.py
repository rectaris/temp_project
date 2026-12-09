"""Offline provider-boundary cases using real Git objects, refs and application.

These are consumer behavior tests, not evidence of real GitHub authentication,
publication, native execution or independent product acceptance.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch
from urllib.parse import unquote

from .support import ROOT, load_module


class PublicationPreflightTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(ROOT / "scripts/project_workflow/publication_preflight.py", "publication_preflight_cases")

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="publication-cases-")
        self.addCleanup(self.directory.cleanup)
        self.base = Path(self.directory.name)
        self.source = self.base / "source"
        self.remote = self.base / "remote"
        self.env = {"PATH": os.defpath, "HOME": str(self.base), "LANG": "C", "LC_ALL": "C",
                    "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_CONFIG_SYSTEM": os.devnull, "GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1"}
        self.git(self.base, "init", "-q", "-b", "main", str(self.source))
        self.configure(self.source)
        (self.source / "product.txt").write_text("baseline product\n")
        (self.source / "asset.bin").write_bytes(bytes(range(256)))
        (self.source / "literal[1].txt").write_text("literal baseline\n")
        (self.source / "literal1.txt").write_text("not the literal selected file\n")
        (self.source / "unrelated.txt").write_text("unrelated baseline\n")
        self.source_base = self.commit(self.source, "Baseline")
        (self.source / "product.txt").write_text("PRIVATE_PRODUCT_PATCH_BODY_SENTINEL\n")
        (self.source / "asset.bin").write_bytes(bytes(reversed(range(256))))
        (self.source / "literal[1].txt").write_text("literal selected change\n")
        (self.source / "literal1.txt").write_text("unselected pathspec-neighbor change\n")
        (self.source / "unrelated.txt").write_text("PRIVATE_EXCLUDED_HISTORY_SENTINEL\n")
        (self.source / "required-config.txt").write_text("required setting enabled\n")
        self.source_head = self.commit(self.source, "Selected product plus independent prerequisite/history")
        self.git(self.base, "clone", "-q", "--no-hardlinks", str(self.source), str(self.remote))
        self.configure(self.remote)
        self.git(self.remote, "reset", "--hard", "-q", self.source_base)
        self.actor = {"owner_id": "parent-task-owner", "task": "plan:001", "source_ref": "refs/heads/dev"}
        self.selection = {"origin": "https://github.com/example/project", "repository": "example/project",
                          "base_ref": "refs/heads/main", "head_repository": "example/project",
                          "head_ref": "refs/heads/topic", "pr": None,
                          "source_base": self.source_base, "source_head": self.source_head,
                          "paths": ["asset.bin", "product.txt"], "required_paths": [],
                          "expected_account": "fixture-account"}
        self.client = self.client_for_git()

    def git(self, directory, *args, data=None, check=True):
        result = subprocess.run(["git", "-C", str(directory), *map(str, args)], env=self.env,
                                input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if check:
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        return result

    def configure(self, directory):
        self.git(directory, "config", "user.name", "Offline publication fixture")
        self.git(directory, "config", "user.email", "fixture@example.invalid")

    def commit(self, directory, title):
        self.git(directory, "add", "-A")
        self.git(directory, "commit", "-qm", title)
        return self.git(directory, "rev-parse", "HEAD").stdout.decode().strip()

    def client_for_git(self):
        case = self
        module = self.module

        class GitData(module._GitHub):
            def __init__(self):
                self.actual_account = "fixture-account"
                self.executable = Path("/fixture/system/gh")
                self.credential_source = "offline provider boundary, no credentials"
                self.config_reference_digest = "sha256:" + "0" * 64
                self.truncated = False
                self.corrupt_blob = False
                self.after_tree = None
                self.pull = None
                self.push = True

            def _api(self, operation, repository, endpoint, query, *, paginate=False):
                prefix = "repos/" + repository
                if endpoint == prefix:
                    return [{"full_name": repository, "default_branch": "main", "owner": "repository-owner",
                             "permissions": {"push": self.push}}]
                if "/git/matching-refs/" in endpoint:
                    ref = "refs/" + unquote(endpoint.split("/git/matching-refs/", 1)[1].split("?", 1)[0])
                    rows = case.git(case.remote, "for-each-ref", "--format=%(refname) %(objectname)", ref).stdout.decode().splitlines()
                    return [{"ref": observed, "object": {"type": "commit", "sha": oid}}
                            for observed, oid in (row.split() for row in rows) if observed == ref]
                if "/git/commits/" in endpoint:
                    commit = endpoint.rsplit("/", 1)[1]
                    tree = case.git(case.remote, "show", "-s", "--format=%T", commit).stdout.decode().strip()
                    return [{"sha": commit, "tree": tree}]
                if "/git/trees/" in endpoint:
                    tree = endpoint.rsplit("/", 1)[1].split("?", 1)[0]
                    raw = case.git(case.remote, "ls-tree", "-r", "-t", "-l", "-z", tree).stdout
                    wanted, _ = json.JSONDecoder().raw_decode(query.split(".path as $p|", 1)[1])
                    wanted = set(wanted)
                    rows = []
                    for record in raw.split(b"\0"):
                        if not record:
                            continue
                        metadata, path = record.split(b"\t", 1)
                        mode, kind, oid, size = metadata.decode().split()
                        if path.decode() in wanted:
                            rows.append({"path": path.decode(), "mode": mode, "type": kind,
                                         "sha": oid, "size": None if size == "-" else int(size)})
                    if self.after_tree is not None:
                        callback, self.after_tree = self.after_tree, None
                        callback()
                    return [{"sha": tree, "truncated": self.truncated, "tree": rows}]
                if "/git/blobs/" in endpoint:
                    oid = endpoint.rsplit("/", 1)[1]
                    body = case.git(case.remote, "cat-file", "blob", oid).stdout
                    encoded = base64.encodebytes(body + (b"corruption" if self.corrupt_blob else b"")).decode()
                    return [{"sha": oid, "size": len(body), "encoding": "base64", "content": encoded}]
                if "/pulls/" in endpoint and self.pull is not None:
                    return [self.pull]
                raise AssertionError("unexpected fixture provider operation: " + operation + " " + endpoint)

        return GitData()

    def cli_boundary_fixture(self, *, generated=False, identity_only=False):
        suffix = f"{generated}-{identity_only}"
        repository = self.base / ("cli-source-" + suffix)
        self.git(self.base, "clone", "-q", "--no-hardlinks", self.source, repository)
        self.configure(repository)
        self.git(repository, "remote", "set-url", "origin", "https://github.com/example/project.git")
        workflow = repository / ".project-agent-workflow" if generated else repository
        scripts = workflow / "scripts"
        common = scripts if generated else scripts / "project_workflow"
        common.mkdir(parents=True, exist_ok=True)
        source_scripts = ROOT / "template/.project-agent-workflow/scripts" if generated else ROOT / "scripts"
        shutil.copy2(source_scripts / "check-publication-preflight.py", scripts / "check-publication-preflight.py")
        for name in ("publication_preflight.py", "process_runtime.py", "worktree_guard.py", "parent_authority.py"):
            source = source_scripts / name if generated else source_scripts / "project_workflow" / name
            shutil.copy2(source, common / name)
        shutil.copy2(source_scripts / "check-external-service-policy.py", scripts / "check-external-service-policy.py")
        if not generated:
            maintained = repository / "template/.project-agent-workflow/scripts/check-external-service-policy.py"
            maintained.parent.mkdir(parents=True)
            shutil.copy2(ROOT / "template/.project-agent-workflow/scripts/check-external-service-policy.py", maintained)
        policy = repository / "docs/agent/external-services.yaml"
        policy.parent.mkdir(parents=True)
        if identity_only:
            policy.write_text(textwrap.dedent("""\
                version: 1
                external_services:
                  github:
                    state: configured_read_only
                    connection: offline_fixture
                    authentication: none
                    credential_reference: ""
                    allowed_reads:
                      - identity.read
                    allowed_writes: []
                    write_authorization_rule: ""
                    dry_run_or_local_validation: offline_fixture
                    unavailable_fallback: stop
                """))
        else:
            shutil.copy2(ROOT / "docs/agent/external-services.yaml", policy)
        self.commit(repository, "Offline production CLI boundary")
        allowed = self.base / ("managed-cli-" + suffix)
        allowed.mkdir(mode=0o700)
        target = allowed / "task"
        manager = ROOT / "scripts/manage-plan-worktrees.py"
        arguments = ["--direct-task", "publication-boundary", "--owner-id", "publication-boundary-test",
                     "--allowed-root", str(allowed)]
        prepared = subprocess.run(
            [sys.executable, manager, "prepare", *arguments, "--worktree", target,
             "--branch", "task/publication-boundary"], cwd=repository, env=self.env,
            capture_output=True, text=True, timeout=30)
        self.assertEqual(prepared.returncode, 0, prepared.stderr)

        def retire():
            result = subprocess.run([sys.executable, manager, "retire", *arguments, "--stopped"],
                                    cwd=repository, env=self.env, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)

        self.addCleanup(retire)
        state = self.base / ("gh-state-" + suffix + ".json")
        state.write_text(json.dumps({"account": "fixture-account"}))
        trace = self.base / ("gh-reads-" + suffix + ".jsonl")
        executable = self.base / ("gh-offline-" + suffix)
        code = textwrap.dedent("""\
            import base64,json,os,subprocess,sys
            from pathlib import Path
            from urllib.parse import unquote
            state=json.loads(Path(STATE).read_text())
            args=sys.argv[1:]
            if args[:5]!=["api","--hostname","github.com","--method","GET"]:
                raise SystemExit(80)
            endpoint=args[5]
            query=args[args.index("--jq")+1]
            with Path(TRACE).open("a") as stream:
                stream.write(json.dumps(endpoint)+"\\n")
            def emit(value):
                print("  "+json.dumps(value))
            def git(*arguments):
                return subprocess.check_output(["/usr/bin/git","-C",REMOTE,*arguments],
                    env={"PATH":os.defpath,"GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":os.devnull,
                         "GIT_OPTIONAL_LOCKS":"0","GIT_NO_LAZY_FETCH":"1"})
            if endpoint=="user":
                print(state["account"])
            elif endpoint=="repos/example/project":
                emit({"full_name":"example/project","default_branch":"main","owner":"fixture-repository-owner",
                      "permissions":{"push":True}})
            elif "/git/matching-refs/" in endpoint:
                ref="refs/"+unquote(endpoint.split("/git/matching-refs/",1)[1].split("?",1)[0])
                if "--paginate" in args:
                    for row in git("for-each-ref","--format=%(refname) %(objectname)",ref).decode().splitlines():
                        name,oid=row.split()
                        if name==ref:
                            value={"ref":name,"object":{"type":"commit","sha":oid}}
                            emit(value)
                            if state.get("duplicate_ref"):
                                emit(value)
            elif "/git/commits/" in endpoint:
                oid=endpoint.rsplit("/",1)[1]
                emit({"sha":oid,"tree":git("show","-s","--format=%T",oid).decode().strip()})
            elif "/git/trees/" in endpoint:
                oid=endpoint.rsplit("/",1)[1].split("?",1)[0]
                wanted,_=json.JSONDecoder().raw_decode(query.split(".path as $p|",1)[1])
                rows=[]
                for record in git("ls-tree","-r","-t","-l","-z",oid).split(b"\\0"):
                    if not record:
                        continue
                    metadata,path=record.split(b"\\t",1)
                    mode,kind,blob,size=metadata.decode().split()
                    if path.decode() in wanted:
                        rows.append({"path":path.decode(),"mode":mode,"type":kind,"sha":blob,
                                     "size":None if size=="-" else int(size)})
                emit({"sha":oid,"truncated":state.get("truncated",False),"tree":rows})
            elif "/git/blobs/" in endpoint:
                oid=endpoint.rsplit("/",1)[1]
                raw=git("cat-file","blob",oid)
                emit({"sha":oid,"size":len(raw),"encoding":"base64","content":base64.encodebytes(raw).decode()})
            else:
                raise SystemExit(81)
            """).replace("STATE", repr(str(state))).replace("TRACE", repr(str(trace))).replace(
                "REMOTE", repr(str(self.remote)))
        executable.write_text("#!" + sys.executable + "\n" + code)
        executable.chmod(0o755)
        entrypoint = target / (workflow / "scripts/check-publication-preflight.py").relative_to(repository)
        return {"target": target, "entrypoint": entrypoint, "executable": executable,
                "state": state, "trace": trace}

    def run_boundary_cli(self, fixture, *extra):
        # Replace only external executable discovery. The actual entrypoint,
        # task guard, policy, GitHub client, framing and Git operations run.
        harness = (
            "import runpy,shutil,sys;"
            "original=shutil.which;executable=sys.argv[1];entrypoint=sys.argv[2];"
            "shutil.which=lambda name,*args,**kwargs:executable if name=='gh' else original(name,*args,**kwargs);"
            "sys.argv=[entrypoint,*sys.argv[3:]];runpy.run_path(entrypoint,run_name='__main__')"
        )
        return subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c", harness, fixture["executable"], fixture["entrypoint"],
             "--goal", "github", "--provider-configured", "--task-authorized",
             "--expected-account", "fixture-account", "--source-base", self.source_base,
             "--source-head", self.source_head, "--base-ref", "refs/heads/main",
             "--head-ref", "refs/heads/topic", "--path", "product.txt", "--path", "asset.bin", *extra],
            cwd=fixture["target"], env=self.env, capture_output=True, text=True, timeout=30)

    def test_public_github_cli_boundary_detects_changed_base_in_both_layouts(self):
        fixtures = [self.cli_boundary_fixture(generated=generated) for generated in (False, True)]
        for fixture in fixtures:
            startup = self.run_boundary_cli(fixture)
            self.assertEqual(startup.returncode, 0, startup.stdout + startup.stderr)
            report = json.loads(startup.stdout)
            self.assertEqual(report["result"], "checked")
            self.assertEqual(report["apply_check"]["exit_status"], 0)
            self.assertEqual(report["artifact"]["changed_paths"], ["asset.bin", "product.txt"])
            previous = self.base / (fixture["target"].parent.name + "-startup.json")
            with os.fdopen(os.open(previous, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
                stream.write(startup.stdout)
            fixture["previous"] = previous
        self.remote_product("independently changed target preimage\n")
        for fixture in fixtures:
            changed = self.run_boundary_cli(fixture, "--phase", "prepublication",
                                            "--previous-check", fixture["previous"])
            self.assertEqual(changed.returncode, 1, changed.stdout + changed.stderr)
            report = json.loads(changed.stdout)
            self.assertEqual(report["result"], "blocked")
            self.assertIn("remote_target", report["changes_from_startup"])
            self.assertNotEqual(report["apply_check"]["exit_status"], 0)

    def test_public_github_cli_rejects_identity_policy_and_ambiguous_frames(self):
        for generated in (False, True):
            fixture = self.cli_boundary_fixture(generated=generated)
            for state in ({"account": "different-account"},
                          {"account": "fixture-account", "duplicate_ref": True},
                          {"account": "fixture-account", "truncated": True}):
                fixture["state"].write_text(json.dumps(state))
                fixture["trace"].unlink(missing_ok=True)
                result = self.run_boundary_cli(fixture)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertEqual(json.loads(result.stdout)["result"], "unavailable")
                if state["account"] != "fixture-account":
                    self.assertEqual(fixture["trace"].read_text().splitlines(), [json.dumps("user")])
            denied = self.cli_boundary_fixture(generated=generated, identity_only=True)
            result = self.run_boundary_cli(denied)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout)["result"], "unavailable")
            self.assertEqual(denied["trace"].read_text().splitlines(), [json.dumps("user")])

    def check(self, *, previous=None, owner=None):
        return self.module._check(self.source, self.selection, self.client,
                                  owner=owner or (lambda: dict(self.actor)), previous=previous)

    def startup(self):
        report = self.check()
        self.assertEqual(report["result"], "checked", report["blockers"])
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".json", dir=self.base, delete=False) as stream:
            json.dump(report, stream, sort_keys=True)
            path = Path(stream.name)
        self.startup_record = self.module._previous(path)
        return self.startup_record[0]

    def remote_product(self, value):
        (self.remote / "product.txt").write_text(value)
        return self.commit(self.remote, "Independent remote preimage")

    def test_local_cli_needs_no_git_provider_or_previous_record_in_either_layout(self):
        for entrypoint in (ROOT / "scripts/check-publication-preflight.py",
                           ROOT / "template/.project-agent-workflow/scripts/check-publication-preflight.py"):
            with self.subTest(entrypoint=str(entrypoint)):
                result = subprocess.run([sys.executable, "-I", "-S", "-B", entrypoint,
                                         "--goal", "local", "--phase", "prepublication",
                                         "--previous-check", self.base / "never-created.json"], cwd=self.base,
                                        env={"PATH": "/no-tools", "HOME": str(self.base / "no-auth-home"),
                                             "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["result"], "not_required")
                self.assertFalse((self.base / "no-auth-home").exists())

    def test_repository_origin_is_independent_of_caller_executable_search(self):
        self.git(self.source, "remote", "add", "origin", "https://github.com/example/project.git")
        generated = load_module(
            ROOT / "template/.project-agent-workflow/scripts/publication_preflight.py",
            "publication_preflight_generated_custody_cases")
        for module in (self.module, generated):
            with self.subTest(layout=module.__name__):
                with patch.dict(os.environ, {"PATH": "/no-tools", "HOME": str(self.base)}, clear=True):
                    self.assertEqual(module._origin_repository(self.source),
                                     ("https://github.com/example/project", "example/project"))

    def test_root_checkout_name_does_not_select_the_installed_layout(self):
        checkout = self.base / ".project-agent-workflow"
        package = checkout / "scripts/project_workflow"
        package.mkdir(parents=True)
        entrypoint = checkout / "scripts/check-publication-preflight.py"
        shutil.copy2(ROOT / "scripts/check-publication-preflight.py", entrypoint)
        shutil.copy2(ROOT / "scripts/project_workflow/publication_preflight.py",
                     package / "publication_preflight.py")
        result = subprocess.run([entrypoint, "--goal", "local"], cwd=self.base,
                                env={"PATH": "/no-tools", "HOME": str(self.base / "no-auth-home")},
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["result"], "not_required")

    def test_unisolated_python_invocation_is_unavailable_in_either_layout(self):
        for entrypoint in (ROOT / "scripts/check-publication-preflight.py",
                           ROOT / "template/.project-agent-workflow/scripts/check-publication-preflight.py"):
            with self.subTest(entrypoint=str(entrypoint)):
                result = subprocess.run([sys.executable, entrypoint, "--goal", "local"], cwd=self.base,
                                        env={"PATH": "/no-tools", "HOME": str(self.base / "no-auth-home"),
                                             "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(json.loads(result.stdout)["result"], "unavailable")
                self.assertFalse((self.base / "no-auth-home").exists())

    def test_unchanged_prepublication_rechecks_the_original_saved_observation(self):
        self.startup()
        report = self.check(previous=self.startup_record)
        self.assertEqual(report["result"], "checked", report["blockers"])
        self.assertEqual(report["apply_check"]["exit_status"], 0)
        self.assertEqual(report["phase"], "prepublication")
        self.assertEqual(report["changes_from_startup"], [])

    def test_blocked_startup_cannot_be_reused_after_task_assignment_stabilizes(self):
        changed = {**self.actor, "owner_id": "changed-task-owner"}
        owners = iter((dict(self.actor), changed))
        report = self.check(owner=lambda: next(owners))
        self.assertEqual(report["result"], "blocked")
        self.assertEqual(report["observations"]["before"], report["observations"]["after"])
        raw = (json.dumps(report, sort_keys=True) + "\n").encode()
        with tempfile.NamedTemporaryFile(dir=self.base, delete=False) as stream:
            stream.write(raw)
            path = Path(stream.name)
        with self.assertRaises(ValueError):
            self.module._previous(path)
        self.assertEqual(path.read_bytes(), raw)

    def test_checked_claim_cannot_hide_unstable_startup_observations(self):
        report = self.check()
        self.assertEqual(report["result"], "checked")
        report["observations"]["before"]["head"]["commit"] = self.source_head
        self.assertNotEqual(report["observations"]["before"], report["observations"]["after"])
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.base, delete=False) as stream:
            json.dump(report, stream, sort_keys=True)
            path = Path(stream.name)
        with self.assertRaises(ValueError):
            self.module._previous(path)

    def test_previous_capture_rejects_nonstring_scope_before_casefold(self):
        original = json.dumps(self.check(), sort_keys=True)
        for field in ("repository", "expected_account"):
            with self.subTest(field=field):
                report = json.loads(original)
                report["selection"][field] = 17
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.base, delete=False) as stream:
                    json.dump(report, stream, sort_keys=True)
                    path = Path(stream.name)
                with self.assertRaises(ValueError):
                    self.module._previous(path)

    def test_public_startup_capture_is_refused_without_altering_input(self):
        raw = (json.dumps(self.check(), sort_keys=True) + "\n").encode()
        path = self.base / "synthetic-public-startup.json"
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        with os.fdopen(descriptor, "wb") as stream:
            os.fchmod(stream.fileno(), 0o644)
            stream.write(raw)
        with self.assertRaises(ValueError):
            self.module._previous(path)
        self.assertEqual(path.read_bytes(), raw)
        self.assertEqual(path.stat().st_mode & 0o777, 0o644)

    def test_future_unobserved_artifact_is_not_an_application_success(self):
        self.selection["source_head"] = self.source_base
        self.selection["paths"] = ["future-file.txt"]
        report = self.check()
        self.assertIsNone(report["apply_check"]["exit_status"])
        self.assertEqual(report["apply_check"]["not_run_reason"], "selected_artifact_not_yet_available")
        self.assertIn("planned_paths_not_yet_observed_in_source", report["blockers"])
        self.assertEqual(report["result"], "blocked")

    def test_applying_regular_binary_patch_does_not_hide_missing_required_config(self):
        self.selection["required_paths"] = ["required-config.txt"]
        report = self.check()
        self.assertEqual(report["apply_check"]["exit_status"], 0)
        self.assertEqual(report["result"], "blocked")
        self.assertEqual(report["dependencies"][0]["result"], "required_path_missing_or_different_at_base")
        self.assertNotIn("PRIVATE_PRODUCT_PATCH_BODY_SENTINEL", json.dumps(report))
        self.assertNotIn("PRIVATE_EXCLUDED_HISTORY_SENTINEL", json.dumps(report))

    def test_explicitly_selected_dependency_is_provided_by_the_actual_artifact(self):
        self.selection["paths"].append("required-config.txt")
        self.selection["required_paths"] = ["required-config.txt"]
        report = self.startup()
        self.assertEqual(report["apply_check"]["exit_status"], 0)
        self.assertEqual(report["dependencies"][0]["result"], "provided_by_selected_artifact")

    def test_selected_children_do_not_hide_nondirectory_base_ancestors(self):
        parents = ("regular-parent", "link-parent", "submodule-parent")
        for parent in parents:
            (self.source / parent).mkdir()
            (self.source / parent / "file").write_text("selected child\n")
        self.selection["source_head"] = self.commit(self.source, "Selected nested files")
        self.selection["paths"] = [parent + "/file" for parent in parents]
        (self.remote / "regular-parent").write_text("regular file blocks the selected child\n")
        (self.remote / "link-parent").symlink_to("product.txt")
        self.git(self.remote, "add", "-A")
        self.git(self.remote, "update-index", "--add", "--cacheinfo",
                 "160000," + self.source_base + ",submodule-parent")
        self.git(self.remote, "commit", "-qm", "Captured nondirectory ancestors")
        report = self.check()
        self.assertEqual(report["result"], "blocked")
        for parent in parents:
            self.assertIn("base_ancestor_not_directory:" + parent, report["blockers"])
        self.assertIsNone(report["apply_check"]["exit_status"])
        self.assertEqual(report["apply_check"]["not_run_reason"], "captured_base_ancestor_not_directory")

    def test_directory_ancestors_allow_real_nested_application_and_preserve_siblings(self):
        (self.source / "new/nested").mkdir(parents=True)
        (self.source / "new/nested/file").write_text("selected nested product\n")
        self.selection["source_head"] = self.commit(self.source, "Selected nested product")
        self.selection["paths"] = ["new/nested/file"]
        (self.remote / "new/nested").mkdir(parents=True)
        sibling = self.remote / "new/nested/project-owned.txt"
        sibling.write_text("unselected existing product\n")
        original_sibling = sibling.read_bytes()
        self.commit(self.remote, "Existing directory ancestors and unselected sibling")
        report = self.check()
        self.assertEqual(report["result"], "checked", report["blockers"])
        self.assertEqual(report["apply_check"]["exit_status"], 0)
        _artifact, patch = self.module._artifact(self.source, self.selection["source_base"],
                                                self.selection["source_head"], self.selection["paths"], [])
        self.git(self.remote, "apply", "--binary", "-", data=patch)
        self.assertEqual((self.remote / "new/nested/file").read_text(), "selected nested product\n")
        self.assertEqual(sibling.read_bytes(), original_sibling)

    def test_actual_changed_preimage_fails_apply_and_requires_a_different_target(self):
        self.remote_product("independently different remote product\n")
        report = self.check()
        self.assertNotEqual(report["apply_check"]["exit_status"], 0)
        self.assertIn("base_preimage_differs:product.txt", report["blockers"])
        self.assertEqual(report["result"], "blocked")

    def test_real_ref_movement_during_the_check_invalidates_a_successful_apply(self):
        changed = self.remote_product("later remote product\n")
        self.git(self.remote, "update-ref", "refs/heads/main", self.source_base)
        self.client.after_tree = lambda: self.git(self.remote, "update-ref", "refs/heads/main", changed)
        report = self.check()
        self.assertEqual(report["apply_check"]["exit_status"], 0)
        self.assertIn("remote_target_changed_during_check", report["blockers"])
        self.assertEqual(report["observations"]["after"]["base"]["commit"], changed)

    def test_prepublication_detects_a_new_head_without_using_old_success(self):
        self.startup()
        self.git(self.remote, "update-ref", "refs/heads/topic", self.source_head)
        report = self.check(previous=self.startup_record)
        self.assertEqual(report["apply_check"]["exit_status"], 0)
        self.assertIn("remote_target", report["changes_from_startup"])
        self.assertEqual(report["result"], "blocked")

    def test_changed_artifact_and_task_assignment_do_not_inherit_previous_check(self):
        self.startup()
        self.selection["paths"].append("required-config.txt")
        self.actor["owner_id"] = "different-task-assignment"
        report = self.check(previous=self.startup_record)
        self.assertEqual(report["apply_check"]["exit_status"], 0)
        self.assertIn("selection", report["changes_from_startup"])
        self.assertIn("artifact", report["changes_from_startup"])
        self.assertIn("task_owner", report["changes_from_startup"])
        self.assertEqual(report["result"], "blocked")

    def test_literal_selection_excludes_neighbor_paths_and_unrelated_history(self):
        self.selection["paths"] = ["literal[1].txt"]
        artifact, patch = self.module._artifact(self.source, self.source_base, self.source_head,
                                                self.selection["paths"], [])
        destination = self.base / "applied-selected-artifact"
        destination.mkdir()
        for path in ("literal[1].txt", "literal1.txt", "unrelated.txt"):
            (destination / path).write_bytes(self.git(self.source, "show", self.source_base + ":" + path).stdout)
        self.git(destination, "apply", "--binary", "-", data=patch)
        self.assertEqual((destination / "literal[1].txt").read_text(), "literal selected change\n")
        self.assertEqual((destination / "literal1.txt").read_text(), "not the literal selected file\n")
        self.assertEqual((destination / "unrelated.txt").read_text(), "unrelated baseline\n")
        self.assertEqual(artifact["changed_paths"], ["literal[1].txt"])

    def test_disposable_check_remains_outside_git_when_tmpdir_is_inside_source(self):
        self.remote_product("different preimage must not be silently skipped\n")
        old_tempdir = tempfile.tempdir
        self.addCleanup(setattr, tempfile, "tempdir", old_tempdir)
        tempfile.tempdir = str(self.source)
        report = self.check()
        self.assertNotEqual(report["apply_check"]["exit_status"], 0)
        self.assertEqual(report["result"], "blocked")

    def test_missing_local_base_blob_uses_verified_wrapped_provider_data(self):
        self.remote_product("new remote blob absent from source objects\n")
        report = self.check()
        self.assertNotEqual(report["apply_check"]["exit_status"], 0)
        self.assertIn("base_preimage_differs:product.txt", report["blockers"])
        self.client.corrupt_blob = True
        with self.assertRaisesRegex(ValueError, "size differs|immutable Git identity"):
            self.check()

    def test_truncated_tree_is_unknown_not_absent_dependencies_or_success(self):
        self.selection["required_paths"] = ["required-config.txt"]
        self.client.truncated = True
        with self.assertRaisesRegex(RuntimeError, "truncated"):
            self.check()

    def test_open_pr_head_conflict_and_lost_head_push_capability_block_recheck(self):
        self.git(self.remote, "update-ref", "refs/heads/topic", self.source_head)
        self.selection["pr"] = 7
        self.client.pull = {"number": 7, "state": "open",
                            "base": {"repository": "example/project", "ref": "main", "sha": self.source_base},
                            "head": {"repository": "example/project", "ref": "topic", "sha": self.source_head,
                                     "repository_owner": "repository-owner"}}
        self.startup()
        self.git(self.remote, "update-ref", "refs/heads/topic", self.source_base)
        self.client.push = False
        report = self.check(previous=self.startup_record)
        self.assertIn("existing_pr_state_or_head_base_conflict", report["blockers"])
        self.assertIn("head_write_capability_not_established", report["blockers"])
        self.assertEqual(report["result"], "blocked")

    def test_raw_diff_never_executes_external_drivers_or_changes_source_state(self):
        sentinel = self.base / "external-driver-was-executed"
        driver = self.base / "untrusted-diff-driver"
        driver.write_text("#!/bin/sh\ntouch " + str(sentinel) + "\n")
        driver.chmod(0o755)
        self.git(self.source, "config", "diff.external", str(driver))
        index = self.source / ".git/index"
        original_index = index.read_bytes()
        original_ref = self.git(self.source, "rev-parse", "HEAD").stdout
        original_product = (self.source / "product.txt").read_bytes()
        report = self.startup()
        self.assertEqual(report["apply_check"]["exit_status"], 0)
        self.assertFalse(sentinel.exists())
        self.assertEqual(index.read_bytes(), original_index)
        self.assertEqual(self.git(self.source, "rev-parse", "HEAD").stdout, original_ref)
        self.assertEqual((self.source / "product.txt").read_bytes(), original_product)
