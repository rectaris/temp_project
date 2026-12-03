# Run read-only capabilities with an explicitly approved OpenCode executable

status: replanned
implementation_mode: parent_direct
task_types:
  - template_workflow
  - security
  - external_services
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"kind":"reproduced_defect","evidence":"The stopped 404 sandbox allowed a hostile CLI to interpret admitted source even after seccomp denied execve and execveat. The owner then explicitly approved trusting an audited, fixed CLI instead; the original impossible guarantee is not claimed."}
  - {"kind":"bounded_prototype","evidence":"Installed OpenCode 2.0.15 offered only read/glob/grep and rejected a synthetic bash tool call with an error event. Source/ref/index bytes stayed unchanged. The exact runtime digest and local response evidence are retained in plan-404-20260928/model-tool-denial-probe.txt."}
  - {"kind":"existing_mechanism","evidence":"The retained twelve-file candidate passed 25 preflight cases and template alignment before review; the real CLI completed through the checked relay with a local fake upstream. These observations support implementation feasibility, not candidate acceptance."}
  - {"kind":"bounded_prototype","evidence":"/usr/bin/python3 -I -S imported http.server, json, os, socket, ssl, subprocess and threading on this host, allowing the stdlib-only relay launcher to run without exposing a home-based Python installation."}
completion_conditions:
  - The generic capability command preserves native Codex resolution without a process and dispatches an explicitly enabled OpenCode request with a bounded task, exact model, explicit inputs and parent-approved executable SHA-256.
  - The executable is copied and digest-verified before any probe or request; missing or mismatched approval is refused without executing it, and source-path replacement cannot change the executable used after approval.
  - Absolute, traversing, linked, non-regular, secret and private configuration inputs are refused; snapshot bytes are complete and read-only. The sandbox exposes no host home or credential, permits only relay network access and leaves source/ref/index unchanged.
  - Under the owner-approved CLI trust assumption, real OpenCode offers only read/glob/grep and refuses model-requested shell/exec/subagent actions and repository config/plugin/MCP/skill loading. Hostile-runtime in-process interpretation of admitted source is not a claimed protection.
  - A request returns bounded advisory evidence with exact file/symbol references, source digests, uncertainty and confidence, keeping requested backend/model separate from observed runtime identity and never treating a digest, version or local fixture as provider inference proof.
  - Launch failure, cancellation, invalid Unicode or JSON, nonzero exit, error/tool-error events, empty/incomplete output, model drift, 429, 500 and timeout fail boundedly without retry or fallback. Stop error streams promptly rather than exhausting the relay budget.
  - OpenCode owns its feature probe, event parser and sandbox argv; the launcher uses system Python only, while standalone operation, fresh HOME/XDG, disabled project config/model fetch and the unchanged checked credential relay remain enforced.
  - Root/template registry, invocation and backend copies remain aligned and inventoried; focused checks and both unchanged authoritative suites pass after independent acceptance of the exact in-scope patch.
completion_witness_map:
  - {"condition_sha256":"sha256:61ffcc5a0f20d7eaf406a529de9192802a30655d6549b726d24a583c5e33ea36","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:9dd08ea2f188a5aa074868d4e96d0bd001bb277d33955e62678fca4bd7d2d61e","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:57182414a4b041ee4e96f0b5fddab9dd068fef541987ca45d1db47d46cd3979a","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:65cc44ea2add3dda3213928f1ae9b98241fbe7cecc3d969f2bed1e7595f6e051","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:51fcbe540b4e007a82bbd8bfccf4e58a96a99564bb086b2ffdb026c75a173053","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:e5b461d4af9c718c6b6638d6361d9406d7848bc6da88eb7175c033908241dfed","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:d12a65f1f85c60152bb4256afdfea9f71394df51aa17d72adddc0553e27d7488","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:de1a69bb5c5db6c44a270b57742f1495bf36fa98fdfd902be1d075640771732d","witness":"python3 scripts/check-copier-template.py"}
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
  - docs/plan/replanned/2026/09/16-31/404-run-read-only-capabilities-through-opencode-go-backend.md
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
  - docs/plan/active/388-run-read-only-capabilities-with-approved-opencode-runtime.md
replan_contract: docs/plan/replanned/contracts/388-run-read-only-capabilities-through-opencode-v2-api.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/389-run-read-only-capabilities-through-opencode-v2-api.md
inherited_acceptance_digests:
  - sha256:6a93344caf98fde95f6920a3db153727b5203c0bc6f8700503494d5c2c64b59c
  - sha256:2c6b904e8013fa92f54ad13d9707d3d2ad62ba0d96eca963e72e395529132af0
  - sha256:518cd64e6d0416977a47728c0c8c65705c78b4d993a7b86279942f16329a2426
checked_summary_ja: 親が承認した実行ファイルを固定し、OpenCode Goによる読み取り専用調査を隔離環境で実行する。

## Decisions

