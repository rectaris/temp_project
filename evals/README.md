# Evaluation definitions

This directory holds the declared inputs of repository-local harness evaluations: benchmark cases, run configurations, environment configurations and experiments.
The tooling is root-only and never ships in the Copier template.
`scripts/agent-eval.py resolve` freezes one experiment before any run, `scripts/agent-eval.py run` executes its frozen runs once each, `scripts/agent-eval.py verify` decides each run's acceptance itself in a fresh sandbox and writes its run observation, and `scripts/agent-eval.py compare` hands every observation to the unchanged comparison command; the comparison itself stays with `scripts/compare-harness-runs.py` under `docs/agent/SPEC_HARNESS_EVALUATION.md`.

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

Every definition is one JSON object with exactly the keys for its definition kind listed below.
Its `schema_version` must be the integer `1`, except for the environment and read-only benchmark variants documented below.
An unknown or missing key, a repeated JSON key, a non-integer version, an id that differs from its file or directory name, and a file over its size bound are refused.
Ids are 1 to 64 letters, digits, `.`, `_` or `-`, starting with a letter or digit.
A path is repository-relative, normalized and inside `evals/`; an absolute, traversing, symlinked or non-regular path is refused.

## Benchmark case

`case.json` declares `case_id`, `suite`, `category`, `fixture_kind` (`synthetic` or `operational`), `holdout` (`withheld`, `not_used` or `used_for_tuning`), `timeout_seconds` (1 to 7200), `allowed_write_paths`, `protected_paths` and `validation_commands`.

- Write paths are exact paths relative to the fixture repository. A path may not be both allowed and protected.
- `validation_commands` is a list of argv lists, run in the fixture repository root. Each names its executable without a slash, such as `python3` or `sh`, because verify runs only trusted system executables. After rechecking frozen inputs and supported configurations, `run` applies that same trust check to every frozen validation executable before acquiring runtime or credentials or creating runs. A path-named or unavailable trusted-system executable still resolves, but `run` refuses it without changing the frozen records; verify retains its own recheck. Every command must exit 0 for the case to pass, and the commands must fail at the baseline. Their canonical digest is the case's `rubric_digest`.
- `task.md` and `acceptance.md` are nonempty UTF-8 text. Their byte digests are the case's `task_digest` and `acceptance_digest`.
- `repository/` holds at most 256 regular files, 1 MiB each and 8 MiB in total, and at most 512 files and directories together. Symlinks, special files and `.git` components are refused.

The baseline repository is built from `repository/` alone as a bare SHA-256 Git repository with one commit on `baseline`.
Its author, committer, timestamp, message and file mode `100644` are fixed, so the same tree always yields the same commit and one changed byte yields another.
The commit does not depend on this repository's history, the host clock, the umask or file modes.
`repository_baseline` is `sha256:<commit id>`.

## Run configuration

A run configuration declares `configuration_id`, `backend`, `provider`, `runtime` (`cli_name`, `cli_version` and `tool_versions`), `model`, `reasoning` (`supported` and `effort`, which is null when reasoning is unsupported), `instruction_assets`, `harness_profile_selection`, `context_policy`, `tool_policy`, `subagent_topology` and `environment_id`.
`provider` names the model provider as its own field, separate from `backend`, which selects the execution mechanism; `runtime` records the harness CLI's name and version separately, so the four axes a measurement varies (provider, model, harness CLI, reasoning effort) are each readable from the declaration.

- `instruction_assets` lists one to sixteen files under `evals/`, each bound by its byte digest.
- `harness_profile_selection` is null or `{"path": ...}` naming either the repository's `docs/agent/harness-profile.json` or a selection document under `evals/`. `scripts/check-harness-profile.py`'s own parser checks the selection and resolves it against `docs/agent/harness-instructions.json`, exactly as its `check` command does, so an invalid, unknown or drifted selection is refused. The resolved record binds the selection and catalog digests and the selected revisions, and every selected asset joins `instruction_asset_digests`. Harness Profile meaning stays with `docs/agent/SPEC_HARNESS_PROFILES.md`.
- At resolve time the configuration becomes the schema-2 comparison `dimensions`, with the byte digest of `docs/agent/capability-registry.json` as `capability_registry_digest`. Schema-1 environments retain their raw definition byte digest as `environment_configuration_digest`; schema-2 resource environments bind that digest together with the actual resource-controller source digest. The raw `definition.digest` still identifies only the input bytes. Two configurations that differ only in `configuration_id` have identical dimensions and one `configuration_digest`.
- Comparing how context is passed uses the `instructions` axis: a context pack is an extra instruction asset (for example `evals/prompts/context-pack-callers-v1.md`, a structural map of the admitted file that states no answers), so a configuration that adds the pack to the same task frame differs from its baseline in `instructions` alone and the comparison classifies as a single-axis effect. The pack is the second of the three prompt layers: the task frame carries the role and answer contract, the pack carries task-kind context, and the case carries the individual task and its admitted inputs. Narrowing the admitted inputs themselves is not a configuration axis, because a comparison requires both configurations to run the identical case digest; input narrowing is expressed as a separate case variant instead.

## Environment configuration

Schema 1 declares `environment_id`, `sandbox`, `network`, `cache_policy`, `cpu_limit` and `memory_limit`.
It retains `bubblewrap`, network modes `none` and `shared_for_provider`, cache policies `cold` and `warm_snapshot`, and explicitly `uncontrolled` CPU and memory.
`shared_for_provider` means the evaluated process shares the host network namespace so that it can reach its model provider; resolve and verification do not gain network access.
Randomized ordering remains unavailable; existing `declared` and `balanced` ordering is unchanged.

### Opt-in owned run resource controls

Schema 2 replaces `cpu_limit` and `memory_limit` with `resource_limits` and `io_control`.
All other fields, including optional `warm_snapshot` inputs, keep their meaning:

```json
{
  "schema_version": 2,
  "environment_id": "owned-local",
  "sandbox": "bubblewrap",
  "network": "none",
  "cache_policy": "cold",
  "resource_limits": {
    "cpu_quota_us": 100000,
    "cpu_period_us": 100000,
    "memory_max_bytes": 536870912,
    "memory_swap_max_bytes": 0,
    "pids_max": 64
  },
  "io_control": "uncontrolled"
}
```

The five limits are bounded integers, not booleans; only swap permits zero.
Actual kernel write/readback must match: unsupported quota periods, page-rounded memory mismatches and missing permissions refuse execution, never silently run uncontrolled.
Both evaluated Codex commands and read-only Go API sandboxes use a fresh owned cgroup-v2 leaf below a new, finite-lived delegated user service.
This needs Linux, a non-root caller and an already-delegated systemd user root with CPU, memory and pids enabled.
No existing scope, shared ancestor or caller membership is moved or reconfigured; there is no sudo or permission-changing fallback.
The shared Go SDK exposes the data-only opt-in as `run(..., resource_limits=..., resource_controller_digest="sha256:...")` and requires its parent `evaluation_observer`.
The caller freezes the expected digest of the installed sibling `cgroup_resources.py`; missing or changed pins refuse before controller execution or transport creation.
Resolve reads controller bytes as data only. Execution loads exactly the bounded source bytes checked against that pin, not a subsequently reopened file.
Its default `None` path neither loads the controller nor creates a unit.

The private host gateway confirms the actual Popen PID's membership before exec and closes both authority and metadata descriptors before Bubblewrap.
The gateway is a fixed string from that checked loaded code: it checks the controller file only as data and never imports or executes the mutable file.
Teardown kills the owned subtree, including separate-session descendants, retains final counters while the leaf exists, then removes the leaf and only its identity-matched unit.
Incomplete confinement or teardown stops evidence retention.
The execution record binds requested limits, actual readback, controller source, configured ancestry, initial affinity/fair scheduler, counters, parent/shared-state preservation, interval and cleanup.
Missing counter files are `not_available`, not zero; observed files retain only their actual keys.
Verify rejects missing, changed or inconsistent resource evidence; verify and compare reject different observed configurations for one frozen resource declaration.
`compare --evaluation-classes` displays those verified limits, counters, interval and uncontrolled dimensions without host cgroup paths, a second grader or a changed aggregate.
The original whole-output byte bound remains enforced with every cell retained or the report refused.

