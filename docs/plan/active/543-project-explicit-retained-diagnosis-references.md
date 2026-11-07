# Project explicitly requested retained diagnosis references without granting authority

status: in_progress
primary_invariant: Explicit diagnosis-reference output reports only existing declared snapshot metadata, never follows evidence paths or verifies diagnosis, and never changes default decoding, workflow authority or retained execution history.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"At source487f1eb2 the actual root summary CLI read the explicitly selected after528-plan521-prior-links-execution.json successfully, but its retained diagnosis row omitted all five already-declared diagnosis evidence values. Source SHA2563df9b30c7c0fa819f8cb7c59d80940d873c33ff1a762c4c1b632cb560991bc9c remained unchanged.","kind":"reproduced_defect"}
  - {"evidence":"An isolated read-only prototype using the existing parser and digest helper projected the five declarations, preserved missing/null fields and null slots, rejected three malformed opt-in declarations, and left default projection and source bytes unchanged. This is feasibility only, not feature acceptance.","kind":"existing_mechanism"}
completion_conditions:
  - The explicit --diagnosis-references CLI option projects exactly failure_digest, review_receipt_digest, result, invariant_digest and reproduction_digest under the original retained diagnosis reference in JSON and text without following any declared path or granting verification or execution authority.
  - Missing or null declarations and absent diagnosis remain unknown; malformed digests, unsupported known results and duplicate schema8 keys reject before stdout only when opted in, while default JSON/text/refusals, legacy inputs, combined roles and existing acquisition/output bounds remain unchanged.
  - Root, fresh and all supported update consumers execute the optional projection and preserve project-owned code, policy, configuration, plan history and validation; user documentation states declaration-only limits and makes no delay-cause or efficiency claim.
completion_witness_map:
  - {"condition_sha256":"sha256:6f7f5e1b5570484e65d2bc7c4a5a1cbd57000ae0eefea82533be1228fc175bb9","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:898ecdd79c847d7cfed0ad5a0a37098fbc6e34aa7beec7f761da027844e2c711","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:e41c4cf960f8d12bf1b9876b3d8f7e549b5550e56cafd53a2f53077701c7c083","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - template/.project-agent-workflow/scripts/summarize-agent-run.py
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
  - Implement Issue31 explicit retained diagnosis-reference viewing across root/generated and fresh/update consumers with five declared values, preserved unknowns, strict opt-in rejection, unchanged defaults and privacy/authority boundaries, without changing any execution controller, stopped history or claiming whole-Issue completion or comparative benefit.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:4180e2ff5c506f6e05cba267ab13698241a0a1d73848f5aaf30b211da2edb53a","stage":"focused","witness":"python3 tests/test-hooks.py"}
checked_summary_ja: 指定した実行記録の診断参照を表示し、未確認情報と実行権限を区別する。

## Decisions

- Classify as Tier1 with one indivisible acceptance item; root wrapper remains unchanged because it delegates to the canonical generated implementation.
- Use --diagnosis-references for the explicit optional request and diagnosis_references for its five-field per-reference declaration object; these names describe declared metadata, never validated diagnosis.
- Reuse existing digest parsing and strict schema8 object decoding only on opt-in. Missing/null remains unknown; unsupported known results fail before stdout. Do not add evidence ingestion, traversal, controller calls, provider requests or default output fields.
- Keep root/template logging specifications aligned. Extend the existing installed projection consumer rather than introduce a second fixture convention. No governing harness catalog cites SPEC_AGENT_LOGGING, so leave those catalogs unchanged.
- Main owns serial implementation, exact-target native review admission, mandatory validation, local commits/publication and Issue updates. Orca source investigations remain advisory; no unsupported nested named helper or parallel execution group is inferred.
- Retain Plan542 original checkout, plan/index/candidate, state/journal, partial pre-inference artifacts and refusal at their original locations. Use only the installed independent-work admission for this distinct requirement; never chmod/promote old originals or rephrase/reroute the refused Plan542 request.
- Only this new task publication may move the exact Plan542 plan to its same-name backlog path with status change alone. Do not restart it, clear its refusal, reset history or treat it as accepted.
- Create genuinely new external evidence/state directories private before first use; keep the same canonical reviewer registry and adopted controller/policy. No permission/account/provider change, adoption, push, release or other external effect is authorized.
- After accepted managed local publication, update only evidence-backed Issue31/17 subitems through exact target/effect gates, retain broader integration/effect conditions, then reassess a genuinely independent next goal.

## Tasks

- [ ] Admit this published task only through the installed independent-work transition with original Plan542 source snapshot, exact frozen candidate, bounded owner quote, unchanged registry and original refusal preserved.
- [ ] Complete the unchanged native route and execution gate before product edits, then add the explicit five-field opt-in to the canonical summary using existing parsing/acquisition/reporting conventions.
- [ ] Exercise actual root/generated CLI normal, missing/null, malformed/duplicate, privacy and combined-role cases in existing consumer tests; preserve original default behavior and source bytes.
- [ ] Extend the existing root/fresh/supported-update projection consumer and perform actual disposable installation smoke proof.
- [ ] After smoke proof update the paired logging specifications and changelog, obtain exact-target independent native review, run all declared focused and authoritative validation in this task checkout's own locked environment, and accept/commit/archive/publish through existing parent-owned operations.
- [ ] Prepare exact evidence-bound Issue31/17 update text and next-goal assessment before archive; execute external updates only after accepted managed local publication, leaving unresolved Issue34/542 requirements and broader completion criteria intact.

## Validation Notes

- Owner current directive: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。
- Owner allows independent parallel work and sequential work when dependent. This remains serial parent-direct, with distinct source-held work retained and no parallel controller authority.
- Selected Issue31 observation and isolated prototype are retained from the prior authoring checkout under .agent-artifacts/retired-tasks/direct-issue34-early-supported-diagnostics-author-20261107/issue31. They establish feasibility only.
- Plan542 native route dispatch returned1 before an admitted route/product write. Original state parent metadata was mode0775 uid1000 gid1000; exact state was0600 single-link. Source diagnosis identified owned_directory privacy refusal. Preserve partial request/selection/authorization originals, no native model-start or terminal evidence is observed, and no broader refusal scope or safety clearance is inferred.
- The local referent contract closed advisory-only for the optional flag and declared five-value field; it authenticates no diagnosis, provider, controller decision or operational benefit.
- Decision audit remains outside active plans. External main-session transcript and hook sources are not ingested; native runtime manifests and command captures remain separate evidence.
- Authoring-only mandatory checks passed in this checkout's own locked environment: scripts/lint-project-workflow.sh exit0 in1919.768s, output sha256:a4c36332feec11fb604a156da4015f357d23275f6cdb2411ffd47742e059d8fe; tests/smoke.sh exit0 in156.277s, output sha256:1c7aa84707d6f56d165c7080765fc11b7b20b6d3f9155b6de3caf8b47c2c02c6. Captures remain in .agent-artifacts/issue31/authoring-validation; no product acceptance follows.
- The installed read-only independent-source snapshot verifier accepted the unchanged registered Plan542 checkout, exact plan/index/custody and empty candidate digest sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855. New private snapshot/candidate originals are outside all checkouts; old originals remain untouched.
- Actual root and generated CLI baseline runs on the selected maintained diagnosis snapshot both returned0 normally and2 for the not-yet-supported flag, with empty requested stdout and unchanged source bytes. Exact before-captures are retained under the new external plan543-private/real-state-before boundary; they are not implementation proof.
