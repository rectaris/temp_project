# Complete canonical owner-return conditions with the enforced routing counterpart

status: checked
implementation_mode: parent_direct
replan_sources:
  - docs/plan/active/462-centralize-owner-return-conditions-in-existing-workflow.md
replan_contract: docs/plan/replanned/contracts/462-centralize-owner-return-conditions-in-existing-workflow.json
successor_plans:
  - docs/plan/active/463-centralize-owner-return-conditions-with-complete-routing-scope.md
inherited_acceptance_digests:
  - sha256:0fa25ac1e4aee585c191fc901d7bbe4ebd7110ec1830c13724eb22db6de78762
integration_source_ids:
  - 462
primary_invariant: Owner-return conditions have one existing normative source and checked consumers; scoped approval reuse never bypasses effect-facing gates, changes reserved adoption authority, inherits root approval into a generated project, or erases retained obligations.
task_types:
  - planning_docs
  - template_workflow
  - read_only_delegation
  - security
  - skill_authoring
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"SPEC_PLAN_WORKFLOW.md already defines Owner-approved development boundaries; root and generated plans already bind that routed source. The existing Copier core-section comparator can bind this section after its mechanical managed-path rewrite.","kind":"existing_mechanism"}
  - {"evidence":"The existing shared managed lint-plan-docs.py already serves root and generated context operations; add a read-only definition projection there, not another controller, state registry or permission evaluator.","kind":"existing_mechanism"}
  - {"evidence":"At cadb91cf7d1b1b748038760184885560c694678f the exact --print-owner-boundaries docs/agent/SPEC_PLAN_WORKFLOW.md call exits 2 with empty stdout; the retained explicit-source pre-admission capture records the unsupported argument.","kind":"reproduced_defect"}
  - {"evidence":"The adopted necessity_control_paths excludes the selected linter, root checker, Copier checker and normative prose. No adopted executable closure, schema-8 policy, backend, native input class or execution adoption pin needs a change.","kind":"existing_mechanism"}
  - {"evidence":"The existing root/generated read-only routing checker names SPEC_ORCHESTRATION.md as its enforced counterpart. The early actual check exited 1 before review/mandatory validation; add that one existing file, not a new requirement or a weakened comparator.","kind":"reproduced_defect"}
completion_conditions:
  - The existing shared plan-lint CLI projects the canonical condition definitions and exact source digest, refuses malformed or ambiguous definitions, and makes no approval or execution decision.
  - Existing root policy checks consume that source and verify references; decision reuse and native-read maintenance guidance use it rather than independent owner-return lists or blanket reapproval solely for a stopped history.
  - The root and generated owner-boundary section are enforced identical after the existing mechanical rewrite, with no inherited root owner grant and no change to native input exclusions, execution policy or adoption pin.
