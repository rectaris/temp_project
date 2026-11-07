# Add a bounded checkpoint-recovery evaluation case

status: in_progress
primary_invariant: One synthetic application fixture evaluates callback-failure progress preservation through the unchanged evaluator without claiming agent recovery or external-effect exactly-once behavior; existing cases, history, validation and authority remain intact.
task_types:
  - planning_docs
  - harness_evaluation
  - security
  - task_worktrees
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"The four shipped case contracts cover clamp repair, cross-file limits, direct callers and fixed source guarantees. None declares callback failure with retained progress and explicit later suffix execution.","kind":"existing_mechanism"}
  - {"evidence":"Private prototype ran three unittest methods: early/middle/last callback failures fail the original (exit1); moving progress after successful callback passes (exit0), retaining exact exception and progress.","kind":"bounded_prototype"}
  - {"evidence":"Actual current CLI resolve/run/verify/compare completed for six offline runs under real Bubblewrap: original code fails, reference repair passes and protected-test edits are critical failures. No provider/model ran.","kind":"bounded_prototype"}
completion_conditions:
  - Ship a synthetic used_for_tuning callback-failure fixture: normal completion advances progress, exceptions propagate unchanged without retry, retained progress resumes the unfinished suffix and preserves completed work, input and unrelated state.
  - Existing evaluator CLI resolves, runs, independently verifies and compares the new case. Actual isolated consumers distinguish unchanged failing code, an accepted in-scope repair and forbidden protected-test edits; baseline and repair behavior run directly.
  - Add a separate two-configuration balanced development experiment and document the exact limited coverage. Preserve all existing four case definitions, experiments, frozen history, evaluator/backend code, template contents and permissions.
completion_witness_map:
  - {"condition_sha256":"sha256:0c1aa0ff457e0c31023b40d6e08ade3c0ada6f6a9d0341adf1168246b466700f","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:b4e717896fe5230a8ed72da8bce3873954070090b82089114421f7e6c2d05b92","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:d4983eae601dda3f4098e8c69e9e4591cb83096e42ef9aa42bdf8a5c170409e4","witness":"python3 tests/test-agent-eval.py"}
write_scope:
  - evals/cases/coding-core-dev/checkpoint-recovery/case.json
  - evals/cases/coding-core-dev/checkpoint-recovery/task.md
  - evals/cases/coding-core-dev/checkpoint-recovery/acceptance.md
  - evals/cases/coding-core-dev/checkpoint-recovery/repository/batch.py
  - evals/cases/coding-core-dev/checkpoint-recovery/repository/test_batch.py
  - evals/experiments/codex-checkpoint-recovery-dev.json
  - tests/test-agent-eval.py
  - evals/README.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_execution.py
  - scripts/project_workflow/agent_eval_verification.py
  - evals/experiments/codex-replication-dev.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
focused_validation:
  - python3 tests/test-agent-eval.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Complete one root-only synthetic callback-failure recovery case and separate experiment through existing evaluation consumers. Prove failing baseline, successful in-scope repair and protected-test rejection; preserve existing inputs/history and authority, and document that no agent recovery, durable checkpoint or external-effect guarantee is established.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:21e8969cd4c7d4a974367806c4557ec621dc59c8f4b0a08efc6771b1c1aac929","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
checked_summary_ja: 処理失敗後の進捗保持を評価する合成課題を追加する

## Decisions

- Use existing schema1 case/experiment contracts; add no evaluator, controller, backend, provider or template change. Evaluation cases and root tests are explicitly root-only, so no template counterpart is introduced.
- Advance caller-owned next_index only after the callback returns; propagate the same exception without automatic retry. Valid starting state and callbacks that do not mutate inputs/progress are fixture preconditions; failures occur before item effects.
- Add a new experiment instead of altering any shipped experiment or old fixture. Keep the case synthetic and used_for_tuning; infer no holdout independence, model quality, efficiency or adoption.
- Use Tier2 conservatively because the new benchmark includes protected validation code. Parent owns implementation, exact-target independent native review, all declared validation, acceptance and normal local publication/retirement.
- Current user instruction is 「基本的にCodexに任せたい。」「作業せよ。」 following the scoped next-work proposal. Preserve necessity-1 policy and known/unknown history; grant no remote push, public issue update, provider/account/payment change or stopped-run resumption.

## Tasks

- [ ] Publish this exact checked authoring input and plan, then prepare its plan-bound worktree and admit serial parent-direct execution with the existing canonical reviewer registry and a genuine route check.
- [ ] Add the bounded fixture, separate balanced experiment and reference repair; extend the existing actual consumer to prove failing, accepted and protected-edit outcomes without changing old cases.
- [ ] Exercise actual fixture and pipeline behavior, update usage/changelog with limits, inspect the exact nine-path diff and complete independent preflight/review plus original focused and mandatory validation.
- [ ] Commit only the reviewed scope, record exact product acceptance, complete/archive the plan and publish locally through the manager with the task worktree and temporary branch absent.

## Validation Notes

