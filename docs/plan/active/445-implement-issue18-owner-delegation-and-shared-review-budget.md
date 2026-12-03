# Implement Issue18 owner delegation and shared review budget

status: deferred
completion_deferred_reason: Owner-approved separately accepted446 recovery control must precede any resumed445 effect.
primary_invariant: Every supported effect of an explicitly enrolled owner task and its descendants stays inside one actual finite permission, immutable acceptance and canonical cumulative review budget; no restart, finding, migration or candidate can create authority or erase spend.
task_types:
  - planning_docs
  - template_workflow
  - security
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
standing_continuation_authorization: この方針で開発を進めよ。
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"bd130ba Cloud source/mode binding, locked parent registries, immutable continuation leaves and exact-target actual review/validation gates provide the accepted initial-adoption path.","kind":"existing_mechanism"}
  - {"evidence":"Existing parent-acquisition trust explicitly separates coherent local provenance from provider authenticity; Issue18 selects six valid judgments, ten starts and 5400 review seconds.","kind":"existing_mechanism"}
  - {"evidence":"The installed authoring library derives scope, completion and acceptance digests. Worktree publication preserves one task owner and exact source branch.","kind":"existing_mechanism"}
  - {"evidence":"Offline execution/restructure/worker/worktree tests and Copier source inventories allow the new module and enrolled gates to be exercised while preserving old schemas.","kind":"existing_mechanism"}
completion_conditions:
  - Root and generated policy refer to one actual parent-acquired permission contract; project-owned policy survives Copier and self-authored approval or broader effects refuse.
  - Enabled correction uses remaining root allowance, preserves findings by cause/requirement, detects two no-progress rounds, and keeps final independent clearing review and unchanged mandatory checks.
  - One canonical append-only locked record reserves results and starts atomically; all descendants share finite valid-judgment, call-attempt and cumulative review-time limits without refund, replay or lost uncertain effects.
  - Concurrent clocks and active/wait intervals preserve cumulative time and visible overrun; exact target and latest clearing result gate completion, including the last permitted pass and target-changing validation.
  - Derivation, split, reconstruction, alternative strategy, restart and explicit migration retain one budget and immutable acceptance/history; unknown old usage, expired permission, rollback or conflict keeps effects stopped.
  - Offline supported entrypoint and generated-project flows cover first adoption, migration, conflict/rollback and publication. Independent review and full lint/smoke remain mandatory; fixtures do not claim live service or productivity evidence.
completion_witness_map:
  - {"condition_sha256":"sha256:00055660195be9e8c46df8769de9f3af27c7627fdc452858c5a6d84f87abde39","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:39e74940ecf63c4656fdbba0b523e1ed6e0c2f95816b4761f922d76ec31155c2","witness":"python3 tests/test-owner-delegation.py"}
  - {"condition_sha256":"sha256:1294e47550bbfbd7f8fd539eea9f9f7e0694bb806e7a7b72f5950bf60b43313b","witness":"python3 tests/test-owner-delegation.py"}
  - {"condition_sha256":"sha256:3828ec24fda15b26052df497a6ca721df73a861dc2921b4f94695600145a6eaa","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:de629d4e8e000e4508ac1ddf554b3b6b17783a56249400cfa46ab7ee9ba9aa99","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:f38f6722b8fcc35444451b8e1eb176af71c91fd917961e173d962340b62e2b49","witness":"bash tests/root-plan-lifecycle.sh"}
write_scope:
  - AGENTS.md
  - template/AGENTS.md.jinja
  - template/.project-agent-workflow/AGENTS.md
  - docs/agent/PROJECT_POLICY.md
  - template/docs/agent/PROJECT_POLICY.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - template/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md.jinja
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - scripts/check-external-service-policy.py
  - template/.project-agent-workflow/scripts/check-external-service-policy.py
  - scripts/check-root-agent-policy.py
  - template/.project-agent-workflow/scripts/lint-plan-docs.py
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py
  - tests/test-sandboxed-plan-worker.py
  - scripts/project_workflow/owner_delegation.py
  - template/.project-agent-workflow/scripts/owner_delegation.py
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - tests/test-owner-delegation.py
  - tests/test-plan-execution-state.py
  - scripts/restructure-plan.py
  - template/.project-agent-workflow/scripts/restructure-plan.py
  - scripts/manage-plan-worktrees.py
  - template/.project-agent-workflow/scripts/manage-plan-worktrees.py
  - scripts/project_workflow/worktree_guard.py
  - template/.project-agent-workflow/scripts/worktree_guard.py
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - template/.project-agent-workflow/scripts/planlib.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - scripts/lint-project-workflow.sh
  - tests/test-plan-restructure.py
  - tests/test-validation-tools.py
  - tests/validation_tools/plan_authoring.py
  - tests/validation_tools/worktrees.py
  - tests/root-plan-lifecycle.sh
  - tests/smoke.sh
preservation_scope:
  - none
