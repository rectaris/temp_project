# Observe declared review-request correspondence in selected journal prefixes

status: in_progress
primary_invariant: Opt-in review-request correspondence uses only existing declared reservation digests and earlier records in each explicitly selected journal prefix, preserving unknown/conflicting/partial metadata, privacy, old behavior and every workflow authority boundary.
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
  - {"evidence":"Canonical execution_journal_observations already has anchored bounded acquisition, strict JSON and hash/sequence checks, one valid-prefix scan, bounded event metadata and optional prefix indexing. Root summary delegates to the canonical managed script; inventories already register observer delivery.","kind":"existing_mechanism"}
  - {"evidence":"Actual current CLI read original541 journal with source digest sha256:5fd20cad1aa14e338cc2ac876017fde438b8a761e00568da377bd3a5ce34d106 and returned0 while omitting reservation identity. An isolated read-only prototype linked request6-to-review7,14-to-refusal15 and18-to-review19, retaining all original bytes; product_feature_implemented is false.","kind":"bounded_prototype"}
  - {"evidence":"Original requests14 and18 share both target digest and declared formal round2 but have different event digests. Their closure declarations select different reservations, proving target/round cannot safely replace exact request identity. Existing defaults remain valid, not a failing old-contract test.","kind":"bounded_prototype"}
completion_conditions:
  - An explicit --review-request-links invocation requires selected schema8 journals and reports existing review_started identities, review_failed reservation_digest/reason and parent_review receipt.review_reservation_digest correspondence by exact earlier reservation identity in the same selected prefix, with source positions and no target/round-based substitution.
  - The optional view preserves unknown/null declarations, known wrong-kind references, independent target conflicts/unknowns, every closure and starts without an observed referencing closure; malformed requested row metadata ends the existing valid prefix with partial metadata/incomplete exit1, while privacy, bounds, default output/refusals and all existing optional roles remain unchanged.
  - Actual root/shared, fresh and every supported update consumer expose the changed metadata view and retain project-owned code, policy, configuration, history, validation and accepted543 diagnosis viewing; paired logging documentation makes no authenticated-review, complete-history, cleared-finding, permission or comparative-effect claim.
