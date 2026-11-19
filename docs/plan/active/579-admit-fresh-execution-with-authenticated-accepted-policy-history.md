# Authenticate accepted policy history while admitting only a genuinely fresh execution under current authority

status: replan_required
replan_reason_codes:
  - post_authoritative_design_change
replan_sources:
  - docs/plan/active/578-verify-accepted-repair-history-across-controller-pin-adoption.md
replan_contract: docs/plan/replanned/contracts/578-current-authority-successor.json
successor_plans:
  - docs/plan/active/579-admit-fresh-execution-with-authenticated-accepted-policy-history.md
inherited_acceptance_digests:
  - sha256:ce8e9ca95594e8b952b28596d75dc16758bee1e4194b26cade3d99dcd35326e2
  - sha256:a9f34a7962cfb442d3fa821629c1b50f95851e7900a5128bf911fa6f2aaef4a9
  - sha256:82322e7f2f7aab60741b391dcc66864a2f8e1ff604cb1286eee36dc8d2dd0534
  - sha256:e645eadc430f47456b92a404a71f8ee2475837068bed1169c18f7345867a2a29
integration_source_ids:
  - 578
primary_invariant: Accepted repair history remains authenticated across an otherwise-identical descendant controller-pin adoption without granting present operational authority or changing stopped originals, complete history, custody, mandatory validation or current adopted-code verification.
task_types:
  - planning_docs
  - security
  - task_worktrees
  - template_workflow
  - read_only_delegation
review_class: A
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual unchanged C shared proof refused adopted execution policy changed before any574 effect:0f52950d. Source-backed diagnosis0269a794 follows old accepted455 through accepted_history/context9959. Original574/573 and their candidates remain stopped; no failure-confirmation rerun.","kind":"reproduced_defect"}
  - {"evidence":"Readonly actual89 accepted-policy comparison44f42b51 found1 unchanged and88 controller_adoption_commit-only differences. Existing verified immutable historical_policy authenticated original455 under current adopted controls, actuale168108a. Reuse it; do not broaden owner/safety/history policy variation.","kind":"existing_mechanism"}
  - {"evidence":"Actual source578 required cross-adoption consumer failed1 at final valid C init10978 while parity and unchanged-policy positive passed. Complete original capture6cab7a57/target6ec714bd; fresh independent source diagnosis3eea1e14 and parent9178eaa6 confirm a historical-read versus present-authority conflict, classified replan_requiredde6c2b78, never an independent repair or inferred permission.","kind":"reproduced_defect"}
  - {"evidence":"Fresh ownera82b8970 explicitly authorized current new-task/run authority design and578 successor, preserving original conditions. Exact paired procedure118d3818 is independently clear599dcaf9, original parity/lint/smoke0 1eae0ff7, parent accepted2491ab01 and normally published/retired7d19858f; no candidate supplies first authority.","kind":"existing_mechanism"}
  - {"evidence":"Disposable Root4400867c and complete freshly generated install e1a6a4d1 both passed the genuine managed C/R consumer: two descendant adoptions, old-operation/current-owner no-effect refusals, checked resume and ordinary next-plan distinct genesis with frozen history. Partial setup1 89c40786 retained; no fake assets/ROOT rebind. Final product/all7 proof remains required.","kind":"existing_mechanism"}
  - {"evidence":"C11141-11333 enforces current code/policy, sole published plan/source, registry/task identity, fresh destinations and lock-time pointer/task checks. Helper135-158 authenticates immutable pin-only history. Ctest13981-14030 uses complete assets; both existing Copier caller branches admit the selector. No new format/helper, R implementation or inventory expansion.","kind":"mechanical_transformation"}
completion_conditions:
  - Root/template execution-control correspondence remains enforced by the existing checker; no new helper, ledger, gate, policy shape or generated owner adoption is introduced.
  - Real C fresh admission and R checked-repair activation accept genuine historical accepted repair evidence across an otherwise-identical descendant pin adoption, retaining exact stopped originals, review/registry/history checks and known/unknown consumption.
  - Existing R metadata, archive-view, lifecycle and reconstruction contract checks retain their original accepted behavior and rejection/preservation conditions, with R implementation and tests outside the necessary product scope.
  - The cross-adoption consumer regression runs in Root, fresh generation and all seven actual update lanes while all existing five serial cases and every strict inventory, copy, staging, conflict, deletion and preservation assertion remain.
