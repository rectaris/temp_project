# Compare verified native review input references without reusing authority

status: replanned
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"native_review_inputs.prepare297-422 already owns locked code/plan/policy/specification/findings/original references and the canonical packet; evidence_bytes114-118 reuses bounded private reads. Runner6312-6378 has one optional preparation branch. Add reporting only, not another collector or receipt.","kind":"existing_mechanism"}
  - {"evidence":"Actual offline CLI root0/unchanged: sha256:29da7eee6a3d7eae5353ac7be6491c6e53aeba3ff1fde745872d5c69db48492a. Generated ordinary0/unchanged, root-profile original refused1: sha256:2eaff8fba01ff6901b700c5f10595e1847b518800ce0242c2f0d3b3ce520b716. No native or adoption proof.","kind":"existing_mechanism"}
  - {"evidence":"Registered NativeReviewInputsTest already composes actual root/generated CLIs, stale target/spec and private-input refusal, non-mutation, original correspondence and real installed Copier consumers. Reuse its existing fresh/update installer and shared test driver; no new test registry/module is needed.","kind":"existing_mechanism"}
  - {"evidence":"Retained478 concerns checked same-requirement scope addition/schema4 and owner reservations. Keep its candidate/stops/refusal and authoring_correspondence/current_inputs unchanged. This optional data report adds no revision, reservation, execution, validation, acceptance or adoption path.","kind":"existing_mechanism"}
completion_conditions:
  - JSON reports only currently verified admitted review/diagnosis input identities: scoped code, admitted plan, adopted policy, ordered specifications, retained findings/failure metadata and selected originals/captures. Preserve explicit unobserved coverage and copy no source body.
  - One explicit bounded owned prior report yields deterministic equal/changed/added/removed/unobserved reference comparisons and locator differences. Prior origin remains unobserved, normative direct reads remain mandatory, and equality never reuses review, validation or authority.
  - Default text and the eight-field packet remain intact. Stale, unadopted, held, missing-current-input, unsafe-prior and incompatible-route cases refuse without mutation or dispatch; actual fresh and updated installed consumers execute the optional path.
completion_witness_map:
  - {"condition_sha256":"sha256:8ae523279c762f03403d5a6bcaedebdb6909291d7a8ea7f6c3e28956dcf2952d","witness":"python3 tests/test-validation-tools.py NativeReviewInputsTest"}
  - {"condition_sha256":"sha256:333dc64c0c2ea0d8947e30248cc9e9fc546cd0d64edcbdbddcf3ea620069edc0","witness":"python3 tests/test-validation-tools.py NativeReviewInputsTest"}
  - {"condition_sha256":"sha256:fa2c5b625dfe99129c1a254d05f50140fb797b5561555f0608cdbd725d4cd02f","witness":"python3 tests/test-validation-tools.py NativeReviewInputsTest"}
write_scope:
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py
  - scripts/project_workflow/native_review_inputs.py
  - template/.project-agent-workflow/scripts/native_review_inputs.py
  - tests/validation_tools/native_review_inputs.py
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/project_workflow/native_review_execution.py
  - scripts/project_workflow/parent_authority.py
  - scripts/project_workflow/plan_authoring.py
  - tests/test-validation-tools.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/plan/checked/2026/10/16-31/520-display-digest-pinned-baseline100-indices.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_CONTEXT_COMPRESSION.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py NativeReviewInputsTest
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Optional JSON comparison of existing verified native-review input references distinguishes equal, changed and unobserved identities from an explicit prior report without source bodies, default text/packet drift, authority reuse or gate bypass; root, generated and actual installed copy/update consumers preserve the same boundary.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:175424456bf24c3669ba49f6c4f383dab71d637ab5f415ae3e6344c8b95e6591","stage":"focused","witness":"python3 tests/test-validation-tools.py NativeReviewInputsTest"}
primary_invariant: preserve the complete coupled source acceptance baseline
replan_sources:
  - docs/plan/active/522-compare-verified-native-input-references.md
replan_contract: docs/plan/replanned/contracts/522-complete-native-input-comparison-under-existing-contracts.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/523-complete-native-input-comparison-under-existing-contracts.md
inherited_acceptance_digests:
  - sha256:175424456bf24c3669ba49f6c4f383dab71d637ab5f415ae3e6344c8b95e6591
