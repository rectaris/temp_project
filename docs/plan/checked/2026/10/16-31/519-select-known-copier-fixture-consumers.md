# Select the existing Copier consumer for its known root fixture inputs

status: checked
primary_invariant: The added root caller mapping is limited to three existing Copier fixture inputs and the existing admitted consumer. Retain one command with source reasons, safe-file refusal, uncovered scope, original formal allowlist/suites and generic no-root-caller boundary. No new execution authority or complete coverage claim.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual accepted-root/generic selection probe: each of three known inputs and their union select no Copier consumer; a co-matching distribution input selects the existing command once. All known inputs remain uncovered. sha256:217b4a1119ba26991b83a7f0f55b04fbac99267334e02e2801068b15e3ace552. This is a bounded extension, not an existing coverage-contract violation.","kind":"existing_mechanism"}
  - {"evidence":"Actual central admission rejects both dotted unittest selectors for early validation but accepts tests/copier-update.sh --require-copier unchanged. sha256:7e06755cfc6fad1b0d2e7d16a10e1ab0b0c5eeb02b2e49eab921f0a55212239e. Existing choose/add_command/regular_check already provide guarded selection, deduplication and covers=False; do not widen the grammar.","kind":"existing_mechanism"}
  - {"evidence":"Real tests/copier-update.sh run_python_source_case explicitly imports the installed source fixture from plan_authoring.py and accepted-base fixture from worktrees.py. Accepted518 ran the real fresh/all7 update harness, with numeric0 retained in output sha256:e91f21c74e966d458bc84de1fb402f02ddff9d9cb167e339f3f41101347601e3. No inferred caller graph is needed.","kind":"existing_mechanism"}
  - {"evidence":"Root and generic already have intentionally different early families. Generic explicitly lacks development-only prose, distribution and caller suites and preserves unknown coverage. Existing ValidateChangesTest and SelectorAgreementTest exercise actual emission, safe-file boundaries and admission. Extend that same test file; no new fixture module or inventory.","kind":"existing_mechanism"}
completion_conditions:
  - For the three exact regular root inputs, early selection adds the existing Copier consumer once, retaining source reasons and uncovered semantic scope. Missing/symlink inputs or consumer checks do not newly grant execution; co-matching distribution inputs do not duplicate the command.
  - Generic projects retain their existing no-root-caller boundary and safe default fallback. Root and generic selected commands remain accepted by the unchanged formal argv grammar; no new command, parser permission or normative validation suite is introduced.
  - The existing real full Copier consumer still passes fresh and every supported update lane with preservation and migration checks. Actual early CLI smoke is captured separately with the real consumer, unresolved scope and remaining full validation retained; it is not a substitute for the original suites.
