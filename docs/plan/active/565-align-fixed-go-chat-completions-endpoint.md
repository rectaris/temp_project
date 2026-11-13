# Align the fixed Go transport with the documented Console Chat Completions endpoint

status: in_progress
primary_invariant: Every admitted Go request targets one documented fixed Go Chat Completions route while retaining credential isolation, exact per-request model/target authorization, client identity/session, bounded fail-closed behavior and disabled defaults; local proof never grants actual provider, payment, comparison or writable-backend authority.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual current describe CLI exit0 advertises https://opencode.ai/zen/go/v1/chat/completions, matching root/shared constant and root specification. Official current Harnesses documentation instead advertises https://opencode.ai/inference/go/openai/v1/chat/completions. Legacy live compatibility is unknown; no upstream request made.","kind":"existing_mechanism"}
  - {"evidence":"UpstreamTarget fixes TLS opencode.ai:443 and one path; only loopback test override is accepted. Existing socket/HTTP tests exercise authorization, credential stripping, User-Agent/session, redirects, denial, budgets and owner lifetime without actual Go inference.","kind":"existing_mechanism"}
  - {"evidence":"Root/generated modules are paired by existing alignment enforcement and installed Copier fixtures. Existing disabled config and model mapping need no change. Literal reference map identifies current operative callers; historical Plan425/member snapshots remain immutable, not migrated.","kind":"existing_mechanism"}
completion_conditions:
  - Use only https://opencode.ai/inference/go/openai/v1/chat/completions. Real local HTTP/socket consumers prove the default path, exact model/target authorization, parent-only credentials, stable client/session and fail-closed bounds. Add no retry/fallback, capability/model/account/payment change or actual provider call.
  - Fresh and supported-update consumers expose the same documented fixed route and generic paired service guidance while preserving project-owned product, policy, configuration, plan history and validation. Current fixtures use the new route; historical source snapshots and old denial cases remain historical/negative rather than operative aliases.
