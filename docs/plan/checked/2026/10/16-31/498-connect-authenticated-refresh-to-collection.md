# Connect explicitly authorized authenticated refresh receipt to coherent original collection

status: checked
primary_invariant: Opt-in authenticated receipt triggers only the existing explicitly authorized same-enrollment coherent read; pending hints survive acquisition failure, no ignored/served notification triggers a read, and no write or deployment authority is created.
task_types:
  - template_workflow
  - planning_docs
  - security
  - external_services
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Existing actual receive-event-refresh CLI refused --collect-pending with exit1 and empty stdout before state or network effects. Private before evidence cb91ebf52008256dbd3abbd11883a64453b6550fb9110cb86588237213fcff64.","kind":"reproduced_defect"}
  - {"evidence":"Existing authenticated_event removes signing-key inheritance; request_event_refresh validates enrollment/allowed source and reuses retained pending IDs. Existing collect/reconcile/_mark_collected_requests already performs scoped coherent GitHub GET and serving under one exclusive lock. Reuse those mechanisms without a second state store or network client.","kind":"existing_mechanism"}
  - {"evidence":"Actual existing signed receipt of an owned inert notification left one pending request, then separately authorized real coherent GitHub collection against already-merged PR26 served it. Both CLI exits0; no remote write, model call, actual delivery or operational enrollment. Private observed transition9f092b1992fb54f1bd9b5807b987961105524fc0ea5be23abd77d4be4f0429de.","kind":"existing_mechanism"}
completion_conditions:
  - An eligible pending authenticated request with explicit opt-in and exact provider/task read authorization performs one coherent same-enrollment retrieval under the existing lock and serves captured pending IDs. Invalid signatures, ignored/foreign/self/disallowed notifications and served replays trigger no retrieval.
  - Persist a new pending hint before collection. Failed/refused acquisition keeps that hint, prior observations and decisions, never a served acknowledgment. Pending replay may recover; notifications serialized behind acquisition stay pending. Provider children never inherit the signing key, and retained enrollment/bot scope never expands.
  - The actual root/fresh/supported updated CLI consumers expose the opt-in behavior and failure/privacy boundaries while receive-only and existing collection/reporting behavior, policy authority, unchanged limits and project-owned files remain preserved.
