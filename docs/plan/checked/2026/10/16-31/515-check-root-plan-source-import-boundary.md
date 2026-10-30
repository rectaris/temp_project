# Check the known root plan-source module import boundary without executing it

status: checked
primary_invariant: Full root policy inspects only declared imports in the accepted root-only plan-source module as data, rejects relative/non-stdlib declarations and unavailable or invalid source without executing it, and preserves single-plan admission, other checks, generated inputs, validation authority and retained history.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Accepted514 documents a stdlib-only direct-import boundary for copier_plan_alignment.py. Two actual disposable-copy root-policy CLI runs both passed: the accepted unit and a project-import counterexample. Neither executed its marker. Original observation sha256:07621bf53c4c5e1b38f6acba6dae31b9d268a038cc76814c3b3f967f2c4ce8d7.","kind":"reproduced_defect"}
  - {"evidence":"An external data-only ast prototype accepts current/other stdlib declarations and refuses direct, relative, mixed and nested project imports plus invalid syntax. It never imports the target. Seven observed cases: sha256:c0ffae3a6e050f5b404c840c0fd2613e0a6e7619d49a8a102c882f5700c0ccfd.","kind":"bounded_prototype"}
  - {"evidence":"Root policy has fail/read, one full CLI, and a separate early-return --check-plan-admission. Existing PlanValidationCommandsTest.load_root_policy sets a temporary ROOT; its aggregator is already registered. The policy script is root-only and outside prospective necessity_control_paths. Four existing files suffice.","kind":"existing_mechanism"}
completion_conditions:
  - The full root policy detects the accepted unit's relative and non-stdlib import declarations without executing it, accepts stdlib declarations and refuses unreadable or invalid source. Real CLI smoke and boundary regressions pass; admission, other checks and original validation remain unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:043ef774b25b9e292c9d0b638d6d88a06c864653adf1ff3fe7616ca4d89f1e9e","witness":"python3 tests/test-validation-tools.py PlanValidationCommandsTest.test_root_policy_plan_source_import_boundary PlanValidationCommandsTest.test_root_policy_plan_source_import_read_failures"}
write_scope:
  - scripts/check-root-agent-policy.py
  - tests/validation_tools/plan.py
  - references/template-development.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - scripts/project_workflow/copier_plan_alignment.py
  - docs/plan/checked/2026/10/16-31/514-place-plan-source-checks-in-a-root-module.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py PlanValidationCommandsTest.test_root_policy_plan_source_import_boundary PlanValidationCommandsTest.test_root_policy_plan_source_import_read_failures
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - For copier_plan_alignment.py only, full root policy checks all lexical import declarations as data against host stdlib names; rejects relative/non-stdlib or unavailable/invalid source without execution; preserves admission and other checks. Real CLI and regression evidence, exact-target native clearance and unchanged mandatory validation establish it.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:bc690c2347f793b7eb0e25cd62a4fc52ed591eb517a37b37f03b78f2e98d39e8","stage":"focused","witness":"python3 tests/test-validation-tools.py PlanValidationCommandsTest.test_root_policy_plan_source_import_boundary PlanValidationCommandsTest.test_root_policy_plan_source_import_read_failures"}
checked_summary_ja: Root用plan検査moduleの既知のimport境界を検出する

## Decisions

- Tier1 serial parent-direct work has one indivisible acceptance item and exactly four existing product paths. Accepted514 is checked, locally published and retired. Its module placement is not reopened. Keep adopted necessity-1 Git7501/B2 controls, canonical registry, cumulative known/unknown history, eight deferred obligations and source478 non-runnable.
- In scripts/check-root-agent-policy.py add one cohesive AST-based check of the fixed scripts/project_workflow/copier_plan_alignment.py path to the existing full CLI after required files. Do not invoke/import/execute the target. Keep --check-plan-admission early return, all other checks, policies and mandatory validation unchanged.
- Accept each absolute import whose root name is in the executing Python sys.stdlib_module_names. Reject every relative ImportFrom and non-stdlib alias, including mixed imports, from-imports and nested declarations. Reject read/decode/syntax failures through the existing policy failure path. Add no size cap, hard-coded pathlib/typing allowlist, custom parser, registry, module, flags or framework.
- This predicate checks lexical declarations only. Dynamic calls, assignment aliases, runtime resolution or shadowing, callback effects, caches, complete dependency graphs and whole-project prohibitions remain unproven. Do not execute candidate source to promote a declaration into runtime evidence.
- Use existing PlanValidationCommandsTest/load_root_policy and its registered aggregator for consumer-visible accepted/rejected boundaries, unreadable/invalid source and no target execution. No new test file, domain or inventory registration is needed. Verify full CLI normal/counterexample behavior separately with disposable data copies.
- Only root policy and existing root tests/reference/changelog change; no generated counterpart is installed or required. After actual smoke proof update the existing reference with exact predicate, full CLI, narrow regressions and honest limits; update the existing changelog.
- Main owns this validation-authority implementation, capture, exact-target independent native review, unchanged focused/full validation and acceptance. No writable delegation. Root policy is not in the current prospective control closure; do not confuse historical cloud-control lists or adopt a new control bundle.
- Create this new original authoring input privately at mode0600 for its intended optional native reuse. Never chmod, copy or normalize the older514 mode0664 original into admissibility. Select current accepted scope-analysis code and runtime independently of inspected task data; fixed control materialization is not a guarantee that all auxiliary tools are current.
- Publish this authored plan before product writes. After exact accepted product, complete/archive normally and then perform one managed source publication/retirement and evidence-backed Issue16/17 updates. Later effects are not completion checkboxes. No remote code push, PR/merge/release, deployment, payment, account/provider switch, controller adoption or source478 operation is authorized.

