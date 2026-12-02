# Run read-only evaluation cases through the checked OpenCode Go backend with a parent-held credential and a pinned approved runtime

status: checked
implementation_mode: parent_direct
standing_continuation_authorization: 作業を進めて良い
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
  - {"evidence":"Checked plan 413 adds tagged read-only case definitions, immutable fixture runs, answer retention and pure grading to agent-eval, which this plan reuses for a second backend after 413 is checked.","kind":"existing_mechanism"}
completion_conditions:
  - A run configuration with backend opencode-go names one exact model id; resolve accepts it only with read-only cases and refuses a writable case, a shared-network environment and an inexact id, and Codex configurations resolve to the same frozen bytes as before.
  - run executes each OpenCode Go cell through OpenCodeGoBackend with a run-private configuration enabling only repository_exploration for that model, the fixture snapshot, the key from --credential-env, the binary checked against --opencode-sha256, and per-request policy authorization; docs/agent/opencode-go.json is never read for the model.
  - Unauthorized, rate-limited, unavailable, status-error and deadline outcomes map to failed, model_unavailable or timed_out without retry, and verify and compare grade OpenCode Go read-only runs exactly as Codex ones.
  - Each record retains the exact bounded UTF-8 final-answer bytes before backend parsing, at most 64 KiB, with parent-collected digest, size and collection status; it keeps backend status, measured elapsed boundary, approved runtime digest and forwarded model separate from unobserved provider identity, rejects missing, oversized or redacted answers, and retains no credential.
  - The existing read-only worker, default OpenCode Go backend calls and plan runner retain their behavior; only evaluation opts into a parent-owned raw-answer collector and the stricter 64 KiB limit, and backend-native verify and compare rederive the same pure grading and critical-write decision without fabricating Codex launch or telemetry provenance.
  - The evaluation controller, configurations and examples stay root-only; the established root and generated OpenCode Go backend pair receives only the identical backward-compatible opt-in raw-answer boundary, and the existing inventory and alignment checks pass.
