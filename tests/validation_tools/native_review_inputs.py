"""Real CLI/hook/receipt composition with explicitly offline runtime fixtures.

Synthetic receipts below prove protocol admission, never native invocation or
operational controller adoption. This task's genuine review remains separate.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest

from .support import ROOT, load_module


class NativeReviewInputsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.execution = load_module(ROOT / "tests/test-plan-execution-state.py",
                                    "review_input_execution_fixtures")

    def command(self, args, cwd, *, check=True, **kwargs):
        result = subprocess.run(list(map(str, args)), cwd=cwd, text=True,
                                capture_output=True, **kwargs)
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def fixture(self, *, generated=False, attributes=False, installed=False, declaration=False, nested=False,
                attribute_path="allowed.txt", attribute_driver="review-input"):
        fixture = self.execution.NecessityExecutionTest()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        prefix = Path(".project-agent-workflow/scripts") if generated else Path("scripts")
        if not installed:
            for name in ("run-sandboxed-plan-worker.py", "native_review_inputs.py",
                         "parent_authority.py", "plan_authoring.py"):
                source = (ROOT / "template/.project-agent-workflow/scripts" / name if generated
                          else ROOT / "scripts" / (Path(name) if name.startswith("run-")
                                                    else Path("project_workflow") / name))
                destination = fixture.repo / prefix / (
                    Path(name) if generated or name.startswith("run-") else Path("project_workflow") / name)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
        if attributes:
            (fixture.repo / ".gitattributes").write_text(
                f"{attribute_path} diff={attribute_driver} filter={attribute_driver}\n")
            if attribute_path != "allowed.txt":
                (fixture.repo / attribute_path).write_text("Original tracked product\n")
        fixture.setup_policy(generated=generated)
        if installed:
            self.assertTrue(generated)
            # Remove fixture-supplied managed code before actual copy/update.
            # Never repair an incomplete distribution with source-tree copies.
            shutil.rmtree(fixture.repo / ".project-agent-workflow")
            self.install_updated_template(fixture)
            self.command(["git", "add", "."], fixture.repo)
            self.command(["git", "commit", "-qm", "Exact installed update"], fixture.repo)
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
        (fixture.repo / "allowed.txt").write_text("PRIVATE_PRODUCT_BODY_SENTINEL\n")
        fixture.route()
        return fixture, fixture.repo / prefix / "run-sandboxed-plan-worker.py", original

    def prepare(self, fixture, runner, *extra, check=True):
        return self.command([sys.executable, runner, "prepare-native-review",
                             "--plan-execution-state", fixture.state,
                             "--orchestration-run-id", fixture.run_id,
                             "--lifecycle-state", fixture.lifecycle, *extra], fixture.repo, check=check)

    @staticmethod
    def snapshot(fixture):
        # Atime is an allowed consequence of reading; byte/mode/mtime/new-file
        # changes, including Git's stat-only index refresh, are not.
        return {str(path.relative_to(fixture.base)):
                (path.stat().st_mode, path.stat().st_mtime_ns,
                 hashlib.sha256(path.read_bytes()).hexdigest())
                for path in fixture.base.rglob("*") if path.is_file()}

    def admit_through_existing_consumers(self, fixture, prompt, *, generated=False, installed=False):
        packet = json.loads(prompt.splitlines()[-1])
        hook = (fixture.repo / ".project-agent-workflow/hooks/agent_log_event.py" if installed else
                ROOT / "template/.project-agent-workflow/hooks/agent_log_event.py" if generated else
                ROOT / ".codex/hooks/agent_log_event.py")
        self.command([sys.executable, hook, "--event", "UserPromptSubmit"], fixture.repo,
                     input=json.dumps({"prompt": prompt, "session_id": "prepared-consumer-offline-session"}),
                     env={**os.environ, "CODEX_AGENT_LOG_RUN_ID": "prepared-input-hook",
                          "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPYCACHEPREFIX": os.devnull})
        events = fixture.repo / ".agent-logs/prepared-input-hook/raw/events.jsonl"
        records = [json.loads(line) for line in events.read_text().splitlines()]
        starts = [row for row in records if row["event"] == "ReviewPacketStart"]
        self.assertEqual([row["payload"]["inherited_turns"] for row in starts], [0])
        observed_digest = starts[0]["payload"]["review_packet_digest"]
        self.assertEqual(observed_digest, self.execution.canonical_digest(packet))
        self.assertNotIn("PRIVATE_PRODUCT_BODY_SENTINEL", events.read_text())
        # Only the runtime/verdict remain explicitly synthetic offline evidence.
        # Formal admission must consume the real hook's exact packet-start bytes.
        receipt, manifest = fixture.receipt(session="prepared-consumer-offline-session")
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
                    "--event-id", "prepared-consumer-review", "--implementation-mode", "parent_direct",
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
                result = self.prepare(fixture, runner)
                self.assertEqual(self.snapshot(fixture), before)
                self.assertNotIn("PRIVATE_PRODUCT_BODY_SENTINEL", result.stdout)
                self.admit_through_existing_consumers(fixture, result.stdout, generated=generated)

    def test_missing_registry_lock_is_refused_not_recreated(self):
        fixture, runner, _ = self.fixture()
        fixture.reserve_review()
        lock = fixture.f.registry.with_name(fixture.f.registry.name + ".lock")
        lock.unlink()
        before = self.snapshot(fixture)
        result = self.prepare(fixture, runner, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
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
        result = self.prepare(fixture, runner, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.snapshot(fixture), before)

    def test_missing_reservation_and_foreign_identities_cannot_produce_a_packet(self):
        fixture, runner, _ = self.fixture()
        before = self.snapshot(fixture)
        result = self.prepare(fixture, runner, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.snapshot(fixture), before)
        fixture.reserve_review()
        foreign_lifecycle = fixture.file("foreign-lifecycle", {"foreign": True})
        for extra in (("--orchestration-run-id", "foreign-run"),
                      ("--lifecycle-state", foreign_lifecycle)):
            with self.subTest(extra=extra):
                before = self.snapshot(fixture)
                result = self.prepare(fixture, runner, *extra, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertEqual(self.snapshot(fixture), before)

    def test_changed_target_or_specification_cannot_reuse_current_reservation(self):
        for relative in ("allowed.txt", "AGENTS.md"):
            with self.subTest(changed=relative):
                fixture, runner, _ = self.fixture()
                fixture.reserve_review()
                (fixture.repo / relative).write_text("Changed exact review input\n")
                before = self.snapshot(fixture)
                result = self.prepare(fixture, runner, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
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
        self.prepare(fixture, runner, "--before-evidence", output)
        result = self.prepare(fixture, runner, "--after-evidence", output, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.snapshot(fixture), before)

    def test_explicit_current_output_composes_but_private_unbound_bytes_do_not(self):
        fixture, runner, _ = self.fixture()
        fixture.record("focused_validation", fixture.capture("focused_validation"))
        fixture.reserve_review()
        output = fixture.base / "recorded-output"
        output.write_bytes(b"")
        output.chmod(0o600)
        self.prepare(fixture, runner, "--after-evidence", output)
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
                result = self.prepare(fixture, runner, *extra, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("PRIVATE_EVIDENCE_SENTINEL", result.stderr)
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
                result = self.prepare(fixture, runner, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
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
                result = self.prepare(fixture, runner, check=False)
                self.assertFalse(marker.exists(), "refusal must precede every Git filter execution")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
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
        result = self.prepare(fixture, runner, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertFalse(marker.exists())
        self.assertEqual(self.snapshot(fixture), before)

    def test_optional_authoring_input_is_structural_not_authority_or_caller_prose(self):
        fixture, runner, original = self.fixture(declaration=True)
        fixture.reserve_review()
        before = self.snapshot(fixture)
        result = self.prepare(fixture, runner, "--authoring-input", original)
        self.assertEqual(self.snapshot(fixture), before)
        self.assertNotIn("PRIVATE_AUTHORING_CLAIM_SENTINEL", result.stdout)
        self.assertIsNone(fixture.snapshot()["current_work"]["accepted"])
        # A caller's claim can change without changing any rendered contract.
        # It remains absent from the request, not promoted into observed proof.
        data = json.loads(original.read_text())
        data["witnesses"][0]["claim"] = "ANOTHER_UNPROVEN_CALLER_CLAIM"
        data["requirements"][0]["text"] = "UNBOUND_ORIGINAL_REQUIREMENT_SENTINEL"
        original.write_text(json.dumps(data))
        result = self.prepare(fixture, runner, "--authoring-input", original)
        self.assertNotIn("ANOTHER_UNPROVEN_CALLER_CLAIM", result.stdout)
        self.assertNotIn("UNBOUND_ORIGINAL_REQUIREMENT_SENTINEL", result.stdout)
        data["acceptance_items"][0]["text"] = "A different acceptance requirement."
        original.write_text(json.dumps(data))
        result = self.prepare(fixture, runner, "--authoring-input", original, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        data["PRIVATE_UNKNOWN_KEY_SENTINEL"] = "ghp_" + "x" * 36
        original.write_text(json.dumps(data))
        result = self.prepare(fixture, runner, "--authoring-input", original, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("PRIVATE_UNKNOWN_KEY_SENTINEL", result.stderr)
        self.assertNotIn("ghp_" + "x" * 36, result.stderr)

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
        old = self.command([sys.executable, runner, "prepare-native-review",
                            "--plan-execution-state", fixture.state,
                            "--orchestration-run-id", fixture.run_id,
                            "--lifecycle-state", fixture.lifecycle], fixture.repo, check=False)
        self.assertNotEqual(old.returncode, 0)
        self.assertEqual(old.stdout, "")
        self.overlay_current_template(source)
        self.command(["git", "add", "."], source)
        self.command(["git", "commit", "-qm", "Current exact template candidate"], source)
        self.command(["git", "tag", "v99.33.1"], source)
        self.command([sys.executable, "-m", "copier", "update", "--trust", "--defaults",
                      "--vcs-ref", "v99.33.1"], fixture.repo)
        self.assertEqual(bridge.read_bytes(), bridge_bytes)

    def test_versioned_installed_update_reaches_real_consumer_and_preserves_user_bridge(self):
        fixture, runner, _ = self.fixture(generated=True, installed=True)
        fixture.reserve_review()
        result = self.prepare(fixture, runner)
        self.admit_through_existing_consumers(fixture, result.stdout, generated=True, installed=True)
