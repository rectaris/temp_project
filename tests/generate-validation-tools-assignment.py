#!/usr/bin/env python3
"""Generate the validation-tools shard assignment table.

The assignment is generated only when timings are re-measured; CI never
generates it. CI reads the committed table
(tests/validation-tools-assignment.json) through
tests/validation-tools-shard.py.

Input is a timings file in the format produced by the Issue #141
measurement run: a JSON list of {"id": <test id>, "seconds": <float>}
entries. Assignment uses LPT (longest processing time first): units are
placed, heaviest first, onto the currently lightest shard. Ties are
broken by test ID (and by shard number), so the same input always
produces the same table.

Methods in a split-prohibition group are placed as one unit: they share
a code path that writes directly into the account-wide parent-custody
state directory, and the D-5 follow-through record names this family as
corrupting under parallel local processes. The group therefore stays in
one shard, in aggregate enumeration order (the runner always executes
in that order). See STAGE0 for Issue #141 for the determination.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SPLIT_PROHIBITION_GROUPS: list[dict] = [
    {
        "name": "execution-state-core-composition",
        "methods": [
            "validation_tools.execution_state_core.NecessityExecutionTest.test_generated_versioned_repair_rebind_maintenance_pin_composition",
            "validation_tools.execution_state_core.NecessityExecutionTest.test_retirement_successor_advancement_from_maintenance_resume",
            "validation_tools.execution_state_core.NecessityExecutionTest.test_retirement_successor_inherits_maintenance_correspondence",
            "validation_tools.execution_state_core.NecessityExecutionTest.test_versioned_accepted_history_survives_descendant_pin",
            "validation_tools.execution_state_core.NecessityExecutionTest.test_versioned_checked_resumed_repair_preserves_original_source",
            "validation_tools.execution_state_core.NecessityExecutionTest.test_versioned_repair_rebind_maintenance_pin_composition",
        ],
    }
]


def build_units(timings: dict[str, float]) -> list[dict]:
    grouped: set[str] = set()
    units: list[dict] = []
    for group in SPLIT_PROHIBITION_GROUPS:
        members = sorted(group["methods"])
        missing = [m for m in members if m not in timings]
        if missing:
            raise SystemExit(
                "split-prohibition group "
                f"{group['name']} names methods missing from the timings: {missing}"
            )
        grouped.update(members)
        units.append(
            {
                "key": members[0],
                "weight": sum(timings[m] for m in members),
                "methods": members,
                "group": group["name"],
            }
        )
    for test_id, seconds in timings.items():
        if test_id not in grouped:
            units.append(
                {"key": test_id, "weight": seconds, "methods": [test_id], "group": None}
            )
    return units


def assign(timings: dict[str, float], shard_count: int) -> list[dict]:
    shards = [f"shard-{i + 1}" for i in range(shard_count)]
    totals = {name: 0.0 for name in shards}
    entries: list[dict] = []
    units = build_units(timings)
    units.sort(key=lambda unit: (-unit["weight"], unit["key"]))
    for unit in units:
        target = min(shards, key=lambda name: (totals[name], name))
        totals[target] += unit["weight"]
        for method in unit["methods"]:
            entry = {
                "id": method,
                "seconds": round(timings[method], 3),
                "shard": target,
            }
            if unit["group"] is not None:
                entry["group"] = unit["group"]
            entries.append(entry)
    entries.sort(key=lambda entry: entry["id"])
    return entries


def render(entries: list[dict], header: dict) -> str:
    lines = ["{"]
    lines.append(f"  \"header\": {json.dumps(header, indent=2, sort_keys=True)},")
    lines.append('  "entries": [')
    body = ",\n".join(
        "    " + json.dumps(entry, sort_keys=True) for entry in entries
    )
    lines.append(body)
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timings", required=True, help="methods.json from a measurement run")
    parser.add_argument("--shards", type=int, default=6)
    parser.add_argument("--source-run", required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument(
        "--output",
        default=str(Path(__file__).with_name("validation-tools-assignment.json")),
    )
    args = parser.parse_args(argv)

    raw = json.loads(Path(args.timings).read_text(encoding="utf-8"))
    timings: dict[str, float] = {}
    for row in raw:
        if row["id"] in timings:
            raise SystemExit(f"duplicate test id in timings: {row['id']}")
        timings[row["id"]] = float(row["seconds"])

    entries = assign(timings, args.shards)
    shard_names = [f"shard-{i + 1}" for i in range(args.shards)]
    per_shard: dict[str, dict] = {}
    for name in shard_names:
        members = [e for e in entries if e["shard"] == name]
        per_shard[name] = {
            "count": len(members),
            "seconds": round(sum(e["seconds"] for e in members), 3),
        }
    header = {
        "generated_by": "tests/generate-validation-tools-assignment.py",
        "shard_count": args.shards,
        "shards": per_shard,
        "source_commit": args.source_commit,
        "source_run": args.source_run,
        "split_prohibition_groups": [
            {"methods": sorted(g["methods"]), "name": g["name"]}
            for g in SPLIT_PROHIBITION_GROUPS
        ],
        "total_count": len(entries),
        "total_seconds": round(sum(e["seconds"] for e in entries), 3),
    }
    Path(args.output).write_text(render(entries, header), encoding="utf-8")
    print(f"wrote {args.output}: {len(entries)} methods into {args.shards} shards")
    for name in shard_names:
        print(f"  {name}: {per_shard[name]['count']} methods, {per_shard[name]['seconds']}s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