completion_witness_map:
  - {"condition_sha256":"sha256:a39a0f7b3ce1ac34c4c9cce119610c1cb98d958529d02b7593575cbfbb996fdc","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:3d0bea91f2ade16192bb87de89f92a54fe9c830f753a4a3e5c8292540cadf2d0","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:5e7d951f07558635c9be843fde5041e63a0ec041fea4495aeb726771b6e00249","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - template/.project-agent-workflow/scripts/summarize-agent-run.py
  - template/.project-agent-workflow/scripts/execution_journal_observations.py
  - tests/hooks/resource_summary.py
  - tests/copier-update.sh
  - docs/agent/SPEC_AGENT_LOGGING.md
  - template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - references/orchestration.md
  - docs/agent/delegation-policy.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_REFERENT_FIRST.md
focused_validation:
  - python3 tests/test-hooks.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Implement Issue31 opt-in review-request correspondence in selected journals via existing root/shared/fresh/update consumers: exact reservation identity, unknown/conflict/partial preservation, privacy, no discovery and unchanged defaults/roles/bounds/authority. Pass exact-target independent review and all original validation; infer no whole-Issue completion or efficiency benefit.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:bcbdf0527e2e4a36a157520313bbf3a8c1366f50ad366e5dbe9fcbcdd32061f3","stage":"focused","witness":"python3 tests/test-hooks.py"}
checked_summary_ja: 明示したjournalでレビュー依頼と結果・失敗記録の参照を照合する。

## Decisions

- Tier1, one indivisible acceptance item, ordinary risk/ambiguity; use existing actual consumer patterns, not a second parser, source index or controller.
- Use --review-request-links only to select declared metadata and review_request_links for its relationship object. Concrete referents and uncertainty were sealed before these labels; source authenticity, actual reviewer execution, complete history and operational benefit remain unknown.
- Emit per-closure links and only request references without any observed closure declaration. A recorded parent_review is not a clearing review; lack of an observed closure is not actual pending state or permission.
- Index only prior observed records within each same explicit journal prefix. Match exact reservation digest, not target, round, timestamp or position inference; report target correspondence independently for known nonempty targets. Preserve repeated/conflicting declarations without replaying workflow semantics.
- Validate only the additional requested metadata. Missing/null stays unknown; known malformed row metadata stops the valid prefix through existing diagnostic/partial-output behavior. Never skip a bad row, follow a declared path, parse/verify a separate receipt body or replace journal behavior with snapshot all-or-nothing refusal.
- Keep defaults and every old role, including accepted543 diagnosis references and all three source-link modes, unchanged. Reuse bounded source acquisition, prefix/hash checks, private-field omission, shared input/output limits and renderer.
- Exactly seven product paths. Root summary already delegates and no separate root observer exists. The observer is registered in root/generated source inventory and the versioned update inventory; review actual scope candidates and delivered consumers rather than edit registrations speculatively. Logging is absent from the governing harness catalog source list, so no catalog change is indicated.
- Previous543 is accepted, archived, locally published and retired. Use normal serial parent-direct admission with the same canonical reviewer registry and adopted policy, creating a genuinely new0700 external state parent before first genesis. Preserve542,425 and all older original stops/requirements; no retry, replacement source execution, old-evidence promotion or permission/provider/account/adoption change.
- Main owns planning, seven-file implementation, native receipt admission, all validation, accepted commits/archive/publication and exact user-authorized Issue writes. Orca tracking/advisory investigation supplies no formal authority; no unsupported helper or parallel execution group is inferred.
- After exact accepted local publication/retirement, update only evidence-backed Issue31/17 subitems through fresh exact-target/effect gates, retain whole-Issue/effect conditions and reevaluate the next genuinely independent requirement. No code push, release, remote PR or controller adoption.

## Tasks

- [ ] Publish checked exact authoring and retire the direct task, then prepare the sole plan-bound checkout with existing policy/registry and a genuinely private external state parent; admit the unchanged native route and execution gate before product writes.
- [ ] Extend the canonical observer and existing summary opt-in only, reusing one bounded valid-prefix acquisition/index and metadata rendering; retain exact source positions, unknown/conflicting fields and all authority boundaries.
- [ ] Add actual CLI consumer regressions for same-target/same-round distinct requests, wrong-kind and target conflicts, unknown/absent declarations, starts older than the detail window, unobserved closures, partial-prefix/malformed metadata, privacy/bounds, old defaults and combined roles.
- [ ] Extend the existing root/fresh/all-supported-update consumer, run actual selected-original-journal smoke and preserve project-owned product/policy/config/history/validation and accepted543 behavior.
- [ ] After smoke proof update paired logging specs/changelog, inspect the exact seven-file target, obtain genuine independent native clearance, run complete original focused and mandatory validation in the task own locked environment, and accept/commit/archive/publish through the existing parent operations.
- [ ] Prepare evidence-bound Issue31/17 fragments and next-goal assessment before archive; execute external updates only after successful managed local publication/retirement, leaving old542/425, broader completion criteria and unknown comparative effect intact.

## Validation Notes

- Owner current directive: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。
- The owner explicitly requests autonomous next-goal selection after actual accepted work and Issue reflection. Previous543 product467e824f2959ebd5e5eee3049f1aaaf4001d1aa9 and local publication994c8f69cebc22907852ae9367897b3913942bfe passed original gates and exact task retirement. Main posted/read back bounded31/17 checks and34 unfinished status only after publication.
- Fresh all17 open metadata matched the initial set and unchanged timestamps except those exact three parent updates; no whole Issue met its remaining effect/integration conditions, so none was closed. This task follows the concrete remaining31 relationship, not an inferred general workflow gap.
- Bounded actual source prototype and CLI captures remain external under plan543-private/next-review-link-feasibility. It is not a product patch, clearing review, source-authentication proof, new task admission or permission to resume any old run.
- Earlier advisory referent contract/design was closed at draft c093db227e4361a932a5d217ec8910b406ba724b95da43e8840235fe7ba8c507. The parent decision audit refines its method to accumulated prior-prefix lookup, avoiding a future search or artificial forward-reference test while preserving the settled relationship and uncertainty.
- Decision audit remains outside active plans under .agent-artifacts/issue31/decision-audit.md. Main external transcript/hook sources are not ingested; actual command captures and independently verified native session manifests remain distinct sources.
- Exact provisional authoring passed its own locked root lint (exit0, output sha256:c5199525c37ef8550fa02e98d994fad55b85729bf045f9cdde3ce565bac1b339) and smoke (exit0, output sha256:ce3b769712eebb41d3953a9f3193787bc2d7c4b60e1e9c288a5830c5d7340683). These are authoring checks, not implementation witnesses. Before product edits, actual root/shared default JSON/text returned0 and the new flag returned expected2; the selected original541 journal remained byte-identical. New external plan544-private was created0700 before first execution genesis; no original state or permissions changed.
