# Restore native review test Python cache state per case

status: in_progress
primary_invariant: Native review tests restore the exact inherited process-global Python cache controls at each case boundary, including direct-preparation exceptions, without changing production behavior, assertions, source requirements or validation authority.
task_types:
  - template_workflow
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Source548 focused769/2 failed1 at parent py_compile /dev/null/tmp. Owned root/generated default-API probes reproduced the prefix change and compiled after disposable restore; retained basis af4c54999a42950623e34d70a6dc11e57a0ce8e0e025fcb0ec695452a868cd8f. No original suite rerun is needed.","kind":"reproduced_defect"}
  - {"evidence":"Accepted baseline NativeReviewInputsTest already owns each fixture with unittest cleanup but has no per-case sys-cache cleanup. Standard TestCase.setUp/addCleanup can restore exact inherited values after normal or exception paths without changing the production API or a victim compile fixture.","kind":"existing_mechanism"}
  - {"evidence":"Genuine independent receipt67e23f8e9681ed013bc1640a0ff93ccb88c77fe8f50b03a4a8ded40c1e5b0dd0 supports the single isolation defect. Normal confirmed diagnosis35 and independent-repair classification36 e38829c23e8a22dedc80a57c712dbfd9ea4ee6dd92faf77e865d76e738758fd3 preserve the source invariant and scope.","kind":"existing_mechanism"}
completion_conditions:
  - Restore the exact inherited sys.dont_write_bytecode and sys.pycache_prefix through NativeReviewInputsTest per-case cleanup, including direct-preparation exception paths, so later parent compiles remain valid. Preserve all existing counterexample assertions.
  - Keep production modules, default output, packet, private readers, source548 requirements and validation authority unchanged; document only the test-isolation correction and preserve generated fresh/update consumers.
completion_witness_map:
  - {"condition_sha256":"sha256:fc5fbc9770ede4bcc84d65abc58eae99eb97e691090dea8b45c6d6acc82a1812","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:c09b80f8f1072894a6c5551ee6bf0d0b2bddfae5f604a72ffb1e6311be5b5604","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - tests/validation_tools/native_review_inputs.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/agent/delegation-policy.json
  - docs/plan/active/548-add-opt-in-retained-native-review-source-references.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - NativeReviewInputsTest restores inherited Python cache controls after each case, including direct-preparation exceptions, without changing production behavior or assertions. Prove real root/generated case-to-compile isolation and pass exact-target independent review and every unchanged declared validation; keep source548 stopped until checked repair.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:291ebaafe3ad71d6957fb7815485354af76f91b3b80942059bffc5f22a844129","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: ネイティブ入力テストが変更したPythonキャッシュ制御を各ケース終了時に復元する

## Decisions

- Tier1, ordinary risk/ambiguity, exactly one acceptance and two existing product paths. This implements a confirmed defect, not investigation, a new authority ledger, controller adoption, source successor or a repetition-budget reset.
- Use standard unittest per-case cleanup in the existing NativeReviewInputsTest owner; restore inherited values, never force None. Do not change the production cache guard, victim compile destination, template modules or assertions, and do not introduce a subprocess instrumentation framework.
- The root-only verification test has no shipped template test counterpart. CHANGELOG.md records the bounded correction; no policy, reader, output/schema/packet, credential, account, provider or external-effect authority changes.
- Normal repair admission must link the separately published deferred source548 predecessor to this exact repair path. Preserve source548 original held checkout/candidate, failed operation and original0664 refusal; only normal checked-repair/fresh-source gates may later allow resumption.
- Keep all historical counters, unknown consumption, unresolved findings and the canonical reviewer registry. Adopted necessity-1 controller2b212a2ff731b0bae3eea870af819e6683b7043c and semantic policy3d03062cc869952eb81e39610ba62bd4166fe0e1bbf6660c185bb219d405439c remain unchanged.
- Completion checkboxes cover implementation and prepared pre-completion evidence only. Ordinary completion, archive, managed publication, exact task worktree/branch retirement and supported Issue reflection remain mandatory subsequent operations, not prerequisites falsely checked before they occur.

## Tasks

- [ ] Verify the published plan, exact source-repair relation, scope, canonical registry and stopped-source bindings; prepare this exact managed plan task and obtain normal prospective independent-repair admission before product implementation.
- [ ] Add standard class-owned per-case cleanup for both Python cache-control values with exact inherited restoration; preserve every existing assertion and all production files.
- [ ] Exercise the actual case lifecycle, real root/generated preparation and exception, then subsequent owned parent compilation; retain exact before evidence and smoke outputs without adding a permanent wiring/copy test.
- [ ] Record the bounded change in CHANGELOG.md and run all original focused Python/Copier commands plus unchanged lint/smoke in this task own locked environment.
- [ ] Obtain genuine independent final exact-target review through the installed normal route; resolve every High/Medium through existing evidence-bearing gates without source requirement or validation reduction.
- [ ] After all independent and runtime checks pass, commit only the exact reviewed/validated product, record normal implementation acceptance and prepare truthful normal completion/archive/publication inputs.

## Validation Notes

- Source548 remains repair_required at event36 e38829c23e8a22dedc80a57c712dbfd9ea4ee6dd92faf77e865d76e738758fd3; failure88917d9b198111bfcbd1c38b364949d3e33704249a64dfe2c3d0f4557c056af4 and targetc80df330a51533d854fcb7e52bec8dc6bd111a1231bd5a1b15444e3d392c8dc6 are retained. Its original full suite is not rerun to confirm the known error.
- Confirmed cause binds actual parent reproductionaf4c54999a42950623e34d70a6dc11e57a0ce8e0e025fcb0ec695452a868cd8f and genuine independently admitted receipt67e23f8e9681ed013bc1640a0ff93ccb88c77fe8f50b03a4a8ded40c1e5b0dd0. Reviewer did not execute the suite or independently observe runtime ordering/traceback; no new projection-output defect is inferred.
- This plan grants no correction or validation in stopped548, original-reader exception, copy/repackage/chmod of the refused original, new controller adoption, payment/config/account/provider change, push, PR or release. Source548 resumption and whole-Issue acceptance remain separate later gates.
