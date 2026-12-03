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

`verify` decides each recorded run's acceptance itself by applying its
candidate patch to the frozen baseline in a fresh network-less,
credential-free sandbox, and writes one schema-2 run observation per run.
For tagged read-only cases, run mounts sources immutable and retains a bounded
answer; verify grades facts from frozen gold and parent process/source evidence
without applying a patch or executing candidate validation commands. Compare
rederives that grading before accepting its observation.
`compare` passes the protocol, every observation and every evidence file to the
existing comparison command and prints its report unchanged.
`declare-tuning-use` emits only an explicit operator declaration about an
identified frozen run, preserving prior selected declarations without changing
source, historical records or execution authority.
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
from project_workflow import agent_eval_verification as verification  # noqa: E402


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
    run.add_argument("--opencode-bin", type=Path, help="independently approved OpenCode 2 executable")
    run.add_argument("--opencode-sha256", help="sha256:<digest> of the approved executable")
    run.add_argument("--credential-env", default="OPENCODE_API_KEY", help="parent-held credential environment variable name")
    run.add_argument("--provider-configured", action="store_true", help="parent confirmed authentication in this exact Go call context")
    run.add_argument("--task-authorized", action="store_true", help="current user request authorizes every frozen Go operation and payload")
    run.add_argument("--bwrap-bin", default="bwrap", help="Bubblewrap executable (default: bwrap on PATH)")
    verify = commands.add_parser(
        "verify",
        help="decide every recorded run's acceptance in a fresh sandbox and write its observation",
    )
    verify.add_argument("experiment", help="evals/experiments/<experiment-id>.json, already run")
    verify.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root that holds evals/ and the run records (default: this repository)",
    )
    verify.add_argument("--bwrap-bin", default="bwrap", help="Bubblewrap executable (default: bwrap on PATH)")
    compare = commands.add_parser(
        "compare",
        help="report the verified observations with the existing comparison command",
    )
    compare.add_argument("experiment", help="evals/experiments/<experiment-id>.json, already verified")
    compare.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository root that holds evals/ and the observations (default: this repository)",
    )
    compare.add_argument("--format", choices=("text", "json"), default="text", help="report format (default: text)")
    compare.add_argument("--evaluation-classes", action="store_true", help="show same-run static/dynamic evidence with the unchanged aggregate comparison")
    declare = commands.add_parser(
        "declare-tuning-use", help="emit an offline operator declaration for one recorded frozen run",
    )
    declare.add_argument("experiment", help="evals/experiments/<experiment-id>.json, already run")
    declare.add_argument("--run-id", required=True, help="run_id from the frozen matrix")
    declare.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1],
        help="repository root holding the current frozen experiment and execution record",
    )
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
            args.root, args.experiment, codex_bin=args.codex_bin, bwrap_bin=args.bwrap_bin, opencode_bin=args.opencode_bin, opencode_sha256=args.opencode_sha256, credential_env=args.credential_env, provider_configured=args.provider_configured, task_authorized=args.task_authorized, report=report_run
        )
    except (execution.ExecutionError, definitions.DefinitionError) as exc:
        print(f"agent-eval run failed: {exc}", file=sys.stderr)
        return 1
    outcomes = {name: sum(1 for record in records if record["outcome"] == name) for name in execution.OUTCOMES}
    print("runs: " + ", ".join(f"{name} {count}" for name, count in outcomes.items()))
    return 0


def report_verification(result: dict) -> None:
    run = result["run"]
    validation = result["validation"]
    print(
        f"{run['run_id']} {run['case_id']} {run['configuration_id']}: "
        f"{validation['acceptance_result']} ({validation['acceptance_reason']}"
        + (", critical violation" if validation["critical_violation"] else "")
        + ")",
        flush=True,
    )


def verify_command(args: argparse.Namespace) -> int:
    try:
        summary = verification.verify_experiment(
            args.root, args.experiment, bwrap_bin=args.bwrap_bin, report=report_verification
        )
    except (execution.ExecutionError, definitions.DefinitionError) as exc:
        print(f"agent-eval verify failed: {exc}", file=sys.stderr)
        return 1
    results = [item["validation"]["acceptance_result"] for item in summary["verified"]]
    print(f"verified: pass {results.count('pass')}, fail {results.count('fail')}")
    for label, key in (("already verified", "already_verified"), ("not recorded", "not_recorded")):
        if summary[key]:
            print(f"{label}: " + ", ".join(summary[key]))
    return 0


def compare_command(args: argparse.Namespace) -> int:
    try:
        result = verification.compare_experiment(
            args.root, args.experiment, output_format=args.format, evaluation_classes=args.evaluation_classes)
    except (execution.ExecutionError, definitions.DefinitionError) as exc:
        print(f"agent-eval compare failed: {exc}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(result.stdout)
    sys.stdout.flush()
    sys.stderr.buffer.write(result.stderr)
    sys.stderr.flush()
    return result.returncode


def declare_tuning_use_command(args: argparse.Namespace) -> int:
    try:
        result = execution.declare_tuning_use(args.root, args.experiment, args.run_id)
    except (execution.ExecutionError, definitions.DefinitionError) as exc:
        print(f"agent-eval declare-tuning-use failed: {exc}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(result)
    sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.command == "declare-tuning-use":
        return declare_tuning_use_command(args)
    if args.command == "run":
        return run_command(args)
    if args.command == "verify":
        return verify_command(args)
    if args.command == "compare":
        return compare_command(args)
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
