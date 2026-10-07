# Admit one finite cloud addition for preserved425 history

status: checked
primary_invariant: One prospective, single-use finite addition preserves original owner/genesis/history/spent usage and unchanged quality authority while rebinding only a strictly verified425 baseline to exact-target review, validation and ordinary publication.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"At75e190d, cloud_live and require_repository_baseline pin the old owner deadline and source HEAD/plan digest; no public amendment exists.425 epoch1 retains usage3/1 under ceiling4/2, so a replacement route plus formal review cannot fit.","kind":"reproduced_defect"}
  - {"evidence":"cloud_usage, continuation inheritance, mode0600 append-only registries, cloud reservation/result/validation entrypoints and parent_direct_review_identity already centralize counters, claims, source binding and review targets in plan-execution-state.py.","kind":"existing_mechanism"}
  - {"evidence":"DelegatedCloudReviewTest, BootstrapPreparationTest and existing continuation/fork/crash fixtures exercise real CLI captures, registry single-use, exact targets and managed worktrees. Extend their bounded425 case instead of adding another controller.","kind":"existing_mechanism"}
  - {"evidence":"Git tree comparison at b5251b8e and75e190d finds identical mode/blob/absence for all seven425 product paths. Current425 plan changes are status, deferred reason and append-only Validation Notes; protected requirements and validation remain unchanged.","kind":"existing_mechanism"}
completion_conditions:
  - 425-shaped source ledgers, old owner/genesis, failed sources and spent usage remain byte-identical; the new working context starts with cumulative creation 3 and formal review 1.
  - One fresh approval permits only creation ceiling 4 to 5 with formal ceiling 2 unchanged, a separately bound live deadline and one-use admission; replay, expired approval, scope expansion and credit are refused.
  - Concurrent or copied-ledger admissions consume at most one bound source leaf and approval; registry/source/destination swaps and unsafe files refuse before effects, and a durable claim is never refunded.
  - A real CLI fixture migrates b525-shaped, deferred425 execution to a current committed baseline only when all seven product paths retain exact mode/blob/absence and protected plan requirements are unchanged.
  - An explicitly enabled working context retains ordinary same-boundary failure evidence and bounded correction/revalidation; unknown cause, changed boundaries, exhausted limits or missing fresh exact-target review stop it.
  - The425-shaped fixture reaches cumulative creation5/formal2 through fresh capture, exact-target review, focused/full validation, checked completion and ordinary managed publication without adapters.
  - Root/template controller and policy remain aligned under existing Copier checks without weakening non-destructive copy/update behavior.
  - Root numbered-plan admission and validation-witness structure remain valid under the existing root policy check.
completion_witness_map:
  - {"condition_sha256":"sha256:0bd575b6b3b0a51a8d14a1fb2f941da52c0445cb9f36cfe8f7603fcebd5f18d8","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:3266c1ee1f0f11102f858ad80909af3aae48bcb9e924a0ee71fa137bacb84dd0","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:9b916ecfb1e81df2091740b0e5d61c36cff7e810c766702de9ce2084570ae107","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:bc37a0a08d501d8c64a7de8546923276d4974196da4fa34e84a42c71ef524107","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:f1d68699551f9b70c5cc1d9436124b5eb4024687d6328c1d581c4fdb1e5eb126","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:64e3b96b0226bd00ae14704537587bbf07865fa512931e19432322e424efbed6","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:b547a19aae81762440aec123f341300429d31a903fccc93de290ac98a88a2b54","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:5bbbeb6377f49805ebfeb8e22f9e41f3b766a07d75b7f4e448224638c25e714b","witness":"python3 scripts/check-root-agent-policy.py"}
write_scope:
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - tests/test-plan-execution-state.py
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py
  - scripts/parallel-plan-state.py
  - template/.project-agent-workflow/scripts/parallel-plan-state.py
  - scripts/project_workflow/worktree_guard.py
  - template/.project-agent-workflow/scripts/worktree_guard.py
  - scripts/manage-plan-worktrees.py
  - template/.project-agent-workflow/scripts/manage-plan-worktrees.py
  - scripts/plan_validation_commands.py
  - template/.project-agent-workflow/scripts/plan_validation_commands.py
  - template/.project-agent-workflow/scripts/planlib.py
  - scripts/project_workflow/worker_backends.py
  - template/.project-agent-workflow/scripts/worker_backends.py
  - scripts/create-root-plan.py
  - scripts/project_workflow/plan_authoring.py
  - scripts/check-root-agent-policy.py
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - tests/root-plan-lifecycle.sh
  - tests/lib-copier.sh
  - tests/fixtures/orchestration/plan-restructuring-scenarios.json
  - tests/fixtures/orchestration/plan-restructuring-holdout.json
  - tests/fixtures/orchestration/review-sequencing-scenarios.json
  - tests/fixtures/orchestration/review-sequencing-holdout.json
  - tests/fixtures/orchestration/failure-diagnosis-scenarios.json
  - docs/plan/active/425-discover-opencode-go-models-into-a-local-catalog.md
  - docs/plan/active/443-recover-stopped-cloud-execution-with-history.md