completion_witness_map:
  - {"condition_sha256":"sha256:66a183282a4c11441e5333f612dd5d7e4b82f4786015fdd83a9a92019966c4c9","witness":"python3 tests/test-sandboxed-plan-worker.py OrdinaryInferencePathTests BoundaryConfigurationTests AuthorizationGateTests CredentialBoundaryTests RequestAdmissionTests BudgetTests"}
  - {"condition_sha256":"sha256:29b715524baa08a6559866f24412b7220b792cfe5f1938fc012cec01237a5479","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/opencode_go_transport.py
  - template/.project-agent-workflow/scripts/opencode_go_transport.py
  - scripts/check-copier-template.py
  - tests/opencode_go_transport.py
  - tests/test-sandboxed-plan-worker.py
  - tests/validation_tools/external.py
  - tests/copier-update.sh
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - template/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md.jinja
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/agent/delegation-policy.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-sandboxed-plan-worker.py OrdinaryInferencePathTests BoundaryConfigurationTests AuthorizationGateTests CredentialBoundaryTests RequestAdmissionTests BudgetTests
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Use the documented fixed Go route in root/shared transport, callers and paired policy. Prove local HTTP and installed/update behavior, unchanged credential/authorization/session/failure bounds and disabled defaults; obtain exact-target independent clearance and all checks, then commit/publish/retire locally. Claim no actual Go, payment, comparison or whole-Issue acceptance.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:7824e92f144527c35d4d1e80f6c92bc00297ac1864250009f6b9fd32940bb211","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py OrdinaryInferencePathTests BoundaryConfigurationTests AuthorizationGateTests CredentialBoundaryTests RequestAdmissionTests BudgetTests"}
checked_summary_ja: Go中継の固定接続先を公式の現行APIへ揃える。

## Decisions

- Tier1, ordinary risk/ambiguity, one indivisible acceptance and ten exact existing paths. This is a single fixed-interface cutover under original Issue15 runtime/endpoint alignment, not a new controller or a new prerequisite invented from collateral output.
- Select only https://opencode.ai/inference/go/openai/v1/chat/completions from current official Console Harnesses docs. Preserve TLS host/port, Go service/operation/protocol and billing-route class. No legacy alias, retry, redirected destination, configurable public upstream or pay-as-you-go endpoint.
- Keep existing parent-only credential, stable User-Agent/session, per-request exact URL/model authorization, downstream-header/body stripping, limits and terminal refusals. Do not inspect/copy keys, change accounts/config/enabled capabilities/models/payment settings, invoke Go/models, or retry original425/478/521/542/559.
- Reuse the existing HTTP/socket fixture, preserving default path while overriding only loopback host/port/TLS. Replace obsolete copy/constant-only tests with the existing meaningful real-wire boundary; remove the obsolete test-class import without aliases. Keep existing independent alignment enforcement and full mandatory coverage.
- Migrate current policy/example test targets and generated service guidance with root. Preserve immutable historical plan/member snapshots and intentional invalid-route tests. Do not change execution controls, spec-index or validation authority.
- Publish the checked authoring transaction and retire it before preparing the separate sole plan-bound checkout. Carry accepted560 cumulative history, canonical reviewer registry and adopted necessity-1/control2b212a2f; no old stop is reopened or budget reset.
- Genuine native route/execution gate precedes product writes; retain exact-target preflight, necessity assessment, reservation, actual independent review/receipt, full focused/Copier and unchanged lint/smoke in this task environment. Actual formal failure enters diagnosis_required before any repair classification.
- After smoke update paired guidance/changelog, accept only the reviewed committed target, complete/archive/manage-publish locally and retire own checkout/branch. Reconcile original Issues14/15 with fresh public-effect gates; keep real subscription/data/no-extra-cost/runtime, comparison and writable promotion conditions open until proven. No push or controller adoption.

## Tasks

- [ ] Publish this checked authoring plan/index and retire its direct task. Prepare one plan-bound checkout and original-history execution; prove native review route/execution authority before product writes.
- [ ] Cut over only the fixed Go path in both modules and existing alignment predicate; migrate current operative policy/test consumers, paired generated guidance and meaningful real-wire regression without stale test imports or aliases.
- [ ] Exercise Root/shared describe, actual loopback HTTP/socket default-path and unchanged security boundaries; run full fresh/all supported update proof with project-owned contents/config preserved and no actual Go call.
- [ ] After actual smoke update guidance/changelog, get genuine final-target independent clearance and every unchanged focused/mandatory witness in the task environment. Commit only reviewed scope and record actual acceptance.
- [ ] Complete/archive/manage-publish exact local dev result and retire own checkout/branch. Reassess original Issues14/15 and next authorized requirement; reflect only proven conditions with fresh gates, not local-fixture or preparatory completion as whole-Issue success.

## Validation Notes

- Current owner authorizes autonomous Issue-feature development, Orca coordination and evidence-bound Issue updates/closure while retaining original conditions. No actual Go invocation, financial commitment, controller adoption or code push is inferred.
- Public primary references are https://opencode.ai/v2/docs/console/harnesses/ and https://opencode.ai/v2/docs/console/go/. Reader observed the current canonical route and Go Extra Usage conditions; old route live compatibility and new route real account acceptance are unobserved.
- Original Issue15 explicitly includes runtime/connection alignment inside a conjunction with entitlement, data/no-extra-cost and actual comparison. This is only its necessary interface component; whole acceptance and Issue14 promotion remain separate.
- LSP references returned method-not-supported earlier in this session; literal reference mapping covers both transport copies, alignment predicate, current service fixtures and Copier consumer. Source snapshot/member history and negative legacy-route test are intentionally preserved.
- The rejected unpublished Issue31 type-display proposal/input/audit and actual cancelled authoring work remain preserved externally. No product changes/genesis/commit/publication arose from it. Existing original4-question comparison and29 references were proven without it; Issue31/17 original bodies/checks remain exact and open.
- Orca run26c86e4b5a0b task3efbacc4d9a8 tracks this serial unit. Read-only coordinator ec3c45129c13 had empty write scope and its tab was released; its output is advisory, not this product review.
- Full audit, original selected Issue14/15 snapshots and task-bound evidence live under go-current-endpoint-private. Outer main transcript/hooks are not ingested; record them missing. No provider/account/credential/runtime substitution or old-run continuation.