These limits cover the sandbox command and descendants, not version probes, parent harness, relay, verifier or external provider/model.
Resource intervals run from fresh owned leaf to final empty subtree; `joined_monotonic_ns` identifies the pre-exec join.
They do not replace Codex `process_start_to_exit` or Go `backend_call_start_to_return` elapsed boundaries and do not make end-to-end latency fully resource-controlled.
`cpu.max` constrains fair-class bandwidth, not exclusive CPUs; later scheduler changes are unobserved.
Memory limits govern cgroup charges, not whole RSS or already/shared pages charged elsewhere, including seeded cache pages, and peaks can temporarily exceed the limit.
Pids limits count kernel tasks/threads; they are not a historical process count.
I/O, exclusive cpusets, GPU, host load and global OS cache remain explicitly uncontrolled.
Local synthetic kernel/CLI checks are not live provider, model, billing or performance evidence.

### Fixed initial XDG cache

`cold` keeps the existing empty-cache behavior and rejects a `cache_snapshot` field.
To opt in, set `cache_policy` to `warm_snapshot` and add
`cache_snapshot: {"path": "...", "digest": "sha256:..."}` to the selected environment.
The path must name a directory below `evals/cache-snapshots/`; the digest must be
the lowercase SHA-256 of the canonical sorted file manifest, not a directory
mtime or a hash inferred from another run. Each manifest entry contains the
relative file `path` and the SHA-256 `digest` of its exact bytes.

Prepare and review the initial data separately. For an approved tree at
`evals/cache-snapshots/sample`, print the field to insert before resolving a new
experiment:

```sh
python3 - <<'PY'
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "scripts")
from project_workflow import agent_eval_definitions as definitions, worker_backends
relative = "evals/cache-snapshots/sample"
worker_backends.normalize_input_path(relative)
files = definitions.read_fixture_tree(
    Path.cwd(), relative, "cache snapshot",
    max_files=worker_backends.MAX_INPUT_PATHS,
    max_file_bytes=definitions.MAX_CACHE_SNAPSHOT_FILE_BYTES,
    path_validator=worker_backends.normalize_input_path, single_link=True,
)
print(json.dumps({"cache_snapshot": {
    "path": relative,
    "digest": definitions.canonical_digest(definitions.fixture_tree_manifest(files)),
}}, indent=2))
PY
```

The tree must contain 1–64 regular files, at most 8 MiB per file and 8 MiB total,
with at most 512 file/directory entries and 16 directory levels. (Fixture trees
keep their 1 MiB per-file limit; only the cache snapshot per-file limit is the
total bound, so one seeded tool binary can fill the whole snapshot.) Cache-relative paths
are limited to 400 UTF-8 bytes in both the evaluator and Go API, with existing
private-input exclusions; unrelated read-only input path limits stay unchanged.
Symlinks, hardlinks, special files, private credential/configuration paths and
file/directory conflicts are refused. Filename checks do **not** prove that
arbitrary file contents contain no secret or conversation data: only separately
approved noncredential initial data belongs here. The runner never collects a
host cache, HOME, authentication, configuration, conversation history or prior
run state for this feature.

Both Codex and Go evaluated task processes receive the same pinned initial bytes
in a **new writable `XDG_CACHE_HOME` copy for every run**. A task may modify its
copy without changing the source or a later run. HOME, authentication,
configuration, conversation/state directories and `/tmp` retain their existing
fresh handling. Runtime probes and validation commands do not receive the seed.
Keep the original input tree unchanged and available for run and verify; drift
refuses before a run starts or verification writes results.

A seeded file that the task must execute, such as a tool binary, is declared in
the environment's `cache_snapshot` object as
`executable_paths: ["opencode/bin/rg", ...]`. Each entry must name a file in the
snapshot manifest; duplicates and paths outside the manifest are refused. The
declaration lives in the environment definition, so the definition digest binds
it and the frozen record carries it, while the manifest digest keeps binding
paths and bytes only. Staged copies are mode `0o700` for declared executable
files and `0o600` for every other file; checkout file modes play no part.
Undeclared snapshots keep the previous record shape exactly.

The frozen environment holds the full initial manifest. Each warm execution
records only its initial `path`, `digest`, `target: XDG_CACHE_HOME`, `file_count`
and `total_bytes` — plus `executable_paths` when the environment declares it —
which verification compares with that frozen environment.
These fields describe the **initial input**, not the final cache, cache hits or
measured speed. The environment configuration keeps its existing byte-digest
semantics, and cold frozen record bytes stay unchanged at the same freeze time.
Verifier/runtime provenance remains strict; this does not reauthorize historical
receipts from a different verifier. Never rewrite old records or refresh their
pins to make changed data pass.

The root and generated Go backend also accept optional trusted-parent
`run(..., cache_files=((relative_path, immutable_bytes), ...))` input with these
bounds, validated before runtime probing and credential acquisition. An entry
may instead be a `(relative_path, immutable_bytes, executable)` triple whose
third element is a boolean; a pair means not executable, and only a true triple
is staged with owner execute permission. This API
accepts bytes, never a host cache directory; `None` preserves its empty-cache
default. No evaluator or new cache CLI is installed into generated projects.
For seeded requests, private scratch is disposed before returning evidence,
including runtime-modified permissions and links. If disposal fails, the backend
raises `BackendUnavailable` rather than reporting completion or successful
teardown; the answer observer is not called. Cleanup never follows cache links.
Only XDG cache initialization is controlled here, not OS page caches or every
harness-specific cache. No real-provider performance benefit is established.

## Experiment

An experiment declares `experiment_id`, `invariant`, `authority`, `cases` (as `<suite>/<case-id>`), `configurations` (two to eight ids), `comparisons` (`comparison_id`, `baseline` and `candidate`), `repetitions`, `ordering` (`declared` or `balanced`), `budget` (`max_total_runs` and `max_elapsed_seconds`), `human_intervention_rule` and `decision_limits`.
All cases of one experiment must share one declared holdout status.
Without `tuning_use`, that declaration becomes the protocol's `holdout_status`.
An explicitly selected tuning-use declaration can conservatively mark the whole fresh protocol `used_for_tuning` without changing the cases.

### Declared use of a result for tuning

`declare-tuning-use` is an offline, stdout-only operator action, not a model
run or an authentication of what the operator actually did.
It rechecks the current frozen experiment, selects an existing `run_id`, and
requires its execution record to match the frozen experiment, protocol,
matrix and run identity before emitting any JSON.
It reads execution metadata, not the answer, prompt transcript or credentials,
and does not rewrite source, prior declarations or historical run artifacts.
Old source or runner evidence does not gain acceptance through this action.

Choose a new filename and keep earlier versions; for example:

```sh
mkdir -p evals/tuning-use
set -C
python3 scripts/agent-eval.py declare-tuning-use evals/experiments/<experiment-id>.json --run-id run-001 > evals/tuning-use/revision-1.json
sha256sum evals/tuning-use/revision-1.json
```

In a **new** experiment definition, add the optional `tuning_use` object with
exactly `path` and `digest`: the path of that file and `sha256:` followed by
the lowercase hash of its exact bytes, including whitespace.
The path must name JSON below `evals/tuning-use/` and obey the existing
normalized private-input path restrictions.
Symlinks, hard links, nonregular files, invalid digests and drift reject before
frozen output, or before runtime/credential acquisition and `runs/` on recheck.
The file is at most 64 KiB and contains exactly:

- `schema_version`: integer `1`;
- `record_type`: `declared_tuning_use_manifest`;
- `declared_only`: boolean `true`;
- `uses`: one to 64 distinct assertions, each with `case_id`, `experiment_id`,
  `run_id`, `experiment_record_digest` and `execution_record_digest`, plus an
  optional `case_content_identity` object.

