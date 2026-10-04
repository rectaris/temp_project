# Preserve exact member scope and recover interrupted parent-managed transitions

status: in_progress
implementation_mode: parent_direct
replan_sources:
  - docs/plan/active/429-admit-parent-managed-parallel-worktrees.md
replan_contract: docs/plan/replanned/contracts/429-parent-managed-scope-reconstruction.json
successor_plans:
  - docs/plan/active/430-preserve-parent-managed-scope-and-interruption-recovery.md
inherited_acceptance_digests:
  - sha256:654813da37bf5814bc1d62453db2373cb55cc84ee11917e2310bd7f46f61523e
  - sha256:1c6222525720274047e1d14c1c157478e2a7f3697e750264c9c39b8c1be1c024
  - sha256:062d0e089f56b2ad806ead38eb10e5a3c664bfc6d4841484df063e1a4799b020
  - sha256:24a292c6f664b01fd7f42b170d8ce949ea77d36d18b8f78d646f2fe4160d2224
integration_source_ids:
  - 429
primary_invariant: Each parent-managed parallel task publishes only its exact scoped final-base patch after fresh review and unchanged validation, without resetting execution history or budgets.
task_types:
  - planning_docs
  - template_workflow
  - security
  - task_worktrees
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"The current managed file-edit hook already extracts every add/update/delete/move target but sends only its parent directory to the worktree guard; exact-target propagation requires two hook copies outside plan429 scope.","kind":"existing_mechanism"}
  - {"evidence":"The reviewed parent-managed candidate already has canonical private runtime records, shared locks, owned artifact checks and exact publication recovery; four write/phase boundaries lack same-operation interruption recovery.","kind":"existing_mechanism"}
  - {"evidence":"Formal review2 bound to sha256:5c975c24ade012a8c17f281478139f17e08e2d90b21b19a16d8ec0dc97f85bc0 reports six Medium findings. These are reviewed-code observations, not reproduced fault-injection results.","kind":"existing_mechanism"}
completion_conditions:
  - Parent admission binds a finite N of dependency-ready parent-direct plans to distinct owners and exact task worktrees, preserving plan scope, specifications and existing schema-1/schema-2 behavior.
  - Before formal review or recorded validation, a parent-only baseline event preserves genesis, history, scope, registry and budgets, verifies old-base ancestry and exact new-base patch, and refuses stopped, stale or drifted executions.
  - Integration fixes the current accepted target tip, requires fresh exact-target preflight, latest nonblocking review and unchanged validation, and serially publishes only that accepted scoped commit; stale targets and concurrent publication refuse.
  - Root and generated policies, commands and admission checks implement the same bounded parent-managed path without allowing this change to admit or accept itself.
  - Every supported parent-managed member file edit supplies all canonical source and destination targets and rejects the whole operation before effects if any target is missing, ambiguous or outside its exact write scope.
completion_witness_map:
  - {"condition_sha256":"sha256:654813da37bf5814bc1d62453db2373cb55cc84ee11917e2310bd7f46f61523e","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:1c6222525720274047e1d14c1c157478e2a7f3697e750264c9c39b8c1be1c024","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:062d0e089f56b2ad806ead38eb10e5a3c664bfc6d4841484df063e1a4799b020","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:24a292c6f664b01fd7f42b170d8ce949ea77d36d18b8f78d646f2fe4160d2224","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:7d9d2c40e7d287316a742723e7d0e5aa57b8303e681ceeb5e3d3815a390e3d59","witness":"python3 tests/test-hooks.py"}
write_scope:
  - AGENTS.md
  - template/AGENTS.md.jinja
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - scripts/project_workflow/worktree_guard.py
  - template/.project-agent-workflow/scripts/worktree_guard.py
  - scripts/manage-plan-worktrees.py
  - template/.project-agent-workflow/scripts/manage-plan-worktrees.py
  - scripts/check-root-agent-policy.py
  - template/.project-agent-workflow/scripts/lint-plan-docs.py
  - scripts/check-copier-template.py
  - tests/test-plan-execution-state.py
  - tests/test-sandboxed-plan-worker.py
  - tests/root-plan-lifecycle.sh
  - .project-agent-workflow/hooks/pre_tool_hardening_gate.py
  - template/.project-agent-workflow/hooks/pre_tool_hardening_gate.py
  - tests/hooks/gates.py
preservation_scope:
  - none
