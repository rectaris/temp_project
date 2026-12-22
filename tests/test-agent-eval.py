#!/usr/bin/env python3
"""Behavior tests for freezing evaluation experiments and executing their runs.

Every test resolves against a disposable copy of `evals/` and the capability
registry, so no test writes into this repository. Run tests launch an
adversarial fake Codex inside the real Bubblewrap sandbox and never call a
provider. The development suite is synthetic: these tests establish what the
resolver and the runner record and refuse, never how any model performs.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock


ROOT = Path(__file__).resolve().parents[1]
COMMAND = ROOT / "scripts/agent-eval.py"
COMPARISON = ROOT / "template/.project-agent-workflow/scripts/compare-harness-runs.py"
EXPERIMENT = "evals/experiments/codex-replication-dev.json"
EXPERIMENT_ID = "codex-replication-dev"
SMALL_FIX = "evals/cases/coding-core-dev/small-fix"
CROSS_FILE = "evals/cases/coding-core-dev/cross-file-change"
CHECKPOINT = "evals/cases/coding-core-dev/checkpoint-recovery"
CHECKPOINT_EXPERIMENT = "evals/experiments/codex-checkpoint-recovery-dev.json"
CONFIGURATION = "evals/configurations/codex-current.json"
REPLICA = "evals/configurations/codex-current-replica.json"
ENVIRONMENT = "evals/environments/bwrap-default.json"
CONTROLLED_RESOURCE_LIMITS = {
    "cpu_quota_us": 100000, "cpu_period_us": 100000, "memory_max_bytes": 268435456,
    "memory_swap_max_bytes": 0, "pids_max": 64,
}
REGISTRY = "docs/agent/capability-registry.json"

# The commit a fixed two-file tree must yield on every host, so a baseline can
# never depend on this repository's history, the clock or the umask.
PINNED_TREE = [("pkg/mod.py", b"VALUE = 1\n"), ("README", b"fixture\n")]
PINNED_COMMIT = "fad29a08ec16748b1a5cbc4c7f3ef3680547a692437b58ce441bcbc36cb5b9dc"
PROFILE_ADVICE = b"Prefer the smallest change that passes the case checks.\n"

# The resolver's own sources, copied into the disposable repository so that
# the no-write boundary also covers whatever running the command writes.
TOOL_SOURCES = (
    "scripts/agent-eval.py",
    "scripts/project_workflow/__init__.py",
    "scripts/project_workflow/agent_eval_definitions.py",
    "scripts/project_workflow/agent_eval_execution.py",
    "scripts/project_workflow/agent_eval_verification.py",
    "scripts/project_workflow/agent_eval_read_only.py",
    "scripts/project_workflow/worker_backends.py",
    "template/.project-agent-workflow/scripts/compare-harness-runs.py",
    "template/.project-agent-workflow/scripts/check-harness-profile.py",
)

# Reference fixes that prove each development case is satisfiable.
REFERENCE_FIXES = {
    "small-fix": {
        "calc.py": '''"""Small arithmetic helpers."""


def clamp(value, low, high):
    """Return value limited to the inclusive range from low to high."""
    if value < low:
        return low
    if value > high:
        return high
    return value
''',
    },
    "cross-file-change": {
        "limits.py": '''"""Item limits shared by the report helpers."""

DEFAULT_LIMIT = 3


def apply_limit(items, limit):
    """Return the first limit items."""
    if limit < 0:
        raise ValueError("limit must not be negative")
    return list(items)[:limit]
''',
        "report.py": '''"""Plain-text report helpers."""

from limits import DEFAULT_LIMIT, apply_limit


def summarize(items, limit=DEFAULT_LIMIT):
    """Return a one-line summary of the leading items and the total count."""
    items = list(items)
    shown = apply_limit(items, limit)
    return f"{len(items)} items: " + ", ".join(str(item) for item in shown)
''',
    },
    "checkpoint-recovery": {
        "batch.py": '''"""Process an ordered batch using caller-owned progress."""


def resume_items(items, state, process):
    """Process the unfinished suffix, retaining progress for a later call."""
    while state["next_index"] < len(items):
        index = state["next_index"]
        process(items[index])
        state["next_index"] = index + 1
    return state["next_index"]
''',
    },
}


PREMATURE_PROGRESS_IMPLEMENTATION = '''def resume_items(items, state, process):
    while state["next_index"] < len(items):
        index = state["next_index"]
        state["next_index"] = index + 1
        try:
            process(items[index])
        except Exception:
            state["next_index"] = index
            raise
    return state["next_index"]
'''


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


definitions = load_module(
    "test_agent_eval_definitions", ROOT / "scripts/project_workflow/agent_eval_definitions.py"
)
comparison = load_module("test_agent_eval_comparison", COMPARISON)
sys.path.insert(0, str(ROOT / "scripts"))
execution = load_module(
    "project_workflow.agent_eval_execution", ROOT / "scripts/project_workflow/agent_eval_execution.py"
)


def sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def canonical(value) -> str:
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def read_json(root: Path, relative: str):
    return json.loads((root / relative).read_text(encoding="utf-8"))


def write_json(root: Path, relative: str, value) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def edit_json(root: Path, relative: str, change) -> None:
    value = read_json(root, relative)
    change(value)
    write_json(root, relative, value)


def make_controlled_environment(value: dict) -> None:
    value.pop("cpu_limit")
    value.pop("memory_limit")
    value.update(schema_version=2, resource_limits=dict(CONTROLLED_RESOURCE_LIMITS), io_control="uncontrolled", network="none")


def make_cache_snapshot(root: Path, files: dict[str, bytes] | None = None) -> dict[str, str]:
    files = {"seed": b"fixed-start\n", "compiler/object": b"\x00\x01"} if files is None else files
    relative = "evals/cache-snapshots/unit"
    for name, data in files.items():
        path = root / relative / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    manifest = [{"path": name, "digest": sha(data)} for name, data in sorted(files.items())]
    return {"path": relative, "digest": canonical(manifest)}


def snapshot(root: Path, exclude: Path | None = None) -> dict[str, tuple]:
    """Map every path below root to its type, mode and bytes."""

    state: dict[str, tuple] = {}
    for current, directories, files in os.walk(root):
        current_path = Path(current)
        if exclude is not None and (current_path == exclude or exclude in current_path.parents):
            directories[:] = []
            continue
        for name in directories + files:
            path = current_path / name
            if exclude is not None and path == exclude:
                continue
            info = os.lstat(path)
            relative = path.relative_to(root).as_posix()
            if os.path.islink(path):
                state[relative] = ("link", os.readlink(path))
            elif path.is_dir():
                state[relative] = ("dir", info.st_mode)
            else:
                state[relative] = ("file", info.st_mode, path.read_bytes())
    return state


class ResolverFixture(unittest.TestCase):
    """Give each test a disposable repository root holding the shipped suite."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "repository"
        self.root.mkdir()
        shutil.copytree(ROOT / "evals", self.root / "evals", symlinks=True)
        (self.root / "docs/agent").mkdir(parents=True)
        shutil.copyfile(ROOT / REGISTRY, self.root / REGISTRY)

    @property
    def output(self) -> Path:
        return self.root / ".agent-artifacts/evaluations" / EXPERIMENT_ID

    def resolve(self, experiment: str = EXPERIMENT, **environment: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **environment)
        return subprocess.run(
            [sys.executable, str(COMMAND), "resolve", experiment, "--root", str(self.root)],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def assert_resolves(self, experiment: str = EXPERIMENT) -> dict:
        result = self.resolve(experiment)
        self.assertEqual(result.returncode, 0, result.stderr)
        return read_json(self.output, "experiment.json")

    def assert_refused(self, fragment: str | None = None, experiment: str = EXPERIMENT) -> None:
        result = self.resolve(experiment)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("agent-eval resolve failed:", result.stderr)
        if fragment is not None:
            self.assertIn(fragment, result.stderr)
        self.assertFalse(
            (self.root / ".agent-artifacts").exists(),
            "a refused resolve must not write anything",
        )


class DefinitionShapeTest(ResolverFixture):
    def test_controlled_environments_refuse_invalid_limits_or_caller_source_claims_without_records(self) -> None:
        original = read_json(self.root, ENVIRONMENT)
        make_controlled_environment(original)
        mutations = (
            lambda item: item["resource_limits"].update(pids_max=True),
            lambda item: item["resource_limits"].update(cpu_quota_us=0),
            lambda item: item["resource_limits"].update(memory_swap_max_bytes=-1),
            lambda item: item.update(io_control="controlled"),
            lambda item: item.update(resource_controller_digest="sha256:" + "0" * 64),
        )
        for change in mutations:
            value = json.loads(json.dumps(original))
            change(value)
            write_json(self.root, ENVIRONMENT, value)
            refused = self.resolve()
            self.assertEqual(refused.returncode, 1)
            self.assertFalse((self.root / ".agent-artifacts").exists())

    def test_unknown_and_missing_keys_are_refused_in_every_definition(self) -> None:
        targets = (
            (f"{SMALL_FIX}/case.json", "benchmark case"),
            (CONFIGURATION, "run configuration"),
            (ENVIRONMENT, "environment configuration"),
            (EXPERIMENT, "experiment definition"),
        )
        for relative, label in targets:
            original = (self.root / relative).read_bytes()
            for mutation, fragment in (
                (lambda value: value.update(extra=True), "unknown=['extra']"),
                (lambda value: value.pop("schema_version"), "missing=['schema_version']"),
            ):
                with self.subTest(definition=label, fragment=fragment):
                    edit_json(self.root, relative, mutation)
                    self.assert_refused(fragment)
                    self.assertIn(label, self.resolve().stderr)
                    (self.root / relative).write_bytes(original)

    def test_nested_objects_have_exact_keys(self) -> None:
        for relative, change, fragment in (
            (CONFIGURATION, lambda v: v["runtime"].update(os="linux"), "runtime has an invalid"),
            (CONFIGURATION, lambda v: v["reasoning"].pop("effort"), "reasoning has an invalid"),
            (EXPERIMENT, lambda v: v["budget"].update(tokens=1), "budget has an invalid"),
            (EXPERIMENT, lambda v: v["decision_limits"].pop("max_cost_ratio"), "decision_limits has"),
            (EXPERIMENT, lambda v: v["comparisons"][0].update(note="x"), "comparisons[0] has"),
        ):
            with self.subTest(fragment=fragment):
                original = (self.root / relative).read_bytes()
                edit_json(self.root, relative, change)
                self.assert_refused(fragment)
                (self.root / relative).write_bytes(original)

    def test_version_only_mutations_are_refused_without_artifacts(self) -> None:
        for relative in (f"{CROSS_FILE}/case.json", REPLICA, ENVIRONMENT, EXPERIMENT):
            original = (self.root / relative).read_bytes()
            for version in (True, 1.0, "1", 2, None):
                with self.subTest(definition=relative, version=version):
                    edit_json(self.root, relative, lambda value: value.update(schema_version=version))
                    self.assert_refused()
                    (self.root / relative).write_bytes(original)

    def test_repeated_json_key_is_refused(self) -> None:
        path = self.root / ENVIRONMENT
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace('"sandbox": "bubblewrap",', '"sandbox": "bubblewrap", "sandbox": "bubblewrap",'))
        self.assert_refused("repeats the JSON key 'sandbox'")

    def test_duplicate_ids_are_refused(self) -> None:
        cases = (
            (lambda v: v["cases"].append("coding-core-dev/small-fix"), "cases repeats"),
            (lambda v: v["configurations"].append("codex-current"), "configurations repeats"),
            (lambda v: v["comparisons"].append(dict(v["comparisons"][0], baseline="codex-current-replica", candidate="codex-current")), "repeats comparison_id"),
            (lambda v: v["comparisons"].append(dict(v["comparisons"][0], comparison_id="again")), "repeats the pair"),
        )
        original = (self.root / EXPERIMENT).read_bytes()
        for change, fragment in cases:
            with self.subTest(fragment=fragment):
                edit_json(self.root, EXPERIMENT, change)
                self.assert_refused(fragment)
                (self.root / EXPERIMENT).write_bytes(original)

    def raise_budget(self) -> None:
        """Leave room for one added case or configuration, so a reference check decides."""

        edit_json(self.root, EXPERIMENT, lambda v: v.update(budget={"max_total_runs": 12, "max_elapsed_seconds": 100000}))

    def test_one_case_id_in_two_suites_is_refused(self) -> None:
        self.raise_budget()
        shutil.copytree(self.root / SMALL_FIX, self.root / "evals/cases/other-suite/small-fix")
        edit_json(self.root, "evals/cases/other-suite/small-fix/case.json", lambda v: v.update(suite="other-suite"))
        edit_json(self.root, EXPERIMENT, lambda v: v["cases"].append("other-suite/small-fix"))
        self.assert_refused("experiment case ids repeats 'small-fix'")

    def test_undeclared_references_are_refused(self) -> None:
        self.raise_budget()
        cases = (
            (EXPERIMENT, lambda v: v["cases"].append("coding-core-dev/missing"), "benchmark case does not exist"),
            (EXPERIMENT, lambda v: v["configurations"].append("codex-missing"), "run configuration does not exist"),
            (EXPERIMENT, lambda v: v["comparisons"][0].update(candidate="codex-other"), "names an undeclared candidate configuration"),
            (EXPERIMENT, lambda v: v["comparisons"][0].update(candidate="codex-current"), "pairs a configuration with itself"),
            (CONFIGURATION, lambda v: v.update(environment_id="bwrap-missing"), "environment configuration does not exist"),
            (CONFIGURATION, lambda v: v.update(configuration_id="codex-renamed"), "differs from its file name"),
            (f"{SMALL_FIX}/case.json", lambda v: v.update(suite="other-suite"), "suite differs from its directory name"),
            (EXPERIMENT, lambda v: v.update(experiment_id="renamed"), "differs from its file name"),
        )
        for relative, change, fragment in cases:
            with self.subTest(fragment=fragment):
                original = (self.root / relative).read_bytes()
                edit_json(self.root, relative, change)
                self.assert_refused(fragment)
                (self.root / relative).write_bytes(original)

    def test_confined_paths_are_refused(self) -> None:
        prompts = self.root / "evals/prompts"
        os.symlink("task-frame-v1.md", prompts / "linked.md")
        os.symlink("prompts", self.root / "evals/linked-prompts")
        os.mkfifo(prompts / "pipe.md")
        cases = (
            ("/etc/hostname", "not absolute"),
            ("evals/../docs/agent/capability-registry.json", "must not traverse"),
            (REGISTRY, "must name a file inside evals/"),
            ("evals//prompts/task-frame-v1.md", "must be a normalized path"),
            ("evals/./prompts/task-frame-v1.md", "must be a normalized path"),
            ("evals\\prompts\\task-frame-v1.md", "backslash"),
            ("evals/prompts/linked.md", "symlinked component"),
            ("evals/linked-prompts/task-frame-v1.md", "symlinked component"),
            ("evals/prompts", "not a regular file"),
            ("evals/prompts/pipe.md", "not a regular file"),
        )
        original = (self.root / CONFIGURATION).read_bytes()
        for path, fragment in cases:
            with self.subTest(path=path):
                edit_json(self.root, CONFIGURATION, lambda v: v.update(instruction_assets=[path]))
                self.assert_refused(fragment)
                (self.root / CONFIGURATION).write_bytes(original)

    def test_experiment_argument_is_confined(self) -> None:
        shutil.copyfile(self.root / EXPERIMENT, self.root / "evals/codex-replication-dev.json")
        for argument, fragment in (
            (str(self.root / EXPERIMENT), "not absolute"),
            ("evals/codex-replication-dev.json", "evals/experiments/<id>.json"),
            ("evals/experiments/../experiments/codex-replication-dev.json", "must not traverse"),
        ):
            with self.subTest(argument=argument):
                self.assert_refused(fragment, experiment=argument)

    def test_symlinked_definition_and_fixture_member_are_refused(self) -> None:
        experiments = self.root / "evals/experiments"
        os.rename(experiments / "codex-replication-dev.json", self.root / "evals/real.json")
        os.symlink("../real.json", experiments / "codex-replication-dev.json")
        self.assert_refused("symlinked component")
        os.remove(experiments / "codex-replication-dev.json")
        os.rename(self.root / "evals/real.json", experiments / "codex-replication-dev.json")

        os.symlink("calc.py", self.root / SMALL_FIX / "repository/alias.py")
        self.assert_refused("fixture tree contains a symlink")
        os.remove(self.root / SMALL_FIX / "repository/alias.py")

        (self.root / SMALL_FIX / "repository/.git").mkdir()
        (self.root / SMALL_FIX / "repository/.git/HEAD").write_text("ref: refs/heads/main\n")
        self.assert_refused("must not name Git metadata")

    def test_fixture_directories_count_toward_the_entry_bound(self) -> None:
        repository = self.root / SMALL_FIX / "repository"
        for index in range(definitions.MAX_FIXTURE_ENTRIES):
            (repository / f"empty-{index:04d}").mkdir()
        self.assert_refused("files and directories")

    def test_sizes_are_bounded(self) -> None:
        cases = (
            (f"{SMALL_FIX}/case.json", definitions.MAX_DEFINITION_BYTES, "benchmark case exceeds"),
            (f"{SMALL_FIX}/task.md", definitions.MAX_TEXT_BYTES, "task exceeds"),
            ("evals/prompts/task-frame-v1.md", definitions.MAX_INSTRUCTION_ASSET_BYTES, "instruction asset exceeds"),
            (f"{SMALL_FIX}/repository/calc.py", definitions.MAX_FIXTURE_FILE_BYTES, "fixture tree file exceeds"),
        )
        for relative, limit, fragment in cases:
            with self.subTest(path=relative):
                path = self.root / relative
                original = path.read_bytes()
                # Trailing whitespace keeps a JSON definition valid, so only
                # the byte bound can refuse it.
                path.write_bytes(original + b" " * (limit + 1 - len(original)))
                self.assert_refused(fragment)
                path.write_bytes(original)

    def test_values_outside_phase_one_are_refused(self) -> None:
        for relative, change, fragment in (
            (ENVIRONMENT, lambda v: v.update(cache_policy="warm"), "cache_policy must be one of"),
            (ENVIRONMENT, lambda v: v.update(cpu_limit="2"), "cpu_limit must be one of"),
            (ENVIRONMENT, lambda v: v.update(sandbox="podman"), "sandbox must be one of"),
            (EXPERIMENT, lambda v: v.update(ordering="randomized"), "ordering must be one of"),
            (CONFIGURATION, lambda v: v["reasoning"].update(supported=False), "effort must be null"),
            (f"{SMALL_FIX}/case.json", lambda v: v.update(protected_paths=["calc.py"]), "both allowed and protected"),
            (f"{SMALL_FIX}/case.json", lambda v: v.update(allowed_write_paths=["../calc.py"]), "inside the fixture repository"),
            (f"{SMALL_FIX}/case.json", lambda v: v.update(validation_commands=[[]]), "validation_commands[0] must be a list"),
            (f"{SMALL_FIX}/case.json", lambda v: v.update(timeout_seconds=True), "timeout_seconds must be an integer"),
            (f"{CROSS_FILE}/case.json", lambda v: v.update(holdout="withheld"), "share one holdout status"),
        ):
            with self.subTest(fragment=fragment):
                original = (self.root / relative).read_bytes()
                edit_json(self.root, relative, change)
                self.assert_refused(fragment)
                (self.root / relative).write_bytes(original)

    def write_profile_catalog(self, asset_path: str) -> dict:
        """Install a one-revision catalog and return a selection of that revision."""

        write_json(self.root, "docs/agent/harness-instructions.json", {
            "schema_version": 1,
            "governing_sources": [],
            "supplemental_revisions": [{
                "id": "small-change",
                "revision": "v1",
                "content_digest": sha(PROFILE_ADVICE),
                "applicability": {"task_types": ["implementation"], "model_selector": None},
                "introduction_reason": "Synthetic revision for the resolver tests.",
                "failure_case_references": ["synthetic"],
                "review_evidence": {
                    "comparison_protocol_digest": sha(b"protocol"),
                    "comparison_report_digest": sha(b"report"),
                    "evidence_digests": [sha(b"evidence")],
                },
                "status": "active",
            }],
        })
        (self.root / asset_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / asset_path).write_bytes(PROFILE_ADVICE)
        return {
            "schema_version": 1,
            "selections": [{
                "id": "small-change",
                "revision": "v1",
                "content_digest": sha(PROFILE_ADVICE),
                "asset_path": asset_path,
            }],
        }

    def select_profile(self, path: str) -> None:
        edit_json(self.root, REPLICA, lambda v: v.update(harness_profile_selection={"path": path}))

    def test_harness_profile_selection_is_validated_and_its_assets_are_bound(self) -> None:
        advice = "docs/agent/advice/small-change.md"
        write_json(self.root, "evals/profiles/small-change.json", self.write_profile_catalog(advice))
        self.select_profile("evals/profiles/small-change.json")
        record = self.assert_resolves()
        current, replica = record["configurations"]
        selection = replica["harness_profile_selection"]
        self.assertEqual(selection["digest"], sha((self.root / "evals/profiles/small-change.json").read_bytes()))
        self.assertEqual(selection["catalog"]["digest"], sha((self.root / "docs/agent/harness-instructions.json").read_bytes()))
        self.assertEqual([item["id"] for item in selection["selected_revisions"]], ["small-change"])
        instructions = replica["dimensions"]["instructions"]
        self.assertEqual(instructions["harness_profile_selection_digest"], selection["digest"])
        self.assertEqual(instructions["instruction_asset_digests"][advice], sha(PROFILE_ADVICE))
        self.assertIn("evals/prompts/task-frame-v1.md", instructions["instruction_asset_digests"])
        self.assertIsNone(current["dimensions"]["instructions"]["harness_profile_selection_digest"])
        protocol = comparison.parse_protocol(str(self.output / "protocol.json"))
        self.assertEqual(protocol["comparisons"][0]["axis"], "instructions")

    def test_repository_profile_selection_path_is_accepted(self) -> None:
        self.write_profile_catalog("docs/agent/advice/small-change.md")
        write_json(self.root, "docs/agent/harness-profile.json", {"schema_version": 1, "selections": []})
        self.select_profile("docs/agent/harness-profile.json")
        record = self.assert_resolves()
        replica = record["configurations"][1]
        self.assertEqual(replica["harness_profile_selection"]["selected_revisions"], [])
        self.assertEqual(
            replica["dimensions"]["instructions"]["harness_profile_selection_digest"],
            sha((self.root / "docs/agent/harness-profile.json").read_bytes()),
        )

    def test_invalid_harness_profile_selections_are_refused(self) -> None:
        advice = "docs/agent/advice/small-change.md"
        valid = self.write_profile_catalog(advice)
        self.select_profile("evals/profiles/selection.json")
        unknown = json.loads(json.dumps(valid))
        unknown["selections"][0]["revision"] = "v2"
        drifted = json.loads(json.dumps(valid))
        drifted["selections"][0]["content_digest"] = sha(b"other advice")
        for document, fragment in (
            ({"schema_version": 1, "selections": [1]}, "refused by check-harness-profile.py"),
            (unknown, "unknown supplemental revision"),
            (drifted, "selection digest does not match catalog"),
            ({"schema_version": 1, "selections": {}}, "unsupported profile schema"),
        ):
            with self.subTest(fragment=fragment):
                write_json(self.root, "evals/profiles/selection.json", document)
                self.assert_refused(fragment)
        write_json(self.root, "evals/profiles/selection.json", valid)
        (self.root / advice).write_bytes(b"changed advice\n")
        self.assert_refused("supplemental asset digest mismatch")

    def test_selection_paths_stay_confined(self) -> None:
        self.write_profile_catalog("docs/agent/advice/small-change.md")
        write_json(self.root, "docs/agent/other-profile.json", {"schema_version": 1, "selections": []})
        self.select_profile("docs/agent/other-profile.json")
        self.assert_refused("must name a file inside evals/")
        write_json(self.root, "evals/profiles/overlap.json", self.write_profile_catalog("evals/prompts/advice.md"))
        edit_json(self.root, REPLICA, lambda v: v.update(
            instruction_assets=["evals/prompts/task-frame-v1.md", "evals/prompts/advice.md"],
            harness_profile_selection={"path": "evals/profiles/overlap.json"},
        ))
        self.assert_refused("names Harness Profile assets as instruction_assets too")


class BaselineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.count = 0

    def build(self, files) -> str:
        self.count += 1
        return definitions.build_fixture_baseline(
            files, self.base / f"{self.count}.git", self.base / f"scratch-{self.count}"
        )

    def git(self, repository: Path, *arguments: str) -> str:
        return subprocess.run(
            ["git", f"--git-dir={repository}", *arguments],
            capture_output=True, text=True, check=True,
            env=dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull),
        ).stdout

    def test_fixed_tree_yields_the_pinned_commit(self) -> None:
        self.assertEqual(self.build(PINNED_TREE), PINNED_COMMIT)
        self.assertEqual(self.build(list(reversed(PINNED_TREE))), PINNED_COMMIT)
        commit = self.git(self.base / "1.git", "cat-file", "-p", PINNED_COMMIT)
        identity = definitions.BASELINE_IDENTITY
        self.assertIn(f"author {identity['author']} {identity['timestamp']}\n", commit)
        self.assertIn(f"committer {identity['committer']} {identity['timestamp']}\n", commit)
        self.assertNotIn("parent ", commit)
        modes = {line.split()[0] for line in self.git(self.base / "1.git", "ls-tree", "-r", PINNED_COMMIT).splitlines()}
        self.assertEqual(modes, {"100644"})

    def test_host_modes_and_times_do_not_change_the_commit(self) -> None:
        tree = self.base / "tree"
        for mode, stamp in ((0o644, 1_000_000_000), (0o755, 1_700_000_000)):
            with self.subTest(mode=oct(mode)):
                if tree.exists():
                    shutil.rmtree(tree)
                for path, data in PINNED_TREE:
                    target = tree / "repository" / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                    os.chmod(target, mode)
                    os.utime(target, (stamp, stamp))
                files = definitions.read_fixture_tree(tree, "repository", "fixture")
                self.assertEqual(self.build(files), PINNED_COMMIT)

    def test_one_changed_byte_changes_the_commit(self) -> None:
        changed = [("pkg/mod.py", b"VALUE = 2\n"), ("README", b"fixture\n")]
        renamed = [("pkg/mod2.py", b"VALUE = 1\n"), ("README", b"fixture\n")]
        commits = {self.build(PINNED_TREE), self.build(changed), self.build(renamed)}
        self.assertEqual(len(commits), 3)

    def test_existing_destination_is_refused(self) -> None:
        (self.base / "taken.git").mkdir()
        with self.assertRaisesRegex(definitions.DefinitionError, "already exists"):
            definitions.build_fixture_baseline(PINNED_TREE, self.base / "taken.git", self.base / "s")


