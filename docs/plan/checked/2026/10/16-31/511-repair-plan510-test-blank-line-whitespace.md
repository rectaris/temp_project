# Repair the independently diagnosed blank-line whitespace in the retained plan510 topic

status: checked
primary_invariant: Only the three diagnosed whitespace-only test lines and the required source-prerequisite lifecycle fields may change; all feature bytes, source requirements, validation, ownership and external/adoption boundaries stay unchanged, and stopped source284 never reopens.
task_types:
  - template_workflow
  - planning_docs
  - task_worktrees
review_class: A
human_design_required: no
human_approval_status: approved
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Original mandatory284 lint exit1 identifies tests/validation_tools/worktrees.py lines2368/2505/2542 as eight-space-only blank lines. Fresh actual independent diagnosis158 confirms one native text-hygiene invariant, exact operation35d3babe and unchanged741bdab target. Parent classification290 is repair_required, not permission for same-run cleanup.","kind":"reproduced_defect"}
  - {"evidence":"Normal task commit cb1c5a4a8cf8ed26691574f721653beb57438304 retains exactly failed741bdab without code correction or acceptance. It is on the private plan510 task branch, while dev remains59413d5. Repair starts in a distinct managed checkout from that retained topic after published lifecycle metadata; only that topic is its ordinary publication source.","kind":"existing_mechanism"}
  - {"evidence":"Existing check-text-hygiene.py checks tracked index and working text through pinned native Git whitespace semantics. Its standalone focused command detects the confirmed invariant; unchanged lint/smoke stay authoritative. Parent exact-diff admission and independent review reject non-whitespace, mode or outside-scope changes.","kind":"existing_mechanism"}
  - {"evidence":"Verified immutable7501 snapshot8afef516 already manages normal custody. load_bound_record checks stored identity at start_commit plus selector path, not later lifecycle byte equality. Existing Independent Repair Prerequisite admits the bounded source status/reason/predecessor/index transition, then fresh source resumption only after a uniquely checked separate repair.","kind":"existing_mechanism"}
completion_conditions:
  - The existing pinned native whitespace checker passes on all tracked staged and working text in the retained repair topic, including the three diagnosed blank lines in the new plan510 tests.
completion_witness_map:
  - {"condition_sha256":"sha256:132defc4b7334623997a8840ef9f1b314e1893ade11b4781eb9048da1585b0a7","witness":"python3 scripts/check-text-hygiene.py"}
write_scope:
  - tests/validation_tools/worktrees.py
  - docs/plan/active/510-admit-explicit-accepted-public-base-history.md
  - docs/plan/plan.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - scripts/project_workflow/worktree_guard.py
  - docs/agent/git-retirement.yaml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 scripts/check-text-hygiene.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The retained repair topic passes the existing whole-tracked-tree pinned native Git whitespace check, including the three diagnosed blank-at-eol test lines.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:344392e55071112ed6c46e422a1a5aa897039f98b9e820a25778d2850c0556ed","stage":"focused","witness":"python3 scripts/check-text-hygiene.py"}
checked_summary_ja: 計画510の新規テストに残った末尾空白を除去した。

## Decisions

