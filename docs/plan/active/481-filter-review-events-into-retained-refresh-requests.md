# Filter supplied review events into existing advisory refresh requests

status: in_progress
primary_invariant: Only eligible supplied review events for the explicit enrolled PR may append an existing advisory refresh hint; ignored, malformed and duplicate inputs preserve retained state and history without granting acquisition, execution or external-effect authority.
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
  - {"evidence":"pr_review_intake.py:503-516 retains caller refresh IDs with replay nonreplacement. :777-835 already serializes validated state/report and atomic replacement under one lock. Add filtering before that existing operation, without a new schema or collector.","kind":"existing_mechanism"}
  - {"evidence":"Issue23 requires three review event families, PR-only handling, self-loop prevention and explicit bot selection. Existing normalized state stores repository/PR identity, self_login and allowed_bots; missing live deployment settings do not prevent local event-data filtering.","kind":"existing_mechanism"}
  - {"evidence":"tests/validation_tools/pr_review_intake.py:1004-1079 supplies _installed_refresh_case, already invoked by tests/smoke.sh and actual Copier update lanes. Extending its exercise branch covers the new installed command without another shell or inventory convention.","kind":"existing_mechanism"}
completion_conditions:
  - An explicit request-event-refresh command recognizes issue_comment created/edited, pull_request_review submitted/edited/dismissed and pull_request_review_comment created/edited using existing enrolled repository/PR and source-author configuration; event data never authenticates delivery or grants action authority.
  - Eligible supplied events use caller request IDs through existing request_refresh. Same-ID replay does not rewrite or reopen state; distinct occurrences/edits need fresh IDs. Ignored events do not opt into schema2, while malformed or contradictory input refuses without replacement. Existing coherent collect alone serves hints.
  - Root, actual fresh and actual updated installed CLIs provide equivalent filtering, pending/replay behavior and refusals while preserving source history, ordinary schema1 behavior, served requests and project-owned files. Reports remain advisory and no gh/model/remote operation is invoked by the new command.
completion_witness_map:
  - {"condition_sha256":"sha256:4c6d9819c05181856a4076640e36a7b96effda91f9619bb2105b4ff15385d3ab","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f33a2519bbb5c37659fd5de6bd9b8d9c4dade86ff2dd7a89fc5fc1caac02a97f","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:311235f71506c833c4bac4c8344fe69735aabbf5af36edc36dd2d834fad34f51","witness":"tests/copier-update.sh --require-copier"}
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
  - docs/plan/checked/2026/10/16-31/480-retain-pr-refresh-requests-through-advisory-collection.md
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
  - Root and actual fresh/updated CLIs filter three supplied review-event families for an enrolled PR using retained identity/self/bot rules, exclude ordinary Issues and ineligible inputs, preserve history and caller-ID replay/edit semantics through existing refresh state, refuse malformed input without replacement, and grant no acquisition, execution, deployment or external-write authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:d8ee7d46cfcf4b8c03f39db3a2021a86a53385c660365fd50961674b64468b78","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Publish checked authoring before implementation; admit one serial parent-direct run under adopted necessity-1 with actual canonical prior history and reviewer registry.
  - Missing live deployment and comparison rights block those external operations only, not this local event-data feature.
checked_summary_ja: PRレビュー通知を選別し、既存の再取得要求へ渡す

## Decisions

- Use the existing state schema, lock, parser, refresh operation and atomic replacement. Add no workflow, scheduler, transport queue, ledger, controller or permission registry.
- request-event-refresh means the explicit local operation that filters one supplied review event and records an existing advisory refresh hint for its enrolled PR. Require --state, --repository, --pr, --event-type, --event and --request-id; no event field supplies configuration or authority.
- Validate the explicit target against existing enrollment before filtering. Recognize the three review-input event families and their declared actions. Well-formed unsupported events, ordinary Issues, foreign targets and excluded authors return ignored without replacement. Malformed required fields, contradictory IDs/URLs, unsafe IDs, duplicate JSON keys and bounded-input failures refuse with fixed diagnostics.
- Bind repository ID/name and PR number; PR-review families also bind PR ID and same-repository head/base IDs. issue_comment binds its PR API marker instead of comparing Issue ID with PR ID. Never follow supplied URLs, compare stale event SHA against retained head for eligibility, or treat event data as latest observations.
- Select comment.user or review.user, never sender, against retained self_login/allowed_bots. Exclude self case-insensitively first; bots are type Bot or a bot-suffix login and require existing explicit membership. Missing authors and nonhuman/nonbot types are excluded; malformed non-null author metadata refuses. Empty body or dismissal may still request fresh acquisition.
- A caller-supplied refresh request identifier denotes one intended notification occurrence, not an authenticated event or source revision. Keep accepted caller request ID semantics: same ID preserves pending/served status without rewriting, while a genuinely new occurrence or edit needs a fresh ID. Do not derive occurrence identity from body hash/timestamps or claim cross-delivery deduplication. Different IDs may be served together by one coherent collect.
- Return a bounded command-specific disposition/reason plus the unchanged existing report and advisory flags. Ignore never migrates state; eligible explicit ingestion may opt schema1 into existing schema2. Old command outputs and ordinary schema1 behavior stay unchanged.
- Render complete output before replacement. Pre-replacement failure preserves bytes; post-replacement or output failure means unconfirmed until actual-state report, not rollback or success. Preserve all history and use existing request bounds without pruning.
- Do not add pull_request synchronize events: spontaneous head-trigger acquisition remains required later. This slice does not claim authentic notification delivery, scheduling, publication freshness, remote single-writer or latest-CI completion.
- Parent-direct implementation is required for protected implementation/specification/test paths. Orca scope coordinators have no tracked write authority; outer parent owns checked authoring, edits, independent-review admission, validation, acceptance, commits, archival and publication.
- Completion goal is managed local publication only. Preserve Plan478 original stopped operation/candidate/findings/history/unknown effects; this task supplies no resumption, refusal bypass, model comparison send, external write, credential/payment change or operational adoption.

## Tasks

- [ ] Implement bounded supplied-event filtering and source-author eligibility through the existing refresh/state path in both module layouts.
- [ ] Extend behavioral regressions and the existing actual-installed consumer exercise for supported, ignored, malformed, replay and edited occurrences without weakening checks.
- [ ] Mirror the specification and update the changelog after actual CLI smoke proof.
- [ ] Obtain independent exact-target clearance, run every focused/full command in the task-owned locked environment and accept only the reviewed in-scope product commit.
- [ ] Complete/archive and publish through the supported task manager, preserving retained stops and all unfinished Issue requirements.

## Validation Notes

- Owner authorized the proposed Issue-first development policy and Orca-supervised execution in the current conversation. This selects necessary local implementation methods without widening external effects.
- Parallel Orca read-only scope assessments established the next Issue23 slice and the still-unproven Issue14/15 live comparison prerequisites. No helper edit, test or product acceptance is inferred.
- Tier1 is selected because the existing untrusted-data/advisory write boundary, schema, validation authority and external-effect authority are unchanged. The single acceptance item stays indivisible.
