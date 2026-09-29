# Run read-only capabilities with an explicitly approved OpenCode executable

status: in_progress
implementation_mode: parent_direct
primary_invariant: The parent-approved, digest-pinned OpenCode runtime obeys a read/glob/grep-only model tool policy inside a credential-free, relay-only sandbox over exact read-only input copies; malicious-runtime source interpretation is explicitly outside the owner-approved guarantee.
replan_sources:
  - docs/plan/active/404-run-read-only-capabilities-through-opencode-go-backend.md
replan_contract: docs/plan/replanned/contracts/404-run-read-only-capabilities-with-approved-opencode-runtime.json
successor_plans:
  - docs/plan/active/388-run-read-only-capabilities-with-approved-opencode-runtime.md
inherited_acceptance_digests:
  - sha256:6a93344caf98fde95f6920a3db153727b5203c0bc6f8700503494d5c2c64b59c
  - sha256:2c6b904e8013fa92f54ad13d9707d3d2ad62ba0d96eca963e72e395529132af0
  - sha256:518cd64e6d0416977a47728c0c8c65705c78b4d993a7b86279942f16329a2426
integration_source_ids:
  - 404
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
integration_gates:
  - docs/plan/checked/2026/09/01-15/359-isolate-opencode-go-inference-credentials.md
  - The Issue #14 foundation plan must reach a checked archive before this plan starts. It adds the managed Capability Registry in docs/agent/capability-registry.json and its template copy, and the WorkerBackend boundary with CodexBackend in scripts/project_workflow/worker_backends.py and its template copy, while every capability still resolves to the unchanged Codex path.
  - The Issue #15 minimal Evaluation Controller must reach a checked archive before this plan starts, so that one controlled run uses fresh Git state, isolated HOME, TMP and XDG directories, a fresh independent verifier and Plan-319-compatible run observations compared by the existing compare-harness-runs.py.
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

- [ ] Publish the reconstruction with all twelve dirty product paths promoted intact to this successor, then initialize its fresh parent-direct ledger, registries and route evidence in the retained bound worktree.
- [ ] Implement verified executable copying, explicit parent digest admission and system-only launcher selection; update invocation guidance and both template counterparts.
- [ ] Resolve the confirmed input/parser/evidence/supervision/snapshot defects and preserve all original default-resolution and relay behavior.
- [ ] Add deterministic regression cases for approval mismatch and replacement, parser/Unicode bounds, launch/cancellation, short writes and prompt terminal error handling; verify real CLI model-tool denial and hostile-fixture host confinement separately.
- [ ] Run disposable-copy adversarial preflight, obtain fresh independent review of the exact patch and owner-amended acceptance, and resolve findings only within the governed budget.
- [ ] Run declared focused checks, then the unchanged authoritative suites once for the acceptable candidate; complete the plan records, commit and publish locally through the original 404 worktree binding without pushing.

## Validation Notes

- Reconstructed from stopped plan 404 following the two owner selections recorded above. Original counterexamples, review receipt and feasibility observations remain in the 404 archive and private `~/.local/state/project-agent-workflow/plan-404-20260928/` directory. No existing preflight observation is successor acceptance.
- The amended trust assumption is explicit: executable integrity plus a bounded runtime conformance audit establishes which trusted implementation is being exercised, not impossibility of malicious native code interpreting its inputs. The runtime audit must check actual tool exposure, denied tool calls, hostile configuration isolation and the existing relay path for the exact executable digest.
- Integration gates retain their existing references and resolve through checked plans 359 and 410, plus 386, 416, 418 and 387 for the Evaluation Controller; checked evidence is already recorded in the source notes. Preserve those obligations and their validation authority.