required_specs:
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - python3 scripts/check-copier-template.py
  - python3 scripts/check-root-agent-policy.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Preserve original owner, genesis, source-invalid failures, receipts and raw ledger bytes. Retain registry prefixes and cumulative425 usage3/1; keep prior policy assessments2/3 and stopped443 usage3/2 outside this admission.
  - Admit one prospective owner-bound425 addition: creation5/formal2, one extra route, old expired deadline unchanged and a distinct live deadline. Refuse expired approval, formal-slot increase, owner/mode/scope substitution, retroactive credit and reuse.
  - Lock and revalidate one source-leaf/approval/destination claim. Races have one winner; copied ledgers, changed registries/source bytes, symlinks and unsafe ownership refuse before effects. Post-claim failure remains spent; only exact same-operation recovery is allowed.
  - Exercise the installed CLI with b525-shaped425 history, deferred current plan and missing old lifecycle. Adopt an accepted current control baseline only with seven exact product mode/blob/absence matches and unchanged requirements. Refuse product drift, unapproved controls and442 overlap.
  - Keep failed ordinary validation and concrete cause/target evidence in the admitted working history. Allow only finite same-boundary parent correction with full revalidation and fresh review after target changes. Never clear High/Medium, ignore pending formal review or reopen old stopped ledgers.
  - A425-shaped managed-worktree fixture reaches checked completion and normal publication at creation5/formal2 after actual captures, exact-target review and unchanged validation. Preserve native/legacy behavior and root/template parity; source425 is not resumed by this plan.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:7465d74f88790f051e66408da948cb8204ed9fbd9ac39099bf388c9043b5d9b5","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:ffc886acb0cedf9e60017783df762ad048b5de6605000d49a053f6723e2c1190","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:1597822da186c76dad8045c1ac81e691922b4b004a97445e24d0a56e03384647","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:e700d90f93f7cfdf71a8469c07c338e8ec309733e09938ea707f9814a809e43d","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:f8f9a87c57064bb1c6c94c4e225ac43ea2164f48109bc23a0b92f48c8a949004","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:9bfab59c0a8b919cbaabdb143e5b3094727b341dface746686621f4008ff9dc8","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
checked_summary_ja: 425の履歴を保持する有限追加を正規CLIで受け付ける

## Decisions

