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

from .support import PLAN_ARCHIVE, PLANLIB, PLAN_COMMAND_MODULES, ROOT, load_module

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

    # Stage D-5 (#136): the seven execution-group / active-plan tests
    # that called the root checker's check_execution_groups() and
    # check_active_plans() retired with the APIs themselves. B3 removed
    # live-plan validation from the root checker (the root plan
    # lifecycle is closed and archived), and no surviving component
    # validates execution-group descriptions or live active-index
    # group membership — the template group machinery retires in B4.
    # The archive-side duties that do survive (checked-index
    # resolution, plan-ID uniqueness, the empty active index) keep
    # their own coverage below and in the checker's live run.

    def test_execution_group_is_a_recognized_manifest_scalar(self) -> None:
        # Stage D-5R B4 (#136): the planlib half of this test retired
        # with the template planlib. What survives is the root
        # checker's admission contract for historical inputs, asserted
        # both as the scalar key set and behaviorally: an otherwise
        # valid admitted manifest carrying execution_group as a scalar
        # is accepted. (Disposition per the 2026-12-12 Codex
        # consultation on the retained-test findings.)
        root_policy = load_module(self.ROOT_POLICY, "root_policy_scalars")
        self.assertIn("execution_group", root_policy.ADMISSION_SCALAR_KEYS)
        text = self.admission_plan_text(
            execution_group="execution_group: docs/plan/execution-groups/alpha-beta.json\n",
        )
        values = root_policy.parse_plan_manifest(text)
        self.assertEqual(
            values["execution_group"], "docs/plan/execution-groups/alpha-beta.json"
        )
        root_policy.check_plan_admission("docs/plan/active/900-example.md", values)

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
        "docs/agent/SPEC_WORK_LOG.md",
        "template/.project-agent-workflow/docs/agent/SPEC_WORK_LOG.md",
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



    def tier_one_plan_text(self, acceptance: list[str]) -> str:
        """Render one admitted Tier 1 plan carrying the given acceptance items."""

        body = "acceptance:\n" + "".join(f"  - {item}\n" for item in acceptance)
        return self.admission_plan_text(
            implementation_tier="implementation_tier: 1\n",
            acceptance=body if acceptance else "acceptance:\n",
        )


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


    def test_owner_return_conditions_refuse_ambiguous_sources(self) -> None:
        # Stage D-5R B4 (#136): this test ran the generated lint's
        # --print-owner-boundaries mode against the template
        # preserved-plans specification. Both retired in B4; the
        # definition block moved into the generated orchestration
        # specification and the projection survives as
        # plan_archive.owner_return_conditions, which the root checker
        # consumes. The matrix now asserts the projection directly
        # (ValueError, not a CLI exit status).
        module = load_module(PLAN_ARCHIVE, "owner_return_projection")
        original = (
            ROOT / "template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
        ).read_text(encoding="utf-8")
        start = "<!-- owner-return-conditions:start -->"
        end = "<!-- owner-return-conditions:end -->"
        prefix, remainder = original.split(start, 1)
        definition, suffix = remainder.split(end, 1)
        block = start + definition + end

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            relative = ".project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
            source = root / relative
            source.parent.mkdir(parents=True)
            source.write_text(original, encoding="utf-8")

            projection = module.owner_return_conditions(root, relative)
            self.assertEqual(projection["source"], relative)
            self.assertEqual(
                projection["source_digest"],
                "sha256:" + hashlib.sha256(original.encode("utf-8")).hexdigest(),
            )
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
                    with self.assertRaises(ValueError):
                        module.owner_return_conditions(root, relative)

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






    ACTIVE_INDEX_ROW = "281\tdocs/plan/active/281-example.md\tin_progress"
    ACTIVE_INDEX_EMPTY = "# Active Plan\n\nNo active development items.\n"
    ACTIVE_INDEX_POPULATED = f"# Active Plan\n\nid\tpath\tstatus\n{ACTIVE_INDEX_ROW}\n"
    # Stage D-5R B4 (#136): the planlib and generated-restructure
    # grammar readers retired with the template machinery; the root
    # policy checker and the root restructuring tool (until B5) keep
    # reading the one grammar.
    ACTIVE_INDEX_GRAMMAR_MODULES = (
        ("root policy", ROOT / "scripts/check-root-agent-policy.py"),
        ("restructure", ROOT / "tests/fixtures/execution-state-era/root-managed/restructure-plan.py"),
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
                # Stage D-5R B3 (#136) renamed the root canonical spec to
                # SPEC_EXECUTION_STATE.md. Its generated counterpart was
                # the preserved-plans specification until B4 retired
                # that file and moved the owner-return definition into
                # the generated orchestration specification, so the
                # blanket prefix mapping needs the per-side name.
                counterpart = relative.removeprefix(".codex/")
                if counterpart == "docs/agent/SPEC_EXECUTION_STATE.md":
                    counterpart = "docs/agent/SPEC_ORCHESTRATION.md"
                paths.add("template/.project-agent-workflow/" + counterpart)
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
        # Stage D-5R B4 retired the lint/format plan-docs helpers from
        # the template; their counterparts are the pinned era bytes, and
        # a legacy bridge delegates to the adopting project's own era
        # copy, so the era toolset also satisfies the existence rule
        # (Amendment 11).
        era_managed = ROOT / "tests/fixtures/execution-state-era/managed"
        legacy_tables = (
            module.LEGACY_PYTHON_SCRIPT_ARGUMENTS,
            module.LEGACY_SHELL_SCRIPT_ARGUMENTS,
            module.LEGACY_DIRECT_SCRIPT_ARGUMENTS,
        )
        for table in legacy_tables:
            for legacy in table:
                with self.subTest(legacy=legacy):
                    self.assertTrue(
                        (template_scripts / Path(legacy).name).is_file()
                        or (era_managed / Path(legacy).name).is_file(),
                        legacy,
                    )

    def test_template_planning_docs_route_keeps_the_parent_required_specs(self) -> None:
        index = (
            ROOT / "template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja"
        ).read_text(encoding="utf-8")
        block = index.split("  planning_docs:\n", 1)[1].split("\n  work_log:", 1)[0]
        required = block.split("    required:\n", 1)[1].split("    conditional:", 1)[0]
        # Existing plan manifests enumerate the parent revision's required
        # specifications; the route must not retroactively require a spec
        # they could not have listed (batch D3-B6). Stage D-5R B4 retired
        # the preserved-plans specification itself, so the route no longer
        # names it: update-time compatibility is carried by the update
        # validator's content-classified deletion of that file and by
        # era-pinned validation of historical manifests (Amendment 11,
        # consultation 2026-12-12-stageD5-impl-b5-followthrough-r3 Q1).
        self.assertNotIn("SPEC_PRESERVED_PLANS.md", required)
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

    # Stage D-5R B4 (#136): the completion-gate variant machinery and
    # its test family retired here. The family ran the template gate's
    # plan branch, the completion/finalization transitions and the
    # completion-evidence probe in generated fixtures; all three
    # subjects retired in B4 (the gate survives slimmed, below). The
    # generated-lint test family and the planlib-subject tests retired
    # in the same batch: the lint and the library are deleted, the
    # checked-index rules they shared survive in plan_archive with
    # their own tests, and the root checker's admission tests cover
    # the surviving admission path. (Dispositions per the 2026-12-12
    # Codex consultation on B4 test dispositions.)

    def test_installed_gate_plans_only_bypasses_the_worktree_check(self) -> None:
        """Pin the slimmed template gate's surviving contract.

        --plans-only is hook compatibility: it judges nothing and
        passes even in a dirty worktree, while the default invocation
        refuses a dirty worktree and passes a clean one.
        """

        gate_source = (
            ROOT / "template/.project-agent-workflow/scripts/check-agent-completion.sh"
        )
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            gate = repo / ".project-agent-workflow/scripts/check-agent-completion.sh"
            gate.parent.mkdir(parents=True)
            gate.write_bytes(gate_source.read_bytes())
            gate.chmod(0o755)
            (repo / "tracked.txt").write_text("clean\n", encoding="utf-8")
            for args in (("init", "-q"), ("config", "user.email", "test@example.invalid"),
                         ("config", "user.name", "Test"), ("add", "-A"),
                         ("-c", "commit.gpgsign=false", "commit", "-qm", "install gate")):
                subprocess.run(["git", *args], cwd=repo, check=True)

            def run_gate(*argv: str) -> subprocess.CompletedProcess:
                return subprocess.run(
                    ["sh", str(gate), *argv],
                    cwd=repo, text=True,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                )

            self.assertEqual(run_gate().returncode, 0)
            (repo / "tracked.txt").write_text("dirty\n", encoding="utf-8")
            refused = run_gate()
            self.assertEqual(refused.returncode, 1)
            self.assertIn("dirty worktree blocks completion report", refused.stderr)
            self.assertEqual(run_gate("--plans-only").returncode, 0)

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



    UNADOPTED_ACTIVE_INDEXES = frozenset(
        {"blank file", "newline only", "content before the title", "leading blank line"}
    )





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

    # Stage D-5R B4 (#136): the generated restructuring row retired
    # with the template tool. The root row keeps the vintage matrix
    # alive until the root tool retires in B5.
    RESTRUCTURE_MODULES = (
        # Stage D-5R B5 retired the root restructure tool; the vintage
        # tests resolve historical archives, so they load the pinned
        # era bytes (Amendment 11, consultation
        # 2026-12-12-stageD5-impl-b5-followthrough-r2 Q1).
        ("root", ROOT / "tests/fixtures/execution-state-era/root-managed/restructure-plan.py"),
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


    def test_the_shared_check_reads_an_archive_older_than_todays_manifest(self) -> None:
        """The index relationship is judged; archive vintage is not re-linted."""

        module = load_module(PLAN_ARCHIVE, "shared_checked_index_vintage")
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
        module = load_module(PLAN_ARCHIVE, "repository_checked_index")
        rows = module.validate_checked_index(ROOT)
        self.assertGreater(len(rows), 0)
        for plan_id, path in rows:
            self.assertTrue(path.startswith("docs/plan/checked/"), path)
            self.assertTrue(Path(path).name.startswith(f"{plan_id}-"), path)

    def test_the_root_policy_run_carries_the_checked_index_call(self) -> None:
        """The call must stay an unconditional statement on the ordinary path.

        Stage D-5 (#136): the former ordering clause against
        check_active_plans() left with that call in B3; the surviving
        invariant is that an ordinary root policy run validates the
        checked archive index.
        """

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

    def test_a_relocated_archive_directory_is_refused(self) -> None:
        """A symlink at docs, docs/plan or checked/ moves the whole archive."""

        module = load_module(PLAN_ARCHIVE, "relocated_checked_archive")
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


# PlanOverviewTest retired in B4 (stage D-5, Amendment 4 addendum 3):
# the overview entrypoints (scripts/render-plan-overview.py and
# scripts/project_workflow/plan_overview.py) retire in B4, pulled
# forward from B5 because the tool loads the active-index grammar
# from the template planlib that B4 deletes. Its subject — a live
# overview of the plan indexes — ceased when the root index closed
# in B3; the root checker keeps enforcing that closure.