completion_witness_map:
  - {"condition_sha256":"sha256:e2071aed7d95ca81c1285869925e1fcef56c9a734065644a7db87620eeb1afe8","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:af180eb79d85a47ac2c443553cc10f5b1da6947c8e451d869e2ae65428f15cf7","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:195b4e08d38182a871a903d909ccb6a9555ad3336796a61e6161b129eb263c22","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - tests/validation_tools/pr_review_intake.py
  - tests/copier-update.sh
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
  - scripts/create-root-plan.py
  - scripts/pr-review-intake.py
  - scripts/check-external-service-policy.py
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/496-observe-explicit-execution-journal-events.md
required_specs:
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and installed receive optionally retrieve originals only for an eligible pending authenticated hint and an explicitly authorized read. Keep hints and old observations on failure; do not retrieve ignored/served hints. Preserve enrollment, bots, locks, privacy, defaults, validation and project-owned files. Grant no deployment or write authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:dc816f02021023aefd1f39f11bfe0b92e2d332a44cd999b917476699283643b6","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Accepted496 product48460e30e62ac52d238448044538f9c0bff4e363 is locally published with lifecycle tip5d115230f7eaeb88ed1ef465254f2d7eee51357c; its exact task branch/checkout are absent. Issue31/17 bounded evidence is read back while broad requirements remain open. Authoring must itself be validated/published before product implementation.
  - The current owner instruction authorizes the three proposed workstreams, not unconfigured external deployment or remote effects. Read-only connector acceptance does not complete Issue23 automation.
checked_summary_ja: 認証済みの再取得要求を既存の原本取得へ接続する

## Decisions

- Tier1, one opt-in same-enrollment acquisition invariant and one acceptance item. Serial parent-direct necessity-1; canonical reviewer registry and all old failures/unresolved findings/unknown consumption remain preserved.
- Extend only existing authenticated receive with --collect-pending. Require explicit provider/task read authorization; reuse retained enrollment and allowed bots, the existing state lock, collector/reconcile and pending-ID serving.
- Before attempted collection durably retain any newly pending request. On acquisition failure retain the old observation/decisions and pending hint. Retrieve only when this eligible authenticated request is pending; ignored notifications or a served replay never drain unrelated pending work.
- Keep receive-only/default output unchanged. No listener, Actions sender, App setup, key creation, operational enrollment, repair generation, branch push/reply/merge or authority expansion is introduced.
- Exercise real CLI normal/failure/privacy/serialization/replay boundaries, mirror module/specification and use actual fresh/all supported update consumers; retain original mandatory full suites and exact-target independent final review.

## Tasks

- [x] Connect explicit authenticated pending refresh receipt to the existing coherent collection under the same lock and authorization.
- [x] Add meaningful actual CLI eligible/ignored/served replay/failure/recovery/concurrency/privacy regressions and installed consumer cases; preserve current behavior.
- [x] Exercise changed actual CLI paths, mirror module/documentation and update changelog.
- [x] Obtain exact-target independent clearing review and every declared focused/full witness before scoped commit and canonical acceptance.
- [x] Complete/archive, normally publish/retire the exact task, update only proven Issue evidence and continue the remaining authorized work.

## Validation Notes

- Owner instruction: 提案の3件の作業を進めよ。 Original scope is retained in three-proposed-workstreams-20261026/owner-scope-01.json.
- The before-only optional-connector observation and unnumbered decision audit are outside plan lifecycle records. No provider, operational enrollment, listener or product write was performed for this draft.
- Actual target repository/PR/bots, write scope, mandatory CI, App configuration, host/operator/private storage and external-effect authorizations remain owner decisions before operation. Keep every broader Issue23 condition unmet.
- Unnumbered method audit5114f34a1b088a13bd1b52e747eebdcdc9f89c4712a76a58e82ea240bcc75503 fixes reuse of the existing report, lock, pending custody, same-enrollment collector and actual installed/concurrency harnesses. No listener or second queue is needed.
- Checked authoring inpute671d61efecae0362d423bb20f8df677c8bc96844bad3111fe898a5c64b5789a rendered the actual locked allocator identifier498; a parent assumption of preview497 failed after the successful render, with no second render or renumbering.
- The exact provisional plan/input/index remained unchanged through original authoring lint and smoke, both exit0. Capture d0cd7b05e75efc1a85a2148af8b7e2b555a6181d85438e879524a23781273810 retains complete outputs f1c66cccd6ddd4c96c72fdf972a3432963f48fce5cb9e1989c1bd51c83d06b8b and 38db671e791aac5f762ec7125e763f96a96dd3c981da0fc4cf5dfc8b555fb552. These are authoring prerequisites only; actual plan commit/publication/retirement and a separate product execution must precede product changes.
- Authoring60757a6d68f0826347904c46013a7cb735fb290e was normally published to exact local dev; its direct-task checkout/branch are absent. This separate product execution retains accepted496 ancestry, the adopted necessity-1 policy, canonical reviewer registry and unknown historical consumption.
- Four actual CLI consumer methods passed across both layouts: eligible/served/ignored filtering, authorization and acquisition failures, pending replay recovery, enrolled bots, key non-inheritance, durable checkpoint and a later signed notification contending on the actual flock. Receive-only recorded/replayed/ignored stdout and state digests exactly match the before capture.
- Actual changed CLI smoke used an owned inert signed notification and real coherent GET against previously selected already-merged PR26, in private disposable state only. The new request was served; the closed PR stayed inactive; served replay preserved bytes/inode and the original probe state remained unchanged. This is not authentic GitHub delivery, operational enrollment, repair or publication.
- All six selected early diagnostics passed, including the actual fresh/supported Copier consumers. The existing tests/copier-update.sh loop is intentionally unchanged: its imported _installed_refresh_case now exercises the new acquisition/failure/replay boundaries, without redundant shell edits or copied-source equality tests.
- One fresh exact-target native review returned none and was admitted through the canonical registry for targetbe1b7b4aafeb3ab7a561b0bb7cbaf07241cb6f3dc15fb69d454b3b1cb6ec2564. The local digest-transcription, omitted request-evidence and unsupported next-action requests were refused before provider dispatch or reservation; their original records remain outside plan lifecycle files. No review, consumption or history was reset.
- The changed changelog lines have no advisory Japanese-prose findings; fourteen unrelated historical findings were left untouched. Both original focused commands passed on the exact cleared target: validation-tools669 tests and actual fresh/all seven supported Copier update lanes. Capture23733397257c287a13ef17d62740fa7bce08ac65ce3255d348062c1fd17788ef preserves the complete outputs and was canonically admitted.
- The reviewed lesson use-existing-canonical-parent-interfaces was prepared only through template-feedback.py draft under agent_select_local. It describes observed parent-side request/result assumptions, keeps template revision and attribution unknown, and adds no tracked feedback record, duplicate rule, controller change or product authority.
- Original authoritative lint and smoke both passed in this task's own locked environment, with validation-tools669 and lifecycle85 tests. Capture1f812e79bb812c811071e2e713862b224acfbfa74056c9c2ce75eb10842e30c4 and parent coverage0529304a63e84b4b4ebf6a8dc906d633f5b71b9f5a3a7903602e4df32aefcb94 bind the exact cleared target, commands, complete output digests, completion conditions and acceptance.
- Productd820afd9027b94a8ec51687a0869ba2dccc96ebe contains only the reviewed six product paths and is canonically accepted. No product correction was needed; the one independent source review returned none. Parent preparation errors remain recorded separately rather than reset or described as product success.
- Task markers above are unpublished lifecycle-transaction bookkeeping, not observations of future completion/archive, local publication, exact checkout/branch retirement or public Issue synchronization. Observe those effects through the original gates and managed publisher before reporting success. No remote code push, product-link change, operational deployment, whole-Issue completion or comparative effect is claimed.