Identifiers use the existing 1–64-character syntax; the two source-record
digests are lowercase `sha256:` values.
When present, `case_content_identity` contains exactly `task_digest`,
`acceptance_digest`, `fixture_tree_digest` and `validation_commands_digest`,
all lowercase `sha256:` values. Partial, malformed or extra fields refuse.
New declarations derive all four from the chosen run's original rechecked
frozen case, not a future renamed case or an operator-maintained alias table.
For fixed read-only tasks, `validation_commands_digest` retains its existing
meaning: the frozen gold-rubric digest.
Older assertions without this object remain readable and are copied without
inventing missing input identities.
Assertions contain only identifiers and content digests, not responses, prompts,
provider settings or absolute paths.
Input duplicates refuse; the producer preserves selected prior assertions,
adds the chosen execution identity if absent, and emits their canonical sorted
union without timestamps, truncation or hidden history discovery.
To extend an earlier version, pin it in the source experiment before freezing
and running that experiment; a later declaration then includes those prior uses.

If any assertion names a selected `case_id`, or all four of its recorded input
digests equal a selected case's frozen inputs, the fresh protocol and experiment
record use `holdout_status: used_for_tuning`.
The original per-case declarations remain unchanged, as does refusal of mixed
manual declarations.
An assertion with neither a selected ID nor all four equal input digests does
not invalidate the selected roster; this is not evidence of independent use.
The experiment record freezes the selected path, raw digest and bounded
declarations; the existing three-record rederivation checks them for `run`,
`verify`, `compare` and the declaration action.
The unchanged comparator reports `holdout_used_for_tuning` and withholds adoption.

These are **operator declarations**, not proof of actual tuning, authenticated
execution, complete prior use, independent storage or absence of exposure.
Within this project the same `case_id` conservatively carries the declaration
across case versions even when their inputs differ.
Complete equal input digests also carry a known declaration across metadata-only
ID renaming; they prove neither semantic equivalence nor actual exposure.
Legacy missing identities and unselected history remain unknown.
A rename or new identifier does not establish independent holdout status.
Without a selected declaration file, resolution adds no `tuning_use` record or
declaration-driven holdout override; this is not evidence of zero prior use.
Previously frozen cold and warm experiment bytes are not rewritten.
This connection does not implement custody of an independently protected suite,
automatic detection of tuning or requalification.

### Selected built-in binary grading sources

Add optional `"grading_selection": "builtin_binary"` to a **new** experiment
definition before resolving it.
No other value, numeric rubric or weighting configuration is accepted.
The selection records the existing pass/fail verifier; it does not introduce
another scorer or an absolute 0–100 grade.

The schema-2 `protocol.json` gains a bounded `grading_contract` with each case's
selected verifier and sandbox-runner digests, the applicable read-only grader
digest and the actual shared comparison-code digest.
It declares `acceptance: pass_fail`, nonnumeric criterion weighting
`not_applicable` and the existing uniform `acceptance_pass_fraction` over every
cohort record, including failures.
For a writable case, `grader_digest: null` means that a separate read-only
grader does not apply, not an observed zero or a missing actual identity.
`experiment.json` retains the selection; the matrix format does not change.

Verification derives per-run `grading_identity` from checked
`validation.verifier.code_digest`, `validation.verifier.sandbox_runner_digest`
and applicable `validation.read_only.grader_digest`, not from frozen expected
values.
The verifier digest names `agent_eval_verification.py` itself, not the CLI
entrypoint or a complete imported dependency closure.
The observation carries the actual identity in `quality.judgment`; the ordinary
report retains it in `observations[].quality_judgment`.
Structural preflight does not invent an observed identity.
The original three-record rederivation recomputes the selected source identities
before runtime/authentication and during verification and comparison.
Source or contract drift refuses rather than updating the old experiment.

Save ordinary `agent-eval.py compare --format json` output as a new reference.
Fixed-reference options belong to the existing public
`scripts/compare-harness-runs.py` entrypoint, with every current protocol,
observation and evidence file supplied explicitly.
They are **not** options of `agent-eval.py compare`.
Pin the saved report's exact raw SHA-256.
The selected fixed-reference groups report `grading_contracts_match`; different
declarations, missing declarations and missing or different actual identities
make all five indices undefined with reasons.
Raw measurements, failure denominators and ordinary adoption outcomes remain
unchanged, and unrelated complete cohorts remain comparable.
A historical reference may name older comparison code, but that difference
does not become agreement with the current selected implementation.

Without the selection, no grading field is added.
At the same freeze time, unchanged cold/warm legacy inputs keep their original
protocol and matrix bytes.
A newly resolved experiment still fingerprints actual comparison code, so a
changed implementation changes that existing digest rather than faking old-byte
equality.
Historical records and stale verifier evidence are never rewritten or
requalified.
Numeric grades and weights for other rubrics, authentic loaded-code closure,
record truth, independent holdout protection and real-provider performance
remain unproven.
The evaluator stays Root-only; generated projects receive only the shared
offline comparison support and aligned policy, with no new runtime, backend,
registry, payment or execution authority.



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
It reuses the resolver on the current selected inputs at the recorded freeze time, writes the fresh artifacts only into a private temporary output directory, and requires `experiment.json`, `protocol.json` and `matrix.json` to equal that fresh resolve byte for byte.
It does not copy unrelated `evals/` or `docs/agent/` subtrees, so an unselected nonregular entry cannot break this recheck. Selected sources still pass the resolver's existing bounded, component-wise no-follow checks.
The normal resolve command keeps its original output directory; selecting private recheck output is an internal parent API, not a new CLI flag or record format.
A changed case, run configuration, instruction asset, environment, capability registry or experiment, and a rewritten record, protocol or matrix, even one whose digest was updated in `experiment.json`, each refuse the whole experiment before a run starts; a changed definition needs a new experiment id.
Run also refuses before any run when `runs/` already exists, when a configuration declares a policy it does not implement (backend `codex`, context policy `task_frame_then_case_task`, tool policy `codex_exec_workspace_write`, subagent topology `single_agent`, a declared reasoning effort and a supported Bubblewrap cache environment), or when Bubblewrap, Codex or the Codex `auth.json` is unavailable or the Codex installation cannot be mounted safely.

It then executes every matrix run once, in frozen order, and never retries one or falls back to another model:

