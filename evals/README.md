# Evaluation definitions

This directory holds the declared inputs of repository-local harness evaluations: benchmark cases, run configurations, environment configurations and experiments.
The tooling is root-only and never ships in the Copier template.
`scripts/agent-eval.py resolve` freezes one experiment before any run, and `scripts/agent-eval.py run` executes its frozen runs once each; the comparison itself stays with `scripts/compare-harness-runs.py` under `docs/agent/SPEC_HARNESS_EVALUATION.md`.

## Layout

```text
evals/
  cases/<suite>/<case-id>/case.json      benchmark case definition
  cases/<suite>/<case-id>/task.md        task given to the evaluated agent
  cases/<suite>/<case-id>/acceptance.md  acceptance text
  cases/<suite>/<case-id>/repository/    fixture tree of the baseline repository
  configurations/<configuration-id>.json run configuration
  environments/<environment-id>.json     environment configuration
  experiments/<experiment-id>.json       experiment definition
  prompts/                               instruction assets named by run configurations
```

Every definition is one JSON object with `schema_version` equal to the integer `1` and exactly the keys listed below.
An unknown or missing key, a repeated JSON key, a non-integer version, an id that differs from its file or directory name, and a file over its size bound are refused.
Ids are 1 to 64 letters, digits, `.`, `_` or `-`, starting with a letter or digit.
A path is repository-relative, normalized and inside `evals/`; an absolute, traversing, symlinked or non-regular path is refused.

## Benchmark case

`case.json` declares `case_id`, `suite`, `category`, `fixture_kind` (`synthetic` or `operational`), `holdout` (`withheld`, `not_used` or `used_for_tuning`), `timeout_seconds` (1 to 7200), `allowed_write_paths`, `protected_paths` and `validation_commands`.

- Write paths are exact paths relative to the fixture repository. A path may not be both allowed and protected.
- `validation_commands` is a list of argv lists, run in the fixture repository root. Every command must exit 0 for the case to pass, and the commands must fail at the baseline. Their canonical digest is the case's `rubric_digest`.
- `task.md` and `acceptance.md` are nonempty UTF-8 text. Their byte digests are the case's `task_digest` and `acceptance_digest`.
- `repository/` holds at most 256 regular files, 1 MiB each and 8 MiB in total, and at most 512 files and directories together. Symlinks, special files and `.git` components are refused.

The baseline repository is built from `repository/` alone as a bare SHA-256 Git repository with one commit on `baseline`.
Its author, committer, timestamp, message and file mode `100644` are fixed, so the same tree always yields the same commit and one changed byte yields another.
The commit does not depend on this repository's history, the host clock, the umask or file modes.
`repository_baseline` is `sha256:<commit id>`.

## Run configuration

A run configuration declares `configuration_id`, `backend`, `runtime` (`cli_version` and `tool_versions`), `model`, `reasoning` (`supported` and `effort`, which is null when reasoning is unsupported), `instruction_assets`, `harness_profile_selection`, `context_policy`, `tool_policy`, `subagent_topology` and `environment_id`.

- `instruction_assets` lists one to sixteen files under `evals/`, each bound by its byte digest.
- `harness_profile_selection` is null or `{"path": ...}` naming either the repository's `docs/agent/harness-profile.json` or a selection document under `evals/`. `scripts/check-harness-profile.py`'s own parser checks the selection and resolves it against `docs/agent/harness-instructions.json`, exactly as its `check` command does, so an invalid, unknown or drifted selection is refused. The resolved record binds the selection and catalog digests and the selected revisions, and every selected asset joins `instruction_asset_digests`. Harness Profile meaning stays with `docs/agent/SPEC_HARNESS_PROFILES.md`.
- At resolve time the configuration becomes the schema-2 comparison `dimensions`, with the byte digest of `docs/agent/capability-registry.json` as `capability_registry_digest` and the byte digest of its environment file as `environment_configuration_digest`. Two configurations that differ only in `configuration_id` have identical dimensions and one `configuration_digest`.

## Environment configuration

An environment declares `environment_id`, `sandbox`, `network`, `cache_policy`, `cpu_limit` and `memory_limit`.
Phase 1 admits only `bubblewrap`, the network modes `none` and `shared_for_provider`, the `cold` cache policy and `uncontrolled` CPU and memory.
`shared_for_provider` means the evaluated process shares the host network namespace so that it can reach its model provider; no other part of an evaluation, such as resolve or a verifier, is given network access. The run section states what sharing that namespace exposes.
`uncontrolled` states that no limit is applied, rather than leaving the limit implied.
Randomized ordering, cgroup limits and warm caches are not available in Phase 1.

## Experiment

An experiment declares `experiment_id`, `invariant`, `authority`, `cases` (as `<suite>/<case-id>`), `configurations` (two to eight ids), `comparisons` (`comparison_id`, `baseline` and `candidate`), `repetitions`, `ordering` (`declared` or `balanced`), `budget` (`max_total_runs` and `max_elapsed_seconds`), `human_intervention_rule` and `decision_limits`.
All cases of one experiment must share one holdout status, which becomes the protocol's `holdout_status`.

