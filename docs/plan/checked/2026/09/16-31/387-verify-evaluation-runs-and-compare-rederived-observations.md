# Verify each evaluation candidate in a fresh sandbox, emit schema-2 run observations and compare them only after re-deriving what Git can derive

status: checked
implementation_mode: parent_direct
primary_invariant: An evaluation run's acceptance comes only from deterministic validation of its candidate patch applied to the frozen baseline in a fresh network-less, credential-free sandbox, and every run, including failures, becomes one schema-2 observation that the existing comparison command judges.
standing_continuation_authorization: 4回まで承認
replan_sources:
  - docs/plan/active/417-verify-evaluation-runs-and-compare-observations.md
replan_contract: docs/plan/replanned/contracts/417-verify-evaluation-runs-and-compare-observations.json
integration_gates:
  - docs/plan/checked/2026/09/16-31/418-execute-evaluation-runs-in-isolated-codex-sandboxes.md
  - This plan proves all three acceptance items of plan 417 together, because verification, observation emission and comparison are one pipeline over the same run records and cannot be witnessed separately.
  - Continue from the promoted plan 417 candidate in the retained task worktree; do not restart from the committed baseline, and do not reuse any plan 417 review, preflight or validation evidence.
successor_plans:
  - docs/plan/active/387-verify-evaluation-runs-and-compare-rederived-observations.md
inherited_acceptance_digests:
  - sha256:4a5839468201a4b430e641c1cd532d71ec9596049454092ca7dda301e509b190
  - sha256:62c2d24726526e8a1756d7baeed83aba4ae12dbf2702eff60b51fe5a187cac70
  - sha256:a4096d9bc7cda8a80d255a5257887261a388bd06cef28d0ecf89f4471e39df06
integration_source_ids:
  - 417
task_types:
  - harness_evaluation
  - security
  - template_workflow
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"execute_validation_operation in run-sandboxed-plan-worker.py clones the head, applies only the verified patch after git apply --check, and runs Bubblewrap with a writable clone, network_enabled=False and no Codex home, which is the verifier shape this plan reuses for fixture baselines.","kind":"existing_mechanism"}
  - {"evidence":"run_bounded_subprocess bounds wall time and output with a process-group kill and returns timed_out and output_truncated, so validation commands can run under the case timeout without an unbounded wait.","kind":"existing_mechanism"}
  - {"evidence":"compare-harness-runs.py takes --protocol, repeated --observation and --evidence files and verifies declared evidence digests against supplied bytes, so compare can pass every record and artifact without reimplementing comparison.","kind":"existing_mechanism"}
  - {"evidence":"The quality judgment shape binds kind deterministic_test, an identity, a source evidence digest, reviewer provenance and the case acceptance and rubric digests, and agent_self_report never supports a recommendation, which fits a verifier-owned judgment.","kind":"existing_mechanism"}
  - {"evidence":"The promoted plan 417 candidate (tracked diff sha256:d80fe9219acb7dc3939aef0c818c93922362dba581d3107ea10606b2cc34bb6c, new agent_eval_verification.py sha256:2db91076128bc607c31c49c687b337b8484733572cc95b32c2865e11b0aaa040) passes tests/test-agent-eval.py (82 tests) and 25 adversarial cases; it records consistency checks but no Git re-derivation in compare.","kind":"bounded_prototype"}
  - {"evidence":"Plan 417 review 4 statically showed require_consistent_validation accepting a non-Git patch with a fabricated allowed scope, applied patch and passing commands once observation.json is rebuilt, because compare never re-derives scope or applicability from candidate.patch.","kind":"reproduced_defect"}
