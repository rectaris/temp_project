# Run model discovery, scoring and selection proposal daily on this machine under the owner's recorded authorization, and publish a score branch only on the owner's confirmed request

status: backlog
primary_invariant: The scheduled job runs only discovery, scoring and selection proposal under the owner's recorded standing authorization and committed budget on this machine and makes no external write; a score branch reaches GitHub only through an owner-run command with exact confirmation, and nothing is merged automatically.
task_types:
  - harness_evaluation
  - external_services
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"On 2026-10-02 systemctl --user is-system-running answered running on this machine and loginctl reported Linger=no, so a user timer runs while the owner is logged in.","kind":"bounded_prototype"}
  - {"evidence":"SPEC_EXTERNAL_SERVICES.md requires exact current-user confirmation for pull_request.publish as public_communication, and the policy's task_scope_rule is current_user_request, so an unattended job needs a recorded owner authorization and cannot open a pull request itself.","kind":"existing_mechanism"}
  - {"evidence":"check-external-service-policy.py authorize accepts --confirmed-target and --confirmed-effect for confirmed effects, and gh is authenticated for rectaris/temp_project.","kind":"existing_mechanism"}
completion_conditions:
  - schedule install writes one systemd user service and one daily timer for the scoring clone and a mode-0600 record of the owner's verbatim authorization, budget digest, approval of each exact model and sendable source under its data-use terms, enforceable spending-stop evidence and time; schedule remove deletes all three; neither enables lingering or starts a provider call.
  - schedule run-once refuses without a valid record, holds an exclusive lock, refreshes the scoring clone from the local source dev, runs discover, score and propose-selection in order, stops at the first failure, and writes a bounded summary naming the review branch and remaining budget.
  - Inside a job each relayed inference request is authorized under the recorded authorization only for a model that job's score step selected; a missing, removed or budget-exhausted record denies the request.
  - scores publish <branch> refuses a branch changing anything but the ledger and model map, authorizes git.push and pull_request.publish with exact targets and the owner's confirmation, pushes it and opens one pull request against dev, and never merges.
  - Root SPEC_EXTERNAL_SERVICES.md documents the recorded scheduled authorization and the owner-run publication, evals/README.md documents install, remove, run-once and publish, the module is registered, and no template file changes.
completion_witness_map:
  - {"condition_sha256":"sha256:50ce1aa09b82a24939097af05272732ada085f35b9bfe855a7cc5a4ce671e90a","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:c47543bc6788b8b53f5e860821c5de7de7b7f4ea856194e9b61751a808128696","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:c5c3310512b19b246e57db84233cf9a26c79fcb83a31cb7febc18c035f42b354","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:0e6cdaa5a1e56f17adf3ddee74bffc893cf4af400c6c0ced026b3d619da31fb0","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:1f81b1870614b496c7946f68fe518a98b7554805272e793cee870b40b9ae96fc","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_schedule.py
  - tests/test-agent-eval.py
  - scripts/project_workflow/copier_inventory.py
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - evals/README.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/project_workflow/opencode_go_backend.py
  - scripts/project_workflow/opencode_go_transport.py
  - docs/plan/checked/2026/09/16-31/389-run-read-only-capabilities-through-opencode-v2-api.md
  - docs/plan/backlog/426-score-unmeasured-opencode-go-models-into-a-reviewed-ledger.md
  - docs/plan/backlog/427-select-the-read-only-opencode-go-model-from-the-reviewed-ledger.md
  - scripts/check-external-service-policy.py
required_specs:
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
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
  - New models are detected and measured daily without a manual step, within the committed budget.
  - Removing the schedule stops every scheduled provider call.
  - No push, pull request or merge happens unless the owner runs the publish command with exact confirmation.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:88189ed057e8395c4be5598a73e0ef4f0835e7d5b53da9b6517481368d5199a9","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:34abc262ceac957a0e841d675ea2d8e17c4bfacecda13f65ff8e1af1d321a789","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:a64d3bc099c6441300452a3764301151c80be0ca593ccfef2c1747956d0e1071","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
integration_gates:
  - docs/plan/backlog/427-select-the-read-only-opencode-go-model-from-the-reviewed-ledger.md must reach a checked archive before this plan starts, because the job runs propose-selection.
  - docs/plan/backlog/426-score-unmeasured-opencode-go-models-into-a-reviewed-ledger.md must reach a checked archive before this plan starts, because the job runs score.
checked_summary_ja: モデルの発見、採点、選択の提案をこの機械で毎日実行し、採点のブランチの公開はオーナーが確認して実行したときだけ行う。

## Decisions

- Use a systemd user timer with OnCalendar=daily and Persistent=true; do not use cron or GitHub Actions, and do not enable lingering.
- Read OPENCODE_API_KEY from a mode-0600 EnvironmentFile the owner creates outside the repository; install refuses when it is missing or readable by others, and never writes the key itself.
- Require recorded authorization to cover the exact provider effect, model eligibility, sendable payload, data-use terms and an owner-set spending bound with an enforceable stop condition before any unattended inference. Request-count defaults alone are not spending consent. Missing or stale evidence stops the job before the first request; install and remove never start a provider call.
- Refuse unattended inference for an unreviewed new model until its sending/data-use eligibility and cost boundary are explicitly approved; discovering an id is not permission to transmit source to it. This preserves the daily discovery job while making measurement conditional on prior approval.
- Require the authorization quotation as an install argument and keep it only in machine-local state.
- Publish with gh after the policy checker confirms both effects; the pull-request body lists measured models, data_use fields to review and the provider privacy table link.

## Tasks

- [ ] Before product edits, resolve every predecessor to its checked archive, prepare the parent-direct execution ledger with the reviewer and continuation registries, and record the review-route check.
- [ ] Document the recorded scheduled authorization and owner-run publication in root SPEC_EXTERNAL_SERVICES.md.
- [ ] Implement install, remove and run-once with the lock, clone refresh, step order and summary.
- [ ] Test missing, stale or mismatched model/payload/data-use/spending authorization and ensure no provider request occurs; preserve the request-count limits, lock, cancellation and removal stop behavior.
- [ ] Implement publish with the branch-content guard, policy confirmation, push and pull request, and add cases with an injected unit directory, fake steps and fake gh.
- [ ] Record a passing exact-target adversarial preflight, obtain independent review of the exact in-scope patch through a fresh read-only reviewer, run the focused checks and the unchanged authoritative suites once, then commit and publish through manage-plan-worktrees.py without pushing.

## Validation Notes

- Owner instruction on 2026-10-02, 「提案の方針でプランを作成せよ。」, adopted the proposed design: detect new OpenCode Go model ids on a daily schedule on this machine, measure only unmeasured model and suite combinations within a budget, record scores as a repository ledger that reaches dev only through a pull request the owner merges, and auto-select only for the read-only repository_exploration capability.
- The owner did not set a budget. This plan series uses the conservative committed defaults of two repetitions, two new models and eight runs per day, which the owner changes in evals/model-scoring.json.
- Pull-request creation stays owner-run because pull_request.publish needs exact current-user confirmation; this keeps the owner-merge flow without a policy exception.