## Resolve

```sh
python3 scripts/agent-eval.py resolve evals/experiments/<experiment-id>.json
```

Resolve checks every definition, reference and bound before its first write, then writes exactly three records under `.agent-artifacts/evaluations/<experiment-id>/`:

- `protocol.json`: the schema-2 comparison protocol. Resolve refuses to finish unless the comparison command's own protocol parser accepts it. Phase 1 protocols declare no ordering evidence, so the comparison command withholds every empirical recommendation for a resolved experiment.
- `matrix.json`: every case, configuration and repetition cell in execution order, with its run id (`run-001`, `run-002`, ... by execution position), baseline and configuration digest, plus the run count and the limits it was checked against.
- `experiment.json`: the digests of the experiment, every case definition, task, acceptance text, validation command list and fixture tree, every run configuration and instruction asset, the capability registry, every environment, the comparison command, and the protocol and matrix records.

Declared ordering runs the configurations in declared order for every case of every repetition. Balanced ordering rotates that order by one per repetition, so with two configurations the one that runs first alternates.

Resolve refuses before writing anything when the run count exceeds `max_total_runs`, when the sum of case timeouts over all runs exceeds `max_elapsed_seconds`, or when one comparison invocation could not hold the experiment.
That invocation takes the protocol, one observation per run and four evidence files per run (events, candidate patch, execution record and validation record), within the comparison command's 64-file and 256-observation limits, so one experiment holds at most 12 runs.

An existing experiment directory is refused; a changed definition needs a new experiment id.
Resolve launches no model, opens no network socket and writes no Python bytecode cache. Its only subprocess is Git with no system or user configuration, working inside the experiment directory, and the repository tree is unchanged afterwards.

## Run

```sh
python3 scripts/agent-eval.py run evals/experiments/<experiment-id>.json [--codex-bin codex] [--bwrap-bin bwrap]
```

Run reads the resolved records under `.agent-artifacts/evaluations/<experiment-id>/` and first rechecks them against the current files.
It copies `evals/`, `docs/agent/` and any selected Harness Profile asset into a private temporary root, resolves the experiment there again at its recorded freeze time, and requires `experiment.json`, `protocol.json` and `matrix.json` to equal that fresh resolve byte for byte.
A changed case, run configuration, instruction asset, environment, capability registry or experiment, and a rewritten record, protocol or matrix, even one whose digest was updated in `experiment.json`, each refuse the whole experiment before a run starts; a changed definition needs a new experiment id.
Run also refuses before any run when `runs/` already exists, when a configuration declares a policy it does not implement (backend `codex`, context policy `task_frame_then_case_task`, tool policy `codex_exec_workspace_write`, subagent topology `single_agent`, a declared reasoning effort and a cold Bubblewrap environment), or when Bubblewrap, Codex or the Codex `auth.json` is unavailable or the Codex installation cannot be mounted safely.

It then executes every matrix run once, in frozen order, and never retries one or falls back to another model:

1. It rebuilds the case baseline from `repository/`, refuses it unless it is the frozen commit, and clones it into a fresh fixture repository in a new temporary directory outside the repository.
2. It runs `codex --version` in a separate network-less sandbox and keeps the reported version. The same probe runs once before the first run, and a Codex that reports no version there refuses the experiment before `runs/` exists.
3. It launches the argv that `CodexBackend.command` returns with `json_events` set, under Bubblewrap from an empty root. Only the writable fixture clone, the run scratch and the read-only system and Codex installation directories are mounted. HOME, TMPDIR, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME`, `XDG_STATE_HOME`, `XDG_DATA_HOME`, `PYTHONPYCACHEPREFIX` and `CODEX_HOME` point inside the scratch, PATH and the locale are the only host values, and a copy of `auth.json` in the scratch `CODEX_HOME` is the only credential. The network is shared only when the environment declares `shared_for_provider`. The prompt, on stdin, is the instruction assets, any selected Harness Profile assets and then the case task.
4. The case timeout bounds the run. Reaching it kills the process group and records `timed_out` with the elapsed seconds; Bubblewrap's PID namespace ends every process the run started.
5. It classifies the outcome from the exit status and the events, in this order: the case timeout is `timed_out`; exit 0 with `turn.completed`, no `turn.failed` and complete output is `completed`; an `error` or `turn.failed` event that reports a named model, quoted or shaped like a model identifier, as unsupported, unavailable, missing or inaccessible, or carries `model_not_found`, is `model_unavailable`, while stream or provider trouble that merely mentions a model is not; and everything else is `failed`. Every outcome keeps its run record.
6. It reads the working tree the agent left without its `.git` directory and without following links, builds that tree in the parent-built bare baseline repository with no Git configuration, and diffs it against the baseline. Nothing the agent writes into its Git configuration or attributes runs or changes the patch, and new, deleted, executable and symlinked files are included.
7. It removes the clone and scratch.

A harness failure stops the command with the runs recorded so far kept; because `runs/` then exists, the experiment is not run again. Harness failures are Git failing, Bubblewrap failing before Codex starts (no event and a `bwrap:` error), a clone or scratch that cannot be removed, evidence that cannot be written, and a run in which Codex replaced its staged credential. That last run is recorded first; the command then stops, because every later run would stage a credential the provider may have invalidated. Refresh the host Codex login shortly before an experiment, so that no run needs to refresh it.

Each run keeps exactly these files under `runs/<run-id>/`, each below 8 MiB:

- `events.jsonl`: the Codex JSONL events in whole lines, at most 7 MiB captured; more stops the run as `failed` with `events_over_limit`. An unterminated last line is dropped, and the outcome and telemetry read exactly the retained events.
- `stderr.txt`: the first 64 KiB of stderr, in whole lines.
- `candidate.patch`: the binary Git patch against the baseline, holding every file the agent left, including files its own `.gitignore` names and tool caches it wrote into the clone. When no applying, credential-free patch can be built, the file holds the single line `agent-eval: candidate patch not collected: <reason>`, which is no valid patch, and `execution.json` records `not_collected` with that reason: special files, unreadable directories, names Git cannot store, too many or too large entries, a baseline file the change touches or the patch text holding a credential (`baseline_file_holds_credential`, `patch_holds_credential`), a touched path holding a credential (`path_holds_credential`), or a patch of 8 MiB or more.
- `redaction-report.json`: what was excluded, how many staged, refreshed and credential-shaped values were replaced in each artifact, and `redaction_status: pending_review`.
- `execution.json`: the run identity, frozen digests, outcome and reason, exit status, the exact argv, the environment variable names and network mode, the telemetry, the digest and size of every other artifact over its persisted bytes, and the teardown result.

Before anything is persisted, every nonempty string value of the staged `auth.json`, every value Codex refreshed at the same key in the file it leaves in its place, when it has the staged value's shape, and every known credential shape, such as `sk-`, GitHub and Slack tokens, AWS access keys, JWTs, bearer tokens and private keys, is replaced with `[REDACTED]` in events, stderr, and the bytes and link texts of every changed candidate file before the patch is built, so neither a text nor a binary patch carries them. The patch must still apply to the frozen baseline, so it is never rewritten after it is built; a patch that would carry a credential is recorded as `not_collected` instead, and unchanged baseline files are never rewritten. A run whose artifacts would still hold a credential keeps nothing and stops the command. An `auth.json` holding a string value shorter than 4 bytes, one the marker contains, or one that JSON escaping changes refuses the experiment before any run, because such a value cannot be replaced reliably without rewriting unrelated evidence; every accepted value is then found by its raw bytes however deeply events quote it.
The clone and the scratch holding the staged credential are removed before any evidence is written, by an iterative walk that neither deep nesting nor unreadable directories can stop. A run whose clone or scratch still cannot be removed keeps no evidence and stops the command, naming the directory to remove.

Telemetry keeps only what the run observed. Elapsed seconds run from process start to exit. Input, cached input, output and reasoning tokens come only from `turn.completed` usage with provenance `provider`, and are never derived from bytes. Agent-message and command counts come from `item.completed` events, the CLI version from `codex --version`, and the model only from an event that names it. Everything else, including the model when no event names it, reasoning settings, instruction loading, billed cost and human interventions, is `not_observed`.

Isolation limits: the sandbox shares the host kernel and, with `shared_for_provider`, the host network, so the evaluated process can reach any network address, not only its provider, and any host abstract-namespace UNIX socket, such as a desktop X11 display socket; run shared-network experiments on a host without such sockets. CPU, memory and disk use are uncontrolled: the clone and scratch live in the host temporary directory, and the sandbox root is a memory-backed tmpfs. The Codex installation prefix, the nearest ancestor of the resolved executable that holds `bin/` and `lib/`, is mounted read-only. A prefix that contains HOME, the host `CODEX_HOME`, the repository, the run directories, the host XDG configuration, cache, state or data directory, or `.ssh`, `.gnupg`, `.aws`, `.docker` or `.kube` below HOME is refused before any run; an executable without such a prefix is copied into the run scratch instead. Credential shapes are recognized by pattern, so a secret that is neither staged nor shaped like a known credential is not redacted and the report stays `pending_review`. Events are what Codex writes to its standard output, and a process the agent starts runs as the same user in the same PID namespace, so it can write to that stream through `/proc`; token counts are read only from provider usage reported in those events, but the events themselves are not tamper-proof evidence.

## Development suite

`coding-core-dev` holds two synthetic cases, `small-fix` and `cross-file-change`, both marked `used_for_tuning`.
`codex-current` declares Codex with `gpt-5.6-terra` at medium reasoning in `bwrap-default`, and `codex-current-replica` differs from it only in `configuration_id`.
`codex-replication-dev` compares the two as a replication over both cases and two repetitions in balanced order, eight runs in total.
Its comparisons demonstrate tool behavior only and never support a recommendation.
