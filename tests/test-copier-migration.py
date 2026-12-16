#!/usr/bin/env python3
"""Behavior tests for the pre-v1 direct-update guard."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
MIGRATOR = ROOT / "scripts/migrate-to-namespaced-layout.py"
VALIDATOR_PATH = ROOT / "scripts/validate-copier-update.py"
PROFILE_UPDATER_PATH = ROOT / "scripts/update_agent_model_profiles.py"


def load_validator_module():
    spec = importlib.util.spec_from_file_location("validate_copier_update", VALIDATOR_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VALIDATOR = load_validator_module()


def load_profile_updater_module():
    spec = importlib.util.spec_from_file_location("update_agent_model_profiles_for_migration_test", PROFILE_UPDATER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROFILE_UPDATER = load_profile_updater_module()


LEGACY_SEQUENTIAL_WORKER = '''name = "sequential_plan_worker"
description = "Bounded implementation worker for one assigned active plan with structured evidence and no descendant delegation."
model = "gpt-5.3-codex-spark"
model_reasoning_effort = "medium"
sandbox_mode = "workspace-write"

developer_instructions = """
Implement only the one active plan assigned by the parent.
Read the assigned plan and its required specs before editing.
Stay inside the explicit write scope; stop and report if the required change exceeds it.
Preserve unrelated user changes and do not weaken tests or validation.
Run every validation command required by the assigned plan.
Do not edit the assigned plan's status, ready_to_archive state, or archive location.
Do not process the next active plan.
Do not spawn descendant agents.
Do not commit changes.
Return changed paths, implementation summary, validation results, blockers, cross-plan impacts, and remaining risks.
"""
'''


class NamespacedLayoutMigrationTest(unittest.TestCase):
    def test_before_stage_fails_without_changing_the_repository(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            legacy = repo / "AGENTS.md"
            legacy.write_text("legacy project policy\n", encoding="utf-8")
            subprocess.run(["git", "add", "AGENTS.md"], cwd=repo, check=True)
            before = subprocess.run(
                ["git", "status", "--porcelain=v1"],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                check=True,
            ).stdout

            result = subprocess.run(
                ["python3", str(MIGRATOR), "--stage", "before"],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("destination was not changed", result.stderr)
            self.assertEqual(legacy.read_text(encoding="utf-8"), "legacy project policy\n")
            after = subprocess.run(
                ["git", "status", "--porcelain=v1"],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                check=True,
            ).stdout
            self.assertEqual(after, before)
            self.assertFalse((repo / ".project-agent-workflow-migration").exists())

    def test_after_stage_is_a_no_op(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            result = subprocess.run(
                ["python3", str(MIGRATOR), "--stage", "after"],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
            )
            self.assertIn("update guard completed", result.stdout)
            self.assertEqual(
                subprocess.run(
                    ["git", "status", "--porcelain=v1"],
                    cwd=repo,
                    text=True,
                    stdout=subprocess.PIPE,
                    check=True,
                ).stdout,
                "",
            )


# ValidationWitnessProvenanceMigrationTest retired in stage D-5R B4
# (#136): the v1.4.5 validation-witness migration and its snapshot
# script (scripts/snapshot-validation-witness-provenance.py) retire
# with the template plan machinery, following the update-boundary
# consultation (2026-12-12-stageD5-impl-b4-update-boundary, option
# (a) accepted). No shipped verifier remains for the provenance
# snapshots to serve, and the downstream projects are already past
# the boundary.


class CopierOwnedContentValidationTest(unittest.TestCase):
    def make_repository(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = tempfile.TemporaryDirectory()
        repository = Path(temporary.name)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repository, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=repository, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=repository, check=True)
        (repository / ".project-agent-workflow").mkdir()
        (repository / ".project-agent-workflow/ownership.yaml").write_bytes(
            (ROOT / "template/.project-agent-workflow/ownership.yaml").read_bytes()
        )
        (repository / "AGENTS.md").write_text("project policy\n", encoding="utf-8")
        (repository / ".copier-answers.yml").write_text("_commit: v1.2.1\n", encoding="utf-8")
        agents = repository / ".codex/agents"
        agents.mkdir(parents=True)
        (agents / "repo_explorer.toml").write_text(
            '''name = "repo_explorer"
description = "Project helper."
model = "old-model"
model_reasoning_effort = "medium"
sandbox_mode = "read-only"
developer_instructions = """Preserve this instruction."""
''',
            encoding="utf-8",
        )
        (agents / "sequential_plan_worker.toml").write_text(
            LEGACY_SEQUENTIAL_WORKER, encoding="utf-8"
        )
        subprocess.run(["git", "add", "."], cwd=repository, check=True)
        subprocess.run(["git", "commit", "-qm", "baseline"], cwd=repository, check=True)
        return temporary, repository

    def test_rejects_project_owned_and_unclassified_content_changes(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        for relative in ("AGENTS.md", "product.txt"):
            with self.subTest(relative=relative):
                path = repository / relative
                if relative == "product.txt":
                    path.write_text("baseline\n", encoding="utf-8")
                    subprocess.run(["git", "add", relative], cwd=repository, check=True)
                    subprocess.run(["git", "commit", "-qm", "add product"], cwd=repository, check=True)
                path.write_text("unexpected update\n", encoding="utf-8")
                with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, "project-owned"):
                    VALIDATOR.validate(repository)
                subprocess.run(["git", "restore", relative], cwd=repository, check=True)

    def test_rejects_a_git_repository_without_a_committed_ownership_inventory(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        subprocess.run(
            ["git", "rm", "-q", ".project-agent-workflow/ownership.yaml"],
            cwd=repository,
            check=True,
        )
        subprocess.run(["git", "commit", "-qm", "remove ownership inventory"], cwd=repository, check=True)
        (repository / "AGENTS.md").write_text("unexpected update\n", encoding="utf-8")
        with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, "ownership inventory"):
            VALIDATOR.validate(repository)

    def test_rejects_replacement_of_a_declared_project_owned_model_field(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        (repository / ".project-agent-workflow/managed.txt").write_text("managed\n", encoding="utf-8")
        agent = repository / ".codex/agents/repo_explorer.toml"
        original = agent.read_text(encoding="utf-8")
        for before, after in (
            ('model = "old-model"', 'model = "gpt-5.6-luna"'),
            ('model_reasoning_effort = "medium"', 'model_reasoning_effort = "low"'),
        ):
            with self.subTest(field=before):
                agent.write_text(original.replace(before, after, 1), encoding="utf-8")
                with self.assertRaisesRegex(
                    VALIDATOR.UpdateValidationError, "project-owned agent profile field"
                ):
                    VALIDATOR.validate(repository)
        agent.write_text(original, encoding="utf-8")
        VALIDATOR.validate(repository)

    def test_allows_inserting_only_an_absent_default(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        agent = repository / ".codex/agents/repo_explorer.toml"
        without_effort = agent.read_text(encoding="utf-8").replace(
            'model_reasoning_effort = "medium"\n', ""
        )
        agent.write_text(without_effort, encoding="utf-8")
        subprocess.run(["git", "add", str(agent.relative_to(repository))], cwd=repository, check=True)
        subprocess.run(["git", "commit", "-qm", "drop the effort field"], cwd=repository, check=True)

        filled = PROFILE_UPDATER.render_profile(
            without_effort, *PROFILE_UPDATER.PROFILES["repo_explorer"]
        )
        self.assertIn('model = "old-model"', filled)
        self.assertIn('model_reasoning_effort = "low"', filled)
        agent.write_text(filled, encoding="utf-8")
        VALIDATOR.validate(repository)

        agent.write_text(
            filled.replace('model_reasoning_effort = "low"', 'model_reasoning_effort = "high"', 1),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, "unexpected default"):
            VALIDATOR.validate(repository)

    def test_preserves_model_fields_when_project_owns_a_custom_profile_name(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        agent = repository / ".codex/agents/repo_explorer.toml"
        customized = agent.read_text(encoding="utf-8").replace(
            'name = "repo_explorer"', 'name = "project_repository_reader"'
        )
        agent.write_text(customized, encoding="utf-8")
        subprocess.run(["git", "add", str(agent.relative_to(repository))], cwd=repository, check=True)
        subprocess.run(["git", "commit", "-qm", "customize profile name"], cwd=repository, check=True)

        rendered = PROFILE_UPDATER.render_profile(
            customized, *PROFILE_UPDATER.PROFILES["repo_explorer"]
        )
        self.assertEqual(rendered, customized)
        agent.write_text(rendered, encoding="utf-8")

        VALIDATOR.validate(repository)

    def test_rejects_any_change_to_an_unseeded_agent_profile(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        agent = repository / ".codex/agents/project_custom.toml"
        agent.write_text(
            'name = "project_custom"\n'
            'description = "Project profile."\n'
            'model = "project-model"\n'
            'model_reasoning_effort = "high"\n',
            encoding="utf-8",
        )
        subprocess.run(["git", "add", str(agent.relative_to(repository))], cwd=repository, check=True)
        subprocess.run(["git", "commit", "-qm", "add project profile"], cwd=repository, check=True)

        # Both declared fields keep their parsed values, so only an
        # unconditional unseeded-profile rejection can stop this diff.
        agent.write_text(
            'name = "project_custom"\n'
            'description = "Project profile."\n'
            'model  =  "project-model"\n'
            'model_reasoning_effort = "high"\n',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(
            VALIDATOR.UpdateValidationError, "not a seeded profile"
        ):
            VALIDATOR.validate(repository)

    def test_rejects_agent_instruction_changes(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        agent = repository / ".codex/agents/repo_explorer.toml"
        original = agent.read_text(encoding="utf-8")
        agent.write_text(original.replace("Preserve this instruction.", "Changed instruction."), encoding="utf-8")
        with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, "agent profile"):
            VALIDATOR.validate(repository)
        agent.write_text(original, encoding="utf-8")


    def write_ignored_file(
        self, repository: Path, relative: str, rule: str, content: str = "rendered\n"
    ) -> Path:
        gitignore = repository / ".gitignore"
        gitignore.write_text(rule + "\n", encoding="utf-8")
        subprocess.run(["git", "add", ".gitignore"], cwd=repository, check=True)
        subprocess.run(["git", "commit", "-qm", "add ignore rule"], cwd=repository, check=True)
        path = repository / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_rejects_an_ignored_untracked_managed_file(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        # The gakumasu-timeline case (#134): its project-owned
        # .gitignore hid the rendered PR template from every update
        # commit. The rejection must name the path and the rule source.
        self.write_ignored_file(
            repository, ".github/pull_request_template.md", ".github/**.md"
        )
        with self.assertRaises(VALIDATOR.UpdateValidationError) as caught:
            VALIDATOR.validate(repository)
        message = str(caught.exception)
        self.assertIn(".github/pull_request_template.md", message)
        self.assertIn(".gitignore:1:.github/**.md", message)

    def test_allows_an_ignored_managed_file_once_tracked(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        self.write_ignored_file(
            repository, ".github/pull_request_template.md", ".github/**.md"
        )
        subprocess.run(
            ["git", "add", "-f", ".github/pull_request_template.md"],
            cwd=repository,
            check=True,
        )
        subprocess.run(["git", "commit", "-qm", "track the PR template"], cwd=repository, check=True)
        VALIDATOR.validate(repository)

    def test_allows_an_ignored_file_outside_the_managed_patterns(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        self.write_ignored_file(repository, "notes/local.md", "notes/")
        VALIDATOR.validate(repository)

    def test_allows_ignored_update_noise_under_a_managed_directory(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        self.write_ignored_file(
            repository,
            ".project-agent-workflow/scripts/__pycache__/validate-copier-update.cpython-311.pyc",
            "__pycache__/",
            content="bytecode\n",
        )
        VALIDATOR.validate(repository)

    def test_allows_an_ignored_seeded_project_owned_file(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        # README.md is seeded project-owned content: after seeding the
        # project may ignore or drop it without failing the update.
        self.write_ignored_file(repository, "README.md", "README.md", content="local only\n")
        VALIDATOR.validate(repository)

    def test_model_like_instruction_lines_remain_project_owned(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        agent = repository / ".codex/agents/repo_explorer.toml"
        original = agent.read_text(encoding="utf-8").replace(
            'developer_instructions = """Preserve this instruction."""',
            'developer_instructions = """\nmodel = \\"instruction text\\"\n"""',
        )
        agent.write_text(original, encoding="utf-8")
        subprocess.run(["git", "add", str(agent.relative_to(repository))], cwd=repository, check=True)
        subprocess.run(["git", "commit", "-qm", "add model-like instruction"], cwd=repository, check=True)
        agent.write_text(
            original.replace('model = \\"instruction text\\"', 'model = \\"changed text\\"'),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, "agent profile"):
            VALIDATOR.validate(repository)


SPARK_FAST_WORKER = '''name = "fast_scoped_worker"
description = "Project fast worker."
model = "gpt-5.3-codex-spark"
model_reasoning_effort = "high"
sandbox_mode = "workspace-write"
developer_instructions = """Preserve this instruction."""
'''


class RetiredAgentModelTransitionTest(unittest.TestCase):
    make_repository = CopierOwnedContentValidationTest.make_repository

    def commit_profile(self, repository: Path, name: str, content: str) -> Path:
        agent = repository / ".codex/agents" / f"{name}.toml"
        agent.write_text(content, encoding="utf-8", newline="")
        subprocess.run(["git", "add", str(agent.relative_to(repository))], cwd=repository, check=True)
        subprocess.run(["git", "commit", "-qm", f"declare {name}"], cwd=repository, check=True)
        return agent

    def test_profile_task_replaces_only_the_retired_model_in_place(self) -> None:
        seeded = PROFILE_UPDATER.PROFILES["fast_scoped_worker"]
        self.assertEqual(
            PROFILE_UPDATER.render_profile(SPARK_FAST_WORKER, *seeded),
            SPARK_FAST_WORKER.replace("gpt-5.3-codex-spark", "gpt-5.6-terra"),
        )
        quoted = (
            'name = "fast_scoped_worker"\r\n'
            "  \"model\" = 'gpt-5.3-codex-spark'  # project comment\r\n"
            'model_reasoning_effort = "low"\r\n'
        )
        self.assertEqual(
            PROFILE_UPDATER.render_profile(quoted, *seeded),
            quoted.replace("'gpt-5.3-codex-spark'", "'gpt-5.6-terra'"),
        )
        # The absent effort beside the retired model becomes Terra's medium,
        # not this profile's own seeded effort.
        without_effort = 'name = "repo_explorer"\ndescription = "Reader."\nmodel = "gpt-5.3-codex-spark"\n'
        self.assertEqual(
            PROFILE_UPDATER.render_profile(
                without_effort, *PROFILE_UPDATER.PROFILES["repo_explorer"]
            ),
            'name = "repo_explorer"\ndescription = "Reader."\n'
            'model_reasoning_effort = "medium"\nmodel = "gpt-5.6-terra"\n',
        )
        for declared in ("gpt-5.3-codex-spark-preview", "GPT-5.3-Codex-Spark", "gpt-5.3-codex"):
            with self.subTest(declared=declared):
                kept = SPARK_FAST_WORKER.replace("gpt-5.3-codex-spark", declared)
                self.assertEqual(PROFILE_UPDATER.render_profile(kept, *seeded), kept)

    def test_profile_task_refuses_a_retired_model_it_cannot_replace_in_place(self) -> None:
        escaped = SPARK_FAST_WORKER.replace("gpt-5.3-codex-spark", "gpt-5.3-codex-spar\\u006b")
        with self.assertRaisesRegex(PROFILE_UPDATER.ProfileError, "cannot be replaced in place"):
            PROFILE_UPDATER.render_profile(escaped, *PROFILE_UPDATER.PROFILES["fast_scoped_worker"])

    def test_validator_admits_only_the_retired_model_replacement(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        agent = self.commit_profile(repository, "fast_scoped_worker", SPARK_FAST_WORKER)
        replaced = SPARK_FAST_WORKER.replace("gpt-5.3-codex-spark", "gpt-5.6-terra")
        agent.write_text(replaced, encoding="utf-8")
        VALIDATOR.validate(repository)
        for label, content, message in (
            ("other successor", SPARK_FAST_WORKER.replace("gpt-5.3-codex-spark", "gpt-5.6-luna"), "project-owned agent profile field"),
            ("reasoning rewritten", replaced.replace('"high"', '"medium"'), "project-owned agent profile field"),
            ("reasoning removed", replaced.replace('model_reasoning_effort = "high"\n', ""), "project-owned agent profile field"),
            ("instructions", replaced.replace("Preserve this instruction.", "Changed instruction."), "outside fixed model fields"),
            ("retired kept with rewritten comment", SPARK_FAST_WORKER.replace('model = "gpt-5.3-codex-spark"', 'model = "gpt-5.3-codex-spark"  # kept'), "field line"),
            ("successor with changed quoting", SPARK_FAST_WORKER.replace('"gpt-5.3-codex-spark"', "'gpt-5.6-terra'"), "field line"),
            ("successor with rewritten comment", SPARK_FAST_WORKER.replace('"gpt-5.3-codex-spark"', '"gpt-5.6-terra" # new'), "field line"),
            ("reasoning line reformatted", replaced.replace('model_reasoning_effort = "high"', 'model_reasoning_effort  =  "high"'), "field line"),
            ("fixed line moved", replaced.replace('model = "gpt-5.6-terra"\nmodel_reasoning_effort = "high"\n', 'model_reasoning_effort = "high"\nmodel = "gpt-5.6-terra"\n'), "outside fixed model fields"),
        ):
            with self.subTest(label=label):
                agent.write_text(content, encoding="utf-8")
                with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, message):
                    VALIDATOR.validate(repository)
        agent.write_text(SPARK_FAST_WORKER, encoding="utf-8")
        VALIDATOR.validate(repository)

        explorer = repository / ".codex/agents/repo_explorer.toml"
        explorer.write_text(
            explorer.read_text(encoding="utf-8").replace('"old-model"', '"gpt-5.6-terra"'),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, "project-owned agent profile field"):
            VALIDATOR.validate(repository)

        # An inserted default must take the updater's exact form.
        without_effort = SPARK_FAST_WORKER.replace('model_reasoning_effort = "high"\n', "")
        agent = self.commit_profile(repository, "fast_scoped_worker", without_effort)
        explorer.write_text(explorer.read_text(encoding="utf-8").replace('"gpt-5.6-terra"', '"old-model"'), encoding="utf-8")
        rendered = PROFILE_UPDATER.render_profile(
            without_effort, *PROFILE_UPDATER.PROFILES["fast_scoped_worker"]
        )
        agent.write_text(rendered, encoding="utf-8")
        VALIDATOR.validate(repository)
        agent.write_text(
            rendered.replace('model_reasoning_effort = "medium"', 'model_reasoning_effort = "medium" # added'),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, "unexpected form"):
            VALIDATOR.validate(repository)

    def test_validator_admits_only_medium_for_an_absent_effort_beside_the_retired_model(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        before = 'name = "repo_explorer"\ndescription = "Reader."\nmodel = "gpt-5.3-codex-spark"\n'
        agent = self.commit_profile(repository, "repo_explorer", before)
        agent.write_text(
            PROFILE_UPDATER.render_profile(before, *PROFILE_UPDATER.PROFILES["repo_explorer"]),
            encoding="utf-8",
        )
        VALIDATOR.validate(repository)
        agent.write_text(
            before.replace("gpt-5.3-codex-spark", "gpt-5.6-terra") + 'model_reasoning_effort = "low"\n',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, "unexpected default"):
            VALIDATOR.validate(repository)

    def test_updater_output_after_a_final_line_without_newline_passes_validation(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        before = 'name = "fast_scoped_worker"\nmodel = "gpt-5.3-codex-spark"\ndescription = "Final line."'
        agent = self.commit_profile(repository, "fast_scoped_worker", before)
        rendered = PROFILE_UPDATER.render_profile(
            before, *PROFILE_UPDATER.PROFILES["fast_scoped_worker"]
        )
        self.assertEqual(
            rendered,
            'name = "fast_scoped_worker"\nmodel = "gpt-5.6-terra"\n'
            'description = "Final line."\nmodel_reasoning_effort = "medium"\n',
        )
        agent.write_text(rendered, encoding="utf-8")
        VALIDATOR.validate(repository)
        # Without an inserted default the final line may not gain anything.
        agent.write_text(
            before.replace("gpt-5.3-codex-spark", "gpt-5.6-terra") + "\n", encoding="utf-8"
        )
        with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, "agent profile"):
            VALIDATOR.validate(repository)
        # The newline may only precede the inserted default, not an insertion
        # placed earlier in the file.
        agent.write_text(
            'name = "fast_scoped_worker"\nmodel_reasoning_effort = "medium"\n'
            'model = "gpt-5.6-terra"\ndescription = "Final line."\n',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(VALIDATOR.UpdateValidationError, "agent profile"):
            VALIDATOR.validate(repository)

    def test_profile_task_refusal_leaves_every_profile_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp)
            agents = destination / ".codex/agents"
            agents.mkdir(parents=True)
            for name in PROFILE_UPDATER.PROFILES:
                (agents / f"{name}.toml").write_text(f'name = "{name}"\n', encoding="utf-8")
            refused = SPARK_FAST_WORKER.replace("gpt-5.3-codex-spark", "gpt-5.3-codex-spar\\u006b")
            (agents / "fast_scoped_worker.toml").write_text(refused, encoding="utf-8")
            before = {path.name: path.read_bytes() for path in agents.iterdir()}
            with self.assertRaisesRegex(PROFILE_UPDATER.ProfileError, "fast_scoped_worker"):
                PROFILE_UPDATER.normalize_destination(destination)
            self.assertEqual({path.name: path.read_bytes() for path in agents.iterdir()}, before)


class CopierRepositoryContextValidationTest(unittest.TestCase):
    make_repository = CopierOwnedContentValidationTest.make_repository
    PLAIN_ABSENCE = (
        b"fatal: not a git repository (or any of the parent directories): .git\n"
    )
    BOUNDARY_ABSENCE = (
        b"fatal: not a git repository (or any parent up to mount point %s)\n"
        b"Stopping at filesystem boundary (GIT_DISCOVERY_ACROSS_FILESYSTEM not set).\n"
    )

    def setUp(self) -> None:
        self.processes = VALIDATOR._local_processes()
        self.environment = self.processes.local_environment()
        self.git = shutil.which("git", path=os.defpath)
        if self.git is None:
            raise RuntimeError("system Git is required for repository-context fixtures")

    def run_cli(self, repository: Path, *mode: str):
        return self.processes.capture(
            [sys.executable, "-I", "-S", "-B", str(VALIDATOR_PATH),
             "--destination", str(repository), *mode],
            cwd=repository,
            env=self.environment,
            timeout=5,
            description="private Copier validation fixture",
        )

    def test_copy_mode_is_explicit_and_exclusive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repository = Path(tmp)
            self.assertEqual(self.run_cli(repository).returncode, 1)
            copied = self.run_cli(repository, "--initial-copy")
            self.assertEqual(copied.returncode, 0, copied.stderr)
            self.assertEqual(self.run_cli(repository, "--before-update").returncode, 1)
            self.assertEqual(
                self.run_cli(repository, "--initial-copy", "--before-update").returncode, 2
            )

    def test_copy_refuses_worktree_bare_and_enclosing_repositories(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        ordinary = self.run_cli(repository)
        self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
        self.assertEqual(self.run_cli(repository, "--initial-copy").returncode, 1)
        nested = repository / "nested"
        nested.mkdir()
        for mode in ((), ("--initial-copy",)):
            with self.subTest(topology="enclosing", mode=mode):
                self.assertEqual(self.run_cli(nested, *mode).returncode, 1)
        with tempfile.TemporaryDirectory() as tmp:
            bare = Path(tmp)
            initialized = self.processes.capture(
                [self.git, "init", "--bare", "-q", str(bare)],
                cwd=bare, env=self.environment, timeout=5,
                description="private bare repository fixture",
            )
            self.assertEqual(initialized.returncode, 0, initialized.stderr)
            for mode in ((), ("--initial-copy",)):
                with self.subTest(topology="bare", mode=mode):
                    self.assertEqual(self.run_cli(bare, *mode).returncode, 1)

    def test_copy_does_not_ban_arbitrary_product_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repository = Path(tmp)
            (repository / "HEAD").write_text("product data, not a Git reference\n")
            (repository / "objects").mkdir()
            (repository / "refs").mkdir()
            result = self.run_cli(repository, "--initial-copy")
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_copy_refuses_reserved_markers_without_opening_them(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for kind in ("directory", "broken-link", "fifo"):
                with self.subTest(kind=kind):
                    repository = Path(tmp) / kind
                    repository.mkdir()
                    marker = repository / ".git"
                    if kind == "directory":
                        marker.mkdir()
                    elif kind == "broken-link":
                        marker.symlink_to("missing-metadata")
                    elif hasattr(os, "mkfifo"):
                        os.mkfifo(marker)
                    else:
                        continue
                    self.assertEqual(self.run_cli(repository, "--initial-copy").returncode, 1)

    def test_copy_checks_canonical_ancestors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            (parent / ".git").mkdir()
            repository = parent / "project"
            repository.mkdir()
            alias = parent / "alias"
            alias.symlink_to(repository, target_is_directory=True)
            self.assertEqual(self.run_cli(alias, "--initial-copy").returncode, 1)

    def test_copy_refuses_uncertain_marker_inspection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(Path, "lstat", side_effect=PermissionError("unavailable")):
                with self.assertRaises(VALIDATOR.UpdateValidationError):
                    VALIDATOR.validate(Path(tmp), initial_copy=True)

    def test_complete_absence_frames_reach_existing_guidance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repository = Path(tmp).resolve()
            bridge = repository / ".agents/skills/natural-japanese/SKILL.md"
            bridge.parent.mkdir(parents=True)
            bridge.write_text("fixture guidance\n")
            boundary = self.BOUNDARY_ABSENCE % os.fsencode(repository.parent)
            for diagnosis in (self.PLAIN_ABSENCE, boundary):
                with self.subTest(diagnosis=diagnosis):
                    result = subprocess.CompletedProcess([], 128, b"", diagnosis)
                    with mock.patch.object(VALIDATOR, "run_git", return_value=result):
                        self.assertTrue(VALIDATOR.validate(repository, initial_copy=True))

    def test_copy_refuses_incomplete_or_unknown_git_results(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repository = Path(tmp)
            plain = self.PLAIN_ABSENCE
            unrelated = self.BOUNDARY_ABSENCE % b"/unrelated-boundary"
            results = (
                subprocess.CompletedProcess([], 128, b"unexpected output", plain),
                subprocess.CompletedProcess([], 129, b"", plain),
                subprocess.CompletedProcess([], 128, b"", b"unknown failure\n"),
                subprocess.CompletedProcess([], 128, b"", plain + b"extra diagnostic\n"),
                subprocess.CompletedProcess([], 128, b"", unrelated),
            )
            for result in results:
                with self.subTest(result=result):
                    with mock.patch.object(VALIDATOR, "run_git", return_value=result):
                        with self.assertRaises(VALIDATOR.UpdateValidationError):
                            VALIDATOR.validate(repository, initial_copy=True)

    def test_later_git_disappearance_cannot_skip_ownership(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        inspect_git = VALIDATOR.inspect_git
        with tempfile.TemporaryDirectory() as detached:
            def inspect_then_detach(path: Path, **options) -> bool:
                established = inspect_git(path, **options)
                (path / ".git").rename(Path(detached) / "metadata")
                return established

            environment = self.environment | {"GIT_DISCOVERY_ACROSS_FILESYSTEM": "1"}
            with mock.patch.dict(os.environ, environment, clear=True):
                with mock.patch.object(VALIDATOR, "inspect_git", side_effect=inspect_then_detach):
                    with self.assertRaises(VALIDATOR.UpdateValidationError):
                        VALIDATOR.validate(repository)

    def test_before_update_keeps_clean_start_requirement(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        clean = self.run_cli(repository, "--before-update")
        self.assertEqual(clean.returncode, 0, clean.stderr)
        (repository / "AGENTS.md").write_text("uncommitted project policy\n")
        self.assertEqual(self.run_cli(repository, "--before-update").returncode, 1)

    def test_exact_root_preserves_legitimate_path_whitespace(self) -> None:
        temporary, repository = self.make_repository()
        self.addCleanup(temporary.cleanup)
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "project "
            cloned = self.processes.capture(
                [self.git, "clone", "--local", "--no-hardlinks", "-q",
                 str(repository), str(destination)],
                cwd=Path(tmp), env=self.environment, timeout=5,
                description="private whitespace-root fixture",
            )
            self.assertEqual(cloned.returncode, 0, cloned.stderr)
            result = self.run_cli(destination)
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
