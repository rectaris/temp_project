# Verify accepted repair history across descendant controller-pin adoption

status: replan_required
replan_reason_codes:
  - spec_drift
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
  - {"evidence":"Fresh structured owner approval64e56311 binds proposal0613d337. Exact mirrored procedure c48f0b45 is independently assessed12d048ec, original mandatory two passed9af2b371, normally published/retired55216c0f. Source-only R/C map7e029c95 supplies fixture/caller correspondence, not implementation or source clearance.","kind":"existing_mechanism"}
  - {"evidence":"Reuse accepted-history mode and existing historical_policy. Copier925-940 runs working Root Ctest/Root C or explicit installed C; fixture13993-14023 copies those actual scripts. Strict inventory20 already delivers installed template C via copy/stage152-184. Add one selector to both branches, preserve all five cases; actual full-lane runtime still required.","kind":"mechanical_transformation"}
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
  - Exact policy-only procedure c48f0b4551aafad2478d87afe20265c44d757589 is actually independently clear12d048ec, original lint/smoke0 proof9af2b371, normally published on dev and retired55216c0f. Preserve that actual owner-directed source and scope; no candidate self-admission.
  - Keep this published installation plan and its index deferred with an explicit bootstrap reason until its unchanged supported completion/archive transaction. Every other retained source stays non-runnable.
  - Use actual owner response64e56311 bound to proposal0613d337. The original stopped ledgers grant no implementation, correction, review or acceptance authority; create no replacement ledger or synthetic receipt.
  - Changed control runs only in declared offline fixtures until exact independent review and every original declared focused/full check pass in this task own locked environment.
checked_summary_ja: 採用pin更新後も過去の受入れ済み修復履歴を検証する

## Decisions

- Preserve current necessity_verify_control before any historical-policy handling. Permit the existing immutable descendant-pin verifier only for accepted historical read-only context with target/runnable/stopped_read all false. Every operational and nonaccepted request retains its existing strict policy refusal.
- Use existing repair_validation.historical_policy without modifying it: it authenticates original published bytes/value/digest, identical owner/safety/history and descendant pin with policy/source ancestry. No old working-policy substitution, arbitrary historical flag, new parser, matcher or ROOT/__file__ rebind.
- Exercise actual R metadata activation and C fresh admission through the existing versioned managed fixture, including negative cases before effects. Preserve every original source/index/candidate/registry/known-unknown assertion and the existing five serial publication cases.
- The owner approved at most eight product paths; necessary implementation uses only these five. Policy Spec pair is handled in the preceding exact policy-only transaction. Existing R tests run unchanged; do not manufacture an Rtest helper-call count or source-text assertion.
- Main parent owns every write, source interpretation, review acceptance, validation, lifecycle, commit and publication. Independent native read-only assessment retains actual provenance and unobserved model/profile/confinement properties; no canonical review receipt is fabricated.
- Publish only the independently cleared and fully validated exact product through unchanged completion/finalization and managed publication/retirement. Only after an actual ordinary refusal may the separately approved NEW one-use no-edit transport bind the exact accepted commit/dev and both task identities.
- Local acceptance adopts no executable control. Use the separately owner-approved project-only pin task after checked/published maintenance; only then retry genuine checked-source proof and supported fresh574 followed by573. Keep original Issue conditions unchecked until their own evidence exists.

## Tasks

- [x] Bind the actual owner, source/adopted controls, published conditional procedure and all original frozen source evidence before implementation; keep candidate execution offline and no old ledger reopened.
- [ ] Change only mirrored C accepted-history mode handling to reuse the existing strict immutable pin-only policy verifier, retaining every current-code, policy, authority, review/registry/custody and ancestry rejection.
- [ ] Add a deterministic real managed C/R cross-adoption regression and necessary adversarial before-effect cases; register it in both existing serial caller branches and keep every original case and preservation assertion.
- [ ] Update the existing changelog with the concrete limitation: accepted-history compatibility is a prerequisite, not574/573 or Issue acceptance.
- [ ] Obtain actual independent exact-target clearing review, resolve all High/Medium findings and run the original focused4 and mandatory2 unchanged in this task own uv-locked environment, retaining all failures and unknowns.
- [ ] After actual parent acceptance, perform unchanged completion/archive, exact-source normal publication and actual checkout/branch retirement, then separately adopt the exact accepted controller before any original source use.

## Validation Notes

