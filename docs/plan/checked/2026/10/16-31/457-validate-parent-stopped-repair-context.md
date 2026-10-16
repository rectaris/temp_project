# Validate parent-published repair deferral without changing activation authority

status: checked
primary_invariant: A classified repair-required source may be read and corrected after its parent-published deferral only while every protected requirement and append-only historical record stays intact; read-only restoration never grants activation or old-run authority.
task_types:
  - current_work
  - template_workflow
  - security
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"After exact owner adoption59339a8 was published in7d6dc7f, one actual current-work read refused the retained454 source. Its exact Git delta contains only in_progress to deferred and six appended Validation Notes; no requirements changed and no correction was attempted.","kind":"reproduced_defect"}
  - {"evidence":"General validate_lifecycle_evolution excludes live deferred by design. Existing necessity_repair_source instead constrains permitted manifest differences and uses validate_lifecycle_body_transition for task markers and append-only notes. Reuse that narrow comparison in both helper callsites, not the general activation rule.","kind":"existing_mechanism"}
  - {"evidence":"A text-only offline prototype using the existing parser/body validator accepted the classified parent-deferral shape and refused changed acceptance, scope and existing notes. No real execution, source metadata or control authority was modified.","kind":"bounded_prototype"}
  - {"evidence":"Independent source diagnosis identifies both stopped_context and capture_source as affected and the missing pre-correction deferred fixture. The named Issue39 procedure permits necessary same-purpose correction with existing owner delegation, new exact review/full checks and separate corrected-version adoption, not a new ledger or general maintenance exception.","kind":"existing_mechanism"}
completion_conditions:
  - An exact independently confirmed repair_required source whose parent published deferred plus append-only notes is restored and eligible for its existing immutable correction without rewriting live metadata or reopening the stopped execution.
  - Frozen-source capture accepts the same legitimate parent deferral while retaining exact patch, index, custody and original history binding; protected manifest fields and existing-note rewrites remain refused.
  - Only the helper-local confirmed-repair comparison changes; general reconstruction/activation, predecessor verification, policy adoption, independent review, authoritative command admission and all product-event boundaries stay unchanged.
  - Root and generated helpers remain byte/mode aligned through existing registered distribution checks, and the changelog describes this bounded retained-deferral behavior.
  - Existing authoring, policy, lifecycle and validation consumers retain their rejection behavior without any parser, validator, schema or authority-file change.
  - Actual updated generated consumers complete correction, checked authoring, independently accepted archived repair and permitted fresh source with pre-existing deferred metadata, preserving original stopped bytes and unresolved findings.
