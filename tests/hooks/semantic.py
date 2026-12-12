"""Semantic-guard advisory Hook tests."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from .support import SEMANTIC_GUARD, run_hook


class SemanticGuardAdvisoryTest(unittest.TestCase):
    def test_allows_repository_without_contracts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, stdout=subprocess.DEVNULL, check=True)
            output = run_hook(SEMANTIC_GUARD, {"hook_event_name": "Stop"}, cwd=repo)
        self.assertEqual(output, {})

    def test_reports_active_contract_without_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, stdout=subprocess.DEVNULL, check=True)
            contract = repo / ".agent-artifacts/referent-contracts/sample/contract.json"
            contract.parent.mkdir(parents=True)
            contract.write_text(
                json.dumps({"active": True, "state": "referents_sealed", "mode": "advisory"}) + "\n",
                encoding="utf-8",
            )
            output = run_hook(SEMANTIC_GUARD, {"hook_event_name": "PostCompact"}, cwd=repo)
        self.assertTrue(output["continue"])
        self.assertIn("referents_sealed", output["systemMessage"])
        self.assertIn("scripts/referent-contract.py check", output["systemMessage"])

    def test_ignores_closed_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, stdout=subprocess.DEVNULL, check=True)
            contract = repo / ".agent-artifacts/referent-contracts/sample/contract.json"
            contract.parent.mkdir(parents=True)
            contract.write_text(
                json.dumps({"active": False, "state": "closed_advisory", "mode": "advisory"}) + "\n",
                encoding="utf-8",
            )
            output = run_hook(SEMANTIC_GUARD, {"hook_event_name": "Stop"}, cwd=repo)
        self.assertEqual(output, {})

    def test_installed_checker_reports_actionable_diagnostics_without_writing(self) -> None:
        from .support import ROOT
        for install in ("scripts", ".project-agent-workflow/scripts"):
            with self.subTest(install=install), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
                checker = repo / install / "referent-contract.py"
                checker.parent.mkdir(parents=True)
                checker.write_bytes((ROOT / "scripts/referent-contract.py").read_bytes())
                contract = repo / ".agent-artifacts/referent-contracts/sample/contract.json"
                subprocess.run([
                    "python3", str(checker), "init", str(contract), "--slug", "sample",
                    "--source", "source.md", "--target", "missing.md",
                    "--task-kind", "naming", "--mode", "required",
                ], cwd=repo, check=True, stdout=subprocess.DEVNULL)
                before = contract.read_bytes()
                output = run_hook(SEMANTIC_GUARD, {"hook_event_name": "Stop"}, cwd=repo)
                self.assertTrue(output["continue"])
                self.assertIn("Target missing", output["systemMessage"])
                self.assertIn("relocate-target", output["systemMessage"])
                self.assertIn(str(checker), output["systemMessage"])
                self.assertEqual(contract.read_bytes(), before)

    def test_resume_restores_current_findings_and_requirements_without_conversation(self):
        import importlib.util
        from .support import ROOT
        spec = importlib.util.spec_from_file_location("hook_execution_fixture", ROOT / "tests/validation_tools/execution_state_core.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for generated in (False, True):
            with self.subTest(generated=generated):
                context = module.NecessityExecutionTest()
                context.setUp()
                try:
                    context.ready(generated=generated)
                    context.review(["Medium"])
                    before = {path.relative_to(context.base): path.read_bytes()
                              for path in context.base.rglob("*") if path.is_file()}
                    for event in ({"hook_event_name": "SessionStart", "source": "resume"},
                                  {"hook_event_name": "PostCompact"}):
                        output = run_hook(SEMANTIC_GUARD, event, cwd=context.repo)
                        self.assertTrue(output["continue"])
                        message = output["systemMessage"]
                        self.assertIn('"acceptance": ["Test acceptance."]', message)
                        self.assertIn('"finding_severities": ["Medium"]', message)
                        self.assertIn('"formal_reviews": 1', message)
                        self.assertIn('"corrections_started": 0', message)
                        self.assertIn('"authority": "advisory_only"', message)
                        self.assertIn('"unknown_historical_consumption": true', message)
                    after = {path.relative_to(context.base): path.read_bytes()
                             for path in context.base.rglob("*") if path.is_file()}
                    self.assertEqual(after, before)
                    context.policy_file.unlink()
                    held = run_hook(SEMANTIC_GUARD, {"hook_event_name": "SessionStart"}, cwd=context.repo)
                    self.assertTrue(held["continue"])
                    self.assertIn("grants no authority", held["systemMessage"])
                finally:
                    context.tearDown()

    def test_missing_controller_and_contradictory_plan_remain_nonblocking_holds(self):
        import importlib.util
        from .support import ROOT
        spec = importlib.util.spec_from_file_location("hook_pending_fixture", ROOT / "tests/validation_tools/execution_state_core.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        context = module.NecessityExecutionTest()
        context.setUp()
        try:
            context.setup_policy(adopted=False)
            contract = context.repo / ".agent-artifacts/referent-contracts/retained/contract.json"
            contract.parent.mkdir(parents=True)
            contract.write_text(json.dumps({"active": True, "state": "referents_sealed", "mode": "advisory"}))
            output = run_hook(SEMANTIC_GUARD, {"hook_event_name": "SessionStart"}, cwd=context.repo)
            self.assertIn('"controller_adoption": "pending"', output["systemMessage"])
            self.assertIn("referents_sealed", output["systemMessage"])
            context.f.plan.write_text(context.f.plan.read_text().replace("status: in_progress", "status: deferred"))
            held = run_hook(SEMANTIC_GUARD, {"hook_event_name": "SessionStart"}, cwd=context.repo)
            self.assertTrue(held["continue"])
            self.assertIn("grants no authority", held["systemMessage"])
            (context.repo / "scripts/execution-state-core.py").unlink()
            missing = run_hook(SEMANTIC_GUARD, {"hook_event_name": "Stop"}, cwd=context.repo)
            self.assertTrue(missing["continue"])
            self.assertIn("controller is missing", missing["systemMessage"])
            self.assertIn("referents_sealed", missing["systemMessage"])
        finally:
            context.tearDown()

    def test_large_validation_capture_cannot_hide_current_hold_or_findings(self):
        import importlib.util
        from .support import ROOT
        spec = importlib.util.spec_from_file_location("hook_large_capture_fixture", ROOT / "tests/validation_tools/execution_state_core.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        context = module.NecessityExecutionTest()
        context.setUp()
        try:
            rows = [f"{number:02d}" + "x" * 290 for number in range(32)]
            commands = [f"python3 -c 'from pathlib import Path; assert Path(\"allowed.txt\").read_text().splitlines()[{number}] == \"{row}\"'"
                        for number, row in enumerate(rows)]
            context.setup_policy(validation=commands)
            context.initialize()
            (context.repo / "allowed.txt").write_text("\n".join(rows) + "\n")
            context.route()
            context.review()
            context.record("focused_validation", context.capture("focused_validation"))
            context.record("authoritative_validation", context.capture("authoritative_validation"))
            context.review(["Medium"])
            context.reserve_review()
            reserved = context.snapshot()["current_work"]["open_review"]
            context.record("review_failed", {"reservation_digest": reserved["event_digest"], "reason": "capacity",
                "evidence_digest": module.digest("offline retained capacity observation")})
            before = {path.relative_to(context.base): path.read_bytes()
                      for path in context.base.rglob("*") if path.is_file()}
            output = run_hook(SEMANTIC_GUARD, {"hook_event_name": "PostCompact"}, cwd=context.repo)
            self.assertTrue(output["continue"])
            summary = json.loads(output["systemMessage"].splitlines()[1])
            self.assertEqual(summary["current_work"]["hold"]["evidence"]["reason"], "capacity")
            self.assertEqual(summary["current_work"]["review"]["finding_severities"], ["Medium"])
            self.assertEqual(summary["observed_consumption"]["formal_reviews"], 2)
            transcript = context.repo / summary["review_evidence"]["transcript"]
            messages = [json.loads(line) for line in transcript.read_text().splitlines()]
            final = next(item for item in reversed(messages) if item.get("role") == "assistant")
            self.assertIn("Medium", str(final["content"]))
            self.assertNotEqual(context.gate("execution").returncode, 0)
            after = {path.relative_to(context.base): path.read_bytes()
                     for path in context.base.rglob("*") if path.is_file()}
            self.assertEqual(after, before)
        finally:
            context.tearDown()

    def test_resume_restores_published_pending_task_after_accepted_handoff(self):
        import importlib.util
        from .support import ROOT
        spec = importlib.util.spec_from_file_location("hook_handoff_fixture", ROOT / "tests/validation_tools/execution_state_core.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        context = module.NecessityExecutionTest()
        context.setUp()
        try:
            context.test_accepted_handoff_restores_published_pending_requirements_without_new_authority()
            before = context.state.read_bytes()
            output = run_hook(SEMANTIC_GUARD, {"hook_event_name": "SessionStart", "source": "resume"}, cwd=context.repo)
            self.assertTrue(output["continue"])
            lines = output["systemMessage"].splitlines()
            summary, details = json.loads(lines[1]), json.loads(lines[2])
            self.assertEqual(summary["plan"], "docs/plan/active/002-child.md")
            self.assertEqual(summary["observed_consumption"]["formal_reviews"], 1)
            self.assertEqual(details["acceptance"], ["Test child acceptance."])
            self.assertEqual(details["remaining_tasks"], ["complete child requirement"])
            self.assertEqual(context.state.read_bytes(), before)
        finally:
            context.tearDown()

    def test_blocked_restore_finishes_before_outer_deadline_and_preserves_referent(self):
        import fcntl
        import importlib.util
        import subprocess
        import sys
        from .support import ROOT
        spec = importlib.util.spec_from_file_location("hook_timeout_fixture", ROOT / "tests/validation_tools/execution_state_core.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        context = module.NecessityExecutionTest()
        context.setUp()
        try:
            context.ready()
            contract = context.repo / ".agent-artifacts/referent-contracts/timeout/contract.json"
            contract.parent.mkdir(parents=True)
            contract.write_text(json.dumps({"active": True, "state": "unresolved", "mode": "implementation"}))
            with context.state.with_name(context.state.name + ".lock").open("rb") as lock:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
                result = subprocess.run([sys.executable, str(SEMANTIC_GUARD)],
                    cwd=context.repo, input=json.dumps({"hook_event_name": "SessionStart", "source": "resume"}),
                    text=True, capture_output=True, timeout=20, check=True)
            output = json.loads(result.stdout)
            self.assertTrue(output["continue"])
            self.assertIn(".agent-artifacts/referent-contracts/timeout/contract.json", output["systemMessage"])
            self.assertIn("current-work", output["systemMessage"])
        finally:
            context.tearDown()

    def test_allows_when_stop_hook_already_active(self) -> None:
        output = run_hook(SEMANTIC_GUARD, {"stop_hook_active": True})
        self.assertEqual(output, {})



if __name__ == "__main__":
    unittest.main()
