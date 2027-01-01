#!/usr/bin/env python3
"""Stop a Copier update before it pairs a policy the new program cannot read.

The distribution side of the execution-state core is frozen at the v1.12.0
content (Issue #288). That program's policy reader (``necessity_policy``)
accepts only a policy file with schema_version 1 and policy_version
necessity-1. A project generated from a v1.13 release carries a necessity-2
policy file, and copier.yml lists docs/agent/** in _skip_if_exists, so an
update keeps that policy file while replacing the program with the frozen
content. After such an update the policy can no longer be read (Issue #290).

This script runs as a Copier pre-update migration. It reads the destination
project's actual policy file and fails, before any update diff is applied,
when the policy generation is one the incoming program cannot read. It never
writes to the destination.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


POLICY_RELATIVE = Path("docs/agent/delegation-policy.json")

# The generations the incoming (frozen) program accepts. These values mirror
# the acceptance check in the v1.12.0 execution-state core: schema_version
# must be the integer 1 and policy_version must be necessity-1.
ACCEPTED_SCHEMA_VERSION = 1
ACCEPTED_POLICY_VERSION = "necessity-1"


def read_policy(destination: Path) -> tuple[str, Any]:
    """Return (state, value) for the destination policy file.

    state is "missing", "unreadable", or "read". value is the parsed JSON
    when state is "read", otherwise the error text.
    """
    path = destination / POLICY_RELATIVE
    if not path.is_file():
        return "missing", None
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return "unreadable", str(exc)
    try:
        return "read", json.loads(raw)
    except json.JSONDecodeError as exc:
        return "unreadable", str(exc)


def describe_policy(value: Any) -> str:
    if not isinstance(value, dict):
        return "the policy file does not contain a JSON object"
    schema_version = value.get("schema_version")
    policy_version = value.get("policy_version")
    return (
        f"schema_version={schema_version!r}, policy_version={policy_version!r}"
    )


def policy_is_accepted(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    schema_version = value.get("schema_version")
    # bool is a subclass of int; the frozen reader requires an exact int.
    if type(schema_version) is not int or schema_version != ACCEPTED_SCHEMA_VERSION:
        return False
    return value.get("policy_version") == ACCEPTED_POLICY_VERSION


def stop(reason_lines: list[str]) -> int:
    print("copier update stopped before any change was applied.", file=sys.stderr)
    for line in reason_lines:
        print(line, file=sys.stderr)
    print(
        "Do not edit the policy file by hand to work around this stop. "
        "Wait for a template release that can handle this policy generation, "
        "or ask the repository owner how to proceed.",
        file=sys.stderr,
    )
    return 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", type=Path, default=Path.cwd())
    args = parser.parse_args()

    state, value = read_policy(args.destination)
    if state == "missing":
        print(
            json.dumps(
                {"path": POLICY_RELATIVE.as_posix(), "status": "no_policy_file"},
                sort_keys=True,
            )
        )
        return 0
    if state == "unreadable":
        return stop(
            [
                f"reason: the existing policy file ({POLICY_RELATIVE.as_posix()}) "
                f"could not be read as JSON: {value}",
                "The update cannot be checked safely, so it is stopped. "
                "The policy file and every other file were left unchanged.",
            ]
        )
    if policy_is_accepted(value):
        print(
            json.dumps(
                {"path": POLICY_RELATIVE.as_posix(), "status": "accepted"},
                sort_keys=True,
            )
        )
        return 0
    return stop(
        [
            f"reason: the existing policy file ({POLICY_RELATIVE.as_posix()}) has "
            f"{describe_policy(value)}, but the program installed by this update "
            f"only accepts schema_version={ACCEPTED_SCHEMA_VERSION} with "
            f"policy_version={ACCEPTED_POLICY_VERSION}.",
            "The policy file is kept across updates, so updating would leave a "
            "policy the new program refuses to read. The policy file and every "
            "other file were left unchanged.",
        ]
    )


if __name__ == "__main__":
    raise SystemExit(main())