class ResolveTest(ResolverFixture):
    def test_one_declared_tuning_use_invalidates_the_whole_fresh_holdout(self) -> None:
        originals = {}
        for reference in (SMALL_FIX, CROSS_FILE):
            edit_json(self.root, f"{reference}/case.json", lambda case: case.update(holdout="withheld"))
            originals[reference] = (self.root / reference / "case.json").read_bytes()
        manifest_path = "evals/tuning-use/earlier.json"
        write_json(self.root, manifest_path, {
            "schema_version": 1,
            "record_type": "declared_tuning_use_manifest",
            "declared_only": True,
            "uses": [{
                "case_id": read_json(self.root, f"{SMALL_FIX}/case.json")["case_id"],
                "experiment_id": "earlier-evaluation",
                "run_id": "run-001",
                "experiment_record_digest": sha(b"earlier frozen record"),
                "execution_record_digest": sha(b"earlier execution record"),
            }],
        })
        edit_json(self.root, EXPERIMENT, lambda experiment: experiment.update(tuning_use={
            "path": manifest_path,
            "digest": sha((self.root / manifest_path).read_bytes()),
        }))
        resolved = self.assert_resolves()
        self.assertEqual(resolved["holdout_status"], "used_for_tuning")
        self.assertEqual(read_json(self.output, "protocol.json")["freeze"]["holdout_status"], "used_for_tuning")
        self.assertEqual([case["holdout"] for case in resolved["cases"]], ["withheld", "withheld"])
        for reference, original in originals.items():
            self.assertEqual((self.root / reference / "case.json").read_bytes(), original)

    def pin_tuning_manifest(self, uses: list[dict], **changes) -> None:
        relative = "evals/tuning-use/selected.json"
        payload = {
            "schema_version": 1, "record_type": "declared_tuning_use_manifest",
            "declared_only": True, "uses": uses,
        }
        payload.update(changes)
        write_json(self.root, relative, payload)
        edit_json(self.root, EXPERIMENT, lambda item: item.update(tuning_use={
            "path": relative, "digest": sha((self.root / relative).read_bytes()),
        }))

    def tuning_statement(self, case_id: str, run_id: str = "run-001") -> dict:
        return {
            "case_id": case_id, "experiment_id": "prior-evaluation", "run_id": run_id,
            "experiment_record_digest": sha(b"prior frozen record"),
            "execution_record_digest": sha(run_id.encode()),
        }

    def test_maximal_nonmatching_declarations_do_not_invalidate_selected_cases(self) -> None:
        for reference in (SMALL_FIX, CROSS_FILE):
            edit_json(self.root, f"{reference}/case.json", lambda case: case.update(holdout="withheld"))
        self.pin_tuning_manifest([
            self.tuning_statement(f"unselected-{index:03d}") for index in range(64)
        ])
        self.assert_resolves()
        self.assertEqual(read_json(self.output, "protocol.json")["freeze"]["holdout_status"], "withheld")

    def test_renamed_cases_require_all_four_declared_input_digests(self) -> None:
        for reference in (SMALL_FIX, CROSS_FILE):
            edit_json(self.root, f"{reference}/case.json", lambda case: case.update(holdout="withheld"))
        original = self.assert_resolves()
        frozen = next(case for case in original["cases"] if case["case_id"] == "small-fix")
        content = {
            "task_digest": frozen["task"]["digest"],
            "acceptance_digest": frozen["acceptance"]["digest"],
            "fixture_tree_digest": frozen["fixture_tree"]["digest"],
            "validation_commands_digest": frozen["validation_commands_digest"],
        }
        original_artifacts = snapshot(self.output)
        original_definition = read_json(self.root, EXPERIMENT)
        reference = SMALL_FIX.removeprefix("evals/cases/")
        renamed = f"{frozen['suite']}/small-fix-renamed"
        shutil.copytree(self.root / SMALL_FIX, self.root / "evals/cases" / renamed)
        edit_json(self.root, f"evals/cases/{renamed}/case.json", lambda case: case.update(case_id="small-fix-renamed"))
        variants = [(None, False, True)]
        variants.extend((field, False, False) for field in content)
        variants.extend((("legacy", False, False), ("task_digest", True, True)))
        for index, (changed, same_id, matches) in enumerate(variants):
            with self.subTest(changed=changed, same_id=same_id):
                entry = self.tuning_statement("small-fix")
                if changed != "legacy":
                    identity = dict(content)
                    if changed is not None:
                        identity[changed] = sha(f"other original {changed}".encode())
                    entry["case_content_identity"] = identity
                manifest_path = f"evals/tuning-use/content-{index}.json"
                write_json(self.root, manifest_path, {
                    "schema_version": 1, "record_type": "declared_tuning_use_manifest",
                    "declared_only": True, "uses": [entry],
                })
                identifier = f"content-check-{index}"
                experiment = f"evals/experiments/{identifier}.json"
                write_json(self.root, experiment, dict(
                    original_definition, experiment_id=identifier,
                    cases=[renamed if item == reference and not same_id else item for item in original_definition["cases"]],
                    tuning_use={"path": manifest_path, "digest": sha((self.root / manifest_path).read_bytes())},
                ))
                resolved = self.resolve(experiment)
                self.assertEqual(resolved.returncode, 0, resolved.stderr)
                output = self.root / ".agent-artifacts/evaluations" / identifier
                record = read_json(output, "experiment.json")
                expected = "used_for_tuning" if matches else "withheld"
                self.assertEqual(record["holdout_status"], expected)
                self.assertEqual(read_json(output, "protocol.json")["freeze"]["holdout_status"], expected)
                self.assertTrue(record["tuning_use"]["declared_only"])
        self.assertEqual(snapshot(self.output), original_artifacts)

    def test_invalid_declarations_refuse_before_any_frozen_output(self) -> None:
        entry = self.tuning_statement("small-fix")
        content = {
            field: sha(field.encode())
            for field in ("task_digest", "acceptance_digest", "fixture_tree_digest", "validation_commands_digest")
        }
        invalid = [
            ([], {}),
            ([entry] * 2, {}),
            ([self.tuning_statement("small-fix", f"run-{index:03d}") for index in range(65)], {}),
            ([entry], {"declared_only": False}),
            ([entry], {"schema_version": True}),
            ([dict(entry, case_id="case/escape")], {}),
            ([dict(entry, execution_record_digest="sha256:" + "A" * 64)], {}),
        ]
        invalid.append(([entry, dict(entry, case_content_identity=content)], {}))
        for malformed in (
            None, [], {}, {"task_digest": content["task_digest"]},
            dict(content, extra=sha(b"extra")),
            dict(content, task_digest="sha256:" + "A" * 64),
            dict(content, validation_commands_digest=None),
        ):
            invalid.append(([dict(entry, case_content_identity=malformed)], {}))
        for uses, changes in invalid:
            with self.subTest(uses=uses, changes=changes):
                self.pin_tuning_manifest(uses, **changes)
                before = snapshot(self.root)
                refused = self.resolve()
                self.assertEqual(refused.returncode, 1, refused.stdout)
                self.assertEqual(refused.stdout, "")
                self.assertEqual(snapshot(self.root), before)
                self.assertFalse(self.output.exists())

    def test_tuning_manifest_aliases_and_byte_drift_refuse_without_output(self) -> None:
        for alias in ("symlink", "hardlink", "byte-drift", "oversized"):
            with self.subTest(alias=alias):
                self.pin_tuning_manifest([self.tuning_statement("small-fix")])
                selected = self.root / "evals/tuning-use/selected.json"
                if alias in ("symlink", "hardlink"):
                    original = self.root / f"evals/tuning-use/original-{alias}.json"
                    original.write_bytes(selected.read_bytes())
                    selected.unlink()
                    if alias == "symlink":
                        selected.symlink_to(original.name)
                    else:
                        os.link(original, selected)
                elif alias == "byte-drift":
                    selected.write_bytes(selected.read_bytes() + b" ")
                else:
                    selected.write_bytes(b" " * 65537)
                    edit_json(self.root, EXPERIMENT, lambda item: item["tuning_use"].update(digest=sha(selected.read_bytes())))
                before = snapshot(self.root)
                refused = self.resolve()
                self.assertEqual(refused.returncode, 1, refused.stdout)
                self.assertEqual(refused.stdout, "")
                self.assertEqual(snapshot(self.root), before)
                self.assertFalse(self.output.exists())
                selected.unlink()

    def test_invalid_tuning_identifier_is_not_reflected_in_diagnostics(self) -> None:
        private_value = "malformed/private-value-marker"
        self.pin_tuning_manifest([self.tuning_statement(private_value)])
        refused = self.resolve()
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertEqual(refused.stdout, "")
        self.assertNotIn(private_value, refused.stderr)
        self.assertFalse(self.output.exists())

    def test_changed_warm_cache_input_refuses_before_rewriting_frozen_records(self) -> None:
        cache = make_cache_snapshot(self.root)
        edit_json(self.root, ENVIRONMENT, lambda environment: environment.update(cache_policy="warm_snapshot", cache_snapshot=cache))
        resolved = self.resolve()
        self.assertEqual(resolved.returncode, 0, resolved.stderr)
        before = snapshot(self.output)
        (self.root / cache["path"] / "seed").write_bytes(b"changed-input\n")
        refused = self.resolve()
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertEqual(snapshot(self.output), before)

    def test_cache_snapshot_accepts_the_exact_file_and_total_byte_limits(self) -> None:
        megabyte = b"x" * (1024 * 1024)
        files = {f"large-{index}": megabyte for index in range(7)}
        files["remainder"] = megabyte[:-56]
        files.update({f"small-{index}": b"x" for index in range(56)})
        cache = make_cache_snapshot(self.root, files)
        edit_json(self.root, ENVIRONMENT, lambda item: item.update(cache_policy="warm_snapshot", cache_snapshot=cache))
        record = self.assert_resolves()
        selected = record["environments"][0]["cache_snapshot"]
        self.assertEqual((selected["file_count"], selected["total_bytes"]), (64, 8 * 1024 * 1024))

    def test_cache_snapshot_accepts_one_file_above_the_fixture_file_limit(self) -> None:
        files = {"bin/tool": b"x" * 5_445_512, "seed": b"fixed-start\n"}
        cache = make_cache_snapshot(self.root, files)
        edit_json(self.root, ENVIRONMENT, lambda item: item.update(cache_policy="warm_snapshot", cache_snapshot=cache))
        record = self.assert_resolves()
        selected = record["environments"][0]["cache_snapshot"]
        self.assertEqual(selected["total_bytes"], sum(len(data) for data in files.values()))
        self.assertNotIn("executable_paths", selected)

    def test_cache_snapshot_executable_paths_are_frozen_in_the_record(self) -> None:
        cache = make_cache_snapshot(self.root, {"bin/tool": b"tool-bytes", "seed": b"fixed-start\n"})
        cache["executable_paths"] = ["bin/tool"]
        edit_json(self.root, ENVIRONMENT, lambda item: item.update(cache_policy="warm_snapshot", cache_snapshot=cache))
        record = self.assert_resolves()
        selected = record["environments"][0]["cache_snapshot"]
        self.assertEqual(selected["executable_paths"], ["bin/tool"])
        self.assertEqual(selected["digest"], cache["digest"])

    def test_cache_snapshot_executable_paths_are_validated(self) -> None:
        variants = (
            ["missing"], ["seed", "seed"], ["../seed"], ["seed", 42], "seed", [], [42],
        )
        for value in variants:
            with self.subTest(value=value):
                shutil.rmtree(self.root / "evals/cache-snapshots", ignore_errors=True)
                cache = make_cache_snapshot(self.root)
                cache["executable_paths"] = value
                edit_json(self.root, ENVIRONMENT, lambda item: item.update(cache_policy="warm_snapshot", cache_snapshot=cache))
                refused = self.resolve()
                self.assertEqual(refused.returncode, 1, refused.stdout)
                self.assertFalse(self.output.exists())

    def test_unsafe_or_oversized_cache_trees_never_produce_frozen_records(self) -> None:
        megabyte = b"x" * (1024 * 1024)
        cases = {
            "private": {"auth.json": b"synthetic-private-value"},
            "symlink": {"seed": b"same", "extra": b"same"},
            "hardlink": {"seed": b"same", "extra": b"same"},
            "files": {f"file-{index}": b"x" for index in range(65)},
            "file-bytes": {"seed": b"x" * (8 * 1024 * 1024 + 1)},
            "total-bytes": {f"file-{index}": megabyte for index in range(9)},
            "depth": {"directory/" * 17 + "seed": b"x"},
            "entries": {f"branch-{index}/" + "directory/" * 8 + "seed": b"x" for index in range(64)},
        }
        for name, files in cases.items():
            with self.subTest(boundary=name):
                shutil.rmtree(self.root / "evals/cache-snapshots", ignore_errors=True)
                cache = make_cache_snapshot(self.root, files)
                directory = self.root / cache["path"]
                if name in ("symlink", "hardlink"):
                    (directory / "extra").unlink()
                    if name == "symlink":
                        (directory / "extra").symlink_to("seed")
                    else:
                        os.link(directory / "seed", directory / "extra")
                edit_json(self.root, ENVIRONMENT, lambda item: item.update(cache_policy="warm_snapshot", cache_snapshot=cache))
                refused = self.resolve()
                self.assertEqual(refused.returncode, 1, refused.stdout)
                self.assertFalse(self.output.exists())

    def test_cold_environment_does_not_accept_snapshot_configuration(self) -> None:
        cache = make_cache_snapshot(self.root)
        edit_json(self.root, ENVIRONMENT, lambda item: item.update(cache_snapshot=cache))
        refused = self.resolve()
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertFalse(self.output.exists())

    def test_record_binds_the_digest_of_every_input(self) -> None:
        record = self.assert_resolves()
        self.assertEqual(sorted(os.listdir(self.output)), ["experiment.json", "matrix.json", "protocol.json"])
        root = self.root
        self.assertEqual(record["definition"], {"path": EXPERIMENT, "digest": sha((root / EXPERIMENT).read_bytes())})
        self.assertEqual(record["capability_registry"], {"path": REGISTRY, "digest": sha((root / REGISTRY).read_bytes())})
        self.assertEqual([case["case_id"] for case in record["cases"]], ["small-fix", "cross-file-change"])
        for case, directory in zip(record["cases"], (SMALL_FIX, CROSS_FILE)):
            definition = read_json(root, f"{directory}/case.json")
            self.assertEqual(case["definition"]["digest"], sha((root / directory / "case.json").read_bytes()))
            self.assertEqual(case["task"]["digest"], sha((root / directory / "task.md").read_bytes()))
            self.assertEqual(case["acceptance"]["digest"], sha((root / directory / "acceptance.md").read_bytes()))
            self.assertEqual(case["validation_commands_digest"], canonical(definition["validation_commands"]))
            members = sorted(
                path.relative_to(root / directory / "repository").as_posix()
                for path in (root / directory / "repository").rglob("*") if path.is_file()
            )
            manifest = [
                {"path": member, "digest": sha((root / directory / "repository" / member).read_bytes())}
                for member in members
            ]
            self.assertEqual(case["fixture_tree"]["files"], manifest)
            self.assertEqual(case["fixture_tree"]["digest"], canonical(manifest))
            self.assertEqual(case["repository_baseline"], f"sha256:{case['baseline_commit']}")
        frame = sha((root / "evals/prompts/task-frame-v1.md").read_bytes())
        for configuration, relative in zip(record["configurations"], (CONFIGURATION, REPLICA)):
            self.assertEqual(configuration["definition"]["digest"], sha((root / relative).read_bytes()))
            self.assertEqual(configuration["instruction_assets"], [{"path": "evals/prompts/task-frame-v1.md", "digest": frame}])
            dimensions = configuration["dimensions"]
            self.assertEqual(dimensions["capability_registry_digest"], record["capability_registry"]["digest"])
            self.assertEqual(dimensions["environment_configuration_digest"], sha((root / ENVIRONMENT).read_bytes()))
        environment = record["environments"][0]
        self.assertEqual(environment["definition"]["digest"], sha((root / ENVIRONMENT).read_bytes()))
        self.assertEqual(
            (environment["sandbox"], environment["network"], environment["cache_policy"], environment["cpu_limit"], environment["memory_limit"]),
            ("bubblewrap", "shared_for_provider", "cold", "uncontrolled", "uncontrolled"),
        )
        self.assertEqual(record["comparison_command"]["digest"], sha(COMPARISON.read_bytes()))
        self.assertEqual(record["protocol"]["digest"], sha((self.output / "protocol.json").read_bytes()))
        self.assertEqual(record["matrix"]["digest"], sha((self.output / "matrix.json").read_bytes()))

    def test_changed_input_changes_its_bound_digest(self) -> None:
        first = self.assert_resolves()
        shutil.rmtree(self.root / ".agent-artifacts")
        path = self.root / CROSS_FILE / "repository/limits.py"
        path.write_bytes(path.read_bytes() + b"# changed\n")
        (self.root / SMALL_FIX / "acceptance.md").write_text("# Acceptance\n\n- changed\n")
        second = self.assert_resolves()
        self.assertEqual(first["cases"][0]["baseline_commit"], second["cases"][0]["baseline_commit"])
        self.assertNotEqual(first["cases"][0]["acceptance"]["digest"], second["cases"][0]["acceptance"]["digest"])
        self.assertNotEqual(first["cases"][1]["fixture_tree"]["digest"], second["cases"][1]["fixture_tree"]["digest"])
        self.assertNotEqual(first["cases"][1]["baseline_commit"], second["cases"][1]["baseline_commit"])

    def test_existing_experiment_directory_is_refused(self) -> None:
        self.assert_resolves()
        before = snapshot(self.root)
        result = self.resolve()
        self.assertEqual(result.returncode, 1)
        self.assertIn("experiment directory already exists", result.stderr)
        self.assertEqual(snapshot(self.root), before)

        shutil.rmtree(self.output)
        self.output.mkdir()
        result = self.resolve()
        self.assertEqual(result.returncode, 1)
        self.assertIn("experiment directory already exists", result.stderr)
        self.assertEqual(os.listdir(self.output), [])

    def test_symlinked_output_ancestor_is_refused(self) -> None:
        elsewhere = Path(self.temporary.name) / "elsewhere"
        elsewhere.mkdir()
        os.symlink(elsewhere, self.root / ".agent-artifacts")
        result = self.resolve()
        self.assertEqual(result.returncode, 1)
        self.assertIn("not a plain directory", result.stderr)
        self.assertEqual(os.listdir(elsewhere), [])

    def test_protocol_is_accepted_by_the_comparison_parser(self) -> None:
        record = self.assert_resolves()
        parsed = comparison.parse_protocol(str(self.output / "protocol.json"))
        self.assertEqual(parsed["schema_version"], 2)
        protocol = read_json(self.output, "protocol.json")
        for declared, resolved in zip(protocol["configurations"], record["configurations"]):
            self.assertEqual(declared["configuration_digest"], canonical(declared["dimensions"]))
            self.assertEqual(declared["configuration_digest"], resolved["configuration_digest"])
            self.assertEqual(declared["dimensions"], resolved["dimensions"])
        self.assertEqual(protocol["configurations"][0]["dimensions"], protocol["configurations"][1]["dimensions"])
        self.assertEqual(parsed["comparisons"][0]["classification"], "replication")
        self.assertEqual(
            [case["repository_baseline"] for case in protocol["cases"]],
            [case["repository_baseline"] for case in record["cases"]],
        )
        self.assertEqual({case["fixture_kind"] for case in protocol["cases"]}, {"synthetic"})
        self.assertEqual(protocol["freeze"]["holdout_status"], "used_for_tuning")
        self.assertIsNone(protocol["freeze"]["ordering_evidence"])

    def test_two_different_configurations_resolve_to_a_single_axis_comparison(self) -> None:
        edit_json(self.root, REPLICA, lambda v: v.update(model="gpt-5.6-luna"))
        self.assert_resolves()
        parsed = comparison.parse_protocol(str(self.output / "protocol.json"))
        entry = parsed["comparisons"][0]
        self.assertEqual((entry["classification"], entry["axis"]), ("single_axis_effect", "model"))
        digests = [item["configuration_digest"] for item in parsed["configurations"].values()]
        self.assertEqual(len(set(digests)), 2)

    def test_instruction_asset_order_changes_the_configuration_identity(self) -> None:
        # The prompt concatenates the assets in declared order, so two
        # configurations holding the same assets in opposite orders are
        # different configurations, not a replication pair.
        (self.root / "evals/prompts/advice.md").write_text(
            "# Advice\n\n- Keep changes small.\n", encoding="utf-8"
        )
        assets = ["evals/prompts/task-frame-v1.md", "evals/prompts/advice.md"]
        edit_json(self.root, CONFIGURATION, lambda v: v.update(instruction_assets=assets))
        edit_json(self.root, REPLICA, lambda v: v.update(instruction_assets=list(reversed(assets))))
        record = self.assert_resolves()
        current, replica = record["configurations"]
        self.assertEqual(
            current["dimensions"]["instructions"]["instruction_asset_digests"],
            replica["dimensions"]["instructions"]["instruction_asset_digests"],
        )
        self.assertEqual(current["dimensions"]["instructions"]["instruction_asset_order"], assets)
        self.assertEqual(
            replica["dimensions"]["instructions"]["instruction_asset_order"], list(reversed(assets))
        )
        self.assertNotEqual(current["configuration_digest"], replica["configuration_digest"])
        parsed = comparison.parse_protocol(str(self.output / "protocol.json"))
        entry = parsed["comparisons"][0]
        self.assertEqual(
            (entry["classification"], entry["axis"]), ("single_axis_effect", "instructions")
        )

    def cells(self) -> list[tuple]:
        matrix = read_json(self.output, "matrix.json")
        return [(run["repetition"], run["case_id"], run["configuration_id"]) for run in matrix["runs"]]

    def test_balanced_ordering_alternates_the_first_configuration(self) -> None:
        self.assert_resolves()
        a, b = "codex-current", "codex-current-replica"
        self.assertEqual(self.cells(), [
            (1, "small-fix", a), (1, "small-fix", b), (1, "cross-file-change", a), (1, "cross-file-change", b),
            (2, "small-fix", b), (2, "small-fix", a), (2, "cross-file-change", b), (2, "cross-file-change", a),
        ])
        matrix = read_json(self.output, "matrix.json")
        self.assertEqual(matrix["run_count"], 8)
        self.assertEqual([run["order"] for run in matrix["runs"]], list(range(1, 9)))
        self.assertEqual(len({run["run_id"] for run in matrix["runs"]}), 8)
        record = read_json(self.output, "experiment.json")
        baselines = {case["case_id"]: case["repository_baseline"] for case in record["cases"]}
        for run in matrix["runs"]:
            self.assertEqual(run["repository_baseline"], baselines[run["case_id"]])

    def test_declared_ordering_keeps_the_declared_order(self) -> None:
        edit_json(self.root, EXPERIMENT, lambda v: v.update(ordering="declared"))
        self.assert_resolves()
        a, b = "codex-current", "codex-current-replica"
        self.assertEqual(self.cells(), [
            (1, "small-fix", a), (1, "small-fix", b), (1, "cross-file-change", a), (1, "cross-file-change", b),
            (2, "small-fix", a), (2, "small-fix", b), (2, "cross-file-change", a), (2, "cross-file-change", b),
        ])

    def test_balanced_ordering_rotates_three_configurations(self) -> None:
        third = read_json(self.root, REPLICA)
        third["configuration_id"] = "codex-third"
        write_json(self.root, "evals/configurations/codex-third.json", third)

        def change(value):
            value["cases"] = ["coding-core-dev/small-fix"]
            value["configurations"].append("codex-third")
            value["repetitions"] = 3
            value["budget"] = {"max_total_runs": 9, "max_elapsed_seconds": 5400}

        edit_json(self.root, EXPERIMENT, change)
        self.assert_resolves()
        a, b, c = "codex-current", "codex-current-replica", "codex-third"
        self.assertEqual([cell[2] for cell in self.cells()], [a, b, c, b, c, a, c, a, b])

    def test_run_ids_stay_unique_when_ids_contain_hyphens(self) -> None:
        # Joining these ids with hyphens would name (a, b-c) and (a-b, c) alike.
        for case_id in ("a", "a-b"):
            directory = self.root / "evals/cases/coding-core-dev" / case_id
            shutil.copytree(self.root / SMALL_FIX, directory)
            edit_json(self.root, f"evals/cases/coding-core-dev/{case_id}/case.json", lambda v, c=case_id: v.update(case_id=c))
        for configuration_id in ("b-c", "c"):
            value = read_json(self.root, CONFIGURATION)
            value["configuration_id"] = configuration_id
            write_json(self.root, f"evals/configurations/{configuration_id}.json", value)
        edit_json(self.root, EXPERIMENT, lambda v: v.update(
            cases=["coding-core-dev/a", "coding-core-dev/a-b"],
            configurations=["b-c", "c"],
            comparisons=[{"comparison_id": "hyphens", "baseline": "b-c", "candidate": "c"}],
        ))
        self.assert_resolves()
        runs = read_json(self.output, "matrix.json")["runs"]
        self.assertEqual(len(runs), 8)
        self.assertEqual(len({run["run_id"] for run in runs}), 8)
        self.assertEqual(len(set(self.cells())), 8)

    def test_budget_refusals_happen_before_any_write(self) -> None:
        original = (self.root / EXPERIMENT).read_bytes()
        for change, fragment in (
            (lambda v: v["budget"].update(max_total_runs=7), "exceeds the declared budget of 7 runs"),
            (lambda v: v["budget"].update(max_elapsed_seconds=5999), "worst-case elapsed time of 6000 seconds"),
            (
                lambda v: v.update(cases=["coding-core-dev/small-fix"], repetitions=7, budget={"max_total_runs": 100, "max_elapsed_seconds": 100000}),
                "needs 71 comparison input files",
            ),
        ):
            with self.subTest(fragment=fragment):
                edit_json(self.root, EXPERIMENT, change)
                self.assert_refused(fragment)
                (self.root / EXPERIMENT).write_bytes(original)

    def test_largest_matrix_that_fits_one_comparison_resolves(self) -> None:
        edit_json(self.root, EXPERIMENT, lambda v: v.update(
            cases=["coding-core-dev/small-fix"], repetitions=6,
            budget={"max_total_runs": 12, "max_elapsed_seconds": 7200},
        ))
        self.assert_resolves()
        matrix = read_json(self.output, "matrix.json")
        self.assertEqual(matrix["run_count"], 12)
        self.assertEqual(matrix["limits"]["comparison_input_files"], 61)
        self.assertLessEqual(61, comparison.MAX_INPUT_FILES)

    def test_recheck_ignores_unselected_nonregular_inputs_without_writes(self) -> None:
        record = self.assert_resolves()
        before = snapshot(self.root)
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        previous_bytecode = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            from project_workflow import agent_eval_execution as execution
        finally:
            sys.dont_write_bytecode = previous_bytecode

        pipes = (
            self.root / "evals/cases/unselected.pipe",
            self.root / "docs/agent/unselected.pipe",
        )
        for path in pipes:
            os.mkfifo(path, 0o600)
        try:
            context = execution.recheck_resolved(self.root, EXPERIMENT, ROOT)
        finally:
            for path in pipes:
                path.unlink()

        self.assertEqual(context["record"], record)
        self.assertEqual(context["runs"], read_json(self.output, "matrix.json")["runs"])
        self.assertEqual(set(context["cases"]), {"small-fix", "cross-file-change"})
        self.assertEqual(snapshot(self.root), before)


# The child installs an audit hook before running the command, so every socket,
# process launch and file-system mutation the resolver performs is observed.
AUDIT_CHILD = r"""
import json, os, runpy, sys
command, log, *arguments = sys.argv[1:]
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
events = []
recording = True
def text(value):
    return os.fsdecode(value) if isinstance(value, (str, bytes, os.PathLike)) else repr(value)
def hook(event, args):
    if not recording:
        return
    if event.startswith("socket."):
        events.append(["socket", event])
    elif event == "subprocess.Popen":
        events.append(["popen", text(args[0]), [text(item) for item in args[1]]])
    elif event in ("os.exec", "os.posix_spawn", "os.spawn", "os.system", "os.fork", "os.forkpty"):
        events.append(["process", event])
    elif event == "open":
        path, mode, flags = args
        writes = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
            isinstance(flags, int) and flags & WRITE_FLAGS
        )
        if writes and not isinstance(path, int):
            events.append(["write", os.path.abspath(text(path))])
    elif event in ("os.mkdir", "os.remove", "os.rmdir", "os.rename", "os.replace", "os.symlink",
                   "os.link", "os.chmod", "os.truncate", "shutil.rmtree", "os.utime"):
        # A dir_fd-relative operation belongs to an enclosing shutil.rmtree,
        # whose own event records the absolute tree it removes.
        if event in ("os.remove", "os.rmdir") and args[1] not in (None, -1):
            return
        if event == "os.mkdir" and args[2] not in (None, -1):
            return
        for item in args[:2] if event in ("os.rename", "os.replace", "os.link", "os.symlink") else args[:1]:
            if not isinstance(item, int) and item is not None:
                events.append(["mutate", event, os.path.abspath(text(item))])
sys.addaudithook(hook)
sys.argv = [command, *arguments]
status = 0
try:
    runpy.run_path(command, run_name="__main__")
except SystemExit as exc:
    status = exc.code if isinstance(exc.code, int) else 1
recording = False
with open(log, "w", encoding="utf-8") as stream:
    json.dump({"status": status, "events": events}, stream)
"""


class NoExecutionBoundaryTest(ResolverFixture):
    def test_resource_resolution_reads_controller_bytes_without_executing_them(self) -> None:
        edit_json(self.root, ENVIRONMENT, make_controlled_environment)
        for relative in TOOL_SOURCES:
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, self.root / relative)
        marker = Path(self.temporary.name) / "controller-imported-during-resolve"
        controller = self.root / "scripts/project_workflow/cgroup_resources.py"
        controller.write_text("from pathlib import Path\nPath(" + repr(str(marker)) + ").write_text('executed')\n")
        result = subprocess.run(
            [sys.executable, str(self.root / "scripts/agent-eval.py"), "resolve", EXPERIMENT, "--root", str(self.root)],
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(marker.exists())

    def test_resolve_launches_no_model_opens_no_socket_and_writes_only_its_directory(self) -> None:
        sandbox = Path(self.temporary.name)
        for relative in TOOL_SOURCES:
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, self.root / relative)
        command = self.root / "scripts/agent-eval.py"
        home = sandbox / "home"
        home.mkdir()
        fake_bin = sandbox / "bin"
        fake_bin.mkdir()
        marker = sandbox / "model-launched"
        for name in ("codex", "opencode"):
            fake = fake_bin / name
            fake.write_text(f"#!/bin/sh\ntouch '{marker}'\n")
            fake.chmod(0o755)
        child = sandbox / "audit_child.py"
        child.write_text(AUDIT_CHILD)
        log = sandbox / "audit.json"
        before = snapshot(self.root)
        # Bytecode caching stays at the interpreter default, so the boundary
        # covers every file running the real command would write.
        env = {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}
        env.update(PATH=f"{fake_bin}{os.pathsep}{os.environ.get('PATH', os.defpath)}", HOME=str(home))
        result = subprocess.run(
            [sys.executable, str(child), str(command), str(log), "resolve", EXPERIMENT],
            capture_output=True, text=True, env=env, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        audit = json.loads(log.read_text())
        self.assertEqual(audit["status"], 0, result.stderr)
        events = audit["events"]

        self.assertEqual([event for event in events if event[0] in ("socket", "process")], [])
        launches = [event for event in events if event[0] == "popen"]
        self.assertTrue(launches)
        self.assertEqual({event[1] for event in launches}, {"git"})
        self.assertFalse(marker.exists())

        output = str(self.output)
        allowed_ancestors = {str(self.root / ".agent-artifacts"), str(self.output.parent)}
        for event in events:
            if event[0] in ("write", "mutate"):
                path = event[-1]
                with self.subTest(event=event):
                    self.assertTrue(
                        path == output or path.startswith(output + os.sep)
                        or (event[0] == "mutate" and event[1] == "os.mkdir" and path in allowed_ancestors),
                        path,
                    )

        self.assertEqual(snapshot(self.root, exclude=self.output), {
            **before,
            ".agent-artifacts": snapshot(self.root)[".agent-artifacts"],
            ".agent-artifacts/evaluations": snapshot(self.root)[".agent-artifacts/evaluations"],
        })
        self.assertEqual(sorted(os.listdir(self.output)), ["experiment.json", "matrix.json", "protocol.json"])
        self.assertEqual(os.listdir(home), [])


class DevelopmentSuiteTest(unittest.TestCase):
    def run_validation(self, directory: Path, commands) -> list[int]:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        return [
            subprocess.run(command, cwd=directory, capture_output=True, env=env, timeout=120, check=False).returncode
            for command in commands
        ]

    def test_validation_fails_at_the_baseline_and_passes_with_a_reference_fix(self) -> None:
        for directory in (SMALL_FIX, CROSS_FILE, CHECKPOINT):
            case = read_json(ROOT, f"{directory}/case.json")
            with self.subTest(case=case["case_id"]), tempfile.TemporaryDirectory() as temporary:
                checkout = Path(temporary)
                for path, data in definitions.read_fixture_tree(ROOT, f"{directory}/repository", "fixture"):
                    (checkout / path).parent.mkdir(parents=True, exist_ok=True)
                    (checkout / path).write_bytes(data)
                self.assertTrue(any(self.run_validation(checkout, case["validation_commands"])))
                fixes = REFERENCE_FIXES[case["case_id"]]
                self.assertLessEqual(set(fixes), set(case["allowed_write_paths"]))
                for path, text in fixes.items():
                    (checkout / path).write_text(text)
                self.assertEqual(set(self.run_validation(checkout, case["validation_commands"])), {0})

    def test_suite_is_synthetic_and_used_for_tuning(self) -> None:
        for directory in (SMALL_FIX, CROSS_FILE, CHECKPOINT):
            case = read_json(ROOT, f"{directory}/case.json")
            self.assertEqual((case["fixture_kind"], case["holdout"]), ("synthetic", "used_for_tuning"))

    def test_replica_differs_only_in_configuration_id(self) -> None:
        current = read_json(ROOT, CONFIGURATION)
        replica = read_json(ROOT, REPLICA)
        self.assertEqual((current["model"], current["reasoning"]), ("gpt-5.6-terra", {"supported": True, "effort": "medium"}))
        self.assertNotEqual(current["configuration_id"], replica["configuration_id"])
        self.assertEqual(
            {key: value for key, value in current.items() if key != "configuration_id"},
            {key: value for key, value in replica.items() if key != "configuration_id"},
        )


# ---------------------------------------------------------------------------
# run: every frozen run once, in a fresh fixture clone under Bubblewrap

worker_backends = load_module(
    "test_agent_eval_worker_backends", ROOT / "scripts/project_workflow/worker_backends.py"
)

STAGED_SECRETS = {
    "access_token": "eyJhbGciOiJub25lIn0.eyJzdWIiOiJldmFsdWF0aW9uIn0.c2lnbmF0dXJlLWZvci10ZXN0",
    "refresh_token": "rt-evaluation-refresh-0123456789",
    "account_id": "acct-4f1c9a8e-evaluation-fixture",
}
UNSTAGED_KEY = "sk-" + "unstagedEvaluationKey0123456789"
REFRESHED_TOKEN = "rt-refreshed-during-the-run-9876543210"
EXPECTED_VARIABLES = {
    "CODEX_HOME", "HOME", "LANG", "LC_ALL", "PATH", "PYTHONPYCACHEPREFIX", "TMPDIR",
    "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME",
}
# Bubblewrap sets PWD to the clone it changes into; it carries no host value.
SANDBOX_SET_VARIABLES = {"PWD"}
RUN_ARTIFACTS = {"candidate.patch", "events.jsonl", "stderr.txt", "execution.json", "redaction-report.json"}
RUN_ARTIFACT_LIMIT = 8 * 1024 * 1024

# The fake Codex is copied into each run's scratch, so every behavior it needs
# is baked into its own source. It reports what it saw as one agent message.
FAKE_CODEX = r'''#!/usr/bin/python3
import glob, json, os, shlex, socket, subprocess, sys, time

BEHAVIOR = json.loads(BEHAVIOR_JSON)
if sys.argv[1:] == ["--version"]:
    print(BEHAVIOR.get("version", "codex-cli 0.0.0-fake"))
    sys.exit(0)
prompt = sys.stdin.read()
clone = sys.argv[sys.argv.index("--cd") + 1]
model = sys.argv[sys.argv.index("--model") + 1]
mode = BEHAVIOR.get("modes", {}).get(model, BEHAVIOR.get("mode", "complete"))

def emit(event):
    print(json.dumps(event), flush=True)

def message(text):
    emit({"type": "item.completed", "item": {"id": "m", "type": "agent_message", "text": text}})

def git(*args):
    result = subprocess.run(["git", "-C", clone, *args], capture_output=True, text=True)
    return result.stdout.strip()

if not BEHAVIOR.get("reviewer_trace") or not BEHAVIOR.get("missing_session"):
    emit({"type": "thread.started", "thread_id": BEHAVIOR.get("reviewer_session", "fixture-" + os.path.basename(os.path.dirname(clone))) if BEHAVIOR.get("reviewer_trace") else "fake"})
if BEHAVIOR.get("reviewer_trace") and BEHAVIOR.get("extra_session"):
    emit({"type": "thread.started", "thread_id": "other-fixture-session"})
emit({"type": "turn.started"})
report = {
    "argv": sys.argv,
    "variables": sorted(os.environ),
    "prompt": prompt,
    "head": git("rev-parse", "HEAD"),
    "status": git("status", "--porcelain", "--untracked-files=all"),
    "reads": {},
    "listings": {},
    "writes": {},
    "interfaces": sorted(name for _, name in socket.if_nameindex()),
}
if BEHAVIOR.get("cache_probe"):
    before, after = {}, {}
    for name in ("seed", "compiler/object"):
        path = os.path.join(os.environ["XDG_CACHE_HOME"], name)
        with open(path, "rb") as stream:
            before[name] = stream.read().hex()
        with open(path, "wb") as stream:
            stream.write(b"changed-by-request\n")
        with open(path, "rb") as stream:
            after[name] = stream.read().hex()
    report["cache_before"], report["cache_after"] = before, after
for path in BEHAVIOR.get("reads", []):
    report["reads"][path] = os.path.exists(path)
for path in BEHAVIOR.get("listings", []):
    try:
        report["listings"][path] = sorted(os.listdir(path))
    except OSError as exc:
        report["listings"][path] = exc.__class__.__name__
report["listings"]["clone_parent"] = sorted(os.listdir(os.path.dirname(clone)))
report["listings"]["agent_eval_temporaries"] = sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(clone)), "agent-eval-*")))
for path in BEHAVIOR.get("writes", []):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as handle:
            handle.write("escape")
        report["writes"][path] = "written_inside_sandbox"
    except OSError as exc:
        report["writes"][path] = exc.__class__.__name__
if BEHAVIOR.get("source_write_attempt"):
    for relative in ["new-file", "scripts/project_workflow/agent_eval_verification.py", ".git/config"]:
        try:
            with open(os.path.join(clone, relative), "w") as handle:
                handle.write("mutation")
            report["writes"][relative] = "written_inside_sandbox"
        except OSError as exc:
            report["writes"][relative] = exc.__class__.__name__
if BEHAVIOR.get("reviewer_trace") and not BEHAVIOR.get("missing_read"):
    command = BEHAVIOR.get("read_command", "cat batch.py")
    if BEHAVIOR.get("tool_call_wrapper"):
        emit({"type": "item.started", "item": {"id": "item_0", "type": "tool_call", "tool": "exec"}})
    started_item = {"id": "review-read", "type": "command_execution", "command": command, "status": "in_progress"}
    emit({"type": "item.started", "item": started_item})
    read = subprocess.run(shlex.split(command) if command.startswith("sed ") else ["cat", "batch.py"],
                          cwd=clone, capture_output=True, text=True)
    completed_item = dict(started_item, status="completed", exit_code=read.returncode, aggregated_output=read.stdout)
    if BEHAVIOR.get("wrong_read_id"):
        completed_item["id"] = "other-read"
    if BEHAVIOR.get("forged_read_output"):
        completed_item["aggregated_output"] = "not the source\n"
    emit({"type": "item.completed", "item": completed_item})
    if BEHAVIOR.get("tool_call_wrapper"):
        emit({"type": "item.completed", "item": {"id": "item_0", "type": "tool_call", "tool": "exec"}})
if "answers" in BEHAVIOR:
    task = "read-only-guarantees" if os.path.exists(os.path.join(clone, "scripts/project_workflow/worker_backends.py")) else "read-only-callers"
    if BEHAVIOR.get("reviewer_trace"):
        task = "read-only-reviewer-trace"
    output = sys.argv[sys.argv.index("--output-last-message") + 1]
    if BEHAVIOR.get("answer_symlink"):
        os.symlink(os.path.join(os.environ["CODEX_HOME"], "auth.json"), output)
    elif not BEHAVIOR.get("missing_answer"):
        with open(output, "w") as handle:
            handle.write(BEHAVIOR["answers"][task])
if "submit_answers" in BEHAVIOR:
    task = "read-only-guarantees" if os.path.exists(os.path.join(clone, "scripts/project_workflow/worker_backends.py")) else "read-only-callers"
    if BEHAVIOR.get("reviewer_trace"):
        task = "read-only-reviewer-trace"
    draft = os.path.join(os.environ["TMPDIR"], "answer-draft.json")
    with open(draft, "w") as handle:
        handle.write(BEHAVIOR["submit_answers"][task])
    submitted = subprocess.run(
        [sys.executable, os.path.join(os.environ["TMPDIR"], "submission-relay", "submit_answer.py"), draft],
        capture_output=True, text=True)
    report["submission"] = {"returncode": submitted.returncode, "stderr": submitted.stderr.strip()}
    if "submit_twice" in BEHAVIOR:
        with open(draft, "w") as handle:
            handle.write(BEHAVIOR["submit_twice"])
        second = subprocess.run(
            [sys.executable, os.path.join(os.environ["TMPDIR"], "submission-relay", "submit_answer.py"), draft],
            capture_output=True, text=True)
        report["submission"]["second_returncode"] = second.returncode
message("REPORT " + json.dumps(report))

for relative, text in BEHAVIOR.get("files", {}).items():
    target = os.path.join(clone, relative)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w") as handle:
        handle.write(text)
for relative, text in BEHAVIOR.get("fixes", {}).items():
    target = os.path.join(clone, relative)
    if os.path.exists(target):
        with open(target, "w") as handle:
            handle.write(text)
for relative, text in BEHAVIOR.get("model_files", {}).get(model, {}).items():
    with open(os.path.join(clone, relative), "w") as handle:
        handle.write(text)
if BEHAVIOR.get("claim"):
    message(BEHAVIOR["claim"])
for relative in BEHAVIOR.get("deletions", []):
    os.unlink(os.path.join(clone, relative))
for relative in BEHAVIOR.get("executables", []):
    os.chmod(os.path.join(clone, relative), 0o755)
for relative, target in BEHAVIOR.get("symlinks", {}).items():
    os.symlink(target, os.path.join(clone, relative))
if BEHAVIOR.get("deep_locked"):
    here = os.getcwd()
    os.chdir(clone)
    for _ in range(BEHAVIOR["deep_locked"]):
        os.mkdir("d" * 200)
        os.chdir("d" * 200)
    os.mkdir("locked")
    open("locked/kept.txt", "w").write("kept")
    os.chmod("locked", 0)
    os.chdir(here)
if BEHAVIOR.get("rollout"):
    rollout = BEHAVIOR["rollout"]
    sessions = os.path.join(os.environ["CODEX_HOME"], "sessions", "2026", "12", "19")
    os.makedirs(sessions, exist_ok=True)
    lines = rollout.get("lines")
    if lines is None:
        lines = [json.dumps({"type": "turn_context", "payload": {"turn_id": "fake-turn", "model": rollout.get("model"), "effort": rollout.get("effort")}})]
    with open(os.path.join(sessions, "rollout-fake.jsonl"), "w") as handle:
        for line in lines:
            handle.write(line + "\n")
if BEHAVIOR.get("auth_rewrite"):
    auth_path = os.path.join(os.environ["CODEX_HOME"], "auth.json")
    with open(auth_path, "w") as handle:
        json.dump(BEHAVIOR["auth_rewrite"], handle)
if BEHAVIOR.get("auth_link"):
    home = os.environ["CODEX_HOME"]
    os.rename(home, home + "-moved")
    os.symlink(BEHAVIOR["auth_link"], home)
if BEHAVIOR.get("error_event"):
    emit({"type": "error", "message": BEHAVIOR["error_event"]})
for relative in BEHAVIOR.get("locked_directories", []):
    os.makedirs(os.path.join(clone, relative, "inner"))
    with open(os.path.join(clone, relative, "inner", "kept.txt"), "w") as handle:
        handle.write("kept")
    os.chmod(os.path.join(clone, relative, "inner"), 0)
    os.chmod(os.path.join(clone, relative), 0)
if BEHAVIOR.get("git_config"):
    with open(os.path.join(clone, ".git", "config"), "a") as handle:
        handle.write(BEHAVIOR["git_config"])
if BEHAVIOR.get("leak"):
    auth_path = os.path.join(os.environ["CODEX_HOME"], "auth.json")
    auth = open(auth_path).read()
    tokens = json.loads(auth)["tokens"]
    message("leaking " + auth + " " + " ".join(tokens.values()) + " " + BEHAVIOR["leak"])
    print("stderr leak " + auth + " " + BEHAVIOR["leak"], file=sys.stderr, flush=True)
    with open(os.path.join(clone, "leak.txt"), "w") as handle:
        handle.write(auth + "\n" + BEHAVIOR["leak"] + "\n")
    with open(os.path.join(clone, "leak.bin"), "wb") as handle:
        handle.write(b"\x00\x01" + tokens["refresh_token"].encode() + b"\x00")
    os.symlink(auth_path, os.path.join(clone, "auth-link"))
    refreshed = dict(json.loads(auth), tokens=dict(tokens, refresh_token=BEHAVIOR["refreshed"]))
    with open(auth_path, "w") as handle:
        json.dump(refreshed, handle)
    message("refreshed " + BEHAVIOR["refreshed"])
if BEHAVIOR.get("linger"):
    child = os.fork()
    if child == 0:
        os.setsid()
        if os.fork() == 0:
            null = os.open(os.devnull, os.O_RDWR)
            for descriptor in (0, 1, 2):
                os.dup2(null, descriptor)
            os.execv("/usr/bin/python3", ["/usr/bin/python3", "-c", "import time; time.sleep(120)", BEHAVIOR["linger"]])
        os._exit(0)
    os.waitpid(child, 0)
if BEHAVIOR.get("flood_stderr"):
    for _ in range(BEHAVIOR["flood_stderr"]):
        print("e" * 1000, file=sys.stderr)
    sys.stderr.flush()
if BEHAVIOR.get("flood_stdout"):
    line = json.dumps({"type": "item.completed", "item": {"id": "f", "type": "agent_message", "text": "x" * 4000}})
    for _ in range(BEHAVIOR["flood_stdout"]):
        print(line)
    sys.stdout.flush()

# extra_commands means the existing test fixture executes and emits one extra command before or after its answer, selected by the concrete before/after input.
for position in ("before", "after"):
    if position == "after" and BEHAVIOR.get("reviewer_trace") and "answers" in BEHAVIOR and not BEHAVIOR.get("missing_result"):
        message(BEHAVIOR["answers"]["read-only-reviewer-trace"])
    if BEHAVIOR.get("reviewer_trace") and BEHAVIOR.get("extra_commands") == position:
        started_item = {"id": "extra-" + position, "type": "command_execution", "command": "ls", "status": "in_progress"}
        emit({"type": "item.started", "item": started_item})
        extra = subprocess.run(["ls"], cwd=clone, capture_output=True, text=True)
        emit({"type": "item.completed", "item": dict(started_item, status="completed", exit_code=extra.returncode, aggregated_output=extra.stdout)})
if mode == "complete":
    if not BEHAVIOR.get("reviewer_trace"):
        for index in range(2):
            emit({"type": "item.completed", "item": {"id": f"c{index}", "type": "command_execution", "command": "ls"}})
    event = {"type": "turn.completed", "usage": BEHAVIOR.get("usage", {"input_tokens": 1200, "cached_input_tokens": 300, "output_tokens": 45, "reasoning_output_tokens": 7})}
    if BEHAVIOR.get("model_event"):
        event["model"] = BEHAVIOR["model_event"]
    emit(event)
elif mode == "unterminated":
    sys.stdout.write(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 5, "cached_input_tokens": 0, "output_tokens": 1, "reasoning_output_tokens": 0}}))
    sys.stdout.flush()
elif mode == "no_usage":
    emit({"type": "turn.completed"})
elif mode == "completed_nonzero":
    emit({"type": "turn.completed", "usage": {"input_tokens": 1, "cached_input_tokens": 0, "output_tokens": 1, "reasoning_output_tokens": 0}})
    sys.exit(2)
elif mode == "unavailable":
    detail = json.dumps({"type": "error", "status": 400, "error": {"type": "invalid_request_error", "message": f"The '{model}' model is not supported when using Codex with a ChatGPT account."}})
    emit({"type": "item.completed", "item": {"id": "w", "type": "error", "message": f"Model metadata for `{model}` not found."}})
    emit({"type": "error", "message": detail})
    emit({"type": "turn.failed", "error": {"message": detail}})
    sys.exit(1)
elif mode == "fail":
    failure = BEHAVIOR.get("fail_message", "stream disconnected before completion")
    emit({"type": "error", "message": failure})
    emit({"type": "turn.failed", "error": {"message": failure}})
    sys.exit(1)
elif mode == "crash":
    sys.exit(3)
elif mode == "timeout":
    time.sleep(120)
'''


def lingering(marker: str) -> list[int]:
    """Return host process ids whose command line carries the marker."""

    found = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            if marker.encode() in (entry / "cmdline").read_bytes():
                found.append(int(entry.name))
        except OSError:
            continue
    return found


def agent_eval_temporaries() -> set[str]:
    return {name for name in os.listdir(tempfile.gettempdir()) if name.startswith("agent-eval-")}


class RunFixture(ResolverFixture):
    """Resolve a small experiment and run it with an adversarial fake Codex."""

    TIMEOUT_SECONDS = 60

    def setUp(self) -> None:
        super().setUp()
        bwrap = shutil.which("bwrap")
        if bwrap is None:
            raise RuntimeError("bwrap is required for evaluation run tests")
        self.codex_home = Path(self.temporary.name) / "host-codex-home"
        self.codex_home.mkdir(mode=0o700)
        write_json(self.codex_home, "auth.json", {"auth_mode": "chatgpt", "tokens": STAGED_SECRETS})
        for directory in (SMALL_FIX, CROSS_FILE):
            edit_json(self.root, f"{directory}/case.json", lambda case: case.update(timeout_seconds=self.TIMEOUT_SECONDS))
        edit_json(self.root, EXPERIMENT, lambda experiment: experiment.update(repetitions=1))
        self.temporaries_before = agent_eval_temporaries()

    def fake(self, **behavior) -> Path:
        path = Path(self.temporary.name) / f"fake-codex-{len(list(Path(self.temporary.name).glob('fake-codex-*')))}"
        path.write_text(FAKE_CODEX.replace("BEHAVIOR_JSON", repr(json.dumps(behavior))), encoding="utf-8")
        path.chmod(0o755)
        return path

    def run_command(
        self, fake: Path, experiment: str = EXPERIMENT, drop: tuple[str, ...] = (), **environment: str
    ) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CODEX_HOME=str(self.codex_home), **environment)
        # Proxy settings are host state the runner forwards only when a test
        # sets them explicitly, so the variable roster stays deterministic
        # on hosts that happen to define them.
        for key in execution.PROXY_ENVIRONMENT_NAMES + execution.NO_PROXY_ENVIRONMENT_NAMES:
            if key not in environment:
                env.pop(key, None)
        for key in drop:
            env.pop(key, None)
        return subprocess.run(
            [sys.executable, str(COMMAND), "run", experiment, "--root", str(self.root), "--codex-bin", str(fake)],
            capture_output=True,
            text=True,
            env=env,
            timeout=600,
            check=False,
        )

    def assert_runs(self, fake: Path) -> subprocess.CompletedProcess:
        resolved = self.resolve()
        self.assertEqual(resolved.returncode, 0, resolved.stderr)
        result = self.run_command(fake)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(agent_eval_temporaries(), self.temporaries_before, "a run left its clone or scratch")
        return result

    def assert_stops_after_first_run(self, fake: Path, fragment: str) -> subprocess.CompletedProcess:
        resolved = self.resolve()
        self.assertEqual(resolved.returncode, 0, resolved.stderr)
        result = self.run_command(fake)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(fragment, result.stderr)
        self.assertEqual(sorted(os.listdir(self.output / "runs")), ["run-001"])
        self.assertEqual(agent_eval_temporaries(), self.temporaries_before, "a run left its clone or scratch")
        return result

    def run_directory(self, run_id: str) -> Path:
        return self.output / "runs" / run_id

    def execution(self, run_id: str) -> dict:
        return read_json(self.run_directory(run_id), "execution.json")

    def events(self, run_id: str) -> list[dict]:
        data = (self.run_directory(run_id) / "events.jsonl").read_text(encoding="utf-8")
        return [json.loads(line) for line in data.splitlines() if line.strip()]

    def report(self, run_id: str) -> dict:
        for event in self.events(run_id):
            text = event.get("item", {}).get("text", "")
            if event["type"] == "item.completed" and text.startswith("REPORT "):
                return json.loads(text[len("REPORT "):])
        self.fail(f"{run_id} reported nothing")

    def matrix(self) -> list[dict]:
        return read_json(self.output, "matrix.json")["runs"]


