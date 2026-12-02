# Restore native review test Python cache state per case

status: checked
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

- [x] Verify the published plan, exact source-repair relation, scope, canonical registry and stopped-source bindings; prepare this exact managed plan task and obtain normal prospective independent-repair admission before product implementation.
- [x] Add standard class-owned per-case cleanup for both Python cache-control values with exact inherited restoration; preserve every existing assertion and all production files.
- [x] Exercise the actual case lifecycle, real root/generated preparation and exception, then subsequent owned parent compilation; retain exact before evidence and smoke outputs without adding a permanent wiring/copy test.
- [x] Record the bounded change in CHANGELOG.md and run all original focused Python/Copier commands plus unchanged lint/smoke in this task own locked environment.
- [x] Obtain genuine independent final exact-target review through the installed normal route; resolve every High/Medium through existing evidence-bearing gates without source requirement or validation reduction.
- [x] After all independent and runtime checks pass, commit only the exact reviewed/validated product, record normal implementation acceptance and prepare truthful normal completion/archive/publication inputs.

## Validation Notes

- Source548 remains repair_required at event36 e38829c23e8a22dedc80a57c712dbfd9ea4ee6dd92faf77e865d76e738758fd3; failure88917d9b198111bfcbd1c38b364949d3e33704249a64dfe2c3d0f4557c056af4 and targetc80df330a51533d854fcb7e52bec8dc6bd111a1231bd5a1b15444e3d392c8dc6 are retained. Its original full suite is not rerun to confirm the known error.
- Confirmed cause binds actual parent reproductionaf4c54999a42950623e34d70a6dc11e57a0ce8e0e025fcb0ec695452a868cd8f and genuine independently admitted receipt67e23f8e9681ed013bc1640a0ff93ccb88c77fe8f50b03a4a8ded40c1e5b0dd0. Reviewer did not execute the suite or independently observe runtime ordering/traceback; no new projection-output defect is inferred.
- This plan grants no correction or validation in stopped548, original-reader exception, copy/repackage/chmod of the refused original, new controller adoption, payment/config/account/provider change, push, PR or release. Source548 resumption and whole-Issue acceptance remain separate later gates.
- Published implementation authorization is source287f5d0e49586f407e5ac35b09c90f0bbaa08df5; normal independent-repair genesis397c105d8ebdad57e3cd3cbc5a6bfebbf777aa7906c5c929de25b6b3cd49686f binds the original classified source548 without reopening it.
- Real unittest case execution covered eight owned root/generated normal/exception and inherited-context combinations, restored both exact values, and then compiled and executed the default-cache pyc with value41; observationaa4115bc7fa33f901ea49b7300d36f468c08557703f7fe063dacec6d0cbea3ba and parent acceptancef0a838746afcdb5e2c0df8aa589c28ef825f4a3367b67ca20c3ca06467edbbf0 retain that synthetic offline runtime proof, not source548 validation or provider activity.
- Genuine independent native source review1 returned no findings; normal receipt925551430ea17b031d0d5f3aa18501282cb073be1c4e45ad5fc9ff70fd9617e2 was admitted at event5/11e8053c9852cc73957f0f466fe780f4b4397e50ca9c2f1b4341ff1ebf08df8e against exact two-path target1ae827ab0281784da4379277c7b40d4d9afbf1ce226f13b15927d56b74503b71.
- The reviewer read the admitted plan, normative sources and complete scoped diff but executed no validation and wrote no files; the original canonical registryd0879cfe0d458f0407840d0139b73bd1a808c644b0245ab7ca7b8a2dc2add198 appended genuine fresh reviewer0475987b7aa0beb1bf400b749c2f932dcf44a3c09b59cfa208aa9033d226fe2e at event224 without replacement or reset.
- Unchanged focused commands passed in this exact task's own locked environment: python3 tests/test-validation-tools.py ran766 tests0 with outputf4e51ea74510a0823c56aa2620857501925c1e63d4b491add2d18a579f8a1e67, and tests/copier-update.sh --require-copier completed0 with output26e7864a1f3855aa83738ed4792dd669288abfdd814810941ec67688d1732ec2; actual capture89f625d9bdd6a08a5bc91373d088e813770f5f3e546a35e1d047f103360f974e was normally admitted at event6.
- Both unchanged authoritative commands passed in the same environment: scripts/lint-project-workflow.sh0/outputc4847e7315584104b42a92e99df5cc76cea3ed90ea9d97c31d778176f9480ba0 and tests/smoke.sh0/output02eb074ee10f9666c42504dfae29509cfbf4e8d873080f23f0eb9ee9d520f47e; actual capture5d67387fe1b0c0639ba4fe3885cf94a9e2188da99062026cd96b38c32562da0a was normally admitted at event7/f99ebdcc76f0aaaa0e33ca33a2704f1e88c8ec198467529d574a39c11cac1081.
- Complete staged product bytes matched that same review/validation target before normal commite028892c0c24d1b18a182299f4f4c24c36433dd6; normal implementation acceptance8/e7b26c9c227433035d66491fc1848ba714fb1a867ab5d32cbfd78234517f62f9 and the normal completion gate both passed before lifecycle editing.
- Parent manual manifest .agent-logs/plan550-parent-cache-repair-20261108/manifest.json passed its checker and explicitly records the main external transcript and hook sources as missing/not ingested; genuine native runtime evidence is separate, requested profile is not provider-resolved or named-execution proof, and no raw private originals, account configuration or credential values were copied into plan notes.
- The stopped source548 state, journal, index, plan and eight product paths retained their original identities; only the canonical reviewer registry changed through its legitimate normal admission, and normal completion/archive/managed-publication outputs are retained separately rather than inferred from these prepared inputs.