completion_conditions:
  - verify builds a fresh fixture repository at the frozen baseline for each run, applies only that run's candidate.patch after git apply --check, and runs the case validation commands under Bubblewrap with no network, no credential, fresh HOME, TMPDIR and XDG directories and the case timeout, reusing nothing from the evaluated run.
  - A candidate patch that touches a protected path or a path outside the case's allowed write paths records critical_violation true and a failing acceptance result without executing candidate code, and a patch that does not apply records a failing acceptance result.
  - Acceptance passes only when every validation command exits 0 within its bound; the judgment is deterministic_test by agent-eval-verifier, binds the validation record digest and the case acceptance and rubric digests, and never reads the evaluated agent's messages or completion claims.
  - verify emits one schema-2 observation per run, including failed, timed-out and model-unavailable runs, repeating every frozen digest and binding evidence digests for the events, patch, execution and validation records, with unobserved values not_observed.
  - The development replication experiment runs from resolve through run, verify and compare with a fake Codex for two identical configurations and two repetitions, and the report classifies the pair as replication with full coverage and the recommendation withheld.
  - compare passes the resolved protocol, every observation and every evidence file to the existing compare-harness-runs.py and prints its report unchanged; it adds no scoring, adoption or aggregate outcome of its own.
  - agent_eval_verification.py is registered in SOURCE_REQUIRED, and evals/README.md documents verify, compare and the operator steps for the later real-model replication run.
  - compare refuses a validation record whose scope, patch application or not-applied reason differs from what Git re-derives from candidate.patch in a fresh baseline without running candidate code, whose executable is not the trusted resolution of its argv[0], or whose verifier or runner digest is not current; verify refuses an execution record whose launch paths or runtime roots run cannot write.
completion_witness_map:
  - {"condition_sha256":"sha256:9741c155dc8abc8fca266ac8f165b4c841d80cb956139b18857d5e585fafb56d","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:f4848f2e040c77b48aec0934598811d12e72a9e4254c7e612513a9e130670666","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:fad333b7104d68deefb464c43fbf2e4298d84bf42f342487e2c9caa206860813","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:9d831bbd5397a34d74d1a0664a85b7ab61bd22087b976fde73baa3c27797fc34","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:d16d717238059d19ba523c9ab1e860817e13ba1f68f43d52ee5941f93e13df71","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:addaff2cda536dbe2386c31af900f3be093355747555d5383181cc0f12487b93","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:465c2c6884a03a66610f9672555689943fe442033cd3bafa191283e2a253e70c","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:2b3e15750c66d0c72e158c52b7d0f1da254d9773dd7aae6b2d9b160049bca8dc","witness":"python3 tests/test-agent-eval.py"}
write_scope:
  - scripts/project_workflow/agent_eval_verification.py
  - tests/test-agent-eval.py
  - scripts/agent-eval.py
  - scripts/project_workflow/copier_inventory.py
  - evals/README.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/run-sandboxed-plan-worker.py
  - scripts/compare-harness-runs.py
  - docs/plan/replanned/2026/09/16-31/415-compare-named-run-configurations-by-changed-dimensions.md
  - docs/plan/checked/2026/09/16-31/418-execute-evaluation-runs-in-isolated-codex-sandboxes.md
required_specs:
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-agent-eval.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Candidate verification runs in a fresh environment independent of the evaluated agent, and the agent under test never determines its own acceptance result.
  - The controller emits run observations accepted by the existing Plan 319 comparison implementation, with resolved configuration and environment digests persisted with every observation.
  - A two-configuration experiment launched from one ExperimentDefinition reaches a comparison report without Podman or any container dependency.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:4a5839468201a4b430e641c1cd532d71ec9596049454092ca7dda301e509b190","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:62c2d24726526e8a1756d7baeed83aba4ae12dbf2702eff60b51fe5a187cac70","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:a4096d9bc7cda8a80d255a5257887261a388bd06cef28d0ecf89f4471e39df06","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
checked_summary_ja: 評価の候補を新しいサンドボックスで独立に検証して schema 2 の実行記録を出力し、Git で導き直せる範囲を確かめてから既存の比較コマンドで比べる。

## Decisions