context_files:
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
focused_validation:
  - python3 tests/test-sandboxed-plan-worker.py
  - python3 tests/test-plan-execution-state.py
  - python3 scripts/check-copier-template.py
  - python3 tests/test-hooks.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Parent admission binds a finite N of dependency-ready parent-direct plans to distinct owners and exact task worktrees, preserving plan scope, specifications and existing schema-1/schema-2 behavior.
  - Before formal review or recorded validation, a parent-only baseline event preserves genesis, history, scope, registry and budgets, verifies old-base ancestry and exact new-base patch, and refuses stopped, stale or drifted executions.
  - Integration fixes the current accepted target tip, requires fresh exact-target preflight, latest nonblocking review and unchanged validation, and serially publishes only that accepted scoped commit; stale targets and concurrent publication refuse.
  - Root and generated policies, commands and admission checks implement the same bounded parent-managed path without allowing this change to admit or accept itself.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:654813da37bf5814bc1d62453db2373cb55cc84ee11917e2310bd7f46f61523e","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"acceptance_sha256":"sha256:1c6222525720274047e1d14c1c157478e2a7f3697e750264c9c39b8c1be1c024","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:062d0e089f56b2ad806ead38eb10e5a3c664bfc6d4841484df063e1a4799b020","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"acceptance_sha256":"sha256:24a292c6f664b01fd7f42b170d8ce949ea77d36d18b8f78d646f2fe4160d2224","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
integration_gates:
  - Publish the canonical reconstruction transition before any successor product implementation. This design approval grants no new local model launch exception.
  - The source reconstruction binds substantive hook/target scope drift, every original acceptance digest and the retained stopped source history; never use a successor only to replenish review budget.
  - Preserve the dirty 429 worktree, stopped epoch0/epoch1 records, 406 worktree and separate unpublished 366 draft.
  - Until these controls are accepted and published, other product tasks remain preparation-only.
  - Resolve any future model route and review exception separately for its actual authorized plan; inherit no prior plan429 or plan414 launch exception.
checked_summary_ja: 親管理の並行編集で対象範囲と検証根拠を固定し、中断した同一処理だけを復旧する。

## Decisions

- Owner approved the proposed minimal redesign and scope addition on 2026-10-04: "提案の方針で進めて良い。" Preserve all original plan429 acceptance items verbatim, the primary invariant and unchanged authoritative suite through regular scope-drift reconstruction.
- Keep existing serial and schema-1/schema-2 group behavior unchanged. Candidate N controls never admit or accept their own implementation.
- Propagate the complete canonical edit-target list through both managed hooks into the guard and refuse any invalid target before the edit begins.
- Derive mandatory frozen read dependencies from committed plan context/specs and literal validation entrypoints/operands; require parent-reviewed exact transitive validation dependency inventories and refuse unknown or omitted dependencies.
- Reject any member write intersecting another member frozen read or validation authority; shared write-path declarations do not waive this gate.
- Freeze read-dependency blob identities at admission and verify them during same-ledger integration-baseline adoption without changing genesis, history, review admissions or budgets.
- Permit exact interruption recovery only for bound admission/initialization intents, matching frozen artifacts and completed publication cleanup. Refuse divergent or foreign remnants; never delete them to obtain a fresh start.
- Keep all original stopped plan429 ledgers and registries unchanged. A replacement may exist only after substantive scope/method drift is independently classified and regular reconstruction preserves source acceptance and evidence.
- No model launch, network, credentials, permissions, paid comparison, push, deployment or owner standing authorization is granted by this draft.

## Tasks

- [ ] Extend both managed edit hooks and guard with complete pre-effect target checks and negative sentinel tests.
- [ ] Bind frozen context and validation-authority dependencies into parent admission and verify pairwise write/read intersections and final-base preservation.
- [ ] Add exact same-operation recovery at reviewer registry admission, initial ledger genesis binding, ready patch freezing and completed publication intent cleanup.
- [ ] Retain the reviewed plan429 product patch through parent-owned reconstruction; preserve old serial/group regressions, original four acceptance items and stopped execution history.
- [ ] Mirror root/generated behavior and run focused hooks, worker, state and alignment checks, one applicable clearing formal review path and unchanged lint/smoke under separately authorized regular lifecycle.

## Validation Notes

- Prepared outside the repository while plan429 remains stopped with two actual formal reviews and one consumed ordinary continuation. No product edits, model starts, identifier reservation, classification event or authoritative validation occurred.
- The four source acceptance texts and digests remain exact; hook pre-effect behavior adds a completion detail, not a replacement requirement. Read-dependency inventory coverage remains parent-reviewed and fail-closed for unresolved dynamic dependencies.

- The source stopped ledgers remain immutable at their original paths. Review1 and review2 were actual admitted formal reviews; the source target was sha256:5c975c24ade012a8c17f281478139f17e08e2d90b21b19a16d8ec0dc97f85bc0. Scope drift requires two managed hook copies and tests/hooks/gates.py outside plan429 write_scope. All 17 dirty product files are promoted unchanged by this transaction; no model launch or product acceptance is authorized by reconstruction.
