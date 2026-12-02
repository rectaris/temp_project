# Run read-only capabilities through the isolated OpenCode V2 API

status: checked
implementation_mode: parent_direct
replan_sources:
  - docs/plan/active/388-run-read-only-capabilities-with-approved-opencode-runtime.md
replan_contract: docs/plan/replanned/contracts/388-run-read-only-capabilities-through-opencode-v2-api.json
successor_plans:
  - docs/plan/active/389-run-read-only-capabilities-through-opencode-v2-api.md
inherited_acceptance_digests:
  - sha256:6a93344caf98fde95f6920a3db153727b5203c0bc6f8700503494d5c2c64b59c
  - sha256:2c6b904e8013fa92f54ad13d9707d3d2ad62ba0d96eca963e72e395529132af0
  - sha256:518cd64e6d0416977a47728c0c8c65705c78b4d993a7b86279942f16329a2426
integration_source_ids:
  - 388
primary_invariant: The parent-approved, digest-pinned OpenCode runtime obeys a read/glob/grep-only model tool policy inside a credential-free, relay-only sandbox over exact read-only input copies; malicious-runtime source interpretation is explicitly outside the owner-approved guarantee.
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
  - {"evidence":"With actual per-call authorization, pinned OpenCode 2.0.15 CLI run output loses terminal events. The retained real-runtime regression fails closed. Source analysis links this to early noninteractive finalization; stopped 388 records the exact evidence.","kind":"reproduced_defect"}
  - {"evidence":"v2-probe.py used the same pinned executable, isolated authenticated serve --stdio, actual policy authorizer and local fake upstream. It observed the answer, execution.succeeded, matching durable idle/succeeded and assistant stop; source/ref/index stayed unchanged.","kind":"bounded_prototype"}
  - {"evidence":"The V2 prototype completed a real read of docs/guide.md with only glob/grep/read advertised. Shell requests and missing terminal finishes were refused; the provider credential was absent from sandbox output. No real inference, installation or upgrade occurred.","kind":"bounded_prototype"}
  - {"evidence":"All twelve promoted candidate paths already implement approved-byte copying, explicit enablement, exact readonly snapshots, checked credential relay, bounded evidence and hostile-runtime host confinement. Their prior preflights are not successor acceptance.","kind":"existing_mechanism"}
completion_conditions:
  - The generic command retains native Codex resolution without a process and obtains an answer through an isolated authenticated OpenCode V2 API using a bounded task, exact model, explicit inputs and parent-approved executable SHA-256.
  - The executable is copied and digest-verified before any probe or request; missing or mismatched approval is refused without executing it, and source-path replacement cannot change the executable used after approval.
  - Reject absolute, traversing, linked, non-regular, secret and auto-loaded configuration/instruction inputs explicitly; snapshots remain complete and read-only. No host home or credential, non-relay network path or source/ref/index mutation is exposed.
  - Under the owner-approved CLI trust assumption, real OpenCode offers only read/glob/grep and refuses model-requested shell/exec/subagent actions and repository config/plugin/MCP/skill loading. Hostile-runtime in-process interpretation of admitted source is not a claimed protection.
  - A request returns bounded advisory evidence with exact file/symbol references, source digests, uncertainty and confidence, keeping requested backend/model separate from observed runtime identity and never treating a digest, version or local fixture as provider inference proof.
  - Refuse launch/cancellation/JSON/Unicode errors, failed tools, permission requests, model drift, 429/500, timeout, feed loss, unfinished tools and incomplete outcomes boundedly, without retry or fallback. Observe errors while waiting; never accept HTTP 204 or text alone.
  - Use one fresh API session and parent input ID. Require an uninterrupted event feed through execution success, complete paginated history, the matching typed durable outcome and final assistant stop. Keep system-only Python, private server lifetime and checked relay ownership.
  - Root/template registry, invocation and backend copies remain byte-aligned and inventoried under the existing Copier-template alignment check.
completion_witness_map:
  - {"condition_sha256":"sha256:f8980570d60e196a8cae722664d13c6302b086b0f12d8490b4e55231a6bd1a88","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:9dd08ea2f188a5aa074868d4e96d0bd001bb277d33955e62678fca4bd7d2d61e","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:924038e80f6eb8cfe6316332a5990aec672a0537688b3b660ed304172a4e8fcb","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:65cc44ea2add3dda3213928f1ae9b98241fbe7cecc3d969f2bed1e7595f6e051","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:51fcbe540b4e007a82bbd8bfccf4e58a96a99564bb086b2ffdb026c75a173053","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:d88392bb3a49a7305f12f908e06719993371b7b1b649d72751a1a53455cef32a","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:4a4d9dbc15c61c5fc35dbde08633363b7646b250832d7db2eec4a92d6076cc21","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:1071aa34796a2eaeea4026de7fe44e18119466b463bc9f0578507652aac3bd8f","witness":"python3 scripts/check-copier-template.py"}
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
  - docs/plan/replanned/2026/09/16-31/388-run-read-only-capabilities-with-approved-opencode-runtime.md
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
checked_summary_ja: 固定したOpenCodeの隔離APIを使い、読み取り専用調査の回答と実行完了を確認する。

