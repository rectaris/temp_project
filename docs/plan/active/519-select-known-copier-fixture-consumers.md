# Select the existing Copier consumer for its known root fixture inputs

status: in_progress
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

- [ ] Publish the validated bounded active plan from its exact direct-task checkout, then prepare its exact implementation checkout without reopening held sources.
- [ ] Add the guarded root caller family and intentional generic comment, exercise meaningful existing-class tests and actual early CLI/real consumer smoke, then update the existing changelog.
- [ ] Obtain genuine final-target independent clearance; pass all three focused commands and unchanged original lint/smoke in the own locked environment; accept the exact matching product commit.
- [ ] Append proof without rewriting prior Validation Notes, complete/archive normally and commit the closing transaction. Perform later managed local source publication/retirement and evidence-scoped Issue reconciliation as separate actual actions.

## Validation Notes

- The user authorizes autonomous Issue-driven development under Orca supervision with completed scoped checks and finished role tabs closed. This is a known-caller supplement to already accepted Issue34 selection, not a new whole-Issue completion requirement or proof of improved efficiency.
- Private issue34-known-copier-callers-decision-audit.txt binds the actual before-selection/admission evidence and accepted518 source bbcf718c4db879f3fd9fbe3e40c0c68a222956e6. No new numbered plan or product change existed at feasibility discovery. The private audit is not active-plan debate.
- The previously proposed narrow unittest method is rejected by actual early admission. Before any plan existed, choose the already allowed full consumer instead; keep that refusal unchanged. No parser change, active-plan descope, new authority or budget reset is involved.
- Actual current-work after518 retirement restored accepted evidence with eight obligations, known corrections81/diagnoses8/formal reviews131/reconstructions5/requests143 and unknown history. Retain source478 unresolved/non-runnable, historical failures and external-effect boundaries.
- Root and template early selectors already differ by shipped capabilities. This task explicitly preserves that difference: root-only fixture relation, template explanatory comment, generic executable behavior unchanged. Missing mappings remain unknown and all original authoritative checks remain mandatory.
