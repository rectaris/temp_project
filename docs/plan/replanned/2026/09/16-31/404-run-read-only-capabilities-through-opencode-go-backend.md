# Run a read-only capability through an isolated OpenCode Go backend

status: replanned
implementation_mode: parent_direct
task_types:
  - template_workflow
  - security
  - external_services
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"kind":"bounded_prototype","evidence":"OpenCode 2.0.15 with env -i, a fresh HOME and XDG tree and OPENCODE_CONFIG_CONTENT naming a loopback provider sent only the bare model glm-5.3 for both the answer and the title request, and run --format json wrote JSONL events step_start, text, tool_use, step_finish and error."}
  - {"kind":"bounded_prototype","evidence":"In bwrap with --unshare-net, --unshare-pid, --die-with-parent, read-only /usr and binary binds and a tmpfs HOME, run --standalone left no daemon; without --standalone it started a persistent serve process. A hostile project opencode.json or plugin ran code unless OPENCODE_DISABLE_PROJECT_CONFIG=1 was set."}
  - {"kind":"bounded_prototype","evidence":"The same CLI's read allowlist matched only workspace-relative patterns and followed symlinks out of the allowed directory, and HTTP 429 and 500 retried without limit until an external timeout, so isolation must come from the sandbox and a snapshot without symlinks, and the backend needs its own deadline."}
  - {"kind":"existing_mechanism","evidence":"Checked plan 359 ships opencode_go_transport.py, whose parent relay keeps the credential and serves a Unix socket; its tests bind that socket into bwrap with their own argv, because the runner's build_bwrap_command copies external inputs and cannot mount a socket."}
  - {"kind":"existing_mechanism","evidence":"No WorkerBackend or capability registry exists yet in scripts/, template/, docs/agent/ or references/, and the read-only Codex helpers are the repo_explorer, docs_researcher and evidence_synthesizer profiles that ownership.yaml seeds as project-owned, so a registry can default to them without rewriting a profile."}
completion_conditions:
  - run-read-only-worker.py accepts one declared read-only capability, a bounded task, an exact requested model and parent-listed repository-relative input paths, resolves the backend through the Capability Registry, and dispatches one fresh OpenCode 2.x process per request through the WorkerBackend boundary and the checked relay.
  - Absolute, traversing, symlinked or non-regular paths and secret or private configuration inputs are refused before dispatch, and the snapshot is mounted read-only with only task scratch writable.
  - OpenCodeGoBackend owns its bwrap argv, feature probe, JSON event parser and relay binding, runs with no network except the relay socket, --standalone, project configuration and model fetch disabled, a fresh HOME and XDG tree and only read, glob and grep tools, and refuses a runtime whose probe lacks any of these.
  - An adversarial fake CLI inside the real sandbox cannot read host credentials or OpenCode state, execute repository code, follow a symlink, load a plugin, MCP server or skill, or reach another provider, and source, ref and index bytes stay unchanged.
  - The result is one bounded backend-neutral read-only evidence artifact carrying status, findings, exact file and symbol references, source digests, unresolved questions, bounded confidence and escalation reason, with the requested backend and model recorded separately from runtime-observed identity.
  - A nonzero exit, error or tool_use error event, empty or truncated stream, model drift, 429, 500 or timeout fails without retry or backend fallback, and a capability resolving to an unregistered backend or a disabled implementation is refused before any process starts.
  - A capability that resolves to a native Codex profile starts no process and returns one bounded resolution result naming that profile, so the parent invokes the existing native helper mechanism unchanged.
  - New root and template files are registered in the source inventory, and the registry, backend and invocation copies stay aligned under a documented rewrite of the sibling-module import path.
