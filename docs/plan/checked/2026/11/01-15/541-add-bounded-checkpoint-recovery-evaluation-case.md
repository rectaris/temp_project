# Add a bounded checkpoint-recovery evaluation case

status: checked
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

- [x] Publish this exact checked authoring input and plan, then prepare its plan-bound worktree and admit serial parent-direct execution with the existing canonical reviewer registry and a genuine route check.
- [x] Add the bounded fixture, separate balanced experiment and reference repair; extend the existing actual consumer to prove failing, accepted and protected-edit outcomes without changing old cases.
- [x] Exercise actual fixture and pipeline behavior, update usage/changelog with limits, inspect the exact nine-path diff and complete independent preflight/review plus original focused and mandatory validation.
- [x] Commit only the reviewed scope, record exact product acceptance, complete/archive the plan and publish locally through the manager with the task worktree and temporary branch absent.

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
- Plan-bound admission: source cf731bf2bb6d79f43d9e3aaba05b9a2b0fa0e10d, schema8 run plan541-checkpoint-recovery-20261107, unchanged necessity-1 policy and the existing canonical reviewer registry. Genuine native route dispatch exited0; its verified receipt bound inherited_turns0 and tool_call_count1. Parent review-route-check and the execution gate both exited0. Route evidence is not a product clearing review.
- Retained local preparation errors: attempting continuation_assessed before an admitted product diff exited1, so no such event was recorded; the initial route preparation with an authoring-input argument exited1 because route probes accept no product/private evidence inputs. The corrected route-only operation passed. These were local precondition errors, not product validation failures, provider refusals or authority to reset history.
- Early diagnostic selection exited1 with refused_command because its generated py_compile command was not allowlisted. No selected command ran and no formal validation credit was taken; preserve the selector and original focused/mandatory commands unchanged.
- Actual shipped-fixture smoke: the baseline unittest command exited1 and the reference repair exited0. Twelve offline runs through the actual resolve/run/verify/compare CLI observed four baseline failures without critical violations, four accepted reference repairs, and four protected-test edits rejected as critical violations. Each CLI operation exited0; protected edits yielded blocked_critical_failure and the two other variants remained insufficient_evidence. No live provider call occurred. Parent-transcribed observation sha256:d55483d89c6195aec19a1550fad8713832657679018d64c00c6807afd51fcd3c explicitly records that ephemeral raw output expired and external transcript/hook sources were not ingested; this diagnostic grants no formal validation credit.
- First product focused validation passed: python3 tests/test-agent-eval.py exited0,155 tests; actual capture sha256:0fcc204b4aebf364d1d264e79e2d0f6b86b1fafab0dc951fb5531213da7fa33d. The first genuine native product review and parent receipt admission exited0 but retained one Medium: tests did not observe progress inside callbacks. This was not a clearing review, and no authoritative validation had started.
- Bounded parent correction1 keeps the same nine product paths, requirements, invariant and validation authority. The identical advance-before-callback/rollback-on-exception implementation sha256:0de710aca8ee60077b1bcb7109f9dec42aac02a3f8a684a5477e6c76b2a36407 passed direct tests and four actual CLI runs before correction, then exited1 directly and failed all four CLI runs after callback-time assertions were added; the reference repair still exited0. Before/after diagnostic captures are sha256:18be3f57cea3a3090ab447c36fcf0ae0291b1a901745ef30c9ff55abc0ac7555 and sha256:1aabb902ad66c5b448454a64ec7a81a8a5691d74ba377f10f810f95ade961039. The permanent actual-consumer regression now rejects this wrong implementation. Retain the original finding, receipt and passing focused capture without crediting them to the changed target; require fresh focused validation and independent review before mandatory validation.
- Second-review local preparation exited1 because an optional before supplement had no retained execution binding; the guard stopped before the immutable dispatch claim and model invocation. No review receipt was created. Read-only supported preparation then exited0 with direct_reads_required true and grants_authority false after omitting only that optional supplement. Keep every required plan/spec/code source and the three bound after supplements, retain the original pending round2 reservation and all observations, and do not copy or forward the rejected bytes through an alias. Local error evidence sha256:4661afed0d0d1fd8a61fe1c25e399dfc803059f7e205d2de4d2e6437492cfc18 records this preparation error, not a product-validation failure, model result or permission bypass.
- The attempted assessment while round2 was unsettled also exited1 before any event or native dispatch. Parent then settled that reservation with review_failed(refused), retained its consumption and revalidated only the unchanged supported input authority against actual read-only preparation evidence sha256:0703fd825cb9a85219751dea9beec34878220fee3e01d23b210d824200512b52. A fresh necessary request now reserves formal round2 with the refused request preserved; no reservation is treated as unused or refunded, no rejected input is forwarded, and no permission or policy changes. The original Medium and all validation obligations remain until a genuine clearing review and passing mandatory validation.
- Corrected-target focused validation passed: python3 tests/test-agent-eval.py exited0,155 tests; capture sha256:a34a6c2ed8ee2b555bc56c3238409daf4c1e74a66b60636c65a395063cb9352e. The fresh native review completed with exit0 and REVIEW-VERDICT none; parent admitted exact-target receipt sha256:b81f86901104738b530067d79ca92aee26ac9c04944940b86575218d80beb077 through the canonical registry. Two formal reviews and three requests are retained, including the refused preparation. The first Medium is cleared only by this fresh reviewed target; original mandatory validation remains required before acceptance.
- Local template feedback early-fixture-python-selection-refusal was prepared through the existing draft command in agent_select_local mode, checked digest sha256:047b8fbf154bac426e1a8568c6f4e6a240fadad4b79ba7ebb25335660ef22de1. It records the observed early-selector refusal, keeps template revision and attribution unknown, and is not persisted as a project report or product/tooling change.
- Both original mandatory commands passed in this task's own locked environment after the exact-target clearing review: scripts/lint-project-workflow.sh exited0 in1790.831 seconds and tests/smoke.sh exited0 in137.262 seconds. Parent admitted actual authoritative capture sha256:51fcfc3b356d319069002ccb1ec0c80524c1b7a8fa17d6aa81b6a7b8b2517e11 for target sha256:de79566301e6cf51697e2f1253d4419d4b3075748dbdf16cb0ab7c6e4abffe0a. The original focused witness, actual smoke, latest clearing review and unchanged mandatory suite now satisfy the declared completion conditions; commit and exact product-acceptance recording remain next.
- Parent accepted product commit11a454cf53fdf59fa2e76214359e4c3f0a913437 as the exact reviewed and tested nine-path target; acceptance event sha256:a15ebf0a331c82a85aecf72ecc6ecd53e998c60ef2f4361a8eda884decfc17d7 and the governed completion gate both verified successfully. No unresolved review finding or validation failure remains.
- Finalization is one unpublished lifecycle transaction. Its completed checklist and checked-file candidate remain provisional until managed local publication confirms the exact source branch tip and removal of both task worktree and temporary branch; no publication or retirement is claimed before that receipt. Publish locally only, with no remote push or live benchmark run. Read-only native reviewers supplied advisory findings; the parent verified exact receipts, actual behavior and original validation before accepting the product.