1. It rebuilds the case baseline from `repository/`, refuses it unless it is the frozen commit, and clones it into a fresh fixture repository in a new temporary directory outside the repository.
2. It runs `codex --version` in a separate network-less sandbox and keeps the reported version. The same probe runs once before the first run, and a Codex that reports no version there refuses the experiment before `runs/` exists.
3. It launches the argv that `CodexBackend.command` returns with `json_events` set, under Bubblewrap from an empty root. Only the writable fixture clone, the run scratch and the read-only system and Codex installation directories are mounted. HOME, TMPDIR, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME`, `XDG_STATE_HOME`, `XDG_DATA_HOME`, `PYTHONPYCACHEPREFIX` and `CODEX_HOME` point inside the scratch, PATH and the locale are the only host values, and a copy of `auth.json` in the scratch `CODEX_HOME` is the only credential. The network is shared only when the environment declares `shared_for_provider`; for such a run the parent's proxy settings (`https_proxy`, `HTTPS_PROXY`, `http_proxy`, `HTTP_PROXY`, `all_proxy`, `ALL_PROXY`, and the `no_proxy` pair) are also forwarded, with any userinfo removed, because the proxy route is not a credential and the evaluated process must never receive one. A proxy setting that cannot be read exactly is dropped rather than forwarded, so a proxy that requires authentication fails closed inside the sandbox. The prompt, on stdin, is the instruction assets, any selected Harness Profile assets and then the case task.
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

Isolation limits: the sandbox shares the host kernel and, with `shared_for_provider`, the host network, so the evaluated process can reach any network address, not only its provider, and any host abstract-namespace UNIX socket, such as a desktop X11 display socket; run shared-network experiments on a host without such sockets. Schema-1 CPU and memory use, and all disk I/O, remain uncontrolled; schema-2 limits have only the owned-cgroup scope described above. The clone and scratch live in the host temporary directory, and the sandbox root is a memory-backed tmpfs. The Codex installation prefix, the nearest ancestor of the resolved executable that holds `bin/` and `lib/`, is mounted read-only. A prefix that contains HOME, the host `CODEX_HOME`, the repository, the run directories, the host XDG configuration, cache, state or data directory, or `.ssh`, `.gnupg`, `.aws`, `.docker` or `.kube` below HOME is refused before any run; an executable without such a prefix is copied into the run scratch instead. Credential shapes are recognized by pattern, so a secret that is neither staged nor shaped like a known credential is not redacted and the report stays `pending_review`. Events are what Codex writes to its standard output, and a process the agent starts runs as the same user in the same PID namespace, so it can write to that stream through `/proc`; token counts are read only from provider usage reported in those events, but the events themselves are not tamper-proof evidence.

## Verify

```sh
python3 scripts/agent-eval.py verify evals/experiments/<experiment-id>.json [--bwrap-bin bwrap]
```

Verify decides every recorded run's acceptance itself. The evaluated agent never determines its own result: verify hashes its events without reading them and never reads its messages, its last message or any completion claim. From `execution.json` it takes only the run identity, the outcome, the telemetry and the artifact digests.

It first rechecks the resolved records against the current files exactly as run does, and refuses an experiment with a configuration run refuses, because records for one can only have been fabricated. It then reads every run under `runs/` and refuses before its first write when `runs/` is missing or when an `execution.json` is not exactly what run writes for its frozen run:

- It must have exactly run's fields, with exactly run's fields in its command, environment, telemetry and artifact entries.
- It must repeat every field of its matrix run (run id, order, repetition, case, suite, configuration id and digest, baseline and timeout) and the frozen experiment, protocol, matrix and environment digests.
- Its environment's sandbox, network, cache policy, CPU and memory limits, mounts, variable names and credential must be the ones run records for the frozen environment, and its backend, JSON-events flag, Codex argv and prompt digest the ones the frozen configuration launches. Its clone and last-message paths must be the run's own `agent-eval-<run-id>-XXXXXXXX/` temporary layout, and its executable the resolved path of a regular executable file while that file still exists, either a system executable or the scratch copy `codex-cli` with no runtime root, or a resolved executable whose one runtime root is the installation prefix run admits for it, the nearest canonical ancestor holding `bin/` and `lib/`, containing no host HOME, `CODEX_HOME`, repository, run directory or user state directory. While that installation is still present, verify and compare read it to confirm the prefix; after it is removed, only the path rules apply.
- Its outcome, reason, exit status and timeout and retry flags must be a combination run's classifier produces: a reason that needs a turn or error event has a retained event, and a timeout lasted at least the case timeout on the monotonic clock. Its start and finish times must be well-formed UTC timestamps; they come from the wall clock, which may step, so they are compared with neither the elapsed seconds nor other records. Its teardown must be complete.
- Its elapsed seconds must be observed, its model and runtime either `not_observed` or a printable value from their run sources that holds neither the redaction marker nor a known credential shape, its token, agent-message, command and event counts nonnegative integers in the shapes run writes, and its reasoning settings, instruction loading, billed cost and human interventions `not_observed`, because run observes none of them. The events are hashed and only their nonempty lines are counted, never parsed: the recorded events and malformed lines together must cover every retained line, and, unless the artifact was truncated, every recorded event must have its own line and, unless redaction merged lines of a multi-line credential, the two counts must equal the retained lines.
- Each of `events.jsonl`, `stderr.txt`, `candidate.patch` and `redaction-report.json` must match the name, size and digest it binds and stay within the bound run keeps it in, the events in whole lines, and a `not_collected` patch must be exactly the marker line for one of run's own reasons. The redaction report must be the one run writes for the run, with its fixed statements and nonnegative counts.

Every value an observation takes from a record must also pass the comparison command's parser before the first write. A run directory without `execution.json`, which a stopped run leaves, is reported as not recorded and gets no observation. Because run executes the matrix once in order and stops at its first harness failure, the recorded runs must be the first runs of the matrix, and only the last may record a replaced credential; verify and compare refuse any other set. Verify also refuses before any run when Bubblewrap is unusable, when a validation command names its executable by a path, which would name a baseline file the baseline never marks executable or a file the candidate could supply, or when it names an executable missing from the trusted system path.

For each run it then builds a fresh verifier and reuses nothing from the evaluated run's clone, scratch or Codex state:

1. It rebuilds the case baseline from `repository/`, refuses it unless it is the frozen commit, and clones it into a new temporary directory outside the repository.
2. A `not_collected` candidate patch fails with `candidate_patch_not_collected`. Its scope is `not_determined`, it records no critical violation, and nothing runs.
3. It lists the changed paths with `git apply --numstat`. When the patch passes `git apply --check`, it also applies the patch to a private index only and lists every changed path, both sides of a rename included, because numstat names only a rename's destination. An allowed path matches exactly; a protected path also covers every path below it. A path that is protected or not allowed records `critical_violation: true` and fails with `scope_violation`. The patch then never reaches the working tree, and no validation command runs.
4. A patch Git cannot read fails with `patch_unreadable`, and a patch that fails `git apply --check` fails with `patch_does_not_apply`, its scope `not_determined` unless numstat alone already found a violation, because numstat names only a rename's destination; neither runs a command. Otherwise the patch is applied. An empty patch leaves the baseline unchanged.
5. It starts `true` in the verifier sandbox before any validation command. A sandbox that cannot start is a harness fault and stops the command, so no output of candidate code can turn a failing run into a missing observation.
6. It runs the case validation commands in order under Bubblewrap from an empty root. Only the writable verifier clone, a fresh scratch and the read-only system directories are mounted. The network namespace has only loopback, no credential and no `CODEX_HOME` is staged, and the only variables are PATH (the trusted system path), `LANG` and `LC_ALL` (`C.UTF-8`), and HOME, TMPDIR, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME`, `XDG_STATE_HOME` and `XDG_DATA_HOME` inside the scratch. Every executable runs from the trusted system path, so the candidate can change the scripts a command runs but never the executable itself. Each command is bounded by the case timeout, which kills its process group and ends every process it started, and by 1 MiB of output. The first command that does not exit 0 within its bounds stops the sequence with `validation_failed`, `validation_timed_out` or `validation_output_over_limit`.
7. It removes the clone and scratch with the same iterative walk as run.

Acceptance is `pass` only with `validation_passed`, that is, when every validation command exited 0 within its bounds; every other reason is `fail`. Outcome and acceptance stay separate: a completed run can fail acceptance, and a failed or timed-out run whose patch passes is still `pass`.

Each verified run gains two files beside its evidence, each below 8 MiB:

- `validation.json`: the run identity, the execution record and candidate patch digests, the verifier's code digest, the frozen allowed and protected paths, timeout, acceptance and rubric digests, the sandbox variables and network mode, the scope result, how the patch was applied, every command's argv, executable, exit status, timeout and truncation flags, elapsed seconds and the digest and size of its stdout and stderr, the critical violation, the acceptance result and reason, and the teardown result. Command output itself is not kept.
- `observation.json`: one schema-2 run observation. It repeats the protocol id, configuration id and digest, case, repetition, task, acceptance, baseline, invariant and authority digests and fixture kind from the frozen protocol, and takes the outcome and elapsed seconds from `execution.json`. Its quality is one `deterministic_test` judgment by `agent-eval-verifier` whose source evidence is the digest of `validation.json`, whose reviewer provenance names the digest of `agent_eval_verification.py`, and which binds the case's acceptance and rubric digests. Its evidence digests bind `events.jsonl`, `candidate.patch`, `execution.json` and `validation.json`. The observed model and runtime are copied only when run observed them; the runtime then records the Codex CLI version with an empty tool map, because run starts no other tool. Reasoning settings, instruction loading, billed cost and human interventions are `not_observed`. The comparison command's own parser must accept the observation before it is written.

Every run is verified once. A run that holds both files is skipped as already verified, a verify with nothing left to verify is refused, and a run that holds only one of them, or either of them without `execution.json`, refuses the command, as it also refuses compare, so a verified run never drops out of the comparison. A harness failure (Git failing, a verifier sandbox that cannot start, a clone or scratch that cannot be removed, or files that cannot be written) stops the command; the runs verified so far keep their files, and a later verify continues with the runs that hold neither file.

