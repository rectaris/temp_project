#!/usr/bin/env python3
"""Freeze repository-local evaluation experiments and execute their runs.

`resolve` reads one experiment definition under `evals/experiments/`, binds the
digest of every case, run configuration, instruction asset, capability
registry and environment it uses, and writes the resolved experiment record,
the schema-2 comparison protocol and the run matrix under
`.agent-artifacts/evaluations/<experiment-id>/`. It launches no model and opens
no network socket.

`run` rechecks those digests against the current files and executes every
frozen run once, in frozen order, with Codex under Bubblewrap in a fresh
fixture repository, keeping bounded, redacted evidence under `runs/<run-id>/`.
This command is root-only and never ships in the template.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

# Resolve writes only inside its experiment directory, so importing this
# command's own modules must not leave bytecode caches in the checkout.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from project_workflow import agent_eval_definitions as definitions  # noqa: E402
from project_workflow import agent_eval_execution as execution  # noqa: E402


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    resolve = commands.add_parser(
        "resolve",
        help="freeze one experiment's digests, comparison protocol and run matrix",
    )
    resolve.add_argument("experiment", help="evals/experiments/<experiment-id>.json")
    resolve.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root that holds evals/ (default: this repository)",
    )
    run = commands.add_parser(
        "run",
        help="execute every frozen run of a resolved experiment once, in frozen order",
    )
    run.add_argument("experiment", help="evals/experiments/<experiment-id>.json, already resolved")
    run.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root that holds evals/ and the resolved experiment (default: this repository)",
    )
    run.add_argument("--codex-bin", default="codex", help="Codex CLI executable (default: codex on PATH)")
    run.add_argument("--bwrap-bin", default="bwrap", help="Bubblewrap executable (default: bwrap on PATH)")
    return parser.parse_args(argv)


def report_run(record: dict) -> None:
    elapsed = record["telemetry"]["elapsed_seconds"]["value"]
    print(
        f"{record['run_id']} {record['case_id']} {record['configuration_id']}: "
        f"{record['outcome']} ({record['outcome_reason']}, {elapsed:.1f} s)",
        flush=True,
    )


def run_command(args: argparse.Namespace) -> int:
    try:
        records = execution.run_experiment(
            args.root, args.experiment, codex_bin=args.codex_bin, bwrap_bin=args.bwrap_bin, report=report_run
        )
    except (execution.ExecutionError, definitions.DefinitionError) as exc:
        print(f"agent-eval run failed: {exc}", file=sys.stderr)
        return 1
    outcomes = {name: sum(1 for record in records if record["outcome"] == name) for name in execution.OUTCOMES}
    print("runs: " + ", ".join(f"{name} {count}" for name, count in outcomes.items()))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.command == "run":
        return run_command(args)
    try:
        record = definitions.resolve_experiment(args.root, args.experiment)
    except definitions.DefinitionError as exc:
        print(f"agent-eval resolve failed: {exc}", file=sys.stderr)
        return 1
    print(f"experiment: {record['experiment_id']}")
    print(f"runs: {record['run_count']} ({record['ordering']} ordering)")
    print(f"protocol: {record['protocol']['digest']}")
    print(f"matrix: {record['matrix']['digest']}")
    print(f"output: {record['output_directory']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