- The09:09UTC owner instruction "委任している。" (Sentinel_701902eb63808191979c5a7292f2ff76), tied to the09:07UTC four-document policy proposal, authorizes444 implementation, exact review, mandatory validation and local integration under one prospective increment. Complete normal policy publication and443 deferral before product edits.
- The future five-file scope is exact. Parent-direct Tier2 implementation is required because risk is high and the controller/specification paths are protected. Do not start a writable worker or infer independent-review authority from a generic assessment.
- 425-shaped admission is the sole migration target. Exclude AST integration,442 recovery, overlapping retained/control changes, arbitrary baseline merging and generic rescue. Original442/443 acceptance and High findings remain unmet in their immutable sources; this plan neither supersedes nor completes them.
- At the authoring cutoff, stopped443 consumed creation3/formal2 under ceiling4/2 and an expired deadline; policy revision consumed2 of3 additional assessments, with one earlier advisory also retained. A new plan number or fresh ledger grants no replenishment. Neither the unused policy assessment nor its deadline transfers to runtime implementation or425.
- Start one clean plan-bound parent-direct run using only the adopted existing controller and its frozen dependencies. The separately adopted one-time policy exception permits one444 increment of at most four task creations and two formal reviews until2026-10-08T06:59:00Z; parent records historical aggregation and approval uniqueness. Never reopen443, transfer unused slots or self-admit with candidate code.
- Actual425 admission requires its own fresh owner instruction, one-use approval identity, current scoped proposal, live prospective expiry and accepted control commit. The expired14:50JST allowance and historical owner quotations are preserved as history and cannot authorize new effects. This authoring sets no new allowance or deadline.
- Add one operation to the existing plan-execution-state CLI, provisionally cloud-admit-addition, coupling finite addition with verified current execution binding. Keep original owner, genesis, source/header meanings and source raw bytes unchanged; represent the new owner approval and effective binding as ordered appended evidence in a separate working ledger carrying the full old prefix and usage.
- Reuse the canonical continuation registry for one locked claim bound to source raw digest/leaf, old genesis/owner, approval identity, exact destination and managed owner. Recheck continuation/reviewer registry identity and prefixes under lock. No second source claim, copied destination fork, credit, guessed missing-file recovery or ambiguous claim rollback is allowed.
- Freeze an independently accepted controller commit and its exact dependency closure. Compare all425 product paths by Git mode, blob and absence across old/current baselines; permit only documented lifecycle annotations on the plan. Preserve acceptance, invariant, safety/external authority, write scope, validation and witness projections. Reject every overlap or protected-field drift.
- Use one effective-binding resolver for baseline checks, parent diff/target packets, route/formal reservations, result/receipt intake, validation, completion and checkpoint issuance/claim. Preserve the original genesis source separately. New tagged evidence binds the admission digest; old schema/native behavior and source meanings do not change.
- In the425 use case, carry cumulative3/1 and the original source_invalid result, raise only creation ceiling4 to5 and retain formal ceiling2. Spend at most one replacement route and one remaining formal review. New target bytes require fresh review within that same quality ceiling; exhaustion stops with requirements intact.
- Within only a newly admitted working context, record concrete ordinary failure cause, operation, exit status, target digest and affected boundary before bounded parent correction/revalidation. Keep failures append-only and full validation unchanged. Unknown cause, boundary drift, expired allowance, exhausted corrections or missing exact-target clearing review stops execution.
- Keep source capture freshness, complete pagination, duplicate-key/grammar/size bounds, independent source identity, latest formal/pending checks, atomic failure evidence and reviewer-registry uniqueness. No adapter, validator change, private helper replacement, API/auth/OS modification or push is in scope.
- The accepted read-only control closure includes the root/template runner, group authority, worktree guard and manager, validation-command parser, template planlib and worker-backend loader listed in context_files. Freeze their Git mode/blob identities at future admission; load them for existing verification only. No edits or broad control-path allowlist are granted.
- Also freeze required specifications, existing authoring/checkers and named fixture inputs as validation dependencies. The five editable product paths remain explicit. If normal managed publication needs a manager/runner/hook change, refuse the candidate as not satisfying this scope; do not add another adoption layer.
- Freeze old443 usage3/2 and all related product usage8/4 before the new increment. The existing CLI enforces the new4/2 caps; parent-managed sums are at most7/4 for443 plus444 and12/6 across425/442/443/444. The policy assessment is separate1/1, cumulative4 advisory assessments. Actual installed refusals remain binding; no local backend or425 actual-use authority is implied.

## Tasks