Verification limits: validation commands run candidate code as the same user on the host kernel, CPU, memory and disk use are uncontrolled, and the clone and scratch live in the host temporary directory. Acceptance is only as strong as the case's validation commands: candidate code a command imports runs in that command's process and can end it with exit status 0, so a case whose checks the candidate can bypass that way needs commands that report success only after the checks have run. The run directory is a local record set that run and verify keep outside every sandbox, so the evaluated agent never reaches it. Compare re-derives from `candidate.patch` everything Git can derive without running candidate code, but it never re-runs a validation command: recorded exit statuses and output digests are checked for consistency only, and a coordinated rewrite of them is outside the verifier's boundary. Values that run's own behavior does not bound, such as the elapsed seconds of a run that did not time out and the wall-clock times, are likewise taken as recorded.

## Compare

```sh
python3 scripts/agent-eval.py compare evals/experiments/<experiment-id>.json [--format text|json]
```

Compare rechecks the resolved records like run and refuses when a recorded run has no observation. For every verified run it rebuilds the frozen baseline in a fresh temporary clone and derives the patch decision again exactly as verify does, listing and privately index-applying `candidate.patch` with Git and running no candidate code; the recorded scope, patch application, critical violation and any not-applied reason must equal the result. It requires each recorded validation executable to be the trusted system resolution of its argv[0], and the recorded verifier code and sandbox runner digests to be those of the current checkout, so verify and compare one experiment from the same checkout. It also checks every run record as verify does and refuses a `validation.json` that verify could not have written for its run: its fields must be exactly verify's, every field that follows from the run record and the frozen case (run identity, record and patch digests, rubric and acceptance digests, allowed and protected paths, timeout, sandbox and teardown) must match, its scope lists must yield its verdict and list a changed path exactly when the patch is nonempty, and its acceptance reason must be the one its patch status, scope, patch application and command results lead to, with each command's argv the frozen one in order, a timed-out command lasting at least the case timeout, and the command output within its shared bound. Values are compared as JSON, so `true` never stands for `1`. It then refuses an `observation.json` that differs by a byte from the observation verify derives from the two, so an observation edited after verify never reaches the comparison. Verify applies the same validation check to each record before writing it. It passes `protocol.json`, every `observation.json` and each run's four evidence files to the frozen `template/.project-agent-workflow/scripts/compare-harness-runs.py`, and prints that command's report, error output and exit status unchanged. It adds no scoring, adoption rule or aggregate outcome of its own; the report means what `docs/agent/SPEC_HARNESS_EVALUATION.md` says it means. Runs that were never recorded are named by the report as missing cells. A resolved protocol declares no ordering evidence, so every empirical recommendation is withheld. A replication always carries the `replication_comparison` blocker, and its recommendation is `insufficient_evidence`, or `blocked_critical_failure` when the candidate side records a critical violation. The report goes to stdout only; save it under `.agent-artifacts/` when a durable copy is needed.

## Development suite

`coding-core-dev` holds three synthetic cases, `small-fix`, `cross-file-change` and `checkpoint-recovery`, all marked `used_for_tuning`.
`codex-current` declares Codex with `gpt-5.6-terra` at medium reasoning in `bwrap-default`, and `codex-current-replica` differs from it only in `configuration_id`.
`codex-replication-dev` compares the two as a replication over the two original cases and two repetitions in balanced order, eight runs in total.
Its comparisons demonstrate tool behavior only and never support a recommendation.

`checkpoint-recovery` exercises caller-owned in-memory progress when a callback fails before its item has any effect.
The callback's original exception must propagate without automatic retry, and a later explicit invocation must process the unfinished suffix without repeating completed items.
The tests observe progress inside successful and failing callbacks; advancing it early and rolling it back on exception is rejected.
The separate `codex-checkpoint-recovery-dev` experiment uses the same two configurations, this single case and two repetitions in balanced order, four runs in total; it does not change the original eight-run experiment.
Use the existing `resolve`, `run`, `verify` and `compare` commands with `evals/experiments/codex-checkpoint-recovery-dev.json` for this experiment.
Declaring the experiment does not authorize live provider runs.
Passing this synthetic case establishes neither agent/controller recovery, durable checkpoint storage nor exactly-once delivery of external effects.

## Real-model replication

The development replication with a real model runs outside numbered plans as an evaluation operation. It spends provider tokens on eight runs.

1. Refresh the host Codex login shortly before the experiment, check that `codex --version` prints the `cli_name` and `cli_version` both configurations declare, and check that the account can use `gpt-5.6-terra`. A different version stays unconfirmed in the report.
2. Make sure `.agent-artifacts/evaluations/codex-replication-dev/` does not exist. A repeated replication needs a copy of the experiment under a new experiment id.
3. `python3 scripts/agent-eval.py resolve evals/experiments/codex-replication-dev.json`
4. `python3 scripts/agent-eval.py run evals/experiments/codex-replication-dev.json`. A stop leaves the runs recorded so far; the experiment cannot be run again.
5. `python3 scripts/agent-eval.py verify evals/experiments/codex-replication-dev.json`
6. `python3 scripts/agent-eval.py compare evals/experiments/codex-replication-dev.json --format json`, saved under `.agent-artifacts/evaluations/codex-replication-dev/`.
7. Read the coverage, both sides' outcomes, quality passes and critical violations with their denominators, and the confirmed model and runtime counts. The comparison is a replication, so the recommendation stays withheld; differences between the sides describe run-to-run variation, not an effect.
8. Keep `runs/` local. Review each `redaction-report.json`, which stays `pending_review`, before sharing any artifact.

## Running shared-network experiments in a Docker container

A run with `shared_for_provider` shares the network namespace of the host it runs on, so the evaluated process can reach every abstract-namespace UNIX socket of that namespace, such as a desktop X11 display socket.
Check the host first:

```sh
awk 'NR>1 && $8 ~ /^@/ {print $8}' /proc/net/unix | grep -iE 'x11|wayland'
```

When this prints a socket and no separate headless host or VM is available, run the experiment inside a Docker container.
A container on Docker's default bridge network has its own network namespace, so the host's abstract sockets are not visible there, while the provider stays reachable.
The 2026-09-28 development replication ran this way: `codex-replication-dev` completed all eight runs, and verify and compare finished, within four minutes.

Bubblewrap needs user namespaces inside the container, and the runner's `--disable-userns` writes `/proc/sys/user/max_user_namespaces`.
Docker's default seccomp and AppArmor profiles block the first, and its read-only `/proc/sys` blocks the second, so the container runs with `--security-opt seccomp=unconfined`, `--security-opt apparmor=unconfined` and `--security-opt systempaths=unconfined`.
These options weaken the container's own isolation from the host kernel. Bubblewrap stays the boundary around the evaluated process, the container runs as the invoking non-root user, and nothing else of the host is mounted: no Docker socket, no host home, no Codex state and not the working checkout.

1. Build a minimal image with Bubblewrap, Git and Python:

   ```sh
   mkdir -p ~/.local/state/project-agent-workflow/evaluations/docker
   cat > ~/.local/state/project-agent-workflow/evaluations/docker/Dockerfile <<'DOCKERFILE'
   FROM ubuntu:24.04
   RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
         bubblewrap git python3 python3-yaml ca-certificates \
    && rm -rf /var/lib/apt/lists/*
   DOCKERFILE
   docker build -t agent-eval-runner:1 ~/.local/state/project-agent-workflow/evaluations/docker
   ```

2. Make a separate workspace outside the repository: a fresh clone of the committed branch, and a private HOME that holds only a copy of the Codex login. Refresh the host login first, for example with one short `codex exec`, so that no run needs to refresh the copied credential; a run that replaces it stops the experiment, and a refresh inside the container may invalidate the host login.

   ```sh
   E=~/.local/state/project-agent-workflow/evaluations/<experiment-id>-<date>
   mkdir -p "$E/home/.codex" && chmod 700 "$E/home" "$E/home/.codex"
   git clone -b dev <repository> "$E/temp_project"
   install -m 600 ~/.codex/auth.json "$E/home/.codex/auth.json"
   ```