- Pre-plan investigation and prototype were unnumbered in the direct authoring task .agent-artifacts/issue15-fixture. Existing four fixture acceptance/task files were read directly. Original/repair behavior and six actual offline evaluator runs were observed; those are feasibility, not product validation.
- Decision audit: choose one application-level recovery fixture rather than agent/controller resumption, because current runner can execute and grade it without new lifecycle authority; choose a separate experiment rather than editing frozen/legacy workloads. General recovery, cgroup, holdout protection and live Go comparison remain unmet.
- Advisory state-design referents were sealed at d291379894b300838738ab6068d95b811ec5efcb4370294087a272ddd6606561, source-fidelity checked and intentionally closed advisory. A first draft-definition mismatch was corrected before plan admission; no product or authoritative validation had started.
- Checked authoring input sha256:48e405751edec04723c544c73812c6b6bbb27df5a4c4fd76e30d2b59e0217845 derived this identifier and the exact nine product paths. Scope-candidate inventory relations remained unknown; direct inspection confirmed the existing root-only evaluator contract, so no speculative inventory or template edits were added.
- Both unchanged authoring commands passed in this task's own locked environment: scripts/lint-project-workflow.sh exit0 in1571.724 seconds and tests/smoke.sh exit0 in141.859 seconds. Capture sha256:f63af95162c3658cdb59afcf0cf4faf7a25086df9dc58c8c1c7bd9c1acf203a5 retains the actual statuses and output digests. These checks preceded this lifecycle-only deferral and establish no product validation or acceptance.
- Before any product admission, the exact installed native ELF sha256:b93f6811d3f653f0fb83be4050d857fb9abbb111dfa2ce160563327daff7f306 reported codex-cli0.164.0. Both original and supported-minimal-environment login-status reads exited0 and reported ChatGPT, but unchanged local metadata checking returned account:null with requiresOpenaiAuth:true and exited1. Sanitized observation sha256:6f2438a118c359f8aac9055eb6533332b911be7aca5fb2e8df43df50f33ad7e4 and context distinction sha256:a3bed1370ecae0ad10b5f1358fd6be377e9d222bf73f5536a7356f2bfa20b34c retain that discrepancy.
- Blocker sha256:51048686c25f5c3101a781df56449cce89247e45f1154152d6e70875ad33b95f identifies only the unavailable original native review prerequisite. Its cause is unresolved; do not assert logout, model capacity exhaustion or a product defect. No model turn, Plan541 execution genesis, review reservation, product edit, credential change or alternative account/provider/runtime occurred. Plan540 and retained stopped histories remain unchanged.
- Keep all tasks, completion conditions, acceptance and original validation outstanding. Restore the original supported subscription metadata before a fresh normal plan-bound admission; this deferral grants no bypass or controller adoption. The local readiness-feedback draft remains advisory with unknown attribution and template revision, not a persisted product change.
- Standalone-plan activation record: parent resumes the same unstarted Plan541 from source commit7ee3640604acda5566658ec39f3eaf9505c9ad61 and exact deferred-plan sha256:7624431f385cbc2e6ba030bc46289f2038ece6deefa6c54b64de88d90ae27858. This plan has no reconstruction contract or execution genesis. Activation changes only its status, removes the resolved deferral reason and updates the index; all requirements, acceptance digests, completion conditions, scope, validation authority and historical notes remain unchanged. Publish this lifecycle record before plan-bound execution; create no successor or replacement budget.
- The owner confirmed shell codex login success and supplied metadata showing CODEX_HOME present with a recent selected auth file. The assistant had incorrectly treated its filtered Python Eval environment, where CODEX_HOME is absent, as the shell environment. OMP's documented Python environment allowlist and an actual side-by-side tool comparison establish the boundary difference; an OMP restart or another login is not the corrective action.
- Actual original-shell command uv run --locked python -B local://native-route-from-shell.py exited0. The unchanged installed native guard accepted provider_id openai, account_type chatgpt, requested model metadata gpt-5.6-sol and an ephemeral thread; model_turns_started remained0 and neither token-refresh failure nor expired-refresh-token classification was observed. This is prerequisite metadata evidence only, not a genuine model route, formal review, product validation or acceptance.
- Operational correction: invoke authentication-dependent CLI commands through the shell tool's existing configured account context. Do not inject credentials into Eval, copy auth files, choose an alternate account/provider, weaken the guard or alter adopted control. No new diagnostic feature or template change is added to this fixture plan.
- Historical deferral notes above remain evidence of the earlier observation and mistaken execution context. Continue with a fresh ordinary plan-bound admission and actual independent review; keep Plan540, retained stopped histories, cumulative observations and unknown consumption unchanged.
- Reactivation authoring validation passed through this task's own locked environment: scripts/lint-project-workflow.sh exit0 in2102.639 seconds and tests/smoke.sh exit0 in138.568 seconds. Capture sha256:f2b44c1faec53f1de4da495c99929f5ff81d0b10624341c02b624663ff1a61e8 retains the actual output digests; the earlier selected change diagnostics also exited0. These are authoring results only and grant no product-validation or review credit.
- Manual observation sha256:f6e3e02cf5d831ffe61720dbaef3c65cb7f34ffa77811f4adcbda8f2ec2f12f9 records the actual successful shell-tool result without raw account or stderr data. The corrected execution-boundary feedback is only a local draft, with unknown template revision and attribution; it adds no product requirement.