- Fix these executable bytes: The complete contents of the CLI executable the parent reviewed and approved, identified by its expected SHA-256.
- Apply this safety premise: The owner-approved assumption that the reviewed and fixed CLI obeys its tool restrictions, excluding prevention of malicious-runtime in-process source interpretation.
- Preserve the three inherited acceptance strings and digests for lineage. Apply the following explicit owner-authorized amendment to item 2, rather than silently claiming the original malicious-runtime guarantee: the CLI executable is reviewed, approved and fixed by the parent; preventing that malicious runtime itself from interpreting readable repository bytes is no longer required. Model-requested shell/exec operations remain forbidden, and all host credential, input, write, plugin/MCP/skill and provider restrictions remain required.
- The owner selected 「安全条件を維持して再構成・続行」 and then, after the stronger counterexample, 「CLIを監査・固定して信頼する条件へ変更」. The latter selection explicitly authorized the preceding safety amendment. No other requirement or acceptance authority changes.
- Keep parent-direct implementation, parent-owned adoption/review/validation/lifecycle/publication, the generic Capability Registry and WorkerBackend boundary, optional repository_exploration enablement and the unchanged native Codex default. Preserve every promoted product change as candidate work, not accepted work.
- Require an explicit expected executable SHA-256 from the parent at invocation, verify a private executable copy before any feature probe, and execute that same copy. A matching digest identifies approved bytes; it does not itself perform or prove an audit. Keep the exact model configuration and credential relay contract unchanged.
- Keep the fail-closed feature probe and actual-runtime conformance audit. Offer only read/glob/grep, disable project configuration/model fetch/plugins/MCP/skills and do not introduce shell tools, fallback backends or retries. Use a system Python interpreter already covered by the system mounts, not an additional home installation mount.
- Test host confinement with the hostile fake CLI and test model tool restrictions with the installed approved CLI using synthetic local provider responses. Do not claim the hostile fixture proves that a malicious runtime cannot interpret source. No installation, authentication or real provider inference is authorized by these conformance tests.
- Resolve the prior review's bounded-input, parser, evidence, launch/cancellation and short-write defects. Remove the unused task-file path rather than add an unrelated file-admission interface; retain the bounded inline task. Treat all prior review findings as evidence requiring parent assessment, not automatic permission to broaden scope.
- Stop terminal error events during process supervision as well as classifying final output. Preserve bounded process teardown and transport refusals, without promising to retract a request already in flight when an error is observed.
- Keep root/template counterparts byte-aligned, register source inventory and document the approved-runtime requirement in the invocation and module guidance. Plan 405 remains responsible for default configuration seeding and plan 406 for broader discovery documentation.
- Retain the stopped 404 ledger and its review receipt unchanged. Start a fresh successor ledger only after publishing this reconstruction; no old review slot or standing continuation authorization is invented or reused. Keep the original managed 404 worktree identity through retained publication and final retirement.

## Tasks

- [x] Publish the reconstruction with all twelve dirty product paths promoted intact to this successor, then initialize its fresh parent-direct ledger, registries and route evidence in the retained bound worktree.
- [ ] Implement verified executable copying, explicit parent digest admission and system-only launcher selection; update invocation guidance and both template counterparts.
- [ ] Resolve the confirmed input/parser/evidence/supervision/snapshot defects and preserve all original default-resolution and relay behavior.
- [ ] Add deterministic regression cases for approval mismatch and replacement, parser/Unicode bounds, launch/cancellation, short writes and prompt terminal error handling; verify real CLI model-tool denial and hostile-fixture host confinement separately.
- [ ] Run disposable-copy adversarial preflight, obtain fresh independent review of the exact patch and owner-amended acceptance, and resolve findings only within the governed budget.
- [ ] Run declared focused checks, then the unchanged authoritative suites once for the acceptable candidate; complete the plan records, commit and publish locally through the original 404 worktree binding without pushing.

## Validation Notes

