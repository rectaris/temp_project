# Observe declared review-request correspondence in selected journal prefixes

status: checked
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

- [x] Publish checked exact authoring and retire the direct task, then prepare the sole plan-bound checkout with existing policy/registry and a genuinely private external state parent; admit the unchanged native route and execution gate before product writes.
- [x] Extend the canonical observer and existing summary opt-in only, reusing one bounded valid-prefix acquisition/index and metadata rendering; retain exact source positions, unknown/conflicting fields and all authority boundaries.
- [x] Add actual CLI consumer regressions for same-target/same-round distinct requests, wrong-kind and target conflicts, unknown/absent declarations, starts older than the detail window, unobserved closures, partial-prefix/malformed metadata, privacy/bounds, old defaults and combined roles.
- [x] Extend the existing root/fresh/all-supported-update consumer, run actual selected-original-journal smoke and preserve project-owned product/policy/config/history/validation and accepted543 behavior.
- [x] After smoke proof update paired logging specs/changelog, inspect the exact seven-file target, obtain genuine independent native clearance, run complete original focused and mandatory validation in the task own locked environment, and accept/commit/archive/publish through the existing parent operations.
- [x] Prepare evidence-bound Issue31/17 fragments and next-goal assessment before archive; execute external updates only after successful managed local publication/retirement, leaving old542/425, broader completion criteria and unknown comparative effect intact.

## Validation Notes

