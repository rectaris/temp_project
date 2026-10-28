# Verify selected CI from the same fresh accepted-candidate observation

status: checked
primary_invariant: An optional combined PR verification succeeds only when the exact candidate retains canonical parent acceptance and every caller-selected CI in the same fresh coherent observation is uniquely successful; these distinct facts confer no new authority.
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
  - {"evidence":"Accepted501/503 provide the sealed read-only verify-acceptance and canonical exact-target history proof. _finding already collects fresh complete CI, while intake._evaluate_required_ci evaluates exact head and App/name/status selectors.","kind":"existing_mechanism"}
  - {"evidence":"Existing candidate_acceptance_fixture and assert_candidate_acceptance_cli execute canonical root/generated verifiers and are reused by the installed Copier consumer. They support immutable fake GitHub streams, changed head and invalidated canonical history.","kind":"existing_mechanism"}
completion_conditions:
  - Explicit check, App-specific check and status selectors evaluate the same fresh coherent GitHub observation used for exact candidate verification, never saved CI. Failed, unfinished, missing, unknown or ambiguous selections prevent combined success.
  - Formal canonical acceptance and selected CI remain distinct. After every existing source, history and artifact recheck succeeds, CI failure returns nonzero without erasing confirmed parent acceptance; no selectors preserve existing behavior and output.
  - Root, fresh generated and supported Copier-updated consumers expose the same explicit selected-CI behavior while preserving product, policy, configuration, history and unchanged mandatory validation.
