# Score catalog models that lack a measurement for the current read-only suite into a ledger change on a local review branch

status: backlog
primary_invariant: A ledger entry exists only for a model whose runs were frozen, executed and independently verified for the current suite and configuration digests, its values come only from verify records, and scoring never commits to dev, pushes, or exceeds its committed budget.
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
  - {"evidence":"agent-eval.py resolve, run and verify already freeze an experiment, execute each cell once and grade it independently of the model's own claims; the OpenCode Go configuration kind and the catalog come from the two gated predecessor plans.","kind":"existing_mechanism"}
  - {"evidence":"Experiment definitions must live under evals/ of the repository that resolves them, so scoring generates them inside a dedicated scoring clone instead of the owner's checkout.","kind":"existing_mechanism"}
  - {"evidence":"The OpenCode Go transport admits only the chat_completions protocol, while the provider documentation routes some models through responses or messages, so a model can be listed but not measurable through this route.","kind":"existing_mechanism"}
completion_conditions:
  - agent-eval.py models score keys each measurement by exact model id, read-only suite digest, OpenCode Go configuration-template digest, approved runtime digest, evaluation runner and grader digests, and protocol digest, and selects only catalog models with no ledger entry for that key and not listed in excluded_models, oldest first-seen first.
  - Request-count limits remain enforced with budget_exhausted. Before any provider request, score requires a current owner-approved spending bound with an enforceable stop condition and approval of the exact model and sendable source under its data-use terms; missing evidence denies inference.
  - For each selected model, score generates the configuration and experiment only inside a dedicated scoring clone, runs resolve, run and verify in order, and records not_measurable with the observed status when every run ends model_unavailable or failed upstream, without retrying.
  - evals/scores/opencode-go.json schema 1 holds one sorted entry per key with per-task pass, fail, timeout and unavailable counts, median elapsed seconds, observed tokens or not_observed, verify record digests, the date and data_use unreviewed, and never holds answers, prompts or credentials.
  - score commits only the ledger change to a local branch scores/opencode-go/<date> in the scoring clone, never to dev and never pushed; a later invocation the same day extends that branch, and an unchanged ledger makes no commit.
completion_witness_map:
  - {"condition_sha256":"sha256:77ceb48307aecd66b99a5eecf929da5cfe4caf89528954de0253d86478c1d5d7","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:2fc9178f488e70f7da3fc290be6c5f6bb237c74f48b1aef17703a030714ad9e3","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:596540c837780cafae6674c8ccda6f8c1849a5229ac82b4dafa7ab24072ffa24","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:437d18c634eaf61dc26890f688f9fb0a3a7d7d6c4a5fba18e892a5c7e586e4e9","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:1c99e8b899c96d17891cecbceba82e2b3c2afeb14087059b7b8e5c03bf3360fd","witness":"python3 tests/test-agent-eval.py"}
write_scope:
  - scripts/agent-eval.py
  - evals/model-scoring.json
  - scripts/project_workflow/agent_eval_models.py
  - tests/test-agent-eval.py
  - evals/scores/opencode-go.json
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
  - docs/plan/checked/2026/10/01-15/414-run-read-only-evaluation-cases-through-opencode-go.md
  - docs/plan/backlog/425-discover-opencode-go-models-into-a-local-catalog.md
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
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Only model and suite combinations without a ledger entry are measured, within the committed budget.
  - Scores derive only from independently verified records, and failed or unmeasurable models stay recorded.
  - Nothing is pushed, merged or committed to dev automatically.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:4de32de2e26e47fbcbc78704b29388257ec3649c21643d4131458d80eea0f3dc","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:cde34caf19391f9f657220ab60ab0fd6a639e2377505916a86ea683b9acdb21f","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:44693bd65a602d7caa1927b0ec4f3242d41baf823cc3858db21c58b9f2b87190","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
integration_gates:
  - docs/plan/backlog/425-discover-opencode-go-models-into-a-local-catalog.md must reach a checked archive before this plan starts, because score reads its catalog.
  - docs/plan/checked/2026/10/01-15/414-run-read-only-evaluation-cases-through-opencode-go.md must reach a checked archive before this plan starts, because score runs OpenCode Go read-only cells.
checked_summary_ja: 現在の読み取り専用の課題群で未測定のモデルだけを採点し、台帳の変更を手元の確認用ブランチに残す。

## Decisions

- Ship evals/model-scoring.json with repetitions 2, models_per_invocation 2, models_per_day 2, runs_per_day 8 and an empty excluded_models list, and ship an empty schema-1 ledger.
- Keep the scoring clone at ~/.local/state/project-agent-workflow/model-scoring/clone, cloned from the local source repository's dev, and keep all evaluation artifacts inside it.
- Record not_measurable instead of parsing the provider documentation to predict the protocol; a later catalog change or an owner edit of the entry permits remeasurement.
- Treat the committed request-count defaults as request limits, not an approved monetary budget. A live invocation must bind an explicit owner spending bound, its enforceable measurement or reservation method, exact model and approved payload/data-use evidence before dispatch; unknown prices or unobservable spend do not silently satisfy the bound. Fake tests use inert sentinels and make no provider request.
- Keep sending approval separate from ledger data_use review. A model cannot be measured while its sendable payload and data-use terms remain unapproved; the resulting ledger still starts unreviewed and selection retains its separate owner-merge rule.
- Bind measurement freshness to runtime, runner, grader, protocol and source/configuration digests. An unchanged model id alone never proves an unchanged provider implementation; leave provider revision unknown and require an explicit owner or catalog revision for remeasurement after a suspected change.
- State in the ledger README section that the score is in-sample on the read-only suite and is not a held-out improvement claim.

## Tasks

- [ ] Before product edits, resolve every predecessor to its checked archive, prepare the parent-direct execution ledger with the reviewer and continuation registries, and record the review-route check.
- [ ] Add the committed settings and the empty ledger, and implement the measurement key and unmeasured selection with the daily budget.
- [ ] Add fake cases refusing inference before missing spending, data-use or payload approval; test exhausted counts and bounds, and invalidating stale measurement keys after each pinned implementation digest changes.
- [ ] Generate per-model definitions in the scoring clone and run resolve, run and verify, recording measured or not_measurable entries.
- [ ] Commit ledger changes to the dated local review branch only, add fake-run cases for every rule above, and document score.
- [ ] Record a passing exact-target adversarial preflight, obtain independent review of the exact in-scope patch through a fresh read-only reviewer, run the focused checks and the unchanged authoritative suites once, then commit and publish through manage-plan-worktrees.py without pushing.

## Validation Notes

- Owner instruction on 2026-10-02, 「提案の方針でプランを作成せよ。」, adopted the proposed design: detect new OpenCode Go model ids on a daily schedule on this machine, measure only unmeasured model and suite combinations within a budget, record scores as a repository ledger that reaches dev only through a pull request the owner merges, and auto-select only for the read-only repository_exploration capability.
- The owner did not set a budget. This plan series uses the conservative committed defaults of two repetitions, two new models and eight runs per day, which the owner changes in evals/model-scoring.json.