- Reconstructed from stopped plan 404 following the two owner selections recorded above. Original counterexamples, review receipt and feasibility observations remain in the 404 archive and private `~/.local/state/project-agent-workflow/plan-404-20260928/` directory. No existing preflight observation is successor acceptance.
- The amended trust assumption is explicit: executable integrity plus a bounded runtime conformance audit establishes which trusted implementation is being exercised, not impossibility of malicious native code interpreting its inputs. The runtime audit must check actual tool exposure, denied tool calls, hostile configuration isolation and the existing relay path for the exact executable digest.
- Integration gates retain their existing references and resolve through checked plans 359 and 410, plus 386, 416, 418 and 387 for the Evaluation Controller; checked evidence is already recorded in the source notes. Preserve those obligations and their validation authority.
- The schema-4 reconstruction was published locally to `dev` as `2b7da1c3d3ab4de1bf179acd25da72fa51d19fbf`, retaining all twelve candidate product paths and the original 404 worktree binding. A fresh parent-direct execution `plan-388-20260929` was initialized outside the repository with distinct reviewer/continuation registries. Its fresh Sol route probe observed a tool call and zero inherited turns; the execution gate passed. The stopped 404 ledger was not reopened.
- Candidate implementation adds `--backend-sha256`, verifies a private executable copy before probing, runs the launcher with system Python, removes task-file input, bounds malformed configuration and Unicode refusals, handles partial snapshot writes and launch/cancellation races, and stops error events during supervision. Root/template counterparts were changed together. The helper preflight passed 31 tests, including real OpenCode 2.0.15 completion and forbidden bash/task tool calls against a local fake upstream; template alignment passed and the native command still reported `process_started: false`. These are not focused or authoritative acceptance.
- The command-level smoke then exposed a missing integration condition: with the actual per-call policy authorizer, installed OpenCode 2.0.15 emitted only reconstructed text and exited zero without a terminal step event. The backend correctly refused it as `truncated_stream`; source/ref/index bytes stayed unchanged. Immediate approval succeeded only in a diagnostic substitution; a pure approving callback delayed by 0.2 seconds reproduced failure, and a fixed title still failed with one upstream request. No authorization bypass or text-only acceptance was applied to product code.
- Two read-only scouts investigated relay behavior and the version-specific runtime source without edits or execution. The checked relay preserves request/response bytes; the runtime's public v2.0.15 source at commit `6f3639d82ed0760091792189b78f8eeb44f699b1`, `packages/cli/src/run/noninteractive.ts` lines 725-749, can finalize after `session.wait` before draining events, then reconstruct stored text. Lines 784-786 produce the exact observed `_text-0` part ID. This supports a runtime finalization race; exact internal scheduling and reproducible-build equivalence to the pinned binary remain unobserved. Primary source: https://github.com/anomalyco/opencode/blob/6f3639d82ed0760091792189b78f8eeb44f699b1/packages/cli/src/run/noninteractive.ts#L725-L749.
- Exact smoke, callback-latency and runtime-debug evidence is retained under `~/.local/state/project-agent-workflow/plan-388-20260929/`. Existing real conformance tests use an immediate authorization callback and therefore do not establish successful command-level integration with the actual policy gate. No formal review, focused validation, authoritative validation, implementation commit, completion or final publication has occurred for this successor.
- The real-runtime conformance fixture was strengthened to use the actual per-call policy authorizer instead of immediate approval. Its normal-answer case then reproduced `truncated_stream` as one failing regression; it was not weakened or skipped. The invocation also stopped appending a duplicate model fragment to the already-complete relay authorization target. These remain unaccepted candidate changes.
- Bounded read-only upstream comparison found the same finalization/suppression logic in v2.0.16 (`3a103fe0aff726a4edc7492f03f7b88195d9e4c9`) and the newest observed V2 tag, v2.0.19 (`1fd016ef32286de9489b7b24f1029f52c49a27b3`). GitHub's latest stable Release was v1.18.33, which is not evidence of a conformant V2 replacement. No binary was downloaded, installed, upgraded or authenticated.
- The parent stopped execution `plan-388-20260929` at `replan_required` with `spec_drift`: the selected CLI event-output method does not meet completion with the required authorization gate, so its method and conformance witness must be reconsidered. This is a preflight/design stop, not an authoritative-validation diagnosis or a review-budget exhaustion. Formal reviews, focused-validation events and authoritative-validation events remain zero. The candidate and strengthened failing regression remain in the original bound worktree; no incomplete output is accepted and no policy check is bypassed.
- The owner then selected 「V2サーバーAPI方式を実証して続行」. This authorizes a bounded, unnumbered feasibility demonstration using the existing executable and isolated local V2 server API, followed by reconstruction only if it establishes both an answer and actual execution completion. Executable approval/fixing, per-call authorization, credential isolation, write prohibition and rejection of incomplete results remain required. The stopped 388 ledger is not reopened.
- The authorized unnumbered V2 API prototype succeeded with the same pinned OpenCode 2.0.15 executable and the actual per-call policy authorizer. An authenticated private `serve --stdio` instance returned an answer, `session.execution.succeeded`, a matching persisted `idle/succeeded` event-derived record and an assistant `finish: stop`; the complete message history was fetched to exhaustion. A real read tool returned the admitted guide, with only glob/grep/read advertised. No real provider inference, installation, upgrade or authentication was performed.
- The prototype rejected a model-requested shell tool and an answer stream without a terminal finish. Early event refusal stopped the latter after one upstream request; a shell failure could still have a second request already in flight. Missing `[DONE]` alone, when an explicit stop chunk remains, was separately observed to complete and was not misreported as a missing-finish case. The original repository source, refs and index stayed unchanged, and the synthetic provider credential was absent from sandbox output.
- Exact prototype code and observations are retained outside the repository in `~/.local/state/project-agent-workflow/plan-388-20260929/v2-api-*-proof.txt`, with the bounded design audit in `decision-audit-v2.txt`. Two read-only scouts supplied source-level API and sandbox-configuration research; the parent checked primary source and executed the probes. Their output is advisory, not formal review or acceptance.
- The pinned source's read tool can discover nested AGENTS.md independently of disabled project configuration. The successor must reject auto-loaded instruction/configuration inputs explicitly rather than silently omit them or claim that the config flag alone prevents loading. Maintain deny-by-default session permissions and the existing OS isolation. This implements the existing configuration/skill restriction; it grants no broader input or tool authority.
