"""Consumer-visible PR intake regressions with isolated inert GitHub fixtures."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import select
import socket
import stat
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch

from .support import ROOT, load_module

HEAD = "a" * 40
BASE = "b" * 40
MODULE = ROOT / "scripts/project_workflow/pr_review_intake.py"
CLI = ROOT / "scripts/pr-review-intake.py"


def snapshot() -> dict:
    def row(identity: int, *, author: str = "alice", kind: str = "User", body: str = "Check the changed return path.") -> dict:
        return {"id": identity, "body": body, "user": {"login": author, "type": kind},
                "updated_at": "2026-10-13T01:00:00Z", "submitted_at": "2026-10-13T01:00:00Z",
                "html_url": f"https://github.com/example/project/pull/7#discussion_r{identity}"}
    inline = row(7)
    inline.update(path="src/main.py", line=9, original_line=8, commit_id="c" * 40,
                  original_commit_id="d" * 40, pull_request_review_id=7)
    review = row(7)
    review.update(state="CHANGES_REQUESTED", commit_id="c" * 40)
    return {"repository": {"id": 13, "full_name": "example/project"},
            "pull_request": {"id": 17, "number": 7, "state": "open", "merged": False,
                             "updated_at": "2026-10-13T01:00:00Z",
                             "head": {"sha": HEAD, "repo": {"id": 13}},
                             "base": {"sha": BASE, "repo": {"id": 13}}},
            "review_comments": [inline, row(8, author="review-bot[bot]", kind="Bot")],
            "reviews": [review],
            "conversation_comments": [row(7), row(8, author="operator")],
            "diff": "diff --git a/src/main.py b/src/main.py\n+return corrected\n",
            "ci": {"head_sha": HEAD,
                   "checks": [{"id": 5, "name": "required", "head_sha": HEAD,
                               "status": "completed", "conclusion": "success"}],
                   "statuses": [{"id": 6, "context": "legacy", "state": "pending"}]},
            "self_login": "operator", "allowed_bots": [],
            "observed_at": "2026-10-13T01:01:00Z"}


class PrReviewIntakeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.state = self.base / "state.json"
        self.input = self.base / "snapshot.json"
        self.module = load_module(MODULE, "intake_test_module")
        self.generated = self.base / "generated"
        directory = self.generated / ".project-agent-workflow/scripts"
        directory.mkdir(parents=True)
        for name in ("pr-review-intake.py", "pr_review_intake.py", "template-feedback.py", "check-external-service-policy.py"):
            shutil.copy2(ROOT / "template/.project-agent-workflow/scripts" / name, directory / name)
        policy = self.generated / "docs/agent/external-services.yaml"
        policy.parent.mkdir(parents=True)
        shutil.copy2(ROOT / "docs/agent/external-services.yaml", policy)
        self.generated_cli = directory / "pr-review-intake.py"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_cli(self, command: str, *args: str, generated: bool = False,
                state: Path | None = None, environment: dict | None = None) -> subprocess.CompletedProcess:
        cli = self.generated_cli if generated else CLI
        return subprocess.run([sys.executable, "-B", str(cli), command, "--state", str(state or self.state), *args],
                              cwd=self.generated if generated else ROOT, env=environment,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=20)

    def ingest(self, value: dict | None = None, *, generated: bool = False) -> dict:
        self.input.write_text(json.dumps(value if value is not None else snapshot()))
        result = self.run_cli("reconcile", "--snapshot", str(self.input), generated=generated)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    @staticmethod
    def item(report: dict, key: str = "review_comment:7") -> dict:
        return next(item for item in report["items"] if item["item"] == key)

    def decision_args(self, report: dict, key: str = "review_comment:7", *, judgment: str = "valid") -> list[str]:
        item = self.item(report, key)
        return ["--item", key, "--revision", item["revision"], "--head", item["head_sha"],
                "--target-digest", item["target_digest"], "--judgment", judgment,
                "--reason", "The exact changed return path contradicts the required error contract.",
                "--evidence", "src/main.py:9@" + HEAD, "--assessor", "isolated-test-analyst"]

    def decide(self, report: dict, key: str = "review_comment:7", *, generated: bool = False) -> dict:
        result = self.run_cli("classify", *self.decision_args(report, key), generated=generated)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_three_source_kinds_same_id_and_body_are_not_collapsed(self) -> None:
        result = self.ingest()
        self.assertEqual(result["pending_items"], ["conversation_comment:7", "review:7", "review_comment:7"])
        sources = [self.item(result, key)["source"] for key in result["pending_items"]]
        self.assertEqual([source["kind"] for source in sources], ["conversation_comment", "review", "review_comment"])
        self.assertEqual(sources[0]["body_digest"], sources[1]["body_digest"])
        self.assertNotEqual(self.item(result, "review:7")["revision"], self.item(result, "conversation_comment:7")["revision"])
        self.assertEqual(self.item(result)["source"]["context"]["original_commit_id"], "d" * 40)
        self.assertEqual(result["pull_request"]["ci"]["head_sha"], HEAD)
        self.assertEqual(result["pull_request"]["ci"]["statuses"][0]["state"], "pending")
        self.assertFalse(result["grants_authority"])

    def test_root_generated_edit_head_and_decision_history(self) -> None:
        for generated in (False, True):
            with self.subTest(generated=generated):
                self.state.unlink(missing_ok=True)
                value = snapshot()
                first = self.ingest(value, generated=generated)
                accepted = self.decide(first, generated=generated)
                old = self.item(accepted)
                self.assertEqual(old["status"], "classified")
                self.assertEqual(old["decision"]["judgment"], "valid")
                original_items = json.loads(self.state.read_text())["items"]
                repeated = self.ingest(value, generated=generated)
                self.assertEqual(json.loads(self.state.read_text())["items"], original_items)
                self.assertEqual(self.item(repeated)["decision"], old["decision"])
                value["review_comments"][0]["body"] = "Edited finding with a new counterexample."
                edited = self.ingest(value, generated=generated)
                self.assertEqual(self.item(edited)["status"], "unclassified")
                self.assertIsNone(self.item(edited)["decision"])
                self.assertNotEqual(self.item(edited)["revision"], old["revision"])
                retained = json.loads(self.state.read_text())["items"]["review_comment:7"]["versions"]
                self.assertEqual(retained[0]["decisions"][-1], old["decision"])
                second_decision = self.decide(edited, generated=generated)
                value["pull_request"]["head"]["sha"] = "e" * 40
                value["ci"]["head_sha"] = "e" * 40
                value["ci"]["checks"][0]["head_sha"] = "e" * 40
                changed = self.ingest(value, generated=generated)
                self.assertEqual(self.item(changed)["status"], "unclassified")
                self.assertEqual(self.item(changed)["revision"], self.item(second_decision)["revision"])
                self.assertNotEqual(changed["target_digest"], second_decision["target_digest"])
                self.assertIsNone(self.item(changed)["decision"])

    def test_changed_base_diff_and_source_location_invalidate_classification(self) -> None:
        value = snapshot()
        old = self.decide(self.ingest(value))
        value["pull_request"]["base"]["sha"] = "f" * 40
        value["diff"] += "-previous baseline behavior\n"
        current = self.ingest(value)
        self.assertEqual(current["pull_request"]["head_sha"], HEAD)
        self.assertNotEqual(current["target_digest"], old["target_digest"])
        self.assertIsNone(self.item(current)["decision"])
        previous_revision = self.item(current)["revision"]
        value["review_comments"][0]["path"] = "src/alternate.py"
        moved = self.ingest(value)
        self.assertNotEqual(self.item(moved)["revision"], previous_revision)
        self.assertEqual(self.item(moved)["source"]["body_digest"], self.item(current)["source"]["body_digest"])

    def test_multiline_location_changes_reopen_classification_and_keep_old_decisions(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            value = snapshot()
            value["review_comments"][0].update(start_line=2, original_start_line=1, start_side="RIGHT")
            for field, replacement in (("start_line", 5), ("original_start_line", 4), ("start_side", "LEFT")):
                with self.subTest(generated=generated, field=field):
                    previous = self.decide(self.ingest(value, generated=generated), generated=generated)
                    old = self.item(previous)
                    value["review_comments"][0][field] = replacement
                    current = self.ingest(value, generated=generated)
                    self.assertEqual(self.item(current)["status"], "unclassified")
                    self.assertIsNone(self.item(current)["decision"])
                    self.assertNotEqual(self.item(current)["revision"], old["revision"])
                    self.assertEqual(self.item(current)["source"]["context"][field], replacement)
                    versions = json.loads(self.state.read_text())["items"]["review_comment:7"]["versions"]
                    self.assertEqual(versions[-2]["decisions"][-1], old["decision"])

    def test_credential_shaped_logins_refuse_without_output_or_state_replacement(self) -> None:
        marker = "sk-" + "A" * 24
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.ingest(generated=generated)
            before = self.state.read_bytes()
            for field in ("self_login", "allowed_bots", "author"):
                with self.subTest(generated=generated, field=field):
                    value = snapshot()
                    if field == "author":
                        value["review_comments"][0]["user"]["login"] = marker
                    else:
                        value[field] = [marker] if field == "allowed_bots" else marker
                    self.input.write_text(json.dumps(value))
                    result = self.run_cli("reconcile", "--snapshot", str(self.input), generated=generated)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(self.state.read_bytes(), before)
                    self.assertNotIn(marker, result.stdout + result.stderr)

    def test_argument_errors_never_echo_credentials_or_replace_state(self) -> None:
        marker = "sk-" + "A" * 24
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            current = self.ingest(generated=generated)
            before = self.state.read_bytes()
            classification = self.decision_args(current, judgment=marker)
            cases = (
                ("collect", ["--repository", "example/project", "--pr", marker]),
                ("classify", classification),
                ("report", ["--" + marker]),
                (marker, []),
            )
            for command, arguments in cases:
                with self.subTest(generated=generated, command=command):
                    result = self.run_cli(command, *arguments, generated=generated)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotIn(marker, result.stdout + result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(self.state.read_bytes(), before)

    def test_missing_or_unknown_whole_review_state_never_becomes_actionable(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.ingest(generated=generated)
            before = self.state.read_bytes()
            for label, invalid in (("missing", None), ("unknown", "PENDING_REVIEW"), ("non_text", [])):
                with self.subTest(generated=generated, state=label):
                    value = snapshot()
                    if label == "missing":
                        del value["reviews"][0]["state"]
                    else:
                        value["reviews"][0]["state"] = invalid
                    self.input.write_text(json.dumps(value))
                    result = self.run_cli("reconcile", "--snapshot", str(self.input), generated=generated)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(self.state.read_bytes(), before)
                    self.assertNotIn("Traceback", result.stderr)

                    altered = json.loads(before)
                    version = altered["items"]["review:7"]["versions"][-1]
                    if label == "missing":
                        del version["source"]["context"]["state"]
                    else:
                        version["source"]["context"]["state"] = invalid
                    version["revision"] = self.module.digest(self.module.canonical(version["source"]))
                    self.state.write_text(json.dumps(altered))
                    retained = self.state.read_bytes()
                    result = self.run_cli("report", generated=generated)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")
                    self.assertEqual(self.state.read_bytes(), retained)
                    self.assertNotIn("Traceback", result.stderr)
                    self.state.write_bytes(before)

    def test_unrenderable_report_preserves_observation_and_decisions(self) -> None:
        previous = self.decide(self.ingest())
        before = self.state.read_bytes()
        value = snapshot()
        value["review_comments"] = [copy.deepcopy(value["review_comments"][0]) for _ in range(40)]
        for identity, row in enumerate(value["review_comments"], 1):
            row["id"] = identity
            row["html_url"] = f"https://github.com/example/project/pull/7#discussion_r{identity}"
            row["path"] = "src/" + "p" * 100
        candidate = self.module.reconcile(json.loads(before), self.module.normalize(value, "supplied_snapshot"))
        state_bytes = self.module.canonical(candidate)
        report_bytes = self.module.canonical(self.module.report(candidate))
        self.assertGreater(len(report_bytes), len(state_bytes))
        self.input.write_text(json.dumps(value))
        output, errors = StringIO(), StringIO()
        # Scale only this record bound; exercise the real CLI transaction and
        # filesystem with a valid state whose rendered report exceeds it.
        with patch.object(self.module, "MAX_BYTES", len(state_bytes)), redirect_stdout(output), redirect_stderr(errors):
            result = self.module.main(["reconcile", "--state", str(self.state), "--snapshot", str(self.input)],
                                      script_dir=ROOT / "scripts")
        self.assertEqual(result, 1)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("size limit", errors.getvalue())
        self.assertEqual(self.state.read_bytes(), before)
        restored = json.loads(self.run_cli("report").stdout)
        self.assertEqual(self.item(restored)["decision"], self.item(previous)["decision"])

    def test_self_and_bot_exclusions_are_explicit_and_allowlist_reconciliation_reopens_bot(self) -> None:
        value = snapshot()
        result = self.ingest(value)
        self.assertEqual(self.item(result, "conversation_comment:8")["excluded_reason"], "self_response")
        self.assertEqual(self.item(result, "review_comment:8")["excluded_reason"], "bot_not_allowed")
        value["allowed_bots"] = ["review-bot[bot]"]
        allowed = self.ingest(value)
        self.assertEqual(self.item(allowed, "review_comment:8")["status"], "unclassified")
        self.assertEqual(self.item(allowed, "conversation_comment:8")["status"], "excluded")
        empty = copy.deepcopy(value["reviews"][0]); empty["id"] = 9; empty["body"] = ""; empty["state"] = "APPROVED"
        value["reviews"].append(empty)
        result = self.ingest(value)
        self.assertEqual(self.item(result, "review:9")["excluded_reason"], "no_review_text")
        self.assertIsNone(self.item(result, "review:9")["decision"])

    def test_disappeared_source_retains_history_and_is_not_pending(self) -> None:
        value = snapshot()
        old = self.decide(self.ingest(value))
        value["review_comments"] = value["review_comments"][1:]
        current = self.ingest(value)
        self.assertEqual(self.item(current)["status"], "absent")
        self.assertEqual(self.item(current)["decision"], self.item(old)["decision"])
        self.assertNotIn("review_comment:7", current["pending_items"])

    def test_hostile_and_secret_body_is_inert_and_not_retained(self) -> None:
        value = snapshot()
        marker = self.base / "must-not-execute"
        body = "$(touch " + str(marker) + ")\n" + "ghp_" + "Z" * 40
        value["review_comments"][0]["body"] = body
        result = self.ingest(value)
        expected = "sha256:" + hashlib.sha256(body.encode()).hexdigest()
        self.assertEqual(self.item(result)["source"]["body_digest"], expected)
        self.assertNotIn(body, self.state.read_text())
        self.assertNotIn("ghp_" + "Z" * 40, json.dumps(result))
        self.assertFalse(marker.exists())
        self.assertFalse(result["grants_authority"])

    def test_stale_or_excluded_decisions_refuse_without_changing_state(self) -> None:
        first = self.ingest()
        before = self.state.read_bytes()
        cases = []
        for option, value in (("--head", "f" * 40), ("--revision", "sha256:" + "0" * 64),
                              ("--target-digest", "sha256:" + "0" * 64)):
            args = self.decision_args(first); args[args.index(option) + 1] = value; cases.append(args)
        cases.extend([self.decision_args(first, "review_comment:8"), self.decision_args(first, "conversation_comment:8")])
        for args in cases:
            with self.subTest(args=args):
                result = self.run_cli("classify", *args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("PR review intake refused:", result.stderr)
                self.assertEqual(self.state.read_bytes(), before)

    def test_judgment_requires_evidence_and_safe_reason_and_preserves_prior_decisions(self) -> None:
        first = self.ingest()
        before = self.state.read_bytes()
        for reason in ("", "ghp_" + "Q" * 40):
            args = self.decision_args(first); args[args.index("--reason") + 1] = reason
            result = self.run_cli("classify", *args)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(self.state.read_bytes(), before)
            self.assertNotIn("Q" * 40, result.stderr)
        args = self.decision_args(first); at = args.index("--evidence"); del args[at:at + 2]
        self.assertNotEqual(self.run_cli("classify", *args).returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        for judgment in ("valid", "partly_valid", "unsubstantiated", "specification_decision"):
            result = self.run_cli("classify", *self.decision_args(first, judgment=judgment))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.item(json.loads(result.stdout))["decision"]["judgment"], judgment)
        decisions = json.loads(self.state.read_text())["items"]["review_comment:7"]["versions"][-1]["decisions"]
        self.assertEqual([item["judgment"] for item in decisions], list(self.module.JUDGMENTS))
        self.assertTrue(all(item["provenance"] == "analyst_declared" for item in decisions))

    def test_closed_merged_and_foreign_repo_cannot_be_classified_or_overwrite_state(self) -> None:
        first = self.ingest()
        value = snapshot(); value["pull_request"]["state"] = "closed"; value["pull_request"]["merged"] = True
        closed = self.ingest(value)
        self.assertEqual(self.item(closed)["status"], "inactive_pr")
        before = self.state.read_bytes()
        self.assertNotEqual(self.run_cli("classify", *self.decision_args(first)).returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        for change in ("fork", "different_pr", "old_ci"):
            value = snapshot()
            if change == "fork": value["pull_request"]["head"]["repo"]["id"] = 999
            elif change == "different_pr": value["pull_request"]["id"] = 99
            else: value["ci"]["checks"][0]["head_sha"] = "f" * 40
            self.input.write_text(json.dumps(value))
            result = self.run_cli("reconcile", "--snapshot", str(self.input))
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(self.state.read_bytes(), before)

    def test_malformed_snapshot_and_state_refuse_without_traceback_or_mutation(self) -> None:
        self.ingest()
        before = self.state.read_bytes()
        malformed = snapshot(); del malformed["reviews"]
        array_state = snapshot(); array_state["pull_request"]["state"] = []
        array_author = snapshot(); array_author["reviews"][0]["user"]["type"] = {}
        duplicate = json.dumps(snapshot())[:-1] + ', "self_login": "different"}'
        for raw in (json.dumps(malformed), json.dumps(array_state), json.dumps(array_author), duplicate, '{"value":1e999}'):
            self.input.write_text(raw)
            result = self.run_cli("reconcile", "--snapshot", str(self.input))
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(self.state.read_bytes(), before)
        altered = json.loads(before)
        altered["grants_authority"] = True
        self.state.write_text(json.dumps(altered))
        retained = self.state.read_bytes()
        result = self.run_cli("report")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.state.read_bytes(), retained)

    def test_symlink_hardlink_fifo_and_permissions_refuse_without_replacing_target(self) -> None:
        self.ingest()
        original = self.state.read_bytes()
        target = self.base / "retained.json"
        shutil.copy2(self.state, target)
        self.state.unlink(); self.state.symlink_to(target)
        result = self.run_cli("report")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(target.read_bytes(), original)
        self.state.unlink(); os.link(target, self.state)
        self.assertNotEqual(self.run_cli("report").returncode, 0)
        self.assertEqual(target.read_bytes(), original)
        self.state.unlink(); os.mkfifo(self.state)
        self.assertNotEqual(self.run_cli("report").returncode, 0)
        self.state.unlink(); self.state.write_bytes(original); self.state.chmod(0o644)
        self.assertNotEqual(self.run_cli("report").returncode, 0)
        self.assertEqual(self.state.read_bytes(), original)

    def test_pending_review_keeps_unknown_time_without_becoming_actionable(self) -> None:
        value = snapshot()
        review = value["reviews"][0]
        review.pop("updated_at")
        review["submitted_at"] = None
        review["state"] = "PENDING"
        pending = self.ingest(value)
        item = self.item(pending, "review:7")
        self.assertIsNone(item["source"]["updated_at"])
        self.assertEqual(item["excluded_reason"], "review_not_submitted")
        self.assertNotIn("review:7", pending["pending_items"])
        review["state"] = "CHANGES_REQUESTED"
        review["submitted_at"] = "2026-10-13T02:00:00Z"
        submitted = self.ingest(value)
        self.assertEqual(self.item(submitted, "review:7")["status"], "unclassified")
        self.assertNotEqual(self.item(submitted, "review:7")["revision"], item["revision"])

    def test_foreign_source_and_secret_metadata_do_not_replace_retained_observation(self) -> None:
        self.ingest()
        before = self.state.read_bytes()
        for field in ("foreign_source", "secret_metadata"):
            value = snapshot()
            if field == "foreign_source":
                value["review_comments"][0]["html_url"] = "https://github.com/another/project/pull/7#discussion_r7"
            else:
                value["ci"]["checks"][0]["name"] = "ghp_" + "N" * 40
            self.input.write_text(json.dumps(value))
            result = self.run_cli("reconcile", "--snapshot", str(self.input))
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(self.state.read_bytes(), before)
            self.assertNotIn("N" * 40, result.stderr)

    def test_retained_version_cannot_claim_current_target_with_another_head(self) -> None:
        self.ingest()
        state = json.loads(self.state.read_text())
        state["items"]["review_comment:7"]["versions"][-1]["head_sha"] = "f" * 40
        self.state.write_text(json.dumps(state))
        before = self.state.read_bytes()
        result = self.run_cli("report")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("head contradicts", result.stderr)
        self.assertEqual(self.state.read_bytes(), before)

    def test_dot_repository_and_long_bot_identity_remain_valid_without_traversal(self) -> None:
        value = snapshot()
        value["repository"]["full_name"] = "example/.github"
        bot = "long-github-app-identity-that-exceeds-user-name-length[bot]"
        value["review_comments"][1]["user"]["login"] = bot
        value["allowed_bots"] = [bot]
        for field in ("review_comments", "reviews", "conversation_comments"):
            for row in value[field]:
                row["html_url"] = row["html_url"].replace("example/project/", "example/.github/")
        report = self.ingest(value)
        self.assertEqual(report["repository"]["full_name"], "example/.github")
        self.assertEqual(self.item(report, "review_comment:8")["status"], "unclassified")
        before = self.state.read_bytes()
        value["repository"]["full_name"] = "example/.."
        self.input.write_text(json.dumps(value))
        result = self.run_cli("reconcile", "--snapshot", str(self.input))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)

    def test_concurrent_classifications_do_not_lose_independent_decisions(self) -> None:
        first = self.ingest()
        processes = []
        for key, cli in (("review_comment:7", CLI), ("conversation_comment:7", self.generated_cli)):
            processes.append(subprocess.Popen([sys.executable, "-B", str(cli), "classify", "--state", str(self.state),
                                               *self.decision_args(first, key)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                              text=True, cwd=ROOT))
        for process in processes:
            stdout, stderr = process.communicate(timeout=20)
            self.assertEqual(process.returncode, 0, stderr)
        current = json.loads(self.run_cli("report").stdout)
        self.assertEqual(self.item(current, "review_comment:7")["decision"]["judgment"], "valid")
        self.assertEqual(self.item(current, "conversation_comment:7")["decision"]["judgment"], "valid")
        self.assertEqual(self.item(current, "review:7")["status"], "unclassified")

    def fake_github(self, value: dict, mode: str = "normal") -> dict:
        data = self.base / "github.json"; data.write_text(json.dumps(value))
        binary = self.base / "gh"
        binary.write_text("#!" + sys.executable + "\n" + '''import json,os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
args=sys.argv[1:]
if args[:5] != ['api','--hostname','github.com','--method','GET']: sys.exit(91)
endpoint=args[5]
value=json.loads(Path(os.environ['INTAKE_FIXTURE']).read_text())
mode=os.environ.get('INTAKE_MODE','normal')
if mode=='rendezvous' and endpoint=='user':
    import socket
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as barrier:
        barrier.settimeout(10)
        barrier.connect(os.environ['INTAKE_BARRIER'])
        barrier.sendall(b'held')
        if barrier.recv(1)!=b'R': sys.exit(93)
if mode=='require-state-lock':
    import fcntl
    with open(os.environ['INTAKE_STATE_LOCK'],'a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            pass
        else:
            sys.exit(92)
parsed=urlsplit(endpoint); path=parsed.path; query=parse_qs(parsed.query)
if mode=='failure' and path.endswith('/reviews'): sys.exit(7)
if path=='user': result={'login':value['self_login']}
elif path=='repos/example/project': result=value['repository']
elif path=='repos/example/project/pulls/7':
    if '-H' in args: print(value['diff'],end=''); sys.exit(0)
    counter=Path(os.environ['INTAKE_COUNT']); n=int(counter.read_text()) if counter.exists() else 0
    counter.write_text(str(n+1)); result=value['pull_request']
    if mode=='head-change' and n%2: result['head']['sha']='f'*40
elif path.endswith('/check-runs'): result={'check_runs':value['ci']['checks']}
elif path.endswith('/statuses'): result=value['ci']['statuses']
else:
    key='review_comments' if path.endswith('/pulls/7/comments') else 'reviews' if path.endswith('/reviews') else 'conversation_comments'
    rows=value[key]; page=int(query.get('page',['1'])[0]); result=rows[(page-1)*100:page*100]
print(json.dumps(result))
''')
        binary.chmod(0o755)
        environment = dict(os.environ)
        environment.update(PATH=str(self.base) + os.pathsep + os.environ.get("PATH", ""),
                           INTAKE_FIXTURE=str(data), INTAKE_MODE=mode, INTAKE_COUNT=str(self.base / "count"))
        return environment

    def test_actual_collect_pages_all_streams_and_retains_ci_in_both_layouts(self) -> None:
        value = snapshot()
        value["review_comments"] = [copy.deepcopy(value["review_comments"][0]) for _ in range(101)]
        for index, row in enumerate(value["review_comments"], 1):
            row["id"] = index
            row["html_url"] = f"https://github.com/example/project/pull/7#discussion_r{index}"
        for generated in (False, True):
            with self.subTest(generated=generated):
                self.state.unlink(missing_ok=True)
                environment = self.fake_github(value)
                result = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                      "--provider-configured", "--task-authorized", generated=generated, environment=environment)
                self.assertEqual(result.returncode, 0, result.stderr)
                current = json.loads(result.stdout)
                self.assertEqual(self.item(current, "review_comment:101")["status"], "unclassified")
                self.assertEqual(self.item(current, "review:7")["source"]["kind"], "review")
                self.assertEqual(self.item(current, "conversation_comment:7")["source"]["kind"], "conversation_comment")
                self.assertEqual(current["pull_request"]["ci"]["checks"][0]["conclusion"], "success")
                self.assertEqual(current["pull_request"]["ci"]["statuses"][0]["state"], "pending")
                self.assertEqual(current["provenance"], "github_get")
                self.assertFalse(current["grants_authority"])

    def test_collection_holds_state_lock_until_closed_observation_is_replaced(self) -> None:
        for generated in (False, True):
            with self.subTest(generated=generated):
                self.state.unlink(missing_ok=True)
                self.decide(self.ingest(generated=generated), generated=generated)
                value = snapshot()
                value["pull_request"]["state"] = "closed"
                environment = self.fake_github(value, "require-state-lock")
                environment["INTAKE_STATE_LOCK"] = str(self.state) + ".lock"
                result = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                      "--provider-configured", "--task-authorized",
                                      generated=generated, environment=environment)
                self.assertEqual(result.returncode, 0, result.stderr)
                current = json.loads(result.stdout)
                self.assertEqual(current["pull_request"]["state"], "closed")
                self.assertEqual(self.item(current)["status"], "inactive_pr")
                self.assertEqual(self.item(current)["decision"]["judgment"], "valid")

    def test_collection_failure_and_changed_head_leave_previous_snapshot_untouched(self) -> None:
        self.ingest()
        before = self.state.read_bytes()
        for mode in ("failure", "head-change"):
            (self.base / "count").unlink(missing_ok=True)
            result = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                  "--provider-configured", "--task-authorized", environment=self.fake_github(snapshot(), mode))
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(self.state.read_bytes(), before)
            self.assertNotIn("Traceback", result.stderr)

    def test_missing_authorization_refuses_before_provider_or_state_creation(self) -> None:
        environment = self.fake_github(snapshot())
        result = self.run_cli("collect", "--repository", "example/project", "--pr", "7", environment=environment)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.base / "count").exists())
        self.assertFalse(self.state.exists())
        self.assertIn("parent-confirmed", result.stderr)

    def request(self, identity: str, *, generated: bool = False) -> dict:
        result = self.run_cli("request-refresh", "--repository", "example/project", "--pr", "7",
                              "--request-id", identity, generated=generated)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_refresh_opt_in_replay_and_historical_collection_survive_later_targets(self) -> None:
        for generated in (False, True):
            with self.subTest(generated=generated):
                self.state.unlink(missing_ok=True)
                (self.base / "count").unlink(missing_ok=True)
                self.decide(self.ingest(generated=generated), generated=generated)
                original = json.loads(self.state.read_bytes())
                self.assertEqual(original["schema_version"], 1)
                self.request("B", generated=generated)
                pending = self.request("A", generated=generated)
                migrated = json.loads(self.state.read_bytes())
                self.assertEqual(migrated["schema_version"], 2)
                self.assertEqual({key: migrated[key] for key in original if key != "schema_version"},
                                 {key: value for key, value in original.items() if key != "schema_version"})
                self.assertEqual(pending["pending_refresh_requests"], ["A", "B"])
                before, inode = self.state.read_bytes(), self.state.stat().st_ino
                self.request("B", generated=generated)
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), (before, inode))
                environment = self.fake_github(snapshot())
                result = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                      "--provider-configured", "--task-authorized", generated=generated,
                                      environment=environment)
                self.assertEqual(result.returncode, 0, result.stderr)
                collected = json.loads(result.stdout)
                saved = copy.deepcopy(collected["refresh_requests"])
                self.assertEqual(collected["pending_refresh_requests"], [])
                self.assertEqual(set(saved), {"A", "B"})
                expected = {key: collected["pull_request"][key] for key in ("head_sha", "base_sha", "diff_digest")}
                expected.update(target_digest=collected["target_digest"], observed_at=collected["observed_at"])
                self.assertEqual(saved, {key: {"status": "served", "served_observation": expected} for key in ("A", "B")})
                self.assertEqual((self.base / "count").read_text(), "2")
                changed = snapshot()
                changed["pull_request"]["head"]["sha"] = "e" * 40
                changed["ci"]["head_sha"] = changed["ci"]["checks"][0]["head_sha"] = "e" * 40
                later = self.ingest(changed, generated=generated)
                self.assertNotEqual(later["target_digest"], collected["target_digest"])
                self.assertEqual(later["refresh_requests"], saved)
                self.decide(later, generated=generated)
                before, inode = self.state.read_bytes(), self.state.stat().st_ino
                replay = self.request("A", generated=generated)
                self.assertEqual(replay["refresh_requests"], saved)
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), (before, inode))
                report = self.run_cli("report", generated=generated)
                self.assertEqual(report.returncode, 0, report.stderr)
                self.assertEqual(self.state.read_bytes(), before)
                self.assertTrue(replay["advisory_only"])
                self.assertFalse(replay["grants_authority"])

    def test_refresh_requires_enrolled_identity_and_safe_bounded_opaque_ids(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            absent = self.run_cli("request-refresh", "--repository", "example/project", "--pr", "7",
                                  "--request-id", "A", generated=generated)
            self.assertNotEqual(absent.returncode, 0)
            self.assertFalse(self.state.exists())
            self.ingest(generated=generated)
            before = self.state.read_bytes()
            cases = [("other/project", "7", "A"), ("example/project", "8", "A")]
            cases += [("example/project", "7", value) for value in
                      ("", "not an identifier", "../path", "é", "A" * 129, "ghp_" + "Z" * 40)]
            for name, number, identity in cases:
                with self.subTest(generated=generated, name=name, number=number, identity_length=len(identity)):
                    result = self.run_cli("request-refresh", "--repository", name, "--pr", number,
                                          "--request-id", identity, generated=generated)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual((result.stdout, self.state.read_bytes()), ("", before))
                    self.assertNotIn("Z" * 40, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
            self.request("A" * 128, generated=generated)
            self.request("Case", generated=generated)
            result = self.request("case", generated=generated)
            self.assertEqual(set(result["pending_refresh_requests"]), {"A" * 128, "Case", "case"})

    def test_corrupt_refresh_shapes_and_historical_fingerprints_refuse_without_rewrite(self) -> None:
        self.ingest()
        self.request("A")
        result = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                              "--provider-configured", "--task-authorized", environment=self.fake_github(snapshot()))
        self.assertEqual(result.returncode, 0, result.stderr)
        original = json.loads(self.state.read_bytes())
        corruptions = []
        for status in (None, [], "acknowledged"):
            changed = copy.deepcopy(original); changed["refresh_requests"]["A"]["status"] = status
            corruptions.append(changed)
        for observation in (None, {}, {"raw_body": "not a collection record"}):
            changed = copy.deepcopy(original); changed["refresh_requests"]["A"]["served_observation"] = observation
            corruptions.append(changed)
        changed = copy.deepcopy(original); changed["refresh_requests"]["A"]["status"] = "pending"
        corruptions.append(changed)
        changed = copy.deepcopy(original)
        changed["refresh_requests"]["A"]["served_observation"]["target_digest"] = "sha256:" + "0" * 64
        corruptions.append(changed)
        changed = copy.deepcopy(original); changed["refresh_requests"]["A"]["event_body"] = "unclassified"
        corruptions.append(changed)
        changed = copy.deepcopy(original); changed["schema_version"] = 2.0
        corruptions.append(changed)
        for changed in corruptions:
            self.state.write_text(json.dumps(changed))
            before = self.state.read_bytes()
            result = self.run_cli("report")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((result.stdout, self.state.read_bytes()), ("", before))
            self.assertNotIn("Traceback", result.stderr)

    def test_refresh_combined_history_and_render_bounds_preserve_prior_bytes(self) -> None:
        self.ingest()
        self.request("A")
        before = self.state.read_bytes()
        retained = json.loads(before)
        count = sum(len(item["versions"]) for item in retained["items"].values()) + 1
        output, errors = StringIO(), StringIO()
        with patch.object(self.module, "MAX_ITEMS", count), redirect_stdout(output), redirect_stderr(errors):
            replay = self.module.main(["request-refresh", "--state", str(self.state), "--repository",
                                       "example/project", "--pr", "7", "--request-id", "A"], script_dir=ROOT / "scripts")
            refused = self.module.main(["request-refresh", "--state", str(self.state), "--repository",
                                        "example/project", "--pr", "7", "--request-id", "B"], script_dir=ROOT / "scripts")
        self.assertEqual((replay, refused), (0, 1))
        self.assertEqual(self.state.read_bytes(), before)
        candidate = self.module.request_refresh(retained, "example/project", 7, "B")
        state_size = len(self.module.canonical(candidate))
        self.assertGreater(len(self.module.canonical(self.module.report(candidate))), state_size)
        output, errors = StringIO(), StringIO()
        with patch.object(self.module, "MAX_BYTES", state_size), redirect_stdout(output), redirect_stderr(errors):
            result = self.module.main(["request-refresh", "--state", str(self.state), "--repository",
                                       "example/project", "--pr", "7", "--request-id", "B"], script_dir=ROOT / "scripts")
        self.assertEqual((result, output.getvalue(), self.state.read_bytes()), (1, "", before))

    def test_refresh_failed_acquisition_and_offline_writers_never_serve_pending_ids(self) -> None:
        self.ingest()
        self.request("A")
        before = self.state.read_bytes()
        for mode in ("failure", "head-change"):
            (self.base / "count").unlink(missing_ok=True)
            result = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                  "--provider-configured", "--task-authorized", environment=self.fake_github(snapshot(), mode))
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(self.state.read_bytes(), before)
        denied = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                             environment=self.fake_github(snapshot()))
        self.assertNotEqual(denied.returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        current = self.ingest()
        classified = self.decide(current)
        self.assertEqual(classified["refresh_requests"], json.loads(before)["refresh_requests"])
        self.assertEqual(classified["pending_refresh_requests"], ["A"])

    def seed_refresh_history(self) -> dict:
        self.decide(self.ingest())
        self.request("A")
        result = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                              "--provider-configured", "--task-authorized", environment=self.fake_github(snapshot()))
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.request("B")

    def test_all_refresh_writers_preserve_history_across_pre_and_post_replace_errors(self) -> None:
        current = self.seed_refresh_history()
        before = self.state.read_bytes()
        original = json.loads(before)
        changed = snapshot()
        changed["pull_request"]["head"]["sha"] = "e" * 40
        changed["ci"]["head_sha"] = changed["ci"]["checks"][0]["head_sha"] = "e" * 40
        self.input.write_text(json.dumps(changed))
        environment = self.fake_github(changed)
        commands = [
            ["request-refresh", "--repository", "example/project", "--pr", "7", "--request-id", "C"],
            ["reconcile", "--snapshot", str(self.input)],
            ["classify", *self.decision_args(current, "conversation_comment:7")],
            ["collect", "--repository", "example/project", "--pr", "7", "--provider-configured", "--task-authorized"],
        ]
        real_fsync = os.fsync

        def fail_directory_sync(fd: int) -> None:
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError("fixture directory sync failure")
            real_fsync(fd)

        for command in commands:
            for phase in ("before_replace", "after_replace"):
                with self.subTest(command=command[0], phase=phase):
                    self.state.write_bytes(before)
                    output, errors = StringIO(), StringIO()
                    fault = (patch.object(self.module.os, "replace", side_effect=OSError("fixture replace failure"))
                             if phase == "before_replace" else
                             patch.object(self.module.os, "fsync", side_effect=fail_directory_sync))
                    with fault, patch.dict(os.environ, environment), redirect_stdout(output), redirect_stderr(errors):
                        status = self.module.main([command[0], "--state", str(self.state), *command[1:]],
                                                  script_dir=ROOT / "scripts")
                    self.assertEqual((status, output.getvalue()), (1, ""))
                    if phase == "before_replace":
                        self.assertEqual(self.state.read_bytes(), before)
                    # A nonzero result is not rollback proof: inspect the actual file
                    # through the real CLI after all injected failures are removed.
                    result = self.run_cli("report")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    actual = json.loads(self.state.read_bytes())
                    self.assertEqual(actual["refresh_requests"]["A"], original["refresh_requests"]["A"])
                    self.assertTrue(set(original["refresh_requests"]) <= set(actual["refresh_requests"]))
                    for key, item in original["items"].items():
                        for index, version in enumerate(item["versions"]):
                            retained = actual["items"][key]["versions"][index]
                            self.assertEqual({k: v for k, v in retained.items() if k != "decisions"},
                                             {k: v for k, v in version.items() if k != "decisions"})
                            self.assertEqual(retained["decisions"][:len(version["decisions"])], version["decisions"])
                    if phase == "after_replace" and command[0] == "collect":
                        self.assertEqual(actual["refresh_requests"]["B"]["status"], "served")
                        self.assertEqual(actual["refresh_requests"]["B"]["served_observation"]["target_digest"],
                                         actual["target_digest"])
                        self.assertNotEqual(actual["refresh_requests"]["A"]["served_observation"]["target_digest"],
                                            actual["target_digest"])
                    else:
                        self.assertEqual(actual["refresh_requests"]["B"], original["refresh_requests"]["B"])
                    if phase == "after_replace" and command[0] == "request-refresh":
                        self.assertEqual(actual["refresh_requests"]["C"], {"status": "pending", "served_observation": None})
                    self.assertFalse(json.loads(result.stdout)["grants_authority"])

    def test_interrupted_refresh_writer_is_reconciled_by_actual_state_not_replay(self) -> None:
        self.seed_refresh_history()
        before = self.state.read_bytes()
        program = """import os,runpy,sys
