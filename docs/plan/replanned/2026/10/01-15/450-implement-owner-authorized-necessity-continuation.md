# Implement owner-authorized necessity-based continuation and current-work recovery

status: replanned
task_types:
  - planning_docs
  - template_workflow
  - security
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Existing controller owns private locked hash-chained state, exact native review/runtime/registry verification, source/plan identity, and parent-direct diff capture; schema8 dispatch can reuse these without changing schema6/7.","kind":"existing_mechanism"}
  - {"evidence":"Append-only reviewer/continuation registries already have bounded per-record JSONL and no aggregate event ceiling. Reuse their private-file/durable append pattern for execution journal plus bounded projection.","kind":"existing_mechanism"}
  - {"evidence":"Existing semantic advisory is dispatched for SessionStart startup/resume and PostCompact; root/generated controller can expose the same read-only current-work projection without a new hook or transcript loader.","kind":"existing_mechanism"}
  - {"evidence":"Owner explicitly retired old repetition limits for forthcoming development. Accepted policy transaction permits plan-bound parent-direct first implementation with actual independent review and unchanged lint/smoke.","kind":"existing_mechanism"}
completion_conditions:
  - Explicit published owner policy selects native schema8 parent-direct execution without review, correction, diagnosis or reconstruction repetition ceilings; schemas6/7 and stopped historical bytes keep their original verification.
  - A bounded projection and private append-only journal retain cumulative events beyond64 and128KiB without a history quota; interrupted publication recovers the same journal leaf, while malformed or truncated tails and swapped identities refuse.
  - Prospective native schema2 receipts bind genesis, policy and current target with sequential unbounded review rounds; actual runtime turn-zero, tool count, verdict and canonical reviewer uniqueness remain enforced.
  - High/Medium findings block acceptance but do not count as actual corrections; each corrective decision binds its cause, strategy, invariant, observed progress and unchanged authority, with no blind count-only continuation.
  - Completion and archive require latest exact-current clearing review plus actual passing focused and full declared command captures; failed attempts remain retained and relevant target changes invalidate success.
  - Conversation-free startup and resume through the existing advisory restore current requirements, authority, policy, findings, cumulative observations, unknown effects and next action; missing, stale or contradictory state cannot expand authority.
  - Root/generated entrypoints stay aligned; Copier seeds no owner authorization and preserves project-owned adopted policy and product/history/validation on update.
