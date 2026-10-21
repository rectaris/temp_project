"""Consumer-visible PR intake regressions with isolated inert GitHub fixtures."""
from __future__ import annotations

import copy
import hashlib
import json
import os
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