## Tasks

- [x] Publish this checked bounded plan before product edits, then prepare its exact plan-bound task without reopening accepted514 or retained stops.
- [x] Add the bounded AST declaration check and consumer regressions in existing files, exercise the real full-policy CLI without target execution, then update the existing reference and changelog.
- [x] Obtain genuine exact-target independent clearance, run the declared focused regression and both unchanged mandatory commands in the task-owned locked environment, and accept only the exact matching product commit.
- [x] Record exact acceptance and validation evidence and complete/archive through installed lifecycle commands. Leave later source publication/retirement and Issue effects outside these completion checkboxes.

## Validation Notes

- Owner requests autonomous reduction of Issue features and unknowns under Orca supervision with truthful checkboxes and closure only on complete evidence. This next bounded known predicate is independent of accepted514 module placement; it is not a numbered investigation or a stopped-run retry.
- Decision audit is outside active plans at root-plan-import-boundary-decision-audit.txt in the parent issue-orca-development-20261030 evidence directory. The actual current-policy counterexample and data-only prototype are preserved there.
- Source is the accepted514 checked publication d45a7e37c0e0ea8d58da3dbbd277711521d7caa2. Existing full CLI, early-return admission, fail/read helpers, test loader/aggregator and root-only boundary were read. No unresolved design choice is required for this one-unit predicate.
- Main accepted exactly four-path product `d0b04c9738171256a1ccb2c854c94dde8600333a`, target `sha256:12cbd8b992b05a59732e9f7c84679b7d89c6a5f3dcd9e35621f32e43166e0c2f`, against published authoring `669a4d635a4d3eb0d98ea988bce4e31ad01bc69e`. The existing full root CLI calls one data-only AST guard after required files; single-plan admission, all other checks and the read-only514 unit remain unchanged.
- Real CLI evidence uses the exact project-import counterexample bytes `sha256:9da47e75f4fad82a147bdc4d19ed453a48e61656aed992c76d185d7d8bf6084b`: accepted-before policy returned0, changed full policy returned1; normal and marker-bearing stdlib returned0, and the same forbidden data did not affect single-plan admission. No target marker executed. Exact before observation `sha256:60260ff97ff756dab33a8323cbf649e0372d705e5fd3b0b161feb58e3df1e4c2`; four actual after cases `sha256:9667c395622fd1b5a3edbf012ad87bd97180da1c6bd5a82e55fd0a442dab74c7`. The earlier feasibility counterexample had different bytes and remains separately preserved.
- Two existing-class regression methods cover thirteen declared boundary/read-failure table cases without target execution. Revised-target focused capture exited0 and was canonically admitted as `sha256:fc14447bf21567d77e5a907a00db0e77c234ca808991cf4ebe85a525495a86fc`. Existing test aggregation and inventory required no added registration. Representative read set and real-path summary remain local; revised summary digest `sha256:1730a59665e0c073b08e4ffafad17470b9d7586814192ee58aae1bf50cbc63ed`.
- Genuine review1 returned one Low: the reference could imply all nested imports were forbidden. Main recorded the retained finding, unchanged-boundary assessment and one correction; only that sentence changed, while policy/test digests still match the real smoke. Genuine review2 cleared the exact revised target with no findings; actual receipt `sha256:32c825155f97be9a210b331954aa8628d8f383f4f984205ed08a6f9098b8414b` was admitted through the canonical reviewer registry. Observed formal reviews2 and corrections1 remain history, not fresh ceilings.
- Both unchanged mandatory commands passed in this task's own locked environment with explicit VIRTUAL_ENV: scripts/lint-project-workflow.sh and tests/smoke.sh returned0. Capture `sha256:8cc1fea6c1ba503f7adaceabc52ed48a8e861d3f220b86e0d7a0733287594534` was canonically admitted before exact product acceptance. The combined wrapper wall time1635.97s is not provider time or an efficiency comparison; deliberate negative fixture diagnostics and fixture environment warnings are retained.
- The fresh original authoring input was created mode0600 and supplied unchanged as `sha256:8d7bf444c097b72337737c5cc2d36f9e74712329787a0eb7ca575526ec678703`. Actual request1 displays matching rendered requirement/path/condition/acceptance correspondence and one current preflight reference for each explicit before/after input. Authenticity, original requirement grouping, semantic sufficiency, named-profile execution and provider-resolved model remain not_observed; old514 mode0664 input was not normalized.
- Parent-only mistakes are preserved separately: stripping original CODEX_HOME caused a local pre-invocation account refusal; a missing subprocess import, misbound lifecycle bytes, wrong per-cell repository context and an extra JSON decode failed before their intended effects. Existing interfaces and original account context corrected the caller, not product behavior; no formal validation failure, diagnosis reset or service-refusal bypass is claimed. Reviewed operating-lesson draft remains ignored under .agent-artifacts/template-feedback/plan515-native-caller-account-context.json in the source checkout, with revision/attribution unknown; no tracked record was saved.
- Raw native evidence remains local under .agent-logs/checker515-review01 and checker515-review02 plus the external issue-orca-development-20261030 evidence root. Prior consumption/unknown history, eight deferred obligations and source478 non-runnable findings remain intact. The closing checkbox is provisional until this normal completion/archive transaction succeeds; later managed source publication/retirement and Issue16/17 updates require their own actual results. No remote push, PR/merge/release, deployment, payment or controller adoption is claimed.
