# Request existing refresh for PR head changes and reopening

status: in_progress
primary_invariant: Only supplied synchronize/reopened events with consistent enrolled repository/PR routing may append existing advisory refresh hints; event metadata cannot replace observations or grant authority, and ignored, invalid and replayed inputs preserve retained state/history.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual root/generated-layout CLI baseline ignored synchronize/reopened as unsupported_event and retained bytes/inode. request_event_refresh:519-627 already checks the exact routing projection; request_refresh:503-516 records existing hints with replay nonreplacement.","kind":"existing_mechanism"}
  - {"evidence":"Existing collect:815-885 acquires and rechecks head/base; main:924-934 serves only captured pending hints after coherent collection. reconcile:333-358 preserves prior decisions and creates new versions for changed target, so supplied PR hints need no new collector or schema.","kind":"existing_mechanism"}
  - {"evidence":"_installed_refresh_case:1264-1415 is invoked by actual fresh-copy and three Copier-update lanes, including preserved schema1 and absent-state initialization. Extend this existing helper for head-change and closed/reopen behavior without new shell callers or inventory.","kind":"existing_mechanism"}
completion_conditions:
  - The existing command recognizes pull_request synchronize/reopened using explicit enrollment, caller ID and consistent repository/PR/head/base identities and known links. It requires no review/comment or author and does not trust payload head, lifecycle, draft or sender metadata; old review-author filters remain unchanged.
  - Supported hints preserve observations and history until separate coherent collect. Same-ID replay preserves pending/served state without replacement, ignores do not migrate, and malformed projections refuse. Collection binds hints only to the saved observation, invalidates changed-target decisions and keeps closed PRs inactive.
  - Root, actual fresh and updated installed CLIs provide equivalent PR-event filtering, replay, refusal and request-to-collection behavior while retaining project code/policy/history/validation. No notification payload triggers acquisition, execution, deployment, inference or external writes.
