# Admit declared read-only workflow validators for isolated PR repair candidates

status: checked
primary_invariant: Only explicitly parent-declared immutable validation Python inputs may cross the workflow read exclusion; they remain unwritable and each fixed validation runs over a fresh credential-free network-isolated selected-file Git snapshot, without changing source, acceptance or publication authority.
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
  - {"evidence":"Accepted Plan500 at product2170a68a0f62773163e7c5533187d03656c128a0 already provides strict exact-source requests, full protected-write predicates, credential-free Bubblewrap exact-file shadows, fresh per-command snapshots and a sealed independently accepted tool closure. All current closure bytes match that accepted commit.","kind":"existing_mechanism"}
  - {"evidence":"The unchanged accepted text checker is byte-identical to real PR24 head64739ab4eeeaac4dfa303a025a8ef8471db95e77. On its actual selected research text it exits2 without Git and0 after parent-owned Git init/add; source was untouched. External proof sha256:35e6ca708bb48d9054995a6c26cecc07ae2bd935aac6eb9adbcad14d7ec0a2f1.","kind":"bounded_prototype"}
  - {"evidence":"The actual accepted repair CLI refuses the complete real request before any model call; static _path rejects scripts/ in every scope class. The original generic refusal and the exact immutable public PR tree, enrolled bot, request, source and tool digests are privately retained. No undeclared substitute validator or input bypass was used.","kind":"existing_mechanism"}
completion_conditions:
  - The root and delivered repair workflows admit exact parent-declared workflow Python files in validation_scope and read_scope only, preserve every shared private-input exclusion, and refuse those same workflow files as repair writes or undeclared protected reads.
  - Every fixed candidate validation receives a fresh Git repository/index containing only the declared selected candidate files, with no original Git configuration, history or credentials; the existing Git-dependent Python checker observes the candidate bytes in a network-isolated credential-free sandbox.
  - Model-supplied protected replacements, stale or expanded source, undeclared validation inputs and unsafe artifacts refuse without changing the source; nonzero or missing validator results remain failures, and no new retry, fallback, formal acceptance or publication authority is granted.
  - Actual root, fresh generated and all supported updated consumers exercise the same declared read-only validator and fresh-Git candidate behavior while preserving project-owned product files, configuration, policy, plan history and mandatory validation.