- The prior policy-only task actually passed original lint/smoke and normal commit/publication/retirement at c48f0b4551aafad2478d87afe20265c44d757589. Parent capture adapter refusals9f21f3d8/ea648e64 are retained: no old sidecar or log was synthesized/renamed and no passing suite/commit was replayed; real streams were directly verified9af2b371/bbe509b9. Normal publication used the corrected existing capture protocol55216c0f.
- Owner actually selected authorize_bounded_maintenance and wrote verbatim: 自律的な開発作業を求める。 Structured approval64e56311 binds disclosed proposal0613d337; the general words alone are not a broader quotation or future-successor authorization. Necessary product scope is five of the approved eight paths, with preceding paired policy already separately complete.
- Provisional structural input4d77fd7e overstated inventory membership; it was rejected before plan creation and retained. Source-backed correctioncaf16af1/checkc8e20acb proves only declaration correspondence: Root/test callers use the working checkout and installed C is inventory20. Actual Root/fresh/all-seven runtime remains required.
- Original frozen574 evidence remains18 unchanged originals plus normal577 canonical-pointer advancement with exact old bytes retained; original573 and all original requirements, findings, source/candidate/index/owner evidence and known/unknown consumption remain. This installation grants no source retry or Issue acceptance.
- No new GUI tab, remote push, public link/Issue mutation, provider/model/account/global-home/runtime/payment change, generated owner inheritance or consumed575/576 permission replay. The local improvement draft retains unknown template revision and attribution and is not a saved tracked record.
- Authoring's original lint1/unrun smoke c24c350b was recorded diagnosis_required4d914fce before inspection. Fresh independent source diagnosis8dffd1d1 and parent confirmation311254e9 bound one tracked-input completeness invariant; same-task input classification031fc982 staged only the exact frozen plan/index bytesb0ce6a90 without a product/test/validation change. Both original positive consumers then passedc919a56b and complete unchanged lint/smoke passed632e7d4a. The old failure and all unknowns remain retained.
- Checked deferred metadata437566b34b82f931bf55ade26c1584e220cd35d8 was normally published/retired0eda9d76 before exact plan-bound implementation prepareb724502d. Before-code binding556c8104 verifies the current original adopted controls and18 unchanged source originals, with only the legitimate normal577 canonical-pointer advancement and exact old pointer retained. Candidate control remains offline-only and operational adoption remains separately reserved.
- Initial offline proof6119f132 actually passed Root/template parity and the unchanged-policy nested C/R positive; its new cross-adoption case failed1 at final valid same-source initialization. Original complete capture6cab7a57 and exact five-path target6ec714bd remain. Diagnosis_required8deeec0a was recorded before inspecting the original stderr; no confirmation rerun or authoritative suite was run.
- Fresh original-route independent source diagnosis3eea1e14 completed0 and main confirmation9178eaa6 binds the exact failed command, observed1 and this one primary invariant. Historical accepted-state reading does not authorize changed-policy checked_repair_resume; current init has no ordinary accepted-pointer transition satisfying the frozen C fresh-admission condition with the retained operational refusal. The diagnosis is source-only, not a runtime reproduction, clearing review, named-profile/model/confinement guarantee or canonical C receipt.
- Parent classificationde6c2b78 is replan_required awaiting a fresh owner boundary, not an independent repair. Keep this deferred plan, all conditions/Decisions, the unaccepted five-path candidate and original failures intact; create no successor or replacement ledger from the earlier generic owner words, and do not narrow any original Issue requirement, activate574/573, adopt candidate code, replay a consumed transport permission or reset review budgets.
- Fresh owner responsea82b8970 actually selected authorize_current_authority_design_and_578_successor, bound to proposal6da843fc. Verbatim: 選択した権限境界で578を再構成し、元のIssue完了条件・安全条件・停止記録を保った後継計画で実装を続行せよ。旧実行の再開権限を、採用pinの更新だけから推定してはならない。 This supplies the newly selected design/reconstruction boundary, not a product witness, old-run authority or reset of review history.
- Bounded complete fresh-generated runtime proof0681e652 actually passed the existing real managed nested C/R cross-adoption consumer with an isolated prototype and retained old-operation/policy/history/control refusals. Original partial scripts-only setup1 is retained89c40786; actual complete Copier437566 generationa15a3d8b corrected only missing fixture assets, with identical prototype code and no fake docs or ROOT rebind. Permanent Root mode, new current-task adversity, final focused/full/all7 and source resumption remain unverified.
- Exact new paired policy-only targetfa6d2f5c is independently source-clear599dcaf9; original mandatory validation and normal publication/retirement remain pending, so no successor or code implementation is admitted. Concrete audit/designf68c4e97 reuses the ordinary fresh constructor and strict immutable accepted-predecessor verification, keeps old-state operational refusals and all nonaccepted/independent/repair/timeout gates, and creates no helper, parser, policy/transition format or ledger.
- Own unaccepted five-path candidate, modes, plan notes, actual own index and custody record were preserved before withdrawal80a891ea. The expired own578 custody lease was renewed0 only through the installed manager33dcb817; the same task/root and exact five-path candidate remain, with no execution or review-budget restart and no renewal or normalization of original574/573 ownership/index.
- Actual fresh-current-authority conditional procedure118d38183fd95a290b9c41ac9a934972b84978eb is independently source-clear599dcaf9, original parity/lint/smoke0 1eae0ff7, parent exact accept2491ab01 and normal exact-dev publication/task-branch retirement7d19858f. Root prototype4400867c and complete installed prototypee1a6a4d1 passed both real pin adoptions, current-owner no-effect refusal, checked-repair resume and ordinary following-plan fresh genesis with immutable predecessor/history. These are pre-plan feasibility only; this source candidate remains unaccepted and no original574/573 or Issue condition is completed. Fresh ownermetadata3f7eca67 permits only the canonical stopped annotation and ordinary schema4 continuation preserving all original texts/digests; no C state or budget is fabricated.