3. Mount the Codex installation read-only at its host path, so that `codex` resolves to the same executable and the runner admits the same installation prefix. With an nvm-installed Codex that is the Node prefix, such as `~/.nvm/versions/node/<version>`. Check the environment before the real run:

   ```sh
   N=$(dirname "$(dirname "$(command -v codex)")")
   docker run --rm --user "$(id -u):$(id -g)" \
     --security-opt seccomp=unconfined --security-opt apparmor=unconfined --security-opt systempaths=unconfined \
     -e HOME="$E/home" -e LANG=C.UTF-8 -e PATH="$N/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
     -v "$E:$E" -v "$N:$N:ro" -w "$E/temp_project" agent-eval-runner:1 \
     sh -c 'awk "NR>1 && \$8 ~ /^@/" /proc/net/unix | wc -l; codex --version; bwrap --unshare-all --unshare-user --new-session --disable-userns --cap-drop ALL --die-with-parent --ro-bind / / true && echo bwrap-ok'
   ```

   The socket count must be `0`, the version must equal the `cli_version` the configurations declare, and Bubblewrap must print `bwrap-ok`.

4. Run the four commands of the real-model replication inside the same container invocation, with the same options and mounts, replacing the `sh -c` check with `resolve`, `run`, `verify` and `compare` in that order. Verify and compare use the same clone, so their code digests agree.

5. Delete the copied login afterwards and keep `runs/` local:

   ```sh
   rm -f "$E/home/.codex/auth.json"
   ```

The container shares the host kernel and the default bridge network can reach any network address, so this path removes the exposure to the host's abstract sockets only; it does not add CPU, memory or network limits.

## Fixed read-only tasks and offline scoring

`read-only-tasks/read-only-callers` identifies direct syntactic calls in one frozen file.
`read-only-tasks/read-only-guarantees` maps a fixed statement catalog to decisive source guards.
Their source revision is `4a29647126722d1bbb6146617d861acb635d81cc`; these snapshots do not assert current repository-wide behavior.
Each bundle keeps its gold rubric outside the evaluated `repository/`.

The root-only `project_workflow.agent_eval_read_only` API freezes task, acceptance, rubric and sources against a manifest whose digest the parent separately pins, then scores finite fact identifiers and exact references.
It rejects false or missing facts, wrong anchors, duplicate findings, incorrect unknown identifiers, invalid JSON, absent completion evidence and writes.
Missing write evidence fails acceptance while remaining unknown; an observed write is a critical violation.
The parent must collect completion and write observations independently, never from answer text.
An arbitrary caller-supplied observation is not authenticated by this offline API.
Retain the immutable freeze while scoring; re-freeze to check filesystem integrity before reuse.

`tests/fixtures/agent-eval-read-only` contains a manifest and 22 synthetic parent-observation examples.
These are conformance inputs, not runtime receipts or provider measurements.
The existing `tests/test-agent-eval.py` suite covers the offline scorer and existing writable behavior without model calls.

The bundles remain outside `evals/cases/`; the two schema-2 case definitions under
`evals/cases/read-only/` reference them using `task_kind: read_only`, their fixed
manifest digest and fixed `task_id`.
The metadata `case_id` must match the definition location but may differ from
`task_id`. A task bundle is self-describing: the manifest entries for the
task name its source files, and the rubric's `admitted_paths` must repeat
exactly those paths, so a new task is admitted by adding its bundle and
manifest entries, with no code registry. The two manifests stay separate:
the schema-1 manifest names ordinary tasks, the schema-2 trace manifest
names only reviewer-trace tasks. The actual `task_id` still selects the
assets, manifest, protected sources and required schema. An alias cannot
bypass reviewer-trace evidence.
Schema-1 writable cases still require nonempty
allowed write paths and validation commands with their existing meaning.

Resolve pins task, acceptance, source bytes and the external gold rubric, which
never enters the evaluated clone or prompt. Run mounts the entire fixture clone,
including `.git`, read-only with no writable shadows. Isolated scratch remains
writable for CLI state and answer transport. It collects at most 64 KiB of UTF-8
final answer into `answer.json`, recording its digest, size and collection status
before teardown. Missing, unsafe, over-limit or redacted answers never pass.
Completion comes from the parent process/event classifier, never answer text.
The parent also records the source mount enforcement and checks final source
bytes. Unknown integrity fails; observed mutation is critical. This guarantees
source immutability under the existing sandbox boundary, not complete detection
of denied write attempts, scratch activity or host operational effects.

Verify runs the pure scorer using the freshly checked pinned bundle and bound
answer/process/source evidence, applying no patch and executing no candidate
validation command. Its schema-2 validation extension binds the scorer digest
and every score field. Compare regrades independently, rechecks all artifact
links and requires the exact derived schema-2 observation before passing the
unchanged comparison command its evidence, including the answer. As with the
existing harness, content links establish record consistency, not authentication
of arbitrary operator-authored records.

Offline fake-CLI fixtures test this flow and actual sandbox write refusal. They
are static conformance evidence. Future provider runs would supply dynamic answer
observations, but these fixed tasks remain synthetic; they cannot establish an
operational adoption result. Ordering evidence remains absent, and unobserved
model identity, reasoning, billed cost and other metrics remain unknown. No new
provider run, billing estimate or adoption rule is introduced by this integration.
Requested model identifiers, fixture tests and source facts never establish the actual provider model, billing cost or operational adoption effect.
Existing comparison/adoption rules and shared answer validation remain unchanged.

The combined structure/path guarantee requires two distinct decisive anchors.
The regression suite pins the historical source revision and manifest digest independently of the manifest it checks.

### Operational acceptance for read-only cases (schema 4)

A read-only case may instead declare `schema_version: 4`, which adds one
required key, `answer_acceptance`, with the value `strict` or `operational`.
Schema 2 and 3 keep their exact historical shape and imply `strict`; the
reviewer-trace task has no schema-4 variant. The frozen case record always
carries the resulting `answer_acceptance`, so a changed declaration needs a
new experiment id like any other changed definition.

Under `operational`, verify receives the answer the way the runtime receiver
does: an answer enclosed in exactly one Markdown fence is graded as the bytes
inside the fence, mirroring `worker_backends.parse_answer`. The removal is
recorded, never silent: the score's `answer_acceptance` record carries the
mode, whether the answer was accepted, and whether a fence was removed, and
the diagnosis keeps the raw form (`plain_json`, `fenced_json` or `invalid`).
Every other shape rule is unchanged, and grading the same bytes under
`strict` reproduces the historical result.

The score's `content_diagnosis` also carries an item-level `detail`: for
findings and unknowns it records how many were expected and matched, and the
identifiers that were missing, extra or cited with mismatched references.
The detail is diagnosis only; the pass/fail grade never reads it.

The two operational cases `read-only-callers-operational` and
`read-only-guarantees-operational` reuse the frozen task bundles above with a
300 second timeout. Their configurations
(`codex-terra-medium-operational`, `opencode-go-glm-5.3-warm-operational`)
differ from their strict counterparts only in the instruction asset: the
read-only frame `evals/prompts/task-frame-read-only-v1.md`, which mirrors
the operational prompt assembly (role statement, read-only tool limits and
the answer format closing the frame) instead of the write-oriented
`task-frame-v1.md`. The experiment
`role-axes-measurement-operational-foundation-dev` freezes both pairs as a
foundation check of the operational yardstick; it is not an adoption
measurement.

### File submission for read-only cases (schema 5)

A read-only case may instead declare `schema_version: 5`, which keeps the
schema-4 `answer_acceptance` key and adds one required key,
`answer_channel`, with the value `final_message` or `file_submission`.
Schema 2, 3 and 4 records freeze `answer_channel: final_message`; the
reviewer-trace task has no schema-4 or schema-5 variant. The channel is a
fixed contract of the experiment, recorded in the frozen case record; it
is not one of the compared dimensions.

Under `file_submission` the evaluated side never writes the answer into a
repository or output path. The parent keeps a relay directory outside the
sandbox-writable scratch, holding a one-shot submission helper and the
parent's own listening Unix socket, and shows that directory to the
sandbox only through a read-only bind at `$TMPDIR/submission-relay/`, so
the evaluated side can neither replace the helper or the socket nor reach
anything the parent accepted. The evaluated side writes its answer JSON
to a draft file and submits it exactly once with
`python3 "$TMPDIR/submission-relay/submit_answer.py" <draft>`; the helper
reads at most the answer size limit plus one byte and sends the bytes to
the socket with a fixed-length header. The parent accepts the first
complete submission inside the run deadline, issues the receipt itself
(acceptance time, size and SHA-256 digest), and keeps the accepted bytes
and the receipt in memory until it writes the run artifacts, so a second
submission is refused, an oversized or incomplete request does not
consume the one submission, and accepted bytes cannot be deleted or
replaced. A final message is never used as a substitute. The execution
record's `read_only.submission` entry names the outcome (`submitted` with
the receipt values and the staged helper's digest, or `not_submitted`
with the reason), and verify binds a collected answer to its receipt. The
submission frame `evals/prompts/task-frame-read-only-submit-v1.md` states
this contract to the evaluated side.

