# Materialize parent held control authority

status: checked
implementation_mode: parent_direct
primary_invariant: Only verified accepted-baseline control bytes may be selected as supported-entrypoint authority, and no candidate or missing bundle grants member editing.
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
task_types:
  - planning_docs
  - template_workflow
  - security
  - task_worktrees
feasibility_evidence:
  - {"kind":"existing_mechanism","evidence":"Existing Git blob materialization, nofollow owned readers, atomic intents and bwrap builder are present; local materialization and command-approved non-LLM fixed hook execution succeeded; native-agent registration and tool-provider admission remain separately gated."}
  - {"kind":"existing_mechanism","evidence":"Stopped candidate diff SHA-256 9c071c76bdedea73c03138fd548b25ea00ce2758f8c4d7593db1ebd73cbf3679 and 21 exact dirty product paths are retained; no candidate authority has been accepted."}
completion_conditions:
  - Materialize one explicit accepted-commit inventory with owned nofollow single-link manifest and atomic same-operation intent; verify every blob, path, schema, repository binding and manifest digest before use and recovery.
  - Launchers and Python import resolution use the bundle and sanitized interpreter environment; no member file, hook registration, sys.path candidate, policy selector or current-working-directory module may replace a running authority input.
  - No host permission or credential change occurs implicitly; a missing immutable member-excluded hook/gateway capability blocks write admission, and command-approved namespace and fixed-hook fixture evidence is retained without treating it as proof of native-agent hook precedence or unattended permission.
  - Bundle updates use the old installed serial acceptance path and preserve old-run bundle identity, stopped records and rollback/recovery inputs; candidate bundles cannot authorize their own implementation.
completion_witness_map:
  - {"condition_sha256":"sha256:8d3d667098484348f56f14edd5b743963eb5f9eec0650b4d90b3e9c8d9ff4514","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:38fdea153c2b79c96ea7ec1639a5761e39e3a6d389078113ffc24ea319f298e9","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:3b4e2bfca938a86c109f1d967b574166ea9ca2d1cdb6b48d5fb8e2afc63e77d3","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:2610b1734320975858455f7a34ffb43d5070cefddb0a06fe525697d691f8da7c","witness":"python3 tests/test-validation-tools.py"}
write_scope:
  - scripts/parent-authority.py
  - template/.project-agent-workflow/scripts/parent-authority.py
  - scripts/project_workflow/parent_authority.py
  - template/.project-agent-workflow/scripts/parent_authority.py
  - tests/validation_tools/parent_authority.py
  - tests/test-validation-tools.py
  - scripts/project_workflow/copier_inventory.py
preservation_scope:
  - none
context_files:
  - docs/agent/SPEC_GIT_RETIREMENT.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - A parent materializes and verifies a repository-bound accepted control bundle from exact Git blobs; foreign, candidate, divergent or missing authority refuses without replacing its evidence.
  - The bundle launch contract selects only its fixed executable/import/config inventory and requires a verified member-excluded entrypoint before enabling any member edit; existing workflows are unchanged while that capability is absent.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:bc675635fecc479318e65be224e797d964a8f573c19167484b0da4d16f040234","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:2efb70d0e1746b29d3f227651987181f598ee23f2a01318853186cf8def57cfb","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
integration_gates:
  - This is design/implementation planning only; do not start any model or formal review until the main owner admits a specific allowed future execution route and finite totals; preserve all historical spent slots.
  - Use old installed serial authority for this implementation; none of the new bundle, snapshot or delegation code authorizes its own acceptance.
  - The outer-sandbox bwrap refusal, command-approved successful probes and still-unverified native hook precedence are distinguished; no native-agent admission or host/credential/config change is inferred from the non-LLM fixture.
checked_summary_ja: 親が保持する固定版制御コードを生成して検証する。

## Implementation contract

Register the new validation_tools test domain in tests/test-validation-tools.py. Preserve existing aggregate cases and use its already admitted command as the focused witness; never weaken the command allowlist to admit this task.