context_files:
  - docs/plan/backlog/431-bind-expiring-owner-policy-to-standing-continuations.md
  - docs/plan/backlog/432-preserve-owner-budgets-across-plan-lineage.md
  - docs/plan/backlog/433-implement-delegated-replanning-and-stopped-admission.md
  - docs/plan/checked/2026/10/01-15/440-add-owner-selected-delegated-cloud-review-mode.md
  - docs/plan/checked/2026/10/01-15/444-admit-finite-cloud-addition-for-preserved425-history.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 scripts/check-copier-template.py
  - python3 tests/test-owner-delegation.py
  - python3 tests/test-plan-execution-state.py
  - python3 tests/test-plan-restructure.py
  - bash tests/root-plan-lifecycle.sh
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Within actual owner purpose and acceptance, ordinary fixes, necessary derived work and equivalent implementations continue; purpose/specification/acceptance or effect expansion pauses only dependent work for owner decision.
  - Parent provenance, permission expiry, repository, exact scope, delegate and OpenAI destination are bound. Child edits cannot increase authority; autonomous merge refuses semantic/mixed changes, stale CI, unresolved findings or unauthorized publication.
  - A High/Medium judgment consumes one valid judgment but no fictitious correction. Evidence tracks causes, rewording, recurrence, regressions and contradiction; two rounds without demonstrated progress require strategy inspection within the same acceptance and spend.
  - Congestion, communication/start failure, timeout, malformed response, permission denial and uncertain completion remain distinct. No-result release requires proven terminal completion; unresolved reservation and conflicting/unsupported judgment never become a pass.
  - Trial limits are six valid judgments, ten review starts and 5400 cumulative review seconds. Atomic remaining-one-slot races refuse overreservation; parallel execution and retry wait sum. Time threshold stops starts and requests cancellation, retaining delayed-stop overrun and uncertain holds.
  - Results bind root/task, approval/budget version and exact base+patch/contracts or commit. Duplicate, delayed, wrong-task and contradictory responses cannot double count or accept another target. Last in-time pass permits only unchanged-target mandatory validation and completion.
  - All descendants and restarts share one budget. Existing-task migration links fresh actual admission to immutable old failures, spend, expiry and unmet acceptance; unknown usage is not zero. Conflict and older-controller rollback retain reservations and safely stop unsupported records.
  - Root/template callers, contract distribution and generated Copier preserve project-owned policy and enforced gates. Frozen adopted controller owns first acceptance; every declared lint/smoke check runs on final target. Report fixtures, actual services and measured productivity separately.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:c0ffff58ce59f5324dc46947567bb1fd321c0b2720a55fe089122d8be6ec27b7","stage":"focused","witness":"python3 tests/test-owner-delegation.py"}
  - {"acceptance_sha256":"sha256:bb80d5af93f2e5ee3970f654ed29e1d86d952a4479c8cdb74e5bfdbc3b1c1adb","stage":"focused","witness":"python3 tests/test-owner-delegation.py"}
  - {"acceptance_sha256":"sha256:4f482855a17e699bd1305a6e58ccbee83be1b23f8bed13f9b1563841e550cc61","stage":"focused","witness":"python3 tests/test-owner-delegation.py"}
  - {"acceptance_sha256":"sha256:eb4ce8c13fa59ed14c093bf6b15fb4442b747366d53ac003d37078bd1290e0a2","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:a213de951ef6d4705fdba80d4bdb5c0474df2a47aae3f8ece680a53d7e9fc3b5","stage":"focused","witness":"python3 tests/test-owner-delegation.py"}
  - {"acceptance_sha256":"sha256:51a2cd73693ae781d9f22a7ca1238f6d66d02704caecd4c7fdcdabc6ee03de9d","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:a9d76977409e9712a89dd1e7b4065d16cba080b3ce1cf2772cd2520849442871","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:daa5df6d23bd7bf9bdb7c9af30308383ce358afd5a3f7bf5f9352b7e4262fa7c","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
integration_gates:
  - Before the first product write, publish this active plan normally, initialize one fresh logical Issue18 ledger with the adopted controller and actual owner selection, register standing authority and admit the actual Cloud route. A fixture or advisory helper is not a route or formal review.
  - No candidate controller controls initial init/reserve/result/validation/completion/archive acceptance. Freeze its adopted executable and relative-import dependency closure before product writes.
  - Treat the initial contract/accounting/migration substeps as one integration under the same canonical owner admission invariant and one finite Issue allowance; do not split them into fresh executions for more reviews.
  - Only actual independent clearing review, every exact-target declared witness and full mandatory suite authorize checked publication. All initial adoption-related review starts/time share Issue18 parent accounting.
  - No release, main merge, calc-sapo write, historical-task activation, deploy, OS/authentication changes or native session-evidence repair are authorized by this implementing plan.
checked_summary_ja: 所有者の委任範囲と派生作業共通の有限レビュー予算を実装する。

## Decisions

- Authority source is the owner instruction by Sentinel_044507bf40ec81919968289a162cf541 at 2026-10-08 05:21 UTC, quoted with the actual fetched Issue18 proposal context. Parent acquisition is a supported-entrypoint trust boundary, never cryptographic or real-world identity proof.
- Use one explicit enrolled contract and canonical parent-owned record integrated with existing execution/continuation/reviewer/worktree records. Keep stable policy in root docs/agent/PROJECT_POLICY.md and the protected generated project-owned extension point; AGENTS routes without granting permission.
- Put shared bounded accounting in scripts/project_workflow/owner_delegation.py with the managed counterpart; keep directly invoked existing commands stable. Absence of enrollment preserves every historical schema and gate.
- Separate reservation, durable call-boundary start and proven terminal settlement. Uncalled reservations block concurrency but are not invented calls; ambiguous starts retain holds. Failed/no-result starts never refund, valid judgments settle only once against exact source and target.
- Account each review execution/service wait/result wait and retry wait interval; sum parallel runs. Persist monotonic/realtime and process/boot continuity evidence. Backward clocks or unobserved restart intervals stop new effects until conservative verified charge; never infer zero.
- The 5400-second boundary stops new work and requests interruption. Later unavoidable service-stop delay is visible overrun; no fabricated grace. A last pass is clear only if observed and admitted in time on the unchanged latest target.
- Preserve failed validations and real finding signatures. Ordinary diagnosis/correction and equivalent implementation are allowed only inside the owner contract; unsupported cause, changed requirements/effects or insufficient remainder stay stopped. Two no-progress rounds require strategy inspection, not automatic approval seeking.
- Wire every supported review, correction, reconstruction, checkpoint, worktree, completion and publication caller to the same enrollment/version. Derived plans may narrow exact scope; no child can broaden scope, authority, acceptance or totals.
- Retain 431–433 unchanged with exact old acceptance and unresolved native gate. They are not satisfied by this Issue. Keep 425/442/443/444 histories and saved425 product patch untouched; real425 recovery, calc-sapo adoption, release, main merge and deployment are outside this task.
- First adoption uses the frozen bd130ba accepted controller and dependencies against this task checkout. Select creation5/formal4 as a stricter installed subset, preserve epoch2/cumulative4 gates, and parent-manage all Issue6/10/5400 accounting until adoption. Never create another genesis to replenish this logical Issue.
- Execute new controller only in offline fixtures before exact clearing independent review, real focused/full validation and normal checked publication. Candidate code cannot authorize its own implementation.
- Finish as a draft PR with exact published-SHA CI verified; behavior/policy adoption is owner-merged. Necessary dependencies must be explicit in the PR diff, not silently mixed with unrelated local history.

## Tasks

- [ ] Implement the explicit owner contract, stable policy routing, canonical atomic shared record and command readers with no default enrollment or generated permission.
- [ ] Implement exact result/start/time accounting, concurrent last-slot claims, cancellation/unknown recovery, target binding and parent-observed classifications.
- [ ] Wire enrolled correction/review/lineage/worktree/authoring/checkpoint/effect boundaries; preserve historical mode behavior and unresolved findings.
- [ ] Exercise cause/progress tracking, two-round strategy inspection, equivalent implementation success/regression and final unchanged-target completion.
- [ ] Add offline migration, interrupted-call/settlement, rollback, unsafe/replayed owner record, delayed/duplicate/conflicting result and generated-policy preservation scenarios through supported commands.
- [ ] Perform parent diff/invariant review and adversarial preflight; obtain actual separate read-only independent Cloud review under the frozen adopted controller.
- [ ] Run all declared focused witnesses, then unchanged mandatory lint and smoke once for the otherwise acceptable target; preserve actual command/status/output captures and follow installed failure gates.
- [ ] Commit only the reviewed scope, complete/archive with adopted gates, publish and retire the exact managed task worktree, then create the owner-merged draft PR and verify its exact CI target.

## Validation Notes

- Owner words: この方針で開発を進めよ。 Source: parent thread 01a11868-106d-75d6-8d79-78db6b86500b; user Sentinel_044507bf40ec81919968289a162cf541, 2026-10-08 05:21 UTC. Actual Issue18 body fetched through GitHub fetch_issue and public page on 2026-10-08.
- Preparation baseline bd130babe9c3fecc2c37f38a55fb4e679513d4de. This is a new logical Issue purpose, not supplementation of stopped425/444. The444 once-only adoption exception is not reused.
- Initial adopted controller enforces at most creation5/formal4 and existing epoch transitions; Issue-wide6 valid/10 starts/5400 seconds remain explicitly parent-observed during bootstrap. Advisory acquisition is separately counted and is not formal acceptance.
- Unavailable child Cloud tools are handed to the actual parent create/read capability. Parent returns actual creation and complete fixed-turn page captures plus fresh equal reread; child does not fabricate them.
- Authoring preparation and fixtures do not demonstrate live service reliability, provider execution, fees or reduction of development overhead.

Owner-approved limited recovery at2026-10-08T11:50:30Z and extra shared start at11:59:14Z require separate controller adoption before resumed445 work. This deferral preserves every acceptance item and saved candidate; old ledgers, late-write violation, source_invalid and all consumption remain unchanged.