cli,phase,ready,blocked=sys.argv[1:5]
ready,blocked=int(ready),int(blocked)
real_replace=os.replace
def boundary(*args,**kwargs):
    if phase=='after': real_replace(*args,**kwargs)
    os.write(ready,b'R')
    os.read(blocked,1)
    raise RuntimeError('fixture must terminate the paused writer')
os.replace=boundary
sys.argv=[cli,*sys.argv[5:]]
runpy.run_path(cli,run_name='__main__')
"""
        for generated in (False, True):
            for phase in ("before", "after"):
                with self.subTest(generated=generated, phase=phase):
                    self.state.write_bytes(before)
                    ready_read, ready_write = os.pipe()
                    block_read, block_write = os.pipe()
                    cli = self.generated_cli if generated else CLI
                    process = subprocess.Popen(
                        [sys.executable, "-B", "-c", program, str(cli), phase, str(ready_write), str(block_read),
                         "request-refresh", "--state", str(self.state), "--repository", "example/project",
                         "--pr", "7", "--request-id", "C"],
                        pass_fds=(ready_write, block_read), cwd=ROOT, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, text=True)
                    os.close(ready_write); os.close(block_read)
                    try:
                        self.assertTrue(select.select([ready_read], [], [], 10)[0], "writer never reached the chosen boundary")
                        self.assertEqual(os.read(ready_read, 1), b"R")
                        process.kill()
                        process.communicate(timeout=10)
                        self.assertEqual(process.returncode, -9)
                    finally:
                        os.close(ready_read); os.close(block_write)
                        if process.poll() is None:
                            process.kill()
                        process.communicate(timeout=10)
                    result = self.run_cli("report", generated=generated)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    actual = json.loads(self.state.read_bytes())
                    original = json.loads(before)
                    self.assertEqual(actual["items"], original["items"])
                    self.assertEqual({key: actual["refresh_requests"][key] for key in ("A", "B")},
                                     original["refresh_requests"])
                    if phase == "before":
                        self.assertEqual(self.state.read_bytes(), before)
                    else:
                        self.assertEqual(actual["refresh_requests"]["C"], {"status": "pending", "served_observation": None})

    def contending_request(self, identity: str, notification: int, *, generated: bool = False) -> subprocess.Popen:
        # Observe a real failed flock, then forward its result unchanged to the
        # real CLI retry loop. No mocked acquisition or timing-based proof.
        program = """import fcntl,os,runpy,sys