completion_witness_map:
  - {"condition_sha256":"sha256:76d95dc99d1b6f50cd24f6d48f5bf25b070be46cc126aec2e0e8a648ee80839c","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:c953f7c0da7175f05dc311e665735860cbfc2cfd844c0cf548a16dca9092f438","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:591e2f0fdc627786ec72b1d3a9932755abc7d810582eca2add77efb7af968e30","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:f01ae0668c62fc494943296dbfe5f7f9a753d74672fd0a2e00a4353fcb717916","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:11fb2f310f6d9acc34518f8feb1a40eb1c2a3f53d498ccd1f82146e64c3e05fe","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:c526ea3ec3143103777f5d2f8e36b94e028e131830a0a71b61616e7bf69b7275","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_execution.py
  - tests/test-agent-eval.py
  - evals/README.md
  - evals/configurations/opencode-go-glm-5.3.json
  - evals/experiments/opencode-go-read-only-dev.json
  - scripts/project_workflow/agent_eval_verification.py
  - scripts/project_workflow/opencode_go_backend.py
  - template/.project-agent-workflow/scripts/opencode_go_backend.py
  - tests/opencode_go_helpers.py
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
- Add a backward-compatible opt-in parent-owned raw-answer collector and byte limit to the established root and generated OpenCode Go backend pair. Capture exact UTF-8 bytes before whitespace trimming, fence removal or JSON parsing; evaluation selects 64 KiB and never substitutes canonical serialization for raw-answer evidence. Existing callers keep their current default limit and evidence shape.
- Extend agent_eval_verification.py with a strictly tagged OpenCode read-only branch for backend-native command, mount, runtime and relay provenance; keep the Codex branch unchanged. Never call a forwarded model id an observed provider model.
- Preflight each backend independently before starting cells. OpenCode-only experiments must not stage Codex auth or read the project OpenCode model configuration. Preserve pure grading, parent source observation and critical-write refusal on verify and compare.
- Keep validation offline with a fake runtime and fake relay; one real run against glm-5.3 is an optional owner-run check documented in evals/README.md, not a completion witness.

## Tasks

- [x] Before product edits, resolve every predecessor to its checked archive, prepare the parent-direct execution ledger with the reviewer and continuation registries, and record the review-route check.
- [x] Add the opencode-go configuration kind and its resolve-time refusals.
- [x] Execute OpenCode Go cells through the backend with the run-private configuration, credential source, approved binary and per-request authorization, and record observed evidence.
- [x] Add backend-native verification and comparison cases for strict record shape, raw-answer size and digest, source observation, nonempty write patch, unknown integrity, malformed or tampered evidence and mixed runtime digests.
- [x] Add raw-answer tests for whitespace, fence, invalid UTF-8, exactly 64 KiB and 64 KiB plus one; preserve legacy backend default behavior and mirror parity.
- [x] Add fake-runtime cases for success, refusal of writable cases, credential echo, each upstream failure status, deadline and digest mismatch; ship the example configuration and experiment and document the route.
- [x] Record a passing exact-target adversarial preflight, obtain independent review of the exact in-scope patch through a fresh read-only reviewer, run the focused checks and the unchanged authoritative suites once, then commit and publish through manage-plan-worktrees.py without pushing.

## Validation Notes

- Owner instruction on 2026-10-02, 「提案の方針でプランを作成せよ。」, adopted the proposed design: detect new OpenCode Go model ids on a daily schedule on this machine, measure only unmeasured model and suite combinations within a budget, record scores as a repository ledger that reaches dev only through a pull request the owner merges, and auto-select only for the read-only repository_exploration capability.
- The owner did not set a budget. This plan series uses the conservative committed defaults of two repetitions, two new models and eight runs per day, which the owner changes in evals/model-scoring.json.

- Owner-directed issue and plan reconciliation on 2026-10-03 adds the verifier and mirrored opt-in backend boundary to the implementation scope while preserving the three acceptance items and both authoritative commands. The 413 raw-answer contract is not weakened. Product implementation waits for the parent to confirm local-plan and GitHub-issue consistency.
- Review transport and any process exception must be admitted specifically for this plan; prior 407, 412 or 413 exceptions grant no authority here. Real inference, spending, credential changes and external publication remain separate from offline completion.

- On 2026-10-03 the owner answered 「作業を進めて良い」 to the plan-414-specific start proposal (owner message Sentinel_3d4820b5910c8191afb73fc9d7d7295e, relayed by the parent). This verbatim quotation is the standing authorization at plan start, bounded by that proposal: the fixed eleven write paths and three acceptance items, at most two formal reviews cumulatively, one eligible ordinary continue, one initial route check and at most one necessary child route check, four model starts in total, each at most 1200 seconds. No continue-final, continue-fourth-review, budget reset or safety change is authorized.
- Local review uses only the existing change_reviewer Sol/high/read-only settings and existing authentication, with distinct genuine runtime logs, exact initial packet, zero inherited turns, observed tools and transcript. Missing evidence, congestion, timeout, access failure or unresolved High/Medium after the second formal review stops execution; no repeated probe or backend fallback is authorized. Real OpenCode inference, paid comparison, external push and persistent permission changes remain excluded.

- Offline product validation completed on 2026-10-03 against source 226f2adaaa41f200570d1d0518bf37074a15eedd: python3 tests/test-agent-eval.py passed 136 tests, python3 tests/test-sandboxed-plan-worker.py passed 330 tests, and python3 scripts/check-copier-template.py passed. The unchanged authoritative commands scripts/lint-project-workflow.sh and tests/smoke.sh each passed once for the final owner correction, in 596.938 and 141.991 seconds. Reports and raw review evidence remain outside the repository under /tmp/temp-project-414-implementation-20261003.
- Four genuine Sol/high/read-only formal reviews used four distinct sessions. The initial credential redaction defect and subsequent authorization, deadline and raw-answer observations were corrected within the recorded epochs. The fourth review retained one Medium finding: a collected raw answer could disagree with the completed backend projection. Every stopped epoch-0 through epoch-3 ledger was preserved byte for byte, and no fifth review or extra model start was used.
- The separately authorized owner-resolution run plan414-owner-resolution-20261003 corrected only scripts/project_workflow/agent_eval_verification.py and tests/test-agent-eval.py. It compares findings, unresolved_questions, confidence and escalation_reason parsed from the retained raw bytes with completed backend evidence, and refuses sandbox start failures claiming child or upstream activity. Red tests reproduced the original false acceptance; unchanged expectations and the corrected implementation passed.
- After the parent presented the exact correction and all successful validation results, the owner instructed: 「一度temp_projectをすべて完了させる方向で進める。なるべく処理は早めに終わらせたいので並列して開発できる部分は並列して開発を進めること。」 This separate acceptance was recorded with owner-accept against resolution identity sha256:d992f5c797c0a770c74ee33e9b12f87a6569287667af4e15ce107ae5afe8d769 and the exact focused and authoritative validation events. Completion and archive gates passed before the accepted product commit 7ef9ec35d30bdc07f78d0c79517ff149fa706ad0.
- The product commit contains exactly the accepted eleven-file patch sha256:f4ef0e2b1e8758600e7021bcbfa0d7266de6364e52a1dfc16f3a22d03ef1131a. Projection equality checks semantic correlation, not authentication of original bytes or protection against coherent host-side replacement of all evidence. No real provider comparison, spending, persistent authentication change, remote push or release was performed; those remain separately authorized operations.