checked_summary_ja: 検証済みレビュー入力の参照を権限の再利用なしに比較する

## Decisions

- One indivisible Tier1 ordinary/low advisory input-reference comparison invariant and exactly one acceptance. Local completion only. Keep source520 accepted/publication e723b1607f9c85cecd506c2fd2c17530583993b6 retired, adopted7501/B2, canonical reviewer registry, observed83/8/135/5/147 and unknown history, eight obligations and source478 non-runnable. No new controller adoption.
- Add --format text|json and --previous-inputs FILE only to prepare-native-review. Text remains the default and previous input requires JSON. Keep existing current_inputs, authoring correspondence, all original protected-source gates and canonical eight-field packet. Dispatch/collect keep normal text and their existing protocol; JSON is an advisory report, not an alternative native request/receipt.
- Project only already verified references from the same locked preparation. Distinguish scoped code/base/scope, admitted-plan, policy, ordered specification, retained finding/failure and explicitly selected original/capture identities. Preserve observed versus unobserved and original-origin/semantic/coverage/range unknowns; never open inferred extra sources or copy source, log, requirement or witness bodies.
- Compare stable reference keys with one explicitly selected bounded owned prior JSON report through existing private readers. Report equal/changed/added/removed/unobserved and locator changes deterministically; two absent values are not observed equality. Supplied prior metadata has unverified origin and cannot prove authenticity, current source or applicability.
- Required normative and active-task originals remain direct reads even when identities match. All source-read permissions, fresh review/validation, historical failures/holds and actual refusals stay binding. No cache, auto-discovery, model call, state/registry/pointer/counter/Git write, scope revision, continuation, receipt or policy/adoption authority is added.
- Keep the existing text request/output bound and private-original rules. Reject malformed/duplicate/stale-incompatible or unsafe prior input before stdout; do not chmod/copy/normalize old evidence. JSON route output stays unavailable rather than widening the product-free route probe. Review/diagnosis use their unchanged existing reservation and failure gates.
- Mirror both runner/helper changes and the actual documentation owner references/orchestration.md into its mechanically normalized generated SPEC_ORCHESTRATION.md. Existing source/generated inventories, class driver and update overlays already cover these eight files; add no module, loader, registry, evidence-admission schema or mandatory collector.
- Although native input paths overlap retained478, do not change authoring_correspondence, current_inputs, plan_authoring, create-plan, schema4, owner authorization or revision-source fixtures. Do not execute, rephrase, split, reroute or substitute its refused operation. The new JSON cannot make that source runnable or clear its High/Medium findings.
- Main owns serial implementation, exact-target genuine native clearing review, actual focused and original own-locked lint/smoke, granular commits, normal archive and managed local publication/retirement. Candidate surface runs only in explicit offline fixtures before any separately authorized operational adoption. No writable or helper acceptance authority.
- The real Orca research orchestrator task4c4105b49208/dispatch ctx_b0d753cc7c94 settled failed for disclosed delegation/provenance deviations and its tab was released. Its source leads were independently checked; no retry or formal receipt claim. Use the existing Run for management and close any later completed role tabs.
- After publication reconcile only the exercised Issue30/17 child scope. Whole Issue30 source-range selection, broader context reuse and effect measurements remain open; Issue23 publication/local-commit prerequisites and Issue36 remain unresolved, not shelved or silently owner-blocked. No remote code push, PR, merge, release, provider/account/payment change or held-source retry.

## Tasks

- [x] Publish this validated active plan from its exact direct-task checkout, then prepare the separate exact implementation checkout.
- [ ] Implement the optional JSON references/comparison in existing preparation, preserving default packet/gates and mirrored delivery; add meaningful existing-suite CLI/negative/actual installed consumers and smoke the real changed path.
- [ ] Obtain genuine final-target independent clearance and the declared focused plus original lint/smoke in the own locked environment; accept only the exact matching in-scope product commit.
- [ ] Append actual proof without altering original Validation Notes, complete/archive through normal commands, commit the closing record and perform managed local publication/retirement; then update only proven Issue scope and continue remaining work.

## Validation Notes