completion_witness_map:
  - {"condition_sha256":"sha256:0a38c3dc940b442f8be9887d63145b83d801f9f798741ee902b597f050d73814","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:16d4c6febb5e63238feb4930ca9ec9f6fd8a19d913574605fb9cdad1d2557b19","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:471e08385ead9c5582bd675cc1dc444cb38466a57238b54ce34c43523a1d1fc9","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - tests/validation_tools/pr_review_intake.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - scripts/pr-review-intake.py
  - template/.project-agent-workflow/scripts/pr-review-intake.py
  - tests/test-validation-tools.py
  - tests/smoke.sh
  - tests/copier-update.sh
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/481-filter-review-events-into-retained-refresh-requests.md
required_specs:
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and actual fresh/updated CLIs accept enrolled pull_request synchronize/reopened hints without review-author data, preserve existing review filters, routing refusals, replay/history and advisory boundaries, and serve hints only through coherent collect while keeping event-asserted heads inert and closed PRs inactive.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:c156b60dd0771b948c7a92467602353440eb479a4aa20baeb995ad4c64155d65","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Publish checked authoring before implementation; admit one serial parent-direct execution inheriting accepted481 and the original canonical reviewer registry, without reopening any stopped source.
  - Unestablished deployment, comparison, authentication, data-use and fee conditions block those operations only, never supply new local or external authority.
checked_summary_ja: PRのhead更新と再オープン通知を既存の再取得要求へ渡す

## Decisions

- The existing local command filters supplied pull_request synchronize/reopened JSON for an enrolled PR and records the existing caller-ID refresh hint without acquiring data or granting authority.
- eligible_pull_request_event means the fixed output reason value for an eligible supplied pull_request synchronize/reopened hint, not an authenticated event or an acquisition result.
- Reuse existing state schema, lock, parser, refresh operation, bounded envelope and atomic replacement. Add no workflow, scheduler, transport, queue, ledger, controller, configuration or permission registry.
- Require existing enrolled state and caller request ID. Validate the complete repository-ID/name and global-PR-ID/repository-local-number relationship plus head/base repository projection and known URLs before ignoring foreign targets or unsupported recognized-family actions. Preserve legitimate foreign number reuse.
- For pull_request require no comment/review, opener, sender or author data. These fields and payload head, state, merged and draft remain inert. Never filter head hints using self/bot identity or compare event SHA with retained head. Existing three review families retain their source-author self-first and explicit-bot selection.
- Accept supported advisory hints while retained PR state is closed or merged, so reopened/out-of-order notifications can request fresh acquisition. Only separately authorized coherent collect determines actual current state; inactive PR classifications still refuse. Do not introduce draft policy or an authenticated delivery claim.
- Retain caller-occurrence ID semantics: same ID replays original pending/served state without replacement or reopening; new occurrences require new IDs. Do not derive IDs from head/body/timestamps or promise cross-delivery content deduplication.
- Only existing coherent collect serves hints; supplied events and reconcile do not. Event head is not a required acquired version. A saved changed target yields a fresh decision version while original decisions remain historical; a closed result stays inactive. Failed acquisition preserves every pending hint.
- Extend existing complete identity regressions and installed-consumer helper. Prove true root/generated commands, fresh copy and all supported update lanes, rather than copy equality or source-text tests. Keep ordinary schema1 and old review-event behavior.
- Use serial parent-direct in the exact managed worktree under adopted necessity-1 and canonical retained history/registry. Orca scope coordinators have tracked write_scope=[]; parent owns authoring, code, review admission, actual validation, acceptance, commits, archive and managed local publication.
- Complete locally only. Preserve source478 refusal, candidate, High/Medium and unknown history; do not replay or replace its denied operation, alter adoption, call comparison models, modify credentials/payments, push, publish PR/Issue or release.

## Tasks

- [ ] Extend mirrored existing supplied-event filtering for synchronize/reopened with unchanged routing, state and review-author boundaries.
- [ ] Extend consumer-visible identity, replay, changed-target and closed/reopen regressions plus the existing actual-installed consumer exercise without weakening checks.
- [ ] After actual CLI smoke proof, mirror the specification and update the changelog while retaining all operational integration requirements.
- [ ] Obtain genuine exact-target independent clearance and every declared focused/full witness in the task-owned locked environment, then accept only the reviewed product commit.
- [ ] Complete/archive and managed-publish the exact task with source stops and unfinished requirements retained.

## Validation Notes

- The current owner explicitly authorized the proposed Issue-first policy, reducing remaining functionality/unknowns and Orca-supervised parallel work when independent. No broader effect or policy revision is inferred.
- Two Orca read-only scope coordinators independently researched PR-event integration and actual Plan481 timing metadata. Parent verified all22 observation source bindings, eight timestamp differences and their disjoint union; no productivity or billing claim follows.
- The existing root/generated-layout CLI baseline ignored both proposed actions as unsupported without state replacement. This is feasibility evidence, not product validation or actual installed-update proof.
- Tier1 preserves the same untrusted-data/advisory boundary, state schema, validation and external authority. Live notification delivery, automatic acquisition and all remaining Issue23 operational acceptance stay required.
- Authoring-only validation passed both unchanged mandatory commands in this exact checkout through uv run --locked: lint-project-workflow.sh exited0 and tests/smoke.sh exited0. The checked plan and index were staged together before either command; the previously confirmed missing-untracked-plan fixture failure did not recur in this authoring run. This single observation establishes no causal efficiency improvement.
- External authoring-01.json binds input sha256:108a04516cf7fa16ebfb29da6b347608031d52cdca491452852e9f006dbcb39f and actual command statuses/output digests. Per-command endpoint observations remain in the parent capture output. The new authoring original was created owned0600; no unsuitable historical original was copied or chmodded into eligibility.
- Scope candidates were reviewed against accepted481 registrations and the existing installed-consumer helper. No new command file, wrapper, inventory or shell caller is required; static correspondence remains advisory until actual updated-consumer validation. No source product implementation, product review or product validation ran before plan publication.
