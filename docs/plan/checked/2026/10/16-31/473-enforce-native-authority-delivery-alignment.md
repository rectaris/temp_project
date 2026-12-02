# Enforce paired native authority delivery alignment

status: checked
primary_invariant: The existing static Copier checker enforces byte/executable parity and unique source, generated and same-source update delivery for each native boundary module pair, including parent_authority, while correct delivery stays accepted.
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
  - {"evidence":"A faithful standalone485ec58 source fixture passed the whole checker; adding only a comment to its template parent_authority.py still passed. Both actual exits0 and source captures are retained in retired472 evidence. Native preintegration review independently identified the same missing predicate; no unchanged failure is rerun.","kind":"reproduced_defect"}
  - {"evidence":"require_native_review_inputs already checks native module source/generated uniqueness, byte/executable parity and template update entries. Add authority to this loop and enforce paired root/template update entries. Existing registries already contain the distinct CLI and module correctly; no registry repair.","kind":"existing_mechanism"}
  - {"evidence":"NativeReviewInputsTest has no per-test execution fixture setup; a new bounded method can call the real checker against copied disposable module pairs and mutated inventories, using existing ROOT/load_module/patch/tempfile helpers. No production controller or authenticated service is needed.","kind":"existing_mechanism"}
completion_conditions:
  - The real named checker predicate enforces authority byte/executable parity and exact source/generated/update registrations. A coherent private layout is accepted; authority drift and missing/duplicate source, generated, root-update or template-update entries are refused without changing unrelated native consumers.
  - The whole static checker passes the actual current source/template layout with all three paired native modules supplied once from the same source in the disposable-update overlay. Existing CLI paths and correctly unique source/generated registries remain intact.
