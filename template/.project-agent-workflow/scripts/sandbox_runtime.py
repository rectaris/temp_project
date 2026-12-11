#!/usr/bin/env python3
"""Shared Bubblewrap sandbox infrastructure for managed execution tools.

Extracted from run-sandboxed-plan-worker.py (Stage D-4, #136): the plan
worker, the PR review repair support and the agent evaluation support all
build sandboxes through these helpers, so the infrastructure lives in its
own module instead of inside the plan worker entrypoint.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Sequence


DEFAULT_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

VALIDATION_AUTHORITY_SCOPE = (
    ".codex/",
    ".codex/hooks/",
    ".github/",
    ".project-agent-workflow/",
    "template/",
    "docs/agent/",
    "scripts/",
    "tests/",
    "AGENTS.md",
    "Makefile",
    "Cargo.toml",
    "Cargo.lock",
    "Gemfile",
    "Gemfile.lock",
    "go.mod",
    "go.sum",
    "package.json",
    "package-lock.json",
    ".node-version",
    "pnpm-lock.yaml",
    "yarn.lock",
    "pyproject.toml",
    "poetry.lock",
    "uv.lock",
    "requirements.txt",
    "requirements-dev.txt",
    "setup.cfg",
    "pytest.ini",
    "noxfile.py",
    "tox.ini",
)

VALIDATION_AUTHORITY_BASENAMES = frozenset(
    {
        "conftest.py",
        "sitecustomize.py",
        "usercustomize.py",
        "build.rs",
        "jest.config.js",
        "jest.config.cjs",
        "jest.config.mjs",
        "jest.config.ts",
        "vitest.config.js",
        "vitest.config.mjs",
        "vitest.config.ts",
        "vite.config.js",
        "vite.config.ts",
        "eslint.config.js",
        "eslint.config.mjs",
        "tsconfig.json",
    }
)

VALIDATION_MANIFEST_BASENAMES = frozenset(
    PurePosixPath(entry).name for entry in VALIDATION_AUTHORITY_SCOPE if not entry.endswith("/")
)

VALIDATION_TEST_NAME = re.compile(r"(?:^|/)(?:test_[^/]+|[^/]+[._-](?:test|spec))\.[^/]+$")

VALIDATION_CONFIG_NAME = re.compile(
    r"(?:^|/)(?:[^/]+\.config\.[^/]+|tsconfig[^/]*\.json|[^/]*(?:rc|rc\.[^/]+))$"
)

SANDBOX_SYSTEM_DIRECTORIES = ("/usr", "/bin", "/sbin", "/lib", "/lib64")

SANDBOX_SYSTEM_FILES = (
    "/etc/passwd",
    "/etc/group",
    "/etc/nsswitch.conf",
    "/etc/hosts",
    "/etc/resolv.conf",
)

SANDBOX_SYSTEM_OPTIONAL_DIRECTORIES = ("/etc/ssl", "/etc/alternatives")

class RunnerError(RuntimeError):
    """Raised when the sandboxed runner must fail closed."""

def run_subprocess(
    argv: Sequence[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    stdin: bytes | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[bytes]:
    result = subprocess.run(
        list(argv),
        cwd=cwd,
        env=env,
        input=stdin,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and result.returncode != 0:
        stderr = result.stderr.decode("utf-8", errors="replace").strip()
        stdout = result.stdout.decode("utf-8", errors="replace").strip()
        detail = stderr or stdout or f"exit {result.returncode}"
        raise RunnerError(f"command failed ({' '.join(argv)}): {detail}")
    return result

def require_executable(name: str, configured: str) -> str:
    if os.sep in configured:
        path = Path(configured)
        if not path.is_file() or not os.access(path, os.X_OK):
            raise RunnerError(f"{name} executable is unavailable: {configured}")
        return str(path.resolve())
    resolved = shutil.which(configured)
    if resolved is None:
        raise RunnerError(f"{name} executable is unavailable: {configured}")
    return resolved

def ensure_bwrap_usable(bwrap_bin: str) -> None:
    probe = run_subprocess(
        (
            bwrap_bin,
            "--unshare-all",
            "--share-net",
            "--unshare-user",
            "--new-session",
            "--disable-userns",
            "--cap-drop",
            "ALL",
            "--die-with-parent",
            "--clearenv",
            "--ro-bind",
            "/",
            "/",
            "--proc",
            "/proc",
            "--dev",
            "/dev",
            "--",
            "/bin/true",
        ),
        check=False,
    )
    if probe.returncode != 0:
        detail = probe.stderr.decode("utf-8", errors="replace").strip() or probe.stdout.decode(
            "utf-8", errors="replace"
        ).strip()
        raise RunnerError(f"bwrap is installed but unusable: {detail or f'exit {probe.returncode}'}")

def normalize_repo_relpath(raw: str, *, allow_prefix: bool = False, label: str = "path") -> tuple[str, bool]:
    if not raw:
        raise RunnerError(f"{label} must not be empty")
    is_prefix = allow_prefix and raw.endswith("/")
    body = raw[:-1] if is_prefix else raw
    candidate = PurePosixPath(body)
    if candidate.is_absolute():
        raise RunnerError(f"{label} must be repository-relative: {raw}")
    if body in {".", ""}:
        raise RunnerError(f"{label} must not be empty or dot: {raw}")
    if any(part in {"", ".", ".."} for part in candidate.parts):
        raise RunnerError(f"{label} must not contain dot or dot-dot traversal: {raw}")
    if any(part == ".git" for part in candidate.parts):
        raise RunnerError(f"{label} must not reference .git: {raw}")
    normalized = candidate.as_posix()
    if normalized != body:
        raise RunnerError(f"{label} is malformed and must already be normalized: {raw}")
    return (f"{normalized}/" if is_prefix else normalized, is_prefix)

def ensure_no_symlink_path_trick(
    repo_root: Path, relative_path: str, *, include_target: bool = True
) -> None:
    current = repo_root
    parts = PurePosixPath(relative_path).parts
    if not include_target:
        parts = parts[:-1]
    for part in parts:
        current = current / part
        if current.exists() or current.is_symlink():
            if current.is_symlink():
                raise RunnerError(f"path resolves through a symlink and is rejected: {relative_path}")

def scope_allows_path(scope_entries: Sequence[str], relative_path: str) -> bool:
    for entry in scope_entries:
        if entry.endswith("/"):
            if relative_path.startswith(entry):
                return True
        elif relative_path == entry:
            return True
    return False

def is_validation_authority_path(relative_path: str) -> bool:
    path = PurePosixPath(relative_path)
    if scope_allows_path(VALIDATION_AUTHORITY_SCOPE, relative_path):
        return True
    if path.name in VALIDATION_AUTHORITY_BASENAMES or path.name in VALIDATION_MANIFEST_BASENAMES:
        return True
    if path.parts and path.parts[0].startswith("."):
        return True
    return (
        VALIDATION_TEST_NAME.search(relative_path) is not None
        or VALIDATION_CONFIG_NAME.search(relative_path) is not None
    )

def path_is_within(root: Path, candidate: Path) -> bool:
    try:
        candidate.resolve(strict=False).relative_to(root.resolve())
    except ValueError:
        return False
    return True

def is_sandbox_system_path(path: Path) -> bool:
    return any(path_is_within(Path(root), path) for root in SANDBOX_SYSTEM_DIRECTORIES)

def admit_interpreter_runtime_root(
    root: Path, *, repo_root: Path, clone_dir: Path, scratch_dir: Path
) -> Path:
    """Refuse a runtime root that would expose protected or attempt-owned host paths."""
    if not root.is_absolute() or os.path.realpath(root) != str(root) or not root.is_dir():
        raise RunnerError(f"interpreter runtime root must be a canonical existing directory: {root}")
    protected = (
        ("HOME", Path.home()),
        ("CODEX_HOME", host_codex_home_path()),
        ("repository", repo_root),
        ("clone", clone_dir),
        ("scratch", scratch_dir),
    )
    for label, path in protected:
        if path_is_within(root, path):
            raise RunnerError(f"interpreter runtime root {root} equals or contains the {label} path")
    for label, path in (("clone", clone_dir), ("scratch", scratch_dir)):
        if path_is_within(path, root):
            raise RunnerError(f"interpreter runtime root {root} lies inside the {label}")
    return root

def build_bwrap_command(
    *,
    bwrap_bin: str,
    clone_dir: Path,
    scratch_dir: Path,
    command: Sequence[str],
    env_vars: dict[str, str],
    writable_shadows: Sequence[tuple[Path, Path]] = (),
    writable_clone: bool = False,
    hidden_directories: Sequence[Path] = (),
    read_only_inputs: Sequence[Path] = (),
    read_only_shadows: Sequence[tuple[Path, Path]] = (),
    network_enabled: bool = True,
    runtime_roots: Sequence[Path] | None = None,
) -> list[str]:
    argv = [
        bwrap_bin,
        "--unshare-all",
        "--unshare-user",
        "--new-session",
        "--disable-userns",
        "--cap-drop",
        "ALL",
        "--die-with-parent",
        "--clearenv",
        "--tmpfs",
        "/",
        "--dir",
        "/tmp",
        "--dir",
        "/run",
        "--dir",
        "/var",
        "--dir",
        "/etc",
        "--dir",
        "/home",
    ]
    if network_enabled:
        argv.insert(2, "--share-net")
    for raw in (*SANDBOX_SYSTEM_DIRECTORIES, *SANDBOX_SYSTEM_OPTIONAL_DIRECTORIES):
        path = Path(raw)
        if path.exists():
            argv.extend(("--ro-bind", raw, raw))
    for raw in SANDBOX_SYSTEM_FILES:
        path = Path(raw)
        if path.is_file():
            argv.extend(("--ro-bind", raw, raw))
    required_paths = [clone_dir, scratch_dir, *read_only_inputs, *(source for source, _ in read_only_shadows)]
    executable = Path(command[0]) if command else Path()
    runtime_root: Path | None = None
    if runtime_roots is not None:
        # Admitted interpreter runtime roots replace the executable heuristic below.
        for root in runtime_roots:
            if is_sandbox_system_path(root):
                continue
            for parent in reversed(root.parents):
                if parent != Path("/"):
                    argv.extend(("--dir", str(parent)))
            argv.extend(("--ro-bind", str(root), str(root)))
    elif executable.is_absolute() and not any(path_is_within(Path(root), executable) for root in SANDBOX_SYSTEM_DIRECTORIES) and not any(
        path_is_within(visible, executable) for visible in (clone_dir, scratch_dir)
    ):
        runtime_root = next(
            (
                parent
                for parent in executable.parents
                if parent != Path("/") and (parent / "bin").is_dir() and (parent / "lib").is_dir()
            ),
            None,
        )
        executable_input = runtime_root or executable
        for parent in reversed(executable_input.parents):
            if parent != Path("/"):
                argv.extend(("--dir", str(parent)))
        argv.extend(("--ro-bind", str(executable_input), str(executable_input)))
    for required in required_paths:
        for parent in reversed(required.parents):
            if parent != Path("/"):
                argv.extend(("--dir", str(parent)))
    external_files = [
        path
        for path in read_only_inputs
        if not any(path_is_within(visible, path) for visible in (clone_dir, scratch_dir))
    ]
    if runtime_roots is None and executable.is_absolute() and runtime_root is None and not any(
        path_is_within(visible, executable) for visible in (clone_dir, scratch_dir)
    ) and not any(path_is_within(Path(root), executable) for root in SANDBOX_SYSTEM_DIRECTORIES):
        external_files.append(executable)
    for index, parent in enumerate(sorted({path.parent for path in external_files}, key=str)):
        empty_parent = scratch_dir / "empty-host-parents" / str(index)
        empty_parent.mkdir(parents=True, exist_ok=True)
        for explicit_file in (path for path in external_files if path.parent == parent):
            shutil.copy2(explicit_file, empty_parent / explicit_file.name, follow_symlinks=True)
        empty_parent.chmod(0o555)
        argv.extend(("--ro-bind", str(empty_parent), str(parent)))
    argv.extend(
        [
        "--ro-bind" if not writable_clone else "--bind",
        str(clone_dir),
        str(clone_dir),
        "--bind",
        str(scratch_dir),
        str(scratch_dir),
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--chdir",
        str(clone_dir),
        ]
    )
    for shadow_path, clone_target in read_only_shadows:
        argv.extend(("--ro-bind", str(shadow_path), str(clone_target)))
    for shadow_path, clone_target in writable_shadows:
        argv.extend(("--bind", str(shadow_path), str(clone_target)))
    for read_only_input in read_only_inputs:
        if read_only_input not in external_files:
            argv.extend(("--ro-bind", str(read_only_input), str(read_only_input)))
    for key, value in env_vars.items():
        argv.extend(["--setenv", key, value])
    argv.append("--")
    argv.extend(command)
    return argv

def prepare_writable_shadows(
    *, clone_dir: Path, scratch_dir: Path, scope_entries: Sequence[str]
) -> list[tuple[Path, Path, bool]]:
    """Create writable files for exact paths without granting a parent directory."""
    shadows_root = scratch_dir / "writable-shadows"
    shadows_root.mkdir(exist_ok=False)
    prepared: list[tuple[Path, Path, bool]] = []
    for entry in scope_entries:
        relative, is_prefix = normalize_repo_relpath(entry, allow_prefix=True, label="write_scope entry")
        if is_prefix:
            raise RunnerError(f"writable delegation does not allow a directory prefix: {relative}")
        body = relative
        ensure_no_symlink_path_trick(clone_dir, body)
        target = clone_dir / body
        shadow = shadows_root / body
        target_existed = target.exists() or target.is_symlink()
        if target_existed:
            shadow.parent.mkdir(parents=True, exist_ok=True)
            if not target.is_file() or target.is_symlink():
                raise RunnerError(f"exact write_scope target must be a regular file: {relative}")
            shutil.copy2(target, shadow, follow_symlinks=False)
        else:
            if not target.parent.is_dir() or target.parent.is_symlink():
                raise RunnerError(f"new exact write_scope target requires an existing parent: {relative}")
            shadow.parent.mkdir(parents=True, exist_ok=True)
        prepared.append((shadow, target, target_existed))
    return prepared

def materialize_writable_shadows(
    shadows: Sequence[tuple[Path, Path, bool]], shadows_root: Path
) -> None:
    """Copy only scope-shadow results back into the disposable candidate clone."""
    if not shadows_root.is_dir() or shadows_root.is_symlink():
        raise RunnerError("writable shadow root changed shape")
    for shadow, target, target_existed in shadows:
        if not target_existed and not shadow.exists() and not shadow.is_symlink():
            continue
        try:
            shadow_rel = shadow.relative_to(shadows_root).as_posix()
        except ValueError as exc:
            raise RunnerError("writable shadow escaped its staging root") from exc
        ensure_no_symlink_path_trick(shadows_root, shadow_rel)
        if target_existed and (not target.is_file() or target.is_symlink()):
            raise RunnerError(f"exact write_scope target changed shape: {target}")
        if not target_existed and (target.exists() or target.is_symlink()):
            raise RunnerError(f"new exact write_scope target unexpectedly exists: {target}")
        if not shadow.is_file() or shadow.is_symlink():
            raise RunnerError(f"writable shadow changed shape: {shadow}")
        shutil.copy2(shadow, target, follow_symlinks=False)

def stage_codex_home(scratch_dir: Path) -> Path:
    host_codex_home = host_codex_home_path()
    host_auth = host_codex_home / "auth.json"
    if not host_auth.is_file():
        raise RunnerError(f"default Codex worker requires an auth file: {host_auth}")
    scratch_codex_home = scratch_dir / "codex-home"
    scratch_codex_home.mkdir(mode=0o700)
    scratch_codex_home.chmod(0o700)
    scratch_auth = scratch_codex_home / "auth.json"
    shutil.copyfile(host_auth, scratch_auth)
    scratch_auth.chmod(0o600)
    return scratch_codex_home

def host_codex_home_path() -> Path:
    return Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).expanduser().resolve()