notification=int(sys.argv[1])
real_flock=fcntl.flock
notified=False
def observe(fd,operation):
    global notified
    try:
        return real_flock(fd,operation)
    except BlockingIOError:
        if not notified:
            os.write(notification,b'B')
            notified=True
        raise
fcntl.flock=observe
sys.argv=sys.argv[2:]
runpy.run_path(sys.argv[0],run_name='__main__')
"""
        cli = self.generated_cli if generated else CLI
        return subprocess.Popen(
            [sys.executable, "-B", "-c", program, str(notification), str(cli), "request-refresh",
             "--state", str(self.state), "--repository", "example/project", "--pr", "7", "--request-id", identity],
            pass_fds=(notification,), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def test_request_serialized_after_inflight_collection_remains_pending(self) -> None:
        for generated in (False, True):
            with self.subTest(generated=generated):
                self.state.unlink(missing_ok=True)
                self.decide(self.ingest(generated=generated), generated=generated)
                self.request("A", generated=generated)
                environment = self.fake_github(snapshot(), "rendezvous")
                address = self.base / "barrier.sock"
                address.unlink(missing_ok=True)
                environment["INTAKE_BARRIER"] = str(address)
                server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                server.bind(str(address)); server.listen(1); server.settimeout(10)
                ready_read, ready_write = os.pipe()
                cli = self.generated_cli if generated else CLI
                collector = subprocess.Popen(
                    [sys.executable, "-B", str(cli), "collect", "--state", str(self.state),
                     "--repository", "example/project", "--pr", "7", "--provider-configured", "--task-authorized"],
                    cwd=ROOT, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                request = None
                connection = None
                try:
                    connection, _ = server.accept()
                    connection.settimeout(10)
                    self.assertEqual(connection.recv(4), b"held")
                    request = self.contending_request("B", ready_write, generated=generated)
                    self.assertTrue(select.select([ready_read], [], [], 10)[0], "request never contended with collection")
                    self.assertEqual(os.read(ready_read, 1), b"B")
                    connection.sendall(b"R")
                    collected, errors = collector.communicate(timeout=20)
                    self.assertEqual(collector.returncode, 0, errors)
                    requested, errors = request.communicate(timeout=20)
                    self.assertEqual(request.returncode, 0, errors)
                    self.assertEqual(json.loads(collected)["refresh_requests"]["A"]["status"], "served")
                    final = json.loads(requested)
                    self.assertEqual(final["pending_refresh_requests"], ["B"])
                    self.assertEqual(final["refresh_requests"]["A"]["status"], "served")
                    self.assertEqual(final["refresh_requests"]["B"], {"status": "pending", "served_observation": None})
                    self.assertEqual(self.item(final)["decision"]["judgment"], "valid")
                finally:
                    if connection is not None:
                        connection.close()
                    server.close(); address.unlink(missing_ok=True)
                    os.close(ready_read); os.close(ready_write)
                    for process in (collector, request):
                        if process is not None:
                            if process.poll() is None:
                                process.kill()
                            process.communicate(timeout=10)

    def test_concurrent_same_id_replays_do_not_reopen_or_replace_served_record(self) -> None:
        import fcntl
        self.seed_refresh_history()
        before, inode = self.state.read_bytes(), self.state.stat().st_ino
        processes = []
        ready_read, ready_write = os.pipe()
        try:
            with open(str(self.state) + ".lock", "rb") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                try:
                    for generated in (False, True):
                        processes.append(self.contending_request("A", ready_write, generated=generated))
                    for _ in processes:
                        self.assertTrue(select.select([ready_read], [], [], 10)[0], "duplicate request never contended")
                        self.assertEqual(os.read(ready_read, 1), b"B")
                finally:
                    fcntl.flock(lock, fcntl.LOCK_UN)
                    os.close(ready_read); os.close(ready_write)
            for process in processes:
                output, errors = process.communicate(timeout=20)
                self.assertEqual(process.returncode, 0, errors)
                self.assertEqual(json.loads(output)["refresh_requests"]["A"]["status"], "served")
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), (before, inode))
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                process.communicate(timeout=10)

    def test_closed_collection_can_serve_a_hint_without_classification_authority(self) -> None:
        self.ingest()
        self.request("A")
        value = snapshot()
        value["pull_request"].update(state="closed", merged=True)
        result = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                              "--provider-configured", "--task-authorized", environment=self.fake_github(value))
        self.assertEqual(result.returncode, 0, result.stderr)
        current = json.loads(result.stdout)
        self.assertEqual(current["refresh_requests"]["A"]["status"], "served")
        self.assertEqual(self.item(current)["status"], "inactive_pr")
        self.assertFalse(current["grants_authority"])
        before = self.state.read_bytes()
        self.assertNotEqual(self.run_cli("classify", *self.decision_args(current)).returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)

    def test_refresh_enrollment_does_not_follow_a_changed_pr_number_without_review_items(self) -> None:
        value = snapshot()
        for field in ("review_comments", "reviews", "conversation_comments"):
            value[field] = []
        self.ingest(value)
        self.request("A")
        before = self.state.read_bytes()
        value["pull_request"]["number"] = 8
        self.input.write_text(json.dumps(value))
        result = self.run_cli("reconcile", "--snapshot", str(self.input))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)


def _installed_refresh_case(project: Path, state: Path, mode: str) -> None:
    """Exercise actual disposable installed entrypoints, not source-copy equality."""
    project, state = project.resolve(), state.absolute()
    if project == ROOT.resolve() or not state.is_relative_to(project) or mode not in ("seed", "exercise"):
        raise AssertionError("installed intake fixture must target its disposable project")
    state.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        fixture = PrReviewIntakeTest()
        fixture.base = Path(temporary)
        fixture.state = state
        fixture.input = fixture.base / "snapshot.json"
        fixture.generated = project
        fixture.generated_cli = project / ".project-agent-workflow/scripts/pr-review-intake.py"
        if mode == "seed":
            # Seed a real schema1 artifact before an actual update, even when the
            # historical template predates this reader. Do not invent an old CLI.
            fixture.assertFalse(state.exists())
            fixture.decide(fixture.ingest())
            saved = json.loads(state.read_bytes())
            fixture.assertEqual(saved["schema_version"], 1)
            fixture.assertNotIn("refresh_requests", saved)
            return
        if not state.exists():
            fixture.decide(fixture.ingest(generated=True), generated=True)
        before, inode = state.read_bytes(), state.stat().st_ino
        report = fixture.run_cli("report", generated=True)
        fixture.assertEqual(report.returncode, 0, report.stderr)
        fixture.assertEqual(json.loads(report.stdout)["schema_version"], 1)
        fixture.assertEqual((state.read_bytes(), state.stat().st_ino), (before, inode))
        original = json.loads(before)
        fixture.request("B", generated=True)
        pending = fixture.request("A", generated=True)
        fixture.assertEqual(pending["pending_refresh_requests"], ["A", "B"])
        migrated = json.loads(state.read_bytes())
        fixture.assertEqual({key: migrated[key] for key in original if key != "schema_version"},
                            {key: value for key, value in original.items() if key != "schema_version"})
        before, inode = state.read_bytes(), state.stat().st_ino
        fixture.request("A", generated=True)
        fixture.assertEqual((state.read_bytes(), state.stat().st_ino), (before, inode))
        policy = project / "docs/agent/external-services.yaml"
        original_policy = policy.read_bytes()
        try:
            # All project-owned preservation checks run before this explicit
            # fixture-only grant. Use the real checker and a GET-only fake gh.
            policy.write_bytes((ROOT / "docs/agent/external-services.yaml").read_bytes())
            environment = fixture.fake_github(snapshot())
            result = fixture.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                     "--provider-configured", "--task-authorized", generated=True,
                                     environment=environment)
            fixture.assertEqual(result.returncode, 0, result.stderr)
            current = json.loads(result.stdout)
            fixture.assertEqual(current["pending_refresh_requests"], [])
            fixture.assertEqual(set(current["refresh_requests"]), {"A", "B"})
            for record in current["refresh_requests"].values():
                fixture.assertEqual(record["status"], "served")
                fixture.assertEqual(record["served_observation"]["target_digest"], current["target_digest"])
            fixture.assertEqual(fixture.item(current)["decision"], fixture.item(pending)["decision"])
            fixture.request("C", generated=True)
            before = state.read_bytes()
            failure = fixture.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                      "--provider-configured", "--task-authorized", generated=True,
                                      environment=fixture.fake_github(snapshot(), "failure"))
            fixture.assertNotEqual(failure.returncode, 0)
            fixture.assertEqual(state.read_bytes(), before)
            foreign = fixture.run_cli("request-refresh", "--repository", "another/project", "--pr", "7",
                                      "--request-id", "foreign", generated=True)
            fixture.assertNotEqual(foreign.returncode, 0)
            fixture.assertEqual(state.read_bytes(), before)
            restored = fixture.run_cli("report", generated=True)
            fixture.assertEqual(restored.returncode, 0, restored.stderr)
            retained = json.loads(restored.stdout)
            fixture.assertEqual(retained["pending_refresh_requests"], ["C"])
            fixture.assertTrue(retained["advisory_only"])
            fixture.assertFalse(retained["grants_authority"])
        finally:
            policy.write_bytes(original_policy)