completion_witness_map:
  - {"condition_sha256":"sha256:0743c6b4397557d17880a07377eb2404f7fc461d75d8dfa6a89e8c861d10fbe7","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:7123324b579749e4419aeb43e7aa407e9f40525e7c7bbbca48d16218072d1c2a","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:3b7db1c6c88ee6c70c197c3ed07ad9df792fc53e37362c55bfedca3cbef0c7e0","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:35a84b0b087e5c5a0636ebce8387d0637d534e47acc917232deb2728ea3242c8","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:9ea7c30715ba4eefcafa7361e7d69c34d82127e6844d563e7a329c93635b6162","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:f79b75a66d93e18ecf2864a8ce50d1459f13eb847eef141e45cb937534868f30","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:65377224b702cb448521acdb3b559326c2c2629be9b3c581fe6c8b26be51dfdd","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - .project-agent-workflow/hooks/semantic_guard_advisory.py
  - template/.project-agent-workflow/hooks/semantic_guard_advisory.py
  - docs/agent/delegation-policy.json
  - template/docs/agent/delegation-policy.json.jinja
  - tests/test-plan-execution-state.py
  - tests/hooks/semantic.py
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/spec-index.yaml
  - template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/copier-update.sh
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - references/orchestration.md
  - docs/plan/active/448-implement-issue18-shared-execution-control.md
  - docs/plan/active/449-connect-bounded-read-only-execution-evidence.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - python3 tests/test-hooks.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Explicit published owner policy selects native schema8 parent-direct execution without review, correction, diagnosis or reconstruction repetition ceilings; schemas6/7 and stopped historical bytes keep their original verification.
  - A bounded projection and private append-only journal retain cumulative events beyond64 and128KiB without a history quota; interrupted publication recovers the same journal leaf, while malformed or truncated tails and swapped identities refuse.
  - Prospective native schema2 receipts bind genesis, policy and current target with sequential unbounded review rounds; actual runtime turn-zero, tool count, verdict and canonical reviewer uniqueness remain enforced.
  - High/Medium findings block acceptance but do not count as actual corrections; each corrective decision binds its cause, strategy, invariant, observed progress and unchanged authority, with no blind count-only continuation.
  - Completion and archive require latest exact-current clearing review plus actual passing focused and full declared command captures; failed attempts remain retained and relevant target changes invalidate success.
  - Conversation-free startup and resume through the existing advisory restore current requirements, authority, policy, findings, cumulative observations, unknown effects and next action; missing, stale or contradictory state cannot expand authority.
  - Root/generated entrypoints stay aligned; Copier seeds no owner authorization and preserves project-owned adopted policy and product/history/validation on update.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:0743c6b4397557d17880a07377eb2404f7fc461d75d8dfa6a89e8c861d10fbe7","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:7123324b579749e4419aeb43e7aa407e9f40525e7c7bbbca48d16218072d1c2a","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:3b7db1c6c88ee6c70c197c3ed07ad9df792fc53e37362c55bfedca3cbef0c7e0","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:35a84b0b087e5c5a0636ebce8387d0637d534e47acc917232deb2728ea3242c8","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:9ea7c30715ba4eefcafa7361e7d69c34d82127e6844d563e7a329c93635b6162","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:f79b75a66d93e18ecf2864a8ce50d1459f13eb847eef141e45cb937534868f30","stage":"focused","witness":"python3 tests/test-hooks.py"}
  - {"acceptance_sha256":"sha256:65377224b702cb448521acdb3b559326c2c2629be9b3c581fe6c8b26be51dfdd","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
primary_invariant: preserve the complete coupled source acceptance baseline
replan_sources:
  - docs/plan/active/450-implement-owner-authorized-necessity-continuation.md
replan_contract: docs/plan/replanned/contracts/450-necessity-import-history-reconstruction.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/451-complete-necessity-continuation-import-and-history-boundaries.md
inherited_acceptance_digests:
  - sha256:0743c6b4397557d17880a07377eb2404f7fc461d75d8dfa6a89e8c861d10fbe7
  - sha256:7123324b579749e4419aeb43e7aa407e9f40525e7c7bbbca48d16218072d1c2a
  - sha256:3b7db1c6c88ee6c70c197c3ed07ad9df792fc53e37362c55bfedca3cbef0c7e0
  - sha256:35a84b0b087e5c5a0636ebce8387d0637d534e47acc917232deb2728ea3242c8
  - sha256:9ea7c30715ba4eefcafa7361e7d69c34d82127e6844d563e7a329c93635b6162
  - sha256:f79b75a66d93e18ecf2864a8ce50d1459f13eb847eef141e45cb937534868f30
  - sha256:65377224b702cb448521acdb3b559326c2c2629be9b3c581fe6c8b26be51dfdd
checked_summary_ja: 回数制限を使わない継続判断と、会話に依存しない現在の作業状態の復元を実装する

## Decisions

- Use versioned schema8 native parent-direct dispatch in the existing execution controller. Keep old schema6/7 readers, finite historical exceptions and all stopped raw records unchanged.
- Use the existing append-only private JSONL pattern with bounded current projection and exact crash reconciliation; no aggregate journal/event ceiling or ever-growing projection field.
- No new candidate or grouped authority is introduced: prospective implementation uses serial parent-direct execution. Existing sandbox confinement, group ownership and historical quotas remain unchanged, never reused as prospective execution ceilings.
- Native receipt schema2 binds policy/genesis and supports sequential positive rounds; preserve actual runtime identity/inheritance/tool/verdict and canonical reviewer registry.
- Owner-approved first implementation uses published policy and the existing task-bound worktree/plan-authoring/Git/publication path with parent-owned real evidence; candidate code only runs in declared offline fixtures before exact-target independent acceptance.
- Root project-owned delegation-policy records actual owner instruction and exact adopted version; generated seed has no owner authorization and cannot grant it through template distribution.
- Keep substantive merge and exact operational adoption separate. No new payment, credential installation, provider destination, old-run reopening, source requirement deletion or independent historical finding clearance.

## Tasks

- [ ] Bind exact adopted policy, owner instruction, source, scope and preserved historical references in parent-owned evidence before product effects.
- [ ] Implement schema8 state admission, bounded journal/projection, incremental transition folding and actual cause/strategy-based corrective accounting through existing CLI.
- [ ] Implement prospective native receipt2 and existing runtime/registry checks, latest clearing target review and actual full/focused command validation captures.
- [ ] Expose one bounded read-only current-work projection and integrate existing startup/resume advisory; preserve referent diagnostics, nonblocking Stop and actual effect-facing rechecks.
- [ ] Register root/generated code and project-owned policy seed; add consumer-visible root/generated event, crash, authority, receipt and recovery regressions while leaving legacy behavior cases intact.
- [ ] Smoke actual changed CLI and conversation-free startup on disposable declared fixtures; obtain real independent exact-target review, run every unchanged mandatory command in the task locked environment, and record actual results.
- [ ] Update mirrored operational guidance and changelog after behavior proof, complete/archive and managed-publish only accepted scope. Do not claim remote merge, release or operational adoption.

## Validation Notes

- Owner verbatim: 旧回数制限は必要ないので新仕様で進めて良い。 Current directly received message; provider message identifier not_observed. Issue18 updated and read back with preserved historical body.
- Main selected parent-direct implementation to keep new execution control distinct from legacy stopped runs and unmodified candidate/group historical mechanisms. SDK research is advisory, not actual native receipt or operational adoption.
- Source policy adoption commit ad064d24ecd0e9d99347b2314d17fbbb564f7c30 passed independent policy assessment and unchanged locked lint/smoke. Policy adoption is not product or operational acceptance.