completion_witness_map:
  - {"condition_sha256":"sha256:7b0e37476248cd58d4ab9b90d91f44ec768dd4d798ba66e200829400c2086ecb","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:ee8241c8057943b940204249e90e8f37f3e42ff7f4fae4bf010c460b6a781cee","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:a88910a87c69a7101326f9eef95acc1dfa69f103b671719abc336912b77884b3","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/pr_review_repair.py
  - template/.project-agent-workflow/scripts/pr_review_repair.py
  - tests/validation_tools/pr_review_intake.py
  - tests/test-plan-execution-state.py
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/pr-review-repair.py
  - scripts/project_workflow/pr_review_intake.py
  - scripts/plan-execution-state.py
  - scripts/run-sandboxed-plan-worker.py
  - tests/copier-update.sh
  - docs/plan/checked/2026/10/16-31/501-bind-pr-candidates-to-canonical-acceptance.md
  - docs/plan/checked/2026/10/16-31/503-serialize-explicit-pr-operations-and-reconcile-restarts.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Explicit selected-CI verification uses the same fresh exact-head PR observation and all unchanged canonical acceptance checks, returns nonzero for unsuccessful or ambiguous CI while keeping proven formal acceptance distinct, preserves selector-free behavior, and works in root/generated/updated consumers without inference, mutation or new authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:f886097a058aa830a2e383b611cd2bf607e82f8f474734fd28cab93459630788","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 正式受入れを確認した候補の最新PR観測で指定CIを照合する

## Decisions

- Use serial parent-direct necessity-1 and canonical cumulative registries. Preserve accepted504 history and retained source478 refusal/findings without retry or control adoption.
- Compose existing CI selectors into verify-acceptance only. Evaluate the same fresh observation, not an independent later GET or stored CI; retain all final canonical/source/artifact rechecks.
- Keep formal_acceptance_verified separate from selected_ci and selected_ci_verified. An unsuccessful valid CI selection returns nonzero after intact canonical proof; malformed inputs and stale evidence refuse without claiming formal acceptance.
- No selectors preserve existing results and effects. Caller declarations are not actual branch protection, authenticated producer identity, future freshness, publication permission or complete latest-CI operating closure.
- No inference, resident service, GitHub write, settings/account/provider change, payment, apply, commit or publication is performed by the product verifier. Product acceptance and managed local publication remain parent-owned.
- Use existing root/generated/installed fixture entrypoints and all unchanged full suites. Publish this provisional authored plan before implementation in its own exact plan-bound checkout.

## Tasks

- [x] Expose existing repeatable check, App-specific check and status selectors only on verify-acceptance and reject invalid selections before external reads.
- [x] Retain the one fresh complete observation and reuse existing CI evaluation while preserving all source, canonical-history and candidate-artifact checks.
- [x] Keep proven parent acceptance and selected-CI outcomes separate, preserving selector-free behavior and non-inferencing/nonmutating boundaries.
- [x] Exercise actual CLI fresh/saved divergence, unsuccessful/ambiguous/unknown producers, head drift and concurrent canonical invalidation through root and installed consumers; mirror specification and changelog.
- [x] Obtain genuine exact-target independent clearance, run every unchanged focused and authoritative command, commit and canonically accept the product.
- [x] Complete and archive the plan, publish locally and retire its exact task checkout/branch; update only evidence-backed Issue subconditions and select the next independent remaining feature.

## Validation Notes

- Owner instruction: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。 The owner also requests Orca supervised orchestration, closing settled tabs, evidence-backed Issue updates and autonomous next-target selection.
- Orca run run_ae4dab1f2777 created one subordinate orchestrator. Both attempted nested read-only starts refused depth2/max1 without effects; preserve the limit and use accepted sequential inline mapping.
- Unnumbered decision audit is private at issue-orca-development-20261028/fresh-ci-decision-audit.txt. The advisory referent contract separates existing formal acceptance, the selected fresh CI record and its success predicate.
- Product commit: `96ac992894ec117aa3388b33644611ad489acd5c`; canonical necessity-1 acceptance: `fresh-ci505-accepted01` in external run `issue23-fresh-ci-505-20261028`. Exact reviewed target: `sha256:b895566366484c57b06c84fa233bbed7d496c4c1af45ebfc4a246c44f642739c`.
- Actual sealed CLI before the change refused the unavailable selector. After the change, controlled GitHub responses proved stale-saved/fresh-failed CI returns exit 1 with formal acceptance true, and fresh-successful CI returns exit 0 with both predicates true. Canonical history, source and artifacts stayed unchanged. This is not live operational GitHub CI.
- The shared root/generated/installed counterexamples cover App identity, unknown/duplicate/unfinished/missing CI, status failure, malformed selectors before GET/output, changed head, foreign CI head and canonical policy/journal invalidation during refresh. Three initial selective execution tests passed; later full declared commands supersede that diagnostic result.
- Genuine native route and exact-target review used existing dispatch/collect and parent admission with the canonical independent registry. Review `fresh-ci505-review01` reported no findings; reviewer session `sha256:77441c191685147008b558d6a2e1ef410f2324acad5d596c4371b7fb5c6432c4` was admitted once. Native execution does not establish unobserved provider-side identity.
- All declared focused commands passed unchanged in this task checkout through `uv run --locked`: `python3 tests/test-plan-execution-state.py`, `python3 tests/test-validation-tools.py`, `tests/copier-update.sh --require-copier`. All declared authoritative commands passed unchanged: `scripts/lint-project-workflow.sh`, `tests/smoke.sh`. Their actual output digests and ordered exits are retained in the external focused/authoritative receipts and admitted to the canonical journal.
- Early selected checks also passed; they did not replace any formal command. The formal capture process measured 4074.05 seconds for all five commands and their receipt operations, not provider or human preparation time.
- One optional-evidence preparation refused caller-created mode-0664 summaries before native claim or provider execution. The unsuitable originals and refusal were retained unchanged; they were not copied or chmodded into admissibility. The successful exact-source request omitted those optional inputs and retained all mandatory plan/specification/diff content. A reviewed local feedback draft records the operating omission, unknown template attribution and earlier application of existing secure-evidence guidance; it is not a saved tracked record.
- Managed closure/publication and Issue updates are parent-owned handoff actions; no remote push, deployment, real CI operation or whole-Issue23 completion is authorized or claimed by this product. Next independent candidate: source-bound other importers in the existing observed static subgraph for #16, not actual responsibility separation or complete runtime impact.
- A supplementary post-archive lint invocation was interrupted by the caller's 300-second process deadline. It did not finish, supplies no additional passing validation claim and never reached its chained Git staging/commit. No test failure exit was observed. The exact product target had already passed both unchanged formal validation stages and canonical implementation acceptance; those retained receipts are not replaced or rerun by this interrupted extra invocation.