completion_witness_map:
  - {"condition_sha256":"sha256:1f95d2f37135a915683283e48fc49e05f8f02431795c3bb0054b8e87cec5bf51","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:fe88a767fb9f7772dae5b955045ee169cf75853c2b7bf4ddc7feec686b49a418","witness":"python3 scripts/check-root-agent-policy.py --include-holdout"}
  - {"condition_sha256":"sha256:f405f4ca62bfa9c2528193e6a094ea1f240e8d7dd436422603c196cd5442a912","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/scripts/lint-plan-docs.py
  - scripts/check-root-agent-policy.py
  - scripts/check-copier-template.py
  - references/orchestration.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - template/.project-agent-workflow/docs/agent/SPEC_DECISION_AUDIT.md
  - .codex/skills/decision-audit/references/implementation-preflight.md
  - template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md
  - tests/validation_tools/plan.py
  - CHANGELOG.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
preservation_scope:
  - none
context_files:
  - docs/plan/checked/2026/10/16-31/460-connect-skills-to-adopted-current-work.md
  - docs/plan/checked/2026/10/16-31/461-remove-obsolete-skill-ui-smoke-wording.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - references/orchestration.md
  - .agents/skills/capability-delegate/SKILL.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-root-agent-policy.py --include-holdout
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Complete the canonical owner-return source and existing read-only/reference consumers on root, generated and updated projects, preserving scoped authority, exclusions, stops, reserved adoption, independent review and mandatory validation; retain every later Issue40 obligation.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:0fa25ac1e4aee585c191fc901d7bbe4ebd7110ec1830c13724eb22db6de78762","authoritative_only_reason":"Generated/update compatibility and preservation span the unchanged consumer suite; focused CLI, routing and alignment preflights establish only their named predicates, not the full consumer guarantee.","stage":"authoritative","witness":"tests/smoke.sh"}
integration_gates:
  - Retain source462 acceptance and mandatory validation exactly through its one schema4 contract; complete the whole promoted parent-direct product and its existing consumer proof, not only lifecycle metadata.
checked_summary_ja: 所有者へ戻す条件を、配布規範を含む正確な範囲で完成させる

## Decisions

- Use the existing Owner-approved development boundaries section as the sole condition-definition source. Store one machine-readable definition block there; prose and skill references point to it rather than maintaining another allowlist. Several changed conditions may apply; missing facts and actual refusals are not new owner-return conditions.
- Use the sealed condition referents requirement_or_acceptance_change, protection_or_guarantee_change, authority_or_effect_expansion and reserved_or_delegation_change. Keep personal/confidential data and validation guarantees, license/contract and public commitments, other responsible owners and unresolved instruction conflicts covered without an open-ended importance exception.
- Add an explicit-source --print-owner-boundaries SPEC read-only mode to the existing shared lint-plan-docs.py. Expose definitions and exact source digest, never approval, semantic diff classification or a substitute receipt. Reuse that actual CLI in the root checker and the existing core-section comparator for root/template alignment.
- Replace independent decision-reuse return lists and incidental wording pins with canonical references and actual source/shape/reference checks. Preserve existing scenario checks and every scope, independent review, mandatory validation, external-service, managed-worktree and publication gate.
- Use the current owner instruction, not this candidate, as authority for already accepted native skill Markdown and limited UI reads in this development directive. Equivalent read-mechanism maintenance may be used only within that existing delegated scope after exact accepted version, independent review and mandatory validation evidence are recorded through existing records. Keep all excluded input classes and explicit task-authorized parent selection unchanged.
- Keep separately reserved production and execution-controller adoption with the owner. Do not alter delegation-policy.json, schema-8 control, controller pin 60761972217e4aa8686213d2fa00bef02d474fe6, native backend/profile/model configuration, registry or historical ledgers. Generated guidance grants no root owner approval to consumers.
- Treat this as Issue40 unit 1 only. Preserve its complete issue requirements and twelve acceptance items; formal file-addition revision, actual-diff/operation matching, false evidence/TOCTOU cases, cross-session approval recovery and burden observations remain explicit later obligations, not a prerequisite for independent #34/#35/#37 work.
- Implement serial parent-direct under adopted necessity-1. Bind genuine final-target native independent review and unchanged focused/mandatory results through the existing execution ledger and canonical reviewer registry. Do not infer named-profile execution or provider-resolved model identity.
- Promote all twelve existing dirty product paths byte-unchanged to this single parent-direct successor, add only the enforced existing SPEC_ORCHESTRATION.md counterpart, and preserve source462, every prior ledger and the exact original acceptance. Use shared ID reservation and normal retained-worktree publication; no stash, reset, product commit or stop bypass.

## Tasks

- [x] Implement the single canonical owner-return definition, explicit-source shared CLI and actual root/template/reference enforcement within the exact declared paths.
- [x] Connect the existing decision-audit/preflight and native-read maintenance guidance to that definition without changing actual refusal, exclusion, execution, owner-reservation or publication boundaries.
- [x] Exercise actual root, generated and Copier-updated consumers with normal and malformed/ambiguous sources and retained project-owned state; obtain genuine exact-target independent review and pass every declared focused and unchanged authoritative command.
- [x] Record exact accepted scope, evidence and remaining Issue40 obligations, commit the product, complete/archive through existing lifecycle operations, and managed-publish locally with the exact task worktree and temporary branch retired.

## Validation Notes

- Owner authority is the current instruction after Issue32 completion, not any candidate policy. It delegates same-boundary implementation, necessary files, formal revision, verification/review/correction/local publication and same-scope equivalent accepted read maintenance. It reserves changed requirements/safety/effects, new information/destinations/rights/cost/contracts/publication and separately reserved production/controller adoption.
- Issue40 latest source is 2026-10-16T08:42:50Z, retained under the exact author task at .agent-artifacts/issue40-owner-boundaries/issue40-latest.json. Decision audit and sealed advisory referent contract are outside numbered plans. Existing current-work restored accepted460 and next authorized work after cadb91c; deferred425/438/442/443/445/446/448/447/449 remain unchanged.
- The installed checker proves that root references/orchestration.md has an exact generated Read-only capability routing counterpart in template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md. Source462 omitted that existing path; its early refusal, stopped state and candidate are retained. Correct the feasibility/scope error without changing requirements, acceptance, safety, authoritative validation commands or external authority. Use the existing full test-validation-tools entrypoint because reconstruction correctly refuses its individual selector; do not broaden the command grammar.
- Use actual Copier copy/update and installed CLI probes in disposable consumers before final acceptance. Read the whole existing migration guardian before a v1.4.5 migration operation; do not repair installed output or weaken protection, source freshness, managed/project ownership or mandatory checks.
- This unit does not establish the remaining Issue40 tests for two-file scope revision, semantic/actual-operation authorization, TOCTOU, cross-session approval persistence or comparative burden. Keep original requirements and acceptance items available rather than reclassifying them as passed, removed or optional.
- Preserve original stopped454 and460 ledgers, candidates, receipts, known failures, observations and unknown historical consumption. The accepted native input mechanism remains f28a272447ed87312588b8292aa3620f644012bd; this unit changes its guidance, not its read classes or executable implementation.
- Source462 stopped via the adopted scope_drift event before any formal product review or authoritative validation. The first CLI/counterexample preflights passed but do not establish product acceptance. The current owner explicitly delegates necessary files and formal plan revision; the schema4 owner quotation records those words, not candidate authority. Remaining Issue40 obligations stay unmet as recorded.
- Product9520d69ad3d6de7edabc310ef7cfe00cef65a462 was accepted through the existing schema8 implementation_accepted event for exact target sha256:2213d91256945038a02d1c3df531a40f0699578e7f7a25660d893e208f85f787. The thirteen-file scope, original acceptance, invariant, owner reservation and mandatory commands stayed unchanged. The lifecycle/publication checkbox is provisional metadata for this one normal closing transaction; no success report is permitted until managed publication confirms the exact worktree and temporary branch absent.
- Actual runtime proof includes root CLI projection, fresh Copier copy, generated-wrapper update, installed positive and malformed/duplicate/fenced/Setext/nested-example refusals, same-ref idempotence, unchanged product/discovery bridge/project policy/plan bytes, and fresh seeds with no inherited owner or controller adoption. Final isolated sourcef4447af693c65dd1c00681536567f84a4d7ab14b matched every current admitted source digest. Consumer proof and all sixteen successful compatibility commands are retained in .agent-artifacts/issue40-owner-boundaries/consumer-smoke-v6.json and consumer-verification-v6/verification-manifest.json; triage is verified/all_checks_passed, owner none, retry never. No live downstream update was performed.
- Parent implemented serially. Native deep_review helpers had empty write scope. Six actual runtime review requests and five formally admitted results are retained; the third request read two unselected but already authorized-class skill bodies and was rejected, never retroactively admitted. Later requests selected those sources normally. Earlier Medium findings received actual before/after probes and in-scope correction; old verdicts, request consumption and diagnostics remain. The last fresh noninteractive reviewer returned REVIEW-VERDICT: none on the entire exact target. Its session digest is sha256:6b12ce4e100edb2128ecd1bd5a254adacccd9ab09212ce79e56bf247d84bc0ad, observed turn-zero hook digest sha256:f2c664672a8226a9159919bd9657adca753d44de7aeeb57f6c026bc0c353e572. Named-profile execution and provider-resolved model execution remain not_observed. Parent inspected source scope, preserved limitations and admitted only the actual clearing receipt through the canonical reviewer registry.
- Every declared focused command passed on that target: python3 tests/test-validation-tools.py (output sha256:353ee239914870ffdb2e5d32f062c2f3e5efa4c55f2d0b24318a9b7e1cb1603f), python3 scripts/check-root-agent-policy.py --include-holdout (sha256:2fe65eda9247b161b9452ca87e7fe302cc375d2528db5a8ea4014e4cabfcf550), and python3 scripts/check-copier-template.py (sha256:cda00fe8e60651d79f439b56526fcb8b5c783f002912346267f1d1212389d5b3). The additional routed python3 scripts/validate-changes.py --all passed separately and substitutes for no declared command.
- Both unchanged authoritative commands passed in this exact worktree's observed .venv through uv run --locked, with TMPDIR=/var/tmp: scripts/lint-project-workflow.sh (output sha256:ea600ed18690a676fe031c4e1417b2aa35c4af3c98713a89cd0c25148d45baae) and tests/smoke.sh (sha256:8c3a8c7ba81ebc09a1cc08722a346cbc32e237533562cd6a8f270ae6c5c26585). Parent-owned external captures bind this genesis, target, declared order and actual zero statuses. Expected negative-fixture messages and smoke fixture environment warnings were retained, not suppressed or relabelled as failures.
- Stopped454, stopped460 and source462 execution-pointer digests remain respectively6148990af19a98d7dafaafdb313c864f3e8afe7b9ecc270125e8bcb0f88e7ab8,1f8e8a0b8ecb70ca0f0143fa7de46b77c558971e81ba78eea836ee25acbdb658 and47027c8e44140dda4a3d9a132ef1c24ee912d4401380aef98fedde212d3e0b1f. Their candidates, correction records and retained stashes were not reopened, overwritten or dropped. Source462 remains replanned, not checked.
- This closes only Issue40 unit1. Every original Issue40 requirement and twelve acceptance items remains available at its retained exact source; formal necessary-file revision cases, semantic actual-diff/effect matching, false-evidence/TOCTOU cases, cross-session approval restoration and comparative burden observations remain unmet obligations for later admitted work. They are neither discarded nor prerequisites for independently startable34/35/37. Execution-controller/production adoption remains separately reserved; no adopted policy JSON, pin, input class, registry/backend/profile setting, payment or remote publication authority changed.
- Own temporary scripts were removed after smoke proof; actual prompts, captures, manifests, failed provisional inputs, custody and review evidence remain local. The required reusable observation about final successor reservation after the last authoring check is a local template-feedback draft only, with template revision and generic attribution explicitly unknown. No feedback record was persisted through this product task, and no push, PR, merge, release, external link or public URL change occurred.