- Existing owner-approved pinned-control maintenance and confirmed independent diagnosis158 authorize only this ordinary independent-repair prerequisite. Keep actual failures284, all source opinions and every reviewer/unknown consumption; no fake schema8/legacy genesis, replacement controller, reopened run or budget reset.
- Tier1 covers bounded code plus required source-prerequisite lifecycle records and exactly one acceptance. Source510 remains Tier2 with identical primary invariant, eight product paths, conditions, acceptance, maps, safety and four original validation commands. No replan contract or lowered source tier.
- Before implementation, normally publish this checked authoring metadata on clean dev with source510/index deferred and this exact prerequisite. Merge only the published lifecycle metadata into unaccepted cb1c5a4 without changing its eight product bytes. The exact repair source is refs/heads/plan/510-admit-explicit-accepted-public-base-history, never the primary dev checkout.
- Prepare the distinct repair checkout with an explicit --source-ref refs/heads/plan/510-admit-explicit-accepted-public-base-history; default source selection is forbidden because current_source_ref reads the primary checkout. Inspect the actual resulting record before any correction and again before publication: source_ref must equal that full literal ref, with this repair selector, owned worktree and expected retained topic tip. A mismatch stops without correction or publication.
- Only tests/validation_tools/worktrees.py may receive a product change: remove spaces from the three diagnosed empty lines only. Parent admits exact bytes/modes and independently reviews the actual diff. Do not delete, rename, weaken or add tests, or change feature functions, template delivery, policies, validation commands or any non-whitespace byte.
- The other two write-scope paths are only the existing source-prerequisite lifecycle obligation: source status, completion_deferred_reason, predecessor_plans and matching active-index status. Do not copy/rewrite source acceptance or tasks, change protected source fields, remove historical evidence, or reactivate source before uniquely checked repair.
- Use only immutable approved7501 manager inputs for live prepare/resume/inspect/publish/retire and normal metadata custody. Candidate manager is limited to existing offline fixtures; its source presence in the baseline is not adoption or authority. Existing owner/lease/source/FF/journal/retirement gates remain mandatory.
- Focused whole-tree hygiene checks actual retained bad-line removal, not empty git diff --check. Keep original mandatory lint/smoke unchanged in this own locked environment and independently clear the exact repair. Accept its exact three-line code commit locally without publishing it yet; inherited feature is not accepted. Record truthful successful evidence and finish only the pre-finalization task checkboxes.
- After all acceptance and pre-finalization tasks are actually met, run unchanged complete-plan.sh and finalize-active-plan.sh, retaining protected fields and the checked summary. Commit the checked lifecycle result, independently review and run both unchanged full mandatory commands on that exact final target. Then perform ONE normal managed publication of the exact accepted final commit to the explicitly inspected private source ref; publish retires this worktree and branch. No archive command follows retirement.
- Only after the single final repair publication succeeds with checked proof and exact worktree/branch retirement may the parent revalidate all unchanged source conditions and perform the separately gated fresh source510 activation. Source activation is not a repair task checkbox or precondition for its archival; stopped284 is never reused.
- Whole feature510 remains unaccepted until a fresh exact eight-path source review, both original focused commands, both original mandatory commands, normal original-source publication and normal same-plan closure. Its exact-version operational adoption remains separately reserved to the owner; no live413 use, remote push, PR/Issue write, source478 operation, force, dev/main merge or provider/payment/credential change is added.

## Tasks

- [x] Normally publish this exact checked authoring metadata with source510/index deferred and the allocated repair prerequisite before correcting code.
- [x] Prepare the separate repair with explicit --source-ref refs/heads/plan/510-admit-explicit-accepted-public-base-history using approved frozen7501; inspect its actual source_ref, repair selector, owned checkout and retained source tip before correction.
- [x] Remove spaces only from the three diagnosed empty test lines; keep source510 deferred and every other product byte/mode, source requirement, test, validation and permission boundary unchanged.
- [x] Run actual focused whole-tree hygiene and both unchanged complete mandatory commands in this own locked environment; obtain independent exact-diff clearance and locally accept the exact repair code commit without publishing or retiring the worktree.
- [x] Record actual completed repair evidence, successful exact-target checks, accepted local code commit and preserved source/history/adoption boundaries in Validation Notes; mark only work already performed, leaving completion/finalization and the single final publication as the subsequent procedure.

## Validation Notes

