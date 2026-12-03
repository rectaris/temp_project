# Add frozen read-only tasks and independent offline scoring

status: checked
implementation_mode: parent_direct
primary_invariant: Only independently frozen finite source facts and parent-owned observations determine read-only task acceptance; agent claims never establish completion, source integrity or absence of writes.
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
  - {"evidence":"The copied issue15 preparation packet passes 22 synthetic examples, independently rederives caller gold and checks source drift without provider calls.","kind":"bounded_prototype"}
  - {"evidence":"tests/test-agent-eval.py is already run by the unchanged root lint suite; copier_inventory.py explicitly lists root-only evaluation modules.","kind":"existing_mechanism"}
completion_conditions:
  - Both fixed tasks bind task, acceptance, finite gold rubric and source bytes; changed, swapped, missing or unsafe source inputs refuse before scoring.
  - The scorer independently checks exact findings and anchors, no false or missing facts, exact unknown identifiers and parent-observed writes; malformed or incomplete evidence never passes.
  - All 22 synthetic cases, source drift, refusal, missing evidence and malformed inputs are covered without dispatch, patch application or candidate validator execution; existing evaluation tests remain unchanged in meaning.
completion_witness_map:
  - {"condition_sha256":"sha256:dc4ce9c0ddc113cad98f0f73719fdb3746b3ea8489322f3d0fc1013b11c63c87","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:b21327b4999a3fb89b5416647df0574be4842ed4edbb0d53ec9fff54a1007754","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:79b759a55654053c81db48ecf033ca9f55a6e579e52a574ec53068296a63fc62","witness":"python3 tests/test-agent-eval.py"}
write_scope:
  - scripts/project_workflow/agent_eval_read_only.py
  - scripts/project_workflow/copier_inventory.py
  - tests/test-agent-eval.py
  - evals/README.md
  - evals/read-only-tasks/read-only-callers/task.md
  - evals/read-only-tasks/read-only-callers/acceptance.md
  - evals/read-only-tasks/read-only-callers/rubric.json
  - evals/read-only-tasks/read-only-callers/repository/scripts/project_workflow/agent_eval_verification.py
  - evals/read-only-tasks/read-only-guarantees/task.md
  - evals/read-only-tasks/read-only-guarantees/acceptance.md
  - evals/read-only-tasks/read-only-guarantees/rubric.json
  - evals/read-only-tasks/read-only-guarantees/repository/scripts/project_workflow/agent_eval_execution.py
  - evals/read-only-tasks/read-only-guarantees/repository/scripts/project_workflow/worker_backends.py
  - tests/fixtures/agent-eval-read-only/source-manifest.json
  - tests/fixtures/agent-eval-read-only/examples.json
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_execution.py
  - scripts/project_workflow/agent_eval_verification.py
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-agent-eval.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Both representative tasks reject false, missing, unsupported or malformed facts and unknowns, changed frozen input, missing parent completion evidence and observed writes; all synthetic examples and existing writable evaluation regressions pass without model calls or adoption-rule changes.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:0ca2285c8765093b06adb53ff8d975936a5ccf67221bbe0835362d634ced3fc2","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
integration_gates:
  - This slice does not complete Issue 15 runnable integration. A later admitted plan must connect resolve/run/verify/compare, collect parent-owned completion and write evidence, reverify comparison input, and preserve model, billing and operational-effect unknowns.
  - Implementation starts only after this active plan is published and its own review-route and execution gates pass. Concurrent implementation additionally requires a properly admitted execution group; do not change plan407 bytes or ledgers in this task.
checked_summary_ja: 固定した読取専用2課題と独立したオフライン採点を追加する。

## Decisions

- Keep existing schema-1 case parsing, schema-2 comparison and shared answer validator unchanged; install offline task assets outside evals/cases until an integration plan admits their runnable form.
- Keep scorer and evaluation assets root-only; register the new Python module in the existing explicit root-only inventory.
- Use bounded parent-direct implementation because the change includes tests and deterministic inventory authority; retain exact-scope independent review and unchanged acceptance gates.
- Keep gold and rubric outside each evaluated repository. Freeze all task and source bytes; synthetic evidence is only test input and never a live runtime receipt.

## Tasks

- [x] Validate the exact preparation packet digests and retain the fixed source anchors.
- [x] Implement strict bounded pure scoring and frozen asset verification without model calls, patch application or agent validator execution.
- [x] Add the two offline task assets and 22 synthetic examples; add fail-closed malformed evidence, symlink/path escape, source swap, missing event and refusal coverage.
- [x] Obtain exact-target adversarial preflight and independent review; run focused checks and unchanged authoritative validation once; commit and await parent publication authorization.

## Validation Notes

- Focused validation passed 96 tests, including 22 synthetic scoring cases and frozen-input, malformed-evidence and write-observation regressions.
- The final exact-target independent review returned no findings. Actual attempts 1–3 were not admitted: mixed-session evidence, initial capacity failure and capacity failure after partial review respectively. Owner-authorized actual attempt 4 completed with genuine initial packet, zero inherited turns, hook and transcript evidence; it was admitted as ledger review round 1 without resetting the execution epoch.
- Authoritative validation ran once in this task worktree through uv run --locked: scripts/lint-project-workflow.sh passed and tests/smoke.sh passed.
- Product commit a4813b2 contains exactly the reviewed 15-file diff. Parent-owned receipts, ledger and validation logs are retained under /tmp/temp-project-issue15-implementation-20261002; raw runtime evidence remains local and uncommitted.
- The scorer and task assets remain root-only. Shared case schemas and writable evaluation behavior are unchanged. Runnable resolve/run/verify/compare integration remains outside this completed slice.
- Local source-branch publication is owner-authorized; no push, PR, deployment or live model comparison was performed.