- The user authorizes autonomous Issue feature development with actual Orca supervision, evidence-scoped feature/completion checks, closure only when all conditions hold and closed completed agent tabs. This goal is bounded review-input reporting, not whole Issue30 context/effect completion.
- Private issue30-native-input-comparison-decision-audit-after520.json records choices and verified source/CLI evidence before numbered admission. Existing root CLI with original and generated ordinary CLI each returned0 with unchanged fixture bytes/modes/mtimes/file sets; these are explicit offline synthetic protocol fixtures, not native execution or adoption.
- The first parent feasibility wrapper returned1 before emitting its inner rows and deleted its owned fixtures; retain capture45929c... and mark its exact inner result/original unavailable. New instrumented observations preserved selected exact bytes: root0, generated ordinary0, root-profile declaration in generated fixture1/structural refusal. This is parent fixture misuse evidence, not a claimed product repair or erased failure.
- Actual native repo_explorer spawn metadata was observed for two independent research slices under one Orca orchestrator; requested Luna/low/read-only differs from unobserved provider execution/enforcement. The failed dispatch, redundant-resolution claims and incomplete child trace remain retained. Main verified actual code/hash boundaries and rejected unsupported proposals; helper output is advisory only.
- Ruff references previously refused textDocument/references with -32601; do not repeat an unavailable lookup. Bounded literal mapping identifies prepare CLI and dispatch/collect callers, and authoring_correspondence only its existing caller. Diagnostics remain available. Keep the authoring correspondence implementation and source478 frozen requirements untouched.
- The initial readonly authoring check refused a witness claim over400 bytes before plan publication. Preserve input01 and capture c64d7443cfab5aebc71ac8f2715215de42fffa7502cecf4580a67f18b781e330; input02 shortens only that claim, with the command, scope, requirement and acceptance unchanged. The successful local-goal preflight is reused, not repeated.
- The first own-locked authoring lint exited1 (capture39b80a...) because changes.py307 copies only git ls-files paths: the tracked active index named the new untracked522, which its temporary clone omitted. Record38b773... retained diagnosis_required before further work. Exact parent read-only test reproduced1; an independent native change_reviewer source assessment confirmed only the copy mechanism, not a canonical implementation diagnosis receipt. Its Orca dispatch7e0188... and tab were completed/released.
- Parent counterexample86e397... added only the exact existing draft bytes in a private clone; the same positive early CLI exited0 while the source index/draft bytes remained unchanged. The user then explicitly selected "同じtaskで限定補正を進める" after the two-file, unchanged-check proposal. Authorizationfb8c06... binds the same task/draft/index, retains the failure/diagnosis and grants no code/test/validation/controller change, fabricated ledger/receipt or source478 resumption.
- That bounded same-task git add exited0(12f610...). The original own-locked authoring lint exited0 in1519.397602953s(2c7563...), then smoke exited0 in146.189540752s(975a69...). Retained smoke stderr contains fixture environment/re-init warnings and fallback observation, not a claim of warning-free output. Normal authoring commit6822f2c58ab7c0ce2a16a5f119e2659c791798ce was locally published to refs/heads/dev; its exact authoring checkout/branch were removed and raw evidence relocated by the adopted manager.
- Separate published-plan checkout preparation670799... synced its own locked environment exactly once. Adopted B2 parent-direct preparation0b7ed0... admitted schema8 genesis4f94358a417f58478cb0e3f7d4c5418ba94bb03b7070b26e864cd3ab3fd7e83c with policy7a0614..., accepted520 predecessor and the same canonical reviewer registry. This is normal new-feature admission after authoring publication, not a retrospective authoring-failure execution or an old-run reset.
- Actual optional-path smokea0add7644a57169bd571e7dc8d45a8332c803d9e7883d98ff65e9fb17444f053 ran root with a selected original and generated ordinary CLIs: each JSON/comparison exited0, default canonical packets matched, absent failures stayed unobserved and fixture bytes/modes/mtimes/file sets stayed unchanged. Each changed-target retry was an expected refusal1 with no stdout or mutation. Private proofd31c5c... preserves exact script bytes and every case before owned scaffold removal; these are disposable offline CLI observations, not native model invocation or operational adoption.
- Initial declared own-locked focused NativeReviewInputsTest exited1 after32 tests (7b4151...): the new lifecycle subcase raised FileNotFoundError at1102 before product invocation, and the0644 prior subcase expected refusal but observed0 at1070. Task2 is restored pending because those negative fixtures are not valid completion proof. No fixture/product correction or validation rerun followed.
- The first parent capture-admission report incorrectly used the empty default target(False) and was refused1(4463da...); canonical state remained active/event0. Retain that report. Correcting only the parent report to the actual target(True) admitted the same failed capture once(de7a5c...), setting diagnosis_required with failurec5d2cdc05da9d416cc43484e583b89ffff066b2148b9e555abbe1fe0346632d2 and exact product target6591f45d677bd2526e8d504d10c8ce2a2b3d35b62e4be65f8edacb6285b9fea3.
- Main had incorrectly run focused validation before establishing the run's native route. The subsequent Orca source assessment task38f9a175ce05/dispatch31cbc9ee5a15 used one fresh requested change_reviewer with write_scope[]; main matched four source hashes and accepted only the source mechanisms. Its actual spawn returned only a task name, not formal runtime/profile/provider proof. Its completed tab was released, transcript archived and delivery acknowledged.
- The user explicitly selected "通常native handoffで診断を続ける" after the bounded normal-helper proposal. Authorization1f910d... preserved the same account, source, stopped failure and genuine gates; it authorized no new adapter/controller/protocol/adoption/genesis, refusal bypass or source478 retry. Existing diagnosis_read passed. One normal native route completed0, made one static plan read and returned ROUTE-READY; actual manifest/session/packet/tool evidence and inherited_turns0 were admitted by B2(987bb3..., routefc2dc1...) without clearing diagnosis_required.
- First genuine formal diagnosis completed0 but returned Medium/inconclusive because only command/output-digest metadata, not concrete failed nodes, had reached it. Collectioncd4b65..., admission353c4f... and recorded inconclusivea2dc74... preserve that result and its spent observations. New bounded parent metadata08759c... binds actual nodes, exception/assertion fields, line numbers and expected/actual outcomes to original combined output1b1e0d...; no raw output/source/credential body was copied.
- A parent-only pre-effect normal-handoff attempt exited1 because its execution-directory literal selected the adopted bundle. Retain evidence181b00... and the original command. Canonical reservation9 stayed unchanged and actual/mistaken destinations, run log and claim were absent; selector/provider/model effects had not begun. Only the operational base literal was corrected(320fc5...), then the same unexecuted reservation/run completed0 through all unchanged current_inputs/preparation/runtime/authorization/claim gates.
- The second genuine diagnosis returned Medium with both immediate causes source-explained and stronger0600-confidentiality/lifecycle-snapshot intent explicitly uncertain. Its full binary/full-index diff matched target6591f45.... Normal collection273f05..., admissionda94a7... and receiptdf58b561e39890417574daad86eba8a7006bd59564ef069c50e426ea3d5df76b support parent's confirmed immediate-cause record9f8e3a.../diagnosis3dc167.... This confirms the observed failure mechanism only, not product clearance or a new input requirement; both Medium results remain retained.
- Parent classification6da4bd.../event499cd4... set replan_required against that exact failure/confirmed diagnosis and one original affected invariant. A standalone tests/docs repair lacks an independently acceptable validation boundary: the new failing JSON cases depend on the unaccepted eight-file feature absent at published6822. Carrying preserved dirty modules grants no validation/apply/acceptance authority, and accepting the whole feature as a repair would relabel unfinished source work. The installed reason spec_drift reflects that validation-method boundary, not changed user requirements, acceptance, source scope, safety or validation authority.
- Full option/risk analysis remains outside this active plan in private checker-522-post-failure-classification-decision-audit.json(314b0d...). Keep all eight dirty product files unchanged and all original acceptance/condition/witness digests. One product-changing Tier1 parent-direct successor may promote the complete snapshot only after a bounded verbatim owner authorization to continue implementation through successors. No successor has been authored, no stopped run reopened, no product commit/publication made and no Issue30/17 completion claimed.
- Known cumulative observations are83 corrections,10 diagnosis attempts,137 formal reviews,5 reconstructions and149 review requests; historical unknown consumption stays unknown. This stop is not count-only exhaustion. Source478, its original High/Medium findings, non-runnable state and actual owner-reported cyber_policy refusal remain binding with unknown provider/request/time/stage/target. No service/account/backend change or refused-payload retry occurred.
