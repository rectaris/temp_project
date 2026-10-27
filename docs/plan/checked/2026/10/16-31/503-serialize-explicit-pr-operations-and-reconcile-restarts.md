# Serialize explicit PR operations and reconcile durable progress after restart

status: checked
primary_invariant: For one enrolled PR and explicit operation identity, only its serialized exact request/source may advance durable advisory progress; receipt writers remain available, completed or uncertain stages never implicitly replay inference, and reconciliation preserves histories without application, formal acceptance or external-write authority.
task_types:
  - template_workflow
  - planning_docs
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
  - {"evidence":"Accepted501 product8d859c82230137125d6a66295b573bfc778d4b7b is normally published at d28c4f16c83fb541a64c66de166daa4f9aa3dcfb with its exact task retired. Existing sealed run/check/verify entrypoints and all required validation passed.","kind":"existing_mechanism"}
  - {"evidence":"Existing intake.state_lock/store_state provide private locking and atomic fsynced replacement; collect-pending coalesces retained hints. Current _run holds that intake lock through inference and saves classification before terminal report, identifying the concrete refactor and crash boundary.","kind":"existing_mechanism"}
  - {"evidence":"The completed real PR24 request/source/advisory report and independent quality rejection are privately retained. The actual existing report CLI exits0 without modifying those bytes, enabling retrospective non-inferencing reconciliation without another real evaluation.","kind":"existing_mechanism"}
completion_conditions:
  - One enrolled PR operation lock serializes generation while short intake locks preserve concurrent receipt hints and refuse changed head, finding, request or source before advisory state writes. No new effect or source-write authority is introduced.
  - Durable per-operation progress binds the exact request, source and original artifact directory before native stages. Repeated identities reconcile real terminal reports without inference; incomplete or uncertain execution refuses implicit replay while preserving every original operation.
  - Root, generated and supported updated consumers expose the same explicit run/reconcile behavior. Retained real PR24 is reconciled without a second inference or fabricated formal acceptance; original mandatory validation and all project-owned files remain preserved.