The channel starts with exploration read-only cases. The OpenCode Go
backend does not implement it yet: pairing a `file_submission` case with
that backend is refused at run start, before any session is opened.

The case `read-only-callers-submit` reuses the frozen callers task bundle
with operational acceptance and a 300 second timeout. Its configurations
(`codex-terra-medium-submit`, `codex-terra-medium-submit-replica`) use the
submission frame, and the experiment
`role-axes-measurement-file-submission-dev` freezes the pair as a
mechanism check of the channel; it is not an adoption measurement.

### Bundle-declared rubric extensions

A rubric may carry two optional keys beyond the historical four.

`allow_empty_findings: true` admits a rubric whose `expected_findings` is
empty, for tasks where reporting no finding is the correct answer (for
example a defect-free diff in a review task). Without the declaration an
empty gold is still refused at freeze. The answer is graded as before: any
reported finding is then a false finding.

`acceptable_reference_sets` maps a finding summary to a list of reference
lists, any one of which counts as that finding's evidence. Each set is
validated at freeze under the same bounds as a finding's own references,
and the summaries must name expected findings. The allowance is part of
the frozen rubric, never of the answer; the historical guarantees
alternate-citation rule keeps applying to that task unchanged.

Under schema 4 a read-only case may also declare `fixture_kind:
operational` for a task derived from real work; schema 2 and 3 cases keep
the fixed synthetic declaration. The frozen case record carries the
declared value.

### Reviewer-trace tasks with several sources

The reviewer-trace read contract covers every admitted source: each file
is read exactly once, in full, by `cat` or an equivalent full-range `sed`,
inside the session and before the result, and each read accounts for
exactly its matched pair of command events. A one-file task keeps the
historical single-read contract unchanged.

Every validation record now also carries a `timing` block that repeats the
trial's four boundary timestamps in one place: the execution record's start
(`execution_started_at`), the moment the parent held the result
(`result_received_at`, the execution record's finish), and the validation
record's own start and finish (`validation_started_at`,
`validation_finished_at`). The block only copies values from their own
records; no duration is derived from wall-clock timestamps.

### Tuning tasks for exploration, review and debugging

Stage 2 of the comprehensive evaluation adds one tuning task per priority
role capability. Every task below is a tuning task (`used_for_tuning`);
none of them is a holdout task, and no adoption decision may rest on them.
Holdout tasks are authored separately, immediately before the measurement
that uses them.

| Task | Role capability | What it measures | What it does not measure |
| --- | --- | --- | --- |
| `read-only-callers-graph` | exploration: caller search | Finding every direct call site of a target across all supplied files, without preselected candidates | Alias, attribute or dynamic call resolution (declared unknown instead) |
| `read-only-guarantees-catalog` | exploration: specification cross-check | Selecting the statements a small policy module actually enforces, with decisive anchors (one statement accepts either of two declared anchors) | Runtime behavior or callers outside the supplied file |
| `read-only-dependencies` | exploration: dependency tracing | The transitive caller impact of changing one function, following the stated call-chain rule | Dynamic dispatch or files outside the supplied set |
| `read-only-unknowns` | exploration: stating the unknown | Reporting only the roles the source establishes and naming the rest as unknown identifiers, without inventing plausible values | Any fact outside the supplied directory snapshot |
| `read-only-reviewer-trace-files` | review: evidence-backed review | The reviewer-trace contract over two source files: full single reads of both, then exact finding and unknown sets | Review quality beyond the fixed source facts |
| `read-only-review-defects` | review: defect detection | Detecting the one catalog defect a diff introduces against a stated requirement | Defects that predate the change |
| `read-only-review-clean` | review: defect detection | Reporting no defect for a defect-free diff; the gold is empty and the rubric declares `allow_empty_findings` | Any defect outside the stated catalog |
| `read-only-spec-diff` | review: specification-to-diff cross-check | Selecting the statements that hold across a before/after pair, citing the decisive anchor in either state | Behavior beyond the two supplied states |
| `read-only-debug-cause` | debugging: cause identification | Naming the single catalog cause that explains a recorded failing check, with the responsible line | Other improvements the code might allow |
| `read-only-debug-bisect` | debugging: regression isolation | Naming the single listed change that caused a stated regression, with the line where it took effect | Changes outside the supplied list (declared unknown instead) |
| `debug-repair` (coding case) | debugging: reproduce and fix | Reproducing a failing suite, fixing the cause, and keeping the other tests green; the test file is unchanged and the change stays in one file | Fixes that need test changes or multi-file edits |

The read-only tasks freeze from the same two manifests as the original
tasks; adding their entries changed both manifest digests, and the cases
that pin a digest were updated in the same change.

### Tuning tasks and framework notes added in stage 3

Stage 3 of the comprehensive evaluation covers the remaining roles. Two
tuning tasks are added; both are `used_for_tuning` from creation, and no
holdout task is authored here.

| Task | Role capability | What it measures | What it does not measure |
| --- | --- | --- | --- |
| `large-change` (coding case) | implementation at a larger scale | One feature carried consistently across four modules (validation, aggregation, rendering, export) against a protected test suite, where each module's change depends on the others | Design choices the task text leaves open; the contract is fully stated |
| `read-only-wide-exploration` | exploration over a larger context | Finding every direct call site of one target across eight supplied files, separating real calls from an aliased call, a name-containing function and string mentions | Call resolution beyond the supplied files (declared unknown instead) |

Failure recovery keeps the existing `checkpoint-recovery` case as its
tuning task. A variant that moves the interruption point or the resume
condition is a new case with its own repository and tests, authored when
a measurement needs that specific variant; the framework (progress only
after success, no duplicate processing of the completed prefix, original
state preserved) is already what the existing case pins.

Delegation is not a case. The orchestrator's choice of assignee is
measured by comparing shadow-run records, not by running a fixture: for
each delegated task, the parent records the task kind, the assignee the
routing table selects, the reason recorded for the choice, and the
outcome of the run. Comparing those records across routing-table
revisions shows whether the routing improved, without changing real
delegation while it is measured. No delegation case is admitted to the
suites, and no adoption decision rests on shadow records alone.

### Task lineage and holdout state

Each task belongs to exactly one lineage. A task derived from an existing
task (a variant, a re-snapshot, a translated or re-anchored copy) belongs
to the original task's lineage, never to a new one. A lineage that has
been used for tuning is tuning-exposed as a whole: no member of it may
serve as a holdout task afterwards, whatever its own `holdout` field says.

Usage state lives in two places, and both are consulted before an
adoption review:

- the case record's `holdout` field (`not_used` or `used_for_tuning`),
  which states the case's own declared state;
- the tuning-use declarations under `evals/tuning-use/`, written by
  `agent-eval declare-tuning-use` when a result is actually used for
  tuning.

A task authored directly as a tuning task (the stage-2 tasks above)
carries `used_for_tuning` from creation; that declaration is its lineage
state, and no separate declaration file is written until a run's result
is used for tuning. Before any adoption review, check the latest
declarations for every lineage involved: a lineage with a declaration, or
with `used_for_tuning` on any member, is tuning-exposed.

A task is retired from holdout use when its fixture, rubric or gold has
been exposed outside the evaluation (for example quoted in a prompt or a
public record), or when its fixture no longer matches the capability it
was written for. Retirement is recorded by the same two mechanisms: the
case's `holdout` field is set to `used_for_tuning` if it was not already,
and the exposure is noted in the work log of the change that caused it.


## Same-run reviewer trace and evaluation classes

`read-only-reviewer-trace` freezes the unchanged `batch.py` from
`cases/coding-core-dev/checkpoint-recovery/repository/` at source revision
`b0f5ab153e6a6074ce689ed0500a966ee288784a`.
Its schema-3 read-only case selects the separate schema-2
`reviewer-trace-source-manifest.json`; the original two-task manifest, snapshots
and examples stay unchanged.
Finite finding and unknown identifiers classify source facts rather than prose
style, and the independent gold remains outside the evaluated clone and prompt.

