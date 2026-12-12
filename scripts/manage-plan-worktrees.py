#!/usr/bin/env python3
"""Compatibility entrypoint for the former worktree-manager path.

The manager was renamed to manage-task-worktrees.py in Stage D-4
(#136). This root-only forwarding entrypoint is retained because the
deferred live Plan 573 is bound by an append-only rebind-baseline
record whose projected context names this path; editing the plan
would break the baseline projection, and the lifecycle machinery
rebinds the entry only when the plan is dispositioned. Retire this
file together with Plan 573's disposition. Generated projects carry
no such baseline and do not receive this file.
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

if __name__ == "__main__":
    target = Path(__file__).resolve().with_name("manage-task-worktrees.py")
    sys.argv[0] = str(target)
    runpy.run_path(str(target), run_name="__main__")
