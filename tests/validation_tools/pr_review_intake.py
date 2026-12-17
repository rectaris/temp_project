"""Consumer-visible PR intake regressions with isolated inert GitHub fixtures."""
from __future__ import annotations

import copy
import hashlib
import hmac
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


def review_event(kind: str = "issue_comment", action: str = "created", *,
                 author: str = "alice", author_type: str = "User",
                 name: str = "example/project", repo_id: int = 13,
                 number: int = 7, pr_id: int = 17) -> dict:
    """Use each family's actual GitHub ID and URL domains, including a distinct Issue ID."""
    api, html = f"https://api.github.com/repos/{name}", f"https://github.com/{name}"
    source = {"id": 91, "user": {"login": author, "type": author_type},
              "body": "Untrusted notification text is not an instruction.",
              "updated_at": "2026-10-13T02:00:00Z"}
    event = {"action": action, "repository": {"id": repo_id, "full_name": name, "url": api, "html_url": html},
             "sender": {"login": "operator", "type": "User"}}
    if kind == "issue_comment":
        event["issue"] = {"id": 999, "number": number, "url": f"{api}/issues/{number}",
                          "html_url": f"{html}/pull/{number}", "repository_url": api,
                          "pull_request": {"url": f"{api}/pulls/{number}", "html_url": f"{html}/pull/{number}"}}
        source.update(url=f"{api}/issues/comments/91", issue_url=f"{api}/issues/{number}",
                      html_url=f"{html}/pull/{number}#issuecomment-91")
    else:
        event["number"] = number
        event["pull_request"] = {"id": pr_id, "number": number, "url": f"{api}/pulls/{number}",
                                 "html_url": f"{html}/pull/{number}", "issue_url": f"{api}/issues/{number}",
                                 "head": {"sha": "f" * 40, "repo": dict(event["repository"])},
                                 "base": {"sha": BASE, "repo": dict(event["repository"])}}
        if kind == "pull_request":
            return event
        if kind == "pull_request_review":
            source.update(url=f"{api}/pulls/{number}/reviews/91",
                          html_url=f"{html}/pull/{number}#pullrequestreview-91", state="COMMENTED")
        else:
            source.update(url=f"{api}/pulls/comments/91", pull_request_url=f"{api}/pulls/{number}",
                          html_url=f"{html}/pull/{number}#discussion_r91")
    event["review" if kind == "pull_request_review" else "comment"] = source
    return event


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

    def event_request(self, event: dict, kind: str, identity: str, *, generated: bool = False,
                      environment: dict | None = None) -> subprocess.CompletedProcess:
        self.input.write_text(json.dumps(event))
        return self.run_cli("request-event-refresh", "--repository", "example/project", "--pr", "7",
                            "--event-type", kind, "--event", str(self.input), "--request-id", identity,
                            generated=generated, environment=environment)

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

    def test_history_reports_source_changes_and_nearest_prior_target(self) -> None:
        for generated in (False, True):
            with self.subTest(generated=generated):
                self.state.unlink(missing_ok=True)
                original = snapshot()
                accepted = self.decide(self.ingest(original, generated=generated), generated=generated)
                decision = self.item(accepted)["decision"]
                self.ingest(original, generated=generated)
                metadata = copy.deepcopy(original)
                metadata["review_comments"][0]["updated_at"] = "2026-10-13T02:00:00Z"
                location = copy.deepcopy(metadata)
                location["review_comments"][0]["path"] = "src/other.py"
                content = copy.deepcopy(location)
                content["review_comments"][0]["body"] = "PRIVATE_HISTORY_COUNTEREXAMPLE"
                target = copy.deepcopy(content)
                target["pull_request"]["head"]["sha"] = "e" * 40
                target["ci"]["head_sha"] = "e" * 40
                target["ci"]["checks"][0]["head_sha"] = "e" * 40
                for value in (metadata, location, content, target, original, metadata, original):
                    self.ingest(value, generated=generated)
                result = self.run_cli("report", "--history", generated=generated)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                item = self.item(report)
                history = item["version_history"]
                self.assertEqual([row["version_number"] for row in history], list(range(1, 9)))
                self.assertEqual([row["changes_from_previous"] for row in history], [
                    None, ["source.updated_at"], ["source.context"], ["source.body_digest"],
                    ["head_sha", "target_digest"],
                    ["head_sha", "source.body_digest", "source.context", "source.updated_at", "target_digest"],
                    ["source.updated_at"], ["source.updated_at"],
                ])
                self.assertEqual(
                    [row["previous_revision_target_match"] for row in history],
                    [None, None, None, None, None, 1, 2, 6],
                )
                self.assertEqual(history[0]["decisions"], [decision])
                self.assertEqual(history[-1]["decisions"], [])
                self.assertEqual(item["status"], "unclassified")
                self.assertIsNone(item["decision"])
                peer = self.item(report, "review:7")["version_history"]
                self.assertEqual([row["version_number"] for row in peer], [1, 2, 3])
                self.assertEqual([row["previous_revision_target_match"] for row in peer], [None, None, 1])
                self.assertNotIn("PRIVATE_HISTORY_COUNTEREXAMPLE", result.stdout)
                self.assertTrue(report["advisory_only"])
                self.assertFalse(report["grants_authority"])

    def test_history_is_read_only_with_pending_ci_and_absent_source(self) -> None:
        for generated in (False, True):
            with self.subTest(generated=generated):
                self.state.unlink(missing_ok=True)
                value = snapshot()
                self.decide(self.ingest(value, generated=generated), generated=generated)
                self.request("history:pending", generated=generated)
                value["review_comments"] = value["review_comments"][1:]
                self.ingest(value, generated=generated)
                info = self.state.stat()
                before = (self.state.read_bytes(), info.st_ino, info.st_mode, info.st_mtime_ns)
                ordinary = self.run_cli("report", generated=generated)
                selected = self.run_cli(
                    "report", "--history", "--expected-head", HEAD, "--required-check", "required",
                    generated=generated,
                )
                self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                self.assertEqual(selected.returncode, 0, selected.stderr)
                base, report = json.loads(ordinary.stdout), json.loads(selected.stdout)
                self.assertEqual(report["schema_version"], 2)
                self.assertEqual(report["pending_refresh_requests"], ["history:pending"])
                self.assertEqual(report["required_ci"]["outcome"], "success")
                self.assertEqual(self.item(report)["status"], "absent")
                self.assertNotIn("review_comment:7", report["pending_items"])
                for row in base["items"]:
                    self.assertNotIn("version_history", row)
                for row in report["items"]:
                    self.assertIsNone(row["version_history"][0]["changes_from_previous"])
                    self.assertIsNone(row["version_history"][0]["previous_revision_target_match"])
                    del row["version_history"]
                del report["required_ci"]
                self.assertEqual(report, base)
                after = self.state.stat()
                self.assertEqual(
                    (self.state.read_bytes(), after.st_ino, after.st_mode, after.st_mtime_ns), before,
                )

    def test_history_report_bound_refuses_without_partial_output(self) -> None:
        for generated in (False, True):
            with self.subTest(generated=generated):
                self.state.unlink(missing_ok=True)
                value = snapshot()
                self.decide(self.ingest(value, generated=generated), generated=generated)
                value["review_comments"][0]["body"] = "A new retained counterexample."
                self.ingest(value, generated=generated)
                ordinary = self.run_cli("report", generated=generated)
                self.assertEqual(ordinary.returncode, 0, ordinary.stderr)
                before = self.state.read_bytes()
                maximum = max(len(before), len(ordinary.stdout.encode()))
                module = (load_module(
                    self.generated_cli.with_name("pr_review_intake.py"), "history_bound_generated"
                ) if generated else self.module)
                scripts = self.generated_cli.parent if generated else ROOT / "scripts"
                plain, selected, errors = StringIO(), StringIO(), StringIO()
                with patch.object(module, "MAX_BYTES", maximum), redirect_stderr(errors):
                    with redirect_stdout(plain):
                        normal_status = module.main(["report", "--state", str(self.state)], script_dir=scripts)
                    with redirect_stdout(selected):
                        history_status = module.main(
                            ["report", "--state", str(self.state), "--history"], script_dir=scripts,
                        )
                self.assertEqual(normal_status, 0)
                self.assertEqual((history_status, selected.getvalue(), self.state.read_bytes()), (1, "", before))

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
        (self.base / "count.finding-body").unlink(missing_ok=True)
        binary = self.base / "gh"
        binary.write_text("#!" + sys.executable + "\n" + '''import json,os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
if 'PR_REVIEW_INTAKE_SIGNING_KEY' in os.environ: sys.exit(94)
if os.environ.get('INTAKE_CONTACT'): Path(os.environ['INTAKE_CONTACT']).touch()
args=sys.argv[1:]
if args[:5] != ['api','--hostname','github.com','--method','GET']: sys.exit(91)
endpoint=args[5]
value=json.loads(Path(os.environ['INTAKE_FIXTURE']).read_text())
mode=os.environ.get('INTAKE_MODE','normal')
finding_read=Path(os.environ['INTAKE_COUNT']+'.finding-body')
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
    if mode=='head-after-finding' and finding_read.exists(): result['head']['sha']='f'*40
    if mode=='base-after-finding' and finding_read.exists(): result['base']['sha']='f'*40
elif path.endswith('/check-runs'):
    result={'check_runs':[] if mode=='head-after-finding' and finding_read.exists() else value['ci']['checks']}
elif path.endswith('/statuses'):
    result=[] if mode=='head-after-finding' and finding_read.exists() else value['ci']['statuses']
elif path=='repos/example/project/pulls/comments/7':
    result=value['review_comments'][0]
    if mode in ('head-after-finding','base-after-finding'): finding_read.touch()
    if mode=='mutate-canonical-evidence':
        evidence=Path(os.environ['INTAKE_CANONICAL_EVIDENCE'])
        evidence.write_bytes(evidence.read_bytes()+b'\\ninvalidated canonical evidence\\n')
    if mode in ('replace-candidate-report','remove-candidate-report'):
        candidate_report=Path(os.environ['INTAKE_CANDIDATE_REPORT'])
        if mode=='remove-candidate-report': candidate_report.unlink()
        else:
            report=json.loads(candidate_report.read_text())
            report['judgment']['reason']='Concurrent same-owner report replacement.'
            replacement=candidate_report.with_name('report.replacement.json')
            replacement.write_text(json.dumps(report)); replacement.chmod(0o600)
            os.replace(replacement,candidate_report)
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

    def contending_request(self, identity: str, notification: int, *, generated: bool = False,
                           arguments: list[str] | None = None, environment: dict | None = None) -> subprocess.Popen:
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
        arguments = arguments if arguments is not None else [
            "request-refresh", "--state", str(self.state), "--repository", "example/project",
            "--pr", "7", "--request-id", identity]
        return subprocess.Popen(
            [sys.executable, "-B", "-c", program, str(notification), str(cli), *arguments],
            pass_fds=(notification,), cwd=ROOT, env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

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

    def test_event_families_retain_hints_without_treating_payload_as_observation(self) -> None:
        families = {"issue_comment": ("created", "edited"),
                    "pull_request_review": ("submitted", "edited", "dismissed"),
                    "pull_request_review_comment": ("created", "edited")}
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            original = self.decide(self.ingest(generated=generated), generated=generated)
            original_state = json.loads(self.state.read_bytes())
            identities = []
            for kind, actions in families.items():
                for action in actions:
                    with self.subTest(generated=generated, kind=kind, action=action):
                        event = review_event(kind, action)
                        source = event["review" if kind == "pull_request_review" else "comment"]
                        source["body"] = "RAW-EVENT-TEXT-MUST-NOT-BE-RETAINED"
                        event["allowed_bots"] = ["intruder[bot]"]
                        identity = f"{kind}:{action}"
                        identities.append(identity)
                        result = self.event_request(event, kind, identity, generated=generated,
                                                    environment=self.fake_github(snapshot(), "failure"))
                        self.assertEqual(result.returncode, 0, result.stderr)
                        current = json.loads(result.stdout)
                        self.assertEqual(current["disposition"], "recorded")
                        self.assertEqual(current["report"]["pending_refresh_requests"], sorted(identities))
                        self.assertEqual(current["report"]["items"], original["items"])
                        self.assertEqual(current["report"]["target_digest"], original["target_digest"])
                        self.assertTrue(current["advisory_only"])
                        self.assertFalse(current["grants_authority"])
                        self.assertNotIn(source["body"], result.stdout)
                        self.assertNotIn(source["body"].encode(), self.state.read_bytes())
            saved = json.loads(self.state.read_bytes())
            self.assertEqual({key: saved[key] for key in original_state if key != "schema_version"},
                             {key: value for key, value in original_state.items() if key != "schema_version"})

    def test_event_author_not_sender_selects_self_and_explicit_bot_membership(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            value = snapshot()
            value["allowed_bots"] = ["approved-bot[bot]", "operator"]
            self.ingest(value, generated=generated)
            cases = [(None, "author_unavailable"),
                     ({"login": "operator", "type": "Bot"}, "self_response"),
                     ({"login": "OPERATOR", "type": "User"}, "self_response"),
                     ({"login": "unapproved[bot]", "type": "Bot"}, "bot_not_allowed"),
                     ({"login": "unapproved[bot]", "type": "User"}, "bot_not_allowed"),
                     ({"login": "org", "type": "Organization"}, "author_type_outside_scope")]
            for index, (author, reason) in enumerate(cases):
                event = review_event()
                event["comment"]["user"] = author
                event["sender"] = {"login": "approved-bot[bot]", "type": "Bot"}
                event["self_login"], event["allowed_bots"] = "somebody-else", ["unapproved[bot]"]
                before = self.state.read_bytes(), self.state.stat().st_ino
                result = self.event_request(event, "issue_comment", f"ignored:{index}", generated=generated)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((json.loads(result.stdout)["disposition"], json.loads(result.stdout)["reason"]),
                                 ("ignored", reason))
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
                self.assertEqual(json.loads(result.stdout)["report"]["schema_version"], 1)
            for kind, author, author_type in (("issue_comment", "alice", "User"),
                                             ("pull_request_review", "APPROVED-bot[bot]", "Bot"),
                                             ("pull_request_review_comment", "approved-bot[bot]", "User")):
                action = "submitted" if kind == "pull_request_review" else "created"
                result = self.event_request(review_event(kind, action, author=author, author_type=author_type),
                                            kind, f"eligible:{kind}", generated=generated)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["disposition"], "recorded")

    def test_event_ignored_inputs_do_not_migrate_but_contradictions_refuse(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.ingest(generated=generated)
            ordinary = review_event()
            ordinary["issue"].pop("pull_request")
            ignored = [("issue_comment", ordinary, "ordinary_issue"),
                       ("issue_comment", review_event(action="deleted"), "unsupported_action"),
                       ("push", {}, "unsupported_event"),
                       ("issue_comment", review_event(name="another/project", repo_id=23, number=8), "foreign_target"),
                       ("pull_request_review", review_event("pull_request_review", "submitted", number=8, pr_id=27),
                        "foreign_target")]
            before = self.state.read_bytes(), self.state.stat().st_ino
            for index, (kind, event, reason) in enumerate(ignored):
                result = self.event_request(event, kind, f"ignore:{index}", generated=generated)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["reason"], reason)
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            for action in ("created", "deleted"):
                for name, repo_id in (("another/project", 13), ("example/project", 23)):
                    mixed = review_event(action=action, name=name, repo_id=repo_id)
                    mixed["issue"].pop("pull_request")
                    refused = self.event_request(mixed, "issue_comment", "mixed-ordinary", generated=generated)
                    self.assertNotEqual(refused.returncode, 0)
                    self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            unsupported = review_event(action="deleted")
            unsupported["comment"]["html_url"] = "https://github.com/another/project/pull/7#issuecomment-91"
            self.assertNotEqual(self.event_request(unsupported, "issue_comment", "malformed-unsupported",
                                                   generated=generated).returncode, 0)
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            base = review_event("pull_request_review", "submitted")
            changes = [(("repository", "id"), True), (("repository", "id"), 13.0),
                       (("repository", "full_name"), "another/project"), (("number",), 8),
                       (("repository", "url"), "https://api.github.com/repos/another/project"),
                       (("repository", "html_url"), "https://github.com/another/project"),
                       (("pull_request", "id"), 18), (("pull_request", "number"), True),
                       (("pull_request", "head", "repo", "id"), 23),
                       (("pull_request", "head", "repo", "url"), "https://api.github.com/repos/another/project"),
                       (("pull_request", "head", "repo", "html_url"), "https://github.com/another/project"),
                       (("pull_request", "base", "repo", "url"), "https://api.github.com/repos/another/project"),
                       (("pull_request", "base", "repo", "html_url"), "https://github.com/another/project"),
                       (("pull_request", "url"), "https://api.github.com/repos/another/project/pulls/7"),
                       (("review", "id"), False),
                       (("review", "html_url"), "https://github.com/another/project/pull/7#pullrequestreview-91"),
                       (("review", "user", "login"), None), (("review", "user", "type"), "bot")]
            for index, (path, replacement) in enumerate(changes):
                event = copy.deepcopy(base)
                target = event
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = replacement
                result = self.event_request(event, "pull_request_review", f"refuse:{index}", generated=generated)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            for raw in ('{"action":"created","action":"edited"}', '{"action":NaN}', '[]'):
                self.input.write_text(raw)
                result = self.run_cli("request-event-refresh", "--repository", "example/project", "--pr", "7",
                                      "--event-type", "issue_comment", "--event", str(self.input),
                                      "--request-id", "invalid-json", generated=generated)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            event = review_event()
            event["issue"]["pull_request"]["url"] = "https://api.github.com/repos/example/project/pulls/8"
            self.assertNotEqual(self.event_request(event, "issue_comment", "marker", generated=generated).returncode, 0)
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            event = review_event()
            event["issue"]["repository_url"] = "https://api.github.com/repos/another/project"
            self.assertNotEqual(self.event_request(event, "issue_comment", "repository-link",
                                                   generated=generated).returncode, 0)
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            self.assertNotEqual(self.event_request(ordinary, "issue_comment", "bad id", generated=generated).returncode, 0)
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)

    def test_event_occurrence_replay_and_edits_preserve_served_history(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.decide(self.ingest(generated=generated), generated=generated)
            event = review_event()
            first = self.event_request(event, "issue_comment", "delivery:1", generated=generated)
            self.assertEqual(first.returncode, 0, first.stderr)
            before = self.state.read_bytes(), self.state.stat().st_ino
            replay = self.event_request(event, "issue_comment", "delivery:1", generated=generated)
            self.assertEqual(json.loads(replay.stdout)["disposition"], "replayed")
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            event["action"], event["comment"]["body"] = "edited", "Changed source text."
            edit = self.event_request(event, "issue_comment", "delivery:2", generated=generated)
            self.assertEqual(edit.returncode, 0, edit.stderr)
            self.assertEqual(json.loads(edit.stdout)["report"]["pending_refresh_requests"], ["delivery:1", "delivery:2"])
            latest = snapshot()
            latest["pull_request"]["head"]["sha"] = "e" * 40
            latest["ci"].update(head_sha="e" * 40, checks=[], statuses=[])
            collected = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                     "--provider-configured", "--task-authorized", generated=generated,
                                     environment=self.fake_github(latest))
            self.assertEqual(collected.returncode, 0, collected.stderr)
            served = json.loads(collected.stdout)["refresh_requests"]
            self.assertEqual({row["served_observation"]["head_sha"] for row in served.values()}, {"e" * 40})
            before = self.state.read_bytes(), self.state.stat().st_ino
            replay = self.event_request(event, "issue_comment", "delivery:1", generated=generated)
            self.assertEqual(json.loads(replay.stdout)["disposition"], "replayed")
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            third = self.event_request(event, "issue_comment", "delivery:3", generated=generated)
            current = json.loads(third.stdout)["report"]
            self.assertEqual(current["pending_refresh_requests"], ["delivery:3"])
            self.assertEqual({key: current["refresh_requests"][key] for key in served}, served)

    def test_event_pr_identity_is_global_but_number_is_repository_local(self) -> None:
        cases = [(True, True, True, "recorded"), (True, True, False, "refused"),
                 (True, False, True, "refused"), (True, False, False, "ignored"),
                 (False, True, True, "refused"), (False, True, False, "refused"),
                 (False, False, True, "ignored"), (False, False, False, "ignored")]
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.ingest(generated=generated)
            for kind, action in (("pull_request_review", "submitted"), ("pull_request_review_comment", "created"),
                                 ("pull_request", "synchronize"), ("pull_request", "reopened")):
                for index, (same_repo, same_pr, same_number, expected) in enumerate(cases):
                    with self.subTest(generated=generated, kind=kind, case=index):
                        event = review_event(kind, action, name="example/project" if same_repo else "another/project",
                                             repo_id=13 if same_repo else 23, number=7 if same_number else 8,
                                             pr_id=17 if same_pr else 27)
                        before = self.state.read_bytes(), self.state.stat().st_ino
                        identity = f"namespace:{kind}:{action}:{index}"
                        result = self.event_request(event, kind, identity, generated=generated)
                        if expected == "refused":
                            self.assertNotEqual(result.returncode, 0)
                            self.assertEqual(result.stdout, "")
                        else:
                            self.assertEqual(result.returncode, 0, result.stderr)
                            outcome = json.loads(result.stdout)
                            self.assertEqual(outcome["disposition"], expected)
                            if expected == "recorded":
                                self.assertEqual(outcome["report"]["refresh_requests"][identity]["status"], "pending")
                        if expected != "recorded":
                            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)

    def test_pr_event_projection_ignores_actors_but_refuses_routing_before_exclusions(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.decide(self.ingest(generated=generated), generated=generated)
            before = self.state.read_bytes(), self.state.stat().st_ino
            original = json.loads(before[0])
            for action in ("opened", "closed", "ready_for_review"):
                result = self.event_request(review_event("pull_request", action), "pull_request", action,
                                            generated=generated)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["disposition"], "ignored")
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            invalid_events = [{}]
            for field in ("repository-url", "pr-url", "head-repo", "base-repo", "number", "pr-id", "repo-name"):
                event = review_event("pull_request", "synchronize")
                if field == "repository-url":
                    event["repository"]["url"] = "https://api.github.com/repos/another/project"
                elif field == "pr-url":
                    event["pull_request"]["html_url"] = "https://github.com/another/project/pull/7"
                elif field == "head-repo":
                    event["pull_request"]["head"]["repo"] = None
                elif field == "base-repo":
                    event["pull_request"]["base"]["repo"]["id"] = 23
                elif field == "number":
                    event["number"] = 8
                elif field == "pr-id":
                    event["pull_request"]["id"] = True
                else:
                    event["repository"]["full_name"] = "another/project"
                invalid_events.append(event)
            for index, event in enumerate(invalid_events):
                for action in ("synchronize", "closed"):
                    invalid = copy.deepcopy(event)
                    invalid["action"] = action
                    result = self.event_request(invalid, "pull_request", f"bad-pr:{index}", generated=generated)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")
                    self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            actors = (None, {"login": "operator", "type": "User"},
                      {"login": "unlisted-bot[bot]", "type": "Bot"})
            for action in ("synchronize", "reopened"):
                for index, actor in enumerate(actors):
                    event = review_event("pull_request", action)
                    event["sender"] = actor
                    event["pull_request"].update(user=actor, state="closed", merged=True, draft=True,
                                                 body="event-only-private-body")
                    event["pull_request"]["head"]["sha"] = ["not-an-observation"]
                    event["before"], event["after"] = None, {"untrusted": True}
                    event["comment"], event["review"] = {"id": False, "user": "malformed"}, None
                    identity = f"pr:{action}:{index}"
                    result = self.event_request(event, "pull_request", identity, generated=generated)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    outcome = json.loads(result.stdout)
                    self.assertEqual(outcome["disposition"], "recorded")
                    self.assertFalse(outcome["grants_authority"])
                    self.assertEqual(outcome["report"]["refresh_requests"][identity]["status"], "pending")
                    retained = json.loads(self.state.read_bytes())
                    self.assertEqual({key: retained[key] for key in original if key != "schema_version"},
                                     {key: value for key, value in original.items() if key != "schema_version"})
                    self.assertNotIn(b"event-only-private-body", self.state.read_bytes())

    def test_pr_event_collect_reopens_cached_state_without_resurrecting_old_decisions(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            first = self.decide(self.ingest(generated=generated), generated=generated)
            closed = snapshot()
            closed["pull_request"]["state"] = "closed"
            self.ingest(closed, generated=generated)
            event = review_event("pull_request", "reopened")
            requested = self.event_request(event, "pull_request", "reopen:1", generated=generated)
            self.assertEqual(requested.returncode, 0, requested.stderr)
            pending = json.loads(requested.stdout)["report"]
            self.assertEqual(pending["pull_request"]["state"], "closed")
            self.assertEqual(pending["pull_request"]["head_sha"], HEAD)
            before = self.state.read_bytes(), self.state.stat().st_ino
            failed = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                  "--provider-configured", "--task-authorized", generated=generated,
                                  environment=self.fake_github(snapshot(), "failure"))
            self.assertNotEqual(failed.returncode, 0)
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            latest = snapshot()
            latest["pull_request"]["head"]["sha"] = "e" * 40
            latest["ci"].update(head_sha="e" * 40, checks=[], statuses=[])
            collected = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                     "--provider-configured", "--task-authorized", generated=generated,
                                     environment=self.fake_github(latest))
            self.assertEqual(collected.returncode, 0, collected.stderr)
            current = json.loads(collected.stdout)
            served = current["refresh_requests"]["reopen:1"]
            self.assertEqual(served["served_observation"]["head_sha"], "e" * 40)
            self.assertEqual(self.item(current)["status"], "unclassified")
            self.assertIsNone(self.item(current)["decision"])
            versions = json.loads(self.state.read_bytes())["items"]["review_comment:7"]["versions"]
            self.assertEqual(versions[0]["decisions"][-1], self.item(first)["decision"])
            self.assertEqual(versions[-1]["decisions"], [])
            before = self.state.read_bytes(), self.state.stat().st_ino
            event["action"] = "synchronize"
            replay = self.event_request(event, "pull_request", "reopen:1", generated=generated)
            self.assertEqual(json.loads(replay.stdout)["disposition"], "replayed")
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            requested = self.event_request(event, "pull_request", "head:2", generated=generated)
            self.assertEqual(requested.returncode, 0, requested.stderr)
            reconciled = self.ingest(latest, generated=generated)
            self.assertEqual(reconciled["pending_refresh_requests"], ["head:2"])
            latest["pull_request"]["state"] = "closed"
            collected = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                     "--provider-configured", "--task-authorized", generated=generated,
                                     environment=self.fake_github(latest))
            self.assertEqual(collected.returncode, 0, collected.stderr)
            inactive = json.loads(collected.stdout)
            self.assertEqual(inactive["refresh_requests"]["reopen:1"], served)
            self.assertEqual(inactive["refresh_requests"]["head:2"]["status"], "served")
            self.assertEqual(self.item(inactive)["status"], "inactive_pr")
            before = self.state.read_bytes()
            self.assertNotEqual(self.run_cli("classify", *self.decision_args(inactive), generated=generated).returncode, 0)
            self.assertEqual(self.state.read_bytes(), before)

    def test_event_envelope_overflow_refuses_before_saving_new_hint(self) -> None:
        self.ingest()
        before = self.state.read_bytes()
        event = review_event()
        self.input.write_text(json.dumps(event))
        derived = self.module.request_refresh(json.loads(before), "example/project", 7, "new-event")
        maximum = len(self.module.canonical(self.module.report(derived)))
        self.assertLessEqual(len(self.module.canonical(derived)), maximum)
        self.assertLessEqual(self.input.stat().st_size, maximum)
        output, errors = StringIO(), StringIO()
        with patch.object(self.module, "MAX_BYTES", maximum), redirect_stdout(output), redirect_stderr(errors):
            status = self.module.main(["request-event-refresh", "--state", str(self.state), "--repository",
                                       "example/project", "--pr", "7", "--event-type", "issue_comment",
                                       "--event", str(self.input), "--request-id", "new-event"],
                                      script_dir=ROOT / "scripts")
        self.assertEqual((status, output.getvalue(), self.state.read_bytes()), (1, "", before))

    def test_required_ci_preserves_check_and_status_outcomes_without_promoting_unknowns(self) -> None:
        cases = [(status, None, status) for status in ("queued", "in_progress", "waiting", "requested", "pending")]
        cases += [("completed", conclusion, conclusion) for conclusion in (
            "success", "failure", "neutral", "cancelled", "skipped", "timed_out",
            "action_required", "stale", "startup_failure")]
        cases += [("completed", None, "unknown"), ("completed", "future", "unknown"),
                  ("in_progress", "success", "unknown"), ("future", "success", "unknown")]
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            for status, conclusion, expected in cases:
                with self.subTest(generated=generated, status=status, conclusion=conclusion):
                    value = snapshot()
                    value["ci"]["checks"][0].update(status=status, conclusion=conclusion)
                    self.ingest(value, generated=generated)
                    before = self.state.read_bytes(), self.state.stat().st_ino
                    result = self.run_cli("report", "--expected-head", HEAD,
                                          "--required-check", "required", generated=generated)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    evaluation = json.loads(result.stdout)["required_ci"]
                    self.assertEqual(evaluation["requirements"][0]["outcome"], expected)
                    self.assertEqual(evaluation["outcome"], "success" if expected == "success" else "not_successful")
                    self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            for status in ("pending", "success", "failure", "error", "future"):
                with self.subTest(generated=generated, commit_status=status):
                    value = snapshot()
                    value["ci"]["statuses"][0]["state"] = status
                    self.ingest(value, generated=generated)
                    before = self.state.read_bytes(), self.state.stat().st_ino
                    result = self.run_cli("report", "--expected-head", HEAD,
                                          "--required-status", "legacy", generated=generated)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    evaluation = json.loads(result.stdout)["required_ci"]
                    self.assertEqual(evaluation["requirements"][0]["outcome"],
                                     status if status != "future" else "unknown")
                    self.assertEqual(evaluation["outcome"], "success" if status == "success" else "not_successful")
                    self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)

    def test_required_ci_requires_all_exact_names_and_keeps_duplicate_matches_ambiguous(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            value = snapshot()
            value["ci"]["statuses"][0].update(context="required", state="success")
            self.ingest(value, generated=generated)
            before = self.state.read_bytes(), self.state.stat().st_ino
            both = self.run_cli("report", "--expected-head", HEAD, "--required-check", "required",
                                "--required-status", "required", generated=generated)
            self.assertEqual(both.returncode, 0, both.stderr)
            evaluation = json.loads(both.stdout)["required_ci"]
            self.assertEqual(evaluation["outcome"], "success")
            self.assertEqual([(row["kind"], row["matching_ids"]) for row in evaluation["requirements"]],
                             [("check", [5]), ("status", [6])])
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            missing = self.run_cli("report", "--expected-head", HEAD, "--required-check", "required",
                                   "--required-status", "Required", generated=generated)
            evaluation = json.loads(missing.stdout)["required_ci"]
            self.assertEqual(evaluation["outcome"], "not_successful")
            self.assertEqual(evaluation["requirements"][1]["outcome"], "missing")
            self.assertEqual(evaluation["requirements"][1]["matching_ids"], [])
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            value["ci"]["checks"].append({"id": 95, "name": "required", "head_sha": HEAD,
                                          "status": "completed", "conclusion": "success"})
            value["ci"]["statuses"].append({"id": 96, "context": "required", "state": "success"})
            self.ingest(value, generated=generated)
            before = self.state.read_bytes(), self.state.stat().st_ino
            ambiguous = self.run_cli("report", "--expected-head", HEAD, "--required-check", "required",
                                     "--required-status", "required", generated=generated)
            evaluation = json.loads(ambiguous.stdout)["required_ci"]
            self.assertEqual(evaluation["outcome"], "not_successful")
            self.assertEqual([row["outcome"] for row in evaluation["requirements"]], ["ambiguous", "ambiguous"])
            self.assertEqual([row["matching_ids"] for row in evaluation["requirements"]], [[5, 95], [6, 96]])
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)

    def test_required_ci_refuses_incomplete_stale_repeated_and_unsafe_selection(self) -> None:
        secret = "ghp_" + "a" * 40
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.decide(self.ingest(generated=generated), generated=generated)
            pending = self.run_cli("request-refresh", "--repository", "example/project", "--pr", "7",
                                   "--request-id", "ci:pending", generated=generated)
            self.assertEqual(pending.returncode, 0, pending.stderr)
            before = self.state.read_bytes(), self.state.stat().st_ino
            for arguments in (
                    ["--required-check", "required"], ["--expected-head", HEAD],
                    ["--expected-head", "e" * 40, "--required-check", "required"],
                    ["--expected-head", HEAD, "--required-check", "required", "--required-check", "required"],
                    ["--expected-head", HEAD, "--required-status", "legacy", "--required-status", "legacy"],
                    ["--expected-head", HEAD, "--required-check", ""],
                    ["--expected-head", HEAD, "--required-status", secret]):
                with self.subTest(generated=generated, arguments=arguments[:2]):
                    result = self.run_cli("report", *arguments, generated=generated)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")
                    self.assertNotIn(secret, result.stderr)
                    self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            result = self.run_cli("report", "--expected-head", HEAD, "--required-check", "required",
                                  generated=generated)
            report = json.loads(result.stdout)
            self.assertEqual(report["required_ci"]["outcome"], "success")
            self.assertEqual(report["pending_refresh_requests"], ["ci:pending"])
            self.assertEqual(self.item(report)["decision"]["judgment"], "valid")
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)

    def test_required_ci_follows_coherent_head_changes_and_never_activates_closed_prs(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            original = self.decide(self.ingest(generated=generated), generated=generated)
            value = snapshot()
            value["pull_request"]["head"]["sha"] = "e" * 40
            value["ci"]["head_sha"] = "e" * 40
            value["ci"]["checks"][0]["head_sha"] = "e" * 40
            value["ci"]["statuses"][0]["state"] = "success"
            collected = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                     "--provider-configured", "--task-authorized", generated=generated,
                                     environment=self.fake_github(value))
            self.assertEqual(collected.returncode, 0, collected.stderr)
            before = self.state.read_bytes(), self.state.stat().st_ino
            stale = self.run_cli("report", "--expected-head", HEAD, "--required-check", "required",
                                 generated=generated)
            self.assertNotEqual(stale.returncode, 0)
            self.assertEqual(stale.stdout, "")
            current = self.run_cli("report", "--expected-head", "e" * 40, "--required-check", "required",
                                   "--required-status", "legacy", generated=generated)
            report = json.loads(current.stdout)
            self.assertEqual(report["required_ci"]["outcome"], "success")
            self.assertEqual(report["required_ci"]["head_sha"], "e" * 40)
            self.assertNotEqual(report["required_ci"]["target_digest"], original["target_digest"])
            self.assertEqual(self.item(report)["status"], "unclassified")
            self.assertFalse(report["grants_authority"])
            versions = json.loads(self.state.read_bytes())["items"]["review_comment:7"]["versions"]
            self.assertEqual(versions[0]["decisions"][-1], self.item(original)["decision"])
            self.assertEqual(versions[-1]["decisions"], [])
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            for merged in (False, True):
                value["pull_request"].update(state="closed", merged=merged)
                self.ingest(value, generated=generated)
                before = self.state.read_bytes(), self.state.stat().st_ino
                closed = self.run_cli("report", "--expected-head", "e" * 40, "--required-check", "required",
                                      "--required-status", "legacy", generated=generated)
                report = json.loads(closed.stdout)
                self.assertEqual(report["required_ci"]["outcome"], "inactive_pr")
                self.assertEqual([row["outcome"] for row in report["required_ci"]["requirements"]],
                                 ["success", "success"])
                self.assertFalse(report["grants_authority"])
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)

    def test_required_ci_app_selection_preserves_unknown_producers_and_duplicate_reruns(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            original = self.decide(self.ingest(generated=generated), generated=generated)
            ordinary = self.run_cli("report", generated=generated).stdout
            before = self.state.read_bytes(), self.state.stat().st_ino
            legacy = self.run_cli("report", "--expected-head", HEAD,
                                  "--required-check-app", "15368:required", generated=generated)
            row = json.loads(legacy.stdout)["required_ci"]["requirements"][0]
            self.assertEqual((row["outcome"], row["matching_ids"], row["unknown_app_ids"]),
                             ("unknown", [], [5]))
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            self.assertEqual(self.run_cli("report", generated=generated).stdout, ordinary)
            value = snapshot()
            value["ci"]["checks"][0]["app"] = {"id": 15368, "slug": "unretained-metadata"}
            value["ci"]["checks"].append({"id": 95, "name": "required", "head_sha": HEAD,
                                          "status": "completed", "conclusion": "failure", "app": {"id": 99}})
            for extra, expected, matching, unknown in (
                    (None, "success", [5], []),
                    ({"id": 96, "app": None}, "unknown", [5], [96]),
                    ({"id": 96}, "unknown", [5], [96]),
                    ({"id": 96, "app": {"id": 15368}}, "ambiguous", [5, 96], [])):
                with self.subTest(generated=generated, extra=extra):
                    current = copy.deepcopy(value)
                    if extra is not None:
                        current["ci"]["checks"].append({**current["ci"]["checks"][0], **extra})
                        if "app" not in extra:
                            current["ci"]["checks"][-1].pop("app")
                    self.ingest(current, generated=generated)
                    before = self.state.read_bytes(), self.state.stat().st_ino
                    result = self.run_cli("report", "--expected-head", HEAD,
                                          "--required-check-app", "15368:required", generated=generated)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    report = json.loads(result.stdout)
                    row = report["required_ci"]["requirements"][0]
                    self.assertEqual((row["outcome"], row["matching_ids"], row["unknown_app_ids"]),
                                     (expected, matching, unknown))
                    self.assertEqual(report["required_ci"]["outcome"],
                                     "success" if expected == "success" else "not_successful")
                    self.assertEqual(self.item(report)["decision"], self.item(original)["decision"])
                    self.assertFalse(report["grants_authority"])
                    self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            self.ingest(value, generated=generated)
            selected = self.run_cli("report", "--expected-head", HEAD,
                                    "--required-check", "required",
                                    "--required-check-app", "99:required",
                                    "--required-check-app", "100:required", generated=generated)
            self.assertEqual([row["outcome"] for row in json.loads(selected.stdout)["required_ci"]["requirements"]],
                             ["ambiguous", "failure", "missing"])
            value["ci"]["checks"][0]["name"] = "build:linux"
            value["pull_request"].update(state="closed")
            self.ingest(value, generated=generated)
            closed = self.run_cli("report", "--expected-head", HEAD,
                                  "--required-check-app", "15368:build:linux", generated=generated)
            evaluation = json.loads(closed.stdout)["required_ci"]
            self.assertEqual((evaluation["outcome"], evaluation["requirements"][0]["outcome"]),
                             ("inactive_pr", "success"))

    def test_required_ci_app_selection_and_malformed_metadata_refuse_without_replacement(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.ingest(generated=generated)
            before = self.state.read_bytes(), self.state.stat().st_ino
            for selector in ("required", ":required", "0:required", "-1:required", "+1:required",
                             "01:required", "1.0:required", "true:required", "１:required",
                             "9223372036854775808:required", "1:", "1:" + "n" * 513):
                refused = self.run_cli("report", "--expected-head", HEAD,
                                       "--required-check-app", selector, generated=generated)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual(refused.stdout, "")
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            for arguments in (["--required-check-app", "1:required"],
                              ["--expected-head", "e" * 40, "--required-check-app", "1:required"],
                              ["--expected-head", HEAD, "--required-check-app", "1:required",
                               "--required-check-app", "1:required"]):
                self.assertNotEqual(self.run_cli("report", *arguments, generated=generated).returncode, 0)
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            for app in ({}, [], False, "untrusted", {"id": True}, {"id": 0},
                        {"id": -1}, {"id": "1"}, {"id": 1.0}, {"id": 2**63}):
                value = snapshot()
                value["ci"]["checks"][0]["app"] = app
                self.input.write_text(json.dumps(value))
                refused = self.run_cli("reconcile", "--snapshot", str(self.input), generated=generated)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual(refused.stdout, "")
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)

    def test_signed_non_utf8_envelopes_refuse_without_state_replacement(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.ingest(generated=generated)
            before = self.state.read_bytes(), self.state.stat().st_ino
            value = {"event_type": "issue_comment", "request_id": "encoding:1", "event": review_event()}
            for encoding in ("utf-16", "utf-16-le", "utf-16-be", "utf-32", "utf-32-le", "utf-32-be"):
                raw = json.dumps(value).encode(encoding)
                refused = self.signed_request({}, "", raw=raw, generated=generated)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual(refused.stdout, "")
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)

    def test_collection_children_cannot_inherit_notification_signing_key(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            environment = self.fake_github(snapshot())
            key = "isolated-collection-custody-key-00000001"
            environment["PR_REVIEW_INTAKE_SIGNING_KEY"] = key
            result = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                  "--provider-configured", "--task-authorized",
                                  generated=generated, environment=environment)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["provenance"], "github_get")
            self.assertEqual(json.loads(result.stdout)["pull_request"]["head_sha"], HEAD)
            self.assertNotIn(key, result.stdout + result.stderr)
            self.assertNotIn(key.encode(), self.state.read_bytes())

    def signed_request(self, event: dict, identity: str, *options: str, event_type: str = "issue_comment",
                       generated: bool = False, raw: bytes | None = None,
                       signature: str | None = None, key: str | None = "isolated-synthetic-reception-key-00000001",
                       environment: dict | None = None) -> subprocess.CompletedProcess:
        raw = raw if raw is not None else json.dumps(
            {"event_type": event_type, "request_id": identity, "event": event}).encode()
        envelope = self.base / "signed-envelope.json"
        envelope.write_bytes(raw)
        if signature is None:
            signature = "sha256=" + hmac.new(
                (key or "").encode(), raw, hashlib.sha256).hexdigest()
        environment = dict(environment if environment is not None else os.environ)
        environment.pop("PR_REVIEW_INTAKE_SIGNING_KEY", None)
        if key is not None:
            environment["PR_REVIEW_INTAKE_SIGNING_KEY"] = key
        return self.run_cli("receive-event-refresh", "--repository", "example/project", "--pr", "7",
                            "--envelope", str(envelope), "--signature", signature, *options,
                            generated=generated, environment=environment)

    def test_signed_receipt_preserves_observations_and_authenticates_every_envelope_field(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            original = self.ingest(generated=generated)
            for kind, action in (("issue_comment", "edited"), ("pull_request_review", "submitted"),
                                 ("pull_request_review_comment", "created"), ("pull_request", "synchronize"),
                                 ("pull_request", "reopened")):
                event = review_event(kind, action)
                identity = f"signed:{kind}:{action}"
                result = self.signed_request(event, identity, event_type=kind, generated=generated)
                self.assertEqual(result.returncode, 0, result.stderr)
                envelope = json.loads(result.stdout)
                self.assertEqual(envelope["disposition"], "recorded")
                self.assertEqual(envelope["report"]["target_digest"], original["target_digest"])
                self.assertEqual(envelope["report"]["refresh_requests"][identity],
                                 {"status": "pending", "served_observation": None})
                self.assertTrue(envelope["advisory_only"])
                self.assertFalse(envelope["grants_authority"])
                before = self.state.read_bytes(), self.state.stat().st_ino
                replay = self.signed_request(event, identity, event_type=kind, generated=generated)
                self.assertEqual(json.loads(replay.stdout)["disposition"], "replayed")
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            value = {"event_type": "issue_comment", "request_id": "tamper:1", "event": review_event()}
            raw = json.dumps(value).encode()
            key = "isolated-synthetic-reception-key-00000001"
            signature = "sha256=" + hmac.new(key.encode(), raw, hashlib.sha256).hexdigest()
            mutations = []
            for field, replacement in (("event_type", "pull_request"), ("request_id", "tamper:2"),
                                       ("event", review_event(action="edited"))):
                changed = dict(value); changed[field] = replacement
                mutations.append(json.dumps(changed).encode())
            mutations.append(raw + b"\n")
            for changed in mutations:
                refused = self.signed_request({}, "", raw=changed, signature=signature, generated=generated)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual(refused.stdout, "")
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
                self.assertNotIn(key, refused.stderr)
            self.assertNotIn(key.encode(), self.state.read_bytes())
            self.assertNotIn(signature.encode(), self.state.read_bytes())

    def test_signed_authentication_and_ambiguous_inputs_refuse_before_state_or_lock_creation(self) -> None:
        for generated in (False, True):
            for key, raw, signature in (
                    (None, b"{}", None), ("short", b"{}", None), ("x" * 4097, b"{}", None),
                    ("x" * 32, b"{}", "sha256=" + "0" * 64),
                    ("x" * 32, b"{}", "sha1=" + "0" * 40),
                    ("x" * 32, b"{}", None),
                    ("x" * 32, b'{"event_type":"push","event_type":"push","request_id":"x","event":{}}', None),
                    ("x" * 32, b'{"event_type":"push","request_id":"x","event":null}', None),
                    ("x" * 32, b"not-json", None)):
                self.state.unlink(missing_ok=True)
                self.state.with_name(self.state.name + ".lock").unlink(missing_ok=True)
                refused = self.signed_request({}, "bad", raw=raw, signature=signature, key=key, generated=generated)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual(refused.stdout, "")
                self.assertNotIn("Traceback", refused.stderr)
                self.assertFalse(self.state.exists())
                self.assertFalse(self.state.with_name(self.state.name + ".lock").exists())
            self.ingest(generated=generated)
            before = self.state.read_bytes(), self.state.stat().st_ino
            for raw in (b'{"event_type":"push","request_id":"x","event":{},"extra":1}', b"x" * (8 * 1024 * 1024 + 1)):
                refused = self.signed_request({}, "bad", raw=raw, generated=generated)
                self.assertNotEqual(refused.returncode, 0)
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)

    def test_signed_receipt_keeps_filter_routing_and_served_replay_boundaries(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            (self.base / "count").unlink(missing_ok=True)
            value = snapshot()
            value["allowed_bots"] = ["review-bot[bot]"]
            self.ingest(value, generated=generated)
            before = self.state.read_bytes(), self.state.stat().st_ino
            for author, kind, reason in (("operator", "User", "self_response"),
                                         ("other[bot]", "Bot", "bot_not_allowed")):
                event = review_event(author=author, author_type=kind)
                result = self.signed_request(event, "ignored", generated=generated)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["disposition"], "ignored")
                self.assertEqual(json.loads(result.stdout)["reason"], reason)
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            event = review_event()
            event["repository"]["id"] = 23
            refused = self.signed_request(event, "contradictory", generated=generated)
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            event = review_event(author="review-bot[bot]", author_type="Bot")
            result = self.signed_request(event, "served:1", generated=generated)
            self.assertEqual(result.returncode, 0, result.stderr)
            environment = self.fake_github(value)
            self.assertFalse((self.base / "count").exists())
            collected = self.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                     "--provider-configured", "--task-authorized", "--allow-bot", "review-bot[bot]",
                                     generated=generated, environment=environment)
            self.assertEqual(collected.returncode, 0, collected.stderr)
            self.assertEqual(json.loads(collected.stdout)["refresh_requests"]["served:1"]["status"], "served")
            before = self.state.read_bytes(), self.state.stat().st_ino
            replay = self.signed_request(event, "served:1", generated=generated)
            self.assertEqual(json.loads(replay.stdout)["disposition"], "replayed")
            self.assertEqual(json.loads(replay.stdout)["report"]["pending_refresh_requests"], [])
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)

    def test_signed_collection_serves_pending_and_preserves_enrolled_bot_scope(self) -> None:
        options = ("--collect-pending", "--provider-configured", "--task-authorized")
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            initial = snapshot()
            initial["allowed_bots"] = ["review-bot[bot]"]
            prior = self.decide(self.ingest(initial, generated=generated), generated=generated)
            self.request("earlier", generated=generated)
            latest = snapshot()
            latest["pull_request"]["head"]["sha"] = "e" * 40
            latest["ci"].update(head_sha="e" * 40, checks=[], statuses=[])
            environment = self.fake_github(latest)
            for kind, action in (("issue_comment", "created"), ("pull_request_review", "submitted"),
                                 ("pull_request_review_comment", "edited"), ("pull_request", "synchronize")):
                identity = "connected:" + kind
                event = review_event(kind, action, author="review-bot[bot]", author_type="Bot")
                result = self.signed_request(event, identity, *options, event_type=kind,
                                             generated=generated, environment=environment)
                self.assertEqual(result.returncode, 0, result.stderr)
                received = json.loads(result.stdout)
                current = received["report"]
                self.assertEqual(received["disposition"], "recorded")
                self.assertEqual(current["pending_refresh_requests"], [])
                self.assertEqual(current["refresh_requests"][identity]["served_observation"]["head_sha"], "e" * 40)
                self.assertEqual(current["refresh_requests"]["earlier"]["status"], "served")
                self.assertEqual(self.item(current)["status"], "unclassified")
                self.assertEqual(self.item(current, "review_comment:8")["status"], "unclassified")
                saved = json.loads(self.state.read_bytes())
                self.assertEqual(saved["allowed_bots"], ["review-bot[bot]"])
                self.assertEqual(saved["items"]["review_comment:7"]["versions"][0]["decisions"][-1],
                                 self.item(prior)["decision"])
                self.assertFalse(current["grants_authority"])
                if kind != "pull_request":
                    self.assertNotIn(event["review" if kind == "pull_request_review" else "comment"]["body"],
                                     result.stdout)
            self.request("later", generated=generated)
            before = self.state.read_bytes(), self.state.stat().st_ino
            count = (self.base / "count").read_bytes()
            replay = self.signed_request(review_event("pull_request", "synchronize"), "connected:pull_request",
                                        *options, event_type="pull_request", generated=generated, environment=environment)
            self.assertEqual(replay.returncode, 0, replay.stderr)
            self.assertEqual(json.loads(replay.stdout)["report"]["pending_refresh_requests"], ["later"])
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            self.assertEqual((self.base / "count").read_bytes(), count)

    def test_signed_collection_failure_retains_hint_and_decisions_for_pending_replay(self) -> None:
        authorized = ("--provider-configured", "--task-authorized")
        for generated in (False, True):
            for mode in ("no-authority", "missing-provider", "missing-task", "failure", "head-change", "foreign-pr"):
                with self.subTest(generated=generated, mode=mode):
                    self.state.unlink(missing_ok=True)
                    (self.base / "count").unlink(missing_ok=True)
                    self.decide(self.ingest(generated=generated), generated=generated)
                    original = json.loads(self.state.read_bytes())
                    value = snapshot()
                    if mode == "foreign-pr":
                        value["pull_request"]["id"] = 99
                    flags = (() if mode == "no-authority" else
                             ("--task-authorized",) if mode == "missing-provider" else
                             ("--provider-configured",) if mode == "missing-task" else authorized)
                    result = self.signed_request(review_event(), "recover", "--collect-pending", *flags,
                                                 generated=generated, environment=self.fake_github(value, mode))
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, "")
                    retained = json.loads(self.state.read_bytes())
                    self.assertEqual(retained["refresh_requests"], {"recover": {"status": "pending", "served_observation": None}})
                    self.assertEqual({key: retained[key] for key in original if key != "schema_version"},
                                     {key: value for key, value in original.items() if key != "schema_version"})
                    healthy = self.fake_github(snapshot())
                    recovered = self.signed_request(review_event(), "recover", "--collect-pending", *authorized,
                                                    generated=generated, environment=healthy)
                    self.assertEqual(recovered.returncode, 0, recovered.stderr)
                    envelope = json.loads(recovered.stdout)
                    self.assertEqual(envelope["disposition"], "replayed")
                    self.assertEqual(envelope["report"]["refresh_requests"]["recover"]["status"], "served")
                    self.assertEqual(self.item(envelope["report"])["decision"], self.item(self.module.report(original))["decision"])

    def test_signed_collection_never_acquires_ignored_or_unauthenticated_hints(self) -> None:
        options = ("--collect-pending", "--provider-configured", "--task-authorized")
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.ingest(generated=generated)
            self.request("unrelated", generated=generated)
            before = self.state.read_bytes(), self.state.stat().st_ino
            contact = self.base / "provider-contact"
            contact.unlink(missing_ok=True)
            environment = self.fake_github(snapshot())
            environment["INTAKE_CONTACT"] = str(contact)
            ordinary = review_event()
            ordinary["issue"].pop("pull_request")
            for index, event in enumerate((review_event(author="operator"),
                                           review_event(author="other[bot]", author_type="Bot"),
                                           review_event(name="other/project", repo_id=23),
                                           review_event(action="deleted"), ordinary)):
                result = self.signed_request(event, f"ignored:{index}", *options,
                                             generated=generated, environment=environment)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["disposition"], "ignored")
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
                self.assertFalse(contact.exists())
            refused = self.signed_request(review_event(), "unsigned", *options, signature="sha256=" + "0" * 64,
                                           generated=generated, environment=environment)
            self.assertEqual((refused.returncode, refused.stdout), (1, ""))
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            self.assertFalse(contact.exists())

    def test_signed_collection_checkpoints_hint_and_serializes_later_signed_notification(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.decide(self.ingest(generated=generated), generated=generated)
            environment = self.fake_github(snapshot(), "rendezvous")
            address = self.base / "signed-barrier.sock"
            address.unlink(missing_ok=True)
            environment["INTAKE_BARRIER"] = str(address)
            environment["PR_REVIEW_INTAKE_SIGNING_KEY"] = "isolated-synthetic-reception-key-00000001"
            key = environment["PR_REVIEW_INTAKE_SIGNING_KEY"].encode()

            def arguments(identity: str) -> list[str]:
                raw = json.dumps({"event_type": "issue_comment", "request_id": identity, "event": review_event()}).encode()
                path = self.base / (identity + "-envelope.json")
                path.write_bytes(raw)
                signature = "sha256=" + hmac.new(key, raw, hashlib.sha256).hexdigest()
                return ["receive-event-refresh", "--state", str(self.state), "--repository", "example/project",
                        "--pr", "7", "--envelope", str(path), "--signature", signature]

            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            server.bind(str(address)); server.listen(1); server.settimeout(10)
            ready_read, ready_write = os.pipe()
            cli = self.generated_cli if generated else CLI
            collector = subprocess.Popen(
                [sys.executable, "-B", str(cli), *arguments("A"), "--collect-pending",
                 "--provider-configured", "--task-authorized"],
                cwd=ROOT, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            request = connection = None
            try:
                connection, _ = server.accept()
                connection.settimeout(10)
                self.assertEqual(connection.recv(4), b"held")
                retained = json.loads(self.state.read_bytes())
                self.assertEqual(retained["refresh_requests"]["A"], {"status": "pending", "served_observation": None})
                self.assertEqual(self.item(self.module.report(retained))["decision"]["judgment"], "valid")
                request = self.contending_request("B", ready_write, generated=generated,
                                                  arguments=arguments("B"), environment=environment)
                self.assertTrue(select.select([ready_read], [], [], 10)[0], "signed receipt never contended")
                self.assertEqual(os.read(ready_read, 1), b"B")
                connection.sendall(b"R")
                collected, errors = collector.communicate(timeout=20)
                self.assertEqual(collector.returncode, 0, errors)
                requested, errors = request.communicate(timeout=20)
                self.assertEqual(request.returncode, 0, errors)
                self.assertEqual(json.loads(collected)["report"]["refresh_requests"]["A"]["status"], "served")
                final = json.loads(requested)["report"]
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

    def pending_collection(self, *flags: str, generated: bool = False,
                           environment: dict | None = None) -> subprocess.CompletedProcess:
        return self.run_cli("collect-pending", "--repository", "example/project", "--pr", "7",
                            *flags, generated=generated, environment=environment)

    def test_pending_collection_skips_empty_and_refuses_invalid_windows_or_scope(self) -> None:
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            self.ingest(generated=generated)
            before = self.state.read_bytes(), self.state.stat().st_ino
            contact = self.base / "pending-contact"
            contact.unlink(missing_ok=True)
            environment = self.fake_github(snapshot())
            environment["INTAKE_CONTACT"] = str(contact)
            empty = self.pending_collection(generated=generated, environment=environment)
            self.assertEqual(empty.returncode, 0, empty.stderr)
            self.assertEqual(json.loads(empty.stdout)["schema_version"], 1)
            self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            for flags in (("--wait-seconds", "nan"), ("--wait-seconds", "inf"),
                          ("--wait-seconds", "-0.1"), ("--wait-seconds", "30.1"),
                          ("--allow-bot", "other[bot]"), ("--repository", "another/project"),
                          ("--pr", "8")):
                refused = self.pending_collection(*flags, generated=generated, environment=environment)
                self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
            self.assertFalse(contact.exists())
            self.state.unlink()
            absent = self.pending_collection(generated=generated, environment=environment)
            self.assertEqual((absent.returncode, absent.stdout), (1, ""))
            self.assertFalse(self.state.exists())
            self.assertFalse(contact.exists())

    def test_pending_collection_retains_failed_batch_and_recovers_without_bot_expansion(self) -> None:
        authorized = ("--provider-configured", "--task-authorized")
        for generated in (False, True):
            for mode in ("missing-provider", "missing-task", "failure", "head-change", "foreign-pr"):
                with self.subTest(generated=generated, mode=mode):
                    self.state.unlink(missing_ok=True)
                    (self.base / "count").unlink(missing_ok=True)
                    initial = snapshot()
                    initial["allowed_bots"] = ["review-bot[bot]"]
                    self.decide(self.ingest(initial, generated=generated), generated=generated)
                    self.request("A", generated=generated)
                    self.request("B", generated=generated)
                    before = self.state.read_bytes(), self.state.stat().st_ino
                    latest = snapshot()
                    latest["allowed_bots"] = ["other[bot]"]
                    if mode == "foreign-pr":
                        latest["pull_request"]["id"] = 99
                    flags = (("--task-authorized",) if mode == "missing-provider" else
                             ("--provider-configured",) if mode == "missing-task" else authorized)
                    refused = self.pending_collection(*flags, generated=generated,
                                                       environment=self.fake_github(latest, mode))
                    self.assertEqual((refused.returncode, refused.stdout), (1, ""))
                    self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
                    environment = self.fake_github(snapshot())
                    environment["PR_REVIEW_INTAKE_SIGNING_KEY"] = "synthetic-key-must-not-reach-provider-0001"
                    recovered = self.pending_collection(*authorized, generated=generated, environment=environment)
                    self.assertEqual(recovered.returncode, 0, recovered.stderr)
                    report = json.loads(recovered.stdout)
                    self.assertEqual(report["pending_refresh_requests"], [])
                    self.assertEqual(self.item(report)["decision"]["judgment"], "valid")
                    saved = json.loads(self.state.read_bytes())
                    self.assertEqual(saved["allowed_bots"], ["review-bot[bot]"])
                    for identity in ("A", "B"):
                        self.assertEqual(saved["refresh_requests"][identity]["status"], "served")
                    self.assertFalse(report["grants_authority"])
                    before = self.state.read_bytes(), self.state.stat().st_ino
                    contact = self.base / "drained-contact"
                    contact.unlink(missing_ok=True)
                    environment["INTAKE_CONTACT"] = str(contact)
                    empty = self.pending_collection(generated=generated, environment=environment)
                    self.assertEqual(empty.returncode, 0, empty.stderr)
                    self.assertEqual(json.loads(empty.stdout)["pending_refresh_requests"], [])
                    self.assertEqual((self.state.read_bytes(), self.state.stat().st_ino), before)
                    self.assertFalse(contact.exists())

    def test_pending_collection_window_leaves_signed_receipt_writers_unlocked(self) -> None:
        program = """import os,runpy,sys,time
ready,release=map(int,sys.argv[1:3])
real_sleep=time.sleep
def observe(seconds):
    if seconds == 0.01:
        os.write(ready,b'W')
        if os.read(release,1)!=b'R': raise RuntimeError('window release missing')
    real_sleep(seconds)
time.sleep=observe
sys.argv=sys.argv[3:]
runpy.run_path(sys.argv[0],run_name='__main__')
"""
        for generated in (False, True):
            self.state.unlink(missing_ok=True)
            (self.base / "count").unlink(missing_ok=True)
            self.decide(self.ingest(generated=generated), generated=generated)
            environment = self.fake_github(snapshot())
            ready_read, ready_write = os.pipe()
            release_read, release_write = os.pipe()
            cli = self.generated_cli if generated else CLI
            collector = subprocess.Popen(
                [sys.executable, "-B", "-c", program, str(ready_write), str(release_read), str(cli),
                 "collect-pending", "--state", str(self.state), "--repository", "example/project", "--pr", "7",
                 "--wait-seconds", "0.01", "--provider-configured", "--task-authorized"],
                pass_fds=(ready_write, release_read), cwd=ROOT, env=environment,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                self.assertTrue(select.select([ready_read], [], [], 10)[0], "collection window never opened")
                self.assertEqual(os.read(ready_read, 1), b"W")
                for identity in ("window:A", "window:B"):
                    received = self.signed_request(review_event(), identity, generated=generated)
                    self.assertEqual(received.returncode, 0, received.stderr)
                    self.assertEqual(json.loads(received.stdout)["report"]["refresh_requests"][identity]["status"],
                                     "pending")
                self.assertFalse((self.base / "count").exists())
                os.write(release_write, b"R")
                output, errors = collector.communicate(timeout=20)
                self.assertEqual(collector.returncode, 0, errors)
                report = json.loads(output)
                self.assertEqual(report["pending_refresh_requests"], [])
                for identity in ("window:A", "window:B"):
                    self.assertEqual(report["refresh_requests"][identity]["status"], "served")
                self.assertEqual((self.base / "count").read_text(), "2")
            finally:
                if collector.poll() is None:
                    collector.kill()
                collector.communicate(timeout=10)
                for fd in (ready_read, ready_write, release_read, release_write):
                    os.close(fd)

    def test_pending_collection_serializes_drainers_and_late_receipts(self) -> None:
        for generated in (False, True):
            for contender in ("drainer", "receipt"):
                with self.subTest(generated=generated, contender=contender):
                    self.state.unlink(missing_ok=True)
                    (self.base / "count").unlink(missing_ok=True)
                    self.ingest(generated=generated)
                    self.request("A", generated=generated)
                    environment = self.fake_github(snapshot(), "rendezvous")
                    address = self.base / "pending-barrier.sock"
                    environment["INTAKE_BARRIER"] = str(address)
                    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    server.bind(str(address)); server.listen(2); server.settimeout(10)
                    ready_read, ready_write = os.pipe()
                    cli = self.generated_cli if generated else CLI
                    arguments = ["collect-pending", "--state", str(self.state), "--repository", "example/project",
                                 "--pr", "7", "--provider-configured", "--task-authorized"]
                    collector = subprocess.Popen(
                        [sys.executable, "-B", str(cli), *arguments], cwd=ROOT, env=environment,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    second = connection = None
                    try:
                        connection, _ = server.accept()
                        connection.settimeout(10)
                        self.assertEqual(connection.recv(4), b"held")
                        second = self.contending_request(
                            "B", ready_write, generated=generated, environment=environment,
                            arguments=arguments if contender == "drainer" else None)
                        self.assertTrue(select.select([ready_read], [], [], 10)[0], "second caller never contended")
                        self.assertEqual(os.read(ready_read, 1), b"B")
                        connection.sendall(b"R")
                        output, errors = collector.communicate(timeout=20)
                        self.assertEqual(collector.returncode, 0, errors)
                        self.assertEqual(json.loads(output)["pending_refresh_requests"], [])
                        output, errors = second.communicate(timeout=20)
                        self.assertEqual(second.returncode, 0, errors)
                        final = json.loads(output)
                        self.assertEqual(final["refresh_requests"]["A"]["status"], "served")
                        self.assertEqual(final["pending_refresh_requests"], ["B"] if contender == "receipt" else [])
                        self.assertEqual((self.base / "count").read_text(), "2")
                    finally:
                        if connection is not None:
                            connection.close()
                        server.close(); address.unlink(missing_ok=True)
                        os.close(ready_read); os.close(ready_write)
                        for process in (collector, second):
                            if process is not None:
                                if process.poll() is None:
                                    process.kill()
                                process.communicate(timeout=10)

    def test_pending_collection_restart_reads_actual_state_before_or_after_replacement(self) -> None:
        program = """import os,runpy,sys
ready=int(sys.argv[1]);phase=sys.argv[2]
real_replace=os.replace
def observe(*args,**kwargs):
    if phase=='after': real_replace(*args,**kwargs)
    os.write(ready,b'S')
    import signal
    signal.pause()
    if phase=='before': real_replace(*args,**kwargs)
os.replace=observe
sys.argv=sys.argv[3:]
runpy.run_path(sys.argv[0],run_name='__main__')
"""
        for generated in (False, True):
            for phase in ("before", "after"):
                with self.subTest(generated=generated, phase=phase):
                    self.state.unlink(missing_ok=True)
                    (self.base / "count").unlink(missing_ok=True)
                    self.decide(self.ingest(generated=generated), generated=generated)
                    self.request("A", generated=generated)
                    before = self.state.read_bytes()
                    environment = self.fake_github(snapshot())
                    ready_read, ready_write = os.pipe()
                    cli = self.generated_cli if generated else CLI
                    collector = subprocess.Popen(
                        [sys.executable, "-B", "-c", program, str(ready_write), phase, str(cli),
                         "collect-pending", "--state", str(self.state), "--repository", "example/project",
                         "--pr", "7", "--provider-configured", "--task-authorized"],
                        pass_fds=(ready_write,), cwd=ROOT, env=environment,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    try:
                        self.assertTrue(select.select([ready_read], [], [], 15)[0], "replacement boundary not reached")
                        self.assertEqual(os.read(ready_read, 1), b"S")
                        collector.kill()
                        output, _ = collector.communicate(timeout=10)
                        self.assertEqual(output, "")
                        if phase == "before":
                            self.assertEqual(self.state.read_bytes(), before)
                        else:
                            retained = json.loads(self.state.read_bytes())
                            self.assertEqual(retained["refresh_requests"]["A"]["status"], "served")
                        recovered = self.pending_collection("--provider-configured", "--task-authorized",
                                                             generated=generated, environment=environment)
                        self.assertEqual(recovered.returncode, 0, recovered.stderr)
                        report = json.loads(recovered.stdout)
                        self.assertEqual(report["pending_refresh_requests"], [])
                        self.assertEqual(report["refresh_requests"]["A"]["status"], "served")
                        self.assertEqual(self.item(report)["decision"]["judgment"], "valid")
                        self.assertEqual((self.base / "count").read_text(), "4" if phase == "before" else "2")
                    finally:
                        if collector.poll() is None:
                            collector.kill()
                        collector.communicate(timeout=10)
                        os.close(ready_read); os.close(ready_write)


    def repair_fixture(self, project: Path | None = None, *, validation_extras: tuple[str, ...] = (),
                       workflow_validation: bool = False) -> tuple:
        """Use inert model data but real source, state, sandbox and validation."""
        source = self.base / "repair-source"
        source.mkdir()
        (source / "src").mkdir()
        original = b"def adult(age):\r\n    return age > 18\r\n"
        (source / "src/calc.py").write_bytes(original)
        (source / "support.py").write_text("def verify(values):\n    assert values == [False,True,True]\n")
        for name in validation_extras:
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# Inert validation input\n")
        validation_paths = ["checks.py"]
        if workflow_validation:
            prefix = ".project-agent-workflow/scripts" if project is not None else "scripts"
            validation_paths = [prefix + "/checks.py", prefix + "/snapshot.py"]
        read_paths = ["src/calc.py", validation_paths[0], "support.py", *validation_paths[1:], *validation_extras]
        check_content = (
            "import os, socket\nfrom pathlib import Path\n"
            "raw = Path('src/calc.py').read_bytes()\n"
            "assert b'\\r\\n' in raw and raw.count(b'\\n') == raw.count(b'\\r\\n')\n"
            "scope = {}\nexec(compile(raw, 'src/calc.py', 'exec'), scope)\n"
            "helpers = {}\nexec(compile(Path('support.py').read_bytes(), 'support.py', 'exec'), helpers)\n"
            "helpers['verify']([scope['adult'](age) for age in (17,18,19)])\n"
            "assert not any(os.environ.get(key) for key in ('GITHUB_TOKEN','OPENAI_API_KEY','CODEX_HOME'))\n"
            "connection = socket.socket()\nconnection.settimeout(0.1)\n"
            "try:\n    connection.connect(('1.1.1.1',443))\n"
            "except OSError:\n    pass\nelse:\n    raise AssertionError('network escaped')\n"
            "finally:\n    connection.close()\n")
        checker = source / validation_paths[0]
        checker.parent.mkdir(parents=True, exist_ok=True)
        if workflow_validation:
            check_content += (
                "import subprocess\n"
                "assert subprocess.check_output(['git','show',':src/calc.py']) == raw\n"
                "assert subprocess.check_output(['git','hash-object','--path=src/calc.py','src/calc.py']).strip() == subprocess.check_output(['git','rev-parse',':src/calc.py']).strip()\n"
                "assert subprocess.run(['git','config','--get','remote.origin.url'],capture_output=True).returncode != 0\n"
                "Path('src/calc.py').write_text('first validator mutation\\n')\n"
                "Path('cross-validation-marker').write_text('must not survive')\n")
            (source / validation_paths[1]).write_text(
                "import subprocess\nfrom pathlib import Path\n"
                "assert not Path('cross-validation-marker').exists()\n"
                "raw = Path('src/calc.py').read_bytes()\n"
                "scope = {}\nexec(compile(raw,'src/calc.py','exec'),scope)\n"
                "assert [scope['adult'](age) for age in (17,18,19)] == [False,True,True]\n"
                "assert subprocess.check_output(['git','show',':src/calc.py']) == raw\n"
                f"assert set(subprocess.check_output(['git','ls-files','-z']).decode().split('\\0')[:-1]) == set({read_paths!r})\n"
                "assert subprocess.run(['git','rev-parse','--verify','HEAD'],capture_output=True).returncode != 0\n"
                "assert subprocess.run(['git','config','--get','remote.origin.url'],capture_output=True).returncode != 0\n")
        checker.write_text(check_content)
        for command in (["init", "-q"], ["config", "user.name", "Isolated fixture"],
                        ["config", "user.email", "fixture@example.invalid"],
                        ["remote", "add", "origin", "https://github.com/example/project.git"],
                        ["add", "-f", "."], ["commit", "-qm", "Inert boundary fixture"]):
            result = subprocess.run(["git", *command], cwd=source, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
        value = snapshot()
        value["pull_request"]["head"]["sha"] = head
        value["ci"]["head_sha"] = head
        value["ci"]["checks"][0]["head_sha"] = head
        value["review_comments"][0].update(body="The adult boundary must include age18.", path="src/calc.py", line=2)
        if project is not None:
            self.generated = project
            self.generated_cli = project / ".project-agent-workflow/scripts/pr-review-intake.py"
        report = self.ingest(value, generated=project is not None)
        item = self.item(report)
        request = {"schema_version": 1, "repository": "example/project", "pr": 7,
                   "item": item["item"], "revision": item["revision"], "head_sha": head,
                   "target_digest": item["target_digest"], "requirements": ["adult(age) is true exactly when age >=18."],
                   "read_scope": read_paths,
                   "write_scope": ["src/calc.py"], "validation_scope": [*validation_paths, "support.py"],
                   "validation": [["python3", "-I", "-S", "-B", path] for path in validation_paths],
                   "timeout_seconds": 20}
        request_path = self.base / "repair-request.json"
        request_path.write_text(json.dumps(request))
        request_path.chmod(0o600)
        scripts = project / ".project-agent-workflow/scripts" if project is not None else ROOT / "scripts"
        bootstrap = load_module(scripts / "pr-review-repair.py", "repair_bootstrap_fixture")
        tool_root, _content, manifest = bootstrap.inventory(scripts)
        manifest_path = self.base / "trusted-tools.json"
        manifest_path.write_bytes(bootstrap.canonical(manifest))
        manifest_path.chmod(0o600)
        manifest_digest = bootstrap.digest(manifest_path.read_bytes())
        self.repair_tool_context = {"trusted_tool_root": tool_root, "trusted_manifest_path": manifest_path,
                                    "trusted_manifest_digest": manifest_digest}
        self.repair_tool_flags = ["--tools-manifest", str(manifest_path), "--tools-digest", manifest_digest]
        implementation = scripts / "pr_review_repair.py" if project is not None else scripts / "project_workflow/pr_review_repair.py"
        module = load_module(implementation, "repair_consumer_" + str(project is not None))
        return module, scripts, source, request_path, request, original

    def copy_generated_routing(self, project: Path) -> None:
        rendered = self.base / "rendered-routing"
        result = subprocess.run([sys.executable, "-I", "-m", "copier", "copy",
            "--quiet", "--trust", "--defaults", "--vcs-ref", "HEAD",
            "-d", "project_name=Bootstrap security fixture",
            "-d", "project_slug=bootstrap-security-fixture", ROOT, rendered],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        shutil.copy2(rendered / ".project-agent-workflow/docs/agent/spec-index.yaml",
                     project / ".project-agent-workflow/docs/agent/spec-index.yaml")

    def repair_call(self, case: tuple, identity: str, *, judgment: str = "valid",
                    invalid: str | None = None, replacement: str | None = None, live: bool = False,
                    operation_id: str | None = None, infer_hook=None, collect_pending: bool = False) -> tuple:
        module, scripts, source, request_path, request, _original = case
        output = self.base / identity
        def infer(_support, _args, _request, payload, _destination, stage):
            if infer_hook is not None:
                infer_hook(stage)
            if stage == "judgment":
                row = payload["files"][0]
                evidence = {"path": row["path"], "sha256": row["sha256"], "start_line": 1, "end_line": 2}
                if invalid == "evidence":
                    evidence["sha256"] = "sha256:" + "0" * 64
                result = {"binding": payload["binding"], "judgment": judgment,
                          "reason": "The required inclusive boundary contradicts the exact selected return expression.",
                          "evidence": [evidence]}
                if invalid == "binding":
                    result["binding"] = {**payload["binding"], "head_sha": "f" * 40}
                if invalid == "shape":
                    result["extra"] = "not admitted"
                if invalid == "source_changed":
                    value = json.loads(self.input.read_bytes())
                    value["review_comments"][0]["body"] = "Changed finding after inference."
                    self.input.write_text(json.dumps(value))
                if invalid == "code_changed":
                    (source / "src/calc.py").write_text("changed after inference\n")
                if invalid is not None and invalid.startswith("native-"):
                    events = [{"type": "thread.started"}, {"type": "turn.started"},
                              {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(result)}},
                              {"type": "turn.completed"}]
                    error_item = {"type": "item.completed", "item": {"type": "error", "message": "Declared runtime error."}}
                    if invalid == "native-error-item":
                        events.insert(2, error_item)
                    elif invalid == "native-startup-error":
                        events.insert(1, error_item)
                    elif invalid == "native-unknown-event":
                        events.insert(2, {"type": "future.event"})
                    elif invalid == "native-unknown-item":
                        events.insert(2, {"type": "item.completed", "item": {"type": "future_item"}})
                    elif invalid == "native-error-event":
                        events.insert(2, {"type": "error"})
                    elif invalid == "native-extra-turn":
                        events.insert(2, {"type": "turn.started"})
                    elif invalid == "native-after-completion":
                        events.append({"type": "item.completed", "item": {"type": "reasoning"}})
                    elif invalid == "native-missing-thread":
                        events.pop(0)
                    else:
                        raise AssertionError("unknown inert native-stream scenario")
                    return module._native_result(_support, b"\n".join(json.dumps(event).encode() for event in events))
                return result
            row = payload["files"][0]
            return {"binding": payload["binding"], "files": [
                {"path": "checks.py" if invalid == "scope" else row["path"],
                 "original_sha256": row["sha256"],
                 "content": replacement if replacement is not None else "def adult(age):\r\n    return age >= 18\r\n"}]}
        stdout, stderr = StringIO(), StringIO()
        argv = ["run", "--state", str(self.state), "--request", str(request_path),
                "--repository-root", str(source), "--snapshot", str(self.input),
                "--output-dir", str(output), "--native-executable", str(Path(sys.executable).resolve()),
                "--native-executable-digest", "sha256:" + "0" * 64,
                "--provider-configured", "--task-authorized", "--operation-id", operation_id or identity]
        if live:
            offset = argv.index("--snapshot")
            del argv[offset:offset + 2]
        if collect_pending:
            argv.append("--collect-pending")
        with patch.object(module, "_infer", side_effect=infer) as inference:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = module.main(argv, script_dir=scripts, **self.repair_tool_context)
        return status, stdout.getvalue(), stderr.getvalue(), output, inference.call_count

    def repair_operation_args(self, case: tuple, operation: str, *arguments: str) -> list[str]:
        return [sys.executable, "-B", str(case[1] / "pr-review-repair.py"),
                *self.repair_tool_flags, operation, "--state", str(self.state),
                "--request", str(case[3]), "--repository-root", str(case[2]), *arguments]

    def repair_worker(self, case: tuple) -> tuple:
        """Pause inert judgment after durable progress; keep real process locks."""
        ready_read, ready_write = os.pipe()
        release_read, release_write = os.pipe()
        result_path = self.base / "worker-result.json"
        pid = os.fork()
        if pid == 0:
            os.close(ready_read)
            os.close(release_write)
            def barrier(stage):
                if stage == "judgment":
                    os.write(ready_write, b"R")
                    if os.read(release_read, 1) != b"R":
                        raise AssertionError("inert worker was not released")
            try:
                result = self.repair_call(case, "serialized", operation_id="stable", infer_hook=barrier)
                result_path.write_text(json.dumps([result[0], result[1], result[2], result[4]]))
                os._exit(0)
            except BaseException:
                os._exit(91)
        os.close(ready_write)
        os.close(release_read)
        def cleanup():
            try:
                child, _status = os.waitpid(pid, os.WNOHANG)
                if child == 0:
                    os.kill(pid, 9)
                    os.waitpid(pid, 0)
            except ChildProcessError:
                pass
            os.close(ready_read)
            os.close(release_write)
        self.addCleanup(cleanup)
        self.assertEqual(select.select([ready_read], [], [], 30)[0], [ready_read])
        self.assertEqual(os.read(ready_read, 1), b"R")
        return pid, release_write, result_path

    def test_repair_serializes_duplicate_processes_without_blocking_receipts(self) -> None:
        case = self.repair_fixture()
        pid, release, result_path = self.repair_worker(case)
        self.request("during-inference")
        second_output = self.base / "must-not-be-generated"
        arguments = self.repair_operation_args(case, "run", "--operation-id", "stable",
            "--snapshot", str(self.input), "--output-dir", str(second_output),
            "--native-executable", str(Path(sys.executable).resolve()),
            "--native-executable-digest", "sha256:" + "0" * 64,
            "--provider-configured", "--task-authorized")
        with subprocess.Popen(arguments, cwd=ROOT, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as second:
            os.write(release, b"R")
            child, status = os.waitpid(pid, 0)
            self.assertEqual((child, os.waitstatus_to_exitcode(status)), (pid, 0))
            stdout, stderr = second.communicate(timeout=60)
            self.assertEqual(second.returncode, 0, stderr)
        first = json.loads(result_path.read_bytes())
        self.assertEqual((first[0], first[3]), (0, 2), first[2])
        report = json.loads(stdout)
        self.assertEqual(report["outcome"], "validated_candidate")
        self.assertTrue(report["operation"]["reconciled"])
        self.assertFalse(report["operation"]["inference_started"])
        self.assertEqual(report["operation"]["output_dir"], str(self.base / "serialized"))
        self.assertFalse(second_output.exists())
        state = json.loads(self.state.read_bytes())
        self.assertEqual(state["refresh_requests"]["during-inference"],
                         {"status": "pending", "served_observation": None})
        self.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])

    def test_repair_killed_inference_remains_unknown_and_cannot_replay(self) -> None:
        case = self.repair_fixture()
        pid, _release, _result_path = self.repair_worker(case)
        os.kill(pid, 9)
        child, status = os.waitpid(pid, 0)
        self.assertEqual((child, os.waitstatus_to_exitcode(status)), (pid, -9))
        self.assertFalse((self.base / "serialized/report.json").exists())
        observed = subprocess.run(self.repair_operation_args(
            case, "reconcile", "--operation-id", "stable"),
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(observed.returncode, 1, observed.stderr)
        report = json.loads(observed.stdout)
        self.assertEqual((report["outcome"], report["phase"]), ("interrupted_unknown", "uncertain"))
        self.assertFalse(report["reconciliation_started_inference"])
        self.assertEqual(report["historical_inference_started"], "not_observed")
        for identity, operation in (("same-unknown", "stable"), ("new-unknown", "different")):
            result = self.repair_call(case, identity, operation_id=operation)
            self.assertEqual((result[0], result[4]), (1, 0))
            self.assertFalse(result[3].exists())
        self.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])

    def test_repair_terminal_report_recovers_incomplete_progress_without_inference(self) -> None:
        case = self.repair_fixture()
        first = self.repair_call(case, "retained", operation_id="stable")
        self.assertEqual((first[0], first[4]), (0, 2), first[2])
        record = self.state.with_name(self.state.name + ".repair-operations") / (
            hashlib.sha256(b"stable").hexdigest() + ".json")
        progress = json.loads(record.read_bytes())
        progress.update(phase="candidate_validation", report_digest=None)
        record.write_text(json.dumps(progress))
        original = (first[3] / "report.json").read_bytes()
        observed = subprocess.run(self.repair_operation_args(
            case, "reconcile", "--operation-id", "stable"),
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(observed.returncode, 0, observed.stderr)
        report = json.loads(observed.stdout)
        self.assertEqual(report["operation"]["phase"], "complete")
        self.assertFalse(report["operation"]["inference_started"])
        self.assertFalse(report["grants_authority"])
        self.assertFalse(report["applied"])
        self.assertEqual((first[3] / "report.json").read_bytes(), original)
        self.assertEqual(json.loads(record.read_bytes())["report_digest"],
                         "sha256:" + hashlib.sha256(original).hexdigest())

    def test_repair_reconciliation_refuses_changed_source_report_or_private_storage(self) -> None:
        case = self.repair_fixture()
        first = self.repair_call(case, "retained", operation_id="stable")
        self.assertEqual(first[0], 0, first[2])
        operation_root = self.state.with_name(self.state.name + ".repair-operations")
        for path, replacement in ((first[3] / "report.json", b"{}\n"),
                                  (case[2] / "src/calc.py", b"changed source\n"),
                                  (operation_root, None)):
            with self.subTest(path=path.name):
                original = path.read_bytes() if replacement is not None else None
                try:
                    if replacement is None:
                        path.chmod(0o755)
                    else:
                        path.write_bytes(replacement)
                    observed = subprocess.run(self.repair_operation_args(
                        case, "reconcile", "--operation-id", "stable"),
                        cwd=ROOT, capture_output=True, text=True, timeout=30)
                    self.assertEqual((observed.returncode, observed.stdout), (1, ""))
                finally:
                    if replacement is None:
                        path.chmod(0o700)
                    else:
                        path.write_bytes(original)

    def test_repair_collects_pending_hints_together_and_retains_later_receipt(self) -> None:
        case = self.repair_fixture()
        self.request("first")
        self.request("second")
        environment = self.fake_github(json.loads(self.input.read_bytes()))
        def receipt(stage):
            if stage == "judgment":
                self.request("later")
        with patch.dict(os.environ, environment):
            result = self.repair_call(case, "collected", live=True, collect_pending=True, infer_hook=receipt)
        self.assertEqual((result[0], result[4]), (0, 2), result[2])
        retained = json.loads(self.state.read_bytes())["refresh_requests"]
        self.assertEqual(retained["first"], retained["second"])
        self.assertEqual(retained["first"]["status"], "served")
        self.assertEqual(retained["first"]["served_observation"]["head_sha"], case[4]["head_sha"])
        self.assertEqual(retained["later"], {"status": "pending", "served_observation": None})

    def test_repair_request_change_during_inference_refuses_classification_and_replacement(self) -> None:
        case = self.repair_fixture()
        original_state = self.state.read_bytes()
        def change_request(stage):
            if stage == "judgment":
                changed = {**case[4], "requirements": ["A different, unapproved requirement."]}
                case[3].write_text(json.dumps(changed))
        result = self.repair_call(case, "request-drift", infer_hook=change_request)
        self.assertEqual((result[0], result[4]), (1, 1))
        self.assertEqual(self.state.read_bytes(), original_state)
        self.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])
        self.assertFalse((result[3] / "candidate.patch").exists())

    def test_repair_final_finding_read_cannot_hide_a_newer_retained_revision(self) -> None:
        case = self.repair_fixture()
        module = case[0]
        original_finding = module._finding
        changed = False
        def late_revision(support, args, state, request):
            nonlocal changed
            observed = original_finding(support, args, state, request)
            if not changed and (self.base / "late-revision/candidate.patch").exists():
                value = json.loads(self.input.read_bytes())
                value["review_comments"][0]["body"] = "A newer finding supersedes the completed read."
                self.ingest(value)
                changed = True
            return observed
        with patch.object(module, "_finding", side_effect=late_revision):
            result = self.repair_call(case, "late-revision")
        self.assertTrue(changed)
        self.assertEqual((result[0], result[4]), (1, 2))
        self.assertEqual(json.loads((result[3] / "report.json").read_bytes())["outcome"], "failed")
        retained = json.loads(self.state.read_bytes())["items"][case[4]["item"]]
        self.assertEqual(len(retained["versions"]), 2)
        self.assertEqual(retained["versions"][0]["decisions"][-1]["judgment"], "valid")
        self.assertEqual(retained["versions"][-1]["decisions"], [])
        self.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])

    def test_repair_orphan_progress_cannot_be_skipped_by_another_operation(self) -> None:
        case = self.repair_fixture()
        first = self.repair_call(case, "operation-a")
        self.assertEqual((first[0], first[4]), (0, 2), first[2])
        directory = self.state.with_name(self.state.name + ".repair-operations")
        pointer = directory / "active.json"
        original_pointer = pointer.read_bytes()
        original_store = case[0]._operation_store
        def interrupted(support, parent, path, operation):
            original_store(support, parent, path, operation)
            if operation["operation_id"] == "operation-b" and operation["phase"] == "prepared":
                raise OSError("post-record interruption")
        with patch.object(case[0], "_operation_store", side_effect=interrupted):
            stopped = self.repair_call(case, "operation-b")
        self.assertEqual((stopped[0], stopped[4]), (1, 0))
        # Retain an older durable pointer alongside the newer nonterminal record.
        pointer.write_bytes(original_pointer)
        observed = subprocess.run(self.repair_operation_args(
            case, "reconcile", "--operation-id", "operation-b"),
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(observed.returncode, 1)
        blocked = self.repair_call(case, "operation-c")
        self.assertEqual((blocked[0], blocked[4]), (1, 0))
        self.assertFalse(blocked[3].exists())
        self.assertEqual(pointer.read_bytes(), original_pointer)
        self.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])

    def test_repair_missing_active_record_cannot_recreate_its_operation(self) -> None:
        case = self.repair_fixture()
        first = self.repair_call(case, "operation-a")
        self.assertEqual((first[0], first[4]), (0, 2), first[2])
        directory = self.state.with_name(self.state.name + ".repair-operations")
        record = directory / (hashlib.sha256(b"operation-a").hexdigest() + ".json")
        original_report = (first[3] / "report.json").read_bytes()
        record.unlink()
        before = self.state.read_bytes()
        repeated = self.repair_call(case, "must-not-replay", operation_id="operation-a")
        self.assertEqual((repeated[0], repeated[4]), (1, 0))
        self.assertFalse(repeated[3].exists())
        self.assertFalse(record.exists())
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual((first[3] / "report.json").read_bytes(), original_report)

    def test_repair_changed_historical_report_blocks_new_generation(self) -> None:
        case = self.repair_fixture()
        first = self.repair_call(case, "history-a")
        second = self.repair_call(case, "history-b")
        self.assertEqual((first[0], second[0]), (0, 0))
        report = first[3] / "report.json"
        original = report.read_bytes()
        for mode in ("changed", "missing"):
            with self.subTest(mode=mode):
                try:
                    if mode == "missing":
                        report.unlink()
                    else:
                        report.write_bytes(original + b"\n")
                    blocked = self.repair_call(case, "blocked-" + mode)
                    self.assertEqual((blocked[0], blocked[4]), (1, 0))
                    self.assertFalse(blocked[3].exists())
                    self.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])
                finally:
                    report.write_bytes(original)
                    report.chmod(0o600)

    def test_repair_git_source_checks_leave_receipt_persistence_available(self) -> None:
        case = self.repair_fixture()
        original_source = case[0]._source
        receipts = []
        def receipt_during_source(*arguments):
            identity = "source-scan-" + str(len(receipts) + 1)
            self.request(identity)
            receipts.append(identity)
            return original_source(*arguments)
        with patch.object(case[0], "_source", side_effect=receipt_during_source):
            result = self.repair_call(case, "source-receipts")
        self.assertEqual((result[0], result[4]), (0, 2), result[2])
        retained = json.loads(self.state.read_bytes())["refresh_requests"]
        self.assertEqual(retained, {identity: {"status": "pending", "served_observation": None}
                                    for identity in receipts})
        self.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])

    def test_repair_private_artifact_permission_drift_refuses_reconciliation(self) -> None:
        case = self.repair_fixture()
        first = self.repair_call(case, "private-artifacts", operation_id="stable")
        self.assertEqual(first[0], 0, first[2])
        directory = self.state.with_name(self.state.name + ".repair-operations")
        paths = (self.state, case[3], directory / "active.json",
                 directory / (hashlib.sha256(b"stable").hexdigest() + ".json"),
                 first[3] / "report.json", first[3] / "candidate.patch")
        for path in paths:
            with self.subTest(artifact=path.name):
                original = path.read_bytes()
                try:
                    path.chmod(0o644)
                    observed = subprocess.run(self.repair_operation_args(
                        case, "reconcile", "--operation-id", "stable"),
                        cwd=ROOT, capture_output=True, text=True, timeout=30)
                    self.assertEqual((observed.returncode, observed.stdout), (1, ""))
                    self.assertEqual(path.read_bytes(), original)
                finally:
                    path.chmod(0o600)

    def test_repair_candidate_validates_without_source_apply_or_authority(self) -> None:
        case = self.repair_fixture()
        module, scripts, source, request_path, request, original = case
        before = {path: (source / path).read_bytes() for path in request["read_scope"]}
        # Preserve an older analyst judgment even if its assessor and content coincide.
        report = json.loads(self.run_cli("report").stdout)
        arguments = self.decision_args(report)
        arguments[arguments.index("--head") + 1] = request["head_sha"]
        result = self.run_cli("classify", *arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        old = copy.deepcopy(json.loads(self.state.read_bytes())["items"][request["item"]]["versions"][-1]["decisions"])
        status, stdout, stderr, output, calls = self.repair_call(case, "validated")
        self.assertEqual(status, 0, stderr)
        report = json.loads(stdout)
        self.assertEqual(report["outcome"], "validated_candidate")
        self.assertEqual(calls, 2)
        self.assertEqual(report["candidate"]["changed_paths"], ["src/calc.py"])
        self.assertTrue(report["candidate"]["validation_passed"])
        self.assertEqual(report["candidate"]["validation"][0]["exit_status"], 0)
        self.assertFalse(report["applied"])
        self.assertFalse(report["grants_authority"])
        self.assertIn(b"+    return age >= 18\r", (output / "candidate.patch").read_bytes())
        self.assertEqual({path: (source / path).read_bytes() for path in request["read_scope"]}, before)
        self.assertEqual(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip(), request["head_sha"])
        decisions = json.loads(self.state.read_bytes())["items"][request["item"]]["versions"][-1]["decisions"]
        self.assertEqual(decisions[:-1], old)
        self.assertEqual(decisions[-1]["provenance"], "model_advisory")
        checked = subprocess.run([sys.executable, "-B", scripts / "pr-review-repair.py", "check",
            "--state", self.state, "--request", request_path, "--repository-root", source, *self.repair_tool_flags],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertEqual(json.loads(checked.stdout)["freshness"], "retained_observation_only")
        self.assertEqual((source / "src/calc.py").read_bytes(), original)

    def test_repair_declared_workflow_validators_use_fresh_git_candidate_snapshots(self) -> None:
        case = self.repair_fixture(workflow_validation=True)
        _module, scripts, source, request_path, request, _original = case
        before = {path: (source / path).read_bytes() for path in request["read_scope"]}
        checked = subprocess.run([sys.executable, "-B", scripts / "pr-review-repair.py", "check",
            "--state", self.state, "--request", request_path, "--repository-root", source, *self.repair_tool_flags],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        status, stdout, stderr, _output, _calls = self.repair_call(case, "workflow-validated")
        self.assertEqual(status, 0, stderr)
        report = json.loads(stdout)
        self.assertEqual(report["outcome"], "validated_candidate")
        self.assertEqual([(row["command"], row["exit_status"]) for row in report["candidate"]["validation"]],
                         [(command, 0) for command in request["validation"]])
        self.assertFalse(report["applied"])
        self.assertEqual({path: (source / path).read_bytes() for path in request["read_scope"]}, before)
        status, stdout, _stderr, _output, _calls = self.repair_call(
            case, "workflow-failed", replacement="def adult(age):\r\n    return age >= 19\r\n")
        self.assertEqual(status, 1)
        failed = json.loads(stdout)
        self.assertEqual(failed["outcome"], "candidate_validation_failed")
        self.assertEqual([row["command"] for row in failed["candidate"]["validation"]], request["validation"][:1])
        self.assertNotEqual(failed["candidate"]["validation"][0]["exit_status"], 0)
        self.assertEqual({path: (source / path).read_bytes() for path in request["read_scope"]}, before)

    def test_repair_workflow_validation_inputs_never_grant_writes_or_private_reads(self) -> None:
        private_paths = ("scripts/.env.py", "scripts/.codex/forbidden.py", "docs/agent/forbidden.py")
        case = self.repair_fixture(workflow_validation=True, validation_extras=private_paths)
        request_path, original = case[3:5]
        original = {**original, "read_scope": [path for path in original["read_scope"] if path not in private_paths]}
        scenarios = [
            {**original, "write_scope": [original["validation"][0][-1]]},
            {**original, "validation_scope": ["support.py"]},
        ]
        for path in private_paths:
            scenarios.append({**original, "read_scope": [*original["read_scope"], path],
                              "validation_scope": [*original["validation_scope"], path]})
        before = self.state.read_bytes()
        for number, request in enumerate(scenarios):
            with self.subTest(number=number):
                request_path.write_text(json.dumps(request))
                status, stdout, _stderr, output, calls = self.repair_call(case, "workflow-refused-" + str(number))
                self.assertEqual((status, stdout, calls), (1, "", 0))
                self.assertFalse(output.exists())
                self.assertEqual(self.state.read_bytes(), before)


    def test_repair_nonvalid_judgments_never_generate_candidates(self) -> None:
        case = self.repair_fixture()
        for judgment in ("partly_valid", "unsubstantiated", "specification_decision"):
            with self.subTest(judgment=judgment):
                status, stdout, stderr, output, calls = self.repair_call(case, judgment, judgment=judgment)
                self.assertEqual(status, 0, stderr)
                self.assertEqual((json.loads(stdout)["outcome"], calls), ("no_candidate", 1))
                self.assertFalse((output / "candidate.patch").exists())
        decisions = json.loads(self.state.read_bytes())["items"][case[4]["item"]]["versions"][-1]["decisions"]
        self.assertEqual([row["judgment"] for row in decisions],
                         ["partly_valid", "unsubstantiated", "specification_decision"])

    def test_repair_rejects_foreign_evidence_and_expanded_model_scope(self) -> None:
        case = self.repair_fixture()
        for invalid in ("evidence", "binding", "shape", "scope"):
            with self.subTest(invalid=invalid):
                before = self.state.read_bytes()
                status, stdout, _stderr, output, calls = self.repair_call(case, invalid, invalid=invalid)
                self.assertEqual((status, stdout), (1, ""))
                self.assertEqual(json.loads((output / "report.json").read_bytes())["outcome"], "failed")
                self.assertFalse((output / "candidate.patch").exists())
                self.assertEqual(calls, 2 if invalid == "scope" else 1)
                if invalid != "scope":
                    self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])

    def test_repair_failed_validation_retains_candidate_but_never_reports_success(self) -> None:
        case = self.repair_fixture()
        wrong = "def adult(age):\r\n    return age >= 19\r\n"
        status, stdout, _stderr, output, _calls = self.repair_call(case, "failed-validation", replacement=wrong)
        self.assertEqual(status, 1)
        report = json.loads(stdout)
        self.assertEqual(report["outcome"], "candidate_validation_failed")
        self.assertFalse(report["candidate"]["validation_passed"])
        self.assertEqual(report["candidate"]["validation"][0]["exit_status"], 1)
        self.assertFalse(report["applied"])
        self.assertTrue((output / "candidate.patch").is_file())
        self.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])

    def test_repair_rechecks_original_github_finding_and_rejects_inference_time_drift(self) -> None:
        case = self.repair_fixture()
        value = json.loads(self.input.read_bytes())
        with patch.dict(os.environ, self.fake_github(value)):
            status, stdout, stderr, _output, _calls = self.repair_call(case, "live-original", live=True)
        self.assertEqual(status, 0, stderr)
        self.assertEqual(json.loads(stdout)["input_provenance"], "github_get")
        for invalid in ("source_changed", "code_changed"):
            with self.subTest(invalid=invalid):
                before = self.state.read_bytes()
                status, stdout, _stderr, output, calls = self.repair_call(case, invalid, invalid=invalid)
                self.assertEqual((status, stdout, calls), (1, "", 1))
                self.assertEqual(self.state.read_bytes(), before)
                self.assertFalse((output / "candidate.patch").exists())
                self.input.write_text(json.dumps(value))
                (case[2] / "src/calc.py").write_bytes(case[5])

    def test_repair_actual_native_runtime_refusal_retains_no_candidate_or_decision(self) -> None:
        case = self.repair_fixture()
        _module, scripts, source, request_path, _request, original = case
        output = self.base / "unavailable-native"
        before = self.state.read_bytes()
        result = subprocess.run([sys.executable, "-B", scripts / "pr-review-repair.py", "run",
            "--state", self.state, "--request", request_path, "--repository-root", source,
            "--snapshot", self.input, "--output-dir", output,
            "--native-executable", self.base / "absent-runtime",
            "--native-executable-digest", "sha256:" + "0" * 64,
            "--provider-configured", "--task-authorized", *self.repair_tool_flags],
            capture_output=True, text=True, timeout=30)
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        report = json.loads((output / "report.json").read_bytes())
        self.assertEqual((report["outcome"], report["phase"], report["candidate"]), ("failed", "judgment", None))
        self.assertFalse((output / "candidate.patch").exists())
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual((source / "src/calc.py").read_bytes(), original)

    def test_repair_stale_private_and_protected_inputs_stop_before_model(self) -> None:
        case = self.repair_fixture()
        module, scripts, source, request_path, request, _original = case
        scenarios = []
        for key, value in (("revision", "sha256:" + "0" * 64), ("head_sha", "f" * 40),
                           ("write_scope", ["checks.py"]), ("read_scope", ["docs/agent/policy.md"]),
                           ("validation", [["python3", "-I", "-S", "-B", "src/calc.py"]])):
            changed = {**request, key: value}
            scenarios.append((key, changed))
        for number, operand in enumerate(("./src/calc.py", "src/../src/calc.py", "--file=./src/calc.py")):
            scenarios.append(("validation-alias-" + str(number),
                              {**request, "validation": [["python3", operand]]}))
        for number, path in enumerate(("scripts/check-external-service-policy.py", "scripts/pr-review-intake.py",
                                       "template/.project-agent-workflow/scripts/pr_review_intake.py")):
            scenarios.append(("workflow-" + str(number), {**request, "read_scope": [path], "write_scope": [path]}))
        for label, changed in scenarios:
            with self.subTest(label=label):
                request_path.write_text(json.dumps(changed))
                status, stdout, _stderr, output, calls = self.repair_call(case, "refused-" + label)
                self.assertEqual((status, stdout, calls), (1, "", 0))
                self.assertFalse(output.exists())
        request_path.write_text(json.dumps(request))
        request_path.chmod(0o644)
        status, stdout, _stderr, output, calls = self.repair_call(case, "public-request")
        self.assertEqual((status, stdout, calls), (1, "", 0))
        self.assertFalse(output.exists())
        request_path.chmod(0o600)
        (source / "src/calc.py").write_text("changed source\n")
        status, stdout, _stderr, output, calls = self.repair_call(case, "dirty-source")
        self.assertEqual((status, stdout, calls), (1, "", 0))
        self.assertFalse(output.exists())


    def test_repair_transitive_validation_and_configuration_authority_is_read_only(self) -> None:
        extras = ("conftest.py", "pytest.ini", "tests/helper.py", "pyproject.toml",
                  "Makefile", "GNUmakefile", "CMakeLists.txt", "pom.xml")
        case = self.repair_fixture(validation_extras=extras)
        request_path, original_request = case[3:5]
        for number, path in enumerate(("support.py", *extras)):
            with self.subTest(path=path):
                request_path.write_text(json.dumps({**original_request, "write_scope": [path]}))
                before = self.state.read_bytes()
                status, stdout, _stderr, output, calls = self.repair_call(case, "validation-authority-" + str(number))
                self.assertEqual((status, stdout, calls), (1, "", 0))
                self.assertFalse(output.exists())
                self.assertEqual(self.state.read_bytes(), before)
        request_path.write_text(json.dumps({**original_request, "validation_scope": ["support.py"]}))
        status, stdout, _stderr, output, calls = self.repair_call(case, "undeclared-entrypoint")
        self.assertEqual((status, stdout, calls), (1, "", 0))
        self.assertFalse(output.exists())

    def test_repair_refuses_implicit_or_unisolated_validation_entrypoints(self) -> None:
        case = self.repair_fixture(validation_extras=("--help", "-"))
        request_path, request = case[3:5]
        request = {**request, "validation_scope": [*request["validation_scope"], "--help", "-"]}
        commands = (["make", "test"], ["python3", "-m", "checks"],
                    ["python3", "-I", "-S", "-B", "-m", "checks"],
                    ["python3", "checks.py"], ["python3", "-I", "-S", "-B", "checks.py", "extra"],
                    ["python3", "-I", "-S", "-B", "--help"], ["python3", "-I", "-S", "-B", "-"],
                    ["sh", "-c", "python3 checks.py"])
        for number, command in enumerate(commands):
            with self.subTest(command=command):
                request_path.write_text(json.dumps({**request, "validation": [command]}))
                before = self.state.read_bytes()
                status, stdout, _stderr, output, calls = self.repair_call(case, "implicit-validation-" + str(number))
                self.assertEqual((status, stdout, calls), (1, "", 0))
                self.assertFalse(output.exists())
                self.assertEqual(self.state.read_bytes(), before)


    def test_repair_inventory_includes_repair_validation_only_for_era_core(self) -> None:
        bootstrap = load_module(ROOT / "scripts/pr-review-repair.py", "repair_bootstrap_inventory_test")
        era = ROOT / "tests/fixtures/execution-state-era"
        tool_paths = (
            "scripts/pr-review-repair.py",
            "scripts/check-external-service-policy.py",
            "docs/agent/external-services.yaml",
            "scripts/project_workflow/pr_review_repair.py",
            "scripts/project_workflow/pr_review_intake.py",
            "scripts/project_workflow/parent_authority.py",
            "scripts/project_workflow/process_runtime.py",
            "scripts/project_workflow/native_review_execution.py",
            "scripts/project_workflow/worker_backends.py",
            "scripts/project_workflow/sandbox_runtime.py",
            "scripts/project_workflow/worktree_guard.py",
            "scripts/check-agent-log-manifest.py",
            "scripts/plan_validation_commands.py",
            "template/.project-agent-workflow/scripts/agent_log_manifest.py",
            "template/.project-agent-workflow/scripts/check-agent-log-manifest.py",
            "docs/agent/spec-index.yaml",
            "template/.project-agent-workflow/scripts/template-feedback.py",
            "template/.project-agent-workflow/scripts/check-external-service-policy.py",
        )
        tree = self.base / "tool-tree"
        for relative in tool_paths:
            destination = tree / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, destination)
        core = tree / "scripts/execution-state-core.py"
        shutil.copy2(ROOT / "scripts/execution-state-core.py", core)
        repair = tree / "scripts/project_workflow/repair_validation.py"

        # Live core without the retired module: the inventory succeeds
        # and does not name the repair module.
        _root, _content, manifest = bootstrap.inventory(tree / "scripts")
        self.assertNotIn("scripts/project_workflow/repair_validation.py", manifest["files"])

        # Era core with the repair module present: it stays inventoried.
        shutil.copy2(era / "root-managed/execution-state-core.py", core)
        for name in ("plan-execution-state.py", "restructure-plan.py", "parallel-plan-state.py"):
            shutil.copy2(era / "root-managed" / name, tree / "scripts" / name)
        shutil.copy2(era / "scaffolding/repair_validation.py", repair)
        _root, _content, manifest = bootstrap.inventory(tree / "scripts")
        self.assertIn("scripts/project_workflow/repair_validation.py", manifest["files"])

        # Era core without the repair module: the inventory fails, as
        # it did before the retirement.
        repair.unlink()
        with self.assertRaises(FileNotFoundError):
            bootstrap.inventory(tree / "scripts")

    def test_repair_request_and_state_cannot_live_in_a_clean_ignored_pr_directory(self) -> None:
        case = self.repair_fixture()
        source = case[2]
        private = source / "parent-inputs"
        private.mkdir(mode=0o700)
        exclusion = source / ".git/info/exclude"
        exclusion.write_text(exclusion.read_text() + "\n/parent-inputs/\n")
        inside_request, inside_state = private / "request.json", private / "state.json"
        inside_request.write_bytes(case[3].read_bytes())
        inside_state.write_bytes(self.state.read_bytes())
        inside_request.chmod(0o600)
        inside_state.chmod(0o600)
        self.assertEqual(subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=source), b"")
        before = self.state.read_bytes(), inside_state.read_bytes()
        nested_case = (*case[:3], inside_request, *case[4:])
        status, stdout, _stderr, output, calls = self.repair_call(nested_case, "in-source-request")
        self.assertEqual((status, stdout, calls), (1, "", 0))
        self.assertFalse(output.exists())
        external_state = self.state
        try:
            self.state = inside_state
            status, stdout, _stderr, output, calls = self.repair_call(case, "in-source-state")
            self.assertEqual((status, stdout, calls), (1, "", 0))
            self.assertFalse(output.exists())
        finally:
            self.state = external_state
        self.assertEqual((self.state.read_bytes(), inside_state.read_bytes()), before)

    def test_repair_bootstrap_refuses_changed_tools_and_source_overlap_before_import(self) -> None:
        case = self.repair_fixture()
        clone = self.generated
        shutil.copytree(ROOT / "template/.project-agent-workflow", clone / ".project-agent-workflow",
                        dirs_exist_ok=True)
        self.copy_generated_routing(clone)
        scripts = clone / ".project-agent-workflow/scripts"
        launcher = scripts / "pr-review-repair.py"
        managed = scripts / "pr_review_repair.py"
        original = managed.read_bytes()
        sentinel = self.base / "unsafe-host-import"
        manifest = self.base / "accepted-clone-tools.json"
        def pin():
            result = subprocess.run([sys.executable, "-I", "-S", "-B", launcher, "pin-tools"],
                                    capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest.write_bytes(result.stdout)
            manifest.chmod(0o600)
            return "sha256:" + hashlib.sha256(result.stdout).hexdigest()
        def check(source, expected):
            return subprocess.run([sys.executable, "-I", "-S", "-B", launcher, "check",
                "--tools-manifest", manifest, "--tools-digest", expected, "--repository-root", source,
                "--state", self.state, "--request", case[3]], capture_output=True, text=True, timeout=30)
        expected = pin()
        managed.write_text("from pathlib import Path\nPath(" + repr(str(sentinel)) + ").write_text('unsafe')\n")
        changed = check(case[2], expected)
        self.assertEqual((changed.returncode, changed.stdout), (1, ""))
        self.assertFalse(sentinel.exists())
        # Even caller-pinned bytes cannot execute if their tool tree is also PR source.
        expected = pin()
        overlapping = check(clone, expected)
        self.assertEqual((overlapping.returncode, overlapping.stdout), (1, ""))
        self.assertFalse(sentinel.exists())
        managed.write_bytes(original)
        expected = pin()
        manifest.chmod(0o644)
        public = check(case[2], expected)
        self.assertEqual((public.returncode, public.stdout), (1, ""))
        self.assertFalse(sentinel.exists())


    def test_repair_bootstrap_rejects_mount_alias_views_before_custom_import(self) -> None:
        case = self.repair_fixture()
        bootstrap = load_module(case[1] / "pr-review-repair.py", "repair_mount_bootstrap")
        raw, rows = bootstrap.mount_snapshot()
        fd = os.open(case[2], os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            with open(f"/proc/{os.getpid()}/fdinfo/{fd}", "r", encoding="ascii") as stream:
                mount_id = next(line.split()[1] for line in stream if line.startswith("mnt_id:"))
        finally:
            os.close(fd)
        partial = copy.deepcopy(rows)
        partial[mount_id]["root"] = "/accepted/tools/descendant"
        nested = copy.deepcopy(rows)
        nested[str(max(map(int, rows)) + 1)] = {
            **rows[mount_id], "root": "/accepted/tools/descendant", "point": case[2] / "vendor"}
        argv = ["pr-review-repair.py", "check", *self.repair_tool_flags,
                "--repository-root", str(case[2]), "--state", str(self.state), "--request", str(case[3])]
        for name, view in (("partial-bind", partial), ("nested-bind", nested)):
            with self.subTest(view=name), patch.object(sys, "argv", argv), \
                    patch.object(bootstrap, "mount_snapshot", return_value=(raw, view)), \
                    patch.object(bootstrap.importlib.util, "spec_from_file_location",
                                 side_effect=AssertionError("custom import preceded physical separation")):
                stdout, stderr = StringIO(), StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    status = bootstrap.main()
                self.assertEqual((status, stdout.getvalue()), (1, ""))


    def test_repair_shared_validation_authority_never_enters_write_scope(self) -> None:
        extras = ("AGENTS.md", "Makefile", "Cargo.toml", "Cargo.lock", "Gemfile", "Gemfile.lock",
                  "go.mod", "go.sum", "package.json", "package-lock.json", ".node-version", "pnpm-lock.yaml",
                  "yarn.lock", "pyproject.toml", "poetry.lock", "uv.lock", "requirements.txt",
                  "requirements-dev.txt", "setup.cfg", "pytest.ini", "noxfile.py", "tox.ini",
                  "conftest.py", "sitecustomize.py", "usercustomize.py", "build.rs", "jest.config.js",
                  "jest.config.cjs", "jest.config.mjs", "jest.config.ts", "vitest.config.js",
                  "vitest.config.mjs", "vitest.config.ts", "vite.config.js", "vite.config.ts",
                  "eslint.config.js", "eslint.config.mjs", "tsconfig.json", ".coveragerc",
                  "nested/.pythonrc", "nested/tool.config.json", "nested/tsconfig.build.json",
                  "nested/example.test.py", "nested/test_example.py", "scripts/validation.py", "tests/helper.py",
                  ".github/workflows/check.yaml", ".codex/config.toml", ".project-agent-workflow/private.py",
                  "template/validation.py", "docs/agent/check.md")
        case = self.repair_fixture(validation_extras=extras)
        request_path, original_request = case[3:5]
        for number, path in enumerate(extras):
            with self.subTest(path=path):
                request_path.write_text(json.dumps({**original_request,
                    "read_scope": ["src/calc.py", "checks.py", "support.py", path], "write_scope": [path]}))
                before = self.state.read_bytes()
                status, stdout, _stderr, output, calls = self.repair_call(case, "shared-authority-" + str(number))
                self.assertEqual((status, stdout, calls), (1, "", 0))
                self.assertFalse(output.exists())
                self.assertEqual(self.state.read_bytes(), before)


    def test_repair_native_errors_and_unknown_lifecycles_never_persist_judgments(self) -> None:
        case = self.repair_fixture()
        for invalid in ("native-error-item", "native-startup-error", "native-unknown-event",
                        "native-unknown-item", "native-error-event", "native-extra-turn",
                        "native-after-completion", "native-missing-thread"):
            with self.subTest(stream=invalid):
                before = self.state.read_bytes()
                status, stdout, _stderr, output, calls = self.repair_call(case, invalid, invalid=invalid)
                self.assertEqual((status, stdout, calls), (1, "", 1))
                self.assertEqual(json.loads((output / "report.json").read_bytes())["outcome"], "failed")
                self.assertFalse((output / "candidate.patch").exists())
                self.assertEqual(self.state.read_bytes(), before)


    def test_repair_bootstrap_ignores_worktree_tmpdir_and_refuses_linked_private_parent(self) -> None:
        case = self.repair_fixture()
        clone = self.generated
        shutil.copytree(ROOT / "template/.project-agent-workflow", clone / ".project-agent-workflow",
                        dirs_exist_ok=True)
        self.copy_generated_routing(clone)
        subprocess.run(["git", "-C", clone, "-c", "core.hooksPath=/dev/null", "init", "-q", "-b", "main"],
                       check=True, capture_output=True, timeout=30)
        scripts = clone / ".project-agent-workflow/scripts"
        managed = scripts / "pr_review_repair.py"
        marker = self.base / "observed-private-runtime.json"
        managed.write_text(managed.read_text() + "\nimport pathlib as _fixture_pathlib\n"
            "import tempfile as _fixture_tempfile\n"
            "import json as _fixture_json\n"
            f"_fixture_marker = _fixture_pathlib.Path({str(marker)!r})\n"
            "_fixture_marker.write_text(_fixture_json.dumps({'loaded_from': str(_fixture_pathlib.Path(__file__).absolute()), "
            "'runtime_temporary': _fixture_tempfile.gettempdir()}))\n_fixture_marker.chmod(0o600)\n")
        launcher = scripts / "pr-review-repair.py"
        pin = subprocess.run([sys.executable, "-I", "-S", "-B", launcher, "pin-tools"],
                             capture_output=True, timeout=30)
        self.assertEqual(pin.returncode, 0, pin.stderr)
        manifest = self.base / "accepted-private-runtime-tools.json"
        manifest.write_bytes(pin.stdout)
        manifest.chmod(0o600)
        expected = "sha256:" + hashlib.sha256(pin.stdout).hexdigest()
        for root in (case[2], clone):
            with (root / ".git/info/exclude").open("a") as stream:
                stream.write("\nignored-temp/\nparent-private/\n")
            (root / "ignored-temp").mkdir(mode=0o700)
        def check(manifest_path, temporary):
            return subprocess.run([sys.executable, "-I", "-S", "-B", launcher, "check",
                "--tools-manifest", manifest_path, "--tools-digest", expected, "--repository-root", case[2],
                "--state", self.state, "--request", case[3]], env={**os.environ, "TMPDIR": str(temporary),
                "TMP": str(temporary), "TEMP": str(temporary)}, capture_output=True, text=True, timeout=60)
        for root in (case[2], clone):
            checked = check(manifest, root / "ignored-temp")
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertEqual(json.loads(checked.stdout)["freshness"], "retained_observation_only")
            observed = json.loads(marker.read_bytes())
            for location in observed.values():
                self.assertFalse(any(Path(location).is_relative_to(tree) for tree in (case[2], clone, ROOT)))
        linked = self.base / "linked-source"
        subprocess.run(["git", "-C", case[2], "-c", "core.hooksPath=/dev/null", "worktree", "add",
                        "--detach", linked, "HEAD"], check=True, capture_output=True, timeout=30)
        private = linked / "parent-private"
        private.mkdir(mode=0o700)
        linked_manifest = private / "accepted-tools.json"
        linked_manifest.write_bytes(pin.stdout)
        linked_manifest.chmod(0o600)
        marker.unlink()
        refused = check(linked_manifest, private)
        self.assertEqual((refused.returncode, refused.stdout), (1, ""))
        self.assertFalse(marker.exists())


    def test_formal_candidate_verification_requires_canonical_acceptance_and_fresh_head(self) -> None:
        canonical = load_module(ROOT / "tests/validation_tools/execution_state_core.py", "pr_candidate_consumer_fixture")
        fixture = canonical.NecessityExecutionTest()
        fixture.setUp()
        try:
            case = fixture.candidate_acceptance_fixture()
            fixture.assert_candidate_acceptance_cli(case)
            fixture.assert_canonical_evidence_remains_valid(case)
        finally:
            fixture.tearDown()
            fixture.doCleanups()


def _installed_repair_case(project: Path) -> None:
    """Exercise the installed complete candidate path with inert model data."""
    for workflow_validation in (False, True):
        fixture = PrReviewIntakeTest()
        fixture.setUp()
        try:
            case = fixture.repair_fixture(project, workflow_validation=workflow_validation)
            status, stdout, stderr, output, _calls = fixture.repair_call(case, "installed-validated")
            fixture.assertEqual(status, 0, stderr)
            report = json.loads(stdout)
            fixture.assertEqual(report["outcome"], "validated_candidate")
            fixture.assertTrue(report["candidate"]["validation_passed"])
            fixture.assertEqual([row["command"] for row in report["candidate"]["validation"]], case[4]["validation"])
            fixture.assertFalse(report["applied"])
            fixture.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])
            fixture.assertIn(b"+    return age >= 18\r", (output / "candidate.patch").read_bytes())
            status, stdout, _stderr, output, calls = fixture.repair_call(case, "installed-no-candidate", judgment="specification_decision")
            fixture.assertEqual((status, json.loads(stdout)["outcome"], calls), (0, "no_candidate", 1))
            fixture.assertFalse((output / "candidate.patch").exists())
        finally:
            fixture.tearDown()
    if project.resolve() == ROOT.resolve():
        raise AssertionError("installed acceptance fixture must target its disposable project")
    policy = project / "docs/agent/external-services.yaml"
    original_policy = policy.read_bytes()
    scripts = project / ".project-agent-workflow/scripts"
    staged: dict[str, bytes | None] = {}
    if not (scripts / "plan-execution-state.py").exists():
        # Stage D-5R round 7 (#136, Amendment 18): a fresh render of the
        # current template ships no plan-execution-state.py (the wrapper
        # retired from the template in B4), so the borrowed suite's
        # installed mode has no driver to load. Stage the era toolset
        # pins an era installed tree carried, for this case only, and
        # restore the render's own files afterwards (the Amendment 15
        # B1 staging pattern). Era projects already carry the wrapper
        # and are left untouched.
        era = ROOT / "tests/fixtures/execution-state-era"
        pins = {
            "plan-execution-state.py": era / "managed/plan-execution-state.py",
            "execution-state-core.py": era / "root-managed/execution-state-core.py",
            "parallel-plan-state.py": era / "managed/parallel-plan-state.py",
            "run-parallel-plans.py": era / "root-managed/run-parallel-plans.py",
            "complete-plan.sh": era / "managed/complete-plan.sh",
            "finalize-active-plan.sh": era / "managed/finalize-active-plan.sh",
            "restructure-plan.py": era / "scaffolding/restructure-plan.py",
            # Issue #125 PR-2: repair_validation.py retired from the
            # template, so a fresh render no longer ships it — but the
            # staged era core loads it as a published module from the
            # adoption commit (necessity_published_module's git show),
            # and the borrowed suite's fixture commits the staged files
            # before init. Stage the era pin like the other retired
            # files above; without it init fails with the path missing
            # from the fixture's adoption commit.
            "repair_validation.py": era / "scaffolding/repair_validation.py",
            # Stage D-5R round 12 (#136, Amendment 23): both staged era
            # transitions invoke lint-plan-docs.py unconditionally
            # (--check-manifest / --check-active-mapping /
            # --complete-transition), but the lint retired from the
            # template in B4 and the round 7 staging set omitted it —
            # CI run 49112256238 failed in accept_and_archive with the
            # file missing. The sibling branches install the same era
            # pin from ERA_MANAGED; the lint's own imports (planlib,
            # plan_validation_commands) survive in the current
            # template, so the pin is the only missing file.
            "lint-plan-docs.py": era / "managed/lint-plan-docs.py",
        }
        for name, pin in pins.items():
            target = scripts / name
            staged[name] = target.read_bytes() if target.exists() else None
            target.write_bytes(pin.read_bytes())
            os.chmod(target, pin.stat().st_mode & 0o7777)
    try:
        # Match the installed refresh fixture's explicit, restored grant for
        # its GET-only fake provider; never bypass the real local policy gate.
        policy.write_bytes((ROOT / "docs/agent/external-services.yaml").read_bytes())
        observed = subprocess.run([
            sys.executable, "-B", str(ROOT / "tests/validation_tools/execution_state_core.py"),
            "--installed-scripts", str(scripts),
            "NecessityExecutionTest.test_generated_pr_candidate_mapping_preserves_source_and_formal_history",
        ], cwd=project, capture_output=True, text=True, timeout=180)
        if observed.returncode:
            raise AssertionError(observed.stderr or observed.stdout)
    finally:
        policy.write_bytes(original_policy)
        for name, original in staged.items():
            target = scripts / name
            if original is None:
                target.unlink(missing_ok=True)
            else:
                target.write_bytes(original)


def _installed_repair_restart_case(project: Path) -> None:
    """Recover retained artifacts through the actual installed sealed CLI."""
    if project.resolve() == ROOT.resolve():
        raise AssertionError("restart fixture must target its disposable project")
    fixture = PrReviewIntakeTest()
    fixture.setUp()
    try:
        case = fixture.repair_fixture(project)
        first = fixture.repair_call(case, "installed-retained", operation_id="stable")
        fixture.assertEqual((first[0], first[4]), (0, 2), first[2])
        original = (first[3] / "report.json").read_bytes()
        operation_root = fixture.state.with_name(fixture.state.name + ".repair-operations")
        record = operation_root / (hashlib.sha256(b"stable").hexdigest() + ".json")
        progress = json.loads(record.read_bytes())
        progress.update(phase="candidate_validation", report_digest=None)
        record.write_text(json.dumps(progress))
        (operation_root / "active.json").unlink()
        recovered = subprocess.run(fixture.repair_operation_args(
            case, "reconcile", "--operation-id", "stable"),
            cwd=project, capture_output=True, text=True, timeout=60)
        fixture.assertEqual(recovered.returncode, 0, recovered.stderr)
        report = json.loads(recovered.stdout)
        fixture.assertEqual(report["outcome"], "validated_candidate")
        fixture.assertEqual(report["operation"]["phase"], "complete")
        fixture.assertFalse(report["operation"]["inference_started"])
        fixture.assertFalse(report["grants_authority"])
        fixture.assertFalse(report["applied"])
        fixture.assertEqual(json.loads((operation_root / "active.json").read_bytes()),
                            {"schema_version": 1, "operation_id": "stable"})
        unused = fixture.base / "must-not-be-replayed"
        repeated = subprocess.run(fixture.repair_operation_args(case, "run",
            "--operation-id", "stable", "--snapshot", str(fixture.input),
            "--output-dir", str(unused),
            "--native-executable", str(Path(sys.executable).resolve()),
            "--native-executable-digest", "sha256:" + "0" * 64,
            "--provider-configured", "--task-authorized"),
            cwd=project, capture_output=True, text=True, timeout=60)
        fixture.assertEqual(repeated.returncode, 0, repeated.stderr)
        fixture.assertFalse(json.loads(repeated.stdout)["operation"]["inference_started"])
        fixture.assertFalse(unused.exists())
        fixture.assertEqual((first[3] / "report.json").read_bytes(), original)
        fixture.assertEqual((case[2] / "src/calc.py").read_bytes(), case[5])
    finally:
        fixture.tearDown()
        fixture.doCleanups()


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
        initial = snapshot()
        initial["allowed_bots"] = ["review-bot[bot]"]
        if mode == "seed":
            # Seed a real schema1 artifact before an actual update, even when the
            # historical template predates this reader. Do not invent an old CLI.
            fixture.assertFalse(state.exists())
            fixture.decide(fixture.ingest(initial))
            saved = json.loads(state.read_bytes())
            fixture.assertEqual(saved["schema_version"], 1)
            fixture.assertNotIn("refresh_requests", saved)
            return
        if not state.exists():
            fixture.decide(fixture.ingest(initial, generated=True), generated=True)
        before, inode = state.read_bytes(), state.stat().st_ino
        report = fixture.run_cli("report", generated=True)
        fixture.assertEqual(report.returncode, 0, report.stderr)
        fixture.assertEqual(json.loads(report.stdout)["schema_version"], 1)
        fixture.assertEqual((state.read_bytes(), state.stat().st_ino), (before, inode))
        history = fixture.run_cli("report", "--history", generated=True)
        fixture.assertEqual(history.returncode, 0, history.stderr)
        initial_history = fixture.item(json.loads(history.stdout))["version_history"]
        fixture.assertEqual(initial_history[0]["version_number"], 1)
        fixture.assertIsNone(initial_history[0]["changes_from_previous"])
        fixture.assertIsNone(initial_history[0]["previous_revision_target_match"])
        fixture.assertEqual((state.read_bytes(), state.stat().st_ino), (before, inode))
        check = fixture.run_cli("report", "--expected-head", HEAD, "--required-check", "required", generated=True)
        fixture.assertEqual(check.returncode, 0, check.stderr)
        fixture.assertEqual(json.loads(check.stdout)["required_ci"]["outcome"], "success")
        pending_ci = fixture.run_cli("report", "--expected-head", HEAD, "--required-check", "required",
                                     "--required-status", "legacy", generated=True)
        fixture.assertEqual(pending_ci.returncode, 0, pending_ci.stderr)
        fixture.assertEqual(json.loads(pending_ci.stdout)["required_ci"]["outcome"], "not_successful")
        repeated = fixture.run_cli("report", "--expected-head", HEAD, "--required-check", "required",
                                   "--required-check", "required", generated=True)
        fixture.assertNotEqual(repeated.returncode, 0)
        fixture.assertEqual(repeated.stdout, "")
        fixture.assertEqual((state.read_bytes(), state.stat().st_ino), (before, inode))
        original = json.loads(before)
        ignored = review_event(author="operator")
        ignored["sender"]["login"] = "alice"
        result = fixture.event_request(ignored, "issue_comment", "ignored:self", generated=True)
        fixture.assertEqual(result.returncode, 0, result.stderr)
        fixture.assertEqual(json.loads(result.stdout)["reason"], "self_response")
        fixture.assertEqual((state.read_bytes(), state.stat().st_ino), (before, inode))
        ordinary = review_event()
        ordinary["issue"].pop("pull_request")
        result = fixture.event_request(ordinary, "issue_comment", "ignored:issue", generated=True)
        fixture.assertEqual(result.returncode, 0, result.stderr)
        fixture.assertEqual(json.loads(result.stdout)["report"]["schema_version"], 1)
        fixture.assertEqual((state.read_bytes(), state.stat().st_ino), (before, inode))
        event_ids = set()
        signed_event = review_event()
        signed = fixture.signed_request(signed_event, "signed:installed", generated=True)
        fixture.assertEqual(signed.returncode, 0, signed.stderr)
        fixture.assertEqual(json.loads(signed.stdout)["disposition"], "recorded")
        event_ids.add("signed:installed")
        signed_raw = (fixture.base / "signed-envelope.json").read_bytes()
        signed_key = b"isolated-synthetic-reception-key-00000001"
        signature = "sha256=" + hmac.new(signed_key, signed_raw, hashlib.sha256).hexdigest()
        saved = state.read_bytes(), state.stat().st_ino
        tampered = fixture.signed_request({}, "", raw=signed_raw + b"\n",
                                          signature=signature, generated=True)
        fixture.assertNotEqual(tampered.returncode, 0)
        fixture.assertEqual((state.read_bytes(), state.stat().st_ino), saved)
        replay = fixture.signed_request(signed_event, "signed:installed", generated=True)
        fixture.assertEqual(json.loads(replay.stdout)["disposition"], "replayed")
        fixture.assertEqual((state.read_bytes(), state.stat().st_ino), saved)
        for kind, action in (("issue_comment", "created"), ("pull_request_review", "submitted"),
                             ("pull_request_review_comment", "created"),
                             ("pull_request", "synchronize"), ("pull_request", "reopened")):
            identity = f"event:{kind}" + (f":{action}" if kind == "pull_request" else "")
            event_ids.add(identity)
            event = review_event(kind, action, author="review-bot[bot]" if kind == "pull_request_review" else "alice",
                                 author_type="Bot" if kind == "pull_request_review" else "User")
            result = fixture.event_request(event, kind, identity, generated=True)
            fixture.assertEqual(result.returncode, 0, result.stderr)
            fixture.assertEqual(json.loads(result.stdout)["disposition"], "recorded")
            saved = state.read_bytes(), state.stat().st_ino
            replay = fixture.event_request(event, kind, identity, generated=True)
            fixture.assertEqual(json.loads(replay.stdout)["disposition"], "replayed")
            fixture.assertEqual((state.read_bytes(), state.stat().st_ino), saved)
        fixture.request("B", generated=True)
        pending = fixture.request("A", generated=True)
        fixture.assertEqual(pending["pending_refresh_requests"], sorted({"A", "B"} | event_ids))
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
                                     "--provider-configured", "--task-authorized", "--allow-bot", "review-bot[bot]",
                                     generated=True, environment=environment)
            fixture.assertEqual(result.returncode, 0, result.stderr)
            current = json.loads(result.stdout)
            fixture.assertEqual(current["pending_refresh_requests"], [])
            fixture.assertEqual(set(current["refresh_requests"]), {"A", "B"} | event_ids)
            for record in current["refresh_requests"].values():
                fixture.assertEqual(record["status"], "served")
                fixture.assertEqual(record["served_observation"]["target_digest"], current["target_digest"])
            fixture.assertEqual(fixture.item(current)["decision"], fixture.item(pending)["decision"])
            before, inode = state.read_bytes(), state.stat().st_ino
            replay = fixture.event_request(review_event(), "issue_comment", "event:issue_comment", generated=True)
            fixture.assertEqual(json.loads(replay.stdout)["report"]["pending_refresh_requests"], [])
            fixture.assertEqual((state.read_bytes(), state.stat().st_ino), (before, inode))
            head_event = review_event("pull_request", "synchronize")
            requested = fixture.event_request(head_event, "pull_request", "head:2", generated=True)
            fixture.assertEqual(requested.returncode, 0, requested.stderr)
            fixture.assertEqual(json.loads(requested.stdout)["report"]["pull_request"]["head_sha"], HEAD)
            latest = snapshot()
            latest["pull_request"]["head"]["sha"] = "e" * 40
            latest["ci"].update(head_sha="e" * 40, checks=[], statuses=[])
            collected = fixture.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                        "--provider-configured", "--task-authorized", "--allow-bot", "review-bot[bot]",
                                        generated=True, environment=fixture.fake_github(latest))
            fixture.assertEqual(collected.returncode, 0, collected.stderr)
            changed = json.loads(collected.stdout)
            fixture.assertEqual(changed["refresh_requests"]["head:2"]["served_observation"]["head_sha"], "e" * 40)
            fixture.assertEqual({key: changed["refresh_requests"][key] for key in current["refresh_requests"]},
                                current["refresh_requests"])
            fixture.assertEqual(fixture.item(changed)["status"], "unclassified")
            versions = json.loads(state.read_bytes())["items"]["review_comment:7"]["versions"]
            fixture.assertEqual(versions[0]["decisions"][-1], fixture.item(pending)["decision"])
            fixture.assertEqual(versions[-1]["decisions"], [])
            before = state.read_bytes(), state.stat().st_ino
            history = fixture.run_cli("report", "--history", generated=True)
            fixture.assertEqual(history.returncode, 0, history.stderr)
            history_report = json.loads(history.stdout)
            retained = fixture.item(history_report)["version_history"]
            fixture.assertEqual(retained[-1]["changes_from_previous"], ["head_sha", "target_digest"])
            fixture.assertIsNone(retained[-1]["previous_revision_target_match"])
            fixture.assertEqual(retained[0]["decisions"][-1], fixture.item(pending)["decision"])
            fixture.assertIsNone(fixture.item(history_report)["decision"])
            fixture.assertEqual(history_report["pending_refresh_requests"], [])
            fixture.assertFalse(history_report["grants_authority"])
            fixture.assertEqual((state.read_bytes(), state.stat().st_ino), before)
            stale_ci = fixture.run_cli("report", "--expected-head", HEAD, "--required-check", "required",
                                       generated=True)
            fixture.assertNotEqual(stale_ci.returncode, 0)
            fixture.assertEqual(stale_ci.stdout, "")
            missing_ci = fixture.run_cli("report", "--expected-head", "e" * 40, "--required-check", "required",
                                         generated=True)
            fixture.assertEqual(missing_ci.returncode, 0, missing_ci.stderr)
            ci = json.loads(missing_ci.stdout)["required_ci"]
            fixture.assertEqual((ci["outcome"], ci["requirements"][0]["outcome"]), ("not_successful", "missing"))
            fixture.assertEqual((state.read_bytes(), state.stat().st_ino), before)
            before = state.read_bytes(), state.stat().st_ino
            replay = fixture.event_request(head_event, "pull_request", "head:2", generated=True)
            fixture.assertEqual(json.loads(replay.stdout)["disposition"], "replayed")
            fixture.assertEqual((state.read_bytes(), state.stat().st_ino), before)
            latest["pull_request"]["state"] = "closed"
            closed = fixture.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                     "--provider-configured", "--task-authorized", "--allow-bot", "review-bot[bot]",
                                     generated=True, environment=fixture.fake_github(latest))
            fixture.assertEqual(closed.returncode, 0, closed.stderr)
            fixture.assertEqual(fixture.item(json.loads(closed.stdout))["status"], "inactive_pr")
            reopened = fixture.event_request(review_event("pull_request", "reopened"), "pull_request", "reopen:3",
                                              generated=True)
            fixture.assertEqual(reopened.returncode, 0, reopened.stderr)
            fixture.assertEqual(json.loads(reopened.stdout)["report"]["pull_request"]["state"], "closed")
            closed = fixture.run_cli("collect", "--repository", "example/project", "--pr", "7",
                                     "--provider-configured", "--task-authorized", "--allow-bot", "review-bot[bot]",
                                     generated=True, environment=fixture.fake_github(latest))
            fixture.assertEqual(closed.returncode, 0, closed.stderr)
            inactive = json.loads(closed.stdout)
            fixture.assertEqual(inactive["refresh_requests"]["reopen:3"]["status"], "served")
            fixture.assertEqual(fixture.item(inactive)["status"], "inactive_pr")
            before = state.read_bytes(), state.stat().st_ino
            closed_ci = fixture.run_cli("report", "--expected-head", "e" * 40, "--required-check", "required",
                                        generated=True)
            fixture.assertEqual(closed_ci.returncode, 0, closed_ci.stderr)
            fixture.assertEqual(json.loads(closed_ci.stdout)["required_ci"]["outcome"], "inactive_pr")
            fixture.assertEqual((state.read_bytes(), state.stat().st_ino), before)
            before = state.read_bytes()
            fixture.assertNotEqual(fixture.run_cli("classify", *fixture.decision_args(inactive),
                                                  generated=True).returncode, 0)
            fixture.assertEqual(state.read_bytes(), before)
            edited = review_event(action="edited")
            edited["comment"]["body"] = "An edited occurrence requires another caller ID."
            result = fixture.event_request(edited, "issue_comment", "event:edit", generated=True)
            fixture.assertEqual(result.returncode, 0, result.stderr)
            for section, field, foreign_url in (
                    ("comment", "html_url", "https://github.com/another/project/pull/7#issuecomment-91"),
                    ("repository", "url", "https://api.github.com/repos/another/project"),
                    ("repository", "html_url", "https://github.com/another/project"),
                    ("issue", "repository_url", "https://api.github.com/repos/another/project")):
                invalid = review_event()
                invalid[section][field] = foreign_url
                before = state.read_bytes()
                refused = fixture.event_request(invalid, "issue_comment", "bad-url", generated=True)
                fixture.assertNotEqual(refused.returncode, 0)
                fixture.assertEqual(state.read_bytes(), before)
            for action in ("created", "deleted"):
                for name, repo_id in (("another/project", 13), ("example/project", 23)):
                    invalid = review_event(action=action, name=name, repo_id=repo_id)
                    invalid["issue"].pop("pull_request")
                    before = state.read_bytes(), state.stat().st_ino
                    refused = fixture.event_request(invalid, "issue_comment", "mixed-ordinary", generated=True)
                    fixture.assertNotEqual(refused.returncode, 0)
                    fixture.assertEqual((state.read_bytes(), state.stat().st_ino), before)
            for side in ("head", "base"):
                for field in ("url", "html_url"):
                    invalid = review_event("pull_request_review_comment")
                    invalid["pull_request"][side]["repo"][field] = "https://api.github.com/repos/another/project"
                    before = state.read_bytes(), state.stat().st_ino
                    refused = fixture.event_request(invalid, "pull_request_review_comment", "bad-revision-url",
                                                    generated=True)
                    fixture.assertNotEqual(refused.returncode, 0)
                    fixture.assertEqual((state.read_bytes(), state.stat().st_ino), before)
            for kind, action in (("pull_request_review", "submitted"), ("pull_request_review_comment", "created"),
                                 ("pull_request", "synchronize"), ("pull_request", "reopened")):
                for number, pr_id, expected in ((7, 17, "refused"), (8, 17, "refused"), (7, 27, "ignored")):
                    event = review_event(kind, action, name="another/project", repo_id=23, number=number, pr_id=pr_id)
                    before = state.read_bytes(), state.stat().st_ino
                    result = fixture.event_request(event, kind, "foreign-namespace", generated=True)
                    if expected == "refused":
                        fixture.assertNotEqual(result.returncode, 0)
                        fixture.assertEqual(result.stdout, "")
                    else:
                        fixture.assertEqual(result.returncode, 0, result.stderr)
                        fixture.assertEqual(json.loads(result.stdout)["disposition"], "ignored")
                    fixture.assertEqual((state.read_bytes(), state.stat().st_ino), before)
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
            fixture.assertEqual(retained["pending_refresh_requests"], ["C", "event:edit"])
            fixture.assertTrue(retained["advisory_only"])
            fixture.assertFalse(retained["grants_authority"])
            app_value = snapshot()
            app_value["ci"]["checks"][0]["app"] = {"id": 15368}
            app_value["ci"]["checks"].append({"id": 95, "name": "required", "head_sha": HEAD,
                                              "status": "completed", "conclusion": "failure", "app": {"id": 99}})
            for unknown, expected in ((False, "success"), (True, "unknown")):
                if unknown:
                    app_value["ci"]["checks"].append({"id": 96, "name": "required", "head_sha": HEAD,
                                                      "status": "completed", "conclusion": "success"})
                fixture.ingest(app_value, generated=True)
                before = state.read_bytes(), state.stat().st_ino
                scoped_ci = fixture.run_cli("report", "--expected-head", HEAD,
                                            "--required-check-app", "15368:required", generated=True)
                fixture.assertEqual(scoped_ci.returncode, 0, scoped_ci.stderr)
                scoped = json.loads(scoped_ci.stdout)
                fixture.assertEqual(scoped["required_ci"]["requirements"][0]["outcome"], expected)
                fixture.assertEqual(scoped["required_ci"]["requirements"][0]["app_id"], 15368)
                fixture.assertEqual(scoped["pending_refresh_requests"], ["C", "event:edit"])
                fixture.assertFalse(scoped["grants_authority"])
                fixture.assertEqual((state.read_bytes(), state.stat().st_ino), before)
            original = json.loads(state.read_bytes())
            flags = ("--collect-pending", "--provider-configured", "--task-authorized")
            failure = fixture.signed_request(review_event(), "connected:installed", *flags, generated=True,
                                              environment=fixture.fake_github(app_value, "failure"))
            fixture.assertEqual((failure.returncode, failure.stdout), (1, ""))
            failed = json.loads(state.read_bytes())
            fixture.assertEqual(failed["items"], original["items"])
            fixture.assertEqual(failed["target_digest"], original["target_digest"])
            fixture.assertEqual(failed["refresh_requests"]["connected:installed"],
                                {"status": "pending", "served_observation": None})
            recovered = fixture.signed_request(review_event(), "connected:installed", *flags, generated=True,
                                                environment=fixture.fake_github(app_value))
            fixture.assertEqual(recovered.returncode, 0, recovered.stderr)
            received = json.loads(recovered.stdout)
            fixture.assertEqual(received["disposition"], "replayed")
            fixture.assertEqual(received["report"]["pending_refresh_requests"], [])
            fixture.assertEqual(received["report"]["refresh_requests"]["connected:installed"]["status"], "served")
            saved = state.read_bytes(), state.stat().st_ino
            environment = fixture.fake_github(app_value)
            contact = fixture.base / "installed-provider-contact"
            environment["INTAKE_CONTACT"] = str(contact)
            for event, identity, disposition in (
                    (review_event(), "connected:installed", "replayed"),
                    (review_event(author="operator"), "ignored:connected", "ignored")):
                repeated = fixture.signed_request(event, identity, *flags, generated=True, environment=environment)
                fixture.assertEqual(repeated.returncode, 0, repeated.stderr)
                fixture.assertEqual(json.loads(repeated.stdout)["disposition"], disposition)
                fixture.assertEqual((state.read_bytes(), state.stat().st_ino), saved)
                fixture.assertFalse(contact.exists())
            for identity in ("batch:A", "batch:B"):
                fixture.request(identity, generated=True)
            before = state.read_bytes(), state.stat().st_ino
            authorized = ("--provider-configured", "--task-authorized")
            failed = fixture.pending_collection(*authorized, generated=True,
                                                 environment=fixture.fake_github(app_value, "failure"))
            fixture.assertEqual((failed.returncode, failed.stdout), (1, ""))
            fixture.assertEqual((state.read_bytes(), state.stat().st_ino), before)
            count_before = int((fixture.base / "count").read_text())
            collected = fixture.pending_collection(*authorized, "--wait-seconds", "0.01", generated=True,
                                                    environment=fixture.fake_github(app_value))
            fixture.assertEqual(collected.returncode, 0, collected.stderr)
            grouped = json.loads(collected.stdout)
            fixture.assertEqual(grouped["pending_refresh_requests"], [])
            for identity in ("batch:A", "batch:B"):
                fixture.assertEqual(grouped["refresh_requests"][identity]["status"], "served")
            fixture.assertEqual(int((fixture.base / "count").read_text()), count_before + 2)
            fixture.assertEqual(json.loads(state.read_bytes())["allowed_bots"], json.loads(before[0])["allowed_bots"])
            saved = state.read_bytes(), state.stat().st_ino
            empty = fixture.pending_collection(generated=True, environment=environment)
            fixture.assertEqual(empty.returncode, 0, empty.stderr)
            fixture.assertEqual(json.loads(empty.stdout)["pending_refresh_requests"], [])
            fixture.assertEqual((state.read_bytes(), state.stat().st_ino), saved)
            fixture.assertFalse(contact.exists())
        finally:
            policy.write_bytes(original_policy)