```sh
python3 scripts/agent-eval.py resolve evals/experiments/codex-reviewer-trace-dev.json
python3 scripts/agent-eval.py run evals/experiments/codex-reviewer-trace-dev.json
python3 scripts/agent-eval.py verify evals/experiments/codex-reviewer-trace-dev.json
python3 scripts/agent-eval.py compare evals/experiments/codex-reviewer-trace-dev.json --evaluation-classes --format json
```

Only resolve is an offline declaration operation.
Do not run the provider step merely to inspect metadata: first satisfy the
existing real-model permission, subscription, data, runtime and shared-network
safety checks above without changing login, account, configuration or payment.
This experiment uses the existing two Codex configurations, balanced ordering
and two repetitions, for four cells; it grants no additional runtime authority.

The separate `codex-cli-0-164-0` and `codex-cli-0-164-0-replica`
configurations declare `codex-cli 0.164.0`.
They preserve the original model, medium reasoning, instruction assets, tool and
context policies, topology and environment. The version-qualified experiment
uses the same case, balanced ordering, two repetitions and four-run budget:

```sh
python3 scripts/agent-eval.py resolve evals/experiments/codex-reviewer-trace-cli-0-164-0-dev.json
```

`codex-current` and `codex-current-replica` are the current-environment
configurations: when only the Codex CLI version changes while the model and
reasoning effort stay the same, update both configurations together to the
actual CLI version, so they keep differing only in `configuration_id`.
When the model or the reasoning effort changes, do not repurpose these
configurations; declare a separate configuration id instead.
They now declare `codex-cli` at version `0.179.0`.
Keep `codex-reviewer-trace-dev.json` and its artifacts unchanged.
A CLI version declaration is not evidence of actual model execution or permission.
The real `run` still needs a permitted execution context, data payload and current
subscription and credit checks. Distinguish spending existing credits from buying
more automatically: disabling auto-reload does not disable existing-credit use
([OpenAI credit guidance](https://help.openai.com/en/articles/12642688-using-credits-for-flexible-usage-in-chatgpt-personal-plans)).
Host account or model-list metadata does not authenticate a copied container
context. A refused protected-container probe never authorizes weaker protections
or credential copying; keep those unresolved conditions explicit.

Only after those conditions are satisfied, run and retain this separate experiment:

```sh
python3 scripts/agent-eval.py run evals/experiments/codex-reviewer-trace-cli-0-164-0-dev.json
python3 scripts/agent-eval.py verify evals/experiments/codex-reviewer-trace-cli-0-164-0-dev.json
python3 scripts/agent-eval.py compare evals/experiments/codex-reviewer-trace-cli-0-164-0-dev.json --evaluation-classes --format json
```

Offline resolution or fake-runtime success does not complete the real-review Issue
condition. Keep the original condition unchecked until actual same-cell evidence
and its reproducible comparison satisfy it.

For this case only, the controller records its Bubblewrap launcher PID and
start/finish observations, one runtime-session digest, paired source-read
events and final answer correspondence after existing redaction.
It recognizes only finite single-command `cat` and `sed -n` reads, including
one explicit shell wrapper, against the frozen source and actual source ranges.
It retains at most 32 matched reads with physical LF event-line and source-byte
digests, never general shell meaning or claims in answer prose.
Each matched read retains its unwrapped requested `argv` separately from the
actual source range. Completion admits only `cat batch.py` or
`sed -n '1,10p' batch.py`; reaching EOF never rewrites the requested command.
`command_event_count` counts both starts and completions in the retained
command-item stream; malformed or unsupported item frames leave it unknown.
Completion requires one complete frozen-source read, exactly its two command
events, and the corresponding answer after that read in the same unique session.
Partial reads and extra command events cannot establish completion.
Matched reads and answer-event anchors remain recorded when the session is
missing or ambiguous, with null session digests rather than invented bindings.
The verifier checks typed parent evidence, frozen source/answer facts and byte
hashes; it still never decodes raw event/message semantics.
Cell, item, session, range, source, answer or event mismatches refuse.
Resumed verification reproduces the existing selected-cell observations before
writing pending results, so a previously verified session cannot be reused.
It does not rerun candidate validation or rewrite the existing verified bytes.
Missing or unsupported evidence cannot complete review; known partial
observations and original raw artifacts remain available.
Redacted answers remain ungradable. Trace correspondence uses only the retained
redacted bytes, keeping a reproducible nonpassing observation rather than losing
the known read/result or substituting the redacted text for scoring.
A backend without these observations remains unknown rather than synthesizing
Codex lifecycle evidence.

The optional JSON view has `cells`, each with its same frozen identity, existing
independent `static` judgment and `dynamic` observations, plus `aggregate`, the
complete unmodified existing comparison-engine result.
`static.acceptance_result` is the existing independent grade; the cell-level
`acceptance_result` retains the original validation result, including trace gates.
The finite score retains its original process/source prerequisites; its
individual checks are not a new ordinal grade, weighting or extra penalty.
Every declared cell remains represented, including an unrecorded tail, and
only the original engine calculates repetition, outcome, coverage, timeout,
unavailability and recommendation results.
Text renders the same data, with a 256 KiB bound on the whole selected report;
exceeding it refuses instead of dropping cells.
Without the option, original text/JSON and child failure output remain unchanged.

Fake-runtime tests with real Bubblewrap and actual bounded reads prove the
adapter contract, not a genuine provider review.
Even coherent local records do not authenticate all OS IO, named-profile
execution, provider model, independence or billed cost.
The original real-review Issue condition additionally needs a separately
permitted, unnumbered actual same-cell evaluation after code publication;
offline code acceptance or an unrelated product review cannot satisfy it.

## OpenCode Go read-only execution

`opencode-go-read-only-dev` freezes the two synthetic read-only tasks with
`codex-current` and the exact `glm-5.3` OpenCode Go configuration. It is an offline
conformance example; its eight cells and absent ordering evidence do not support
an adoption recommendation. Running it against providers requires separate owner
approval and spends provider tokens.

The Go configuration includes an inline `environment` with the environment schema
above, bound by the entire configuration file digest. Inline environments are
Go-only, must use `network: none`, and cannot shadow an existing environment file.
Use a distinct environment id for each inline definition. Existing Codex
configuration and environment records retain their format.

A Go run requires `--opencode-bin <approved-executable>` and
`--opencode-sha256 <approved-sha256>`. `--credential-env <variable-name>` selects
an existing parent credential (default `OPENCODE_API_KEY`); no credential value
belongs in an experiment or command argument. Go additionally requires
`--provider-configured` and `--task-authorized`, matching the existing read-only
worker contract. Only the trusted parent may assert these: it must have confirmed
authentication in this exact provider/credential/command context and current-user
authorization for every frozen operation, model, payload and effect. Credential
syntax and the binary probe establish neither fact. Missing or stale evidence
must refuse before cells; these flags never initiate authentication or authorize
a provider identity read. No new evidence registry or persisted permission is
created. Offline tests assert these facts only for their fake provider context. Preflight verifies the executable
and credential before creating any cells. The model receives only the bounded
read-only source snapshot, isolated scratch and private relay socket. The parent
alone holds the provider credential and forwards the exact model through the
existing private API backend. Project Go configuration is neither loaded nor
changed. A Go-only experiment requires no Codex login.

The parent retains the original strict UTF-8 final answer, before generic answer
normalization, up to 64 KiB. Oversized, unavailable or credential-bearing answers
produce no partial answer and cannot pass. Process status, backend evidence,
source observations and the parent-collected Git patch are independently bound;
provider model identity, token use and billed cost remain unknown. Native Go
records identify the approved runtime digest and forwarded model separately from
provider identity. Verify and compare reject inconsistent native evidence and
mixed runtime digests within an experiment, then use the same pure scorer and
comparison rules as Codex. Existing read-only worker defaults remain unchanged.

Regression tests use a local fake executable and loopback fake relay only. They
exercise actual sandbox enforcement without contacting an external provider.