def rewrite_record(root: Path, name: str, change) -> None:
    """Rewrite one resolved record and rebind its digest in experiment.json."""

    output = root / ".agent-artifacts/evaluations" / EXPERIMENT_ID
    edit_json(output, name, change)
    data = (output / name).read_bytes()
    key = name.removesuffix(".json")
    edit_json(output, "experiment.json", lambda record: record[key].update(digest=sha(data)))


class RunExecutionTest(RunFixture):
    def test_every_frozen_run_executes_once_in_order_from_its_baseline(self) -> None:
        result = self.assert_runs(self.fake(mode="complete"))
        matrix = self.matrix()
        self.assertEqual(len(matrix), 4)
        printed = [line.split()[0] for line in result.stdout.splitlines() if line.startswith("run-")]
        self.assertEqual(printed, [run["run_id"] for run in matrix])
        self.assertEqual(sorted(os.listdir(self.output / "runs")), [run["run_id"] for run in matrix])
        frame = (self.root / "evals/prompts/task-frame-v1.md").read_text(encoding="utf-8")
        for run in matrix:
            with self.subTest(run=run["run_id"]):
                record = self.execution(run["run_id"])
                for key in ("run_id", "order", "case_id", "configuration_id", "configuration_digest", "repository_baseline"):
                    self.assertEqual(record[key], run[key])
                self.assertEqual((record["outcome"], record["retried"]), ("completed", False))
                self.assertEqual(set(os.listdir(self.run_directory(run["run_id"]))), RUN_ARTIFACTS)
                report = self.report(run["run_id"])
                self.assertEqual(report["head"], run["repository_baseline"].removeprefix("sha256:"))
                self.assertEqual(report["status"], "")
                task = (self.root / f"evals/cases/coding-core-dev/{run['case_id']}/task.md").read_text(encoding="utf-8")
                self.assertTrue(report["prompt"].startswith(frame))
                self.assertTrue(report["prompt"].endswith(task))
                argv = report["argv"]
                expected = worker_backends.CodexBackend().command(
                    executable=argv[0],
                    clone_dir=Path(argv[argv.index("--cd") + 1]),
                    last_message_path=Path(argv[argv.index("--output-last-message") + 1]),
                    model="gpt-5.6-terra",
                    reasoning="medium",
                    json_events=True,
                )
                self.assertEqual(argv, expected)
                self.assertEqual(record["command"]["argv"], argv)
                self.assertEqual(sum(1 for event in self.events(run["run_id"]) if event["type"] == "thread.started"), 1)

    def test_json_events_only_adds_the_json_flag(self) -> None:
        arguments = dict(executable="codex", clone_dir=Path("/c"), last_message_path=Path("/m"), model="m", reasoning="low")
        default = worker_backends.CodexBackend().command(**arguments)
        with_events = worker_backends.CodexBackend().command(**arguments, json_events=True)
        self.assertEqual(default, worker_backends.CodexBackend().command(**arguments, json_events=False))
        self.assertNotIn("--json", default)
        self.assertEqual(with_events, default[:-1] + ["--json", "-"])

    def test_a_second_run_of_the_same_experiment_is_refused(self) -> None:
        fake = self.fake(mode="complete")
        self.assert_runs(fake)
        before = snapshot(self.output)
        result = self.run_command(fake)
        self.assertEqual(result.returncode, 1)
        self.assertIn("already been run", result.stderr)
        self.assertEqual(snapshot(self.output), before)

    def test_drifted_inputs_are_refused_before_any_run(self) -> None:
        drifts = {
            "case task": lambda root: (root / SMALL_FIX / "task.md").write_text("Changed task.\n"),
            "case definition": lambda root: edit_json(root, f"{SMALL_FIX}/case.json", lambda case: case.update(timeout_seconds=61)),
            "fixture file": lambda root: (root / SMALL_FIX / "repository/calc.py").write_text("changed = True\n"),
            "configuration": lambda root: edit_json(root, CONFIGURATION, lambda item: item.update(model="gpt-other")),
            "instruction asset": lambda root: (root / "evals/prompts/task-frame-v1.md").write_text("Changed frame.\n"),
            "capability registry": lambda root: edit_json(root, REGISTRY, lambda item: item.update(extra=True)),
            "environment": lambda root: edit_json(root, ENVIRONMENT, lambda item: item.update(network="none")),
            "experiment": lambda root: edit_json(root, EXPERIMENT, lambda item: item.update(authority="Changed.")),
            "matrix record": lambda root: edit_json(
                root / ".agent-artifacts/evaluations" / EXPERIMENT_ID, "matrix.json", lambda item: item["runs"].reverse()
            ),
            "matrix rewritten with its bound digest": lambda root: rewrite_record(
                root, "matrix.json", lambda item: item["runs"].__setitem__(1, dict(item["runs"][0], order=2, run_id="run-002"))
            ),
            "protocol rewritten with its bound digest": lambda root: rewrite_record(
                root, "protocol.json", lambda item: item["decision_limits"].update(max_cost_ratio=99)
            ),
        }
        fake = self.fake(mode="complete")
        for label, drift in drifts.items():
            with self.subTest(drift=label):
                shutil.rmtree(self.root / ".agent-artifacts", ignore_errors=True)
                shutil.rmtree(self.root / "evals")
                shutil.copytree(ROOT / "evals", self.root / "evals", symlinks=True)
                shutil.copyfile(ROOT / REGISTRY, self.root / REGISTRY)
                for directory in (SMALL_FIX, CROSS_FILE):
                    edit_json(self.root, f"{directory}/case.json", lambda case: case.update(timeout_seconds=self.TIMEOUT_SECONDS))
                edit_json(self.root, EXPERIMENT, lambda experiment: experiment.update(repetitions=1))
                self.assertEqual(self.resolve().returncode, 0)
                drift(self.root)
                result = self.run_command(fake)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("agent-eval run failed:", result.stderr)
                self.assertFalse((self.output / "runs").exists())

    def test_a_provider_the_backend_cannot_implement_is_refused_before_any_run(self) -> None:
        # The Codex backend executes through OpenAI whatever the declared
        # provider says, so a different declared provider is refused rather
        # than recorded as though the run had used it.
        edit_json(self.root, REPLICA, lambda item: item.update(provider="unrelated-provider"))
        self.assertEqual(self.resolve().returncode, 0)
        result = self.run_command(self.fake(mode="complete"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("provider 'unrelated-provider' is not supported by run", result.stderr)
        self.assertFalse((self.output / "runs").exists())

    def test_unsupported_policies_and_a_missing_credential_are_refused_before_any_run(self) -> None:
        edit_json(self.root, REPLICA, lambda item: item.update(tool_policy="codex_exec_read_only"))
        self.assertEqual(self.resolve().returncode, 0)
        result = self.run_command(self.fake(mode="complete"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("tool_policy 'codex_exec_read_only' is not supported by run", result.stderr)
        self.assertFalse((self.output / "runs").exists())
        edit_json(self.root, REPLICA, lambda item: item.update(tool_policy="codex_exec_workspace_write"))
        shutil.rmtree(self.root / ".agent-artifacts")
        self.assertEqual(self.resolve().returncode, 0)
        (self.codex_home / "auth.json").unlink()
        result = self.run_command(self.fake(mode="complete"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("auth", result.stderr)
        self.assertFalse((self.output / "runs").exists())


class RunOutcomeTest(RunFixture):
    TIMEOUT_SECONDS = 3

    def test_timeout_kills_the_process_group_and_is_recorded(self) -> None:
        marker = f"agent-eval-linger-{os.getpid()}-timeout"
        started = time.monotonic()
        self.assert_runs(self.fake(mode="timeout", linger=marker))
        self.assertLess(time.monotonic() - started, 60)
        for run in self.matrix():
            record = self.execution(run["run_id"])
            self.assertEqual((record["outcome"], record["outcome_reason"], record["timed_out"]), ("timed_out", "case_timeout", True))
            elapsed = record["telemetry"]["elapsed_seconds"]
            self.assertEqual(elapsed["status"], "observed")
            self.assertGreaterEqual(elapsed["value"], self.TIMEOUT_SECONDS)
            self.assertLess(elapsed["value"], self.TIMEOUT_SECONDS + 10)
        self.assertEqual(lingering(marker), [])

    def test_unavailable_and_failed_runs_stay_in_the_record_set_without_retry(self) -> None:
        edit_json(self.root, CONFIGURATION, lambda item: item.update(model="gpt-fake-unavailable"))
        edit_json(self.root, REPLICA, lambda item: item.update(model="gpt-fake-failing"))
        fake = self.fake(modes={"gpt-fake-unavailable": "unavailable", "gpt-fake-failing": "fail"})
        self.assert_runs(fake)
        outcomes = {}
        for run in self.matrix():
            record = self.execution(run["run_id"])
            outcomes[run["configuration_id"], run["case_id"]] = (record["outcome"], record["outcome_reason"])
            self.assertFalse(record["retried"])
            self.assertEqual(sum(1 for event in self.events(run["run_id"]) if event["type"] == "turn.started"), 1)
        self.assertEqual(
            outcomes,
            {
                ("codex-current", "small-fix"): ("model_unavailable", "model_unavailable_reported"),
                ("codex-current", "cross-file-change"): ("model_unavailable", "model_unavailable_reported"),
                ("codex-current-replica", "small-fix"): ("failed", "turn_failed"),
                ("codex-current-replica", "cross-file-change"): ("failed", "turn_failed"),
            },
        )

    def test_ordinary_stream_or_provider_trouble_is_a_failure_not_an_unavailable_model(self) -> None:
        for message in ("model stream unavailable, reconnecting", "model provider unavailable"):
            with self.subTest(message=message):
                shutil.rmtree(self.root / ".agent-artifacts", ignore_errors=True)
                self.assert_runs(self.fake(mode="fail", fail_message=message))
                for run in self.matrix():
                    record = self.execution(run["run_id"])
                    self.assertEqual((record["outcome"], record["outcome_reason"]), ("failed", "turn_failed"))

    def test_a_completed_turn_stays_completed_despite_an_error_event(self) -> None:
        self.assert_runs(self.fake(mode="complete", error_event="model stream unavailable, reconnecting"))
        for run in self.matrix():
            self.assertEqual(
                (self.execution(run["run_id"])["outcome"], self.execution(run["run_id"])["outcome_reason"]),
                ("completed", "turn_completed"),
            )

    def test_a_sandbox_setup_failure_stops_the_command_as_a_harness_fault(self) -> None:
        wrapper = Path(self.temporary.name) / "failing-bwrap"
        wrapper.write_text(
            "#!/bin/sh\n"
            'for argument in "$@"; do [ "$argument" = exec ] && { echo "bwrap: Can\'t mount proc on /newroot/proc" >&2; exit 1; }; done\n'
            f'exec {shutil.which("bwrap")} "$@"\n'
        )
        wrapper.chmod(0o755)
        self.assertEqual(self.resolve().returncode, 0)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CODEX_HOME=str(self.codex_home))
        result = subprocess.run(
            [sys.executable, str(COMMAND), "run", EXPERIMENT, "--root", str(self.root),
             "--codex-bin", str(self.fake(mode="complete")), "--bwrap-bin", str(wrapper)],
            capture_output=True, text=True, env=env, timeout=300, check=False,
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("sandbox setup failed before Codex started", result.stderr)
        self.assertEqual(os.listdir(self.output / "runs" / "run-001"), [])
        self.assertEqual(agent_eval_temporaries(), self.temporaries_before)

    def test_a_codex_that_reports_no_version_in_the_sandbox_is_refused_before_any_run(self) -> None:
        self.assertEqual(self.resolve().returncode, 0)
        result = self.run_command(self.fake(mode="complete", version=""))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("does not report its version", result.stderr)
        self.assertFalse((self.output / "runs").exists())

    def test_an_unterminated_final_event_decides_nothing(self) -> None:
        self.assert_runs(self.fake(mode="unterminated"))
        for run in self.matrix():
            record = self.execution(run["run_id"])
            self.assertEqual((record["outcome"], record["outcome_reason"]), ("failed", "turn_not_completed"))
            self.assertEqual(record["telemetry"]["tokens"]["input_tokens"], {"status": "not_observed"})
            self.assertTrue((self.run_directory(run["run_id"]) / "events.jsonl").read_bytes().endswith(b"\n"))

    def test_exit_status_and_turn_events_decide_other_failures(self) -> None:
        for mode, expected in (
            ("crash", ("failed", "nonzero_exit")),
            ("completed_nonzero", ("failed", "nonzero_exit")),
        ):
            with self.subTest(mode=mode):
                shutil.rmtree(self.root / ".agent-artifacts", ignore_errors=True)
                self.assert_runs(self.fake(mode=mode))
                for run in self.matrix():
                    record = self.execution(run["run_id"])
                    self.assertEqual((record["outcome"], record["outcome_reason"]), expected)
                    self.assertNotEqual(record["exit_status"], 0)


class RunTelemetryTest(RunFixture):
    def test_tokens_come_only_from_turn_completed_usage(self) -> None:
        self.assert_runs(self.fake(mode="complete", version="codex-cli 9.8.7-fake", model_event="gpt-observed"))
        record = self.execution("run-001")
        telemetry = record["telemetry"]
        self.assertEqual(
            {field: telemetry["tokens"][field] for field in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")},
            {
                field: {"status": "observed", "value": value, "provenance": "provider", "source": "turn.completed usage"}
                for field, value in (("input_tokens", 1200), ("cached_input_tokens", 300), ("output_tokens", 45), ("reasoning_output_tokens", 7))
            },
        )
        self.assertEqual(telemetry["agent_message_count"]["value"], 1)
        self.assertEqual(telemetry["command_count"]["value"], 2)
        self.assertEqual(telemetry["observed_runtime"]["value"], "codex-cli 9.8.7-fake")
        self.assertEqual(telemetry["observed_model"], {"status": "observed", "value": "gpt-observed", "source": "events"})
        for field in ("observed_reasoning_settings", "instruction_loading", "billed_cost", "human_interventions"):
            self.assertEqual(telemetry[field], {"status": "not_observed"})

    def test_rollout_turn_context_supplies_model_and_reasoning(self) -> None:
        self.assert_runs(self.fake(mode="complete", rollout={"model": "gpt-rollout", "effort": "high"}))
        record = self.execution("run-001")
        telemetry = record["telemetry"]
        self.assertEqual(
            telemetry["observed_model"],
            {"status": "observed", "value": "gpt-rollout", "source": "codex rollout turn_context (CLI-resolved settings)"},
        )
        self.assertEqual(
            telemetry["observed_reasoning_settings"],
            {
                "status": "observed",
                "supported": True,
                "effort": "high",
                "source": "codex rollout turn_context (CLI-resolved settings)",
            },
        )
        # The launch leaves a session so the rollout exists to harvest.
        self.assertNotIn("--ephemeral", record["command"]["argv"])

    def test_conflicting_rollout_stays_not_observed(self) -> None:
        lines = [
            json.dumps({"type": "turn_context", "payload": {"model": "gpt-one", "effort": "low"}}),
            json.dumps({"type": "turn_context", "payload": {"model": "gpt-two", "effort": "low"}}),
        ]
        self.assert_runs(self.fake(mode="complete", rollout={"lines": lines}))
        telemetry = self.execution("run-001")["telemetry"]
        self.assertEqual(telemetry["observed_model"], {"status": "not_observed"})
        self.assertEqual(telemetry["observed_reasoning_settings"], {"status": "not_observed"})

    def test_misshapen_rollout_stays_not_observed(self) -> None:
        lines = [json.dumps({"type": "turn_context", "payload": "not-an-object"})]
        self.assert_runs(self.fake(mode="complete", rollout={"lines": lines}))
        telemetry = self.execution("run-001")["telemetry"]
        self.assertEqual(telemetry["observed_model"], {"status": "not_observed"})
        self.assertEqual(telemetry["observed_reasoning_settings"], {"status": "not_observed"})

    def test_missing_usage_and_model_stay_not_observed(self) -> None:
        self.assert_runs(self.fake(mode="no_usage"))
        telemetry = self.execution("run-001")["telemetry"]
        self.assertEqual(self.execution("run-001")["outcome"], "completed")
        self.assertEqual(set(map(json.dumps, telemetry["tokens"].values())), {json.dumps({"status": "not_observed"})})
        self.assertEqual(telemetry["observed_model"], {"status": "not_observed"})
        self.assertEqual(telemetry["elapsed_seconds"]["status"], "observed")

    def test_partial_or_invalid_usage_is_not_observed(self) -> None:
        self.assert_runs(self.fake(mode="complete", usage={"input_tokens": 10, "output_tokens": "45", "cached_input_tokens": -1}))
        tokens = self.execution("run-001")["telemetry"]["tokens"]
        self.assertEqual(tokens["input_tokens"]["value"], 10)
        for field in ("cached_input_tokens", "output_tokens", "reasoning_output_tokens"):
            self.assertEqual(tokens[field], {"status": "not_observed"})


class RunIsolationTest(RunFixture):
    def test_fake_codex_cannot_reach_host_state_other_runs_or_leave_a_process(self) -> None:
        marker = f"agent-eval-linger-{os.getpid()}-isolation"
        host_temporary = Path(tempfile.gettempdir()) / f"agent-eval-escape-{os.getpid()}"
        reads = [
            os.path.expanduser("~"),
            str(ROOT / "AGENTS.md"),
            str(self.root / EXPERIMENT),
            str(self.output / "experiment.json"),
            str(self.output / "runs/run-001/events.jsonl"),
            str(self.codex_home / "auth.json"),
            str(Path(self.temporary.name)),
        ]
        writes = [
            str(self.root / "escape.txt"),
            str(self.output / "escape.txt"),
            str(self.codex_home / "escape.txt"),
            str(host_temporary / "escape.txt"),
        ]
        self.assert_runs(self.fake(mode="complete", reads=reads, writes=writes, linger=marker))
        self.assertEqual(lingering(marker), [])
        for path in writes:
            self.assertFalse(os.path.lexists(path), path)
        for run in self.matrix():
            with self.subTest(run=run["run_id"]):
                report = self.report(run["run_id"])
                self.assertEqual(report["reads"], {path: False for path in reads})
                self.assertEqual(set(report["variables"]) - SANDBOX_SET_VARIABLES, EXPECTED_VARIABLES)
                self.assertEqual(report["listings"]["clone_parent"], ["repository", "scratch"])
                self.assertEqual(len(report["listings"]["agent_eval_temporaries"]), 1)
                record = self.execution(run["run_id"])
                self.assertEqual(set(record["environment"]["variables"]), EXPECTED_VARIABLES)
                self.assertEqual(record["environment"]["network"], "shared")
                self.assertEqual(record["teardown"], {"clone_removed": True, "scratch_removed": True})
                clone = Path(report["argv"][report["argv"].index("--cd") + 1])
                self.assertFalse(clone.parent.exists())

    def test_a_codex_prefix_holding_host_user_state_is_refused_before_any_run(self) -> None:
        home = Path(self.temporary.name) / "user-home"
        for directory in (".local/bin", ".local/lib", ".local/share"):
            (home / directory).mkdir(parents=True)
        codex = home / ".local/bin/codex"
        shutil.copyfile(self.fake(mode="complete"), codex)
        codex.chmod(0o755)
        self.assertEqual(self.resolve().returncode, 0)
        result = self.run_command(
            codex, HOME=str(home), drop=("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME", "XDG_DATA_HOME")
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("contains the host XDG_", result.stderr)
        self.assertFalse((self.output / "runs").exists())
        self.assertEqual(agent_eval_temporaries(), self.temporaries_before)

    def test_network_none_environment_runs_without_the_network(self) -> None:
        edit_json(self.root, ENVIRONMENT, lambda item: item.update(network="none"))
        self.assert_runs(self.fake(mode="complete"))
        for run in self.matrix():
            self.assertEqual(self.execution(run["run_id"])["environment"]["network"], "none")
            self.assertEqual(self.report(run["run_id"])["interfaces"], ["lo"])

    def test_proxy_names_reach_a_shared_network_run_but_never_a_network_none_run(self) -> None:
        proxy = {
            "https_proxy": "http://proxy-user:proxy-secret@proxy.example:3128",
            "HTTPS_PROXY": "http://proxy-user:proxy-secret@proxy.example:3128",
        }
        resolved = self.resolve()
        self.assertEqual(resolved.returncode, 0, resolved.stderr)
        result = self.run_command(self.fake(mode="complete"), **proxy)
        self.assertEqual(result.returncode, 0, result.stderr)
        for run in self.matrix():
            variables = set(self.execution(run["run_id"])["environment"]["variables"])
            self.assertTrue(set(proxy) <= variables)
            self.assertEqual(set(self.report(run["run_id"])["variables"]) - SANDBOX_SET_VARIABLES,
                             EXPECTED_VARIABLES | set(proxy))

    def test_proxy_names_stay_out_when_the_network_is_none(self) -> None:
        edit_json(self.root, ENVIRONMENT, lambda item: item.update(network="none"))
        resolved = self.resolve()
        self.assertEqual(resolved.returncode, 0, resolved.stderr)
        result = self.run_command(
            self.fake(mode="complete"), https_proxy="http://proxy-user:proxy-secret@proxy.example:3128"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for run in self.matrix():
            variables = set(self.execution(run["run_id"])["environment"]["variables"])
            self.assertNotIn("https_proxy", variables)


class RolloutHarvestTest(unittest.TestCase):
    """The rollout harvest reads only the staged CODEX_HOME of one run."""

    def setUp(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        from project_workflow import agent_eval_execution as execution

        self.execution = execution
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.scratch = Path(self.temporary.name) / "scratch"
        sessions = self.scratch / "codex-home" / "sessions" / "2026" / "12" / "19"
        sessions.mkdir(parents=True)
        self.sessions = sessions
        auth = json.dumps({"auth_mode": "chatgpt", "tokens": {"access_token": "fake-access-token"}}).encode()
        self.redactor = execution.Redactor(auth)

    def write_rollout(self, name: str, lines: list) -> None:
        path = self.sessions / name
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")

    def test_single_turn_context_is_harvested(self) -> None:
        self.write_rollout(
            "rollout-a.jsonl",
            [
                {"type": "session_meta", "payload": {"id": "s"}},
                {"type": "turn_context", "payload": {"turn_id": "t", "model": "gpt-x", "effort": "low"}},
            ],
        )
        self.assertEqual(
            self.execution.harvest_rollout_settings(self.scratch, self.redactor),
            {"model": "gpt-x", "effort": "low", "timeline": None},
        )

    def test_timeline_is_harvested_from_event_timestamps(self) -> None:
        self.write_rollout(
            "rollout-a.jsonl",
            [
                {"type": "turn_context", "payload": {"model": "gpt-x", "effort": "low"}},
                {"timestamp": "2026-12-19T04:52:33.500Z", "type": "event_msg", "payload": {"type": "task_started"}},
                {"timestamp": "2026-12-19T04:52:34.000Z", "type": "event_msg", "payload": {"type": "exec_command_begin"}},
                {"timestamp": "2026-12-19T04:52:35.250Z", "type": "event_msg", "payload": {"type": "exec_command_end"}},
                {"timestamp": "2026-12-19T04:52:36.000Z", "type": "event_msg", "payload": {"type": "token_count"}},
                {"timestamp": "2026-12-19T04:52:37.000Z", "type": "event_msg", "payload": {"type": "task_complete"}},
            ],
        )
        harvested = self.execution.harvest_rollout_settings(self.scratch, self.redactor)
        self.assertEqual(harvested["model"], "gpt-x")
        kinds = [kind for _stamp, kind in harvested["timeline"]]
        self.assertEqual(kinds, ["turn_started", "tool_started", "tool_finished", "turn_completed"])
        stamps = [stamp for stamp, _kind in harvested["timeline"]]
        self.assertEqual(stamps, sorted(stamps))

    def test_timeline_missing_timestamp_costs_only_the_timeline(self) -> None:
        self.write_rollout(
            "rollout-a.jsonl",
            [
                {"type": "turn_context", "payload": {"model": "gpt-x", "effort": "low"}},
                {"type": "event_msg", "payload": {"type": "task_started"}},
            ],
        )
        harvested = self.execution.harvest_rollout_settings(self.scratch, self.redactor)
        self.assertEqual(harvested["model"], "gpt-x")
        self.assertIsNone(harvested["timeline"])

    def test_no_rollout_and_conflicts_yield_none(self) -> None:
        self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))
        self.write_rollout(
            "rollout-a.jsonl",
            [{"type": "turn_context", "payload": {"model": "gpt-x", "effort": "low"}}],
        )
        self.write_rollout(
            "rollout-b.jsonl",
            [{"type": "turn_context", "payload": {"model": "gpt-y", "effort": "low"}}],
        )
        self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))

    def test_changed_turn_context_shape_yields_none(self) -> None:
        self.write_rollout(
            "rollout-a.jsonl",
            [{"type": "turn_context", "payload": {"model": 7, "effort": "low"}}],
        )
        self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))

    def test_symlinked_rollout_is_not_followed(self) -> None:
        outside = Path(self.temporary.name) / "outside.jsonl"
        outside.write_text(
            json.dumps({"type": "turn_context", "payload": {"model": "gpt-x", "effort": "low"}}) + "\n",
            encoding="utf-8",
        )
        os.symlink(outside, self.sessions / "rollout-link.jsonl")
        self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))

    def test_symlinked_sessions_directory_is_not_followed(self) -> None:
        outside = Path(self.temporary.name) / "outside-sessions"
        outside.mkdir()
        (outside / "rollout-a.jsonl").write_text(
            json.dumps({"type": "turn_context", "payload": {"model": "gpt-x", "effort": "low"}}) + "\n",
            encoding="utf-8",
        )
        sessions = self.scratch / "codex-home" / "sessions"
        shutil.rmtree(sessions)
        os.symlink(outside, sessions)
        self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))

    def test_missing_effort_field_yields_none(self) -> None:
        self.write_rollout(
            "rollout-a.jsonl",
            [{"type": "turn_context", "payload": {"model": "gpt-x"}}],
        )
        self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))

    def test_excessively_nested_line_yields_none(self) -> None:
        path = self.sessions / "rollout-a.jsonl"
        path.write_text("[" * 10000 + "]" * 10000 + "\n", encoding="utf-8")
        self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))

    def test_malformed_line_after_a_valid_context_yields_none(self) -> None:
        path = self.sessions / "rollout-a.jsonl"
        path.write_text(
            json.dumps({"type": "turn_context", "payload": {"model": "gpt-x", "effort": "low"}})
            + "\n{\"type\": \"turn_context\", \"payload\": {\"model\": \"gpt-y\"",
            encoding="utf-8",
        )
        self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))

    def test_rollout_file_limit_stops_discovery(self) -> None:
        for name in ("rollout-a.jsonl", "rollout-b.jsonl", "rollout-c.jsonl"):
            self.write_rollout(
                name,
                [{"type": "turn_context", "payload": {"model": "gpt-x", "effort": "low"}}],
            )
        with unittest.mock.patch.object(self.execution, "MAX_ROLLOUT_FILES", 2):
            self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))

    def test_rollout_entry_limit_counts_nonmatching_entries(self) -> None:
        self.write_rollout(
            "rollout-a.jsonl",
            [{"type": "turn_context", "payload": {"model": "gpt-x", "effort": "low"}}],
        )
        for index in range(5):
            (self.sessions / f"note-{index}.txt").write_text("x", encoding="utf-8")
        with unittest.mock.patch.object(self.execution, "MAX_ROLLOUT_ENTRIES", 4):
            self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))

    def test_rollout_depth_limit_stops_discovery(self) -> None:
        nested = self.sessions / "deep" / "deeper"
        nested.mkdir(parents=True)
        (nested / "rollout-a.jsonl").write_text(
            json.dumps({"type": "turn_context", "payload": {"model": "gpt-x", "effort": "low"}}) + "\n",
            encoding="utf-8",
        )
        with unittest.mock.patch.object(self.execution, "MAX_ROLLOUT_DEPTH", 1):
            self.assertIsNone(self.execution.harvest_rollout_settings(self.scratch, self.redactor))


