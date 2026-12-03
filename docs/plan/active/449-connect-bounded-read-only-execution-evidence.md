# Connect bounded read-only request, native start/read and result evidence without authority

status: deferred
completion_deferred_reason: Preserve the stopped legacy execution, complete candidate and unmet acceptance while the owner-authorized necessity-based controller is implemented; this lifecycle deferral grants no old-run reopening or historical finding clearance.
primary_invariant: Correlated read-only execution evidence remains bounded advisory data: it matches the actual parent request, observed native session and admitted reads without granting execution, formal review, acceptance, lifecycle, budget or external-effect authority.
task_types:
  - template_workflow
  - read_only_delegation
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual OpenCode2.0.28 synthetic guide read passed unchanged completion audit; safe instrumentation observed ses_* identity, read(path) input and completed tool state. Native trace feasibility receipt is local; no product or old refused target changed.","kind":"bounded_prototype"}
  - {"evidence":"Current trusted API audit already verifies fresh user/session, ordered durable events, tool settlement and final text. Existing process evidence, validator, evaluation events and source-digest registration can carry one bounded projection without a new transcript channel.","kind":"existing_mechanism"}
  - {"evidence":"Live producer/consumer and exact root/flat counterparts mapped; fake V2 sandbox and byte-rebound evaluation tests already exercise completion, missing provenance, failures and exact raw answers. Historical benchmark fixtures remain immutable.","kind":"existing_mechanism"}
completion_conditions:
  - Live invocation and evaluation bind each evidence artifact to the exact parent request and source snapshot; mismatched request, context, session or read identities are refused without upgrading advisory authority.
  - Successful actual native audit exports bounded observed session/start/read/result metadata with admitted path/digest and supported range; failed, empty, missing and capped observations remain distinguishable and contain no raw prompt, source or credentials.
  - All live process-evidence producers and validators use the new exact schema in root and generated layout; native resolution still states process_started:false, defaults/permissions remain unchanged and historical fixed inputs stay byte-identical.
  - Existing evaluation events retain the projection and verifier cross-checks it with recorded request/process/raw-answer provenance; forged or byte-rebound inconsistent records refuse while raw answers, scorer and acceptance authority remain unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:ef3e0226c726559d6883ae9f90ee9c3615fd6ec4f10c7961332165245a41bb4e","witness":"bash -c 'python3 tests/test-sandboxed-plan-worker.py && python3 tests/test-agent-eval.py'"}
  - {"condition_sha256":"sha256:b9c7698e4a0454974bd1f39c6b3850e88f4056e11931da92389eac395d556523","witness":"bash -c 'python3 tests/test-sandboxed-plan-worker.py && python3 tests/test-agent-eval.py'"}
  - {"condition_sha256":"sha256:c36fb73025195a658709abbcb09ce3c8a99d55cf0be17e0ea72e805fb94887b2","witness":"bash -c 'python3 tests/test-sandboxed-plan-worker.py && python3 tests/test-agent-eval.py'"}
  - {"condition_sha256":"sha256:a82502a18306bff80d946e1cb00f1545922717b05aa169a4d808e43c795b3253","witness":"bash -c 'python3 tests/test-sandboxed-plan-worker.py && python3 tests/test-agent-eval.py'"}
write_scope:
  - scripts/project_workflow/worker_backends.py
  - template/.project-agent-workflow/scripts/worker_backends.py
  - scripts/project_workflow/opencode_go_backend.py
  - template/.project-agent-workflow/scripts/opencode_go_backend.py
  - scripts/run-read-only-worker.py
  - template/.project-agent-workflow/scripts/run-read-only-worker.py
  - scripts/project_workflow/agent_eval_execution.py
  - scripts/project_workflow/agent_eval_verification.py
  - tests/opencode_go_helpers.py
  - tests/test-agent-eval.py
  - .codex/skills/capability-delegate/references/worker-contract.md
  - template/.project-agent-workflow/skills/capability-delegate/references/worker-contract.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/agent/capability-registry.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
focused_validation:
  - bash -c 'python3 tests/test-sandboxed-plan-worker.py && python3 tests/test-agent-eval.py'
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Each current read-only request exposes bounded, source-linked actual start/read/result evidence that its parent can verify, with honest unknowns and mismatch refusal across root/generated and evaluation workflows; no formal-review, security, lifecycle, validation or budget authority changes.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:d65eab11ffdc6286be44d2591a06a1c917330762fe0171a452a74235d5361d5f","stage":"focused","witness":"bash -c 'python3 tests/test-sandboxed-plan-worker.py && python3 tests/test-agent-eval.py'"}
checked_summary_ja: 読取り要求と実起動、読取り、結果の記録を権限変更なしで接続する

## Decisions

- Extend existing read_only_evidence with one exact bounded execution projection and cleanly migrate live process-evidence callers; keep native resolution schema/output and four-field model answer unchanged.
- Parent creates request identity before dispatch; bind task/model/source digests and optional explicit review/run/task context. Preserve requested-versus-observed identity; no source contents, prompt, raw tool output, credentials or inferred provider model in trace.
- Retain audited successful read observations in the existing trusted result record; bind native session/user/terminal and read identity/digest. Preserve incomplete, failed, no-read and capped states without turning absence into success.
- Existing evaluator stores enriched evidence in events.jsonl; preserve raw-answer observer bytes and grading, cross-check correlated metadata against parent process/request evidence. No new scorer, evidence channel, writable route or framework.
- New feature is genuinely independent of447 and the refused21-path Issue18 review. Their candidates, findings, stopped runs and budgets remain unchanged; no retrospective admission or new budget to old work.

## Tasks

- [ ] Before product edits, publish this active plan, prepare its exact plan task worktree and execution genesis, obtain a real first-prompt native review-route manifest and pass the unchanged execution gate. Diagnostic or SDK outputs cannot substitute.
- [ ] Implement exact bounded trace helpers, request identity/digest/context and process/native observation fields in existing modules. Emit metadata only from trusted parent/driver observations and validate every live handoff.
- [ ] Migrate live CLI/evaluation consumers and deterministic fake-native/flat-layout/tamper fixtures; preserve historical manifest/source/gold, disabled defaults and unchanged permission/failure precedence.
- [ ] Exercise actual latest native read path on one nonsecret synthetic fixture and obtain independent exact-target review/receipt. Use only subscription access with Extra Usage OFF; do not replay the completed8-cell comparison.
- [ ] Run focused behavior witnesses and unchanged full validation, then parent acceptance/publication; retain candidate and history on legitimate stops. Update existing mirrored contract guidance and changelog after behavior proof.

## Validation Notes

- Owner instruction: この順序で自律的に開発作業をせよ。 Accepted optionA/source/training/subscription boundaries remain unchanged; this authoring grants no operational adoption of a replacement controller.
- One synthetic native feasibility run observed actual2.0.28 session/read metadata through unchanged audit. Source/caller mapping by2 read-only SDK scouts is advisory and parent-checked; no formal receipt or product acceptance is claimed.
- 447 source lifecycle is aligned to its existing withheld-acceptance hold only to keep serial index truthful; its preserved dirty checkout, entire candidate, requirements, stop reasons and consumed budgets are untouched.
