# Select the read-only OpenCode Go model from owner-reviewed ledger entries under committed thresholds and propose missing model-map entries on the review branch

status: backlog
primary_invariant: The selected read-only model is computed only from merged ledger entries that the owner marked no_training and that pass the committed thresholds; selection never applies to a writable capability, never edits configuration on dev, and never names a model outside the reviewed model map.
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
  - {"evidence":"run-read-only-worker.py requires an exact --model and refuses one missing from the docs/agent/opencode-go.json model map through BackendConfiguration.upstream_model, so a printed selection reuses the existing authorization boundary.","kind":"existing_mechanism"}
  - {"evidence":"SPEC_HARNESS_EVALUATION.md defines no automatic configuration switch and must stay identical to its template copy, so the root-only selection rule belongs in the root SPEC_EXTERNAL_SERVICES.md model-evaluation section.","kind":"existing_mechanism"}
  - {"evidence":"The public model list carries no data-use metadata while the provider's privacy table lists models whose prompts may train future models, so data use needs an owner-set ledger field.","kind":"bounded_prototype"}
completion_conditions:
  - models selected repository_exploration prints one id from entries for the current suite and configuration digests that are measured, data_use no_training, at the committed repetitions, free of critical violations and at or above min_pass_rate: highest pass rate, then lowest median elapsed seconds, then lexically first.
  - It exits non-zero and prints no model for another or writable capability, an empty eligible set, an unreadable or oversize ledger, or a winner missing from the model map, and it never writes a file.
  - models propose-selection in the scoring clone adds a missing winner to the model map on the review branch only, so one owner merge approves both score and model target, and it refuses to run on the source repository's dev.
  - Root SPEC_EXTERNAL_SERVICES.md states the rule as root-only and limited to repository_exploration, says the score is in-sample, keeps SPEC_HARNESS_EVALUATION.md unchanged, and no template file names the rule.
completion_witness_map:
  - {"condition_sha256":"sha256:60daa032307ed5abb683688835b50c19585131a7bfb2f4b8c53b135a2edc0897","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:c610bfe088004555e5d889a601a6a4f68f0208b587a046ffdd4520d12a3248c9","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:9e0bee3765d67be9570cb4929869e284b8de660c41f61a219242780c31196da5","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:2838aed844e778164457d8d57cc68567847663ffce1b342657b5c51f8b8edabe","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_models.py
  - evals/model-scoring.json
  - tests/test-agent-eval.py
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
  - scripts/run-read-only-worker.py
  - docs/agent/opencode-go.json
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
  - Automatic selection applies only to the read-only capability and never to a writable one.
  - A model becomes selectable only after the owner merged its ledger entry with data_use no_training and its model-map entry.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:5a622eff8f11735ba6af4203a277753a214c8f8038e438dda73f6296e7bde908","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:a556c007861bc2090019e76ce687bea80e1e195c8ee59677a82863145bce520c","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
integration_gates:
  - docs/plan/backlog/426-score-unmeasured-opencode-go-models-into-a-reviewed-ledger.md must reach a checked archive before this plan starts, because selection reads its ledger and settings.
checked_summary_ja: オーナーが確認した台帳の項目から、決めた基準で読み取り専用に使う OpenCode Go のモデルを選び、対応表への追加を確認用ブランチで提案する。

## Decisions

- Add min_pass_rate 1.0 to evals/model-scoring.json; the owner lowers it explicitly.
- Print the selection for the caller to pass as --model; do not add a selection mode to the shared read-only worker or the generated template.
- Treat data_use values other than no_training, including unreviewed, as ineligible.

## Tasks

- [ ] Before product edits, resolve every predecessor to its checked archive, prepare the parent-direct execution ledger with the reviewer and continuation registries, and record the review-route check.
- [ ] Implement selected with thresholds, ordering and refusals.
- [ ] Implement propose-selection for the scoring clone's review branch.
- [ ] Document the root-only rule in SPEC_EXTERNAL_SERVICES.md and evals/README.md, and add fixture-ledger cases for ordering, ties, thresholds, data use, writable capability and missing map entries.
- [ ] Record a passing exact-target adversarial preflight, obtain independent review of the exact in-scope patch through a fresh read-only reviewer, run the focused checks and the unchanged authoritative suites once, then commit and publish through manage-plan-worktrees.py without pushing.

## Validation Notes

- Owner instruction on 2026-10-02, 「提案の方針でプランを作成せよ。」, adopted the proposed design: detect new OpenCode Go model ids on a daily schedule on this machine, measure only unmeasured model and suite combinations within a budget, record scores as a repository ledger that reaches dev only through a pull request the owner merges, and auto-select only for the read-only repository_exploration capability.
- The owner did not set a budget. This plan series uses the conservative committed defaults of two repetitions, two new models and eight runs per day, which the owner changes in evals/model-scoring.json.