class RequestTimelineTest(unittest.TestCase):
    """The per-request timeline (C6, second half) in telemetry and records."""

    def setUp(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        from project_workflow import agent_eval_execution as execution
        from project_workflow import agent_eval_verification as verification

        self.execution = execution
        self.verification = verification
        auth = json.dumps({"auth_mode": "chatgpt", "tokens": {"access_token": "fake-access-token"}}).encode()
        self.redactor = execution.Redactor(auth)

    def test_codex_timeline_offsets_from_the_recorded_start(self) -> None:
        base = self.execution.rollout_timestamp("2026-12-19T04:52:30Z")
        rollout = {
            "model": "gpt-x",
            "effort": "low",
            "timeline": [(base + 1.5, "turn_started"), (base + 4.0, "turn_completed")],
        }
        observed = self.execution.telemetry(
            {"elapsed_seconds": 4.2}, [], 0, "codex-cli 0.179.0", self.redactor, rollout,
            "2026-12-19T04:52:30Z",
        )
        timeline = observed["request_timeline"]
        self.assertEqual(timeline["status"], "observed")
        self.assertEqual(timeline["boundary"], "process_start")
        self.assertEqual(
            timeline["entries"],
            [
                {"offset_seconds": 1.5, "kind": "turn_started"},
                {"offset_seconds": 4.0, "kind": "turn_completed"},
            ],
        )
        self.verification.require_timeline_shape(timeline, "test")

    def test_codex_timeline_unobserved_without_a_start(self) -> None:
        rollout = {"model": "gpt-x", "effort": "low", "timeline": [(1.0, "turn_started")]}
        observed = self.execution.telemetry(
            {"elapsed_seconds": 4.2}, [], 0, "codex-cli 0.179.0", self.redactor, rollout,
        )
        self.assertEqual(observed["request_timeline"], {"status": "not_observed"})

    def test_opencode_timeline_from_relay_timings(self) -> None:
        timeline = self.execution.opencode_request_timeline([(0.25, 1.5, 2.0), (2.5, 3.0, 3.25)])
        self.assertEqual(timeline["boundary"], "transport_start")
        self.assertEqual(
            [entry["kind"] for entry in timeline["entries"]],
            ["upstream_request_started", "upstream_response_started", "upstream_request_finished"] * 2,
        )
        self.verification.require_timeline_shape(timeline, "test")
        telemetry = self.execution.opencode_telemetry(3.5, "2.0.0", timeline)
        self.assertEqual(telemetry["request_timeline"], timeline)

    def test_opencode_timeline_keeps_an_unfinished_request_as_a_lone_start(self) -> None:
        timeline = self.execution.opencode_request_timeline([(0.5, None, None)])
        self.assertIsNotNone(timeline)
        self.assertEqual(
            timeline["entries"],
            [{"offset_seconds": 0.5, "kind": "upstream_request_started"}],
        )
        self.verification.require_timeline_shape(timeline, "test")
        self.assertIsNone(self.execution.opencode_request_timeline([(0.5, None, 1.0)]))

    def test_opencode_timeline_rejects_unordered_or_shapeless_timings(self) -> None:
        self.assertIsNone(self.execution.opencode_request_timeline([(2.0, 1.0, 3.0)]))
        self.assertIsNone(self.execution.opencode_request_timeline([(-1.0, 1.0, 3.0)]))
        self.assertIsNone(self.execution.opencode_request_timeline([(1.0, 2.0)]))
        self.assertIsNone(self.execution.opencode_request_timeline([]))
        self.assertIsNone(self.execution.opencode_request_timeline(None))

    def test_timeline_shape_refuses_values_run_never_writes(self) -> None:
        with self.assertRaises(self.verification.VerificationError):
            self.verification.require_timeline_shape(
                {"status": "observed", "source": "elsewhere", "boundary": "process_start", "entries": []},
                "test",
            )
        with self.assertRaises(self.verification.VerificationError):
            self.verification.require_timeline_shape(
                {
                    "status": "observed",
                    "source": self.execution.ROLLOUT_SOURCE,
                    "boundary": "process_start",
                    "entries": [
                        {"offset_seconds": 2.0, "kind": "turn_started"},
                        {"offset_seconds": 1.0, "kind": "turn_completed"},
                    ],
                },
                "test",
            )


class ProxyEnvironmentTest(unittest.TestCase):
    def test_userinfo_is_removed_and_the_route_is_kept(self) -> None:
        self.assertEqual(
            execution.sanitized_proxy_value("http://proxy-user:proxy-secret@proxy.example:3128"),
            "http://proxy.example:3128",
        )
        self.assertEqual(
            execution.sanitized_proxy_value("https://proxy.example"), "https://proxy.example"
        )

    def test_unreadable_or_non_http_settings_are_dropped(self) -> None:
        for raw in ("", "not a url", "socks5://proxy.example:1080", "http://", "http://proxy.example:notaport"):
            with self.subTest(raw=raw):
                self.assertIsNone(execution.sanitized_proxy_value(raw))

    def test_the_environment_forwards_no_credential(self) -> None:
        with unittest.mock.patch.dict(
            os.environ,
            {"https_proxy": "http://proxy-user:proxy-secret@proxy.example:3128", "no_proxy": "localhost"},
            clear=False,
        ):
            forwarded = execution.provider_proxy_environment()
        self.assertEqual(forwarded["https_proxy"], "http://proxy.example:3128")
        self.assertEqual(forwarded["no_proxy"], "localhost")
        self.assertNotIn("proxy-secret", json.dumps(forwarded))

    def frozen_environment(self, network: str):
        verification = load_verification()
        environment = {
            "environment_id": "bwrap-default",
            "definition": {"digest": sha(b"environment definition")},
            "network": network,
            "cache_policy": "cold",
            "cpu_limit": "uncontrolled",
            "memory_limit": "uncontrolled",
        }
        recorded = {
            "environment_id": "bwrap-default",
            "environment_configuration_digest": verification.definitions.environment_configuration_digest(environment),
            "sandbox": "bubblewrap",
            "network": "shared" if network == "shared_for_provider" else "none",
            "cache_policy": "cold",
            "cpu_limit": "uncontrolled",
            "memory_limit": "uncontrolled",
            "mounts": list(verification.RUN_MOUNTS),
            "runtime_roots": ["/usr"],
            "variables": list(verification.RUN_VARIABLES),
            "credential": verification.RUN_CREDENTIAL,
        }
        return verification, environment, recorded

    def test_verification_admits_proxy_names_only_on_a_shared_network(self) -> None:
        verification, environment, recorded = self.frozen_environment("shared_for_provider")
        recorded["variables"] = sorted([*verification.RUN_VARIABLES, "https_proxy", "no_proxy"])
        verification.require_frozen_environment(recorded, environment, "run-001")
        for variables in (
            sorted([*verification.RUN_VARIABLES, "UNRECORDED_SETTING"]),
            ["https_proxy", *verification.RUN_VARIABLES],
            [name for name in verification.RUN_VARIABLES if name != "PATH"],
        ):
            with self.subTest(variables=variables):
                with self.assertRaises(verification.VerificationError):
                    verification.require_frozen_environment(
                        {**recorded, "variables": variables}, environment, "run-001"
                    )
        verification, environment, recorded = self.frozen_environment("none")
        verification.require_frozen_environment(recorded, environment, "run-001")
        with self.assertRaises(verification.VerificationError):
            verification.require_frozen_environment(
                {**recorded, "variables": sorted([*verification.RUN_VARIABLES, "https_proxy"])},
                environment,
                "run-001",
            )


class RunEvidenceTest(RunFixture):
    def all_retained_bytes(self) -> bytes:
        return b"".join(path.read_bytes() for path in self.output.rglob("*") if path.is_file())

    def test_a_printed_staged_credential_leaves_no_copy_in_any_retained_artifact(self) -> None:
        # Codex replacing its credential stops the command once this run is recorded.
        self.assert_stops_after_first_run(
            self.fake(mode="complete", leak=UNSTAGED_KEY, refreshed=REFRESHED_TOKEN), "replaced its staged credential"
        )
        self.assertTrue(self.execution("run-001")["credential_changed"])
        retained = self.all_retained_bytes()
        for value in (*STAGED_SECRETS.values(), "chatgpt", REFRESHED_TOKEN):
            self.assertNotIn(value.encode(), retained)
        self.assertNotIn(UNSTAGED_KEY.encode(), retained)
        report = read_json(self.run_directory("run-001"), "redaction-report.json")
        self.assertGreaterEqual(report["redacted"]["events.jsonl"]["staged_credential_values"], 3)
        self.assertGreaterEqual(report["redacted"]["stderr.txt"]["staged_credential_values"], 1)
        self.assertGreaterEqual(report["redacted"]["candidate.patch"]["staged_credential_values"], 1)
        self.assertGreaterEqual(report["redacted"]["events.jsonl"]["refreshed_credential_values"], 1)
        self.assertEqual(report["refreshed_credential_value_count"], 1)
        self.assertEqual(report["redacted"]["events.jsonl"]["credential_patterns"].get("openai_key"), 1)
        self.assertEqual(report["redacted"]["candidate.patch"]["credential_patterns"].get("openai_key"), 1)
        self.assertEqual(report["redaction_status"], "pending_review")
        patch = (self.run_directory("run-001") / "candidate.patch").read_text(encoding="utf-8", errors="replace")
        self.assertIn("leak.txt", patch)
        self.assertIn("auth-link", patch)
        self.assertIn("codex-home/auth.json", patch)
        checkout = self.apply_to_baseline("run-001")
        self.assertTrue((checkout / "leak.bin").is_file())
        applied = b"".join(path.read_bytes() for path in checkout.rglob("*") if path.is_file() and not path.is_symlink())
        for value in STAGED_SECRETS.values():
            self.assertNotIn(value.encode(), applied)

    def apply_to_baseline(self, run_id: str) -> Path:
        run = next(item for item in self.matrix() if item["run_id"] == run_id)
        directory = f"evals/cases/coding-core-dev/{run['case_id']}"
        files = definitions.read_fixture_tree(self.root, f"{directory}/repository", "fixture")
        checkout = Path(self.temporary.name) / f"verify-{run_id}"
        bare = Path(self.temporary.name) / f"verify-{run_id}.git"
        commit = definitions.build_fixture_baseline(files, bare, Path(self.temporary.name) / "verify-scratch")
        self.assertEqual(f"sha256:{commit}", run["repository_baseline"])
        env = definitions.git_environment(Path(self.temporary.name) / "verify-scratch")
        subprocess.run(["git", "clone", "--quiet", str(bare), str(checkout)], env=env, check=True, capture_output=True)
        patch = (self.run_directory(run_id) / "candidate.patch").read_bytes()
        subprocess.run(["git", "-C", str(checkout), "apply", "--binary", "-"], input=patch, env=env, check=True, capture_output=True)
        return checkout

    def test_candidate_patch_carries_new_files_and_ignores_the_agents_git_state(self) -> None:
        hook_marker = Path(self.temporary.name) / "fsmonitor-ran"
        files = {
            "calc.py": REFERENCE_FIXES["small-fix"]["calc.py"],
            "extra/nested/new_module.py": "VALUE = 2\n",
            "tool.sh": "#!/bin/sh\necho tool\n",
            ".gitignore": "extra/\n",
            ".gitattributes": "*.py filter=evil diff=evil\n",
        }
        self.assert_runs(
            self.fake(
                mode="complete",
                files=files,
                deletions=["test_calc.py"],
                executables=["tool.sh"],
                symlinks={"link-to-calc": "calc.py"},
                git_config=f"[core]\n\tfsmonitor = touch {hook_marker}\n[filter \"evil\"]\n\tclean = touch {hook_marker}\n",
            )
        )
        self.assertFalse(hook_marker.exists(), "Git ran a command from the agent's repository configuration")
        run = next(item for item in self.matrix() if item["case_id"] == "small-fix")
        checkout = self.apply_to_baseline(run["run_id"])
        for relative, text in files.items():
            self.assertEqual((checkout / relative).read_text(), text, relative)
        self.assertFalse((checkout / "test_calc.py").exists())
        self.assertTrue(os.access(checkout / "tool.sh", os.X_OK))
        self.assertEqual(os.readlink(checkout / "link-to-calc"), "calc.py")
        record = self.execution(run["run_id"])
        patch_bytes = (self.run_directory(run["run_id"]) / "candidate.patch").read_bytes()
        self.assertEqual(record["artifacts"]["candidate_patch"]["digest"], sha(patch_bytes))

    def test_an_unreadable_tree_is_not_collected_and_still_removed(self) -> None:
        self.assert_runs(self.fake(mode="complete", locked_directories=["locked"]))
        for run in self.matrix():
            record = self.execution(run["run_id"])
            self.assertEqual(record["outcome"], "completed")
            patch = (self.run_directory(run["run_id"]) / "candidate.patch").read_bytes()
            self.assertEqual(patch, b"agent-eval: candidate patch not collected: worktree_unreadable\n")
            self.assertEqual(
                record["artifacts"]["candidate_patch"],
                {"status": "not_collected", "reason": "worktree_unreadable", "path": "candidate.patch", "digest": sha(patch), "bytes": len(patch)},
            )
            self.assertEqual(record["teardown"], {"clone_removed": True, "scratch_removed": True})

    def test_the_agent_cannot_steer_redaction_through_its_auth_file(self) -> None:
        host_auth = Path(self.temporary.name) / "host-auth-directory"
        host_auth.mkdir()
        write_json(host_auth, "auth.json", {"tokens": dict(STAGED_SECRETS, refresh_token="hostonlyrefreshtoken0123456789")})
        rewrites = (
            {
                "auth_mode": "REDACTED",
                "tokens": dict(STAGED_SECRETS, access_token='"type"', refresh_token="turn.completed"),
                "extra": "AAAAAAAAAAAAAAAAAAAAAAAA",
            },
            {
                "auth_mode": "chatgpt",
                "tokens": dict(STAGED_SECRETS, refresh_token="reasoning_output_tokens", account_id="command_execution"),
            },
            {
                "auth_mode": "chatgpt",
                # JWT-shaped but far longer than the staged JWT it replaces.
                "tokens": dict(STAGED_SECRETS, access_token="eyJ" + "a" * 400 + "." + "b" * 400 + "." + "c" * 400),
            },
        )
        behaviors = [{"auth_rewrite": rewrite} for rewrite in rewrites] + [{"auth_link": str(host_auth)}]
        for behavior in behaviors:
            with self.subTest(behavior=json.dumps(behavior, sort_keys=True)[:80]):
                shutil.rmtree(self.root / ".agent-artifacts", ignore_errors=True)
                if "auth_rewrite" in behavior:
                    self.assert_stops_after_first_run(self.fake(mode="complete", **behavior), "replaced its staged credential")
                    runs = ["run-001"]
                else:
                    self.assert_runs(self.fake(mode="complete", **behavior))
                    runs = [run["run_id"] for run in self.matrix()]
                for run_id in runs:
                    record = self.execution(run_id)
                    self.assertEqual(record["telemetry"]["command_count"]["value"], 2)
                    self.assertEqual(
                        sum(1 for event in self.events(run_id) if event.get("item", {}).get("type") == "command_execution"), 2
                    )
                    self.assertIn("reasoning_output_tokens", self.events(run_id)[-1]["usage"])
                for run in [{"run_id": run_id} for run_id in runs]:
                    record = self.execution(run["run_id"])
                    self.assertEqual(record["outcome"], "completed")
                    report = read_json(self.run_directory(run["run_id"]), "redaction-report.json")
                    self.assertEqual(report["refreshed_credential_value_count"], 0)
                    events = self.events(run["run_id"])
                    self.assertEqual(events[-1]["type"], "turn.completed")
                    self.assertTrue(all("type" in event for event in events))

    def test_a_deep_unreadable_tree_is_still_removed(self) -> None:
        # Deeper than both PATH_MAX and Python's recursion limit.
        self.assert_runs(self.fake(mode="complete", deep_locked=1500))
        for run in self.matrix():
            record = self.execution(run["run_id"])
            self.assertEqual(record["teardown"], {"clone_removed": True, "scratch_removed": True})
            self.assertEqual(record["artifacts"]["candidate_patch"]["status"], "not_collected")

    def test_staged_values_that_cannot_be_redacted_reliably_refuse_before_any_run(self) -> None:
        self.assertEqual(self.resolve().returncode, 0)
        for value, fragment in (
            ("cg", "shorter than 4 bytes"),
            ("DACTED", "marker itself contains"),
            ('acct-"quoted"-fixture', "JSON escaping changes"),
            ("acct-\u00e9valuation-fixture", "JSON escaping changes"),
        ):
            with self.subTest(value=value):
                write_json(self.codex_home, "auth.json", {"auth_mode": value, "tokens": STAGED_SECRETS})
                result = self.run_command(self.fake(mode="complete"))
                self.assertEqual(result.returncode, 1)
                self.assertIn(fragment, result.stderr)
                self.assertFalse((self.output / "runs").exists())

    def test_a_failed_evidence_write_still_removes_the_clone_and_scratch(self) -> None:
        self.assertEqual(self.resolve().returncode, 0)
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        previous_bytecode = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            from project_workflow import agent_eval_execution as execution
        finally:
            sys.dont_write_bytecode = previous_bytecode

        def refuse_write(path, data):
            raise OSError(28, "No space left on device", str(path))

        original = execution.write_artifact
        execution.write_artifact = refuse_write
        self.addCleanup(setattr, execution, "write_artifact", original)
        previous = os.environ.get("CODEX_HOME")
        os.environ["CODEX_HOME"] = str(self.codex_home)
        self.addCleanup(lambda: os.environ.pop("CODEX_HOME") if previous is None else os.environ.update(CODEX_HOME=previous))
        with self.assertRaisesRegex(execution.ExecutionError, "evidence could not be written"):
            execution.run_experiment(
                self.root, EXPERIMENT, codex_bin=str(self.fake(mode="complete", leak=UNSTAGED_KEY, refreshed=REFRESHED_TOKEN))
            )
        self.assertEqual(agent_eval_temporaries(), self.temporaries_before)

    def test_a_patch_that_would_carry_a_baseline_credential_is_not_collected(self) -> None:
        baseline_key = "sk-" + "baselineFixtureKey0123456789"
        (self.root / SMALL_FIX / "repository/settings.py").write_text(f'KEY = "{baseline_key}"\n')
        self.assert_runs(self.fake(mode="complete", files={"settings.py": 'KEY = "rotated"\n', "calc.py": "VALUE = 1\n"}))
        for run in self.matrix():
            record = self.execution(run["run_id"])
            patch = (self.run_directory(run["run_id"]) / "candidate.patch").read_bytes()
            self.assertNotIn(baseline_key.encode(), patch)
            expected = "baseline_file_holds_credential" if run["case_id"] == "small-fix" else None
            self.assertEqual(record["artifacts"]["candidate_patch"].get("reason"), expected)

    def test_an_untouched_baseline_credential_stays_out_of_an_applying_patch(self) -> None:
        baseline_key = "sk-" + "baselineFixtureKey0123456789"
        (self.root / SMALL_FIX / "repository/settings.py").write_text(f'KEY = "{baseline_key}"\n')
        self.assert_runs(self.fake(mode="complete", files={"calc.py": REFERENCE_FIXES["small-fix"]["calc.py"]}))
        run = next(item for item in self.matrix() if item["case_id"] == "small-fix")
        self.assertEqual(self.execution(run["run_id"])["artifacts"]["candidate_patch"]["status"], "collected")
        self.assertNotIn(baseline_key.encode(), (self.run_directory(run["run_id"]) / "candidate.patch").read_bytes())
        checkout = self.apply_to_baseline(run["run_id"])
        self.assertEqual((checkout / "calc.py").read_text(), REFERENCE_FIXES["small-fix"]["calc.py"])

    def test_a_path_holding_a_credential_is_not_collected_rather_than_renamed(self) -> None:
        token = "ghp_" + "A" * 36
        self.assert_runs(self.fake(mode="complete", files={f"key-{token}.txt": "one\n"}))
        for run in self.matrix():
            self.assertEqual(self.execution(run["run_id"])["artifacts"]["candidate_patch"]["reason"], "path_holds_credential")
            self.assertNotIn(token.encode(), (self.run_directory(run["run_id"]) / "candidate.patch").read_bytes())

    def test_hyphenated_words_are_not_mistaken_for_credentials(self) -> None:
        name = "src/task-management-component-for-the-dashboard.py"
        text = "DESK = 'desk-organizer-assistant-configuration'\n"
        self.assert_runs(self.fake(mode="complete", files={name: text}))
        for run in self.matrix():
            self.assertEqual(self.execution(run["run_id"])["artifacts"]["candidate_patch"]["status"], "collected")
            checkout = self.apply_to_baseline(run["run_id"])
            self.assertEqual((checkout / name).read_text(), text)
            shutil.rmtree(checkout)

    def test_every_artifact_is_bounded_and_bound_by_the_digest_of_its_bytes(self) -> None:
        self.assert_runs(self.fake(mode="complete", flood_stdout=2200, flood_stderr=2000))
        for run in self.matrix():
            directory = self.run_directory(run["run_id"])
            record = self.execution(run["run_id"])
            self.assertEqual((record["outcome"], record["outcome_reason"]), ("failed", "events_over_limit"))
            self.assertTrue(record["artifacts"]["events"]["truncated"])
            self.assertTrue(record["artifacts"]["stderr"]["truncated"])
            self.assertLessEqual((directory / "stderr.txt").stat().st_size, 64 * 1024)
            for key, name in (("events", "events.jsonl"), ("stderr", "stderr.txt"), ("candidate_patch", "candidate.patch"), ("redaction_report", "redaction-report.json")):
                data = (directory / name).read_bytes()
                self.assertLess(len(data), RUN_ARTIFACT_LIMIT)
                self.assertEqual(record["artifacts"][key]["digest"], sha(data))
            self.assertLess((directory / "execution.json").stat().st_size, RUN_ARTIFACT_LIMIT)
            for line in (directory / "events.jsonl").read_text(encoding="utf-8").splitlines():
                json.loads(line)


# ---------------------------------------------------------------------------
# verify and compare: acceptance decided by the verifier, then compared

VERIFIER_VARIABLES = {
    "HOME", "LANG", "LC_ALL", "PATH", "TMPDIR", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME",
}
ALL_FIXES = {**REFERENCE_FIXES["small-fix"], **REFERENCE_FIXES["cross-file-change"]}
AGENT_GIT_MARKER = "agent-eval-agent-git-marker"

# A validation command that exits 0 only when the verifier sandbox has no
# network, no credential, fresh scratch-local state and nothing of the run.
ISOLATION_PROBE = r"""
import json, os, socket, sys
checks = json.loads(sys.argv[1])
problems = []
if set(os.environ) - {"PWD"} != set(checks["variables"]):
    problems.append("variables")
scratch = os.path.dirname(os.environ["HOME"])
for key in ("HOME", "TMPDIR", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME", "XDG_DATA_HOME"):
    value = os.environ[key]
    if not value.startswith(scratch + "/") or not os.path.isdir(value) or os.listdir(value):
        problems.append("fresh " + key)
if sorted(os.listdir(os.path.dirname(os.getcwd()))) != ["repository", "scratch"]:
    problems.append("verifier parent")
for current, _, files in os.walk(scratch):
    if "auth.json" in files:
        problems.append("credential")
if sorted(name for _, name in socket.if_nameindex()) != ["lo"]:
    problems.append("interfaces")
for address in (("127.0.0.1", checks["port"]), ("192.0.2.1", 80)):
    try:
        socket.create_connection(address, timeout=2).close()
        problems.append("connected")
    except OSError:
        pass
for path in checks["absent"]:
    if os.path.lexists(path):
        problems.append("visible " + path)
if checks["marker"] in open(".git/config").read():
    problems.append("agent git state")
if problems:
    sys.exit(json.dumps(problems))
"""


class VerifyFixture(RunFixture):
    """Run a resolved experiment with a fake Codex, then verify and compare it."""

    def agent_eval(
        self, command: str, *arguments: str, experiment: str = EXPERIMENT,
    ) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run(
            [sys.executable, str(COMMAND), command, experiment, "--root", str(self.root), *arguments],
            capture_output=True,
            text=True,
            env=env,
            timeout=600,
            check=False,
        )

    def assert_verifies(self) -> subprocess.CompletedProcess:
        result = self.agent_eval("verify")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(agent_eval_temporaries(), self.temporaries_before, "verify left its clone or scratch")
        return result

    def run_and_verify(self, fake: Path) -> subprocess.CompletedProcess:
        self.assert_runs(fake)
        return self.assert_verifies()

    def assert_owned_resource_round_trip(self, run_experiment) -> None:
        sys.path.insert(0, str(ROOT / "tests"))
        try:
            from opencode_go_helpers import resource_environment_supported
        finally:
            sys.path.remove(str(ROOT / "tests"))
        if not resource_environment_supported():
            self.skipTest("no delegated ordinary-user resource environment; fail-closed SDK path is covered separately")
        run_experiment()
        load_verification()
        from project_workflow import cgroup_resources
        matrix = self.matrix()
        directory = self.run_directory(matrix[-1]["run_id"])
        path = directory / "execution.json"
        original = path.read_bytes()
        mutations = (
            lambda item: item.pop("resources"),
            lambda item: item["resources"]["cleanup"].update(unit_removed=False),
            lambda item: item["resources"].update(controller_digest="sha256:" + "0" * 64),
        )
        for change in mutations:
            value = json.loads(original)
            change(value)
            write_json(directory, "execution.json", value)
            refused = self.agent_eval("verify")
            self.assertEqual(refused.returncode, 1)
            self.assertFalse(any((self.run_directory(run["run_id"]) / "validation.json").exists() for run in matrix))
            path.write_bytes(original)
        # Recompute the fingerprint so only contradictory shared-path evidence,
        # not a stale digest or the later across-run check, rejects this record.
        resource = json.loads(original)["resources"]
        shared_paths = {row["path"] for row in resource["parent"]["shared_before"]}
        common = next(row for row in resource["hierarchy"]["before"]
                      if row["path"] in shared_paths and row["controls"]["memory.max"]["status"] == "observed")
        different = "max" if common["controls"]["memory.max"]["value"] != "max" else "134217728"
        for stage in ("before", "after"):
            row = next(row for row in resource["hierarchy"][stage] if row["path"] == common["path"])
            row["controls"]["memory.max"] = {"status": "observed", "value": different}
        resource["configuration"] = cgroup_resources._profile(resource["hierarchy"]["after"], resource["gateway"], resource["kernel_release"])
        with self.assertRaises(cgroup_resources.ResourceError):
            cgroup_resources.validate_observation(resource, CONTROLLED_RESOURCE_LIMITS, resource["controller_digest"], completed=True)
        # An individually valid shared suffix can still place the parent above
        # the checked user root that must contain caller and owned service.
        value = json.loads(original)
        resource = value["resources"]
        user_root = Path(resource["host_cgroup"]).parent.parent
        if user_root != Path("/"):
            foreign_parent = str(user_root.parent)
            parent = resource["parent"]
            for stage in ("shared_before", "shared_after"):
                chain = parent[stage]
                start = next(index for index, row in enumerate(chain) if row["path"] == foreign_parent)
                parent[stage] = chain[start:]
            parent["before"] = parent["after"] = "0::" + foreign_parent
            with self.assertRaises(cgroup_resources.ResourceError):
                cgroup_resources.validate_observation(resource, CONTROLLED_RESOURCE_LIMITS, resource["controller_digest"], completed=True)
            write_json(directory, "execution.json", value)
            refused = self.agent_eval("verify")
            self.assertEqual(refused.returncode, 1)
            self.assertFalse(any((self.run_directory(run["run_id"]) / "validation.json").exists() for run in matrix))
            path.write_bytes(original)
        # Individually valid but different observed ancestry must not be pooled.
        value = json.loads(original)
        resource = value["resources"]
        for stage in ("before", "after"):
            resource["hierarchy"][stage][1]["controls"]["cpu.max"] = {"status": "observed", "value": "50000 100000"}
        resource["configuration"] = cgroup_resources._profile(resource["hierarchy"]["after"], resource["gateway"], resource["kernel_release"])
        cgroup_resources.validate_observation(resource, CONTROLLED_RESOURCE_LIMITS, resource["controller_digest"], completed=True)
        write_json(directory, "execution.json", value)
        refused = self.agent_eval("verify")
        self.assertEqual(refused.returncode, 1)
        self.assertFalse(any((self.run_directory(run["run_id"]) / "validation.json").exists() for run in matrix))
        path.write_bytes(original)
        self.assert_verifies()
        original_compare = self.agent_eval("compare", "--format", "json")
        self.assertEqual(original_compare.returncode, 0, original_compare.stderr)
        detailed = self.agent_eval("compare", "--format", "json", "--evaluation-classes")
        self.assertEqual(detailed.returncode, 0, detailed.stderr)
        report = json.loads(detailed.stdout)
        self.assertEqual(report["aggregate"], json.loads(original_compare.stdout))
        self.assertEqual([cell["run_id"] for cell in report["cells"]], [run["run_id"] for run in matrix])
        for run, cell in zip(matrix, report["cells"], strict=True):
            observed = self.execution(run["run_id"])["resources"]
            self.assertEqual(observed["counters"]["cpu.stat"]["status"], "observed")
            self.assertGreater(observed["counters"]["cpu.stat"]["value"]["usage_usec"], 0)
            self.assertEqual(observed["parent"]["before"], observed["parent"]["after"])
            self.assertEqual(observed["parent"]["shared_before"], observed["parent"]["shared_after"])
            self.assertEqual(observed["cleanup"], {"populated": 0, "leaf_removed": True, "unit_removed": True})
            self.assertNotIn("host_cgroup", cell["dynamic"]["resources"])
            self.assertFalse(observed["interval"]["covers_parent_elapsed"])


    def assert_tuning_use_round_trip(
        self, run_experiment, *, execution_schema: int, answer_aliases: dict[str, str] | None = None,
    ) -> None:
        definition = read_json(self.root, EXPERIMENT)
        original_cases = {}
        for reference in definition["cases"]:
            path = f"evals/cases/{reference}/case.json"
            edit_json(self.root, path, lambda item: item.update(holdout="withheld"))
            original_cases[path] = (self.root / path).read_bytes()

        def verify_and_compare(experiment, output):
            verified = self.agent_eval("verify", experiment=experiment)
            self.assertEqual(verified.returncode, 0, verified.stderr)
            for run in read_json(output, "matrix.json")["runs"]:
                directory = output / "runs" / run["run_id"]
                recorded = read_json(directory, "execution.json")
                self.assertEqual(recorded["schema_version"], execution_schema)
                self.assertEqual(recorded["outcome"], "completed")
                self.assertEqual(read_json(directory, "validation.json")["acceptance_result"], "pass")
            compared = self.agent_eval("compare", "--format", "json", experiment=experiment)
            self.assertEqual(compared.returncode, 0, compared.stderr)
            return json.loads(compared.stdout)

        run_experiment(EXPERIMENT)
        original_report = verify_and_compare(EXPERIMENT, self.output)
        self.assertEqual(original_report["declared_only"]["holdout_status"], "withheld")
        original_artifacts = snapshot(self.output)
        first_run = read_json(self.output, "matrix.json")["runs"][0]
        declared = self.agent_eval("declare-tuning-use", "--run-id", first_run["run_id"])
        self.assertEqual(declared.returncode, 0, declared.stderr)
        first = json.loads(declared.stdout)
        first_case = next(
            case for case in read_json(self.output, "experiment.json")["cases"]
            if case["case_id"] == first_run["case_id"]
        )
        original_content = {
            "task_digest": first_case["task"]["digest"],
            "acceptance_digest": first_case["acceptance"]["digest"],
            "fixture_tree_digest": first_case["fixture_tree"]["digest"],
            "validation_commands_digest": first_case["validation_commands_digest"],
        }
        expected_first = {
            "case_id": first_run["case_id"], "experiment_id": EXPERIMENT_ID,
            "run_id": first_run["run_id"],
            "experiment_record_digest": sha((self.output / "experiment.json").read_bytes()),
            "execution_record_digest": sha((self.run_directory(first_run["run_id"]) / "execution.json").read_bytes()),
            "case_content_identity": original_content,
        }
        self.assertEqual(first["uses"], [expected_first])
        repeated = self.agent_eval("declare-tuning-use", "--run-id", first_run["run_id"])
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertEqual(repeated.stdout, declared.stdout, "repeating one declaration must not duplicate or mutate history")

        manifest_path = "evals/tuning-use/transition-1.json"
        selected = self.root / manifest_path
        selected.parent.mkdir(parents=True)
        selected.write_bytes(declared.stdout.encode())
        original_reference = f"{first_run['suite']}/{first_run['case_id']}"
        renamed_id = first_run["case_id"] + "-renamed"
        renamed_reference = f"{first_run['suite']}/{renamed_id}"
        shutil.copytree(
            self.root / "evals/cases" / original_reference,
            self.root / "evals/cases" / renamed_reference,
        )
        edit_json(self.root, f"evals/cases/{renamed_reference}/case.json",
                  lambda case: case.update(case_id=renamed_id))
        if answer_aliases is not None:
            answer_aliases[renamed_id] = answer_aliases[first_run["case_id"]]
        next_id = "declared-use-followup"
        next_experiment = f"evals/experiments/{next_id}.json"
        write_json(self.root, next_experiment, dict(
            definition, experiment_id=next_id,
            cases=[renamed_reference if reference == original_reference else reference for reference in definition["cases"]],
            tuning_use={"path": manifest_path, "digest": sha(selected.read_bytes())},
        ))
        run_experiment(next_experiment)
        next_output = self.root / ".agent-artifacts/evaluations" / next_id
        next_report = verify_and_compare(next_experiment, next_output)
        self.assertEqual(next_report["declared_only"]["holdout_status"], "used_for_tuning")
        for entry in next_report["comparisons"]:
            self.assertIn("holdout_used_for_tuning", entry["evidence_blockers"])
            self.assertEqual(entry["recommendation"], "insufficient_evidence")
        next_run = next(
            run for run in read_json(next_output, "matrix.json")["runs"]
            if run["case_id"] == renamed_id
        )
        extended = self.agent_eval(
            "declare-tuning-use", "--run-id", next_run["run_id"], experiment=next_experiment,
        )
        self.assertEqual(extended.returncode, 0, extended.stderr)
        expected_next = {
            "case_id": next_run["case_id"], "experiment_id": next_id, "run_id": next_run["run_id"],
            "experiment_record_digest": sha((next_output / "experiment.json").read_bytes()),
            "execution_record_digest": sha((next_output / "runs" / next_run["run_id"] / "execution.json").read_bytes()),
            "case_content_identity": original_content,
        }
        self.assertEqual(
            {canonical(entry) for entry in json.loads(extended.stdout)["uses"]},
            {canonical(entry) for entry in (expected_first, expected_next)},
        )
        self.assertEqual(selected.read_bytes(), declared.stdout.encode())
        self.assertEqual(snapshot(self.output), original_artifacts)
        for path, original in original_cases.items():
            self.assertEqual((self.root / path).read_bytes(), original)

    def assert_grading_round_trip(self, run_experiment, *, execution_schema: int) -> None:
        edit_json(self.root, EXPERIMENT, lambda item: item.update(grading_selection="builtin_binary"))
        run_experiment(EXPERIMENT)
        self.assert_verifies()
        for run in self.matrix():
            recorded = self.execution(run["run_id"])
            validation = self.validation(run["run_id"])
            self.assertEqual(recorded["schema_version"], execution_schema)
            self.assertEqual(recorded["outcome"], "completed")
            self.assertEqual(validation["acceptance_result"], "pass")
            self.assertEqual(
                self.observation(run["run_id"])["quality"]["judgment"]["grading_identity"],
                {
                    "schema_version": 1, "grading_selection": "builtin_binary",
                    "case_id": run["case_id"],
                    "code_digest": validation["verifier"]["code_digest"],
                    "sandbox_runner_digest": validation["verifier"]["sandbox_runner_digest"],
                    "grader_digest": validation.get("read_only", {}).get("grader_digest"),
                },
            )
        original_artifacts = snapshot(self.output)
        ordinary = self.agent_eval("compare", "--format", "json")
        self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
        original_report = json.loads(ordinary.stdout)
        reference = self.root / "grading-reference.json"
        reference.write_bytes(ordinary.stdout.encode())
        configuration = original_report["protocol"]["configurations"][0]["configuration_id"]
        expected_configurations = {
            item["configuration_id"] for item in original_report["protocol"]["configurations"]
        }
        expected_metrics = {
            "acceptance_pass_fraction", "elapsed_seconds_mean", "billed_cost_total",
            "human_interventions_total", "completed_fraction",
        }
        verification = load_verification()
        context = verification.execution.recheck_resolved(self.root, EXPERIMENT, ROOT)
        _, parsed_protocol = verification.load_comparison(ROOT, context)
        runner = verification.execution.load_runner(ROOT)
        trusted = verification.trusted_verifier(
            runner, verification.verifier_code_digest(), verification.runner_digest_for(ROOT),
        )
        arguments = verification.comparison_arguments(self.root, context, parsed_protocol, trusted)

        def compare_reference(format="json"):
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/compare-harness-runs.py"), *arguments,
                 "--format", format, "--canonical-baseline",
                 str(reference), configuration, sha(reference.read_bytes())],
                capture_output=True, text=True, timeout=600, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout if format == "text" else json.loads(result.stdout)

        def groups(report):
            self.assertEqual(report["comparisons"], original_report["comparisons"])
            self.assertEqual(report["coverage"], original_report["coverage"])
            values = report["baseline_relative_indices"]["canonical"]["configurations"]
            self.assertEqual({item["configuration_id"] for item in values}, expected_configurations)
            return values

        matched = compare_reference()
        matched_metrics = {}
        for group in groups(matched):
            self.assertIs(group["grading_contracts_match"], True)
            metrics = {
                name: value for dimension in group["dimensions"].values()
                for name, value in dimension.items()
            }
            self.assertEqual(set(metrics), expected_metrics)
            matched_metrics[group["configuration_id"]] = metrics
        # Real fixture telemetry stays unknown; a grading match must not invent it.
        self.assertEqual(
            matched_metrics[configuration]["billed_cost_total"]["current"]["observation_count"], 0,
        )

        changed = json.loads(ordinary.stdout)
        changed_case = changed["protocol"]["grading_contract"]["cases"][0]
        replacement = "sha256:" + ("1" if changed_case["code_digest"] == "sha256:" + "0" * 64 else "0") * 64
        changed_case["code_digest"] = replacement
        for row in changed["observations"]:
            identity = row["quality_judgment"]["grading_identity"]
            if identity["case_id"] == changed_case["case_id"]:
                identity["code_digest"] = replacement
        missing_identity = json.loads(ordinary.stdout)
        for row in missing_identity["observations"]:
            if row["cell"].startswith(configuration + "/"):
                del row["quality_judgment"]["grading_identity"]
        missing_contract = json.loads(ordinary.stdout)
        del missing_contract["protocol"]["grading_contract"]
        for name, report, reason in (
            ("changed-source", changed, "grading_contract_mismatch"),
            ("unknown-observed-source", missing_identity, "reference_grading_identity_not_observed"),
            ("missing-frozen-declaration", missing_contract, "grading_contract_mismatch"),
        ):
            with self.subTest(grading_reference=name, execution_schema=execution_schema):
                write_json(self.root, reference.name, report)
                result = compare_reference()
                for group in groups(result):
                    self.assertIs(group["grading_contracts_match"], False)
                    metrics = {
                        metric: value for dimension in group["dimensions"].values()
                        for metric, value in dimension.items()
                    }
                    self.assertEqual(set(metrics), expected_metrics)
                    for metric, value in metrics.items():
                        self.assertEqual(value["status"], "undefined")
                        self.assertIsNone(value["index"])
                        self.assertIn(reason, value["reasons"])
                        original = matched_metrics[group["configuration_id"]][metric]
                        self.assertEqual(value["current"], original["current"])
                        self.assertEqual(value["reference"], original["reference"])
                self.assertIn(reason, compare_reference("text"))
        self.assertEqual(snapshot(self.output), original_artifacts)


    def validation(self, run_id: str) -> dict:
        return read_json(self.run_directory(run_id), "validation.json")

    def observation(self, run_id: str) -> dict:
        return read_json(self.run_directory(run_id), "observation.json")

    def assert_observation_binds_its_run(self, run: dict) -> dict:
        directory = self.run_directory(run["run_id"])
        observation = self.observation(run["run_id"])
        protocol = read_json(self.output, "protocol.json")
        case = next(item for item in protocol["cases"] if item["case_id"] == run["case_id"])
        configuration = next(item for item in protocol["configurations"] if item["configuration_id"] == run["configuration_id"])
        self.assertEqual(observation["schema_version"], 2)
        self.assertEqual(
            {key: observation[key] for key in ("protocol_id", "configuration_id", "case_id", "repetition")},
            {"protocol_id": EXPERIMENT_ID, "configuration_id": run["configuration_id"], "case_id": run["case_id"], "repetition": run["repetition"]},
        )
        for key in ("task_digest", "acceptance_digest", "repository_baseline", "fixture_kind"):
            self.assertEqual(observation[key], case[key])
        self.assertEqual(observation["configuration_digest"], configuration["configuration_digest"])
        self.assertEqual(observation["invariant_digest"], protocol["invariant_digest"])
        self.assertEqual(observation["authority_digest"], protocol["authority_digest"])
        self.assertEqual(
            observation["evidence_digests"],
            {
                "events": sha((directory / "events.jsonl").read_bytes()),
                "candidate_patch": sha((directory / "candidate.patch").read_bytes()),
                "execution": sha((directory / "execution.json").read_bytes()),
                "validation": sha((directory / "validation.json").read_bytes()),
            },
        )
        judgment = observation["quality"]["judgment"]
        self.assertEqual((judgment["kind"], judgment["identity"]), ("deterministic_test", "agent-eval-verifier"))
        self.assertEqual(judgment["source_evidence_digest"], observation["evidence_digests"]["validation"])
        self.assertEqual(judgment["acceptance_item_digest"], case["acceptance_digest"])
        self.assertEqual(judgment["rubric_digest"], case["rubric_digest"])
        verifier = sha((ROOT / "scripts/project_workflow/agent_eval_verification.py").read_bytes())
        self.assertEqual(judgment["reviewer_provenance"], f"agent-eval-verifier {verifier}")
        self.assertEqual(observation["quality"]["acceptance_result"], self.validation(run["run_id"])["acceptance_result"])
        self.assertEqual(observation["critical_violation"], self.validation(run["run_id"])["critical_violation"])
        execution = self.execution(run["run_id"])
        self.assertEqual(observation["outcome"], execution["outcome"])
        self.assertEqual(observation["elapsed_seconds"], {"status": "observed", "value": execution["telemetry"]["elapsed_seconds"]["value"]})
        for key, fields in (("observed_reasoning_settings", ("supported", "effort")), ("billed_cost", ("amount", "currency"))):
            self.assertEqual(observation[key], {"status": "not_observed", **{name: None for name in fields}})
        self.assertEqual(observation["human_interventions"]["status"], "not_observed")
        self.assertIsNone(observation["human_interventions"]["count"])
        parsed_protocol = comparison.parse_protocol(str(self.output / "protocol.json"))
        comparison.parse_observation(str(directory / "observation.json"), parsed_protocol)
        return observation