completion_witness_map:
  - {"condition_sha256":"sha256:ab32003e860cfee88a0ada72021673feb45374d982207e95376402540a31c823","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:3af560aa1f7df0a6783e816fe9fac475cc72c0c366d7470c0812cac53830bf27","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:9016a14f59fc0917ba0d95901e2d20c13e882b41a07b1f84dd5052e5eb6e2c60","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:280ca3646a058504fb4796e6ed0497fd3fe272513998acd8438d08b95ee89c1c","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:7c1b5d532ae74f4152db92a28a89180626a8f3fd4a34622e0b077ba5e13d2a46","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:3bdd87cb618c542e922a8690732cf293350e77845285cdd15726d940d81987ad","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:e2d5630b3cf82a5b953a423527c2f00a93f6fc0309c8e108d0abb2c8916e8d9c","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:4159b4ae298bdc1e2a0303bbb5d217a782ef816d140f2693833f8892cfdf57b5","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/run-read-only-worker.py
  - template/.project-agent-workflow/scripts/run-read-only-worker.py
  - scripts/project_workflow/worker_backends.py
  - template/.project-agent-workflow/scripts/worker_backends.py
  - scripts/project_workflow/opencode_go_backend.py
  - template/.project-agent-workflow/scripts/opencode_go_backend.py
  - docs/agent/capability-registry.json
  - template/.project-agent-workflow/docs/agent/capability-registry.json
  - tests/opencode_go_helpers.py
  - tests/test-sandboxed-plan-worker.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/project_workflow/opencode_go_transport.py
  - scripts/run-sandboxed-plan-worker.py
  - .codex/agents/repo_explorer.toml
  - template/.project-agent-workflow/ownership.yaml
  - docs/plan/checked/2026/09/01-15/359-isolate-opencode-go-inference-credentials.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-sandboxed-plan-worker.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The orchestrator can invoke the shipped helper command with an exact Go model, bounded task and explicit repository input paths and receive an answer while retaining every adoption and validation decision.
  - A real isolated fixture proves source/ref/index bytes stay unchanged and the helper cannot obtain host credentials, run repository code, expand input paths through symlinks, load external plugins/MCP/skills or use a different provider.
  - The result records the requested backend/model and directly observed runtime identity separately, never upgrades a request to provider-execution evidence, and reports bounded failures including 429, timeout, error events and incomplete output.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:6a93344caf98fde95f6920a3db153727b5203c0bc6f8700503494d5c2c64b59c","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"acceptance_sha256":"sha256:2c6b904e8013fa92f54ad13d9707d3d2ad62ba0d96eca963e72e395529132af0","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"acceptance_sha256":"sha256:518cd64e6d0416977a47728c0c8c65705c78b4d993a7b86279942f16329a2426","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
primary_invariant: preserve the complete coupled source acceptance baseline
replan_sources:
  - docs/plan/active/404-run-read-only-capabilities-through-opencode-go-backend.md
replan_contract: docs/plan/replanned/contracts/404-run-read-only-capabilities-with-approved-opencode-runtime.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/388-run-read-only-capabilities-with-approved-opencode-runtime.md
inherited_acceptance_digests:
  - sha256:6a93344caf98fde95f6920a3db153727b5203c0bc6f8700503494d5c2c64b59c
  - sha256:2c6b904e8013fa92f54ad13d9707d3d2ad62ba0d96eca963e72e395529132af0
  - sha256:518cd64e6d0416977a47728c0c8c65705c78b4d993a7b86279942f16329a2426
checked_summary_ja: 読み取り専用の能力の要求を、隔離した OpenCode Go の実装で処理し、利用者を特定しない形式の証拠として返す。

## Decisions

- Keep the parent orchestrator's interpretation, authorization, review selection, validation, lifecycle, commit and publication ownership, and implement parent-direct.
- Consume the Capability Registry and the WorkerBackend boundary that the Issue #14 foundation plan lands, and add OpenCodeGoBackend as the first non-Codex implementation of the repository_exploration capability. Add no OpenCode-specific entrypoint, routing branch or skill.
- Expose run-read-only-worker.py as the one parent-callable read-only invocation. It takes a capability name, never a provider name, and the parent may pass an exact model only from the backend configuration's model map.
- Resolve the capability before any dispatch. A native Codex profile resolution returns a bounded result naming the profile and starts no process, so the parent spawns that helper through the existing native mechanism; only an enabled process backend dispatches a process and returns the evidence artifact.
- Keep every OpenCode specific inside opencode_go_backend.py: the feature probe, JSON event parsing, bwrap argv, relay binding, error classification and provider configuration. Reuse the checked relay in opencode_go_transport.py unchanged; it stays an OpenCode primitive, not a generic credential mechanism.
- Define the read-only evidence artifact in worker_backends.py as the backend-neutral result of every read-only capability. Bound every field, keep it advisory, and never let it satisfy validation, review, authorization or lifecycle requirements; the parent verifies important claims before acceptance.
- Register opencode-go in both registry copies as an optional implementation of repository_exploration only. It is selected only when the backend configuration enables that capability; the default stays the native Codex profile.
- Keep the existing read-only Codex helpers as native .codex/agents profiles. This plan adds no Codex process backend, rewrites no project-owned profile and changes no default resolution.
- Let the backend own its bwrap argv, following the 359 transport tests, instead of extending the runner's build_bwrap_command. Mount the relay socket, the binary read-only, the snapshot read-only and task scratch writable, and nothing else.
- Admit an OpenCode runtime by a fail-closed feature probe of --standalone, --format json and the project-config and model-fetch switches, never by version string alone or by catalog entitlement.
- Build the snapshot from regular files only, because the CLI's read allowlist follows symlinks. Offer only read, glob and grep; deny shell, execute, edit, write, webfetch, websearch, subagent, skill and question explicitly.
- Judge success from JSON events: a tool_use error or error event fails the request even at exit 0. Apply the backend's own wall-clock deadline, because provider errors retry without limit.
- Read the backend configuration from a caller-supplied path in this plan; plan 405 seeds the project-owned file and makes it the default. Require an explicit exact model id and the chat_completions protocol, and store no credential.
- Prove the isolation boundary with an adversarial fake CLI inside the real bwrap sandbox on every host. Run a real OpenCode conformance case whenever an admitted binary is installed and record its result; CI installs no OpenCode, and no case installs, upgrades or authenticates a CLI.
- Keep large evidence local with missing transcript or hook coverage explicit, and retain only bounded identity, requested and observed settings, findings and status in the artifact.

## Tasks

- [ ] Before product edits, resolve every predecessor and integration gate to its checked archive or recorded evidence, prepare the parent-direct execution ledger with the reviewer registry, continuation registry, review-route check and adversarial preflight, and record the unchanged baseline behavior this plan must keep.
- [ ] Rerun the OpenCode feature probe and minimal sandbox argv against the installed CLI and record the observed version and switches in Validation Notes.
- [ ] Read the checked foundation's WorkerBackend interface and registry schema, and record in Validation Notes which interface members and registry fields this plan adds.
- [ ] Implement the read-only evidence artifact, the generic invocation, input validation, snapshot construction and OpenCodeGoBackend's argv, probe, event parsing and relay binding.
- [ ] Register opencode-go as an optional implementation of repository_exploration in both registry copies.
- [ ] Add cases for command and subagent attempts, read and symlink escapes, hostile project configuration and plugins, ambient credentials, unexpected models, malformed or oversized JSON, a missing final answer, error events at exit 0, nonzero exits, 429, 500, timeout, cancellation, retry refusal, native-profile resolution without a process and disabled-implementation refusal, and register them in tests/test-sandboxed-plan-worker.py.
- [ ] Register the new files in the source inventory and add their alignment check.
- [ ] Obtain independent review of the exact in-scope patch and its security cases through a fresh read-only reviewer whose first prompt carries the ReviewPacket marker, resolve findings within the existing budget, run the focused checks, then the unchanged authoritative suites once, and publish through manage-plan-worktrees.py without pushing.

## Validation Notes

- Reconstructed on 2026-09-26 from plans 397 to 399 on the owner's instruction under Issue #14: the source plans added an OpenCode-specific helper command, skill and routing entry, while the owner now requires read-only delegation to request a capability through the Capability Registry and the WorkerBackend boundary, with OpenCode Go as one optional backend.
- Resumed on 2026-09-29 in the existing task-bound worktree at source HEAD `7ad269abebf3216710cb021294ddbb3f638c7c38`, retaining the twelve dirty product paths in `write_scope`. The original execution `plan-404-20260928` was active with no formal reviews or validation events; its existing reviewer and continuation registries and standing authorization were retained, not recreated.
- Integration gates resolve to checked plans 359 and 410, plus 386, 416, 418 and 387 for the minimal Evaluation Controller. The recorded real-model replication is summarized in `docs/plan/backlog/README.md`. The retained baseline runner result was 274 passing tests. Native resolution still returned `repo_explorer` with `process_started: false` when the shipped command was exercised.
- The candidate extends registry schema 1 with the optional `opencode-go` / `read_only_process` implementation of `repository_exploration`, while retaining Codex first. It adds `ReadOnlyBackend` under `WorkerBackend`, snapshot admission and backend-neutral evidence, and keeps root/generated copies identical through sibling-module lookup in their different layouts. These are candidate interfaces, not accepted implementation.
- On resume, the root backend still contained the host-home mount injected by the interrupted local adversarial script; the template counterpart retained the intended mount. No residual mutation process was found. The parent restored the intended mount and moved subsequent mutation runs to disposable copies without exposing the real account home. No actual credential disclosure was established.
- Parent diagnostic work added a chmod-and-overwrite adversarial attempt and bounded refusals for non-string JSON event/reference fields and missing terminal stop events. The current candidate's 25 read-only-helper tests passed, including the real installed OpenCode 2.0.15 process through a local fake upstream, which returned completed evidence after two relay requests. The runtime probe admitted standalone JSON mode and the project-configuration/model-fetch switches. No real provider inference was performed. The template alignment check also passed. These were preflight observations, not focused or authoritative acceptance.
- First independent review used a fresh read-only Codex session requested as `gpt-5.6-sol` with high reasoning. Its first prompt carried the exact ReviewPacket, and its retained runtime manifest observed 52 tool calls. Receipt: `~/.local/state/project-agent-workflow/plan-404-20260928/review-receipt.json`; runtime manifest: `.agent-logs/codex-session-3d280ac52163a633/manifest.json`. Both transcript and hook evidence are present with redaction review pending. The ledger recorded `REVIEW-VERDICT: High,Medium,Low` once; no review budget was reset.
- The parent reproduced the High finding in the real sandbox using a synthetic admitted shell script: the hostile CLI invoked `/bin/sh /workspace/src/tool.sh`, observed its expected output, and still received evidence status `completed`; source, refs and index stayed unchanged. Read-only mounts and mode 0444 prevent writes/direct execution but do not prevent a mounted interpreter from executing admitted source. Evidence and the exact throwaway reproduction are retained as `interpreter-execution-reproduction.txt` and `.py` under the same private execution directory.
- The ledger is stopped at `replan_required` with `security_boundary_drift`. The admitted-files/read-only-mount premise does not establish the unchanged no-shell/no-repository-execution acceptance condition; executable availability and the trusted launcher boundary need reconsideration before further product edits. Other review findings about task-file admission, configuration parsing, launch/cancellation failures, evidence bounds and short writes remain unresolved; the interpreter-prefix finding also needs reconciliation with checked runtime-mount policy.
- No focused validation, authoritative suite, completion, archive, commit or publication was attempted after review. The source `dev` checkout remains unchanged, and the candidate plus this stop record remain in the bound worktree. A local template-feedback draft records the interrupted live-mutation hazard without asserting template attribution.
- The owner selected 「安全条件を維持して再構成・続行」 in this conversation on 2026-09-29. This authorizes reconstruction, not weakening the original acceptance or safety conditions; the stopped execution remains stopped, and no successor has been admitted.
- A bounded feasibility probe outside numbered implementation then denied both `execve` and `execveat` inside the hostile fixture with a loaded seccomp filter. Starting `/bin/sh` failed with permission denied, but the same running CLI still interpreted the admitted `src/app.py` bytes in-process and observed `answer() == 42`. The artifact still reported completed and source/ref/index bytes stayed unchanged. Exact evidence: `in-process-execution-probe.py` and `.txt` in the private execution directory. A process-execution denial therefore does not establish the literal hostile-CLI/no-repository-code-execution condition; any narrower trust assumption requires an explicit owner decision before successor admission.
- After that counterexample, the owner selected 「CLIを監査・固定して信頼する条件へ変更」. The presented and approved option explicitly removes the guarantee against a malicious CLI interpreting admitted source in its own process. It instead trusts the audited, fixed CLI while prohibiting model-requested shell/exec tools, repository configuration, plugins, MCP servers and skills; host credentials remain hidden, inputs remain explicit, repository writes remain forbidden and network access remains restricted to the relay. This changes the security assumption behind inherited acceptance item 2; it is not a claim that the original hostile-runtime guarantee passed. The earlier 「安全条件を維持して再構成・続行」 instruction remains the authorization to continue through reconstruction, now subject to this separately approved amendment.
- A bounded probe of installed OpenCode 2.0.15, SHA-256 `b8ed44e893a3307cf23b4e0c83a4bb52b2c38d580fff33d3d9ec16477efb6077`, supplied a synthetic provider response requesting `bash` to execute the admitted script. The actual CLI reported that bash was unavailable, emitted error tool events and offered only read/glob/grep; source/ref/index bytes stayed unchanged. Repeated synthetic responses eventually reached the relay request budget, so the successor must also stop at the first error event rather than rely on budget exhaustion. Evidence is `model-tool-denial-probe.py` and `.txt` beside the prior counterexamples. `/usr/bin/python3 -I -S` successfully imported the standard-library modules used by the relay launcher. These are feasibility observations, not successor acceptance or provider inference.