completion_witness_map:
  - {"condition_sha256":"sha256:d80b2a0909c05435d111e94c31fdc577551feb42ae10e27a1158247586196e0f","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:21e5915efb658a983ce87643cd69b2c1ed6a8f376f5f82206a11ea6faeeec938","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:ae6c7a9f74010f3f8c5540621d3d8b1c7d33bb17281e0a32d22649267a326b0b","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:d56d1224e75eea85fcc7147bb485e5bac6edb7863c202a877db8b8a7d69e8adf","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - tests/test-plan-execution-state.py
  - tests/copier-update.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - docs/plan/active/574-confine-immutable-guard-startup-to-adopted-file-edits.md
  - docs/plan/active/573-complete-serial-file-edit-scope-with-installed-caller-inputs.md
  - docs/plan/checked/2026/11/16-31/577-preserve-existing-target-through-serial-startup-refusal.md
  - docs/plan/checked/2026/11/16-31/576-recognize-checked-resumed-independent-repairs.md
  - scripts/project_workflow/repair_validation.py
  - scripts/restructure-plan.py
  - scripts/project_workflow/worktree_guard.py
  - scripts/manage-plan-worktrees.py
  - scripts/run-sandboxed-plan-worker.py
  - tests/test-plan-restructure.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - references/orchestration.md
  - .agents/skills/capability-delegate/SKILL.md
focused_validation:
  - python3 scripts/check-copier-template.py
  - python3 tests/test-plan-execution-state.py
  - python3 tests/test-plan-restructure.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Only the approved C pair, C regression, Copier caller and changelog change; Root/template parity holds, with no owner-policy or generated-adoption change.
  - The real accepted-history fixture crosses an actual pin adoption through C and R; invalid policy/publication, owner/safety/history, review/registry/ancestry and present-control drift still refuse without source/metadata/new-execution effects or operational accepted-history authority.
  - R retains its existing metadata/archive/reconstruction semantics and failures without a second history parser or matcher; no implementation-coupled call-count test substitutes for real consumer behavior.
  - Root/fresh/all-seven actual updates execute the added regression alongside the original five serial cases and strict preservation rules. This maintenance does not accept574/573 or any original Issue55/57 condition.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:ce8e9ca95594e8b952b28596d75dc16758bee1e4194b26cade3d99dcd35326e2","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
  - {"acceptance_sha256":"sha256:a9f34a7962cfb442d3fa821629c1b50f95851e7900a5128bf911fa6f2aaef4a9","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:82322e7f2f7aab60741b391dcc66864a2f8e1ff604cb1286eee36dc8d2dd0534","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:e645eadc430f47456b92a404a71f8ee2475837068bed1169c18f7345867a2a29","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Governing paired current-authority procedure118d38183fd95a290b9c41ac9a934972b84978eb is actually independently clear599dcaf9, original unchanged parity/lint/smoke0 1eae0ff7 and normally published/retired7d19858f. Bind actual fresh ownera82b8970, exact source578 diagnosis/replan evidence and preserved candidate custody before normal successor publication or implementation; no candidate policy/code self-authorizes.
  - Use only installed canonical stopped-lifecycle/schema4 reconstruction/shared-ID/checked authoring and managed worktree/publication/retirement. Bind the actual owner_continuation_authorization quotation in specification and contract. Preserve every source578 acceptance/completion digest and actual frozen candidate/failure/review/known-unknown; declare the metadata checkout actual dirty set, never fake transfer. Missing or refused normal operation remains stopped.
  - Keep every original574/573 ledger/source/candidate/index/custody/registry non-runnable and unchanged. Source578 has no initialized execution ledger; use approved parent actual evidence, not a fabricated replacement. Prior worktree custody renewal is normal task ownership only33dcb817, never execution or review-budget restart.
  - Candidate behavior is explicitly offline-fixture only until exact independent clearance and original focused4/full2 pass in the published successor bound checkout; all original Root/fresh/all7 delivery/preservation consumers remain required.
checked_summary_ja: 過去の受入れ履歴を照合し、現行の権限で新しい実行を開始する

## Decisions

- Keep current necessity_verify_control before historical-policy reads. The accepted historical context exception requires historical=true and target/runnable/stopped_read all false. Old accepted and stopped executions gain no present operation or continuation authority.
- In the existing prior_execution traversal, authenticate a changed predecessor policy only when that predecessor is already accepted and the existing transition is ordinary next-plan or genuine checked_repair_resume. Reuse repair_validation.historical_policy for exact published old bytes/value/digest, unchanged owner/safety/history and descendant policy/source ancestry. Keep the observation of changed_policy truthful and validate applicable correction references.
- Current admission still independently requires exact adopted executable closure/current policy, sole published runnable plan, actual new source head/plan digest, managed task identity and lock-time task/pointer checks, canonical registry prefix, fresh state/journal/lifecycle destinations and new genesis. Preserve every existing independent-work/repair/parent-timeout/nonaccepted transition and original checked-repair prerequisite. No new helper/parser/gate/policy or transition format/ledger or ROOT/__file__ rebind.
- Reuse the genuine versioned managed C/R nested fixture. First adopt a descendant after accepted repair and require checked-repair source admission; after that source is actually accepted/published, adopt its genuine completed descendant in the existing observer task and require ordinary following-plan init with transition None and a distinct genesis. Preserve exact accepted predecessor bytes and every old-source/candidate/index/registry/known-unknown assertion and adversarial old-operation/policy/review/registry/ancestry/current-control-before-callback case. Add missing-current-task ownership refusal before state/journal/record-directory/lifecycle/ownership-recreation/index/registry/pointer effects, restore exact bytes, then require valid admission.
- Keep both existing serial caller branches and all original five tests, add the new selector in each, and use actual delivered runtime files. Do not mistake scripts-only archives for complete installed fixture inputs: sibling Specs, project policy and generated seed are required. Strict inventory already delivers template C; preserve every existing inventory/copy/stage/conflict/deletion/preservation assertion.
- Existing R implementation and R tests remain unchanged. Run the full original R focused suite; do not add helper-call-count or source-text assertions. The preceding paired Spec policy transaction is separate and supplies no code acceptance.
- Bind actual fresh structured owner recorda82b8970 and its verbatim successor instruction to source578, its actual initial failure6cab7a57, frozen target6ec714bd, independent diagnosis3eea1e14, parent confirmation9178eaa6 and replan classificationde6c2b78. Use ordinary schema4; retain all source acceptance/completion texts/digests and failure/candidate/observed-unknown/reviewer history. Create no replacement C execution ledger, synthetic receipt or fresh review budget.
- Main parent owns all writes, actual evidence, review acceptance, validation, lifecycle and publication. Exact paired policy118d3818 is independently clear599dcaf9, original parity/lint/smoke0 1eae0ff7 and normally published/retired7d19858f. Candidate control remains offline-only until the actual normally published successor is bound, exact independent clearing review and every original focused/full check pass in its own locked environment. Source578 reconstruction uses existing actual diagnosis and owner quotation, never a new C ledger.
- Keep the installation plan/index deferred with the explicit bootstrap reason until supported completion/finalization; activate only it in the unpublished completion transaction and archive before publication. Publish only the exact independently cleared and fully validated code through normal scoped commit/publication/retirement. Actual guard/hook/runtime/publication refusals remain binding; no old transport approval is inferred for this newly bounded authority change.
- Local code acceptance grants no operational adoption or original Issue completion. Bind the exact accepted checked/published version and scope in the separately authorized project-only pin task, then require genuine checked-source proof and supported fresh574 followed by573. No old stopped run is reopened, no generated owner/pin is inherited, no Issue condition is checked from this auxiliary result, and no push/provider/account/model/runtime/payment/external-effect expansion is granted.

## Tasks

- [x] Bind the actual fresh owner quotation, accepted paired policy, normal source578 schema4 contract, all original frozen source evidence and exact successor managed worktree before product implementation; keep every original run stopped and no replacement ledger initialized.
- [ ] Implement only the mirrored C accepted-history context and prior-accepted immutable policy handling, preserving normal current-code/current-plan/task/registry/source/new-genesis gates, old-state refusal and every existing transition/correction condition.
- [ ] Reuse the genuine C/R consumer across two real descendant adoptions, proving checked-repair resume and ordinary next-plan transition-None distinct-genesis admission. Retain every old positive/negative/preservation/history assertion; add the actual missing-current-task ownership no-effect refusal and restore exact custody before valid admission.
- [ ] Register the new regression alongside all five existing cases in both existing Copier caller branches, retain strict inventory and real Root/fresh/all-seven update consumers, and update only the concrete changelog behavior; leave R implementation/test unchanged.
- [ ] Obtain applicable fresh exact-target independent read-only clearing review through the original approved mechanism and record honest actual/unobserved provenance. Retain every prior failed operation and newly observed result without resetting review history.
- [ ] Run every original focused command and both original mandatory suites unchanged in this successor own locked environment, including actual full R and every Root/fresh/update preservation case; do not treat the bounded prototype or policy review as final proof.
- [ ] Accept only exact reviewed and fully validated scope, then use unchanged completion/finalization/archive, granular scoped commit and normal exact-source managed publication/retirement, keeping every retained source non-runnable.
- [ ] Only after separate exact accepted-controller adoption, require genuine checked-source proof and supported fresh574 then573, preserving every original Issue requirement and allowing checks/closure only from their own original witnesses.

## Validation Notes

- The prior policy-only task actually passed original lint/smoke and normal commit/publication/retirement at c48f0b4551aafad2478d87afe20265c44d757589. Parent capture adapter refusals9f21f3d8/ea648e64 are retained: no old sidecar or log was synthesized/renamed and no passing suite/commit was replayed; real streams were directly verified9af2b371/bbe509b9. Normal publication used the corrected existing capture protocol55216c0f.
- Owner actually selected authorize_bounded_maintenance and wrote verbatim: 自律的な開発作業を求める。 Structured approval64e56311 binds disclosed proposal0613d337; the general words alone are not a broader quotation or future-successor authorization. Necessary product scope is five of the approved eight paths, with preceding paired policy already separately complete.
- Provisional structural input4d77fd7e overstated inventory membership; it was rejected before plan creation and retained. Source-backed correctioncaf16af1/checkc8e20acb proves only declaration correspondence: Root/test callers use the working checkout and installed C is inventory20. Actual Root/fresh/all-seven runtime remains required.
- Original frozen574 evidence remains18 unchanged originals plus normal577 canonical-pointer advancement with exact old bytes retained; original573 and all original requirements, findings, source/candidate/index/owner evidence and known/unknown consumption remain. This installation grants no source retry or Issue acceptance.
- No new GUI tab, remote push, public link/Issue mutation, provider/model/account/global-home/runtime/payment change, generated owner inheritance or consumed575/576 permission replay. The local improvement draft retains unknown template revision and attribution and is not a saved tracked record.
- Fresh owner selected authorize_current_authority_design_and_578_successor; exact quotation in a82b8970 is preserved and must be bound to schema4, not inferred from old generic words: 選択した権限境界で578を再構成し、元のIssue完了条件・安全条件・停止記録を保った後継計画で実装を続行せよ。旧実行の再開権限を、採用pinの更新だけから推定してはならない。
- Source578 parity0/default-positive pass/new-valid-init1 complete6cab7a57, before-inspection diagnosis8deeec0a, independent source3eea1e14, parent confirmation9178eaa6/replan_requiredde6c2b78 and exact unaccepted target6ec714bd remain. This source has no initialized canonical execution ledger. Own current custody was renewed only through installed manager0 33dcb817 after exact old candidate/modes/index/notes/owner snapshot80a891ea; original574/573 ownership/index were never renewed or normalized.
- Concrete audit and exact paired policy source assessment settled existing-API method f68c4e97/599dcaf9. Generated-only offline feasibility0 0681e652 is not permanent Root/update validation or product clearance. Partial runtime setup failure89c40786 and original local missing-verbatim advisory draft refusal5364ba0e remain retained, with actual relevant input/draft corrections; no check or fixture was weakened.
- The exact paired policy118d38183fd95a290b9c41ac9a934972b84978eb is now source-clear599dcaf9, original parity/lint/smoke0 1eae0ff7, parent exact accept2491ab01 and normally published on dev with its task and branch retired7d19858f. Actual Root4400867c and complete installed e1a6a4d1 prototypes passed both existing fresh routes and current-owner/old-state no-effect rejections, retaining two-adoption history. They are not final code review, Root/fresh/all7 validation or original Issue completion.
- Clean normal schema4 metadata task278dbba0 is bound before effect3f7eca67 to actual owner, governing118d3818, exact own candidate/modes/index/notes/owner custody80a891ea and all19 unchanged original source rows. Canonical stopped578/index passed unchanged R verification0 86888504; its local source snapshot commit and normal reconstruction still need actual completion before this unnumbered input can become an admitted successor. No initialized578 C ledger exists or is fabricated.
- The preceding unnumbered-input checkpoint was recorded before the ordinary canonical stopped-source snapshot was committed. Actual subsequent source commit01044059d7cc95c763c767a4caa43bc01033bff6 is locally complete with original owned capturesf41ef85c; unchanged R verify0 86888504. Normal shared reservation3ae18768 actually allocated579 and its exact path before this supported schema4 transaction; advisory check628ffc32 is not allocation authority. This remains metadata, not acceptance of any unaccepted code or original Issue condition.
- Actual ownera82b8970, governing paired policy118d3818/publication7d19858f, normal schema4 R/verifier0 ca62c69f, original own-task lint/smoke0 46b6d2ec and complete six-output normal dev65b967ef publication/author retirement1749b7e6 are bound before first product effect. The real dirty-task refusal16cd6f9a came only from an omitted existing R index staging path; journal/pre-full-timing diagnosis7cf17a79, ordinary unchanged index commit9694119d, normal custody renewala36e069a and local-only draftbe67ec7c retain all original bytes and failures. Old unaccepted578 exact six files/modes/index/owner/all old stashes48ca8580 and verified new scoped stash69f56bf2 were retained, then its exact task/branch normally retired0 e64a5b9e. Actual published579 plan task4fe62d1d and every original19 source row are unchanged at first-effect binding sha256:01adf2899e5b38bc86f8d4f4d75d8315a1a03fd44555b3f47bf233ed6393d84f. Adopted pin09562375 remains untouched; all candidate execution stays offline and no original ledger, review budget, Issue condition or source authority is reset.
- Actual Source579 product target8a04384f passed all original focused4 in its bound task0 6ce5fca4; fresh original-native assessment56450900 retained High0/Medium0/Low1, with source-backed nonblocking disposition862e7b17 rather than an invented clear receipt. Original mandatory lint actually exited1 after69.31 seconds; smoke was unexecuted, before-detail diagnosis_required83d5bb79 and complete failed prefix46549e93 retained. Fresh independent source diagnosis09bf83d2 and parent confirmationf0952847 established exact deferred-progress rejection and an eventual activation-order cycle: existing R requires checked active context574/573, whose execution remains after this installation adoption. Parent replan_requirede5ccac91 preserves every failed plan/candidate/mode/index/owner/review/known-unknown; no symptom-only restore or source operation was performed.
- Fresh owner selected authorize_requirement_preserving_579_successor and wrote verbatim: 「579を再構成し元条件と履歴を保持して後継実装を続ける」. Actual owner81cfdc6e binds proposal7d6bb31d, clean metadata task528e4035 and unchanged original19 plus exact old five-file candidate before effect sha256:aa4945745124e59de86c8e06d5e2f1b2c60bbed7f48d1998176bc8767d9327fe. Normal same-owner custody renewal330d4907 is not execution or review restart. Canonical stop uses only existing post_authoritative_design_change and ordinary schema4; actual metadata dirty product set is empty. Existing-R activation feasibility must be observed before any successor admission; source574/573 obligations, original four conditions/acceptance/maps/scope/focused4/full2 and actual consumed history are not deleted, waived or reset.
- Before any successor admission, actual complete accepted physical snapshot46e6ba9b exercised the existing real R metadata CLI: schema4 deferred reconstruction, unchanged deferred-progress refusal, existing typed schema3 activation with terminal historical context, protected acceptance/validation, actual normal completion/finalization/checked archive and preserved pending573/574 bytes/index rows without false checked artifacts all passed0 9e16ed31. Original fixture input failure420c64bb omitted required schema4 admission declarations; only that fixture input was corrected727f65be, no R check or product file changed. The fixture has no canonical remote, so task-owner admission is outside its guard scope; genuine metadata ownership528e4035 is separately verified. This is lifecycle feasibility, not actual feature/full validation, source restart, Issue acceptance or operational adoption.
