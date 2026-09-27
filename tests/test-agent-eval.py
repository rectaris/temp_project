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
import subprocess
import sys
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
COMMAND = ROOT / "scripts/agent-eval.py"
COMPARISON = ROOT / "template/.project-agent-workflow/scripts/compare-harness-runs.py"
EXPERIMENT = "evals/experiments/codex-replication-dev.json"
EXPERIMENT_ID = "codex-replication-dev"
SMALL_FIX = "evals/cases/coding-core-dev/small-fix"
CROSS_FILE = "evals/cases/coding-core-dev/cross-file-change"
CONFIGURATION = "evals/configurations/codex-current.json"
REPLICA = "evals/configurations/codex-current-replica.json"
ENVIRONMENT = "evals/environments/bwrap-default.json"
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
}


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

    def assert_refused(self, fragment: str, experiment: str = EXPERIMENT) -> None:
        result = self.resolve(experiment)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("agent-eval resolve failed:", result.stderr)
        self.assertIn(fragment, result.stderr)
        self.assertFalse(
            (self.root / ".agent-artifacts").exists(),
            "a refused resolve must not write anything",
        )


class DefinitionShapeTest(ResolverFixture):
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

    def test_schema_version_must_be_the_integer_one(self) -> None:
        for relative in (f"{CROSS_FILE}/case.json", REPLICA, ENVIRONMENT, EXPERIMENT):
            original = (self.root / relative).read_bytes()
            for version in (True, 1.0, "1", 2, None):
                with self.subTest(definition=relative, version=version):
                    edit_json(self.root, relative, lambda value: value.update(schema_version=version))
                    self.assert_refused("schema_version must be the integer 1")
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
        for directory in (SMALL_FIX, CROSS_FILE):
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
        for directory in (SMALL_FIX, CROSS_FILE):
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
import glob, json, os, socket, subprocess, sys, time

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

emit({"type": "thread.started", "thread_id": "fake"})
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
message("REPORT " + json.dumps(report))

for relative, text in BEHAVIOR.get("files", {}).items():
    target = os.path.join(clone, relative)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w") as handle:
        handle.write(text)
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

if mode == "complete":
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
    ):
        suite.addTests(loader.loadTestsFromTestCase(case_class))
    return suite


if __name__ == "__main__":
    if sys.argv[1:]:
        raise SystemExit(f"unsupported arguments: {sys.argv[1:]}")
    runner = unittest.TextTestRunner(verbosity=1)
    raise SystemExit(0 if runner.run(build_suite()).wasSuccessful() else 1)