completion_witness_map:
  - {"condition_sha256":"sha256:feef15611787948de5ef710b08d059a22d4f8bd7473f9c10bab34fe0bc01ce85","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:0262435037f69c7fb5df0dfba6d6514d1d4d9e87d6f51db2d9b2dd0adf18fbcb","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:edb4b714ae4240a6b1073d18816866839631e0e17fd8bf2fd10242ddb9a29c97","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:8e5dc86e19fe7107ff91ee59bb7f3243196489114bd91f06e4b49bdbc1b9b885","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/pr_review_repair.py
  - template/.project-agent-workflow/scripts/pr_review_repair.py
  - tests/validation_tools/pr_review_intake.py
  - tests/copier-update.sh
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
  - scripts/pr-review-repair.py
  - docs/plan/checked/2026/10/16-31/500-connect-pr-judgment-to-isolated-repair.md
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
  - Root and installed PR repair workflows run existing explicitly declared read-only workflow Python validation against fresh selected-file Git candidate snapshots, while preserving immutable source and validation, protected write/privacy/refusal boundaries, advisory-only outcomes and separate independent acceptance/publication authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:8f64b7330f5fb47879ed519580f570231fa7ddc643ed5ce693bb875736957263","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Accepted500 is normally published to refs/heads/dev at f8c32608aefb3732349c1ccd599abf06ba09d2d4 with its exact task checkout and branch absent; current-work selects the next authorized requirement. Preserve the accepted history and every retained non-runnable obligation.
  - Publish this checked authoring transaction before implementation in its separate exact plan-bound checkout. The current owner approves the proposed real-PR evaluation and acceptance/operation development, not remote writes, model/account/provider switching, payment or deployment.
checked_summary_ja: PR修正候補の既存検証を読取り専用の入力と新鮮なGit snapshotで実行する

## Decisions

- Tier2 for a validation-input security boundary; use the accepted necessity-1 parent-direct route and the canonical cumulative reviewer registry, preserving all prior stops, refusals, findings and unknown historical consumption.
- Admit workflow Python paths only when the parent explicitly includes them in both validation_scope and read_scope; keep protected writes, all credential/private/instruction/Git exclusions, immutable source checks and the fixed direct-Python command profile unchanged. Do not generalize to shell/npm commands or arbitrary managed configuration.
- Use only a new private Git/index prepared from the selected candidate bytes for each validation; never copy the source .git, user configuration, hooks, credential stores or original history. Retain independent fresh snapshots and credential/network isolation for every command.
- Keep every result advisory and unapplied. This scope does not implement formal candidate acceptance, deployment or publication; preserve those approved roadmap requirements separately.
- Confine this candidate input extension to inert offline implementation fixtures until exact-target independent clearing review, every unchanged focused/authoritative command, acceptance and managed local publication. Only then may a new parent operation evaluate the retained real PR request with the accepted version.
- Mirror code and specification in the same change and extend existing actual fresh/all-supported-update consumer coverage rather than creating a second validation convention.

## Tasks

- [x] Implement role-specific admission of exact declared read-only workflow Python validation inputs without relaxing writable/private/context exclusions.
- [x] Prepare fresh selected-candidate Git/index for each fixed sandbox validation and preserve actual failure results, source immutability and all existing model/source checks.
- [x] Exercise actual CLI and sandbox behavior plus meaningful safety/failure regressions and root/fresh/all supported updated consumers; mirror specification and changelog.
- [x] Obtain exact-target independent clearing review and every unchanged focused/authoritative witness; commit and canonically accept only the scoped product.
- [x] Complete/archive and normally publish/retire the exact task, then resume the separately retained real-PR evaluation with the newly accepted code; no remote write is authorized.

## Validation Notes

- Owner instruction: 提案の方針で進めよ。 Preserve every approved roadmap requirement; this numbered plan addresses only the evidenced prerequisite for real-PR candidate evaluation.
- Unnumbered decision audit sha256:862566c1cb35dcc039f15b66de6f486fc9326809d4d17d777abeb904103ceb88 and exact live/source/tool/prototype captures remain private outside repository worktrees. The original projected-tree read failure retains unknown exact status/diagnostic; the later authorized unprojected tree read was complete.
- The retained real PR has two prior analyst-declared valid findings and one partly_valid finding; these are not current model-quality evidence. No PR-judgment or repair inference was called and no candidate was applied during this investigation.
- Selected-file validation is not the full project mandatory suite, formal review, required-CI clearance, source acceptance, deployment or remote effect.
- Original authoring lint exited1 because its tracked-only fixture copied the updated active index but omitted this new untracked plan. The unchanged-source targeted reproduction failed at changes.py237; preserve both original captures outside the worktrees.
- Original-subscription native read-only auxiliary assessment independently confirmed only this unpublished authoring input inconsistency, not a product defect or full-suite passage. Stage only the authored plan and canonical index before the next authoring attempt; preserve every failure and all original validation. No product execution ledger, formal receipt, repair plan or legacy stop is created or cleared by that preparation.
- After coherent metadata preparation, both original authoring commands passed in this exact task's own locked environment with unchanged input, plan and index bytes. Capture remains at pr-acceptance-operating-20261027/authoring-attempt-02/authoring-validation-01; output digests are652e31369357251e51cf68e394f96abefc648edf59c4f3c9310cf08cda432c76 and450cd6c904f2b0ea3f2a151d6b5c76fd7a3b6832e9a289794b5ba03888604785. These are authoring prerequisites, not product validation.
- Owner selected 明示CLIで1巡 for local operational verification: PR24 and the existing allowed bot, acquisition/judgment/unapplied candidates only. Do not start a resident service or infer push, PR-write, merge, account-switching or payment authority; preserve the separate formal-acceptance and operational-tool requirements.
- Product3447bad111bba8243acb4500a08faead8acef2c8 is committed and canonically accepted against exact targetsha256:0d8cc74e30288f6e394d6a29511c660fcf57d19f33cfa6232451b02fcec72718. Root and template code/specification, meaningful consumer checks and changelog changed; the existing Copier consumer caller already covers fresh and all supported updated installations and stayed unchanged.
- Actual sealed CLI and Bubblewrap candidate smoke passed without a model call or source mutation. A namespace-only system-attributes reproduction made the pre-correction actual candidate fail its first validator; disabling ambient attributes and initialization templates preserved exact CRLF/index bytes and both corrected validators passed. The earlier environment-only injection did not establish system-attribute use and remains explicitly non-evidence.
- Original native independent review01 reported Medium for system attributes. The bounded same-plan correction retained that finding. Real review02 returned none but its copied duplicate journal event-id consumed the canonical reviewer claim before parent admission failed; the failed original and changed-id admission, distinct real session and immutable registry consumption remain retained. A newly necessary original-context review03 returned none and its genuine receipt was admitted with a preverified unique event-id. Three actual native reviews, two parent-admitted reviews and the failed request remain recorded; no receipt, budget, registry or execution was reset.
- Both unchanged focused commands passed in this task's own locked environment: python3 tests/test-validation-tools.py outputsha256:43ce938edb941dbb78c2367d6ac444ff783fa94d11392ad006be23b619b3d06b; tests/copier-update.sh --require-copier outputsha256:e7246a28f52f9eaee92dbc6ab59d101ed47b0e9df86c6bfe01164ae628fc95c0. Both actual reports were canonically admitted.
- Both unchanged authoritative commands passed with frozen source HEAD, index, plan and product bytes: scripts/lint-project-workflow.sh outputsha256:66c663784816aeea685adb579b0705fe27a43d5d5e987e8372cb5ae452e4beb1; tests/smoke.sh outputsha256:a58364440ee242fbc7a5630c88280910c5f85e1e58f3128b3c080ce5b81e59bd. Complete output bytes, actual environments and runtime review/registry evidence remain private under pr-acceptance-operating-20261027/implementation497.
- The final lifecycle checklist item dispatches this completion/archive/publication transaction; only the actual managed publication and retirement receipt establishes its publication boundary. Resume the separately retained real-PR evaluation only after that receipt, using newly accepted tool bytes. This plan supplies no formal PR-candidate acceptance, resident service, remote write, account/provider change or payment authority.
