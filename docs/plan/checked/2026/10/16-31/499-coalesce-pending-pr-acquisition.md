# Coalesce and resume explicitly authorized pending PR acquisition

status: checked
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

- [x] Implement explicit pending-only acquisition and a finite optional pre-lock collection window using the existing collector and state.
- [x] Exercise grouping, empty/no-network, concurrent drainers, late receipts and interruption before/after replacement through actual root/delivered CLIs and installed consumers.
- [x] Obtain exact-target independent review and every unchanged focused/full witness; accept scoped product, archive and normally publish/retire, then synchronize only proven Issue evidence.

## Validation Notes

- Owner instruction: 提案の方針で進めよ。 The approved proposal separates implementation from deployment selection; full original requirements remain.
- Unnumbered audit and original CLI evidence are retained outside lifecycle records; audit sha256:e8d5e7378be0dcd5e6390572b283029aaf6819ef61b9fcbd9500d0e094e5c6e3. Existing installed loop already imports the extended consumer helper.
- Exact provisional plan/input/index bytes stayed unchanged through authoring validation in this task's own locked environment. Both original commands passed: lint output c9a60e8b57dc9d62c7e47e59cd2777c3dad464fdf61642e365c3869a256b1655 and smoke output 2440a09406a7e4267d04f756f20742ae2e2ea861abc72a9269514bfdea87fd4c. These are authoring prerequisites only; publish and retire this authoring task before admitting separate product execution.
- Authoring9830c356fd1fd848c805d184ad84b8bcc858185c was normally published to local dev; its exact task checkout and temporary branch are absent. Separate product499 was admitted through the adopted necessity-1 parent-direct path and canonical cumulative reviewer registry, preserving all stopped histories and unknown consumption.
- Five actual root/delivered consumer methods passed for empty/no-provider behavior, retained bot scope, missing authority, acquisition failure, fixed-window unlocked signed receipt, concurrent drainers, late hints and process interruption on both sides of replacement. Actual explicit PR24 acquisition served two caller hints together; an empty rerun succeeded with no gh on PATH and unchanged state bytes/inode. These are smoke/diagnostic observations, not the declared focused/full validation receipts.
- The first early installed run exposed an obsolete initial-whitelist assumption in a new fixture assertion after an existing later reconciliation. Actual current enrollment was preserved. The original diagnostic is retained; only that new assertion was corrected to compare exact pre-batch state, without changing product behavior, existing tests or validation authority.
- Read-only manual PR24 observation found all five inputs excluded by the current bot scope; exact-target classification refused without changing state. No bot permission or isolated repair authority was inferred. The comparison relay and account subscription/data-use/Extra Usage conditions remain unresolved; the browser account-read path was unavailable because its extension was not connected. Both broader requirements remain required and no model comparison or account change occurred.
- All six source-frozen early diagnostics passed after the two retained corrections; report64c0beabbe51774523408f44df313d5caf03d283fb686e773dac3c82475a18b6. A genuine native read-only final-target review returned none and was admitted through the canonical registry. No review or failure history was reset.
- Both original focused commands passed on targeta3c598f07dc79c64fe6e1895b39a7612ff0df6c0b1991c22d9af63b5c9731ce3: validation tools674 tests and fresh/all seven supported Copier updates. Captureb237d5258c38bbed1fa15245403ff4459dbb1dd86e0a36d8cc2d0a01b3faad4c retains complete output and ordered command digests.
- Unchanged authoritative lint and smoke both passed in this exact task's own locked environment, with tracked source and index frozen. Lint ran674 validation-tool tests and85 lifecycle tests; output digests are5eabd1f245470f0776ea3201ef95c9baeeb549589a98670b63e3f8f27254e8e9 and2884ffdd2f7540d8d4c9f0fbc8f87acccccdce0962eaea323f5b771aaa36a3b2. The original full capture and completion coverage are retained in the accepted execution journal's external evidence directory.
- Product662eb9a0662fd5b9faa679c6d93a0fb1bc95c80f contains only the exact reviewed six-path product and is canonically accepted. A local unsupported acceptance-flag request was retained; the existing continuation-evidence interface then admitted that same already-created commit, without another commit or validation replay.
- Two exact reviewed local feedback drafts were prepared through template-feedback.py: current-enrollment4392c763b009172adffc6187a2393e91f95dd590deb042785dc26524b3fb581c and source-freezeaf6823de4cd12e4f63472d8ced9f88e06f17df21dbd3fb3fd462d2701707d5d1. Attribution and originating template revision remain unknown; no tracked feedback record or controller change was made.
- The task markers above prepare only the unpublished lifecycle transaction. Observe normal completion/archive, managed publication to the exact local source and removal of this task checkout and branch before reporting success. Issue updates remain parent-owned subsequent effects and must preserve every broader unmet requirement. No remote code push, product-link change, operational deployment, repair authority or comparative benefit is claimed.
