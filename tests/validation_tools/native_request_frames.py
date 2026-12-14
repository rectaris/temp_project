"""Plan439's offline N/J/P/H/D/E/S corpus, never native/OS proof.

The 42 prospective cases from COUNTEREXAMPLES.json are frozen below as test
literals. Every layout runs the same corpus. Timeout/exit1/badJSON and closure
are synthetic observations; successful matching grants no operation authority.
"""
from __future__ import annotations

import ast
import builtins
import copy
from dataclasses import fields, replace
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from .support import ROOT, load_module


MODULE_PATHS = ("scripts/project_workflow/native_request_frames.py",
                "template/.project-agent-workflow/scripts/native_request_frames.py")
# Freeze the existing aggregate classes: adding this domain removes none.
# Classes retired by a recorded stage decision leave the list with their
# aggregate import: the question-set and feature-scoring classes in D-5R B1,
# and PlanOverviewTest in D-5R B4 (DESIGN-stageD5-revised.md, Amendment 4
# addendum 4).
EXISTING_CLASSES = (
    "ValidateChangesTest", "RootExternalServicePolicyTest",
    "GeneratedCiTest", "LegacyExternalServiceMigrationTest", "SecurityStaticCheckTest",
    "PlanValidationCommandsTest", "ParentAuthorityTest", "MemberSnapshotsTest",
    "PythonLintTest", "PlanAuthoringInRepositoryTest",
    "PlanAuthoringTest", "ReleaseRunbookExampleTest", "ReleaseSkillDetectionTest", "ReleaseSkillStructureTest",
    "SelectorAgreementTest", "SmokeCopySelectionTest", "SmokeSourceTest", "ManagedPlanWorktreesTest",
    "ParentDirectMemberHandoffTest", "PlanIdentifierReservationTest", "TaskPublicationTest", "TaskWorktreeGuardTest",
)
CASES = (
    "N01", "N02", "N03", "N04", "J01", "J02", "J03", "J04", "J05", "J06",
    "P01", "P02", "P03", "P04", "H01", "H02", "H03", "H04", "H05", "H06",
    "H07", "H08", "H09", "H10", "D01", "D02", "D03", "D04", "D05", "D06",
    "E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08", "S01", "S02", "S03", "S04",
)


def wire(value):
    return (json.dumps(value, ensure_ascii=True, separators=(",", ":")) + "\n").encode()


def payload(operation="op-0", nonce="1" * 32):
    return json.dumps({"version": 1, "nonce": nonce, "operationId": operation,
                       "request": {"unknownOperation": "観測のみ", "target": "/opaque"}},
                      ensure_ascii=False, separators=(",", ":"))


def fixture(m, count=1, *, colon=False):
    hooks = tuple(m.FixedHook(f"/fixture/fixed:hook-{i}.py", "system", i, "turn",
                              f"pre-tool-use:{i}:/fixture/fixed:hook-{i}.py") for i in range(2))
    operations = tuple(m.Operation(f"op-{i}", str(i + 1) * 32) for i in range(count))
    ctx = m.Context("gen-1", "process-1", "connection-1", "root-1", "root-1", "turn-1",
                    "fixture_tool", hooks, operations)
    starts, completes, requests = [], [], []
    for i, operation in enumerate(operations):
        text = payload(operation.operation_id, operation.nonce)
        call = f"call:{i}:tail" if colon else f"call-{i}"
        receipt = {"version": 1, "sessionId": ctx.session_id, "turnId": ctx.turn_id,
                   "toolUseId": call, "toolName": ctx.tool, "nonce": operation.nonce,
                   "operationId": operation.operation_id,
                   "finalInputDigest": "sha256:" + hashlib.sha256(text.encode()).hexdigest(),
                   "verdict": "allow", "rewrote": False}
        for hook in hooks:
            run = {"id": hook.run_prefix + ":" + call, "eventName": "preToolUse", "handlerType": "command",
                   "executionMode": "sync", "scope": hook.scope, "sourcePath": hook.source_path,
                   "source": hook.source, "displayOrder": hook.display_order, "status": "running",
                   "statusMessage": None, "startedAt": 100, "completedAt": None, "durationMs": None, "entries": []}
            base = {"threadId": ctx.thread_id, "turnId": ctx.turn_id, "run": run}
            starts.append({"method": "hook/started", "params": copy.deepcopy(base)})
            run.update(status="completed", completedAt=101, durationMs=1,
                       entries=[{"kind": "warning", "text": json.dumps(receipt)}])
            completes.append({"method": "hook/completed", "params": copy.deepcopy(base)})
        requests.append({"id": 7 if i == 0 else "7", "method": "item/tool/call",
                         "params": {"threadId": ctx.thread_id, "turnId": ctx.turn_id,
                                    "callId": call, "namespace": None, "tool": ctx.tool, "arguments": text}})
    # Interleave operations and reverse independent hook completion order.
    return ctx, starts + list(reversed(completes)) + requests