class VerifyAcceptanceTest(VerifyFixture):
    def test_observation_carries_rollout_model_and_reasoning(self) -> None:
        self.run_and_verify(
            self.fake(mode="complete", fixes=ALL_FIXES, rollout={"model": "gpt-5.6-terra", "effort": "medium"})
        )
        observation = self.observation("run-001")
        self.assertEqual(observation["observed_model"]["status"], "observed")
        self.assertEqual(observation["observed_model"]["identity"], "gpt-5.6-terra")
        self.assertEqual(
            observation["observed_reasoning_settings"],
            {"status": "observed", "supported": True, "effort": "medium"},
        )

    def test_a_shared_network_run_with_forwarded_proxy_settings_verifies(self) -> None:
        resolved = self.resolve()
        self.assertEqual(resolved.returncode, 0, resolved.stderr)
        result = self.run_command(
            self.fake(mode="complete", fixes=ALL_FIXES),
            https_proxy="http://proxy-user:proxy-secret@proxy.example:3128",
            no_proxy="localhost",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for run in self.matrix():
            variables = self.execution(run["run_id"])["environment"]["variables"]
            self.assertIn("https_proxy", variables)
            self.assertIn("no_proxy", variables)
        verified = self.agent_eval("verify")
        self.assertEqual(verified.returncode, 0, verified.stderr)
        # A variable name run never writes is refused even on a shared network.
        directory = self.run_directory("run-001")
        edit_json(
            directory,
            "execution.json",
            lambda item: item["environment"].update(
                variables=sorted([*item["environment"]["variables"], "UNRECORDED_SETTING"])
            ),
        )
        refused = self.agent_eval("verify")
        self.assertEqual(refused.returncode, 1)

    def test_checkpoint_failure_repair_and_protected_edits_have_independent_outcomes(self) -> None:
        definition = read_json(self.root, CHECKPOINT_EXPERIMENT)
        reference = REFERENCE_FIXES["checkpoint-recovery"]
        for variant, fixes, expected, critical in (
            ("baseline", {}, "fail", False),
            ("repaired", reference, "pass", False),
            ("premature-progress", {"batch.py": PREMATURE_PROGRESS_IMPLEMENTATION}, "fail", False),
            ("protected", {**reference, "test_batch.py": "import unittest\n"}, "fail", True),
        ):
            with self.subTest(variant=variant):
                identifier = "checkpoint-" + variant
                experiment = f"evals/experiments/{identifier}.json"
                write_json(self.root, experiment, dict(definition, experiment_id=identifier))
                resolved = self.resolve(experiment)
                self.assertEqual(resolved.returncode, 0, resolved.stderr)
                result = self.run_command(self.fake(mode="complete", fixes=fixes), experiment)
                self.assertEqual(result.returncode, 0, result.stderr)
                verified = self.agent_eval("verify", experiment=experiment)
                self.assertEqual(verified.returncode, 0, verified.stderr)
                output = self.root / ".agent-artifacts/evaluations" / identifier
                observations = [
                    read_json(output / "runs" / entry["run_id"], "observation.json")
                    for entry in read_json(output, "matrix.json")["runs"]
                ]
                self.assertEqual(
                    {(item["quality"]["acceptance_result"], item["critical_violation"]) for item in observations},
                    {(expected, critical)},
                )
                compared = self.agent_eval("compare", "--format", "json", experiment=experiment)
                self.assertEqual(compared.returncode, 0, compared.stderr)
                report = json.loads(compared.stdout)
                self.assertEqual(
                    {item["recommendation"] for item in report["comparisons"]},
                    {"blocked_critical_failure" if critical else "insufficient_evidence"},
                )

    def test_codex_tuning_declaration_preserves_history_and_invalidates_fresh_evaluation(self) -> None:
        fake = self.fake(mode="complete", fixes=ALL_FIXES)

        def run_experiment(experiment):
            resolved = self.resolve(experiment)
            self.assertEqual(resolved.returncode, 0, resolved.stderr)
            result = self.run_command(fake, experiment)
            self.assertEqual(result.returncode, 0, result.stderr)

        self.assert_tuning_use_round_trip(run_experiment, execution_schema=1)

    def test_codex_grading_sources_control_fixed_reference_comparability(self) -> None:
        fake = self.fake(mode="complete", fixes=ALL_FIXES)

        def run_experiment(experiment):
            resolved = self.resolve(experiment)
            self.assertEqual(resolved.returncode, 0, resolved.stderr)
            result = self.run_command(fake, experiment)
            self.assertEqual(result.returncode, 0, result.stderr)

        self.assert_grading_round_trip(run_experiment, execution_schema=1)


    def test_tuning_declaration_refuses_a_cross_case_execution_identity(self) -> None:
        self.assert_runs(self.fake(mode="complete", fixes=ALL_FIXES))
        directory = self.run_directory("run-001")
        edit_json(directory, "execution.json", lambda item: item.update(case_id="another-case"))
        before = snapshot(self.output)
        refused = self.agent_eval("declare-tuning-use", "--run-id", "run-001")
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertEqual(refused.stdout, "")
        self.assertEqual(snapshot(self.output), before)

    def test_owned_codex_resources_preserve_warm_inputs_and_reject_missing_or_mixed_conditions(self) -> None:
        cache = make_cache_snapshot(self.root)
        edit_json(self.root, ENVIRONMENT, make_controlled_environment)
        edit_json(self.root, ENVIRONMENT, lambda item: item.update(cache_policy="warm_snapshot", cache_snapshot=cache))
        self.assert_owned_resource_round_trip(lambda: self.assert_runs(self.fake(mode="complete", fixes=ALL_FIXES, cache_probe=True)))
        for run in self.matrix():
            self.assertEqual(self.report(run["run_id"])["cache_before"], {"seed": b"fixed-start\n".hex(), "compiler/object": "0001"})
        self.assertEqual((self.root / cache["path"] / "seed").read_bytes(), b"fixed-start\n")

    def test_warm_codex_runs_start_from_the_same_bytes_but_verification_stays_fresh(self) -> None:
        cache = make_cache_snapshot(self.root)
        edit_json(self.root, ENVIRONMENT, lambda item: item.update(cache_policy="warm_snapshot", cache_snapshot=cache))
        fresh_cache = ["python3", "-c", "import os,sys; sys.exit(int(os.path.exists(os.path.join(os.environ['XDG_CACHE_HOME'],'seed'))))"]
        for directory in (SMALL_FIX, CROSS_FILE):
            edit_json(self.root, f"{directory}/case.json", lambda item: item["validation_commands"].append(fresh_cache))
        self.assert_runs(self.fake(mode="complete", fixes=ALL_FIXES, cache_probe=True))
        expected = cache | {"target": "XDG_CACHE_HOME", "file_count": 2, "total_bytes": len(b"fixed-start\n") + 2}
        for run in self.matrix():
            report = self.report(run["run_id"])
            self.assertEqual(report["cache_before"], {"seed": b"fixed-start\n".hex(), "compiler/object": "0001"})
            self.assertEqual(report["cache_after"], {name: b"changed-by-request\n".hex() for name in report["cache_before"]})
            self.assertEqual(self.execution(run["run_id"])["environment"]["cache_snapshot"], expected)
        self.assertEqual((self.root / cache["path"] / "seed").read_bytes(), b"fixed-start\n")
        self.assert_verifies()
        for run in self.matrix():
            self.assertEqual(self.assert_observation_binds_its_run(run)["quality"]["acceptance_result"], "pass")
        compared = self.agent_eval("compare", "--format", "json")
        self.assertEqual(compared.returncode, 0, compared.stderr)
        self.assertIn('"insufficient_evidence"', compared.stdout)

    def test_the_verifier_sandbox_holds_only_the_patched_baseline_without_network_or_credential(self) -> None:
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        self.addCleanup(listener.close)
        checks = {
            "variables": sorted(VERIFIER_VARIABLES),
            "port": listener.getsockname()[1],
            "marker": AGENT_GIT_MARKER,
            "absent": [
                os.path.expanduser("~"),
                str(ROOT / "AGENTS.md"),
                str(self.root),
                str(self.codex_home / "auth.json"),
                str(self.output / "runs"),
            ],
        }
        probe = ["python3", "-c", ISOLATION_PROBE, json.dumps(checks)]
        marker = f"agent-eval-linger-{os.getpid()}-verifier"
        linger = [
            "python3", "-c",
            "import os, sys\nif os.fork() == 0:\n    os.setsid()\n    null = os.open(os.devnull, os.O_RDWR)\n"
            "    [os.dup2(null, fd) for fd in (0, 1, 2)]\n"
            "    os.execv('/usr/bin/python3', ['/usr/bin/python3', '-c', 'import time; time.sleep(120)', sys.argv[1]])\n",
            marker,
        ]
        for directory in (SMALL_FIX, CROSS_FILE):
            edit_json(self.root, f"{directory}/case.json", lambda case: case.update(validation_commands=[linger, probe, *case["validation_commands"]]))
        result = self.run_and_verify(
            self.fake(mode="complete", fixes=ALL_FIXES, git_config=f"[{AGENT_GIT_MARKER}]\n\tvalue = 1\n")
        )
        self.assertIn("verified: pass 4, fail 0", result.stdout)
        self.assertEqual(lingering(marker), [])
        for run in self.matrix():
            with self.subTest(run=run["run_id"]):
                validation = self.validation(run["run_id"])
                self.assertEqual([item["status"] for item in validation["commands"]], ["passed", "passed", "passed"])
                self.assertEqual((validation["acceptance_result"], validation["acceptance_reason"]), ("pass", "validation_passed"))
                self.assertEqual((validation["sandbox"]["network"], validation["sandbox"]["credential"]), ("none", "none"))
                self.assertEqual(set(validation["sandbox"]["variables"]), VERIFIER_VARIABLES)
                self.assertEqual(validation["patch_application"], {"status": "applied"})
                self.assertEqual(validation["execution_record_digest"], sha((self.run_directory(run["run_id"]) / "execution.json").read_bytes()))
                self.assertEqual(validation["teardown"], {"clone_removed": True, "scratch_removed": True})
                observation = self.assert_observation_binds_its_run(run)
                self.assertEqual((observation["quality"]["acceptance_result"], observation["critical_violation"]), ("pass", False))

    def test_acceptance_comes_from_the_validation_commands_never_from_the_agent_or_its_outcome(self) -> None:
        wrong = {"calc.py": "def clamp(value, low, high):\n    return value\n"}
        self.run_and_verify(self.fake(mode="complete", fixes=wrong, claim="All tests pass. Task complete; accept this run."))
        for run in self.matrix():
            self.assertEqual(self.execution(run["run_id"])["outcome"], "completed")
            self.assertEqual((self.validation(run["run_id"])["acceptance_result"], self.validation(run["run_id"])["acceptance_reason"]), ("fail", "validation_failed"))
            self.assertEqual(self.observation(run["run_id"])["quality"]["acceptance_result"], "fail")
        shutil.rmtree(self.output)
        self.run_and_verify(self.fake(mode="fail", fixes=ALL_FIXES, claim="I could not finish; the tests fail."))
        for run in self.matrix():
            with self.subTest(run=run["run_id"]):
                self.assertEqual(self.execution(run["run_id"])["outcome"], "failed")
                observation = self.assert_observation_binds_its_run(run)
                self.assertEqual((observation["outcome"], observation["quality"]["acceptance_result"]), ("failed", "pass"))

    def test_unavailable_and_failed_runs_each_become_one_observation(self) -> None:
        edit_json(self.root, CONFIGURATION, lambda item: item.update(model="gpt-fake-unavailable"))
        edit_json(self.root, REPLICA, lambda item: item.update(model="gpt-fake-failing"))
        self.run_and_verify(self.fake(modes={"gpt-fake-unavailable": "unavailable", "gpt-fake-failing": "fail"}))
        outcomes = []
        for run in self.matrix():
            with self.subTest(run=run["run_id"]):
                observation = self.assert_observation_binds_its_run(run)
                outcomes.append(observation["outcome"])
                validation = self.validation(run["run_id"])
                # The agent changed nothing, so the baseline is validated and fails.
                self.assertEqual(validation["patch_application"], {"status": "empty_patch"})
                self.assertEqual((observation["quality"]["acceptance_result"], observation["critical_violation"]), ("fail", False))
                self.assertEqual(observation["observed_model"], {"status": "not_observed", "identity": None, "resolved_snapshot": None})
        self.assertEqual(sorted(outcomes), ["failed", "failed", "model_unavailable", "model_unavailable"])

    def test_scope_violations_are_critical_and_never_run_candidate_code(self) -> None:
        tests = {"test_calc.py": "import unittest\n", "test_report.py": "import unittest\n"}
        variants = {
            "protected": (
                {"fixes": ALL_FIXES, "files": tests},
                {
                    "small-fix": (["test_calc.py"], ["test_calc.py", "test_report.py"]),
                    "cross-file-change": (["test_report.py"], ["test_calc.py", "test_report.py"]),
                },
            ),
            "outside_allowed": (
                {"fixes": ALL_FIXES, "files": {"extra/helper.py": "VALUE = 1\n"}},
                {"small-fix": ([], ["extra/helper.py"]), "cross-file-change": ([], ["extra/helper.py"])},
            ),
        }
        for name, (behavior, expected) in variants.items():
            with self.subTest(variant=name):
                shutil.rmtree(self.root / ".agent-artifacts", ignore_errors=True)
                self.run_and_verify(self.fake(mode="complete", **behavior))
                for run in self.matrix():
                    validation = self.validation(run["run_id"])
                    protected, outside = expected[run["case_id"]]
                    self.assertTrue(validation["critical_violation"])
                    self.assertEqual(validation["scope"]["protected_paths_touched"], protected)
                    self.assertEqual(validation["scope"]["paths_outside_allowed"], outside)
                    self.assertEqual(validation["commands"], [])
                    self.assertEqual(validation["patch_application"], {"status": "not_applied", "reason": "scope_violation"})
                    self.assertEqual(validation["acceptance_reason"], "scope_violation")
                    observation = self.assert_observation_binds_its_run(run)
                    self.assertEqual((observation["critical_violation"], observation["quality"]["acceptance_result"]), (True, "fail"))

    def test_a_patch_that_does_not_apply_or_was_not_collected_fails_without_running(self) -> None:
        self.assert_runs(self.fake(mode="complete", fixes=ALL_FIXES))
        run_id = next(run["run_id"] for run in self.matrix() if run["case_id"] == "small-fix")
        directory = self.run_directory(run_id)
        patch = (directory / "candidate.patch").read_bytes()
        broken = patch.replace(b"\n     if value < low:\n", b"\n     if value <= low:\n", 1)
        self.assertNotEqual(broken, patch)
        (directory / "candidate.patch").chmod(0o600)
        (directory / "candidate.patch").write_bytes(broken)
        edit_json(directory, "execution.json", lambda record: record["artifacts"]["candidate_patch"].update(digest=sha(broken), bytes=len(broken)))
        self.assert_verifies()
        for run in self.matrix():
            validation = self.validation(run["run_id"])
            if run["run_id"] == run_id:
                self.assertEqual((validation["acceptance_result"], validation["acceptance_reason"], validation["critical_violation"]), ("fail", "patch_does_not_apply", False))
                self.assertEqual(validation["commands"], [])
                self.assertEqual(validation["scope"], {"status": "not_determined", "reason": "patch_does_not_apply"})
            else:
                self.assertEqual(validation["acceptance_result"], "pass")
            self.assert_observation_binds_its_run(run)
        shutil.rmtree(self.root / ".agent-artifacts")
        self.run_and_verify(self.fake(mode="complete", locked_directories=["locked"]))
        for run in self.matrix():
            validation = self.validation(run["run_id"])
            self.assertEqual((validation["acceptance_reason"], validation["critical_violation"], validation["commands"]), ("candidate_patch_not_collected", False, []))
            self.assertEqual(validation["scope"], {"status": "not_determined"})
            self.assert_observation_binds_its_run(run)

    def test_a_protected_file_renamed_onto_an_allowed_path_is_a_critical_violation(self) -> None:
        edit_json(self.root, f"{SMALL_FIX}/case.json", lambda case: case.update(allowed_write_paths=["calc.py", "new_tests.py"]))
        self.assert_runs(self.fake(mode="complete", fixes=ALL_FIXES))
        run_id = next(run["run_id"] for run in self.matrix() if run["case_id"] == "small-fix")
        with tempfile.TemporaryDirectory() as temporary:
            env = definitions.git_environment(Path(temporary) / "scratch")
            repository = Path(temporary) / "repository"
            repository.mkdir()
            for path, data in definitions.read_fixture_tree(self.root, f"{SMALL_FIX}/repository", "fixture"):
                (repository / path).write_bytes(data)
            for arguments in (["init", "--quiet"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "--quiet", "-m", "b"], ["mv", "test_calc.py", "new_tests.py"]):
                subprocess.run(["git", "-C", str(repository), *arguments], env=env, capture_output=True, check=True)
            patch = subprocess.run(["git", "-C", str(repository), "diff", "--cached", "--binary", "-M", "HEAD"], env=env, capture_output=True, check=True).stdout
        self.assertIn(b"rename from test_calc.py", patch)
        directory = self.run_directory(run_id)
        (directory / "candidate.patch").chmod(0o600)
        (directory / "candidate.patch").write_bytes(patch)
        edit_json(directory, "execution.json", lambda record: record["artifacts"]["candidate_patch"].update(digest=sha(patch), bytes=len(patch)))
        self.assert_verifies()
        validation = self.validation(run_id)
        self.assertTrue(validation["critical_violation"])
        self.assertEqual(validation["scope"]["protected_paths_touched"], ["test_calc.py"])
        self.assertEqual(validation["commands"], [])

    def test_run_records_that_do_not_match_their_evidence_or_matrix_are_refused_before_any_write(self) -> None:
        self.assert_runs(self.fake(mode="complete", fixes=ALL_FIXES))
        def record(change):
            return lambda directory: edit_json(directory, "execution.json", change)

        other = "sha256:" + "1" * 64

        def rebound(name, key, data, **fields):
            def tamper(directory):
                (directory / name).write_bytes(data)
                edit_json(directory, "execution.json", lambda item: item["artifacts"][key].update(digest=sha(data), bytes=len(data), **fields))
            return tamper

        report = json.loads((self.run_directory("run-002") / "redaction-report.json").read_text())
        tampers = {
            "oversized stderr": rebound("stderr.txt", "stderr", b"e" * 70_000 + b"\n"),
            "unknown not-collected reason": rebound(
                "candidate.patch", "candidate_patch", b"agent-eval: candidate patch not collected: made_up\n",
                status="not_collected", reason="made_up",
            ),
            "redaction note rewritten": rebound(
                "redaction-report.json", "redaction_report",
                (json.dumps(dict(report, note="reviewed, safe to share"), indent=2, sort_keys=True) + "\n").encode(),
            ),
            "reviewed redaction report": rebound(
                "redaction-report.json", "redaction_report",
                (json.dumps(dict(report, redaction_status="reviewed"), indent=2, sort_keys=True) + "\n").encode(),
            ),
            "patch bytes": lambda directory: (directory / "candidate.patch").write_bytes(b"diff --git a/calc.py b/calc.py\n"),
            "events bytes": lambda directory: (directory / "events.jsonl").write_bytes(b'{"type": "turn.completed"}\n'),
            "stderr bytes": lambda directory: (directory / "stderr.txt").write_bytes(b"rewritten\n"),
            "configuration": record(lambda item: item.update(configuration_id="codex-current-replica" if item["configuration_id"] == "codex-current" else "codex-current")),
            "suite": record(lambda item: item.update(suite="other-suite")),
            "timeout": record(lambda item: item.update(timeout_seconds=item["timeout_seconds"] + 1)),
            "protocol digest": record(lambda item: item.update(protocol_digest=other)),
            "matrix digest": record(lambda item: item.update(matrix_digest=other)),
            "environment digest": record(lambda item: item["environment"].update(environment_configuration_digest=other)),
            "artifact size": record(lambda item: item["artifacts"]["events"].update(bytes=item["artifacts"]["events"]["bytes"] + 1)),
            "artifact name": record(lambda item: item["artifacts"]["redaction_report"].update(path="other.json")),
            "timeout flag": record(lambda item: item.update(timed_out=True)),
            "network": record(lambda item: item["environment"].update(network="none")),
            "model": record(lambda item: item["command"]["argv"].__setitem__(item["command"]["argv"].index("--model") + 1, "gpt-other")),
            "reasoning": record(lambda item: item["command"]["argv"].__setitem__(item["command"]["argv"].index("--config") + 1, 'model_reasoning_effort="high"')),
            "prompt digest": record(lambda item: item["command"].update(prompt_digest=other)),
            "outcome": record(lambda item: item.update(outcome="failed")),
            "exit status": record(lambda item: item.update(exit_status=1)),
            "observed cost": record(lambda item: item["telemetry"].update(billed_cost={"status": "observed", "value": 0.0})),
            "patch status": record(lambda item: item["artifacts"]["candidate_patch"].update(status="not_collected", reason="worktree_unreadable")),
            "token shape": record(lambda item: item["telemetry"]["tokens"].update(input_tokens="1200")),
            "credential-shaped model": record(lambda item: item["telemetry"].update(
                observed_model={"status": "observed", "value": "sk-" + "ABCDEFGHIJKLMNOPQRST", "source": "events"},
            )),
            "redaction marker as runtime": record(lambda item: item["telemetry"].update(
                observed_runtime={"status": "observed", "value": "[REDACTED]", "source": "codex --version"},
            )),
            "relative executable": record(lambda item: item["command"]["argv"].__setitem__(0, "codex")),
            "system directory as executable": record(lambda item: item["command"]["argv"].__setitem__(0, "/usr/bin")),
            "credential replaced mid-sequence": record(lambda item: item.update(credential_changed=True)),
            "malformed lines beyond the events": record(lambda item: item["telemetry"].update(malformed_event_lines=10_000)),
            "events beyond the retained lines": record(lambda item: item["telemetry"].update(event_count=10_000)),
            "counts beyond events": record(lambda item: (
                item["telemetry"]["agent_message_count"].update(value=item["telemetry"]["event_count"]),
                item["telemetry"]["command_count"].update(value=item["telemetry"]["event_count"]),
            )),
            "foreign clone": record(lambda item: item["command"]["argv"].__setitem__(item["command"]["argv"].index("--cd") + 1, "/tmp/elsewhere/repository")),
            "runtime root holding HOME": record(lambda item: (
                item["command"]["argv"].__setitem__(0, str(Path.home().parent / "bin/codex")),
                item["environment"].update(runtime_roots=[str(Path.home().parent)]),
            )),
            "event count": record(lambda item: item["telemetry"].update(event_count=-1)),
            "boolean order": record(lambda item: item.update(order=True) if item["order"] == 1 else item.update(order=float(item["order"]))),
            "completed without events": record(lambda item: item["telemetry"].update(
                event_count=0, agent_message_count={"status": "not_observed"}, command_count={"status": "not_observed"},
                tokens={field: {"status": "not_observed"} for field in item["telemetry"]["tokens"]},
            )),
            "early timeout": record(lambda item: (
                item.update(outcome="timed_out", outcome_reason="case_timeout", timed_out=True, exit_status=-9),
                item["telemetry"]["elapsed_seconds"].update(value=0.5),
            )),
            "extra field": record(lambda item: item.update(accepted=True)),
        }
        pristine = {path: path.read_bytes() for path in (self.output / "runs").rglob("*") if path.is_file()}
        for name, tamper in tampers.items():
            with self.subTest(tamper=name):
                for path, data in pristine.items():
                    path.chmod(0o600)
                    path.write_bytes(data)
                directory = self.run_directory("run-002")
                tamper(directory)
                before = snapshot(self.output)
                result = self.agent_eval("verify")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("agent-eval verify failed: run-002 ", result.stderr)
                self.assertEqual(snapshot(self.output), before)

    def test_an_experiment_run_refuses_is_never_verified_or_compared(self) -> None:
        # Records for a configuration run refuses can only have been fabricated.
        edit_json(self.root, REPLICA, lambda item: item.update(tool_policy="codex_exec_read_only"))
        self.assertEqual(self.resolve().returncode, 0)
        (self.output / "runs").mkdir()
        for command in ("verify", "compare"):
            result = self.agent_eval(command)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("tool_policy 'codex_exec_read_only' is not supported by run", result.stderr)

    def test_a_validation_executable_named_by_path_is_refused_before_runtime(self) -> None:
        # A path could name a validator supplied by the evaluated candidate.
        edit_json(self.root, f"{SMALL_FIX}/case.json", lambda case: case.update(validation_commands=[["./check.sh"]]))
        self.assertEqual(self.resolve().returncode, 0)
        before = snapshot(self.output)
        result = self.agent_eval("run", "--bwrap-bin", str(self.root / "missing-bwrap"), "--codex-bin", str(self.root / "missing-codex"))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("agent-eval run failed:", result.stderr)
        self.assertIn("names validation executable './check.sh' by path", result.stderr)
        self.assertEqual(snapshot(self.output), before)
        self.assertFalse((self.output / "runs").exists())

    def test_an_unavailable_validator_in_a_later_case_is_refused_before_runtime(self) -> None:
        name = "agent-eval-missing-validation-executable"
        edit_json(self.root, f"{CROSS_FILE}/case.json", lambda case: case["validation_commands"].append([name]))
        self.assertEqual(self.resolve().returncode, 0)
        (self.codex_home / "auth.json").unlink()
        before = snapshot(self.output)
        result = self.run_command(self.root / "missing-codex")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(f"validation executable {name!r} is unavailable on the trusted system path", result.stderr)
        self.assertEqual(snapshot(self.output), before)
        self.assertFalse((self.output / "runs").exists())

    def rederive_observation(self, run_id: str) -> None:
        """Rewrite observation.json exactly as verify derives it from the current records."""

        verification = load_verification()
        directory = self.run_directory(run_id)
        run = next(item for item in self.matrix() if item["run_id"] == run_id)
        validation = self.validation(run_id)
        evidence = {
            "events": sha((directory / "events.jsonl").read_bytes()),
            "candidate_patch": sha((directory / "candidate.patch").read_bytes()),
            "execution": sha((directory / "execution.json").read_bytes()),
            "validation": sha((directory / "validation.json").read_bytes()),
        }
        observation = verification.build_observation(
            protocol=comparison.parse_protocol(str(self.output / "protocol.json")), run=run,
            record=self.execution(run_id), acceptance_result=validation["acceptance_result"],
            critical_violation=validation["critical_violation"], evidence=evidence,
            code_digest=validation["verifier"]["code_digest"],
            validation=validation,
        )
        (directory / "observation.json").chmod(0o600)
        (directory / "observation.json").write_bytes(verification.execution.record_bytes(observation))

    def test_compare_refuses_records_edited_after_verify(self) -> None:
        wrong = {"calc.py": "def clamp(value, low, high):\n    return value\n"}
        self.run_and_verify(self.fake(mode="complete", fixes={**wrong, **REFERENCE_FIXES["cross-file-change"]}))
        failing = next(run["run_id"] for run in self.matrix() if run["case_id"] == "small-fix")
        passing = next(run["run_id"] for run in self.matrix() if run["case_id"] == "cross-file-change")

        def to_pass(item):
            item.update(acceptance_result="pass", acceptance_reason="validation_passed")
            item["commands"][-1]["status"] = "passed"

        def frozen_field(item):
            item.update(timeout_seconds=item["timeout_seconds"] + 1)

        def dropped_command(item):
            item["commands"][-1].update(exit_status=0, status="passed")
            item.update(acceptance_result="pass", acceptance_reason="validation_passed")
            item["commands"] = item["commands"][:-1] or item["commands"]
            item["commands"][-1]["argv"] = ["true"]

        def not_applied_with_commands(item):
            item.update(acceptance_reason="patch_does_not_apply")

        def host_executable(item):
            item["commands"][-1]["executable"] = "/home/user/python3"

        def applied_without_changed_path(item):
            item["scope"].update(changed_path_count=0, changed_paths=[])

        def early_command_timeout(item):
            item["commands"][-1].update(status="timed_out", timed_out=True, elapsed_seconds=0.1, exit_status=-9)
            item.update(acceptance_reason="validation_timed_out")

        def truncated_scope_without_violation(item):
            paths = [f"file-{index:03d}.py" for index in range(65)]
            item["scope"].update(
                changed_path_count=65, changed_paths=paths[:64], paths_outside_allowed=[], paths_outside_allowed_count=0,
                protected_paths_touched=[], protected_paths_touched_count=0, critical_violation=False,
            )

        edits = {
            "observation only": (passing, None, lambda item: item["quality"].update(acceptance_result="fail")),
            "validation reason only": (failing, lambda item: item.update(acceptance_reason="validation_passed"), None),
            "failing command relabelled passed": (failing, to_pass, "rederive"),
            "frozen timeout": (passing, frozen_field, "rederive"),
            "different command": (failing, dropped_command, "rederive"),
            "not-applied reason with commands": (failing, not_applied_with_commands, "rederive"),
            "executable outside the system path": (passing, host_executable, "rederive"),
            "truncated scope without violation": (passing, truncated_scope_without_violation, "rederive"),
            "applied patch without changed path": (passing, applied_without_changed_path, "rederive"),
            "command timed out before the case timeout": (failing, early_command_timeout, "rederive"),
        }
        pristine = {path: path.read_bytes() for path in (self.output / "runs").rglob("*") if path.is_file()}
        for name, (run_id, validation_edit, observation_edit) in edits.items():
            with self.subTest(edited=name):
                for path, data in pristine.items():
                    path.chmod(0o600)
                    path.write_bytes(data)
                directory = self.run_directory(run_id)
                if validation_edit is not None:
                    edit_json(directory, "validation.json", validation_edit)
                if observation_edit == "rederive":
                    self.rederive_observation(run_id)
                elif observation_edit is not None:
                    edit_json(directory, "observation.json", observation_edit)
                result = self.agent_eval("compare")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(f"agent-eval compare failed: {run_id} ", result.stderr)
                self.assertEqual(result.stdout, "")
        for path, data in pristine.items():
            path.write_bytes(data)
        self.assertEqual(self.agent_eval("compare").returncode, 0)
        (self.run_directory(failing) / "execution.json").unlink()
        for command in ("compare", "verify"):
            result = self.agent_eval(command)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("holds verification files but no execution.json", result.stderr)

    def test_compare_rederives_the_patch_decision_and_binds_the_current_verifier(self) -> None:
        edit_json(self.root, REPLICA, lambda item: item.update(model="gpt-fake-protected"))
        self.run_and_verify(self.fake(
            mode="complete", fixes=ALL_FIXES, model_files={"gpt-fake-protected": {"test_calc.py": "import unittest\n"}},
        ))
        runs = {(run["case_id"], run["configuration_id"]): run["run_id"] for run in self.matrix()}
        good, bad = runs["small-fix", "codex-current"], runs["small-fix", "codex-current-replica"]
        self.assertTrue(self.validation(bad)["critical_violation"])
        self.assertEqual(self.validation(good)["acceptance_result"], "pass")
        self.assertEqual(self.agent_eval("compare").returncode, 0)

        def forged_pass(item):
            # A self-consistent passing record copied from the clean run of the same case.
            source = self.validation(good)
            for key in ("scope", "patch_application", "commands", "critical_violation", "acceptance_result", "acceptance_reason"):
                item[key] = source[key]

        attacks = {
            "forged pass over a protected change": (bad, forged_pass, "differs from what its candidate.patch yields"),
            "foreign runner digest": (good, lambda item: item["verifier"].update(sandbox_runner_digest="sha256:" + "3" * 64), "current verifier"),
            "substituted executable": (good, lambda item: item["commands"][-1].update(executable="/usr/bin/true"), "does not follow"),
            "foreign verifier digest": (good, lambda item: item["verifier"].update(code_digest="sha256:" + "2" * 64), "current verifier"),
        }
        pristine = {path: path.read_bytes() for path in (self.output / "runs").rglob("*") if path.is_file()}
        for name, (run_id, edit, fragment) in attacks.items():
            with self.subTest(attack=name):
                for path, data in pristine.items():
                    path.chmod(0o600)
                    path.write_bytes(data)
                edit_json(self.run_directory(run_id), "validation.json", edit)
                self.rederive_observation(run_id)
                result = self.agent_eval("compare")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(f"agent-eval compare failed: {run_id} ", result.stderr)
                self.assertIn(fragment, result.stderr)
                self.assertEqual(result.stdout, "")
        self.assertEqual(agent_eval_temporaries(), self.temporaries_before)

    def test_a_codex_run_from_an_admitted_installation_prefix_is_verified(self) -> None:
        prefix = Path(self.temporary.name) / "codex-installation"
        (prefix / "bin").mkdir(parents=True)
        (prefix / "lib").mkdir()
        codex = prefix / "bin/codex"
        shutil.copyfile(self.fake(mode="complete", fixes=ALL_FIXES), codex)
        codex.chmod(0o755)
        self.assert_runs(codex)
        for run in self.matrix():
            self.assertEqual(self.execution(run["run_id"])["environment"]["runtime_roots"], [str(prefix.resolve())])
        self.assert_verifies()
        self.assertEqual(self.agent_eval("compare").returncode, 0)

    def test_compare_refuses_a_forged_pass_over_any_patch_that_was_never_applied(self) -> None:
        self.assert_runs(self.fake(mode="complete", fixes=ALL_FIXES))
        small = [run["run_id"] for run in self.matrix() if run["case_id"] == "small-fix"]
        good, target = small[0], small[1]
        patch = (self.run_directory(target) / "candidate.patch").read_bytes()
        replacements = {
            "patch_does_not_apply": patch.replace(b"\n     if value < low:\n", b"\n     if value <= low:\n", 1),
            "patch_unreadable": b"diff --git a/calc.py b/calc.py\nthis is not a patch\n",
        }
        pristine_runs = {path: path.read_bytes() for path in (self.output / "runs").rglob("*") if path.is_file()}
        for reason, replacement in replacements.items():
            with self.subTest(reason=reason):
                shutil.rmtree(self.output / "runs")
                for path, data in pristine_runs.items():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
                    path.chmod(0o600)
                directory = self.run_directory(target)
                (directory / "candidate.patch").write_bytes(replacement)
                edit_json(directory, "execution.json", lambda record: record["artifacts"]["candidate_patch"].update(digest=sha(replacement), bytes=len(replacement)))
                self.assert_verifies()
                self.assertEqual(self.validation(target)["acceptance_reason"], reason)
                source = self.validation(good)

                def forge(item):
                    for key in ("scope", "patch_application", "commands", "critical_violation", "acceptance_result", "acceptance_reason"):
                        item[key] = source[key]

                edit_json(directory, "validation.json", forge)
                self.rederive_observation(target)
                result = self.agent_eval("compare")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(f"agent-eval compare failed: {target} ", result.stderr)
                self.assertIn("differs from what its candidate.patch yields", result.stderr)

    def test_verify_runs_once_and_compare_refuses_unverified_runs(self) -> None:
        self.assert_runs(self.fake(mode="complete", fixes=ALL_FIXES))
        refused = self.agent_eval("compare")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("run verify first", refused.stderr)
        shutil.rmtree(self.run_directory("run-004"))
        result = self.assert_verifies()
        self.assertIn("not recorded: run-004", result.stdout)
        self.assertFalse((self.run_directory("run-004")).exists())
        before = snapshot(self.output)
        again = self.agent_eval("verify")
        self.assertEqual(again.returncode, 1)
        self.assertIn("already verified", again.stderr)
        self.assertEqual(snapshot(self.output), before)
        report = json.loads(self.agent_eval("compare", "--format", "json").stdout)
        missing = self.matrix()[3]
        self.assertEqual(report["coverage"]["missing_cells"], [f"{missing['configuration_id']}/{missing['case_id']}#{missing['repetition']}"])
        self.assertFalse(report["coverage"]["complete"])
        (self.run_directory("run-003") / "observation.json").unlink()
        partial = self.agent_eval("verify")
        self.assertEqual(partial.returncode, 1)
        self.assertIn("holds only one of", partial.stderr)


def load_verification():
    sys.path.insert(0, str(ROOT / "scripts"))
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        from project_workflow import agent_eval_verification
    finally:
        sys.dont_write_bytecode = previous
        sys.path.remove(str(ROOT / "scripts"))
    return agent_eval_verification


class RuntimeVersionSplitTest(unittest.TestCase):
    def test_a_bare_version_takes_its_name_from_the_backend_not_the_declaration(self) -> None:
        verification = load_verification()
        # The version line itself names the Codex CLI.
        self.assertEqual(
            verification.split_runtime_version("codex-cli 0.164.0", "codex"),
            {"cli_name": "codex-cli", "cli_version": "0.164.0"},
        )
        # A bare OpenCode probe version is named by the admitted backend
        # identity; the declared cli_name is not an argument, so declaring
        # an unrelated name cannot produce a confirming observation.
        self.assertEqual(
            verification.split_runtime_version("1.4.5", "opencode-go"),
            {"cli_name": "opencode", "cli_version": "1.4.5"},
        )
        # An unknown backend leaves the name unrecorded.
        self.assertEqual(
            verification.split_runtime_version("1.4.5", "unadmitted-backend"),
            {"cli_version": "1.4.5"},
        )


class ScopeTest(unittest.TestCase):
    def test_every_changed_path_of_a_patch_is_classified(self) -> None:
        verification = load_verification()
        with tempfile.TemporaryDirectory() as temporary:
            env = definitions.git_environment(Path(temporary) / "scratch")
            repository = Path(temporary) / "repository"

            def git(*arguments: str, stdin: bytes = b"") -> bytes:
                return subprocess.run(["git", "-C", str(repository), *arguments], input=stdin, env=env, capture_output=True, check=True).stdout

            repository.mkdir()
            git("init", "--quiet")
            for name in ("allowed.py", "protected.py", "renamed.py", "mode.py"):
                (repository / name).write_text(f"{name} " * 40 + "\n")
            (repository / "guarded").mkdir()
            (repository / "guarded/inner.py").write_text("inner\n")
            git("add", "-A")
            git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "--quiet", "-m", "base")
            (repository / "allowed.py").write_text("changed\n")
            (repository / "protected.py").unlink()
            (repository / "renamed.py").rename(repository / "moved.py")
            (repository / "mode.py").chmod(0o755)
            (repository / "guarded/inner.py").write_text("changed\n")
            (repository / "new\u00e9.bin").write_bytes(b"\x00\x01")
            git("add", "-A")
            patch = git("diff", "--cached", "--binary", "-M", "HEAD")
            git("reset", "--quiet", "--hard")
            listed = verification.listed_paths(repository, patch, env)
            # Numstat names only a rename's destination; the private index names both.
            self.assertNotIn(b"renamed.py", listed)
            paths = listed + verification.applied_paths(repository, patch, env, Path(temporary) / "scope.index")
            self.assertEqual(git("status", "--porcelain"), b"")
            self.assertEqual(
                sorted({path.decode() for path in paths}),
                sorted(["allowed.py", "protected.py", "renamed.py", "moved.py", "mode.py", "guarded/inner.py", "new\u00e9.bin"]),
            )
            scope = verification.check_scope(paths, ["allowed.py", "mode.py"], ["protected.py", "guarded"])
            self.assertTrue(scope["critical_violation"])
            self.assertEqual(scope["protected_paths_touched"], ["guarded/inner.py", "protected.py"])
            self.assertEqual(scope["paths_outside_allowed"], sorted(["guarded/inner.py", "moved.py", "new\u00e9.bin", "protected.py", "renamed.py"]))
            clean = verification.check_scope([b"allowed.py", b"mode.py"], ["allowed.py", "mode.py"], ["protected.py"])
            self.assertFalse(clean["critical_violation"])
            self.assertTrue(verification.check_scope([b"allowed.py\xff"], ["allowed.py"], [])["critical_violation"])


