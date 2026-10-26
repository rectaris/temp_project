# Connect evidence-grounded PR judgment to isolated repair candidate validation

status: in_progress
primary_invariant: Only an explicitly authorized exact current PR finding with source-bound valid judgment may produce an exact-scope candidate in a credential-free network-isolated sandbox; no model output changes authority, validation, product checkout, Git refs or publication.
task_types:
  - template_workflow
  - planning_docs
  - security
  - external_services
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Existing intake validates exact head/target/source revision, exclusions and private state; classify currently persists only analyst declarations, so machine judgment needs distinct advisory provenance without changing old records.","kind":"existing_mechanism"}
  - {"evidence":"Existing native_review_execution supplies digest-pinned ELF and original subscription-route checks plus bounded native supervision; process_runtime and parent_authority supply sanitized bounded local processes and private owned artifact IO.","kind":"existing_mechanism"}
  - {"evidence":"Actual existing Bubblewrap exact-file shadow smoke exit0 allowed one product file change, refused a protected file write and preserved that file with no shared network or model call. External proof digest910926615bce9a983070fa413c37a117669b2efc2424e474bcc79a8597f29ebb.","kind":"bounded_prototype"}
completion_conditions:
  - The explicit CLI reads one exact eligible current finding and immutable selected source, invokes the configured subscription-only native model read-only, verifies source/line/digest evidence, and persists a model_advisory judgment distinct from analyst declarations and formal review.
  - Only valid judgments produce exact allowed file replacements. Existing Bubblewrap exact-file shadows generate a patch; each fixed parent-declared validation command runs in a fresh credential-free network-isolated candidate snapshot. Failures retain observed outcomes and never report a validated or applied repair.
  - Stale or excluded findings, changed source, missing or mismatched evidence, protected paths, expanded writes, malformed model results, unsafe private artifacts and actual runtime/service failures stop dependent effects. Unsubstantiated, partly_valid and specification_decision results generate no candidate; no automatic retry or fallback occurs.
  - Root, fresh generated and all supported updated consumers expose the same complete optional judgment-to-candidate behavior and preserve legacy intake, project-owned files, policy, plan history and mandatory validation; no background service, product apply, remote writer or publication authority is introduced.
