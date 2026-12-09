#!/usr/bin/env python3
"""Normalize rendered executable modes in a generated project.

Copier creates rendered files through the caller's umask, so a template file
recorded as mode 100755 can land as 0775 or 0770 in the destination. Git
silently ignores a non-executable hook, and the shipped completion surfaces
require the pre-commit hook to be exactly 0755. This task runs after every
copy and update and restores the recorded mode for each rendered file whose
template source carries an executable bit.
"""

from __future__ import annotations

import argparse
import os
import stat
import sys
from pathlib import Path


def rendered_executables(template: Path) -> list[Path]:
    """Return template-relative paths whose source carries an executable bit."""

    selected = []
    for directory, _subdirectories, names in os.walk(template):
        for name in names:
            source = Path(directory) / name
            if source.is_symlink() or not source.is_file():
                continue
            if not stat.S_IMODE(source.stat().st_mode) & 0o111:
                continue
            relative = source.relative_to(template)
            if relative.suffix == ".jinja":
                relative = relative.with_suffix("")
            selected.append(relative)
    return sorted(selected)


def normalize(destination: Path) -> int:
    template = Path(__file__).resolve().parents[1] / "template"
    if not template.is_dir():
        raise SystemExit(f"template tree is missing: {template}")
    changed = 0
    for relative in rendered_executables(template):
        target = destination / relative
        if target.is_symlink() or not target.is_file():
            continue
        if stat.S_IMODE(target.stat().st_mode) != 0o755:
            target.chmod(0o755)
            changed += 1
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args(argv)
    destination = args.destination.resolve()
    if not destination.is_dir():
        print(f"generated destination is missing: {destination}", file=sys.stderr)
        return 1
    normalize(destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