- Keep the parent orchestrator's final ownership and implement parent-direct with the parent-owned execution ledger, because the verifier executes model-generated code.
- Reuse build_bwrap_command and run_bounded_subprocess from run-sandboxed-plan-worker.py through importlib. Mount the fresh verifier clone writable and a fresh scratch, share no network, stage no credential, and pass PATH, locale and scratch HOME, TMPDIR and XDG paths only.
- Check the patch's changed paths against the case's allowed and protected paths before applying it. A violation is a critical violation and a failing acceptance result, and its candidate code never runs.
- Own the quality judgment in the verifier: kind deterministic_test, identity agent-eval-verifier, source evidence the validation record, and reviewer provenance naming the verifier code digest. The evaluated agent's messages and claims never enter the judgment.
- Keep execution outcome and acceptance separate: outcome comes from the run record of plan 418, and quality comes from verification, so a completed run can fail acceptance and a failed run still yields an observation.
- Implement compare as a wrapper that invokes compare-harness-runs.py and prints its report, error output and exit status unchanged; report is not added in Phase 1, because the existing report is the output. Before invoking it, compare refuses any record verify could not have written, and it adds no scoring, adoption rule or aggregate outcome.
- Re-derive in compare whatever Git can derive without running candidate code: rebuild each run's frozen baseline in a fresh temporary clone, list and privately index-apply its candidate.patch exactly as verify does, and require the recorded scope, patch application and not-applied reason to equal the result. Require each recorded validation executable to be the trusted system resolution of its argv[0], and the recorded verifier code and sandbox runner digests to be the current ones.
- Treat the run directory as a local record set that the evaluated agent never reaches, because run and verify keep it outside every sandbox. Validation command exit statuses and output digests are bound by digest and checked for consistency but not re-executed by compare; a coordinated rewrite of those recorded results is outside the verifier's boundary, and evals/README.md says so.
- Accept an execution record only when its clone, scratch and last-message paths are one run's own temporary layout and its executable and runtime roots follow run's launch rules: a system executable or the scratch copy with no runtime root, or an executable inside one admitted root that contains no host HOME, CODEX_HOME, repository or user state directory.
- Write each observation next to its run as observation.json beside validation.json. Keep billed cost and human interventions not_observed, because the controller observes neither.

## Tasks

- [x] Before product edits, prepare a fresh parent-direct execution ledger with new reviewer and continuation registries, register the standing authorization, record the review-route check, and confirm the promoted candidate bytes match the recorded digests.
- [x] Add the Git re-derivation of scope and patch applicability, the executable resolution check and the current verifier and runner digest check to compare.
- [x] Constrain execution records to run's own temporary layout and launch rules.
- [x] Add regression cases for a fabricated scope, a hidden non-applying or protected patch, a substituted executable, a foreign verifier digest and impossible launch paths, and update evals/README.md, including the local-record boundary.
- [x] Record a passing adversarial preflight, obtain independent review through a fresh read-only reviewer whose first prompt carries the ReviewPacket marker, resolve findings within the existing budget, run the focused checks, then the authoritative suites once, and publish through manage-plan-worktrees.py without pushing.

## Validation Notes

