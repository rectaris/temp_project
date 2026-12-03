# Record owner quotations at reconstructed-plan implementation start

status: checked
primary_invariant: An exact owner quotation may be adopted only at the first committed implementation-start promotion, and remains protected through an exact deferred snapshot and canonical activation without changing any other protected plan field or validation authority.
task_types:
  - planning_docs
  - template_workflow
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Plan 405 lint exited 1; the bounded read-only scripts/restructure-plan.py --verify reproduction reports the same protected standing_continuation_authorization field mismatch. Independent diagnosis and classification receipts confirm one repairable lifecycle representation invariant.","kind":"reproduced_defect"}
  - {"evidence":"The existing append-only rebind baseline verifies chain leaves and exact replacements; reservation records already verify authorizing commit ancestry and plan blobs, and activation records preserve protected fields from an exact deferred baseline.","kind":"existing_mechanism"}
completion_conditions:
  - The canonical record admits only an exact owner quotation at a reconstructed successor first committed backlog-to-in_progress promotion, rejects later or forged changes and chain forks, and preserves every other protected field and validation projection.
  - The exact committed deferred plan 405 snapshot is the recorded chain leaf and the real repository verifier accepts it without changing historical contract or baseline-prefix bytes.
  - Root and generated verifier and plan policy remain aligned, with ordinary rebind and activation still unable to add, replace or remove a standing quotation.
completion_witness_map:
  - {"condition_sha256":"sha256:1039ef89eecd09bfd81de0c43ea4615c53d0ac5ad726490dacc83cd20a42c030","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:22bcb08b959034150f6d76d44294c6bfb49f811307bee531c7c1938f347bed81","witness":"python3 scripts/restructure-plan.py --verify"}
  - {"condition_sha256":"sha256:259e199bbb89722d1be0f244a9f88e2cdfca749d261fa8ec01316d3d855e13a0","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/restructure-plan.py
  - template/.project-agent-workflow/scripts/restructure-plan.py
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - tests/test-plan-restructure.py
  - docs/plan/replanned/baselines/live-successor-rebinds-v1.json
preservation_scope:
  - none
context_files:
  - docs/plan/active/405-seed-disabled-opencode-go-backend-configuration.md
  - docs/plan/replanned/contracts/397-target-read-only-capability-backends.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_CONTEXT_COMPRESSION.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
focused_validation:
  - python3 tests/test-plan-restructure.py
  - python3 scripts/restructure-plan.py --verify
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Only the exact first-promotion owner quotation and its unchanged committed deferred snapshot are admitted by the new append-only record; late, changed, removed, forged or forked authority and every protected-projection drift remain refused.
  - Plan 405 and all historical reconstructed plans verify with the old contract and baseline-prefix bytes unchanged, and root/generated policy and tooling retain the same protected-field and validation authority boundaries.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:82080affecbc07c26c6425dcda284e27d50df921283064b37e9e52fad048c455","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:9eef00cc7044135a8efa608bc440755f80db5e974f25c1dc842d3e343482ad8c","stage":"focused","witness":"python3 scripts/restructure-plan.py --verify"}
checked_summary_ja: 計画405の昇格時の承認原文を履歴に記録し、保護項目を変えずに延期と再開を検証する。

## Decisions

- Implement parent-direct because exact historical-authority verification is inseparable high-judgment work; do not use a writable worker or alter plan405 product paths.
- Append a standing_authorization_adoption record binding the prior chain leaf, real parent backlog blob, first promoted active blob and commit, exact owner quotation and later committed deferred snapshot; never rewrite historical baseline records.
- Permit only absent-to-present quotation adoption at the first committed implementation-start promotion. Keep standing_continuation_authorization in REBIND_PROTECTED_FIELDS and refuse any ordinary rebind or activation change to it.
- Require the later committed deferred snapshot to retain the promotion protected projection and quotation exactly; allow only status, a nonblank repair prerequisite and append-only Validation Notes to differ. Do not generally admit new deferred lifecycle transitions.
- After this separate repair is checked, resume plan405 through the existing canonical activation operation, revalidate all unchanged source conditions and initialize a fresh ledger; never reopen plan-405-20260930.

## Tasks

- [x] Before product writes, publish this authored plan with source405 deferred, verify the confirmed independent repair classification and preserve the stopped ledger and dirty source product patch; prepare parent-direct execution evidence and the review-route check.
- [x] Implement the canonical append-only owner-quotation record and strict commit/blob/chain/projection verification, mirror the verifier and policy, and add consumer-visible provenance and refusal regression cases.
- [x] Append only the plan405 record using its exact first-promotion and published deferred-snapshot commits, then smoke the real recorder and verifier and record exact-target adversarial preflight.
- [x] Obtain a fresh independent exact-target read-only review; resolve bounded findings, run focused validation, then the unchanged authoritative lint and smoke suites once.
- [x] Archive and publish this repair without pushing; keep source405 deferred until checked repair and later canonical activation.

## Validation Notes

- Created for the independently confirmed plan405 authoritative failure, not to reset a review budget. Failure diagnosis and separate classification are bound to run plan-405-20260930, exit1, source abe65d21adcf073cde5c5aea6a7fd87dcb6ec688 and invariant sha256:abe8ce7fc85606d29dac521debd997d3ee19a9f5f651e160215d723dac6ce449.
- The source plan original owner quotation remains exact; its product acceptance and declared validation commands/witnesses are unchanged. The dirty source patch remains isolated in its own task-bound worktree. No standalone owner continuation quotation is inferred for this repair.
- The owner explicitly selected 「392を実行して405を再開」 in this conversation after the independent diagnosis and repair classification. Fresh stop-bound decisions then authorized 「392の修正・再レビューを続行」, 「392の終端修正・レビューを続行」 and 「392の最後の修正・4回目のレビューを承認」; no late standing field was added to this plan.
- Independent formal reviews in epochs 0, 1 and 2 reported Medium/Low, Medium/Low and Medium respectively. Every eligible stop and fresh authorization used the existing continuation registry; all three stopped ledgers remain unchanged. Epoch3 used the remaining fourth review only. Reviewer codex-session-0fbb4a0dacaecbfa returned REVIEW-VERDICT: none for exact target sha256:222dcba7cef2569a76b38e9e2607565fe59ac3e5477c83bc92b9bb0889bbb423.
- The real recorder appended only the plan405 record binding promotion abe65d21adcf073cde5c5aea6a7fd87dcb6ec688 and exact deferred/source commit 368b86a5d6972a9fb756a83e249c13bb830a1f0a. Historical contracts, old baseline record bytes, source405 requirements and the preserved nine-path product patch were not changed.
- Adversarial preflight passed 23 targeted cases, the real repository verifier and root/generated alignment. The focused suite passed python3 tests/test-plan-restructure.py (240 tests), python3 scripts/restructure-plan.py --verify and python3 scripts/check-copier-template.py. In this worktree's uv run --locked environment, unchanged scripts/lint-project-workflow.sh and tests/smoke.sh both exited0 on their single formal authoritative run.
- Parent completion and archive gates passed before any plan-byte or HEAD mutation. The exact reviewed six-path product was committed as e666736; this closure adds only lifecycle evidence. External evidence is retained under /home/rectaris/.local/state/project-agent-workflow/plan-392-20260930 and its epoch1, epoch2 and epoch3 directories. Raw helper logs remain local; the parent owns implementation, validation acceptance and publication.
- A local template-feedback draft records the missing first-promotion representation with unknown template revision and unresolved attribution explicit. No tracked feedback record, source405 activation or remote push is part of this repair.
