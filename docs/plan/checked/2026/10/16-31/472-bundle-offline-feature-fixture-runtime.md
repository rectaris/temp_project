# Bundle the offline feature fixture runtime

status: checked
primary_invariant: The committed offline feature-scoring fixture carries the local runtime from the same question-set CLI source, without a live-checkout fallback, socket access or repository/cache mutation during its actual fit/score/report cycle.
task_types:
  - planning_docs
  - template_workflow
  - read_only_delegation
  - task_worktrees
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"The retained Plan471 candidate diagnostic ran83 consumer cases and observed FeatureScoringTest.test_commands_run_offline_and_leave_the_repository_unchanged fail at fit with exit2, required local process support is unavailable. Existing producer410-413 copies only the two CLI scripts. Do not repeat the unchanged failing probe.","kind":"reproduced_defect"}
  - {"evidence":"HistoryRepository.commit already creates exact nested paths from its files mapping. The existing offline CLI test exercises socket refusal, fit, holdout/duplicate refusal, report and full repository/bytecode tree preservation. Add the same checked-out runtime as an explicit nested mapping entry; reuse that test and its real CLI fixture.","kind":"existing_mechanism"}
  - {"evidence":"Private witness run.py sha256:8c3aae0e958ce4f68c3a6d572958c5710ab251c08ae144a8da0cbf7ae1d087f8 verifies manifest sha256:337682e3285217df153e69b912770ad76337002d43123c31ca3019c9ae16bb05 and all three candidate input blobs before real current/candidate consumer cycles. These bytes are fixture inputs, not operational controls.","kind":"existing_mechanism"}
completion_conditions:
  - The same-source runtime is committed at scripts/project_workflow/process_runtime.py. The unchanged actual offline fixture passes with current CLIs and manifest-bound471 candidates, retaining fit/holdout/duplicate/report results, socket refusal and exact Git/bytecode tree bytes. No live-source fallback or installed repair.
completion_witness_map:
  - {"condition_sha256":"sha256:a6a7c2c96ae41c12a2b2b0774eb8c134d1bf2b147c01353f7c25925318d6bf25","witness":"python3 -I -S -B .agent-artifacts/plan472-fixture-witness/run.py"}
write_scope:
  - tests/validation_tools/feature_scoring.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/plan/active/471-isolate-authority-and-question-history-git-readers.md
  - tests/validation_tools/question_set.py
  - scripts/score-plan-features.py
  - scripts/build-plan-question-set.py
  - scripts/project_workflow/process_runtime.py
  - docs/agent/audits/2026-10-19-process-boundaries.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - references/orchestration.md
focused_validation:
  - python3 -I -S -B .agent-artifacts/plan472-fixture-witness/run.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - feature-scoringのcommitted offline fixtureへ、同じ質問集合CLIのsourceに属するruntimeを正しい相対pathで同梱する。実fit・holdout・reportとsocket拒否、重複拒否、Gitとbytecodeを含む全tree保持を維持し、live checkout fallbackや生成後補修を使わない。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:86b17cbad2a70645ee6e3b60f359dc3ad2d4558d5f101cdaa6dcd9f1c822060a","stage":"focused","witness":"python3 -I -S -B .agent-artifacts/plan472-fixture-witness/run.py"}
checked_summary_ja: offline fixtureへCLIのruntime依存を同梱する。

## Decisions

- Use the approved Maintaining pinned controls for an owner-approved caller audit procedure with parent-owned actual evidence. Preserve original accepted467 pointer/ledger/journal/reviewer registry, all observed/unknown consumption and pin60761972217e4aa8686213d2fa00bef02d474fe6. No new execution ledger, fake receipt or operational control adoption.
- This is a separate fixture-producer preparation unit, not a successor, descope, acceptance transfer or budget reset for471. Keep471 deferred until this unit is checked; then resume its same retained task with all original conditions and focused/full validation intact. The unpublished one-line471 scope amendment was withdrawn because the normative reservation requirement lacks a supported root-plan carrier; fabricate none.
- Add an explicit scripts/project_workflow/process_runtime.py mapping alongside the two existing copied scripts, read relative to QUESTION_SET_SCRIPT.parent so the runtime and the CLI come from the same source. Do not flatten the nested path or add an implicit loader fallback, generic commit side effect, post-install repair, mock echo or weakened existing assertion.
- Keep this root-only test producer root-only; it has no generated project counterpart. No product/runtime/policy/controller code changes. Preserve original live/account-aware fixtures elsewhere and all remaining N/U audit obligations.
- Before acceptance, independently review the exact final patch with the actual native change_reviewer profile, run the focused offline case and unchanged authoritative lint/smoke in the task own locked environment, and exercise the same fixture against the retained unaccepted471 candidate sources using a parent-owned private smoke driver. This does not accept or adopt471.
- Local managed publish and task/branch retirement only. No remote push, PR/Issue effect, merge, account/login/payment/permission/home-config change or other-project update.
- Before product work, restore the exact witness bundle from this authoring task managed retirement artifacts into .agent-artifacts/plan472-fixture-witness/. Verify driver sha256:8c3aae0e958ce4f68c3a6d572958c5710ab251c08ae144a8da0cbf7ae1d087f8, manifest sha256:337682e3285217df153e69b912770ad76337002d43123c31ca3019c9ae16bb05 and their three input blobs. Stop on absence or mismatch. Do not obtain an unbound live source or repair generated output.
- Candidate input SHA-256: score-plan-features.py=254f7b871c9acf7b42a09da494a685a733c2b7fc67ef28bfcc0c548dfa92d33e; build-plan-question-set.py=765f22d164a1587ab9c9f98ef023728420e4aa3c8a95ec9cb1f5eb8cd558c9eb; process_runtime.py=0d899d5a14887606d70cfa4241d4bcb894d53f8ed9489c294ec7799e87557db1. The manifest binds exact nested paths and sizes.
- Bind both completion and acceptance to the declared private focused command. It imports the actual task fixture producer, runs its unchanged semantic case first with current tools, then with the bound471 source bundle. Only fixture input globals differ; no result or process behavior is mocked. This replaces the insufficient current-standalone witness, not the authoritative validation suite.