- Owner current directive: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。
- The owner explicitly requests autonomous next-goal selection after actual accepted work and Issue reflection. Previous543 product467e824f2959ebd5e5eee3049f1aaaf4001d1aa9 and local publication994c8f69cebc22907852ae9367897b3913942bfe passed original gates and exact task retirement. Main posted/read back bounded31/17 checks and34 unfinished status only after publication.
- Fresh all17 open metadata matched the initial set and unchanged timestamps except those exact three parent updates; no whole Issue met its remaining effect/integration conditions, so none was closed. This task follows the concrete remaining31 relationship, not an inferred general workflow gap.
- Bounded actual source prototype and CLI captures remain external under plan543-private/next-review-link-feasibility. It is not a product patch, clearing review, source-authentication proof, new task admission or permission to resume any old run.
- Earlier advisory referent contract/design was closed at draft c093db227e4361a932a5d217ec8910b406ba724b95da43e8840235fe7ba8c507. The parent decision audit refines its method to accumulated prior-prefix lookup, avoiding a future search or artificial forward-reference test while preserving the settled relationship and uncertainty.
- Decision audit remains outside active plans under .agent-artifacts/issue31/decision-audit.md. Main external transcript/hook sources are not ingested; actual command captures and independently verified native session manifests remain distinct sources.
- Exact provisional authoring passed its own locked root lint (exit0, output sha256:c5199525c37ef8550fa02e98d994fad55b85729bf045f9cdde3ce565bac1b339) and smoke (exit0, output sha256:ce3b769712eebb41d3953a9f3193787bc2d7c4b60e1e9c288a5830c5d7340683). These are authoring checks, not implementation witnesses. Before product edits, actual root/shared default JSON/text returned0 and the new flag returned expected2; the selected original541 journal remained byte-identical. New external plan544-private was created0700 before first execution genesis; no original state or permissions changed.
- Actual root/shared original541 journal smoke returned0 for all eight after calls, paired6-to7,14-to15 and18-to19 by their declared reservation identities, preserved ordinary JSON/text bytes and left the original source unchanged; operational observation sha256:e8e4e3e40908a4a9fb90a049ccc54c018098a10871177280441090f3777ac928. Separate actual partial-text calls returned expected1 with retained valid prefixes and all three old source-link modes.
- Before exact-target review, one ad hoc boundary test exposed a self-authored snapshot missing its required evidence object; only that fixture was corrected, the existing rejection guard was unchanged, and the failing case then passed. A nested local URI did not launch a temporary helper; the resolved physical-path invocation passed the actual root delivery consumer. Original failures remain in private captures and are not formal validation failures, diagnoses or findings-clearing receipts.
- Genuine native review1 retained one Low Japanese sentence-line finding against sha256:93e4d02b874300656c55f8f5aecce3623493498926b8a7aaa1d533b59b0ae08c. Its original full hooks283 and Copier consumers passed0 and were recorded before correction. One retained cause/strategy and correction start/completion bound exactly one changelog newline and proved the other six product files byte-identical; no execution or budget was restarted.
- Fresh native review2 found no findings against final target sha256:036e591c0202d4fbb18b2e078b6df4787839bde82ab6e607ee9fd811b4c31708; main admitted genuine receipt sha256:412e1ac6b625f849b5956a8f544a155df7d3c9bb5c41467c13bc746d4c6f6f42 through the original canonical reviewer registry. Counts remain two formal reviews and one correction. No named-profile execution, source authenticity, complete history or causal benefit is inferred.
- Final-target original focused validation passed0: hooks283 output sha256:882fa57cf6fd9274944708d4256e2b9c0a856ad69959790c293ca5214f609cd3 and actual root/fresh/all-seven-update Copier output sha256:2aeebb3cbc9b74168ea37891624d77aa02954aa401e35eb8dd1e36acd344013d; capture sha256:2cd1c2c6ad0f7d2b9ee850b12e3492315470793e712552dcb57b07463ffac9a7. Original mandatory lint and smoke passed0 in this checkout own locked environment, outputs sha256:2179152683c359740c2750524f226aa2b1d2d18dc580627cd1c75e25ee7805f9 and sha256:70c8238da7ce8025c72108a78bc70c98de1691c9373679ca0f693e4d44735a45; authoritative capture sha256:468c5545f5912b8a91cfdc7b25a83715242cd4dc703c868dd9031912a47183c6.
- Main committed exactly seven product paths as d529843e6cf6762725f03e0f30130133935d7f29, admitted implementation_accepted and passed the completion gate. Issue31/17 fragments plus the post-acceptance reassessment candidate were prepared under .agent-artifacts/issue544-reflection/fragments-before-archive.json, sha256:d1082ceb280467b7ec94478d285c68039b4188f62227f17d4ca35a547e3c5230. Their original remote bodies remained OPEN and unchanged at the fresh pre-archive read; no external write has yet occurred for this unit.
- Reassessment distinguishes existing Issue15 Plan488 statistics, actually exercised through six root/shared synthetic CLI calls, from new implementation. A bounded Issue16 candidate identifies six shared acquisition/JSON symbols inside the OMP module and three known production consumers; an unnumbered isolated trial preserved the exact AST and matched twelve real numeric/JSON/I/O cases without product writes. Full consumer preservation, dynamic/external callers, design/tier admission and comparative benefit remain unestablished; select/admit any next task only after managed publication and fresh Issue reflection.
- Wrap-up prepared only a local template-feedback draft for that concrete shared-input coupling, checked sha256:98cf10b76e3f41dc734a1a03156b599a8252cf632fb32f08997bce9645fdafae. Exact evidence was reviewed; attribution and template revision remain unknown. No tracked feedback record, new policy authority, old542/425 mutation, controller adoption, release or code push occurred.
- Lifecycle task ticks above are provisional bookkeeping within this unpublished completion/archive/publication transaction, not a claim that publication or external updates have already occurred. Do not report task success until managed publication proves the exact task checkout and temporary branch absent; only then perform separately tracked exact-target Issue31/17 updates and reassess all remaining Issues. Preserve every unmet broader condition and original stopped record.
- Authoring-audit locator update, appended without rewriting its original note: after direct-task retirement its source-repository location is .agent-artifacts/retired-tasks/direct-issue31-review-request-links-author-20261107/issue31/decision-audit.md. An initial parent edit replaced that old locator note; the archive gate refused the protected-note rewrite before finalization. Restore the original published note exactly and retain this append-only correction; do not classify that lifecycle refusal as a product-validation failure, diagnosis, authority change or new execution.