completion_witness_map:
  - {"condition_sha256":"sha256:02a1998ac4196d685f0ec039b88f4cc46f223fc3946bafcd22478c0c231179aa","witness":"python3 tests/test-validation-tools.py ValidateChangesTest"}
  - {"condition_sha256":"sha256:c98323a1612b6ac9206df6cf5f8c06b6c16135b46900ca64e073f5219954abbc","witness":"python3 tests/test-validation-tools.py SelectorAgreementTest"}
  - {"condition_sha256":"sha256:bc35fe3a943cf1a22fbe5b0aefe107c4b9ed5b83595efb9762f181db1a44183d","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/validate-changes.py
  - template/.project-agent-workflow/scripts/validate-changes.py
  - tests/validation_tools/changes.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/plan_validation_commands.py
  - tests/test-validation-tools.py
  - tests/validation_tools/selector_agreement.py
  - tests/copier-update.sh
  - tests/validation_tools/plan_authoring.py
  - tests/validation_tools/worktrees.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - references/orchestration.md
  - docs/plan/checked/2026/10/16-31/518-bind-runtime-cache-fixtures-to-isolated-child.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py ValidateChangesTest
  - python3 tests/test-validation-tools.py SelectorAgreementTest
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root early selection adds the existing Copier consumer once for three known regular fixture inputs with provenance, retaining uncovered scope. Missing/symlink inputs/checks gain no execution; generic gains no root callers and formal allowlist/suites stay unchanged. Real early CLI/delivery, focused tests, exact-target review and original lint/smoke pass.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:71bf6f14c6731fe1017c0c6498e2ed3b2c33d16e06c1bcf442e23fe864af5dc6","stage":"focused","witness":"python3 tests/test-validation-tools.py ValidateChangesTest"}
checked_summary_ja: 既知のroot fixture変更に既存Copier検査を早期選択する

## Decisions

- One indivisible Tier1 ordinary/low known-input selection invariant, one acceptance and four exact product paths. Source518 is accepted, locally published and retired. Retain adopted necessity-1 Git7501/B2, canonical reviewer registry, all known/unknown consumption, eight deferred obligations and non-runnable source478. No new controller or worker adoption.
- Use only tests/copier-update.sh, tests/validation_tools/plan_authoring.py and tests/validation_tools/worktrees.py as the added caller family. The actual harness imports both fixtures. Do not expand all validation_tools, parse arbitrary caller graphs or add configuration/inventory. Filter these exact inputs through existing regular_check before existing choose.
- Choose existing tests/copier-update.sh --require-copier with existing source provenance and covers=False. Reuse command deduplication so distribution plus caller reasons still run it once. Keep unknown/unavailable paths and formal remaining validation. Do not widen central admission to dotted unittest selectors or invent an early-only permission path.
- Intentional root/template difference: only the development repository ships these fixtures and consumer. Root gets the new exact family; template gets only a relevant explanatory comment and retains generic no-root-caller behavior. Do not leak root paths or suite facts into generated code. Existing alignment checks and real generated consumers remain required.
- Extend only existing changes.py tests for the consumer-visible selection, dedup, unsafe/missing files and generic boundary. Do not assert reason wording/source layout, add mock forwarding or new test modules. Existing SelectorAgreementTest remains unchanged and no new inventory entry is needed.
- Before final review, smoke the changed early CLI in a parent-owned disposable clone of published source. Stage a known fixture mode-only change with bytes unchanged; compare old/new print-only selection on the same input, then execute new early CLI with the real Copier consumer. Keep numeric outputs, unresolved scope and full validation; remove only the owned clone.
- Targeted early Copier adds real cost, not a new uniform heavy gate. Capture early and formal execution separately; no productivity or complete-coverage claim. Run all three focused commands and original lint/smoke unchanged in the own locked environment. Diagnose a formal authoritative failure canonically before any repair.
- Main owns serial implementation and actual captures, final exact-target native independent clearance, scoped product and closing commits, normal archive and managed publication/retirement. The selector and its generic boundary share one invariant; no parallel group or new visible role tab is needed. Finished Orca tabs remain closed.
- Author in one exact direct-task checkout, publish the validated active plan before any product edits, then prepare its exact plan checkout. Keep private evidence0600 and old Validation Notes append-only. After actual publication/retirement reconcile bounded Issue15/17/34 evidence. No push, PR/merge/release, provider/account/payment change or stopped-operation retry.

## Tasks

- [x] Publish the validated bounded active plan from its exact direct-task checkout, then prepare its exact implementation checkout without reopening held sources.
- [x] Add the guarded root caller family and intentional generic comment, exercise meaningful existing-class tests and actual early CLI/real consumer smoke, then update the existing changelog.
- [x] Obtain genuine final-target independent clearance; pass all three focused commands and unchanged original lint/smoke in the own locked environment; accept the exact matching product commit.
- [x] Append proof without rewriting prior Validation Notes, complete/archive normally and commit the closing transaction. Perform later managed local source publication/retirement and evidence-scoped Issue reconciliation as separate actual actions.

## Validation Notes

- The user authorizes autonomous Issue-driven development under Orca supervision with completed scoped checks and finished role tabs closed. This is a known-caller supplement to already accepted Issue34 selection, not a new whole-Issue completion requirement or proof of improved efficiency.
- Private issue34-known-copier-callers-decision-audit.txt binds the actual before-selection/admission evidence and accepted518 source bbcf718c4db879f3fd9fbe3e40c0c68a222956e6. No new numbered plan or product change existed at feasibility discovery. The private audit is not active-plan debate.
- The previously proposed narrow unittest method is rejected by actual early admission. Before any plan existed, choose the already allowed full consumer instead; keep that refusal unchanged. No parser change, active-plan descope, new authority or budget reset is involved.
- Actual current-work after518 retirement restored accepted evidence with eight obligations, known corrections81/diagnoses8/formal reviews131/reconstructions5/requests143 and unknown history. Retain source478 unresolved/non-runnable, historical failures and external-effect boundaries.
- Root and template early selectors already differ by shipped capabilities. This task explicitly preserves that difference: root-only fixture relation, template explanatory comment, generic executable behavior unchanged. Missing mappings remain unknown and all original authoritative checks remain mandatory.

- Authoring input sha256:a9e8c2eacc333d0cdf6b8c0b0551884598cb44c4dc999e5b4b2b34841dd88f33 passed existing admission/counterpart diagnostics. Existing source declarations and the inventory loop were read directly; no registration was added. Authoring early CLI observed only git diff and retained both plan paths uncovered with the original lint/smoke still required.
- Own authoring locked original lint/smoke both0, outputs sha256:d06827f45b544d0eebaf743fbec08619e5fc81232cf012cf7a296584a4ac2a73 and sha256:3a9023de322cd48ac763004967167a9a2ca2fe454c5f62fa63d6038c96e17140. Commit a5ac0fd1d2620a5855c45262b325fba9d17d35c1 was published to exact local dev and the direct-task checkout/branch removed before implementation preparation. No network push.
- New permanent selection/safety tests against unchanged production selection exposed four missing-feature assertions, actual1, sha256:b64ff7ac8f5d27f5dcc5c3bdeb4111fe01303f3c25b3dc74f5289645ce80f8b2. The same two tests passed after the exact guarded mapping, actual0, sha256:b7e55d35330dac9584dcb7c5d9ca4c53b8d4e4e7ee7602ad0c59078d9481f3df. These are diagnostic regression captures, not authoritative failures or generic complete coverage.
- Actual changed early CLI ran in an owned disposable local clone at published a5ac0fd1d2620a5855c45262b325fba9d17d35c1. Staging only the known fixture mode changed old/new consumer count0/1 with identical source bytes sha256:a9e009421ac1f82850e3245ee3cc99a5df31248b4d3662e4fbc204f4379dc3e0. Actual early results all0, full consumer717.923394806 seconds; status remained early_diagnostics_only, fixture uncovered, original pair still_required. Raw sha256:74aea1cd47171a0d4472da4b8577172fb3babb1a9c06584ee6f5d649ca77947d; proof sha256:40459397cdc7c11f33a6d21e961fbf8931412bb311394a1166297d6cafefbc65. Owned clone removed.
- Early output retains only consumer tails: no claim of individually observed fresh/all update markers from that report. The separate direct focused consumer retained full output and observed fresh plus all7 supported source-observation markers and final copier update test passed. No live downstream project was updated, source fixture was not rewritten and no efficiency/snapshot/full-caller guarantee follows.
- Final target sha256:d404d4ae63eaaddce874d033e96bbdfe2725f2fc8237397fac8aa054c90ce0fa, review identity sha256:e1cfafa23f615dfe943d87f73cc00e5db0420c8f7a1c78c5bbf6a4d56ae77f31. Focused ValidateChangesTest39, SelectorAgreementTest11 and unchanged full Copier all0 in the own locked environment, full group720.088327592 seconds. Outputs sha256:5f626e3b195747b3cef243aa2fab7a8c6c0640a415dbdd67169f577573f5ac86, sha256:b5890c4928c2b3c1c99e59c5239f29fd6aad58824c51507347454fc6626fbdd8 and sha256:1f7e2ac34cdd15fb8c3b33b53393ac727cefc84e8e7a00d50fb6a6284fb22773; receipt sha256:6f6bde3e9602eb5ad583103074af4e9e89c4af3422e289369de39bba6b798c82.
- Genuine native route02 returned0 in16.79 seconds and was admitted with inheritance sha256:e5e020737842768bb781c244087b833545740eab0d87206034c81c3dee9119a3. One genuine exact-target native review01 completed0 in147.57 seconds, REVIEW-VERDICT none, receipt sha256:31286d9132d5f395c93934ab436b9f463a306d3e45a0b5d5c71a87ab5a68c1c4, admitted unchanged through the canonical registry. Named configured profile is not proof of actual provider-resolved model. No new visible Orca agent tab was opened.
- Original authoritative lint/smoke both0 after independent clearance, group1617.924137222 seconds. Raw outputs sha256:3775b652113d202de585875e6d447b44371887eb089329381b7c95345e5dc11b and sha256:6465280ae378ad6481133afd90a89ffafaa6d3f76f58f4839d1cc789a5996698; receipt sha256:4b6ca4bb8d974fb3290f858154eec1d77919456490700bdacf626f6a2731c784. Root/template alignment passed within the unchanged suite; template executable behavior intentionally remains generic and no formal allowlist changed.
- Product commit29a04c3a5fdf80cede7e1039fab1440dcf0c85da accepted by canonical implementation_accepted event sha256:ce38d09c17cb872819a124c5c87ebdb8ce8268d2fcb89748a7059aa6bfce344e. Current corrections0/diagnoses0/formal reviews1/reconstructions0/requests1 add to inherited81/8/131/5/143; unknown history, eight obligations and non-runnable source478 remain. Local acceptance is not managed publication, retirement, Issue closure or external authority.
- Retain local parent preparation mistakes: one418-character decision was shortened before any input write; route01 incorrectly supplied authoring-input and was refused1 before constructing its packet, maintained review counters0, evidence sha256:9dff482df3bd40ef7fa457048d411b1a55e2a0d4136f3e3d9d4dcd63e84c3074. The documented route02 removed that invalid optional input without changing runtime/provider/account. Two repository-relative identity probes refused without an admitted diff; the later one used the tool cell's default source cwd. Set exact checkout immediately before repository-relative APIs, then resolve the actual target. These local errors are not service refusals, review clearance or formal validation attempts; no held operation was retried.
- Closing transaction marks the completed implementation tasks, preserves all prior Validation Notes bytes and uses normal completion/archive gates. Managed publication/retirement and fresh evidence-scoped Issue15/17/34 updates must occur afterward; they are not claimed complete in these pre-publication notes. No push, PR, merge, release, provider/account/payment change or controller self-adoption occurred.
