# Project explicitly requested retained diagnosis references without granting authority

status: checked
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

- [x] Admit this published task only through the installed independent-work transition with original Plan542 source snapshot, exact frozen candidate, bounded owner quote, unchanged registry and original refusal preserved.
- [x] Complete the unchanged native route and execution gate before product edits, then add the explicit five-field opt-in to the canonical summary using existing parsing/acquisition/reporting conventions.
- [x] Exercise actual root/generated CLI normal, missing/null, malformed/duplicate, privacy and combined-role cases in existing consumer tests; preserve original default behavior and source bytes.
- [x] Extend the existing root/fresh/supported-update projection consumer and perform actual disposable installation smoke proof.
- [x] After smoke proof update the paired logging specifications and changelog, obtain exact-target independent native review, run all declared focused and authoritative validation in this task checkout's own locked environment, and accept/commit/archive/publish through existing parent-owned operations.
- [x] Prepare exact evidence-bound Issue31/17 update text and next-goal assessment before archive; execute external updates only after accepted managed local publication, leaving unresolved Issue34/542 requirements and broader completion criteria intact.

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
- Published authoring commit c4ffb7524b72c82eacdc1c8b9691d1d0a3a7588a relocated Plan542 only to its exact same-name backlog with status change alone. Installed independent-work admission verified authorization sha256:9e1c8cb554e892fa7eae874d654c7b2a7553b2e2a27aacb0e61f1ed87ccbb332, original542 snapshot/custody/state and empty candidate unchanged, retained its refusal/history and reused the canonical registry. New543 state/evidence parents were private before first use; no old original was chmodded, copied into proof or resumed.
- Genuine543 native route dispatch/collection and parent review-route-check exited0; the execution gate passed before product edits. This route grants no product review credit.
- Actual shipped CLI smoke on the selected original diagnosis snapshot passed root/shared requested JSON and text, preserved exact pre-change default output bytes and all original source bytes. Observation sha256:8b209dcb5b31105779a75a267261f847f10333894f86cd6665818e7f764294a6 remains external under plan543-private/real-state-after. Five new actual-CLI boundary regressions also passed before the full suite.
- Both complete focused commands passed in this task's own locked environment: python3 tests/test-hooks.py exit0,279 tests in161.021s, output sha256:af0493ccb2007a1fa2d8bffc5b3e3b612f5c6f55e2195c24a21b2e7ba30f6e53; tests/copier-update.sh --require-copier exit0 in1906.458s, output sha256:aaf176e9b893bbc5d2172902f9c575cfa1b2adac711d8cc84624f1758480b38d. The latter executes the changed root/fresh/all-supported-update consumer and existing product/policy/config/history/validation preservation. Parent admitted capture sha256:5f3e4f6a91df260275993857032034d487e86f55cac9295b089cf14320ec4b31.
- One actual independent native product review completed0 with REVIEW-VERDICT none; parent admitted original exact-target receipt sha256:8ae583a8b7e0fca4f7adff05f32c11b126b9d3f1eea36dbfa753c3ce68da5e56 through the unchanged canonical reviewer registry. Orca's earlier source coordinator was advisory/read-only and its terminal was closed; it supplied no formal receipt or product acceptance. Main owned all six product writes and acceptance.
- After clearance and focused success, both original mandatory commands passed in this task's own locked environment: scripts/lint-project-workflow.sh exit0 in1952.488s, output sha256:646cf2d0d0f2bb88d0e1b4b7498ba39b5bda39a24a35a8c5b39583a328110d64; tests/smoke.sh exit0 in158.876s, output sha256:a3187dbc9974802affcbf6092b371445cf85851370cd705ac335820a1e01fdff. Parent admitted authoritative capture sha256:956c8859fb9a2c5599d0f3cdb2ca315322c0ad9eef80f30fd8ec7c0a01038c58 for the unchanged target sha256:c5ab2acbfc2b7e23de332d22bc8c76fbeb718ace5d337795f1f6ca56bdcd765a.
- Parent accepted exact product commit467e824f2959ebd5e5eee3049f1aaaf4001d1aa9 through event sha256:c47da3178327f991402a79ed30f670fd546fd4e2bcf3b66ad949c149d9f9f782; the completion gate passed. No correction, unresolved product finding or validation failure remains in543. Source542 remains an independent unmet requirement.
- Prepared bounded Issue31/17 fragments and truthful34 source-status text under .agent-artifacts/issue31/issue-update-fragments.json; they are drafts only and cannot be sent until exact managed publication/retirement, fresh target reads and current-user public-effect gates. Broader connection/effect criteria remain unchecked; no whole-Issue closure, push or authority follows.
- Next-goal unnumbered feasibility used the explicitly selected original541 journal: current CLI passed but omitted request identity; an isolated prototype matched6-to7,14-to15 and18-to19 while preserving bytes. The last two requests share target/round2, so only exact reservation identity disambiguates them. Advisory referents were source-fidelity checked and closed at draft c093db227e4361a932a5d217ec8910b406ba724b95da43e8840235fe7ba8c507; this is unimplemented design, not new-task admission or authenticated review.
- Local feedback native-state-parent-readiness-before-genesis-20261107 was reviewed/check/drafted under agent_select_local with digest sha256:7792416aa14b5ddb045004f1e82d899a9837a185a87cd0142a68c61ab678235b. Revision/attribution remain unknown; no docs/template-feedback record or product policy change was saved.
- Finalization is one unpublished lifecycle transaction. These completed checklist bytes and the checked-file candidate remain provisional until managed local publication confirms the exact source tip and removal of this task checkout and temporary branch. Actual external Issue updates remain later parent effects; preserve all older source originals and infer no comparative benefit.
