# Implement Issue18 shared execution control from the retained445 candidate

status: deferred
completion_deferred_reason: Owner-approved functional ordering now prioritizes independent read-only PR intake; the original expired migration deadline, evidence holds, requirements and cumulative consumption remain unchanged.
primary_invariant: One actual owner migration contract and cumulative parent allowance govern every supported enrolled effect; preserved history, independent acceptance and mandatory validation cannot be replaced by candidate control.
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
standing_continuation_authorization: 承認する。
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Retained445 contains34 changed files and offline accounting, concurrency, crash, result and publication-scope tests; adopted CLI provides the owner-approved once-only incremental bootstrap.","kind":"existing_mechanism"}
  - {"evidence":"Owner approved cumulative15 starts/6 judgments/10800 seconds and2026-10-09T02:30Z deadline. Exact policy assessment and unchanged lint/smoke passed; policy published at19f759d.","kind":"existing_mechanism"}
completion_conditions:
  - Root and generated policy refer to one actual parent-acquired permission contract; project-owned policy survives Copier and self-authored approval or broader effects refuse.
  - Enabled correction uses remaining root allowance, preserves findings by cause/requirement, detects two no-progress rounds, and keeps final independent clearing review and unchanged mandatory checks.
  - One canonical append-only locked record reserves results and starts atomically; all descendants share finite valid-judgment, call-attempt and cumulative review-time limits without refund, replay or lost uncertain effects.
  - Concurrent clocks and active/wait intervals preserve cumulative time and visible overrun; exact target and latest clearing result gate completion, including the last permitted pass and target-changing validation.
  - One versioned machine policy resolves unchanged standard limits and explicitly parent-acquired task exceptions; typed review requests reject missing provider wording, scope, role or target before calls.
  - Derivation, split, reconstruction, alternative strategy, restart and explicit migration retain one budget and immutable acceptance/history; unknown old usage, expired permission, rollback or conflict keeps effects stopped.
  - Offline supported entrypoint and generated-project flows cover first adoption, migration, conflict/rollback and publication. Independent review and full lint/smoke remain mandatory; fixtures do not claim live service or productivity evidence.
  - Same-lineage pause/resume retains usage, holds and successes with fully matching evidence keys; expiry or revocation stays ineffective, and changed or unclassified dependencies invalidate affected success conservatively.
completion_witness_map:
  - {"condition_sha256":"sha256:00055660195be9e8c46df8769de9f3af27c7627fdc452858c5a6d84f87abde39","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:39e74940ecf63c4656fdbba0b523e1ed6e0c2f95816b4761f922d76ec31155c2","witness":"python3 tests/test-owner-delegation.py"}
  - {"condition_sha256":"sha256:1294e47550bbfbd7f8fd539eea9f9f7e0694bb806e7a7b72f5950bf60b43313b","witness":"python3 tests/test-owner-delegation.py"}
  - {"condition_sha256":"sha256:3828ec24fda15b26052df497a6ca721df73a861dc2921b4f94695600145a6eaa","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:ef62c3aa43a1fa9ec6b2c20cdbd0f83e713b83eef3d9e64578531189f4ef27c7","witness":"python3 tests/test-owner-delegation.py"}
  - {"condition_sha256":"sha256:de629d4e8e000e4508ac1ddf554b3b6b17783a56249400cfa46ab7ee9ba9aa99","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:f38f6722b8fcc35444451b8e1eb176af71c91fd917961e173d962340b62e2b49","witness":"bash tests/root-plan-lifecycle.sh"}
  - {"condition_sha256":"sha256:6f811e121eab7a50fae47ce98871274a8613b5aa222e09ec127060bbc4655b47","witness":"python3 tests/test-owner-delegation.py"}
write_scope:
  - AGENTS.md
  - docs/agent/PROJECT_POLICY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - scripts/check-copier-template.py
  - scripts/check-external-service-policy.py
  - scripts/lint-project-workflow.sh
  - scripts/plan-execution-state.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/project_workflow/owner_delegation.py
  - template/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md.jinja
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/scripts/check-external-service-policy.py
  - template/.project-agent-workflow/scripts/owner_delegation.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - template/AGENTS.md.jinja
  - template/docs/agent/PROJECT_POLICY.md
  - tests/smoke.sh
  - tests/test-owner-delegation.py
  - tests/test-plan-execution-state.py
  - docs/agent/delegation-policy.json
  - template/.project-agent-workflow/docs/agent/delegation-policy.json
  - scripts/manage-plan-worktrees.py
  - scripts/project_workflow/plan_authoring.py
  - scripts/project_workflow/worktree_guard.py
  - scripts/restructure-plan.py
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/manage-plan-worktrees.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - template/.project-agent-workflow/scripts/restructure-plan.py
  - template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/worktree_guard.py
  - tests/test-plan-restructure.py
  - tests/validation_tools/plan_authoring.py