completion_witness_map:
  - {"condition_sha256":"sha256:6157123b2b7704e48b6ee6572fea084b0d5e7715775634014bb3531922c5150f","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:dd3ca2887aad2b10e022776772b5a12a2ac89c9a222e60fd19a6b40712248732","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:8e476816fbff4f88c542ad6e45e5f0b44cc3648cf13fcad0d5512f99f54c91a5","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/pr-review-repair.py
  - template/.project-agent-workflow/scripts/pr-review-repair.py
  - scripts/project_workflow/pr_review_repair.py
  - template/.project-agent-workflow/scripts/pr_review_repair.py
  - tests/validation_tools/pr_review_intake.py
  - tests/copier-update.sh
  - tests/smoke.sh
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
  - scripts/pr-review-intake.py
  - scripts/run-sandboxed-plan-worker.py
  - scripts/project_workflow/native_review_execution.py
  - scripts/project_workflow/process_runtime.py
  - scripts/project_workflow/parent_authority.py
  - scripts/project_workflow/worker_backends.py
  - references/validation.md
  - scripts/create-root-plan.py
  - scripts/plan-execution-state.py
  - docs/plan/checked/2026/10/16-31/501-bind-pr-candidates-to-canonical-acceptance.md
  - docs/plan/checked/2026/10/16-31/502-repair-rendered-routing-in-bootstrap-fixtures.md
required_specs:
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Explicit local PR processing reuses coalesced acquisition and existing sealed generation, serializes the enrolled PR without blocking receipt persistence during inference, durably records exact phase/artifact bindings, and reconciles completed or interrupted operations without implicit duplicate inference, source apply, formal clearance or remote effects.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:731d7fe1eaa2312eff2fad4c1bb4516db6e7def96173467414e3dcf2b75328b2","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Accepted501 is uniquely checked and normally locally published at d28c4f16c83fb541a64c66de166daa4f9aa3dcfb with product8d859c82230137125d6a66295b573bfc778d4b7b and its exact worktree/temporary branch absent. Preserve every stopped and accepted prior execution.
  - Owner says 提案の通り再開せよ。 and earlier selected 明示CLIで1巡. The actual PR24 cycle is already complete; use retained data for reconciliation and do not start another actual PR model inference or infer any remote/resident/payment authority.
  - Publish this checked authoring transaction before implementation in its own exact bound worktree, preserving unchanged mandatory validation and adopted control authority.
checked_summary_ja: 明示したPR処理を直列化し保存結果から再開状態を照合する

## Decisions

- Tier2 parent-direct for concurrency, durable execution and external-inference safety; keep necessity-1, canonical registries and every retained count/unknown/stop.
- Use one owner-private operation directory derived from each enrolled intake-state path, a separate per-PR lock, stable explicit operation-id records and a small active pointer; reuse existing atomic private storage instead of a new execution controller.
- Keep run explicit and add non-inferencing reconcile. Default identity binds the exact request; an explicit different operation-id denotes a separately authorized invocation, never a silent retry. Preserve all prior records and never replay an incomplete or uncertain stage.
- Release intake locks around inference and candidate validation. Reload exact binding/source before advancing or classifying; preserve refresh hints saved concurrently. Reuse existing collect-pending only on explicit selection and do not label a retained no-pending observation fresh.
- Bind phase and output directory before native stages. Reconcile genuine terminal reports and exact digest/source/request bindings; missing or contradictory artifacts remain unknown and block implicit generation. Explicit retrospective adoption reads the retained candidate, not regenerated output.
- Keep all operational results advisory, unapplied and without formal or remote authority. Accepted501 remains the only existing adapter for genuine already accepted parent evidence. No resident service, scheduler, provider/account/model/settings change, payment, implicit second actual PR inference, push, PR write or PR merge.
- Keep implementation in existing mirrored modules and the closed sealed bundle. Migrate existing local callers, add deterministic actual CLI concurrency/crash scenarios and supported generated/update smoke, and run all unchanged declared validation.

## Tasks

- [x] Implement private per-enrolled-PR operation serialization and exact source/request-bound durable phases around existing explicit run without long-held intake locks.
- [x] Implement non-inferencing reconciliation, stable-identity replay prevention and explicit retained-candidate adoption, preserving uncertain effects and original artifacts.
- [x] Connect optional existing coalesced acquisition and preserve queued receipt hints through compare-before-write classification; migrate existing callers and mirror CLI/specification.
- [x] Exercise actual root/generated and supported-update concurrency/crash/stale/no-replay behavior and retrospective real PR24 reconciliation without new inference; update the scoped changelog.
- [x] Obtain genuine exact-target independent clearance, run every unchanged full focused and authoritative command, then commit and canonically accept only this product.
- [x] Complete/archive and normally publish locally, retiring the exact task worktree/branch without remote or resident effects.

## Validation Notes

- Owner instruction: 提案の通り再開せよ。 Preserve the entire approved operational requirement and the already completed one-cycle boundary.
- Full unnumbered decision audit is private under explicit-pr-operating-integration-20261028/decision-audit.json. The earlier read-only audit is retained as history; this plan is implementation authorization only after checked authoring and publication.
- The original structured input's integer tier representation was refused before effects; its bytes and refusal remain private. The second input uses the established string representation and passed the existing full requirement/scope/condition/witness check. No requirement, scope, acceptance or safety condition was changed.
- Coherent staged plan/index authoring passed both unchanged scripts/lint-project-workflow.sh and tests/smoke.sh in this exact task's locked environment. Plan/index/HEAD/staged content and accepted501/old-stopped501 state stayed fixed; full private captures remain in explicit-pr-operating-integration-20261028/authoring-validation.json. These are authoring prerequisites, not operational product validation.
- Accepted product commit: `c8f6a54e5f72223ffc4a3df026799698cb87fd4b`; exact reviewed target `sha256:fe49e79df4befbc94bb39a3ebe46840fc7b90d54c920b888c14152746997f315`. Canonical schema8 implementation acceptance event `sha256:9c27400e7643bc5236beab437a7c9ff4915ac878d10d3aa6ea97c528673ea3c3` binds the actual committed descendant and all current passing captures.
- Four genuine original-native `gpt-5.6-sol` high review requests and their original receipts remain retained. Initial durability/history/liveness findings received failing-before/passing-after regressions. The third review's mirror-absence claim was contradicted by its own omitted-path command and actual tracked scoped evidence; its Low permission finding was reproduced and fixed. The fourth complete ten-path review cleared with no findings, receipt `sha256:51094357ea6153a66917667345964aa2a42e03e068451b0be0df22fc0b780094`.
- Current bounded preflight: thirteen consumer-visible cases pass, including real concurrent processes, killed judgment, no replay, late finding/request changes, preserved receipt hints, historical report integrity and exact private permissions. An actual fsync trace confirms the private progress parent is synced before judgment; no host power-cut test was performed.
- Full focused validation passed unchanged in this task's own locked environment: `python3 tests/test-validation-tools.py` (704 tests) and `tests/copier-update.sh --require-copier` (fresh and updated installed CLI behavior included). Exact output digests: `sha256:063fbfc02ffea6e48782275e9dd40870c468c3c4d59de75c32fcf77bc029e6ef` and `sha256:d9547832d5275441aa92c73901913f4f09990e031cfc72a3c1211603986d6c75`.
- Full authoritative validation passed unchanged: `scripts/lint-project-workflow.sh` and `tests/smoke.sh`, output digests `sha256:528209e7bc84a49a8cc8d5b6b7540d48d415b6fa7109e421ae1d7863642ab6fe` and `sha256:d3f49953e33e5e1b2f32b8d950f3f004c3cc871645e5c5afc11880c298f89256`. Reviewed scoped bytes, executable bits, specification digests and direct-review identity remained unchanged across both full stages.
- Actual retained PR24 was reconciled repeatedly through the sealed CLI with no native arguments or new inference. Its original source/request/intake/report digests stayed exact; the original unapplied quality rejection was not converted to formal acceptance. Interrupted historical consumption remains `not_observed`, separately from reconciliation starting no inference.
- Full private execution, native, before/after and validation captures remain under `explicit-pr-operating-integration-20261028`. Original stopped501 and accepted501 histories are preserved; no model/account/provider/settings switch, second actual PR inference, remote write, push, merge, payment or resident service was authorized.
- One local-only improvement draft records the observed reviewer path-selection omission under `.agent-artifacts/template-feedback/native-review-omitted-admitted-module-20261028.json`; template revision and attribution remain unknown. No tracked feedback record or external report is saved.
- This final lifecycle checklist is provisional authoring for one managed local publication transaction. Completion is reported only after canonical completion/archive gates, local source-branch publication and exact task worktree/branch retirement succeed; it grants no remote-publication authority.
