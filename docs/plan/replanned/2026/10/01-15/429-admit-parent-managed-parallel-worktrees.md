# Admit parent-managed parallel worktrees with serial exact-target acceptance

status: replanned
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
standing_continuation_authorization: 実装関連はこちらに聞かなくても自由に進めて良い。
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Managed worktrees already bind separate task owners and journal exact-tip fast-forward publication; plan-execution-state.py binds parent-direct patch identities, append-only events and canonical reviewer registries.","kind":"existing_mechanism"}
  - {"evidence":"SPEC_PLAN_WORKFLOW.md currently admits multiple numbered executions only through exact-two groups. require_repository_baseline currently requires state.source_head equality, so same-ledger baseline adoption needs explicit enforcement.","kind":"existing_mechanism"}
completion_conditions:
  - Parent admission binds a finite N of dependency-ready parent-direct plans to distinct owners and exact task worktrees, preserving plan scope, specifications and existing schema-1/schema-2 behavior.
  - Before formal review or recorded validation, a parent-only baseline event preserves genesis, history, scope, registry and budgets, verifies old-base ancestry and exact new-base patch, and refuses stopped, stale or drifted executions.
  - Integration fixes the current accepted target tip, requires fresh exact-target preflight, latest nonblocking review and unchanged validation, and serially publishes only that accepted scoped commit; stale targets and concurrent publication refuse.
  - Root and generated policies, commands and admission checks implement the same bounded parent-managed path without allowing this change to admit or accept itself.
completion_witness_map:
  - {"condition_sha256":"sha256:654813da37bf5814bc1d62453db2373cb55cc84ee11917e2310bd7f46f61523e","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:1c6222525720274047e1d14c1c157478e2a7f3697e750264c9c39b8c1be1c024","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:062d0e089f56b2ad806ead38eb10e5a3c664bfc6d4841484df063e1a4799b020","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:24a292c6f664b01fd7f42b170d8ce949ea77d36d18b8f78d646f2fe4160d2224","witness":"python3 scripts/check-copier-template.py"}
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
focused_validation:
  - python3 tests/test-sandboxed-plan-worker.py
  - python3 tests/test-plan-execution-state.py
  - python3 scripts/check-copier-template.py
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
primary_invariant: preserve the complete coupled source acceptance baseline
replan_sources:
  - docs/plan/active/429-admit-parent-managed-parallel-worktrees.md
replan_contract: docs/plan/replanned/contracts/429-parent-managed-scope-reconstruction.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/430-preserve-parent-managed-scope-and-interruption-recovery.md
inherited_acceptance_digests:
  - sha256:654813da37bf5814bc1d62453db2373cb55cc84ee11917e2310bd7f46f61523e
  - sha256:1c6222525720274047e1d14c1c157478e2a7f3697e750264c9c39b8c1be1c024
  - sha256:062d0e089f56b2ad806ead38eb10e5a3c664bfc6d4841484df063e1a4799b020
  - sha256:24a292c6f664b01fd7f42b170d8ce949ea77d36d18b8f78d646f2fe4160d2224
checked_summary_ja: 親管理で複数worktreeの並行実装を認め、最新の統合対象だけを直列に受け入れる。

## Decisions

- Owner authorization: "並列での実装を許可する。できうる限り多数の並列開発を行うこと。" The parent explicitly instructed regular serial authoring and implementation of these minimum controls.
- Implement parent-direct in the existing serial path because execution history and integration authority require parent judgment; do not dispatch a writable candidate against protected controls.
- Keep existing schema-1/schema-2 groups and their gates unchanged. Add finite explicit parent admission through existing ledger/worktree controls, without a new model dispatcher or orchestration framework.
- Keep immutable execution genesis and original baseline. Derive the effective integration baseline only from validated append-only parent events in the same execution, with no history rewrite, new run, new epoch or budget reset.
- Permit baseline adoption only before any formal review or recorded focused/authoritative validation. Preserve any route history and counters; invalidate target-dependent preflight and packets and require fresh final-target evidence.
- Freeze acceptance, scope, validation authority and required specifications. Refuse drift requiring replan; do not silently adopt changed authority or inherit prior review verdicts.
- Use an exact accepted source tip and one parent-owned integration claim through review, validation, accepted commit and journaled publication. Writers do not publish or modify shared lifecycle/authority records.
- Declare overlapping candidate product paths as parent integration work; permit only semantically independent tasks with no unfinished member-output dependency. Preserve changes outside each exact scope.
- Use accepted baseline control code for admission and acceptance of this control change. Its candidate rules grant no authority before checked publication.
- No new network, credentials, permission changes, paid comparisons, push or deployment. Existing 414 local launch exceptions grant no authority here.

## Tasks

- [ ] Add finite parent-managed admission and owner/worktree scope checks to existing supported entrypoints.
- [ ] Implement bounded same-ledger baseline adoption and effective-baseline verification with immutable history and unchanged budgets.
- [ ] Bind final-base fresh review/validation and exact accepted commit to serial checked publication.
- [ ] Add median, edge, negative and untuned holdout cases for N greater than two, duplicate owners/worktrees, dependency/scope/identity drift, stopped or spent runs, post-review transfer, stale targets and concurrent publication.
- [ ] Mirror root/generated policy and tooling; run focused checks, independent formal review and mandatory authoritative validation before completion.

## Validation Notes

- Design approved by parent instruction to implement the minimum N-member controls through the existing serial path. No product code, ledger or model launch has occurred at authoring time.
- Owner standing words were supplied verbatim on 2026-10-03 by parent thread 01a0f22a-9feb-70df-bb3e-a64d900f302c with transcript evidence, in response to the exact plan429-only two-formal-review / initial-and-continuation-probe / one-continuation proposal. The preceding bounded proposal limits the quotation.

- On 2026-10-04 the owner approved the minimal redesign and exact scope addition: "提案の方針で進めて良い。" The managed edit hook discards extracted file targets before calling the guard; propagating all edit targets requires .project-agent-workflow/hooks/pre_tool_hardening_gate.py, template/.project-agent-workflow/hooks/pre_tool_hardening_gate.py and tests/hooks/gates.py outside the source write_scope. This is substantive scope and boundary-method drift, independently of review-budget exhaustion. Preserve every original acceptance item and unchanged authoritative commands.
- Review1 confirmed three Medium findings; their corrections passed worker349 and additional19 diagnostic cases. Review2 confirmed those corrections but reported six new Medium findings against target sha256:5c975c24ade012a8c17f281478139f17e08e2d90b21b19a16d8ec0dc97f85bc0. Two actual formal reviews and the consumed ordinary continuation remain historical evidence; stopped epoch0/epoch1 and both registries are retained unchanged outside the repository. No product acceptance or authoritative validation has occurred.