- [x] Confirm all implementation start gates without model creation, reservation or product edits; pin the accepted plan, source, old consumption and explicit finite prospective allowance. Stop if the installed acceptance path cannot admit it.
- [x] In the bound parent-owned task worktree, extend the existing CLI state/event validation and effective-binding resolution within the root controller, mirror exactly into the installed controller, and document the same bounded semantics in both workflow specifications.
- [x] Validate private regular single-link mode0600 source/registry/approval/destination files, verified old state and prefix receipts, current managed identity, old raw digest/leaf and exact owner approval before durable effects. Lock in the existing order and persist one claim; retain post-claim failure and permit only exact same-operation recovery.
- [x] Build the425-shaped fixture from b5251b8e geometry: deferred current plan, missing epoch1 lifecycle, inherited2/1 plus one source_invalid route, cumulative3/1 and original expired deadline. Use private synthetic records, not real425 ledger migration, external route or model invocation.
- [x] Implement strict current-baseline admission against frozen control mode/blob identities and seven425 product paths: scripts/agent-eval.py, scripts/project_workflow/agent_eval_models.py, tests/test-agent-eval.py, scripts/project_workflow/copier_inventory.py, scripts/check-copier-template.py, docs/agent/SPEC_EXTERNAL_SERVICES.md and evals/README.md.
- [x] Refuse product mode/blob/absence drift,442 overlap, changed requirement/validation/owner/genesis/scope/mode, unapproved control dependencies and expired/reused approval before reservation or publication. Preserve old plan lifecycle annotations separately from immutable requirements.
- [x] Test exactly one prospective addition at cumulative5/2, one replacement route, one remaining formal and a separate live expiry. Exercise reservation/result/validation/receipt/checkpoint consumers against the effective current baseline without modifying original header bytes or history.
- [x] Add race, copied-ledger, registry swap/truncation, symlink/hardlink, changed-source, post-claim crash and exact recovery counterexamples to existing DelegatedCloudReviewTest and continuation/bootstrap fixtures. Assert unchanged source files and no effect on refusal.
- [x] Test concrete same-boundary ordinary failure evidence, finite correction/revalidation and fresh exact-target formal review. Refuse unknown cause, quality-budget increase, pending/latest review bypass, target changes after final formal and old stopped-ledger reopening.
- [x] Prove the successful fixture through actual CLI captures, clear final formal, focused and unchanged authoritative fixture commands, checked completion and normal manage-plan-worktrees publication. Verify final cumulative5/2, old raw history and native/legacy behavior; use no custom publication adapter.
- [x] Review exact candidate bytes and invariants through the admitted independent review path; run all derived focused validation and tests/root-plan-lifecycle.sh in the task environment, then the unchanged lint and smoke suites under uv run --locked. Accept only the reviewed patch and normally publish its scoped commit.
- [x] After the fixture and publication acceptance pass, stop this implementation purpose. Do not start425 cause correction or442 recovery under this plan; report their own missing live allowance and remaining historical acceptance.

## Validation Notes

- The authoring source is dev75e190d4e55d1abd5d39fc343c0e5f64868c55a9. Installed controller SHA256933501927039b5c6650a284033f95759aad4e7ca81e0df98b9bcdd20b8602289. Existing inspected mechanisms establish scope feasibility; no new migration or correction behavior has been implemented or proved at authoring.
- Original425 epoch1 SHA256628dc76a34236729b914acdfb78dd3ec6aab63eae03a45ea063d626fcfc2d812; genesis06c778104f0445fa100b125c0ff8534bf570bc5c4ecf2c7d04f7a90173a6d76a; ownercf7f53a71c84407ed593f8974bae32b76dd32677bf494fadb6583dd93d692be5; leaf3a71d828d41675b2ba972e42dc11fc38a61c4bef2ae3868e56375f9c6d06dfe2. Original owner expiry1791306988 remains unchanged.
- Prior policy revision used two additional advisory assessments; one earlier policy advisory also remains spent. These are not formal product-review receipts. This authoring creates zero models and zero review reservations. Future runtime budget, route and expiry are unbound and cannot inherit the unused policy slot.
- Stopped443 ledger SHA256d9e6f1a468407426f6d6841c54758be192d75b8cd3f94ab5d7c57c52ab437c4a and its rejected overlapping AST candidate remain unchanged. All original442/443 acceptance remains at the immutable75e190d source. No requirement replacement or reconstruction contract is asserted.
- The structured authoring check proves unique requirement/write/condition/acceptance correspondence and derived digests only. Future runtime fixtures must establish the six behavior claims; root policy/Copier checks prove their named structural and alignment predicates, not runtime admission.
- Capture future fixture raw records and command status privately outside the repository. Record missing external transcript or hook evidence explicitly. A fixture capture is not a real425 external review; actual425 continuation requires separately admitted owner-bound execution.
- Implementation approval: owner09:09UTC "委任している。" followed the exact09:07UTC444-only proposal, with parent-managed historical sums and one-time approval expressly stated. See private AUTHORITY-AND-ALLOWANCE.json SHA2568c4d6164174786e13579a9dbce6ab491cb20196c761832e1a6b9dacdf53215c1. Adoption and runtime effects must be recorded only after they occur; all six acceptance texts, eight completion conditions and witness mappings are unchanged.
- The four-document one-time bootstrap policy was independently assessed with verdict none against patch5ef0b39f, passed uv run --locked sh scripts/lint-project-workflow.sh and uv run --locked sh tests/smoke.sh, and was normally published to local dev as98fdca62adb37f23eea55e0e6e97c14287a8bd57. The policy task worktree and branch are absent. Controller SHA256933501927039b5c6650a284033f95759aad4e7ca81e0df98b9bcdd20b8602289 and all18 historical evidence identities remain unchanged; no444 runtime start or reservation has occurred at promotion.

