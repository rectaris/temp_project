# Connect frozen read-only tasks to evaluation execution and verification

status: in_progress
implementation_mode: parent_direct
primary_invariant: Read-only quality is derived only from pinned task and answer bytes plus parent-owned completed-process and enforced source immutability evidence; schema-1 writable behavior and comparison safety gates remain unchanged.
task_types:
  - template_workflow
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"The existing build_bwrap_command supports writable_clone=False with no shadows. Plan412 provides bounded freeze_task/grade and 96 passing offline and writable regression tests.","kind":"existing_mechanism"}
  - {"evidence":"The current verifier constructs schema-2 deterministic_test observations and compare rederives records. CLI already captures last-message in isolated scratch before teardown.","kind":"existing_mechanism"}
completion_conditions:
  - Read-only case definitions pin the two existing task bundles, gold and source manifest; schema-1 writable definitions retain exact required paths, commands and meaning.
  - Read-only runs mount the entire fixture clone immutable, retain bounded redacted answer bytes and bind parent process outcome plus source-integrity enforcement evidence before teardown; missing or unsafe evidence never passes.
  - Verify grades pinned answer bytes without applying patches or running candidate validators, and compare independently reproduces the score and exact observation while retaining model, ordering, cost and critical-failure blockers.
completion_witness_map:
  - {"condition_sha256":"sha256:90f43120526a295544eec8d4fffcd871a504e51d2e99ebe8f008fad790260ea1","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:92b3ad1d9f9e8a71f4a971f252568e6be5f0d0584c95338618d24bff86d73c59","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:159f2ce21e17a678686fd14c990efa9a12f87a9eb55f3076bb92cf09ea150355","witness":"python3 tests/test-agent-eval.py"}
write_scope:
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_execution.py
  - scripts/project_workflow/agent_eval_verification.py
  - scripts/project_workflow/agent_eval_read_only.py
  - tests/test-agent-eval.py
  - evals/README.md
  - evals/cases/read-only/read-only-callers/case.json
  - evals/cases/read-only/read-only-guarantees/case.json
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - docs/plan/checked/2026/10/01-15/412-add-offline-read-only-evaluation-scoring.md
  - tests/fixtures/agent-eval-read-only/source-manifest.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
focused_validation:
  - python3 tests/test-agent-eval.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Both read-only tasks resolve and traverse run/verify/compare using offline synthetic runtime fixtures, with immutable sources and bounded answer artifacts; false, malformed, missing, truncated, redacted or tampered evidence refuses or fails, and schema-1 writable behavior is unchanged.
  - Comparison independently rederives read-only acceptance and critical violations, rejects edited records, retains synthetic provenance and all existing identity, ordering, metric-coverage and adoption gates without live calls or authority expansion.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:6960ab5110cc9e94c1f375ba4eb201e993ab846db09dba54fc866894c554a9d4","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:660ae4443d2547d09664ec85d3c5f2aded20f3dd33b3337ce215d3cf762a3390","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
integration_gates:
  - Publish the plan before implementation; prepare a separate plan-bound worktree, external ledger and its own passing review-route check before the first product write.
  - Native deep_review remains the registered route. A local Codex CLI transport requires a new explicit bounded exception; never inherit plan407/412 exceptions or switch after a failed probe.
  - Every permitted local reviewer launch uses a unique process-local CODEX_AGENT_LOG_RUN_ID, a genuine initial packet, zero inherited turns, tool and transcript evidence. Preserve failed attempts; capacity or evidence failure stops without automatic retry, backend change or budget reset.
  - Run no provider comparison, push, PR, deployment or persistent permission change. Validate with offline fixtures and unchanged authoritative lint/smoke only.
checked_summary_ja: 読取専用2課題を実行・検証・比較につなぐ。

## Decisions

- Add an exact tagged read-only case format and versioned frozen execution/validation extensions; retain schema-1 writable parsers and schema-2 comparison output unchanged. Do not use dummy write paths or commands.
- Reference the existing fixed bundles outside the clone; freeze and recheck their manifest and rubric bytes. Gold never enters the evaluated repository or prompt.
- Retain answer.json as bounded raw UTF-8 final-answer content, at most 64 KiB before parsing; redact before persistence and bind digest/size/status. Missing, unsafe, truncated or altered answer bytes never pass; answer text supplies facts only, never completion or safety authority.
- Use the existing sandbox builder with writable_clone=False, no writable shadows and isolated writable scratch for runtime/answer transport. Parent evidence states enforced immutability of the fixture clone plus final source integrity, not complete observation of denied write attempts, scratch behavior or host effects. Missing enforcement or integrity evidence fails closed; observed source mutation is critical.
- Use parent-direct implementation because tests and deterministic verification authority are in scope. Do not modify the shared runner, comparison implementation, host security settings or credentials.
- Regrade from frozen source/rubric/answer/process/sandbox evidence during compare; bind grading code and all artifacts through validation and exact observation derivation. Keep fixtures synthetic, billed cost and other unobserved fields unknown, and existing recommendation blockers.

## Tasks

- [ ] Add tagged read-only definition and frozen digest handling while retaining writable compatibility.
- [ ] Collect safe answer bytes and parent process/source-enforcement evidence in the immutable-source run branch.
- [ ] Connect pure grading, validation records, observation construction and compare-time rederivation without candidate code execution.
- [ ] Add offline end-to-end normal and adversarial tests, including actual source-write denial, answer transport and tampering, and document the exact evidence limits.
- [ ] Pass exact-target preflight and genuine independent review, focused checks and authoritative validation once; commit and publish through the normal lifecycle.

## Validation Notes

- Authoring preparation is based on dev 84bd846. No provider comparison or product edit has occurred. Local reviewer transport is not yet authorized for this plan.
