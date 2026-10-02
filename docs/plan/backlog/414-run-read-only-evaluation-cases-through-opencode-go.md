# Run read-only evaluation cases through the checked OpenCode Go backend with a parent-held credential and a pinned approved runtime

status: backlog
primary_invariant: An OpenCode Go evaluation run executes only a read-only case through the checked OpenCode Go backend with a parent-held credential, a pinned approved runtime digest and a run-private backend configuration, and its records keep the frozen, bounded and not_observed semantics of Codex runs.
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
  - {"evidence":"OpenCodeGoBackend in opencode_go_backend.py accepts an injected BackendConfiguration, an approved binary with its expected SHA-256, a credential source, a per-request authorize callback and a read-only snapshot, so evaluation can enable one model without editing docs/agent/opencode-go.json.","kind":"existing_mechanism"}
  - {"evidence":"The backend sandbox has no network and receives only the relay socket, while the parent relay holds the credential, so OpenCode Go runs need no shared host network namespace and no Docker container.","kind":"existing_mechanism"}
  - {"evidence":"run-read-only-worker.py policy_authorizer calls check-external-service-policy.py authorize for each relayed request, and opencode_go_backend.credential_source reads the key from a named environment variable.","kind":"existing_mechanism"}
  - {"evidence":"Active plan 413 adds tagged read-only case definitions, immutable fixture runs, answer retention and pure grading to agent-eval, which this plan reuses for a second backend after 413 is checked.","kind":"existing_mechanism"}
completion_conditions:
  - A run configuration with backend opencode-go names one exact model id; resolve accepts it only with read-only cases and refuses a writable case, a shared-network environment and an inexact id, and Codex configurations resolve to the same frozen bytes as before.
  - run executes each OpenCode Go cell through OpenCodeGoBackend with a run-private configuration enabling only repository_exploration for that model, the fixture snapshot, the key from --credential-env, the binary checked against --opencode-sha256, and per-request policy authorization; docs/agent/opencode-go.json is never read for the model.
  - Unauthorized, rate-limited, unavailable, status-error and deadline outcomes map to failed, model_unavailable or timed_out without retry, and verify and compare grade OpenCode Go read-only runs exactly as Codex ones.
  - Each record keeps answer bytes, backend status, elapsed seconds, the runtime digest and the forwarded model as observed, marks every unreported value not_observed, and a fake runtime that prints its environment or prompt leaves no credential in any retained artifact.
  - The read-only worker, the OpenCode Go backend and the plan runner behave exactly as before.
  - Nothing under template/ changes and the root inventory still matches.
completion_witness_map:
  - {"condition_sha256":"sha256:76d95dc99d1b6f50cd24f6d48f5bf25b070be46cc126aec2e0e8a648ee80839c","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:c953f7c0da7175f05dc311e665735860cbfc2cfd844c0cf548a16dca9092f438","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:591e2f0fdc627786ec72b1d3a9932755abc7d810582eca2add77efb7af968e30","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:b67c8036b34c891a9f17ee3dbb534b190a0d4a582535ce86bb8fe64d2b9142d6","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:fbe8ed06a90b8d61aa84fc8d80536c8874261d5f6e682e59628bdee34a2ae268","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:508e776c0b1a47208a1ce71ab9f7935463251acacbb80cd3a0c52e95f2ae8995","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_execution.py
  - tests/test-agent-eval.py
  - evals/README.md
  - evals/configurations/opencode-go-glm-5.3.json
  - evals/experiments/opencode-go-read-only-dev.json
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/project_workflow/opencode_go_backend.py
  - scripts/project_workflow/opencode_go_transport.py
  - docs/plan/checked/2026/09/16-31/389-run-read-only-capabilities-through-opencode-v2-api.md
  - scripts/run-read-only-worker.py
  - scripts/project_workflow/worker_backends.py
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
  - python3 tests/test-sandboxed-plan-worker.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Only read-only cases can run on OpenCode Go, with the credential held by the parent and never present in any retained artifact.
  - OpenCode Go runs are frozen, bounded, graded and compared with the same rules as Codex runs, and missing telemetry stays not_observed.
  - Evaluation never changes the project OpenCode Go configuration or the behavior of the existing read-only worker.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:dd8892799675bba9c0ba330bbf3b8b88943c65f9d99e265b57aa51caa1a1df93","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:fedf7ab54eb527428ea62d22d6c3f460926847773711fcf83a7d2d024975575b","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:133375e4710403f629e48c4cfb488b1a17d22a6ccabdb93e238ea4a7f9d47f06","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
integration_gates:
  - docs/plan/checked/2026/10/01-15/413-connect-read-only-evaluation-runtime.md must reach a checked archive before this plan starts, because this plan reuses its read-only definitions, execution and grading.
checked_summary_ja: 読み取り専用の評価課題を、親が資格情報を持ち、承認済みの実行ファイルに固定した OpenCode Go の実装で実行する。

## Decisions

- Take the credential only from --credential-env, defaulting to OPENCODE_API_KEY, and never from a file, configuration or argument value.
- Require --opencode-bin and --opencode-sha256 at run time and record the digest in every execution record; verify refuses an experiment whose runs carry different digests.
- Build the BackendConfiguration in memory per run from the frozen configuration and the repository limits; enable only repository_exploration.
- Run on the host without Docker: the OpenCode sandbox has no network, and only the parent relay reaches https://opencode.ai.
- Keep validation offline with a fake runtime and fake relay; one real run against glm-5.3 is an optional owner-run check documented in evals/README.md, not a completion witness.

## Tasks

- [ ] Before product edits, resolve every predecessor to its checked archive, prepare the parent-direct execution ledger with the reviewer and continuation registries, and record the review-route check.
- [ ] Add the opencode-go configuration kind and its resolve-time refusals.
- [ ] Execute OpenCode Go cells through the backend with the run-private configuration, credential source, approved binary and per-request authorization, and record observed evidence.
- [ ] Add fake-runtime cases for success, refusal of writable cases, credential echo, each upstream failure status, deadline and digest mismatch; ship the example configuration and experiment and document the route.
- [ ] Record a passing exact-target adversarial preflight, obtain independent review of the exact in-scope patch through a fresh read-only reviewer, run the focused checks and the unchanged authoritative suites once, then commit and publish through manage-plan-worktrees.py without pushing.

## Validation Notes

- Owner instruction on 2026-10-02, 「提案の方針でプランを作成せよ。」, adopted the proposed design: detect new OpenCode Go model ids on a daily schedule on this machine, measure only unmeasured model and suite combinations within a budget, record scores as a repository ledger that reaches dev only through a pull request the owner merges, and auto-select only for the read-only repository_exploration capability.
- The owner did not set a budget. This plan series uses the conservative committed defaults of two repetitions, two new models and eight runs per day, which the owner changes in evals/model-scoring.json.