def closure(ctx, frames):
    return {"generation": ctx.generation, "threadId": ctx.thread_id, "turnId": ctx.turn_id,
            "receptionStopped": True, "producerQuiescent": True, "transportEof": True,
            "queuesDrained": True, "lastSourceIndex": len(frames) - 1,
            "streamSha256": "sha256:" + hashlib.sha256(b"".join(frames)).hexdigest()}


def run(m, ctx, objects, *, limits=None, elapsed=None, end_change=None):
    state = m.new_state(ctx) if limits is None else m.new_state(ctx, limits)
    frames = [v if type(v) is bytes else wire(v) for v in objects]
    for i, frame in enumerate(frames):
        m.observe(state, i, i if elapsed is None else elapsed, frame)
    end = closure(ctx, frames)
    if end_change:
        end_change(end)
    return m.finish(state, end)


class NativeRequestFramesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules = [load_module(ROOT / path, f"native_frames_{i}") for i, path in enumerate(MODULE_PATHS)]

    def both(self, case):
        for path, module in zip(MODULE_PATHS, self.modules):
            with self.subTest(layout=path, case=case):
                yield module

    def test_normal_and_advisory_cases(self):
        for case, count in (("N01", 1), ("N02", 2), ("N03", 1), ("D03", 2), ("E06", 1), ("S02", 2)):
            reports = []
            for m in self.both(case):
                ctx, objects = fixture(m, count, colon=True)
                report = run(m, ctx, objects)
                self.assertEqual(report.status, "matching_observations")
                self.assertEqual(len(report.operations), count)
                self.assertEqual(report.frame_count, count * 5)
                self.assertEqual([o.verdict for o in report.operations], ["allow"] * count)
                if count == 2:
                    self.assertEqual([o.rpc_id for o in report.operations], [("integer", 7), ("string", "7")])
                names = {f.name for f in fields(report)}
                self.assertFalse(names & {"allow_write", "permission", "candidate", "capability", "command", "executor"})
                with self.assertRaises(Exception):
                    report.status = "allow_write"
                reports.append((report.status, tuple((o.operation_id, o.input_digest, o.run_ids) for o in report.operations), report.stream_digest))
            self.assertEqual(*reports)
        for m in self.both("N04"):
            ctx, objects = fixture(m)
            request = objects[-1]
            escaped = wire(request)
            unicode_wire = (json.dumps(request, ensure_ascii=False) + "\n").encode()
            a = m.decode_frame(escaped)
            b = m.decode_frame(unicode_wire)
            self.assertEqual(a, b)
        for m in self.both("P03"):
            a = m.parse_payload(payload())
            b = m.parse_payload(payload().replace(':', ': ', 1))
            self.assertEqual(a.request, b.request)
            self.assertNotEqual(a.input_digest, b.input_digest)
            composed = payload().replace("観測のみ", "é")
            decomposed = payload().replace("観測のみ", "e\u0301")
            self.assertNotEqual(m.parse_payload(composed).input_digest, m.parse_payload(decomposed).input_digest)
        for m in self.both("P04"):
            result = m.parse_payload(payload())
            self.assertEqual(result.request.items[1], ("target", "/opaque"))
            self.assertFalse(hasattr(result, "permission"))

    def test_reviewed_envelope_and_operation_identifier_regressions(self):
        """Review1 Medium/Low: decode rejection and printable operation IDs."""
        for m in self.modules:
            # Direct calls are essential: later observe rejection alone does
            # not satisfy CC1's before-returning-any-observation requirement.
            for raw in (b'{"method":"item/tool/call","params":{}}\n',
                        b'{"method":"item/tool/call","params":{"arguments":false}}\n'):
                with self.assertRaisesRegex(m.Reject, "correlation_envelope"):
                    m.decode_frame(raw)
            ctx, objects = fixture(m)
            notification = copy.deepcopy(objects[-1]); notification.pop("id")
            with self.assertRaisesRegex(m.Reject, "correlation_envelope"):
                m.decode_frame(wire(notification))
            for hook in objects[:-1]:
                wrong_kind = copy.deepcopy(hook); wrong_kind["id"] = 42
                with self.assertRaisesRegex(m.Reject, "correlation_envelope"):
                    m.decode_frame(wire(wrong_kind))
            # Preserve acceptance of a genuine request and hook notification.
            self.assertEqual(m.decode_frame(wire(objects[-1])).kind, "request")
            self.assertEqual(m.decode_frame(wire(objects[0])).kind, "notification")
            for operation_id in ("op with space", " op with space ", " ", " " * 128, "~" * 128):
                text = payload(operation_id)
                parsed = m.parse_payload(text)
                self.assertEqual(parsed.operation_id, operation_id)
                self.assertEqual(parsed.input_digest, "sha256:" + hashlib.sha256(text.encode()).hexdigest())
                # Exercise the SAME grammar through context, every receipt,
                # direct frame decode, dynamic matching and final report.
                spaced_context = replace(ctx, operations=(m.Operation(operation_id, "1" * 32),))
                spaced_objects = copy.deepcopy(objects)
                for item in spaced_objects:
                    if item["method"] == "item/tool/call":
                        item["params"]["arguments"] = text
                    elif item["method"] == "hook/completed":
                        entry = item["params"]["run"]["entries"][0]
                        receipt = json.loads(entry["text"])
                        receipt["operationId"] = operation_id
                        receipt["finalInputDigest"] = parsed.input_digest
                        entry["text"] = json.dumps(receipt)
                report = run(m, spaced_context, spaced_objects)
                self.assertEqual(report.operations[0].operation_id, operation_id)
                self.assertEqual(report.operations[0].input_digest, parsed.input_digest)
                self.assertEqual(report.status, "matching_observations")
            for invalid in ("", " " * 129, "op\tspace", "op\nspace", "op\x1f", "op\x7f", "界"):
                with self.assertRaises(m.Reject):
                    m.parse_payload(payload(invalid))
            with self.assertRaises(m.Reject):
                m.new_state(replace(ctx, session_id="root with space", thread_id="root with space"))

    def test_json_and_payload_counterexamples(self):
        for m in self.both("J01"):
            for data in (b'{"id":1,"id":2,"result":{}}\n', b'{"id":1,"\\u0069d":2,"result":{}}\n'):
                with self.assertRaisesRegex(m.Reject, "duplicate_key"):
                    m.decode_frame(data)
        for m in self.both("J02"):
            for data in (b'{"method":"x","params":{"a":1,"a":2}}\n',
                         b'{"method":"x","params":{"run":{"a":1,"\\u0061":2}}}\n'):
                with self.assertRaises(m.Reject):
                    m.decode_frame(data)
            for text in (payload().replace('"request":{', '"request":{"a":1,"a":2,'),
                         payload().replace('"request":{', '"request":{"nested":{"k":1,"k":2},')):
                with self.assertRaisesRegex(m.Reject, "duplicate_key"):
                    m.parse_payload(text)
        for m in self.both("J03"):
            for data in (b'{\n', b'{} {}\n', b'\xef\xbb\xbf{}\n', b'{"method":"x","params":{"k":"\xff"}}\n',
                         b'{"method":"x","params":{"k":"\\ud800"}}\n'):
                with self.assertRaises(m.Reject):
                    m.decode_frame(data)
            with self.assertRaises(m.Reject):
                m.parse_payload(payload().replace("観測のみ", "\ud800"))
        for m in self.both("J04"):
            for number in ("NaN", "Infinity", "-Infinity", "1.0", "1e2", "9007199254740992", "-9007199254740992", "9" * 10000):
                with self.assertRaises(m.Reject):
                    m.decode_frame(('{"method":"x","params":{"n":' + number + '}}\n').encode())
            for identity in (True, None, [], {}):
                with self.assertRaises(m.Reject):
                    m.decode_frame(wire({"id": identity, "result": {}}))
        for m in self.both("J05"):
            limits = m.Limits()
            with self.assertRaises(m.Reject):
                m.decode_frame(b" " * limits.line_bytes + b"\n")
            for text in (payload() + " " * limits.payload_utf8_bytes,
                         '{"x":' + '[' * 33 + '0' + ']' * 33 + '}',
                         '{"x":[' + ','.join('0' for _ in range(16385)) + ']}'):
                with self.assertRaises(m.Reject):
                    m.parse_payload(text)
            ctx, objects = fixture(m)
            complete = next(o for o in objects if o["method"] == "hook/completed")
            complete["params"]["run"]["entries"][0]["text"] = " " * 8193
            with self.assertRaises(m.Reject):
                run(m, ctx, objects)
            for lowered in (replace(limits, stream_bytes=100), replace(limits, frames=4),
                            replace(limits, operations=1), replace(limits, hooks=1)):
                with self.assertRaises(m.Reject):
                    run(m, *fixture(m, 2), limits=lowered)
            for raised in (replace(limits, line_bytes=1048577), replace(limits, json_depth=100), replace(limits, frames=True)):
                with self.assertRaises(m.Reject):
                    m.new_state(ctx, raised)
            # Exact payload byte-bound acceptance, then one more byte rejection.
            text = payload().replace("観測のみ", "")
            exact = text.replace('"unknownOperation":""', '"unknownOperation":"' + 'a' * (262144 - len(text.encode())) + '"')
            self.assertEqual(len(exact.encode()), 262144)
            m.parse_payload(exact)
            with self.assertRaises(m.Reject):
                m.parse_payload(exact + " ")
        for m in self.both("J06"):
            for raw in (b'{}', b'\n', b' \n', b'{\n}\n', wire({"method": "x", "params": {}, "jsonrpc": "2.0"}),
                        wire({"id": 1, "result": {}, "extra": 1}), wire({"method": "x", "params": {}, "emittedAtMs": True})):
                with self.assertRaises(m.Reject):
                    m.decode_frame(raw)
            self.assertEqual(m.decode_frame(b'{"method":"x","params":{}}\r\n').kind, "notification")
        for m in self.both("P01"):
            ctx, objects = fixture(m)
            for value in ({"payload": payload()}, 1, None, [], True):
                objects[-1]["params"]["arguments"] = value
                with self.assertRaises(m.Reject):
                    m.decode_frame(wire(objects[-1]))
            for value in ({"payload": payload()}, 1, None, [], True):
                with self.assertRaises(m.Reject):
                    m.parse_payload(value)
        for m in self.both("P02"):
            for key, value in (("extra", 1), ("version", True), ("version", 2), ("nonce", "A" * 32),
                               ("operationId", ""), ("operationId", "界"), ("request", [])):
                p = json.loads(payload()); p[key] = value
                with self.assertRaises(m.Reject):
                    m.parse_payload(json.dumps(p))
            for key in ("version", "nonce", "operationId", "request"):
                p = json.loads(payload()); del p[key]
                with self.assertRaises(m.Reject):
                    m.parse_payload(json.dumps(p))

    def test_hook_counterexamples(self):
        for m in self.both("H01"):
            ctx, _ = fixture(m)
            for changed in (replace(ctx, hooks=()), replace(ctx, hooks=(ctx.hooks[0], ctx.hooks[0])),
                            replace(ctx, fresh_root=False), replace(ctx, parent_thread_id="parent"),
                            replace(ctx, forked_from_id="fork"), replace(ctx, session_id="other"),
                            replace(ctx, operations=(ctx.operations[0], ctx.operations[0]))):
                with self.assertRaises(m.Reject):
                    m.new_state(changed)
        for m in self.both("H02"):
            for removed in range(4):
                ctx, objects = fixture(m)
                del objects[removed]
                with self.assertRaises(m.Reject):
                    run(m, ctx, objects)
        for m in self.both("H03"):
            for index in range(4):
                ctx, objects = fixture(m)
                objects.insert(index, copy.deepcopy(objects[index]))
                with self.assertRaises(m.Reject):
                    run(m, ctx, objects)
        for m in self.both("H04"):
            ctx, objects = fixture(m, colon=True)
            # Keep a matching suffix while changing BOTH started and completed ids.
            for o in objects[:-1]:
                if o["params"]["run"]["displayOrder"] == 0:
                    o["params"]["run"]["id"] = "foreign:" + o["params"]["run"]["id"]
            with self.assertRaisesRegex(m.Reject, "full_run_id"):
                run(m, ctx, objects)
        for m in self.both("H05"):
            for key, value in (("sessionId", "foreign"), ("turnId", "foreign"), ("toolUseId", "foreign"),
                               ("nonce", "3" * 32), ("operationId", "unadmitted"), ("toolName", "wrong"),
                               ("finalInputDigest", "sha256:" + "0" * 64)):
                ctx, objects = fixture(m)
                entry = objects[2]["params"]["run"]["entries"][0]
                receipt = json.loads(entry["text"]); receipt[key] = value; entry["text"] = json.dumps(receipt)
                with self.assertRaises(m.Reject):
                    run(m, ctx, objects)
        for m in self.both("H06"):
            for key, value in (("source", "Managed"), ("sourcePath", "/other"), ("displayOrder", True),
                               ("eventName", "postToolUse"), ("executionMode", "async"),
                               ("handlerType", "prompt"), ("scope", "thread"), ("statusMessage", "different"),
                               ("startedAt", 99)):
                ctx, objects = fixture(m); objects[2]["params"]["run"][key] = value
                with self.assertRaises(m.Reject):
                    run(m, ctx, objects)
            ctx, objects = fixture(m); objects[0]["params"]["threadId"] = "foreign"
            with self.assertRaises(m.Reject):
                run(m, ctx, objects)
        for case in ("H07", "H09"):
            for m in self.both(case):
                for status in ("failed", "blocked", "stopped"):
                    ctx, objects = fixture(m); objects[2]["params"]["run"]["status"] = status
                    with self.assertRaises(m.Reject):
                        run(m, ctx, objects)
                ctx, objects = fixture(m)
                objects[2]["params"]["run"]["entries"] *= 2
                with self.assertRaises(m.Reject):
                    run(m, ctx, objects)
        for m in self.both("H08"):
            for mutation in ("badJSON", "duplicate", "deny", "rewrite", "missing", "extra", "version"):
                ctx, objects = fixture(m); entry = objects[2]["params"]["run"]["entries"][0]
                receipt = json.loads(entry["text"])
                if mutation == "badJSON": entry["text"] = "{"
                elif mutation == "duplicate": entry["text"] = entry["text"].replace('{', '{"version":1,', 1)
                else:
                    if mutation == "deny": receipt["verdict"] = "deny"
                    if mutation == "rewrite": receipt["rewrote"] = True
                    if mutation == "missing": del receipt["sessionId"]
                    if mutation == "extra": receipt["extra"] = 1
                    if mutation == "version": receipt["version"] = True
                    entry["text"] = json.dumps(receipt)
                with self.assertRaises(m.Reject):
                    run(m, ctx, objects)
        for m in self.both("H10"):
            for order in ([2, 0, 1, 3, 4], [0, 1, 2, 4, 3]):
                ctx, objects = fixture(m)
                with self.assertRaises(m.Reject):
                    run(m, ctx, [objects[i] for i in order])

    def test_dynamic_counterexamples(self):
        for m in self.both("D01"):
            for change in ({}, {"id": 8}, {"params.callId": "other"}):
                ctx, objects = fixture(m); dup = copy.deepcopy(objects[-1])
                if "id" in change: dup["id"] = change["id"]
                if "params.callId" in change: dup["params"]["callId"] = change["params.callId"]
                objects.append(dup)
                with self.assertRaises(m.Reject):
                    run(m, ctx, objects)
        for m in self.both("D02"):
            ctx, objects = fixture(m, 2)
            for obj in objects:
                if obj["method"] == "item/tool/call": obj["params"]["callId"] = "call-0"
                else:
                    run_record = obj["params"]["run"]
                    if run_record["id"].endswith(":call-1"):
                        run_record["id"] = run_record["id"][:-1] + "0"
                        if run_record["entries"]:
                            receipt = json.loads(run_record["entries"][0]["text"])
                            receipt["toolUseId"] = "call-0"; run_record["entries"][0]["text"] = json.dumps(receipt)
            with self.assertRaises(m.Reject):
                run(m, ctx, objects)
            ctx, objects = fixture(m); ctx = replace(ctx, operations=(m.Operation("op-0", "3" * 32),))
            with self.assertRaises(m.Reject):
                run(m, ctx, objects)
        for m in self.both("D04"):
            for key, value in (("threadId", "foreign"), ("turnId", "foreign"), ("namespace", "ns"),
                               ("tool", "other"), ("callId", True), ("extra", 1)):
                ctx, objects = fixture(m); objects[-1]["params"][key] = value
                with self.assertRaises(m.Reject):
                    run(m, ctx, objects)
            ctx, objects = fixture(m); del objects[-1]["params"]["callId"]
            with self.assertRaises(m.Reject):
                run(m, ctx, objects)
        for m in self.both("D05"):
            ctx, objects = fixture(m)
            objects[-1]["params"]["arguments"] = objects[-1]["params"]["arguments"].replace(':', ': ', 1)
            with self.assertRaisesRegex(m.Reject, "request_receipt_binding"):
                run(m, ctx, objects)
        for m in self.both("D06"):
            ctx, objects = fixture(m); objects[-1]["method"] = "other/request"
            with self.assertRaisesRegex(m.Reject, "unknown_request"):
                run(m, ctx, objects)
            ctx, objects = fixture(m)
            text = json.loads(objects[-1]["params"]["arguments"]); text["operationId"] = "unadmitted"
            objects[-1]["params"]["arguments"] = json.dumps(text)
            with self.assertRaises(m.Reject):
                run(m, ctx, objects)
            ctx, objects = fixture(m); objects.insert(0, {"id": 99, "error": {"code": 1, "message": "failure"}})
            with self.assertRaises(m.Reject):
                run(m, ctx, objects)

    def test_interval_and_terminal_counterexamples(self):
        for m in self.both("E01"):
            ctx, objects = fixture(m); objects.append(copy.deepcopy(objects[2]))
            with self.assertRaises(m.Reject):
                run(m, ctx, objects)
        for m in self.both("E02"):
            ctx, objects = fixture(m)
            with self.assertRaises(m.Reject):
                run(m, ctx, objects, elapsed=60001)
            state = m.new_state(ctx); m.observe(state, 0, 3, wire(objects[0]))
            with self.assertRaises(m.Reject): m.observe(state, 1, 2, wire(objects[1]))
            with self.assertRaises(m.Reject): m.observe(state, 1, 3, wire(objects[1]))
            state = m.new_state(ctx)
            with self.assertRaises(m.Reject): m.observe(state, True, 0, wire(objects[0]))
        for m in self.both("E03"):
            for key in ("generation", "threadId", "turnId", "receptionStopped", "producerQuiescent",
                        "transportEof", "queuesDrained", "lastSourceIndex", "streamSha256"):
                ctx, objects = fixture(m)
                def change(end, key=key):
                    value = end[key]
                    end[key] = False if type(value) is bool else 100 if type(value) is int else "wrong"
                with self.assertRaises(m.Reject): run(m, ctx, objects, end_change=change)
                with self.assertRaises(m.Reject): run(m, ctx, objects, end_change=lambda end, key=key: end.pop(key))
            for key in ("receptionStopped", "producerQuiescent", "transportEof", "queuesDrained"):
                ctx, objects = fixture(m)
                with self.assertRaises(m.Reject): run(m, ctx, objects, end_change=lambda end, key=key: end.update({key: 1}))
        for m in self.both("E04"):
            ctx, objects = fixture(m); state = m.new_state(ctx)
            notification = wire({"method": "turn/completed", "params": {"turnId": ctx.turn_id}, "emittedAtMs": 1})
            m.observe(state, 0, 0, notification)
            self.assertFalse(state.closed)
            with self.assertRaises(m.Reject): m.finish(state, closure(ctx, [notification]))
            ctx, objects = fixture(m)
            objects.insert(0, {"method": "unrelated", "params": {}})
            objects.insert(1, {"id": 99, "result": {"unrelated": True}})
            self.assertEqual(run(m, ctx, objects).frame_count, 7)
        for m in self.both("E05"):
            ctx, objects = fixture(m); frames = [wire(o) for o in objects]; state = m.new_state(ctx)
            for i, frame in enumerate(frames): m.observe(state, i, i, frame)
            m.finish(state, closure(ctx, frames))
            with self.assertRaises(m.Reject): m.finish(state, closure(ctx, frames))
            with self.assertRaises(m.Reject): m.observe(state, 5, 5, wire(objects[0]))
            state = m.new_state(ctx)
            with self.assertRaises(m.Reject): m.observe(state, 0, 0, b'{\n')
            with self.assertRaises(m.Reject): m.observe(state, 0, 0, frames[0])
        for m in self.both("E07"):
            ctx, objects = fixture(m); ctx = replace(ctx, operations=ctx.operations + (m.Operation("op-1", "2" * 32),))
            with self.assertRaisesRegex(m.Reject, "incomplete_interval"):
                run(m, ctx, objects)
        for m in self.both("E08"):
            ctx, objects = fixture(m)
            extra = wire({"method": "noise", "params": {"n": 1}})
            frames = [wire(o) for o in objects]; original = closure(ctx, [extra] + frames)
            original["lastSourceIndex"] = len(frames) - 1
            with self.assertRaisesRegex(m.Reject, "end_digest"):
                run(m, ctx, frames, end_change=lambda end: end.update(original))

    def test_purity_import_and_public_calls(self):
        for path, m in zip(MODULE_PATHS, self.modules):
            with self.subTest(layout=path, case="S01"):
                source = (ROOT / path).read_text()
                tree = ast.parse(source)
                imports = [node for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
                allowed = {"__future__", "dataclasses", "enum", "hashlib", "json", "re", "typing"}
                for node in imports:
                    names = [node.module] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
                    self.assertTrue(set(names) <= allowed)
                # Construct all fixture/source data BEFORE sentinels. Execute module
                # import from exact compiled bytes with stdlib dependencies warmed.
                code = compile(source, str(ROOT / path), "exec")
                ctx, objects = fixture(m); frames = [wire(o) for o in objects]
                end = closure(ctx, frames)
                def forbidden(*_args, **_kwargs):
                    self.fail("module attempted external I/O, discovery, process or callback")
                original_import = builtins.__import__
                def bounded_import(name, *args, **kwargs):
                    if name.split(".", 1)[0] not in allowed: forbidden(name)
                    return original_import(name, *args, **kwargs)
                from contextlib import ExitStack
                with ExitStack() as stack:
                    for target in ("builtins.open", "io.open", "os.open", "os.getenv", "os.stat", "os.listdir",
                                   "subprocess.Popen", "subprocess.run", "socket.socket", "socket.create_connection"):
                        stack.enter_context(patch(target, forbidden))
                    stack.enter_context(patch("builtins.__import__", bounded_import))
                    exec(code, {"__name__": m.__name__})
                    m.parse_payload(payload())
                    m.decode_frame(frames[0])
                    state = m.new_state(ctx)
                    for i, frame in enumerate(frames): m.observe(state, i, i, frame)
                    report = m.finish(state, end)
                    self.assertEqual(report.status, "matching_observations")
                    with self.assertRaises(m.Reject): m.parse_payload({"payload": "bad"})
                    with self.assertRaises(m.Reject): m.decode_frame(b'{\n')
                    # Rejected interval also cannot produce effects.
                    state = m.new_state(ctx)
                    with self.assertRaises(m.Reject): m.observe(state, 0, 0, b'{\n')
                    with self.assertRaises(m.Reject): m.finish(state, end)
                self.assertFalse(any(callable(getattr(report, f.name)) for f in fields(report)))
                self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                                     and n.func.id in {"eval", "exec", "__import__", "open"} for n in ast.walk(tree)))

    def test_untrusted_objects_never_call_callbacks(self):
        def callback(*_args, **_kwargs):
            self.fail("untrusted input callback executed")
        class StringSubclass(str):
            encode = callback
            __eq__ = callback
        class DictSubclass(dict):
            keys = callback
        class Object:
            __eq__ = callback
        for m in self.modules:
            for value in (Object(), StringSubclass(payload()), DictSubclass()):
                with self.assertRaises(m.Reject): m.parse_payload(value)
            ctx, objects = fixture(m)
            with self.assertRaises(m.Reject):
                m.new_state(replace(ctx, hooks=(replace(ctx.hooks[0], scope=Object()),)))
            frames = [wire(o) for o in objects]
            state = m.new_state(ctx)
            for i, frame in enumerate(frames): m.observe(state, i, i, frame)
            end = closure(ctx, frames); end["generation"] = Object()
            with self.assertRaises(m.Reject): m.finish(state, end)

    def test_registration_and_distribution_counterexamples(self):
        aggregate = ast.parse((ROOT / "tests/test-validation-tools.py").read_text())
        aliases = [a.name for n in aggregate.body if isinstance(n, ast.ImportFrom) for a in n.names]
        self.assertEqual(aliases.count("NativeRequestFramesTest"), 1, "S04 duplicate/missing import")
        for name in EXISTING_CLASSES:
            self.assertEqual(aliases.count(name), 1, "S04 existing class removed/duplicated: " + name)
        self.assertEqual(len(CASES), 42)
        self.assertEqual((ROOT / MODULE_PATHS[0]).read_bytes(), (ROOT / MODULE_PATHS[1]).read_bytes())
        # Execute the REAL bounded checker predicate against disposable layouts;
        # never delete or corrupt the product checkout to test rejection (S03).
        checker_path = ROOT / "scripts/check-copier-template.py"
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            checker = load_module(checker_path, "native_frames_copier_checker")
        finally:
            sys.path.pop(0)
        with tempfile.TemporaryDirectory() as directory:
            test_root = Path(directory)
            required = (*MODULE_PATHS, "tests/test-validation-tools.py",
                        "tests/fixtures/orchestration/copier-update-source-inventory.txt")
            for relative in required:
                target = test_root / relative; target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / relative).read_bytes())
            with patch.object(checker, "ROOT", test_root):
                checker.require_native_request_frames()
                counterpart = test_root / MODULE_PATHS[1]; original = counterpart.read_bytes()
                for mutation in ("delete", "mismatch", "omitted_distribution", "omitted_source", "omitted_generated"):
                    with self.subTest(case="S03", mutation=mutation), patch("sys.stderr", io.StringIO()):
                        inventory = test_root / required[-1]; saved = inventory.read_text()
                        source_inventory = checker.SOURCE_REQUIRED
                        generated_inventory = checker.GENERATED_REQUIRED
                        try:
                            if mutation == "delete": counterpart.unlink()
                            if mutation == "mismatch": counterpart.write_bytes(original + b"# mismatch\n")
                            if mutation == "omitted_distribution": inventory.write_text(saved.replace(MODULE_PATHS[1] + "\n", ""))
                            if mutation == "omitted_source": checker.SOURCE_REQUIRED = [p for p in source_inventory if p != MODULE_PATHS[0]]
                            if mutation == "omitted_generated": checker.GENERATED_REQUIRED = [p for p in generated_inventory if p != ".project-agent-workflow/scripts/native_request_frames.py"]
                            with self.assertRaises(SystemExit): checker.require_native_request_frames()
                        finally:
                            counterpart.write_bytes(original); inventory.write_text(saved)
                            checker.SOURCE_REQUIRED = source_inventory; checker.GENERATED_REQUIRED = generated_inventory
                # S04 verifies that the installed predicate refuses duplicate or
                # omitted new-domain import. The aggregate keeps old classes above.
                entry = test_root / "tests/test-validation-tools.py"; original_entry = entry.read_text()
                new_import = "from validation_tools.native_request_frames import NativeRequestFramesTest"
                for changed in (original_entry.replace(new_import + "\n", ""), original_entry + "\n" + new_import + "\n"):
                    entry.write_text(changed)
                    with patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit):
                        checker.require_native_request_frames()
                entry.write_text(original_entry)
