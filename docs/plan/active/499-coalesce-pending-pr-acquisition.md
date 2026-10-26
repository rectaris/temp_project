# Coalesce and resume explicitly authorized pending PR acquisition

status: in_progress
primary_invariant: Explicit pending-only acquisition coalesces retained requests under the existing lock, skips an empty queue without provider effects and preserves pending hints, observations and decisions across interruption; no new authority or store is created.
task_types:
  - template_workflow
  - planning_docs
  - security
  - external_services
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual current CLI refuses collect-pending with exit1 and empty stdout before state/provider effects; before-cli-01.json retains the original request/output.","kind":"reproduced_defect"}
  - {"evidence":"Accepted498 already checkpoints signed pending hints and retains them on failure. Existing collect reads/reconciles/serves under state_lock and atomically replaces state; pending-only dispatch and an optional pre-lock fixed window reuse this path without a new store.","kind":"existing_mechanism"}
completion_conditions:
  - Explicit collect-pending waits an optional finite fixed window without holding the state lock, then acquires all captured pending IDs once. Concurrent drainers reread state and skip an already drained batch without any provider call or state replacement; target and bot enrollment cannot expand.
  - Authorization/acquisition failures and interruption before final replacement retain pending hints and old observations/decisions. A fresh pending-only invocation recovers. Interruption after replacement is reconciled from actual state without refetching served IDs; late notifications stay pending.
  - Actual root, fresh and every supported updated CLI consumer exercises grouped pending acquisition, empty/no-network behavior and failed-read recovery while legacy output, limits, private storage and project-owned code/configuration/history remain unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:18a31d126d239c14ee128304e1a0efa697b53992ac0ae184a7171a3691a9ecbc","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:1bd051519ce0747fd2729013eecd9420c228dbbcbfea9eec46f5f6f18628a507","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:c51d81462ce8d58c1676652ef0af3576dc9d41ac131dba5f72d8a8dcda41c8fc","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - tests/validation_tools/pr_review_intake.py
  - tests/copier-update.sh
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
  - scripts/create-root-plan.py
  - scripts/pr-review-intake.py
  - scripts/check-external-service-policy.py
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/498-connect-authenticated-refresh-to-collection.md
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
  - Root and installed collect-pending groups retained requests in an explicit fixed window, acquires only pending work under the existing exclusive lock and resumes from actual saved state after interruption. Preserve target/bots, authorization, privacy, defaults, limits, validation and all old observations; grant no background service, repair or publication authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:09119dc3dafc853593fce07d25b8180d27c4b1fb95fa03117c09e6e076dc690c","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Accepted498 is published at c5d25bb3e74f4402e817627ee3ac18a68fae8ac3 with exact task resources absent; preserve retained478 and every broader unmet requirement.
  - Publish checked authoring before product execution. No deployment, push/reply, new payment or model comparison is authorized by this bounded read implementation.
checked_summary_ja: 未処理の取得要求を集約し、中断後に再開する

## Decisions

- Tier1; one acquisition-coalescing invariant and exactly one acceptance; serial parent_direct necessity-1 with canonical cumulative history.
- Add collect-pending --repository --pr --state --wait-seconds with optional exact provider/task read assertions. Use a fixed finite 0..30 second window before locking, not quiet-period debounce.
- Under the existing lock validate enrollment, capture pending IDs, skip empty without provider calls/replacement, otherwise reuse collector/reconcile/atomic serving and retained bots.
- Preserve all existing commands and formats. No new state schema, queue, retry, scheduler, credentials, remote writer or execution authority.
- Failure/restart tests observe actual persisted state and process interruption, never infer acknowledgement or power-loss durability from output.

## Tasks

- [ ] Implement explicit pending-only acquisition and a finite optional pre-lock collection window using the existing collector and state.
- [ ] Exercise grouping, empty/no-network, concurrent drainers, late receipts and interruption before/after replacement through actual root/delivered CLIs and installed consumers.
- [ ] Obtain exact-target independent review and every unchanged focused/full witness; accept scoped product, archive and normally publish/retire, then synchronize only proven Issue evidence.

## Validation Notes

- Owner instruction: 提案の方針で進めよ。 The approved proposal separates implementation from deployment selection; full original requirements remain.
- Unnumbered audit and original CLI evidence are retained outside lifecycle records; audit sha256:e8d5e7378be0dcd5e6390572b283029aaf6819ef61b9fcbd9500d0e094e5c6e3. Existing installed loop already imports the extended consumer helper.
- Exact provisional plan/input/index bytes stayed unchanged through authoring validation in this task's own locked environment. Both original commands passed: lint output c9a60e8b57dc9d62c7e47e59cd2777c3dad464fdf61642e365c3869a256b1655 and smoke output 2440a09406a7e4267d04f756f20742ae2e2ea861abc72a9269514bfdea87fd4c. These are authoring prerequisites only; publish and retire this authoring task before admitting separate product execution.