completion_witness_map:
  - {"condition_sha256":"sha256:88ce7b194c6a214010e91900bf28134c93da1edf112801c46eebe640bbed2856","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:bfc603effb7012e7c1da0ea1e1dff2983af3e6caea1b814a370700cb4b8f235a","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:fc8d7f73ed9d714aa9387c1547a784b73f1bc8a7ede6098307321a80d1256195","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:6ac38ca8e681933a15e53753ddcfba2fca62e24bf07bcbd693ac33508d8919e2","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:c1d89e58bb542659a3879dbb27254c29c530b78bac76c566c4f0df15a53a2114","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:143abebbbf6771336dfc2990fe78eb4cba3acc7ed6e66e3834cdab2f74392d29","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/repair_validation.py
  - template/.project-agent-workflow/scripts/repair_validation.py
  - tests/test-plan-execution-state.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/plan-execution-state.py
  - scripts/restructure-plan.py
  - docs/agent/delegation-policy.json
  - docs/plan/checked/2026/10/16-31/456-check-and-correct-stopped-repair-validation.md
  - docs/plan/active/454-prepare-current-native-review-inputs.md
  - references/validation.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - python3 scripts/check-copier-template.py
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - An operator can inspect and formally correct a legitimately parent-deferred classified repair source through existing CLI paths without editing its stopped records or making it runnable.
  - Scope, requirement, predecessor, other stopped/shelved metadata, existing notes, custody and target drift remain rejected; the bounded reader fix does not broaden general activation or product authority.
  - Root, generated and actual updated installed consumers retain the complete accepted-repair and fresh-source path, paired distribution and unchanged mandatory verification.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:d4506c511045e0295d43ff6c85394c3227d6b105c83f63074cc1d37a272e551b","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:568e0709880b797dd5052396cf04845eb033343e51d1ace47bb671f02af71d86","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:d4201bf9110243a4a9b81d69573577bbebcb3de409d85d942db7e7eba70648a3","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 親が記録した修復停止を要件と履歴を保持して検証する

## Decisions

- Use only the continuing named Issue39 parent-owned implementation procedure for this same-purpose confirmed defect. Preserve checked456, adopted59339a8 and real454 originals; initialize no replacement execution ledger or reviewer registry and obtain no review-budget reset.
- Implement a private helper-local classified-stop comparison using existing protected-manifest equality and validate_lifecycle_body_transition, permitting only status and optional completion_deferred_reason in the recorded parent deferral. Reuse it in stopped_context and capture_source; leave general lifecycle evolution and separate repair-predecessor verification unchanged.
- Keep current baseline behavior outside the narrow in_progress-to-deferred retained-stop case. Protect every other manifest field, especially replan and shelved metadata, and never rely only on body projection.
- Place installation and frozen-source plan/index in deferred with append-only notes before correction in the existing actual CLI fixture. Retain source patch/index/history assertions and add protected-field and note-rewrite counterexamples without weakening gates.
- Keep all candidate control confined to offline fixtures. The present owner adoption binds59339a8 only; after independent acceptance and local publication a separate exact corrected-version/application-scope owner choice is required.
- Root/template helper alignment and existing distribution registrations remain unchanged; docs already require preservation of legitimate stopped history, so only the changelog needs a behavioral update.

## Tasks

- [x] Bind actual operational refusal, exact lifecycle-only source delta, independent source diagnosis, bounded prototype and continuing Issue39 owner delegation before product writes; retain all prior records and current adopted binding.
- [x] Add the narrow confirmed-repair parent-deferral comparison and reuse it in both existing callsites without modifying general reconstruction, activation or other authority.
- [x] Exercise realistic deferred installation and source before correction, protected-field/note refusal and complete root/generated/installed lifecycle; retain failing-before and passing-after evidence in offline fixtures.
- [x] Keep helper mirrors and distribution checks aligned, update the changelog, obtain applicable exact-target clearing review and every unchanged declared focused/full witness, then commit/archive/managed-publish with task retirement and separate later adoption.

## Validation Notes

- This is a bounded usability correction within the already owner-authorized Issue39 mechanism, not general controller maintenance, a changed requirement, a reopened checked456 or a fresh454 execution. Parent retains final authority judgment and actual provenance.
- Owner separately selected adoption59339a8 and policy7d6dc7f was reviewed/validated/published. Its actual current-work read failed before any454 correction or custody resume. New control must remain offline until accepted and separately selected for adoption.
- Original454 remains repair_required/deferred with its original candidate15, confirmed diagnosis, unresolved Medium, erroneous repair declaration and unknown historical consumption. Preserve all raw state/journal/pointer/registry/candidate/index bindings and unpublished455.
- Use this task own locked environment with supported TMPDIR=/var/tmp. Required focused commands and both unchanged mandatory suites remain intact; retain every failed target/status/output and source-bound diagnosis.
- Full audit and actual source assessment remain local. SDK independent source assessment is not named native-profile execution, formal receipt, provider identity or OS-confinement evidence. No push, PR, merge, release, new payment, credential or permission change is authorized.
- Parent accepted product60761972217e4aa8686213d2fa00bef02d474fe6, exact four-path patchsha256:a78133e06eea72753d588c936541399d68247a10c966a6e97ef7e7a3d2e0125a/10822bytes against publishedddb97506805d60934fdb9217ec34858813e7b05c. No requirement, scope, validation-authority or safety-boundary change.
- Failing-before offline root CLI reproduced current-work refusal. Passing-after root/generated lifecycle and a separate disposable actual-CLI scenario proved deferred read/correction, protected acceptance/old-note refusal, authoritative/focused separation and immutable original fixture bytes. Receipts and provider identity in fixtures are synthetic; no real provider invocation or formal native receipt is claimed.
- Applicable exact-target FinalCorrectionCustodyReview SDK source assessment found no evidence-backed High/Medium. Empty write scope, no checks/services/real454 operations; supplied hash was parent-owned. Resolver selected native_profile/change_reviewer with process_started:false, so native-profile execution, provider/session identity and OS confinement remain unobserved.
- All unchanged declared focused witnesses passed on exact staged/working targeta781: python3 tests/test-plan-execution-state.py1191.582s; python3 scripts/check-copier-template.py50.436s; python3 tests/test-validation-tools.py111.341s; tests/copier-update.sh --require-copier190.702s, including the actual installed update scenario.
- Mandatory own-worktree uv run --locked scripts/lint-project-workflow.sh passed657.880s/outputsha256:628d89b897ae200a861e21ec3bfd161acb1561b821baf97bac6d8e16067690db; tests/smoke.sh passed124.382s/outputsha256:eb687e955e7a5daa676bc64d14c5690f9956ab2d3b5d81dbd0d5d32e4658dd29. TMPDIR=/var/tmp; targeta781 unchanged before/after every witness. No authoritative failure in this implementation.
- Original454 state/journal/index/registry/pointer and all15 frozen candidate hashes/modes/sizes remain at their retained baseline, scoped patch6cd33a6e10d95d36b811eec5e2a2878c5c1c7a76d8b05d6160b3019e8e642873. No real correction sidecar, custody resume or stopped-run reopen; original unresolved finding remains. Adopted controller is still59339a8; accepted6076197 requires a later exact-version/scope owner adoption before live use.
- Full parent evidence, actual review, exact patch and all raw validation output remain in the task-local .agent-artifacts/issue39-retained-deferral and .agent-logs/issue39-retained-deferral, retained by managed publication. Local template-feedback draft only, revision/attributionunknown, no persisted record or external effect. No link changes, push, PR, merge or release.
