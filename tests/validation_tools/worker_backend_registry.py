#!/usr/bin/env python3
"""Capability-registry tests for the surviving worker backends.

Stage D-5R B6 (#136, Amendment 16): the registry-resolution tests
moved here from tests/test-sandboxed-plan-worker.py when that suite
retired with its CI lane. Their subject — scripts/project_workflow/
worker_backends.py and the capability registry, shared sandbox
infrastructure the design keeps (section 1.5) — survives. The retired
suite's remaining registry tests drove the retired plan worker's own
registry consultation and retired with it.
"""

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
from typing import Any
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
WORKER_BACKENDS_SCRIPT = ROOT / "scripts/project_workflow/worker_backends.py"
TEMPLATE_WORKER_BACKENDS_SCRIPT = ROOT / "template/.project-agent-workflow/scripts/worker_backends.py"
CAPABILITY_REGISTRY = ROOT / "docs/agent/capability-registry.json"
TEMPLATE_CAPABILITY_REGISTRY = (
    ROOT / "template/.project-agent-workflow/docs/agent/capability-registry.json"
)


def load_worker_backends_module():
    spec = importlib.util.spec_from_file_location("worker_backends_under_test", WORKER_BACKENDS_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not import worker backends from {WORKER_BACKENDS_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


WORKER_BACKENDS = load_worker_backends_module()


class WorkerBackendRegistryTests(unittest.TestCase):
    """The Capability Registry resolves every capability to its Codex implementation."""

    EXPECTED_RESOLUTIONS = {
        "repository_exploration": ("read_only", {"backend": "codex", "kind": "native_profile", "profiles": ["repo_explorer"]}),
        "bounded_implementation": ("writable", {"backend": "codex", "kind": "native_profile", "profiles": ["fast_scoped_worker", "scoped_worker"]}),
        "plan_implementation": ("writable", {"backend": "codex", "kind": "sandboxed_runner"}),
        "evidence_synthesis": ("read_only", {"backend": "codex", "kind": "native_profile", "profiles": ["evidence_synthesizer"]}),
        "documentation_research": ("read_only", {"backend": "codex", "kind": "native_profile", "profiles": ["docs_researcher"]}),
        "deep_review": ("read_only", {"backend": "codex", "kind": "native_profile", "profiles": ["change_reviewer"]}),
    }

    def registry_document(self) -> dict[str, Any]:
        return json.loads(CAPABILITY_REGISTRY.read_text(encoding="utf-8"))

    def test_both_registry_copies_resolve_every_capability_to_codex(self) -> None:
        self.assertEqual(CAPABILITY_REGISTRY.read_bytes(), TEMPLATE_CAPABILITY_REGISTRY.read_bytes())
        self.assertEqual(WORKER_BACKENDS_SCRIPT.read_bytes(), TEMPLATE_WORKER_BACKENDS_SCRIPT.read_bytes())
        registry = WORKER_BACKENDS.load_registry(CAPABILITY_REGISTRY)
        self.assertEqual(list(registry), list(self.EXPECTED_RESOLUTIONS))
        for capability, (access, record) in self.EXPECTED_RESOLUTIONS.items():
            with self.subTest(capability=capability):
                self.assertEqual(registry[capability].access, access)
                self.assertEqual(
                    WORKER_BACKENDS.resolve(registry, capability).as_record(), record
                )
        backend = WORKER_BACKENDS.resolve_plan_implementation(CAPABILITY_REGISTRY)
        self.assertIsInstance(backend, WORKER_BACKENDS.CodexBackend)
        self.assertEqual(backend.backend_id, "codex")
        with self.assertRaisesRegex(WORKER_BACKENDS.RegistryError, "unknown capability"):
            WORKER_BACKENDS.resolve(registry, "unlisted_capability")

    def test_registry_refuses_every_malformed_document(self) -> None:
        def mutated(change) -> bytes:
            document = self.registry_document()
            change(document)
            return json.dumps(document).encode("utf-8")

        def capability(document: dict[str, Any], identifier: str) -> dict[str, Any]:
            return next(entry for entry in document["capabilities"] if entry["id"] == identifier)

        def set_first_implementation(identifier: str, value: dict[str, Any]):
            return lambda document: capability(document, identifier)["implementations"].__setitem__(0, value)

        cases = {
            "unknown top-level key": mutated(lambda d: d.__setitem__("default", "codex")),
            "boolean schema version": mutated(lambda d: d.__setitem__("schema_version", True)),
            "float schema version": mutated(lambda d: d.__setitem__("schema_version", 1.0)),
            "future schema version": mutated(lambda d: d.__setitem__("schema_version", 2)),
            "capabilities not a list": mutated(lambda d: d.__setitem__("capabilities", {})),
            "omitted capability": mutated(lambda d: d["capabilities"].pop()),
            "repeated capability": mutated(lambda d: d["capabilities"].append(d["capabilities"][0])),
            "reordered capabilities": mutated(lambda d: d["capabilities"].reverse()),
            "unknown capability key": mutated(lambda d: d["capabilities"][0].__setitem__("model", "any")),
            "wrong access": mutated(lambda d: capability(d, "deep_review").__setitem__("access", "writable")),
            "empty implementations": mutated(lambda d: capability(d, "deep_review").__setitem__("implementations", [])),
            "repeated implementation": mutated(
                lambda d: capability(d, "deep_review")["implementations"].append(
                    capability(d, "deep_review")["implementations"][0]
                )
            ),
            "unknown backend": mutated(set_first_implementation(
                "plan_implementation", {"backend": "opencode-go", "kind": "sandboxed_runner"}
            )),
            "unknown kind": mutated(set_first_implementation(
                "plan_implementation", {"backend": "codex", "kind": "process"}
            )),
            "sandboxed runner outside plan_implementation": mutated(set_first_implementation(
                "repository_exploration", {"backend": "codex", "kind": "sandboxed_runner"}
            )),
            "native profile for plan_implementation": mutated(set_first_implementation(
                "plan_implementation", {"backend": "codex", "kind": "native_profile", "profiles": ["scoped_worker"]}
            )),
            "runner with profiles": mutated(set_first_implementation(
                "plan_implementation", {"backend": "codex", "kind": "sandboxed_runner", "profiles": ["scoped_worker"]}
            )),
            "malformed profile": mutated(set_first_implementation(
                "repository_exploration", {"backend": "codex", "kind": "native_profile", "profiles": ["../repo_explorer"]}
            )),
            "writable profile for a read-only capability": mutated(set_first_implementation(
                "repository_exploration", {"backend": "codex", "kind": "native_profile", "profiles": ["scoped_worker"]}
            )),
            "reordered profiles": mutated(set_first_implementation(
                "bounded_implementation",
                {"backend": "codex", "kind": "native_profile", "profiles": ["scoped_worker", "fast_scoped_worker"]},
            )),
            "extra implementation": mutated(
                lambda d: capability(d, "repository_exploration")["implementations"].append(
                    {"backend": "codex", "kind": "native_profile", "profiles": ["docs_researcher"]}
                )
            ),
            "empty profiles": mutated(set_first_implementation(
                "repository_exploration", {"backend": "codex", "kind": "native_profile", "profiles": []}
            )),
            "repeated profile": mutated(set_first_implementation(
                "repository_exploration",
                {"backend": "codex", "kind": "native_profile", "profiles": ["repo_explorer", "repo_explorer"]},
            )),
            "duplicate JSON key": b'{"schema_version": 1, "schema_version": 1, "capabilities": []}',
            "not an object": b"[]",
            "not UTF-8": b"\xff\xfe",
            "not JSON": b"{",
            "oversized": b" " * (WORKER_BACKENDS.REGISTRY_MAX_BYTES + 1),
        }
        for name, raw in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(WORKER_BACKENDS.RegistryError):
                    WORKER_BACKENDS.parse_registry(raw)

    def test_registry_reader_refuses_missing_symlinked_and_non_regular_files(self) -> None:
        root = Path(tempfile.mkdtemp(prefix="capability-registry-"))
        self.addCleanup(shutil.rmtree, root, True)
        valid = root / "valid.json"
        shutil.copyfile(CAPABILITY_REGISTRY, valid)
        self.assertEqual(list(WORKER_BACKENDS.load_registry(valid)), list(self.EXPECTED_RESOLUTIONS))
        linked = root / "linked.json"
        linked.symlink_to(valid)
        directory = root / "directory.json"
        directory.mkdir()
        oversized = root / "oversized.json"
        oversized.write_bytes(b" " * (WORKER_BACKENDS.REGISTRY_MAX_BYTES + 1))
        fifo = root / "fifo.json"
        os.mkfifo(fifo)
        real_parent = root / "real"
        real_parent.mkdir()
        shutil.copyfile(CAPABILITY_REGISTRY, real_parent / "capability-registry.json")
        linked_parent = root / "linked"
        linked_parent.symlink_to(real_parent, target_is_directory=True)
        for path, message in (
            (root / "missing.json", "missing"),
            (root / "missing-parent" / "capability-registry.json", "missing"),
            (linked, "cannot be opened safely"),
            (linked_parent / "capability-registry.json", "cannot be opened safely"),
            (directory, "not a regular file"),
            (fifo, "not a regular file"),
            (oversized, "exceeds"),
        ):
            with self.subTest(path=path.name):
                with self.assertRaisesRegex(WORKER_BACKENDS.RegistryError, message):
                    WORKER_BACKENDS.load_registry(path)

    def test_generated_flat_copy_resolves_plan_implementation_with_the_standard_library_only(self) -> None:
        project = Path(tempfile.mkdtemp(prefix="generated-worker-backends-"))
        self.addCleanup(shutil.rmtree, project, True)
        scripts = project / ".project-agent-workflow/scripts"
        registry = project / ".project-agent-workflow/docs/agent/capability-registry.json"
        scripts.mkdir(parents=True)
        registry.parent.mkdir(parents=True)
        module = scripts / "worker_backends.py"
        shutil.copyfile(TEMPLATE_WORKER_BACKENDS_SCRIPT, module)
        shutil.copyfile(TEMPLATE_CAPABILITY_REGISTRY, registry)
        result = subprocess.run(
            [sys.executable, "-I", str(module), "resolve", "plan_implementation"],
            cwd=project, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout),
            {
                "access": "writable",
                "capability": "plan_implementation",
                "implementation": {"backend": "codex", "kind": "sandboxed_runner"},
            },
        )
        override = subprocess.run(
            [sys.executable, "-I", str(module), "resolve", "plan_implementation", "--registry", str(registry)],
            cwd=project, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        self.assertEqual(override.returncode, 2)
        self.assertIn("unrecognized arguments", override.stderr)
        registry.unlink()
        missing = subprocess.run(
            [sys.executable, "-I", str(module), "resolve", "plan_implementation"],
            cwd=project, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        self.assertEqual(missing.returncode, 1)
        self.assertIn("capability registry is missing", missing.stderr)