completion_witness_map:
  - {"condition_sha256":"sha256:c89d761862312f78d40d7e3e3ec47f99302d26ac705a100df30ac97a5a486c59","witness":"python3 tests/test-validation-tools.py NativeReviewInputsTest.test_authority_delivery_alignment_rejects_drift"}
  - {"condition_sha256":"sha256:1d11c1068f156d63490334946d9828a614978b2b1848ec00184276e71240e1ba","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - tests/validation_tools/native_review_inputs.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/plan/active/471-isolate-authority-and-question-history-git-readers.md
  - docs/plan/checked/2026/10/16-31/472-bundle-offline-feature-fixture-runtime.md
  - scripts/project_workflow/copier_inventory.py
  - scripts/project_workflow/parent_authority.py
  - template/.project-agent-workflow/scripts/parent_authority.py
  - tests/validation_tools/native_request_frames.py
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
  - python3 tests/test-validation-tools.py NativeReviewInputsTest.test_authority_delivery_alignment_rejects_drift
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - 既存のstatic Copier checkerで、authorityを含むnative依存3組のroot/template byte・実行bitとsource・generated・両側update登録の整合を強制する。正しい構成を受理し、不一致・欠落・重複を拒否する。既存CLIとnative機能、471の全条件、正式検証、採用固定は変更しない。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:146cb26e70a041959321d35de85ece632e231971815aeacbdc774dde26c18fd6","stage":"focused","witness":"python3 tests/test-validation-tools.py NativeReviewInputsTest.test_authority_delivery_alignment_rejects_drift"}
checked_summary_ja: authorityを含むnative依存の配布整合を検証する。

## Decisions

- Use the published Maintaining pinned controls for an owner-approved caller audit procedure. Parent owns actual source/diff/review/validation evidence and final acceptance. Preserve accepted467 pointer, original ledger/journal/reviewer registry, failures, observed and unknown consumption, and pin60761972217e4aa8686213d2fa00bef02d474fe6. No replacement ledger, fake receipt, controller or operational adoption.
- Tier1: exact bounded checker/fixture/test/note scope enforcing the already required delivery invariant. Security, validation authority, external-effect authority and both mandatory suites stay unchanged. Keep one indivisible acceptance. Reclassify upward before implementation if any authority boundary must change; do not route Tier1 into a restructuring contract.
- Add parent_authority.py to the existing native-module loop. Its existing source/generated and byte/executable checks remain the sole pattern. Require both root and template entries once for all three native dependency pairs; overlay their actual same-source bytes. Add only four missing overlay entries, not new module behavior or a separate generic framework.
- Do not remove alleged duplicate parent-authority.py versus parent_authority.py registrations: one is a CLI, one an imported module; source/generated inventories are correctly unique and remain outside scope. Keep this checker and its test/fixture root-only, because these repository validation tools have no generated checker counterpart. Validate the actual delivered root/template module paths without editing their code.
- Use the real predicate in a disposable bounded fixture for positive and negative behavior, not source-text assertions, literal diagnostics, wiring echoes or bare not-throw. Cover module bytes, executable mode and absent/duplicate required source/generated/root-update/template-update membership; restore inputs for each case.
- Publish this exact checked plan before product edits. Keep471 deferred until this preparation is independently reviewed, focused/full validated, archived and locally managed-published. Preserve its same retained task and all original scope/acceptance; this is not a successor, descope, budget reset or substitute for471 final review and validation.472 is already accepted and locally published.
- Before clearance, changed checker code runs only against the declared offline fixture. Obtain exact-final native change_reviewer source review with actual configured model/read-only provenance; then run both declared focused commands and unchanged authoritative lint/smoke in this task own locked environment. Advisory source review is not provider-resolved model or OS proof.
- After product acceptance and commit, use unchanged complete-plan.sh, finalize-active-plan.sh and managed publish; retain actual custody results and remove only this accepted task/branch. Keep lifecycle effects out of the blocking product checklist until they actually occur. No remote push, PR/Issue operation, merge commit, payment, login, account/permission/home-config change, other-project update or adoption-pin change.
- Keep every unclosed Git comparison/writer, child/sandbox/UV/Orca, startup/import/hook/distribution, direct/embedded/test producer, optional external CLI, final pinned-closure and historical Copier failure obligation. Static alignment preparation is not whole caller completion.

## Tasks

- [x] Extend the existing native dependency alignment loop, supply the four exact missing same-source update entries, and add a behavior regression plus CHANGELOG note without changing native product code or existing CLI/registry paths.
- [x] Exercise the real predicate in private positive/negative layouts, obtain exact-final independent native source clearance, and run both focused witnesses and unchanged full lint/smoke in the own locked task environment.
- [x] Commit only the accepted scoped product after actual review and validation; preserve all deferred471 requirements and the subsequent unchanged completion/archive/local publication required by Decisions.

## Validation Notes

- Actual aligned-control0/drifted-counterpart0 private whole-checker evidence is retained at .agent-artifacts/retired-tasks/472-bundle-offline-feature-fixture-runtime/offline-feature-fixture-472/authority-static-parity-canonical-control.json and authority-static-parity-drift-diagnosis.json in the source checkout. This is a bounded diagnostic, not formal validation. The temporary clone was removed; source and retained471 were untouched.
- Native preliminary471 review reported Medium for missing checker enforcement and an alleged duplicate. Parent confirmed only the first by the actual private program probe and rejected the second by distinct CLI/module paths. Keep both provenance and parent disposition; no false duplicate repair.
- Plan472 product1a08f2b90f15f8f3c013292bcabbb71bd5b471c6 and archive3471b26956deb4dd826cebb54cab34db15678c37 are managed-published to local dev; its worktree/branch are removed. Do not reimplement its fixture preparation.
- The historical tests/copier-update.sh --require-copier failure and successful-smoke generated print-context BrokenPipe traces remain unresolved in the whole audit. No other suite success, or absence of those traces from this unit's capture, closes them.
- Exact authoring was published as d111fe94c13d02d3b95c4307ac3b6d3bc91c25c1 before product work. The normal manager prepared this plan's own checkout and locked .venv; only the four declared product paths changed.
- Actual changed whole CLI in an owned standalone offline source fixture: coherent layout exit0, then private template authority comment drift exit1 with no success output. The old control had accepted that drift0. The fixture was removed without touching product or retained471 source; captures are .agent-artifacts/native-authority-delivery-473/private-whole-cli-control.json and private-whole-cli-drift-refusal.json.
- The real regression passed coherent controls and36 distinct byte/executable/source/generated/root-update/template-update refusal mutations across all three pairs. It restores actual fixture files and inventory data, uses no mocked checker result and preserves every pre-existing test assertion.
- Final source review used genuine native root01a15825-afa0-7980-996d-a289763281d1 and change_reviewer children01a15826-5179-7100-9b9c-64bbbb000dd4 and01a15826-a20f-71e2-ad79-42c9c8282c87. Actual spawn requests and original child turn contexts confirm gpt-5.6-sol/high, read-only/never, fork none and no model/effort override. Actual source-read requests and unchanged account/provider/endpoint metadata were checked; both reported no findings. One child also used pwd and an internal context query; accept no blanket tool/OS conformance or provider-resolved model identity.
- After final source clearance, both exact focused witnesses passed together with actual exit0 in this task's activated locked environment. Evidence: focused-final.json. The private pre-clearance smoke is separate, not a substitute for those focused commands.
- Own-task authoritative uv run --locked scripts/lint-project-workflow.sh && uv run --locked tests/smoke.sh completed as bg_16, artifact183:599 validation-tool tests OK, workflow package lint passed and smoke test passed. Capture SHA-256: ddda754722136d1f16322dd5ca8d9e665c61ff81d6f3f19e2330fce63eb456fe. The tool did not separately render a numeric exit status; the && successor and final success markers are the actual observations.
- Additional own locked command uv run --locked python3 tests/test-copier-fixture-validator.py completed as bg_17:563 tests OK. Its entry explicitly never executes tests/copier-update.sh; this is fixture-parser coverage, not resolution or a rerun of the retained failed all-scenario update.
- Parent accepted only this preparation and committed the exact four scoped product files with normal hooks as7a8777e89e4c006b545b3406c13c16c43ef9ecb6. The confirmed static-witness gap is resolved; the alleged CLI/module duplicate was not repaired because it was false. SOURCE_REQUIRED/GENERATED_REQUIRED, native product code, original execution records and adoption pin remain unchanged.
- Required completion/archive/local managed publication follow the unchanged supported commands and their actual custody records. This product acceptance does not itself claim future task removal, accept471, operationally adopt changed controls or close any other caller family.