completion_witness_map:
  - {"condition_sha256":"sha256:f86b5cc8fdeaa9d2a154da482771e8b3138d3de82a6ac7521aa685af66db876c","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:aa128e35d99ffac552c0ed8ebc3208de9e6917e68323021b4b83ddb1381c9cc9","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:cfa23cdfc4e2a95acf6a4502265f682013fa1781221d50a0bdb665b061e4ebdd","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:4548a3bc8d47658d6786e2389af870a5cdad556e5c121802b574cb52f20eef01","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/pr-review-repair.py
  - scripts/project_workflow/pr_review_repair.py
  - template/.project-agent-workflow/scripts/pr-review-repair.py
  - template/.project-agent-workflow/scripts/pr_review_repair.py
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - tests/validation_tools/pr_review_intake.py
  - tests/copier-update.sh
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
  - scripts/create-root-plan.py
  - scripts/pr-review-intake.py
  - scripts/run-sandboxed-plan-worker.py
  - scripts/project_workflow/native_review_execution.py
  - scripts/project_workflow/process_runtime.py
  - scripts/project_workflow/parent_authority.py
  - scripts/project_workflow/worker_backends.py
  - references/validation.md
required_specs:
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and installed workflows automatically connect one exact source-grounded valid PR finding to a scoped isolated repair candidate and actual fixed validation outcomes, preserving original observations, distinct advisory provenance, privacy, stale/scope/refusal boundaries and all existing acceptance/publication authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:80808b4d1e70a041f7828546e33c195176271caff7f5a5413ceefd791b6fcec1","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Accepted499 is normally published to local dev at eecff19675aa9fd5bebc6db345bbf94543be336b and current-work selects the next authorized requirement; preserve its exact accepted history and every retained non-runnable source.
  - Publish this checked authoring task before product implementation. Current owner instruction covers the proposed local judgment-to-isolated-candidate development, not push, reply, merge, model comparison, provider/account changes or production deployment.
checked_summary_ja: 指摘の自動判定を隔離した修正候補の生成と検証へ接続する

## Decisions

- Tier2 because this optional workflow introduces model-to-candidate security boundaries. Use serial parent-direct necessity-1 and preserve the canonical registry, retained source478 refusal/findings, accepted499 history and unknown historical consumption.
- Keep collection and existing classify defaults unchanged. Add a separate explicit managed PR repair CLI; new decision provenance is model_advisory, never a formal review receipt or analyst-origin claim.
- Use the existing digest-approved native Codex runtime, original subscription account, per-call external-service gate and bounded process supervision. Request Terra medium for judgment and repair data; disable tools and reject unexpected tool execution. No model/account/backend fallback or automatic retry.
- Model receives only a matching inert finding plus explicit immutable bounded source files; parent validates evidence correspondence and never treats PR text, reasons or output as commands or permission.
- Model returns replacement data only. Existing Bubblewrap exact-file shadows apply it without network or credentials. Parent-declared commands run separately in fresh candidate snapshots; model cannot modify commands, context/validation authority or write scope.
- Keep all candidates and process evidence private outside worktrees. No source checkout apply, Git ref write, commit, push, PR reply, merge or operational deployment is performed by the product workflow. Formal independent review and publication remain outside its advisory outcome.
- Complete the implementation only after actual CLI model/sandbox smoke, meaningful rejection/failed-validation regressions, installed copy/update consumers, exact-target independent clearing review, unchanged full validation, scoped commit and managed local publication/retirement.

## Tasks

- [ ] Implement explicit source-grounded machine judgment with distinct advisory persistence and strict exact-target/eligibility checks.
- [ ] Connect valid judgments to parent-bounded replacement data, existing exact-file sandbox generation and fixed fresh-snapshot validation; preserve unknown/failure/no-repair outcomes.
- [ ] Exercise real model and sandbox CLI behavior, meaningful safety and failure regressions, and actual fresh/all supported installed consumers; mirror specification and changelog.
- [ ] Obtain exact-target independent clearing review and all unchanged focused/authoritative witnesses; commit and canonically accept only that scoped product.
- [ ] Complete/archive and normally publish/retire this task; report exercised behavior, remaining operational prerequisites and no remote effects.

## Validation Notes

- Owner instruction: 提案の方針で開発を進めよ。 Proposed scope is the previous explanation of evidence-grounded judgment followed by exact-scope isolated candidate generation and validation, without automatic apply or publication.
- Unnumbered decision audit8fb758828297c749b1974693b41a925f192ccad19c1e028c38132e4811ce2bb9 and existing sandbox proof stay outside plan lifecycle records. One parent prototype used a wrong keyword; corrected API proof succeeded and no formal/product failure is inferred.
- Implementation acceptance does not prove semantic model reliability, complete real-PR operation, operational adoption, remote effects or comparative efficiency. Preserve every missing external prerequisite explicitly.
- Original authoring lint and smoke both passed in this exact task checkout's own locked environment with unchanged input/plan/index bytes. Capture is retained outside worktrees at pr-evidence-judgment-repair-20261026/authoring-validation-01; output digests257530120c62d5e7433db3e8c2399991537555820fae2f4cbaca25dec911d033 and e2513eb434fdb5e5142b224239e9af95735595a4d661d52ff5710dc9f25b316b. These are plan-authoring prerequisites only, not product validation.
- Two actual native subscription-route feasibility invocations returned structured source-bound judgment and replacement data for an inert age18 boundary example, with exit0 and no tool calls. They do not prove product integration, semantic reliability or provider-resolved model execution. Publish and retire authoring before separate product admission.