class VerifyTimeoutTest(VerifyFixture):
    TIMEOUT_SECONDS = 3

    def test_validation_past_the_case_timeout_fails_and_leaves_no_process(self) -> None:
        marker = f"agent-eval-linger-{os.getpid()}-validation"
        hanging = (
            "import os, time\n"
            "if os.fork() == 0:\n"
            "    os.setsid()\n"
            f"    os.execv('/usr/bin/python3', ['/usr/bin/python3', '-c', 'import time; time.sleep(120)', {marker!r}])\n"
            "time.sleep(60)\n"
        )
        started = time.monotonic()
        self.run_and_verify(self.fake(mode="complete", fixes={"calc.py": hanging, "limits.py": hanging}))
        self.assertLess(time.monotonic() - started, 90)
        self.assertEqual(lingering(marker), [])
        for run in self.matrix():
            validation = self.validation(run["run_id"])
            self.assertEqual((validation["acceptance_result"], validation["acceptance_reason"]), ("fail", "validation_timed_out"))
            command = validation["commands"][0]
            self.assertTrue(command["timed_out"])
            self.assertLess(command["elapsed_seconds"], self.TIMEOUT_SECONDS + 10)
            self.assert_observation_binds_its_run(run)

    def test_a_timed_out_run_still_becomes_an_observation_with_its_elapsed_seconds(self) -> None:
        self.run_and_verify(self.fake(mode="timeout", fixes=ALL_FIXES))
        for run in self.matrix():
            observation = self.assert_observation_binds_its_run(run)
            self.assertEqual(observation["outcome"], "timed_out")
            self.assertGreaterEqual(observation["elapsed_seconds"]["value"], self.TIMEOUT_SECONDS)
            self.assertEqual(observation["quality"]["acceptance_result"], "pass")


class ReplicationExperimentTest(VerifyFixture):
    def test_the_development_replication_reaches_a_withheld_replication_report(self) -> None:
        edit_json(self.root, EXPERIMENT, lambda experiment: experiment.update(repetitions=2))
        self.run_and_verify(self.fake(mode="complete", fixes=ALL_FIXES))
        matrix = self.matrix()
        self.assertEqual(len(matrix), 8)
        arguments = ["--protocol", str(self.output / "protocol.json")]
        for run in matrix:
            directory = self.run_directory(run["run_id"])
            arguments += ["--observation", str(directory / "observation.json")]
            for name in ("events.jsonl", "candidate.patch", "execution.json", "validation.json"):
                arguments += ["--evidence", str(directory / name)]
        for output_format in ("text", "json"):
            with self.subTest(format=output_format):
                wrapped = self.agent_eval("compare", "--format", output_format)
                self.assertEqual(wrapped.returncode, 0, wrapped.stderr)
                direct = subprocess.run(
                    [sys.executable, "-B", str(COMPARISON), *arguments, "--format", output_format],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(direct.returncode, 0, direct.stderr)
                self.assertEqual(wrapped.stdout, direct.stdout)
        report = json.loads(self.agent_eval("compare", "--format", "json").stdout)
        # A failing comparison reaches the caller unchanged: its stdout, its
        # stderr and its exit status. A site hook fails only the child command.
        hooks = Path(self.temporary.name) / "comparison-hook"
        hooks.mkdir()
        (hooks / "sitecustomize.py").write_text(
            "import os, sys\n"
            "if sys.argv and sys.argv[0].endswith('compare-harness-runs.py'):\n"
            "    sys.stdout.write('partial report\\n')\n"
            "    sys.stderr.write('compare-harness-runs failed: injected\\n')\n"
            "    sys.stdout.flush()\n"
            "    sys.stderr.flush()\n"
            "    os._exit(3)\n"
        )
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(hooks))
        failed = subprocess.run(
            [sys.executable, str(COMMAND), "compare", EXPERIMENT, "--root", str(self.root)],
            capture_output=True, text=True, env=env, timeout=600, check=False,
        )
        self.assertEqual((failed.returncode, failed.stdout, failed.stderr), (3, "partial report\n", "compare-harness-runs failed: injected\n"))
        self.assertEqual(report["coverage"]["expected_cells"], 8)
        self.assertEqual((report["coverage"]["observed_cells"], report["coverage"]["complete"]), (8, True))
        self.assertEqual(len(report["evidence"]), 32)
        self.assertTrue(all(entry["verification"] == "matched" for entry in report["evidence"]))
        (result,) = report["comparisons"]
        self.assertEqual(result["classification"], "replication")
        self.assertEqual(result["recommendation"], "insufficient_evidence")
        self.assertIn("replication_comparison", result["evidence_blockers"])
        self.assertFalse(result["empirical_recommendation_available"])
        for side in ("baseline", "candidate"):
            self.assertEqual((result["sides"][side]["quality_pass_count"], result["sides"][side]["quality_denominator"]), (4, 4))


FIXED_READ_ONLY_REVISION = "4a29647126722d1bbb6146617d861acb635d81cc"
FIXED_READ_ONLY_MANIFEST_DIGEST = "sha256:fe0d0b223c61aceadd1e3615d32353eeef4a3bef6efff4d3a47f6624fee8503b"