## Decisions

- Fix these executable bytes: The complete contents of the CLI executable the parent reviewed and approved, identified by its expected SHA-256.
- Apply this safety premise: The owner-approved assumption that the reviewed and fixed CLI obeys its tool restrictions, excluding prevention of malicious-runtime in-process source interpretation.
- Preserve the three inherited acceptance strings and digests for lineage. Apply the following explicit owner-authorized amendment to item 2, rather than silently claiming the original malicious-runtime guarantee: the CLI executable is reviewed, approved and fixed by the parent; preventing that malicious runtime itself from interpreting readable repository bytes is no longer required. Model-requested shell/exec operations remain forbidden, and all host credential, input, write, plugin/MCP/skill and provider restrictions remain required.
- The owner selected 「安全条件を維持して再構成・続行」 and then, after the stronger counterexample, 「CLIを監査・固定して信頼する条件へ変更」. The latter selection explicitly authorized the preceding safety amendment. No other requirement or acceptance authority changes.
- Keep parent-direct implementation, parent-owned adoption/review/validation/lifecycle/publication, the generic Capability Registry and WorkerBackend boundary, optional repository_exploration enablement and the unchanged native Codex default. Preserve every promoted product change as candidate work, not accepted work.
- Require an explicit expected executable SHA-256 from the parent at invocation, verify a private executable copy before any feature probe, and execute that same copy. A matching digest identifies approved bytes; it does not itself perform or prove an audit. Keep the exact model configuration and credential relay contract unchanged.
- Test host confinement with the hostile fake CLI and test model tool restrictions with the installed approved CLI using synthetic local provider responses. Do not claim the hostile fixture proves that a malicious runtime cannot interpret source. No installation, authentication or real provider inference is authorized by these conformance tests.
- Resolve the prior review's bounded-input, parser, evidence, launch/cancellation and short-write defects. Remove the unused task-file path rather than add an unrelated file-admission interface; retain the bounded inline task. Treat all prior review findings as evidence requiring parent assessment, not automatic permission to broaden scope.
- Stop terminal error events during process supervision as well as classifying final output. Preserve bounded process teardown and transport refusals, without promising to retract a request already in flight when an error is observed.
- Keep root/template counterparts byte-aligned, register source inventory and document the approved-runtime requirement in the invocation and module guidance. Plan 405 remains responsible for default configuration seeding and plan 406 for broader discovery documentation.
- The owner selected 「V2サーバーAPI方式を実証して続行」. The bounded prototype established answer plus actual execution completion. Replace CLI run event-output consumption with the private native V2 HTTP API; do not reopen stopped 404 or 388 execution ledgers.
- Start serve --stdio --hostname 127.0.0.1 --port 0 inside the existing network namespace. Hold stdin as its lifetime lease, authenticate loopback control with a fresh server-only password and validate readiness/version before creating one fresh session. Keep provider credentials solely in the unchanged parent relay.
- Subscribe before prompting and require server.connected. Correlate one parent-created user input ID, its inbox delivery and all session events. Read the whole bounded unfiltered message timeline to exhaustion after wait; HTTP 204 discards generation failure and is not success evidence.
- Accept only execution.succeeded with its event-derived idle/succeeded record, settled allowed tools and final assistant finish stop on the exact model. Refuse relevant permission/form requests, retries, step/tool failures, malformed/truncated feeds, conflicting input or outcomes and unbounded pagination. Do not cancel the feed merely because wait returned.
- Explicitly deny every session tool by default, then allow read/glob/grep and deny external_directory. Reject automatic instruction/configuration inputs including nested AGENTS.md at admission; project-config disable alone does not stop that read-tool discovery. Never silently rewrite the admitted file set.
- Preserve prior digest, parser, snapshot, cancellation and hostile-host-confinement regressions. Update real conformance to use the actual policy authorizer and native API, test a real allowed read and forbidden tool requests, and verify command-level completion without model credentials leaving the parent relay.
- The parent retains the original managed 404 worktree identity for retained reconstruction publication and final retirement. Initialize a fresh ledger and independent reviewer registry after publication. Inherit no standing review-continuation authorization or spent review slots.

## Tasks

- [x] Publish only the schema-4 lifecycle transition while retaining all twelve candidate product paths; initialize a fresh parent-direct ledger and route evidence in the original bound worktree.
- [x] Replace CLI run output parsing with a bounded authenticated private V2 server API client, concurrent event supervision, complete history audit and owned teardown; mirror backend changes.
- [x] Complete explicit input/configuration admission and preserve executable approval, native default resolution, snapshot integrity, evidence schema and the unchanged parent credential relay.
- [x] Update deterministic regressions and real-runtime conformance with actual authorization, allowed read, prohibited tools, incomplete outcomes, identity mismatch, feed loss and pagination bounds; exercise the shipped command.
- [x] Run disposable-copy adversarial preflight, obtain fresh independent review of the exact patch and resolve findings only within the governed budget.
- [x] Run declared focused checks and the unchanged authoritative suites once for the acceptable candidate; complete records, commit and publish locally through the original 404 binding without pushing.

