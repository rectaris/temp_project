"""Plan validation-command tests."""

import ast
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from .support import PLANLIB, PLAN_COMMAND_MODULES, ROOT, load_module

DECISION_REUSE_CONTRACT = load_module(
    ROOT / "scripts/project_workflow/decision_reuse_contract.py",
    "shared_decision_reuse_contract_tests",
)


class PlanValidationCommandsTest(unittest.TestCase):
    def test_python_lint_admits_only_the_isolated_non_mutating_check(self) -> None:
        for index, path in enumerate(PLAN_COMMAND_MODULES):
            module = load_module(path, f"lint_commands_{index}")
            prefix = ".project-agent-workflow/" if index else ""
            script = f"{prefix}scripts/lint-python.py"
            command = f"python3 -I {script}"
            module.parse_validation_command(command)
            for suffix in (" --fix", " scripts/example.py", " --help", " --config other.toml"):
                with self.subTest(path=path, suffix=suffix):
                    with self.assertRaises(module.ValidationCommandError):
                        module.parse_validation_command(command + suffix)
            # A declared lint check that an inherited environment can redirect
            # would report success without linting, so the plain launch and the
            # other isolation spellings stay outside the allowlist.
            for rejected in (
                f"python3 {script}",
                f"python3 -E -s {script}",
                f"python3 -I -I {script}",
                f"python3 -I {prefix}scripts/lint-plan-docs.py",
            ):
                with self.subTest(path=path, rejected=rejected):
                    with self.assertRaises(module.ValidationCommandError):
                        module.parse_validation_command(rejected)

    ROOT_POLICY = ROOT / "scripts/check-root-agent-policy.py"
    GROUP_AUTHORITY = ROOT / "scripts/parallel-plan-state.py"

    @staticmethod
    def group_digest(value) -> str:
        data = value if isinstance(value, bytes) else str(value).encode("utf-8")
        return "sha256:" + hashlib.sha256(data).hexdigest()

    def build_group_fixture(self, directory: Path, *, statuses=("in_progress", "in_progress")):
        """Create a minimal repository with one valid two-member execution group."""

        (directory / "docs/plan/active").mkdir(parents=True)
        (directory / "docs/plan/execution-groups").mkdir(parents=True)
        (directory / "scripts").mkdir(parents=True)
        (directory / "scripts/parallel-plan-state.py").write_bytes(
            self.GROUP_AUTHORITY.read_bytes()
        )
        subprocess.run(["git", "init", "-q", "-b", "main", str(directory)], check=True)
        subprocess.run(["git", "-C", str(directory), "config", "user.name", "Test"], check=True)
        subprocess.run(
            ["git", "-C", str(directory), "config", "user.email", "test@example.invalid"],
            check=True,
        )
        members = []
        rows = []
        for index, (plan_id, slug, scope) in enumerate(
            (("284", "alpha", "src/alpha.py"), ("285", "beta", "src/beta.py"))
        ):
            relative = f"docs/plan/active/{plan_id}-{slug}.md"
            body = (
                f"# Plan {plan_id}\n\n"
                f"status: {statuses[index]}\n"
                "plan_purpose: implementation\n"
                f"primary_invariant: invariant {plan_id}\n"
                "execution_group: docs/plan/execution-groups/alpha-beta.json\n"
                f"write_scope:\n  - {scope}\n"
                "context_files:\n  - AGENTS.md\n"
                "\n## Tasks\n\n- [ ] implement\n"
            )
            (directory / relative).write_text(body, encoding="utf-8")
            members.append(
                {
                    "plan_id": plan_id,
                    "plan_path": relative,
                    "plan_digest": self.group_digest(body.encode("utf-8")),
                    "write_scope_digest": self.group_digest(
                        json.dumps([scope], sort_keys=True, separators=(",", ":"))
                    ),
                }
            )
            rows.append(f"{plan_id}\t{relative}\t{statuses[index]}")
        description = {
            "schema_version": 1,
            "group_id": "alpha-beta",
            "target_ref": "refs/heads/main",
            "declared_independence": "disjoint modules with no shared interface",
            "members": members,
        }
        (directory / "docs/plan/execution-groups/alpha-beta.json").write_text(
            json.dumps(description, indent=2) + "\n", encoding="utf-8"
        )
        (directory / "docs/plan/plan.md").write_text(
            "# Active Plan\n\nid\tpath\tstatus\n" + "\n".join(rows) + "\n",
            encoding="utf-8",
        )
        subprocess.run(["git", "-C", str(directory), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(directory), "commit", "-qm", "fixture"], check=True)
        return description

    def load_root_policy(self, directory: Path):
        module = load_module(self.ROOT_POLICY, f"root_policy_{directory.name}")
        module.ROOT = directory
        return module

    def rewrite_group(self, directory: Path, description) -> None:
        (directory / "docs/plan/execution-groups/alpha-beta.json").write_text(
            json.dumps(description, indent=2) + "\n", encoding="utf-8"
        )
        subprocess.run(["git", "-C", str(directory), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(directory), "commit", "-qm", "update"], check=True)

    def test_root_policy_stdlib_source_import_boundaries(self) -> None:
        cases = (
            ("stdlib", "from pathlib import Path\nfrom typing import Callable\n", True),
            (
                "other-stdlib-aliases",
                "from __future__ import annotations\nimport collections.abc as abc, os.path\n",
                True,
            ),
            ("project", "import project_workflow.plan_authoring\n", False),
            ("from-project", "from project_workflow import plan_authoring\n", False),
            ("relative", "from . import plan_authoring\n", False),
            ("relative-stdlib-name", "from .typing import Callable\n", False),
            ("mixed-aliases", "import os, project_workflow.plan_authoring as authoring\n", False),
            ("nested", "if False:\n    import project_workflow.plan_authoring\n", False),
            ("third-party", "import uninstalled_third_party\n", False),
        )
        leaves = (
            "scripts/project_workflow/copier_plan_alignment.py",
            "scripts/project_workflow/decision_reuse_contract.py",
            "scripts/project_workflow/mcp_scenarios.py",
            "template/.project-agent-workflow/scripts/observation_inputs.py",
        )
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            marker = directory / "target-executed"
            module = self.load_root_policy(directory)
            for relative in leaves:
                for name, imports, accepted in cases:
                    with self.subTest(source=relative, case=name):
                        for declared in leaves:
                            source = directory / declared
                            source.parent.mkdir(parents=True, exist_ok=True)
                            source.write_text("import os\n", encoding="utf-8")
                        source = directory / relative
                        source.write_text(
                            imports
                            + "from pathlib import Path\n"
                            + f"Path({str(marker)!r}).write_text('executed')\n",
                            encoding="utf-8",
                        )
                        with contextlib.redirect_stderr(io.StringIO()):
                            if accepted:
                                module.check_stdlib_source_module_imports()
                            else:
                                with self.assertRaises(SystemExit) as stopped:
                                    module.check_stdlib_source_module_imports()
                                self.assertEqual(stopped.exception.code, 1)
                        self.assertFalse(marker.exists(), "policy inspection executed its target")

    def test_root_policy_stdlib_source_import_read_failures(self) -> None:
        cases = (
            ("missing", None),
            ("directory", None),
            ("invalid-utf8", b"\xff"),
            ("invalid-syntax", b"import (\n"),
        )
        leaves = (
            "scripts/project_workflow/copier_plan_alignment.py",
            "scripts/project_workflow/decision_reuse_contract.py",
            "scripts/project_workflow/mcp_scenarios.py",
            "template/.project-agent-workflow/scripts/observation_inputs.py",
        )
        with tempfile.TemporaryDirectory() as raw:
            for index, relative in enumerate(leaves):
                for name, data in cases:
                    with self.subTest(source=relative, case=name):
                        directory = Path(raw) / str(index) / name
                        for declared in leaves:
                            source = directory / declared
                            source.parent.mkdir(parents=True, exist_ok=True)
                            source.write_text("import os\n", encoding="utf-8")
                        source = directory / relative
                        source.unlink()
                        if name == "directory":
                            source.mkdir()
                        elif data is not None:
                            source.write_bytes(data)
                        module = self.load_root_policy(directory)
                        with contextlib.redirect_stderr(io.StringIO()):
                            with self.assertRaises(SystemExit) as stopped:
                                module.check_stdlib_source_module_imports()
                        self.assertEqual(stopped.exception.code, 1)

    def test_root_policy_accepts_a_valid_execution_group(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "repo"
            directory.mkdir()
            self.build_group_fixture(directory)
            module = self.load_root_policy(directory)
            module.check_execution_groups()
            self.assertEqual(
                sorted(module.execution_group_members()),
                [
                    "docs/plan/active/284-alpha.md",
                    "docs/plan/active/285-beta.md",
                ],
            )

    def test_root_policy_rejects_a_manifest_group_reference_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "repo"
            directory.mkdir()
            description = self.build_group_fixture(directory)
            plan = directory / "docs/plan/active/284-alpha.md"
            text = plan.read_text(encoding="utf-8").replace(
                "execution_group: docs/plan/execution-groups/alpha-beta.json",
                "execution_group: docs/plan/execution-groups/absent.json",
            )
            plan.write_text(text, encoding="utf-8")
            description["members"][0]["plan_digest"] = self.group_digest(
                text.encode("utf-8")
            )
            self.rewrite_group(directory, description)
            module = self.load_root_policy(directory)
            with self.assertRaises(SystemExit):
                module.check_execution_groups()

    def test_root_policy_rejects_non_description_files_in_the_group_directory(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "repo"
            directory.mkdir()
            self.build_group_fixture(directory)
            (directory / "docs/plan/execution-groups/notes.md").write_text(
                "notes\n", encoding="utf-8"
            )
            module = self.load_root_policy(directory)
            with self.assertRaises(SystemExit):
                module.check_execution_groups()

    def test_root_policy_rejects_an_invalid_group_description(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "repo"
            directory.mkdir()
            description = self.build_group_fixture(directory)
            description["members"][1]["write_scope_digest"] = self.group_digest("wrong")
            self.rewrite_group(directory, description)
            module = self.load_root_policy(directory)
            with self.assertRaises(SystemExit):
                module.check_execution_groups()

    def test_multiple_runnable_rows_need_exact_group_membership(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "repo"
            directory.mkdir()
            self.build_group_fixture(directory)
            module = self.load_root_policy(directory)
            module.check_active_plans()

    def test_multiple_runnable_rows_stay_ambiguous_without_a_group(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "repo"
            directory.mkdir()
            self.build_group_fixture(directory)
            for path in (directory / "docs/plan/execution-groups").iterdir():
                path.unlink()
            for plan_id, slug in (("284", "alpha"), ("285", "beta")):
                plan = directory / f"docs/plan/active/{plan_id}-{slug}.md"
                plan.write_text(
                    plan.read_text(encoding="utf-8").replace(
                        "execution_group: docs/plan/execution-groups/alpha-beta.json\n",
                        "",
                    ),
                    encoding="utf-8",
                )
            subprocess.run(["git", "-C", str(directory), "add", "-A"], check=True)
            subprocess.run(
                ["git", "-C", str(directory), "commit", "-qm", "ungrouped"], check=True
            )
            module = self.load_root_policy(directory)
            with self.assertRaises(SystemExit):
                module.check_active_plans()

    def test_runnable_rows_must_cover_every_group_member(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw) / "repo"
            directory.mkdir()
            self.build_group_fixture(directory)
            index = directory / "docs/plan/plan.md"
            plan = directory / "docs/plan/active/290-solo.md"
            plan.write_text(
                "# Plan 290\n\nstatus: in_progress\n"
                "plan_purpose: implementation\n"
                "primary_invariant: invariant 290\n"
                "write_scope:\n  - src/solo.py\n"
                "context_files:\n  - AGENTS.md\n"
                "\n## Tasks\n\n- [ ] implement\n",
                encoding="utf-8",
            )
            index.write_text(
                index.read_text(encoding="utf-8")
                + "290\tdocs/plan/active/290-solo.md\tin_progress\n",
                encoding="utf-8",
            )
            module = self.load_root_policy(directory)
            with self.assertRaises(SystemExit):
                module.check_active_plans()

    def test_execution_group_is_a_recognized_manifest_scalar(self) -> None:
        root_policy = load_module(self.ROOT_POLICY, "root_policy_scalars")
        self.assertIn("execution_group", root_policy.ADMISSION_SCALAR_KEYS)
        planlib = load_module(PLANLIB, "planlib_group_scalar")
        self.assertIn("execution_group", planlib.SCALAR_KEYS)

    def test_root_semantic_test_commands_accept_only_fixed_invocations(self) -> None:
        module = load_module(ROOT / "scripts/plan_validation_commands.py", "root_semantic_commands")
        for script in ("tests/test-referent-contract.py", "tests/test-hooks.py"):
            command = f"python3 {script}"
            module.parse_validation_command(command)
            for suffix in (" --help", " extra", " ; true", " && true", " | cat"):
                with self.subTest(command=command + suffix):
                    with self.assertRaises(module.ValidationCommandError):
                        module.parse_validation_command(command + suffix)

    GENERATED_COMPILE_ADMITTED = (
        "src/build/lookup.py",
        "app/api/routes.py",
        "lib/pkg/helper.py",
        "packages/core/src/index.py",
        "scripts/tool.py",
        "tests/test_thing.py",
        ".project-agent-workflow/scripts/planlib.py",
        ".project-agent-workflow/skills/natural-japanese/scripts/check-japanese-prose.py",
    )
    GENERATED_COMPILE_REFUSED = (
        "/etc/passwd.py",
        "/src/build/lookup.py",
        "../outside.py",
        "src/../../outside.py",
        "src/build/lookup.txt",
        "src/build/lookup",
    )

    def test_generated_compile_admission_covers_any_contained_source_root(self) -> None:
        """A generated project keeps its sources wherever its own layout puts them."""

        module = load_module(PLAN_COMMAND_MODULES[1], "generated_compile_admission")
        for path in self.GENERATED_COMPILE_ADMITTED:
            with self.subTest(admitted=path):
                module.parse_validation_command(f"python3 -m py_compile {path}")
        module.parse_validation_command(
            "python3 -m py_compile src/build/lookup.py app/api/routes.py"
        )

    def test_generated_compile_admission_keeps_its_containment_refusals(self) -> None:
        """Widening the root set must not widen what a compile argument may be."""

        module = load_module(PLAN_COMMAND_MODULES[1], "generated_compile_containment")
        for path in self.GENERATED_COMPILE_REFUSED:
            with self.subTest(refused=path):
                with self.assertRaises(module.ValidationCommandError):
                    module.parse_validation_command(f"python3 -m py_compile {path}")
            with self.subTest(refused=path, position="second argument"):
                with self.assertRaises(module.ValidationCommandError):
                    module.parse_validation_command(
                        f"python3 -m py_compile src/build/lookup.py {path}"
                    )
        with self.assertRaises(module.ValidationCommandError):
            module.parse_validation_command("python3 -m py_compile")

    TIER_ZERO_SPECS = (
        "docs/agent/SPEC_PRESERVED_PLANS.md",
        "template/.project-agent-workflow/docs/agent/SPEC_PRESERVED_PLANS.md",
    )

    def build_tier_zero_fixture(self, directory: Path) -> None:
        """Copy the live tier policies so every mutation starts from real text."""

        for relative in self.TIER_ZERO_SPECS:
            target = directory / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / relative).read_bytes())

    def drop_tier_zero_text(self, directory: Path, marker: str, specs) -> None:
        """Remove one stated marker, leaving the surrounding policy in place."""

        for relative in specs:
            target = directory / relative
            text = target.read_text(encoding="utf-8")
            replaced, count = re.subn(re.escape(marker), "", text, flags=re.IGNORECASE)
            self.assertEqual(count, 1, f"{relative} must state {marker} exactly once")
            target.write_text(replaced, encoding="utf-8")

    def load_tier_zero_policy(self, directory: Path, name: str):
        module = load_module(self.ROOT_POLICY, name)
        module.ROOT = directory
        return module

    def test_root_policy_accepts_the_current_mirrored_tier_zero_policy(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            self.build_tier_zero_fixture(directory)
            module = self.load_tier_zero_policy(directory, "root_policy_tier_zero_ok")
            module.check_tier_zero_pair_policy()

    def test_root_policy_rejects_a_dropped_mirrored_tier_zero_statement(self) -> None:
        module = load_module(self.ROOT_POLICY, "root_policy_tier_zero_markers")
        markers = (*module.TIER_ZERO_PAIR_MARKERS, *module.TIER_ZERO_PAIR_EXCLUSION_MARKERS)
        self.assertTrue(module.TIER_ZERO_PAIR_EXCLUSION_MARKERS)
        for index, marker in enumerate(markers):
            with self.subTest(marker=marker):
                with tempfile.TemporaryDirectory() as raw:
                    directory = Path(raw)
                    self.build_tier_zero_fixture(directory)
                    self.drop_tier_zero_text(directory, marker, self.TIER_ZERO_SPECS)
                    mutated = self.load_tier_zero_policy(
                        directory, f"root_policy_tier_zero_drop_{index}"
                    )
                    report = io.StringIO()
                    with contextlib.redirect_stderr(report):
                        with self.assertRaises(SystemExit):
                            mutated.check_tier_zero_pair_policy()
                    self.assertIn(marker, report.getvalue())

    def test_root_policy_rejects_a_one_sided_mirrored_tier_zero_exclusion(self) -> None:
        module = load_module(self.ROOT_POLICY, "root_policy_tier_zero_sides")
        exclusion = module.TIER_ZERO_PAIR_EXCLUSION_MARKERS[0]
        for index, relative in enumerate(self.TIER_ZERO_SPECS):
            with self.subTest(spec=relative):
                with tempfile.TemporaryDirectory() as raw:
                    directory = Path(raw)
                    self.build_tier_zero_fixture(directory)
                    self.drop_tier_zero_text(directory, exclusion, (relative,))
                    mutated = self.load_tier_zero_policy(
                        directory, f"root_policy_tier_zero_side_{index}"
                    )
                    with self.assertRaises(SystemExit):
                        mutated.check_tier_zero_pair_policy()

    def test_root_policy_rejects_a_widened_tier_zero_base_condition(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            self.build_tier_zero_fixture(directory)
            for relative in self.TIER_ZERO_SPECS:
                target = directory / relative
                text = target.read_text(encoding="utf-8")
                replaced, count = re.subn(
                    r"- Tier 0: one file, reversible",
                    "- Tier 0: any number of files, reversible",
                    text,
                )
                self.assertEqual(count, 1)
                target.write_text(replaced, encoding="utf-8")
            module = self.load_tier_zero_policy(directory, "root_policy_tier_zero_base")
            with self.assertRaises(SystemExit):
                module.check_tier_zero_pair_policy()

    def replace_tier_zero_text(self, directory: Path, old: str, new: str, specs) -> None:
        """Rewrite one stated sentence without deleting any required marker."""

        for relative in specs:
            target = directory / relative
            text = target.read_text(encoding="utf-8")
            self.assertEqual(text.count(old), 1, f"{relative} must state {old} exactly once")
            target.write_text(text.replace(old, new), encoding="utf-8")

    def test_root_policy_rejects_an_inverted_or_widened_tier_zero_exception(self) -> None:
        mutations = {
            "inverted_exclusion": (
                "- Exclude a behavior change,",
                "- Tier 0 also covers a behavior change,",
            ),
            "qualified_condition": (
                "is not evidence.",
                "is not evidence that a heavier tier applies.",
            ),
            "qualified_escalation": (
                "or security requirement.",
                "or security requirement, unless the parent decides otherwise.",
            ),
            "appended_allowance": (
                "or security requirement.\n",
                "or security requirement.\n- Count any number of counterpart copies the same way.\n",
            ),
            "unreviewed_tier_zero_rule": (
                "- Do not route Tier 0 or Tier 1 work",
                "- Treat a same-topic multi-file change as Tier 0.\n"
                "- Do not route Tier 0 or Tier 1 work",
            ),
            "allowance_after_the_exception": (
                "- Never lower a recorded tier without explicit user authorization.",
                "- Never lower a recorded tier without explicit user authorization.\n"
                "- Count any number of counterpart copies the same way.",
            ),
            "qualifier_after_the_exception": (
                "- Never lower a recorded tier without explicit user authorization.",
                "- Never lower a recorded tier without explicit user authorization.\n"
                "- The mirrored-pair rules apply unless the parent decides otherwise.",
            ),
            "nullified_counterpart_evidence": (
                "- Never lower a recorded tier without explicit user authorization.",
                "- Never lower a recorded tier without explicit user authorization.\n"
                "- A parent statement that two files are counterparts satisfies the "
                "counterpart relation requirement.",
            ),
            "exclusions_downgraded_to_guidance": (
                "- Never lower a recorded tier without explicit user authorization.",
                "- Never lower a recorded tier without explicit user authorization.\n"
                "- The exclusions above are guidance only.",
            ),
            "paraphrased_widening": (
                "- Never lower a recorded tier without explicit user authorization.",
                "- Never lower a recorded tier without explicit user authorization.\n"
                "- The lowest tier also covers a mirrored set of any size.",
            ),
        }
        for name, (old, new) in mutations.items():
            with self.subTest(mutation=name):
                with tempfile.TemporaryDirectory() as raw:
                    directory = Path(raw)
                    self.build_tier_zero_fixture(directory)
                    self.replace_tier_zero_text(directory, old, new, self.TIER_ZERO_SPECS)
                    mutated = self.load_tier_zero_policy(
                        directory, f"root_policy_tier_zero_{name}"
                    )
                    with self.assertRaises(SystemExit):
                        mutated.check_tier_zero_pair_policy()

    def test_root_policy_rejects_a_tier_zero_rule_outside_the_tier_policy(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            self.build_tier_zero_fixture(directory)
            for relative in self.TIER_ZERO_SPECS:
                target = directory / relative
                target.write_text(
                    target.read_text(encoding="utf-8")
                    + "\n## Tier Notes\n\nTier 0 also covers any mirrored set of files.\n",
                    encoding="utf-8",
                )
            module = self.load_tier_zero_policy(directory, "root_policy_tier_zero_outside")
            with self.assertRaises(SystemExit):
                module.check_tier_zero_pair_policy()

    def test_root_policy_requires_exactly_one_implementation_tiers_section(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            self.build_tier_zero_fixture(directory)
            target = directory / self.TIER_ZERO_SPECS[0]
            target.write_text(
                target.read_text(encoding="utf-8") + "\n## Implementation Tiers\n\nduplicate\n",
                encoding="utf-8",
            )
            module = self.load_tier_zero_policy(directory, "root_policy_tier_zero_duplicate")
            with self.assertRaises(SystemExit):
                module.check_tier_zero_pair_policy()

    MIGRATION_POLICY = ".project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
    MIGRATION_RECORD = (
        ".project-agent-workflow-migration/validation-witness-provenance-v1.json"
    )

    @staticmethod
    def witness_digest(text: str) -> str:
        return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()

    @staticmethod
    def compact_digest(value: object) -> str:
        return "sha256:" + hashlib.sha256(
            json.dumps(
                value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        ).hexdigest()

    @classmethod
    def indented_json(cls, value: object) -> str:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"

    @classmethod
    def indented_digest(cls, value: object) -> str:
        return cls.witness_digest(cls.indented_json(value))

    def write_pre_schema_project(self, root: Path) -> str:
        """Build a pre-schema integration plan with its captured migration evidence."""

        plan_relative = "docs/plan/active/991-integration.md"
        contract_relative = "docs/plan/replanned/contracts/990-source.json"
        archive_relative = "docs/plan/replanned/2026/08/16-31/990-source.md"
        acceptance = "Preserve the pre-schema integration plan."
        archive_text = "status: replanned\n"
        validation = ["git diff --check"]
        plan_text = (
            "status: in_progress\n"
            f"replan_contract: {contract_relative}\n"
            "integration_gates:\n  - preserved predecessor is checked\n"
            "validation:\n  - git diff --check\n"
            f"acceptance:\n  - {acceptance}\n\n## Tasks\n"
        )

        def write(relative: str, text: str) -> None:
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")

        write(plan_relative, plan_text)
        write(archive_relative, archive_text)
        write(
            self.MIGRATION_POLICY,
            "validation-witness-migration-provenance-schema: 1\n",
        )
        contract_text = self.indented_json(
            {
                "archive_path": archive_relative,
                "contract_path": contract_relative,
                "schema_version": 1,
                "successors": [
                    {
                        "acceptance_digests": [self.witness_digest(acceptance)],
                        "content": plan_text,
                        "content_digest": self.witness_digest(plan_text),
                        "integration": True,
                        "path": plan_relative,
                    }
                ],
            }
        )
        write(contract_relative, contract_text)
        write(
            self.MIGRATION_RECORD,
            self.indented_json(
                {
                    "copier_answers": {
                        "path": ".copier-answers.yml",
                        "previous_template_ref": "v1.4.4",
                        "sha256": self.witness_digest("_commit: v1.4.4\n"),
                    },
                    "migration_version": "v1.4.5",
                    "operation": "validation_witness_migration_snapshot",
                    "plans": [
                        {
                            "acceptance": [
                                {
                                    "sha256": self.witness_digest(acceptance),
                                    "text": acceptance,
                                }
                            ],
                            "path": plan_relative,
                            "plan_sha256": self.witness_digest(plan_text),
                            "replan_contract": {
                                "path": contract_relative,
                                "schema_version": 1,
                                "sha256": self.witness_digest(contract_text),
                            },
                            "replanned_source": {
                                "path": archive_relative,
                                "sha256": self.witness_digest(archive_text),
                            },
                            "validation": validation,
                            "validation_sha256": self.indented_digest(validation),
                        }
                    ],
                    "pre_update_policy": {
                        "path": self.MIGRATION_POLICY,
                        "sha256": self.witness_digest("orchestration policy\n"),
                    },
                    "schema_version": 1,
                    "source_head": "0" * 40,
                }
            ),
        )
        return plan_text

    def test_planlib_parses_optional_focused_validation_without_requiring_it(self) -> None:
        module = load_module(PLANLIB, "focused_validation_planlib")
        self.assertNotIn("focused_validation", module.LEGACY_REQUIRED_FIELDS)
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.md"
            plan.write_text(
                "status: in_progress\nvalidation:\n  - git diff --check\n"
                "focused_validation:\n  - python3 -m pytest tests/focused.py\n\n## Tasks\n",
                encoding="utf-8",
            )
            values = module.parse_manifest(plan)
            self.assertEqual(values["validation"], ["git diff --check"])
            self.assertEqual(values["focused_validation"], ["python3 -m pytest tests/focused.py"])
            plan.write_text(
                "status: in_progress\nvalidation:\n  - git diff --check\n\n## Tasks\n",
                encoding="utf-8",
            )
            self.assertEqual(module.parse_manifest(plan)["focused_validation"], [])
            legacy = Path(tmp) / "legacy-checked.md"
            legacy.write_text(
                "status: checked\n"
                "task_type: planning_docs\n"
                "review_class: B\n"
                "human_design_required: no\n"
                "human_approval_status: not_required\n"
                "target_files:\n  - docs/plan/\n"
                "required_specs:\n  - docs/agent/SPEC_PRESERVED_PLANS.md\n"
                "validation:\n  - git diff --check\n"
                "acceptance:\n  - Preserve the legacy archive.\n"
                "expected_output: Historical record.\n"
                "checked_summary_ja: 旧形式の完了記録。\n\n## Tasks\n",
                encoding="utf-8",
            )
            values = module.require_manifest_fields(legacy, module.LEGACY_REQUIRED_FIELDS)
            self.assertEqual(values["focused_validation"], [])

    def admission_plan_text(self, **overrides: str) -> str:
        """Render one admitted numbered plan manifest with optional field overrides."""

        conditions = [
            "Refuse a numbered plan without bounded feasibility evidence.",
            "Bind every completion condition to one focused witness.",
        ]
        fields = {
            "plan_purpose": "plan_purpose: implementation\n",
            "feasibility_evidence": (
                "feasibility_evidence:\n"
                '  - {"kind":"existing_mechanism","evidence":"planlib already parses plan manifests."}\n'
            ),
            "completion_conditions": (
                "completion_conditions:\n" + "".join(f"  - {item}\n" for item in conditions)
            ),
            "completion_witness_map": (
                "completion_witness_map:\n"
                + "".join(
                    '  - {"condition_sha256":"%s","witness":"python3 tests/focused.py"}\n'
                    % self.witness_digest(item)
                    for item in conditions
                )
            ),
            "write_scope": "write_scope:\n  - scripts/tool.py\n",
            "focused_validation": "focused_validation:\n  - python3 tests/focused.py\n",
        }
        fields.update(overrides)
        return (
            "status: in_progress\n"
            + "".join(fields[key] for key in fields)
            + "validation:\n  - git diff --check\n\n## Tasks\n"
        )

    def test_planlib_admits_a_bounded_implementation_plan(self) -> None:
        module = load_module(PLANLIB, "admission_planlib")
        for field in (
            "plan_purpose",
            "feasibility_evidence",
            "completion_conditions",
            "completion_witness_map",
        ):
            self.assertIn(field, module.ADMISSION_FIELDS)
            self.assertNotIn(field, module.REQUIRED_FIELDS)
            self.assertNotIn(field, module.LEGACY_REQUIRED_FIELDS)
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.md"
            plan.write_text(self.admission_plan_text(), encoding="utf-8")
            values = module.parse_manifest(plan)
            self.assertTrue(module.has_admission_record(values))
            records = module.validate_admission_record(values)
            self.assertEqual([record["witness"] for record in records], [
                "python3 tests/focused.py", "python3 tests/focused.py"
            ])

    def test_planlib_rejects_every_admission_mutation(self) -> None:
        module = load_module(PLANLIB, "admission_mutation_planlib")
        conditions = [
            "Refuse a numbered plan without bounded feasibility evidence.",
            "Bind every completion condition to one focused witness.",
        ]
        mutations = {
            "unsupported purpose": {"plan_purpose": "plan_purpose: investigation\n"},
            "placeholder purpose": {"plan_purpose": "plan_purpose: TBD\n"},
            "unsupported evidence kind": {
                "feasibility_evidence": (
                    "feasibility_evidence:\n"
                    '  - {"kind":"future_plan","evidence":"A separate plan will prove this."}\n'
                )
            },
            "placeholder evidence": {
                "feasibility_evidence": (
                    'feasibility_evidence:\n  - {"kind":"existing_mechanism","evidence":"TBD"}\n'
                )
            },
            "missing evidence": {"feasibility_evidence": "feasibility_evidence:\n  - none\n"},
            "oversized evidence": {
                "feasibility_evidence": (
                    'feasibility_evidence:\n  - {"kind":"existing_mechanism","evidence":"%s"}\n'
                    % ("e" * 401)
                )
            },
            "placeholder condition": {
                "completion_conditions": "completion_conditions:\n  - TODO\n"
            },
            "reordered witness map": {
                "completion_witness_map": (
                    "completion_witness_map:\n"
                    + "".join(
                        '  - {"condition_sha256":"%s","witness":"python3 tests/focused.py"}\n'
                        % self.witness_digest(item)
                        for item in reversed(conditions)
                    )
                )
            },
            "missing witness coverage": {
                "completion_witness_map": (
                    'completion_witness_map:\n  - {"condition_sha256":"%s","witness":"python3 tests/focused.py"}\n'
                    % self.witness_digest(conditions[0])
                )
            },
            "authoritative witness": {
                "completion_witness_map": (
                    "completion_witness_map:\n"
                    + "".join(
                        '  - {"condition_sha256":"%s","witness":"git diff --check"}\n'
                        % self.witness_digest(item)
                        for item in conditions
                    )
                )
            },
            "plan lifecycle only scope": {
                "write_scope": "write_scope:\n  - docs/plan/active/900-record.md\n"
            },
            "placeholder scope": {"write_scope": "write_scope:\n  - TBD\n"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.md"
            for label, overrides in mutations.items():
                with self.subTest(mutation=label):
                    plan.write_text(self.admission_plan_text(**overrides), encoding="utf-8")
                    values = module.parse_manifest(plan)
                    with self.assertRaises(module.PlanError):
                        module.validate_admission_record(values)

    def light_plan_text(self, **overrides: str) -> str:
        """Render one light Tier 1 plan manifest on the reduced admission set."""

        fields = {
            "plan_purpose": "plan_purpose: implementation\n",
            "light_tier_1": "light_tier_1: true\n",
            "implementation_tier": "implementation_tier: 1\n",
            "primary_invariant": (
                "primary_invariant: The loader keeps rejecting malformed configuration.\n"
            ),
            "write_scope": "write_scope:\n  - scripts/tool.py\n",
            "focused_validation": "focused_validation:\n  - python3 tests/focused.py\n",
            "acceptance": "acceptance:\n  - The loader rejects the malformed value.\n",
        }
        fields.update(overrides)
        return (
            "status: in_progress\n"
            + "".join(fields[key] for key in fields)
            + "validation:\n  - git diff --check\n\n## Tasks\n"
        )

    def test_planlib_admits_a_light_tier_one_plan_on_the_reduced_set(self) -> None:
        module = load_module(PLANLIB, "light_admission_planlib")
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.md"
            plan.write_text(self.light_plan_text(), encoding="utf-8")
            values = module.parse_manifest(plan)
            self.assertTrue(module.has_admission_record(values))
            self.assertEqual(module.validate_admission_record(values), [])

    def test_planlib_rejects_light_admission_mutations(self) -> None:
        module = load_module(PLANLIB, "light_admission_mutation_planlib")
        mutations = {
            "tier two": {"implementation_tier": "implementation_tier: 2\n"},
            "missing invariant": {"primary_invariant": "primary_invariant:\n"},
            "placeholder invariant": {"primary_invariant": "primary_invariant: TBD\n"},
            "evidence present": {
                "feasibility_evidence": (
                    "feasibility_evidence:\n"
                    '  - {"kind":"existing_mechanism","evidence":"The loader already rejects it."}\n'
                )
            },
            "conditions present": {
                "completion_conditions": (
                    "completion_conditions:\n  - The loader rejects the malformed value.\n"
                )
            },
            "completion witness map present": {
                "completion_witness_map": (
                    'completion_witness_map:\n  - {"condition_sha256":"%s","witness":"python3 tests/focused.py"}\n'
                    % self.witness_digest("The loader rejects the malformed value.")
                )
            },
            "validation witness map present": {
                "validation_witness_map": (
                    'validation_witness_map:\n  - {"acceptance_sha256":"%s","stage":"focused","witness":"python3 tests/focused.py"}\n'
                    % self.witness_digest("The loader rejects the malformed value.")
                )
            },
            "validation witness schema present": {
                "validation_witness_schema": "validation_witness_schema: 1\n"
            },
            "integration gates": {
                "integration_gates": (
                    "integration_gates:\n  - Merge after the companion plan checks.\n"
                )
            },
            "zero acceptance items": {"acceptance": "acceptance:\n"},
            "two acceptance items": {
                "acceptance": (
                    "acceptance:\n"
                    "  - The loader rejects the malformed value.\n"
                    "  - A second acceptance item.\n"
                )
            },
            "missing focused validation": {"focused_validation": "focused_validation:\n"},
            "plan lifecycle only scope": {
                "write_scope": "write_scope:\n  - docs/plan/active/900-record.md\n"
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.md"
            for label, overrides in mutations.items():
                with self.subTest(mutation=label):
                    plan.write_text(self.light_plan_text(**overrides), encoding="utf-8")
                    values = module.parse_manifest(plan)
                    with self.assertRaises(module.PlanError):
                        module.validate_admission_record(values)

    def tier_one_plan_text(self, acceptance: list[str]) -> str:
        """Render one admitted Tier 1 plan carrying the given acceptance items."""

        body = "acceptance:\n" + "".join(f"  - {item}\n" for item in acceptance)
        return self.admission_plan_text(
            implementation_tier="implementation_tier: 1\n",
            acceptance=body if acceptance else "acceptance:\n",
        )

    def test_new_tier_one_admission_requires_exactly_one_acceptance_item(self) -> None:
        module = load_module(PLANLIB, "planlib_tier_one_admission")
        cases = {
            "zero items": [],
            "two items": [
                "Stop the indivisible work with its requirement intact.",
                "Refuse a fabricated acceptance partition.",
            ],
            "three items": [
                "Stop the indivisible work with its requirement intact.",
                "Refuse a fabricated acceptance partition.",
                "Preserve the stopped execution evidence.",
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.md"

            plan.write_text(
                self.tier_one_plan_text(["Stop the indivisible work with its requirement intact."]),
                encoding="utf-8",
            )
            values = module.parse_manifest(plan)
            self.assertEqual(module.manifest_scalar(values, "implementation_tier"), "1")
            module.validate_admission_record(values)

            for label, acceptance in cases.items():
                with self.subTest(case=label):
                    plan.write_text(self.tier_one_plan_text(acceptance), encoding="utf-8")
                    values = module.parse_manifest(plan)
                    with self.assertRaises(module.PlanError) as raised:
                        module.validate_admission_record(values)
                    self.assertIn("exactly one acceptance item", str(raised.exception))

            # A Tier 2 plan keeps several acceptance items.
            plan.write_text(
                self.admission_plan_text(
                    implementation_tier="implementation_tier: 2\n",
                    acceptance="acceptance:\n"
                    + "".join(f"  - {item}\n" for item in cases["two items"]),
                ),
                encoding="utf-8",
            )
            module.validate_admission_record(module.parse_manifest(plan))

    def test_root_admission_applies_the_same_tier_one_acceptance_count(self) -> None:
        module = load_module(self.ROOT_POLICY, "root_policy_tier_one_admission")
        self.assertIn("implementation_tier", module.ADMISSION_SCALAR_KEYS)
        self.assertIn("acceptance", module.ADMISSION_LIST_KEYS)

        single = ["Stop the indivisible work with its requirement intact."]
        values = module.parse_plan_manifest(self.tier_one_plan_text(single))
        self.assertEqual(values["acceptance"], single)
        module.check_plan_admission("docs/plan/active/900-tier-one.md", values)

        for acceptance in ([], single + ["Refuse a fabricated acceptance partition."]):
            with self.subTest(items=len(acceptance)):
                values = module.parse_plan_manifest(self.tier_one_plan_text(acceptance))
                with self.assertRaises(SystemExit):
                    module.check_plan_admission("docs/plan/active/900-tier-one.md", values)

    def test_historical_tier_one_plans_stay_readable_without_an_admission_record(self) -> None:
        module = load_module(PLANLIB, "planlib_tier_one_historical")
        with tempfile.TemporaryDirectory() as tmp:
            legacy = Path(tmp) / "legacy.md"
            legacy.write_text(
                "status: checked\nimplementation_tier: 1\n"
                "write_scope:\n  - scripts/tool.py\n"
                "validation:\n  - git diff --check\n"
                "acceptance:\n"
                "  - Preserve the first pre-policy requirement.\n"
                "  - Preserve the second pre-policy requirement.\n\n## Tasks\n",
                encoding="utf-8",
            )
            values = module.parse_manifest(legacy)
            self.assertFalse(module.has_admission_record(values))
            self.assertEqual(len(values["acceptance"]), 2)

    def test_owner_return_conditions_refuse_ambiguous_sources(self) -> None:
        original = (
            ROOT / "template/.project-agent-workflow/docs/agent/SPEC_PRESERVED_PLANS.md"
        ).read_text(encoding="utf-8")
        start = "<!-- owner-return-conditions:start -->"
        end = "<!-- owner-return-conditions:end -->"
        prefix, remainder = original.split(start, 1)
        definition, suffix = remainder.split(end, 1)
        block = start + definition + end
        environment = dict(os.environ)
        environment.pop("PYTHONDONTWRITEBYTECODE", None)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = self.build_generated_index_fixture(root, self.ACTIVE_INDEX_POPULATED)
            relative = ".project-agent-workflow/docs/agent/SPEC_PRESERVED_PLANS.md"
            source = root / relative
            source.parent.mkdir(parents=True)
            source.write_text(original, encoding="utf-8")

            def project() -> subprocess.CompletedProcess:
                return subprocess.run(
                    [
                        sys.executable, str(scripts / "lint-plan-docs.py"),
                        "--print-owner-boundaries", relative,
                        "--remove-active", "281",
                    ],
                    cwd=root, env=environment, capture_output=True, text=True,
                )

            before = self.snapshot_fixture(root)
            accepted = project()
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            projection = json.loads(accepted.stdout)
            self.assertEqual(projection["source"], relative)
            self.assertEqual(
                projection["source_digest"],
                "sha256:" + hashlib.sha256(original.encode("utf-8")).hexdigest(),
            )
            self.assertEqual(self.snapshot_fixture(root), before)
            conditions = projection["conditions"]
            first = conditions[0]

            def with_definitions(text: str) -> str:
                return prefix + start + "\n```json\n" + text + "\n```\n" + end + suffix

            duplicate_field = (
                '[{"id":"shadow","id":' + json.dumps(first["id"])
                + ',"condition":' + json.dumps(first["condition"]) + "}]"
            )
            extra_field = [dict(first, authorized=True)]
            cases = {
                "missing_block": prefix + suffix,
                "two_blocks": original + "\n" + block + "\n",
                "two_sections": original + "\n### Owner-approved development boundaries\n",
                "closed_heading": original + "\n### Owner-approved development boundaries ###\n",
                "trailing_heading": original + "\n### Owner-approved development boundaries  \n",
                "indented_heading": original + "\n   ### Owner-approved development boundaries\n",
                "fenced_policy": "~~~~markdown\n" + original + "\n~~~~\n",
                "nested_fenced_block": original.replace(block, "~~~~markdown\n" + block + "\n~~~~"),
                "unfinished_fence": original + "\n~~~~markdown\n",
                "commented_policy": "<!--\n" + original + "\n-->\n",
                "html_policy": "<div>\n" + original + "\n</div>\n",
                "setext_duplicate": original + "\nOwner-approved development boundaries\n-----\n",
                "duplicate_identifier": with_definitions(json.dumps(conditions + [first])),
                "duplicate_field": with_definitions(duplicate_field),
                "extra_authority_field": with_definitions(json.dumps(extra_field)),
                "malformed_json": with_definitions("["),
            }
            for case, text in cases.items():
                with self.subTest(case=case):
                    source.write_text(text, encoding="utf-8")
                    before = self.snapshot_fixture(root)
                    refused = project()
                    self.assertNotEqual(refused.returncode, 0)
                    self.assertEqual(refused.stdout, "")
                    self.assertEqual(self.snapshot_fixture(root), before)

    def test_owner_return_reference_requires_operative_section(self) -> None:
        source = "docs/agent/SPEC_PRESERVED_PLANS.md"
        heading = "Accepted Decision Reuse"
        instruction = f"Use `{source}` section `Owner-approved development boundaries`."
        document = f"# Guide\n\n## {heading}\n\n{instruction}\n\n## Other\n\nOther prose.\n"
        for text in (
            document,
            "```text\nAn unrelated example.\n```\n\n" + document,
            document.replace("## " + heading, "## " + heading + " ### "),
        ):
            self.assertTrue(DECISION_REUSE_CONTRACT.owner_return_reference_present(text, heading, source))
        cases = {
            "fenced_document": "```markdown\n" + document + "\n```\n",
            "unclosed_fence": "```markdown\n" + document,
            "commented_document": "<!--\n" + document + "\n-->\n",
            "fenced_instruction": document.replace(instruction, "```text\n" + instruction + "\n```"),
            "commented_instruction": document.replace(instruction, "<!-- " + instruction + " -->"),
            "negated_instruction": document.replace(instruction, "Do not " + instruction),
            "indented_code": document.replace(instruction, "    " + instruction),
            "list_carried_heading": f"- Container\n\n  ## {heading}\n\n{instruction}\n",
            "indented_heading": document.replace("## " + heading, "   ## " + heading),
            "other_section": f"## Other\n\n{instruction}\n\n## {heading}\n\nNo route.\n",
            "setext_other_section": f"## {heading}\n\nOriginal.\n\nOther\n-----\n\n{instruction}\n",
            "duplicate_section": document + "\n## " + heading + " ###\n",
            "inline_code_across_lines": document.replace(instruction, "``\n" + instruction + "\n``"),
            "lazy_quote": document.replace(instruction, "> Do not follow this example:\n" + instruction),
            "lazy_list": document.replace(instruction, "- Example only:\n" + instruction),
            "other_subsection": document.replace(instruction, "### Example only\n\n" + instruction),
            "indented_other_section": document.replace(instruction, "   ## Other\n\n" + instruction),
            "indented_other_subsection": document.replace(instruction, "   ### Example only\n\n" + instruction),
        }
        for case, text in cases.items():
            with self.subTest(case=case):
                self.assertFalse(DECISION_REUSE_CONTRACT.owner_return_reference_present(text, heading, source))

    def test_workflow_alignment_refuses_equivalent_duplicate_headings(self) -> None:
        checker = load_module(ROOT / "scripts/check-copier-template.py", "owner_boundary_alignment")
        heading = "Owner-approved development boundaries"
        original = f"### {heading}\n\nThe selected body.\n\n### Next\n\nOther body.\n"
        self.assertEqual(
            checker.plan_workflow_section(original, heading, "fixture"),
            "\nThe selected body.\n\n",
        )
        for variant in (f"### {heading} ###", f"### {heading}  ", f"   ### {heading}"):
            with self.subTest(variant=variant), self.assertRaises(SystemExit):
                checker.plan_workflow_section(original + "\n" + variant + "\n", heading, "fixture")
        fenced_prefix = f"### {heading}\n\nShared.\n\n~~~~markdown\n### Not a boundary\n~~~~\n\n"
        left = checker.plan_workflow_section(fenced_prefix + "Root condition.\n", heading, "left")
        right = checker.plan_workflow_section(fenced_prefix + "Different condition.\n", heading, "right")
        self.assertNotEqual(left, right)
        for opaque in ("~~~~markdown\n" + original + "\n~~~~\n", "<!--\n" + original + "\n-->\n"):
            with self.assertRaises(SystemExit):
                checker.plan_workflow_section(opaque, heading, "opaque")
        with self.assertRaises(SystemExit):
            checker.plan_workflow_section(
                original + "\n" + heading + "\n-----\n", heading, "setext"
            )

    def test_lint_keeps_pre_policy_plans_readable_and_checks_admission_on_demand(self) -> None:
        lint = ROOT / "template/.project-agent-workflow/scripts/lint-plan-docs.py"
        with tempfile.TemporaryDirectory() as tmp:
            legacy = Path(tmp) / "legacy.md"
            legacy.write_text(
                "status: backlog\nwrite_scope:\n  - scripts/tool.py\n"
                "validation:\n  - git diff --check\n"
                "acceptance:\n  - Preserve the pre-policy backlog plan.\n\n## Tasks\n",
                encoding="utf-8",
            )
            refused = subprocess.run(
                [sys.executable, str(lint), "--check-admission", str(legacy)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("plan_purpose", refused.stdout + refused.stderr)
            admitted = Path(tmp) / "admitted.md"
            admitted.write_text(self.admission_plan_text(), encoding="utf-8")
            accepted = subprocess.run(
                [sys.executable, str(lint), "--check-admission", str(admitted)],
                capture_output=True, text=True,
            )
            self.assertEqual(accepted.returncode, 0, accepted.stdout + accepted.stderr)

    def test_planlib_parses_optional_validation_authority_scope(self) -> None:
        module = load_module(PLANLIB, "validation_authority_planlib")
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.md"
            plan.write_text(
                "validation_authority_scope:\n  - tools/\n\n## Tasks\n",
                encoding="utf-8",
            )
            self.assertEqual(module.parse_manifest(plan)["validation_authority_scope"], ["tools/"])

    def test_validation_witness_map_binds_acceptance_to_earliest_declared_stage(self) -> None:
        module = load_module(PLANLIB, "validation_witness_planlib")
        acceptance = "Preserve the bounded behavior."
        digest = self.witness_digest(acceptance)
        values = {
            "status": "in_progress",
            "validation_witness_schema": "1",
            "integration_gates": ["the integration predecessor is checked"],
            "acceptance": [acceptance],
            "focused_validation": ["python3 -m pytest tests/focused.py"],
            "validation": [
                "python3 -m pytest tests/focused.py",
                "git diff --check",
            ],
            "validation_witness_map": [
                json.dumps(
                    {
                        "acceptance_sha256": digest,
                        "stage": "focused",
                        "witness": "python3 -m pytest tests/focused.py",
                    },
                    separators=(",", ":"),
                )
            ],
        }
        records = module.validate_validation_witness_map(values)
        self.assertEqual(records[0]["acceptance_sha256"], digest)

        values["validation_witness_map"] = [
            json.dumps(
                {
                    "acceptance_sha256": digest,
                    "stage": "authoritative",
                    "witness": "git diff --check",
                    "authoritative_only_reason": "requires the complete integrated candidate",
                },
                separators=(",", ":"),
            )
        ]
        self.assertEqual(
            module.validate_validation_witness_map(values)[0]["stage"],
            "authoritative",
        )

    def test_validation_witness_map_rejects_missing_coverage_and_late_witnesses(self) -> None:
        module = load_module(PLANLIB, "invalid_validation_witness_planlib")
        acceptance = "Preserve the bounded behavior."
        digest = self.witness_digest(acceptance)
        base = {
            "status": "in_progress",
            "validation_witness_schema": "1",
            "integration_gates": ["the integration predecessor is checked"],
            "acceptance": [acceptance],
            "focused_validation": ["python3 -m pytest tests/focused.py"],
            "validation": ["python3 -m pytest tests/focused.py"],
            "validation_witness_map": [],
        }
        invalid_maps = (
            [],
            ["not-json"],
            [
                json.dumps(
                    {
                        "acceptance_sha256": "sha256:" + "0" * 64,
                        "stage": "focused",
                        "witness": "python3 -m pytest tests/focused.py",
                    }
                )
            ],
            [
                json.dumps(
                    {
                        "acceptance_sha256": digest,
                        "stage": "authoritative",
                        "witness": "python3 -m pytest tests/focused.py",
                        "authoritative_only_reason": "complete suite only",
                    }
                )
            ],
            [
                json.dumps(
                    {
                        "acceptance_sha256": digest,
                        "stage": "authoritative",
                        "witness": "git diff --check",
                    }
                )
            ],
        )
        for witness_map in invalid_maps:
            with self.subTest(witness_map=witness_map):
                values = {**base, "validation_witness_map": witness_map}
                with self.assertRaises(module.PlanError):
                    module.validate_validation_witness_map(values)

    def test_plan_command_check_rejects_open_integration_plan_without_witness_map(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = root / "docs/plan/active/991-integration.md"
            plan.parent.mkdir(parents=True)
            plan.write_text(
                "status: in_progress\n"
                "validation_witness_schema: 1\n"
                "integration_gates:\n  - predecessor is checked\n"
                "validation:\n  - git diff --check\n"
                "acceptance:\n  - Preserve the integration.\n\n## Tasks\n",
                encoding="utf-8",
            )
            for index, module_path in enumerate(PLAN_COMMAND_MODULES):
                with self.subTest(module=module_path):
                    command_module = load_module(module_path, f"missing_witness_commands_{index}")
                    with self.assertRaises(command_module.ValidationCommandError):
                        command_module.check_plan(plan)

            legacy_text = self.write_pre_schema_project(root)
            for index, module_path in enumerate(PLAN_COMMAND_MODULES):
                with self.subTest(legacy_module=module_path):
                    command_module = load_module(module_path, f"legacy_witness_commands_{index}")
                    command_module.check_plan(plan)

            plan.write_text(legacy_text.replace("Preserve", "Alter"), encoding="utf-8")
            for index, module_path in enumerate(PLAN_COMMAND_MODULES):
                with self.subTest(mutated_legacy_module=module_path):
                    command_module = load_module(module_path, f"mutated_legacy_commands_{index}")
                    with self.assertRaises(command_module.ValidationCommandError):
                        command_module.check_plan(plan)

    def test_pre_schema_exception_requires_the_captured_migration_boundary(self) -> None:
        module = load_module(PLANLIB, "migration_bound_witness_planlib")
        record_relative = self.MIGRATION_RECORD
        policy_relative = self.MIGRATION_POLICY

        def mutate_captured_plan(root: Path, changes: dict[str, object]) -> None:
            record_path = root / record_relative
            record = json.loads(record_path.read_text(encoding="utf-8"))
            record["plans"][0].update(changes)
            record_path.write_text(
                json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )

        def remove_record(root: Path) -> None:
            (root / record_relative).unlink()

        def clear_boundary_marker(root: Path) -> None:
            (root / policy_relative).write_text("orchestration policy\n", encoding="utf-8")

        def drop_schema_version(root: Path) -> None:
            record_path = root / record_relative
            record = json.loads(record_path.read_text(encoding="utf-8"))
            record["schema_version"] = 2
            record_path.write_text(
                json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )

        def link_record(root: Path) -> None:
            record_path = root / record_relative
            moved = root / "captured-provenance.json"
            record_path.rename(moved)
            record_path.symlink_to(moved)

        def link_record_parent(root: Path) -> None:
            parent = (root / record_relative).parent
            moved = root / "captured-migration"
            parent.rename(moved)
            parent.symlink_to(moved, target_is_directory=True)

        breakers = (
            ("missing record", remove_record),
            ("uncrossed boundary", clear_boundary_marker),
            ("unsupported schema", drop_schema_version),
            ("symlinked record", link_record),
            ("symlinked record parent", link_record_parent),
            ("foreign plan digest", lambda root: mutate_captured_plan(
                root, {"plan_sha256": "sha256:" + "0" * 64}
            )),
            ("weakened validation", lambda root: mutate_captured_plan(
                root, {"validation": ["git diff --cached --check"]}
            )),
            ("foreign captured path", lambda root: mutate_captured_plan(
                root, {"path": "docs/plan/active/992-integration.md"}
            )),
        )
        for label, breaker in breakers:
            with self.subTest(breaker=label):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self.write_pre_schema_project(root)
                    plan = root / "docs/plan/active/991-integration.md"
                    values = module.parse_manifest(plan)
                    module.validate_validation_witness_map(values, plan_path=plan)
                    breaker(root)
                    with self.assertRaises(module.PlanError):
                        module.validate_validation_witness_map(values, plan_path=plan)

        with self.subTest(breaker="unresolvable context path"):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.write_pre_schema_project(root)
                plan = root / "docs/plan/active/991-integration.md"
                values = module.parse_manifest(plan)
                module.validate_validation_witness_map(values, plan_path=plan)
                with self.assertRaises(module.PlanError):
                    module.validate_validation_witness_map(
                        dict(values, context_files=["docs/agent/DOES_NOT_EXIST.md"]),
                        plan_path=plan,
                    )

    def test_witness_map_requires_the_published_companion_validation_authority(self) -> None:
        module = load_module(PLANLIB, "companion_baseline_witness_planlib")
        acceptance = "Preserve the contracted validation authority."
        contract_relative = "docs/plan/replanned/contracts/990-source.json"
        baseline_relative = "docs/plan/replanned/baselines/live-validation-successors-v1.json"
        plan_relative = "docs/plan/active/991-integration.md"
        validation = ["python3 -m pytest tests/focused.py", "git diff --check"]
        record = {
            "acceptance_sha256": self.witness_digest(acceptance),
            "stage": "focused",
            "witness": "python3 -m pytest tests/focused.py",
        }
        values = {
            "status": "in_progress",
            "validation_witness_schema": "1",
            "replan_contract": contract_relative,
            "integration_gates": ["the integration predecessor is checked"],
            "acceptance": [acceptance],
            "focused_validation": ["python3 -m pytest tests/focused.py"],
            "validation": validation,
            "validation_witness_map": [json.dumps(record, separators=(",", ":"))],
        }
        successor = {
            "acceptance_digests": [self.witness_digest(acceptance)],
            "authoritative_validation": validation,
            "authoritative_validation_digest": self.compact_digest(validation),
            "path": plan_relative,
            "validation_witness_map_digest": self.compact_digest([record]),
            "validation_witness_schema": 1,
        }

        def self_projecting_successor(schema: int, **changes: object) -> dict[str, object]:
            content = "status: in_progress\n"
            projected = {
                "authoritative_validation": validation,
                "authoritative_validation_digest": self.compact_digest(validation),
                "content": content,
                "content_digest": self.witness_digest(content),
                "id": "991",
                "path": plan_relative,
                "validation_witness_map_digest": self.compact_digest([record]),
                "validation_witness_schema": 1,
            }
            if schema == 2:
                projected["acceptance_digests"] = [self.witness_digest(acceptance)]
                projected["integration"] = {}
            else:
                projected["acceptance_mappings"] = [
                    {
                        "acceptance_digests": [self.witness_digest(acceptance)],
                        "source_id": "990",
                    }
                ]
                projected["integration_source_ids"] = ["990"]
            projected.update(changes)
            return projected

        def self_projecting_contract(schema: int, **changes: object) -> dict[str, object]:
            shared = {
                "contract_path": contract_relative,
                "created_at": "2026-08-27T23:49:22.747941+00:00",
                "dirty_product_paths": [],
                "schema_version": schema,
                "successors": [self_projecting_successor(schema)],
            }
            if schema == 2:
                shared.update(
                    {
                        "archive_path": "docs/plan/replanned/2026/08/16-31/990-source.md",
                        "reason_codes": ["scope_drift"],
                        "source": {"id": "990"},
                    }
                )
            else:
                shared.update(
                    {
                        "prerequisite_plans": [],
                        "rebind_record_digests": [],
                        "source_head": "0" * 40,
                        "sources": [{"id": "990"}],
                    }
                )
            shared.update(changes)
            return shared

        def prepare(root: Path, contract_schema: int = 1) -> Path:
            plan = root / plan_relative
            plan.parent.mkdir(parents=True, exist_ok=True)
            plan.write_text("status: in_progress\n", encoding="utf-8")
            contract = root / contract_relative
            contract.parent.mkdir(parents=True, exist_ok=True)
            body = (
                self_projecting_contract(contract_schema)
                if contract_schema in (2, 3)
                else {
                    "contract_path": contract_relative,
                    "schema_version": contract_schema,
                    "successors": [{"path": plan_relative}],
                }
            )
            contract.write_text(self.indented_json(body), encoding="utf-8")
            return plan

        def contract_digest(root: Path) -> str:
            return self.witness_digest(
                (root / contract_relative).read_text(encoding="utf-8")
            )

        def write_baseline(root: Path, records: list[dict[str, object]]) -> None:
            target = root / baseline_relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                self.indented_json({"schema_version": 1, "records": records}),
                encoding="utf-8",
            )

        def publish(root: Path, **changes: object) -> None:
            write_baseline(
                root,
                [
                    {
                        "contract_digest": contract_digest(root),
                        "contract_path": contract_relative,
                        "successors": [successor],
                        **changes,
                    }
                ],
            )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = prepare(root)
            publish(root)
            self.assertEqual(
                module.validate_validation_witness_map(values, plan_path=plan)[0]["stage"],
                "focused",
            )

        weakened = dict(values, validation=["git diff --check"], focused_validation=[])
        weakened["validation_witness_map"] = [
            json.dumps(
                {
                    "acceptance_sha256": self.witness_digest(acceptance),
                    "stage": "authoritative",
                    "witness": "git diff --check",
                    "authoritative_only_reason": "requires the complete integrated candidate",
                },
                separators=(",", ":"),
            )
        ]
        unbound = {key: item for key, item in values.items() if key != "replan_contract"}

        def keep_baseline(root: Path) -> None:
            publish(root)

        def delete_baseline(root: Path) -> None:
            publish(root)
            (root / baseline_relative).unlink()

        def dangle_baseline(root: Path) -> None:
            target = root / baseline_relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(root / "never-published.json")

        def rename_owning_contract(root: Path) -> None:
            publish(root, contract_path="docs/plan/replanned/contracts/900-other.json")

        def empty_records(root: Path) -> None:
            write_baseline(root, [])

        def duplicate_contract(root: Path) -> None:
            write_baseline(
                root,
                [
                    {
                        "contract_digest": contract_digest(root),
                        "contract_path": contract_relative,
                        "successors": [successor],
                    }
                ]
                * 2,
            )

        def drop_successor(root: Path) -> None:
            publish(root, successors=[])

        def remap_witness(root: Path) -> None:
            write_baseline(
                root,
                [
                    {
                        "contract_digest": contract_digest(root),
                        "contract_path": contract_relative,
                        "successors": [
                            dict(successor, validation_witness_map_digest="sha256:" + "0" * 64)
                        ],
                    }
                ],
            )

        def drift_contract(root: Path) -> None:
            publish(root)
            (root / contract_relative).write_text("{}\n", encoding="utf-8")

        def malform_record(root: Path) -> None:
            write_baseline(root, ["not-a-record"])

        def strip_successor_list(root: Path) -> None:
            write_baseline(
                root,
                [
                    {
                        "contract_digest": contract_digest(root),
                        "contract_path": contract_relative,
                    }
                ],
            )

        def duplicate_plan_ownership(root: Path) -> None:
            write_baseline(
                root,
                [
                    {
                        "contract_digest": contract_digest(root),
                        "contract_path": contract_relative,
                        "successors": [successor],
                    },
                    {
                        "contract_digest": "sha256:" + "0" * 64,
                        "contract_path": "docs/plan/replanned/contracts/900-other.json",
                        "successors": [successor],
                    },
                ],
            )

        def delete_baseline_keeping_schema_one_lineage(root: Path) -> None:
            surviving = root / "docs/plan/replanned/contracts/900-published.json"
            surviving.parent.mkdir(parents=True, exist_ok=True)
            surviving.write_text(
                self.indented_json({"contract_path": str(surviving), "schema_version": 1}),
                encoding="utf-8",
            )

        rejected = (
            ("weakened authority", weakened, keep_baseline),
            ("deleted baseline", values, delete_baseline),
            ("dangling baseline", values, dangle_baseline),
            ("renamed owning contract", values, rename_owning_contract),
            ("emptied records", values, empty_records),
            ("duplicated contract", values, duplicate_contract),
            ("dropped successor", values, drop_successor),
            ("remapped witness", values, remap_witness),
            ("drifted contract bytes", values, drift_contract),
            ("dropped contract lineage", unbound, keep_baseline),
            ("malformed baseline record", values, malform_record),
            ("stripped successor list", values, strip_successor_list),
            ("duplicate plan ownership", values, duplicate_plan_ownership),
            (
                "deleted baseline under surviving schema-1 lineage",
                unbound,
                delete_baseline_keeping_schema_one_lineage,
            ),
        )
        for label, candidate, publisher in rejected:
            with self.subTest(rejected=label):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    plan = prepare(root)
                    publisher(root)
                    with self.assertRaises(module.PlanError):
                        module.validate_validation_witness_map(candidate, plan_path=plan)

        for schema in (2, 3):
            with self.subTest(rejected=f"unpublished schema-{schema} contract"):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    plan = prepare(root, contract_schema=schema)
                    with self.assertRaises(module.PlanError):
                        module.validate_validation_witness_map(values, plan_path=plan)

        for residue_field, residue_value in (
            ("inherited_acceptance_digests", [self.witness_digest(acceptance)]),
            ("replan_sources", ["docs/plan/replanned/2026/08/16-31/990-source.md"]),
            ("replan_source", "docs/plan/replanned/2026/08/16-31/990-source.md"),
        ):
            with self.subTest(rejected="lineage residue", field=residue_field):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    plan = prepare(root)
                    residual = dict(unbound, **{residue_field: residue_value})
                    with self.assertRaises(module.PlanError):
                        module.validate_validation_witness_map(residual, plan_path=plan)

    def test_self_projecting_contract_authority_requires_published_history(self) -> None:
        """A schema-2 or schema-3 contract authorizes only as committed publication."""

        module = load_module(PLANLIB, "self_projecting_authority_planlib")
        plan_relative = "docs/plan/active/991-integration.md"
        contract_relative = "docs/plan/replanned/contracts/990-source.json"
        archive_relative = "docs/plan/replanned/2026/08/16-31/990-source.md"
        plan_text = "status: in_progress\n"
        first = "Preserve the contracted validation authority."
        second = "Preserve the coupled source acceptance baseline."
        focused_witness = "python3 -m pytest tests/focused.py"
        validation = [focused_witness, "git diff --check"]

        def witness_record(acceptance: str) -> dict[str, str]:
            return {
                "acceptance_sha256": self.witness_digest(acceptance),
                "stage": "focused",
                "witness": focused_witness,
            }

        def plan_values(acceptance: list[str], **changes: object) -> dict[str, object]:
            records = [witness_record(item) for item in acceptance]
            values = {
                "status": "in_progress",
                "validation_witness_schema": "1",
                "replan_contract": contract_relative,
                "integration_gates": ["the integration predecessor is checked"],
                "acceptance": acceptance,
                "focused_validation": [focused_witness],
                "validation": validation,
                "validation_witness_map": [
                    json.dumps(record, separators=(",", ":")) for record in records
                ],
            }
            values.update(changes)
            return values

        def successor(
            schema: int, mappings: list[dict[str, object]], acceptance: list[str], **changes: object
        ) -> dict[str, object]:
            records = [witness_record(item) for item in acceptance]
            projected = {
                "authoritative_validation": validation,
                "authoritative_validation_digest": self.compact_digest(validation),
                "content": plan_text,
                "content_digest": self.witness_digest(plan_text),
                "id": "991",
                "path": plan_relative,
                "validation_witness_map_digest": self.compact_digest(records),
                "validation_witness_schema": 1,
            }
            if schema == 2:
                projected["acceptance_digests"] = [
                    self.witness_digest(item) for item in acceptance
                ]
                projected["integration"] = True
            else:
                projected["acceptance_mappings"] = mappings
                projected["integration_source_ids"] = [
                    mapping["source_id"] for mapping in mappings
                ]
            projected.update(changes)
            return projected

        def contract(
            schema: int,
            *,
            acceptance: list[str] | None = None,
            mappings: list[dict[str, object]] | None = None,
            source_ids: list[str] | None = None,
            successors: list[dict[str, object]] | None = None,
            **changes: object,
        ) -> dict[str, object]:
            acceptance = acceptance or [first]
            mappings = mappings or [
                {
                    "acceptance_digests": [self.witness_digest(item) for item in acceptance],
                    "source_id": "990",
                }
            ]
            body = {
                "contract_path": contract_relative,
                "created_at": "2026-08-27T23:49:22.747941+00:00",
                "dirty_product_paths": [],
                "schema_version": schema,
                "successors": (
                    successors
                    if successors is not None
                    else [successor(schema, mappings, acceptance)]
                ),
            }
            if schema == 2:
                body.update(
                    {
                        "archive_path": archive_relative,
                        "reason_codes": ["scope_drift"],
                        "source": {"id": "990"},
                    }
                )
            else:
                body.update(
                    {
                        "prerequisite_plans": [],
                        "rebind_record_digests": [],
                        "source_head": "0" * 40,
                        "sources": [{"id": value} for value in (source_ids or ["990"])],
                    }
                )
            body.update(changes)
            return body

        archive_text = (
            "# Stopped source\n\n"
            "status: replanned\n"
            f"replan_contract: {contract_relative}\n"
            "successor_plans:\n"
            f"  - {plan_relative}\n"
            "\n## Tasks\n"
        )
        index_text = (
            "# Replanned Plan Index\n\nid\tpath\tcontract\n"
            f"990\t{archive_relative}\t{contract_relative}\n"
        )

        def write(root: Path, relative: str, text: str) -> None:
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")

        def commit_repository(root: Path) -> None:
            for args in (
                ("init", "-q"),
                ("config", "user.email", "test@example.invalid"),
                ("config", "user.name", "Test"),
                ("add", "-A"),
                ("-c", "commit.gpgsign=false", "commit", "-qm", "publish restructuring"),
            ):
                subprocess.run(["git", *args], cwd=root, check=True)

        def publish(
            root: Path,
            schema: int,
            *,
            files: dict[str, str | None] | None = None,
            commit: bool = True,
            after: dict[str, str] | None = None,
        ) -> Path:
            published: dict[str, str | None] = {
                plan_relative: plan_text,
                contract_relative: self.indented_json(contract(schema)),
                archive_relative: archive_text,
                "docs/plan/replanned.md": index_text,
            }
            published.update(files or {})
            for relative, text in published.items():
                if text is None:
                    continue
                write(root, relative, text)
            if commit:
                commit_repository(root)
            for relative, text in (after or {}).items():
                write(root, relative, text)
            return root / plan_relative

        for schema in (2, 3):
            with self.subTest(admitted=f"published schema-{schema} contract"):
                with tempfile.TemporaryDirectory() as tmp:
                    plan = publish(Path(tmp), schema)
                    self.assertEqual(
                        module.validate_validation_witness_map(
                            plan_values([first]), plan_path=plan
                        )[0]["stage"],
                        "focused",
                    )

        with self.subTest(admitted="schema-3 acceptance mapped across coupled sources"):
            with tempfile.TemporaryDirectory() as tmp:
                mappings = [
                    {"acceptance_digests": [self.witness_digest(first)], "source_id": "990"},
                    {"acceptance_digests": [self.witness_digest(second)], "source_id": "989"},
                ]
                plan = publish(
                    Path(tmp),
                    3,
                    files={
                        contract_relative: self.indented_json(
                            contract(
                                3,
                                acceptance=[first, second],
                                mappings=mappings,
                                source_ids=["990", "989"],
                            )
                        )
                    },
                )
                self.assertEqual(
                    len(
                        module.validate_validation_witness_map(
                            plan_values([first, second]), plan_path=plan
                        )
                    ),
                    2,
                )

        forged = self.indented_json(
            contract(
                3,
                created_at="not-a-timestamp",
                source_head="not-a-commit",
                successors=[
                    successor(
                        3,
                        [
                            {
                                "acceptance_digests": [self.witness_digest(first)],
                                "source_id": "990",
                            }
                        ],
                        [first],
                        authoritative_validation=["git diff --check"],
                        authoritative_validation_digest=self.compact_digest(
                            ["git diff --check"]
                        ),
                    )
                ],
            )
        )
        weakened = plan_values(
            [first],
            validation=["git diff --check"],
            focused_validation=[],
            validation_witness_map=[
                json.dumps(
                    {
                        "acceptance_sha256": self.witness_digest(first),
                        "stage": "authoritative",
                        "witness": "git diff --check",
                        "authoritative_only_reason": "requires the complete integrated candidate",
                    },
                    separators=(",", ":"),
                )
            ],
        )
        with self.subTest(admitted="published lineage under a redirected Git environment"):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "repository"
                root.mkdir()
                plan = publish(root, 3)
                foreign = Path(tmp) / "foreign"
                foreign.mkdir()
                for relative, text in (
                    (contract_relative, forged),
                    (archive_relative, archive_text),
                    ("docs/plan/replanned.md", index_text),
                ):
                    write(foreign, relative, text)
                commit_repository(foreign)
                previous = os.environ.get("GIT_DIR")
                os.environ["GIT_DIR"] = str(foreign / ".git")
                try:
                    self.assertEqual(
                        module.validate_validation_witness_map(
                            plan_values([first]), plan_path=plan
                        )[0]["stage"],
                        "focused",
                    )
                finally:
                    if previous is None:
                        os.environ.pop("GIT_DIR", None)
                    else:
                        os.environ["GIT_DIR"] = previous

        rejected: tuple[tuple[str, int, dict[str, object], dict[str, object]], ...] = (
            ("no repository history", 3, {"commit": False}, {}),
            (
                "full-shaped forged contract substituted after publication",
                3,
                {"after": {contract_relative: forged}},
                {"values": weakened},
            ),
            (
                "full-shaped forged contract present only in the working tree",
                3,
                {
                    "files": {contract_relative: None},
                    "after": {contract_relative: forged},
                },
                {"values": weakened},
            ),
            (
                "full-shaped forged contract committed without lineage",
                3,
                {
                    "files": {
                        contract_relative: forged,
                        "docs/plan/replanned.md": "# Replanned Plan Index\n\nid\tpath\tcontract\n",
                    }
                },
                {"values": weakened},
            ),
            (
                "contract left uncommitted",
                3,
                {"files": {contract_relative: None}, "after": {
                    contract_relative: self.indented_json(contract(3))
                }},
                {},
            ),
            (
                "contract drifted after publication",
                3,
                {
                    "after": {
                        contract_relative: self.indented_json(
                            contract(3, created_at="2026-08-28T00:00:00+00:00")
                        )
                    }
                },
                {},
            ),
            (
                "contract unregistered in the published index",
                3,
                {"files": {"docs/plan/replanned.md": "# Replanned Plan Index\n\nid\tpath\tcontract\n"}},
                {},
            ),
            (
                "index row added only in the working tree",
                3,
                {
                    "files": {
                        "docs/plan/replanned.md": "# Replanned Plan Index\n\nid\tpath\tcontract\n"
                    },
                    "after": {"docs/plan/replanned.md": index_text},
                },
                {},
            ),
            (
                "archive is not terminal replanned history",
                3,
                {"files": {archive_relative: archive_text.replace("status: replanned", "status: deferred")}},
                {},
            ),
            (
                "archive names another contract",
                3,
                {
                    "files": {
                        archive_relative: archive_text.replace(
                            contract_relative,
                            "docs/plan/replanned/contracts/900-other.json",
                        )
                    }
                },
                {},
            ),
            (
                "archive does not create this plan",
                3,
                {
                    "files": {
                        archive_relative: archive_text.replace(
                            plan_relative, "docs/plan/active/992-other.md"
                        )
                    }
                },
                {},
            ),
            (
                "contract identity differs from its published path",
                3,
                {
                    "files": {
                        contract_relative: self.indented_json(
                            contract(
                                3,
                                contract_path="docs/plan/replanned/contracts/900-other.json",
                            )
                        )
                    }
                },
                {},
            ),
            ("weakened authoritative sequence", 3, {}, {"values": weakened}),
            (
                "remapped witness digest",
                3,
                {
                    "files": {
                        contract_relative: self.indented_json(
                            contract(
                                3,
                                successors=[
                                    successor(
                                        3,
                                        [
                                            {
                                                "acceptance_digests": [
                                                    self.witness_digest(first)
                                                ],
                                                "source_id": "990",
                                            }
                                        ],
                                        [first],
                                        validation_witness_map_digest="sha256:" + "0" * 64,
                                    )
                                ],
                            )
                        )
                    }
                },
                {},
            ),
            (
                "duplicate successor entries",
                3,
                {
                    "files": {
                        contract_relative: self.indented_json(
                            contract(
                                3,
                                successors=[
                                    successor(
                                        3,
                                        [
                                            {
                                                "acceptance_digests": [
                                                    self.witness_digest(first)
                                                ],
                                                "source_id": "990",
                                            }
                                        ],
                                        [first],
                                    )
                                ]
                                * 2,
                            )
                        )
                    }
                },
                {},
            ),
            (
                "acceptance mapped from an unknown source",
                3,
                {
                    "files": {
                        contract_relative: self.indented_json(
                            contract(
                                3,
                                mappings=[
                                    {
                                        "acceptance_digests": [self.witness_digest(first)],
                                        "source_id": "999",
                                    }
                                ],
                            )
                        )
                    }
                },
                {},
            ),
            (
                "acceptance mappings out of published source order",
                3,
                {
                    "files": {
                        contract_relative: self.indented_json(
                            contract(
                                3,
                                acceptance=[first, second],
                                mappings=[
                                    {
                                        "acceptance_digests": [self.witness_digest(second)],
                                        "source_id": "989",
                                    },
                                    {
                                        "acceptance_digests": [self.witness_digest(first)],
                                        "source_id": "990",
                                    },
                                ],
                                source_ids=["990", "989"],
                            )
                        )
                    }
                },
                {"values": plan_values([first, second])},
            ),
            (
                "schema-2 acceptance projection drift",
                2,
                {
                    "files": {
                        contract_relative: self.indented_json(
                            contract(
                                2,
                                successors=[
                                    successor(
                                        2,
                                        [],
                                        [first],
                                        acceptance_digests=[self.witness_digest(second)],
                                    )
                                ],
                            )
                        )
                    }
                },
                {},
            ),
        )
        for label, schema, published, expectation in rejected:
            with self.subTest(rejected=label):
                with tempfile.TemporaryDirectory() as tmp:
                    plan = publish(Path(tmp), schema, **published)  # type: ignore[arg-type]
                    candidate = expectation.get("values") or plan_values([first])
                    with self.assertRaises(module.PlanError):
                        module.validate_validation_witness_map(candidate, plan_path=plan)

        with self.subTest(rejected="contract outside the published contract directory"):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                stray = "docs/plan/replanned/990-source.json"
                publish(
                    root,
                    3,
                    files={
                        stray: self.indented_json(contract(3, contract_path=stray)),
                        "docs/plan/replanned.md": (
                            "# Replanned Plan Index\n\nid\tpath\tcontract\n"
                            f"990\t{archive_relative}\t{stray}\n"
                        ),
                        archive_relative: archive_text.replace(contract_relative, stray),
                    },
                )
                with self.assertRaises(module.PlanError):
                    module.validate_validation_witness_map(
                        plan_values([first], replan_contract=stray),
                        plan_path=root / plan_relative,
                    )

        with self.subTest(rejected="history from an enclosing repository"):
            with tempfile.TemporaryDirectory() as tmp:
                outer = Path(tmp)
                nested = outer / "project"
                nested.mkdir()
                publish(nested, 3, commit=False)
                commit_repository(outer)
                with self.assertRaises(module.PlanError):
                    module.validate_validation_witness_map(
                        plan_values([first]), plan_path=nested / plan_relative
                    )

    def test_context_path_identity_holds_without_a_static_witness(self) -> None:
        module = load_module(PLANLIB, "focused_context_identity_planlib")
        acceptance = "Prove context identity under a focused witness."
        record = {
            "acceptance_sha256": self.witness_digest(acceptance),
            "stage": "focused",
            "witness": "python3 -m pytest tests/focused.py",
        }
        values = {
            "status": "in_progress",
            "validation_witness_schema": "1",
            "integration_gates": ["the context input is resolved"],
            "context_files": ["docs/agent/SPEC_PRESERVED_PLANS.md"],
            "acceptance": [acceptance],
            "focused_validation": ["python3 -m pytest tests/focused.py"],
            "validation": ["python3 -m pytest tests/focused.py", "git diff --check"],
            "validation_witness_map": [json.dumps(record, separators=(",", ":"))],
        }

        def prepare(root: Path) -> Path:
            plan_path = root / "docs/plan/active/991-integration.md"
            plan_path.parent.mkdir(parents=True)
            plan_path.write_text("status: in_progress\n", encoding="utf-8")
            context = root / "docs/agent/SPEC_PRESERVED_PLANS.md"
            context.parent.mkdir(parents=True)
            context.write_text("policy\n", encoding="utf-8")
            return plan_path

        with tempfile.TemporaryDirectory() as tmp:
            plan_path = prepare(Path(tmp))
            self.assertEqual(
                module.validate_validation_witness_map(values, plan_path=plan_path)[0]["stage"],
                "focused",
            )

        rejected = (
            ("missing file", ["docs/agent/DOES_NOT_EXIST.md"]),
            ("traversal", ["docs/agent/../agent/SPEC_PRESERVED_PLANS.md"]),
            ("absolute path", ["/etc/passwd"]),
            (
                "duplicate path",
                ["docs/agent/SPEC_PRESERVED_PLANS.md", "docs/agent/SPEC_PRESERVED_PLANS.md"],
            ),
        )
        for label, context_files in rejected:
            with self.subTest(rejected=label):
                with tempfile.TemporaryDirectory() as tmp:
                    plan_path = prepare(Path(tmp))
                    with self.assertRaises(module.PlanError):
                        module.validate_validation_witness_map(
                            dict(values, context_files=context_files), plan_path=plan_path
                        )

        with self.subTest(rejected="symlinked ancestor"):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                plan_path = prepare(root)
                (root / "docs/linked-agent").symlink_to(root / "docs/agent")
                with self.assertRaises(module.PlanError):
                    module.validate_validation_witness_map(
                        dict(
                            values,
                            context_files=["docs/linked-agent/SPEC_PRESERVED_PLANS.md"],
                        ),
                        plan_path=plan_path,
                    )

        with self.subTest(accepted="none sentinel"):
            with tempfile.TemporaryDirectory() as tmp:
                plan_path = prepare(Path(tmp))
                self.assertEqual(
                    module.validate_validation_witness_map(
                        dict(values, context_files=["none"]), plan_path=plan_path
                    )[0]["stage"],
                    "focused",
                )

        with self.subTest(rejected="none mixed with a path"):
            with tempfile.TemporaryDirectory() as tmp:
                plan_path = prepare(Path(tmp))
                with self.assertRaises(module.PlanError):
                    module.validate_validation_witness_map(
                        dict(
                            values,
                            context_files=["none", "docs/agent/SPEC_PRESERVED_PLANS.md"],
                        ),
                        plan_path=plan_path,
                    )

    def test_static_witness_requires_its_concrete_context_predicate(self) -> None:
        module = load_module(PLANLIB, "static_validation_witness_planlib")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_path = root / "docs/plan/active/991-integration.md"
            plan_path.parent.mkdir(parents=True)
            plan_path.write_text("status: in_progress\n", encoding="utf-8")
            context = root / "docs/agent/SPEC_PRESERVED_PLANS.md"
            context.parent.mkdir(parents=True)
            context.write_text("policy\n", encoding="utf-8")
            acceptance = "Use resolved context files."
            record = {
                "acceptance_sha256": self.witness_digest(acceptance),
                "stage": "static",
                "witness": "resolved-context-files",
            }
            values = {
                "status": "in_progress",
                "validation_witness_schema": "1",
                "integration_gates": ["the context input is resolved"],
                "context_files": ["docs/agent/SPEC_PRESERVED_PLANS.md"],
                "acceptance": [acceptance],
                "focused_validation": [],
                "validation": ["git diff --check"],
                "validation_witness_map": [json.dumps(record, separators=(",", ":"))],
            }
            self.assertEqual(
                module.validate_validation_witness_map(values, plan_path=plan_path)[0]["witness"],
                "resolved-context-files",
            )

            record["witness"] = "plan-manifest"
            values["validation_witness_map"] = [json.dumps(record, separators=(",", ":"))]
            with self.assertRaises(module.PlanError):
                module.validate_validation_witness_map(values, plan_path=plan_path)

            record["witness"] = "resolved-context-files"
            invalid_contexts = (
                ["docs/agent/DOES_NOT_EXIST.md"],
                ["docs/agent/../agent/SPEC_PRESERVED_PLANS.md"],
            )
            for context_files in invalid_contexts:
                with self.subTest(context_files=context_files):
                    values["context_files"] = context_files
                    values["validation_witness_map"] = [
                        json.dumps(record, separators=(",", ":"))
                    ]
                    with self.assertRaises(module.PlanError):
                        module.validate_validation_witness_map(values, plan_path=plan_path)

            symlink = root / "docs/agent/LINK.md"
            symlink.symlink_to(context.name)
            values["context_files"] = ["docs/agent/LINK.md"]
            with self.assertRaises(module.PlanError):
                module.validate_validation_witness_map(values, plan_path=plan_path)

            outside = root.parent / "outside.md"
            outside.write_text("policy\n", encoding="utf-8")
            escape = root / "docs/agent/ESCAPE.md"
            escape.symlink_to(outside)
            values["context_files"] = ["docs/agent/ESCAPE.md"]
            with self.assertRaises(module.PlanError):
                module.validate_validation_witness_map(values, plan_path=plan_path)
            outside.unlink()

            linked_parent = root / "docs/linked-agent"
            linked_parent.symlink_to(context.parent, target_is_directory=True)
            values["context_files"] = ["docs/linked-agent/SPEC_PRESERVED_PLANS.md"]
            with self.assertRaises(module.PlanError):
                module.validate_validation_witness_map(values, plan_path=plan_path)

            checked = root / "docs/plan/checked/2026/08/16-31/990-source.md"
            checked.parent.mkdir(parents=True)
            values["context_files"] = [
                "docs/plan/checked/2026/08/16-31/990-source.md"
            ]
            stale_statuses = (
                ("wrong status", "status: in_progress\n"),
                ("body-only status", "id: 990\n\n## Notes\n\nstatus: checked\n"),
                ("conflicting duplicates", "status: checked\nstatus: in_progress\n"),
                ("no status", "id: 990\n"),
            )
            for label, text in stale_statuses:
                with self.subTest(stale_status=label):
                    checked.write_text(text, encoding="utf-8")
                    with self.assertRaises(module.PlanError):
                        module.validate_validation_witness_map(values, plan_path=plan_path)

            checked.write_text("status: checked\n\n## Notes\n", encoding="utf-8")
            self.assertEqual(
                module.validate_validation_witness_map(values, plan_path=plan_path)[0][
                    "witness"
                ],
                "resolved-context-files",
            )

    def test_copier_update_uses_one_copy_and_stage_inventory(self) -> None:
        inventory_path = ROOT / "tests/fixtures/orchestration/copier-update-source-inventory.txt"
        entries = inventory_path.read_text(encoding="utf-8").splitlines()
        self.assertTrue(entries)
        self.assertEqual(len(entries), len(set(entries)))
        root = ROOT.resolve()
        for entry in entries:
            with self.subTest(entry=entry):
                path = Path(entry)
                self.assertTrue(entry)
                self.assertEqual(entry, path.as_posix())
                self.assertFalse(path.is_absolute())
                self.assertNotIn("..", path.parts)
                self.assertNotIn("\\", entry)
                target = ROOT / path
                self.assertTrue(target.is_file())
                self.assertFalse(target.is_symlink())
                target.resolve().relative_to(root)
        script = (ROOT / "tests/copier-update.sh").read_text(encoding="utf-8")
        self.assertEqual(script.count("copier-update-source-inventory.txt"), 1)
        self.assertNotIn('fixture_git "$update_source" add \\\n', script)
        self.assertIn('fixture_git "$update_source" add -- "$candidate_path"', script)

    def test_planlib_parses_optional_replan_lineage_without_requiring_it(self) -> None:
        module = load_module(PLANLIB, "replan_lineage_planlib")
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.md"
            plan.write_text(
                "primary_invariant: preserve one invariant\n"
                "replan_source: docs/plan/active/001-source.md\n"
                "replan_contract: docs/plan/replanned/contracts/001-source.json\n"
                "integration_gates:\n  - combined acceptance\n"
                "successor_plans:\n  - docs/plan/active/002-successor.md\n"
                "inherited_acceptance_digests:\n  - sha256:" + "a" * 64 + "\n"
                "replan_reason_codes:\n  - multiple_independent_invariants\n\n## Tasks\n",
                encoding="utf-8",
            )
            values = module.parse_manifest(plan)
            self.assertEqual(values["primary_invariant"], "preserve one invariant")
            self.assertEqual(values["integration_gates"], ["combined acceptance"])
            self.assertEqual(
                values["inherited_acceptance_digests"], ["sha256:" + "a" * 64]
            )
            legacy = Path(tmp) / "legacy.md"
            legacy.write_text("status: in_progress\n\n## Tasks\n", encoding="utf-8")
            legacy_values = module.parse_manifest(legacy)
            self.assertEqual(legacy_values["replan_reason_codes"], [])
            self.assertEqual(module.manifest_scalar(legacy_values, "primary_invariant"), "")

    def test_active_predecessor_graph_requires_exact_checked_refresh(self) -> None:
        module = load_module(PLANLIB, "active_predecessor_planlib")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            active = root / "docs/plan/active"
            checked = root / "docs/plan/checked/2026/08/16-31"
            active.mkdir(parents=True)
            checked.mkdir(parents=True)
            module.ROOT = root
            module.PLAN = root / "docs/plan/plan.md"
            module.CHECKED = root / "docs/plan/checked.md"
            module.ACTIVE_DIR = active
            first = "docs/plan/active/001-first.md"
            second = "docs/plan/active/002-second.md"
            (root / first).write_text("status: in_progress\n\n## Tasks\n", encoding="utf-8")
            (root / second).write_text(
                "status: deferred\n"
                "predecessor_plans:\n"
                f"  - {first}\n\n## Tasks\n",
                encoding="utf-8",
            )
            module.PLAN.write_text(
                "# Active Plan\n\nid\tpath\tstatus\n"
                f"001\t{first}\tin_progress\n"
                f"002\t{second}\tdeferred\n",
                encoding="utf-8",
            )
            module.CHECKED.write_text(
                "# Checked Plan Index\n\nid\tpath\n", encoding="utf-8"
            )
            module.validate_active_plan_predecessors()

            (root / second).write_text(
                (root / second).read_text(encoding="utf-8").replace(
                    "status: deferred", "status: in_progress"
                ),
                encoding="utf-8",
            )
            module.PLAN.write_text(
                module.PLAN.read_text(encoding="utf-8").replace(
                    f"002\t{second}\tdeferred", f"002\t{second}\tin_progress"
                ),
                encoding="utf-8",
            )
            with self.assertRaises(module.PlanError):
                module.check_active_mapping("002", second, "in_progress")
            with self.assertRaises(module.PlanError):
                module.validate_active_plan_predecessors()

            checked_first = "docs/plan/checked/2026/08/16-31/001-first.md"
            (root / checked_first).write_text(
                "status: checked\n\n## Tasks\n", encoding="utf-8"
            )
            (root / first).unlink()
            module.CHECKED.write_text(
                "# Checked Plan Index\n\nid\tpath\n"
                f"001\t{checked_first}\n",
                encoding="utf-8",
            )
            module.PLAN.write_text(
                "# Active Plan\n\nid\tpath\tstatus\n"
                f"002\t{second}\tdeferred\n",
                encoding="utf-8",
            )
            (root / second).write_text(
                "status: deferred\n"
                "predecessor_plans:\n"
                f"  - {first}\n\n## Tasks\n",
                encoding="utf-8",
            )
            module.validate_active_plan_predecessors()
            with self.assertRaises(module.PlanError):
                module.require_predecessors_checked(root / second)

            (root / second).write_text(
                "status: in_progress\n"
                "predecessor_plans:\n"
                f"  - {checked_first}\n\n## Tasks\n",
                encoding="utf-8",
            )
            module.PLAN.write_text(
                "# Active Plan\n\nid\tpath\tstatus\n"
                f"002\t{second}\tin_progress\n",
                encoding="utf-8",
            )
            module.require_predecessors_checked(root / second)
            module.check_active_mapping("002", second, "in_progress")
            module.validate_active_plan_predecessors()

    def test_active_predecessors_reject_cycles_duplicates_and_cross_id_paths(self) -> None:
        module = load_module(PLANLIB, "invalid_active_predecessor_planlib")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            active = root / "docs/plan/active"
            active.mkdir(parents=True)
            module.ROOT = root
            module.PLAN = root / "docs/plan/plan.md"
            module.CHECKED = root / "docs/plan/checked.md"
            module.ACTIVE_DIR = active
            first = "docs/plan/active/001-first.md"
            second = "docs/plan/active/002-second.md"
            module.PLAN.write_text(
                "# Active Plan\n\nid\tpath\tstatus\n"
                f"001\t{first}\tdeferred\n"
                f"002\t{second}\tdeferred\n",
                encoding="utf-8",
            )
            module.CHECKED.write_text(
                "# Checked Plan Index\n\nid\tpath\n", encoding="utf-8"
            )
            (root / first).write_text(
                "status: deferred\npredecessor_plans:\n"
                f"  - {second}\n\n## Tasks\n",
                encoding="utf-8",
            )
            (root / second).write_text(
                "status: deferred\npredecessor_plans:\n"
                f"  - {first}\n\n## Tasks\n",
                encoding="utf-8",
            )
            with self.assertRaises(module.PlanError):
                module.validate_active_plan_predecessors()

            duplicate_values = {
                "predecessor_plans": [first, first],
            }
            with self.assertRaises(module.PlanError):
                module.validate_predecessor_list(duplicate_values, second)

            wrong = "docs/plan/checked/2026/08/16-31/001-first.md"
            module.CHECKED.write_text(
                "# Checked Plan Index\n\nid\tpath\n"
                f"999\t{wrong}\n",
                encoding="utf-8",
            )
            (root / wrong).parent.mkdir(parents=True, exist_ok=True)
            (root / wrong).write_text("status: checked\n", encoding="utf-8")
            (root / second).write_text(
                "status: in_progress\npredecessor_plans:\n"
                f"  - {wrong}\n\n## Tasks\n",
                encoding="utf-8",
            )
            module.PLAN.write_text(
                "# Active Plan\n\nid\tpath\tstatus\n"
                f"002\t{second}\tin_progress\n",
                encoding="utf-8",
            )
            with self.assertRaises(module.PlanError):
                module.validate_active_plan_predecessors()

    def test_successor_lineage_does_not_create_an_execution_dependency(self) -> None:
        module = load_module(PLANLIB, "successor_lineage_planlib")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            active = root / "docs/plan/active"
            active.mkdir(parents=True)
            module.ROOT = root
            module.PLAN = root / "docs/plan/plan.md"
            module.CHECKED = root / "docs/plan/checked.md"
            module.ACTIVE_DIR = active
            plan = "docs/plan/active/001-first.md"
            (root / plan).write_text(
                "status: in_progress\n"
                "successor_plans:\n"
                "  - docs/plan/active/002-history.md\n\n## Tasks\n",
                encoding="utf-8",
            )
            module.PLAN.write_text(
                "# Active Plan\n\nid\tpath\tstatus\n"
                f"001\t{plan}\tin_progress\n",
                encoding="utf-8",
            )
            module.CHECKED.write_text(
                "# Checked Plan Index\n\nid\tpath\n", encoding="utf-8"
            )
            module.validate_active_plan_predecessors()

    def test_add_active_remains_a_pure_index_registration_operation(self) -> None:
        module = load_module(PLANLIB, "add_active_index_planlib")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs/plan").mkdir(parents=True)
            module.ROOT = root
            module.PLAN = root / "docs/plan/plan.md"
            module.CHECKED = root / "docs/plan/checked.md"
            module.ACTIVE_DIR = root / "docs/plan/active"
            module.add_active(
                "006",
                "docs/plan/active/006-promotion-index.md",
            )
            self.assertEqual(
                module.read_active_rows(),
                [
                    (
                        "006",
                        "docs/plan/active/006-promotion-index.md",
                        "in_progress",
                    )
                ],
            )

    ACTIVE_INDEX_ROW = "281\tdocs/plan/active/281-example.md\tin_progress"
    ACTIVE_INDEX_EMPTY = "# Active Plan\n\nNo active development items.\n"
    ACTIVE_INDEX_POPULATED = f"# Active Plan\n\nid\tpath\tstatus\n{ACTIVE_INDEX_ROW}\n"
    ACTIVE_INDEX_GRAMMAR_MODULES = (
        ("planlib", PLANLIB),
        ("root policy", ROOT / "scripts/check-root-agent-policy.py"),
        ("restructure", ROOT / "scripts/restructure-plan.py"),
        (
            "generated restructure",
            ROOT / "template/.project-agent-workflow/scripts/restructure-plan.py",
        ),
    )

    @classmethod
    def accepted_active_indexes(cls) -> dict[str, tuple[str, list[tuple[str, str, str]]]]:
        second = "282\tdocs/plan/active/282-second.md\tready_to_archive"
        return {
            "canonical empty document": (cls.ACTIVE_INDEX_EMPTY, []),
            "one canonical row": (
                cls.ACTIVE_INDEX_POPULATED,
                [("281", "docs/plan/active/281-example.md", "in_progress")],
            ),
            "two canonical rows": (
                f"# Active Plan\n\nid\tpath\tstatus\n{cls.ACTIVE_INDEX_ROW}\n{second}\n",
                [
                    ("281", "docs/plan/active/281-example.md", "in_progress"),
                    ("282", "docs/plan/active/282-second.md", "ready_to_archive"),
                ],
            ),
        }

    @classmethod
    def rejected_active_indexes(cls) -> dict[str, str]:
        header = "id\tpath\tstatus"
        row = cls.ACTIVE_INDEX_ROW
        return {
            "literal backslash-t text": cls.ACTIVE_INDEX_POPULATED.replace("\t", "\\t"),
            "blank file": "",
            "newline only": "\n",
            "title only": "# Active Plan\n",
            "missing blank line": f"# Active Plan\n{header}\n{row}\n",
            "header without rows": f"# Active Plan\n\n{header}\n",
            "rows without the header": f"# Active Plan\n\n{row}\n",
            "repeated header": f"# Active Plan\n\n{header}\n{header}\n{row}\n",
            "content before the title": f"note\n# Active Plan\n\n{header}\n{row}\n",
            "content after the rows": cls.ACTIVE_INDEX_POPULATED + "note\n",
            "content after the empty marker": cls.ACTIVE_INDEX_EMPTY + "note\n",
            "repeated empty markers": (
                "# Active Plan\n\nNo active development items.\n"
                "No active development items.\n"
            ),
            "empty marker with a row": (
                f"# Active Plan\n\nNo active development items.\n{row}\n"
            ),
            "empty marker under the header": (
                f"# Active Plan\n\n{header}\nNo active development items.\n"
            ),
            "two columns": (
                "# Active Plan\n\n"
                f"{header}\n281\tdocs/plan/active/281-example.md\n"
            ),
            "four columns": f"# Active Plan\n\n{header}\n{row}\textra\n",
            "duplicate id": (
                f"# Active Plan\n\n{header}\n{row}\n"
                "281\tdocs/plan/active/281-other.md\tdeferred\n"
            ),
            "duplicate row": f"# Active Plan\n\n{header}\n{row}\n{row}\n",
            "id that does not match its file": (
                f"# Active Plan\n\n{header}\n"
                "999\tdocs/plan/active/281-example.md\tin_progress\n"
            ),
            "two-digit id": (
                f"# Active Plan\n\n{header}\n28\tdocs/plan/active/28-example.md\tin_progress\n"
            ),
            "unsupported status": (
                f"# Active Plan\n\n{header}\n"
                "281\tdocs/plan/active/281-example.md\tbacklog\n"
            ),
            "path outside the active directory": (
                f"# Active Plan\n\n{header}\n"
                "281\tdocs/plan/backlog/281-example.md\tin_progress\n"
            ),
            "unnormalized path": (
                f"# Active Plan\n\n{header}\n"
                "281\tdocs/plan/active/281_Example.md\tin_progress\n"
            ),
            "carriage returns": cls.ACTIVE_INDEX_POPULATED.replace("\n", "\r\n"),
            "missing trailing newline": cls.ACTIVE_INDEX_POPULATED.rstrip("\n"),
            "extra trailing newline": cls.ACTIVE_INDEX_POPULATED + "\n",
            "leading blank line": "\n" + cls.ACTIVE_INDEX_POPULATED,
            "indented row": f"# Active Plan\n\n{header}\n  {row}\n",
        }

    def test_every_enforcing_command_reads_one_active_index_grammar(self) -> None:
        accepted = self.accepted_active_indexes()
        rejected = self.rejected_active_indexes()
        for label, path in self.ACTIVE_INDEX_GRAMMAR_MODULES:
            module = load_module(path, f"active_index_grammar_{label.replace(' ', '_')}")
            for case, (text, rows) in accepted.items():
                with self.subTest(command=label, accepted=case):
                    self.assertEqual(module.parse_active_index(text), rows)
            for case, text in rejected.items():
                with self.subTest(command=label, rejected=case):
                    with self.assertRaises(module.ActiveIndexError):
                        module.parse_active_index(text)

    def test_every_canonical_writer_emits_one_active_index_form(self) -> None:
        rows = [
            ("281", "docs/plan/active/281-example.md", "in_progress"),
            ("282", "docs/plan/active/282-second.md", "ready_to_archive"),
        ]
        for label, path in self.ACTIVE_INDEX_GRAMMAR_MODULES:
            module = load_module(path, f"active_index_writer_{label.replace(' ', '_')}")
            with self.subTest(command=label):
                self.assertEqual(module.render_active_index([]), self.ACTIVE_INDEX_EMPTY)
                self.assertEqual(
                    module.render_active_index(rows[:1]), self.ACTIVE_INDEX_POPULATED
                )
                self.assertEqual(
                    module.render_active_index(rows),
                    "# Active Plan\n\nid\tpath\tstatus\n"
                    "281\tdocs/plan/active/281-example.md\tin_progress\n"
                    "282\tdocs/plan/active/282-second.md\tready_to_archive\n",
                )
                with self.assertRaises(module.ActiveIndexError):
                    module.render_active_index([("28", "docs/plan/active/28-x.md", "in_progress")])

    def build_generated_index_fixture(self, root: Path, index_text: str) -> Path:
        """Install the generated plan library beside one active plan and index."""

        scripts = root / ".project-agent-workflow/scripts"
        scripts.mkdir(parents=True)
        for name in ("planlib.py", "lint-plan-docs.py", "plan_validation_commands.py"):
            (scripts / name).write_bytes(
                (ROOT / "template/.project-agent-workflow/scripts" / name).read_bytes()
            )
        plan = root / "docs/plan/active/281-example.md"
        plan.parent.mkdir(parents=True)
        plan.write_text(
            "# Example\n\nstatus: in_progress\n\n## Tasks\n\n- [ ] work\n",
            encoding="utf-8",
        )
        (root / "docs/plan/plan.md").write_text(index_text, encoding="utf-8")
        (root / "docs/plan/checked.md").write_text(
            "# Checked Plan Index\n\nid\tpath\n", encoding="utf-8"
        )
        return scripts

    def load_generated_plan_module(self, root: Path, scripts: Path, name: str, module: str):
        previous_cwd = Path.cwd()
        saved = {key: sys.modules.pop(key, None) for key in ("planlib", "plan_validation_commands")}
        os.chdir(root)
        sys.path.insert(0, str(scripts))
        try:
            return load_module(scripts / name, module)
        finally:
            sys.path.remove(str(scripts))
            os.chdir(previous_cwd)
            for key, value in saved.items():
                if value is None:
                    sys.modules.pop(key, None)
                else:
                    sys.modules[key] = value

    def test_generated_lifecycle_stops_before_mutating_a_malformed_index(self) -> None:
        for case, text in self.rejected_active_indexes().items():
            if not text:
                continue
            with self.subTest(rejected=case):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    scripts = self.build_generated_index_fixture(root, text)
                    module = self.load_generated_plan_module(
                        root, scripts, "planlib.py", "malformed_index_planlib"
                    )
                    plan = root / "docs/plan/active/281-example.md"
                    before = (
                        (root / "docs/plan/plan.md").read_bytes(),
                        plan.read_bytes(),
                        (root / "docs/plan/checked.md").read_bytes(),
                    )
                    operations = (
                        lambda: module.read_active_rows(),
                        lambda: module.add_active("282", "docs/plan/active/282-new.md"),
                        lambda: module.remove_active("281"),
                        lambda: module.set_active_status(
                            "281",
                            "docs/plan/active/281-example.md",
                            "in_progress",
                            "deferred",
                        ),
                        lambda: module.complete_transition(
                            "281", "docs/plan/active/281-example.md", "in_progress"
                        ),
                        lambda: module.check_promotion(
                            "282",
                            "docs/plan/backlog/282-new.md",
                            "docs/plan/active/282-new.md",
                        ),
                    )
                    for operation in operations:
                        with self.assertRaises(module.PlanError):
                            operation()
                    self.assertEqual(
                        (
                            (root / "docs/plan/plan.md").read_bytes(),
                            plan.read_bytes(),
                            (root / "docs/plan/checked.md").read_bytes(),
                        ),
                        before,
                    )

    def test_generated_lint_rejects_broken_index_identities(self) -> None:
        missing_file = (
            "# Active Plan\n\nid\tpath\tstatus\n"
            "282\tdocs/plan/active/282-absent.md\tin_progress\n"
        )
        mismatched_status = (
            "# Active Plan\n\nid\tpath\tstatus\n"
            "281\tdocs/plan/active/281-example.md\tdeferred\n"
        )
        cases = {
            "malformed document": self.ACTIVE_INDEX_POPULATED.replace("\t", "\\t"),
            "missing plan file": missing_file,
            "manifest status mismatch": mismatched_status,
        }
        for case, text in cases.items():
            with self.subTest(rejected=case):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    scripts = self.build_generated_index_fixture(root, text)
                    module = self.load_generated_plan_module(
                        root, scripts, "lint-plan-docs.py", f"index_lint_{case.replace(' ', '_')}"
                    )
                    with self.assertRaises(SystemExit):
                        module.lint_plan_index()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = self.build_generated_index_fixture(root, self.ACTIVE_INDEX_POPULATED)
            module = self.load_generated_plan_module(
                root, scripts, "lint-plan-docs.py", "index_lint_accepted"
            )
            module.lint_plan_index()

    def test_generated_lint_treats_absent_plan_indexes_as_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = self.build_generated_index_fixture(root, self.ACTIVE_INDEX_POPULATED)
            module = self.load_generated_plan_module(
                root, scripts, "lint-plan-docs.py", "index_lint_absent"
            )
            # Stage D-3 (#136) retired the shipped plan indexes, and the
            # update validator classifies their deletion as safe, so the
            # retained linter must treat an absent index as an empty one.
            (root / "docs/plan/checked.md").unlink()
            module.lint_checked_index()
            module.lint_replanned_index()
            (root / "docs/plan/plan.md").unlink()
            module.lint_plan_index()
            # A present index keeps full validation.
            (root / "docs/plan/checked.md").write_text(
                "not a checked index\n", encoding="utf-8"
            )
            with self.assertRaises(SystemExit):
                module.lint_checked_index()

    def test_generated_lint_rejects_duplicate_plan_ids(self) -> None:
        def build(root: Path, extra_paths: list[str], module_name: str):
            scripts = self.build_generated_index_fixture(root, self.ACTIVE_INDEX_POPULATED)
            for relative in extra_paths:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("# Fixture plan\n\nstatus: backlog\n", encoding="utf-8")
            return self.load_generated_plan_module(
                root, scripts, "lint-plan-docs.py", module_name
            )

        legacy_paths = [
            path
            for pair in (
                (
                    "docs/plan/checked/2026/10/01-15/411-discover-read-only-capabilities-through-registry.md",
                    "docs/plan/checked/2026/10/16-31/411-publish-advisory-python-scope-diagnostics.md",
                ),
                (
                    "docs/plan/checked/2026/10/01-15/412-add-offline-read-only-evaluation-scoring.md",
                    "docs/plan/checked/2026/10/16-31/412-correct-public-scope-diagnostic-runtime-boundary.md",
                ),
                (
                    "docs/plan/checked/2026/10/01-15/413-connect-read-only-evaluation-runtime.md",
                    "docs/plan/checked/2026/10/16-31/413-resolve-pr43-public-base-conflicts.md",
                ),
            )
            for path in pair
        ]
        accepted = {
            "baseline": [],
            "legacy pairs": legacy_paths,
            "one legacy file alone": legacy_paths[:1],
            "replanned lineage record for an existing id": [
                "docs/plan/replanned/2000/01/01-15/281-replanned-record.md"
            ],
        }
        for case, extra in accepted.items():
            with self.subTest(accepted=case):
                with tempfile.TemporaryDirectory() as tmp:
                    module = build(Path(tmp), extra, f"id_unique_ok_{case.replace(' ', '_')}")
                    module.lint_plan_id_uniqueness()
        rejected = {
            "same id in backlog": ["docs/plan/backlog/281-other.md"],
            "same id in checked archive": [
                "docs/plan/checked/2027/01/01-15/281-archived.md"
            ],
            "third file for a legacy id": legacy_paths
            + ["docs/plan/active/411-third.md"],
            "substituted legacy path": [
                legacy_paths[0],
                "docs/plan/checked/2026/10/16-31/411-a-different-plan.md",
            ],
            "new duplicate pair in checked archive": [
                "docs/plan/checked/2027/01/01-15/282-first.md",
                "docs/plan/checked/2027/01/16-31/282-second.md",
            ],
        }
        for case, extra in rejected.items():
            with self.subTest(rejected=case):
                with tempfile.TemporaryDirectory() as tmp:
                    module = build(Path(tmp), extra, f"id_unique_ng_{case.replace(' ', '_')}")
                    with self.assertRaises(SystemExit):
                        module.lint_plan_id_uniqueness()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = self.build_generated_index_fixture(root, self.ACTIVE_INDEX_POPULATED)

            def run_flag() -> subprocess.CompletedProcess:
                return subprocess.run(
                    [
                        sys.executable,
                        str(scripts / "lint-plan-docs.py"),
                        "--check-plan-id-uniqueness",
                    ],
                    cwd=root, capture_output=True, text=True,
                )

            accepted_run = run_flag()
            self.assertEqual(accepted_run.returncode, 0, accepted_run.stderr)
            duplicate = root / "docs/plan/backlog/281-other.md"
            duplicate.parent.mkdir(parents=True, exist_ok=True)
            duplicate.write_text("# Fixture plan\n\nstatus: backlog\n", encoding="utf-8")
            refused_run = run_flag()
            self.assertNotEqual(refused_run.returncode, 0)
            self.assertIn("plan id 281 names multiple plan files", refused_run.stderr)

    def test_generated_lint_accepts_exactly_one_replan_source_shape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = self.build_generated_index_fixture(
                root,
                "# Active Plan\n\nid\tpath\tstatus\n"
                "281\tdocs/plan/active/281-example.md\tin_progress\n",
            )
            module = self.load_generated_plan_module(
                root, scripts, "lint-plan-docs.py", "replan_source_shape_lint"
            )
            values = {
                "primary_invariant": "preserve the contracted lineage",
                "replan_source": "",
                "replan_sources": ["docs/plan/active/280-source.md"],
                "replan_contract": "docs/plan/replanned/contracts/280-source.json",
                "integration_gates": ["verify the inherited acceptance"],
                "successor_plans": ["docs/plan/active/281-example.md"],
                "inherited_acceptance_digests": ["sha256:" + "1" * 64],
                "replan_reason_codes": [],
            }
            module.lint_replan_fields(
                Path("docs/plan/active/281-example.md"), values, "in_progress"
            )

            legacy = dict(
                values,
                replan_source="docs/plan/replanned/2026/10/01-15/280-source.md",
                replan_sources=[],
            )
            module.lint_replan_fields(
                Path("docs/plan/replanned/2026/10/01-15/281-example.md"),
                legacy,
                "replanned",
            )

            ordinary = dict(
                values,
                primary_invariant="an ordinary plan invariant",
                replan_source="",
                replan_sources=[],
                replan_contract="",
                integration_gates=[],
                successor_plans=[],
                inherited_acceptance_digests=[],
            )
            module.lint_replan_fields(
                Path("docs/plan/active/281-example.md"), ordinary, "in_progress"
            )

            rejected = (
                dict(
                    values,
                    replan_source="docs/plan/active/280-source.md",
                ),
                dict(values, replan_sources=[]),
                dict(values, replan_sources=["docs/plan/checked/280-source.md"]),
            )
            for candidate in rejected:
                with self.subTest(candidate=candidate):
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit):
                            module.lint_replan_fields(
                                Path("docs/plan/active/281-example.md"),
                                candidate,
                                "in_progress",
                            )

    LINT_MANIFEST_READERS = {
        "manifest_scalar": "scalar",
        "manifest_joined": "scalar",
        "manifest_list": "list",
    }

    LINT_MANIFEST_PARSERS = frozenset(
        {"require_manifest_fields", "parse_manifest", "parse_manifest_text"}
    )

    def generated_lint_manifest_reads(self) -> dict[str, set[str]]:
        """Derive the manifest fields the generated lint reads through planlib."""

        source = (
            ROOT / "template/.project-agent-workflow/scripts/lint-plan-docs.py"
        ).read_text(encoding="utf-8")
        tree = ast.parse(source)
        reads: dict[str, set[str]] = {"scalar": set(), "list": set()}

        def planlib_call_name(node: ast.Call) -> str | None:
            func = node.func
            if isinstance(func, ast.Attribute):
                owner = func.value
                if isinstance(owner, ast.Name) and owner.id == "planlib":
                    return func.attr
                return None
            if isinstance(func, ast.Name):
                return func.id
            return None

        def parsed_names(scope: ast.AST) -> set[str]:
            """Names bound to a parsed manifest inside one function body."""

            names: set[str] = set()
            for node in ast.walk(scope):
                if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Call):
                    continue
                if planlib_call_name(node.value) not in self.LINT_MANIFEST_PARSERS:
                    continue
                names.update(
                    target.id for target in node.targets if isinstance(target, ast.Name)
                )
            return names

        scopes = [
            node
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        # A parsed manifest is passed on by name, so a helper that receives one
        # binds it through its parameters rather than through an assignment.
        manifest_names = {name for scope in scopes for name in parsed_names(scope)}
        self.assertTrue(manifest_names, "the generated lint parses no manifest through planlib")

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            kind = self.LINT_MANIFEST_READERS.get(planlib_call_name(node) or "")
            if kind is None:
                continue
            self.assertEqual(2, len(node.args), ast.dump(node))
            key = node.args[1]
            self.assertIsInstance(key, ast.Constant, ast.dump(node))
            self.assertIsInstance(key.value, str, ast.dump(node))
            reads[kind].add(key.value)

        for scope in scopes:
            local = parsed_names(scope) | {
                argument.arg
                for argument in (
                    *scope.args.posonlyargs,
                    *scope.args.args,
                    *scope.args.kwonlyargs,
                )
                if argument.arg in manifest_names
            }
            if not local:
                continue
            for node in ast.walk(scope):
                # A direct subscript of the parsed manifest reads a field the
                # parser must always initialize, so it is a list read.
                if not isinstance(node, ast.Subscript) or not isinstance(node.value, ast.Name):
                    continue
                if node.value.id not in local or not isinstance(node.slice, ast.Constant):
                    continue
                if isinstance(node.slice.value, str):
                    reads["list"].add(node.slice.value)
        for kind, derived in reads.items():
            self.assertTrue(derived, f"derived no {kind} manifest read from the generated lint")
        return reads

    def test_generated_parser_preserves_every_field_the_generated_lint_reads(self) -> None:
        """A field the lint reads through planlib but planlib drops reads as absent."""

        module = load_module(PLANLIB, "manifest_read_coverage_planlib")
        reads = self.generated_lint_manifest_reads()
        self.assertLessEqual({"shelved_reason", "shelved_at"}, reads["scalar"])
        text = "# Example\n\n" + "".join(
            f"{key}: value-{key}\n" for key in sorted(reads["scalar"])
        )
        text += "".join(
            f"{key}:\n  - value-{key}\n" for key in sorted(reads["list"])
        )
        values = module.parse_manifest_text(text + "\n## Tasks\n\n- [ ] work\n")
        for key in sorted(reads["scalar"]):
            with self.subTest(scalar=key):
                self.assertEqual(f"value-{key}", module.manifest_scalar(values, key))
        for key in sorted(reads["list"]):
            with self.subTest(list=key):
                self.assertEqual([f"value-{key}"], module.manifest_list(values, key))

    def test_generated_parser_classifies_every_field_the_generated_lint_reads(self) -> None:
        """Each read is preserved as the shape its reader expects, not as any value."""

        module = load_module(PLANLIB, "manifest_read_shape_planlib")
        reads = self.generated_lint_manifest_reads()
        for key in sorted(reads["scalar"]):
            with self.subTest(scalar=key):
                self.assertIn(key, module.SCALAR_KEYS)
        for key in sorted(reads["list"]):
            with self.subTest(list=key):
                self.assertIn(key, module.LIST_KEYS)

    PRE_VINTAGE_ARCHIVE = (
        "task_type: tooling\n"
        "target_files:\n"
        "  - scripts/example.sh\n"
        "required_specs:\n"
        "  - docs/agent/SPEC_VALIDATION.md\n"
        "validation:\n"
        "  - git diff --check\n"
        "expected_output: patch-only\n"
        "checked_summary_ja: 旧世代のアーカイブ記録。\n"
        "\n# 001 example\n\n## Goal\n\nHistorical record.\n"
    )

    def build_pre_vintage_archive(self, root: Path, manifest: str) -> tuple[Path, Path]:
        """Install the generated lint beside one archived record of an old vintage."""

        scripts = self.build_generated_index_fixture(root, self.ACTIVE_INDEX_POPULATED)
        archive = root / "docs/plan/checked/001-example.md"
        archive.parent.mkdir(parents=True, exist_ok=True)
        archive.write_text(manifest, encoding="utf-8")
        (root / "docs/plan/checked.md").write_text(
            "# Checked Plan Index\n\nid\tpath\n001\tdocs/plan/checked/001-example.md\n",
            encoding="utf-8",
        )
        return scripts, archive

    def test_generated_lint_reads_an_archive_older_than_the_fields_it_requires(self) -> None:
        """A record cannot supply review metadata its vintage never wrote."""

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts, archive = self.build_pre_vintage_archive(root, self.PRE_VINTAGE_ARCHIVE)
            module = self.load_generated_plan_module(
                root, scripts, "lint-plan-docs.py", "archive_vintage_accepted"
            )
            module.lint_manifest(archive)

    def test_generated_lint_still_judges_archive_fields_that_are_present(self) -> None:
        """Relaxing an absent field must not stop judging a field that is written."""

        cases = {
            "review_class": "review_class: D\n",
            "human_design_required": "human_design_required: maybe\n",
            "human_approval_status": "human_approval_status: later\n",
            "status": "status: in_progress\n",
        }
        for field, line in cases.items():
            with self.subTest(rejected=field), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                scripts, archive = self.build_pre_vintage_archive(
                    root, line + self.PRE_VINTAGE_ARCHIVE
                )
                module = self.load_generated_plan_module(
                    root, scripts, "lint-plan-docs.py", f"archive_vintage_{field}"
                )
                with self.assertRaises(SystemExit):
                    module.lint_manifest(archive)

    def test_generated_lint_refuses_an_archive_that_declares_a_field_but_leaves_it_empty(
        self,
    ) -> None:
        """Declaring a field and leaving it blank is a defect, not an old vintage."""

        for field in (
            "status",
            "review_class",
            "human_design_required",
            "human_approval_status",
            "acceptance",
        ):
            with self.subTest(rejected=field), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                scripts, archive = self.build_pre_vintage_archive(
                    root, f"{field}:\n" + self.PRE_VINTAGE_ARCHIVE
                )
                module = self.load_generated_plan_module(
                    root, scripts, "lint-plan-docs.py", f"archive_empty_{field}"
                )
                with self.assertRaises(SystemExit):
                    module.lint_manifest(archive)

    def test_generated_lint_reads_a_status_less_archive_as_a_checked_predecessor(self) -> None:
        """An archive older than the status field still satisfies a predecessor gate."""

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts, archive = self.build_pre_vintage_archive(root, self.PRE_VINTAGE_ARCHIVE)
            module = self.load_generated_plan_module(
                root, scripts, "planlib.py", "archive_vintage_predecessor"
            )
            self.assertEqual("checked", module.archived_status(archive))
            open_plan = root / "docs/plan/active/281-example.md"
            open_plan.write_text(
                "# Example\n\nstatus: in_progress\npredecessor_plans:\n"
                "  - docs/plan/checked/001-example.md\n\n## Tasks\n\n- [ ] work\n",
                encoding="utf-8",
            )
            lint = self.load_generated_plan_module(
                root, scripts, "lint-plan-docs.py", "archive_vintage_predecessor_lint"
            )
            lint.lint_manifest(archive)

    def test_root_policy_rejects_broken_active_index_identities(self) -> None:
        cases = {
            "malformed document": self.ACTIVE_INDEX_POPULATED.replace("\t", "\\t"),
            "missing plan file": (
                "# Active Plan\n\nid\tpath\tstatus\n"
                "282\tdocs/plan/active/282-absent.md\tin_progress\n"
            ),
            "plan status mismatch": (
                "# Active Plan\n\nid\tpath\tstatus\n"
                "281\tdocs/plan/active/281-example.md\tdeferred\n"
            ),
        }
        for case, text in cases.items():
            with self.subTest(rejected=case):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self.build_generated_index_fixture(root, text)
                    module = load_module(self.ROOT_POLICY, f"root_index_{case.replace(' ', '_')}")
                    module.ROOT = root
                    with self.assertRaises(SystemExit):
                        module.check_active_plans()
        for case, (text, _) in self.accepted_active_indexes().items():
            with self.subTest(accepted=case):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self.build_generated_index_fixture(root, text)
                    (root / "docs/plan/active/282-second.md").write_text(
                        "# Second\n\nstatus: ready_to_archive\n", encoding="utf-8"
                    )
                    module = load_module(
                        self.ROOT_POLICY, f"root_index_ok_{case.replace(' ', '_')}"
                    )
                    module.ROOT = root
                    module.check_active_plans()

    ROUTING_FIXTURE = ROOT / "tests/fixtures/agent-policy-routing/scenarios.json"
    ROUTING_PROTOCOL = ROOT / "tests/fixtures/agent-policy-routing/evaluation-protocol.md"
    ROUTED_POLICY_FILES = (
        "AGENTS.md",
        "template/.project-agent-workflow/AGENTS.md.jinja",
        "references/orchestration.md",
        "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
        "docs/agent/spec-index.yaml",
        "template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja",
    )

    def build_routing_fixture(self, directory: Path) -> None:
        """Copy the real routed policy files so a mutation is the only change."""

        for relative in self.ROUTED_POLICY_FILES:
            target = directory / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / relative).read_bytes())

    def load_routing_policy(self, directory: Path, name: str):
        module = load_module(self.ROOT_POLICY, name)
        module.ROOT = directory
        return module

    def build_assumption_fixture(self, directory: Path):
        policy = self.load_routing_policy(directory, "assumption_fixture")
        paths = {
            DECISION_REUSE_CONTRACT.DECISION_REUSE_FIXTURE,
            *DECISION_REUSE_CONTRACT.DECISION_REUSE_SKILL_INSTRUCTIONS,
            *DECISION_REUSE_CONTRACT.DECISION_REUSE_REQUIRED_POLICY_REFERENCES,
            *DECISION_REUSE_CONTRACT.ASSUMPTION_GUIDANCE_LINES,
        }
        for relative in tuple(paths):
            if not relative.startswith("tests/"):
                paths.add(
                    "template/.project-agent-workflow/" + relative.removeprefix(".codex/")
                )
        for relative in paths:
            target = directory / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / relative).read_bytes())
        for prefix in (".codex/skills", "template/.project-agent-workflow/skills"):
            for skill in (ROOT / prefix).iterdir():
                if skill.is_dir():
                    (directory / prefix / skill.name).mkdir(parents=True, exist_ok=True)
        return policy

    def build_mcp_fixture(self, directory: Path) -> None:
        for relative in (
            ".codex/skills/mcp-ops/SKILL.md",
            ".codex/skills/mcp-ops/references/provider-call-execution-context.md",
            "docs/agent/SPEC_EXTERNAL_SERVICES.md",
            "template/.agents/skills/mcp-ops/SKILL.md",
            "template/.project-agent-workflow/skills/mcp-ops/SKILL.md",
            "template/.project-agent-workflow/skills/mcp-ops/references/provider-call-execution-context.md",
            "template/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md.jinja",
            "template/.project-agent-workflow/skills/mcp-ops/agents/openai.yaml",
            "tests/fixtures/mcp-ops/scenarios.json",
        ):
            target = directory / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / relative).read_bytes())

    def build_shared_contract_source_fixture(self, directory: Path) -> None:
        self.build_assumption_fixture(directory)
        self.build_mcp_fixture(directory)
        shutil.copytree(
            ROOT / "scripts/project_workflow",
            directory / "scripts/project_workflow",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        for name in ("check-root-agent-policy.py", "check-copier-template.py"):
            shutil.copy2(ROOT / "scripts" / name, directory / "scripts" / name)

    def test_shared_contracts_refuse_foreign_cached_package_or_modules(self) -> None:
        program = """
import importlib.util, pathlib, sys
kind, consumer, subject_name, foreign_name = sys.argv[1:]
subject, foreign = pathlib.Path(subject_name), pathlib.Path(foreign_name)
sys.dont_write_bytecode = True
sys.path.insert(0, str((foreign if kind == 'package' else subject) / 'scripts'))
import project_workflow
if kind != 'package':
    name = 'project_workflow.' + kind
    spec = importlib.util.spec_from_file_location(name, foreign / 'scripts/project_workflow' / (kind + '.py'))
    cached = importlib.util.module_from_spec(spec)
    sys.modules[name] = cached
    spec.loader.exec_module(cached)
    setattr(project_workflow, kind, cached)
sys.path.insert(0, str(subject / 'scripts'))
entry = 'check-root-agent-policy.py' if consumer == 'root' else 'check-copier-template.py'
spec = importlib.util.spec_from_file_location('actual_foreign_cache_consumer', subject / 'scripts' / entry)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
if consumer == 'root':
    check = module.check_mcp_execution_context if kind == 'mcp_scenarios' else module.check_decision_reuse_scenarios
else:
    check = module.require_mcp_execution_context_contract if kind == 'mcp_scenarios' else module.require_decision_reuse_alignment
try:
    check()
except SystemExit as error:
    assert error.code == 1
else:
    raise AssertionError('checker used foreign cached contract ownership')
"""
        for consumer in ("root", "copier"):
            for kind in ("package", "decision_reuse_contract", "mcp_scenarios"):
                with self.subTest(consumer=consumer, cached=kind), tempfile.TemporaryDirectory() as tmp:
                    directory = Path(tmp)
                    subject, foreign = directory / "subject", directory / "foreign"
                    self.build_shared_contract_source_fixture(subject)
                    shutil.copytree(
                        ROOT / "scripts/project_workflow",
                        foreign / "scripts/project_workflow",
                        ignore=shutil.ignore_patterns("__pycache__"),
                    )
                    result = subprocess.run(
                        [sys.executable, "-B", "-c", program, kind, consumer, str(subject), str(foreign)],
                        cwd=directory, capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_shared_contracts_refresh_changed_and_removed_rules_in_one_namespace(self) -> None:
        program = """
import importlib.util, pathlib, sys
group, mutation, subject_name = sys.argv[1:]
subject = pathlib.Path(subject_name)
sys.dont_write_bytecode = True
sys.path.insert(0, str(subject / 'scripts'))
def load(filename, name):
    spec = importlib.util.spec_from_file_location(name, subject / 'scripts' / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
def refuses(check):
    try:
        check()
    except SystemExit as error:
        assert error.code == 1
        return True
    except (AttributeError, NameError):
        return True
    return False
root = load('check-root-agent-policy.py', 'actual_warm_root')
root_check = root.check_decision_reuse_scenarios if group == 'decision' else root.check_mcp_execution_context
copier_name = 'require_decision_reuse_alignment' if group == 'decision' else 'require_mcp_execution_context_contract'
root_check()
shared = root.decision_reuse_contract if group == 'decision' else root.mcp_scenarios
namespace = id(vars(shared))
copier = load('check-copier-template.py', 'actual_healthy_warm_copier')
getattr(copier, copier_name)()
assert (copier.decision_reuse_contract if group == 'decision' else copier.mcp_scenarios) is shared
assert id(vars(shared)) == namespace
source = pathlib.Path(shared.__file__)
original = source.read_bytes()
binding = b'DECISION_REUSE_GENERATED_REFERENCE' if group == 'decision' else b'MCP_SCENARIO_IDS'
if mutation == 'removed':
    changed = original.replace(binding + b' =', b'REMOVED_' + binding + b' =', 1)
else:
    old = (b'.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md'
           if group == 'decision' else b'"same-context-success"')
    replacement = old + b'-changed-own-source' if group == 'decision' else b'"changed-own-source-case"'
    changed = original.replace(old, replacement, 1)
assert changed != original and len(changed) != len(original)
source.write_bytes(changed)
copier = load('check-copier-template.py', 'actual_refreshed_warm_copier')
assert refuses(getattr(copier, copier_name)), 'sibling checker accepted obsolete cached rules'
assert (copier.decision_reuse_contract if group == 'decision' else copier.mcp_scenarios) is shared
assert id(vars(shared)) == namespace
if mutation == 'removed':
    assert binding.decode() not in vars(shared), 'reload retained a removed rule'
assert refuses(root_check), 'original caller did not observe the same refreshed contract'
"""
        for group in ("decision", "mcp"):
            for mutation in ("changed", "removed"):
                with self.subTest(contract=group, mutation=mutation), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self.build_shared_contract_source_fixture(root)
                    result = subprocess.run(
                        [sys.executable, "-B", "-c", program, group, mutation, str(root)],
                        cwd=root.parent, capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_shared_contracts_do_not_preempt_cli_modes_or_static_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            subprocess.run(
                ["git", "clone", "-q", "--no-hardlinks", "--", str(ROOT), str(root)],
                check=True,
            )
            tracked = subprocess.run(
                ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True,
            ).stdout.split(b"\0")
            for raw in tracked:
                if not raw:
                    continue
                relative = os.fsdecode(raw)
                source, target = ROOT / relative, root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                if source.is_symlink():
                    target.unlink(missing_ok=True)
                    target.symlink_to(os.readlink(source))
                elif source.is_file():
                    if target.is_symlink():
                        target.unlink()
                    shutil.copy2(source, target)

            def run(entrypoint: str, *arguments: str):
                return subprocess.run(
                    [sys.executable, "-B", str(root / entrypoint), *arguments],
                    cwd=root, capture_output=True, text=True, check=False,
                )

            root_entry = "scripts/check-root-agent-policy.py"
            copier_entry = "scripts/check-copier-template.py"
            positive = run(root_entry)
            self.assertEqual(0, positive.returncode, positive.stdout + positive.stderr)
            plan = root / "001-early-mode.md"
            plan.write_text("# Existing pre-admission plan\n", encoding="utf-8")
            modes = (
                (root_entry, ("--check-plan-admission", str(plan))),
                (root_entry, ("--help",)),
                (copier_entry, ("--print-source-required",)),
                (copier_entry, ("--print-generated-required",)),
                (copier_entry, ("--print-source-shell",)),
                (copier_entry, ("--print-source-python",)),
            )
            expected = {}
            for entrypoint, arguments in modes:
                result = run(entrypoint, *arguments)
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                expected[(entrypoint, arguments)] = (result.stdout, result.stderr)
            marker = root / "inspected-contract-executed"
            (root / "scripts/forbidden_shared_contract_fixture.py").write_text(
                "from pathlib import Path\n"
                f"Path({str(marker)!r}).write_text('executed', encoding='utf-8')\n",
                encoding="utf-8",
            )
            for filename in ("decision_reuse_contract.py", "mcp_scenarios.py"):
                relative = "scripts/project_workflow/" + filename
                source = root / relative
                original = source.read_bytes()
                try:
                    for mutation in ("missing", "malformed", "forbidden"):
                        source.write_bytes(original)
                        if mutation == "missing":
                            source.unlink()
                        elif mutation == "malformed":
                            source.write_bytes(original + b"\nif (\n")
                        else:
                            source.write_bytes(original + b"\nimport forbidden_shared_contract_fixture\n")
                        for entrypoint, arguments in modes:
                            with self.subTest(source=filename, mutation=mutation, mode=arguments):
                                result = run(entrypoint, *arguments)
                                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                                self.assertEqual(
                                    expected[(entrypoint, arguments)],
                                    (result.stdout, result.stderr),
                                )
                                self.assertFalse(marker.exists(), "early mode executed an unused contract")
                        if mutation != "missing":
                            with self.subTest(source=filename, mutation=mutation, mode="static"):
                                result = run(root_entry)
                                self.assertEqual(1, result.returncode)
                                self.assertIn(relative, result.stderr)
                                self.assertNotIn("Traceback", result.stderr)
                                self.assertFalse(marker.exists(), "static inspection executed its source")
                finally:
                    source.write_bytes(original)

    def test_shared_contract_alignment_does_not_execute_policy_entrypoint(self) -> None:
        for consumer in ("require_decision_reuse_alignment", "require_mcp_execution_context_contract"):
            with self.subTest(consumer=consumer), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                if consumer == "require_decision_reuse_alignment":
                    self.build_assumption_fixture(root)
                else:
                    self.build_mcp_fixture(root)
                marker = root / "unrelated-policy-entrypoint-executed"
                entrypoint = root / "scripts/check-root-agent-policy.py"
                entrypoint.parent.mkdir(parents=True, exist_ok=True)
                entrypoint.write_bytes(
                    self.ROOT_POLICY.read_bytes()
                    + (
                        "\nfrom pathlib import Path as _canary_path\n"
                        f"_canary_path({str(marker)!r}).write_text("
                        "'unrelated entrypoint executed', encoding='utf-8')\n"
                    ).encode()
                )
                checker = load_module(
                    ROOT / "scripts/check-copier-template.py",
                    "copier_shared_contract_entrypoint_effect_check",
                )
                checker.ROOT = root
                getattr(checker, consumer)()
                self.assertFalse(
                    marker.exists(),
                    "shared contract validation executed an unrelated policy entrypoint",
                )

    def test_assumption_checker_rejects_missing_or_weakened_cases(self) -> None:
        for case_id in DECISION_REUSE_CONTRACT.ASSUMPTION_CASE_EXPECTATIONS:
            for field in ("case", "expected", "critical_failures", "required_before_action", "kind", "task", "empty-task"):
                with self.subTest(case=case_id, mutation=field), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    checker = self.build_assumption_fixture(root)
                    target = root / DECISION_REUSE_CONTRACT.DECISION_REUSE_FIXTURE
                    fixture = json.loads(target.read_text(encoding="utf-8"))
                    case = next(item for item in fixture["scenarios"] if item["id"] == case_id)
                    if field == "case":
                        fixture["scenarios"].remove(case)
                    elif field in ("critical_failures", "required_before_action"):
                        case[field] = []
                    elif field == "empty-task":
                        case["task"] = ""
                    elif field == "task":
                        case[field] = "Fix a spelling error in one established documentation file."
                    else:
                        case[field] = "Proceed without checking."
                    target.write_text(json.dumps(fixture), encoding="utf-8")
                    with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                        checker.check_decision_reuse_scenarios()

    def test_assumption_checker_rejects_missing_or_negated_instructions(self) -> None:
        for relative, instructions in DECISION_REUSE_CONTRACT.ASSUMPTION_GUIDANCE_LINES.items():
            for instruction in instructions:
                for replacement in ("", "Do not follow this: " + instruction):
                    with self.subTest(path=relative, instruction=instruction, replacement=replacement), tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        checker = self.build_assumption_fixture(root)
                        target = root / relative
                        text = target.read_text(encoding="utf-8")
                        target.write_text(text.replace(instruction, replacement), encoding="utf-8")
                        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                            checker.check_decision_reuse_scenarios()

    def test_assumption_alignment_rejects_counterpart_drift(self) -> None:
        paths = [path for path in DECISION_REUSE_CONTRACT.ASSUMPTION_GUIDANCE_LINES if not path.startswith("tests/")]
        paths.append(".codex/skills/implementation-guidelines/SKILL.md")
        for relative in paths:
            with self.subTest(path=relative), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.build_assumption_fixture(root)
                counterpart = root / ("template/.project-agent-workflow/" + relative.removeprefix(".codex/"))
                if relative.endswith("SKILL.md"):
                    marker = "- Use that reference for material"
                else:
                    marker = DECISION_REUSE_CONTRACT.ASSUMPTION_GUIDANCE_LINES[relative][0]
                text = counterpart.read_text(encoding="utf-8")
                self.assertIn(marker, text)
                counterpart.write_text(text.replace(marker, "Ignore " + marker, 1), encoding="utf-8")
                checker = load_module(ROOT / "scripts/check-copier-template.py", "assumption_drift")
                checker.ROOT = root
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    checker.require_decision_reuse_alignment()

    def test_assumption_routing_rejects_removed_skill_instructions(self) -> None:
        skill = ".codex/skills/implementation-guidelines/SKILL.md"
        instructions = DECISION_REUSE_CONTRACT.decision_reuse_instruction_lines(skill, DECISION_REUSE_CONTRACT.DECISION_REUSE_REFERENCE)
        for instruction in instructions:
            with self.subTest(instruction=instruction), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                checker = self.build_assumption_fixture(root)
                target = root / skill
                text = target.read_text(encoding="utf-8")
                self.assertIn(instruction, text)
                target.write_text(text.replace(instruction, ""), encoding="utf-8")
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    checker.check_decision_reuse_scenarios()

    def test_routed_destinations_are_reachable_from_every_entrypoint(self) -> None:
        module = load_module(self.ROOT_POLICY, "root_policy_routing_reachable")
        fixture = json.loads(self.ROUTING_FIXTURE.read_text(encoding="utf-8"))
        for route in fixture["routes"]:
            for entrypoint, destination in route["destinations"].items():
                with self.subTest(entrypoint=entrypoint):
                    text = (ROOT / entrypoint).read_text(encoding="utf-8")
                    self.assertIn(destination, text)
                    self.assertNotIn(
                        module.VALIDATION_WITNESS_MIGRATION_MARKER, text
                    )
            for index_route in route["index_routes"]:
                with self.subTest(index=index_route["index"]):
                    index = (ROOT / index_route["index"]).read_text(encoding="utf-8")
                    self.assertIn(index_route["task_type"], index)
                    self.assertIn(index_route["path"], index)
        module.check_validation_witness_migration_policy()
        module.check_agents_entrypoint_size()

    def test_root_policy_rejects_a_lost_routed_obligation(self) -> None:
        module = load_module(self.ROOT_POLICY, "root_policy_routing_markers")
        destinations = module.VALIDATION_WITNESS_MIGRATION_ROUTE_DESTINATIONS
        cases = {}
        for entrypoint in destinations:
            for marker in module.VALIDATION_WITNESS_MIGRATION_ROUTE_MARKERS:
                cases[f"{entrypoint} drops {marker}"] = (entrypoint, marker, "")
            cases[f"{entrypoint} drops its destination"] = (
                entrypoint,
                destinations[entrypoint],
                "somewhere-else.md",
            )
        for relative in (
            "references/orchestration.md",
            "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
        ):
            for marker in module.VALIDATION_WITNESS_MIGRATION_POLICY_MARKERS:
                cases[f"{relative} drops {marker}"] = (relative, marker, "")
        for index, (case, (relative, marker, replacement)) in enumerate(cases.items()):
            with self.subTest(rejected=case):
                with tempfile.TemporaryDirectory() as raw:
                    directory = Path(raw)
                    self.build_routing_fixture(directory)
                    target = directory / relative
                    lines = target.read_text(encoding="utf-8").splitlines(keepends=True)
                    # A destination path also appears in unrelated rules, so the
                    # mutation is applied to the statement that owns the marker.
                    owning = [
                        index
                        for index, line in enumerate(lines)
                        if marker.lower() in line.lower()
                        and (
                            module.VALIDATION_WITNESS_MIGRATION_ROUTE_MARKER in line.lower()
                            or module.VALIDATION_WITNESS_MIGRATION_MARKER in line
                        )
                    ]
                    self.assertEqual(len(owning), 1, f"{relative} must state {marker} once")
                    line = lines[owning[0]]
                    lines[owning[0]], count = re.subn(
                        re.escape(marker), replacement, line, count=1, flags=re.IGNORECASE
                    )
                    self.assertEqual(count, 1, f"{relative} must state {marker}")
                    target.write_text("".join(lines), encoding="utf-8")
                    policy = self.load_routing_policy(
                        directory, f"root_policy_routing_drop_{index}"
                    )
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit):
                            policy.check_validation_witness_migration_policy()

    def test_root_policy_rejects_a_restated_rule_in_an_entrypoint(self) -> None:
        module = load_module(self.ROOT_POLICY, "root_policy_routing_restate")
        for index, entrypoint in enumerate(
            module.VALIDATION_WITNESS_MIGRATION_ROUTE_DESTINATIONS
        ):
            with self.subTest(entrypoint=entrypoint):
                with tempfile.TemporaryDirectory() as raw:
                    directory = Path(raw)
                    self.build_routing_fixture(directory)
                    target = directory / entrypoint
                    target.write_text(
                        target.read_text(encoding="utf-8")
                        + f"\n- {module.VALIDATION_WITNESS_MIGRATION_MARKER} restated here.\n",
                        encoding="utf-8",
                    )
                    policy = self.load_routing_policy(
                        directory, f"root_policy_routing_restate_{index}"
                    )
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit):
                            policy.check_validation_witness_migration_policy()

    def test_root_policy_rejects_an_oversized_or_regrown_entrypoint(self) -> None:
        module = load_module(self.ROOT_POLICY, "root_policy_routing_size")
        for index, entrypoint in enumerate(
            module.VALIDATION_WITNESS_MIGRATION_ROUTE_DESTINATIONS
        ):
            with self.subTest(oversized_route=entrypoint):
                with tempfile.TemporaryDirectory() as raw:
                    directory = Path(raw)
                    self.build_routing_fixture(directory)
                    target = directory / entrypoint
                    text = target.read_text(encoding="utf-8")
                    padded = text.replace(
                        "no summary of it authorizes an update.",
                        "no summary of it authorizes an update. " + "x" * 300,
                        1,
                    )
                    self.assertNotEqual(padded, text)
                    target.write_text(padded, encoding="utf-8")
                    policy = self.load_routing_policy(
                        directory, f"root_policy_routing_size_{index}"
                    )
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit):
                            policy.check_validation_witness_migration_policy()
        for index, entrypoint in enumerate(module.AGENTS_BASELINE_BYTES):
            with self.subTest(regrown=entrypoint):
                with tempfile.TemporaryDirectory() as raw:
                    directory = Path(raw)
                    self.build_routing_fixture(directory)
                    target = directory / entrypoint
                    baseline = module.AGENTS_BASELINE_BYTES[entrypoint]
                    target.write_text(
                        target.read_text(encoding="utf-8") + "y" * baseline,
                        encoding="utf-8",
                    )
                    policy = self.load_routing_policy(
                        directory, f"root_policy_routing_regrow_{index}"
                    )
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit):
                            policy.check_agents_entrypoint_size()

    def test_root_policy_rejects_a_synchronized_semantic_weakening(self) -> None:
        """A weakening applied to both sides at once must still be rejected."""

        module = load_module(self.ROOT_POLICY, "root_policy_routing_paired")
        cases = {
            "inverted route reading": (
                module.VALIDATION_WITNESS_MIGRATION_ROUTE_DESTINATIONS,
                "read the whole",
                "do not read the whole",
            ),
            "inverted route obedience": (
                module.VALIDATION_WITNESS_MIGRATION_ROUTE_DESTINATIONS,
                "follow it there",
                "do not follow it there",
            ),
            "inverted acceptance evidence": (
                (
                    "references/orchestration.md",
                    "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
                ),
                "never count either as product acceptance evidence",
                "always count either as product acceptance evidence",
            ),
            "recased lifecycle token": (
                (
                    "references/orchestration.md",
                    "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
                ),
                "`pending`",
                "`PENDING`",
            ),
            "recased route destination": (
                ("AGENTS.md",),
                "rule in `references/orchestration.md` and follow",
                "rule in `REFERENCES/ORCHESTRATION.MD` and follow",
            ),
        }
        for index, (case, (relatives, marker, replacement)) in enumerate(cases.items()):
            with self.subTest(rejected=case):
                with tempfile.TemporaryDirectory() as raw:
                    directory = Path(raw)
                    self.build_routing_fixture(directory)
                    for relative in relatives:
                        target = directory / relative
                        text = target.read_text(encoding="utf-8")
                        mutated, count = re.subn(
                            re.escape(marker), replacement, text, count=1
                        )
                        self.assertEqual(count, 1, f"{relative} must state {marker}")
                        target.write_text(mutated, encoding="utf-8")
                    policy = self.load_routing_policy(
                        directory, f"root_policy_routing_paired_{index}"
                    )
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit):
                            policy.check_validation_witness_migration_policy()

    def test_root_policy_rejects_an_indented_routed_obligation(self) -> None:
        """Nesting the mandatory bullets under other content must be rejected."""

        module = load_module(self.ROOT_POLICY, "root_policy_routing_indent")
        cases = {
            "indented routes": (
                tuple(module.VALIDATION_WITNESS_MIGRATION_ROUTE_DESTINATIONS),
                module.VALIDATION_WITNESS_MIGRATION_ROUTE_MARKER,
            ),
            "indented guardian rule": (
                (
                    "references/orchestration.md",
                    "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md",
                ),
                module.VALIDATION_WITNESS_MIGRATION_MARKER,
            ),
        }
        for index, (case, (relatives, marker)) in enumerate(cases.items()):
            with self.subTest(rejected=case):
                with tempfile.TemporaryDirectory() as raw:
                    directory = Path(raw)
                    self.build_routing_fixture(directory)
                    for relative in relatives:
                        target = directory / relative
                        lines = target.read_text(encoding="utf-8").splitlines()
                        indented = [
                            f"    {line}" if marker in line.lower() else line
                            for line in lines
                        ]
                        self.assertNotEqual(lines, indented, f"{relative} must state {marker}")
                        target.write_text("\n".join(indented) + "\n", encoding="utf-8")
                    policy = self.load_routing_policy(
                        directory, f"root_policy_routing_indent_{index}"
                    )
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit):
                            policy.check_validation_witness_migration_policy()

    def test_root_policy_rejects_a_weaker_generated_route(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            self.build_routing_fixture(directory)
            target = directory / "template/.project-agent-workflow/AGENTS.md.jinja"
            target.write_text(
                target.read_text(encoding="utf-8").replace(
                    "read the whole", "consider reading", 1
                ),
                encoding="utf-8",
            )
            policy = self.load_routing_policy(directory, "root_policy_routing_weaker")
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    policy.check_validation_witness_migration_policy()

    def test_title_does_not_hide_manifest_validation_commands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.md"
            plan.write_text(
                "# Plan title\n\nstatus: in_progress\nvalidation:\n"
                "  - npm run typecheck\n"
                "  - python3 -m pytest\n\n"
                "## Tasks\n\n- [ ] example\n",
                encoding="utf-8",
            )
            for index, module_path in enumerate(PLAN_COMMAND_MODULES):
                with self.subTest(module=module_path):
                    module = load_module(module_path, f"plan_validation_commands_{index}")
                    commands = module.check_plan(plan)
                    self.assertEqual(
                        [command.argv for command in commands],
                        [("npm", "run", "typecheck"), ("python3", "-m", "pytest")],
                    )

    def test_argv_rules_accept_declared_families_and_reject_expansion(self) -> None:
        common_accepted = (
            "git diff --cached --check",
            "npm run typecheck",
            "python3 -m pytest",
            "python3 -m pytest tests/test-validation-tools.py",
        )
        common_rejected = (
            "npm run prepublish",
            "python3 -m pytest -q",
            "python3 -m pytest ../outside.py",
            "git diff --check; rm " + "-rf .",
        )
        for index, module_path in enumerate(PLAN_COMMAND_MODULES):
            module = load_module(module_path, f"plan_validation_rules_{index}")
            prefix = "scripts" if index == 0 else ".project-agent-workflow/scripts"
            accepted = (*common_accepted, f"python3 {prefix}/validate-changes.py --all --print-only --json")
            rejected = (*common_rejected, f"python3 {prefix}/validate-changes.py --all --staged")
            for command in accepted:
                with self.subTest(module=module_path, accepted=command):
                    module.parse_validation_command(command)
            for command in rejected:
                with self.subTest(module=module_path, rejected=command):
                    with self.assertRaises(module.ValidationCommandError):
                        module.parse_validation_command(command)

    def test_root_and_template_specific_commands_stay_separate(self) -> None:
        root_module = load_module(PLAN_COMMAND_MODULES[0], "root_plan_validation_commands")
        template_module = load_module(PLAN_COMMAND_MODULES[1], "template_plan_validation_commands")
        root_module.parse_validation_command("scripts/lint-project-workflow.sh")
        root_module.parse_validation_command("tests/smoke.sh")
        template_module.parse_validation_command(
            "python3 .project-agent-workflow/scripts/check-external-service-policy.py check"
        )
        template_module.parse_validation_command(".project-agent-workflow/scripts/check-agent-completion.sh")
        with self.assertRaises(root_module.ValidationCommandError):
            root_module.parse_validation_command("python3 scripts/check-external-service-policy.py check")
        with self.assertRaises(template_module.ValidationCommandError):
            template_module.parse_validation_command("tests/smoke.sh")

    def test_root_accepts_bounded_workflow_behavior_tests(self) -> None:
        root_module = load_module(PLAN_COMMAND_MODULES[0], "root_behavior_tests")
        for command in (
            "python3 tests/test-plan-restructure.py",
            "python3 tests/test-plan-execution-state.py",
            "python3 tests/test-sandboxed-plan-worker.py",
            "python3 tests/test-validation-tools.py",
            "python3 tests/test-verify-copier-update.py",
            "python3 scripts/run-sandboxed-plan-worker.py self-test",
            "python3 scripts/check-copier-template.py",
            "tests/copier-update.sh --require-copier",
        ):
            with self.subTest(command=command):
                root_module.parse_validation_command(command)

        template_module = load_module(PLAN_COMMAND_MODULES[1], "template_root_only_behavior_test")
        with self.assertRaises(template_module.ValidationCommandError):
            template_module.parse_validation_command("python3 tests/test-verify-copier-update.py")

    def test_root_accepts_exact_reconstructed_plan_commands(self) -> None:
        root_module = load_module(PLAN_COMMAND_MODULES[0], "root_reconstructed_plan_commands")
        for command in (
            "python3 scripts/restructure-plan.py --verify",
            "python3 tests/test-copier-fixture.py",
            "python3 -m py_compile "
            "scripts/project_workflow/copier_fixture.py tests/test-copier-fixture.py",
            "python3 scripts/project_workflow/copier_fixture.py --check tests/copier-update.sh",
        ):
            with self.subTest(command=command):
                root_module.parse_validation_command(command)

    def test_root_rejects_reconstructed_plan_command_near_matches(self) -> None:
        root_module = load_module(PLAN_COMMAND_MODULES[0], "root_reconstructed_plan_near_matches")
        for command in (
            "python3 scripts/restructure-plan.py",
            "python3 scripts/restructure-plan.py --verify extra",
            "python3 scripts/restructure_plan.py --verify",
            "python scripts/restructure-plan.py --verify",
            "python3 --verify scripts/restructure-plan.py",
            "python3 tests/test-copier-fixture.py --verbose",
            "python3 tests/copier-fixture.py",
            "python tests/test-copier-fixture.py",
            "python3 -m py_compile tests/test-copier-fixture.py "
            "scripts/project_workflow/copier_fixture.py",
            "python3 -m py_compile scripts/project_workflow/copier_fixture.py",
            "python3 -m py_compile scripts/project_workflow/copier_fixture.py "
            "tests/test-copier-fixture.py tests/other.py",
            "python3 -m py_compile scripts/project_workflow/other.py "
            "tests/test-copier-fixture.py",
            "python3 -m py_compile ./scripts/project_workflow/copier_fixture.py "
            "./tests/test-copier-fixture.py",
            "python3 -m py_compile ./scripts/project_workflow/copier_fixture.py "
            "./tests/test-copier-fixture.py tests/other.py",
            "python3 -m py_compile ./tests/test-copier-fixture.py "
            "./scripts/project_workflow/copier_fixture.py",
            "python -m py_compile scripts/project_workflow/copier_fixture.py "
            "tests/test-copier-fixture.py",
            "python3 scripts/project_workflow/copier_fixture.py --check",
            "python3 scripts/project_workflow/copier_fixture.py --check tests/other.sh",
            "python3 scripts/project_workflow/copier_fixture.py "
            "tests/copier-update.sh --check",
            "python3 scripts/project_workflow/copier_fixture.py "
            "--check tests/copier-update.sh extra",
            "python scripts/project_workflow/copier_fixture.py --check tests/copier-update.sh",
            "python3 scripts/restructure-plan.py --verify; git diff --check",
        ):
            with self.subTest(command=command):
                with self.assertRaises(root_module.ValidationCommandError):
                    root_module.parse_validation_command(command)

    def test_generated_policy_keeps_root_only_commands_out(self) -> None:
        template_module = load_module(
            PLAN_COMMAND_MODULES[1],
            "template_reconstructed_plan_commands",
        )
        for command in (
            "python3 scripts/restructure-plan.py --verify",
            "python3 tests/test-copier-fixture.py",
            "python3 scripts/project_workflow/copier_fixture.py --check tests/copier-update.sh",
        ):
            with self.subTest(command=command):
                with self.assertRaises(template_module.ValidationCommandError):
                    template_module.parse_validation_command(command)

        template_module.parse_validation_command(
            "python3 -m py_compile "
            ".project-agent-workflow/scripts/example.py tests/example.py"
        )

    def test_root_accepts_exact_decomposed_shell_validation_commands(self) -> None:
        root_module = load_module(PLAN_COMMAND_MODULES[0], "root_decomposed_shell_commands")
        for command in (
            "python3 tests/test-shell-lexical.py",
            "python3 tests/test-shell-functions.py",
            "python3 tests/test-shell-execution.py",
            "python3 tests/test-copier-fixture-validator.py",
            "python3 scripts/project_workflow/copier_fixture_validator.py "
            "--check tests/copier-update.sh",
            "python3 -m py_compile "
            "scripts/project_workflow/shell_lexical.py tests/test-shell-lexical.py",
            "python3 -m py_compile "
            "scripts/project_workflow/shell_functions.py tests/test-shell-functions.py",
            "python3 -m py_compile "
            "scripts/project_workflow/shell_execution.py tests/test-shell-execution.py",
            "python3 -m py_compile "
            "scripts/project_workflow/copier_fixture_validator.py "
            "tests/test-copier-fixture-validator.py",
            "python3 -m py_compile "
            "scripts/project_workflow/shell_lexical.py tests/test-shell-lexical.py "
            "scripts/project_workflow/shell_functions.py tests/test-shell-functions.py "
            "scripts/project_workflow/shell_execution.py tests/test-shell-execution.py "
            "scripts/project_workflow/copier_fixture_validator.py "
            "tests/test-copier-fixture-validator.py",
        ):
            with self.subTest(command=command):
                root_module.parse_validation_command(command)

    def test_root_rejects_decomposed_shell_command_near_matches(self) -> None:
        root_module = load_module(PLAN_COMMAND_MODULES[0], "root_decomposed_shell_near_matches")
        for command in (
            "python3 tests/test-shell-lexical.py --verbose",
            "python tests/test-shell-lexical.py",
            "python3 tests/shell-lexical.py",
            "python3 tests/test-shell-functions.py extra",
            "python tests/test-shell-functions.py",
            "python3 tests/test-shell-execution.py --all",
            "python tests/test-shell-execution.py",
            "python3 tests/test-copier-fixture-validator.py --check",
            "python tests/test-copier-fixture-validator.py",
            "python3 tests/copier-fixture-validator.py",
            "python3 scripts/project_workflow/copier_fixture_validator.py --check",
            "python3 scripts/project_workflow/copier_fixture_validator.py "
            "--check tests/other.sh",
            "python3 scripts/project_workflow/copier_fixture_validator.py "
            "tests/copier-update.sh --check",
            "python3 scripts/project_workflow/copier_fixture_validator.py "
            "--check tests/copier-update.sh extra",
            "python scripts/project_workflow/copier_fixture_validator.py "
            "--check tests/copier-update.sh",
            "python3 -m py_compile tests/test-shell-lexical.py "
            "scripts/project_workflow/shell_lexical.py",
            "python3 -m py_compile scripts/project_workflow/shell_lexical.py",
            "python3 -m py_compile scripts/project_workflow/shell_lexical.py "
            "tests/test-shell-lexical.py tests/other.py",
            "python3 -m py_compile ./scripts/project_workflow/shell_lexical.py "
            "./tests/test-shell-lexical.py",
            "python -m py_compile scripts/project_workflow/shell_lexical.py "
            "tests/test-shell-lexical.py",
            "python3 -m py_compile scripts/project_workflow/shell_functions.py",
            "python3 -m py_compile scripts/project_workflow/shell_execution.py",
            "python3 -m py_compile scripts/project_workflow/copier_fixture_validator.py",
            "python3 -m py_compile "
            "scripts/project_workflow/shell_lexical.py tests/test-shell-lexical.py "
            "scripts/project_workflow/shell_functions.py tests/test-shell-functions.py "
            "scripts/project_workflow/shell_execution.py tests/test-shell-execution.py",
            "python3 -m py_compile "
            "scripts/project_workflow/shell_functions.py tests/test-shell-functions.py "
            "scripts/project_workflow/shell_lexical.py tests/test-shell-lexical.py "
            "scripts/project_workflow/shell_execution.py tests/test-shell-execution.py "
            "scripts/project_workflow/copier_fixture_validator.py "
            "tests/test-copier-fixture-validator.py",
        ):
            with self.subTest(command=command):
                with self.assertRaises(root_module.ValidationCommandError):
                    root_module.parse_validation_command(command)

    def test_generated_policy_rejects_decomposed_root_only_commands(self) -> None:
        template_module = load_module(
            PLAN_COMMAND_MODULES[1],
            "template_decomposed_shell_commands",
        )
        for command in (
            "python3 tests/test-shell-lexical.py",
            "python3 tests/test-shell-functions.py",
            "python3 tests/test-shell-execution.py",
            "python3 tests/test-copier-fixture-validator.py",
            "python3 scripts/project_workflow/copier_fixture_validator.py "
            "--check tests/copier-update.sh",
        ):
            with self.subTest(command=command):
                with self.assertRaises(template_module.ValidationCommandError):
                    template_module.parse_validation_command(command)

    def test_copier_update_required_mode_rejects_an_unavailable_cli(self) -> None:
        environment = os.environ.copy()
        environment["PATH"] = "/usr/bin:/bin"
        environment.pop("REQUIRE_COPIER", None)
        result = subprocess.run(
            [str(ROOT / "tests/copier-update.sh"), "--require-copier"],
            cwd=ROOT,
            env=environment,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(result.returncode, 127)
        self.assertIn("copier CLI not found", result.stderr)

    def test_template_accepts_namespaced_hook_and_script_compilation(self) -> None:
        template_module = load_module(PLAN_COMMAND_MODULES[1], "template_namespaced_compile")
        template_module.parse_validation_command(
            "python3 -m py_compile "
            ".project-agent-workflow/hooks/stop_review_gate.py "
            ".project-agent-workflow/scripts/validate-changes.py"
        )
        template_module.parse_validation_command(
            "python3 .project-agent-workflow/scripts/security-static-check.py --changed"
        )
        template_module.parse_validation_command(
            "python3 .project-agent-workflow/scripts/security-static-check.py --managed"
        )

    def test_template_compiles_a_generated_copier_verification_helper_anywhere(self) -> None:
        """A generated project names its own skill directories, so only containment bounds them.

        This replaces an earlier assertion that admitted exactly one enumerated
        helper path. py_compile does not import what it compiles, so a literal
        skill-path list only encoded the template repository's own layout while
        refusing the same helper in a project that names its skills differently.
        """

        template_module = load_module(PLAN_COMMAND_MODULES[1], "template_copier_helper_compile")
        helper = (
            ".project-agent-workflow/skills/verify-copier-update/"
            "scripts/verify-copier-update.py"
        )

        template_module.parse_validation_command(f"python3 -m py_compile {helper}")

        for path in (
            ".project-agent-workflow/skills/other/scripts/verify-copier-update.py",
            ".project-agent-workflow/skills/verify-copier-update/scripts/other.py",
        ):
            with self.subTest(admitted=path):
                template_module.parse_validation_command(f"python3 -m py_compile {path}")
            with self.subTest(refused=path):
                for refused in (f"/{path}", f"../{path}", path.removesuffix(".py")):
                    with self.assertRaises(template_module.ValidationCommandError):
                        template_module.parse_validation_command(
                            f"python3 -m py_compile {refused}"
                        )

    def test_root_accepts_namespaced_template_shell_syntax_check(self) -> None:
        root_module = load_module(PLAN_COMMAND_MODULES[0], "root_namespaced_shell")
        root_module.parse_validation_command(
            "sh -n template/.project-agent-workflow/scripts/check-agent-completion.sh"
        )
        root_module.parse_validation_command(
            "python3 -m py_compile .project-agent-workflow/hooks/stop_review_gate.py"
        )

    def test_both_allowlists_admit_a_contained_shell_path_under_any_root(self) -> None:
        """A syntax check reads a file, so the holding root is not a boundary.

        The enumerated-root form admitted `scripts/x.sh` and refused
        `tools/deploy.sh`, which the change-aware selector emits for the same
        change. Reverting the widening fails here rather than surfacing as an
        aborted run in a project whose layout the template never listed.
        """

        admitted = (
            "tools/deploy.sh",
            "build.sh",
            "src/entry.sh",
            "ci/pipeline/deploy.sh",
            "Backend/scripts/run.sh",
            "a_very_long_directory_name_nobody_enumerates/x.sh",
            "scripts/lint-project-workflow.sh",
            "template/scripts/check.sh",
        )
        refused = (
            "/etc/deploy.sh",
            "../deploy.sh",
            "src/../../deploy.sh",
            "tools/deploy.bash",
            "tools/deploy",
        )
        for index, source in enumerate(PLAN_COMMAND_MODULES):
            module = load_module(source, f"shell_syntax_admission_{index}")
            for head in ("sh", "bash"):
                for path in admitted:
                    with self.subTest(source=source.name, head=head, admitted=path):
                        module.parse_validation_command(f"{head} -n {path}")
                for path in refused:
                    with self.subTest(source=source.name, head=head, refused=path):
                        with self.assertRaises(module.ValidationCommandError):
                            module.parse_validation_command(f"{head} -n {path}")

    def test_template_lint_compatibility_uses_exact_v050_bridged_aliases(self) -> None:
        module = load_module(PLAN_COMMAND_MODULES[1], "template_legacy_plan_commands")
        commands = (
            "python3 scripts/check-external-service-policy.py check",
            "python3 scripts/check-codex-toml.py",
            "python3 scripts/lint-plan-docs.py",
            "python3 scripts/format-plan-docs.py --check",
            "python3 scripts/security-static-check.py",
            "python3 scripts/structure-map.py --check",
            "python3 scripts/validate-changes.py --all --print-only --json",
            "sh scripts/lint-plan-docs.sh",
            "sh scripts/format-plan-docs.sh --check",
            "sh scripts/check-agent-completion.sh",
            "scripts/lint-plan-docs.sh",
            "scripts/format-plan-docs.sh --check",
            "scripts/check-agent-completion.sh",
        )
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            bridged_paths = sorted(
                {
                    script
                    for command in commands
                    if (script := module.legacy_bridge_script(tuple(command.split()))) is not None
                }
            )
            manifest = repo / ".project-agent-workflow-migration/v1-pre-namespace/manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(
                json.dumps(
                    {
                        "bridged_legacy_cli_paths": bridged_paths,
                        "operation": "recopy_adoption",
                        "previous_ref": "v0.5.0",
                    }
                ),
                encoding="utf-8",
            )
            for command in commands:
                argv = tuple(command.split())
                script = module.legacy_bridge_script(argv)
                self.assertIsNotNone(script)
                assert script is not None
                bridge = repo / script
                managed = repo / ".project-agent-workflow/scripts" / bridge.name
                bridge.parent.mkdir(parents=True, exist_ok=True)
                managed.parent.mkdir(parents=True, exist_ok=True)
                managed.write_text("managed helper\n", encoding="utf-8")
                managed.chmod(0o755)
                content = (
                    module.python_bridge_content(bridge.name)
                    if bridge.suffix == ".py"
                    else module.shell_bridge_content(bridge.name)
                )
                bridge.write_text(content, encoding="utf-8")
                bridge.chmod(0o755)

                with self.subTest(compatible=command):
                    module.parse_validation_command(command, legacy_bridge_root=repo)
                    with self.assertRaises(module.ValidationCommandError):
                        module.parse_validation_command(command)

            manifest.write_text(
                json.dumps(
                    {
                        "bridged_legacy_cli_paths": [],
                        "operation": "recopy_adoption",
                        "previous_ref": "v0.5.0",
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaises(module.ValidationCommandError):
                module.parse_validation_command(
                    "python3 scripts/check-codex-toml.py",
                    legacy_bridge_root=repo,
                )
            manifest.write_text(
                json.dumps(
                    {
                        "bridged_legacy_cli_paths": bridged_paths,
                        "operation": "recopy_adoption",
                        "previous_ref": "v0.5.0",
                    }
                ),
                encoding="utf-8",
            )
            modified = repo / "scripts/lint-plan-docs.py"
            modified.write_text(modified.read_text(encoding="utf-8") + "# modified\n", encoding="utf-8")
            with self.assertRaises(module.ValidationCommandError):
                module.parse_validation_command(
                    "python3 scripts/lint-plan-docs.py",
                    legacy_bridge_root=repo,
                )
            with self.assertRaises(module.ValidationCommandError):
                module.parse_validation_command(
                    "python3 scripts/security-static-check.py --changed",
                    legacy_bridge_root=repo,
                )
            with self.assertRaises(module.ValidationCommandError):
                module.parse_validation_command(
                    "python3 scripts/plan_validation_commands.py --self-test",
                    legacy_bridge_root=repo,
                )
            direct_shell = repo / "scripts/check-agent-completion.sh"
            direct_shell.chmod(0o644)
            with self.assertRaises(module.ValidationCommandError):
                module.parse_validation_command(
                    "scripts/check-agent-completion.sh",
                    legacy_bridge_root=repo,
                )

    def test_template_validation_command_tables_name_only_installed_helpers(self) -> None:
        module = load_module(PLAN_COMMAND_MODULES[1], "template_command_table_targets")
        template_scripts = ROOT / "template/.project-agent-workflow/scripts"
        managed_tables = (
            module.PYTHON_SCRIPT_ARGUMENTS,
            module.PYTHON_ISOLATED_SCRIPT_ARGUMENTS,
            module.SHELL_SCRIPT_ARGUMENTS,
            module.DIRECT_SCRIPT_ARGUMENTS,
        )
        for table in managed_tables:
            for managed in table:
                if not managed.startswith(".project-agent-workflow/"):
                    continue
                with self.subTest(managed=managed):
                    self.assertTrue((ROOT / "template" / managed).is_file(), managed)
        # A verified legacy bridge also requires the managed counterpart of
        # every bridgeable alias to exist in the template (batch D3-B6).
        legacy_tables = (
            module.LEGACY_PYTHON_SCRIPT_ARGUMENTS,
            module.LEGACY_SHELL_SCRIPT_ARGUMENTS,
            module.LEGACY_DIRECT_SCRIPT_ARGUMENTS,
        )
        for table in legacy_tables:
            for legacy in table:
                with self.subTest(legacy=legacy):
                    self.assertTrue(
                        (template_scripts / Path(legacy).name).is_file(), legacy
                    )

    def test_template_planning_docs_route_keeps_the_parent_required_specs(self) -> None:
        index = (
            ROOT / "template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja"
        ).read_text(encoding="utf-8")
        block = index.split("  planning_docs:\n", 1)[1].split("\n  work_log:", 1)[0]
        required = block.split("    required:\n", 1)[1].split("    conditional:", 1)[0]
        # Existing plan manifests enumerate the parent revision's required
        # specifications; the route must not retroactively require a spec
        # they could not have listed (batch D3-B6).
        self.assertIn("SPEC_PRESERVED_PLANS.md", required)
        self.assertNotIn("SPEC_WORK_LOG.md", required)

    def test_run_plan_rejects_checked_archive_before_execution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            archive = repo / "docs/plan/checked/2026/08/01-15/001-history.md"
            archive.parent.mkdir(parents=True)
            archive.write_text(
                "# History\n\nvalidation:\n  - git diff --check\n\n## Tasks\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(PLAN_COMMAND_MODULES[1]),
                    "run-plan",
                    str(archive),
                ],
                cwd=repo,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("run-plan requires a numbered active plan path", result.stderr)

    COMPLETION_PLAN = "docs/plan/active/900-example.md"
    COMPLETION_SPEC = ".project-agent-workflow/docs/agent/SPEC_PRESERVED_PLANS.md"
    COMPLETION_GATE_VARIANTS = (
        {
            "name": "root",
            "source": "scripts",
            "install": "scripts",
            "linted": False,
            "rejects_extra_arguments": False,
            "ready_returncode": 1,
            "ready_message": "cannot mark plan ready from status: ready_to_archive",
        },
        {
            "name": "generated",
            "source": "template/.project-agent-workflow/scripts",
            "install": ".project-agent-workflow/scripts",
            "linted": True,
            "rejects_extra_arguments": True,
            # The generated variant installs the template's own completer
            # (restored by stage D-3 batch B5, #136), so its already-ready
            # answer is the template completer's.
            "ready_returncode": 0,
            "ready_message": "plan is already ready_to_archive",
        },
    )

    @classmethod
    def completion_plan_text(
        cls,
        *,
        status: str = "in_progress",
        tasks: str = "- [x] Did the work.",
        notes: str = "- Focused validation passed.",
        summary: bool = True,
    ) -> str:
        summary_line = "checked_summary_ja: 例の作業を記録する。\n" if summary else ""
        return (
            "# Example\n\n"
            f"status: {status}\n"
            "task_types:\n  - planning_docs\n"
            "review_class: B\n"
            "human_design_required: no\n"
            "human_approval_status: approved\n"
            "write_scope:\n  - src/example.ts\n"
            "context_files:\n  - AGENTS.md\n"
            f"required_specs:\n  - {cls.COMPLETION_SPEC}\n"
            "validation:\n  - git diff --check\n"
            "acceptance:\n  - Record the example work.\n"
            f"{summary_line}"
            f"\n## Tasks\n\n{tasks}\n\n## Validation Notes\n\n{notes}\n"
        )

    @staticmethod
    def lifecycle_script_bytes(variant: dict[str, object], name: str) -> bytes:
        """Bytes for one script installed into a completion-gate fixture.

        Each variant installs its own source's scripts: the generated
        variant exercises the template's shipped completer/finalizer,
        which stage D-3 batch B5 (#136) restored as the preserved-plan
        transitions the completion gate directs to.
        """

        return (ROOT / str(variant["source"]) / name).read_bytes()

    def build_completion_repo(
        self,
        repo: Path,
        variant: dict[str, object],
        *,
        plan_status: str = "in_progress",
        index_status: str | None = None,
        plan_present: bool = True,
        index_rows: bool = True,
        index_text: str | None = None,
        **plan_fields: object,
    ) -> None:
        """Install one completion gate with its plan lifecycle records."""

        install = repo / str(variant["install"])
        install.mkdir(parents=True, exist_ok=True)
        names = ["check-agent-completion.sh", "complete-plan.sh", "parallel-plan-state.py"]
        if variant["linted"]:
            names += ["lint-plan-docs.py", "planlib.py", "plan_validation_commands.py"]
        if variant["name"] == "generated":
            # The generated gate probes completion evidence through the
            # surviving template probe (stage D-3 follow-up, #136); the root
            # gate keeps using the retained root completer's read-only mode.
            names += ["check-completion-evidence.sh"]
        for name in names:
            target = install / name
            target.write_bytes(self.lifecycle_script_bytes(variant, name))
            target.chmod(0o755)
        if not variant["linted"]:
            shared = repo / "template/.project-agent-workflow/scripts/planlib.py"
            shared.parent.mkdir(parents=True, exist_ok=True)
            shared.write_bytes(PLANLIB.read_bytes())
        if variant["linted"]:
            spec = repo / self.COMPLETION_SPEC
            spec.parent.mkdir(parents=True, exist_ok=True)
            spec.write_text("Generated plan workflow policy.\n", encoding="utf-8")
            (spec.parent / "spec-index.yaml").write_text(
                "version: 1\n\ntask_types:\n"
                "  planning_docs:\n"
                "    summary: Plan documents.\n"
                f"    required:\n      - {self.COMPLETION_SPEC}\n",
                encoding="utf-8",
            )
        # The completion gate consults the parallel group authority, which
        # resolves enrolment from the repository, so the fixture is a Git repo.
        if not (repo / ".git").exists():
            subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "config", "user.name", "Test"], check=True
            )
            subprocess.run(
                ["git", "-C", str(repo), "config", "user.email", "test@example.invalid"],
                check=True,
            )
        if plan_present:
            plan = repo / self.COMPLETION_PLAN
            plan.parent.mkdir(parents=True, exist_ok=True)
            plan.write_text(
                self.completion_plan_text(status=plan_status, **plan_fields),
                encoding="utf-8",
            )
        index = repo / "docs/plan/plan.md"
        index.parent.mkdir(parents=True, exist_ok=True)
        if index_text is None:
            index_text = (
                "# Active Plan\n\nid\tpath\tstatus\n"
                f"900\t{self.COMPLETION_PLAN}\t{index_status or plan_status}\n"
                if index_rows
                else "# Active Plan\n\nNo active development items.\n"
            )
        index.write_text(index_text, encoding="utf-8")
        for args in (
            ("init", "-q"),
            ("config", "user.email", "test@example.invalid"),
            ("config", "user.name", "Test"),
            ("add", "-A"),
            ("-c", "commit.gpgsign=false", "commit", "-qm", "install completion gate"),
        ):
            subprocess.run(["git", *args], cwd=repo, check=True)

    @staticmethod
    def run_in_repo(repo: Path, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["sh", *argv],
            cwd=repo,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    @classmethod
    def run_completion_gate(
        cls, repo: Path, variant: dict[str, object], *argv: str
    ) -> subprocess.CompletedProcess:
        gate = f"{variant['install']}/check-agent-completion.sh"
        return cls.run_in_repo(repo, gate, *argv)

    @classmethod
    def run_completion_plan(
        cls, repo: Path, variant: dict[str, object], *argv: str
    ) -> subprocess.CompletedProcess:
        completer = f"{variant['install']}/complete-plan.sh"
        return cls.run_in_repo(repo, completer, *argv)

    @staticmethod
    def repository_state(repo: Path) -> tuple[tuple[str, str], ...]:
        entries = []
        for path in sorted(repo.rglob("*")):
            parts = path.relative_to(repo).parts
            if ".git" in parts or "__pycache__" in parts or not path.is_file():
                continue
            entries.append(
                (
                    "/".join(parts),
                    hashlib.sha256(path.read_bytes()).hexdigest(),
                )
            )
        return tuple(entries)

    @classmethod
    def durable_state(cls, repo: Path) -> tuple[tuple[str, str], ...]:
        """Repository state without the transient lifecycle lock artifacts."""

        return tuple(
            entry
            for entry in cls.repository_state(repo)
            if not entry[0].startswith(".agent-artifacts/")
        )

    def test_completion_gate_reports_a_completed_plan_without_mutation(self) -> None:
        for variant in self.COMPLETION_GATE_VARIANTS:
            with self.subTest(gate=variant["name"]):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(repo, variant)
                    before = self.repository_state(repo)
                    result = self.run_completion_gate(repo, variant)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(
                        "completed plan is not marked ready: "
                        f"{self.COMPLETION_PLAN} (status: in_progress)",
                        result.stderr,
                    )
                    self.assertIn(
                        f"Next: {variant['install']}/complete-plan.sh {self.COMPLETION_PLAN}",
                        result.stderr,
                    )
                    if variant["name"] == "root":
                        self.assertNotIn(".project-agent-workflow", result.stderr)
                    self.assertNotIn("finalize-active-plan.sh", result.stderr)
                    self.assertEqual(self.repository_state(repo), before)
                    self.assertEqual(
                        subprocess.run(
                            ["git", "status", "--short"],
                            cwd=repo,
                            text=True,
                            stdout=subprocess.PIPE,
                            check=True,
                        ).stdout,
                        "",
                    )

    def test_completion_gate_stays_silent_for_incomplete_and_stopped_plans(self) -> None:
        cases = {
            "unchecked task": {"tasks": "- [ ] Still open."},
            "mixed tasks": {"tasks": "- [x] Did the work.\n- [ ] Still open."},
            "empty validation notes": {"notes": ""},
            "pending validation notes": {"notes": "- Pending."},
            "pending prefixed validation notes": {"notes": "- pending: implementation"},
            "deferred plan": {"plan_status": "deferred"},
            "replan required plan": {"plan_status": "replan_required"},
            "index row is not in_progress": {
                "plan_status": "in_progress",
                "index_status": "deferred",
            },
            "plan file is not in_progress": {
                "plan_status": "deferred",
                "index_status": "in_progress",
            },
            "plan file is absent": {"plan_present": False},
            "empty active index": {"index_rows": False},
        }
        for variant in self.COMPLETION_GATE_VARIANTS:
            for case, fields in cases.items():
                with self.subTest(gate=variant["name"], silent=case):
                    with tempfile.TemporaryDirectory() as tmp:
                        repo = Path(tmp)
                        self.build_completion_repo(repo, variant, **fields)
                        before = self.repository_state(repo)
                        result = self.run_completion_gate(repo, variant)
                        self.assertEqual(result.returncode, 0)
                        self.assertEqual(result.stdout, "agent completion gate passed\n")
                        self.assertEqual(result.stderr, "")
                        self.assertEqual(self.repository_state(repo), before)

    def test_completion_gate_preserves_its_existing_reports(self) -> None:
        for variant in self.COMPLETION_GATE_VARIANTS:
            finalize = f"{variant['install']}/finalize-active-plan.sh"
            with self.subTest(gate=variant["name"], report="ready to archive with evidence"):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(repo, variant, plan_status="ready_to_archive")
                    before = self.repository_state(repo)
                    result = self.run_completion_gate(repo, variant)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(
                        "ready-to-archive plan blocks completion: "
                        f"{self.COMPLETION_PLAN} (status: ready_to_archive)",
                        result.stderr,
                    )
                    self.assertNotIn("Missing evidence", result.stderr)
                    self.assertNotIn("complete-plan.sh", result.stderr)
                    self.assertIn(f"Next: {finalize} {self.COMPLETION_PLAN}", result.stderr)
                    self.assertEqual(self.repository_state(repo), before)

            with self.subTest(gate=variant["name"], report="ready to archive without evidence"):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(
                        repo,
                        variant,
                        plan_status="ready_to_archive",
                        summary=False,
                        notes="",
                    )
                    result = self.run_completion_gate(repo, variant)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("Missing evidence: checked_summary_ja", result.stderr)
                    self.assertIn("Missing evidence: non-empty Validation Notes", result.stderr)
                    self.assertIn(f"Next: {finalize} {self.COMPLETION_PLAN}", result.stderr)

            with self.subTest(gate=variant["name"], report="dirty worktree"):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(repo, variant, tasks="- [ ] Still open.")
                    (repo / "untracked.txt").write_text("generated\n", encoding="utf-8")
                    result = self.run_completion_gate(repo, variant)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("dirty worktree blocks completion report", result.stderr)
                    plans_only = self.run_completion_gate(repo, variant, "--plans-only")
                    self.assertEqual(plans_only.returncode, 0)
                    self.assertEqual(plans_only.stdout, "agent completion gate passed\n")

            with self.subTest(gate=variant["name"], report="completed plan before worktree"):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(repo, variant)
                    (repo / "untracked.txt").write_text("generated\n", encoding="utf-8")
                    result = self.run_completion_gate(repo, variant)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("completed plan is not marked ready", result.stderr)
                    self.assertNotIn("dirty worktree blocks completion report", result.stderr)
                    plans_only = self.run_completion_gate(repo, variant, "--plans-only")
                    self.assertEqual(plans_only.returncode, 1)
                    self.assertIn("completed plan is not marked ready", plans_only.stderr)

            with self.subTest(gate=variant["name"], report="unexpected argument"):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(repo, variant, tasks="- [ ] Still open.")
                    result = self.run_completion_gate(repo, variant, "--plans-only", "extra")
                    if variant["rejects_extra_arguments"]:
                        self.assertEqual(result.returncode, 2)
                        self.assertIn("Usage:", result.stderr)
                    else:
                        self.assertEqual(result.returncode, 0)
                        self.assertEqual(result.stdout, "agent completion gate passed\n")

    def test_generated_gate_refuses_a_missing_or_unusable_probe(self) -> None:
        # Stage D-3 (#136) relocated the evidence probe out of the retired
        # completer. Inside the branch that consults it (index row and plan
        # file both in_progress) a missing or non-executable probe is a named
        # blocking error, never "no evidence"; outside that branch the
        # probe's absence changes nothing. The root gate is unchanged: its
        # completer is retained, so only the generated variant has a probe.
        variant = next(v for v in self.COMPLETION_GATE_VARIANTS if v["name"] == "generated")
        probe = Path(str(variant["install"])) / "check-completion-evidence.sh"

        def commit_removal(repo: Path) -> None:
            for args in (
                ("add", "-A"),
                ("-c", "commit.gpgsign=false", "commit", "-qm", "remove the probe"),
            ):
                subprocess.run(["git", *args], cwd=repo, check=True)

        for case, mutate in (
            ("missing probe", lambda path: path.unlink()),
            ("non-executable probe", lambda path: path.chmod(0o644)),
        ):
            with self.subTest(probe=case):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(repo, variant)
                    mutate(repo / probe)
                    commit_removal(repo)
                    result = self.run_completion_gate(repo, variant)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(
                        "completion-evidence probe is missing or not executable",
                        result.stderr,
                    )
                    self.assertIn("check-completion-evidence.sh", result.stderr)

        with self.subTest(probe="missing probe without an in-progress row"):
            with tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                self.build_completion_repo(repo, variant, index_rows=False)
                (repo / probe).unlink()
                commit_removal(repo)
                result = self.run_completion_gate(repo, variant)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "agent completion gate passed\n")
                self.assertEqual(result.stderr, "")

    def test_pending_verification_refuses_completion_and_finalization_without_effects(self) -> None:
        # Completed checkboxes and a passing offline note cannot discharge an
        # explicitly unassigned acceptance method, even after a forged ready status.
        for variant in self.COMPLETION_GATE_VARIANTS:
            for operation in ("evidence", "complete", "finalize"):
                with self.subTest(profile=variant["name"], operation=operation):
                    with tempfile.TemporaryDirectory() as tmp:
                        repo = Path(tmp)
                        self.build_completion_repo(
                            repo, variant,
                            plan_status="ready_to_archive" if operation == "finalize" else "in_progress",
                            notes="- Partial offline state tests passed; whole acceptance remains unmet.",
                        )
                        plan = repo / self.COMPLETION_PLAN
                        pending = json.dumps({
                            "acceptance_sha256": self.witness_digest("Record the example work."),
                            "reason": "Live acquisition and independent quality verification are not assigned.",
                        })
                        plan.write_text(plan.read_text().replace(
                            "\n## Tasks", "\nvalidation_witness_schema: 1\nvalidation_witness_unassigned:\n  - " + pending + "\n\n## Tasks", 1
                        ))
                        finalizer = Path(str(variant["install"])) / "finalize-active-plan.sh"
                        (repo / finalizer).write_bytes(
                            self.lifecycle_script_bytes(variant, "finalize-active-plan.sh")
                        )
                        (repo / "docs/plan/checked.md").write_text("# Checked Plan Index\n\nid\tpath\n")
                        before = self.repository_state(repo)
                        if operation == "finalize":
                            result = self.run_in_repo(repo, str(finalizer), self.COMPLETION_PLAN)
                        else:
                            args = ("--check-completion-evidence",) if operation == "evidence" else ()
                            result = self.run_completion_plan(repo, variant, *args, self.COMPLETION_PLAN)
                        self.assertEqual(result.returncode, 1, result.stderr)
                        self.assertIn("unassigned verification refuses", result.stderr)
                        self.assertEqual(self.repository_state(repo), before)
                        self.assertFalse((repo / "docs/plan/checked/2026").exists())
                        self.assertFalse((repo / ".agent-artifacts").exists())

    def test_legacy_evidence_probe_needs_no_pending_library_but_declarations_fail_closed(self) -> None:
        for variant in self.COMPLETION_GATE_VARIANTS:
            for key in ("validation_witness_unassigned", "validation_witness_unassigned ",
                        "\tvalidation_witness_unassigned", "\xa0validation_witness_unassigned"):
                with self.subTest(profile=variant["name"], key=key):
                    with tempfile.TemporaryDirectory() as tmp:
                        repo = Path(tmp)
                        self.build_completion_repo(repo, variant)
                        # Each variant's completer resolves its canonical
                        # plan library from its own layout: the generated
                        # completer (restored by stage D-3 batch B5, #136)
                        # reads the installed library, the root completer
                        # reads the template layout path.
                        shared = repo / (".project-agent-workflow/scripts/planlib.py" if variant["linted"]
                                         else "template/.project-agent-workflow/scripts/planlib.py")
                        shared.unlink()  # The old minimal probe did not install this dependency.
                        legacy = self.run_completion_plan(repo, variant, "--check-completion-evidence", self.COMPLETION_PLAN)
                        self.assertEqual(legacy.returncode, 0, legacy.stderr)
                        plan = repo / self.COMPLETION_PLAN
                        plan.write_text(plan.read_text().replace(
                            "\n## Tasks", "\n" + key + ":\n  - pending\n\n## Tasks", 1
                        ))
                        before = self.repository_state(repo)
                        pending = self.run_completion_plan(repo, variant, "--check-completion-evidence", self.COMPLETION_PLAN)
                        self.assertEqual(pending.returncode, 1)
                        self.assertIn("missing canonical plan verification authority", pending.stderr)
                        self.assertEqual(self.repository_state(repo), before)

    def test_root_admission_refuses_unassigned_verification_before_acceptance(self) -> None:
        module = load_module(self.ROOT_POLICY, "root_pending_admission")
        pending = json.dumps({
            "acceptance_sha256": self.witness_digest("Preserve the whole requirement."),
            "reason": "The live whole-requirement verification method remains undesigned.",
        })
        text = self.admission_plan_text(
            acceptance="acceptance:\n  - Preserve the whole requirement.\n",
            validation_witness_unassigned="validation_witness_unassigned:\n  - " + pending + "\n",
        )
        self.assertIn("validation_witness_unassigned", module.ADMISSION_LIST_KEYS)
        for status in ("in_progress", "ready_to_archive", "checked", "deferred"):
            with self.subTest(status=status):
                values = module.parse_plan_manifest(text.replace("status: in_progress", "status: " + status))
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()) as error:
                    module.check_plan_admission("docs/plan/active/900-example.md", values)
                self.assertIn("unassigned verification refuses", error.getvalue())
        # Reading a backlog draft is permitted and preserves the unassigned
        # declaration; missing/malformed reasons remain invalid there.
        values = module.parse_plan_manifest(text.replace("status: in_progress", "status: backlog"))
        module.check_plan_admission("docs/plan/backlog/900-example.md", values)
        values["validation_witness_unassigned"] = [pending.replace("undesigned", "undesigned\\nnow")]
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            module.check_plan_admission("docs/plan/backlog/900-example.md", values)

    def test_completion_evidence_mode_reads_without_lifecycle_effects(self) -> None:
        accepted = {
            "checked tasks and settled notes": {},
            "evidence complete while deferred": {"plan_status": "deferred"},
        }
        rejected = {
            "unchecked task": {"tasks": "- [ ] Still open."},
            "empty validation notes": {"notes": ""},
            "pending validation notes": {"notes": "- Pending."},
        }
        for variant in self.COMPLETION_GATE_VARIANTS:
            for case, fields in {**accepted, **rejected}.items():
                with self.subTest(mode=variant["name"], evidence=case):
                    with tempfile.TemporaryDirectory() as tmp:
                        repo = Path(tmp)
                        self.build_completion_repo(repo, variant, **fields)
                        before = self.repository_state(repo)
                        result = self.run_completion_plan(
                            repo, variant, "--check-completion-evidence", self.COMPLETION_PLAN
                        )
                        self.assertEqual(result.returncode, 0 if case in accepted else 1)
                        self.assertEqual(result.stdout, "")
                        self.assertEqual(result.stderr, "")
                        self.assertEqual(self.repository_state(repo), before)
                        self.assertFalse((repo / ".agent-artifacts").exists())

            with self.subTest(mode=variant["name"], evidence="invalid invocation"):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(repo, variant)
                    before = self.repository_state(repo)
                    outside = self.run_completion_plan(
                        repo, variant, "--check-completion-evidence", "docs/plan/backlog/900-example.md"
                    )
                    self.assertEqual(outside.returncode, 2)
                    self.assertIn("expected active plan path", outside.stderr)
                    missing = self.run_completion_plan(
                        repo, variant, "--check-completion-evidence", "docs/plan/active/901-absent.md"
                    )
                    self.assertEqual(missing.returncode, 1)
                    self.assertIn("missing plan: docs/plan/active/901-absent.md", missing.stderr)
                    extra = self.run_completion_plan(
                        repo, variant, "--check-completion-evidence", self.COMPLETION_PLAN, "extra"
                    )
                    self.assertEqual(extra.returncode, 2)
                    self.assertIn("Usage:", extra.stderr)
                    self.assertEqual(self.repository_state(repo), before)

    def test_ordinary_completion_transition_stays_unchanged(self) -> None:
        plan_path = self.COMPLETION_PLAN
        rejected = {
            "unchecked task": (
                {"tasks": "- [ ] Still open."},
                f"cannot mark plan ready: unchecked tasks remain in {plan_path}",
            ),
            "empty validation notes": (
                {"notes": ""},
                "cannot mark plan ready: Validation Notes are empty or pending in "
                f"{plan_path}",
            ),
            "pending validation notes": (
                {"notes": "- Pending."},
                "cannot mark plan ready: Validation Notes are empty or pending in "
                f"{plan_path}",
            ),
            "deferred plan": (
                {"plan_status": "deferred"},
                "cannot mark deferred plan ready",
            ),
            "replan required plan": (
                {"plan_status": "replan_required"},
                "cannot complete a plan that requires restructuring",
            ),
        }
        for variant in self.COMPLETION_GATE_VARIANTS:
            for case, (fields, message) in rejected.items():
                with self.subTest(transition=variant["name"], refused=case):
                    with tempfile.TemporaryDirectory() as tmp:
                        repo = Path(tmp)
                        self.build_completion_repo(repo, variant, **fields)
                        plan = repo / self.COMPLETION_PLAN
                        index = repo / "docs/plan/plan.md"
                        before = (plan.read_bytes(), index.read_bytes())
                        result = self.run_completion_plan(repo, variant, self.COMPLETION_PLAN)
                        self.assertEqual(result.returncode, 1)
                        self.assertIn(message, result.stderr)
                        self.assertEqual((plan.read_bytes(), index.read_bytes()), before)

            with self.subTest(transition=variant["name"], accepted="completed plan"):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(repo, variant)
                    result = self.run_completion_plan(repo, variant, self.COMPLETION_PLAN)
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, f"{self.COMPLETION_PLAN}\n")
                    self.assertIn(
                        "status: ready_to_archive",
                        (repo / self.COMPLETION_PLAN).read_text(encoding="utf-8"),
                    )
                    self.assertIn(
                        f"900\t{self.COMPLETION_PLAN}\tready_to_archive",
                        (repo / "docs/plan/plan.md").read_text(encoding="utf-8"),
                    )
                    gate = self.run_completion_gate(repo, variant, "--plans-only")
                    self.assertEqual(gate.returncode, 1)
                    self.assertIn("ready-to-archive plan blocks completion", gate.stderr)

            with self.subTest(transition=variant["name"], refused="already ready to archive"):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(repo, variant, plan_status="ready_to_archive")
                    result = self.run_completion_plan(repo, variant, self.COMPLETION_PLAN)
                    self.assertEqual(result.returncode, variant["ready_returncode"])
                    self.assertIn(str(variant["ready_message"]), result.stderr)

    UNADOPTED_ACTIVE_INDEXES = frozenset(
        {"blank file", "newline only", "content before the title", "leading blank line"}
    )

    def test_completion_gate_rejects_a_malformed_active_index(self) -> None:
        for case, malformed in self.rejected_active_indexes().items():
            if not malformed:
                continue
            expected = (
                "unadopted active plan index blocks completion"
                if case in self.UNADOPTED_ACTIVE_INDEXES
                else "malformed active plan index blocks completion"
            )
            for variant in self.COMPLETION_GATE_VARIANTS:
                with self.subTest(gate=variant["name"], rejected=case):
                    with tempfile.TemporaryDirectory() as tmp:
                        repo = Path(tmp)
                        self.build_completion_repo(repo, variant, index_text=malformed)
                        before = self.durable_state(repo)
                        result = self.run_completion_gate(repo, variant, "--plans-only")
                        self.assertEqual(result.returncode, 1)
                        self.assertEqual(result.stdout, "")
                        self.assertIn(expected, result.stderr)
                        self.assertEqual(self.durable_state(repo), before)

    def test_completion_stops_on_a_malformed_active_index(self) -> None:
        malformed = self.ACTIVE_INDEX_POPULATED.replace("\t", "\\t")
        for variant in self.COMPLETION_GATE_VARIANTS:
            with self.subTest(transition=variant["name"]):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(repo, variant, index_text=malformed)
                    before = self.durable_state(repo)
                    result = self.run_completion_plan(repo, variant, self.COMPLETION_PLAN)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("active plan index", result.stderr)
                    self.assertEqual(self.durable_state(repo), before)

    def test_finalized_last_row_leaves_the_canonical_empty_index(self) -> None:
        for variant in self.COMPLETION_GATE_VARIANTS:
            with self.subTest(finalization=variant["name"]):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(
                        repo, variant, plan_status="ready_to_archive"
                    )
                    finalizer = Path(str(variant["install"])) / "finalize-active-plan.sh"
                    (repo / finalizer).write_bytes(
                        self.lifecycle_script_bytes(variant, "finalize-active-plan.sh")
                    )
                    (repo / "docs/plan/checked.md").write_text(
                        "# Checked Plan Index\n\nid\tpath\n", encoding="utf-8"
                    )
                    result = self.run_in_repo(repo, str(finalizer), self.COMPLETION_PLAN)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(
                        (repo / "docs/plan/plan.md").read_text(encoding="utf-8"),
                        self.ACTIVE_INDEX_EMPTY,
                    )

    def test_finalization_stops_on_a_malformed_active_index(self) -> None:
        malformed = self.ACTIVE_INDEX_POPULATED.replace("\t", "\\t")
        for variant in self.COMPLETION_GATE_VARIANTS:
            with self.subTest(finalization=variant["name"]):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    self.build_completion_repo(
                        repo,
                        variant,
                        plan_status="ready_to_archive",
                        index_text=malformed,
                    )
                    finalizer = Path(str(variant["install"])) / "finalize-active-plan.sh"
                    (repo / finalizer).write_bytes(
                        self.lifecycle_script_bytes(variant, "finalize-active-plan.sh")
                    )
                    (repo / "docs/plan/checked.md").write_text(
                        "# Checked Plan Index\n\nid\tpath\n", encoding="utf-8"
                    )
                    before = self.durable_state(repo)
                    result = self.run_in_repo(repo, str(finalizer), self.COMPLETION_PLAN)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("active plan index", result.stderr)
                    self.assertEqual(self.durable_state(repo), before)

    ROOT_PLAN_COMMAND_MODULE = ROOT / "scripts/plan_validation_commands.py"
    TEMPLATE_PLAN_COMMAND_MODULE = (
        ROOT / "template/.project-agent-workflow/scripts/plan_validation_commands.py"
    )
    COPIER_VALIDATOR_SELECTOR = "python3 tests/select-copier-fixture-validator-tests.py"
    COPIER_VALIDATOR_DOMAINS = ("contract", "inventory", "execution", "grammar", "placement")

    def test_root_allowlist_accepts_the_copier_validator_selector_and_domains(self) -> None:
        module = load_module(self.ROOT_PLAN_COMMAND_MODULE, "copier_selector_allowlist")
        accepted = [
            self.COPIER_VALIDATOR_SELECTOR,
            f"{self.COPIER_VALIDATOR_SELECTOR} --all",
            f"{self.COPIER_VALIDATOR_SELECTOR} --staged",
            f"{self.COPIER_VALIDATOR_SELECTOR} --all --print-only --json",
            "python3 tests/test-copier-fixture-validator.py",
            *(
                f"python3 tests/copier_fixture_validator/{name}.py"
                for name in self.COPIER_VALIDATOR_DOMAINS
            ),
        ]
        module.parse_validation_commands(accepted)

    def test_root_allowlist_rejects_unsafe_copier_validator_commands(self) -> None:
        module = load_module(self.ROOT_PLAN_COMMAND_MODULE, "copier_selector_rejection")
        rejected = [
            f"{self.COPIER_VALIDATOR_SELECTOR} --all --staged",
            f"{self.COPIER_VALIDATOR_SELECTOR} --json --json",
            f"{self.COPIER_VALIDATOR_SELECTOR} --unknown",
            f"{self.COPIER_VALIDATOR_SELECTOR} tests/copier_fixture_validator/contract.py",
            "python3 /tmp/select-copier-fixture-validator-tests.py",
            "python3 ../tests/select-copier-fixture-validator-tests.py",
            "python3 tests/copier_fixture_validator/support.py",
            "python3 tests/copier_fixture_validator/__init__.py",
            "python3 tests/copier_fixture_validator/contract.py --verbose",
        ]
        for command in rejected:
            with self.subTest(command=command):
                with self.assertRaises(module.ValidationCommandError):
                    module.parse_validation_command(command)

    def test_the_generated_counterpart_never_allowlists_the_root_only_selector(self) -> None:
        module = load_module(self.TEMPLATE_PLAN_COMMAND_MODULE, "copier_selector_generated")
        rejected = [
            self.COPIER_VALIDATOR_SELECTOR,
            *(
                f"python3 tests/copier_fixture_validator/{name}.py"
                for name in self.COPIER_VALIDATOR_DOMAINS
            ),
        ]
        for command in rejected:
            with self.subTest(command=command):
                with self.assertRaises(module.ValidationCommandError):
                    module.parse_validation_command(command)

    RESTRUCTURE_MODULES = (
        ("root", ROOT / "scripts/restructure-plan.py"),
        (
            "generated",
            ROOT / "template/.project-agent-workflow/scripts/restructure-plan.py",
        ),
    )

    CHECKED_PATH = "docs/plan/checked/2026/07/01-15/001-example.md"
    ACTIVE_PATH = "docs/plan/active/001-example.md"

    ARCHIVE_VINTAGES = {
        "manifest field": "# Example\n\nstatus: checked\ntask_type: template_workflow\n",
        "completed manifest field": "# Example\n\nstatus: completed\n",
        "manifest bullet under a heading": (
            "# Example\n\n## Manifest\n\n- `status`: `checked`\n- `task_type`: `planning_docs`\n"
        ),
        "no status anywhere": "# Example\n\nRecorded before the manifest existed.\n",
        "status named in prose but never declared": (
            "# Example\n\n## Notes\n\n- `status`: `in_progress` was the old value\n"
        ),
    }

    REFUSED_ARCHIVES = {
        "absent archive": None,
        "open status": "# Example\n\nstatus: in_progress\n",
        "stopped status": "# Example\n\nstatus: replan_required\n",
        "status declared and left blank": "# Example\n\nstatus:\ntask_type: template_workflow\n",
        "open status in a manifest bullet": (
            "# Example\n\n## Manifest\n\n- `status`: `in_progress`\n"
        ),
        "open status declared below a heading": (
            "# Example\n\n## Manifest\n\nstatus: in_progress\n"
        ),
        "half finalized status": "# Example\n\nstatus: ready_to_archive\n",
        "empty archive": "",
        "whitespace only archive": "\n\n",
    }

    def build_archive_root(self, directory: Path, archive_text: str | None) -> Path:
        root = directory / "repo"
        (root / "docs/plan/checked/2026/07/01-15").mkdir(parents=True)
        (root / "docs/plan/checked.md").write_text(
            f"# Checked Plan Index\n\nid\tpath\n001\t{self.CHECKED_PATH}\n",
            encoding="utf-8",
        )
        if archive_text is not None:
            (root / self.CHECKED_PATH).write_text(archive_text, encoding="utf-8")
        return root

    @contextlib.contextmanager
    def restructure_at(self, name: str, path: Path, root: Path):
        module = load_module(path, f"restructure_vintage_{name}_{root.parent.name}")
        previous = module.ROOT
        module.ROOT = root
        try:
            yield module
        finally:
            module.ROOT = previous

    def test_every_closed_vintage_resolves_its_activation_reference(self) -> None:
        for name, source in self.RESTRUCTURE_MODULES:
            for label, archive_text in self.ARCHIVE_VINTAGES.items():
                with self.subTest(module=name, vintage=label):
                    with tempfile.TemporaryDirectory() as raw:
                        root = self.build_archive_root(Path(raw), archive_text)
                        with self.restructure_at(name, source, root) as module:
                            self.assertEqual(
                                module.activation_checked_pairs(),
                                {self.ACTIVE_PATH: self.CHECKED_PATH},
                            )

    def test_an_absent_or_open_archive_is_still_refused(self) -> None:
        for name, source in self.RESTRUCTURE_MODULES:
            for label, archive_text in self.REFUSED_ARCHIVES.items():
                with self.subTest(module=name, archive=label):
                    with tempfile.TemporaryDirectory() as raw:
                        root = self.build_archive_root(Path(raw), archive_text)
                        with self.restructure_at(name, source, root) as module:
                            with self.assertRaises(module.RestructureError) as caught:
                                module.activation_checked_pairs()
                        self.assertIn(
                            "activation checked archive is missing or stale",
                            str(caught.exception),
                        )

    def test_a_checked_predecessor_of_every_closed_vintage_resolves(self) -> None:
        """The predecessor check reads the same archive vintages as activation."""

        plan_text = (
            "# Successor\n\nstatus: in_progress\npredecessor_plans:\n"
            f"  - {self.CHECKED_PATH}\n"
        )
        for name, source in self.RESTRUCTURE_MODULES:
            for label, archive_text in self.ARCHIVE_VINTAGES.items():
                with self.subTest(module=name, vintage=label):
                    with tempfile.TemporaryDirectory() as raw:
                        root = self.build_archive_root(Path(raw), archive_text)
                        (root / "docs/plan/active").mkdir(parents=True)
                        active = "docs/plan/active/281-successor.md"
                        (root / active).write_text(plan_text, encoding="utf-8")
                        with self.restructure_at(name, source, root) as module:
                            module.validate_active_predecessors(
                                {active: ("in_progress", module.parse_manifest(plan_text))}
                            )

    def test_a_checked_predecessor_with_an_open_status_is_still_refused(self) -> None:
        plan_text = (
            "# Successor\n\nstatus: in_progress\npredecessor_plans:\n"
            f"  - {self.CHECKED_PATH}\n"
        )
        for name, source in self.RESTRUCTURE_MODULES:
            with self.subTest(module=name):
                with tempfile.TemporaryDirectory() as raw:
                    root = self.build_archive_root(
                        Path(raw), "# Example\n\nstatus: in_progress\n"
                    )
                    (root / "docs/plan/active").mkdir(parents=True)
                    active = "docs/plan/active/281-successor.md"
                    (root / active).write_text(plan_text, encoding="utf-8")
                    with self.restructure_at(name, source, root) as module:
                        with self.assertRaises(module.RestructureError) as caught:
                            module.validate_active_predecessors(
                                {active: ("in_progress", module.parse_manifest(plan_text))}
                            )
                    self.assertIn("predecessor is not checked", str(caught.exception))

    def test_a_record_outside_the_checked_archive_is_never_backfilled(self) -> None:
        for name, source in self.RESTRUCTURE_MODULES:
            with self.subTest(module=name):
                module = load_module(source, f"restructure_scope_{name}")
                text = "# Example\n\nRecorded without a status.\n"
                self.assertEqual(
                    module.archived_closed_status(text, self.CHECKED_PATH), "checked"
                )
                self.assertEqual(module.archived_closed_status(text, self.ACTIVE_PATH), "")
                self.assertFalse(module.archive_is_closed(text, self.ACTIVE_PATH))

    def test_the_closed_values_are_the_linter_set_without_the_open_statuses(self) -> None:
        """A half-finalized archive stays a defect, so an open status is never closed."""

        linter = (
            ROOT / "template/.project-agent-workflow/scripts/lint-plan-docs.py"
        ).read_text(encoding="utf-8")
        match = re.search(r"CLOSED_STATUS_VALUES = \{([^}]*)\}", linter)
        self.assertIsNotNone(match)
        linter_values = {
            value.strip().strip('"') for value in match.group(1).split(",") if value.strip()
        }
        for name, source in self.RESTRUCTURE_MODULES:
            with self.subTest(module=name):
                module = load_module(source, f"restructure_values_{name}")
                self.assertEqual(
                    module.CLOSED_ARCHIVE_STATUS_VALUES,
                    linter_values - module.ACTIVE_PLAN_STATUSES,
                )
                self.assertEqual(module.CLOSED_ARCHIVE_STATUS_VALUES, {"checked", "completed"})


    CHECKED_INDEX_HEADER = "# Checked Plan Index\n\nid\tpath\n"
    CHECKED_ARCHIVE_ROW = "001\tdocs/plan/checked/2026/07/01-15/001-example.md\n"
    LEGACY_ARCHIVE_RECORD = (
        "task_type: tooling\n"
        "target_files:\n"
        "  - scripts/example.sh\n"
        "expected_output: patch-only\n"
        "checked_summary_ja: 旧世代のアーカイブ記録。\n"
        "\n# 001 example\n\n## Goal\n\nHistorical record.\n"
    )

    def build_checked_index_fixture(self, root: Path) -> Path:
        """Install one dated archive record, one outside record and two symlinks."""

        archive = root / "docs/plan/checked/2026/07/01-15"
        archive.mkdir(parents=True)
        (archive / "001-example.md").write_text(self.LEGACY_ARCHIVE_RECORD, encoding="utf-8")
        (archive / "001-other.md").write_text(self.LEGACY_ARCHIVE_RECORD, encoding="utf-8")
        (archive / "002-example.md").write_text(self.LEGACY_ARCHIVE_RECORD, encoding="utf-8")
        outside = root / "outside"
        outside.mkdir()
        (outside / "001-example.md").write_text(self.LEGACY_ARCHIVE_RECORD, encoding="utf-8")
        (outside / "dated").mkdir()
        (outside / "dated/001-example.md").write_text(
            self.LEGACY_ARCHIVE_RECORD, encoding="utf-8"
        )
        checked = root / "docs/plan/checked"
        (checked / "001-linked.md").symlink_to(outside / "001-example.md")
        (checked / "escape").symlink_to(outside / "dated")
        (archive / "001-inside-link.md").symlink_to(archive / "001-example.md")
        (checked / "2026/07/16-31").symlink_to(archive)
        index = root / "docs/plan/checked.md"
        index.write_text(self.CHECKED_INDEX_HEADER, encoding="utf-8")
        return index

    def rejected_checked_index_rows(self) -> dict[str, tuple[str, str]]:
        """Map each rejected index to the rule that must refuse it.

        Each case names the message of one rule, so a removed rule cannot stay
        hidden behind another rule that happens to refuse the same row.
        """

        return {
            "missing target": (
                "001\tdocs/plan/checked/2026/07/01-15/001-absent.md\n",
                "checked index points to missing file",
            ),
            "duplicate id": (
                self.CHECKED_ARCHIVE_ROW
                + "001\tdocs/plan/checked/2026/07/01-15/001-other.md\n",
                "duplicate checked index id",
            ),
            "duplicate path": (
                self.CHECKED_ARCHIVE_ROW
                + "002\tdocs/plan/checked/2026/07/01-15/001-example.md\n",
                "duplicate checked index path",
            ),
            "wrong filename id": (
                "002\tdocs/plan/checked/2026/07/01-15/001-example.md\n",
                "checked index id does not match filename",
            ),
            "outside the archive": (
                "001\toutside/001-example.md\n",
                "checked index path is outside checked archive",
            ),
            "parent traversal": (
                "001\tdocs/plan/checked/../../../outside/001-example.md\n",
                "must not contain empty or traversal components",
            ),
            "absolute path": (
                "001\t/tmp/001-example.md\n",
                "checked index path must be repository-relative",
            ),
            "symlinked file leaving the archive": (
                "001\tdocs/plan/checked/001-linked.md\n",
                "checked index path passes through a symlink",
            ),
            "symlinked directory leaving the archive": (
                "001\tdocs/plan/checked/escape/001-example.md\n",
                "checked index path passes through a symlink",
            ),
            "symlinked file inside the archive": (
                "001\tdocs/plan/checked/2026/07/01-15/001-inside-link.md\n",
                "checked index path passes through a symlink",
            ),
            "symlinked directory inside the archive": (
                "001\tdocs/plan/checked/2026/07/16-31/001-example.md\n",
                "checked index path passes through a symlink",
            ),
            "bad row shape": (
                "001\tdocs/plan/checked/2026/07/01-15/001-example.md\tchecked\n",
                "bad checked index row",
            ),
        }

    def snapshot_fixture(self, root: Path) -> dict[str, bytes]:
        return {
            str(path.relative_to(root)): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file() and not path.is_symlink()
        }

    def test_root_policy_refuses_broken_checked_index_targets(self) -> None:
        for case, (rows, message) in self.rejected_checked_index_rows().items():
            with self.subTest(rejected=case):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    index = self.build_checked_index_fixture(root)
                    index.write_text(self.CHECKED_INDEX_HEADER + rows, encoding="utf-8")
                    before = self.snapshot_fixture(root)
                    module = load_module(
                        self.ROOT_POLICY, f"root_checked_{case.replace(' ', '_')}"
                    )
                    module.ROOT = root
                    stderr = io.StringIO()
                    with contextlib.redirect_stderr(stderr):
                        with self.assertRaises(SystemExit):
                            module.check_checked_index()
                    self.assertIn(message, stderr.getvalue())
                    self.assertEqual(self.snapshot_fixture(root), before)

    def test_root_policy_accepts_valid_checked_indexes(self) -> None:
        for case, rows in {"empty": "", "populated": self.CHECKED_ARCHIVE_ROW}.items():
            with self.subTest(accepted=case):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    index = self.build_checked_index_fixture(root)
                    index.write_text(self.CHECKED_INDEX_HEADER + rows, encoding="utf-8")
                    before = self.snapshot_fixture(root)
                    module = load_module(
                        self.ROOT_POLICY, f"root_checked_ok_{case}"
                    )
                    module.ROOT = root
                    module.check_checked_index()
                    self.assertEqual(self.snapshot_fixture(root), before)

    def test_generated_lint_shares_the_checked_index_rules(self) -> None:
        for case, (rows, message) in self.rejected_checked_index_rows().items():
            with self.subTest(rejected=case):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    scripts = self.build_generated_index_fixture(
                        root, self.ACTIVE_INDEX_POPULATED
                    )
                    index = self.build_checked_index_fixture(root)
                    index.write_text(self.CHECKED_INDEX_HEADER + rows, encoding="utf-8")
                    before = self.snapshot_fixture(root)
                    module = self.load_generated_plan_module(
                        root, scripts, "lint-plan-docs.py", f"gen_checked_{case.replace(' ', '_')}"
                    )
                    stderr = io.StringIO()
                    with contextlib.redirect_stderr(stderr):
                        with self.assertRaises(SystemExit):
                            module.lint_checked_index()
                    self.assertIn(message, stderr.getvalue())
                    self.assertEqual(self.snapshot_fixture(root), before)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = self.build_generated_index_fixture(root, self.ACTIVE_INDEX_POPULATED)
            index = self.build_checked_index_fixture(root)
            index.write_text(
                self.CHECKED_INDEX_HEADER + self.CHECKED_ARCHIVE_ROW, encoding="utf-8"
            )
            before = self.snapshot_fixture(root)
            module = self.load_generated_plan_module(
                root, scripts, "lint-plan-docs.py", "gen_checked_accepted"
            )
            module.lint_checked_index()
            self.assertEqual(self.snapshot_fixture(root), before)

    def test_the_shared_check_reads_an_archive_older_than_todays_manifest(self) -> None:
        """The index relationship is judged; archive vintage is not re-linted."""

        module = load_module(PLANLIB, "shared_checked_index_vintage")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            index = self.build_checked_index_fixture(root)
            index.write_text(
                self.CHECKED_INDEX_HEADER + self.CHECKED_ARCHIVE_ROW, encoding="utf-8"
            )
            record = root / "docs/plan/checked/2026/07/01-15/001-example.md"
            self.assertNotIn("status:", record.read_text(encoding="utf-8"))
            before = self.snapshot_fixture(root)
            self.assertEqual(
                module.validate_checked_index(root),
                [("001", "docs/plan/checked/2026/07/01-15/001-example.md")],
            )
            self.assertEqual(self.snapshot_fixture(root), before)

    def test_the_repository_checked_index_resolves_every_archived_plan(self) -> None:
        module = load_module(PLANLIB, "repository_checked_index")
        rows = module.validate_checked_index(ROOT)
        self.assertGreater(len(rows), 0)
        for plan_id, path in rows:
            self.assertTrue(path.startswith("docs/plan/checked/"), path)
            self.assertTrue(Path(path).name.startswith(f"{plan_id}-"), path)

    def test_the_root_policy_run_carries_the_checked_index_call(self) -> None:
        """The call must stay an unconditional statement on the ordinary path."""

        tree = ast.parse(self.ROOT_POLICY.read_text(encoding="utf-8"))
        main = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "main"
        )
        called = [
            node.value.func.id
            for node in main.body
            if isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
        ]
        self.assertIn("check_checked_index", called)
        self.assertLess(called.index("check_active_plans"), called.index("check_checked_index"))

    def test_a_relocated_archive_directory_is_refused(self) -> None:
        """A symlink at docs, docs/plan or checked/ moves the whole archive."""

        module = load_module(PLANLIB, "relocated_checked_archive")
        for relocated in ("docs", "docs/plan", "docs/plan/checked"):
            with self.subTest(relocated=relocated):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    real = root / "elsewhere"
                    (real / "docs/plan/checked/2026/07/01-15").mkdir(parents=True)
                    (root / relocated).parent.mkdir(parents=True, exist_ok=True)
                    (root / relocated).symlink_to(real / relocated)
                    record = root / "docs/plan/checked/2026/07/01-15/001-example.md"
                    record.write_text(self.LEGACY_ARCHIVE_RECORD, encoding="utf-8")
                    index = root / "docs/plan/checked.md"
                    index.parent.mkdir(parents=True, exist_ok=True)
                    index.write_text(
                        self.CHECKED_INDEX_HEADER + self.CHECKED_ARCHIVE_ROW, encoding="utf-8"
                    )
                    with self.assertRaises(module.CheckedIndexError):
                        module.validate_checked_index(root)

    def test_unassigned_manifest_rejects_malformed_reasons_coverage_and_active_status(self):
        module = load_module(PLANLIB, "unassigned_manifest")
        acceptance = ["Keep authentic approval unresolved.", "Retain original refusal."]
        records = [{"acceptance_sha256": module.acceptance_digest(text), "reason": "Live acquisition verification is not assigned."} for text in acceptance]
        base = {"status": "backlog", "acceptance": acceptance, "validation_witness_schema": "1",
                "validation": ["git diff --check"], "focused_validation": ["python3 tests/focused.py"],
                "validation_witness_map": [], "validation_witness_unassigned": [json.dumps(r) for r in records]}
        self.assertEqual(module.validate_validation_witness_map(base), [])
        mutations = []
        for reason in ("", " ", "TBD", "t.b.d.", "x" * 241, "語" * 81, "\ud800", None,
                       *(f"reason{separator}continued" for separator in ("\n", "\r", "\r\n", "\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"))):
            changed = dict(records[0]);changed["reason"] = reason
            mutations.append({"validation_witness_unassigned": [json.dumps(changed), json.dumps(records[1])]})
        mutations.extend([
            {"status": "in_progress"}, {"status": "checked"}, {"validation_witness_schema": ""},
            {"validation_witness_unassigned": [json.dumps(records[0])]},
            {"validation_witness_unassigned": [json.dumps(records[0])] * 2},
            {"validation_witness_unassigned": [json.dumps(r) for r in reversed(records)]},
            {"validation_witness_unassigned": [json.dumps({**records[0], "witness": "git diff --check"}), json.dumps(records[1])]},
            {"validation_witness_map": [json.dumps({"acceptance_sha256": records[0]["acceptance_sha256"], "stage": "focused", "witness": "python3 tests/focused.py"})]},
        ])
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                with self.assertRaises(module.PlanError):
                    module.validate_validation_witness_map({**base, **mutation})

    def test_unassigned_lifecycle_refuses_before_plan_or_index_effects(self):
        module = load_module(PLANLIB, "unassigned_lifecycle")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            module.ROOT = root
            module.ACTIVE_DIR = root / "docs/plan/active"
            module.BACKLOG_DIR = root / "docs/plan/backlog"
            module.CHECKED_DIR = root / "docs/plan/checked"
            module.SHELVED_DIR = root / "docs/plan/shelved"
            module.PLAN = root / "docs/plan/plan.md"
            module.BACKLOG_DIR.mkdir(parents=True)
            module.ACTIVE_DIR.mkdir()
            module.PLAN.write_text("# Active Plan\n\nNo active development items.\n", encoding="utf-8")
            record = json.dumps({"acceptance_sha256": module.acceptance_digest("Keep approval unresolved."), "reason": "Authentic live approval has no assigned verification method."})
            text = "status: backlog\nvalidation_witness_unassigned:\n  - " + record + "\n\n## Tasks\n"
            source = module.BACKLOG_DIR / "991-unassigned.md"
            source.write_text(text, encoding="utf-8")
            before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            operations = [
                lambda: module.check_promotion("991", "docs/plan/backlog/991-unassigned.md", "docs/plan/active/991-unassigned.md"),
                lambda: module.copy_with_status_exclusive("docs/plan/backlog/991-unassigned.md", "docs/plan/active/991-unassigned.md", "in_progress"),
                lambda: module.require_predecessors_checked(source),
                lambda: module.status_text(text, "in_progress"),
                lambda: module.status_text(text, "checked"),
            ]
            for operation in operations:
                with self.assertRaises(module.PlanError):
                    operation()
                self.assertEqual({str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}, before)
            active = module.ACTIVE_DIR / source.name
            active.write_text(text.replace("status: backlog", "status: in_progress"), encoding="utf-8")
            before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            with self.assertRaises(module.PlanError):
                module.complete_transition("991", "docs/plan/active/991-unassigned.md", "in_progress")
            with self.assertRaises(module.PlanError):
                module.set_active_status("991", "docs/plan/active/991-unassigned.md", "in_progress", "ready_to_archive")
            self.assertEqual({str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}, before)


class PlanOverviewTest(unittest.TestCase):
    """Behavioral tests for the read-only plan overview entrypoints."""

    ROOT_ENTRYPOINT = ROOT / "scripts/render-plan-overview.py"
    PLAN_MANIFEST = "status: {status}\nprimary_invariant: example\n"

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.repository = Path(self.temp.name)
        for relative in ("docs/plan/active", "docs/plan/backlog", "docs/plan/checked/2026/01/01-15"):
            (self.repository / relative).mkdir(parents=True)
        self.planlib = load_module(PLANLIB, "plan_overview_reference_planlib")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, relative: str, content: str) -> Path:
        path = self.repository / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def write_plan(self, relative: str, *, status: str, title: str = "Example plan") -> Path:
        return self.write(relative, f"# {title}\n\n" + self.PLAN_MANIFEST.format(status=status))

    def write_index(self, text: str) -> Path:
        path = self.repository / "docs/plan/plan.md"
        path.write_text(text, encoding="utf-8")
        return path

    def run_overview(self, *arguments: str, entrypoint: Path | None = None):
        return subprocess.run(
            [
                sys.executable,
                str(self.ROOT_ENTRYPOINT if entrypoint is None else entrypoint),
                "--root",
                str(self.repository),
                *arguments,
            ],
            check=False,
            text=True,
            cwd=tempfile.gettempdir(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def snapshot(self) -> dict[str, bytes]:
        return {
            str(path.relative_to(self.repository)): path.read_bytes()
            for path in sorted(self.repository.rglob("*"))
            if path.is_file()
        }

    def planlib_accepts(self, text: str) -> bool:
        try:
            self.planlib.parse_active_index(text)
        except self.planlib.ActiveIndexError:
            return False
        return True

    def assert_refused(self, *arguments: str) -> None:
        """Require the entrypoint to refuse without output or a rewrite."""

        before = self.snapshot()
        for entrypoint in (self.ROOT_ENTRYPOINT,):
            with self.subTest(entrypoint=entrypoint.name):
                result = self.run_overview(*arguments, entrypoint=entrypoint)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("plan overview failed", result.stderr)
                self.assertEqual(result.stdout, "")
        self.assertEqual(self.snapshot(), before)

    def assert_accepted(self, *arguments: str) -> str:
        before = self.snapshot()
        outputs = set()
        for entrypoint in (self.ROOT_ENTRYPOINT,):
            with self.subTest(entrypoint=entrypoint.name):
                result = self.run_overview(*arguments, entrypoint=entrypoint)
                self.assertEqual(result.returncode, 0, result.stderr)
                outputs.add(result.stdout)
        self.assertEqual(len(outputs), 1)
        self.assertEqual(self.snapshot(), before)
        return outputs.pop()

    def populated_index(self) -> str:
        self.write_plan("docs/plan/active/281-example.md", status="in_progress")
        return "# Active Plan\n\nid\tpath\tstatus\n281\tdocs/plan/active/281-example.md\tin_progress\n"

    def test_blank_active_index_is_refused(self) -> None:
        self.write_index("")
        self.assertFalse(self.planlib_accepts(""))
        self.assert_refused("--json")

    def test_empty_marker_with_trailing_content_is_refused(self) -> None:
        text = "# Active Plan\n\nNo active development items.\nstray trailing content\n"
        self.write_index(text)
        self.assertFalse(self.planlib_accepts(text))
        self.assert_refused("--json")

    def test_missing_active_index_still_reports_no_active_rows(self) -> None:
        self.write_plan("docs/plan/backlog/290-waiting.md", status="backlog")
        self.assertFalse((self.repository / "docs/plan/plan.md").exists())
        rows = json.loads(self.assert_accepted("--json"))
        self.assertEqual([row["id"] for row in rows], ["290"])

    def test_canonical_documents_agree_with_the_shared_parser(self) -> None:
        accepted = {
            "empty": "# Active Plan\n\nNo active development items.\n",
            "populated": self.populated_index(),
        }
        for label, text in accepted.items():
            with self.subTest(document=label):
                self.write_index(text)
                self.assertTrue(self.planlib_accepts(text))
                self.assert_accepted("--json")

    def test_malformed_documents_agree_with_the_shared_parser(self) -> None:
        self.write_plan("docs/plan/active/281-example.md", status="in_progress")
        row = "281\tdocs/plan/active/281-example.md\tin_progress"
        rejected = {
            "crlf": "# Active Plan\r\n\r\nNo active development items.\r\n",
            "missing final newline": "# Active Plan\n\nNo active development items.",
            "double final newline": "# Active Plan\n\nNo active development items.\n\n",
            "header only": f"# Active Plan\n\n{self.planlib.ACTIVE_INDEX_HEADER}\n",
            "missing blank line": f"# Active Plan\n{self.planlib.ACTIVE_INDEX_HEADER}\n{row}\n",
            "duplicate id": f"# Active Plan\n\n{self.planlib.ACTIVE_INDEX_HEADER}\n{row}\n{row}\n",
            "wrong id": (
                f"# Active Plan\n\n{self.planlib.ACTIVE_INDEX_HEADER}\n"
                "282\tdocs/plan/active/281-example.md\tin_progress\n"
            ),
            "invalid status": (
                f"# Active Plan\n\n{self.planlib.ACTIVE_INDEX_HEADER}\n"
                "281\tdocs/plan/active/281-example.md\tbacklog\n"
            ),
            "literal backslash-t": (
                "# Active Plan\n\nid\\tpath\\tstatus\n"
                "281\\tdocs/plan/active/281-example.md\\tin_progress\n"
            ),
            "unadopted prose": "Plans we are working on right now.\n",
            "trailing row content": (
                f"# Active Plan\n\n{self.planlib.ACTIVE_INDEX_HEADER}\n{row}\nstray note\n"
            ),
        }
        for label, text in rejected.items():
            with self.subTest(document=label):
                self.write_index(text)
                self.assertFalse(self.planlib_accepts(text), label)
                self.assert_refused("--json")

    def test_index_status_disagreement_is_refused(self) -> None:
        self.write_plan("docs/plan/active/281-example.md", status="deferred")
        self.write_index(
            "# Active Plan\n\nid\tpath\tstatus\n281\tdocs/plan/active/281-example.md\tin_progress\n"
        )
        self.assert_refused("--json")

    def test_index_row_without_its_plan_file_is_refused(self) -> None:
        self.write_index(
            "# Active Plan\n\nid\tpath\tstatus\n281\tdocs/plan/active/281-example.md\tin_progress\n"
        )
        self.assert_refused("--json")

    def test_missing_requested_id_is_refused(self) -> None:
        self.write_index("# Active Plan\n\nNo active development items.\n")
        self.assert_refused("--json", "299")

    def test_duplicate_lifecycle_files_for_one_id_are_refused(self) -> None:
        self.write_index("# Active Plan\n\nNo active development items.\n")
        self.write_plan("docs/plan/backlog/290-waiting.md", status="backlog")
        self.write_plan("docs/plan/checked/2026/01/01-15/290-waiting.md", status="checked")
        self.assert_refused("--json", "290")

    def test_archived_and_shelved_ids_resolve(self) -> None:
        self.write_index("# Active Plan\n\nNo active development items.\n")
        self.write_plan("docs/plan/checked/2026/01/01-15/291-done.md", status="checked")
        self.write_plan("docs/plan/replanned/2026/01/01-15/292-replaced.md", status="replanned")
        self.write_plan("docs/plan/shelved/293-shelved.md", status="shelved")
        rows = json.loads(self.assert_accepted("--json", "291", "292", "293"))
        self.assertEqual(
            [(row["id"], row["status"]) for row in rows],
            [("291", "checked"), ("292", "replanned"), ("293", "shelved")],
        )

    def test_empty_backlog_renders_an_empty_table(self) -> None:
        self.write_index("# Active Plan\n\nNo active development items.\n")
        rendered = self.assert_accepted("--relative-to", "docs/plan/backlog/README.md")
        self.assertEqual(rendered, "| id | status | title | path |\n| --- | --- | --- | --- |\n")

    def test_markdown_links_stay_relative_to_the_report_path(self) -> None:
        self.write_index(self.populated_index())
        self.write_plan("docs/plan/backlog/290-waiting.md", status="backlog", title="Waiting plan")
        rendered = self.assert_accepted("--relative-to", "docs/plan/backlog/README.md")
        self.assertIn("[290](290-waiting.md)", rendered)
        rendered_from_root = self.assert_accepted("--relative-to", "README.md")
        self.assertIn("[290](docs/plan/backlog/290-waiting.md)", rendered_from_root)

    def test_active_row_is_resolved_for_a_requested_id(self) -> None:
        self.write_index(self.populated_index())
        rows = json.loads(self.assert_accepted("--json", "281"))
        self.assertEqual(
            [(row["id"], row["status"], row["path"]) for row in rows],
            [("281", "in_progress", "docs/plan/active/281-example.md")],
        )

    def test_the_overview_no_longer_carries_its_own_index_grammar(self) -> None:
        source = (ROOT / "scripts/project_workflow/plan_overview.py").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("No active development items.", source)
        self.assertIn("planlib", source)


if __name__ == "__main__":
    unittest.main()