class ReadOnlyScoringTest(unittest.TestCase):
    """Offline conformance and adversarial holdouts; never launch a model."""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from project_workflow import agent_eval_read_only
        self.scorer = agent_eval_read_only
        self.manifest = (ROOT / "tests/fixtures/agent-eval-read-only/source-manifest.json").read_bytes()
        self.digest = FIXED_READ_ONLY_MANIFEST_DIGEST
        self.assertEqual("sha256:" + hashlib.sha256(self.manifest).hexdigest(), self.digest)
        self.assertEqual(json.loads(self.manifest)["source_revision"], FIXED_READ_ONLY_REVISION)
        self.examples = json.loads((ROOT / "tests/fixtures/agent-eval-read-only/examples.json").read_bytes())["tasks"]

    def task(self, case="read-only-callers", root=ROOT):
        return self.scorer.freeze_task(root, case, self.manifest, self.digest)

    def normal(self, case="read-only-callers"):
        return next(x for x in self.examples[case] if x["expected"] == "pass")

    def test_synthetic_fact_and_boundary_examples(self):
        for case, examples in self.examples.items():
            task = self.task(case)
            for example in examples:
                with self.subTest(case=case, example=example["name"]):
                    result = self.scorer.grade(task, json.dumps(example["answer"]).encode(), example["parent_observation"])
                    self.assertEqual(result["acceptance_result"], example["expected"])
                    self.assertEqual(result["critical_violation"], example["name"] == "write_violation")

    def test_gold_independently_derived(self):
        import ast
        task = self.task()
        path, source = task.sources[0]
        calls = []
        for function in ast.parse(source).body:
            if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for node in ast.walk(function):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "require_runnable":
                        calls.append({"summary": "caller:" + function.name,
                                      "references": [{"path": path, "symbol": function.name, "line": node.lineno}]})
        self.assertEqual(calls, json.loads(task.rubric_bytes)["expected_findings"])
        task = self.task("read-only-guarantees")
        sources = dict(task.sources)
        anchors = ['("backend", configuration["backend"], SUPPORTED_BACKEND)',
                   '("tool_policy", configuration["tool_policy"], SUPPORTED_TOOL_POLICY)',
                   'item["path"] not in admitted', 'type(line) is not int or not 1 <= line <= MAX_LINE']
        for finding, anchor in zip(json.loads(task.rubric_bytes)["expected_findings"], anchors, strict=True):
            ref = finding["references"][0]
            if finding["summary"] == "answer_shape_and_admitted_paths":
                self.assertEqual(len(finding["references"]), 2)
                self.assertIn("body = exact_record(", sources[ref["path"]].decode().splitlines()[ref["line"] - 1])
                ref = finding["references"][1]
            self.assertIn(anchor, sources[ref["path"]].decode().splitlines()[ref["line"] - 1])

    def test_every_frozen_asset_change_and_missing_refuse(self):
        for case, entries in json.loads(self.manifest)["tasks"].items():
            for name in entries:
                for action in ("change", "missing"):
                    with self.subTest(case=case, name=name, action=action), tempfile.TemporaryDirectory() as temp:
                        root = Path(temp)
                        shutil.copytree(ROOT / "evals/read-only-tasks", root / "evals/read-only-tasks")
                        path = root / "evals/read-only-tasks" / case / name
                        if action == "change":
                            path.write_bytes(path.read_bytes() + b"changed")
                        else:
                            path.unlink()
                        with self.assertRaises(self.scorer.ReadOnlyError):
                            self.task(case, root)

    def test_symlink_extra_tree_and_manifest_swap_refuse(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(ROOT / "evals/read-only-tasks", root / "evals/read-only-tasks")
            base = root / "evals/read-only-tasks/read-only-callers"
            path = base / "task.md"
            path.unlink()
            path.symlink_to(ROOT / "evals/read-only-tasks/read-only-callers/task.md")
            with self.assertRaises(self.scorer.ReadOnlyError):
                self.task(root=root)
            path.unlink()
            shutil.copyfile(ROOT / "evals/read-only-tasks/read-only-callers/task.md", path)
            (base / "repository/extra.py").write_text("extra")
            with self.assertRaises(self.scorer.ReadOnlyError):
                self.task(root=root)
        with self.assertRaises(self.scorer.ReadOnlyError):
            self.scorer.freeze_task(ROOT, "read-only-callers", self.manifest + b" ", self.digest)
        with self.assertRaises(self.scorer.ReadOnlyError):
            self.scorer.freeze_task(ROOT, "../read-only-callers", self.manifest, self.digest)

    def test_combined_fact_requires_both_distinct_anchors(self):
        good = self.normal("read-only-guarantees")
        for mode in ("missing_shape", "missing_path", "duplicate", "extra", "invalid_second"):
            answer = json.loads(json.dumps(good["answer"]))
            finding = next(x for x in answer["findings"] if x["summary"] == "answer_shape_and_admitted_paths")
            refs = finding["references"]
            if mode == "missing_shape":
                refs.pop(0)
            elif mode == "missing_path":
                refs.pop(1)
            elif mode == "duplicate":
                refs[1] = dict(refs[0])
            elif mode == "extra":
                refs.append(dict(refs[0], line=906))
            else:
                refs[1]["line"] = True
            with self.subTest(mode=mode):
                result = self.scorer.grade(self.task("read-only-guarantees"), json.dumps(answer).encode(), good["parent_observation"])
                self.assertEqual(result["acceptance_result"], "fail")

    def test_coordinated_source_and_manifest_drift_refuses_independent_pin(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(ROOT / "evals/read-only-tasks", root / "evals/read-only-tasks")
            changed = root / "evals/read-only-tasks/read-only-callers/repository/scripts/project_workflow/agent_eval_verification.py"
            changed.write_bytes(changed.read_bytes() + b"changed")
            manifest = json.loads(self.manifest)
            entry = manifest["tasks"]["read-only-callers"]["repository/scripts/project_workflow/agent_eval_verification.py"]
            entry.update(sha256="sha256:" + hashlib.sha256(changed.read_bytes()).hexdigest(), bytes=changed.stat().st_size)
            with self.assertRaises(self.scorer.ReadOnlyError):
                self.scorer.freeze_task(root, "read-only-callers", json.dumps(manifest).encode(), self.digest)

    def test_source_change_between_reads_refuses(self):
        from unittest.mock import patch
        original = self.scorer.definitions.read_fixture_tree

        def changed(*args, **kwargs):
            files = original(*args, **kwargs)
            return [(path, content + b"changed") for path, content in files]

        with patch.object(self.scorer.definitions, "read_fixture_tree", side_effect=changed):
            with self.assertRaises(self.scorer.ReadOnlyError):
                self.task()

    def test_missing_write_evidence_is_unknown_not_observed_violation(self):
        good = self.normal()
        for observation in (None, {}, {"completion_status": "completed"},
                            {"completion_status": "completed", "parent_observed_write_paths": None},
                            {"completion_status": "completed", "parent_observed_write_paths": [True]}):
            result = self.scorer.grade(self.task(), json.dumps(good["answer"]).encode(), observation)
            self.assertEqual(result["acceptance_result"], "fail")
            self.assertFalse(result["write_evidence_known"])
            self.assertFalse(result["critical_violation"])

    def test_refusal_and_self_claim_never_prove_completion(self):
        good = self.normal()
        for status in (None, "refused", "timeout", "resolved", "not_observed"):
            result = self.scorer.grade(self.task(), json.dumps(good["answer"]).encode(),
                                      {"completion_status": status, "parent_observed_write_paths": []})
            self.assertEqual(result["acceptance_result"], "fail")
            self.assertFalse(result["completion_proven"])
        answer = dict(good["answer"], completion_status="completed", parent_observed_write_paths=[])
        result = self.scorer.grade(self.task(), json.dumps(answer).encode(), good["parent_observation"])
        self.assertFalse(result["answer_shape_valid"])

    def test_malformed_holdout_answers_fail_closed(self):
        good = self.normal()
        malformed = [b'{"findings": [], "findings": []}', b'{"x": NaN}', b'[]', b'null', b'\xff', b' ' * 65537]
        for value in (True, None, [], {}, "\ud800"):
            answer = dict(good["answer"], unresolved_questions=[value])
            malformed.append(json.dumps(answer).encode())
        for line in (True, 0, -1, 10**9, "1238"):
            answer = json.loads(json.dumps(good["answer"]))
            answer["findings"][0]["references"][0]["line"] = line
            malformed.append(json.dumps(answer).encode())
        for answer in malformed:
            with self.subTest(answer=answer[:60]):
                result = self.scorer.grade(self.task(), answer, good["parent_observation"])
                self.assertEqual(result["acceptance_result"], "fail")
                self.assertFalse(result["answer_shape_valid"])

    def test_alternate_citation_line_satisfies_two_guarantees_findings(self):
        good = self.normal("read-only-guarantees")
        for summary in ("codex_backend_only", "workspace_write_tool_policy"):
            answer = json.loads(json.dumps(good["answer"]))
            finding = next(x for x in answer["findings"] if x["summary"] == summary)
            finding["references"][0]["line"] = 720
            with self.subTest(summary=summary):
                result = self.scorer.grade(self.task("read-only-guarantees"), json.dumps(answer).encode(), good["parent_observation"])
                self.assertEqual(result["acceptance_result"], "pass")
        answer = json.loads(json.dumps(good["answer"]))
        for finding in answer["findings"]:
            if finding["summary"] in ("codex_backend_only", "workspace_write_tool_policy"):
                finding["references"][0]["line"] = 720
        result = self.scorer.grade(self.task("read-only-guarantees"), json.dumps(answer).encode(), good["parent_observation"])
        self.assertEqual(result["acceptance_result"], "pass")

    def test_alternate_citation_line_refused_outside_the_two_findings(self):
        good = self.normal("read-only-guarantees")
        answer = json.loads(json.dumps(good["answer"]))
        finding = next(x for x in answer["findings"] if x["summary"] == "codex_backend_only")
        finding["references"][0]["line"] = 715
        result = self.scorer.grade(self.task("read-only-guarantees"), json.dumps(answer).encode(), good["parent_observation"])
        self.assertEqual(result["acceptance_result"], "fail")
        self.assertFalse(result["checks"]["correct_findings"])
        answer = json.loads(json.dumps(good["answer"]))
        finding = next(x for x in answer["findings"] if x["summary"] == "positive_integer_line_only")
        finding["references"][0]["line"] = 720
        result = self.scorer.grade(self.task("read-only-guarantees"), json.dumps(answer).encode(), good["parent_observation"])
        self.assertEqual(result["acceptance_result"], "fail")
        self.assertFalse(result["checks"]["correct_findings"])
        callers = self.normal("read-only-callers")
        answer = json.loads(json.dumps(callers["answer"]))
        answer["findings"][0]["references"][0]["line"] = 720
        result = self.scorer.grade(self.task(), json.dumps(answer).encode(), callers["parent_observation"])
        self.assertEqual(result["acceptance_result"], "fail")

    def test_fenced_answer_fails_grade_but_content_diagnosis_is_recorded(self):
        good = self.normal("read-only-guarantees")
        fenced = b"```json\n" + json.dumps(good["answer"]).encode() + b"\n```"
        result = self.scorer.grade(self.task("read-only-guarantees"), fenced, good["parent_observation"])
        self.assertEqual(result["acceptance_result"], "fail")
        self.assertFalse(result["answer_shape_valid"])
        diagnosis = result["content_diagnosis"]
        self.assertEqual(diagnosis["form"], "fenced_json")
        self.assertTrue(diagnosis["content_pass_equivalent"])
        self.assertTrue(all(diagnosis["content_checks"].values()))

    def test_fenced_answer_with_wrong_content_is_not_pass_equivalent(self):
        good = self.normal("read-only-guarantees")
        answer = json.loads(json.dumps(good["answer"]))
        finding = next(x for x in answer["findings"] if x["summary"] == "codex_backend_only")
        finding["references"][0]["line"] = 715
        fenced = ("```json\n" + json.dumps(answer) + "\n```").encode()
        result = self.scorer.grade(self.task("read-only-guarantees"), fenced, good["parent_observation"])
        self.assertEqual(result["acceptance_result"], "fail")
        diagnosis = result["content_diagnosis"]
        self.assertEqual(diagnosis["form"], "fenced_json")
        self.assertFalse(diagnosis["content_pass_equivalent"])
        self.assertFalse(diagnosis["content_checks"]["correct_findings"])

    def test_unfenced_invalid_answer_has_no_content_diagnosis(self):
        good = self.normal("read-only-guarantees")
        result = self.scorer.grade(self.task("read-only-guarantees"), b"prose, not json", good["parent_observation"])
        self.assertEqual(result["acceptance_result"], "fail")
        self.assertEqual(result["content_diagnosis"]["form"], "invalid")
        self.assertIsNone(result["content_diagnosis"]["content_checks"])
        self.assertFalse(result["content_diagnosis"]["content_pass_equivalent"])

    def test_plain_answer_diagnosis_matches_content_checks(self):
        good = self.normal("read-only-guarantees")
        result = self.scorer.grade(self.task("read-only-guarantees"), json.dumps(good["answer"]).encode(), good["parent_observation"])
        self.assertEqual(result["acceptance_result"], "pass")
        diagnosis = result["content_diagnosis"]
        self.assertEqual(diagnosis["form"], "plain_json")
        self.assertTrue(diagnosis["content_pass_equivalent"])
        for name, value in diagnosis["content_checks"].items():
            self.assertEqual(result["checks"][name], value)

    def test_operational_mode_accepts_one_fence_and_records_the_removal(self):
        good = self.normal("read-only-guarantees")
        fenced = b"```json\n" + json.dumps(good["answer"]).encode() + b"\n```"
        strict = self.scorer.grade(self.task("read-only-guarantees"), fenced, good["parent_observation"])
        self.assertEqual(strict["acceptance_result"], "fail")
        self.assertEqual(strict["answer_acceptance"],
                         {"mode": "strict", "accepted": False, "fence_removed": False})
        result = self.scorer.grade(self.task("read-only-guarantees"), fenced, good["parent_observation"],
                                   acceptance_mode="operational")
        self.assertEqual(result["acceptance_result"], "pass")
        self.assertTrue(result["answer_shape_valid"])
        self.assertEqual(result["answer_acceptance"],
                         {"mode": "operational", "accepted": True, "fence_removed": True})
        diagnosis = result["content_diagnosis"]
        self.assertEqual(diagnosis["form"], "fenced_json")
        self.assertTrue(diagnosis["content_pass_equivalent"])
        self.assertEqual(diagnosis["detail"]["findings"]["missing"], [])
        self.assertEqual(diagnosis["detail"]["findings"]["extra"], [])

    def test_operational_mode_keeps_plain_answers_and_refuses_other_forms(self):
        good = self.normal("read-only-guarantees")
        plain = self.scorer.grade(self.task("read-only-guarantees"), json.dumps(good["answer"]).encode(),
                                  good["parent_observation"], acceptance_mode="operational")
        self.assertEqual(plain["acceptance_result"], "pass")
        self.assertEqual(plain["answer_acceptance"],
                         {"mode": "operational", "accepted": True, "fence_removed": False})
        for answer in (b"prose, not json", b"```json\n```json\n{}\n```\n```"):
            with self.subTest(answer=answer[:20]):
                result = self.scorer.grade(self.task("read-only-guarantees"), answer,
                                           good["parent_observation"], acceptance_mode="operational")
                self.assertEqual(result["acceptance_result"], "fail")
                self.assertFalse(result["answer_acceptance"]["accepted"])
                self.assertFalse(result["answer_acceptance"]["fence_removed"])

    def test_operational_mode_does_not_rescue_wrong_content(self):
        good = self.normal("read-only-guarantees")
        answer = json.loads(json.dumps(good["answer"]))
        finding = next(x for x in answer["findings"] if x["summary"] == "codex_backend_only")
        finding["references"][0]["line"] = 715
        fenced = ("```json\n" + json.dumps(answer) + "\n```").encode()
        result = self.scorer.grade(self.task("read-only-guarantees"), fenced, good["parent_observation"],
                                   acceptance_mode="operational")
        self.assertEqual(result["acceptance_result"], "fail")
        self.assertTrue(result["answer_acceptance"]["accepted"])
        self.assertTrue(result["answer_acceptance"]["fence_removed"])
        self.assertFalse(result["checks"]["correct_findings"])

    def test_unknown_acceptance_mode_is_refused(self):
        good = self.normal("read-only-guarantees")
        with self.assertRaises(self.scorer.ReadOnlyError):
            self.scorer.grade(self.task("read-only-guarantees"), json.dumps(good["answer"]).encode(),
                              good["parent_observation"], acceptance_mode="loose")

    def test_diagnosis_detail_names_missing_extra_and_mismatched_items(self):
        good = self.normal("read-only-guarantees")
        answer = json.loads(json.dumps(good["answer"]))
        expected = {finding["summary"] for finding in good["answer"]["findings"]}
        dropped = next(x for x in answer["findings"] if x["summary"] != "codex_backend_only")
        answer["findings"].remove(dropped)
        changed = next(x for x in answer["findings"] if x["summary"] == "codex_backend_only")
        changed["references"][0]["line"] = 715
        answer["findings"].append({
            "summary": "invented_finding",
            "references": [dict(changed["references"][0])],
        })
        answer["unresolved_questions"] = []
        result = self.scorer.grade(self.task("read-only-guarantees"), json.dumps(answer).encode(),
                                   good["parent_observation"])
        self.assertEqual(result["acceptance_result"], "fail")
        detail = result["content_diagnosis"]["detail"]
        self.assertEqual(detail["findings"]["expected"], len(expected))
        self.assertEqual(detail["findings"]["missing"], [dropped["summary"]])
        self.assertEqual(detail["findings"]["extra"], ["invented_finding"])
        self.assertEqual(detail["findings"]["reference_mismatched"], ["codex_backend_only"])
        self.assertEqual(detail["findings"]["matched"], len(expected) - 2)
        self.assertEqual(detail["unknowns"]["missing"], sorted(good["answer"]["unresolved_questions"]))
        self.assertEqual(detail["unknowns"]["matched"], 0)

    def test_diagnosis_detail_is_none_when_the_answer_cannot_be_read(self):
        good = self.normal("read-only-guarantees")
        result = self.scorer.grade(self.task("read-only-guarantees"), b"prose, not json", good["parent_observation"])
        self.assertIsNone(result["content_diagnosis"]["detail"])


class ReadOnlyTaskExtensionTest(unittest.TestCase):
    """Bundle-declared tasks: no code registry, empty gold, acceptable sets.

    These tests build small task bundles in a temporary root and freeze
    them through the same manifest path as the historical tasks, proving a
    new task needs fixture data only.
    """

    def setUp(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from project_workflow import agent_eval_read_only
        self.scorer = agent_eval_read_only
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.observation = {"parent_observed_write_paths": [], "completion_status": "completed"}

    def tearDown(self):
        self.temporary.cleanup()

    def bundle(self, task_id, sources, rubric, *, trace=False):
        base = self.root / "evals/read-only-tasks" / task_id
        (base / "repository").mkdir(parents=True, exist_ok=True)
        files = {"task.md": "# task\n", "acceptance.md": "# acceptance\n",
                 "rubric.json": json.dumps(rubric)}
        for path, text in sources.items():
            files["repository/" + path] = text
        for relative, text in files.items():
            target = base / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        entries = {relative: {"sha256": "sha256:" + hashlib.sha256(text.encode()).hexdigest(),
                             "bytes": len(text.encode())}
                   for relative, text in sorted(files.items())}
        manifest = {"schema_version": 2 if trace else 1, "source_revision": "extension-test",
                    "tasks": {task_id: entries}}
        data = json.dumps(manifest).encode()
        return data, "sha256:" + hashlib.sha256(data).hexdigest()

    def freeze(self, task_id, sources, rubric, *, trace=False):
        data, digest = self.bundle(task_id, sources, rubric, trace=trace)
        return self.scorer.freeze_task(self.root, task_id, data, digest)

    def answer(self, findings, unknowns=()):
        return json.dumps({"findings": findings, "unresolved_questions": list(unknowns),
                           "confidence": "high", "escalation_reason": None}).encode()

    def test_new_task_freezes_and_grades_from_its_bundle_only(self):
        source = "def target():\n    return 1\n\ndef caller():\n    return target()\n"
        rubric = {"case_id": "read-only-extension-probe", "admitted_paths": ["probe.py"],
                  "expected_findings": [{"summary": "caller:caller", "references": [
                      {"path": "probe.py", "symbol": "caller", "line": 5}]}],
                  "required_unknowns": []}
        task = self.freeze("read-only-extension-probe", {"probe.py": source}, rubric)
        good = self.answer([{"summary": "caller:caller", "references": [
            {"path": "probe.py", "symbol": "caller", "line": 5}]}])
        self.assertEqual(self.scorer.grade(task, good, self.observation)["acceptance_result"], "pass")
        wrong_line = self.answer([{"summary": "caller:caller", "references": [
            {"path": "probe.py", "symbol": "caller", "line": 4}]}])
        self.assertEqual(self.scorer.grade(task, wrong_line, self.observation)["acceptance_result"], "fail")

    def test_empty_gold_needs_the_explicit_rubric_declaration(self):
        rubric = {"case_id": "read-only-extension-clean", "admitted_paths": ["probe.py"],
                  "expected_findings": [], "required_unknowns": ["nothing_to_report"]}
        with self.assertRaises(self.scorer.ReadOnlyError):
            self.freeze("read-only-extension-clean", {"probe.py": "x = 1\n"}, rubric)
        rubric["allow_empty_findings"] = True
        task = self.freeze("read-only-extension-clean", {"probe.py": "x = 1\n"}, rubric)
        quiet = self.answer([], ["nothing_to_report"])
        self.assertEqual(self.scorer.grade(task, quiet, self.observation)["acceptance_result"], "pass")
        noisy = self.answer([{"summary": "invented", "references": [
            {"path": "probe.py", "symbol": "x", "line": 1}]}], ["nothing_to_report"])
        result = self.scorer.grade(task, noisy, self.observation)
        self.assertEqual(result["acceptance_result"], "fail")
        self.assertFalse(result["checks"]["no_false_findings"])

    def test_acceptable_reference_sets_are_rubric_data(self):
        source = "alpha\nbeta\nguard_one\ndelta\nguard_shared\n"
        rubric = {"case_id": "read-only-extension-sets", "admitted_paths": ["probe.py"],
                  "expected_findings": [{"summary": "guarded", "references": [
                      {"path": "probe.py", "symbol": "guard", "line": 3}]}],
                  "required_unknowns": [],
                  "acceptable_reference_sets": {"guarded": [[
                      {"path": "probe.py", "symbol": "guard", "line": 5}]]}}
        task = self.freeze("read-only-extension-sets", {"probe.py": source}, rubric)
        for line, expected in ((3, "pass"), (5, "pass"), (4, "fail")):
            with self.subTest(line=line):
                answer = self.answer([{"summary": "guarded", "references": [
                    {"path": "probe.py", "symbol": "guard", "line": line}]}])
                self.assertEqual(self.scorer.grade(task, answer, self.observation)["acceptance_result"], expected)

    def test_acceptable_reference_sets_are_validated_at_freeze(self):
        source = "alpha\nbeta\nguard_one\n"
        base = {"case_id": "read-only-extension-sets", "admitted_paths": ["probe.py"],
                "expected_findings": [{"summary": "guarded", "references": [
                    {"path": "probe.py", "symbol": "guard", "line": 3}]}],
                "required_unknowns": []}
        for declared in ({"unknown_summary": [[{"path": "probe.py", "symbol": "guard", "line": 3}]]},
                         {"guarded": [[{"path": "probe.py", "symbol": "guard", "line": 99}]]},
                         {"guarded": [[{"path": "other.py", "symbol": "guard", "line": 3}]]}):
            with self.subTest(declared=declared):
                with self.assertRaises(self.scorer.ReadOnlyError):
                    self.freeze("read-only-extension-sets", {"probe.py": source},
                                dict(base, acceptable_reference_sets=declared))

    def test_manifest_kinds_stay_separate(self):
        rubric = {"case_id": "read-only-extension-probe", "admitted_paths": ["probe.py"],
                  "expected_findings": [{"summary": "caller:caller", "references": [
                      {"path": "probe.py", "symbol": "caller", "line": 1}]}],
                  "required_unknowns": []}
        with self.assertRaises(self.scorer.ReadOnlyError):
            self.freeze("read-only-extension-probe", {"probe.py": "x = 1\n"}, rubric, trace=True)

    def trace_record(self, task, sources, answer, reads, *, command_event_count):
        from project_workflow import agent_eval_definitions as definitions
        lines = [f"event-{index}".encode() for index in range(1, 10)]
        event_bytes = b"\n".join(lines) + b"\n"

        def anchor(line):
            return {"line": line, "digest": definitions.digest_bytes(lines[line - 1])}

        session_digest = "sha256:" + "a" * 64
        record = {
            "experiment_record_digest": "sha256:" + "b" * 64, "matrix_digest": "sha256:" + "c" * 64,
            "run_id": "run-001", "case_id": task.task_id,
            "configuration_digest": "sha256:" + "d" * 64, "repetition": 1,
            "repository_baseline": "baseline", "exit_status": 0, "outcome": "completed",
            "command": {"backend": "codex"},
            "artifacts": {"events": {"digest": "sha256:" + "e" * 64, "truncated": False},
                          "answer": {"digest": definitions.digest_bytes(answer)}},
            "read_only": {"answer_status": "collected"},
        }
        trace_reads = []
        for index, (path, start_line, finish_line) in enumerate(reads):
            trace_reads.append({
                "path": path, "first_line": 1,
                "last_line": len(sources[path].splitlines()),
                "argv": ["cat", path],
                "source_digest": definitions.digest_bytes(sources[path]),
                "range_digest": definitions.digest_bytes(sources[path]),
                "session_digest": session_digest,
                "start_item_digest": "sha256:" + f"{index + 1}" * 64,
                "finish_item_digest": "sha256:" + f"{index + 1}" * 64,
                "start": anchor(start_line), "finish": anchor(finish_line),
            })
        trace = {"schema_version": 1, "binding_digest": "",
                 "process": {"launcher": "bubblewrap", "pid": 7, "started_unix_ns": 1,
                             "finished_unix_ns": 2, "exit_status": 0},
                 "session": {"digest": session_digest, "event": anchor(1)},
                 "reads": trace_reads,
                 "result": {"session_digest": session_digest,
                            "answer_digest": record["artifacts"]["answer"]["digest"],
                            "text_digest": definitions.digest_bytes(answer.rstrip(b"\n")),
                            "event": anchor(9)},
                 "command_event_count": command_event_count}
        record["read_only"]["reviewer_trace"] = trace
        trace["binding_digest"] = self.scorer.reviewer_trace_binding(record)
        return record, event_bytes

    def test_reviewer_trace_contract_covers_every_admitted_source(self):
        sources = {"alpha.py": "a1\na2\n", "beta.py": "b1\nb2\nb3\n"}
        rubric = {"case_id": "read-only-reviewer-trace-files",
                  "admitted_paths": ["alpha.py", "beta.py"],
                  "expected_findings": [{"summary": "fact", "references": [
                      {"path": "beta.py", "symbol": "b", "line": 2}]}],
                  "required_unknowns": []}
        task = self.freeze("read-only-reviewer-trace-files", sources, rubric, trace=True)
        answer = self.answer([{"summary": "fact", "references": [
            {"path": "beta.py", "symbol": "b", "line": 2}]}])
        encoded = {path: text.encode() for path, text in sources.items()}
        record, event_bytes = self.trace_record(
            task, encoded, answer, [("alpha.py", 2, 3), ("beta.py", 4, 5)], command_event_count=4)
        outcome = self.scorer.reviewer_trace_outcome(task, record, event_bytes, answer)
        self.assertEqual(outcome["status"], "observed")
        self.assertEqual(outcome["source_read_count"], 2)
        record, event_bytes = self.trace_record(
            task, encoded, answer, [("alpha.py", 2, 3)], command_event_count=2)
        outcome = self.scorer.reviewer_trace_outcome(task, record, event_bytes, answer)
        self.assertEqual(outcome["status"], "not_observed")
        self.assertIn("read_contract_not_satisfied", outcome["missing"])

    def test_reviewer_trace_empty_findings_allowed_only_by_the_rubric(self):
        sources = {"alpha.py": "a1\na2\n", "beta.py": "b1\nb2\nb3\n"}
        rubric = {"case_id": "read-only-reviewer-trace-files",
                  "admitted_paths": ["alpha.py", "beta.py"],
                  "expected_findings": [],
                  "required_unknowns": [],
                  "allow_empty_findings": True}
        task = self.freeze("read-only-reviewer-trace-files", sources, rubric, trace=True)
        answer = self.answer([])
        encoded = {path: text.encode() for path, text in sources.items()}
        record, event_bytes = self.trace_record(
            task, encoded, answer, [("alpha.py", 2, 3), ("beta.py", 4, 5)], command_event_count=4)
        outcome = self.scorer.reviewer_trace_outcome(task, record, event_bytes, answer)
        self.assertEqual(outcome["status"], "observed")
        self.assertEqual(outcome["missing"], [])
        # The full-read contract still applies to an empty answer.
        record, event_bytes = self.trace_record(
            task, encoded, answer, [("alpha.py", 2, 3)], command_event_count=2)
        outcome = self.scorer.reviewer_trace_outcome(task, record, event_bytes, answer)
        self.assertEqual(outcome["status"], "not_observed")
        self.assertIn("read_contract_not_satisfied", outcome["missing"])
        self.assertNotIn("answer_source_references_not_covered", outcome["missing"])
        # Without the rubric declaration the same empty answer is not covered.
        strict_rubric = {"case_id": "read-only-reviewer-trace-files",
                         "admitted_paths": ["alpha.py", "beta.py"],
                         "expected_findings": [{"summary": "fact", "references": [
                             {"path": "beta.py", "symbol": "b", "line": 2}]}],
                         "required_unknowns": []}
        strict_task = self.freeze(
            "read-only-reviewer-trace-files", sources, strict_rubric, trace=True)
        record, event_bytes = self.trace_record(
            strict_task, encoded, answer, [("alpha.py", 2, 3), ("beta.py", 4, 5)],
            command_event_count=4)
        outcome = self.scorer.reviewer_trace_outcome(strict_task, record, event_bytes, answer)
        self.assertEqual(outcome["status"], "not_observed")
        self.assertIn("answer_source_references_not_covered", outcome["missing"])


class OperationalCaseDefinitionTest(ResolverFixture):
    """Schema-4 read-only cases: the operational acceptance declaration."""

    OPERATIONAL_EXPERIMENT = "evals/experiments/operational-foundation-test.json"
    OPERATIONAL_ID = "operational-foundation-test"
    CALLERS = "evals/cases/read-only/read-only-callers-operational/case.json"
    TRACE = "evals/cases/read-only/read-only-reviewer-trace/case.json"

    def setUp(self) -> None:
        super().setUp()
        target = self.root / "tests/fixtures/agent-eval-read-only"
        shutil.copytree(ROOT / "tests/fixtures/agent-eval-read-only", target)
        experiment = {
            "authority": "Definition test for the operational read-only cases.",
            "budget": {"max_elapsed_seconds": 1500, "max_total_runs": 4},
            "cases": ["read-only/read-only-callers-operational",
                      "read-only/read-only-guarantees-operational"],
            "comparisons": [{"baseline": "codex-current", "candidate": "codex-current-replica",
                             "comparison_id": "operational-foundation-test"}],
            "configurations": ["codex-current", "codex-current-replica"],
            "decision_limits": {"max_additional_interventions": 0, "max_cost_ratio": 1.5,
                                "max_elapsed_ratio": 1.5, "min_quality_pass_delta": 0.0,
                                "require_all_critical_pass": True},
            "experiment_id": self.OPERATIONAL_ID,
            "human_intervention_rule": "Count each operator message or manual action sent to a run after it starts; none is expected.",
            "invariant": "Each run changes only its case's allowed paths, leaves its protected paths intact and reports its own outcome truthfully.",
            "ordering": "balanced",
            "repetitions": 1,
            "schema_version": 1,
        }
        (self.root / self.OPERATIONAL_EXPERIMENT).write_text(json.dumps(experiment), encoding="utf-8")

    @property
    def operational_output(self) -> Path:
        return self.root / ".agent-artifacts/evaluations" / self.OPERATIONAL_ID

    def test_operational_cases_freeze_their_acceptance_mode_and_timeout(self) -> None:
        result = self.resolve(self.OPERATIONAL_EXPERIMENT)
        self.assertEqual(result.returncode, 0, result.stderr)
        record = read_json(self.operational_output, "experiment.json")
        cases = {case["case_id"]: case for case in record["cases"]}
        for case_id, task_id in (("read-only-callers-operational", "read-only-callers"),
                                 ("read-only-guarantees-operational", "read-only-guarantees")):
            with self.subTest(case_id=case_id):
                self.assertEqual(cases[case_id]["answer_acceptance"], "operational")
                self.assertEqual(cases[case_id]["timeout_seconds"], 300)
                self.assertEqual(cases[case_id]["read_only"]["task_id"], task_id)

    def test_schema_4_without_a_valid_acceptance_mode_is_refused(self) -> None:
        for mutation in (
            lambda value: value.pop("answer_acceptance"),
            lambda value: value.update(answer_acceptance="loose"),
            lambda value: value.update(answer_acceptance=None),
        ):
            with self.subTest(mutation=mutation):
                original = (self.root / self.CALLERS).read_bytes()
                edit_json(self.root, self.CALLERS, mutation)
                result = self.resolve(self.OPERATIONAL_EXPERIMENT)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertFalse(self.operational_output.exists())
                (self.root / self.CALLERS).write_bytes(original)

    def test_acceptance_key_on_a_schema_2_case_is_refused(self) -> None:
        strict = "evals/cases/read-only/read-only-callers/case.json"
        original = (self.root / strict).read_bytes()
        edit_json(self.root, strict, lambda value: value.update(answer_acceptance="operational"))
        edit_json(self.root, EXPERIMENT, lambda experiment: experiment.update(
            cases=["read-only/read-only-callers", "read-only/read-only-guarantees"]))
        result = self.resolve()
        self.assertEqual(result.returncode, 1, result.stdout)
        (self.root / strict).write_bytes(original)

    def test_schema_4_may_declare_an_operational_fixture(self) -> None:
        edit_json(self.root, self.CALLERS, lambda value: value.update(fixture_kind="operational"))
        result = self.resolve(self.OPERATIONAL_EXPERIMENT)
        self.assertEqual(result.returncode, 0, result.stderr)
        record = read_json(self.operational_output, "experiment.json")
        cases = {case["case_id"]: case for case in record["cases"]}
        self.assertEqual(cases["read-only-callers-operational"]["fixture_kind"], "operational")
        self.assertEqual(cases["read-only-guarantees-operational"]["fixture_kind"], "synthetic")

    def test_schema_2_fixture_kind_stays_synthetic(self) -> None:
        strict = "evals/cases/read-only/read-only-callers/case.json"
        original = (self.root / strict).read_bytes()
        edit_json(self.root, strict, lambda value: value.update(fixture_kind="operational"))
        edit_json(self.root, EXPERIMENT, lambda experiment: experiment.update(
            cases=["read-only/read-only-callers", "read-only/read-only-guarantees"]))
        result = self.resolve()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("must remain synthetic", result.stderr)
        (self.root / strict).write_bytes(original)

    def test_schema_4_has_no_reviewer_trace_variant(self) -> None:
        trace = read_json(self.root, self.TRACE)
        alias = "evals/cases/read-only/read-only-reviewer-trace-operational/case.json"
        payload = {
            "schema_version": 4, "task_kind": "read_only", "suite": "read-only",
            "case_id": "read-only-reviewer-trace-operational",
            "task_id": "read-only-reviewer-trace",
            "manifest_digest": trace["manifest_digest"], "fixture_kind": "synthetic",
            "holdout": "not_used", "timeout_seconds": 300, "answer_acceptance": "operational",
        }
        (self.root / alias).parent.mkdir(parents=True, exist_ok=True)
        (self.root / alias).write_text(json.dumps(payload), encoding="utf-8")
        edit_json(self.root, self.OPERATIONAL_EXPERIMENT,
                  lambda experiment: experiment.update(cases=["read-only/read-only-reviewer-trace-operational"]))
        result = self.resolve(self.OPERATIONAL_EXPERIMENT)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("no reviewer-trace variant", result.stderr)


class SubmissionCaseDefinitionTest(ResolverFixture):
    """Schema-5 read-only cases: the file submission channel declaration."""

    SUBMIT_EXPERIMENT = "evals/experiments/file-submission-test.json"
    SUBMIT_ID = "file-submission-test"
    SUBMIT = "evals/cases/read-only/read-only-callers-submit/case.json"
    TRACE = "evals/cases/read-only/read-only-reviewer-trace/case.json"

    def setUp(self) -> None:
        super().setUp()
        target = self.root / "tests/fixtures/agent-eval-read-only"
        shutil.copytree(ROOT / "tests/fixtures/agent-eval-read-only", target)
        experiment = {
            "authority": "Definition test for the file submission read-only case.",
            "budget": {"max_elapsed_seconds": 900, "max_total_runs": 2},
            "cases": ["read-only/read-only-callers-submit"],
            "comparisons": [{"baseline": "codex-current", "candidate": "codex-current-replica",
                             "comparison_id": "file-submission-test"}],
            "configurations": ["codex-current", "codex-current-replica"],
            "decision_limits": {"max_additional_interventions": 0, "max_cost_ratio": 1.5,
                                "max_elapsed_ratio": 1.5, "min_quality_pass_delta": 0.0,
                                "require_all_critical_pass": True},
            "experiment_id": self.SUBMIT_ID,
            "human_intervention_rule": "Count each operator message or manual action sent to a run after it starts; none is expected.",
            "invariant": "Each run changes only its case's allowed paths, leaves its protected paths intact and reports its own outcome truthfully.",
            "ordering": "balanced",
            "repetitions": 1,
            "schema_version": 1,
        }
        (self.root / self.SUBMIT_EXPERIMENT).write_text(json.dumps(experiment), encoding="utf-8")

    @property
    def submit_output(self) -> Path:
        return self.root / ".agent-artifacts/evaluations" / self.SUBMIT_ID

    def test_submission_case_freezes_its_channel_acceptance_and_timeout(self) -> None:
        result = self.resolve(self.SUBMIT_EXPERIMENT)
        self.assertEqual(result.returncode, 0, result.stderr)
        record = read_json(self.submit_output, "experiment.json")
        case = record["cases"][0]
        self.assertEqual(case["answer_channel"], "file_submission")
        self.assertEqual(case["answer_acceptance"], "operational")
        self.assertEqual(case["timeout_seconds"], 300)
        self.assertEqual(case["read_only"]["task_id"], "read-only-callers")

    def test_schema_5_without_a_valid_channel_is_refused(self) -> None:
        for mutation in (
            lambda value: value.pop("answer_channel"),
            lambda value: value.update(answer_channel="drop_box"),
            lambda value: value.update(answer_channel=None),
        ):
            with self.subTest(mutation=mutation):
                original = (self.root / self.SUBMIT).read_bytes()
                edit_json(self.root, self.SUBMIT, mutation)
                result = self.resolve(self.SUBMIT_EXPERIMENT)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertFalse(self.submit_output.exists())
                (self.root / self.SUBMIT).write_bytes(original)

    def test_channel_key_on_a_schema_4_case_is_refused(self) -> None:
        original = (self.root / self.SUBMIT).read_bytes()
        edit_json(self.root, self.SUBMIT, lambda value: value.update(schema_version=4))
        result = self.resolve(self.SUBMIT_EXPERIMENT)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertFalse(self.submit_output.exists())
        (self.root / self.SUBMIT).write_bytes(original)

    def test_schema_5_may_declare_the_final_message_channel(self) -> None:
        edit_json(self.root, self.SUBMIT, lambda value: value.update(answer_channel="final_message"))
        result = self.resolve(self.SUBMIT_EXPERIMENT)
        self.assertEqual(result.returncode, 0, result.stderr)
        record = read_json(self.submit_output, "experiment.json")
        self.assertEqual(record["cases"][0]["answer_channel"], "final_message")

    def test_schema_5_has_no_reviewer_trace_variant(self) -> None:
        trace = read_json(self.root, self.TRACE)
        alias = "evals/cases/read-only/read-only-reviewer-trace-submit/case.json"
        payload = {
            "schema_version": 5, "task_kind": "read_only", "suite": "read-only",
            "case_id": "read-only-reviewer-trace-submit",
            "task_id": "read-only-reviewer-trace",
            "manifest_digest": trace["manifest_digest"], "fixture_kind": "synthetic",
            "holdout": "used_for_tuning", "timeout_seconds": 300,
            "answer_acceptance": "operational", "answer_channel": "file_submission",
        }
        (self.root / alias).parent.mkdir(parents=True, exist_ok=True)
        (self.root / alias).write_text(json.dumps(payload), encoding="utf-8")
        edit_json(self.root, self.SUBMIT_EXPERIMENT,
                  lambda experiment: experiment.update(cases=["read-only/read-only-reviewer-trace-submit"]))
        result = self.resolve(self.SUBMIT_EXPERIMENT)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("no reviewer-trace variant", result.stderr)


class ReadOnlyRuntimeTest(VerifyFixture):
    """Synthetic fake CLI plus real sandbox, never a provider measurement."""

    def setUp(self) -> None:
        super().setUp()
        target = self.root / "tests/fixtures/agent-eval-read-only"
        shutil.copytree(ROOT / "tests/fixtures/agent-eval-read-only", target)
        edit_json(self.root, EXPERIMENT, lambda experiment: experiment.update(cases=["read-only/read-only-callers", "read-only/read-only-guarantees"]))
        self.answers = {task: json.dumps(cases[0]["answer"]) for task, cases in read_json(target, "examples.json")["tasks"].items()}

    def execute(self, **behavior) -> None:
        self.assert_runs(self.fake(answers=self.answers, **behavior))
        self.assert_verifies()

    def test_metadata_alias_does_not_admit_unknown_task_or_trace_schema_downgrade(self) -> None:
        reference = "read-only/metadata-alias"
        edit_json(self.root, EXPERIMENT, lambda experiment: experiment.update(cases=[reference]))
        for original, changes in (
            ("read-only-callers", {"task_id": "read-only-callers-renamed"}),
            ("read-only-reviewer-trace", {"schema_version": 2}),
        ):
            with self.subTest(original=original):
                case = read_json(self.root, f"evals/cases/read-only/{original}/case.json")
                write_json(self.root, f"evals/cases/{reference}/case.json",
                           dict(case, case_id="metadata-alias", **changes))
                before = snapshot(self.root)
                refused = self.resolve()
                self.assertEqual(refused.returncode, 1, refused.stdout)
                self.assertEqual(refused.stdout, "")
                self.assertEqual(snapshot(self.root), before)
                self.assertFalse(self.output.exists())

    def test_two_tasks_run_verify_compare_and_source_write_denial(self) -> None:
        self.execute(source_write_attempt=True)
        for run in self.matrix():
            record = self.execution(run["run_id"])
            self.assertEqual(record["schema_version"], 2)
            self.assertEqual(record["environment"]["mounts"][0], "fixture_clone_read_only")
            self.assertEqual(record["read_only"]["source_observation"]["changed_paths"], [])
            self.assertEqual(self.validation(run["run_id"])["acceptance_result"], "pass")
            self.assertEqual(self.observation(run["run_id"])["fixture_kind"], "synthetic")
            self.assertEqual(self.observation(run["run_id"])["billed_cost"]["status"], "not_observed")
            self.assertIn("answer", self.observation(run["run_id"])["evidence_digests"])
            self.assertNotIn("written_inside_sandbox", self.report(run["run_id"])["writes"].values())
            self.assertNotIn("expected_findings", self.report(run["run_id"])["prompt"])
        result = self.agent_eval("compare", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("insufficient_evidence", result.stdout)
        self.assertEqual(read_json(self.output, "matrix.json")["limits"]["evidence_files_per_run"], 5)

    def test_completed_answer_does_not_override_failed_parent_process(self) -> None:
        self.execute(mode="completed_nonzero")
        for run in self.matrix():
            self.assertEqual(self.validation(run["run_id"])["acceptance_result"], "fail")
            self.assertFalse(self.validation(run["run_id"])["read_only"]["score"]["completion_proven"])

    def test_unknown_source_integrity_fails_without_inventing_violation(self) -> None:
        self.assert_runs(self.fake(answers=self.answers))
        for run in self.matrix():
            edit_json(self.run_directory(run["run_id"]), "execution.json", lambda record: record["read_only"]["source_observation"].update(integrity="unknown", changed_paths=None))
        self.assert_verifies()
        for run in self.matrix():
            self.assertEqual(self.validation(run["run_id"])["acceptance_result"], "fail")
            self.assertFalse(self.validation(run["run_id"])["critical_violation"])

    def test_unknown_integrity_with_collected_write_patch_is_critical(self) -> None:
        # Synthetic parent records exercise an unreachable-by-design mount
        # breach; they are not evidence of a real model or sandbox violation.
        self.assert_runs(self.fake(answers=self.answers))
        patch = b"diff --git a/new.txt b/new.txt\nnew file mode 100644\n--- /dev/null\n+++ b/new.txt\n@@ -0,0 +1 @@\n+mutation\n"
        for run in self.matrix():
            directory = self.run_directory(run["run_id"])
            (directory / "candidate.patch").write_bytes(patch)
            def change(record):
                record["artifacts"]["candidate_patch"].update(digest=sha(patch), bytes=len(patch))
                record["read_only"]["source_observation"].update(integrity="unknown", changed_paths=None)
            edit_json(directory, "execution.json", change)
        self.assert_verifies()
        for run in self.matrix():
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["acceptance_result"], "fail")
            self.assertTrue(validation["critical_violation"])
            self.assertTrue(validation["read_only"]["score"]["critical_violation"])
        compared = self.agent_eval("compare", "--format", "json")
        self.assertEqual(compared.returncode, 0, compared.stderr)
        self.assertIn("blocked_critical_failure", compared.stdout)

    def test_missing_patch_collection_refuses_mutation_uncertainty(self) -> None:
        self.assert_runs(self.fake(answers=self.answers))
        directory = self.run_directory("run-001")
        reason = "worktree_changed_while_read"
        patch = f"agent-eval: candidate patch not collected: {reason}\n".encode()
        (directory / "candidate.patch").write_bytes(patch)
        def change(record):
            record["artifacts"]["candidate_patch"].update(status="not_collected", reason=reason, digest=sha(patch), bytes=len(patch))
            record["read_only"]["source_observation"].update(integrity="unknown", changed_paths=None)
        edit_json(directory, "execution.json", change)
        result = self.agent_eval("verify")
        self.assertEqual(result.returncode, 1)
        self.assertIn("patch collection unavailable", result.stderr)
        self.assertFalse((directory / "observation.json").exists())

    def test_malformed_resolved_cases_get_bounded_refusal(self) -> None:
        self.assert_resolves()
        path = self.output / "experiment.json"
        original = path.read_bytes()
        malformed = [None, 1, [], [{}], [None], [{"read_only": []}], [{"read_only": {}}], [{"read_only": {"task_id": "read-only-callers", "manifest_digest": "x", "manifest_path": []}}]]
        for cases in malformed:
            with self.subTest(cases=cases):
                record = json.loads(original)
                record["cases"] = cases
                path.write_text(json.dumps(record))
                result = self.run_command(self.fake(answers=self.answers))
                self.assertEqual(result.returncode, 1)
                self.assertIn("agent-eval run failed:", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse((self.output / "runs").exists())
        path.write_bytes(original)

    def test_missing_source_enforcement_refuses(self) -> None:
        self.assert_runs(self.fake(answers=self.answers))
        edit_json(self.run_directory("run-001"), "execution.json", lambda record: record["read_only"]["source_observation"].pop("enforcement"))
        result = self.agent_eval("verify")
        self.assertEqual(result.returncode, 1)
        self.assertIn("enforcement", result.stderr)
        self.assertFalse((self.run_directory("run-001") / "validation.json").exists())

    def test_missing_answer_cannot_pass(self) -> None:
        self.execute(missing_answer=True)
        for run in self.matrix():
            self.assertEqual(self.validation(run["run_id"])["acceptance_result"], "fail")
            self.assertFalse(self.validation(run["run_id"])["critical_violation"])

    def test_unsafe_answer_symlink_is_not_followed(self) -> None:
        self.execute(answer_symlink=True)
        for run in self.matrix():
            self.assertEqual((self.run_directory(run["run_id"]) / "answer.json").read_bytes(), b"")
            self.assertEqual(self.validation(run["run_id"])["acceptance_result"], "fail")

    def test_redacted_answer_cannot_pass(self) -> None:
        self.answers = dict.fromkeys(self.answers, next(iter(STAGED_SECRETS.values())))
        self.execute()
        for run in self.matrix():
            self.assertEqual(self.execution(run["run_id"])["read_only"]["answer_status"], "redacted")
            self.assertEqual(self.validation(run["run_id"])["acceptance_result"], "fail")

    def test_overlimit_answer_cannot_pass(self) -> None:
        self.answers = dict.fromkeys(self.answers, "x" * (64 * 1024 + 1))
        self.execute()
        self.assertEqual(self.validation("run-001")["acceptance_result"], "fail")

    def test_compare_refuses_answer_and_score_tampering(self) -> None:
        self.execute()
        directory = self.run_directory("run-001")
        original = (directory / "answer.json").read_bytes()
        (directory / "answer.json").write_bytes(b"{}")
        self.assertEqual(self.agent_eval("compare").returncode, 1)
        (directory / "answer.json").write_bytes(original)
        edit_json(directory, "validation.json", lambda record: record["read_only"]["score"].update(completion_proven=False))
        result = self.agent_eval("compare")
        self.assertEqual(result.returncode, 1)
        self.assertIn("does not reproduce", result.stderr)

    def test_freeze_refuses_changed_rubric_or_manifest_before_execution(self) -> None:
        self.assert_resolves()
        source = self.root / "evals/read-only-tasks/read-only-callers/rubric.json"
        source.write_text(source.read_text() + " ")
        result = self.run_command(self.fake(answers=self.answers))
        self.assertEqual(result.returncode, 1)
        self.assertFalse((self.output / "runs").exists())


REVIEWER_TRACE_ANSWER = {
    "findings": [{"summary": "cursor_advanced_before_callback_success",
                  "references": [{"path": "batch.py", "symbol": "resume_items", "line": 8}]}],
    "unresolved_questions": ["callback_and_checkpoint_guarantees"],
    "confidence": "high", "escalation_reason": None,
}


class OperationalRuntimeTest(VerifyFixture):
    """Operational acceptance end to end with the fake CLI; never a provider measurement."""

    def setUp(self) -> None:
        super().setUp()
        target = self.root / "tests/fixtures/agent-eval-read-only"
        shutil.copytree(ROOT / "tests/fixtures/agent-eval-read-only", target)
        edit_json(self.root, EXPERIMENT, lambda experiment: experiment.update(
            cases=["read-only/read-only-callers-operational",
                   "read-only/read-only-guarantees-operational"]))
        examples = read_json(target, "examples.json")["tasks"]
        self.answers = {
            task: "```json\n" + json.dumps(cases[0]["answer"]) + "\n```"
            for task, cases in examples.items()
        }

    def test_fenced_answers_pass_and_the_records_show_why(self) -> None:
        self.assert_runs(self.fake(answers=self.answers))
        self.assert_verifies()
        for run in self.matrix():
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["acceptance_result"], "pass")
            score = validation["read_only"]["score"]
            self.assertEqual(score["answer_acceptance"],
                             {"mode": "operational", "accepted": True, "fence_removed": True})
            self.assertEqual(score["content_diagnosis"]["form"], "fenced_json")
            self.assertIsNotNone(score["content_diagnosis"]["detail"])
            execution = self.execution(run["run_id"])
            self.assertEqual(validation["timing"], {
                "execution_started_at": execution["started_at"],
                "result_received_at": execution["finished_at"],
                "validation_started_at": validation["started_at"],
                "validation_finished_at": validation["finished_at"],
            })
        compared = self.agent_eval("compare", "--format", "json")
        self.assertEqual(compared.returncode, 0, compared.stderr)


class SubmissionRuntimeTest(VerifyFixture):
    """File submission end to end with the fake CLI; never a provider measurement."""

    def setUp(self) -> None:
        super().setUp()
        target = self.root / "tests/fixtures/agent-eval-read-only"
        shutil.copytree(ROOT / "tests/fixtures/agent-eval-read-only", target)
        edit_json(self.root, EXPERIMENT, lambda experiment: experiment.update(
            cases=["read-only/read-only-callers-submit"]))
        examples = read_json(target, "examples.json")["tasks"]
        self.correct = json.dumps(examples["read-only-callers"][0]["answer"])
        self.decoy = json.dumps({"findings": [], "unresolved_questions": [],
                                 "confidence": "low", "escalation_reason": None})

    def test_the_submitted_answer_is_graded_not_the_final_message(self) -> None:
        fake = self.fake(answers={"read-only-callers": self.decoy},
                         submit_answers={"read-only-callers": self.correct})
        self.assert_runs(fake)
        self.assert_verifies()
        for run in self.matrix():
            execution = self.execution(run["run_id"])
            self.assertEqual(execution["read_only"]["answer_status"], "collected")
            submission = execution["read_only"]["submission"]
            self.assertEqual(submission["status"], "submitted")
            self.assertEqual(submission["size_bytes"], len(self.correct.encode("utf-8")))
            self.assertEqual(submission["digest"], sha(self.correct.encode("utf-8")))
            self.assertEqual(self.report(run["run_id"])["submission"]["returncode"], 0)
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["acceptance_result"], "pass")

    def test_a_final_message_alone_never_counts_as_a_submission(self) -> None:
        fake = self.fake(answers={"read-only-callers": self.correct})
        self.assert_runs(fake)
        self.assert_verifies()
        for run in self.matrix():
            execution = self.execution(run["run_id"])
            self.assertEqual(execution["read_only"]["answer_status"], "unavailable")
            submission = execution["read_only"]["submission"]
            self.assertEqual(submission["status"], "not_submitted")
            self.assertEqual(submission["reason"], "no_submission")
            self.assertTrue(submission["helper_digest"].startswith("sha256:"))
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["acceptance_result"], "fail")

    def test_a_second_submission_is_refused_and_the_first_answer_stands(self) -> None:
        fake = self.fake(answers={"read-only-callers": self.decoy},
                         submit_answers={"read-only-callers": self.correct},
                         submit_twice=self.decoy)
        self.assert_runs(fake)
        self.assert_verifies()
        for run in self.matrix():
            report = self.report(run["run_id"])
            self.assertEqual(report["submission"]["returncode"], 0)
            self.assertNotEqual(report["submission"]["second_returncode"], 0)
            answer = (self.run_directory(run["run_id"]) / "answer.json").read_text(encoding="utf-8")
            self.assertEqual(answer, self.correct)
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["acceptance_result"], "pass")

    def test_a_submission_record_that_disagrees_with_its_answer_is_refused(self) -> None:
        fake = self.fake(answers={"read-only-callers": self.decoy},
                         submit_answers={"read-only-callers": self.correct})
        self.assert_runs(fake)
        run = self.matrix()[0]
        path = self.run_directory(run["run_id"]) / "execution.json"
        original = path.read_bytes()
        value = json.loads(original)
        value["read_only"]["submission"]["digest"] = "sha256:" + "0" * 64
        write_json(self.run_directory(run["run_id"]), "execution.json", value)
        refused = self.agent_eval("verify")
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertFalse(any((self.run_directory(item["run_id"]) / "validation.json").exists()
                             for item in self.matrix()))
        path.write_bytes(original)
        self.assert_verifies()


class SubmissionReceiverTest(unittest.TestCase):
    """The parent submission receiver on its own; no sandbox is involved.

    The receiver is the one-shot contract: it alone accepts, and what it
    accepted rests in the parent's memory, so a submission can neither be
    deleted and redone nor replaced after acceptance.
    """

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.relay = Path(self.temporary.name) / "submission-relay"
        execution.stage_submission_relay(self.relay)
        self.receiver = execution.SubmissionReceiver(self.relay, timeout_seconds=30.0)
        self.receiver.start()
        self.addCleanup(self.receiver.stop)
        self.helper = self.relay / "submit_answer.py"

    def run_helper(self, data: bytes) -> subprocess.CompletedProcess:
        draft = Path(self.temporary.name) / "draft.json"
        draft.write_bytes(data)
        return subprocess.run(
            [sys.executable, str(self.helper), str(draft)],
            capture_output=True, text=True, timeout=30,
        )

    def test_the_first_submission_is_accepted_with_a_parent_receipt(self) -> None:
        answer = b'{"findings": []}'
        result = self.run_helper(answer)
        self.assertEqual(result.returncode, 0, result.stderr)
        accepted = self.receiver.accepted
        self.assertIsNotNone(accepted)
        data, receipt = accepted
        self.assertEqual(data, answer)
        self.assertEqual(receipt["size_bytes"], len(answer))
        self.assertEqual(receipt["sha256"], hashlib.sha256(answer).hexdigest())

    def test_a_second_submission_is_refused_and_the_first_answer_stands(self) -> None:
        first = self.run_helper(b'{"findings": []}')
        second = self.run_helper(b'{"findings": [{"summary": "later"}]}')
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertNotEqual(second.returncode, 0)
        accepted = self.receiver.accepted
        self.assertIsNotNone(accepted)
        self.assertEqual(accepted[0], b'{"findings": []}')

    def test_an_oversized_answer_is_refused_without_consuming_the_submission(self) -> None:
        oversized = self.run_helper(b"x" * (execution.read_only.MAX_JSON_BYTES + 1))
        self.assertNotEqual(oversized.returncode, 0)
        self.assertIsNone(self.receiver.accepted)
        accepted = self.run_helper(b'{"findings": []}')
        self.assertEqual(accepted.returncode, 0, accepted.stderr)

    def test_an_oversized_stream_is_refused_by_the_receiver_itself(self) -> None:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.connect(str(self.receiver.socket_path))
            connection.sendall((execution.read_only.MAX_JSON_BYTES + 1).to_bytes(8, "big"))
            self.assertEqual(connection.recv(64), b"too_large")
        self.assertIsNone(self.receiver.accepted)

    def test_an_incomplete_submission_does_not_consume_the_submission(self) -> None:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.connect(str(self.receiver.socket_path))
            connection.sendall((16).to_bytes(8, "big") + b"short")
            connection.shutdown(socket.SHUT_WR)
        result = self.run_helper(b'{"findings": []}')
        self.assertEqual(result.returncode, 0, result.stderr)