preservation_scope:
  - none
context_files:
  - docs/plan/active/445-implement-issue18-owner-delegation-and-shared-review-budget.md
  - docs/plan/active/446-admit-one-owner-approved445-recovery.md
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
  - implementation_mode is parent_direct; high-risk writable sandbox worker routing is refused.
  - Draft authoring input has no plan identifier or implementation-start authority until checked publication; historical source445/446 bytes remain preserved as context; only446 prospective lifecycle status is deferred.
  - Require actual parent reservation, frozen adopted route/preflight/result/validation gates and source freshness; candidate code runs only offline before acceptance.
  - Source445 and446 remain unaccepted, with historical bytes and external records preserved; one named owner-approved incremental controller component is initialized exactly once, without accepted-predecessor fiction or budget reset.
checked_summary_ja: 保存済み候補を使い、共通の実行制御を実装する。

## Decisions

- Use one owner-approved incremental component and frozen adopted CLI, not reopening445/446 or treating their stopped history as an accepted predecessor.
- Reuse the exact34-file candidate selectively; preserve the newly published bootstrap specification during replay and extend existing adapters rather than adding recovery-authority code.
- Original445 acceptance remains exact; this component does not retroactively clear445 findings, complete old ledgers or adopt operational policy.
- Parent observes old8/1/4033 plus policy assessment223.874871970 seconds: current9/1/4256.874871970; all new operations share cumulative15/6/10800 and deadline2026-10-09T02:30Z.
- Ordinary correction preserves failures and unchanged gates. Initial controller subset is at most4 starts/2 formal reviews, one correction and two full validation cycles, reserved inside parent remainder; no continuation or second genesis replenishes it.
- User merges substantive controller PR and authorizes operational adoption before dependent live work. No release, calc-sapo migration,425 restart or deployment.
- The added machine-policy/typed-request completion condition refines retained acceptance2,6,8; the pause/resume condition refines retained acceptance7. Every original acceptance text stays byte-exact; no new obligation is dropped by the8-item schema limit.
- Exclude retained smoke uv-option changes unrelated to enrolled-owner acceptance; retain only needed preservation/enrolled-caller tests. A path in scope is not a mandate to copy every retained hunk.

## Tasks

- [ ] Freeze the adopted controller and dependencies, exact old source digests and candidate; bind the actual migration approval and one increment in private parent records.
- [ ] Publish this admitted plan through checked authoring and managed worktree; initialize only the once-authorized incremental execution with adopted CLI, standing authorization and actual independent route before product writes.
- [ ] Replay only in-scope preserved product bytes with normal conflict handling that retains adopted policy; implement machine policy resolution, approved exceptions, typed request preflight and same-lineage pause/resume.
- [ ] Review exact diff/invariants, obtain parent-acquired exact-target independent clearing review, run every declared focused witness and unchanged mandatory suites in task environment.
- [ ] Commit, complete and checked-publish only accepted scope; prepare authorized draft PR and verify exact-SHA CI. Keep user adoption and later components separate.

## Validation Notes

- Actual owner approval: 承認する。 at2026-10-08T14:41:15Z, parent-forwarded complete proposal at14:28:57Z; API message identity remains not_observed.
- Policy transaction19f759d536f2f100583ec88a3f75b8d629fd6b21 passed independent policy assessment, lint591.942700999s and smoke124.849709400s; no product formal clearance is inferred.
- Unmeasured implementation/review durations remain estimates. Whole445 acceptance is retained here so core reuse does not silently defer existing gates.
- Accepted source policy19f759d has the owner-directed policy-only bootstrap. First component gets at most4 starts/2 formal judgments;2 starts remain reserved in the parent allocation for later PR reviews. Current remainder6 starts/5 judgments/6543.125128 seconds; implementation/test time is separate.