Implement the accepted-baseline bundle materializer and standalone verifier as product tools, not runtime authorization for this task. Use the explicit inventory superset and existing nofollow/atomic-write patterns. Retain unfinished and foreign artifacts. The trusted bootstrap is outside every member write capability. Command-approved bwrap and a fixed-hook non-LLM fixture passed; native-agent hook registration and actual tool dispatch remain mandatory runtime gates. Do not change host settings or credentials. Public consumers are wired only in the final integration slice. Do not enroll or reopen plan430.

## Authorization and limits

Owner quotation: 提案の方針で進めて良い。
The bound context approves parent-held fixed execution plus per-member spec/validation snapshots and final-base revalidation. It does not prove host capability or authorize restarting old stopped ledgers.

## Tasks

- [x] Materialize one explicit accepted-commit inventory with owned nofollow single-link manifest and atomic same-operation intent; verify every blob, path, schema, repository binding and manifest digest before use and recovery.
- [x] Launchers and Python import resolution use the bundle and sanitized interpreter environment; no member file, hook registration, sys.path candidate, policy selector or current-working-directory module may replace a running authority input.
- [x] No host permission or credential change occurs implicitly; a missing immutable member-excluded hook/gateway capability blocks write admission, and command-approved namespace and fixed-hook fixture evidence is retained without treating it as proof of native-agent hook precedence or unattended permission.
- [x] Bundle updates use the old installed serial acceptance path and preserve old-run bundle identity, stopped records and rollback/recovery inputs; candidate bundles cannot authorize their own implementation.

## Validation Notes

- Plan authoring only. The command-reviewed non-LLM fixed-entry fixture passed four bounded cases; native Codex registration and actual tool-provider evidence remain unverified. No product execution, model launch or review budget is granted. Preserve the stopped 430 chain with eight actual launches and four actual formal executions.

- Final implementation accepted under the explicitly approved E1-E4 manual procedural exception. This record does not reopen, replace, or admit the three historical canonical reviews, their stopped ledgers, or either reviewer registry. All previous failed and unadmitted review evidence remains preserved.
- Product commit: f08ce53babc58afd0ed7bf6f1d013e70b0b05d17. The full seven-file Git patch exactly matches reviewed digest sha256:ea84243b41f7d6aa3bb65781096daf21158e17734cfd9f0f1cfb9cb6a3a9b4b6. Repair stayed in the three admitted implementation/template/domain-test paths.
- Focused witnesses: python3 tests/test-validation-tools.py passed 481 tests; python3 scripts/check-copier-template.py passed. The 43-case authority domain and the repository-configured limited Ruff check passed. An initial sandbox-only full-suite failure is retained; the unchanged target passed through ordinary escalated approval. All three focused repair cycles are spent.
- Final independent review: existing Codex/gpt-5.6-sol high, read-only, existing authentication, one fresh session, 855.132 seconds; REVIEW-VERDICT: none, with no High, Medium, or Low. Runtime model/sandbox, exact first packet, zero inherited turns, genuine hook source and external-transcript verdict were verified. Actual cumulative usage is 12 model starts and nine formal processes; no remaining model or formal slot is inferred.
- Authoritative witnesses: scripts/lint-project-workflow.sh passed; tests/smoke.sh passed, each run once for this reviewed target through the task worktree's locked environment. Existing shared authority evidence was unchanged; only fixture lock files were added.
- Current accepted evidence: /tmp/plan434-manual-recovery3-20261004/cycle3/manual-product-acceptance.json, manual-review-evidence.json, focused-escalated-results.json, authoritative-results.json and review9-findings.txt. Raw task review logs were copied byte-for-byte to preserved-task-agent-logs; preserved-log-map.json records the original-to-retained mapping before ordinary worktree cleanup.
- Native member-excluded execution and standard-library closure remain unproven; member_write_admitted and execution_authorized remain false. No host permission, credentials, backend, model comparison, push or deployment change was made. Plans 435/436 and held 437 are not started by this completion; 406 and the old 430 worktree are preserved.