## Tasks

- [x] Add the exact nested same-source runtime to the existing committed offline tool fixture and document the bounded fixture prerequisite in CHANGELOG.md; preserve all original semantic, offline, duplicate and tree-digest assertions.
- [x] Exercise the actual existing fixture CLI cycle both with current source and retained471 candidate source in private fixtures; get independent exact-patch native source review and run declared focused/full validation unchanged.
- [x] Commit the accepted fixture preparation after clearance and focused/full validation. Keep the unchanged completion/archive/local managed publication required by Decisions; resume the same preserved471 task only after this prerequisite is checked, without dropping acceptance or resetting history.

## Validation Notes

- Actual83-case Plan471 diagnostic exited1: obsolete patched-monotonic subcase and missing fixture dependency. The former was corrected within471 existing scope without removing its seven real stream/exit/FD cases; this unit addresses only the separate copied-tool producer. Formal471 validation has not passed or been waived.
- The earlier scope-amendment authoring target passed own lint and smoke (artifact71), but native review identified the reservation publication gate. That one-path amendment was never committed or published and was removed; those results are not this plan product validation.
- Native source assessment confirmed the producer gap and nested-path requirement. Runtime/native transcripts report exact configured model and read-only mode, not provider-resolved model or blanket OS conformance. Source reviews are advisory, never ledger receipts.
- Original early Copier alignment success followed by tests/copier-update.sh --require-copier failure remains unresolved. Bounded topology/corrupt-marker diagnosis, all other Git/worktree/writer and child/startup/test/optional-CLI paths, and final pinned closure remain required.
- Native authoring reviewers raised Medium because the former mapped public test did not exercise the new runtime dependency. This unpublished revision replaces that insufficient witness with the exact digest-bound two-source actual-consumer driver and explicit invocation/outcomes. Keep both reviews and final exact-target re-review required.
- Authoring full lint then failed at the tracked-source clone fixture because new472 was not staged although the copied live index named it. Diagnosis_required was recorded, two fresh native reviewers independently confirmed one input-coherence cause, and normal exact-three-file staging plus the unchanged real positive/negative fixture test passed. Original execution467 records/pin remain unchanged; no product repair plan or synthetic ledger exists. This bounded preparation result is not full validation; the failed full capture remains beside the next exact-target results.
- The actual mapped private command passed both current-source and digest-bound unaccepted471 CLI stages with the unchanged semantic fixture. Evidence: .agent-artifacts/offline-feature-fixture-472/focused-actual-cli-witness.json and its stdout/stderr captures; no fallback, mocked result, socket permission or generated-output repair.
- Final exact-two-file source review: native root01a157bc-fe59-71a1-af44-125dacc1f5a2, change_reviewer child01a157bd-9738-7d33-865a-ce1cd4bfb2f3. Actual native transcript reports gpt-5.6-sol/high, read-only/never, fork none, no model/effort override; actual source requests and unchanged account/provider/endpoint metadata were checked. No source findings. This is advisory source review, not provider-resolved execution identity, OS isolation proof or a formal ledger receipt.
- Own locked-environment authoritative command uv run --locked scripts/lint-project-workflow.sh && uv run --locked tests/smoke.sh completed as bg_14, capture artifact138. Observed workflow package lint passed,598 validation-tool tests OK and smoke test passed. The first suite necessarily succeeded before the && successor; no separately rendered numeric process status is invented. Exact retained capture SHA-256: e81eb1a9dba16d300e8ab04e0beccbf4e7f18d4dde25aece5e5398e9167238a5.
- The otherwise successful smoke emitted two generated lint-plan-docs.py print-context BrokenPipe tracebacks. Retain these as unresolved test-producer findings for the whole caller audit; this fixture-only acceptance does not suppress them or close the historical Copier update failure.
- Parent accepted only this fixture-producer unit under the published pinned-maintenance procedure and committed the two scoped product files as1a08f2b with normal Git hooks. Completion/archive/local publication use the unchanged supported commands and their actual custody records; a checked plan is not controller adoption.
- The task checklist's final item records product commitment and preserves the subsequent required lifecycle instructions; it does not claim a future publication or task removal already happened. All original requirements, sole acceptance, completion digests, witness command, product scope and authoritative suites remain unchanged.
- A separate preliminary471 native review found missing authority alignment enforcement. A faithful private checker control passed, and adding a comment only to its private template authority counterpart still passed; the missing static predicate is confirmed. The alleged duplicate inventory entries were independently rejected: parent-authority.py CLI and parent_authority.py module are distinct legitimate paths. Keep471 unaccepted pending a separately admitted preparation, not a scope expansion or witness relabeling.
