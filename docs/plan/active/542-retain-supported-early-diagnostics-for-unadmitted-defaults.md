# Retain supported early diagnostics when a default command is not admitted

status: in_progress
primary_invariant: Early diagnostics execute only admitted existing checks; unsupported defaults remain explicit uncovered work and never weaken declared validation or grant acceptance.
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
  - {"evidence":"At source487f1eb2, actual run_early for the existing checkpoint-recovery batch.py returned refused_command exit1 before any command, because root is_python_compile excludes evals. Policy-path selection succeeded.","kind":"reproduced_defect"}
  - {"evidence":"Both early selectors already keep per-command selection reasons and uncovered paths. Reuse their unchanged validator and availability checks per default command; retain final run_early admission and normal-mode failure.","kind":"existing_mechanism"}
completion_conditions:
  - Early selection retains safe admitted diagnostics when an existing root evaluation fixture produces a non-admitted default command, reporting the omitted command and uncovered paths without executing it.
  - Actual root and generated CLI consumers preserve normal diagnostics, unavailable-input safety, non-early refusal and declared full validation; no parser, adopted controller, permissions or acceptance authority changes.
  - Fresh and supported Copier update consumers preserve project-owned code, policy, configuration, history and validation while carrying the changed diagnostic behavior.
completion_witness_map:
  - {"condition_sha256":"sha256:8cb6bfbf4c7fba8af116b24d57f8f750535bfe80c19964b86228e9343ad4e027","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:e0ec718ce9720f8182dc440a0376c082e35fd23334071121e962412baa959301","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:1f47ff8dc8b5e4f05dec6ceae5a5bdf9e13f23323cecf14853f3fdf1e4552ad3","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/validate-changes.py
  - template/.project-agent-workflow/scripts/validate-changes.py
  - tests/validation_tools/changes.py
  - .codex/skills/decision-audit/references/implementation-preflight.md
  - template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md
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
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Complete Issue34 early-selection handling for non-admitted default diagnostics: report omissions and uncovered scope, run only safe admitted existing checks, preserve non-early refusal and all formal validation, and confirm root/generated plus fresh/update consumers without claiming efficiency improvement.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:6ebf37c67f2ac70cff37e7e789cd48991a490dd6e1577353fbfca4f70e6377f1","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: 許可対象外の既定検査を明示し、安全な早期検査と正式検証を保持する。

## Decisions

- Use serial parent-direct necessity-1 and the unchanged adopted controller. The Orca development orchestrator and its source helpers have empty write scope; main owns admission, product changes, native review receipt, validation, commit and local publication.
- Classify as Tier1 with one acceptance: bounded diagnostic selection and regression changes preserve security, formal validation and external-effect authority. Do not change either command parser, execution control, registry or existing stopped execution.
- In early selection only, test each default argv with the unchanged existing validator. Retain non-admitted argv as selected=false with the failure reason and uncovered input scope, then keep other safe admitted commands. Preserve final validation and all non-early behavior.
- Reuse existing changes regression classes and installed Copier consumer registration, adding consumer-visible normal/refusal coverage rather than a second selector, allowlist or generic validator.
- Mirror only the existing selector and operational-guide counterparts; add no inventory paths, parser relaxation, runtime dependency or model call.
- Complete by managed local dev publication, not GitHub code publication. After exact product acceptance and task retirement, update only proven Issue34/17 scope under the current explicit issue-update authorization; close an issue only when every original condition is evidenced.
- Keep effect measurement separate from product validation; safe selection or fixture success alone proves no reduction of human time, model latency or total maintenance burden.

## Tasks

- [ ] Verify current maintained acceptance, unchanged scope/adopted closure and actual normal/refusal behavior before product admission; publish this checked plan first.
- [ ] Implement per-default early admission in the exact mirrored selectors, preserving unsupported/unavailable reasons, uncovered scope, existing checks and unchanged non-early refusal.
- [ ] Add deterministic actual CLI regressions to the existing change-selection domain and exercise root/generated plus supported fresh/update consumers without changing validation authority.
- [ ] Obtain genuine exact-target independent native clearance, run every declared focused and unchanged own-locked mandatory command, and accept only the matching exact-scope product commit.
- [ ] After smoke evidence, update mirrored operational guidance and changelog; finish ordinary completion/archive and managed local publication with exact worktree/branch removal.
- [ ] Prepare evidence-bound Issue34/17 update text and the Orca next-goal handoff for the parent to execute after managed local publication; preserve remaining conditions and old stops without claiming whole-Issue completion.

## Validation Notes

- Owner current directive: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。
- The owner additionally explicitly requests Orca orchestration, completed-agent tab closure, evidence-bound Issue checklist updates/closure and autonomous next-goal development. No remote code push, release, payment, account change or controller adoption is inferred.
- Investigation source487f1eb2; current-work returned accepted541, no current hold/review/correction/failure and next_action select_next_authorized_requirement. Retained521/478 remain non-runnable; unknown historical consumption remains true.
- Prior investigation reproduced the evals py_compile omission and normal policy-path selection through actual run_early. This is diagnostic feasibility, not a focused/authoritative product witness.
- Decision audit is retained outside active plans under .agent-artifacts/issue34/decision-audit.md. External outer transcript and main-session hook sources are not ingested; actual native session manifests and command captures remain separate sources.
- Authoring-only mandatory checks passed in this task checkout's own locked environment: scripts/lint-project-workflow.sh exit0 in1880.749s, output sha256:63c894c7d2ae0fdca315d0832e2188b80dde371b9e0bb231be1bb6eb44c35271; tests/smoke.sh exit0 in148.595s, output sha256:669db4e93a63c74eb04640bc06e418f5e957c9d53093351e332a92f1a90f0c5b. Exact captures remain under .agent-artifacts/issue34/authoring-validation. These results grant no product validation or acceptance.
- Orca run run_aa28c3cb8e9f source coordinator task117d0c8aee11 completed read-only A/B investigations; main accepted the unchanged-parser boundary and grouped-command limitation after source checks. No nested helper started because the installed Orca route did not expose the resolved native profiles. Its completed terminal was explicitly closed with ptyKilled true. Product admission and final judgment remain main-owned.