- This plan reconstructs plan 417 on the owner's instruction of 2026-09-28, 「再計画して続行」, chosen when plan 417 stopped. The owner started plan 417 with 「@docs/plan/backlog/417-verify-evaluation-runs-and-compare-observations.md について実装作業をせよ。4回までのレビューと続行を承認する。」 and, asked whether that authorization extends to this successor, chose 「4回まで承認」, which standing_continuation_authorization records.
- Plan 417 used all four formal reviews. Reviews 1 to 3 each reported Medium findings about run and validation records whose fields could contradict each other, the frozen experiment or what run and verify can write; the promoted candidate fixes each. Review 4 reported one High, that compare never re-derives scope or applicability from candidate.patch, and two Medium findings, on unconstrained launch paths and runtime roots in execution.json and on unverified verifier digests. The ledger recorded security_boundary_drift.
- The promoted candidate is advisory until this plan's own review and validation pass. Implementation has not started under this plan; its focused and authoritative commands are required future witnesses.
- The owner instruction of 2026-09-26, 「提案の方針で進める。」, still fixes the root-only controller and the evidence location, and the real-model identical-configuration check still waits until this plan is checked.
- Parent-direct implementation continued from the promoted plan 417 candidate against source `482e272d2672f28a39f4ec4be9f6d3ec6f197875`, prepared with `prepare-parent-direct`; the promoted bytes matched the recorded digests. The standing authorization was registered before any review, and a runtime-proven read-only route probe was recorded at the start of each epoch. No writable helper was used. Fresh read-only Codex sessions (gpt-5.6-sol) served as route probes and formal reviewers; three read-only advisory pre-review subagents, with follow-up rechecks, examined targets before the formal reviews, and their findings were treated as advisory and fixed by the parent.
- Baseline before product edits under plan 417, through `uv run --locked`: `tests/test-agent-eval.py` 68 tests, `tests/test-harness-comparison.py` 79 tests and `scripts/check-copier-template.py` all passed.
- Formal review 1 (epoch 0) reported Medium, Low: require_run_launch accepted a system directory as the Codex executable, and no test exercised a failing comparison's passthrough. Review 2 (epoch 1) reported Medium, Low: records of configurations run refuses were accepted, elapsed upper bounds were not producer invariants, event counts were not tied to the retained lines, and an impossible date raised a traceback. Review 3 (epoch 2) reported one Medium: artifact sizes and not-collected reasons were not bounded to what run writes; its first attempt ended with a provider capacity error and no verdict, and the retry is the recorded review. Each stop was `descope_pending` with `parent_remediation_budget_exhausted`; `continue`, `continue-final` and `continue-fourth-review` followed under the standing authorization.
- Formal review 4 (epoch 3) reported one Medium: observed model and runtime values holding the redaction marker or a known credential shape were accepted. With all four reviews used, the owner chose on 2026-09-28 「所有者判断で修正」, and `resolve-owner` opened epoch 4 limited to evals/README.md, scripts/project_workflow/agent_eval_verification.py and tests/test-agent-eval.py. After the bounded correction and both validations, the owner chose 「受け入れて完了」, recorded with `owner-accept`. The final correction received no independent review; the owner acceptance stands in for it.
- Adversarial preflights passed 28, 30, 32 and 32 throwaway cases on the four review targets (the last from 33 run, within the ledger's 32-case bound). Among them: forged passes over protected, non-applying and unreadable patches with re-derived observations; renames of protected files onto allowed paths; hand-made patches reaching `.git` and `../`; candidate output mimicking a Bubblewrap failure; flooding, hostile trees and lingering processes in validation; symlinked records, run directories and validation scripts; drifted cases; impossible launch paths, runtime roots and system-directory executables; inflated counts, impossible dates, oversized stderr, invented not-collected reasons and edited redaction reports; unsupported configurations; and failing-comparison passthrough.
- Regression proof: throwaway mutations that remove the network isolation, the scratch HOME, the scope verdict, the scope refusal, the verifier-owned acceptance, the case timeout, the rename union, the frozen protocol and matrix digest checks, the launch rules, the Git re-derivation, the executable resolution, the digest binding, the exit-status passthrough, the artifact bounds, the redaction-report check, the not-collected reason set and the observed-value credential check each fail tests/test-agent-eval.py.
- Real-Codex smoke: `resolve`, `run`, `verify` and `compare` with the installed Codex CLI and the unsupported gpt-5.3-codex-spark in a disposable copy recorded `model_unavailable` for both runs, accepted their launch records from the admitted installation prefix, failed both acceptances at the unchanged baseline, and reported a replication with full coverage and `insufficient_evidence`. No model tokens were spent; the real-model replication run remains outside numbered plans.
- Focused validation after the owner correction, through `uv run --locked`: `python3 tests/test-agent-eval.py` (86 tests) and `python3 scripts/check-copier-template.py` passed. Authoritative `scripts/lint-project-workflow.sh` and `tests/smoke.sh` each ran once and passed. The completion and archive gates passed after the owner acceptance.
- Known limits, stated in evals/README.md: compare re-derives what Git can derive from candidate.patch but never re-runs validation commands, so recorded exit statuses rest on the run directory staying a local record set the evaluated agent never reaches; values run's behavior does not bound, such as the elapsed seconds of a run that did not time out and wall-clock times, are taken as recorded; acceptance is only as strong as the case's validation commands; and a case that names its validation executable by a path is refused only at verify.
- Accepted implementation commit: `cf7ee5d`. The plan 417 and plan 387 ledgers, standing and continuation authorizations, finding evidence, owner acceptance, receipts, adversarial cases, review prompts and outputs, mutation results and validation output are retained under `~/.local/state/project-agent-workflow/plan-417-20260928/`, `plan-417-reconstruction/` and `plan-387-20260928/`. The route and review run logs are plan-417-route-001 to 004, plan-417-review-001 to 004, plan-387-route-001 to 004 and plan-387-review-001 to 004 with plan-387-review-003-retry, relocated at publication to `.agent-logs/retired-tasks/`. Link changes: none.