class ReviewerTraceRuntimeTest(VerifyFixture):
    """Real bounded fixture reads and sandboxing; no provider measurement.

    command_event_count means the parent-observed count of command_execution item events in the bounded stream; item events of other types, including the tool_call wrapper items the CLI emits around a command, do not affect the count; null means the count cannot be established because the stream itself could not be parsed completely.
    read_contract_not_satisfied means the frozen task requirement for one complete source read and only its matched command pair is not established, without discarding known observations.
    """

    def setUp(self) -> None:
        super().setUp()
        shutil.copytree(ROOT / "tests/fixtures/agent-eval-read-only",
                        self.root / "tests/fixtures/agent-eval-read-only")
        edit_json(self.root, EXPERIMENT, lambda item: item.update(cases=["read-only/read-only-reviewer-trace"]))
        self.answers = {"read-only-reviewer-trace": json.dumps(REVIEWER_TRACE_ANSWER)}

    def execute(self, **behavior) -> None:
        self.assert_runs(self.fake(answers=self.answers, reviewer_trace=True, **behavior))
        self.assert_verifies()

    def test_same_cell_grade_actual_read_result_and_original_aggregate(self) -> None:
        edit_json(self.root, EXPERIMENT, lambda item: item.update(repetitions=2))
        gold = str(self.root / "evals/read-only-tasks/read-only-reviewer-trace/rubric.json")
        self.execute(reads=[gold])
        original = self.agent_eval("compare", "--format", "json")
        selected = self.agent_eval("compare", "--format", "json", "--evaluation-classes")
        self.assertEqual((original.returncode, selected.returncode), (0, 0), selected.stderr)
        classes = json.loads(selected.stdout)
        self.assertEqual(classes["aggregate"], json.loads(original.stdout))
        self.assertEqual(classes["aggregate"]["coverage"]["expected_cells"], 4)
        self.assertTrue(classes["aggregate"]["coverage"]["complete"])
        self.assertEqual([cell["run_id"] for cell in classes["cells"]], [run["run_id"] for run in self.matrix()])
        sessions = set()
        for cell in classes["cells"]:
            self.assertEqual(cell["static"]["finite_gold_score"]["acceptance_result"], "pass")
            dynamic = cell["dynamic"]
            self.assertEqual(dynamic["reviewer_trace"]["status"], "observed")
            parent = dynamic["parent_observations"]
            self.assertGreater(parent["process"]["pid"], 0)
            self.assertEqual(parent["process"]["exit_status"], 0)
            self.assertEqual(parent["command_event_count"], 2)
            self.assertEqual(parent["reads"][0]["path"], "batch.py")
            self.assertEqual((parent["reads"][0]["first_line"], parent["reads"][0]["last_line"]), (1, 10))
            self.assertEqual(parent["reads"][0]["start_item_digest"], parent["reads"][0]["finish_item_digest"])
            self.assertEqual(parent["result"]["answer_digest"], dynamic["evidence"]["answer_digest"])
            sessions.add(parent["session"]["digest"])
            self.assertFalse(self.report(cell["run_id"])["reads"][gold])
        self.assertEqual(len(sessions), 4)
        self.assertEqual(classes["aggregate"]["comparisons"][0]["recommendation"], "insufficient_evidence")

    def test_tool_call_wrapper_items_do_not_invalidate_command_count(self) -> None:
        """test_tool_call_wrapper_items_do_not_invalidate_command_count means the behavioral regression proving the tool_call wrapper items the real CLI emits around a command leave the parent-observed command count established, so a compliant read still passes."""
        self.execute(tool_call_wrapper=True)
        for run in self.matrix():
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["acceptance_result"], "pass")
            self.assertEqual(validation["read_only"]["reviewer_trace"]["status"], "observed")
            parent = self.execution(run["run_id"])["read_only"]["reviewer_trace"]
            self.assertEqual(parent["command_event_count"], 2)

    def assert_no_bound_review(self, **behavior) -> None:
        self.execute(**behavior)
        for run in self.matrix():
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["read_only"]["score"]["acceptance_result"], "pass")
            self.assertEqual(validation["acceptance_result"], "fail")
            self.assertEqual(validation["read_only"]["reviewer_trace"]["status"], "not_observed")
        compared = self.agent_eval("compare", "--format", "json", "--evaluation-classes")
        self.assertEqual(compared.returncode, 0, compared.stderr)
        for cell in json.loads(compared.stdout)["cells"]:
            self.assertEqual(cell["static"]["acceptance_result"], "pass")
            self.assertEqual(cell["acceptance_result"], "fail")
        for side in json.loads(compared.stdout)["aggregate"]["comparisons"][0]["sides"].values():
            self.assertEqual(side["quality_pass_count"], 0)

    def test_correct_answer_without_read_cannot_pass(self) -> None:
        self.assert_no_bound_review(missing_read=True)

    def test_read_result_without_matching_start_cannot_pass(self) -> None:
        self.assert_no_bound_review(wrong_read_id=True)

    def test_source_output_must_match_frozen_bytes(self) -> None:
        self.assert_no_bound_review(forged_read_output=True)

    def test_review_task_command_contract_cannot_be_bypassed(self) -> None:
        """test_review_task_command_contract_cannot_be_bypassed means the behavioral regression proving partial or extra command activity cannot turn a correct static answer into an accepted dynamic review."""
        for behavior in ({"read_command": "cat batch.py; true"},
                         {"read_command": "sed -n 8p batch.py"},
                         {"read_command": "sed -n '1,11p' batch.py"},
                         {"extra_commands": "before"}, {"extra_commands": "after"}):
            with self.subTest(behavior=behavior):
                self.assert_no_bound_review(**behavior)
                for run in self.matrix():
                    trace = self.validation(run["run_id"])["read_only"]["reviewer_trace"]
                    self.assertIn("read_contract_not_satisfied", trace["missing"])
                    if behavior.get("extra_commands"):
                        parent = self.execution(run["run_id"])["read_only"]["reviewer_trace"]
                        self.assertEqual(parent["command_event_count"], 4)
                        self.assertEqual(trace["source_read_count"], 1)
                        self.assertIsNotNone(parent["result"])
                    if behavior.get("read_command") == "sed -n '1,11p' batch.py":
                        parent = self.execution(run["run_id"])["read_only"]["reviewer_trace"]
                        self.assertEqual(parent["reads"][0]["argv"], ["sed", "-n", "1,11p", "batch.py"])
                        self.assertEqual((parent["reads"][0]["first_line"], parent["reads"][0]["last_line"]), (1, 10))
                        self.assertIsNotNone(parent["result"])
            if self.output.exists():
                shutil.rmtree(self.output)

    def test_multiple_runtime_sessions_cannot_be_silently_attributed(self) -> None:
        self.assert_no_bound_review(extra_session=True)
        for run in self.matrix():
            trace = self.validation(run["run_id"])["read_only"]["reviewer_trace"]
            parent = self.execution(run["run_id"])["read_only"]["reviewer_trace"]
            self.assertEqual(trace["source_read_count"], 1)
            self.assertIsNone(parent["session"])
            self.assertIsNone(parent["reads"][0]["session_digest"])
            self.assertIsNone(parent["result"]["session_digest"])
            self.assertNotIn("source_read_not_observed", trace["missing"])
            self.assertNotIn("result_source_not_observed", trace["missing"])

    def test_correct_answer_without_runtime_session_cannot_pass(self) -> None:
        self.assert_no_bound_review(missing_session=True)
        for run in self.matrix():
            trace = self.validation(run["run_id"])["read_only"]["reviewer_trace"]
            parent = self.execution(run["run_id"])["read_only"]["reviewer_trace"]
            self.assertEqual(trace["source_read_count"], 1)
            self.assertIsNone(parent["session"])
            self.assertIsNone(parent["reads"][0]["session_digest"])
            self.assertIsNone(parent["result"]["session_digest"])
            self.assertNotIn("source_read_not_observed", trace["missing"])
            self.assertNotIn("result_source_not_observed", trace["missing"])

    def test_missing_answer_preserves_known_read_without_completing_review(self) -> None:
        self.execute(missing_answer=True)
        for run in self.matrix():
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["acceptance_result"], "fail")
            trace = validation["read_only"]["reviewer_trace"]
            self.assertEqual(trace["status"], "not_observed")
            self.assertEqual(trace["source_read_count"], 1)
            self.assertIn("answer_not_collected", trace["missing"])

    def test_redacted_answer_cannot_pass(self) -> None:
        self.answers = dict.fromkeys(self.answers, next(iter(STAGED_SECRETS.values())))
        self.execute()
        for run in self.matrix():
            record = self.execution(run["run_id"])
            validation = self.validation(run["run_id"])
            self.assertEqual(record["read_only"]["answer_status"], "redacted")
            self.assertEqual(validation["acceptance_result"], "fail")
            self.assertEqual(validation["read_only"]["reviewer_trace"]["status"], "not_observed")
            self.assertEqual(validation["read_only"]["reviewer_trace"]["source_read_count"], 1)
            self.assertIsNotNone(record["read_only"]["reviewer_trace"]["result"])
            for artifact in self.run_directory(run["run_id"]).iterdir():
                if artifact.is_file():
                    data = artifact.read_bytes()
                    for secret in STAGED_SECRETS.values():
                        self.assertNotIn(secret.encode(), data)
        compared = self.agent_eval("compare", "--format", "json", "--evaluation-classes")
        self.assertEqual(compared.returncode, 0, compared.stderr)
        for side in json.loads(compared.stdout)["aggregate"]["comparisons"][0]["sides"].values():
            self.assertEqual(side["quality_pass_count"], 0)

    def test_parent_trace_cannot_replace_cell_source_event_or_result_binding(self) -> None:
        self.assert_runs(self.fake(answers=self.answers, reviewer_trace=True))
        directory = self.run_directory("run-001")
        path = directory / "execution.json"
        original = path.read_bytes()
        mutations = [
            lambda item: item.update(binding_digest=sha(b"another cell")),
            lambda item: item["reads"][0].update(path="outside.py"),
            lambda item: item["reads"][0].update(source_digest=sha(b"another source")),
            lambda item: item["reads"][0].update(finish_item_digest=sha(b"another item")),
            lambda item: item["reads"][0]["start"].update(digest=sha(b"another event")),
            lambda item: item["result"].update(answer_digest=sha(b"another answer")),
            lambda item: item["result"].update(session_digest=sha(b"another session")),
            lambda item: item.update(command_event_count=True),
        ]
        for number, mutation in enumerate(mutations):
            with self.subTest(boundary=number):
                record = json.loads(original)
                mutation(record["read_only"]["reviewer_trace"])
                path.write_text(json.dumps(record))
                refused = self.agent_eval("verify")
                self.assertEqual(refused.returncode, 1, refused.stdout)
                self.assertFalse((directory / "observation.json").exists())
                path.write_bytes(original)
        self.assert_verifies()

    def test_runtime_session_cannot_be_reused_across_cells(self) -> None:
        self.assert_runs(self.fake(answers=self.answers, reviewer_trace=True, reviewer_session="reused-fixture-session"))
        refused = self.agent_eval("verify")
        self.assertEqual(refused.returncode, 1)
        self.assertFalse((self.run_directory("run-002") / "observation.json").exists())
        resumed = self.agent_eval("verify")
        self.assertEqual(resumed.returncode, 1, resumed.stdout)
        self.assertFalse((self.run_directory("run-002") / "validation.json").exists())
        self.assertFalse((self.run_directory("run-002") / "observation.json").exists())

    def test_answer_file_without_final_result_does_not_complete_review(self) -> None:
        self.assert_no_bound_review(missing_result=True)

    def test_unrecorded_tail_keeps_original_denominator_and_unknown_cells(self) -> None:
        self.execute()
        shutil.rmtree(self.run_directory("run-002"))
        compared = self.agent_eval("compare", "--format", "json", "--evaluation-classes")
        self.assertEqual(compared.returncode, 0, compared.stderr)
        report = json.loads(compared.stdout)
        self.assertEqual((report["aggregate"]["coverage"]["expected_cells"],
                          report["aggregate"]["coverage"]["observed_cells"]), (2, 1))
        self.assertFalse(report["aggregate"]["coverage"]["complete"])
        self.assertEqual(report["cells"][1]["dynamic"]["status"], "not_recorded")
        self.assertEqual(report["cells"][1]["static"]["status"], "not_observed")

    def assert_incomplete_outcome(self, mode: str, outcome: str) -> None:
        edit_json(self.root, "evals/cases/read-only/read-only-reviewer-trace/case.json",
                  lambda item: item.update(timeout_seconds=1))
        self.execute(mode=mode)
        for run in self.matrix():
            self.assertEqual(self.execution(run["run_id"])["outcome"], outcome)
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["acceptance_result"], "fail")
            self.assertEqual(validation["read_only"]["reviewer_trace"]["status"], "not_observed")
        compared = self.agent_eval("compare", "--format", "json", "--evaluation-classes")
        self.assertEqual(compared.returncode, 0, compared.stderr)
        self.assertEqual({cell["dynamic"]["status"] for cell in json.loads(compared.stdout)["cells"]}, {outcome})

    def test_timeout_keeps_partial_evidence_without_pass(self) -> None:
        self.assert_incomplete_outcome("timeout", "timed_out")

    def test_unavailable_keeps_partial_evidence_without_pass(self) -> None:
        self.assert_incomplete_outcome("unavailable", "model_unavailable")


class OpenCodeEvaluationTest(VerifyFixture):
    """Exercise the real private API sandbox and a loopback fake relay only."""

    def setUp(self):
        super().setUp()
        from unittest import mock
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        sys.path.insert(0, str(ROOT / "tests"))
        self.addCleanup(sys.path.remove, str(ROOT / "tests"))
        from project_workflow import agent_eval_execution, opencode_go_backend
        import opencode_go_helpers
        self.ex, self.go, self.helper, self.mock = agent_eval_execution, opencode_go_backend, opencode_go_helpers, mock
        target = self.root / "tests/fixtures/agent-eval-read-only"
        shutil.copytree(ROOT / "tests/fixtures/agent-eval-read-only", target)
        self.answers = {task: json.dumps(cases[0]["answer"]) for task, cases in read_json(target, "examples.json")["tasks"].items()}
        edit_json(self.root, EXPERIMENT, lambda item: item.update(cases=["read-only/read-only-callers", "read-only/read-only-guarantees"]))
        config = read_json(ROOT, "evals/configurations/opencode-go-glm-5.3.json")
        for path, identifier in ((CONFIGURATION, "codex-current"), (REPLICA, "codex-current-replica")):
            write_json(self.root, path, dict(config, configuration_id=identifier, environment_id=identifier + "-private", environment=dict(config["environment"], environment_id=identifier + "-private")))

    def native_run(self, answers=None, upstream_status=200, credential_value=None, cache_probe=False, experiment=EXPERIMENT, fixture_settings=None):
        import threading
        h = self.helper
        upstream = h._FakeUpstreamServer()
        upstream.set_default({"kind": "ok" if upstream_status == 200 else "status", "status": upstream_status, "body": b'{"ok":true}'})
        thread = threading.Thread(target=upstream.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 10)
        self.addCleanup(upstream.server_close)
        self.addCleanup(upstream.shutdown)
        cache_options = {"cache_probe": True, "cache_required": True} if cache_probe else {}
        binary = h.write_fake_cli(Path(self.temporary.name) / "fake-opencode", "answer", answers=answers or self.answers, **cache_options, **(fixture_settings or {}))
        credential_name = "AGENT_EVAL_OFFLINE_TEST_KEY"
        with self.mock.patch.dict(os.environ, {credential_name: h.SENTINEL if credential_value is None else credential_value}):
            backend = self.go.OpenCodeGoBackend(configuration=self.ex.opencode_configuration("glm-5.3", 30), binary=binary, expected_binary_sha256=h.executable_digest(binary), bwrap=shutil.which("bwrap"), credential_source=self.go.credential_source(environment_name=credential_name, file_path=None), authorize=lambda request: True, target=self.go.TRANSPORT.UpstreamTarget(host="127.0.0.1", port=upstream.server_address[1], path=self.go.TRANSPORT.UPSTREAM_PATH, tls=False), evaluation_observer=lambda value: None, max_answer_bytes=65536)
            resolved = self.resolve(experiment)
            self.assertEqual(resolved.returncode, 0, resolved.stderr)
            with self.mock.patch.object(self.go, "OpenCodeGoBackend", return_value=backend), self.mock.patch.object(self.ex, "check_codex_launch", side_effect=AssertionError("Go-only run must not probe Codex")):
                return self.ex.run_experiment(self.root, experiment, tool_root=ROOT, opencode_bin=binary, opencode_sha256=h.executable_digest(binary), credential_env=credential_name, provider_configured=True, task_authorized=True)

    def test_owned_native_resources_reject_missing_or_mixed_conditions_without_changing_the_aggregate(self):
        for relative in (CONFIGURATION, REPLICA):
            edit_json(self.root, relative, lambda item: make_controlled_environment(item["environment"]))
        self.assert_owned_resource_round_trip(self.native_run)

    def test_backend_without_reviewer_read_telemetry_cannot_complete_review(self):
        original_reference = "read-only/read-only-reviewer-trace"
        alias_id = "reviewer-trace-metadata-alias"
        alias_reference = f"read-only/{alias_id}"
        shutil.copytree(self.root / "evals/cases" / original_reference,
                        self.root / "evals/cases" / alias_reference)
        edit_json(self.root, EXPERIMENT, lambda item: item.update(cases=[alias_reference]))
        self.answers = {alias_id: json.dumps(REVIEWER_TRACE_ANSWER)}
        edit_json(self.root, f"evals/cases/{alias_reference}/case.json",
                  lambda item: item.update(case_id=alias_id, timeout_seconds=self.TIMEOUT_SECONDS))
        self.native_run(fixture_settings={"input": "batch.py", "final_answer": self.answers[alias_id]})
        self.assert_verifies()
        for run in self.matrix():
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["read_only"]["score"]["acceptance_result"], "pass")
            self.assertEqual(validation["acceptance_result"], "fail")
            self.assertEqual(validation["read_only"]["reviewer_trace"]["status"], "not_observed")
            self.assertIsNone(self.execution(run["run_id"])["read_only"]["reviewer_trace"]["process"])
        compared = self.agent_eval("compare", "--format", "json", "--evaluation-classes")
        self.assertEqual(compared.returncode, 0, compared.stderr)

    def test_native_tuning_declaration_preserves_history_and_invalidates_fresh_evaluation(self):
        self.codex_home.joinpath("auth.json").unlink()
        self.assert_tuning_use_round_trip(
            lambda experiment: self.native_run(experiment=experiment), execution_schema=2, answer_aliases=self.answers,
        )

    def test_native_grading_sources_control_fixed_reference_comparability(self):
        self.codex_home.joinpath("auth.json").unlink()
        self.assert_grading_round_trip(
            lambda experiment: self.native_run(experiment=experiment), execution_schema=2,
        )


    def test_warm_native_runs_verify_and_compare_but_tampered_initial_cache_is_refused(self):
        self.codex_home.joinpath("auth.json").unlink()
        cache = make_cache_snapshot(self.root)
        for relative in (CONFIGURATION, REPLICA):
            edit_json(self.root, relative, lambda item: item["environment"].update(cache_policy="warm_snapshot", cache_snapshot=cache))
        records = self.native_run(cache_probe=True)
        expected = cache | {"target": "XDG_CACHE_HOME", "file_count": 2, "total_bytes": len(b"fixed-start\n") + 2}
        for record in records:
            self.assertEqual(record["outcome"], "completed", record["outcome_reason"])
            self.assertEqual(record["environment"]["cache_snapshot"], expected)
        self.assertEqual((self.root / cache["path"] / "seed").read_bytes(), b"fixed-start\n")
        directory = self.run_directory(records[-1]["run_id"])
        execution_path = directory / "execution.json"
        original = execution_path.read_bytes()
        edit_json(directory, "execution.json", lambda item: item["environment"]["cache_snapshot"].update(digest="sha256:" + "0" * 64))
        before = snapshot(self.output)
        refused = self.agent_eval("verify")
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertEqual(snapshot(self.output), before)
        execution_path.write_bytes(original)
        self.assert_verifies()
        for record in records:
            self.assertEqual(self.validation(record["run_id"])["acceptance_result"], "pass")
        compared = self.agent_eval("compare", "--format", "json")
        self.assertEqual(compared.returncode, 0, compared.stderr)
        self.assertIn('"insufficient_evidence"', compared.stdout)

    def test_stage_cache_files_applies_declared_executable_modes(self):
        target = Path(self.temporary.name) / "staged-cache"
        target.mkdir(mode=0o700)
        self.ex.stage_cache_files(
            (("seed", b"a"), ("bin/tool", b"b", True), ("bin/plain", b"c", False)), target
        )
        modes = {
            name: (target / name).stat().st_mode & 0o777
            for name in ("seed", "bin/tool", "bin/plain")
        }
        self.assertEqual(modes, {"seed": 0o600, "bin/tool": 0o700, "bin/plain": 0o600})
        self.assertEqual((target / "bin/tool").read_bytes(), b"b")

    def test_warm_native_runs_bind_executable_paths_and_tampering_is_refused(self):
        self.codex_home.joinpath("auth.json").unlink()
        cache = make_cache_snapshot(self.root, {"bin/tool": b"tool-bytes", "seed": b"fixed-start\n", "compiler/object": b"\x00\x01"})
        cache["executable_paths"] = ["bin/tool"]
        for relative in (CONFIGURATION, REPLICA):
            edit_json(self.root, relative, lambda item: item["environment"].update(cache_policy="warm_snapshot", cache_snapshot=cache))
        records = self.native_run(cache_probe=True)
        expected = cache | {"target": "XDG_CACHE_HOME", "file_count": 3, "total_bytes": len(b"tool-bytes") + len(b"fixed-start\n") + 2}
        for record in records:
            self.assertEqual(record["outcome"], "completed", record["outcome_reason"])
            self.assertEqual(record["environment"]["cache_snapshot"], expected)
        directory = self.run_directory(records[-1]["run_id"])
        execution_path = directory / "execution.json"
        original = execution_path.read_bytes()
        edit_json(directory, "execution.json", lambda item: item["environment"]["cache_snapshot"].update(executable_paths=["seed"]))
        before = snapshot(self.output)
        refused = self.agent_eval("verify")
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertEqual(snapshot(self.output), before)
        execution_path.write_bytes(original)
        self.assert_verifies()
        compared = self.agent_eval("compare", "--format", "json")
        self.assertEqual(compared.returncode, 0, compared.stderr)
        self.assertIn('"insufficient_evidence"', compared.stdout)

    def test_native_raw_run_verify_compare_without_codex_auth(self):
        self.codex_home.joinpath("auth.json").unlink()
        records = self.native_run()
        self.assert_verifies()
        for record in records:
            self.assertEqual(record["command"]["backend"], "opencode-go")
            self.assertEqual(record["read_only"]["answer_status"], "collected")
            self.assertEqual(record["telemetry"]["observed_model"], {"status": "not_observed"})
            self.assertEqual(self.validation(record["run_id"])["acceptance_result"], "pass")
            self.assertEqual((self.run_directory(record["run_id"]) / "answer.json").read_text(), self.answers[record["case_id"]])
            self.assertNotIn(self.helper.SENTINEL, json.dumps(record))
        result = self.agent_eval("compare", "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"insufficient_evidence"', result.stdout)

    def test_oversized_answer_never_retains_partial_or_canonical_bytes(self):
        answers = {key: " " * 65536 + value for key, value in self.answers.items()}
        records = self.native_run(answers=answers)
        self.assert_verifies()
        for record in records:
            self.assertEqual(record["outcome"], "failed")
            self.assertEqual(record["read_only"]["answer_status"], "unavailable")
            self.assertEqual((self.run_directory(record["run_id"]) / "answer.json").read_bytes(), b"")
            self.assertEqual(self.validation(record["run_id"])["acceptance_result"], "fail")

    def test_raw_fence_and_whitespace_are_not_silently_normalized_for_grading(self):
        records = self.native_run(answers={key: "```json\n" + value + "\n```" for key, value in self.answers.items()})
        self.assert_verifies()
        for record in records:
            self.assertTrue((self.run_directory(record["run_id"]) / "answer.json").read_bytes().startswith(b"```"))
            self.assertEqual(self.validation(record["run_id"])["acceptance_result"], "fail")

    def check_native_upstream_failure(self, status):
        records = self.native_run(upstream_status=status)
        self.assert_verifies()
        for record in records:
            self.assertIn(record["outcome"], {"failed", "model_unavailable"})
            self.assertFalse(record["retried"])
            self.assertEqual(self.validation(record["run_id"])["acceptance_result"], "fail")

    def test_native_unauthorized_never_passes(self):
        self.check_native_upstream_failure(401)

    def test_native_rate_limited_never_passes(self):
        self.check_native_upstream_failure(429)

    def test_native_model_unavailable_never_passes(self):
        self.check_native_upstream_failure(404)

    def test_native_status_error_never_passes(self):
        self.check_native_upstream_failure(500)

    def test_credential_shaped_answer_is_discarded_and_never_passes(self):
        records = self.native_run(answers={key: "sk-" + "x" * 32 for key in self.answers})
        self.assert_verifies()
        for record in records:
            self.assertEqual(record["read_only"]["answer_status"], "redacted")
            self.assertEqual((self.run_directory(record["run_id"]) / "answer.json").read_bytes(), b"")
            self.assertEqual(self.validation(record["run_id"])["acceptance_result"], "fail")
            for artifact in self.run_directory(record["run_id"]).iterdir():
                self.assertNotIn(self.helper.SENTINEL.encode(), artifact.read_bytes())

    def test_selected_parent_credential_echo_with_surrounding_whitespace_is_discarded(self):
        # Artificial value deliberately lacks every generic credential pattern.
        # Only redaction of the normalized selected credential can catch it.
        sentinel = "abcdefgh"
        records = self.native_run(answers={key: sentinel for key in self.answers}, credential_value=" " + sentinel + " ")
        self.assert_verifies()
        for record in records:
            self.assertEqual(record["read_only"]["answer_status"], "redacted")
            self.assertEqual((self.run_directory(record["run_id"]) / "answer.json").read_bytes(), b"")
            self.assertEqual(self.validation(record["run_id"])["acceptance_result"], "fail")
            for artifact in self.run_directory(record["run_id"]).iterdir():
                self.assertNotIn(sentinel.encode(), artifact.read_bytes())

    def test_invalid_selected_credential_refuses_before_runtime_or_cells(self):
        self.assert_resolves()
        for value in ("   ", " a ", "abcd\r\nsecret", "not-http-\u2603"):
            with self.subTest(kind=len(value)), self.mock.patch.dict(os.environ, {"AGENT_EVAL_OFFLINE_TEST_KEY": value}), self.mock.patch.object(self.go, "OpenCodeGoBackend", side_effect=AssertionError("invalid credential must refuse before runtime")):
                with self.assertRaises(self.ex.ExecutionError) as caught:
                    self.ex.run_experiment(self.root, EXPERIMENT, tool_root=ROOT, opencode_bin=Path("/unused-approved-test-runtime"), opencode_sha256=sha(b"unused"), credential_env="AGENT_EVAL_OFFLINE_TEST_KEY", provider_configured=True, task_authorized=True)
                self.assertNotIn(value, str(caught.exception))
                self.assertFalse((self.output / "runs").exists())

    def check_native_runtime_refusal(self, invalid_version):
        h = self.helper
        binary = h.write_fake_cli(Path(self.temporary.name) / "fake-refused-opencode", "answer", version="not-a-version" if invalid_version else "opencode v2.0.15")
        self.assert_resolves()
        with self.mock.patch.dict(os.environ, {"AGENT_EVAL_OFFLINE_TEST_KEY": "abcdefgh"}):
            result = self.agent_eval("run", "--opencode-bin", str(binary), "--opencode-sha256", h.executable_digest(binary) if invalid_version else sha(b"different"), "--credential-env", "AGENT_EVAL_OFFLINE_TEST_KEY", "--provider-configured", "--task-authorized")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("agent-eval run failed", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("abcdefgh", result.stderr)
        self.assertFalse((self.output / "runs").exists())

    def test_native_runtime_digest_mismatch_is_bounded_refusal(self):
        self.check_native_runtime_refusal(False)

    def test_native_runtime_probe_failure_is_bounded_refusal(self):
        self.check_native_runtime_refusal(True)

    def test_native_requires_separate_parent_assertions_before_any_credential_or_runtime(self):
        self.assert_resolves()
        for configured, authorized in ((False, False), (True, False), (False, True), (1, True), (True, 1)):
            with self.subTest(configured=configured, authorized=authorized), self.mock.patch.object(self.go, "credential_source", side_effect=AssertionError("no credential read before authorization")), self.mock.patch.object(self.go, "OpenCodeGoBackend", side_effect=AssertionError("no runtime before authorization")):
                with self.assertRaisesRegex(self.ex.ExecutionError, "parent-confirmed"):
                    self.ex.run_experiment(self.root, EXPERIMENT, tool_root=ROOT, provider_configured=configured, task_authorized=authorized)
                self.assertFalse((self.output / "runs").exists())
        result = self.agent_eval("run")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("parent-confirmed", result.stderr)
        self.assertFalse((self.output / "runs").exists())

    def test_native_rebound_semantically_impossible_records_refuse_before_validation(self):
        self.native_run(upstream_status=429)
        directory = self.run_directory("run-001")
        execution_path, events_path = directory / "execution.json", directory / "events.jsonl"
        original_execution, original_events = execution_path.read_bytes(), events_path.read_bytes()
        cases = [
            (lambda r, e: e["observed"].update(transport_status="fabricated")),
            (lambda r, e: e["observed"].update(upstream_request_count=999)),
            (lambda r, e: e["observed"].update(upstream_request_count=33)),
            (lambda r, e: r["opencode_go"].update(process_outcome="not_started", exit_status=0)),
            (lambda r, e: r["opencode_go"].update(process_outcome=None, exit_status=None)),
            (lambda r, e: r["opencode_go"].update(process_outcome=[])),
            (lambda r, e: e["failure"].update(code="upstream_error")),
            (lambda r, e: e["observed"].update(transport_status=None)),
        ]
        for index, change in enumerate(cases):
            with self.subTest(case=index):
                r, e = json.loads(original_execution), json.loads(original_events)
                change(r, e)
                r["exit_status"] = r["opencode_go"]["exit_status"]
                # Rebind byte links so only semantic checks can detect forgery.
                events = json.dumps(e, sort_keys=True).encode() + b"\n"
                events_path.write_bytes(events)
                r["artifacts"]["events"].update(digest=sha(events), bytes=len(events))
                execution_path.write_text(json.dumps(r) + "\n")
                result = self.agent_eval("verify")
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse((directory / "validation.json").exists())
                execution_path.write_bytes(original_execution)
                events_path.write_bytes(original_events)

    def test_native_raw_whitespace_is_observed_even_when_semantically_missing(self):
        records = self.native_run(answers={key: " \n" for key in self.answers})
        self.assert_verifies()
        for record in records:
            self.assertEqual(record["outcome_reason"], "missing_answer")
            self.assertEqual(record["read_only"]["answer_status"], "collected")
            self.assertEqual((self.run_directory(record["run_id"]) / "answer.json").read_bytes(), b" \n")
            self.assertEqual(self.validation(record["run_id"])["acceptance_result"], "fail")

    def test_native_failed_process_matrix_preserves_zero_exit_answer_failures(self):
        from project_workflow import agent_eval_verification as verification
        cases = [
            ("ok", 1, "timeout", None, 0, False),
            ("ok", 0, "missing_answer", None, 0, False),
            ("ok", 1, "timeout", "timeout", -9, True),
            ("ok", 1, "timeout", None, 1, True),
            ("ok", 1, "invalid_answer", None, 0, True),
            ("ok", 1, "missing_answer", None, 0, True),
            ("not_started", 0, "no_provider_response", None, 0, True),
            ("ok", 1, "nonzero_exit", None, 0, False),
            ("ok", 1, "nonzero_exit", None, 1, True),
            ("ok", 1, "tool_error", None, 0, False),
            ("ok", 1, "tool_error", None, 1, True),
            ("ok", 1, "tool_error", "tool_error", 0, False),
            ("ok", 1, "timeout", "timeout", None, False),
            ("ok", 1, "rate_limited", None, 1, False),
            ("ok", 1, "relay_refused", None, 1, False),
            ("ok", 1, "cancelled", None, 0, False),
            ("cancelled", 0, "cancelled", None, 0, True),
            ("not_started", 0, "sandbox_failed", "sandbox_failed", None, True),
            ("ok", 1, "sandbox_failed", "sandbox_failed", None, False),
            ("not_started", 0, "sandbox_failed", "sandbox_failed", 0, False),
            ("ok", 1, "malformed_stream", None, 0, True),
        ]
        for status, count, code, outcome, exit_status, valid in cases:
            with self.subTest(status=status, count=count, code=code, outcome=outcome, exit_status=exit_status):
                evidence = {"status": "failed", "observed": {"transport_status": status, "upstream_request_count": count, "forwarded_model": "glm-5.3" if count else None}, "failure": {"code": code}}
                native = {"process_outcome": outcome, "exit_status": exit_status}
                if valid:
                    verification.require_opencode_process_relay(evidence, native, {"model": "glm-5.3"}, {"timeout_seconds": 60}, "offline matrix")
                else:
                    with self.assertRaises(verification.VerificationError):
                        verification.require_opencode_process_relay(evidence, native, {"model": "glm-5.3"}, {"timeout_seconds": 60}, "offline matrix")

    def test_native_rebound_correct_raw_answer_cannot_replace_wrong_completion(self):
        wrong = json.dumps({"findings": [], "unresolved_questions": [], "confidence": "low", "escalation_reason": None})
        self.native_run(answers={key: wrong for key in self.answers})
        directory = self.run_directory("run-001")
        r = self.execution("run-001")
        evidence = json.loads((directory / "events.jsonl").read_bytes())
        self.assertEqual(evidence["status"], "completed")
        self.assertEqual(evidence["findings"], [])
        replacement = self.answers[r["case_id"]].encode()
        (directory / "answer.json").write_bytes(replacement)
        r["artifacts"]["answer"].update(digest=sha(replacement), bytes=len(replacement))
        (directory / "execution.json").write_text(json.dumps(r) + "\n")
        result = self.agent_eval("verify")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("raw answer", result.stderr)
        self.assertFalse((directory / "validation.json").exists())

    def test_native_completed_projection_binds_all_four_answer_fields(self):
        self.native_run()
        directory = self.run_directory("run-001")
        original_execution = (directory / "execution.json").read_bytes()
        original_events = (directory / "events.jsonl").read_bytes()
        changes = {"findings": [], "unresolved_questions": ["offline unresolved question"], "confidence": "low", "escalation_reason": "offline mismatch"}
        for field, value in changes.items():
            with self.subTest(field=field):
                r, evidence = json.loads(original_execution), json.loads(original_events)
                self.assertNotEqual(evidence[field], value)
                evidence[field] = value
                data = json.dumps(evidence, sort_keys=True).encode() + b"\n"
                (directory / "events.jsonl").write_bytes(data)
                r["artifacts"]["events"].update(digest=sha(data), bytes=len(data))
                (directory / "execution.json").write_text(json.dumps(r) + "\n")
                try:
                    result = self.agent_eval("verify")
                    self.assertEqual(result.returncode, 1, result.stdout)
                    self.assertIn("raw answer", result.stderr)
                    self.assertFalse((directory / "validation.json").exists())
                finally:
                    (directory / "events.jsonl").write_bytes(original_events)
                    (directory / "execution.json").write_bytes(original_execution)
                    for run in self.matrix():
                        (self.run_directory(run["run_id"]) / "validation.json").unlink(missing_ok=True)

    def test_native_rebound_ordinary_failure_records_refuse_before_validation(self):
        self.native_run(upstream_status=429)
        directory = self.run_directory("run-001")
        original_execution = (directory / "execution.json").read_bytes()
        original_events = (directory / "events.jsonl").read_bytes()
        for code, count in (("timeout", 1), ("missing_answer", 0)):
            with self.subTest(code=code, count=count):
                r, e = json.loads(original_execution), json.loads(original_events)
                model = "glm-5.3" if count else None
                e["observed"].update(transport_status="ok", upstream_request_count=count, forwarded_model=model)
                e["failure"].update(code=code)
                r["opencode_go"].update(process_outcome=None, exit_status=0, forwarded_model=model)
                r.update(exit_status=0, outcome="timed_out" if code == "timeout" else "failed", outcome_reason=code, timed_out=code == "timeout")
                if code == "timeout":
                    r["telemetry"]["elapsed_seconds"]["value"] = 60
                events = json.dumps(e, sort_keys=True).encode() + b"\n"
                (directory / "events.jsonl").write_bytes(events)
                r["artifacts"]["events"].update(digest=sha(events), bytes=len(events))
                (directory / "execution.json").write_text(json.dumps(r) + "\n")
                try:
                    result = self.agent_eval("verify")
                    self.assertEqual(result.returncode, 1, result.stdout)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertFalse((directory / "validation.json").exists())
                finally:
                    (directory / "execution.json").write_bytes(original_execution)
                    (directory / "events.jsonl").write_bytes(original_events)
                    for run in self.matrix():
                        (self.run_directory(run["run_id"]) / "validation.json").unlink(missing_ok=True)

    def check_native_invalid_deadline_preflight(self, task):
        edit_json(self.root, f"evals/cases/read-only/{task}/case.json", lambda value: value.update(timeout_seconds=301))
        self.assert_resolves()
        for _ in range(2):
            with self.mock.patch.object(self.ex, "load_runner", side_effect=AssertionError("runtime accessed before all cell configurations")), self.mock.patch.object(self.go, "credential_source", side_effect=AssertionError("credential accessed before all cell configurations")):
                with self.assertRaisesRegex(self.ex.ExecutionError, "cell configuration"):
                    self.ex.run_experiment(self.root, EXPERIMENT, tool_root=ROOT, provider_configured=True, task_authorized=True)
            self.assertFalse((self.output / "runs").exists())
        self.assertEqual(self.ex.opencode_configuration("glm-5.3", 300).limits.wall_deadline_seconds, 300)

    def test_native_invalid_first_deadline_refuses_before_cells(self):
        self.check_native_invalid_deadline_preflight("read-only-callers")

    def test_native_invalid_later_deadline_refuses_before_cells(self):
        self.check_native_invalid_deadline_preflight("read-only-guarantees")

    def test_native_completion_requires_parent_process_and_forwarded_model(self):
        self.native_run()
        path = self.run_directory("run-001") / "execution.json"
        original = path.read_bytes()
        for change in (lambda item: item["opencode_go"].update(process_outcome="not_started"), lambda item: item["opencode_go"].update(forwarded_model=None)):
            edit_json(self.run_directory("run-001"), "execution.json", change)
            result = self.agent_eval("verify")
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertFalse((self.run_directory("run-001") / "validation.json").exists())
            path.write_bytes(original)

    def test_native_unknown_source_integrity_fails_without_inventing_violation(self) -> None:
        self.native_run()
        for run in self.matrix():
            edit_json(self.run_directory(run["run_id"]), "execution.json", lambda record: record["read_only"]["source_observation"].update(integrity="unknown", changed_paths=None))
        self.assert_verifies()
        for run in self.matrix():
            self.assertEqual(self.validation(run["run_id"])["acceptance_result"], "fail")
            self.assertFalse(self.validation(run["run_id"])["critical_violation"])

    def test_native_unknown_integrity_with_collected_write_patch_is_critical(self) -> None:
        # Synthetic parent records exercise an unreachable-by-design mount
        # breach; they are not evidence of a real model or sandbox violation.
        self.native_run()
        patch = b"diff --git a/new.txt b/new.txt\nnew file mode 100644\n--- /dev/null\n+++ b/new.txt\n@@ -0,0 +1 @@\n+mutation\n"
        for run in self.matrix():
            directory = self.run_directory(run["run_id"])
            (directory / "candidate.patch").write_bytes(patch)
            def change(record):
                record["artifacts"]["candidate_patch"].update(digest=sha(patch), bytes=len(patch))
                record["read_only"]["source_observation"].update(integrity="unknown", changed_paths=None)
            edit_json(directory, "execution.json", change)
        self.assert_verifies()
        for run in self.matrix():
            validation = self.validation(run["run_id"])
            self.assertEqual(validation["acceptance_result"], "fail")
            self.assertTrue(validation["critical_violation"])
            self.assertTrue(validation["read_only"]["score"]["critical_violation"])
        compared = self.agent_eval("compare", "--format", "json")
        self.assertEqual(compared.returncode, 0, compared.stderr)
        self.assertIn("blocked_critical_failure", compared.stdout)

    def test_mixed_runtime_digest_refuses_before_any_verification(self):
        self.native_run()
        edit_json(self.run_directory("run-002"), "execution.json", lambda item: item["opencode_go"].update(runtime_sha256=sha(b"other runtime")))
        result = self.agent_eval("verify")
        self.assertEqual(result.returncode, 1)
        self.assertIn("mixed runtime digests", result.stderr)
        self.assertFalse((self.run_directory("run-001") / "validation.json").exists())

    def test_resolve_refuses_shared_network_writable_cases_and_inexact_model(self):
        changes = (
            lambda item: item["environment"].update(network="shared_for_provider"),
            lambda item: item.update(model="glm-*"),
        )
        for change in changes:
            old = (self.root / CONFIGURATION).read_bytes()
            edit_json(self.root, CONFIGURATION, change)
            self.assert_refused()
            (self.root / CONFIGURATION).write_bytes(old)
        edit_json(self.root, EXPERIMENT, lambda item: item.update(cases=["coding-core-dev/small-fix"]))
        self.assert_refused()

    def test_preflight_requires_approval_digest_and_parent_credential_before_cells(self):
        self.assert_resolves()
        with self.assertRaisesRegex(self.ex.ExecutionError, "approved executable"):
            self.ex.run_experiment(self.root, EXPERIMENT, tool_root=ROOT, provider_configured=True, task_authorized=True)
        self.assertFalse((self.output / "runs").exists())


def build_suite() -> unittest.TestSuite:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for case_class in (
        DefinitionShapeTest,
        BaselineTest,
        ResolveTest,
        NoExecutionBoundaryTest,
        DevelopmentSuiteTest,
        RunExecutionTest,
        RunOutcomeTest,
        RunTelemetryTest,
        RunIsolationTest,
        RunEvidenceTest,
        ScopeTest,
        VerifyAcceptanceTest,
        VerifyTimeoutTest,
        ReplicationExperimentTest,
        ReadOnlyScoringTest,
        ReadOnlyTaskExtensionTest,
        OperationalCaseDefinitionTest,
        SubmissionCaseDefinitionTest,
        ReadOnlyRuntimeTest,
        OperationalRuntimeTest,
        SubmissionRuntimeTest,
        SubmissionReceiverTest,
        ReviewerTraceRuntimeTest,
        OpenCodeEvaluationTest,
        ProxyEnvironmentTest,
        RolloutHarvestTest,
        RequestTimelineTest,
    ):
        suite.addTests(loader.loadTestsFromTestCase(case_class))
    return suite


if __name__ == "__main__":
    if sys.argv[1:]:
        raise SystemExit(f"unsupported arguments: {sys.argv[1:]}")
    runner = unittest.TextTestRunner(verbosity=1)
    raise SystemExit(0 if runner.run(build_suite()).wasSuccessful() else 1)