- Confirmed actual diagnosis158, failed operation35d3babe/exit1, unchanged plan4fbbbde/source59413d5/patch741bdab and actual parent classification290 are retained outside plans. No source284 correction/validation/apply/completion/archive is allowed. Unaccepted checkpoint cb1c5a4 retains that exact failed patch and dev59413d5 is unchanged.
- Decision audit294 remains outside active plans and records concrete retained-topic, Tier1 multi-file lifecycle, immutable control and whole-tree witness decisions. Product repair scope is one test file; source-plan/index fields are only the existing mandatory prerequisite lifecycle. Actual prepared authoring293 is separately owned and has its own locked environment.
- The original functional743-case and realCopier eight-consumer successes280, source157 clearance and realCLI286 are historical evidence for the old741bdab only. Mandatory284 failed; smoke did not run. No old result clears this repair or the fresh original source acceptance.
- All normal custody/hook/publication refusals stop their operation. Never use --no-verify, force, raw source-ref changes, edited ownership records, fabricated review receipts, a changed mandatory suite or unapproved candidate-manager live control. Final repair revision, review/runtime results, checked proof, fresh source resumption and PR43 freshness remain unknown.
- Actual authoring review159 finds two valid Medium instruction gaps: default prepare would select primary dev unless exact --source-ref is required, and publish retires the checkout before later archival. Retain50449b81/4760f00a and actual opinion/admission; same unpublished511 now binds the full private ref plus record inspections and orders actual task evidence, completion/finalization, final exact review/full validation, then one retiring publication. No header/AC/condition/map/scope/parent authority change or new plan/reset.
- The earlier notes retain the initial authoring observations, not current completion claims. Actual clearing160 and both original complete mandatory304 commands pass before normal authoring1439276bf8e4631bbcf9c58c1eb582bfe748006e is published locally; its exact task checkout and branch are retired. Current dev1439276 contains only this accepted lifecycle authorization, not inherited feature510 code.
- Approved immutable7501 alone prepares a distinct repair checkout from retained private cwd HEAD0855dde012596d84f764f7a7e8ca6235091bc06d with explicit source_ref refs/heads/plan/510-admit-explicit-accepted-public-base-history. Actual record fed4d4ab binds that source/start/accepted_tip, published511fdade, owner and checkout before correction; all eight inherited product blobs and modes match unaccepted cb1c5a4. A display-truncated receipt parse is recovered by reading actual raw output, never repeating prepare.
- Parent exact-byte admission312 proves only eight spaces removed from each empty line2368/2505/2542, unchanged100644 mode and every other file byte. Actual uv run --locked python3 scripts/check-text-hygiene.py checks the full tracked staged and working tree successfully after staging. Independent source review161 reports no High/Medium/Low; no test, assertion, fixture, function or validation boundary changes.
- Both unchanged complete mandatory commands314 run in this repair checkout's own locked CPython3.13.2 environment on exact73ad4ed86193cce847e08156fe97dc265339f024fe76d47d2ca9553a58075b52: uv run --locked scripts/lint-project-workflow.sh exits0 after1348.541s, and uv run --locked tests/smoke.sh exits0 after141.575s. Parent318 verifies every raw output digest and accepts only that exact three-line code locally.
- Normal hook commit aa850f5d2c6cf528592f2d83a36f4d740c3c9ad7 contains only the accepted three-line repair. It is not published yet and the inherited feature is not accepted. All five checked tasks above describe work actually performed; normal completion/finalization, exact checked predecessor binding, final lifecycle review/full validation and the single retiring private-source publication remain the following procedure, not claimed successes.
- Original authoritative284/35d3 failure, unaccepted741b/cb1c5a4, diagnosis158, classification290 and every actual prior review/unknown consumption remain unchanged. Source510 stays deferred with original scope/requirements/maps/four commands/safety/permissions. Its fresh resumption and whole-feature acceptance, live413 operation and exact-version owner adoption remain separately gated; runtime/provider identity and final PR43 freshness are not inferred from source review.
- Unchanged complete-plan.sh and finalize-active-plan.sh actually succeed after the performed task/evidence updates, producing this unique checked archive while the repair worktree still exists. Parent binds only source510 predecessor_plans to this actual checked path because the existing finalizer rewrites context_files, not predecessor_plans; source510 remains deferred and every other source field/body is retained. The code remains local aa850f5, not yet a published repair.
- The checked lifecycle result still requires exact independent final-source review, both unchanged complete mandatory commands on the final committed target, actual private-source record inspection and ONE normal publication/retirement. These post-completion effects and source510 fresh activation, whole-feature acceptance, live413 operation and exact-version owner adoption are not claimed here.