- Parent acceptance: final five-file full-index patch SHA25670e2bcde0aa21144feea601d7d94539a46dd9ea495a3c3c3b986358d3ea29fa8 was independently reviewed, validated and accepted for normal local publication. No code changed after the final focused run or formal review. All six acceptance items, eight completion conditions and their witness mappings retain their admitted bytes.
- Final focused evidence: uv run --locked python3 tests/test-plan-execution-state.py passed336 tests, including16 finite-addition cases. uv run --locked python3 scripts/check-copier-template.py, uv run --locked python3 scripts/check-root-agent-policy.py and supplemental uv run --locked sh tests/root-plan-lifecycle.sh all exited0. The controller test witnesses all six runtime acceptance items; Copier and root-policy checks witness only their declared alignment and structural predicates.
- The16 private finite-addition cases exercise source/header preservation,5/2 bounds, changed scope/owner/deadline, races and single-use claims, copied ledgers, unsafe files and swaps, durable exact recovery, baseline/product/control drift, ordinary failure/correction, pending and exact-target clearing review, checkpoint issue/verify/claim, and normal managed completion/publication. Their synthetic previous-controller Git delta proves migration geometry; it does not establish historical b525 controller-release provenance. No real425 ledger was admitted or resumed.
- Prereview evidence remains retained: focused runs1 and2 passed their declared checks; bounded additional checkpoint and unsafe-source reproductions exposed missing comparisons before final review. The scoped fixes and regression cases passed the final336-test run. These offline fixtures neither spend actual444 remediation rounds nor erase real historical failures.
- Formal review2 was actually created through the parent-acquired cloud_threads source: thread01a1168a-f29a-706d-a2f5-ea1d2d3430ac, turn01a1168b-1436-75b5-8b54-d612fbc09d7d, resultmsg_0d5807aa3afaba1b016ac64a7707988191a7d54f3951330a37. Complete seven-page acquisition and immediate equal reread were retained. Adopted controller cloud-result admitted the exact patch with verdict none and findings[]; the requested model was gpt-5.6-sol/high, while provider execution and inherited native context/tool/spend guarantees remain unknown.
- Actual444 usage is cumulative creation4/formal2 under the unchanged2026-10-08T06:59:00Z deadline, with zero remaining review/creation slots and zero parent-direct remediation rounds. The invalid initial route and formal1 prelaunch approval rejection remain spent in append-only history. Formal1 was closed as create_failed; the specific payload/destination approval authorized only the final remaining creation/review. Prior425/442/443 usage8/4 remains separate and retained; aggregate product consumption is12/6. Four policy assessments remain separate from product formal receipts.
- Unchanged authoritative validation ran exactly once in this task worktree environment: uv run --locked sh scripts/lint-project-workflow.sh exited0, output SHA2563f3d6430a57737773d3aacfca674c2bdb1dbac4eaa8d259a23ec6fc4014bbc34; uv run --locked sh tests/smoke.sh exited0, output SHA2569c1ade4c9dd7b35ac7de6a91fc647c9c5952e4623c40f6265cadfce162648dfe. Existing adopted controller cloud-validation accepted authoritative-validation-1 with exit0. No candidate exception, validator weakening or validation retry was used.
- Existing adopted controller SHA256933501927039b5c6650a284033f95759aad4e7ca81e0df98b9bcdd20b8602289 passed both completion and archive checks before lifecycle annotation, with the original plan digest and exact reviewed target. The accepted execution snapshot is SHA2565b27d25c8945aee6853e65823d958f579ec88062679c89c8b59f05b1821afa88. Candidate code did not certify its own implementation acceptance. Normal checked completion, commit and manage-plan-worktrees publication retain the existing guards.
- Main-session acceptance checked all18 original evidence files by exact bytes, mode, device and inode; they remain unchanged. Related425/442/443 product worktrees remain outside this task's write authority. New control adoption requires the actual normally published accepted commit; real425 still requires its own fresh bound approval, live prospective deadline and normally published activation.
- Private manifests, captures, receipts and command logs are under /tmp/plan444-finite-addition-20261007-r2x3zrfm. Parent-transferred actual cloud acquisition is primary review evidence; a complete external transcript of the implementation session and complete hook-event coverage were not available and are not asserted. No additional implementation helper, push, API/auth/OS configuration change, real425 route or442 recovery was performed.