## Validation Notes

- Reconstructed after the owner-authorized V2 API prototype. The 388 archive retains the failure, source analysis, exact runtime pin and local evidence paths. Prototype evidence supports feasibility only; it is not independent review or acceptance.
- Inherited acceptance item 2 is subject only to the recorded owner amendment: trust the audited fixed CLI, without claiming prevention of malicious-runtime in-process source interpretation. All model-tool, host credential, write, input, configuration, plugin/MCP/skill and provider restrictions remain required.
- Integration gates retain their existing references and resolve through checked plans 359 and 410, plus 386, 416, 418 and 387 for the Evaluation Controller, as recorded in the source archives.
- The complete requirement/scope/condition/witness correspondence is checked through create-root-plan.py before its rendered product contract is embedded in the schema-4 reconstruction. Reconstruction-specific lineage and parent-direct metadata are supplied by the separate atomic reconstruction contract.
- Published the reconstruction as `fdd69876f7ece594b432f2f37ce68445c907a221`; accepted product commit: `f679276c26e2d1fc5a93e42ae5c4960d496839fc`. Product changes are confined to the twelve declared files; the original credential transport is unchanged.
- Retained parent-owned evidence under `/home/rectaris/.local/state/project-agent-workflow/plan-389-20260930/`. Four fresh read-only Sol reviews reported, in order, `Medium,Low`, `Medium,Low`, `High,Medium`, and `Medium,Low`. Each stopped epoch remains unchanged; no review budget was reset through reconstruction or a new session.
- After the first review the owner selected 「同じ計画で上限4回まで続行」 in this task conversation. Separate bound authorizations admitted epochs 1, 2 and 3 through the existing continuation commands; no retrospective standing authorization was registered. The shared continuation registry and reviewer registry retain all four admissions.
- The final disposable-copy preflight passed 43 tests, template alignment and 28 deliberate safety mutations with failing mutated cases and passing restored cases. Earlier preflight evidence also retains two insufficient regression assertions and one missing test argument; these test defects were corrected without weakening requirements.
- Corrected private snapshot permissions, preparation and teardown cancellation, policy-checker exceptions and credential inheritance, contiguous fresh-session durable events, conservative forwarding evidence, trusted system Bubblewrap selection, exact managed-module layout selection and independent relay-error precedence. Durable sequence checking applies only to this fresh, non-forked session; ephemeral permission events still depend on the uninterrupted trusted-runtime feed.
- The fourth review left an unbounded credential-file read and an uncaught extreme numeric conversion. The owner then selected 「2件の限定修正と検証を承認」. The separate owner-resolution ledger admitted only the root backend, its template counterpart and `tests/opencode_go_helpers.py`; no fifth review or new plan was created.
- That bounded correction caps credential-file reads at 8192 bytes, retains owner-only regular-file and credential-shape checks, observes cancellation between bounded reads, closes the descriptor on refusal, and converts unusable numeric limits into a configuration refusal. Three focused correction scenarios passed, including actual SIGTERM during reading, a 64 MiB sparse-file refusal and a valid multi-chunk credential.
- In the task worktree's own `uv run --locked` environment, the declared focused suite passed once: `python3 tests/test-sandboxed-plan-worker.py` ran 320 tests successfully, and `python3 scripts/check-copier-template.py` passed. The unchanged authoritative suite then passed once: `scripts/lint-project-workflow.sh` and `tests/smoke.sh`, both exit 0. Exact command results and output digests are in `owner-resolution/focused-report.json` and `owner-resolution/authoritative-report.json`.
- The shipped invocation completed with approved OpenCode 2.0.15, the actual policy authorizer, a credential file and one local synthetic upstream response. Source files, Git refs and the index were unchanged; the answer referenced the admitted guide. Real conformance also exercised an allowed read and denied shell/execute/subagent/bash/task requests. No Go-provider inference, CLI installation, upgrade or authentication occurred; provider model execution remains `not_observed`.
- After reviewing those results, the owner separately selected 「検証済み修正を最終受入れ」. `owner-resolution/acceptance.json` binds that statement to the exact correction and both validation events. The owner-acceptance event and completion/archive gates passed before product commit; this is owner acceptance after four reviews, not a claim that a fifth independent review cleared the correction.
- Helpers were read-only source investigators and independent reviewers with no write authority. The main session retained all implementation, evidence assessment, validation, lifecycle, commit and publication decisions. No public links changed; plans 405 and 406 retain their separate configuration/discovery documentation scope.
- The task owner lease expired before commit. `prepare` could not resolve the original active 404 file after reconstruction; the supported `resume` command renewed the same recorded task binding and verified its existing environment without resync. No hook was bypassed and no alternate worktree or task identity was created.
